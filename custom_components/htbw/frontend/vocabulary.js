// Household vocabulary in the Places workspace (Issue #226, Slice 2; DL-163).
//
// "What do you call it?" comes from the household; which devices and entities can
// answer to it comes from Home Assistant, through the capability lists the backend
// builds. Pure functions from state to escaped markup, plus draft helpers.

import { combobox, iconName, mdiIcon } from "./combobox.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

// --- Draft helpers (pure; drafts are never mutated) ----------------------------------

// A saved group's identity: its stored name and capability (DL-163), kept on the draft
// so Remove Vocabulary targets the saved group even after the draft renames it.
export function savedKey(group) {
  return `${group.capability}|${group.name.toLocaleLowerCase()}`;
}

// Other names for the same devices (DL-288), typed in one field with commas between them. A
// draft has the field only once there is something in it.
function alsoCalled(names) {
  return names?.length ? { also: names.join(", ") } : {};
}

export function otherNames(group) {
  const names = new Map();
  for (const value of (group.also ?? "").split(",")) {
    const name = value.trim().replace(/\s+/g, " ");
    const key = name.toLocaleLowerCase();
    if (name && key !== group.name.trim().toLocaleLowerCase() && !names.has(key)) {
      names.set(key, name);
    }
  }
  return [...names.values()];
}

// Every name of an entry, to compare: one name means one thing here.
const allNames = (group) => [group.name.trim(), ...otherNames(group)].map((name) => name.toLocaleLowerCase());

const othersPayload = (group) => (otherNames(group).length ? { also_called: otherNames(group) } : {});

export function startGroups(place) {
  return (place.vocabulary ?? []).map((group) => ({
    name: group.name,
    capability: group.capability,
    targets: group.targets.map((target) => target.id),
    labels: [],
    ...alsoCalled(group.also_called),
    saved: savedKey(group),
  }));
}

// The saved vocabulary without one saved group: what Remove Vocabulary persists. It is
// built from what is saved, never the draft, so unsaved edits elsewhere are not written.
export function vocabularyWithout(place, key) {
  return startGroups(place).filter((group) => group.saved !== key);
}

// --- Card-level state (DL-172): each vocabulary card saves on its own -------------------

const EMPTY_GROUP = Object.freeze({ name: "", capability: "", targets: [] });

// What a card was when last saved: its saved group, or empty for a new card.
export function groupBaseline(place, group) {
  if (!group?.saved) {
    return EMPTY_GROUP;
  }
  return startGroups(place).find((saved) => saved.saved === group.saved) ?? EMPTY_GROUP;
}

// The same assigned devices and entities, in any order. The household cannot order them,
// and a Merged Place reads them back grouped by member Area (the backend's union of its
// members' vocabulary), so order is never a change (#226, Merged Place Save defect).
function sameTargets(a, b) {
  return a.length === b.length && new Set([...a, ...b]).size === new Set(a).size;
}

// Persisted fields only: the capability, what the household calls it, and its assigned
// devices and entities. Label filters and Show all narrow discovery and are never saved,
// so they never make a card unsaved.
export function groupDirty(place, group) {
  const base = groupBaseline(place, group);
  return (
    group.name.trim() !== base.name.trim() ||
    group.capability !== base.capability ||
    otherNames(group).join() !== otherNames(base).join() ||
    !sameTargets(group.targets, base.targets)
  );
}

// The first thing this card needs before it can be saved, or null: a name, a capability,
// at least one device or entity, and a name no other saved vocabulary here uses.
export function cardProblem(place, groups, index) {
  const group = groups[Number(index)];
  if (!group) {
    return null;
  }
  if (!group.name.trim()) {
    return "name";
  }
  if (!group.capability) {
    return "capability";
  }
  if (!group.targets.length) {
    return "targets";
  }
  const taken = new Set(startGroups(place).filter((saved) => saved.saved !== group.saved).flatMap(allNames));
  return allNames(group).some((name) => taken.has(name)) ? "duplicate" : null;
}

// Save is offered (blue) only for a valid, unsaved change.
export function groupSaveReady(place, groups, index) {
  const group = groups[Number(index)];
  return Boolean(group) && groupDirty(place, group) && cardProblem(place, groups, index) === null;
}

