// Core Settings (DL-235, DL-236; Issue #225): the household's roles; function first, the
// roles that may view and control each available function; and the household's Room
// Postures. Each card has its own Save. Pure views and the payload each card's Save sends;
// the backend enforces every rule again (test_household_roles.py, test_room_postures.py).
// Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  addItem,
  cardDirty,
  cardPayload,
  emptySettingsDraft,
  removingNames,
  renderSettings,
  settingsDirty,
} from "../../custom_components/htbw/frontend/settings.js";

const READY = (data) => ({ status: "ready", data, error: null });
const VIEW = (extra = {}) => ({
  available: true,
  permissions_available: true,
  guest_role: "guest",
  caretaker_role: "household",
  roles: [
    { role_id: "household", name: null, seeded: true, people: [{ person_id: "alex", name: "Alex" }] },
    { role_id: "guest", name: null, seeded: true, people: [] },
    { role_id: "role~a1", name: "Nanny", seeded: false, people: [] },
    { role_id: "role~b2", name: "Resident", seeded: false, people: [{ person_id: "sam", name: "Sam" }] },
  ],
  functions: [
    { function: "light", available: true, view: ["household", "role~a1"], control: ["household"] },
    { function: "lock", available: true, view: [], control: [] },
    { function: "camera", available: false, view: ["household"], control: [] },
  ],
  retired: [],
  postures: [
    { posture_id: "awake", name: null, default_name: "Awake", seeded: true, current_in: [] },
    { posture_id: "night", name: null, default_name: "Night", seeded: true, current_in: ["Den"] },
    { posture_id: "disrupted", name: null, default_name: "Disrupted", seeded: true, current_in: [] },
    { posture_id: "posture~n1", name: "Nap", default_name: null, seeded: false, current_in: [] },
  ],
  posture_places: ["Den", "Study"],
  ...extra,
});
const ROLES = (extra = {}) => ({ adds: [], renames: {}, retires: {}, next: 1, ...extra });
const DRAFT = (cards = {}) => ({ ...emptySettingsDraft(), ...cards });
const render = (view, settings = {}) => renderSettings(READY(view), { isAdmin: true, settings }).value;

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
  assert.match(view, /Caretakers are chosen from People with this role · Assigned to Alex/);
  assert.match(view, /data-role="guest">.*Used when the Home hasn&#39;t recognized who&#39;s there · Not assigned to anyone/s);
  // The seeded roles are renamable and never removable; an assigned role can't be removed.
  assert.ok(!view.includes('data-item-id="household"'));
  assert.ok(!view.includes('data-item-id="guest"'));
  assert.match(view, /data-role="role~b2">.*Can&#39;t be removed while it&#39;s assigned/s);
  assert.match(view, /data-action="settings-retire" data-card="roles" data-item-id="role~a1" aria-label="Remove the Nanny role">Remove<\/button>/);
  // Each card has its own Save, inactive while nothing has changed.
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="roles" aria-label="Save roles" disabled>Save/);
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="permissions" aria-label="Save function permissions" disabled>Save/);
  assert.match(view, /class="button outlined" data-action="settings-save" data-card="postures" aria-label="Save Room Postures" disabled>Save/);
});

test("function first: each function lists every role, for viewing and for controlling", () => {
  const view = render(VIEW());
  assert.match(view, /id="settings-functions-title"[^>]*>Function permissions/);
  assert.match(view, /data-function="light" data-available="true"><h4 class="care-heading">Light<\/h4>/);
  assert.match(view, /<legend>Can view<\/legend>/);
  assert.match(view, /<legend>Can control<\/legend>/);
  // Several roles may use one function; the stored choice is shown as it stands.
  assert.match(view, /data-settings-permission="light" data-operation="view" data-role-id="household" checked> Household/);
  assert.match(view, /data-settings-permission="light" data-operation="view" data-role-id="role~a1" checked> Nanny/);
  assert.match(view, /data-settings-permission="light" data-operation="control" data-role-id="role~a1"> Nanny/);
  // A function nobody was chosen for has nothing ticked, the Guest role included.
  assert.ok(!/data-settings-permission="lock"[^>]*checked/.test(view), "a new function permits no role");
  // A function Home Assistant no longer has is kept, said to be not in effect.
  assert.match(view, /data-function="camera" data-available="false"><h4 class="care-heading">Camera<\/h4><p class="subject-meta" data-function-unavailable>Not in Home Assistant now: kept, but not in effect/);
  const none = render(VIEW({ functions: [] }));
  assert.match(none, /data-no-functions>Home Assistant has no functions to set up yet\./);
  const unreadable = render(VIEW({ permissions_available: false }));
  assert.match(unreadable, /data-permissions-unavailable>Function permissions can&#39;t be read right now, so none are in effect\./);
  assert.ok(!unreadable.includes("data-settings-permission"));
});

test("only real changes are sent, each card's on its own: names, removals and permissions", () => {
  const view = VIEW();
  assert.equal(settingsDirty(view, emptySettingsDraft()), false);
  // Typing the shown name again is not a change.
  assert.equal(settingsDirty(view, DRAFT({ roles: ROLES({ renames: { household: " Household " } }) })), false);
  assert.equal(settingsDirty(view, DRAFT({ postures: ROLES({ renames: { awake: "Awake" } }) })), false);
  // Ticking the stored roles again, in another order, is not a change.
  assert.equal(settingsDirty(view, DRAFT({ permissions: { light: { view: ["role~a1", "household"] } } })), false);
  const { key, draft: added } = addItem(ROLES());
  assert.equal(key, "new:1");
  const drafts = DRAFT({
    roles: { ...added, adds: [{ key, name: " Cleaner " }], renames: { household: "Family" }, retires: { "role~a1": true } },
    permissions: { lock: { control: ["household"] }, light: { view: ["household", "role~a1"] } },
    postures: ROLES({ adds: [{ key: "new:1", name: "Away" }], renames: { night: "Sleep" }, retires: { "posture~n1": true } }),
  });
  // Roles: only the role changes, never permissions.
  assert.deepEqual(cardPayload(view, drafts, "roles"), { adds: { "new:1": "Cleaner" }, renames: { household: "Family" }, retires: ["role~a1"] });
  // Permissions: only the saved roles may be named; nothing from the Roles card.
  assert.deepEqual(cardPayload(view, drafts, "permissions"), { permissions: { lock: { control: ["household"] } } });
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
  const fn = render(VIEW({ functions: [{ function: "room_posture", available: true, view: [], control: [] }] }));
  assert.match(fn, /data-function="room_posture" data-available="true"><h4 class="care-heading">Room Posture<\/h4>/);
  assert.ok(!/data-settings-permission="room_posture"[^>]*checked/.test(fn), "nobody is permitted until chosen");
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
