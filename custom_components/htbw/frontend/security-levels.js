// Operational Trust where something is set up (WP-24, CAP-023; DL-248, DL-259, DL-260): how sure to be
// who asks by voice for each device or service the Home, a Room, a Person or Guest has, and
// whether they must also approve on their own phone or tablet. One card for all four.
// Pure functions from the backend's view and the unsaved input to escaped markup.
//
// Only what a capability's Confirm who is asking covers is here, so with none there is no card. An
// administrator chooses, enforced by the backend; the Person themselves sees the level.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const L = STRINGS.securityLevels;
const OPERATIONS = ["view", "control"];
// The Required Identity Bands (DL-39), weakest first.
const SURE = ["none", "low", "moderate", "high", "very_high"];
const APPROVAL = "+approval";

// A level as the backend keeps it, taken apart and put together again.
export function splitLevel(level) {
  const approval = level.endsWith(APPROVAL);
  return { sure: approval ? level.slice(0, -APPROVAL.length) : level, approval };
}

export function joinLevel({ sure, approval }) {
  return approval ? `${sure}${APPROVAL}` : sure;
}

function levelText(level) {
  const { sure, approval } = splitLevel(level);
  return approval ? L.withApproval(L.levels[sure]) : L.levels[sure];
}

export function shownLevel(entry, operation, draft) {
  return draft?.[entry.key]?.[operation] ?? entry.levels[operation].level;
}

// The unsaved input after one control changed: ``part`` is { sure } or { approval }.
export function changedDraft(entries, draft, key, operation, part) {
  const entry = (entries ?? []).find((e) => e.key === key);
  if (!entry?.levels[operation]) {
    return draft ?? {};
  }
  const level = joinLevel({ ...splitLevel(shownLevel(entry, operation, draft)), ...part });
  return { ...draft, [key]: { ...(draft?.[key] ?? {}), [operation]: level } };
}

// Only what differs from what is saved; null where the choice is what BehavesWell suggests.
export function levelsPayload(entries, draft) {
  const changes = {};
  for (const entry of entries ?? []) {
    for (const [operation, held] of Object.entries(entry.levels)) {
      const level = shownLevel(entry, operation, draft);
      if (level !== held.level) {
        changes[entry.key] = { ...(changes[entry.key] ?? {}), [operation]: level === held.suggested ? null : level };
      }
    }
  }
  return changes;
}

export function levelsDirty(entries, draft) {
  return Object.keys(levelsPayload(entries, draft)).length > 0;
}

function entryName(entry) {
  return entry.name || capabilityLabel(entry.capability);
}

function lessStrict(level, suggested) {
  const [now, start] = [splitLevel(level), splitLevel(suggested)];
  return SURE.indexOf(now.sure) < SURE.indexOf(start.sure) || (start.approval && !now.approval);
}

function levelField(entry, index, operation, draft, { editable, busy }) {
  const held = entry.levels[operation];
  const level = shownLevel(entry, operation, draft);
  if (!editable) {
    return html`<div class="settings-operation" data-operation="${operation}"><p class="settings-operation-name banner light">${L[operation]}</p><p><span class="subject-meta">${L.sure}:</span> <span class="setup-value" data-security-level="${level}">${levelText(level)}</span></p></div>`;
  }
  const { sure, approval } = splitLevel(level);
  const id = `security-level-${index}-${operation}`;
  const about = html`data-entry-key="${entry.key}" data-operation="${operation}"${level === held.suggested ? "" : html` aria-describedby="${id}-note"`}${busy ? html` disabled` : ""}`;
  const options = SURE.map((s) => html`<option value="${s}"${s === sure ? html` selected` : ""}>${L.levels[s]}</option>`);
  const note =
    level === held.suggested
      ? ""
      : html`<p class="${lessStrict(level, held.suggested) ? "notice" : "subject-meta"}" id="${id}-note" data-level-note>${lessStrict(level, held.suggested) ? L.lower(levelText(held.suggested)) : L.suggested(levelText(held.suggested))}</p>`;
  return html`<div class="settings-operation" data-operation="${operation}"><p class="settings-operation-name banner light">${L[operation]}</p><div class="field-row"><label for="${id}">${L.sure}</label><select id="${id}" class="care-select" data-security-level aria-label="${L.levelFor(L[operation], entryName(entry))}" ${about}>${options}</select></div><label class="care-permission" for="${id}-approval"><input type="checkbox" id="${id}-approval" data-security-approval aria-label="${L.approvalFor(L[operation], entryName(entry))}" ${about}${approval ? html` checked` : ""}> ${L.approval}</label>${note}</div>`;
}

// ``trust``: { entries } as read for this page, null entries when they can't be read. ``state``:
// { draft, pending, error, saved } for this page.
// ``link`` is Change in Setup, on an Overview, where levels are only shown (DL-273).
export function securityLevelsCard(trust, state, { editable, link = "" }) {
  const title = "security-levels-title";
  const entries = trust ? trust.entries : [];
  if (entries === null) {
    return overviewCard(title, L.title, "", html`<p class="notice" data-security-levels-unavailable>${L.unavailable}</p>`, link);
  }
  if (!entries.length) {
    return "";
  }
  const { draft = {}, pending = false, error = null, saved = false } = state ?? {};
  const rows = entries.map(
    (entry, index) =>
      html`<li class="settings-capability"><h4 class="care-heading banner"><span>${entryName(entry)}</span>${entry.name ? html`<span class="banner-meta">${capabilityLabel(entry.capability, trust)}</span>` : ""}</h4><div class="settings-operations">${OPERATIONS.filter((op) => entry.levels[op]).map((op) => levelField(entry, index, op, draft, { editable, busy: pending }))}</div></li>`,
  );
  const list = html`<ul class="security-levels" data-security-levels>${rows}</ul><p class="notice">${L.later}</p>`;
  if (!editable) {
    return overviewCard(title, L.title, L.intro, html`${list}${link ? "" : html`<p class="subject-meta">${L.administrators}</p>`}`, link);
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
    html`<p class="subject-meta">${L.help}</p><p class="subject-meta">${L.levelsHelp}</p>${list}${outcome}${pending ? html`<p role="status" class="subject-meta">${L.working}</p>` : ""}<p class="care-actions"><button type="button" class="${idle ? "button outlined" : "button accent"}" data-action="security-levels-save"${idle ? html` disabled` : ""}>${L.save}</button> <button type="button" class="button outlined" data-action="security-levels-cancel" aria-label="${L.cancelLabel}"${idle ? html` disabled` : ""}>${L.cancel}</button></p>`,
  );
}
