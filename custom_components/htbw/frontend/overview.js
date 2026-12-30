// What is set up on a page, on its Overview, with its current details (DL-273; WP-24, WP-25,
// WP-19, WP-20). One card for a Place, a Person and the Home. The backend says what this viewer
// may have (``htbw/overview/get``, by To view); the details themselves are Home Assistant's own,
// read as the signed-in user from the states the panel already has and, for calendars, from the
// native calendar API Home Assistant's own calendar uses. Nothing is stored.
//
// Pure functions to escaped markup, plus the two small ones the panel uses to keep the details
// current: every value sits in an element that names its entity, updated in place.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const O = STRINGS.liveOverview;

export const CALENDAR_DAYS = 7;
const DAY_MS = 24 * 60 * 60 * 1000;
const UNKNOWN = new Set(["unavailable", "unknown"]);

function percent(value, whole) {
  return `${Math.round((value / whole) * 100)}%`;
}

function attribute(hass, state, name) {
  const value = state.attributes[name];
  if (value === undefined || value === null) {
    return null;
  }
  return hass.formatEntityAttributeValue ? hass.formatEntityAttributeValue(state, name) : String(value);
}

// When an event starts, in the user's own language, clock and time zone; an all-day event has
// no time. ``start`` is Home Assistant's: { dateTime } or { date }.
function eventTime(hass, start) {
  const day = { weekday: "short", month: "short", day: "numeric" };
  const language = hass.locale?.language ?? hass.language;
  if (!start.dateTime) {
    const [year, month, date] = start.date.split("-").map(Number);
    return new Date(year, month - 1, date).toLocaleDateString(language, day);
  }
  const clock = hass.locale?.time_format;
  const zone = hass.locale?.time_zone === "server" ? hass.config?.time_zone : undefined;
  return new Date(start.dateTime).toLocaleString(language, {
    ...day,
    hour: "numeric",
    minute: "2-digit",
    ...(clock === "12" || clock === "24" ? { hour12: clock === "12" } : {}),
    ...(zone ? { timeZone: zone } : {}),
  });
}

function calendarText(hass, events) {
  if (events === undefined) {
    return O.reading;
  }
  if (events === null) {
    return O.eventsUnavailable;
  }
  if (!events.length) {
    return O.noEvents;
  }
  const [next] = events;
  return `${O.events(events.length)}. ${O.next(next.summary || O.untitled, eventTime(hass, next.start))}`;
}

// One entity's current details, in words. ``events``: what the native calendar API returned, by
// entity; null where it couldn't be read.
export function liveText(hass, entityId, capability, events = {}) {
  const state = hass?.states?.[entityId];
  if (!state) {
    return O.unavailable;
  }
  if (capability === "calendar" && state.state !== "unavailable") {
    return calendarText(hass, events[entityId]);
  }
  const shown = hass.formatEntityState ? hass.formatEntityState(state) : state.state;
  if (UNKNOWN.has(state.state)) {
    return state.state === "unavailable" ? O.unavailable : shown;
  }
  const a = state.attributes ?? {};
  const more = [];
  switch (entityId.split(".")[0]) {
    case "light":
      return typeof a.brightness === "number" ? `${shown}, ${percent(a.brightness, 255)}` : shown;
    case "media_player":
      if (typeof a.volume_level === "number") {
        more.push(O.volume(percent(a.volume_level, 1)));
      }
      if (a.media_title) {
        more.push(a.media_title);
      }
      break;
    case "climate":
    case "water_heater":
      for (const [name, words] of [["temperature", O.setTo], ["current_temperature", O.now]]) {
        const value = attribute(hass, state, name);
        if (value !== null) {
          more.push(words(value));
        }
      }
      break;
    case "cover":
    case "valve":
      if (typeof a.current_position === "number") {
        more.push(O.open(`${a.current_position}%`));
      }
      break;
    case "fan":
      if (typeof a.percentage === "number" && state.state === "on") {
        more.push(`${a.percentage}%`);
      }
      break;
    case "weather": {
      const temperature = attribute(hass, state, "temperature");
      if (temperature !== null) {
        more.push(temperature);
      }
      break;
    }
    case "todo":
      return O.tasks(Number(state.state));
    case "sensor":
      return capability === "mail" && Number.isFinite(Number(state.state)) ? O.messages(Number(state.state)) : shown;
    case "event":
      return capability === "news" && a.title ? O.latest(a.title) : shown;
    default:
  }
  return [shown, ...more].join(", ");
}

