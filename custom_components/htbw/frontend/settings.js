// Core Settings (DL-235, DL-236): the household's roles; function by function, the roles
// that may view and control each available function; and the household's Room Postures.
// Pure functions from state to escaped markup, so they are testable without a browser. Only
// an administrator changes these, and the backend enforces that and every rule again.
//
// Each card saves on its own (DL-236 clause 15): Roles, Function permissions and Room
// Postures each hold their own unsaved input, have their own Save, and a save clears only
// its own card. Under the Core-wide Unsaved Changes Protection (DL-223) each card is its own
// source, so leaving with several cards changed saves (or discards) each of them. Removing a
// role or a posture asks first, whether Save is pressed on the card or chosen when leaving.

import { html } from "./html.js";
import { loading, overviewCard, retryBlock } from "./places.js";
import { STRINGS } from "./strings.js";

const S = STRINGS.settings;
const OPERATIONS = Object.freeze(["view", "control"]);
const NEW_KEY = "new:";
export const SETTINGS_CARDS = Object.freeze(["roles", "permissions", "postures"]);

function emptyVocabularyDraft() {
  return { adds: [], renames: {}, retires: {}, next: 1 };
}

export function emptyCardDraft(card) {
  return card === "permissions" ? {} : emptyVocabularyDraft();
}

export function emptySettingsDraft() {
  return { roles: emptyCardDraft("roles"), permissions: emptyCardDraft("permissions"), postures: emptyCardDraft("postures") };
}

function trimmed(value) {
  return typeof value === "string" ? value.trim() : "";
}

// A role's shown name: the household's own, else a seeded role's default name.
export function settingsRoleName(role) {
  return (role && trimmed(role.name)) || STRINGS.people.care.roles[role.role_id] || S.unnamed;
}

// A posture's shown name: the household's own, else a seeded posture's default name.
export function postureName(posture) {
  return (posture && trimmed(posture.name)) || S.postureNames[posture.posture_id] || trimmed(posture.default_name) || S.unnamedPosture;
}

export function functionName(fn) {
  return S.functions[fn] ?? fn;
}

function sameSet(a, b) {
  return a.length === b.length && a.every((x) => b.includes(x));
}

// --- Vocabulary cards (Roles, Room Postures): add, rename and remove by stable identifier ---

const VOCABULARIES = Object.freeze({
  roles: { list: (view) => view.roles ?? [], id: (r) => r.role_id, name: settingsRoleName },
  postures: { list: (view) => view.postures ?? [], id: (p) => p.posture_id, name: postureName },
});

// What a card's Save would send: only real changes. A new item keeps its panel key, which
// the backend turns into a stable identifier.
export function vocabularyPayload(view, draft, card) {
  const payload = { adds: {}, renames: {}, retires: [] };
  if (!view || !view.available || !draft) {
    return payload;
  }
  const kind = VOCABULARIES[card];
  for (const add of draft.adds) {
    payload.adds[add.key] = trimmed(add.name);
  }
  for (const item of kind.list(view)) {
    const id = kind.id(item);
    if (draft.retires[id]) {
      payload.retires.push(id);
    } else if (id in draft.renames) {
      const name = trimmed(draft.renames[id]);
      if (name !== kind.name(item)) {
        payload.renames[id] = name;
      }
    }
  }
  return payload;
}

// The names of the items a card's Save would remove, for the confirmation.
export function removingNames(view, draft, card) {
  const kind = VOCABULARIES[card];
  return kind.list(view).filter((item) => draft && draft.retires[kind.id(item)]).map(kind.name);
}

export function addItem(draft) {
  const key = `${NEW_KEY}${draft.next}`;
  return { key, draft: { ...draft, adds: [...draft.adds, { key, name: "" }], next: draft.next + 1 } };
}

// --- Function permissions ------------------------------------------------------------------

// The roles a function may name: the saved roles. A role added or removed in the Roles card
// appears here once that card is saved, so one card's Save never depends on another's.
export function permissionRoles(view) {
  return view.roles ?? [];
}

// The roles shown as permitted for one operation of one function.
export function shownPermission(view, draft, fn, op) {
  const chosen = draft && draft[fn] ? draft[fn][op] : undefined;
  if (chosen) {
    return chosen;
  }
  const stored = (view.functions ?? []).find((f) => f.function === fn);
  return stored ? stored[op] ?? [] : [];
}

