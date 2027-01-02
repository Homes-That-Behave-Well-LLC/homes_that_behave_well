// Entire Home > Setup (DL-235 to DL-237): the household's roles, each saying whether its holders
// may be caretakers; function by function, the roles that may view and control each
// function of the one capability catalog; and the household's Room Postures.
// Pure functions from state to escaped markup, so they are testable without a browser. Only
// an administrator changes these, and the backend enforces that and every rule again.
//
// Each card saves on its own (DL-236 clause 15): Roles, Function permissions and Room
// Postures each hold their own unsaved input, have their own Save, and a save clears only
// its own card. Under the Core-wide Unsaved Changes Protection (DL-223) each card is its own
// source, so leaving with several cards changed saves (or discards) each of them. Removing a
// role or a posture asks first, whether Save is pressed on the card or chosen when leaving.
// Each card's Cancel discards only that card's input. Capability settings and permissions is one
// card holding a card for each capability, saved and cancelled together (DL-237, DL-249). Refresh Capabilities is
// an administrator's intentional reconciliation with Home Assistant; it changes nothing saved.

import { frameworkSections } from "./framework-section.js";
import { html } from "./html.js";
import { labelPicker } from "./labels.js";
import { securityLevelsCard } from "./security-levels.js";
import { loading, overviewCard, retryBlock } from "./places.js";
import { STRINGS } from "./strings.js";
import { ownerPlace, ownerVocabulary } from "./vocabulary.js";

const S = STRINGS.settings;
const OPERATIONS = Object.freeze(["view", "control"]);
const NEW_KEY = "new:";
// Material Design Icons "information-outline": an i in a circle.
const INFO_PATH = "M11,9H13V7H11M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M11,17H13V11H11V17Z";
export const SETTINGS_CARDS = Object.freeze(["ai_source", "assist", "speech", "roles", "permissions", "postures", "asset_types", "asset_labels", "asset_care"]);
// Cards with one choice from a list: how it is held in the settings, and sent.
const CHOICES = Object.freeze({ ai_source: "ai_source", assist: "assist_fallback", speech: "speech_to_text" });
// Saved as one of the home's own choices, in one change.
export const isChoice = (card) => card in CHOICES || card === "asset_labels" || card === "asset_care";

function emptyVocabularyDraft() {
  return { adds: [], renames: {}, retires: {}, eligibility: {}, next: 1 };
}

export function emptyCardDraft(card) {
  return card === "permissions" || isChoice(card) ? {} : emptyVocabularyDraft();
}

export function emptySettingsDraft() {
  return Object.fromEntries(SETTINGS_CARDS.map((card) => [card, emptyCardDraft(card)]));
}

function trimmed(value) {
  return typeof value === "string" ? value.trim() : "";
}

// A role's shown name: the household's own, else a seeded role's default name.
export function settingsRoleName(role) {
  return (role && trimmed(role.name)) || STRINGS.people.care.roles[role.role_id] || S.unnamed;
}

// A posture's shown name: the household's own, else a seeded posture's default name.
export function postureName(posture) {
  return (posture && trimmed(posture.name)) || S.postureNames[posture.posture_id] || trimmed(posture.default_name) || S.unnamedPosture;
}

// An asset type's shown name: the household's own, else the one it started with (DL-329).
export function assetTypeName(type) {
  return trimmed(type.name) || STRINGS.assets.types[type.type] || S.assetTypes.unnamed;
}

// A capability's name: the catalog's own name, the same one Room Vocabulary uses, else Home
// Assistant's name for a derived capability (DL-242), sent with the function.
export function functionName(fn) {
  const id = typeof fn === "string" ? fn : fn.function;
  return STRINGS.capabilities[id] ?? (typeof fn === "string" ? null : fn.name) ?? id;
}

// Alphabetical by the shown name (Owner direction, DL-242): locale-aware and case-insensitive.
const NAME_ORDER = new Intl.Collator(undefined, { sensitivity: "base", numeric: true });
export function sortedFunctions(functions) {
  return [...functions].sort((a, b) => NAME_ORDER.compare(functionName(a), functionName(b)));
}

function sameSet(a, b) {
  return a.length === b.length && a.every((x) => b.includes(x));
}

// --- Vocabulary cards (Roles, Room Postures, Asset types): add, rename and remove by stable identifier ---

const VOCABULARIES = Object.freeze({
  roles: { list: (view) => view.roles ?? [], id: (r) => r.role_id, name: settingsRoleName },
  postures: { list: (view) => view.postures ?? [], id: (p) => p.posture_id, name: postureName },
  asset_types: { list: (view) => view.asset_types ?? [], id: (t) => t.type, name: assetTypeName },
});

// Whether a role's holders may be caretakers: the unsaved choice, else what is saved.
export function shownEligible(role, draft) {
  const chosen = draft && draft.eligibility ? draft.eligibility[role.role_id] : undefined;
  return chosen ?? Boolean(role.caretaker_eligible);
}

// What a card's Save would send: only real changes. A new item keeps its panel key, which
// the backend turns into a stable identifier. The Roles card also sends caretaker
// eligibility that changed, and a new role's when it is ticked (DL-237).
export function vocabularyPayload(view, draft, card) {
  const payload = card === "roles" ? { adds: {}, renames: {}, retires: [], eligibility: {} } : { adds: {}, renames: {}, retires: [] };
  if (!view || !view.available || !draft) {
    return payload;
  }
  const kind = VOCABULARIES[card];
  const eligibility = draft.eligibility ?? {};
  for (const add of draft.adds) {
    payload.adds[add.key] = trimmed(add.name);
    if (card === "roles" && eligibility[add.key]) {
      payload.eligibility[add.key] = true;
    }
  }
  for (const item of kind.list(view)) {
    const id = kind.id(item);
    if (draft.retires[id]) {
      payload.retires.push(id);
      continue;
    }
    if (id in draft.renames) {
      const name = trimmed(draft.renames[id]);
      if (name !== kind.name(item)) {
        payload.renames[id] = name;
      }
    }
    if (card === "roles" && id in eligibility && eligibility[id] !== Boolean(item.caretaker_eligible)) {
      payload.eligibility[id] = eligibility[id];
    }
  }
  return payload;
}

// The names of the items a card's Save would remove, for the confirmation.
export function removingNames(view, draft, card) {
  const kind = VOCABULARIES[card];
  return kind.list(view).filter((item) => draft && draft.retires[kind.id(item)]).map(kind.name);
}

export function addItem(draft) {
  const key = `${NEW_KEY}${draft.next}`;
  return { key, draft: { ...draft, adds: [...draft.adds, { key, name: "" }], next: draft.next + 1 } };
}

// --- Function permissions ------------------------------------------------------------------

