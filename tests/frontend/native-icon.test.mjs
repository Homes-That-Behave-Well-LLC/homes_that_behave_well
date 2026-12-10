// The native icon adapter (Issue #226; DL-175, DL-176): Home Assistant's ha-icon draws
// native icon identifiers on the approved surfaces only, with a bounded interim fallback
// and once-only diagnostics. Synthetic data only.

import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

import {
  NATIVE_ICON_STYLE,
  NATIVE_ICON_TAG,
  NATIVE_RENDERER_GRACE_MS,
  iconIdentifier,
  nativeIcon,
  resetNativeIconDiagnostics,
  watchNativeRenderer,
} from "../../custom_components/htbw/frontend/area-icon.js";

const FRONTEND = new URL("../../custom_components/htbw/frontend/", import.meta.url);
const text = (markup) => String(markup?.value ?? markup);

// A browser stand-in: a custom-element registry whose ha-icon can arrive late, timers
// that are counted, and a console that records warnings.
function environment({ defined = false, registry = true } = {}) {
  const env = { warnings: [], timers: new Map(), cleared: 0, nextTimer: 1, whenDefinedCalls: 0 };
  let resolveDefined;
  const definedPromise = new Promise((resolve) => {
    resolveDefined = resolve;
  });
  env.console = { warn: (message) => env.warnings.push(message) };
  env.setTimeout = (fn, ms) => {
    const id = env.nextTimer++;
    env.timers.set(id, { fn, ms });
    return id;
  };
  env.clearTimeout = (id) => {
    if (env.timers.delete(id)) {
      env.cleared += 1;
    }
  };
  env.fire = () => {
    for (const [id, { fn }] of [...env.timers]) {
      env.timers.delete(id);
      fn();
    }
  };
  if (registry) {
    let isDefined = defined;
    env.customElements = {
      get: (tag) => (tag === NATIVE_ICON_TAG && isDefined ? class {} : undefined),
      whenDefined: (tag) => {
        env.whenDefinedCalls += 1;
        assert.equal(tag, NATIVE_ICON_TAG);
        return isDefined ? Promise.resolve() : definedPromise;
      },
    };
    env.define = async () => {
      isDefined = true;
      resolveDefined();
      await definedPromise;
      await Promise.resolve();
    };
  }
  return env;
}

test("identifiers are Home Assistant's own prefix:name values; anything else is not an icon", () => {
  for (const ok of ["mdi:sofa-single", "mdi:home-floor-0", "hass:sofa", "phu:my.icon", "mdi:numeric-1"]) {
    assert.equal(iconIdentifier(ok), ok, ok);
  }
  for (const bad of [null, undefined, 42, "", "sofa", "mdi:", ":sofa", "mdi:__proto__", "mdi:so fa", 'mdi:a"b', "mdi:<x>"]) {
    assert.equal(iconIdentifier(bad), null, String(bad));
  }
});

test("a native icon is ha-icon with its identifier, plus a bundled or given interim icon", () => {
  resetNativeIconDiagnostics();
  const inCatalog = text(nativeIcon("mdi:sofa-single", 32, "GENERIC"));
  assert.match(inCatalog, /^<span class="native-icon" data-icon="mdi:sofa-single" style="--mdc-icon-size: 32px; width: 32px; height: 32px" aria-hidden="true"><ha-icon icon="mdi:sofa-single"><\/ha-icon><span class="native-fallback"><svg class="mdi" viewBox="0 0 24 24" width="32" height="32"/);
  assert.ok(!inCatalog.includes("GENERIC"), "the bundled icon is the interim when the panel ships it");
  const outside = text(nativeIcon("mdi:unicorn-variant", 40, "GENERIC"));
  assert.match(outside, /<ha-icon icon="mdi:unicorn-variant"><\/ha-icon><span class="native-fallback">GENERIC<\/span><\/span>$/);
  // No interim at all when the caller gives none and the panel does not ship the icon.
  assert.equal(text(nativeIcon("mdi:unicorn-variant", 24)).includes("native-fallback"), false);
});

test("no configured icon, or an invalid one, returns the fallback and never reaches ha-icon", () => {
  resetNativeIconDiagnostics();
  const warnings = [];
  const original = console.warn;
  console.warn = (message) => warnings.push(message);
  try {
    assert.equal(nativeIcon(null, 24, "GENERIC"), "GENERIC");
    assert.equal(nativeIcon("", 24, "GENERIC"), "GENERIC");
    assert.equal(warnings.length, 0, "an absent icon is not a failure");
    assert.equal(nativeIcon("not an icon", 24, "GENERIC"), "GENERIC");
    assert.equal(nativeIcon("not an icon", 24, "GENERIC"), "GENERIC");
    assert.equal(nativeIcon("also bad", 24, "GENERIC"), "GENERIC");
    assert.equal(warnings.length, 2, "one console report per invalid identifier, never repeated");
    assert.match(warnings[0], /^BehavesWell Core: "not an icon" is not a Home Assistant icon identifier/);
  } finally {
    console.warn = original;
  }
});

