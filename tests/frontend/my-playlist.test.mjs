// My playlist on a Person's page, and a Merged Place's speakers (DL-301).

import assert from "node:assert/strict";
import { test } from "node:test";

import { html } from "../../custom_components/htbw/frontend/html.js";
import { playlistCard, playlistDirty, playlistOverview } from "../../custom_components/htbw/frontend/my-playlist.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";

const T = STRINGS.people.playlist;
const evening = { uri: "library://playlist/1", name: "Evening <b>" };
const calm = { uri: "library://playlist/2", name: "Calm" };
const view = (more = {}) => ({ offered: true, playlist: evening, choices: [calm, evening], ...more });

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
    const state = { view: view(), draft };
    assert.equal(playlistDirty(state), true);
    assert.doesNotMatch(String(playlistCard(state)), /data-action="playlist-save" disabled/);
    assert.match(String(playlistCard({ ...state, pending: true })), /data-action="playlist-save" disabled/);
  }
  assert.equal(playlistDirty({ view: view(), draft: evening.uri }), false);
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
