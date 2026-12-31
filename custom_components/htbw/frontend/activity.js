// Activity & Evidence, the supporting column of an Overview (DL-214, DL-278; WP-30B): what was
// changed, when and by whom, newest first. The backend reads it from the records BehavesWell
// already keeps and filters it for this viewer before sending it (``activity`` in
// ``htbw/overview/get``); nothing is assembled or guessed here. Without anything to show there is
// no column (DL-276). Items aren't controls: the detail dialog needs its own approval (L-3).

import { html } from "./html.js";
import { eventTime } from "./overview.js";
import { STRINGS } from "./strings.js";
import { capabilityLabel } from "./vocabulary.js";

const A = STRINGS.activity;
export const SHOWN_FIRST = 8;

function what(item, view) {
  const labels = item.capabilities.map((c) => capabilityLabel(c, view));
  const words = A.kinds[item.kind];
  return words ? words(item.name, labels) : A.unknownKind;
}

function who({ who: kind, name }) {
  return kind === "person" ? A.by(name) : A.who[kind] ?? A.who.unknown;
}

function row(item, view, hass) {
  const why = A.basis[item.basis];
  return html`<li class="activity-item" data-activity="${item.kind}"><span>${what(item, view)}</span>${why ? html` <span class="subject-meta">${why}</span>` : ""}
<span class="subject-meta"><time datetime="${item.at}">${eventTime(hass, { dateTime: item.at }, { year: true })}</time> · ${who(item.actor)}</span></li>`;
}

export function activityColumn(overview, live) {
  const activity = overview?.view?.activity;
  if (!activity || (activity.items && !activity.items.length)) {
    return "";
  }
  let body;
  if (!activity.items) {
    body = html`<p class="notice" data-activity-unavailable>${A.cannotRead}</p>`;
  } else {
    const rows = activity.items.map((item) => row(item, overview.view, live?.hass ?? {}));
    const older = rows.slice(SHOWN_FIRST);
    body = html`<ul class="activity-list">${rows.slice(0, SHOWN_FIRST)}</ul>${older.length ? html`<details class="activity-older"><summary>${A.older(older.length)}</summary><ul class="activity-list">${older}</ul></details>` : ""}${activity.more ? html`<p class="subject-meta">${A.more(activity.items.length)}</p>` : ""}`;
  }
  return html`<aside class="overview-side" aria-labelledby="overview-activity-title"><section class="setup-card overview-card activity"><div class="card-head"><h3 id="overview-activity-title" class="card-title">${A.title}</h3></div>
<p class="subject-meta">${A.intro}</p>${body}</section></aside>`;
}
