// Native entity icons in the Devices & Capabilities resource selectors (Issue #226;
// DL-175, DL-177): Home Assistant's ha-state-icon resolves and draws each entity's own
// icon from its real state object, through one isolated adapter, on the two approved
// surfaces only, with the existing bundled icon as the fallback. Synthetic data only.

import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

import { combobox, iconName, mdiIcon, resourceIcon } from "../../custom_components/htbw/frontend/combobox.js";
import {
  ENTITY_ICON_STYLE,
  ENTITY_ICON_TAG,
  ENTITY_RENDERER_GRACE_MS,
  entityIcon,
  entityIdOf,
  hydrateEntityIcons,
  resetEntityIconDiagnostics,
  watchEntityIconRenderer,
  whenEntityIconRenderer,
} from "../../custom_components/htbw/frontend/entity-icon.js";
import { renderVocabularyEditor } from "../../custom_components/htbw/frontend/vocabulary.js";

const FRONTEND = new URL("../../custom_components/htbw/frontend/", import.meta.url);
const text = (markup) => String(markup?.value ?? markup);
const nativeIds = (markup) => [...text(markup).matchAll(/<ha-state-icon data-entity-id="([^"]+)"><\/ha-state-icon>/g)].map((m) => m[1]);

// --- Markup -------------------------------------------------------------------------

test("only entity IDs reach ha-state-icon; devices, Labels and anything else do not", () => {
  assert.equal(entityIdOf({ id: "light.den", kind: "entity", domain: "light" }), "light.den");
  assert.equal(entityIdOf({ id: "sensor.den_co2" }), "sensor.den_co2");
  assert.equal(entityIdOf({ id: "0123abcd", kind: "device", domain: null }), null);
  assert.equal(entityIdOf({ id: "light.den", kind: "device" }), null);
  assert.equal(entityIdOf({ id: "lamps", kind: "label" }), null);
  for (const id of ["", "light", "Light.Den", "light.den lamp", 'light.x"><script>', null, 7]) {
    assert.equal(entityIdOf({ id }), null, String(id));
  }
  assert.equal(entityIdOf(null), null);
});

test("an entity icon is ha-state-icon for that entity beside the bundled fallback", () => {
  const markup = text(entityIcon({ id: "cover.den_blind" }, 24, "FALLBACK"));
  assert.equal(
    markup,
    '<span class="entity-icon" style="--mdc-icon-size: 24px; width: 24px; height: 24px" aria-hidden="true"><ha-state-icon data-entity-id="cover.den_blind"></ha-state-icon><span class="entity-fallback">FALLBACK</span></span>',
  );
  // Nothing about the icon itself is written: no icon, state or domain attribute, so Home
  // Assistant's own precedence decides, and an explicit icon is never overridden.
  assert.ok(!/ icon=|stateobj|state-value|domain=/i.test(markup));
  assert.equal(entityIcon({ id: "dev-1", kind: "device" }, 24, "FALLBACK"), "FALLBACK");
});

test("the bundled fallback is today's icon: domain, else capability, else generic", () => {
  const bulb = text(mdiIcon(iconName({ id: "switch.fan", domain: "switch" }, "lighting"), 24));
  assert.ok(text(resourceIcon({ id: "switch.fan", domain: "switch" }, "lighting")).includes(`<span class="entity-fallback">${bulb}</span>`));
  // A device keeps the generic device or capability icon; nothing is invented for it.
  const device = { id: "0123abcd", kind: "device", domain: null };
  assert.equal(text(resourceIcon(device, "interface")), text(mdiIcon("tablet", 24)));
  assert.equal(text(resourceIcon(device, null)), text(mdiIcon("devices", 24)));
});

test("CSS shows ha-state-icon only with a state object and once registered; never both icons", () => {
  assert.match(ENTITY_ICON_STYLE, /\.entity-icon > ha-state-icon \{ display: none; color: inherit; \}/);
  assert.match(ENTITY_ICON_STYLE, /\.entity-icon\[data-native\] > ha-state-icon:defined \{ display: inline-flex; \}/);
  assert.match(ENTITY_ICON_STYLE, /\.entity-icon\[data-native\] > ha-state-icon:defined ~ \.entity-fallback \{ display: none; \}/);
  // Both icons share one grid cell: the row's geometry does not change between them.
  assert.match(ENTITY_ICON_STYLE, /\.entity-icon > \* \{ grid-area: 1 \/ 1; \}/);
});

// --- State objects ------------------------------------------------------------------

