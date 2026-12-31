// The Add Person and Edit Person dialog (WP-20, DL-227; Issue #267).
//
// The pure logic and markup are tested directly; the element is driven with minimal
// browser stand-ins and a scripted Home Assistant connection, so every command it sends
// is checked: Home Assistant's own person/create, person/update and
// person/update_own_profile (never person/delete: Home Assistant owns the Person record, DL-228), and Allow login's config/auth/create and
// config/auth_provider/homeassistant/create, in that order. A password goes only to Home
// Assistant's sign-in command, never to BehavesWell, and does not outlive the dialog.
// Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.HTMLElement = class {
  constructor() {
    this.events = [];
  }
  attachShadow() {
    this.shadowRoot = { addEventListener() {}, activeElement: null };
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    this.events.push(event);
    return true;
  }
};
globalThis.window = {};

const form = await import(new URL("../../custom_components/htbw/frontend/person-form.js", import.meta.url).href);
const view = await import(new URL("../../custom_components/htbw/frontend/person-dialog-view.js", import.meta.url).href);
const { HtbwPersonDialog, PERSON_DIALOG_TAG } = await import(
  new URL("../../custom_components/htbw/frontend/person-dialog.js", import.meta.url).href
);
const { UnsavedChangesGuard, LEAVE, OUTCOME } = await import(
  new URL("../../custom_components/htbw/frontend/unsaved-changes.js", import.meta.url).href
);

function scriptedGuard(...answers) {
  const asked = { count: 0, saving: 0, closed: 0 };
  const guard = new UnsavedChangesGuard({
    win: null,
    dialog: {
      ask: async () => (asked.count++, answers.shift()),
      saving: () => asked.saving++,
      close: () => asked.closed++,
    },
  });
  return { guard, asked };
}
const settled = () => new Promise((resolve) => setTimeout(resolve, 0));

const PASSWORD = "synthetic-Passw0rd-for-tests";
const ALEX = { id: "alex", name: "Alex", user_id: null, device_trackers: ["device_tracker.alex_phone"], picture: null };
const SAM = { id: "sam", name: "Sam", user_id: "user-sam", device_trackers: [], picture: "/api/image/serve/0123456789abcdef0123456789abcdef/512x512" };
const YAML_PERSON = { id: "robin", name: "Robin", user_id: null, device_trackers: [] };
const USERS = [
  { id: "user-sam", name: "Sam", username: "sam", group_ids: ["system-users"], local_only: true, is_owner: false },
];
const STATES = {
  "device_tracker.alex_phone": { entity_id: "device_tracker.alex_phone", attributes: { friendly_name: "Alex's phone" } },
  "device_tracker.sam_watch": { entity_id: "device_tracker.sam_watch", attributes: { friendly_name: "Sam's watch" } },
  "light.den": { entity_id: "light.den", attributes: { friendly_name: "Den" } },
};

// A scripted Home Assistant: its People and users, and every command the dialog sends.
function homeAssistant({ fail = {} } = {}) {
  const state = { calls: [], uploads: 0 };
  state.hass = {
    states: STATES,
    callWS: async (msg) => {
      state.calls.push(structuredClone(msg));
      if (fail[msg.type]) {
        throw fail[msg.type];
      }
      switch (msg.type) {
        case "person/list":
          return { storage: structuredClone([ALEX, SAM]), config: structuredClone([YAML_PERSON]) };
        case "config/auth/list":
          return structuredClone(USERS);
        case "person/create":
          return { id: "jordan", user_id: null, device_trackers: [], picture: null, ...msg, type: undefined };
        case "person/update":
          return { ...[ALEX, SAM].find((p) => p.id === msg.person_id), ...msg, id: msg.person_id, type: undefined };
        case "person/delete":
        case "person/update_own_profile":
        case "config/auth/delete":
          return null;
        case "config/auth/create":
          return { user: { id: "user-new", name: msg.name, group_ids: msg.group_ids, local_only: msg.local_only } };
        case "config/auth_provider/homeassistant/create":
          return null;
        default:
          throw new Error(`unexpected ${msg.type}`);
      }
    },
    fetchWithAuth: async () => {
      state.uploads += 1;
      return { status: 200, ok: true, json: async () => ({ id: "img1" }) };
    },
  };
  return state;
}

const writes = (ha) => ha.calls.filter((c) => !c.type.endsWith("/list"));