// What saving one card persists: the saved vocabulary with only this card's change (in
// its saved position, or added for a new card). Other cards' unsaved edits are not sent.
export function vocabularyWith(place, group) {
  const saved = startGroups(place);
  const draft = { ...group, saved: group.saved };
  const at = group.saved ? saved.findIndex((entry) => entry.saved === group.saved) : -1;
  return at < 0 ? [...saved, draft] : saved.map((entry, index) => (index === at ? draft : entry));
}

// After one card saves: it now matches what is saved, in the order Home Assistant stored
// it; every other card keeps its edits, and so does this one if it changed while saving.
// When no card has an unsaved change left, the draft starts again from what is saved.
export function afterGroupSaved(place, groups, index) {
  const next = groups.map((group, position) => {
    if (position !== Number(index)) {
      return group;
    }
    const saved = { ...group, saved: savedKey({ ...group, name: group.name.trim() }) };
    return groupDirty(place, saved) ? saved : { ...saved, targets: groupBaseline(place, saved).targets };
  });
  const saved = startGroups(place);
  const clean = next.length === saved.length && next.every((group) => group.saved && !groupDirty(place, group));
  return clean ? null : next;
}

export function startNames(place) {
  return { ...(place.function_names ?? {}) };
}

export function addGroup(groups) {
  return [...groups, { name: "", capability: "", targets: [], labels: [] }];
}

export function removeGroup(groups, index) {
  return groups.filter((_, position) => position !== Number(index));
}

function update(groups, index, change) {
  const position = Number(index);
  return groups.map((group, i) => (i === position ? { ...group, ...change(group) } : group));
}

export function setGroupName(groups, index, name) {
  return groups[Number(index)]?.name === name ? groups : update(groups, index, () => ({ name }));
}

export function setGroupAlso(groups, index, also) {
  return (groups[Number(index)]?.also ?? "") === also ? groups : update(groups, index, () => ({ also }));
}

// A new capability clears the group's devices and Label filter: both were for the old one.
export function setGroupCapability(groups, index, capability) {
  const group = groups[Number(index)];
  if (!group || group.capability === capability) {
    return groups;
  }
  return update(groups, index, () => ({ capability, targets: [], labels: [] }));
}

// The Label filter narrows discovery only (Owner decision, #226): it is never saved and
// never touches an assignment already made.
export function toggleGroupLabel(groups, index, labelId, on) {
  const group = groups[Number(index)];
  if (!group || (group.labels ?? []).includes(labelId) === on) {
    return groups;
  }
  const labels = on ? [...(group.labels ?? []), labelId] : (group.labels ?? []).filter((id) => id !== labelId);
  return update(groups, index, () => ({ labels }));
}

// row "new" adds a device or entity; a number replaces that row. No-ops return the
// same array, so the panel can skip a re-render.
export function setGroupTarget(groups, index, row, value) {
  const group = groups[Number(index)];
  if (!group || !value) {
    return groups;
  }
  const targets = [...group.targets];
  if (row === "new") {
    if (targets.includes(value)) {
      return groups;
    }
    targets.push(value);
  } else {
    const position = Number(row);
    if (targets.includes(value) && targets[position] !== value) {
      return groups;
    }
    targets[position] = value;
  }
  return update(groups, index, () => ({ targets }));
}

export function removeGroupTarget(groups, index, row) {
  return update(groups, index, (group) => ({
    targets: group.targets.filter((_, position) => position !== Number(row)),
  }));
}

// The first thing the household must correct before saving, or null. An empty group is
// never saved (Owner decision, #226): it needs a name, a capability and a device.
export function groupProblem(groups) {
  const seen = new Set();
  for (const [index, group] of groups.entries()) {
    const n = index + 1;
    const name = group.name.trim();
    if (!name) {
      return { kind: "name", n };
    }
    if (!group.capability) {
      return { kind: "capability", n };
    }
    if (!group.targets.length) {
      return { kind: "targets", n };
    }
    const names = allNames(group);
    if (names.some((one) => seen.has(one))) {
      return { kind: "duplicate", n };
    }
    names.forEach((one) => seen.add(one));
  }
  return null;
}

