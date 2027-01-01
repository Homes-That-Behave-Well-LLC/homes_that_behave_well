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

// The most a voice request can reach for the Person of this page (DL-295): said once, and beside
// each level above it. ``reach`` is absent where it isn't a Person's or isn't this user's to know.
const reachIndex = (reach) => (reach.level ? SURE.indexOf(reach.level) : 0);

export function outOfReach(level, reach) {
  return Boolean(reach) && SURE.indexOf(splitLevel(level).sure) > reachIndex(reach);
}

function reachWhy({ enrolled, compared, devices }) {
  if (enrolled && compared) {
    return devices ? "both" : "voice";
  }
  if (enrolled) {
    return devices ? "off" : "voiceOff";
  }
  return devices ? "devices" : "nothing";
}

function reachNote(reach) {
  if (!reach) {
    return "";
  }
  const why = reachWhy(reach);
  return html`${whereTable(reach)}<p class="notice" data-voice-reach="${reach.level ?? ""}" data-voice-reach-why="${why}">${L.reach.title(reach.level ? L.levels[reach.level] : null)} ${L.reach.why[why]}</p>${waysTable(reach)}`;
}

// Every way of asking, so that it is plain the levels are about voice only: a login or a PIN is
// always enough (DL-248, DL-287).
function whereTable(reach) {
  const R = L.reach;
  const rows = [
    ["app", R.app, R.login, R.every],
    ["kiosk", R.kiosk, R.pin, R.every],
    ["voice", R.voice, R.evidence, R.upTo(reach.level ? L.levels[reach.level] : null)],
  ].map(([id, where, by, levels]) => html`<tr data-ask-where="${id}"><th scope="row">${where}</th><td>${by}</td><td>${levels}</td></tr>`);
  return html`<h4 class="care-heading">${R.where}</h4><table class="reach-table"><thead><tr><th scope="col">${R.whereColumn}</th><th scope="col">${R.knowsColumn}</th><th scope="col">${R.levelsColumn}</th></tr></thead><tbody>${rows}</tbody></table>`;
}

// Each level with every least combination that is enough, in this Person's own device names. Low
// is left out when the same things give Moderate.
function waysTable({ levels = [], enrolled, compared }) {
  const R = L.reach;
  const same = (a, b) => JSON.stringify(a.ways) === JSON.stringify(b.ways);
  const shown = levels.filter((row, index) => index > 0 || !levels[1] || !same(row, levels[1]));
  if (!shown.length) {
    return "";
  }
  const way = ({ voice, devices }) => {
    const parts = [devices.length ? R.inRoom(devices) : "", voice ? R.voiceMatch(L.levels[voice]) : ""].filter(Boolean);
    const found = parts.join(R.and);
    return html`<li>${found.charAt(0).toUpperCase()}${found.slice(1)}${!voice ? "" : !enrolled ? R.notEnrolled : compared ? "" : R.notCompared}</li>`;
  };
  const rows = shown.map(
    ({ level, ways }) =>
      html`<tr data-reach-level="${level}"><th scope="row">${L.levels[level]}</th><td>${ways.length ? html`<ul>${ways.map(way)}</ul>` : (R.needsDevice[level] ?? "")}</td></tr>`,
  );
  return html`<h4 class="care-heading">${R.heading}</h4><table class="reach-table" data-voice-ways><thead><tr><th scope="col">${R.sureColumn}</th><th scope="col">${R.needsColumn}</th></tr></thead><tbody>${rows}</tbody></table><p class="subject-meta">${R.elsewhere} ${R.signedIn}</p>`;
}

function levelField(entry, index, operation, draft, { editable, busy, reach }) {
  const held = entry.levels[operation];
  const level = shownLevel(entry, operation, draft);
  if (!editable) {
    return html`<div class="settings-operation" data-operation="${operation}"><p class="settings-operation-name banner light">${L[operation]}</p><p><span class="subject-meta">${L.sure}:</span> <span class="setup-value" data-security-level="${level}">${levelText(level)}</span></p></div>`;
  }
  const { sure, approval } = splitLevel(level);
  const id = `security-level-${index}-${operation}`;
  const over = outOfReach(level, reach);
  const described = [level === held.suggested ? "" : `${id}-note`, over ? `${id}-reach` : ""].filter(Boolean).join(" ");
  const about = html`data-entry-key="${entry.key}" data-operation="${operation}"${described ? html` aria-describedby="${described}"` : ""}${busy ? html` disabled` : ""}`;
  const options = SURE.map((s) => html`<option value="${s}"${s === sure ? html` selected` : ""}>${L.levels[s]}</option>`);
  const note =
    level === held.suggested
      ? ""
      : html`<p class="${lessStrict(level, held.suggested) ? "notice" : "subject-meta"}" id="${id}-note" data-level-note>${lessStrict(level, held.suggested) ? L.lower(levelText(held.suggested)) : L.suggested(levelText(held.suggested))}</p>`;
  return html`<div class="settings-operation" data-operation="${operation}"><p class="settings-operation-name banner light">${L[operation]}</p><div class="field-row"><label for="${id}">${L.sure}</label><select id="${id}" class="care-select" data-security-level aria-label="${L.levelFor(L[operation], entryName(entry))}" ${about}>${options}</select></div><label class="care-permission" for="${id}-approval"><input type="checkbox" id="${id}-approval" data-security-approval aria-label="${L.approvalFor(L[operation], entryName(entry))}" ${about}${approval ? html` checked` : ""}> ${L.approval}</label>${note}${over ? html`<p class="notice" id="${id}-reach" data-level-over>${L.reach.over}</p>` : ""}</div>`;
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
      html`<li class="settings-capability"><h4 class="care-heading banner"><span>${entryName(entry)}</span>${entry.name ? html`<span class="banner-meta">${capabilityLabel(entry.capability, trust)}</span>` : ""}</h4><div class="settings-operations">${OPERATIONS.filter((op) => entry.levels[op]).map((op) => levelField(entry, index, op, draft, { editable, busy: pending, reach: trust.reach }))}</div></li>`,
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
    html`<p class="subject-meta">${L.help}</p><p class="subject-meta">${L.levelsHelp}</p>${reachNote(trust.reach)}${list}${outcome}${pending ? html`<p role="status" class="subject-meta">${L.working}</p>` : ""}<p class="care-actions"><button type="button" class="${idle ? "button outlined" : "button accent"}" data-action="security-levels-save"${idle ? html` disabled` : ""}>${L.save}</button> <button type="button" class="button outlined" data-action="security-levels-cancel" aria-label="${L.cancelLabel}"${idle ? html` disabled` : ""}>${L.cancel}</button></p>`,
  );
}
