// One searchable selector for devices, entities and Labels (Issue #226, Slice 2; DL-169).
//
// The WAI-ARIA combobox pattern with a listbox popup, styled like Home Assistant's own
// pickers: a text field that filters as you type, options with Home Assistant's names
// and icons, arrow keys and Enter, Escape to close, and a tap to choose. It is plain
// markup: filtering happens in place (no re-render while typing), and choosing an option
// is reported to the panel, which owns the state. Pure helpers are exported for tests.

import { entityIcon } from "./entity-icon.js";
import { html, raw } from "./html.js";
import { MDI } from "./mdi.js";

// The icon Home Assistant shows for each domain, else the capability's, else a generic one.
const DOMAIN_ICONS = Object.freeze({
  light: "lightbulb",
  switch: "lightbulb",
  cover: "window-shutter",
  climate: "thermostat",
  media_player: "speaker",
  weather: "weather-partly-cloudy",
  calendar: "calendar",
  todo: "clipboard-list",
  assist_satellite: "microphone",
  remote: "remote",
  event: "rss",
});

// Readings have the icon Home Assistant gives that kind of sensor (its sensor and airQ icon
// definitions); formaldehyde, which has none there, has the one of the other gases.
const CAPABILITY_ICONS = Object.freeze({
  lighting: "lightbulb",
  covers: "window-shutter",
  climate: "thermostat",
  media: "speaker",
  temperature: "thermometer",
  humidity: "water-percent",
  dew_point: "water-percent",
  illuminance: "brightness-5",
  carbon_dioxide: "molecule-co2",
  carbon_monoxide: "molecule-co",
  voc: "molecule",
  formaldehyde: "molecule",
  ozone: "molecule",
  nitrogen_dioxide: "molecule",
  pm1: "molecule",
  pm25: "molecule",
  pm10: "molecule",
  noise: "ear-hearing",
  pressure: "gauge",
  leak: "water",
  vibration: "vibrate",
  occupancy: "home-outline",
  "binary_sensor.motion": "motion-sensor",
  airq_mold_index: "water-check",
  todo: "clipboard-list",
  weather: "weather-partly-cloudy",
  news: "rss",
  calendar: "calendar",
  voice_assistant: "microphone",
  remote: "remote",
  interface: "tablet",
});

export function iconName(option, capability = null) {
  if (option?.kind === "label") {
    return "label-outline";
  }
  return DOMAIN_ICONS[option?.domain] ?? CAPABILITY_ICONS[capability] ?? "devices";
}

export function mdiIcon(name, size = 24) {
  const path = MDI[name] ?? MDI.devices;
  return html`<svg class="mdi" viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true" focusable="false"><path fill="currentColor" d="${raw(path)}"></path></svg>`;
}

// A resource's icon in the Devices & Capabilities selectors (DL-177): Home Assistant's own
// entity icon through the isolated ha-state-icon adapter, with the bundled icon above as
// its fallback (devices, removed entities, and until Home Assistant can draw it).
export function resourceIcon(option, capability = null, size = 24) {
  return entityIcon(option, size, mdiIcon(iconName(option, capability), size));
}

// Case- and accent-insensitive, every word anywhere in the label or secondary text.
export function normalize(text) {
  return String(text ?? "")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLocaleLowerCase();
}

export function searchText(option) {
  return normalize(`${option.label ?? ""} ${option.secondary ?? ""} ${option.id ?? ""}`);
}

export function matches(option, query) {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  const text = searchText(option);
  return words.every((word) => text.includes(word));
}

export function filterOptions(options, query) {
  return options.filter((option) => matches(option, query));
}

