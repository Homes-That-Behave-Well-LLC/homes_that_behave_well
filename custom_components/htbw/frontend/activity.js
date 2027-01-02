// Activity & Evidence, the supporting column of an Overview (DL-214, DL-278; WP-30B): what was
// changed, when and by whom, newest first. The backend reads it from the records BehavesWell
// already keeps and filters it for this viewer before sending it (``activity`` in
// ``htbw/overview/get``); nothing is assembled or guessed here. Without anything to show there is
// no column (DL-276). Selecting an item opens the shared details popup (DL-279), which
// answers what started it, who, why it was allowed and what changed, from the record alone:
// a part the record doesn't have is said to be missing or left out, never supplied here.

import { dayText } from "./days.js";
import { html } from "./html.js";
import { eventTime } from "./overview.js";
import { splitLevel } from "./security-levels.js";
import { colorText } from "./light-levels.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const A = STRINGS.activity;
export const SHOWN_FIRST = 8;
const SAVED_IN_SETUP = new Set(["saved", "permissions", "confirm", "levels", "connected", "disconnected", "person", "home", "role"]);
// A Save made before each one was recorded: only that it was made is known.
const LAST_ONLY = /^(person_setup|home_setup|(role|posture)_(created|changed|retired))$/;

// A code nothing here has a name for is still shown, as words.
const plain = (code) => {
  const words = String(code).replaceAll("_", " ");
  return words[0].toUpperCase() + words.slice(1);
};

const ROLE_CHANGES = ["interaction", "interaction_default", "function_name"];

function itemLabel(change, view) {
  if (!change.item) {
    return null;
  }
  if (change.field.startsWith("asset_")) {
    const T = STRINGS.assets;
    if (change.field === "asset_why") {
      return change.item === "well" ? T.profile.well : change.item === "leak" ? T.limits.water : capabilityLabel(change.item, view);
    }
    if (change.field === "asset_advice") {
      return change.item.startsWith("other:") ? plain(change.item.slice(6)) : change.item === "leak" ? T.limits.water : capabilityLabel(change.item, view);
    }
    if (change.field === "asset_limit") {
      return capabilityLabel(change.item, view);
    }
    if (change.field === "asset_worth") {
      return T.worth.about[change.item] ?? plain(change.item);
    }
    if (change.field === "asset_value") {
      return T.worth.on(dayText(change.item));
    }
    if (change.field === "asset_custody") {
      const at = change.item.lastIndexOf("|");
      return T.custody.to(change.item.slice(0, at), dayText(change.item.slice(at + 1)));
    }
    if (change.field === "asset_duty" || change.field === "asset_document") {
      return change.item;
    }
    if (change.field === "asset_visit") {
      const at = change.item.lastIndexOf("|");
      return T.duties.on(change.item.slice(0, at), dayText(change.item.slice(at + 1)));
    }
    return change.field === "asset_description"
      ? T.research.description(T.descriptions[change.item] ?? plain(change.item))
      : change.field === "asset_placement"
        ? T.placement[change.item] ?? plain(change.item)
      : T.details[change.item] ?? T[change.item] ?? plain(change.item);
  }
  // "music" is both what a speaker is used for and a capability: the change says which.
  const role = ROLE_CHANGES.includes(change.field) ? STRINGS.functions[change.item] : null;
  const label = role ?? capabilityLabel(change.item, view);
  return label === change.item ? plain(label) : label;
}

// Who asked for the music (DL-307): kept apart from what was changed, so neither hides the other.
const isRequest = (item) => Boolean(item.request);
export const ACTIVITY_FILTERS = ["all", "requests", "changes"];

const fieldName = (change) => A.fields[change.field] ?? plain(change.field);

function changeLabel(change, view) {
  const item = itemLabel(change, view);
  const same = change.name?.toLowerCase() === item?.toLowerCase();
  const about = [change.name, same ? null : item].filter(Boolean);
  const field = fieldName(change);
  if (!about.length) {
    return field;
  }
  // "Maker or artist" says it all; "Maker or artist: About it" doesn't.
  if (change.item && change.field.startsWith("asset_")) {
    return item;
  }
  return A.fieldFor(about.length === 2 ? A.named(...about) : about[0], field);
}

