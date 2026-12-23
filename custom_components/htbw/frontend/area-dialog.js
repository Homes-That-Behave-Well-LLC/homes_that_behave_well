// The Create/Update Area modal (Issue #226, DL-173): one element for both modes, opened
// by Add Place and by the pencil beside a Place's name.
//
// It runs inside BehavesWell Core and never navigates. It reads Home Assistant's Area,
// Floor and Label registries, and writes only through Home Assistant's own
// administrator-only commands, using the household's own session (DL-149 Tier 1):
//   config/area_registry/create and /update; config/label_registry/create;
//   POST /api/image/upload (Home Assistant's image upload) for a picture.
// Success is reported only after Home Assistant confirms. On any failure the modal stays
// open with every pending value kept and says why.
//
// A native <dialog> shown with showModal() supplies the modal behaviour: the rest of the
// page is inert, focus stays inside, and Escape asks to close. The element keeps its own
// state and is never redrawn by the panel, so a Places refresh behind it loses nothing.

import {
  createArea,
  createLabel,
  listAreaRegistry,
  listFloorRegistry,
  listLabelRegistry,
  updateArea,
  uploadPicture,
} from "./api.js";
import {
  areaChanges,
  areaFormFrom,
  areaFormProblem,
  areaSaveReady,
  createPayload,
  describeAreaError,
  emptyAreaForm,
  emptyLabelForm,
  labelFormProblem,
  labelPayload,
  pictureProblem,
  pictureUrl,
} from "./area-form.js";
import {
  DIALOG_STYLE,
  floorOptionsMarkup,
  iconOptions,
  labelOptionsMarkup,
  renderAreaView,
  renderLabelView,
} from "./area-dialog-view.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";
import { UnsavedChangesGuard, domDialog } from "./unsaved-changes.js";

export const AREA_DIALOG_TAG = "htbw-area-dialog";
const ADD_LABEL = "__add__";

function newState() {
  return {
    open: false,
    view: "area",
    mode: "create",
    areaId: null,
    entry: null,
    form: emptyAreaForm(),
    registries: { areas: [], floors: [], labels: [] },
    status: "loading",
    pending: null,
    error: null,
    touched: false,
    pictureProblem: null,
    labelForm: emptyLabelForm(),
    labelTouched: false,
  };
}

