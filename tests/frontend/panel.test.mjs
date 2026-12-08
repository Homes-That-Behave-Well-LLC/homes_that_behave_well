// The panel element module loads and registers exactly once (Issue #226, O5).
// Minimal stand-ins for the browser globals the module touches at load time; the
// element's behaviour is covered through the pure modules it delegates to.

import assert from "node:assert/strict";
import { test } from "node:test";

const defined = new Map();
globalThis.HTMLElement = class {};
globalThis.customElements = {
  get: (name) => defined.get(name),
  define: (name, constructor) => {
    if (defined.has(name)) {
      throw new Error(`${name} already defined`);
    }
    defined.set(name, constructor);
  },
};

test("htbw-panel registers its custom element once, even if loaded twice", async () => {
  const url = new URL("../../custom_components/htbw/frontend/htbw-panel.js", import.meta.url);
  await import(url.href);
  assert.equal(typeof defined.get("htbw-panel"), "function");
  // A second copy of the module (e.g. a new ?v= cache-busting URL) must not throw.
  await import(`${url.href}?v=second`);
  assert.equal(defined.size, 1);
});
