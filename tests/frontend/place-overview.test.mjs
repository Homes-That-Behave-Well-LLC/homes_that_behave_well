// The Place Overview and Setup tabs (WP-19, Issue #265; DL-214, DL-215). Pure views; no
// browser. Synthetic data only. Letters refer to the directive's required tests.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { renderPlaceOverview, renderPlacesList } from "../../custom_components/htbw/frontend/places.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";
import { renderMain } from "../../custom_components/htbw/frontend/views.js";

const ready = (data) => Object.freeze({ status: "ready", data, error: null });
const ADMIN = ready({ version: "0.5.0", is_admin: true, person_id: null });
const USER = ready({ version: "0.5.0", is_admin: false, person_id: null });

const cand = (field, id, label, exists = true) => ({ field, id, label, exists });
const role = (capability, candidates = [], selected = null) => ({ candidates, selected, source: { capability } });
const reading = (id, label, extra = {}) => ({ id, label, exists: true, available: true, value: "21.5", unit: "°C", ...extra });
const target = (id, label, extra = {}) => ({ id, label, exists: true, available: true, ...extra });

// An administrator's Study: a voice input, two speakers with one chosen, an interface Home
// Assistant no longer has, no remote; a temperature reading, no humidity, an unavailable
// illuminance source; two vocabulary terms.
const STUDY_T = reading("sensor.study_temperature", "Study temperature");
const STUDY = {
  kind: "area",
  area_id: "study",
  area: { area_id: "study", name: "Study", icon: null, floor: null },
  stale: false,
  name: "Study",
  merged: null,
  room: {
    configured: true,
    readable: true,
    functions: {
      voice_input: { count: 1, missing: 0 },
      spoken_response_output: { count: 2, missing: 0 },
      music: { count: 2, missing: 0 },
      interface: { count: 1, missing: 1 },
      physical_remote: { count: 0, missing: 0 },
    },
    references: [],
  },
  commissioning: { vocabulary: 2, resources: 4, missing: 1 },
  current: {},
  interaction: {
    voice_input: role("voice_assistant", [cand("voice_input", "assist_satellite.study_voice", "Study voice")], { field: "voice_input", id: "assist_satellite.study_voice" }),
    spoken_response_output: role(
      "media",
      [cand("spoken_response_output", "media_player.study_a", "Study speaker A"), cand("spoken_response_output", "media_player.study_b", "Study speaker B")],
      { field: "spoken_response_output", id: "media_player.study_b" },
    ),
    music: {
      ...role("media", [cand("music", "media_player.study_a", "Study speaker A"), cand("music", "media_player.study_b", "Study speaker B")]),
      follows: "spoken_response_output",
    },
    interface: role("interface", [cand("interface", "tablet-1", "Study tablet", false)]),
    physical_remote: role("remote"),
  },
  environment: {
    mode: "native",
    can_change: true,
    purposes: {
      temperature: { selected: STUDY_T, count: 1, candidates: [{ ...STUDY_T, settable: true }], native: STUDY_T },
      humidity: { selected: null, count: 0, candidates: [], native: null },
    },
    others: {
      illuminance: { count: 1, selected: reading("sensor.study_lux", "Study light level", { available: false, value: null, unit: "lx" }) },
    },
  },
  vocabulary: [
    { name: "Main lights", capability: "lighting", targets: [target("light.study_ceiling", "Study ceiling"), target("light.study_cove", "Study cove")] },
    {
      name: "Lamps",
      capability: "lighting",
      targets: [target("light.study_lamp", "Study lamp", { available: false }), target("light.gone", "light.gone", { exists: false, available: false })],
    },
  ],
};

// What the backend sends a household user for the same Place (Owner decision O3): counts
// and whether each role is configured, never which resource or vocabulary.
const STUDY_USER = { ...STUDY, interaction: undefined, vocabulary: undefined, room: { ...STUDY.room, references: undefined } };

// The same vocabulary as the backend gives it for the Overview (DL-273), and Home Assistant's states.
const item = (name, details, ...entities) => ({ key: `lighting|${name}`, name, capability: "lighting", details, resources: entities.map(([entity_id, label, missing = false]) => ({ entity_id, name: label, missing })) });
const STUDY_ITEMS = {
  events: {},
  view: {
    items: [
      item("Main lights", "shown", ["light.study_ceiling", "Study ceiling"], ["light.study_cove", "Study cove"]),
      item("Lamps", "shown", ["light.study_lamp", "Study lamp"], ["light.gone", "light.gone", true]),
    ],
  },
};
const LIVE = {
  hass: {
    states: {
      "light.study_ceiling": { state: "on", attributes: { brightness: 128 } },
      "light.study_cove": { state: "off", attributes: {} },
      "light.study_lamp": { state: "unavailable", attributes: {} },
    },
    formatEntityState: (s) => ({ on: "On", off: "Off", unavailable: "Unavailable" })[s.state],
  },
};

