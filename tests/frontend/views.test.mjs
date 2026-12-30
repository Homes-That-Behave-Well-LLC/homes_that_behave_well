// Rendering of the horizontal application shell (Issue #226, Owner decision O5).
// Views are pure functions returning escaped markup, so no browser is needed.

import assert from "node:assert/strict";
import { test } from "node:test";

import { escapeHtml, html, raw } from "../../custom_components/htbw/frontend/html.js";
import { ICONS } from "../../custom_components/htbw/frontend/icons.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";
import {
  icon,
  renderHeader,
  renderMain,
  renderShell,
  renderSubject,
  subjectIcon,
} from "../../custom_components/htbw/frontend/views.js";

const READY = Object.freeze({ status: "ready", data: { version: "0.3.0" }, error: null });
const count = (text, needle) => text.split(needle).length - 1;

test("html escapes interpolated values unless they are trusted markup", () => {
  assert.equal(escapeHtml(`<a href="x">'&'</a>`), "&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;");
  const name = "<img src=x onerror=alert(1)>";
  assert.equal(html`<b>${name}</b>`.value, "<b>&lt;img src=x onerror=alert(1)&gt;</b>");
  assert.equal(html`<b>${raw("<i>ok</i>")}</b>`.value, "<b><i>ok</i></b>");
  assert.equal(html`${null}${undefined}${false}${["a", "<"]}`.value, "a&lt;");
});

test("the canon icon set is complete", () => {
  const expected = [
    "foundation", "truth", "identity", "operational-trust", "stewardship", "continuity",
    "concierge", "people", "places", "places-small", "assets", "entire-home", "wordmark-core",
  ];
  assert.deepEqual(Object.keys(ICONS).sort(), [...expected].sort());
  for (const [name, entry] of Object.entries(ICONS)) {
    assert.match(entry.viewBox, /^[\d.]+ [\d.]+ [\d.]+ [\d.]+$/, name);
    assert.ok(entry.body.length > 0, name);
    assert.ok(!entry.body.includes("<script"), name);
  }
});

test("icons are decorative beside a label, or labelled images", () => {
  assert.match(icon("people", 20).value, /aria-hidden="true"/);
  assert.match(icon("people", 20, "People").value, /role="img" aria-label="People"/);
  assert.throws(() => icon("missing", 20));
});

test("Places switches to its small optical size at 20 px and below", () => {
  assert.equal(subjectIcon("places", 20).value, icon("places-small", 20).value);
  assert.equal(subjectIcon("places", 32).value, icon("places", 32).value);
});

test("the wide header shows the wordmark and seven horizontal destinations", () => {
  const header = renderHeader(parseRoute("/places"), { narrow: false }).value;
  assert.match(header, /class="wordmark"[^>]*height="32"[^>]*role="img" aria-label="BehavesWell Core"/);
  assert.equal(count(header, "data-nav"), 7);
  assert.equal(count(header, 'aria-current="page"'), 1);
  assert.match(header, /href="\/htbw\/places" data-nav aria-current="page"/);
  assert.match(header, /Review &amp; Readiness/);
  assert.match(header, /Help \/ About/);
  assert.ok(!header.includes("menu-toggle"));
  assert.ok(!header.includes("ha-menu"));
});

test("the narrow header offers the Home Assistant sidebar control and a compact menu", () => {
  const header = renderHeader(parseRoute("/people"), { narrow: true }).value;
  assert.match(header, /id="ha-menu"/);
  assert.match(header, /data-action="toggle-menu" aria-expanded="false" aria-controls="primary-menu"/);
  assert.match(header, /<ul id="primary-menu" hidden>/);
  assert.match(header, /<span>People<\/span><span class="chevron"/);
  assert.equal(count(header, "data-nav"), 7);
});

test("no second sidebar, kiosk mode or return control is rendered", () => {
  for (const narrow of [false, true]) {
    const shell = renderShell(parseRoute(""), READY, { narrow }).value;
    for (const forbidden of ["kiosk", "<aside", "return to home assistant", "hass-tabs-subpage"]) {
      assert.ok(!shell.toLowerCase().includes(forbidden), forbidden);
    }
  }
});

test("main content: loading, error and retry, not found", () => {
  const route = parseRoute("");
  assert.match(renderMain(route, { status: "loading", data: null, error: null }).value, /role="status"/);
  const error = renderMain(route, { status: "error", data: null, error: { kind: "unauthorized" } }).value;
  assert.match(error, /role="alert">Your Home Assistant account cannot use BehavesWell Core/);
  assert.match(error, /data-action="retry"/);
  assert.match(renderMain(parseRoute("/nope"), READY).value, /Page not found/);
  assert.match(renderMain(parseRoute("/places/area_den/identity"), READY).value, /Page not found/);
});

test("the Framework page explains the Framework stack with Foundation as Layer 0", () => {
  const home = renderMain(parseRoute(""), READY).value;
  assert.match(home, /id="main-heading" tabindex="-1">Framework</);
  assert.ok(home.indexOf("Concierge") < home.indexOf("Truth"));
  assert.ok(home.indexOf("Truth") < home.indexOf("Foundation</span>"));
  assert.match(home, /Foundation<\/span> <span class="layer-tag">Layer 0/);
  assert.match(home, /Version 0\.3\.0/);
});

