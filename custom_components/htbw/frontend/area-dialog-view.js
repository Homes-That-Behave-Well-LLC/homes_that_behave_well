// Markup for the Create/Update Area modal (Issue #226, DL-173): pure functions from the
// modal's state to escaped markup. Laid out as Home Assistant's own Area dialog: title and
// close button, the picture, then Name, Icon, Floor, Labels and Aliases, and a footer with
// Cancel and the primary action. Controls are plain HTML styled to Home Assistant's
// Design System (DL-172): its ha-* elements are not a supported API for custom panels.

import { NATIVE_ICON_STYLE, iconIdentifier, iconPath, nativeIcon, svg } from "./area-icon.js";
import { AREA_ICONS } from "./area-icons.js";
import {
  LABEL_COLORS,
  areaFormProblem,
  areaSaveReady,
  filterIcons,
  filterLabels,
  floorOptions,
  labelColor,
  labelFormProblem,
  mdiName,
  safePictureUrl,
} from "./area-form.js";
import { html } from "./html.js";
import { MDI } from "./mdi.js";
import { STRINGS } from "./strings.js";

const S = STRINGS.areaDialog;
export { iconPath, svg };

// An existing native Label or Floor icon (DL-176), else the given bundled icon.
function iconOrFallback(icon, fallback, size = 24) {
  const generic = svg(MDI[fallback] ?? MDI.devices, size);
  return nativeIcon(icon, size, generic) || generic;
}

// The Floor's own icon; without one, Home Assistant's default follows its level.
export function floorIcon(floor) {
  if (iconIdentifier(floor?.icon)) {
    return floor.icon;
  }
  const level = floor?.level;
  return Number.isInteger(level) && level >= 0 && level <= 3 ? `mdi:home-floor-${level}` : "mdi:floor-plan";
}

function swatch(color) {
  const css = labelColor(color);
  return css ? html`<span class="swatch" style="background:${css}"></span>` : "";
}

function problemText(problem) {
  return problem ? (S.problems[problem] ?? null) : null;
}

function errorBox(error) {
  if (!error) {
    return "";
  }
  const text = S.errors[error.key] ?? S.errors.failed;
  return html`<div class="alert" role="alert">${text}${error.detail ? html`<span class="alert-detail">${error.detail}</span>` : ""}</div>`;
}

// --- Searchable pickers ---------------------------------------------------------------
// Each is a WAI-ARIA combobox with a listbox popup. The element fills the list as the
// household types (iconOptions, floorOptionsMarkup, labelOptionsMarkup), so the field
// keeps focus and its caret.

export function iconOptions(query, key = "icon") {
  const icons = filterIcons(AREA_ICONS, query);
  if (!icons.length) {
    return html`<li class="list-empty" role="presentation">${S.iconNone}</li>`;
  }
  return icons.map(
    (icon, index) =>
      html`<li role="option" id="${key}-opt-${index}" data-option="mdi:${icon.name}" aria-selected="false">${svg(icon.path)}<span class="option-text">${icon.name.replace(/-/g, " ")}<span class="option-secondary">mdi:${icon.name}</span></span></li>`,
  );
}

export function floorOptionsMarkup(floors, selected) {
  const none = html`<li role="option" id="floor-opt-none" data-option="" aria-selected="${selected ? "false" : "true"}">${svg(MDI.close, 24, " quiet")}<span class="option-text">${S.noFloor}</span></li>`;
  return [
    none,
    ...floorOptions(floors).map(
      (floor, index) =>
        html`<li role="option" id="floor-opt-${index}" data-option="${floor.floor_id}" aria-selected="${floor.floor_id === selected ? "true" : "false"}">${iconOrFallback(floorIcon(floor), "label-outline")}<span class="option-text">${floor.name}</span></li>`,
    ),
  ];
}

