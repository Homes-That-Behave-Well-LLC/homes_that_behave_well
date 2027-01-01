// The Places workspace (Issue #226, Slice 2). Pure views and helpers; no browser.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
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
  authorityChanges,
  environmentBaseline,
  describeWriteError,
  environmentChanges,
  environmentOptions,
  groupByFloor,
  interactionChanges,
  placeEditAction,
  placeEditable,
  placeHeaderIcon,
  placeMedia,
  placePath,
  renderPlaceFoundation,
  renderPlaceOverview,
  renderPlacesList,
  roleCandidates,
  roleState,
  safePicture,
  sameAsSaved,
  selectionsFrom,
  storedSelections,
  workspaceDirty,
} from "../../custom_components/htbw/frontend/places.js";
import { mergeEligible, mergeProblem, placeCards, toggleSelection, unmergeReady } from "../../custom_components/htbw/frontend/merge.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import {
  addGroup,
  afterGroupSaved,
  cardProblem,
  groupDirty,
  groupSaveReady,
  resourceContext,
  targetOptions,
  vocabularyWith,
  capabilityChoices,
  capabilityLabel,
  capabilityRetired,
  groupOptions,
  groupProblem,
  labelChoices,
  labelOptions,
  namesPayload,
  onOffOnly,
  removeGroup,
  removeGroupTarget,
  renderVocabularyEditor,
  setGroupCapability,
  setGroupName,
  setGroupTarget,
  startGroups,
  startNames,
  targetText,
  toggleGroupLabel,
  savedKey,
  vocabularyPayload,
  vocabularyWithout,
} from "../../custom_components/htbw/frontend/vocabulary.js";
import { AREA_ICONS } from "../../custom_components/htbw/frontend/area-icons.js";
import { mdiIcon } from "../../custom_components/htbw/frontend/combobox.js";
import { hydrateEntityIcons } from "../../custom_components/htbw/frontend/entity-icon.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";
import { loadWith, transition, INITIAL } from "../../custom_components/htbw/frontend/view-state.js";
import { renderError, renderMain } from "../../custom_components/htbw/frontend/views.js";

const ready = (data) => Object.freeze({ status: "ready", data, error: null });
const ADMIN = ready({ version: "0.3.0", is_admin: true, person_id: null });
const USER = ready({ version: "0.3.0", is_admin: false, person_id: null });
const CLOSED = Object.freeze({ open: false, pending: false, error: null, name: "" });
const FUNCTIONS = (spoken = 0, missing = 0) => ({
  voice_input: { count: 0, missing: 0 },
  spoken_response_output: { count: spoken, missing },
  music: { count: spoken, missing },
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

const cand = (field, id, label, exists = true) => ({ field, id, label, exists });

function role(capability, extra = {}) {
  return { candidates: [], selected: null, source: { capability }, ...extra };
}

// Room Interaction is the backend's projection of the saved vocabulary (DL-171): here two
// commissioned speakers and no selection, so the household chooses; nothing is guessed.
const DEN = {
  area_id: "den",
  area: { area_id: "den", name: "Den", icon: null, floor: null },
  stale: false,
  name: "Den",
  room: {
    configured: true,
    readable: true,
    functions: { ...FUNCTIONS(0), spoken_response_output: { count: 0, missing: 0, choose: true } },
    references: [
      { function: "spoken_response_output", reference_type: "entity_id", reference_id: "media_player.den", label: "Den speaker", exists: true },
    ],
  },
  current: {
    voice_input: [],
    voice_input_devices: [],
    spoken_response_output: ["media_player.den", "media_player.hall"],
    spoken_response_output_devices: [],
    music: [],
    music_devices: [],
    interface: [],
    physical_remote: [],
    physical_remote_devices: [],
  },
  capability_kinds: { media: "entity", voice_assistant: "entity", remote: "entity", interface: "device", lighting: "entity", climate: "entity", weather: "entity", news: "entity" },
  interaction: {
    voice_input: role("voice_assistant"),
    spoken_response_output: role("media", {
      candidates: [
        cand("spoken_response_output", "media_player.den", "Den speaker"),
        cand("spoken_response_output", "media_player.hall", "Hall speaker"),
      ],
    }),
    interface: role("interface"),
    physical_remote: role("remote"),
  },
};

// The Owner's Den after recommissioning (synthetic IDs): one commissioned resource each
// for Voice Input, Spoken Response and Interface, so each is used with no confirmation.
const target = (id, label) => ({ id, label, exists: true, available: true });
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
  vocabulary: [
    { name: "Assistant", capability: "voice_assistant", targets: [target("assist_satellite.dev_voice", "Voice Assistant - DEV")] },
    { name: "Speaker", capability: "media", targets: [target("media_player.office_sonos", "Tom's Office Sonos")] },
    { name: "Tablet", capability: "interface", targets: [target("dev-ipad", "Tom's iPad Air")] },
  ],
  capabilities: {},
  interaction: {
    voice_input: role("voice_assistant", {
      candidates: [cand("voice_input", "assist_satellite.dev_voice", "Voice Assistant - DEV")],
      selected: { field: "voice_input", id: "assist_satellite.dev_voice" },
    }),
    spoken_response_output: role("media", {
      candidates: [cand("spoken_response_output", "media_player.office_sonos", "Tom's Office Sonos")],
      selected: { field: "spoken_response_output", id: "media_player.office_sonos" },
    }),
    music: role("media", {
      candidates: [cand("music", "media_player.office_sonos", "Tom's Office Sonos")],
      selected: { field: "music", id: "media_player.office_sonos" },
    }),
    interface: role("interface", {
      candidates: [cand("interface", "dev-ipad", "Tom's iPad Air")],
      selected: { field: "interface", id: "dev-ipad" },
    }),
    physical_remote: role("remote"),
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
  // Home Assistant's blue rounded + Add button: an accent pill with a plus icon that opens
  // the Create area modal in place (DL-173); it never navigates.
  assert.match(view, /data-action="open-merge" >Merge Places<\/button><button type="button" class="button accent" data-action="add-place" aria-label="Add Place: create a Home Assistant area"><svg class="mdi"[^>]*><path fill="currentColor" d="M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z"><\/path><\/svg><span>Add Place<\/span><\/button>/);
  assert.ok(!view.includes("/config/areas"), "no navigation to Home Assistant's Areas pages");
  assert.ok(!view.includes("open-unmerge"));
  const withMerged = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED }).value;
  assert.match(withMerged, /data-action="open-unmerge" >Unmerge Place<\/button><button type="button" class="button outlined" data-action="open-merge"/);
  assert.ok(!renderPlacesList(MERGED_LIST, { isAdmin: false, addPlace: CLOSED }).value.includes("toolbar"));
});

test("an empty Home Assistant shows a clear empty state", () => {
  const empty = ready({ floors: [], places: [], stale_rooms: [] });
  assert.match(renderPlacesList(empty, { isAdmin: false, addPlace: CLOSED }).value, /There are no Areas in Home Assistant yet\.<\/p>/);
  assert.match(renderPlacesList(empty, { isAdmin: true, addPlace: CLOSED }).value, /Add a Place to create your first Area in Home Assistant\./);
});

test("Add Place is offered only to administrators, and hidden while merging", () => {
  assert.ok(!renderPlacesList(LIST, { isAdmin: false }).value.includes('data-action="add-place"'));
  assert.match(renderPlacesList(LIST, { isAdmin: true }).value, /data-action="add-place"/);
  const merging = renderPlacesList(LIST, { isAdmin: true, merge: { mode: "merge", selected: [], name: "", pending: false, error: null } }).value;
  assert.ok(!merging.includes('data-action="add-place"'), "one mode at a time");
});

test("no inline Area form on the page: Areas are created in the Create area modal (DL-173)", () => {
  // Whatever an older caller passes, no name field or Create button is rendered in the page.
  const view = renderPlacesList(LIST, { isAdmin: true, addPlace: { open: true, pending: false, error: null, name: "Den" } }).value;
  assert.ok(!view.includes('data-form="add-place"') && !view.includes('id="place-name"'));
  assert.ok(!("createArea" in STRINGS.places) && !("addPlaceName" in STRINGS.places));
});

test("listing cards have one action and no pencil; the pencil is only in the Place header (DL-173)", () => {
  // Owner decision: each card only opens that Place's BehavesWell setup.
  for (const isAdmin of [true, false]) {
    const view = renderPlacesList(LIST, { isAdmin }).value;
    assert.ok(!view.includes("edit-place") && !view.includes("edit-area"), "no pencil on any card");
    assert.match(view, /<li class="area"><a class="place-card" href="\/htbw\/places\/kitchen" data-nav>/);
  }
  // Pictures, names, Floors and commissioning counts stay on the card.
  const view = renderPlacesList(LIST, { isAdmin: true }).value;
  assert.match(view, /<li class="area"><a class="place-card" href="\/htbw\/places\/den" data-nav>\n<span class="card-media has-picture"><img src="/);
  // The header pencil opens the Update area modal for this native Area: administrators
  // only, an existing Area only.
  assert.match(
    placeEditAction(ready(DEN), true).value,
    /^<button type="button" class="icon-button edit-place" data-action="edit-area" data-area-id="den" aria-label="Edit area Den" title="Edit area Den"><svg class="mdi"[^>]*><path fill="currentColor" d="M20\.71,7\.04[^"]*"><\/path><\/svg><\/button>$/,
  );
  assert.equal(placeEditAction(ready(DEN), false), "");
  assert.equal(placeEditAction(ready({ ...DEN, stale: true }), true), "");
  assert.equal(placeEditAction(INITIAL, true), "");
});

test("Merged Places never offer native Area editing", () => {
  const view = renderPlacesList(MERGED_LIST, { isAdmin: true }).value;
  const merged = view.match(/<li class="merged[^"]*">[\s\S]*?<\/li>/)[0];
  assert.ok(!merged.includes("edit-place") && !merged.includes("edit-area") && !merged.includes("/config/areas/area/"));
  assert.equal(placeEditAction(ready({ ...DEN, kind: "merged", area_id: "merged_1" }), true), "");
  // In merge or unmerge mode the cards are for choosing, so no pencil is shown.
  const merging = renderPlacesList(MERGED_LIST, { isAdmin: true, merge: { mode: "merge", selected: [], name: "", pending: false, error: null } }).value;
  assert.ok(!merging.includes("edit-place"));
});

test("native Floor and picture changes show on refresh: grouping and image follow the Area", () => {
  const moved = ready({
    ...LIST.data,
    places: LIST.data.places.map((p) => (p.area_id === "den" ? { ...p, name: "Family Room", floor_id: "upper", floor: "Upper", picture: "/api/image/serve/den2/512x512" } : p)),
  });
  const view = renderPlacesList(moved, { isAdmin: true }).value;
  const upper = view.match(/<h2 id="floor-\d+">Upper<\/h2>[\s\S]*?<\/section>/)[0];
  assert.match(upper, /href="\/htbw\/places\/den"/, "the same Area identifier, now under its new Floor");
  assert.match(upper, /<span class="subject-name">Family Room<\/span>/, "the new name");
  assert.match(upper, /<img src="\/api\/image\/serve\/den2\/512x512" alt="" loading="lazy">/, "the new picture");
  assert.ok(!view.includes("den/512x512"), "the old picture is gone");
});

test("Places actions share Home Assistant's button shape; emphasis and actions are unchanged", () => {
  // Owner clarification (2026-12-10): one geometry (.button: pill radius, 40 px height,
  // padding, type, focus, hover, disabled); Unmerge and Merge outlined, Add Place accent.
  const view = renderPlacesList(MERGED_LIST, { isAdmin: true }).value;
  const toolbar = view.match(/<div class="toolbar"[\s\S]*?<\/div>/)[0];
  const buttons = [...toolbar.matchAll(/<button type="button" class="([^"]+)" data-action="([^"]+)"/g)].map((m) => [m[2], m[1]]);
  assert.deepEqual(buttons, [
    ["open-unmerge", "button outlined"],
    ["open-merge", "button outlined"],
    ["add-place", "button accent"],
  ]);
  assert.ok(!toolbar.includes('class="secondary"'), "no rectangular legacy button in the toolbar");
  assert.match(toolbar, /data-action="add-place"[^>]*><svg class="mdi"/, "Add Place keeps its plus icon");
  // While merging both secondary actions stay outlined and disabled; Add Place is hidden.
  const merging = renderPlacesList(MERGED_LIST, { isAdmin: true, merge: { mode: "merge", selected: [], name: "", pending: false, error: null } }).value;
  const busy = merging.match(/<div class="toolbar"[\s\S]*?<\/div>/)[0];
  assert.match(busy, /class="button outlined" data-action="open-unmerge" disabled>/);
  assert.match(busy, /class="button outlined" data-action="open-merge" disabled>/);
});

