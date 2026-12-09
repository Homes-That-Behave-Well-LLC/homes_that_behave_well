// The Places workspace (Issue #226, Slice 2). Pure views and helpers; no browser.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  createArea,
  createMergedPlace,
  getPlace,
  getUnmergePlan,
  listPlaces,
  saveMergedPlace,
  saveRoom,
  unmergePlace,
} from "../../custom_components/htbw/frontend/api.js";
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
import { mergeEligible, mergeProblem, placeCards, toggleSelection, unmergeReady } from "../../custom_components/htbw/frontend/merge.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import {
  addGroup,
  capabilityChoices,
  groupOptions,
  groupProblem,
  labelChoices,
  namesPayload,
  onOffOnly,
  removeGroup,
  removeGroupTarget,
  setGroupCapability,
  setGroupName,
  setGroupTarget,
  startGroups,
  startNames,
  targetText,
  toggleGroupLabel,
  vocabularyPayload,
} from "../../custom_components/htbw/frontend/vocabulary.js";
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
    { area_id: "den", name: "Den", icon: null, picture: "/api/image/serve/den/512x512", floor_id: "ground", floor: "Ground", room: { configured: true, readable: true, functions: FUNCTIONS(2, 1) }, commissioning: { vocabulary: 1, resources: 2, missing: 1 } },
    { area_id: "kitchen", name: "Kitchen", icon: null, picture: null, floor_id: null, floor: null, room: null },
    { area_id: "loft", name: "Loft", icon: null, picture: null, floor_id: "upper", floor: "Upper", room: null },
  ],
  stale_rooms: [{ area_id: "old_room", name: "Old Room" }],
});

