// What an Asset should be measured for where nothing measures it (DL-342): kept under advisement on
// the Asset, and shown for the whole home as the sensors that would help most. Pure functions.

import { assetPath, outcome, rangeText, webHost } from "./assets.js";
import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const A = STRINGS.assets.advice;
const WATER = "leak";

export const measureName = (key, name = null) => name ?? (key === WATER ? STRINGS.assets.limits.water : capabilityLabel(key, null));
const placeOf = (asset) => asset.area ?? STRINGS.assets.entireHome;

// Whether a proposed range could only be advice: the Asset's place has no source for it.
export function onlyAdvice(asset, { purpose, limit }) {
  return Boolean(asset.edit?.here) && purpose !== "well" && limit?.applies !== false && !asset.edit.here.includes(purpose);
}

const same = (held, { limit = null, range = null, why }) => held.text === why && held.range === range && JSON.stringify(held.limit) === JSON.stringify(limit);

export const isKept = (asset, line) => (asset.advice ?? []).some((held) => held.key === (line.purpose ?? `other:${line.name.toLowerCase()}`) && same(held, line));

// What keeping one sends.
export function adviceOf({ purpose = null, name = null, limit = null, range = null, why, source }) {
  return purpose ? { purpose, limit, text: why, source } : { name, range, text: why, source };
}

// What a proposal recommends that BehavesWell has no measure for.
export function otherLines(asset, others, off) {
  const line = (one, index) =>
    html`<li data-asset-other="${index}" tabindex="-1"><p><strong>${one.name}:</strong> ${[one.range ? `${one.range}.` : "", one.why].filter(Boolean).join(" ")}</p><p class="subject-meta">${sourceOf(one.source)} ${A.unknown}</p><p>${keepButton(asset, one, off)}</p></li>`;
  return others.length ? html`<p>${A.others}</p><ul class="references plain asset-proposal">${others.map(line)}</ul>` : "";
}

function sourceOf(source) {
  const host = source ? webHost(source) : null;
  return host ? html`<a href="${source}" target="_blank" rel="noopener noreferrer">${STRINGS.assets.research.source(host)}</a>` : STRINGS.assets.research.noSource;
}

export function keepButton(asset, line, off) {
  const name = measureName(line.purpose, line.name);
  const at = line.purpose ? html` data-purpose="${line.purpose}"` : html` data-name="${line.name}"`;
  return isKept(asset, line)
    ? html`<span role="status">${A.kept}</span>`
    : html`<button type="button" class="button outlined" data-action="asset-advice-keep"${at} aria-label="${A.keepLabel(name)}"${off}>${A.keep}</button>`;
}

function rows(asset, setup, off) {
  return html`<ul class="references plain asset-proposal">${asset.advice.map((one) => {
    const name = measureName(one.key, one.name);
    const range = one.limit ? rangeText(one.limit) : one.range;
    const todo = one.here ? (one.limit ? A.hereNow(placeOf(asset)) : A.hereToo(placeOf(asset))) : one.declined ? A.declined : A.missing(placeOf(asset), name);
    const use = setup && one.here && one.limit ? html`<button type="button" class="button outlined" data-action="asset-advice-use" data-key="${one.key}" aria-label="${STRINGS.assets.profile.useLabel(name)}"${off}>${A.use}</button> ` : "";
    const buttons = setup ? html`<p>${use}<button type="button" class="button plain" data-action="asset-drop" data-kind="advice" data-id="${one.key}" aria-label="${A.dropLabel(name)}"${off}>${STRINGS.assets.drop}</button></p>` : "";
    return html`<li data-asset-advice="${one.key}"><p><strong>${name}:</strong> ${[range ? `${range}.` : "", one.text].filter(Boolean).join(" ")}</p><p>${todo}</p><p class="subject-meta">${sourceOf(one.source)} · ${A.since(new Date(one.at).toLocaleDateString())}</p>${buttons}</li>`;
  })}</ul>`;
}

export function adviceOverviewCard(asset, link) {
  return asset.advice?.length ? overviewCard("asset-advice-title", STRINGS.assets.cards.advice, A.intro, rows(asset, false, ""), link) : "";
}

export function adviceSetupCard(asset, edit, off) {
  const body = asset.advice?.length ? rows(asset, true, off) : html`<p class="subject-meta">${A.none}</p>`;
  return overviewCard("asset-advice-title", STRINGS.assets.cards.advice, A.intro, html`${outcome(edit, "advice")}${body}`);
}

// Said with its status, so that green never hides what isn't measured.
export function notMeasured(asset) {
  const names = (asset.advice ?? []).filter((one) => !one.here).map((one) => measureName(one.key, one.name));
  return names.length ? html`<p class="subject-meta" data-asset-not-measured>${A.notMeasured(names.join(", "))}</p>` : "";
}

// The Assets list: each measure with the Assets it would help. ``state``: { pending, error }.
export function homeAdvice(view, state = null) {
  const all = view.advice ?? [];
  if (!all.length) {
    return "";
  }
  const off = state?.pending ? html` disabled` : "";
  const wanted = all.filter((one) => !one.declined);
  const line = (one) => {
    const name = measureName(one.key, one.name);
    const places = new Map();
    for (const asset of one.assets) places.set(placeOf(asset), (places.get(placeOf(asset)) ?? 0) + 1);
    const where = [...places].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([place, count]) => A.inPlace(place, count)).join(", ");
    const act = one.declined ? "asset-advice-want" : "asset-advice-decline";
    return html`<li data-home-advice="${one.key}" tabindex="-1"><details class="limit-more"><summary><span><strong>${name}</strong> · ${A.helps(one.assets.length)} · ${where}</span></summary><p>${one.elsewhere ? A.elsewhere : A.nowhere}</p><ul class="references plain">${one.assets.map((asset) => html`<li><a href="${assetPath(asset.asset_id)}" data-nav>${asset.name}</a> <span class="subject-meta">${asset.text}</span></li>`)}</ul><p><button type="button" class="button plain" data-action="${act}" data-key="${one.key}" aria-label="${one.declined ? A.wantLabel(name) : A.declineLabel(name)}"${off}>${one.declined ? A.want : A.decline}</button></p></details></li>`;
  };
  const error = state?.error ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-home-advice-error>${STRINGS.assets.errors[state.error] ?? STRINGS.assets.errors.unknown}</p>` : "";
  const declined = all.filter((one) => one.declined);
  return html`<details class="home-advice" data-home-advice-card open><summary>${A.home(wanted.length)}</summary><p class="subject-meta">${A.homeIntro}</p>${error}<ul class="references plain">${wanted.map(line)}</ul>${declined.length ? html`<p class="subject-meta">${A.declinedTitle}</p><ul class="references plain">${declined.map(line)}</ul>` : ""}</details>`;
}
