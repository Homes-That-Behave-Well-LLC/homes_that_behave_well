// Who has an Asset while it is away, and how it came back (DL-336). Pure functions, as in assets.js.

import { custodyPaper, paperFields, papersOf } from "./asset-docs.js";
import { typedField } from "./asset-worth.js";
import { dropButton, footer, option, selectField, shownValue, textField } from "./assets.js";
import { dayText } from "./days.js";
import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const K = STRINGS.assets.custody;
const C = STRINGS.assets.cards;
const TEXTS = ["purpose", "location", "insured_by", "agreement", "condition", "notes"];

// Said in words; who has it isn't part of it.
export function awayText(away) {
  if (!away) return K.here;
  const until = away.expected ? (away.late ? K.late : K.back)(dayText(away.expected)) : K.noReturn;
  return `${K.since(dayText(away.since))} ${until}`;
}

// Gray while it isn't checked out: that says nothing about how it is.
const pill = (away) => html`<span class="asset-status" data-duty="${away ? (away.late ? "overdue" : "due") : "unknown"}">${away ? (away.late ? K.states.late : K.states.out) : K.states.here}</span>`;

// What changing a period puts in the form.
export function custodyDraft(one) {
  const fields = { id: one.id, holder: one.holder, begin: one.begin, expected: one.expected ?? "", ...Object.fromEntries(TEXTS.map((key) => [key, one[key] ?? ""])) };
  return Object.fromEntries(Object.entries(fields).map(([key, value]) => [`f:custody:${key}`, value]));
}

// Whether the form says anything else than what is kept, or anything at all for a new one.
export function custodyDiffers(asset, form) {
  const held = asset.custody.periods.find((one) => one.id === form.id);
  return held ? Boolean(form.papers) || Object.entries(custodyDraft(held)).some(([field, value]) => String(form[field.slice(10)] ?? "") !== value) : Object.values(form).some(Boolean);
}

function periodItem(asset, one, off) {
  const end = one.closed ? K.ended[one.closed.outcome](dayText(one.closed.end)) : one.expected ? K.back(dayText(one.expected)) : K.noReturn;
  const more = TEXTS.filter((key) => one[key]).map((key) => html`<li>${K.fields[key]}: ${one[key]}</li>`);
  const back = one.closed ? ["condition", "notes"].filter((key) => one.closed[key]).map((key) => html`<li>${K.checkin[key]}: ${one.closed[key]}</li>`) : [];
  return html`<li data-asset-period="${one.id}"><p class="document-head"><span><strong>${one.holder}</strong> · ${K.from(dayText(one.begin))} · ${end}</span><button type="button" class="button plain" data-action="asset-custody-edit" data-id="${one.id}" aria-label="${K.editLabel(one.holder, dayText(one.begin))}"${off}>${K.edit}</button> ${dropButton("custody", one.id, K.dropLabel(one.holder, dayText(one.begin)), off)}</p>${more.length || back.length ? html`<ul class="references plain subject-meta">${more}${back}</ul>` : ""}${papersOf(asset, custodyPaper(one.id))}</li>`;
}

export function custodySetupCard(asset, edit, off) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const { away, periods } = asset.custody;
  const editing = Boolean(at("f:custody:id"));
  const text = (form, words, key, max = 500) => textField(`f:${form}:${key}`, words[key], at(`f:${form}:${key}`), off, { max });
  const date = (form, words, key) => typedField("date", `f:${form}:${key}`, words[key], at(`f:${form}:${key}`), off);
  const papers = (form) => paperFields(asset, form, at(`f:${form}:papers`) || [], off);
  const outcomes = Object.entries(K.outcomes).map(([id, name]) => option(id, name, at("f:checkin:outcome") || "returned"));
  const checkin = away
    ? html`<h3>${K.checkIn}</h3>${date("checkin", K.checkin, "end")}${selectField("f:checkin:outcome", K.checkin.outcome, outcomes, off)}${text("checkin", K.checkin, "condition")}${papers("checkin")}${text("checkin", K.checkin, "notes")}${footer(asset, edit, "checkin", K.checkIn, K.checkIn)}`
    : "";
  const stop = editing ? html` <p><button type="button" class="button plain" data-action="asset-cancel" data-card="custody"${off}>${K.stopEdit}</button></p>` : "";
  const form = !away || editing
    ? html`<h3 id="asset-custody-form" tabindex="-1">${editing ? K.editing : K.checkOut}</h3>${text("custody", K.fields, "holder", 120)}${date("custody", K.fields, "begin")}${date("custody", K.fields, "expected")}${TEXTS.map((key) => html`${text("custody", K.fields, key)}${key === "agreement" ? papers("custody") : ""}`)}${footer(asset, edit, "custody", C.custody, editing ? STRINGS.assets.save : K.checkOut)}${stop}`
    : "";
  return overviewCard(
    "asset-custody-title",
    C.custody,
    K.intro,
    html`<p>${pill(away)}</p><p>${awayText(away)}</p>${checkin}${form}${periods.length ? html`<h3>${K.history}</h3><ul class="references plain">${periods.map((one) => periodItem(asset, one, off))}</ul>` : ""}`,
  );
}

export function custodyOverviewCard(asset, link) {
  const { away, periods = [] } = asset.custody;
  if (!away && !periods.length) return "";
  const [latest] = periods;
  const rows = [statusRow(K.now, html`<div>${pill(away)}<p class="subject-meta">${awayText(away)}</p></div>`), away && latest ? statusRow(K.fields.holder, html`<span class="setup-value">${[latest.holder, latest.location].filter(Boolean).join(" · ")}</span>`) : ""];
  return overviewCard("asset-custody-title", C.custody, "", html`<dl class="setup-rows">${rows}</dl>`, link);
}