// A device family (Interface, DL-169) commissions devices; every other family entities.
export function vocabularyPayload(groups, kinds = {}) {
  return groups.map((group) => ({
    name: group.name.trim(),
    capability: group.capability,
    ...(kinds[group.capability] === "device"
      ? { device_ids: [...group.targets] }
      : { entity_ids: [...group.targets] }),
    ...othersPayload(group),
  }));
}

export function namesPayload(names) {
  return Object.fromEntries(Object.entries(names).map(([fn, name]) => [fn, String(name).trim()]));
}

// What Places knows about a device or entity: from the capability lists, else from the
// saved vocabulary (which also covers ones Home Assistant no longer has).
export function targetInfo(place, id) {
  for (const options of Object.values(place.capabilities ?? {})) {
    const found = options.find((option) => option.id === id);
    if (found) {
      return found;
    }
  }
  for (const group of place.vocabulary ?? []) {
    const found = group.targets.find((target) => target.id === id);
    if (found) {
      return { ...found, in_area: false };
    }
  }
  return { id, label: id, exists: false, available: false, in_area: false };
}

// In the default discovery scope: this Place's Area(s), plus Arealess household-wide
// information (the backend decides; older payloads only say in_area).
function inScope(option) {
  return option.in_scope ?? option.in_area;
}

// Offered for a new assignment: eligible (the backend lists only those), in scope (or
// Show all), and currently available. An unavailable resource is never offered as a new
// choice; one already assigned stays in its own row, marked (Owner decision, #226).
function offerable(option, showAll) {
  return (showAll || inScope(option)) && option.available !== false;
}

// Match-any: with Labels selected, a resource any of them tags; with none, everything.
function labelMatch(option, labels) {
  return !labels?.length || (option.labels ?? []).some((id) => labels.includes(id));
}

// The capabilities this group may choose: every verified commissionable capability with
// a currently available device or entity anywhere in Home Assistant, and always the
// group's own (Owner decisions B and C, DL-170). Never narrowed by Area, Place, Floor,
// vocabulary or assignments, so there is no Show all beside it; the resource selectors
// below default to this Place and keep their own Show all.
export function capabilityChoices(place, group) {
  const ids = place.capability_ids ?? Object.keys(place.capabilities ?? {});
  const own = group?.capability && !ids.includes(group.capability) ? [group.capability] : [];
  return [...ids, ...own]
    .filter((id) => {
      const options = place.capabilities?.[id] ?? [];
      return id === group?.capability || options.some((option) => option.available !== false);
    })
    .sort((a, b) => CAPABILITY_ORDER.compare(capabilityLabel(a, place), capabilityLabel(b, place)));
}

// The household-facing name a capability is listed under; its identifier is unchanged. A
// capability derived from Home Assistant's own classification (DL-242) has Home Assistant's
// name for it, sent with the Place.
export function capabilityLabel(id, place = null) {
  return STRINGS.capabilities[id] ?? place?.capability_names?.[id] ?? id;
}

// The same name with who provides it, only where another choice has that name too (DL-276):
// "Sensor (AccuWeather)".
function choiceLabel(capability, choices, place) {
  const label = capabilityLabel(capability, place);
  const providers = place?.capability_providers?.[capability] ?? [];
  const twin = choices.some((other) => other !== capability && capabilityLabel(other, place) === label);
  return twin && providers.length ? STRINGS.places.capabilityFrom(label, providers) : label;
}

// True for a saved group whose capability is no longer a Room capability, such as one that
// now follows the Person (DL-242). It is kept and not used: shown only as such,
// with Delete, in Setup (DL-276). Entire Home > Setup decides what is available.
export function capabilityRetired(place, group) {
  const ids = place.capability_ids;
  return Boolean(ids && group?.capability && !ids.includes(group.capability));
}

// Alphabetical by the shown name (Owner direction, #226): locale-aware, case- and
// accent-insensitive, with numbers in numeric order (PM1, PM2.5, PM10). Sorting only
// orders the list; identifiers, the selection and what is saved are untouched.
const CAPABILITY_ORDER = new Intl.Collator(undefined, { sensitivity: "base", numeric: true });

