// Room Setup saves keep the household where they are (Issue #226, Slice 2 remediation).
//
// Drives the real panel element with minimal browser stand-ins and a scripted
// Home Assistant connection: every save stays on the selected Place's Room Setup, never
// navigates, keeps the other cards' unsaved input, survives the integration reload that a
// Room save causes, and keeps the household's input when a save fails.

import assert from "node:assert/strict";
import { test } from "node:test";
import { colorText, hexOf, hsOf } from "../../custom_components/htbw/frontend/light-levels.js";

class FakeRoot {
  constructor() {
    this.html = "";
  }
  addEventListener() {}
  set innerHTML(value) {
    this.html = value;
  }
  get innerHTML() {
    return this.html;
  }
  getElementById() {
    return null;
  }
  querySelector() {
    return null;
  }
  querySelectorAll() {
    return [];
  }
}

let Panel = null;
let navigations = 0;
globalThis.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = new FakeRoot();
    return this.shadowRoot;
  }
  get isConnected() {
    return true;
  }
  dispatchEvent() {}
};
globalThis.customElements = {
  get: () => Panel ?? undefined,
  define: (_name, constructor) => {
    Panel = constructor;
  },
};
let lastPath = null;
let restored = [];
globalThis.history = {
  pushState: (_state, _title, path) => (navigations++, (lastPath = path)),
  replaceState: (_state, _title, path) => restored.push(path),
};
// The browser window: location-changed announcements and the beforeunload warning.
const unloadListeners = new Map();
globalThis.window = {
  dispatchEvent: () => {},
  addEventListener: (type, listener) => unloadListeners.set(type, listener),
  removeEventListener: (type, listener) => unloadListeners.get(type) === listener && unloadListeners.delete(type),
};
globalThis.CSS = { escape: (value) => String(value) };
// A minimal element for click events: closest() over its own attributes only.
globalThis.Element = class {
  constructor(attributes = {}) {
    this.attributes = attributes;
    this.dataset = Object.fromEntries(
      Object.entries(attributes)
        .filter(([name]) => name.startsWith("data-"))
        .map(([name, value]) => [name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase()), value]),
    );
  }
  getAttribute(name) {
    return this.attributes[name] ?? null;
  }
  closest(selector) {
    const tag = selector.match(/^(\w+)?/)[1];
    const attrs = [...selector.matchAll(/\[([\w-]+)\]/g)].map((m) => m[1]);
    const classes = [...selector.matchAll(/\.([\w-]+)/g)].map((m) => m[1]);
    const own = (this.attributes.class ?? "").split(" ");
    const ok =
      (!tag || this.attributes.tag === tag) &&
      attrs.every((a) => a in this.attributes) &&
      classes.every((c) => own.includes(c));
    return ok ? this : null;
  }
  matches(selector) {
    return selector.split(",").some((part) => this.closest(part.trim()) === this);
  }
};
const click = (panel, attributes) =>
  panel._onClick({ target: new Element(attributes), button: 0, defaultPrevented: false, preventDefault() {} });

await import(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url).href);
const { LEAVE } = await import(new URL("../../custom_components/htbw/frontend/unsaved-changes.js", import.meta.url).href);

// The shared "Unsaved changes" dialog (DL-223), answered by the test in order; Keep
// editing when no answer is left. Returns what the panel asked of it.
function answering(panel, ...answers) {
  const log = [];
  panel._guard._dialog = {
    ask: async () => (log.push("ask"), answers.shift() ?? LEAVE.KEEP),
    saving: (on) => log.push(on ? "saving" : "idle"),
    close: () => log.push("close"),
  };
  return log;
}

// Room Interaction and Room Environment as the backend projects them (DL-171).
const role = (capability, candidates = [], selected = null) => ({ candidates, selected, source: { capability } });
const one = (capability, field, id, label) => role(capability, [{ field, id, label, exists: true }], { field, id });
const CURRENT = {
  voice_input: ["assist_satellite.dev_voice"],
  voice_input_devices: [],
  spoken_response_output: ["media_player.office_sonos"],
  spoken_response_output_devices: [],
  music: [],
  music_devices: [],
  interface: ["dev-ipad"],
  physical_remote: [],
  physical_remote_devices: [],
};
const T1 = { id: "sensor.den_t", label: "Den temperature", exists: true, available: true, value: "21", unit: "°C" };
const T2 = { id: "sensor.den_t2", label: "Den presence temperature", exists: true, available: true, value: "22", unit: "°C" };

function den(vocabulary = []) {
  return {
    kind: "area",
    area_id: "den",
    area: { area_id: "den", name: "Den" },
    stale: false,
    name: "Den",
    merged: null,
    room: { configured: true, readable: true, functions: {}, references: [] },
    commissioning: { vocabulary: vocabulary.length, resources: 0, missing: 0 },
    current: structuredClone(CURRENT),
    capability_kinds: { media: "entity", lighting: "entity", interface: "device" },
    capabilities: { lighting: [{ id: "light.den_lamp", label: "Den lamp", in_area: true, exists: true, available: true }] },
    capability_ids: ["lighting", "media"],
    labels: [],
    vocabulary,
    interaction: {
      voice_input: one("voice_assistant", "voice_input", "assist_satellite.dev_voice", "Voice Assistant - DEV"),
      spoken_response_output: one("media", "spoken_response_output", "media_player.office_sonos", "Tom's Office Sonos"),
      music: one("media", "music", "media_player.office_sonos", "Tom's Office Sonos"),
      interface: one("interface", "interface", "dev-ipad", "Tom's iPad Air"),
      physical_remote: role("remote"),
    },
    environment: {
      mode: "native",
      can_change: true,
      purposes: {
        // Two commissioned sources; the native setting is one of them, so it is in use.
        temperature: { selected: T1, count: 2, candidates: [{ ...T1, settable: true }, { ...T2, settable: true }], native: T1 },
        humidity: { selected: null, count: 0, candidates: [], native: null },
      },
      others: {},
    },
  };
}

const POSTURES = [
  { posture_id: "awake", name: "Awake" },
  { posture_id: "night", name: "Night" },
  { posture_id: "posture~n1", name: "Nap" },
];
const LAMPS = [{ name: "Lamps", capability: "lighting", targets: [{ id: "light.den_lamp", label: "Den lamp", exists: true, available: true }] }];
const SPEAKERS = { name: "Speakers", capability: "media", targets: [{ id: "media_player.office_sonos", label: "Tom's Office Sonos", exists: true, available: true }] };

// A scripted connection: the stored Place, and the writes the panel sends.
function connection({ failWrite = null, failRefresh = 0, vocabulary = [] } = {}) {
  const state = {
    place: den(vocabulary),
    calls: [],
    refreshFailures: failRefresh,
    // Room Posture (DL-236) as the backend sends it for this user.
    posture: { supported: true, readable: true, enabled: false },
    failPosture: null,
  };
  state.hass = {
    callWS: async (msg) => {
      state.calls.push(msg);
      if (msg.type === "htbw/app/info") {
        return { version: "test", is_admin: true, person_id: null };
      }
      if (msg.type === "htbw/places/get") {
        if (state.saved && state.refreshFailures > 0) {
          state.refreshFailures -= 1;
          throw { code: "not_loaded" }; // The entry is reloading.
        }
        return { ...structuredClone(state.place), posture: structuredClone(state.posture) };
      }
      if (msg.type === "htbw/places/postures/setup") {
        state.posture = msg.enabled
          ? { supported: true, readable: true, enabled: true, can_view: true, can_control: true, current: null, options: POSTURES }
          : { supported: true, readable: true, enabled: false };
        return structuredClone(state.posture);
      }
      if (msg.type === "htbw/places/postures/set") {
        if (state.failPosture) {
          throw { code: state.failPosture };
        }
        const chosen = POSTURES.find((o) => o.posture_id === msg.posture_id);
        state.posture = { ...state.posture, current: { ...chosen, at: "2026-01-01T00:00:00+00:00" } };
        return structuredClone(state.posture);
      }
      if (msg.type === "htbw/places/lights/set") {
        if (state.failLight) {
          throw { code: state.failLight };
        }
        const changed = msg.hs ? { color: { hs: msg.hs } } : { level: msg.level };
        state.place.lights.lights = state.place.lights.lights.map((l) => (l.id === msg.light ? { ...l, ...changed } : l));
        return structuredClone(state.place.lights);
      }
      if (msg.type === "htbw/places/volumes/set") {
        if (state.failVolume) {
          throw { code: state.failVolume };
        }
        state.place.volumes = { ...state.place.volumes, [msg.volume]: msg.value };
        return structuredClone(state.place.volumes);
      }
      if (msg.type === "htbw/rooms/update" || msg.type === "config/area_registry/update") {
        if (failWrite) {
          throw failWrite;
        }
        state.saved = true;
        if (msg.vocabulary) {
          state.place = den(msg.vocabulary.map((g) => ({ name: g.name, capability: g.capability, targets: (g.entity_ids ?? g.device_ids).map((id) => ({ id, label: id, exists: true, available: true })) })));
        }
        if (msg.temperature_entity_id) {
          const t = state.place.environment.purposes.temperature;
          t.native = t.candidates.find((c) => c.id === msg.temperature_entity_id);
          t.selected = t.native;
        }
        return { area_id: "den" };
      }
      throw new Error(`unexpected ${msg.type}`);
    },
  };
  return state;
}

