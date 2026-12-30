// Runs in the browser's audio thread while a phrase is recorded (WP-22, Issue #163): passes
// each block of microphone samples to voice-recorder.js, as Home Assistant's own
// recorder-worklet.js does. It keeps nothing.
class HtbwRecorderProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (channel) {
      this.port.postMessage(channel.slice(0));
    }
    return true;
  }
}

registerProcessor("htbw-recorder", HtbwRecorderProcessor);
