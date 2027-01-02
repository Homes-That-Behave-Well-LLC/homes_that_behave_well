// People in the panel (WP-20, CAP-020, DL-227; Issue #267).
//
// Drives the real panel element with minimal browser stand-ins and a scripted Home
// Assistant connection. Verifies BW-REQ-1776 (People are Home Assistant's own, read live;
// the panel itself writes nothing: every native write is the Person dialog's, tested in
// person-dialog.test.mjs), the Person dialog's outcomes in the panel (a new Person opens
// by its native identifier with a notice; a deleted Person returns to the People cards),
// Guest as a household setting read from nowhere, and that Add Person and editing follow
// Home Assistant's own rule. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { assistPinCard, pinReady } from "../../custom_components/htbw/frontend/assist-pin.js";

class FakeRoot {
  constructor() {
    this.html = "";
  }
  addEventListener() {}
  set innerHTML(value) {
    this.html = value;
  }
  get innerHTML() {
    return this.html;
  }
  getElementById() {
    return null;
  }
  querySelector() {
    return null;
  }
  querySelectorAll() {
    return [];
  }
}

let Panel = null;
let lastPath = null;
let navigations = 0;
globalThis.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = new FakeRoot();
    return this.shadowRoot;
  }
  get isConnected() {
    return true;
  }
  dispatchEvent() {}
};
globalThis.customElements = {
  get: () => Panel ?? undefined,
  define: (_name, constructor) => {
    Panel = constructor;
  },
};
globalThis.history = {
  pushState: (_state, _title, path) => (navigations++, (lastPath = path)),
  replaceState: () => {},
};
globalThis.window = { dispatchEvent: () => {}, addEventListener: () => {}, removeEventListener: () => {} };
globalThis.CSS = { escape: (value) => String(value) };
// A minimal element: closest() and matches() over its own attributes and classes only.
globalThis.Element = class {
  constructor(attributes = {}) {
    this.attributes = attributes;
    this.dataset = Object.fromEntries(
      Object.entries(attributes)
        .filter(([name]) => name.startsWith("data-"))
        .map(([name, value]) => [name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase()), value]),
    );
  }
  getAttribute(name) {
    return this.attributes[name] ?? null;
  }
  closest(selector) {
    // A selector list matches when any of its selectors does.
    if (selector.includes(",")) {
      return selector.split(",").some((one) => this.closest(one.trim()) !== null) ? this : null;
    }
    const tag = selector.match(/^(\w+)?/)[1];
    const attrs = [...selector.matchAll(/\[([\w-]+)\]/g)].map((m) => m[1]);
    const classes = [...selector.matchAll(/\.([\w-]+)/g)].map((m) => m[1]);
    const own = (this.attributes.class ?? "").split(" ");
    const ok =
      (!tag || this.attributes.tag === tag) &&
      attrs.every((a) => a in this.attributes) &&
      classes.every((c) => own.includes(c));
    return ok ? this : null;
  }
  matches(selector) {
    return this.closest(selector) !== null;
  }
};
const click = (panel, attributes) =>
  panel._onClick({ target: new Element(attributes), button: 0, defaultPrevented: false, preventDefault() {} });

await import(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url).href);
const { LEAVE } = await import(new URL("../../custom_components/htbw/frontend/unsaved-changes.js", import.meta.url).href);

function answering(panel, ...answers) {
  const log = [];
  panel._guard._dialog = {
    ask: async () => (log.push("ask"), answers.shift() ?? LEAVE.KEEP),
    saving: (on) => log.push(on ? "saving" : "idle"),
    close: () => log.push("close"),
  };
  return log;
}

// Home Assistant's People through BehavesWell's read-only People commands.
function connection({ isAdmin = true } = {}) {
  const state = {
    people: [
      { person_id: "alex", name: "Alex", is_self: true, picture: null, device_trackers: 1, editable: true },
      { person_id: "sam", name: "Sam", is_self: false, picture: null, device_trackers: 0, editable: true },
    ],
    calls: [],
  };
  state.hass = {
    states: {},
    callWS: async (msg) => {
      state.calls.push(msg);
      if (msg.type === "htbw/app/info") {
        return { version: "test", is_admin: isAdmin, person_id: null };
      }
      if (msg.type === "htbw/people/list") {
        return { people: structuredClone(state.people) };
      }
      if (msg.type === "htbw/people/get") {
        const person = state.people.find((p) => p.person_id === msg.person_id);
        if (!person) {
          throw { code: "not_found" };
        }
        return {
          ...person,
          presence: "home",
          device_trackers: [],
          voice_identity: { blocker: person.is_self ? "consent_not_granted" : "private" },
        };
      }
      throw new Error(`unexpected ${msg.type}`);
    },
  };
  return state;
}

const settle = async () => {
  for (let i = 0; i < 10; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 0));
  }
};

async function openAt(path, options) {
  const ha = connection(options);
  const panel = new Panel();
  panel.route = { prefix: "/htbw", path };
  panel.hass = ha.hass;
  await settle();
  navigations = 0;
  lastPath = null;
  return { ha, panel, html: () => panel.shadowRoot.html };
}

const writes = (ha) => ha.calls.filter((c) => c.type !== "htbw/app/info" && c.type !== "htbw/concierge/get" && c.type !== "htbw/operational_trust/get" && c.type !== "htbw/overview/get" && !c.type.startsWith("htbw/people/"));

test("the People cards read Home Assistant's People, with Guest after them", async () => {
  const { ha, html } = await openAt("/people");
  assert.ok(ha.calls.some((c) => c.type === "htbw/people/list"));
  assert.match(html(), /<a class="place-card" href="\/htbw\/people\/alex" data-nav>/);
  assert.match(html(), /<a class="place-card guest-card" href="\/htbw\/people\/~guest" data-nav>/);
  assert.match(html(), /data-action="add-person"/);
  assert.equal(writes(ha).length, 0, "reading writes nothing");
});

