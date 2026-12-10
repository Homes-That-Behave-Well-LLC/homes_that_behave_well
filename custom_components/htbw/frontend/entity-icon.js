// Native entity icons in the Devices & Capabilities resource selectors (Issue #226; DL-175,
// DL-177).
//
// Home Assistant resolves an entity's icon itself: the household's icon, then the
// integration's, then its translated icons by translation key, device class and state,
// then the domain's. Its own element for that, ha-state-icon, is internal: Home Assistant
// documents no icon interface for custom panels. The Owner approved it as an explicit,
// narrowly scoped deviation (DL-177) for two surfaces only: the candidate rows of the
// Devices & Capabilities resource selectors, and their assigned-resource rows. This module
// is the only code that writes ha-state-icon; it is separate from the DL-176 Area icon
// adapter (area-icon.js) so each approval stays traceable on its own.
//
// Nothing here resolves an icon. ha-state-icon needs the entity's own Home Assistant state
// object (its stateObj property) and reads Home Assistant's frontend contexts itself. The
// panel hands it the real object from hass.states (hydrateEntityIcons); without one (a
// removed or not yet loaded entity, a device, a fresh load before Home Assistant registers
// ha-state-icon) the selector keeps its existing bundled icon. Nothing is invented,
// fetched, cached, retried or polled.

import { html, raw } from "./html.js";

export const ENTITY_ICON_TAG = "ha-state-icon";

// How long to wait, once per page, before reporting that Home Assistant has not
// registered ha-state-icon (the bundled icons stay meanwhile and afterwards).
export const ENTITY_RENDERER_GRACE_MS = 15000;

// Home Assistant's entity ID format: domain.object_id, lower-case letters, digits and _.
const ENTITY_ID = /^[a-z0-9_]+\.[a-z0-9_]+$/;

// The entity ID of a selector option, or null for a device, a Label or anything else.
export function entityIdOf(option) {
  if (!option || option.kind === "label" || option.kind === "device") {
    return null;
  }
  const id = typeof option.id === "string" ? option.id : "";
  return ENTITY_ID.test(id) ? id : null;
}

// An entity's native icon, decorative beside its visible name, with ``fallback`` (the
// selector's existing bundled icon) shown until the panel has handed ha-state-icon the
// entity's state object and Home Assistant has registered the element. Anything that is
// not an entity returns the fallback unchanged.
export function entityIcon(option, size, fallback) {
  const entityId = entityIdOf(option);
  if (!entityId) {
    return fallback;
  }
  return html`<span class="entity-icon" style="--mdc-icon-size: ${size}px; width: ${size}px; height: ${size}px" aria-hidden="true"><${raw(ENTITY_ICON_TAG)} data-entity-id="${entityId}"></${raw(ENTITY_ICON_TAG)}><span class="entity-fallback">${fallback}</span></span>`;
}

// Hands each ha-state-icon under ``root`` its entity's current Home Assistant state
// object, or takes it away when Home Assistant no longer has one. Only changed objects are
// set, so a state change updates just that entity's icon. Returns how many icons have a
// state object (for tests). Safe before Home Assistant registers ha-state-icon: the custom
// element keeps the property and reads it when it upgrades.
export function hydrateEntityIcons(root, states) {
  if (!root || typeof root.querySelectorAll !== "function") {
    return 0;
  }
  let native = 0;
  for (const element of root.querySelectorAll(`${ENTITY_ICON_TAG}[data-entity-id]`)) {
    const stateObj = states?.[element.dataset.entityId];
    const wrapper = element.parentElement;
    // Set before Home Assistant registered the element, the value is the element's own
    // property and hides its setter; hand it over again through the setter once upgraded.
    if (Object.hasOwn(element, "stateObj") && "stateObj" in Object.getPrototypeOf(element)) {
      const kept = element.stateObj;
      delete element.stateObj;
      element.stateObj = kept;
    }
    if (stateObj && typeof stateObj === "object") {
      if (element.stateObj !== stateObj) {
        element.stateObj = stateObj;
      }
      wrapper?.setAttribute("data-native", "");
      native += 1;
    } else {
      if (element.stateObj !== undefined) {
        element.stateObj = undefined;
      }
      wrapper?.removeAttribute("data-native");
    }
  }
  return native;
}

// Styles for entityIcon(), included in the panel's shadow root. ha-state-icon is shown
// only when it has a state object and is registered; otherwise only the bundled icon is.
export const ENTITY_ICON_STYLE = `
.entity-icon { display: inline-grid; place-items: center; flex: none; line-height: 0; }
.entity-icon > * { grid-area: 1 / 1; }
.entity-icon > ha-state-icon { display: none; color: inherit; }
.entity-icon[data-native] > ha-state-icon:defined { display: inline-flex; }
.entity-icon[data-native] > ha-state-icon:defined ~ .entity-fallback { display: none; }
.entity-fallback { display: inline-grid; place-items: center; }
`;

const reported = new Set();

function reportOnce(key, message, log = globalThis.console) {
  if (reported.has(key)) {
    return;
  }
  reported.add(key);
  log?.info?.(`BehavesWell Core: ${message}`);
}

// Watches, once per page, whether Home Assistant registers ha-state-icon: one
// whenDefined() promise and one bounded timer, cleared when the element arrives. Home
// Assistant loads the element with some of its own pages, not with every page, so on a
// fresh load straight into BehavesWell it may arrive only after another Home Assistant
// page has been opened; until then the bundled icons are the safe fallback. Reported once,
// as information. Returns the state for tests: "ready", "pending", "missing" or
// "unavailable".
let watch = null;
export function watchEntityIconRenderer(env = globalThis) {
  if (watch) {
    return watch.state;
  }
  const registry = env.customElements;
  const log = env.console;
  watch = { state: "pending", timer: null, env };
  if (!registry || typeof registry.whenDefined !== "function") {
    watch.state = "unavailable";
    reportOnce("unavailable", "custom elements are unavailable; resource selectors show bundled icons.", log);
    return watch.state;
  }
  if (registry.get(ENTITY_ICON_TAG)) {
    watch.state = "ready";
    return watch.state;
  }
  const current = watch;
  current.timer = env.setTimeout(() => {
    current.timer = null;
    if (current.state === "pending") {
      current.state = "missing";
      reportOnce(
        "missing",
        `Home Assistant has not registered ${ENTITY_ICON_TAG} on this page yet; resource selectors show bundled icons until it does.`,
        log,
      );
    }
  }, ENTITY_RENDERER_GRACE_MS);
  registry.whenDefined(ENTITY_ICON_TAG).then(() => {
    current.state = "ready";
    if (current.timer !== null) {
      env.clearTimeout(current.timer);
      current.timer = null;
    }
  });
  return watch.state;
}

// Calls ``callback`` once, when Home Assistant registers ha-state-icon (at once if it
// already has), so the panel hands every icon its state object through the element's own
// setter. One promise per caller; nothing is retried. Returns the promise, or null without
// a custom-element registry.
export function whenEntityIconRenderer(callback, env = globalThis) {
  const registry = env.customElements;
  if (!registry || typeof registry.whenDefined !== "function") {
    return null;
  }
  return registry.whenDefined(ENTITY_ICON_TAG).then(() => callback());
}

// Test support only: forget the page-level watch and the once-only reports.
export function resetEntityIconDiagnostics() {
  if (watch?.timer != null) {
    watch.env.clearTimeout(watch.timer);
  }
  watch = null;
  reported.clear();
}
