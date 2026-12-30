// Voice Enrollment in the panel (WP-22, DL-263; Issue #163): the consent screen, the ten
// phrases and the recorder. A scripted microphone and Home Assistant connection stand in;
// the audio is generated numbers, never anyone's voice.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

globalThis.HTMLElement = class {
  constructor() {
    this.events = [];
  }
  attachShadow() {
    this.shadowRoot = { addEventListener() {} };
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    this.events.push(event);
    return true;
  }
};

const load = (name) => import(new URL(`../../custom_components/htbw/frontend/${name}`, import.meta.url).href);
const { HtbwVoiceEnrollmentDialog, PHRASES, consentDecision, enrollmentErrorText } = await load("voice-enrollment-dialog.js");
const R = await load("voice-recorder.js");
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

const PERSON = (consent = {}, name = "Alex", progress = undefined) => ({
  person_id: "alex",
  name,
  voice_identity: {
    progress,
    enrollment: { available: true, allowed: true, blocker: null },
    consent: { state: "not_given", actions: ["grant"], recordings: "delete", ...consent },
  },
});

function start({ person = PERSON(), unusable = null, refuse = {}, answers = [], heard = async () => ({ captured: "t1" }) } = {}) {
  const sent = [];
  const hass = {
    callWS: async (msg) => {
      if (msg.type.endsWith("/capture")) {
        sent.push(msg);
        return heard(msg);
      }
      sent.push(msg.decision);
      if (refuse[msg.decision]) {
        throw { code: refuse[msg.decision] };
      }
      return { ...person, after: msg.decision };
    },
    fetchWithAuth: async (url, init) => {
      sent.push({ url, ...JSON.parse(init.body) });
      const code = answers.shift();
      return code ? { ok: false, json: async () => ({ code }) } : { ok: true, json: async () => ({ person: { ...person, after: "enrolled" } }) };
    },
  };
  const mic = { on: false, problem: null, denied: null, count: 0, limit: null };
  const dialog = new HtbwVoiceEnrollmentDialog();
  dialog.recorder = {
    problem: () => unusable,
    start: async ({ onLimit }) => {
      if (mic.denied) {
        throw { code: mic.denied };
      }
      mic.on = true;
      mic.limit = onLimit;
    },
    stop: async () => {
      mic.on = false;
      return mic.problem ? { problem: mic.problem } : { recording: `r${++mic.count}`, ...(mic.name ? { microphone: mic.name } : {}) };
    },
    cancel: () => {
      mic.on = false;
    },
  };
  dialog.open({ hass, person });
  return { dialog, sent, mic, html: () => dialog.markup(), closed: () => dialog.events.at(-1)?.detail };
}
async function phrase(dialog) {
  await dialog.act("record");
  await dialog.act("stop");
  await dialog.act("next");
}

test("the ten approved phrases (DL-255), word for word and in order", () => {
  const adr = readFileSync(new URL("../../docs/architecture/adr-wyoming-compatible-voice-evidence-runtime.md", import.meta.url), "utf8");
  assert.equal(PHRASES.length, 10);
  let at = adr.indexOf("### 33.2");
  for (const text of PHRASES) {
    at = adr.indexOf(text, at + 1);
    assert.ok(at > 0, text);
  }
});

