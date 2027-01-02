// Views of the BehavesWell Core panel (Issue #226). Pure functions from state to
// escaped markup, so they are testable without a browser.

import { assistButton, hasAssist } from "./assist.js";
import { NEW_ASSET, assetName, isAssetSubject, renderAssetNew, renderAssetOverview, renderAssetSetup, renderAssetsList } from "./assets.js";
import { icon, subjectIcon } from "./glyphs.js";
import { html, raw } from "./html.js";
import { ICONS } from "./icons.js";
import {
  PRIMARY,
  activeDestination,
  currentPerspective,
  perspectivePath,
  perspectivesFor,
  resolvePerspective,
  stackOrder,
} from "./navigation.js";
import {
  placeEditAction,
  placeHeaderIcon,
  placeName,
  renderPlaceFoundation,
  renderPlaceOverview,
  renderPlacesList,
} from "./places.js";
import { nowPlayingCard } from "./now-playing.js";
import { placePresenceRow } from "./room-presence.js";
import {
  isGuest,
  personEditAction,
  personHeaderIcon,
  personName,
  renderGuestOverview,
  renderGuestSetup,
  renderPeopleList,
  renderPersonOverview,
  renderPersonSetup,
} from "./people.js";
import { HOME_SETUP, SUBJECT_DESTINATIONS, breadcrumbs, buildPath } from "./routes.js";
import { givenHomeName, renderEntireHomeOverview } from "./entire-home.js";
import { renderSettings } from "./settings.js";
import { STRINGS } from "./strings.js";
import { INITIAL } from "./view-state.js";
import { layerTag } from "./framework-section.js";

export { icon, subjectIcon };

function wordmark() {
  const entry = ICONS["wordmark-core"];
  const [, , width, height] = entry.viewBox.split(" ").map(Number);
  const displayWidth = Math.round((32 * width) / height);
  return html`<svg class="wordmark" viewBox="${entry.viewBox}" width="${displayWidth}" height="32" role="img" aria-label="${STRINGS.appName}">${raw(entry.body)}</svg>`;
}

export function layerLabel(key) {
  return STRINGS.layers[key];
}

export { layerTag };

function primaryLinks(route) {
  const active = activeDestination(route);
  return PRIMARY.map(
    (item) =>
      html`<li><a href="${item.path}" data-nav ${item.key === active ? html`aria-current="page"` : ""}>${item.icon ? icon(item.icon, 20) : ""}<span>${STRINGS.destinations[item.key]}</span></a></li>`,
  );
}

export function renderHeader(route, { narrow, assist = false }) {
  const active = activeDestination(route);
  const currentLabel = active ? STRINGS.destinations[active] : STRINGS.sections;
  if (!narrow) {
    return html`<header class="app-header${assist ? " with-assist" : ""}">
  <div class="brand">${wordmark()}</div>
  <nav class="primary" aria-label="${STRINGS.primaryNavigation}"><ul>${primaryLinks(route)}</ul></nav>${assist ? assistButton() : ""}
</header>`;
  }
  return html`<header class="app-header narrow">
  <div class="top-row"><div id="ha-menu" class="ha-menu"></div><div class="brand">${wordmark()}</div>${assist ? assistButton() : ""}</div>
  <nav class="primary compact" aria-label="${STRINGS.primaryNavigation}">
    <button type="button" class="menu-toggle" data-action="toggle-menu" aria-expanded="false" aria-controls="primary-menu">
      <span class="menu-label">${STRINGS.sections}:</span> <span>${currentLabel}</span><span class="chevron" aria-hidden="true">▾</span>
    </button>
    <ul id="primary-menu" hidden>${primaryLinks(route)}</ul>
  </nav>
</header>`;
}

function heading(text) {
  return html`<h1 id="main-heading" tabindex="-1">${text}</h1>`;
}

function renderBreadcrumbs(crumbs) {
  if (crumbs.length === 0) {
    return "";
  }
  const last = crumbs.length - 1;
  return html`<nav class="breadcrumbs" aria-label="${STRINGS.breadcrumb}"><ol>${crumbs.map((crumb, index) =>
    index === last
      ? html`<li><span aria-current="page">${crumb.label}</span></li>`
      : html`<li><a href="${crumb.path}" data-nav>${crumb.label}</a></li>`,
  )}</ol></nav>`;
}

