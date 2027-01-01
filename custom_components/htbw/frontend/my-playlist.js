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

// Only what differs from what is saved: { uri, talk }.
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
  return changes;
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
    html`<div class="field-row"><label for="my-playlist">${words.label}</label><select id="my-playlist" class="care-select" data-my-playlist aria-describedby="my-playlist-help"${pending ? html` disabled` : ""}><option value=""${value ? "" : html` selected`}>${T.notChosen}</option>${options}</select></div><p class="subject-meta" id="my-playlist-help">${words.help}</p>${note ? html`<p class="notice" data-playlist-note>${note}</p>` : ""}${talkChoices(state, pending, words.talk)}${outcome}<p class="care-actions"><button type="button" class="button accent" data-action="playlist-save"${idle}>${T.save}</button> <button type="button" class="button plain" data-action="playlist-cancel"${idle}>${T.cancel}</button></p>`,
  );
}

// The same on the Overview: only once one is chosen.
export function playlistOverview(state, link = "", { guest = false } = {}) {
  const held = state?.view?.offered ? state.view.playlist : null;
  return held
    ? overviewCard("my-playlist-overview-title", T.overviewTitle, "", html`<dl class="setup-rows">${statusRow(wordsFor(guest).label, html`<span class="setup-value" data-playlist-name>${held.name}</span>`)}</dl>`, link)
    : "";
}
