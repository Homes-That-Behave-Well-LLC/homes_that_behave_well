// The Places workspace (Issue #226, Slice 2). Pure views and helpers; no browser.

import assert from "node:assert/strict";
import { test } from "node:test";

import { createArea, getPlace, listPlaces, saveRoom } from "../../custom_components/htbw/frontend/api.js";
import {
  FUNCTION_FIELDS,
  describeWriteError,
  draftPairs,
  existingPlaceNamed,
  groupByFloor,
  pickOptions,
  placePath,
  removePick,
  renderPlaceFoundation,
  renderPlacesList,
  safePicture,
  selectionsFrom,
  setPick,
  startDraft,
} from "../../custom_components/htbw/frontend/places.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import { loadWith, transition, INITIAL } from "../../custom_components/htbw/frontend/view-state.js";
import { renderMain } from "../../custom_components/htbw/frontend/views.js";

const ready = (data) => Object.freeze({ status: "ready", data, error: null });
const ADMIN = ready({ version: "0.3.0", is_admin: true, person_id: null });
const USER = ready({ version: "0.3.0", is_admin: false, person_id: null });
const CLOSED = Object.freeze({ open: false, pending: false, error: null, name: "" });
const FUNCTIONS = (spoken = 0, missing = 0) => ({
  voice_input: { count: 0, missing: 0 },
  spoken_response_output: { count: spoken, missing },
  interface: { count: 0, missing: 0 },
  physical_remote: { count: 0, missing: 0 },
});

const LIST = ready({
  floors: [
    { floor_id: "upper", name: "Upper", level: 1 },
    { floor_id: "ground", name: "Ground", level: 0 },
    { floor_id: "basement", name: "Basement", level: -1 },
  ],
  places: [
    { area_id: "den", name: "Den", icon: null, picture: "/api/image/serve/den/512x512", floor_id: "ground", floor: "Ground", room: { configured: true, readable: true, functions: FUNCTIONS(2, 1) } },
    { area_id: "kitchen", name: "Kitchen", icon: null, picture: null, floor_id: null, floor: null, room: null },
    { area_id: "loft", name: "Loft", icon: null, picture: null, floor_id: "upper", floor: "Upper", room: null },
  ],
  stale_rooms: [{ area_id: "old_room", name: "Old Room" }],
});

const DEN = {
  area_id: "den",
  area: { area_id: "den", name: "Den", icon: null, floor: null },
  stale: false,
  name: "Den",
  room: {
    configured: true,
    readable: true,
    functions: FUNCTIONS(1),
    references: [
      { function: "spoken_response_output", reference_type: "entity_id", reference_id: "media_player.den", label: "Den speaker", exists: true },
    ],
  },
  current: {
    voice_input: [],
    voice_input_devices: [],
    spoken_response_output: ["media_player.den", "media_player.hall"],
    spoken_response_output_devices: [],
    interface: [],
    physical_remote: [],
    physical_remote_devices: [],
  },
  candidates: {
    voice_input: [],
    voice_input_devices: [],
    spoken_response_output: [
      { id: "media_player.den", label: "Den speaker", exists: true, selected: true, in_area: true },
      { id: "media_player.tv", label: "TV", exists: true, selected: false, in_area: true },
      // A legitimate cross-Area assignment: offered for its own row though not in the Area.
      { id: "media_player.hall", label: "Hall speaker", exists: true, selected: true, in_area: false },
      { id: "media_player.kitchen", label: "Kitchen speaker", exists: false, selected: false, in_area: false },
    ],
    spoken_response_output_devices: [],
    interface: [],
    physical_remote: [],
    physical_remote_devices: [],
  },
};

