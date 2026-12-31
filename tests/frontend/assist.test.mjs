// Assist in the top bar: Home Assistant's own window, where Home Assistant has it (DL-286).

import assert from "node:assert/strict";
import { test } from "node:test";

import { hasAssist, openAssist } from "../../custom_components/htbw/frontend/assist.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import { renderHeader, renderShell } from "../../custom_components/htbw/frontend/views.js";

const hass = (...components) => ({ config: { components } });
const buttons = (markup) => [...markup.matchAll(/<button[^>]*data-action="open-assist"[^>]*>/g)].map((m) => m[0]);

test("both top bars offer Assist once, named for everyone", () => {
  // Verifies BW-REQ-2569 (DL-286).
  for (const narrow of [false, true]) {
    const found = buttons(renderHeader(parseRoute("/people"), { narrow, assist: true }).value);
    assert.equal(found.length, 1, `narrow=${narrow}`);
    assert.match(found[0], /aria-label="Open Assist" title="Assist"/);
    assert.equal(buttons(renderHeader(parseRoute("/people"), { narrow }).value).length, 0);
  }
});

test("Assist is offered only where Home Assistant has it", () => {
  // Verifies BW-REQ-2569 (DL-286).
  assert.ok(hasAssist(hass("person", "conversation")));
  for (const without of [undefined, null, {}, hass("person")]) {
    assert.ok(!hasAssist(without));
  }
  const shell = (live) => renderShell(parseRoute(""), { status: "ready", data: { version: "0.3.0" }, error: null }, { narrow: false, context: { live } }).value;
  assert.equal(buttons(shell({ hass: hass("conversation") })).length, 1);
  assert.equal(buttons(shell({ hass: hass() })).length, 0);
});

test("it asks Home Assistant for its own Assist window and starts no listening", () => {
  // Verifies BW-REQ-2569 (DL-286).
  const sent = [];
  openAssist({ dispatchEvent: (event) => sent.push(event) });
  assert.equal(sent.length, 1);
  const [event] = sent;
  assert.equal(event.type, "hass-action");
  assert.ok(event.bubbles && event.composed);
  assert.deepEqual(event.detail, { config: { tap_action: { action: "assist" } }, action: "tap" });
});