// A DOM stand-in: ha-state-icon elements (not yet upgraded: plain objects whose stateObj
// is an ordinary property, as a browser keeps it) inside wrappers that record attributes.
function root(ids) {
  const elements = ids.map((id) => {
    const attributes = new Set();
    const wrapper = {
      setAttribute: (name) => attributes.add(name),
      removeAttribute: (name) => attributes.delete(name),
      attributes,
    };
    const element = { dataset: { entityId: id }, parentElement: wrapper, sets: 0 };
    let value;
    Object.defineProperty(element, "stateObj", {
      get: () => value,
      set: (next) => {
        element.sets += 1;
        value = next;
      },
    });
    return element;
  });
  return {
    elements,
    querySelectorAll(selector) {
      assert.equal(selector, `${ENTITY_ICON_TAG}[data-entity-id]`);
      return elements;
    },
  };
}

const stateOf = (entity_id, state, attributes = {}) => Object.freeze({ entity_id, state, attributes: Object.freeze(attributes), context: { id: "c" } });

test("each icon gets its entity's own Home Assistant state object, unchanged and uncopied", () => {
  // A multifunction device: one device, several entities, each with its own icon source.
  const states = {
    "sensor.den_air_temperature": stateOf("sensor.den_air_temperature", "21.5", { device_class: "temperature" }),
    "sensor.den_air_humidity": stateOf("sensor.den_air_humidity", "48", { device_class: "humidity" }),
    "sensor.den_air_co2": stateOf("sensor.den_air_co2", "640", { device_class: "carbon_dioxide" }),
    "sensor.den_air_noise": stateOf("sensor.den_air_noise", "38", { icon: "mdi:ear-hearing" }),
    "media_player.den_air": stateOf("media_player.den_air", "unavailable", { friendly_name: "Den air" }),
    "light.den_air_ring": stateOf("light.den_air_ring", "unknown", {}),
  };
  const dom = root(Object.keys(states));
  assert.equal(hydrateEntityIcons(dom, states), 6);
  for (const element of dom.elements) {
    // Identity: the very object Home Assistant holds, so its icon, translation key, device
    // class and state are Home Assistant's own; nothing is fabricated or merged.
    assert.equal(element.stateObj, states[element.dataset.entityId]);
    assert.ok(element.parentElement.attributes.has("data-native"));
  }
  // An explicit icon stays in the state object, for Home Assistant to prefer.
  assert.equal(dom.elements[3].stateObj.attributes.icon, "mdi:ear-hearing");
});

test("unavailable and unknown entities keep their real state; ha-state-icon handles them", () => {
  const states = { "light.den": stateOf("light.den", "unavailable"), "cover.den": stateOf("cover.den", "unknown") };
  const dom = root(["light.den", "cover.den"]);
  hydrateEntityIcons(dom, states);
  assert.equal(dom.elements[0].stateObj.state, "unavailable");
  assert.equal(dom.elements[1].stateObj.state, "unknown");
});

test("no state object (removed, disabled, not loaded): the bundled fallback, no invented state", () => {
  const dom = root(["light.removed"]);
  assert.equal(hydrateEntityIcons(dom, {}), 0);
  assert.equal(dom.elements[0].stateObj, undefined);
  assert.equal(dom.elements[0].sets, 0);
  assert.ok(!dom.elements[0].parentElement.attributes.has("data-native"));
  // Removed after it was shown: the state object is taken away and the fallback returns.
  const later = root(["light.den"]);
  hydrateEntityIcons(later, { "light.den": stateOf("light.den", "on") });
  hydrateEntityIcons(later, {});
  assert.equal(later.elements[0].stateObj, undefined);
  assert.ok(!later.elements[0].parentElement.attributes.has("data-native"));
  // No hass yet, or no DOM (unit tests): nothing happens.
  assert.equal(hydrateEntityIcons(root(["light.den"]), undefined), 0);
  assert.equal(hydrateEntityIcons(null, {}), 0);
  assert.equal(hydrateEntityIcons({}, {}), 0);
});

test("updates set only changed state objects: no duplicate work on every hass update", () => {
  const on = stateOf("light.den", "on");
  const dom = root(["light.den", "light.den"]);
  hydrateEntityIcons(dom, { "light.den": on });
  hydrateEntityIcons(dom, { "light.den": on });
  assert.deepEqual(dom.elements.map((e) => e.sets), [1, 1]);
  const off = stateOf("light.den", "off");
  hydrateEntityIcons(dom, { "light.den": off });
  assert.deepEqual(dom.elements.map((e) => e.sets), [2, 2]);
  assert.equal(dom.elements[0].stateObj, off);
});

// --- Registration (fresh load) ------------------------------------------------------