function valueText(change, value) {
  const { field } = change;
  if (value === null || value === undefined || (Array.isArray(value) && !value.length)) {
    return A.nothing[field] ?? A.nothing.other;
  }
  if (typeof value === "boolean") {
    return (A.switches[field] ?? A.switches.other)[value ? 0 : 1];
  }
  if (field === "light_color") {
    const [kind, ...numbers] = value.split(" ");
    return colorText({ [kind]: kind === "hs" ? numbers.map(Number) : Number(numbers[0]) });
  }
  if (field.startsWith("follow_")) {
    return STRINGS.people.playlist.follow.seconds(value);
  }
  if (field.startsWith("volume_") || field === "light_level") {
    return STRINGS.overview.volumes.percent(value);
  }
  if (Array.isArray(value)) {
    return value.join(", ");
  }
  if (field === "asset_type") {
    return STRINGS.assets.types[value] ?? plain(value);
  }
  if (field === "asset_limit" && value === "not_applicable") {
    return STRINGS.assets.limits.notApplicable;
  }
  if (field === "asset_placement") {
    return STRINGS.assets.placementValues[value] ?? value;
  }
  if (field === "asset_matters") {
    return STRINGS.assets.levels[value] ?? STRINGS.assets.reasons[value] ?? plain(value);
  }
  if (field.startsWith("confirm_")) {
    return A.switches.other[value === "on" ? 0 : 1];
  }
  if (field.startsWith("levels_")) {
    const { sure, approval } = splitLevel(value);
    const level = STRINGS.securityLevels.levels[sure] ?? value;
    return approval ? STRINGS.securityLevels.withApproval(level) : level;
  }
  if (field === "belongs_to") {
    return STRINGS.settings.place.names[value] ?? plain(value);
  }
  return A.values[value] && ["persona", "minor_instructions"].includes(field) ? A.values[value] : value;
}

function what(item, view) {
  const labels = item.capabilities.map((c) => capabilityLabel(c, view));
  if (item.kind === "saved") {
    // By what was changed, as the household calls it; by the setting where it has no name.
    return A.saved([...new Set((item.changes ?? []).map((c) => c.name ?? itemLabel(c, view) ?? fieldName(c)))]);
  }
  if (isRequest(item)) {
    const words = A.requests.kinds[item.request.followed ? "music_followed" : item.kind]; // DL-312
    return words ? words(item.name, item.request.place, item.changes[0]?.after) : A.unknownKind;
  }
  const words = A.kinds[item.kind];
  return words ? words(item.name, labels) : A.unknownKind;
}

function who({ who: kind, name }) {
  if (kind === "person") {
    return A.by(name);
  }
  return kind === "account" ? A.byAccount(name) : A.who[kind] ?? A.who.unknown;
}

// What was done to make the change: saved in Setup, chosen on the Overview, or neither known.
function how(item) {
  if (item.kind === "posture") {
    return A.acts.posture;
  }
  if (item.kind === "volume" || item.kind === "light") {
    return A.acts.volume;
  }
  return !item.basis && SAVED_IN_SETUP.has(item.kind.split("_")[0]) ? A.acts.saved : A.acts.other;
}

function askedBy({ actor, request }) {
  const R = A.requests;
  const subject = actor.who === "person" ? actor.name : R.subjects[actor.who] ?? R.subjects.unknown;
  const asked = !request.voice ? R.typed(A.with[request.with] ?? "") : request.asked_in ? R.spokenIn(request.asked_in, request.device) : R.spoken(request.device);
  return `${subject} ${asked}${request.account ? ` ${R.shared(request.account)}` : ""}${request.followed ? ` ${R.followed}` : ""}${actor.who === "someone" ? ` ${R.notSaid}` : ""}`;
}

// How the home knew who asked, or why it didn't: never who it might have been.
function knownBy({ actor, request: { known } }) {
  const R = A.requests;
  if (!known) {
    return [];
  }
  const match = STRINGS.securityLevels.levels[known.match];
  const found = known.how === "evidence" || known.why === "not_sure" ? [match ? R.match(match) : "", known.devices ? R.devices[actor.who] ?? R.devices.other : ""].filter(Boolean).join(" ") : "";
  if (known.how) {
    const level = STRINGS.securityLevels.levels[known.band];
    return [{ title: R.howTitle, text: [found, known.how === "evidence" ? R.reached(level) : R.how[known.how]].filter(Boolean).join(" ") }];
  }
  return [{ title: R.whyTitle, text: [R.why[known.why] ?? R.why.other, found].filter(Boolean).join(" ") }];
}

