// The Assets pages (WP-50, #222; DL-322, DL-328): the list of the home's Assets, and one Asset's Overview and
// Setup tabs, as Places and People have. Pure functions from the backend's view and the unsaved
// input to escaped markup. What a viewer may not have is never in the view, so nothing here hides
// anything; whoever can't change an Asset gets no Setup to fill in.

import { adviceOverviewCard, adviceSetupCard, homeAdvice, notMeasured } from "./asset-advice.js";
import { activityColumn } from "./activity.js";
import { lineShown, profileOverviewCard, profileSetupCard, whyField, whyShown } from "./asset-profile.js";
import { custodyDiffers, custodyOverviewCard, custodySetupCard } from "./asset-custody.js";
import { documentDiffers, documentOverviewCard, documentReady, documentSetupCard } from "./asset-docs.js";
import { dutyDiffers, dutyOverviewCard, dutySetupCard, dutyStands, visitReady } from "./asset-duty.js";
import { SENT, photosOf, researchThis, researchable } from "./asset-photo.js";
import { worthOverviewCard, worthSetupCard } from "./asset-worth.js";
import { combobox, mdiIcon, normalize } from "./combobox.js";
import { frameworkSections } from "./framework-section.js";
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { labelPicker } from "./labels.js";
import { loading, overviewCard, placePath, retryBlock, setupLink, statusRow } from "./places.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const T = STRINGS.assets;
const LIST = "assets";
// Pages under /assets that are no Asset: an Asset's identifier always starts with "asset~".
export const NEW_ASSET = "new";

export function assetPath(id, perspective = null) {
  return buildPath({ destination: "assets", subjectId: id, perspective });
}

export function isAssetSubject(subjectId) {
  return Boolean(subjectId) && subjectId.startsWith("asset~");
}

// The lists and the Add page share one answer; an Asset has its own.
export function assetsKey(subjectId) {
  return isAssetSubject(subjectId) ? `asset:${subjectId}` : LIST;
}

// --- Unsaved input ---------------------------------------------------------------------------

export const ASSET_CARDS = Object.freeze(["about", "place", "details", "worth", "value", "duty", "visit", "document", "custody", "checkin", "photos", "profile", "limits", "matters", "descriptions"]);
const CARD_OF = { area_id: "place", "detail:placement": "place", level: "matters", reason: "matters", caretakers: "matters", "why:well": "profile", "ai:well": "profile" };
const OWN = ["danger_low", "danger_high", "weight", "hours"]; // what a limit may say beyond its low and high (DL-331)
const LIMIT = ["low", "high", "na", "unit", ...OWN];
const WHY = ["why", "ai"]; // its care profile's lines: the text, and what the AI proposed (DL-332)
const WATER = "leak";
const MAPS = { detail: "details", placement: "placement", description: "descriptions", worth: "worth" };
const MAP_CARDS = { detail: "details", placement: "place", description: "descriptions", worth: "worth" };
// What is added as one more record, as "f:<form>:<field>", and what each can't do without. Its
// form is a card of its own, with its own Save.
const FORMS = { value: ["date", "amount", "method"], duty: ["name"], visit: ["duty", "date"], document: ["title"], custody: ["holder", "begin"], checkin: ["end"], photos: [] };

function cardOf(field) {
  const [kind, form] = field.split(":");
  return (kind === "f" ? form : null) ?? CARD_OF[field] ?? MAP_CARDS[kind] ?? (LIMIT.includes(kind) || WHY.includes(kind) ? "limits" : "about");
}

const limitOf = (asset, purpose) => asset.limits.find((l) => l.purpose === purpose);

// What one reading's two values and its N/A box say together.
function limitShown(asset, draft, purpose) {
  const shown = (kind) => tidy(shownValue(asset, draft, `${kind}:${purpose}`));
  if (shown("na")) {
    return { applies: false };
  }
  const [low, high] = ["low", "high"].map((kind) => (shown(kind) === "" ? null : Number(shown(kind))));
  if (low === null && high === null) {
    return null;
  }
  const own = OWN.filter((kind) => shown(kind) !== "").map((kind) => [kind, kind === "weight" ? shown(kind) : Number(shown(kind))]);
  return { low, high, unit: shown("unit"), ...Object.fromEntries(own) };
}

function savedValue(asset, field) {
  const [kind, key] = field.split(/:(.*)/s);
  switch (kind) {
    case "detail":
      return asset.details[key] ?? "";
    case "placement":
      return asset.placement[key] ?? "";
    case "worth":
      return asset.worth.about[key] ?? "";
    case "f":
      return "";
    case "description":
      return asset.edit.descriptions[key] ?? "";
    case "low":
    case "high":
    case "danger_low":
    case "danger_high":
    case "weight":
    case "hours":
      return String(limitOf(asset, key)?.[kind] ?? "");
    case "why":
      return asset.profile?.says[key]?.text ?? "";
    case "na":
      return key === WATER ? !asset.edit.water_applies : limitOf(asset, key)?.applies === false;
    case "unit":
      return asset.edit.readings.find((r) => r.purpose === key).unit;
    case "level":
    case "reason":
      return asset.matters?.[kind] ?? "";
    case "caretakers":
      return asset.caretakers.map((c) => c.person_id);
    case "labels":
      return asset.labels.map((l) => l.label_id);
    case "device_id":
      return asset.device?.device_id ?? "";
    case "tracker_id":
      return asset.tracker?.tracker_id ?? "";
    default:
      return asset[field] ?? "";
  }
}

export function shownValue(asset, draft, field) {
  return draft?.[field] ?? savedValue(asset, field);
}

const tidy = (value) => (typeof value === "string" ? value.trim() : value);

function differs(asset, field, value) {
  const held = savedValue(asset, field);
  return Array.isArray(held) ? held.length !== value.length || held.some((v) => !value.includes(v)) : tidy(value) !== held;
}

