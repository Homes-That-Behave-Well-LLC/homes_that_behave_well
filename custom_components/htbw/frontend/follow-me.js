// Music that follows a Person, on their own Overview under Continuity while it is on (DL-315).
// Pure functions from the backend's view to escaped markup. The backend sends ``follow`` only to
// the Person themselves. Where their devices are is said under Identity, not again here.

import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.people.following;

// ``change`` is a Stop following made here: ``pending``, ``error`` or ``done`` with where it stays.
export function followingCard(view, change = null) {
  const follow = view?.follow ?? null;
  if (!follow) {
    return change?.done
      ? overviewCard("following-title", T.title, "", html`<p class="success" role="status" tabindex="-1" data-following-stopped>${change.staysIn ? T.stays(change.staysIn) : T.stopped}</p>`)
      : "";
  }
  const row = follow.to ? statusRow(follow.state === "busy" || follow.state === "stays" ? T.noMove : T.move, html`<span class="setup-value" role="status" data-following-move="${follow.state}">${T.moves[follow.state](follow.to)}</span>`) : "";
  const feedback = change?.error ? html`<p class="error" role="alert" tabindex="-1" data-following-error>${T.failed}</p>` : "";
  const now = follow.in ? (follow.state === "paused" ? T.paused(follow.in) : T.playing(follow.in)) : T.on;
  return overviewCard(
    "following-title",
    T.title,
    "",
    html`<dl class="setup-rows">${statusRow(T.label, html`<span class="setup-value" data-following="${follow.state}">${now}</span>`)}${row}</dl>${feedback}<p class="care-actions"><button type="button" class="button outlined" data-action="follow-stop"${change?.pending ? html` disabled` : ""}>${change?.pending ? T.stopping : T.stop}</button></p>`,
  );
}