const view = (path, app, place, extra = {}) => renderMain(parseRoute(path), app, { data: ready(place), form: null, notice: null, overview: STUDY_ITEMS, live: LIVE, ...extra }).value;
const section = (markup, id) => {
  const start = markup.indexOf(`aria-labelledby="${id}"`);
  assert.ok(start >= 0, `section ${id} present`);
  return markup.slice(start, markup.indexOf("</section>", start));
};

test("A: a Place opens on Overview by default; the Place list links to it", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  assert.match(overview, /href="\/htbw\/places\/study\/overview" data-nav aria-current="page"><span>Overview<\/span>/);
  assert.match(overview, /<section class="room overview" aria-label="Overview">/);
  assert.ok(!overview.includes('class="setup-title"'), "Room Setup is not the default");
  const body = (markup) => markup.slice(markup.indexOf('<section class="room overview"'));
  assert.equal(body(view("/places/study/overview", ADMIN, STUDY)), body(overview), "the explicit Overview link is the same view");
  const list = renderPlacesList(ready({ floors: [], places: [{ area_id: "study", name: "Study", floor_id: null, floor: null, commissioning: null, room: null }], merged_places: [], stale_rooms: [] }), { isAdmin: true }).value;
  assert.match(list, /<a class="place-card" href="\/htbw\/places\/study" data-nav>/, "opening a Place opens its Overview");
});

test("B and I: Setup is one tab away, on the same Place, and Overview links each section to it", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  assert.match(overview, /<li><a href="\/htbw\/places\/study\/setup" data-nav ><span>Setup<\/span><\/a><\/li>/);
  for (const [id, name] of [["overview-interaction-title", "Room Interaction"], ["overview-environment-title", "Room Environment"], ["overview-vocabulary-title", "Vocabulary"]]) {
    assert.match(section(overview, id), new RegExp(`<a class="setup-link" href="/htbw/places/study/setup" data-nav aria-label="Change ${name} in Setup">Change in Setup</a>`));
  }
  const setup = view("/places/study/setup", ADMIN, STUDY);
  assert.match(setup, /<span aria-current="page">Setup<\/span>/);
  assert.match(setup, /<h2 class="setup-title">Room Setup<\/h2>/);
  assert.match(setup, /id="environment-title"[\s\S]*id="interaction-title"[\s\S]*id="vocabulary-title"/, "Setup's cards, in Framework order");
  assert.ok(!setup.includes("overview-layout"), "Setup is not the Overview");
  // The subject stays the same Place across both tabs.
  for (const markup of [overview, setup]) {
    assert.match(markup, /id="main-heading" tabindex="-1">Study<\/h1>/);
  }
});

test("C: Room Interaction summarizes each role, microphone and speaker separately, read-only", () => {
  const card = section(view("/places/study", ADMIN, STUDY), "overview-interaction-title");
  assert.match(card, /<span>Voice input<\/span><\/dt><dd><span class="setup-value">Study voice<\/span>/);
  assert.match(card, /<span>Spoken response output<\/span><\/dt><dd><span class="setup-value">Study speaker B<\/span>/, "the chosen speaker");
  assert.ok(!card.includes("Study speaker A"), "only the speaker in use");
  assert.match(card, /<span>Physical remote<\/span><\/dt><dd><span class="subject-meta">Not configured<\/span>/);
  // Read-only: no selector, no Save, no form.
  for (const control of ["<input", "<select", "data-action=\"save-", "<form", "role=\"combobox\""]) {
    assert.ok(!card.includes(control), control);
  }
});

