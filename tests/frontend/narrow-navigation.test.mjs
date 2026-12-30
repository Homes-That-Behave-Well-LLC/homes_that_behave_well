// DEC-15 (DL-218, WP-11): the narrow-screen navigation correction of review §190.
//
// Node has no layout engine, so these tests pin the CSS contract and the unchanged markup.
// The layout itself was checked by rendered inspection (320, 360, 600, 644, 768, 900 and
// 1024 px panels, light and dark, narrow true and false) and needs the Owner's runtime check.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { PRIMARY } from "../../custom_components/htbw/frontend/navigation.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import { renderHeader } from "../../custom_components/htbw/frontend/views.js";

const PANEL = readFileSync(new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url), "utf8");
const STYLE = PANEL.slice(PANEL.indexOf("const STYLE = `"), PANEL.indexOf("`;", PANEL.indexOf("const STYLE = `")));
const squash = (text) => text.replace(/\s+/g, " ");

test("the wide header's navigation may shrink, so its own tab row scrolls instead of the page", () => {
  // Verifies BW-REQ-2273 (DEC-15, DL-218; WP-11).
  const css = squash(STYLE);
  assert.match(css, /\.app-header:not\(\.narrow\) nav\.primary \{ flex: 1 1 auto; min-width: 0; \}/);
  // The tab scroller it relies on is unchanged.
  assert.match(css, /nav\.primary ul, nav\.perspectives ul \{ display: flex; gap: 4px; margin: 0; padding: 0; list-style: none; overflow-x: auto; scrollbar-width: thin; \}/);
  // The header still wraps, so the navigation takes its own line when it does not fit.
  assert.match(css, /\.app-header \{ display: flex; flex-wrap: wrap;/);
});

test("touch targets, focus outlines and the current-tab mark are unchanged", () => {
  // Verifies BW-REQ-2273 (DEC-15, DL-218; WP-11).
  const css = squash(STYLE);
  assert.match(css, /nav\.primary a, nav\.perspectives a \{[^}]*min-height: 48px;[^}]*white-space: nowrap;/);
  assert.match(css, /a:focus-visible, button:focus-visible, summary:focus-visible, h1:focus-visible \{ outline: 2px solid var\(--primary-color\); outline-offset: 2px; \}/);
  assert.match(css, /nav\.primary a\[aria-current="page"\], nav\.perspectives a\[aria-current="page"\] \{ color: var\(--primary-color\); border-bottom-color: var\(--primary-color\); \}/);
});

test("the phone compact menu is untouched by the correction", () => {
  // Verifies BW-REQ-2273 (DEC-15, DL-218; WP-11).
  const css = squash(STYLE);
  assert.match(css, /nav\.primary\.compact ul \{ position: absolute;[^}]*overflow: visible;/);
  // The new rule never applies to the compact header.
  assert.doesNotMatch(css, /\.app-header\.narrow nav\.primary \{[^}]*min-width/);
});

test("a keyboard-focused tab is brought fully into view inside the header", () => {
  // Verifies BW-REQ-2273 (DEC-15, DL-218; WP-11).
  const handler = squash(PANEL.slice(PANEL.indexOf("_onFocusIn(event) {"), PANEL.indexOf("_onFocusIn(event) {") + 600));
  assert.match(handler, /target\.matches\("\.app-header:not\(\.narrow\) nav\.primary a"\)\) \{ target\.scrollIntoView\(\{ block: "nearest", inline: "nearest" \}\);/);
});

test("both headers keep every destination, in order, with the current one marked", () => {
  // Verifies BW-REQ-2273 (DEC-15, DL-218; WP-11).
  for (const narrow of [false, true]) {
    for (const item of PRIMARY) {
      const markup = renderHeader(parseRoute(item.key === "framework" ? "/" : `/${item.key}`), { narrow }).value;
      const hrefs = [...markup.matchAll(/<a href="([^"]+)" data-nav/g)].map((m) => m[1]);
      assert.deepEqual(hrefs, PRIMARY.map((p) => p.path), `narrow=${narrow}`);
      const current = [...markup.matchAll(/<a href="([^"]+)" data-nav aria-current="page"/g)].map((m) => m[1]);
      assert.deepEqual(current, [item.path], `narrow=${narrow} ${item.key}`);
    }
  }
});
