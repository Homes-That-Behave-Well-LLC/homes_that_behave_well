// A Person's own playlist, for "Play my playlist", and what is said when they ask for music
// (WP-60; DL-301, DL-302); and the same for Guest, whose playlist is the house playlist
// (DL-303). Pure functions from the
// backend's view and the unsaved choice to escaped markup. Shown only where the home uses Music
// & Audio, to whoever may change the page, which the backend decides.

import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.people.playlist;

// Guest's own words where they differ.
function wordsFor(guest) {
  return guest ? { ...T, ...T.guest, talk: { ...T.talk, ...T.guest.talk } } : T;
}

function chosen(state) {
  return state.draft?.uri ?? state.view.playlist?.uri ?? "";
}

function ticked(state, name) {
  return state.draft?.talk?.[name] ?? state.view.talk[name];
}

// Seconds before music that follows them comes along, by how sure it is where they are (DL-316).
const WAITS = ["high", "moderate", "low"];
function waits(state) {
  return { ...state.view.follow_after, ...state.draft?.follow_after };
}

// Only what differs from what is saved: { uri, talk, follow_after, share_taste }.
export function playlistChanges(state) {
  const changes = {};
  if (!state?.view?.offered) {
    return changes;
  }
  const { view } = state;
  if (chosen(state) !== (view.playlist?.uri ?? "")) {
    changes.uri = chosen(state) || null;
  }
  const names = Object.keys(view.talk);
  if (names.some((name) => ticked(state, name) !== view.talk[name])) {
    changes.talk = Object.fromEntries(names.map((name) => [name, ticked(state, name)]));
  }
  if (view.follow_choices && WAITS.some((name) => waits(state)[name] !== view.follow_after[name])) {
    changes.follow_after = waits(state);
  }
  if (typeof view.share_taste === "boolean" && shares(state) !== view.share_taste) {
    changes.share_taste = shares(state);
  }
  return changes;
}

function shares(state) {
  return state.draft?.share_taste ?? state.view.share_taste;
}

export function playlistDirty(state) {
  return Object.keys(playlistChanges(state)).length > 0;
}

// The last three are about what is said, so they wait for the first.
function talkChoices(state, pending, W) {
  const box = (name) => {
    const id = `music-talk-${name}`;
    const off = pending || (name !== "say" && !ticked(state, "say"));
    const help = W[name].help;
    return html`<label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-music-talk="${name}"${help ? html` aria-describedby="${id}-help"` : ""}${ticked(state, name) ? html` checked` : ""}${off ? html` disabled` : ""}> <span class="setup-value">${W[name].label}</span></label>${help ? html`<p class="subject-meta" id="${id}-help">${help}</p>` : ""}`;
  };
  return html`<div class="concierge-field" role="group" aria-label="${W.title}">${box("say")}<div class="music-talk-parts">${box("music")}${box("room")}${box("first")}</div></div>`;
}

function followChoice(state, pending) {
  const choices = state.view.follow_choices;
  if (!choices) {
    return "";
  }
  const W = T.follow;
  const now = waits(state);
  const row = (name) => html`<div class="field-row"><label for="music-follow-${name}">${W[name]}</label><select id="music-follow-${name}" class="care-select" data-music-follow="${name}" aria-describedby="music-follow-help"${pending ? html` disabled` : ""}>${choices.map((c) => html`<option value="${c}"${c === now[name] ? html` selected` : ""}>${W.seconds(c)}</option>`)}</select></div>`;
  return html`<div class="concierge-field" role="group" aria-labelledby="music-follow-title"><p class="setup-label" id="music-follow-title">${W.title}</p>${WAITS.map(row)}<p class="subject-meta" id="music-follow-help">${W.help}</p></div>`;
}

// Whether the AI source may know what they like when it picks music for them (DL-318).
function tasteChoice(state, pending) {
  if (typeof state.view.share_taste !== "boolean") {
    return "";
  }
  return html`<div class="concierge-field"><label class="care-permission" for="music-share-taste"><input type="checkbox" id="music-share-taste" data-music-share aria-describedby="music-share-taste-help"${shares(state) ? html` checked` : ""}${pending ? html` disabled` : ""}> <span class="setup-value">${T.taste.label}</span></label><p class="subject-meta" id="music-share-taste-help">${T.taste.help}</p></div>`;
}

// ``state``: { view, draft, pending, error, saved } for this Person's page, or Guest's.
export function playlistCard(state, { guest = false } = {}) {
  if (!state?.view?.offered) {
    return "";
  }
  const words = wordsFor(guest);
  const { view, pending = false, error = null, saved = false } = state;
  const held = view.playlist;
  const choices = view.choices ?? [];
  const value = chosen(state);
  // One that isn't in the list now (Music Assistant is off, or it is somebody's private one) stays.
  const missing = held && !choices.some((c) => c.uri === held.uri) ? [{ uri: held.uri, name: view.choices ? T.missing(held.name) : held.name }] : [];
  const options = [...missing, ...choices].map((c) => html`<option value="${c.uri}"${c.uri === value ? html` selected` : ""}>${c.name}</option>`);
  const note = view.choices === null ? T.unavailable : choices.length ? "" : T.none;
  const idle = pending || !playlistDirty(state) ? html` disabled` : "";
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-playlist-error>${T.errors[error] ?? T.errors.unknown}</p>`
    : pending
      ? html`<p class="subject-meta" role="status">${T.working}</p>`
      : saved
        ? html`<p class="success" role="status" tabindex="-1" data-playlist-saved>${T.saved}</p>`
        : "";
  return overviewCard(
    "my-playlist-title",
    words.title,
    words.intro,
    html`<div class="field-row"><label for="my-playlist">${words.label}</label><select id="my-playlist" class="care-select" data-my-playlist aria-describedby="my-playlist-help"${pending ? html` disabled` : ""}><option value=""${value ? "" : html` selected`}>${T.notChosen}</option>${options}</select></div><p class="subject-meta" id="my-playlist-help">${words.help}</p>${note ? html`<p class="notice" data-playlist-note>${note}</p>` : ""}${talkChoices(state, pending, words.talk)}${tasteChoice(state, pending)}${followChoice(state, pending)}${outcome}<p class="care-actions"><button type="button" class="button accent" data-action="playlist-save"${idle}>${T.save}</button> <button type="button" class="button plain" data-action="playlist-cancel"${idle}>${T.cancel}</button></p>`,
  );
}

// The same on the Overview: a playlist once one is chosen, and a Person's Follow Timing.
export function playlistOverview(state, link = "", { guest = false } = {}) {
  const view = state?.view?.offered ? state.view : null;
  const held = view?.playlist;
  const timed = view?.follow_choices;
  if (!held && !timed) {
    return "";
  }
  const W = T.follow;
  const name = html`<span class="setup-value" data-playlist-name>${held ? held.name : T.notChosen}</span>`;
  const timing = timed ? statusRow(W.title, html`<ul class="references plain">${WAITS.map((w) => html`<li data-follow-timing="${w}">${W[w]}: ${W.seconds(view.follow_after[w])}</li>`)}</ul>`) : "";
  return overviewCard("my-playlist-overview-title", T.overviewTitle, "", html`<dl class="setup-rows">${statusRow(wordsFor(guest).label, name)}${timing}</dl>`, link);
}
