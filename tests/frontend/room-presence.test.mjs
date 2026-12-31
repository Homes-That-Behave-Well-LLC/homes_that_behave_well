// Where a Person probably is, and who it probably was there (DL-280).
import assert from "node:assert/strict";
import { test } from "node:test";

import { placePresenceRow, roomPresenceCard } from "../../custom_components/htbw/frontend/room-presence.js";

const TOM = { name: "Alex <b>", is_self: true };
const tracker = (name, room, extra = {}) => ({ name, room, remembered: false, switching: false, reliability: "high", ...extra });
const VIEW = (extra = {}) => ({
  access: "open",
  rooms: ["Den"],
  band: "high",
  detected: "someone",
  others: { names: [], unnamed: false },
  trackers: [tracker("Watch", "Den"), tracker("Phone", "Den")],
  ...extra,
});
const text = (person, view) => String(roomPresenceCard(person, view).value ?? roomPresenceCard(person, view));

test("one room: the level, each device, the sensors and who it probably was", () => {
  const card = text(TOM, VIEW());
  assert.match(card, /data-room-presence="high">Probably Den \(High\)</);
  assert.match(card, /<li>Watch: Den<\/li><li>Phone: Den<\/li>/);
  assert.match(card, /Somebody is detected there/);
  assert.match(card, /If something happened in Den now/);
  assert.match(card, /It was probably you \(High\)/);
  assert.match(card, /tells whose voice request it is, never surer than Moderate/);
  assert.ok(!/\d\s*%/.test(card), "never a percentage");
});

test("more than one person there: nobody is picked, and one not to be named isn't", () => {
  assert.match(text(TOM, VIEW({ others: { names: ["Sam"], unnamed: false } })), /could have been you or Sam\. The evidence can&#39;t tell which/);
  assert.match(text(TOM, VIEW({ others: { names: ["Sam"], unnamed: true } })), /could have been you, Sam or somebody else/);
  const other = text({ name: "Alex <b>", is_self: false }, VIEW());
  assert.match(other, /Where Alex &lt;b&gt; probably is/);
  assert.match(other, /probably Alex &lt;b&gt; \(High\)/);
});

test("what lowers it is said beside each device", () => {
  const card = text(TOM, VIEW({ band: "low", detected: "nobody", trackers: [tracker("Watch", "Den", { remembered: true }), tracker("Phone", "Kitchen", { switching: true }), tracker("Tag", null)] }));
  assert.match(card, /Watch: Den, until a moment ago</);
  assert.match(card, /Phone: Kitchen\. This disagrees, so it lowers the level\. It keeps switching rooms/);
  assert.match(card, /Tag: No room reported right now/);
  assert.match(card, /a device may have been left behind/);
});

test("unclear, not known and unreadable are each said; private and unused show nothing", () => {
  const unclear = text(TOM, VIEW({ rooms: ["Den", "Kitchen"], others: null, detected: null }));
  assert.match(unclear, /Can&#39;t tell between Den and Kitchen/);
  assert.ok(!unclear.includes("data-room-who"));
  assert.match(text(TOM, VIEW({ rooms: [], band: null, others: null, detected: null })), /data-room-presence="unknown">Not known/);
  assert.match(text(TOM, { access: "unavailable" }), /can&#39;t be worked out right now/);
  assert.match(text(TOM, VIEW({ detected: null })), /None set up for this room/);
  for (const nothing of [null, { access: "private" }, VIEW({ trackers: [] })]) {
    assert.equal(roomPresenceCard(TOM, nothing), "");
  }
});

test("a Place shows who is probably there, each device's room and who reported it (DL-281)", () => {
  const row = (view) => String(placePresenceRow(view).value ?? placePresenceRow(view));
  assert.equal(row(null), "");
  assert.equal(row({ access: "none" }), "");
  assert.match(row({ access: "unavailable" }), /can&#39;t be worked out/);
  assert.match(row({ access: "open", people: [], unnamed: false }), /Nobody known right now/);
  const watch = { name: "Watch <b>", room: "Den", here: true, remembered: false, switching: false, source: "Bermuda BLE Trilateration" };
  const phone = { name: "Phone", room: "Closet", here: false, remembered: false, switching: false, source: null };
  const people = [{ name: "Sam", is_self: true, band: "low", elsewhere: [], trackers: [watch, phone] }, { name: "Robin <i>", is_self: false, band: "moderate", elsewhere: [], trackers: [] }];
  const shown = row({ access: "open", unnamed: true, people });
  assert.match(shown, /You \(Low\)/);
  assert.match(shown, /Watch &lt;b&gt;: Den \(from Bermuda BLE Trilateration\)</);
  assert.match(shown, /Phone: Closet\. This disagrees, so it lowers the level</);
  assert.match(shown, /Robin &lt;i&gt; \(Moderate\)/);
  assert.match(shown, /Somebody else may be here/);
});

test("a device left here names no one here; two equal rooms say so (DL-284)", () => {
  const row = (person) => String(placePresenceRow({ access: "open", people: [person], unnamed: false }).value);
  const at = (name, room, here) => ({ name, room, here, remembered: false, switching: false, source: null });
  const trackers = [at("Phone <b>", "Den", true), at("Watch", "Study", false)];
  const left = row({ name: "Sam", is_self: true, band: null, elsewhere: ["Study"], trackers });
  assert.match(left, /data-place-person="elsewhere"><span class="setup-value">Phone &lt;b&gt; is here, but you&#39;re probably in Study<\/span>/);
  assert.ok(!left.includes("disagrees") && !left.includes("You ("));
  assert.match(row({ name: "Sam", is_self: false, band: null, elsewhere: ["Study"], trackers }), /is here, but Sam is probably in Study/);
  assert.match(row({ name: "Sam", is_self: true, band: "low", elsewhere: ["Study"], trackers }), /<strong class="setup-value">You may be here or in Study \(Low\)<\/strong>/);
});