async function opened(mode = "create", personId = null, options = {}) {
  const ha = homeAssistant(options);
  const dialog = new HtbwPersonDialog();
  await dialog.open({ hass: ha.hass, mode, personId });
  return { ha, dialog };
}

function fillLogin(dialog, { username = "jordan", password = PASSWORD, confirm = PASSWORD } = {}) {
  dialog.setField("allowLogin", true);
  dialog.setField("username", username);
  dialog.setField("password", password);
  dialog.setField("confirm", confirm);
}

// --- Pure logic -----------------------------------------------------------------------

test("Create sends the name and only the native fields filled in", () => {
  assert.deepEqual(form.createPayload({ ...form.emptyPersonForm(), name: "  Jordan " }), { name: "Jordan" });
  assert.deepEqual(
    form.createPayload({ ...form.emptyPersonForm(), name: "Jordan", picture: "/api/image/serve/x/512x512", device_trackers: ["device_tracker.a"] }),
    { name: "Jordan", picture: "/api/image/serve/x/512x512", device_trackers: ["device_tracker.a"] },
  );
});

test("Save always sends device trackers (Home Assistant clears them otherwise) and the user only when given", () => {
  const f = form.personFormFrom(ALEX);
  assert.deepEqual(form.updatePayload(f), { name: "Alex", picture: null, device_trackers: ["device_tracker.alex_phone"] });
  assert.deepEqual(form.updatePayload(f, "user-new").user_id, "user-new");
  assert.ok(!("user_id" in form.updatePayload(f)));
});

test("validation: name, same name confirmed, and Allow login's username and matching passwords", () => {
  const names = ["Alex", "Sam"];
  const base = { ...form.emptyPersonForm(), name: "Jordan" };
  assert.equal(form.personFormProblem({ ...base, name: " " }, { names }), "name_required");
  assert.equal(form.personFormProblem({ ...base, name: " alex " }, { names }), "same_name");
  assert.equal(form.personFormProblem({ ...base, name: "alex", confirmSame: true }, { names }), null);
  assert.equal(form.personFormProblem({ ...base, name: "Alex" }, { names, ownName: "Alex" }), null, "its own name");
  const login = { ...base, allowLogin: true };
  assert.equal(form.personFormProblem(login, { names }), "username_required");
  assert.equal(form.personFormProblem({ ...login, username: "j" }, { names }), "password_required");
  assert.equal(form.personFormProblem({ ...login, username: "j", password: "a", confirm: "b" }, { names }), "password_mismatch");
  assert.equal(form.personFormProblem({ ...login, username: "j", password: "a", confirm: "a" }, { names }), null);
  assert.equal(form.personFormProblem(login, { names, account: { linked: true } }), null, "already signs in");
  assert.equal(form.personFormProblem(login, { names, mode: "self" }), null, "self never adds a sign-in");
});

test("Allow login creates Home Assistant's own user: group by Administrator, local only as chosen", () => {
  const f = { ...form.emptyPersonForm(), name: " Jordan ", administrator: false, localOnly: true };
  assert.deepEqual(form.userPayload(f), { name: "Jordan", group_ids: ["system-users"], local_only: true });
  assert.deepEqual(form.userPayload({ ...f, administrator: true }).group_ids, ["system-admin"]);
  assert.equal(form.suggestedUsername(" Jordan Lee "), "jordanlee");
});

test("dirty: what closing would discard, per mode", () => {
  const empty = form.emptyPersonForm();
  assert.equal(form.personFormDirty("create", null, empty), false);
  assert.equal(form.personFormDirty("create", null, { ...empty, name: "J" }), true);
  assert.equal(form.personFormDirty("create", null, { ...empty, device_trackers: ["device_tracker.a"] }), true);
  const alex = form.personFormFrom(ALEX);
  assert.equal(form.personFormDirty("update", ALEX, alex, { linked: false }), false);
  assert.equal(form.personFormDirty("update", ALEX, { ...alex, device_trackers: [] }, { linked: false }), true);
  assert.equal(form.personFormDirty("update", ALEX, { ...alex, allowLogin: true }, { linked: false }), true);
  assert.equal(form.personFormDirty("self", ALEX, { ...alex, name: "Alexander" }), true);
  assert.deepEqual(form.ownProfileChanges(ALEX, { ...alex, name: "Alexander" }), { name: "Alexander" });
});

test("device trackers: Home Assistant's device_tracker entities only, by name", () => {
  assert.deepEqual(form.trackerOptions(STATES), [
    { entity_id: "device_tracker.alex_phone", name: "Alex's phone", platform: null },
    { entity_id: "device_tracker.sam_watch", name: "Sam's watch", platform: null },
  ]);
});

