// Voice Enrollment (WP-22, CAP-023; Issue #163; DL-263): the consent screen, one card for
// each of the ten phrases, then the voice profile.
//
// Continuing past the first screen is the Person's consent (or their caretaker's, for
// them), and it is recorded before the microphone is ever used (I3). The backend decides who
// may do each step, every time.
//
// While the household keeps recordings (DL-264), Next saves each phrase with the App, and
// Finish later closes the dialog; whoever may enroll the Person carries on from there.
// Otherwise nothing is saved: the recordings stay in this page's memory until the last Next,
// are sent once, and are forgotten when the dialog closes. Cancel always deletes the
// recordings and withdraws the consent, so consent doesn't stand without its enrollment.
//
// A phrase is recorded with this device's microphone or a household voice assistant (DL-267).
// The assistant's recording stays in Home Assistant; here it is only {captured: token}, and
// every step after it is the same.
//
// A native <dialog> shown with showModal(), as the Person and Area dialogs are (DL-172).

import { captureVoicePhrase, decideVoiceConsent, enrollVoice, saveVoicePhrase } from "./api.js";
import { DIALOG_STYLE } from "./area-dialog-view.js";
import { html } from "./html.js";
import { STRINGS } from "./strings.js";
import { VoiceRecorder } from "./voice-recorder.js";

export const VOICE_ENROLLMENT_TAG = "htbw-voice-enrollment-dialog";

const V = STRINGS.voiceEnrollment;
export const PHRASES = V.phrases;

// Failures the same recordings can't get past: only recording again helps.
const RECORD_AGAIN = new Set([
  "invalid_recordings",
  "enrollment_failed_unsupported_audio",
  "enrollment_failed_invalid_recording_count",
]);

const STYLE = `
.dialog-content p { margin: 0; }
.phrase-card {
  margin: 0; padding: 24px 16px; text-align: center; font-size: var(--ha-font-size-xl, 20px); line-height: 1.5;
  border: 1px solid var(--divider-color); border-radius: var(--ha-border-radius-lg, 12px);
  background: var(--secondary-background-color); overflow-wrap: anywhere;
}
.phrase-card.recording { border-color: var(--error-color, #db4437); box-shadow: 0 0 0 1px var(--error-color, #db4437); }
.phrase-actions { display: flex; justify-content: center; }
.quiet { color: var(--secondary-text-color); }
progress { width: 100%; accent-color: var(--primary-color); }
`;

// Where the phrases are recorded: this device, or a voice assistant's entity. "" is not chosen.
const THIS_DEVICE = "this_device";

function newState() {
  return {
    open: false,
    step: "consent",
    personId: null,
    name: "",
    delegated: false,
    retention: null,
    decision: null,
    unusable: null,
    resumable: false,
    saved: 0,
    index: 0,
    mic: "idle",
    current: null,
    recordings: [],
    microphone: null,
    microphones: [],
    assistants: [],
    source: THIS_DEVICE,
    pending: false,
    stopping: false,
    error: null,
  };
}

// The consent decision Continue records: confirming one a restore left unconfirmed, giving
// it, or nothing when it already stands.
export function consentDecision(consent) {
  const actions = consent?.actions ?? [];
  return actions.includes("confirm") ? "confirm" : actions.includes("grant") ? "grant" : null;
}

export function enrollmentErrorText(code) {
  return (
    V.errors[code] ??
    V.assistant.errors[code] ??
    STRINGS.people.voiceIdentity.blockers[code] ??
    STRINGS.people.voiceIdentity.consent.errors[code] ??
    V.errors.enrollment_failed_unknown
  );
}

const button = (action, label, cls, disabled = false) =>
  html`<button type="button" class="button ${cls}" data-enroll="${action}"${disabled ? html` disabled` : ""}>${label}</button>`;

const alertBox = (text) => (text ? html`<div class="alert" role="alert" tabindex="-1">${text}</div>` : "");

