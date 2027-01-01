// The Places workspace (Issue #226, Slice 2). Pure functions from state to escaped
// markup, plus the small helpers the panel uses to build requests.
//
// A Place is a native Home Assistant Area (DL-09, DL-31); its BehavesWell Room is the
// Area's Place record in the household configuration (WP-13). A Merged Place is the
// DL-159 overlay over member Areas (DL-162). Foundation (Layer 0) owns Room Interaction Function
// Assignments and Room vocabulary, so both are shown under the Foundation perspective.

import { activityColumn } from "./activity.js";
import { nativeIcon } from "./area-icon.js";
import { combobox, iconName, mdiIcon } from "./combobox.js";
import { entityIcon } from "./entity-icon.js";
import { frameworkSections } from "./framework-section.js";
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { liveText, setupOverviewCard } from "./overview.js";
import { mergeEligible, placeCards, unmergeReady } from "./merge.js";
import { HOME_SETUP, buildPath } from "./routes.js";
import { securityLevelsCard } from "./security-levels.js";
import { lightLevels } from "./light-levels.js";
import { STRINGS } from "./strings.js";
import { SAVE_STATE, saveActionClass, saveState } from "./unsaved-changes.js";
import {
  capabilityLabel,
  groupDirty,
  renderVocabularyEditor,
  renderVocabularyView,
  startGroups,
} from "./vocabulary.js";

// Native Area editing (DL-173): Add Place and the pencil beside a selected Place's name
// open BehavesWell's Create/Update Area modal (area-dialog.js), which writes Home
// Assistant's own Area registry and keeps the household here. Only an administrator sees
// either control, and Home Assistant enforces it. A Merged Place is BehavesWell's own
// overlay with its own governed workflow, so it never has the native Area pencil.

// The selected Place header's pencil, beside its name; "" when it does not apply.
export function placeEditAction(state, isAdmin) {
  const place = state?.data;
  if (!isAdmin || !place || place.kind === "merged" || place.stale) {
    return "";
  }
  const label = STRINGS.places.editPlaceLabel(place.name);
  return html`<button type="button" class="icon-button edit-place" data-action="edit-area" data-area-id="${place.area_id}" aria-label="${label}" title="${label}">${mdiIcon("pencil", 20)}</button>`;
}

// The Room fields per Interaction Function, in the order the integration's
// Reconfigure form shows them (room_config.FIELD_REFERENCES).
export const FUNCTION_FIELDS = Object.freeze([
  Object.freeze({
    function: "voice_input",
    fields: Object.freeze([
      Object.freeze({ key: "voice_input", kind: "entities" }),
      Object.freeze({ key: "voice_input_devices", kind: "devices" }),
    ]),
  }),
  Object.freeze({
    function: "spoken_response_output",
    fields: Object.freeze([
      Object.freeze({ key: "spoken_response_output", kind: "entities" }),
      Object.freeze({ key: "spoken_response_output_devices", kind: "devices" }),
    ]),
  }),
  Object.freeze({
    function: "music",
    fields: Object.freeze([
      Object.freeze({ key: "music", kind: "entities" }),
      Object.freeze({ key: "music_devices", kind: "devices" }),
    ]),
  }),
  Object.freeze({
    function: "interface",
    fields: Object.freeze([Object.freeze({ key: "interface", kind: "devices" })]),
  }),
  Object.freeze({
    function: "physical_remote",
    fields: Object.freeze([
      Object.freeze({ key: "physical_remote", kind: "entities" }),
      Object.freeze({ key: "physical_remote_devices", kind: "devices" }),
    ]),
  }),
]);

const ALL_FIELDS = FUNCTION_FIELDS.flatMap((group) => group.fields.map((field) => field.key));

export function placePath(areaId, perspective = null) {
  return buildPath({ destination: "places", subjectId: areaId, perspective });
}

// Selections for a Room write: every field, so an unchecked field clears it (the same
// meaning as clearing a field in the integration's Reconfigure form).
export function selectionsFrom(pairs) {
  const selections = Object.fromEntries(ALL_FIELDS.map((key) => [key, []]));
  for (const [field, id] of pairs) {
    if (!(field in selections)) {
      throw new Error(`Unknown Room field: ${field}`);
    }
    if (!selections[field].includes(id)) {
      selections[field].push(id);
    }
  }
  return selections;
}

const WRITE_ERRORS = Object.freeze({
  unauthorized: "unauthorized",
  not_system_user: "unauthorized",
  only_active_user: "unauthorized",
  invalid_info: "duplicate",
  already_configured: "already_configured",
  not_found: "not_found",
  invalid_format: "invalid",
  unsupported_reference_type: "unsupported",
  unreadable_room: "unreadable",
  not_loaded: "not_loaded",
  too_few: "too_few",
  floor_mismatch: "floor_mismatch",
  no_floor: "no_floor",
  already_merged: "already_merged",
  unknown_area: "not_found",
  name_required: "name_required",
  name_too_long: "name_too_long",
  name_taken: "name_taken",
  destination_required: "destination_required",
  invalid_destination: "destination_required",
  no_member: "not_found",
  vocabulary_conflict: "vocabulary_conflict",
  vocabulary_empty_name: "vocabulary_name",
  vocabulary_name_too_long: "vocabulary_name",
  vocabulary_empty_group: "vocabulary_empty_group",
  vocabulary_unknown_capability: "vocabulary_capability",
  vocabulary_duplicate_name: "vocabulary_duplicate",
  vocabulary_too_many_names: "vocabulary_too_many_names",
  vocabulary_ineligible: "vocabulary_ineligible",
  vocabulary_invalid: "invalid",
  // The Home's own vocabulary (DL-247).
  vocabulary_name: "vocabulary_name",
  vocabulary_duplicate: "vocabulary_duplicate",
  home_resource_not_offered: "home_not_offered",
  invalid_settings: "invalid",
  not_authorized: "unauthorized",
  home_not_saved: "not_saved",
  // A Person's own vocabulary (DL-244, DL-247).
  connection_not_authorized: "connection_not_authorized",
  connection_caretaker_required: "connection_caretaker_required",
  connection_not_permitted: "connection_not_permitted",
  connection_not_offered: "connection_not_offered",
  invalid_connections: "invalid",
  connections_unavailable: "connections_unavailable",
  connections_not_saved: "not_saved",
  interaction_not_commissioned: "interaction_not_commissioned",
  // WP-13: the save to the household configuration could not be confirmed, or another
  // change saved first; nothing was changed in either case.
  not_saved: "not_saved",
  changed: "changed",
  interaction_no_default: "invalid",
  interaction_invalid: "invalid",
  posture_not_supported: "posture_not_supported",
  posture_merged_member: "posture_merged_member",
  posture_choice_required: "posture_choice_required",
  posture_unavailable: "posture_unavailable",
  no_such_posture: "no_such_posture",
  not_authorized: "posture_not_authorized",
});

// Never shows Home Assistant's raw error message; only a known kind.
export function describeWriteError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (code === 3 || code === "connection_lost") {
    return "connection";
  }
  return WRITE_ERRORS[code] ?? "unknown";
}

export function retryBlock(state) {
  const kind = state.error ? state.error.kind : "unknown";
  return html`<p role="alert">${STRINGS.errors[kind]}</p>
<p><button type="button" class="button accent" data-action="reload-data">${STRINGS.retry}</button></p>`;
}

export function loading() {
  return html`<p class="loading" role="status">${STRINGS.loading}</p>`;
}

// Only an Area picture path Home Assistant itself serves, or an https URL, is shown.
export function safePicture(picture) {
  return typeof picture === "string" && /^(\/(?!\/)|https:\/\/)/.test(picture) ? picture : null;
}

// Places grouped by native Floor, in Home Assistant's own Floor and Area order. Areas
// without a Floor, or whose Floor no longer exists, are grouped under Unassigned. Floors
// with no Areas are not shown.
export function groupByFloor(floors, places) {
  const known = new Set(floors.map((floor) => floor.floor_id));
  const groups = floors
    .map((floor) => ({
      floorId: floor.floor_id,
      name: floor.name,
      places: places.filter((place) => place.floor_id === floor.floor_id),
    }))
    .filter((group) => group.places.length);
  const unassigned = places.filter((place) => !known.has(place.floor_id));
  if (unassigned.length) {
    groups.push({ floorId: null, name: STRINGS.places.unassigned, places: unassigned });
  }
  return groups;
}

// Commissioning status and counts: what the household explicitly saved, never Home
// Assistant inventory (Owner decision, #226).
function commissioningStatus(card) {
  if (card.kind === "merged" ? !card.readable : card.room && !card.room.readable) {
    return html`<span class="status warning">${STRINGS.places.unreadable}</span>`;
  }
  const counts = card.commissioning;
  if (!counts) {
    return html`<span class="status">${STRINGS.places.noRoom}</span>`;
  }
  return html`<span class="status configured">${STRINGS.places.vocabularyCount(counts.vocabulary)}</span><span class="status configured">${STRINGS.places.resourceCount(counts.resources)}${counts.missing ? html` · <span class="warning">${STRINGS.places.attention(counts.missing)}</span>` : ""}</span>`;
}

function memberLine(card) {
  const names = card.members.filter((m) => m.exists).map((m) => m.name);
  const attention = card.attention?.length
    ? html`<span class="warning">${card.attention.map((kind) => STRINGS.places.mergedAttention[kind]).join(" ")}</span>`
    : "";
  return html`<span class="subject-meta">${STRINGS.places.mergedTag} · ${STRINGS.places.memberList(names)}</span>${attention}`;
}