test("a new Person opens by its native identifier, with a notice; nothing else is written", async () => {
  const { ha, panel, html } = await openAt("/people");
  ha.people.push({ person_id: "robin", name: "Robin", is_self: false, picture: null, device_trackers: 0, editable: true });
  await panel._personSaved({ mode: "create", personId: "robin", name: "Robin", complete: true });
  assert.equal(lastPath, "/htbw/people/robin");
  panel.route = { prefix: "/htbw", path: "/people/robin" };
  await settle();
  assert.ok(ha.calls.some((c) => c.type === "htbw/people/get" && c.person_id === "robin"));
  assert.match(html(), /<h1 id="main-heading" tabindex="-1">Robin<\/h1>/);
  assert.match(html(), /Robin was added to Home Assistant&#39;s People\./);
  assert.match(html(), /aria-label="Person views"/);
  assert.equal(writes(ha).length, 0, "the panel itself writes nothing");
});

test("a new Person whose sign-in was not created says so", async () => {
  const { ha, panel, html } = await openAt("/people");
  ha.people.push({ person_id: "robin", name: "Robin", is_self: false, picture: null, device_trackers: 0, editable: true });
  await panel._personSaved({ mode: "create", personId: "robin", name: "Robin", complete: false });
  panel.route = { prefix: "/htbw", path: "/people/robin" };
  await settle();
  assert.match(html(), /class="notice warning-box" role="status">Robin was added[\s\S]*sign-in was not created/);
});

test("an edited Person is read again on the same page", async () => {
  const { ha, panel, html } = await openAt("/people/sam/setup");
  ha.people[1].name = "Samantha";
  await panel._personSaved({ mode: "update", personId: "sam", name: "Samantha", complete: true });
  await settle();
  assert.equal(navigations, 0, "stays on the Person");
  assert.match(html(), /<h1 id="main-heading" tabindex="-1">Samantha<\/h1>/);
  assert.match(html(), /Saved Samantha\./);
});

test("BW-REQ-2291: the panel has no Person deletion path", async () => {
  const { panel } = await openAt("/people/sam");
  assert.equal(typeof panel._personDeleted, "undefined");
});

test("Guest is a setting for the home: its page reads nothing from Home Assistant", async () => {
  const { ha, html } = await openAt("/people/~guest");
  assert.ok(!ha.calls.some((c) => c.type === "htbw/people/get"), "no Person is looked up");
  assert.match(html(), /<h1 id="main-heading" tabindex="-1">Guest<\/h1>/);
  assert.match(html(), /Guest is a setting for the home, not a Person\./);
  assert.ok(!html().includes('data-action="edit-person"'));
  assert.equal(writes(ha).length, 0);
});

test("a household member who is not an administrator: no Add Person, and edits only their own Person", async () => {
  const list = await openAt("/people", { isAdmin: false });
  assert.match(list.html(), /href="\/htbw\/people\/alex"/);
  assert.ok(!list.html().includes('data-action="add-person"'));
  // Even when asked directly, the panel opens no administrator dialog.
  click(list.panel, { tag: "button", "data-action": "add-person" });
  click(list.panel, { tag: "button", "data-action": "edit-person", "data-person-id": "sam", "data-mode": "update" });
  assert.equal(list.panel._personDialog, null);
  const own = await openAt("/people/alex", { isAdmin: false });
  assert.match(own.html(), /data-action="edit-person" data-person-id="alex" data-mode="self"/);
  const other = await openAt("/people/sam", { isAdmin: false });
  assert.ok(!other.html().includes('data-action="edit-person"'));
  assert.match(other.html(), /steps are shown only to them\./, "another Person's Voice Identity stays private");
});

test("opening a Person from the cards does not ask about unsaved changes", async () => {
  const { panel } = await openAt("/people");
  const asked = answering(panel);
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/people/alex" });
  await settle();
  assert.equal(asked.length, 0);
  assert.equal(lastPath, "/htbw/people/alex");
});

// --- Voice Identity consent (WP-21, DL-56; Issue #225) ----------------------------------------
// The backend's Voice Identity commands, scripted; the confirmation answers as told.
async function withConsent(path, { fail = null, answer = true } = {}) {
  const opened = await openAt(path);
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  ha.blocker = null;
  ha.consent = { state: "not_given", decided_at: null, deletion: null, actions: ["grant"], recordings: "delete" };
  const withOwn = (person) =>
    person.is_self ? { ...person, voice_identity: { blocker: "consent_not_granted", consent: structuredClone(ha.consent), enrollment: { available: ha.blocker === null, allowed: true, blocker: ha.blocker } } } : person;
  ha.hass.callWS = async (msg) => {
    if (msg.type.startsWith("htbw/people/voice_identity/")) {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      if (msg.decision === "grant") {
        ha.consent = { ...ha.consent, state: "granted", actions: ["withdraw"] };
      } else if (msg.decision === "withdraw") {
        ha.consent = { ...ha.consent, state: "withdrawn", deletion: { status: "deleted" }, actions: ["grant"] };
      }
      return withOwn(await original({ type: "htbw/people/get", person_id: msg.person_id }));
    }
    const result = await original(msg);
    return msg.type === "htbw/people/get" ? withOwn(result) : result;
  };
  opened.asked = [];
  panel._confirm = { ask: async (content) => (opened.asked.push(content.title), answer) };
  await panel._loadData();
  await settle();
  return opened;
}
const voiceCalls = (ha) => ha.calls.filter((c) => c.type.startsWith("htbw/people/voice_identity/"));

test("Voice Enrollment opens for the Person it is available to; its result replaces the page", async () => {
  const { ha, panel, html } = await withConsent("/people/alex/setup");
  const opened = [];
  panel._voiceDialog = { open: (args) => opened.push(args) };
  globalThis.customElements ??= { get: () => true, define() {} };
  const hadDocument = globalThis.document;
  globalThis.document ??= {};
  try {
    ha.blocker = "app_unreachable";
    await panel._loadData();
    click(panel, { tag: "button", "data-action": "voice-enroll", "data-person-id": "alex" });
    assert.equal(opened.length, 0, "not available: nothing starts, even when asked directly");
    ha.blocker = null;
    await panel._loadData();
    click(panel, { tag: "button", "data-action": "voice-enroll", "data-person-id": "alex" });
    assert.equal(opened[0].person.person_id, "alex");
  } finally {
    globalThis.document = hadDocument;
  }
  const person = structuredClone(opened[0].person);
  person.voice_identity.enrollment = { available: false, allowed: true, blocker: "voiceprint_exists" };
  person.voice_identity.consent = { ...person.voice_identity.consent, state: "granted", actions: ["withdraw"] };
  panel._voiceEnrollmentClosed({ personId: "alex", person, error: null });
  assert.match(html(), /data-voice-status="enrolled">Enrolled\./);
  panel._voiceEnrollmentClosed({ personId: "alex", person: null, error: "not_saved" });
  assert.match(html(), /role="alert" data-consent-error>Your choice couldn&#39;t be saved/);
  assert.equal(writes(ha).length, 0, "nothing native is written");
});

test("DL-270: Train your voiceprint is offered to someone enrolled, and starts only when it can", async () => {
  const { panel, html } = await withConsent("/people/alex/setup");
  const person = structuredClone(panel._data.state.data);
  person.voice_identity.enrollment = { available: false, allowed: true, blocker: "voiceprint_exists" };
  const opened = [];
  panel._voiceTestDialog = { open: (args) => opened.push(args) };
  globalThis.customElements ??= { get: () => true, define() {} };
  const show = (accuracy) => {
    panel._voiceEnrollmentClosed({ personId: "alex", person: { ...person, voice_identity: { ...person.voice_identity, accuracy } }, error: null });
    const hadDocument = globalThis.document;
    globalThis.document ??= {};
    try {
      click(panel, { tag: "button", "data-action": "voice-test", "data-person-id": "alex" });
    } finally {
      globalThis.document = hadDocument;
    }
  };
  show(null);
  assert.ok(!html().includes('data-action="voice-test"'));
  show({ available: false, blocker: "no_assistant", assistants: [] });
  assert.match(html(), /data-action="voice-test"[^>]* disabled>Train your voiceprint/);
  assert.match(html(), /data-voice-test="no_assistant">Training a voiceprint needs a voice assistant/);
  assert.equal(opened.length, 0, "not available: nothing starts, even when asked directly");
  show({ available: true, blocker: null, assistants: [] });
  assert.equal(opened[0].person.person_id, "alex");
});

test("Delete asks first: canceling changes nothing; confirming revokes consent and is back to Voice Enrollment", async () => {
  const kept = await withConsent("/people/alex/setup", { answer: false });
  kept.ha.consent = { ...kept.ha.consent, state: "granted", actions: ["withdraw"] };
  await kept.panel._loadData();
  await settle();
  click(kept.panel, { tag: "button", "data-action": "voice-consent", "data-decision": "withdraw", "data-person-id": "alex" });
  await settle();
  assert.deepEqual(kept.asked, ["Delete your voice profile?"]);
  assert.equal(voiceCalls(kept.ha).length, 0);

  const done = await withConsent("/people/alex/setup");
  done.ha.consent = { ...done.ha.consent, state: "granted", actions: ["withdraw"] };
  await done.panel._loadData();
  await settle();
  click(done.panel, { tag: "button", "data-action": "voice-consent", "data-decision": "withdraw", "data-person-id": "alex" });
  await settle();
  assert.equal(voiceCalls(done.ha)[0].decision, "withdraw");
  assert.match(done.html(), /data-deletion="deleted">Your voice data was deleted\./);
  assert.match(done.html(), /class="button accent" data-action="voice-enroll"/);
  assert.ok(!done.html().includes('data-decision="withdraw"'));
});

test("a refusal from the backend is shown, not hidden", async () => {
  const { panel, html } = await withConsent("/people/alex/setup", { fail: "proxy_not_established" });
  click(panel, { tag: "button", "data-action": "voice-consent", "data-decision": "withdraw", "data-person-id": "alex" });
  await settle();
  assert.match(html(), /role="alert" data-consent-error>You can&#39;t make this choice for this Person now\./);
});

test("BW-REQ-1215: another Person's page offers no consent choice, an administrator included", async () => {
  const { html } = await withConsent("/people/sam/setup");
  assert.ok(!html().includes("voice-consent"));
  assert.ok(!html().includes("data-consent"));
});

test("a caretaker's withdrawal names the Person and asks first; the backend decides again", async () => {
  const { ha, panel, html, asked } = await withConsent("/people/sam/setup", { answer: false });
  const scripted = ha.hass.callWS;
  // The backend found current caretaker authority for Sam (DL-232): only then is it sent.
  const delegated = { state: "granted", decided_at: null, deletion: null, actions: ["withdraw"], delegated: true,
    decided_by: { acting: "caretaker", caretaker: "dad", name: "Dad" } };
  ha.hass.callWS = async (msg) => {
    const result = await scripted(msg);
    return msg.type === "htbw/people/get" && msg.person_id === "sam"
      ? { ...result, voice_identity: { blocker: null, consent: structuredClone(delegated) } }
      : result;
  };
  await panel._loadData();
  await settle();
  assert.match(html(), /Recorded by Dad, as caretaker\./);
  click(panel, { tag: "button", "data-action": "voice-consent", "data-decision": "withdraw", "data-person-id": "sam", "data-for-name": "Sam" });
  await settle();
  assert.deepEqual(asked, ["Delete Sam's voice profile?"]);
  assert.equal(voiceCalls(ha).length, 0, "keeping consent sends nothing");
});

// Care and responsibility (WP-21, DL-231 to DL-235): administrator actions through the
// panel. Role, Minor and Caretaker are one workflow with one Save; a caretaker chosen
// manages the Person's Voice Identity consent, which the backend grants with the assignment.
async function withCare(path, { fail = null, answer = true } = {}) {
  const opened = await openAt(path);
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  ha.care = {
    available: true,
    setup: { household_role: null, minor: true, requires_caretaker: false, caretaker_required: true },
    caretakers: [
      { relationship_id: "relationship~1", person_id: "alex", name: "Alex", scopes: ["voice_identity"], status: "active", standing: true, inactive_reason: null, assigned_at: null, revoked_at: null, revoked_basis: null, delegated_authority: "not_established", operations: [], permissions_changed_at: null },
    ],
    caretaker_of: [],
    roles: [{ role_id: "household", name: null }, { role_id: "guest", name: null }],
    candidates: [{ person_id: "kim", name: "Kim" }],
    grants_available: true,
    consent_operations: ["provide_consent", "withdraw_consent"],
  };
  const withCareData = (person) => (person.person_id === "sam" ? { ...person, care: structuredClone(ha.care) } : person);
  ha.hass.callWS = async (msg) => {
    if (msg.type.startsWith("htbw/people/setup/") || msg.type.startsWith("htbw/people/caretakers/")) {
      ha.calls.push(msg);
      if (fail && (fail.type === undefined || fail.type === msg.type)) {
        throw { code: fail.code };
      }
      if (msg.type === "htbw/people/caretakers/revoke") {
        ha.care.caretakers = ha.care.caretakers.map((c) => (c.relationship_id === msg.relationship_id ? { ...c, status: "revoked", standing: false } : c));
      } else if (msg.type === "htbw/people/caretakers/assign") {
        const name = ha.care.candidates.find((c) => c.person_id === msg.caretaker_id)?.name ?? null;
        ha.care.caretakers = [...ha.care.caretakers, { relationship_id: `relationship~${msg.caretaker_id}`, person_id: msg.caretaker_id, name, scopes: ["voice_identity"], status: "active", standing: true, inactive_reason: null, assigned_at: null, revoked_at: null, revoked_basis: null, delegated_authority: "established", operations: ["provide_consent", "withdraw_consent"], consent_responsibility: true, permissions_changed_at: null }];
      } else if (msg.type === "htbw/people/setup/update") {
        const { type: _t, id: _i, person_id: _p, ...changes } = msg;
        ha.care.setup = { ...ha.care.setup, ...changes };
      }
      return withCareData(await original({ type: "htbw/people/get", person_id: msg.person_id }));
    }
    const result = await original(msg);
    return msg.type === "htbw/people/get" ? withCareData(result) : result;
  };
  opened.asked = [];
  panel._confirm = { ask: async (content) => (opened.asked.push(content.title), answer) };
  await panel._loadData();
  await settle();
  return opened;
}
const careCalls = (ha) =>
  ha.calls.filter((c) => c.type.startsWith("htbw/people/setup/") || c.type.startsWith("htbw/people/caretakers/"));
const change = (panel, attributes) => panel._onChange({ target: Object.assign(new Element(attributes), attributes.value === undefined ? {} : { value: attributes.value }, { checked: attributes.checked ?? false }) });
const SAVE = { tag: "button", "data-action": "care-save", "data-person-id": "sam" };

test("Role and Minor are unsaved until Save, then sent once and read back from the backend", async () => {
  const { ha, panel, html, asked } = await withCare("/people/sam/setup");
  assert.match(html(), /id="care-minor-yes"[^>]*checked> Yes/);
  change(panel, { tag: "select", "data-care-role-select": "", "data-person-id": "sam", value: "household" });
  change(panel, { tag: "input", "data-care-minor": "", "data-person-id": "sam", value: "no", checked: true });
  assert.equal(careCalls(ha).length, 0, "choosing sends nothing");
  assert.equal(panel._careSource.isDirty(), true);
  assert.match(html(), /class="button accent" data-action="care-save"/);
  click(panel, SAVE);
  await settle();
  assert.deepEqual(careCalls(ha), [{ type: "htbw/people/setup/update", person_id: "sam", household_role: "household", minor: false }]);
  assert.deepEqual(asked, [], "nothing is removed, so nothing is asked");
  assert.match(html(), /<option value="household" selected>Household<\/option>/);
  assert.match(html(), /id="care-minor-no"[^>]*checked> No/);
  assert.equal(panel._careSource.isDirty(), false);
  assert.equal(writes(ha).length, 0, "nothing native is written");
});

test("one Save adds the ticked Person as a caretaker; the panel sends no permissions of its own", async () => {
  const { ha, panel, html } = await withCare("/people/sam/setup");
  change(panel, { tag: "input", "data-care-select": "kim", "data-person-id": "sam", checked: true });
  assert.match(html(), /Kim<\/span><\/label> <span class="subject-meta">Will manage Voice Identity consent once saved/);
  assert.equal(careCalls(ha).length, 0, "choosing sends nothing");
  click(panel, SAVE);
  await settle();
  // The backend decides what the assignment carries (DL-235): the panel names only the Person.
  assert.deepEqual(careCalls(ha), [{ type: "htbw/people/caretakers/assign", person_id: "sam", caretaker_id: "kim" }]);
  assert.equal(panel._careSource.isDirty(), false, "a saved choice is no longer unsaved");
  assert.match(html(), /data-caretaker="kim"[^>]*>.*Kim<\/span><\/label> <span class="subject-meta">Manages Voice Identity consent/);
});

test("an earlier caretaker is given consent responsibility as an unsaved choice, saved once", async () => {
  const { ha, panel, html } = await withCare("/people/sam/setup");
  click(panel, { tag: "button", "data-action": "care-grant", "data-relationship-id": "relationship~1", "data-person-id": "sam" });
  assert.equal(careCalls(ha).length, 0, "choosing sends nothing");
  assert.equal(panel._careSource.isDirty(), true);
  assert.match(html(), /Alex<\/span><\/label> <span class="subject-meta">Will manage Voice Identity consent once saved/);
  click(panel, SAVE);
  await settle();
  assert.deepEqual(careCalls(ha), [
    { type: "htbw/people/caretakers/permissions", person_id: "sam", relationship_id: "relationship~1", operations: ["provide_consent", "withdraw_consent"] },
  ]);
});

test("unticking a caretaker asks first; keeping changes nothing, confirming removes only that one", async () => {
  const kept = await withCare("/people/sam/setup", { answer: false });
  change(kept.panel, { tag: "input", "data-care-select": "alex", "data-person-id": "sam", checked: false });
  click(kept.panel, SAVE);
  await settle();
  assert.deepEqual(kept.asked, ["Remove Alex as a caretaker?"]);
  assert.equal(careCalls(kept.ha).length, 0);
  assert.equal(kept.panel._careSource.isDirty(), true, "the choice is kept, not lost");

  const done = await withCare("/people/sam/setup");
  change(done.panel, { tag: "input", "data-care-select": "kim", "data-person-id": "sam", checked: true });
  change(done.panel, { tag: "input", "data-care-select": "alex", "data-person-id": "sam", checked: false });
  change(done.panel, { tag: "input", "data-care-minor": "", "data-person-id": "sam", value: "no", checked: true });
  click(done.panel, SAVE);
  await settle();
  // In order: Person Setup, the removal, then the new caretaker.
  assert.deepEqual(careCalls(done.ha), [
    { type: "htbw/people/setup/update", person_id: "sam", minor: false },
    { type: "htbw/people/caretakers/revoke", person_id: "sam", relationship_id: "relationship~1" },
    { type: "htbw/people/caretakers/assign", person_id: "sam", caretaker_id: "kim" },
  ]);
  assert.match(done.html(), /Earlier caretakers/);
  assert.equal(done.panel._careSource.isDirty(), false);
});

test("a refused save is shown, keeps the choice, and the page is read again", async () => {
  const { ha, panel, html } = await withCare("/people/sam/setup", { fail: { code: "permissions_not_saved" } });
  click(panel, { tag: "button", "data-action": "care-grant", "data-relationship-id": "relationship~1", "data-person-id": "sam" });
  click(panel, SAVE);
  await settle();
  assert.deepEqual(careCalls(ha), [
    { type: "htbw/people/caretakers/permissions", person_id: "sam", relationship_id: "relationship~1", operations: ["provide_consent", "withdraw_consent"] },
  ]);
  assert.match(html(), /role="alert" data-care-error>The caretaker&#39;s consent responsibility wasn&#39;t saved, so they can&#39;t manage consent\./);
  assert.equal(panel._careSource.isDirty(), true, "the unsaved choice is kept");
  assert.ok(ha.calls.filter((c) => c.type === "htbw/people/get" && c.person_id === "sam").length >= 2, "read again");
});

test("a save that stops part way keeps what was not saved, and says why", async () => {
  const { ha, panel, html } = await withCare("/people/sam/setup", { fail: { type: "htbw/people/caretakers/assign", code: "caretaker_minor" } });
  change(panel, { tag: "input", "data-care-minor": "", "data-person-id": "sam", value: "no", checked: true });
  change(panel, { tag: "input", "data-care-select": "kim", "data-person-id": "sam", checked: true });
  click(panel, SAVE);
  await settle();
  assert.deepEqual(careCalls(ha).map((c) => c.type), ["htbw/people/setup/update", "htbw/people/caretakers/assign"]);
  assert.match(html(), /role="alert" data-care-error>A minor can&#39;t be a caretaker of a Person\./);
  assert.deepEqual(panel._careDirty(), ["add:kim"], "the saved part is no longer unsaved; the refused part is kept");
});

test("switching between Overview and Setup keeps unsaved care choices", async () => {
  const { ha, panel, html } = await withCare("/people/sam/setup");
  change(panel, { tag: "input", "data-care-minor": "", "data-person-id": "sam", value: "no", checked: true });
  click(panel, { tag: "a", href: "/htbw/people/sam", "data-nav": "" });
  await settle();
  click(panel, { tag: "a", href: "/htbw/people/sam/setup", "data-nav": "" });
  await settle();
  assert.equal(panel._careSource.isDirty(), true, "not discarded by switching tabs");
  assert.match(html(), /id="care-minor-no"[^>]*checked> No/);
  assert.equal(careCalls(ha).length, 0);
});

test("leaving with an unsaved caretaker choice asks first, and discarding drops it", async () => {
  const { ha, panel } = await withCare("/people/sam/setup");
  click(panel, { tag: "button", "data-action": "care-grant", "data-relationship-id": "relationship~1", "data-person-id": "sam" });
  const log = answering(panel, LEAVE.DISCARD);
  click(panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.deepEqual(log.slice(0, 1), ["ask"], "the shared Unsaved changes dialog asks");
  assert.equal(careCalls(ha).length, 0, "discarding saves nothing");
  assert.equal(panel._careSource.isDirty(), false);
  assert.equal(lastPath, "/htbw/people", "then the navigation continues");
});

// DL-235 clause 18: Save and leave goes through the same save as the card's Save, so removing
// a caretaker asks first either way. Keeping the caretakers saves nothing and stays.
test("Save and leave asks before removing a caretaker, exactly as the card's Save does", async () => {
  const kept = await withCare("/people/sam/setup", { answer: false });
  change(kept.panel, { tag: "input", "data-care-select": "alex", "data-person-id": "sam", checked: false });
  const keptLog = answering(kept.panel, LEAVE.SAVE);
  lastPath = null;
  click(kept.panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.equal(keptLog[0], "ask", "the shared Unsaved changes dialog asks first");
  assert.deepEqual(kept.asked, ["Remove Alex as a caretaker?"], "then the removal itself is confirmed");
  assert.equal(careCalls(kept.ha).length, 0, "Keep caretakers saves nothing");
  assert.equal(kept.panel._careSource.isDirty(), true, "the choice is kept");
  assert.notEqual(lastPath, "/htbw/people", "and the page stays");

  const done = await withCare("/people/sam/setup");
  change(done.panel, { tag: "input", "data-care-select": "alex", "data-person-id": "sam", checked: false });
  answering(done.panel, LEAVE.SAVE);
  click(done.panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.deepEqual(done.asked, ["Remove Alex as a caretaker?"]);
  assert.deepEqual(careCalls(done.ha), [{ type: "htbw/people/caretakers/revoke", person_id: "sam", relationship_id: "relationship~1" }]);
  assert.equal(lastPath, "/htbw/people", "confirmed, saved, then the navigation continues");
});

// Entire Home > Setup (DL-235, DL-236) through the panel: each card has its own Save and its own
// source, the same path when leaving, and removing a role or a posture asks first either way.
// The backend's answer replaces the page; only the saved card's input is cleared.
async function withSettings({ fail = null, answer = true } = {}) {
  const opened = await openAt("/settings");
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  ha.settings = {
    available: true,
    permissions_available: true,
    guest_role: "guest",
    roles: [
      { role_id: "household", name: null, seeded: true, caretaker_eligible: true, people: [] },
      { role_id: "guest", name: null, seeded: true, caretaker_eligible: false, people: [] },
      { role_id: "role~a1", name: "Nanny", seeded: false, caretaker_eligible: false, people: [] },
    ],
    catalog: { refreshed_at: null, refresh_suggested: true },
    functions: [{ function: "lighting", category: "devices", applies: { view: true, control: true }, available: true, view: [], control: [] }],
    retired: [],
    postures: [
      { posture_id: "awake", name: null, default_name: "Awake", seeded: true, current_in: [] },
      { posture_id: "night", name: null, default_name: "Night", seeded: true, current_in: ["Den"] },
      { posture_id: "disrupted", name: null, default_name: "Disrupted", seeded: true, current_in: [] },
    ],
    posture_places: ["Den"],
    asset_types: [
      { type: "instrument", name: null, required: false, assets: 1 },
      { type: "type~1", name: "Rug", required: false, assets: 0 },
      { type: "other", name: null, required: true, assets: 0 },
    ],
    home: {
      vocabulary: [{ name: "Family", capability: "calendar", targets: [{ id: "c1", label: "Family", exists: true, available: true }] }],
      capabilities: { calendar: ["c1", "c2"].map((id) => ({ id, entity_id: `calendar.${id}`, kind: "entity", domain: "calendar", label: id, in_scope: true, exists: true, available: true, labels: [] })) },
      capability_ids: ["calendar"],
      capability_names: {},
      labels: [],
    },
    ai_source: { chosen: [], choices: [{ id: "p1", name: "Synthetic AI", source: "x", available: true }] },
  };
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/settings/roles/get") {
      ha.calls.push(msg);
      return structuredClone(ha.settings);
    }
    if (msg.type === "htbw/settings/home/save") {
      ha.calls.push(msg);
      if (ha.agentsExist && !msg.move_agents) {
        throw { code: "agents_move_unconfirmed" };
      }
      if (fail) {
        throw { code: fail };
      }
      if (msg.changes.ai_source) {
        ha.settings.ai_source.chosen = msg.changes.ai_source;
      }
      if (msg.changes.vocabulary) {
        ha.settings.home.vocabulary = msg.changes.vocabulary.map(({ name, capability, resources }) => ({ name, capability, targets: resources.map((id) => ({ id, label: id, exists: true, available: true })) }));
      }
      return structuredClone(ha.settings);
    }
    if (msg.type === "htbw/settings/capabilities/refresh") {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      ha.settings.functions = [
        ...ha.settings.functions,
        { function: "lock", category: "devices", applies: { view: true, control: true }, available: true, view: ["household"], control: [] },
      ];
      ha.settings.catalog = { refreshed_at: "2026-12-28T10:00:00+00:00", refresh_suggested: false };
      return { refresh: { new: ["lock"], returned: [], unavailable: [], changed: [], started: ["lock"] }, ...structuredClone(ha.settings) };
    }
    if (["roles", "postures", "asset_types"].some((card) => msg.type === `htbw/settings/${card}/save`)) {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      if (msg.type.includes("asset_types")) {
        ha.settings.asset_types = ha.settings.asset_types
          .filter((t) => !msg.retires.includes(t.type))
          .map((t) => (t.type in msg.renames ? { ...t, name: msg.renames[t.type] } : t));
        return structuredClone(ha.settings);
      }
      if (msg.type.includes("postures")) {
        ha.settings.postures = ha.settings.postures
          .filter((p) => !msg.retires.includes(p.posture_id))
          .map((p) => (p.posture_id in msg.renames ? { ...p, name: msg.renames[p.posture_id] } : p));
        return structuredClone(ha.settings);
      }
      ha.settings.roles = ha.settings.roles
        .filter((r) => !msg.retires.includes(r.role_id))
        .map((r) => (r.role_id in msg.renames ? { ...r, name: msg.renames[r.role_id] } : r))
        .map((r) => (r.role_id in msg.eligibility ? { ...r, caretaker_eligible: msg.eligibility[r.role_id] } : r));
      for (const [fn, ops] of Object.entries(msg.permissions)) {
        ha.settings.functions = ha.settings.functions.map((f) => (f.function === fn ? { ...f, ...ops } : f));
      }
      return structuredClone(ha.settings);
    }
    return original(msg);
  };
  opened.asked = [];
  panel._confirm = { ask: async (content) => (opened.asked.push(content.title), answer) };
  panel._settingsListOpen = true;
  await panel._loadData();
  await settle();
  return opened;
}
const settingsCalls = (ha) => ha.calls.filter((c) => c.type.startsWith("htbw/settings/"));
const settingsSaves = (ha) => settingsCalls(ha).filter((c) => c.type.endsWith("/save"));
const CARD_SAVE = (card) => ({ tag: "button", "data-action": "settings-save", "data-card": card });
const rename = (panel, card, id, value) =>
  panel._settingsName(Object.assign(new Element({ tag: "input", "data-settings-rename": id, "data-card": card }), { value }));

test("Settings: choosing roles for a function is unsaved until that card's Save, then read back", async () => {
  const { ha, panel, html } = await withSettings();
  assert.match(html(), /data-function="lighting"/);
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "guest", checked: true });
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "household", checked: true });
  assert.equal(settingsSaves(ha).length, 0, "choosing sends nothing");
  assert.equal(panel._settingsSources.permissions.isDirty(), true);
  assert.equal(panel._settingsSources.roles.isDirty(), false, "only the permissions card is changed");
  click(panel, CARD_SAVE("permissions"));
  await settle();
  assert.deepEqual(settingsSaves(ha), [{ type: "htbw/settings/roles/save", adds: {}, renames: {}, retires: [], permissions: { lighting: { view: ["guest", "household"] } }, eligibility: {}, placements: {} }]);
  assert.match(html(), /data-role-id="guest" aria-label="Can view: Lighting, Guest" checked> Guest/);
  assert.match(html(), /data-settings-saved="permissions"/);
  assert.equal(panel._settingsSources.permissions.isDirty(), false);
});

test("Settings: each card saves on its own and clears only its own changes", async () => {
  const { ha, panel, html } = await withSettings();
  rename(panel, "roles", "guest", "Visitor");
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "control", "data-role-id": "household", checked: true });
  rename(panel, "postures", "night", "Sleep");
  for (const card of ["roles", "permissions", "postures"]) {
    assert.equal(panel._settingsSources[card].isDirty(), true, `${card} is changed`);
  }
  // Saving Roles sends only the role change; the other two cards keep their input.
  click(panel, CARD_SAVE("roles"));
  await settle();
  assert.deepEqual(settingsSaves(ha), [{ type: "htbw/settings/roles/save", adds: {}, renames: { guest: "Visitor" }, retires: [], permissions: {}, eligibility: {} }]);
  assert.equal(panel._settingsSources.roles.isDirty(), false);
  assert.equal(panel._settingsSources.permissions.isDirty(), true, "permissions are not saved by Roles");
  assert.equal(panel._settingsSources.postures.isDirty(), true, "postures are not saved by Roles");
  assert.match(html(), /class="button accent" data-action="settings-save" data-card="postures"/);
  // Saving Room Postures sends only the posture vocabulary, through its own command.
  click(panel, CARD_SAVE("postures"));
  await settle();
  assert.deepEqual(settingsSaves(ha)[1], { type: "htbw/settings/postures/save", adds: {}, renames: { night: "Sleep" }, retires: [] });
  assert.equal(panel._settingsSources.permissions.isDirty(), true, "still not saved");
  // Discarding one card drops only that card's input.
  panel._settingsSources.permissions.discard();
  assert.equal(panel._settingsSources.permissions.isDirty(), false);
  assert.equal(settingsSaves(ha).length, 2);
});