// Kitchen and Dining are merged into the Great Room; Hall is individual; Attic has no Floor.
const MERGED_LIST = ready({
  floors: [{ floor_id: "ground", name: "Ground", level: 0 }, { floor_id: "upper", name: "Upper", level: 1 }],
  places: [
    { area_id: "hall", name: "Hall", icon: null, picture: null, floor_id: "ground", floor: "Ground", room: null, commissioning: null, merged_id: null },
    { area_id: "kitchen", name: "Kitchen", icon: null, picture: null, floor_id: "ground", floor: "Ground", room: null, commissioning: null, merged_id: "merged~1" },
    { area_id: "pantry", name: "Pantry", icon: null, picture: null, floor_id: "ground", floor: "Ground", room: null, commissioning: null, merged_id: null },
    { area_id: "dining", name: "Dining", icon: null, picture: null, floor_id: "ground", floor: "Ground", room: null, commissioning: null, merged_id: "merged~1" },
    { area_id: "bedroom", name: "Bedroom", icon: null, picture: null, floor_id: "upper", floor: "Upper", room: null, commissioning: null, merged_id: null },
    { area_id: "attic", name: "Attic", icon: null, picture: null, floor_id: null, floor: null, room: null, commissioning: null, merged_id: null },
  ],
  merged_places: [
    {
      merged_id: "merged~1", name: "Great Room", readable: true, floor_id: "ground", floor: "Ground",
      members: [{ area_id: "kitchen", name: "Kitchen", exists: true }, { area_id: "dining", name: "Dining", exists: true }],
      attention: [], commissioning: { vocabulary: 3, resources: 5, missing: 0 },
    },
  ],
  stale_rooms: [],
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
    physical_remote: [{ id: "remote.hall", label: "Hall remote", exists: true, selected: false, in_area: false }],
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
  // Owner-approved commissioning status, and counts of what was explicitly commissioned.
  assert.match(view, /Kitchen<\/span><span class="subject-meta">Unassigned<\/span><span class="status">No BehavesWell Setup Yet/);
  assert.match(view, /<span class="status configured">Vocabulary: 1<\/span><span class="status configured">Devices\/Entities: 2 · <span class="warning">1 needs attention<\/span>/);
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

test("the toolbar: Merge Places and Add Place; Unmerge Place only when a Merged Place exists", () => {
  const view = renderPlacesList(LIST, { isAdmin: true, addPlace: CLOSED }).value;
  assert.match(view, /<div class="toolbar" role="toolbar" aria-label="Places actions">/);
  assert.match(view, /data-action="open-merge" >Merge Places<\/button><button type="button" class="action" data-action="open-add-place" >Add Place/);
  assert.ok(!view.includes("open-unmerge"));
  const withMerged = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED }).value;
  assert.match(withMerged, /data-action="open-unmerge" >Unmerge Place<\/button><button type="button" class="secondary" data-action="open-merge"/);
  assert.ok(!renderPlacesList(MERGED_LIST, { isAdmin: false, addPlace: CLOSED }).value.includes("toolbar"));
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
  assert.match(user, /No BehavesWell Setup Yet\./);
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
  // Show all sits beside its own Add another selector (selector-scoped, Owner decision).
  assert.match(view, /aria-label="Add a spoken response output entity" >[\s\S]*?<\/select><label class="show-all"><input type="checkbox" data-show-all="field:spoken_response_output"/);
  assert.match(view, /Nothing with this capability in Home Assistant\./);
  // Nothing in this Area but something elsewhere: the message offers that selector's Show all.
  assert.match(view, /Nothing with this capability in this Area\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="field:physical_remote"/);
  assert.match(view, /every device is listed/);
  assert.match(view, /<input id="name-spoken_response_output" type="text" autocomplete="off" data-name="spoken_response_output" value=""/);
  assert.match(view, /<label for="name-spoken_response_output">What do you call it\?<\/label>/);

  // Show all lists capable items from every Area for that selector only; assigned rows
  // keep their value and are unaffected; capability filtering stays the backend's.
  const all = renderPlaceFoundation(ready(DEN), {
    isAdmin: true, form: { ...form, showAll: { "field:spoken_response_output": true } }, notice: null,
  }).value;
  const allAdder = all.match(/data-field="spoken_response_output" data-index="new"[\s\S]*?<\/select>/)[0];
  assert.match(allAdder, /value="media_player\.kitchen" >Kitchen speaker \(missing\)/);
  assert.match(all, /data-show-all="field:spoken_response_output" checked/);
  const allRow0 = all.match(/<select data-field="spoken_response_output" data-index="0"[\s\S]*?<\/select>/)[0];
  assert.ok(!allRow0.includes("media_player.kitchen"), "Show all widens only its own selector");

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


// --- Merged Places (DL-162) ---------------------------------------------------------

test("a Merged Place card replaces its members' cards, where its first member stood", () => {
  const cards = placeCards(MERGED_LIST.data);
  assert.deepEqual(cards.map((c) => c.area_id), ["hall", "merged~1", "pantry", "bedroom", "attic"]);
  assert.equal(cards[1].kind, "merged");
  // A Merged Place whose members were all deleted is still shown, never lost.
  const orphan = placeCards({ ...MERGED_LIST.data, places: [] });
  assert.deepEqual(orphan.map((c) => c.area_id), ["merged~1"]);
  const view = renderPlacesList(MERGED_LIST, { isAdmin: false, addPlace: CLOSED }).value;
  assert.match(view, /href="\/htbw\/places\/merged~1" data-nav>[\s\S]*?Great Room<\/span><span class="subject-meta">Merged Place · Kitchen, Dining<\/span><span class="subject-meta">Ground<\/span><span class="status configured">Vocabulary: 3/);
  assert.ok(!view.includes('href="/htbw/places/kitchen"'));
  assert.ok(!view.includes('href="/htbw/places/dining"'));
});

test("merge eligibility: individual Areas on a Floor; the first selection sets the Floor", () => {
  assert.deepEqual([...mergeEligible(MERGED_LIST.data, [])], ["hall", "pantry", "bedroom"]);
  assert.deepEqual([...mergeEligible(MERGED_LIST.data, ["hall"])], ["hall", "pantry"]);
  assert.deepEqual([...mergeEligible(MERGED_LIST.data, ["bedroom"])], ["bedroom"]);
  assert.deepEqual(toggleSelection(["hall"], "pantry"), ["hall", "pantry"]);
  assert.deepEqual(toggleSelection(["hall", "pantry"], "hall"), ["pantry"]);
  assert.equal(mergeProblem(["hall"], "Name"), "too_few");
  assert.equal(mergeProblem(["hall", "pantry"], "  "), "name");
  assert.equal(mergeProblem(["hall", "pantry"], "Front"), null);
});

test("merge mode: checkboxes only on eligible Areas, never on a Merged Place; name after two", () => {
  const merge = { mode: "merge", selected: ["hall"], name: "", pending: false, error: null };
  const view = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge }).value;
  assert.match(view, /<input type="checkbox" data-merge-area="hall" checked><span class="visually-hidden">Select Hall<\/span>/);
  assert.match(view, /data-merge-area="pantry" >/);
  for (const absent of ["bedroom", "attic", "kitchen", "dining", "merged~1"]) {
    assert.ok(!view.includes(`data-merge-area="${absent}"`), absent);
  }
  assert.ok(!view.includes("data-unmerge"));
  assert.match(view, /role="status">1 Place selected/);
  assert.ok(!view.includes("Name the Merged Place"));
  assert.match(view, /data-action="open-merge" disabled/);
  const two = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: { ...merge, selected: ["hall", "pantry"], error: "name" } }).value;
  assert.match(two, /<label for="merge-name">Name the Merged Place<\/label>/);
  assert.match(two, /<button type="submit" class="action" >Create Merged Place<\/button>/);
  assert.match(two, /data-action="cancel-merge"/);
  assert.match(two, /role="alert" class="form-error">Enter a name for the Merged Place\./);
  const refused = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: { ...merge, selected: ["hall", "pantry"], error: "floor_mismatch" } }).value;
  assert.match(refused, /All Places must be on the same Floor\. Nothing was changed\./);
  // Never offered to a household user, even if a merge state lingers.
  assert.ok(!renderPlacesList(MERGED_LIST, { isAdmin: false, addPlace: CLOSED, merge }).value.includes("data-merge-area"));
});