// What one card, or without a card every card, would save: only what is different.
export function assetChanges(asset, draft, card = null) {
  const changes = {};
  if (!asset?.edit) {
    return changes;
  }
  for (const [field, value] of Object.entries(draft ?? {})) {
    if (field === "about" || field.startsWith("ai:") || (card && cardOf(field) !== card) || !differs(asset, field, value)) {
      continue;
    }
    const [kind, key] = field.split(/:(.*)/s);
    if (MAPS[kind]) {
      (changes[MAPS[kind]] ??= {})[key] = tidy(value);
    } else if (kind === "f") {
      const [form, name] = key.split(":");
      (changes[form] ??= {})[name] = tidy(value);
    } else if (kind === "why") {
      (changes.profile ??= {})[key] = lineShown(asset, draft, key);
    } else if (LIMIT.includes(kind)) {
      (changes.limits ??= {})[key] = limitShown(asset, draft, key);
    } else if (kind === "level" || kind === "reason") {
      const level = shownValue(asset, draft, "level");
      changes.matters = level ? { level, reason: shownValue(asset, draft, "reason") } : null;
    } else if (kind === "area_id" || kind === "device_id" || kind === "tracker_id") {
      changes[kind] = value || null;
    } else {
      changes[field] = tidy(value);
    }
  }
  // A duty that was opened to change it is only a change once something differs.
  if (changes.duty && !dutyDiffers(asset, changes.duty)) {
    delete changes.duty;
  }
  if (changes.document && !documentDiffers(asset, changes.document)) {
    delete changes.document;
  }
  // Without storage a photo is only for asking about it.
  if (changes.photos && !asset.edit.storage) {
    delete changes.photos;
  }
  if (changes.custody && !custodyDiffers(asset, changes.custody)) {
    delete changes.custody;
  }
  return changes;
}

const halfRepeat = (duty) => Boolean(duty && !duty.count !== !duty.unit);
const formsReady = (changes) => !halfRepeat(changes.duty) && visitReady(changes.visit) && documentReady(changes.document) && Object.entries(FORMS).every(([form, needs]) => !changes[form] || needs.every((name) => changes[form][name]));

// A reason is part of saying how much it matters, and every Asset has a name.
export function assetReady(changes) {
  return Object.keys(changes).length > 0 && changes.name !== "" && !(changes.matters && !changes.matters.reason) && formsReady(changes);
}

export function assetDirty(asset, draft) {
  return Object.keys(assetChanges(asset, draft)).length > 0;
}

// Without one card's input, once it is saved or discarded.
export function draftWithout(draft, card) {
  return Object.fromEntries(Object.entries(draft ?? {}).filter(([field]) => cardOf(field) !== card));
}

// What the Add page saves: its own fields, the suggestions that are used, and the photos.
export function newAssetChanges(draft, storage = true) {
  const changes = { name: tidy(draft?.name ?? ""), type: draft?.type ?? "other", area_id: draft?.area_id || null };
  for (const [field, value] of Object.entries(draft ?? {})) {
    const [kind, key] = field.split(/:(.*)/s);
    if ((kind === "detail" || kind === "description" || kind === "worth") && tidy(value)) {
      (changes[MAPS[kind]] ??= {})[key] = tidy(value);
    }
  }
  if (draft?.["f:value:amount"]) {
    changes.value = Object.fromEntries(["date", "amount", "method", "notes"].map((key) => [key, tidy(draft[`f:value:${key}`] ?? "")]));
  }
  if (storage && photosOf(draft).length) {
    changes.photos = { papers: photosOf(draft) };
  }
  return changes;
}

// Anything that would be lost by leaving the Add page.
export const newAssetDirty = (draft) => researchable(draft) || Object.entries(draft ?? {}).some(([field, value]) => field.includes(":") && value);

// --- The list --------------------------------------------------------------------------------

// A type's shown name: the household's own, else the one it started with (DL-329).
export function typeName(type, name) {
  return name || T.types[type] || type;
}

function belongsTo(asset) {
  return asset.area_missing ? T.areaGone : asset.area ?? T.entireHome;
}

// What the list shows: what was typed, the filters, and the column it is sorted by. Kept while
// BehavesWell is open, so opening an Asset and going back changes nothing.
export const ASSET_LIST = Object.freeze({ query: "", floor: "", place: "", type: "", status: "", care: "", documents: "", custody: "", limits: "", sort: "name", down: false });
export const ASSET_COLUMNS = Object.freeze(["name", "floor", "place", "type", "status", "care", "documents", "custody", "limits"]);
const FILTERS = ["floor", "place", "type", "status", "care", "documents", "custody", "limits"];
// Sorted by how urgent it is, not by the word.
const STATUSES = ["red", "yellow", "unknown", "green"];
const WORDS = ["name", "floor", "place", "type"]; // what typing looks in
const HOME = "~home"; // no Area or Floor identifier of Home Assistant has a "~"
const GONE = "~gone";
const NO_FLOOR = "~none";

const statusOf = (asset) => asset.status?.status ?? "unknown";
const statusPill = (status) => html`<span class="asset-status" data-asset-status="${status}">${T.statuses[status]}</span>`;

// Each Asset as one row: what is shown in each column, and what its filters compare.
function listed(view) {
  const floors = new Map((view.floors ?? []).map((floor) => [floor.floor_id, floor.name]));
  const areas = new Map(view.areas.map((area) => [area.area_id, area]));
  return view.assets.map((asset) => {
    const floorId = areas.get(asset.area_id)?.floor_id;
    const floor = floors.get(floorId) ?? "";
    return {
      id: asset.asset_id,
      keys: { floor: floor ? floorId : NO_FLOOR, place: asset.area_missing ? GONE : asset.area_id ?? HOME, type: asset.type, status: statusOf(asset), care: asset.care?.condition ?? "none", documents: asset.documents ? "some" : "none", custody: asset.away ? (asset.away.late ? "late" : "out") : "none", limits: asset.limits ? "some" : "none" },
      name: asset.name,
      floor,
      place: belongsTo(asset),
      type: typeName(asset.type, asset.type_name),
      status: T.statuses[statusOf(asset)],
      care: asset.care?.due ?? "",
      careText: asset.care ? dutyStands(asset.care) : T.duties.noneShort,
      documents: String(asset.documents ?? 0),
      custody: asset.away ? asset.away.expected ?? "9999" : "",
      custodyText: T.custody.brief(asset.away),
      limits: String(asset.limits),
    };
  });
}

// Those that match everything chosen, in the order of one column. What has no floor comes last.
export function assetRows(view, shown = ASSET_LIST) {
  const words = normalize(shown.query).split(/\s+/).filter(Boolean);
  const compare = (a, b) => a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" });
  return listed(view)
    .filter((row) => FILTERS.every((key) => !shown[key] || row.keys[key] === shown[key]))
    .filter((row) => {
      const text = normalize(WORDS.map((column) => row[column]).join(" "));
      return words.every((word) => text.includes(word));
    })
    .sort((a, b) => {
      const [one, other] = [a, b].map((row) => (shown.sort === "status" ? String(STATUSES.indexOf(row.keys.status)) : row[shown.sort]));
      const order = !one || !other ? Number(!one) - Number(!other) : compare(one, other) * (shown.down ? -1 : 1);
      return order || compare(a.name, b.name);
    });
}

