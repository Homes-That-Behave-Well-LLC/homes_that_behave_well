// An Asset's care profile (DL-332): what doing well means for it and why each condition matters. The
// home's AI proposes lines; a person uses, changes or challenges each. Pure functions, as in assets.js.

import { assetChanges, domId, footer, rangeText, shownValue, webHost } from "./assets.js";
import { keepButton, onlyAdvice, otherLines } from "./asset-advice.js";
import { html } from "./html.js";
import { overviewCard, statusRow } from "./places.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const P = STRINGS.assets.profile;
const WELL = "well";
const WATER = "leak";
const OWN = ["danger_low", "danger_high", "weight", "hours"];

const nameOf = (purpose) => (purpose === WELL ? P.well : purpose === WATER ? STRINGS.assets.limits.water : capabilityLabel(purpose, null));

function sourceLink(source) {
  const host = source ? webHost(source) : null;
  return host ? html`<a href="${source}" target="_blank" rel="noopener noreferrer">${STRINGS.assets.research.source(host)}</a>` : "";
}

// A line as it would be saved: the AI's own words keep their source, a person's have none.
export function lineShown(asset, draft, purpose) {
  const text = String(shownValue(asset, draft, `why:${purpose}`)).trim();
  if (!text) return null;
  const held = asset.profile?.says[purpose];
  const used = draft?.[`ai:${purpose}`];
  if (used?.text === text) return { text, source: used.source, by: "ai" };
  return held?.text === text ? held : { text, source: null, by: "person" };
}

// What using one proposed line puts in the unsaved input.
export function proposalDraft({ purpose, why, source, limit }) {
  const says = { [`why:${purpose}`]: why, [`ai:${purpose}`]: { text: why, source } };
  if (purpose === WELL) return says;
  const applies = limit?.applies !== false;
  if (purpose === WATER || !applies) return { ...says, [`na:${purpose}`]: !applies };
  const values = ["low", "high", ...OWN].map((kind) => [`${kind}:${purpose}`, String(limit[kind] ?? "")]);
  return { ...says, [`na:${purpose}`]: false, [`unit:${purpose}`]: limit.unit, ...Object.fromEntries(values) };
}

const saysNo = (line) => line.purpose !== WATER && line.limit?.applies === false;

// Nobody said anything about this measure yet, on the page or saved.
const untouched = (asset, draft, purpose) => !shownValue(asset, draft, `na:${purpose}`) && ["low", "high", "why"].every((kind) => !String(shownValue(asset, draft, `${kind}:${purpose}`)).trim());

// What a new proposal marks as not applicable in the unsaved input (DL-340): what it says doesn't
// matter and what it recommended nothing for. What a person said stays, and so does water.
export function proposalMarks(asset, draft, { lines, rest = [] }) {
  const no = lines.filter((line) => saysNo(line) && untouched(asset, draft, line.purpose));
  const none = rest.filter((purpose) => untouched(asset, draft, purpose));
  return {
    marked: no.map((line) => line.purpose),
    draft: Object.assign({}, ...no.map(proposalDraft), ...none.map((purpose) => ({ [`na:${purpose}`]: true }))),
  };
}

// A proposed line in words: what was proposed, as it is shown and as it is sent with a challenge.
export function proposalText({ purpose, why, limit }) {
  if (purpose === WELL || (purpose === WATER && !limit)) return why;
  if (limit.applies === false) return `${P.noMatter} ${why}`;
  const danger = [limit.danger_low !== undefined ? P.dangerBelow(limit.danger_low, limit.unit) : "", limit.danger_high !== undefined ? P.dangerAbove(limit.danger_high, limit.unit) : ""];
  return [`${rangeText(limit)}.`, ...danger, limit.hours !== undefined ? P.hours(limit.hours) : "", why].filter(Boolean).join(" ");
}