test("the Places list shows Area cards grouped by native Floor, then Rooms whose Area was removed", () => {
  const view = renderPlacesList(LIST, { isAdmin: false, addPlace: CLOSED }).value;
  // Floors in Home Assistant's own order; an empty Floor is not shown; Unassigned last.
  const headings = [...view.matchAll(/<h2 id="floor-\d+">([^<]+)<\/h2>/g)].map((m) => m[1]);
  assert.deepEqual(headings, ["Upper", "Ground", "Unassigned"]);
  assert.match(view, /<a class="place-card" href="\/htbw\/places\/den" data-nav>/);
  assert.match(view, /<a class="place-card" href="\/htbw\/places\/kitchen" data-nav>/);
  // The native Area picture, else the canon Places glyph.
  assert.match(view, /<span class="card-media has-picture"><img src="\/api\/image\/serve\/den\/512x512" alt="" loading="lazy">/);
  assert.match(view, /Kitchen<\/span><span class="subject-meta">Unassigned<\/span><span class="status">No BehavesWell Room yet/);
  assert.match(view, /BehavesWell Room · <span class="warning">1 missing<\/span><\/span><span class="subject-meta">Spoken response output 2<\/span>/);
  assert.match(view, /Rooms whose Area was removed/);
  assert.match(view, /href="\/htbw\/places\/old_room"/);
  assert.match(view, /<svg class="icon" viewBox="0 0 100 100" width="40"/);
});

test("groupByFloor: native order, Unassigned for no Floor or a removed Floor, empty Floors hidden", () => {
  const groups = groupByFloor(
    [{ floor_id: "a", name: "A" }, { floor_id: "b", name: "B" }],
    [{ area_id: "1", floor_id: "b" }, { area_id: "2", floor_id: null }, { area_id: "3", floor_id: "gone" }, { area_id: "4", floor_id: "b" }],
  );
  assert.deepEqual(groups.map((g) => [g.name, g.places.map((p) => p.area_id)]), [["B", ["1", "4"]], ["Unassigned", ["2", "3"]]]);
  assert.deepEqual(groupByFloor([], []), []);
});

test("only Home Assistant's own image paths or https pictures are shown", () => {
  assert.equal(safePicture("/api/image/serve/x/512x512"), "/api/image/serve/x/512x512");
  assert.equal(safePicture("https://example.invalid/a.png"), "https://example.invalid/a.png");
  for (const unsafe of ["javascript:alert(1)", "//evil.invalid/x", "http://example.invalid/a.png", null, 3]) {
    assert.equal(safePicture(unsafe), null);
  }
});

test("the toolbar offers Add Place only; Merge and Unmerge are not shown before their decisions", () => {
  const view = renderPlacesList(LIST, { isAdmin: true, addPlace: CLOSED }).value;
  assert.match(view, /<div class="toolbar" role="toolbar" aria-label="Places actions">/);
  assert.ok(!/merge/i.test(view));
});

test("an empty Home Assistant shows a clear empty state", () => {
  const empty = ready({ floors: [], places: [], stale_rooms: [] });
  assert.match(renderPlacesList(empty, { isAdmin: false, addPlace: CLOSED }).value, /There are no Areas in Home Assistant yet\.<\/p>/);
  assert.match(renderPlacesList(empty, { isAdmin: true, addPlace: CLOSED }).value, /Add a Place to create your first Area/);
});

test("Add Place is offered only to administrators", () => {
  assert.ok(!renderPlacesList(LIST, { isAdmin: false, addPlace: CLOSED }).value.includes("open-add-place"));
  assert.match(renderPlacesList(LIST, { isAdmin: true, addPlace: CLOSED }).value, /data-action="open-add-place"/);
});

test("the Add Place form: pending disables it; a duplicate offers the existing Area", () => {
  const pending = renderPlacesList(LIST, { isAdmin: true, addPlace: { open: true, pending: true, error: null, name: "Den" } }).value;
  assert.match(pending, /value="Den" disabled/);
  assert.match(pending, /Creating…/);
  const duplicate = renderPlacesList(LIST, { isAdmin: true, addPlace: { open: true, pending: false, error: "duplicate", name: " den " } }).value;
  assert.match(duplicate, /role="alert" class="form-error">An Area with this name already exists/);
  assert.match(duplicate, /href="\/htbw\/places\/den" data-nav>Open Den/);
  const empty = renderPlacesList(LIST, { isAdmin: true, addPlace: { open: true, pending: false, error: "empty", name: "" } }).value;
  assert.match(empty, /Enter a name for the Area/);
});