const PLAN = {
  merged_id: "merged~1",
  name: "Great Room",
  members: [
    { area_id: "kitchen", name: "Kitchen", exists: true, commissioning: { vocabulary: 1, resources: 2, missing: 0 } },
    { area_id: "dining", name: "Dining", exists: true, commissioning: { vocabulary: 1, resources: 2, missing: 0 } },
  ],
  items: [{ key: "g|climate|climate.hall|hvac", kind: "vocabulary", function: null, group_name: "HVAC", capability: "climate", label: "Hall thermostat", exists: true }],
  names: [{ function: "spoken_response_output", name: "Speakers", applies_to: ["dining"], keeps_own: [{ area_id: "kitchen", name: "Sonos" }] }],
};

test("unmerge mode: checkboxes only on Merged Places; every ambiguous item needs a destination", () => {
  const open = { mode: "unmerge", selected: null, plan: null, destinations: {}, pending: false, error: null };
  const view = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: open }).value;
  assert.match(view, /<input type="checkbox" data-unmerge="merged~1" >/);
  assert.ok(!view.includes("data-merge-area"));
  assert.match(view, /Select the Merged Place to dissolve\./);
  assert.ok(!view.includes(">Unmerge</button>"));

  const chosen = { ...open, selected: "merged~1", plan: ready(PLAN) };
  const planned = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: chosen }).value;
  assert.match(planned, /data-unmerge="merged~1" checked/);
  assert.match(planned, /These Places return as separate cards:[\s\S]*<li>Kitchen<\/li><li>Dining<\/li>/);
  assert.match(planned, /Everything saved with each Place stays with it\./);
  assert.match(planned, /Spoken response output: “Speakers” is copied to each Place that has no name of its own\. Kitchen keeps its own name “Sonos”\./);
  assert.match(planned, /<span>HVAC: Hall thermostat<\/span><select data-destination="g\|climate\|climate\.hall\|hvac" aria-label="HVAC: Hall thermostat" ><option value="">Choose…<\/option><option value="kitchen" >Kitchen<\/option><option value="dining" >Dining<\/option><option value="all" >Every Place<\/option><\/select>/);
  assert.ok(!planned.includes(">Unmerge</button>"), "no confirmation until every item is placed");
  assert.equal(unmergeReady(PLAN, {}), false);
  const placed = { ...chosen, destinations: { "g|climate|climate.hall|hvac": "all" } };
  assert.equal(unmergeReady(PLAN, placed.destinations), true);
  const confirm = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: placed }).value;
  assert.match(confirm, /<option value="all" selected>Every Place/);
  assert.match(confirm, /<button type="submit" class="action" >Unmerge<\/button>/);
  const loading = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: { ...chosen, plan: transition(INITIAL, { type: "load" }) } }).value;
  assert.match(loading, /role="status">Loading…/);
  const done = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, notice: { kind: "unmerged", name: "Great Room" } }).value;
  assert.match(done, /role="status">Great Room was dissolved\. Its Places are separate again\./);
});