test("the outlined variant inherits .button geometry and the toolbar wraps on narrow screens", () => {
  const css = readFileSync(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url), "utf8").replace(/\r\n/g, "\n");
  const rule = (selector) => {
    const start = css.indexOf(`\n${selector} {`);
    return start < 0 ? null : css.slice(start + selector.length + 3, css.indexOf("}", start));
  };
  const base = rule(".button");
  assert.match(base, /border-radius: var\(--ha-border-radius-pill, 9999px\)/);
  assert.match(base, /min-height: 40px; padding: 0 var\(--ha-space-4, 16px\)/);
  // Outlined and accent change only color, fill and border color, never shape or size.
  for (const variant of [".button.outlined", ".button.accent"]) {
    const own = rule(variant);
    assert.ok(own, variant);
    assert.ok(!/radius|height|padding|font/.test(own), `${variant} keeps .button geometry`);
  }
  assert.match(rule(".button.outlined"), /border-color: var\(--ha-color-border-neutral-quiet, var\(--divider-color\)\)/);
  assert.match(css, /\.button\.plain:disabled, \.button\.outlined:disabled \{ background: none; \}/);
  assert.match(css, /\.button:focus-visible, \.icon-button:focus-visible \{/);
  assert.match(css, /@media \(max-width: 600px\) \{\n {2}\.title-row \{ flex-wrap: wrap; \}\n {2}\.title-row \.toolbar \{ margin-left: 0; width: 100%; \}/);
});

const SOFA = AREA_ICONS.find((icon) => icon.name === "sofa-single").path;
const text = (markup) => String(markup?.value ?? markup);
// The identifier drawn by Home Assistant's own ha-icon (DL-176), or null.
const nativeOf = (markup) => text(markup).match(/<span class="native-icon" data-icon="([^"]+)"[^>]*><ha-icon icon="\1"><\/ha-icon>/)?.[1] ?? null;
// The interim icon shown until ha-icon is registered: a bundled path, or null.
const interimPath = (markup) => text(markup).match(/<span class="native-fallback"><svg class="mdi"[^>]*><path fill="currentColor" d="([^"]+)"><\/path><\/svg><\/span>/)?.[1] ?? null;
const hasGenericGlyph = (markup) => /<svg class="icon"/.test(text(markup));
const genericOnly = (markup) => hasGenericGlyph(markup) && !text(markup).includes("<ha-icon");
const placeView = (place) => renderMain(parseRoute("/places/den"), ADMIN, { data: ready(place), form: null, addPlace: CLOSED, notice: null }).value;

test("Place cards: native picture first, then the native Area icon, then the generic Places icon", () => {
  const places = ready({
    ...LIST.data,
    places: [
      { ...LIST.data.places[0], icon: "mdi:sofa-single" }, // picture and icon: the picture
      { ...LIST.data.places[1], icon: "mdi:sofa-single" }, // icon only: the icon
      LIST.data.places[2], // neither: the generic icon
    ],
  });
  const view = renderPlacesList(places, { isAdmin: true }).value;
  const card = (id) => view.match(new RegExp(`<li class="area"><a class="place-card" href="/htbw/places/${id}"[\\s\\S]*?</li>`))[0];
  assert.match(card("den"), /<span class="card-media has-picture"><img src="\/api\/image\/serve\/den\/512x512" alt="" loading="lazy"><\/span>/);
  assert.equal(nativeOf(card("den")), null, "the picture takes precedence over the icon");
  assert.equal(nativeOf(card("kitchen")), "mdi:sofa-single", "Home Assistant's own icon, by its identifier");
  assert.equal(interimPath(card("kitchen")), SOFA, "the bundled sofa until ha-icon is registered");
  assert.ok(!hasGenericGlyph(card("kitchen")), "no BehavesWell branding over a native icon");
  assert.ok(genericOnly(card("loft")), "the generic icon only when the Area has neither");
  // The icon is decorative beside the visible name, at the card's size.
  assert.match(card("kitchen"), /<span class="native-icon" data-icon="mdi:sofa-single" style="--mdc-icon-size: 40px; width: 40px; height: 40px" aria-hidden="true">/);
});

test("a native icon outside the curated catalog is drawn by Home Assistant, never replaced", () => {
  // Owner decision (DL-175, DL-176): the picker's suggestions never limit display.
  const card = { kind: "area", icon: "mdi:unicorn-variant", picture: null };
  const { markup } = placeMedia(card, 40);
  assert.equal(nativeOf(markup), "mdi:unicorn-variant", "rendered by its own identifier");
  assert.equal(interimPath(markup), null, "the panel does not ship it");
  // The generic glyph is only the interim, hidden by CSS once ha-icon is registered.
  assert.match(text(markup), /<ha-icon icon="mdi:unicorn-variant"><\/ha-icon><span class="native-fallback"><svg class="icon"/);
  assert.equal(card.icon, "mdi:unicorn-variant", "the Area keeps its identifier; nothing is written");
  // Other Home Assistant icon sets are passed through as they are.
  assert.equal(nativeOf(placeMedia({ kind: "area", icon: "hass:sofa", picture: null }, 40).markup), "hass:sofa");
});

test("Place icons come only from the Area's own icon field, never inferred", () => {
  // A name, Floor or room type that suggests an icon changes nothing.
  assert.ok(genericOnly(placeMedia({ kind: "area", name: "Bedroom", icon: null, picture: null }, 40).markup));
  // Values that are not icon identifiers draw the generic icon and never reach ha-icon.
  for (const icon of ["sofa", "mdi:", ":sofa", "mdi:__proto__", "mdi:sofa\"><script>", "mdi:so fa", 42, ""]) {
    assert.ok(genericOnly(placeMedia({ kind: "area", icon, picture: null }, 40).markup), String(icon));
  }
  // Icons in the catalog or the panel's own set have a bundled interim icon.
  assert.ok(interimPath(placeMedia({ kind: "area", icon: "mdi:bed-king", picture: null }, 40).markup));
  assert.ok(interimPath(placeMedia({ kind: "area", icon: "mdi:pencil", picture: null }, 40).markup));
});

test("the selected Place header shows the native Area icon, else the generic icon", () => {
  const den = { ...SETUP_DEN, area: { ...SETUP_DEN.area, icon: "mdi:sofa-single" } };
  const view = placeView(den);
  const title = view.match(/<div class="title-row subject">[\s\S]*?<\/div>/)[0];
  assert.equal(nativeOf(title), "mdi:sofa-single", "Den's own sofa icon beside its name");
  assert.equal(interimPath(title), SOFA);
  assert.ok(!hasGenericGlyph(title), "not the Places branding icon");
  assert.match(title, /id="main-heading" tabindex="-1">Den<\/h1><button type="button" class="icon-button edit-place" data-action="edit-area" data-area-id="den"/, "name and pencil kept");
  assert.match(view, /<nav class="breadcrumbs"/, "breadcrumb kept");
  assert.match(view, /<nav class="perspectives subject-tabs"/, "Overview and Setup tabs kept");
  // An icon outside the catalog: ha-icon, with the generic glyph only as the interim.
  const outside = placeView({ ...SETUP_DEN, area: { ...SETUP_DEN.area, icon: "mdi:unicorn-variant" } });
  assert.equal(nativeOf(outside.match(/<div class="title-row subject">[\s\S]*?<\/div>/)[0]), "mdi:unicorn-variant");
  // No icon, a stale Room, or nothing loaded: the generic Places icon.
  const plain = placeView(SETUP_DEN);
  assert.ok(genericOnly(plain.match(/<div class="title-row subject">[\s\S]*?<\/div>/)[0]));
  assert.equal(placeHeaderIcon(ready({ ...den, stale: true })), "");
  assert.equal(placeHeaderIcon(INITIAL), "");
});

test("a native icon change shows after refresh in the card and the header, on the same Place", () => {
  const before = ready({ ...LIST.data, places: LIST.data.places.map((p) => (p.area_id === "kitchen" ? { ...p, icon: "mdi:sofa" } : p)) });
  const after = ready({ ...LIST.data, places: LIST.data.places.map((p) => (p.area_id === "kitchen" ? { ...p, icon: "mdi:sofa-single" } : p)) });
  const kitchen = (state) => renderPlacesList(state, { isAdmin: true }).value.match(/href="\/htbw\/places\/kitchen"[\s\S]*?<\/li>/)[0];
  assert.equal(nativeOf(kitchen(before)), "mdi:sofa");
  assert.equal(nativeOf(kitchen(after)), "mdi:sofa-single");
  // Header: the re-read Place carries the new icon; the route is unchanged.
  const header = (icon) => placeView({ ...SETUP_DEN, area: { ...SETUP_DEN.area, icon } });
  assert.equal(nativeOf(header("mdi:sofa-single")), "mdi:sofa-single");
  assert.match(header("mdi:bed"), /data-area-id="den"/);
  assert.equal(nativeOf(header("mdi:bed")), "mdi:bed");
});

test("Merged Places keep the generic Places icon and never borrow a member's picture or icon", () => {
  const withIcons = ready({
    ...MERGED_LIST.data,
    places: MERGED_LIST.data.places.map((p) => (p.merged_id ? { ...p, icon: "mdi:sofa-single", picture: "/api/image/serve/k/512x512" } : p)),
  });
  const view = renderPlacesList(withIcons, { isAdmin: true }).value;
  const merged = view.match(/<li class="merged[^"]*">[\s\S]*?<\/li>/)[0];
  assert.ok(genericOnly(merged));
  assert.ok(!merged.includes("<img"), "no constituent picture");
  // Even a Merged Place object carrying an icon or picture keeps the generic icon.
  assert.ok(genericOnly(placeMedia({ kind: "merged", icon: "mdi:sofa", picture: "/api/image/serve/x/512x512" }, 40).markup));
  assert.equal(placeHeaderIcon(ready({ ...DEN, kind: "merged", area: { icon: "mdi:sofa" } })), "");
});

test("load failures offer a retry; loading shows status", () => {
  const failed = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: 3 } });
  assert.match(renderPlacesList(failed, { isAdmin: true, addPlace: CLOSED }).value, /data-action="reload-data"/);
  assert.match(renderPlacesList(transition(INITIAL, { type: "load" }), { isAdmin: true, addPlace: CLOSED }).value, /role="status"/);
});

// --- Room Setup (#226 Slice 2 remediation) ------------------------------------------

const WORKSPACE = Object.freeze({ areaId: "den", pending: null, error: null, saved: null, defaults: {}, environment: {}, groups: null, showAll: {} });
const workspace = (extra = {}) => ({ ...WORKSPACE, ...extra });
const source = (id, label, extra = {}) => ({ id, label, exists: true, available: true, value: "21.5", unit: "°C", ...extra });
const DEN_T = source("sensor.den_temperature", "Den temperature");
// Room Environment is the backend's projection of commissioned sources (DL-171): one
// commissioned temperature source, which is also the native Area setting; no humidity.
const NATIVE_ENV = {
  mode: "native",
  can_change: true,
  purposes: {
    temperature: { selected: DEN_T, count: 1, candidates: [{ ...DEN_T, settable: true }], native: DEN_T },
    humidity: { selected: null, count: 0, candidates: [], native: null },
  },
  others: {},
};
const SETUP_DEN = { ...OWNER_DEN, environment: NATIVE_ENV };
const section = (view, id) => {
  const start = view.indexOf(`aria-labelledby="${id}"`);
  const end = view.indexOf("</section>", start);
  return view.slice(start, end);
};
// What DL-171 removed from Room Setup: it must never come back.
const REMOVED = ["proposed, not saved", "Use this device", "Use this source", "confirm-role", "confirm-environment", "Needs commissioning", "needs commissioning", "data-action=\"adopt\"", "Add as new vocabulary"];
const noneRemoved = (view) => REMOVED.filter((text) => view.includes(text));

test("Room Setup: one heading, then Room Interaction, Room Environment, Devices & Capabilities", () => {
  const view = renderPlaceFoundation(ready(SETUP_DEN), { isAdmin: true, form: workspace() }).value;
  assert.match(view, /<h2 class="setup-title">Room Setup<\/h2><p class="card-intro">Configure how this Place participates in BehavesWell Core, including its interaction devices, environmental sources, and commissioned capabilities\.<\/p>/);
  // DL-239: Room Environment under Truth (stage 1), above Room Interaction and Devices &
  // Capabilities under Foundation (Layer 0), in that order.
  const order = ["environment-title", "interaction-title", "vocabulary-title"].map((id) => view.indexOf(`id="${id}"`));
  assert.ok(order.every((at) => at > 0) && order[0] < order[1] && order[1] < order[2], "cards in Framework order");
  const truth = view.indexOf('data-framework-section="truth"');
  const foundation = view.indexOf('data-framework-section="foundation"');
  assert.ok(truth > 0 && truth < order[0] && order[0] < foundation && foundation < order[1], "each card in its section");
  // "Room Interaction" appears once: the card's own heading. Its description is inside the card.
  assert.equal(view.split("Room Interaction").length - 1, 1);
  assert.match(section(view, "interaction-title"), /<h3 id="interaction-title" class="card-title">Room Interaction<\/h3>\n<p class="card-intro">Choose which commissioned devices BehavesWell uses to listen, speak, and interact in this Place\.<\/p>/);
  assert.match(section(view, "environment-title"), /<h3 id="environment-title" class="card-title">Room Environment<\/h3>\n<p class="card-intro">Choose the authoritative sources BehavesWell uses to understand environmental conditions in this Place\.<\/p>/);
  // No vocabulary fields, "Default" prefixes or extra assignment controls in Room Interaction.
  const card = section(view, "interaction-title");
  assert.ok(!card.includes("What do you call") && !card.includes("data-name=") && !card.includes("Default:"));
  assert.ok(!card.includes('type="radio"') && !card.includes("remove-default"));
  assert.deepEqual(noneRemoved(view), []);
});