test("CSS shows the interim icon only until ha-icon is registered, then only ha-icon", () => {
  assert.match(NATIVE_ICON_STYLE, /\.native-icon > ha-icon:not\(:defined\) \{ display: none; \}/);
  assert.match(NATIVE_ICON_STYLE, /\.native-icon > ha-icon:defined ~ \.native-fallback \{ display: none; \}/);
  const panel = readFileSync(new URL("htbw-panel.js", FRONTEND), "utf8");
  assert.match(panel, /\$\{NATIVE_ICON_STYLE\}/, "the panel's shadow root carries the rules");
});

test("renderer already registered: ready at once, no timer, no warning", () => {
  resetNativeIconDiagnostics();
  const env = environment({ defined: true });
  assert.equal(watchNativeRenderer(env), "ready");
  assert.equal(env.timers.size, 0);
  assert.deepEqual(env.warnings, []);
});

test("renderer registered late (fresh load): one wait, the timer is cleared, no warning", async () => {
  resetNativeIconDiagnostics();
  const env = environment();
  assert.equal(watchNativeRenderer(env), "pending");
  assert.equal(env.timers.size, 1, "one bounded timer");
  assert.equal([...env.timers.values()][0].ms, NATIVE_RENDERER_GRACE_MS);
  // Calling again (another render or panel attach) adds nothing.
  assert.equal(watchNativeRenderer(env), "pending");
  assert.equal(env.whenDefinedCalls, 1);
  assert.equal(env.timers.size, 1);
  await env.define();
  assert.equal(watchNativeRenderer(env), "ready");
  assert.equal(env.timers.size, 0, "the timer is cleared: nothing left running");
  assert.equal(env.cleared, 1);
  assert.deepEqual(env.warnings, []);
});

test("renderer never registered: one report, interim icons stay; a later registration still recovers", async () => {
  resetNativeIconDiagnostics();
  const env = environment();
  watchNativeRenderer(env);
  env.fire();
  assert.equal(watchNativeRenderer(env), "missing");
  assert.equal(env.warnings.length, 1);
  assert.match(env.warnings[0], /has not registered ha-icon; showing bundled icons until it does/);
  assert.equal(env.timers.size, 0, "no retry timer");
  watchNativeRenderer(env);
  assert.equal(env.warnings.length, 1, "never repeated");
  await env.define();
  assert.equal(watchNativeRenderer(env), "ready", "the browser upgrades ha-icon whenever it arrives");
});

test("no custom-element registry: reported once as unavailable", () => {
  resetNativeIconDiagnostics();
  const env = environment({ registry: false });
  assert.equal(watchNativeRenderer(env), "unavailable");
  assert.equal(watchNativeRenderer(env), "unavailable");
  assert.equal(env.warnings.length, 1);
  assert.equal(env.timers.size, 0);
});

test("ha-icon appears only in the adapter; no other undocumented ha-* element, loader or icon file is used", () => {
  const sources = readdirSync(FRONTEND).filter((name) => name.endsWith(".js"));
  const offenders = [];
  for (const name of sources) {
    const source = readFileSync(new URL(name, FRONTEND), "utf8");
    if (name !== "area-icon.js" && /ha-icon\b/.test(source)) {
      offenders.push(`${name}: ha-icon outside the adapter`);
    }
    // Element use only: a tag, createElement, or a registry lookup. The only other ha-*
    // element in use predates DL-176: Home Assistant's menu button, with a plain fallback.
    // DL-177 separately approves ha-state-icon, written only by its own adapter.
    const uses = /<(ha-[a-z-]+)|createElement\(\s*["'](ha-[a-z-]+)|customElements\.(?:get|whenDefined)\(\s*["'](ha-[a-z-]+)/g;
    for (const match of source.matchAll(uses)) {
      const tag = match[1] ?? match[2] ?? match[3];
      const approved =
        tag === "ha-menu-button" ||
        (tag === NATIVE_ICON_TAG && name === "area-icon.js") ||
        (tag === "ha-state-icon" && name === "entity-icon.js");
      if (!approved) {
        offenders.push(`${name}: ${tag}`);
      }
    }
    if (/static\/mdi|iconMetadata|iconList\.json|hass-icon-db|customIcons/.test(source)) {
      offenders.push(`${name}: Home Assistant's private icon files or caches`);
    }
  }
  assert.deepEqual(offenders, []);
});
