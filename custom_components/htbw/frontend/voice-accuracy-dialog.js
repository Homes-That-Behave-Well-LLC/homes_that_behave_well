// The household voice accuracy test (WP-91, Issue #164; DL-270): what it involves, twenty
// everyday commands read near a voice assistant and again from across the Room, then counts of
// how often the voice was recognized.
//
// Agreeing on the first screen comes before anything listens. The assistant asks for each
// command and Home Assistant stops at speech-to-text, so none is ever carried out. Only
// results are kept, by the Voice Evidence app. The next command follows by itself until Pause,
// so no one has to walk back to the page from across the Room.
//
// A native <dialog>, as Voice Enrollment is (DL-172).

import { agreeToVoiceTest, deleteVoiceTest, getVoiceTest, readTestCommand } from "./api.js";
import { DIALOG_STYLE } from "./area-dialog-view.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";

export const VOICE_ACCURACY_TAG = "htbw-voice-accuracy-dialog";

const A = STRINGS.voiceAccuracy;
// The backend counts the first ten as short and the rest as longer (voice_accuracy.py).
export const COMMANDS = A.commands;
const DISTANCES = ["near", "far"];

const STYLE = `
.dialog-content p { margin: 0; }
.command-card {
  margin: 0; padding: 24px 16px; text-align: center; font-size: var(--ha-font-size-xl, 20px); line-height: 1.5;
  border: 1px solid var(--divider-color); border-radius: var(--ha-border-radius-lg, 12px);
  background: var(--secondary-background-color); overflow-wrap: anywhere;
}
.command-card.listening { border-color: var(--error-color, #db4437); box-shadow: 0 0 0 1px var(--error-color, #db4437); }
.command-actions { display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; }
.quiet { color: var(--secondary-text-color); }
progress { width: 100%; accent-color: var(--primary-color); }
.results { width: 100%; border-collapse: collapse; }
.results th, .results td { padding: 8px 4px; text-align: start; border-bottom: 1px solid var(--divider-color); }
.results thead th { color: var(--secondary-text-color); font-weight: var(--ha-font-weight-medium, 500); }
.results tbody th { font-weight: var(--ha-font-weight-normal, 400); }
`;

function newState() {
  return {
    open: false,
    step: "intro",
    personId: null,
    name: "",
    delegated: false,
    assistants: [],
    alone: false,
    source: "",
    queue: [],
    at: 0,
    listening: false,
    running: false,
    pending: false,
    results: null,
    error: null,
  };
}

// Every command not read yet: all of them near the assistant first, then from across the Room.
export function remaining(read) {
  const done = new Set(read.map((r) => `${r.distance}:${r.command}`));
  return DISTANCES.flatMap((distance) => COMMANDS.map((_, command) => ({ command, distance }))).filter(
    (item) => !done.has(`${item.distance}:${item.command}`),
  );
}

export function accuracyErrorText(code) {
  return (
    A.errors[code] ??
    STRINGS.voiceEnrollment.assistant.errors[code] ??
    STRINGS.people.voiceIdentity.blockers[code] ??
    A.errors.unknown
  );
}

const words = (state) => (state.delegated ? A.delegated : A.self);

const button = (action, label, cls, disabled = false) =>
  html`<button type="button" class="button ${cls}" data-test="${action}"${disabled ? html` disabled` : ""}>${label}</button>`;

const alertBox = (code) => (code ? html`<div class="alert" role="alert" tabindex="-1">${accuracyErrorText(code)}</div>` : "");

function frame(title, content, footer) {
  return html`<header class="dialog-header"><h2 id="test-title" class="dialog-title" tabindex="-1">${title}</h2></header>
<div class="dialog-content">${content}</div>
<footer class="dialog-footer">${footer}</footer>`;
}

function sourceChoice(state) {
  const E = STRINGS.voiceEnrollment.assistant;
  const option = (value, label) => html`<option value="${value}"${state.source === value ? html` selected` : ""}>${label}</option>`;
  return html`<div class="field"><label class="field-label" for="test-source">${A.assistant}</label><span class="select-shell"><select id="test-source" class="text-input" data-test-source${state.pending ? html` disabled` : ""}>${state.source ? "" : option("", E.choose)}${state.assistants.map((a) => option(a.entity_id, a.area ? E.inRoom(a.name, a.area) : a.name))}</select></span></div>`;
}

