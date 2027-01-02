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
const LONG = ["detail:maker_about", "description:guest"];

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

function photoFields(draft, storage, off) {
  const photos = photosOf(draft);
  const id = domId(PHOTOS);
  const choose = photos.length < PHOTOS_MAX ? html`<div class="field-row asset-field"><label for="${id}">${R.photos.add}</label><input type="file" multiple id="${id}" accept="image/*" data-asset-papers="photos" aria-describedby="${id}-help"${off}></div>` : "";
  const rows = photos.map(({ file }, index) => html`<li class="document-head"><span>${R.photos.chosen(file.name)}</span> <button type="button" class="button plain" data-action="asset-paper-drop" data-form="photos" data-index="${index}" aria-label="${R.photos.dropLabel(file.name)}"${off}>${T.drop}</button></li>`);
  return html`${choose}<p class="subject-meta" id="${id}-help">${R.photos.help} ${storage ? R.photos.kept : R.photos.notKept}</p>${rows.length ? html`<ul class="references plain">${rows}</ul>` : ""}`;
}

function nameOf(field) {
  const [kind, key] = field.split(":");
  return { name: T.name, type: T.type, value: R.estimate, detail: T.details[key], description: R.description(T.descriptions[key]) }[kind];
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
  return LONG.includes(field) ? longField(field, name, draft[field], off) : textField(field, name, draft[field], off);
}

// ``holds(field, value)`` says whether the page's input has it. ``here`` is the Add page.
function suggestionRow(one, index, { holds, draft, here, view, off }) {
  const { field, source } = one;
  const name = nameOf(field);
  const inForm = here && (field === "name" || field === "type");
  const wanted = Object.entries(suggestionDraft(one));
  const used = here && !inForm ? wanted.every(([key]) => draft[key] !== undefined) : wanted.every(([key, value]) => holds(key, value));
  const host = source ? webHost(source) : null;
  const link = host ? html`<a href="${source}" target="_blank" rel="noopener noreferrer">${R.source(host)}</a>` : field === "name" || field === "type" ? "" : R.noSource;
  const from = link || one.reason ? html`<p class="subject-meta">${one.reason ? html`${one.reason} ` : ""}${link}</p>` : "";
  const card = { detail: T.cards.details, description: T.cards.told, value: T.cards.worth }[field.split(":")[0]];
  const discard = html`<button type="button" class="button plain" data-action="asset-discard" data-index="${index}" aria-label="${R.discardLabel(name)}"${off}>${R.discard}</button>`;
  if (used && here && !inForm) {
    return html`<li><div data-asset-used="${index}" tabindex="-1" role="group" aria-label="${name}">${usedHere(field, name, draft, view.currency, off)}</div><div class="document-head"><div>${from}</div>${discard}</div></li>`;
  }
  const choice = used
    ? html`<span role="status" class="subject-meta" data-asset-used="${index}" tabindex="-1">${inForm ? R.usedAbove : R.used(card)}</span>`
    : html`<button type="button" class="button outlined" data-action="asset-use" data-index="${index}" aria-label="${R.useLabel(name)}"${off}>${R.use}</button> ${discard}`;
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

// ``research``: { pending, error: code, found: [{ field, value, source, reason }], discarded }.
// ``input`` has the page's own fields and what they hold; ``needs`` is why it can't be asked yet.
export function researchThis({ research, edit, view, storage, photos, here, holds, needs, intro, input = "", after = "" }) {
  const draft = edit?.draft ?? {};
  const off = edit?.pending ? html` disabled` : "";
  const rows = (research?.found ?? []).map((one, index) => suggestionRow(one, index, { holds, draft, here, view, off }));
  const blocked = needs || research?.pending || edit?.pending;
  return overviewCard(
    "asset-research-title",
    R.title,
    intro,
    html`${photos ? photoFields(draft, storage, off) : ""}${input}${needs ? html`<p class="subject-meta" data-asset-research-needs>${needs}</p>` : ""}${button(research, blocked)}${results(research, rows)}${after}`,
  );
}

// Whether there is anything to ask about while an Asset is being added.
export const researchable = (draft) => Boolean(draft?.name?.trim() || draft?.about?.trim() || photosOf(draft).length);

export const researchSaid = (draft) => ({ name: (draft?.name ?? "").trim(), about: (draft?.about ?? "").trim() });