test("D: Room Environment shows what each reading is called and its value, never the device (DL-276)", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  const card = section(overview, "overview-environment-title");
  assert.match(card, /<span>Temperature<\/span><\/dt><dd><span class="setup-value">21\.5 °C<\/span>/);
  assert.ok(!card.includes("Study temperature") && !card.includes("Study light level"), "the device is in Vocabulary and Setup");
  // What the household calls it: the entry that holds the source, else the category's only entry.
  const named = (...items) => section(view("/places/study", ADMIN, STUDY, { overview: { view: { items }, events: {} } }), "overview-environment-title");
  const called = (name, capability, entity) => ({ key: `${capability}|${name}`, name, capability, details: "shown", resources: [{ entity_id: entity, name: "x", missing: false }] });
  const both = named(called("Window", "temperature", "sensor.other"), called("Desk <b>", "temperature", "sensor.study_temperature"));
  assert.match(both, /<span>Desk &lt;b&gt;<\/span><\/dt><dd><span class="setup-value">21\.5 °C</);
  assert.match(named(called("Dampness", "humidity", "sensor.h")), /<span>Dampness<\/span><\/dt><dd><span class="subject-meta">Not configured</);
  assert.match(named(called("One", "temperature", "sensor.a"), called("Two", "temperature", "sensor.b")), /<span>Temperature<\/span>/, "two and neither holds it: never guessed");
  assert.match(card, /<span>Humidity<\/span><\/dt><dd><span class="subject-meta">Not configured<\/span>/);
  assert.ok(!card.includes("data-action=\"save-environment\"") && !card.includes("<input"), "changed only in Setup");
  assert.ok(!card.includes("/config/areas/area/"), "the native Area link stays in Setup");
  // The Overview is a new surface: bundled icons only, never ha-state-icon (DL-177 scope).
  assert.ok(!overview.includes("ha-state-icon"), "no native entity icon outside its approved surfaces");
  assert.ok(view("/places/study/setup", ADMIN, STUDY).includes("ha-state-icon"), "Room Setup keeps its approved native icons");
});

test("Room Environment shows the Place's presence sensors and Device Detectors (DL-281, DL-284)", () => {
  const item = (name, capability, details, ...ids) => ({ key: name, name, capability, details, resources: ids.map((id) => ({ entity_id: id, name: "Model X", missing: false })) });
  const hass = { states: { "binary_sensor.a": { state: "on", attributes: {} } }, formatEntityState: () => "Detected" };
  const items = [item("Anyone <b>", "occupancy", "shown", "binary_sensor.a"), item("Movement", "binary_sensor.motion", "not_permitted", "binary_sensor.m"), item("Lamp", "lights", "shown", "light.x")];
  const card = (proxies, list = items) => section(view("/places/study", ADMIN, { ...STUDY, environment: { ...STUDY.environment, proxies } }, { overview: { view: { items: list }, events: {} }, live: { hass } }), "overview-environment-title");
  const shown = card([{ name: "Study <i>", status: "listening" }, { name: "Desk", status: "turned_off" }]);
  assert.match(shown, /<span>Anyone &lt;b&gt;<\/span><\/dt><dd><div><span class="setup-value" data-live-entity="binary_sensor\.a" data-live-capability="occupancy">Detected</);
  assert.ok(!shown.includes("Model X") && !shown.includes("Lamp"), "called by its vocabulary name; only presence and motion");
  assert.ok(shown.includes("<span>Movement</span>") && !shown.includes("binary_sensor.m\""), "what may not be viewed has no value");
  assert.match(shown, /Study &lt;i&gt;: <span class="setup-value">Working<\/span>/);
  assert.match(shown, /Desk: <span class="subject-meta">Turned off in Home Assistant<\/span>/);
  assert.ok(shown.includes("never who") && shown.includes("not sound. Home Assistant calls them Bluetooth proxies"));
  assert.match(card([], []), /None in this Place/);
  const none = card(undefined, []);
  assert.ok(!none.includes("Bluetooth") && !none.includes("data-presence-row"), "a home without them sees nothing about them");
});

test("Room Environment uses Home Assistant's own rounding, on Overview and in Setup, and stays current (DL-277)", () => {
  const hass = {
    states: { "sensor.study_temperature": { state: "21.4732", attributes: { unit_of_measurement: "°C" } } },
    formatEntityState: (s) => `${Number(s.state).toFixed(1)} °C`,
  };
  const exact = structuredClone(STUDY);
  exact.environment.purposes.temperature.selected.value = "21.4732";
  const overview = section(view("/places/study", ADMIN, exact, { live: { hass } }), "overview-environment-title");
  assert.match(overview, /<span class="setup-value" data-live-entity="sensor\.study_temperature" data-live-capability="temperature">21\.5 °C<\/span>/);
  const setup = section(view("/places/study/setup", ADMIN, exact, { live: { hass } }), "environment-title");
  assert.match(setup, /21\.5 °C/);
  assert.ok(!overview.includes("21.4732") && !setup.includes("21.4732"));
});

