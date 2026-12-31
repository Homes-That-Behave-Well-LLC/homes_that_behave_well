// The Concierge card of Person Setup and Guest Setup (WP-83, CAP-042; DL-240, DL-243).
// Pure functions from the backend's view and the unsaved input to escaped markup.
//
// Shown to whoever may change it, which the backend decides (DL-262). The Persona and a Minor's instructions are
// words that guide how the AI talks; they grant nothing. The household is told, where it
// edits them, that they go to the AI provider and that administrators can read them.

import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const C = STRINGS.people.concierge;

export const CONCIERGE_FIELDS = Object.freeze(["persona", "minor_instructions"]);

// What the household can put right by asking for its settings to be applied again.
const APPLICABLE = new Set(["not_created", "out_of_date", "changed_in_home_assistant", "removed_in_home_assistant"]);

export function conciergeFields(view) {
  return view && view.available ? CONCIERGE_FIELDS.filter((field) => field === "persona" || view.minor) : [];
}

export function conciergeText(view, draft, field) {
  return (draft && draft[field]) ?? view[field];
}

// The changed texts; the suggestion's own words are sent as null (Restore Suggested Default).
export function conciergePayload(view, draft) {
  const changes = {};
  for (const field of conciergeFields(view)) {
    if (field === "minor_instructions" && view.minor_locked) {
      continue;
    }
    const text = conciergeText(view, draft, field).trim();
    if (text !== view[field].trim()) {
      changes[field] = text === view[`default_${field}`] ? null : text;
    }
  }
  if (view && view.available && view.voice && voiceChosen(view, draft) !== (view.voice.chosen ?? "")) {
    changes.voice = voiceChosen(view, draft) || null;
  }
  if (view && view.available) {
    for (const field of ["web_search", "by_name"]) {
      if (typeof view[field] === "boolean" && ticked(view, draft, field) !== view[field] && !(field === "web_search" && view.minor_locked)) {
        changes[field] = ticked(view, draft, field);
      }
    }
    const name = conciergeText(view, draft, "preferred_name") ?? "";
    if (typeof view.by_name === "boolean" && name.trim() !== view.preferred_name) {
      changes.preferred_name = name.trim() || null;
    }
  }
  return changes;
}

function ticked(view, draft, field) {
  return (draft && draft[field]) ?? view[field];
}

function tick(view, draft, field, busy, words) {
  const id = `concierge-${field}`;
  return html`<label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-concierge-tick="${field}" aria-describedby="${id}-help"${ticked(view, draft, field) ? html` checked` : ""}${busy ? html` disabled` : ""}> <span class="setup-value">${words.label}</span></label><p class="subject-meta" id="${id}-help">${words.help}</p>`;
}

// What the Person is called, once they ask to be (DL-291). Guest is nobody in particular.
function nameField(view, draft, busy) {
  if (typeof view.by_name !== "boolean") {
    return "";
  }
  const N = C.name;
  const box = ticked(view, draft, "by_name")
    ? html`<div class="field-row"><label for="concierge-preferred_name">${N.preferred}</label><input type="text" id="concierge-preferred_name" maxlength="40" autocomplete="off" data-concierge-text="preferred_name" value="${conciergeText(view, draft, "preferred_name") ?? ""}"${busy ? html` disabled` : ""}></div>`
    : "";
  return html`<div class="concierge-field">${tick(view, draft, "by_name", busy, N)}${box}</div>`;
}

// Only while the home allows web search and its AI service offers it (DL-291).
function webField(view, draft, busy, guest) {
  if (typeof view.web_search !== "boolean") {
    return "";
  }
  const W = C.web;
  return html`<div class="concierge-field">${tick(view, draft, "web_search", busy || view.minor_locked, { label: W.label, help: view.minor_locked ? W.locked : guest ? W.guestHelp : W.help })}</div>`;
}

function voiceChosen(view, draft) {
  return (draft && draft.voice) ?? view.voice.chosen ?? "";
}

// The voices Home Assistant offers in the Home's language, grouped by what speaks them.
function voiceField(view, draft, busy) {
  // Only the AI source's own voices are offered (DL-272); with none there is nothing to choose.
  if (!view.voice || !view.voice.choices.length) {
    return "";
  }
  const V = C.voice;
  const { choices } = view.voice;
  const chosen = voiceChosen(view, draft);
  const option = (c) => html`<option value="${c.id}"${c.id === chosen ? html` selected` : ""}>${c.available ? (c.name ?? V.only) : V.missing(c.name)}</option>`;
  const engines = [...new Set(choices.filter((c) => c.available).map((c) => c.engine))];
  const groups = engines.map((engine) => html`<optgroup label="${engine}">${choices.filter((c) => c.available && c.engine === engine).map(option)}</optgroup>`);
  const missing = choices.filter((c) => !c.available).map(option);
  const control = html`<select id="concierge-voice" class="care-select concierge-voice" data-concierge-voice aria-describedby="concierge-voice-help"${busy ? html` disabled` : ""}><option value=""${chosen ? "" : html` selected`}>${V.none}</option>${missing}${groups}</select>`;
  return html`<div class="concierge-field"><label class="care-heading" for="concierge-voice">${V.label}</label><p class="subject-meta" id="concierge-voice-help">${V.help}</p>${control}</div>`;
}

