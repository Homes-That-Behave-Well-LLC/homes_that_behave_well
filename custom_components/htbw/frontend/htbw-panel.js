// BehavesWell Core application panel (Issue #226).
//
// A native Home Assistant custom panel (panel_custom). Home Assistant's own sidebar
// stays visible and unchanged; this element owns only the main content area: a
// compact header with the BehavesWell Core wordmark and horizontal primary
// navigation, and the subject-first workspace beneath it (Owner navigation decision,
// 2026-12-08). Logic lives in the plain modules it imports, which are tested with
// Node's built-in test runner (tests/frontend/).

import { createArea, getPlace, listPlaces, saveRoom } from "./api.js";
import {
  describeWriteError,
  draftPairs,
  placePath,
  removePick,
  selectionsFrom,
  setPick,
  startDraft,
} from "./places.js";
import { parseRoute } from "./routes.js";
import { STRINGS } from "./strings.js";
import { INITIAL, loadAppInfo, loadWith, transition } from "./view-state.js";
import { renderShell } from "./views.js";

const STYLE = `
:host {
  display: block;
  min-height: 100%;
  background: var(--primary-background-color);
  color: var(--primary-text-color);
  font-family: var(--ha-font-family-body, Roboto, Noto, sans-serif);
}
.shell { display: flex; flex-direction: column; min-height: 100%; }
.app-header {
  display: flex; flex-wrap: wrap; align-items: center; column-gap: 24px;
  padding: 4px 16px 0;
  background: var(--app-header-background-color, var(--primary-background-color));
  color: var(--app-header-text-color, var(--primary-text-color));
  border-bottom: 1px solid var(--divider-color);
}
.brand { display: flex; align-items: center; min-height: 48px; min-width: 0; }
.wordmark { display: block; height: 32px; width: auto; max-width: 100%; }
nav.primary ul, nav.perspectives ul {
  display: flex; gap: 4px; margin: 0; padding: 0; list-style: none;
  overflow-x: auto; scrollbar-width: thin;
}
nav.primary a, nav.perspectives a {
  display: flex; align-items: center; gap: 8px; box-sizing: border-box;
  min-height: 48px; padding: 12px 12px 10px; white-space: nowrap;
  color: inherit; text-decoration: none; font-size: 14px; font-weight: 500;
  border-bottom: 2px solid transparent;
}
nav.primary a:hover, nav.perspectives a:hover { background: var(--secondary-background-color); }
nav.primary a[aria-current="page"], nav.perspectives a[aria-current="page"] {
  color: var(--primary-color); border-bottom-color: var(--primary-color);
}
a:focus-visible, button:focus-visible, h1:focus-visible {
  outline: 2px solid var(--primary-color); outline-offset: 2px;
}
.icon { flex: none; }
.app-header.narrow { flex-direction: column; align-items: stretch; padding: 0 8px; }
.top-row { display: flex; align-items: center; gap: 4px; min-height: 56px; }
.top-row .brand { flex: 1; }
.top-row .wordmark { height: auto; max-height: 32px; width: 100%; max-width: 333px; }
.menu-fallback, .menu-toggle {
  font: inherit; color: inherit; background: none; border: none; cursor: pointer;
}
.menu-fallback { width: 48px; height: 48px; display: grid; place-items: center; }
.menu-fallback svg { width: 24px; height: 24px; fill: currentColor; }
nav.primary.compact { position: relative; }
.menu-toggle {
  display: flex; align-items: center; gap: 6px; width: 100%; min-height: 48px;
  padding: 0 8px; font-size: 14px; font-weight: 500;
}
.menu-label { color: var(--secondary-text-color); font-weight: 400; }
.chevron { margin-left: auto; }
nav.primary.compact ul {
  position: absolute; left: 0; right: 0; top: 100%; z-index: 2; flex-direction: column;
  padding: 4px 0; overflow: visible;
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); border-radius: 0 0 8px 8px;
  box-shadow: var(--ha-card-box-shadow, 0 2px 4px rgba(0, 0, 0, 0.2));
}
nav.primary.compact ul[hidden] { display: none; }
nav.primary.compact a { border-bottom: none; border-left: 3px solid transparent; }
nav.primary.compact a[aria-current="page"] { border-left-color: var(--primary-color); }
main { flex: 1; padding: 16px; box-sizing: border-box; width: 100%; }
h1 { font-size: 24px; font-weight: 400; margin: 8px 0 16px; }
h2 { font-size: 18px; font-weight: 500; margin: 24px 0 8px; }
.title-row { display: flex; align-items: center; gap: 12px; }
.title-row h1 { margin: 8px 0; }
.breadcrumbs ol { display: flex; flex-wrap: wrap; gap: 4px; margin: 0; padding: 0; list-style: none; font-size: 14px; }
.breadcrumbs li + li::before { content: "›"; margin-right: 4px; color: var(--secondary-text-color); }
.breadcrumbs a { color: var(--primary-color); }
nav.perspectives { margin: 8px 0 16px; border-bottom: 1px solid var(--divider-color); }
.layer-tag { font-size: 12px; color: var(--secondary-text-color); font-weight: 400; }
.stack { list-style: none; margin: 0; padding: 0; max-width: 640px; }
.stack li {
  display: flex; align-items: flex-start; gap: 12px; padding: 12px;
  border: 1px solid var(--divider-color); border-top: none;
}
.stack li:first-child { border-top: 1px solid var(--divider-color); border-radius: 8px 8px 0 0; }
.stack li.layer-zero { border-top: 2px solid var(--primary-text-color); border-radius: 0 0 8px 8px; }
.stack li > .icon { flex: none; }
.stack .layer-text { flex: 1; min-width: 0; overflow-wrap: break-word; }
.stack .layer-text p { margin: 0; }
.stack .layer-title { font-size: 16px; font-weight: 500; line-height: 24px; }
.stack .layer-tag { margin-left: 4px; }
.stack .layer-question { margin-top: 2px; font-weight: 500; line-height: 1.35; }
.stack .layer-purpose { margin-top: 4px; color: var(--secondary-text-color); line-height: 1.45; }
.notice, .version { color: var(--secondary-text-color); }
.retry, .action, .secondary {
  font: inherit; font-weight: 500; padding: 8px 16px; border-radius: 4px; cursor: pointer;
  min-height: 40px;
}
.retry, .action {
  color: var(--text-primary-color, #fff); background: var(--primary-color); border: none;
}
.secondary {
  color: var(--primary-color); background: none; border: 1px solid var(--divider-color);
}
button:disabled, input:disabled { opacity: 0.6; cursor: default; }
.subject-list { list-style: none; margin: 16px 0; padding: 0; max-width: 640px; }
.subject-list li { border: 1px solid var(--divider-color); border-top: none; }
.subject-list li:first-child { border-top: 1px solid var(--divider-color); border-radius: 8px 8px 0 0; }
.subject-list li:last-child { border-radius: 0 0 8px 8px; }
.subject-list li:only-child { border-radius: 8px; }
.subject-list a {
  display: flex; align-items: flex-start; gap: 12px; padding: 12px;
  color: inherit; text-decoration: none;
}
.subject-list a:hover { background: var(--secondary-background-color); }
.subject-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; overflow-wrap: break-word; }
.subject-name { font-size: 16px; font-weight: 500; line-height: 24px; }
.subject-meta, .status { color: var(--secondary-text-color); font-size: 14px; }
.warning { color: var(--warning-color, var(--primary-text-color)); font-weight: 500; }
.warning-box {
  padding: 8px 12px; border-left: 4px solid var(--warning-color, var(--divider-color));
  background: var(--secondary-background-color);
}
.success { color: var(--success-color, var(--primary-text-color)); font-weight: 500; }
.inline-form, .room-form { max-width: 640px; }
.inline-form { display: flex; flex-direction: column; gap: 8px; margin: 8px 0 16px; }
.inline-form input {
  font: inherit; padding: 8px; border-radius: 4px; max-width: 360px;
  color: var(--primary-text-color); background: var(--card-background-color, transparent);
  border: 1px solid var(--divider-color);
}
.form-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.form-error { color: var(--error-color, var(--primary-text-color)); font-weight: 500; }
.room-form fieldset {
  min-width: 0; margin: 0 0 12px; padding: 8px 12px 4px; border: 1px solid var(--divider-color); border-radius: 8px;
}
.room-form legend { font-weight: 500; padding: 0 4px; }
.field-kind { margin: 4px 0; color: var(--secondary-text-color); font-size: 14px; }
dl.functions { max-width: 640px; margin: 8px 0; }
dl.functions > div { padding: 8px 0; border-bottom: 1px solid var(--divider-color); }
dl.functions dt { font-weight: 500; }
dl.functions dd { margin: 4px 0 0; overflow-wrap: anywhere; }
.references { margin: 0; padding-left: 18px; }
.title-row .toolbar { margin-left: auto; display: flex; flex-wrap: wrap; gap: 8px; }
section.floor h2 { margin-top: 16px; }
.place-grid {
  list-style: none; margin: 0 0 8px; padding: 0; display: grid; gap: 12px;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr));
}
.place-card {
  display: flex; flex-direction: column; height: 100%; box-sizing: border-box;
  color: inherit; text-decoration: none; overflow: hidden;
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px);
}
.place-card:hover { background: var(--secondary-background-color); }
.card-media {
  display: grid; place-items: center; flex: none; height: 96px; overflow: hidden;
  background: var(--secondary-background-color); color: var(--secondary-text-color);
}
.card-media.has-picture { display: block; height: 128px; }
.card-media img { width: 100%; height: 128px; object-fit: cover; display: block; }
.card-body {
  display: flex; flex-direction: column; gap: 2px; padding: 12px; min-width: 0;
  overflow-wrap: break-word;
}
.show-all { display: inline-flex; align-items: center; gap: 6px; margin: 4px 0; font-size: 14px; cursor: pointer; }
.pick-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 0 8px; }
.pick-row select {
  flex: 1 1 160px; min-width: 0; max-width: 100%; min-height: 40px; font: inherit; padding: 6px 8px;
  border-radius: 4px; color: var(--primary-text-color);
  background: var(--card-background-color, transparent); border: 1px solid var(--divider-color);
}
`;

