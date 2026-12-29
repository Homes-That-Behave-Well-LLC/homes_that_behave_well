// The identity level card (WP-24, CAP-023; DL-39, DL-76, DL-248): how sure BehavesWell must be
// of who is asking before it uses each service the Home or a Person has set up. One card for
// both. Pure functions from the backend's view and the unsaved input to escaped markup.
//
// An administrator chooses, enforced by the backend; the Person themselves sees the level.
// The card is absent while nothing is set up, and says that voice doesn't use it yet.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const L = STRINGS.identityLevels;
const OPERATIONS = ["view", "control"];
const BANDS = ["none", "low", "moderate", "high", "very_high"];

export function levelShown(entry, operation, draft) {
  return draft?.[entry.name]?.[operation] ?? entry.levels[operation].level;
}

// Only what differs from what is saved, for entries that are still set up.
export function levelsPayload(entries, draft) {
  const changes = {};
  for (const entry of entries ?? []) {
    for (const operation of Object.keys(entry.levels)) {
      const level = levelShown(entry, operation, draft);
      if (level !== entry.levels[operation].level) {
        changes[entry.name] = { ...(changes[entry.name] ?? {}), [operation]: level };
      }
    }
  }
  return changes;
}

export function levelsDirty(entries, draft) {
  return Object.keys(levelsPayload(entries, draft)).length > 0;
}

function levelField(entry, index, operation, draft, { personal, editable, busy }) {
  const id = `identity-level-${index}-${operation}`;
  const { suggested } = entry.levels[operation];
  const shown = levelShown(entry, operation, draft);
  const name = (band) => (band === suggested ? L.suggested(L.bands[band]) : L.bands[band]);
  if (!editable) {
    return html`<div class="field-row"><span>${L[operation]}</span><span class="setup-value" data-identity-level="${shown}">${L.bands[shown]}</span></div>`;
  }
  // A Person's own service always needs somebody known: the backend refuses anything else.
  const options = BANDS.filter((band) => !(personal && band === "none")).map((band) => html`<option value="${band}"${band === shown ? html` selected` : ""}>${name(band)}</option>`);
  return html`<div class="field-row"><label for="${id}">${L[operation]}</label><select id="${id}" class="care-select" data-identity-level data-entry-name="${entry.name}" data-operation="${operation}" aria-label="${L.levelFor(L[operation], entry.name)}"${busy ? html` disabled` : ""}>${options}</select></div>`;
}

// ``entries``: what is set up, with its levels; null when it can't be read. ``state``: { draft,
// pending, error, saved } for this page.
export function identityLevelsCard(entries, state, { personal, editable }) {
  const title = "identity-levels-title";
  if (entries === null) {
    return overviewCard(title, L.title, "", html`<p class="notice" data-identity-levels-unavailable>${L.unavailable}</p>`);
  }
  if (!entries || !entries.length) {
    return "";
  }
  const { draft = {}, pending = false, error = null, saved = false } = state ?? {};
  const rows = entries.map(
    (entry, index) =>
      html`<li><h3 class="care-heading">${entry.name}</h3>${OPERATIONS.filter((op) => entry.levels[op]).map((op) => levelField(entry, index, op, draft, { personal, editable, busy: pending }))}</li>`,
  );
  const list = html`<ul class="identity-levels" data-identity-levels>${rows}</ul><p class="notice">${L.later}</p>`;
  if (!editable) {
    return overviewCard(title, L.title, L.intro, html`${list}<p class="subject-meta">${L.administrators}</p>`);
  }
  const idle = pending || !levelsDirty(entries, draft);
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-identity-levels-error>${L.errors[error] ?? L.errors.unknown}</p>`
    : saved
      ? html`<p class="success" role="status" tabindex="-1" data-identity-levels-saved>${L.saved}</p>`
      : "";
  return overviewCard(
    title,
    L.title,
    L.intro,
    html`<p class="subject-meta">${L.bandsHelp}</p>${list}${outcome}${pending ? html`<p role="status" class="subject-meta">${L.working}</p>` : ""}<p class="care-actions"><button type="button" class="${idle ? "button outlined" : "button accent"}" data-action="identity-levels-save"${idle ? html` disabled` : ""}>${L.save}</button> <button type="button" class="button outlined" data-action="identity-levels-cancel" aria-label="${L.cancelLabel}"${idle ? html` disabled` : ""}>${L.cancel}</button></p>`,
  );
}