function frame(title, content, footer) {
  return html`<header class="dialog-header"><h2 id="enroll-title" class="dialog-title" tabindex="-1">${title}</h2></header>
<div class="dialog-content">${content}</div>
<footer class="dialog-footer">${footer}</footer>`;
}

const usesAssistant = (state) => Boolean(state.source) && state.source !== THIS_DEVICE;

// Shown only when there is a choice. What an assistant means for the recording is said where
// it is chosen, before anything is recorded with it (DL-240, DL-267).
function sourceChoice(state, disabled) {
  if (!state.assistants.length) {
    return "";
  }
  const A = V.assistant;
  const option = (value, label, off = false) =>
    html`<option value="${value}"${state.source === value ? html` selected` : ""}${off ? html` disabled` : ""}>${label}</option>`;
  const help = usesAssistant(state) ? A.disclosure : state.unusable ? A.instead(V.microphone[state.unusable]) : A.advice;
  return html`<div class="field"><label class="field-label" for="enroll-source">${A.label}</label><span class="select-shell"><select id="enroll-source" class="text-input" data-enroll-source aria-describedby="enroll-source-help"${disabled ? html` disabled` : ""}>${state.source ? "" : option("", A.choose)}${option(THIS_DEVICE, A.thisDevice, Boolean(state.unusable))}${state.assistants.map((a) => option(a.entity_id, a.area ? A.inRoom(a.name, a.area) : a.name))}</select></span></div>
<p id="enroll-source-help" class="quiet">${help}</p>`;
}

function consentStep(state) {
  const T = state.delegated ? V.delegated : V.self;
  const problem = state.unusable && !state.assistants.length ? V.microphone[state.unusable] : null;
  return frame(
    V.title,
    html`<p>${T.records(state.name)}</p><p>${T.use(state.name)}</p>${state.retention ? html`<p data-enroll-retention="${state.retention}">${T.recordings[state.retention](state.name)}</p>` : ""}<p data-enroll-sitting="${state.resumable ? "resumable" : "single"}">${state.resumable ? V.resumable : V.oneSitting}</p><p>${T.remove(state.name)}</p>${sourceChoice(state, state.pending)}<p><strong>${T.consent(state.name)}</strong></p>${alertBox(problem ?? (state.error ? enrollmentErrorText(state.error) : null))}`,
    [button("close", V.cancel, "plain", state.pending), button("continue", V.continue, "accent", state.pending || Boolean(problem) || !state.source)],
  );
}

// Offered once something is saved: before that there is nothing to come back to.
const laterButton = (state) => (state.resumable && state.saved ? button("later", V.finishLater, "outlined", state.pending) : "");

function phraseStep(state) {
  const total = PHRASES.length;
  const recording = state.mic === "recording";
  const listening = state.mic === "listening";
  const busy = listening || state.mic === "starting" || state.mic === "stopping" || state.pending;
  const T = state.delegated ? V.delegated : V.self;
  const status = state.pending ? V.saving : recording ? V.recording : listening ? V.assistant.listening : state.mic === "starting" ? V.starting : state.current ? (state.error ? V.notSaved : V.captured) : (usesAssistant(state) ? T.assistantInstruction : T.instruction)(state.name);
  const record = recording
    ? button("stop", V.stop, "filled")
    : button("record", state.current ? V.recordAgain : V.record, state.current ? "outlined" : "accent", busy || !state.source);
  return frame(
    V.phraseTitle(state.index + 1, total),
    html`<progress max="${total}" value="${state.index}" aria-label="${V.progress}"></progress>
<blockquote class="phrase-card${recording || listening ? " recording" : ""}" lang="en">${PHRASES[state.index]}</blockquote>
<p class="quiet" role="status">${status}</p>${alertBox(state.error ? V.microphone[state.error] ?? enrollmentErrorText(state.error) : null)}
<div class="phrase-actions">${record}</div>${sourceChoice(state, busy || recording)}`,
    [button("close", V.cancel, "plain", state.pending), laterButton(state), button("next", state.current && state.error ? V.tryAgain : state.index + 1 === total ? V.finish : V.next, "accent", !state.current || recording || busy)],
  );
}