const NO_ADD_PLACE = Object.freeze({ open: false, pending: false, error: null, name: "" });

// Which data the current route needs: the Places list, one Place, or nothing.
function dataKeyFor(route) {
  if (!route.valid || route.destination !== "places") {
    return null;
  }
  return route.subjectId === null ? "places" : `place:${route.subjectId}`;
}

// mdiMenu, used only when Home Assistant's own ha-menu-button is not available.
const MENU_PATH = "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z";

function navigate(path) {
  // Home Assistant's navigation convention: push the URL, then announce the change.
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}

class HtbwPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._route = null;
    this._routeKey = null;
    this._state = INITIAL;
    this._rendered = false;
    // Data for the current view, and the forms on it. Nothing is kept between views.
    this._data = { key: null, state: INITIAL };
    this._form = null;
    this._addPlace = NO_ADD_PLACE;
    this._notice = null;
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
    this.shadowRoot.addEventListener("keydown", (event) => this._onKeydown(event));
    this.shadowRoot.addEventListener("submit", (event) => this._onSubmit(event));
    this.shadowRoot.addEventListener("change", (event) => this._onChange(event));
  }

  set hass(hass) {
    const first = this._hass === null;
    this._hass = hass;
    this._syncMenuButton();
    if (first) {
      this._load();
      this._syncData();
    }
  }

  get hass() {
    return this._hass;
  }

  set narrow(narrow) {
    const value = Boolean(narrow);
    if (value !== this._narrow) {
      this._narrow = value;
      this._render();
    }
  }

  get narrow() {
    return this._narrow;
  }

  set route(route) {
    this._route = route;
    const key = route ? route.path : "";
    if (key !== this._routeKey) {
      const changed = this._routeKey !== null;
      this._routeKey = key;
      this._syncData({ render: false });
      this._render({ focusMain: changed });
    }
  }

  get route() {
    return this._route;
  }

  set panel(panel) {
    this._panel = panel;
  }

  get panel() {
    return this._panel;
  }

  connectedCallback() {
    this._render();
  }

  _load() {
    return loadAppInfo(this._hass, (event) => this._update(event));
  }

  _update(event) {
    this._state = transition(this._state, event);
    this._render();
  }

  _currentRoute() {
    return parseRoute(this._route ? this._route.path : "");
  }

  // Starts loading when the route needs data it does not have. A different view
  // discards the previous view's data and forms, never the stored records.
  _syncData({ render = true } = {}) {
    const key = dataKeyFor(this._currentRoute());
    if (key !== this._data.key) {
      const keepForm = this._form && key === `place:${this._form.areaId}`;
      this._data = { key, state: INITIAL };
      this._form = keepForm ? this._form : null;
      this._addPlace = NO_ADD_PLACE;
      this._notice = null;
    } else if (this._data.state.status !== "idle") {
      return; // Already loading or loaded for this view.
    }
    // The route can arrive before hass: load as soon as both are present.
    if (key !== null && this._hass) {
      this._loadData();
    } else if (render) {
      this._render();
    }
  }

  _loadData() {
    const key = this._data.key;
    if (key === null || !this._hass) {
      return Promise.resolve();
    }
    const request =
      key === "places"
        ? () => listPlaces(this._hass)
        : () => getPlace(this._hass, key.slice("place:".length));
    return loadWith(request, (event) => {
      if (this._data.key !== key) {
        return; // The user has moved on; this result belongs to another view.
      }
      this._data = { key, state: transition(this._data.state, event) };
      this._render();
    });
  }

  async _submitAddPlace(form) {
    const name = form.elements.name.value.trim();
    if (!name) {
      this._addPlace = { open: true, pending: false, error: "empty", name };
      this._render();
      return;
    }
    const key = this._data.key;
    this._addPlace = { open: true, pending: true, error: null, name };
    this._render();
    try {
      const area = await createArea(this._hass, name);
      if (this._data.key !== key) {
        return; // Created; the user has moved on, so do not move them again.
      }
      this._addPlace = NO_ADD_PLACE;
      // Continue straight into Room setup for the new Area (DL-149 Tier 1 continuation).
      this._form = { areaId: area.area_id, pending: false, error: null, draft: null };
      navigate(placePath(area.area_id, "foundation"));
    } catch (error) {
      if (this._data.key === key) {
        this._addPlace = { open: true, pending: false, error: describeWriteError(error), name };
        this._render();
      }
    }
  }

  async _submitRoom(form) {
    const key = this._data.key;
    const place = this._data.state.data;
    if (!this._form || !place) {
      return;
    }
    const draft = this._form.draft ?? startDraft(place);
    this._form = { ...this._form, pending: true, error: null, draft };
    this._render();
    try {
      await saveRoom(this._hass, {
        exists: Boolean(place.room),
        areaId: place.area_id,
        selections: selectionsFrom(draftPairs(draft)),
      });
      if (this._data.key !== key) {
        return; // Saved; the user has moved on.
      }
      this._form = null;
      this._notice = "saved";
      await this._loadData();
    } catch (error) {
      if (this._data.key === key && this._form) {
        this._form = { ...this._form, pending: false, error: describeWriteError(error) };
        this._render();
      }
    }
  }

  _onSubmit(event) {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    event.preventDefault();
    if (form.dataset.form === "add-place") {
      this._submitAddPlace(form);
    } else if (form.dataset.form === "room") {
      this._submitRoom(form);
    }
  }

  _render({ focusMain = false } = {}) {
    if (!this.isConnected) {
      return;
    }
    const route = this._currentRoute();
    const context = {
      data: this._data.state,
      form: this._form,
      addPlace: this._addPlace,
      notice: this._notice,
    };
    this.shadowRoot.innerHTML =
      `<style>${STYLE}</style>` +
      renderShell(route, this._state, { narrow: this._narrow, context }).value;
    this._rendered = true;
    this._syncMenuButton();
    if (focusMain) {
      const mainHeading = this.shadowRoot.getElementById("main-heading");
      if (mainHeading) {
        mainHeading.focus();
      }
    }
  }

  // On narrow screens Home Assistant hides its sidebar; the panel offers the control
  // that opens it (Home Assistant panel documentation). Bounded compatibility: if
  // ha-menu-button is unavailable, a plain button fires the same event it fires.
  _syncMenuButton() {
    const slot = this.shadowRoot.getElementById("ha-menu");
    if (!slot) {
      return;
    }
    let button = slot.firstElementChild;
    if (!button) {
      if (customElements.get("ha-menu-button")) {
        button = document.createElement("ha-menu-button");
      } else {
        button = document.createElement("button");
        button.type = "button";
        button.className = "menu-fallback";
        button.setAttribute("aria-label", STRINGS.openHomeAssistantSidebar);
        button.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${MENU_PATH}"/></svg>`;
        button.addEventListener("click", () => {
          this.dispatchEvent(
            new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true, detail: {} }),
          );
        });
      }
      slot.append(button);
    }
    if (button.localName === "ha-menu-button") {
      button.hass = this._hass;
      button.narrow = this._narrow;
    }
  }

  _setMenuOpen(open) {
    const toggle = this.shadowRoot.querySelector(".menu-toggle");
    const list = this.shadowRoot.getElementById("primary-menu");
    if (!toggle || !list) {
      return;
    }
    toggle.setAttribute("aria-expanded", String(open));
    list.hidden = !open;
    if (open) {
      const current = list.querySelector('a[aria-current="page"]') || list.querySelector("a");
      if (current) {
        current.focus();
      }
    }
  }

  _onClick(event) {
    const target = event.target instanceof Element ? event.target : null;
    const action = target ? target.closest("[data-action]") : null;
    if (action) {
      if (action.dataset.action === "toggle-menu") {
        this._setMenuOpen(action.getAttribute("aria-expanded") !== "true");
      } else if (action.dataset.action === "retry") {
        this._load();
      } else if (action.dataset.action === "reload-data") {
        this._loadData();
      } else if (action.dataset.action === "open-add-place") {
        this._addPlace = { ...NO_ADD_PLACE, open: true };
        this._render();
        this.shadowRoot.getElementById("place-name")?.focus();
      } else if (action.dataset.action === "cancel-add-place") {
        this._addPlace = NO_ADD_PLACE;
        this._render();
      } else if (action.dataset.action === "open-room-form") {
        const place = this._data.state.data;
        this._notice = null;
        this._form = { areaId: place.area_id, pending: false, error: null, draft: null };
        this._render();
      } else if (action.dataset.action === "remove-pick") {
        this._editDraft((draft) => removePick(draft, action.dataset.field, action.dataset.index));
        this._focus(`select[data-field="${action.dataset.field}"][data-index="new"]`);
      } else if (action.dataset.action === "cancel-room-form") {
        this._form = null;
        this._render();
      }
      return;
    }
    const link = target ? target.closest("a[data-nav]") : null;
    if (!link || event.defaultPrevented || event.button !== 0) {
      return;
    }
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    navigate(link.getAttribute("href"));
  }

  // Room Interaction selectors and Show all keep their state in the form draft, so a
  // re-render (or a reload of the Place) never loses an unsaved choice.
  _onChange(event) {
    const target = event.target;
    if (!(target instanceof Element) || !this._form || this._form.pending) {
      return;
    }
    if (target.matches("select[data-field]")) {
      const { field, index } = target.dataset;
      const value = target.value;
      this._editDraft((draft) => setPick(draft, field, index, value));
      this._focus(`select[data-field="${field}"][data-index="${index === "new" && value ? "new" : index}"]`);
    } else if (target.matches("input[data-show-all]")) {
      const fn = target.dataset.showAll;
      const showAll = { ...(this._form.showAll ?? {}), [fn]: target.checked };
      this._form = { ...this._form, showAll };
      this._render();
      this._focus(`input[data-show-all="${fn}"]`);
    }
  }

  _editDraft(change) {
    const place = this._data.state.data;
    if (!this._form || !place || !place.candidates) {
      return;
    }
    const draft = change(this._form.draft ?? startDraft(place));
    this._form = { ...this._form, draft, error: null };
    this._render();
  }

  _focus(selector) {
    const element = this.shadowRoot.querySelector(selector);
    if (element) {
      element.focus();
    }
  }

  _onKeydown(event) {
    if (event.key !== "Escape") {
      return;
    }
    const toggle = this.shadowRoot.querySelector(".menu-toggle");
    if (toggle && toggle.getAttribute("aria-expanded") === "true") {
      this._setMenuOpen(false);
      toggle.focus();
    }
  }
}

if (!customElements.get("htbw-panel")) {
  customElements.define("htbw-panel", HtbwPanel);
}