test("Room Interaction: exactly five rows; one commissioned resource each is used, as plain text", () => {
  const card = section(renderPlaceFoundation(ready(SETUP_DEN), { isAdmin: true, form: workspace() }).value, "interaction-title");
  const rows = [...card.matchAll(/<div class="setup-row"><dt>.*?<span>([^<]+)<\/span><\/dt><dd>(.*?)<\/dd><\/div>/gs)].map((m) => [m[1], m[2]]);
  assert.deepEqual(rows.map(([name]) => name), ["Voice input", "Spoken response output", "Play Media", "Interface", "Physical remote"]);
  // One candidate: its name, with no proposed status and no confirmation.
  assert.equal(rows[0][1], '<span class="setup-value">Voice Assistant - DEV</span>');
  assert.equal(rows[1][1], '<span class="setup-value">Tom&#39;s Office Sonos</span>');
  assert.equal(rows[2][1], '<span class="setup-value">Tom&#39;s Office Sonos</span>');
  assert.equal(rows[3][1], '<span class="setup-value">Tom&#39;s iPad Air</span>');
  // None: Not configured.
  assert.equal(rows[4][1], '<span class="subject-meta">Not configured</span>');
  assert.ok(!card.includes("save-interaction"));
});

test("Room Interaction: stored records alone show nothing; there is nothing to adopt or confirm", () => {
  // The clean-slate Den: its historical records are kept, but nothing is commissioned.
  const clean = {
    ...OWNER_DEN,
    vocabulary: [],
    room: { ...OWNER_DEN.room, functions: FUNCTIONS(0) },
    interaction: { voice_input: role("voice_assistant"), spoken_response_output: role("media"), interface: role("interface"), physical_remote: role("remote") },
    environment: { ...NATIVE_ENV, purposes: { temperature: { selected: null, count: 0, candidates: [], native: DEN_T }, humidity: { selected: null, count: 0, candidates: [], native: null } } },
  };
  const view = renderPlaceFoundation(ready(clean), { isAdmin: true, form: workspace() }).value;
  const notConfigured = [...view.matchAll(/<dd><span class="subject-meta">Not configured<\/span><\/dd>/g)].length;
  assert.equal(notConfigured, 7, "five roles and two environmental categories");
  assert.ok(!view.includes("Voice Assistant - DEV") && !view.includes("Den temperature"), "no legacy or native repopulation");
  assert.deepEqual(noneRemoved(view), []);
  assert.ok(!view.includes("save-interaction") && !view.includes("save-environment"));
  // Saving nothing sends nothing, and every stored reference stays in the write.
  assert.deepEqual(interactionChanges(clean, {}), { selections: clean.current, defaults: {} });
  assert.deepEqual(storedSelections(clean), clean.current);
});

test("Room Interaction: several candidates need the household's choice; a choice shows Save", () => {
  assert.equal(roleState(DEN, {}, "spoken_response_output").status, "choose");
  const choose = section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace() }).value, "interaction-title");
  assert.match(choose, /<div class="combo combo-single" data-combo="role:spoken_response_output" data-selected-label="">/);
  assert.match(choose, /role="combobox"[^>]*aria-label="Spoken response output" placeholder="Choose…" data-combo-input="role:spoken_response_output" value=""/);
  assert.match(choose, /data-value="spoken_response_output\|media_player\.hall"/);
  assert.match(choose, /<p class="role-status warning">Needs attention: choose one\.<\/p>/);
  assert.ok(!choose.includes("save-interaction"));
  // A choice is a change: Save selections appears, and only that role is sent.
  const chosen = { spoken_response_output: { field: "spoken_response_output", id: "media_player.hall" } };
  const changed = section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace({ defaults: chosen }) }).value, "interaction-title");
  assert.match(changed, /<p class="role-status">not saved yet<\/p>/);
  assert.match(changed, /<div class="card-actions"><button type="button" class="button accent" data-action="save-interaction" >Save selections<\/button><\/div>/);
  const payload = interactionChanges(DEN, chosen);
  assert.deepEqual(payload.defaults, chosen);
  assert.deepEqual(payload.selections.spoken_response_output, ["media_player.den", "media_player.hall"], "no record added for a stored reference");
  // A choice that is not a candidate is ignored by the card.
  assert.equal(roleState(DEN, { spoken_response_output: { field: "spoken_response_output", id: "media_player.gone" } }, "spoken_response_output").status, "choose");
});

test("Room Interaction: a valid selection stays selected, and choosing it again is no change", () => {
  const selected = structuredClone(DEN);
  selected.interaction.spoken_response_output.selected = { field: "spoken_response_output", id: "media_player.den" };
  const state = roleState(selected, {}, "spoken_response_output");
  assert.equal(state.status, "selected");
  assert.equal(state.choice.id, "media_player.den");
  const card = section(renderPlaceFoundation(ready(selected), { isAdmin: true, form: workspace() }).value, "interaction-title");
  assert.match(card, /data-combo="role:spoken_response_output" data-selected-label="Den speaker"/);
  assert.match(card, /aria-selected="true" data-combo-option="role:spoken_response_output" data-value="spoken_response_output\|media_player\.den"/);
  assert.ok(!card.includes("save-interaction") && !card.includes("choose one"));
  assert.equal(sameAsSaved(selected, "spoken_response_output", state.choice), true);
  for (const fn of ["voice_input", "spoken_response_output", "interface"]) {
    const saved = roleState(OWNER_DEN, {}, fn).choice;
    assert.equal(sameAsSaved(OWNER_DEN, fn, saved), true, `${fn}: the one in use is no change`);
  }
});

test("Room Interaction: saving, failure and success stay on the card", () => {
  const chosen = { spoken_response_output: { field: "spoken_response_output", id: "media_player.hall" } };
  const pending = section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace({ defaults: chosen, pending: "interaction" }) }).value, "interaction-title");
  assert.match(pending, /data-action="save-interaction" disabled>Saving…<\/button>/);
  const failed = section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace({ defaults: chosen, error: { card: "interaction", code: "unauthorized" } }) }).value, "interaction-title");
  assert.match(failed, /<p role="alert" class="form-error" id="interaction-feedback" tabindex="-1">Only a Home Assistant administrator can do this\. Nothing was changed\.<\/p>/);
  assert.match(failed, /data-action="save-interaction"/, "the unsaved choice and its Save remain");
  const uncommissioned = renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace({ error: { card: "interaction", code: "interaction_not_commissioned" } }) }).value;
  assert.match(uncommissioned, /isn&#39;t commissioned under Devices &amp; Capabilities/);
  const saved = section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace({ saved: "interaction" }) }).value, "interaction-title");
  assert.match(saved, /<p class="success" role="status" id="interaction-feedback" tabindex="-1">Saved\.<\/p>/);
  assert.ok(!saved.includes("save-interaction"), "Save hides once saved");
});

test("Room Interaction: an unavailable resource in use is marked, never silently replaced", () => {
  const missing = structuredClone(OWNER_DEN);
  missing.interaction.interface.candidates[0].exists = false;
  const card = section(renderPlaceFoundation(ready(missing), { isAdmin: true, form: workspace() }).value, "interaction-title");
  assert.match(card, /<span class="setup-value">Tom&#39;s iPad Air<\/span> <span class="status warning">unavailable<\/span>/);
  const several = structuredClone(DEN);
  several.interaction.spoken_response_output.selected = { field: "spoken_response_output", id: "media_player.hall" };
  several.interaction.spoken_response_output.candidates[1].exists = false;
  const choose = section(renderPlaceFoundation(ready(several), { isAdmin: true, form: workspace() }).value, "interaction-title");
  assert.match(choose, /<p class="role-status warning">Hall speaker is unavailable in Home Assistant\. Choose a replacement\.<\/p>/);
});

test("Play Media: music plays on the Spoken response output speaker until one is chosen (DL-314; BW-REQ-2667)", () => {
  const media = role("media", {
    candidates: [cand("music", "media_player.den", "Den speaker"), cand("music", "media_player.beam", "Den television")],
  });
  const place = { ...DEN, interaction: { ...DEN.interaction, music: { ...media, follows: "spoken_response_output" } } };
  const row = (view) => view.match(/<span>Play Media<\/span><\/dt><dd>(.*?)<\/dd><\/div>/s)[1];
  const card = (form) => row(section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace(form) }).value, "interaction-title"));
  assert.equal(roleState(place, {}, "music").status, "follows");
  assert.ok(card().includes(STRINGS.places.roleFollows));
  assert.ok(!card().includes("Needs attention"), "nothing is missing");
  // Choosing one is a change, sent for this role alone.
  const chosen = { music: { field: "music", id: "media_player.beam" } };
  assert.ok(!card({ defaults: chosen }).includes(STRINGS.places.roleFollows));
  const payload = interactionChanges(place, chosen);
  assert.deepEqual(payload.defaults, chosen);
  assert.deepEqual(payload.selections.music, ["media_player.beam"]);
  assert.deepEqual(payload.selections.spoken_response_output, DEN.current.spoken_response_output);
});

test("Room Interaction: a household user sees whether each role is configured, never which resource", () => {
  const room = { ...OWNER_DEN.room, references: undefined, functions: { ...OWNER_DEN.room.functions, physical_remote: { count: 0, missing: 0, choose: true } } };
  const user = renderPlaceFoundation(ready({ ...SETUP_DEN, interaction: undefined, room }), { isAdmin: false, form: null }).value;
  const card = section(user, "interaction-title");
  assert.equal(card.split('class="setup-row"').length - 1, 5);
  assert.match(card, /<span>Voice input<\/span><\/dt><dd>Configured<\/dd>/);
  assert.match(card, /<span>Physical remote<\/span><\/dt><dd><span class="warning">Needs attention: choose one\.<\/span><\/dd>/);
  const none = renderPlaceFoundation(ready({ ...SETUP_DEN, interaction: undefined, room: { ...room, functions: FUNCTIONS(0) } }), { isAdmin: false, form: null }).value;
  assert.match(section(none, "interaction-title"), /<span>Voice input<\/span><\/dt><dd><span class="subject-meta">Not configured<\/span><\/dd>/);
  assert.ok(!user.includes("assist_satellite.dev_voice") && !user.includes("Office Sonos"));
  assert.ok(!user.includes("save-") && !user.includes('data-form="vocabulary"'));
});

test("Room Environment: one commissioned source is used; none is Not configured", () => {
  const card = section(renderPlaceFoundation(ready(SETUP_DEN), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /<span>Temperature<\/span><\/dt><dd><span class="setup-value">Den temperature<\/span> <span class="subject-meta">21\.5 °C<\/span><\/dd>/);
  assert.match(card, /<span>Humidity<\/span><\/dt><dd><span class="subject-meta">Not configured<\/span><\/dd>/);
  assert.match(card, /Sources come only from Devices &amp; Capabilities\. With several Temperature or Humidity sources, the one you choose is saved as this Area&#39;s own Home Assistant setting; BehavesWell keeps no copy\. <a href="\/config\/areas\/area\/den" data-nav>Open Area settings<\/a>/);
  assert.ok(!card.includes("save-environment"));
  assert.ok(!/averag|aggregat|combine/i.test(card.slice(0, card.indexOf("Nothing is averaged"))), "no averaging is offered");
  assert.ok(card.includes("Nothing is averaged"), "the record note states that nothing is averaged");
  assert.deepEqual(noneRemoved(card), []);
  // A household user: the source in use, read-only, with no link.
  const user = section(renderPlaceFoundation(ready({ ...SETUP_DEN, interaction: undefined, environment: { ...NATIVE_ENV, can_change: false } }), { isAdmin: false, form: null }).value, "environment-title");
  assert.match(user, /Den temperature/);
  assert.match(user, /Only a Home Assistant administrator can change them\./);
  assert.ok(!user.includes("/config/areas") && !user.includes("combobox") && !user.includes("save-environment"));
});

test("Room Environment: a native setting is reported, never used, and never changed", () => {
  const presence = source("sensor.den_presence_temperature", "Den presence temperature", { value: "22.1" });
  const differs = structuredClone(NATIVE_ENV);
  differs.purposes.temperature = { selected: presence, count: 1, candidates: [{ ...presence, settable: true }], native: DEN_T };
  differs.purposes.humidity = { selected: source("sensor.den_humidity", "Den humidity", { value: "48", unit: "%" }), count: 1, candidates: [], native: null };
  const card = section(renderPlaceFoundation(ready({ ...SETUP_DEN, environment: differs }), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /Den presence temperature<\/span> <span class="subject-meta">22\.1 °C<\/span><p class="role-status subject-meta">This Area&#39;s Home Assistant setting is Den temperature; it is not changed\.<\/p>/);
  assert.match(card, /Den humidity<\/span> <span class="subject-meta">48 %<\/span><p class="role-status subject-meta">This Area&#39;s Home Assistant setting is not set; it is not changed\.<\/p>/);
  assert.ok(!card.includes("save-environment"), "nothing to confirm with one source");
  assert.deepEqual(environmentChanges({ environment: differs }, {}), {});
});

test("Room Environment: several sources offer a selector; the choice is the native setting", () => {
  const presence = source("sensor.den_presence_temperature", "Den presence temperature", { value: "22.1" });
  const env = structuredClone(NATIVE_ENV);
  env.purposes.temperature.count = 2;
  env.purposes.temperature.candidates.push({ ...presence, settable: true });
  const place = { ...SETUP_DEN, environment: env };
  assert.deepEqual(environmentOptions(env.purposes.temperature).map((o) => o.id), ["sensor.den_temperature", "sensor.den_presence_temperature"]);
  const card = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /data-combo="env:temperature" data-selected-label="Den temperature"/);
  assert.match(card, /<span class="combo-label">Den presence temperature<\/span><span class="combo-secondary">22\.1 °C<\/span>/);
  assert.ok(!card.includes("save-environment"));
  assert.deepEqual(environmentChanges(place, {}), {});
  assert.deepEqual(environmentChanges(place, { temperature: "sensor.den_temperature" }), {}, "the native setting is no change");
  assert.deepEqual(environmentChanges(place, { temperature: "sensor.elsewhere" }), {}, "never a source that is not commissioned");
  const change = { temperature: "sensor.den_presence_temperature" };
  assert.deepEqual(environmentChanges(place, change), { temperature_entity_id: "sensor.den_presence_temperature" });
  const changed = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace({ environment: change }) }).value, "environment-title");
  assert.match(changed, /data-action="save-environment" >Save selections<\/button>/);
  assert.match(changed, /<p class="role-status">not saved yet<\/p>/);
  const failed = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace({ environment: change, error: { card: "environment", code: "environment_invalid" } }) }).value, "environment-title");
  assert.match(failed, /role="alert" class="form-error" id="environment-feedback" tabindex="-1">Home Assistant did not accept that source for this Area\. Nothing was changed\./);
  assert.match(failed, /save-environment/, "the pending choice is kept");
  // None chosen yet (the native setting is not one of them): the household chooses.
  const unset = structuredClone(env);
  unset.purposes.temperature.selected = null;
  const prompt = section(renderPlaceFoundation(ready({ ...SETUP_DEN, environment: unset }), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(prompt, /data-combo="env:temperature" data-selected-label=""/);
  assert.match(prompt, /<p class="role-status warning">Needs attention: choose one\.<\/p>/);
});

