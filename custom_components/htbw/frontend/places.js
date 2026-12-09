// The Places workspace (Issue #226, Slice 2). Pure functions from state to escaped
// markup, plus the small helpers the panel uses to build requests.
//
// A Place is a native Home Assistant Area (DL-09, DL-31); its BehavesWell Room is the
// existing Room subentry for that Area. A Merged Place is the DL-159 overlay over
// member Areas (DL-162). Foundation (Layer 0) owns Room Interaction Function
// Assignments and Room vocabulary, so both are shown under the Foundation perspective.

import { mdiIcon } from "./combobox.js";
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { mergeEligible, placeCards, unmergeReady } from "./merge.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";
import {
  renderVocabularyEditor,
  renderVocabularyView,
  startGroups,
  startNames,
  targetInfo,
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
  interaction_not_commissioned: "interaction_not_commissioned",
  interaction_no_default: "invalid",
  interaction_invalid: "invalid",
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

function referenceList(room, isAdmin, names = {}, interaction = null) {
  return html`<dl class="functions">${FUNCTION_FIELDS.map((group) => {
    const summary = room.functions[group.function];
    const resolved = interaction?.[group.function]?.default ?? null;
    let body;
    if (isAdmin && room.references) {
      const refs = room.references.filter((ref) => ref.function === group.function);
      const isDefault = (ref) =>
        resolved && resolved.reference_type === ref.reference_type && resolved.reference_id === ref.reference_id;
      body = refs.length
        ? html`<ul class="references">${refs.map(
            (ref) =>
              html`<li>${ref.label}${ref.label !== ref.reference_id ? html` <span class="subject-meta">${ref.reference_id}</span>` : ""}${isDefault(ref) ? html` <span class="status configured">${STRINGS.places.defaultTag}</span>` : ""}${ref.exists ? "" : html` <span class="warning">${STRINGS.places.missingTag}</span>`}</li>`,
          )}</ul>${resolved ? "" : refs.length > 1 ? html`<span class="warning">${STRINGS.places.roleChooseDefault}</span>` : ""}`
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

// --- Room Interaction defaults (pure, so they can be tested without a browser) -------
//
// Devices & Capabilities is the single commissioning interface (DL-169). A role's
// candidates are the Place's stored Room Interaction records (existing assignments, kept
// without re-enrollment) and the commissioned members of the role's family that meet the
// role's own rule. Capability membership is not role eligibility: a Media group may hold
// a TV the household never wants to answer it, so a candidate is only ever proposed.

const NO_DETAIL = Object.freeze({ default: null, marked: false, declined: false, records: [], source: null });

function detailFor(place, fn) {
  return place.interaction?.[fn] ?? NO_DETAIL;
}

export function roleCandidates(place, groups, fn) {
  const detail = detailFor(place, fn);
  const found = new Map();
  for (const record of detail.records ?? []) {
    found.set(`${record.field}|${record.id}`, { field: record.field, id: record.id, label: record.label, exists: record.exists, stored: true });
  }
  const source = detail.source;
  if (source) {
    const kinds = place.capability_kinds ?? {};
    for (const group of groups) {
      if (group.capability !== source.capability) {
        continue;
      }
      const device = kinds[group.capability] === "device";
      const field = device ? source.device_field : source.entity_field;
      if (!field) {
        continue;
      }
      for (const id of group.targets) {
        const eligible = device ? source.domains === null : !source.domains || source.domains.includes(id.split(".", 1)[0]);
        const key = `${field}|${id}`;
        if (eligible && !found.has(key)) {
          const info = targetInfo(place, id);
          found.set(key, { field, id, label: info.label, exists: info.exists, stored: false });
        }
      }
    }
  }
  return [...found.values()];
}

// status: confirmed | chosen | proposed | choose | not_configured | removed | attention.
// choices: the household's unsaved choices, { fn: { field, id } | null }.
export function roleState(place, groups, choices, fn) {
  const detail = detailFor(place, fn);
  const candidates = roleCandidates(place, groups, fn);
  const find = (choice) => candidates.find((c) => c.field === choice.field && c.id === choice.id) ?? null;
  if (Object.hasOwn(choices ?? {}, fn)) {
    const choice = choices[fn];
    return choice === null
      ? { status: "removed", choice: null, candidates }
      : { status: "chosen", choice: find(choice) ?? { ...choice, label: choice.id, exists: false }, candidates };
  }
  if (detail.default) {
    const record = (detail.records ?? []).find((r) => r.id === detail.default.reference_id);
    const choice = record ? find(record) : null;
    if (choice) {
      return { status: "confirmed", choice, legacy: !detail.marked, candidates };
    }
  }
  if (detail.declined) {
    return { status: "removed", choice: null, candidates };
  }
  if (!candidates.length) {
    return { status: "not_configured", choice: null, candidates };
  }
  if (candidates.length === 1) {
    return { status: "proposed", choice: candidates[0], candidates };
  }
  return { status: "choose", choice: null, candidates };
}

export const ROLE_FUNCTIONS = Object.freeze(FUNCTION_FIELDS.map((group) => group.function));

// The Room write: every stored participating reference stays selected (Room Interaction
// never drops one), plus each role's default. Defaults sent: a choice or removal, a
// proposal (saving confirms it), and a legacy single assignment (saving marks it).
export function interactionPayload(place, groups, choices) {
  const selections = Object.fromEntries(ALL_FIELDS.map((key) => [key, [...(place.current?.[key] ?? [])]]));
  const defaults = {};
  for (const fn of ROLE_FUNCTIONS) {
    const state = roleState(place, groups, choices, fn);
    if (state.choice && !selections[state.choice.field].includes(state.choice.id)) {
      selections[state.choice.field].push(state.choice.id);
    }
    if (Object.hasOwn(choices ?? {}, fn) || state.status === "proposed" || (state.status === "confirmed" && state.legacy)) {
      defaults[fn] = state.choice ? { field: state.choice.field, id: state.choice.id } : null;
    }
  }
  return { selections, defaults };
}

function roleStatusText(state, fn, place) {
  const family = STRINGS.capabilities[detailFor(place, fn).source?.capability] ?? "";
  switch (state.status) {
    case "confirmed":
      return state.choice.exists ? STRINGS.places.roleConfirmed(state.choice.label) : STRINGS.places.roleUnavailable(state.choice.label);
    case "chosen":
      return STRINGS.places.roleChosen(state.choice.label);
    case "proposed":
      return STRINGS.places.roleProposed(state.choice.label);
    case "choose":
      return STRINGS.places.roleChooseDefault;
    case "removed":
      return STRINGS.places.roleRemoved;
    default:
      return STRINGS.places.roleNotConfigured(family);
  }
}

const ROLE_ICONS = Object.freeze({
  voice_input: "microphone",
  spoken_response_output: "speaker",
  interface: "tablet",
  physical_remote: "remote",
});

const ATTENTION = new Set(["choose", "removed"]);

function roleFieldset(place, groups, form, names, fn, disabled) {
  const label = STRINGS.functions[fn];
  const state = roleState(place, groups, form.defaults ?? {}, fn);
  const detail = detailFor(place, fn);
  const attention = ATTENTION.has(state.status) || (state.status === "confirmed" && !state.choice.exists);
  const status = html`<p class="role-status${attention ? " warning" : ""}" id="role-status-${fn}" tabindex="-1">${roleStatusText(state, fn, place)}</p>`;
  const radios = state.candidates.length
    ? html`<div class="role-choices" role="radiogroup" aria-labelledby="role-legend-${fn}" aria-describedby="role-status-${fn}">${state.candidates.map(
        (c) =>
          html`<label class="role-choice"><input type="radio" name="default-${fn}" data-default-fn="${fn}" data-field="${c.field}" value="${c.id}" ${state.choice && state.choice.field === c.field && state.choice.id === c.id ? html`checked` : ""} ${disabled}>${mdiIcon(ROLE_ICONS[fn], 20)}<span>${c.label}${c.exists ? "" : html` <span class="warning">(${STRINGS.places.missingTag})</span>`}</span></label>`,
      )}</div>`
    : "";
  const canRemove = Boolean(detail.default) && state.status !== "removed";
  const remove = canRemove
    ? html`<p><button type="button" class="secondary" data-action="remove-default" data-fn="${fn}" ${disabled}>${STRINGS.places.removeDefault}</button></p>`
    : "";
  return html`<fieldset class="role"><legend id="role-legend-${fn}">${label}</legend>
<div class="field-row"><label for="name-${fn}">${STRINGS.places.whatCalled}</label><input id="name-${fn}" type="text" autocomplete="off" data-name="${fn}" value="${names[fn] ?? ""}" placeholder="${STRINGS.places.functionNameHint(label)}" ${disabled}></div>
${status}${radios}${remove}</fieldset>`;
}

function roomForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  const names = form.names ?? startNames(place);
  const groups = form.groups ?? startGroups(place);
  const merged = place.kind === "merged";
  const nameField = merged
    ? html`<div class="field-row"><label for="merged-name">${STRINGS.places.mergedName}</label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="${form.name ?? place.name}" ${disabled}></div>`
    : "";
  const fieldsets = ROLE_FUNCTIONS.map((fn) => roleFieldset(place, groups, form, names, fn, disabled));
  return html`<form class="room-form" data-form="room" novalidate>
${nameField}
<section class="interaction" aria-labelledby="interaction-title"><h2 id="interaction-title">${STRINGS.places.interactionTitle}</h2>
<p class="notice">${STRINGS.places.interactionIntro}</p>
${fieldsets}</section>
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
  const canEdit = isAdmin && !place.stale && Boolean(place.interaction);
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
  return html`<section class="room">${header}${saved}${staleNote}${countsLine(place)}${referenceList(room, isAdmin, place.function_names ?? {}, place.interaction)}
${renderVocabularyView(place, isAdmin)}
${canEdit ? html`<p><button type="button" class="action" data-action="open-room-form">${STRINGS.places.editRoom}</button></p>` : ""}</section>`;
}