// For administrators only, as the backend decides (DL-272): capabilities wait for a review.
function reviewNotice(appState) {
  const count = appState.status === "ready" ? (appState.data.new_capabilities ?? 0) : 0;
  return count
    ? html`<p class="notice warning-box" data-capabilities-to-review>${STRINGS.capabilitiesToReview(count)} <a href="${buildPath(HOME_SETUP)}" data-nav>${STRINGS.reviewCapabilities}</a></p>`
    : "";
}

export function renderFramework(appState) {
  const layers = stackOrder().map(
    (layer) =>
      html`<li class="${layer.layer === 0 ? "layer-zero" : "stage"}">${icon(layer.key, 24)}<div class="layer-text">
<p class="layer-title"><span class="layer-name">${layerLabel(layer.key)}</span> <span class="layer-tag">${layerTag(layer)}</span></p>
<p class="layer-question">${STRINGS.layerQuestions[layer.key]}</p>
<p class="layer-purpose">${STRINGS.layerPurposes[layer.key]}</p>
</div></li>`,
  );
  const version = appState.status === "ready" ? appState.data.version : null;
  return html`${heading(STRINGS.destinations.framework)}
<p>${STRINGS.mainIntro}</p>
${reviewNotice(appState)}<section class="framework" aria-labelledby="framework-title">
  <h2 id="framework-title">${STRINGS.frameworkTitle}</h2>
  <p>${STRINGS.frameworkIntro}</p>
  <ol class="stack">${layers}</ol>
</section>
${version ? html`<p class="version">${STRINGS.versionLabel} ${version}</p>` : ""}`;
}

export function renderDestination(route) {
  const isSubject = SUBJECT_DESTINATIONS.includes(route.destination);
  return html`<div class="title-row">${isSubject ? subjectIcon(route.destination, 32) : ""}${heading(STRINGS.destinations[route.destination])}</div>
<p class="notice">${STRINGS.notAvailable}</p>`;
}

// A perspective's or tab's household-facing name.
export function perspectiveLabel(entry) {
  return entry.tab ? STRINGS.tabs[entry.key] : layerLabel(entry.key);
}

export function renderPerspectives(route) {
  const current = currentPerspective(route);
  const entries = perspectivesFor(route.destination);
  const tabs = entries.some((entry) => entry.tab);
  const links = entries.map((entry) => {
    const currentAttr = current && current.key === entry.key ? html`aria-current="page"` : "";
    // Overview and Setup are plain text tabs (DL-214); a Framework perspective keeps its
    // stage icon and its Layer 0 tag.
    return entry.tab
      ? html`<li><a href="${perspectivePath(route, entry.key)}" data-nav ${currentAttr}><span>${perspectiveLabel(entry)}</span></a></li>`
      : html`<li><a href="${perspectivePath(route, entry.key)}" data-nav ${currentAttr}>${icon(entry.key, 20)}<span>${layerLabel(entry.key)}</span>${entry.layer === 0 ? html`<span class="layer-tag">${STRINGS.layerZero}</span>` : ""}</a></li>`;
  });
  if (links.length === 0) {
    return "";
  }
  const tabLabels = { people: STRINGS.people.tabsNavigation, "entire-home": STRINGS.entireHome.tabsNavigation, assets: STRINGS.assets.tabsNavigation };
  const label = tabs
    ? (tabLabels[route.destination] ?? STRINGS.tabs.navigation)
    : STRINGS.perspectiveNavigation;
  return html`<nav class="perspectives${tabs ? " subject-tabs" : ""}" aria-label="${label}"><ul>${links}</ul></nav>`;
}