test("Room Environment: a Merged Place and other categories use one source and choose none of several", () => {
  const merged = {
    mode: "merged",
    can_change: false,
    purposes: {
      temperature: { selected: null, count: 2, candidates: [source("sensor.kitchen_t", "Kitchen temperature"), source("sensor.dining_t", "Dining temperature", { value: "23" })] },
      humidity: { selected: source("sensor.kitchen_h", "Kitchen humidity", { value: "40", unit: "%" }), count: 1, candidates: [] },
    },
    others: { carbon_dioxide: { selected: "sensor.kitchen_co2", candidates: [source("sensor.kitchen_co2", "Kitchen CO2", { value: "600", unit: "ppm" })] } },
  };
  const card = section(renderPlaceFoundation(ready({ ...MERGED_PLACE, environment: merged }), { isAdmin: true, form: workspace({ areaId: "merged~1" }) }).value, "environment-title");
  assert.match(card, /<span>Temperature<\/span><\/dt><dd><span class="subject-meta">2 sources; none is chosen yet\.<\/span><ul class="references"><li>Kitchen temperature <span class="subject-meta">21\.5 °C<\/span><\/li><li>Dining temperature <span class="subject-meta">23 °C<\/span><\/li><\/ul><\/dd>/);
  assert.match(card, /<span>Humidity<\/span><\/dt><dd><span class="setup-value">Kitchen humidity<\/span> <span class="subject-meta">40 %<\/span><\/dd>/);
  assert.match(card, /<span>Carbon Dioxide \(CO₂\)<\/span><\/dt><dd><span class="setup-value">Kitchen CO2<\/span> <span class="subject-meta">600 ppm<\/span><\/dd>/);
  assert.match(card, /With several sources for a reading, the one you choose is saved for this Merged Place; each Area keeps its own settings\./);
  assert.ok(!card.includes("combobox") && !card.includes("save-environment"));
  assert.deepEqual(noneRemoved(card), []);
});

// --- Environmental Primary Authority (WP-12; DEC-13, DL-217) ----------------------------

const LUX_A = source("sensor.den_window_illuminance", "Den window illuminance", { value: "120", unit: "lx" });
const LUX_B = source("sensor.den_shelf_illuminance", "Den shelf illuminance", { value: "80", unit: "lx" });
const LUX_OFF = source("sensor.den_door_illuminance", "Den door illuminance", { available: false, value: "unavailable", unit: "lx" });
const recordedEnv = (illuminance, extra = {}) => ({ ...NATIVE_ENV, others: { illuminance, ...extra } });
const severalLux = { candidates: [{ ...LUX_A, settable: true }, { ...LUX_B, settable: true }, { ...LUX_OFF, settable: false }], count: 3, selected: null, recorded: false, commissioned: true };

test("Primary Authority: several sources offer an administrator one choice in Setup", () => {
  const place = { ...SETUP_DEN, environment: recordedEnv(severalLux) };
  const card = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /data-combo="env:illuminance" data-selected-label=""/);
  assert.match(card, /Needs attention: choose one\./);
  assert.deepEqual(authorityChanges(place, { illuminance: LUX_B.id }), { illuminance: LUX_B.id });
  assert.deepEqual(authorityChanges(place, { illuminance: LUX_OFF.id }), {}, "an unavailable source is never a new choice");
  assert.deepEqual(authorityChanges(place, { illuminance: "sensor.elsewhere" }), {}, "never a source that is not commissioned");
  assert.deepEqual(environmentChanges(place, { illuminance: LUX_B.id }), {}, "never a native Area change");
  const changed = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace({ environment: { illuminance: LUX_B.id } }) }).value, "environment-title");
  assert.match(changed, /data-action="save-environment" >Save selections<\/button>/);
  assert.match(changed, /data-combo="env:illuminance" data-selected-label="Den shelf illuminance"/);
});

test("Primary Authority: a recorded source is shown, kept, and choosing it again is no change", () => {
  const recorded = { ...severalLux, selected: LUX_A, recorded: true };
  const place = { ...SETUP_DEN, environment: recordedEnv(recorded) };
  assert.equal(environmentBaseline(place, "illuminance"), LUX_A.id);
  assert.equal(environmentBaseline(place, "temperature"), DEN_T.id, "Physical Temperature compares with the native setting");
  assert.deepEqual(authorityChanges(place, { illuminance: LUX_A.id }), {});
  const card = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /data-combo="env:illuminance" data-selected-label="Den window illuminance"/);
  assert.ok(!card.includes("save-environment"), "nothing to save");
  // A household user reads the source in use, with no selector.
  const user = section(renderPlaceFoundation(ready({ ...place, interaction: undefined, environment: { ...place.environment, can_change: false } }), { isAdmin: false, form: null }).value, "environment-title");
  assert.match(user, /<span class="setup-value">Den window illuminance<\/span> <span class="subject-meta">120 lx<\/span>/);
  assert.ok(!user.includes("combobox"));
});