function introStep(state) {
  const T = words(state);
  return frame(
    A.title,
    html`${state.alone ? html`<p class="alert" role="note" data-test-alone>${A.noOneYet}</p>` : ""}<p>${T.what(state.name)}</p><p>${A.never}</p><p data-test-disclosure>${A.speechToText}</p><p>${T.kept(state.name)}</p>${sourceChoice(state)}<p><strong>${T.agree(state.name)}</strong></p>${alertBox(state.error)}`,
    [button("close", A.cancel, "plain", state.pending), button("agree", A.start, "accent", state.pending || !state.source)],
  );
}

function readStep(state) {
  const item = state.queue[state.at];
  const total = COMMANDS.length * DISTANCES.length;
  const done = total - state.queue.length + state.at;
  const T = words(state);
  return frame(
    A.commandTitle(done + 1, total),
    html`<progress max="${total}" value="${done}" aria-label="${A.progress}"></progress>
<p data-test-distance="${item.distance}"><strong>${T.where[item.distance](state.name)}</strong></p>
<blockquote class="command-card${state.listening ? " listening" : ""}" lang="en">${COMMANDS[item.command]}</blockquote>
<p class="quiet" role="status">${state.listening ? (state.running ? A.listening : A.pausing) : T.instruction(state.name)}</p>${alertBox(state.error)}
<div class="command-actions">${state.running ? button("pause", A.pause, "filled") : button("read", A.read, "accent", state.listening)}${button("skip", A.skip, "plain", state.listening)}</div>`,
    [button("results", A.finishLater, "outlined", state.listening)],
  );
}

function resultsTable(groups) {
  const row = (g) => {
    const said = g.compared ? A.outOf(g.right, g.compared) : g.tested ? A.noOneElse : A.notRead;
    return html`<tr data-test-group="${g.distance}-${g.length}"><th scope="row">${A.group(g.distance, g.length)}</th><td>${said}</td></tr>`;
  };
  return html`<table class="results"><thead><tr><th scope="col">${A.commandsRead}</th><th scope="col">${A.recognized}</th></tr></thead><tbody>${groups.map(row)}</tbody></table>`;
}

function resultsStep(state) {
  const { results } = state;
  const T = words(state);
  const left = results ? remaining(results.read).length : 0;
  const alone = results?.groups.some((g) => g.tested > g.compared);
  return frame(
    A.resultsTitle,
    html`${state.pending ? html`<p role="status">${A.working}</p>` : ""}${results ? html`<p>${T.meaning(state.name)}</p>${resultsTable(results.groups)}${alone ? html`<p class="quiet" data-test-alone>${A.alone}</p>` : ""}${left ? html`<p class="quiet">${A.left(left)}</p>` : ""}` : ""}${alertBox(state.error)}`,
    [
      results?.read.length ? button("delete", A.delete, "plain danger", state.pending) : "",
      results ? "" : button("results", A.tryAgain, "outlined", state.pending),
      results && left ? button("resume", A.resume, "outlined", state.pending) : "",
      button("close", A.close, "accent", state.pending),
    ],
  );
}

function deleteStep(state) {
  return frame(A.deleteTitle, html`<p>${A.deleteMessage}</p>`, [
    button("keep", A.cancel, "plain", state.pending),
    button("confirm-delete", A.delete, "plain danger", state.pending),
  ]);
}

export function renderAccuracy(state) {
  const steps = { read: readStep, results: resultsStep, delete: deleteStep };
  return (steps[state.step] ?? introStep)(state);
}

