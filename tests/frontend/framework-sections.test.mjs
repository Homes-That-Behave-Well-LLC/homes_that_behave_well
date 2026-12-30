// Framework-aligned sections on Place and Person pages (core-object-experience-standard
// section 14, DL-239). The governing text is the standard's section 14 and DL-239; the
// requirements register holds no BW-REQ for it (pattern documents are not inventoried).
// Pure views plus the in-place toggle, with minimal stand-ins; no browser. Synthetic data.

import assert from "node:assert/strict";
import { test } from "node:test";

import { applySectionState, frameworkSections, sectionKey } from "../../custom_components/htbw/frontend/framework-section.js";
import { icon } from "../../custom_components/htbw/frontend/glyphs.js";
import { html } from "../../custom_components/htbw/frontend/html.js";
import { stackOrder } from "../../custom_components/htbw/frontend/navigation.js";
import { renderGuestOverview, renderGuestSetup, renderPersonOverview, renderPersonSetup } from "../../custom_components/htbw/frontend/people.js";
import { renderPlaceFoundation, renderPlaceOverview } from "../../custom_components/htbw/frontend/places.js";
import { STRINGS } from "../../custom_components/htbw/frontend/strings.js";
import { renderFramework } from "../../custom_components/htbw/frontend/views.js";

const ready = (data) => ({ status: "ready", data, error: null });
const ALL = Object.fromEntries(stackOrder().map((layer) => [layer.key, html`<p data-owner="${layer.key}">x</p>`]));
const sectionsOf = (markup) => [...markup.matchAll(/data-framework-section="([^"]+)"/g)].map((m) => m[1]);
const sectionMarkup = (markup, key) => {
  const start = markup.indexOf(`data-framework-section="${key}"`);
  assert.ok(start >= 0, `${key} section present`);
  const next = markup.indexOf('<section class="framework-section', start + 1);
  return markup.slice(start, next < 0 ? undefined : next);
};

// --- The shared component -------------------------------------------------------------

test("1: sections follow the Framework page's order, Concierge (stage 6) at the top to Foundation (Layer 0)", () => {
  // BW-REQ-2372 (DL-241).
  const markup = html`${frameworkSections("test", ALL)}`.value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "continuity", "stewardship", "operational-trust", "identity", "truth", "foundation"]);
  assert.deepEqual(sectionsOf(markup), stackOrder().map((layer) => layer.key), "the Framework page's own order, not a copy");
});

test("2: each heading is the Framework page's icon, name, stage, question and description, word for word", () => {
  // BW-REQ-2373 (DL-241).
  const markup = html`${frameworkSections("test", ALL)}`.value;
  const home = renderFramework({ status: "ready", data: { version: "x" } }).value;
  for (const layer of stackOrder()) {
    const part = sectionMarkup(markup, layer.key);
    const tag = layer.layer === 0 ? "Layer 0" : `Stage ${layer.layer}`;
    assert.ok(part.includes(icon(layer.key, 24).value), `${layer.key}: the canon icon`);
    assert.match(part, new RegExp(`<h2 class="layer-title" id="fw-test-${layer.key}-title"><span class="layer-name">${STRINGS.layers[layer.key]}</span> <span class="layer-tag">${tag}</span></h2>`));
    const question = html`${STRINGS.layerQuestions[layer.key]}`.value;
    const purpose = html`${STRINGS.layerPurposes[layer.key]}`.value;
    assert.ok(part.includes(`>${question}</p>`) && home.includes(`>${question}</p>`), `${layer.key}: the same question`);
    assert.ok(home.includes(`>${purpose}</p>`));
    // Foundation says what a page's section holds (DL-273); every other says the Framework's purpose.
    const held = layer.key === "foundation" ? "Capabilities and devices provided by Home Assistant and its integrations, assigned to your vocabulary." : purpose;
    assert.ok(part.includes(`>${held}</p>`), `${layer.key}: ${held}`);
  }
});

