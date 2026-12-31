// Which trackers may help recognize a Person (WP-21, WP-23; DL-271). Synthetic data only.
import assert from "node:assert/strict";
import { test } from "node:test";

import { renderPersonSetup } from "../../custom_components/htbw/frontend/people.js";
import { trackerEvidenceCard } from "../../custom_components/htbw/frontend/tracker-evidence.js";

const TRACKER = (extra = {}) => ({ entity_id: "device_tracker.watch", name: "Watch <b>", allowed: false, paused: false, restored_off: false, reliability: null, reason: null, room: "Office", ...extra });
const PERSON = (trackers, extra = {}) => ({ person_id: "alex", name: "Alex", is_self: true, tracker_evidence: { access: "open", blocker: null, trackers }, ...extra });
const card = (person, state) => String(trackerEvidenceCard(person, state).value ?? trackerEvidenceCard(person, state));

test("a tracker starts off, says its room, and shows how reliable it is, to set once it is on", () => {
  const off = card(PERSON([TRACKER()]));
  assert.match(off, /data-tracker-allow="device_tracker\.watch"[^>]*> Use this to help recognize me and explain what happened/);
  assert.ok(!/data-tracker-allow[^>]*( checked| disabled)/.test(off));
  assert.match(off, /Watch &lt;b&gt;/, "names are escaped");
  assert.match(off, /Now in: Office/);
  assert.match(off, /data-tracker-reliability[^>]* disabled/, "seen, not available yet");
  assert.match(off, /<option value="moderate" selected>/);
  assert.ok(off.includes("once the device is turned on above"));
  const on = card(PERSON([TRACKER({ allowed: true, reliability: "high", room: null })]));
  assert.match(on, /data-tracker-allow="device_tracker\.watch"[^>]* checked/);
  for (const [value, label] of [["low", "Low: "], ["moderate", "Moderate: "], ["high", "High: "], ["very_high", "Very High: "]]) {
    assert.match(on, new RegExp(`<option value="${value}"[^>]*>${label}[^<]+</option>`));
  }
  assert.match(on, /<option value="high" selected>/);
  assert.match(on, /No room reported right now/);
});

test("one that can't be used is shown but not available, with why; on, it can still be turned off", () => {
  for (const reason of ["no_room", "shared", "not_registered"]) {
    const view = card(PERSON([TRACKER({ reason })]));
    assert.match(view, /data-tracker-allow[^>]* disabled/);
    assert.match(view, new RegExp(`data-tracker-reason="${reason}">Not available: `));
    assert.ok(!/data-tracker-allow[^>]* disabled/.test(card(PERSON([TRACKER({ reason, allowed: true, reliability: "low" })]))));
  }
});

test("someone with a caretaker can only turn one off; a caretaker sees whose it is", () => {
  const held = [TRACKER({ allowed: true, reliability: "low", paused: true }), TRACKER({ entity_id: "device_tracker.phone" })];
  const own = card(PERSON(held, { tracker_evidence: { access: "open", blocker: "caretaker_required", trackers: held } }));
  assert.match(own, /data-tracker-caretaker/);
  assert.ok(!/data-tracker-allow="device_tracker\.watch"[^>]* disabled/.test(own));
  assert.match(own, /data-tracker-allow="device_tracker\.phone"[^>]* disabled/);
  assert.match(own, /data-tracker-reliability[^>]* disabled/);
  assert.ok(!own.includes("tracker-confirm"));
  assert.match(card(PERSON(held, { is_self: false })), /Use this to help recognize Alex/);
});

test("after a restore: still off is said, and one that is paused asks to be confirmed", () => {
  assert.match(card(PERSON([TRACKER({ restored_off: true })])), /data-tracker-restored/);
  const view = card(PERSON([TRACKER({ allowed: true, reliability: "high", paused: true })]));
  assert.match(view, /data-tracker-paused/);
  assert.match(view, /data-action="tracker-confirm" data-entity-id="device_tracker\.watch"/);
});

test("private, unreadable and empty each say so; saving and its outcome are announced", () => {
  assert.equal(trackerEvidenceCard({ person_id: "alex" }), "");
  for (const access of ["private", "unavailable"]) {
    const view = card(PERSON([], { tracker_evidence: { access } }));
    assert.match(view, new RegExp(`data-tracker-access="${access}"`));
    assert.ok(!view.includes("data-tracker-allow"));
  }
  assert.match(card(PERSON([])), /data-tracker-none/);
  const person = PERSON([TRACKER()]);
  assert.match(card(person, { pending: true }), /data-tracker-allow[^>]* disabled[\s\S]*role="status">Saving/);
  assert.match(card(person, { saved: true }), /role="status" tabindex="-1" data-tracker-saved>Saved\./);
  assert.match(card(person, { error: "not_saved" }), /role="alert" tabindex="-1" data-tracker-error>Your changes could not be saved/);
  assert.match(card(person, { error: "other" }), /This change is not available/);
});

test("an administrator adds and removes devices from the card; anybody else is told who can (DL-282)", () => {
  const draw = (person, admin) => String(trackerEvidenceCard(person, null, admin).value);
  const closed = PERSON([], { tracker_evidence: { access: "private" } });
  for (const person of [PERSON([TRACKER()]), PERSON([]), closed]) {
    assert.match(draw(person, true), /data-action="edit-person" data-person-id="alex" data-mode="update"[^>]*>Add or remove devices</);
    assert.ok(!draw(person, false).includes("edit-person"));
    assert.match(draw(person, false), /data-tracker-admin/);
  }
});

test("the card is part of Identity on the Person's Setup page", () => {
  const data = { ...PERSON([TRACKER()]), presence: "home", device_trackers: [], voice_identity: { blocker: "private" }, editable: true };
  const page = renderPersonSetup({ status: "ready", data, error: null }, { isAdmin: false, tracker: { personId: "alex", saved: true } }).value;
  assert.ok(page.indexOf("person-voice-title") < page.indexOf("tracker-evidence-title"));
  assert.match(page, /data-tracker-saved/);
  const other = renderPersonSetup({ status: "ready", data, error: null }, { isAdmin: false, tracker: { personId: "sam", saved: true } }).value;
  assert.ok(!other.includes("data-tracker-saved"));
});