// Matching Labels not yet chosen, then Home Assistant's "Add new label…" at the bottom.
export function labelOptionsMarkup(labels, chosen, query) {
  const matches = filterLabels(labels, chosen, query);
  return [
    ...matches.map(
      (label, index) =>
        html`<li role="option" id="label-opt-${index}" data-option="${label.label_id}" aria-selected="false">${iconOrFallback(label.icon, "label-outline")}<span class="option-text">${label.name}${label.description ? html`<span class="option-secondary">${label.description}</span>` : ""}</span>${swatch(label.color)}</li>`,
    ),
    matches.length ? "" : html`<li class="list-empty" role="presentation">${S.labelNone}</li>`,
    html`<li role="option" id="label-opt-add" class="add-option" data-option="__add__" aria-selected="false">${svg(MDI.plus)}<span class="option-text">${S.addLabel}</span></li>`,
  ];
}

function picker({ key, label, value = "", placeholder, leading, trailing = "", disabled }) {
  return html`<div class="picker" data-picker="${key}">
<label class="field-label" for="${key}-input">${label}</label>
<span class="field-shell">${leading}<input id="${key}-input" type="text" role="combobox" autocomplete="off" spellcheck="false" aria-autocomplete="list" aria-expanded="false" aria-controls="${key}-list" placeholder="${placeholder}" data-search="${key}" data-shown="${value}" value="${value}" ${disabled}>${trailing}<button type="button" class="icon-button" data-dlg="open-list" data-key="${key}" tabindex="-1" aria-label="${label}" ${disabled}>${svg(MDI["menu-down"])}</button></span>
<ul class="list" role="listbox" id="${key}-list" aria-label="${label}" hidden></ul>
</div>`;
}

// The Area's icon field shows its current native icon (DL-176), whatever it is; the
// suggestions below it come from the curated catalog. A new Label's icon is chosen from
// the suggestions only, so it is drawn from the catalog.
function iconPicker(key, icon, label, disabled) {
  const search = svg(MDI.magnify, 24, " quiet");
  const identifier = iconIdentifier(icon);
  const shown = icon ? (identifier ? (mdiName(identifier) ?? identifier) : S.iconOther(icon)) : "";
  const known = iconPath(icon);
  let leading = search;
  if (key === "icon" && identifier) {
    leading = nativeIcon(identifier, 24, search);
  } else if (known) {
    leading = svg(known);
  }
  const clear = icon
    ? html`<button type="button" class="icon-button" data-dlg="clear-icon" data-key="${key}" aria-label="${S.iconClear}" ${disabled}>${svg(MDI.close, 20)}</button>`
    : "";
  return picker({ key, label, value: shown, placeholder: S.iconSearch, leading, trailing: clear, disabled });
}

function floorPicker(form, floors, disabled) {
  const floor = (floors ?? []).find((f) => f.floor_id === form.floor_id);
  return picker({
    key: "floor",
    label: S.floor,
    value: floor ? floor.name : S.noFloor,
    placeholder: S.noFloor,
    leading: iconOrFallback(floor ? floorIcon(floor) : null, "close"),
    disabled,
  });
}

function labelChips(form, labels, disabled) {
  const chosen = (form.labels ?? []).map((id) => labels.find((l) => l.label_id === id) ?? { label_id: id, name: id });
  if (!chosen.length) {
    return "";
  }
  return html`<ul class="chips" aria-label="${S.labels}">${chosen.map((label) => {
    const color = labelColor(label.color);
    return html`<li class="chip"${color ? html` style="--chip-color:${color}"` : ""}>${iconOrFallback(label.icon, "label-outline", 18)}<span>${label.name}</span><button type="button" class="chip-x" data-dlg="remove-label" data-label="${label.label_id}" aria-label="${S.labelRemove(label.name)}" ${disabled}>${svg(MDI.close, 16)}</button></li>`;
  })}</ul>`;
}