function stopStep(state) {
  const T = state.delegated ? V.delegated : V.self;
  return frame(
    V.stopTitle,
    html`<p>${T.stopMessage(state.name)}</p>`,
    [button("keep", V.keepGoing, "plain", state.pending), button("abandon", V.stopEnrolling, "plain danger", state.pending)],
  );
}

export function renderEnrollment(state) {
  if (state.stopping) {
    return stopStep(state);
  }
  const T = state.delegated ? V.delegated : V.self;
  switch (state.step) {
    case "phrase":
      return phraseStep(state);
    case "building":
      return frame(V.buildingTitle, html`<progress aria-label="${V.buildingTitle}"></progress><p role="status">${V.building}</p>`, "");
    case "done":
      return frame(V.doneTitle, html`<p role="status">${T.done(state.name)}</p>`, button("finish", V.close, "accent"));
    case "failed":
      return frame(V.failedTitle, alertBox(enrollmentErrorText(state.error)), [
        button("close", V.cancel, "plain"),
        // Saved phrases that can still be used are kept, not recorded again.
        RECORD_AGAIN.has(state.error) ? "" : laterButton(state),
        state.resumable && !RECORD_AGAIN.has(state.error) ? "" : button("restart", V.startAgain, RECORD_AGAIN.has(state.error) ? "accent" : "outlined"),
        RECORD_AGAIN.has(state.error) ? "" : button("retry", V.tryAgain, "accent"),
      ]);
    default:
      return consentStep(state);
  }
}

