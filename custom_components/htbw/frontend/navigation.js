// Navigation model for the BehavesWell Core panel (Issue #226).
//
// Primary navigation: seven horizontal destinations (Owner navigation decision,
// 2026-12-08). Secondary navigation: the Framework perspectives applicable to the
// selected subject, with the subject held stable while the perspective changes
// (UX/IA §18). Foundation is Layer 0, never a seventh stage (DL-153).

import { DESTINATIONS, buildPath } from "./routes.js";

// Canon subject icons on the subject tabs. Tabs draw icons at 20 px, so Places uses
// its 16-20 px optical size (visual identity specification §15.7).
const TAB_ICONS = Object.freeze({ people: "people", places: "places-small", assets: "assets" });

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

// Perspectives that accepted architecture establishes for each subject in #226:
// People > Identity (Voice Identity, #225), Places > Foundation (Room Interaction
// Functions). Settings are never invented for symmetry (UX/IA §18); later issues add
// perspectives only as architecture establishes them. Assets arrive with #222.
export const APPLICABLE = Object.freeze({
  people: Object.freeze(["identity"]),
  places: Object.freeze(["foundation"]),
  assets: Object.freeze([]),
});

export function perspectivesFor(destination) {
  const applicable = APPLICABLE[destination] ?? [];
  return LAYERS.filter((layer) => applicable.includes(layer.key));
}

// The perspective shown for a selected subject: the requested one if applicable,
// otherwise the first applicable perspective, otherwise none.
export function currentPerspective(route) {
  if (!route.valid || route.subjectId === null) {
    return null;
  }
  const available = perspectivesFor(route.destination);
  const requested = available.find((layer) => layer.key === route.perspective);
  return requested ?? available[0] ?? null;
}

// Path to another perspective of the same subject: the subject never changes.
export function perspectivePath(route, perspectiveKey) {
  if (!route.valid || route.subjectId === null) {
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

// Overview order for the Home explainer: the stack read top to bottom, stage 6 to
// stage 1, with Layer 0 Foundation beneath (DL-153).
export function stackOrder() {
  return [...LAYERS.slice(1)].reverse().concat(LAYERS[0]);
}