export function permissionsPayload(view, draft) {
  const payload = { permissions: {} };
  if (!view || !view.available || !draft) {
    return payload;
  }
  const allowed = new Set(permissionRoles(view).map((r) => r.role_id));
  for (const [fn, ops] of Object.entries(draft)) {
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

// --- One card's state -----------------------------------------------------------------------

export function cardPayload(view, drafts, card) {
  const draft = drafts ? drafts[card] : undefined;
  return card === "permissions" ? permissionsPayload(view, draft) : vocabularyPayload(view, draft, card);
}

export function cardDirty(view, drafts, card) {
  const p = cardPayload(view, drafts, card);
  if (card === "permissions") {
    return Object.keys(p.permissions).length > 0;
  }
  return Object.keys(p.adds).length > 0 || Object.keys(p.renames).length > 0 || p.retires.length > 0;
}

export function settingsDirty(view, drafts) {
  return SETTINGS_CARDS.some((card) => cardDirty(view, drafts, card));
}

// The card's own Save, its error and its saved confirmation.
function cardFooter(view, drafts, card, settings, label) {
  const dirty = cardDirty(view, drafts, card);
  const pending = settings && settings.pending === card;
  const busy = Boolean(settings && settings.pending);
  const error =
    settings && settings.error && settings.error.card === card
      ? html`<p class="notice warning-box" role="alert" id="settings-${card}-error" data-settings-error="${card}">${S.errors[settings.error.code] ?? S.errors.unknown}</p>`
      : "";
  const saved = !dirty && settings && settings.saved === card ? html`<p class="success" role="status" data-settings-saved="${card}">${S.saved}</p>` : "";
  return html`${error}${pending ? html`<p role="status" class="subject-meta">${S.working}</p>` : ""}${saved}<p class="care-actions"><button type="button" class="${dirty ? "button accent" : "button outlined"}" data-action="settings-save" data-card="${card}" aria-label="${label}"${busy || !dirty ? html` disabled` : ""}>${S.save}</button></p>`;
}

// --- Roles ----------------------------------------------------------------------------------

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
    action = html`<span class="subject-meta" data-role-removing>${S.removing}</span> <button type="button" class="button outlined" data-action="settings-keep" data-card="roles" data-item-id="${role.role_id}" aria-label="${S.keepRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.keepRole}</button>`;
  } else if (!role.seeded && people.length) {
    action = html`<span class="subject-meta">${S.cantRemoveAssigned}</span>`;
  } else if (!role.seeded) {
    action = html`<button type="button" class="button outlined" data-action="settings-retire" data-card="roles" data-item-id="${role.role_id}" aria-label="${S.removeRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.removeRole}</button>`;
  }
  return html`<li class="settings-role" data-role="${role.role_id}"><label class="visually-hidden" for="${id}">${S.roleNameFor(shown)}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${name}" data-settings-rename="${role.role_id}" data-card="roles"${busy || removing ? html` disabled` : ""}> ${action}<p class="subject-meta">${notes.join(" · ")}</p></li>`;
}

function newRow(add, card, busy) {
  const id = `settings-${card}-new-${add.key.slice(NEW_KEY.length)}`;
  const roles = card === "roles";
  const shown = trimmed(add.name) || (roles ? S.unnamed : S.unnamedPosture);
  const marker = roles ? html`data-role-new="${add.key}"` : html`data-posture-new="${add.key}"`;
  return html`<li class="settings-role" ${marker}><label class="visually-hidden" for="${id}">${roles ? S.newRoleName : S.newPostureName}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${add.name}" data-settings-new="${add.key}" data-card="${card}"${busy ? html` disabled` : ""}> <span class="subject-meta">${roles ? S.newRole : S.newPosture}</span> <button type="button" class="button outlined" data-action="settings-discard-new" data-card="${card}" data-item-key="${add.key}" aria-label="${roles ? S.discardNewLabel(shown) : S.discardNewPostureLabel(shown)}"${busy ? html` disabled` : ""}>${S.discardNew}</button></li>`;
}

