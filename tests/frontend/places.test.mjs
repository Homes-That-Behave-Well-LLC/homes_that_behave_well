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
  ROLE_FUNCTIONS,
  describeWriteError,
  existingPlaceNamed,
  groupByFloor,
  interactionPayload,
  placePath,
  renderPlaceFoundation,
  renderPlacesList,
  roleCandidates,
  roleState,
  safePicture,
  selectionsFrom,
} from "../../custom_components/htbw/frontend/places.js";
import { mergeEligible, mergeProblem, placeCards, toggleSelection, unmergeReady } from "../../custom_components/htbw/frontend/merge.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import {
  addGroup,
  capabilityChoices,
  groupOptions,
  groupProblem,
  labelChoices,
  labelOptions,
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
  capability_kinds: { media: "entity", voice_assistant: "entity", remote: "entity", interface: "device", lighting: "entity", climate: "entity", weather: "entity", news: "entity" },
  interaction: {
    voice_input: role("voice_assistant", "voice_input", "voice_input_devices", ["assist_satellite"]),
    // Two stored assignments, neither marked: the household chooses; nothing is guessed.
    spoken_response_output: role("media", "spoken_response_output", "spoken_response_output_devices", ["media_player"], {
      records: [
        { field: "spoken_response_output", id: "media_player.den", label: "Den speaker", exists: true, is_default: false },
        { field: "spoken_response_output", id: "media_player.hall", label: "Hall speaker", exists: true, is_default: false },
      ],
    }),
    interface: role("interface", null, "interface", null),
    physical_remote: role("remote", "physical_remote", "physical_remote_devices", ["remote"]),
  },
};

function role(capability, entityField, deviceField, domains, extra = {}) {
  return {
    default: null,
    marked: false,
    declined: false,
    records: [],
    source: { capability, entity_field: entityField, device_field: deviceField, domains },
    ...extra,
  };
}

// The Owner's Den (synthetic IDs): one stored assignment each for Voice Input, Spoken
// Response and Interface, made before defaults existed. They resolve as confirmed
// defaults through the legacy single-record rule, with no re-enrollment.
const record = (field, id, label, extra = {}) => ({ field, id, label, exists: true, is_default: false, ...extra });
const legacy = (type, id) => ({ default: { reference_type: type, reference_id: id }, marked: false });
const OWNER_DEN = {
  ...DEN,
  room: {
    configured: true,
    readable: true,
    functions: { ...FUNCTIONS(1), voice_input: { count: 1, missing: 0 }, interface: { count: 1, missing: 0 } },
    references: [
      { function: "voice_input", reference_type: "entity_id", reference_id: "assist_satellite.dev_voice", label: "Voice Assistant - DEV", exists: true },
      { function: "spoken_response_output", reference_type: "entity_id", reference_id: "media_player.office_sonos", label: "Tom's Office Sonos", exists: true },
      { function: "interface", reference_type: "device_id", reference_id: "dev-ipad", label: "Tom's iPad Air", exists: true },
    ],
  },
  current: {
    ...DEN.current,
    voice_input: ["assist_satellite.dev_voice"],
    spoken_response_output: ["media_player.office_sonos"],
    interface: ["dev-ipad"],
  },
  vocabulary: [],
  capabilities: {},
  interaction: {
    voice_input: { ...DEN.interaction.voice_input, ...legacy("entity_id", "assist_satellite.dev_voice"), records: [record("voice_input", "assist_satellite.dev_voice", "Voice Assistant - DEV")] },
    spoken_response_output: { ...DEN.interaction.spoken_response_output, ...legacy("entity_id", "media_player.office_sonos"), records: [record("spoken_response_output", "media_player.office_sonos", "Tom's Office Sonos")] },
    interface: { ...DEN.interaction.interface, ...legacy("device_id", "dev-ipad"), records: [record("interface", "dev-ipad", "Tom's iPad Air")] },
    physical_remote: DEN.interaction.physical_remote,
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
  const user = renderPlaceFoundation(ready({ ...DEN, room: { ...DEN.room, references: undefined }, interaction: undefined }), {
    isAdmin: false, form: null, notice: null,
  }).value;
  assert.match(user, /Spoken response output<\/dt><dd>1 assignment/);
  assert.ok(!user.includes("media_player.den"));
  assert.ok(!user.includes("open-room-form"));
});

