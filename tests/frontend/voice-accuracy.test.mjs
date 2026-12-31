// The household voice accuracy test in the panel (WP-91, DL-270; Issue #164). A scripted Home
// Assistant connection stands in; there is no sound here at all.

import assert from "node:assert/strict";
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
const { COMMANDS, HtbwVoiceAccuracyDialog, accuracyErrorText, remaining } = await load("voice-accuracy-dialog.js");
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

const KITCHEN = { entity_id: "assist_satellite.kitchen", name: "Kitchen assistant", area: "Kitchen" };
const OFFICE = { entity_id: "assist_satellite.office", name: "Office assistant", area: null };
const GROUPS = [
  { distance: "near", length: "short", tested: 10, compared: 10, right: 9 },
  { distance: "near", length: "longer", tested: 2, compared: 0, right: 0 },
  { distance: "far", length: "short", tested: 0, compared: 0, right: 0 },
];
const all = (distance) => COMMANDS.map((_, command) => ({ command, distance }));

function start({ read = [], refuse = {}, assistants = [KITCHEN], delegated = false, name = "Alex", capture = null, alone = false } = {}) {
  const sent = [];
  const hass = {
    callWS: async ({ type, ...msg }) => {
      const step = type.split("/").at(-1);
      sent.push({ step, ...msg });
      if (refuse[step]) {
        throw { code: refuse[step] };
      }
      if (step === "capture") {
        await capture?.(msg, dialog);
        return null;
      }
      return step === "delete" ? null : { read, groups: GROUPS };
    },
  };
  const dialog = new HtbwVoiceAccuracyDialog();
  dialog.open({ hass, person: { person_id: "alex", name, voice_identity: { accuracy: { available: true, assistants, alone }, consent: { delegated } } } });
  return { dialog, sent, refuse, html: () => dialog.markup(), steps: () => sent.map((s) => s.step) };
}

test("ten short commands and ten longer ones, none twice", () => {
  assert.equal(new Set(COMMANDS).size, 20);
  const words = COMMANDS.map((c) => c.split(" ").length);
  assert.ok(Math.max(...words.slice(0, 10)) < Math.min(...words.slice(10)));
});