test("8: a responsibility with nothing built has no section; no empty stage is drawn", () => {
  // BW-REQ-2375 (DL-241).
  const markup = html`${frameworkSections("test", { concierge: html`<p>a</p>`, truth: "", identity: ["", ""], foundation: html`<p>b</p>` })}`.value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "foundation"]);
  assert.equal(html`${frameworkSections("test", {})}`.value, "");
});

test("4 and 6: the +/- button names its section and states expanded or collapsed; the content stays", () => {
  // BW-REQ-2376 (DL-241).
  const open = sectionMarkup(html`${frameworkSections("place-overview", ALL)}`.value, "truth");
  assert.match(
    open,
    /<button type="button" class="icon-button framework-toggle" data-action="toggle-section" data-section-key="place-overview:truth" aria-expanded="true" aria-controls="fw-place-overview-truth-body" title="Collapse Truth"><span class="visually-hidden">Truth<\/span><svg class="mdi"[^>]*><path fill="currentColor" d="M19,13H5V11H19V13Z"><\/path><\/svg><\/button>/,
    "minus while expanded",
  );
  assert.match(open, /<div class="framework-section-body" id="fw-place-overview-truth-body"><p data-owner="truth">x<\/p><\/div>/);
  const collapsed = new Set([sectionKey("place-overview", "truth")]);
  const closed = sectionMarkup(html`${frameworkSections("place-overview", ALL, collapsed)}`.value, "truth");
  assert.match(closed, /aria-expanded="false" aria-controls="fw-place-overview-truth-body" title="Expand Truth">/);
  assert.match(closed, /d="M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z"/, "plus while collapsed");
  // The heading stays visible; the content is hidden, never removed.
  assert.match(closed, /<h2 class="layer-title"/);
  assert.match(closed, /<div class="framework-section-body" id="fw-place-overview-truth-body" hidden><p data-owner="truth">x<\/p><\/div>/);
  // Each section is independent.
  assert.match(sectionMarkup(html`${frameworkSections("place-overview", ALL, collapsed)}`.value, "concierge"), /aria-expanded="true"/);
});

// A button and its section body, as the live page holds them.
function liveSection() {
  const body = { hidden: false };
  const attributes = { "aria-controls": "fw-person-setup-identity-body", "aria-expanded": "true", title: "Collapse Identity" };
  const glyph = { outerHTML: "<svg class=\"mdi\">minus</svg>" };
  const button = {
    getAttribute: (name) => attributes[name],
    setAttribute: (name, value) => {
      attributes[name] = value;
    },
    querySelector: (selector) => (selector === ".visually-hidden" ? { textContent: "Identity" } : selector === "svg.mdi" ? glyph : null),
    getRootNode: () => ({ getElementById: (id) => (id === "fw-person-setup-identity-body" ? body : null) }),
  };
  return { body, attributes, glyph, button };
}

test("4, 5 and 7: the toggle flips only its section, in place; unsaved input is untouched", () => {
  // BW-REQ-2376 (DL-241).
  const { body, attributes, glyph, button } = liveSection();
  const input = { value: "unsaved draft" };
  body.input = input;
  applySectionState(button, false);
  assert.equal(body.hidden, true);
  assert.equal(attributes["aria-expanded"], "false");
  assert.equal(attributes.title, "Expand Identity");
  assert.match(glyph.outerHTML, /M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z/, "plus");
  applySectionState(button, true);
  assert.equal(body.hidden, false);
  assert.equal(attributes["aria-expanded"], "true");
  assert.equal(attributes.title, "Collapse Identity");
  assert.equal(input.value, "unsaved draft", "the same element, its value kept");
});

// --- Places ---------------------------------------------------------------------------

