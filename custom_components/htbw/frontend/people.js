// People (WP-20, CAP-020; Issue #267). Pure functions from state to escaped markup, so
// they are testable without a browser. People share the Places presentation (DL-227):
// a card grid, a selected subject with the Overview and Setup tabs, and the Activity &
// Evidence column, built from the same Places pieces.
//
// Home Assistant is authoritative for People (DL-31, DL-166 clause 5): the list and each
// Person page read Home Assistant's own Person live, by its native identifier, and
// BehavesWell Core keeps no copy. Add Person and the pencil beside a Person's name open
// the Person dialog (person-dialog.js), which writes only through Home Assistant's own
// commands; Home Assistant decides who may use them (DL-227). The controls are shown
// only to whoever Home Assistant lets use them, and hiding them is never the protection.
//
// Guest is a household setting, never a Person (DL-33): it has a card and a page of its
// own, creates nothing in Home Assistant, and shows only what later updates will add.

import { mdiIcon } from "./combobox.js";
import { activityColumn } from "./activity.js";
import { conciergeCard, conciergeOverview } from "./concierge.js";
import { connectionsCard } from "./connections.js";
import { followingCard } from "./follow-me.js";
import { frameworkSections } from "./framework-section.js";
import { securityLevelsCard } from "./security-levels.js";
import { subjectIcon } from "./glyphs.js";
import { roomPresenceCard } from "./room-presence.js";
import { assistPinCard } from "./assist-pin.js";
import { playlistCard, playlistOverview } from "./my-playlist.js";
import { trackerEvidenceCard } from "./tracker-evidence.js";
import { html } from "./html.js";
import { setupOverviewCard } from "./overview.js";
import { loading, overviewCard, retryBlock, safePicture, setupLink, statusRow } from "./places.js";
import { HOME_SETUP, buildPath } from "./routes.js";
import { STRINGS } from "./strings.js";

const P = STRINGS.people;

// The Guest page's subject id: "~" never appears in a Home Assistant Person id.
export const GUEST_ID = "~guest";

export function personPath(personId) {
  return buildPath({ destination: "people", subjectId: personId });
}

export function isGuest(subjectId) {
  return subjectId === GUEST_ID;
}

// Who may change a Person in Home Assistant: an administrator, or the Person themself
// (their own name and picture). A Person from Home Assistant's YAML can't be changed.
export function personEditMode(person, isAdmin) {
  if (!person || !person.editable) {
    return null;
  }
  if (isAdmin) {
    return "update";
  }
  return person.is_self ? "self" : null;
}

function media(person, size) {
  const picture = safePicture(person?.picture);
  if (picture) {
    return { picture, markup: html`<img src="${picture}" alt="" loading="lazy">` };
  }
  return { picture: null, markup: subjectIcon("people", size) };
}

function status(text, kind = "") {
  return html`<span class="status${kind ? ` ${kind}` : ""}">${text}</span>`;
}

// Whether anything is set up for the Person. The backend says so only to administrators; nobody
// else is told anything about it.
function setUpStatus(person) {
  return person.set_up === undefined ? "" : person.set_up ? status(P.card.setUp, "configured") : status(P.card.notSetUp);
}

// A Person card: picture or the People icon, the name, and what is and isn't set up yet.
// Whether a Person can sign in is shown only to administrators, as Home Assistant does.
function personCard(person) {
  const { picture, markup } = media(person, 40);
  const trackers = person.device_trackers
    ? status(P.card.trackers(person.device_trackers), "configured")
    : status(P.card.noTracker);
  const signIn =
    person.can_sign_in === undefined
      ? ""
      : status(person.can_sign_in ? P.card.canSignIn : P.card.cannotSignIn, person.can_sign_in ? "configured" : "");
  return html`<li class="person"><a class="place-card" href="${personPath(person.person_id)}" data-nav>
<span class="card-media${picture ? " has-picture" : ""}">${markup}</span>
<span class="card-body"><span class="subject-name">${person.name}</span>${person.is_self ? html`<span class="subject-meta">${P.you}</span>` : ""}${setUpStatus(person)}${trackers}${signIn}${person.editable ? "" : status(P.card.configured)}</span>
</a></li>`;
}

// Guest's card is drawn apart from the People: dashed, and named a household setting.
function guestCard() {
  return html`<li class="guest"><a class="place-card guest-card" href="${personPath(GUEST_ID)}" data-nav>
<span class="card-media">${subjectIcon("people", 40)}</span>
<span class="card-body"><span class="subject-name">${P.guest.name}</span><span class="subject-meta">${P.guest.cardMeta}</span></span>
</a></li>`;
}

function toolbar() {
  return html`<div class="toolbar" role="toolbar" aria-label="${P.toolbar}"><button type="button" class="button accent" data-action="add-person" aria-label="${P.addPersonLabel}">${mdiIcon("plus", 18)}<span>${P.addPerson}</span></button></div>`;
}

// The People list: a card for every Home Assistant Person, then the household's Guest.
// Only an administrator sees Add Person; Home Assistant enforces it.
export function renderPeopleList(state, { isAdmin }) {
  const ready = state.status === "ready";
  const heading = html`${subjectIcon("people", 32)}<h1 id="main-heading" tabindex="-1">${STRINGS.destinations.people}</h1>`;
  const title = html`<div class="title-row">${heading}${isAdmin && ready ? toolbar() : ""}</div>
<p>${P.intro}</p>`;
  if (state.status === "error") {
    return html`${title}${retryBlock(state)}`;
  }
  if (!ready) {
    return html`${title}${loading()}`;
  }
  const people = state.data.people ?? [];
  const empty = people.length
    ? ""
    : html`<p class="notice">${P.empty}${isAdmin ? html` ${P.emptyAdmin}` : ""}</p>`;
  return html`${title}${empty}
<ul class="place-grid people-grid">${people.map((person) => personCard(person))}${guestCard()}</ul>`;
}

// The subject name for breadcrumbs and the title, once the Person has loaded.
export function personName(state, subjectId = null) {
  if (isGuest(subjectId)) {
    return P.guest.name;
  }
  return state.status === "ready" && state.data ? state.data.name : null;
}

