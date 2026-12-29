// The Connections card of Person Setup: a Person's own calendars, lists and mailboxes
// (WP-25, CAP-022; DL-139, DL-242, DL-244). Pure functions from the backend's view and the unsaved
// choices to escaped markup.
//
// The Person and administrators see and change them. Anybody else is told by the backend only
// that they have no access, and the card says who has.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";

const C = STRINGS.people.connections;

function chosenFor(entry, draft) {
  return (draft && draft[entry.kind]) ?? entry.chosen;
}

// Each changed kind's whole list.
export function connectionsPayload(view, draft) {
  const changes = {};
  for (const entry of (view && view.kinds) || []) {
    const chosen = chosenFor(entry, draft);
    if (chosen.length !== entry.chosen.length || chosen.some((id) => !entry.chosen.includes(id))) {
      changes[entry.kind] = chosen;
    }
  }
  return changes;
}

export function connectionsDirty(view, draft) {
  return Object.keys(connectionsPayload(view, draft)).length > 0;
}

// The draft after one box is ticked or cleared.
export function toggleConnection(view, draft, kind, id, on) {
  const entry = view.kinds.find((k) => k.kind === kind);
  if (!entry) {
    return draft;
  }
  const others = chosenFor(entry, draft).filter((c) => c !== id);
  return { ...draft, [kind]: on ? [...others, id] : others };
}

function kindField(entry, draft, busy, W) {
  const { kind, choices, permitted } = entry;
  const chosen = chosenFor(entry, draft);
  const id = `connections-${kind}`;
  const help = html`<p class="subject-meta" id="${id}-help">${permitted ? C.help[kind] : W.notPermitted}</p>`;
  if (!choices.length) {
    return html`<div class="concierge-field" data-connection-kind="${kind}"><h3 class="care-heading">${W.kinds[kind]}</h3>${help}<p class="subject-meta" data-connections-none>${C.none[kind]}</p></div>`;
  }
  const boxes = choices.map((c) => {
    const name = c.name || C.missing;
    return html`<label class="care-permission" for="${id}-${c.id}"><input type="checkbox" id="${id}-${c.id}" data-connection="${kind}" value="${c.id}"${chosen.includes(c.id) ? html` checked` : ""}${busy ? html` disabled` : ""}> ${c.available ? name : C.unavailable(name)}</label>`;
  });
  return html`<fieldset class="care-choices concierge-field" data-connection-kind="${kind}" aria-describedby="${id}-help"><legend>${W.kinds[kind]}</legend>${help}${boxes}</fieldset>`;
}

// ``state``: { view, failed, draft, pending, error, saved } for this Person.
export function connectionsCard(state, name) {
  const title = "connections-title";
  const card = (body, intro = "") => overviewCard(title, C.title, intro, body);
  if (!state || (!state.view && !state.failed)) {
    return card(html`<p role="status" class="subject-meta">${C.loading}</p>`);
  }
  if (!state.view || !state.view.available) {
    return card(html`<p class="notice" data-connections-unavailable>${C.cannotRead}</p>`);
  }
  if (!["self", "administrator"].includes(state.view.access)) {
    return card(html`<p class="subject-meta" data-connections-private>${C.noAccess(name)}</p>`);
  }
  const { view, draft } = state;
  const W = view.access === "self" ? C.self : C.administrator(name);
  const managed = view.caretaker_managed ? html`<p class="notice" data-connections-managed>${C.managed}</p>` : "";
  if (!view.kinds.length) {
    return card(html`${managed}<p class="subject-meta" data-connections-not-permitted>${W.noneOffered}</p>`, W.intro);
  }
  const busy = Boolean(state.pending);
  const idle = busy || !connectionsDirty(view, draft);
  const error = state.error
    ? html`<p class="notice warning-box" role="alert" tabindex="-1" data-connections-error>${C.errors[state.error] ?? C.errors.unknown}</p>`
    : "";
  const saved = state.saved ? html`<p class="success" role="status" tabindex="-1" data-connections-saved>${C.saved}</p>` : "";
  return card(
    html`${managed}${view.kinds.map((entry) => kindField(entry, draft, busy, W))}<p class="notice">${C.disclosure}</p>${error}${saved}${busy ? html`<p role="status" class="subject-meta">${C.working}</p>` : ""}<p class="care-actions"><button type="button" class="button accent" data-action="connections-save"${idle ? html` disabled` : ""}>${C.save}</button> <button type="button" class="button plain" data-action="connections-cancel"${idle ? html` disabled` : ""}>${C.cancel}</button></p>`,
    W.intro,
  );
}