const MERGED_PLACE = {
  ...DEN,
  kind: "merged",
  area_id: "merged~1",
  area: null,
  name: "Great Room",
  merged: { ...MERGED_LIST.data.merged_places[0], attention: ["floors_differ"] },
  commissioning: { vocabulary: 3, resources: 5, missing: 0 },
  function_names: { spoken_response_output: "Speakers" },
  capability_ids: ["lighting", "climate", "weather"],
  capabilities: {
    lighting: [
      { id: "light.kitchen", label: "Kitchen ceiling", in_area: true, exists: true, available: true },
      { id: "light.hall", label: "Hall light", in_area: false, exists: true, available: false },
    ],
    climate: [{ id: "climate.hall", label: "Hall thermostat", in_area: false, exists: true, available: true }],
    weather: [],
  },
  vocabulary: [
    { name: "Lights", capability: "lighting", targets: [{ id: "light.kitchen", label: "Kitchen ceiling", exists: true, available: true }] },
    { name: "HVAC", capability: "climate", targets: [{ id: "climate.gone", label: "climate.gone", exists: false, available: false }] },
  ],
};

test("a Merged Place page names its members and what needs attention; members link to it", () => {
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: null, notice: null }).value;
  assert.match(view, /Merged Place · Ground<\/p><ul class="references member-list"><li>Kitchen<\/li><li>Dining<\/li><\/ul>/);
  assert.match(view, /The merged Areas are now on different Floors in Home Assistant\./);
  assert.match(view, /Vocabulary: 3 · Devices\/Entities: 5/);
  assert.match(view, /Spoken response output <span class="subject-meta">Called “Speakers”<\/span>/);
  assert.match(view, /<dt>Lights <span class="subject-meta">Lighting<\/span><\/dt><dd><ul class="references"><li>Kitchen ceiling<\/li>/);
  assert.match(view, /<li>climate\.gone \(missing\)<\/li>/);
  // A household user sees counts, never names or devices.
  const user = renderPlaceFoundation(ready({ ...MERGED_PLACE, vocabulary: undefined, function_names: undefined, candidates: undefined, room: { ...DEN.room, references: undefined } }), { isAdmin: false, form: null, notice: null }).value;
  assert.match(user, /Vocabulary: 3 · Devices\/Entities: 5/);
  assert.ok(!user.includes("Devices &amp; Capabilities") && !user.includes("light.kitchen"));
  // A member Area is set up through its Merged Place.
  const member = renderPlaceFoundation(ready({ ...DEN, merged: { merged_id: "merged~1", name: "Great Room" } }), { isAdmin: true, form: null, notice: null }).value;
  assert.match(member, /part of the Merged Place Great Room\. Set it up there\.[\s\S]*href="\/htbw\/places\/merged~1" data-nav>Open Great Room/);
  assert.ok(!member.includes("open-room-form"));
});

test("the Merged Place form: its name, union scope note, and household names per function", () => {
  const form = { areaId: "merged~1", pending: false, error: null, draft: null, showAll: {} };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<label for="merged-name">Name of this Merged Place<\/label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="Great Room"/);
  assert.match(view, /Items in a merged Area are saved with that Area, so unmerging keeps them there\./);
  assert.match(view, /data-name="spoken_response_output" value="Speakers"/);
});

// --- Vocabulary (DL-163) ------------------------------------------------------------