const settle = async () => {
  for (let i = 0; i < 10; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 0));
  }
};
const FORM = { querySelectorAll: () => [], querySelector: () => null };

async function openDen(options) {
  const ha = connection(options);
  const panel = new Panel();
  panel.route = { prefix: "/htbw", path: "/places/den/foundation" };
  panel.hass = ha.hass;
  await settle();
  return { ha, panel, html: () => panel.shadowRoot.html };
}

test("Room Setup opens as a workspace for an administrator", async () => {
  const { panel, html } = await openDen();
  assert.ok(panel._form, "the workspace is open without an Edit step");
  assert.match(html(), /<h2 class="setup-title">Room Setup<\/h2>/);
  assert.match(html(), /id="environment-title"[\s\S]*id="interaction-title"[\s\S]*id="vocabulary-title"/);
});

test("A vocabulary card's Save stays on the Place's Room Setup and keeps the other cards' input", async () => {
  const { ha, panel, html } = await openDen();
  // Unsaved input in two other cards, and a new vocabulary entry.
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  panel._editForm(() => ({ groups: [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }] }));
  panel._saveGroup(0, FORM);
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.selections, CURRENT, "every stored reference is sent unchanged");
  assert.deepEqual(write.vocabulary, [{ name: "Lamps", capability: "lighting", entity_ids: ["light.den_lamp"] }]);
  assert.ok(!("defaults" in write) && !("function_names" in write), "Room Interaction and names are left as stored");
  assert.equal(navigations, 0, "no navigation");
  assert.equal(panel._data.key, "place:den", "still the same Place");
  assert.ok(panel._form, "the workspace stays open");
  assert.equal(panel._form.groups, null, "the draft now starts from what was saved");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "the Environment choice is kept");
  assert.match(html(), /Room Setup/);
  assert.match(html(), /id="group-0-feedback" tabindex="-1">Saved\./);
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Lamps<\/span>/, "the saved vocabulary is shown");
  assert.match(html(), /data-action="save-environment"/, "the other card still offers its own Save");
  assert.ok(!html().includes(`class="place-grid"`), "never the Places card list");
});

test("a refresh during the integration reload keeps Room Setup on screen", async () => {
  const { panel, html } = await openDen({ failRefresh: 1 });
  panel._editForm(() => ({ groups: [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }] }));
  panel._saveGroup(0, FORM);
  await settle();
  assert.equal(panel._data.key, "place:den");
  assert.match(html(), /Saved, but this page could not be refreshed\./);
  assert.match(html(), /id="interaction-title"/, "the workspace stays, with its last loaded data");
  assert.equal(navigations, 0);
});

test("a failed save keeps the household's input and stays on Room Setup", async () => {
  const { ha, panel, html } = await openDen({ failWrite: { code: "unauthorized" } });
  const draft = [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }];
  panel._editForm(() => ({ groups: draft }));
  panel._saveGroup(0, FORM);
  await settle();
  assert.deepEqual(panel._form.groups, draft, "nothing typed is lost");
  assert.equal(panel._form.pending, null);
  assert.match(html(), /id="group-0-feedback" tabindex="-1">Only a Home Assistant administrator can do this\. Nothing was changed\./);
  assert.match(html(), /data-save-group="0" >Save<\/button>/, "Save stays actionable after a failure");
  assert.equal(ha.calls.filter((c) => c.type === "htbw/places/get").length, 1, "no reload of a page that did not change");
  assert.equal(navigations, 0);
});

test("Room Interaction and Room Environment save only their own changes, then hide Save", async () => {
  const { ha, panel, html } = await openDen();
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  assert.match(html(), /data-action="save-environment"/);
  panel._saveEnvironment();
  await settle();
  const native = ha.calls.find((c) => c.type === "config/area_registry/update");
  assert.deepEqual(native, { type: "config/area_registry/update", area_id: "den", temperature_entity_id: "sensor.den_t2" }, "only the changed native field, through Home Assistant's own Area update");
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"), "no BehavesWell copy of the native setting");
  assert.deepEqual(panel._form.environment, {});
  assert.ok(!html().includes("save-environment"), "Save hides after saving");
  assert.match(html(), /id="environment-feedback" tabindex="-1">Saved\./);
  // Choosing the Room Interaction resource already in use is no change: nothing to save.
  panel._chooseRole("voice_input", "voice_input|assist_satellite.dev_voice");
  assert.deepEqual(panel._form.defaults, {});
  assert.ok(!html().includes("save-interaction"));
  assert.equal(navigations, 0);
});

// --- Remove Vocabulary persists (DL-171 §9 – §10) -----------------------------------------

test("Remove Vocabulary writes the deletion at once, then removes the group and stays", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: [...LAMPS, SPEAKERS] });
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Lamps<\/span>[\s\S]*<h4 class="group-title banner" id="group-title-\d"><span>Speakers<\/span>/);
  panel._removeGroup(0);
  assert.equal(panel._form.pending, "vocabulary", "the write is in flight; the group is still shown");
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Lamps<\/span>/);
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.vocabulary, [{ name: "Speakers", capability: "media", entity_ids: ["media_player.office_sonos"] }], "the right group, from what is saved");
  assert.deepEqual(write.selections, CURRENT, "every stored reference is kept");
  assert.equal(write.area_id, "den", "the selected Place");
  assert.ok(!("defaults" in write), "no Room Interaction write");
  assert.ok(!html().includes('<span>Lamps</span>'), "removed after the write succeeded");
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Speakers<\/span>/, "the other group stays");
  assert.match(html(), /id="vocabulary-feedback" tabindex="-1">Lamps was removed\./);
  assert.equal(navigations, 0);
  assert.equal(panel._data.key, "place:den");
  // Navigating back reads what Home Assistant stored: still removed.
  assert.deepEqual(ha.place.vocabulary.map((g) => g.name), ["Speakers"]);
});

test("Removing the last group is persisted too", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS });
  panel._removeGroup(0);
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.vocabulary, [], "an empty vocabulary is written, not skipped");
  assert.deepEqual(ha.place.vocabulary, []);
  assert.ok(!html().includes('<span>Lamps</span>'));
});

test("A refused removal keeps the group and shows the reason; never a false success", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS, failWrite: { code: "unauthorized" } });
  panel._removeGroup(0);
  await settle();
  assert.ok(ha.calls.some((c) => c.type === "htbw/rooms/update"), "the backend was asked");
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Lamps<\/span>/, "still shown: nothing was removed");
  assert.ok(!html().includes("was removed"));
  assert.match(html(), /id="vocabulary-feedback" tabindex="-1">Only a Home Assistant administrator can do this\. Nothing was changed\./);
});

test("A draft group never saved is dropped without a write", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS });
  panel._editForm((form) => ({ groups: [...form.groups, { name: "", capability: "", targets: [], labels: [] }] }));
  panel._removeGroup(1);
  await settle();
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"));
  assert.match(html(), /<h4 class="group-title banner" id="group-title-\d"><span>Lamps<\/span>/);
  assert.ok(!html().includes("New vocabulary"));
});

// --- Home Assistant conventions in Room Setup (DL-172) ------------------------------------