const role = (capability) => ({ candidates: [], selected: null, source: { capability } });
const T = { id: "sensor.study_t", label: "Study temperature", exists: true, available: true, value: "21", unit: "°C" };
const STUDY = {
  kind: "area",
  area_id: "study",
  area: { area_id: "study", name: "Study", icon: null, floor: null },
  stale: false,
  name: "Study",
  merged: null,
  room: {
    configured: true,
    readable: true,
    functions: { voice_input: { count: 0, missing: 0 }, spoken_response_output: { count: 0, missing: 0 }, interface: { count: 0, missing: 0 }, physical_remote: { count: 0, missing: 0 } },
    references: [],
  },
  commissioning: { vocabulary: 0, resources: 0, missing: 0 },
  current: {},
  interaction: { voice_input: role("voice_assistant"), spoken_response_output: role("media"), interface: role("interface"), physical_remote: role("remote") },
  environment: {
    mode: "native",
    can_change: true,
    purposes: { temperature: { selected: T, count: 1, candidates: [{ ...T, settable: true }], native: T }, humidity: { selected: null, count: 0, candidates: [], native: null } },
    others: {},
  },
  vocabulary: [],
  posture: { supported: true, readable: true, enabled: true, merged: false, can_view: true, can_control: false, control_blocked: "not_permitted", current: null, vocabulary: [] },
};

test("3 and 10: Place Overview: Room Status under Concierge, Room Environment under Truth, Interaction and Vocabulary under Foundation; Activity & Evidence outside", () => {
  // BW-REQ-2374, BW-REQ-2377 (DL-241).
  const markup = renderPlaceOverview(ready(STUDY), { isAdmin: true, setupPath: "/htbw/places/study/setup" }).value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "truth", "foundation"]);
  assert.ok(sectionMarkup(markup, "concierge").includes('id="overview-status-title"'));
  assert.ok(sectionMarkup(markup, "truth").includes('id="overview-environment-title"'));
  const foundation = sectionMarkup(markup, "foundation");
  assert.ok(foundation.includes('id="overview-interaction-title"') && foundation.includes('id="overview-vocabulary-title"'));
  // Each card appears once: the sections organize the cards, they do not repeat them.
  for (const id of ["overview-status-title", "overview-environment-title", "overview-interaction-title", "overview-vocabulary-title"]) {
    assert.equal(markup.split(`id="${id}"`).length - 1, 1, id);
  }
  // Activity & Evidence stays the right-hand column, in no section.
  const aside = markup.slice(markup.indexOf('<aside class="overview-side"'));
  assert.ok(markup.indexOf('<aside class="overview-side"') > markup.lastIndexOf("data-framework-section"));
  assert.ok(!aside.includes("data-framework-section"));
  assert.ok(markup.indexOf('<div class="overview-main">') < markup.indexOf("data-framework-section"));
});

test("3 and 8: Place Setup: Room Postures under Concierge, Room Environment under Truth, Foundation last; no empty stage", () => {
  // BW-REQ-2374, BW-REQ-2375 (DL-241).
  const markup = renderPlaceFoundation(ready(STUDY), { isAdmin: true, form: null }).value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "truth", "foundation"]);
  assert.ok(sectionMarkup(markup, "concierge").includes('id="postures-title"'));
  assert.ok(sectionMarkup(markup, "truth").includes('id="environment-title"'));
  assert.ok(sectionMarkup(markup, "foundation").includes('id="interaction-title"'));
  // The Setup heading stays above the sections.
  assert.ok(markup.indexOf('class="setup-title">Room Setup<') < markup.indexOf("data-framework-section"));
  // A Place with no Room Posture support and no environment: Foundation alone.
  const plain = renderPlaceFoundation(ready({ ...STUDY, posture: null, environment: null }), { isAdmin: true, form: null }).value;
  assert.deepEqual(sectionsOf(plain), ["foundation"]);
});