// A selected subject. The subject stays fixed above the perspective tabs.
// ``action`` is an optional native control beside the name, such as the Place pencil;
// ``subjectIcon`` replaces the destination's icon, such as a native Area's own icon.
export function renderSubject(
  route,
  { subjectName = null, content = null, action = "", subjectIcon: ownIcon = "" } = {},
) {
  const current = currentPerspective(route);
  const name = subjectName ?? STRINGS.selectedSubject[route.destination];
  const crumbs = breadcrumbs(route, {
    destinationLabel: STRINGS.destinations[route.destination],
    subjectLabel: name,
    perspectiveLabel: current ? perspectiveLabel(current) : null,
  });
  return html`${renderBreadcrumbs(crumbs)}
<div class="title-row subject">${ownIcon || subjectIcon(route.destination, 32)}${heading(name)}${action}</div>
${renderPerspectives(route)}
${content ?? html`<p class="notice">${STRINGS.subjectNotAvailable}</p>`}`;
}

export function renderNotFound() {
  return html`${heading(STRINGS.notFoundTitle)}
<p>${STRINGS.notFound}</p>
<p><a href="${PRIMARY[0].path}" data-nav>${STRINGS.goToFramework}</a></p>`;
}

export function renderError(appState) {
  const kind = appState.error ? appState.error.kind : "unknown";
  return html`${heading(STRINGS.errorTitle)}
<p role="alert">${STRINGS.errors[kind]}</p>
<p><button type="button" class="button accent" data-action="retry">${STRINGS.retry}</button></p>`;
}

export function renderMain(route, appState, context = {}) {
  if (appState.status === "error") {
    return renderError(appState);
  }
  if (appState.status !== "ready") {
    return html`<p class="loading" role="status">${STRINGS.loading}</p>`;
  }
  if (!route.valid) {
    return renderNotFound();
  }
  const perspectiveUnknown =
    route.perspective !== null && resolvePerspective(route.destination, route.perspective) === null;
  if (perspectiveUnknown) {
    return renderNotFound();
  }
  if (route.destination === "framework") {
    return renderFramework(appState);
  }
  if (route.destination === "places") {
    return renderPlaces(route, appState, context);
  }
  if (route.destination === "people") {
    return renderPeople(route, appState, context);
  }
  if (route.destination === "entire-home") {
    return renderEntireHome(route, appState, context);
  }
  if (route.destination === "assets") {
    return renderAssets(route, appState, context);
  }
  if (route.subjectId !== null) {
    return renderSubject(route);
  }
  return renderDestination(route);
}

// Assets (DL-322, DL-328): the list of the home's Assets, the Add page, and one Asset's two tabs.
function renderAssets(route, appState, context) {
  const data = context.data ?? INITIAL;
  const edit = context.asset ?? null;
  if (route.subjectId === NEW_ASSET) {
    return renderAssetNew(data, edit, context.research ?? null);
  }
  if (!isAssetSubject(route.subjectId)) {
    return renderAssetsList(data, context.assetList ?? undefined, context.homeAdvice ?? null);
  }
  const collapsed = context.collapsed ?? new Set();
  const content =
    currentPerspective(route).key === "setup"
      ? renderAssetSetup(data, { isAdmin: Boolean(appState.data && appState.data.is_admin), edit, making: context.making ?? null, research: context.research ?? null, proposal: context.proposal ?? null, ideas: context.ideas ?? null, collapsed })
      : renderAssetOverview(data, { live: context.live ?? null, overview: context.overview ?? null, edit, picture: context.picture ?? null, collapsed });
  return renderSubject(route, { subjectName: assetName(data), content });
}

// Entire Home (DL-273): its Overview for everybody, its Setup for administrators.
function renderEntireHome(route, appState, context) {
  const isAdmin = Boolean(appState.data && appState.data.is_admin);
  const collapsed = context.collapsed ?? new Set();
  const name = givenHomeName(context.live?.hass);
  const content =
    currentPerspective(route).key === "setup"
      ? renderSettings(context.data ?? INITIAL, { isAdmin, settings: context.settings ?? null, form: context.form ?? null, trust: context.trust ?? null, levels: context.levels ?? null, making: context.making ?? null, collapsed })
      : renderEntireHomeOverview({ isAdmin, setupPath: buildPath(HOME_SETUP), overview: context.overview ?? null, live: context.live ?? null, trust: context.trust ?? null, assist: context.assist ?? null, presence: context.presence ?? null, collapsed });
  return html`<div class="title-row">${subjectIcon("entire-home", 32)}${heading(name ? STRINGS.entireHome.named(name) : STRINGS.destinations["entire-home"])}</div>
${renderPerspectives(route)}
${content}`;
}