test("BW-REQ-2490: what it involves comes first, and nothing listens before Agree and start", async () => {
  const { dialog, html, sent, steps } = start();
  assert.match(html(), /data-test-disclosure>Home Assistant also sends each command to that voice assistant&#39;s speech-to-text service/);
  assert.match(html(), /None of them is carried out/);
  assert.match(html(), /keeps only the results, never the sound/);
  assert.match(html(), /you agree to take part/);
  assert.deepEqual(sent, []);
  await dialog.act("agree");
  assert.deepEqual(steps(), ["agree"]);
  assert.match(html(), /Command 1 of 40/);
  assert.match(html(), /data-test-distance="near"/);
});

test("with nobody else enrolled, that is said before anything is read", () => {
  assert.match(start({ alone: true }).html(), /data-test-alone>No one else is enrolled yet/);
  assert.doesNotMatch(start().html(), /data-test-alone/);
});

test("a caretaker agrees for the Person, in the Person's name", () => {
  const { html } = start({ delegated: true, name: "Sam <b>" });
  assert.match(html(), /you agree for Sam &lt;b&gt; to take part, as their caretaker/);
});

test("with several voice assistants, one is chosen first", async () => {
  const { dialog, html, sent } = start({ assistants: [KITCHEN, OFFICE] });
  assert.match(html(), /data-test="agree" disabled/);
  assert.match(html(), /Kitchen assistant \(Kitchen\)/);
  await dialog.act("agree");
  assert.deepEqual(sent, []);
  dialog._set({ source: OFFICE.entity_id });
  assert.doesNotMatch(html(), /data-test="agree" disabled/);
});

test("one command follows another, and it waits for the move across the room", async () => {
  const { dialog, html, sent, steps } = start();
  await dialog.act("agree");
  await dialog.act("read");
  assert.equal(steps().filter((s) => s === "capture").length, 20);
  assert.deepEqual(sent[1], { step: "capture", person_id: "alex", command: 0, distance: "near", assistant: KITCHEN.entity_id });
  assert.match(html(), /Command 21 of 40/);
  assert.match(html(), /Now stand across the room/);
  await dialog.act("read");
  await settle();
  assert.deepEqual(sent.at(-2), { step: "capture", person_id: "alex", command: 19, distance: "far", assistant: KITCHEN.entity_id });
  assert.equal(steps().at(-1), "results");
  assert.match(html(), /Voice recognition results/);
});

test("Pause stops after the command being read, and Skip moves past one", async () => {
  const { dialog, html, steps } = start({
    capture: ({ command }, d) => {
      if (command === 1) {
        assert.match(d.markup(), /The next one follows by itself/);
        d.act("pause");
        assert.match(d.markup(), /Pausing after this command/);
        assert.match(d.markup(), /data-test="read" disabled/);
      }
    },
  });
  await dialog.act("agree");
  await dialog.act("read");
  assert.equal(steps().filter((s) => s === "capture").length, 2);
  assert.match(html(), /Command 3 of 40/);
  await dialog.act("skip");
  assert.match(html(), /Command 4 of 40/);
});

test("a command that wasn't heard stays on screen and says why", async () => {
  const refuse = { capture: "assistant_not_heard" };
  const { dialog, html } = start({ refuse });
  await dialog.act("agree");
  await dialog.act("read");
  assert.match(html(), /Command 1 of 40/);
  assert.match(html(), /role="alert" tabindex="-1">The voice assistant didn&#39;t hear the command/);
  assert.match(html(), /data-test="read">/);
});

test("it carries on from what was read before", async () => {
  assert.deepEqual(remaining([...all("near"), { command: 0, distance: "far" }])[0], { command: 1, distance: "far" });
  const later = start({ read: all("near") });
  await later.dialog.act("agree");
  assert.match(later.html(), /Command 21 of 40/);
  const finished = start({ read: [...all("near"), ...all("far")] });
  await finished.dialog.act("agree");
  assert.match(finished.html(), /Voice recognition results/);
  assert.doesNotMatch(finished.html(), /data-test="resume"/);
});

test("the results are counts, and say when there was no one to tell apart", async () => {
  const { dialog, html } = start({ read: all("near") });
  await dialog.act("agree");
  await dialog.act("results");
  assert.match(html(), /data-test-group="near-short"><th scope="row">Short, close to the voice assistant<\/th><td>9 of 10</);
  assert.match(html(), /data-test-group="near-longer">.*?<td>No one to compare with</);
  assert.match(html(), /data-test-group="far-short">.*?<td>Not read yet</);
  assert.match(html(), /data-test-alone/);
  assert.match(html(), /20 commands haven&#39;t been read yet/);
  await dialog.act("resume");
  assert.match(html(), /Command 21 of 40/);
});

test("deleting the results asks first, then closes", async () => {
  const { dialog, html, steps, refuse } = start({ read: all("near") });
  await dialog.act("agree");
  await dialog.act("results");
  dialog.act("delete");
  assert.match(html(), /The voice profile stays/);
  dialog.act("keep");
  assert.match(html(), /Voice recognition results/);
  refuse.delete = "accuracy_failed_timeout";
  await dialog.act("confirm-delete");
  assert.match(html(), /took too long to answer/);
  delete refuse.delete;
  await dialog.act("confirm-delete");
  assert.equal(steps().at(-1), "delete");
  assert.equal(dialog.state.open, false);
  assert.deepEqual(dialog.events.at(-1).detail, { personId: "alex" });
});

test("problems are named, and results that can't be read are never shown as none", async () => {
  const refused = start({ refuse: { agree: "app_update_needed" } });
  await refused.dialog.act("agree");
  assert.match(refused.html(), /role="alert"/);
  assert.match(refused.html(), /Agree and start/);
  const { dialog, html, refuse } = start();
  await dialog.act("agree");
  refuse.results = "accuracy_failed_connection_failed";
  await dialog.act("results");
  assert.match(html(), /couldn&#39;t be reached/);
  assert.doesNotMatch(html(), /<table/);
  assert.match(html(), /data-test="results">Try again/);
  assert.equal(accuracyErrorText("made_up"), "That didn't work. Try again.");
});

test("an answer after the dialog closed changes nothing", async () => {
  const { dialog, steps } = start({ capture: (_msg, d) => d.act("close") });
  await dialog.act("agree");
  await dialog.act("read");
  assert.equal(dialog.state.open, false);
  assert.equal(steps().filter((s) => s === "capture").length, 1);
});
