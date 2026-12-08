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
    "concierge", "people", "places", "places-small", "assets", "wordmark-core",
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

test("Home explains the Framework stack with Foundation as Layer 0", () => {
  const home = renderMain(parseRoute(""), READY).value;
  assert.match(home, /id="main-heading" tabindex="-1">Home</);
  assert.ok(home.indexOf("Concierge") < home.indexOf("Truth"));
  assert.ok(home.indexOf("Truth") < home.indexOf("Foundation</span>"));
  assert.match(home, /Foundation<\/span><span class="layer-tag">Layer 0/);
  assert.match(home, /Version 0\.3\.0/);
});

test("unbuilt destinations say so rather than presenting future functionality", () => {
  for (const path of ["/people", "/places", "/assets", "/readiness", "/settings", "/help"]) {
    assert.match(renderMain(parseRoute(path), READY).value, /not available yet/, path);
  }
});

test("a selected subject stays fixed above its perspective tabs", () => {
  const view = renderSubject(parseRoute("/places/area_den"), { subjectName: "Den <b>" }).value;
  assert.match(view, /Den &lt;b&gt;/);
  assert.ok(view.indexOf('id="main-heading"') < view.indexOf('class="perspectives"'));
  assert.match(view, /href="\/htbw\/places\/area_den\/foundation" data-nav aria-current="page"/);
  // Without a perspective in the URL the trail ends at the subject; with one, it continues.
  assert.match(view, /<span aria-current="page">Den &lt;b&gt;<\/span>/);
  const withPerspective = renderSubject(parseRoute("/places/area_den/foundation")).value;
  assert.match(withPerspective, /data-nav>Selected place<\/a>/);
  assert.match(withPerspective, /<span aria-current="page">Foundation<\/span>/);
});