// The roles a function may name: the saved roles. A role added or removed in the Roles card
// appears here once that card is saved, so one card's Save never depends on another's.
export function permissionRoles(view) {
  return view.roles ?? [];
}

// The roles shown as permitted for one operation of one function.
export function shownPermission(view, draft, fn, op) {
  const chosen = draft && draft[fn] ? draft[fn][op] : undefined;
  if (chosen) {
    return chosen;
  }
  const stored = (view.functions ?? []).find((f) => f.function === fn);
  return stored ? stored[op] ?? [] : [];
}

// One role ticked or unticked for one operation, as both operations then stand (DL-276): whoever
// may control may view, so control brings view with it and taking view away takes control too.
export function withPermission(view, draft, fn, op, roleId, on) {
  const chosen = { view: new Set(shownPermission(view, draft, fn, "view")), control: new Set(shownPermission(view, draft, fn, "control")) };
  on ? chosen[op].add(roleId) : chosen[op].delete(roleId);
  const both = (view.functions ?? []).some((f) => f.function === fn && OPERATIONS.every((o) => applies(f, o)));
  if (both && op === "control" && on) {
    chosen.view.add(roleId);
  }
  if (both && op === "view" && !on) {
    chosen.control.delete(roleId);
  }
  return Object.fromEntries((both ? OPERATIONS : [op]).map((o) => [o, [...chosen[o]]]));
}

// Where a capability belongs (DL-247): the household's own choice, unsaved first, or "" for
// what BehavesWell suggests.
export function shownPlace(fn, draft) {
  return (draft && draft[fn.function] ? draft[fn.function].place : undefined) ?? savedPlace(fn);
}

// "new" until an administrator chooses (DL-272); the backend never takes it as a choice.
function savedPlace(fn) {
  return fn.new && !fn.behaveswell ? "new" : (fn.place ?? "");
}

// How a card is marked: new, in use or ignored, as saved (DL-272).
export function capabilityState(fn) {
  return fn.new ? "new" : fn.place === "ignore" ? "ignored" : "used";
}

export const CAPABILITY_FILTERS = Object.freeze(["all", "new", "used", "ignored"]);

export function newCapabilities(view) {
  return (view?.functions ?? []).filter((fn) => fn.new).map((fn) => fn.function);
}

// Whether who asks is confirmed (DL-259): the unsaved choice, else what is in effect.
function shownConfirm(fn, op, draft) {
  return draft?.[fn.function]?.confirms?.[op] ?? fn.confirm[op].on;
}

// Only what differs from what is in effect; null where the choice is what BehavesWell suggests.
function confirmChanges(fn, draft) {
  const changes = {};
  for (const [op, held] of Object.entries(fn.confirm ?? {})) {
    const on = shownConfirm(fn, op, draft);
    if (on !== held.on) {
      changes[op] = on === held.suggested ? null : on;
    }
  }
  return changes;
}

// Learned behavior (DL-248, DL-300): the unsaved choice, else what is saved.
function shownLearning(fn, draft) {
  return { ...fn.learning, ...(draft?.[fn.function]?.learning ?? {}) };
}

export function permissionsPayload(view, draft) {
  const payload = { permissions: {}, placements: {}, confirms: {}, learning: {} };
  if (!view || !view.available || !draft) {
    return payload;
  }
  const allowed = new Set(permissionRoles(view).map((r) => r.role_id));
  for (const [fn, ops] of Object.entries(draft)) {
    const stored = (view.functions ?? []).find((f) => f.function === fn) ?? { view: [], control: [] };
    if (ops.place !== undefined && ops.place !== savedPlace(stored)) {
      payload.placements[fn] = ops.place || null;
    }
    const confirms = confirmChanges({ ...stored, function: fn }, draft);
    if (Object.keys(confirms).length) {
      payload.confirms[fn] = confirms;
    }
    if (stored.learning) {
      const { on, minutes } = shownLearning({ ...stored, function: fn }, draft);
      if (on !== stored.learning.on || minutes !== stored.learning.minutes) {
        payload.learning[fn] = { on, minutes };
      }
    }
    for (const op of OPERATIONS) {
      if (!ops[op]) {
        continue;
      }
      const chosen = ops[op].filter((r) => allowed.has(r));
      if (!sameSet(chosen, stored[op] ?? [])) {
        payload.permissions[fn] = { ...(payload.permissions[fn] ?? {}), [op]: chosen };
      }
    }
  }
  return payload;
}

// --- What belongs to the Home (DL-243, DL-247) ----------------------------------------------

// The Home as the vocabulary editor's owner.
export const HOME_AREA_ID = "settings:home";
export function homePlace(view) {
  return view && view.available && view.home ? ownerPlace(view.home, { kind: "home", id: HOME_AREA_ID, words: S.home.words }) : null;
}

// What a choice card shows as chosen: the unsaved choice, else what is saved; "" for none.
export function shownSource(view, draft, card = "ai_source") {
  return draft && draft.source !== undefined ? draft.source : [view[CHOICES[card]]?.chosen ?? []].flat()[0] ?? "";
}

// Whether the AI service shown can search the web, and whether the home lets it (DL-291).
function offersWeb(view, draft) {
  const chosen = shownSource(view, draft);
  return Boolean(view.ai_source?.choices.find((c) => c.id === chosen)?.web_search);
}

function shownWeb(view, draft) {
  return draft?.web ?? view.ai_source?.web_search ?? false;
}

// The labels new Assets start with (DL-322): the unsaved ones, else what is saved.
export function shownLabels(view, draft) {
  return draft?.labels ?? view?.asset_labels?.chosen ?? [];
}

// One of the home's own choices for the status of Assets (DL-331): "settle", "clear",
// "weight:<reading>" or "hours:<reading>", as typed, else as saved.
export function shownCare(view, draft, field) {
  const [kind, purpose] = field.split(":");
  const care = view.asset_care;
  return draft?.[field] ?? String(purpose ? care.readings.find((r) => r.purpose === purpose)[kind] : care[kind]);
}

// Only what differs; nothing while a number isn't one that can be saved.
function carePayload(view, draft) {
  const care = view?.asset_care;
  if (!care) {
    return { changes: {} };
  }
  const changed = Object.keys(draft ?? {}).filter((field) => trimmed(draft[field]) !== shownCare(view, null, field));
  const value = (field) => (field.startsWith("weight:") ? shownCare(view, draft, field) : Number(trimmed(shownCare(view, draft, field))));
  const fits = (field) => field.startsWith("weight:") || (field.startsWith("hours:") ? value(field) > 0 && value(field) <= care.hours_max : Number.isInteger(value(field)) && value(field) >= 1 && value(field) <= care.minutes_max);
  if (!changed.length || !changed.every(fits)) {
    return { changes: {} };
  }
  const readings = [...new Set(changed.filter((f) => f.includes(":")).map((f) => f.split(":")[1]))];
  return {
    changes: {
      asset_care: {
        ...Object.fromEntries(changed.filter((f) => !f.includes(":")).map((f) => [f, value(f)])),
        ...(readings.length ? { readings: Object.fromEntries(readings.map((p) => [p, { weight: value(`weight:${p}`), hours: value(`hours:${p}`) }])) } : {}),
      },
    },
  };
}

