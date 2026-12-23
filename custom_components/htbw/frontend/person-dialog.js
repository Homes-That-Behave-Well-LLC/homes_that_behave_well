// The Add Person and Edit Person dialog (WP-20, CAP-020; Issue #267): one element for
// every mode, opened by Add Person and by the pencil beside a Person's name, as the Area
// dialog is for Places (DL-173).
//
//   create - an administrator adds a Person: person/create, then, with Allow login,
//            Home Assistant's own new user and sign-in, linked to the Person.
//   update - an administrator edits a Person (person/update), adds a sign-in, or deletes
//            the Person (person/delete).
//   self   - a household member edits their own name and picture
//            (person/update_own_profile), which Home Assistant permits without an
//            administrator.
//
// It writes only through Home Assistant's own commands with the household's own session
// (DL-149 Tier 1), and Home Assistant decides who may use each (DL-227). Success is
// reported only after Home Assistant confirms; on any failure the dialog stays open with
// every value kept and says why. A password is held only while the dialog is open, is
// sent only to Home Assistant's own sign-in command, and is cleared when it closes.
//
// A native <dialog> shown with showModal() supplies the modal behaviour, as in the Area
// dialog. Closing with unsaved input asks through the shared Unsaved changes dialog
// (CAP-115, DL-223).

import {
  createPerson,
  createSignIn,
  createUser,
  deletePerson,
  deleteUser,
  listPersonRegistry,
  listUsers,
  updateOwnProfile,
  updatePerson,
  uploadPicture,
} from "./api.js";
import { DIALOG_STYLE } from "./area-dialog-view.js";
import { PERSON_DIALOG_STYLE, renderDeleteView, renderPersonView } from "./person-dialog-view.js";
import {
  createPayload,
  describePersonError,
  emptyPersonForm,
  ownProfileChanges,
  personChanged,
  personFormDirty,
  personFormFrom,
  personFormProblem,
  personSaveReady,
  pictureProblem,
  pictureUrl,
  suggestedUsername,
  trackerOptions,
  updatePayload,
  userPayload,
  wantsLogin,
} from "./person-form.js";
import { UnsavedChangesGuard, domDialog } from "./unsaved-changes.js";

export const PERSON_DIALOG_TAG = "htbw-person-dialog";

function newState() {
  return {
    open: false,
    view: "person",
    mode: "create",
    personId: null,
    entry: null,
    form: emptyPersonForm(),
    names: [],
    trackers: [],
    account: null,
    status: "loading",
    pending: null,
    error: null,
    touched: false,
    pictureProblem: null,
    notFound: false,
  };
}

// A user's sign-in as the dialog shows it (from config/auth/list).
function accountOf(users, userId) {
  if (!userId) {
    return { linked: false };
  }
  const list = Array.isArray(users) ? users : (users?.users ?? []);
  const user = list.find((u) => u.id === userId);
  if (!user) {
    return { linked: true, found: false };
  }
  return {
    linked: true,
    found: true,
    username: user.username ?? null,
    administrator: (user.group_ids ?? []).includes("system-admin"),
    local_only: Boolean(user.local_only),
  };
}