function pictureBlock(state, disabled) {
  const url = safePictureUrl(state.form.picture);
  const uploading = state.pending === "picture";
  const busy = uploading ? html` aria-busy="true"` : "";
  const fileInput = html`<input type="file" class="visually-hidden" accept="image/png,image/jpeg,image/gif" data-picture-file tabindex="-1" aria-hidden="true">`;
  const problem = problemText(state.pictureProblem);
  const feedback = html`<p class="field-hint" id="picture-hint">${problem ? html`<span class="field-error">${problem}</span>` : S.pictureHint}</p>`;
  if (url) {
    return html`<div class="picture">${fileInput}<img src="${url}" alt="${S.pictureAlt(state.form.name || S.picture)}">
<div class="picture-actions"><button type="button" class="button filled" data-dlg="pick-picture" aria-describedby="picture-hint" ${disabled}${busy}>${uploading ? S.pictureUploading : S.pictureReplace}</button><button type="button" class="button plain danger" data-dlg="clear-picture" ${disabled}>${S.pictureClear}</button></div>${feedback}</div>`;
  }
  return html`<div class="picture empty">${fileInput}<button type="button" class="upload" data-dlg="pick-picture" aria-describedby="picture-hint" ${disabled}${busy}>${svg(MDI["image-plus"], 40)}<span>${uploading ? S.pictureUploading : S.pictureUpload}</span></button>${feedback}</div>`;
}

function aliasEditor(form, disabled) {
  const aliases = form.aliases ?? [];
  return html`<details class="aliases"${aliases.length ? html` open` : ""}><summary><span class="summary-title">${S.aliases}</span><span class="field-hint">${S.aliasesHint}</span></summary>
<ul class="alias-list">${aliases.map(
    (alias, index) =>
      html`<li><input type="text" class="text-input" data-alias="${index}" value="${alias}" aria-label="${S.alias(index + 1)}" ${disabled}><button type="button" class="icon-button" data-dlg="remove-alias" data-index="${index}" aria-label="${S.aliasRemove(index + 1)}" ${disabled}>${svg(MDI.close, 20)}</button></li>`,
  )}</ul>
<button type="button" class="button plain" data-dlg="add-alias" ${disabled}>${svg(MDI.plus, 18)}<span>${S.addAlias}</span></button></details>`;
}

function header(title, { back = false } = {}) {
  const backButton = back
    ? html`<button type="button" class="icon-button" data-dlg="label-back" aria-label="${S.labelBack}">${svg(MDI["arrow-left"])}</button>`
    : "";
  return html`<header class="dialog-header">${backButton}<h2 id="dialog-title" class="dialog-title">${title}</h2><button type="button" class="icon-button" data-dlg="close" aria-label="${S.close}">${svg(MDI.close)}</button></header>`;
}

// The Area view. state: { mode, areaId, entry, form, registries, status, pending, error,
// touched, pictureProblem }.
export function renderAreaView(state) {
  const title = state.mode === "create" ? S.createTitle : S.updateTitle;
  if (state.status !== "ready") {
    const body = state.status === "error"
      ? html`<div class="alert" role="alert">${state.notFound ? S.notFound : S.loadFailed}</div>`
      : html`<p class="field-hint" role="status">${S.loading}</p>`;
    return html`${header(title)}<div class="dialog-content">${body}</div><footer class="dialog-footer"><button type="button" class="button plain" data-dlg="close">${S.cancel}</button></footer>`;
  }
  const { form, registries } = state;
  const disabled = state.pending ? html`disabled` : "";
  const problem = areaFormProblem(form, { ...registries, areaId: state.areaId });
  const nameProblem = state.touched && (problem === "name_required" || problem === "name_duplicate") ? problem : null;
  const otherProblem = problem && problem !== "name_required" && problem !== "name_duplicate" ? problem : null;
  const ready = areaSaveReady(state.mode, state.entry, form, { ...registries, areaId: state.areaId });
  const saving = state.pending === "save";
  const primary = state.mode === "create" ? (saving ? S.creating : S.create) : saving ? S.saving : S.save;
  return html`${header(title)}
<form class="dialog-content" data-area-form novalidate>
${errorBox(state.error)}
${state.mode === "update" ? html`<p class="area-id"><span class="field-hint">${S.areaId}</span> <code data-area-id>${state.areaId}</code></p>` : ""}
${pictureBlock(state, disabled)}
<div class="field"><label class="field-label" for="area-name">${S.name}</label><input id="area-name" class="text-input" type="text" data-field="name" value="${form.name}" required autocomplete="off" aria-required="true"${nameProblem ? html` aria-invalid="true"` : ""} aria-describedby="area-name-problem" ${disabled}><p class="field-error" id="area-name-problem" aria-live="polite">${problemText(nameProblem) ?? ""}</p></div>
${iconPicker("icon", form.icon, S.icon, disabled)}
${floorPicker(form, registries.floors, disabled)}
<div class="field labels">${picker({ key: "label", label: S.labels, placeholder: S.labelSearch, leading: svg(MDI["label-outline"], 24, " quiet"), disabled })}${labelChips(form, registries.labels, disabled)}</div>
${otherProblem ? html`<p class="field-error" role="alert">${problemText(otherProblem)}</p>` : ""}
${aliasEditor(form, disabled)}
</form>
<footer class="dialog-footer"><button type="button" class="button plain" data-dlg="close" ${saving ? html`disabled` : ""}>${S.cancel}</button><button type="button" class="button accent" data-dlg="submit" ${ready && !state.pending ? "" : html`disabled`}${saving ? html` aria-busy="true"` : ""}>${primary}</button></footer>`;
}

