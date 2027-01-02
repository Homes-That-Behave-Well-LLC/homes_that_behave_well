// What was paid for an Asset, what it has been worth, and the list for an insurer (DL-333). Only
// whoever may change Assets is ever given it. Pure functions, as in assets.js.

import { domId, dropButton, footer, option, selectField, shownValue, textField, typeName } from "./assets.js";
import { dayText } from "./days.js";
import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";

const W = STRINGS.assets.worth;
const C = STRINGS.assets.cards;

export function moneyText(amount, currency) {
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(amount));
  } catch {
    return `${amount} ${currency}`.trim();
  }
}

export function typedField(type, field, label, value, off, more = "") {
  return html`<div class="field-row asset-field"><label for="${domId(field)}">${label}</label><input type="${type}" id="${domId(field)}" autocomplete="off" data-asset-field="${field}" value="${value}"${more}${off}></div>`;
}

const MONEY = html` min="0" step="any" inputmode="decimal"`;
const valueLine = (one) => html`<strong>${moneyText(one.amount, one.currency)}</strong> · ${dayText(one.date)} · ${[W.methods[one.method], one.by].filter(Boolean).join(", ")}${one.notes ? html`<p class="subject-meta">${one.notes}</p>` : ""}`;

export function worthSetupCard(asset, edit, off) {
  const at = (field) => shownValue(asset, edit?.draft, field);
  const currency = asset.worth.currency;
  return overviewCard(
    "asset-worth-title",
    C.worth,
    W.intro,
    html`${typedField("date", "worth:date", W.about.date, at("worth:date"), off)}${typedField("number", "worth:price", W.inCurrency(W.about.price, currency), at("worth:price"), off, MONEY)}${["from", "policy", "notes"].map((key) => textField(`worth:${key}`, W.about[key], at(`worth:${key}`), off, { max: 500 }))}${footer(asset, edit, "worth", C.worth)}<h3>${W.values}</h3>${
      asset.worth.values.length ? html`<ul class="references plain">${asset.worth.values.map((one) => html`<li>${valueLine(one)} ${dropButton("value", one.id, W.dropLabel(dayText(one.date)), off)}</li>`)}</ul>` : html`<p class="subject-meta">${W.noValues}</p>`
    }<h4>${W.add}</h4>${typedField("date", "f:value:date", W.value.date, at("f:value:date"), off)}${typedField("number", "f:value:amount", W.inCurrency(W.value.amount, currency), at("f:value:amount"), off, MONEY)}${selectField("f:value:method", W.value.method, [["", STRINGS.assets.notSaid], ...Object.entries(W.methods)].map(([id, name]) => option(id, name, at("f:value:method"))), off)}${["by", "notes"].map((key) => textField(`f:value:${key}`, W.value[key], at(`f:value:${key}`), off, { max: 500 }))}${footer(asset, edit, "value", W.add, W.add)}`,
  );
}

export function worthOverviewCard(asset, link) {
  const { about, values } = asset.worth ?? { about: {}, values: [] };
  const text = (value) => html`<span class="setup-value">${value}</span>`;
  const rows = [
    values.length ? statusRow(W.now, html`<div>${valueLine(values[0])}</div>`) : "",
    about.price || about.date || about.from ? statusRow(W.bought, text([about.price ? moneyText(about.price, about.currency) : "", about.date ? dayText(about.date) : "", about.from].filter(Boolean).join(" · "))) : "",
    about.policy ? statusRow(W.about.policy, text(about.policy)) : "",
    about.notes ? statusRow(W.about.notes, text(about.notes)) : "",
    values.length > 1 ? statusRow(W.before, html`<ul class="references plain">${values.slice(1).map((one) => html`<li>${valueLine(one)}</li>`)}</ul>`) : "",
  ].filter(Boolean);
  return rows.length ? overviewCard("asset-worth-title", C.worth, "", html`<dl class="setup-rows">${rows}</dl>`, link) : "";
}

// A spreadsheet reads a cell that starts with one of these as a formula.
function cell(value) {
  const text = String(value ?? "");
  const safe = /^[=+\-@\t\r]/.test(text) ? `'${text}` : text;
  return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

// One line for each Asset, with a heading; it starts with a mark by which Excel knows its letters.
export function insuranceCsv(rows) {
  const columns = Object.keys(W.columns);
  const shown = (row, key) => (key === "type" ? typeName(row.type, row.type_name) : key === "method" ? W.methods[row.method] ?? "" : row[key]);
  return `\ufeff${[Object.values(W.columns), ...rows.map((row) => columns.map((key) => shown(row, key)))].map((line) => line.map(cell).join(",")).join("\r\n")}\r\n`;
}
