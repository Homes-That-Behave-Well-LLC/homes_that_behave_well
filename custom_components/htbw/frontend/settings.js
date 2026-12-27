// Core Settings (DL-235): the household's roles, and function by function, the roles that
// may view and control each function Home Assistant has. Pure functions from state to
// escaped markup, so they are testable without a browser. Only an administrator changes
// these, and the backend enforces that and every rule again.
//
// One Save, under the Core-wide Unsaved Changes Protection (DL-223): every name, removal and
// permission is unsaved input until then. Removing a role asks first, whether Save is
// pressed here or chosen when leaving the page.

import { html } from "./html.js";
import { loading, overviewCard, retryBlock } from "./places.js";
import { STRINGS } from "./strings.js";

const S = STRINGS.settings;
const OPERATIONS = Object.freeze(["view", "control"]);
const NEW_KEY = "new:";

export function emptySettingsDraft() {
  return { adds: [], renames: {}, retires: {}, permissions: {}, next: 1 };
}

// A role's shown name: the household's own, else a seeded role's default name.
export function settingsRoleName(role) {
  return (role && trimmed(role.name)) || STRINGS.people.care.roles[role.role_id] || S.unnamed;
}

export function functionName(fn) {
  return S.functions[fn] ?? fn;
}

function trimmed(value) {
  return typeof value === "string" ? value.trim() : "";
}

// The roles a function may name now: every saved role not being removed, then new ones.
export function shownRoles(view, draft) {
  const saved = (view.roles ?? [])
    .filter((r) => !(draft && draft.retires[r.role_id]))
    .map((r) => ({ role_id: r.role_id, name: draft && r.role_id in draft.renames ? draft.renames[r.role_id] : r.name }));
  const added = (draft ? draft.adds : []).map((a) => ({ role_id: a.key, name: a.name, added: true }));
  return [...saved, ...added];
}

// The roles shown as permitted for one operation of one function.
export function shownPermission(view, draft, fn, op) {
  const chosen = draft && draft.permissions[fn] ? draft.permissions[fn][op] : undefined;
  if (chosen) {
    return chosen;
  }
  const stored = (view.functions ?? []).find((f) => f.function === fn);
  return stored ? stored[op] ?? [] : [];
}

function sameSet(a, b) {
  return a.length === b.length && a.every((x) => b.includes(x));
}

// What a Save would send: only real changes. A new role keeps its panel key, which the
// backend turns into a stable identifier; a removed role is left out of every function.
export function settingsPayload(view, draft) {
  const payload = { adds: {}, renames: {}, retires: [], permissions: {} };
  if (!view || !view.available || !draft) {
    return payload;
  }
  for (const add of draft.adds) {
    payload.adds[add.key] = trimmed(add.name);
  }
  for (const role of view.roles ?? []) {
    if (draft.retires[role.role_id]) {
      payload.retires.push(role.role_id);
      continue;
    }
    if (role.role_id in draft.renames) {
      const name = trimmed(draft.renames[role.role_id]);
      if (name !== settingsRoleName(role)) {
        payload.renames[role.role_id] = name;
      }
    }
  }
  const allowed = new Set(shownRoles(view, draft).map((r) => r.role_id));
  for (const [fn, ops] of Object.entries(draft.permissions)) {
    const stored = (view.functions ?? []).find((f) => f.function === fn) ?? { view: [], control: [] };
    for (const op of OPERATIONS) {
      if (!ops[op]) {
        continue;
      }
      const chosen = ops[op].filter((r) => allowed.has(r));
      if (!sameSet(chosen, stored[op] ?? [])) {
        payload.permissions[fn] = { ...(payload.permissions[fn] ?? {}), [op]: chosen };
      }
    }
  }
  return payload;
}

export function settingsDirty(view, draft) {
  const p = settingsPayload(view, draft);
  return (
    Object.keys(p.adds).length > 0 ||
    Object.keys(p.renames).length > 0 ||
    p.retires.length > 0 ||
    Object.keys(p.permissions).length > 0
  );
}

// The names of the roles a Save would remove, for the confirmation.
export function retiringNames(view, draft) {
  return (view.roles ?? []).filter((r) => draft && draft.retires[r.role_id]).map(settingsRoleName);
}

export function addRole(draft) {
  const key = `${NEW_KEY}${draft.next}`;
  return { key, draft: { ...draft, adds: [...draft.adds, { key, name: "" }], next: draft.next + 1 } };
}

function roleRow(role, view, draft, busy) {
  const name = role.role_id in draft.renames ? draft.renames[role.role_id] : settingsRoleName(role);
  const shown = settingsRoleName(role);
  const id = `settings-role-${role.role_id}`;
  const removing = Boolean(draft.retires[role.role_id]);
  const notes = [];
  if (role.role_id === view.guest_role) {
    notes.push(S.guestRole);
  }
  if (role.role_id === view.caretaker_role) {
    notes.push(S.caretakerRole);
  }
  const people = role.people ?? [];
  notes.push(people.length ? S.usedBy(people.map((p) => p.name ?? p.person_id)) : S.notAssigned);
  let action = "";
  if (removing) {
    action = html`<span class="subject-meta" data-role-removing>${S.removing}</span> <button type="button" class="button outlined" data-action="settings-keep" data-role-id="${role.role_id}" aria-label="${S.keepRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.keepRole}</button>`;
  } else if (!role.seeded && people.length) {
    action = html`<span class="subject-meta">${S.cantRemoveAssigned}</span>`;
  } else if (!role.seeded) {
    action = html`<button type="button" class="button outlined" data-action="settings-retire" data-role-id="${role.role_id}" aria-label="${S.removeRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.removeRole}</button>`;
  }
  return html`<li class="settings-role" data-role="${role.role_id}"><label class="visually-hidden" for="${id}">${S.roleNameFor(shown)}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${name}" data-settings-rename="${role.role_id}"${busy || removing ? html` disabled` : ""}> ${action}<p class="subject-meta">${notes.join(" · ")}</p></li>`;
}