// A home with one watch tracked twice, a tablet with the app, and a tag on a painting.
const HOME = {
  watch_ble: ["Watch", "private_ble_device"],
  watch_ble_bermuda: ["Watch Bermuda Tracker", "bermuda"],
  tablet: ["Tablet", "mobile_app"],
  painting: ["Painting", "bermuda"],
};
const homeStates = Object.fromEntries(Object.entries(HOME).map(([id, [name]]) => [`device_tracker.${id}`, { entity_id: `device_tracker.${id}`, attributes: { friendly_name: name } }]));
const homeEntities = Object.fromEntries(Object.entries(HOME).map(([id, [, platform]]) => [`device_tracker.${id}`, { entity_id: `device_tracker.${id}`, platform }]));
const NAMES = { private_ble_device: "Private BLE Device", bermuda: "Bermuda BLE Trilateration", mobile_app: "Mobile App" };

async function openedHome({ entities = homeEntities, entry = SAM, failNames = false } = {}) {
  const ha = homeAssistant();
  const { callWS } = ha.hass;
  ha.hass.states = homeStates;
  ha.hass.entities = entities;
  ha.hass.callWS = async (msg) => {
    if (msg.type === "manifest/list") {
      if (failNames) {
        throw new Error("no names");
      }
      return msg.integrations.map((domain) => ({ domain, name: NAMES[domain] }));
    }
    return msg.type === "person/list" ? { storage: [structuredClone(entry)], config: [] } : callWS(msg);
  };
  const dialog = new HtbwPersonDialog();
  await dialog.open({ hass: ha.hass, mode: "update", personId: entry.id });
  const listed = () => [...dialog.markup().matchAll(/data-tracker="device_tracker\.(\w+)"/g)].map((m) => m[1]);
  const showAll = (checked) => {
    dialog._state = { ...dialog._state, showAllTrackers: checked };
  };
  return { dialog, listed, showAll };
}

test("BW-REQ-2552: trackers of personal devices are listed first, the others behind Show all", async () => {
  const { dialog, listed, showAll } = await openedHome();
  assert.deepEqual(listed(), ["tablet", "watch_ble"]);
  assert.match(dialog.markup(), /From Private BLE Device</);
  assert.match(dialog.markup(), /data-show-all="trackers"/);
  showAll(true);
  assert.deepEqual(listed(), ["painting", "tablet", "watch_ble", "watch_ble_bermuda"]);
  assert.match(dialog.markup(), /From Bermuda BLE Trilateration</);
  dialog.toggleTracker("device_tracker.painting", true);
  showAll(false);
  assert.deepEqual(listed(), ["painting", "tablet", "watch_ble"], "one that was chosen stays in sight");
  dialog.toggleTracker("device_tracker.painting", false);
  assert.deepEqual(listed(), ["painting", "tablet", "watch_ble"], "and does not vanish when it is turned off again");
});

test("BW-REQ-2552: a tracker already on the Person is always listed", async () => {
  const { listed } = await openedHome({ entry: { ...SAM, device_trackers: ["device_tracker.watch_ble_bermuda"] } });
  assert.deepEqual(listed(), ["tablet", "watch_ble", "watch_ble_bermuda"]);
});

test("BW-REQ-2552: a home without either integration sees every tracker, and names are only a help", async () => {
  const tags = Object.fromEntries(Object.keys(homeEntities).map((id) => [id, { entity_id: id, platform: "bermuda" }]));
  const other = await openedHome({ entities: tags, failNames: true });
  assert.equal(other.listed().length, 4);
  assert.ok(!other.dialog.markup().includes("data-show-all"), "nothing more to show");
  assert.ok(other.dialog.markup().includes("device_tracker.painting</span>"), "the entity, when the name can't be read");
});

test("errors: refusal, invalid input, a taken username and lost connection are told apart", () => {
  assert.deepEqual(form.describePersonError({ code: "unauthorized" }), { key: "unauthorized" });
  assert.deepEqual(form.describePersonError({ code: "invalid_format", message: "bad" }), { key: "invalid", detail: "bad" });
  assert.deepEqual(form.describePersonError({ code: "credentials_exist" }), { key: "credentials_exist" });
  assert.deepEqual(form.describePersonError({ code: 3 }), { key: "network" });
});

// --- The element ----------------------------------------------------------------------