// The calendars whose events the page shows.
export function calendarEntities(view) {
  const ids = (view?.items ?? [])
    .filter((item) => item.capability === "calendar" && item.details === "shown")
    .flatMap((item) => item.resources.filter((r) => r.entity_id && !r.missing).map((r) => r.entity_id));
  return [...new Set(ids)];
}

function startsAt(event) {
  return new Date(event.start.dateTime ?? `${event.start.date}T00:00:00`).getTime();
}

// The next seven days of one calendar, from Home Assistant's own calendar API as the signed-in
// user; earliest first, null when it can't be read.
export async function readEvents(hass, entityId, now = Date.now()) {
  const range = new URLSearchParams({ start: new Date(now).toISOString(), end: new Date(now + CALENDAR_DAYS * DAY_MS).toISOString() });
  try {
    const events = await hass.callApi("GET", `calendars/${encodeURIComponent(entityId)}?${range}`);
    return events.filter((e) => e.start?.dateTime || e.start?.date).sort((a, b) => startsAt(a) - startsAt(b));
  } catch (_err) {
    return null;
  }
}

function value(resource, capability, live) {
  if (resource.missing) {
    return html`<span class="subject-meta">${STRINGS.places.goneFromHomeAssistant}</span>`;
  }
  return html`<span class="setup-value" data-live-entity="${resource.entity_id}" data-live-capability="${capability}">${liveText(live.hass, resource.entity_id, capability, live.events)}</span>`;
}

function details(item, live) {
  if (item.details === "private") {
    return html`<span class="subject-meta" data-overview-private>${O.private}</span>`;
  }
  if (item.details === "not_permitted") {
    return html`<span class="subject-meta">${O.notPermitted}</span>`;
  }
  const { resources, capability } = item;
  if (item.details === "none" || resources.some((r) => !r.entity_id && !r.missing)) {
    return html`<ul class="references">${resources.map((r) => html`<li>${r.missing ? STRINGS.places.goneFromHomeAssistant : r.name}</li>`)}</ul>`;
  }
  if (resources.length === 1) {
    return value(resources[0], capability, live);
  }
  return html`<ul class="references">${resources.map((r) => html`<li>${r.name}: ${value(r, capability, live)}</li>`)}</ul>`;
}

// ``overview``: { view, failed, events } as the panel read it; ``live``: { hass }. ``link`` is
// Change in Setup, for whoever can. ``empty`` is said when nothing is set up; without it an empty
// card is left out.
export function setupOverviewCard({ id, title, intro = "", overview, live, link = "", empty = "" }) {
  if (!overview) {
    return overviewCard(id, title, intro, html`<p role="status" class="subject-meta">${O.reading}</p>`, link);
  }
  const items = overview.view?.items;
  if (!items) {
    return overviewCard(id, title, intro, html`<p class="notice" data-overview-unavailable>${O.cannotRead}</p>`, link);
  }
  if (!items.length) {
    return empty ? overviewCard(id, title, intro, html`<p class="subject-meta">${empty}</p>`, link) : "";
  }
  const at = { hass: live?.hass ?? null, events: overview.events ?? {} };
  const rows = items.map(
    (item) => html`<div class="setup-row" data-overview-item="${item.key}"><dt><span>${item.name}</span></dt><dd><span class="status">${capabilityLabel(item.capability, overview.view)}</span> ${details(item, at)}</dd></div>`,
  );
  const mail = items.some((item) => item.capability === "mail" && item.details === "shown") ? html`<p class="subject-meta">${O.mailNote}</p>` : "";
  return overviewCard(id, title, intro, html`<dl class="setup-rows vocabulary-terms">${rows}</dl>${mail}`, link);
}

// Keep the details current without drawing the page again: after every redraw and every update
// Home Assistant sends.
export function hydrateLive(root, hass, events) {
  for (const element of root.querySelectorAll?.("[data-live-entity]") ?? []) {
    const text = liveText(hass, element.dataset.liveEntity, element.dataset.liveCapability, events);
    if (element.textContent !== text) {
      element.textContent = text;
    }
  }
}