test("BW-REQ-2418, BW-REQ-2393: Settings: each Home entry saves the Home's vocabulary on its own", async () => {
  const { ha, panel, html, asked } = await withSettings();
  rename(panel, "roles", "guest", "Visitor");
  panel._chooseOption("gt:0", "c2");
  assert.equal(settingsSaves(ha).length, 0, "choosing sends nothing");
  assert.equal(panel._setupSource.isDirty(), true);
  assert.ok(panel._departing("/people").includes(panel._setupSource), "leaving Settings asks about it");
  await panel._saveGroup(0);
  await settle();
  const family = { name: "Family", capability: "calendar", resources: ["c1", "c2"] };
  assert.deepEqual(settingsSaves(ha), [{ type: "htbw/settings/home/save", changes: { vocabulary: [family] } }]);
  assert.deepEqual(asked, []);
  assert.equal(panel._setupSource.isDirty(), false);
  assert.equal(panel._settingsSources.roles.isDirty(), true, "Roles keeps its input");
  // A new entry, then Save when leaving.
  click(panel, { tag: "button", "data-action": "add-group" });
  change(panel, { tag: "select", "data-group-capability": "1", value: "calendar" });
  panel._editForm((form) => ({ groups: form.groups.map((g, n) => (n === 1 ? { ...g, name: "Trash day" } : g)) }));
  panel._chooseOption("gt:1", "c2");
  assert.equal(await panel._setupSource.save(), true);
  assert.deepEqual(settingsSaves(ha)[1].changes.vocabulary, [family, { name: "Trash day", capability: "calendar", resources: ["c2"] }]);
  // Delete removes the saved entry at once.
  click(panel, { tag: "button", "data-action": "remove-group", "data-group": "0" });
  await settle();
  assert.deepEqual(settingsSaves(ha)[2].changes.vocabulary.map((g) => g.name), ["Trash day"]);
  assert.match(html(), /id="vocabulary-feedback"[^>]*>Family was removed\./);
});

