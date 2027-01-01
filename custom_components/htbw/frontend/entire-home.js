// The Entire Home page (DL-273): what belongs to the home rather than to one Person or Place.
// Overview is its dashboard, for everybody, by To view; Setup (settings.js) holds everything
// that is allowed in the home, for administrators.
//
// Pure functions to escaped markup, plus how today's use is read: from Home Assistant's own
// long-term statistics, the ones its Energy dashboard shows, as the signed-in user. Nothing is
// stored and no meter is ever changed (DL-252).

import { activityColumn } from "./activity.js";
import { frameworkSections } from "./framework-section.js";
import { html } from "./html.js";
import { homeMusicCard } from "./now-playing.js";
import { setupOverviewCard } from "./overview.js";
import { overviewCard, setupLink, statusRow } from "./places.js";
import { securityLevelsCard } from "./security-levels.js";
import { postureName } from "./settings.js";
import { STRINGS } from "./strings.js";

const H = STRINGS.entireHome;
const E = STRINGS.settings.energy;

// The home's own name in Home Assistant, only when somebody has given it one.
export function givenHomeName(hass) {
  const name = (hass?.config?.location_name ?? "").trim();
  return name && name !== "Home" && name !== H.title ? name : "";
}

export function meterStatistics(view) {
  return [...new Set((view?.home?.energy?.meters ?? []).map((meter) => meter.statistic))];
}

// What each meter counted since midnight, by statistic: { value, unit }, or null where Home
// Assistant has nothing to say. Hours are added up, so no time zone's day has to match.
export async function readUsage(hass, statistics, now = new Date()) {
  const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const usage = Object.fromEntries(statistics.map((id) => [id, null]));
  if (!statistics.length) {
    return usage;
  }
  try {
    const [hours, known] = await Promise.all([
      hass.callWS({ type: "recorder/statistics_during_period", start_time: midnight.toISOString(), statistic_ids: statistics, period: "hour", types: ["change"] }),
      hass.callWS({ type: "recorder/get_statistics_metadata", statistic_ids: statistics }),
    ]);
    for (const { statistic_id: id, display_unit_of_measurement: shown, statistics_unit_of_measurement: unit } of known) {
      const changes = (hours[id] ?? []).map((hour) => hour.change).filter((change) => typeof change === "number");
      if (id in usage && changes.length) {
        usage[id] = { value: changes.reduce((sum, change) => sum + change, 0), unit: shown ?? unit ?? "" };
      }
    }
  } catch (_err) {
    // Said on the page as not available: never shown as nothing used.
  }
  return usage;
}

function amount(hass, used) {
  if (used === undefined) {
    return STRINGS.liveOverview.reading;
  }
  if (used === null) {
    return H.noUse;
  }
  const number = used.value.toLocaleString(hass?.locale?.language ?? hass?.language, { maximumFractionDigits: 1 });
  return H.today(`${number} ${used.unit}`.trim());
}

function energyCard(energy, usage, hass, link) {
  if (!energy) {
    return "";
  }
  if (energy.details !== "shown") {
    const why = energy.details === "private" ? STRINGS.liveOverview.private : STRINGS.liveOverview.notPermitted;
    return overviewCard("home-energy-overview-title", E.title, "", html`<p class="subject-meta" data-overview-private>${why}</p>`, link);
  }
  const rows = energy.meters.map((meter) =>
    statusRow(
      html`${E.kinds[meter.kind] ?? E.kinds.other}${meter.name ? html` <span class="subject-meta">${meter.name}</span>` : ""}`,
      html`<span class="setup-value" data-energy-use="${meter.statistic}">${amount(hass, usage?.[meter.statistic])}</span>`,
    ),
  );
  return overviewCard("home-energy-overview-title", E.title, "", html`<dl class="setup-rows">${rows}</dl><p class="subject-meta">${H.useNote}</p>`, link);
}

const text = (value) => html`<span class="setup-value">${value}</span>`;

function sourceName(source) {
  const name = source.name || STRINGS.places.goneFromHomeAssistant;
  return source.available || !source.name ? name : STRINGS.settings.aiSource.unavailable(name);
}