// The Labels worth offering for a group: those tagging one of its capability's candidates.
export function labelChoices(place, group) {
  const used = new Set((place.capabilities?.[group?.capability] ?? []).flatMap((option) => option.labels ?? []));
  return (place.labels ?? []).filter((label) => used.has(label.label_id));
}

// The Label selector's options: the worthwhile Labels not already chosen as a filter.
export function labelOptions(place, group) {
  const chosen = group?.labels ?? [];
  return labelChoices(place, group)
    .filter((label) => !chosen.includes(label.label_id))
    .map((label) => ({ id: label.label_id, label: label.name, kind: "label" }));
}

// The choices for one selector: the capability's devices and entities, this Place's by
// default and every Area's with Show all, narrowed by any Labels chosen; a row's own
// value is always offered, whatever the filters.
export function groupOptions(place, groups, index, row, showAll) {
  const group = groups[Number(index)];
  if (!group || !group.capability) {
    return [];
  }
  const own = row === "new" ? null : group.targets[Number(row)];
  const filters = row === "new" ? group.labels : [];
  const options = (place.capabilities?.[group.capability] ?? []).filter(
    (option) =>
      option.id === own ||
      (!group.targets.includes(option.id) && offerable(option, showAll) && labelMatch(option, filters)),
  );
  if (own && !options.some((option) => option.id === own)) {
    options.unshift(targetInfo(place, own));
  }
  return options;
}

// On/off-only members of a Lighting group (DL-164): Home Assistant reports no brightness.
export function onOffOnly(info) {
  return Array.isArray(info.operations) && info.operations.length > 0 && !info.operations.includes("brightness");
}

// --- Rendering -----------------------------------------------------------------------

export function targetText(info) {
  if (!info.exists) {
    return `${info.label} (${STRINGS.places.missingTag})`;
  }
  const tags = [];
  if (info.eligible === false) {
    tags.push(STRINGS.places.attentionTag);
  }
  if (onOffOnly(info)) {
    tags.push(STRINGS.places.onOffTag);
  }
  if (info.available === false) {
    tags.push(STRINGS.places.unavailableTag);
  }
  return tags.length ? `${info.label} (${tags.join(", ")})` : info.label;
}

// The Device and Area a resource belongs to, as Home Assistant's pickers show them
// beside its name; any attention tag comes first.
export function resourceContext(info) {
  const tags = [];
  if (info.exists === false) {
    tags.push(STRINGS.places.missingTag);
  } else {
    if (info.eligible === false) {
      tags.push(STRINGS.places.attentionTag);
    }
    if (onOffOnly(info)) {
      tags.push(STRINGS.places.onOffTag);
    }
    if (info.available === false) {
      tags.push(STRINGS.places.unavailableTag);
    }
  }
  const device = info.device_name && info.device_name !== info.label ? info.device_name : null;
  return [...tags, device, info.area_name].filter(Boolean).join(" · ");
}

export function showAllBox(key, checked, disabled) {
  return html`<label class="show-all"><input type="checkbox" data-show-all="${key}" ${checked ? html`checked` : ""} ${disabled}> ${STRINGS.places.showAll}</label>`;
}

// The searchable selector's options for adding to a group (Home Assistant's own name,
// with the entity ID as the secondary line, as Home Assistant's pickers show it).
export function targetOptions(place, groups, index, showAll) {
  return groupOptions(place, groups, index, "new", showAll).map(pickerOption);
}

// A selector option: Home Assistant's name, with its Device and Area (else the entity ID)
// as the secondary line. The entity ID stays searchable either way.
function pickerOption(option) {
  return { ...option, secondary: resourceContext(option) || (option.kind === "device" ? "" : option.entity_id ?? option.id) };
}

