// Choosing Home Assistant labels (DL-322): the chosen ones as chips, a list to add another, and
// for administrators a new one. Labels are Home Assistant's; nothing here renames or deletes one.
// Used for one Asset's labels and for the ones new Assets start with.

import { mdiIcon } from "./combobox.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

const T = STRINGS.labels;

// ``choices``: [{ id, name }]; a name of null is one Home Assistant no longer has. ``target`` names
// whose labels these are. ``making``: { target, pending, error, name } of a new label.
export function labelPicker({ target, label, chosen, choices, disabled = false, canMake = false, making = null }) {
  const off = disabled ? html` disabled` : "";
  const names = new Map(choices.map((c) => [c.id, c.name]));
  const chips = chosen.length
    ? html`<ul class="label-chips">${chosen.map((id) => {
        const name = names.get(id) ?? T.gone;
        return html`<li class="label-chip">${mdiIcon("label-outline", 18)}<span>${name}</span><button type="button" class="chip-remove" data-action="label-remove" data-target="${target}" data-label="${id}" aria-label="${T.remove(name)}"${off}>×</button></li>`;
      })}</ul>`
    : html`<p class="subject-meta">${T.none}</p>`;
  const more = choices.filter((c) => c.name && !chosen.includes(c.id));
  const add = more.length
    ? html`<div class="field-row"><label for="label-add-${target}">${T.add}</label><select id="label-add-${target}" data-label-add="${target}"${off}><option value="">${T.choose}</option>${more.map((c) => html`<option value="${c.id}">${c.name}</option>`)}</select></div>`
    : "";
  const mine = making?.target === target ? making : null;
  const busy = disabled || mine?.pending ? html` disabled` : "";
  const make = canMake
    ? html`<div class="field-row"><label for="label-new-${target}">${T.newLabel}</label><input type="text" id="label-new-${target}" maxlength="64" autocomplete="off" data-label-new="${target}" value="${mine?.name ?? ""}"${busy}><button type="button" class="button outlined" data-action="label-make" data-target="${target}"${busy}>${T.make}</button></div>${mine?.error ? html`<p class="notice warning-box" role="alert">${T.errors[mine.error] ?? T.errors.unknown}</p>` : ""}`
    : "";
  return html`<div class="label-picker" role="group" aria-label="${label}"><p class="setup-label">${label}</p>${chips}${add}${make}</div>`;
}