test("BW-REQ-0530: the disclosure comes first, and Continue records consent before the microphone", async () => {
  const { dialog, sent, mic, html } = start();
  // DL-240 (BW-REQ-2359, BW-REQ-2360, BW-REQ-2361): ten phrases, the voice profile kept while
  // consent stands, later comparison as evidence, and the household's recordings choice.
  assert.match(html(), /read ten short phrases aloud/);
  assert.match(html(), /for as long as your consent stands/);
  assert.match(html(), /one piece of evidence that it&#39;s you/);
  assert.match(html(), /data-enroll-retention="delete">This household deletes your ten recordings as soon as/);
  assert.match(html(), /By selecting Continue, you give your consent/);
  assert.match(html(), /data-enroll-sitting="single">Record all ten in one sitting/);
  assert.deepEqual(sent, []);
  const going = dialog.act("continue");
  assert.equal(mic.on, false);
  await going;
  assert.deepEqual(sent, ["grant"]);
  assert.match(html(), /Phrase 1 of 10/);
  const kept = start({ person: PERSON({ recordings: "retain" }) });
  assert.match(kept.html(), /data-enroll-retention="retain">This household keeps your ten recordings/);
});

test("BW-REQ-2362: a caretaker sees the same disclosure in the Person's name", async () => {
  const { dialog, html } = start({ person: PERSON({ delegated: true }, "Sam <b>") });
  assert.match(html(), /Sam &lt;b&gt; will read ten short phrases/);
  assert.match(html(), /This household deletes Sam &lt;b&gt;&#39;s ten recordings/);
  assert.match(html(), /you give consent for Sam &lt;b&gt;, as their caretaker\. It&#39;s recorded as your choice, not theirs/);
  await dialog.act("continue");
  assert.match(html(), /have Sam &lt;b&gt; read the phrase aloud/);
});

test("BW-REQ-0661: ten phrases, one card each, then one request with exactly ten recordings", async () => {
  const { dialog, sent, html, closed } = start();
  await dialog.act("continue");
  for (let n = 1; n <= 10; n++) {
    assert.match(html(), new RegExp(`Phrase ${n} of 10`));
    assert.match(html(), /data-enroll="next" disabled/, "Next waits for the recording");
    assert.equal(sent.length, 1, "nothing is sent until the last Next");
    await phrase(dialog);
  }
  await settle();
  assert.equal(sent.length, 2);
  assert.deepEqual(sent[1], {
    url: "/api/htbw/voice_enrollment",
    person_id: "alex",
    recordings: Array.from({ length: 10 }, (_, i) => `r${i + 1}`),
  });
  assert.match(html(), /Your voice profile has been created/);
  assert.deepEqual(dialog.state.recordings, [], "the recordings are forgotten");
  dialog.act("finish");
  assert.equal(closed().person.after, "enrolled");
});

test("DL-144: what each phrase was recorded with goes along, when the browser says", async () => {
  const kept = start({ person: KEPT() });
  kept.mic.name = "Desk mic";
  await kept.dialog.act("continue");
  await phrase(kept.dialog);
  assert.equal(kept.sent[1].microphone, "Desk mic");
  const once = start();
  await once.dialog.act("continue");
  for (let n = 1; n <= 10; n++) {
    once.mic.name = n === 1 ? null : "Desk mic";
    await phrase(once.dialog);
  }
  await settle();
  assert.deepEqual(once.sent[1].microphones, [null, ...Array(9).fill("Desk mic")]);
});

test("a phrase can be recorded again; a problem is named and nothing is kept", async () => {
  const { dialog, mic, html } = start();
  await dialog.act("continue");
  await dialog.act("record");
  assert.match(html(), /Recording\. Read the phrase/);
  assert.match(html(), /data-enroll="next" disabled/);
  await dialog.act("stop");
  assert.match(html(), /Record again/);
  mic.problem = "silent";
  await phrase(dialog);
  assert.match(html(), /No sound was recorded/);
  assert.match(html(), /Phrase 1 of 10/);
  mic.denied = "permission_denied";
  await dialog.act("record");
  assert.match(html(), /isn&#39;t allowed to use the microphone/);
  mic.denied = mic.problem = null;
  await dialog.act("record");
  await mic.limit();
  assert.match(html(), /Phrase recorded/, "the longest recording stops by itself");
});

test("without a usable microphone nothing starts and no consent is recorded", async () => {
  const { dialog, sent, html, closed } = start({ unusable: "insecure" });
  assert.match(html(), /Open Home Assistant with an https address/);
  assert.match(html(), /data-enroll="continue" disabled/);
  await dialog.act("continue");
  await dialog.act("close");
  assert.deepEqual(sent, []);
  assert.deepEqual(closed(), { personId: "alex", person: null, error: null });
});

test("a consent that can't be saved goes no further", async () => {
  const { dialog, html } = start({ refuse: { grant: "trust_unavailable" } });
  await dialog.act("continue");
  assert.match(html(), /role="alert"[^>]*>Your consent can&#39;t be saved right now/);
  assert.equal(dialog.state.step, "consent");
});

const KEPT = (saved = 0, consent = {}) =>
  PERSON({ recordings: "retain", ...(saved ? { state: "granted", actions: ["withdraw"] } : {}), ...consent }, "Alex", { resumable: true, saved, expires_at: null });

test("DL-264: when recordings are kept, each phrase is saved and the rest can wait", async () => {
  const { dialog, sent, html, closed } = start({ person: KEPT() });
  assert.match(html(), /data-enroll-sitting="resumable">You don&#39;t have to record all ten at once/);
  assert.match(html(), /within 30 days/);
  await dialog.act("continue");
  assert.ok(!html().includes('data-enroll="later"'), "nothing is saved yet");
  await phrase(dialog);
  assert.deepEqual(sent[1], { url: "/api/htbw/voice_enrollment", person_id: "alex", index: 0, recording: "r1" });
  assert.match(html(), /Phrase 2 of 10/);
  assert.deepEqual(dialog.state.recordings, [], "the page keeps no copy");
  await dialog.act("later");
  assert.equal(closed().person.after, "enrolled", "the page shows what was saved");
  assert.ok(!sent.includes("withdraw"), "consent stands");
  // Escape never loses what is saved.
  const again = start({ person: KEPT(4) });
  again.dialog.escape();
  assert.deepEqual(again.sent, []);
  assert.equal(again.closed().error, null);
});

test("DL-264: it carries on from the first phrase not saved, then uses the ten saved", async () => {
  const { dialog, sent, html } = start({ person: KEPT(8) });
  assert.match(html(), /Phrase 9 of 10/, "the consent already stands");
  await phrase(dialog);
  await phrase(dialog);
  await settle();
  assert.deepEqual(sent.map((s) => s.index ?? s.saved), [8, 9, true]);
  assert.deepEqual(sent[2], { url: "/api/htbw/voice_enrollment", person_id: "alex", saved: true });
  assert.match(html(), /Your voice profile has been created/);
  // All ten saved but no profile yet: only that is left.
  const whole = start({ person: KEPT(10) });
  await settle();
  assert.deepEqual(whole.sent.map((s) => s.saved), [true]);
  // A consent to confirm, or no microphone, comes first.
  const restored = start({ person: KEPT(4, { actions: ["confirm", "withdraw"] }) });
  assert.equal(restored.dialog.state.step, "consent");
  await restored.dialog.act("continue");
  assert.match(restored.html(), /Phrase 5 of 10/);
  assert.equal(start({ person: KEPT(4), unusable: "insecure" }).dialog.state.step, "consent");
});

test("DL-264: a phrase that isn't saved stays on screen; Cancel deletes them all", async () => {
  const { dialog, sent, html } = start({ person: KEPT(4), answers: ["enrollment_failed_timeout"] });
  await phrase(dialog);
  assert.match(html(), /Phrase 5 of 10/);
  assert.match(html(), /took too long to answer/);
  await dialog.act("next");
  assert.deepEqual(sent[1], sent[0], "the same phrase is sent again");
  assert.match(html(), /Phrase 6 of 10/);
  dialog.act("close");
  assert.match(html(), /will be deleted and your voice consent will be revoked/);
  dialog.escape();
  assert.match(html(), /Phrase 6 of 10/, "Escape doesn't cancel");
  dialog.act("close");
  await dialog.act("abandon");
  assert.equal(sent.at(-1), "withdraw");
});

test("DL-264: a failure keeps saved phrases unless they can't be used", async () => {
  const { dialog, html } = start({ person: KEPT(10), answers: ["enrollment_failed_encoder_failed", "enrollment_failed_unsupported_audio"] });
  await settle();
  assert.ok(html().includes('data-enroll="later"') && html().includes('data-enroll="retry"') && !html().includes('data-enroll="restart"'));
  await dialog.act("retry");
  assert.ok(html().includes('data-enroll="restart"') && !html().includes('data-enroll="later"'));
  dialog.act("restart");
  assert.match(html(), /Phrase 1 of 10/);
});

test("stopping part way asks first, then discards the recordings and revokes consent", async () => {
  const { dialog, sent, html, closed } = start();
  await dialog.act("continue");
  await phrase(dialog);
  dialog.act("close");
  assert.match(html(), /Cancel Voice Enrollment\?/);
  assert.ok(!html().includes('data-enroll="later"'), "nothing can be kept for later");
  dialog.act("keep");
  assert.match(html(), /Phrase 2 of 10/);
  dialog.act("close");
  await dialog.act("abandon");
  assert.deepEqual(sent, ["grant", "withdraw"]);
  assert.equal(closed().person.after, "withdraw");
  assert.deepEqual(dialog.state.recordings, []);
  // With nothing recorded there is nothing to ask about.
  const early = start();
  await early.dialog.act("continue");
  await early.dialog.act("close");
  assert.deepEqual(early.sent, ["grant", "withdraw"]);
  // A revocation that couldn't be saved is reported, never assumed.
  const refused = start({ refuse: { withdraw: "not_saved" } });
  await refused.dialog.act("continue");
  await refused.dialog.act("close");
  assert.equal(refused.closed().error, "not_saved");
});

test("a failure is never shown as enrolled: the same recordings are tried again, or new ones made", async () => {
  const { dialog, sent, html } = start({ answers: ["enrollment_failed_timeout", "enrollment_failed_unsupported_audio"] });
  await dialog.act("continue");
  for (let n = 0; n < 10; n++) {
    await phrase(dialog);
  }
  await settle();
  assert.match(html(), /took too long to answer/);
  await dialog.act("retry");
  assert.deepEqual(sent[2].recordings, sent[1].recordings);
  assert.match(html(), /The recordings couldn&#39;t be used/);
  assert.ok(!html().includes('data-enroll="retry"'), "the same recordings can't help");
  dialog.act("restart");
  assert.match(html(), /Phrase 1 of 10/);
  assert.deepEqual(dialog.state.recordings, []);
});

test("while the voice profile is created, it can't be closed", async () => {
  const { dialog } = start();
  dialog._state = { ...dialog.state, step: "building" };
  dialog.act("close");
  assert.equal(dialog.events.length, 0);
});

test("Continue confirms a restored consent, or records nothing when it already stands", async () => {
  assert.equal(consentDecision({ actions: ["grant", "confirm", "withdraw"] }), "confirm");
  const { dialog, sent } = start({ person: PERSON({ state: "granted", actions: ["withdraw"] }) });
  await dialog.act("continue");
  assert.deepEqual(sent, []);
  assert.equal(dialog.state.step, "phrase");
  assert.match(enrollmentErrorText("app_unreachable"), /can't be reached/);
  assert.match(enrollmentErrorText("something_new"), /couldn't create the voice profile/);
});

// --- The recorder ------------------------------------------------------------------------

function browser({ rate = 48000, fail = null, secure = true } = {}) {
  const log = { stopped: 0, closed: 0, node: null, timer: null };
  const track = { label: "Desk mic", stop: () => log.stopped++ };
  const win = {
    isSecureContext: secure,
    setTimeout: (fn, ms) => ((log.timer = { fn, ms }), 1),
    clearTimeout: () => null,
    navigator: {
      mediaDevices: {
        getUserMedia: async () => {
          if (fail) {
            throw Object.assign(new Error("synthetic"), { name: fail });
          }
          return { getTracks: () => [track] };
        },
      },
    },
    AudioContext: class {
      constructor() {
        this.sampleRate = rate;
        this.state = "running";
        this.audioWorklet = { addModule: async (url) => assert.match(url, /recorder-worklet\.js$/) };
      }
      createMediaStreamSource() {
        return { connect: () => null };
      }
      async resume() {}
      async close() {
        log.closed++;
      }
    },
    AudioWorkletNode: class {
      constructor() {
        this.port = {};
        log.node = this;
      }
    },
    OfflineAudioContext: class {
      constructor(channels, length, target) {
        Object.assign(this, { length, target });
      }
      createBuffer() {
        return { copyToChannel: () => null };
      }
      createBufferSource() {
        return { connect: () => null, start: () => null };
      }
      async startRendering() {
        return { getChannelData: () => new Float32Array(this.length).fill(0.5) };
      }
    },
  };
  return { win, log };
}

test("a recording becomes 16 kHz 16-bit mono, and the microphone is turned off", async () => {
  const { win, log } = browser();
  const recorder = new R.VoiceRecorder({ win });
  assert.equal(recorder.problem(), null);
  await recorder.start();
  assert.equal(log.timer.ms, 20000);
  log.node.port.onmessage({ data: new Float32Array(48000).fill(0.5) });
  log.node.port.onmessage({ data: new Float32Array(48000).fill(0.5) });
  const { recording, microphone } = await recorder.stop();
  assert.equal(microphone, "Desk mic");
  assert.equal(Buffer.from(recording, "base64").length, 2 * 16000 * 2, "two seconds");
  assert.equal(log.stopped, 1);
  assert.equal(log.closed, 1);
  assert.deepEqual(await recorder.stop(), { problem: "failed" });
});

test("samples are little-endian, clipped, and never longer than 20 seconds", () => {
  assert.deepEqual([...R.toPcm16(new Float32Array([0, 1, -1, 2]))], [0, 0, 255, 127, 0, 128, 255, 127]);
  assert.equal(R.toPcm16(new Float32Array(21 * 16000)).length, 20 * 16000 * 2);
  assert.equal(R.recordingProblem(new Float32Array(15999)), "too_short");
  assert.equal(R.recordingProblem(new Float32Array(16000)), "silent");
});

test("the browser's refusals are named, and closing while it asks leaves no microphone on", async () => {
  assert.equal(R.microphoneProblem({ isSecureContext: false }), "insecure");
  assert.equal(R.microphoneProblem({ isSecureContext: true }), "unsupported");
  for (const [name, code] of [["NotAllowedError", "permission_denied"], ["NotFoundError", "not_found"], ["NotReadableError", "in_use"], ["Other", "failed"]]) {
    await assert.rejects(new R.VoiceRecorder({ win: browser({ fail: name }).win }).start(), { code });
  }
  const { win, log } = browser({ rate: 16000 });
  const recorder = new R.VoiceRecorder({ win });
  const starting = recorder.start();
  recorder.cancel();
  await assert.rejects(starting, { code: "canceled" });
  assert.ok(log.stopped >= 1);
});

const KITCHEN = { entity_id: "assist_satellite.kitchen", name: "Kitchen assistant", area: "Kitchen <b>" };
const WITH_ASSISTANT = (consent, progress) => {
  const person = PERSON(consent, "Alex", progress);
  person.voice_identity.assistants = [KITCHEN];
  return person;
};

test("DL-267: with a voice assistant, the same cards, and only a token stands for the recording", async () => {
  const { dialog, sent, mic, html } = start({ person: WITH_ASSISTANT() });
  assert.match(html(), /<option value="this_device" selected>This device/);
  assert.match(html(), /Kitchen assistant \(Kitchen &lt;b&gt;\)/);
  assert.doesNotMatch(html(), /speech-to-text/);
  dialog.chooseSource(KITCHEN.entity_id);
  // Said before consent is given and before anything is recorded with it.
  assert.match(html(), /speech-to-text service, which may be outside your home.*By selecting Continue, you give your consent/s);
  await dialog.act("continue");
  assert.match(html(), /When the voice assistant asks, read the phrase aloud/);
  const going = dialog.act("record");
  assert.match(html(), /Wait for the voice assistant to ask/);
  assert.match(html(), /data-enroll-source[^>]* disabled/);
  assert.match(html(), /data-enroll="next" disabled/);
  await going;
  assert.equal(mic.on, false, "the browser's microphone stays off");
  assert.deepEqual(sent[1], { type: "htbw/people/voice_identity/capture", person_id: "alex", index: 0, assistant: KITCHEN.entity_id });
  await dialog.act("next");
  dialog.chooseSource("this_device");
  await phrase(dialog);
  assert.deepEqual(dialog.state.recordings, [{ captured: "t1" }, "r1"]);
});

test("DL-267: without a usable microphone, a voice assistant still works once chosen", async () => {
  const { dialog, sent, html } = start({ person: WITH_ASSISTANT(), unusable: "insecure" });
  assert.match(html(), /<option value="this_device" disabled>/);
  assert.match(html(), /record with a voice assistant instead of this device\. The microphone only works on a secure page/);
  assert.match(html(), /data-enroll="continue" disabled/);
  await dialog.act("continue");
  assert.deepEqual(sent, []);
  dialog.chooseSource(KITCHEN.entity_id);
  await dialog.act("continue");
  assert.deepEqual(sent, ["grant"]);
  assert.match(html(), /Phrase 1 of 10/);
  // Carrying on later asks for the choice again before anything is recorded.
  const later = start({ person: WITH_ASSISTANT({ actions: ["withdraw"] }, { resumable: true, saved: 3 }), unusable: "insecure" });
  assert.match(later.html(), /Phrase 4 of 10/);
  assert.match(later.html(), /data-enroll="record" disabled/);
  await later.dialog.act("record");
  assert.deepEqual(later.sent, []);
});

test("DL-267: what an assistant didn't record is said, and an answer after Cancel is ignored", async () => {
  for (const [code, text] of [["assistant_cut_short", /stopped listening too early/], ["assistant_busy", /is busy/], ["unknown_error", /couldn&#39;t record the phrase/], ["caretaker_required", /caretaker/]]) {
    const { dialog, html } = start({ person: WITH_ASSISTANT(), heard: async () => { throw { code }; } });
    dialog.chooseSource(KITCHEN.entity_id);
    await dialog.act("continue");
    await dialog.act("record");
    assert.match(html(), text);
    assert.match(html(), /data-enroll="next" disabled/);
  }
  let answer;
  const { dialog, html } = start({ person: WITH_ASSISTANT(), heard: () => new Promise((resolve) => { answer = resolve; }) });
  dialog.chooseSource(KITCHEN.entity_id);
  await dialog.act("continue");
  const going = dialog.act("record");
  dialog.chooseSource("this_device");
  assert.equal(dialog.state.source, KITCHEN.entity_id, "not while it listens");
  dialog.requestClose();
  assert.match(html(), /Cancel Voice Enrollment\?/);
  answer({ captured: "late" });
  await going;
  assert.equal(dialog.state.current, null);
});

// Owner's HA-DEV test, 2026-12-30: "Phrase recorded. Select Next" stood above the error.
test("a phrase that wasn't saved says so and offers Try again, not Next", async () => {
  const saving = PERSON({ recordings: "retain", state: "granted", actions: ["withdraw"] }, "Alex", { resumable: true, saved: 1, expires_at: null });
  const { dialog, html } = start({ person: saving, answers: ["enrollment_failed_voice_data_deleted"] });
  await settle();
  await dialog.act("record");
  await dialog.act("stop");
  assert.match(html(), /Phrase recorded\. Select Next/);
  await dialog.act("next");
  assert.match(html(), /recorded but not saved/);
  assert.match(html(), /Voice Identity was turned off/);
  assert.doesNotMatch(html(), /Select Next/);
  assert.match(html(), /data-enroll="next">Try again</);
  await dialog.act("next");
  assert.equal(dialog.state.index, 2, "the same recording is sent again and saved");
});
