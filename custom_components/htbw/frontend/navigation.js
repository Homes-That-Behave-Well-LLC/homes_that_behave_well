// Navigation model for the BehavesWell Core panel (Issue #226).
//
// Primary navigation: seven horizontal destinations (Owner navigation decision,
// 2026-12-08; named and ordered by DL-273). Secondary navigation: the Framework perspectives applicable to the
// selected subject, with the subject held stable while the perspective changes
// (UX/IA §18). Foundation is Layer 0, never a seventh stage (DL-153).

import { DESTINATIONS, TABBED_DESTINATIONS, buildPath } from "./routes.js";

// Canon subject icons on the subject tabs. Tabs draw icons at 20 px, so Places uses
// its 16-20 px optical size (visual identity specification §15.7).
const TAB_ICONS = Object.freeze({ people: "people", places: "places-small", assets: "assets", "entire-home": "entire-home" });

export const PRIMARY = Object.freeze(
  DESTINATIONS.map((key) =>
    Object.freeze({ key, path: buildPath({ destination: key }), icon: TAB_ICONS[key] ?? null }),
  ),
);

export function activeDestination(route) {
  return route.valid ? route.destination : null;
}

// Layer 0 Foundation, then the six stages in DL-153 order.
export const LAYERS = Object.freeze([
  Object.freeze({ key: "foundation", layer: 0 }),
  Object.freeze({ key: "truth", layer: 1 }),
  Object.freeze({ key: "identity", layer: 2 }),
  Object.freeze({ key: "operational-trust", layer: 3 }),
  Object.freeze({ key: "stewardship", layer: 4 }),
  Object.freeze({ key: "continuity", layer: 5 }),
  Object.freeze({ key: "concierge", layer: 6 }),
]);

// Perspectives that accepted architecture establishes for each subject in #226. Settings
// are never invented for symmetry (UX/IA §18); later issues add perspectives only as
// architecture establishes them. Places, People and Assets use the Overview and Setup tabs below.
export const APPLICABLE = Object.freeze({});

// A selected Place has two tabs, Overview (the default) then Setup (DL-214, WP-19), in
// place of its Foundation perspective. A selected Person, and the household's Guest, have
// the same two tabs (DL-227, WP-20). The Framework stays within the subject: each tab is
// organized into Framework sections, Concierge at the top to Foundation at the bottom
// (DL-239), so no tab names a single Framework responsibility.
export const SUBJECT_TABS = Object.freeze({
  places: Object.freeze([
    Object.freeze({ key: "overview", tab: true }),
    Object.freeze({ key: "setup", tab: true }),
  ]),
  "entire-home": Object.freeze([
    Object.freeze({ key: "overview", tab: true }),
    Object.freeze({ key: "setup", tab: true }),
  ]),
  people: Object.freeze([
    Object.freeze({ key: "overview", tab: true }),
    Object.freeze({ key: "setup", tab: true }),
  ]),
  assets: Object.freeze([
    Object.freeze({ key: "overview", tab: true }),
    Object.freeze({ key: "setup", tab: true }),
  ]),
});

// Earlier links keep working: /places/<id>/foundation opens Setup, which holds the
// Foundation configuration the Foundation perspective used to show; /people/<id>/identity
// opens a Person's Overview, which holds the Voice Identity status Identity used to show.
const TAB_ALIASES = Object.freeze({
  places: Object.freeze({ foundation: "setup" }),
  people: Object.freeze({ identity: "overview" }),
});

export function perspectivesFor(destination) {
  if (SUBJECT_TABS[destination]) {
    return SUBJECT_TABS[destination];
  }
  const applicable = APPLICABLE[destination] ?? [];
  return LAYERS.filter((layer) => applicable.includes(layer.key));
}

// The perspective or tab a requested key names for a destination, following an alias;
// null when the destination has none by that key.
export function resolvePerspective(destination, key) {
  const canonical = TAB_ALIASES[destination]?.[key] ?? key;
  return perspectivesFor(destination).find((entry) => entry.key === canonical) ?? null;
}

// Entire Home is one subject, so its tabs need none selected.
function hasTabs(route) {
  return route.valid && (route.subjectId !== null || TABBED_DESTINATIONS.includes(route.destination));
}

// The perspective shown for a selected subject: the requested one if applicable,
// otherwise the first applicable perspective (a Place's Overview), otherwise none.
export function currentPerspective(route) {
  if (!hasTabs(route)) {
    return null;
  }
  const available = perspectivesFor(route.destination);
  const requested = route.perspective === null ? null : resolvePerspective(route.destination, route.perspective);
  return requested ?? available[0] ?? null;
}

// Path to another perspective of the same subject: the subject never changes.
export function perspectivePath(route, perspectiveKey) {
  if (!hasTabs(route)) {
    throw new Error("A perspective needs a selected subject");
  }
  if (!perspectivesFor(route.destination).some((layer) => layer.key === perspectiveKey)) {
    throw new Error(`${perspectiveKey} is not a perspective of ${route.destination}`);
  }
  return buildPath({
    destination: route.destination,
    subjectId: route.subjectId,
    perspective: perspectiveKey,
  });
}

// Overview order for the Framework page: the stack read top to bottom, stage 6 to
// stage 1, with Layer 0 Foundation beneath (DL-153).
export function stackOrder() {
  return [...LAYERS.slice(1)].reverse().concat(LAYERS[0]);
}
