// The Assets pages (WP-50, #222; DL-322): the home's Assets by room, one Asset's Overview and
// Setup, adding, changing and removing one, and its Home Assistant labels. The markup first, then
// the real panel element with minimal browser stand-ins and a scripted connection. Synthetic only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { rangePlace, ASSET_LIST, assetChanges, assetListWith, assetReady, assetRows, assetsKey, newAssetChanges, pictureOf, renderAssetNew, renderAssetOverview, renderAssetSetup, renderAssetsList, suggestionDraft } from "../../custom_components/htbw/frontend/assets.js";
import { proposalDraft, proposalMarks, proposalText } from "../../custom_components/htbw/frontend/asset-profile.js";
import { dutyDraft } from "../../custom_components/htbw/frontend/asset-duty.js";
import { insuranceCsv } from "../../custom_components/htbw/frontend/asset-worth.js";
import { activityDetails } from "../../custom_components/htbw/frontend/activity.js";
import { renderPersonOverview } from "../../custom_components/htbw/frontend/people.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";
import { cardDirty, cardPayload } from "../../custom_components/htbw/frontend/settings.js";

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
let lastPath = null;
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
globalThis.history = {
  pushState: (_state, _title, path) => (navigations++, (lastPath = path)),
  replaceState: () => {},
};
globalThis.window = { dispatchEvent: () => {}, addEventListener: () => {}, removeEventListener: () => {} };
globalThis.CSS = { escape: (value) => String(value) };
// A minimal element: closest() and matches() over its own attributes and classes only.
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
    // A selector list matches when any of its selectors does.
    if (selector.includes(",")) {
      return selector.split(",").some((one) => this.closest(one.trim()) !== null) ? this : null;
    }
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
    return this.closest(selector) !== null;
  }
};
const click = (panel, attributes) =>
  panel._onClick({ target: new Element(attributes), button: 0, defaultPrevented: false, preventDefault() {} });

await import(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url).href);

const PIANO = "asset~1";
const ready = (data) => ({ status: "ready", data, error: null });
const shown = (text) => text.replaceAll("'", "&#39;");
const count = (text, part) => text.split(part).length - 1;

const list = (more = {}) => ({
  available: true,
  can_view: true,
  can_change: true,
  types: [{ type: "instrument", name: null }, { type: "other", name: null }],
  floors: [{ floor_id: "up", name: "Upstairs" }],
  areas: [
    { area_id: "den", name: "Den", floor_id: "up" },
    { area_id: "hall", name: "Hall", floor_id: null },
    { area_id: "empty", name: "Empty Room", floor_id: "up" },
  ],
  assets: [
    { asset_id: "asset~2", name: "Furnace", type: "other", icon: null, area_id: null, area: null, area_missing: false, limits: 0 },
    { asset_id: "asset~3", name: "Lost <b>", type: "other", icon: null, area_id: "gone", area: null, area_missing: true, limits: 0 },
    { asset_id: PIANO, name: "Piano", type: "instrument", icon: null, area_id: "den", area: "Den", area_missing: false, limits: 2 },
  ],
  ...more,
});

const piano = (more = {}) => ({
  asset_id: PIANO, name: "Piano", type: "instrument", icon: null, area_id: "den", area: "Den", area_missing: false,
  description: "Play it gently.",
  details: { maker: "Synthetic Pianos", serial_number: "S-1" },
  device: null,
  tracker: null,
  placement: {},
  limits: [],
  worth: { about: {}, values: [], currency: "USD" },
  duties: [],
  documents: [],
  custody: { away: null, periods: [] },
  matters: { level: "critical", reason: "household" },
  caretakers: [{ person_id: "person.alex", name: "Alex" }],
  called: [{ place: "Den", name: "Piano" }, { place: null, name: "Instruments" }],
  labels: [{ label_id: "asset", name: "Asset" }],
  can_change: true,
  edit: {
    currency: "USD",
    storage: true,
    trackers: [{ tracker_id: "t1", name: "Piano tag", area: "Hall" }],
    placement: { near_window: ["yes", "no"], faces: ["north", "south"], light: ["direct", "shaded"], sealed: ["yes", "no"] },
    types: [{ type: "instrument", name: null }, { type: "other", name: null }],
    areas: [{ area_id: "den", name: "Den" }, { area_id: "hall", name: "Hall" }],
    labels: [{ label_id: "art", name: "Art" }, { label_id: "asset", name: "Asset" }],
    levels: ["routine", "critical"],
    reasons: ["household", "safety"],
    descriptions: { guest: "Play it gently." },
    readings: [
      { purpose: "temperature", unit: "°F", now: 71.4, now_unit: "°F" },
      { purpose: "humidity", unit: "%", now: null, now_unit: null },
    ],
    people: [{ person_id: "person.alex", name: "Alex" }, { person_id: "person.sam", name: "Sam" }],
    devices: [{ device_id: "d1", name: "Player", area_id: "den", maker: "Else", model: "P1", serial_number: null }],
  },
  activity: { items: [{ at: "2027-01-01T10:00:00+00:00", kind: "saved", actor: { who: "you" }, capabilities: [], name: null, basis: null, changes: [{ field: "asset_matters", item: "level", before: null, after: "critical" }] }], more: false },
  ...more,
});

test("every Asset is one row with its floor, place, type and limits, and its name opens its Overview", () => {
  const page = renderAssetsList(ready(list())).value;
  assert.equal(count(page, '<tr role="row">'), 4, "a heading and three Assets");
  assert.ok(page.includes("Lost &lt;b&gt;"), "names are escaped");
  assert.ok(page.includes('href="/htbw/assets/asset~1"') && !page.includes("asset~1/setup") && page.includes("3 assets") && page.includes('data-action="asset-add"'));
  assert.match(page, /Piano<\/a>[\s\S]*Upstairs<[\s\S]*Den<[\s\S]*Musical instrument<[\s\S]*>2</);
  assert.match(page, /aria-sort="ascending"><button[^>]*data-column="name"/);
  assert.ok(!page.includes("Empty Room"), "only what is in the list can be chosen");
  assert.ok(!page.includes("asset-list-clear"));
  assert.ok(renderAssetsList(ready(list({ can_change: false }))).value.includes('href="/htbw/assets/asset~1"'));
  assert.match(renderAssetsList(ready(list({ assets: [] }))).value, /No assets yet/);
});

test("the status says its color in words and why, and is found and sorted by urgency (DL-331)", () => {
  const view = list();
  view.assets[0].status = { status: "yellow", reasons: [] };
  view.assets[2].status = { status: "red", reasons: [] };
  const names = (shown) => assetRows(view, { ...ASSET_LIST, ...shown }).map((row) => row.name);
  assert.deepEqual(names({ sort: "status" }), ["Piano", "Furnace", "Lost <b>"]);
  assert.deepEqual(names({ status: "red" }), ["Piano"]);
  assert.deepEqual(names({ status: "unknown" }), ["Lost <b>"], "what isn't known is never good");
  assert.match(renderAssetsList(ready(view)).value, /data-asset-status="red">Red</);

  const limits = [{ purpose: "humidity", low: 40, high: 60, unit: "%", now: 65, now_unit: "%", compared: 65, standing: "above" }];
  const over = (more) => renderAssetOverview(ready(piano({ limits, ...more }))).value;
  const reason = (why, strain = 0, purpose = "humidity") => ({ purpose, status: "yellow", why, strain });
  const page = over({ status: { status: "yellow", reasons: [reason("outside", 21), reason("missing", 0, "ozone")] } });
  assert.match(page, /data-asset-status="yellow">Yellow</);
  assert.ok(page.includes("Humidity is outside its limits.") && page.includes("Strain 21 %") && page.includes("There is no reading for Ozone."));
  assert.ok(page.includes("At 100 % the asset is at risk."));
  assert.ok(over({ status: { status: "green", reasons: [] } }).includes("Every reading is within its limits."));
  assert.ok(over({ limits: [], status: { status: "unknown", reasons: [] } }).includes("No environment limits are set for it."));
  assert.ok(over({}).includes(shown("Its status can't be read right now.")));
});

test("after water somebody says they checked it, and a refusal says why", async () => {
  const wet = piano({ status: { status: "red", reasons: [{ purpose: "leak", status: "red", why: "water", strain: 100 }] }, water: { at: "2027-01-01T10:00:00Z", checked: null } });
  const without = renderAssetOverview(ready({ ...wet, can_change: false })).value;
  assert.ok(without.includes("Water was detected in its room.") && without.includes("Not checked yet") && !without.includes("asset-checked"));
  const answers = { "htbw/assets/get": wet };
  const { panel, page, calls } = await open(`/assets/${PIANO}`, answers);
  assert.ok(page().includes('data-action="asset-checked"') && !page().includes("Strain 100"));
  answers["htbw/assets/checked"] = () => Promise.reject({ code: "asset_still_wet" });
  click(panel, { "data-action": "asset-checked" });
  await settle();
  assert.ok(page().includes("A leak sensor in its room still detects water."));
  answers["htbw/assets/checked"] = () => ({ ...wet, status: { status: "green", reasons: [] }, water: { ...wet.water, checked: { at: "2027-01-01T11:00:00Z", name: "Alex" } } });
  click(panel, { "data-action": "asset-checked" });
  await settle();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/checked", asset_id: PIANO });
  assert.ok(page().includes(" by Alex") && !page().includes('data-action="asset-checked"'));
});