test("a link in text has Home Assistant's link colour, never the browser's (DL-277)", () => {
  const css = readFileSync(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url), "utf8");
  assert.match(css, /:where\(a\) \{ color: var\(--primary-color\); \}/);
});

test("E and F: each vocabulary term with its capability and exactly its own devices or entities", () => {
  const card = section(view("/places/study", ADMIN, STUDY), "overview-vocabulary-title");
  // Category, what it is called, the device or entity and its value now (DL-276).
  assert.deepEqual([...card.matchAll(/<th scope="col"[^>]*>([^<]+)</g)].map((m) => m[1]), ["Category", "What you call it", "Device or entity", "Current value"]);
  const term = (name) => card.match(new RegExp(`<tbody[^>]*data-overview-item="lighting\\|${name}"[\\s\\S]*?</tbody>`))[0];
  assert.match(term("Main lights"), /data-label="Category" rowspan="2">Lighting<\/td><th scope="rowgroup"[^>]* rowspan="2">Main lights<\/th><td[^>]*data-label="Device or entity">Study ceiling<\/td><td[^>]*data-label="Current value"><span class="setup-value" data-live-entity="light.study_ceiling" data-live-capability="lighting">On, 50%<\/span><\/td><\/tr><tr role="row"><td[^>]*>Study cove<\/td><td[^>]*><span[^>]*>Off<\/span><\/td>/);
  assert.match(term("Lamps"), /data-label="Category" rowspan="2">Lighting</);
  assert.ok(!term("Lamps").includes("Study ceiling") && !term("Main lights").includes("Study lamp"), "no association is borrowed");
  assert.ok(card.indexOf("Main lights") < card.indexOf("Lamps"), "in the saved order");
  assert.ok(!card.includes("<input") && !card.includes("data-group"), "edited only in Setup");
});

test("G: unconfigured states are shown as such, never filled in", () => {
  const bare = { ...STUDY, room: null, commissioning: null, vocabulary: [], environment: { ...STUDY.environment, purposes: { temperature: { selected: null, count: 0, candidates: [], native: null }, humidity: { selected: null, count: 0, candidates: [], native: null } }, others: {} }, interaction: { voice_input: role("voice_assistant"), spoken_response_output: role("media"), interface: role("interface"), physical_remote: role("remote") } };
  const nothing = { overview: { view: { items: [] }, events: {} } };
  const admin = view("/places/study", ADMIN, bare, nothing);
  assert.match(section(admin, "overview-status-title"), /<span>BehavesWell Setup<\/span><\/dt><dd><span class="subject-meta">No BehavesWell Setup Yet<\/span>/);
  assert.equal((section(admin, "overview-interaction-title").match(/Not configured/g) ?? []).length, 5);
  assert.equal((section(admin, "overview-environment-title").match(/Not configured/g) ?? []).length, 2);
  assert.match(section(admin, "overview-vocabulary-title"), /No vocabulary yet\./);
  // A household user sees no Room sections for a Place that is not set up.
  const user = view("/places/study", USER, { ...bare, interaction: undefined, vocabulary: undefined });
  assert.ok(!user.includes("overview-interaction-title") && !user.includes("overview-vocabulary-title"));
  // Music follows the speaker for spoken answers, and the page says so (DL-314).
  assert.match(section(view("/places/study", ADMIN, STUDY), "overview-interaction-title"), /<span>Play Media<\/span><\/dt><dd><span class="setup-value">Same as Spoken response output<\/span>/);
  // Several speakers and none chosen: it needs attention, never a guess.
  const choose = { ...STUDY, interaction: { ...STUDY.interaction, spoken_response_output: { ...STUDY.interaction.spoken_response_output, selected: null } } };
  assert.match(section(view("/places/study", ADMIN, choose), "overview-interaction-title"), /<span>Spoken response output<\/span><\/dt><dd><span class="warning">Needs attention: choose one\.<\/span>/);
});

