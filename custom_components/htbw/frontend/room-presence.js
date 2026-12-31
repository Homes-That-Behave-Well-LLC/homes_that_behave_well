// Where a Person probably is, and who it probably was there (WP-23; DL-280). Pure functions from
// the backend's view to escaped markup. The backend sends it only to the Person and their
// caretaker, works everything out, and nothing here or there uses it to allow or refuse.

import { html } from "./html.js";
import { mdiIcon } from "./combobox.js";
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

// Who is probably in a Place (DL-281), a row of its Room Environment. The backend names only the
// People whose trackers this account may see; a view with nothing to tell gives no row.
export function placePresenceRow(view) {
  if (!view || view.access === "none") {
    return "";
  }
  const lines = [];
  if (view.access === "open") {
    for (const person of view.people) {
      // A device here whose Person is probably elsewhere was likely left here (DL-284).
      const away = person.band === null;
      const trackers = person.trackers.map((t) => {
        const text = trackerText(t, away ? [] : [t.here ? t.room : ""]);
        return html`<li>${t.name}: ${text}${t.source ? ` (${R.from(t.source)})` : ""}</li>`;
      });
      const names = person.trackers.filter((t) => t.here).map((t) => t.name);
      const said = away
        ? R.deviceOnly(names, person.is_self ? null : person.name, person.elsewhere)
        : person.elsewhere.length
          ? R.hereOr(person.is_self ? null : person.name, person.elsewhere, R.levels[person.band])
          : `${person.is_self ? R.youHere : person.name} (${R.levels[person.band]})`;
      lines.push(html`<div data-place-person="${person.band ?? "elsewhere"}"><${away ? html`span` : html`strong`} class="setup-value">${said}</${away ? html`span` : html`strong`}><ul class="references plain">${trackers}</ul></div>`);
    }
    if (view.unnamed) {
      lines.push(html`<div data-place-somebody>${R.somebodyMayBeHere}</div>`);
    }
  }
  const value = view.access !== "open" ? R.unavailable : lines.length ? lines : R.nobodyKnown;
  return html`<div class="setup-row" data-place-presence><dt>${mdiIcon("account", 20)}<span>${R.whoHere}</span></dt><dd>${value}<p class="subject-meta">${R.placeNote}</p></dd></div>`;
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