// The option the arrow keys move to among the visible ones (wrapping), or null.
export function nextActive(visibleIds, current, key) {
  if (!visibleIds.length) {
    return null;
  }
  const at = visibleIds.indexOf(current);
  if (key === "ArrowDown") {
    return visibleIds[at < 0 ? 0 : (at + 1) % visibleIds.length];
  }
  if (key === "ArrowUp") {
    return visibleIds[at <= 0 ? visibleIds.length - 1 : at - 1];
  }
  if (key === "Home") {
    return visibleIds[0];
  }
  if (key === "End") {
    return visibleIds[visibleIds.length - 1];
  }
  return current;
}

// key: unique within the page, made of [a-z0-9:-]. options: { id, label, secondary?,
// domain?, kind? }. The panel listens for data-combo-* events and reports the choice.
//
// ``selected`` ({ id, label } or null) makes it a single-value selector: the field shows
// the selected name, focusing it lists every option, and leaving it without choosing
// restores the name. Without it, the field is an empty search that adds what is chosen.
//
// A resource picker (DL-172) adds what Home Assistant's own pickers show for a chosen
// resource: ``icon`` (its icon in place of the arrow at the start), ``context`` (its
// Device and Area under the name), and ``clear`` ({ label, action, group, row }: a gray X
// that clears it), with the drop-down arrow at the end opening the choices to replace it.
//
// ``resourceIcons`` (the Devices & Capabilities selectors only, DL-177) shows each entity's
// own Home Assistant icon (resourceIcon) for the options and, given ``iconOption`` (the
// selected resource), for the selected value; every other selector keeps bundled icons.
export function combobox({ key, label, placeholder, options, capability = null, empty, disabled = "", selected, icon = null, context = "", clear = null, resourceIcons = false, iconOption = null }) {
  const safe = key.replace(/[^a-z0-9-]/gi, "-");
  const listId = `combo-${safe}-list`;
  const single = selected !== undefined;
  const shown = selected ? selected.label : "";
  const picker = single && icon !== null;
  const input = html`<input type="text" role="combobox" autocomplete="off" spellcheck="false" aria-autocomplete="list" aria-expanded="false" aria-controls="${listId}" aria-label="${label}" placeholder="${placeholder}" data-combo-input="${key}"${single ? html` value="${shown}"` : ""} ${disabled}>`;
  const optionIcon = (option) => (resourceIcons ? resourceIcon(option, capability, 24) : mdiIcon(iconName(option, capability), 24));
  const fieldIcon = resourceIcons && iconOption ? resourceIcon(iconOption, capability, 24) : mdiIcon(icon, 24);
  const field = picker
    ? html`<span class="combo-field picker-field">${fieldIcon}<span class="picker-text">${input}${context ? html`<span class="picker-context">${context}</span>` : ""}</span>${clear ? html`<button type="button" class="icon-button picker-clear" data-action="${clear.action}" data-group="${clear.group}" data-index="${clear.row}" aria-label="${clear.label}" ${disabled}>${mdiIcon("close", 20)}</button>` : ""}<button type="button" class="icon-button picker-open" data-action="open-combo" data-combo-key="${key}" tabindex="-1" aria-label="${label}" ${disabled}>${mdiIcon("menu-down", 24)}</button></span>`
    : html`<span class="combo-field">${mdiIcon(single ? "menu-down" : "magnify", 20)}${input}</span>`;
  return html`<div class="combo${single ? " combo-single" : ""}${picker ? " combo-picker" : ""}" data-combo="${key}"${single ? html` data-selected-label="${shown}"` : ""}>
${field}
<ul class="combo-list" role="listbox" id="${listId}" aria-label="${label}" hidden>${options.map(
    (option, index) =>
      html`<li role="option" id="combo-${safe}-${index}" aria-selected="${single && selected && selected.id === option.id ? "true" : "false"}" data-combo-option="${key}" data-value="${option.id}" data-search="${searchText(option)}">${optionIcon(option)}<span class="combo-text"><span class="combo-label">${option.label}</span>${option.secondary ? html`<span class="combo-secondary">${option.secondary}</span>` : ""}</span></li>`,
  )}<li class="combo-empty" role="presentation" hidden>${empty}</li></ul>
</div>`;
}