// Whether BehavesWell answers in Assist, and what an administrator still has to do (DL-286).
// ``state``: { pending, error } of adding it.
function assistCard(home, isAdmin, link, state) {
  const { assist, ai_source: source } = home ?? {};
  if (!assist?.available && !source) {
    return "";
  }
  const A = H.assist;
  const rows = source ? [statusRow(A.ai, text(sourceName(source)))] : isAdmin ? [statusRow(A.ai, text(STRINGS.settings.aiSource.notChosen))] : [];
  if (typeof source?.web_search === "boolean") {
    rows.push(statusRow(A.web, text(source.web_search ? A.on : A.off)));
  }
  if (!assist?.available) {
    return overviewCard("home-ai-overview-title", A.title, "", html`<dl class="setup-rows">${rows}</dl>`, link);
  }
  const stands = assist.preferred ? "preferred" : assist.added ? "added" : "missing";
  rows.push(statusRow(A.fallback, text(assist.fallback ?? A.nobody)), statusRow(A.core, html`<span class="setup-value" data-assist-status="${stands}">${A[stands]}</span>`));
  if (assist.voice) {
    rows.push(statusRow(A.voice, html`<span class="setup-value" data-voice-status="${assist.voice}">${A.voiceStands[assist.voice]}</span>`));
  }
  const steps = [];
  if (isAdmin && assist.voice === "not_chosen") {
    steps.push(A.chooseSpeech);
  }
  if (isAdmin && assist.voice === "chosen" && assist.added) {
    steps.push(A.connectSpeech);
  }
  if (isAdmin && stands === "added") {
    steps.push(A.makePreferred);
  }
  if (assist.local_first) {
    steps.push(A.localFirst);
  }
  if (stands === "preferred" && assist.other_devices.length) {
    steps.push(A.devices(assist.other_devices));
  }
  const error = state?.error ? html`<p class="notice warning-box" role="alert" data-assist-error>${A.errors[state.error] ?? A.errors.unknown}</p>` : "";
  const add = assist.can_add
    ? html`<p class="care-actions"><button type="button" class="button accent" data-action="assist-add"${state?.pending ? html` disabled` : ""}>${state?.pending ? A.adding : A.add}</button></p>`
    : "";
  const todo = steps.length ? html`<h4 class="care-heading">${A.steps}</h4><ul class="steps" data-assist-steps>${steps.map((step) => html`<li>${step}</li>`)}</ul>` : "";
  const open = isAdmin ? html`<p class="subject-meta"><a href="/config/voice-assistants/assistants" data-nav>${A.voiceAssistants}</a></p>` : "";
  return overviewCard("home-ai-overview-title", A.title, "", html`<dl class="setup-rows">${rows}</dl>${error}${add}${todo}${open}${assist.added ? html`<p class="subject-meta">${A.window}</p>` : ""}`, link);
}

function posturesCard(postures, link) {
  if (!postures?.length) {
    return "";
  }
  return overviewCard("home-postures-overview-title", STRINGS.settings.posturesTitle, H.posturesIntro, html`<ul class="references plain">${postures.map((p) => html`<li>${postureName(p)}</li>`)}</ul>`, link);
}

// ``overview``: { view, events, usage } as the panel read it; ``live``: { hass }.
export function renderEntireHomeOverview({ isAdmin = false, setupPath, overview = null, live = null, trust = null, assist = null, presence = null, collapsed = new Set() }) {
  const link = (section) => setupLink(setupPath, section, isAdmin);
  const home = overview?.view?.home;
  const hass = live?.hass ?? null;
  const main = frameworkSections(
    "home-overview",
    {
      "operational-trust": isAdmin ? securityLevelsCard(trust, null, { editable: false, link: link(STRINGS.securityLevels.title) }) : "",
      truth: [homeMusicCard(presence), energyCard(home?.energy, overview?.usage, hass, link(E.title))],
      // In Setup's order (DL-276): the two short cards first, then what the home's vocabulary holds.
      foundation: html`${assistCard(home, isAdmin, link(H.assist.title), assist)}${posturesCard(home?.postures, link(STRINGS.settings.posturesTitle))}${setupOverviewCard({
        id: "home-services-overview-title",
        title: STRINGS.settings.home.title,
        overview,
        live,
        link: link(STRINGS.settings.home.title),
        empty: H.empty,
      })}`,
    },
    collapsed,
  );
  return html`<section class="room overview" aria-label="${STRINGS.tabs.overview}"><div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn(overview, live)}</div></section>`;
}
