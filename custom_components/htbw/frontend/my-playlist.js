// A Person's own playlist, for "Play my playlist" (WP-60; DL-301). Pure functions from the
// backend's view and the unsaved choice to escaped markup. Shown only where the home uses Music
// & Audio, to whoever may change the Person's page, which the backend decides.

import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.people.playlist;

function chosen(state) {
  return state.draft ?? state.view.playlist?.uri ?? "";
}

export function playlistDirty(state) {
  return Boolean(state?.view?.offered) && chosen(state) !== (state.view.playlist?.uri ?? "");
}

// ``state``: { view, draft, pending, error, saved } for this Person's page.
export function playlistCard(state) {
  if (!state?.view?.offered) {
    return "";
  }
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
    T.title,
    T.intro,
    html`<div class="field-row"><label for="my-playlist">${T.label}</label><select id="my-playlist" class="care-select" data-my-playlist aria-describedby="my-playlist-help"${pending ? html` disabled` : ""}><option value=""${value ? "" : html` selected`}>${T.notChosen}</option>${options}</select></div><p class="subject-meta" id="my-playlist-help">${T.help}</p>${note ? html`<p class="notice" data-playlist-note>${note}</p>` : ""}${outcome}<p class="care-actions"><button type="button" class="button accent" data-action="playlist-save"${idle}>${T.save}</button> <button type="button" class="button plain" data-action="playlist-cancel"${idle}>${T.cancel}</button></p>`,
  );
}

// The same on the Overview: only once one is chosen.
export function playlistOverview(state, link = "") {
  const held = state?.view?.offered ? state.view.playlist : null;
  return held
    ? overviewCard("my-playlist-overview-title", T.overviewTitle, "", html`<dl class="setup-rows">${statusRow(T.title, html`<span class="setup-value" data-playlist-name>${held.name}</span>`)}</dl>`, link)
    : "";
}
