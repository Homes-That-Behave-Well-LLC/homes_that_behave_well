// Care and responsibility (WP-21, DL-231; Issue #225): Person Setup designations and
// caretaker relationships, as pure views. An administrator sets the Household role, Minor
// and Needs a caretaker and assigns or removes caretakers; the Person sees their own, read
// only; anyone else sees nothing. A relationship is never shown as authority, and a Person
// who needs a caretaker is not offered consent choices alone. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import { renderPersonOverview, renderPersonSetup } from "../../custom_components/htbw/frontend/people.js";

const READY = (data) => ({ status: "ready", data, error: null });
const SETUP = (extra = {}) => ({
  household_role: null,
  minor: false,
  requires_caretaker: false,
  caretaker_required: false,
  ...extra,
});
const CARETAKER = (extra = {}) => ({
  relationship_id: "relationship~1",
  person_id: "alex",
  name: "Alex",
  scopes: ["voice_identity"],
  status: "active",
  standing: true,
  inactive_reason: null,
  assigned_at: "2026-01-01T00:00:00+00:00",
  revoked_at: null,
  revoked_basis: null,
  delegated_authority: "not_established",
  ...extra,
});
const CARE = (extra = {}) => ({ available: true, setup: SETUP(), caretakers: [], caretaker_of: [], ...extra });
const PERSON = (care, extra = {}) =>
  READY({
    person_id: "sam",
    name: "Sam <b>",
    is_self: false,
    picture: null,
    editable: true,
    presence: "home",
    device_trackers: [],
    voice_identity: { blocker: "private" },
    care,
    ...extra,
  });

test("an administrator sets the designations, each as its own explicit action", () => {
  const view = renderPersonSetup(PERSON(CARE({ candidates: [] })), { isAdmin: true }).value;
  assert.match(view, /id="person-care-title"[^>]*>Care and responsibility/);
  assert.match(view, /not legal determinations/);
  assert.match(view, /data-care-role>Not assigned/);
  assert.match(view, /data-action="care-setup" data-person-id="sam" data-field="household_role" data-value="household">Assign Household role/);
  assert.match(view, /data-field="minor" data-value="true">Mark as a minor/);
  assert.match(view, /data-field="requires_caretaker" data-value="true">Needs a caretaker/);
  assert.match(view, /Caretakers can be added once this Person is a minor or needs a caretaker\./);
  assert.ok(!view.includes("care-assign"), "no caretaker can be added for a Person who needs none");
});

test("a minor with two caretakers: removal per caretaker, never shown as authority", () => {
  const care = CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [CARETAKER(), CARETAKER({ relationship_id: "relationship~2", person_id: "robin", name: "Robin" })],
    candidates: [{ person_id: "kim", name: "Kim" }],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-care-minor="true">Yes/);
  assert.match(view, /data-care-requires="true">Yes, as a minor/);
  assert.match(view, /data-caretaker="alex" data-standing="true"><span class="setup-value">Alex<\/span> <span class="subject-meta">Voice Identity<\/span>/);
  assert.match(view, /data-action="care-revoke" data-person-id="sam" data-relationship-id="relationship~1" data-name="Alex" aria-label="Remove Alex as a caretaker"/);
  assert.match(view, /data-relationship-id="relationship~2"/);
  assert.match(view, /A caretaker can&#39;t act for this Person yet/);
  assert.match(view, /<select id="care-candidate" data-care-candidate><option value="">Choose a Person<\/option><option value="kim">Kim<\/option>/);
  assert.match(view, /data-action="care-assign" data-person-id="sam">Add caretaker/);
  assert.ok(!view.includes("data-care-gap"), "a caretaker in effect is not a gap");
});

test("a caretaker without standing says why, and losing every caretaker is a visible gap", () => {
  const care = CARE({
    setup: SETUP({ requires_caretaker: true, caretaker_required: true }),
    caretakers: [
      CARETAKER({ standing: false, inactive_reason: "caretaker_not_household" }),
      CARETAKER({ relationship_id: "relationship~0", person_id: "robin", name: "Robin", status: "revoked", standing: false, revoked_at: "2026-02-01T00:00:00+00:00", revoked_basis: "revoked" }),
    ],
    candidates: [],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-standing="false"><span class="setup-value">Alex<\/span> <span class="subject-meta">Not in effect: no Household role/);
  assert.match(view, /data-care-gap>No one can act for this Person until a caretaker is assigned/);
  assert.match(view, /Earlier caretakers.*data-caretaker-earlier="robin"><span class="setup-value">Robin<\/span> <span class="subject-meta">Removed /s);
  assert.match(view, /data-care-no-candidates>No one can be added yet/);
  assert.ok(!view.includes('data-relationship-id="relationship~0"'), "a removed caretaker cannot be removed again");
});

test("the Person sees their own care read only; another viewer sees no card at all", () => {
  const care = CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [CARETAKER()],
  });
  const own = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.match(own, /An administrator sets these\./);
  assert.match(own, /data-caretaker="alex"/);
  assert.ok(!own.includes("data-action=\"care-"), "no change controls for the Person themself");
  const other = renderPersonSetup(PERSON(undefined), { isAdmin: false }).value;
  assert.ok(!other.includes("person-care-title"));
  assert.ok(!other.includes("data-care"));
});