function renderPlaces(route, appState, context) {
  const data = context.data ?? INITIAL;
  const isAdmin = Boolean(appState.data && appState.data.is_admin);
  if (route.subjectId === null) {
    return renderPlacesList(data, {
      isAdmin,
      merge: context.merge ?? null,
      notice: context.notice ?? null,
    });
  }
  // Overview is the default tab, then Setup (WP-19). Both are organized by Framework
  // responsibility, Concierge at the top to Foundation at the bottom (DL-239).
  const tab = currentPerspective(route);
  const collapsed = context.collapsed ?? new Set();
  const content =
    tab && tab.key === "setup"
      ? renderPlaceFoundation(data, {
          isAdmin,
          form: context.form ?? null,
          notice: context.notice ?? null,
          live: context.live ?? null,
          trust: context.trust ?? null,
          levels: context.levels ?? null,
          collapsed,
        })
      : renderPlaceOverview(data, {
          isAdmin,
          setupPath: perspectivePath(route, "setup"),
          dirty: Boolean(context.dirty),
          postureChange: context.postureChange ?? null,
          volumeChange: context.volumeChange ?? null,
          lightChange: context.lightChange ?? null,
          who: placePresenceRow(context.presence ?? null),
          playing: nowPlayingCard(context.presence ?? null),
          overview: context.overview ?? null,
          live: context.live ?? null,
          trust: context.trust ?? null,
          collapsed,
        });
  return renderSubject(route, {
    subjectName: placeName(data),
    action: placeEditAction(data, isAdmin),
    subjectIcon: placeHeaderIcon(data),
    content,
  });
}

// People (WP-20, DL-227): the People cards, and a Person's (or Guest's) Overview and
// Setup tabs, as Places have.
function renderPeople(route, appState, context) {
  const data = context.data ?? INITIAL;
  const isAdmin = Boolean(appState.data && appState.data.is_admin);
  const notice = context.notice ?? null;
  const voice = context.voice ?? null;
  const care = context.care ?? null;
  const concierge = context.concierge ?? null;
  const connections = context.connections ?? null;
  const reset = context.reset ?? null;
  const collapsed = context.collapsed ?? new Set();
  if (route.subjectId === null) {
    return renderPeopleList(data, { isAdmin });
  }
  const tab = currentPerspective(route);
  const setup = Boolean(tab && tab.key === "setup");
  if (isGuest(route.subjectId)) {
    return renderSubject(route, {
      subjectName: personName(data, route.subjectId),
      content: setup ? renderGuestSetup({ isAdmin, concierge, playlist: context.playlist ?? null, trust: context.trust ?? null, levels: context.levels ?? null, collapsed }) : renderGuestOverview({ isAdmin, concierge, playlist: context.playlist ?? null, overview: context.overview ?? null, live: context.live ?? null, trust: context.trust ?? null, collapsed }),
    });
  }
  return renderSubject(route, {
    subjectName: personName(data),
    action: personEditAction(data, isAdmin),
    subjectIcon: personHeaderIcon(data),
    content: setup
      ? renderPersonSetup(data, { isAdmin, notice, voice, tracker: context.tracker ?? null, pin: context.pin ?? null, learning: context.learning ?? null, care, concierge, playlist: context.playlist ?? null, connections, trust: context.trust ?? null, levels: context.levels ?? null, form: context.form ?? null, reset, collapsed })
      : renderPersonOverview(data, { isAdmin, notice, concierge, playlist: context.playlist ?? null, overview: context.overview ?? null, live: context.live ?? null, trust: context.trust ?? null, presence: context.presence ?? null, following: context.following ?? null, collapsed }),
  });
}

export function renderShell(route, appState, { narrow, context = {} }) {
  return html`<div class="shell">${renderHeader(route, { narrow, assist: hasAssist(context.live?.hass) })}<main>${renderMain(route, appState, context)}</main></div>`;
}