test("Add person: Home Assistant's fields, Allow login off, Cancel and a disabled Create", async () => {
  const { ha, dialog } = await opened();
  assert.equal(PERSON_DIALOG_TAG, "htbw-person-dialog");
  assert.deepEqual(ha.calls.map((c) => c.type), ["person/list"], "reads People only; no users");
  const markup = dialog.markup();
  assert.match(markup, /<h2 id="dialog-title" class="dialog-title">Add person<\/h2>/);
  assert.match(markup, /id="person-name"/);
  assert.match(markup, /data-tracker="device_tracker\.alex_phone"/);
  assert.ok(!markup.includes("light.den"), "only device trackers");
  assert.match(markup, /data-field="allowLogin"/);
  assert.ok(!markup.includes('type="password"'), "no password fields until Allow login");
  assert.match(markup, /data-dlg="submit" disabled/);
  assert.ok(!markup.includes('data-dlg="delete'));
  assert.ok(!markup.includes("data-delete-handoff"), "nothing to hand off for a new Person");
});

test("Create: one native Person with name, picture and trackers; nothing else is sent", async () => {
  const { ha, dialog } = await opened();
  dialog.setField("name", "Jordan");
  dialog.toggleTracker("device_tracker.sam_watch", true);
  dialog.setField("picture", "/api/image/serve/img1/512x512");
  await dialog._submit();
  assert.deepEqual(writes(ha), [
    { type: "person/create", name: "Jordan", picture: "/api/image/serve/img1/512x512", device_trackers: ["device_tracker.sam_watch"] },
  ]);
  assert.deepEqual(dialog.events.find((e) => e.type === "htbw-person-saved").detail, {
    mode: "create",
    personId: "jordan",
    name: "Jordan",
    complete: true,
  });
  assert.equal(dialog.state.open, false);
  assert.ok(ha.calls.every((c) => !c.type.startsWith("htbw/")), "never through BehavesWell");
});

test("Create refuses an empty name, and asks before a second Person with the same name", async () => {
  const { ha, dialog } = await opened();
  await dialog._submit();
  dialog.setField("name", "alex");
  await dialog._submit();
  assert.deepEqual(writes(ha), []);
  assert.match(dialog.markup(), /A Person named alex already exists\./);
  assert.match(dialog.markup(), /data-field="confirmSame"/);
  dialog.setField("confirmSame", true);
  await dialog._submit();
  assert.deepEqual(writes(ha), [{ type: "person/create", name: "alex" }]);
});

test("Allow login: Person, then Home Assistant's user, its sign-in, then the link, in that order", async () => {
  const { ha, dialog } = await opened();
  dialog.setField("name", "Jordan");
  dialog.setField("allowLogin", true);
  assert.equal(dialog.state.form.username, "jordan", "Home Assistant's suggested username");
  assert.match(dialog.markup(), /type="password"[^>]*autocomplete="new-password"/);
  fillLogin(dialog);
  dialog.setField("localOnly", true);
  await dialog._submit();
  assert.deepEqual(writes(ha), [
    { type: "person/create", name: "Jordan" },
    { type: "config/auth/create", name: "Jordan", group_ids: ["system-users"], local_only: true },
    { type: "config/auth_provider/homeassistant/create", user_id: "user-new", username: "jordan", password: PASSWORD },
    { type: "person/update", person_id: "jordan", name: "Jordan", picture: null, device_trackers: [], user_id: "user-new" },
  ]);
  const withPassword = ha.calls.filter((c) => JSON.stringify(c).includes(PASSWORD));
  assert.deepEqual(withPassword.map((c) => c.type), ["config/auth_provider/homeassistant/create"], "the password goes only to Home Assistant's sign-in");
  assert.equal(dialog.state.open, false);
  assert.equal(dialog.state.form.password, "", "the password does not outlive the dialog");
  assert.ok(!JSON.stringify(dialog.events.map((e) => e.detail)).includes(PASSWORD), "never in an event");
});

test("Administrator follows Home Assistant's own group", async () => {
  const { ha, dialog } = await opened();
  dialog.setField("name", "Jordan");
  fillLogin(dialog);
  dialog.setField("administrator", true);
  await dialog._submit();
  assert.deepEqual(writes(ha)[1].group_ids, ["system-admin"]);
});

