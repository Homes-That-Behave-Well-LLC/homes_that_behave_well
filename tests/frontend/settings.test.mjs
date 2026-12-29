// Core Settings (DL-235 to DL-237; Issue #225): the household's roles, each saying whether
// its holders may be caretakers; function first, the roles that may view and control each
// function of the one capability catalog, in a Can view card and a Can control card saved
// together; Refresh Capabilities; and the household's Room Postures. Each card has its own
// Save and Cancel. Pure views and the payload each card's Save sends; the backend enforces
// every rule again (test_household_roles.py, test_room_postures.py,
// test_capability_catalog.py). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  addItem,
  cardDirty,
  cardPayload,
  emptySettingsDraft,
  homePlace,
  removingNames,
  renderSettings,
  settingsDirty,
} from "../../custom_components/htbw/frontend/settings.js";
import { resourcesPayload } from "../../custom_components/htbw/frontend/vocabulary.js";

const READY = (data) => ({ status: "ready", data, error: null });
const VIEW = (extra = {}) => ({
  available: true,
  permissions_available: true,
  guest_role: "guest",
  roles: [
    { role_id: "household", name: null, seeded: true, caretaker_eligible: true, people: [{ person_id: "alex", name: "Alex" }] },
    { role_id: "guest", name: null, seeded: true, caretaker_eligible: false, people: [] },
    { role_id: "role~a1", name: "Nanny", seeded: false, caretaker_eligible: true, people: [] },
    { role_id: "role~b2", name: "Resident", seeded: false, caretaker_eligible: false, people: [{ person_id: "sam", name: "Sam" }] },
  ],
  catalog: { refreshed_at: null, refresh_suggested: true },
  functions: [
    { function: "lighting", category: "devices", applies: { view: true, control: true }, available: true, view: ["household", "role~a1"], control: ["household"] },
    { function: "camera", category: "devices", applies: { view: true, control: false }, available: false, view: ["household"], control: [] },
    { function: "lock", category: "devices", applies: { view: true, control: true }, available: true, view: [], control: [] },
    { function: "temperature", category: "environment", applies: { view: true, control: false }, available: true, view: [], control: [] },
  ],
  retired: [],
  postures: [
    { posture_id: "awake", name: null, default_name: "Awake", seeded: true, current_in: [] },
    { posture_id: "night", name: null, default_name: "Night", seeded: true, current_in: ["Den"] },
    { posture_id: "disrupted", name: null, default_name: "Disrupted", seeded: true, current_in: [] },
    { posture_id: "posture~n1", name: "Nap", default_name: null, seeded: false, current_in: [] },
  ],
  posture_places: ["Den", "Study"],
  home: {
    vocabulary: [{ name: "Family <b>", capability: "calendar", targets: [{ id: "gone", label: null, exists: false, available: false }, { id: "c1", entity_id: "calendar.family", kind: "entity", domain: "calendar", label: "Family", exists: true, available: true, eligible: true }] }],
    capabilities: {
      calendar: [
        { id: "c1", entity_id: "calendar.family", kind: "entity", domain: "calendar", label: "Family", in_scope: true, exists: true, available: true, labels: [] },
        { id: "c2", entity_id: "calendar.trash", kind: "entity", domain: "calendar", label: "Trash", in_scope: true, exists: true, available: true, labels: ["shared"] },
      ],
      "sensor.aqi": [{ id: "a1", entity_id: "sensor.aqi", kind: "entity", domain: "sensor", label: "Outdoor", in_scope: true, exists: true, available: true, labels: [] }],
    },
    capability_ids: ["calendar", "sensor.aqi"],
    capability_names: { "sensor.aqi": "Air quality index" },
    labels: [{ label_id: "shared", name: "Shared" }],
  },
  ai_source: { chosen: ["p1"], choices: [{ id: "p1", name: "Synthetic AI", source: "x", available: true }, { id: "p2", name: "Backup <b>", source: "y", available: false }] },
  ...extra,
});
const ROLES = (extra = {}) => ({ adds: [], renames: {}, retires: {}, next: 1, ...extra });
const DRAFT = (cards = {}) => ({ ...emptySettingsDraft(), ...cards });
const FORM = (extra = {}) => ({ groups: null, showAll: {}, pending: null, error: null, saved: null, ...extra });
const render = (view, settings = {}, form = FORM()) => renderSettings(READY(view), { isAdmin: true, settings, form }).value;