// Choosing a floor keeps the chosen place only if that is on it.
export function assetListWith(view, shown, change) {
  const next = { ...shown, ...change };
  const fits = (row) => (!next.floor || row.keys.floor === next.floor) && row.keys.place === next.place;
  return next.place && !listed(view).some(fits) ? { ...next, place: "" } : next;
}

// Only what an Asset in the list has is offered; a floor narrows the places.
function filterField(rows, shown, key) {
  const names = new Map(rows.filter((row) => key !== "place" || !shown.floor || row.keys.floor === shown.floor).map((row) => [row.keys[key], key === "limits" ? T.limitsSet[row.keys.limits] : key === "documents" ? T.documents.filter[row.keys.documents] : key === "custody" ? T.custody.filter[row.keys.custody] : key === "care" ? T.duties.filter[row.keys.care] : row[key] || T.noFloor]));
  const options = [...names].sort(([, a], [, b]) => a.localeCompare(b, undefined, { numeric: true }));
  return html`<label class="list-filter" for="asset-filter-${key}"><span>${T.columns[key]}</span><select id="asset-filter-${key}" data-assets-filter="${key}">${option("", T.all[key], shown[key])}${options.map(([id, name]) => option(id, name, shown[key]))}</select></label>`;
}

function columnHead(shown, column) {
  const on = shown.sort === column;
  return html`<th scope="col" role="columnheader"${on ? html` aria-sort="${shown.down ? "descending" : "ascending"}"` : ""}><button type="button" class="sort-button" id="asset-sort-${column}" data-action="asset-sort" data-column="${column}">${T.columns[column]}<span class="sort-mark" aria-hidden="true">${on ? (shown.down ? "▼" : "▲") : ""}</span></button></th>`;
}

// The part that typing changes: how many there are, and the table.
export function renderAssetResults(view, shown = ASSET_LIST) {
  const rows = assetRows(view, shown);
  const chosen = Boolean(shown.query.trim()) || FILTERS.some((key) => shown[key]);
  const clear = chosen ? html` <button type="button" class="button outlined" data-action="asset-list-clear">${T.clearFilters}</button>` : "";
  const list = view.can_change && rows.length ? html` <button type="button" class="button outlined" data-action="asset-insurance" aria-describedby="asset-insurance-help">${T.worth.list}</button><p class="subject-meta" id="asset-insurance-help">${T.worth.listHelp}</p>` : "";
  const line = (row) => html`<tr role="row"><th scope="row" role="rowheader"><a href="${assetPath(row.id)}" data-nav>${row.name}</a></th><td role="cell" data-label="${T.columns.floor}">${row.floor || T.noFloor}</td><td role="cell" data-label="${T.columns.place}">${row.place}</td><td role="cell" data-label="${T.columns.type}">${row.type}</td><td role="cell" data-label="${T.columns.status}">${statusPill(row.keys.status)}</td><td role="cell" data-label="${T.columns.care}"><span class="asset-status" data-duty="${row.keys.care}">${row.careText}</span></td><td role="cell" data-label="${T.columns.documents}">${row.documents}</td><td role="cell" data-label="${T.columns.custody}">${row.custodyText}</td><td role="cell" data-label="${T.columns.limits}">${row.limits}</td></tr>`;
  const table = rows.length
    ? html`<table class="vocabulary-table asset-table" role="table" aria-label="${STRINGS.destinations.assets}"><thead role="rowgroup"><tr role="row">${ASSET_COLUMNS.map((column) => columnHead(shown, column))}</tr></thead>${rows.map((row) => html`<tbody role="rowgroup">${line(row)}</tbody>`)}</table>`
    : "";
  return html`<div class="list-count"><p role="status" class="subject-meta">${rows.length ? T.shown(rows.length, view.assets.length) : T.noMatch}</p>${clear}${list}</div>${table}`;
}

function addButton(view, areaId = "") {
  return view.can_change
    ? html`<div class="toolbar" role="toolbar" aria-label="${T.toolbar}"><button type="button" class="button accent" data-action="asset-add" data-area="${areaId}">${mdiIcon("plus", 18)}<span>${T.add}</span></button></div>`
    : "";
}

// The answer's own states, before there is anything to list; null when there is.
function notReady(state) {
  if (state.status === "error" && !state.data) {
    return retryBlock(state);
  }
  if (!state.data) {
    return loading();
  }
  if (!state.data.available) {
    return html`<p class="notice" role="alert">${T.cannotRead}</p>`;
  }
  return state.data.can_view ? null : html`<p class="notice" data-assets-not-permitted>${T.notPermitted}</p>`;
}

export function renderAssetsList(state, shown = ASSET_LIST, advice = null) {
  const waiting = notReady(state);
  const view = state.data;
  const title = html`<div class="title-row">${subjectIcon("assets", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.assets}</h1>${waiting ? "" : addButton(view, view.assets.find((a) => a.area_id === shown.place && !a.area_missing)?.area_id ?? "")}</div>
<p>${T.intro}</p>`;
  if (waiting) {
    return html`${title}${waiting}`;
  }
  if (!view.assets.length) {
    return html`${title}<p class="notice">${T.empty}${view.can_change ? ` ${T.emptyAdd}` : ""}</p>`;
  }
  const rows = listed(view);
  return html`${title}${homeAdvice(view, advice)}<div class="list-page"><div class="list-filters" role="group" aria-label="${T.filters}"><label class="list-filter" for="asset-search"><span>${T.search}</span><input type="search" id="asset-search" autocomplete="off" data-assets-query aria-controls="asset-results" value="${shown.query}"></label>${FILTERS.map((key) => filterField(rows, shown, key))}<label class="list-filter sort-by" for="asset-sort-by"><span>${T.sortBy}</span><select id="asset-sort-by" data-assets-sort>${ASSET_COLUMNS.map((column) => option(column, T.columns[column], shown.sort))}</select></label></div>
<div id="asset-results">${renderAssetResults(view, shown)}</div></div>`;
}