test("Save is disabled while saving and comes back gray after a successful save", async () => {
  const { panel, html } = await openDen({ vocabulary: LAMPS });
  assert.match(html(), /data-save-group="0" disabled>Save<\/button>/, "unchanged: gray and disabled");
  panel._chooseOption("gr:0:0", "light.den_lamp"); // choosing the same resource is no change
  assert.match(html(), /data-save-group="0" disabled>Save<\/button>/);
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "Lights" }] }));
  assert.match(html(), /data-save-group="0" >Save<\/button>/, "a valid change: blue and enabled");
  panel._saveGroup(0, FORM);
  assert.equal(panel._form.pending, "group-0");
  assert.match(html(), /data-save-group="0" disabled aria-busy="true">Saving…<\/button>/, "disabled during persistence");
  // A second press while saving sends nothing more.
  panel._saveGroup(0, FORM);
  await settle();
  assert.equal(panel._form.pending, null);
  assert.match(html(), /id="group-0-feedback" tabindex="-1">Saved\./, "success only after Home Assistant stored it");
  assert.match(html(), /data-save-group="0" disabled>Save<\/button>/, "back to gray: the saved state is the new baseline");
});

test("Save never sends an unchanged or invalid card", async () => {
  const { ha, panel } = await openDen({ vocabulary: LAMPS });
  panel._saveGroup(0, FORM);
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "" }] }));
  panel._saveGroup(0, FORM);
  await settle();
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"));
});

test("one card's Save persists only that card; another card's unsaved edit is kept", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: [...LAMPS, SPEAKERS] });
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "Lights" }, { ...form.groups[1], name: "TV" }] }));
  panel._saveGroup(0, FORM);
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.vocabulary.map((g) => g.name), ["Lights", "Speakers"], "card 1's rename is not sent");
  assert.equal(panel._form.groups[1].name, "TV", "card 1 keeps its unsaved edit");
  assert.match(html(), /data-save-group="1" >Save<\/button>/, "and its Save stays available");
  assert.equal(navigations, 0);
});

test("the gray X clears one resource from the pending card only; Save persists it", async () => {
  const two = [{ name: "Lamps", capability: "lighting", targets: [{ id: "light.den_lamp", label: "Den lamp", exists: true, available: true }, { id: "light.den_plug", label: "Lamp plug", exists: true, available: true }] }];
  const { ha, panel, html } = await openDen({ vocabulary: two });
  assert.match(html(), /aria-label="Clear Lamp plug"/);
  click(panel, { tag: "button", "data-action": "remove-group-target", "data-group": "0", "data-index": "1" });
  assert.deepEqual(panel._form.groups[0].targets, ["light.den_lamp"]);
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"), "nothing is written until Save");
  assert.ok(!ha.calls.some((c) => c.type.startsWith("config/")), "the Home Assistant resource is never touched");
  assert.match(html(), /data-save-group="0" >Save<\/button>/);
  panel._saveGroup(0, FORM);
  await settle();
  assert.deepEqual(ha.calls.find((c) => c.type === "htbw/rooms/update").vocabulary, [{ name: "Lamps", capability: "lighting", entity_ids: ["light.den_lamp"] }]);
});

test("the drop-down replaces a resource in the pending card; Save persists it", async () => {
  const { ha, panel } = await openDen({ vocabulary: LAMPS });
  panel.shadowRoot.html = "";
  panel._chooseOption("gr:0:0", "light.den_plug");
  assert.deepEqual(panel._form.groups[0].targets, ["light.den_plug"]);
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"), "pending until Save");
  panel._saveGroup(0, FORM);
  await settle();
  assert.deepEqual(ha.calls.find((c) => c.type === "htbw/rooms/update").vocabulary[0].entity_ids, ["light.den_plug"]);
});

test("Add vocabulary adds one unsaved card, keeps other edits, and never navigates", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS });
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  click(panel, { tag: "button", class: "button filled pill-add", "data-action": "add-group" });
  assert.equal(panel._form.groups.length, 2);
  assert.deepEqual(panel._form.groups[1], { name: "", capability: "", targets: [], labels: [] });
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "other cards' input is kept");
  assert.match(html(), /id="group-title-1"><span>New vocabulary<\/span><\/h4>/);
  assert.match(html(), /data-save-group="1" disabled>Save<\/button>/, "a new card starts disabled");
  assert.equal(navigations, 0);
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"));
});

test("the Place header pencil opens the Update area modal in place: no navigation, no question (DL-173)", async () => {
  const { panel } = await openDen({ vocabulary: LAMPS });
  const asked = answering(panel, LEAVE.KEEP);
  const opened = [];
  panel._openAreaDialog = (mode, areaId) => opened.push([mode, areaId]);
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "Lights" }] }));
  const before = navigations;
  click(panel, { tag: "button", class: "icon-button edit-place", "data-action": "edit-area", "data-area-id": "den" });
  assert.deepEqual(opened, [["update", "den"]]);
  assert.equal(navigations, before, "the household stays on the Place");
  assert.equal(asked.length, 0, "nothing is discarded, so nothing is asked");
  assert.equal(panel._form.groups[0].name, "Lights", "unsaved Room Setup input is kept");
  // Leaving for the Places list would discard it: the shared dialog asks (DL-223).
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.deepEqual(asked, ["ask", "close"]);
  assert.equal(navigations, before, "Keep editing: no navigation");
  assert.equal(panel._form.groups[0].name, "Lights");
});

test("after the modal saves an Area, the same Place is read again with its unsaved input kept", async () => {
  const { ha, panel } = await openDen({ vocabulary: LAMPS });
  const before = navigations;
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  const reads = ha.calls.filter((c) => c.type === "htbw/places/get").length;
  ha.place.name = "Family Room"; // what Home Assistant now holds for this Area
  await panel._areaSaved({ mode: "update", areaId: "den", name: "Family Room" });
  await settle();
  assert.equal(ha.calls.filter((c) => c.type === "htbw/places/get").length, reads + 1);
  assert.equal(panel._data.key, "place:den", "the same native Area identifier");
  assert.equal(panel._data.state.data.name, "Family Room");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "unsaved input is kept");
  assert.equal(panel._notice, null, "no list notice on a Place");
  assert.equal(navigations, before);
});

test("Add Place opens the Create area modal in place; administrators only", async () => {
  const { panel } = await openDen();
  const before = navigations;
  const opened = [];
  const original = panel._openAreaDialog.bind(panel);
  panel._openAreaDialog = (mode, areaId = null) => (opened.push([mode, areaId]), original(mode, areaId));
  click(panel, { tag: "button", class: "button accent", "data-action": "add-place" });
  assert.deepEqual(opened, [["create", null]]);
  assert.equal(navigations, before);
});

test("native Area and Floor changes refresh the open Place, keeping unsaved input", async () => {
  const ha = connection({ vocabulary: LAMPS });
  const listeners = {};
  ha.hass.connection = {
    subscribeEvents: async (callback, type) => ((listeners[type] = callback), () => {}),
  };
  const panel = new Panel();
  panel.route = { prefix: "/htbw", path: "/places/den/foundation" };
  panel.hass = ha.hass;
  await settle();
  assert.deepEqual(Object.keys(listeners).sort(), ["area_registry_updated", "floor_registry_updated"]);
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  const reads = ha.calls.filter((c) => c.type === "htbw/places/get").length;
  ha.place.name = "Family Room"; // renamed in Home Assistant's own Area editor
  listeners.area_registry_updated({});
  await new Promise((resolve) => setTimeout(resolve, 300));
  await settle();
  assert.equal(ha.calls.filter((c) => c.type === "htbw/places/get").length, reads + 1, "read again once");
  assert.equal(panel._data.state.data.name, "Family Room");
  assert.equal(panel._data.key, "place:den", "the same native Area identifier");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "unsaved input is kept");
  assert.ok(!ha.calls.some((c) => c.type.startsWith("config/area_registry")), "nothing is written");
  panel.disconnectedCallback();
});

// --- Merged Place Save state (#226 Owner-observed defect A) ----------------------------
//
// A Merged Place reads its vocabulary back as the backend's union of its members'
// groups: resources grouped by member Area (Living Room, Dining Room, Kitchen), not in
// the order the household added them. Save must still return to gray once stored.

const MEMBERS = ["living", "dining", "kitchen"];
const SHADES = {
  "cover.living_shade_1": "living",
  "cover.living_shade_2": "living",
  "cover.dining_shade_1": "dining",
  "cover.kitchen_shade": "kitchen",
};
const shade = (id) => ({ id, label: id, exists: true, available: true });
const byMember = (ids) => [...ids].sort((a, b) => MEMBERS.indexOf(SHADES[a] ?? "kitchen") - MEMBERS.indexOf(SHADES[b] ?? "kitchen"));

