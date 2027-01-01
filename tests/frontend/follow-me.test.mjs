import assert from "node:assert/strict";
import { test } from "node:test";

import { followingCard } from "../../custom_components/htbw/frontend/follow-me.js";
import { renderPersonOverview } from "../../custom_components/htbw/frontend/people.js";

const text = (view, change) => String(followingCard(view, change).value ?? followingCard(view, change));
const VIEW = (state, to = null) => ({ access: "open", rooms: [], trackers: [], follow: { state, in: "the <b>Den</b>", to } });

test("nothing is shown while no music follows", () => {
  assert.equal(text(null), "");
  assert.equal(text({ access: "open" }), "");
  assert.equal(text({ access: "open" }, { error: true }), "");
});

test("it says where the music is and offers to stop; nothing about devices (DL-315)", () => {
  const card = text(VIEW("here"));
  assert.match(card, /data-following="here">Following you\. It&#39;s playing in the &lt;b&gt;Den&lt;\/b&gt; now\.</);
  assert.match(card, /data-action="follow-stop">Stop following</);
  assert.ok(!/pending|device/i.test(card));
});

test("a pending move, and why the music stays", () => {
  assert.match(text(VIEW("pending", "the Study")), /Follow-me pending.*The music will move to the Study once you&#39;ve settled there/s);
  assert.match(text(VIEW("paused", "the Study")), /It&#39;s paused in.*when it plays again/s);
  assert.match(text(VIEW("busy", "the Study")), /Not moving.*already playing in the Study, so yours stays/s);
  assert.ok(!text(VIEW("busy", "the Study")).includes("pending"));
  assert.match(text(VIEW("stays", "the Study")), /can&#39;t move to the Study right now/);
});

test("stopping, stopped and not stopped", () => {
  assert.match(text(VIEW("here"), { pending: true }), /data-action="follow-stop" disabled>Stopping/);
  assert.match(text(VIEW("here"), { error: true }), /role="alert".*still follows you/);
  assert.match(text({ access: "open", follow: null }, { done: true, staysIn: "the Den" }), /role="status".*It stays in the Den\./);
  assert.match(text({}, { done: true, staysIn: null }), /no longer follows you\.</);
});

test("the Overview has a Continuity section only while it is on", () => {
  const person = { person_id: "alex", name: "Alex", is_self: true, presence: "home", device_trackers: [] };
  const page = (presence) => renderPersonOverview({ status: "ready", data: person }, { presence }).value;
  assert.match(page(VIEW("here")), /Follow me/);
  assert.ok(!page({ access: "private" }).includes("Follow me"));
  assert.ok(!page(null).includes("What Should Be Remembered"));
});
