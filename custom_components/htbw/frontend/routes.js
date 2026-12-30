// Route model for the BehavesWell Core panel (Issue #226; UX/IA §18-§19).
//
// The panel receives Home Assistant's route object: prefix "/htbw" and the rest of
// the URL as path. Routes are subject-first:
//   /htbw                                      Framework, the page that opens
//   /htbw/<destination>                        a primary destination
//   /htbw/entire-home[/<tab>]                  the home itself, with its Overview and Setup (DL-273)
//   /htbw/<subject type>/<id>                  a selected Person, Place or Asset
//   /htbw/<subject type>/<id>/<perspective>[/<topic>]
// A Framework stage is never a top-level destination: a perspective exists only beneath
// a selected subject, and a tab beneath one or beneath Entire Home.

export const PANEL_PREFIX = "/htbw";

// Primary destinations, in navigation order (DL-273). Framework is the panel root.
export const DESTINATIONS = Object.freeze([
  "framework",
  "people",
  "places",
  "assets",
  "entire-home",
  "readiness",
  "help",
]);

// The three commissioning subjects (UX/IA §18).
export const SUBJECT_DESTINATIONS = Object.freeze(["people", "places", "assets"]);

// One subject of its own, so its tabs follow the destination directly.
export const TABBED_DESTINATIONS = Object.freeze(["entire-home"]);

// Where what is allowed in the home is set. Links to the earlier Settings page open it.
export const HOME_SETUP = Object.freeze({ destination: "entire-home", perspective: "setup" });
const FORMER_SETTINGS = "settings";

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
      destination: "framework",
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
  if (destination === FORMER_SETTINGS && segments.length === 1) {
    return Object.freeze({ valid: true, path: text, subjectId: null, topic: null, ...HOME_SETUP });
  }
  if (TABBED_DESTINATIONS.includes(destination)) {
    return segments.length > 2
      ? notFound(text)
      : Object.freeze({ valid: true, path: text, destination, subjectId: null, perspective: subjectId, topic: null });
  }
  if (destination === "framework" || !DESTINATIONS.includes(destination)) {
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
  if (destination === "framework") {
    return PANEL_PREFIX;
  }
  const parts = [destination];
  if (TABBED_DESTINATIONS.includes(destination) && perspective !== null) {
    parts.push(perspective);
  }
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
  if (!route.valid || route.destination === "framework") {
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