function greatRoom(vocabulary) {
  return {
    ...den(vocabulary),
    kind: "merged",
    area_id: "merged~1",
    area: null,
    name: "Great Room",
    merged: {
      merged_id: "merged~1", name: "Great Room", readable: true, floor_id: "second", floor: "Second Floor",
      members: MEMBERS.map((area_id) => ({ area_id, name: area_id, exists: true })), attention: [],
      commissioning: { vocabulary: vocabulary.length, resources: 0, missing: 0 },
    },
    capability_kinds: { covers: "entity", lighting: "entity", media: "entity", interface: "device" },
    capability_ids: ["covers", "lighting"],
    capabilities: {
      ...den(vocabulary).capabilities,
      covers: Object.keys(SHADES).map((id) => ({ ...shade(id), in_area: true, in_scope: true })),
    },
  };
}

function mergedConnection({ targets, failWrite = null } = {}) {
  const store = (ids) => [{ name: "Shades", capability: "covers", targets: byMember(ids).map(shade) }];
  const state = { place: greatRoom(store(targets)), calls: [], failWrite };
  state.hass = {
    callWS: async (msg) => {
      state.calls.push(msg);
      if (msg.type === "htbw/app/info") {
        return { version: "test", is_admin: true, person_id: null };
      }
      if (msg.type === "htbw/places/get") {
        return structuredClone(state.place);
      }
      if (msg.type === "htbw/merged_places/update") {
        if (state.failWrite) {
          throw state.failWrite;
        }
        if (msg.name !== undefined && !msg.vocabulary) {
          // Rename: the Merged Place's name, nothing else.
          state.place = { ...state.place, name: msg.name, merged: { ...state.place.merged, name: msg.name } };
          return { merged_id: "merged~1" };
        }
        const group = msg.vocabulary.find((g) => g.name === "Shades");
        state.place = greatRoom(group ? store(group.entity_ids) : []);
        return { merged_id: "merged~1" };
      }
      throw new Error(`unexpected ${msg.type}`);
    },
  };
  return state;
}

async function openGreatRoom(options) {
  const ha = mergedConnection(options);
  const panel = new Panel();
  panel.route = { prefix: "/htbw", path: "/places/merged~1/foundation" };
  panel.hass = ha.hass;
  await settle();
  return { ha, panel, html: () => panel.shadowRoot.html };
}

const GRAY = /data-save-group="0" disabled>Save<\/button>/;
const BLUE = /data-save-group="0" >Save<\/button>/;

async function saveShades(panel, html) {
  assert.match(html(), BLUE, "an unsaved change: blue");
  panel._saveGroup(0, FORM);
  await settle();
  assert.match(html(), /id="group-0-feedback" tabindex="-1">Saved\./);
}

test("Merged Place: Remove, Add, Replace and several Adds each return Save to gray", async () => {
  const { ha, panel, html } = await openGreatRoom({ targets: ["cover.living_shade_1", "cover.dining_shade_1", "cover.kitchen_shade"] });
  assert.equal(panel._data.state.data.kind, "merged");
  assert.match(html(), GRAY);
  // Remove two (the Owner's passing case).
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], targets: ["cover.kitchen_shade"] }] }));
  await saveShades(panel, html);
  assert.match(html(), GRAY);
  // Add one that belongs to an earlier member Area (the Owner's failing case): stored
  // first, added last.
  panel._chooseOption("gt:0", "cover.living_shade_1");
  assert.deepEqual(panel._form.groups[0].targets, ["cover.kitchen_shade", "cover.living_shade_1"]);
  await saveShades(panel, html);
  assert.deepEqual(ha.place.vocabulary[0].targets.map((t) => t.id), ["cover.living_shade_1", "cover.kitchen_shade"], "stored grouped by member");
  assert.match(html(), GRAY, "Saved and gray: nothing unsaved remains");
  assert.equal(panel._form.groups, null, "the draft starts again from what is stored");
  // Replace one.
  panel._chooseOption("gr:0:1", "cover.dining_shade_1");
  await saveShades(panel, html);
  assert.match(html(), GRAY);
  // Add several in a row, then one Save.
  for (const id of ["cover.living_shade_2", "cover.kitchen_shade"]) {
    panel._chooseOption("gt:0", id);
  }
  await saveShades(panel, html);
  assert.match(html(), GRAY);
  assert.deepEqual(new Set(ha.place.vocabulary[0].targets.map((t) => t.id)).size, 4, "no duplicates");
  // A fresh read (navigation or reload) shows the same stored assignment, unsaved-free.
  await panel._loadData();
  assert.match(html(), GRAY);
});

test("Individual Place: Add, Remove and multiple Adds return Save to gray", async () => {
  const two = [{ name: "Lamps", capability: "lighting", targets: [shade("light.den_lamp")] }];
  const { panel, html } = await openDen({ vocabulary: two });
  panel._chooseOption("gt:0", "light.den_plug");
  panel._chooseOption("gt:0", "light.den_desk");
  await saveShades(panel, html);
  assert.match(html(), GRAY);
  click(panel, { tag: "button", "data-action": "remove-group-target", "data-group": "0", "data-index": "0" });
  await saveShades(panel, html);
  assert.match(html(), GRAY);
});

