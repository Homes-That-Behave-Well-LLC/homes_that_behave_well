// Framework-aligned sections of a Place's or Person's Overview and Setup
// (core-object-experience-standard section 14, DL-239).
//
// The Framework the Core Home page shows organizes these pages: Concierge (stage 6) at the
// top down to Foundation (Layer 0) at the bottom. Every name, stage number, question,
// description and icon comes from the definitions the Home page already uses
// (navigation.js LAYERS and stackOrder, strings.js, the visual canon in icons.js); none is
// restated here. A section with nothing built is absent: no empty stage is drawn to fill
// the Framework.
//
// Each section collapses and expands on its own with a +/- button (aria-expanded,
// aria-controls). Collapsing only hides the section's content: nothing is saved, cancelled
// or re-rendered, so unsaved input stays exactly as it was. The panel remembers which
// sections are collapsed while it is open, and nowhere else.

import { mdiIcon } from "./combobox.js";
import { icon } from "./glyphs.js";
import { html } from "./html.js";
import { stackOrder } from "./navigation.js";
import { STRINGS } from "./strings.js";

// "Stage 6", or "Layer 0" for Foundation: the tag the Home page shows.
export function layerTag(layer) {
  return layer.layer === 0 ? STRINGS.layerZero : `${STRINGS.stagePrefix} ${layer.layer}`;
}

// The key a section's collapsed state is remembered under: the page kind (such as
// "place-overview") and the Framework layer.
export function sectionKey(scope, layerKey) {
  return `${scope}:${layerKey}`;
}

function isEmpty(content) {
  return html`${content}`.value.trim() === "";
}

function section(scope, layer, content, collapsed) {
  const key = sectionKey(scope, layer.key);
  const id = `fw-${scope}-${layer.key}`;
  const name = STRINGS.layers[layer.key];
  const open = !collapsed.has(key);
  const T = STRINGS.frameworkSection;
  return html`<section class="framework-section${layer.layer === 0 ? " layer-zero" : ""}" data-framework-section="${layer.key}" aria-labelledby="${id}-title">
<div class="framework-section-head">${icon(layer.key, 24)}<div class="layer-text">
<h2 class="layer-title" id="${id}-title"><span class="layer-name">${name}</span> <span class="layer-tag">${layerTag(layer)}</span></h2>
<p class="layer-question">${STRINGS.layerQuestions[layer.key]}</p>
<p class="layer-purpose">${STRINGS.sectionPurposes[layer.key] ?? STRINGS.layerPurposes[layer.key]}</p>
</div><button type="button" class="icon-button framework-toggle" data-action="toggle-section" data-section-key="${key}" aria-expanded="${open ? "true" : "false"}" aria-controls="${id}-body" title="${open ? T.collapse(name) : T.expand(name)}"><span class="visually-hidden">${name}</span>${mdiIcon(open ? "minus" : "plus", 24)}</button></div>
<div class="framework-section-body" id="${id}-body"${open ? "" : html` hidden`}>${content}</div>
</section>`;
}

// The page's sections, top to bottom in the Home page's order, each holding the content
// its Framework responsibility owns. `parts` maps a layer key to that content; a layer
// with none, or only empty content, is left out.
export function frameworkSections(scope, parts, collapsed = new Set()) {
  return stackOrder()
    .filter((layer) => parts[layer.key] !== undefined && !isEmpty(parts[layer.key]))
    .map((layer) => section(scope, layer, parts[layer.key], collapsed));
}

// Applied to the live page by the panel: flips one section without a re-render, so the
// inputs inside keep their focus, values and unsaved state.
export function applySectionState(button, open) {
  const T = STRINGS.frameworkSection;
  const root = button.getRootNode();
  const body = root && root.getElementById ? root.getElementById(button.getAttribute("aria-controls")) : null;
  const name = button.querySelector(".visually-hidden")?.textContent ?? "";
  button.setAttribute("aria-expanded", open ? "true" : "false");
  button.setAttribute("title", open ? T.collapse(name) : T.expand(name));
  const glyph = button.querySelector("svg.mdi");
  if (glyph) {
    glyph.outerHTML = mdiIcon(open ? "minus" : "plus", 24).value;
  }
  if (body) {
    body.hidden = !open;
  }
}
