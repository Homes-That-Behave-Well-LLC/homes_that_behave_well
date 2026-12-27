// Core Settings (DL-235; Issue #225): the household's roles, and function first, the roles
// that may view and control each function Home Assistant has. Pure views and the payload a
// Save sends; the backend enforces every rule again (test_household_roles.py). Synthetic
// data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  addRole,
  emptySettingsDraft,
  renderSettings,
  retiringNames,
  settingsDirty,
  settingsPayload,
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
  ...extra,
});
const DRAFT = (extra = {}) => ({ ...emptySettingsDraft(), ...extra });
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
  assert.match(view, /data-role="household">.*value="Household" data-settings-rename="household">/s);
  assert.match(view, /Caretakers are chosen from People with this role · Assigned to Alex/);
  assert.match(view, /data-role="guest">.*Used when the Home hasn&#39;t recognized who&#39;s there · Not assigned to anyone/s);
  // The seeded roles are renamable and never removable; an assigned role can't be removed.
  assert.ok(!view.includes('data-action="settings-retire" data-role-id="household"'));
  assert.ok(!view.includes('data-action="settings-retire" data-role-id="guest"'));
  assert.match(view, /data-role="role~b2">.*Can&#39;t be removed while it&#39;s assigned/s);
  assert.match(view, /data-action="settings-retire" data-role-id="role~a1" aria-label="Remove the Nanny role">Remove<\/button>/);
  // One Save, inactive while nothing has changed.
  assert.match(view, /class="button outlined" data-action="settings-save" aria-label="Save roles and function permissions" disabled>Save/);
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

test("only real changes are sent: names, removals and the roles chosen for a function", () => {
  const view = VIEW();
  assert.equal(settingsDirty(view, emptySettingsDraft()), false);
  // Typing the shown name again is not a change.
  assert.equal(settingsDirty(view, DRAFT({ renames: { household: " Household " } })), false);
  // Ticking the stored roles again, in another order, is not a change.
  assert.equal(settingsDirty(view, DRAFT({ permissions: { light: { view: ["role~a1", "household"] } } })), false);
  const { key, draft: added } = addRole(emptySettingsDraft());
  assert.equal(key, "new:1");
  const draft = {
    ...added,
    adds: [{ key, name: " Cleaner " }],
    renames: { household: "Family" },
    retires: { "role~a1": true },
    permissions: { lock: { control: ["household", key] }, light: { view: ["household", "role~a1"] } },
  };
  assert.deepEqual(settingsPayload(view, draft), {
    adds: { "new:1": "Cleaner" },
    renames: { household: "Family" },
    retires: ["role~a1"],
    // A role being removed is left out of every function it was chosen for.
    permissions: { lock: { control: ["household", "new:1"] }, light: { view: ["household"] } },
  });
  assert.deepEqual(retiringNames(view, draft), ["Nanny"]);
  const shown = render(view, { draft });
  assert.match(shown, /data-role-new="new:1">.*value=" Cleaner " data-settings-new="new:1">/s);
  assert.match(shown, /data-settings-permission="lock" data-operation="control" data-role-id="new:1" checked> Cleaner<\/label>/);
  assert.match(shown, /data-role="role~a1">.*data-role-removing>Will be removed when saved<\/span> <button type="button" class="button outlined" data-action="settings-keep" data-role-id="role~a1"/s);
  assert.ok(!/data-role-id="role~a1"[^>]*> Nanny/.test(shown.split("settings-functions")[1] ?? ""), "a role being removed is not offered");
  assert.match(shown, /class="button accent" data-action="settings-save"/);
});

test("a refused or partly done save says so, and controls wait while saving", () => {
  const refused = render(VIEW(), { draft: DRAFT({ renames: { guest: "Visitor" } }), error: "roles_not_saved" });
  assert.match(refused, /role="alert" data-settings-error>/);
  const busy = render(VIEW(), { draft: DRAFT({ renames: { guest: "Visitor" } }), pending: true });
  assert.match(busy, /role="status" class="subject-meta">Saving…/);
  assert.match(busy, /data-action="settings-save"[^>]*disabled>/);
  assert.match(busy, /data-settings-rename="household" disabled>/);
});
