// Home Assistant's own Assist, opened from BehavesWell's top bar (DL-286).
//
// An Owner-approved Native-First exception (DL-175), for this one use: the event below is how
// Home Assistant's dashboard buttons ask for their documented "assist" action, but the event is
// not documented for custom pages. If Home Assistant stops answering it, only this button stops
// working. BehavesWell never builds an Assist window of its own.

import { STRINGS } from "./strings.js";
import { html } from "./html.js";
import { mdiIcon } from "./combobox.js";

export function hasAssist(hass) {
  return Boolean(hass?.config?.components?.includes("conversation"));
}

export function assistButton() {
  return html`<button type="button" class="assist-button" data-action="open-assist" aria-label="${STRINGS.openAssist}" title="${STRINGS.assist}">${mdiIcon("comment-processing-outline", 24)}</button>`;
}

export function openAssist(element) {
  element.dispatchEvent(
    new CustomEvent("hass-action", {
      bubbles: true,
      composed: true,
      detail: { config: { tap_action: { action: "assist" } }, action: "tap" },
    }),
  );
}