export class HtbwVoiceEnrollmentDialog extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = newState();
    this._hass = null;
    this._dialog = null;
    this._person = null;
    this.recorder = new VoiceRecorder();
    // The browser's own warning when the page would close with phrases recorded.
    this._warn = (event) => {
      if (this._state.recordings.length || this._state.current) {
        event.preventDefault();
      }
    };
    this.shadowRoot.addEventListener("change", (event) => {
      if (event.target instanceof Element && event.target.matches("[data-enroll-source]")) {
        this.chooseSource(event.target.value);
      }
    });
    this.shadowRoot.addEventListener("click", (event) => {
      const target = event.target instanceof Element ? event.target.closest("[data-enroll]") : null;
      if (target && !target.disabled) {
        this.act(target.dataset.enroll);
      }
    });
  }

  // Where the next phrases are recorded; those already recorded stay as they are.
  chooseSource(source) {
    const { mic, pending } = this._state;
    if (mic === "idle" && !pending) {
      this._set({ source, error: null }, "#enroll-source");
    }
  }

  get state() {
    return this._state;
  }

  open({ hass, person }) {
    const { consent, progress = {} } = person.voice_identity;
    const assistants = person.voice_identity.assistants ?? [];
    const unusable = this.recorder.problem();
    const saved = progress.resumable ? progress.saved : 0;
    this._hass = hass;
    this._person = null;
    this._state = {
      ...newState(),
      open: true,
      personId: person.person_id,
      name: person.name,
      delegated: Boolean(consent.delegated),
      retention: consent.recordings ?? null,
      decision: consentDecision(consent),
      unusable,
      assistants,
      source: unusable && assistants.length ? "" : THIS_DEVICE,
      resumable: Boolean(progress.resumable),
      saved,
      index: saved,
    };
    this._mount();
    this._render("#enroll-title");
    if (this._dialog && !this._dialog.open) {
      this._dialog.showModal();
    }
    globalThis.window?.addEventListener?.("beforeunload", this._warn);
    // Carrying on: the consent already stands, so the next phrase comes first.
    if (saved && !this._state.decision && (saved === PHRASES.length || !unusable || assistants.length)) {
      this._begin();
    }
  }

  // The first phrase not saved yet, or, with all ten saved, creating the voice profile.
  _begin() {
    if (this._state.index >= PHRASES.length) {
      return this._submit();
    }
    this._set({ step: "phrase", pending: false, error: null }, "#enroll-title");
    return undefined;
  }

  act(action) {
    const steps = {
      continue: () => this._continue(),
      record: () => this._record(),
      stop: () => this._stop(),
      next: () => this._next(),
      retry: () => this._submit(),
      restart: () => this._set({ step: "phrase", index: 0, saved: 0, recordings: [], microphones: [], current: null, error: null }, "#enroll-title"),
      later: () => this._later(),
      close: () => this.requestClose(),
      keep: () => this._set({ stopping: false }, "#enroll-title"),
      abandon: () => this._abandon(),
      finish: () => this._close(),
    };
    return steps[action]?.();
  }

  // The saved phrases stay with the App; one recorded but not saved with Next is forgotten.
  _later() {
    return this._state.pending ? undefined : this._close();
  }

  // Escape: never loses what is saved.
  escape() {
    const { step, resumable, saved, stopping } = this._state;
    if (stopping) {
      return this.act("keep");
    }
    return resumable && saved && (step === "phrase" || step === "failed") ? this._later() : this.requestClose();
  }

  // Cancel, and Escape with nothing saved. Before Continue nothing has happened, so it just closes. After it,
  // recorded phrases are asked about first; while the profile is created it can't stop.
  requestClose() {
    const state = this._state;
    if (state.pending || state.step === "building") {
      return undefined;
    }
    if (state.step === "consent" || state.step === "done") {
      return this._close();
    }
    if (state.mic !== "idle") {
      this.recorder.cancel();
    }
    if (state.saved || state.recordings.length || state.current || state.mic === "recording" || state.mic === "listening") {
      this._set({ stopping: true, mic: "idle" }, '[data-enroll="keep"]');
      return undefined;
    }
    return this._abandon();
  }

  async _continue() {
    if (this._state.pending || !this._state.source || (this._state.unusable && !usesAssistant(this._state))) {
      return;
    }
    if (this._state.decision) {
      this._set({ pending: true, error: null });
      try {
        this._person = await decideVoiceConsent(this._hass, this._state.personId, this._state.decision);
      } catch (error) {
        this._set({ pending: false, error: error?.code ?? "unknown" }, '[role="alert"]');
        return;
      }
    }
    await this._begin();
  }

  async _record() {
    if (this._state.mic !== "idle" || this._state.pending || !this._state.source) {
      return;
    }
    if (usesAssistant(this._state)) {
      await this._listen();
      return;
    }
    this._set({ mic: "starting", current: null, error: null });
    try {
      await this.recorder.start({ onLimit: () => this._stop() });
    } catch (error) {
      if (this._state.mic === "starting") {
        this._set({ mic: "idle", error: error.code }, '[data-enroll="record"]');
      }
      return;
    }
    this._set({ mic: "recording" }, '[data-enroll="stop"]');
  }

  // The assistant prompts, listens and stops by itself. An answer that comes after Cancel, or
  // for an earlier try, is ignored.
  async _listen() {
    const { personId, index, source } = this._state;
    const take = (this._take = {});
    this._set({ mic: "listening", current: null, error: null });
    let heard = null;
    let error = null;
    try {
      heard = await captureVoicePhrase(this._hass, personId, index, source);
    } catch (err) {
      const code = err?.code;
      error = enrollmentErrorText(code) === V.errors.enrollment_failed_unknown ? "assistant_failed" : code;
    }
    if (this._take !== take || this._state.mic !== "listening") {
      return;
    }
    this._set(
      { mic: "idle", current: heard ? { captured: heard.captured } : null, microphone: null, error },
      heard ? '[data-enroll="next"]' : '[data-enroll="record"]',
    );
  }

  async _stop() {
    if (this._state.mic !== "recording") {
      return;
    }
    this._set({ mic: "stopping" });
    const result = await this.recorder.stop();
    if (this._state.mic !== "stopping") {
      return;
    }
    this._set(
      { mic: "idle", current: result.recording ?? null, microphone: result.microphone ?? null, error: result.problem ?? null },
      result.recording ? '[data-enroll="next"]' : '[data-enroll="record"]',
    );
  }

  _next() {
    const { current, index, recordings, microphone, mic, pending } = this._state;
    if (!current || mic !== "idle" || pending) {
      return undefined;
    }
    if (this._state.resumable) {
      return this._savePhrase();
    }
    const kept = [...recordings, current];
    const microphones = [...this._state.microphones, microphone];
    if (kept.length === PHRASES.length) {
      this._state = { ...this._state, recordings: kept, microphones, current: null };
      return this._submit();
    }
    this._set({ recordings: kept, microphones, current: null, index: index + 1, error: null }, '[data-enroll="record"]');
    return undefined;
  }

  // Next moves on only once the App has saved the phrase; sending one again replaces it.
  async _savePhrase() {
    const { personId, index, current, microphone } = this._state;
    this._set({ pending: true, error: null });
    try {
      this._person = await saveVoicePhrase(this._hass, personId, index, current, microphone);
    } catch (error) {
      this._set({ pending: false, error: error?.code ?? "enrollment_failed_unknown" }, '[role="alert"]');
      return;
    }
    this._set({ pending: false, current: null, index: index + 1, saved: index + 1 }, '[data-enroll="record"]');
    if (index + 1 === PHRASES.length) {
      await this._submit();
    }
  }

  async _submit() {
    if (this._state.step === "building") {
      return;
    }
    this._set({ step: "building", error: null });
    try {
      const { personId, recordings, microphones, resumable } = this._state;
      this._person = await enrollVoice(this._hass, personId, resumable ? null : recordings, microphones);
    } catch (error) {
      this._set({ step: "failed", error: error?.code ?? "enrollment_failed_unknown" }, '[role="alert"]');
      return;
    }
    this._set({ step: "done", recordings: [] }, '[data-enroll="finish"]');
  }

  // Canceling part way: the recordings are discarded and the consent is withdrawn.
  async _abandon() {
    this._set({ recordings: [], current: null, mic: "idle", pending: true, stopping: true });
    let error = null;
    try {
      this._person = await decideVoiceConsent(this._hass, this._state.personId, "withdraw");
    } catch (err) {
      // The card then shows that consent still stands, with Delete to withdraw it.
      error = err?.code ?? "unknown";
    }
    this._close(error);
  }

  _close(error = null) {
    const { personId } = this._state;
    const person = this._person;
    this.recorder.cancel();
    this._person = null;
    this._state = newState();
    globalThis.window?.removeEventListener?.("beforeunload", this._warn);
    if (this._dialog) {
      this._dialog.close();
      this._dialog.innerHTML = "";
    }
    this.dispatchEvent(new CustomEvent("htbw-voice-enrollment-closed", { detail: { personId, person, error } }));
  }

  _mount() {
    if (this._dialog || typeof document === "undefined" || typeof this.shadowRoot.append !== "function") {
      return;
    }
    const style = document.createElement("style");
    style.textContent = DIALOG_STYLE + STYLE;
    this._dialog = document.createElement("dialog");
    this._dialog.setAttribute("aria-labelledby", "enroll-title");
    this._dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      this.escape();
    });
    this.shadowRoot.append(style, this._dialog);
  }

  markup() {
    return renderEnrollment(this._state).value;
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
export function defineVoiceEnrollmentDialog() {
  if (!customElements.get(VOICE_ENROLLMENT_TAG)) {
    customElements.define(VOICE_ENROLLMENT_TAG, HtbwVoiceEnrollmentDialog);
  }
}