// A Place's own image (DL-174): a native Area's picture, else its native icon (drawn by
// Home Assistant's own renderer, DL-176), else the generic Places icon. Both come from
// Home Assistant's Area registry, never inferred; the curated picker catalog does not
// limit which icon is shown. A Merged Place is BehavesWell's overlay, not an Area, so it
// keeps the generic icon and never borrows a member's picture or icon.
export function placeMedia(card, size) {
  if (card?.kind === "merged") {
    return { picture: null, markup: subjectIcon("places", size) };
  }
  const picture = safePicture(card?.picture);
  if (picture) {
    return { picture, markup: html`<img src="${picture}" alt="" loading="lazy">` };
  }
  const generic = subjectIcon("places", size);
  return { picture: null, markup: nativeIcon(card?.icon, size, generic) || generic };
}

// The selected Place header's icon: the native Area's own icon when it has one; ""
// otherwise, so the header keeps its generic Places icon.
export function placeHeaderIcon(state) {
  const place = state?.data;
  if (!place || place.kind === "merged" || place.stale) {
    return "";
  }
  return nativeIcon(place.area?.icon, 32, subjectIcon("places", 32));
}

// pick: null, or { kind: "merge" | "unmerge", checked } for a selection checkbox.
// A card has one action: opening that Place's BehavesWell setup (Owner decision, DL-173).
function placeCard(card, pick = null) {
  const { picture, markup: media } = placeMedia(card, 40);
  const attribute = pick && pick.kind === "unmerge" ? "data-unmerge" : "data-merge-area";
  const box = pick
    ? html`<label class="card-pick"><input type="checkbox" ${attribute}="${card.area_id}" ${pick.checked ? html`checked` : ""}><span class="visually-hidden">${STRINGS.places.selectPlace(card.name)}</span></label>`
    : "";
  return html`<li class="${card.kind === "merged" ? "merged" : "area"}${pick ? " pickable" : ""}">${box}<a class="place-card" href="${placePath(card.area_id)}" data-nav>
<span class="card-media${picture ? " has-picture" : ""}">${media}</span>
<span class="card-body"><span class="subject-name">${card.name}</span>${card.kind === "merged" ? memberLine(card) : ""}<span class="subject-meta">${card.floor ?? STRINGS.places.unassigned}</span>${commissioningStatus(card)}</span>
</a></li>`;
}

// The Places toolbar: Unmerge Place (only when a Merged Place exists), Merge Places,
// and Home Assistant's blue rounded + Add button, which opens the Create area modal
// (DL-173). All three share Home Assistant's button shape (Owner clarification,
// 2026-12-10): Unmerge and Merge outlined, Add Place the primary accent. One mode at a
// time; Add Place is hidden while merging.
function toolbar(merge, hasMerged) {
  const disabled = merge ? html`disabled` : "";
  const add = merge
    ? ""
    : html`<button type="button" class="button accent" data-action="add-place" aria-label="${STRINGS.places.addPlaceLabel}">${mdiIcon("plus", 18)}<span>${STRINGS.places.addPlace}</span></button>`;
  return html`<div class="toolbar" role="toolbar" aria-label="${STRINGS.places.toolbar}">
${hasMerged ? html`<button type="button" class="button outlined" data-action="open-unmerge" ${disabled}>${STRINGS.places.unmergePlace}</button>` : ""}<button type="button" class="button outlined" data-action="open-merge" ${disabled}>${STRINGS.places.mergePlaces}</button>${add}
</div>`;
}

// Home Assistant button styling (DL-172; the DL-173 modal's pair): accent Create, plain Cancel.
function mergeForm(merge) {
  const disabled = merge.pending ? html`disabled` : "";
  const ready = merge.selected.length >= 2;
  const problem = merge.error
    ? STRINGS.places[merge.error === "too_few" ? "mergeTooFew" : merge.error === "name" ? "mergeNameRequired" : ""] ??
      STRINGS.writeErrors[merge.error]
    : null;
  return html`<form class="inline-form merge-form" data-form="merge" novalidate aria-labelledby="merge-title">
<h2 id="merge-title">${STRINGS.places.mergePlaces}</h2>
<p class="notice">${STRINGS.places.mergeIntro}</p>
<p role="status">${STRINGS.places.mergeSelected(merge.selected.length)}</p>
${ready ? html`<label for="merge-name">${STRINGS.places.mergeName}</label>
<input id="merge-name" name="name" type="text" autocomplete="off" data-merge-name value="${merge.name}" ${disabled} required>` : ""}
<div class="form-actions">
  ${ready ? html`<button type="submit" class="button accent" ${disabled}>${merge.pending ? STRINGS.places.creatingMerged : STRINGS.places.createMerged}</button>` : ""}
  <button type="button" class="button plain" data-action="cancel-merge" ${disabled}>${STRINGS.places.cancel}</button>
</div>
${problem ? html`<p role="alert" class="form-error">${problem}</p>` : ""}
</form>`;
}

function destinationSelect(item, plan, value, disabled) {
  const members = plan.members.filter((m) => m.exists);
  return html`<select data-destination="${item.key}" aria-label="${item.label}" ${disabled}><option value="">${STRINGS.places.unmergeChooseOne}</option>${members.map(
    (m) => html`<option value="${m.area_id}" ${value === m.area_id ? html`selected` : ""}>${m.name}</option>`,
  )}<option value="all" ${value === "all" ? html`selected` : ""}>${STRINGS.places.unmergeEveryPlace}</option></select>`;
}

function unmergeItemLabel(item) {
  const what = item.kind === "assignment" ? STRINGS.functions[item.function] : item.group_name;
  return `${what}: ${item.label}${item.exists ? "" : ` (${STRINGS.places.missingTag})`}`;
}

function unmergeForm(merge) {
  const disabled = merge.pending ? html`disabled` : "";
  // Home Assistant button styling (DL-172; the DL-173 modal's pair): accent confirm, plain Cancel.
  const actions = (confirm) => html`<div class="form-actions">
  ${confirm ? html`<button type="submit" class="button accent" ${disabled}>${merge.pending ? STRINGS.places.unmerging : STRINGS.places.unmergeConfirm}</button>` : ""}
  <button type="button" class="button plain" data-action="cancel-merge" ${disabled}>${STRINGS.places.cancel}</button>
</div>`;
  const error = merge.error ? html`<p role="alert" class="form-error">${merge.error === "missing" ? STRINGS.places.unmergeMissing : STRINGS.writeErrors[merge.error]}</p>` : "";
  const head = html`<h2 id="unmerge-title">${STRINGS.places.unmergePlace}</h2>`;
  if (!merge.selected) {
    return html`<form class="inline-form merge-form" data-form="unmerge" novalidate aria-labelledby="unmerge-title">${head}<p class="notice">${STRINGS.places.unmergeIntro}</p>${actions(false)}${error}</form>`;
  }
  const plan = merge.plan;
  if (!plan || plan.status !== "ready") {
    const body = plan && plan.status === "error" ? html`<p role="alert">${STRINGS.errors[plan.error?.kind ?? "unknown"] ?? STRINGS.errors.unknown}</p>` : html`<p class="loading" role="status">${STRINGS.loading}</p>`;
    return html`<form class="inline-form merge-form" data-form="unmerge" novalidate aria-labelledby="unmerge-title">${head}${body}${actions(false)}${error}</form>`;
  }
  const data = plan.data;
  const nameOf = (id) => data.members.find((m) => m.area_id === id)?.name ?? id;
  const names = data.names.map(
    (entry) =>
      html`<li>${STRINGS.places.unmergeNames(STRINGS.functions[entry.function], entry.name)}${entry.keeps_own.map((own) => html` ${STRINGS.places.unmergeKeepsOwn(nameOf(own.area_id), own.name)}`)}</li>`,
  );
  const items = data.items.length
    ? html`<p>${STRINGS.places.unmergeChoose}</p><ul class="unmerge-items">${data.items.map(
        (item) =>
          html`<li><span>${unmergeItemLabel(item)}</span>${destinationSelect({ ...item, label: unmergeItemLabel(item) }, data, merge.destinations?.[item.key] ?? "", disabled)}</li>`,
      )}</ul>`
    : html`<p class="subject-meta">${STRINGS.places.unmergeNothing}</p>`;
  return html`<form class="inline-form merge-form" data-form="unmerge" novalidate aria-labelledby="unmerge-title">${head}
<p><strong>${data.name}</strong></p>
<p>${STRINGS.places.unmergeMembers}</p>
<ul class="references">${data.members.map((m) => html`<li>${m.name}</li>`)}</ul>
<p class="notice">${STRINGS.places.unmergeKeeps}</p>
${names.length ? html`<ul class="references">${names}</ul>` : ""}
${items}
${actions(unmergeReady(data, merge.destinations))}${error}</form>`;
}

function pickFor(card, merge, eligible) {
  if (!merge) {
    return null;
  }
  if (merge.mode === "merge") {
    return card.kind === "area" && eligible.has(card.area_id)
      ? { kind: "merge", checked: merge.selected.includes(card.area_id) }
      : null;
  }
  return card.kind === "merged" ? { kind: "unmerge", checked: merge.selected === card.area_id } : null;
}