// The pencil beside a Person's name, for whoever Home Assistant lets change it.
export function personEditAction(state, isAdmin) {
  const person = state?.status === "ready" ? state.data : null;
  const mode = personEditMode(person, isAdmin);
  if (!mode) {
    return "";
  }
  const label = P.editPersonLabel(person.name);
  return html`<button type="button" class="icon-button edit-place edit-person" data-action="edit-person" data-person-id="${person.person_id}" data-mode="${mode}" aria-label="${label}" title="${label}">${mdiIcon("pencil", 20)}</button>`;
}

// The selected Person header's picture, when Home Assistant has one; "" keeps the icon.
export function personHeaderIcon(state) {
  const person = state?.status === "ready" ? state.data : null;
  const picture = safePicture(person?.picture);
  return picture ? html`<img class="person-avatar" src="${picture}" alt="" width="32" height="32">` : "";
}

function voiceIdentityText(blocker) {
  if (blocker === null || blocker === undefined) {
    return P.voiceIdentity.ready;
  }
  return P.voiceIdentity.blockers[blocker] ?? P.voiceIdentity.blockers.unknown;
}

function presenceText(presence) {
  if (typeof presence !== "string" || !presence) {
    return P.presence.unknown;
  }
  // Home Assistant's own states, else the name of the zone the Person is in.
  return P.presence[presence] ?? presence;
}

function trackerNames(person) {
  const trackers = person.device_trackers ?? [];
  return trackers.length ? trackers.map((t) => t.name || t.entity_id).join(", ") : null;
}

function notReady(state) {
  if (state.status === "error") {
    if (state.error && state.error.kind === "not_found") {
      return html`<p class="notice">${P.personGone}</p>
<p><a href="${buildPath({ destination: "people" })}" data-nav>${P.backToPeople}</a></p>`;
    }
    return retryBlock(state);
  }
  return state.status === "ready" ? null : loading();
}

// Ended by BehavesWell: no voiceprint and no unfinished enrollment was left (DL-265).
const endedUnused = (consent) => consent.state === "withdrawn" && consent.decided_by?.acting === "not_enrolled";

function consentStateText(consent) {
  const C = P.voiceIdentity.consent;
  const states = consent.delegated ? C.delegated.states : C.states;
  if (endedUnused(consent)) {
    return C.ended;
  }
  return states[consent.state] ?? C.states.unknown;
}

// When, and by whom if a caretaker recorded it (DL-232): a caretaker's choice is never
// shown as the Person's own.
function decidedAtText(consent) {
  const C = P.voiceIdentity.consent;
  const when = consent.decided_at ? new Date(consent.decided_at) : null;
  const date = when && !Number.isNaN(when.getTime()) ? when.toLocaleDateString(undefined, { dateStyle: "medium" }) : "";
  const by = consent.decided_by;
  if (by && by.acting === "caretaker") {
    return C.decidedByCaretaker(by.name ?? null, date);
  }
  if (by && by.acting === "administrator") {
    return C.decidedByAdministrator(date);
  }
  if (by && by.acting === "restore_check") {
    return (consent.delegated ? C.delegated : C).decidedByRestoreCheck(date);
  }
  if (endedUnused(consent)) {
    return C.endedUnused(date);
  }
  return date ? C.decidedAt(date) : "";
}

// Where a Person's Voice Enrollment stands (DL-263). Only the Person and their current
// caretaker get ``enrollment`` and ``consent``; anyone else sees why it isn't theirs.
const isEnrolled = (identity) => identity.enrolled === true || identity.enrollment?.blocker === "voiceprint_exists";

function voiceStatus(identity) {
  const { enrollment, consent } = identity;
  // Enrolled whoever may enroll them: a Minor's caretaker may have stepped down (DL-264).
  if (consent && isEnrolled(identity)) {
    return "enrolled";
  }
  if (!enrollment?.allowed || !consent) {
    return null;
  }
  if (consent.state !== "granted" && !consent.confirm) {
    return "not_enrolled";
  }
  // Consent stands. Only an app that can answer says whether a voice profile exists.
  return enrollment.available ? "unfinished" : "unknown";
}

// Phrases an unfinished enrollment has saved with the app (DL-264).
function savedPhrases(identity) {
  return isEnrolled(identity) ? 0 : (identity.progress?.saved ?? 0);
}

function profileText(identity, status) {
  const saved = savedPhrases(identity);
  return saved ? P.voiceIdentity.savedPhrases(saved) : P.voiceIdentity.status[status];
}

function voiceBlocker(identity) {
  const { enrollment } = identity;
  if (enrollment && !enrollment.allowed && !enrollment.blocker) {
    return "not_permitted"; // a caretaker who may only withdraw consent
  }
  return (enrollment ? enrollment.blocker : identity.blocker) ?? null;
}

