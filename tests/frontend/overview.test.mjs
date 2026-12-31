// What is set up, on the Overview, with its current details (DL-273; WP-19, WP-20, WP-24,
// WP-25). Pure views and the small readers, with stand-ins for Home Assistant. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { accessReviewContent } from "../../custom_components/htbw/frontend/access-review.js";
import { calendarEntities, hydrateLive, liveText, readEvents, setupOverviewCard } from "../../custom_components/htbw/frontend/overview.js";
import { renderGuestOverview, renderGuestSetup, renderPersonOverview, renderPersonSetup } from "../../custom_components/htbw/frontend/people.js";
import { renderPlaceFoundation, renderPlaceOverview } from "../../custom_components/htbw/frontend/places.js";

const READY = (data) => ({ status: "ready", data, error: null });
const S = (state, attributes = {}) => ({ state, attributes });
const hass = (states, extra = {}) => ({
  states,
  language: "en-US",
  locale: { language: "en-US", time_format: "12", time_zone: "server" },
  config: { time_zone: "America/Chicago" },
  formatEntityState: (s) => s.state[0].toUpperCase() + s.state.slice(1),
  formatEntityAttributeValue: (s, name) => `${s.attributes[name]} °F`,
  ...extra,
});
const item = (capability, details = "shown", ids = [`${capability}.one`], name = capability) => ({
  key: `${capability}|${name}`,
  name,
  capability,
  details,
  resources: ids.map((entity_id) => ({ entity_id, name: entity_id, missing: false })),
});
const card = (items, extra = {}) => setupOverviewCard({ id: "x", title: "Services", overview: { view: items === null ? null : { items }, events: {} }, live: { hass: hass({}) }, ...extra }).value ?? "";

test("each kind of device or service says how it is now, in Home Assistant's own words", () => {
  const cases = [
    ["light.a", "lighting", S("on", { brightness: 153 }), "On, 60%"],
    ["light.a", "lighting", S("off", { brightness: null }), "Off"],
    ["media_player.a", "media", S("playing", { volume_level: 0.35, media_title: "Song" }), "Playing, volume 35%, Song"],
    ["climate.a", "climate", S("heat", { temperature: 70, current_temperature: 68 }), "Heat, set to 70 °F, now 68 °F"],
    ["cover.a", "covers", S("open", { current_position: 40 }), "Open, 40% open"],
    ["fan.a", "fan", S("on", { percentage: 50 }), "On, 50%"],
    ["weather.a", "weather", S("sunny", { temperature: 71 }), "Sunny, 71 °F"],
    ["todo.a", "todo", S("4"), "4 to do"],
    ["sensor.a", "mail", S("1"), "1 message"],
    ["sensor.a", "mail", S("3"), "3 messages"],
    ["sensor.a", "temperature", S("21"), "21"],
    ["event.a", "news", S("2026-01-01T00:00:00Z", { title: "Headline" }), "Latest: Headline"],
    ["lock.a", "lock", S("locked"), "Locked"],
    ["lock.a", "lock", S("unavailable"), "Unavailable"],
    ["lock.a", "lock", S("unknown"), "Unknown"],
  ];
  for (const [id, capability, state, text] of cases) {
    assert.equal(liveText(hass({ [id]: state }), id, capability), text);
  }
  assert.equal(liveText(hass({}), "light.gone", "lighting"), "Unavailable", "not one this account can read");
  assert.equal(liveText({ states: { "light.a": S("on") } }, "light.a", "lighting"), "on", "an older frontend");
});