test("H: missing and unavailable sources are reported as Home Assistant reports them", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  assert.match(section(overview, "overview-interaction-title"), /<span class="setup-value">Study tablet<\/span> <span class="status warning">unavailable<\/span>/);
  assert.match(section(overview, "overview-environment-title"), /<span>Illuminance<\/span><\/dt><dd> ?<span class="status warning">unavailable<\/span>/);
  const vocabulary = section(overview, "overview-vocabulary-title");
  assert.match(vocabulary, />Study lamp<\/td><td[^>]*><span[^>]*>Unavailable<\/span><\/td>/);
  assert.match(vocabulary, new RegExp(`>light\\.gone</td><td[^>]*><span class="subject-meta">${STRINGS.places.goneFromHomeAssistant}</span></td>`));
  assert.match(section(overview, "overview-status-title"), /Vocabulary: 2 · Devices\/Entities: 4<\/span> <span class="status warning">1 needs attention<\/span>/);
  // An Area removed from Home Assistant, and configuration that cannot be read.
  assert.match(view("/places/study", ADMIN, { ...STUDY, stale: true }), /<span class="warning">Removed from Home Assistant<\/span>/);
  const unreadable = view("/places/study", ADMIN, { ...STUDY, room: { ...STUDY.room, readable: false } });
  assert.match(unreadable, /<span class="warning">Room configuration cannot be read<\/span>/);
  assert.match(unreadable, /This Room&#39;s stored configuration cannot be read\./);
  assert.ok(!unreadable.includes("overview-interaction-title"), "nothing is shown from configuration that cannot be read");
  // Health has no supported source yet, so it has no row until it does (DL-276).
  assert.ok(!section(overview, "overview-status-title").includes("Health"));
  for (const invented of ["Healthy", "Good", "Ready", "Online"]) {
    assert.ok(!section(overview, "overview-status-title").includes(invented), invented);
  }
});

test("I and J: with no activity recorded there is no Activity & Evidence column, event or dialog (DL-276)", () => {
  for (const [app, place] of [[ADMIN, STUDY], [USER, STUDY_USER]]) {
    const overview = view("/places/study", app, place);
    for (const absent of ["<aside", "Activity &amp; Evidence", "No activity to show", "<dialog"]) {
      assert.ok(!overview.includes(absent), absent);
    }
  }
});

test("K: one column of cards, two beside Activity & Evidence where there is room; the vocabulary table stacks on a narrow panel, each value named", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  // Framework order (DL-239): Room Status (Concierge), Room Environment (Truth), then Room
  // Interaction and Vocabulary (Foundation).
  assert.ok(overview.indexOf("overview-status-title") < overview.indexOf("overview-environment-title"));
  assert.ok(overview.indexOf("overview-environment-title") < overview.indexOf("overview-interaction-title"));
  assert.ok(overview.indexOf("overview-interaction-title") < overview.indexOf("overview-vocabulary-title"));
  const css = readFileSync(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url), "utf8").replace(/\r\n/g, "\n");
  assert.match(css, /\.overview \{ container-type: inline-size; max-width: 1280px; \}/);
  assert.match(css, /\.overview-layout \{ display: grid; grid-template-columns: minmax\(0, 1fr\); gap: 16px; align-items: start; \}/);
  assert.ok(!overview.includes("overview-side"), "no column without activity");
  assert.match(css, /@container \(min-width: 880px\) \{\n {2}\.overview-layout:has\(> \.overview-side\) \{/);
  assert.match(css, /\.overview-main, \.overview-side \{ min-width: 0; \}/, "long names wrap instead of overflowing");
  assert.match(css, /@container \(max-width: 600px\) \{\n {2}\.vocabulary-table,[^}]*\{ display: block; \}/);
  assert.match(css, /\.vocabulary-table \[data-label\]::before \{ content: attr\(data-label\) ": ";/);
  // One line where there is room; the words wrap below the list where there isn't.
  // The row takes the full width. Sized to its content, it is narrower than the list's 220px
  // plus the text, so "Change Room Posture" would drop below the list on a wide panel too.
  assert.match(css, /\.field-row\.posture-control \{ flex: 1 1 100%; margin: 0; flex-wrap: wrap; \}/);
  assert.match(css, /\.overview \.setup-card \{ max-width: none; \}/);
});

test("L: keyboard and assistive technology: links, labelled sections, no clickable containers", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  assert.match(overview, /<nav class="perspectives subject-tabs" aria-label="Place views">/);
  // Every labelled section names a heading that exists.
  for (const [, id] of overview.matchAll(/aria-labelledby="([^"]+)"/g)) {
    assert.ok(overview.includes(`id="${id}"`), id);
  }
  // Every control in the Overview is a link or a button; nothing else is clickable.
  const body = overview.slice(overview.indexOf('<section class="room overview"'));
  assert.ok(!/<(div|span|li|p)[^>]*(data-action|onclick|tabindex="0")/.test(body), "no clickable containers");
  for (const [link] of body.matchAll(/<a [^>]*>/g)) {
    assert.match(link, /href="\/htbw\//, "in-panel navigation only");
  }
});

