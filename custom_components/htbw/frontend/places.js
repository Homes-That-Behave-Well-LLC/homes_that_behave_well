// The Places workspace (Issue #226, Slice 2). Pure functions from state to escaped
// markup, plus the small helpers the panel uses to build requests.
//
// A Place is a native Home Assistant Area (DL-09, DL-31); its BehavesWell Room is the
// existing Room subentry for that Area. A Merged Place is the DL-159 overlay over
// member Areas (DL-162). Foundation (Layer 0) owns Room Interaction Function
// Assignments and Room vocabulary, so both are shown under the Foundation perspective.

import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { mergeEligible, placeCards, unmergeReady } from "./merge.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";
import {
  renderVocabularyEditor,
  renderVocabularyView,
  showAllBox,
  startGroups,
  startNames,
} from "./vocabulary.js";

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
  vocabulary_ineligible: "vocabulary_ineligible",
  vocabulary_invalid: "invalid",
});

// Never shows Home Assistant's raw error message; only a known kind.
export function describeWriteError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (code === 3 || code === "connection_lost") {
    return "connection";
  }
  return WRITE_ERRORS[code] ?? "unknown";
}

export function existingPlaceNamed(places, name) {
  const wanted = String(name).trim().toLocaleLowerCase();
  return places.find((place) => place.name.trim().toLocaleLowerCase() === wanted) ?? null;
}

function retryBlock(state) {
  const kind = state.error ? state.error.kind : "unknown";
  return html`<p role="alert">${STRINGS.errors[kind]}</p>
<p><button type="button" class="retry" data-action="reload-data">${STRINGS.retry}</button></p>`;
}