test("an Area without a Room offers setup to administrators only", () => {
  const attic = { ...DEN, name: "Attic", room: null };
  assert.match(renderPlaceFoundation(ready(attic), { isAdmin: true, form: null, notice: null }).value, /data-action="open-room-form">Set up Room/);
  const user = renderPlaceFoundation(ready({ ...attic, interaction: undefined }), { isAdmin: false, form: null, notice: null }).value;
  assert.match(user, /No BehavesWell Setup Yet\./);
  assert.match(user, /An administrator can set it up/);
});

test("Room Interaction sits at the top of the form: four roles, each with its default", () => {
  const form = { areaId: "den", pending: false, error: null, defaults: {} };
  const view = renderPlaceFoundation(ready(OWNER_DEN), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<h2>Room interaction<\/h2>/);
  assert.equal(view.split('<fieldset class="role">').length - 1, ROLE_FUNCTIONS.length);
  assert.ok(view.indexOf('id="interaction-title"') < view.indexOf('id="vocabulary-title"'), "roles come before Devices & Capabilities");
  // The Den's existing assignments appear as its defaults, without re-enrollment.
  assert.match(view, /id="role-status-voice_input" tabindex="-1">Default: Voice Assistant - DEV<\/p>/);
  assert.match(view, /id="role-status-spoken_response_output" tabindex="-1">Default: Tom&#39;s Office Sonos<\/p>/);
  assert.match(view, /id="role-status-interface" tabindex="-1">Default: Tom&#39;s iPad Air<\/p>/);
  assert.match(view, /data-default-fn="interface" data-field="interface" value="dev-ipad" checked/);
  assert.match(view, /data-action="remove-default" data-fn="interface"/);
  // No remote is commissioned: Not configured, pointing at the single commissioning interface.
  assert.match(view, /role-status-physical_remote" tabindex="-1">Not configured\. Commission Remote under Devices &amp; Capabilities to offer one\./);
  assert.ok(!view.includes('data-action="remove-default" data-fn="physical_remote"'));
  // No all-of-Home-Assistant pickers remain in Room Interaction.
  assert.ok(!view.includes("data-field=\"spoken_response_output\" data-index"));
  assert.match(view, /<input id="name-spoken_response_output" type="text" autocomplete="off" data-name="spoken_response_output" value=""/);
  assert.match(view, /<label for="name-spoken_response_output">What do you call it\?<\/label>/);
  const pending = renderPlaceFoundation(ready(OWNER_DEN), { isAdmin: true, form: { ...form, pending: true }, notice: null }).value;
  assert.match(pending, /Saving…/);
  assert.match(pending, /value="dev-ipad" checked disabled/);
  const failed = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: { ...form, error: "unauthorized" }, notice: null }).value;
  assert.match(failed, /role="alert" class="form-error">Only a Home Assistant administrator can do this\. Nothing was changed\./);
  const uncommissioned = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: { ...form, error: "interaction_not_commissioned" }, notice: null }).value;
  assert.match(uncommissioned, /isn&#39;t commissioned under Devices &amp; Capabilities/);
});

test("Den preservation: saving unchanged keeps every reference and confirms the legacy defaults", () => {
  const groups = startGroups(OWNER_DEN);
  const { selections, defaults } = interactionPayload(OWNER_DEN, groups, {});
  assert.deepEqual(selections, OWNER_DEN.current, "nothing dropped, nothing added, nothing duplicated");
  assert.deepEqual(defaults, {
    voice_input: { field: "voice_input", id: "assist_satellite.dev_voice" },
    spoken_response_output: { field: "spoken_response_output", id: "media_player.office_sonos" },
    interface: { field: "interface", id: "dev-ipad" },
  });
  // Once marked, a save sends nothing for them: no needless writes.
  const marked = structuredClone(OWNER_DEN);
  for (const fn of ["voice_input", "spoken_response_output", "interface"]) {
    marked.interaction[fn].marked = true;
  }
  assert.deepEqual(interactionPayload(marked, groups, {}).defaults, {});
});

