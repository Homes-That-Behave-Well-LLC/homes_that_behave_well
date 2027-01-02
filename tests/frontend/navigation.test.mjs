// Primary navigation and selected-subject continuity (Issue #226, Owner decision O5).

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  LAYERS,
  PRIMARY,
  activeDestination,
  currentPerspective,
  perspectivePath,
  perspectivesFor,
  resolvePerspective,
  stackOrder,
} from "../../custom_components/htbw/frontend/navigation.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";

test("primary navigation is the seven approved destinations, in order", () => {
  assert.deepEqual(
    PRIMARY.map((item) => item.key),
    ["framework", "people", "places", "assets", "entire-home", "readiness", "help"],
  );
  assert.equal(PRIMARY[0].path, "/htbw");
  assert.equal(PRIMARY[2].path, "/htbw/places");
});

test("subject tabs carry canon subject icons; Places uses its small optical size", () => {
  const icons = Object.fromEntries(PRIMARY.map((item) => [item.key, item.icon]));
  assert.deepEqual(icons, {
    framework: null,
    people: "people",
    places: "places-small",
    assets: "assets",
    "entire-home": "entire-home",
    readiness: null,
    help: null,
  });
});

test("the active destination follows the route, including beneath a subject", () => {
  assert.equal(activeDestination(parseRoute("")), "framework");
  assert.equal(activeDestination(parseRoute("/settings")), "entire-home");
  assert.equal(activeDestination(parseRoute("/places/area_den/foundation")), "places");
  assert.equal(activeDestination(parseRoute("/nope")), null);
});

test("Foundation is Layer 0 and the six stages follow in order", () => {
  assert.deepEqual(
    LAYERS.map((layer) => [layer.key, layer.layer]),
    [
      ["foundation", 0],
      ["truth", 1],
      ["identity", 2],
      ["operational-trust", 3],
      ["stewardship", 4],
      ["continuity", 5],
      ["concierge", 6],
    ],
  );
});

test("the Framework stack reads stage 6 down to stage 1, with Foundation beneath", () => {
  assert.deepEqual(
    stackOrder().map((layer) => layer.layer),
    [6, 5, 4, 3, 2, 1, 0],
  );
});

test("only perspectives accepted architecture establishes are offered", () => {
  // A Place, and a Person, have the Overview and Setup tabs (DL-214, WP-19; DL-227, WP-20).
  assert.deepEqual(perspectivesFor("places").map((l) => l.key), ["overview", "setup"]);
  assert.deepEqual(perspectivesFor("people").map((l) => l.key), ["overview", "setup"]);
  assert.deepEqual({ ...perspectivesFor("people")[1] }, { key: "setup", tab: true }, "a Person's Setup names no single Framework stage");
  assert.deepEqual(perspectivesFor("assets").map((tab) => tab.key), ["overview", "setup"]);
  assert.deepEqual(perspectivesFor("settings"), []);
});

test("a subject without a requested perspective shows its first applicable one", () => {
  // A Place opens on Overview, its default tab (WP-19 test A).
  assert.equal(currentPerspective(parseRoute("/places/area_den")).key, "overview");
  assert.equal(currentPerspective(parseRoute("/assets/asset~1")).key, "overview");
  assert.equal(currentPerspective(parseRoute("/places")), null);
});

test("changing perspective keeps the selected subject", () => {
  const route = parseRoute("/people/alex");
  assert.equal(currentPerspective(route).key, "overview", "a Person opens on Overview");
  assert.equal(perspectivePath(route, "setup"), "/htbw/people/alex/setup");
  const after = parseRoute(perspectivePath(route, "setup").slice("/htbw".length));
  assert.equal(after.destination, "people");
  assert.equal(after.subjectId, "alex");
  // The earlier Identity link opens the Overview, which holds Voice Identity's status.
  assert.equal(currentPerspective(parseRoute("/people/alex/identity")).key, "overview");
});

test("a Place's tabs keep the Place; the earlier Foundation link opens Setup", () => {
  const route = parseRoute("/places/area_den");
  assert.equal(perspectivePath(route, "setup"), "/htbw/places/area_den/setup");
  assert.equal(perspectivePath(route, "overview"), "/htbw/places/area_den/overview");
  const after = parseRoute(perspectivePath(route, "setup").slice("/htbw".length));
  assert.equal(after.subjectId, "area_den");
  assert.equal(currentPerspective(after).key, "setup");
  assert.equal(currentPerspective(parseRoute("/places/area_den/foundation")).key, "setup");
  assert.equal(resolvePerspective("places", "foundation").key, "setup");
  assert.equal(resolvePerspective("places", "identity"), null);
  assert.equal(resolvePerspective("people", "setup").key, "setup");
  assert.equal(resolvePerspective("people", "foundation"), null);
  // Setup holds the Foundation (Layer 0) configuration, and says so.
  // Setup spans several Framework responsibilities, in sections (DL-239), so it names none.
  assert.deepEqual({ ...resolvePerspective("places", "setup") }, { key: "setup", tab: true });
});

test("a perspective cannot exist without a subject, or outside its subject", () => {
  assert.throws(() => perspectivePath(parseRoute("/people"), "setup"));
  assert.throws(() => perspectivePath(parseRoute("/people/alex"), "identity"), "only canonical tabs are linked");
  assert.throws(() => perspectivePath(parseRoute("/people/alex"), "foundation"));
  assert.throws(() => perspectivePath(parseRoute("/places/area_den"), "foundation"), "only canonical tabs are linked");
});
