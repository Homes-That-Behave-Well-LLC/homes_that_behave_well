// What plays now, under Truth, only while there is music (DL-317). Pure functions from the
// backend's view to escaped markup. It sends only the Places this account may ask about, and never
// whom music follows, because that would tell where somebody is.

import { html } from "./html.js";
import { overviewCard, placePath, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.nowPlaying;

function songText(row) {
  const song = row.title ? (row.artist ? T.by(row.title, row.artist) : row.title) : T.unknown;
  return row.paused ? T.paused(song) : song;
}

// A Place's own: the song, where it comes from when that isn't Music Assistant, and on what.
export function nowPlayingCard(view) {
  const row = view?.playing?.[0];
  if (!row) {
    return "";
  }
  const value = (text) => html`<span class="setup-value">${text}</span>`;
  const rows = [
    statusRow(T.music, html`<span class="setup-value" data-now-playing="${row.paused ? "paused" : "playing"}">${songText(row)}</span>`),
    row.source ? statusRow(T.source, value(row.source)) : "",
    row.speakers.length ? statusRow(row.speakers.length > 1 ? T.speakers : T.speaker, value(row.speakers.join(", "))) : "",
    row.volume === null ? "" : statusRow(T.volume, value(STRINGS.overview.volumes.percent(row.volume))),
  ];
  return overviewCard("now-playing-title", T.title, "", html`<dl class="setup-rows">${rows}</dl>`);
}

// Entire Home's: a line for each Place with music.
export function homeMusicCard(view) {
  const rows = view?.playing ?? [];
  if (!rows.length) {
    return "";
  }
  const line = (row) => statusRow(html`<a href="${placePath(row.place_id)}" data-nav>${row.name}</a>`, html`<span class="setup-value" data-home-music="${row.place_id}">${songText(row)}</span>`);
  return overviewCard("home-music-title", T.homeTitle, "", html`<dl class="setup-rows">${rows.map(line)}</dl>`);
}