// One assigned resource, as Home Assistant's own pickers show it: icon, name, its Device
// and Area, a gray X that clears it from this card, and the arrow that opens the same
// eligible choices to replace it. Both change only this card's unsaved draft; nothing is
// written until Save, and the Home Assistant resource itself is never touched.
function assignedRow(place, groups, index, row, showAll, disabled) {
  const group = groups[index];
  const info = targetInfo(place, group.targets[row]);
  return html`<li class="assigned-row">${combobox({
    key: `gr:${index}:${row}`,
    label: STRINGS.places.replaceTarget(info.label),
    placeholder: STRINGS.places.searchTargets,
    options: groupOptions(place, groups, index, row, showAll).map(pickerOption),
    capability: group.capability,
    empty: STRINGS.places.noMatches,
    disabled,
    selected: { id: info.id, label: info.label },
    icon: iconName(info, group.capability),
    resourceIcons: true,
    iconOption: info,
    context: resourceContext(info),
    clear: { label: STRINGS.places.clearTarget(info.label), action: "remove-group-target", group: index, row },
  })}</li>`;
}

// The editor's words: a Place's, or the Home's or a Person's own where they differ (DL-247).
function words(place) {
  return place.words ? { ...STRINGS.places, ...place.words } : STRINGS.places;
}

// What belongs to the Home or to one Person, in the shape this editor gives a Place, so all of
// them use one editor and one save path. ``id`` can never be a Home Assistant Area's: those have
// no colon. Everything offered belongs to the owner, so there is no Show all.
export function ownerPlace(setup, { kind, id, words: own }) {
  const named = (target) => (target.exists === false && !target.label ? { ...target, label: STRINGS.places.goneFromHomeAssistant } : target);
  return {
    ...setup,
    kind,
    owner: true,
    words: own,
    area_id: id,
    vocabulary: (setup.vocabulary ?? []).map((group) => ({ ...group, targets: group.targets.map(named) })),
  };
}

// What saving an owner's vocabulary sends: all of it, each resource by its stable identifier.
export function resourcesPayload(groups) {
  return groups.map((group) => ({ name: group.name.trim(), capability: group.capability, resources: [...group.targets], ...othersPayload(group) }));
}

function capabilityField(place, group, index, disabled) {
  const choices = capabilityChoices(place, group);
  const select = html`<select id="group-capability-${index}" data-group-capability="${index}" ${disabled}><option value="">${words(place).chooseCapability}</option>${choices.map(
    (capability) =>
      html`<option value="${capability}" ${capability === group.capability ? html`selected` : ""}>${choiceLabel(capability, choices, place)}</option>`,
  )}</select>`;
  const empty = choices.length ? "" : html`<p class="subject-meta">${words(place).noCapabilities}</p>`;
  return html`<div class="field-row"><label for="group-capability-${index}">${words(place).capability}</label>${select}${empty}</div>`;
}

// Optional discovery filter (Owner decision, #226): any chosen Label matches (OR). It is
// never saved and never changes an assignment already made.
function labelFilter(place, group, index, disabled) {
  const labels = labelChoices(place, group);
  if (!group.capability || !labels.length) {
    return "";
  }
  const chosen = (group.labels ?? []).map((id) => labels.find((label) => label.label_id === id) ?? { label_id: id, name: id });
  const chips = chosen.length
    ? html`<ul class="label-chips">${chosen.map(
        (label) =>
          html`<li class="label-chip">${mdiIcon("label-outline", 18)}<span>${label.name}</span><button type="button" class="chip-remove" data-action="remove-group-label" data-group="${index}" data-label="${label.label_id}" aria-label="${words(place).removeLabelFilter(label.name)}" ${disabled}>×</button></li>`,
      )}</ul>`
    : "";
  const options = labelOptions(place, group);
  const picker = options.length
    ? combobox({
        key: `gl:${index}`,
        label: words(place).labelFilter,
        placeholder: words(place).searchLabels,
        options,
        empty: words(place).noMatches,
        disabled,
      })
    : "";
  return html`<div class="label-filter"><p class="field-kind">${words(place).labelFilter}</p>${chips}${picker}<p class="subject-meta">${words(place).labelFilterHint}</p></div>`;
}