// The Voice Enrollment card (WP-21, WP-22, DL-263): one button that starts enrolling, or,
// once consent stands, Delete, which deletes the voiceprint and revokes the consent. Consent
// is only ever in the Person's own data, or in a currently authorized caretaker's, marked
// delegated (DL-187, DL-232), so an administrator sees the button but can't use it. A
// deletion is never shown as done until the app confirms it.
// Whether everyday requests may join the voiceprint (DL-297): only for somebody enrolled, with
// the card's own Save. ``state``: { draft, pending, error, saved } for this Person's page.
function voiceLearning(person, delegated, state) {
  const view = person.voice_identity?.learning;
  if (!view) {
    return "";
  }
  const T = P.voiceIdentity.learning;
  const { draft = view.on, pending = false, error = null, saved = false } = state ?? {};
  const words = delegated ? T.delegated : T.self;
  const outcome = error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-learning-error>${T.errors[error] ?? T.errors.unknown}</p>`
    : pending
      ? html`<p class="subject-meta" role="status">${T.working}</p>`
      : saved
        ? html`<p class="success" role="status" tabindex="-1" data-learning-saved>${T.saved}</p>`
        : "";
  const idle = pending || draft === view.on ? html` disabled` : "";
  const actions = view.can_change
    ? html`<p class="care-actions"><button type="button" class="button accent" data-action="learning-save"${idle}>${T.save}</button> <button type="button" class="button plain" data-action="learning-cancel" aria-label="${T.cancelLabel}"${idle}>${T.cancel}</button></p>`
    : html`<p class="subject-meta" data-learning-caretaker>${T.caretaker}</p>`;
  return html`<div data-voice-learning><h4 class="care-heading" id="voice-learning-title" tabindex="-1">${T.title}</h4><label class="care-permission" for="voice-learning"><input type="checkbox" id="voice-learning" data-voice-learn aria-describedby="voice-learning-help"${draft ? html` checked` : ""}${pending || !view.can_change ? html` disabled` : ""}> ${words.allow(person.name)}</label><div id="voice-learning-help" class="subject-meta"><p>${words.when(person.name)}</p><p>${T.kept}</p></div>${outcome}${actions}</div>`;
}

function voiceIdentityCard(person, id, voice = null, learning = null) {
  const identity = person.voice_identity ?? {};
  const { consent = null, enrollment = null } = identity;
  const T = P.voiceIdentity;
  const C = T.consent;
  const blocker = voiceBlocker(identity);
  const status = voiceStatus(identity);
  const busy = Boolean(voice && voice.pending);
  const delegated = Boolean(consent && consent.delegated);
  const forName = delegated ? html` data-for-name="${person.name}"` : "";
  const actions = consent ? consent.actions : [];
  const button = (label, cls, action, decision = null, disabled = false) =>
    html`<button type="button" class="button ${cls}" data-action="${action}"${decision ? html` data-decision="${decision}"` : ""} data-person-id="${person.person_id}"${forName}${busy || disabled ? html` disabled` : ""}>${label}</button>`;
  const buttons = [];
  const saved = savedPhrases(identity);
  if (status !== "enrolled") {
    const available = Boolean(enrollment && enrollment.available);
    buttons.push(button(saved ? T.resume : T.enroll, available ? "accent" : "outlined", "voice-enroll", null, !available));
  }
  // A voice profile whose consent a restore left unconfirmed: enrolling can't confirm it.
  const unconfirmed = actions.includes("confirm") ? "confirm" : actions.includes("grant") ? "grant" : null;
  if (status === "enrolled" && unconfirmed) {
    buttons.push(button(C.confirmAgain, "accent", "voice-consent", unconfirmed));
  }
  // The accuracy test (DL-270): only for someone enrolled, by whoever may enroll them.
  const accuracy = status === "enrolled" ? (identity.accuracy ?? null) : null;
  if (accuracy) {
    buttons.push(button(T.test, "outlined", "voice-test", null, !accuracy.available));
  }
  if (actions.includes("withdraw")) {
    buttons.push(button(T.delete, "plain danger", "voice-consent", "withdraw"));
  }
  if (actions.includes("retry_deletion")) {
    buttons.push(button(C.retry, "outlined", "voice-retry"));
  }
  const parts = [];
  if (consent) {
    const decided = decidedAtText(consent);
    const until = saved ? html`<p class="role-status subject-meta" data-voice-expires>${T.savedUntil(dateText(identity.progress.expires_at))}</p>` : "";
    const profile = status || saved ? statusRow(T.profile, html`<span class="setup-value" data-voice-status="${status ?? "unfinished"}">${profileText(identity, status ?? "unfinished")}</span>${until}`) : "";
    const captured = status === "enrolled" || saved ? (identity.captured ?? []) : [];
    const recordedWith = captured.length ? statusRow(T.recordedWith, html`${captured.map((c) => html`<span class="setup-value" data-voice-capture>${T.capture(c, captured.length > 1)}</span>`)}`) : "";
    parts.push(html`<dl class="setup-rows">${profile}${recordedWith}${statusRow(delegated ? C.delegated.label(person.name) : C.label, html`<span class="setup-value" data-consent="${consent.state}">${consentStateText(consent)}</span>${decided ? html`<p class="role-status subject-meta">${decided}</p>` : ""}`)}</dl>`);
    const deletion = consent.deletion && consent.deletion.status ? C.deletion[consent.deletion.status] : null;
    // Nothing was left to delete, so there's nothing to report once that is confirmed.
    if (deletion && !(endedUnused(consent) && ["deleted", "not_required"].includes(consent.deletion.status))) {
      parts.push(html`<p class="${consent.deletion.status === "failed" ? "notice warning-box" : "subject-meta"}" data-deletion="${consent.deletion.status}">${deletion}</p>`);
    }
    if (consent.caretaker_required) {
      parts.push(html`<p class="notice" data-consent-caretaker>${C.caretakerRequired}</p>`);
    }
    // After a restored backup (DL-190): why it must be confirmed, or that it's being checked.
    const ask = consent.paused ? "confirmPaused" : "confirmNeeded";
    const restored = consent.restore_check ? C.restoreCheck : consent.confirm ? (delegated ? C.delegated[ask](person.name) : C[ask]) : null;
    if (restored) {
      parts.push(html`<p class="notice" data-consent-restored>${restored}</p>`);
    }
  }
  const said = status === "enrolled" || (consent && consent.caretaker_required && blocker === "caretaker_required");
  if (blocker && !said) {
    parts.push(html`<p class="notice" data-voice-identity="${blocker}">${voiceIdentityText(blocker)}</p>`);
  }
  const untested = accuracy && T.testBlockers[accuracy.blocker];
  if (untested) {
    parts.push(html`<p class="subject-meta" data-voice-test="${accuracy.blocker}">${untested}</p>`);
  }
  if (voice && voice.error) {
    parts.push(html`<p class="notice warning-box" role="alert" data-consent-error>${C.errors[voice.error] ?? C.errors.unknown}</p>`);
  }
  if (busy) {
    parts.push(html`<p role="status" class="subject-meta">${C.working}</p>`);
  }
  return overviewCard(id, T.title, T.intro, html`${parts}<p class="consent-actions">${buttons}</p>${voiceLearning(person, delegated, learning)}`);
}

// People by name, each a link to their page.
function peopleLinks(people) {
  return html`<ul class="references plain" data-care-people>${people.map((c) => html`<li>${c.name ? html`<a href="${personPath(c.person_id)}" data-nav>${c.name}</a>` : P.care.inactive.person_missing}</li>`)}</ul>`;
}

// An Asset somebody looks after, by its name; null for anything else (DL-322).
function assetLink(c) {
  return c.kind === "asset" && c.name ? html`<a href="${buildPath({ destination: "assets", subjectId: c.person_id })}" data-nav data-care-asset>${c.name}</a>` : null;
}

// Care and responsibility on the Overview (DL-273): the Role, Minor, who looks after them and
// whom they look after, by name.
function careOverview(care, link) {
  const K = P.care;
  const caretakers = care.caretakers.filter((c) => c.status === "active");
  const caredFor = care.caretaker_of.filter((c) => c.status === "active");
  const people = caredFor.filter((c) => c.kind === "person" || !c.kind);
  const others = caredFor.filter((c) => c.kind && c.kind !== "person");
  const rows = [
    statusRow(K.role, html`<span class="setup-value" data-care-role>${roleName(care.setup.household_role, care.roles)}</span>`),
    care.setup.minor ? statusRow(K.minor, html`<span class="setup-value" data-care-minor>${K.yes}</span>`) : "",
    caretakers.length ? statusRow(K.caretaker, peopleLinks(caretakers)) : "",
    people.length || others.length
      ? statusRow(K.caretakerOf, html`${people.length ? peopleLinks(people) : ""}${others.map((c) => html`<span class="setup-value">${assetLink(c) ?? K.kinds[c.kind]}</span>`)}`)
      : "",
  ];
  return overviewCard("person-care-overview-title", K.title, "", html`<dl class="setup-rows" data-care-overview>${rows}</dl>`, link);
}

function dateText(value) {
  const when = value ? new Date(value) : null;
  return when && !Number.isNaN(when.getTime()) ? when.toLocaleDateString(undefined, { dateStyle: "medium" }) : "";
}

// What an administrator is changing on the Care and responsibility card (DL-233 to DL-235),
// kept by the panel until saved: the Role and Minor choices, which People are ticked as
// caretakers, and consent responsibility given to a caretaker assigned before DL-235.
// Nothing here is saved; the panel saves it through the backend, which checks every part.
export function emptyCareDraft() {
  return { setup: {}, selected: {}, rows: {} };
}

// The role a Person with none saved holds: Guest (DL-237).
const DEFAULT_ROLE = "guest";

// A role's name: the household's own, else a seeded role's default name (DL-235). No role
// saved means the Guest role (DL-237).
export function roleName(roleId, roles) {
  const K = P.care;
  const id = roleId || DEFAULT_ROLE;
  const role = (roles ?? []).find((r) => r.role_id === id);
  return (role && role.name) || K.roles[id] || id;
}

function defaultRole(care) {
  return (care && care.default_role) || DEFAULT_ROLE;
}

function sameOperations(a, b) {
  return a.length === b.length && a.every((op) => b.includes(op));
}

function activeCaretakers(care) {
  return (care?.caretakers ?? []).filter((c) => c.status === "active");
}

// The Role, Minor and earlier-mark values shown: the unsaved choice, else what is saved.
export function draftSetup(setup, draft) {
  const chosen = draft && draft.setup ? draft.setup : {};
  return {
    household_role: "household_role" in chosen ? chosen.household_role : setup.household_role ?? null,
    minor: "minor" in chosen ? chosen.minor : Boolean(setup.minor),
    requires_caretaker: "requires_caretaker" in chosen ? chosen.requires_caretaker : Boolean(setup.requires_caretaker),
  };
}

// The Person Setup fields whose choice differs from what is saved.
export function setupChanges(care, draft) {
  const saved = draftSetup(care.setup, null);
  const shown = draftSetup(care.setup, draft);
  const changes = {};
  for (const field of ["minor", "requires_caretaker"]) {
    if (shown[field] !== saved[field]) {
      changes[field] = shown[field];
    }
  }
  // No role saved is the Guest role (DL-237): choosing Guest then changes nothing.
  const fallback = defaultRole(care);
  if ((shown.household_role ?? fallback) !== (saved.household_role ?? fallback)) {
    changes.household_role = shown.household_role;
  }
  return changes;
}

// Whether a Person is ticked as a caretaker: the unsaved choice, else whether they are one.
export function isSelected(care, draft, personId) {
  const chosen = draft && draft.selected ? draft.selected[personId] : undefined;
  return chosen ?? activeCaretakers(care).some((c) => c.person_id === personId);
}

// The operations shown for one caretaker: the unsaved choice if there is one, else the grant.
export function draftOperations(caretaker, draft) {
  const chosen = draft && draft.rows ? draft.rows[caretaker.relationship_id] : undefined;
  return chosen ?? caretaker.operations ?? [];
}

// Which parts of the card hold unsaved input, in the order they are saved: "setup" (Role,
// Minor or clearing the earlier mark), "remove:<relationship>" for a caretaker unticked,
// "add:<person>" for a Person newly ticked, and "row:<relationship>" for a caretaker given
// consent responsibility they didn't hold.
export function careDirty(care, draft) {
  if (!care || !care.available || !draft) {
    return [];
  }
  const dirty = [];
  if (Object.keys(setupChanges(care, draft)).length) {
    dirty.push("setup");
  }
  const active = activeCaretakers(care);
  for (const caretaker of active) {
    if (!isSelected(care, draft, caretaker.person_id)) {
      dirty.push(`remove:${caretaker.relationship_id}`);
    }
  }
  for (const candidate of care.candidates ?? []) {
    if (!active.some((c) => c.person_id === candidate.person_id) && isSelected(care, draft, candidate.person_id)) {
      dirty.push(`add:${candidate.person_id}`);
    }
  }
  for (const caretaker of active) {
    const chosen = draft.rows ? draft.rows[caretaker.relationship_id] : undefined;
    if (isSelected(care, draft, caretaker.person_id) && chosen && !sameOperations(chosen, caretaker.operations ?? [])) {
      dirty.push(`row:${caretaker.relationship_id}`);
    }
  }
  return dirty;
}

function operationsText(operations) {
  const K = P.care;
  return operations.length ? operations.map((op) => K.operations[op] ?? op).join(", ") : K.noPermissions;
}

function caretakerStanding(caretaker, care) {
  const K = P.care;
  if (caretaker.standing) {
    return caretaker.scopes.map((scope) => K.scope[scope] ?? scope).join(", ");
  }
  return K.inactive[caretaker.inactive_reason] ?? K.inactive.person_missing;
}

// Role: one dropdown of the household's roles from Entire Home > Setup (DL-235), never a list of
// its own. A Person with no role saved shows the Guest role, by the household's name for it
// (DL-237). A saved value the backend no longer offers is still shown, so it is not lost.
function roleControl(person, care, shown, busy) {
  const K = P.care;
  const values = (care.roles ?? []).map((r) => r.role_id);
  const current = shown.household_role ?? defaultRole(care);
  if (!values.includes(current)) {
    values.push(current);
  }
  const options = values.map(
    (value) => html`<option value="${value}"${current === value ? html` selected` : ""}>${roleName(value, care.roles)}</option>`,
  );
  return html`<select id="care-role" class="care-select" data-care-role-select data-person-id="${person.person_id}" aria-label="${K.role}"${busy ? html` disabled` : ""}>${options}</select>`;
}

// Minor: Yes or No radio buttons showing the current choice (DL-234).
function minorControl(person, shown, busy) {
  const K = P.care;
  const radio = (value, label) =>
    html`<label class="care-permission" for="care-minor-${value}"><input type="radio" id="care-minor-${value}" name="care-minor" value="${value}" data-care-minor data-person-id="${person.person_id}"${shown.minor === (value === "yes") ? html` checked` : ""}${busy ? html` disabled` : ""}> ${label}</label>`;
  return html`<fieldset class="care-radios" aria-label="${K.minor}">${radio("yes", K.yes)}${radio("no", K.no)}</fieldset>`;
}

// Caretaker: one multi-select of People (DL-234). Every current caretaker is listed, and
// every other Person who may be chosen: another Person whose role is eligible as caretaker
// (Entire Home > Setup, DL-237) and who isn't a minor. Choosing a Person makes them responsible for this Person's Voice Identity consent
// when saved, with no separate permission step (DL-235). A caretaker assigned before that
// can be given it here. Unticking a caretaker removes them when saved, after asking.
function caretakerControl(person, care, draft, { busy, readable }) {
  const K = P.care;
  const active = activeCaretakers(care);
  const choices = [
    ...active.map((c) => ({ person_id: c.person_id, name: c.name ?? K.inactive.person_missing, current: c })),
    ...(care.candidates ?? [])
      .filter((c) => !active.some((a) => a.person_id === c.person_id))
      .map((c) => ({ person_id: c.person_id, name: c.name, current: null })),
  ];
  if (!choices.length) {
    return html`<p class="subject-meta" data-care-no-candidates>${K.noCandidates}</p>`;
  }
  const items = choices.map((choice) => {
    const selected = isSelected(care, draft, choice.person_id);
    const id = `care-select-${choice.person_id}`;
    const c = choice.current;
    let meta = "";
    let permissions = "";
    if (c && !c.standing) {
      meta = caretakerStanding(c, care);
    } else if (c && selected && !readable) {
      meta = K.permissionsUnavailable;
    } else if (c && c.consent_responsibility) {
      meta = K.canAct;
    } else if (c && selected && draft.rows && draft.rows[c.relationship_id]) {
      meta = K.responsibilityPending;
    } else if (c) {
      meta = K.cannotAct;
      if (selected) {
        permissions = html` <button type="button" class="button outlined" data-action="care-grant" data-relationship-id="${c.relationship_id}" data-person-id="${person.person_id}" aria-label="${K.giveLabel(choice.name)}"${busy ? html` disabled` : ""}>${K.giveResponsibility}</button>`;
      }
    } else if (selected) {
      meta = K.newSelection;
    }
    const data = c
      ? html` data-caretaker="${c.person_id}" data-standing="${String(c.standing)}" data-authority="${c.delegated_authority}"`
      : html` data-candidate="${choice.person_id}"`;
    return html`<li${data}><label class="care-permission" for="${id}"><input type="checkbox" id="${id}" data-care-select="${choice.person_id}" data-person-id="${person.person_id}"${selected ? html` checked` : ""}${busy ? html` disabled` : ""}> <span class="setup-value">${choice.name}</span></label>${meta ? html` <span class="subject-meta">${meta}</span>` : ""}${permissions}</li>`;
  });
  return html`<fieldset class="care-choices"><legend class="visually-hidden">${K.caretakerChoices(person.name)}</legend><ul class="care-list">${items}</ul></fieldset>`;
}

// A caretaker as the Person sees their own care: read only, with what they may do.
function caretakerReadOnly(c, readable, care) {
  const K = P.care;
  const name = c.name ?? K.inactive.person_missing;
  const meta = c.standing ? (c.delegated_authority === "established" ? K.canAct : K.cannotAct) : caretakerStanding(c, care);
  return html`<li data-caretaker="${c.person_id}" data-standing="${String(c.standing)}" data-authority="${c.delegated_authority}"><span class="setup-value">${name}</span> <span class="subject-meta">${meta}</span><p class="subject-meta" data-care-operations="${(c.operations ?? []).join(" ")}">${readable ? operationsText(c.operations ?? []) : K.permissionsUnavailable}</p></li>`;
}

// Care and responsibility (WP-21, DL-231 to DL-235): three direct controls, Role, Minor and
// Caretaker, and one Save. An administrator chooses the Role from the household's roles and
// answers Minor Yes or No; whoever may change the page (DL-262) ticks the People who are this Person's caretakers, each then
// responsible for the Person's consent; the card holds those choices as unsaved input
// (Unsaved Changes Protection, DL-223) until Save. Having a caretaker is what says the Person has
// one: there is no separate Needs a caretaker step. Whoever may only see it sees it read only;
// nobody else sees it. A caretaker can act only with standing and a permission (DL-57).
function careCard(person, isAdmin, canChange, careState) {
  const K = P.care;
  const care = person.care;
  if (!care) {
    return "";
  }
  const intro = person.is_self && !isAdmin ? K.ownIntro : K.intro;
  if (!care.available) {
    return overviewCard("person-care-title", K.title, intro, html`<p class="notice">${K.unavailable}</p>`);
  }
  const busy = Boolean(careState && careState.pending);
  const draft = careState && careState.draft ? careState.draft : emptyCareDraft();
  const shown = draftSetup(care.setup, isAdmin ? draft : null);
  const readable = care.grants_available !== false;
  const active = activeCaretakers(care);
  const earlier = care.caretakers.filter((c) => c.status !== "active");
  // The Role and Minor are an administrator's alone (DL-262).
  const rows = isAdmin
    ? [statusRow(K.role, roleControl(person, care, shown, busy)), statusRow(K.minor, minorControl(person, shown, busy))]
    : [
        statusRow(K.role, html`<span class="setup-value" data-care-role>${roleName(shown.household_role, care.roles)}</span>`),
        statusRow(K.minor, html`<span class="setup-value" data-care-minor="${String(shown.minor)}">${shown.minor ? K.yes : K.no}</span>`),
      ];
  const readOnly = () =>
    active.length ? html`<ul class="care-list">${active.map((c) => caretakerReadOnly(c, readable, care))}</ul>` : html`<span class="subject-meta">${K.noCaretakers}</span>`;
  rows.push(statusRow(K.caretaker, canChange ? caretakerControl(person, care, draft, { busy, readable }) : readOnly()));
  const legacy =
    care.setup.requires_caretaker
      ? html`<p class="notice" data-care-legacy>${K.legacyMark}</p>${isAdmin ? html`<p><label class="care-permission" for="care-clear-mark"><input type="checkbox" id="care-clear-mark" data-care-clear-mark data-person-id="${person.person_id}"${shown.requires_caretaker ? "" : html` checked`}${busy ? html` disabled` : ""}> ${K.clearMark}</label></p>` : ""}`
      : "";
  const effective = active.some((c) => c.delegated_authority === "established");
  const gap = care.setup.caretaker_required && !effective ? html`<p class="notice warning-box" data-care-gap>${K.lostAll}</p>` : "";
  const dirty = canChange ? careDirty(care, draft) : [];
  const own = person.is_self && !isAdmin;
  // With a caretaker the page is theirs to look after; a Minor alone only can't choose one (DL-264).
  const managed = own && !canChange ? html`<p class="notice" data-care-managed>${care.can_change ? K.minorAlone : K.managed}</p>` : "";
  const first = own && canChange && !active.length ? html`<p class="notice" data-care-first>${K.choosingFirst}</p>` : "";
  const guidance = canChange
    ? html`${first}<p class="subject-meta" data-care-assignment>${K.assignmentNote}</p>`
    : "";
  const save = canChange
    ? html`<p class="care-actions"><button type="button" class="${dirty.length ? "button accent" : "button outlined"}" data-action="care-save" data-person-id="${person.person_id}" aria-label="${K.saveLabel(person.name)}"${busy || !dirty.length ? html` disabled` : ""}>${K.save}</button></p>`
    : "";
  const history = earlier.length
    ? html`<h3 class="care-heading">${K.earlier}</h3><ul class="care-list">${earlier.map((c) => html`<li data-caretaker-earlier="${c.person_id}"><span class="setup-value">${c.name ?? K.inactive.person_missing}</span> <span class="subject-meta">${K.revokedOn(dateText(c.revoked_at))}</span></li>`)}</ul>`
    : "";
  const caretakerOf = care.caretaker_of.length
    ? html`<h3 class="care-heading">${K.caretakerOf}</h3><ul class="care-list">${care.caretaker_of.map((c) => html`<li data-caretaker-of="${c.person_id}" data-kind="${c.kind ?? "person"}"><span class="setup-value">${assetLink(c) ?? K.kinds[c.kind] ?? c.name ?? K.inactive.person_missing}</span> <span class="subject-meta">${caretakerStanding(c, care)}</span>${c.kind === "person" || !c.kind ? html` <span class="subject-meta" data-care-operations="${(c.operations ?? []).join(" ")}">${readable ? operationsText(c.operations ?? []) : K.permissionsUnavailable}</span>` : ""}</li>`)}</ul>`
    : "";
  const error = careState && careState.error ? html`<p class="notice warning-box" role="alert" data-care-error>${K.errors[careState.error] ?? K.errors.unknown}</p>` : "";
  return overviewCard(
    "person-care-title",
    K.title,
    intro,
    html`<dl class="setup-rows">${rows}</dl>${managed}${legacy}${gap}${guidance}${error}${busy ? html`<p role="status" class="subject-meta">${K.working}</p>` : ""}${save}${history}${caretakerOf}`,
  );
}

const NOTICES = Object.freeze({
  "person-created": (name) => P.created(name),
  "person-created-no-sign-in": (name) => P.createdNoSignIn(name),
  "person-saved": (name) => P.saved(name),
});

function noticeFor(person, notice) {
  const text = notice && notice.key === `person:${person.person_id}` ? NOTICES[notice.kind]?.(person.name) : null;
  if (!text) {
    return "";
  }
  return html`<p class="${notice.kind === "person-created-no-sign-in" ? "notice warning-box" : "success"}" role="status">${text}</p>`;
}

// None turned on: what could be, or that none of them can be used yet (DL-271, DL-277). Why a
// tracker can't be used is in Setup, beside it.
function trackersOff(trackers, person, setupPath) {
  const O = P.overview;
  const names = (list) => list.map((t) => t.name ?? t.entity_id);
  const usable = trackers.filter((t) => !t.reason);
  const whose = person.is_self ? null : person.name;
  const text = usable.length ? O.trackersAvailable(names(usable), whose) : O.trackersUnusable(names(trackers), whose);
  return html`<span class="setup-value" data-overview-trackers>${text}</span> <a href="${setupPath}" data-nav>${usable.length ? O.chooseTrackers : O.whyTrackers}</a>`;
}

// A Person's Overview tab, the default. Left, about two-thirds, in Framework sections
// (DL-239, standard section 14.5): Person Status under Concierge, care and responsibility
// under Stewardship, Identity & Evidence under Identity, and the Person's Home Assistant
// device trackers under Foundation. Right: Activity & Evidence, outside every section, for the
// Person and their caretaker only (DL-278). Voice Identity detail is the
// Person's own: no one else, an administrator included, sees another Person's steps (L-6).
//
// It is the Person's dashboard (DL-273): everything set up in Setup is here too, with its
// current details for whoever may view them. Setup is where it is changed.
export function renderPersonOverview(state, { isAdmin = false, notice = null, concierge = null, playlist = null, overview = null, live = null, trust = null, presence = null, following = null, collapsed = new Set() } = {}) {
  const waiting = notReady(state);
  if (waiting) {
    return waiting;
  }
  const person = state.data;
  const O = P.overview;
  const rows = [
    statusRow(O.person, html`<span class="setup-value">${O.present}</span>`),
    statusRow(O.presence, html`<span class="setup-value" data-presence>${presenceText(person.presence)}</span>`),
    person.set_up === undefined ? "" : statusRow(O.setup, html`<span class="setup-value" data-set-up="${String(person.set_up)}">${person.set_up ? P.card.setUp : P.card.notSetUp}</span>`),
  ];
  const identity = person.voice_identity ?? {};
  const blocker = voiceBlocker(identity);
  const consent = identity.consent ?? null;
  const status = voiceStatus(identity);
  const canChange = isAdmin || Boolean(person.care && person.care.can_change);
  const setupPath = buildPath({ destination: "people", subjectId: person.person_id, perspective: "setup" });
  const link = (section) => setupLink(setupPath, section, canChange);
  const identityRows = [
    statusRow(P.voiceIdentity.title, html`<span class="setup-value" data-voice-identity="${status ?? blocker ?? "ready"}">${status ? profileText(identity, status) : voiceIdentityText(blocker)}</span>`),
  ];
  // Being enrolled is having consented, so consent is named only when it needs something.
  const confirm = consent && consent.confirm ? html`<p class="notice" data-overview-consent>${consent.delegated ? O.confirmConsentOther(person.name) : O.confirmConsent}</p>` : "";
  // The devices this Person lets help recognize them (DL-271); only they and their caretaker see it.
  const evidence = person.tracker_evidence;
  if (evidence && evidence.access === "open") {
    const allowed = evidence.trackers.filter((t) => t.allowed);
    identityRows.push(
      statusRow(
        O.evidenceTrackers,
        allowed.length
          ? html`<ul class="references plain" data-overview-trackers>${allowed.map((t) => html`<li>${t.name}</li>`)}</ul>`
          : evidence.trackers.length
            ? trackersOff(evidence.trackers, person, setupPath)
            : html`<span class="subject-meta" data-overview-trackers>${O.noEvidenceTrackers}</span>`,
      ),
    );
  }
  const care = person.care && person.care.available ? careOverview(person.care, link(P.care.title)) : "";
  const foundation = overviewCard(
    "person-foundation-title",
    P.setup.nativeTitle,
    "",
    html`<dl class="setup-rows">${statusRow(O.trackers, html`<span class="setup-value">${trackerNames(person) ?? O.noTrackers}</span>`)}</dl>`,
  );
  const services = setupOverviewCard({
    id: "connections-overview-title",
    title: P.connections.title,
    overview,
    live,
    link: link(P.connections.title),
  });
  const main = frameworkSections(
    "person-overview",
    {
      concierge: html`${overviewCard("person-status-title", O.statusTitle, "", html`<dl class="setup-rows">${rows}</dl>`)}${conciergeOverview(concierge, link(P.concierge.title))}${playlistOverview(playlist, link(P.playlist.title))}`,
      continuity: followingCard(presence, following),
      stewardship: care,
      "operational-trust": securityLevelsCard(trust, null, { editable: false, link: link(STRINGS.securityLevels.title) }),
      identity: html`${overviewCard("person-identity-title", O.identityTitle, "", html`${confirm}<dl class="setup-rows">${identityRows}</dl>`)}${roomPresenceCard(person, presence)}`,
      foundation: html`${foundation}${services}`,
    },
    collapsed,
  );
  return html`${noticeFor(person, notice)}<section class="room overview" aria-label="${STRINGS.tabs.overview}"><div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn(overview, live)}</div></section>`;
}

function signInText(account) {
  if (!account || !account.linked) {
    return P.setup.signInNone;
  }
  if (account.found === false) {
    return P.setup.signInMissing;
  }
  return P.setup.signInAccount(account.username, account.administrator, account.local_only);
}

// A Person's Setup tab, in Framework sections (DL-239, standard section 14.5): Care and
// responsibility (Role, Minor and Caretaker, one form with one protected Save) under
// Stewardship, the Persona and its conversation agent under Concierge, Voice Identity and its consent under Identity, and Home Assistant's own
// Person (edited in the Person dialog) and the Person's own devices and services (DL-139, DL-244, DL-247) under Foundation. A responsibility with nothing
// built has no section. The backend says who may change the page (DL-262). Sign-in details are shown to administrators only.
export function renderPersonSetup(state, { isAdmin, notice = null, voice = null, tracker = null, pin = null, learning = null, care = null, concierge = null, playlist = null, connections = null, trust = null, levels = null, form = null, reset = null, collapsed = new Set() }) {
  const waiting = notReady(state);
  if (waiting) {
    return waiting;
  }
  const person = state.data;
  const S = P.setup;
  const canChange = isAdmin || Boolean(person.care && person.care.can_change);
  const mode = personEditMode(person, isAdmin);
  const edit = mode
    ? html`<button type="button" class="button outlined" data-action="edit-person" data-person-id="${person.person_id}" data-mode="${mode}">${mode === "self" ? S.editSelf : S.edit}</button>`
    : "";
  const rows = [
    statusRow(S.name, html`<span class="setup-value">${person.name}</span>`),
    statusRow(S.picture, html`<span class="setup-value">${person.picture ? S.pictureSet : S.pictureNone}</span>`),
    statusRow(S.trackers, html`<span class="setup-value">${trackerNames(person) ?? S.noTrackers}</span>`),
  ];
  if (isAdmin && person.account) {
    rows.push(statusRow(S.signIn, html`<span class="setup-value" data-sign-in>${signInText(person.account)}</span>`));
  }
  const native = overviewCard(
    "person-native-title",
    S.nativeTitle,
    S.nativeIntro,
    html`<dl class="setup-rows">${rows}</dl>${person.editable ? "" : html`<p class="notice">${S.configured}</p>`}${edit ? html`<p>${edit}</p>` : ""}`,
  );
  const sections = frameworkSections(
    "person-setup",
    {
      concierge: canChange ? html`${conciergeCard(concierge)}${playlistCard(playlist)}` : "",
      stewardship: careCard(person, isAdmin, isAdmin || Boolean(person.care && person.care.can_choose_caretakers), care && care.personId === person.person_id ? care : null),
      identity: html`${voiceIdentityCard(person, "person-voice-title", voice && voice.personId === person.person_id ? voice : null, learning && learning.personId === person.person_id ? learning : null)}${trackerEvidenceCard(person, tracker && tracker.personId === person.person_id ? tracker : null, isAdmin)}${assistPinCard(person, pin && pin.personId === person.person_id ? pin : null)}`,
      // How sure to be who asks for each of their own (DL-248, DL-259).
      "operational-trust": securityLevelsCard(trust, levels, { editable: canChange }),
      foundation: html`${native}${connectionsCard(connections, form, person)}`,
    },
    collapsed,
  );
  return html`${noticeFor(person, notice)}<section class="room setup" aria-label="${STRINGS.tabs.setup}">${sections}${resetCard(person, reset && reset.personId === person.person_id ? reset : null)}</section>`;
}

// Remove BehavesWell Setup (DL-228), outside every Framework section because it spans them.
// Shown only when the backend offers it, or to say how the last reset ended.
function resetCard(person, reset) {
  const R = P.reset;
  if (!person.reset_offered && !reset) {
    return "";
  }
  const pending = Boolean(reset && reset.pending);
  const outstanding = Boolean(reset && reset.outstanding);
  const result = !reset || pending
    ? ""
    : reset.error
      ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-reset-error>${R.errors[reset.error] ?? R.errors.unknown}</p>`
      : html`<p class="${outstanding ? "notice warning-box" : "success"}" role="status" tabindex="-1" data-reset-done>${outstanding ? R.incomplete : R.done}</p>`;
  const button = person.reset_offered
    ? html`<p><button type="button" class="button plain danger" data-action="reset-setup" data-person-id="${person.person_id}"${pending ? html` disabled` : ""}>${R.action}</button></p>`
    : "";
  return overviewCard(
    "person-reset-title",
    R.title,
    R.intro,
    html`${result}${pending ? html`<p role="status" class="subject-meta">${R.working}</p>` : ""}${button}`,
  );
}

