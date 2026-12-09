// Room Setup saves keep the household where they are (Issue #226, Slice 2 remediation).
//
// Drives the real panel element with minimal browser stand-ins and a scripted
// Home Assistant connection: every save stays on the selected Place's Room Setup, never
// navigates, keeps the other cards' unsaved input, survives the integration reload that a
// Room save causes, and keeps the household's input when a save fails.

import assert from "node:assert/strict";
import { test } from "node:test";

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
globalThis.history = { pushState: () => navigations++ };
globalThis.window = { dispatchEvent: () => {} };

await import(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url).href);

// Room Interaction and Room Environment as the backend projects them (DL-171).
const role = (capability, candidates = [], selected = null) => ({ candidates, selected, source: { capability } });
const one = (capability, field, id, label) => role(capability, [{ field, id, label, exists: true }], { field, id });
const CURRENT = {
  voice_input: ["assist_satellite.dev_voice"],
  voice_input_devices: [],
  spoken_response_output: ["media_player.office_sonos"],
  spoken_response_output_devices: [],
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
    capability_ids: ["lighting"],
    labels: [],
    vocabulary,
    interaction: {
      voice_input: one("voice_assistant", "voice_input", "assist_satellite.dev_voice", "Voice Assistant - DEV"),
      spoken_response_output: one("media", "spoken_response_output", "media_player.office_sonos", "Tom's Office Sonos"),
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

const LAMPS = [{ name: "Lamps", capability: "lighting", targets: [{ id: "light.den_lamp", label: "Den lamp", exists: true, available: true }] }];
const SPEAKERS = { name: "Speakers", capability: "media", targets: [{ id: "media_player.office_sonos", label: "Tom's Office Sonos", exists: true, available: true }] };

// A scripted connection: the stored Place, and the writes the panel sends.
function connection({ failWrite = null, failRefresh = 0, vocabulary = [] } = {}) {
  const state = { place: den(vocabulary), calls: [], refreshFailures: failRefresh };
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
        return structuredClone(state.place);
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
  assert.match(html(), /id="interaction-title"[\s\S]*id="environment-title"[\s\S]*id="vocabulary-title"/);
});

test("Save Vocabulary stays on the Place's Room Setup and keeps the other cards' input", async () => {
  const { ha, panel, html } = await openDen();
  // Unsaved input in two other cards, and a new vocabulary entry.
  panel._chooseEnvironment("temperature", "sensor.den_t2");
  panel._editForm(() => ({ groups: [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }] }));
  panel._submitVocabulary(FORM);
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
  assert.match(html(), /id="vocabulary-feedback" tabindex="-1">Saved\./);
  assert.match(html(), /<legend>Lamps<\/legend>/, "the saved vocabulary is shown");
  assert.match(html(), /data-action="save-environment"/, "the other card still offers its own Save");
  assert.ok(!html().includes(`class="place-grid"`), "never the Places card list");
});

test("a refresh during the integration reload keeps Room Setup on screen", async () => {
  const { panel, html } = await openDen({ failRefresh: 1 });
  panel._editForm(() => ({ groups: [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp"], labels: [] }] }));
  panel._submitVocabulary(FORM);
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
  panel._submitVocabulary(FORM);
  await settle();
  assert.deepEqual(panel._form.groups, draft, "nothing typed is lost");
  assert.equal(panel._form.pending, null);
  assert.match(html(), /id="vocabulary-feedback" tabindex="-1">Only a Home Assistant administrator can do this\. Nothing was changed\./);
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
  assert.match(html(), /<legend>Lamps<\/legend>[\s\S]*<legend>Speakers<\/legend>/);
  panel._removeGroup(0);
  assert.equal(panel._form.pending, "vocabulary", "the write is in flight; the group is still shown");
  assert.match(html(), /<legend>Lamps<\/legend>/);
  await settle();
  const write = ha.calls.find((c) => c.type === "htbw/rooms/update");
  assert.deepEqual(write.vocabulary, [{ name: "Speakers", capability: "media", entity_ids: ["media_player.office_sonos"] }], "the right group, from what is saved");
  assert.deepEqual(write.selections, CURRENT, "every stored reference is kept");
  assert.equal(write.area_id, "den", "the selected Place");
  assert.ok(!("defaults" in write), "no Room Interaction write");
  assert.ok(!html().includes("<legend>Lamps</legend>"), "removed after the write succeeded");
  assert.match(html(), /<legend>Speakers<\/legend>/, "the other group stays");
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
  assert.ok(!html().includes("<legend>Lamps</legend>"));
});

test("A refused removal keeps the group and shows the reason; never a false success", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS, failWrite: { code: "unauthorized" } });
  panel._removeGroup(0);
  await settle();
  assert.ok(ha.calls.some((c) => c.type === "htbw/rooms/update"), "the backend was asked");
  assert.match(html(), /<legend>Lamps<\/legend>/, "still shown: nothing was removed");
  assert.ok(!html().includes("was removed"));
  assert.match(html(), /id="vocabulary-feedback" tabindex="-1">Only a Home Assistant administrator can do this\. Nothing was changed\./);
});

test("A draft group never saved is dropped without a write", async () => {
  const { ha, panel, html } = await openDen({ vocabulary: LAMPS });
  panel._editForm((form) => ({ groups: [...form.groups, { name: "", capability: "", targets: [], labels: [] }] }));
  panel._removeGroup(1);
  await settle();
  assert.ok(!ha.calls.some((c) => c.type === "htbw/rooms/update"));
  assert.match(html(), /<legend>Lamps<\/legend>/);
  assert.ok(!html().includes("New vocabulary"));
});
