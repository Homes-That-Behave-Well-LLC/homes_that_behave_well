// Unsaved Changes Protection (CAP-115, DL-223, WP-19A; BW-REQ-2274 to BW-REQ-2280).
//
// The one shared mechanism every BehavesWell Core explicit-save surface uses. It holds the
// save states, decides whether a departure would discard uncommitted input, asks the
// household through one "Unsaved changes" dialog, and continues the navigation only
// after the choice is carried out. Each surface supplies only its own governed save and
// discard operations ("sources"); nothing here persists or stores configuration.
//
// Native-First (DL-175): Home Assistant's own editors use the same pattern
// (PreventUnsavedMixin: a beforeunload warning while dirty; navigate()'s unsaved-changes
// guard; the editor's save dialog). The beforeunload warning is used exactly as Home
// Assistant uses it. Home Assistant's navigation guard registry is internal to its own
// frontend bundle and is not part of the documented custom panel interface (hass, narrow,
// route, panel), so it is not used: navigation that Home Assistant performs outside the
// panel (its sidebar) cannot be held, and the browser's own warning covers refresh and
// closing the tab. See docs/patterns/ui-patterns.md.

import { DIALOG_STYLE } from "./area-dialog-view.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

// --- Save states (BW-REQ-2275, BW-REQ-2276) ------------------------------------------------

export const SAVE_STATE = Object.freeze({
  CLEAN: "clean",
  DIRTY: "dirty",
  SAVING: "saving",
  FAILED: "save-failed",
  SAVED: "saved",
});

// The state of one explicit-save surface, from what it knows: whether its values differ
// from the last successfully persisted values, whether a save is running, and how the
// last save ended. A failed save is never SAVED; a successful save with no new change is.
export function saveState({ dirty = false, saving = false, failed = false, saved = false } = {}) {
  if (saving) {
    return SAVE_STATE.SAVING;
  }
  if (dirty) {
    return failed ? SAVE_STATE.FAILED : SAVE_STATE.DIRTY;
  }
  return saved ? SAVE_STATE.SAVED : SAVE_STATE.CLEAN;
}

// Whether the surface holds input that is not yet persisted.
export function hasUnsaved(state) {
  return state === SAVE_STATE.DIRTY || state === SAVE_STATE.SAVING || state === SAVE_STATE.FAILED;
}

// The Save (or equivalent) action's appearance: Home Assistant's prominent blue action
// (.button.accent) whenever input is unsaved; otherwise the surface's own clean appearance.
// No new button style (DL-172).
export function saveActionClass(state, clean = "button outlined") {
  return hasUnsaved(state) ? "button accent" : clean;
}

// --- The dialog (BW-REQ-2277, BW-REQ-2278) ----------------------------------------------------

export const LEAVE = Object.freeze({ SAVE: "save", DISCARD: "discard", KEEP: "keep" });

// Outcomes of one departure: it went ahead (nothing unsaved, or saved, or discarded), the
// household kept editing, or Save and leave did not complete (the surface shows why).
export const OUTCOME = Object.freeze({
  PROCEED: "proceed",
  SAVED: "saved",
  DISCARDED: "discarded",
  KEPT: "kept",
  FAILED: "failed",
});

// The dialog's content. Keep editing is focused first, so Enter never discards anything;
// Escape and the close button also keep editing. While a save runs every action is held.
export function renderUnsavedDialog({ saving = false } = {}) {
  const S = STRINGS.unsaved;
  const held = saving ? html` disabled` : "";
  return html`<header class="dialog-header"><h2 id="unsaved-title" class="dialog-title">${S.title}</h2></header>
<div class="dialog-content"><p id="unsaved-message">${S.message}</p>${saving ? html`<p role="status">${S.saving}</p>` : ""}</div>
<footer class="dialog-footer"><button type="button" class="button plain" data-leave="${LEAVE.KEEP}"${held}>${S.keepEditing}</button><button type="button" class="button plain danger" data-leave="${LEAVE.DISCARD}"${held}>${S.discard}</button><button type="button" class="button accent" data-leave="${LEAVE.SAVE}"${held}${saving ? html` aria-busy="true"` : ""}>${saving ? S.saving : S.saveAndLeave}</button></footer>`;
}