// How Guest is treated (DL-235): the Guest role, whose functions are chosen in Settings.
function guestTreatment(isAdmin) {
  const G = P.guest;
  const link = isAdmin ? html` <a href="${buildPath(HOME_SETUP)}" data-nav data-guest-settings>${G.openSettings}</a>` : "";
  return html`<span class="setup-value" data-guest-role>${G.treatmentValue}</span><p class="role-status subject-meta">${G.treatmentNote}${link}</p>`;
}

// In Framework sections (DL-239): what Guest is, under Identity (the governed default when
// no Person is identified), and how Guest is treated, under Operational Trust.
export function renderGuestOverview({ isAdmin = false, concierge = null, playlist = null, overview = null, live = null, trust = null, collapsed = new Set() } = {}) {
  const G = P.guest;
  const rows = [
    statusRow(G.kind, html`<span class="setup-value">${G.kindValue}</span>`),
  ];
  const setupPath = buildPath({ destination: "people", subjectId: GUEST_ID, perspective: "setup" });
  const link = (section) => setupLink(setupPath, section, isAdmin);
  const main = frameworkSections(
    "guest-overview",
    {
      concierge: html`${conciergeOverview(concierge, link(P.concierge.title))}${playlistOverview(playlist, link(P.playlist.guest.title), { guest: true })}`,
      "operational-trust": html`${overviewCard(
        "guest-treatment-title",
        G.treatment,
        "",
        html`<div class="guest-treatment">${guestTreatment(isAdmin)}</div>`,
      )}${securityLevelsCard(trust, null, { editable: false, link: link(STRINGS.securityLevels.title) })}`,
      identity: overviewCard("guest-status-title", G.statusTitle, G.intro, html`<dl class="setup-rows">${rows}</dl>`),
    },
    collapsed,
  );
  return html`<section class="room overview guest" aria-label="${STRINGS.tabs.overview}"><div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn(overview, live)}</div></section>`;
}

// The Guest page's Setup: the Guest role it uses, under
// Operational Trust (DL-239).
export function renderGuestSetup({ isAdmin = false, concierge = null, playlist = null, trust = null, levels = null, collapsed = new Set() } = {}) {
  const G = P.guest;
  const rows = [
    statusRow(G.treatment, guestTreatment(isAdmin)),
  ];
  const sections = frameworkSections(
    "guest-setup",
    {
      concierge: isAdmin ? html`${conciergeCard(concierge, { guest: true })}${playlistCard(playlist, { guest: true })}` : "",
      "operational-trust": html`${overviewCard("guest-setup-title", G.setupTitle, G.setupIntro, html`<dl class="setup-rows">${rows}</dl>`)}${securityLevelsCard(trust, levels, { editable: isAdmin })}`,
    },
    collapsed,
  );
  return html`<section class="room setup guest" aria-label="${STRINGS.tabs.setup}">${sections}</section>`;
}
