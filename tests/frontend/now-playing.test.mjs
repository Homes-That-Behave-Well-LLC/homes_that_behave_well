import assert from "node:assert/strict";
import { test } from "node:test";

import { renderEntireHomeOverview } from "../../custom_components/htbw/frontend/entire-home.js";
import { homeMusicCard, nowPlayingCard } from "../../custom_components/htbw/frontend/now-playing.js";

const text = (content) => String(content.value ?? content);
const ROW = (extra = {}) => ({ place_id: "den", name: "Den <b>", title: "Hello <i>", artist: "Adele", paused: false, source: null, volume: 26, speakers: ["Den Speaker"], ...extra });

test("without music neither card is there (DL-317)", () => {
  for (const view of [null, {}, { access: "unavailable" }, { playing: [] }]) {
    assert.equal(text(nowPlayingCard(view)), "");
    assert.equal(text(homeMusicCard(view)), "");
  }
});

test("a Place says the song, its speaker and the volume now", () => {
  const card = text(nowPlayingCard({ playing: [ROW()] }));
  assert.match(card, /data-now-playing="playing">Hello &lt;i&gt; by Adele</);
  assert.match(card, /Speaker<[^]*Den Speaker[^]*Volume now<[^]*26/);
  assert.ok(!/From<|follow/i.test(card));
});

test("paused, from another app, several speakers, and a speaker that doesn't say", () => {
  const card = text(nowPlayingCard({ playing: [ROW({ paused: true, source: "AirPlay", artist: null, volume: null, speakers: ["A", "B"] })] }));
  assert.match(card, /data-now-playing="paused">Hello &lt;i&gt; \(paused\)</);
  assert.match(card, /From<[^]*AirPlay[^]*Speakers<[^]*A, B/);
  assert.ok(!card.includes("Volume now"));
  assert.match(text(nowPlayingCard({ playing: [ROW({ title: null, speakers: [] })] })), /doesn&#39;t say what/);
});

test("Entire Home lists each Place with music, and the section goes with it", () => {
  const view = { playing: [ROW(), ROW({ place_id: "study", name: "Study", title: "Skyfall", artist: null })] };
  const card = text(homeMusicCard(view));
  assert.match(card, /<a href="\/htbw\/places\/den" data-nav>Den &lt;b&gt;<\/a>[^]*data-home-music="study">Skyfall</);
  const page = (presence) => text(renderEntireHomeOverview({ setupPath: "/s", overview: { view: { items: [] }, events: {} }, presence }));
  assert.match(page(view), /data-framework-section="truth"[^]*Music in the home/);
  assert.ok(!page({ playing: [] }).includes('data-framework-section="truth"'));
});