test("a limit has its own danger, weight and hours, or follows the home (DL-331)", () => {
  const care = { weights: ["low", "moderate", "high"], hours_max: 8760, readings: [{ purpose: "humidity", weight: "moderate", hours: 24 }] };
  const held = { purpose: "humidity", low: 40, high: 60, unit: "%", now: null, standing: "unknown", compared: null };
  const asset = piano({ limits: [held], edit: { ...piano().edit, care, water_applies: true } });
  const setup = (draft = {}, one = asset) => renderAssetSetup(ready(one), { edit: { draft } }).value;
  assert.ok(setup().includes(shown("The home's (Moderate)")) && setup().includes('placeholder="24"') && !/limit-more" open/.test(setup()));
  assert.equal(count(setup(), 'data-asset-field="weight:'), 1, "only for a reading that can turn it red");
  assert.match(setup({ "weight:humidity": "high" }), /limit-more" open/);
  const changes = (draft) => assetChanges(asset, draft, "limits");
  assert.deepEqual(changes({ "danger_high:humidity": "70", "weight:humidity": "high", "hours:humidity": "0.5" }), {
    limits: { humidity: { low: 40, high: 60, unit: "%", danger_high: 70, weight: "high", hours: 0.5 } },
  });
  const own = piano({ limits: [{ ...held, danger_high: 70, weight: "high" }], edit: asset.edit });
  assert.deepEqual(assetChanges(own, { "low:humidity": "45" }), { limits: { humidity: { low: 45, high: 60, unit: "%", danger_high: 70, weight: "high" } } }, "what it has of its own stays");
  assert.deepEqual(assetChanges(own, { "weight:humidity": "" }), { limits: { humidity: { low: 40, high: 60, unit: "%", danger_high: 70 } } });
  assert.deepEqual(changes({ "na:leak": true }), { limits: { leak: { applies: false } } });
  const dry = piano({ limits: [], edit: { ...asset.edit, water_applies: false } });
  assert.deepEqual(assetChanges(dry, { "na:leak": false }), { limits: { leak: null } });
});

test("the home's times and weights are saved only where they differ and make sense (DL-331)", () => {
  const view = { asset_care: { settle: 5, clear: 10, minutes_max: 120, hours_max: 8760, weights: ["low", "moderate"], readings: [{ purpose: "humidity", weight: "moderate", hours: 24 }] } };
  const sent = (draft) => cardPayload(view, { asset_care: draft }, "asset_care").changes;
  assert.deepEqual(sent({ settle: "5", "hours:humidity": " 24 " }), {});
  assert.deepEqual(sent({ settle: "8", "weight:humidity": "low" }), { asset_care: { settle: 8, readings: { humidity: { weight: "low", hours: 24 } } } });
  for (const wrong of [{ settle: "0" }, { clear: "1.5" }, { clear: "121" }, { "hours:humidity": "" }, { "hours:humidity": "9000" }]) {
    assert.deepEqual(sent(wrong), {}, JSON.stringify(wrong));
  }
  assert.deepEqual(cardPayload({}, { asset_care: { settle: "8" } }, "asset_care").changes, {});
});

test("filters and words narrow the list, and each column sorts both ways", () => {
  const names = (shown) => assetRows(list(), { ...ASSET_LIST, ...shown }).map((row) => row.name);
  assert.deepEqual(names({}), ["Furnace", "Lost <b>", "Piano"]);
  assert.deepEqual(names({ down: true }), ["Piano", "Lost <b>", "Furnace"]);
  assert.deepEqual(names({ query: " DEN pia " }), ["Piano"]);
  assert.deepEqual(names({ floor: "up" }), ["Piano"]);
  assert.deepEqual(names({ floor: "~none" }), ["Furnace", "Lost <b>"]);
  assert.deepEqual(names({ place: "~home" }), ["Furnace"]);
  assert.deepEqual(names({ place: "~gone" }), ["Lost <b>"]);
  assert.deepEqual(names({ type: "instrument", limits: "some" }), ["Piano"]);
  assert.deepEqual(names({ limits: "none", query: "piano" }), []);
  assert.deepEqual(names({ sort: "limits", down: true }), ["Piano", "Furnace", "Lost <b>"]);
  assert.deepEqual(names({ sort: "floor" }), ["Piano", "Furnace", "Lost <b>"], "what has no floor is last");
  assert.deepEqual(names({ sort: "floor", down: true }), ["Piano", "Furnace", "Lost <b>"]);
  const shown = { ...ASSET_LIST, place: "den" };
  assert.equal(assetListWith(list(), shown, { floor: "up" }).place, "den");
  assert.equal(assetListWith(list(), shown, { floor: "~none" }).place, "", "a place that isn't on it");
  const page = renderAssetsList(ready(list()), { ...ASSET_LIST, floor: "up", query: '"x' }).value;
  assert.ok(page.includes("No asset matches.") && page.includes("asset-list-clear") && page.includes('value="&quot;x"'));
  assert.ok(!/id="asset-filter-place"[\s\S]*?~home[\s\S]*?<\/select>/.test(page.split('id="asset-filter-type"')[0]), "a floor narrows the places");
});

test("the list keeps what was chosen, and typing changes only the results", async () => {
  const { panel, page } = await open("/assets");
  choose(panel, { tag: "select", "data-assets-filter": "floor" }, { value: "up" });
  assert.match(page(), /1 of 3 assets/);
  choose(panel, { tag: "select", "data-assets-sort": "" }, { value: "type" });
  click(panel, { "data-action": "asset-sort", "data-column": "type" });
  assert.match(page(), /aria-sort="descending"><button[^>]*data-column="type"/);
  const before = page();
  const results = {};
  panel.shadowRoot.getElementById = (id) => (id === "asset-results" ? results : null);
  panel._onInput({ target: Object.assign(new Element({ tag: "input", "data-assets-query": "" }), { value: "nothing" }) });
  assert.ok(results.innerHTML.includes("No asset matches.") && page() === before);
  panel.route = { prefix: "/htbw", path: "/assets/new" };
  await settle();
  panel.route = { prefix: "/htbw", path: "/assets" };
  await settle();
  assert.ok(page().includes('value="nothing"') && page().includes("No asset matches."));
  click(panel, { "data-action": "asset-list-clear" });
  assert.match(page(), /3 assets/);
  assert.match(page(), /aria-sort="descending"/, "the order stays");
});

test("without the right there is nothing to start: no list, no Add, no Setup", () => {
  const none = renderAssetsList(ready(list({ can_view: false, can_change: false, assets: [] }))).value;
  assert.ok(none.includes("data-assets-not-permitted") && !none.includes("asset-add"));
  const viewer = list({ can_change: false });
  assert.ok(!renderAssetsList(ready(viewer)).value.includes("asset-add"));
  assert.ok(!renderAssetNew(ready(viewer)).value.includes("asset-create"));
  const asset = ready(piano({ can_change: false, edit: undefined, activity: undefined, details: {}, matters: null }));
  const setup = renderAssetSetup(asset).value;
  assert.ok(setup.includes("data-asset-read-only") && !setup.includes("<input"));
  assert.ok(!renderAssetOverview(asset).value.includes("Change in Setup"));
  assert.match(renderAssetsList(ready({ available: false, assets: [] })).value, /can&#39;t be read|can't be read/);
});

test("an Overview says what is known, by Framework layer, and links to who and where", () => {
  const overview = { view: piano(), filter: null };
  const page = renderAssetOverview(ready(piano()), { overview, live: { hass: {} } }).value;
  for (const part of ["Play it gently.", "Critical", "It means a lot", "Synthetic Pianos", "Piano (Den)", "Instruments (Entire Home)", 'href="/htbw/people/person.alex"', 'href="/htbw/places/den"']) {
    assert.ok(page.includes(part), part);
  }
  const order = ["concierge", "stewardship", "truth", "foundation"].map((l) => page.indexOf(`data-framework-section="${l}"`));
  assert.deepEqual([...order].sort((a, b) => a - b), order);
  assert.ok(page.includes("How much it matters") && page.includes('data-action="activity-details"'));
  const bare = renderAssetOverview(ready(piano({ description: null, details: {}, matters: null, caretakers: [], called: [], labels: [], edit: { ...piano().edit, descriptions: {} } }))).value;
  assert.ok(!bare.includes("asset-matters-title") && !bare.includes("asset-limits-title") && bare.includes("Nothing has been written"));
  assert.match(renderAssetOverview({ status: "error", data: null, error: { kind: "not_found" } }).value, /isn&#39;t available|isn't available/);
});

test("only what differs is saved, each card its own part, and a level needs its reason", () => {
  const asset = piano();
  const draft = { name: " Piano ", area_id: "", "detail:maker": "", "detail:year": " 1920 ", "description:owner": "Mine", level: "routine", caretakers: ["person.alex"] };
  assert.deepEqual(assetChanges(asset, draft, "about"), {});
  assert.deepEqual(assetChanges(asset, draft, "place"), { area_id: null });
  assert.deepEqual(assetChanges(asset, draft, "details"), { details: { maker: "", year: "1920" } });
  assert.deepEqual(assetChanges(asset, draft, "descriptions"), { descriptions: { owner: "Mine" } });
  assert.deepEqual(assetChanges(asset, draft, "matters"), { matters: { level: "routine", reason: "household" } });
  assert.deepEqual(assetChanges(asset, { level: "" }), { matters: null });
  const without = piano({ matters: null });
  assert.equal(assetReady(assetChanges(without, { level: "critical" })), false);
  assert.equal(assetReady(assetChanges(without, { level: "critical", reason: "safety" })), true);
  assert.equal(assetReady(assetChanges(asset, { name: "  " })), false);
  assert.deepEqual(assetChanges(asset, { labels: ["asset"] }), {});
  assert.deepEqual(assetChanges(asset, { labels: [] }), { labels: [] });
});

test("a device's own details are offered, never filled in alone", () => {
  const page = renderAssetSetup(ready(piano()), { edit: { draft: { device_id: "d1" } } }).value;
  assert.ok(page.includes("Its Home Assistant device says: P1."), "the maker is already known, so isn't offered");
  assert.match(page, /id="asset-detail-model"[^>]*value=""/);
  const gone = renderAssetSetup(ready(piano({ area_missing: true, area_id: "old" }))).value;
  assert.ok(gone.includes("A room no longer in Home Assistant"));
});

test("only an administrator is offered a new label", () => {
  assert.ok(renderAssetSetup(ready(piano()), { isAdmin: true }).value.includes('data-action="label-make"'));
  assert.ok(!renderAssetSetup(ready(piano())).value.includes('data-action="label-make"'));
});

test("the labels new Assets start with are saved with the home's choices", () => {
  const view = { asset_labels: { chosen: ["asset"], choices: [] } };
  assert.equal(cardDirty(view, { asset_labels: {} }, "asset_labels"), false);
  assert.deepEqual(cardPayload(view, { asset_labels: { labels: ["asset", "art"] } }, "asset_labels"), { changes: { asset_labels: ["asset", "art"] } });
  assert.deepEqual(cardPayload(view, { asset_labels: { labels: [] } }, "asset_labels"), { changes: { asset_labels: [] } });
});

// --- The panel ------------------------------------------------------------------------------

async function open(path, answers = {}) {
  const calls = [];
  const panel = new Panel();
  const hass = {
    user: { is_admin: true },
    callWS: async (message) => {
      calls.push(message);
      const answer = { "htbw/app/info": { version: "0", is_admin: true }, "htbw/assets/list": list(), "htbw/assets/get": piano(), ...answers }[message.type];
      const value = typeof answer === "function" ? answer(message) : answer;
      if (value === undefined) {
        throw { code: "unknown_command" };
      }
      return value;
    },
  };
  panel.hass = hass;
  panel.route = { prefix: "/htbw", path };
  await settle();
  calls.length = 0;
  return { panel, calls, page: () => panel.shadowRoot.html };
}
const settle = () => new Promise((resolve) => setTimeout(resolve, 5));
const type = (panel, field, value) => {
  const target = new Element({ tag: "input", "data-asset-field": field });
  target.value = value;
  panel._onInput({ target });
};
const choose = (panel, attributes, more) => panel._onChange({ target: Object.assign(new Element(attributes), more) });

test("Add starts in the place the list is narrowed to, and opens the new Asset's Setup once saved", async () => {
  const { panel, calls, page } = await open("/assets", { "htbw/assets/save": piano({ asset_id: "asset~9" }) });
  choose(panel, { tag: "select", "data-assets-filter": "place" }, { value: "den" });
  assert.ok(page().includes('data-action="asset-add" data-area="den"'));
  click(panel, { "data-action": "asset-add", "data-area": "den" });
  assert.equal(lastPath, "/htbw/assets/new");
  panel.route = { prefix: "/htbw", path: "/assets/new" };
  assert.match(page(), /value="den" selected/);
  assert.equal(panel._assetIsDirty(), false, "a room alone is nothing to lose");
  type(panel, "name", "Cello");
  assert.equal(panel._assetIsDirty(), true);
  assert.equal(panel._departing("/assets").includes(panel._assetSource), true);
  click(panel, { "data-action": "asset-create" });
  await settle();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/save", asset_id: null, changes: { name: "Cello", type: "other", area_id: "den" } });
  assert.equal(lastPath, "/htbw/assets/asset~9/setup");
});

test("one card's Save keeps the others' input, and a refusal keeps what was typed", async () => {
  let refuse = false;
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, {
    "htbw/assets/save": ({ changes }) => {
      if (refuse) {
        throw { code: "asset_name_taken" };
      }
      return piano({ details: { ...changes.details } });
    },
  });
  type(panel, "detail:year", "1920");
  type(panel, "name", "Grand");
  click(panel, { "data-action": "asset-save", "data-card": "details" });
  await settle();
  assert.deepEqual(calls.at(-1).changes, { details: { year: "1920" } });
  assert.ok(page().includes('data-asset-saved="details"') && page().includes('value="Grand"'));
  assert.equal(panel._departing(`/assets/${PIANO}`).includes(panel._assetSource), false, "its own tabs keep it");
  assert.equal(panel._departing("/people").includes(panel._assetSource), true);
  refuse = true;
  click(panel, { "data-action": "asset-save", "data-card": "about" });
  await settle();
  assert.ok(page().includes("Another asset already has that name.") && page().includes('value="Grand"'));
  click(panel, { "data-action": "asset-cancel", "data-card": "about" });
  assert.ok(page().includes('value="Piano"') && !panel._assetIsDirty());
});

test("saving when leaving says what isn't ready, and saves every changed card at once", async () => {
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": piano({ matters: null }), "htbw/assets/save": piano() });
  type(panel, "detail:year", "1920");
  choose(panel, { tag: "select", "data-asset-field": "level" }, { value: "critical" });
  assert.equal(await panel._assetSource.save(), false);
  assert.ok(page().includes('data-asset-error="matters"') && !calls.length);
  choose(panel, { tag: "select", "data-asset-field": "reason" }, { value: "safety" });
  choose(panel, { tag: "input", "data-asset-caretaker": "person.sam" }, { checked: true });
  assert.equal(await panel._assetSource.save(), true);
  assert.deepEqual(calls.at(-1).changes, { details: { year: "1920" }, matters: { level: "critical", reason: "safety" }, caretakers: ["person.alex", "person.sam"] });
});

test("labels are chosen, taken off and made here, and only Save puts them on", async () => {
  let made = false;
  const withArt = () => piano({ edit: { ...piano().edit, labels: [...piano().edit.labels, ...(made ? [{ label_id: "painting", name: "Painting" }] : [])] } });
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, {
    "htbw/assets/get": withArt,
    "config/label_registry/create": ({ name }) => ((made = true), { label_id: "painting", name }),
    "htbw/assets/save": piano(),
  });
  choose(panel, { tag: "select", "data-label-add": "asset" }, { value: "art" });
  click(panel, { "data-action": "label-remove", "data-target": "asset", "data-label": "asset" });
  assert.deepEqual(panel._asset.draft.labels, ["art"]);
  click(panel, { "data-action": "label-make", "data-target": "asset" });
  assert.ok(page().includes("Give the label a name.") && !calls.length);
  const name = new Element({ tag: "input", "data-label-new": "asset" });
  name.value = " Painting ";
  panel._onInput({ target: name });
  click(panel, { "data-action": "label-make", "data-target": "asset" });
  await settle();
  assert.deepEqual(calls[0], { type: "config/label_registry/create", name: "Painting" });
  assert.deepEqual(panel._asset.draft.labels, ["art", "painting"]);
  assert.ok(!calls.some((c) => c.type === "htbw/assets/save"));
  click(panel, { "data-action": "asset-save", "data-card": "about" });
  await settle();
  assert.deepEqual(calls.at(-1).changes, { labels: ["art", "painting"] });
});

test("removing asks first, and goes back to the list", async () => {
  const { panel, calls } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/remove": list() });
  panel._confirm = { ask: async () => false };
  click(panel, { "data-action": "asset-remove" });
  await settle();
  assert.equal(calls.length, 0);
  panel._confirm = { ask: async ({ title }) => title === "Remove Piano?" };
  click(panel, { "data-action": "asset-remove" });
  await settle();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/remove", asset_id: PIANO });
  assert.equal(lastPath, "/htbw/assets");
});

test("the device is chosen from the home's, or taken off", async () => {
  const { panel } = await open(`/assets/${PIANO}/setup`);
  click(panel, { "data-combo-option": "asset:device", "data-value": "d1" });
  assert.equal(panel._asset.draft.device_id, "d1");
  click(panel, { "data-action": "asset-fill" });
  assert.equal(panel._asset.draft["detail:model"], "P1");
  click(panel, { "data-action": "asset-clear-device" });
  assert.equal(panel._asset.draft.device_id, "");
});

test("the lists share one answer, and each Asset has its own", () => {
  assert.deepEqual([null, "new", "home", "room~den"].map(assetsKey), ["assets", "assets", "assets", "assets"]);
  assert.equal(assetsKey(PIANO), "asset:asset~1");
});

test("a Person's page names the Assets they look after, each a link", () => {
  const care = { available: true, setup: { household_role: "guest" }, roles: [], caretakers: [], caretaker_of: [{ person_id: PIANO, kind: "asset", name: "Piano", status: "active" }] };
  const page = renderPersonOverview(ready({ person_id: "person.alex", name: "Alex", care })).value;
  assert.equal(count(page, 'href="/htbw/assets/asset~1"'), 1);
});

test("the three descriptions are Guest, Owner and Insurance, whatever the roles are", () => {
  const written = { guest: "For <b>.", insurance: "Synthetic cover." };
  const held = ready(piano({ edit: { ...piano().edit, descriptions: written } }));
  const setup = renderAssetSetup(held).value;
  const fields = [...setup.matchAll(/data-asset-field="description:(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(fields, ["guest", "owner", "insurance"]);
  const mine = renderAssetOverview(held).value;
  assert.ok(mine.includes("Insurance") && mine.includes("Synthetic cover.") && mine.includes("For &lt;b&gt;."));
  const seen = renderAssetOverview(ready(piano({ edit: undefined, can_change: false }))).value;
  assert.ok(seen.includes("Play it gently.") && !seen.includes("Insurance"));
});

test("research is offered only where it can be done, and only fills in the page's own draft", () => {
  const able = (more = {}) => ready(piano({ ...more, edit: { ...piano().edit, can_research: true } }));
  assert.ok(!renderAssetSetup(ready(piano())).value.includes("asset-research"), "no AI source, no option");
  assert.match(renderAssetSetup(able()).value, /data-action="asset-research">Research this/);
  assert.match(renderAssetSetup(able({ details: { year: "1918" } })).value, /maker, model or materials first[\s\S]*data-action="asset-research" disabled/);
  const unsaved = renderAssetSetup(able(), { edit: { draft: { "detail:year": "1" } } }).value;
  assert.ok(/data-action="asset-research">/.test(unsaved) && /Sent from its record: [^<]*Year/.test(unsaved), "what isn't saved yet is sent too (DL-340)");
  const working = renderAssetSetup(able(), { research: { pending: true } }).value;
  assert.ok(working.includes("Researching") && working.includes('data-action="asset-research" disabled'));
  assert.match(renderAssetSetup(able(), { research: { error: "research_failed" } }).value, /role="alert"[^>]*>The AI source gave no usable answer/);
  assert.match(renderAssetSetup(able(), { research: { found: [] } }).value, /nothing to suggest/);
  const found = [
    { field: "detail:year", value: "1918 <b>", source: "https://synthetic.example/piano?a=1" },
    { field: "description:guest", value: "A fine piano.", source: "javascript:alert(1)" },
  ];
  const page = renderAssetSetup(able(), { edit: { draft: { "description:guest": "A fine piano." } }, research: { found } }).value;
  assert.ok(page.includes("1918 &lt;b&gt;") && page.includes("Source it gave: synthetic.example") && page.includes('rel="noopener noreferrer"'));
  assert.ok(!page.includes("javascript:") && page.includes("It gave no source."));
  assert.ok(page.includes('data-index="0"') && !page.includes('data-index="1"') && page.includes("Filled in under Descriptions"));
});

test("a change of an asset is named once", () => {
  const label = (field, item) =>
    activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [{ field, item, before: null, after: "x" }] }, piano(), {}).changes[0].label;
  assert.equal(label("asset_detail", "maker"), "Maker or artist");
  assert.equal(label("asset_matters", "level"), "How much it matters");
  assert.equal(label("asset_description", "guest"), "Guest description");
  assert.equal(label("asset_description", "household"), "Household description");
});

test("the maker's story is a longer text, escaped, after the maker", () => {
  const page = renderAssetSetup(ready(piano({ details: { maker: "Synthetic Pianos", maker_about: "Two <brothers>." } }))).value;
  assert.match(page, /About the maker<\/label><textarea[^>]*maxlength="2000" data-asset-field="detail:maker_about"[^>]*>Two &lt;brothers&gt;\.</);
  assert.ok(page.indexOf("detail:maker\"") < page.indexOf("detail:maker_about") && page.indexOf("detail:maker_about") < page.indexOf("detail:model"));
});

test("operating conditions: each reading's range, N/A, the room's reading, and only what differs is saved", () => {
  const limits = [
    { purpose: "temperature", low: 65, high: 75, unit: "°F", now: 78.2, now_unit: "°F", compared: 78.2, standing: "above" },
    { purpose: "humidity", applies: false },
  ];
  const asset = piano({ limits });
  const overview = renderAssetOverview(ready(asset)).value;
  assert.ok(overview.includes("65 to 75 °F. Now 78.2 °F.") && overview.includes(">Above its high<") && !overview.includes(">Humidity<"));
  for (const page of [overview, renderAssetSetup(ready(asset)).value]) {
    const at = page.indexOf('id="asset-limits-title"');
    assert.ok(at > page.indexOf('data-framework-section="stewardship"') && (at < page.indexOf('data-framework-section="truth"') || !page.includes('data-framework-section="truth"')));
  }
  const unknown = piano({ limits: [{ purpose: "humidity", low: 40, high: null, unit: "%", now: null, now_unit: null, standing: "unknown" }] });
  assert.match(renderAssetOverview(ready(unknown)).value, /at least 40 %[\s\S]*No reading in its room/);
  assert.ok(!renderAssetOverview(ready(piano())).value.includes("Environment limits"));
  const setup = renderAssetSetup(ready(asset)).value;
  assert.match(setup, /data-asset-field="low:temperature" value="65"/);
  assert.match(setup, /data-asset-field="low:humidity" value="" disabled/);
  assert.match(setup, /data-asset-check="na:humidity" checked/);
  assert.ok(setup.includes("Now 71.4 °F"));
  const change = (draft) => assetChanges(asset, draft, "limits");
  assert.deepEqual(change({ "low:temperature": "65", "na:humidity": true }), {});
  assert.deepEqual(change({ "low:temperature": "" }), { limits: { temperature: { low: null, high: 75, unit: "°F" } } });
  assert.deepEqual(change({ "low:temperature": "", "high:temperature": " " }), { limits: { temperature: null } });
  assert.deepEqual(change({ "na:humidity": false, "high:humidity": "55.5" }), { limits: { humidity: { low: null, high: 55.5, unit: "%" } } });
  assert.deepEqual(change({ "na:temperature": true }), { limits: { temperature: { applies: false } } });
  assert.deepEqual(assetChanges(asset, { "low:temperature": "60" }, "about"), {});
});

test("the range bar keeps the limits in place and the dot on the bar, also outside the limits", () => {
  const at = (low, high, compared) => rangePlace({ low, high, compared });
  assert.deepEqual(at(60, 90, 75), { from: 20, to: 80, at: 50 });
  assert.equal(at(60, 90, 60).at, 20);
  assert.equal(at(60, 90, 90).at, 80);
  assert.ok(at(60, 90, 93).at > 80 && at(60, 90, 57).at < 20);
  assert.deepEqual([at(60, 90, 900).at, at(60, 90, -900).at], [98, 2]);
  assert.deepEqual(at(null, 300, 150), { from: 0, to: 80, at: 40 });
  assert.deepEqual(at(40, null, 40), { from: 50, to: 100, at: 50 });
  for (const none of [at(60, 60, 60), at(null, 0, 1), at(0, null, 1)]) assert.equal(none, null);
  assert.equal(at(60, 90, undefined).at, null, "the limits without a dot");
  const page = renderAssetOverview(ready(piano({ limits: [{ purpose: "humidity", low: 40, high: 60, unit: "%", now: 50, now_unit: "%", compared: 50, standing: "inside" }] }))).value;
  assert.match(page, /class="range" aria-hidden="true">[\s\S]*class="range-dot" data-tone="good" style="inset-inline-start:50%"/);
  assert.match(page, /range-end"[^>]*>40 %<[\s\S]*range-end"[^>]*>60 %<[\s\S]*range-now"[^>]*>50 %</);
  assert.match(page, /class="visually-hidden">40 to 60 %\. Now 50 %\.<\/span>[\s\S]*class="range-said">Within its range</, "the words stay");
  const one = (more) => renderAssetOverview(ready(piano({ limits: [{ purpose: "voc", low: 0, high: 150, unit: "µg/m³", now: 100, now_unit: "µg/m³", compared: 100, standing: "inside", ...more }] }))).value;
  for (const [standing, tone, words] of [["near_high", "close", "Close to its high"], ["near_low", "close", "Close to its low"], ["below", "outside", "Below its low"]]) {
    assert.ok(one({ standing }).includes(`data-tone="${tone}"`) && one({ standing }).includes(`>${words}<`), standing);
  }
  const other = one({ now: 163.1, now_unit: "ppb", compared: null, standing: "other_unit" });
  assert.ok(other.includes("Its sensor reads 163.1 ppb, another unit") && !other.includes("range-dot") && other.includes("range-mark"));
});

test("a limit whose sensor uses another unit can be changed to it, and only then", () => {
  const limits = [{ purpose: "voc", low: 0, high: 150, unit: "µg/m³", now: 163.1, now_unit: "ppb", compared: null, standing: "other_unit" }];
  const readings = [{ purpose: "voc", unit: "µg/m³", now: 163.1, now_unit: "ppb", sensor_unit: "ppb" }, { purpose: "humidity", unit: "%", now: 50, now_unit: "%", sensor_unit: null }];
  const asset = piano({ limits, edit: { ...piano().edit, readings } });
  const page = renderAssetSetup(ready(asset)).value;
  assert.match(page, /data-asset-field="unit:voc"[^>]*><option value="µg\/m³" selected>µg\/m³<\/option><option value="ppb">ppb</);
  assert.ok(!page.includes('data-asset-field="unit:humidity"'));
  assert.deepEqual(assetChanges(asset, { "unit:voc": "ppb" }, "limits"), { limits: { voc: { low: 0, high: 150, unit: "ppb" } } });
  assert.deepEqual(assetChanges(asset, { "unit:voc": "µg/m³" }, "limits"), {});
});

test("a type shows the household's own name everywhere", () => {
  const types = [{ type: "instrument", name: "Music <b>" }, { type: "type~1", name: "Rug" }];
  const asset = piano({ type_name: "Music <b>", edit: { ...piano().edit, types } });
  for (const page of [renderAssetOverview(ready(asset)).value, renderAssetSetup(ready(asset)).value]) {
    assert.ok(page.includes("Music &lt;b&gt;") && !page.includes("Music <b>"));
  }
  assert.ok(renderAssetSetup(ready(asset)).value.includes(">Rug</option>"));
});

test("a suggestion fills in its own field", () => {
  assert.deepEqual(suggestionDraft({ field: "detail:year", value: "1918" }), { "detail:year": "1918" });
});

test("a changed range is named by its reading", () => {
  const row = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [{ field: "asset_limit", item: "humidity", before: "not_applicable", after: "40 – 55 %" }] }, piano(), {}).changes[0];
  assert.deepEqual([row.label, row.before, row.after], ["Humidity", "Doesn't apply", "40 – 55 %"]);
});

test("Placement: its room and how it stands there, and a sealed case says the room can differ", () => {
  const asset = piano({ placement: { near_window: "yes", faces: "south", location: "By the <bay>", sealed: "yes" }, limits: [{ purpose: "humidity", low: 40, high: 55, unit: "%", now: 50, now_unit: "%", standing: "inside" }] });
  const setup = renderAssetSetup(ready(asset)).value;
  const card = setup.slice(setup.indexOf('id="asset-place-title"'), setup.indexOf('id="asset-about-title"'));
  for (const field of ["area_id", "detail:placement", "placement:location", "placement:near_window", "placement:faces", "placement:light", "placement:enclosure", "placement:sealed"]) {
    assert.equal(count(card, `data-asset-field="${field}"`), 1, field);
    assert.equal(count(setup, `data-asset-field="${field}"`), 1, `${field} is asked once`);
  }
  assert.ok(!card.includes("<bay>"));
  const change = (draft) => assetChanges(asset, draft, "place");
  assert.deepEqual(change({ "placement:faces": "south", "placement:light": "" }), {});
  assert.deepEqual(change({ "placement:faces": "north", "placement:near_window": "", "detail:placement": "By the wall" }), {
    placement: { faces: "north", near_window: "" },
    details: { placement: "By the wall" },
  });
  const page = renderAssetOverview(ready(asset)).value;
  assert.ok(page.includes("South") && page.includes(shown(STRINGS.assets.sealedNote)));
  assert.ok(!renderAssetOverview(ready(piano({ limits: asset.limits }))).value.includes(shown(STRINGS.assets.sealedNote)));
});

test("the tracker is the last choice of the Asset card, chosen or taken off, and says where it is", async () => {
  const { panel } = await open(`/assets/${PIANO}/setup`);
  const setup = renderAssetSetup(ready(piano())).value;
  assert.ok(setup.indexOf('data-combo-input="asset:device"') < setup.indexOf('data-combo-input="asset:tracker"'));
  click(panel, { "data-combo-option": "asset:tracker", "data-value": "t1" });
  assert.equal(panel._asset.draft.tracker_id, "t1");
  assert.deepEqual(assetChanges(piano(), panel._asset.draft, "about"), { tracker_id: "t1" });
  click(panel, { "data-action": "asset-clear-tracker" });
  assert.equal(panel._asset.draft.tracker_id, "");
  const on = (more) => piano({ tracker: { tracker_id: "t1", name: "Piano tag", missing: false, where: "room", area_id: "hall", area: "Hall", ...more } });
  assert.deepEqual(assetChanges(on(), { tracker_id: "" }, "about"), { tracker_id: null });
  assert.match(renderAssetOverview(ready(on())).value, /Where it is now[\s\S]*href="\/htbw\/places\/hall"[^>]*>Hall/);
  const where = STRINGS.assets.where;
  assert.ok(renderAssetOverview(ready(on({ where: "home", area_id: null, area: null }))).value.includes(shown(where.home)));
  assert.ok(renderAssetOverview(ready(on({ where: "unknown", name: null }))).value.includes(shown(where.unusable)));
  assert.ok(renderAssetSetup(ready(on({ tracker_id: "gone", name: null, missing: true }))).value.includes(shown(STRINGS.assets.trackerGone)));
  assert.ok(renderAssetSetup(ready(on({ tracker_id: "t2", name: "Same tag" }))).value.includes("Same tag"));
  assert.ok(!renderAssetOverview(ready(piano())).value.includes("Where it is now"));
});

test("what changed about its placement and tracker is named in words", () => {
  const changes = [
    { field: "asset_placement", item: "faces", before: "north", after: "south" },
    { field: "asset_tracker", item: null, before: null, after: "Piano tag" },
  ];
  const rows = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes }, piano(), {}).changes;
  assert.deepEqual(rows.map((r) => [r.label, r.after]), [["Faces", "South"], ["Attached tracker", "Piano tag"]]);
});