function listNotice(notice) {
  if (!notice || typeof notice !== "object") {
    return "";
  }
  const text =
    notice.kind === "created"
      ? STRINGS.areaDialog.created(notice.name)
      : notice.kind === "merged"
        ? STRINGS.places.merged(notice.name)
        : STRINGS.places.unmerged(notice.name);
  return html`<p class="success" role="status">${text}</p>`;
}

export function renderPlacesList(state, { isAdmin, merge = null, notice = null }) {
  const heading = html`${subjectIcon("places", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.places}</h1>`;
  const ready = state.status === "ready";
  const hasMerged = ready && (state.data.merged_places ?? []).length > 0;
  const title = html`<div class="title-row">${heading}${isAdmin && ready ? toolbar(merge, hasMerged) : ""}</div>
<p>${STRINGS.places.intro}</p>`;
  if (state.status === "error") {
    return html`${title}${retryBlock(state)}`;
  }
  if (!ready) {
    return html`${title}${loading()}`;
  }
  const { floors, places, stale_rooms: stale } = state.data;
  const active = isAdmin ? merge : null;
  const eligible = active && active.mode === "merge" ? mergeEligible(state.data, active.selected) : new Set();
  const groups = groupByFloor(floors ?? [], placeCards(state.data));
  const list = places.length || (state.data.merged_places ?? []).length
    ? groups.map(
        (group, index) =>
          html`<section class="floor" aria-labelledby="floor-${index}"><h2 id="floor-${index}">${group.name}</h2>
<ul class="place-grid">${group.places.map((card) => placeCard(card, pickFor(card, active, eligible)))}</ul></section>`,
      )
    : html`<p class="notice">${STRINGS.places.empty}${isAdmin ? html` ${STRINGS.places.emptyAdmin}` : ""}</p>`;
  const staleBlock = stale.length
    ? html`<section aria-labelledby="stale-title"><h2 id="stale-title">${STRINGS.places.staleTitle}</h2>
<p class="notice">${STRINGS.places.staleIntro}</p>
<ul class="subject-list">${stale.map(
        (room) =>
          html`<li><a href="${placePath(room.area_id)}" data-nav>${subjectIcon("places", 24)}<span class="subject-text"><span class="subject-name">${room.name}</span></span></a></li>`,
      )}</ul></section>`
    : "";
  const modeForm = active ? (active.mode === "merge" ? mergeForm(active) : unmergeForm(active)) : "";
  return html`${title}${listNotice(notice)}${modeForm}${list}${staleBlock}`;
}

// The subject name for breadcrumbs and the title, once the Place has loaded.
export function placeName(state) {
  return state.status === "ready" ? state.data.name : null;
}

// --- Room Interaction (pure, so it can be tested without a browser) ------------------
//
// Devices & Capabilities is the sole commissioning authority (DL-171). Room Interaction
// is a projection the backend derives from the saved vocabulary only: each role's
// commissioned, role-eligible candidates and the one in use. Zero: Not configured. One:
// its name, used with no confirmation. Several: a selector, and the household chooses.
// Stored Room records never add a candidate.

const NO_DETAIL = Object.freeze({ candidates: [], selected: null, source: null });

function detailFor(place, fn) {
  return place.interaction?.[fn] ?? NO_DETAIL;
}

export function roleCandidates(place, fn) {
  return detailFor(place, fn).candidates ?? [];
}

// Every speaker of one Room, as one choice (DL-308).
function together() {
  return { together: true, exists: true, label: STRINGS.places.together.all };
}

// status: not_configured | automatic | selected | chosen | follows | choose.
// follows: music uses the speaker for spoken answers until one is chosen for it (DL-314).
// choices: the household's unsaved choices, { fn: { field, id } }.
export function roleState(place, choices, fn) {
  const detail = detailFor(place, fn);
  const candidates = roleCandidates(place, fn);
  const find = (choice) => candidates.find((c) => c.field === choice.field && c.id === choice.id) ?? null;
  if (!candidates.length) {
    return { status: "not_configured", choice: null, candidates };
  }
  if (candidates.length === 1) {
    return { status: "automatic", choice: candidates[0], candidates };
  }
  const pending = choices?.[fn] ? find(choices[fn]) : null;
  if (pending) {
    return { status: "chosen", choice: pending, candidates };
  }
  if (choices?.[fn]?.together) {
    return { status: "chosen", choice: together(), candidates };
  }
  if (detail.together?.chosen.length) {
    return { status: "selected", choice: detail.together.all ? together() : { ...together(), some: true, label: STRINGS.places.together.some(listed(detail.together.chosen)) }, candidates };
  }
  const selected = detail.selected ? find(detail.selected) : null;
  return { status: selected ? "selected" : detail.follows ? "follows" : "choose", choice: selected, candidates };
}

export const ROLE_FUNCTIONS = Object.freeze(FUNCTION_FIELDS.map((group) => group.function));

// Every stored reference, field by field: a Room write always sends them all, so a save
// from one card never drops an assignment another card shows.
export function storedSelections(place) {
  return Object.fromEntries(ALL_FIELDS.map((key) => [key, [...(place.current?.[key] ?? [])]]));
}

// The Room Interaction write for the household's changed roles only. A chosen candidate
// is recorded with the existing atomic record's selection marker (DL-169); every other
// role is omitted, so its stored selection is kept.
export function interactionChanges(place, choices) {
  const selections = storedSelections(place);
  const defaults = {};
  for (const fn of ROLE_FUNCTIONS) {
    const choice = choices?.[fn];
    if (!choice) {
      continue;
    }
    if (choice.together) {
      for (const c of roleCandidates(place, fn)) {
        if (!selections[c.field].includes(c.id)) {
          selections[c.field].push(c.id);
        }
      }
      defaults[fn] = { together: true };
      continue;
    }
    if (!selections[choice.field].includes(choice.id)) {
      selections[choice.field].push(choice.id);
    }
    defaults[fn] = { field: choice.field, id: choice.id };
  }
  return { selections, defaults };
}

// A choice equal to the selection in use is not a change, so it never shows Save.
export function sameAsSaved(place, fn, choice) {
  const { selected, together: both } = detailFor(place, fn);
  if (choice?.together) {
    return Boolean(both?.all);
  }
  return Boolean(selected) && choice !== null && selected.field === choice.field && selected.id === choice.id;
}

const ROLE_ICONS = Object.freeze({
  voice_input: "microphone",
  spoken_response_output: "speaker",
  music: "music",
  interface: "tablet",
  physical_remote: "remote",
});

export function tag(text, warning = false) {
  return html` <span class="status${warning ? " warning" : ""}">${text}</span>`;
}

export const TOGETHER = "*";

function candidateValue(candidate) {
  if (candidate.together) {
    return candidate.some ? "" : TOGETHER;
  }
  return `${candidate.field}|${candidate.id}`;
}

function listed(names) {
  const { and } = STRINGS.places.together;
  return names.length > 1 ? `${names.slice(0, -1).join(", ")}${and}${names.at(-1)}` : (names[0] ?? "");
}

// What to know about speakers used together. ``until``: a Room's one speaker while it has no group.
function togetherNotes(view) {
  const T = STRINGS.places.together;
  return [
    !view.music_assistant ? T.noMusicAssistant : view.grouped ? "" : view.until ? T.noRoomGroup(view.until) : T.noGroup,
    view.left_out.length ? T.leftOut(listed(view.left_out), view.left_out.length === 1) : "",
    view.until ? "" : T.chosenIn,
  ].filter(Boolean);
}

// Why a Room's speakers can't be used together (DL-308).
function apartNote(choice, count) {
  const T = STRINGS.places.together;
  const names = listed(choice.about);
  const one = choice.about.length === 1;
  return {
    music_assistant: T.needsMusicAssistant,
    missing: T.notInMusicAssistant(names, one),
    unknown: T.cantTell(names, one),
    apart: choice.about.length === count ? T.allApart(names) : T.someApart(names, one),
  }[choice.reason];
}

// A Merged Place uses the speakers chosen in each of its Rooms (DL-301), and a Room those its
// household uses together (DL-308), as one.
function togetherValue(view) {
  const T = STRINGS.places.together;
  const names = listed(view.speakers);
  const notes = togetherNotes(view);
  return html`<span class="setup-value" data-together="${view.grouped ? "grouped" : "apart"}">${view.grouped ? T.grouped(names) : T.apart(names)}</span>${notes.map((n) => html`<p class="role-status subject-meta">${n}</p>`)}`;
}