export class HtbwPersonDialog extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = newState();
    this._hass = null;
    this._dialog = null;
    this._token = 0;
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
    root.addEventListener("focusout", (event) => this._onFocusOut(event));
    root.addEventListener("submit", (event) => {
      event.preventDefault();
      this._submit();
    });
  }

  get state() {
    return this._state;
  }

  // mode "create", "update" or "self"; personId for update and self. Reads Home
  // Assistant's People (and, for an administrator editing, its users) afresh.
  async open({ hass, mode, personId = null }) {
    this._hass = hass;
    const token = ++this._token;
    this._state = { ...newState(), open: true, mode, personId, trackers: trackerOptions(hass?.states) };
    this._mount();
    this._render();
    this._showModal();
    let registry;
    let users = [];
    try {
      registry = await listPersonRegistry(hass);
      if (mode === "update") {
        users = await listUsers(hass);
      }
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
    const all = [...(registry?.storage ?? []), ...(registry?.config ?? [])];
    // Only People made in Home Assistant's UI can be changed; YAML People cannot.
    const entry = personId ? (registry?.storage ?? []).find((p) => p.id === personId) ?? null : null;
    if (mode !== "create" && !entry) {
      this._state = { ...this._state, status: "error", notFound: true };
      this._render();
      return;
    }
    this._state = {
      ...this._state,
      status: "ready",
      entry,
      names: all.filter((p) => p.id !== personId).map((p) => p.name),
      account: mode === "update" ? accountOf(users, entry.user_id) : null,
      form: entry ? personFormFrom(entry) : emptyPersonForm(),
    };
    this._render({ focus: "#person-name" });
  }

  _context() {
    const state = this._state;
    return { names: state.names, ownName: state.entry?.name ?? null, account: state.account };
  }

  // Whether closing now would discard something the household entered.
  dirty() {
    const state = this._state;
    if (!state.open || state.status !== "ready") {
      return false;
    }
    return personFormDirty(state.mode, state.entry, state.form, state.account);
  }

  // Cancel, the close button and Escape: closes at once when nothing was entered;
  // otherwise asks through the shared Unsaved changes dialog. Nothing is written by closing.
  requestClose() {
    if (this._state.pending === "save" || this._state.pending === "delete") {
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

  // Save and leave: this dialog's own Create or Save. True only after Home Assistant
  // confirmed everything (the dialog has then closed).
  async save() {
    if (this._state.view !== "person") {
      this._state = { ...this._state, view: "person", error: null };
      this._render();
    }
    await this._submit();
    return !this._state.open;
  }

  _focusProblem() {
    const target = this._dialog?.querySelector?.('[role="alert"]') ?? this._dialog?.querySelector?.("#person-name");
    target?.focus?.();
  }

  _close(reason, detail = {}) {
    this._token++;
    // Nothing typed, a password above all, outlives the dialog.
    this._state = { ...newState(), open: false };
    if (this._dialog && this._dialog.open && typeof this._dialog.close === "function") {
      this._dialog.close();
    }
    this.dispatchEvent(new CustomEvent("htbw-person-dialog-closed", { detail: { reason, ...detail } }));
  }

  // --- Writes -------------------------------------------------------------------------

  _fail(error) {
    this._state = { ...this._state, pending: null, error: describePersonError(error) };
    this._render({ focus: '[role="alert"]' });
  }

  async _submit() {
    const state = this._state;
    if (state.status !== "ready" || state.pending || state.view !== "person") {
      return;
    }
    this._readFields();
    const form = this._state.form;
    const context = this._context();
    if (!personSaveReady(state.mode, state.entry, form, context)) {
      const problem = personFormProblem(form, { ...context, mode: state.mode });
      this._state = { ...this._state, touched: true };
      this._render({ focus: problem === "name_required" ? "#person-name" : problem ? '[aria-invalid="true"], #person-confirm-same' : null });
      return;
    }
    const token = this._token;
    this._state = { ...this._state, pending: "save", error: null, touched: true };
    this._render();
    if (state.mode === "self") {
      try {
        await updateOwnProfile(this._hass, ownProfileChanges(state.entry, form));
      } catch (error) {
        if (token === this._token) {
          this._fail(error);
        }
        return;
      }
      if (token === this._token) {
        this._saved({ mode: "self", personId: state.personId, name: form.name.trim(), complete: true });
      }
      return;
    }
    // 1. The native Person (create, or update when its own fields changed).
    let personId = state.personId;
    let entry = state.entry;
    try {
      if (state.mode === "create") {
        const created = await createPerson(this._hass, createPayload(form));
        personId = created.id;
        entry = created;
      } else if (personChanged(state.entry, form)) {
        entry = await updatePerson(this._hass, personId, updatePayload(form));
      }
    } catch (error) {
      if (token === this._token) {
        this._fail(error);
      }
      return;
    }
    if (token !== this._token) {
      return;
    }
    // 2. Allow login: Home Assistant's own user, its sign-in, then the link to the Person.
    if (wantsLogin(form, this._state.account)) {
      try {
        await this._addSignIn(personId, form);
      } catch (error) {
        if (token !== this._token) {
          return;
        }
        // The Person exists now: the dialog continues as Edit Person for it, with every
        // value kept, so the household can correct the sign-in and Save again.
        const described = describePersonError(error);
        this._state = {
          ...this._state,
          pending: null,
          mode: "update",
          personId,
          entry: entry ?? state.entry,
          account: { linked: false },
          error: {
            key: described.key === "credentials_exist" || described.key === "unauthorized" ? described.key : "signin_failed",
            detail: described.detail ?? null,
          },
        };
        this._render({ focus: '[role="alert"]' });
        this.dispatchEvent(new CustomEvent("htbw-person-saved", { detail: { mode: state.mode, personId, name: form.name.trim(), complete: false } }));
        return;
      }
    }
    if (token === this._token) {
      this._saved({ mode: state.mode, personId, name: form.name.trim(), complete: true });
    }
  }

  // config/auth/create, then config/auth_provider/homeassistant/create, then person/update
  // with the new user. A user left without a sign-in is removed again, so no account the
  // household did not finish is left behind.
  async _addSignIn(personId, form) {
    const created = await createUser(this._hass, userPayload(form));
    const userId = created?.user?.id;
    try {
      await createSignIn(this._hass, { userId, username: form.username.trim(), password: form.password });
    } catch (error) {
      await deleteUser(this._hass, userId).catch(() => null);
      throw error;
    }
    await updatePerson(this._hass, personId, updatePayload(form, userId));
  }

  _saved(detail) {
    this._state = { ...this._state, pending: null };
    this.dispatchEvent(new CustomEvent("htbw-person-saved", { detail }));
    this._close("saved", detail);
  }

  _openDelete() {
    if (this._state.mode !== "update" || this._state.pending) {
      return;
    }
    this._readFields();
    this._state = { ...this._state, view: "delete", error: null };
    this._render({ focus: '[data-dlg="delete-back"]' });
  }

  _backFromDelete() {
    if (this._state.pending) {
      return;
    }
    this._state = { ...this._state, view: "person", error: null };
    this._render({ focus: '[data-dlg="delete"]' });
  }

  async _confirmDelete() {
    const state = this._state;
    if (state.view !== "delete" || state.pending) {
      return;
    }
    const token = this._token;
    this._state = { ...state, pending: "delete", error: null };
    this._render();
    try {
      await deletePerson(this._hass, state.personId);
    } catch (error) {
      if (token === this._token) {
        this._fail(error);
      }
      return;
    }
    if (token !== this._token) {
      return;
    }
    const detail = { personId: state.personId, name: state.entry?.name ?? "" };
    this.dispatchEvent(new CustomEvent("htbw-person-deleted", { detail }));
    this._close("deleted", detail);
  }

  // Uploads at once, as Home Assistant's own dialog does; the Person keeps the picture
  // only when the household then selects Create or Save.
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
      const described = describePersonError(error);
      const isPicture = described.key.startsWith("picture_");
      this._state = { ...this._state, pending: null, pictureProblem: isPicture ? described.key : null, error: isPicture ? null : described };
    }
    this._render({ focus: '[data-dlg="pick-picture"]' });
  }

  // --- Form state -----------------------------------------------------------------------

  _readFields() {
    const root = this._dialog;
    if (!root || typeof root.querySelector !== "function" || this._state.view !== "person") {
      return;
    }
    const form = { ...this._state.form };
    for (const input of root.querySelectorAll('input[data-field]:not([type="checkbox"])')) {
      form[input.dataset.field] = input.value;
    }
    this._state = { ...this._state, form };
  }

  setField(field, value) {
    const form = { ...this._state.form, [field]: value };
    // Allow login suggests Home Assistant's own username, as its Add user dialog does.
    if (field === "allowLogin" && value && !form.username) {
      form.username = suggestedUsername(form.name);
    }
    this._state = { ...this._state, form };
    this._render();
  }

  toggleTracker(entityId, on) {
    const current = this._state.form.device_trackers.filter((id) => id !== entityId);
    this.setField("device_trackers", on ? [...current, entityId] : current);
  }

  // --- Rendering ------------------------------------------------------------------------

  _mount() {
    if (this._dialog || typeof document === "undefined" || typeof this.shadowRoot.append !== "function") {
      return;
    }
    const style = document.createElement("style");
    style.textContent = DIALOG_STYLE + PERSON_DIALOG_STYLE;
    this._dialog = document.createElement("dialog");
    this._dialog.setAttribute("aria-labelledby", "dialog-title");
    this._dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      if (this._state.view === "delete") {
        this._backFromDelete();
      } else {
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
    return (this._state.view === "delete" ? renderDeleteView(this._state) : renderPersonView(this._state)).value;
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
      target.focus();
      if (!focus && keep && typeof target.setSelectionRange === "function" && keep.start !== null && keep.start !== undefined) {
        try {
          target.setSelectionRange(keep.start, keep.end);
        } catch {
          // Not a text field.
        }
      }
    }
  }

  // --- Events ---------------------------------------------------------------------------

  _onClick(event) {
    const target = event.target instanceof Element ? event.target : null;
    const action = target ? target.closest("[data-dlg]") : null;
    if (!action) {
      return;
    }
    const kind = action.dataset.dlg;
    if (kind === "close") {
      this.requestClose();
    } else if (kind === "submit") {
      this._submit();
    } else if (kind === "delete") {
      this._openDelete();
    } else if (kind === "delete-back") {
      this._backFromDelete();
    } else if (kind === "delete-confirm") {
      this._confirmDelete();
    } else if (kind === "pick-picture") {
      this._dialog?.querySelector?.("[data-picture-file]")?.click();
    } else if (kind === "clear-picture") {
      this._readFields();
      this._state = { ...this._state, pictureProblem: null };
      this.setField("picture", null);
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
    } else if (target.matches("input[data-tracker]")) {
      this._readFields();
      this.toggleTracker(target.dataset.tracker, target.checked);
      this._render({ focus: `input[data-tracker="${target.dataset.tracker}"]` });
    } else if (target.matches('input[type="checkbox"][data-field]')) {
      this._readFields();
      this.setField(target.dataset.field, target.checked);
      this._render({ focus: `#${target.id}` });
    }
  }

  // Typing never redraws the dialog: only the primary action follows, so focus and the
  // caret stay where they are.
  _onInput(event) {
    const target = event.target;
    if (!(target instanceof Element) || !target.matches("input[data-field]")) {
      return;
    }
    this._readFields();
    const button = this._dialog?.querySelector?.('[data-dlg="submit"]');
    if (button) {
      const state = this._state;
      button.disabled = Boolean(state.pending) || !personSaveReady(state.mode, state.entry, state.form, this._context());
    }
  }

  _onFocusOut(event) {
    const target = event.target;
    if (target instanceof Element && target.matches("input[data-field]") && !this._state.touched && this._state.status === "ready") {
      this._readFields();
      this._state = { ...this._state, touched: true };
    }
  }
}

// Defined when first needed, by the panel; loading the module defines nothing.
export function definePersonDialog() {
  if (!customElements.get(PERSON_DIALOG_TAG)) {
    customElements.define(PERSON_DIALOG_TAG, HtbwPersonDialog);
  }
}