const DRY = "Dry air shrinks the soundboard.";
const DRY_LINE = { purpose: "humidity", why: DRY, source: "https://synthetic.example/rh", limit: { low: 42, high: 55, unit: "%", danger_low: 30, hours: 24, weight: "moderate" } };
const OZONE_LINE = { purpose: "ozone", why: "Wood isn't harmed by it.", source: "javascript:alert(1)", limit: { applies: false } };
const WELL_LINE = { purpose: "well", why: "It stays in tune <b>.", source: null };
const CARE = { weights: ["low", "moderate", "high"], hours_max: 8760, readings: [{ purpose: "humidity", weight: "moderate", hours: 24 }] };
const able = (more = {}) => piano({ ...more, edit: { ...piano().edit, can_research: true, care: CARE, water_applies: true } });

test("a proposed line fills in its limit and why, and keeps its source only while it is unchanged (DL-332)", () => {
  assert.match(proposalText(DRY_LINE), /Dangerous below 30 %.*about 24 hours.*soundboard/);
  const draft = proposalDraft(DRY_LINE);
  const saved = (more = {}) => assetChanges(able(), { ...draft, ...more }, "limits");
  assert.deepEqual(saved(), {
    profile: { humidity: { text: DRY, source: DRY_LINE.source, by: "ai" } },
    limits: { humidity: { low: 42, high: 55, unit: "%", danger_low: 30, weight: "moderate", hours: 24 } },
  });
  assert.deepEqual(saved({ "why:humidity": "Our own words." }).profile, { humidity: { text: "Our own words.", source: null, by: "person" } });
  assert.deepEqual(assetChanges(able(), proposalDraft(OZONE_LINE), "limits").limits, { ozone: { applies: false } });
  assert.deepEqual(assetChanges(able(), proposalDraft(WELL_LINE), "limits"), {}, "what doing well means is saved on its own card");
  assert.deepEqual(assetChanges(able(), proposalDraft(WELL_LINE), "profile"), { profile: { well: { text: WELL_LINE.why, source: null, by: "ai" } } });
  const held = able({ profile: { says: { well: { text: "Old.", source: null, by: "person" } }, reviewed: { at: "2027-01-01T12:00:00+00:00", name: null }, since: [] } });
  assert.deepEqual(assetChanges(held, { "why:well": " " }, "profile"), { profile: { well: null } });
  assert.deepEqual(assetChanges(held, { "ai:well": { text: "x", source: null } }), {}, "a helper is never a change by itself");
});