function choicePayload(view, draft, card) {
  if (card === "asset_care") {
    return carePayload(view, draft);
  }
  if (card === "asset_labels") {
    const held = shownLabels(view, null);
    const labels = shownLabels(view, draft);
    const same = labels.length === held.length && labels.every((id) => held.includes(id));
    return { changes: view?.asset_labels && !same ? { asset_labels: labels } : {} };
  }
  const key = CHOICES[card];
  if (!view || !view[key]) {
    return { changes: {} };
  }
  const source = shownSource(view, draft, card);
  const changes = source !== shownSource(view, null, card) ? { [key]: source ? [source] : [] } : {};
  if (card === "ai_source" && offersWeb(view, draft) && shownWeb(view, draft) !== shownWeb(view, null)) {
    changes.web_search = shownWeb(view, draft);
  }
  return { changes };
}

// --- One card's state -----------------------------------------------------------------------

export function cardPayload(view, drafts, card) {
  const draft = drafts ? drafts[card] : undefined;
  if (isChoice(card)) {
    return choicePayload(view, draft, card);
  }
  return card === "permissions" ? permissionsPayload(view, draft) : vocabularyPayload(view, draft, card);
}

export function cardDirty(view, drafts, card) {
  const p = cardPayload(view, drafts, card);
  if (isChoice(card)) {
    return Object.keys(p.changes).length > 0;
  }
  if (card === "permissions") {
    return [p.permissions, p.placements, p.confirms, p.learning].some((changed) => Object.keys(changed).length > 0);
  }
  return (
    Object.keys(p.adds).length > 0 ||
    Object.keys(p.renames).length > 0 ||
    p.retires.length > 0 ||
    Object.keys(p.eligibility ?? {}).length > 0
  );
}

export function settingsDirty(view, drafts) {
  return SETTINGS_CARDS.some((card) => cardDirty(view, drafts, card));
}

const CARD_TITLES = Object.freeze({ ai_source: S.aiSource.title, assist: S.fallback.title, speech: S.speech.title, asset_labels: S.assetLabels.title, roles: S.rolesTitle, permissions: S.functionsTitle, postures: S.posturesTitle, asset_types: S.assetTypes.title, asset_care: S.assetCare.title });

// The card's own Save and Cancel, its error and its saved confirmation.
function cardFooter(view, drafts, card, settings, label) {
  const dirty = cardDirty(view, drafts, card);
  const pending = settings && settings.pending === card;
  const busy = Boolean(settings && settings.pending);
  const error =
    settings && settings.error && settings.error.card === card
      ? html`<p class="notice warning-box" role="alert" id="settings-${card}-error" data-settings-error="${card}">${S.errors[settings.error.code] ?? S.errors.unknown}</p>`
      : "";
  const saved = !dirty && settings && settings.saved === card ? html`<p class="success" role="status" data-settings-saved="${card}">${S.saved}</p>` : "";
  return html`${error}${pending ? html`<p role="status" class="subject-meta">${S.working}</p>` : ""}${saved}<p class="care-actions"><button type="button" class="${dirty ? "button accent" : "button outlined"}" data-action="settings-save" data-card="${card}" aria-label="${label}"${busy || !dirty ? html` disabled` : ""}>${S.save}</button> <button type="button" class="button outlined" data-action="settings-cancel" data-card="${card}" aria-label="${S.cancelLabel(CARD_TITLES[card])}"${busy || !dirty ? html` disabled` : ""}>${S.cancel}</button></p>`;
}

// --- Home -----------------------------------------------------------------------------------

// What belongs to the whole Home, in the editor Rooms use: each entry has its own Save.
function homeCard(view, form) {
  const home = homePlace(view);
  if (!home || !form) {
    return "";
  }
  return overviewCard("settings-home-title", S.home.title, S.home.intro, ownerVocabulary(home, form));
}

// The Home's one AI provider (DL-243). Nothing to choose says so.
function sourceCard(view, drafts, settings) {
  const source = view.ai_source;
  if (!source) {
    return "";
  }
  const A = S.aiSource;
  if (!source.choices.length) {
    return overviewCard("settings-ai-title", A.title, A.intro, html`<p class="subject-meta" data-ai-none>${A.none}</p>`);
  }
  const busy = Boolean(settings && settings.pending);
  const chosen = shownSource(view, drafts.ai_source);
  const label = (choice) => {
    const name = choice.name || STRINGS.places.goneFromHomeAssistant;
    return choice.available ? name : A.unavailable(name);
  };
  const options = source.choices.map((choice) => html`<option value="${choice.id}"${choice.id === chosen ? html` selected` : ""}>${label(choice)}</option>`);
  const web = offersWeb(view, drafts.ai_source)
    ? html`<div><label class="care-permission" for="settings-web-search"><input type="checkbox" id="settings-web-search" data-settings-web aria-describedby="settings-web-search-help"${shownWeb(view, drafts.ai_source) ? html` checked` : ""}${busy ? html` disabled` : ""}> <span class="setup-value">${A.web}</span></label><p class="subject-meta" id="settings-web-search-help">${A.webHelp}</p></div>`
    : chosen
      ? html`<p class="subject-meta" data-no-web>${A.noWeb}</p>`
      : "";
  return overviewCard(
    "settings-ai-title",
    A.title,
    A.intro,
    html`<div class="field-row"><label for="settings-ai-source">${A.label}</label><select id="settings-ai-source" class="care-select" data-settings-choice="ai_source"${busy ? html` disabled` : ""}><option value=""${chosen ? "" : html` selected`}>${A.notChosen}</option>${options}</select></div>${web}${cardFooter(view, drafts, "ai_source", settings, A.save)}`,
  );
}

// Which of Home Assistant's assistants gets what BehavesWell doesn't recognize (DL-286): no one
// until the household chooses. One Home Assistant no longer has stays shown, unavailable.
function fallbackCard(view, drafts, settings) {
  const held = view.assist_fallback;
  if (!held) {
    return "";
  }
  const T = S.fallback;
  if (!held.choices.length) {
    return overviewCard("settings-assist-title", T.title, T.intro, html`<p class="subject-meta" data-assist-none>${T.none}</p>`);
  }
  const chosen = shownSource(view, drafts.assist, "assist");
  const label = (choice) => {
    const name = choice.name || STRINGS.places.goneFromHomeAssistant;
    return !choice.available ? S.aiSource.unavailable(name) : choice.suggested ? T.suggested(name) : name;
  };
  const options = held.choices.map((choice) => html`<option value="${choice.id}"${choice.id === chosen ? html` selected` : ""}>${label(choice)}</option>`);
  return overviewCard(
    "settings-assist-title",
    T.title,
    T.intro,
    html`<div class="field-row"><label for="settings-assist">${T.label}</label><select id="settings-assist" class="care-select" data-settings-choice="assist" aria-describedby="settings-assist-note"${settings && settings.pending ? html` disabled` : ""}><option value=""${chosen ? "" : html` selected`}>${T.nobody}</option>${options}</select></div><p class="subject-meta" id="settings-assist-note">${T.note}</p>${cardFooter(view, drafts, "assist", settings, T.save)}`,
  );
}

