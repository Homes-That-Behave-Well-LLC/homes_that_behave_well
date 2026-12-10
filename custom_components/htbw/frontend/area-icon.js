// Native Area icons (Issue #226, DL-173 Owner clarification of 2026-12-10). An Area's icon
// is Home Assistant's own identifier ("mdi:sofa-single"), read live from the Area
// registry and never copied or inferred. The panel draws it from the icons it ships: the
// bounded Area catalog (area-icons.js) and the panel's own icons (mdi.js). Home
// Assistant's ha-icon is not a supported API for custom panels (DL-172 §1), so an icon
// outside both is not drawn; callers then show their own fallback.

import { mdiName } from "./area-form.js";
import { AREA_ICONS } from "./area-icons.js";
import { html, raw } from "./html.js";
import { MDI } from "./mdi.js";

const CATALOG = new Map(AREA_ICONS.map((icon) => [icon.name, icon.path]));

// An icon's SVG path by its Home Assistant name; null when the panel cannot draw it.
export function iconPath(icon) {
  const name = mdiName(icon);
  if (!name) {
    return null;
  }
  return CATALOG.get(name) ?? (Object.hasOwn(MDI, name) ? MDI[name] : null);
}

export function svg(path, size = 24, extraClass = "") {
  return html`<svg class="mdi${extraClass}" viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true" focusable="false"><path fill="currentColor" d="${raw(path)}"></path></svg>`;
}

// A native Area's own icon, decorative beside its visible name; "" when there is none or
// the panel cannot draw it.
export function areaIcon(icon, size) {
  const path = iconPath(icon);
  return path ? svg(path, size, " area-icon") : "";
}
