// Unsaved Changes Protection: the one shared mechanism (Issue #226; CAP-115, DL-223, WP-19A).
//
// Verifies BW-REQ-2274 (no silent loss; immediate commits never warn), BW-REQ-2275 (the
// five save states), BW-REQ-2276 (Save turns blue only while unsaved), BW-REQ-2277 (the
// three-action dialog: Save and leave, Discard changes, Keep editing), BW-REQ-2278 (the
// browser's own warning for refresh and closing the tab; keyboard and screen-reader
// labels) and BW-REQ-2279 (one mechanism; each surface gives only its save and discard).
// Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

// Minimal stand-ins for the dialog element (a native <dialog> shown with showModal()).
class FakeNode {
  constructor(tag) {
    this.tag = tag;
    this.attributes = {};
    this.listeners = {};
    this.children = [];
    this.open = false;
    this.innerHTML = "";
    this.focused = null;
  }
  setAttribute(name, value) {
    this.attributes[name] = value;
  }
  addEventListener(type, listener) {
    (this.listeners[type] ??= []).push(listener);
  }
  append(...nodes) {
    this.children.push(...nodes);
  }
  attachShadow() {
    this.shadowRoot = new FakeNode("#shadow");
    return this.shadowRoot;
  }
  showModal() {
    this.open = true;
  }
  close() {
    this.open = false;
  }
  querySelector(selector) {
    const node = this;
    return { focus: () => (node.focused = selector) };
  }
  fire(type, event = {}) {
    for (const listener of this.listeners[type] ?? []) {
      listener({ preventDefault: () => (event.prevented = true), ...event });
    }
    return event;
  }
}
const registry = new Map();
globalThis.HTMLElement = class extends FakeNode {
  constructor() {
    super("custom");
  }
};
globalThis.customElements = {
  get: (name) => registry.get(name),
  define: (name, constructor) => registry.set(name, constructor),
};
globalThis.document = {
  createElement: (tag) => {
    const Custom = registry.get(tag);
    return Custom ? new Custom() : new FakeNode(tag);
  },
};
globalThis.Element = FakeNode;

const {
  LEAVE,
  OUTCOME,
  SAVE_STATE,
  UNSAVED_DIALOG_TAG,
  UnsavedChangesGuard,
  domDialog,
  hasUnsaved,
  renderUnsavedDialog,
  saveActionClass,
  saveState,
} = await import(new URL("../../custom_components/htbw/frontend/unsaved-changes.js", import.meta.url).href);

// A scripted dialog: answers in order, and what the guard asked of it.
function scripted(...answers) {
  const log = [];
  return {
    log,
    ask: async () => (log.push("ask"), answers.shift()),
    saving: (on) => log.push(on ? "saving" : "idle"),
    close: () => log.push("close"),
  };
}

// One explicit-save surface: a saved value and an edited one.
function surface({ saved = "Den", edited = "Den", fail = false, invalid = false } = {}) {
  const s = {
    saved,
    edited,
    saves: 0,
    discards: 0,
    failures: 0,
    isDirty: () => s.edited.trim() !== s.saved,
    save: async () => {
      s.saves += 1;
      if (invalid || fail) {
        return false;
      }
      s.saved = s.edited.trim();
      return true;
    },
    discard: () => {
      s.discards += 1;
      s.edited = s.saved;
    },
    afterFailure: () => (s.failures += 1),
  };
  return s;
}

function fakeWindow() {
  const listeners = new Map();
  return {
    listeners,
    addEventListener: (type, fn) => listeners.set(type, fn),
    removeEventListener: (type, fn) => listeners.get(type) === fn && listeners.delete(type),
  };
}

// --- Save states and the Save action (BW-REQ-2275, BW-REQ-2276) ---------------------------

test("the five save states, from the surface's own facts", () => {
  // BW-REQ-2275: CLEAN, DIRTY, SAVING, SAVE FAILED, SAVED against the last persisted values.
  assert.equal(saveState({}), SAVE_STATE.CLEAN);
  assert.equal(saveState({ dirty: true }), SAVE_STATE.DIRTY);
  assert.equal(saveState({ dirty: true, saving: true }), SAVE_STATE.SAVING);
  assert.equal(saveState({ dirty: true, failed: true }), SAVE_STATE.FAILED, "a failed save stays unsaved");
  assert.equal(saveState({ saved: true }), SAVE_STATE.SAVED);
  assert.equal(saveState({ dirty: true, saved: true }), SAVE_STATE.DIRTY, "a new edit after Saved is unsaved again");
  assert.equal(saveState({ failed: true }), SAVE_STATE.CLEAN, "reverting after a failure is clean");
});

test("Save is blue (Home Assistant's accent action) only while something is unsaved", () => {
  // BW-REQ-2276: the Save action is prominent only while input is unsaved; no new style.
  for (const state of [SAVE_STATE.DIRTY, SAVE_STATE.SAVING, SAVE_STATE.FAILED]) {
    assert.equal(hasUnsaved(state), true);
    assert.equal(saveActionClass(state), "button accent", state);
  }
  for (const state of [SAVE_STATE.CLEAN, SAVE_STATE.SAVED]) {
    assert.equal(hasUnsaved(state), false);
    assert.equal(saveActionClass(state), "button outlined", state);
  }
  assert.equal(saveActionClass(SAVE_STATE.CLEAN, "button plain"), "button plain", "the surface's own clean style");
});

