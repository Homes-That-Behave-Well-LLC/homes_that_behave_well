// Minimal HTML templating for the BehavesWell Core panel (Issue #226).
// Every interpolated value is escaped unless it is already trusted markup made by
// html`...` or raw(). Plain JavaScript, no dependencies.

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

class SafeHtml {
  constructor(value) {
    this.value = value;
  }

  toString() {
    return this.value;
  }
}

export function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ESCAPES[character]);
}

// Marks markup as trusted. Only for markup this panel generates itself (canon icons).
export function raw(markup) {
  return new SafeHtml(String(markup));
}

function renderValue(value) {
  if (value === null || value === undefined || value === false) {
    return "";
  }
  if (value instanceof SafeHtml) {
    return value.value;
  }
  if (Array.isArray(value)) {
    return value.map(renderValue).join("");
  }
  return escapeHtml(value);
}

export function html(strings, ...values) {
  let out = strings[0];
  values.forEach((value, index) => {
    out += renderValue(value) + strings[index + 1];
  });
  return new SafeHtml(out);
}