// The new Label view, inside the same modal: Home Assistant's Label fields (name, icon,
// color, description). Back returns to the Area with every pending edit kept.
export function renderLabelView(state) {
  const form = state.labelForm;
  const disabled = state.pending ? html`disabled` : "";
  const problem = labelFormProblem(form, state.registries.labels);
  const shown = state.labelTouched && problem ? problem : null;
  const saving = state.pending === "label";
  return html`${header(S.labelTitle, { back: true })}
<form class="dialog-content" data-label-form novalidate>
${errorBox(state.error)}
<div class="field"><label class="field-label" for="label-name">${S.labelName}</label><input id="label-name" class="text-input" type="text" data-label-field="name" value="${form.name}" required aria-required="true"${shown ? html` aria-invalid="true"` : ""} aria-describedby="label-name-problem" ${disabled}><p class="field-error" id="label-name-problem" aria-live="polite">${problemText(shown) ?? ""}</p></div>
${iconPicker("label-icon", form.icon, S.labelIcon, disabled)}
<div class="field"><label class="field-label" for="label-color">${S.labelColor}</label><span class="select-shell">${swatch(form.color)}<select id="label-color" class="text-input" data-label-field="color" ${disabled}><option value=""${form.color ? "" : html` selected`}>${S.labelNoColor}</option>${LABEL_COLORS.map((color) => html`<option value="${color}"${form.color === color ? html` selected` : ""}>${color.replace(/-/g, " ")}</option>`)}</select></span></div>
<div class="field"><label class="field-label" for="label-description">${S.labelDescription}</label><input id="label-description" class="text-input" type="text" data-label-field="description" value="${form.description}" ${disabled}></div>
</form>
<footer class="dialog-footer"><button type="button" class="button plain" data-dlg="label-back" ${saving ? html`disabled` : ""}>${S.labelBack}</button><button type="button" class="button accent" data-dlg="label-submit" ${problem || state.pending ? html`disabled` : ""}${saving ? html` aria-busy="true"` : ""}>${saving ? S.creating : S.labelCreate}</button></footer>`;
}