test("a care profile is proposed only with an AI source, and each line can be used or challenged (DL-332)", () => {
  assert.ok(!renderAssetSetup(ready(piano())).value.includes("asset-propose"));
  const setup = (proposal = null, asset = able(), edit = null) => renderAssetSetup(ready(asset), { proposal, edit }).value;
  assert.match(setup(), /data-action="asset-propose">Suggest a care profile/);
  assert.match(setup(null, able({ details: { year: "1918" } })), /data-action="asset-propose" disabled/);
  const page = setup({ lines: [DRY_LINE, OZONE_LINE, WELL_LINE], open: "humidity", objection: "" });
  assert.ok(page.includes("Source it gave: synthetic.example") && !page.includes("javascript:") && page.includes("It stays in tune &lt;b&gt;."));
  assert.ok(page.includes(shown("Doesn't matter for it.")));
  assert.match(page, /data-action="asset-challenge-send" data-purpose="humidity" disabled/);
  assert.equal(count(page, 'data-action="asset-profile-use"'), 3);
  const used = setup({ lines: [DRY_LINE] }, able(), { draft: proposalDraft(DRY_LINE) });
  assert.ok(used.includes("Filled in under Environment limits") && !used.includes('data-action="asset-profile-use"'));
  assert.match(setup({ error: "research_failed", lines: [DRY_LINE] }), /role="alert"[\s\S]*data-asset-proposed="humidity"/);
  assert.ok(setup({ lines: [DRY_LINE], none: "humidity" }).includes(shown(STRINGS.assets.profile.nothingNew)));
});

test("a proposal covers every measure: what nobody recommends is marked N/A, and what a person said stays (DL-340)", async () => {
  const limits = [{ purpose: "noise", low: null, high: 60, unit: "dB" }];
  const base = able();
  const more = ["pm1", "noise", "pressure", "ozone", "voc"].filter((purpose) => !base.edit.readings.some((one) => one.purpose === purpose));
  const readings = [...base.edit.readings, ...more.map((purpose) => ({ purpose, now: null, now_unit: null, unit: "ppb", sensor_unit: null }))];
  const held = { ...able({ limits }), edit: { ...base.edit, readings } };
  const answer = { lines: [WELL_LINE, DRY_LINE, OZONE_LINE], rest: ["pm1", "noise", "pressure"], unsure: ["voc", "leak"] };
  const marks = proposalMarks(held, { "low:pressure": "900" }, answer);
  assert.deepEqual(marks, { marked: ["ozone"], draft: { "na:pm1": true, ...proposalDraft(OZONE_LINE) } });
  assert.deepEqual(proposalMarks(able(), {}, { lines: [{ ...OZONE_LINE, purpose: "leak" }] }), { marked: [], draft: {} }, "water is only ruled out by a person");
  // A later range takes N/A off again.
  const range = { purpose: "pm1", why: "Dust.", source: null, limit: { low: null, high: 10, unit: "µg/m³" } };
  assert.equal(proposalDraft(range)["na:pm1"], false);

  const answers = { "htbw/assets/get": held, "htbw/assets/save": held, "htbw/assets/profile": answer };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, answers);
  click(panel, { "data-action": "asset-propose" });
  await settle();
  assert.ok(!calls.some((call) => call.type === "htbw/assets/save"), "nothing is saved by itself");
  assert.ok(panel._asset.draft["na:pm1"] && panel._asset.draft["na:ozone"] && panel._asset.draft["na:noise"] === undefined);
  const P = STRINGS.assets.profile;
  const text = clear(page());
  assert.ok(text.includes(P.noneMatter(1)) && /data-asset-no-matter>/.test(text), "folded away");
  assert.match(text, /Nothing was recommended for [^.]*PM1[^.]*\. Marked N\/A/i);
  assert.match(text, /Nothing was recommended for Noise[^.]*\. Your own limits stay/i);
  assert.match(text, /no usable limit for [^.]*Water/i);
  // One of those that don't matter can still be challenged, and stays in sight.
  click(panel, { "data-action": "asset-challenge", "data-purpose": "ozone" });
  assert.match(page(), /data-asset-no-matter open>/);
  panel._proposal.objection = "It has rubber parts.";
  answers["htbw/assets/profile"] = { lines: [{ ...OZONE_LINE, why: "Rubber cracks.", limit: { low: null, high: 20, unit: "ppb" } }] };
  click(panel, { "data-action": "asset-challenge-send", "data-purpose": "ozone" });
  await settle();
  assert.ok(!page().includes("data-asset-no-matter") && page().includes("Rubber cracks."));
  assert.ok(clear(page()).includes("no usable limit"), "the rest is still told");
  click(panel, { "data-action": "asset-profile-use", "data-purpose": "ozone" });
  assert.equal(panel._asset.draft["na:ozone"], false);
});