// The lines to decide on first, then those that only say that a measure doesn't matter, and the
// measures without a line.
function proposedLines(asset, edit, proposal, off) {
  const { lines, others = [], marked = [], rest = [], unsure = [] } = proposal;
  const folded = lines.filter((line) => saysNo(line) && marked.includes(line.purpose));
  const list = (some) => html`<ul class="references plain asset-proposal">${some.map((line) => proposedLine(asset, edit, proposal, line, off))}</ul>`;
  const active = [proposal.open, proposal.pending, proposal.none, proposal.looked];
  const names = (some) => some.map(nameOf).join(", ");
  const na = (purpose) => Boolean(shownValue(asset, edit?.draft, `na:${purpose}`));
  const note = (words, some) => (some.length ? html`<p class="subject-meta">${words(names(some))}</p>` : "");
  return html`${list(lines.filter((line) => !folded.includes(line)))}${folded.length ? html`<details class="limit-more" data-asset-no-matter${folded.some((line) => active.includes(line.purpose)) ? html` open` : ""}><summary>${P.noneMatter(folded.length)}</summary>${list(folded)}</details>` : ""}${otherLines(asset, others, off)}${note(P.rest, rest.filter(na))}${note(P.keeps, rest.filter((purpose) => !na(purpose)))}${note(P.unsure, unsure)}`;
}

// ``proposal``: { pending: true | <condition>, error, lines, open: <condition>, objection, none,
// others: [{ name, range, why, source }] that BehavesWell has no measure for, rest and unsure:
// [<condition>] without a line, marked: [<condition>] that it marked N/A itself,
// looked: <condition> asked about again last }.
function proposedLine(asset, edit, proposal, line, off) {
  const { purpose } = line;
  const name = nameOf(purpose);
  const draft = proposalDraft(line);
  const used = Object.keys(draft).filter((field) => !field.startsWith("ai:")).every((field) => shownValue(asset, edit?.draft, field) === draft[field]);
  const open = proposal.open === purpose;
  const asking = proposal.pending === purpose;
  const box = `asset-objection-${purpose}`;
  const challenge = open
    ? html`<label class="setup-label" for="${box}">${P.objection}</label><textarea id="${box}" class="concierge-text" rows="2" maxlength="1000" aria-describedby="${box}-help" data-asset-objection${off}>${proposal.objection ?? ""}</textarea><p id="${box}-help" class="subject-meta">${P.objectionHelp}</p><p class="care-actions"><button type="button" class="button outlined" data-action="asset-challenge-send" data-purpose="${purpose}"${off || !String(proposal.objection ?? "").trim() ? html` disabled` : ""}>${P.askAgain}</button></p>`
    : "";
  const notes = [asking ? html`<p role="status">${P.thinking}</p>` : "", proposal.none === purpose ? html`<p class="notice" role="status">${P.nothingNew}</p>` : ""];
  const use = used ? html`<span role="status" data-asset-proposed-used="${purpose}" tabindex="-1">${P.used(STRINGS.assets.cards[purpose === WELL ? "profile" : "limits"])}</span>` : html`<button type="button" class="button outlined" data-action="asset-profile-use" data-purpose="${purpose}" aria-label="${P.useLabel(name)}"${off}>${P.use}</button>`;
  // Nothing in its place measures it, so a limit would only leave its status unknown (DL-342).
  const advice = onlyAdvice(asset, line);
  return html`<li data-asset-proposed="${purpose}" tabindex="-1"><p><strong>${name}:</strong> ${proposalText(line)}</p>${advice ? html`<p>${STRINGS.assets.advice.missing(asset.area ?? STRINGS.assets.entireHome, name)}</p>` : ""}<p class="subject-meta">${sourceLink(line.source) || STRINGS.assets.research.noSource}</p>${notes}<p>${advice ? keepButton(asset, line, off) : use} <button type="button" class="button plain" data-action="asset-challenge" data-purpose="${purpose}" aria-expanded="${open}" aria-label="${P.challengeLabel(name)}"${off}>${P.challenge}</button></p>${challenge}</li>`;
}

