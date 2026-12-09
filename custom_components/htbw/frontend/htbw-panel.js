// BehavesWell Core application panel (Issue #226).
//
// A native Home Assistant custom panel (panel_custom). Home Assistant's own sidebar
// stays visible and unchanged; this element owns only the main content area: a
// compact header with the BehavesWell Core wordmark and horizontal primary
// navigation, and the subject-first workspace beneath it (Owner navigation decision,
// 2026-12-08). Logic lives in the plain modules it imports, which are tested with
// Node's built-in test runner (tests/frontend/).

import { parseRoute } from "./routes.js";
import { INITIAL, loadAppInfo, transition } from "./view-state.js";
import { renderShell } from "./views.js";
import { STRINGS } from "./strings.js";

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
.retry {
  font: inherit; padding: 8px 16px; border-radius: 4px; cursor: pointer;
  color: var(--text-primary-color, #fff); background: var(--primary-color); border: none;
}
`;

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
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
    this.shadowRoot.addEventListener("keydown", (event) => this._onKeydown(event));
  }

  set hass(hass) {
    const first = this._hass === null;
    this._hass = hass;
    this._syncMenuButton();
    if (first) {
      this._load();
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

  _render({ focusMain = false } = {}) {
    if (!this.isConnected) {
      return;
    }
    const route = parseRoute(this._route ? this._route.path : "");
    this.shadowRoot.innerHTML =
      `<style>${STYLE}</style>` + renderShell(route, this._state, { narrow: this._narrow }).value;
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