test("Primary Authority: an unavailable or no longer commissioned source is kept and said so", () => {
  const unavailable = { ...severalLux, selected: LUX_OFF, recorded: true };
  const card = section(renderPlaceFoundation(ready({ ...SETUP_DEN, environment: recordedEnv(unavailable) }), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /data-selected-label="Den door illuminance"/);
  assert.ok(card.includes(STRINGS.places.unavailableTag), "reported unavailable");
  const stale = { candidates: [{ ...LUX_B, settable: true }], count: 1, selected: LUX_A, recorded: true, commissioned: false };
  const place = { ...SETUP_DEN, environment: recordedEnv(stale) };
  const admin = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(admin, /No longer in Devices &amp; Capabilities\. It stays the chosen source until you choose another\./);
  assert.match(admin, /data-combo="env:illuminance" data-selected-label="Den window illuminance"/, "a replacement can be chosen");
  assert.deepEqual(authorityChanges(place, { illuminance: LUX_B.id }), { illuminance: LUX_B.id });
  const overview = renderPlaceOverview(ready(place), { isAdmin: true, setupPath: "/htbw/places/den/setup", dirty: false }).value;
  assert.match(overview, /No longer in Devices &amp; Capabilities/);
  assert.ok(!overview.includes('data-combo="env:'), "no authority control on the Overview");
});

test("Primary Authority: a Merged Place chooses its Temperature among its Areas' sources", () => {
  const merged = {
    mode: "merged",
    can_change: true,
    purposes: {
      temperature: { selected: null, count: 2, recorded: false, commissioned: true, candidates: [{ ...source("sensor.kitchen_t", "Kitchen temperature"), settable: true }, { ...source("sensor.dining_t", "Dining temperature", { value: "23" }), settable: true }] },
      humidity: { selected: source("sensor.kitchen_h", "Kitchen humidity", { value: "40", unit: "%" }), count: 1, recorded: true, commissioned: true, candidates: [] },
    },
    others: {},
  };
  const place = { ...MERGED_PLACE, environment: merged };
  const card = section(renderPlaceFoundation(ready(place), { isAdmin: true, form: workspace({ areaId: "merged~1" }) }).value, "environment-title");
  assert.match(card, /data-combo="env:temperature" data-selected-label=""/);
  assert.ok(!card.includes("/config/areas/"), "no native Area link for a Merged Place");
  assert.deepEqual(authorityChanges(place, { temperature: "sensor.dining_t" }), { temperature: "sensor.dining_t" });
  assert.deepEqual(environmentChanges(place, { temperature: "sensor.dining_t" }), {}, "a Merged Place never writes a native Area setting");
  assert.equal(environmentBaseline(place, "humidity"), "sensor.kitchen_h");
});

test("Primary Authority: the air-Q mold-free index keeps its own meaning; the scales stay apart", () => {
  const mold = { candidates: [{ ...source("sensor.den_mold", "Den mold-free index", { value: "82", unit: "%" }), settable: true }], count: 1, selected: source("sensor.den_mold", "Den mold-free index", { value: "82", unit: "%" }), recorded: true, commissioned: true };
  const card = section(renderPlaceFoundation(ready({ ...SETUP_DEN, environment: { ...NATIVE_ENV, others: { airq_mold_index: mold } } }), { isAdmin: true, form: workspace() }).value, "environment-title");
  assert.match(card, /<span class="setup-value">Den mold-free index<\/span> <span class="subject-meta">82 %<\/span>/);
  assert.match(card, /Mold-free index from air-Q: higher is better, shown as air-Q reports it\./);
  assert.match(card, /mold-free index \(higher is better, such as air-Q&#39;s\) and Asset Intelligence&#39;s calculated mold risk \(higher is worse\) are different scales, kept separate and never combined\./);
  assert.ok(!card.includes("be recorded yet"), "what isn't built isn't mentioned (DL-276)");
  assert.ok(!card.includes("Categories awaiting a decision"));
});

// --- Room Environment native source icons (DL-177 Room Environment extension) ----------

// Each row's icon: the entity whose ha-state-icon it carries (null: bundled icon only).
const envRows = (card) =>
  [...card.matchAll(/<div class="setup-row"><dt>(.*?)<span>([^<]+)<\/span><\/dt>/gs)].map(([, icon, name]) => ({
    name,
    entity: icon.match(/<ha-state-icon data-entity-id="([^"]+)"><\/ha-state-icon>/)?.[1] ?? null,
    icons: icon.split("<ha-state-icon").length - 1,
    fallbacks: icon.split('class="entity-fallback"').length - 1,
    icon,
  }));
const envCard = (environment, form = workspace(), place = SETUP_DEN) =>
  section(renderPlaceFoundation(ready({ ...place, environment }), { isAdmin: true, form }).value, "environment-title");
const AIR = {
  mode: "native",
  can_change: true,
  purposes: {
    temperature: { selected: source("sensor.den_air_temperature", "Den air temperature"), count: 1, candidates: [{ ...source("sensor.den_air_temperature", "Den air temperature"), settable: true }], native: null },
    humidity: { selected: source("sensor.den_air_humidity", "Den air humidity", { value: "48", unit: "%" }), count: 1, candidates: [], native: null },
  },
  others: {
    carbon_dioxide: { selected: "sensor.den_air_co2", candidates: [source("sensor.den_air_co2", "Den air CO2", { value: "640", unit: "ppm" })] },
    noise: { selected: "sensor.den_air_noise", candidates: [source("sensor.den_air_noise", "Den air noise", { value: "38", unit: "dB" })] },
    pm25: { selected: "sensor.den_air_pm25", candidates: [source("sensor.den_air_pm25", "Den air PM2.5", { value: "4", unit: "µg/m³" })] },
  },
};

test("Room Environment: each row shows the native icon of its selected source, beside the bundled fallback", () => {
  const rows = envRows(envCard(AIR));
  assert.deepEqual(
    rows.map((r) => [r.name, r.entity]),
    [
      ["Temperature", "sensor.den_air_temperature"],
      ["Humidity", "sensor.den_air_humidity"],
      [STRINGS.capabilities.carbon_dioxide, "sensor.den_air_co2"],
      [STRINGS.capabilities.noise, "sensor.den_air_noise"],
      [STRINGS.capabilities.pm25, "sensor.den_air_pm25"],
    ],
  );
  for (const row of rows) {
    // One native icon and one fallback per row, sharing one cell: never two visible icons.
    assert.equal(row.icons, 1, row.name);
    assert.equal(row.fallbacks, 1, row.name);
    assert.ok(!/ icon=|stateobj|domain=/i.test(row.icon), "nothing about the icon itself is written");
  }
  // The fallback is the row's existing bundled icon, at the existing size.
  assert.ok(rows[0].icon.includes(`<span class="entity-fallback">${String(mdiIcon("thermometer", 20))}</span>`));
  assert.ok(rows[1].icon.includes(`<span class="entity-fallback">${String(mdiIcon("water-percent", 20))}</span>`));
  assert.ok(rows[2].icon.includes(`<span class="entity-fallback">${String(mdiIcon("molecule-co2", 20))}</span>`));
  assert.match(rows[0].icon, /--mdc-icon-size: 20px/);
  // Names, values and units are unchanged.
  const card = envCard(AIR);
  assert.match(card, /<span>Humidity<\/span><\/dt><dd><span class="setup-value">Den air humidity<\/span> <span class="subject-meta">48 %<\/span>/);
  assert.match(card, /<span class="setup-value">Den air PM2\.5<\/span> <span class="subject-meta">4 µg\/m³<\/span>/);
});

test("Room Environment: Home Assistant's own state objects reach each row's icon; none means the fallback", () => {
  const card = envCard(AIR);
  const ids = envRows(card).map((r) => r.entity);
  const states = {
    "sensor.den_air_temperature": { entity_id: "sensor.den_air_temperature", state: "21.5", attributes: { device_class: "temperature" } },
    "sensor.den_air_humidity": { entity_id: "sensor.den_air_humidity", state: "48", attributes: { device_class: "humidity" } },
    "sensor.den_air_co2": { entity_id: "sensor.den_air_co2", state: "unavailable", attributes: { device_class: "carbon_dioxide" } },
    "sensor.den_air_noise": { entity_id: "sensor.den_air_noise", state: "unknown", attributes: { icon: "mdi:ear-hearing" } },
    // sensor.den_air_pm25: no state object (removed or not loaded yet).
  };
  const wrappers = ids.map(() => new Set());
  const elements = ids.map((id, i) => ({ dataset: { entityId: id }, parentElement: { setAttribute: (n) => wrappers[i].add(n), removeAttribute: (n) => wrappers[i].delete(n) } }));
  assert.equal(hydrateEntityIcons({ querySelectorAll: () => elements }, states), 4);
  elements.forEach((element, i) => assert.equal(element.stateObj, states[ids[i]], ids[i]));
  assert.equal(elements[2].stateObj.state, "unavailable", "unavailable keeps its real state");
  assert.equal(elements[3].stateObj.attributes.icon, "mdi:ear-hearing", "an explicit icon stays for Home Assistant to prefer");
  assert.ok(!wrappers[4].has("data-native"), "no state object: the bundled icon stays");
  assert.ok(wrappers.slice(0, 4).every((w) => w.has("data-native")));
});

test("Room Environment: the icon follows the selected source; several with none chosen keep the bundled icon", () => {
  const presence = source("sensor.den_presence_temperature", "Den presence temperature", { value: "22.1" });
  const env = structuredClone(NATIVE_ENV);
  env.purposes.temperature.count = 2;
  env.purposes.temperature.candidates.push({ ...presence, settable: true });
  const icon = (card) => envRows(card).find((r) => r.name === "Temperature");
  // The native setting chosen: its icon.
  assert.equal(icon(envCard(env)).entity, "sensor.den_temperature");
  // A pending choice: the chosen source's icon, before it is saved.
  assert.equal(icon(envCard(env, workspace({ environment: { temperature: "sensor.den_presence_temperature" } }))).entity, "sensor.den_presence_temperature");
  // None chosen: the bundled thermometer only.
  const unset = structuredClone(env);
  unset.purposes.temperature.selected = null;
  const none = icon(envCard(unset));
  assert.equal(none.entity, null);
  assert.equal(none.icon, String(mdiIcon("thermometer", 20)));
  // The selector itself is unchanged: bundled icons, no ha-state-icon in its options.
  const selector = envCard(env).slice(envCard(env).indexOf('data-combo="env:temperature"'));
  assert.ok(!selector.slice(0, selector.indexOf("</div>")).includes("ha-state-icon"));
  // Not configured, and a Merged Place with several sources: bundled icons only.
  assert.equal(envRows(envCard(NATIVE_ENV)).find((r) => r.name === "Humidity").entity, null);
  const merged = { mode: "merged", can_change: false, purposes: { temperature: { selected: null, count: 2, candidates: [source("sensor.kitchen_t", "K"), source("sensor.dining_t", "D")] }, humidity: { selected: source("sensor.kitchen_h", "Kitchen humidity"), count: 1, candidates: [] } }, others: {} };
  const mergedRows = envRows(envCard(merged, workspace({ areaId: "merged~1" }), MERGED_PLACE));
  assert.deepEqual(mergedRows.map((r) => r.entity), [null, "sensor.kitchen_h"]);
  // A household user sees the source in use, so its icon too.
  const user = section(renderPlaceFoundation(ready({ ...SETUP_DEN, interaction: undefined, environment: { ...AIR, can_change: false } }), { isAdmin: false, form: null }).value, "environment-title");
  assert.equal(envRows(user)[0].entity, "sensor.den_air_temperature");
});

test("Room Environment icons add no listeners, timers, mappings or private icon access", () => {
  const places = readFileSync(new URL("../../custom_components/htbw/frontend/places.js", import.meta.url), "utf8");
  assert.ok(!/addEventListener|setTimeout|setInterval|whenDefined|customElements/.test(places));
  // One call site: the selected source's ID, with the existing bundled icon as fallback.
  assert.equal(places.match(/entityIcon\(/g).length, 1);
  // The Place Overview (WP-19) is outside the DL-177/DL-178 surfaces: it draws its own rows,
  // always with the bundled icon.
  assert.match(places, /return source\?\.id \? entityIcon\(\{ id: source\.id \}, 20, fallback\) : fallback;/);
  const overviewRow = places.slice(places.indexOf("function environmentOverviewRow"), places.indexOf("function environmentOverview("));
  assert.ok(overviewRow.includes("mdiIcon(purposeIcon(purpose), 20)") && !overviewRow.includes("sourceIcon"));
  // No second table of icons: the bundled ones are the resource selectors' own (DL-277).
  const purposeIcon = places.slice(places.indexOf("function purposeIcon"), places.indexOf("function sourceIcon"));
  assert.ok(purposeIcon.includes("return iconName(null, purpose);"));
});

test("Room Setup stays on screen while the Place refreshes after a save", () => {
  const refreshing = Object.freeze({ status: "loading", data: SETUP_DEN, error: null });
  const view = renderPlaceFoundation(refreshing, { isAdmin: true, form: workspace({ pending: "vocabulary" }) }).value;
  assert.match(view, /Room Setup/);
  assert.match(view, /id="interaction-title"/);
  assert.ok(!view.includes('class="loading"'), "the workspace never collapses to a spinner");
  const failed = Object.freeze({ status: "error", data: SETUP_DEN, error: { kind: "connection" } });
  const kept = renderPlaceFoundation(failed, { isAdmin: true, form: workspace() }).value;
  assert.match(kept, /Saved, but this page could not be refreshed\. <button type="button" class="button plain" data-action="reload-data">/);
  assert.match(kept, /id="vocabulary-title"/);
  // First load still shows loading; a deleted Place still says so.
  assert.match(renderPlaceFoundation(transition(INITIAL, { type: "load" }), { isAdmin: true, form: null }).value, /role="status"/);
});

test("an Area without a Room: administrators set it up in place; household users are told who can", () => {
  const attic = { ...SETUP_DEN, name: "Attic", room: null, current: storedSelections({}), vocabulary: [], interaction: { ...DEN.interaction, spoken_response_output: role("media") } };
  assert.equal(placeEditable(attic, true), true);
  const admin = renderPlaceFoundation(ready(attic), { isAdmin: true, form: workspace({ areaId: "attic" }) }).value;
  assert.match(admin, /No BehavesWell Setup Yet\.<\/p><p class="subject-meta">Saving Devices &amp; Capabilities makes this Place a BehavesWell Room\./);
  // Devices & Capabilities opens with Home Assistant's light-blue + Add vocabulary pill.
  assert.match(admin, /data-action="add-group" ><svg class="mdi"[^>]*>[\s\S]*?<\/svg><span>Add vocabulary<\/span><\/button>/);
  const user = renderPlaceFoundation(ready({ ...attic, interaction: undefined }), { isAdmin: false, form: null }).value;
  assert.match(user, /No BehavesWell Setup Yet\.<\/p><p class="subject-meta">An administrator can set it up\./);
  assert.ok(!user.includes('id="interaction-title"'));
  assert.equal(placeEditable({ ...attic, interaction: undefined }, false), false);
});

test("removed Areas and unreadable Rooms are reported, never edited", () => {
  const stale = renderPlaceFoundation(ready({ ...DEN, stale: true, area: null, interaction: undefined }), { isAdmin: true, form: null }).value;
  assert.match(stale, /no longer exists in Home Assistant\. Its BehavesWell Room configuration is kept/);
  assert.ok(!stale.includes("data-form=") && !stale.includes("save-"));
  assert.equal(placeEditable({ ...DEN, stale: true }, true), false);
  const unreadable = renderPlaceFoundation(ready({ ...DEN, room: { configured: true, readable: false, functions: null } }), { isAdmin: true, form: null }).value;
  assert.match(unreadable, /cannot be read\. It has not been changed/);
  const gone = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: "not_found" } });
  assert.match(renderPlaceFoundation(gone, { isAdmin: true, form: null }).value, /does not exist in Home Assistant[\s\S]*Back to Places/);
});

test("role candidates are the backend's commissioned projection; the card adds nothing", () => {
  // Membership and role eligibility are decided by the backend (test_families_are_governed…);
  // the card never adds a candidate from stored records or the draft vocabulary.
  assert.deepEqual(roleCandidates(DEN, "spoken_response_output").map((c) => c.id), ["media_player.den", "media_player.hall"]);
  assert.deepEqual(roleCandidates(OWNER_DEN, "physical_remote"), []);
  assert.deepEqual(roleCandidates({ current: DEN.current }, "spoken_response_output"), [], "stored records are never candidates");
  assert.equal(roleState({ current: DEN.current }, {}, "spoken_response_output").status, "not_configured");
});

test("selections include every field, so clearing a field clears it, and refuse unknown fields", () => {
  const selections = selectionsFrom([["spoken_response_output", "media_player.den"], ["spoken_response_output", "media_player.den"]]);
  assert.deepEqual(selections.spoken_response_output, ["media_player.den"]);
  assert.deepEqual(Object.keys(selections).sort(), [
    "interface", "music", "music_devices", "physical_remote", "physical_remote_devices", "spoken_response_output",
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
});

test("the API calls the BehavesWell commands; it never creates an Area itself", async () => {
  const calls = [];
  const hass = { callWS: async (message) => (calls.push(message), {}) };
  await listPlaces(hass);
  await getPlace(hass, "den");
  await saveRoom(hass, { exists: false, areaId: "sunroom", selections: {} });
  await saveRoom(hass, { exists: true, areaId: "den", selections: { interface: [] } });
  assert.deepEqual(calls, [
    { type: "htbw/places/list" },
    { type: "htbw/places/get", area_id: "den" },
    { type: "htbw/rooms/create", area_id: "sunroom", selections: {} },
    { type: "htbw/rooms/update", area_id: "den", selections: { interface: [] } },
  ]);
});

test("Place routes: breadcrumbs Places > Den, the Overview and Setup tabs, stable subject", () => {
  const context = { data: ready(DEN), form: null, addPlace: CLOSED, notice: null };
  const view = renderMain(parseRoute("/places/den"), ADMIN, context).value;
  assert.match(view, /<a href="\/htbw\/places" data-nav>Places<\/a><\/li><li><span aria-current="page">Den<\/span>/);
  assert.match(view, /id="main-heading" tabindex="-1">Den</);
  // The native pencil beside the Place name, for an administrator only.
  assert.match(view, /id="main-heading" tabindex="-1">Den<\/h1><button type="button" class="icon-button edit-place" data-action="edit-area" data-area-id="den"/);
  assert.ok(!renderMain(parseRoute("/places/den"), USER, context).value.includes("edit-place"));
  // Overview is the default tab, then Setup, each in Framework sections (DL-239).
  assert.match(view, /href="\/htbw\/places\/den\/overview" data-nav aria-current="page"/);
  assert.match(view, /href="\/htbw\/places\/den\/setup" data-nav >/);
  const withPerspective = renderMain(parseRoute("/places/den/setup"), ADMIN, context).value;
  assert.match(withPerspective, /data-nav>Den<\/a><\/li><li><span aria-current="page">Setup/);
  assert.ok(!withPerspective.includes("framework-tag"), "Setup no longer names a single responsibility");
  assert.match(withPerspective, /data-framework-section="foundation"/);
  // The earlier Foundation link opens the same Setup.
  const legacy = renderMain(parseRoute("/places/den/foundation"), ADMIN, context).value;
  assert.match(legacy, /<span aria-current="page">Setup/);
  assert.match(legacy, /class="setup-title">Room Setup</);
  // Only applicable perspectives: no stage is offered for a Place in this slice.
  assert.ok(!view.includes('/htbw/places/den/identity"'));
  assert.match(renderMain(parseRoute("/places/den/identity"), ADMIN, context).value, /Page not found/);
  assert.match(renderMain(parseRoute("/places/den/history"), ADMIN, context).value, /Page not found/);
  assert.equal(placePath("den", "foundation"), "/htbw/places/den/foundation");
});

test("the Places list renders through the main view for both roles", () => {
  const context = { data: LIST, form: null, addPlace: CLOSED, notice: null };
  assert.match(renderMain(parseRoute("/places"), ADMIN, context).value, /data-action="add-place"/);
  assert.ok(!renderMain(parseRoute("/places"), USER, context).value.includes('data-action="add-place"'));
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
  assert.match(two, /<button type="submit" class="button accent" >Create Merged Place<\/button>/);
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
  assert.match(confirm, /<button type="submit" class="button accent" >Unmerge<\/button>/);
  const loading = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge: { ...chosen, plan: transition(INITIAL, { type: "load" }) } }).value;
  assert.match(loading, /role="status">Loading…/);
  const done = renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, notice: { kind: "unmerged", name: "Great Room" } }).value;
  assert.match(done, /role="status">Great Room was dissolved\. Its Places are separate again\./);
});