test("vocabulary editor: HA capability, what you call this, devices, and a selector-scoped Show all", () => {
  const form = { areaId: "merged~1", pending: false, error: null, draft: null, showAll: {} };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<h2 id="vocabulary-title">Devices &amp; Capabilities<\/h2>/);
  // The card reads in the Owner's order: HA Capability, then what the household calls it.
  assert.match(view, /<legend>Lights<\/legend>\n<div class="field-row"><label for="group-capability-0">HA Capability<\/label>[\s\S]*?<\/div><\/div>\n<div class="field-row"><label for="group-name-0">What do you call this\?<\/label><input id="group-name-0" type="text" autocomplete="off" data-group-name="0" value="Lights"/);
  // Only capabilities with something in the merged Areas are offered; the capability's own
  // Show all adds Climate (a thermostat elsewhere). Weather has nothing anywhere: never offered.
  assert.match(view, /<select id="group-capability-0" data-group-capability="0" ><option value="">Choose…<\/option><option value="lighting" selected>Lighting<\/option><\/select><label class="show-all"><input type="checkbox" data-show-all="cap:0"/);
  const caps = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, showAll: { "cap:0": true } }, notice: null }).value;
  assert.match(caps, /<option value="lighting" selected>Lighting<\/option><option value="climate" >Climate \(HVAC\)<\/option><\/select><label class="show-all"><input type="checkbox" data-show-all="cap:0" checked/);
  assert.ok(!caps.includes('value="weather"'));
  assert.match(view, /<button type="submit" class="action" >Save Vocabulary<\/button>/);
  assert.match(view, /<p class="field-kind">Assigned devices\/entities<\/p>/);
  // The in-area light is assigned; nothing else here, so that selector offers Show all.
  assert.match(view, /<select data-group-target="0" data-index="0" aria-label="Lights item 1" ><option value="light\.kitchen" selected>Kitchen ceiling<\/option><\/select>/);
  assert.match(view, /Nothing else with this capability here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:0"/);
  // A missing assignment stays visible and marked; it is never silently removed.
  assert.match(view, /<option value="climate\.gone" selected>climate\.gone \(missing\)<\/option>/);
  // The Hall thermostat is outside the merged Areas: only that selector's Show all offers it.
  assert.match(view, /here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:1"/);
  assert.match(view, /data-action="add-group" >Add vocabulary<\/button>/);
  assert.match(view, /General Reasoning providers can&#39;t be chosen here yet/);

  const all = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, showAll: { "group:0": true } }, notice: null }).value;
  // The only other light is unavailable: Show all widens the Area scope, but an
  // unavailable resource is never offered as a new choice (Owner decision, #226).
  assert.match(all, /data-index="0" aria-label="Remove lights item 1" >Remove<\/button><\/div><div class="pick-row"><p class="subject-meta">Nothing else with this capability\.<\/p>/);
  assert.ok(!all.includes('value="light.hall"'));

  const weather = renderPlaceFoundation(ready(MERGED_PLACE), {
    isAdmin: true, form: { ...form, groups: [{ name: "Weather", capability: "weather", targets: [] }] }, notice: null,
  }).value;
  assert.match(weather, /No compatible source is configured in Home Assistant\./);
  const blank = renderPlaceFoundation(ready(MERGED_PLACE), {
    isAdmin: true, form: { ...form, groups: [{ name: "", capability: "", targets: [] }], error: "group:name:1" }, notice: null,
  }).value;
  assert.match(blank, /<legend>New vocabulary<\/legend>/);
  assert.match(blank, /Choose a capability to list its devices and entities\./);
  assert.match(blank, /role="alert" class="form-error">Vocabulary 1: enter what you call it\./);
});

test("vocabulary helpers: start from saved, edit without mutation, refuse empty groups", () => {
  const groups = startGroups(MERGED_PLACE);
  assert.deepEqual(groups, [
    { name: "Lights", capability: "lighting", targets: ["light.kitchen"], labels: [] },
    { name: "HVAC", capability: "climate", targets: ["climate.gone"], labels: [] },
  ]);
  assert.deepEqual(startNames(MERGED_PLACE), { spoken_response_output: "Speakers" });
  const added = setGroupTarget(groups, 0, "new", "light.hall");
  assert.deepEqual(added[0].targets, ["light.kitchen", "light.hall"]);
  assert.deepEqual(groups[0].targets, ["light.kitchen"], "drafts are not mutated");
  assert.equal(setGroupTarget(added, 0, "new", "light.hall"), added);
  assert.equal(setGroupTarget(added, 0, 1, "light.kitchen"), added);
  assert.equal(setGroupTarget(added, 0, "new", ""), added);
  assert.deepEqual(removeGroupTarget(added, 0, 0)[0].targets, ["light.hall"]);
  // A different capability clears the devices chosen for the old one.
  assert.deepEqual(setGroupCapability(groups, 0, "climate")[0], { name: "Lights", capability: "climate", targets: [], labels: [] });
  assert.equal(setGroupCapability(groups, 0, "lighting"), groups);
  assert.equal(setGroupName(groups, 0, "Lights"), groups);
  assert.deepEqual(removeGroup(groups, 0).map((g) => g.name), ["HVAC"]);

  assert.equal(groupProblem(groups), null);
  assert.deepEqual(groupProblem(addGroup(groups)), { kind: "name", n: 3 });
  assert.deepEqual(groupProblem([{ name: "Lamps", capability: "", targets: [] }]), { kind: "capability", n: 1 });
  assert.deepEqual(groupProblem([{ name: "Lamps", capability: "lighting", targets: [] }]), { kind: "targets", n: 1 });
  assert.deepEqual(groupProblem([...groups, { name: " lights ", capability: "climate", targets: ["climate.hall"] }]), { kind: "duplicate", n: 3 });
  assert.deepEqual(vocabularyPayload([{ name: "  Lamps ", capability: "lighting", targets: ["light.a"] }]), [{ name: "Lamps", capability: "lighting", entity_ids: ["light.a"] }]);
  assert.deepEqual(namesPayload({ voice_input: " Assistant ", interface: "" }), { voice_input: "Assistant", interface: "" });

  const ids = (options) => options.map((o) => o.id);
  assert.deepEqual(ids(groupOptions(MERGED_PLACE, groups, 0, "new", false)), []);
  assert.deepEqual(ids(groupOptions(MERGED_PLACE, groups, 0, "new", true)), [], "the unavailable hall light is not a new choice");
  assert.deepEqual(ids(groupOptions(MERGED_PLACE, groups, 1, 0, false)), ["climate.gone"]);
  assert.deepEqual(groupOptions(MERGED_PLACE, [{ name: "x", capability: "", targets: [] }], 0, "new", true), []);
});

