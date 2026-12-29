// The Personal devices and services card of Person Setup: what is a Person's own, such as their
// calendars, lists and mailboxes, in the vocabulary editor Rooms and the Home use (WP-25,
// CAP-022; DL-139, DL-242, DL-244, DL-247). Pure functions from the backend's view and the
// unsaved input to escaped markup.
//
// The Person, their caretakers and administrators see and change them (DL-262). Anybody else is told by the backend only
// that they have no access, and the card says who has.

import { html } from "./html.js";
import { overviewCard } from "./places.js";
import { STRINGS } from "./strings.js";
import { ownerPlace, ownerVocabulary } from "./vocabulary.js";

const C = STRINGS.people.connections;

function wordsFor(view, name) {
  return view.access === "self" ? C.self : C.other(name);
}

// What this viewer may set up for the Person, as the vocabulary editor's owner; null when they
// may not or it can't be read. While a caretaker manages the Person's consent, the Person
// themselves adds nothing (DL-234).
export function personPlace(view, personId, name) {
  if (!view || !view.available || !["self", "administrator", "caretaker"].includes(view.access)) {
    return null;
  }
  return {
    ...ownerPlace(view, { kind: "person", id: `person:${personId}`, words: wordsFor(view, name).words, addable: !view.caretaker_managed }),
    person_id: personId,
  };
}

// ``state``: { view, failed } for this Person; ``form``: the page's unsaved input.
export function connectionsCard(state, form, person) {
  const { name, person_id: personId } = person;
  const card = (body, intro = "") => overviewCard("connections-title", C.title, intro, body);
  if (!state || (!state.view && !state.failed)) {
    return card(html`<p role="status" class="subject-meta">${C.loading}</p>`);
  }
  if (!state.view || !state.view.available) {
    return card(html`<p class="notice" data-connections-unavailable>${C.cannotRead}</p>`);
  }
  const place = personPlace(state.view, personId, name);
  if (!place) {
    return card(html`<p class="subject-meta" data-connections-private>${C.noAccess(name)}</p>`);
  }
  const W = wordsFor(state.view, name);
  const managed = state.view.caretaker_managed ? html`<p class="notice" data-connections-managed>${C.managed}</p>` : "";
  if (!place.vocabulary.length && !place.capability_ids.length) {
    return card(managed || html`<p class="subject-meta" data-connections-not-permitted>${W.noneOffered}</p>`, W.intro);
  }
  return card(html`${managed}${form ? ownerVocabulary(place, form) : ""}<p class="notice">${C.disclosure}</p>`, W.intro);
}
