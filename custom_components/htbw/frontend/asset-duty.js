// The care an Asset needs again and again, and each time it was given (DL-334). Pure functions, as
// in assets.js.

import { papersOf } from "./asset-docs.js";
import { moneyText, typedField } from "./asset-worth.js";
import { domId, dropButton, footer, option, selectField, shownValue, textField, webHost } from "./assets.js";
import { dayText } from "./days.js";
import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const D = STRINGS.assets.duties;
const C = STRINGS.assets.cards;
const UNITS = ["days", "weeks", "months", "years"];

export function everyText(every) {
  return every ? D.every(every.count, every.unit) : D.once;
}

// How it stands in words; the color never says it alone.
export function dutyStands({ condition, due }) {
  return D.stands[condition](due ? dayText(due) : "");
}

const pill = (duty) => html`<span class="asset-status" data-duty="${duty.condition}">${dutyStands(duty)}</span>`;

function visitLine(one) {
  const parts = one.kind === "waived" ? [D.skipped] : [one.by, one.condition, one.cost ? moneyText(one.cost, one.currency) : ""];
  return html`<strong>${dayText(one.date)}</strong>${parts.filter(Boolean).map((part) => ` · ${part}`)}${one.notes ? html`<p class="subject-meta">${one.notes}</p>` : ""}`;
}

// What editing a duty puts in the form.
export function dutyDraft(duty) {
  const { id = "", name, every, first, who, notes } = duty;
  const fields = { id, name, count: every ? String(every.count) : "", unit: every?.unit ?? "", first: first ?? "", who: who ?? "", notes: notes ?? "" };
  return Object.fromEntries(Object.entries(fields).map(([key, value]) => [`f:duty:${key}`, value]));
}

// Whether the form says anything else than what is kept.
export function dutyDiffers(asset, form) {
  const held = asset.duties.find((one) => one.id === form.id);
  return !held || Object.entries(dutyDraft(held)).some(([field, value]) => String(form[field.slice(7)] ?? "") !== value);
}

function dutyItem(asset, duty, off) {
  const action = (name, label, text) => html`<button type="button" class="button plain" data-action="${name}" data-id="${duty.id}" aria-label="${label(duty.name)}"${off}>${text}</button>`;
  const done = duty.done.length
    ? html`<details class="limit-more"><summary>${D.times(duty.done.length)}</summary><ul class="references plain">${duty.done.map((one) => html`<li>${visitLine(one)}${papersOf(asset, `${duty.id}/${one.id}`)} ${dropButton("visit", `${duty.id}/${one.id}`, D.dropVisitLabel(duty.name, dayText(one.date)), off)}</li>`)}</ul></details>`
    : "";
  const waiting = duty.condition !== "finished";
  return html`<li data-asset-duty="${duty.id}"><p><strong>${duty.name}</strong> · ${everyText(duty.every)}${duty.who ? ` · ${duty.who}` : ""}</p><p>${pill(duty)}</p>${duty.notes ? html`<p class="subject-meta">${duty.notes}</p>` : ""}${done}<p>${waiting ? action("asset-duty-done", D.doneLabel, D.doneToday) : ""} ${waiting && duty.due && duty.every ? action("asset-duty-skip", D.skipLabel, D.skip) : ""} ${action("asset-duty-edit", D.editLabel, D.edit)} ${dropButton("duty", duty.id, D.dropLabel(duty.name), off)}</p></li>`;
}