test("Settings: a refused Home entry keeps its input and says why", async () => {
  const { panel, html } = await withSettings({ fail: "home_resource_not_offered" });
  panel._chooseOption("gt:0", "c2");
  assert.equal(await panel._saveGroup(0), false);
  assert.match(html(), /id="group-0-feedback"[^>]*>Something chosen can&#39;t be used for the home\./);
  assert.equal(panel._setupSource.isDirty(), true);
});

test("Settings: Cancel discards only its own card; eligibility and both permission lists save with their card", async () => {
  const { ha, panel, html } = await withSettings();
  rename(panel, "roles", "guest", "Visitor");
  change(panel, { tag: "input", "data-settings-eligible": "role~a1", "data-card": "roles", checked: true });
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "household", checked: true });
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "control", "data-role-id": "role~a1", checked: true });
  // Cancel on Function permissions drops both lists' choices, and nothing of Roles.
  click(panel, { tag: "button", "data-action": "settings-cancel", "data-card": "permissions" });
  assert.equal(panel._settingsSources.permissions.isDirty(), false);
  assert.equal(panel._settingsSources.roles.isDirty(), true, "Roles keeps its input");
  assert.equal(settingsSaves(ha).length, 0, "Cancel saves nothing");
  // Both lists change, and one Save sends both together.
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "household", checked: true });
  change(panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "control", "data-role-id": "role~a1", checked: true });
  click(panel, CARD_SAVE("permissions"));
  await settle();
  assert.deepEqual(settingsSaves(ha)[0].permissions, { lighting: { view: ["household", "role~a1"], control: ["role~a1"] } }, "whoever may control may view (DL-276)");
  assert.equal(panel._settingsSources.roles.isDirty(), true, "still not saved by Function permissions");
  // Ticking eligibility back to its saved value is no change; ticking it again is.
  change(panel, { tag: "input", "data-settings-eligible": "role~a1", "data-card": "roles", checked: false });
  change(panel, { tag: "input", "data-settings-eligible": "role~a1", "data-card": "roles", checked: true });
  click(panel, CARD_SAVE("roles"));
  await settle();
  assert.deepEqual(settingsSaves(ha)[1], { type: "htbw/settings/roles/save", adds: {}, renames: { guest: "Visitor" }, retires: [], permissions: {}, eligibility: { "role~a1": true } });
  assert.match(html(), /data-settings-eligible="role~a1"[^>]*checked>/);
  // Cancel on Roles drops only Roles.
  rename(panel, "roles", "household", "Family");
  click(panel, { tag: "button", "data-action": "settings-cancel", "data-card": "roles" });
  assert.equal(panel._settingsSources.roles.isDirty(), false);
});

test("Settings: Refresh Capabilities shows what it found and what it started, and keeps unsaved input", async () => {
  const { ha, panel, html } = await withSettings();
  rename(panel, "roles", "guest", "Visitor");
  click(panel, { tag: "button", "data-action": "settings-refresh", "data-card": "permissions" });
  await settle();
  assert.deepEqual(settingsCalls(ha).map((c) => c.type).filter((t) => t.endsWith("/refresh")), ["htbw/settings/capabilities/refresh"]);
  assert.equal(settingsSaves(ha).length, 0, "a refresh saves no card");
  assert.match(html(), /data-refresh-result><p class="success">Refreshed: 1 new\.<\/p><ul class="care-list"><li>New, waiting for your review: Lock<\/li><li>Now permitted for Household \(locks, alarm panels, doors and gates: view only\): Lock<\/li>/);
  assert.match(html(), /<li class="settings-capability" data-function="lock"/);
  const ticked = [...html().matchAll(/data-settings-permission="lock" data-operation="(\w+)" data-role-id="([^"]+)"[^>]*checked/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(ticked, [["view", "household"]], "DL-251: only Household, and a lock with view only");
  assert.equal(panel._settingsSources.roles.isDirty(), true, "the Roles card keeps its input");
  const refused = await withSettings({ fail: "not_authorized" });
  click(refused.panel, { tag: "button", "data-action": "settings-refresh", "data-card": "permissions" });
  await settle();
  assert.match(refused.html(), /data-settings-error="permissions">Only an administrator can change these settings\./);
});