// One Room Interaction row: the role on the left, the resource in use on the right.
function roleRow(place, form, fn, { editable, disabled, extra = "" }) {
  const label = STRINGS.functions[fn];
  const state = roleState(place, form?.defaults ?? {}, fn);
  const candidates = state.candidates;
  let value;
  let note = "";
  const both = detailFor(place, fn).together ?? null;
  const view = place.together?.[fn] ?? null;
  if (view && (!both || !editable)) {
    value = togetherValue(view);
  } else if (!candidates.length) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else if (candidates.length === 1 || !editable) {
    const shown = state.choice;
    value = shown
      ? html`<span class="setup-value">${shown.label}</span>${shown.exists ? "" : tag(STRINGS.places.unavailableTag, true)}`
      : state.status === "follows"
        ? html`<span class="setup-value">${STRINGS.places.roleSame}</span>`
        : html`<span class="warning">${STRINGS.places.roleChooseDefault}</span>`;
  } else {
    value = combobox({
      key: `role:${fn}`,
      label,
      placeholder: STRINGS.places.chooseResource,
      options: [...(both?.offered ? [together()] : []), ...candidates].map((c) => ({
        id: candidateValue(c),
        label: c.label,
        secondary: c.together ? listed(candidates.map((x) => x.label)) : c.exists ? (c.id === c.label ? "" : c.id) : STRINGS.places.unavailableTag,
        domain: c.id?.includes(".") ? c.id.split(".", 1)[0] : null,
      })),
      capability: detailFor(place, fn).source?.capability ?? null,
      empty: STRINGS.places.noMatches,
      disabled,
      selected: state.choice ? { id: candidateValue(state.choice), label: state.choice.label } : null,
    });
    if (state.status === "chosen") {
      note = html`<p class="role-status">${STRINGS.places.notSavedTag}</p>`;
    } else if (state.status === "choose") {
      note = html`<p class="role-status warning">${STRINGS.places.roleChooseDefault}</p>`;
    } else if (state.status === "follows") {
      note = html`<p class="role-status subject-meta">${STRINGS.places.roleFollows}</p>`;
    } else if (!state.choice.exists) {
      note = html`<p class="role-status warning">${STRINGS.places.roleUnavailable(state.choice.label)}</p>`;
    }
    const about = both?.chosen.length && view ? togetherNotes(view) : [];
    if (both && (state.choice?.some || (state.choice && candidateValue(state.choice) === TOGETHER))) {
      about.push(STRINGS.places.together.echo); // Able to sync isn't always in step (DL-310).
    }
    if (both?.reason) {
      about.push(apartNote(both, candidates.length));
    }
    note = html`${note}${about.map((n) => html`<p class="role-status subject-meta" data-together-note>${n}</p>`)}`;
  }
  return html`<div class="setup-row"><dt>${mdiIcon(ROLE_ICONS[fn], 20)}<span>${label}</span></dt><dd>${value}${note}${extra}</dd></div>`;
}

// Everyone else sees whether each role is configured, never which resource (O3).
function roleSummaryRow(place, fn, extra = "") {
  const summary = place.room?.functions?.[fn];
  const value = summary?.count
    ? html`${STRINGS.places.configured}${summary.missing ? tag(STRINGS.places.missing(summary.missing), true) : ""}`
    : summary?.choose
      ? html`<span class="warning">${STRINGS.places.roleChooseDefault}</span>`
      : html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  return html`<div class="setup-row"><dt>${mdiIcon(ROLE_ICONS[fn], 20)}<span>${STRINGS.functions[fn]}</span></dt><dd>${value}${extra}</dd></div>`;
}

function cardFeedback(form, card) {
  if (!form) {
    return "";
  }
  if (form.error && form.error.card === card) {
    const code = form.error.code;
    const text = code.startsWith("group:") ? groupMessage(code) : STRINGS.writeErrors[code] ?? STRINGS.writeErrors.unknown;
    return html`<p role="alert" class="form-error" id="${card}-feedback" tabindex="-1">${text}</p>`;
  }
  if (form.saved === card) {
    const text = card === "vocabulary" && form.removed ? STRINGS.places.vocabularyRemoved(form.removed) : STRINGS.places.saved;
    return html`<p class="success" role="status" id="${card}-feedback" tabindex="-1">${text}</p>`;
  }
  return "";
}

function saveSelections(form, card, changed) {
  if (!changed) {
    return "";
  }
  const pending = form.pending === card;
  return html`<div class="card-actions"><button type="button" class="button accent" data-action="save-${card}" ${form.pending ? html`disabled` : ""}>${pending ? STRINGS.places.saving : STRINGS.places.saveSelections}</button></div>`;
}

export function interactionChanged(place, form) {
  return Boolean(form) && Boolean(place.interaction) && ROLE_FUNCTIONS.some((fn) => roleState(place, form.defaults ?? {}, fn).status === "chosen");
}

function interactionCard(place, form, editable) {
  const disabled = form?.pending ? html`disabled` : "";
  const rows = ROLE_FUNCTIONS.map((fn) =>
    place.interaction ? roleRow(place, form, fn, { editable, disabled }) : roleSummaryRow(place, fn),
  );
  return html`<section class="setup-card" aria-labelledby="interaction-title"><h3 id="interaction-title" class="card-title">${STRINGS.places.interactionTitle}</h3>
<p class="card-intro">${STRINGS.places.interactionIntro}</p>
<dl class="setup-rows">${rows}</dl>
${editable ? saveSelections(form, "interaction", interactionChanged(place, form)) : ""}${cardFeedback(form, "interaction")}</section>`;
}

// --- Room Environment (DL-62, DL-157, DL-171, DL-217) ----------------------------------
//
// A projection of the Place's commissioned sources, derived by the backend: zero is Not
// configured, one is used, several are the household's choice. For a Physical Place's
// Temperature and Humidity that choice is recorded in the native Area setting, changed only
// through Home Assistant's own Area update, which only an Administrator may make; a native
// setting never fills a row by itself. Every other purpose, and every purpose of a Merged
// Place, records its choice as the Place's Primary Authority (DEC-13, DL-217): chosen here
// in Setup by an administrator, never on the Overview. A recorded source is never replaced
// on the household's behalf: unavailable or no longer commissioned, it is kept and said so.
// Nothing is averaged and nothing is chosen arbitrarily.

export const NATIVE_PURPOSES = Object.freeze(["temperature", "humidity"]);

export function environmentOptions(detail) {
  return [...(detail?.candidates ?? [])];
}

// The source a row shows: the Primary Authority record's (or sole) source, as an object.
function selectedSource(detail) {
  const selected = detail?.selected;
  if (!selected) {
    return null;
  }
  if (typeof selected === "object") {
    return selected;
  }
  return (detail.candidates ?? []).find((c) => c.id === selected) ?? { id: selected, label: selected };
}

// Each purpose whose choice is the Place's Primary Authority record, with its detail:
// every purpose of a Merged Place, the other purposes of a Physical Place (DL-217).
function recordedDetails(place) {
  const env = place.environment;
  if (!env) {
    return {};
  }
  const merged = env.mode === "merged";
  return {
    ...(merged ? Object.fromEntries(NATIVE_PURPOSES.map((p) => [p, env.purposes?.[p]]).filter(([, d]) => d)) : {}),
    ...(env.others ?? {}),
  };
}

// The Primary Authority choices that differ from the record: purpose -> entity_id. Only a
// commissioned source Home Assistant reports now (settable) can be chosen.
export function authorityChanges(place, choices) {
  const changes = {};
  for (const [purpose, detail] of Object.entries(recordedDetails(place))) {
    const choice = choices?.[purpose];
    if (choice && choice !== selectedSource(detail)?.id && environmentOptions(detail).some((o) => o.id === choice && o.settable !== false)) {
      changes[purpose] = choice;
    }
  }
  return changes;
}

// The source a purpose's choice is compared with: the native setting for a Physical
// Place's Temperature and Humidity, else the recorded (or sole) source.
export function environmentBaseline(place, purpose) {
  const env = place?.environment;
  if (env?.mode !== "merged" && NATIVE_PURPOSES.includes(purpose)) {
    return env?.purposes?.[purpose]?.native?.id ?? null;
  }
  return selectedSource(recordedDetails(place ?? {})[purpose])?.id ?? null;
}

// The native Area update for the household's changed purposes only (Physical Place).
export function environmentChanges(place, choices) {
  const changes = {};
  if (place.environment?.mode === "merged") {
    return changes;
  }
  for (const purpose of NATIVE_PURPOSES) {
    const choice = choices?.[purpose];
    const detail = place.environment?.purposes?.[purpose];
    const native = detail?.native?.id ?? null;
    if (choice && choice !== native && environmentOptions(detail).some((o) => o.id === choice)) {
      changes[`${purpose}_entity_id`] = choice;
    }
  }
  return changes;
}

// A reading in Home Assistant's own words, so its rounding and unit are the ones shown
// everywhere else in Home Assistant (DL-277); as the Place was read while there is no state.
function readingText(source, hass) {
  if (source.value === null || source.value === undefined) {
    return "";
  }
  const state = hass?.states?.[source.id];
  if (state && hass.formatEntityState && state.state !== "unavailable" && state.state !== "unknown") {
    return hass.formatEntityState(state);
  }
  return `${source.value}${source.unit ? ` ${source.unit}` : ""}`;
}

function reading(source, hass) {
  if (!source) {
    return "";
  }
  if (!source.available) {
    return tag(STRINGS.places.unavailableTag, true);
  }
  const text = readingText(source, hass);
  return text ? html` <span class="subject-meta">${text}</span>` : "";
}

function purposeIcon(purpose) {
  return iconName(null, purpose);
}

// The row's icon is the icon of the source in use, drawn by Home Assistant from that
// entity's own state object through the DL-177 adapter (Room Environment extension,
// Owner-approved 2026-12-10). No source in use (none, or several with none chosen) keeps
// the category's bundled icon, which is also the fallback until Home Assistant draws it.
//
// The DL-177/DL-178 approval covers Room Setup's Room Environment card only. The Place
// Overview (WP-19) is another surface and keeps the category's bundled icon.
function sourceIcon(purpose, source) {
  const fallback = mdiIcon(purposeIcon(purpose), 20);
  return source?.id ? entityIcon({ id: source.id }, 20, fallback) : fallback;
}