test("Merged Place: a failed save keeps the pending Add and its blue Save", async () => {
  const { panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"], failWrite: { code: "unauthorized" } });
  panel._chooseOption("gt:0", "cover.living_shade_1");
  panel._saveGroup(0, FORM);
  await settle();
  assert.deepEqual(panel._form.groups[0].targets, ["cover.kitchen_shade", "cover.living_shade_1"]);
  assert.match(html(), BLUE);
});

test("Merged Place: an edit made while saving stays unsaved, and Save stays blue", async () => {
  const { panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  panel._chooseOption("gt:0", "cover.living_shade_1");
  panel._saveGroup(0, FORM);
  // A newer change to the same card while the write is in flight.
  panel._form = { ...panel._form, groups: [{ ...panel._form.groups[0], targets: [...panel._form.groups[0].targets, "cover.dining_shade_1"] }] };
  await settle();
  assert.deepEqual(new Set(panel._form.groups[0].targets), new Set(["cover.kitchen_shade", "cover.living_shade_1", "cover.dining_shade_1"]));
  assert.match(html(), BLUE, "the newer change is still unsaved");
});

// --- Sequential resource selection (#226 Owner-observed defect B) -----------------------
//
// After a choice, focus stays in the card's search field with its list closed. A click
// on that already-focused field must open the list (no focusin follows), and so must the
// picker's drop-down arrow. Stand-ins for one combobox's input, list and options.

function comboStandIn(panel, key, ids) {
  const attrs = (o) => ({ set: (n, v) => (o[n] = v), remove: (n) => delete o[n] });
  const options = ids.map((id, i) => {
    const a = {};
    return { id: `o${i}`, hidden: false, dataset: { search: id }, classList: { toggle() {} }, setAttribute: attrs(a).set, scrollIntoView() {} };
  });
  const empty = { hidden: true };
  const list = { hidden: true, querySelectorAll: () => options, querySelector: () => empty };
  const inputAttrs = {};
  const root = { dataset: { combo: key }, querySelector: (s) => (s === "[data-combo-input]" ? input : list) };
  const input = Object.assign(new Element({ "data-combo-input": key }), {
    value: "",
    disabled: false,
    focused: 0,
    dataset: { comboInput: key },
    closest: (s) => (s === "[data-combo]" ? root : s === "[data-combo-input]" ? input : null),
    focus() {
      this.focused += 1;
      panel.shadowRoot.activeElement = input;
    },
    setAttribute: (n, v) => (inputAttrs[n] = v),
    getAttribute: (n) => inputAttrs[n] ?? null,
    removeAttribute: (n) => delete inputAttrs[n],
  });
  panel.shadowRoot.querySelector = (selector) => (selector.includes(key) ? input : null);
  return { input, list, inputAttrs };
}

test("three resources in a row: one click on the focused field opens each next list", async () => {
  const two = [{ name: "Lamps", capability: "lighting", targets: [] }];
  const { panel } = await openDen({ vocabulary: [] });
  panel._editForm(() => ({ groups: [{ ...two[0], labels: [] }] }));
  const { input, list, inputAttrs } = comboStandIn(panel, "gt:0", ["light.a", "light.b", "light.c"]);
  for (const id of ["light.a", "light.b", "light.c"]) {
    // Choosing keeps focus in the field and closes the list.
    panel._chooseOption("gt:0", id);
    assert.equal(panel.shadowRoot.activeElement, input);
    assert.equal(list.hidden, true, "closed after a choice");
    // One click on the already-focused field opens it.
    panel._onClick({ target: input, button: 0, defaultPrevented: false, preventDefault() {} });
    assert.equal(list.hidden, false, `the list opens on one click after choosing ${id}`);
    assert.equal(inputAttrs["aria-expanded"], "true");
  }
  assert.deepEqual(panel._form.groups[0].targets, ["light.a", "light.b", "light.c"], "each once, in order");
  // A second click on an open list leaves it open (no toggling, no stale state).
  panel._onClick({ target: input, button: 0, defaultPrevented: false, preventDefault() {} });
  assert.equal(list.hidden, false);
});

test("the drop-down arrow opens an already-focused picker; a disabled or unfocused field does not", async () => {
  const { panel } = await openDen({ vocabulary: LAMPS });
  const { input, list } = comboStandIn(panel, "gr:0:0", ["light.den_lamp", "light.den_plug"]);
  input.focus();
  click(panel, { tag: "button", "data-action": "open-combo", "data-combo-key": "gr:0:0" });
  assert.equal(list.hidden, false, "the arrow opens the choices");
  list.hidden = true;
  panel.shadowRoot.activeElement = null;
  panel._openComboField(input);
  assert.equal(list.hidden, true, "an unfocused field opens through focusin, not here");
  input.disabled = true;
  panel.shadowRoot.activeElement = input;
  panel._openComboField(input);
  assert.equal(list.hidden, true, "a disabled field never opens");
});

// --- Overview and Setup tabs (WP-19, Issue #265) --------------------------------------------

const go = async (panel, path) => {
  panel.route = { prefix: "/htbw", path };
  await settle();
};
const overviewTemperature = (markup) => markup.slice(markup.indexOf('aria-labelledby="overview-environment-title"')).match(/<span>Temperature<\/span><\/dt><dd><span class="setup-value">([^<]+)<\/span>/)?.[1];

test("M and N: a Setup change made from the Overview's tabs is saved, shown on Overview, and kept on reopening", async () => {
  const { ha, panel, html } = await openDen();
  const asked = answering(panel, LEAVE.KEEP);
  await go(panel, "/places/den");
  assert.match(html(), /<section class="room overview"/, "the Place opens on Overview");
  assert.equal(overviewTemperature(html()), "21 °C");
  const reads = ha.calls.filter((c) => c.type === "htbw/places/get").length;
  // Switch to Setup and choose the other temperature source, without saving yet.
  await go(panel, "/places/den/setup");
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  // Leaving Setup for the Overview tab with an unsaved choice asks first (DL-223 clause 5).
  const moves = navigations;
  await go(panel, "/places/den/overview");
  assert.deepEqual(asked, ["ask", "close"], "asked once; Keep editing");
  assert.equal(panel._route.path, "/places/den/setup", "Keep editing: Setup stays");
  assert.equal(ha.calls.filter((c) => c.type === "htbw/places/get").length, reads, "switching tabs does not reload the Place");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "the unsaved choice is kept");
  assert.equal(navigations, moves);
  // Back in Setup, the existing save writes Home Assistant's own Area setting.
  assert.match(html(), /data-action="save-environment"/);
  panel._saveEnvironment();
  await settle();
  assert.deepEqual(
    ha.calls.filter((c) => c.type === "config/area_registry/update").map((c) => c.temperature_entity_id),
    ["sensor.den_t2"],
    "one native Area update, as before",
  );
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"), "no BehavesWell copy of the setting");
  await go(panel, "/places/den");
  assert.equal(asked.length, 2, "saved: the Overview tab opens with no question");
  assert.equal(overviewTemperature(html()), "22 °C", "the Overview shows the updated relationship");
  assert.ok(!html().includes("not saved yet"));
  // Reopening the Place reads it again and shows the same saved relationship.
  const reopened = new Panel();
  reopened.route = { prefix: "/htbw", path: "/places/den" };
  reopened.hass = ha.hass;
  await settle();
  assert.equal(overviewTemperature(reopened.shadowRoot.html), "22 °C");
  assert.equal(navigations, moves, "tabs never navigate away on their own");
});

test("Overview and Setup are links: the tab and Change in Setup move between them on the same Place", async () => {
  const { panel, html } = await openDen();
  await go(panel, "/places/den");
  assert.match(html(), /<a href="\/htbw\/places\/den\/setup" data-nav ><span>Setup<\/span><\/a>/);
  assert.match(html(), /<a class="setup-link" href="\/htbw\/places\/den\/setup" data-nav aria-label="Change Room Interaction in Setup">/);
  const before = navigations;
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places/den/setup" });
  assert.equal(navigations, before + 1);
  assert.equal(lastPath, "/htbw/places/den/setup");
  assert.equal(panel._data.key, "place:den", "the same Place");
});

// --- Unsaved Changes Protection (WP-19A; CAP-115, DL-223) -------------------------------
//
// BW-REQ-2274 to BW-REQ-2280 on the real panel: Merged Place Rename's save states, and
// every Core navigation route out of a surface with unsaved input asking through the one
// shared dialog, with Save and leave, Discard changes and Keep editing.

const RENAME = (cls) => new RegExp(`<button type="submit" class="button ${cls}" data-rename `);
const typeName = (panel, value) => panel._syncMergedName({ value });

test("BW-REQ-2280: Rename is outlined when clean, blue while the name differs, clean again when reverted", async () => {
  const { panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  assert.match(html(), RENAME("outlined"), "unchanged: the normal clean appearance");
  assert.match(html(), />Rename<\/button>/, "the label stays Rename");
  typeName(panel, "Family Room");
  panel._render();
  assert.match(html(), RENAME("accent"), "name changed: blue");
  assert.ok(panel._guard.dirty());
  typeName(panel, "Great Room");
  panel._render();
  assert.match(html(), RENAME("outlined"), "back to the saved name: clean, no false warning");
  assert.equal(panel._guard.dirty(), false);
});

test("BW-REQ-2280: Saving… holds Rename; success persists the name, shows Saved and returns to clean", async () => {
  const { ha, panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  typeName(panel, "Family Room");
  const saving = panel._submitMergedName(null);
  assert.match(html(), /class="button accent" data-rename disabled aria-busy="true">Saving…<\/button>/, "no duplicate submission");
  assert.equal(await saving, true);
  await settle();
  const writes = ha.calls.filter((c) => c.type === "htbw/merged_places/update");
  assert.equal(writes.length, 1);
  assert.equal(writes[0].name, "Family Room", "the existing rename operation, unchanged");
  assert.equal(panel._data.state.data.name, "Family Room");
  assert.match(html(), RENAME("outlined"));
  assert.match(html(), /id="name-feedback" tabindex="-1">Saved\./);
  assert.equal(panel._guard.dirty(), false);
});

test("BW-REQ-2280: a failed Rename keeps the name, stays blue, says why, and can be retried", async () => {
  const { ha, panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"], failWrite: { code: "unauthorized" } });
  typeName(panel, "Family Room");
  assert.equal(await panel._submitMergedName(null), false);
  assert.equal(panel._form.name, "Family Room", "the entered name is kept");
  assert.match(html(), RENAME("accent"), "still unsaved: blue and enabled");
  assert.match(html(), /role="alert" class="form-error" id="name-feedback" tabindex="-1">Only a Home Assistant administrator can do this\./);
  assert.ok(!html().includes("Saved."), "never shown as Saved");
  ha.failWrite = null;
  assert.equal(await panel._submitMergedName(null), true, "retry");
  await settle();
  assert.equal(panel._data.state.data.name, "Family Room");
  assert.match(html(), RENAME("outlined"));
});

test("BW-REQ-2280: leaving with an unsaved name asks; Keep editing stays with the name", async () => {
  const { panel } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  const asked = answering(panel, LEAVE.KEEP);
  typeName(panel, "Family Room");
  const before = navigations;
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.deepEqual(asked, ["ask", "close"]);
  assert.equal(navigations, before);
  assert.equal(panel._form.name, "Family Room");
});

test("BW-REQ-2277: Save and leave renames first, then goes where the household asked", async () => {
  const { ha, panel } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  const asked = answering(panel, LEAVE.SAVE);
  typeName(panel, "Family Room");
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.deepEqual(asked, ["ask", "saving", "close"]);
  assert.equal(ha.calls.filter((c) => c.type === "htbw/merged_places/update").length, 1);
  assert.equal(ha.place.name, "Family Room");
  assert.equal(lastPath, "/htbw/places", "the original destination");
});

test("BW-REQ-2277: Save and leave that fails stays on Setup with the name and the error", async () => {
  const { panel, html } = await openGreatRoom({ targets: ["cover.kitchen_shade"], failWrite: { code: "unauthorized" } });
  answering(panel, LEAVE.SAVE);
  typeName(panel, "Family Room");
  const before = navigations;
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.equal(navigations, before, "never navigates after a failed save");
  assert.equal(panel._form.name, "Family Room");
  assert.match(html(), /id="name-feedback" tabindex="-1">Only a Home Assistant administrator/);
  assert.equal(panel._failureFocus, null, "the error was brought into focus");
});

test("BW-REQ-2277: Discard changes drops only the unsaved input, writes nothing, and goes on", async () => {
  const { ha, panel } = await openGreatRoom({ targets: ["cover.kitchen_shade"] });
  answering(panel, LEAVE.DISCARD);
  typeName(panel, "Family Room");
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places/den/setup" });
  await settle();
  assert.equal(lastPath, "/htbw/places/den/setup", "switching Places goes on after Discard");
  assert.ok(!ha.calls.some((c) => c.type === "htbw/merged_places/update"), "nothing written");
  assert.equal(ha.place.name, "Great Room", "the saved name stays");
  assert.equal(panel._form?.name, undefined, "the unsaved name is gone");
});

test("navigation routes: tabs, breadcrumbs, switching Places and leaving the panel all ask; the same Setup tab does not", async () => {
  const { panel } = await openDen();
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  const asked = answering(panel);
  const before = navigations;
  // The same Place's Setup tab (also its old Foundation address): no departure, no question.
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places/den/setup" });
  await settle();
  assert.equal(asked.length, 0);
  assert.equal(navigations, before + 1);
  for (const href of ["/htbw/places/den", "/htbw/places/den/overview", "/htbw/places", "/htbw/places/kitchen", "/htbw", "/htbw/people", "/config/areas/area/den"]) {
    click(panel, { tag: "a", "data-nav": "", href });
    await settle();
  }
  assert.equal(asked.filter((step) => step === "ask").length, 7, "Overview tab, breadcrumb, Places, another Place, Home, a Core section, Home Assistant");
  assert.equal(navigations, before + 1, "Keep editing each time");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" });
});

test("browser Back: the move is held, the address restored, and the household asked", async () => {
  const { panel } = await openDen();
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  answering(panel, LEAVE.KEEP);
  restored = [];
  await go(panel, "/places");
  assert.deepEqual(restored, ["/htbw/places/den/foundation"], "the previous address is put back");
  assert.equal(panel._data.key, "place:den", "still the same Place");
  assert.deepEqual(panel._form.environment, { temperature: "sensor.den_t2" }, "Keep editing: nothing lost");
  // Discard changes this time: the held move is made.
  answering(panel, LEAVE.DISCARD);
  const before = navigations;
  await go(panel, "/places");
  assert.equal(navigations, before + 1);
  assert.equal(lastPath, "/htbw/places");
  // Home Assistant then hands the panel that route: nothing unsaved, so it simply opens.
  await go(panel, "/places");
  assert.equal(panel._data.key, "places");
});

test("BW-REQ-2278: the browser's own warning is present only while input is unsaved", async () => {
  unloadListeners.clear(); // earlier tests' panels are gone
  const { panel } = await openDen();
  assert.equal(unloadListeners.has("beforeunload"), false, "clean: no warning");
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  const handler = unloadListeners.get("beforeunload");
  assert.equal(typeof handler, "function", "refresh or closing the tab warns");
  const event = { preventDefault() {
    this.prevented = true;
  } };
  handler(event);
  assert.equal(event.prevented, true);
  panel._saveEnvironment();
  await settle();
  assert.equal(unloadListeners.has("beforeunload"), false, "saved: the warning is gone");
  panel.disconnectedCallback();
});

test("Save and leave saves every unsaved Room Setup card through its own save, then goes", async () => {
  const { ha, panel } = await openDen({ vocabulary: LAMPS });
  answering(panel, LEAVE.SAVE);
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "Lights" }] }));
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  await settle();
  assert.deepEqual(
    ha.calls.filter((c) => c.type === "config/area_registry/update").map((c) => c.temperature_entity_id),
    ["sensor.den_t2"],
  );
  const vocabulary = ha.calls.filter((c) => c.type === "htbw/rooms/update").map((c) => c.vocabulary.map((g) => g.name));
  assert.deepEqual(vocabulary, [["Lights"]]);
  assert.equal(lastPath, "/htbw/places");
});