// Who turns speech into text while BehavesWell compares the voice (DL-293): shown with the Voice
// Evidence App only. Until one is chosen, voices are not compared.
function speechCard(view, drafts, settings) {
  const held = view.speech_to_text;
  if (!held) {
    return "";
  }
  const T = S.speech;
  if (!held.choices.length) {
    return overviewCard("settings-speech-title", T.title, T.intro, html`<p class="subject-meta" data-speech-none>${T.none}</p>`);
  }
  const chosen = shownSource(view, drafts.speech, "speech");
  const label = (choice) => {
    const name = choice.name || STRINGS.places.goneFromHomeAssistant;
    return !choice.available ? S.aiSource.unavailable(name) : choice.suggested ? T.suggested(name) : name;
  };
  const options = held.choices.map((choice) => html`<option value="${choice.id}"${choice.id === chosen ? html` selected` : ""}>${label(choice)}</option>`);
  return overviewCard(
    "settings-speech-title",
    T.title,
    T.intro,
    html`<div class="field-row"><label for="settings-speech">${T.label}</label><select id="settings-speech" class="care-select" data-settings-choice="speech" aria-describedby="settings-speech-note"${settings && settings.pending ? html` disabled` : ""}><option value=""${chosen ? "" : html` selected`}>${T.nobody}</option>${options}</select></div><p class="subject-meta" id="settings-speech-note">${T.note}</p>${cardFooter(view, drafts, "speech", settings, T.save)}`,
  );
}

function assetLabelsCard(view, drafts, settings, making) {
  const held = view.asset_labels;
  if (!held) {
    return "";
  }
  const T = S.assetLabels;
  return overviewCard(
    "settings-asset-labels-title",
    T.title,
    T.intro,
    html`${labelPicker({ target: "home", label: T.label, chosen: shownLabels(view, drafts.asset_labels), choices: held.choices, disabled: Boolean(settings && settings.pending), canMake: true, making })}${cardFooter(view, drafts, "asset_labels", settings, T.save)}`,
  );
}

// When a reading turns an Asset yellow or red (DL-331): the home's own, which each Asset follows.
function assetCareCard(view, drafts, settings) {
  const care = view.asset_care;
  if (!care) {
    return "";
  }
  const T = S.assetCare;
  const draft = drafts.asset_care;
  const off = settings && settings.pending ? html` disabled` : "";
  const box = (field, label, max, hidden = false) => {
    const id = `settings-care-${field.replace(":", "-")}`;
    return html`<label${hidden ? html` class="visually-hidden"` : ""} for="${id}">${label}</label><input type="number" id="${id}" class="care-select care-number" min="${field.startsWith("hours") ? 0 : 1}" max="${max}" step="${field.startsWith("hours") ? "any" : 1}" inputmode="decimal" value="${shownCare(view, draft, field)}" data-settings-care="${field}"${off}>`;
  };
  const row = ({ purpose }) => {
    const name = functionName(purpose);
    const field = `weight:${purpose}`;
    const chosen = shownCare(view, draft, field);
    return html`<tr role="row"><th scope="row" role="rowheader">${name}</th><td role="cell" data-label="${T.weight}"><label class="visually-hidden" for="settings-care-weight-${purpose}">${name}: ${T.weight}</label><select id="settings-care-weight-${purpose}" class="care-select" data-settings-care="${field}"${off}>${care.weights.map((one) => html`<option value="${one}"${one === chosen ? html` selected` : ""}>${STRINGS.assets.weights[one]}</option>`)}</select></td><td role="cell" data-label="${T.hours}">${box(`hours:${purpose}`, `${name}: ${T.hours}`, care.hours_max, true)}</td></tr>`;
  };
  const head = [T.reading, T.weight, T.hours].map((one) => html`<th scope="col" role="columnheader">${one}</th>`);
  return overviewCard(
    "settings-asset-care-title",
    T.title,
    T.intro,
    html`<div class="care-minutes">${box("settle", T.settle, care.minutes_max)}${box("clear", T.clear, care.minutes_max)}</div><table class="vocabulary-table care-table" role="table" aria-label="${T.readings}"><thead role="rowgroup"><tr role="row">${head}</tr></thead><tbody role="rowgroup">${care.readings.map(row)}</tbody></table><p class="subject-meta">${T.help}</p><p class="subject-meta">${T.never}</p>${cardFooter(view, drafts, "asset_care", settings, T.save)}`,
  );
}

// The household's meters (DL-252): chosen in Home Assistant's Energy dashboard and only shown
// here, so there is nothing to save. No meter, or none that can be read, says so.
function energyCard(view) {
  const energy = view.energy;
  if (!energy) {
    return "";
  }
  const E = S.energy;
  const row = (meter) => {
    const kind = E.kinds[meter.kind] ?? E.kinds.other;
    return html`<li data-energy-meter="${meter.kind}">${kind}${meter.name ? `: ${meter.name}` : ""}${meter.available ? "" : ` ${E.meterUnavailable}`}</li>`;
  };
  const body = energy.status === "ready" ? html`<ul class="settings-energy">${energy.meters.map(row)}</ul>` : html`<p class="${energy.status === "unavailable" ? "notice" : "subject-meta"}">${energy.status === "unavailable" ? E.unavailable : energy.status === "not_enabled" ? E.notEnabled : E.notSetUp}</p>`;
  // Home Assistant has no Energy settings page to open while Energy isn't turned on.
  const open = energy.status === "not_enabled" ? "" : html`<p class="subject-meta"><a href="/config/energy" data-nav>${E.open}</a></p>`;
  return overviewCard("settings-energy-title", E.title, E.intro, html`<div data-energy-status="${energy.status}">${body}</div>${open}`);
}

// --- Roles ----------------------------------------------------------------------------------