test("a refused sign-in removes the unfinished user, keeps the Person and every entry, and continues as Edit", async () => {
  const { ha, dialog } = await opened("create", null, {
    fail: { "config/auth_provider/homeassistant/create": { code: "home_assistant_error", message: "Username already exists" } },
  });
  dialog.setField("name", "Jordan");
  fillLogin(dialog);
  await dialog._submit();
  assert.deepEqual(writes(ha).map((c) => c.type), [
    "person/create",
    "config/auth/create",
    "config/auth_provider/homeassistant/create",
    "config/auth/delete",
  ]);
  assert.deepEqual(writes(ha)[3], { type: "config/auth/delete", user_id: "user-new" });
  assert.equal(dialog.state.open, true);
  assert.equal(dialog.state.mode, "update", "the Person exists now: no duplicate on retry");
  assert.equal(dialog.state.personId, "jordan");
  assert.equal(dialog.state.form.username, "jordan");
  assert.equal(dialog.state.form.password, PASSWORD, "entries are kept for the retry");
  assert.match(dialog.markup(), /role="alert">The Person was saved, but Home Assistant did not create the sign-in\./);
  assert.deepEqual(dialog.events.find((e) => e.type === "htbw-person-saved").detail.complete, false);
  // Retry: no second Person; only the sign-in.
  const retry = homeAssistant();
  dialog._hass = retry.hass;
  dialog.setField("username", "jordan2");
  await dialog._submit();
  assert.deepEqual(writes(retry).map((c) => c.type), [
    "config/auth/create",
    "config/auth_provider/homeassistant/create",
    "person/update",
  ]);
  assert.equal(dialog.state.open, false);
});

test("a refused Create keeps the dialog open with every value and Home Assistant's reason", async () => {
  const { ha, dialog } = await opened("create", null, { fail: { "person/create": { code: "unauthorized" } } });
  dialog.setField("name", "Jordan");
  dialog.toggleTracker("device_tracker.alex_phone", true);
  await dialog._submit();
  assert.equal(dialog.state.open, true);
  assert.equal(dialog.state.form.name, "Jordan");
  assert.deepEqual(dialog.state.form.device_trackers, ["device_tracker.alex_phone"]);
  assert.match(dialog.markup(), /Only a Home Assistant administrator can do this\. Nothing was changed\./);
  assert.equal(writes(ha).length, 1, "no silent retry, no user created");
  assert.ok(!dialog.events.some((e) => e.type === "htbw-person-saved"));
});

test("Edit person: prefilled, the sign-in shown, Save disabled until a change, trackers always sent", async () => {
  const { ha, dialog } = await opened("update", "sam");
  assert.deepEqual(ha.calls.map((c) => c.type), ["person/list", "config/auth/list"]);
  const markup = dialog.markup();
  assert.match(markup, /Edit person/);
  assert.match(markup, /data-account>Can sign in as sam, local network only\./);
  assert.ok(!markup.includes('data-field="allowLogin"'), "an existing sign-in is changed in Home Assistant");
  assert.match(markup, /Settings &gt; People &gt; Users/);
  assert.match(markup, /data-dlg="submit" disabled/);
  await dialog._submit();
  assert.deepEqual(writes(ha), [], "unchanged: nothing is sent");
  dialog.toggleTracker("device_tracker.sam_watch", true);
  await dialog._submit();
  assert.deepEqual(writes(ha), [
    { type: "person/update", person_id: "sam", name: "Sam", picture: SAM.picture, device_trackers: ["device_tracker.sam_watch"] },
  ]);
  assert.ok(!("user_id" in writes(ha)[0]), "the linked user is left as it is");
});

test("BW-REQ-2291: no native Delete Person in Core; the dialog hands deletion to Home Assistant", async () => {
  const { ha, dialog } = await opened("update", "sam");
  const markup = dialog.markup();
  assert.ok(!markup.includes('data-dlg="delete'), "no Delete control of any kind");
  assert.ok(!/>Delete</.test(markup));
  assert.match(markup, /<p class="field-hint" data-delete-handoff>To delete this Person, use Settings &gt; People in Home Assistant\./);
  assert.equal(typeof dialog._openDelete, "undefined");
  assert.equal(typeof dialog._confirmDelete, "undefined");
  dialog.setField("name", "Samantha");
  await dialog._submit();
  assert.deepEqual(ha.calls.map((c) => c.type).filter((t) => t !== "person/list" && t !== "config/auth/list"), ["person/update"]);
  assert.ok(!ha.calls.some((c) => c.type === "person/delete"));
  assert.ok(!dialog.events.some((e) => e.type === "htbw-person-deleted"));
});

