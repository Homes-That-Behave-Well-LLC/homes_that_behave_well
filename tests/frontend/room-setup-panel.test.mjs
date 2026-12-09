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

const role = (capability, entityField, deviceField, domains, extra = {}) => ({
  default: null,
  marked: false,
  declined: false,
  records: [],
  source: { capability, entity_field: entityField, device_field: deviceField, domains },
  ...extra,
});
const CURRENT = {
  voice_input: ["assist_satellite.dev_voice"],
  voice_input_devices: [],
  spoken_response_output: ["media_player.office_sonos"],
  spoken_response_output_devices: [],
  interface: ["dev-ipad"],
  physical_remote: [],
  physical_remote_devices: [],
};
const record = (field, id, label) => ({ field, id, label, exists: true, is_default: false });
const legacy = (type, id) => ({ default: { reference_type: type, reference_id: id }, marked: false });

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
      voice_input: role("voice_assistant", "voice_input", "voice_input_devices", ["assist_satellite"], { ...legacy("entity_id", "assist_satellite.dev_voice"), records: [record("voice_input", "assist_satellite.dev_voice", "Voice Assistant - DEV")] }),
      spoken_response_output: role("media", "spoken_response_output", "spoken_response_output_devices", ["media_player"], { ...legacy("entity_id", "media_player.office_sonos"), records: [record("spoken_response_output", "media_player.office_sonos", "Tom's Office Sonos")] }),
      interface: role("interface", null, "interface", null, { ...legacy("device_id", "dev-ipad"), records: [record("interface", "dev-ipad", "Tom's iPad Air")] }),
      physical_remote: role("remote", "physical_remote", "physical_remote_devices", ["remote"]),
    },
    environment: {
      mode: "native",
      can_change: true,
      purposes: {
        temperature: {
          authority: { id: "sensor.den_t", label: "Den temperature", exists: true, available: true, value: "21", unit: "°C" },
          candidates: [
            { id: "sensor.den_t", label: "Den temperature", exists: true, available: true, value: "21", unit: "°C" },
            { id: "sensor.den_t2", label: "Den presence temperature", exists: true, available: true, value: "22", unit: "°C" },
          ],
        },
        humidity: { authority: null, candidates: [] },
      },
    },
  };
}

const LAMPS = [{ name: "Lamps", capability: "lighting", targets: [{ id: "light.den_lamp", label: "Den lamp", exists: true, available: true }] }];

// A scripted connection: the stored Place, and the writes the panel sends.
function connection({ failWrite = null, failRefresh = 0 } = {}) {
  const state = { place: den(), calls: [], refreshFailures: failRefresh };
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
          state.place = den(msg.vocabulary.map((g) => ({ name: g.name, capability: g.capability, targets: g.entity_ids.map((id) => ({ id, label: "Den lamp", exists: true, available: true })) })));
        }
        if (msg.temperature_entity_id) {
          const t = state.place.environment.purposes.temperature;
          t.authority = t.candidates.find((c) => c.id === msg.temperature_entity_id);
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
  // Choosing the saved Room Interaction default is no change: nothing to save.
  panel._chooseRole("voice_input", "voice_input|assist_satellite.dev_voice");
  assert.deepEqual(panel._form.defaults, {});
  assert.ok(!html().includes("save-interaction"));
  assert.equal(navigations, 0);
});
