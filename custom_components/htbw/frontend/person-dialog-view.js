// Markup for the Add Person and Edit Person dialog (WP-20; Issue #267): pure functions from
// the dialog's state to escaped markup. Laid out as Home Assistant's own Person dialog:
// title and close button, the picture, Name, Device trackers, then Allow login with Home
// Assistant's own user fields, and a footer with Delete, Cancel and the primary action.
// It shares the Area dialog's look (DIALOG_STYLE, DL-172, DL-173): plain HTML styled to
// Home Assistant's Design System.

import { svg } from "./area-icon.js";
import { html } from "./html.js";
import { MDI } from "./mdi.js";
import { personFormProblem, personSaveReady, safePictureUrl, sameNameExists, wantsLogin } from "./person-form.js";
import { STRINGS } from "./strings.js";

const S = STRINGS.personDialog;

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

function header(title) {
  return html`<header class="dialog-header"><h2 id="dialog-title" class="dialog-title">${title}</h2><button type="button" class="icon-button" data-dlg="close" aria-label="${S.close}">${svg(MDI.close)}</button></header>`;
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

function trackerChoices(state, disabled) {
  const chosen = new Set(state.form.device_trackers);
  // A tracker the Person already has stays listed even if Home Assistant no longer has it.
  const known = new Set(state.trackers.map((t) => t.entity_id));
  const options = [
    ...state.trackers,
    ...state.form.device_trackers.filter((id) => !known.has(id)).map((id) => ({ entity_id: id, name: id })),
  ];
  const list = options.length
    ? html`<ul class="checks">${options.map(
        (tracker) =>
          html`<li><label class="check"><input type="checkbox" data-tracker="${tracker.entity_id}" ${chosen.has(tracker.entity_id) ? html`checked` : ""} ${disabled}><span>${tracker.name}<span class="option-secondary">${tracker.entity_id}</span></span></label></li>`,
      )}</ul>`
    : html`<p class="field-hint">${S.trackersNone}</p>`;
  return html`<fieldset class="field trackers"><legend class="field-label">${S.trackers}</legend><p class="field-hint">${S.trackersHint}</p>${list}</fieldset>`;
}

function checkbox(id, field, label, checked, disabled, hint = "") {
  return html`<label class="check" for="${id}"><input type="checkbox" id="${id}" data-field="${field}" ${checked ? html`checked` : ""} ${disabled}${hint ? html` aria-describedby="${id}-hint"` : ""}><span>${label}${hint ? html`<span class="option-secondary" id="${id}-hint">${hint}</span>` : ""}</span></label>`;
}

function textField(id, field, label, value, disabled, { type = "text", autocomplete = "off", problem = null } = {}) {
  return html`<div class="field"><label class="field-label" for="${id}">${label}</label><input id="${id}" class="text-input" type="${type}" data-field="${field}" value="${value}" autocomplete="${autocomplete}" required aria-required="true"${problem ? html` aria-invalid="true"` : ""} aria-describedby="${id}-problem" ${disabled}><p class="field-error" id="${id}-problem" aria-live="polite">${problemText(problem) ?? ""}</p></div>`;
}

// Allow login: Home Assistant's own Add user fields. A Person who can already sign in
// shows how; changing or removing a sign-in stays in Home Assistant (a named hand-off).
function loginBlock(state, problem, disabled) {
  const account = state.account;
  if (account?.linked) {
    const details = account.found === false
      ? S.accountMissing
      : S.accountSummary(account.username, account.administrator, account.local_only);
    return html`<section class="field login" aria-labelledby="login-title"><h3 id="login-title" class="field-label">${S.login}</h3><p data-account>${details}</p><p class="field-hint">${S.accountHandoff}</p></section>`;
  }
  const form = state.form;
  const fields = form.allowLogin
    ? html`<div class="login-fields">
<p class="field-hint">${S.loginIntro}</p>
${textField("person-username", "username", S.username, form.username, disabled, { autocomplete: "username", problem: problem === "username_required" ? problem : null })}
${textField("person-password", "password", S.password, form.password, disabled, { type: "password", autocomplete: "new-password", problem: problem === "password_required" ? problem : null })}
${textField("person-confirm", "confirm", S.confirmPassword, form.confirm, disabled, { type: "password", autocomplete: "new-password", problem: problem === "password_mismatch" ? problem : null })}
${checkbox("person-local", "localOnly", S.localOnly, form.localOnly, disabled, S.localOnlyHint)}
${checkbox("person-admin", "administrator", S.administrator, form.administrator, disabled, S.administratorHint)}
</div>`
    : "";
  return html`<section class="field login" aria-labelledby="login-title"><h3 id="login-title" class="field-label">${S.login}</h3>${checkbox("person-allow-login", "allowLogin", S.allowLogin, form.allowLogin, disabled, S.allowLoginHint)}${fields}</section>`;
}

// state: { mode ("create" | "update" | "self"), entry, form, names, trackers, account,
// status, pending, error, touched, pictureProblem, view, readOnly }.
export function renderPersonView(state) {
  const title = state.mode === "create" ? S.createTitle : S.updateTitle;
  if (state.status !== "ready") {
    const body = state.status === "error"
      ? html`<div class="alert" role="alert">${state.notFound ? S.notFound : S.loadFailed}</div>`
      : html`<p class="field-hint" role="status">${S.loading}</p>`;
    return html`${header(title)}<div class="dialog-content">${body}</div><footer class="dialog-footer"><button type="button" class="button plain" data-dlg="close">${S.cancel}</button></footer>`;
  }
  const { form } = state;
  const disabled = state.pending ? html`disabled` : "";
  const context = { names: state.names, ownName: state.entry?.name ?? null, account: state.account };
  const problem = personFormProblem(form, { ...context, mode: state.mode });
  const shown = state.touched ? problem : null;
  const nameProblem = shown === "name_required" ? shown : null;
  const same = sameNameExists(state.names, form.name, context.ownName);
  const ready = personSaveReady(state.mode, state.entry, form, context);
  const saving = state.pending === "save";
  const primary = state.mode === "create" ? (saving ? S.creating : S.create) : saving ? S.saving : S.save;
  const deletable = state.mode === "update" && state.entry;
  const login = state.mode === "self" ? "" : loginBlock(state, shown, disabled);
  return html`${header(title)}
<form class="dialog-content" data-person-form novalidate>
${errorBox(state.error)}
${pictureBlock(state, disabled)}
<div class="field"><label class="field-label" for="person-name">${S.name}</label><input id="person-name" class="text-input" type="text" data-field="name" value="${form.name}" required autocomplete="off" aria-required="true"${nameProblem ? html` aria-invalid="true"` : ""} aria-describedby="person-name-problem" ${disabled}><p class="field-error" id="person-name-problem" aria-live="polite">${problemText(nameProblem) ?? ""}</p></div>
${same
    ? html`<div class="field same-name"><p class="field-hint" id="person-same">${S.sameName(form.name.trim())}</p>${checkbox("person-confirm-same", "confirmSame", S.sameNameConfirm, form.confirmSame, disabled)}${shown === "same_name" ? html`<p class="field-error" role="alert">${S.problems.same_name}</p>` : ""}</div>`
    : ""}
${state.mode === "self" ? html`<p class="field-hint">${S.selfNote}</p>` : trackerChoices(state, disabled)}
${login}
</form>
<footer class="dialog-footer">${deletable ? html`<button type="button" class="button plain danger footer-start" data-dlg="delete" ${disabled}>${S.delete}</button>` : ""}<button type="button" class="button plain" data-dlg="close" ${saving ? html`disabled` : ""}>${S.cancel}</button><button type="button" class="button accent" data-dlg="submit" ${ready && !state.pending ? "" : html`disabled`}${saving ? html` aria-busy="true"` : ""}>${primary}</button></footer>`;
}

// Delete, inside the same dialog: Home Assistant's own confirmation wording.
export function renderDeleteView(state) {
  const deleting = state.pending === "delete";
  return html`${header(S.deleteTitle)}
<div class="dialog-content">${errorBox(state.error)}<p>${S.deleteConfirm(state.entry?.name ?? "")}</p>${state.account?.linked ? html`<p class="field-hint">${S.deleteKeepsAccount}</p>` : ""}</div>
<footer class="dialog-footer"><button type="button" class="button plain" data-dlg="delete-back" ${deleting ? html`disabled` : ""}>${S.cancel}</button><button type="button" class="button accent danger-fill" data-dlg="delete-confirm" ${deleting ? html`disabled aria-busy="true"` : ""}>${deleting ? S.deleting : S.delete}</button></footer>`;
}

// Dialog additions to the shared Area dialog style: check lists and the Delete action.
export const PERSON_DIALOG_STYLE = `
.checks { list-style: none; margin: 4px 0 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
label.check { display: flex; align-items: flex-start; gap: 10px; min-height: 40px; cursor: pointer; }
label.check input { width: 18px; height: 18px; margin: 3px 0 0; flex: none; }
label.check .option-secondary { display: block; }
fieldset.field { border: none; margin: 0; padding: 0; min-width: 0; }
.login .field-label { margin: 0 0 4px; }
.login-fields { display: flex; flex-direction: column; gap: 4px; margin-top: 8px; }
.dialog-footer .footer-start { margin-right: auto; }
.button.danger-fill { background: var(--error-color, #db4437); color: var(--text-primary-color, #fff); }
`;
