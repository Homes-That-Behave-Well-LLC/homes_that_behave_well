// The Entire Home page (DL-273; WP-13, WP-24, WP-26): its tabs, what its Overview shows and to
// whom, today's use from Home Assistant's own statistics, and the words the panel uses for the
// home and the household. Stand-ins for Home Assistant; synthetic data only.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { givenHomeName, meterStatistics, readUsage, renderEntireHomeOverview } from "../../custom_components/htbw/frontend/entire-home.js";
import { HOME_SETUP, buildPath, parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";
import { renderMain } from "../../custom_components/htbw/frontend/views.js";

const HASS = (extra = {}) => ({ states: {}, language: "en-US", config: { location_name: "Home" }, ...extra });
const APP = (isAdmin) => ({ status: "ready", data: { version: "0.0.0", is_admin: isAdmin }, error: null });
const METERS = [
  { kind: "grid_import", name: "", statistic: "sensor.grid" },
  { kind: "water", name: "Garden", statistic: "sensor.water" },
];
const VIEW = {
  items: [{ key: "weather|Outside", name: "Outside", capability: "weather", details: "shown", resources: [{ entity_id: "weather.home", name: "Outside", missing: false }] }],
  home: {
    energy: { details: "shown", meters: METERS },
    ai_source: { name: "Synthetic AI", available: true, web_search: true },
    postures: [{ posture_id: "night", name: null, default_name: "Night" }, { posture_id: "posture~1", name: "Movie", default_name: null }],
  },
};
const overview = (view = VIEW, { usage, isAdmin = false, hass = HASS() } = {}) =>
  renderEntireHomeOverview({ isAdmin, setupPath: buildPath(HOME_SETUP), overview: { view, events: {}, usage }, live: { hass } }).value;

test("DL-291: the Overview says whether the AI service searches the web, where it can", () => {
  const row = (web_search) => overview({ ...VIEW, home: { ...VIEW.home, ai_source: { ...VIEW.home.ai_source, web_search } } });
  assert.match(row(true), /Searches the web[\s\S]{0,80}>On</);
  assert.match(row(false), /Searches the web[\s\S]{0,80}>Off</);
  assert.doesNotMatch(row(null), /Searches the web/);
});

test("Entire Home has an Overview, which opens, and a Setup; earlier Settings links open Setup", () => {
  const page = (path, isAdmin = true) => renderMain(parseRoute(path), APP(isAdmin), { live: { hass: HASS() } }).value;
  assert.match(page("/entire-home"), /aria-label="Entire Home views"><ul><li><a href="\/htbw\/entire-home\/overview" data-nav aria-current="page"><span>Overview/);
  for (const path of ["/entire-home/setup", "/settings"]) {
    assert.match(page(path), /href="\/htbw\/entire-home\/setup" data-nav aria-current="page"><span>Setup/, path);
  }
  assert.match(page("/entire-home/setup", false), /data-settings-admin-only/, "Setup stays an administrator's");
  assert.doesNotMatch(page("/entire-home", false), /data-settings-admin-only/, "everybody has the Overview");
  assert.match(page("/entire-home/nothing"), /Page not found/);
  assert.equal(parseRoute("/entire-home/setup/more").valid, false);
  assert.equal(buildPath({ destination: "entire-home" }), "/htbw/entire-home");
});

test("DL-276: the heading has the Entire Home icon, and the home's own name in it only when somebody gave it one", () => {
  const page = (location_name) => renderMain(parseRoute("/entire-home"), APP(false), { live: { hass: HASS({ config: { location_name } }) } }).value;
  assert.match(page("Synthetic <House>"), /<div class="title-row"><svg [^]*?tabindex="-1">Entire Home: Synthetic &lt;House&gt;<\/h1><\/div>/);
  for (const plain of ["Home", " Home ", "Entire Home", "", undefined]) {
    assert.match(page(plain), /tabindex="-1">Entire Home<\/h1>/, String(plain));
  }
  assert.equal(givenHomeName(null), "");
});

test("the Overview shows what is set up for the home: services, use, AI source and postures", () => {
  const shown = overview(VIEW, { usage: { "sensor.grid": { value: 1234.56, unit: "kWh" }, "sensor.water": null } });
  for (const id of ["home-energy-overview-title", "home-services-overview-title", "home-ai-overview-title", "home-postures-overview-title"]) {
    assert.ok(shown.includes(`id="${id}"`), id);
  }
  // The two short cards first, then the vocabulary, as Setup has them (DL-276).
  const at = (id) => shown.indexOf(`id="${id}"`);
  assert.ok(at("home-ai-overview-title") < at("home-postures-overview-title") && at("home-postures-overview-title") < at("home-services-overview-title"));
  assert.ok(!shown.includes("Activity &amp; Evidence"), "shown once something is recorded");
  assert.match(shown, /data-energy-use="sensor\.grid">1,234\.6 kWh so far today</);
  assert.match(shown, /Garden<\/span>.*data-energy-use="sensor\.water">Nothing recorded today</s);
  assert.ok(shown.includes("Synthetic AI") && shown.includes("<li>Night</li>") && shown.includes("<li>Movie</li>"));
  assert.match(overview(), /data-energy-use="sensor\.grid">Reading…</, "not yet read is not nothing used");
  assert.ok(!shown.includes("/htbw/entire-home/setup"), "no Setup link for anyone but an administrator");
  assert.ok(overview(VIEW, { isAdmin: true }).includes("/htbw/entire-home/setup"));
});

test("only what is set up appears, and what may not be seen says so without its details", () => {
  const nothing = overview({ items: [], home: { energy: null, ai_source: null, postures: [] } });
  for (const id of ["home-energy-overview-title", "home-ai-overview-title", "home-postures-overview-title"]) {
    assert.ok(!nothing.includes(id), id);
  }
  assert.ok(nothing.includes(STRINGS.entireHome.empty));
  for (const details of ["private", "not_permitted"]) {
    const held = overview({ items: [], home: { energy: { details, meters: [] }, ai_source: null, postures: [] } });
    assert.match(held, /id="home-energy-overview-title".*data-overview-private>/s);
    assert.ok(!held.includes("data-energy-use"));
  }
  const gone = overview({ items: [], home: { energy: null, ai_source: { name: "Synthetic AI", available: false }, postures: [] } });
  assert.ok(gone.includes(STRINGS.settings.aiSource.unavailable("Synthetic AI").replaceAll("'", "&#39;")));
});

test("every section of Entire Home's Setup has been given its place on the Overview", () => {
  // A new Setup section fails here until somebody decides what the Overview shows of it.
  const source = readFileSync(new URL("../../custom_components/htbw/frontend/settings.js", import.meta.url), "utf8");
  const cards = new Set(source.match(/(?<=")settings-[a-z]+-title(?=")/g));
  const decided = {
    "settings-home-title": "home-services-overview-title",
    "settings-ai-title": "home-ai-overview-title",
    "settings-assist-title": "home-ai-overview-title",
    "settings-speech-title": "home-ai-overview-title",
    "settings-energy-title": "home-energy-overview-title",
    "settings-postures-title": "home-postures-overview-title",
    // Rules with nothing current to show (DL-273): they stay in Setup.
    "settings-roles-title": null,
    "settings-functions-title": null,
  };
  assert.deepEqual([...cards].sort(), Object.keys(decided).sort());
  const page = readFileSync(new URL("../../custom_components/htbw/frontend/entire-home.js", import.meta.url), "utf8");
  for (const id of Object.values(decided).filter(Boolean)) {
    assert.ok(page.includes(`"${id}"`), id);
  }
});

test("BW-REQ-2571: whether BehavesWell answers in Assist, and what an administrator still has to do", () => {
  const ASSIST = { available: true, added: false, preferred: false, fallback: null, can_add: true, local_first: false, other_devices: [] };
  const card = (assist, { isAdmin = true, state = null } = {}) => {
    const view = { items: [], home: { energy: null, ai_source: null, postures: [], assist: { ...ASSIST, ...assist } } };
    return renderEntireHomeOverview({ isAdmin, setupPath: buildPath(HOME_SETUP), overview: { view, events: {} }, live: { hass: HASS() }, assist: state }).value;
  };
  const missing = card({});
  assert.match(missing, /AI service<.*Not chosen<.*No one<.*data-assist-status="missing">Not in Assist yet</s);
  assert.match(missing, /data-action="assist-add">Add BehavesWell to Assist</);
  assert.match(card({}, { state: { pending: true } }), /data-action="assist-add" disabled>Adding…</);
  assert.match(card({}, { state: { error: "assist_add_by_hand" } }), /data-assist-error>Home Assistant couldn&#39;t add it by itself/);
  const added = card({ added: true, can_add: false, fallback: "Dev <Assistant>", local_first: true });
  assert.match(added, /Dev &lt;Assistant&gt;.*data-assist-status="added".*Set as preferred.*Prefer handling commands locally/s);
  assert.ok(!added.includes("assist-add"));
  const ready = card({ added: true, preferred: true, can_add: false, other_devices: ["Den voice"] });
  assert.match(ready, /data-assist-status="preferred">Your preferred assistant<.*use another assistant: Den voice/s);
  // Voice recognition (DL-293): shown with the App only, and what connects it.
  assert.ok(!ready.includes("data-voice-status"));
  assert.match(card({ voice: "not_chosen" }), /data-voice-status="not_chosen">Off<.*choose a speech-to-text service/s);
  assert.match(card({ added: true, voice: "chosen" }), /data-voice-status="chosen">Not connected yet<.*set Speech-to-text to BehavesWell Core/s);
  assert.match(card({ added: true, preferred: true, voice: "connected" }), /data-voice-status="connected">On</);
  const theirs = card({ added: true, can_add: false, voice: "chosen" }, { isAdmin: false });
  assert.match(theirs, /data-assist-status="added"/);
  assert.ok(!theirs.includes("data-assist-steps") && !theirs.includes("/config/") && !theirs.includes("Not chosen"));
});

test("today's use adds Home Assistant's hourly changes since local midnight, and changes nothing", async () => {
  const calls = [];
  const hass = {
    callWS: async (msg) => {
      calls.push(msg);
      return msg.type === "recorder/get_statistics_metadata"
        ? [
            { statistic_id: "sensor.grid", display_unit_of_measurement: "kWh", statistics_unit_of_measurement: "Wh" },
            { statistic_id: "sensor.water", display_unit_of_measurement: null, statistics_unit_of_measurement: "gal" },
            { statistic_id: "sensor.other", statistics_unit_of_measurement: "x" },
          ]
        : { "sensor.grid": [{ change: 1.5 }, { change: null }, { change: 2 }], "sensor.water": [] };
    },
  };
  const now = new Date(2026, 2, 3, 15, 30);
  const ids = meterStatistics({ home: { energy: { meters: [...METERS, METERS[0]] } } });
  assert.deepEqual(ids, ["sensor.grid", "sensor.water"], "each once");
  assert.deepEqual(await readUsage(hass, ids, now), { "sensor.grid": { value: 3.5, unit: "kWh" }, "sensor.water": null });
  assert.deepEqual(calls.map((c) => c.type).sort(), ["recorder/get_statistics_metadata", "recorder/statistics_during_period"]);
  assert.equal(calls.find((c) => c.period).start_time, new Date(2026, 2, 3).toISOString());
  assert.deepEqual(await readUsage({ callWS: async () => { throw { code: "unknown_command" }; } }, ["sensor.grid"]), { "sensor.grid": null });
  assert.deepEqual(await readUsage(null, []), {}, "nothing is asked when there is no meter");
  assert.deepEqual(meterStatistics(null), []);
});

// The names in use (DL-273). "household" is the people; "the home" is the place, its settings,
// devices and data; "Entire Home" is the page and the scope.
const FORMER = [/Core Settings/, /\bin Settings\b(?! >)/, /Open Settings\b(?! >)/, /Go to Home\b/, /Our Home/, /\bHTBW\b/, /[Hh]ousehold (configuration|settings?|mailbox|energy)\b/, /[Tt]h(e|is) household('s (external|Connected|Room|AI|calendars|assets)| (keeps|deletes))/, /\bthe Home\b(?! Assistant)/];

function* texts(value, path = "") {
  if (typeof value === "string") {
    yield [path, value];
  } else if (typeof value === "function") {
    let said = null;
    try {
      said = value("Synthetic", "Synthetic", "Synthetic");
    } catch {
      // Takes something other than text; its source is checked instead.
    }
    yield [path, typeof said === "string" ? said : value.toString()];
  } else if (value && typeof value === "object") {
    for (const [key, held] of Object.entries(value)) {
      yield* texts(held, `${path}/${key}`);
    }
  }
}

test("no text anyone reads uses the former names", () => {
  const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
  const everything = [
    ...texts(STRINGS, "panel"),
    ...texts(JSON.parse(read("custom_components/htbw/strings.json")), "integration"),
    ["app", read("apps/htbw_voice_evidence/translations/en.yaml")],
  ];
  const found = everything.flatMap(([path, text]) => FORMER.filter((former) => former.test(text)).map((former) => `${path}: ${former}: ${text.slice(0, 120)}`));
  assert.deepEqual(found, []);
});
