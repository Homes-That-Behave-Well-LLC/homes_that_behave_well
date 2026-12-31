// The searchable selector for devices, entities and Labels (Issue #226, Slice 2; DL-169).

import assert from "node:assert/strict";
import { test } from "node:test";

import { saveMergedPlace, saveRoom } from "../../custom_components/htbw/frontend/api.js";
import {
  combobox,
  filterOptions,
  iconName,
  matches,
  nextActive,
  normalize,
} from "../../custom_components/htbw/frontend/combobox.js";
import { MDI } from "../../custom_components/htbw/frontend/mdi.js";
import { groupOptions, labelOptions, targetOptions, vocabularyPayload } from "../../custom_components/htbw/frontend/vocabulary.js";

const OPTIONS = [
  { id: "light.den_lamp", label: "Den lamp", secondary: "light.den_lamp", domain: "light" },
  { id: "light.cafe", label: "Café pendant", secondary: "light.cafe", domain: "light" },
  { id: "media_player.office", label: "Tom's Office Sonos", secondary: "media_player.office", domain: "media_player" },
];

test("search: every word, anywhere, ignoring case and accents, including the entity ID", () => {
  const ids = (options) => options.map((o) => o.id);
  assert.deepEqual(ids(filterOptions(OPTIONS, "")), OPTIONS.map((o) => o.id));
  assert.deepEqual(ids(filterOptions(OPTIONS, "LAMP den")), ["light.den_lamp"]);
  assert.deepEqual(ids(filterOptions(OPTIONS, "cafe")), ["light.cafe"]);
  assert.deepEqual(ids(filterOptions(OPTIONS, "media_player.off")), ["media_player.office"]);
  assert.deepEqual(filterOptions(OPTIONS, "garage"), []);
  assert.equal(normalize("Café"), "cafe");
  assert.equal(matches({ label: "Den lamp" }, "  "), true);
});

test("keyboard: arrows wrap through visible options, Home and End jump", () => {
  const ids = ["a", "b", "c"];
  assert.equal(nextActive(ids, null, "ArrowDown"), "a");
  assert.equal(nextActive(ids, "a", "ArrowDown"), "b");
  assert.equal(nextActive(ids, "c", "ArrowDown"), "a");
  assert.equal(nextActive(ids, null, "ArrowUp"), "c");
  assert.equal(nextActive(ids, "a", "ArrowUp"), "c");
  assert.equal(nextActive(ids, "b", "Home"), "a");
  assert.equal(nextActive(ids, "a", "End"), "c");
  // A filtered-out active option restarts from the visible ones.
  assert.equal(nextActive(["b"], "a", "ArrowDown"), "b");
  assert.equal(nextActive([], "a", "ArrowDown"), null);
});