function startedBy(item) {
  if (isRequest(item)) {
    return askedBy(item);
  }
  const { who: kind, name } = item.actor;
  const act = how(item);
  const used = A.with[item.with] ?? "";
  switch (kind) {
    case "you":
      return A.started(A.subjects.you, act, used);
    case "person":
      return A.started(name, act, used);
    case "account":
      return `${A.started(A.subjects.account(name), act, used)} ${A.accountOnly}`;
    case "someone":
      return `${A.started(A.subjects.someone, act, "")} ${A.notSaid}`;
    case "automatic":
      return A.automatic;
    case "repairs":
      return A.repairs;
    default:
      return A.started(A.subjects.unknown, act, used);
  }
}

// What the shared popup shows for one item.
export function activityDetails(item, view, hass) {
  const changes = item.changes ?? [];
  const why = A.basis[item.basis];
  return {
    title: what(item, view),
    when: eventTime(hass, { dateTime: item.at }, { year: true }),
    parts: [{ title: STRINGS.details.started, text: startedBy(item) }, ...(why ? [{ title: STRINGS.details.why, text: why }] : []), ...(isRequest(item) ? [...(item.name && item.kind !== "music_started" ? [{ title: A.requests.music, text: item.name }] : []), ...knownBy(item)] : [])],
    changes: changes.map((c) => ({ label: changeLabel(c, view), before: valueText(c, c.before), after: valueText(c, c.after) })),
    note: !changes.length && LAST_ONLY.test(item.kind) ? A.notRecorded : "",
  };
}

function row(item, index, view, hass) {
  const why = A.basis[item.basis];
  return html`<li class="activity-item" data-activity="${item.kind}"><button type="button" class="activity-open" data-action="activity-details" data-index="${index}" aria-haspopup="dialog">${what(item, view)}</button>${why ? html` <span class="subject-meta">${why}</span>` : ""}
<span class="subject-meta"><time datetime="${item.at}">${eventTime(hass, { dateTime: item.at }, { year: true })}</time> · ${who(item.actor)}</span></li>`;
}

function filterButtons(filter) {
  const buttons = ACTIVITY_FILTERS.map(
    (key) => html`<button type="button" class="button ${key === filter ? "filled" : "outlined"}" data-action="activity-filter" data-filter="${key}" aria-pressed="${key === filter ? "true" : "false"}">${A.filter[key]}</button>`,
  );
  return html`<div class="settings-filter activity-filter" role="group" aria-label="${A.filter.label}">${buttons}</div>`;
}

// On Guest's page: how many requests nobody was identified for.
function identified(count) {
  return count?.requests ? html`<p data-activity-identified>${A.requests.count(count.unidentified, count.requests)}</p>` : "";
}

export function activityColumn(overview, live) {
  const activity = overview?.view?.activity;
  if (!activity || (activity.items && !activity.items.length && !activity.identified?.requests)) {
    return "";
  }
  let body;
  if (!activity.items) {
    body = html`<p class="notice" data-activity-unavailable>${A.cannotRead}</p>`;
  } else {
    const asked = activity.items.filter(isRequest).length;
    const both = asked > 0 && asked < activity.items.length;
    const filter = both ? overview.filter ?? "all" : "all";
    const rows = activity.items
      .map((item, index) => [item, index])
      .filter(([item]) => filter === "all" || isRequest(item) === (filter === "requests"))
      .map(([item, index]) => row(item, index, overview.view, live?.hass ?? {}));
    const older = rows.slice(SHOWN_FIRST);
    body = html`${both ? filterButtons(filter) : ""}<ul class="activity-list">${rows.slice(0, SHOWN_FIRST)}</ul>${older.length ? html`<details class="activity-older"><summary>${A.older(older.length)}</summary><ul class="activity-list">${older}</ul></details>` : ""}${activity.more ? html`<p class="subject-meta">${A.more(activity.items.length - asked)}</p>` : ""}`;
  }
  return html`<aside class="overview-side" aria-labelledby="overview-activity-title"><section class="setup-card overview-card activity"><div class="card-head"><h3 id="overview-activity-title" class="card-title">${A.title}</h3></div>
<p class="subject-meta">${overview.view.asset_id ? A.assetIntro : A.intro}</p>${identified(activity.identified)}${body}</section></aside>`;
}
