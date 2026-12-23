// People, Slice 3 (WP-20, CAP-020; Issue #226 scope item 3): the People list, Add Person
// and a Person's Identity perspective, as pure views.
//
// Verifies BW-REQ-1776 (every Home Assistant Person is shown, by Home Assistant's own
// name; adding one is Home Assistant's own Person) and BW-REQ-2276 (the Add button turns
// blue only while a typed name is unsaved). Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  NATIVE_PEOPLE_PATH,
  describePersonError,
  newPersonForm,
  personFormDirty,
  personName,
  personPath,
  personProblem,
  renderPeopleList,
  renderPersonIdentity,
  sameNameExists,
} from "../../custom_components/htbw/frontend/people.js";
import { renderMain } from "../../custom_components/htbw/frontend/views.js";
import { parseRoute } from "../../custom_components/htbw/frontend/routes.js";

const PEOPLE = [
  { person_id: "alex", name: "Alex", is_self: true },
  { person_id: "sam", name: "Sam <b>", is_self: false },
];
const READY = (data) => ({ status: "ready", data, error: null });
const LIST = READY({ people: PEOPLE });
const APP = (isAdmin) => ({ status: "ready", data: { version: "test", is_admin: isAdmin }, error: null });

test("every Person is listed by Home Assistant's name, each opening its Person page", () => {
  const view = renderPeopleList(LIST, { isAdmin: false }).value;
  assert.match(view, /<a href="\/htbw\/people\/alex" data-nav>[\s\S]*?<span class="subject-name">Alex<\/span><span class="subject-meta">You<\/span>/);
  assert.match(view, /<a href="\/htbw\/people\/sam" data-nav>[\s\S]*?Sam &lt;b&gt;<\/span><\/span>/, "names are escaped");
  assert.ok(!view.includes("user_id"), "no Home Assistant account identifier is shown");
  assert.equal(personPath("alex"), "/htbw/people/alex");
});

test("only an administrator is offered Add Person", () => {
  assert.ok(!renderPeopleList(LIST, { isAdmin: false }).value.includes('data-action="add-person"'));
  const admin = renderPeopleList(LIST, { isAdmin: true }).value;
  assert.match(admin, /<button type="button" class="button accent" data-action="add-person" aria-label="Add a Person to Home Assistant">/);
  // While the form is open, the toolbar's Add Person gives way to it.
  const open = renderPeopleList(LIST, { isAdmin: true, form: newPersonForm() }).value;
  assert.ok(!open.includes('data-action="add-person"'));
  assert.match(open, /<form class="inline-form person-form" data-form="person"/);
});

test("an empty household, loading and a failed load each say so", () => {
  assert.match(renderPeopleList(READY({ people: [] }), { isAdmin: true }).value, /Home Assistant has no People yet\. Use Add Person/);
  assert.match(renderPeopleList({ status: "loading", data: null, error: null }, { isAdmin: true }).value, /role="status">Loading…/);
  const failed = renderPeopleList({ status: "error", data: null, error: { kind: "connection" } }, { isAdmin: true }).value;
  assert.match(failed, /role="alert">The connection to Home Assistant was lost/);
  assert.match(failed, /data-action="reload-data"/);
});

test("the Add button is blue only while a typed name is unsaved (BW-REQ-2276)", () => {
  const empty = renderPeopleList(LIST, { isAdmin: true, form: newPersonForm() }).value;
  assert.match(empty, /<button type="submit" class="button outlined" data-person-save >Add<\/button>/);
  const typed = renderPeopleList(LIST, { isAdmin: true, form: { ...newPersonForm(), name: "Robin" } }).value;
  assert.match(typed, /<button type="submit" class="button accent" data-person-save >Add<\/button>/);
  const sending = renderPeopleList(LIST, { isAdmin: true, form: { ...newPersonForm(), name: "Robin", pending: true } }).value;
  assert.match(sending, /class="button accent" data-person-save disabled>Adding…<\/button>/);
  assert.match(sending, /data-person-name value="Robin" disabled/);
});

test("the typed name is unsaved input until Home Assistant has the Person", () => {
  assert.equal(personFormDirty(null), false);
  assert.equal(personFormDirty(newPersonForm()), false);
  assert.equal(personFormDirty({ ...newPersonForm(), name: "  " }), false);
  assert.equal(personFormDirty({ ...newPersonForm(), name: "Robin" }), true);
  assert.equal(personFormDirty({ ...newPersonForm(), name: "Robin", pending: true }), false, "a request already sent");
});