test("defaults: one candidate is proposed, several need a choice, none is Not configured", () => {
  const media = (targets) => [{ name: "Speakers", capability: "media", targets, labels: [] }];
  const blank = { ...DEN, interaction: { ...DEN.interaction, spoken_response_output: role("media", "spoken_response_output", "spoken_response_output_devices", ["media_player"]) }, current: { ...DEN.current, spoken_response_output: [] } };
  assert.equal(roleState(blank, [], {}, "spoken_response_output").status, "not_configured");
  const one = roleState(blank, media(["media_player.kitchen"]), {}, "spoken_response_output");
  assert.equal(one.status, "proposed");
  assert.equal(one.choice.id, "media_player.kitchen");
  // Saving confirms a proposal: it is selected and sent as the default.
  const saved = interactionPayload(blank, media(["media_player.kitchen"]), {});
  assert.deepEqual(saved.selections.spoken_response_output, ["media_player.kitchen"]);
  assert.deepEqual(saved.defaults.spoken_response_output, { field: "spoken_response_output", id: "media_player.kitchen" });
  const two = roleState(blank, media(["media_player.kitchen", "media_player.patio"]), {}, "spoken_response_output");
  assert.equal(two.status, "choose");
  assert.equal(two.choice, null);
  assert.equal(interactionPayload(blank, media(["media_player.kitchen", "media_player.patio"]), {}).defaults.spoken_response_output, undefined);
  // Several stored assignments with no mark: choose (DEN has two).
  assert.equal(roleState(DEN, [], {}, "spoken_response_output").status, "choose");
  const view = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: { areaId: "den", pending: false, error: null, defaults: {} }, notice: null }).value;
  assert.match(view, /class="role-status warning" id="role-status-spoken_response_output" tabindex="-1">Needs attention: choose the default\./);
  // Choosing one: chosen, sent, and the other stays selected (never dropped).
  const chosen = { spoken_response_output: { field: "spoken_response_output", id: "media_player.hall" } };
  assert.equal(roleState(DEN, [], chosen, "spoken_response_output").status, "chosen");
  const payload = interactionPayload(DEN, [], chosen);
  assert.deepEqual(payload.selections.spoken_response_output, ["media_player.den", "media_player.hall"]);
  assert.deepEqual(payload.defaults, { spoken_response_output: { field: "spoken_response_output", id: "media_player.hall" } });
});

test("defaults: a confirmed default is never silently replaced by a new candidate", () => {
  const groups = [{ name: "Speakers", capability: "media", targets: ["media_player.kitchen"], labels: [] }];
  const state = roleState(OWNER_DEN, groups, {}, "spoken_response_output");
  assert.equal(state.status, "confirmed");
  assert.equal(state.choice.id, "media_player.office_sonos");
  assert.deepEqual(state.candidates.map((c) => c.id), ["media_player.office_sonos", "media_player.kitchen"]);
  const marked = structuredClone(OWNER_DEN);
  marked.interaction.spoken_response_output.marked = true;
  const { selections, defaults } = interactionPayload(marked, groups, {});
  assert.deepEqual(selections.spoken_response_output, ["media_player.office_sonos"], "a candidate is offered, never assigned");
  assert.equal(defaults.spoken_response_output, undefined);
});