test("the Overview tells what the profile says, who reviewed it and when to look again (DL-332)", () => {
  const profile = {
    says: { well: { text: "It stays in tune.", source: null, by: "person" }, humidity: { text: DRY, source: DRY_LINE.source, by: "ai" }, ozone: { text: "No harm.", source: null, by: "person" } },
    reviewed: { at: "2027-01-01T12:00:00+00:00", name: "Alex" },
    since: ["moved"],
  };
  const limits = [{ purpose: "ozone", applies: false }];
  const page = renderAssetOverview(ready(piano({ profile, limits }))).value;
  for (const text of ["It stays in tune.", DRY, "synthetic.example", "Doesn't matter for it.", "by Alex", "somewhere else since"]) {
    assert.ok(page.includes(shown(text)), text);
  }
  assert.ok(!renderAssetOverview(ready(piano())).value.includes("asset-profile-title"));
  assert.match(renderAssetSetup(ready(able({ profile }))).value, /data-action="asset-profile-keep"/);
  const change = { field: "asset_why", item: "leak", before: null, after: "x" };
  const named = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [change, { ...change, item: "well" }] }, piano(), {}).changes;
  assert.deepEqual(named.map((one) => one.label), [STRINGS.assets.limits.water, STRINGS.assets.profile.well]);
});

test("on the page a line is used, challenged and asked again, and a review can be confirmed (DL-332)", async () => {
  const answers = { "htbw/assets/get": able(), "htbw/assets/save": able(), "htbw/assets/profile": { lines: [DRY_LINE, WELL_LINE] } };
  const { panel, calls } = await open(`/assets/${PIANO}/setup`, answers);
  const asked = () => calls.filter((call) => call.type === "htbw/assets/profile");
  click(panel, { "data-action": "asset-propose" });
  await settle();
  assert.deepEqual(asked()[0], { type: "htbw/assets/profile", asset_id: PIANO });
  click(panel, { "data-action": "asset-profile-use", "data-purpose": "humidity" });
  assert.equal(panel._asset.draft["low:humidity"], "42");
  click(panel, { "data-action": "asset-challenge", "data-purpose": "humidity" });
  click(panel, { "data-action": "asset-challenge-send", "data-purpose": "humidity" });
  assert.equal(asked().length, 1, "nothing is sent without words");
  panel._proposal.objection = " The tuner says 45. ";
  answers["htbw/assets/profile"] = { lines: [{ ...DRY_LINE, limit: { ...DRY_LINE.limit, low: 45 } }] };
  click(panel, { "data-action": "asset-challenge-send", "data-purpose": "humidity" });
  await settle();
  assert.deepEqual(asked()[1].challenge, { purpose: "humidity", objection: "The tuner says 45.", said: proposalText(DRY_LINE) });
  assert.deepEqual(panel._proposal.lines.map((one) => one.purpose), ["humidity", "well"]);
  assert.equal(panel._proposal.lines[0].limit.low, 45);
  click(panel, { "data-action": "asset-profile-keep" });
  await settle();
  assert.deepEqual(calls.filter((call) => call.type === "htbw/assets/save").at(-1).changes, { profile: {} });
  assert.equal(panel._asset.draft["low:humidity"], "42", "what wasn't saved yet stays");
});

const WORTH = {
  currency: "USD",
  about: { price: "1200", currency: "USD", date: "2001-05-06", from: "A <b> Dealer" },
  values: [
    { id: "v2", date: "2026-03-01", amount: "18000.5", currency: "EUR", method: "appraisal", by: "An Appraiser", notes: "With <i>" },
    { id: "v1", date: "2020-01-01", amount: "15000", currency: "USD", method: "own" },
  ],
};

test("what was paid and what it is worth, for those who may change it only (DL-333)", () => {
  const page = renderAssetOverview(ready(piano({ worth: WORTH }))).value;
  for (const part of ["18,000.50", "1,200.00", "15,000.00", "Appraisal, An Appraiser", "A &lt;b&gt; Dealer", "With &lt;i&gt;"]) {
    assert.ok(page.includes(part), part);
  }
  assert.ok(page.indexOf("18,000.50") < page.indexOf("15,000.00"), "the newest first");
  assert.ok(!renderAssetOverview(ready(piano())).value.includes("asset-worth-title"), "nothing known, no card");
  const seen = renderAssetOverview(ready(piano({ worth: undefined, edit: undefined, can_change: false }))).value;
  assert.ok(!seen.includes("asset-worth-title"));
  const draft = { "worth:price": "1300", "f:value:date": "2027-01-01", "f:value:amount": "20000" };
  const asset = piano({ worth: WORTH });
  assert.deepEqual(assetChanges(asset, draft, "worth"), { worth: { price: "1300" } });
  const value = assetChanges(asset, draft, "value");
  assert.deepEqual(value, { value: { date: "2027-01-01", amount: "20000" } });
  assert.ok(!assetReady(value), "it also says how it was decided");
  assert.ok(assetReady(assetChanges(asset, { ...draft, "f:value:method": "own" }, "value")));
  const setup = renderAssetSetup(ready(asset), { edit: { draft } }).value;
  assert.match(setup, /data-action="asset-save" data-card="value" aria-label="Add value" disabled/);
  assert.equal(count(setup, 'data-action="asset-drop" data-kind="value"'), 2);
  const change = { before: "15000 USD", after: null };
  const named = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [{ ...change, field: "asset_value", item: "2020-01-01" }, { ...change, field: "asset_worth", item: "price" }] }, asset, {}).changes;
  assert.ok(named[0].label.startsWith("Value on ") && named[0].label.includes("2020"));
  assert.equal(named[1].label, "Price");
});

test("an insurer's list keeps every cell whole, and no cell can be a formula (DL-333)", () => {
  const row = { name: 'Piano, "grand"', type: "instrument", type_name: null, place: "=HYPERLINK(1)", value: "18000.50", method: "appraisal", insurance: "Line one\nline two", by: "-x", serial_number: "@1" };
  const [head, ...rest] = insuranceCsv([row]).split("\r\n");
  assert.ok(head.startsWith("\ufeffName,Asset type,Floor,Place"));
  const line = rest.join("\r\n");
  assert.ok(line.startsWith(`"Piano, ""grand""",${STRINGS.assets.types.instrument},,'=HYPERLINK(1)`), line);
  assert.ok(line.includes('"Line one\nline two"') && line.includes("'@1") && line.includes("'-x") && line.includes("Appraisal"));
});

test("the insurance list holds what the list shows, and a value is taken away only after asking (DL-333)", async () => {
  const { panel, calls, page } = await open("/assets", { "htbw/assets/insurance": { rows: [] } });
  assert.match(page(), /data-action="asset-insurance"/);
  assert.ok(!renderAssetsList(ready(list({ can_change: false }))).value.includes("asset-insurance"));
  const files = [];
  panel._download = (...file) => files.push(file);
  panel._assetList = { ...ASSET_LIST, query: "piano" };
  click(panel, { "data-action": "asset-insurance" });
  await settle();
  assert.deepEqual(calls.filter((call) => call.type === "htbw/assets/insurance").map((call) => call.asset_ids), [[PIANO]]);
  assert.match(files[0][0], /^insurance-list-\d{4}-\d\d-\d\d\.csv$/);

  const one = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": piano({ worth: WORTH }), "htbw/assets/save": piano() });
  let yes = false;
  one.panel._confirm = { ask: async () => yes };
  const drop = { "data-action": "asset-drop", "data-kind": "value", "data-id": "v1" };
  click(one.panel, drop);
  await settle();
  const saves = () => one.calls.filter((call) => call.type === "htbw/assets/save");
  assert.equal(saves().length, 0);
  yes = true;
  click(one.panel, drop);
  await settle();
  assert.deepEqual(saves()[0].changes, { drop_value: "v1" });
});

const TUNING = { id: "t1", name: "Tuning <b>", every: { count: 1, unit: "years" }, condition: "overdue", due: "2026-12-01", last: "2025-12-01", first: null, who: "A Tuner", notes: "", done: [{ id: "d1", date: "2025-12-01", kind: "attested", by: "A Tuner", cost: "150", currency: "USD" }, { id: "d0", date: "2024-12-01", kind: "waived" }] };
const WAX = { id: "w1", name: "Waxing", every: null, condition: "unknown", due: null, last: null, first: null, who: "", notes: "", done: [] };

test("regular care says when it is due, and a changed duty is a change only when it differs (DL-334)", () => {
  const asset = piano({ duties: [TUNING, WAX] });
  const page = renderAssetOverview(ready(asset)).value;
  for (const part of ["Tuning &lt;b&gt;", "Overdue since", "Every year", "Last done on", "No date yet", "Never recorded as done"]) {
    assert.ok(page.includes(part), part);
  }
  assert.ok(!renderAssetOverview(ready(piano())).value.includes("asset-duty-title"), "nothing planned, no card");
  const setup = renderAssetSetup(ready(asset)).value;
  for (const part of ["Recorded 2 times", "$150.00", "Cost (USD)", "Skipped", 'data-action="asset-duty-skip" data-id="t1"']) {
    assert.ok(setup.includes(part), part);
  }
  assert.ok(!setup.includes('data-action="asset-duty-skip" data-id="w1"'), "without a date there is no time to skip");
  const held = dutyDraft(TUNING);
  assert.deepEqual(assetChanges(asset, held, "duty"), {}, "opened, and nothing changed yet");
  const changed = assetChanges(asset, { ...held, "f:duty:count": "6", "f:duty:unit": "months" }, "duty");
  assert.equal(changed.duty.id, "t1");
  assert.ok(assetReady(changed));
  assert.ok(!assetReady(assetChanges(asset, { "f:duty:name": "Dusting", "f:duty:count": "2" }, "duty")), "how often needs both");
  assert.ok(assetReady(assetChanges(asset, { "f:duty:name": "Dusting" }, "duty")));
  assert.ok(!assetReady(assetChanges(asset, { "f:visit:duty": "t1" }, "visit")));
  const change = { before: null, after: "Done" };
  const named = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [{ ...change, field: "asset_visit", item: "A|B|2026-12-01" }, { ...change, field: "asset_duty", item: "toString" }] }, asset, {}).changes;
  assert.ok(named[0].label.startsWith("A|B, ") && named[0].label.includes("2026"));
  assert.equal(named[1].label, "toString");
});

test("the list shows, sorts and filters by the next care (DL-334)", () => {
  const view = list();
  view.assets[0] = { ...view.assets[0], care: { condition: "met", due: "2027-06-01" } };
  view.assets[1] = { ...view.assets[1], care: { condition: "overdue", due: "2026-01-01" } };
  const rows = assetRows(view, { ...ASSET_LIST, sort: "care" });
  assert.deepEqual(rows.map((row) => row.care), ["2026-01-01", "2027-06-01", ""]);
  assert.equal(assetRows(view, { ...ASSET_LIST, care: "overdue" }).length, 1);
  const page = renderAssetsList(ready(view)).value;
  assert.ok(page.includes("Overdue since") && page.includes("Nothing planned") && page.includes("Next care"));
});