const crumbs = (name) => html`<nav class="breadcrumbs" aria-label="${STRINGS.breadcrumb}"><ol><li><a href="${buildPath({ destination: "assets" })}" data-nav>${STRINGS.destinations.assets}</a></li><li><span aria-current="page">${name}</span></li></ol></nav>`;

// --- Fields ---------------------------------------------------------------------------------

export const domId = (field) => `asset-${field.replace(/[^A-Za-z0-9_-]/g, "-")}`;
export const option = (value, name, chosen) => html`<option value="${value}"${value === chosen ? html` selected` : ""}>${name}</option>`;

export function textField(field, label, value, off, { max = 200 } = {}) {
  return html`<div class="field-row asset-field"><label for="${domId(field)}">${label}</label><input type="text" id="${domId(field)}" maxlength="${max}" autocomplete="off" data-asset-field="${field}" value="${value}"${off}></div>`;
}

export function selectField(field, label, options, off, help = "") {
  return html`<div class="field-row asset-field"><label for="${domId(field)}">${label}</label><select id="${domId(field)}" data-asset-field="${field}"${help ? html` aria-describedby="${domId(field)}-help"` : ""}${off}>${options}</select></div>${help ? html`<p class="subject-meta" id="${domId(field)}-help">${help}</p>` : ""}`;
}

function areaOptions(areas, chosen, missing = false) {
  return html`${option("", T.entireHome, chosen)}${missing ? option(chosen, T.areaGone, chosen) : ""}${areas.map((a) => option(a.area_id, a.name, chosen))}`;
}

export function outcome(state, card) {
  if (state?.error?.card === card) {
    return html`<p class="notice warning-box" role="alert" tabindex="-1" data-asset-error="${card}">${T.errors[state.error.code] ?? T.errors.unknown}</p>`;
  }
  if (state?.pending === card) {
    return html`<p class="subject-meta" role="status">${T.working}</p>`;
  }
  return state?.saved === card ? html`<p class="success" role="status" tabindex="-1" data-asset-saved="${card}">${T.saved}</p>` : "";
}

// Takes one record away, after asking.
export function dropButton(kind, id, label, off) {
  return html`<button type="button" class="button plain" data-action="asset-drop" data-kind="${kind}" data-id="${id}" aria-label="${label}"${off}>${T.drop}</button>`;
}

export function footer(asset, state, card, title, save = T.save) {
  const changes = assetChanges(asset, state?.draft, card);
  const busy = Boolean(state?.pending);
  const ready = assetReady(changes) && !busy;
  const dirty = Object.keys(changes).length > 0 && !busy;
  return html`${outcome(state, card)}<p class="care-actions"><button type="button" class="${ready ? "button accent" : "button outlined"}" data-action="asset-save" data-card="${card}" aria-label="${save === T.save ? T.saveLabel(title) : save}"${ready ? "" : html` disabled`}>${save}</button> <button type="button" class="button outlined" data-action="asset-cancel" data-card="${card}" aria-label="${T.cancelLabel(title)}"${dirty ? "" : html` disabled`}>${T.cancel}</button></p>`;
}

// --- Add an Asset ---------------------------------------------------------------------------

export function renderAssetNew(state, edit = null, research = null) {
  const waiting = notReady(state);
  const head = html`${crumbs(T.add)}<div class="title-row">${subjectIcon("assets", 32)}<h1 id="main-heading" tabindex="-1">${T.add}</h1></div>`;
  if (waiting) {
    return html`${head}${waiting}`;
  }
  const view = state.data;
  if (!view.can_change) {
    return html`${head}<p class="notice">${T.cannotAdd}</p>`;
  }
  const draft = edit?.draft ?? {};
  const off = edit?.pending ? html` disabled` : "";
  const ready = Boolean(newAssetChanges(draft).name) && !edit?.pending;
  const type = draft.type ?? "other";
  const finish = html`${outcome(edit, NEW_ASSET)}<p class="care-actions"><button type="button" class="${ready ? "button accent" : "button outlined"}" data-action="asset-create"${ready ? "" : html` disabled`}>${T.create}</button> <a class="button outlined" href="${buildPath({ destination: "assets" })}" data-nav>${T.cancel}</a></p>`;
  const about = overviewCard(
    "asset-new-title",
    T.cards.about,
    T.newIntro,
    html`${textField("name", T.name, draft.name ?? "", off, { max: 120 })}${selectField("type", T.type, view.types.map((t) => option(t.type, typeName(t.type, t.name), type)), off)}${selectField("area_id", T.belongsTo, areaOptions(view.areas, draft.area_id ?? ""), off, T.belongsHelp)}${view.can_research ? "" : finish}`,
  );
  const R = T.research;
  const asked = view.can_research
    ? researchThis({
        research,
        edit,
        view,
        storage: view.storage,
        photos: view.can_show_photos,
        here: true,
        holds: (field, value) => (draft[field] ?? (field === "type" ? "other" : "")) === value,
        needs: researchable(draft) ? "" : view.can_show_photos ? R.newNeedsPhoto : R.newNeeds,
        intro: R.newIntro,
        after: finish,
      })
    : "";
  return html`${head}<section class="room setup">${about}${asked}</section>`;
}

// --- One Asset ------------------------------------------------------------------------------

export function assetName(state) {
  return state.data?.name ?? null;
}

// Before there is an Asset to show, or null. One that is missing and one that isn't theirs to
// see have the same answer, so the page can't say which.
function assetWaiting(state) {
  if (state.status === "error" && state.error?.kind === "not_found") {
    return html`<p class="notice">${T.gone}</p><p><a href="${buildPath({ destination: "assets" })}" data-nav>${T.back}</a></p>`;
  }
  return state.data ? null : state.status === "error" ? retryBlock(state) : loading();
}

const text = (value) => html`<span class="setup-value">${value}</span>`;
const list = (items) => html`<ul class="references plain">${items.map((item) => html`<li>${item}</li>`)}</ul>`;
const personLink = (p) => (p.name ? html`<a href="${buildPath({ destination: "people", subjectId: p.person_id })}" data-nav>${p.name}</a>` : T.personGone);

function rowsCard(id, title, rows, link = "", note = "") {
  return rows.length ? overviewCard(id, title, note, html`<dl class="setup-rows">${rows}</dl>`, link) : "";
}

// The picture of an Asset (DL-341): the newest dated one among its documents, else the first by
// title. Only documents this person may open are in the list, and one of a visit isn't of it.
export function pictureOf(asset) {
  return asset?.documents?.find((one) => one.type === "photo" && one.available && !one.visit && /\.(jpe?g|png|webp)$/i.test(one.file?.name ?? "")) ?? null;
}

