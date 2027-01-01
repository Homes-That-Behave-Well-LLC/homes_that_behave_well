// What each of a Place's lights comes back to (DL-305; WP-62): its level and, for a colored
// light, its color. Changed in place by whoever may control it, as the speaker's volumes are.
// The backend sends none to a viewer who may not see them.

import { html } from "./html.js";
import { STRINGS } from "./strings.js";

const L = STRINGS.overview.lights;
const HUE = 360;

// Home Assistant keeps a color as hue and saturation; the browser's own control uses #rrggbb.
export function hexOf([hue, saturation]) {
  const s = saturation / 100;
  const part = (n) => {
    const k = (n + hue / 60) % 6;
    return Math.round(255 * (1 - s * Math.max(0, Math.min(k, 4 - k, 1))));
  };
  return `#${[5, 3, 1].map((n) => part(n).toString(16).padStart(2, "0")).join("")}`;
}

export function hsOf(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const most = Math.max(r, g, b);
  const spread = most - Math.min(r, g, b);
  if (!spread) {
    return [0, 0];
  }
  const hue = most === r ? ((g - b) / spread) % 6 : most === g ? (b - r) / spread + 2 : (r - g) / spread + 4;
  return [(Math.round(hue * 60) + HUE) % HUE, Math.round((spread / most) * 100)];
}

// The closest color people have a name for.
export function colorText(color) {
  if (!color) {
    return L.noColor;
  }
  if (color.kelvin) {
    return L.white(color.kelvin);
  }
  const [hue, saturation] = color.hs;
  if (saturation < 10) {
    return L.plainWhite;
  }
  const away = (n) => Math.min(Math.abs(n - hue), HUE - Math.abs(n - hue));
  return L.colors.reduce((best, next) => (away(next[0]) < away(best[0]) ? next : best))[1];
}

function colorField(light, id, canControl, pending) {
  if (!light.colors) {
    return "";
  }
  const words = html`<span class="setup-value">${colorText(light.color)}</span>`;
  if (!canControl) {
    return html`<div class="volume" data-light-color-value="${light.id}"><span class="volume-name">${L.color}</span>${words}</div>`;
  }
  const value = light.color?.hs ? hexOf(light.color.hs) : "#ffffff";
  return html`<div class="volume"><label class="volume-name" for="${id}-color">${L.color}<span class="visually-hidden">, ${light.name}</span></label><span class="volume-input"><input type="color" id="${id}-color" data-light-color="${light.id}" value="${value}"${pending ? html` disabled` : ""}> ${words}</span></div>`;
}

export function lightLevels(view, change) {
  if (!view) {
    return "";
  }
  if (!view.available) {
    return html`<p class="role-status subject-meta" data-lights-unavailable>${L.unavailable}</p>`;
  }
  const rows = view.lights.map((light) => {
    const id = `light-${light.id}`;
    const level = view.can_control
      ? html`<div class="volume"><label class="volume-name" for="${id}-level">${L.level}<span class="visually-hidden">, ${light.name}</span></label><span class="volume-input"><input type="number" id="${id}-level" min="1" max="100" step="1" inputmode="numeric" data-light-level="${light.id}" value="${light.level ?? ""}" placeholder="${L.notSet}"${change?.pending ? html` disabled` : ""}> %</span></div>`
      : html`<div class="volume" data-light-level-value="${light.id}"><span class="volume-name">${L.level}</span><span class="setup-value">${light.level === null ? L.notSet : L.percent(light.level)}</span></div>`;
    return html`<div class="setup-row"><dt><span>${light.name}</span><span class="subject-meta">${light.group}</span></dt><dd><div class="volumes">${level}${colorField(light, id, view.can_control, change?.pending)}</div></dd></div>`;
  });
  let status = "";
  if (change?.pending) {
    status = html`<p role="status" class="subject-meta">${L.saving}</p>`;
  } else if (change?.error) {
    status = html`<p role="alert" class="form-error" id="light-feedback" tabindex="-1">${L.errors[change.error] ?? L.errors.unknown}</p>`;
  } else if (change?.done) {
    const light = view.lights.find((l) => l.id === change.light);
    status = light ? html`<p role="status" class="success" id="light-feedback">${L.saved(light.name, L.percent(light.level), light.color ? colorText(light.color) : null)}</p>` : "";
  }
  return html`<dl class="setup-rows">${rows}</dl>${status}`;
}