test("Merge and Unmerge form actions use Home Assistant's button styling in every state (DL-172)", () => {
  // Owner-observed defect (#226, 2026-12-11): the Merge and Unmerge form buttons were
  // rectangular. Each form uses the Create/Update Area modal's pair (DL-173): accent
  // confirm, plain Cancel, both with .button's pill geometry.
  const list = (merge) => renderPlacesList(MERGED_LIST, { isAdmin: true, addPlace: CLOSED, merge }).value;
  const formOf = (merge) => list(merge).match(/<form class="inline-form merge-form" data-form="(?:merge|unmerge)"[\s\S]*?<\/form>/)[0];
  const actionsOf = (merge) => formOf(merge).match(/<div class="form-actions">([\s\S]*?)<\/div>/)[1];
  const buttons = (merge) => [...actionsOf(merge).matchAll(/<button type="(\w+)" class="([^"]*)"[^>]*?( disabled)?>([^<]*)<\/button>/g)].map((m) => ({ type: m[1], cls: m[2], disabled: Boolean(m[3]), label: m[4] }));
  const merging = { mode: "merge", selected: [], name: "", pending: false, error: null };
  const two = { ...merging, selected: ["hall", "pantry"], name: "Snug" };
  const open = { mode: "unmerge", selected: null, plan: null, destinations: {}, pending: false, error: null };
  const placed = { ...open, selected: "merged~1", plan: ready(PLAN), destinations: { "g|climate|climate.hall|hvac": "all" } };
  const failed = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: "home_assistant_error" } });
  const cancel = (disabled = false) => ({ type: "button", cls: "button plain", disabled, label: "Cancel" });
  const cases = [
    ["merge: initial", merging, [cancel()]],
    ["merge: one Area (too few)", { ...merging, selected: ["hall"] }, [cancel()]],
    ["merge: too few submitted", { ...merging, selected: ["hall"], error: "too_few" }, [cancel()]],
    ["merge: valid selection", two, [{ type: "submit", cls: "button accent", disabled: false, label: "Create Merged Place" }, cancel()]],
    ["merge: name missing", { ...two, name: "", error: "name" }, [{ type: "submit", cls: "button accent", disabled: false, label: "Create Merged Place" }, cancel()]],
    ["merge: creating", { ...two, pending: true }, [{ type: "submit", cls: "button accent", disabled: true, label: "Creating…" }, cancel(true)]],
    ["merge: failure", { ...two, error: "floor_mismatch" }, [{ type: "submit", cls: "button accent", disabled: false, label: "Create Merged Place" }, cancel()]],
    ["unmerge: initial", open, [cancel()]],
    ["unmerge: loading the plan", { ...open, selected: "merged~1", plan: transition(INITIAL, { type: "load" }) }, [cancel()]],
    ["unmerge: plan failed", { ...open, selected: "merged~1", plan: failed }, [cancel()]],
    ["unmerge: destinations unresolved", { ...placed, destinations: {} }, [cancel()]],
    ["unmerge: ready", placed, [{ type: "submit", cls: "button accent", disabled: false, label: "Unmerge" }, cancel()]],
    ["unmerge: unmerging", { ...placed, pending: true }, [{ type: "submit", cls: "button accent", disabled: true, label: "Unmerging…" }, cancel(true)]],
    ["unmerge: failure", { ...placed, error: "home_assistant_error" }, [{ type: "submit", cls: "button accent", disabled: false, label: "Unmerge" }, cancel()]],
  ];
  for (const [name, merge, expected] of cases) {
    assert.ok(!/class="(action|secondary|retry)"/.test(formOf(merge)), `${name}: no rectangular legacy button`);
    assert.deepEqual(buttons(merge), expected, name);
  }
  // Cancel keeps its action; validation and eligibility are unchanged.
  assert.match(actionsOf(merging), /data-action="cancel-merge"/);
  assert.match(formOf({ ...two, name: "", error: "name" }), /role="alert" class="form-error">Enter a name for the Merged Place\./);
  assert.match(formOf({ ...placed, error: "home_assistant_error" }), /role="alert" class="form-error">/);

  // The rendered shape comes from the cascade, so check it, not only the class names.
  const css = readFileSync(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url), "utf8").replace(/\r\n/g, "\n");
  const modal = readFileSync(new URL("../../custom_components/htbw/frontend/area-dialog-view.js", import.meta.url), "utf8").replace(/\r\n/g, "\n");
  const rule = (source, selector) => {
    const start = source.indexOf(`\n${selector} {`);
    return start < 0 ? null : source.slice(start + selector.length + 3, source.indexOf("}", start));
  };
  const declarations = (body) => Object.fromEntries(body.split(";").map((d) => d.trim()).filter(Boolean).map((d) => [d.slice(0, d.indexOf(":")).trim(), d.slice(d.indexOf(":") + 1).trim()]));
  // No rule gives a button a 4px radius: the legacy rectangular rule is gone (review §158).
  const radii = [...css.matchAll(/\n([^\n{}]+) \{[^}]*border-radius: 4px/g)].map((m) => m[1]);
  assert.deepEqual(radii.filter((s) => /button|\.action|\.secondary|\.retry/.test(s)), []);
  // No rule reaches a form button through the form or its action row.
  assert.ok(!/(?:\.form-actions|\.merge-form|\.inline-form)[^{]*button[^{]*\{/.test(css), "no form-scoped button rule");
  // Same shape, height, padding and type as the accepted Area modal's buttons.
  const panelButton = declarations(rule(css, ".button"));
  const modalButton = declarations(rule(modal, ".button"));
  assert.equal(panelButton["border-radius"], "var(--ha-border-radius-pill, 9999px)");
  assert.equal(panelButton["border-radius"], modalButton["border-radius"]);
  assert.equal(panelButton["min-height"], modalButton["min-height"]);
  assert.equal(panelButton["font-size"], modalButton["font-size"]);
  assert.equal(panelButton["font-weight"], modalButton["font-weight"]);
  assert.equal(panelButton.padding, "0 var(--ha-space-4, 16px)");
  assert.equal(modalButton.padding, "0 16px");
  // Accent and plain change only colour; hover and focus follow the modal; a
  // disabled one stays readable (DL-272).
  for (const selector of [".button.accent", ".button.plain"]) {
    assert.ok(!/radius|height|padding|font/.test(rule(css, selector)), `${selector} keeps .button geometry`);
  }
  assert.equal(rule(css, ".button.plain:hover:not(:disabled)"), rule(modal, ".button.plain:hover:not(:disabled)"));
  assert.equal(rule(css, ".button.accent:hover:not(:disabled)"), rule(modal, ".button.accent:hover:not(:disabled)"));
  assert.match(rule(css, ".button:disabled"), /color: var\(--secondary-text-color\);/);
  assert.match(css, /\.button\.plain:disabled, \.button\.outlined:disabled \{ background: none; \}/);
  assert.match(css, /\.button:focus-visible, \.icon-button:focus-visible \{\n {2}outline: 2px solid var\(--ha-color-focus, var\(--primary-color\)\);/);
  // Light, dark and custom themes: colours come only from theme variables.
  for (const selector of [".button.accent", ".button.plain", ".button.plain:hover:not(:disabled)"]) {
    assert.ok(!/#[0-9a-f]{3,6}\b(?![^(]*\))/i.test(rule(css, selector).replace(/var\([^;]*\)/g, "")), `${selector}: theme variables only`);
  }
  // Narrow screens: the action row wraps and the buttons keep their own size.
  assert.equal(rule(css, ".form-actions"), " display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; ");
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
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: null }).value;
  assert.match(view, /Merged Place · Ground<\/p><ul class="references member-list"><li>Kitchen<\/li><li>Dining<\/li><\/ul>/);
  assert.match(view, /The merged Areas are now on different Floors in Home Assistant\./);
  assert.match(view, /Vocabulary: 3 · Devices\/Entities: 5/);
  assert.match(view, /<dt>Lights <span class="subject-meta">Lighting<\/span><\/dt><dd><ul class="references"><li>Kitchen ceiling<\/li>/);
  assert.match(view, /<li>climate\.gone \(missing\)<\/li>/);
  // A household user sees counts, never names or devices.
  const user = renderPlaceFoundation(ready({ ...MERGED_PLACE, vocabulary: undefined, function_names: undefined, interaction: undefined, room: { ...DEN.room, references: undefined } }), { isAdmin: false, form: null }).value;
  assert.match(user, /Vocabulary: 3 · Devices\/Entities: 5/);
  assert.ok(!user.includes('id="vocabulary-title"') && !user.includes("light.kitchen"));
  // A member Area is set up through its Merged Place.
  const member = renderPlaceFoundation(ready({ ...DEN, merged: { merged_id: "merged~1", name: "Great Room" } }), { isAdmin: true, form: null }).value;
  assert.match(member, /part of the Merged Place Great Room\. Set it up there\.[\s\S]*href="\/htbw\/places\/merged~1" data-nav>Open Great Room/);
  assert.ok(!member.includes("data-form="));
  assert.equal(placeEditable({ ...DEN, merged: { merged_id: "merged~1", name: "Great Room" } }, true), false);
});

test("the Merged Place workspace: its own rename, and the union scope note", () => {
  const form = { ...WORKSPACE, areaId: "merged~1" };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form }).value;
  assert.match(view, /<form class="inline-form merged-name" data-form="merged-name" novalidate><div class="field-row"><label for="merged-name">Name of this Merged Place<\/label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="Great Room"/);
  assert.match(view, /Items in a merged Area are saved with that Area, so unmerging keeps them there\./);
  // Household function names are kept in storage but are not Room Interaction fields.
  assert.ok(!view.includes("data-name="));
  const failed = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, error: { card: "name", code: "name_taken" } } }).value;
  assert.match(failed, /id="name-feedback" tabindex="-1">Another Merged Place already has this name/);
});

// --- Vocabulary (DL-163) ------------------------------------------------------------

test("vocabulary editor: global capability, what you call this, devices, and a selector-scoped Show all", () => {
  const form = { ...WORKSPACE, areaId: "merged~1" };
  const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form, notice: null }).value;
  assert.match(view, /<div class="room-form setup-card">\n<section class="vocabulary" aria-labelledby="vocabulary-title"><h3 id="vocabulary-title">Devices &amp; Capabilities<\/h3>/);
  // Each vocabulary card is its own form (DL-172), read in the Owner's order: Capability,
  // then what the household calls it.
  assert.match(view, /<form class="group" data-form="group" data-group="0" novalidate aria-labelledby="group-title-0"><h4 class="group-title banner" id="group-title-0"><span>Lights<\/span><span class="banner-meta">Lighting<\/span><\/h4>\n<div class="field-row"><label for="group-capability-0">Capability<\/label><select[\s\S]*?<\/select><\/div>\n<div class="field-row"><label for="group-name-0">What do you call this\?<\/label><input id="group-name-0" type="text" autocomplete="off" data-group-name="0" value="Lights"/);
  // The Capability dropdown is global (Owner decisions B and C, DL-170): Climate's only
  // thermostat is outside the merged Areas, yet it is offered, and there is no Show all
  // beside the dropdown. Weather has nothing anywhere: never offered.
  assert.match(view, /<select id="group-capability-0" data-group-capability="0" ><option value="">Choose…<\/option><option value="climate" >Climate \(HVAC\)<\/option><option value="lighting" selected>Lighting<\/option><\/select><\/div>/);
  assert.ok(!view.includes('data-show-all="cap:'));
  assert.ok(!view.includes('value="weather"'));
  // Home Assistant's card footer: red Delete, then Save; unchanged, so Save is gray and disabled.
  assert.match(view, /<div class="card-footer"><button type="button" class="button plain danger" data-action="remove-group" data-group="0" aria-label="Delete vocabulary Lights" >Delete<\/button><button type="submit" class="button accent" data-save-group="0" disabled>Save<\/button><\/div>\n<\/form>/);
  assert.match(view, /<p class="field-kind">Assigned devices\/entities<\/p>/);
  // The in-area light is assigned, shown as Home Assistant's picker: icon, name, a gray X
  // to clear it, and the drop-down arrow to replace it. Nothing else here: Show all. The
  // icon is the entity's own Home Assistant icon (DL-177), the bundled one its fallback.
  assert.match(view, /<li class="assigned-row"><div class="combo combo-single combo-picker" data-combo="gr:0:0" data-selected-label="Kitchen ceiling">\n<span class="combo-field picker-field"><span class="entity-icon" style="--mdc-icon-size: 24px; width: 24px; height: 24px" aria-hidden="true"><ha-state-icon data-entity-id="light\.kitchen"><\/ha-state-icon><span class="entity-fallback"><svg class="mdi"[^>]*><path fill="currentColor" d="M12,2A7[^"]*"><\/path><\/svg><\/span><\/span><span class="picker-text"><input type="text" role="combobox"[^>]*aria-label="Replace Kitchen ceiling"[^>]*value="Kitchen ceiling" ><\/span><button type="button" class="icon-button picker-clear" data-action="remove-group-target" data-group="0" data-index="0" aria-label="Clear Kitchen ceiling" ><svg class="mdi"[^>]*><path fill="currentColor" d="M19,6\.41[^"]*"><\/path><\/svg><\/button><button type="button" class="icon-button picker-open" data-action="open-combo" data-combo-key="gr:0:0" tabindex="-1" aria-label="Replace Kitchen ceiling" ><svg class="mdi"[^>]*><path fill="currentColor" d="M7,10L12,15L17,10H7Z"><\/path><\/svg><\/button><\/span>/);
  assert.match(view, /Nothing else with this capability here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:0"/);
  // A missing assignment stays visible and marked; it is never silently removed.
  assert.match(view, /data-selected-label="climate\.gone">[\s\S]*?<span class="picker-context">missing<\/span>/);
  // The Hall thermostat is outside the merged Areas: only that selector's Show all offers it.
  assert.match(view, /here\. Turn on Show all to list others\.<\/p><label class="show-all"><input type="checkbox" data-show-all="group:1"/);
  assert.match(view, /<button type="button" class="button filled pill-add" data-action="add-group" ><svg class="mdi"[^>]*><path fill="currentColor" d="M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z"><\/path><\/svg><span>Add vocabulary<\/span><\/button>/);
  assert.match(view, /General questions to AI follow the Person, not the Room, so AI isn&#39;t chosen here/);

  const all = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, showAll: { "group:0": true } }, notice: null }).value;
  // The only other light is unavailable: Show all widens the Area scope, but an
  // unavailable resource is never offered as a new choice (Owner decision, #226).
  assert.match(all, /aria-label="Replace Kitchen ceiling" ><svg[\s\S]*?<\/button><\/span>\n<ul class="combo-list"[\s\S]*?<\/ul>\n<\/div><\/li><\/ul><div class="pick-row"><p class="subject-meta">Nothing else with this capability\.<\/p>/);
  assert.ok(!all.includes('value="light.hall"'));

  const weather = renderPlaceFoundation(ready(MERGED_PLACE), {
    isAdmin: true, form: { ...form, groups: [{ name: "Weather", capability: "weather", targets: [] }] }, notice: null,
  }).value;
  assert.match(weather, /No compatible source is configured in Home Assistant\./);
  const blank = renderPlaceFoundation(ready(MERGED_PLACE), {
    isAdmin: true, form: { ...form, groups: [{ name: "", capability: "", targets: [] }], error: { card: "vocabulary", code: "group:name:1" } }, notice: null,
  }).value;
  assert.match(blank, /<h4 class="group-title banner" id="group-title-0"><span>New vocabulary<\/span><\/h4>/);
  assert.match(blank, /Choose a capability to list its devices and entities\./);
  assert.match(blank, /role="alert" class="form-error" id="vocabulary-feedback" tabindex="-1">Vocabulary 1: enter what you call it\./);
});