test("care is marked as done, skipped, changed and suggested on the page (DL-334)", async () => {
  const asset = piano({ duties: [TUNING], edit: { ...piano().edit, can_research: true } });
  const idea = { name: "Dusting", every: { count: 2, unit: "weeks" }, who: "You", notes: "Soft cloth", source: "https://synthetic.example/care" };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": asset, "htbw/assets/save": asset, "htbw/assets/duties": { lines: [idea] } });
  const saves = () => calls.filter((call) => call.type === "htbw/assets/save").map((call) => call.changes);
  click(panel, { "data-action": "asset-duty-done", "data-id": "t1" });
  await settle();
  assert.match(saves()[0].visit.date, /^\d{4}-\d\d-\d\d$/);
  click(panel, { "data-action": "asset-duty-skip", "data-id": "t1" });
  await settle();
  assert.deepEqual(saves()[1], { visit: { duty: "t1", skip: true } });
  click(panel, { "data-action": "asset-duty-edit", "data-id": "t1" });
  await settle();
  assert.match(page(), /Stop changing it/);
  click(panel, { "data-action": "asset-cancel", "data-card": "duty" });
  await settle();
  assert.doesNotMatch(page(), /Stop changing it/);
  click(panel, { "data-action": "asset-duty-ideas" });
  await settle();
  assert.match(page(), /Every 2 weeks/);
  click(panel, { "data-action": "asset-duty-use", "data-index": "0" });
  await settle();
  click(panel, { "data-action": "asset-save", "data-card": "duty" });
  await settle();
  assert.deepEqual(saves()[2], { duty: { name: "Dusting", count: "2", unit: "weeks", who: "You", notes: "Soft cloth" } });
  let asked = 0;
  panel._confirm = { ask: async () => Boolean(++asked) };
  click(panel, { "data-action": "asset-drop", "data-kind": "visit", "data-id": "t1/d1" });
  await settle();
  assert.deepEqual([asked, saves()[3]], [1, { drop_visit: "t1/d1" }]);
});