function environment({ defined = false, registry = true } = {}) {
  const env = { infos: [], warnings: [], timers: new Map(), cleared: 0, nextTimer: 1, whenDefinedCalls: 0 };
  let resolveDefined;
  const definedPromise = new Promise((resolve) => {
    resolveDefined = resolve;
  });
  env.console = { info: (m) => env.infos.push(m), warn: (m) => env.warnings.push(m) };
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
      get: (tag) => (tag === ENTITY_ICON_TAG && isDefined ? class {} : undefined),
      whenDefined: (tag) => {
        env.whenDefinedCalls += 1;
        assert.equal(tag, ENTITY_ICON_TAG);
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

test("ha-state-icon already registered: ready at once, no timer, no report", () => {
  resetEntityIconDiagnostics();
  const env = environment({ defined: true });
  assert.equal(watchEntityIconRenderer(env), "ready");
  assert.equal(env.timers.size, 0);
  assert.equal(env.whenDefinedCalls, 0);
  assert.deepEqual([...env.infos, ...env.warnings], []);
});

test("registered late (fresh load): one wait, the timer is cleared, nothing reported", async () => {
  resetEntityIconDiagnostics();
  const env = environment();
  assert.equal(watchEntityIconRenderer(env), "pending");
  assert.equal(watchEntityIconRenderer(env), "pending", "a second panel connection adds nothing");
  assert.equal(env.whenDefinedCalls, 1);
  assert.equal(env.timers.size, 1);
  assert.equal([...env.timers.values()][0].ms, ENTITY_RENDERER_GRACE_MS);
  await env.define();
  assert.equal(watchEntityIconRenderer(env), "ready");
  assert.equal(env.timers.size, 0);
  assert.equal(env.cleared, 1);
  assert.deepEqual([...env.infos, ...env.warnings], []);
});

test("never registered: one information report, fallback stays; a later registration recovers", async () => {
  resetEntityIconDiagnostics();
  const env = environment();
  watchEntityIconRenderer(env);
  env.fire();
  assert.equal(watchEntityIconRenderer(env), "missing");
  assert.equal(env.infos.length, 1);
  assert.match(env.infos[0], /^BehavesWell Core: Home Assistant has not registered ha-state-icon on this page yet/);
  assert.deepEqual(env.warnings, [], "an expected state on direct loads, so not a warning");
  env.fire();
  watchEntityIconRenderer(env);
  assert.equal(env.infos.length, 1, "reported once");
  await env.define();
  assert.equal(watchEntityIconRenderer(env), "ready", "the browser upgrades ha-state-icon whenever it arrives");
  assert.equal(env.whenDefinedCalls, 1, "no retry");
});

test("no custom-element registry: reported once as unavailable", () => {
  resetEntityIconDiagnostics();
  const env = environment({ registry: false });
  assert.equal(watchEntityIconRenderer(env), "unavailable");
  assert.equal(watchEntityIconRenderer(env), "unavailable");
  assert.equal(env.infos.length, 1);
  resetEntityIconDiagnostics();
});

// --- Surfaces -----------------------------------------------------------------------

const CANDIDATES = [
  { id: "light.den", kind: "entity", domain: "light", label: "Den", in_scope: true, available: true },
  { id: "switch.den_lamp", kind: "entity", domain: "switch", label: "Den lamp", in_scope: true, available: true },
];

test("resource selectors: options and the selected value show native icons; others do not", () => {
  const picker = text(combobox({ key: "gt:0", label: "L", placeholder: "P", options: CANDIDATES, capability: "lighting", empty: "", resourceIcons: true }));
  assert.deepEqual(nativeIds(picker), ["light.den", "switch.den_lamp"]);
  // Everything else about each option is unchanged: role, value, search text and name.
  assert.match(picker, /<li role="option" id="combo-gt-0-0" aria-selected="false" data-combo-option="gt:0" data-value="light\.den" data-search="den  light\.den"><span class="entity-icon"[^>]*><ha-state-icon data-entity-id="light\.den"><\/ha-state-icon><span class="entity-fallback"><svg class="mdi"/);
  const row = text(
    combobox({
      key: "gr:0:0",
      label: "Replace Den",
      placeholder: "P",
      options: CANDIDATES,
      capability: "lighting",
      empty: "",
      selected: { id: "light.den", label: "Den" },
      icon: "lightbulb",
      resourceIcons: true,
      iconOption: CANDIDATES[0],
      clear: { label: "Clear Den", action: "remove-group-target", group: 0, row: 0 },
    }),
  );
  assert.match(row, /^<div class="combo combo-single combo-picker"[^>]*>\n<span class="combo-field picker-field"><span class="entity-icon"[^>]*><ha-state-icon data-entity-id="light\.den">/);
  assert.match(row, /class="icon-button picker-clear"[\s\S]*class="icon-button picker-open"/, "gray X and arrow unchanged");
  // Room Interaction, Room Environment and Label selectors do not opt in: bundled icons.
  const plain = text(combobox({ key: "role:x", label: "L", placeholder: "P", options: CANDIDATES, capability: "lighting", empty: "", selected: null }));
  assert.deepEqual(nativeIds(plain), []);
  assert.ok(!plain.includes("entity-icon"));
});

test("Devices & Capabilities cards: candidate and assigned rows use native icons", () => {
  const place = {
    capability_ids: ["lighting", "interface"],
    capability_kinds: { lighting: "entity", interface: "device" },
    labels: [],
    capabilities: {
      lighting: CANDIDATES.map((c) => ({ ...c, exists: true })),
      interface: [{ id: "0123abcd", kind: "device", domain: null, label: "Wall tablet", in_scope: true, available: true, exists: true }],
    },
    vocabulary: [],
  };
  const groups = [
    { name: "Lights", capability: "lighting", targets: ["light.den"], labels: [] },
    { name: "Tablet", capability: "interface", targets: [], labels: [] },
  ];
  const view = text(renderVocabularyEditor(place, { showAll: {} }, groups, ""));
  // The assigned row: its own icon, then its replacement choices; then the adder's choices.
  const row = view.slice(view.indexOf('<li class="assigned-row">'), view.indexOf("</li></ul>"));
  assert.match(row, /^<li class="assigned-row"><div class="combo combo-single combo-picker" data-combo="gr:0:0"[^>]*>\n<span class="combo-field picker-field"><span class="entity-icon"[^>]*><ha-state-icon data-entity-id="light\.den">/);
  assert.deepEqual(nativeIds(row), ["light.den", "light.den", "switch.den_lamp"]);
  const adder = view.slice(view.indexOf('data-combo="gt:0"'));
  assert.equal(nativeIds(adder)[0], "switch.den_lamp");
  // The device candidate keeps the generic device-family icon; nothing is invented.
  const tablet = view.slice(view.indexOf('data-combo="gt:1"'));
  assert.ok(tablet.includes(`data-value="0123abcd" data-search="wall tablet  0123abcd">${text(mdiIcon("tablet", 24))}`));
  assert.deepEqual(nativeIds(tablet), []);
});

test("ha-state-icon is written only by its adapter, used only by the approved surfaces", () => {
  const sources = readdirSync(FRONTEND).filter((name) => name.endsWith(".js"));
  for (const name of sources) {
    const source = readFileSync(new URL(name, FRONTEND), "utf8");
    if (name !== "entity-icon.js") {
      assert.ok(!/["'`<]ha-state-icon/.test(source), `${name} writes ha-state-icon`);
    }
    // Home Assistant's icon translations, icon files and loaders are never used directly.
    assert.ok(!/frontend\/get_icons|get_icons|getPlatformIcons|getComponentIcons|icon_translations|static\/mdi|iconMetadata/.test(source), `${name} uses private icon data`);
    const optIns = source.match(/resourceIcons: true/g)?.length ?? 0;
    assert.equal(optIns, name === "vocabulary.js" ? 2 : 0, `${name}: resource icons opted in outside Devices & Capabilities`);
  }
  const imports = sources.filter((name) => /from "\.\/entity-icon\.js"/.test(readFileSync(new URL(name, FRONTEND), "utf8")));
  // places.js: the Room Environment extension (selected-source icons) only.
  assert.deepEqual(imports.sort(), ["combobox.js", "htbw-panel.js", "places.js"]);
  assert.match(readFileSync(new URL("places.js", FRONTEND), "utf8"), /import \{ entityIcon \} from "\.\/entity-icon\.js";/);
  // The DL-176 adapter is untouched by this approval.
  assert.ok(!readFileSync(new URL("area-icon.js", FRONTEND), "utf8").includes("state-icon"));
});

test("a state object set before registration reaches the element's setter once it upgrades", async () => {
  // Before the upgrade the value is an own property; afterwards the class's setter must see it.
  class Upgraded {
    set stateObj(value) {
      this.received = value;
    }
    get stateObj() {
      return this.received;
    }
  }
  const attributes = new Set();
  const element = { dataset: { entityId: "light.den" }, parentElement: { setAttribute: (n) => attributes.add(n), removeAttribute: (n) => attributes.delete(n) } };
  const on = stateOf("light.den", "on");
  const dom = { querySelectorAll: () => [element] };
  hydrateEntityIcons(dom, { "light.den": on });
  assert.equal(element.stateObj, on);
  Object.setPrototypeOf(element, Upgraded.prototype);
  hydrateEntityIcons(dom, { "light.den": on });
  assert.equal(element.received, on, "handed over through the setter");
  assert.ok(!Object.hasOwn(element, "stateObj"));
  // The panel's single wait for registration: one whenDefined call, one callback.
  resetEntityIconDiagnostics();
  const env = environment();
  let calls = 0;
  const waiting = whenEntityIconRenderer(() => (calls += 1), env);
  assert.equal(calls, 0);
  await env.define();
  await waiting;
  assert.equal(calls, 1);
  assert.equal(env.whenDefinedCalls, 1);
  assert.equal(whenEntityIconRenderer(() => {}, environment({ registry: false })), null);
});