test("vocabulary helpers: start from saved, edit without mutation, refuse empty groups", () => {
  const groups = startGroups(MERGED_PLACE);
  assert.deepEqual(groups, [
    { name: "Lights", capability: "lighting", targets: ["light.kitchen"], labels: [], saved: "lighting|lights" },
    { name: "HVAC", capability: "climate", targets: ["climate.gone"], labels: [], saved: "climate|hvac" },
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
  // The saved identity is kept, so Remove Vocabulary still targets the saved group.
  assert.deepEqual(setGroupCapability(groups, 0, "climate")[0], { name: "Lights", capability: "climate", targets: [], labels: [], saved: "lighting|lights" });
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

test("capability choices are global: every available resource anywhere, never Area-scoped", () => {
  const blank = { name: "", capability: "", targets: [], labels: [] };
  // News has nothing in this Place's scope, yet it is offered (Owner decision B, DL-170).
  // Listed alphabetically by shown name, not by registry order.
  assert.deepEqual(capabilityChoices(DISCOVERY, blank), ["lighting", "media", "news", "weather"]);
  // A capability whose only resources are unavailable is not offered as a new choice...
  const dark = { capability_ids: ["lighting", "media"], capabilities: { lighting: [{ id: "light.a", in_scope: true, available: false }], media: [] } };
  assert.deepEqual(capabilityChoices(dark, blank), []);
  // ...but a group's own capability always is.
  assert.deepEqual(capabilityChoices(dark, { ...blank, capability: "lighting" }), ["lighting"]);
});

test("BW-REQ-2380, BW-REQ-2384: derived capabilities carry Home Assistant's names; a saved group of a capability no longer a Room's is kept, inactive", () => {
  const place = {
    capability_ids: ["lighting", "sensor.wind_speed", "button"],
    capability_names: { "sensor.wind_speed": "Wind speed", button: "Button" },
    capabilities: {
      lighting: [{ id: "light.a", in_scope: true, available: true }],
      "sensor.wind_speed": [{ id: "sensor.wind", in_scope: false, available: true }],
      button: [{ id: "button.chime", in_scope: true, available: true }],
    },
  };
  const blank = { name: "", capability: "", targets: [], labels: [] };
  assert.deepEqual(capabilityChoices(place, blank), ["button", "lighting", "sensor.wind_speed"]);
  assert.equal(capabilityLabel("sensor.wind_speed", place), "Wind speed");
  assert.equal(capabilityLabel("lighting", place), "Lighting");
  // Weather follows the Person now (DL-242): a Room's saved Weather group is kept and still
  // shows its capability, marked as no longer used by the Room.
  const weather = { ...blank, name: "Forecast", capability: "weather" };
  assert.equal(capabilityRetired(place, weather), true);
  assert.equal(capabilityRetired(place, { ...blank, capability: "lighting" }), false);
  assert.ok(capabilityChoices(place, weather).includes("weather"));
});

test("the Capability list is alphabetical by shown name; Choose... first; selection and identifiers kept", () => {
  const ids = ["pm10", "temperature", "airq_mold_index", "pm25", "assets", "pm1", "carbon_dioxide", "voc"];
  const place = {
    ...DEN,
    capability_ids: ids,
    capabilities: Object.fromEntries(ids.map((id) => [id, [{ id: `sensor.${id}`, in_scope: true, available: true }]])),
  };
  const group = { name: "Air", capability: "pm25", targets: [], labels: [] };
  // Case-insensitive ("air-Q" sorts with "Assets") and numeric (PM1, PM2.5, PM10).
  assert.deepEqual(capabilityChoices(place, group), ["airq_mold_index", "assets", "carbon_dioxide", "pm1", "pm25", "pm10", "temperature", "voc"]);
  const form = { areaId: DEN.area_id, pending: false, error: null, showAll: {}, groups: [group] };
  const view = renderPlaceFoundation(ready(place), { isAdmin: true, form, notice: null }).value;
  const select = view.match(/<select id="group-capability-0"[\s\S]*?<\/select>/)[0];
  const values = [...select.matchAll(/<option value="([^"]*)"/g)].map((m) => m[1]);
  assert.deepEqual(values, ["", "airq_mold_index", "assets", "carbon_dioxide", "pm1", "pm25", "pm10", "temperature", "voc"]);
  assert.match(select, /<option value="pm25" selected>PM2\.5<\/option>/);
});

// --- Vocabulary cards: Home Assistant Save/Delete conventions (DL-172) -------------------

const SAVED_PLACE = {
  ...DEN,
  vocabulary: [
    { name: "Lamps", capability: "lighting", targets: [{ id: "light.den_lamp", label: "Den lamp", exists: true, available: true }] },
    { name: "Speakers", capability: "media", targets: [{ id: "media_player.den", label: "Den TV", exists: true, available: true }] },
  ],
};

test("card dirty state counts persisted fields only; filters and Show all never do", () => {
  const groups = startGroups(SAVED_PLACE);
  assert.equal(groupDirty(SAVED_PLACE, groups[0]), false);
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], labels: ["lamps"] }), false, "Label filter is discovery only");
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], name: "Lamps " }), false, "surrounding spaces are not a change");
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], name: "Lights" }), true);
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], capability: "media", targets: [] }), true);
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], targets: [] }), true);
  assert.equal(groupDirty(SAVED_PLACE, { ...groups[0], targets: ["light.den_plug"] }), true);
  // An unchanged existing card: Save stays disabled.
  assert.equal(groupSaveReady(SAVED_PLACE, groups, 0), false);
  // A valid change enables it; an invalid one does not (cleared to nothing: use Delete).
  assert.equal(groupSaveReady(SAVED_PLACE, [{ ...groups[0], targets: ["light.den_lamp", "light.den_plug"] }, groups[1]], 0), true);
  assert.equal(groupSaveReady(SAVED_PLACE, [{ ...groups[0], targets: [] }, groups[1]], 0), false);
  assert.equal(cardProblem(SAVED_PLACE, [{ ...groups[0], targets: [] }], 0), "targets");
});

test("a new card stays disabled until it has a name, a capability and a resource", () => {
  const groups = addGroup(startGroups(SAVED_PLACE));
  const at = groups.length - 1;
  const step = (change) => groups.map((g, i) => (i === at ? { ...g, ...change } : g));
  assert.equal(groupSaveReady(SAVED_PLACE, groups, at), false, "empty and untouched");
  assert.equal(cardProblem(SAVED_PLACE, step({ capability: "lighting" }), at), "name");
  assert.equal(groupSaveReady(SAVED_PLACE, step({ name: "Desk", capability: "lighting" }), at), false);
  assert.equal(groupSaveReady(SAVED_PLACE, step({ name: "Desk", capability: "lighting", targets: ["light.den_plug"] }), at), true);
  // A name another saved vocabulary here already uses is refused before sending.
  const taken = step({ name: " lamps ", capability: "lighting", targets: ["light.den_plug"] });
  assert.equal(cardProblem(SAVED_PLACE, taken, at), "duplicate");
  assert.equal(groupSaveReady(SAVED_PLACE, taken, at), false);
  // Renaming a card to its own saved name is not a duplicate.
  assert.equal(cardProblem(SAVED_PLACE, startGroups(SAVED_PLACE), 0), null);
});

test("saving one card sends only its change; other cards keep their unsaved edits", () => {
  const groups = startGroups(SAVED_PLACE);
  const edited = [{ ...groups[0], targets: ["light.den_lamp", "light.den_plug"] }, { ...groups[1], name: "TV (unsaved)" }];
  // Card 0 replaces its saved group in place; card 1's unsaved rename is not sent.
  assert.deepEqual(vocabularyPayload(vocabularyWith(SAVED_PLACE, edited[0])), [
    { name: "Lamps", capability: "lighting", entity_ids: ["light.den_lamp", "light.den_plug"] },
    { name: "Speakers", capability: "media", entity_ids: ["media_player.den"] },
  ]);
  // A new card is added after the saved ones.
  const fresh = { name: "Desk", capability: "lighting", targets: ["light.den_strip"], labels: [] };
  assert.deepEqual(vocabularyPayload(vocabularyWith(SAVED_PLACE, fresh)).map((g) => g.name), ["Lamps", "Speakers", "Desk"]);
  // After card 0 saves, card 1's edit is still there.
  const stored = { ...SAVED_PLACE, vocabulary: [{ ...SAVED_PLACE.vocabulary[0], targets: [{ id: "light.den_lamp" }, { id: "light.den_plug" }] }, SAVED_PLACE.vocabulary[1]] };
  const after = afterGroupSaved(stored, edited, 0);
  assert.equal(after[1].name, "TV (unsaved)");
  assert.equal(groupDirty(stored, after[0]), false, "the saved card is its own new baseline");
  // With nothing left unsaved, the draft starts again from what is stored.
  assert.equal(afterGroupSaved(stored, [edited[0], groups[1]], 0), null);
});

test("resources show their Device and Area, as Home Assistant's pickers do", () => {
  const lamp = { id: "light.den_lamp", kind: "entity", domain: "light", label: "Den lamp", in_scope: true, exists: true, available: true, labels: [], device_name: "Lamp plug", area_name: "Den" };
  assert.equal(resourceContext(lamp), "Lamp plug · Den");
  assert.equal(resourceContext({ ...lamp, device_name: "Den lamp" }), "Den", "a device named like the resource is not repeated");
  assert.equal(resourceContext({ ...lamp, available: false }), "unavailable · Lamp plug · Den");
  assert.equal(resourceContext({ id: "light.gone", label: "light.gone", exists: false }), "missing");
  const place = { ...DISCOVERY, capabilities: { ...DISCOVERY.capabilities, lighting: [lamp] } };
  const options = targetOptions(place, [{ name: "L", capability: "lighting", targets: [], labels: [] }], 0, false);
  assert.equal(options[0].secondary, "Lamp plug · Den");
});

test("leaving Room Setup with unsaved input is detected; saved state is not", () => {
  const form = workspace();
  assert.equal(workspaceDirty(SAVED_PLACE, form), false);
  assert.equal(workspaceDirty(SAVED_PLACE, { ...form, groups: startGroups(SAVED_PLACE) }), false, "an untouched draft");
  assert.equal(workspaceDirty(SAVED_PLACE, { ...form, groups: [{ ...startGroups(SAVED_PLACE)[0], labels: ["lamps"] }] }), false, "filters only");
  assert.equal(workspaceDirty(SAVED_PLACE, { ...form, groups: [{ ...startGroups(SAVED_PLACE)[0], name: "Lights" }] }), true);
  assert.equal(workspaceDirty(SAVED_PLACE, { ...form, environment: { temperature: "sensor.x" } }), true);
  assert.equal(workspaceDirty(SAVED_PLACE, { ...form, defaults: { voice_input: { field: "voice_input", id: "x" } } }), true);
  assert.equal(workspaceDirty(SAVED_PLACE, null), false);
});

