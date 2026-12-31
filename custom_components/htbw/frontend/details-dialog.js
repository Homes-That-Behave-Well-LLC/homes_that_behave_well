// The BehavesWell details popup (DL-279; WP-30B): the one place a record is explained in full.
//
// It follows Home Assistant's adaptive dialog (contributors.home-assistant.io/design/components/
// adaptive-dialog/): centered on a large screen, a sheet from the bottom on a small one, with a
// title, a close button that is always there, and the theme's own colors. Home Assistant's own
// component isn't supported for custom panels, so this is the browser's native <dialog> shown
// with showModal(), as the Area and confirmation dialogs are: the page behind is inert, focus
// stays inside and Escape closes it. It only shows; it changes nothing, so selecting the page
// behind closes it too.
//
// What it shows is one shape for every explanation, in the order a household asks
// (docs/architecture/explainability.md, *The explanation standard*): what happened, what started
// it, who, why it was allowed, and what changed. A part with nothing known to say is left out by
// whoever builds the content; this file only draws it.

import { DIALOG_STYLE } from "./area-dialog-view.js";
import { mdiIcon } from "./combobox.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

export const DETAILS_DIALOG_TAG = "htbw-details-dialog";
const D = STRINGS.details;

// ``parts``: [{title, text}], paragraphs under their own heading. ``changes``: [{label, before,
// after}], or null when the record doesn't say.
export function renderDetails({ title, when, parts = [], changes = [], note = "" }) {
  const table = changes.length
    ? html`<section><h3 id="details-changes">${D.changed}</h3><table aria-labelledby="details-changes"><thead><tr><th scope="col">${D.what}</th><th scope="col">${D.before}</th><th scope="col">${D.after}</th></tr></thead><tbody>${changes.map(
        (c) => html`<tr><th scope="row">${c.label}</th><td data-label="${D.before}">${c.before}</td><td data-label="${D.after}">${c.after}</td></tr>`,
      )}</tbody></table></section>`
    : "";
  return html`<header class="dialog-header"><h2 id="details-title" class="dialog-title" tabindex="-1">${title}</h2><button type="button" class="icon-button" data-details-close aria-label="${D.close}" title="${D.close}">${mdiIcon("close", 24)}</button></header>
<div class="dialog-content"><p class="when">${when}</p>${parts.map((p) => html`<section><h3>${p.title}</h3><p>${p.text}</p></section>`)}${table}${note ? html`<p class="when">${note}</p>` : ""}</div>`;
}

export const DETAILS_STYLE = `${DIALOG_STYLE}
dialog { width: min(580px, calc(100vw - 32px)); }
.dialog-title:focus { outline: none; }
.dialog-header { align-items: flex-start; }
.dialog-title { padding-top: 8px; }
.dialog-header > .icon-button { width: 48px; height: 48px; }
.dialog-content { padding-bottom: 24px; }
.dialog-content p, .dialog-content h3 { margin: 0; overflow-wrap: anywhere; }
.dialog-content h3 { font-size: 14px; font-weight: 500; color: var(--secondary-text-color); margin-bottom: 4px; }
.when { color: var(--secondary-text-color); font-size: 14px; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
th, td { text-align: start; vertical-align: top; padding: 8px 8px 8px 0; border-top: 1px solid var(--divider-color); font-weight: 400; overflow-wrap: anywhere; }
thead th { border-top: 0; font-size: 12px; font-weight: 500; color: var(--secondary-text-color); }
@media (max-width: 870px), (max-height: 500px) {
  dialog { width: 100%; max-width: 100%; max-height: min(90vh, calc(100vh - 48px)); margin: auto 0 0; border-radius: var(--ha-border-radius-2xl, 20px) var(--ha-border-radius-2xl, 20px) 0 0; }
  .dialog-content { padding-bottom: calc(24px + env(safe-area-inset-bottom, 0px)); }
}
@media (max-width: 450px) {
  thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  tr { display: block; padding: 8px 0; border-top: 1px solid var(--divider-color); }
  tbody tr:first-child { border-top: 0; }
  th, td { display: block; border: 0; padding: 2px 0; }
  tbody th { font-weight: 500; }
  td::before { content: attr(data-label) ": "; color: var(--secondary-text-color); }
}
@media (prefers-reduced-motion: no-preference) {
  dialog[open] { animation: details-in 200ms ease-out; }
  @keyframes details-in { from { opacity: 0; transform: translateY(16px); } }
}`;

function defineDetailsDialog() {
  if (typeof customElements === "undefined" || customElements.get(DETAILS_DIALOG_TAG)) {
    return;
  }
  class HtbwDetailsDialog extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      const style = document.createElement("style");
      style.textContent = DETAILS_STYLE;
      this._dialog = document.createElement("dialog");
      this._dialog.setAttribute("aria-labelledby", "details-title");
      this._closed = null;
      this._dialog.addEventListener("click", (event) => {
        const target = event.target instanceof Element ? event.target : null;
        // The dialog itself is only hit outside its content: the page behind.
        if (target === this._dialog || target?.closest("[data-details-close]")) {
          this._dialog.close();
        }
      });
      this._dialog.addEventListener("close", () => {
        const closed = this._closed;
        this._closed = null;
        closed?.();
      });
      this.shadowRoot.append(style, this._dialog);
    }

    show(content, closed) {
      this._closed = closed;
      this._dialog.innerHTML = renderDetails(content).value;
      if (!this._dialog.open) {
        this._dialog.showModal();
      }
      this._dialog.querySelector("#details-title")?.focus();
    }
  }
  customElements.define(DETAILS_DIALOG_TAG, HtbwDetailsDialog);
}

// One popup per host root, created when first needed. ``closed`` runs once it is closed, so
// focus can go back to what opened it.
export function domDetails(root) {
  let element = null;
  return {
    show(content, closed) {
      if (!element) {
        defineDetailsDialog();
        element = document.createElement(DETAILS_DIALOG_TAG);
        root.append(element);
      }
      element.show(content, closed);
    },
  };
}
