// Add Person in the panel (WP-20, CAP-020; Issue #226 scope item 3).
//
// Drives the real panel element with minimal browser stand-ins and a scripted Home
// Assistant connection. Verifies BW-REQ-1776 (adding a Person is Home Assistant's own
// person/create; the new Person opens by its native identifier, and nothing else is
// written), BW-REQ-2065 for People (a refused create adds nothing and keeps the
// household's input to try again) and the Unsaved Changes standard on this surface:
// BW-REQ-2274 (no silent loss of a typed name), BW-REQ-2277 (Save and leave, Discard
// changes, Keep editing) and BW-REQ-2279 (Add Person uses the one shared guard, giving
// only its own save and discard). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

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

// Home Assistant's People, and the writes the panel sends.
function connection({ isAdmin = true, failCreate = null } = {}) {
  const state = {
    people: [{ person_id: "alex", name: "Alex", is_self: true }],
    calls: [],
  };
  state.hass = {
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
        return { ...person, voice_identity: { blocker: "consent_not_granted" } };
      }
      if (msg.type === "person/create") {
        if (failCreate) {
          throw failCreate;
        }
        const id = msg.name.toLowerCase();
        state.people.push({ person_id: id, name: msg.name, is_self: false });
        return { id, name: msg.name, user_id: null, device_trackers: [], picture: null };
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

async function openPeople(options) {
  const ha = connection(options);
  const panel = new Panel();
  panel.route = { prefix: "/htbw", path: "/people" };
  panel.hass = ha.hass;
  await settle();
  navigations = 0;
  lastPath = null;
  return { ha, panel, html: () => panel.shadowRoot.html };
}

function typeName(panel, name) {
  click(panel, { tag: "button", "data-action": "add-person" });
  panel._syncPersonName({ value: name });
}

const writes = (ha) => ha.calls.filter((c) => c.type !== "htbw/app/info" && !c.type.startsWith("htbw/people/"));

test("the People list reads Home Assistant's People", async () => {
  const { ha, html } = await openPeople();
  assert.ok(ha.calls.some((c) => c.type === "htbw/people/list"));
  assert.match(html(), /<a href="\/htbw\/people\/alex" data-nav>/);
  assert.match(html(), /data-action="add-person"/);
});

test("Add Person is Home Assistant's own person/create, then the new Person opens", async () => {
  const { ha, panel, html } = await openPeople();
  typeName(panel, "  Robin ");
  assert.match(html(), /<form class="inline-form person-form" data-form="person"/);
  await panel._submitPerson(null);
  await settle();
  assert.deepEqual(writes(ha), [{ type: "person/create", name: "Robin" }], "only Home Assistant's own Person is written");
  assert.equal(panel._personForm, null);
  assert.equal(lastPath, "/htbw/people/robin", "the new Person, by its native identifier");
  // Home Assistant hands the panel the new route.
  panel.route = { prefix: "/htbw", path: "/people/robin" };
  await settle();
  assert.ok(ha.calls.some((c) => c.type === "htbw/people/get" && c.person_id === "robin"));
  assert.match(html(), /<h1 id="main-heading" tabindex="-1">Robin<\/h1>/);
  assert.match(html(), /Robin was added to Home Assistant&#39;s People\./);
  assert.match(html(), /data-voice-identity="consent_not_granted"/);
});

test("a refused create adds nothing and keeps the typed name to try again", async () => {
  const { ha, panel, html } = await openPeople({ failCreate: { code: "unauthorized" } });
  typeName(panel, "Robin");
  assert.equal(await panel._submitPerson(null), false);
  await settle();
  assert.equal(navigations, 0, "stays on the People list");
  assert.equal(panel._personForm.name, "Robin");
  assert.equal(panel._personForm.pending, false);
  assert.match(html(), /data-person-name value="Robin"/);
  assert.match(html(), /role="alert" class="form-error">Only a Home Assistant administrator can add a Person/);
  assert.equal(ha.people.length, 1, "no Person was added");
  assert.equal(panel._guard.dirtySources([panel._personSource]).length, 1, "still unsaved");
});

test("a name already in use is added only after the household confirms", async () => {
  const { ha, panel, html } = await openPeople();
  typeName(panel, "alex");
  assert.equal(await panel._submitPerson(null), false);
  assert.equal(writes(ha).length, 0, "nothing sent before the confirmation");
  assert.match(html(), /A Person named alex already exists\./);
  const box = new Element({ tag: "input", "data-person-confirm": "" });
  box.checked = true;
  panel._onChange({ target: box });
  assert.equal(await panel._submitPerson(null), true);
  assert.deepEqual(writes(ha), [{ type: "person/create", name: "alex" }]);
});

test("Cancel discards the typed name; an empty name is never sent", async () => {
  const { ha, panel } = await openPeople();
  typeName(panel, " ");
  assert.equal(await panel._submitPerson(null), false);
  assert.equal(panel._personForm.error, "name_required");
  panel._syncPersonName({ value: "Robin" });
  click(panel, { tag: "button", "data-action": "cancel-person" });
  assert.equal(panel._personForm, null);
  assert.equal(writes(ha).length, 0);
});

test("leaving with a typed name asks first: Keep editing, Discard changes, Save and leave", async () => {
  const { ha, panel } = await openPeople();
  typeName(panel, "Robin");
  // Keep editing: nothing changes.
  let asked = answering(panel, LEAVE.KEEP);
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.deepEqual(asked, ["ask", "close"]);
  assert.equal(navigations, 0);
  assert.equal(panel._personForm.name, "Robin");
  // Save and leave: Home Assistant adds the Person, then the household goes where it was going.
  asked = answering(panel, LEAVE.SAVE);
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.deepEqual(writes(ha), [{ type: "person/create", name: "Robin" }]);
  assert.equal(lastPath, "/htbw/places", "the requested destination, not the new Person");
  // Discard changes: the typed name is dropped and nothing is sent.
  const second = await openPeople();
  typeName(second.panel, "Jordan");
  answering(second.panel, LEAVE.DISCARD);
  click(second.panel, { tag: "a", "data-nav": "", href: "/htbw" });
  await settle();
  assert.equal(second.panel._personForm, null);
  assert.equal(writes(second.ha).length, 0);
  assert.equal(lastPath, "/htbw");
});

test("opening a Person from the list with no typed name does not ask", async () => {
  const { panel } = await openPeople();
  const asked = answering(panel);
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/people/alex" });
  await settle();
  assert.equal(asked.length, 0);
  assert.equal(lastPath, "/htbw/people/alex");
});

test("a household member who is not an administrator is not offered Add Person", async () => {
  const { ha, html } = await openPeople({ isAdmin: false });
  assert.match(html(), /<a href="\/htbw\/people\/alex" data-nav>/);
  assert.ok(!html().includes('data-action="add-person"'));
  assert.equal(writes(ha).length, 0);
});
