// People (WP-20, CAP-020; Issue #267): the People cards, the household's Guest, and a
// Person's Overview and Setup tabs, as pure views laid out as Places are (DL-227).
//
// Verifies BW-REQ-1776 (every Home Assistant Person is shown by Home Assistant's own name,
// read live, with no copy), the Places presentation reused for People, Guest as a
// household setting that is never a Person, viewer-scoped detail (sign-in details for
// administrators only; Voice Identity detail for the Person only) and that nothing is
// invented: no activity, no setup, no Guest permissions. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  GUEST_ID,
  isGuest,
  personEditAction,
  personEditMode,
  personName,
  personPath,
  renderGuestOverview,
  renderGuestSetup,
  renderPeopleList,
  renderPersonOverview,
  renderPersonSetup,
} from "../../custom_components/htbw/frontend/people.js";
import { renderMain } from "../../custom_components/htbw/frontend/views.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";

const PICTURE = "/api/image/serve/0123456789abcdef0123456789abcdef/512x512";
const PEOPLE = [
  { person_id: "alex", name: "Alex", is_self: true, picture: PICTURE, device_trackers: 2, editable: true },
  { person_id: "sam", name: "Sam <b>", is_self: false, picture: null, device_trackers: 0, editable: true },
  { person_id: "robin", name: "Robin", is_self: false, picture: null, device_trackers: 1, editable: false },
];
const ADMIN_PEOPLE = PEOPLE.map((p, i) => ({ ...p, can_sign_in: i === 0 }));
const READY = (data) => ({ status: "ready", data, error: null });
const APP = (isAdmin) => ({ status: "ready", data: { version: "test", is_admin: isAdmin }, error: null });
const PERSON = (extra = {}) =>
  READY({
    person_id: "alex",
    name: "Alex",
    is_self: true,
    picture: PICTURE,
    editable: true,
    presence: "home",
    device_trackers: [{ entity_id: "device_tracker.alex_phone", name: "Alex's phone" }],
    voice_identity: { blocker: "consent_not_granted" },
    ...extra,
  });