test("Save and leave with an invalid vocabulary card saves nothing of it and stays", async () => {
  const { ha, panel } = await openDen({ vocabulary: LAMPS });
  answering(panel, LEAVE.SAVE);
  panel._editForm((form) => ({ groups: [{ ...form.groups[0], name: "" }] }));
  const before = navigations;
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.equal(navigations, before);
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"));
  assert.equal(panel._form.groups[0].name, "", "the input is kept for correction");
});

test("immediate commits raise no false warning: a removed vocabulary group is already saved", async () => {
  const { panel } = await openDen({ vocabulary: LAMPS });
  const asked = answering(panel);
  panel._removeGroup(0);
  await settle();
  assert.equal(panel._guard.dirty(), false);
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places" });
  await settle();
  assert.equal(asked.length, 0);
  assert.equal(lastPath, "/htbw/places");
});

test("the Merge form: an unsaved selection asks before leaving the Places list; Discard drops it", async () => {
  const { panel } = await openDen();
  await go(panel, "/places");
  const asked = answering(panel, LEAVE.DISCARD);
  panel._merge = { mode: "merge", selected: ["den"], name: "", pending: false, error: null };
  click(panel, { tag: "a", "data-nav": "", href: "/htbw/places/den" });
  await settle();
  assert.deepEqual(asked, ["ask", "close"]);
  assert.equal(panel._merge, null, "the draft is dropped; nothing was created");
  assert.equal(lastPath, "/htbw/places/den");
});

// Room Postures (DL-236): Place Setup's one choice saves on its own card and with Save and
// leave; the Overview changes the current posture at once, through the backend's decision.
const posturesBox = (checked) => Object.assign(new Element({ tag: "input", "data-posture-enabled": "" }), { checked });

test("Room Postures: Setup's choice is unsaved until its card's Save, and only it is sent", async () => {
  const { ha, panel, html } = await openDen();
  assert.match(html(), /id="postures-title" class="card-title">Room Postures<\/h3>/);
  assert.match(html(), /<input type="checkbox" id="posture-enabled" data-posture-enabled> Enabled/);
  assert.ok(!html().includes('data-action="save-postures"'), "no Save until something changes");
  panel._onFormChange(posturesBox(true));
  assert.equal(panel._form.postures, true);
  assert.ok(panel._guard.dirty(), "an unsaved choice is protected");
  assert.match(html(), /data-posture-enabled checked> Enabled/);
  assert.match(html(), /class="button accent" data-action="save-postures"/);
  // Unticking it again is not a change.
  panel._onFormChange(posturesBox(false));
  assert.equal(panel._guard.dirty(), false);
  panel._onFormChange(posturesBox(true));
  await panel._savePostures();
  await settle();
  const writes = ha.calls.filter((c) => c.type.startsWith("htbw/places/postures") || c.type === "htbw/rooms/update");
  assert.deepEqual(writes, [{ type: "htbw/places/postures/setup", area_id: "den", enabled: true }], "nothing else is written");
  assert.equal(panel._form.postures, undefined);
  assert.equal(panel._guard.dirty(), false);
  assert.match(html(), /id="postures-feedback" tabindex="-1">Saved\./);
});

test("Room Postures: Save and leave saves the Setup choice through its own Save", async () => {
  const { ha, panel } = await openDen();
  panel._onFormChange(posturesBox(true));
  assert.equal(await panel._saveWorkspace(), true);
  assert.deepEqual(
    ha.calls.filter((c) => c.type === "htbw/places/postures/setup"),
    [{ type: "htbw/places/postures/setup", area_id: "den", enabled: true }],
  );
});

