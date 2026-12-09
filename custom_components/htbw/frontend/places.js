// The Places workspace (Issue #226, Slice 2). Pure functions from state to escaped
// markup, plus the small helpers the panel uses to build requests.
//
// A Place is a native Home Assistant Area (DL-09, DL-31); its BehavesWell Room is the
// existing Room subentry for that Area. Foundation (Layer 0) owns Room Interaction
// Function Assignments, so the Room is shown under the Foundation perspective.

import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";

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

function roomStatus(room) {
  if (!room) {
    return html`<span class="status">${STRINGS.places.noRoom}</span>`;
  }
  if (!room.readable) {
    return html`<span class="status warning">${STRINGS.places.unreadable}</span>`;
  }
  const functions = Object.values(room.functions);
  const missing = functions.reduce((total, item) => total + item.missing, 0);
  return html`<span class="status configured">${STRINGS.places.roomConfigured}${missing ? html` · <span class="warning">${STRINGS.places.missing(missing)}</span>` : ""}</span>`;
}

// "Voice input 1 · Spoken response output 2": only the functions that have assignments.
function functionSummary(room) {
  if (!room || !room.readable) {
    return "";
  }
  const parts = FUNCTION_FIELDS.filter((group) => room.functions[group.function].count).map(
    (group) => `${STRINGS.functions[group.function]} ${room.functions[group.function].count}`,
  );
  return html`<span class="subject-meta">${parts.length ? parts.join(" · ") : STRINGS.places.noAssignments}</span>`;
}

function placeCard(place) {
  const picture = safePicture(place.picture);
  const media = picture
    ? html`<img src="${picture}" alt="" loading="lazy">`
    : subjectIcon("places", 40);
  return html`<li><a class="place-card" href="${placePath(place.area_id)}" data-nav>
<span class="card-media${picture ? " has-picture" : ""}">${media}</span>
<span class="card-body"><span class="subject-name">${place.name}</span><span class="subject-meta">${place.floor ?? STRINGS.places.unassigned}</span>${roomStatus(place.room)}${functionSummary(place.room)}</span>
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

// The Places toolbar. Only Add Place exists: Merge Places and Unmerge Place wait for
// the Owner decisions on Merged Room persistence (#226), and no placeholder is shown.
function toolbar(addPlace) {
  return html`<div class="toolbar" role="toolbar" aria-label="${STRINGS.places.toolbar}">
<button type="button" class="action" data-action="open-add-place" ${addPlace.open ? html`disabled` : ""}>${STRINGS.places.addPlace}</button>
</div>`;
}

export function renderPlacesList(state, { isAdmin, addPlace }) {
  const heading = html`${subjectIcon("places", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.places}</h1>`;
  const ready = state.status === "ready";
  const title = html`<div class="title-row">${heading}${isAdmin && ready ? toolbar(addPlace) : ""}</div>
<p>${STRINGS.places.intro}</p>`;
  if (state.status === "error") {
    return html`${title}${retryBlock(state)}`;
  }
  if (!ready) {
    return html`${title}${loading()}`;
  }
  const { floors, places, stale_rooms: stale } = state.data;
  const groups = groupByFloor(floors ?? [], places);
  const list = places.length
    ? groups.map(
        (group, index) =>
          html`<section class="floor" aria-labelledby="floor-${index}"><h2 id="floor-${index}">${group.name}</h2>
<ul class="place-grid">${group.places.map(placeCard)}</ul></section>`,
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
  return html`${title}${isAdmin && addPlace.open ? addPlaceForm(addPlace, places) : ""}${list}${staleBlock}`;
}

// The subject name for breadcrumbs and the title, once the Place has loaded.
export function placeName(state) {
  return state.status === "ready" ? state.data.name : null;
}

function referenceList(room, isAdmin) {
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
    return html`<div><dt>${STRINGS.functions[group.function]}</dt><dd>${body}</dd></div>`;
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

function noneLeft(showAll, anyChosen) {
  if (showAll) {
    return anyChosen ? STRINGS.places.noMoreAnywhere : STRINGS.places.noneAnywhere;
  }
  return anyChosen ? STRINGS.places.noMoreInArea : STRINGS.places.noneInArea;
}

function fieldPicks(place, draft, group, field, showAll, disabled) {
  const kind = STRINGS.places[field.kind];
  const item = STRINGS.places.singular[field.kind];
  const name = STRINGS.functions[group.function];
  const rows = draft[field.key].map(
    (_, index) =>
      html`<div class="pick-row">${pickSelect(place, draft, field, index, showAll, disabled, STRINGS.places.pickLabel(name, item, index + 1))}<button type="button" class="secondary" data-action="remove-pick" data-field="${field.key}" data-index="${index}" aria-label="${STRINGS.places.removeLabel(name, item, index + 1)}" ${disabled}>${STRINGS.places.remove}</button></div>`,
  );
  const available = pickOptions(place.candidates, draft, field.key, "new", showAll);
  const adder = available.length
    ? html`<div class="pick-row">${pickSelect(place, draft, field, "new", showAll, disabled, STRINGS.places.addLabel(name, item))}</div>`
    : html`<p class="subject-meta">${noneLeft(showAll, rows.length > 0)}</p>`;
  return html`<div class="field-group"><p class="field-kind">${kind}</p>${rows}${adder}</div>`;
}

function roomForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  const draft = form.draft ?? startDraft(place);
  const showAll = form.showAll ?? {};
  const groups = FUNCTION_FIELDS.map((group) => {
    const all = Boolean(showAll[group.function]);
    return html`<fieldset><legend>${STRINGS.functions[group.function]}</legend>
<label class="show-all"><input type="checkbox" data-show-all="${group.function}" ${all ? html`checked` : ""} ${disabled}> ${STRINGS.places.showAll}</label>
${group.fields.map((field) => fieldPicks(place, draft, group, field, all, disabled))}
${group.function === "interface" ? html`<p class="subject-meta">${STRINGS.places.interfaceNote}</p>` : ""}</fieldset>`;
  });
  return html`<form class="room-form" data-form="room" novalidate>
${groups}
<p class="notice">${STRINGS.places.formScope}</p>
<div class="form-actions">
  <button type="submit" class="action" ${disabled}>${form.pending ? STRINGS.places.saving : STRINGS.places.save}</button>
  <button type="button" class="secondary" data-action="cancel-room-form" ${disabled}>${STRINGS.places.cancel}</button>
</div>
${form.error ? html`<p role="alert" class="form-error">${STRINGS.writeErrors[form.error]}</p>` : ""}
</form>`;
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
  const header = html`<h2>${STRINGS.places.roomTitle}</h2><p class="notice">${STRINGS.places.roomIntro}</p>`;
  const saved = notice === "saved" ? html`<p class="success" role="status">${STRINGS.places.saved}</p>` : "";
  const staleNote = place.stale ? html`<p class="notice warning-box">${STRINGS.places.staleArea}</p>` : "";
  const room = place.room;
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
  return html`<section class="room">${header}${saved}${staleNote}${referenceList(room, isAdmin)}
${canEdit ? html`<p><button type="button" class="action" data-action="open-room-form">${STRINGS.places.editRoom}</button></p>` : ""}</section>`;
}