// --- The dialog (BW-REQ-2277, BW-REQ-2278) ------------------------------------------------

test("the dialog says what the standard says, with three named actions", () => {
  // BW-REQ-2277: title, message and the three actions.
  const markup = renderUnsavedDialog().value;
  assert.match(markup, /<h2 id="unsaved-title" class="dialog-title">Unsaved changes<\/h2>/);
  assert.match(markup, /<p id="unsaved-message">You have changes that haven&#39;t been saved\. Would you like to save them before leaving\?<\/p>/);
  assert.match(markup, /<button type="button" class="button plain" data-leave="keep">Keep editing<\/button>/);
  assert.match(markup, /<button type="button" class="button plain danger" data-leave="discard">Discard changes<\/button>/);
  assert.match(markup, /<button type="button" class="button accent" data-leave="save">Save and leave<\/button>/);
  assert.ok(markup.indexOf('data-leave="keep"') < markup.indexOf('data-leave="save"'), "Home Assistant order: primary action last");
});

test("while Save and leave runs, the dialog says Saving… and holds every action", () => {
  const markup = renderUnsavedDialog({ saving: true }).value;
  assert.match(markup, /<p role="status">Saving…<\/p>/);
  assert.equal((markup.match(/ disabled/g) ?? []).length, 3);
  assert.match(markup, /data-leave="save" disabled aria-busy="true">Saving…<\/button>/);
});

test("the dialog element: a labelled, described modal; Keep editing focused; Escape keeps editing", async () => {
  // BW-REQ-2278: keyboard and screen-reader access; focus managed; no accidental dismissal.
  const host = new FakeNode("#root");
  const dialog = domDialog(host);
  const answer = dialog.ask();
  const element = host.children[0];
  assert.ok(element instanceof registry.get(UNSAVED_DIALOG_TAG));
  const native = element.shadowRoot.children.find((node) => node.tag === "dialog");
  assert.equal(native.open, true, "shown with showModal(): the page behind is inert and focus stays inside");
  assert.equal(native.attributes.role, "alertdialog");
  assert.equal(native.attributes["aria-modal"], "true");
  assert.equal(native.attributes["aria-labelledby"], "unsaved-title");
  assert.equal(native.attributes["aria-describedby"], "unsaved-message");
  assert.equal(native.focused, '[data-leave="keep"]', "Enter never discards: Keep editing has focus");
  const escape = native.fire("cancel");
  assert.equal(escape.prevented, true, "Escape never closes the dialog by itself");
  assert.equal(await answer, LEAVE.KEEP);
  // A button press answers with its action.
  const next = dialog.ask();
  const pressed = new FakeNode("button");
  pressed.closest = () => ({ disabled: false, dataset: { leave: LEAVE.DISCARD } });
  native.fire("click", { target: pressed });
  assert.equal(await next, LEAVE.DISCARD);
  dialog.close();
  assert.equal(native.open, false);
});

// --- The guard (BW-REQ-2274, BW-REQ-2277, BW-REQ-2279) --------------------------------------

test("nothing unsaved (or only immediate commits already saved): no question, the move goes at once", async () => {
  // BW-REQ-2274: never a false warning for what is already committed.
  const dialog = scripted();
  const guard = new UnsavedChangesGuard({ dialog, win: null });
  const clean = surface();
  guard.register(clean);
  let moved = 0;
  assert.equal(await guard.leave(() => moved++), OUTCOME.PROCEED);
  assert.equal(moved, 1);
  assert.deepEqual(dialog.log, [], "never asked");
});

test("Keep editing: the move is cancelled, input kept, focus returned", async () => {
  const dialog = scripted(LEAVE.KEEP);
  const guard = new UnsavedChangesGuard({ dialog, win: null });
  const name = surface({ edited: "Family Room" });
  guard.register(name);
  let moved = 0;
  let focused = 0;
  const outcome = await guard.leave(() => moved++, { returnFocus: { focus: () => focused++ } });
  assert.equal(outcome, OUTCOME.KEPT);
  assert.equal(moved, 0);
  assert.equal(name.edited, "Family Room");
  assert.equal(name.saves + name.discards, 0, "nothing saved or discarded");
  assert.equal(focused, 1);
});

test("Discard changes: only the uncommitted input is dropped, then the move goes on", async () => {
  const guard = new UnsavedChangesGuard({ dialog: scripted(LEAVE.DISCARD), win: null });
  const name = surface({ edited: "Family Room" });
  const other = surface();
  guard.register(name);
  guard.register(other);
  let moved = 0;
  assert.equal(await guard.leave(() => moved++), OUTCOME.DISCARDED);
  assert.equal(moved, 1);
  assert.equal(name.edited, "Den", "back to what was saved");
  assert.equal(name.saved, "Den", "nothing persisted");
  assert.equal(other.discards, 0, "a clean surface is not touched");
});

test("Save and leave: the move waits for the save to succeed", async () => {
  const dialog = scripted(LEAVE.SAVE);
  const guard = new UnsavedChangesGuard({ dialog, win: null });
  const name = surface({ edited: "Family Room" });
  guard.register(name);
  const order = [];
  const save = name.save;
  name.save = async () => (order.push("save"), save());
  assert.equal(await guard.leave(() => order.push("move")), OUTCOME.SAVED);
  assert.deepEqual(order, ["save", "move"]);
  assert.equal(name.saved, "Family Room");
  assert.deepEqual(dialog.log, ["ask", "saving", "close"]);
});

test("Save and leave that fails stays, keeps the input and shows the surface's error; retry works", async () => {
  const guard = new UnsavedChangesGuard({ dialog: scripted(LEAVE.SAVE, LEAVE.SAVE), win: null });
  const name = surface({ edited: "Family Room", fail: true });
  guard.register(name);
  let moved = 0;
  assert.equal(await guard.leave(() => moved++), OUTCOME.FAILED);
  assert.equal(moved, 0, "never navigates after a failed save");
  assert.equal(name.edited, "Family Room");
  assert.equal(name.failures, 1, "the surface brings its own error into view");
  assert.equal(guard.dirty(), true);
  // Retry once the cause is gone.
  name.save = async () => ((name.saved = name.edited), true);
  assert.equal(await guard.leave(() => moved++), OUTCOME.SAVED);
  assert.equal(moved, 1);
});

test("several unsaved surfaces: saved in turn; the first failure stops before the next", async () => {
  const guard = new UnsavedChangesGuard({ dialog: scripted(LEAVE.SAVE), win: null });
  const first = surface({ edited: "A", invalid: true });
  const second = surface({ edited: "B" });
  guard.register(first);
  guard.register(second);
  assert.equal(await guard.leave(() => assert.fail("must not move")), OUTCOME.FAILED);
  assert.equal(second.saves, 0);
});

test("a save that throws is a failure, never a success", async () => {
  const guard = new UnsavedChangesGuard({ dialog: scripted(LEAVE.SAVE), win: null });
  const name = surface({ edited: "X" });
  name.save = async () => {
    throw new Error("network");
  };
  guard.register(name);
  assert.equal(await guard.leave(() => assert.fail("must not move")), OUTCOME.FAILED);
});

test("only the surfaces a move would leave are asked about", async () => {
  // BW-REQ-2279: one shared guard; each surface supplies only its own save and discard.
  const dialog = scripted();
  const guard = new UnsavedChangesGuard({ dialog, win: null });
  const kept = surface({ edited: "Family Room" });
  const left = surface();
  guard.register(kept);
  guard.register(left);
  let moved = 0;
  assert.equal(await guard.leave(() => moved++, { sources: [left] }), OUTCOME.PROCEED);
  assert.equal(moved, 1);
  assert.deepEqual(dialog.log, []);
});

test("one question at a time: a second move while asking keeps editing", async () => {
  let answer;
  const dialog = { ask: () => new Promise((resolve) => (answer = resolve)), saving() {}, close() {} };
  const guard = new UnsavedChangesGuard({ dialog, win: null });
  guard.register(surface({ edited: "X" }));
  const first = guard.leave(() => {});
  assert.equal(guard.asking, true);
  assert.equal(await guard.leave(() => assert.fail("must not move")), OUTCOME.KEPT);
  answer(LEAVE.KEEP);
  assert.equal(await first, OUTCOME.KEPT);
  assert.equal(guard.asking, false);
});

// --- Browser-controlled navigation (BW-REQ-2278) ------------------------------------------

test("refresh and closing the tab: the browser's own warning, only while something is unsaved", () => {
  const win = fakeWindow();
  const guard = new UnsavedChangesGuard({ dialog: scripted(), win });
  const name = surface();
  const unregister = guard.register(name);
  guard.sync();
  assert.equal(win.listeners.has("beforeunload"), false, "clean: no warning, nothing held");
  name.edited = "Family Room";
  guard.sync();
  const handler = win.listeners.get("beforeunload");
  assert.equal(typeof handler, "function");
  const event = { prevented: false, preventDefault() {
    this.prevented = true;
  } };
  handler(event);
  assert.equal(event.prevented, true, "as Home Assistant's PreventUnsavedMixin");
  assert.equal(event.returnValue, "");
  name.edited = "Den"; // reverted: clean again
  guard.sync();
  assert.equal(win.listeners.has("beforeunload"), false);
  name.edited = "Family Room";
  guard.sync();
  unregister();
  assert.equal(win.listeners.has("beforeunload"), false, "a surface that goes away takes its warning with it");
  guard.register(name);
  guard.sync();
  guard.detach();
  assert.equal(win.listeners.has("beforeunload"), false, "the panel leaving the page removes it");
});