// Home Assistant's dialog look: its surface, radius, spacing, type scale and tokens, with
// the long-standing theme variables as fallbacks so light, dark and custom themes apply.
// Full screen on narrow screens, as Home Assistant's dialogs are.
export const DIALOG_STYLE = `
:host { display: contents; }
dialog {
  box-sizing: border-box; width: min(560px, calc(100vw - 32px)); max-height: calc(100vh - 32px);
  padding: 0; border: none; border-radius: var(--ha-dialog-border-radius, var(--ha-border-radius-3xl, 24px));
  color: var(--primary-text-color); background: var(--ha-dialog-surface-background, var(--card-background-color, var(--primary-background-color, #fff)));
  box-shadow: var(--ha-box-shadow-l, 0 8px 32px rgba(0, 0, 0, 0.3));
  font-family: var(--ha-font-family-body, Roboto, Noto, sans-serif);
  overflow: hidden;
}
dialog[open] { display: flex; flex-direction: column; }
dialog::backdrop { background: var(--ha-dialog-scrim-color, rgba(0, 0, 0, 0.32)); }
.dialog-header { display: flex; align-items: center; gap: 4px; padding: 16px 12px 8px 24px; }
.dialog-header > .icon-button:first-child { margin-left: -12px; }
.dialog-title { flex: 1; margin: 0; font-size: var(--ha-font-size-2xl, 24px); font-weight: var(--ha-font-weight-normal, 400); line-height: 1.33; overflow-wrap: anywhere; }
.dialog-content { flex: 1 1 auto; overflow-y: auto; overflow-x: hidden; padding: 8px 24px 16px; display: flex; flex-direction: column; gap: 16px; }
.dialog-footer { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; padding: 12px 24px 24px; }
.field, .picker { display: flex; flex-direction: column; gap: 4px; position: relative; min-width: 0; }
.field-label { font-size: 12px; font-weight: 500; color: var(--secondary-text-color); }
.text-input, .field-shell {
  box-sizing: border-box; min-height: 56px; width: 100%; font: inherit; font-size: 16px;
  color: var(--primary-text-color); background: var(--input-fill-color, var(--secondary-background-color));
  border: none; border-bottom: 1px solid var(--input-idle-line-color, var(--secondary-text-color));
  border-radius: var(--ha-border-radius-sm, 4px) var(--ha-border-radius-sm, 4px) 0 0;
}
.text-input { padding: 0 16px; }
select.text-input { padding: 0 12px; appearance: auto; }
.field-shell { display: flex; align-items: center; gap: 12px; padding: 0 4px 0 16px; }
.field-shell input { flex: 1 1 auto; min-width: 0; height: 54px; border: 0; outline: 0; padding: 0; font: inherit; color: inherit; background: transparent; }
.text-input:focus, .field-shell:focus-within { outline: none; border-bottom: 2px solid var(--primary-color); }
.text-input[aria-invalid="true"] { border-bottom: 2px solid var(--error-color, #db4437); }
.field-hint { margin: 0; font-size: 12px; color: var(--secondary-text-color); }
.field-error { margin: 0; min-height: 0; font-size: 12px; color: var(--error-color, #db4437); }
.field-error:empty { display: none; }
.select-shell { display: flex; align-items: center; gap: 8px; }
.area-id { margin: 0; display: flex; gap: 8px; align-items: baseline; }
.area-id code { font-size: 14px; overflow-wrap: anywhere; }
.alert {
  display: flex; flex-direction: column; gap: 4px; padding: 12px 16px; border-radius: var(--ha-border-radius-md, 8px);
  color: var(--primary-text-color); background: var(--ha-color-fill-danger-quiet-resting, rgba(219, 68, 55, 0.12));
  border-left: 4px solid var(--error-color, #db4437);
}
.alert-detail { font-size: 14px; color: var(--secondary-text-color); overflow-wrap: anywhere; }
.list {
  position: absolute; z-index: 2; top: 100%; left: 0; right: 0; max-height: 264px; overflow-y: auto; margin: 4px 0 0; padding: 4px 0;
  list-style: none; border-radius: var(--ha-border-radius-md, 8px);
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); box-shadow: var(--ha-box-shadow-m, 0 4px 12px rgba(0, 0, 0, 0.25));
}
.list [role="option"] { display: flex; align-items: center; gap: 16px; min-height: 48px; padding: 4px 16px; cursor: pointer; }
.list [role="option"]:hover, .list [role="option"].active { background: var(--secondary-background-color); }
.list [role="option"].active { outline: 2px solid var(--ha-color-focus, var(--primary-color)); outline-offset: -2px; }
.list .add-option { border-top: 1px solid var(--divider-color); color: var(--primary-color); }
.list-empty { padding: 8px 16px; font-size: 14px; color: var(--secondary-text-color); }
.option-text { display: flex; flex-direction: column; flex: 1; min-width: 0; overflow-wrap: anywhere; }
.option-secondary { font-size: 12px; color: var(--secondary-text-color); }
.mdi, .native-icon { flex: none; color: var(--state-icon-color, var(--secondary-text-color)); }
.mdi.quiet { opacity: 0.7; }
.swatch { flex: none; width: 16px; height: 16px; border-radius: 50%; border: 1px solid var(--divider-color); }
.chips { list-style: none; display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 0; padding: 0; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; min-height: 32px; padding: 0 2px 0 8px; font-size: 14px;
  border-radius: var(--ha-border-radius-md, 8px); border: 1px solid var(--chip-color, var(--divider-color));
  background: color-mix(in srgb, var(--chip-color, transparent) 18%, transparent);
}
.chip .mdi, .chip .native-icon { color: var(--chip-color, var(--secondary-text-color)); }
.chip-x { display: grid; place-items: center; width: 28px; height: 28px; padding: 0; border: 0; border-radius: 50%; background: none; color: var(--secondary-text-color); cursor: pointer; }
.chip-x:hover, .chip-x:focus-visible { background: var(--divider-color); color: var(--primary-text-color); }
.picture { display: flex; flex-direction: column; gap: 8px; }
.picture img { display: block; width: 100%; max-height: 240px; object-fit: cover; border-radius: var(--ha-border-radius-lg, 12px); }
.picture-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.upload {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; min-height: 120px; width: 100%;
  font: inherit; font-weight: 500; cursor: pointer; color: var(--primary-color);
  background: var(--secondary-background-color); border: 1px dashed var(--divider-color);
  border-radius: var(--ha-border-radius-lg, 12px);
}
.upload .mdi { color: inherit; }
.aliases summary { display: flex; flex-direction: column; gap: 2px; min-height: 48px; justify-content: center; cursor: pointer; }
.summary-title { font-weight: 500; }
.alias-list { list-style: none; margin: 8px 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.alias-list li { display: flex; align-items: center; gap: 4px; }
.button {
  display: inline-flex; align-items: center; justify-content: center; gap: 4px; box-sizing: border-box;
  min-height: 40px; padding: 0 16px; border: 1px solid transparent; border-radius: var(--ha-border-radius-pill, 9999px);
  font: inherit; font-size: 14px; font-weight: 500; line-height: 1; cursor: pointer;
}
.button .mdi { color: inherit; }
.button.accent { color: var(--ha-color-on-primary-loud, var(--text-primary-color, #fff)); background: var(--ha-color-fill-primary-loud-resting, var(--primary-color)); }
.button.accent:hover:not(:disabled) { background: var(--ha-color-fill-primary-loud-hover, var(--dark-primary-color, var(--primary-color))); }
.button.filled { color: var(--ha-color-on-primary-normal, var(--primary-color)); background: var(--ha-color-fill-primary-normal-resting, rgba(var(--rgb-primary-color, 3, 169, 244), 0.15)); }
.button.plain { background: none; color: var(--ha-color-on-primary-quiet, var(--primary-color)); }
.button.plain:hover:not(:disabled) { background: var(--ha-color-fill-primary-quiet-hover, rgba(var(--rgb-primary-color, 3, 169, 244), 0.08)); }
.button.plain.danger { color: var(--ha-color-on-danger-quiet, var(--error-color, #db4437)); }
.button:disabled { cursor: default; color: var(--ha-color-on-disabled-loud, var(--disabled-text-color, #8c8c8c)); background: var(--ha-color-fill-disabled-loud-resting, var(--disabled-color, rgba(128, 128, 128, 0.2))); }
.button.plain:disabled { background: none; }
.icon-button { display: inline-grid; place-items: center; flex: none; width: 40px; height: 40px; padding: 0; border: 0; border-radius: 50%; color: var(--secondary-text-color); background: none; cursor: pointer; }
.icon-button .mdi { color: inherit; }
.icon-button:hover:not(:disabled) { background: var(--ha-color-fill-neutral-quiet-hover, var(--secondary-background-color)); color: var(--primary-text-color); }
button:focus-visible, summary:focus-visible, .upload:focus-visible { outline: 2px solid var(--ha-color-focus, var(--primary-color)); outline-offset: 2px; }
.visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
@media (max-width: 450px), (max-height: 500px) {
  dialog { margin: 0; inset: 0; width: 100%; max-width: 100%; height: 100%; max-height: 100%; border-radius: 0; }
}
${NATIVE_ICON_STYLE}
`;
