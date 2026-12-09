// Household vocabulary in the Places workspace (Issue #226, Slice 2; DL-163).
//
// "What do you call it?" comes from the household; which devices and entities can
// answer to it comes from Home Assistant, through the capability lists the backend
// builds. Pure functions from state to escaped markup, plus draft helpers.

import { combobox, iconName, mdiIcon } from "./combobox.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

// --- Draft helpers (pure; drafts are never mutated) ----------------------------------

export function startGroups(place) {
  return (place.vocabulary ?? []).map((group) => ({
    name: group.name,
    capability: group.capability,
    targets: group.targets.map((target) => target.id),
    labels: [],
  }));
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
    const key = name.toLocaleLowerCase();
    if (seen.has(key)) {
      return { kind: "duplicate", n };
    }
    seen.add(key);
  }
  return null;
}

// Legacy adoption (Owner decision J, DL-170): a resource an established Room Interaction
// default or native Room Environment source already uses, but no vocabulary commissions.
// The household chooses where it goes: into an existing group of its capability (index)
// or a new group ("new") with no name, which the household must give before saving. The
// established binding is never touched; nothing is named on the household's behalf.
export function adoptTarget(groups, capability, id, into) {
  if (groups.some((group) => group.capability === capability && group.targets.includes(id))) {
    return groups;
  }
  if (into === "new") {
    return [...groups, { name: "", capability, targets: [id], labels: [] }];
  }
  const group = groups[Number(into)];
  if (!group || group.capability !== capability) {
    return groups;
  }
  return update(groups, into, () => ({ targets: [...group.targets, id] }));
}

// The proposals the draft has not yet adopted.
export function openAdoption(place, groups) {
  return (place.adoption ?? []).filter(
    (item) => !groups.some((group) => group.capability === item.capability && group.targets.includes(item.id)),
  );
}

// Removal safety (Owner decision K, DL-170): saved members that an established Room
// Interaction default or Room Environment source depends on, missing from the draft. The
// backend refuses the same save; this lets the card say so before sending it.
export function removalConflicts(place, groups) {
  const saved = (capability, id) =>
    (place.vocabulary ?? []).some((group) => group.capability === capability && group.targets.some((t) => t.id === id));
  const kept = (capability, id) => groups.some((group) => group.capability === capability && group.targets.includes(id));
  return (place.dependencies ?? []).filter((d) => saved(d.capability, d.id) && !kept(d.capability, d.id));
}