function roleRow(role, view, draft, busy) {
  const name = role.role_id in draft.renames ? draft.renames[role.role_id] : settingsRoleName(role);
  const shown = settingsRoleName(role);
  const id = `settings-role-${role.role_id}`;
  const removing = Boolean(draft.retires[role.role_id]);
  const notes = [];
  if (role.role_id === view.guest_role) {
    notes.push(S.guestRole);
  }
  const people = role.people ?? [];
  notes.push(people.length ? S.usedBy(people.map((p) => p.name ?? p.person_id)) : S.notAssigned);
  let action = "";
  if (removing) {
    action = html`<span class="subject-meta" data-role-removing>${S.removing}</span> <button type="button" class="button outlined" data-action="settings-keep" data-card="roles" data-item-id="${role.role_id}" aria-label="${S.keepRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.keepRole}</button>`;
  } else if (!role.seeded && people.length) {
    action = html`<span class="subject-meta">${S.cantRemoveAssigned}</span>`;
  } else if (!role.seeded) {
    action = html`<button type="button" class="button outlined" data-action="settings-retire" data-card="roles" data-item-id="${role.role_id}" aria-label="${S.removeRoleLabel(shown)}"${busy ? html` disabled` : ""}>${S.removeRole}</button>`;
  }
  return html`<li class="settings-role" data-role="${role.role_id}"><label class="visually-hidden" for="${id}">${S.roleNameFor(shown)}</label><div class="settings-role-line"><input type="text" id="${id}" class="care-select" maxlength="64" value="${name}" data-settings-rename="${role.role_id}" data-card="roles"${busy || removing ? html` disabled` : ""}>${eligibleBox(role.role_id, shown, shownEligible(role, draft), busy || removing)}${action}</div><p class="subject-meta settings-role-note">${notes.join(" · ")}</p></li>`;
}

// Eligible as caretaker: a property of the role (DL-237), never of one Person.
function eligibleBox(key, shown, checked, disabled) {
  const id = `settings-eligible-${key.replace(/[^A-Za-z0-9_-]/g, "_")}`;
  return html`<label class="care-permission settings-eligible" for="${id}"><input type="checkbox" id="${id}" data-settings-eligible="${key}" data-card="roles" aria-label="${S.eligibleFor(shown)}"${checked ? html` checked` : ""}${disabled ? html` disabled` : ""}> ${S.eligible}</label>`;
}

// What the rows of a card that are not saved yet are called.
const NEW_WORDS = Object.freeze({
  roles: { unnamed: S.unnamed, name: S.newRoleName, note: S.newRole, discard: S.discardNewLabel },
  postures: { unnamed: S.unnamedPosture, name: S.newPostureName, note: S.newPosture, discard: S.discardNewPostureLabel },
  asset_types: { unnamed: S.assetTypes.unnamed, name: S.assetTypes.newName, note: S.newPosture, discard: S.assetTypes.discardLabel },
});

function newRow(add, card, busy, draft) {
  const id = `settings-${card}-new-${add.key.slice(NEW_KEY.length)}`;
  const roles = card === "roles";
  const words = NEW_WORDS[card];
  const shown = trimmed(add.name) || words.unnamed;
  const marker = roles ? html`data-role-new="${add.key}"` : card === "postures" ? html`data-posture-new="${add.key}"` : html`data-type-new="${add.key}"`;
  return html`<li class="settings-role" ${marker}><label class="visually-hidden" for="${id}">${words.name}</label><input type="text" id="${id}" class="care-select" maxlength="64" value="${add.name}" data-settings-new="${add.key}" data-card="${card}"${busy ? html` disabled` : ""}> <span class="subject-meta">${words.note}</span> <button type="button" class="button outlined" data-action="settings-discard-new" data-card="${card}" data-item-key="${add.key}" aria-label="${words.discard(shown)}"${busy ? html` disabled` : ""}>${S.discardNew}</button>${roles ? eligibleBox(add.key, shown, Boolean(draft && draft.eligibility && draft.eligibility[add.key]), busy) : ""}</li>`;
}

function rolesCard(view, drafts, settings) {
  const draft = drafts.roles;
  const busy = Boolean(settings && settings.pending);
  const rows = [...(view.roles ?? []).map((r) => roleRow(r, view, draft, busy)), ...draft.adds.map((a) => newRow(a, "roles", busy, draft))];
  return overviewCard(
    "settings-roles-title",
    S.rolesTitle,
    S.rolesIntro,
    html`<ul class="care-list settings-roles">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add" data-card="roles"${busy ? html` disabled` : ""}>${S.addRole}</button></p>${cardFooter(view, drafts, "roles", settings, S.saveRolesLabel)}`,
  );
}

// --- Function permissions ------------------------------------------------------------------

// What one operation applies to: the capability's own support, as the last Refresh found it.
function applies(fn, op) {
  return fn.applies ? Boolean(fn.applies[op]) : true;
}

// Who provides the capability: Home Assistant's integrations by name, or BehavesWell itself.
function providedBy(fn) {
  const H = S.help;
  if (fn.behaveswell && !(fn.function in H.whereNative)) {
    return fn.available ? H.behavesWell : H.unavailable(H.behavesWell);
  }
  const names = (fn.providers ?? fn.sources ?? []).join(", ");
  return fn.available ? names : H.unavailable(names);
}

// Where the household changes it: only the pages it belongs to (DL-272).
function whereToChange(fn) {
  const H = S.help;
  if (fn.function in H.whereNative) {
    return [H.whereNative[fn.function]];
  }
  if (fn.behaveswell) {
    return [H.wherePosture];
  }
  if (fn.place === "ignore") {
    return [H.whereIgnored];
  }
  const scopes = fn.place ? [fn.place] : (fn.scopes ?? []);
  return ["home", "place", "person"].filter((scope) => scopes.includes(scope)).map((scope) => H.whereScopes[scope]);
}

// The capability's title in its banner, which opens its information (DL-240, DL-249): a native
// disclosure, keyboard and screen-reader operable and never hover-only, marked by the i
// icon. It explains the card in the card's own order (DL-272) and offers no control, so it
// can't reveal or change anything.
function capabilityTitle(fn, heading) {
  const H = S.help;
  const name = functionName(fn);
  const op = (key) => (applies(fn, key) ? (key === "view" ? H.viewPermits : H.controlPermits) : H.notApplicable);
  const places = H.places.map(([place, text]) => html`<li><strong>${place}</strong>: ${text}</li>`);
  const rows = [
    [H.what, H.descriptions[fn.function] ?? name],
    [H.provided, providedBy(fn)],
    ...(fn.behaveswell ? [] : [[S.place.label, html`${H.belongsTo}<ul>${places}</ul>`]]),
    ...(fn.learning ? [[S.learning.label, H.learning]] : []),
    ...(confirmOperations(fn).length ? [[S.confirm.label, H.confirm]] : []),
    [H.view, op("view")],
    [H.control, op("control")],
    [H.notAuthorized, H.notAuthorizedText],
    [H.where, html`<ul>${whereToChange(fn).map((w) => html`<li>${w}</li>`)}</ul>`],
  ].map(([term, value]) => html`<dt>${term}</dt><dd>${value}</dd>`);
  return html`<details class="function-help" data-function-help="${fn.function}"><summary class="banner" title="${H.summaryFor(name)}">${heading}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${INFO_PATH}"/></svg><span class="visually-hidden">${H.summary}</span></summary><dl class="function-help-list">${rows}</dl></details>`;
}

