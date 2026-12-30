// Records one enrollment phrase from the browser's microphone (WP-22, Issue #163) as the
// Voice Evidence app expects it: 16 kHz, 16-bit, mono PCM.
//
// Native-First (DL-175): follows Home Assistant's own src/util/audio-recorder.ts (a secure
// page, getUserMedia, an AudioContext and an AudioWorklet, with the same reading of the
// browser's errors). That module is internal to its frontend, so it can't be imported.
//
// The microphone is on only between start() and stop(). A recording stays in this page's
// memory; nothing here sends or stores it.

export const SAMPLE_RATE = 16000;
export const MIN_SECONDS = 1;
export const MAX_SECONDS = 20;
// Below this peak a recording holds no speech at all, as from a muted microphone. It says
// nothing about whether a voice can be recognized: the app decides that (DL-36).
const SILENCE_PEAK = 0.005;

// Why this page can't record, before asking for the microphone; null when it can.
export function microphoneProblem(win = globalThis) {
  if (!win.isSecureContext) {
    return "insecure";
  }
  return win.navigator?.mediaDevices?.getUserMedia && win.AudioContext && win.AudioWorkletNode && win.OfflineAudioContext
    ? null
    : "unsupported";
}

export function microphoneError(error) {
  switch (error?.name) {
    case "NotAllowedError":
    case "SecurityError":
      return "permission_denied";
    case "NotFoundError":
    case "OverconstrainedError":
      return "not_found";
    case "NotReadableError":
      return "in_use";
    default:
      return "failed";
  }
}

export function joinChunks(chunks) {
  const joined = new Float32Array(chunks.reduce((sum, chunk) => sum + chunk.length, 0));
  let at = 0;
  for (const chunk of chunks) {
    joined.set(chunk, at);
    at += chunk.length;
  }
  return joined;
}

// Little-endian 16-bit samples, never longer than the app accepts.
export function toPcm16(samples) {
  const length = Math.min(samples.length, MAX_SECONDS * SAMPLE_RATE);
  const view = new DataView(new ArrayBuffer(length * 2));
  for (let i = 0; i < length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(i * 2, Math.round(s < 0 ? s * 0x8000 : s * 0x7fff), true);
  }
  return new Uint8Array(view.buffer);
}

export function toBase64(bytes) {
  let text = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(text);
}

// "too_short", "silent", or null for a recording worth keeping.
export function recordingProblem(samples) {
  if (samples.length < MIN_SECONDS * SAMPLE_RATE) {
    return "too_short";
  }
  return samples.some((s) => Math.abs(s) >= SILENCE_PEAK) ? null : "silent";
}

async function resample(win, samples, rate) {
  if (rate === SAMPLE_RATE || !samples.length) {
    return samples;
  }
  const length = Math.ceil((samples.length * SAMPLE_RATE) / rate);
  const offline = new win.OfflineAudioContext(1, length, SAMPLE_RATE);
  const buffer = offline.createBuffer(1, samples.length, rate);
  buffer.copyToChannel(samples, 0);
  const source = offline.createBufferSource();
  source.buffer = buffer;
  source.connect(offline.destination);
  source.start();
  return (await offline.startRendering()).getChannelData(0);
}

export class VoiceRecorder {
  constructor({ win = globalThis } = {}) {
    this._win = win;
    this._session = null;
  }

  problem() {
    return microphoneProblem(this._win);
  }

  // Turns the microphone on. Throws {code} when it can't. ``onLimit`` is called when the
  // longest recording is reached; the caller then stops as usual.
  async start({ onLimit = () => {} } = {}) {
    this.cancel();
    const win = this._win;
    const session = { chunks: [], stream: null, context: null, timer: null };
    this._session = session;
    try {
      session.stream = await win.navigator.mediaDevices.getUserMedia({ audio: true });
      if (this._session === session) {
        session.context = new win.AudioContext();
        await session.context.audioWorklet.addModule(new URL("./recorder-worklet.js", import.meta.url).href);
      }
      if (this._session === session) {
        const node = new win.AudioWorkletNode(session.context, "htbw-recorder");
        node.port.onmessage = (event) => session.chunks.push(event.data);
        session.context.createMediaStreamSource(session.stream).connect(node);
        await session.context.resume();
      }
    } catch (error) {
      this._release(session);
      throw { code: microphoneError(error) };
    }
    if (this._session !== session) {
      // Closed while the browser was still asking for permission.
      this._release(session);
      throw { code: "canceled" };
    }
    session.timer = win.setTimeout(onLimit, MAX_SECONDS * 1000);
  }

  // Turns the microphone off and answers {recording (base64), microphone} or {problem}. The
  // microphone is the browser's own name for it; null when it gives none.
  async stop() {
    const session = this._session;
    if (!session) {
      return { problem: "failed" };
    }
    const rate = session.context.sampleRate;
    const microphone = session.stream.getTracks()[0]?.label || null;
    this._release(session);
    try {
      const samples = await resample(this._win, joinChunks(session.chunks), rate);
      const problem = recordingProblem(samples);
      return problem ? { problem } : { recording: toBase64(toPcm16(samples)), microphone };
    } catch {
      return { problem: "failed" };
    }
  }

  cancel() {
    if (this._session) {
      this._release(this._session);
    }
  }

  _release(session) {
    if (this._session === session) {
      this._session = null;
    }
    this._win.clearTimeout(session.timer);
    for (const track of session.stream?.getTracks() ?? []) {
      track.stop();
    }
    if (session.context && session.context.state !== "closed") {
      Promise.resolve(session.context.close()).catch(() => null);
    }
  }
}