test("O: a Merged Place has the same tabs, its members, and a member Area points to it", () => {
  const merged = {
    ...STUDY,
    kind: "merged",
    area_id: "merged~1",
    area: null,
    name: "Great Room",
    merged: { merged_id: "merged~1", name: "Great Room", floor: "Ground", attention: ["floors_differ"], members: [{ area_id: "kitchen", name: "Kitchen", exists: true }, { area_id: "dining", name: "Dining", exists: false }] },
    environment: { ...STUDY.environment, mode: "merged", can_change: false, purposes: { temperature: { selected: null, count: 2, candidates: [STUDY_T, reading("sensor.b", "Dining temperature")] }, humidity: { selected: null, count: 0, candidates: [] } } },
  };
  const overview = view("/places/merged~1", ADMIN, merged);
  assert.match(overview, /href="\/htbw\/places\/merged~1\/overview" data-nav aria-current="page"/);
  assert.match(overview, /Merged Place · Ground<\/p><ul class="references member-list"><li>Kitchen<\/li>/);
  assert.match(section(overview, "overview-status-title"), /<span>Merged Areas<\/span><\/dt><dd><span class="setup-value">Kitchen<\/span> <span class="status warning">1 missing<\/span>/);
  assert.equal((overview.match(/The merged Areas are now on different Floors in Home Assistant\./g) ?? []).length, 1, "its attention, once");
  assert.match(section(overview, "overview-environment-title"), /2 sources; none is chosen yet\./, "several sources, none chosen");
  assert.ok(!overview.includes("Home Assistant Area</span>"), "a Merged Place is not an Area");
  const member = view("/places/kitchen", ADMIN, { ...STUDY, area_id: "kitchen", name: "Kitchen", merged: { merged_id: "merged~1", name: "Great Room" } });
  assert.match(member, /part of the Merged Place Great Room\. Set it up there\.[\s\S]*href="\/htbw\/places\/merged~1" data-nav>Open Great Room/);
  assert.ok(!member.includes("overview-layout"));
});

test("P: the Overview adds no merge, unmerge, rename or write of its own", () => {
  const overview = view("/places/study", ADMIN, STUDY);
  for (const absent of ["data-form=", "open-merge", "open-unmerge", "data-merged-name", "data-action=\"save-", "data-action=\"add-place\""]) {
    assert.ok(!overview.includes(absent), absent);
  }
  // The Places list keeps its toolbar.
  const list = renderPlacesList(ready({ floors: [], places: [{ area_id: "study", name: "Study", floor_id: null, commissioning: null, room: null }], merged_places: [], stale_rooms: [] }), { isAdmin: true }).value;
  assert.match(list, /data-action="open-merge"[\s\S]*data-action="add-place"/);
});

test("R: a household user sees only what To view lets them see (O3, DL-273)", () => {
  const overview = view("/places/study", USER, STUDY_USER, { overview: { view: { items: [item("Reading light", "private")] }, events: {} } });
  for (const hidden of ["Study voice", "Study speaker", "Study tablet", "Study ceiling", "Study lamp", "light.", "Main lights", "Change in Setup", "assist_satellite."]) {
    assert.ok(!overview.includes(hidden), hidden);
  }
  assert.match(section(overview, "overview-interaction-title"), /<span>Voice input<\/span><\/dt><dd>Configured<\/dd>/);
  assert.match(section(overview, "overview-interaction-title"), /<span>Interface<\/span><\/dt><dd>Configured <span class="status warning">1 missing<\/span><\/dd>/);
  assert.match(section(overview, "overview-vocabulary-title"), />Reading light<\/th><td[^>]* colspan="2"><span class="subject-meta" data-overview-private>Private</);
  const none = view("/places/study", USER, STUDY_USER, { overview: { view: { items: [] }, events: {} } });
  assert.match(section(none, "overview-vocabulary-title"), /Nothing here for you to view yet\./);
  // Readings are what Room Setup already shows every user.
  assert.match(section(overview, "overview-environment-title"), /21\.5 °C/);
});