// Where the source in use is not the Area's own Home Assistant setting, say so; nothing
// is changed on the household's behalf (DL-171 §7).
function nativeNote(detail, shown) {
  if (!shown || !("native" in detail) || detail.native?.id === shown.id) {
    return "";
  }
  const text = detail.native ? STRINGS.environment.nativeDiffers(detail.native.label) : STRINGS.environment.nativeUnset;
  return html`<p class="role-status subject-meta">${text}</p>`;
}

function nativeRow(place, form, purpose, { editable, disabled, hass }) {
  const detail = place.environment.purposes[purpose];
  const options = environmentOptions(detail);
  const count = detail.count ?? options.length;
  const pendingId = form?.environment?.[purpose] ?? null;
  const pending = pendingId ? options.find((o) => o.id === pendingId) ?? null : null;
  const current = pending ?? detail.selected;
  let value;
  let note = "";
  if (!count) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else if (count === 1 || !editable) {
    value = current
      ? html`<span class="setup-value">${current.label}</span>${reading(current, hass)}`
      : html`<span class="warning">${STRINGS.environment.chooseSource}</span>`;
    note = nativeNote(detail, current);
  } else {
    value = combobox({
      key: `env:${purpose}`,
      label: STRINGS.environment[purpose],
      placeholder: STRINGS.places.chooseResource,
      options: options.map((o) => ({
        id: o.id,
        label: o.label,
        secondary: o.available ? readingText(o, hass) : STRINGS.places.unavailableTag,
        domain: "sensor",
      })),
      capability: purpose,
      empty: STRINGS.places.noMatches,
      disabled,
      selected: current ? { id: current.id, label: current.label } : null,
    });
    note = pending
      ? html`<p class="role-status">${STRINGS.places.notSavedTag}</p>`
      : current
        ? html`<p class="role-status">${reading(current, hass)}</p>`
        : html`<p class="role-status warning">${STRINGS.environment.chooseSource}</p>`;
  }
  return html`<div class="setup-row"><dt>${sourceIcon(purpose, count ? current : null)}<span>${STRINGS.environment[purpose]}</span></dt><dd>${value}${note}</dd></div>`;
}

// A purpose whose choice is the Place's Primary Authority record (other purposes; every
// purpose of a Merged Place). Zero: not configured. One: used, and recorded at the next
// save. Several: an administrator chooses in Setup; elsewhere they are listed, none chosen.
// A recorded source no longer commissioned is kept and said so; nothing replaces it.
function choiceRow(form, purpose, name, detail, { editable, disabled, hass }) {
  const options = environmentOptions(detail);
  const count = detail.count ?? options.length;
  const recordedSource = selectedSource(detail);
  const pendingId = form?.environment?.[purpose] ?? null;
  const pending = pendingId ? options.find((o) => o.id === pendingId) ?? null : null;
  const current = pending ?? recordedSource;
  const stale = detail.commissioned === false && !pending;
  const meaning = purpose === "airq_mold_index" ? html`<p class="role-status subject-meta">${STRINGS.environment.moldMeaning}</p>` : "";
  const staleNote = stale ? html`<p class="role-status warning">${STRINGS.environment.noLongerCommissioned}</p>` : "";
  let value;
  let note = "";
  if (!count && !current) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else if (editable && (count > 1 || stale)) {
    value = combobox({
      key: `env:${purpose}`,
      label: name,
      placeholder: STRINGS.places.chooseResource,
      options: options.map((o) => ({
        id: o.id,
        label: o.label,
        secondary: o.available ? readingText(o, hass) : STRINGS.places.unavailableTag,
        domain: "sensor",
      })),
      capability: purpose,
      empty: STRINGS.places.noMatches,
      disabled,
      selected: current ? { id: current.id, label: current.label } : null,
    });
    note = pending
      ? html`<p class="role-status">${STRINGS.places.notSavedTag}</p>`
      : current
        ? html`<p class="role-status">${reading(current, hass)}</p>`
        : html`<p class="role-status warning">${STRINGS.environment.chooseSource}</p>`;
  } else if (current) {
    value = html`<span class="setup-value">${current.label}</span>${reading(current, hass)}`;
  } else {
    const items = options.map((c) => html`<li>${c.label}${reading(c, hass)}</li>`);
    value = html`<span class="subject-meta">${STRINGS.environment.severalSources(count)}</span>${items.length ? html`<ul class="references">${items}</ul>` : ""}`;
  }
  return html`<div class="setup-row"><dt>${sourceIcon(purpose, current)}<span>${name}</span></dt><dd>${value}${note}${staleNote}${meaning}</dd></div>`;
}

export function environmentChanged(place, form) {
  return (
    Boolean(form) &&
    (Object.keys(environmentChanges(place, form.environment)).length > 0 ||
      Object.keys(authorityChanges(place, form.environment)).length > 0)
  );
}

// Every Room Environment row of Setup, editable or not.
function environmentRows(place, form, { editable, disabled, hass }) {
  const env = place.environment;
  const merged = env.mode === "merged";
  const rows = NATIVE_PURPOSES.map((purpose) =>
    merged
      ? choiceRow(form, purpose, STRINGS.environment[purpose], env.purposes[purpose], { editable, disabled, hass })
      : nativeRow(place, form, purpose, { editable, disabled, hass }),
  );
  const others = Object.entries(env.others ?? {}).map(([purpose, detail]) =>
    choiceRow(form, purpose, STRINGS.capabilities[purpose] ?? purpose, detail, { editable, disabled, hass }),
  );
  return html`${rows}${others}`;
}

function environmentCard(place, form, isAdmin, hass) {
  const env = place.environment;
  if (!env) {
    return "";
  }
  const disabled = form?.pending ? html`disabled` : "";
  const merged = env.mode === "merged";
  const editable = Boolean(form) && isAdmin && env.can_change;
  const native = merged
    ? html`<p class="subject-meta">${STRINGS.environment.mergedDecision}</p>`
    : isAdmin
      ? html`<p class="subject-meta">${STRINGS.environment.nativeNote} <a href="/config/areas/area/${place.area_id}" data-nav>${STRINGS.environment.openArea}</a></p>`
      : html`<p class="subject-meta">${STRINGS.environment.nativeNoteUser}</p>`;
  const pending = html`<p class="subject-meta">${STRINGS.environment.recordNote}</p>
<p class="subject-meta">${STRINGS.environment.moldNote}</p>`;
  return html`<section class="setup-card" aria-labelledby="environment-title"><h3 id="environment-title" class="card-title">${STRINGS.environment.title}</h3>
<p class="card-intro">${STRINGS.environment.intro}</p>
<dl class="setup-rows">${environmentRows(place, form, { editable, disabled, hass })}</dl>
${native}
${editable ? saveSelections(form, "environment", environmentChanged(place, form)) : ""}${cardFeedback(form, "environment")}
${pending}</section>`;
}

// --- Devices & Capabilities -------------------------------------------------------------

function devicesCard(place, form, isAdmin) {
  if (form) {
    const disabled = form.pending ? html`disabled` : "";
    const groups = form.groups ?? startGroups(place);
    // Each vocabulary card is its own form with its own Save (DL-172).
    return html`<div class="room-form setup-card">
${renderVocabularyEditor(place, form, groups, disabled)}
<p class="subject-meta">${place.kind === "merged" ? STRINGS.places.formScopeMerged : STRINGS.places.formScope}</p>
${form.pending === "vocabulary" ? html`<p class="subject-meta" role="status">${STRINGS.places.saving}</p>` : ""}${cardFeedback(form, "vocabulary")}
</div>`;
  }
  const view = renderVocabularyView(place, isAdmin);
  return view ? html`<div class="setup-card">${view}</div>` : "";
}

// The Merged Place name's save state (DL-223 clause 7, BW-REQ-2280): Rename keeps its
// outlined clean appearance and turns blue while the name differs from the saved name,
// while saving, and after a failed save (the entered name is kept).
export function mergedNameState(place, form) {
  return saveState({
    dirty: mergedNameDirty(place, form),
    saving: form?.pending === "name",
    failed: form?.error?.card === "name",
    saved: form?.saved === "name",
  });
}

export function mergedNameDirty(place, form) {
  return Boolean(place && form) && form.name !== undefined && String(form.name).trim() !== place.name;
}

function mergedNameForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  const state = mergedNameState(place, form);
  return html`<form class="inline-form merged-name" data-form="merged-name" novalidate><div class="field-row"><label for="merged-name">${STRINGS.places.mergedName}</label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="${form.name ?? place.name}" ${disabled}></div>
<div class="form-actions"><button type="submit" class="${saveActionClass(state)}" data-rename ${disabled}${state === SAVE_STATE.SAVING ? html` aria-busy="true"` : ""}>${form.pending === "name" ? STRINGS.places.saving : STRINGS.places.rename}</button></div>${cardFeedback(form, "name")}</form>`;
}

// "group:<kind>:<n>" errors come from checking the draft before it is sent.
function groupMessage(error) {
  const [, kind, n] = error.split(":");
  return STRINGS.places.groupProblem[kind](Number(n));
}

function mergedHeader(place) {
  const merged = place.merged;
  const members = merged.members.map((m) =>
    m.exists ? html`<li>${m.name}</li>` : html`<li>${m.area_id} <span class="warning">${STRINGS.places.missingTag}</span></li>`,
  );
  const attention = (merged.attention ?? []).map(
    (kind) => html`<p class="notice warning-box">${STRINGS.places.mergedAttention[kind]}</p>`,
  );
  return html`<p class="subject-meta">${STRINGS.places.mergedTag}${merged.floor ? ` · ${merged.floor}` : ""}</p><ul class="references member-list">${members}</ul>${attention}`;
}