test("markup: an ARIA combobox and listbox, with names, secondary lines, icons and touch targets", () => {
  const view = combobox({ key: "gt:0", label: "Add to Lights", placeholder: "Search devices and entities", options: OPTIONS, capability: "lighting", empty: "No matches." }).value;
  assert.match(view, /<div class="combo" data-combo="gt:0">/);
  assert.match(view, /<input type="text" role="combobox" autocomplete="off" spellcheck="false" aria-autocomplete="list" aria-expanded="false" aria-controls="combo-gt-0-list" aria-label="Add to Lights" placeholder="Search devices and entities" data-combo-input="gt:0" >/);
  assert.match(view, /<ul class="combo-list" role="listbox" id="combo-gt-0-list" aria-label="Add to Lights" hidden>/);
  assert.match(view, /<li role="option" id="combo-gt-0-0" aria-selected="false" data-combo-option="gt:0" data-value="light\.den_lamp" data-search="den lamp light\.den_lamp light\.den_lamp">/);
  assert.match(view, /<span class="combo-label">Tom&#39;s Office Sonos<\/span><span class="combo-secondary">media_player\.office<\/span>/);
  assert.match(view, /<li class="combo-empty" role="presentation" hidden>No matches\.<\/li>/);
  // Names are escaped; nothing from Home Assistant is trusted markup.
  const hostile = combobox({ key: "gl:1", label: "L", placeholder: "P", options: [{ id: "x", label: "<img src=x>" }], empty: "" }).value;
  assert.ok(!hostile.includes("<img"));
  assert.match(combobox({ key: "gl:1", label: "L", placeholder: "P", options: [], empty: "", disabled: "disabled" }).value, /data-combo-input="gl:1" disabled>/);
});

test("icons: Home Assistant's domain icon, else the capability's, Labels their own", () => {
  assert.equal(iconName({ domain: "media_player" }), "speaker");
  assert.equal(iconName({ domain: "sensor" }, "humidity"), "water-percent");
  assert.equal(iconName({ kind: "device", domain: null }, "interface"), "tablet");
  assert.equal(iconName({ kind: "label" }), "label-outline");
  assert.equal(iconName({ domain: "sensor" }), "devices");
  // Home Assistant's icon for each kind of reading, and for a list (DL-277).
  const readings = { carbon_dioxide: "molecule-co2", carbon_monoxide: "molecule-co", nitrogen_dioxide: "molecule", pm25: "molecule", illuminance: "brightness-5", noise: "ear-hearing", pressure: "gauge", airq_mold_index: "water-check", occupancy: "home-outline" };
  for (const [capability, name] of Object.entries(readings)) {
    assert.equal(iconName(null, capability), name);
    assert.match(MDI[name], /^M[0-9 ,.MLHVCSQTAZmlhvcsqtaz-]+$/, name);
  }
  assert.equal(iconName({ domain: "todo" }, "todo"), "clipboard-list");
  for (const name of ["speaker", "water-percent", "tablet", "label-outline", "devices", "microphone", "remote", "magnify"]) {
    assert.match(MDI[name], /^M[0-9 ,.MLHVCSQTAZmlhvcsqtaz-]+$/, name);
  }
});

const PLACE = {
  capability_ids: ["lighting", "interface"],
  capability_kinds: { lighting: "entity", interface: "device" },
  labels: [
    { label_id: "lamps", name: "Lamps" },
    { label_id: "kids", name: "Kids" },
  ],
  capabilities: {
    lighting: [
      { id: "light.den", kind: "entity", domain: "light", label: "Den", in_scope: true, available: true, labels: ["lamps"] },
      { id: "light.nursery", kind: "entity", domain: "light", label: "Nursery", in_scope: true, available: true, labels: ["kids"] },
      { id: "light.plain", kind: "entity", domain: "light", label: "Plain", in_scope: true, available: true, labels: [] },
      { id: "light.porch", kind: "entity", domain: "light", label: "Porch", in_scope: false, available: true, labels: ["lamps"] },
    ],
    interface: [{ id: "dev-ipad", kind: "device", domain: null, label: "iPad", in_scope: true, available: true, labels: [] }],
  },
  vocabulary: [],
};

test("selector options: Area first, Show all per selector, selected excluded, Labels OR", () => {
  const ids = (options) => options.map((o) => o.id);
  const group = (extra = {}) => [{ name: "Lights", capability: "lighting", targets: [], labels: [], ...extra }];
  assert.deepEqual(ids(targetOptions(PLACE, group(), 0, false)), ["light.den", "light.nursery", "light.plain"]);
  assert.deepEqual(ids(targetOptions(PLACE, group(), 0, true)), ["light.den", "light.nursery", "light.plain", "light.porch"]);
  assert.deepEqual(ids(targetOptions(PLACE, group({ targets: ["light.den"] }), 0, false)), ["light.nursery", "light.plain"]);
  // Any chosen Label matches (OR); Show all still applies only to scope.
  assert.deepEqual(ids(targetOptions(PLACE, group({ labels: ["lamps", "kids"] }), 0, false)), ["light.den", "light.nursery"]);
  assert.deepEqual(ids(targetOptions(PLACE, group({ labels: ["lamps"] }), 0, true)), ["light.den", "light.porch"]);
  // Saved assignments are independent of filters: a row's own value is always kept.
  const filtered = group({ targets: ["light.plain"], labels: ["lamps"] });
  assert.ok(ids(groupOptions(PLACE, filtered, 0, 0, false)).includes("light.plain"));
  assert.deepEqual(vocabularyPayload(filtered, PLACE.capability_kinds), [{ name: "Lights", capability: "lighting", entity_ids: ["light.plain"] }]);
  // Entities show their entity ID as the secondary line; devices none.
  assert.equal(targetOptions(PLACE, group(), 0, false)[0].secondary, "light.den");
  const tablet = [{ name: "Tablet", capability: "interface", targets: [], labels: [] }];
  assert.equal(targetOptions(PLACE, tablet, 0, false)[0].secondary, "");
  // Label options exclude the Labels already chosen.
  assert.deepEqual(labelOptions(PLACE, group({ labels: ["lamps"] })[0]).map((l) => l.id), ["kids"]);
});

test("a device family commissions devices; the API sends defaults only when there are some", async () => {
  const groups = [{ name: "Wall tablet", capability: "interface", targets: ["dev-ipad"], labels: [] }];
  assert.deepEqual(vocabularyPayload(groups, PLACE.capability_kinds), [{ name: "Wall tablet", capability: "interface", device_ids: ["dev-ipad"] }]);
  const calls = [];
  const hass = { callWS: async (message) => (calls.push(message), {}) };
  const defaults = { interface: { field: "interface", id: "dev-ipad" }, voice_input: null };
  await saveRoom(hass, { exists: true, areaId: "den", selections: {}, defaults });
  await saveRoom(hass, { exists: true, areaId: "den", selections: {}, defaults: {} });
  await saveMergedPlace(hass, { mergedId: "merged~1", name: "G", selections: {}, vocabulary: [], functionNames: {}, defaults });
  assert.deepEqual(calls, [
    { type: "htbw/rooms/update", area_id: "den", selections: {}, defaults },
    { type: "htbw/rooms/update", area_id: "den", selections: {} },
    { type: "htbw/merged_places/update", merged_id: "merged~1", name: "G", selections: {}, vocabulary: [], function_names: {}, defaults },
  ]);
});