// Where the capability belongs (DL-247). Room Posture has none: Place Setup decides which Places
// use it. Nor does household energy: its meters are always the whole Home's.
function placeField(fn, draft, busy, editable) {
  const P = S.place;
  if (fn.behaveswell) {
    return "";
  }
  const chosen = shownPlace(fn, draft);
  const id = `settings-place-${domId(fn.function)}`;
  const fresh = fn.new ? html`<option value="new"${chosen === "new" ? html` selected` : ""}>${P.names.new}</option>` : "";
  const options = ["home", "person", "place", "ignore"].map((p) => html`<option value="${p}"${p === chosen ? html` selected` : ""}>${P.names[p]}</option>`);
  return html`<p class="settings-place"><label for="${id}">${P.label}</label> <select id="${id}" class="care-select" data-settings-place="${fn.function}" aria-label="${P.labelFor(functionName(fn))}"${busy || !editable ? html` disabled` : ""}>${fresh}<option value=""${chosen ? "" : html` selected`}>${P.suggested((fn.scopes ?? []).map((scope) => P.names[scope]))}</option>${options}</select></p>`;
}

// Learned behavior, below where the capability belongs (DL-248 clause 9): only where it has a
// level that is learned. The time is asked only while it is on.
const LEARNING_MINUTES = [1, 2, 3, 5, 10, 15, 30, 60];

function learningField(fn, draft, disabled) {
  if (!fn.learning) {
    return "";
  }
  const L = S.learning;
  const name = functionName(fn);
  const { on, minutes } = shownLearning(fn, draft);
  const id = `settings-learning-${domId(fn.function)}`;
  const off = disabled ? html` disabled` : "";
  const choices = [...new Set([...LEARNING_MINUTES, minutes])].sort((a, b) => a - b);
  const time = on
    ? html`<p class="settings-place"><label for="${id}-minutes">${L.after}</label> <select id="${id}-minutes" class="care-select" data-settings-learning-minutes="${fn.function}" aria-label="${L.afterFor(name)}"${off}>${choices.map((m) => html`<option value="${m}"${m === minutes ? html` selected` : ""}>${L.minutes(m)}</option>`)}</select></p>`
    : "";
  return html`<div class="settings-learning"><label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-settings-learning="${fn.function}" aria-label="${L.labelFor(name)}"${on ? html` checked` : ""}${off}> ${L.label}</label>${time}</div>`;
}

function domId(value) {
  return value.replace(/[^A-Za-z0-9_-]/g, "_");
}

// Confirm who is asking (DL-259, DL-272): a condition of its own, above the roles and never one of
// them. Each operation ticked then asks how sure to be, where it is set up. Absent without a
// voice assistant.
function confirmOperations(fn) {
  return OPERATIONS.filter((op) => fn.confirm?.[op] && applies(fn, op));
}

function confirmFields(fn, draft, disabled) {
  const operations = confirmOperations(fn);
  if (!operations.length) {
    return "";
  }
  const boxes = operations.map((op) => {
    const held = fn.confirm[op];
    const on = shownConfirm(fn, op, draft);
    const id = `settings-confirm-${domId(fn.function)}-${op}`;
    const note = on === held.suggested ? "" : html`<p class="${on ? "subject-meta" : "notice"}" id="${id}-note" data-confirm-note>${S.confirm.suggested(held.suggested)}</p>`;
    return html`<div class="settings-operation"><label class="care-permission settings-confirm" for="${id}"><input type="checkbox" id="${id}" data-settings-confirm="${fn.function}" data-operation="${op}" aria-label="${S.confirm.labelFor(S.confirm[op], functionName(fn))}"${note ? html` aria-describedby="${id}-note"` : ""}${on ? html` checked` : ""}${disabled ? html` disabled` : ""}> ${S.confirm[op]}</label>${note}</div>`;
  });
  return html`<fieldset class="care-choices settings-confirms"><legend class="settings-operation-name">${S.confirm.label}</legend><div class="settings-operations">${boxes}</div></fieldset>`;
}

// The roles one operation of a capability is allowed to, or Not applicable when the capability
// cannot do it. Every checkbox names the capability, the role and the operation for assistive
// technology.
function operationField(fn, op, view, draft, roles, busy, editable) {
  const name = functionName(fn);
  if (!applies(fn, op)) {
    return html`<div class="settings-operation" data-operation="${op}"><p class="settings-operation-name banner light">${S[op]}</p><p class="subject-meta" data-not-applicable aria-label="${S.notApplicableFor(S[op], name)}">${S.notApplicable}</p></div>`;
  }
  const chosen = shownPermission(view, draft, fn.function, op);
  const boxes = roles.map((role) => {
    const id = `settings-${domId(fn.function)}-${op}-${domId(role.role_id)}`;
    const roleShown = settingsRoleName(role);
    return html`<label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-settings-permission="${fn.function}" data-operation="${op}" data-role-id="${role.role_id}" aria-label="${S.permissionFor(S[op], name, roleShown)}"${chosen.includes(role.role_id) ? html` checked` : ""}${busy || !editable ? html` disabled` : ""}> ${roleShown}</label>`;
  });
  return html`<fieldset class="care-choices settings-operation" data-operation="${op}"><legend class="settings-operation-name banner light">${S[op]}</legend>${boxes}</fieldset>`;
}

// One capability's own card (DL-249), in the order DL-272 gives: its name with what it is, who
// provides it, where it belongs, whether who asks is confirmed, then who may view and who may
// control it. Learned behavior is below where it belongs (DL-248). An ignored
// capability keeps its permissions but has nothing to set.
function capabilityCard(fn, view, draft, roles, busy, editable) {
  const id = `settings-capability-${domId(fn.function)}`;
  const place = shownPlace(fn, draft);
  const heading = html`<h4 id="${id}" class="care-heading">${functionName(fn)}</h4>`;
  const left = fn.still_set_up_in ?? [];
  const notes = html`<p class="subject-meta" data-provided-by${fn.available ? "" : html` data-function-unavailable`}>${fn.available ? S.help.providedBy(providedBy(fn)) : providedBy(fn)}</p>${fn.new ? html`<p class="subject-meta" data-capability-new>${fn.behaveswell ? S.review.ownHint : S.review.hint}</p>` : ""}`;
  const leftover = left.length ? html`<p class="notice" data-still-set-up>${S.place.stillSetUp(left.map((o) => (o.kind === "home" ? S.place.names.home : o.name)))}</p>` : "";
  const body =
    place === "ignore"
      ? html`<p class="subject-meta">${S.place.ignored}</p>`
      : html`${learningField(fn, draft, busy || !editable)}${confirmFields(fn, draft, busy || !editable)}<div class="settings-operations">${OPERATIONS.map((op) => operationField(fn, op, view, draft, roles, busy, editable))}</div>`;
  return html`<li class="settings-capability" data-function="${fn.function}" data-state="${capabilityState(fn)}" data-available="${String(Boolean(fn.available))}"${place === "ignore" ? html` data-ignored` : ""}><section aria-labelledby="${id}">${capabilityTitle(fn, heading)}${notes}${placeField(fn, draft, busy, editable)}${leftover}${body}</section></li>`;
}

