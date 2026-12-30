// Which of a Person's Home Assistant trackers may help recognize them (WP-21, WP-23; DL-271).
// Pure functions from the backend's view to escaped markup. The backend sends the choices only
// to the Person and to a caretaker who may give their consent, and decides every change. A
// choice is saved at once, as Voice Identity consent is, so there is no unsaved input here.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.people.trackerEvidence;
const LEVELS = ["low", "moderate", "high", "very_high"];
// Suggested when a tracker is turned on; the Person sets it (BW-REQ-0819).
export const SUGGESTED_RELIABILITY = "moderate";

function trackerRow(person, view, tracker, index, busy) {
  const id = `tracker-evidence-${index}`;
  const name = tracker.name || tracker.entity_id;
  const own = person.is_self;
  // On can always be turned off. Off can be turned on only by who may, for a usable tracker.
  const fixed = busy || (!tracker.allowed && Boolean(view.blocker || tracker.reason));
  const label = own ? T.allow : T.allowFor(person.name);
  const question = own ? T.reliability : T.reliabilityFor(person.name);
  const notes = [];
  if (tracker.reason) {
    notes.push(html`<p class="subject-meta" data-tracker-reason="${tracker.reason}">${T.reasons[tracker.reason]}</p>`);
  } else {
    notes.push(html`<p class="subject-meta" data-tracker-room>${tracker.room ? T.room(tracker.room) : T.noRoomNow}</p>`);
  }
  if (tracker.paused) {
    notes.push(html`<p class="notice" data-tracker-paused>${T.paused}</p>`);
  } else if (tracker.restored_off) {
    notes.push(html`<p class="notice" data-tracker-restored>${T.restoredOff}</p>`);
  }
  const options = LEVELS.map((l) => html`<option value="${l}"${l === tracker.reliability ? html` selected` : ""}>${T.levels[l]}</option>`);
  const locked = busy || Boolean(view.blocker);
  const reliability = tracker.allowed
    ? html`<div class="field-row"><label for="${id}-level">${question}</label><select id="${id}-level" class="care-select" data-tracker-reliability="${tracker.entity_id}" aria-label="${name}: ${question}"${locked ? html` disabled` : ""}>${options}</select></div>`
    : "";
  const confirm =
    tracker.paused && !view.blocker
      ? html`<p class="care-actions"><button type="button" class="button accent" data-action="tracker-confirm" data-entity-id="${tracker.entity_id}" aria-label="${T.confirm}: ${name}"${busy ? html` disabled` : ""}>${T.confirm}</button></p>`
      : "";
  return html`<li><h4 class="care-heading">${name}</h4><label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-tracker-allow="${tracker.entity_id}" aria-label="${name}: ${label}" aria-describedby="${id}-notes"${tracker.allowed ? html` checked` : ""}${fixed ? html` disabled` : ""}> ${label}</label>${reliability}<div id="${id}-notes">${notes}</div>${confirm}</li>`;
}

// ``state``: { pending, error, saved } for this Person's page.
export function trackerEvidenceCard(person, state = null) {
  const view = person.tracker_evidence;
  if (!view) {
    return "";
  }
  const title = "tracker-evidence-title";
  if (view.access !== "open") {
    return overviewCard(title, T.title, T.intro, html`<p class="${view.access === "private" ? "subject-meta" : "notice"}" data-tracker-access="${view.access}">${T[view.access]}</p>`);
  }
  if (!view.trackers.length) {
    return overviewCard(title, T.title, T.intro, html`<p class="subject-meta" data-tracker-none>${T.none}</p>`);
  }
  const { pending = false, error = null, saved = false } = state ?? {};
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" data-tracker-error>${T.errors[error] ?? T.errors.unknown}</p>`
    : pending
      ? html`<p class="subject-meta" role="status">${T.working}</p>`
      : saved
        ? html`<p class="success" role="status" data-tracker-saved>${T.saved}</p>`
        : "";
  const rows = view.trackers.map((t, index) => trackerRow(person, view, t, index, pending));
  const help = view.trackers.some((t) => t.allowed) ? html`<p class="subject-meta">${T.reliabilityHelp}</p>` : "";
  return overviewCard(
    title,
    T.title,
    T.intro,
    html`${view.blocker ? html`<p class="notice" data-tracker-caretaker>${T.caretaker}</p>` : ""}<p class="subject-meta">${T.help}</p><ul class="security-levels" data-tracker-evidence>${rows}</ul>${help}<p class="notice">${T.later}</p>${outcome}`,
  );
}
