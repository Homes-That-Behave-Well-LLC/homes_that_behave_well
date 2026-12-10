// Native Home Assistant icons (Issue #226; DL-175, and the Owner-approved exception DL-176).
//
// An icon identifier ("mdi:sofa-single") is Home Assistant's own value, read live from its
// Area, Label or Floor registry and never copied, inferred or rewritten. Display is
// separate from selection: the curated catalog (area-icons.js) only suggests icons in the
// Area modal's picker and never decides what can be shown.
//
// DL-176 approves one narrow exception to DL-175: Home Assistant's own `ha-icon` element
// draws these identifiers, because Home Assistant offers no supported icon interface for
// custom panels and its `ha-*` elements are not a supported API. It is used ONLY by
// nativeIcon() below, and nativeIcon() is used ONLY on the surfaces DL-176 names: Place
// cards, the selected Place header, and the Create/Update Area modal's Area, Label and
// Floor icons. No other `ha-*` element, loader, cache or icon file is touched.
//
// Fresh loads: Home Assistant registers `ha-icon` with its sidebar, which can load after
// BehavesWell first renders. The markup holds both `<ha-icon>` and an interim icon (the
// bundled one when the panel ships it, else the caller's fallback); CSS `:defined` shows
// the interim only until the browser registers `ha-icon`, and the browser then upgrades
// every `<ha-icon>` already on the page by itself. There is no polling, retry or listener.

import { mdiName } from "./area-form.js";
import { AREA_ICONS } from "./area-icons.js";
import { html, raw } from "./html.js";
import { MDI } from "./mdi.js";

export const NATIVE_ICON_TAG = "ha-icon";
// How long to wait, once, before reporting that Home Assistant never registered ha-icon.
export const NATIVE_RENDERER_GRACE_MS = 15000;

const CATALOG = new Map(AREA_ICONS.map((icon) => [icon.name, icon.path]));
// Home Assistant icon identifiers: "<icon set>:<name>", for example "mdi:sofa-single".
const IDENTIFIER = /^[a-z0-9][a-z0-9_-]*:[a-z0-9][a-z0-9_.-]*$/i;

// The identifier as Home Assistant stores it, or null when it is not one.
export function iconIdentifier(icon) {
  return typeof icon === "string" && IDENTIFIER.test(icon) ? icon : null;
}

// A bundled icon's SVG path by its Home Assistant name; null when the panel does not ship it.
// Used for selection (the picker) and as the interim icon, never to decide what is shown.
export function iconPath(icon) {
  const name = mdiName(icon);
  if (!name) {
    return null;
  }
  return CATALOG.get(name) ?? (Object.hasOwn(MDI, name) ? MDI[name] : null);
}

export function svg(path, size = 24, extraClass = "") {
  return html`<svg class="mdi${extraClass}" viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true" focusable="false"><path fill="currentColor" d="${raw(path)}"></path></svg>`;
}

// Diagnostics go to the browser console, once each, never to the household.
const reported = new Set();
function reportOnce(key, message, log = globalThis.console) {
  if (reported.has(key)) {
    return;
  }
  reported.add(key);
  log?.warn?.(`BehavesWell Core: ${message}`);
}

// A native icon, decorative beside its visible name. ``fallback`` is shown when there is
// no valid identifier, and as the interim icon when the panel does not ship this one.
export function nativeIcon(icon, size, fallback = "") {
  const identifier = iconIdentifier(icon);
  if (!identifier) {
    if (typeof icon === "string" && icon !== "") {
      reportOnce(`invalid:${icon}`, `"${icon}" is not a Home Assistant icon identifier; showing the fallback icon.`);
    }
    return fallback;
  }
  const bundled = iconPath(identifier);
  const interim = bundled ? svg(bundled, size) : fallback;
  return html`<span class="native-icon" data-icon="${identifier}" style="--mdc-icon-size: ${size}px; width: ${size}px; height: ${size}px" aria-hidden="true"><${raw(NATIVE_ICON_TAG)} icon="${identifier}"></${raw(NATIVE_ICON_TAG)}>${interim ? html`<span class="native-fallback">${interim}</span>` : ""}</span>`;
}

// Styles for nativeIcon(), included once in each shadow root that shows native icons.
export const NATIVE_ICON_STYLE = `
.native-icon { display: inline-grid; place-items: center; flex: none; line-height: 0; }
.native-icon > * { grid-area: 1 / 1; }
.native-icon > ha-icon { display: inline-flex; color: inherit; }
.native-icon > ha-icon:not(:defined) { display: none; }
.native-icon > ha-icon:defined ~ .native-fallback { display: none; }
.native-fallback { display: inline-grid; place-items: center; }
`;

// Watches, once per page, whether Home Assistant registers ha-icon: one whenDefined()
// promise and one bounded timer, which is cleared when the element arrives. Reports a
// renderer that never arrives; the interim icons then stay, which is the safe fallback.
// Returns the state for tests: "ready", "pending", "missing" or "unavailable".
let watch = null;
export function watchNativeRenderer(env = globalThis) {
  if (watch) {
    return watch.state;
  }
  const registry = env.customElements;
  const log = env.console;
  watch = { state: "pending", timer: null, env };
  if (!registry || typeof registry.whenDefined !== "function") {
    watch.state = "unavailable";
    reportOnce("renderer-unavailable", "custom elements are unavailable; showing bundled icons.", log);
    return watch.state;
  }
  if (registry.get(NATIVE_ICON_TAG)) {
    watch.state = "ready";
    return watch.state;
  }
  const current = watch;
  current.timer = env.setTimeout(() => {
    current.timer = null;
    if (current.state === "pending") {
      current.state = "missing";
      reportOnce(
        "renderer-missing",
        `Home Assistant has not registered ${NATIVE_ICON_TAG}; showing bundled icons until it does.`,
        log,
      );
    }
  }, NATIVE_RENDERER_GRACE_MS);
  registry.whenDefined(NATIVE_ICON_TAG).then(() => {
    current.state = "ready";
    if (current.timer !== null) {
      env.clearTimeout(current.timer);
      current.timer = null;
    }
  });
  return watch.state;
}

// Test support only: forget the page-level watch and the once-only reports.
export function resetNativeIconDiagnostics() {
  if (watch?.timer != null) {
    watch.env.clearTimeout(watch.timer);
  }
  watch = null;
  reported.clear();
}