// --- Remove Vocabulary (DL-171 G, H) ----------------------------------------------------

test("Remove Vocabulary targets the saved group and writes the saved vocabulary without it", () => {
  const groups = startGroups(OWNER_DEN);
  assert.deepEqual(groups.map((g) => g.saved), ["voice_assistant|assistant", "media|speaker", "interface|tablet"]);
  assert.equal(savedKey(OWNER_DEN.vocabulary[1]), "media|speaker");
  // Renaming in the draft keeps the saved identity, so the right group is removed.
  const renamed = setGroupName(groups, 1, "Office speaker");
  assert.equal(renamed[1].saved, "media|speaker");
  const rest = vocabularyWithout(OWNER_DEN, renamed[1].saved);
  assert.deepEqual(vocabularyPayload(rest, OWNER_DEN.capability_kinds), [
    { name: "Assistant", capability: "voice_assistant", entity_ids: ["assist_satellite.dev_voice"] },
    { name: "Tablet", capability: "interface", device_ids: ["dev-ipad"] },
  ], "built from what is saved: unsaved draft edits are not written");
  assert.deepEqual(vocabularyPayload(vocabularyWithout({ vocabulary: [OWNER_DEN.vocabulary[0]] }, "voice_assistant|assistant")), [], "the last group can be removed");
  // A draft group never saved has no saved identity: it is only dropped from the draft.
  assert.equal(addGroup(groups).at(-1).saved, undefined);
  // No adoption or removal-block controls remain in the card.
  const view = renderVocabularyEditor(OWNER_DEN, { showAll: {} }, groups, "").value;
  assert.deepEqual(noneRemoved(view), []);
  assert.equal(view.split('data-action="remove-group"').length - 1, 3, "every saved group can be removed");
  assert.equal(describeWriteError({ code: "vocabulary_in_use" }), "unknown", "the removal block is gone");
  assert.equal(STRINGS.places.vocabularyRemoved("Speaker"), "Speaker was removed.");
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
  assert.match(view, /data-selected-label="Desk lamp">[\s\S]*?<span class="picker-context">unavailable<\/span>/);
  assert.match(view, /data-selected-label="Den Sonos Loudness">[\s\S]*?<span class="picker-context">needs attention: no longer eligible<\/span>/);
  // Replacing a row offers the eligible, available choices plus the row's own value; the
  // other assigned row is never offered (existing assignment exclusion).
  const replace = view.match(/<div class="combo combo-single combo-picker" data-combo="gr:0:0"[\s\S]*?<\/ul>\n<\/div>/)[0];
  assert.deepEqual([...replace.matchAll(/data-value="([^"]+)"/g)].map((m) => m[1]), ["light.den_lamp", "light.den_plug", "light.den_strip", "light.den_desk"]);
  assert.match(replace, /data-value="light\.den_desk"[^>]*aria-selected|aria-selected="true" data-combo-option="gr:0:0" data-value="light\.den_desk"/);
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
  assert.match(view, /data-selected-label="Lamp plug">[\s\S]*?<span class="picker-context">on\/off only<\/span>/);
  assert.match(view, /Some of these turn only on and off\. Asked for a level, they turn on \(or off at 0%\); dimmable lights take the level\./);
  // A new, complete card is a valid unsaved change: Save is blue and enabled.
  assert.match(view, /<button type="submit" class="button accent" data-save-group="0" >Save<\/button>/);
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

test("the last legacy buttons use Home Assistant's button styling in every state (DL-172, review §158)", () => {
  // Owner-authorized 2026-12-11: Save selections accent, Rename outlined, the refresh
  // Retry plain, and both load-error Retry buttons accent. Labels, actions, disabled and
  // saving states are unchanged. The legacy rectangular rule is gone.
  const buttons = (markup) => [...String(markup).matchAll(/<button type="(\w+)" class="([^"]*)"( data-action="([^"]*)")?[^>]*?( disabled)?>([^<]*)<\/button>/g)]
    .map((m) => ({ type: m[1], cls: m[2], action: m[4] ?? null, disabled: Boolean(m[5]), label: m[6] }));
  const legacy = /class="(action|secondary|retry)"/;
  const chosen = { spoken_response_output: { field: "spoken_response_output", id: "media_player.hall" } };
  const interaction = (form) => section(renderPlaceFoundation(ready(DEN), { isAdmin: true, form: workspace(form) }).value, "interaction-title");
  const save = (form) => buttons(interaction(form)).filter((b) => b.action === "save-interaction");
  // Save selections: hidden until a change; enabled; disabled while any card saves; "Saving…"; kept after a failure.
  assert.deepEqual(save({}), []);
  assert.deepEqual(save({ defaults: chosen }), [{ type: "button", cls: "button accent", action: "save-interaction", disabled: false, label: "Save selections" }]);
  assert.deepEqual(save({ defaults: chosen, pending: "interaction" }), [{ type: "button", cls: "button accent", action: "save-interaction", disabled: true, label: "Saving…" }]);
  assert.deepEqual(save({ defaults: chosen, pending: "vocabulary" }), [{ type: "button", cls: "button accent", action: "save-interaction", disabled: true, label: "Save selections" }]);
  assert.deepEqual(save({ defaults: chosen, error: { card: "interaction", code: "home_assistant_error" } }), [{ type: "button", cls: "button accent", action: "save-interaction", disabled: false, label: "Save selections" }]);
  // Room Environment uses the same Save selections.
  const env = structuredClone(NATIVE_ENV);
  env.purposes.temperature.count = 2;
  env.purposes.temperature.candidates.push({ ...source("sensor.den_presence_temperature", "Den presence temperature"), settable: true });
  const environment = section(renderPlaceFoundation(ready({ ...SETUP_DEN, environment: env }), { isAdmin: true, form: workspace({ environment: { temperature: "sensor.den_presence_temperature" } }) }).value, "environment-title");
  assert.deepEqual(buttons(environment).filter((b) => b.action === "save-environment").map((b) => b.cls), ["button accent"]);
  // Rename: outlined when clean (Owner, 2026-12-11); DL-223 clause 7 (BW-REQ-2280) makes it
  // blue while the name differs from the saved name, while saving and after a failed save.
  // Label, validation and its message unchanged.
  const form = { ...WORKSPACE, areaId: "merged~1" };
  const rename = (extra) => {
    const view = renderPlaceFoundation(ready(MERGED_PLACE), { isAdmin: true, form: { ...form, ...extra } }).value;
    return { view, button: buttons(view.match(/<form class="inline-form merged-name"[\s\S]*?<\/form>/)[0]).filter((b) => b.type === "submit") };
  };
  assert.deepEqual(rename({}).button, [{ type: "submit", cls: "button outlined", action: null, disabled: false, label: "Rename" }]);
  assert.deepEqual(rename({ name: "Family Room" }).button, [{ type: "submit", cls: "button accent", action: null, disabled: false, label: "Rename" }]);
  assert.deepEqual(rename({ name: "Great Room " }).button.map((b) => b.cls), ["button outlined"], "the saved name again: clean");
  assert.match(rename({ name: "Family Room", pending: "name" }).view, /<button type="submit" class="button accent" data-rename disabled aria-busy="true">Saving…<\/button>/);
  const refused = rename({ name: "Family Room", error: { card: "name", code: "name_taken" } });
  assert.deepEqual(refused.button.map((b) => b.cls), ["button accent"], "a failed save stays blue with the name kept");
  assert.match(refused.view, /data-merged-name value="Family Room"/);
  assert.match(refused.view, /id="name-feedback" tabindex="-1">Another Merged Place already has this name/);
  // The refresh Retry: plain, inside the alert, same action.
  const kept = renderPlaceFoundation(Object.freeze({ status: "error", data: SETUP_DEN, error: { kind: "connection" } }), { isAdmin: true, form: workspace() }).value;
  const alert = kept.match(/<p class="notice warning-box" role="alert">[\s\S]*?<\/p>/)[0];
  assert.deepEqual(buttons(alert), [{ type: "button", cls: "button plain", action: "reload-data", disabled: false, label: "Try again" }]);
  // The Places load-error Retry and the application error Retry: accent, same actions; loading has none.
  const failed = transition(transition(INITIAL, { type: "load" }), { type: "failed", error: { code: 3 } });
  assert.deepEqual(buttons(renderPlacesList(failed, { isAdmin: true, addPlace: CLOSED }).value), [{ type: "button", cls: "button accent", action: "reload-data", disabled: false, label: "Try again" }]);
  assert.deepEqual(buttons(renderError({ status: "error", data: null, error: { kind: "connection" } }).value), [{ type: "button", cls: "button accent", action: "retry", disabled: false, label: "Try again" }]);
  assert.deepEqual(buttons(renderPlacesList(transition(INITIAL, { type: "load" }), { isAdmin: true, addPlace: CLOSED }).value).filter((b) => b.action === "reload-data"), []);
  // No rendering branch keeps a legacy class, and the panel no longer styles one.
  for (const markup of [interaction({ defaults: chosen }), interaction({ defaults: chosen, pending: "interaction" }), environment, rename({}).view, rename({ pending: "name" }).view, kept, renderPlacesList(failed, { isAdmin: true, addPlace: CLOSED }).value, renderError({ status: "error", data: null, error: { kind: "connection" } }).value]) {
    assert.ok(!legacy.test(markup));
  }
  const frontend = new URL("../../custom_components/htbw/frontend/", import.meta.url);
  for (const file of ["places.js", "views.js", "htbw-panel.js"]) {
    const source = readFileSync(new URL(file, frontend), "utf8");
    assert.ok(!legacy.test(source), `${file}: no legacy button class`);
    assert.ok(!/\n\.(retry|action|secondary)\b[^{]*\{/.test(source.replace(/\r\n/g, "\n")), `${file}: no legacy button rule`);
  }
});

// Room Postures in Place Setup (DL-236): one choice, its own card and Save; not offered to a
// Merged Place, and read-only without administration.
test("Room Postures: Place Setup offers one choice, saved on its own card", async () => {
  const { renderPlaceFoundation: foundation, postureChanged, workspaceDirty: dirty } = await import("../../custom_components/htbw/frontend/places.js");
  const place = { ...SETUP_DEN, posture: { supported: true, readable: true, enabled: false } };
  const card = section(foundation(ready(place), { isAdmin: true, form: workspace() }).value, "postures-title");
  assert.match(card, /<legend>Use Room Postures<\/legend><label class="care-permission" for="posture-enabled"><input type="checkbox" id="posture-enabled" data-posture-enabled> Enabled<\/label>/);
  assert.ok(!card.includes("save-postures"), "nothing to save yet");
  const chosen = { ...workspace(), postures: true };
  assert.equal(postureChanged(place, chosen), true);
  assert.equal(dirty(place, chosen), true, "an unsaved choice is protected");
  assert.equal(postureChanged(place, { ...workspace(), postures: false }), false, "the saved value is not a change");
  assert.match(section(foundation(ready(place), { isAdmin: true, form: chosen }).value, "postures-title"), /data-posture-enabled checked> Enabled.*data-action="save-postures"/s);
  // Without administration: shown, not changeable.
  const user = section(foundation(ready({ ...place, posture: { ...place.posture, enabled: true } }), { isAdmin: false, form: null }).value, "postures-title");
  assert.match(user, /data-posture-enabled checked disabled> Enabled/);
  // An Area of a Merged Place is not offered Room Postures: it is set through its Merged Place.
  assert.ok(!foundation(ready({ ...place, posture: { supported: false, merged_id: "merged~1" } }), { isAdmin: true, form: workspace() }).value.includes("postures-title"));
});

// Room Postures for a Merged Place (DL-238, GAP-53): it decides for all of its Areas; where
// their postures differ the household chooses the shared one before Save, and none is picked.
test("Room Postures: a Merged Place whose Areas differ needs the shared posture chosen", async () => {
  const { renderPlaceFoundation: foundation, postureChoiceNeeded } = await import("../../custom_components/htbw/frontend/places.js");
  const posture = {
    supported: true,
    readable: true,
    enabled: false,
    merged: true,
    members_agree: false,
    members: [
      { area_id: "den", name: "Den", posture_id: "night" },
      { area_id: "study", name: "Study", posture_id: null },
    ],
    setup_options: [
      { posture_id: "awake", name: "Awake" },
      { posture_id: "night", name: "Night" },
    ],
  };
  const place = { ...SETUP_DEN, posture };
  const card = (form) => section(foundation(ready(place), { isAdmin: true, form }).value, "postures-title");
  const off = card(workspace());
  assert.match(off, /It decides for all of its Areas/);
  assert.match(off, /<li>Den: Night<\/li><li>Study: Not established<\/li>/);
  assert.ok(!off.includes("data-posture-choice"), "no choice until it is turned on");
  const on = { ...workspace(), postures: true };
  assert.equal(postureChoiceNeeded(place, on), true);
  assert.match(card(on), /<label for="posture-choice">Shared posture<\/label><select id="posture-choice" class="care-select" data-posture-choice><option value="" selected disabled>Choose a posture<\/option>/);
  assert.ok(!card(on).includes('data-action="save-postures"'), "no Save until the shared posture is chosen");
  const chosen = { ...on, postureChoice: "awake" };
  assert.match(card(chosen), /<option value="awake" selected>Awake<\/option>.*data-action="save-postures"/s);
  // Areas that agree need no choice.
  const agree = { ...place, posture: { ...posture, members_agree: true } };
  assert.equal(postureChoiceNeeded(agree, on), false);
});
