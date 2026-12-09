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

function roomStatus(room) {
  if (!room) {
    return html`<span class="status">${STRINGS.places.noRoom}</span>`;
  }
  if (!room.readable) {
    return html`<span class="status warning">${STRINGS.places.unreadable}</span>`;
  }
  const functions = Object.values(room.functions);
  const count = functions.reduce((total, item) => total + item.count, 0);
  const missing = functions.reduce((total, item) => total + item.missing, 0);
  return html`<span class="status configured">${STRINGS.places.roomConfigured} · ${STRINGS.places.references(count)}${missing ? html` · <span class="warning">${STRINGS.places.missing(missing)}</span>` : ""}</span>`;
}

function addPlaceBlock(addPlace, places) {
  if (!addPlace.open) {
    return html`<p><button type="button" class="action" data-action="open-add-place">${STRINGS.places.addPlace}</button></p>`;
  }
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

export function renderPlacesList(state, { isAdmin, addPlace }) {
  const title = html`<div class="title-row">${subjectIcon("places", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.places}</h1></div>
<p>${STRINGS.places.intro}</p>`;
  if (state.status === "error") {
    return html`${title}${retryBlock(state)}`;
  }
  if (state.status !== "ready") {
    return html`${title}${loading()}`;
  }
  const { places, stale_rooms: stale } = state.data;
  const list = places.length
    ? html`<ul class="subject-list">${places.map(
        (place) =>
          html`<li><a href="${placePath(place.area_id)}" data-nav>${subjectIcon("places", 24)}<span class="subject-text"><span class="subject-name">${place.name}</span>${place.floor ? html`<span class="subject-meta">${place.floor}</span>` : ""}${roomStatus(place.room)}</span></a></li>`,
      )}</ul>`
    : html`<p class="notice">${STRINGS.places.empty}${isAdmin ? html` ${STRINGS.places.emptyAdmin}` : ""}</p>`;
  const staleBlock = stale.length
    ? html`<section aria-labelledby="stale-title"><h2 id="stale-title">${STRINGS.places.staleTitle}</h2>
<p class="notice">${STRINGS.places.staleIntro}</p>
<ul class="subject-list">${stale.map(
        (room) =>
          html`<li><a href="${placePath(room.area_id)}" data-nav>${subjectIcon("places", 24)}<span class="subject-text"><span class="subject-name">${room.name}</span></span></a></li>`,
      )}</ul></section>`
    : "";
  return html`${title}${isAdmin ? addPlaceBlock(addPlace, places) : ""}${list}${staleBlock}`;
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

function isChecked(option, field, draft) {
  return draft ? draft.some(([key, id]) => key === field && id === option.id) : option.selected;
}

function roomForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  const groups = FUNCTION_FIELDS.map(
    (group) =>
      html`<fieldset><legend>${STRINGS.functions[group.function]}</legend>${group.fields.map((field) => {
        const options = place.candidates[field.key] ?? [];
        const items = options.length
          ? html`<ul class="choices">${options.map(
              (option) =>
                html`<li><label><input type="checkbox" data-field="${field.key}" value="${option.id}" ${isChecked(option, field.key, form.draft) ? html`checked` : ""} ${disabled}><span class="choice-text"><span>${option.label}</span>${option.label !== option.id ? html` <span class="subject-meta">${option.id}</span>` : ""}${option.exists ? "" : html` <span class="warning">${STRINGS.places.missingTag}</span>`}</span></label></li>`,
            )}</ul>`
          : html`<p class="subject-meta">${STRINGS.places.noneInArea}</p>`;
        return html`<div class="field-group"><p class="field-kind">${STRINGS.places[field.kind]}</p>${items}</div>`;
      })}</fieldset>`,
  );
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
