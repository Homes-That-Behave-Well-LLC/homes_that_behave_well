// People (WP-20, CAP-020; Issue #226 scope item 3). Pure functions from state to escaped
// markup, so they are testable without a browser.
//
// Home Assistant is authoritative for People (DL-31, DL-166 clause 5): the list and each
// Person page read Home Assistant's own Person live, by its native identifier, and
// BehavesWell Core keeps no copy. Add Person is Home Assistant's own person/create, sent
// with the household's own session (DL-149 Tier 1); Home Assistant requires an
// administrator. Editing a Person (name, picture, account, device trackers) stays on Home
// Assistant's own People page, linked from the Person page.
//
// Add Person is an explicit-save surface: it uses the shared Unsaved Changes mechanism
// (CAP-115, DL-223) like every other one, through the panel's guard.

import { mdiIcon } from "./combobox.js";
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";
import { saveActionClass, saveState } from "./unsaved-changes.js";

// Home Assistant's own People settings page: where a Person is edited or deleted.
export const NATIVE_PEOPLE_PATH = "/config/person";

export function personPath(personId) {
  return buildPath({ destination: "people", subjectId: personId });
}

// A new, empty Add Person form.
export function newPersonForm() {
  return { name: "", confirmSame: false, pending: false, error: null };
}

function trimmed(name) {
  return String(name ?? "").trim();
}

// Whether another Person already has this name (case and surrounding spaces ignored).
// Home Assistant allows two People with one name; the household is asked to confirm.
export function sameNameExists(people, name) {
  const wanted = trimmed(name).toLocaleLowerCase();
  return wanted !== "" && (people ?? []).some((person) => trimmed(person.name).toLocaleLowerCase() === wanted);
}

// Why the form cannot be sent yet: "name_required", "same_name", or null.
export function personProblem(people, form) {
  if (!trimmed(form?.name)) {
    return "name_required";
  }
  return sameNameExists(people, form.name) && !form.confirmSame ? "same_name" : null;
}

// Unsaved Changes Protection (CAP-115, DL-223): a typed name not yet added. A request
// already sent is not unsaved input.
export function personFormDirty(form) {
  return Boolean(form) && !form.pending && trimmed(form.name) !== "";
}

// Home Assistant's person/create errors, as household text keys (STRINGS.people.errors).
const CREATE_ERRORS = Object.freeze({
  unauthorized: "unauthorized",
  not_system_user: "unauthorized",
  only_active_user: "unauthorized",
  invalid_format: "invalid",
  home_assistant_error: "failed",
});

export function describePersonError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (code === 3 || code === "connection_lost") {
    return "connection";
  }
  return CREATE_ERRORS[code] ?? "failed";
}

// The Add button's save state (BW-REQ-2275, BW-REQ-2276): blue while a typed name is unsaved.
export function personSaveState(form) {
  return saveState({ dirty: trimmed(form?.name) !== "", saving: Boolean(form?.pending), failed: Boolean(form?.error) });
}

function personForm(people, form) {
  const disabled = form.pending ? html`disabled` : "";
  const same = sameNameExists(people, form.name);
  const state = personSaveState(form);
  const problem = form.error
    ? form.error === "name_required"
      ? STRINGS.people.nameRequired
      : form.error === "same_name"
        ? STRINGS.people.sameNameRequired
        : STRINGS.people.errors[form.error] ?? STRINGS.people.errors.failed
    : null;
  return html`<form class="inline-form person-form" data-form="person" novalidate aria-labelledby="person-form-title">
<h2 id="person-form-title">${STRINGS.people.addPerson}</h2>
<p class="notice">${STRINGS.people.addIntro}</p>
<label for="person-name">${STRINGS.people.name}</label>
<input id="person-name" name="name" type="text" autocomplete="off" data-person-name value="${form.name}" ${disabled} required>
${same
    ? html`<p class="notice" id="person-same">${STRINGS.people.sameName(trimmed(form.name))}</p>
<label class="check"><input type="checkbox" data-person-confirm aria-describedby="person-same" ${form.confirmSame ? html`checked` : ""} ${disabled}><span>${STRINGS.people.sameNameConfirm}</span></label>`
    : ""}
<div class="form-actions">
  <button type="submit" class="${saveActionClass(state)}" data-person-save ${disabled}>${form.pending ? STRINGS.people.adding : STRINGS.people.add}</button>
  <button type="button" class="button plain" data-action="cancel-person" ${disabled}>${STRINGS.people.cancel}</button>
</div>
${problem ? html`<p role="alert" class="form-error">${problem}</p>` : ""}
</form>`;
}