function groupEditor(place, groups, index, form, disabled) {
  const group = groups[index];
  const title = group.name.trim() || words(place).newGroup;
  const key = `group:${index}`;
  const showAll = Boolean(form.showAll?.[key]);
  const rows = group.targets.length
    ? html`<ul class="assigned">${group.targets.map((_, row) => assignedRow(place, groups, index, row, showAll, disabled))}</ul>`
    : "";
  let adder;
  if (!group.capability) {
    adder = html`<p class="subject-meta">${words(place).chooseCapabilityFirst}</p>`;
  } else if (!(place.capabilities?.[group.capability] ?? []).length) {
    adder = html`<p class="subject-meta">${words(place).noSource}</p>`;
  } else if (groupOptions(place, groups, index, "new", showAll).length) {
    const picker = combobox({
      key: `gt:${index}`,
      label: words(place).addTargetLabel(title),
      placeholder: words(place).searchTargets,
      options: targetOptions(place, groups, index, showAll),
      capability: group.capability,
      empty: words(place).noMatches,
      disabled,
      resourceIcons: true,
    });
    adder = html`<div class="pick-row">${picker}${place.owner ? "" : showAllBox(key, showAll, disabled)}</div>`;
  } else {
    const filtered = (group.labels ?? []).length > 0;
    const message = filtered
      ? words(place).noneWithLabels
      : showAll
        ? words(place).noMoreSources
        : group.targets.length
          ? words(place).noMoreHere
          : words(place).noneHere;
    adder = html`<div class="pick-row"><p class="subject-meta">${message}</p>${showAll || place.owner ? "" : showAllBox(key, showAll, disabled)}</div>`;
  }
  const mixed =
    group.capability === "lighting" && group.targets.some((id) => onOffOnly(targetInfo(place, id)))
      ? html`<p class="notice">${words(place).onOffDisclosure}</p>`
      : "";
  return html`<form class="group" data-form="group" data-group="${index}" novalidate aria-labelledby="group-title-${index}"><h4 class="group-title banner" id="group-title-${index}"><span>${title}</span>${group.capability ? html`<span class="banner-meta">${capabilityLabel(group.capability, place)}</span>` : ""}</h4>
${capabilityField(place, group, index, disabled)}
<div class="field-row"><label for="group-name-${index}">${words(place).whatCalledThis}</label><input id="group-name-${index}" type="text" autocomplete="off" data-group-name="${index}" value="${group.name}" aria-describedby="group-name-help-${index}" ${disabled}></div>
<p class="subject-meta field-help" id="group-name-help-${index}">${words(place).whatCalledHelp}</p>
<div class="field-row"><label for="group-also-${index}">${words(place).alsoCalled}</label><input id="group-also-${index}" type="text" autocomplete="off" data-group-also="${index}" value="${group.also ?? ""}" aria-describedby="group-also-help-${index}" ${disabled}></div>
<p class="subject-meta field-help" id="group-also-help-${index}">${words(place).alsoCalledHelp}</p>
${labelFilter(place, group, index, disabled)}
<p class="field-kind">${words(place).assigned}</p>
${rows}${adder}${mixed}
${groupFooter(place, groups, index, form, title, disabled)}
</form>`;
}

// Home Assistant's card footer (DL-172): red Delete, then Save, at the bottom right. Save
// is always shown: gray and disabled until this card has a valid unsaved change, blue
// then, and disabled while any write is in flight. Delete removes the whole group.
function groupFooter(place, groups, index, form, title, disabled) {
  const group = groups[index];
  const dirty = groupDirty(place, group);
  const problem = dirty ? cardProblem(place, groups, index) : null;
  const ready = dirty && problem === null && !form.pending;
  const saving = form.pending === `group-${index}`;
  const hint = problem ? html`<p class="subject-meta card-hint" id="group-hint-${index}">${STRINGS.places.groupProblem[problem](index + 1)}</p>` : "";
  return html`${hint}${cardFeedbackFor(form, `group-${index}`)}<div class="card-footer"><button type="button" class="button plain danger" data-action="remove-group" data-group="${index}" aria-label="${words(place).deleteGroupLabel(title)}" ${disabled}>${words(place).delete}</button><button type="submit" class="button accent" data-save-group="${index}" ${ready ? "" : html`disabled`}${saving ? html` aria-busy="true"` : ""}${problem ? html` aria-describedby="group-hint-${index}"` : ""}>${saving ? words(place).saving : words(place).save}</button></div>`;
}

