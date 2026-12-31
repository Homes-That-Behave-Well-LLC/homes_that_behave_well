// Where a Person probably is, and who it probably was there (WP-23; DL-280). Pure functions from
// the backend's view to escaped markup. The backend sends it only to the Person and their
// caretaker, works everything out, and nothing here or there uses it to allow or refuse.

import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const R = STRINGS.people.roomPresence;

function trackerText(tracker, rooms) {
  if (!tracker.room) {
    return R.noRoom;
  }
  const parts = [tracker.remembered ? R.justLeft(tracker.room) : tracker.room];
  if (rooms.length === 1 && tracker.room !== rooms[0]) {
    parts.push(R.elsewhere);
  }
  if (tracker.switching) {
    parts.push(R.switching);
  }
  return parts.join(". ");
}

function whoText(person, view) {
  const you = person.is_self ? R.you : person.name;
  const names = [you, ...view.others.names, ...(view.others.unnamed ? [R.somebodyElse] : [])];
  return names.length > 1 ? R.oneOf(names) : R.probably(you, R.levels[view.band]);
}

export function roomPresenceCard(person, view) {
  // Without an allowed tracker there is nothing to say; the trackers' own row says how to start.
  if (!view || view.access === "private" || (view.access === "open" && !view.trackers.length)) {
    return "";
  }
  const title = person.is_self ? R.title : R.titleFor(person.name);
  if (view.access !== "open") {
    return overviewCard("room-presence-title", title, "", html`<p class="notice" data-room-presence="unavailable">${R.unavailable}</p>`);
  }
  const { rooms } = view;
  const answer = rooms.length === 0 ? R.notKnown : rooms.length > 1 ? R.unclear(rooms) : R.answer(rooms[0], R.levels[view.band]);
  const rows = [
    statusRow(R.room, html`<strong class="setup-value" data-room-presence="${rooms.length === 1 ? view.band : rooms.length ? "unclear" : "unknown"}">${answer}</strong>`),
    statusRow(R.evidence, html`<ul class="references plain" data-room-evidence>${view.trackers.map((t) => html`<li>${t.name}: ${trackerText(t, rooms)}</li>`)}</ul>`),
  ];
  if (rooms.length === 1) {
    rows.push(
      statusRow(R.sensors, html`<span class="setup-value" data-room-detected="${view.detected ?? "none"}">${R.detected[view.detected ?? "none"]}</span>`),
      statusRow(R.who(rooms[0]), html`<span class="setup-value" data-room-who>${whoText(person, view)}</span>`),
    );
  }
  return overviewCard("room-presence-title", title, R.intro, html`<dl class="setup-rows">${rows}</dl><p class="subject-meta">${R.note}</p>`);
}
