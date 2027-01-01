// Activity & Evidence, the Overview's supporting column (DL-278; WP-30B). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { SHOWN_FIRST, activityColumn, activityDetails } from "../../custom_components/htbw/frontend/activity.js";
import { DETAILS_STYLE, renderDetails } from "../../custom_components/htbw/frontend/details-dialog.js";
import { renderEntireHomeOverview } from "../../custom_components/htbw/frontend/entire-home.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";

const live = { hass: { language: "en-US", locale: { language: "en-US", time_format: "12", time_zone: "server" }, config: { time_zone: "America/Chicago" } } };
const item = (kind, extra = {}) => ({ at: "2026-01-02T18:30:00+00:00", kind, name: null, capabilities: [], basis: null, actor: { who: "you", name: null }, ...extra });
const column = (activity) => String(activityColumn({ view: { items: [], activity } }, live));

test("there is no column without anything to show, and unreadable is said (BW-REQ-2532)", () => {
  for (const activity of [undefined, null, { items: [], more: false }]) {
    assert.equal(column(activity), "");
  }
  assert.equal(String(activityColumn(null, live)), "");
  assert.match(column({ items: null, more: false }), /data-activity-unavailable>What was changed can&#39;t be read/);
});

test("each change says what, when and by whom, escaped", () => {
  const text = column({
    items: [
      item("connected", { name: "Work <b>", capabilities: ["calendar"] }),
      item("posture", { name: "Night", actor: { who: "someone", name: null } }),
      item("caretaker_assigned", { name: "Sam", actor: { who: "person", name: "Sam <i>" } }),
      item("disconnected", { name: "Mail", capabilities: ["mail"], basis: "capability_moved", actor: { who: "automatic", name: null } }),
      item("new_kind", { actor: { who: "new", name: null } }),
    ],
    more: false,
  });
  assert.match(text, /<aside class="overview-side" aria-labelledby="overview-activity-title">/);
  assert.match(text, /Work &lt;b&gt; connected \(Calendar\)/);
  assert.match(text, /<time datetime="2026-01-02T18:30:00\+00:00">Fri, Jan 2, 2026, 12:30\sPM<\/time> · by you/);
  assert.match(text, /Room Posture set to Night[^]*by somebody else/);
  assert.match(text, /by Sam &lt;i&gt;/);
  assert.match(text, /It now belongs somewhere else\.[^]*automatically/);
  assert.match(text, /Something was changed[^]*no longer in Home Assistant/);
});

test("many capabilities set together are counted, a few are named", () => {
  const kinds = STRINGS.activity.kinds;
  assert.equal(kinds.permissions(null, ["A", "B"]), "Permissions changed for A, B");
  assert.equal(kinds.permissions(null, ["A", "B", "C", "D"]), "Permissions set for 4 capabilities");
  assert.equal(kinds.confirm(null, ["A"]), "Confirm who is asking changed for A");
  assert.equal(kinds.confirm(null, ["A", "B", "C", "D"]), "Confirm who is asking changed for 4 capabilities");
  for (const words of Object.values(kinds)) {
    assert.doesNotMatch(words(null, ["Kind"]).concat(words("Name", ["Kind"])), /undefined/);
  }
});

test("older changes are folded, and a limit is said", () => {
  const items = Array.from({ length: SHOWN_FIRST + 2 }, () => item("person_setup"));
  const text = column({ items, more: true });
  assert.match(text, /<details class="activity-older"><summary>Show 2 older changes<\/summary>/);
  assert.match(text, new RegExp(`Only the latest ${items.length} are shown`));
});

const change = (field, before, after, more = {}) => ({ field, name: null, item: null, before, after, ...more });
const details = (entry) => activityDetails(entry, {}, live.hass);

test("an item is a button that opens the details popup (BW-REQ-2537)", () => {
  const text = column({ items: [item("saved", { changes: [change("minor", false, true)] }), item("posture", { name: "Night" })], more: false });
  assert.match(text, /<button type="button" class="activity-open" data-action="activity-details" data-index="0" aria-haspopup="dialog">Setup changed: Minor<\/button>/);
  assert.match(text, /data-index="1"[^>]*>Room Posture set to Night/);
});

test("the popup says what started it, who, and only what is different, in words (BW-REQ-2537)", () => {
  const shown = details(
    item("saved", {
      with: "browser",
      changes: [
        change("vocabulary_name", "Humiditiy", "Humidity", { name: "Humidity", item: "humidity" }),
        change("vocabulary", null, ["Lamp A", "Lamp B"], { name: "Lamps", item: "lighting" }),
        change("interaction", ["Speaker"], null, { item: "voice_input" }),
        change("interaction_default", null, "Speaker", { item: "music" }),
        change("room_postures", false, true),
        change("belongs_to", "person", "home", { item: "calendar" }),
        change("persona", "suggested", "own", { name: "Guest" }),
        change("levels_view", null, "very_high+approval", { name: "Mail" }),
        change("confirm_view", "off", "on", { item: "calendar" }),
        change("permissions_control", ["Household"], [], { item: "calendar" }),
        change("new_field", "a", "b", { item: "new_item" }),
      ],
    }),
  );
  assert.equal(shown.title, "Setup changed: Humidity, Lamps and 7 more", "by what it is called");
  assert.deepEqual(shown.parts, [{ title: "What started it", text: "You saved this in Setup, in a web browser." }]);
  assert.match(shown.when, /Jan 2, 2026, 12:30/);
  assert.deepEqual(shown.changes.map((c) => [c.label, c.before, c.after]), [
    ["Humidity: What you call it", "Humiditiy", "Humidity"],
    ["Lamps (Lighting): Devices and services", "Nothing", "Lamp A, Lamp B"],
    ["Voice input: Devices used", "Speaker", "Nothing"],
    ["Play Media: Default device", "Nothing", "Speaker"],
    ["Uses Room Postures", "Off", "On"],
    ["Calendar: Belongs to", "Person", "Entire Home"],
    ["Guest: Persona", "Suggested words", "Own words"],
    ["Mail: How sure to be, to view", "Not chosen", "Very high, with 2nd approval"],
    ["Calendar: Confirm who is asking, to view", "No", "Yes"],
    ["Calendar: Can control", "Household", "No role"],
    ["New item: New field", "a", "b"],
  ]);
});

test("a person's sign-in names them; a shared account and a gap are said as such (BW-REQ-2538)", () => {
  const started = (actor, more = {}) => details(item("saved", { actor, ...more })).parts[0].text;
  assert.equal(started({ who: "person", name: "Sam" }, { with: "apple_app" }), "Sam saved this in Setup, in the Home Assistant app on an Apple device.");
  const kiosk = started({ who: "account", name: "Synthetic Kiosk" }, { with: "browser" });
  assert.match(kiosk, /^Someone using Synthetic Kiosk saved this in Setup, in a web browser\. That account isn't linked to a person/);
  assert.match(column({ items: [item("saved", { actor: { who: "account", name: "Synthetic Kiosk" } })], more: false }), /by someone using Synthetic Kiosk/);
  assert.match(started({ who: "repairs", name: null }), /Repairs, which doesn't say who/);
  assert.match(started({ who: "automatic", name: null }), /automatically/);
  assert.match(started({ who: "unknown", name: null }), /no longer in Home Assistant/);
  const posture = details(item("posture", { name: "Night", actor: { who: "someone", name: null }, with: "browser" }));
  assert.match(posture.parts[0].text, /^Somebody else chose this on the Overview\. Who isn't shown/, "nor what with");
  const caretaker = details(item("consent_granted", { basis: "caretaker" }));
  assert.deepEqual(caretaker.parts[1], { title: "Why", text: "A caretaker did this." });
  assert.equal(caretaker.note, "");
  assert.match(details(item("role_changed", { name: "Guest" })).note, /wasn't recorded/);
});

test("a volume says which, from what to what, and whether it was learned (BW-REQ-2614, BW-REQ-2615)", () => {
  const set = details(item("volume", { name: "duck", changes: [change("volume_duck", 50, 60)] }));
  assert.match(set.title, /Duck/);
  assert.deepEqual(set.changes.map((c) => [c.label, c.before, c.after]), [["Duck", "50%", "60%"]]);
  const learned = details(item("volume", { name: "resume", basis: "volume_held", actor: { who: "automatic", name: null }, changes: [change("volume_resume", null, 35)] }));
  assert.match(JSON.stringify(learned), /stayed at this level while something played, so it was learned/);
  assert.deepEqual(learned.changes.map((c) => [c.before, c.after]), [["Not set", "35%"]]);
});

test("every kind and field has words", () => {
  const { fields, nothing, kinds } = STRINGS.activity;
  for (const field of Object.keys(nothing).filter((f) => f !== "other")) {
    assert.ok(fields[field], field);
  }
  for (const kind of Object.keys(kinds)) {
    assert.doesNotMatch(JSON.stringify(details(item(kind, { name: "N", capabilities: ["calendar"] }))), /undefined|null/);
  }
  assert.equal(details(item("saved", { changes: ["minor", "voice", "persona", "role"].map((f) => change(f, null, null)) })).title, "Setup changed: Minor, Preferred voice and 2 more");
});

test("the popup is labelled, escaped, closable, and a sheet on a small screen (BW-REQ-2537)", () => {
  const text = String(renderDetails({ title: "<b>", when: "now", parts: [{ title: "Why", text: "<i>" }], changes: [{ label: "L<", before: "B<", after: "A<" }], note: "" }));
  assert.match(text, /<h2 id="details-title"[^>]*>&lt;b&gt;<\/h2><button type="button" class="icon-button" data-details-close aria-label="Close"/);
  assert.match(text, /<h3>Why<\/h3><p>&lt;i&gt;<\/p>/);
  assert.match(text, /<th scope="row">L&lt;<\/th><td data-label="Before">B&lt;<\/td><td data-label="After">A&lt;<\/td>/);
  assert.doesNotMatch(String(renderDetails({ title: "T", when: "now" })), /<table|<section/);
  assert.match(DETAILS_STYLE, /@media \(max-width: 870px\), \(max-height: 500px\)/);
  assert.match(DETAILS_STYLE, /prefers-reduced-motion: no-preference/);
});

test("it stands beside the sections, never inside one", () => {
  const text = String(renderEntireHomeOverview({ isAdmin: true, setupPath: "/s", overview: { view: { items: [], activity: { items: [item("home_setup")], more: false } }, events: {} }, live }));
  assert.match(text, /<\/div><aside class="overview-side"[^]*<\/aside><\/div><\/section>$/);
});

const asked = (kind, more = {}, request = {}) =>
  item(kind, { changes: [], ...more, request: { place: "Den", voice: true, asked_in: "Den", known: null, ...request } });

test("music asked for says what, where, and how the home knew who it was (DL-307; BW-REQ-2649)", () => {
  const known = (more) => ({ known: { how: null, why: null, band: null, match: null, devices: false, ...more } });
  const moved = details(asked("music_moved", { name: "Song", changes: [change("music_place", "Den", "Study")] }, known({ how: "evidence", band: "high", match: "very_high", devices: true })));
  const along = asked("music_moved", { changes: [change("music_place", "Den", "Study")] }, known({ how: "signed_in" }));
  const follows = "The request was for the music to follow from room to room.";
  const followed = details({ ...along, request: { ...along.request, followed: true } }); // DL-312
  assert.ok(followed.parts[0].text.includes(follows));
  assert.equal(followed.title, "The music followed from Den to Study");
  assert.equal(details(asked("music_follow", {}, known({ how: "signed_in" }))).title, "Asked for the music in Den to follow");
  assert.equal(details(asked("music_stay", {}, known({ how: "signed_in" }))).title, "Asked for the music to stay in Den");
  assert.ok(!details(along).parts[0].text.includes(follows));
  assert.equal(moved.title, "Moved the music from Den to Study");
  assert.deepEqual(moved.parts, [
    { title: "What started it", text: "You asked for this by voice in Den." },
    { title: "Music", text: "Song" },
    { title: "How it knew who asked", text: "Voice match: Very high. One of your devices was in the room. Together that made it High." },
  ]);
  assert.deepEqual(moved.changes, [{ label: "Room", before: "Den", after: "Study" }]);
  const pin = details(asked("music_started", { name: "Jazz" }, { voice: false, asked_in: null, ...known({ how: "pin" }) }));
  assert.equal(pin.title, "Started Jazz in Den");
  assert.deepEqual(pin.parts, [{ title: "What started it", text: "You asked for this in Assist." }, { title: "How it knew who asked", text: "A PIN was entered." }]);
  const guest = details(asked("music_stopped", { actor: { who: "guest", name: null } }, known({ why: "not_sure", match: "low", devices: true })));
  assert.deepEqual(guest.parts, [
    { title: "What started it", text: "Guest, or someone who wasn't identified, asked for this by voice in Den." },
    { title: "Why it didn't know who asked", text: "It wasn't sure enough. Voice match: Low. A device of whoever it sounded most like was in the room." },
  ]);
  // Where it came from, where that is known (DL-309; BW-REQ-2659).
  const from = (request) => details(asked("music_started", {}, request)).parts[0].text;
  assert.equal(from({ device: "Office Voice" }), "You asked for this by voice in Den, on Office Voice.");
  assert.equal(from({ asked_in: null, device: "Office Voice" }), "You asked for this by voice, on Office Voice.");
  assert.equal(from({ voice: false, with: "apple_app" }), "You asked for this in Assist, in the Home Assistant app on an Apple device.");
  assert.equal(from({ voice: false, with: "browser", account: "Den Kiosk" }), "You asked for this in Assist, in a web browser. The screen was signed in as Den Kiosk.");
  const hidden = details(asked("music_paused", { actor: { who: "someone", name: null } }, { asked_in: null }));
  assert.deepEqual(hidden.parts, [{ title: "What started it", text: "Somebody asked for this by voice. Who is shown only to people in the household." }]);
  assert.equal(details(asked("music_resumed", { actor: { who: "person", name: "Sam" } })).parts[0].text, "Sam asked for this by voice in Den.");
  const cared = details(asked("music_resumed", { actor: { who: "person", name: "Sam" } }, known({ how: "evidence", band: "high", match: "high", devices: true })));
  assert.match(cared.parts.at(-1).text, /One of their devices was in the room/);
  assert.equal(details(asked("music_new")).title, "Something was changed");
});

test("requests and changes can be shown apart, and Guest's are counted (DL-307; BW-REQ-2652)", () => {
  const items = [asked("music_started", { name: "Jazz" }), item("person_setup")];
  const shown = (filter, activity = { items, more: false }) => String(activityColumn({ filter, view: { items: [], activity } }, live));
  assert.match(shown(undefined), /data-filter="all" aria-pressed="true"/);
  assert.match(shown("requests"), /data-index="0"/);
  assert.doesNotMatch(shown("requests"), /data-index="1"/);
  assert.match(shown("changes"), /data-index="1"/, "an item keeps its own place in the list");
  assert.doesNotMatch(shown("changes"), /data-index="0"/);
  assert.doesNotMatch(shown("requests", { items: [item("person_setup")], more: false }), /data-filter/, "nothing to choose between");
  assert.match(shown("requests", { items: [item("person_setup")], more: false }), /data-index="0"/);
  const counted = { items: [], more: false, identified: { requests: 60, unidentified: 12 } };
  assert.match(shown("all", counted), /data-activity-identified>12 of 60 music requests in the last 10 days weren&#39;t identified\./);
  assert.equal(shown("all", { ...counted, identified: { requests: 0, unidentified: 0 } }), "");
});