function countsLine(place) {
  const counts = place.commissioning;
  if (!counts) {
    return "";
  }
  return html`<p class="subject-meta">${STRINGS.places.vocabularyCount(counts.vocabulary)} · ${STRINGS.places.resourceCount(counts.resources)}${counts.missing ? html` · <span class="warning">${STRINGS.places.attention(counts.missing)}</span>` : ""}</p>`;
}

// Whether Room Setup holds input that leaving the page would discard: a vocabulary card
// with an unsaved change, a chosen Room Interaction or Environment source, or a new name.
export function workspaceDirty(place, form) {
  if (!place || !form) {
    return false;
  }
  return (
    (form.groups ?? []).some((group) => groupDirty(place, group)) ||
    Object.keys(form.defaults ?? {}).length > 0 ||
    Object.keys(form.environment ?? {}).length > 0 ||
    postureChanged(place, form) ||
    mergedNameDirty(place, form)
  );
}

// --- Room Postures (DL-236) ---------------------------------------------------------------
//
// Place Setup holds one choice: whether this Place uses the household's Room Postures. Its
// card saves on its own. A Merged Place decides for all of its Areas (DL-238): turning it on
// where the Areas hold different postures needs the household's choice of the shared one.

export function postureChanged(place, form) {
  const posture = place && place.posture;
  return Boolean(form) && Boolean(posture && posture.supported && posture.readable !== false) && typeof form.postures === "boolean" && form.postures !== Boolean(posture.enabled);
}

// Turning a Merged Place's Room Postures on while its Areas disagree: the shared posture
// must be chosen first.
export function postureChoiceNeeded(place, form) {
  const posture = place && place.posture;
  return Boolean(posture && posture.merged && posture.members_agree === false && form && form.postures === true && !posture.enabled);
}

function mergedPostureMembers(posture, form, disabled) {
  const S = STRINGS.postureSetup;
  const names = new Map((posture.setup_options ?? []).map((o) => [o.posture_id, o.name]));
  const rows = (posture.members ?? []).map(
    (m) => html`<li>${m.name}: ${m.posture_id ? names.get(m.posture_id) ?? m.posture_id : S.memberNone}</li>`,
  );
  const list = html`<p class="subject-meta">${S.membersNow}</p><ul class="subject-meta">${rows}</ul>`;
  if (!postureChoiceNeeded({ posture }, form)) {
    return list;
  }
  const chosen = form.postureChoice ?? "";
  const options = (posture.setup_options ?? []).map(
    (o) => html`<option value="${o.posture_id}"${chosen === o.posture_id ? html` selected` : ""}>${o.name}</option>`,
  );
  return html`${list}<p class="notice">${S.choiceNeeded}</p><div class="field-row"><label for="posture-choice">${S.choiceLabel}</label><select id="posture-choice" class="care-select" data-posture-choice${disabled}><option value=""${chosen ? "" : html` selected`} disabled>${S.choose}</option>${options}</select></div>`;
}

function postureSetupCard(place, form, editable) {
  const posture = place.posture;
  if (!place.room || !posture || !posture.supported) {
    return "";
  }
  const S = STRINGS.postureSetup;
  let body;
  if (posture.readable === false) {
    body = html`<p class="notice warning-box">${S.unreadable}</p>`;
  } else {
    const checked = form && typeof form.postures === "boolean" ? form.postures : Boolean(posture.enabled);
    const disabled = !editable || (form && form.pending) ? html` disabled` : "";
    const members = posture.merged ? mergedPostureMembers(posture, form, disabled) : "";
    const ready = postureChanged(place, form) && !(postureChoiceNeeded(place, form) && !form.postureChoice);
    body = html`<fieldset class="care-choices"><legend>${S.use}</legend><label class="care-permission" for="posture-enabled"><input type="checkbox" id="posture-enabled" data-posture-enabled${checked ? html` checked` : ""}${disabled}> ${S.enabled}</label></fieldset>
${members}${editable ? saveSelections(form, "postures", ready) : ""}${cardFeedback(form, "postures")}`;
  }
  const intro = posture.merged ? S.mergedIntro : S.intro;
  return html`<section class="setup-card" aria-labelledby="postures-title"><h3 id="postures-title" class="card-title">${S.title}</h3>
<p class="card-intro">${intro}</p>${body}</section>`;
}

// Room Status row: the current posture, and for a permitted role, the choice to change it.
// Changing it is an operational action, applied at once like Home Assistant's own select
// entities; it never changes Setup. `change` is the change in progress or its outcome.
function postureStatusRow(place, isAdmin, change) {
  const posture = place.posture;
  if (!posture || !posture.supported || !posture.enabled || posture.readable === false) {
    return "";
  }
  const O = STRINGS.overview;
  if (!posture.can_view) {
    const admin = isAdmin
      ? html`<p class="role-status subject-meta">${O.postureHiddenAdmin} <a href="${buildPath(HOME_SETUP)}" data-nav>${O.openSettings}</a></p>`
      : "";
    return statusRow(O.posture, html`<span class="subject-meta" data-posture-hidden>${O.postureHidden}</span>${admin}`);
  }
  if (posture.available === false) {
    return statusRow(O.posture, html`<span class="subject-meta" data-posture-current="">${O.postureUnavailable}</span>`);
  }
  const current = posture.current;
  const why = posture.merged && posture.members_agree === false ? O.postureMembersDiffer : posture.not_restored ? O.postureNotRestored : O.postureNotEstablishedNote;
  const note = current ? "" : html`<p class="role-status subject-meta">${why}</p>`;
  let value = current
    ? html`<span class="setup-value" data-posture-current="${current.posture_id}">${current.name}</span>`
    : html`<span class="subject-meta" data-posture-current="">${O.postureNotEstablished}</span>${note}`;
  let control = "";
  const options = posture.options ?? [];
  if (!posture.can_control && posture.control_blocked) {
    // GAP-54 (DL-240): why there is no choice. An administrator is told where Control is
    // granted; the explanation grants nothing.
    const why = O.postureControlBlocked[posture.control_blocked] ?? O.postureControlBlocked.unavailable;
    const admin =
      isAdmin && posture.control_blocked === "not_permitted"
        ? html` ${O.postureControlAdmin} <a href="${buildPath(HOME_SETUP)}" data-nav>${O.openSettings}</a>`
        : "";
    control = html`<p class="role-status subject-meta" data-posture-control-blocked="${posture.control_blocked}">${why}</p>${admin ? html`<p class="role-status subject-meta">${admin}</p>` : ""}`;
  } else if (posture.can_control && !options.length) {
    control = html`<p class="subject-meta">${O.postureNoOptions}</p>`;
  } else if (posture.can_control) {
    const pending = Boolean(change && change.pending);
    const choices = options.map(
      (o) => html`<option value="${o.posture_id}"${current && current.posture_id === o.posture_id ? html` selected` : ""}>${o.name}</option>`,
    );
    // DL-241: the list's selected value is the current posture, shown once, so the row
    // carries no separate value. With none established, the list says so and selects
    // nothing; no default is invented.
    const placeholder = current ? "" : html`<option value="" selected disabled>${O.postureNotEstablished}</option>`;
    const status = pending
      ? html`<p role="status" class="subject-meta">${O.postureChanging}</p>`
      : change && change.error
        ? html`<p role="alert" class="form-error" id="posture-feedback" tabindex="-1">${O.postureErrors[change.error] ?? O.postureErrors.unknown}</p>`
        : change && change.done && current
          ? html`<p role="status" class="success" id="posture-feedback">${O.postureChanged(current.name)}</p>`
          : "";
    value = "";
    control = html`<div class="field-row posture-control"><select id="posture-select" class="care-select" data-posture-select data-posture-current="${current ? current.posture_id : ""}"${note ? html` aria-describedby="posture-note"` : ""}${pending ? html` disabled` : ""}>${placeholder}${choices}</select><label for="posture-select">${O.postureChange}</label></div>${note ? html`<p class="role-status subject-meta" id="posture-note">${why}</p>` : ""}${status}`;
  }
  return statusRow(O.posture, html`${value}${control}`);
}

// Whether an administrator can work on this Place in Room Setup.
export function placeEditable(place, isAdmin) {
  return (
    Boolean(isAdmin) &&
    !place.stale &&
    Boolean(place.interaction) &&
    !(place.merged && place.kind !== "merged") &&
    !(place.room && !place.room.readable)
  );
}