export function conciergeDirty(view, draft) {
  return Object.keys(conciergePayload(view, draft)).length > 0;
}

function textField(view, draft, field, busy) {
  const F = C.fields[field];
  const id = `concierge-${field}`;
  const text = conciergeText(view, draft, field);
  if (field === "minor_instructions" && view.minor_locked) {
    return html`<div class="concierge-field"><h3 class="care-heading">${F.label}</h3><p class="subject-meta">${F.locked}</p><blockquote data-concierge-locked>${text}</blockquote></div>`;
  }
  return html`<div class="concierge-field"><label class="care-heading" for="${id}" title="${F.tip}">${F.label}</label><p class="subject-meta" id="${id}-tip">${F.tip}</p><textarea id="${id}" class="concierge-text" rows="6" maxlength="4000" data-concierge-text="${field}" aria-describedby="${id}-tip concierge-disclosure"${busy ? html` disabled` : ""}>
${text}</textarea><p><button type="button" class="button plain" data-action="concierge-restore" data-field="${field}" aria-label="${C.restoreLabel(F.label)}"${busy || text.trim() === view[`default_${field}`] ? html` disabled` : ""}>${C.restore}</button></p></div>`;
}

// The conversation agent, only while something about it needs attention (DL-272).
function agentStatus(view, busy) {
  const { status, source, problem } = view.agent;
  if (status === "ready" && !problem) {
    return "";
  }
  const text = C.status[status] ?? C.status.unknown;
  const apply = APPLICABLE.has(status)
    ? html`<p><button type="button" class="button outlined" data-action="concierge-apply"${busy ? html` disabled` : ""}>${C.apply}</button></p>`
    : "";
  return html`<h3 class="care-heading">${C.agentTitle}</h3><p data-concierge-status="${status}">${typeof text === "function" ? text(source) : text}</p>${problem ? html`<p class="notice warning-box" data-concierge-problem="${problem}">${C.problems[problem] ?? C.problems.provider_failed}</p>` : ""}${apply}`;
}

// The same on the Overview (DL-273): that something is set, never the text, which is private and
// can be long. Nothing set, or nothing that applies, is no card.
export function conciergeOverview(state, link = "") {
  const view = state?.view;
  if (!view?.available || view.agent?.status === "not_permitted") {
    return "";
  }
  const O = STRINGS.people.overview;
  const rows = [];
  if ((view.persona ?? "").trim()) {
    rows.push(statusRow(O.persona, html`<span class="setup-value">${O.isSet}</span>`));
  }
  if (view.minor && (view.minor_instructions ?? "").trim()) {
    rows.push(statusRow(O.minorInstructions, html`<span class="setup-value">${O.isSet}</span>`));
  }
  if (view.by_name) {
    rows.push(statusRow(O.calledBy, html`<span class="setup-value">${view.preferred_name}</span>`));
  }
  if (typeof view.web_search === "boolean") {
    rows.push(statusRow(O.webSearch, html`<span class="setup-value">${view.web_search ? O.on : O.off}</span>`));
  }
  const voice = view.voice?.choices?.find((c) => c.id === view.voice.chosen);
  if (voice) {
    rows.push(statusRow(O.voice, html`<span class="setup-value">${voice.available ? (voice.name ?? C.voice.only) : C.voice.missing(voice.name)}</span>`));
  }
  return rows.length ? overviewCard("concierge-overview-title", C.title, "", html`<dl class="setup-rows" data-concierge-overview>${rows}</dl>`, link) : "";
}

// ``state``: { view, failed, draft, pending, error, saved } for this Person or Guest.
export function conciergeCard(state, { guest = false } = {}) {
  const title = "concierge-title";
  const intro = guest ? C.guestIntro : C.intro;
  // Nothing until it is known to apply, and nothing while the role can't use AI Conversation: the
  // saved text is kept (DL-272).
  if (!state || (!state.view && !state.failed) || state.view?.agent?.status === "not_permitted") {
    return "";
  }
  if (!state.view || !state.view.available) {
    return overviewCard(title, C.title, intro, html`<p class="notice" data-concierge-unavailable>${C.unavailable}</p>`);
  }
  const { view, draft } = state;
  const busy = Boolean(state.pending);
  const idle = busy || !conciergeDirty(view, draft);
  const fields = conciergeFields(view).map((field) => textField(view, draft, field, busy));
  const error = state.error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-concierge-error>${C.errors[state.error] ?? C.errors.unknown}</p>`
    : "";
  const saved = state.saved ? html`<p class="success" role="status" tabindex="-1" data-concierge-saved>${C.saved}</p>` : "";
  return overviewCard(
    title,
    C.title,
    intro,
    html`${nameField(view, draft, busy)}${fields}${webField(view, draft, busy, guest)}${voiceField(view, draft, busy)}<p class="notice" id="concierge-disclosure">${C.disclosure}</p>${error}${saved}${busy ? html`<p role="status" class="subject-meta">${C.working}</p>` : ""}<p class="care-actions"><button type="button" class="button accent" data-action="concierge-save"${idle ? html` disabled` : ""}>${C.save}</button> <button type="button" class="button plain" data-action="concierge-cancel"${idle ? html` disabled` : ""}>${C.cancel}</button></p>${agentStatus(view, busy)}`,
  );
}