test("defaults: removing one needs a replacement; a removed or missing default needs attention", () => {
  const removed = { interface: null };
  assert.equal(roleState(OWNER_DEN, [], removed, "interface").status, "removed");
  const payload = interactionPayload(OWNER_DEN, [], removed);
  // The previous default stays selected so the backend keeps its record (not_selected).
  assert.deepEqual(payload.selections.interface, ["dev-ipad"]);
  assert.equal(payload.defaults.interface, null);
  const view = renderPlaceFoundation(ready(OWNER_DEN), { isAdmin: true, form: { areaId: "den", pending: false, error: null, defaults: removed }, notice: null }).value;
  assert.match(view, /role-status-interface" tabindex="-1">Needs attention: the default was removed\. Choose a replacement\./);
  assert.ok(!view.includes('data-action="remove-default" data-fn="interface"'));
  // Saved as removed: declined, so nothing is re-proposed even with one candidate.
  const declined = structuredClone(OWNER_DEN);
  declined.interaction.interface = { ...role("interface", null, "interface", null), declined: true };
  const tablet = [{ name: "Wall tablet", capability: "interface", targets: ["dev-tablet"], labels: [] }];
  assert.equal(roleState(declined, tablet, {}, "interface").status, "removed");
  assert.equal(interactionPayload(declined, tablet, {}).defaults.interface, undefined);
  // A default Home Assistant no longer has: still the default, marked for attention.
  const missing = structuredClone(OWNER_DEN);
  missing.interaction.interface.records[0].exists = false;
  const gone = renderPlaceFoundation(ready(missing), { isAdmin: true, form: { areaId: "den", pending: false, error: null, defaults: {} }, notice: null }).value;
  assert.match(gone, /class="role-status warning" id="role-status-interface" tabindex="-1">Default: Tom&#39;s iPad Air is missing from Home Assistant\. Choose a replacement\./);
});

test("role candidates: capability membership is not role eligibility", () => {
  const groups = [
    { name: "Assistant", capability: "voice_assistant", targets: ["assist_satellite.kitchen"], labels: [] },
    { name: "Tablet", capability: "interface", targets: ["dev-tablet"], labels: [] },
    { name: "TV remote", capability: "remote", targets: ["remote.tv"], labels: [] },
    // A Media member is never a voice input or a remote.
    { name: "Speakers", capability: "media", targets: ["media_player.kitchen"], labels: [] },
  ];
  const pairs = (fn) => roleCandidates(DEN, groups, fn).map((c) => `${c.field}:${c.id}`);
  assert.deepEqual(pairs("voice_input"), ["voice_input:assist_satellite.kitchen"]);
  assert.deepEqual(pairs("interface"), ["interface:dev-tablet"]);
  assert.deepEqual(pairs("physical_remote"), ["physical_remote:remote.tv"]);
  assert.deepEqual(pairs("spoken_response_output"), [
    "spoken_response_output:media_player.den",
    "spoken_response_output:media_player.hall",
    "spoken_response_output:media_player.kitchen",
  ]);
  // A member whose domain the role does not accept is not a candidate.
  const odd = [{ name: "Assistant", capability: "voice_assistant", targets: ["media_player.x"], labels: [] }];
  assert.deepEqual(roleCandidates(DEN, odd, "voice_input"), []);
});

test("removed Areas and unreadable Rooms are reported, never edited", () => {
  const stale = renderPlaceFoundation(ready({ ...DEN, stale: true, area: null, interaction: undefined }), { isAdmin: true, form: null, notice: null }).value;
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
  const user = renderPlaceFoundation(ready({ ...MERGED_PLACE, vocabulary: undefined, function_names: undefined, interaction: undefined, room: { ...DEN.room, references: undefined } }), { isAdmin: false, form: null, notice: null }).value;
  assert.match(user, /Vocabulary: 3 · Devices\/Entities: 5/);
  assert.ok(!user.includes('id="vocabulary-title"') && !user.includes("light.kitchen"));
  // A member Area is set up through its Merged Place.
  const member = renderPlaceFoundation(ready({ ...DEN, merged: { merged_id: "merged~1", name: "Great Room" } }), { isAdmin: true, form: null, notice: null }).value;
  assert.match(member, /part of the Merged Place Great Room\. Set it up there\.[\s\S]*href="\/htbw\/places\/merged~1" data-nav>Open Great Room/);
  assert.ok(!member.includes("open-room-form"));
});

test("the Merged Place form: its name, union scope note, and household names per function", () => {
  const form = { areaId: "merged~1", pending: false, error: null, showAll: {} };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<label for="merged-name">Name of this Merged Place<\/label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="Great Room"/);
  assert.match(view, /Items in a merged Area are saved with that Area, so unmerging keeps them there\./);
  assert.match(view, /data-name="spoken_response_output" value="Speakers"/);
});

// --- Vocabulary (DL-163) ------------------------------------------------------------

test("vocabulary editor: capability, what you call this, devices, and a selector-scoped Show all", () => {
  const form = { areaId: "merged~1", pending: false, error: null, showAll: {} };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<h2 id="vocabulary-title">Devices &amp; Capabilities<\/h2>/);
  // The card reads in the Owner's order: Capability, then what the household calls it.
  assert.match(view, /<legend>Lights<\/legend>\n<div class="field-row"><label for="group-capability-0">Capability<\/label>[\s\S]*?<\/div><\/div>\n<div class="field-row"><label for="group-name-0">What do you call this\?<\/label><input id="group-name-0" type="text" autocomplete="off" data-group-name="0" value="Lights"/);
  // Only capabilities with something in the merged Areas are offered; the capability's own
  // Show all adds Climate (a thermostat elsewhere). Weather has nothing anywhere: never offered.
  assert.match(view, /<select id="group-capability-0" data-group-capability="0" ><option value="">Choose…<\/option><option value="lighting" selected>Lighting<\/option><\/select><label class="show-all"><input type="checkbox" data-show-all="cap:0"/);
  const caps = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, showAll: { "cap:0": true } }, notice: null }).value;
  assert.match(caps, /<option value="lighting" selected>Lighting<\/option><option value="climate" >Climate \(HVAC\)<\/option><\/select><label class="show-all"><input type="checkbox" data-show-all="cap:0" checked/);
  assert.ok(!caps.includes('value="weather"'));
  assert.match(view, /<button type="submit" class="action" >Save Vocabulary<\/button>/);
  assert.match(view, /<p class="field-kind">Assigned devices\/entities<\/p>/);
  // The in-area light is assigned; nothing else here, so that selector offers Show all.
  assert.match(view, /<li class="assigned-row"><svg class="mdi"[^>]*><path fill="currentColor" d="M12,2A7[^"]*"><\/path><\/svg><span class="assigned-text">Kitchen ceiling<\/span><button type="button" class="secondary" data-action="remove-group-target" data-group="0" data-index="0" aria-label="Remove lights item 1" >Remove<\/button><\/li>/);
  assert.match(view, /Nothing else with this capability here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:0"/);
  // A missing assignment stays visible and marked; it is never silently removed.
  assert.match(view, /<span class="assigned-text">climate\.gone \(missing\)<\/span>/);
  // The Hall thermostat is outside the merged Areas: only that selector's Show all offers it.
  assert.match(view, /here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:1"/);
  assert.match(view, /data-action="add-group" >Add vocabulary<\/button>/);
  assert.match(view, /General Reasoning providers can&#39;t be chosen here yet/);

  const all = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, showAll: { "group:0": true } }, notice: null }).value;
  // The only other light is unavailable: Show all widens the Area scope, but an
  // unavailable resource is never offered as a new choice (Owner decision, #226).
  assert.match(all, /aria-label="Remove lights item 1" >Remove<\/button><\/li><\/ul><div class="pick-row"><p class="subject-meta">Nothing else with this capability\.<\/p>/);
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
  const form = { areaId: DEN.area_id, pending: false, error: null, showAll: {}, groups };
  const view = renderPlaceFoundation(ready(place), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<span class="assigned-text">Desk lamp \(unavailable\)<\/span>/);
  assert.match(view, /<span class="assigned-text">Den Sonos Loudness \(needs attention: no longer eligible\)<\/span>/);
  // The searchable selector offers the same eligible, available, unassigned resources.
  const picker = view.match(/<div class="combo" data-combo="gt:0">[\s\S]*?<\/ul>\n<\/div>/)[0];
  assert.deepEqual([...picker.matchAll(/data-value="([^"]+)"/g)].map((m) => m[1]), ["light.den_lamp", "light.den_plug", "light.den_strip"]);
  assert.ok(!picker.includes("light.den_desk") && !picker.includes("switch.den_sonos_loudness"), "assigned and unavailable resources are excluded");
  // The payload keeps both: filters and the correction never rewrite an assignment.
  assert.deepEqual(vocabularyPayload(groups)[0].entity_ids, ["light.den_desk", "switch.den_sonos_loudness"]);
  // A capability whose only resources are unavailable is not offered as a new choice.
  const only = { capability_ids: ["lighting"], capabilities: { lighting: [{ id: "light.a", in_scope: true, available: false }] } };
  assert.deepEqual(capabilityChoices(only, { capability: "" }, true), []);
});