function ideas(asset, edit, state, off) {
  if (!asset.edit.can_research) return "";
  const R = STRINGS.assets.research;
  const { details } = asset;
  const needs = details.maker || details.model || details.materials ? "" : R.needs;
  const lines = state?.lines;
  const found = lines
    ? html`<p role="status" data-asset-ideas tabindex="-1">${lines.length ? D.review : R.none}</p><ul class="references plain asset-proposal">${lines.map((one, index) => {
        const host = one.source ? webHost(one.source) : null;
        return html`<li><p><strong>${one.name}</strong> · ${everyText(one.every)}</p>${one.notes ? html`<p>${one.notes}</p>` : ""}<p class="subject-meta">${host ? html`<a href="${one.source}" target="_blank" rel="noopener noreferrer">${R.source(host)}</a>` : R.noSource}</p><p><button type="button" class="button outlined" data-action="asset-duty-use" data-index="${index}" aria-label="${D.useLabel(one.name)}"${off}>${D.use}</button></p></li>`;
      })}</ul>`
    : "";
  const error = state?.error ? html`<p class="notice" role="alert" data-asset-ideas-error tabindex="-1">${STRINGS.assets.errors[state.error] ?? STRINGS.assets.errors.research_failed}</p>` : "";
  return html`<h3>${D.ideas}</h3>${state?.pending ? html`<p role="status">${R.working}</p>` : ""}${error}${found}${needs ? html`<p class="subject-meta">${needs}</p>` : ""}<p><button type="button" class="button outlined" data-action="asset-duty-ideas"${needs || state?.pending || off ? html` disabled` : ""}>${lines ? D.suggestAgain : D.suggest}</button></p><p class="subject-meta">${D.sent}</p>`;
}

export function dutySetupCard(asset, edit, off, state = null) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const editing = at("f:duty:id");
  const number = html` min="1" max="999" step="1" inputmode="numeric"`;
  const unit = [["", D.noRepeat], ...UNITS.map((one) => [one, D.units[one]])].map(([id, name]) => option(id, name, at("f:duty:unit")));
  const chosen = [["", STRINGS.assets.notSaid], ...asset.duties.filter((one) => one.condition !== "finished").map((one) => [one.id, one.name])].map(([id, name]) => option(id, name, at("f:visit:duty")));
  const text = (field, label, max = 500) => textField(field, label, at(field), off, { max });
  const list = asset.duties.length ? html`<ul class="references plain">${asset.duties.map((one) => dutyItem(asset, one, off))}</ul>` : html`<p class="subject-meta">${D.none}</p>`;
  const stop = editing ? html` <p><button type="button" class="button plain" data-action="asset-cancel" data-card="duty"${off}>${D.stopEdit}</button></p>` : "";
  const visit = asset.duties.length
    ? html`<h3>${D.record}</h3><p class="subject-meta">${D.recordHelp}</p>${selectField("f:visit:duty", D.visit.duty, chosen, off)}${typedField("date", "f:visit:date", D.visit.date, at("f:visit:date"), off)}${text("f:visit:by", D.visit.by)}${text("f:visit:condition", D.visit.condition)}${typedField("number", "f:visit:cost", STRINGS.assets.worth.inCurrency(D.visit.cost, asset.edit.currency), at("f:visit:cost"), off, html` min="0" step="any" inputmode="decimal"`)}${text("f:visit:notes", D.visit.notes)}${footer(asset, edit, "visit", D.record, D.recordSave)}`
    : "";
  return overviewCard(
    "asset-duty-title",
    C.duty,
    D.intro,
    html`${list}<h3 id="asset-duty-form" tabindex="-1">${editing ? D.editing : D.add}</h3>${text("f:duty:name", D.fields.name, 120)}${typedField("number", "f:duty:count", D.fields.count, at("f:duty:count"), off, number)}${selectField("f:duty:unit", D.fields.unit, unit, off, D.repeatHelp)}${typedField("date", "f:duty:first", D.fields.first, at("f:duty:first"), off)}<p class="subject-meta">${D.firstHelp}</p>${text("f:duty:who", D.fields.who)}${text("f:duty:notes", D.fields.notes)}${footer(asset, edit, "duty", C.duty, editing ? STRINGS.assets.save : D.addSave)}${stop}${visit}${ideas(asset, edit, state, off)}`,
  );
}

export function dutyOverviewCard(asset, link) {
  if (!asset.duties.length) return "";
  const rows = asset.duties.map((one) => statusRow(one.name, html`<div>${pill(one)}<p class="subject-meta">${[everyText(one.every), one.last ? D.lastDone(dayText(one.last)) : D.neverDone].join(" · ")}</p></div>`));
  return overviewCard("asset-duty-title", C.duty, "", html`<dl class="setup-rows">${rows}</dl>`, link);
}