export class HtbwVoiceAccuracyDialog extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = newState();
    this._hass = null;
    this._dialog = null;
    this.shadowRoot.addEventListener("change", (event) => {
      if (event.target instanceof Element && event.target.matches("[data-test-source]")) {
        this._set({ source: event.target.value, error: null }, "#test-source");
      }
    });
    this.shadowRoot.addEventListener("click", (event) => {
      const target = event.target instanceof Element ? event.target.closest("[data-test]") : null;
      if (target && !target.disabled) {
        this.act(target.dataset.test);
      }
    });
  }

  get state() {
    return this._state;
  }

  open({ hass, person }) {
    const { accuracy, consent } = person.voice_identity;
    const { assistants } = accuracy;
    this._hass = hass;
    this._run = null;
    this._state = {
      ...newState(),
      open: true,
      personId: person.person_id,
      name: person.name,
      delegated: Boolean(consent?.delegated),
      assistants,
      alone: accuracy.alone === true,
      source: assistants.length === 1 ? assistants[0].entity_id : "",
    };
    this._mount();
    this._render("#test-title");
    if (this._dialog && !this._dialog.open) {
      this._dialog.showModal();
    }
  }

  act(action) {
    const steps = {
      agree: () => this._agree(),
      read: () => this._read(),
      pause: () => this._set({ running: false }),
      skip: () => this._advance(false),
      results: () => this._results(),
      resume: () => this._resume(this._state.results),
      delete: () => this._set({ step: "delete" }, '[data-test="keep"]'),
      keep: () => this._set({ step: "results" }, "#test-title"),
      "confirm-delete": () => this._delete(),
      close: () => this.close(),
    };
    return steps[action]?.();
  }

  async _agree() {
    if (this._state.pending || !this._state.source) {
      return;
    }
    this._set({ pending: true, error: null });
    try {
      this._resume(await agreeToVoiceTest(this._hass, this._state.personId));
    } catch (error) {
      this._set({ pending: false, error: error?.code ?? "unknown" }, '[role="alert"]');
    }
  }

  // The first command not read yet, or the results when all have been.
  _resume(results) {
    const queue = remaining(results.read);
    this._set({ step: queue.length ? "read" : "results", queue, at: 0, results, pending: false, error: null }, "#test-title");
  }

  // Reads one command after another until Pause, a problem, or the move across the Room. An
  // answer that comes after the dialog closed is ignored; the app has kept its result.
  async _read() {
    if (this._state.listening) {
      return;
    }
    const run = (this._run = {});
    this._set({ running: true, error: null }, '[data-test="pause"]');
    do {
      const { queue, at, personId, source } = this._state;
      this._set({ listening: true });
      let failed = null;
      try {
        await readTestCommand(this._hass, personId, queue[at], source);
      } catch (error) {
        failed = error?.code ?? "unknown";
      }
      if (this._run !== run) {
        return;
      }
      if (failed) {
        this._set({ listening: false, running: false, error: failed }, '[data-test="read"]');
        return;
      }
      await this._advance(this._state.running);
    } while (this._run === run && this._state.running);
  }

  _advance(running) {
    const { queue, at } = this._state;
    const next = queue[at + 1];
    if (!next) {
      this._set({ listening: false, running: false });
      return this._results();
    }
    const going = running && next.distance === queue[at].distance;
    this._set({ at: at + 1, listening: false, running: going, error: null }, going ? '[data-test="pause"]' : '[data-test="read"]');
    return undefined;
  }

  async _results() {
    this._set({ step: "results", results: null, pending: true, error: null }, "#test-title");
    try {
      const results = await getVoiceTest(this._hass, this._state.personId);
      this._set({ results, pending: false }, "#test-title");
    } catch (error) {
      this._set({ pending: false, error: error?.code ?? "unknown" }, '[role="alert"]');
    }
  }

  async _delete() {
    this._set({ step: "results", pending: true, error: null });
    try {
      await deleteVoiceTest(this._hass, this._state.personId);
    } catch (error) {
      this._set({ pending: false, error: error?.code ?? "unknown" }, '[role="alert"]');
      return;
    }
    this._set({ pending: false });
    this.close();
  }

  // Closing never loses a result: each is kept by the app as soon as its command is read.
  close() {
    if (this._state.pending) {
      return;
    }
    const { personId } = this._state;
    this._run = null;
    this._state = newState();
    if (this._dialog) {
      this._dialog.close();
      this._dialog.innerHTML = "";
    }
    this.dispatchEvent(new CustomEvent("htbw-voice-accuracy-closed", { detail: { personId } }));
  }

  _mount() {
    if (this._dialog || typeof document === "undefined" || typeof this.shadowRoot.append !== "function") {
      return;
    }
    const style = document.createElement("style");
    style.textContent = DIALOG_STYLE + STYLE;
    this._dialog = document.createElement("dialog");
    this._dialog.setAttribute("aria-labelledby", "test-title");
    this._dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      if (this._state.step === "delete") {
        this.act("keep");
      } else {
        this.close();
      }
    });
    this.shadowRoot.append(style, this._dialog);
  }

  markup() {
    return renderAccuracy(this._state).value;
  }

  _set(changes, focus = null) {
    this._state = { ...this._state, ...changes };
    this._render(focus);
  }

  _render(focus = null) {
    if (this._dialog) {
      this._dialog.innerHTML = this.markup();
      if (focus) {
        this._dialog.querySelector(focus)?.focus();
      }
    }
  }
}

// Defined when first needed, by the panel; loading the module defines nothing.
export function defineVoiceAccuracyDialog() {
  if (!customElements.get(VOICE_ACCURACY_TAG)) {
    customElements.define(VOICE_ACCURACY_TAG, HtbwVoiceAccuracyDialog);
  }
}