function newRoleRow(add, busy) {
  const id = `settings-new-${add.key.slice(NEW_KEY.length)}`;
  const shown = trimmed(add.name) || S.unnamed;
  return html`<li class="settings-role" data-role-new="${add.key}"><label class="visually-hidden" for="${id}">${S.newRoleName}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${add.name}" data-settings-new="${add.key}"${busy ? html` disabled` : ""}> <span class="subject-meta">${S.newRole}</span> <button type="button" class="button outlined" data-action="settings-discard-new" data-role-key="${add.key}" aria-label="${S.discardNewLabel(shown)}"${busy ? html` disabled` : ""}>${S.discardNew}</button></li>`;
}

function rolesCard(view, draft, busy) {
  const rows = [...(view.roles ?? []).map((r) => roleRow(r, view, draft, busy)), ...draft.adds.map((a) => newRoleRow(a, busy))];
  return overviewCard(
    "settings-roles-title",
    S.rolesTitle,
    S.rolesIntro,
    html`<ul class="care-list settings-roles">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add-role"${busy ? html` disabled` : ""}>${S.addRole}</button></p>`,
  );
}

// One function: its name, then the roles that may view it and those that may control it.
function functionGroup(fn, view, draft, roles, busy, editable) {
  const name = functionName(fn.function);
  const groups = OPERATIONS.map((op) => {
    const chosen = shownPermission(view, draft, fn.function, op);
    const boxes = roles.map((role) => {
      const id = `settings-${fn.function}-${op}-${role.role_id.replace(/[^A-Za-z0-9_-]/g, "_")}`;
      return html`<label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-settings-permission="${fn.function}" data-operation="${op}" data-role-id="${role.role_id}"${chosen.includes(role.role_id) ? html` checked` : ""}${busy || !editable ? html` disabled` : ""}> ${settingsRoleName(role)}</label>`;
    });
    return html`<fieldset class="care-choices settings-operation"><legend>${S[op]}</legend>${boxes}</fieldset>`;
  });
  const unavailable = fn.available ? "" : html`<p class="subject-meta" data-function-unavailable>${S.unavailableFunction}</p>`;
  return html`<li class="settings-function" data-function="${fn.function}" data-available="${String(Boolean(fn.available))}"><h4 class="care-heading">${name}</h4>${unavailable}${groups}</li>`;
}

function functionsCard(view, draft, busy) {
  const functions = view.functions ?? [];
  const editable = view.permissions_available !== false;
  const roles = shownRoles(view, draft);
  const body = !editable
    ? html`<p class="notice warning-box" data-permissions-unavailable>${S.permissionsUnavailable}</p>`
    : functions.length
      ? html`<ul class="care-list settings-functions">${functions.map((fn) => functionGroup(fn, view, draft, roles, busy, editable))}</ul>`
      : html`<p class="subject-meta" data-no-functions>${S.noFunctions}</p>`;
  return overviewCard("settings-functions-title", S.functionsTitle, S.functionsIntro, body);
}

// The Settings page. `state` is the page's data state; `settings` the draft and save state.
export function renderSettings(state, { isAdmin, settings }) {
  if (!isAdmin) {
    return html`<p class="notice" data-settings-admin-only>${S.adminOnly}</p>`;
  }
  if (!state || state.status === "loading" || state.status === "idle") {
    return loading();
  }
  if (state.status === "error") {
    return retryBlock(state);
  }
  const view = state.data;
  if (!view || !view.available) {
    return html`<p class="notice" data-settings-unavailable>${S.unavailable}</p>`;
  }
  const draft = settings && settings.draft ? settings.draft : emptySettingsDraft();
  const busy = Boolean(settings && settings.pending);
  const dirty = settingsDirty(view, draft);
  const error = settings && settings.error
    ? html`<p class="notice warning-box" role="alert" data-settings-error>${S.errors[settings.error] ?? S.errors.unknown}</p>`
    : "";
  const save = html`<p class="care-actions"><button type="button" class="${dirty ? "button accent" : "button outlined"}" data-action="settings-save" aria-label="${S.saveLabel}"${busy || !dirty ? html` disabled` : ""}>${S.save}</button></p>`;
  return html`<section class="room setup settings" aria-label="${S.title}"><p class="subject-meta">${S.intro}</p>${rolesCard(view, draft, busy)}${functionsCard(view, draft, busy)}${error}${busy ? html`<p role="status" class="subject-meta">${S.working}</p>` : ""}${save}</section>`;
}
