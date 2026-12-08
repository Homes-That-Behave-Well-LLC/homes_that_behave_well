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
  stackOrder,
} from "../../custom_components/htbw/frontend/navigation.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";

test("primary navigation is the seven approved destinations, in order", () => {
  assert.deepEqual(
    PRIMARY.map((item) => item.key),
    ["home", "people", "places", "assets", "readiness", "settings", "help"],
  );
  assert.equal(PRIMARY[0].path, "/htbw");
  assert.equal(PRIMARY[2].path, "/htbw/places");
});

test("subject tabs carry canon subject icons; Places uses its small optical size", () => {
  const icons = Object.fromEntries(PRIMARY.map((item) => [item.key, item.icon]));
  assert.deepEqual(icons, {
    home: null,
    people: "people",
    places: "places-small",
    assets: "assets",
    readiness: null,
    settings: null,
    help: null,
  });
});

test("the active destination follows the route, including beneath a subject", () => {
  assert.equal(activeDestination(parseRoute("")), "home");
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

test("the Home stack reads stage 6 down to stage 1, with Foundation beneath", () => {
  assert.deepEqual(
    stackOrder().map((layer) => layer.layer),
    [6, 5, 4, 3, 2, 1, 0],
  );
});

test("only perspectives accepted architecture establishes are offered", () => {
  assert.deepEqual(perspectivesFor("people").map((l) => l.key), ["identity"]);
  assert.deepEqual(perspectivesFor("places").map((l) => l.key), ["foundation"]);
  assert.deepEqual(perspectivesFor("assets"), []);
  assert.deepEqual(perspectivesFor("settings"), []);
});

test("a subject without a requested perspective shows its first applicable one", () => {
  assert.equal(currentPerspective(parseRoute("/places/area_den")).key, "foundation");
  assert.equal(currentPerspective(parseRoute("/assets/boiler")), null);
  assert.equal(currentPerspective(parseRoute("/places")), null);
});

test("changing perspective keeps the selected subject", () => {
  const route = parseRoute("/people/alex");
  assert.equal(perspectivePath(route, "identity"), "/htbw/people/alex/identity");
  const after = parseRoute(perspectivePath(route, "identity").slice("/htbw".length));
  assert.equal(after.destination, "people");
  assert.equal(after.subjectId, "alex");
});

test("a perspective cannot exist without a subject, or outside its subject", () => {
  assert.throws(() => perspectivePath(parseRoute("/people"), "identity"));
  assert.throws(() => perspectivePath(parseRoute("/people/alex"), "foundation"));
});