// Each Framework row: canon icon, name and number, guiding question, purpose (#226).
const FRAMEWORK_ROWS = [
  ["concierge", "Concierge", "Stage 6", "What Should Happen Now?",
    "Orchestrates experiences, actions, recommendations, and responses."],
  ["continuity", "Continuity", "Stage 5",
    "What Should Be Remembered, Restored, Resumed, or Transferred?",
    "Preserves preferences, experiences, and context across time, so they can be resumed or carried from room to room."],
  ["stewardship", "Stewardship", "Stage 4", "What Matters, and What Must Be Cared For?",
    "Represents what the household says matters, such as people, pets, cherished items, comfort, health, and experiences, and helps care for it."],
  ["operational-trust", "Operational Trust", "Stage 3", "What Is Allowed?",
    "Protects boundaries through authorization, privacy, permissions, consent, and verification."],
  ["identity", "Identity", "Stage 2", "Who Do We Believe This Is?",
    "Brings together available evidence to form a belief, with a stated confidence, about who is engaging with the home."],
  ["truth", "Truth", "Stage 1", "What Is Actually True Now?",
    "Interprets evidence about people, places, devices, environmental conditions, and current state."],
  ["foundation", "Foundation", "Layer 0",
    "What Devices and Native Capabilities Are Provided by Home Assistant?",
    "Provides the underlying platform, capabilities, and relationships on which the six Framework stages operate."],
];

function homeRows() {
  const home = renderMain(parseRoute(""), READY).value;
  const stack = home.slice(home.indexOf('<ol class="stack">'), home.indexOf("</ol>"));
  return stack.split("<li ").slice(1);
}

test("the Framework page shows all seven Framework rows, top to bottom, with their numbers", () => {
  const rows = homeRows();
  assert.equal(rows.length, 7);
  rows.forEach((row, index) => {
    const [, name, tag] = FRAMEWORK_ROWS[index];
    assert.match(row, new RegExp(`<span class="layer-name">${name}</span> <span class="layer-tag">${tag}</span>`));
  });
  assert.match(rows[6], /^class="layer-zero"/);
  assert.ok(rows.slice(0, 6).every((row) => row.startsWith('class="stage"')));
  assert.ok(!rows.join("").includes("Stage 7") && !rows.join("").includes("Stage 0"));
});

test("every row carries its guiding question and purpose, in reading order", () => {
  homeRows().forEach((row, index) => {
    const [, name, , question, purpose] = FRAMEWORK_ROWS[index];
    const at = (text) => row.indexOf(text);
    assert.ok(at(`class="layer-question">${question}</p>`) > 0, question);
    assert.ok(at(`class="layer-purpose">${purpose}</p>`) > 0, purpose);
    // Screen readers meet name, then question, then purpose, all within the row.
    assert.ok(at(name) < at(question) && at(question) < at(purpose), name);
  });
});

test("Framework rows keep their existing canon icons", () => {
  homeRows().forEach((row, index) => {
    const [key] = FRAMEWORK_ROWS[index];
    assert.ok(row.startsWith(`class="${key === "foundation" ? "layer-zero" : "stage"}">${icon(key, 24).value}`), key);
  });
});

test("unbuilt destinations say so rather than presenting future functionality", () => {
  // Places is built in Slice 2 (places.test.mjs) and People in Slice 3 (people.test.mjs,
  // WP-20); the rest are not yet.
  for (const path of ["/assets", "/readiness", "/help"]) {
    assert.match(renderMain(parseRoute(path), READY).value, /not available yet/, path);
  }
  // Entire Home is built (DL-273, entire-home.test.mjs).
  for (const path of ["/people", "/people/alex", "/entire-home", "/entire-home/setup", "/settings"]) {
    assert.doesNotMatch(renderMain(parseRoute(path), READY).value, /not available yet/, path);
  }
});

test("a selected subject stays fixed above its perspective tabs", () => {
  const view = renderSubject(parseRoute("/places/area_den"), { subjectName: "Den <b>" }).value;
  assert.match(view, /Den &lt;b&gt;/);
  assert.ok(view.indexOf('id="main-heading"') < view.indexOf('<nav class="perspectives'));
  // A Place's tabs: Overview, the default, then Setup (DL-214, WP-19).
  assert.match(view, /<nav class="perspectives subject-tabs" aria-label="Place views"><ul><li><a href="\/htbw\/places\/area_den\/overview" data-nav aria-current="page"><span>Overview<\/span><\/a><\/li><li><a href="\/htbw\/places\/area_den\/setup" data-nav ><span>Setup<\/span><\/a><\/li><\/ul><\/nav>/);
  // Without a perspective in the URL the trail ends at the subject; with one, it continues.
  assert.match(view, /<span aria-current="page">Den &lt;b&gt;<\/span>/);
  const withPerspective = renderSubject(parseRoute("/places/area_den/setup")).value;
  assert.match(withPerspective, /data-nav>Selected place<\/a>/);
  assert.match(withPerspective, /<span aria-current="page">Setup<\/span>/);
  // The earlier Foundation link still opens Setup.
  assert.match(renderSubject(parseRoute("/places/area_den/foundation")).value, /<span aria-current="page">Setup<\/span>/);
  // A Person has the same two tabs, named for People (DL-227, WP-20).
  assert.match(renderSubject(parseRoute("/people/alex")).value, /<nav class="perspectives subject-tabs" aria-label="Person views"><ul><li><a href="\/htbw\/people\/alex\/overview" data-nav aria-current="page">/);
});