test("a calendar says how many events the next seven days have, and what is next", async () => {
  const now = Date.parse("2026-03-02T12:00:00Z");
  const asked = [];
  const ha = hass({ "calendar.a": S("off") }, {
    callApi: async (method, path) => {
      asked.push([method, path]);
      return [
        { summary: "Later", start: { date: "2026-03-05" } },
        { summary: "Dentist", start: { dateTime: "2026-03-03T21:00:00Z" } },
      ];
    },
  });
  const events = { "calendar.a": await readEvents(ha, "calendar.a", now) };
  assert.equal(asked[0][0], "GET");
  assert.equal(asked[0][1], "calendars/calendar.a?start=2026-03-02T12%3A00%3A00.000Z&end=2026-03-09T12%3A00%3A00.000Z", "Home Assistant's own calendar API");
  assert.match(liveText(ha, "calendar.a", "calendar", events), /^2 events in the next 7 days\. Next: Dentist, Tue, Mar 3, 3:00\sPM$/);
  assert.match(liveText(ha, "calendar.a", "calendar", { "calendar.a": [{ start: { date: "2026-03-05" } }] }), /^1 event in the next 7 days\. Next: Untitled event, Thu, Mar 5$/);
  assert.equal(liveText(ha, "calendar.a", "calendar", { "calendar.a": [] }), "No events in the next 7 days");
  assert.equal(liveText(ha, "calendar.a", "calendar", {}), "Reading…");
  const failing = hass({ "calendar.a": S("off") }, { callApi: async () => Promise.reject(new Error("offline")) });
  assert.equal(liveText(failing, "calendar.a", "calendar", { "calendar.a": await readEvents(failing, "calendar.a", now) }), "Events can't be read right now", "never shown as none");
  const view = { items: [item("calendar", "shown", ["calendar.a", "calendar.b"]), item("calendar", "private", []), item("mail")] };
  assert.deepEqual(calendarEntities(view), ["calendar.a", "calendar.b"]);
  assert.deepEqual(calendarEntities(null), []);
});