test("suggestions that fail say so (DL-334)", async () => {
  const asset = piano({ edit: { ...piano().edit, can_research: true } });
  const failed = () => {
    throw Object.assign(new Error("no"), { code: "research_failed" });
  };
  const { panel, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": asset, "htbw/assets/duties": failed });
  click(panel, { "data-action": "asset-duty-ideas" });
  await settle();
  assert.match(page(), /data-asset-ideas-error/);
});

const clear = (text) => text.replaceAll("&#39;", "'");
const MANUAL = { id: "m1", title: "Manual <b>", type: "manual", date: "2020-05-01", link: null, file: { name: "manual.pdf", size: 2048 }, available: true, notes: "Two parts", shared: true, visit: null };
const SITE = { id: "s1", title: "Maker's page", type: "other", date: null, link: "https://example.com/a", file: null, available: true, notes: "", shared: false, visit: "t1/v1" };
const TUNED = { id: "t1", name: "Tuning", every: { count: 1, unit: "years" }, condition: "met", due: "2027-12-01", last: "2026-12-01", first: null, who: "", notes: "", done: [{ id: "v1", date: "2026-12-01", kind: "attested" }] };

test("documents are listed with what they are, and only what is there can be opened (DL-335)", () => {
  const asset = piano({ documents: [MANUAL, SITE, { ...MANUAL, id: "m2", title: "Away", available: false }], duties: [TUNED] });
  const page = clear(renderAssetOverview(ready(asset)).value);
  assert.ok(page.includes("Manual &lt;b&gt;") && page.includes("2 KB"));
  assert.equal(count(page, 'data-action="asset-document-open"'), 1);
  assert.match(page, /href="https:\/\/example.com\/a" target="_blank" rel="noopener noreferrer">Maker's page/);
  assert.match(page, /Its storage isn't connected right now/);
  const setup = clear(renderAssetSetup(ready(asset)).value);
  assert.match(setup, /Papers: <a href="https:\/\/example.com\/a"/);
  assert.ok(setup.includes("Only for people who can change assets") && setup.includes("Shown to everyone who can see this asset"));
  const none = clear(renderAssetSetup(ready(piano({ edit: { ...piano().edit, storage: false } }))).value);
  assert.ok(!none.includes("data-asset-file") && none.includes("Files need your home's Connected Storage"));
});

test("its picture is above its descriptions, for whoever may open that document (DL-341)", async () => {
  const photo = (id, more = {}) => ({ ...MANUAL, id, title: "Photo", type: "photo", date: null, file: { name: "IMG.JPG", size: 9 }, ...more });
  const shows = (documents) => pictureOf(piano({ documents }))?.id;
  assert.equal(shows([MANUAL, photo("h", { file: { name: "a.heic", size: 9 } }), photo("v", { visit: "t1/v1" }), photo("gone", { available: false }), photo("p1"), photo("p2")]), "p1");
  assert.equal(shows([MANUAL]), undefined);
  const real = { fetch: globalThis.fetch, make: URL.createObjectURL, drop: URL.revokeObjectURL };
  const read = [];
  const dropped = [];
  let ok = true;
  globalThis.fetch = async (address) => {
    read.push(address);
    return { ok, blob: async () => "picture" };
  };
  URL.createObjectURL = () => `blob:synthetic-${read.length}`;
  URL.revokeObjectURL = (url) => dropped.push(url);
  try {
    const answers = { "htbw/assets/get": piano({ documents: [photo("p1")] }), "auth/sign_path": ({ path }) => ({ path: `${path}?signed` }) };
    const { panel, page } = await open(`/assets/${PIANO}`, answers);
    await settle();
    assert.match(page(), /asset-told-title[\s\S]*<img src="blob:synthetic-1" alt="Picture of [^"]+">[\s\S]*<dl/);
    assert.ok(read.length === 1 && read[0].endsWith("/p1?signed"));
    panel._render();
    await settle();
    assert.equal(read.length, 1, "it is read once");
    ok = false;
    answers["htbw/assets/get"] = piano({ documents: [photo("p2")] });
    await panel._loadData();
    await settle();
    assert.deepEqual(dropped, ["blob:synthetic-1"]);
    assert.ok(read.length === 2 && !page().includes("<img"), "one that can't be read leaves no gap");
  } finally {
    globalThis.fetch = real.fetch;
    URL.createObjectURL = real.make;
    URL.revokeObjectURL = real.drop;
  }
});

test("a chosen file is sent to Home Assistant first, and then saved as a document", async () => {
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/save": (message) => piano({ documents: message.changes.document ? [MANUAL] : [] }) });
  const sent = [];
  let status = 200;
  panel._hass.fetchWithAuth = async (path, options) => {
    sent.push([path, options.body.get("file").name]);
    return { ok: status === 200, status, json: async () => ({ file_id: "f1" }) };
  };
  const pick = (file) => choose(panel, { tag: "input", "data-asset-file": "" }, { files: [file] });
  pick(new File(["%PDF-"], "Owner manual.pdf"));
  assert.match(clear(page()), /Chosen: Owner manual.pdf/);
  assert.match(page(), /value="Owner manual"/);
  status = 413;
  await panel._saveAssetCards("document");
  assert.match(clear(page()), /That file is too large/);
  status = 200;
  assert.equal(await panel._saveAssetCards("document"), true);
  assert.deepEqual(sent.at(-1), ["/api/file_upload", "Owner manual.pdf"]);
  assert.deepEqual(calls.at(-1).changes, { document: { upload: "f1", title: "Owner manual" } });
  // One that is too large isn't sent at all.
  pick({ name: "big.pdf", size: 26 * 1024 * 1024 });
  await panel._saveAssetCards("document");
  assert.equal(sent.length, 2);
  assert.match(clear(page()), /That file is too large/);
});

test("a visit plans care that wasn't planned yet, and brings its papers (DL-337)", async () => {
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": piano({ duties: [TUNED] }), "htbw/assets/save": piano({ duties: [TUNED] }) });
  const sent = [];
  panel._hass.fetchWithAuth = async (path, options) => {
    sent.push(options.body.get("file").name);
    return { ok: true, status: 200, json: async () => ({ file_id: `f${sent.length}` }) };
  };
  const field = (name, value) => choose(panel, { tag: "select", "data-asset-field": `f:visit:${name}` }, { value });
  const saves = () => calls.filter((call) => call.type === "htbw/assets/save").map((call) => call.changes);
  field("duty", "t1");
  assert.match(clear(page()), /Every year. Its next date counts from the last time it was done/);
  assert.ok(!page().includes('data-asset-field="f:visit:name"'));
  field("duty", "~new");
  field("date", "2026-12-20");
  assert.match(page(), /data-action="asset-save" data-card="visit"[^>]*disabled/, "it needs a name");
  field("name", "Cleaning");
  field("count", "6");
  assert.match(page(), /data-action="asset-save" data-card="visit"[^>]*disabled/, "how often needs both");
  field("unit", "months");
  choose(panel, { tag: "input", "data-asset-papers": "visit" }, { files: [new File(["%PDF-"], "Invoice.pdf"), new File(["%PDF-"], "Extra.pdf")] });
  choose(panel, { tag: "input", "data-asset-papers": "visit" }, { files: [new File(["%PDF-"], "Report.pdf")] });
  click(panel, { "data-action": "asset-paper-drop", "data-form": "visit", "data-index": "1" });
  choose(panel, { tag: "select", "data-asset-paper": "1", "data-form": "visit" }, { value: "service" });
  assert.ok(page().includes("Invoice.pdf") && page().includes("Report.pdf") && !page().includes("Extra.pdf"));
  assert.equal(await panel._saveAssetCards("visit"), true);
  assert.deepEqual(sent, ["Invoice.pdf", "Report.pdf"]);
  assert.deepEqual(saves()[0], {
    visit: { name: "Cleaning", count: "6", unit: "months", date: "2026-12-20" },
    papers: { visit: [{ upload: "f1", title: "Invoice", type: "receipt" }, { upload: "f2", title: "Report", type: "service" }] },
  });
  // A choice that was changed back sends only what belongs to it.
  field("duty", "~new");
  field("name", "Cleaning");
  field("duty", "t1");
  field("date", "2026-12-21");
  assert.equal(await panel._saveAssetCards("visit"), true);
  assert.deepEqual(saves()[1], { visit: { duty: "t1", date: "2026-12-21" } });
  choose(panel, { tag: "input", "data-asset-papers": "visit" }, { files: [{ name: "big.pdf", size: 26 * 1024 * 1024 }] });
  field("duty", "t1");
  field("date", "2026-12-21");
  assert.equal(await panel._saveAssetCards("visit"), false);
  assert.equal(sent.length, 2, "one that is too large isn't sent");
});

test("a document is changed, opened and removed; a link needs no file", async () => {
  const answers = { "htbw/assets/get": piano({ documents: [MANUAL] }), "htbw/assets/save": piano({ documents: [MANUAL] }), "auth/sign_path": { path: "/signed" } };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, answers);
  click(panel, { "data-action": "asset-document-edit", "data-id": "m1" });
  assert.match(clear(page()), /Its file is manual.pdf/);
  assert.match(page(), /data-action="asset-save" data-card="document"[^>]*disabled/, "nothing differs yet");
  choose(panel, { tag: "input", "data-asset-check": "f:document:shared" }, { checked: false });
  await panel._saveAssetCards("document");
  assert.deepEqual(calls.at(-1).changes, { document: { id: "m1", title: "Manual <b>", type: "manual", date: "2020-05-01", notes: "Two parts", shared: false } });
  type(panel, "f:document:title", "Site");
  assert.match(page(), /data-card="document"/);
  await panel._saveAssetCards("document");
  assert.match(clear(page()), /Something here isn't filled in yet/);
  type(panel, "f:document:link", "https://example.com");
  await panel._saveAssetCards("document");
  assert.deepEqual(calls.at(-1).changes, { document: { title: "Site", link: "https://example.com" } });
  const held = globalThis.document;
  const opened = [];
  globalThis.document = { createElement: () => ({ click() { opened.push([this.href, this.target, this.rel]); } }) };
  try {
    await panel._openDocument("m1");
    assert.equal(calls.at(-1).path, "/api/htbw/assets/document/asset~1/m1");
    assert.deepEqual(opened, [["/signed", "_blank", "noopener"]]);
    panel._hass.callWS = ((ask) => async (message) => (message.type === "auth/sign_path" ? Promise.reject({ code: "unknown" }) : ask(message)))(panel._hass.callWS);
    await panel._openDocument("m1");
  } finally {
    globalThis.document = held;
  }
  assert.match(clear(page()), /This document couldn't be opened/);
  panel._confirm = { ask: async () => true };
  await panel._dropRecord("document", "m1");
  assert.deepEqual(calls.at(-1).changes, { drop_document: "m1" });
});

const LOAN = { id: "c1", holder: "A Museum <b>", begin: "2026-12-01", expected: "2026-12-20", purpose: "Exhibition", closed: null };
const BACK = { id: "c0", holder: "A Workshop", begin: "2025-01-01", expected: null, closed: { end: "2025-02-01", outcome: "returned", condition: "Cleaned" } };
const LATE = { since: "2026-12-01", expected: "2026-12-20", late: true };

test("the agreement comes with its check-out, and papers with its return (DL-338)", async () => {
  const PAPER = { ...MANUAL, id: "a1", title: "Loan agreement", type: "agreement", visit: "custody/c1" };
  const out = piano({ custody: { away: LATE, periods: [LOAN] }, documents: [PAPER] });
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": piano(), "htbw/assets/save": out });
  let sent = 0;
  panel._hass.fetchWithAuth = async () => ({ ok: true, status: 200, json: async () => ({ file_id: `f${++sent}` }) });
  const pick = (form, name) => choose(panel, { tag: "input", "data-asset-papers": form }, { files: [new File(["%PDF-"], name)] });
  type(panel, "f:custody:holder", "A Museum");
  type(panel, "f:custody:begin", "2026-12-01");
  pick("custody", "Loan agreement.pdf");
  assert.equal(await panel._saveAssetCards("custody"), true);
  assert.deepEqual(calls.at(-1).changes, { custody: { holder: "A Museum", begin: "2026-12-01" }, papers: { custody: [{ upload: "f1", title: "Loan agreement", type: "agreement" }] } });
  // It is shown with its check-out, and where it belongs can be seen under Documents.
  assert.match(page(), /Papers: <button[^>]*data-id="a1"/);
  assert.match(clear(page()), /<p class="subject-meta">Agreement[^<]*· Check-out to A Museum &lt;b&gt;, /);
  // Another paper is enough to change a check-out.
  click(panel, { "data-action": "asset-custody-edit", "data-id": "c1" });
  assert.match(page(), /data-action="asset-save" data-card="custody"[^>]*disabled/);
  pick("custody", "Insurance.pdf");
  assert.equal(await panel._saveAssetCards("custody"), true);
  assert.equal(calls.at(-1).changes.custody.id, "c1");
  assert.equal(calls.at(-1).changes.papers.custody[0].title, "Insurance");
  type(panel, "f:checkin:end", "2026-12-31");
  pick("checkin", "Condition.pdf");
  assert.equal(await panel._saveAssetCards("checkin"), true);
  assert.deepEqual(calls.at(-1).changes, { checkin: { end: "2026-12-31" }, papers: { checkin: [{ upload: "f3", title: "Condition", type: "condition" }] } });
});

test("a check-out says who has it and that it is late, never that an asset is here (DL-336)", () => {
  const asset = piano({ custody: { away: LATE, periods: [LOAN, BACK] } });
  const page = clear(renderAssetOverview(ready(asset)).value);
  assert.ok(page.includes("A Museum &lt;b&gt;") && page.includes("It was due back on"));
  assert.match(page, /readings of its room may say nothing about it now/);
  const setup = clear(renderAssetSetup(ready(asset)).value);
  assert.ok(setup.includes("Ended on") && setup.includes("A Workshop") && setup.includes("Condition when it came back: Cleaned"));
  assert.ok(!setup.includes('name="f:custody:holder"') && !setup.includes('data-asset-field="f:custody:holder"'), "one check-out at a time");
  const others = clear(renderAssetOverview(ready(piano({ edit: null, custody: { away: LATE } }))).value);
  assert.ok(others.includes("It was due back on") && !others.includes("Who has it"));
  const none = clear(renderAssetSetup(ready(piano())).value);
  assert.match(none, /data-duty="unknown">Not checked out/);
  assert.ok(none.includes("Not checked out") && none.includes("Nobody has it on a check-out."));
  const named = activityDetails({ kind: "saved", at: "2027-01-01T12:00:00+00:00", capabilities: [], actor: { who: "you" }, changes: [{ before: null, after: "checked out", field: "asset_custody", item: "A|B|2026-12-01" }, { before: null, after: "Manual", field: "asset_document", item: "name" }] }, asset, {}).changes;
  assert.ok(named[0].label.startsWith("A|B, ") && named[0].label.includes("2026"));
  assert.equal(named[1].label, "name");
});

test("the list shows, sorts and filters by what is checked out (DL-336)", () => {
  const view = list();
  view.assets[0] = { ...view.assets[0], away: LATE };
  view.assets[1] = { ...view.assets[1], away: { since: "2026-12-01", expected: null, late: false } };
  assert.equal(assetRows(view, { ...ASSET_LIST, custody: "late" }).length, 1);
  assert.equal(assetRows(view, { ...ASSET_LIST, custody: "out" }).length, 1);
  assert.deepEqual(assetRows(view, { ...ASSET_LIST, sort: "custody" }).slice(0, 2).map((row) => row.custodyText.split(" ")[0]), ["Late", "Checked"]);
  const page = renderAssetsList(ready(view)).value;
  assert.ok(page.includes("Late since") && page.includes("Not checked out"));
});

test("an asset is checked out, put right, checked in and a mistake removed (DL-336)", async () => {
  const answers = { "htbw/assets/get": piano(), "htbw/assets/save": piano({ custody: { away: LATE, periods: [LOAN] } }) };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, answers);
  type(panel, "f:custody:holder", "A Museum");
  await panel._saveAssetCards("custody");
  assert.match(clear(page()), /Something here isn't filled in yet/);
  type(panel, "f:custody:begin", "2026-12-01");
  await panel._saveAssetCards("custody");
  assert.deepEqual(calls.at(-1).changes, { custody: { holder: "A Museum", begin: "2026-12-01" } });
  click(panel, { "data-action": "asset-custody-edit", "data-id": "c1" });
  assert.match(page(), /Change this check-out/);
  assert.match(page(), /data-action="asset-save" data-card="custody"[^>]*disabled/, "nothing differs yet");
  type(panel, "f:custody:expected", "2027-02-01");
  await panel._saveAssetCards("custody");
  assert.equal(calls.at(-1).changes.custody.id, "c1");
  assert.equal(calls.at(-1).changes.custody.expected, "2027-02-01");
  type(panel, "f:checkin:end", "2026-12-31");
  await panel._saveAssetCards("checkin");
  assert.deepEqual(calls.at(-1).changes, { checkin: { end: "2026-12-31" } });
  panel._confirm = { ask: async () => true };
  await panel._dropRecord("custody", "c1");
  assert.deepEqual(calls.at(-1).changes, { drop_custody: "c1" });
});

// A picture as a browser reads and redraws it, without a browser.
function pictures(readable = true) {
  const held = { document: globalThis.document, createImageBitmap: globalThis.createImageBitmap };
  const drawn = [];
  globalThis.createImageBitmap = async () => {
    if (!readable) throw new Error("no");
    return { width: 4000, height: 1000, close() {} };
  };
  globalThis.document = {
    createElement: () => ({
      getContext: () => ({ fillRect() {}, drawImage: (...args) => drawn.push(args.slice(1)) }),
      toBlob: (give, kind) => give(new Blob(["small"], { type: kind })),
    }),
  };
  return { drawn, restore: () => Object.assign(globalThis, held) };
}

const ABLE = { can_research: true, can_show_photos: true, storage: true, currency: "USD" };
const IDEAS = [
  { field: "name", value: "Grand piano <b>", source: null },
  { field: "type", value: "instrument", source: null },
  { field: "detail:maker", value: "A Maker", source: "https://synthetic.example/maker" },
  { field: "detail:maker_about", value: "Two brothers.", source: null },
  { field: "value", value: "12000", source: "https://synthetic.example/sales", reason: "Like ones sell for that." },
];

test("Add Asset researches from a photo, and each suggestion is used or discarded (DL-339)", async () => {
  const answer = (message) => ({ suggestions: message.photos ? IDEAS : [{ field: "detail:maker", value: "Another", source: null }, { field: "detail:year", value: "1918", source: null }] });
  const { panel, calls, page } = await open("/assets/new", { "htbw/assets/list": list(ABLE), "htbw/assets/research": answer, "htbw/assets/save": piano({ asset_id: "asset~9" }) });
  const sent = [];
  panel._hass.fetchWithAuth = async (path, { body }) => {
    sent.push(body.get("file"));
    return { ok: true, status: 200, json: async () => ({ file_id: `f${sent.length}` }) };
  };
  assert.match(page(), /Add a photo, or type a name[\s\S]*data-action="asset-research" disabled/);
  const { drawn, restore } = pictures();
  choose(panel, { tag: "input", "data-asset-papers": "photos" }, { files: [new File(["original picture"], "IMG_1.jpg")] });
  assert.ok(page().includes("Chosen: IMG_1.jpg"));
  type(panel, "about", " From a sale ");
  click(panel, { "data-action": "asset-research" });
  await settle();
  restore();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/research", asset_id: null, said: { about: "From a sale" }, photos: ["f1"] });
  assert.deepEqual(drawn, [[0, 0, 1600, 400]], "the AI gets a smaller copy that was drawn again");
  assert.equal(await sent[0].text(), "small");
  assert.ok(page().includes("Grand piano &lt;b&gt;") && page().includes("about $12,000.00") && page().includes("Like ones sell for that."));
  assert.match(page(), /data-action="asset-create" disabled/, "nothing is filled in by itself");
  for (const index of ["0", "1", "2", "4"]) click(panel, { "data-action": "asset-use", "data-index": index });
  assert.ok(page().includes('value="Grand piano &lt;b&gt;"') && page().includes('value="instrument" selected'));
  assert.ok(page().includes('data-asset-field="detail:maker"') && page().includes('data-asset-field="f:value:amount"'));
  click(panel, { "data-action": "asset-discard", "data-index": "3" });
  assert.ok(!page().includes("Two brothers."));
  // Asking again keeps what was used, and a discarded one that was used is taken out again.
  panel._onChange({ target: Object.assign(new Element({ tag: "select", "data-asset-field": "area_id" }), { value: "den" }) });
  click(panel, { "data-action": "asset-paper-drop", "data-form": "photos", "data-index": "0" });
  click(panel, { "data-action": "asset-research" });
  await settle();
  assert.ok(!("photos" in calls.at(-1)));
  assert.ok(page().includes('value="A Maker"') && page().includes("1918"), "what was used stays");
  assert.ok(page().includes("Another") && page().includes(STRINGS.assets.research.useInstead), "another answer only replaces it when somebody says so (DL-340)");
  const maker = panel._research.found.findIndex((one) => one.field === "detail:maker");
  click(panel, { "data-action": "asset-discard", "data-index": String(maker) });
  assert.ok(!page().includes("A Maker"));
  choose(panel, { tag: "input", "data-asset-papers": "photos" }, { files: [new File(["one"], "a.jpg"), new File(["two"], "b.jpg")] });
  assert.equal(await panel._createAsset({ open: true }), true);
  const { changes, asset_id } = calls.at(-1);
  assert.equal(asset_id, null);
  assert.deepEqual({ name: changes.name, type: changes.type, area_id: changes.area_id, details: changes.details, photos: changes.photos }, { name: "Grand piano <b>", type: "instrument", area_id: "den", details: undefined, photos: undefined });
  assert.deepEqual(changes.papers, { photos: [{ upload: "f2", title: "Photo", type: "photo" }, { upload: "f3", title: "Photo 2", type: "photo" }] });
  assert.equal(await sent[1].text(), "one", "the original is what is kept");
  assert.ok(changes.value.amount === "12000" && changes.value.method === "ai" && /^\d{4}-\d\d-\d\d$/.test(changes.value.date));
  assert.equal(changes.value.notes, "Like ones sell for that. https://synthetic.example/sales");
  assert.equal(lastPath, "/htbw/assets/asset~9/setup");
});

test("Add Asset says what is missing, and a picture that can't be read isn't sent (DL-339)", async () => {
  const { panel, calls, page } = await open("/assets/new", { "htbw/assets/list": list({ ...ABLE, storage: false }), "htbw/assets/save": piano({ asset_id: "asset~9" }) });
  assert.ok(clear(page()).includes("The photos aren't kept"));
  choose(panel, { tag: "input", "data-asset-papers": "photos" }, { files: [1, 2, 3, 4, 5].map((n) => new File(["x"], `${n}.heic`)) });
  assert.ok(page().includes("Chosen: 4.heic") && !page().includes("5.heic"));
  assert.ok(panel._assetIsDirty(), "a chosen photo isn't lost without asking");
  assert.equal(await panel._createAsset({ open: false }), false);
  assert.match(page(), /role="alert"[^>]*>Give it a name/);
  const { restore } = pictures(false);
  click(panel, { "data-action": "asset-research" });
  await settle();
  restore();
  assert.match(clear(page()), /role="alert"[^>]*>One of the photos can't be used/);
  assert.ok(!calls.some((one) => one.type === "htbw/assets/research"));
  type(panel, "name", "Vase");
  assert.equal(await panel._createAsset({ open: false }), true);
  assert.deepEqual(calls.at(-1).changes, { name: "Vase", type: "other", area_id: null });
  const plain = renderAssetNew(ready(list({ can_research: false }))).value;
  assert.ok(!plain.includes("asset-research") && plain.includes("asset-create"));
  assert.ok(!renderAssetNew(ready(list({ ...ABLE, can_show_photos: false }))).value.includes('type="file"'));
});

test("an asset that is there can be researched by photo, and its photos kept (DL-339)", async () => {
  const held = piano({ details: {}, edit: { ...piano().edit, can_research: true, can_show_photos: true } });
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": held, "htbw/assets/research": { suggestions: IDEAS.slice(2) }, "htbw/assets/save": held });
  let sent = 0;
  panel._hass.fetchWithAuth = async () => ({ ok: true, status: 200, json: async () => ({ file_id: `f${++sent}` }) });
  const { restore } = pictures();
  choose(panel, { tag: "input", "data-asset-papers": "photos" }, { files: [new File(["x"], "a.jpg")] });
  click(panel, { "data-action": "asset-research" });
  await settle();
  restore();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/research", asset_id: PIANO, photos: ["f1"] });
  click(panel, { "data-action": "asset-use", "data-index": "2" });
  assert.ok(page().includes("Filled in under Purchase and value") && panel._asset.draft["f:value:method"] === "ai");
  click(panel, { "data-action": "asset-discard", "data-index": "0" });
  click(panel, { "data-action": "asset-discard", "data-index": "0" });
  assert.ok(!page().includes("Two brothers."));
  assert.equal(await panel._saveAssetCards("photos"), true);
  assert.deepEqual(calls.at(-1).changes, { papers: { photos: [{ upload: "f2", title: "Photo", type: "photo" }] } });
});

test("the AI's questions are answered on the page, and what it finds then can take the place of the first (DL-340)", async () => {
  const answer = (message) =>
    message.answers
      ? { suggestions: [{ field: "detail:maker", value: "A. Maker", source: null }, { field: "detail:maker_about", value: "Two sisters.", source: null }, { field: "worth:from", value: "A gallery", source: null }], questions: ["Is it <b>signed</b>?"] }
      : { suggestions: IDEAS.slice(0, 4), questions: ["Is it an original?", "How large is it?"] };
  const { panel, calls, page } = await open("/assets/new", { "htbw/assets/list": list(ABLE), "htbw/assets/research": answer, "htbw/assets/save": piano({ asset_id: "asset~9" }) });
  const reply = (index, value) => panel._onInput({ target: Object.assign(new Element({ tag: "input", "data-asset-answer": index }), { value }) });
  type(panel, "name", "Painting");
  click(panel, { "data-action": "asset-research" });
  await settle();
  assert.match(page(), /Is it an original\?<[\s\S]*data-action="asset-answer" disabled/);
  click(panel, { "data-action": "asset-answer" });
  await settle();
  assert.equal(calls.length, 1, "nothing to send yet");
  for (const index of ["2", "3"]) click(panel, { "data-action": "asset-use", "data-index": index });
  reply("0", " Yes ");
  reply("1", " ");
  click(panel, { "data-action": "asset-answer" });
  await settle();
  const sent = calls.at(-1);
  assert.deepEqual(sent.answers, [{ question: "Is it an original?", answer: "Yes" }]);
  assert.deepEqual(sent.said, { name: "Painting", details: { maker: "A Maker" } });
  assert.ok(page().includes("What you told it") && page().includes("<strong>Yes</strong>") && page().includes("Is it &lt;b&gt;signed&lt;/b&gt;?"));
  assert.ok(page().includes('value="A Maker"') && page().includes("Use instead"), "what was used stays until it is replaced");
  const at = (value) => String(panel._research.found.findIndex((one) => one.value === value));
  click(panel, { "data-action": "asset-discard", "data-index": at("Two sisters.") });
  assert.ok(page().includes("Two brothers."), "turning down the later one keeps the first");
  click(panel, { "data-action": "asset-use", "data-index": at("A. Maker") });
  click(panel, { "data-action": "asset-use", "data-index": at("A gallery") });
  assert.ok(page().includes('value="A. Maker"') && !page().includes('value="A Maker"') && !page().includes("Use instead"));
  reply("0", "At the back");
  panel._hass.callWS = async () => { throw { code: "research_failed" }; };
  click(panel, { "data-action": "asset-answer" });
  await settle();
  assert.ok(page().includes('value="At the back"') && page().includes("gave no usable answer"), "answers survive a failure");
  const changes = newAssetChanges(panel._asset.draft);
  assert.deepEqual([changes.details, changes.worth], [{ maker: "A. Maker", maker_about: "Two brothers." }, { from: "A gallery" }]);
});

test("an asset that is there says what is sent, and what would be replaced (DL-340)", async () => {
  const held = piano({ edit: { ...piano().edit, can_research: true } });
  const found = { suggestions: [{ field: "detail:maker", value: "A. Maker", source: null, replaces: true }], questions: [] };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": held, "htbw/assets/research": found });
  assert.match(page(), /Sent from its record: Asset type, Maker or artist/);
  type(panel, "about", "A gift");
  assert.ok(!panel._assetIsDirty(), "it is only for asking");
  click(panel, { "data-action": "asset-research" });
  await settle();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/research", asset_id: PIANO, said: { about: "A gift" } });
  assert.ok(clear(page()).includes("This would replace what's filled in now.") && page().includes("Use instead"));
  click(panel, { "data-action": "asset-use", "data-index": "0" });
  assert.ok(page().includes("Filled in under About it"));
});

test("what nothing in its place measures is kept as advice, and used once it is measured (DL-342)", async () => {
  const { advice: A } = STRINGS.assets;
  const base = able();
  const range = { low: null, high: 20, unit: "ppb" };
  const line = { purpose: "ozone", why: "Rubber <b> cracks.", source: null, limit: range };
  const other = { name: "Soil moisture", range: "20 to 40%", why: "Roots rot.", source: "https://synthetic.example/soil" };
  const readings = [...base.edit.readings.filter((one) => one.purpose !== "ozone"), { purpose: "ozone", now: null, now_unit: null, unit: "ppb", sensor_unit: null }];
  const held = { ...base, advice: [], edit: { ...base.edit, readings, here: ["humidity"] } };
  const kept = { ...held, advice: [{ key: "ozone", name: null, limit: range, range: null, text: line.why, source: null, at: "2027-01-02T12:00:00+00:00", declined: false, here: false }] };
  const answers = { "htbw/assets/get": held, "htbw/assets/save": kept, "htbw/assets/profile": { lines: [DRY_LINE, line], others: [other] } };
  const { panel, calls, page } = await open(`/assets/${PIANO}/setup`, answers);
  click(panel, { "data-action": "asset-propose" });
  await settle();
  assert.match(page(), /data-action="asset-profile-use" data-purpose="humidity"/);
  assert.ok(!/data-action="asset-profile-use" data-purpose="ozone"/.test(page()), "no limit that would leave its status unknown");
  assert.ok(page().includes("Soil moisture") && page().includes("20 to 40%. Roots rot.") && clear(page()).includes(A.unknown));
  click(panel, { "data-action": "asset-advice-keep", "data-purpose": "ozone" });
  await settle();
  assert.deepEqual(calls.at(-1).changes.advice, { purpose: "ozone", limit: range, text: line.why, source: null });
  assert.ok(page().includes(A.kept) && page().includes("Rubber &lt;b&gt; cracks.") && page().includes('data-asset-advice="ozone"'));
  click(panel, { "data-action": "asset-advice-keep", "data-name": "Soil moisture" });
  await settle();
  assert.deepEqual(calls.at(-1).changes.advice, { name: "Soil moisture", range: "20 to 40%", text: "Roots rot.", source: other.source });

  // The place has a sensor now: the range is filled in for a person to save.
  const now = { ...kept, advice: [{ ...kept.advice[0], here: true }], edit: { ...held.edit, here: ["humidity", "ozone"] } };
  const later = await open(`/assets/${PIANO}/setup`, { "htbw/assets/get": now, "htbw/assets/save": held });
  click(later.panel, { "data-action": "asset-advice-use", "data-key": "ozone" });
  assert.equal(later.panel._asset.draft["high:ozone"], "20");
  assert.ok(!later.calls.some((call) => call.type === "htbw/assets/save"));
  later.panel._confirm = { ask: async () => true };
  click(later.panel, { "data-action": "asset-drop", "data-kind": "advice", "data-id": "ozone" });
  await settle();
  assert.equal(later.calls.at(-1).changes.drop_advice, "ozone");

  const overview = clear(renderAssetOverview(ready(kept)).value);
  assert.match(overview, /data-asset-not-measured>Recommended, but not measured here: Ozone\./i);
  assert.ok(overview.includes('data-asset-advice="ozone"') && !overview.includes('data-kind="advice"'));
});

test("the list tells which sensors would help the most assets, and one can be declined (DL-342)", async () => {
  const asset = (asset_id, name, area) => ({ asset_id, name, area, text: `For ${name}.` });
  const advice = [
    { key: "ozone", name: null, declined: false, elsewhere: false, assets: [asset("asset~1", "Piano <b>", "Den"), asset("asset~2", "Books", "Den"), asset("asset~3", "Vase", "Office")] },
    { key: "other:vibration", name: "Vibration", declined: false, elsewhere: true, assets: [asset("asset~3", "Vase", "Office")] },
  ];
  assert.ok(!renderAssetsList({ status: "ready", data: list() }).value.includes("data-home-advice-card"));
  const answers = { "htbw/assets/list": list({ advice }), "htbw/assets/advice": list({ advice: [advice[1], { ...advice[0], declined: true }] }) };
  const { panel, calls, page } = await open("/assets", answers);
  assert.match(page(), /Recommended sensors \(2\)/);
  assert.match(page(), /helps 3 assets · Den \(2\), Office \(1\)/);
  assert.ok(page().includes("Piano &lt;b&gt;") && page().includes("Another place in your home measures this."));
  click(panel, { "data-action": "asset-advice-decline", "data-key": "ozone" });
  await settle();
  assert.deepEqual(calls.at(-1), { type: "htbw/assets/advice", key: "ozone", declined: true });
  assert.match(page(), /Recommended sensors \(1\)/);
  assert.match(page(), /data-action="asset-advice-want" data-key="ozone"/);
  answers["htbw/assets/advice"] = () => Promise.reject(Object.assign(new Error("no"), { code: "unauthorized" }));
  click(panel, { "data-action": "asset-advice-want", "data-key": "ozone" });
  await settle();
  assert.match(page(), /data-home-advice-error/);
  assert.match(page(), /data-action="asset-advice-want"/, "nothing changed");
});

test("a chosen photo is shown in the list, and one a browser can't show by its name (DL-342)", async () => {
  const { panel, page } = await open("/assets/new", { "htbw/assets/list": list(ABLE) });
  choose(panel, { tag: "input", "data-asset-papers": "photos" }, { files: [new File(["one"], "a.jpg"), new File(["two"], "b.heic")] });
  assert.equal(count(page(), 'class="photo-preview"'), 1);
  const address = page().match(/class="photo-preview" src="(blob:[^"]+)"/)[1];
  panel._render();
  assert.ok(page().includes(address), "the same address while it is chosen");
  assert.ok(page().includes("b.heic"));
  click(panel, { "data-action": "asset-paper-drop", "data-form": "photos", "data-index": "0" });
  assert.equal(count(page(), 'class="photo-preview"'), 0);
  await assert.rejects(fetch(address), "its address is given up");
});