// What is new, and the two ways to review it (DL-272). Nothing new is used until then.
function reviewBlock(view, settings, busy) {
  const fresh = newCapabilities(view).length;
  const accepted = settings && settings.saved === "accept" ? html`<p class="success" role="status" tabindex="-1" data-capabilities-accepted>${S.review.accepted}</p>` : "";
  if (!fresh) {
    return accepted;
  }
  const R = S.review;
  const first = fresh === (view.functions ?? []).length;
  return html`${accepted}<div class="settings-review" data-capabilities-new="${fresh}"><p class="settings-operation-name">${first ? R.found(fresh) : R.added(fresh)}</p><p>${R.explain}</p><p class="care-actions"><button type="button" class="button accent" data-action="settings-accept" data-card="permissions"${busy ? html` disabled` : ""}>${R.accept}</button> <button type="button" class="button outlined" data-action="settings-filter" data-card="permissions" data-filter="new"${busy ? html` disabled` : ""}>${first ? R.reviewFirst : R.reviewNew}</button></p></div>`;
}

// Which cards the list shows (DL-272). It hides nothing that is unsaved from Save or Cancel.
function filterBlock(functions, filter) {
  const count = (key) => (key === "all" ? functions.length : functions.filter((fn) => capabilityState(fn) === key).length);
  const buttons = CAPABILITY_FILTERS.map(
    (key) => html`<button type="button" class="button ${key === filter ? "filled" : "outlined"}" data-action="settings-filter" data-card="permissions" data-filter="${key}" aria-pressed="${key === filter ? "true" : "false"}">${S.filter[key]} (${count(key)})</button>`,
  );
  return html`<div class="settings-filter" role="group" aria-label="${S.filter.label}">${buttons}</div>`;
}

// The list folds to one line (DL-276) and is open when something is new. What needs an answer
// stays outside it, and so do Save and Cancel while anything is unsaved.
export function capabilityListOpen(view, settings) {
  return settings?.listOpen ?? newCapabilities(view).length > 0;
}

function listToggle(view, open) {
  const count = (view.functions ?? []).length;
  return html`<p class="settings-fold"><button type="button" class="button outlined" data-action="settings-fold" data-card="permissions" aria-expanded="${String(open)}" aria-controls="settings-capability-list">${open ? S.fold.hide : S.fold.show}</button> <span data-capability-count>${S.fold.count(count, newCapabilities(view).length)}</span></p>`;
}

// The list keeps itself current (DL-272); Refresh Capabilities checks at once, says what it found,
// and changes nothing saved.
function refreshBlock(view, settings, busy) {
  const catalog = view.catalog ?? {};
  const when = catalog.refreshed_at ? S.refreshedAt(new Date(catalog.refreshed_at).toLocaleString()) : S.neverRefreshed;
  const suggested = catalog.refresh_suggested ? html`<p class="notice" data-refresh-suggested>${S.refreshSuggested}</p>` : "";
  const refreshing = settings && settings.pending === "refresh" ? html`<p role="status" class="subject-meta">${S.refreshing}</p>` : "";
  const result = settings && settings.refreshed ? refreshResult(settings.refreshed, view) : "";
  return html`<div class="settings-refresh" data-settings-refresh><p class="subject-meta">${S.refreshAutomatic} ${when}</p>${suggested}${refreshing}${result}<p><button type="button" class="button outlined" data-action="settings-refresh" data-card="permissions" aria-label="${S.refreshLabel}"${busy ? html` disabled` : ""}>${S.refresh}</button></p></div>`;
}

function householdName(view) {
  return settingsRoleName((view.roles ?? []).find((r) => r.role_id === "household") ?? { role_id: "household" });
}

function refreshResult(r, view) {
  const named = (id) => functionName((view.functions ?? []).find((f) => f.function === id) ?? id);
  const lists = [
    [S.refreshNew, r.new],
    [S.refreshStarted(householdName(view)), r.started ?? []],
    [S.refreshReturned, r.returned],
    [S.refreshUnavailable, r.unavailable],
    [S.refreshChanged, r.changed],
  ]
    .filter(([, names]) => names.length)
    .map(([label, names]) => html`<li>${S.refreshResultNames(label, names.map(named))}</li>`);
  return html`<div role="status" data-refresh-result><p class="success">${S.refreshResult(r)}</p>${lists.length ? html`<ul class="care-list">${lists}</ul>` : ""}</div>`;
}

// Capability settings and permissions: one card holding one card for each capability, alphabetically by the
// shown name, with one Save and one Cancel for all of them (DL-237, DL-249).
function functionsCard(view, drafts, settings) {
  const functions = view.functions ?? [];
  const editable = view.permissions_available !== false;
  const busy = Boolean(settings && settings.pending);
  const roles = permissionRoles(view);
  let body;
  if (!editable) {
    body = html`<p class="notice warning-box" data-permissions-unavailable>${S.permissionsUnavailable}</p>`;
  } else if (!functions.length) {
    body = html`<p class="subject-meta" data-no-functions>${S.noFunctions}</p>`;
  } else {
    const filter = CAPABILITY_FILTERS.includes(settings?.filter) ? settings.filter : "all";
    const listed = sortedFunctions(functions).filter((fn) => filter === "all" || capabilityState(fn) === filter);
    const cards = listed.map((fn) => capabilityCard(fn, view, drafts.permissions, roles, busy, editable));
    const open = capabilityListOpen(view, settings);
    const footer = cardFooter(view, drafts, "permissions", settings, S.savePermissionsLabel);
    const unsaved = cardDirty(view, drafts, "permissions") || settings?.error?.card === "permissions" || settings?.saved === "permissions";
    const list = html`${filterBlock(functions, filter)}${cards.length ? html`<ul class="settings-capabilities">${cards}</ul>` : html`<p class="subject-meta" data-filter-empty>${S.filter.none}</p>`}<p class="subject-meta">${S.permissionsRolesNote}</p>`;
    body = html`${reviewBlock(view, settings, busy)}${listToggle(view, open)}<div id="settings-capability-list"${open ? "" : html` hidden`}>${open ? list : ""}</div>${open || unsaved ? footer : ""}`;
  }
  return overviewCard("settings-functions-title", S.functionsTitle, S.functionsIntro, html`${refreshBlock(view, settings, busy)}${body}`);
}