test("the Overview keeps the last loaded Place on screen and reports a failed refresh or load", () => {
  const failed = { status: "error", data: STUDY, error: { kind: "connection" } };
  const refreshFailed = renderPlaceOverview(failed, { isAdmin: true, setupPath: "/htbw/places/study/setup" }).value;
  assert.match(refreshFailed, /Saved, but this page could not be refreshed\./);
  assert.match(refreshFailed, /overview-status-title/);
  const gone = renderPlaceOverview({ status: "error", data: null, error: { kind: "not_found" } }, { isAdmin: true, setupPath: "x" }).value;
  assert.match(gone, /This Place does not exist in Home Assistant\./);
  assert.match(renderPlaceOverview({ status: "loading", data: null, error: null }, { isAdmin: true, setupPath: "x" }).value, /role="status">Loading…/);
  // Unsaved Setup input is kept while the Overview is shown, and the Overview says so.
  const dirty = renderPlaceOverview(ready(STUDY), { isAdmin: true, setupPath: "/htbw/places/study/setup", dirty: true }).value;
  assert.match(dirty, /Setup has changes that are not saved yet\. This Overview shows what is saved\. <a href="\/htbw\/places\/study\/setup" data-nav>Return to Setup<\/a>/);
});

// Room Posture (DL-236): the current posture in Room Status, only for a Place that uses Room
// Postures, only for a role permitted to see it, and changeable only by a permitted role.
test("Room Posture: Room Status shows the current posture to permitted roles only", () => {
  const status = (place, app = ADMIN) => section(view("/places/study", app, place), "overview-status-title");
  // Not taking part, or not supported (a Merged Place): no row at all.
  assert.ok(!status({ ...STUDY, posture: { supported: true, readable: true, enabled: false } }).includes("Room Posture"));
  assert.ok(!status({ ...STUDY, posture: { supported: false } }).includes("Room Posture"));
  // Not permitted to see it: said so; an administrator is pointed to Settings.
  const hidden = { ...STUDY, posture: { supported: true, readable: true, enabled: true, can_view: false, can_control: false } };
  assert.match(status(hidden, USER), /<span>Room Posture<\/span>.*data-posture-hidden>Your role isn&#39;t permitted to see this Place&#39;s Room Posture\./s);
  assert.ok(!status(hidden, USER).includes("/htbw/entire-home"));
  assert.match(status(hidden), /href="\/htbw\/entire-home\/setup" data-nav>Open Entire Home Setup<\/a>/);
  // Permitted to see, not to change: the current posture without a control.
  const seen = { ...STUDY, posture: { supported: true, readable: true, enabled: true, can_view: true, can_control: false, current: { posture_id: "night", name: "Night" }, options: [{ posture_id: "night", name: "Night" }] } };
  assert.match(status(seen, USER), /data-posture-current="night">Night<\/span>/);
  assert.ok(!status(seen, USER).includes("data-posture-select"), "no control without Control");
  // GAP-54 (DL-240, BW-REQ-2350): seen but not changeable is explained, never a silent absence. An
  // administrator is told where Control is granted; nobody else is sent to Settings.
  const blocked = { ...STUDY, posture: { ...seen.posture, current: null, control_blocked: "not_permitted" } };
  assert.match(status(blocked, USER), /data-posture-control-blocked="not_permitted">Your role can see this posture but isn&#39;t permitted to change it\.<\/p>/);
  assert.ok(!status(blocked, USER).includes("/htbw/entire-home"));
  assert.match(status(blocked), /Room Posture under Can control.*href="\/htbw\/entire-home\/setup" data-nav>Open Entire Home Setup<\/a>/s);
  assert.ok(!status(blocked).includes("data-posture-select"), "explaining grants nothing");
  const unwritable = { ...STUDY, posture: { ...seen.posture, control_blocked: "unavailable" } };
  assert.match(status(unwritable, USER), /data-posture-control-blocked="unavailable">The posture can&#39;t be changed right now because its records can&#39;t be saved\. Home Assistant&#39;s Repairs says why\./);
  // No posture chosen yet: not established, never assumed.
  const none = { ...STUDY, posture: { ...seen.posture, current: null } };
  assert.match(status(none, USER), /data-posture-current="">Not established<\/span><p class="role-status subject-meta">No posture has been chosen/);
  // Permitted to change, with nothing to choose from: said so.
  const empty = { ...STUDY, posture: { ...seen.posture, can_control: true, options: [] } };
  assert.match(status(empty), /This home has no Room Postures to choose from\./);
  // Permitted to change: the choices, the current one selected.
  const control = { ...STUDY, posture: { ...seen.posture, can_control: true } };
  assert.match(status(control), /<select id="posture-select" class="care-select" data-posture-select data-posture-current="night"><option value="night" selected>Night<\/option><\/select>/);
});

// DL-241 (BW-REQ-2325), DL-276: one row, "Room Posture | [Night] Change Room Posture". The list's
// selected value is the current posture, shown once; no separate value repeats it.
test("DL-241: Room Status shows the current posture once, as the list's selected value", () => {
  // BW-REQ-2325 (DL-241).
  const status = (place, app = ADMIN) => section(view("/places/study", app, place), "overview-status-title");
  const posture = { supported: true, readable: true, enabled: true, can_view: true, can_control: true, current: { posture_id: "night", name: "Night" }, options: [{ posture_id: "awake", name: "Awake" }, { posture_id: "night", name: "Night" }] };
  const row = status({ ...STUDY, posture });
  assert.equal(row.match(/>Night</g).length, 1, "the current posture appears once");
  assert.ok(!row.includes('class="setup-value" data-posture-current'), "no standalone value");
  assert.match(row, /<dt><span>Room Posture<\/span><\/dt><dd><div class="field-row posture-control"><select id="posture-select"[^>]*><option value="awake">Awake<\/option><option value="night" selected>Night<\/option><\/select><label for="posture-select">Change Room Posture<\/label><\/div><\/dd>/);
  // None established: the list says so, selects nothing that could be taken for a default, and
  // the reason is tied to it for a screen reader.
  const none = status({ ...STUDY, posture: { ...posture, current: null } });
  assert.match(none, /<select id="posture-select" class="care-select" data-posture-select data-posture-current="" aria-describedby="posture-note"><option value="" selected disabled>Not established<\/option><option value="awake">Awake<\/option><option value="night">Night<\/option><\/select><label for="posture-select">Change Room Posture<\/label><\/div><p class="role-status subject-meta" id="posture-note">No posture has been chosen for this Place yet\.<\/p>/);
  assert.equal(none.match(/Not established/g).length, 1);
  // Seeing without Control keeps the plain value and offers no list.
  const seen = status({ ...STUDY, posture: { ...posture, can_control: false } }, USER);
  assert.match(seen, /data-posture-current="night">Night<\/span>/);
  assert.ok(!seen.includes("<select"));
});

// DL-238 (GAP-52, GAP-53): a saved posture that can't be used now, Areas of a Merged Place
// that differ, and operational records that can't be read: none is assumed.
test("Room Posture: a posture that is not restored is said so, never substituted", () => {
  const status = (place) => section(view("/places/study", USER, place), "overview-status-title");
  const base = { supported: true, readable: true, enabled: true, can_view: true, can_control: false, current: null, options: [{ posture_id: "night", name: "Night" }] };
  assert.match(status({ ...STUDY, posture: { ...base, not_restored: true } }), /The posture saved for this Place is no longer available, so none is assumed\./);
  assert.match(status({ ...STUDY, posture: { ...base, merged: true, members_agree: false } }), /The Areas of this Merged Place hold different postures\./);
  const unavailable = status({ ...STUDY, posture: { ...base, available: false } });
  assert.match(unavailable, /The current posture can&#39;t be read right now\./);
  assert.ok(!unavailable.includes("data-posture-select"));
});

test("a Merged Place says how its speakers play as one (DL-301)", () => {
  const shown = (together) => renderPlaceOverview(ready({ ...STUDY, together: { spoken_response_output: { speakers: ["Kitchen", "Living Room"], grouped: true, left_out: [], music_assistant: true, ...together } } }), { isAdmin: true, setupPath: "x" }).value;
  const T = STRINGS.places.together;
  assert.match(shown({}), /data-together="grouped">Kitchen and Living Room play together/);
  assert.ok(!shown({}).includes(T.noMusicAssistant));
  assert.match(shown({ left_out: ["Kitchen"] }), /Kitchen isn(&#39;|&#x27;|')t available/);
  const apart = shown({ grouped: false });
  assert.match(apart, /data-together="apart"/);
  assert.match(apart, /isn(&#39;|&#x27;|')t ready yet/);
  assert.ok(shown({ grouped: false, music_assistant: false }).includes(T.noMusicAssistant));
});