// ``picture``: { id, url }, once the page has it.
function pictureShown(asset, picture) {
  const one = pictureOf(asset);
  return one && picture?.url && picture.id === one.id ? html`<p class="asset-picture"><img src="${picture.url}" alt="${T.pictureAlt(asset.name)}"></p>` : "";
}

// Whoever can change it sees all that are written; anybody else the one that is for them.
function descriptionsShown(asset) {
  const none = html`<p class="subject-meta">${T.noDescription}</p>`;
  if (!asset.edit) return asset.description ? html`<p>${asset.description}</p>` : none;
  const written = Object.entries(T.descriptions).filter(([key]) => asset.edit.descriptions[key]);
  return written.length ? html`<dl class="setup-rows">${written.map(([key, name]) => statusRow(name, text(asset.edit.descriptions[key])))}</dl>` : none;
}

// Its color, and in words every reading that isn't good (DL-331).
function statusCard(asset, edit) {
  const L = T.status;
  const found = asset.status;
  const say = (r) => html`<li>${L.why[r.why](capabilityLabel(r.purpose, null))}${r.strain && r.why !== "water" ? html` <span class="subject-meta">${L.strain(r.strain)}</span>` : ""}${r.why !== "missing" && whyShown(asset, r.purpose) ? html`<p class="subject-meta">${whyShown(asset, r.purpose)}</p>` : ""}</li>`;
  const limits = asset.limits.some((limit) => limit.applies !== false);
  const body = !found
    ? html`<p>${L.noStatus}</p>`
    : found.reasons.length
      ? html`<ul class="references plain">${found.reasons.map(say)}</ul>`
      : html`<p>${limits ? L.good : L.noLimits}</p>`;
  const waiting = asset.water && !asset.water.checked;
  const water = asset.water ? html`<dl class="setup-rows">${statusRow(L.water, text(new Date(asset.water.at).toLocaleString()))}${statusRow("", text(waiting ? L.waterWaiting : L.waterChecked(new Date(asset.water.checked.at).toLocaleString(), asset.water.checked.name)))}</dl>` : "";
  const button = waiting && asset.can_change ? html`<p class="subject-meta">${L.checkHelp}</p><p class="care-actions"><button type="button" class="button accent" data-action="asset-checked"${edit?.pending ? html` disabled` : ""}>${L.checked}</button></p>` : "";
  const strained = found?.reasons.some((r) => r.strain && r.why !== "water");
  return overviewCard("asset-status-title", T.cards.status, L.intro, html`<p data-asset-status-now>${statusPill(statusOf(asset))}</p>${asset.custody.away ? html`<p class="subject-meta">${T.custody.statusNote}</p>` : ""}${body}${notMeasured(asset)}${strained ? html`<p class="subject-meta">${L.strainHelp}</p>` : ""}${water}${outcome(edit, "checked")}${button}`);
}

export function renderAssetOverview(state, { live = null, overview = null, edit = null, picture = null, collapsed = new Set() } = {}) {
  const waiting = assetWaiting(state);
  if (waiting) {
    return waiting;
  }
  const asset = state.data;
  const setup = assetPath(asset.asset_id, "setup");
  const link = (title) => setupLink(setup, title, asset.can_change);
  const C = T.cards;
  const matters = asset.matters ? [statusRow(T.level, html`${text(T.levels[asset.matters.level])}<p class="role-status subject-meta">${T.reasons[asset.matters.reason]}</p>`)] : [];
  const caretakers = asset.caretakers.length ? [statusRow(T.caretakers, list(asset.caretakers.map(personLink)))] : [];
  const device = asset.device ? [statusRow(T.device, text(asset.device.missing ? T.deviceGone : asset.device.name))] : [];
  const called = asset.called.map((c) => T.calledIn(c.name, c.place ?? T.entireHome));
  const area = asset.area_id && !asset.area_missing ? html`<a href="${placePath(asset.area_id)}" data-nav>${asset.area}</a>` : text(belongsTo(asset));
  const parts = {
    concierge: overviewCard("asset-told-title", C.told, "", html`${pictureShown(asset, picture)}${descriptionsShown(asset)}`, link(C.told)),
    stewardship: html`${statusCard(asset, edit)}${profileOverviewCard(asset, link(C.profile))}${adviceOverviewCard(asset, link(C.advice))}${dutyOverviewCard(asset, link(C.duty))}${documentOverviewCard(asset, link(C.document), edit)}${custodyOverviewCard(asset, link(C.custody))}${rowsCard("asset-matters-title", C.matters, [...matters, ...caretakers], link(C.matters))}${rowsCard("asset-limits-title", C.limits, limitsShown(asset), link(C.limits), asset.placement.sealed === "yes" ? T.sealedNote : "")}`,
    truth: html`${rowsCard("asset-where-title", T.whereNow, whereShown(asset), link(C.about))}${rowsCard("asset-details-title", C.details, Object.entries(asset.details).filter(([key]) => key !== "placement").map(([key, value]) => statusRow(T.details[key] ?? key, text(value))), link(C.details))}${worthOverviewCard(asset, link(C.worth))}`,
    foundation: html`${rowsCard("asset-place-title", C.place, placeRows(asset, area), link(C.place))}${rowsCard(
      "asset-about-title",
      C.about,
      [
        statusRow(T.type, text(typeName(asset.type, asset.type_name))),
        asset.labels.length ? statusRow(T.labels, text(asset.labels.map((l) => l.name).join(", "))) : "",
        statusRow(T.called, called.length ? list(called) : html`<span class="subject-meta">${T.notCalled}</span>`),
        ...device,
      ],
      link(C.about),
    )}`,
  };
  const unsaved = assetDirty(asset, edit?.draft) ? html`<p class="notice" role="status">${STRINGS.overview.unsavedSetup} <a href="${setup}" data-nav>${STRINGS.overview.backToSetup}</a></p>` : "";
  return html`<section class="room overview" aria-label="${STRINGS.tabs.overview}">${unsaved}<div class="overview-layout"><div class="overview-main">${frameworkSections("asset-overview", parts, collapsed)}</div>${activityColumn(overview, live)}</div></section>`;
}

