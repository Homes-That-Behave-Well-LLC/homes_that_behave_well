// A Person's PIN for shared screens (WP-60; DL-287). Pure functions from the backend's view to
// escaped markup. The PIN is never sent back by the backend, so what is typed here is all this
// page ever knows of it, and only until it is saved or the page is left.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.people.assistPin;

export function pinReady(draft) {
  return /^[0-9]{4,8}$/.test(draft?.pin ?? "") && draft.pin === draft.again;
}

// ``state``: { pending, error, saved, draft: { pin, again } } for this Person's page.
export function assistPinCard(person, state = null) {
  const view = person.assist_pin;
  if (!view) {
    return "";
  }
  const title = "assist-pin-title";
  if (!view.available) {
    return overviewCard(title, T.title, T.intro, html`<p class="notice">${T.unavailable}</p>`);
  }
  const { pending = false, error = null, saved = null, draft = {} } = state ?? {};
  const off = pending ? html` disabled` : "";
  const field = (key, label) =>
    html`<div class="field-row"><label for="assist-pin-${key}">${label}</label><input type="password" inputmode="numeric" pattern="[0-9]*" maxlength="8" autocomplete="off" id="assist-pin-${key}" class="care-select" data-assist-pin="${key}" value="${draft[key] ?? ""}" aria-describedby="assist-pin-help"${off}></div>`;
  const ready = pinReady(draft);
  const form = view.can_set
    ? html`${field("pin", view.set ? T.newPin : T.pin)}${field("again", T.again)}<p class="subject-meta" id="assist-pin-help">${T.help}</p>`
    : html`<p class="subject-meta" data-assist-pin-theirs>${T.theirs(person.name)}</p>`;
  const save = view.can_set
    ? html`<button type="button" class="${ready ? "button accent" : "button outlined"}" data-action="assist-pin-save"${pending || !ready ? html` disabled` : ""}>${T.save}</button> `
    : "";
  const remove = view.can_remove ? html`<button type="button" class="button outlined" data-action="assist-pin-remove"${off}>${T.remove}</button>` : "";
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" data-assist-pin-error>${T.errors[error] ?? T.errors.unknown}</p>`
    : pending
      ? html`<p class="subject-meta" role="status">${T.working}</p>`
      : saved
        ? html`<p class="success" role="status" data-assist-pin-saved>${saved === "removed" ? T.removed : T.saved}</p>`
        : "";
  return overviewCard(
    title,
    T.title,
    T.intro,
    html`<p data-assist-pin-set="${view.set ? "yes" : "no"}">${view.set ? T.isSet : T.notSet}</p>${form}${outcome}${save || remove ? html`<p class="care-actions">${save}${remove}</p>` : ""}`,
  );
}