// The Foundation perspective of a selected Place: Room Setup (#226). Its cards save on
// their own and the household stays here after every save. While the Place refreshes,
// the last loaded data stays on screen, so nothing collapses or jumps.
export function renderPlaceFoundation(state, { isAdmin, form, notice = null, live = null, trust = null, levels = null, collapsed = new Set() }) {
  if (state.status === "error" && (!state.data || (state.error && state.error.kind === "not_found"))) {
    if (state.error && state.error.kind === "not_found") {
      return html`<p class="notice">${STRINGS.places.placeGone}</p>
<p><a href="${buildPath({ destination: "places" })}" data-nav>${STRINGS.places.backToPlaces}</a></p>`;
    }
    return retryBlock(state);
  }
  if (!state.data) {
    return loading();
  }
  const place = state.data;
  const refreshFailed =
    state.status === "error"
      ? html`<p class="notice warning-box" role="alert">${STRINGS.places.refreshFailed} <button type="button" class="button plain" data-action="reload-data">${STRINGS.retry}</button></p>`
      : "";
  const intro = place.kind === "merged" ? mergedHeader(place) : "";
  const header = html`${intro}<h2 class="setup-title">${STRINGS.places.setupTitle}</h2><p class="card-intro">${STRINGS.places.setupIntro}</p>${refreshFailed}`;
  const staleNote = place.stale ? html`<p class="notice warning-box">${STRINGS.places.staleArea}</p>` : "";
  const room = place.room;
  // A member Area is set up through its Merged Place, the one subject for the household.
  if (place.merged && place.kind !== "merged") {
    return html`<section class="room"><p class="notice">${STRINGS.places.partOf(place.merged.name)}</p>
<p><a href="${placePath(place.merged.merged_id)}" data-nav>${STRINGS.places.openMerged(place.merged.name)}</a></p></section>`;
  }
  if (room && !room.readable) {
    return html`<section class="room">${header}${staleNote}<p class="notice warning-box">${STRINGS.places.unreadableRoom}</p></section>`;
  }
  const editable = placeEditable(place, isAdmin) && Boolean(form);
  const workspace = editable ? form : null;
  const notRoom = room
    ? countsLine(place)
    : html`<p>${STRINGS.places.notRoom}</p><p class="subject-meta">${editable ? STRINGS.places.notRoomAdmin : STRINGS.places.notRoomUser}</p>`;
  const saved = notice === "saved" ? html`<p class="success" role="status">${STRINGS.places.saved}</p>` : "";
  // Framework sections (DL-239): Room Posture participation under Concierge, environmental
  // source selection under Truth, and the Place's own definition, Room Interaction and
  // Devices & Capabilities under Foundation. Each card keeps its own form and Save.
  const sections = frameworkSections(
    "place-setup",
    {
      concierge: postureSetupCard(place, workspace, editable),
      // How sure to be who asks for each of its devices (DL-259).
      "operational-trust": securityLevelsCard(trust, levels, { editable: isAdmin }),
      truth: environmentCard(place, workspace, isAdmin, live?.hass),
      foundation: [
        workspace && place.kind === "merged" ? mergedNameForm(place, workspace) : "",
        room || editable ? interactionCard(place, workspace, editable) : "",
        room || editable ? devicesCard(place, workspace, isAdmin) : "",
      ],
    },
    collapsed,
  );
  return html`<section class="room">${header}${saved}${staleNote}${notRoom}
${sections}</section>`;
}

// --- Place Overview (DL-214, WP-19) -----------------------------------------------------
//
// Overview shows how the Room is behaving; Setup defines how it is configured. Overview is
// a view over the same Place data Room Setup reads: it holds no configuration of its own,
// writes nothing, and shows nothing Setup would not show this user. Resources and
// vocabulary stay administrator-only (Owner decision O3), as the backend already sends them.

export function overviewCard(id, title, intro, body, setupLink = "") {
  return html`<section class="setup-card overview-card" aria-labelledby="${id}"><div class="card-head"><h3 id="${id}" class="card-title">${title}</h3>${setupLink}</div>
${intro ? html`<p class="card-intro">${intro}</p>` : ""}${body}</section>`;
}

// "Change in Setup" beside a section, for whoever can change it there.
export function setupLink(setupPath, section, show) {
  return show
    ? html`<a class="setup-link" href="${setupPath}" data-nav aria-label="${STRINGS.overview.changeInSetupLabel(section)}">${STRINGS.overview.changeInSetup}</a>`
    : "";
}

export function statusRow(label, value) {
  return html`<div class="setup-row"><dt><span>${label}</span></dt><dd>${value}</dd></div>`;
}

// Room Status: only what already exists. Whether the Area is present, whether BehavesWell
// Setup exists and can be read, what is commissioned and needs attention. Health has no
// supported source yet, so it says so rather than showing a state.
function statusCard(place, isAdmin = false, postureChange = null) {
  const room = place.room;
  const rows = [];
  if (place.kind === "merged") {
    const members = place.merged?.members ?? [];
    const present = members.filter((m) => m.exists).length;
    const missing = members.length - present;
    rows.push(
      statusRow(STRINGS.overview.members,
        html`<span class="setup-value">${STRINGS.places.memberList(members.filter((m) => m.exists).map((m) => m.name))}</span>${missing ? tag(STRINGS.places.missing(missing), true) : ""}`,
      ),
    );
  } else {
    rows.push(
      statusRow(STRINGS.overview.area,
        place.stale ? html`<span class="warning">${STRINGS.overview.areaRemoved}</span>` : html`<span class="setup-value">${STRINGS.overview.areaPresent}</span>`,
      ),
    );
  }
  const setup = !room
    ? html`<span class="subject-meta">${STRINGS.places.noRoom}</span>`
    : room.readable === false
      ? html`<span class="warning">${STRINGS.places.unreadable}</span>`
      : html`<span class="setup-value">${STRINGS.overview.setupDone}</span>`;
  rows.push(statusRow(STRINGS.overview.setup, setup));
  const posture = postureStatusRow(place, isAdmin, postureChange);
  if (posture) {
    rows.push(posture);
  }
  const counts = place.commissioning;
  if (counts) {
    rows.push(
      statusRow(STRINGS.overview.commissioned,
        html`<span class="setup-value">${STRINGS.places.vocabularyCount(counts.vocabulary)} · ${STRINGS.places.resourceCount(counts.resources)}</span>${counts.missing ? html` <span class="status warning">${STRINGS.places.attention(counts.missing)}</span>` : ""}`,
      ),
    );
  }
  return overviewCard("overview-status-title", STRINGS.overview.statusTitle, "", html`<dl class="setup-rows">${rows}</dl>`);
}

// The speaker's Resume, Duck and Announce volumes (DL-300), changed in place by whoever may
// control it, as Room Posture is. The backend sends none to a viewer who may not see them.
const VOLUMES = ["resume", "duck", "announce"];

function speakerOf(volumes, id) {
  return volumes.speakers?.find((s) => s.id === id) ?? null;
}

function volumesField(volumes, change) {
  if (!volumes) {
    return "";
  }
  const V = STRINGS.overview.volumes;
  if (!volumes.available) {
    return html`<p class="role-status subject-meta" data-volumes-unavailable>${V.unavailable}</p>`;
  }
  // Speakers used together each have their own Resume volume (DL-308).
  const fields = VOLUMES.filter((key) => key !== "resume" || !volumes.speakers).map((key) => {
    const value = volumes[key];
    const id = `volume-${key}`;
    const name = html`${V.headings[key]}<span class="visually-hidden">${V.headingRest}</span>`;
    const hint = html`<span class="subject-meta speaker-hint" id="${id}-hint"><span class="speaker-hint-name" aria-hidden="true">${V.headings[key]}: </span>${V.hints[key]}</span>`;
    if (!volumes.can_control) {
      return html`<div class="speaker-volume" data-volume-value="${key}"><span class="volume-name">${name}</span><span class="setup-value">${value === null ? V.notSet : V.percent(value)}</span>${hint}</div>`;
    }
    return html`<div class="speaker-volume"><label class="volume-name" for="${id}">${name}</label><span class="speaker-box"><input type="number" id="${id}" min="0" max="100" step="1" inputmode="numeric" data-volume="${key}" value="${value ?? ""}" placeholder="${V.notSet}" aria-describedby="${id}-hint"${change?.pending ? html` disabled` : ""}><span class="speaker-percent" aria-hidden="true">%</span></span>${hint}</div>`;
  });
  let status = "";
  if (change?.pending) {
    status = html`<p role="status" class="subject-meta">${V.saving}</p>`;
  } else if (change?.error) {
    status = html`<p role="alert" class="form-error" id="volume-feedback" tabindex="-1">${V.errors[change.error] ?? V.errors.unknown}</p>`;
  } else if (change?.done) {
    status = html`<p role="status" class="success" id="volume-feedback">${V.saved(change.speaker ? V.resumeOf(speakerOf(volumes, change.speaker)?.name) : V.names[change.volume], change.speaker ? speakerOf(volumes, change.speaker)?.resume : volumes[change.volume])}</p>`;
  }
  const each = volumes.speakers
    ? html`<div class="volumes" role="group" aria-labelledby="volume-each"><p class="speaker-each" id="volume-each"><span class="volume-name">${V.each}</span><span class="subject-meta">${V.eachHint}</span></p>${volumes.speakers.map((s, i) =>
        volumes.can_control
          ? html`<div class="volume"><label class="volume-name" for="volume-resume-${i}">${s.name}</label><span class="speaker-box speaker-own"><input type="number" id="volume-resume-${i}" min="0" max="100" step="1" inputmode="numeric" data-volume="resume" data-volume-speaker="${s.id}" value="${s.resume ?? ""}" placeholder="${V.notSet}"${change?.pending ? html` disabled` : ""}><span class="speaker-percent" aria-hidden="true">%</span></span></div>`
          : html`<div class="volume" data-volume-speaker-value="${s.id}"><span class="volume-name">${s.name}</span><span class="setup-value">${s.resume === null ? V.notSet : V.percent(s.resume)}</span></div>`,
      )}</div>`
    : "";
  return html`<div class="speaker-volumes" role="group" aria-label="${V.title}"><span class="speaker-row" aria-hidden="true">${V.row}</span>${fields}</div>${each}${status}`;
}