function aboutCard(asset, edit, off, isAdmin, making) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const E = asset.edit;
  const device = at("device_id");
  const areas = new Map(E.areas.map((a) => [a.area_id, a.name]));
  const found = E.devices.find((d) => d.device_id === device);
  const selected = device ? { id: device, label: found?.name ?? T.deviceGone } : null;
  const picker = combobox({
    key: "asset:device",
    label: T.device,
    placeholder: T.devicePlaceholder,
    options: E.devices.map((d) => ({ id: d.device_id, label: d.name, secondary: areas.get(d.area_id) ?? "", kind: "device" })),
    empty: T.noDevice,
    disabled: off,
    selected,
    icon: "devices",
    context: found ? areas.get(found.area_id) ?? "" : "",
    clear: selected ? { label: T.clearDevice, action: "asset-clear-device", group: "", row: "" } : null,
  });
  const trackerId = at("tracker_id");
  const tracker = E.trackers.find((t) => t.tracker_id === trackerId);
  const tagged = trackerId ? { id: trackerId, label: tracker?.name ?? (trackerId === asset.tracker?.tracker_id ? asset.tracker.name : null) ?? (asset.tracker?.missing ? T.trackerGone : T.trackerUnusable) } : null;
  const trackers = combobox({
    key: "asset:tracker",
    label: T.tracker,
    placeholder: T.trackerPlaceholder,
    options: E.trackers.map((t) => ({ id: t.tracker_id, label: t.name, secondary: t.area ?? "", kind: "entity" })),
    empty: T.noTracker,
    disabled: off,
    selected: tagged,
    icon: "devices",
    context: tracker?.area ?? "",
    clear: tagged ? { label: T.clearTracker, action: "asset-clear-tracker", group: "", row: "" } : null,
  });
  return overviewCard(
    "asset-about-title",
    T.cards.about,
    "",
    html`${textField("name", T.name, at("name"), off, { max: 120 })}${selectField("type", T.type, E.types.map((t) => option(t.type, typeName(t.type, t.name), at("type"))), off)}
${labelPicker({ target: "asset", label: T.labels, chosen: at("labels"), choices: E.labels.map((l) => ({ id: l.label_id, name: l.name })), disabled: Boolean(edit?.pending), canMake: isAdmin, making })}<p class="subject-meta">${T.labelsHelp}</p>
<div class="concierge-field"><p class="setup-label">${T.device}</p>${picker}<p class="subject-meta">${T.deviceHelp}</p></div>
<div class="concierge-field"><p class="setup-label">${T.tracker}</p>${trackers}<p class="subject-meta">${T.trackerHelp}</p></div>${footer(asset, edit, "about", T.cards.about)}`,
  );
}

function placeCard(asset, edit, off) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const E = asset.edit;
  const field = (key) => {
    const name = `placement:${key}`;
    const choices = E.placement[key];
    return choices
      ? selectField(name, T.placement[key], [option("", T.notSaid, at(name)), ...choices.map((c) => option(c, T.placementValues[c] ?? c, at(name)))], off, T.placementHelp[key] ?? "")
      : html`${textField(name, T.placement[key], at(name), off)}${T.placementHelp[key] ? html`<p class="subject-meta">${T.placementHelp[key]}</p>` : ""}`;
  };
  return overviewCard(
    "asset-place-title",
    T.cards.place,
    T.placeIntro,
    html`${selectField("area_id", T.belongsTo, areaOptions(E.areas, at("area_id"), asset.area_missing && at("area_id") === asset.area_id), off, T.belongsHelp)}${textField("detail:placement", T.details.placement, at("detail:placement"), off)}${["location", "near_window", "faces", "light", "enclosure", "sealed"].map(field)}${footer(asset, edit, "place", T.cards.place)}`,
  );
}

function placeRows(asset, area) {
  const P = T.placement;
  const said = (key) => T.placementValues[asset.placement[key]] ?? asset.placement[key];
  return [
    statusRow(T.belongsTo, area),
    asset.details.placement ? statusRow(T.details.placement, text(asset.details.placement)) : "",
    ...["location", "near_window", "faces", "light", "enclosure", "sealed"].filter((key) => asset.placement[key]).map((key) => statusRow(P[key], text(said(key)))),
  ];
}

// What the attached device says about itself, offered only for details that are still empty.
export function offeredDetails(asset, draft) {
  const device = asset.edit.devices.find((d) => d.device_id === shownValue(asset, draft, "device_id"));
  return Object.fromEntries(["maker", "model", "serial_number"].filter((key) => device?.[key] && !shownValue(asset, draft, `detail:${key}`)).map((key) => [`detail:${key}`, device[key]]));
}

export function longField(field, label, value, off) {
  return html`<div class="concierge-field"><label class="setup-label" for="${domId(field)}">${label}</label><textarea id="${domId(field)}" class="concierge-text" rows="3" maxlength="2000" data-asset-field="${field}"${off}>${value}</textarea></div>`;
}

function detailsCard(asset, edit, off) {
  const offered = Object.values(offeredDetails(asset, edit?.draft));
  const fill = offered.length ? html`<p class="notice">${T.offered(offered.join(", "))} <button type="button" class="button outlined" data-action="asset-fill"${off}>${T.fill}</button></p>` : "";
  return overviewCard(
    "asset-details-title",
    T.cards.details,
    T.detailsIntro,
    html`${fill}${Object.entries(T.details).filter(([key]) => key !== "placement").map(([key, label]) => (key === "maker_about" ? longField : textField)(`detail:${key}`, label, shownValue(asset, edit?.draft, `detail:${key}`), off))}${footer(asset, edit, "details", T.cards.details)}`,
  );
}

export function webHost(address) {
  try {
    const url = new URL(address);
    return ["http:", "https:"].includes(url.protocol) ? url.host : null;
  } catch {
    return null;
  }
}

export const rangeText = ({ low, high, unit }) => T.limits.range(low, high, unit);