export const UNSAVED_DIALOG_TAG = "htbw-unsaved-dialog";

// A native <dialog> shown with showModal(), as the Area modal is (DL-173): the page behind
// is inert, focus stays inside, and it is labelled by its title and described by its message.
function defineUnsavedDialog() {
  if (typeof customElements === "undefined" || customElements.get(UNSAVED_DIALOG_TAG)) {
    return;
  }
  class HtbwUnsavedDialog extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      const style = document.createElement("style");
      style.textContent = `${DIALOG_STYLE}\ndialog { width: min(440px, calc(100vw - 32px)); }\n.dialog-content p { margin: 0; }`;
      this._dialog = document.createElement("dialog");
      this._dialog.setAttribute("role", "alertdialog");
      this._dialog.setAttribute("aria-modal", "true");
      this._dialog.setAttribute("aria-labelledby", "unsaved-title");
      this._dialog.setAttribute("aria-describedby", "unsaved-message");
      this._dialog.setAttribute("tabindex", "-1");
      this._resolve = null;
      this._saving = false;
      // Escape keeps editing; it never discards.
      this._dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        if (!this._saving) {
          this._choose(LEAVE.KEEP);
        }
      });
      this._dialog.addEventListener("click", (event) => {
        const button = event.target instanceof Element ? event.target.closest("[data-leave]") : null;
        if (button && !button.disabled) {
          this._choose(button.dataset.leave);
        }
      });
      this.shadowRoot.append(style, this._dialog);
    }

    ask() {
      this._saving = false;
      this._dialog.innerHTML = renderUnsavedDialog().value;
      if (!this._dialog.open) {
        this._dialog.showModal();
      }
      this._dialog.querySelector(`[data-leave="${LEAVE.KEEP}"]`)?.focus();
      return new Promise((resolve) => {
        this._resolve = resolve;
      });
    }

    saving(on) {
      this._saving = on;
      this._dialog.innerHTML = renderUnsavedDialog({ saving: on }).value;
      // The held buttons cannot keep focus: the dialog itself keeps it, inside the modal,
      // and its status line announces Saving….
      if (on && typeof this._dialog.focus === "function") {
        this._dialog.focus();
      }
    }

    close() {
      this._saving = false;
      if (this._dialog.open) {
        this._dialog.close();
      }
    }

    _choose(choice) {
      const resolve = this._resolve;
      this._resolve = null;
      if (resolve) {
        resolve(choice);
      }
    }
  }
  customElements.define(UNSAVED_DIALOG_TAG, HtbwUnsavedDialog);
}

// The dialog in a document: one element per host root, created when first needed.
export function domDialog(root) {
  let element = null;
  const ensure = () => {
    if (!element) {
      defineUnsavedDialog();
      element = document.createElement(UNSAVED_DIALOG_TAG);
      root.append(element);
    }
    return element;
  };
  return {
    ask: () => ensure().ask(),
    saving: (on) => ensure().saving(on),
    close: () => element?.close(),
  };
}

// --- The guard (BW-REQ-2274, BW-REQ-2279) ---------------------------------------------------

function sourceDirty(source) {
  try {
    return Boolean(source.isDirty());
  } catch {
    return false;
  }
}

function focusElement(element) {
  if (element && typeof element.focus === "function" && element.isConnected !== false) {
    element.focus();
  }
}

