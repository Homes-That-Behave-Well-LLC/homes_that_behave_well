// Research about an Asset, with photos of it, for one that is there and one that is being added
// (DL-324, DL-339). An AI only suggests: what is used goes into the page's unsaved input.

import { typedField, moneyText } from "./asset-worth.js";
import { domId, longField, suggestionDraft, textField, typeName, webHost } from "./assets.js";
import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.assets;
const R = T.research;
export const PHOTOS = "f:photos:papers";
export const PHOTOS_MAX = 4; // as in asset_photo.py
const LONGEST = 1600; // pixels; enough to read a label
const LONG = ["detail:maker_about", "description:guest", "description:owner"];
// Of its details, those that are sent (asset_research.py).
export const SENT = ["maker", "model", "year", "materials", "serial_number"];
const ANSWERS_MAX = 12; // as there

// What the AI gets: smaller, and redrawn, so nothing a camera adds to a picture is in it.
export async function smallCopy(file) {
  try {
    const picture = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, LONGEST / Math.max(picture.width, picture.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(picture.width * scale));
    canvas.height = Math.max(1, Math.round(picture.height * scale));
    const drawing = canvas.getContext("2d");
    drawing.fillStyle = "#fff";
    drawing.fillRect(0, 0, canvas.width, canvas.height);
    drawing.drawImage(picture, 0, 0, canvas.width, canvas.height);
    picture.close?.();
    const copy = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
    return new File([copy], "photo.jpg", { type: "image/jpeg" });
  } catch {
    throw { code: "asset_photo" };
  }
}

export const photosOf = (draft) => draft?.[PHOTOS] || [];

// The chosen photos as they are shown in the list. A file keeps its address while it is chosen.
const previews = new Map();

function previewOf(file) {
  if (!previews.has(file)) {
    let url = null;
    try {
      url = /\.(jpe?g|png|webp|gif)$/i.test(file.name) ? URL.createObjectURL(file) : null;
    } catch {
      // It is listed by its name.
    }
    previews.set(file, url);
  }
  return previews.get(file);
}

export function releasePreviews(draft) {
  const chosen = new Set(photosOf(draft).map(({ file }) => file));
  for (const [file, url] of previews) {
    if (!chosen.has(file)) {
      if (url) URL.revokeObjectURL(url);
      previews.delete(file);
    }
  }
}

const previewShown = (file) => (previewOf(file) ? html`<img class="photo-preview" src="${previewOf(file)}" alt="">` : "");

function photoFields(draft, storage, off) {
  const photos = photosOf(draft);
  const id = domId(PHOTOS);
  const choose = photos.length < PHOTOS_MAX ? html`<div class="field-row asset-field"><label for="${id}">${R.photos.add}</label><input type="file" multiple id="${id}" accept="image/*" data-asset-papers="photos" aria-describedby="${id}-help"${off}></div>` : "";
  const rows = photos.map(({ file }, index) => html`<li class="document-head photo-row"><span class="photo-chosen">${previewShown(file)}<span>${R.photos.chosen(file.name)}</span></span> <button type="button" class="button plain" data-action="asset-paper-drop" data-form="photos" data-index="${index}" aria-label="${R.photos.dropLabel(file.name)}"${off}>${T.drop}</button></li>`);
  return html`${choose}<p class="subject-meta" id="${id}-help">${R.photos.help} ${storage ? R.photos.kept : R.photos.notKept}</p>${rows.length ? html`<ul class="references plain">${rows}</ul>` : ""}`;
}

function nameOf(field) {
  const [kind, key] = field.split(":");
  return { name: T.name, type: T.type, value: R.estimate, detail: T.details[key], description: R.description(T.descriptions[key]), worth: T.worth.about[key] }[kind];
}

function shownSuggestion(one, { types, currency }) {
  if (one.field === "type") {
    const type = types.find((t) => t.type === one.value);
    return typeName(one.value, type?.name);
  }
  return one.field === "value" ? R.about(moneyText(one.value, currency)) : one.value;
}