test("Settings: leaving with several cards changed saves each through its own Save", async () => {
  const { ha, panel } = await withSettings();
  rename(panel, "roles", "guest", "Visitor");
  rename(panel, "postures", "night", "Sleep");
  answering(panel, LEAVE.SAVE);
  click(panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.deepEqual(
    settingsSaves(ha).map((c) => c.type),
    ["htbw/settings/roles/save", "htbw/settings/postures/save"],
  );
  assert.equal(lastPath, "/htbw/people", "both saved, then the navigation continues");

  const discarded = await withSettings();
  rename(discarded.panel, "roles", "guest", "Visitor");
  change(discarded.panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "guest", checked: true });
  answering(discarded.panel, LEAVE.DISCARD);
  click(discarded.panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.equal(settingsSaves(discarded.ha).length, 0, "Discard saves nothing");
  assert.equal(discarded.panel._settingsSources.roles.isDirty(), false);
  assert.equal(discarded.panel._settingsSources.permissions.isDirty(), false);
});

test("Settings: removing a role or a posture asks first, from Save and from Save and leave alike", async () => {
  const kept = await withSettings({ answer: false });
  click(kept.panel, { tag: "button", "data-action": "settings-retire", "data-card": "roles", "data-item-id": "role~a1" });
  answering(kept.panel, LEAVE.SAVE);
  click(kept.panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.deepEqual(kept.asked, ["Remove the Nanny role?"]);
  assert.equal(settingsSaves(kept.ha).length, 0, "Keep role saves nothing");
  assert.equal(kept.panel._settingsSources.roles.isDirty(), true);
  assert.notEqual(lastPath, "/htbw/people", "and the page stays");

  const done = await withSettings();
  click(done.panel, { tag: "button", "data-action": "settings-retire", "data-card": "roles", "data-item-id": "role~a1" });
  click(done.panel, CARD_SAVE("roles"));
  await settle();
  assert.deepEqual(done.asked, ["Remove the Nanny role?"]);
  assert.deepEqual(settingsSaves(done.ha).map((c) => c.retires), [["role~a1"]]);
  assert.ok(!done.html().includes('data-role="role~a1"'));

  const posture = await withSettings({ answer: false });
  // The current posture of a Place offers no Remove; another one asks first.
  assert.ok(!posture.html().includes('data-action="settings-retire" data-card="postures" data-item-id="night"'));
  click(posture.panel, { tag: "button", "data-action": "settings-retire", "data-card": "postures", "data-item-id": "disrupted" });
  answering(posture.panel, LEAVE.SAVE);
  click(posture.panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.deepEqual(posture.asked, ["Remove the Disrupted posture?"]);
  assert.equal(settingsSaves(posture.ha).length, 0, "Keep posture saves nothing");
});

test("Settings: asset types are renamed, added and removed on their own card, and one in use stays", async () => {
  const { ha, panel, html, asked } = await withSettings();
  const page = html();
  const order = ["settings-postures-title", "settings-asset-types-title"].map((id) => page.indexOf(`id="${id}"`));
  assert.ok(order[0] > 0 && order[0] < order[1]);
  const removes = (id) => html().includes(`data-action="settings-retire" data-card="asset_types" data-item-id="${id}"`);
  assert.deepEqual(["instrument", "type~1", "other"].map(removes), [false, true, false]);
  rename(panel, "asset_types", "instrument", "Music");
  click(panel, { tag: "button", "data-action": "settings-add", "data-card": "asset_types" });
  assert.match(html(), /data-type-new="new:\d+"/);
  click(panel, { tag: "button", "data-action": "settings-retire", "data-card": "asset_types", "data-item-id": "type~1" });
  const key = html().match(/data-type-new="(new:\d+)"/)[1];
  panel._settingsName(Object.assign(new Element({ tag: "input", "data-settings-new": key, "data-card": "asset_types" }), { value: "Clock" }));
  click(panel, CARD_SAVE("asset_types"));
  await settle();
  assert.deepEqual(asked, ["Remove the Rug type?"]);
  assert.deepEqual(settingsSaves(ha), [{ type: "htbw/settings/asset_types/save", adds: { [key]: "Clock" }, renames: { instrument: "Music" }, retires: ["type~1"] }]);
  assert.match(html(), /value="Music" data-settings-rename="instrument"/);
  assert.equal(panel._settingsSources.asset_types.isDirty(), false);
});

test("Settings: a refused save is shown on its card, keeps the choices, and the page is read again", async () => {
  const { ha, panel, html } = await withSettings({ fail: "roles_not_saved" });
  click(panel, { tag: "button", "data-action": "settings-add", "data-card": "roles" });
  panel._settingsName(Object.assign(new Element({ tag: "input", "data-settings-new": "new:1", "data-card": "roles" }), { value: "Cleaner" }));
  click(panel, CARD_SAVE("roles"));
  await settle();
  assert.deepEqual(settingsSaves(ha).map((c) => c.adds), [{ "new:1": "Cleaner" }]);
  assert.match(html(), /role="alert" id="settings-roles-error" data-settings-error="roles">/);
  assert.equal(panel._settingsSources.roles.isDirty(), true, "the unsaved choice is kept");
  assert.ok(settingsCalls(ha).filter((c) => c.type.endsWith("/get")).length >= 2, "read again");
});

test("Settings: an administrator only; another household member is offered nothing", async () => {
  const { ha, html } = await openAt("/settings", { isAdmin: false });
  await settle();
  assert.match(html(), /data-settings-admin-only/);
  assert.equal(settingsCalls(ha).length, 0, "nothing is read for a non-administrator");
});

// --- Concierge: Persona, Minor instructions and conversation agent (WP-83, DL-243) --------------
async function withConcierge(path, { fail = null, isAdmin = true, view = {} } = {}) {
  const opened = await openAt(path, { isAdmin });
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  ha.concierge = {
    available: true,
    persona: "Suggested.",
    default_persona: "Suggested.",
    minor: true,
    minor_instructions: "Be patient.",
    default_minor_instructions: "Be patient.",
    voice: {
      chosen: "e1|en|gone",
      choices: [
        { id: "e1|en|amy", engine: "Local voices", name: "Amy", available: true },
        { id: "e2|en|", engine: "Simple", name: null, available: true },
        { id: "e1|en|gone", engine: null, name: "gone", available: false },
      ],
    },
    agent: { status: "ready", source: "OpenAI", problem: null },
    ...view,
  };
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/concierge/get") {
      ha.calls.push(msg);
      return structuredClone(ha.concierge);
    }
    if (msg.type === "htbw/concierge/save") {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      for (const [field, text] of Object.entries(msg.changes)) {
        if (field === "voice") {
          ha.concierge.voice = { ...ha.concierge.voice, chosen: text };
          continue;
        }
        ha.concierge[field] = text ?? ha.concierge[`default_${field}`] ?? "Alex";
      }
      if (msg.apply) {
        ha.concierge.agent = { status: "ready", source: "OpenAI", problem: null };
      }
      return structuredClone(ha.concierge);
    }
    return original(msg);
  };
  await panel._loadData();
  await settle();
  return opened;
}
const conciergeSaves = (ha) => ha.calls.filter((c) => c.type === "htbw/concierge/save");
const type = (panel, field, value) =>
  panel._onInput({ target: Object.assign(new Element({ tag: "textarea", "data-concierge-text": field }), { value }) });
const press = (panel, action, extra = {}) => click(panel, { tag: "button", "data-action": `concierge-${action}`, ...extra });

test("BW-REQ-2398, BW-REQ-2405: a Persona is unsaved until Save, says where it goes, and is saved once", async () => {
  const { ha, panel, html } = await withConcierge("/people/alex/setup");
  assert.match(html(), /<label class="care-heading" for="concierge-persona" title="Think of this as your personal Concierge&#39;s job description\.">Persona<\/label>/);
  assert.match(html(), /id="concierge-disclosure">The text above is sent to your AI provider with each question, and Home Assistant administrators can read it\./);
  assert.match(html(), /data-concierge-text="minor_instructions"/);
  assert.ok(!html().includes("data-concierge-status"), "DL-272: an agent that is ready needs no attention");
  type(panel, "persona", "Be formal.");
  assert.equal(conciergeSaves(ha).length, 0, "typing sends nothing");
  assert.equal(panel._conciergeSource.isDirty(), true);
  press(panel, "save");
  await settle();
  assert.deepEqual(conciergeSaves(ha), [{ type: "htbw/concierge/save", person_id: "alex", changes: { persona: "Be formal." }, apply: false }]);
  assert.match(html(), /data-concierge-saved/);
  assert.equal(panel._conciergeSource.isDirty(), false);
  // Restore Suggested Default is unsaved input too, and is saved as the suggestion itself.
  press(panel, "restore", { "data-field": "persona" });
  assert.equal(conciergeSaves(ha).length, 1);
  assert.match(html(), />\nSuggested\.<\/textarea>/);
  press(panel, "save");
  await settle();
  assert.deepEqual(conciergeSaves(ha)[1].changes, { persona: null });
});

test("DL-272: Personal Concierge shows only what applies: nothing without AI Conversation, no voice without voices", async () => {
  const none = await withConcierge("/people/alex/setup", { view: { agent: { status: "not_permitted", source: null, problem: null } } });
  assert.ok(!none.html().includes("concierge-title"));
  const silent = await withConcierge("/people/alex/setup", { view: { voice: { chosen: null, choices: [] } } });
  assert.match(silent.html(), /data-concierge-text="persona"/);
  assert.ok(!silent.html().includes('id="concierge-voice"'));
});

test("DL-272: Accept all suggestions sends exactly what is new, keeps unsaved input, and a filter shows what is new", async () => {
  const { ha, panel, html } = await withSettings();
  ha.settings.functions = [
    { ...ha.settings.functions[0], new: false },
    { function: "lock", category: "devices", scopes: ["place"], new: true, applies: { view: true, control: true }, available: true, view: ["household"], control: [] },
  ];
  click(panel, { tag: "button", "data-action": "settings-refresh", "data-card": "permissions" });
  await settle();
  ha.settings.functions = ha.settings.functions.slice(0, 2);
  panel._data = { key: "settings", state: { ...panel._data.state, data: structuredClone(ha.settings) } };
  panel._settings = { ...panel._settings, refreshed: null };
  rename(panel, "roles", "guest", "Visitor");
  click(panel, { tag: "button", "data-action": "settings-filter", "data-card": "permissions", "data-filter": "new" });
  assert.match(html(), /class="settings-capability" data-function="lock"/);
  assert.ok(!html().includes('class="settings-capability" data-function="lighting"'));
  assert.equal(settingsSaves(ha).length, 0, "a filter saves nothing");
  click(panel, { tag: "button", "data-action": "settings-accept", "data-card": "permissions" });
  await settle();
  assert.deepEqual(settingsSaves(ha), [{ type: "htbw/settings/roles/save", adds: {}, renames: {}, retires: [], permissions: {}, eligibility: {}, accept: ["lock"] }]);
  assert.match(html(), /data-capabilities-accepted>Suggestions accepted\./);
  assert.match(html(), /data-function="lighting"/, "the whole list again");
  assert.equal(panel._settingsSources.roles.isDirty(), true, "another card's input stays unsaved");
  const refused = await withSettings({ fail: "not_authorized" });
  click(refused.panel, { tag: "button", "data-action": "settings-accept", "data-card": "permissions" });
  await settle();
  assert.match(refused.html(), /data-settings-error="permissions">Only an administrator/);
});

test("BW-REQ-2396: Guest has a Persona and no Minor instructions; leaving with one unsaved asks first", async () => {
  const { ha, panel, html } = await withConcierge("/people/~guest/setup", { view: { minor: false } });
  assert.ok(ha.calls.some((c) => c.type === "htbw/concierge/get" && c.person_id === null));
  assert.ok(!html().includes('data-concierge-text="minor_instructions"'));
  type(panel, "persona", "Be brief.");
  const asked = answering(panel, LEAVE.SAVE);
  click(panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.equal(asked[0], "ask");
  assert.deepEqual(conciergeSaves(ha), [{ type: "htbw/concierge/save", person_id: null, changes: { persona: "Be brief." }, apply: false }]);
  assert.equal(lastPath, "/htbw/people");
});

test("a refused Persona keeps the words typed and says why, as text and never as markup", async () => {
  const { panel, html } = await withConcierge("/people/alex/setup", { fail: "persona_template" });
  type(panel, "persona", "</textarea><img src=x> {{ states }}");
  press(panel, "save");
  await settle();
  assert.match(html(), /role="alert" tabindex="-1" data-concierge-error>The text can&#39;t contain \{\{/);
  assert.match(html(), /&lt;\/textarea&gt;&lt;img src=x&gt; \{\{ states \}\}<\/textarea>/);
  assert.ok(!html().includes("<img src=x>"));
  assert.equal(panel._conciergeSource.isDirty(), true);
  press(panel, "cancel");
  assert.equal(panel._conciergeSource.isDirty(), false);
});

test("BW-REQ-2402: an agent changed in Home Assistant is shown, and only Apply again replaces it", async () => {
  const { ha, panel, html } = await withConcierge("/people/alex/setup", {
    view: { agent: { status: "changed_in_home_assistant", source: "OpenAI", problem: null } },
  });
  assert.match(html(), /was changed in Home Assistant, and that change was left alone/);
  type(panel, "persona", "Not saved yet.");
  press(panel, "apply");
  await settle();
  assert.deepEqual(conciergeSaves(ha), [{ type: "htbw/concierge/save", person_id: "alex", changes: {}, apply: true }]);
  assert.ok(!html().includes("data-concierge-status"), "applied: nothing left to fix");
  assert.ok(!html().includes('data-action="concierge-apply"'));
  assert.equal(panel._conciergeSource.isDirty(), true, "words still being typed are kept");
});

test("BW-REQ-2365: a preferred voice is chosen from Home Assistant's own; a missing one is kept and said to be gone", async () => {
  const { ha, panel, html } = await withConcierge("/people/alex/setup");
  assert.match(html(), /<option value="e1\|en\|gone" selected>gone \(no longer available\)<\/option>/);
  assert.match(html(), /<optgroup label="Local voices"><option value="e1\|en\|amy">Amy<\/option><\/optgroup>/);
  assert.equal(panel._conciergeSource.isDirty(), false, "a missing voice is not a change");
  change(panel, { tag: "select", "data-concierge-voice": "", value: "e1|en|amy" });
  assert.equal(conciergeSaves(ha).length, 0);
  press(panel, "save");
  await settle();
  change(panel, { tag: "select", "data-concierge-voice": "", value: "" });
  press(panel, "save");
  await settle();
  assert.deepEqual(conciergeSaves(ha).map((c) => c.changes), [{ voice: "e1|en|amy" }, { voice: null }]);
});

// The backend says whether the viewer may change the page (DL-262): the Person or a caretaker.
const mayChange = async ({ ha, panel }) => {
  const original = ha.hass.callWS;
  ha.hass.callWS = async (msg) => {
    const result = await original(msg);
    const care = { available: true, can_change: true, setup: { household_role: null, minor: false }, caretakers: [], caretaker_of: [], roles: [], candidates: [], consent_operations: [] };
    return msg.type === "htbw/people/get" ? { ...result, care } : result;
  };
  await panel._loadData();
  await settle();
};

test("DL-262: the Personal Concierge is offered to whoever the backend lets change the page", async () => {
  const opened = await withConcierge("/people/alex/setup", { isAdmin: false });
  assert.ok(!opened.html().includes("concierge-title"), "not to anybody else");
  await mayChange(opened);
  assert.match(opened.html(), /id="concierge-title"/);
  type(opened.panel, "persona", "Mine.");
  press(opened.panel, "save");
  await settle();
  assert.equal(conciergeSaves(opened.ha).length, 1);
  const guest = await withConcierge("/people/~guest/setup", { isAdmin: false });
  assert.ok(!guest.ha.calls.some((c) => c.type.startsWith("htbw/concierge/")), "Guest's is an administrator's");
});

test("DL-291: a name and web search are ticked, then saved with the card", async () => {
  const none = await withConcierge("/people/alex/setup");
  assert.ok(!none.html().includes("data-concierge-tick"), "nothing that doesn't apply");
  const { ha, panel, html } = await withConcierge("/people/alex/setup", { view: { minor: false, by_name: false, preferred_name: "Alex", web_search: true } });
  const tick = (field, checked) => panel._onChange({ target: Object.assign(new Element({ tag: "input", "data-concierge-tick": field }), { checked }) });
  assert.match(html(), /sent to your AI provider with each question/);
  assert.ok(!html().includes("concierge-preferred_name"));
  tick("by_name", true);
  assert.match(html(), /<label for="concierge-preferred_name">My preferred name<\/label><input type="text"[^>]*value="Alex"/);
  panel._onInput({ target: Object.assign(new Element({ tag: "input", "data-concierge-text": "preferred_name" }), { value: " Al " }) });
  tick("web_search", false);
  press(panel, "save");
  await settle();
  assert.deepEqual(conciergeSaves(ha)[0].changes, { web_search: false, by_name: true, preferred_name: "Al" });
  assert.equal(panel._conciergeSource.isDirty(), false);
  const minor = await withConcierge("/people/alex/setup", { view: { minor_locked: true, by_name: null, web_search: false } });
  assert.match(minor.html(), /data-concierge-tick="web_search"[^>]* disabled>/);
});

test("DL-302: the music choices are ticked, kept beside a new playlist, and saved together", async () => {
  const opened = await openAt("/people/alex/setup", { isAdmin: true });
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  const talk = { say: true, music: true, room: true, first: false };
  const saves = [];
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/people/playlist/save") {
      saves.push(msg);
    }
    return msg.type.startsWith("htbw/people/playlist/")
      ? { offered: true, playlist: null, choices: [{ uri: "u", name: "Calm" }], talk: { ...talk, ...msg.talk }, follow_after: { high: 10, moderate: 45, low: 120 }, follow_choices: [10, 20, 45] }
      : original(msg);
  };
  await panel._loadPlaylist();
  const tick = (name, checked) => panel._onChange({ target: Object.assign(new Element({ tag: "input", "data-music-talk": name }), { checked }) });
  tick("room", false);
  panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-my-playlist": "" }), { value: "u" }) });
  tick("first", true);
  panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-music-follow": "moderate" }), { value: "20" }) });
  assert.equal(panel._playlistSource.isDirty(), true);
  await panel._savePlaylist();
  assert.deepEqual(saves, [{ type: "htbw/people/playlist/save", person_id: saves[0].person_id, uri: "u", talk: { say: true, music: true, room: false, first: true }, follow_after: { high: 10, moderate: 20, low: 120 } }]);
  tick("say", false);
  panel._discardPlaylist();
  assert.equal(panel._playlistSource.isDirty(), false);
});

test("DL-303: an administrator chooses Guest's music on Guest's page, and nobody else is asked about it", async () => {
  const answer = { offered: true, playlist: null, choices: [{ uri: "u", name: "Calm" }], talk: { say: true, music: true, room: true, first: false } };
  for (const isAdmin of [true, false]) {
    const { ha, panel, html } = await openAt("/people/~guest/setup", { isAdmin });
    const original = ha.hass.callWS;
    const asked = [];
    ha.hass.callWS = async (msg) => {
      if (!msg.type.startsWith("htbw/people/playlist/")) {
        return original(msg);
      }
      asked.push(msg);
      return answer;
    };
    await panel._loadPlaylist();
    assert.equal(html().includes("data-my-playlist"), isAdmin);
    if (!isAdmin) {
      assert.deepEqual(asked, []);
      continue;
    }
    panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-my-playlist": "" }), { value: "u" }) });
    await panel._savePlaylist();
    assert.deepEqual(asked, [
      { type: "htbw/people/playlist/get", person_id: null },
      { type: "htbw/people/playlist/save", person_id: null, uri: "u" },
    ]);
  }
});

test("DL-291: the web search box of the home is unsaved until Save", async () => {
  const { ha, panel, html } = await withSettings();
  ha.settings.ai_source = { chosen: ["p1"], web_search: false, choices: [{ id: "p1", name: "Synthetic AI", source: "x", available: true, web_search: true }] };
  await panel._loadData();
  await settle();
  panel._onChange({ target: Object.assign(new Element({ tag: "input", "data-settings-web": "" }), { checked: true }) });
  assert.match(html(), /data-settings-web[^>]* checked>/);
  click(panel, CARD_SAVE("ai_source"));
  await settle();
  assert.deepEqual(settingsSaves(ha).map((c) => c.changes), [{ web_search: true }]);
});

test("BW-REQ-2403: a new AI source moves the agents only after the household confirms", async () => {
  const pick = (panel) => change(panel, { tag: "select", "data-settings-choice": "ai_source", value: "p1" });
  const kept = await withSettings({ answer: false });
  kept.ha.agentsExist = true;
  pick(kept.panel);
  click(kept.panel, CARD_SAVE("ai_source"));
  await settle();
  assert.deepEqual(kept.asked, ["Change the home's AI source?"]);
  assert.equal(settingsSaves(kept.ha).length, 1, "not sent again");
  assert.match(kept.html(), /The AI source wasn&#39;t changed\./);
  assert.equal(kept.panel._settingsSources.ai_source.isDirty(), true);
  const moved = await withSettings();
  moved.ha.agentsExist = true;
  pick(moved.panel);
  click(moved.panel, CARD_SAVE("ai_source"));
  await settle();
  assert.deepEqual(settingsSaves(moved.ha).map((c) => c.move_agents), [undefined, true]);
  assert.equal(moved.panel._settingsSources.ai_source.isDirty(), false);
});

// --- What is a Person's own (WP-25, DL-139, DL-247) ---------------------------------------------
const OWN = (id, label, domain = "calendar") => ({ id, entity_id: `${domain}.${id}`, kind: "entity", domain, label, in_scope: true, exists: true, available: true, eligible: true, labels: [] });
async function withConnections(path, { fail = null, isAdmin = false, view = {} } = {}) {
  const opened = await openAt(path, { isAdmin });
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  const missing = { id: "gone", label: null, exists: false, available: false };
  ha.connections = {
    available: true,
    access: "self",
    caretaker_managed: false,
    vocabulary: [{ name: "Work", capability: "calendar", targets: [missing] }],
    capabilities: { calendar: [OWN("c1", "<b>Office</b>"), OWN("c2", "Trips")], mail: [OWN("m1", "Inbox", "sensor")] },
    capability_ids: ["calendar", "mail"],
    capability_names: {},
    labels: [],
    ...view,
  };
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/people/connections/get") {
      ha.calls.push(msg);
      return structuredClone(msg.person_id === "alex" ? ha.connections : { available: true, access: "none" });
    }
    if (msg.type === "htbw/people/connections/save") {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      const known = [missing, ...Object.values(ha.connections.capabilities).flat()];
      ha.connections.vocabulary = msg.vocabulary.map(({ name, capability, resources }) => ({ name, capability, targets: resources.map((id) => known.find((o) => o.id === id)) }));
      return structuredClone(ha.connections);
    }
    return original(msg);
  };
  await panel._loadData();
  await settle();
  return opened;
}
const connectionSaves = (ha) => ha.calls.filter((c) => c.type === "htbw/people/connections/save");