// --- Capability discovery, Labels, mixed Lighting (DL-164) ---------------------------

const LAMPS = { label_id: "lamps", name: "Lamps", color: "amber", icon: null };
const AUDIO = { label_id: "audio", name: "Audio", color: null, icon: null };
const DISCOVERY = {
  ...DEN,
  function_names: {},
  vocabulary: [],
  capability_ids: ["lighting", "media", "weather", "news"],
  labels: [AUDIO, LAMPS],
  capabilities: {
    lighting: [
      { id: "light.den_lamp", label: "Den lamp", in_area: true, in_scope: true, exists: true, available: true, operations: ["on_off", "brightness"], labels: ["lamps"] },
      // A lamp plug the household set to "Show as: Light" in Home Assistant (switch_as_x).
      { id: "light.den_plug", label: "Lamp plug", in_area: true, in_scope: true, exists: true, available: true, operations: ["on_off"], labels: ["lamps"] },
      { id: "light.den_strip", label: "Shelf strip", in_area: true, in_scope: true, exists: true, available: true, operations: ["on_off", "brightness"], labels: [] },
      // Eligible but unavailable: never offered as a new choice.
      { id: "light.den_desk", label: "Desk lamp", in_area: true, in_scope: true, exists: true, available: false, operations: ["on_off", "brightness"], labels: ["lamps"] },
      { id: "light.porch", label: "Porch", in_area: false, in_scope: false, exists: true, available: true, operations: ["on_off", "brightness"], labels: ["lamps"] },
    ],
    media: [{ id: "media_player.den", label: "Den TV", in_area: true, in_scope: true, exists: true, available: true, operations: [], labels: ["audio"] }],
    // Household-wide: no Area, yet in the default scope.
    weather: [{ id: "weather.home", label: "Home", in_area: false, in_scope: true, exists: true, available: true, operations: [], labels: [] }],
    news: [{ id: "event.headlines", label: "Headlines", in_area: false, in_scope: false, exists: true, available: true, operations: [], labels: [] }],
  },
};

test("capability choices come from what Home Assistant has, in scope or with Show all", () => {
  const blank = { name: "", capability: "", targets: [], labels: [] };
  assert.deepEqual(capabilityChoices(DISCOVERY, blank, false), ["lighting", "media", "weather"]);
  assert.deepEqual(capabilityChoices(DISCOVERY, blank, true), ["lighting", "media", "weather", "news"]);
  // A group's own capability is always offered, even with nothing in scope.
  assert.deepEqual(capabilityChoices(DISCOVERY, { ...blank, capability: "news" }, false), ["lighting", "media", "weather", "news"]);
  // Older payloads without in_scope fall back to in_area.
  const legacy = { capability_ids: ["lighting"], capabilities: { lighting: [{ id: "light.a", in_area: true }] } };
  assert.deepEqual(capabilityChoices(legacy, blank, false), ["lighting"]);
});