test("load failures offer a retry; loading shows status", () => {
  const failed = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: 3 } });
  assert.match(renderPlacesList(failed, { isAdmin: true, addPlace: CLOSED }).value, /data-action="reload-data"/);
  assert.match(renderPlacesList(transition(INITIAL, { type: "load" }), { isAdmin: true, addPlace: CLOSED }).value, /role="status"/);
});

test("an administrator sees the Den Room's references; a household user sees counts only", () => {
  const admin = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: null, notice: null }).value;
  assert.match(admin, /Den speaker <span class="subject-meta">media_player\.den<\/span>/);
  assert.match(admin, /data-action="open-room-form">Edit/);
  const user = renderPlaceFoundation(ready({ ...DEN, room: { ...DEN.room, references: undefined }, candidates: undefined }), {
    isAdmin: false, form: null, notice: null,
  }).value;
  assert.match(user, /Spoken response output<\/dt><dd>1 assignment/);
  assert.ok(!user.includes("media_player.den"));
  assert.ok(!user.includes("open-room-form"));
});

test("an Area without a Room offers setup to administrators only", () => {
  const attic = { ...DEN, name: "Attic", room: null };
  assert.match(renderPlaceFoundation(ready(attic), { isAdmin: true, form: null, notice: null }).value, /data-action="open-room-form">Set up Room/);
  const user = renderPlaceFoundation(ready({ ...attic, candidates: undefined }), { isAdmin: false, form: null, notice: null }).value;
  assert.match(user, /not set up as a BehavesWell Room yet/);
  assert.match(user, /An administrator can set it up/);
});

test("Room interaction: one selector per assignment, in stored order, plus one to add the next", () => {
  const form = { areaId: "den", pending: false, error: null, draft: null };
  const view = renderPlaceFoundation(ready(DEN), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<h2>Room interaction<\/h2>/);
  assert.equal(view.split("<fieldset>").length - 1, FUNCTION_FIELDS.length);
  const row0 = view.match(/<select data-field="spoken_response_output" data-index="0"[\s\S]*?<\/select>/)[0];
  assert.match(row0, /aria-label="Spoken response output entity 1"/);
  assert.match(row0, /value="media_player\.den" selected>Den speaker/);
  assert.ok(!row0.includes("media_player.hall"), "a reference chosen in another row is not repeated");
  // The cross-Area assignment keeps its own row and stays selected.
  assert.match(view, /data-index="1"[^>]*>[\s\S]*?value="media_player\.hall" selected>Hall speaker/);
  const adder = view.match(/<select data-field="spoken_response_output" data-index="new"[\s\S]*?<\/select>/)[0];
  assert.match(adder, /<option value="">Add another…<\/option><option value="media_player\.tv" >TV<\/option><\/select>/);
  assert.match(view, /data-action="remove-pick" data-field="spoken_response_output" data-index="1"/);
  assert.match(view, /<input type="checkbox" data-show-all="spoken_response_output"/);
  assert.match(view, /Nothing with this capability in this Area\. Turn on Show all to list others\./);
  assert.match(view, /every device is listed/);

  // Show all lists capable items from every Area, still capability-filtered by the backend.
  const all = renderPlaceFoundation(ready(DEN), {
    isAdmin: true, form: { ...form, showAll: { spoken_response_output: true } }, notice: null,
  }).value;
  const allAdder = all.match(/data-field="spoken_response_output" data-index="new"[\s\S]*?<\/select>/)[0];
  assert.match(allAdder, /value="media_player\.kitchen" >Kitchen speaker \(missing\)/);
  assert.match(all, /data-show-all="spoken_response_output" checked/);

  const drafted = renderPlaceFoundation(ready(DEN), {
    isAdmin: true,
    form: { ...form, pending: true, draft: { ...startDraft(DEN), spoken_response_output: ["media_player.tv"] } },
    notice: null,
  }).value;
  assert.match(drafted, /data-index="0" aria-label="Spoken response output entity 1" disabled><option value="media_player\.den" >Den speaker<\/option><option value="media_player\.tv" selected>TV/);
  assert.match(drafted, /Saving…/);
  const failed = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: { ...form, error: "unauthorized" }, notice: null }).value;
  assert.match(failed, /role="alert" class="form-error">Only a Home Assistant administrator can do this\. Nothing was changed\./);
});