test("Room Postures: the Overview changes the current posture at once, as the backend decides", async () => {
  const { ha, panel, html } = await openDen();
  ha.posture = { supported: true, readable: true, enabled: true, can_view: true, can_control: true, current: null, options: POSTURES };
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  await panel._loadData();
  await settle();
  assert.match(html(), /<select id="posture-select" class="care-select" data-posture-select data-posture-current="" aria-describedby="posture-note"><option value="" selected disabled>Not established<\/option>[^]*?<\/select><label for="posture-select">Change Room Posture<\/label>/);
  panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-posture-select": "" }), { value: "posture~n1" }) });
  await settle();
  assert.deepEqual(ha.calls.filter((c) => c.type === "htbw/places/postures/set"), [
    { type: "htbw/places/postures/set", area_id: "den", posture_id: "posture~n1" },
  ]);
  assert.match(html(), /data-posture-current="posture~n1"[^>]*>(?:<option[^>]*>[^<]*<\/option>)*<option value="posture~n1" selected>Nap<\/option>/);
  assert.match(html(), /role="status" class="success" id="posture-feedback">Room Posture is now Nap\./);
  assert.equal(panel._guard.dirty(), false, "an operational change leaves nothing unsaved");
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update" || c.type === "htbw/places/postures/setup"), "Setup is never written");
  // A refused change says so and the Place is read again.
  ha.failPosture = "not_authorized";
  const reads = ha.calls.filter((c) => c.type === "htbw/places/get").length;
  panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-posture-select": "" }), { value: "awake" }) });
  await settle();
  assert.match(html(), /role="alert" class="form-error" id="posture-feedback" tabindex="-1">Your role isn&#39;t permitted to change this Place&#39;s Room Posture\. Nothing changed\./);
  assert.ok(ha.calls.filter((c) => c.type === "htbw/places/get").length > reads, "read again");
  assert.match(html(), /data-posture-current="posture~n1"[^>]*>(?:<option[^>]*>[^<]*<\/option>)*<option value="posture~n1" selected>Nap<\/option>/, "still what is in effect");
});

test("DL-300: a Room's volumes are changed in place on its Overview, one at a time (BW-REQ-2614)", async () => {
  const { ha, panel, html } = await openDen();
  const open = async (volumes) => {
    ha.place.volumes = volumes;
    await panel._loadData();
    await settle();
  };
  const type = async (volume, value) => {
    panel._onChange({ target: Object.assign(new Element({ tag: "input", "data-volume": volume }), { value }) });
    await settle();
  };
  const sent = () => ha.calls.filter((c) => c.type === "htbw/places/volumes/set");
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  await open({ available: true, can_control: true, resume: null, duck: 50, announce: 40 });
  assert.match(html(), /<input type="number" id="volume-resume" min="0" max="100"[^>]*value="" placeholder="Not set"/);
  assert.match(html(), /<label class="volume-name" for="volume-duck">Duck<span class="visually-hidden"> volume<\/span><\/label>[^]*?value="50"/);
  await type("duck", "60");
  assert.deepEqual(sent(), [{ type: "htbw/places/volumes/set", area_id: "den", volume: "duck", value: 60 }]);
  assert.match(html(), /role="status" class="success" id="volume-feedback">Duck is now 60%\./);
  assert.equal(panel._guard.dirty(), false, "nothing is left unsaved");
  // The same value, and what isn't a whole number from 0 to 100, are never sent.
  await type("duck", "60");
  for (const wrong of ["101", "", "-1", "4.5"]) {
    await type("announce", wrong);
    assert.match(html(), /role="alert" class="form-error" id="volume-feedback" tabindex="-1">Enter a whole number from 0 to 100/);
  }
  assert.equal(sent().length, 1);
  // A refusal says so, and what is in effect is read again.
  ha.failVolume = "not_authorized";
  await type("announce", "70");
  assert.match(html(), /role="alert"[^>]*>Your role isn&#39;t permitted to change this speaker&#39;s volumes\. Nothing changed\./);
  assert.match(html(), /id="volume-announce"[^>]*value="40"/);
});

test("one Room's speakers are used together as one choice, and only when they can play in sync (DL-308; BW-REQ-2654)", async () => {
  const { ha, panel, html } = await openDen();
  const C = (id, label) => ({ field: "spoken_response_output", id, label, exists: true });
  const speakers = [C("media_player.den_a", "Sonos"), C("media_player.den_b", "Amp")];
  const show = async (together, more = {}) => {
    ha.place.interaction.spoken_response_output = { candidates: speakers, selected: null, source: { capability: "media" }, together };
    Object.assign(ha.place, { together: null }, more);
    await panel._loadData();
    panel._render();
  };
  const offer = { chosen: [], all: false, offered: true, reason: null, about: [] };
  const echo = "If you hear an echo, choose one of the speakers instead.";
  await show(offer);
  assert.match(html(), /data-value="\*"[^]*?All speakers together[^]*?Sonos and Amp/);
  assert.ok(!html().includes(echo));
  panel._chooseRole("spoken_response_output", "*");
  assert.ok(html().includes(echo)); // Before it is saved too (DL-310).
  assert.match(html(), /data-action="save-interaction"/);
  panel._saveInteraction();
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.defaults, { spoken_response_output: { together: true } });
  for (const s of speakers) {
    assert.ok(write.selections.spoken_response_output.includes(s.id));
  }
  // In use: choosing it again is no change, one speaker is.
  const view = { speakers: ["Sonos", "Amp"], grouped: false, left_out: [], music_assistant: true, until: "Sonos" };
  await show({ ...offer, chosen: ["Sonos", "Amp"], all: true }, { together: { spoken_response_output: view } });
  assert.match(html(), /group isn&#39;t ready yet\. BehavesWell keeps trying, and uses Sonos until then/);
  assert.ok(html().includes(echo));
  panel._chooseRole("spoken_response_output", "*");
  assert.ok(!html().includes("save-interaction"));
  panel._chooseRole("spoken_response_output", "spoken_response_output|media_player.den_b");
  assert.match(html(), /data-action="save-interaction"/);
  assert.ok(!html().includes(echo));
  panel._editForm(() => ({ defaults: {} }));
  // A speaker added later isn't among them until they are chosen again.
  await show({ ...offer, chosen: ["Sonos", "Amp"] });
  assert.match(html(), /value="Sonos and Amp together"/);
  // Never offered when they can't; the page says why.
  for (const [reason, about, says] of [
    ["apart", ["Sonos", "Amp"], /Sonos and Amp can&#39;t play in sync with each other, so choose one/],
    ["apart", ["Amp"], /Amp can&#39;t play in sync with the other speakers/],
    ["unknown", ["Amp"], /can&#39;t tell right now[^]*?because Amp is off, or grouped/],
    ["missing", ["Amp"], /add Amp to Music Assistant/],
    ["music_assistant", ["Sonos", "Amp"], /set up Music Assistant/],
  ]) {
    await show({ ...offer, offered: false, reason, about });
    assert.match(html(), says);
    assert.ok(!html().includes('data-value="*"'), reason);
  }
});

test("speakers used together each have their own Resume volume on the Overview (DL-308; BW-REQ-2658)", async () => {
  const { ha, panel, html } = await openDen();
  const speakers = [{ id: "media_player.a", name: "Sonos", resume: 20 }, { id: "media_player.b", name: "Amp", resume: null }];
  ha.place.volumes = { available: true, can_control: true, resume: 20, duck: 50, announce: 40, speakers };
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  await settle();
  await panel._loadData();
  panel._render();
  assert.ok(!html().includes('id="volume-resume"'), "no single Resume volume");
  assert.match(html(), /<label class="volume-name" for="volume-resume-1">Amp<\/label>/);
  await panel._changeVolume("resume", "20", "media_player.a");
  assert.ok(!ha.calls.some((c) => c.type === "htbw/places/volumes/set"), "no change");
  await panel._changeVolume("resume", "35", "media_player.b");
  assert.deepEqual(ha.calls.filter((c) => c.type === "htbw/places/volumes/set"), [
    { type: "htbw/places/volumes/set", area_id: "den", volume: "resume", value: 35, speaker: "media_player.b" },
  ]);
  assert.match(html(), /Resume volume for Amp is now/);
  ha.place.volumes = { ...ha.place.volumes, can_control: false, speakers };
  await panel._loadData();
  panel._render();
  assert.match(html(), /data-volume-speaker-value="media_player\.a"><span class="volume-name">Sonos<\/span><span class="setup-value">20%/);
});

test("DL-300: a volume learned while the page is open appears by itself (BW-REQ-2614)", async () => {
  const { ha, panel, html } = await openDen();
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  ha.place.volumes = { available: true, can_control: true, resume: 34, duck: 50, announce: 40 };
  await panel._loadData();
  await settle();
  let send = null;
  panel._stopPresence();
  ha.hass.connection = { ...ha.hass.connection, subscribeMessage: (changed) => ((send = changed), Promise.resolve(() => {})) };
  panel._syncPresence();
  const learned = { ...ha.place.volumes, resume: 44 };
  send({ access: "none", volumes: learned });
  assert.match(html(), /id="volume-resume"[^>]*value="44"/);
  // One being changed here is left alone, and a message without volumes changes none.
  panel._volumeChange = { key: panel._data.key, volume: "duck", pending: true, error: null, done: false };
  send({ access: "none", volumes: { ...learned, resume: 50 } });
  assert.match(html(), /id="volume-resume"[^>]*value="44"/);
  panel._volumeChange = null;
  send({ access: "unavailable" });
  assert.match(html(), /id="volume-resume"[^>]*value="44"/);
});

test("DL-300: who may only view sees the volumes as text, and no volumes say nothing (BW-REQ-2614)", async () => {
  const { ha, panel, html } = await openDen();
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  const open = async (volumes) => {
    ha.place.volumes = volumes;
    await panel._loadData();
    await settle();
  };
  await open({ available: true, can_control: false, resume: 35, duck: 50, announce: null });
  assert.ok(!html().includes("data-volume="), "no control");
  assert.match(html(), /data-volume-value="resume"><span class="volume-name">Resume<span class="visually-hidden"> volume<\/span><\/span><span class="setup-value">35%<\/span>/);
  assert.match(html(), /data-volume-value="announce">[^]*?<span class="setup-value">Not set<\/span>/);
  await open({ available: false });
  assert.match(html(), /data-volumes-unavailable>The volumes can&#39;t be read right now/);
  await open(null);
  assert.ok(!/class="speaker-volume"|data-volumes-unavailable/.test(html()));
});

const LAMP = { id: "lamp1", name: "Lamp", group: "Lamps", colors: false, level: 40, color: null };
const STRIP = { id: "strip1", name: "Strip", group: "Lamps", colors: true, level: null, color: null };

test("DL-305: each light's resume level and color are changed in place on the Overview", async () => {
  const { ha, panel, html } = await openDen();
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  ha.place.lights = { available: true, can_control: true, lights: [LAMP, STRIP] };
  await panel._loadData();
  await settle();
  const type = async (name, light, value) => {
    panel._onChange({ target: Object.assign(new Element({ tag: "input", [name]: light }), { value }) });
    await settle();
  };
  const sent = () => ha.calls.filter((c) => c.type === "htbw/places/lights/set").map(({ type: _, ...rest }) => rest);
  assert.match(html(), /id="light-lamp1-level" min="1" max="100"[^>]*value="40"/);
  assert.ok(!html().includes("light-lamp1-color"), "no color for a light without one");
  await type("data-light-level", "lamp1", "55");
  assert.match(html(), /class="success" id="light-feedback">Lamp now comes back to 55%\./);
  await type("data-light-level", "strip1", "30");
  await type("data-light-color", "strip1", "#0000ff");
  assert.match(html(), /Strip now comes back to 30%, blue\./);
  assert.match(html(), /id="light-strip1-color"[^>]*value="#0000ff"/);
  await type("data-light-level", "lamp1", "55");
  for (const wrong of ["0", "101", "", "4.5"]) {
    await type("data-light-level", "lamp1", wrong);
    assert.match(html(), /role="alert"[^>]*id="light-feedback"[^>]*>Enter a whole number from 1 to 100/);
  }
  assert.deepEqual(sent(), [
    { area_id: "den", light: "lamp1", level: 55 },
    { area_id: "den", light: "strip1", level: 30 },
    { area_id: "den", light: "strip1", hs: [240, 100] },
  ]);
  ha.failLight = "not_authorized";
  await type("data-light-level", "lamp1", "70");
  assert.match(html(), /Your role isn&#39;t permitted to change these lights\. Nothing changed\./);
  assert.match(html(), /id="light-lamp1-level"[^>]*value="55"/);
  // One learned while the page is open appears by itself, but not over one being changed.
  const learned = (level) => ({ access: "none", lights: { ...ha.place.lights, lights: [{ ...LAMP, level }] } });
  panel._followLights(learned(61));
  panel._render();
  assert.match(html(), /id="light-lamp1-level"[^>]*value="61"/);
  panel._lightChange = { key: panel._data.key, light: "lamp1", pending: true, error: null, done: false };
  panel._followLights(learned(62));
  panel._followLights({ access: "unavailable" });
  panel._render();
  assert.match(html(), /id="light-lamp1-level"[^>]*value="61"/);
});

test("DL-305: who may only view sees the levels as text, and without lights there is no card", async () => {
  const { ha, panel, html } = await openDen();
  panel.route = { prefix: "/htbw", path: "/places/den/overview" };
  const open = async (lights) => {
    ha.place.lights = lights;
    await panel._loadData();
    await settle();
  };
  const warm = { ...STRIP, level: 20, color: { kelvin: 2700 } };
  await open({ available: true, can_control: false, lights: [LAMP, warm] });
  assert.ok(!html().includes("data-light-level="), "no control");
  assert.match(html(), /data-light-level-value="lamp1">[^]*?40%/);
  assert.match(html(), /data-light-color-value="strip1">[^]*?Warm white, 2700 K/);
  await open({ available: false, can_control: true, lights: [] });
  assert.match(html(), /data-lights-unavailable>The light levels can&#39;t be read right now/);
  await open(null);
  assert.ok(!html().includes("overview-lights-title"));
});

test("DL-305: a color keeps its hue and has the closest name people use", () => {
  for (const [hex, hs, name] of [
    ["#ff0000", [0, 100], "Red"],
    ["#00ff00", [120, 100], "Green"],
    ["#0000ff", [240, 100], "Blue"],
    ["#ff00bf", [315, 100], "Pink"],
    ["#ffffff", [0, 0], "White"],
  ]) {
    assert.deepEqual(hsOf(hex), hs);
    assert.equal(hexOf(hs), hex);
    assert.equal(colorText({ hs }), name);
  }
  assert.equal(colorText(null), "Not set");
});

// Framework sections (core-object-experience-standard section 14, DL-239): the +/- button
// hides or shows one section in place. Nothing is re-rendered, saved, cancelled or
// navigated, so unsaved input stays; the panel remembers the choice for later renders.
test("DL-239: collapsing a Framework section keeps the unsaved draft and changes nothing else", async () => {
  // BW-REQ-2376 (DL-241).
  const { panel, html } = await openDen();
  panel._editForm(() => ({ groups: [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }] }));
  const before = html();
  const draft = panel._form.groups;
  const moves = navigations;
  const body = { hidden: false };
  const button = new Element({
    tag: "button",
    "data-action": "toggle-section",
    "data-section-key": "place-setup:foundation",
    "aria-controls": "fw-place-setup-foundation-body",
    "aria-expanded": "true",
  });
  button.setAttribute = (name, value) => {
    button.attributes[name] = value;
  };
  button.querySelector = () => null;
  button.getRootNode = () => ({ getElementById: (id) => (id === "fw-place-setup-foundation-body" ? body : null) });
  panel._onClick({ target: button, button: 0, defaultPrevented: false, preventDefault() {} });
  assert.equal(body.hidden, true, "the section is hidden");
  assert.equal(button.attributes["aria-expanded"], "false");
  assert.equal(html(), before, "no re-render");
  assert.equal(panel._form.groups, draft, "the unsaved draft is untouched");
  assert.equal(navigations, moves, "no navigation");
  // A later render keeps it collapsed, with the draft still in the hidden card.
  panel._render();
  assert.match(html(), /id="fw-place-setup-foundation-body" hidden>/);
  assert.match(html(), /value="Lamps"/);
  // And the same button expands it again.
  panel._onClick({ target: button, button: 0, defaultPrevented: false, preventDefault() {} });
  assert.equal(body.hidden, false);
  assert.ok(!panel._collapsed.has("place-setup:foundation"));
});