test("7: a collapsed Place Setup section keeps its card and form in the page, hidden", () => {
  // BW-REQ-2376 (DL-241).
  const collapsed = new Set([sectionKey("place-setup", "truth")]);
  const markup = renderPlaceFoundation(ready(STUDY), { isAdmin: true, form: null, collapsed }).value;
  const truth = sectionMarkup(markup, "truth");
  assert.match(truth, /<div class="framework-section-body" id="fw-place-setup-truth-body" hidden>/);
  assert.ok(truth.includes('id="environment-title"'), "the card is still there");
});

test("9: authorization is unchanged: a household user's Overview has no Setup links", () => {
  // BW-REQ-2371 (DL-241).
  const markup = renderPlaceOverview(ready(STUDY), { isAdmin: false, setupPath: "/htbw/places/study/setup" }).value;
  assert.ok(!markup.includes("setup-link"));
  assert.match(markup, /data-posture-control-blocked="not_permitted"/, "the GAP-54 explanation stays in Room Status");
});

// --- People ---------------------------------------------------------------------------

const PERSON = (extra = {}) =>
  ready({
    person_id: "alex",
    name: "Alex",
    is_self: true,
    picture: null,
    editable: true,
    presence: "home",
    device_trackers: [{ entity_id: "device_tracker.alex_phone", name: "Alex's phone" }],
    voice_identity: { blocker: "consent_not_granted" },
    ...extra,
  });

test("3 and 10: Person Overview: Status under Concierge, Identity & Evidence under Identity, trackers under Foundation", () => {
  // BW-REQ-2378, BW-REQ-2377 (DL-241).
  const markup = renderPersonOverview(PERSON()).value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "identity", "foundation"]);
  assert.ok(sectionMarkup(markup, "concierge").includes('id="person-status-title"'));
  assert.ok(sectionMarkup(markup, "identity").includes('id="person-identity-title"'));
  const foundation = sectionMarkup(markup, "foundation");
  assert.ok(foundation.includes("Alex&#39;s phone") && foundation.includes("Home Assistant Person"));
  assert.ok(!sectionMarkup(markup, "concierge").includes("Alex&#39;s phone"), "trackers are shown once");
  assert.ok(markup.indexOf('<aside class="overview-side"') > markup.lastIndexOf("data-framework-section"));
});

test("Person Overview: care and responsibility under Stewardship when it is available", () => {
  // BW-REQ-2378 (DL-241).
  const care = { available: true, caretakers: [], caretaker_of: [], is_caretaker: false, setup: { minor: false, requires_caretaker: false, caretaker_required: false } };
  const markup = renderPersonOverview(PERSON({ care })).value;
  assert.deepEqual(sectionsOf(markup), ["concierge", "stewardship", "identity", "foundation"]);
  assert.ok(sectionMarkup(markup, "stewardship").includes("data-care-overview"));
});

test("3 and 8: Person Setup: Voice Identity under Identity, Home Assistant's Person under Foundation; no placeholder sections", () => {
  // BW-REQ-2378, BW-REQ-2375 (DL-241).
  const markup = renderPersonSetup(PERSON(), { isAdmin: false }).value;
  assert.ok(sectionsOf(markup).includes("identity") && sectionsOf(markup).at(-1) === "foundation");
  assert.ok(sectionMarkup(markup, "identity").includes('id="person-voice-title"'));
  assert.ok(sectionMarkup(markup, "foundation").includes('id="person-native-title"'));
  for (const absent of ["concierge", "continuity", "operational-trust", "truth"]) {
    assert.ok(!sectionsOf(markup).includes(absent), absent);
  }
});

test("Guest: what Guest is under Identity, how it is treated under Operational Trust", () => {
  // BW-REQ-2378 (DL-241).
  const overview = renderGuestOverview().value;
  assert.deepEqual(sectionsOf(overview), ["operational-trust", "identity"]);
  assert.ok(sectionMarkup(overview, "identity").includes("Guest is a setting for the home, not a Person."));
  assert.ok(sectionMarkup(overview, "operational-trust").includes("data-guest-role"));
  assert.deepEqual(sectionsOf(renderGuestSetup().value), ["operational-trust"]);
});