test("the household's meters are shown read-only, or why there are none (DL-252)", () => {
  const card = (energy) => {
    const html = render(VIEW({ energy }));
    const start = html.indexOf('aria-labelledby="settings-energy-title"');
    return html.slice(start, html.indexOf("</section>", start));
  };
  const ready = card({ status: "ready", meters: [{ kind: "grid", name: "Main <b>", available: true }, { kind: "water", name: null, available: false }, { kind: "tidal", name: null, available: true }] });
  assert.match(ready, /<li data-energy-meter="grid">Electricity from the grid: Main &lt;b&gt;<\/li>/);
  assert.match(ready, /<li data-energy-meter="water">Water \(unavailable\)<\/li>/);
  assert.match(ready, />Another kind of meter<\/li>/);
  assert.match(ready, /<a href="\/config\/energy" data-nav>Open Energy settings in Home Assistant<\/a>/);
  assert.match(card({ status: "not_set_up", meters: [] }), /has no meters yet/);
  assert.match(card({ status: "unavailable", meters: [] }), /can&#39;t be read right now[^]*Nothing else is affected/);
  for (const status of ["ready", "not_set_up", "unavailable"]) {
    assert.doesNotMatch(card({ status, meters: [] }), /<input|<select|<button/, "nothing to change or save");
  }
  assert.ok(!render(VIEW()).includes("settings-energy-title"));
});

test("household energy explains itself, is view only and has no Belongs to choice (DL-252)", () => {
  const html = render(VIEW({ functions: [{ function: "household_energy", category: "information", behaveswell: true, scopes: ["home"], place: null, sources: ["energy"], applies: { view: true, control: false }, available: true, view: ["household"], control: [] }] }));
  const help = html.slice(html.indexOf('data-function-help="household_energy"'), html.indexOf("</details>", html.indexOf('data-function-help="household_energy"')));
  assert.match(help, /Energy, water and gas use<\/h4>/);
  assert.match(help, /While Home Assistant&#39;s Energy dashboard has at least one meter\./);
  assert.match(help, /The meters: Home Assistant&#39;s Energy dashboard settings\./);
  assert.doesNotMatch(help, /Room Posture|Place Setup|under Home/);
  assert.ok(!html.includes('data-settings-place="household_energy"'));
  assert.match(html, /data-operation="control"[^>]*>[^]*?data-not-applicable/);
});

test("only an administrator sees the settings; anyone else is told so and offered nothing", () => {
  const view = renderSettings(READY(VIEW()), { isAdmin: false, settings: {} }).value;
  assert.match(view, /data-settings-admin-only>Only a Home Assistant administrator can change these settings\./);
  assert.ok(!/<input|<button/.test(view));
  assert.match(renderSettings(READY({ available: false }), { isAdmin: true, settings: {} }).value, /data-settings-unavailable/);
});

test("roles: the household's own, with stable ids, where each is used, and which can be removed", () => {
  const view = render(VIEW());
  assert.match(view, /id="settings-roles-title"[^>]*>Roles/);
  assert.match(view, /data-role="household">.*value="Household" data-settings-rename="household" data-card="roles">/s);
  assert.match(view, /data-role="household">.*<p class="subject-meta">Assigned to Alex<\/p>/s);
  assert.match(view, /data-role="guest">.*Used when the Home hasn&#39;t recognized who&#39;s there, and for anyone without another role · Not assigned to anyone/s);
  // Caretaker eligibility is a checkbox on each role, never on a Person (DL-237): not only
  // Household, and Guest can be ticked too.
  assert.match(view, /data-settings-eligible="household" data-card="roles" aria-label="People with the Household role can be chosen as a caretaker" checked> Eligible as caretaker/);
  assert.match(view, /data-settings-eligible="role~a1" data-card="roles" aria-label="People with the Nanny role can be chosen as a caretaker" checked>/);
  assert.match(view, /data-settings-eligible="guest" data-card="roles" aria-label="People with the Guest role can be chosen as a caretaker">/);
  assert.match(view, /data-settings-eligible="role~b2" data-card="roles"[^>]*"> Eligible as caretaker/);
  // The seeded roles are renamable and never removable; an assigned role can't be removed.
  assert.ok(!view.includes('data-item-id="household"'));
  assert.ok(!view.includes('data-item-id="guest"'));
  assert.match(view, /data-role="role~b2">.*Can&#39;t be removed while it&#39;s assigned/s);
  assert.match(view, /data-action="settings-retire" data-card="roles" data-item-id="role~a1" aria-label="Remove the Nanny role">Remove<\/button>/);
  // Each card has its own Save, inactive while nothing has changed.
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="roles" aria-label="Save roles" disabled>Save/);
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="permissions" aria-label="Save capability permissions" disabled>Save/);
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="postures" aria-label="Save Room Postures" disabled>Save/);
  // ...and its own Cancel, inactive too.
  assert.match(view, /data-action="settings-cancel" data-card="roles" aria-label="Discard unsaved changes to Roles" disabled>Cancel/);
  assert.match(view, /data-action="settings-cancel" data-card="permissions" aria-label="Discard unsaved changes to Capability settings and permissions" disabled>Cancel/);
  assert.match(view, /data-action="settings-cancel" data-card="postures" aria-label="Discard unsaved changes to Room Postures" disabled>Cancel/);
});

test("BW-REQ-2385: Capability permissions: one card for each capability, alphabetically, with its Can view and Can control roles", () => {
  const view = render(VIEW());
  assert.match(view, /id="settings-functions-title"[^>]*>Capability settings and permissions</);
  // One outer card holds a card for each capability (DL-249), once each, alphabetically by the
  // shown name (DL-242): the catalog's names, with no category headings.
  const order = (markup) => [...markup.matchAll(/<li class="settings-capability" data-function="([^"]+)"/g)].map((m) => m[1]);
  assert.deepEqual(order(view), ["camera", "lighting", "lock", "temperature"]);
  // A capability's card: its name, where it belongs, then Can view and Can control last.
  const card = (id) => view.slice(view.indexOf(`<li class="settings-capability" data-function="${id}"`)).split("</section></li>")[0];
  assert.match(card("lighting"), /<section aria-labelledby="settings-capability-lighting"><details class="function-help" data-function-help="lighting"><summary[^>]*><h4 id="settings-capability-lighting" class="care-heading">Lighting<\/h4>.*?<\/details><p class="settings-place">.*?data-settings-place="lighting".*?<legend class="settings-operation-name">Can view<\/legend>.*?<legend class="settings-operation-name">Can control<\/legend>(?:(?!<details|<select).)*$/s);
  assert.ok(!view.includes("settings-category"));
  // A capability derived from Home Assistant (DL-242) is listed by Home Assistant's name,
  // sorted with the rest.
  const derived = render(VIEW({ functions: [
    ...VIEW().functions,
    { function: "sensor.wind_speed", name: "Wind speed", derived: true, scopes: ["person"], applies: { view: true, control: false }, available: true, view: [], control: [] },
    { function: "button", name: "Button", derived: true, scopes: ["place"], applies: { view: true, control: true }, available: true, view: [], control: [] },
  ] }));
  assert.deepEqual(order(derived), ["button", "camera", "lighting", "lock", "temperature", "sensor.wind_speed"]);
  assert.match(derived, /data-function="sensor\.wind_speed"[^]*?<h4 id="settings-capability-sensor_wind_speed" class="care-heading">Wind speed<\/h4>/);
  assert.match(derived, /data-function-help="sensor\.wind_speed">[^]*?It follows each Person rather than a Room/);
  // Several roles may use one function; every checkbox names the function, role and operation.
  assert.match(view, /data-settings-permission="lighting" data-operation="view" data-role-id="household" aria-label="Can view: Lighting, Household" checked> Household/);
  assert.match(view, /data-settings-permission="lighting" data-operation="view" data-role-id="role~a1" aria-label="Can view: Lighting, Nanny" checked> Nanny/);
  assert.match(view, /data-settings-permission="lighting" data-operation="control" data-role-id="role~a1" aria-label="Can control: Lighting, Nanny"> Nanny/);
  // A read-only capability has no control checkbox: Not applicable instead.
  assert.ok(!view.includes('data-settings-permission="temperature" data-operation="control"'));
  assert.match(card("temperature"), /data-operation="control"><p class="settings-operation-name">Can control<\/p><p class="subject-meta" data-not-applicable aria-label="Can control doesn&#39;t apply to Temperature">Not applicable/);
  assert.match(view, /data-settings-permission="temperature" data-operation="view"/);
  // A function nobody was chosen for has nothing ticked, the Guest role included.
  assert.ok(!/data-settings-permission="lock"[^>]*checked/.test(view), "a function with no saved permission permits no role");
  // A function no longer available is kept, said to be not in effect.
  assert.match(view, /data-function="camera" data-available="false">.*?data-function-unavailable>Not available now: kept, but not in effect/s);
  // One Save and one Cancel for all of them; no Save inside a capability's card.
  assert.equal((view.match(/data-action="settings-save" data-card="permissions"/g) ?? []).length, 1);
  for (const id of order(view)) {
    assert.ok(!card(id).includes('data-action="settings-save"'), id);
  }
  const none = render(VIEW({ functions: [] }));
  assert.match(none, /data-no-functions>No capabilities are recorded yet\. Choose Refresh Capabilities to find them\./);
  const unreadable = render(VIEW({ permissions_available: false }));
  assert.match(unreadable, /data-permissions-unavailable>Capability permissions can&#39;t be read right now, so none are in effect\./);
  assert.ok(!unreadable.includes("data-settings-permission"));
});

test("Refresh Capabilities: when it last ran, whether to run it, and what it found; it says where a capability starts (DL-251)", () => {
  const never = render(VIEW());
  assert.match(never, /data-settings-refresh><p class="subject-meta">Capabilities haven&#39;t been refreshed yet\. When you refresh, the Household role can view and control anything that has no permissions yet, except that locks, alarm panels, doors and gates start with view only\. Other roles start with nothing, and what you&#39;ve saved never changes\.<\/p><p class="notice" data-refresh-suggested>/);
  assert.match(never, /data-action="settings-refresh" data-card="permissions" aria-label="Refresh Capabilities from Home Assistant">Refresh Capabilities/);
  const current = render(VIEW({ catalog: { refreshed_at: "2026-12-28T10:00:00+00:00", refresh_suggested: false } }));
  assert.match(current, /Capabilities last refreshed /);
  assert.ok(!current.includes("data-refresh-suggested"));
  const busy = render(VIEW(), { pending: "refresh" });
  assert.match(busy, /role="status" class="subject-meta">Refreshing…/);
  assert.match(busy, /data-action="settings-refresh"[^>]*disabled>/);
  const found = render(VIEW(), { refreshed: { new: ["lock"], returned: ["camera"], unavailable: ["fan"], changed: [] } });
  assert.match(found, /role="status" data-refresh-result><p class="success">Refreshed: 1 new, 1 available again, 1 no longer available\.<\/p>/);
  assert.match(found, /<li>New: Lock<\/li><li>Available again, with the roles it had: Camera<\/li><li>No longer available: kept, not in effect: Fan<\/li>/);
  const family = VIEW({ roles: [{ role_id: "household", name: "Family", seeded: true, people: [] }] });
  assert.match(render(family, { refreshed: { new: [], returned: [], unavailable: [], changed: [], started: ["lighting"] } }), /<li>Now permitted for Family \(locks, alarm panels, doors and gates: view only\): Lighting<\/li>/);
  assert.match(render(VIEW(), { refreshed: { new: [], returned: [], unavailable: [], changed: [] } }), /Refreshed: nothing changed\./);
});

test("caretaker eligibility is saved with the Roles card, and only when it changes", () => {
  const view = VIEW();
  const same = DRAFT({ roles: ROLES({ eligibility: { household: true, guest: false } }) });
  assert.equal(cardDirty(view, same, "roles"), false, "ticking the saved value again is not a change");
  const changed = DRAFT({ roles: ROLES({ eligibility: { guest: true, "role~a1": false } }) });
  assert.deepEqual(cardPayload(view, changed, "roles"), { adds: {}, renames: {}, retires: [], eligibility: { guest: true, "role~a1": false } });
  assert.equal(cardDirty(view, changed, "permissions"), false, "never another card's change");
  // A new role is not eligible unless it is ticked.
  const { key, draft } = addItem(ROLES());
  const plain = DRAFT({ roles: { ...draft, adds: [{ key, name: "Nurse" }] } });
  assert.deepEqual(cardPayload(view, plain, "roles").eligibility, {});
  const ticked = DRAFT({ roles: { ...draft, adds: [{ key, name: "Nurse" }], eligibility: { [key]: true } } });
  assert.deepEqual(cardPayload(view, ticked, "roles").eligibility, { [key]: true });
  assert.match(render(view, { draft: ticked }), /data-role-new="new:1">.*data-settings-eligible="new:1" data-card="roles" aria-label="People with the Nurse role can be chosen as a caretaker" checked>/s);
  // A role being removed sends no eligibility for it.
  const retiring = DRAFT({ roles: ROLES({ retires: { "role~a1": true }, eligibility: { "role~a1": false } }) });
  assert.deepEqual(cardPayload(view, retiring, "roles"), { adds: {}, renames: {}, retires: ["role~a1"], eligibility: {} });
  assert.match(render(view, { draft: changed }), /class="button accent" data-action="settings-save" data-card="roles"[^>]*>Save<\/button> <button type="button" class="button outlined" data-action="settings-cancel" data-card="roles" aria-label="Discard unsaved changes to Roles">Cancel/);
});

test("only real changes are sent, each card's on its own: names, removals and permissions", () => {
  const view = VIEW();
  assert.equal(settingsDirty(view, emptySettingsDraft()), false);
  // Typing the shown name again is not a change.
  assert.equal(settingsDirty(view, DRAFT({ roles: ROLES({ renames: { household: " Household " } }) })), false);
  assert.equal(settingsDirty(view, DRAFT({ postures: ROLES({ renames: { awake: "Awake" } }) })), false);
  // Ticking the stored roles again, in another order, is not a change.
  assert.equal(settingsDirty(view, DRAFT({ permissions: { lighting: { view: ["role~a1", "household"] } } })), false);
  const { key, draft: added } = addItem(ROLES());
  assert.equal(key, "new:1");
  const drafts = DRAFT({
    roles: { ...added, adds: [{ key, name: " Cleaner " }], renames: { household: "Family" }, retires: { "role~a1": true } },
    permissions: { lock: { control: ["household"] }, lighting: { view: ["household", "role~a1"] } },
    postures: ROLES({ adds: [{ key: "new:1", name: "Away" }], renames: { night: "Sleep" }, retires: { "posture~n1": true } }),
  });
  // Roles: only the role changes, never permissions.
  assert.deepEqual(cardPayload(view, drafts, "roles"), { adds: { "new:1": "Cleaner" }, renames: { household: "Family" }, retires: ["role~a1"], eligibility: {} });
  // Permissions: only the saved roles may be named; nothing from the Roles card.
  assert.deepEqual(cardPayload(view, drafts, "permissions"), { permissions: { lock: { control: ["household"] } }, placements: {}, levels: {} });
  // Room Postures: only the vocabulary.
  assert.deepEqual(cardPayload(view, drafts, "postures"), { adds: { "new:1": "Away" }, renames: { night: "Sleep" }, retires: ["posture~n1"] });
  for (const card of ["roles", "permissions", "postures"]) {
    assert.equal(cardDirty(view, drafts, card), true, card);
    assert.equal(cardDirty(view, DRAFT({ [card]: drafts[card] }), card), true);
    for (const other of ["roles", "permissions", "postures"].filter((c) => c !== card)) {
      assert.equal(cardDirty(view, DRAFT({ [card]: drafts[card] }), other), false, `${card} never makes ${other} unsaved`);
    }
  }
  assert.deepEqual(removingNames(view, drafts.roles, "roles"), ["Nanny"]);
  assert.deepEqual(removingNames(view, drafts.postures, "postures"), ["Nap"]);
  const shown = render(view, { draft: drafts });
  assert.match(shown, /data-role-new="new:1">.*value=" Cleaner " data-settings-new="new:1" data-card="roles">/s);
  // A role not saved yet is not offered under functions until the Roles card is saved.
  assert.ok(!/data-settings-permission="lock"[^>]*data-role-id="new:1"/.test(shown));
  assert.match(shown, /data-role="role~a1">.*data-role-removing>Will be removed when saved<\/span> <button type="button" class="button outlined" data-action="settings-keep" data-card="roles" data-item-id="role~a1"/s);
  assert.match(shown, /class="button accent" data-action="settings-save" data-card="roles"/);
  assert.match(shown, /class="button accent" data-action="settings-save" data-card="permissions"/);
  assert.match(shown, /class="button accent" data-action="settings-save" data-card="postures"/);
});

test("Room Postures: the household's vocabulary, where it is current, and what can be removed", () => {
  const view = render(VIEW());
  assert.match(view, /id="settings-postures-title"[^>]*>Room Postures/);
  assert.match(view, /data-posture-places>Used by Den, Study\./);
  assert.match(view, /data-posture="awake">.*value="Awake" data-settings-rename="awake" data-card="postures">/s);
  assert.match(view, /data-posture="posture~n1">.*value="Nap"/s);
  // The current posture of a Place can't be removed; the others can.
  assert.match(view, /data-posture="night">.*Can&#39;t be removed while it&#39;s a Place&#39;s current posture.*Current posture in Den/s);
  assert.ok(!view.includes('data-card="postures" data-item-id="night"'));
  assert.match(view, /data-action="settings-retire" data-card="postures" data-item-id="awake" aria-label="Remove the Awake posture">Remove/);
  assert.match(view, /data-posture="awake">.*Not the current posture of any Place/s);
  assert.match(view, /data-action="settings-add" data-card="postures"[^>]*>Add posture/);
  // Adding a posture creates no behaviour, and the page says so.
  assert.match(view, /doesn&#39;t create any automatic behavior/);
  assert.match(render(VIEW({ posture_places: [] })), /data-posture-places>No Place uses Room Postures yet\./);
  // Room Posture is a function like any other, offered when a Place uses it.
  const fn = render(VIEW({ functions: [{ function: "room_posture", category: "behaveswell", applies: { view: true, control: true }, available: true, view: [], control: [] }] }));
  assert.match(fn, /<ul class="settings-capabilities"><li class="settings-capability" data-function="room_posture" data-available="true"><section[^>]*>.*?<h4[^>]*>Room Posture<\/h4>.*?<div class="settings-operations"><fieldset/s);
  assert.ok(!/data-settings-permission="room_posture"[^>]*checked/.test(fn), "nobody is permitted until chosen");
});

test("BW-REQ-2418, BW-REQ-2395: the Home is set up in the Room vocabulary editor, keeps what is missing and says it grants nothing", () => {
  const view = render(VIEW());
  assert.ok(view.indexOf('id="settings-home-title"') < view.indexOf('id="settings-roles-title"'), "first on the page");
  assert.match(view, /Choosing something here gives nobody access/);
  // Category, what it is called, then what belongs; names are escaped.
  assert.match(view, /<select id="group-capability-0"[^>]*><option value="">Choose…<\/option><option value="sensor\.aqi" >Air quality index<\/option><option value="calendar" selected>/);
  assert.match(view, /What do you call this\?<\/label><input id="group-name-0"[^>]*value="Family &lt;b&gt;"/);
  assert.match(view, /Filter by Labels/);
  assert.match(view, /value="No longer in Home Assistant"/, "a missing one is kept and says so");
  assert.match(view, /<span class="combo-label">Trash<\/span><span class="combo-secondary">calendar\.trash<\/span>/, "its entity ID, never the stored identifier");
  assert.ok(!view.includes("data-show-all"), "everything offered is the Home's: there is no Show all");
  assert.match(view, /data-save-group="0" disabled/);
  // A capability that moved away is kept and explained.
  const moved = VIEW();
  moved.home.capability_ids = ["sensor.aqi"];
  assert.match(render(moved), /data-capability-retired>This capability no longer belongs to the Home/);
  // What is sent names each resource by its stable identifier.
  const home = homePlace(VIEW());
  assert.deepEqual(resourcesPayload([{ name: " Family ", capability: "calendar", targets: ["c1"], labels: ["shared"] }]), [{ name: "Family", capability: "calendar", resources: ["c1"] }]);
  assert.equal(home.vocabulary[0].targets[0].label, "No longer in Home Assistant");
  assert.equal(homePlace({ available: false }), null);
});

test("BW-REQ-2395: the AI source is one choice with its own Save, and one that is unavailable says so", () => {
  const view = render(VIEW());
  assert.match(view, /<label for="settings-ai-source">AI service<\/label><select id="settings-ai-source"[^>]*><option value="">Not chosen<\/option><option value="p1" selected>Synthetic AI<\/option><option value="p2">Backup &lt;b&gt; \(unavailable\)<\/option>/);
  assert.match(view, /data-action="settings-save" data-card="ai_source" aria-label="Save AI source" disabled>Save/);
  assert.match(render(VIEW({ ai_source: { chosen: [], choices: [] } })), /data-ai-none>Home Assistant has no AI service that supports conversation agents yet\./);
  assert.deepEqual(cardPayload(VIEW(), DRAFT({ ai_source: { source: "p1" } }), "ai_source"), { changes: {} });
  const none = DRAFT({ ai_source: { source: "" } });
  assert.deepEqual(cardPayload(VIEW(), none, "ai_source"), { changes: { ai_source: [] } });
  assert.equal(cardDirty(VIEW(), none, "ai_source"), true);
  assert.equal(cardDirty(VIEW(), none, "roles"), false);
});

test("a refused save shows on its own card, and controls wait while any card saves", () => {
  const draft = DRAFT({ roles: ROLES({ renames: { guest: "Visitor" } }) });
  const refused = render(VIEW(), { draft, error: { card: "roles", code: "roles_not_saved" } });
  assert.match(refused, /role="alert" id="settings-roles-error" data-settings-error="roles">/);
  assert.equal((refused.match(/data-settings-error=/g) ?? []).length, 1, "only that card shows it");
  const posture = render(VIEW(), { draft, error: { card: "postures", code: "posture_in_use" } });
  assert.match(posture, /data-settings-error="postures">A posture that&#39;s the current posture of a Place can&#39;t be removed\./);
  const busy = render(VIEW(), { draft, pending: "roles" });
  assert.match(busy, /role="status" class="subject-meta">Saving…/);
  assert.match(busy, /data-action="settings-save" data-card="roles"[^>]*disabled>/);
  assert.match(busy, /data-settings-rename="household" data-card="roles" disabled>/);
  const saved = render(VIEW(), { saved: "postures" });
  assert.match(saved, /data-settings-saved="postures">Saved\./);
});

// DL-240 (BW-REQ-2351): every function in the matrix has accessible help: a native disclosure (keyboard and
// screen-reader operable, never hover-only) saying what it does, when it is available, what
// each operation permits and doesn't, what provides it now and where it is set up. It shows
// only what the view already holds and changes nothing.
test("every function has an information popover that explains it and grants nothing", () => {
  // BW-REQ-2351
  const view = VIEW({
    functions: [
      { function: "lighting", category: "devices", applies: { view: true, control: true }, available: true, sources: ["synthetic_lights"], room_vocabulary: true, behaveswell: false, view: ["household"], control: [] },
      { function: "camera", category: "devices", applies: { view: true, control: false }, available: false, sources: [], room_vocabulary: false, behaveswell: false, view: ["household"], control: [] },
      { function: "room_posture", category: "behaveswell", applies: { view: true, control: true }, available: true, sources: ["htbw"], room_vocabulary: false, behaveswell: true, view: [], control: [] },
    ],
  });
  const html = render(view);
  // One per capability, each a <details> named for it.
  assert.equal((html.match(/<details class="function-help"/g) ?? []).length, 3);
  assert.match(html, /<details class="function-help" data-function-help="lighting"><summary title="About Lighting"><h4[^>]*>Lighting<\/h4><svg viewBox="0 0 24 24" aria-hidden="true"><path d="[^"]+"\/><\/svg><span class="visually-hidden">About<\/span><\/summary>/);
  const lighting = html.slice(html.indexOf('data-function-help="lighting"'), html.indexOf("</details>", html.indexOf('data-function-help="lighting"')));
  assert.match(lighting, /<dt>What it does<\/dt><dd>Turns lights on and off/);
  // Every setting in the card is explained, where it belongs included (DL-247).
  assert.match(lighting, /<dt>Belongs to<\/dt><dd>Which page sets it up\. Home: .* Person: .* Room: .* Ignore: .* Suggested is .*gives nobody access\.<\/dd>/);
  assert.match(lighting, /<dt>Can view<\/dt><dd>/);
  assert.match(lighting, /<dt>Can control<\/dt><dd>/);
  assert.match(lighting, /<dt>What it doesn&#39;t authorize<\/dt><dd>/);
  assert.match(lighting, /Operational Trust checks every request/);
  assert.match(lighting, /Provided now by: synthetic_lights\./);
  assert.match(lighting, /Place Setup, under Devices &amp; Capabilities/);
  // Unavailable: said so, with its permissions kept but not in effect.
  const camera = html.slice(html.indexOf('data-function-help="camera"'), html.indexOf("</details>", html.indexOf('data-function-help="camera"')));
  assert.match(camera, /Not available now\. Its permissions are kept, but permit nothing until Home Assistant provides it again\./);
  assert.match(camera, /<dt>Can control<\/dt><dd>Not applicable/);
  // BehavesWell's own: available while a Place uses it, configured in Place Setup.
  const posture = html.slice(html.indexOf('data-function-help="room_posture"'), html.indexOf("</details>", html.indexOf('data-function-help="room_posture"')));
  assert.match(posture, /Used now by: Den, Study\./);
  assert.match(posture, /Room Postures card below/);
  assert.ok(!posture.includes("<dt>Belongs to"), "Room Posture has no place to choose");
  assert.ok(!/<input/.test(lighting + camera + posture), "help offers no control");
});

test("DL-247: one Belongs to dropdown per capability, beside its name, showing the suggestion until the household chooses", () => {
  const functions = [
    { function: "lighting", scopes: ["place"], place: null, applies: { view: true, control: true }, available: true, view: [], control: [] },
    { function: "calendar", scopes: ["person", "home"], place: "person", applies: { view: true, control: true }, available: true, view: [], control: [] },
    { function: "camera", scopes: ["place"], place: "ignore", applies: { view: true, control: false }, available: true, view: ["household"], control: [] },
    { function: "room_posture", behaveswell: true, scopes: ["place"], place: null, applies: { view: true, control: true }, available: true, view: [], control: [] },
  ];
  const data = VIEW({ functions });
  const view = render(data);
  assert.equal((view.match(/<select[^>]*data-settings-place=/g) ?? []).length, 3, "one control each, none for Room Posture");
  assert.match(view, /data-settings-place="lighting" aria-label="Where Lighting belongs"><option value="" selected>Suggested \(Room\)<\/option><option value="home">Home<\/option><option value="person">Person<\/option><option value="place">Room<\/option><option value="ignore">Ignore<\/option>/);
  assert.match(view, /<option value="">Suggested \(Person, Home\)<\/option><option value="home">Home<\/option><option value="person" selected>/);
  assert.equal((view.match(/data-ignored/g) ?? []).length, 1);
  assert.match(view, /data-ignored><section[^>]*><details class="function-help" data-function-help="camera">/, "an ignored capability still explains itself");
  assert.ok(!view.includes('data-settings-permission="camera"'), "an ignored capability has nothing to set");

  const drafts = DRAFT({ permissions: { lighting: { place: "home" }, calendar: { place: "" }, camera: { place: "ignore" } } });
  assert.deepEqual(cardPayload(data, drafts, "permissions"), { permissions: {}, placements: { lighting: "home", calendar: null }, levels: {} });
  assert.ok(cardDirty(data, drafts, "permissions"));
  assert.ok(!cardDirty(data, DRAFT({ permissions: { lighting: { place: "" } } }), "permissions"));
});

test("BW-REQ-2421: the Home's services show the security level of each; none set up shows no card", () => {
  const entry = { name: "Outside", capability: "weather", levels: { view: { level: "open", suggested: "open", chosen: false } } };
  const shown = render(VIEW({ security_levels: [entry] }));
  assert.match(shown, /<option value="" selected>Suggested \(Open\)<\/option>/);
  assert.match(shown, /aria-label="To view, Outside: security level"/);
  assert.ok(!render(VIEW({ security_levels: [] })).includes("security-levels-title"));
  assert.match(render(VIEW({ security_levels: null })), /data-security-levels-unavailable/);
});

test("each capability's card holds its security levels, warns when one is lowered and sends only what changed (DL-258)", () => {
  const levels = { view: { level: "confirm", suggested: "confirm", chosen: false }, control: { level: "open", suggested: "strict", chosen: true } };
  const lock = { function: "lock", category: "devices", applies: { view: true, control: true }, available: true, view: [], control: [], levels };
  const data = VIEW({ functions: [lock, { function: "temperature", category: "environment", applies: { view: true, control: false }, available: true, view: [], control: [], levels: {} }] });
  const shown = render(data);
  assert.equal((shown.match(/<select[^>]*data-settings-level=/g) ?? []).length, 2, "one for each operation, none where the backend gives none");
  assert.match(shown, /aria-label="Can control, Lock: security level" aria-describedby="settings-level-lock-control-lower"/);
  assert.match(shown, /id="settings-level-lock-control-lower" data-level-lower>Less strict than suggested: a voice request needs only/);
  assert.match(shown, /<dt>Security level for voice<\/dt>/);
  const drafts = DRAFT({ permissions: { lock: { levels: { view: "strict", control: "" } } } });
  assert.deepEqual(cardPayload(data, drafts, "permissions").levels, { lock: { view: "strict", control: null } });
  assert.ok(cardDirty(data, drafts, "permissions"));
  assert.ok(!cardDirty(data, DRAFT({ permissions: { lock: { levels: { view: "", control: "open" } } } }), "permissions"));
});
