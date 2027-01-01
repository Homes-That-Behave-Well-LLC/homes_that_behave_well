// Entire Home > Setup (DL-235 to DL-237; Issue #225): the household's roles, each saying whether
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
  withPermission,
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
// The capability list open, unless a test says otherwise (DL-276: it folds to one line).
const render = (view, settings = {}, form = FORM()) => renderSettings(READY(view), { isAdmin: true, settings: { listOpen: true, ...settings }, form }).value;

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
  // Energy not turned on in Home Assistant is no fault, and has no settings page (DL-277).
  const off = card({ status: "not_enabled", meters: [] });
  assert.match(off, /class="subject-meta">Energy isn&#39;t turned on in Home Assistant/);
  assert.ok(!off.includes("can&#39;t be read") && !off.includes("/config/energy"));
  for (const status of ["ready", "not_set_up", "not_enabled", "unavailable"]) {
    assert.doesNotMatch(card({ status, meters: [] }), /<input|<select|<button/, "nothing to change or save");
  }
  assert.ok(!render(VIEW()).includes("settings-energy-title"));
});

test("household energy explains itself, is view only and has no Belongs to choice (DL-252)", () => {
  const html = render(VIEW({ functions: [{ function: "household_energy", category: "information", behaveswell: true, scopes: ["home"], place: null, sources: ["energy"], applies: { view: true, control: false }, available: true, view: ["household"], control: [] }] }));
  const help = html.slice(html.indexOf('data-function-help="household_energy"'), html.indexOf("</details>", html.indexOf('data-function-help="household_energy"')));
  assert.match(help, /Energy, water and gas use<\/h4>/);
  assert.match(help, /<dt>Provided by<\/dt><dd>energy<\/dd>/);
  assert.match(help, /<dt>Where to change it<\/dt><dd><ul><li>Home Assistant&#39;s Energy dashboard settings\. BehavesWell never changes the meters\.<\/li><\/ul>/);
  assert.doesNotMatch(help, /Room Posture|Place Setup|<dt>Belongs to/);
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
  assert.match(view, /data-role="household">.*<\/div><p class="subject-meta settings-role-note">Assigned to Alex<\/p>/s);
  assert.match(view, /data-role="guest">.*Used when the home hasn&#39;t recognized who&#39;s there, and for anyone without another role · Not assigned to anyone/s);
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
  // A capability's card (DL-272): its bannered name, who provides it, where it belongs, then the
  // bannered Can view and Can control last.
  const card = (id) => view.slice(view.indexOf(`<li class="settings-capability" data-function="${id}"`)).split("</section></li>")[0];
  assert.match(card("lighting"), /<section aria-labelledby="settings-capability-lighting"><details class="function-help" data-function-help="lighting"><summary[^>]*><h4 id="settings-capability-lighting" class="care-heading">Lighting<\/h4>.*?<\/details><p class="subject-meta" data-provided-by>.*?<p class="settings-place">.*?data-settings-place="lighting".*?<legend class="settings-operation-name banner light">Can view<\/legend>.*?<legend class="settings-operation-name banner light">Can control<\/legend>(?:(?!<details|<select).)*$/s);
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
  assert.match(derived, /data-function-help="sensor\.wind_speed">[^]*?<li>People: each Person&#39;s Setup<\/li>/);
  // Several roles may use one function; every checkbox names the function, role and operation.
  assert.match(view, /data-settings-permission="lighting" data-operation="view" data-role-id="household" aria-label="Can view: Lighting, Household" checked> Household/);
  assert.match(view, /data-settings-permission="lighting" data-operation="view" data-role-id="role~a1" aria-label="Can view: Lighting, Nanny" checked> Nanny/);
  assert.match(view, /data-settings-permission="lighting" data-operation="control" data-role-id="role~a1" aria-label="Can control: Lighting, Nanny"> Nanny/);
  // A read-only capability has no control checkbox: Not applicable instead.
  assert.ok(!view.includes('data-settings-permission="temperature" data-operation="control"'));
  assert.match(card("temperature"), /data-operation="control"><p class="settings-operation-name banner light">Can control<\/p><p class="subject-meta" data-not-applicable aria-label="Can control doesn&#39;t apply to Temperature">Not applicable/);
  assert.match(view, /data-settings-permission="temperature" data-operation="view"/);
  // A function nobody was chosen for has nothing ticked, the Guest role included.
  assert.ok(!/data-settings-permission="lock"[^>]*checked/.test(view), "a function with no saved permission permits no role");
  // A function no longer available is kept, said to be not in effect.
  assert.match(view, /data-function="camera" data-state="used" data-available="false">.*?data-function-unavailable>Not available now\./s);
  // One Save and one Cancel for all of them; no Save inside a capability's card.
  assert.equal((view.match(/data-action="settings-save" data-card="permissions"/g) ?? []).length, 1);
  for (const id of order(view)) {
    assert.ok(!card(id).includes('data-action="settings-save"'), id);
  }
  const none = render(VIEW({ functions: [] }));
  assert.match(none, /data-no-functions>No capabilities are recorded yet\. BehavesWell adds them shortly after Home Assistant starts\./);
  const unreadable = render(VIEW({ permissions_available: false }));
  assert.match(unreadable, /data-permissions-unavailable>Capability permissions can&#39;t be read right now, so none are in effect\./);
  assert.ok(!unreadable.includes("data-settings-permission"));
});

test("Refresh Capabilities: the list keeps itself current, when it was updated, and what a refresh found (DL-272)", () => {
  const never = render(VIEW());
  assert.match(never, /data-settings-refresh><p class="subject-meta">BehavesWell keeps this list up to date with Home Assistant\. It hasn&#39;t been updated yet\.<\/p><p class="notice" data-refresh-suggested>/);
  assert.match(never, /data-action="settings-refresh" data-card="permissions" aria-label="Refresh Capabilities from Home Assistant">Refresh Capabilities/);
  const current = render(VIEW({ catalog: { refreshed_at: "2026-12-28T10:00:00+00:00", refresh_suggested: false } }));
  assert.match(current, /Last updated /);
  assert.ok(!current.includes("data-refresh-suggested"));
  const busy = render(VIEW(), { pending: "refresh" });
  assert.match(busy, /role="status" class="subject-meta">Refreshing…/);
  assert.match(busy, /data-action="settings-refresh"[^>]*disabled>/);
  const found = render(VIEW(), { refreshed: { new: ["lock"], returned: ["camera"], unavailable: ["fan"], changed: [] } });
  assert.match(found, /role="status" data-refresh-result><p class="success">Refreshed: 1 new, 1 available again, 1 no longer available\.<\/p>/);
  assert.match(found, /<li>New, waiting for your review: Lock<\/li><li>Available again, with the roles it had: Camera<\/li><li>No longer available: kept, not in effect: Fan<\/li>/);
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
  assert.deepEqual(cardPayload(view, drafts, "permissions"), { permissions: { lock: { control: ["household"] } }, placements: {}, confirms: {}, learning: {} });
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
  assert.match(fn, /<ul class="settings-capabilities"><li class="settings-capability" data-function="room_posture" data-state="used" data-available="true"><section[^>]*>.*?<h4[^>]*>Room Posture<\/h4>.*?<div class="settings-operations"><fieldset/s);
  assert.ok(!/data-settings-permission="room_posture"[^>]*checked/.test(fn), "nobody is permitted until chosen");
});

test("BW-REQ-2418, BW-REQ-2395: the Home is set up in the Room vocabulary editor, keeps what is missing and says it grants nothing", () => {
  const view = render(VIEW());
  const at = (id) => view.indexOf(`id="${id}"`);
  // By the Framework (DL-272): Operational Trust, then Foundation; a stage with nothing isn't shown.
  assert.ok(at("settings-roles-title") < at("settings-functions-title"));
  // The two short cards first, then the vocabulary, which grows (DL-276).
  assert.ok(at("settings-functions-title") < at("settings-ai-title") && at("settings-ai-title") < at("settings-postures-title") && at("settings-postures-title") < at("settings-home-title"));
  assert.deepEqual([...view.matchAll(/data-framework-section="([^"]+)"/g)].map((m) => m[1]), ["operational-trust", "foundation"]);
  assert.match(render(VIEW({ energy: { status: "not_set_up", meters: [] } })), /data-framework-section="truth"/);
  assert.match(view, /Choosing something here gives nobody access/);
  // Category, what it is called, then what belongs; names are escaped.
  assert.match(view, /<select id="group-capability-0"[^>]*><option value="">Choose…<\/option><option value="sensor\.aqi" >Air quality index<\/option><option value="calendar" selected>/);
  assert.match(view, /What do you call this\?<\/label><input id="group-name-0"[^>]*value="Family &lt;b&gt;"/);
  assert.match(view, /Filter by Labels/);
  assert.match(view, /value="No longer in Home Assistant"/, "a missing one is kept and says so");
  assert.match(view, /<span class="combo-label">Trash<\/span><span class="combo-secondary">calendar\.trash<\/span>/, "its entity ID, never the stored identifier");
  assert.ok(!view.includes("data-show-all"), "everything offered is the Home's: there is no Show all");
  assert.match(view, /data-save-group="0" disabled/);
  // A capability that moved away is kept, can't be edited, and is shown as not used (DL-276).
  const moved = VIEW();
  moved.home.capability_ids = ["sensor.aqi"];
  assert.ok(!render(moved).includes('value="Family'));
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
  // DL-291: web search is offered only for an AI service that has it, and is saved with it.
  assert.match(view, /data-no-web/);
  const web = (on) => VIEW({ ai_source: { chosen: ["p1"], web_search: on, choices: [{ id: "p1", name: "A", available: true, web_search: true }, { id: "p2", name: "B", available: true, web_search: false }] } });
  assert.match(render(web(false)), /id="settings-web-search" data-settings-web aria-describedby="settings-web-search-help">/);
  assert.match(render(web(true)), /data-settings-web aria-describedby="settings-web-search-help" checked>/);
  assert.deepEqual(cardPayload(web(false), DRAFT({ ai_source: { web: true } }), "ai_source"), { changes: { web_search: true } });
  assert.deepEqual(cardPayload(web(false), DRAFT({ ai_source: { source: "p2", web: true } }), "ai_source"), { changes: { ai_source: ["p2"] } });
  const none = DRAFT({ ai_source: { source: "" } });
  assert.deepEqual(cardPayload(VIEW(), none, "ai_source"), { changes: { ai_source: [] } });
  // Who gets what BehavesWell doesn't recognize (BW-REQ-2570): no one until chosen.
  const choices = [{ id: "a1", name: "Dev <Assistant>", available: true, suggested: true }, { id: "a2", name: null, available: false, suggested: false }];
  const asked = render(VIEW({ assist_fallback: { chosen: null, choices } }));
  assert.match(asked, /data-settings-choice="assist"[^>]*><option value="" selected>No one<\/option><option value="a1">Dev &lt;Assistant&gt; \(suggested\)<\/option>/);
  assert.match(asked, /aria-label="Save Assist" disabled>Save/);
  assert.match(render(VIEW({ assist_fallback: { chosen: "a2", choices } })), /value="a2" selected>[^<]*\(unavailable\)/);
  assert.match(render(VIEW({ assist_fallback: { chosen: null, choices: [] } })), /data-assist-none>/);
  const other = { assist_fallback: { chosen: "a2", choices } };
  assert.deepEqual(cardPayload(VIEW(other), DRAFT({ assist: { source: "a1" } }), "assist"), { changes: { assist_fallback: ["a1"] } });
  assert.deepEqual(cardPayload(VIEW(other), DRAFT({ assist: { source: "" } }), "assist"), { changes: { assist_fallback: [] } });
  assert.equal(cardDirty(VIEW(other), DRAFT({ assist: { source: "a2" } }), "assist"), false);
  // Who turns speech into text while voices are compared (DL-293): only with the App.
  assert.ok(!render(VIEW()).includes("settings-speech"));
  const speech = render(VIEW({ speech_to_text: { chosen: null, choices } }));
  assert.match(speech, /data-settings-choice="speech"[^>]*><option value="" selected>Not chosen: voices aren&#39;t compared<\/option><option value="a1">Dev &lt;Assistant&gt; \(suggested\)<\/option>/);
  assert.match(speech, /aria-label="Save voice recognition" disabled>Save/);
  assert.match(render(VIEW({ speech_to_text: { chosen: "a2", choices } })), /value="a2" selected>[^<]*\(unavailable\)/);
  assert.match(render(VIEW({ speech_to_text: { chosen: null, choices: [] } })), /data-speech-none>/);
  assert.deepEqual(cardPayload(VIEW({ speech_to_text: { chosen: null, choices } }), DRAFT({ speech: { source: "a1" } }), "speech"), { changes: { speech_to_text: ["a1"] } });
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
// screen-reader operable, never hover-only) in the card's own order (DL-272): what it is, who provides it, where it belongs, what each
// operation permits and doesn't, and where to change it. It shows
// only what the view already holds and changes nothing.
test("every function has an information popover that explains it and grants nothing", () => {
  // BW-REQ-2351
  const view = VIEW({
    functions: [
      { function: "lighting", category: "devices", applies: { view: true, control: true }, available: true, sources: ["synthetic_lights"], providers: ["Synthetic Lights"], scopes: ["place"], room_vocabulary: true, behaveswell: false, view: ["household"], control: [] },
      { function: "camera", category: "devices", applies: { view: true, control: false }, available: false, sources: ["synthetic_cams"], providers: ["Synthetic Cams"], room_vocabulary: false, behaveswell: false, view: ["household"], control: [] },
      { function: "room_posture", category: "behaveswell", applies: { view: true, control: true }, available: true, sources: ["htbw"], room_vocabulary: false, behaveswell: true, view: [], control: [] },
    ],
  });
  const html = render(view);
  // One per capability, each a <details> named for it.
  assert.equal((html.match(/<details class="function-help"/g) ?? []).length, 3);
  assert.match(html, /<details class="function-help" data-function-help="lighting"><summary class="banner" title="About Lighting"><h4[^>]*>Lighting<\/h4><svg viewBox="0 0 24 24" aria-hidden="true"><path d="[^"]+"\/><\/svg><span class="visually-hidden">About<\/span><\/summary>/);
  const lighting = html.slice(html.indexOf('data-function-help="lighting"'), html.indexOf("</details>", html.indexOf('data-function-help="lighting"')));
  assert.match(lighting, /<dt>What it is<\/dt><dd>Turns lights on and off/);
  // Every setting in the card is explained, where it belongs included (DL-247).
  assert.match(lighting, /<dt>Belongs to<\/dt><dd>Choose where to make this capability available\.<ul>.*Entire Home.*Place.*Person.*<strong>Ignore<\/strong>: The integration is installed in Home Assistant, but you don&#39;t want BehavesWell to use this capability\. Your permissions are kept in case you change your mind\..*Suggested/);
  assert.deepEqual([...lighting.matchAll(/<dt>([^<]+)<\/dt>/g)].map((m) => m[1]), ["What it is", "Provided by", "Belongs to", "Can view", "Can control", "What it doesn&#39;t authorize", "Where to change it"]);
  assert.match(lighting, /<dt>Can view<\/dt><dd>/);
  assert.match(lighting, /<dt>Can control<\/dt><dd>/);
  assert.match(lighting, /<dt>What it doesn&#39;t authorize<\/dt><dd>/);
  assert.match(lighting, /Operational Trust checks every request/);
  assert.match(lighting, /<dt>Provided by<\/dt><dd>Synthetic Lights<\/dd>/, "the integration's own name");
  assert.match(lighting, /<dt>Where to change it<\/dt><dd><ul><li>Places: each Place&#39;s Setup<\/li><\/ul>/, "only where it belongs");
  // Unavailable: said so, with its permissions kept but not in effect.
  const camera = html.slice(html.indexOf('data-function-help="camera"'), html.indexOf("</details>", html.indexOf('data-function-help="camera"')));
  assert.match(camera, /Not available now\. Previously provided by Synthetic Cams\./);
  assert.match(camera, /<dt>Can control<\/dt><dd>Not applicable/);
  // BehavesWell's own: available while a Place uses it, configured in Place Setup.
  const posture = html.slice(html.indexOf('data-function-help="room_posture"'), html.indexOf("</details>", html.indexOf('data-function-help="room_posture"')));
  assert.match(posture, /<dt>Provided by<\/dt><dd>BehavesWell<\/dd>/);
  assert.match(posture, /each Place&#39;s Setup decides whether it uses Room Postures/);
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
  assert.match(view, /data-settings-place="lighting" aria-label="Where Lighting belongs"><option value="" selected>Suggested \(Place\)<\/option><option value="home">Entire Home<\/option><option value="person">Person<\/option><option value="place">Place<\/option><option value="ignore">Ignore<\/option>/);
  assert.match(view, /<option value="">Suggested \(Person, Entire Home\)<\/option><option value="home">Entire Home<\/option><option value="person" selected>/);
  assert.equal((view.match(/data-ignored/g) ?? []).length, 1);
  assert.match(view, /data-ignored><section[^>]*><details class="function-help" data-function-help="camera">/, "an ignored capability still explains itself");
  assert.ok(!view.includes('data-settings-permission="camera"'), "an ignored capability has nothing to set");

  const drafts = DRAFT({ permissions: { lighting: { place: "home" }, calendar: { place: "" }, camera: { place: "ignore" } } });
  assert.deepEqual(cardPayload(data, drafts, "permissions"), { permissions: {}, placements: { lighting: "home", calendar: null }, confirms: {}, learning: {} });
  assert.ok(cardDirty(data, drafts, "permissions"));
  assert.ok(!cardDirty(data, DRAFT({ permissions: { lighting: { place: "" } } }), "permissions"));
});

test("DL-300: learned behavior is a checkbox and a time, only where there is a level to learn (BW-REQ-2615)", () => {
  const fn = (name, extra = {}) => ({ function: name, scopes: ["place"], place: "place", applies: { view: true, control: true }, available: true, view: [], control: [], ...extra });
  const data = VIEW({ functions: [fn("media", { learning: { on: true, minutes: 2 } }), fn("lock")] });
  const html = render(data);
  assert.match(html, /<input type="checkbox" id="settings-learning-media" data-settings-learning="media" aria-label="Learned behavior, Media" checked>/);
  assert.match(html, /data-settings-learning-minutes="media"[^>]*>[^]*?<option value="2" selected>2 minutes<\/option>/);
  assert.equal((html.match(/data-settings-learning="/g) ?? []).length, 1, "not for a lock");
  const draft = (learning) => DRAFT({ permissions: { media: { learning } } });
  // Off hides the time; only a real change is sent, whole.
  assert.ok(!render(data, { draft: draft({ on: false }) }).includes("data-settings-learning-minutes"));
  assert.deepEqual(cardPayload(data, draft({ on: false }), "permissions").learning, { media: { on: false, minutes: 2 } });
  assert.deepEqual(cardPayload(data, draft({ minutes: 5 }), "permissions").learning, { media: { on: true, minutes: 5 } });
  assert.ok(cardDirty(data, draft({ minutes: 5 }), "permissions"));
  assert.ok(!cardDirty(data, draft({ on: true, minutes: 2 }), "permissions"));
  // A stored time the list doesn't offer is still shown.
  const odd = VIEW({ functions: [fn("media", { learning: { on: true, minutes: 7 } })] });
  assert.match(render(odd), /<option value="7" selected>7 minutes<\/option>/);
});

test("BW-REQ-2421: what the Home has set up shows how sure to be who asks", () => {
  const entries = [{ key: "weather|Outside", name: "Outside", capability: "weather", levels: { view: { level: "none", suggested: "moderate" } } }];
  const shown = renderSettings(READY(VIEW()), { isAdmin: true, settings: {}, form: FORM(), trust: { entries } }).value;
  assert.match(shown, /<option value="none" selected>None<\/option>/);
  assert.match(shown, /aria-label="How sure\. To view, Outside"/);
  assert.match(shown, /aria-label="2nd approval in the Home Assistant app\. To view, Outside"/);
});

test("DL-259, DL-272: Confirm who is asking is above the roles for each operation, and only what changed is sent", () => {
  const confirm = { view: { on: true, suggested: true }, control: { on: false, suggested: true } };
  const lock = { function: "lock", category: "devices", applies: { view: true, control: true }, available: true, view: [], control: [], confirm };
  const data = VIEW({ functions: [lock, { function: "temperature", category: "environment", applies: { view: true, control: false }, available: true, view: [], control: [], confirm: {} }] });
  const shown = render(data);
  assert.equal((shown.match(/<input[^>]*data-settings-confirm=/g) ?? []).length, 2, "one for each operation, none where the backend gives none");
  assert.match(shown, /aria-label="Confirm who is asking\. To control, Lock" aria-describedby="settings-confirm-lock-control-note"/);
  assert.match(shown, /class="notice" id="settings-confirm-lock-control-note" data-confirm-note>Suggested: on\./);
  assert.match(shown, /<dt>Confirm who is asking<\/dt>/);
  const card = shown.slice(shown.indexOf('data-function="lock"'));
  assert.ok(card.indexOf("data-settings-confirm") < card.indexOf('data-settings-permission="lock"'), "never one of the roles");
  assert.ok(!shown.includes("Confirm person"));
  const drafts = DRAFT({ permissions: { lock: { confirms: { view: false, control: true } } } });
  assert.deepEqual(cardPayload(data, drafts, "permissions").confirms, { lock: { view: false, control: null } });
  assert.ok(cardDirty(data, drafts, "permissions"));
  assert.ok(!cardDirty(data, DRAFT({ permissions: { lock: { confirms: { view: true, control: false } } } }), "permissions"));
});

test("DL-272: what is new is marked, counted and used nowhere until it is chosen; filters and what is still set up", () => {
  const base = { applies: { view: true, control: true }, available: true, view: ["household"], control: [] };
  const fresh = { function: "lock", scopes: ["place"], place: null, new: true, providers: ["Synthetic Locks"], ...base };
  const functions = [
    fresh,
    { function: "lighting", scopes: ["place"], place: null, new: false, ...base },
    { function: "camera", scopes: ["place"], place: "ignore", new: false, still_set_up_in: [{ kind: "place", name: "Den <b>" }, { kind: "home", name: null }], ...base },
  ];
  const view = render(VIEW({ functions }));
  const states = [...view.matchAll(/data-function="(\w+)" data-state="(\w+)"/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(states, [["camera", "ignored"], ["lighting", "used"], ["lock", "new"]]);
  assert.match(view, /<option value="new" selected>New<\/option><option value="">Suggested \(Place\)<\/option>/);
  assert.equal((view.match(/<option value="new"/g) ?? []).length, 1, "only what is new says New");
  assert.match(view, /data-capabilities-new="1"><p[^>]*>1 new capability to review</);
  assert.match(view, /Provided by Synthetic Locks/);
  assert.match(view, /data-still-set-up>Still set up in Den &lt;b&gt;, Entire Home, not used\./);
  assert.match(view, /aria-pressed="false">New \(1\)<.*In use \(1\)<.*Ignored \(1\)</s);
  const first = render(VIEW({ functions: [fresh] }));
  assert.match(first, />1 capability found<.*Accept all suggestions<.*Review first</s);
  assert.ok(!render(VIEW({ functions: [functions[1]] })).includes("settings-accept"), "nothing to accept");
  const ignored = render(VIEW({ functions }), { filter: "ignored" });
  assert.deepEqual([...ignored.matchAll(/class="settings-capability" data-function="(\w+)"/g)].map((m) => m[1]), ["camera"]);
  assert.match(render(VIEW({ functions: [functions[1]] }), { filter: "new" }), /data-filter-empty/);
  // Suggested is a choice for what is new; New itself is never sent.
  const data = VIEW({ functions });
  assert.deepEqual(cardPayload(data, DRAFT({ permissions: { lock: { place: "" } } }), "permissions").placements, { lock: null });
  assert.ok(!cardDirty(data, DRAFT({ permissions: { lock: { place: "new" } } }), "permissions"));
});

test("DL-276: the capability list folds to one line, opens for what is new, and never hides unsaved work", () => {
  const folded = render(VIEW(), { listOpen: undefined });
  assert.match(folded, /data-action="settings-fold" data-card="permissions" aria-expanded="false" aria-controls="settings-capability-list">Show capabilities<\/button> <span data-capability-count>4 capabilities, 0 new</);
  assert.match(folded, /<div id="settings-capability-list" hidden><\/div>/);
  assert.ok(!folded.includes('class="settings-capability"') && !folded.includes('data-action="settings-save" data-card="permissions"'));
  assert.match(folded, /id="settings-roles-title"/, "the other cards are as they were");
  // Unsaved, refused or just saved: Save, Cancel and what they say stay.
  const draft = DRAFT({ permissions: { lock: { view: ["guest"] } } });
  assert.match(render(VIEW(), { listOpen: false, draft }), /class="button accent" data-action="settings-save" data-card="permissions"/);
  assert.match(render(VIEW(), { listOpen: false, draft, error: { card: "permissions", code: "move_incomplete" } }), /data-settings-error="permissions">Where the capability belongs was saved, but not everything/);
  assert.match(render(VIEW(), { listOpen: false, saved: "permissions" }), /data-settings-saved="permissions"/);
  // Something new opens it; the household can still fold it, and the review stays in view.
  const fresh = VIEW({ functions: [{ ...VIEW().functions[0], new: true, scopes: ["place"], place: null }] });
  const open = render(fresh, { listOpen: undefined });
  assert.match(open, /aria-expanded="true"[^>]*>Hide capabilities<\/button> <span data-capability-count>1 capability, 1 new</);
  assert.match(open, /class="settings-capability"/);
  const closed = render(fresh, { listOpen: false });
  assert.match(closed, /data-capabilities-new="1"/);
  assert.ok(!closed.includes('class="settings-capability"'));
});

test("DL-276: whoever may control may view, whichever box is ticked", () => {
  const view = VIEW();
  assert.deepEqual(withPermission(view, {}, "lock", "control", "guest", true), { view: ["guest"], control: ["guest"] });
  assert.deepEqual(withPermission(view, {}, "lighting", "view", "household", false), { view: ["role~a1"], control: [] });
  assert.deepEqual(withPermission(view, {}, "lighting", "control", "household", false), { view: ["household", "role~a1"], control: [] }, "still seen");
  assert.deepEqual(withPermission(view, {}, "lighting", "view", "guest", true), { view: ["household", "role~a1", "guest"], control: ["household"] });
  assert.deepEqual(withPermission(view, {}, "temperature", "view", "guest", true), { view: ["guest"] }, "nothing to control");
});

test("DL-276: the vocabulary list tells two of one name apart, says whose the rest is, and offers Delete for what isn't used", () => {
  const data = VIEW();
  const option = (id) => ({ ...data.home.capabilities["sensor.aqi"][0], id });
  data.home.capabilities = { ...data.home.capabilities, sensor: [option("s1")], "sensor.text": [option("s2")] };
  data.home.capability_ids = ["sensor.aqi", "sensor", "sensor.text"];
  data.home.capability_names = { "sensor.aqi": "Air quality index", sensor: "Sensor", "sensor.text": "Sensor" };
  data.home.capability_providers = { "sensor.aqi": ["Sky"], sensor: ["Synthetic <A>", "B", "C", "D"], "sensor.text": ["AccuSynthetic"] };
  data.home.capability_places = { calendar: "person" };
  data.home.only_elsewhere = { calendar: ["Alex", "Sam <b>"] };
  const groups = [{ name: "New one", capability: "", targets: [], labels: [] }];
  const shown = render(data, {}, FORM({ groups }));
  assert.match(shown, /<option value="sensor" ?>Sensor \(Synthetic &lt;A&gt;, B and 2 more\)<.*<option value="sensor\.text" ?>Sensor \(AccuSynthetic\)</s);
  assert.match(shown, /<option value="sensor\.aqi" ?>Air quality index</, "only where a name repeats");
  assert.match(shown, /data-only-elsewhere="calendar">Calendar isn&#39;t listed: every source of it is set up for Alex, Sam &lt;b&gt;\. Delete it there to use it for the entire home\./);
  const kept = render(data);
  assert.match(kept, /data-unused-group="0"[^]*?<span>Family &lt;b&gt;<\/span>[^]*?<p>Not used: Calendar now belongs to Person\.<\/p>[^]*?data-action="remove-group" data-group="0"/);
  assert.ok(!kept.includes('id="group-capability-0"'), "not editable");
  data.home.capability_places = { calendar: "ignore" };
  assert.match(render(data), /Not used: Calendar is ignored\./);
  data.home.capability_places = {};
  assert.match(render(data), /Not used: Calendar isn&#39;t available here now\./);
});