// What each light comes back to (DL-305), for whoever may see it.
function lightsOverview(place, change) {
  return place.lights ? overviewCard("overview-lights-title", STRINGS.overview.lights.title, STRINGS.overview.lights.intro, lightLevels(place.lights, change)) : "";
}

// Room Interaction, read-only but for the volumes: the same rows Room Setup shows when it cannot be edited.
// An administrator sees which device each role uses; everyone else sees whether it is
// configured (O3). Availability is what Home Assistant reports, never inferred readiness.
function interactionOverview(place, setupPath, canChange, volumeChange) {
  const rows = ROLE_FUNCTIONS.map((fn) => {
    const extra = fn === "spoken_response_output" ? volumesField(place.volumes, volumeChange) : "";
    return place.interaction ? roleRow(place, null, fn, { editable: false, disabled: "", extra }) : roleSummaryRow(place, fn, extra);
  });
  return overviewCard(
    "overview-interaction-title",
    STRINGS.places.interactionTitle,
    STRINGS.overview.interactionIntro,
    html`<dl class="setup-rows">${rows}</dl>`,
    setupLink(setupPath, STRINGS.places.interactionTitle, canChange),
  );
}

// What the household calls a source (DL-276): the vocabulary entry that holds it, else the only
// entry of that category, else the category's own name.
function environmentName(items, purpose, source, name) {
  const holding = items.find((item) => source && item.resources.some((r) => r.entity_id === source.id));
  const same = items.filter((item) => item.capability === purpose);
  return (holding ?? (same.length === 1 ? same[0] : null))?.name ?? name;
}

// Room Environment, read-only (DL-276): what each reading is called and its value, or Not
// configured, from the existing projection. Which device gives it is in Vocabulary and Setup.
// Nothing is averaged, chosen or invented.
function environmentOverviewRow(items, purpose, name, detail, hass) {
  const options = environmentOptions(detail);
  const count = detail.count ?? options.length;
  const current = selectedSource(detail);
  const stale = detail.commissioned === false ? html`<p class="role-status warning">${STRINGS.environment.noLongerCommissioned}</p>` : "";
  let value;
  if (current) {
    const known = current.value !== null && current.value !== undefined;
    value =
      current.available && known
        ? hass?.states?.[current.id]
          ? html`<span class="setup-value" data-live-entity="${current.id}" data-live-capability="${purpose}">${liveText(hass, current.id, purpose)}</span>`
          : html`<span class="setup-value">${readingText(current, hass)}</span>`
        : reading(current) || html`<span class="subject-meta">${STRINGS.environment.noValue}</span>`;
  } else if (!count) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else {
    value = html`<span class="warning">${STRINGS.environment.severalSources(count)}</span>`;
  }
  return html`<div class="setup-row"><dt>${mdiIcon(purposeIcon(purpose), 20)}<span>${environmentName(items, purpose, current, name)}</span></dt><dd>${value}${stale}</dd></div>`;
}

// The Place's presence and motion sensors (DL-281): vocabulary entries, by what they are called,
// with the same permission and value they have in Vocabulary.
const PRESENCE = new Set(["occupancy", "binary_sensor.motion"]);

function presenceRow(item, hass) {
  const muted = (text) => html`<span class="subject-meta">${text}</span>`;
  let value;
  if (item.details === "private") {
    value = muted(STRINGS.overview.private);
  } else if (item.details === "not_permitted") {
    value = muted(STRINGS.overview.notPermitted);
  } else {
    value = item.resources.map((r) =>
      r.missing || !r.entity_id
        ? html`<div>${muted(STRINGS.places.goneFromHomeAssistant)}</div>`
        : html`<div><span class="setup-value" data-live-entity="${r.entity_id}" data-live-capability="${item.capability}">${liveText(hass, r.entity_id, item.capability)}</span></div>`,
    );
  }
  return html`<div class="setup-row" data-presence-row><dt>${mdiIcon(purposeIcon(item.capability), 20)}<span>${item.name}</span></dt><dd>${value}</dd></div>`;
}

// The Bluetooth proxies Home Assistant has here (DL-281), each named: they have no vocabulary
// name. A home without any gets no row.
function proxiesRow(proxies) {
  if (!proxies) {
    return "";
  }
  const O = STRINGS.overview;
  const value = proxies.length
    ? proxies.map((p) => html`<div>${p.name}: <span class="${p.status === "listening" ? "setup-value" : "subject-meta"}">${O.proxyStatus[p.status]}</span></div>`)
    : html`<span class="subject-meta">${O.proxiesNone}</span>`;
  return html`<div class="setup-row" data-proxies-row><dt>${mdiIcon("access-point", 20)}<span>${O.proxies}</span></dt><dd>${value}</dd></div>`;
}

function environmentOverview(place, overview, live, setupPath, canChange, who) {
  const env = place.environment;
  if (!env) {
    return "";
  }
  const items = overview?.view?.items ?? [];
  const presence = items.filter((item) => PRESENCE.has(item.capability));
  const rows = [
    ...NATIVE_PURPOSES.map((purpose) => environmentOverviewRow(items, purpose, STRINGS.environment[purpose], env.purposes[purpose], live?.hass)),
    ...Object.entries(env.others ?? {}).map(([purpose, detail]) => environmentOverviewRow(items, purpose, STRINGS.capabilities[purpose] ?? purpose, detail, live?.hass)),
    ...presence.map((item) => presenceRow(item, live?.hass)),
    who,
    proxiesRow(env.proxies),
  ];
  const notes = [presence.length ? STRINGS.overview.presenceNote : "", env.proxies ? STRINGS.overview.proxiesNote : ""].filter(Boolean);
  return overviewCard(
    "overview-environment-title",
    STRINGS.environment.title,
    STRINGS.overview.environmentIntro,
    html`<dl class="setup-rows">${rows}</dl>${notes.map((note) => html`<p class="subject-meta">${note}</p>`)}`,
    setupLink(setupPath, STRINGS.environment.title, canChange),
  );
}

// Vocabulary: each household term, its capability, and the devices or entities it means,
// exactly as saved. Names are Home Assistant's own; nothing is renamed or associated here.
function vocabularyOverview(overview, live, setupPath, canChange) {
  return setupOverviewCard({
    id: "overview-vocabulary-title",
    title: STRINGS.overview.vocabularyTitle,
    intro: STRINGS.overview.vocabularyIntro,
    overview,
    live,
    link: setupLink(setupPath, STRINGS.overview.vocabularyTitle, canChange),
    empty: canChange ? STRINGS.places.vocabularyNone : STRINGS.overview.vocabularyEmpty,
  });
}

// The Overview tab of a selected Place: the default (DL-214), in Framework sections (DL-239):
// Room Status under Concierge, Room Environment under Truth, Room Interaction and Vocabulary
// under Foundation. Activity & Evidence is beside them (DL-278).
export function renderPlaceOverview(
  state,
  { isAdmin, setupPath, dirty = false, postureChange = null, volumeChange = null, lightChange = null, overview = null, live = null, trust = null, who = "", playing = "", collapsed = new Set() },
) {
  if (state.status === "error" && (!state.data || (state.error && state.error.kind === "not_found"))) {
    if (state.error && state.error.kind === "not_found") {
      return html`<p class="notice">${STRINGS.places.placeGone}</p>
<p><a href="${buildPath({ destination: "places" })}" data-nav>${STRINGS.places.backToPlaces}</a></p>`;
    }
    return retryBlock(state);
  }
  if (!state.data) {
    return loading();
  }
  const place = state.data;
  // A member Area is seen through its Merged Place, the one subject for the household.
  if (place.merged && place.kind !== "merged") {
    return html`<section class="room"><p class="notice">${STRINGS.places.partOf(place.merged.name)}</p>
<p><a href="${placePath(place.merged.merged_id)}" data-nav>${STRINGS.places.openMerged(place.merged.name)}</a></p></section>`;
  }
  const refreshFailed =
    state.status === "error"
      ? html`<p class="notice warning-box" role="alert">${STRINGS.places.refreshFailed} <button type="button" class="button plain" data-action="reload-data">${STRINGS.retry}</button></p>`
      : "";
  const unsaved = dirty ? html`<p class="notice" role="status">${STRINGS.overview.unsavedSetup} <a href="${setupPath}" data-nav>${STRINGS.overview.backToSetup}</a></p>` : "";
  const room = place.room;
  const canChange = placeEditable(place, isAdmin);
  const intro = place.kind === "merged" ? mergedHeader(place) : "";
  const status = statusCard(place, isAdmin, postureChange);
  const parts =
    room && room.readable === false
      ? { concierge: html`${status}<p class="notice warning-box">${STRINGS.places.unreadableRoom}</p>` }
      : {
          concierge: status,
          // How sure to be who asks for what is here; the backend tells administrators only.
          "operational-trust": securityLevelsCard(trust, null, { editable: false, link: setupLink(setupPath, STRINGS.securityLevels.title, canChange) }),
          truth: [playing, environmentOverview(place, overview, live, setupPath, canChange, who)],
          foundation: [
            room || canChange ? interactionOverview(place, setupPath, canChange, volumeChange) : "",
            lightsOverview(place, lightChange),
            room || canChange ? vocabularyOverview(overview, live, setupPath, canChange) : "",
          ],
        };
  const main = frameworkSections("place-overview", parts, collapsed);
  return html`<section class="room overview" aria-label="${STRINGS.tabs.overview}">${intro}${refreshFailed}${unsaved}<div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn(overview, live)}</div></section>`;
}