test("BW-REQ-2417, BW-REQ-2389: a Person sets up their own in the Room pattern; a missing one stays and is said to be gone", async () => {
  const { ha, panel, html } = await withConnections("/people/alex/setup");
  assert.match(html(), /Personal vocabulary/);
  assert.match(html(), /What do you call this\?/);
  assert.match(html(), /No longer in Home Assistant/);
  assert.match(html(), /&lt;b&gt;Office&lt;\/b&gt;/);
  assert.ok(!html().includes("data-show-all"), "everything offered is theirs to choose");
  assert.equal(panel._setupSource.isDirty(), false);
  panel._chooseOption("gt:0", "c1");
  assert.equal(connectionSaves(ha).length, 0, "a choice is unsaved until Save");
  assert.equal(panel._setupSource.isDirty(), true);
  assert.equal(await panel._saveGroup(0), true);
  const work = { name: "Work", capability: "calendar", resources: ["gone", "c1"] };
  assert.deepEqual(connectionSaves(ha), [{ type: "htbw/people/connections/save", person_id: "alex", vocabulary: [work] }]);
  assert.match(html(), /class="success"[^>]*id="group-0-feedback"/);
  assert.equal(panel._setupSource.isDirty(), false);
  // Another entry, for another capability, then the first removed.
  click(panel, { tag: "button", "data-action": "add-group" });
  change(panel, { tag: "select", "data-group-capability": "1", value: "mail" });
  panel._editForm((form) => ({ groups: form.groups.map((g, n) => (n === 1 ? { ...g, name: "My email" } : g)) }));
  panel._chooseOption("gt:1", "m1");
  assert.equal(await panel._setupSource.save(), true);
  const email = { name: "My email", capability: "mail", resources: ["m1"] };
  assert.deepEqual(connectionSaves(ha)[1].vocabulary, [work, email]);
  click(panel, { tag: "button", "data-action": "remove-group", "data-group": "0" });
  await settle();
  assert.deepEqual(connectionSaves(ha)[2].vocabulary, [email]);
  assert.match(html(), /id="vocabulary-feedback"[^>]*>Work was removed\./);
});

