// Canon glyphs for the BehavesWell Core panel (Issue #226). Geometry comes only from
// icons.js, which is generated from the Visual Canon masters.

import { html, raw } from "./html.js";
import { ICONS } from "./icons.js";

// A canon icon. Decorative beside a visible label unless a label is given.
export function icon(name, size, label = null) {
  const entry = ICONS[name];
  if (!entry) {
    throw new Error(`Unknown icon: ${name}`);
  }
  const accessibility = label
    ? html`role="img" aria-label="${label}"`
    : html`aria-hidden="true" focusable="false"`;
  return html`<svg class="icon" viewBox="${entry.viewBox}" width="${size}" height="${size}" ${accessibility}>${raw(entry.body)}</svg>`;
}

// Subject icon at a given size: Places switches to its small optical size at 20 px and
// below (visual identity specification §15.7).
export function subjectIcon(destination, size) {
  const name = destination === "places" ? (size <= 20 ? "places-small" : "places") : destination;
  return icon(name, size);
}