// On the Add page there is no card for it yet, so what is used can be changed right here.
function usedHere(field, name, draft, currency, off) {
  if (field === "value") {
    return html`${typedField("number", "f:value:amount", T.worth.inCurrency(name, currency), draft["f:value:amount"], off, html` min="0" step="any" inputmode="decimal"`)}${textField("f:value:notes", T.worth.value.notes, draft["f:value:notes"], off, { max: 500 })}`;
  }
  return LONG.includes(field) ? longField(field, name, draft[field], off) : textField(field, name, draft[field], off, { max: field === "worth:from" ? 500 : 200 });
}

// ``holds(field, value)`` says whether the page's input has it. ``here`` is the Add page.
function suggestionRow(one, index, { holds, draft, here, view, off }) {
  const { field, source } = one;
  const name = nameOf(field);
  const inForm = here && (field === "name" || field === "type");
  const wanted = Object.entries(suggestionDraft(one));
  // One that came later for what was used already is only offered instead of it.
  const used = here && !inForm && !one.again ? wanted.every(([key]) => draft[key] !== undefined) : wanted.every(([key, value]) => holds(key, value));
  const host = source ? webHost(source) : null;
  const link = host ? html`<a href="${source}" target="_blank" rel="noopener noreferrer">${R.source(host)}</a>` : field === "name" || field === "type" ? "" : R.noSource;
  const instead = one.again || one.replaces;
  const from = link || one.reason || instead ? html`<p class="subject-meta">${[instead && !used ? R.replaces : "", one.reason].filter(Boolean).map((part) => html`${part} `)}${link}</p>` : "";
  const card = { detail: T.cards.details, description: T.cards.told, value: T.cards.worth, worth: T.cards.worth }[field.split(":")[0]];
  const discard = html`<button type="button" class="button plain" data-action="asset-discard" data-index="${index}" aria-label="${R.discardLabel(name)}"${off}>${R.discard}</button>`;
  if (used && here && !inForm) {
    return html`<li><div data-asset-used="${index}" tabindex="-1" role="group" aria-label="${name}">${usedHere(field, name, draft, view.currency, off)}</div><div class="document-head"><div>${from}</div>${discard}</div></li>`;
  }
  const choice = used
    ? html`<span role="status" class="subject-meta" data-asset-used="${index}" tabindex="-1">${inForm ? R.usedAbove : R.used(card)}</span>`
    : html`<button type="button" class="button outlined" data-action="asset-use" data-index="${index}" aria-label="${R.useLabel(name)}"${off}>${instead ? R.useInstead : R.use}</button> ${discard}`;
  return html`<li><div class="document-head"><span><strong>${name}:</strong> ${shownSuggestion(one, view)}</span>${choice}</div>${from}</li>`;
}

function results(research, rows) {
  if (research?.pending) {
    return html`<p role="status">${R.working}</p>`;
  }
  const error = research?.error ? html`<p class="notice" role="alert" data-asset-research tabindex="-1">${T.errors[research.error] ?? T.errors.research_failed}</p>` : "";
  if (!research?.found) {
    return error;
  }
  const line = rows.length ? `${R.found(rows.length)}. ${R.check}` : research.discarded ? R.allDone : R.none;
  return html`${error || html`<p role="status" data-asset-research tabindex="-1">${line}</p>`}${rows.length ? html`<ul class="references plain suggestions">${rows}</ul>` : ""}`;
}

const button = (research, blocked) => html`<p><button type="button" class="button outlined" data-action="asset-research"${blocked ? html` disabled` : ""}>${research?.found ? R.again : R.start}</button></p>`;

