// Frontend state transitions and error handling (Issue #226, Owner decision O5).

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  APP_INFO,
  INITIAL,
  describeError,
  loadAppInfo,
  transition,
} from "../../custom_components/htbw/frontend/view-state.js";

const INFO = { version: "0.3.0", is_admin: false, person_id: null };

test("load then loaded reaches ready with the data", () => {
  const loading = transition(INITIAL, { type: "load" });
  assert.equal(loading.status, "loading");
  const ready = transition(loading, { type: "loaded", data: INFO });
  assert.deepEqual({ ...ready }, { status: "ready", data: INFO, error: null });
});

test("load then failed reaches error with a described kind", () => {
  const loading = transition(INITIAL, { type: "load" });
  const failed = transition(loading, { type: "failed", error: { code: "not_system_user" } });
  assert.equal(failed.status, "error");
  assert.deepEqual({ ...failed.error }, { kind: "unauthorized" });
});

test("results that arrive when not loading are ignored", () => {
  assert.equal(transition(INITIAL, { type: "loaded", data: INFO }), INITIAL);
  const ready = transition(transition(INITIAL, { type: "load" }), { type: "loaded", data: INFO });
  assert.equal(transition(ready, { type: "failed", error: {} }), ready);
});

test("retry keeps the last data while reloading and clears the error", () => {
  const ready = transition(transition(INITIAL, { type: "load" }), { type: "loaded", data: INFO });
  const reloading = transition(ready, { type: "load" });
  assert.equal(reloading.status, "loading");
  assert.equal(reloading.data, INFO);
  assert.equal(reloading.error, null);
});

test("reset and unknown events", () => {
  const loading = transition(INITIAL, { type: "load" });
  assert.equal(transition(loading, { type: "reset" }), INITIAL);
  assert.equal(transition(loading, { type: "other" }), loading);
});

test("errors are described without exposing their messages", () => {
  assert.equal(describeError({ code: "unauthorized", message: "secret detail" }).kind, "unauthorized");
  assert.equal(describeError({ code: "only_active_user" }).kind, "unauthorized");
  assert.equal(describeError(3).kind, "connection");
  assert.equal(describeError({ code: "connection_lost" }).kind, "connection");
  assert.equal(describeError(new Error("boom")).kind, "unknown");
  assert.equal(describeError(undefined).kind, "unknown");
  assert.equal(Object.keys(describeError({ code: "x", message: "m" })).join(), "kind");
});

test("loadAppInfo dispatches load then loaded on success", async () => {
  const events = [];
  const calls = [];
  const hass = { callWS: async (message) => (calls.push(message), INFO) };
  await loadAppInfo(hass, (event) => events.push(event));
  assert.deepEqual(calls, [{ ...APP_INFO }]);
  assert.deepEqual(events, [{ type: "load" }, { type: "loaded", data: INFO }]);
});

test("loadAppInfo dispatches failed and never throws when the call rejects", async () => {
  const events = [];
  const hass = { callWS: async () => Promise.reject({ code: 3 }) };
  await loadAppInfo(hass, (event) => events.push(event));
  assert.deepEqual(events.map((e) => e.type), ["load", "failed"]);
  let state = INITIAL;
  for (const event of events) {
    state = transition(state, event);
  }
  assert.equal(state.status, "error");
  assert.equal(state.error.kind, "connection");
});