// --- Room Postures --------------------------------------------------------------------------

function postureRow(posture, draft, busy) {
  const shown = postureName(posture);
  const name = posture.posture_id in draft.renames ? draft.renames[posture.posture_id] : shown;
  const id = `settings-posture-${posture.posture_id.replace(/[^A-Za-z0-9_-]/g, "_")}`;
  const removing = Boolean(draft.retires[posture.posture_id]);
  const current = posture.current_in ?? [];
  let action;
  if (removing) {
    action = html`<span class="subject-meta" data-posture-removing>${S.removing}</span> <button type="button" class="button outlined" data-action="settings-keep" data-card="postures" data-item-id="${posture.posture_id}" aria-label="${S.keepPostureLabel(shown)}"${busy ? html` disabled` : ""}>${S.keepRole}</button>`;
  } else if (current.length) {
    action = html`<span class="subject-meta">${S.cantRemoveCurrent}</span>`;
  } else {
    action = html`<button type="button" class="button outlined" data-action="settings-retire" data-card="postures" data-item-id="${posture.posture_id}" aria-label="${S.removePostureLabel(shown)}"${busy ? html` disabled` : ""}>${S.removeRole}</button>`;
  }
  const note = current.length ? S.currentIn(current) : S.notCurrent;
  return html`<li class="settings-role" data-posture="${posture.posture_id}"><label class="visually-hidden" for="${id}">${S.postureNameFor(shown)}</label><div class="settings-role-line"><input type="text" id="${id}" class="care-select" maxlength="64" value="${name}" data-settings-rename="${posture.posture_id}" data-card="postures"${busy || removing ? html` disabled` : ""}>${action}<span class="subject-meta settings-used">${note}</span></div></li>`;
}

function posturesCard(view, drafts, settings) {
  const draft = drafts.postures;
  const busy = Boolean(settings && settings.pending);
  const places = view.posture_places ?? [];
  const rows = [...(view.postures ?? []).map((p) => postureRow(p, draft, busy)), ...draft.adds.map((a) => newRow(a, "postures", busy, draft))];
  return overviewCard(
    "settings-postures-title",
    S.posturesTitle,
    S.posturesIntro,
    html`<p class="subject-meta" data-posture-places>${places.length ? S.posturePlaces(places) : S.noPosturePlaces}</p><ul class="care-list settings-postures">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add" data-card="postures"${busy ? html` disabled` : ""}>${S.addPosture}</button></p>${cardFooter(view, drafts, "postures", settings, S.savePosturesLabel)}`,
  );
}

// --- Asset types ----------------------------------------------------------------------------

function assetTypeRow(type, draft, busy) {
  const T = S.assetTypes;
  const shown = assetTypeName(type);
  const id = `settings-type-${type.type.replace(/[^A-Za-z0-9_-]/g, "_")}`;
  const removing = Boolean(draft.retires[type.type]);
  const off = busy ? html` disabled` : "";
  const press = (kind, label, name) => html`<button type="button" class="button outlined" data-action="settings-${kind}" data-card="asset_types" data-item-id="${type.type}" aria-label="${label}"${off}>${name}</button>`;
  const action = removing
    ? html`<span class="subject-meta">${S.removing}</span> ${press("keep", T.keepLabel(shown), S.keepRole)}`
    : type.required || type.assets
      ? html`<span class="subject-meta">${type.required ? T.required : T.inUse}</span>`
      : press("retire", T.removeLabel(shown), S.removeRole);
  return html`<li class="settings-role" data-asset-type="${type.type}"><label class="visually-hidden" for="${id}">${T.nameFor(shown)}</label><div class="settings-role-line"><input type="text" id="${id}" class="care-select" maxlength="64" value="${draft.renames[type.type] ?? shown}" data-settings-rename="${type.type}" data-card="asset_types"${busy || removing ? html` disabled` : ""}>${action}<span class="subject-meta settings-used">${T.used(type.assets)}</span></div></li>`;
}

function assetTypesCard(view, drafts, settings) {
  if (!view.asset_types) {
    return "";
  }
  const T = S.assetTypes;
  const draft = drafts.asset_types;
  const busy = Boolean(settings && settings.pending);
  const rows = [...view.asset_types.map((t) => assetTypeRow(t, draft, busy)), ...draft.adds.map((a) => newRow(a, "asset_types", busy, draft))];
  return overviewCard(
    "settings-asset-types-title",
    T.title,
    T.intro,
    html`<ul class="care-list settings-asset-types">${rows}</ul><p><button type="button" class="button outlined" data-action="settings-add" data-card="asset_types"${busy ? html` disabled` : ""}>${T.add}</button></p>${cardFooter(view, drafts, "asset_types", settings, T.save)}`,
  );
}

// The Settings page. `state` is the page's data state; `settings` the drafts and save state:
// { draft: { ai_source, roles, permissions, postures }, pending: card | null, error: { card, code } | null,
//   saved: card | null }; `form` the Home vocabulary's workspace, as a Place's Setup has.
export function renderSettings(state, { isAdmin, settings, form = null, trust = null, levels = null, making = null, collapsed = new Set() }) {
  if (!isAdmin) {
    return html`<p class="notice" data-settings-admin-only>${S.adminOnly}</p>`;
  }
  if (!state || state.status === "loading" || state.status === "idle") {
    return loading();
  }
  if (state.status === "error") {
    return retryBlock(state);
  }
  const view = state.data;
  if (!view || !view.available) {
    return html`<p class="notice" data-settings-unavailable>${S.unavailable}</p>`;
  }
  const drafts = settings && settings.draft ? settings.draft : emptySettingsDraft();
  // By the Framework, as Places and People are (DL-239, DL-272): only the stages that hold something.
  const sections = frameworkSections(
    "settings",
    {
      "operational-trust": html`${securityLevelsCard(trust, levels, { editable: true })}${rolesCard(view, drafts, settings)}${functionsCard(view, drafts, settings)}`,
      stewardship: assetCareCard(view, drafts, settings),
      truth: energyCard(view),
      foundation: html`${sourceCard(view, drafts, settings)}${fallbackCard(view, drafts, settings)}${speechCard(view, drafts, settings)}${posturesCard(view, drafts, settings)}${assetTypesCard(view, drafts, settings)}${assetLabelsCard(view, drafts, settings, making)}${homeCard(view, form)}`,
    },
    collapsed,
  );
  return html`<section class="room setup settings" aria-label="${S.title}"><p class="subject-meta">${S.intro}</p>${sections}</section>`;
}
