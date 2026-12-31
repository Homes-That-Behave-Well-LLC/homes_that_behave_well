// Other names for the same devices in the vocabulary card (DL-288). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

const load = (name) => import(new URL(`../../custom_components/htbw/frontend/${name}`, import.meta.url).href);
const { cardProblem, groupDirty, groupProblem, groupSaveReady, otherNames, resourcesPayload, setGroupAlso, startGroups, vocabularyPayload } =
  await load("vocabulary.js");

const target = (id) => ({ id });
const place = {
  vocabulary: [
    { name: "Shade", capability: "covers", targets: [target("a")], also_called: ["Blind"] },
    { name: "Lamp", capability: "lighting", targets: [target("b")] },
  ],
};

test("BW-REQ-2578: names are typed with commas, tidied, and kept once", () => {
  assert.deepEqual(otherNames({ name: "Shade", also: " Blinds,  window   cover, blinds, shade, ," }), ["Blinds", "window cover"]);
  assert.deepEqual(otherNames({ name: "Shade" }), []);
});

test("a changed name lights Save, and typing the same again does not", () => {
  const groups = startGroups(place);
  assert.equal(groups[0].also, "Blind");
  assert.equal("also" in groups[1], false);
  assert.equal(setGroupAlso(groups, 1, ""), groups);
  const changed = setGroupAlso(groups, 0, "Blind, Curtain");
  assert.equal(groupDirty(place, changed[0]), true);
  assert.equal(groupSaveReady(place, changed, 0), true);
  assert.equal(groupDirty(place, setGroupAlso(changed, 0, "Blind ,")[0]), false);
});

test("one name means one thing, whichever field it is in", () => {
  const groups = setGroupAlso(startGroups(place), 1, "blind");
  assert.equal(cardProblem(place, groups, 1), "duplicate");
  assert.equal(groupSaveReady(place, groups, 1), false);
  assert.deepEqual(groupProblem(groups), { kind: "duplicate", n: 2 });
  assert.equal(groupProblem(startGroups(place)), null);
});

test("what is sent has other names only where there are some", () => {
  const groups = startGroups(place);
  assert.deepEqual(vocabularyPayload(groups).map((g) => g.also_called), [["Blind"], undefined]);
  assert.deepEqual(resourcesPayload(groups)[1], { name: "Lamp", capability: "lighting", resources: ["b"] });
  assert.deepEqual(resourcesPayload(groups)[0].also_called, ["Blind"]);
});
