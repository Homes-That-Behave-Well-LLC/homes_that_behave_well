// The Places workspace (Issue #226, Slice 2). Pure functions from state to escaped
// markup, plus the small helpers the panel uses to build requests.
//
// A Place is a native Home Assistant Area (DL-09, DL-31); its BehavesWell Room is the
// existing Room subentry for that Area. A Merged Place is the DL-159 overlay over
// member Areas (DL-162). Foundation (Layer 0) owns Room Interaction Function
// Assignments and Room vocabulary, so both are shown under the Foundation perspective.

import { combobox, mdiIcon } from "./combobox.js";
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { mergeEligible, placeCards, unmergeReady } from "./merge.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";
import {
  renderVocabularyEditor,
  renderVocabularyView,
  startGroups,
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
  vocabulary_in_use: "vocabulary_in_use",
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
    found.set(`${record.field}|${record.id}`, {
      field: record.field,
      id: record.id,
      label: record.label,
      exists: record.exists,
      stored: true,
      commissioned: record.commissioned !== false,
    });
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
          found.set(key, { field, id, label: info.label, exists: info.exists, stored: false, commissioned: true });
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

// Every stored reference, field by field: a Room write always sends them all, so a save
// from one card never drops an assignment another card shows.
export function storedSelections(place) {
  return Object.fromEntries(ALL_FIELDS.map((key) => [key, [...(place.current?.[key] ?? [])]]));
}

// The Room Interaction write for the household's changed roles only (DL-169). Each changed
// role names its new default; every other role is omitted, so its stored default is kept.
// A role that only has a proposal sends nothing: discovery never saves a default.
export function interactionChanges(place, choices) {
  const selections = storedSelections(place);
  const defaults = {};
  for (const fn of ROLE_FUNCTIONS) {
    if (!Object.hasOwn(choices ?? {}, fn)) {
      continue;
    }
    const choice = choices[fn];
    if (choice && !selections[choice.field].includes(choice.id)) {
      selections[choice.field].push(choice.id);
    }
    defaults[fn] = choice ? { field: choice.field, id: choice.id } : null;
  }
  return { selections, defaults };
}

// A choice equal to what is already saved is not a change, so it never shows Save.
export function sameAsSaved(place, fn, choice) {
  const state = roleState(place, startGroups(place), {}, fn);
  return state.status === "confirmed" && choice !== null && state.choice.field === choice.field && state.choice.id === choice.id;
}

const ROLE_ICONS = Object.freeze({
  voice_input: "microphone",
  spoken_response_output: "speaker",
  interface: "tablet",
  physical_remote: "remote",
});

const ATTENTION = new Set(["choose", "removed"]);

function tag(text, warning = false) {
  return html` <span class="status${warning ? " warning" : ""}">${text}</span>`;
}

function candidateValue(candidate) {
  return `${candidate.field}|${candidate.id}`;
}

// One Room Interaction row: the role on the left, the commissioned resource on the right.
// None: Not configured. One: its name. Several: a searchable selector (DL-169).
function roleRow(place, form, fn, { editable, disabled }) {
  const label = STRINGS.functions[fn];
  const state = roleState(place, startGroups(place), form?.defaults ?? {}, fn);
  const candidates = state.candidates;
  let value;
  let note = "";
  if (!candidates.length) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else if (candidates.length === 1 || !editable) {
    const shown = state.choice ?? (candidates.length === 1 ? candidates[0] : null);
    if (!shown) {
      value = html`<span class="warning">${STRINGS.places.roleChooseDefault}</span>`;
    } else {
      const status =
        state.status === "confirmed"
          ? html`${shown.exists ? "" : tag(STRINGS.places.unavailableTag, true)}${shown.commissioned === false ? tag(STRINGS.places.needsCommissioningTag, true) : ""}`
          : state.status === "chosen"
            ? tag(STRINGS.places.notSavedTag)
            : tag(STRINGS.places.proposedTag);
      value = html`<span class="setup-value">${shown.label}</span>${status}`;
      if (editable && state.status !== "confirmed" && state.status !== "chosen") {
        note = html`<p><button type="button" class="secondary" data-action="confirm-role" data-fn="${fn}" data-value="${candidateValue(shown)}" ${disabled}>${STRINGS.places.useThis}</button></p>`;
      }
    }
  } else {
    const options = candidates.map((c) => ({
      id: candidateValue(c),
      label: c.label,
      secondary: c.exists ? (c.id === c.label ? "" : c.id) : STRINGS.places.unavailableTag,
      domain: c.id.includes(".") ? c.id.split(".", 1)[0] : null,
    }));
    value = combobox({
      key: `role:${fn}`,
      label,
      placeholder: STRINGS.places.chooseResource,
      options,
      capability: detailFor(place, fn).source?.capability ?? null,
      empty: STRINGS.places.noMatches,
      disabled,
      selected: state.choice ? { id: candidateValue(state.choice), label: state.choice.label } : null,
    });
    const attention = ATTENTION.has(state.status) || (state.status === "confirmed" && !state.choice.exists);
    const uncommissioned = state.status === "confirmed" && state.choice.commissioned === false;
    if (attention || state.status === "chosen") {
      const text =
        state.status === "chosen"
          ? STRINGS.places.notSavedTag
          : state.status === "confirmed"
            ? STRINGS.places.roleUnavailable(state.choice.label)
            : state.status === "removed"
              ? STRINGS.places.roleRemoved
              : STRINGS.places.roleChooseDefault;
      note = html`<p class="role-status${attention ? " warning" : ""}">${text}</p>`;
    }
    if (uncommissioned) {
      note = html`${note}<p class="role-status warning">${STRINGS.places.needsCommissioningTag}</p>`;
    }
  }
  return html`<div class="setup-row"><dt>${mdiIcon(ROLE_ICONS[fn], 20)}<span>${label}</span></dt><dd>${value}${note}</dd></div>`;
}

// Everyone else sees whether each role is configured, never which resource (O3).
function roleSummaryRow(place, fn) {
  const summary = place.room?.functions?.[fn];
  const value = summary?.count
    ? html`${STRINGS.places.configured}${summary.missing ? tag(STRINGS.places.missing(summary.missing), true) : ""}`
    : html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  return html`<div class="setup-row"><dt>${mdiIcon(ROLE_ICONS[fn], 20)}<span>${STRINGS.functions[fn]}</span></dt><dd>${value}</dd></div>`;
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
    return html`<p class="success" role="status" id="${card}-feedback" tabindex="-1">${STRINGS.places.saved}</p>`;
  }
  return "";
}