test("Label filter: native Labels, match-any, unlabeled kept without a filter, assignments untouched", () => {
  const groups = [{ name: "Lamps", capability: "lighting", targets: [], labels: [] }];
  const ids = (options) => options.map((o) => o.id);
  // No Label chosen: every in-scope resource, labeled or not (light and switch alike).
  assert.deepEqual(ids(groupOptions(DISCOVERY, groups, 0, "new", false)), ["light.den_lamp", "light.den_plug", "light.den_strip"]);
  assert.deepEqual(labelChoices(DISCOVERY, groups[0]).map((l) => l.name), ["Lamps"]);
  const filtered = toggleGroupLabel(groups, 0, "lamps", true);
  assert.deepEqual(filtered[0].labels, ["lamps"]);
  assert.equal(toggleGroupLabel(filtered, 0, "lamps", true), filtered);
  // Labels narrow what the backend found eligible; they add nothing.
  assert.deepEqual(ids(groupOptions(DISCOVERY, filtered, 0, "new", false)), ["light.den_lamp", "light.den_plug"]);
  // Show all widens scope only; the Label filter still applies, and the unavailable
  // desk lamp is still not offered as a new choice.
  assert.deepEqual(ids(groupOptions(DISCOVERY, filtered, 0, "new", true)), ["light.den_lamp", "light.den_plug", "light.porch"]);
  // Match-any across Labels.
  const either = toggleGroupLabel(toggleGroupLabel(groups, 0, "lamps", true), 0, "audio", true);
  assert.deepEqual(either[0].labels, ["lamps", "audio"]);
  // An assigned resource is never filtered out of its own row, and the filter is not saved.
  const assigned = [{ ...filtered[0], targets: ["light.den_strip"] }];
  assert.deepEqual(ids(groupOptions(DISCOVERY, assigned, 0, 0, false)), ["light.den_lamp", "light.den_plug", "light.den_strip"]);
  assert.deepEqual(vocabularyPayload(assigned), [{ name: "Lamps", capability: "lighting", entity_ids: ["light.den_strip"] }]);
  // A new capability clears the filter chosen for the old one.
  assert.deepEqual(setGroupCapability(filtered, 0, "media")[0].labels, []);
  assert.deepEqual(toggleGroupLabel(filtered, 0, "lamps", false)[0].labels, []);
});

test("eligibility: Add another offers only available, unassigned, eligible resources; saved ones stay", () => {
  const ids = (options) => options.map((o) => o.id);
  const groups = [{ name: "Lights", capability: "lighting", targets: ["light.den_desk", "switch.den_sonos_loudness"], labels: [] }];
  const place = {
    ...DISCOVERY,
    vocabulary: [
      {
        name: "Lights",
        capability: "lighting",
        targets: [
          { id: "light.den_desk", label: "Desk lamp", exists: true, available: false, operations: ["on_off", "brightness"], eligible: true },
          // Saved before the correction: kept, never removed, and marked.
          { id: "switch.den_sonos_loudness", label: "Den Sonos Loudness", exists: true, available: true, operations: [], eligible: false },
        ],
      },
    ],
  };
  // Already-assigned resources never reappear in Add another; unavailable ones are never new choices.
  assert.deepEqual(ids(groupOptions(place, groups, 0, "new", false)), ["light.den_lamp", "light.den_plug", "light.den_strip"]);
  assert.deepEqual(ids(groupOptions(place, groups, 0, "new", true)), ["light.den_lamp", "light.den_plug", "light.den_strip", "light.porch"]);
  // Each saved row keeps its own value, whatever the filters.
  assert.ok(ids(groupOptions(place, groups, 0, 0, false)).includes("light.den_desk"));
  assert.ok(ids(groupOptions(place, groups, 0, 1, false)).includes("switch.den_sonos_loudness"));
  const form = { areaId: DEN.area_id, pending: false, error: null, draft: null, showAll: {}, groups };
  const view = renderPlaceFoundation(ready(place), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<option value="light\.den_desk" selected>Desk lamp \(unavailable\)<\/option>/);
  assert.match(view, /<option value="switch\.den_sonos_loudness" selected>Den Sonos Loudness \(needs attention: no longer eligible\)<\/option>/);
  // The payload keeps both: filters and the correction never rewrite an assignment.
  assert.deepEqual(vocabularyPayload(groups)[0].entity_ids, ["light.den_desk", "switch.den_sonos_loudness"]);
  // A capability whose only resources are unavailable is not offered as a new choice.
  const only = { capability_ids: ["lighting"], capabilities: { lighting: [{ id: "light.a", in_scope: true, available: false }] } };
  assert.deepEqual(capabilityChoices(only, { capability: "" }, true), []);
});