export function profileSetupCard(asset, edit, proposal) {
  const busy = Boolean(edit?.pending || proposal?.pending);
  const off = busy ? html` disabled` : "";
  const since = asset.profile?.since ?? [];
  const again = since.length ? html`<p class="notice" data-asset-profile-since>${since.map((one) => P.since[one]).join(" ")} ${P.lookAgain}</p><p class="care-actions"><button type="button" class="button outlined" data-action="asset-profile-keep"${off}>${P.stillRight}</button></p>` : "";
  const { details } = asset;
  const unsaved = Object.keys(assetChanges(asset, edit?.draft, "details")).length > 0;
  const needs = !details.maker && !details.model && !details.materials ? STRINGS.assets.research.needs : unsaved ? STRINGS.assets.research.unsaved : "";
  const lines = proposal?.lines;
  const found = lines
    ? html`<p role="status" data-asset-proposal tabindex="-1">${lines.length ? P.review : STRINGS.assets.research.none}</p>${lines.length ? proposedLines(asset, edit, proposal, off) : ""}`
    : "";
  const error = proposal?.error ? html`<p class="notice" role="alert" data-asset-proposal-error tabindex="-1">${STRINGS.assets.errors[proposal.error] ?? STRINGS.assets.errors.research_failed}</p>` : "";
  const ask = asset.edit.can_research
    ? html`${proposal?.pending === true ? html`<p role="status">${STRINGS.assets.research.working}</p>` : ""}${error}${found}${needs ? html`<p class="subject-meta">${needs}</p>` : ""}<p><button type="button" class="button outlined" data-action="asset-propose"${needs || busy ? html` disabled` : ""}>${lines ? P.proposeAgain : P.propose}</button></p><p class="subject-meta">${P.sent}</p>`
    : "";
  const field = `why:${WELL}`;
  return overviewCard(
    "asset-profile-title",
    STRINGS.assets.cards.profile,
    P.intro,
    html`${again}${ask}<div class="concierge-field"><label class="setup-label" for="${domId(field)}">${P.well}</label><textarea id="${domId(field)}" class="concierge-text" rows="3" maxlength="1000" aria-describedby="${domId(field)}-help" data-asset-field="${field}"${off}>${shownValue(asset, edit?.draft, field)}</textarea><p id="${domId(field)}-help" class="subject-meta">${P.wellHelp}</p></div>${footer(asset, edit, "profile", STRINGS.assets.cards.profile)}`,
  );
}

// Why one condition matters for this Asset, beside its limit.
export function whyField(asset, draft, purpose, off) {
  const field = `why:${purpose}`;
  return html`<label class="setup-label" for="${domId(field)}">${P.why}<span class="visually-hidden">, ${nameOf(purpose)}</span></label><textarea id="${domId(field)}" class="concierge-text" rows="2" maxlength="1000" data-asset-field="${field}"${off}>${shownValue(asset, draft, field)}</textarea>`;
}

export function whyShown(asset, purpose) {
  return asset.profile?.says[purpose]?.text ?? "";
}

export function profileOverviewCard(asset, link) {
  const { profile } = asset;
  if (!profile) return "";
  const { well } = profile.says;
  const order = [...Object.keys(profile.says).filter((key) => key !== WELL)];
  const none = (purpose) => asset.limits.some((limit) => limit.purpose === purpose && limit.applies === false);
  const rows = order.map((purpose) => {
    const { text, source } = profile.says[purpose];
    return statusRow(nameOf(purpose), html`<div>${none(purpose) ? html`<span>${P.noMatter} </span>` : ""}<span class="setup-value">${text}</span>${source ? html`<p class="subject-meta">${sourceLink(source)}</p>` : ""}</div>`);
  });
  const by = profile.reviewed.name;
  const at = new Date(profile.reviewed.at).toLocaleDateString();
  const since = profile.since.length ? html`<p class="notice">${profile.since.map((one) => P.since[one]).join(" ")} ${P.lookAgain}</p>` : "";
  return overviewCard("asset-profile-title", STRINGS.assets.cards.profile, "", html`${since}${well ? html`<p>${well.text}</p>` : ""}${rows.length ? html`<dl class="setup-rows">${rows}</dl>` : ""}<p class="subject-meta">${P.reviewed(at, by)}</p>`, link);
}