test("a name is required, and a name already in use needs the household's confirmation", () => {
  assert.equal(personProblem(PEOPLE, { name: " " }), "name_required");
  assert.equal(sameNameExists(PEOPLE, "  alex "), true);
  assert.equal(personProblem(PEOPLE, { name: "ALEX", confirmSame: false }), "same_name");
  assert.equal(personProblem(PEOPLE, { name: "ALEX", confirmSame: true }), null);
  assert.equal(personProblem(PEOPLE, { name: "Robin" }), null);
  const view = renderPeopleList(LIST, { isAdmin: true, form: { ...newPersonForm(), name: "Alex", error: "same_name" } }).value;
  assert.match(view, /A Person named Alex already exists\./);
  assert.match(view, /<input type="checkbox" data-person-confirm aria-describedby="person-same"/);
  assert.match(view, /role="alert" class="form-error">A Person with this name already exists\./);
});

test("a refused create keeps the typed name and says why", () => {
  assert.equal(describePersonError({ code: "unauthorized" }), "unauthorized");
  assert.equal(describePersonError({ code: 3 }), "connection");
  assert.equal(describePersonError({ code: "invalid_format" }), "invalid");
  assert.equal(describePersonError(new Error("boom")), "failed");
  const view = renderPeopleList(LIST, { isAdmin: true, form: { ...newPersonForm(), name: "Robin", error: "unauthorized" } }).value;
  assert.match(view, /data-person-name value="Robin"/);
  assert.match(view, /role="alert" class="form-error">Only a Home Assistant administrator can add a Person\. Nothing was added\./);
  assert.match(view, /class="button accent" data-person-save >Add/, "still unsaved after a failed save");
});

test("a Person's Identity perspective shows Voice Identity's current step", () => {
  const person = (blocker) => READY({ person_id: "alex", name: "Alex", is_self: true, voice_identity: { blocker } });
  assert.match(renderPersonIdentity(person("consent_not_granted"), { isAdmin: false }).value, /data-voice-identity="consent_not_granted">Not available yet: this Person has not given consent/);
  assert.match(renderPersonIdentity(person("external_storage_not_configured"), { isAdmin: false }).value, /external storage, where voice data is kept, is not set up/);
  assert.match(renderPersonIdentity(person("private"), { isAdmin: false }).value, /steps are shown only to them\./);
  assert.match(renderPersonIdentity(person(null), { isAdmin: false }).value, /data-voice-identity="ready">Everything Voice Identity needs is ready/);
  assert.match(renderPersonIdentity(person("something_new"), { isAdmin: false }).value, /could not be determined/);
  assert.equal(personName(person(null)), "Alex");
  assert.equal(personName({ status: "loading", data: null, error: null }), null);
});

test("editing a Person stays in Home Assistant's own People page", () => {
  const person = READY({ person_id: "alex", name: "Alex", is_self: false, voice_identity: { blocker: "private" } });
  assert.match(renderPersonIdentity(person, { isAdmin: true }).value, new RegExp(`<a href="${NATIVE_PEOPLE_PATH}" data-nav>Open People in Home Assistant</a>`));
  assert.ok(!renderPersonIdentity(person, { isAdmin: false }).value.includes(NATIVE_PEOPLE_PATH), "only administrators can edit People");
  assert.match(renderPersonIdentity(person, { isAdmin: true, created: true }).value, /class="success" role="status">Alex was added to Home Assistant&#39;s People\./);
});

test("People routes show the list and the Person page, not a placeholder", () => {
  const list = renderMain(parseRoute("/people"), APP(true), { data: LIST }).value;
  assert.match(list, /<h1 id="main-heading" tabindex="-1">People<\/h1>/);
  assert.match(list, /data-action="add-person"/);
  const page = renderMain(parseRoute("/people/alex"), APP(false), {
    data: READY({ person_id: "alex", name: "Alex", is_self: true, voice_identity: { blocker: "consent_not_granted" } }),
  }).value;
  assert.match(page, /<h1 id="main-heading" tabindex="-1">Alex<\/h1>/);
  assert.match(page, /aria-label="Framework perspectives"/, "the Identity perspective");
  assert.match(page, /id="voice-identity-title"/);
  const missing = renderMain(parseRoute("/people/gone"), APP(false), {
    data: { status: "error", data: null, error: { kind: "not_found" } },
  }).value;
  assert.match(missing, /role="alert">This page&#39;s subject no longer exists in Home Assistant\./);
});