test("draft helpers: start from stored order, add, replace, refuse duplicates, remove", () => {
  const draft = startDraft(DEN);
  assert.deepEqual(draft.spoken_response_output, ["media_player.den", "media_player.hall"]);
  assert.deepEqual(Object.keys(draft).sort(), FUNCTION_FIELDS.flatMap((g) => g.fields.map((f) => f.key)).sort());
  // An unchanged form saves exactly the stored references (no recreation, nothing dropped).
  assert.deepEqual(selectionsFrom(draftPairs(draft)), { ...DEN.current });
  const added = setPick(draft, "spoken_response_output", "new", "media_player.tv");
  assert.deepEqual(added.spoken_response_output, ["media_player.den", "media_player.hall", "media_player.tv"]);
  assert.deepEqual(draft.spoken_response_output, ["media_player.den", "media_player.hall"], "drafts are not mutated");
  assert.equal(setPick(added, "spoken_response_output", "new", "media_player.tv"), added);
  assert.equal(setPick(added, "spoken_response_output", 0, "media_player.tv"), added);
  assert.equal(setPick(added, "spoken_response_output", "new", ""), added);
  assert.deepEqual(setPick(draft, "spoken_response_output", 1, "media_player.tv").spoken_response_output, ["media_player.den", "media_player.tv"]);
  assert.deepEqual(removePick(draft, "spoken_response_output", "0").spoken_response_output, ["media_player.hall"]);
  assert.throws(() => setPick(draft, "lights", "new", "light.x"), /Unknown Room field/);
});

test("without stored order, the draft falls back to the candidates marked selected", () => {
  const draft = startDraft({ ...DEN, current: undefined });
  assert.deepEqual(new Set(draft.spoken_response_output), new Set(["media_player.den", "media_player.hall"]));
});

test("pickOptions: Area scope by default, every Area with Show all, own row always offered", () => {
  const draft = startDraft(DEN);
  const ids = (options) => options.map((o) => o.id);
  assert.deepEqual(ids(pickOptions(DEN.candidates, draft, "spoken_response_output", "new", false)), ["media_player.tv"]);
  assert.deepEqual(ids(pickOptions(DEN.candidates, draft, "spoken_response_output", "new", true)), ["media_player.tv", "media_player.kitchen"]);
  assert.deepEqual(ids(pickOptions(DEN.candidates, draft, "spoken_response_output", 1, false)), ["media_player.tv", "media_player.hall"]);
  assert.deepEqual(pickOptions(DEN.candidates, draft, "voice_input", "new", true), []);
});

test("removed Areas and unreadable Rooms are reported, never edited", () => {
  const stale = renderPlaceFoundation(ready({ ...DEN, stale: true, area: null, candidates: undefined }), { isAdmin: true, form: null, notice: null }).value;
  assert.match(stale, /no longer exists in Home Assistant\. Its BehavesWell Room configuration is kept/);
  assert.ok(!stale.includes("open-room-form"));
  const unreadable = renderPlaceFoundation(ready({ ...DEN, room: { configured: true, readable: false, functions: null } }), { isAdmin: true, form: null, notice: null }).value;
  assert.match(unreadable, /cannot be read\. It has not been changed/);
  const gone = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: "not_found" } });
  assert.match(renderPlaceFoundation(gone, { isAdmin: true, form: null, notice: null }).value, /does not exist in Home Assistant[\s\S]*Back to Places/);
});

test("a saved Room says so", () => {
  assert.match(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: null, notice: "saved" }).value, /role="status">Saved\./);
});