function limitRow(asset, draft, { purpose, now, now_unit: nowUnit, unit, sensor_unit: sensorUnit }, off, care) {
  const L = T.limits;
  const name = capabilityLabel(purpose, null);
  const na = shownValue(asset, draft, `na:${purpose}`);
  const box = (kind) => {
    const field = `${kind}:${purpose}`;
    return html`<label for="${domId(field)}">${L[kind]}<span class="visually-hidden">, ${name}</span></label><input type="number" step="any" inputmode="decimal" id="${domId(field)}" data-asset-field="${field}" value="${na ? "" : shownValue(asset, draft, field)}"${na ? html` disabled` : off}>`;
  };
  // A choice only where the room's sensor can't be compared with what was saved (DL-330).
  const field = `unit:${purpose}`;
  const chosen = shownValue(asset, draft, field);
  const units = sensorUnit
    ? html`<label class="visually-hidden" for="${domId(field)}">${L.unit}, ${name}</label><select id="${domId(field)}" data-asset-field="${field}"${na ? html` disabled` : off}>${[...new Set([unit, sensorUnit, chosen])].map((one) => html`<option value="${one}"${one === chosen ? html` selected` : ""}>${one}</option>`)}</select>`
    : html`<span class="limit-unit">${chosen}</span>`;
  const check = `na:${purpose}`;
  // What this Asset has of its own; empty follows the home (DL-331).
  const home = care?.readings.find((one) => one.purpose === purpose);
  const own = (kind) => shownValue(asset, draft, `${kind}:${purpose}`);
  const more = (kind, attributes) => html`<label for="${domId(`${kind}:${purpose}`)}">${L[kind]}<span class="visually-hidden">, ${name}</span></label><input type="number" step="any" inputmode="decimal" id="${domId(`${kind}:${purpose}`)}" data-asset-field="${kind}:${purpose}" value="${own(kind)}"${attributes}${off}>`;
  const weight = `weight:${purpose}`;
  const details = home && !na
    ? html`<details class="limit-more"${OWN.some((kind) => own(kind) !== "") ? html` open` : ""}><summary>${L.more}<span class="visually-hidden">, ${name}</span></summary><div class="limit-boxes">${more("danger_low", "")} ${more("danger_high", "")} <span class="limit-unit">${chosen}</span></div><p class="subject-meta">${L.dangerHelp}</p><div class="limit-boxes"><label for="${domId(weight)}">${L.weight}<span class="visually-hidden">, ${name}</span></label><select id="${domId(weight)}" data-asset-field="${weight}"${off}>${option("", L.follows(T.weights[home.weight]), own("weight"))}${care.weights.map((one) => option(one, T.weights[one], own("weight")))}</select></div><div class="limit-boxes">${more("hours", html` min="0" max="${care.hours_max}" placeholder="${home.hours}"`)}</div></details>`
    : "";
  const why = html`<details class="limit-more"${draft?.[`why:${purpose}`] !== undefined ? html` open` : ""}><summary>${T.profile.why}<span class="visually-hidden">, ${name}</span></summary>${whyField(asset, draft, purpose, off)}</details>`;
  return html`<li class="limit-row"><strong class="limit-name">${name}</strong><span class="limit-boxes">${box("low")} ${box("high")} ${units}</span><label class="limit-na"><input type="checkbox" id="${domId(check)}" data-asset-check="${check}"${na ? html` checked` : ""}${off}> ${L.na}<span class="visually-hidden">, ${name}</span></label><span class="subject-meta limit-now">${now === null ? "" : L.now(now, nowUnit)}</span>${details}${why}</li>`;
}

// Water has no low or high: it is red at once, unless it can't reach the Asset.
function waterRow(asset, draft, off) {
  const L = T.limits;
  const na = `na:${WATER}`;
  return html`<li class="limit-row"><strong class="limit-name">${L.water}</strong><label class="limit-na"><input type="checkbox" id="${domId(na)}" data-asset-check="${na}"${shownValue(asset, draft, na) ? html` checked` : ""}${off}> ${L.na}<span class="visually-hidden">, ${L.water}</span></label><span class="subject-meta limit-more">${L.waterHelp}</span><details class="limit-more"${draft?.[`why:${WATER}`] !== undefined ? html` open` : ""}><summary>${T.profile.why}<span class="visually-hidden">, ${L.water}</span></summary>${whyField(asset, draft, WATER, off)}</details></li>`;
}

function limitsCard(asset, edit, off) {
  return overviewCard(
    "asset-limits-title",
    T.cards.limits,
    T.limitsIntro,
    html`<ul class="references plain">${asset.edit.readings.map((reading) => limitRow(asset, edit?.draft, reading, off, asset.edit.care))}${waterRow(asset, edit?.draft, off)}</ul>${footer(asset, edit, "limits", T.cards.limits)}`,
  );
}

// Where its tracker says it is: a room to open, or what is known without one.
function whereShown({ tracker }) {
  if (!tracker) return [];
  const said = tracker.name === null ? T.where.unusable : T.where[tracker.where];
  return [statusRow(T.byTracker, tracker.where === "room" ? html`<a href="${placePath(tracker.area_id)}" data-nav>${tracker.area}</a>` : text(said))];
}

// Where a reading is between its low and high, in percent of the bar (DL-329). The two limits
// always stand at the same places; a reading outside them is drawn past its mark, never beyond
// the bar, and one that can't be compared has no place. With one limit the bar starts at zero.
export function rangePlace({ low, high, compared = null }) {
  const at = (value) => (compared === null ? null : Math.min(98, Math.max(2, Math.round(value))));
  if (low !== null && high !== null) {
    return high > low ? { from: 20, to: 80, at: at(20 + (60 * (compared - low)) / (high - low)) } : null;
  }
  if (high !== null) return high > 0 ? { from: 0, to: 80, at: at((80 * compared) / high) } : null;
  return low > 0 ? { from: 50, to: 100, at: at((50 * compared) / low) } : null;
}

// The dot's color says only how this one reading stands now (DL-330), and the words beside the
// bar say the same. It is not the Asset's status.
const TONES = { inside: "good", near_low: "close", near_high: "close", below: "outside", above: "outside" };

// The bar's own words are in the hidden text before it.
function rangeBar(limit) {
  const place = rangePlace(limit);
  if (!place) return text(rangeText(limit));
  const label = (kind, value, at) => html`<span class="range-${kind}" style="inset-inline-start:${at}%">${value} ${limit.unit}</span>`;
  const mark = (value, at) => (value === null ? "" : html`<span class="range-mark" style="inset-inline-start:${at}%"></span>${label("end", value, at)}`);
  const dot = place.at === null ? "" : html`<span class="range-dot" data-tone="${TONES[limit.standing]}" style="inset-inline-start:${place.at}%"></span>${label("now", Number(limit.compared.toFixed(2)), place.at)}`;
  return html`<div class="range" aria-hidden="true"><div class="range-bar"><span class="range-within" style="inset-inline-start:${place.from}%;width:${place.to - place.from}%"></span>${mark(limit.low, place.from)}${mark(limit.high, place.to)}${dot}</div></div>`;
}