function cardFeedbackFor(form, card) {
  if (form.error && form.error.card === card) {
    return html`<p role="alert" class="form-error" id="${card}-feedback" tabindex="-1">${STRINGS.writeErrors[form.error.code] ?? STRINGS.writeErrors.unknown}</p>`;
  }
  if (form.saved === card) {
    return html`<p class="success" role="status" id="${card}-feedback" tabindex="-1">${STRINGS.places.saved}</p>`;
  }
  return "";
}

// Kept from before its capability belonged elsewhere, or was ignored: not used, and can be
// deleted here (DL-276).
function unusedGroup(place, groups, index, disabled) {
  const group = groups[index];
  const name = capabilityLabel(group.capability, place);
  return html`<section class="group unused" data-unused-group="${index}" aria-labelledby="group-title-${index}"><h4 class="group-title banner" id="group-title-${index}"><span>${group.name}</span><span class="banner-meta">${name}</span></h4>
<p>${STRINGS.places.unusedGroup(name, place.capability_places?.[group.capability])}</p>
<div class="card-footer"><button type="button" class="button plain danger" data-action="remove-group" data-group="${index}" aria-label="${words(place).deleteGroupLabel(group.name)}" ${disabled}>${words(place).delete}</button></div></section>`;
}

// What isn't offered because every source of it is a Person's own (DL-276), and whose.
function onlyElsewhere(place) {
  return Object.entries(place.only_elsewhere ?? {})
    .filter(([, people]) => people.length)
    .map(([capability, people]) => html`<p class="subject-meta" data-only-elsewhere="${capability}">${STRINGS.places.onlyElsewhere(capabilityLabel(capability, place), people)}</p>`);
}

export function renderVocabularyEditor(place, form, groups, disabled) {
  return html`<section class="vocabulary" aria-labelledby="vocabulary-title"><h3 id="vocabulary-title">${words(place).vocabularyTitle}</h3>
<p class="notice">${words(place).vocabularyIntro}</p>
${groups.map((group, index) => (group.saved && capabilityRetired(place, group) ? unusedGroup(place, groups, index, disabled) : groupEditor(place, groups, index, form, disabled)))}
<p><button type="button" class="button filled pill-add" data-action="add-group" ${disabled}>${mdiIcon("plus", 18)}<span>${words(place).addGroup}</span></button></p>
<p class="subject-meta">${words(place).notChoosable}</p>${onlyElsewhere(place)}</section>`;
}

// The Home's or a Person's vocabulary in its card, with the outcome of removing an entry.
export function ownerVocabulary(place, form) {
  const feedback =
    form.saved === "vocabulary" && form.removed
      ? html`<p class="success" role="status" id="vocabulary-feedback" tabindex="-1">${STRINGS.places.vocabularyRemoved(form.removed)}</p>`
      : cardFeedbackFor({ ...form, saved: null }, "vocabulary");
  return html`<div class="room-form">${renderVocabularyEditor(place, form, form.groups ?? startGroups(place), form.pending ? html`disabled` : "")}${feedback}</div>`;
}

// Read-only: administrators see each name, capability and its devices; everyone else
// sees only the commissioning counts (Owner decision O3: minimized results).
export function renderVocabularyView(place, isAdmin) {
  const header = html`<h3 id="vocabulary-title">${words(place).vocabularyTitle}</h3>`;
  if (!isAdmin || !place.vocabulary) {
    return "";
  }
  const shown = place.vocabulary.filter((group) => !capabilityRetired(place, group));
  if (!shown.length) {
    return html`<section class="vocabulary" aria-labelledby="vocabulary-title">${header}<p class="subject-meta">${STRINGS.places.vocabularyNone}</p></section>`;
  }
  return html`<section class="vocabulary" aria-labelledby="vocabulary-title">${header}<dl class="functions">${shown.map(
    (group) =>
      html`<div><dt>${group.name} <span class="subject-meta">${capabilityLabel(group.capability, place)}</span>${group.also_called?.length ? html` <span class="subject-meta">${words(place).alsoCalledNames(group.also_called)}</span>` : ""}</dt><dd><ul class="references">${group.targets.map(
        (target) => html`<li>${targetText(target)}</li>`,
      )}</ul></dd></div>`,
  )}</dl></section>`;
}
