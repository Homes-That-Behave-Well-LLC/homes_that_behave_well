// Route model for the BehavesWell Core panel (Issue #226; UX/IA §18-§19).
//
// The panel receives Home Assistant's route object: prefix "/htbw" and the rest of
// the URL as path. Routes are subject-first:
//   /htbw                                      Home
//   /htbw/<destination>                        a primary destination
//   /htbw/<subject type>/<id>                  a selected Person, Place or Asset
//   /htbw/<subject type>/<id>/<perspective>[/<topic>]
// The Framework is never a top-level destination: a perspective exists only beneath
// a selected subject.

export const PANEL_PREFIX = "/htbw";

// Primary destinations, in navigation order. Home is the panel root.
export const DESTINATIONS = Object.freeze([
  "home",
  "people",
  "places",
  "assets",
  "readiness",
  "settings",
  "help",
]);

// The three commissioning subjects (UX/IA §18).
export const SUBJECT_DESTINATIONS = Object.freeze(["people", "places", "assets"]);

const SEGMENT = /^[A-Za-z0-9._~-]+$/;

function notFound(path) {
  return Object.freeze({
    valid: false,
    path,
    destination: null,
    subjectId: null,
    perspective: null,
    topic: null,
  });
}

function decodeSegment(segment) {
  try {
    const decoded = decodeURIComponent(segment);
    return SEGMENT.test(decoded) ? decoded : null;
  } catch {
    return null;
  }
}

export function parseRoute(path) {
  const text = typeof path === "string" ? path : "";
  const raw = text.split("?")[0].split("#")[0];
  const parts = raw.split("/").filter((part) => part !== "");
  if (parts.length === 0) {
    return Object.freeze({
      valid: true,
      path: text,
      destination: "home",
      subjectId: null,
      perspective: null,
      topic: null,
    });
  }
  const segments = parts.map(decodeSegment);
  if (segments.includes(null)) {
    return notFound(text);
  }
  const [destination, subjectId = null, perspective = null, topic = null] = segments;
  if (destination === "home" || !DESTINATIONS.includes(destination)) {
    return notFound(text);
  }
  const isSubject = SUBJECT_DESTINATIONS.includes(destination);
  if ((!isSubject && segments.length > 1) || segments.length > 4) {
    return notFound(text);
  }
  return Object.freeze({ valid: true, path: text, destination, subjectId, perspective, topic });
}

export function buildPath({ destination, subjectId = null, perspective = null, topic = null }) {
  if (!DESTINATIONS.includes(destination)) {
    throw new Error(`Unknown destination: ${destination}`);
  }
  if (destination === "home") {
    return PANEL_PREFIX;
  }
  const parts = [destination];
  if (subjectId !== null) {
    if (!SUBJECT_DESTINATIONS.includes(destination)) {
      throw new Error(`${destination} has no subjects`);
    }
    parts.push(subjectId);
    if (perspective !== null) {
      parts.push(perspective);
      if (topic !== null) {
        parts.push(topic);
      }
    }
  }
  return `${PANEL_PREFIX}/${parts.map(encodeURIComponent).join("/")}`;
}

// Breadcrumbs for a route (UX/IA §19). Labels are supplied by the caller so that
// subject names come from Home Assistant, never from the route itself.
export function breadcrumbs(route, { destinationLabel, subjectLabel, perspectiveLabel } = {}) {
  if (!route.valid || route.destination === "home") {
    return [];
  }
  const crumbs = [
    { label: destinationLabel ?? route.destination, path: buildPath({ destination: route.destination }) },
  ];
  if (route.subjectId !== null) {
    crumbs.push({
      label: subjectLabel ?? route.subjectId,
      path: buildPath({ destination: route.destination, subjectId: route.subjectId }),
    });
    if (route.perspective !== null && perspectiveLabel) {
      crumbs.push({
        label: perspectiveLabel,
        path: buildPath({
          destination: route.destination,
          subjectId: route.subjectId,
          perspective: route.perspective,
        }),
      });
    }
  }
  return crumbs;
}
