// Merged Place resource selectors (#226; DL-125, DL-170 F): the panel offers exactly what
// the backend marks in scope for the union of the constituent Areas, narrows only by
// Show all, availability, Labels and the group's own members, and never by Area name or
// integration. Modelled on the Owner's Living Room + Dining Room + Kitchen report.
// Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { groupOptions, renderVocabularyEditor } from "../../custom_components/htbw/frontend/vocabulary.js";

const option = (id, area, extra = {}) => ({
  id,
  kind: "entity",
  domain: id.split(".")[0],
  label: id,
  area_name: area,
  in_area: area !== "Den" && area !== null,
  in_scope: area !== "Den" && area !== null,
  exists: true,
  available: true,
  labels: [],
  ...extra,
});

const MEDIA = [
  option("media_player.living_room_sonos", "Living Room", { labels: ["speaker"] }),
  option("media_player.living_room_sonos_beam", "Living Room", { labels: ["speaker"] }),
  option("media_player.kitchen_sonos", "Kitchen", { labels: ["speaker"] }),
  option("media_player.appletv_living_room", "Living Room"),
  option("media_player.dining_sonos", "Dining Room", { available: false, labels: ["speaker"] }),
  option("media_player.den_sonos", "Den", { labels: ["speaker"] }),
  option("media_player.kitchen_sonos_2", null),
];
const LIGHTING = [
  option("light.living_room_ceiling", "Living Room"),
  option("light.dining_chandelier", "Dining Room"),
  option("light.kitchen_pendants", "Kitchen"),
  option("light.den_lamp", "Den"),
];
const PLACE = {
  kind: "merged",
  capability_ids: ["media", "lighting"],
  capability_kinds: { media: "entity", lighting: "entity" },
  labels: [{ label_id: "speaker", name: "Speaker" }],
  capabilities: { media: MEDIA, lighting: LIGHTING },
  vocabulary: [],
};
const ids = (options) => options.map((o) => o.id);
const group = (capability, targets = [], labels = []) => ({ name: "G", capability, targets, labels });

test("Merged Place: every constituent Area's resources are offered without Show all", () => {
  assert.deepEqual(ids(groupOptions(PLACE, [group("media")], 0, "new", false)), [
    "media_player.living_room_sonos",
    "media_player.living_room_sonos_beam",
    "media_player.kitchen_sonos",
    "media_player.appletv_living_room",
  ]);
  // Not Media-specific: Lighting follows the same union.
  assert.deepEqual(ids(groupOptions(PLACE, [group("lighting")], 0, "new", false)), [
    "light.living_room_ceiling",
    "light.dining_chandelier",
    "light.kitchen_pendants",
  ]);
});

test("Show all adds other Areas and no-Area resources; unavailable ones are never offered", () => {
  const all = ids(groupOptions(PLACE, [group("media")], 0, "new", true));
  assert.ok(all.includes("media_player.den_sonos") && all.includes("media_player.kitchen_sonos_2"));
  // An unavailable speaker in a member Area is offered neither way (Owner decision, #226):
  // Show all does not reveal it, which distinguishes availability from Area scope.
  assert.ok(!all.includes("media_player.dining_sonos"));
  assert.ok(!ids(groupOptions(PLACE, [group("media")], 0, "new", false)).includes("media_player.dining_sonos"));
  assert.equal(new Set(all).size, all.length, "no duplicate candidates");
});

test("Label filtering and the group's own members narrow the union, nothing else does", () => {
  // The Speaker Label tags all three member-Area Sonos devices, so the Kitchen speaker stays.
  assert.deepEqual(ids(groupOptions(PLACE, [group("media", [], ["speaker"])], 0, "new", false)), [
    "media_player.living_room_sonos",
    "media_player.living_room_sonos_beam",
    "media_player.kitchen_sonos",
  ]);
  // A member already in the group is its own row, not a new choice.
  const groups = [group("media", ["media_player.kitchen_sonos"])];
  assert.ok(!ids(groupOptions(PLACE, groups, 0, "new", false)).includes("media_player.kitchen_sonos"));
  assert.ok(ids(groupOptions(PLACE, groups, 0, 0, false)).includes("media_player.kitchen_sonos"));
  const view = String(renderVocabularyEditor(PLACE, { showAll: {} }, groups, "").value);
  assert.match(view, /data-value="media_player\.kitchen_sonos"/);
});
