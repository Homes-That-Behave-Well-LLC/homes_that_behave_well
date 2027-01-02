// The documents of an Asset: papers kept for it, and links (DL-335). Pure functions, as in
// assets.js. Whoever can't change Assets is only ever given the shared ones.

import { PHOTOS_MAX } from "./asset-photo.js";
import { typedField } from "./asset-worth.js";
import { domId, dropButton, footer, option, outcome, selectField, shownValue, textField } from "./assets.js";
import { dayText } from "./days.js";
import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const P = STRINGS.assets.documents;
const C = STRINGS.assets.cards;
// As the backend accepts them (asset_documents.py), which looks inside each file too.
export const FILE_MAX = 25 * 1024 * 1024;
const ACCEPT = ".pdf,.jpg,.jpeg,.png,.webp,.heic,.txt,.csv,.docx,.xlsx,.pptx,.odt,.ods,.doc,.xls";

function sizeText(bytes) {
  return bytes < 1024 * 1024 ? P.kilobytes(Math.max(1, Math.round(bytes / 1024))) : P.megabytes((bytes / 1024 / 1024).toFixed(1));
}

// What editing a document puts in the form.
export function documentDraft(one) {
  const fields = { id: one.id, title: one.title, type: one.type, date: one.date ?? "", notes: one.notes ?? "", link: one.link ?? "", visit: one.visit ?? "", shared: one.shared };
  return Object.fromEntries(Object.entries(fields).map(([key, value]) => [`f:document:${key}`, value]));
}

// Whether the form says anything else than what is kept, or anything at all for a new one.
export function documentDiffers(asset, form) {
  const held = asset.documents.find((one) => one.id === form.id);
  return held
    ? Object.entries(documentDraft(held)).some(([field, value]) => String(form[field.slice(11)] ?? "") !== String(value))
    : Object.values(form).some(Boolean);
}

// A document is a file or a link; one that is changed already has its own.
export const documentReady = (form) => !form || Boolean(form.id || form.upload || form.link);

function openLink(one, off = "") {
  if (one.link) {
    return html`<a href="${one.link}" target="_blank" rel="noopener noreferrer">${one.title}</a>`;
  }
  return one.available
    ? html`<button type="button" class="button plain document-open" data-action="asset-document-open" data-id="${one.id}" aria-label="${P.openLabel(one.title)}"${off}>${one.title}</button>`
    : html`<strong>${one.title}</strong>`;
}

const about = (one) => [P.types[one.type], one.date ? dayText(one.date) : "", one.file ? sizeText(one.file.size) : P.isLink].filter(Boolean).join(" · ");
const away = (one) => (one.available ? "" : html`<p class="subject-meta">${P.away}</p>`);

// The care visits and check-outs a document can belong to, the newest first.
function visits(asset) {
  const care = asset.duties.flatMap((duty) => duty.done.map((one) => ({ id: `${duty.id}/${one.id}`, name: STRINGS.assets.duties.on(duty.name, dayText(one.date)), date: one.date })));
  const out = (asset.custody.periods ?? []).map((one) => ({ id: custodyPaper(one.id), name: P.checkedOut(one.holder, dayText(one.begin)), date: one.begin }));
  return [...care, ...out]
    .sort((a, b) => b.date.localeCompare(a.date));
}

// What a paper of a check-out belongs to, as asset_documents.py keeps it.
export const custodyPaper = (id) => `custody/${id}`;

// The forms that files can come with, and what each file starts as.
export const PAPER_FORMS = Object.freeze({ visit: "receipt", custody: "agreement", checkin: "condition", photos: "photo" });
const PAPERS_MAX = 10; // as in asset_documents.py

export const fileTitle = (name) => name.replace(/\.[^.]*$/, "").slice(0, 120) || name.slice(0, 120);

// The files chosen so far with these added.
export function papersWith(form, papers, files) {
  return [...papers, ...[...files].map((file) => ({ file, type: PAPER_FORMS[form] }))].slice(0, form === "photos" ? PHOTOS_MAX : PAPERS_MAX);
}

// The files that come with a visit, a check-out or a check-in that is being recorded (DL-337, DL-338).
export function paperFields(asset, form, papers, off) {
  const words = P.paperForms[form];
  const id = domId(`f:${form}:papers`);
  if (!asset.edit.storage) {
    return html`<p class="subject-meta">${words.noStorage}</p>`;
  }
  const rows = papers.map(
    ({ file, type }, index) => html`<li class="document-head"><span>${P.chosen(file.name, sizeText(file.size))}</span> <select class="care-select" data-asset-paper="${index}" data-form="${form}" id="${id}-${index}" aria-label="${P.paperType(file.name)}"${off}>${Object.entries(P.types).map(([key, name]) => option(key, name, type))}</select> <button type="button" class="button plain" data-action="asset-paper-drop" data-form="${form}" data-index="${index}" aria-label="${P.dropLabel(file.name)}"${off}>${STRINGS.assets.drop}</button></li>`,
  );
  const choose = papers.length < PAPERS_MAX ? html`<div class="field-row asset-field"><label for="${id}">${words.add}</label><input type="file" multiple id="${id}" accept="${ACCEPT}" data-asset-papers="${form}" aria-describedby="${id}-help"${off}></div>` : "";
  return html`${choose}<p class="subject-meta" id="${id}-help">${words.help}</p>${papers.length ? html`<ul class="references plain">${rows}</ul>` : ""}`;
}

