// Views of the BehavesWell Core panel (Issue #226). Pure functions from state to
// escaped markup, so they are testable without a browser.

import { icon, subjectIcon } from "./glyphs.js";
import { html, raw } from "./html.js";
import { ICONS } from "./icons.js";
import {
  PRIMARY,
  activeDestination,
  currentPerspective,
  perspectivePath,
  perspectivesFor,
  stackOrder,
} from "./navigation.js";
import {
  placeEditAction,
  placeHeaderIcon,
  placeName,
  renderPlaceFoundation,
  renderPlacesList,
} from "./places.js";
import { SUBJECT_DESTINATIONS, breadcrumbs } from "./routes.js";
import { STRINGS } from "./strings.js";
import { INITIAL } from "./view-state.js";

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

export function layerTag(layer) {
  return layer.layer === 0 ? STRINGS.layerZero : `${STRINGS.stagePrefix} ${layer.layer}`;
}

function primaryLinks(route) {
  const active = activeDestination(route);
  return PRIMARY.map(
    (item) =>
      html`<li><a href="${item.path}" data-nav ${item.key === active ? html`aria-current="page"` : ""}>${item.icon ? icon(item.icon, 20) : ""}<span>${STRINGS.destinations[item.key]}</span></a></li>`,
  );
}

export function renderHeader(route, { narrow }) {
  const active = activeDestination(route);
  const currentLabel = active ? STRINGS.destinations[active] : STRINGS.sections;
  if (!narrow) {
    return html`<header class="app-header">
  <div class="brand">${wordmark()}</div>
  <nav class="primary" aria-label="${STRINGS.primaryNavigation}"><ul>${primaryLinks(route)}</ul></nav>
</header>`;
  }
  return html`<header class="app-header narrow">
  <div class="top-row"><div id="ha-menu" class="ha-menu"></div><div class="brand">${wordmark()}</div></div>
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

export function renderHome(appState) {
  const layers = stackOrder().map(
    (layer) =>
      html`<li class="${layer.layer === 0 ? "layer-zero" : "stage"}">${icon(layer.key, 24)}<div class="layer-text">
<p class="layer-title"><span class="layer-name">${layerLabel(layer.key)}</span> <span class="layer-tag">${layerTag(layer)}</span></p>
<p class="layer-question">${STRINGS.layerQuestions[layer.key]}</p>
<p class="layer-purpose">${STRINGS.layerPurposes[layer.key]}</p>
</div></li>`,
  );
  const version = appState.status === "ready" ? appState.data.version : null;
  return html`${heading(STRINGS.destinations.home)}
<p>${STRINGS.homeIntro}</p>
<section class="framework" aria-labelledby="framework-title">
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

export function renderPerspectives(route) {
  const current = currentPerspective(route);
  const links = perspectivesFor(route.destination).map(
    (layer) =>
      html`<li><a href="${perspectivePath(route, layer.key)}" data-nav ${current && current.key === layer.key ? html`aria-current="page"` : ""}>${icon(layer.key, 20)}<span>${layerLabel(layer.key)}</span>${layer.layer === 0 ? html`<span class="layer-tag">${STRINGS.layerZero}</span>` : ""}</a></li>`,
  );
  if (links.length === 0) {
    return "";
  }
  return html`<nav class="perspectives" aria-label="${STRINGS.perspectiveNavigation}"><ul>${links}</ul></nav>`;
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
    perspectiveLabel: current ? layerLabel(current.key) : null,
  });
  return html`${renderBreadcrumbs(crumbs)}
<div class="title-row subject">${ownIcon || subjectIcon(route.destination, 32)}${heading(name)}${action}</div>
${renderPerspectives(route)}
${content ?? html`<p class="notice">${STRINGS.subjectNotAvailable}</p>`}`;
}

export function renderNotFound() {
  return html`${heading(STRINGS.notFoundTitle)}
<p>${STRINGS.notFound}</p>
<p><a href="${PRIMARY[0].path}" data-nav>${STRINGS.goHome}</a></p>`;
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
    route.perspective !== null &&
    !perspectivesFor(route.destination).some((layer) => layer.key === route.perspective);
  if (perspectiveUnknown) {
    return renderNotFound();
  }
  if (route.destination === "home") {
    return renderHome(appState);
  }
  if (route.destination === "places") {
    return renderPlaces(route, appState, context);
  }
  if (route.subjectId !== null) {
    return renderSubject(route);
  }
  return renderDestination(route);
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
  return renderSubject(route, {
    subjectName: placeName(data),
    action: placeEditAction(data, isAdmin),
    subjectIcon: placeHeaderIcon(data),
    content: renderPlaceFoundation(data, {
      isAdmin,
      form: context.form ?? null,
      notice: context.notice ?? null,
    }),
  });
}

export function renderShell(route, appState, { narrow, context = {} }) {
  return html`<div class="shell">${renderHeader(route, { narrow })}<main>${renderMain(route, appState, context)}</main></div>`;
}
