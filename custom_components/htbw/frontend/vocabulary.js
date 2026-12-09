// Household vocabulary in the Places workspace (Issue #226, Slice 2; DL-163).
//
// "What do you call it?" comes from the household; which devices and entities can
// answer to it comes from Home Assistant, through the capability lists the backend
// builds. Pure functions from state to escaped markup, plus draft helpers.

import { html } from "./html.js";
import { STRINGS } from "./strings.js";

// --- Draft helpers (pure; drafts are never mutated) ----------------------------------

export function startGroups(place) {
  return (place.vocabulary ?? []).map((group) => ({
    name: group.name,
    capability: group.capability,
    targets: group.targets.map((target) => target.id),
  }));
}

export function startNames(place) {
  return { ...(place.function_names ?? {}) };
}

export function addGroup(groups) {
  return [...groups, { name: "", capability: "", targets: [] }];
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

// A new capability clears the group's devices: they were chosen for the old one.
export function setGroupCapability(groups, index, capability) {
  const group = groups[Number(index)];
  if (!group || group.capability === capability) {
    return groups;
  }
  return update(groups, index, () => ({ capability, targets: [] }));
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

export function vocabularyPayload(groups) {
  return groups.map((group) => ({
    name: group.name.trim(),
    capability: group.capability,
    entity_ids: [...group.targets],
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

// The choices for one selector: the capability's devices and entities, this Place's by
// default and every Area's with Show all; a row's own value is always offered.
export function groupOptions(place, groups, index, row, showAll) {
  const group = groups[Number(index)];
  if (!group || !group.capability) {
    return [];
  }
  const own = row === "new" ? null : group.targets[Number(row)];
  const options = (place.capabilities?.[group.capability] ?? []).filter(
    (option) => option.id === own || (!group.targets.includes(option.id) && (showAll || option.in_area)),
  );
  if (own && !options.some((option) => option.id === own)) {
    options.unshift(targetInfo(place, own));
  }
  return options;
}

// --- Rendering -----------------------------------------------------------------------

export function targetText(info) {
  if (!info.exists) {
    return `${info.label} (${STRINGS.places.missingTag})`;
  }
  return info.available === false ? `${info.label} (${STRINGS.places.unavailableTag})` : info.label;
}

export function showAllBox(key, checked, disabled) {
  return html`<label class="show-all"><input type="checkbox" data-show-all="${key}" ${checked ? html`checked` : ""} ${disabled}> ${STRINGS.places.showAll}</label>`;
}

function targetSelect(place, groups, index, row, showAll, disabled, label) {
  const options = groupOptions(place, groups, index, row, showAll);
  const value = row === "new" ? "" : groups[index].targets[row];
  const placeholder = row === "new" ? html`<option value="">${STRINGS.places.addAnother}</option>` : "";
  return html`<select data-group-target="${index}" data-index="${row}" aria-label="${label}" ${disabled}>${placeholder}${options.map(
    (option) =>
      html`<option value="${option.id}" ${option.id === value ? html`selected` : ""}>${targetText(option)}</option>`,
  )}</select>`;
}

function groupEditor(place, groups, index, form, disabled) {
  const group = groups[index];
  const title = group.name.trim() || STRINGS.places.newGroup;
  const key = `group:${index}`;
  const showAll = Boolean(form.showAll?.[key]);
  const capabilities = place.capability_ids ?? Object.keys(place.capabilities ?? {});
  const rows = group.targets.map(
    (_, row) =>
      html`<div class="pick-row">${targetSelect(place, groups, index, row, false, disabled, STRINGS.places.targetLabel(title, row + 1))}<button type="button" class="secondary" data-action="remove-group-target" data-group="${index}" data-index="${row}" aria-label="${STRINGS.places.removeLabel(title, "item", row + 1)}" ${disabled}>${STRINGS.places.remove}</button></div>`,
  );
  let adder;
  if (!group.capability) {
    adder = html`<p class="subject-meta">${STRINGS.places.chooseCapabilityFirst}</p>`;
  } else if (!(place.capabilities?.[group.capability] ?? []).length) {
    adder = html`<p class="subject-meta">${STRINGS.places.noSource}</p>`;
  } else if (groupOptions(place, groups, index, "new", showAll).length) {
    adder = html`<div class="pick-row">${targetSelect(place, groups, index, "new", showAll, disabled, STRINGS.places.addTargetLabel(title))}${showAllBox(key, showAll, disabled)}</div>`;
  } else {
    adder = html`<div class="pick-row"><p class="subject-meta">${showAll ? STRINGS.places.noMoreSources : group.targets.length ? STRINGS.places.noMoreHere : STRINGS.places.noneHere}</p>${showAll ? "" : showAllBox(key, showAll, disabled)}</div>`;
  }
  return html`<fieldset class="group"><legend>${title}</legend>
<div class="field-row"><label for="group-name-${index}">${STRINGS.places.whatCalled}</label><input id="group-name-${index}" type="text" autocomplete="off" data-group-name="${index}" value="${group.name}" ${disabled}></div>
<div class="field-row"><label for="group-capability-${index}">${STRINGS.places.capability}</label><select id="group-capability-${index}" data-group-capability="${index}" ${disabled}><option value="">${STRINGS.places.chooseCapability}</option>${capabilities.map(
    (capability) =>
      html`<option value="${capability}" ${capability === group.capability ? html`selected` : ""}>${STRINGS.capabilities[capability] ?? capability}</option>`,
  )}</select></div>
<p class="field-kind">${STRINGS.places.assigned}</p>
${rows}${adder}
<p><button type="button" class="secondary" data-action="remove-group" data-group="${index}" aria-label="${STRINGS.places.removeGroupLabel(title)}" ${disabled}>${STRINGS.places.removeGroup}</button></p>
</fieldset>`;
}

export function renderVocabularyEditor(place, form, groups, disabled) {
  return html`<section class="vocabulary" aria-labelledby="vocabulary-title"><h2 id="vocabulary-title">${STRINGS.places.vocabularyTitle}</h2>
<p class="notice">${STRINGS.places.vocabularyIntro}</p>
${groups.map((_, index) => groupEditor(place, groups, index, form, disabled))}
<p><button type="button" class="secondary" data-action="add-group" ${disabled}>${STRINGS.places.addGroup}</button></p>
<p class="subject-meta">${STRINGS.places.notChoosable}</p></section>`;
}

// Read-only: administrators see each name, capability and its devices; everyone else
// sees only the commissioning counts (Owner decision O3: minimized results).
export function renderVocabularyView(place, isAdmin) {
  const header = html`<h2 id="vocabulary-title">${STRINGS.places.vocabularyTitle}</h2>`;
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
