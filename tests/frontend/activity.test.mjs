// Activity & Evidence, the Overview's supporting column (DL-278; WP-30B). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { SHOWN_FIRST, activityColumn } from "../../custom_components/htbw/frontend/activity.js";
import { renderEntireHomeOverview } from "../../custom_components/htbw/frontend/entire-home.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";

const live = { hass: { language: "en-US", locale: { language: "en-US", time_format: "12", time_zone: "server" }, config: { time_zone: "America/Chicago" } } };
const item = (kind, extra = {}) => ({ at: "2026-01-02T18:30:00+00:00", kind, name: null, capabilities: [], basis: null, actor: { who: "you", name: null }, ...extra });
const column = (activity) => String(activityColumn({ view: { items: [], activity } }, live));

test("there is no column without anything to show, and unreadable is said (BW-REQ-2532)", () => {
  for (const activity of [undefined, null, { items: [], more: false }]) {
    assert.equal(column(activity), "");
  }
  assert.equal(String(activityColumn(null, live)), "");
  assert.match(column({ items: null, more: false }), /data-activity-unavailable>What was changed can&#39;t be read/);
});

test("each change says what, when and by whom, escaped", () => {
  const text = column({
    items: [
      item("connected", { name: "Work <b>", capabilities: ["calendar"] }),
      item("posture", { name: "Night", actor: { who: "someone", name: null } }),
      item("caretaker_assigned", { name: "Sam", actor: { who: "person", name: "Sam <i>" } }),
      item("disconnected", { name: "Mail", capabilities: ["mail"], basis: "capability_moved", actor: { who: "automatic", name: null } }),
      item("new_kind", { actor: { who: "new", name: null } }),
    ],
    more: false,
  });
  assert.match(text, /<aside class="overview-side" aria-labelledby="overview-activity-title">/);
  assert.match(text, /Work &lt;b&gt; connected \(Calendar\)/);
  assert.match(text, /<time datetime="2026-01-02T18:30:00\+00:00">Fri, Jan 2, 2026, 12:30\sPM<\/time> · by you/);
  assert.match(text, /Room Posture set to Night[^]*by somebody else/);
  assert.match(text, /by Sam &lt;i&gt;/);
  assert.match(text, /It now belongs somewhere else\.[^]*automatically/);
  assert.match(text, /Something was changed[^]*no longer in Home Assistant/);
});

test("many capabilities set together are counted, a few are named", () => {
  const kinds = STRINGS.activity.kinds;
  assert.equal(kinds.permissions(null, ["A", "B"]), "Permissions changed for A, B");
  assert.equal(kinds.permissions(null, ["A", "B", "C", "D"]), "Permissions set for 4 capabilities");
  assert.equal(kinds.confirm(null, ["A"]), "Confirm who is asking changed for A");
  assert.equal(kinds.confirm(null, ["A", "B", "C", "D"]), "Confirm who is asking changed for 4 capabilities");
  for (const words of Object.values(kinds)) {
    assert.doesNotMatch(words(null, ["Kind"]).concat(words("Name", ["Kind"])), /undefined/);
  }
});

test("older changes are folded, and a limit is said", () => {
  const items = Array.from({ length: SHOWN_FIRST + 2 }, () => item("person_setup"));
  const text = column({ items, more: true });
  assert.match(text, /<details class="activity-older"><summary>Show 2 older changes<\/summary>/);
  assert.match(text, new RegExp(`Only the latest ${items.length} are shown`));
});

test("it stands beside the sections, never inside one", () => {
  const text = String(renderEntireHomeOverview({ isAdmin: true, setupPath: "/s", overview: { view: { items: [], activity: { items: [item("home_setup")], more: false } }, events: {} }, live }));
  assert.match(text, /<\/div><aside class="overview-side"[^]*<\/aside><\/div><\/section>$/);
});