// A source is one explicit-save surface:
//   isDirty()        whether its values differ from the last persisted values;
//   save()           its own governed save, resolving true only after verified success
//                    (validation included); on failure it keeps the input and shows why;
//   discard()        drops only the uncommitted input, restoring the last persisted state;
//   afterFailure()   optional: brings the surface's own error into view and focus.
export class UnsavedChangesGuard {
  constructor({ dialog, win = typeof window === "undefined" ? null : window, activeElement = () => null } = {}) {
    this._sources = new Set();
    this._dialog = dialog;
    this._win = win;
    this._activeElement = activeElement;
    this._running = null;
    this._listening = false;
    // As Home Assistant's PreventUnsavedMixin: only while something is unsaved. returnValue
    // is also set for browsers that still need it to show their own warning.
    this._onBeforeUnload = (event) => {
      if (this.dirty()) {
        event.preventDefault();
        event.returnValue = "";
      }
    };
  }

  register(source) {
    this._sources.add(source);
    return () => {
      this._sources.delete(source);
      this.sync();
    };
  }

  dirtySources(sources = [...this._sources]) {
    return sources.filter(sourceDirty);
  }

  dirty() {
    return this.dirtySources().length > 0;
  }

  get asking() {
    return this._running !== null;
  }

  // Browser-controlled navigation (refresh, closing the tab, leaving the site): the
  // browser's own warning, present only while some input is unsaved.
  sync() {
    if (!this._win || typeof this._win.addEventListener !== "function") {
      return;
    }
    const want = this.dirty();
    if (want && !this._listening) {
      this._win.addEventListener("beforeunload", this._onBeforeUnload);
      this._listening = true;
    } else if (!want && this._listening) {
      this._win.removeEventListener("beforeunload", this._onBeforeUnload);
      this._listening = false;
    }
  }

  detach() {
    if (this._listening && this._win) {
      this._win.removeEventListener("beforeunload", this._onBeforeUnload);
    }
    this._listening = false;
  }

  // One departure. `proceed` carries out the requested navigation (or closes the dialog
  // being left); `sources` limits the question to the surfaces this departure would leave
  // (default: every registered one). Nothing unsaved: proceed at once. Otherwise ask, and:
  //   Save and leave  - save each unsaved surface in turn; proceed only if all succeed.
  //                     A failure stays here with the input kept and the surface's error shown.
  //   Discard changes - discard each unsaved surface's input, then proceed.
  //   Keep editing    - stay; nothing changes; focus returns to where it was.
  // Only one question is open at a time; a second departure meanwhile is kept editing.
  async leave(proceed, { sources = null, returnFocus = null } = {}) {
    const list = sources ?? [...this._sources];
    if (this.dirtySources(list).length === 0) {
      await proceed();
      return OUTCOME.PROCEED;
    }
    if (this._running) {
      return OUTCOME.KEPT;
    }
    const focusBack = returnFocus ?? this._activeElement();
    this._running = this._ask(list, proceed, focusBack);
    try {
      return await this._running;
    } finally {
      this._running = null;
      this.sync();
    }
  }

  async _ask(list, proceed, focusBack) {
    const choice = await this._dialog.ask();
    if (choice === LEAVE.DISCARD) {
      for (const source of this.dirtySources(list)) {
        source.discard();
      }
      this._dialog.close();
      await proceed();
      return OUTCOME.DISCARDED;
    }
    if (choice === LEAVE.SAVE) {
      this._dialog.saving(true);
      for (const source of this.dirtySources(list)) {
        let saved = false;
        try {
          saved = (await source.save()) === true;
        } catch {
          saved = false;
        }
        if (!saved || sourceDirty(source)) {
          this._dialog.close();
          if (typeof source.afterFailure === "function") {
            source.afterFailure();
          } else {
            focusElement(focusBack);
          }
          return OUTCOME.FAILED;
        }
      }
      this._dialog.close();
      await proceed();
      return OUTCOME.SAVED;
    }
    this._dialog.close();
    focusElement(focusBack);
    return OUTCOME.KEPT;
  }
}