test("People cards: picture or the People icon, name, setup status, trackers; each opens its page", () => {
  const view = renderPeopleList(READY({ people: PEOPLE }), { isAdmin: false }).value;
  assert.match(view, /<ul class="place-grid people-grid">/, "the Places card grid");
  assert.match(view, /<a class="place-card" href="\/htbw\/people\/alex" data-nav>\s*<span class="card-media has-picture"><img src="\/api\/image\/serve\/0123456789abcdef0123456789abcdef\/512x512" alt="" loading="lazy">/);
  assert.match(view, /<span class="subject-name">Alex<\/span><span class="subject-meta">You<\/span><span class="status configured">2 device trackers<\/span>/, "whether they are set up is not said here");
  const told = renderPeopleList(READY({ people: PEOPLE.map((p, i) => ({ ...p, set_up: i === 0 })) }), { isAdmin: true }).value;
  assert.match(told, /You<\/span><span class="status configured">BehavesWell Setup done<\/span>/);
  assert.match(told, /<span class="status">No BehavesWell Setup Yet<\/span>/);
  assert.match(view, /href="\/htbw\/people\/sam" data-nav>\s*<span class="card-media"><svg class="icon"/, "the People icon without a picture");
  assert.match(view, /Sam &lt;b&gt;<\/span>/, "names are escaped");
  assert.match(view, /No device tracker/);
  assert.match(view, /Defined in Home Assistant&#39;s configuration/, "a YAML Person says so");
  assert.equal(personPath("alex"), "/htbw/people/alex");
});

test("People cards never show Home Assistant user ids; sign-in status is an administrator's", () => {
  const member = renderPeopleList(READY({ people: PEOPLE }), { isAdmin: false }).value;
  assert.ok(!member.includes("user_id") && !member.includes("Can sign in") && !member.includes("No sign-in"));
  const admin = renderPeopleList(READY({ people: ADMIN_PEOPLE }), { isAdmin: true }).value;
  assert.match(admin, /<span class="status configured">Can sign in<\/span>/);
  assert.match(admin, /<span class="status">No sign-in<\/span>/);
  assert.ok(!/voiceprint/i.test(admin));
});

test("Guest: its own card, drawn apart, a setting for the home and never a Person", () => {
  const view = renderPeopleList(READY({ people: PEOPLE }), { isAdmin: true }).value;
  assert.match(view, /<li class="guest"><a class="place-card guest-card" href="\/htbw\/people\/~guest" data-nav>/);
  assert.match(view, /<span class="subject-name">Guest<\/span><span class="subject-meta">A setting for the home, not a Person<\/span><span class="status">Not available yet<\/span>/);
  assert.ok(view.indexOf('class="guest"') > view.indexOf("/htbw/people/robin"), "after the People");
  const empty = renderPeopleList(READY({ people: [] }), { isAdmin: true }).value;
  assert.match(empty, /Home Assistant has no People yet\. Use Add Person/);
  assert.match(empty, /guest-card/, "Guest is there even before any Person");
  assert.equal(isGuest(GUEST_ID), true);
  assert.equal(isGuest("guest"), false, "a Person with the id guest is a Person");
});

test("BW-REQ-2289, BW-REQ-2290: Guest's pages use the approved wording and show readiness only; nothing is invented", () => {
  const overview = renderGuestOverview().value;
  assert.ok(
    overview.includes(
      "Guest is a setting for the home, not a Person. It describes how the home treats someone who " +
        "hasn&#39;t been identified as a known Person. It doesn&#39;t create a Home Assistant Person " +
        "or User, and it never assumes a named Person&#39;s permissions.",
    ),
    "the Owner-approved Guest Status wording (DL-228)",
  );
  assert.ok(
    overview.includes(
      "Activity handled under the Guest profile isn&#39;t attributed to a named Person unless " +
        "sufficient identity evidence establishes that association.",
    ),
    "the corrected Activity & Evidence wording (DL-228)",
  );
  assert.ok(!/will never be attributed|visitor|non-household|not a member of the household/i.test(overview));
  // DL-235: Guest uses the household's Guest role; what it may use is chosen in Entire Home > Setup.
  assert.match(overview, /data-guest-role>Uses the Guest role<\/span>/);
  assert.match(overview, /A capability nobody chose for it can&#39;t be used, and identity checks and confirmations still apply\./);
  assert.ok(!overview.includes("data-guest-settings"), "no Settings link for a viewer who can't change it");
  assert.match(renderGuestOverview({ isAdmin: true }).value, /<a href="\/htbw\/entire-home\/setup" data-nav data-guest-settings>Open Entire Home Setup<\/a>/);
  assert.match(overview, /<aside class="overview-side"[\s\S]*No activity to show for guests yet\./);
  const setup = renderGuestSetup().value;
  assert.match(setup, /Guest Configuration/);
  // Only the Framework sections' +/- buttons, which change no setting (DL-239).
  const settings = (markup) => markup.replace(/<button type="button" class="icon-button framework-toggle"[\s\S]*?<\/button>/g, "");
  assert.ok(!/<input|<select|<button/.test(settings(setup)), "nothing to set yet");
  assert.ok(!/<input|<select|<button/.test(settings(overview)));
});

test("only an administrator is offered Add Person, which opens a dialog", () => {
  assert.ok(!renderPeopleList(READY({ people: PEOPLE }), { isAdmin: false }).value.includes('data-action="add-person"'));
  const admin = renderPeopleList(READY({ people: PEOPLE }), { isAdmin: true }).value;
  assert.match(admin, /<button type="button" class="button accent" data-action="add-person" aria-label="Add a Person to Home Assistant">/);
  assert.ok(!admin.includes("<form"), "not an inline form");
});

test("loading and a failed load", () => {
  assert.match(renderPeopleList({ status: "loading", data: null, error: null }, { isAdmin: true }).value, /role="status">Loading…/);
  const failed = renderPeopleList({ status: "error", data: null, error: { kind: "connection" } }, { isAdmin: true }).value;
  assert.match(failed, /role="alert">The connection to Home Assistant was lost/);
  assert.match(failed, /data-action="reload-data"/);
});

test("Overview: Person Status and Identity & Evidence beside Activity & Evidence, nothing fabricated", () => {
  const view = renderPersonOverview(PERSON()).value;
  const at = (text) => view.indexOf(text);
  assert.ok(at('<div class="overview-main">') < at("Person Status"));
  assert.ok(at("Person Status") < at("Identity &amp; Evidence"));
  assert.ok(at("Identity &amp; Evidence") < at('<aside class="overview-side"'), "about two-thirds, then the Activity column");
  assert.match(view, /data-presence>Home</);
  assert.match(view, /Alex&#39;s phone/);
  assert.ok(!view.includes("BehavesWell Setup"), "not said to someone who may not know");
  assert.match(renderPersonOverview(PERSON({ set_up: true })).value, /data-set-up="true">BehavesWell Setup done/);
  assert.match(renderPersonOverview(PERSON({ set_up: false })).value, /data-set-up="false">No BehavesWell Setup Yet/);
  assert.match(view, /role="status">No activity to show for this Person yet\./);
  assert.match(renderPersonOverview(PERSON({ presence: "not_home" })).value, /data-presence>Away</);
  assert.match(renderPersonOverview(PERSON({ presence: "Work" })).value, /data-presence>Work</, "a zone by its name");
  assert.match(
    renderPersonOverview(PERSON({ presence: "unknown", device_trackers: [] })).value,
    /data-presence>Unknown<[\s\S]*Device trackers<\/span><\/dt><dd><span class="setup-value">None/,
  );
});

test("Voice Identity: the Person's own steps; anyone else, an administrator included, sees it is private", () => {
  const blocker = (b) => renderPersonOverview(PERSON({ voice_identity: { blocker: b } })).value;
  assert.match(blocker("consent_not_granted"), /data-voice-identity="consent_not_granted">Not enrolled\. Voice Enrollment starts with this Person&#39;s own consent/);
  assert.match(blocker("external_storage_not_configured"), /Connected Storage, where voice data is kept, is not set up/);
  assert.match(blocker("private"), /steps are shown only to them\./);
  assert.match(blocker(null), /data-voice-identity="ready">Everything Voice Enrollment needs is ready/);
  assert.match(blocker("something_new"), /could not be determined/);
  assert.equal(personName(PERSON()), "Alex");
  assert.equal(personName({ status: "loading", data: null, error: null }), null);
  assert.equal(personName({ status: "idle", data: null, error: null }, GUEST_ID), "Guest");
});

test("Setup: Voice Identity under Identity, then Home Assistant's Person under Foundation; no placeholders", () => {
  const view = renderPersonSetup(PERSON(), { isAdmin: false }).value;
  // DL-239: Framework sections, Concierge at the top to Foundation at the bottom.
  const order = ['data-framework-section="identity"', "Voice Identity", 'data-framework-section="foundation"', "Home Assistant Person"].map((t) => view.indexOf(t));
  assert.ok(order.every((i, n) => i > -1 && (n === 0 || i > order[n - 1])), "in that order");
  assert.match(view, /Name<\/span><\/dt><dd><span class="setup-value">Alex/);
  assert.match(view, /Picture<\/span><\/dt><dd><span class="setup-value">Set/);
  // A responsibility with nothing built has no section and no "later update" card (standard 14.6).
  assert.ok(!view.includes('data-framework-section="operational-trust"') && !view.includes('data-framework-section="continuity"'));
  assert.ok(!/arrives in a later update/.test(view));
  assert.ok(!view.includes("Sign-in"), "sign-in details are an administrator's");
  assert.ok(!view.includes("In Home Assistant") && !view.includes("/config/person"), "no standalone hand-off section");
});

test("Setup: an administrator sees the sign-in; the edit control follows Home Assistant's rule", () => {
  const account = { linked: true, found: true, username: "alex", administrator: true, local_only: false };
  const admin = renderPersonSetup(PERSON({ is_self: false, account }), { isAdmin: true }).value;
  assert.match(admin, /data-sign-in>Can sign in as alex, administrator\./);
  assert.match(admin, /data-action="edit-person" data-person-id="alex" data-mode="update">Edit</);
  assert.match(renderPersonSetup(PERSON({ account: { linked: false } }), { isAdmin: true }).value, /data-sign-in>Cannot sign in\./);
  assert.match(renderPersonSetup(PERSON({ account: { linked: true, found: false } }), { isAdmin: true }).value, /no longer exists/);
  // Yourself, not an administrator: your own name and picture.
  assert.match(renderPersonSetup(PERSON(), { isAdmin: false }).value, /data-mode="self">Edit your name and picture</);
  // Someone else, not an administrator: nothing to change.
  assert.ok(!renderPersonSetup(PERSON({ is_self: false }), { isAdmin: false }).value.includes("edit-person"));
  // A Person from Home Assistant's configuration files: no one changes it here.
  const yaml = renderPersonSetup(PERSON({ editable: false }), { isAdmin: true }).value;
  assert.ok(!yaml.includes("edit-person"));
  assert.match(yaml, /defined in Home Assistant&#39;s configuration files/);
});

test("the pencil beside the name: administrators, or the Person themself", () => {
  assert.equal(personEditMode(PERSON().data, true), "update");
  assert.equal(personEditMode(PERSON().data, false), "self");
  assert.equal(personEditMode(PERSON({ is_self: false }).data, false), null);
  assert.equal(personEditMode(PERSON({ editable: false }).data, true), null);
  assert.match(
    personEditAction(PERSON(), true).value,
    /class="icon-button edit-place edit-person" data-action="edit-person" data-person-id="alex" data-mode="update" aria-label="Edit Alex"/,
  );
  assert.equal(personEditAction(PERSON({ is_self: false }), false), "");
});

test("notices: a new Person, one whose sign-in was not created, and a saved Person", () => {
  const notice = (kind) => renderPersonOverview(PERSON(), { notice: { kind, key: "person:alex" } }).value;
  assert.match(notice("person-created"), /class="success" role="status">Alex was added to Home Assistant&#39;s People\./);
  assert.match(notice("person-created-no-sign-in"), /class="notice warning-box" role="status">Alex was added[\s\S]*sign-in was not created/);
  assert.match(notice("person-saved"), /Saved Alex\./);
  assert.ok(!renderPersonOverview(PERSON(), { notice: { kind: "person-created", key: "person:sam" } }).value.includes("was added"));
});

test("People routes: cards, a Person's Overview and Setup tabs, Guest, and a removed Person", () => {
  const list = renderMain(parseRoute("/people"), APP(true), { data: READY({ people: PEOPLE }) }).value;
  assert.match(list, /<h1 id="main-heading" tabindex="-1">People<\/h1>/);
  const page = renderMain(parseRoute("/people/alex"), APP(false), { data: PERSON() }).value;
  assert.match(page, /<h1 id="main-heading" tabindex="-1">Alex<\/h1>/);
  assert.match(page, /<nav class="perspectives subject-tabs" aria-label="Person views">/);
  assert.match(page, /<a href="\/htbw\/people\/alex\/overview" data-nav aria-current="page"><span>Overview<\/span>/);
  assert.match(page, /<a href="\/htbw\/people\/alex\/setup" data-nav ><span>Setup<\/span>/);
  assert.match(page, /<img class="person-avatar"/, "the Person's picture in the header");
  assert.match(page, /data-action="edit-person"[^>]*data-mode="self"/);
  const setup = renderMain(parseRoute("/people/alex/setup"), APP(false), { data: PERSON() }).value;
  assert.match(setup, /aria-current="page"><span>Setup/);
  assert.match(setup, /data-action="voice-enroll"/);
  // Earlier Identity links open the Overview.
  assert.match(renderMain(parseRoute("/people/alex/identity"), APP(false), { data: PERSON() }).value, /Person Status/);
  const guest = renderMain(parseRoute(`/people/${GUEST_ID}`), APP(true), { data: READY({ guest: true }) }).value;
  assert.match(guest, /<h1 id="main-heading" tabindex="-1">Guest<\/h1>/);
  assert.ok(!guest.includes("edit-person"), "Guest is not a native Person");
  assert.match(guest, /Guest Status/);
  const missing = renderMain(parseRoute("/people/gone"), APP(false), {
    data: { status: "error", data: null, error: { kind: "not_found" } },
  }).value;
  assert.match(missing, /This Person does not exist in Home Assistant\./);
  assert.match(missing, /href="\/htbw\/people" data-nav>Back to People/);
});

test("BW-REQ-2297: no Remove BehavesWell Setup action before the governed reset exists", () => {
  for (const isAdmin of [true, false]) {
    const pages = renderPersonSetup(PERSON(), { isAdmin }).value + renderPersonOverview(PERSON()).value;
    assert.ok(!/Remove BehavesWell Setup|Reset Setup|Reset BehavesWell Setup/.test(pages), "no reset control or placeholder");
    assert.ok(!/data-action="(remove|reset|delete)/.test(pages));
  }
});

// --- Voice Identity consent (WP-21, DL-56; Issue #225) ----------------------------------------
const CONSENT = (extra = {}) => ({
  state: "not_given",
  decided_at: null,
  deletion: null,
  actions: ["grant"],
  recordings: "delete",
  ...extra,
});
// ``blocker`` is why Voice Enrollment can't start; null means it can.
const OWN = (consent, blocker = null, allowed = true) =>
  PERSON({ voice_identity: { blocker: "consent_not_granted", consent, enrollment: { available: allowed && blocker === null, allowed, blocker } } });

test("one Voice Enrollment button starts enrolling; no separate consent choice is offered", () => {
  const view = renderPersonSetup(OWN(CONSENT()), { isAdmin: false }).value;
  assert.match(view, /data-voice-status="not_enrolled">Not enrolled\./);
  assert.match(view, /class="button accent" data-action="voice-enroll" data-person-id="alex">Voice Enrollment</);
  assert.ok(!view.includes("voice-consent"), "consent is given on the enrollment's first screen");
  const blocked = renderPersonSetup(OWN(CONSENT(), "app_update_needed"), { isAdmin: false }).value;
  assert.match(blocked, /data-action="voice-enroll" data-person-id="alex" disabled>Voice Enrollment</);
  assert.match(blocked, /data-voice-identity="app_update_needed">Not available yet: the Voice Evidence app needs an update/);
});

test("an enrolled Person has Delete in place of Voice Enrollment", () => {
  const view = renderPersonSetup(
    OWN(CONSENT({ state: "granted", decided_at: "2026-01-02T03:04:05+00:00", actions: ["withdraw"] }), "voiceprint_exists"),
    { isAdmin: false },
  ).value;
  assert.match(view, /data-voice-status="enrolled">Enrolled\./);
  assert.match(view, /data-consent="granted">You gave consent\./);
  assert.match(view, /class="button plain danger" data-action="voice-consent" data-decision="withdraw" data-person-id="alex">Delete</);
  assert.ok(!view.includes("voice-enroll"));
});

test("enrollment left part way says so, and offers both finishing and deleting", () => {
  const granted = CONSENT({ state: "granted", actions: ["withdraw"] });
  const view = renderPersonSetup(OWN(granted), { isAdmin: false }).value;
  assert.match(view, /data-voice-status="unfinished">Voice Enrollment was started but not finished\./);
  assert.match(view, /class="button accent" data-action="voice-enroll"/);
  assert.match(view, /data-decision="withdraw"/);
  // With the app unreachable nobody can say whether a voice profile exists.
  const away = renderPersonSetup(OWN(granted, "app_unreachable"), { isAdmin: false }).value;
  assert.match(away, /data-voice-status="unknown">Can&#39;t be checked right now\./);
  assert.match(away, /data-decision="withdraw"/, "consent can always be revoked");
  // Saved phrases (DL-264): how many, until when, and a button that carries on.
  const paused = OWN(granted);
  paused.data.voice_identity.progress = { resumable: true, saved: 4, expires_at: "2027-01-28T10:00:00+00:00" };
  const later = renderPersonSetup(paused, { isAdmin: false }).value;
  assert.match(later, /data-voice-status="unfinished">4 of 10 phrases recorded\./);
  assert.match(later, /data-voice-expires>If this isn&#39;t finished by [^<]*2027, the recordings are deleted and the consent ends\./);
  assert.match(later, /class="button accent" data-action="voice-enroll"[^>]*>Continue Voice Enrollment</);
});

test("DL-144: what an enrollment was recorded with, and by which caretaker", () => {
  const own = OWN(CONSENT({ state: "granted", actions: ["withdraw"] }), "voiceprint_exists");
  own.data.voice_identity.captured = [{ channel: "browser", microphone: "<Desk> mic", by_caretaker: false, caretaker: null, phrases: 10 }];
  const one = renderPersonSetup(own, { isAdmin: false }).value;
  assert.match(one, /Recorded with/);
  assert.match(one, /data-voice-capture>&lt;Desk&gt; mic</, "escaped, with no count when there is one");
  own.data.voice_identity.captured = [
    { channel: "browser", microphone: "Desk mic", by_caretaker: false, caretaker: null, phrases: 9 },
    { channel: "browser", microphone: null, by_caretaker: true, caretaker: "Dad", phrases: 1 },
    { channel: "browser", microphone: "Phone", by_caretaker: true, caretaker: null, phrases: 2 },
  ];
  const several = renderPersonSetup(own, { isAdmin: false }).value;
  assert.match(several, /Desk mic \(9 phrases\)</);
  assert.match(several, /name its microphone \(1 phrase\), with Dad as caretaker</);
  assert.match(several, /Phone \(2 phrases\), with a former Person as caretaker</);
});

test("DL-265: a consent with nothing left says it ended, and enrolling starts over", () => {
  const ended = CONSENT({ state: "withdrawn", actions: ["grant"], decided_at: "2027-01-28T10:00:00+00:00", decided_by: { acting: "not_enrolled", caretaker: null }, deletion: { status: "deleted", reason: null } });
  const view = renderPersonSetup(OWN(ended), { isAdmin: false }).value;
  assert.match(view, /data-consent="withdrawn">Ended\./);
  assert.match(view, /no voiceprint and no unfinished enrollment, so the consent ended\. Voice Enrollment asks for it again\. Recorded [^<]*2027\./);
  assert.match(view, /class="button accent" data-action="voice-enroll"[^>]*>Voice Enrollment</);
  assert.ok(!view.includes("data-deletion") && !view.includes("You withdrew") && !view.includes('data-decision="withdraw"'));
  // A deletion the app hasn't confirmed is still reported.
  ended.deletion.status = "failed";
  assert.match(renderPersonSetup(OWN(ended), { isAdmin: false }).value, /data-deletion="failed"/);
});

test("DL-264: a Minor whose caretaker stepped down stays enrolled, and may delete", () => {
  const left = OWN(CONSENT({ state: "granted", caretaker_required: true, actions: ["withdraw"] }), "caretaker_required", false);
  left.data.voice_identity.enrolled = true;
  const view = renderPersonSetup(left, { isAdmin: false }).value;
  assert.match(view, /data-voice-status="enrolled">Enrolled\./);
  assert.match(view, /data-decision="withdraw"/);
  assert.ok(!view.includes("voice-enroll"));
});

test("a caretaker who may only revoke consent is told why enrolling isn't available", () => {
  const consent = CONSENT({ state: "granted", delegated: true, actions: ["withdraw"] });
  const view = renderPersonSetup(OWN(consent, null, false), { isAdmin: false }).value;
  assert.match(view, /data-voice-identity="not_permitted">You don&#39;t have permission/);
  assert.match(view, /data-action="voice-enroll"[^>]* disabled/);
  assert.match(view, /data-decision="withdraw"/);
});

test("a deletion not yet confirmed is never shown as done, and can be tried again", () => {
  const failed = renderPersonSetup(
    OWN(CONSENT({ state: "withdrawn", deletion: { status: "failed", reason: "storage_error", trigger: "withdrawal" }, actions: ["retry_deletion"] }), "consent_not_granted"),
    { isAdmin: false },
  ).value;
  assert.match(failed, /class="notice warning-box" data-deletion="failed">Your voice data hasn&#39;t been deleted yet/);
  assert.match(failed, /data-action="voice-retry" data-person-id="alex">Try again/);
  assert.ok(!failed.includes("was deleted"));
  const done = renderPersonSetup(OWN(CONSENT({ state: "withdrawn", deletion: { status: "deleted" }, actions: ["grant"] })), { isAdmin: false }).value;
  assert.match(done, /data-deletion="deleted">Your voice data was deleted\./);
  const none = renderPersonSetup(OWN(CONSENT({ state: "withdrawn", deletion: { status: "not_required" }, actions: ["grant"] })), { isAdmin: false }).value;
  assert.match(none, /There was no voice data to delete/);
  const pending = renderPersonSetup(OWN(CONSENT({ deletion: null }), "deletion_pending"), { isAdmin: false }).value;
  assert.match(pending, /data-voice-identity="deletion_pending">Not available yet: removing this Person&#39;s voice data/);
});

test("unreadable consent is unknown and offers nothing; a choice in progress or refused says so", () => {
  const unknown = renderPersonSetup(OWN(CONSENT({ state: "unknown", actions: [] }), "consent_not_granted"), { isAdmin: false }).value;
  assert.match(unknown, /data-consent="unknown">Your consent can&#39;t be read right now/);
  assert.match(unknown, /class="button outlined" data-action="voice-enroll" data-person-id="alex" disabled/);
  assert.ok(!unknown.includes("voice-consent"));
  const busy = renderPersonSetup(OWN(CONSENT()), { isAdmin: false, voice: { personId: "alex", pending: true, error: null } }).value;
  assert.match(busy, /role="status" class="subject-meta">Saving…/);
  assert.match(busy, /data-action="voice-enroll" data-person-id="alex" disabled/);
  const refused = renderPersonSetup(OWN(CONSENT()), { isAdmin: false, voice: { personId: "alex", pending: false, error: "proxy_not_established" } }).value;
  assert.match(refused, /role="alert" data-consent-error>You can&#39;t make this choice for this Person now\./);
  const elsewhere = renderPersonSetup(OWN(CONSENT()), { isAdmin: false, voice: { personId: "sam", pending: true, error: null } }).value;
  assert.ok(!elsewhere.includes("Saving…"), "another Person's state is not shown here");
});

test("DL-254: consent given again after the backup says it is paused and the voice profile kept", () => {
  const paused = { state: "granted", confirm: true, paused: true, actions: ["confirm", "withdraw"] };
  const own = renderPersonSetup(OWN(CONSENT(paused)), { isAdmin: false }).value;
  assert.match(own, /data-consent-restored>A backup was restored\..*paused for you until you confirm\. Your voice profile hasn&#39;t been deleted/);
  const theirs = renderPersonSetup(OWN(CONSENT({ ...paused, delegated: true })), { isAdmin: false }).value;
  assert.match(theirs, /Their voice profile hasn&#39;t been deleted/);
});

test("DL-190: after a restored backup, consent for an existing voice profile is confirmed or deleted", () => {
  const restored = CONSENT({ state: "granted", confirm: true, actions: ["confirm", "withdraw"] });
  const view = renderPersonSetup(OWN(restored, "voiceprint_exists"), { isAdmin: false }).value;
  assert.match(view, /data-consent-restored>BehavesWell was restored from a backup\. Please confirm your consent/);
  assert.match(view, /data-action="voice-consent" data-decision="confirm" data-person-id="alex">Confirm consent/);
  assert.match(view, /data-decision="withdraw"/);
  // With no voice profile, going through enrollment is what confirms it.
  const none = renderPersonSetup(OWN(restored), { isAdmin: false }).value;
  assert.ok(!none.includes('data-decision="confirm"'));
  assert.match(none, /class="button accent" data-action="voice-enroll"/);
  const delegated = renderPersonSetup(OWN({ ...restored, delegated: true }, "voiceprint_exists"), { isAdmin: false }).value;
  assert.match(delegated, /data-consent-restored>BehavesWell was restored from a backup\. Please confirm consent for /);
});

test("DL-190: while a backup is being checked, the page says so and still offers Withdraw", () => {
  const view = renderPersonSetup(OWN(CONSENT({ state: "unknown", restore_check: true, actions: ["withdraw"] })), { isAdmin: false }).value;
  assert.match(view, /data-consent-restored>BehavesWell is checking a restored backup/);
  assert.match(view, /data-decision="withdraw"/);
  const again = renderPersonSetup(OWN(CONSENT({ state: "withdrawn", decided_at: "2026-01-02T03:04:05+00:00", decided_by: { acting: "restore_check" }, actions: ["grant"] })), { isAdmin: false }).value;
  assert.match(again, /A backup was restored\. Your withdrawal still stands/);
  assert.ok(!again.includes("data-consent-restored"));
});

test("BW-REQ-1215: without the Person's own consent data there is no consent block or button", () => {
  for (const blocker of ["private", "consent_not_granted"]) {
    const view = renderPersonSetup(PERSON({ voice_identity: { blocker } }), { isAdmin: true }).value;
    assert.ok(!view.includes("data-consent"));
    assert.ok(!view.includes("voice-consent"));
    assert.match(view, /data-action="voice-enroll" data-person-id="alex" disabled/, "seen, not available");
  }
  // On the Overview being enrolled says it (DL-273); consent is named only when it needs something.
  const overview = renderPersonOverview(OWN(CONSENT({ state: "granted", actions: ["withdraw"] }))).value;
  assert.ok(!overview.includes("onsent"));
  const restored = renderPersonOverview(OWN(CONSENT({ state: "granted", confirm: true, actions: ["confirm"] }))).value;
  assert.match(restored, /data-overview-consent>BehavesWell was restored from a backup\. Confirm your consent in Setup/);
  assert.ok(!overview.includes("voice-consent"), "decisions are made on Setup, not the Overview");
});