test("selections include every field, so clearing a field clears it, and refuse unknown fields", () => {
  const selections = selectionsFrom([["spoken_response_output", "media_player.den"], ["spoken_response_output", "media_player.den"]]);
  assert.deepEqual(selections.spoken_response_output, ["media_player.den"]);
  assert.deepEqual(Object.keys(selections).sort(), [
    "interface", "physical_remote", "physical_remote_devices", "spoken_response_output",
    "spoken_response_output_devices", "voice_input", "voice_input_devices",
  ]);
  assert.ok(Object.entries(selections).every(([key, ids]) => key === "spoken_response_output" || ids.length === 0));
  assert.throws(() => selectionsFrom([["bogus", "x"]]));
});

test("write errors map to known kinds and never echo Home Assistant's message", () => {
  assert.equal(describeWriteError({ code: "unauthorized", message: "raw detail" }), "unauthorized");
  assert.equal(describeWriteError({ code: "invalid_info" }), "duplicate");
  assert.equal(describeWriteError({ code: "already_configured" }), "already_configured");
  assert.equal(describeWriteError({ code: "invalid_format" }), "invalid");
  assert.equal(describeWriteError({ code: "not_found" }), "not_found");
  assert.equal(describeWriteError({ code: 3 }), "connection");
  assert.equal(describeWriteError(new Error("x")), "unknown");
  assert.equal(existingPlaceNamed(LIST.data.places, "KITCHEN ").area_id, "kitchen");
  assert.equal(existingPlaceNamed(LIST.data.places, "Garage"), null);
});

test("the API calls Home Assistant's own Area creation and the BehavesWell commands", async () => {
  const calls = [];
  const hass = { callWS: async (message) => (calls.push(message), {}) };
  await listPlaces(hass);
  await getPlace(hass, "den");
  await createArea(hass, "Sunroom");
  await saveRoom(hass, { exists: false, areaId: "sunroom", selections: {} });
  await saveRoom(hass, { exists: true, areaId: "den", selections: { interface: [] } });
  assert.deepEqual(calls, [
    { type: "htbw/places/list" },
    { type: "htbw/places/get", area_id: "den" },
    { type: "config/area_registry/create", name: "Sunroom" },
    { type: "htbw/rooms/create", area_id: "sunroom", selections: {} },
    { type: "htbw/rooms/update", area_id: "den", selections: { interface: [] } },
  ]);
});

test("Place routes: breadcrumbs Places > Den, the Foundation perspective, stable subject", () => {
  const context = { data: ready(DEN), form: null, addPlace: CLOSED, notice: null };
  const view = renderMain(parseRoute("/places/den"), ADMIN, context).value;
  assert.match(view, /<a href="\/htbw\/places" data-nav>Places<\/a><\/li><li><span aria-current="page">Den<\/span>/);
  assert.match(view, /id="main-heading" tabindex="-1">Den</);
  assert.match(view, /href="\/htbw\/places\/den\/foundation" data-nav aria-current="page"/);
  assert.match(view, /Layer 0/);
  const withPerspective = renderMain(parseRoute("/places/den/foundation"), ADMIN, context).value;
  assert.match(withPerspective, /data-nav>Den<\/a><\/li><li><span aria-current="page">Foundation/);
  // Only applicable perspectives: no stage is offered for a Place in this slice.
  assert.ok(!view.includes('/htbw/places/den/identity"'));
  assert.match(renderMain(parseRoute("/places/den/identity"), ADMIN, context).value, /Page not found/);
  assert.equal(placePath("den", "foundation"), "/htbw/places/den/foundation");
});

test("the Places list renders through the main view for both roles", () => {
  const context = { data: LIST, form: null, addPlace: CLOSED, notice: null };
  assert.match(renderMain(parseRoute("/places"), ADMIN, context).value, /open-add-place/);
  assert.ok(!renderMain(parseRoute("/places"), USER, context).value.includes("open-add-place"));
  assert.match(renderMain(parseRoute("/places"), USER, {}).value, /role="status"/);
});

test("loadWith dispatches load then loaded or failed, and never throws", async () => {
  const events = [];
  await loadWith(async () => ({ ok: true }), (event) => events.push(event.type));
  await loadWith(async () => Promise.reject({ code: "not_found" }), (event) => events.push(event.type));
  assert.deepEqual(events, ["load", "loaded", "load", "failed"]);
});