test("the Overview summarizes care; a busy or refused change says so", () => {
  const care = CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const overview = renderPersonOverview(PERSON(care)).value;
  assert.match(overview, /data-care-summary>Minor · 1 caretaker/);
  assert.match(renderPersonOverview(PERSON(CARE())).value, /data-care-summary>No designations/);
  const busy = renderPersonSetup(PERSON(CARE()), { isAdmin: true, care: { personId: "sam", pending: true, error: null } }).value;
  assert.match(busy, /data-field="minor" data-value="true" disabled/);
  const refused = renderPersonSetup(PERSON(CARE()), { isAdmin: true, care: { personId: "sam", pending: false, error: "caretaker_not_household" } }).value;
  assert.match(refused, /role="alert" data-care-error>A caretaker needs the Household role\./);
});

test("a Person who needs a caretaker is not offered consent choices alone", () => {
  const consent = {
    state: "granted",
    decided_at: null,
    deletion: null,
    actions: ["withdraw"],
    recordings: "delete",
    caretaker_required: true,
  };
  const view = renderPersonSetup(
    PERSON(CARE({ setup: SETUP({ minor: true, caretaker_required: true }) }), {
      is_self: true,
      voice_identity: { blocker: "caretaker_required", consent },
    }),
    { isAdmin: false },
  ).value;
  assert.match(view, /data-consent-caretaker>You&#39;re set up as needing a caretaker/);
  assert.match(view, /data-voice-identity="caretaker_required">Not available: this Person needs a caretaker/);
  assert.ok(!view.includes('data-decision="grant"'));
  assert.ok(!view.includes('data-decision="decline"'));
  assert.match(view, /data-decision="withdraw"/);
});

// DL-232: caretaker is a relationship, not a flag; consent belongs to the Person, and a
// caretaker's choice is shown as theirs, never as the Person's own.
test("a Person who receives care may also be a caretaker, of a Person, an animal or an asset", () => {
  const care = CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    is_caretaker: true,
    caretaker_of: [
      CARETAKER({ person_id: "dog~1", name: null, kind: "animal", scopes: [] }),
      CARETAKER({ person_id: "sam2", name: "Sam's brother", kind: "person" }),
    ],
  });
  const view = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.match(view, /data-caretaker-of="dog~1" data-kind="animal"><span class="setup-value">Animal/);
  assert.match(view, /data-kind="person"><span class="setup-value">Sam&#39;s brother/);
  const overview = renderPersonOverview(PERSON(care), { isAdmin: true }).value;
  assert.match(overview, /data-care-summary>Minor · 0 caretakers · Caretaker/);
  const plain = renderPersonOverview(PERSON(CARE()), { isAdmin: true }).value;
  assert.match(plain, /data-care-summary>No designations/);
});

test("a caretaker's earlier choice is attributed to them on the Person's own page", () => {
  const consent = {
    state: "granted",
    decided_at: "2026-01-02T00:00:00+00:00",
    deletion: null,
    actions: ["withdraw"],
    caretaker_required: true,
    decided_by: { acting: "caretaker", caretaker: "dad", name: "Dad" },
  };
  const view = renderPersonSetup(
    PERSON(CARE({ setup: SETUP({ minor: true, caretaker_required: true }) }), {
      is_self: true,
      voice_identity: { blocker: "caretaker_required", consent },
    }),
    { isAdmin: false },
  ).value;
  assert.match(view, /Recorded by Dad, as caretaker, /);
  assert.ok(!view.includes("data-consent-delegated"), "the Person's own page is not a caretaker's");
  const formerPerson = renderPersonSetup(
    PERSON(CARE(), { is_self: true, voice_identity: { blocker: null, consent: { ...consent, decided_by: { acting: "caretaker", caretaker: "gone", name: null } } } }),
    { isAdmin: false },
  ).value;
  assert.match(formerPerson, /Recorded by a former Person, as caretaker/);
});

test("a currently authorized caretaker sees the Person's consent as theirs to manage, nothing more", () => {
  const consent = {
    state: "not_given",
    decided_at: null,
    deletion: null,
    actions: ["grant", "decline"],
    recordings: "delete",
    delegated: true,
    decided_by: null,
  };
  const view = renderPersonSetup(PERSON(null, { voice_identity: { blocker: null, consent } }), { isAdmin: false }).value;
  assert.match(view, /data-consent-delegated>You&#39;re making this choice for Sam &lt;b&gt;, as their caretaker\. It&#39;s recorded as your choice, not theirs\./);
  assert.match(view, /Sam &lt;b&gt;&#39;s consent/);
  assert.match(view, /data-consent="not_given">Not decided yet\./);
  assert.match(view, /recordings of Sam &lt;b&gt;&#39;s voice/);
  assert.match(view, /data-decision="grant" data-person-id="sam" data-for-name="Sam &lt;b&gt;"/);
  assert.ok(!view.includes("voice-remove"), "no other Voice Identity operation is offered");
  // Without the backend's delegated consent there is nothing: no state and no buttons.
  const none = renderPersonSetup(PERSON(null), { isAdmin: false }).value;
  assert.ok(!none.includes("data-consent"));
});