// A device family (Interface, DL-169) commissions devices; every other family entities.
export function vocabularyPayload(groups, kinds = {}) {
  return groups.map((group) => ({
    name: group.name.trim(),
    capability: group.capability,
    ...(kinds[group.capability] === "device"
      ? { device_ids: [...group.targets] }
      : { entity_ids: [...group.targets] }),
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
  return ids.filter((id) => {
    const options = place.capabilities?.[id] ?? [];
    return id === group?.capability || options.some((option) => option.available !== false);
  });
}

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

export function showAllBox(key, checked, disabled) {
  return html`<label class="show-all"><input type="checkbox" data-show-all="${key}" ${checked ? html`checked` : ""} ${disabled}> ${STRINGS.places.showAll}</label>`;
}

// The searchable selector's options for adding to a group (Home Assistant's own name,
// with the entity ID as the secondary line, as Home Assistant's pickers show it).
export function targetOptions(place, groups, index, showAll) {
  return groupOptions(place, groups, index, "new", showAll).map((option) => ({
    ...option,
    secondary: option.kind === "device" ? "" : option.id,
  }));
}

function assignedRow(place, group, index, row, title, disabled) {
  const info = targetInfo(place, group.targets[row]);
  return html`<li class="assigned-row">${mdiIcon(iconName(info, group.capability), 24)}<span class="assigned-text">${targetText(info)}</span><button type="button" class="secondary" data-action="remove-group-target" data-group="${index}" data-index="${row}" aria-label="${STRINGS.places.removeLabel(title, "item", row + 1)}" ${disabled}>${STRINGS.places.remove}</button></li>`;
}

function capabilityField(place, group, index, disabled) {
  const choices = capabilityChoices(place, group);
  const select = html`<select id="group-capability-${index}" data-group-capability="${index}" ${disabled}><option value="">${STRINGS.places.chooseCapability}</option>${choices.map(
    (capability) =>
      html`<option value="${capability}" ${capability === group.capability ? html`selected` : ""}>${STRINGS.capabilities[capability] ?? capability}</option>`,
  )}</select>`;
  const empty = choices.length ? "" : html`<p class="subject-meta">${STRINGS.places.noCapabilities}</p>`;
  return html`<div class="field-row"><label for="group-capability-${index}">${STRINGS.places.capability}</label>${select}${empty}</div>`;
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
          html`<li class="label-chip">${mdiIcon("label-outline", 18)}<span>${label.name}</span><button type="button" class="chip-remove" data-action="remove-group-label" data-group="${index}" data-label="${label.label_id}" aria-label="${STRINGS.places.removeLabelFilter(label.name)}" ${disabled}>×</button></li>`,
      )}</ul>`
    : "";
  const options = labelOptions(place, group);
  const picker = options.length
    ? combobox({
        key: `gl:${index}`,
        label: STRINGS.places.labelFilter,
        placeholder: STRINGS.places.searchLabels,
        options,
        empty: STRINGS.places.noMatches,
        disabled,
      })
    : "";
  return html`<div class="label-filter"><p class="field-kind">${STRINGS.places.labelFilter}</p>${chips}${picker}<p class="subject-meta">${STRINGS.places.labelFilterHint}</p></div>`;
}

function groupEditor(place, groups, index, form, disabled) {
  const group = groups[index];
  const title = group.name.trim() || STRINGS.places.newGroup;
  const key = `group:${index}`;
  const showAll = Boolean(form.showAll?.[key]);
  const rows = group.targets.length
    ? html`<ul class="assigned">${group.targets.map((_, row) => assignedRow(place, group, index, row, title, disabled))}</ul>`
    : "";
  let adder;
  if (!group.capability) {
    adder = html`<p class="subject-meta">${STRINGS.places.chooseCapabilityFirst}</p>`;
  } else if (!(place.capabilities?.[group.capability] ?? []).length) {
    adder = html`<p class="subject-meta">${STRINGS.places.noSource}</p>`;
  } else if (groupOptions(place, groups, index, "new", showAll).length) {
    const picker = combobox({
      key: `gt:${index}`,
      label: STRINGS.places.addTargetLabel(title),
      placeholder: STRINGS.places.searchTargets,
      options: targetOptions(place, groups, index, showAll),
      capability: group.capability,
      empty: STRINGS.places.noMatches,
      disabled,
    });
    adder = html`<div class="pick-row">${picker}${showAllBox(key, showAll, disabled)}</div>`;
  } else {
    const filtered = (group.labels ?? []).length > 0;
    const message = filtered
      ? STRINGS.places.noneWithLabels
      : showAll
        ? STRINGS.places.noMoreSources
        : group.targets.length
          ? STRINGS.places.noMoreHere
          : STRINGS.places.noneHere;
    adder = html`<div class="pick-row"><p class="subject-meta">${message}</p>${showAll ? "" : showAllBox(key, showAll, disabled)}</div>`;
  }
  const mixed =
    group.capability === "lighting" && group.targets.some((id) => onOffOnly(targetInfo(place, id)))
      ? html`<p class="notice">${STRINGS.places.onOffDisclosure}</p>`
      : "";
  return html`<fieldset class="group"><legend>${title}</legend>
${capabilityField(place, group, index, disabled)}
<div class="field-row"><label for="group-name-${index}">${STRINGS.places.whatCalledThis}</label><input id="group-name-${index}" type="text" autocomplete="off" data-group-name="${index}" value="${group.name}" ${disabled}></div>
${labelFilter(place, group, index, disabled)}
<p class="field-kind">${STRINGS.places.assigned}</p>
${rows}${adder}${mixed}
<p class="group-actions"><button type="submit" class="action" ${disabled}>${STRINGS.places.saveVocabulary}</button><button type="button" class="secondary" data-action="remove-group" data-group="${index}" aria-label="${STRINGS.places.removeGroupLabel(title)}" ${disabled}>${STRINGS.places.removeGroup}</button></p>
</fieldset>`;
}

function dependentText(item) {
  return item.kind === "interaction"
    ? STRINGS.places.adoptInteraction(STRINGS.functions[item.key] ?? item.key)
    : STRINGS.places.adoptEnvironment(STRINGS.environment[item.key] ?? item.key);
}

// "Needs commissioning" (§17–§18): each established resource no vocabulary holds yet, with
// the household's explicit ways to adopt it. An ineligible one needs attention instead.
function adoptionList(place, groups, disabled) {
  const open = openAdoption(place, groups);
  if (!open.length) {
    return "";
  }
  const items = open.map((item) => {
    const info = targetInfo(place, item.id);
    const capability = STRINGS.capabilities[item.capability] ?? item.capability;
    const head = html`${mdiIcon(iconName(info, item.capability), 24)}<span class="assigned-text">${info.label} <span class="subject-meta">${capability} · ${dependentText(item)}</span></span>`;
    if (!item.eligible) {
      return html`<li class="assigned-row">${head}<span class="status warning">${STRINGS.places.attentionTag}</span></li>`;
    }
    const into = groups
      .map((group, index) => ({ group, index }))
      .filter(({ group }) => group.capability === item.capability)
      .map(
        ({ group, index }) =>
          html`<button type="button" class="secondary" data-action="adopt" data-capability="${item.capability}" data-id="${item.id}" data-into="${index}" ${disabled}>${STRINGS.places.adoptInto(group.name.trim() || STRINGS.places.newGroup)}</button>`,
      );
    const fresh = html`<button type="button" class="secondary" data-action="adopt" data-capability="${item.capability}" data-id="${item.id}" data-into="new" ${disabled}>${STRINGS.places.adoptNew}</button>`;
    return html`<li class="assigned-row">${head}<span class="adopt-actions">${into}${fresh}</span></li>`;
  });
  return html`<div class="adoption"><p class="field-kind">${STRINGS.places.needsCommissioning}</p><p class="subject-meta">${STRINGS.places.adoptionIntro}</p><ul class="assigned">${items}</ul></div>`;
}

export function renderVocabularyEditor(place, form, groups, disabled) {
  return html`<section class="vocabulary" aria-labelledby="vocabulary-title"><h3 id="vocabulary-title">${STRINGS.places.vocabularyTitle}</h3>
<p class="notice">${STRINGS.places.vocabularyIntro}</p>
${adoptionList(place, groups, disabled)}
${groups.map((_, index) => groupEditor(place, groups, index, form, disabled))}
<p><button type="button" class="secondary" data-action="add-group" ${disabled}>${STRINGS.places.addGroup}</button></p>
<p class="subject-meta">${STRINGS.places.notChoosable}</p></section>`;
}

// Read-only: administrators see each name, capability and its devices; everyone else
// sees only the commissioning counts (Owner decision O3: minimized results).
export function renderVocabularyView(place, isAdmin) {
  const header = html`<h3 id="vocabulary-title">${STRINGS.places.vocabularyTitle}</h3>`;
  if (!isAdmin || !place.vocabulary) {
    return "";
  }
  if (!place.vocabulary.length) {
    return html`<section class="vocabulary" aria-labelledby="vocabulary-title">${header}<p class="subject-meta">${STRINGS.places.vocabularyNone}</p></section>`;
  }
  return html`<section class="vocabulary" aria-labelledby="vocabulary-title">${header}<dl class="functions">${place.vocabulary.map(
    (group) =>
      html`<div><dt>${group.name} <span class="subject-meta">${STRINGS.capabilities[group.capability] ?? group.capability}</span></dt><dd><ul class="references">${group.targets.map(
        (target) => html`<li>${targetText(target)}</li>`,
      )}</ul></dd></div>`,
  )}</dl></section>`;
}