// What the AI would like to know, and what it was told (DL-340). Answers are only for asking again.
function questions(research, off) {
  const { questions: asked = [], replies = {}, answers = [] } = research ?? {};
  if (research?.pending || (!asked.length && !answers.length)) {
    return "";
  }
  const told = answers.length ? html`<h4>${R.told}</h4><ul class="references plain">${answers.map((one) => html`<li>${one.question} <strong>${one.answer}</strong></li>`)}</ul>` : "";
  const fields = asked.map((question, index) => html`<div class="concierge-field"><label class="setup-label" for="asset-answer-${index}">${question}</label><input type="text" id="asset-answer-${index}" class="answer" maxlength="500" autocomplete="off" data-asset-answer="${index}" value="${replies[question] ?? ""}"${off}></div>`);
  const send = asked.length ? html`<p><button type="button" class="button outlined" data-action="asset-answer"${hasReplies(research) && !off ? "" : html` disabled`}>${R.sendAnswers}</button></p>` : "";
  return html`${asked.length ? html`<h4>${R.questions}</h4><p class="subject-meta">${R.questionsHelp}</p>${fields}${send}` : ""}${told}`;
}

export const hasReplies = (research) => Object.values(research?.replies ?? {}).some((one) => one.trim());

// Everything that was answered so far, the newest last.
export function answersOf(research) {
  const now = Object.entries(research?.replies ?? {}).map(([question, answer]) => ({ question, answer: answer.trim() })).filter((one) => one.answer);
  return [...(research?.answers ?? []), ...now].slice(-ANSWERS_MAX);
}

// The new suggestions with those that are used on the Add page already, which stay there.
export function suggestionsWith(before, draft, suggestions) {
  const kept = (before ?? []).filter((one) => one.field !== "name" && one.field !== "type" && !one.again && Object.keys(suggestionDraft(one)).every((field) => draft?.[field] !== undefined));
  const fresh = suggestions
    .map((one) => (kept.some((held) => held.field === one.field) ? { ...one, again: true } : one))
    .filter((one) => !one.again || draft[one.field === "value" ? "f:value:amount" : one.field] !== one.value);
  return [...kept, ...fresh];
}

// ``research``: { pending, error: code, found: [{ field, value, source, reason }], discarded,
// questions: [text], replies: { question: text }, answers: [{ question, answer }] }.
// ``needs`` is why it can't be asked yet; ``sent`` says what an Asset that is there tells the AI.
export function researchThis({ research, edit, view, storage, photos, here, holds, needs, intro, sent = "", after = "" }) {
  const draft = edit?.draft ?? {};
  const off = edit?.pending ? html` disabled` : "";
  const rows = (research?.found ?? []).map((one, index) => suggestionRow(one, index, { holds, draft, here, view, off }));
  const blocked = needs || research?.pending || edit?.pending;
  const known = html`${textField("about", R.known, draft.about ?? "", off, { max: 500 })}<p class="subject-meta">${R.knownHelp}</p>`;
  return overviewCard(
    "asset-research-title",
    R.title,
    intro,
    html`${photos ? photoFields(draft, storage, off) : ""}${known}${sent ? html`<p class="subject-meta">${sent}</p>` : ""}<p class="subject-meta" data-asset-research-needs${needs ? "" : html` hidden`}>${needs}</p>${button(research, blocked)}${results(research, rows)}${questions(research, off)}${after}`,
  );
}

// Whether there is anything to ask about while an Asset is being added.
export const researchable = (draft) => Boolean(draft?.name?.trim() || draft?.about?.trim() || photosOf(draft).length);

// What was typed on the page, for the AI: ``making`` is the Add page, where the name is sent too.
export function researchSaid(draft, making) {
  const typed = (field) => (draft?.[field] ?? "").trim();
  const details = Object.fromEntries(SENT.map((key) => [key, typed(`detail:${key}`)]).filter(([, value]) => value));
  return Object.fromEntries(Object.entries({ name: making ? typed("name") : "", about: typed("about"), details: Object.keys(details).length ? details : "" }).filter(([, value]) => value));
}