function saveSelections(form, card, changed) {
  if (!changed) {
    return "";
  }
  const pending = form.pending === card;
  return html`<div class="card-actions"><button type="button" class="action" data-action="save-${card}" ${form.pending ? html`disabled` : ""}>${pending ? STRINGS.places.saving : STRINGS.places.saveSelections}</button></div>`;
}

export function interactionChanged(place, form) {
  return Boolean(form) && Object.keys(form.defaults ?? {}).length > 0 && Boolean(place.interaction);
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

// --- Room Environment (DL-62, DL-157) -------------------------------------------------
//
// Temperature and Humidity are the native Area settings: where set, that setting is the
// Primary Authority. Changing it is Home Assistant's own Area update, which only an
// Administrator may make. Nothing is averaged and nothing is chosen automatically.

export const NATIVE_PURPOSES = Object.freeze(["temperature", "humidity"]);

// Environmental Purposes (DL-60) and Asset Intelligence signals with no Primary Authority
// record yet: listed, never silently dropped. Discovery and commissioning do not wait for
// one (DL-170); choosing an authority for them does.
export const PENDING_PURPOSES = Object.freeze([
  "dew_point",
  "illuminance",
  "uv",
  "voc",
  "formaldehyde",
  "ozone",
  "nitrogen_dioxide",
  "co2",
  "pm25",
  "pm10",
  "mold",
  "leak",
  "pressure",
  "vibration",
  "noise",
]);

export function environmentOptions(detail) {
  const authority = detail?.authority ?? null;
  const candidates = detail?.candidates ?? [];
  return authority ? [authority, ...candidates.filter((c) => c.id !== authority.id)] : [...candidates];
}

// The native Area update for the household's changed purposes only.
export function environmentChanges(place, choices) {
  const changes = {};
  for (const purpose of NATIVE_PURPOSES) {
    const choice = choices?.[purpose];
    const authority = place.environment?.purposes?.[purpose]?.authority?.id ?? null;
    if (choice && choice !== authority) {
      changes[`${purpose}_entity_id`] = choice;
    }
  }
  return changes;
}

function reading(source) {
  if (!source) {
    return "";
  }
  if (!source.available) {
    return tag(STRINGS.places.unavailableTag, true);
  }
  return source.value !== null && source.value !== undefined
    ? html` <span class="subject-meta">${source.value}${source.unit ? ` ${source.unit}` : ""}</span>`
    : "";
}

function nativeRow(place, form, purpose, { editable, disabled }) {
  const detail = place.environment.purposes[purpose];
  const authority = detail.authority;
  const options = environmentOptions(detail);
  const pendingId = form?.environment?.[purpose] ?? null;
  const pending = pendingId ? options.find((o) => o.id === pendingId) ?? null : null;
  const current = pending ?? authority;
  let value;
  let note = "";
  if (!options.length) {
    value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
  } else if (options.length === 1 || !editable) {
    const shown = current ?? (editable ? options[0] : null);
    if (!shown) {
      value = html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`;
    } else {
      const status = pending
        ? tag(STRINGS.places.notSavedTag)
        : authority
          ? authority.commissioned === false
            ? tag(STRINGS.places.needsCommissioningTag, true)
            : ""
          : tag(STRINGS.places.proposedTag);
      value = html`<span class="setup-value">${shown.label}</span>${reading(shown)}${status}`;
      if (editable && !authority && !pending) {
        note = html`<p><button type="button" class="secondary" data-action="confirm-environment" data-purpose="${purpose}" data-value="${shown.id}" ${disabled}>${STRINGS.places.useThisSource}</button></p>`;
      }
    }
  } else {
    value = html`${combobox({
      key: `env:${purpose}`,
      label: STRINGS.environment[purpose],
      placeholder: STRINGS.places.chooseResource,
      options: options.map((o) => ({
        id: o.id,
        label: o.label,
        secondary: o.available ? `${o.value ?? ""}${o.unit ? ` ${o.unit}` : ""}`.trim() : STRINGS.places.unavailableTag,
        domain: "sensor",
      })),
      capability: purpose,
      empty: STRINGS.places.noMatches,
      disabled,
      selected: current ? { id: current.id, label: current.label } : null,
    })}${pending ? html`<p class="role-status">${STRINGS.places.notSavedTag}</p>` : authority ? html`<p class="role-status">${reading(authority)}</p>` : ""}`;
  }
  return html`<div class="setup-row"><dt>${mdiIcon(purpose === "temperature" ? "thermometer" : "water-percent", 20)}<span>${STRINGS.environment[purpose]}</span></dt><dd>${value}${note}</dd></div>`;
}

function mergedRow(place, purpose) {
  const constituents = place.environment.purposes[purpose].constituents ?? [];
  const items = constituents.map(
    (c) =>
      html`<li>${c.name}: ${c.authority ? html`${c.authority.label}${reading(c.authority)}` : html`<span class="subject-meta">${STRINGS.places.notConfigured}</span>`}</li>`,
  );
  return html`<div class="setup-row"><dt>${mdiIcon(purpose === "temperature" ? "thermometer" : "water-percent", 20)}<span>${STRINGS.environment[purpose]}</span></dt><dd><span class="subject-meta">${STRINGS.environment.mergedUnset}</span><ul class="references">${items}</ul></dd></div>`;
}

export function environmentChanged(place, form) {
  return Boolean(form) && Object.keys(environmentChanges(place, form.environment)).length > 0;
}

function environmentCard(place, form, isAdmin) {
  const env = place.environment;
  if (!env) {
    return "";
  }
  const disabled = form?.pending ? html`disabled` : "";
  const merged = env.mode === "merged";
  const editable = Boolean(form) && isAdmin && env.can_change;
  const rows = NATIVE_PURPOSES.map((purpose) =>
    merged ? mergedRow(place, purpose) : nativeRow(place, form, purpose, { editable, disabled }),
  );
  const native = merged
    ? html`<p class="notice warning-box">${STRINGS.environment.mergedDecision}</p>`
    : isAdmin
      ? html`<p class="subject-meta">${STRINGS.environment.nativeNote} <a href="/config/areas/area/${place.area_id}" data-nav>${STRINGS.environment.openArea}</a></p>`
      : html`<p class="subject-meta">${STRINGS.environment.nativeNoteUser}</p>`;
  const pending = html`<details class="pending-purposes"><summary>${STRINGS.environment.pendingTitle(PENDING_PURPOSES.length)}</summary>
<p class="subject-meta">${STRINGS.environment.pendingReason}</p>
<ul class="references">${PENDING_PURPOSES.map((p) => html`<li>${STRINGS.environment.pending[p]}</li>`)}</ul>
<p class="subject-meta">${STRINGS.environment.moldNote}</p></details>`;
  return html`<section class="setup-card" aria-labelledby="environment-title"><h3 id="environment-title" class="card-title">${STRINGS.environment.title}</h3>
<p class="card-intro">${STRINGS.environment.intro}</p>
<dl class="setup-rows">${rows}</dl>
${native}
${editable ? saveSelections(form, "environment", environmentChanged(place, form)) : ""}${cardFeedback(form, "environment")}
${pending}</section>`;
}

// --- Devices & Capabilities -------------------------------------------------------------

function devicesCard(place, form, isAdmin) {
  if (form) {
    const disabled = form.pending ? html`disabled` : "";
    const groups = form.groups ?? startGroups(place);
    return html`<form class="room-form setup-card" data-form="vocabulary" novalidate>
${renderVocabularyEditor(place, form, groups, disabled)}
<p class="subject-meta">${place.kind === "merged" ? STRINGS.places.formScopeMerged : STRINGS.places.formScope}</p>
${form.pending === "vocabulary" ? html`<p class="subject-meta" role="status">${STRINGS.places.saving}</p>` : ""}${cardFeedback(form, "vocabulary")}
</form>`;
  }
  const view = renderVocabularyView(place, isAdmin);
  return view ? html`<div class="setup-card">${view}</div>` : "";
}

function mergedNameForm(place, form) {
  const disabled = form.pending ? html`disabled` : "";
  return html`<form class="inline-form merged-name" data-form="merged-name" novalidate><div class="field-row"><label for="merged-name">${STRINGS.places.mergedName}</label><input id="merged-name" type="text" autocomplete="off" data-merged-name value="${form.name ?? place.name}" ${disabled}></div>
<div class="form-actions"><button type="submit" class="secondary" ${disabled}>${form.pending === "name" ? STRINGS.places.saving : STRINGS.places.rename}</button></div>${cardFeedback(form, "name")}</form>`;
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
export function renderPlaceFoundation(state, { isAdmin, form, notice = null }) {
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
      ? html`<p class="notice warning-box" role="alert">${STRINGS.places.refreshFailed} <button type="button" class="secondary" data-action="reload-data">${STRINGS.retry}</button></p>`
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
  return html`<section class="room">${header}${saved}${staleNote}${notRoom}
${workspace && place.kind === "merged" ? mergedNameForm(place, workspace) : ""}
${room || editable ? interactionCard(place, workspace, editable) : ""}
${environmentCard(place, workspace, isAdmin)}
${room || editable ? devicesCard(place, workspace, isAdmin) : ""}</section>`;
}
