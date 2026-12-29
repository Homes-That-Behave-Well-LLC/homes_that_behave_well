// Security levels (WP-24, CAP-023; DL-248, DL-258): how sensitive each capability is, and each
// service the Home or a Person has set up. One select for both, and one card for the services.
// Pure functions from the backend's view and the unsaved input to escaped markup.
//
// An administrator chooses, enforced by the backend; the Person themselves sees the level.
// Levels apply to voice requests only, so the backend gives none without a voice assistant.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const L = STRINGS.securityLevels;
const OPERATIONS = ["view", "control"];
const LEVELS = ["open", "confirm", "strict"];

// The choice for one operation: unsaved first, "" for what BehavesWell suggests.
export function chosenLevel(held, draft) {
  return draft ?? (held.chosen ? held.level : "");
}

// The unsaved choices that differ from what is saved; null goes back to what is suggested.
export function levelChanges(levels, draft) {
  const changes = {};
  for (const [operation, held] of Object.entries(levels ?? {})) {
    const level = chosenLevel(held, draft?.[operation]);
    if (level !== chosenLevel(held)) {
      changes[operation] = level || null;
    }
  }
  return changes;
}

// The select, and, for a choice less strict than what is suggested, what that means.
// ``marker``: the attributes that say what it is for.
export function levelSelect({ id, held, draft, label, name, marker, disabled }) {
  const chosen = chosenLevel(held, draft);
  const options = LEVELS.map((level) => html`<option value="${level}"${level === chosen ? html` selected` : ""}>${L.levels[level]}</option>`);
  const lower = chosen && LEVELS.indexOf(chosen) < LEVELS.indexOf(held.suggested);
  return html`<div class="field-row"><label for="${id}">${label}</label><select id="${id}" class="care-select" ${marker} aria-label="${name}"${lower ? html` aria-describedby="${id}-lower"` : ""}${disabled ? html` disabled` : ""}><option value=""${chosen ? "" : html` selected`}>${L.suggested(L.levels[held.suggested])}</option>${options}</select></div>${lower ? html`<p class="notice" id="${id}-lower" data-level-lower>${L.lower[chosen]}</p>` : ""}`;
}

export function levelsPayload(entries, draft) {
  const changes = {};
  for (const entry of entries ?? []) {
    const changed = levelChanges(entry.levels, draft?.[entry.name]);
    if (Object.keys(changed).length) {
      changes[entry.name] = changed;
    }
  }
  return changes;
}

export function levelsDirty(entries, draft) {
  return Object.keys(levelsPayload(entries, draft)).length > 0;
}

function levelField(entry, index, operation, draft, { editable, busy }) {
  const held = entry.levels[operation];
  if (!editable) {
    return html`<div class="field-row"><span>${L[operation]}</span><span class="setup-value" data-security-level="${held.level}">${L.levels[held.level]}</span></div>`;
  }
  return levelSelect({
    id: `security-level-${index}-${operation}`,
    held,
    draft: draft?.[entry.name]?.[operation],
    label: L[operation],
    name: L.levelFor(L[operation], entry.name),
    marker: html`data-security-level data-entry-name="${entry.name}" data-operation="${operation}"`,
    disabled: busy,
  });
}

// ``entries``: what is set up, with its levels; null when it can't be read. ``state``: { draft,
// pending, error, saved } for this page.
export function securityLevelsCard(entries, state, { editable }) {
  const title = "security-levels-title";
  if (entries === null) {
    return overviewCard(title, L.title, "", html`<p class="notice" data-security-levels-unavailable>${L.unavailable}</p>`);
  }
  if (!entries || !entries.length) {
    return "";
  }
  const { draft = {}, pending = false, error = null, saved = false } = state ?? {};
  const rows = entries.map(
    (entry, index) =>
      html`<li><h3 class="care-heading">${entry.name}</h3>${OPERATIONS.filter((op) => entry.levels[op]).map((op) => levelField(entry, index, op, draft, { editable, busy: pending }))}</li>`,
  );
  const list = html`<ul class="security-levels" data-security-levels>${rows}</ul><p class="notice">${L.later}</p>`;
  if (!editable) {
    return overviewCard(title, L.title, L.intro, html`${list}<p class="subject-meta">${L.administrators}</p>`);
  }
  const idle = pending || !levelsDirty(entries, draft);
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-security-levels-error>${L.errors[error] ?? L.errors.unknown}</p>`
    : saved
      ? html`<p class="success" role="status" tabindex="-1" data-security-levels-saved>${L.saved}</p>`
      : "";
  return overviewCard(
    title,
    L.title,
    L.intro,
    html`<p class="subject-meta">${L.help}</p>${list}${outcome}${pending ? html`<p role="status" class="subject-meta">${L.working}</p>` : ""}<p class="care-actions"><button type="button" class="${idle ? "button outlined" : "button accent"}" data-action="security-levels-save"${idle ? html` disabled` : ""}>${L.save}</button> <button type="button" class="button outlined" data-action="security-levels-cancel" aria-label="${L.cancelLabel}"${idle ? html` disabled` : ""}>${L.cancel}</button></p>`,
  );
}