// The papers of one care visit, by title.
export function papersOf(asset, visit) {
  const papers = asset.documents.filter((one) => one.visit === visit);
  return papers.length ? html`<p class="subject-meta">${P.papers}: ${papers.map((one, index) => html`${index ? ", " : ""}${openLink(one)}`)}</p>` : "";
}

function documentItem(asset, one, off) {
  const visit = one.visit ? visits(asset).find((v) => v.id === one.visit)?.name : "";
  return html`<li data-asset-document="${one.id}"><p class="document-head"><span>${openLink(one, off)}</span><button type="button" class="button plain" data-action="asset-document-edit" data-id="${one.id}" aria-label="${P.editLabel(one.title)}"${off}>${P.edit}</button> ${dropButton("document", one.id, P.dropLabel(one.title), off)}</p><p class="subject-meta">${[about(one), one.shared ? P.isShared : P.isPrivate, visit].filter(Boolean).join(" · ")}</p>${one.notes ? html`<p class="subject-meta">${one.notes}</p>` : ""}${away(one)}</li>`;
}

// Choosing a file, or why that isn't possible; a link always is.
function source(asset, at, off) {
  const editing = asset.documents.find((one) => one.id === at("f:document:id"));
  const link = typedField("url", "f:document:link", P.fields.link, at("f:document:link"), off, html` maxlength="500"`);
  if (editing) {
    return editing.file ? html`<p class="subject-meta">${P.keepsFile(editing.file.name)}</p>` : link;
  }
  const chosen = at("f:document:upload");
  const id = domId("f:document:upload");
  const file = asset.edit.storage
    ? html`<div class="field-row asset-field"><label for="${id}">${P.fields.file}</label><input type="file" id="${id}" accept="${ACCEPT}" data-asset-file aria-describedby="${id}-help"${off}></div>${chosen ? html`<p role="status">${P.chosen(chosen.name, sizeText(chosen.size))}</p>` : ""}<p class="subject-meta" id="${id}-help">${P.fileHelp}</p>`
    : html`<p class="notice">${P.noStorage}</p>`;
  return html`${file}${chosen ? "" : html`${link}<p class="subject-meta">${P.linkHelp}</p>`}`;
}

export function documentSetupCard(asset, edit, off) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const editing = Boolean(at("f:document:id"));
  const list = asset.documents.length ? html`<ul class="references plain">${asset.documents.map((one) => documentItem(asset, one, off))}</ul>` : html`<p class="subject-meta">${P.none}</p>`;
  const types = Object.entries(P.types).map(([id, name]) => option(id, name, at("f:document:type") || "other"));
  const held = visits(asset);
  const visit = held.length ? selectField("f:document:visit", P.fields.visit, [["", P.noVisit], ...held.map((v) => [v.id, v.name])].map(([id, name]) => option(id, name, at("f:document:visit"))), off) : "";
  const shared = domId("f:document:shared");
  const stop = editing ? html` <p><button type="button" class="button plain" data-action="asset-cancel" data-card="document"${off}>${P.stopEdit}</button></p>` : "";
  return overviewCard(
    "asset-document-title",
    C.document,
    P.intro,
    html`${list}<h3 id="asset-document-form" tabindex="-1">${editing ? P.editing : P.add}</h3>${source(asset, at, off)}${textField("f:document:title", P.fields.title, at("f:document:title"), off, { max: 120 })}${selectField("f:document:type", P.fields.type, types, off)}${typedField("date", "f:document:date", P.fields.date, at("f:document:date"), off)}${textField("f:document:notes", P.fields.notes, at("f:document:notes"), off, { max: 500 })}${visit}<label class="limit-na" for="${shared}"><input type="checkbox" id="${shared}" data-asset-check="f:document:shared" aria-describedby="${shared}-help"${at("f:document:shared") === true ? html` checked` : ""}${off}> <span>${P.fields.shared}</span></label><p class="subject-meta" id="${shared}-help">${P.sharedHelp}</p>${footer(asset, edit, "document", C.document, editing ? STRINGS.assets.save : P.add)}${stop}`,
  );
}

export function documentOverviewCard(asset, link, edit = null) {
  if (!asset.documents.length) return "";
  const rows = asset.documents.map((one) => statusRow(P.types[one.type], html`<div>${openLink(one)}<p class="subject-meta">${[one.date ? dayText(one.date) : "", one.file ? sizeText(one.file.size) : P.isLink].filter(Boolean).join(" · ")}</p>${away(one)}</div>`));
  return overviewCard("asset-document-title", C.document, "", html`${edit?.error?.card === "document" ? outcome(edit, "document") : ""}<dl class="setup-rows">${rows}</dl>`, link);
}
