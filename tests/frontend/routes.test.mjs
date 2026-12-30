// Route handling for the BehavesWell Core panel (Issue #226, Owner decision O5).
// Run: node --test "tests/frontend/*.test.mjs"

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  DESTINATIONS,
  PANEL_PREFIX,
  breadcrumbs,
  buildPath,
  parseRoute,
} from "../../custom_components/htbw/frontend/routes.js";

test("the panel root is Framework, the page that opens", () => {
  for (const path of ["", "/", undefined]) {
    const route = parseRoute(path);
    assert.equal(route.valid, true);
    assert.equal(route.destination, "framework");
    assert.equal(route.subjectId, null);
  }
});

test("every primary destination except Framework has its own route", () => {
  for (const destination of DESTINATIONS.filter((d) => d !== "framework")) {
    const route = parseRoute(`/${destination}`);
    assert.equal(route.valid, true, destination);
    assert.equal(route.destination, destination);
  }
});

test("Framework has one canonical URL, the panel root", () => {
  assert.equal(parseRoute("/home").valid, false);
  assert.equal(parseRoute("/framework").valid, false);
  assert.equal(buildPath({ destination: "framework" }), PANEL_PREFIX);
});

test("a selected subject, perspective and topic are parsed", () => {
  const route = parseRoute("/places/area_den/foundation/interaction-functions");
  assert.deepEqual({ ...route }, {
    valid: true,
    path: "/places/area_den/foundation/interaction-functions",
    destination: "places",
    subjectId: "area_den",
    perspective: "foundation",
    topic: "interaction-functions",
  });
});

test("query strings and fragments do not change the route", () => {
  assert.equal(parseRoute("/people/alex?tab=1#top").subjectId, "alex");
});

test("unknown, malformed and over-long routes are not found", () => {
  for (const path of [
    "/framework",
    "/identity",
    "/settings/extra",
    "/readiness/x",
    "/people/a/b/c/d",
    "/people/%2F..%2F",
    "/people/%E0%A4%A",
    "/people/<script>",
    "/people/a b",
  ]) {
    assert.equal(parseRoute(path).valid, false, path);
  }
});

test("the Framework is never a top-level destination", () => {
  for (const stage of ["foundation", "truth", "identity", "concierge"]) {
    assert.equal(parseRoute(`/${stage}`).valid, false, stage);
  }
});

test("buildPath round-trips through parseRoute", () => {
  const parts = { destination: "people", subjectId: "alex", perspective: "identity", topic: null };
  const path = buildPath(parts);
  assert.equal(path, "/htbw/people/alex/identity");
  const route = parseRoute(path.slice(PANEL_PREFIX.length));
  assert.equal(route.subjectId, "alex");
  assert.equal(route.perspective, "identity");
});

test("buildPath refuses unknown destinations and subjects of non-subject destinations", () => {
  assert.throws(() => buildPath({ destination: "home" }));
  assert.throws(() => buildPath({ destination: "entire-home", subjectId: "x" }));
});

test("breadcrumbs use supplied labels, never raw identifiers when labels exist", () => {
  const route = parseRoute("/places/area_den/foundation");
  const crumbs = breadcrumbs(route, {
    destinationLabel: "Places",
    subjectLabel: "Den",
    perspectiveLabel: "Foundation",
  });
  assert.deepEqual(crumbs, [
    { label: "Places", path: "/htbw/places" },
    { label: "Den", path: "/htbw/places/area_den" },
    { label: "Foundation", path: "/htbw/places/area_den/foundation" },
  ]);
  assert.deepEqual(breadcrumbs(parseRoute("")), []);
  assert.deepEqual(breadcrumbs(parseRoute("/nope")), []);
});