function limitsShown(asset) {
  const L = T.limits;
  return asset.limits
    .filter((limit) => limit.applies !== false)
    .map((limit) => {
      const said = limit.standing === "other_unit" ? L.otherUnit(limit.now, limit.now_unit) : L.standing[limit.standing];
      const words = rangePlace(limit) ? html`<span class="visually-hidden">${rangeText(limit)}. ${limit.now === null || limit.standing === "other_unit" ? "" : `${L.now(limit.now, limit.now_unit)}.`}</span>` : "";
      return statusRow(capabilityLabel(limit.purpose, null), html`${words}${rangeBar(limit)}<span class="range-said">${said}</span>`);
    });
}

// What using one suggestion puts in the unsaved input.
export function suggestionDraft({ field, value, reason, source }) {
  if (field !== "value") {
    return { [field]: value };
  }
  const now = new Date();
  const day = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
  const from = source && source.length < 200 ? source : "";
  const notes = [reason?.slice(0, 499 - from.length), from].filter(Boolean).join(" ");
  return { "f:value:date": day, "f:value:amount": value, "f:value:method": "ai", "f:value:notes": notes };
}

// Whether enough is known about an Asset, saved or not, to ask about it.
export const assetResearchable = (asset, draft) => Boolean(draft?.about?.trim() || photosOf(draft).length || ["maker", "model", "materials"].some((key) => shownValue(asset, draft, `detail:${key}`)));

// ``research``: as in asset-photo.js (DL-324, DL-339).
function researchCard(asset, edit, research, off) {
  const R = T.research;
  if (!asset.edit.can_research) return "";
  const photos = photosOf(edit?.draft);
  const sent = [T.type, ...SENT.filter((key) => shownValue(asset, edit?.draft, `detail:${key}`)).map((key) => T.details[key]), photos.length ? R.photos.count(photos.length) : ""].filter(Boolean);
  return researchThis({
    research,
    edit,
    view: { types: asset.edit.types, currency: asset.edit.currency },
    storage: asset.edit.storage,
    photos: asset.edit.can_show_photos,
    here: false,
    holds: (field, value) => shownValue(asset, edit?.draft, field) === value,
    needs: assetResearchable(asset, edit?.draft) ? "" : asset.edit.can_show_photos ? R.needsPhoto : R.needs,
    intro: R.intro,
    sent: R.sent(sent.join(", ")),
    after: photos.length && asset.edit.storage ? html`<h3>${R.photos.keep}</h3>${footer(asset, edit, "photos", R.photos.title)}` : "",
  });
}

function mattersCard(asset, edit, off) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const chosen = at("caretakers");
  const gone = asset.caretakers.filter((c) => !asset.edit.people.some((p) => p.person_id === c.person_id));
  const people = [...asset.edit.people, ...gone];
  const reason = at("level") ? html`${selectField("reason", T.reason, html`${option("", T.chooseReason, at("reason"))}${asset.edit.reasons.map((r) => option(r, T.reasons[r] ?? r, at("reason")))}`, off)}${at("reason") ? "" : html`<p class="subject-meta">${T.reasonNeeded}</p>`}` : "";
  return overviewCard(
    "asset-matters-title",
    T.cards.matters,
    T.mattersIntro,
    html`${selectField("level", T.level, html`${option("", T.levelNone, at("level"))}${asset.edit.levels.map((l) => option(l, T.levels[l] ?? l, at("level")))}`, off)}${reason}
<fieldset class="asset-caretakers"><legend class="setup-label">${T.caretakers}</legend><p class="subject-meta">${T.caretakersHelp}</p>${people.map((p) => {
      const id = domId(`caretaker-${p.person_id}`);
      return html`<label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-asset-caretaker="${p.person_id}"${chosen.includes(p.person_id) ? html` checked` : ""}${off}> ${p.name ?? T.personGone}</label>`;
    })}</fieldset>${footer(asset, edit, "matters", T.cards.matters)}`,
  );
}

function descriptionsCard(asset, edit, off) {
  return overviewCard(
    "asset-told-title",
    T.cards.told,
    T.toldIntro,
    html`${Object.entries(T.descriptions).map(([key, name]) => {
      const field = `description:${key}`;
      return html`<div class="concierge-field"><label class="setup-label" for="${domId(field)}">${name}</label><textarea id="${domId(field)}" class="concierge-text" rows="3" maxlength="2000" aria-describedby="${domId(field)}-help" data-asset-field="${field}"${off}>${shownValue(asset, edit?.draft, field)}</textarea><p id="${domId(field)}-help" class="subject-meta">${T.descriptionsHelp[key]}</p></div>`;
    })}${footer(asset, edit, "descriptions", T.cards.told)}`,
  );
}

// ``edit``: { draft, pending: card | null, error: { card, code } | null, saved: card | null }.
export function renderAssetSetup(state, { isAdmin = false, edit = null, making = null, research = null, proposal = null, ideas = null, collapsed = new Set() } = {}) {
  const waiting = assetWaiting(state);
  if (waiting) {
    return waiting;
  }
  const asset = state.data;
  if (!asset.can_change) {
    return html`<p class="notice" data-asset-read-only>${T.cannotChange}</p>`;
  }
  const off = edit?.pending ? html` disabled` : "";
  const remove = overviewCard("asset-remove-title", T.cards.remove, T.removeIntro, html`${outcome(edit, "remove")}<p class="care-actions"><button type="button" class="button plain danger" data-action="asset-remove"${off}>${T.remove}</button></p>`);
  const parts = {
    concierge: descriptionsCard(asset, edit, off),
    stewardship: html`${mattersCard(asset, edit, off)}${profileSetupCard(asset, edit, proposal)}${adviceSetupCard(asset, edit, off)}${limitsCard(asset, edit, off)}${dutySetupCard(asset, edit, off, ideas)}${documentSetupCard(asset, edit, off)}${custodySetupCard(asset, edit, off)}`,
    truth: html`${detailsCard(asset, edit, off)}${worthSetupCard(asset, edit, off)}${researchCard(asset, edit, research, off)}`,
    foundation: html`${placeCard(asset, edit, off)}${aboutCard(asset, edit, off, isAdmin, making)}${remove}`,
  };
  return html`<section class="room setup" aria-label="${STRINGS.tabs.setup}">${frameworkSections("asset-setup", parts, collapsed)}</section>`;
}