function toolbar(form) {
  if (form) {
    return "";
  }
  return html`<div class="toolbar" role="toolbar" aria-label="${STRINGS.people.toolbar}"><button type="button" class="button accent" data-action="add-person" aria-label="${STRINGS.people.addPersonLabel}">${mdiIcon("plus", 18)}<span>${STRINGS.people.addPerson}</span></button></div>`;
}

function retryBlock(state) {
  const kind = state.error ? state.error.kind : "unknown";
  return html`<p role="alert">${STRINGS.errors[kind]}</p>
<p><button type="button" class="button accent" data-action="reload-data">${STRINGS.retry}</button></p>`;
}

function loading() {
  return html`<p class="loading" role="status">${STRINGS.loading}</p>`;
}

// The People list: every Home Assistant Person, by name, each opening its Person page.
// Administrators can add a Person here.
export function renderPeopleList(state, { isAdmin, form = null }) {
  const ready = state.status === "ready";
  const heading = html`${subjectIcon("people", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.people}</h1>`;
  const title = html`<div class="title-row">${heading}${isAdmin && ready ? toolbar(form) : ""}</div>
<p>${STRINGS.people.intro}</p>`;
  if (state.status === "error") {
    return html`${title}${retryBlock(state)}`;
  }
  if (!ready) {
    return html`${title}${loading()}`;
  }
  const people = state.data.people ?? [];
  const list = people.length
    ? html`<ul class="subject-list">${people.map(
        (person) =>
          html`<li><a href="${personPath(person.person_id)}" data-nav>${subjectIcon("people", 24)}<span class="subject-text"><span class="subject-name">${person.name}</span>${person.is_self ? html`<span class="subject-meta">${STRINGS.people.you}</span>` : ""}</span></a></li>`,
      )}</ul>`
    : html`<p class="notice">${STRINGS.people.empty}${isAdmin ? html` ${STRINGS.people.emptyAdmin}` : ""}</p>`;
  return html`${title}${isAdmin && form ? personForm(people, form) : ""}${list}`;
}

// The subject name for breadcrumbs and the title, once the Person has loaded.
export function personName(state) {
  return state.status === "ready" ? state.data.name : null;
}

function voiceIdentityText(blocker) {
  if (blocker === null || blocker === undefined) {
    return STRINGS.people.voiceIdentity.ready;
  }
  return STRINGS.people.voiceIdentity.blockers[blocker] ?? STRINGS.people.voiceIdentity.blockers.unknown;
}

// A Person's Identity perspective: their Voice Identity entry point (read only) and the
// way to Home Assistant's own People page for everything Home Assistant keeps.
export function renderPersonIdentity(state, { isAdmin, created = false }) {
  if (state.status === "error") {
    return retryBlock(state);
  }
  if (state.status !== "ready") {
    return loading();
  }
  const person = state.data;
  const blocker = person.voice_identity ? person.voice_identity.blocker : null;
  return html`${created ? html`<p class="success" role="status">${STRINGS.people.created(person.name)}</p>` : ""}
<section class="setup-card" aria-labelledby="voice-identity-title">
<h2 id="voice-identity-title" class="card-title">${STRINGS.people.voiceIdentity.title}</h2>
<p>${STRINGS.people.voiceIdentity.intro}</p>
<p class="notice" data-voice-identity="${blocker ?? "ready"}">${voiceIdentityText(blocker)}</p>
</section>
<section class="setup-card" aria-labelledby="person-native-title">
<h2 id="person-native-title" class="card-title">${STRINGS.people.nativeTitle}</h2>
<p>${STRINGS.people.nativeIntro}</p>
${isAdmin ? html`<p><a href="${NATIVE_PEOPLE_PATH}" data-nav>${STRINGS.people.manageInHomeAssistant}</a></p>` : ""}
</section>`;
}
