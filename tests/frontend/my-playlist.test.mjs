// My playlist on a Person's page, and a Merged Place's speakers (DL-301).

import assert from "node:assert/strict";
import { test } from "node:test";

import { html } from "../../custom_components/htbw/frontend/html.js";
import { playlistCard, playlistChanges, playlistDirty, playlistOverview } from "../../custom_components/htbw/frontend/my-playlist.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";

const T = STRINGS.people.playlist;
const evening = { uri: "library://playlist/1", name: "Evening <b>" };
const calm = { uri: "library://playlist/2", name: "Calm" };
const talk = { say: true, music: true, room: true, first: false };
const view = (more = {}) => ({ offered: true, playlist: evening, choices: [calm, evening], talk, ...more });

test("nothing is shown where the home uses no music", () => {
  for (const state of [null, undefined, {}, { view: { offered: false } }]) {
    assert.equal(String(playlistCard(state)), "");
    assert.equal(String(playlistOverview(state)), "");
    assert.equal(playlistDirty(state), false);
  }
});

test("every playlist is a choice, escaped, with the saved one selected", () => {
  const card = String(playlistCard({ view: view() }));
  assert.match(card, /<option value="library:\/\/playlist\/1" selected>Evening &lt;b&gt;<\/option>/);
  assert.match(card, />Calm<\/option>/);
  assert.match(card, /<label for="my-playlist">/);
  assert.match(card, /data-action="playlist-save" disabled/);
  assert.match(String(playlistOverview({ view: view() })), /data-playlist-name>Evening &lt;b&gt;</);
});

test("Save is offered only for a change, and choosing none is one", () => {
  for (const draft of [calm.uri, ""]) {
    const state = { view: view(), draft: { uri: draft } };
    assert.equal(playlistDirty(state), true);
    assert.doesNotMatch(String(playlistCard(state)), /data-action="playlist-save" disabled/);
    assert.match(String(playlistCard({ ...state, pending: true })), /data-action="playlist-save" disabled/);
  }
  assert.equal(playlistDirty({ view: view(), draft: { uri: evening.uri } }), false);
  assert.equal(String(playlistOverview({ view: view({ playlist: null }) })), "");
});

test("a saved playlist stays when the list can't be read or no longer has it", () => {
  const off = String(playlistCard({ view: view({ choices: null }) }));
  assert.match(off, /data-playlist-note/);
  assert.match(off, / selected>Evening &lt;b&gt;</);
  const gone = String(playlistCard({ view: view({ choices: [calm] }) }));
  assert.match(gone, /value="library:\/\/playlist\/1" selected/);
  assert.match(String(playlistCard({ view: view({ playlist: null, choices: [] }) })), /data-playlist-note/);
});

test("what happened is said", () => {
  assert.match(String(playlistCard({ view: view(), error: "not_known" })), /role="alert"/);
  assert.ok(String(playlistCard({ view: view(), error: "not_known" })).includes(String(html`${T.errors.unknown}`)));
  assert.match(String(playlistCard({ view: view(), saved: true })), /data-playlist-saved/);
});

test("DL-302: what is said is chosen beside the playlist, and only changes are saved", () => {
  const tick = (card, name) => card.match(new RegExp(`<input [^>]*data-music-talk="${name}"[^>]*>`))[0];
  const card = String(playlistCard({ view: view() }));
  for (const name of Object.keys(talk)) {
    assert.match(card, new RegExp(`for="music-talk-${name}"`));
    assert.equal(/ checked/.test(tick(card, name)), talk[name], name);
    assert.doesNotMatch(tick(card, name), / disabled/);
  }
  const quiet = { view: view(), draft: { talk: { say: false } } };
  assert.deepEqual(playlistChanges(quiet), { talk: { ...talk, say: false } });
  const off = String(playlistCard(quiet));
  assert.doesNotMatch(tick(off, "say"), / disabled| checked/);
  for (const name of ["music", "room", "first"]) {
    assert.match(tick(off, name), / disabled/);
  }
  assert.match(tick(off, "music"), / checked/, "what was chosen is kept");
  assert.deepEqual(playlistChanges({ view: view(), draft: { talk: { say: true } } }), {});
  assert.deepEqual(playlistChanges({ view: view(), draft: { uri: "", talk: { first: true } } }), { uri: null, talk: { ...talk, first: true } });
});

test("DL-303: Guest's is the house playlist, in its own words", () => {
  const card = String(playlistCard({ view: view() }, { guest: true }));
  const G = T.guest;
  for (const words of [G.title, G.label, G.talk.say.label, T.talk.room.label]) {
    assert.ok(card.includes(String(html`${words}`)), words);
  }
  assert.ok(!card.includes(T.talk.say.label) && !card.includes(T.label));
  const overview = String(playlistOverview({ view: view() }, "", { guest: true }));
  assert.ok(overview.includes(G.label) && !overview.includes(T.label));
});

test("DL-316: how soon music follows is a choice for each level, shown on the Overview too, and never for Guest", () => {
  const follow = { follow_after: { high: 10, moderate: 60, low: 120 }, follow_choices: [10, 20, 60, 120] };
  const state = { view: view(follow) };
  const card = String(playlistCard(state));
  assert.match(card, /<label for="music-follow-high">[^]*?<option value="10" selected>10 seconds<\/option>/);
  assert.match(card, /<label for="music-follow-moderate">[^]*?<option value="60" selected>1 minute<[^]*?>2 minutes</);
  assert.deepEqual(playlistChanges({ ...state, draft: { follow_after: { moderate: 20 } } }), { follow_after: { high: 10, moderate: 20, low: 120 } });
  assert.deepEqual(playlistChanges({ ...state, draft: { follow_after: { moderate: 60 } } }), {});
  const overview = String(playlistOverview(state));
  assert.match(overview, /My playlist[^]*Follow Timing[^]*>High: 10 seconds<[^]*>Moderate: 1 minute<[^]*>Low: 2 minutes</);
  assert.match(String(playlistOverview({ view: view({ ...follow, playlist: null }) })), /data-playlist-name>Not chosen<[^]*Follow Timing/);
  for (const shown of [playlistCard, (s, o) => playlistOverview(s, "", o)]) {
    assert.doesNotMatch(String(shown({ view: view() }, { guest: true })), /Follow Timing/);
  }
});

test("DL-318: sharing what they like is theirs alone to choose", () => {
  assert.doesNotMatch(String(playlistCard({ view: view() })), /data-music-share/);
  const state = { view: view({ share_taste: false }) };
  assert.match(String(playlistCard(state)), /<input [^>]*data-music-share[^>]*>/);
  assert.doesNotMatch(String(playlistCard(state)).match(/<input [^>]*data-music-share[^>]*>/)[0], / checked/);
  assert.deepEqual(playlistChanges(state), {});
  const draft = { ...state, draft: { share_taste: true } };
  assert.deepEqual(playlistChanges(draft), { share_taste: true });
  assert.match(String(playlistCard(draft)).match(/<input [^>]*data-music-share[^>]*>/)[0], / checked/);
});