function rolesCard(view, drafts, settings) {
  const draft = drafts.roles;
  const busy = Boolean(settings && settings.pending);
  const rows = [...(view.roles ?? []).map((r) => roleRow(r, view, draft, busy)), ...draft.adds.map((a) => newRow(a, "roles", busy))];
  return overviewCard(
    "settings-roles-title",
    S.rolesTitle,
    S.rolesIntro,
    html`<ul class="care-list settings-roles">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add" data-card="roles"${busy ? html` disabled` : ""}>${S.addRole}</button></p>${cardFooter(view, drafts, "roles", settings, S.saveRolesLabel)}`,
  );
}

// --- Function permissions ------------------------------------------------------------------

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

function functionsCard(view, drafts, settings) {
  const functions = view.functions ?? [];
  const editable = view.permissions_available !== false;
  const busy = Boolean(settings && settings.pending);
  const roles = permissionRoles(view);
  const body = !editable
    ? html`<p class="notice warning-box" data-permissions-unavailable>${S.permissionsUnavailable}</p>`
    : functions.length
      ? html`<ul class="care-list settings-functions">${functions.map((fn) => functionGroup(fn, view, drafts.permissions, roles, busy, editable))}</ul><p class="subject-meta">${S.permissionsRolesNote}</p>${cardFooter(view, drafts, "permissions", settings, S.savePermissionsLabel)}`
      : html`<p class="subject-meta" data-no-functions>${S.noFunctions}</p>`;
  return overviewCard("settings-functions-title", S.functionsTitle, S.functionsIntro, body);
}

// --- Room Postures --------------------------------------------------------------------------

function postureRow(posture, draft, busy) {
  const shown = postureName(posture);
  const name = posture.posture_id in draft.renames ? draft.renames[posture.posture_id] : shown;
  const id = `settings-posture-${posture.posture_id.replace(/[^A-Za-z0-9_-]/g, "_")}`;
  const removing = Boolean(draft.retires[posture.posture_id]);
  const current = posture.current_in ?? [];
  let action;
  if (removing) {
    action = html`<span class="subject-meta" data-posture-removing>${S.removing}</span> <button type="button" class="button outlined" data-action="settings-keep" data-card="postures" data-item-id="${posture.posture_id}" aria-label="${S.keepPostureLabel(shown)}"${busy ? html` disabled` : ""}>${S.keepRole}</button>`;
  } else if (current.length) {
    action = html`<span class="subject-meta">${S.cantRemoveCurrent}</span>`;
  } else {
    action = html`<button type="button" class="button outlined" data-action="settings-retire" data-card="postures" data-item-id="${posture.posture_id}" aria-label="${S.removePostureLabel(shown)}"${busy ? html` disabled` : ""}>${S.removeRole}</button>`;
  }
  const note = current.length ? S.currentIn(current) : S.notCurrent;
  return html`<li class="settings-role" data-posture="${posture.posture_id}"><label class="visually-hidden" for="${id}">${S.postureNameFor(shown)}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${name}" data-settings-rename="${posture.posture_id}" data-card="postures"${busy || removing ? html` disabled` : ""}> ${action}<p class="subject-meta">${note}</p></li>`;
}

function posturesCard(view, drafts, settings) {
  const draft = drafts.postures;
  const busy = Boolean(settings && settings.pending);
  const places = view.posture_places ?? [];
  const rows = [...(view.postures ?? []).map((p) => postureRow(p, draft, busy)), ...draft.adds.map((a) => newRow(a, "postures", busy))];
  return overviewCard(
    "settings-postures-title",
    S.posturesTitle,
    S.posturesIntro,
    html`<p class="subject-meta" data-posture-places>${places.length ? S.posturePlaces(places) : S.noPosturePlaces}</p><ul class="care-list settings-postures">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add" data-card="postures"${busy ? html` disabled` : ""}>${S.addPosture}</button></p>${cardFooter(view, drafts, "postures", settings, S.savePosturesLabel)}`,
  );
}

// The Settings page. `state` is the page's data state; `settings` the drafts and save state:
// { draft: { roles, permissions, postures }, pending: card | null, error: { card, code } | null,
//   saved: card | null }.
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
  const drafts = settings && settings.draft ? settings.draft : emptySettingsDraft();
  return html`<section class="room setup settings" aria-label="${S.title}"><p class="subject-meta">${S.intro}</p>${rolesCard(view, drafts, settings)}${functionsCard(view, drafts, settings)}${posturesCard(view, drafts, settings)}</section>`;
}