test("what this viewer can't have is named without details; nothing set up is no card", () => {
  const view = card([item("calendar", "private", []), item("weather", "not_permitted", []), item("lock", "none", ["Panel"])]);
  assert.match(view, /data-overview-item="calendar\|calendar">.*data-overview-private>Private</);
  assert.match(view, /Your role can&#39;t view this/);
  assert.ok(!view.includes("data-live-entity"));
  assert.equal(card([]), "");
  assert.match(card([], { empty: "Nothing yet." }), /Nothing yet\./);
  assert.match(card(null), /data-overview-unavailable>What&#39;s set up here can&#39;t be read right now/);
  assert.match(setupOverviewCard({ id: "x", title: "T", overview: null }).value, /role="status"[^>]*>Reading…/);
  const mail = card([item("mail", "shown", ["sensor.inbox"])], { live: { hass: hass({ "sensor.inbox": S("5") }) } });
  assert.match(mail, /5 messages<.*Some count only unread mail, or only the latest messages\./s);
});

test("details follow Home Assistant's updates in place; an unchanged one is left alone", () => {
  let writes = 0;
  const element = (id, capability) => {
    let text = "Off";
    return { dataset: { liveEntity: id, liveCapability: capability }, get textContent() { return text; }, set textContent(value) { writes += 1; text = value; } };
  };
  const lamp = element("light.a", "lighting");
  const root = { querySelectorAll: () => [lamp, element("light.b", "lighting")] };
  hydrateLive(root, hass({ "light.a": S("on"), "light.b": S("off") }), {});
  assert.equal(lamp.textContent, "On");
  assert.equal(writes, 1);
});

test("the access message says where each capability is set up", () => {
  const people = [{ person_id: "alex", name: "Alex", capabilities: [{ function: "calendar", lost: ["view"] }], connections: [], agent: false, caretaker_for: [] }];
  const where = [
    { function: "calendar", home: true, places: ["Den"], people: ["Alex"] },
    { function: "ai_conversation", home: false, places: [], people: [] },
  ];
  const { details } = accessReviewContent({ people, where });
  assert.equal(details[0], "Calendar is set up for the entire home, in Den, for Alex.");
  assert.equal(details.length, 2, "nothing is said of one set up nowhere");
});

test("DL-276: a move names where the capability is set up, asks to remove it there, and says nothing is deleted", () => {
  const move = (fn, to, ...where) => ({ function: fn, to, where });
  const person = { kind: "person", name: "Alex <b>" };
  const one = accessReviewContent({ people: [], where: [], moves: [move("calendar", "home", person)] });
  assert.equal(one.title, "Calendar is set up for Alex <b>");
  assert.equal(one.message, "To use it for the entire home, it must first be removed from Alex <b>, along with its Confirm who is asking levels there. Nothing is deleted from Home Assistant.");
  assert.deepEqual([one.cancel, one.confirm, one.details], ["Cancel", "Remove and change", []]);
  const place = accessReviewContent({ people: [], where: [], moves: [move("calendar", "place", { kind: "home", name: "" })] });
  assert.match(place.title, /for the entire home$/);
  assert.match(place.message, /^To use it in a Place, it must first be removed from the entire home,/);
  assert.match(accessReviewContent({ people: [], where: [], moves: [move("calendar", null, { kind: "place", name: "Den" })] }).message, /^To use it where it's suggested, .*removed from Den,/);
  // Several, and access lost in the same change: each is said, in one question.
  const people = [{ person_id: "sam", name: "Sam", capabilities: [{ function: "lighting", lost: ["view"] }], connections: [], agent: false, caretaker_for: [] }];
  const many = accessReviewContent({ people, where: [{ function: "lighting", home: true, places: [], people: [] }], moves: [move("calendar", "home", person), move("lighting", "person", { kind: "place", name: "Den" }, { kind: "place", name: "Study" })] });
  assert.equal(many.title, "These are set up elsewhere");
  assert.deepEqual(many.details.slice(0, 2), ["Calendar is set up for Alex <b>", "Lighting is set up in Den, in Study"]);
  assert.ok(many.details.some((line) => line.includes("Sam")));
});

// --- Everything in Setup is on the Overview ------------------------------------------------
//
// Each card of a Setup page, by its title, and the card or text that shows it on the Overview.
// A card added to Setup fails here until its Overview is decided (DL-273).
const TRUST = { entries: [{ key: "mail|Inbox", name: "Inbox", capability: "mail", levels: { view: { level: "moderate", suggested: "moderate" } } }] };
const CONCIERGE = { view: { available: true, minor: false, persona: "Private words", default_persona: "", agent: { status: "ready", source: null, problem: null }, voice: { chosen: "v1", choices: [{ id: "v1", engine: "e", name: "Ada", available: true }] } } };
const OVERVIEW = { view: { items: [item("mail", "shown", ["sensor.inbox"], "Inbox")] }, events: {} };
const LIVE = { hass: hass({ "sensor.inbox": S("2") }) };
const PERSON = READY({
  person_id: "alex",
  name: "Alex",
  is_self: true,
  editable: true,
  presence: "home",
  device_trackers: [{ entity_id: "device_tracker.watch", name: "Watch" }],
  care: { available: true, can_change: true, roles: [{ role_id: "household", name: null }], candidates: [], setup: { household_role: "household", minor: false, requires_caretaker: false, caretaker_required: false }, caretakers: [], caretaker_of: [], grants_available: true },
  voice_identity: { blocker: null },
  tracker_evidence: { access: "open", blocker: null, trackers: [{ entity_id: "device_tracker.watch", name: "Watch <b>", allowed: true, paused: false, restored_off: false, reliability: "high", reason: null, room: "Den" }] },
});
const CONNECTIONS = { view: { available: true, access: "self", vocabulary: [], capability_ids: ["mail"], capabilities: { mail: [] }, labels: [] } };
const cards = (markup) => [...markup.matchAll(/<section class="setup-card[^"]*"[^>]*aria-labelledby="([^"]+)"/g)].map((m) => m[1]).filter((id) => id !== "overview-activity-title");

test("a Person's Setup: every card is on the Overview, with nothing private in words", () => {
  const shown = {
    "concierge-title": "data-concierge-overview",
    "person-care-title": 'id="person-care-overview-title"',
    "security-levels-title": 'id="security-levels-title"',
    "person-voice-title": "data-voice-identity",
    "tracker-evidence-title": "data-overview-trackers",
    "person-native-title": 'id="person-foundation-title"',
    "connections-title": 'id="connections-overview-title"',
  };
  const setup = renderPersonSetup(PERSON, { isAdmin: false, concierge: CONCIERGE, connections: CONNECTIONS, trust: TRUST }).value;
  const overview = renderPersonOverview(PERSON, { concierge: CONCIERGE, overview: OVERVIEW, live: LIVE, trust: TRUST }).value;
  assert.deepEqual(cards(setup).filter((id) => !(id in shown)), [], "decide what the Overview shows of it");
  for (const [id, mark] of Object.entries(shown)) {
    assert.ok(cards(setup).includes(id), `${id} is on Setup`);
    assert.ok(overview.includes(mark), `${id} is on the Overview`);
  }
  assert.match(overview, /<li>Watch &lt;b&gt;<\/li>/);
  assert.match(overview, />2 messages</);
  assert.match(overview, />Ada</);
  assert.ok(!overview.includes("Private words"));
  assert.match(overview, /href="\/htbw\/people\/alex\/setup" data-nav aria-label="Change Personal devices and services in Setup"/);
  assert.ok(!overview.includes("<input") && !overview.includes("<select"), "Overview shows, Setup changes");
});

test("trackers: none turned on says where to choose them; nobody else is told", () => {
  const none = structuredClone(PERSON);
  none.data.tracker_evidence.trackers[0].allowed = false;
  assert.match(renderPersonOverview(none).value, /Watch &lt;b&gt; is available\. Not turned on to help recognize you\.<\/span> <a href="\/htbw\/people\/alex\/setup" data-nav>Choose in Setup/);
  none.data.is_self = false;
  assert.match(renderPersonOverview(none).value, /Not turned on to help recognize Alex\./, "a caretaker reads whose");
  // One that reports no room can't be turned on, so it is never called available.
  none.data.tracker_evidence.trackers[0].reason = "no_room";
  assert.match(renderPersonOverview(none).value, /Watch &lt;b&gt; can&#39;t be used to help recognize Alex yet\.<\/span> <a [^>]*>See why in Setup</);
  none.data.tracker_evidence.trackers = [];
  assert.match(renderPersonOverview(none).value, /Home Assistant has no device tracker for this Person\.<\/span><\/dd>/, "nothing to choose, so no link");
  const other = structuredClone(PERSON);
  other.data.tracker_evidence = { access: "private" };
  assert.ok(!renderPersonOverview(other).value.includes("data-overview-trackers"));
});

test("Guest's Setup is on its Overview too", () => {
  const setup = renderGuestSetup({ isAdmin: true, concierge: CONCIERGE, trust: TRUST }).value;
  const overview = renderGuestOverview({ isAdmin: true, concierge: CONCIERGE, trust: TRUST }).value;
  const shown = { "concierge-title": "data-concierge-overview", "security-levels-title": 'id="security-levels-title"' };
  const own = cards(setup).filter((id) => !id.startsWith("guest-"));
  assert.deepEqual(own.filter((id) => !(id in shown)), [], "decide what the Overview shows of it");
  for (const id of own) {
    assert.ok(overview.includes(shown[id]), id);
  }
});

test("a Place's Setup: every card is on the Overview", () => {
  const shown = {
    "interaction-title": 'id="overview-interaction-title"',
    "environment-title": 'id="overview-environment-title"',
    "vocabulary-title": 'id="overview-vocabulary-title"',
    "security-levels-title": 'id="security-levels-title"',
    "postures-title": 'id="overview-status-title"', // the current posture is in Room Status
  };
  const place = READY({
    kind: "area", area_id: "den", area: { area_id: "den", name: "Den", icon: null, floor: null }, name: "Den", stale: false, merged: null,
    room: { configured: true, readable: true, functions: {}, references: [] }, commissioning: { vocabulary: 1, resources: 1, missing: 0 }, current: {},
    interaction: {}, environment: { mode: "native", can_change: true, purposes: { temperature: { selected: null, count: 0, candidates: [], native: null }, humidity: { selected: null, count: 0, candidates: [], native: null } }, others: {} }, vocabulary: [], capability_ids: [], capabilities: {}, posture: null,
  });
  const setup = renderPlaceFoundation(place, { isAdmin: true, form: null, trust: TRUST }).value;
  const overview = renderPlaceOverview(place, { isAdmin: true, setupPath: "/htbw/places/den/setup", overview: OVERVIEW, live: LIVE, trust: TRUST }).value;
  assert.ok(cards(setup).length > 2);
  for (const id of cards(setup)) {
    assert.ok(id in shown, `${id}: decide what the Overview shows of it`);
    assert.ok(overview.includes(shown[id]), id);
  }
});
