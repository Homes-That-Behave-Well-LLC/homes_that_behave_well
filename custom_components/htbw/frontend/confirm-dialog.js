// A confirmation for a change that cannot be undone (WP-21, CAP-021; Issue #225).
//
// The same native <dialog> as the Unsaved changes dialog and the Area modal (DL-172,
// DL-173): shown with showModal(), so the page behind is inert and focus stays inside;
// role alertdialog, labelled by its title and described by its message. The safe choice
// is focused first, so Enter never confirms; Escape and the safe choice both cancel.

import { DIALOG_STYLE } from "./area-dialog-view.js";
import { html } from "./html.js";

export const CONFIRM_DIALOG_TAG = "htbw-confirm-dialog";

export function renderConfirmDialog({ title, message, details = [], cancel, confirm }) {
  return html`<header class="dialog-header"><h2 id="confirm-title" class="dialog-title">${title}</h2></header>
<div class="dialog-content"><p id="confirm-message">${message}</p>${details.length ? html`<ul id="confirm-details">${details.map((d) => html`<li>${d}</li>`)}</ul>` : ""}</div>
<footer class="dialog-footer"><button type="button" class="button plain" data-confirm="no">${cancel}</button><button type="button" class="button plain danger" data-confirm="yes">${confirm}</button></footer>`;
}

function defineConfirmDialog() {
  if (typeof customElements === "undefined" || customElements.get(CONFIRM_DIALOG_TAG)) {
    return;
  }
  class HtbwConfirmDialog extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      const style = document.createElement("style");
      style.textContent = `${DIALOG_STYLE}\ndialog { width: min(440px, calc(100vw - 32px)); }\n.dialog-content p { margin: 0; }\n.dialog-content ul { margin: 0; padding-inline-start: 20px; }\n.dialog-content li + li { margin-top: 8px; }`;
      this._dialog = document.createElement("dialog");
      this._dialog.setAttribute("role", "alertdialog");
      this._dialog.setAttribute("aria-modal", "true");
      this._dialog.setAttribute("aria-labelledby", "confirm-title");
      this._dialog.setAttribute("aria-describedby", "confirm-message confirm-details");
      this._resolve = null;
      this._dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        this._choose(false);
      });
      this._dialog.addEventListener("click", (event) => {
        const button = event.target instanceof Element ? event.target.closest("[data-confirm]") : null;
        if (button) {
          this._choose(button.dataset.confirm === "yes");
        }
      });
      this.shadowRoot.append(style, this._dialog);
    }

    ask(content) {
      this._dialog.innerHTML = renderConfirmDialog(content).value;
      if (!this._dialog.open) {
        this._dialog.showModal();
      }
      this._dialog.querySelector('[data-confirm="no"]')?.focus();
      return new Promise((resolve) => {
        this._resolve = resolve;
      });
    }

    _choose(yes) {
      const resolve = this._resolve;
      this._resolve = null;
      if (this._dialog.open) {
        this._dialog.close();
      }
      if (resolve) {
        resolve(yes);
      }
    }
  }
  customElements.define(CONFIRM_DIALOG_TAG, HtbwConfirmDialog);
}

// One dialog per host root, created when first needed. ask() resolves true only when the
// household chose the confirming action.
export function domConfirm(root) {
  let element = null;
  return {
    ask(content) {
      if (!element) {
        defineConfirmDialog();
        element = document.createElement(CONFIRM_DIALOG_TAG);
        root.append(element);
      }
      return element.ask(content);
    },
  };
}