function loading() {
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

// pick: null, or { kind: "merge" | "unmerge", checked } for a selection checkbox.
function placeCard(card, pick = null) {
  const picture = safePicture(card.picture);
  const media = picture
    ? html`<img src="${picture}" alt="" loading="lazy">`
    : subjectIcon("places", 40);
  const attribute = pick && pick.kind === "unmerge" ? "data-unmerge" : "data-merge-area";
  const box = pick
    ? html`<label class="card-pick"><input type="checkbox" ${attribute}="${card.area_id}" ${pick.checked ? html`checked` : ""}><span class="visually-hidden">${STRINGS.places.selectPlace(card.name)}</span></label>`
    : "";
  return html`<li class="${card.kind === "merged" ? "merged" : "area"}${pick ? " pickable" : ""}">${box}<a class="place-card" href="${placePath(card.area_id)}" data-nav>
<span class="card-media${picture ? " has-picture" : ""}">${media}</span>
<span class="card-body"><span class="subject-name">${card.name}</span>${card.kind === "merged" ? memberLine(card) : ""}<span class="subject-meta">${card.floor ?? STRINGS.places.unassigned}</span>${commissioningStatus(card)}</span>
</a></li>`;
}

function addPlaceForm(addPlace, places) {
  const existing = addPlace.error === "duplicate" ? existingPlaceNamed(places, addPlace.name) : null;
  return html`<form class="inline-form" data-form="add-place" novalidate>
  <label for="place-name">${STRINGS.places.addPlaceName}</label>
  <input id="place-name" name="name" type="text" autocomplete="off" value="${addPlace.name}" ${addPlace.pending ? html`disabled` : ""} required>
  <div class="form-actions">
    <button type="submit" class="action" ${addPlace.pending ? html`disabled` : ""}>${addPlace.pending ? STRINGS.places.creating : STRINGS.places.create}</button>
    <button type="button" class="secondary" data-action="cancel-add-place" ${addPlace.pending ? html`disabled` : ""}>${STRINGS.places.cancel}</button>
  </div>
  ${addPlace.error ? html`<p role="alert" class="form-error">${addPlace.error === "empty" ? STRINGS.places.nameRequired : STRINGS.writeErrors[addPlace.error]}</p>` : ""}
  ${existing ? html`<p><a href="${placePath(existing.area_id)}" data-nav>${STRINGS.places.openExisting(existing.name)}</a></p>` : ""}
</form>`;
}

// The Places toolbar: Unmerge Place (only when a Merged Place exists), Merge Places,
// Add Place. One mode at a time.
function toolbar(addPlace, merge, hasMerged) {
  const busy = addPlace.open || Boolean(merge);
  const disabled = busy ? html`disabled` : "";
  return html`<div class="toolbar" role="toolbar" aria-label="${STRINGS.places.toolbar}">
${hasMerged ? html`<button type="button" class="secondary" data-action="open-unmerge" ${disabled}>${STRINGS.places.unmergePlace}</button>` : ""}<button type="button" class="secondary" data-action="open-merge" ${disabled}>${STRINGS.places.mergePlaces}</button><button type="button" class="action" data-action="open-add-place" ${disabled}>${STRINGS.places.addPlace}</button>
</div>`;
}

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
  ${ready ? html`<button type="submit" class="action" ${disabled}>${merge.pending ? STRINGS.places.creatingMerged : STRINGS.places.createMerged}</button>` : ""}
  <button type="button" class="secondary" data-action="cancel-merge" ${disabled}>${STRINGS.places.cancel}</button>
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
  const actions = (confirm) => html`<div class="form-actions">
  ${confirm ? html`<button type="submit" class="action" ${disabled}>${merge.pending ? STRINGS.places.unmerging : STRINGS.places.unmergeConfirm}</button>` : ""}
  <button type="button" class="secondary" data-action="cancel-merge" ${disabled}>${STRINGS.places.cancel}</button>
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
  const text = notice.kind === "merged" ? STRINGS.places.merged(notice.name) : STRINGS.places.unmerged(notice.name);
  return html`<p class="success" role="status">${text}</p>`;
}

export function renderPlacesList(state, { isAdmin, addPlace, merge = null, notice = null }) {
  const heading = html`${subjectIcon("places", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.places}</h1>`;
  const ready = state.status === "ready";
  const hasMerged = ready && (state.data.merged_places ?? []).length > 0;
  const title = html`<div class="title-row">${heading}${isAdmin && ready ? toolbar(addPlace, merge, hasMerged) : ""}</div>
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
  return html`${title}${listNotice(notice)}${isAdmin && addPlace.open ? addPlaceForm(addPlace, places) : ""}${modeForm}${list}${staleBlock}`;
}

// The subject name for breadcrumbs and the title, once the Place has loaded.
export function placeName(state) {
  return state.status === "ready" ? state.data.name : null;
}

function referenceList(room, isAdmin, names = {}) {
  return html`<dl class="functions">${FUNCTION_FIELDS.map((group) => {
    const summary = room.functions[group.function];
    let body;
    if (isAdmin && room.references) {
      const refs = room.references.filter((ref) => ref.function === group.function);
      body = refs.length
        ? html`<ul class="references">${refs.map(
            (ref) =>
              html`<li>${ref.label}${ref.label !== ref.reference_id ? html` <span class="subject-meta">${ref.reference_id}</span>` : ""}${ref.exists ? "" : html` <span class="warning">${STRINGS.places.missingTag}</span>`}</li>`,
          )}</ul>`
        : html`<span class="subject-meta">${STRINGS.places.noneAssigned}</span>`;
    } else {
      body = summary.count
        ? html`${STRINGS.places.references(summary.count)}${summary.missing ? html` · <span class="warning">${STRINGS.places.missing(summary.missing)}</span>` : ""}`
        : html`<span class="subject-meta">${STRINGS.places.noneAssigned}</span>`;
    }
    const called = names[group.function]
      ? html` <span class="subject-meta">${STRINGS.places.householdName(names[group.function])}</span>`
      : "";
    return html`<div><dt>${STRINGS.functions[group.function]}${called}</dt><dd>${body}</dd></div>`;
  })}</dl>`;
}

// --- Room Interaction form state (pure, so it can be tested without a browser) -------
//
// A draft is { field: [reference ids] }: one selector per assigned item, plus an empty
// selector to add the next. It starts from the stored references in stored order, so
// saving an unchanged form writes the same records (no recreation).

export function startDraft(place) {
  // Fail safe: without "current", start from the candidates marked selected, so a save
  // can never drop a stored reference.
  const fromCandidates = (key) =>
    (place.candidates?.[key] ?? []).filter((option) => option.selected).map((option) => option.id);
  return Object.fromEntries(
    ALL_FIELDS.map((key) => [key, [...(place.current?.[key] ?? fromCandidates(key))]]),
  );
}

// index "new" adds an item; a number replaces that item. An empty value changes nothing.
export function setPick(draft, field, index, value) {
  if (!(field in draft)) {
    throw new Error(`Unknown Room field: ${field}`);
  }
  const items = [...draft[field]];
  if (!value) {
    return draft;
  }
  if (index === "new") {
    if (items.includes(value)) {
      return draft;
    }
    items.push(value);
  } else {
    const position = Number(index);
    if (items.includes(value) && items[position] !== value) {
      return draft; // Already chosen in another row of this field.
    }
    items[position] = value;
  }
  return { ...draft, [field]: items };
}

export function removePick(draft, field, index) {
  return { ...draft, [field]: draft[field].filter((_, position) => position !== Number(index)) };
}

export function draftPairs(draft) {
  return Object.entries(draft).flatMap(([field, ids]) => ids.map((id) => [field, id]));
}

// The choices for one selector: capability-filtered by the backend; this Place's Area by
// default, every Area with Show all. A stored or chosen reference is always offered for
// its own row, wherever it is; one chosen in another row of the field is not repeated.
export function pickOptions(candidates, draft, field, index, showAll) {
  const chosen = draft[field] ?? [];
  const own = index === "new" ? null : chosen[Number(index)];
  return (candidates[field] ?? []).filter(
    (option) =>
      option.id === own ||
      (!chosen.includes(option.id) && (showAll || option.in_area || option.selected)),
  );
}

function optionText(option) {
  return option.exists ? option.label : `${option.label} (${STRINGS.places.missingTag})`;
}

function pickSelect(place, draft, field, index, showAll, disabled, label) {
  const options = pickOptions(place.candidates, draft, field.key, index, showAll);
  const value = index === "new" ? "" : draft[field.key][index];
  const placeholder =
    index === "new" ? html`<option value="">${STRINGS.places.addAnother}</option>` : "";
  return html`<select data-field="${field.key}" data-index="${index}" aria-label="${label}" ${disabled}>${placeholder}${options.map(
    (option) =>
      html`<option value="${option.id}" ${option.id === value ? html`selected` : ""}>${optionText(option)}</option>`,
  )}</select>`;
}

function noneLeft(showAll, anyChosen, merged) {
  if (showAll) {
    return anyChosen ? STRINGS.places.noMoreAnywhere : STRINGS.places.noneAnywhere;
  }
  if (merged) {
    return STRINGS.places.noneInMerged;
  }
  return anyChosen ? STRINGS.places.noMoreInArea : STRINGS.places.noneInArea;
}

// Show all belongs to one Add another selector (Owner decision, #226): it widens only
// that selector, and assigned rows keep their value whatever it is set to.
function fieldPicks(place, form, draft, group, field, disabled) {
  const kind = STRINGS.places[field.kind];
  const item = STRINGS.places.singular[field.kind];
  const name = STRINGS.functions[group.function];
  const key = `field:${field.key}`;
  const showAll = Boolean(form.showAll?.[key]);
  const rows = draft[field.key].map(
    (_, index) =>
      html`<div class="pick-row">${pickSelect(place, draft, field, index, false, disabled, STRINGS.places.pickLabel(name, item, index + 1))}<button type="button" class="secondary" data-action="remove-pick" data-field="${field.key}" data-index="${index}" aria-label="${STRINGS.places.removeLabel(name, item, index + 1)}" ${disabled}>${STRINGS.places.remove}</button></div>`,
  );
  const available = pickOptions(place.candidates, draft, field.key, "new", showAll);
  const anyAnywhere = pickOptions(place.candidates, draft, field.key, "new", true).length > 0;
  let adder;
  if (available.length) {
    adder = html`<div class="pick-row">${pickSelect(place, draft, field, "new", showAll, disabled, STRINGS.places.addLabel(name, item))}${showAllBox(key, showAll, disabled)}</div>`;
  } else {
    const message = noneLeft(showAll || !anyAnywhere, rows.length > 0, place.kind === "merged");
    adder = html`<div class="pick-row"><p class="subject-meta">${message}</p>${!showAll && anyAnywhere ? showAllBox(key, false, disabled) : ""}</div>`;
  }
  return html`<div class="field-group"><p class="field-kind">${kind}</p>${rows}${adder}</div>`;
}

function roomForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  const draft = form.draft ?? startDraft(place);
  const names = form.names ?? startNames(place);
  const groups = form.groups ?? startGroups(place);
  const merged = place.kind === "merged";
  const nameField = merged
    ? html`<div class="field-row"><label for="merged-name">${STRINGS.places.mergedName}</label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="${form.name ?? place.name}" ${disabled}></div>`
    : "";
  const fieldsets = FUNCTION_FIELDS.map((group) => {
    const label = STRINGS.functions[group.function];
    return html`<fieldset><legend>${label}</legend>
<div class="field-row"><label for="name-${group.function}">${STRINGS.places.whatCalled}</label><input id="name-${group.function}" type="text" autocomplete="off" data-name="${group.function}" value="${names[group.function] ?? ""}" placeholder="${STRINGS.places.functionNameHint(label)}" ${disabled}></div>
${group.fields.map((field) => fieldPicks(place, form, draft, group, field, disabled))}
${group.function === "interface" ? html`<p class="subject-meta">${STRINGS.places.interfaceNote}</p>` : ""}</fieldset>`;
  });
  return html`<form class="room-form" data-form="room" novalidate>
${nameField}
${fieldsets}
<p class="notice">${merged ? STRINGS.places.formScopeMerged : STRINGS.places.formScope}</p>
${renderVocabularyEditor(place, form, groups, disabled)}
<div class="form-actions">
  <button type="submit" class="action" ${disabled}>${form.pending ? STRINGS.places.saving : STRINGS.places.save}</button>
  <button type="button" class="secondary" data-action="cancel-room-form" ${disabled}>${STRINGS.places.cancel}</button>
</div>
${form.error ? html`<p role="alert" class="form-error">${form.error.startsWith?.("group:") ? groupMessage(form.error) : STRINGS.writeErrors[form.error] ?? STRINGS.writeErrors.unknown}</p>` : ""}
</form>`;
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

// The Foundation perspective of a selected Place: its Room Interaction Functions.
export function renderPlaceFoundation(state, { isAdmin, form, notice }) {
  if (state.status === "error") {
    if (state.error && state.error.kind === "not_found") {
      return html`<p class="notice">${STRINGS.places.placeGone}</p>
<p><a href="${buildPath({ destination: "places" })}" data-nav>${STRINGS.places.backToPlaces}</a></p>`;
    }
    return retryBlock(state);
  }
  if (state.status !== "ready") {
    return loading();
  }
  const place = state.data;
  const intro = place.kind === "merged" ? mergedHeader(place) : "";
  const header = html`${intro}<h2>${STRINGS.places.roomTitle}</h2><p class="notice">${STRINGS.places.roomIntro}</p>`;
  const saved = notice === "saved" ? html`<p class="success" role="status">${STRINGS.places.saved}</p>` : "";
  const staleNote = place.stale ? html`<p class="notice warning-box">${STRINGS.places.staleArea}</p>` : "";
  const room = place.room;
  // A member Area is set up through its Merged Place, the one subject for the household.
  if (place.merged && place.kind !== "merged") {
    return html`<section class="room"><p class="notice">${STRINGS.places.partOf(place.merged.name)}</p>
<p><a href="${placePath(place.merged.merged_id)}" data-nav>${STRINGS.places.openMerged(place.merged.name)}</a></p></section>`;
  }
  const canEdit = isAdmin && !place.stale && Boolean(place.candidates);
  if (room && !room.readable) {
    return html`<section class="room">${header}${staleNote}<p class="notice warning-box">${STRINGS.places.unreadableRoom}</p></section>`;
  }
  if (canEdit && form) {
    return html`<section class="room">${header}${roomForm(place, form)}</section>`;
  }
  if (!room) {
    return html`<section class="room">${header}${saved}${staleNote}<p>${STRINGS.places.notRoom}</p>
${canEdit ? html`<p><button type="button" class="action" data-action="open-room-form">${STRINGS.places.setUpRoom}</button></p>` : html`<p class="notice">${STRINGS.places.notRoomUser}</p>`}</section>`;
  }
  return html`<section class="room">${header}${saved}${staleNote}${countsLine(place)}${referenceList(room, isAdmin, place.function_names ?? {})}
${renderVocabularyView(place, isAdmin)}
${canEdit ? html`<p><button type="button" class="action" data-action="open-room-form">${STRINGS.places.editRoom}</button></p>` : ""}</section>`;
}