test("the vocabulary card: Label chips, on/off-only disclosure, and its own Save", () => {
  const groups = [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp", "light.den_plug"], labels: ["lamps"] }];
  const form = { areaId: DEN.area_id, pending: false, error: null, draft: null, showAll: {}, groups };
  const view = renderPlaceFoundation(ready(DISCOVERY), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<fieldset class="label-filter"><legend>Filter by HA Labels<\/legend><label class="label-chip"><input type="checkbox" data-group-label="0" value="lamps" checked > Lamps<\/label>/);
  assert.match(view, /it is not saved and never changes what is already assigned/);
  assert.match(view, /<option value="light\.den_plug" selected>Lamp plug \(on\/off only\)<\/option>/);
  assert.match(view, /Some of these turn only on and off\. Asked for a level, they turn on \(or off at 0%\); dimmable lights take the level\./);
  assert.match(view, /<button type="submit" class="action" >Save Vocabulary<\/button>/);
  // Nothing else in scope has the chosen Label: say so, and offer Show all.
  assert.match(view, /Nothing else here has a chosen Label\. Clear a Label or turn on Show all\./);
  // A dimmable-only group discloses nothing.
  const plain = renderPlaceFoundation(ready(DISCOVERY), { isAdmin: true, form: { ...form, groups: [{ ...groups[0], targets: ["light.den_lamp"] }] }, notice: null }).value;
  assert.ok(!plain.includes("Some of these turn only on and off"));
  // Media has no Label tagging a candidate other than Audio; no Label, no filter shown.
  const media = renderPlaceFoundation(ready({ ...DISCOVERY, labels: [] }), { isAdmin: true, form: { ...form, groups: [{ name: "TV", capability: "media", targets: [], labels: [] }] }, notice: null }).value;
  assert.ok(!media.includes("label-filter"));
  assert.equal(onOffOnly({ operations: ["on_off"] }), true);
  assert.equal(onOffOnly({ operations: ["on_off", "brightness"] }), false);
  assert.equal(onOffOnly({ operations: [] }), false);
  assert.equal(targetText({ label: "Plug", exists: true, available: false, operations: ["on_off"] }), "Plug (on/off only, unavailable)");
});

test("new write errors map to known kinds; the API sends the merged commands", async () => {
  assert.equal(describeWriteError({ code: "floor_mismatch" }), "floor_mismatch");
  assert.equal(describeWriteError({ code: "already_merged" }), "already_merged");
  assert.equal(describeWriteError({ code: "vocabulary_empty_group" }), "vocabulary_empty_group");
  assert.equal(describeWriteError({ code: "vocabulary_ineligible" }), "vocabulary_ineligible");
  assert.equal(describeWriteError({ code: "invalid_destination" }), "destination_required");
  const calls = [];
  const hass = { callWS: async (message) => (calls.push(message), {}) };
  await createMergedPlace(hass, { areaIds: ["hall", "pantry"], name: "Front" });
  await saveMergedPlace(hass, { mergedId: "merged~1", name: "Great Room", selections: {}, vocabulary: [], functionNames: {} });
  await getUnmergePlan(hass, "merged~1");
  await unmergePlace(hass, { mergedId: "merged~1", destinations: { a: "all" } });
  await saveRoom(hass, { exists: true, areaId: "den", selections: {}, vocabulary: [], functionNames: { voice_input: "x" } });
  assert.deepEqual(calls, [
    { type: "htbw/merged_places/create", area_ids: ["hall", "pantry"], name: "Front" },
    { type: "htbw/merged_places/update", merged_id: "merged~1", name: "Great Room", selections: {}, vocabulary: [], function_names: {} },
    { type: "htbw/merged_places/unmerge_plan", merged_id: "merged~1" },
    { type: "htbw/merged_places/unmerge", merged_id: "merged~1", destinations: { a: "all" } },
    { type: "htbw/rooms/update", area_id: "den", selections: {}, vocabulary: [], function_names: { voice_input: "x" } },
  ]);
});

test("Merged Place routes are stable subjects", () => {
  const route = parseRoute("/places/merged~1/foundation");
  assert.equal(route.valid, true);
  assert.equal(route.subjectId, "merged~1");
  assert.equal(placePath("merged~1"), "/htbw/places/merged~1");
});