test("BW-REQ-2406: an administrator sets up another Person's own, worded about that Person", async () => {
  const { ha, panel, html } = await withConnections("/people/alex/setup", { isAdmin: true, view: { access: "administrator" } });
  assert.match(html(), /What is Alex(&#39;|')s own rather than the home/);
  assert.match(html(), /say what Alex calls it/);
  panel._chooseOption("gt:0", "c1");
  assert.equal(await panel._saveGroup(0), true);
  assert.equal(connectionSaves(ha)[0].person_id, "alex");
});

test("BW-REQ-2406: anybody else is told only who can see these", async () => {
  const { panel, html } = await withConnections("/people/sam/setup");
  assert.match(html(), /data-connections-private>Sam&#39;s own devices and services are private\. Only Sam, their caretakers and an administrator can see/);
  assert.ok(!html().includes("Personal vocabulary") && !html().includes('data-action="add-group"'));
  assert.equal(panel._form, null, "there is nothing to edit");
});

test("leaving with an unsaved personal entry asks first, and a refused save keeps the choice", async () => {
  const { panel, html } = await withConnections("/people/alex/setup", { fail: "connection_not_offered" });
  panel._chooseOption("gt:0", "c1");
  const asked = answering(panel, LEAVE.SAVE);
  click(panel, { tag: "a", href: "/htbw/people", "data-nav": "" });
  await settle();
  assert.equal(asked[0], "ask");
  assert.notEqual(lastPath, "/htbw/people");
  assert.match(html(), /id="group-0-feedback"[^>]*>Something chosen can&#39;t be used for this Person any more\./);
  assert.equal(panel._setupSource.isDirty(), true);
  panel._setupSource.discard();
  assert.equal(panel._setupSource.isDirty(), false);
});

test("BW-REQ-2342: with no permission nothing is offered and what is kept isn't shown; a Minor is told why", async () => {
  const nothing = { capabilities: {}, capability_ids: [] };
  const none = await withConnections("/people/alex/setup", { view: { ...nothing, vocabulary: [] } });
  assert.match(none.html(), /data-connections-not-permitted>There is nothing you can set up yet/);
  const lost = await withConnections("/people/alex/setup", { view: nothing });
  assert.match(lost.html(), /data-connections-not-permitted>There is nothing you can set up yet/);
  assert.ok(!lost.html().includes('data-form="group"'), "DL-272: a capability that isn't available isn't shown");
  const minor = await withConnections("/people/alex/setup", { view: { capabilities: {}, capability_ids: ["calendar"], caretaker_managed: true } });
  assert.match(minor.html(), /data-connections-managed>A caretaker or an administrator sets these up for you\./);
  assert.match(minor.html(), /<dt>Work /, "what is theirs is still shown");
  for (const action of ["add-group", "remove-group"]) {
    assert.ok(!minor.html().includes(`data-action="${action}"`), "changing it is not offered");
  }
});

// --- Remove BehavesWell Setup (DL-228, BW-REQ-2296, BW-REQ-2297) --------------------------------
async function withReset({ offered = true, fail = null, outstanding = false, answer = true } = {}) {
  const opened = await openAt("/people/alex/setup", { isAdmin: true });
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  let done = false;
  opened.asked = [];
  panel._confirm = { ask: async (content) => (opened.asked.push(content), answer) };
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/people/setup/reset") {
      ha.calls.push(msg);
      if (fail) {
        throw { code: fail };
      }
      done = true;
      return { voice_deletion_outstanding: outstanding };
    }
    const result = await original(msg);
    if (msg.type !== "htbw/people/get") {
      return result;
    }
    return { ...result, reset_offered: offered && !done };
  };
  await panel._loadData();
  await settle();
  opened.press = async () => {
    click(panel, { tag: "button", "data-action": "reset-setup", "data-person-id": "alex" });
    await settle();
    await settle();
  };
  opened.resets = () => ha.calls.filter((c) => c.type === "htbw/people/setup/reset");
  return opened;
}

test("BW-REQ-2297: the reset action is shown only when the backend offers it", async () => {
  assert.match((await withReset()).html(), /data-action="reset-setup"[^>]*>Remove BehavesWell Setup</);
  assert.ok(!(await withReset({ offered: false })).html().includes("reset-setup"));
});

test("BW-REQ-2296: the approved confirmation is asked, and Keep Setup changes nothing", async () => {
  const kept = await withReset({ answer: false });
  await kept.press();
  const [asked] = kept.asked;
  assert.match(asked.title, /^Reset BehavesWell Setup for .+\?$/);
  assert.equal(
    asked.message,
    "This returns the Person's BehavesWell configuration to its initial, unconfigured state, including preferences, permissions, Voice Identity settings and connected services. Their Home Assistant Person, User account, picture and device trackers will remain unchanged. Associated evidence and external information will be handled according to the applicable removal and retention rules. This action cannot be undone.",
  );
  assert.deepEqual([asked.cancel, asked.confirm], ["Keep Setup", "Reset Setup"]);
  assert.equal(kept.resets().length, 0);
});

test("DL-228 clause 7: a reset says it is done only when no voice deletion is outstanding", async () => {
  const done = await withReset();
  await done.press();
  assert.deepEqual(done.resets(), [{ type: "htbw/people/setup/reset", person_id: "alex" }]);
  assert.match(done.html(), /data-reset-done>BehavesWell Setup was reset\.</);
  assert.ok(!done.html().includes('data-action="reset-setup"'));
  const waiting = await withReset({ outstanding: true });
  await waiting.press();
  assert.match(waiting.html(), /data-reset-done>BehavesWell Setup was reset, except that deleting the voice data/);
});

test("a reset that fails says so and stays available", async () => {
  const failed = await withReset({ fail: "not_saved" });
  await failed.press();
  assert.match(failed.html(), /data-reset-error>The reset didn&#39;t finish\./);
  assert.match(failed.html(), /data-action="reset-setup"/);
});

test("BW-REQ-2296: unsaved edits are asked about before the reset", async () => {
  const opened = await withReset();
  opened.panel._careSource.isDirty = () => true;
  let left = 0;
  opened.panel._guard._dialog = { ask: async () => ((left += 1), "keep"), close() {}, saving() {} };
  await opened.press();
  assert.equal(left, 1);
  assert.equal(opened.asked.length, 0);
  assert.equal(opened.resets().length, 0);
});

// --- Permission Change Impact Review (WP-24; DL-239 clause 8) -----------------------------------
const REVIEW = {
  digest: "d1",
  people: [
    { person_id: null, name: null, capabilities: [{ function: "calendar", lost: ["view"] }], connections: [], agent: false, caretaker_for: [] },
    {
      person_id: "alex",
      name: "Alex",
      capabilities: [{ function: "ai_conversation", lost: ["view", "control"] }, { function: "vendor_thing", name: "Vendor thing", lost: ["control"] }],
      connections: ["ai_conversation"],
      agent: true,
      caretaker_for: ["Robin"],
    },
  ],
};
async function withReview(answer) {
  const opened = await withSettings();
  const original = opened.ha.hass.callWS;
  opened.reviewed = [];
  opened.ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/settings/roles/save" && msg.confirmed_review !== "d1") {
      opened.ha.calls.push(msg);
      return { access_review: REVIEW };
    }
    return original(msg);
  };
  opened.panel._confirm = { ask: async (content) => (opened.reviewed.push(content), answer) };
  change(opened.panel, { tag: "input", "data-settings-permission": "lighting", "data-operation": "view", "data-role-id": "guest", checked: true });
  click(opened.panel, CARD_SAVE("permissions"));
  await settle();
  await settle();
  return opened;
}

test("BW-REQ-2343: a change that removes access names who loses what, then saves when confirmed", async () => {
  const { ha, panel, reviewed, html } = await withReview(true);
  assert.equal(reviewed.length, 1);
  const [guest, alex] = reviewed[0].details;
  assert.match(guest, /^Anyone not identified \(Guest\): No longer able to view Calendar/);
  assert.match(alex, /^Alex: .*view or control .*\. No longer able to control Vendor thing\./);
  assert.match(alex, /of their own for .* is kept but isn't used\. Their conversation agent is removed; the Persona is kept\./);
  assert.match(alex, /caretaker for Robin\.$/);
  const saves = settingsSaves(ha);
  assert.equal(saves.length, 2);
  assert.equal(saves[1].confirmed_review, "d1");
  assert.equal(panel._settingsSources.permissions.isDirty(), false);
  assert.match(html(), /data-settings-saved="permissions"/);
});

test("Keep access sends nothing more, shows no error and keeps the unsaved choice", async () => {
  const { ha, panel, html } = await withReview(false);
  assert.equal(settingsSaves(ha).length, 1);
  assert.equal(panel._settingsSources.permissions.isDirty(), true);
  assert.equal(panel._settings.error, null);
  assert.ok(!html().includes("data-settings-saved"));
});

test("the confirmation lists its details, and none when there are none", async () => {
  const { renderConfirmDialog } = await import("../../custom_components/htbw/frontend/confirm-dialog.js");
  const base = { title: "T", message: "M", cancel: "No", confirm: "Yes" };
  assert.match(String(renderConfirmDialog({ ...base, details: ["A <b>", "B"] })), /<ul id="confirm-details"><li>A &lt;b&gt;<\/li><li>B<\/li><\/ul>/);
  assert.ok(!String(renderConfirmDialog(base)).includes("<ul"));
});

// --- How sure to be who asks, where it is set up (WP-24, DL-248, DL-259) --------------------------------
const TRUST = [
  { key: "calendar|Work <b>", name: "Work <b>", capability: "calendar", levels: { view: { level: "moderate", suggested: "moderate" }, control: { level: "high+approval", suggested: "moderate" } } },
  { key: "mail|Inbox", name: "Inbox", capability: "mail", levels: { view: { level: "moderate", suggested: "moderate" } } },
  { key: "ai_conversation|", name: "", capability: "ai_conversation", levels: { control: { level: "moderate", suggested: "moderate" } } },
];
async function withTrust(path, { isAdmin = true, fail = null, entries = TRUST, reach = null } = {}) {
  const opened = await openAt(path, { isAdmin });
  const { ha, panel } = opened;
  const held = structuredClone(entries);
  const original = ha.hass.callWS;
  ha.hass.callWS = async (msg) => {
    if (!msg.type.startsWith("htbw/operational_trust/")) {
      return original(msg);
    }
    ha.calls.push(msg);
    if (msg.type.endsWith("/save")) {
      if (fail) {
        throw { code: fail };
      }
      for (const [key, levels] of Object.entries(msg.changes)) {
        for (const [operation, level] of Object.entries(levels)) {
          const at = held.find((e) => e.key === key).levels[operation];
          at.level = level ?? at.suggested;
        }
      }
    }
    return { entries: structuredClone(held), ...(reach ? { reach } : {}) };
  };
  await panel._loadData();
  await settle();
  return opened;
}
const trustSaves = (ha) => ha.calls.filter((c) => c.type === "htbw/operational_trust/save");
const chooseSure = (panel, key, operation, value) => change(panel, { tag: "select", "data-security-level": "", "data-entry-key": key, "data-operation": operation, value });
const chooseApproval = (panel, key, operation, checked) => change(panel, { tag: "input", "data-security-approval": "", "data-entry-key": key, "data-operation": operation, checked });

test("DL-295: a level a voice request can't reach says so, and why", async () => {
  const cases = [
    [{ level: "moderate", enrolled: false, compared: false, devices: true }, "devices", /the most this can reach now is Moderate\. Devices show who is in the room, not who is speaking\. To reach High, use Voice Enrollment\./],
    [{ level: "moderate", enrolled: true, compared: false, devices: true }, "off", /an administrator turns on voice recognition/],
    [{ level: "moderate", enrolled: true, compared: true, devices: false }, "voice", /A voice alone could be a recording/],
    [{ level: "high", enrolled: true, compared: true, devices: true }, "both", /is High\. How far it goes depends on how closely the voice matches/],
    [{ level: null, enrolled: true, compared: false, devices: false }, "voiceOff", /can&#39;t tell who this is yet\. The voice is enrolled/],
    [{ level: null, enrolled: false, compared: false, devices: false }, "nothing", /turn on a device under Device Trackers or use Voice Enrollment/],
  ];
  for (const [reach, why, words] of cases) {
    const { html } = await withTrust("/people/alex/setup", { reach });
    assert.ok(html().includes(`data-voice-reach-why="${why}"`), why);
    assert.match(html(), words);
  }
  const levels = [
    { level: "low", ways: [{ voice: null, devices: ["Watch"] }] },
    { level: "moderate", ways: [{ voice: null, devices: ["Watch"] }] },
    { level: "high", ways: [{ voice: "high", devices: ["My <Watch>"] }] },
    { level: "very_high", ways: [] },
  ];
  const table = (await withTrust("/people/alex/setup", { reach: { ...cases[0][0], levels } })).html();
  assert.ok(!table.includes('data-reach-level="low"'), "said once when the same gives Moderate");
  assert.match(table, /data-reach-level="moderate"><th scope="row">Moderate<\/th><td><ul[^>]*><li>Watch in the room<\/li>/);
  assert.match(table, /My &lt;Watch&gt; in the room and a High or better voice match \(no voiceprint yet\)/);
  assert.match(table, /data-reach-level="very_high">.*?Needs a device rated Very High under Device Trackers/s);
  assert.ok(!table.includes("My <Watch>"));
  const off = (await withTrust("/people/alex/setup", { reach: { ...cases[1][0], levels } })).html();
  assert.match(off, /a High or better voice match \(voice recognition is off in Entire Home\)/);
  assert.match(table, /data-ask-where="app">.*?Their login<\/td><td>Every level<.*?data-ask-where="kiosk">.*?Their PIN<\/td><td>Every level<.*?data-ask-where="voice">.*?Up to Moderate, with what is set up now</s);
  const { panel, html } = await withTrust("/people/alex/setup", { reach: cases[0][0] });
  const over = () => (html().match(/data-level-over/g) ?? []).length;
  assert.equal(over(), 1, "only the one set to High");
  chooseSure(panel, "mail|Inbox", "view", "very_high");
  assert.equal(over(), 2, "before it is saved");
  assert.match(html(), /A login in the app or a PIN on a shared tablet still will\./);
  assert.match(html(), /aria-describedby="security-level-1-view-note security-level-1-view-reach"/);
  chooseSure(panel, "mail|Inbox", "view", "none");
  assert.equal(over(), 1);
});

test("BW-REQ-2421: an administrator chooses how sure to be, and a 2nd approval, in a Person's Operational Trust", async () => {
  const { ha, panel, html } = await withTrust("/people/alex/setup");
  assert.match(html(), /data-framework-section="operational-trust"/);
  assert.match(html(), /Work &lt;b&gt;/);
  assert.match(html(), /<h4 class="care-heading banner"><span>AI Conversation<\/span><\/h4>/);
  assert.match(html(), /allowed devices or their voice alone can reach Moderate\. Both together can reach High/);
  assert.ok(!html().includes("data-voice-reach"), "an administrator is not told what somebody else allowed");
  assert.match(html(), /data-level-note>Suggested: Moderate\./);
  // DL-260: the established identity levels, by their own names.
  const offered = html().match(/<select[^>]*data-security-level[^>]*>(.*?)<\/select>/s)[1];
  assert.deepEqual([...offered.matchAll(/value="(\w+)"[^>]*>([^<]+)</g)].map((m) => [m[1], m[2]]), [["none", "None"], ["low", "Low"], ["moderate", "Moderate"], ["high", "High"], ["very_high", "Very high"]]);
  chooseSure(panel, "mail|Inbox", "view", "none");
  assert.match(html(), /class="notice"[^>]*data-level-note>Less strict than suggested\./);
  chooseSure(panel, "mail|Inbox", "view", "high");
  chooseApproval(panel, "mail|Inbox", "view", true);
  assert.equal(trustSaves(ha).length, 0, "a choice is unsaved until Save");
  assert.equal(panel._levelsSource.isDirty(), true);
  chooseSure(panel, "gone|Gone", "view", "none");
  click(panel, { tag: "button", "data-action": "security-levels-save" });
  await settle();
  assert.deepEqual(trustSaves(ha), [{ type: "htbw/operational_trust/save", subject: "person:alex", changes: { "mail|Inbox": { view: "high+approval" } } }]);
  assert.match(html(), /data-security-levels-saved/);
  assert.equal(panel._levelsSource.isDirty(), false);
  chooseSure(panel, "mail|Inbox", "view", "moderate");
  chooseApproval(panel, "mail|Inbox", "view", false);
  assert.equal(await panel._saveLevels(), true);
  assert.deepEqual(trustSaves(ha)[1].changes, { "mail|Inbox": { view: null } }, "what is suggested is not kept as a choice");
  chooseSure(panel, "mail|Inbox", "view", "none");
  click(panel, { tag: "button", "data-action": "security-levels-cancel" });
  assert.equal(panel._levelsSource.isDirty(), false);
  assert.equal(await panel._saveLevels(), true, "nothing changed, so nothing is sent");
  assert.equal(trustSaves(ha).length, 2);
});

test("BW-REQ-2421: the Person sees the level and nothing to change; a failed save keeps the choice", async () => {
  const own = await withTrust("/people/alex/setup", { isAdmin: false });
  assert.match(own.html(), /data-security-level="high\+approval">High, with 2nd approval</);
  assert.ok(!own.html().includes("security-levels-save"));
  assert.match(own.html(), /You can see these, but not change them\./);
  await mayChange(own);
  assert.match(own.html(), /data-action="security-levels-save"/, "DL-262: the Person may change their own");
  const failed = await withTrust("/people/alex/setup", { fail: "security_levels_not_saved" });
  chooseSure(failed.panel, "mail|Inbox", "view", "high");
  assert.equal(await failed.panel._levelsSource.save(), false);
  assert.match(failed.html(), /data-security-levels-error>The change couldn&#39;t be saved\. Nothing changed\./);
  assert.equal(failed.panel._levelsSource.isDirty(), true);
});

test("DL-259: Guest is asked the same way, and an unsaved choice is protected when leaving", async () => {
  const { ha, panel, html } = await withTrust("/people/~guest/setup", { entries: [TRUST[2]] });
  assert.match(html(), /id="security-levels-title"/);
  chooseSure(panel, "ai_conversation|", "control", "none");
  assert.ok(panel._departing("/people/alex/setup").includes(panel._levelsSource));
  assert.ok(!panel._departing("/people/~guest").includes(panel._levelsSource));
  assert.equal(await panel._saveLevels(), true);
  assert.deepEqual(trustSaves(ha)[0], { type: "htbw/operational_trust/save", subject: "guest", changes: { "ai_conversation|": { control: "none" } } });
});

test("nothing to confirm shows no card; what can't be read is said", async () => {
  const none = await withTrust("/people/alex/setup", { entries: [] });
  assert.ok(!none.html().includes("security-levels-title"));
  const unread = await withTrust("/people/alex/setup", { entries: null });
  assert.match(unread.html(), /data-security-levels-unavailable/);
});

test("DL-287: a PIN is typed twice, saved once and never kept; an administrator only removes it", async () => {
  const { ha, panel, html } = await openAt("/people/alex/setup");
  const base = ha.hass.callWS;
  let view = { available: true, set: false, can_set: true, can_remove: false };
  let fail = null;
  const saves = [];
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/people/pin/save") {
      saves.push(msg);
      if (fail) {
        throw { code: fail };
      }
      view = { ...view, set: msg.pin !== null, can_remove: msg.pin !== null };
    } else if (msg.type !== "htbw/people/get") {
      return base(msg);
    }
    const person = await base({ type: "htbw/people/get", person_id: "alex" });
    return { ...person, assist_pin: view };
  };
  await panel._loadData();
  const type = (key, value) => panel._onPinInput({ dataset: { assistPin: key }, value });
  assert.match(html(), /data-assist-pin-set="no".*data-action="assist-pin-save" disabled/s);
  type("pin", "4826");
  assert.equal(pinReady(panel._pin.draft), false, "not until it is typed twice");
  type("again", "4826");
  assert.equal(pinReady(panel._pin.draft), true);
  click(panel, { tag: "button", "data-action": "assist-pin-save" });
  await settle();
  assert.deepEqual(saves.map((m) => m.pin), ["4826"]);
  assert.match(html(), /data-assist-pin-saved>PIN saved\./);
  assert.ok(!html().includes("4826") && !JSON.stringify(panel._pin).includes("4826"));
  fail = "pin_taken";
  type("pin", "7391");
  type("again", "7391");
  click(panel, { tag: "button", "data-action": "assist-pin-save" });
  await settle();
  assert.match(html(), /data-assist-pin-error>Please choose a different PIN/);
  fail = null;
  click(panel, { tag: "button", "data-action": "assist-pin-remove" });
  await settle();
  assert.equal(saves.at(-1).pin, null);
  assert.match(html(), /data-assist-pin-set="no".*PIN removed\./s);
});

test("DL-287: who may not set a PIN is told who may", () => {
  const card = (assist_pin) => assistPinCard({ name: "Sam <3", assist_pin }).value ?? "";
  const theirs = card({ available: true, set: true, can_set: false, can_remove: true });
  assert.match(theirs, /data-assist-pin-theirs>Only Sam &lt;3, or the caretaker/);
  assert.ok(!theirs.includes("<input") && theirs.includes("assist-pin-remove"));
  assert.match(card({ available: false }), /can&#39;t be read right now/);
  assert.equal(card(undefined), "");
});

async function withTrackers() {
  const opened = await openAt("/people/alex/setup");
  const { ha, panel } = opened;
  const original = ha.hass.callWS;
  const row = (id, name) => ({ entity_id: id, name, called: null, allowed: false, paused: false, restored_off: false, reliability: null, reason: null, room: null });
  const trackers = [row("device_tracker.watch", "Watch"), row("device_tracker.phone", "Phone")];
  const sent = [];
  const server = { refuse: null };
  ha.hass.callWS = async (msg) => {
    if (msg.type === "htbw/people/tracker_evidence/save") {
      sent.push(msg.changes);
      if (server.refuse) {
        throw { code: server.refuse };
      }
      for (const { entity_id, ...change } of msg.changes) {
        const held = trackers.find((t) => t.entity_id === entity_id);
        if ("name" in change) held.called = change.name || null;
        if ("reliability" in change) Object.assign(held, { allowed: change.reliability !== null, reliability: change.reliability, paused: false });
      }
    } else if (msg.type !== "htbw/people/get") {
      return original(msg);
    }
    const person = await original({ type: "htbw/people/get", person_id: "alex" });
    return { ...person, tracker_evidence: { access: "open", blocker: null, trackers: structuredClone(trackers) } };
  };
  await panel._loadData();
  const press = async (action, extra = {}) => {
    click(panel, { tag: "button", "data-action": action, ...extra });
    await settle();
  };
  const tick = (id, checked) => change(panel, { tag: "input", "data-tracker-allow": id, checked });
  const level = (id, value) => change(panel, { tag: "select", "data-tracker-reliability": id, value });
  const name = (id, value) => panel._onTrackerInput({ dataset: { trackerName: id }, value });
  return { ...opened, trackers, sent, server, press, tick, level, name };
}

test("DL-297: learning from everyday requests waits for Save, and a refusal keeps the choice", async () => {
  const opened = await withTrackers();
  const { html, panel, press } = opened;
  assert.ok(!html().includes("data-voice-learning"), "nothing to choose before enrolling");
  const person = panel._currentPerson();
  const show = (learning, more = {}) => {
    person.voice_identity = { ...person.voice_identity, ...more, learning };
    panel._render();
  };
  const sent = [];
  let refuse = null;
  const original = panel._hass.callWS;
  panel._hass.callWS = async (msg) => {
    if (msg.type !== "htbw/people/voice_learning/save") {
      return original(msg);
    }
    sent.push(msg);
    if (refuse) {
      throw { code: refuse };
    }
    return { ...person, voice_identity: { ...person.voice_identity, learning: { on: msg.on, can_change: true } } };
  };
  const idle = /data-action="learning-save" disabled/;
  const tick = (checked) => change(panel, { tag: "input", "data-voice-learn": "", checked });
  show({ on: false, can_change: true });
  assert.match(html(), /nobody else&#39;s device is/);
  assert.match(html(), idle);
  tick(true);
  assert.ok(!idle.test(html()));
  assert.deepEqual(sent, [], "nothing is saved before Save");
  assert.equal(panel._guard.dirtySources(panel._departing("/people")).length, 1);
  await press("learning-cancel");
  assert.match(html(), idle);
  tick(true);
  refuse = "not_saved";
  await press("learning-save");
  assert.match(html(), /data-learning-error>The change couldn&#39;t be saved\. Nothing changed/);
  assert.match(html(), /data-voice-learn[^>]* checked/);
  refuse = null;
  assert.equal(await panel._learningSource.save(), true);
  assert.deepEqual(sent.at(-1), { type: "htbw/people/voice_learning/save", person_id: "alex", on: true });
  assert.match(html(), /data-learning-saved/);
  assert.equal(await panel._learningSource.save(), true, "nothing left to save");
  assert.equal(sent.length, 2);
  panel._currentPerson().voice_identity.learning = { on: false, can_change: false };
  panel._render();
  assert.match(html(), /data-voice-learn[^>]* disabled/);
  assert.match(html(), /data-learning-caretaker/);
});

const SAVE_IDLE = /data-action="trackers-save" disabled/;

test("the Device Trackers card waits for Save, which is available only for a change", async () => {
  const { html, panel, sent, press, tick, level, name } = await withTrackers();
  const [watch, phone] = ["device_tracker.watch", "device_tracker.phone"];
  assert.match(html(), SAVE_IDLE);
  tick(watch, true);
  assert.match(html(), /data-tracker-allow="device_tracker\.watch"[^>]* checked/);
  assert.ok(!SAVE_IDLE.test(html()));
  tick(watch, false);
  assert.match(html(), SAVE_IDLE, "back as it was is no change");
  tick(watch, true);
  level(watch, "very_high");
  name(watch, " My Watch ");
  name(phone, "Phone");
  await settle();
  assert.deepEqual(sent, [], "nothing is saved before Save");
  await press("trackers-save");
  assert.deepEqual(sent, [[{ entity_id: watch, name: "My Watch", reliability: "very_high" }]], "together, and only what changed");
  assert.match(html(), /data-tracker-saved/);
  assert.match(html(), SAVE_IDLE);
  assert.match(html(), /data-tracker-name="device_tracker\.watch"[^>]* value="My Watch"/);
  // Turning it off and on again keeps how reliable it was.
  tick(watch, false);
  assert.match(html(), /data-tracker-reliability="device_tracker\.watch"[^>]* disabled/);
  tick(watch, true);
  assert.equal(panel._trackerChanges().length, 0);
  // Home Assistant's own name is none of their own.
  name(watch, "Watch");
  await press("trackers-save");
  assert.deepEqual(sent.at(-1), [{ entity_id: watch, name: "" }]);
});

test("Device Trackers: Cancel puts back what is saved, a refusal keeps the input, leaving asks first", async () => {
  const { html, panel, sent, server, press, tick, name } = await withTrackers();
  const watch = "device_tracker.watch";
  name(watch, "Bag");
  tick(watch, true);
  await press("trackers-cancel");
  assert.match(html(), SAVE_IDLE);
  assert.match(html(), /data-tracker-name="device_tracker\.watch"[^>]* value="Watch"/);
  server.refuse = "tracker_name_taken";
  name(watch, "Phone");
  await press("trackers-save");
  assert.match(html(), /data-tracker-error>Another of these devices already has that name/);
  assert.match(html(), /value="Phone"/);
  assert.ok(!SAVE_IDLE.test(html()), "it can be corrected and saved again");
  assert.equal(panel._guard.dirtySources(panel._departing("/people")).length, 1);
  assert.equal(panel._guard.dirtySources(panel._departing("/people/alex")).length, 0, "kept while the same Person is shown");
  assert.equal(sent.length, 1);
  assert.equal(await panel._trackerSource.save(), false);
  server.refuse = null;
  assert.equal(await panel._trackerSource.save(), true);
  assert.equal(await panel._trackerSource.save(), true, "nothing left to save");
  assert.equal(sent.length, 3);
});

test("Device Trackers: Confirm after a restore saves only that device", async () => {
  const { html, panel, trackers, sent, press, name } = await withTrackers();
  Object.assign(trackers[0], { allowed: true, reliability: "high", paused: true });
  await panel._loadData();
  name("device_tracker.phone", "My Phone");
  await press("tracker-confirm", { "data-entity-id": "device_tracker.watch" });
  assert.deepEqual(sent, [[{ entity_id: "device_tracker.watch", reliability: "high" }]]);
  assert.match(html(), /value="My Phone"/, "the rest is still being chosen");
  assert.ok(!SAVE_IDLE.test(html()));
});

test("where a Person probably is follows their open page and stops when it is left (DL-280)", async () => {
  const { ha, panel, html } = await openAt("/people/alex");
  const followed = [];
  let stopped = 0;
  let send = null;
  ha.hass.connection = {
    ...ha.hass.connection,
    subscribeMessage: (changed, message) => {
      followed.push(message);
      send = changed;
      return Promise.resolve(() => (stopped += 1));
    },
  };
  panel.connectedCallback();
  await settle();
  assert.deepEqual(followed, [{ type: "htbw/people/room_presence/subscribe", person_id: "alex" }]);
  send({ access: "open", rooms: ["Den"], band: "moderate", detected: null, others: { names: [], unnamed: false }, trackers: [{ name: "Watch", room: "Den" }] });
  assert.match(html(), /Probably Den \(Moderate\)/);
  panel.route = { path: "/people" };
  await settle();
  assert.equal(stopped, 1);
  send({ access: "unavailable" });
  assert.ok(!html().includes("data-room-presence"), "a late message changes nothing");
  panel.route = { path: "/people/alex/setup" };
  await settle();
  const before = html();
  send({ access: "unavailable" });
  assert.equal(html(), before, "Setup is never redrawn while somebody types there");
  panel.disconnectedCallback();
  await settle();
  assert.equal(stopped, 2);
});

test("Stop following ends it on the Person's own page, and says when it couldn't (DL-315)", async () => {
  const { ha, panel, html } = await openAt("/people/alex");
  let send = null;
  ha.hass.connection = { ...ha.hass.connection, subscribeMessage: (changed) => ((send = changed), Promise.resolve(() => {})) };
  const callWS = ha.hass.callWS;
  let fails = true;
  let stops = 0;
  ha.hass.callWS = (message) => {
    if (message.type !== "htbw/people/follow/stop") {
      return callWS(message);
    }
    stops += 1;
    return fails ? Promise.reject(new Error("synthetic")) : Promise.resolve({ stays_in: "the Den" });
  };
  panel.connectedCallback();
  await settle();
  const follow = { state: "pending", in: "the Den", to: "the Study" };
  send({ access: "private", follow });
  assert.match(html(), /The music will move to the Study/);
  await Promise.all([panel._stopFollowing(), panel._stopFollowing()]);
  assert.equal(stops, 1, "pressed twice, asked once");
  assert.match(html(), /data-following-error/);
  fails = false;
  await panel._stopFollowing();
  assert.match(html(), /It stays in the Den\./);
  assert.ok(!html().includes('data-action="follow-stop"'));
  send({ access: "private", follow: { ...follow, state: "here", to: null } });
  assert.match(html(), /data-action="follow-stop"/, "followed again");
  assert.ok(!html().includes("data-following-stopped"));
  panel.disconnectedCallback();
});

test("an open Place follows who is probably there (DL-281)", async () => {
  const { ha, panel } = await openAt("/people");
  const followed = [];
  ha.hass.connection = { ...ha.hass.connection, subscribeMessage: (_changed, message) => (followed.push(message), Promise.resolve(() => {})) };
  panel.route = { path: "/places/den" };
  await settle();
  assert.deepEqual(followed, [{ type: "htbw/places/room_presence/subscribe", area_id: "den" }]);
  panel.route = { path: "/entire-home" };
  await settle();
  assert.deepEqual(followed.slice(1), [{ type: "htbw/home/playing/subscribe" }], "and Entire Home what plays (DL-317)");
  panel.disconnectedCallback();
});
