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
import { subjectIcon } from "./glyphs.js";
import { html } from "./html.js";
import { activityColumn, loading, overviewCard, retryBlock, safePicture, statusRow } from "./places.js";
import { buildPath } from "./routes.js";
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
<span class="card-body"><span class="subject-name">${person.name}</span>${person.is_self ? html`<span class="subject-meta">${P.you}</span>` : ""}${status(P.card.notSetUp)}${trackers}${signIn}${person.editable ? "" : status(P.card.configured)}</span>
</a></li>`;
}

// Guest's card is drawn apart from the People: dashed, and named a household setting.
function guestCard() {
  return html`<li class="guest"><a class="place-card guest-card" href="${personPath(GUEST_ID)}" data-nav>
<span class="card-media">${subjectIcon("people", 40)}</span>
<span class="card-body"><span class="subject-name">${P.guest.name}</span><span class="subject-meta">${P.guest.cardMeta}</span>${status(P.guest.status)}</span>
</a></li>`;
}

function toolbar() {
  return html`<div class="toolbar" role="toolbar" aria-label="${P.toolbar}"><button type="button" class="button accent" data-action="add-person" aria-label="${P.addPersonLabel}">${mdiIcon("plus", 18)}<span>${P.addPerson}</span></button></div>`;
}

// The People list: a card for every Home Assistant Person, then the household's Guest.
// Only an administrator sees Add Person; Home Assistant enforces it.
export function renderPeopleList(state, { isAdmin, notice = null }) {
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
  const message = notice && notice.kind === "person-deleted" ? P.deleted(notice.name) : null;
  const empty = people.length
    ? ""
    : html`<p class="notice">${P.empty}${isAdmin ? html` ${P.emptyAdmin}` : ""}</p>`;
  return html`${title}${message ? html`<p class="success" role="status">${message}</p>` : ""}${empty}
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

function voiceIdentityCard(person, id) {
  const blocker = person.voice_identity ? person.voice_identity.blocker : null;
  return overviewCard(
    id,
    P.voiceIdentity.title,
    P.voiceIdentity.intro,
    html`<p class="notice" data-voice-identity="${blocker ?? "ready"}">${voiceIdentityText(blocker)}</p>`,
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

// A Person's Overview tab, the default. Left, about two-thirds: Person Status and Identity
// & Evidence. Right: Activity & Evidence, which says there is nothing yet rather than
// inventing any. Voice Identity detail is the Person's own: no one else, an administrator
// included, sees another Person's steps (L-6).
export function renderPersonOverview(state, { notice = null } = {}) {
  const waiting = notReady(state);
  if (waiting) {
    return waiting;
  }
  const person = state.data;
  const O = P.overview;
  const rows = [
    statusRow(O.person, html`<span class="setup-value">${O.present}</span>`),
    statusRow(O.presence, html`<span class="setup-value" data-presence>${presenceText(person.presence)}</span>`),
    statusRow(O.trackers, html`<span class="setup-value">${trackerNames(person) ?? O.noTrackers}</span>`),
    statusRow(
      O.setup,
      html`<span class="subject-meta">${O.setupUnavailable}</span><p class="role-status subject-meta">${O.setupNote}</p>`,
    ),
  ];
  const blocker = person.voice_identity ? person.voice_identity.blocker : null;
  const identity = overviewCard(
    "person-identity-title",
    O.identityTitle,
    "",
    html`<dl class="setup-rows">${statusRow(P.voiceIdentity.title, html`<span class="setup-value" data-voice-identity="${blocker ?? "ready"}">${voiceIdentityText(blocker)}</span>`)}</dl>`,
  );
  const main = html`${overviewCard("person-status-title", O.statusTitle, "", html`<dl class="setup-rows">${rows}</dl>`)}
${identity}`;
  return html`${noticeFor(person, notice)}<section class="room overview" aria-label="${STRINGS.tabs.overview}"><div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn({ empty: O.activityEmpty, note: O.activityEmptyNote })}</div></section>`;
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

// A Person's Setup tab: Home Assistant's own Person (edited in the Person dialog), then
// BehavesWell's Person Setup, Voice Identity and Permissions, each saying what is not
// available yet. Sign-in details are shown to administrators only.
export function renderPersonSetup(state, { isAdmin, notice = null }) {
  const waiting = notReady(state);
  if (waiting) {
    return waiting;
  }
  const person = state.data;
  const S = P.setup;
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
  return html`${noticeFor(person, notice)}<section class="room setup" aria-label="${STRINGS.tabs.setup}">${native}
${overviewCard("person-setup-title", S.personSetupTitle, "", html`<p class="subject-meta">${S.personSetupNote}</p>`)}
${voiceIdentityCard(person, "person-voice-title")}
${overviewCard("person-permissions-title", S.permissionsTitle, "", html`<p class="subject-meta">${S.permissionsNote}</p>`)}</section>`;
}

// The Guest page's Overview: what Guest is, and that nothing about it exists yet.
export function renderGuestOverview() {
  const G = P.guest;
  const rows = [
    statusRow(G.kind, html`<span class="setup-value">${G.kindValue}</span>`),
    statusRow(G.treatment, html`<span class="subject-meta">${G.status}</span><p class="role-status subject-meta">${G.treatmentNote}</p>`),
    statusRow(G.experience, html`<span class="subject-meta">${G.status}</span><p class="role-status subject-meta">${G.experienceNote}</p>`),
  ];
  const main = overviewCard("guest-status-title", G.statusTitle, G.intro, html`<dl class="setup-rows">${rows}</dl>`);
  return html`<section class="room overview guest" aria-label="${STRINGS.tabs.overview}"><div class="overview-layout"><div class="overview-main">${main}</div>${activityColumn({ empty: G.activityEmpty, note: G.activityEmptyNote })}</div></section>`;
}

// The Guest page's Setup: where Guest configuration will be, with nothing to set yet.
export function renderGuestSetup() {
  const G = P.guest;
  const rows = [
    statusRow(G.treatment, html`<span class="subject-meta">${G.status}</span>`),
    statusRow(G.experience, html`<span class="subject-meta">${G.status}</span>`),
  ];
  return html`<section class="room setup guest" aria-label="${STRINGS.tabs.setup}">${overviewCard("guest-setup-title", G.setupTitle, G.setupIntro, html`<dl class="setup-rows">${rows}</dl>`)}</section>`;
}