test("the vocabulary card: Label chips, on/off-only disclosure, and its own Save", () => {
  const groups = [{ name: "Lamps", capability: "lighting", targets: ["light.den_lamp", "light.den_plug"], labels: ["lamps"] }];
  const form = { areaId: DEN.area_id, pending: false, error: null, showAll: {}, groups };
  const view = renderPlaceFoundation(ready(DISCOVERY), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<div class="label-filter"><p class="field-kind">Filter by Labels<\/p><ul class="label-chips"><li class="label-chip"><svg class="mdi"[\s\S]*?<\/svg><span>Lamps<\/span><button type="button" class="chip-remove" data-action="remove-group-label" data-group="0" data-label="lamps" aria-label="Remove Label filter Lamps" >×<\/button><\/li><\/ul>/);
  assert.ok(!view.includes("HA Label") && !view.includes("HA Capability"));
  // Every worthwhile Label is chosen already, so no Label search is offered.
  assert.ok(!view.includes('data-combo="gl:0"'));
  assert.deepEqual(labelOptions(DISCOVERY, { capability: "lighting", labels: [] }).map((l) => l.id), ["lamps"]);
  assert.match(view, /it is not saved and never changes what is already assigned/);
  assert.match(view, /<span class="assigned-text">Lamp plug \(on\/off only\)<\/span>/);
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