export class HtbwAreaDialog extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = newState();
    this._hass = null;
    this._dialog = null;
    this._token = 0;
    // Unsaved Changes Protection (CAP-115, DL-223): this modal is one explicit-save
    // surface of the shared mechanism. The panel hands in its guard (leaveGuard); alone,
    // the modal uses a guard of its own with the same dialog.
    this.leaveGuard = null;
    this._ownGuard = null;
    this.leaveSource = {
      isDirty: () => this.dirty(),
      save: () => this.save(),
      discard: () => this._close("cancel"),
      afterFailure: () => this._focusProblem(),
    };
    const root = this.shadowRoot;
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("input", (event) => this._onInput(event));
    root.addEventListener("change", (event) => this._onChange(event));
    root.addEventListener("keydown", (event) => this._onKeydown(event));
    root.addEventListener("focusin", (event) => this._onFocusIn(event));
    root.addEventListener("focusout", (event) => this._onFocusOut(event));
    root.addEventListener("submit", (event) => {
      event.preventDefault();
      if (this._state.view === "label") {
        this._submitLabel();
      } else {
        this._submit();
      }
    });
    // Keep focus in a search field while an option is pressed (mouse and touch).
    root.addEventListener("pointerdown", (event) => {
      if (event.target instanceof Element && event.target.closest('[role="option"]')) {
        event.preventDefault();
      }
    });
  }

  get state() {
    return this._state;
  }

  // mode "create", or "update" with the native area_id. Reads the registries afresh, so
  // the form always starts from Home Assistant's current values.
  async open({ hass, mode, areaId = null }) {
    this._hass = hass;
    const token = ++this._token;
    this._state = { ...newState(), open: true, mode, areaId };
    this._mount();
    this._render();
    this._showModal();
    let registries;
    try {
      const [areas, floors, labels] = await Promise.all([
        listAreaRegistry(hass),
        listFloorRegistry(hass),
        listLabelRegistry(hass),
      ]);
      registries = { areas, floors, labels };
    } catch {
      if (token === this._token) {
        this._state = { ...this._state, status: "error" };
        this._render();
      }
      return;
    }
    if (token !== this._token) {
      return;
    }
    const entry = mode === "update" ? registries.areas.find((area) => area.area_id === areaId) : null;
    if (mode === "update" && !entry) {
      this._state = { ...this._state, status: "error", notFound: true, registries };
      this._render();
      return;
    }
    this._state = {
      ...this._state,
      status: "ready",
      registries,
      entry,
      form: entry ? areaFormFrom(entry) : emptyAreaForm(),
    };
    this._render({ focus: "#area-name" });
  }

  // Whether closing now would discard something the household entered.
  dirty() {
    const state = this._state;
    if (!state.open || state.status !== "ready") {
      return false;
    }
    const label = state.view === "label" && labelPayload(state.labelForm).name !== "";
    if (state.mode === "create") {
      return label || JSON.stringify(createPayload(state.form)) !== JSON.stringify({ name: "" });
    }
    return label || Object.keys(areaChanges(state.entry, state.form)).length > 0;
  }

  // Cancel, the close button and Escape. With nothing entered the modal closes at once
  // (true). Otherwise the shared "Unsaved changes" dialog asks (false: the modal stays
  // until the household chooses): Save and leave runs this modal's own Create or Save and
  // closes only after Home Assistant confirms; Discard changes closes without writing;
  // Keep editing returns to the field that had focus. Nothing is written by closing.
  requestClose() {
    if (this._state.pending === "save" || this._state.pending === "label") {
      return false;
    }
    this._readFields();
    if (!this.dirty()) {
      this._close("cancel");
      return true;
    }
    const guard =
      this.leaveGuard ?? (this._ownGuard ??= new UnsavedChangesGuard({ dialog: domDialog(this.shadowRoot), win: null }));
    guard.leave(
      () => {
        if (this._state.open) {
          this._close("cancel");
        }
      },
      { sources: [this.leaveSource], returnFocus: this.shadowRoot.activeElement ?? null },
    );
    return false;
  }

  // Save and leave: this modal's own governed Create or Save. True only after Home
  // Assistant confirmed it (the modal has then closed); a problem or a failure keeps the
  // modal open with every value and says why.
  async save() {
    if (this._state.view === "label") {
      // A Label being created is finished (Create) or left (back) first; never dropped.
      if (labelPayload(this._state.labelForm).name !== "") {
        return false;
      }
      this._state = { ...this._state, view: "area", error: null };
      this._render();
    }
    await this._submit();
    return !this._state.open;
  }

  _focusProblem() {
    const target = this._dialog?.querySelector?.('[role="alert"]') ?? this._dialog?.querySelector?.("#area-name");
    target?.focus?.();
  }

  _close(reason, detail = {}) {
    this._token++;
    this._state = { ...this._state, open: false };
    if (this._dialog && this._dialog.open && typeof this._dialog.close === "function") {
      this._dialog.close();
    }
    this.dispatchEvent(new CustomEvent("htbw-area-dialog-closed", { detail: { reason, ...detail } }));
  }

  // --- Writes -------------------------------------------------------------------------

  async _submit() {
    const state = this._state;
    if (state.status !== "ready" || state.pending || state.view !== "area") {
      return;
    }
    this._readFields();
    const registries = { ...this._state.registries, areaId: state.areaId };
    if (!areaSaveReady(state.mode, state.entry, this._state.form, registries)) {
      this._state = { ...this._state, touched: true };
      this._render({ focus: areaFormProblem(this._state.form, registries) ? "#area-name" : null });
      return;
    }
    const form = this._state.form;
    const token = this._token;
    this._state = { ...this._state, pending: "save", error: null, touched: true };
    this._render();
    let result;
    try {
      result =
        state.mode === "create"
          ? await createArea(this._hass, createPayload(form))
          : await updateArea(this._hass, state.areaId, areaChanges(state.entry, form));
    } catch (error) {
      if (token === this._token) {
        this._state = { ...this._state, pending: null, error: describeAreaError(error) };
        this._render({ focus: '[role="alert"]' });
      }
      return;
    }
    if (token !== this._token) {
      return;
    }
    const areaId = result?.area_id ?? state.areaId;
    const name = result?.name ?? form.name.trim();
    this._state = { ...this._state, pending: null };
    this.dispatchEvent(new CustomEvent("htbw-area-saved", { detail: { mode: state.mode, areaId, name } }));
    this._close("saved", { mode: state.mode, areaId, name });
  }

  _openLabelView(name = "") {
    this._readFields();
    this._state = { ...this._state, view: "label", labelForm: emptyLabelForm(name.trim()), labelTouched: false, error: null };
    this._render({ focus: "#label-name" });
  }

  _backToArea() {
    if (this._state.pending === "label") {
      return;
    }
    this._state = { ...this._state, view: "area", error: null };
    this._render({ focus: "#label-input" });
  }

  // Creates the Label in Home Assistant, reads the Labels again, selects the new one, and
  // returns to the same Area with every pending edit kept.
  async _submitLabel() {
    const state = this._state;
    if (state.view !== "label" || state.pending) {
      return;
    }
    this._readLabelFields();
    if (labelFormProblem(this._state.labelForm, state.registries.labels)) {
      this._state = { ...this._state, labelTouched: true };
      this._render({ focus: "#label-name" });
      return;
    }
    const token = this._token;
    this._state = { ...this._state, pending: "label", error: null };
    this._render();
    let created;
    let labels;
    try {
      created = await createLabel(this._hass, labelPayload(this._state.labelForm));
      labels = await listLabelRegistry(this._hass).catch(() => [...state.registries.labels, created]);
    } catch (error) {
      if (token === this._token) {
        this._state = { ...this._state, pending: null, error: describeAreaError(error) };
        this._render({ focus: '[role="alert"]' });
      }
      return;
    }
    if (token !== this._token) {
      return;
    }
    if (!labels.some((label) => label.label_id === created.label_id)) {
      labels = [...labels, created];
    }
    const form = this._state.form;
    this._state = {
      ...this._state,
      pending: null,
      view: "area",
      registries: { ...this._state.registries, labels },
      form: { ...form, labels: form.labels.includes(created.label_id) ? form.labels : [...form.labels, created.label_id] },
    };
    this._render({ focus: "#label-input" });
  }

  // Uploads at once, as Home Assistant's own dialog does; the Area keeps the picture only
  // when the household then selects Create or Save.
  async _uploadPicture(file) {
    const problem = pictureProblem(file);
    if (problem) {
      this._state = { ...this._state, pictureProblem: problem };
      this._render({ focus: '[data-dlg="pick-picture"]' });
      return;
    }
    this._readFields();
    const token = this._token;
    this._state = { ...this._state, pending: "picture", pictureProblem: null, error: null };
    this._render();
    try {
      const image = await uploadPicture(this._hass, file);
      if (token !== this._token) {
        return;
      }
      this._state = { ...this._state, pending: null, form: { ...this._state.form, picture: pictureUrl(image.id) } };
    } catch (error) {
      if (token !== this._token) {
        return;
      }
      const key = describeAreaError(error).key;
      this._state = {
        ...this._state,
        pending: null,
        pictureProblem: key.startsWith("picture_") ? key : null,
        error: key.startsWith("picture_") ? null : describeAreaError(error),
      };
    }
    this._render({ focus: '[data-dlg="pick-picture"]' });
  }

  // --- Form state -----------------------------------------------------------------------

  // Text fields update the form as the household types; read them once more before any
  // other change so nothing typed is lost.
  _readFields() {
    const root = this._dialog;
    if (!root || typeof root.querySelector !== "function" || this._state.view !== "area") {
      return;
    }
    const name = root.querySelector('[data-field="name"]');
    const aliases = [...root.querySelectorAll("[data-alias]")].map((input) => input.value);
    this._state = {
      ...this._state,
      form: { ...this._state.form, ...(name ? { name: name.value } : {}), ...(aliases.length ? { aliases } : {}) },
    };
  }

  _readLabelFields() {
    const root = this._dialog;
    if (!root || typeof root.querySelector !== "function") {
      return;
    }
    const form = { ...this._state.labelForm };
    for (const input of root.querySelectorAll("[data-label-field]")) {
      form[input.dataset.labelField] = input.value || (input.dataset.labelField === "description" ? "" : null);
    }
    form.name = form.name ?? "";
    this._state = { ...this._state, labelForm: form };
  }

  setField(field, value) {
    this._state = { ...this._state, form: { ...this._state.form, [field]: value } };
    this._render();
  }

  setLabelField(field, value) {
    this._state = { ...this._state, labelForm: { ...this._state.labelForm, [field]: value } };
    this._render();
  }

  _choose(key, value) {
    if (key === "icon") {
      this._readFields();
      this.setField("icon", value || null);
      this._focusQuietly("#icon-input");
    } else if (key === "label-icon") {
      this._readLabelFields();
      this.setLabelField("icon", value || null);
      this._focusQuietly("#label-icon-input");
    } else if (key === "floor") {
      this._readFields();
      this.setField("floor_id", value || null);
      this._focusQuietly("#floor-input");
    } else if (key === "label") {
      const input = this._dialog?.querySelector?.("#label-input");
      if (value === ADD_LABEL) {
        this._openLabelView(input ? input.value : "");
        return;
      }
      this._readFields();
      const labels = this._state.form.labels.includes(value) ? this._state.form.labels : [...this._state.form.labels, value];
      this.setField("labels", labels);
      this._focusQuietly("#label-input");
    }
  }

  // --- Rendering ------------------------------------------------------------------------

  _mount() {
    if (this._dialog || typeof document === "undefined" || typeof this.shadowRoot.append !== "function") {
      return;
    }
    const style = document.createElement("style");
    style.textContent = DIALOG_STYLE;
    this._dialog = document.createElement("dialog");
    this._dialog.setAttribute("aria-labelledby", "dialog-title");
    // Escape: close the open list first, then ask to close the modal.
    this._dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      if (!this._closeOpenList()) {
        this.requestClose();
      }
    });
    this.shadowRoot.append(style, this._dialog);
  }

  _showModal() {
    if (this._dialog && !this._dialog.open && typeof this._dialog.showModal === "function") {
      this._dialog.showModal();
    }
  }

  markup() {
    return (this._state.view === "label" ? renderLabelView(this._state) : renderAreaView(this._state)).value;
  }

  _render({ focus = null } = {}) {
    const root = this._dialog;
    if (!root) {
      return;
    }
    const active = this.shadowRoot.activeElement;
    const keep = active && active.id ? { id: active.id, start: active.selectionStart, end: active.selectionEnd } : null;
    root.innerHTML = this.markup();
    const target = (focus && root.querySelector(focus)) || (keep && root.querySelector(`#${keep.id}`));
    if (target) {
      this._quiet = true;
      target.focus();
      this._quiet = false;
      if (!focus && keep && typeof target.setSelectionRange === "function" && keep.start !== null && keep.start !== undefined) {
        try {
          target.setSelectionRange(keep.start, keep.end);
        } catch {
          // Not a text field.
        }
      }
    }
  }

  _focusQuietly(selector) {
    const element = this._dialog?.querySelector?.(selector);
    if (element) {
      this._quiet = true;
      element.focus();
      this._quiet = false;
    }
  }

  // --- Searchable pickers ---------------------------------------------------------------

  _picker(element) {
    const root = element.closest("[data-picker]");
    if (!root) {
      return null;
    }
    return {
      root,
      key: root.dataset.picker,
      input: root.querySelector("[data-search]"),
      list: root.querySelector('[role="listbox"]'),
    };
  }

  _fillList(picker, query) {
    const state = this._state;
    let items;
    if (picker.key === "icon" || picker.key === "label-icon") {
      items = iconOptions(query, picker.key);
    } else if (picker.key === "floor") {
      items = floorOptionsMarkup(
        state.registries.floors.filter((floor) => !query || floor.name.toLocaleLowerCase().includes(query.toLocaleLowerCase())),
        state.form.floor_id,
      );
    } else {
      items = labelOptionsMarkup(state.registries.labels, state.form.labels, query);
    }
    picker.list.innerHTML = html`${items}`.value;
    this._setActive(picker, null);
  }

  _openList(picker, open) {
    picker.list.hidden = !open;
    picker.input.setAttribute("aria-expanded", String(open));
    if (!open) {
      this._setActive(picker, null);
    }
  }

  _closeOpenList() {
    const list = this._dialog?.querySelector?.('[role="listbox"]:not([hidden])');
    if (!list) {
      return false;
    }
    const picker = this._picker(list);
    this._openList(picker, false);
    picker.input.focus();
    return true;
  }

  _setActive(picker, id) {
    for (const option of picker.list.querySelectorAll('[role="option"]')) {
      const active = option.id === id;
      option.classList.toggle("active", active);
      option.setAttribute("aria-selected", String(active));
      if (active) {
        option.scrollIntoView({ block: "nearest" });
      }
    }
    if (id) {
      picker.input.setAttribute("aria-activedescendant", id);
    } else {
      picker.input.removeAttribute("aria-activedescendant");
    }
  }

  // The query a picker searches: what was typed, not the selected value it shows.
  _query(picker) {
    return picker.input.dataset.typed === "1" ? picker.input.value : "";
  }

  // --- Events ---------------------------------------------------------------------------

  _onClick(event) {
    const target = event.target instanceof Element ? event.target : null;
    if (!target) {
      return;
    }
    const option = target.closest('[role="option"]');
    if (option) {
      const picker = this._picker(option);
      if (picker && !this._state.pending) {
        this._choose(picker.key, option.dataset.option);
      }
      return;
    }
    const action = target.closest("[data-dlg]");
    if (!action) {
      return;
    }
    const kind = action.dataset.dlg;
    if (kind === "close") {
      this.requestClose();
    } else if (kind === "submit") {
      this._submit();
    } else if (kind === "label-submit") {
      this._submitLabel();
    } else if (kind === "label-back") {
      this._backToArea();
    } else if (kind === "open-list") {
      this._dialog?.querySelector?.(`#${action.dataset.key}-input`)?.focus();
    } else if (kind === "clear-icon") {
      if (action.dataset.key === "label-icon") {
        this._readLabelFields();
        this.setLabelField("icon", null);
      } else {
        this._readFields();
        this.setField("icon", null);
      }
      this._focusQuietly(`#${action.dataset.key}-input`);
    } else if (kind === "remove-label") {
      this._readFields();
      this.setField("labels", this._state.form.labels.filter((id) => id !== action.dataset.label));
      this._focusQuietly("#label-input");
    } else if (kind === "add-alias") {
      this._readFields();
      this.setField("aliases", [...this._state.form.aliases, ""]);
      this._focusQuietly(`[data-alias="${this._state.form.aliases.length - 1}"]`);
    } else if (kind === "remove-alias") {
      this._readFields();
      const index = Number(action.dataset.index);
      this.setField("aliases", this._state.form.aliases.filter((_, at) => at !== index));
      this._focusQuietly('[data-dlg="add-alias"]');
    } else if (kind === "pick-picture") {
      this._dialog?.querySelector?.("[data-picture-file]")?.click();
    } else if (kind === "clear-picture") {
      this._readFields();
      this._state = { ...this._state, pictureProblem: null };
      this.setField("picture", null);
      this._focusQuietly('[data-dlg="pick-picture"]');
    }
  }

  _onChange(event) {
    const target = event.target;
    if (!(target instanceof Element)) {
      return;
    }
    if (target.matches("[data-picture-file]")) {
      const file = target.files && target.files[0];
      target.value = "";
      if (file) {
        this._uploadPicture(file);
      }
    } else if (target.matches('[data-label-field="color"]')) {
      this._readLabelFields();
      this._render({ focus: "#label-color" });
    }
  }

  // Typing never redraws the modal: it updates the form and only the primary action and
  // the field's message follow, so focus and the caret stay where they are.
  _onInput(event) {
    const target = event.target;
    if (!(target instanceof Element)) {
      return;
    }
    if (target.matches("[data-search]")) {
      target.dataset.typed = "1";
      const picker = this._picker(target);
      this._fillList(picker, target.value);
      this._openList(picker, true);
      return;
    }
    if (target.matches('[data-field="name"]') || target.matches("[data-alias]")) {
      this._readFields();
      this._syncPrimary();
    } else if (target.matches("[data-label-field]")) {
      this._readLabelFields();
      this._syncPrimary();
    }
  }

  _syncPrimary() {
    const state = this._state;
    const root = this._dialog;
    if (!root || typeof root.querySelector !== "function") {
      return;
    }
    if (state.view === "label") {
      const button = root.querySelector('[data-dlg="label-submit"]');
      const problem = labelFormProblem(state.labelForm, state.registries.labels);
      if (button) {
        button.disabled = Boolean(problem || state.pending);
      }
      return;
    }
    const registries = { ...state.registries, areaId: state.areaId };
    const button = root.querySelector('[data-dlg="submit"]');
    if (button) {
      button.disabled = Boolean(state.pending) || !areaSaveReady(state.mode, state.entry, state.form, registries);
    }
    const problem = areaFormProblem(state.form, registries);
    const message = root.querySelector("#area-name-problem");
    const nameInput = root.querySelector("#area-name");
    const shown = state.touched && (problem === "name_required" || problem === "name_duplicate") ? problem : null;
    if (message) {
      message.textContent = shown ? STRINGS.areaDialog.problems[shown] : "";
    }
    if (nameInput) {
      nameInput.toggleAttribute("aria-invalid", Boolean(shown));
    }
  }

  _onFocusIn(event) {
    const target = event.target;
    if (!(target instanceof Element) || !target.matches("[data-search]") || this._quiet) {
      return;
    }
    const picker = this._picker(target);
    target.dataset.typed = "";
    target.select?.();
    this._fillList(picker, "");
    this._openList(picker, true);
  }

  _onFocusOut(event) {
    const target = event.target;
    if (!(target instanceof Element)) {
      return;
    }
    if (target.matches('[data-field="name"]') && !this._state.touched && this._state.status === "ready") {
      this._readFields();
      this._state = { ...this._state, touched: true };
      this._syncPrimary();
      return;
    }
    if (!target.matches("[data-search]")) {
      return;
    }
    const picker = this._picker(target);
    if (!(event.relatedTarget instanceof Element) || !picker.root.contains(event.relatedTarget)) {
      this._openList(picker, false);
      // Leaving a picker without choosing keeps what it showed.
      target.dataset.typed = "";
      target.value = target.dataset.shown ?? "";
    }
  }

  _onKeydown(event) {
    const target = event.target;
    if (!(target instanceof Element) || !target.matches("[data-search]")) {
      return;
    }
    const picker = this._picker(target);
    const key = event.key;
    const options = [...picker.list.querySelectorAll('[role="option"]')];
    if (key === "ArrowDown" || key === "ArrowUp") {
      event.preventDefault();
      if (picker.list.hidden) {
        this._fillList(picker, this._query(picker));
        this._openList(picker, true);
      }
      const ids = [...picker.list.querySelectorAll('[role="option"]')].map((option) => option.id);
      const current = ids.indexOf(target.getAttribute("aria-activedescendant"));
      const next = key === "ArrowDown" ? (current + 1) % ids.length : current <= 0 ? ids.length - 1 : current - 1;
      this._setActive(picker, ids[next] ?? null);
    } else if (key === "Enter") {
      event.preventDefault();
      const active = target.getAttribute("aria-activedescendant");
      const option = options.find((o) => o.id === active);
      if (option) {
        this._choose(picker.key, option.dataset.option);
      }
    } else if (key === "Escape" && !picker.list.hidden) {
      event.preventDefault();
      event.stopPropagation();
      this._openList(picker, false);
    }
  }
}

// Defined when first needed, by the panel; loading the module defines nothing.
export function defineAreaDialog() {
  if (!customElements.get(AREA_DIALOG_TAG)) {
    customElements.define(AREA_DIALOG_TAG, HtbwAreaDialog);
  }
}