test("BW-REQ-2291: no Core module can send person/delete", async () => {
  const api = await import(new URL("../../custom_components/htbw/frontend/api.js", import.meta.url).href);
  assert.equal(api.deletePerson, undefined);
  const { readdirSync, readFileSync } = await import("node:fs");
  const dir = new URL("../../custom_components/htbw/frontend/", import.meta.url);
  for (const name of readdirSync(dir).filter((n) => n.endsWith(".js"))) {
    const source = readFileSync(new URL(name, dir), "utf8");
    assert.ok(!/type:\s*["']person\/delete["']/.test(source), `${name} sends no person/delete`);
  }
});

test("self: a household member's own name and picture through person/update_own_profile only", async () => {
  const { ha, dialog } = await opened("self", "alex");
  assert.deepEqual(ha.calls.map((c) => c.type), ["person/list"], "no user list for a non-administrator");
  const markup = dialog.markup();
  assert.ok(!markup.includes("data-tracker"), "device trackers are an administrator's");
  assert.ok(!markup.includes('data-field="allowLogin"'), "sign-in is an administrator's");
  assert.ok(!markup.includes('data-dlg="delete'));
  dialog.setField("name", "Alexander");
  await dialog._submit();
  assert.deepEqual(writes(ha), [{ type: "person/update_own_profile", name: "Alexander" }]);
  assert.deepEqual(dialog.events.find((e) => e.type === "htbw-person-saved").detail.mode, "self");
});

test("a Person from Home Assistant's configuration files can't be opened for editing", async () => {
  const { ha, dialog } = await opened("update", "robin");
  assert.equal(dialog.state.status, "error");
  assert.match(dialog.markup(), /role="alert">This Person no longer exists in Home Assistant, or is defined in its configuration files\./);
  await dialog._submit();
  assert.deepEqual(writes(ha), []);
});

test("Cancel writes nothing; unsaved input asks through the shared Unsaved changes dialog (DL-223)", async () => {
  const { ha, dialog } = await opened("update", "alex");
  const { guard, asked } = scriptedGuard(LEAVE.KEEP, LEAVE.DISCARD);
  dialog.leaveGuard = guard;
  assert.equal(dialog.requestClose(), true, "nothing entered: closes at once");
  assert.equal(asked.count, 0);
  await dialog.open({ hass: ha.hass, mode: "update", personId: "alex" });
  dialog.setField("name", "Alexander");
  assert.equal(dialog.requestClose(), false);
  await settled();
  assert.equal(asked.count, 1);
  assert.equal(dialog.state.open, true, "Keep editing");
  assert.equal(dialog.state.form.name, "Alexander");
  dialog.requestClose();
  await settled();
  assert.equal(dialog.state.open, false, "Discard changes");
  assert.deepEqual(writes(ha), []);
  assert.equal(dialog.dirty(), false);
});

test("Save and leave saves through the dialog's own Save; a failure keeps everything", async () => {
  const ok = await opened("update", "alex");
  const first = scriptedGuard(LEAVE.SAVE);
  ok.dialog.leaveGuard = first.guard;
  ok.dialog.setField("name", "Alexander");
  ok.dialog.requestClose();
  await settled();
  await settled();
  assert.equal(first.asked.saving, 1);
  assert.equal(writes(ok.ha)[0].type, "person/update");
  assert.equal(ok.dialog.state.open, false);

  const refused = await opened("update", "alex", { fail: { "person/update": { code: "unauthorized" } } });
  const second = scriptedGuard(LEAVE.SAVE);
  refused.dialog.leaveGuard = second.guard;
  refused.dialog.setField("name", "Alexander");
  const outcome = second.guard.leave(() => refused.dialog._close("cancel"), { sources: [refused.dialog.leaveSource] });
  assert.equal(await outcome, OUTCOME.FAILED);
  assert.equal(refused.dialog.state.open, true);
  assert.equal(refused.dialog.state.form.name, "Alexander");
  assert.equal(refused.dialog.dirty(), true);
});

test("unreadable People show an error and allow no write", async () => {
  const { ha, dialog } = await opened("create", null, { fail: { "person/list": { code: 3 } } });
  assert.equal(dialog.state.status, "error");
  assert.match(dialog.markup(), /role="alert">Home Assistant&#39;s People could not be read\./);
  await dialog._submit();
  assert.deepEqual(writes(ha), []);
});

test("the dialog has no delete view", () => {
  assert.equal(view.renderDeleteView, undefined);
});
