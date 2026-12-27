// Care and responsibility (WP-21, DL-231 to DL-234; Issue #225): Person Setup's three
// direct controls, Role, Minor and Caretaker, as pure views. An administrator chooses the
// Role from the values the backend sends, answers Minor Yes or No, and ticks the People
// who are caretakers, with the permissions each may use, and saves once; the Person sees
// their own, read only; anyone else sees nothing. A relationship is never shown as
// authority, and a Person whose consent is caretaker-managed is not offered consent
// choices alone. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  careDirty,
  draftSetup,
  emptyCareDraft,
  renderPersonOverview,
  renderPersonSetup,
  setupChanges,
} from "../../custom_components/htbw/frontend/people.js";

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
  operations: [],
  permissions_changed_at: null,
  ...extra,
});
const CARE = (extra = {}) => ({
  available: true,
  setup: SETUP(),
  caretakers: [],
  caretaker_of: [],
  grants_available: true,
  ...extra,
});
const GRANTABLE = ["provide_consent", "withdraw_consent"];
const ADMIN_CARE = (extra = {}) => CARE({ roles: ["household"], candidates: [], grantable_operations: GRANTABLE, ...extra });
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
const DRAFT = (extra = {}) => ({ ...emptyCareDraft(), ...extra });

test("three direct controls: Role from the approved values, Minor Yes or No, Caretaker", () => {
  const view = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true }).value;
  assert.match(view, /id="person-care-title"[^>]*>Care and responsibility/);
  assert.match(view, /not legal determinations/);
  // Role: one dropdown, with exactly the values the backend sent, and Not set.
  assert.match(view, /<dt><span>Role<\/span><\/dt><dd><select id="care-role" class="care-select" data-care-role-select data-person-id="sam" aria-label="Role"><option value="" selected>Not set<\/option><option value="household">Household<\/option><\/select>/);
  // Minor: radio buttons showing the saved value.
  assert.match(view, /<fieldset class="care-radios" aria-label="Minor">/);
  assert.match(view, /type="radio" id="care-minor-yes" name="care-minor" value="yes" data-care-minor data-person-id="sam"> Yes/);
  assert.match(view, /type="radio" id="care-minor-no" name="care-minor" value="no" data-care-minor data-person-id="sam" checked> No/);
  // Caretaker: no separate Needs a caretaker step, and no one-off action buttons.
  assert.match(view, /<dt><span>Caretaker<\/span><\/dt>/);
  assert.ok(!view.includes("Needs a caretaker"), "no Needs a caretaker step");
  assert.ok(!/data-action="care-(setup|assign|revoke|permissions)"/.test(view), "one Save, nothing saved by a single click");
  // One Save, inactive while nothing has changed.
  assert.match(view, /class="button outlined" data-action="care-save" data-person-id="sam" aria-label="Save care and responsibility for Sam &lt;b&gt;" disabled>Save<\/button>/);
});

test("the Role list is the backend's, never the panel's; a saved value no longer offered is kept", () => {
  const none = renderPersonSetup(PERSON(ADMIN_CARE({ roles: [] })), { isAdmin: true }).value;
  assert.match(none, /<select id="care-role"[^>]*><option value="" selected>Not set<\/option><\/select>/);
  const kept = renderPersonSetup(PERSON(ADMIN_CARE({ roles: [], setup: SETUP({ household_role: "household" }) })), { isAdmin: true }).value;
  assert.match(kept, /<option value="household" selected>Household<\/option>/);
  assert.deepEqual(draftSetup(SETUP({ household_role: "household" }), null), { household_role: "household", minor: false, requires_caretaker: false });
});

test("Role and Minor choices are unsaved input until Save, which becomes active", () => {
  const care = ADMIN_CARE();
  const draft = DRAFT({ setup: { household_role: "household", minor: true } });
  assert.deepEqual(careDirty(care, draft), ["setup"]);
  assert.deepEqual(setupChanges(care, draft), { household_role: "household", minor: true });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true, care: { personId: "sam", pending: false, error: null, draft } }).value;
  assert.match(view, /<option value="household" selected>Household<\/option>/);
  assert.match(view, /id="care-minor-yes" name="care-minor" value="yes" data-care-minor data-person-id="sam" checked> Yes/);
  assert.match(view, /class="button accent" data-action="care-save"[^>]*>Save/);
  // Choosing the saved value again is not a change.
  assert.deepEqual(careDirty(care, DRAFT({ setup: { household_role: null, minor: false } })), []);
  assert.deepEqual(careDirty(care, emptyCareDraft()), []);
});

test("a minor with two caretakers: each is ticked, with their own permissions, chosen explicitly", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [
      CARETAKER({ operations: ["withdraw_consent"], delegated_authority: "established" }),
      CARETAKER({ relationship_id: "relationship~2", person_id: "robin", name: "Robin" }),
    ],
    candidates: [{ person_id: "kim", name: "Kim" }],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /<fieldset class="care-choices"><legend class="visually-hidden">Caretakers for Sam &lt;b&gt;<\/legend>/);
  assert.match(view, /data-caretaker="alex" data-standing="true" data-authority="established"><label class="care-permission" for="care-select-alex"><input type="checkbox" id="care-select-alex" data-care-select="alex" data-person-id="sam" checked> <span class="setup-value">Alex<\/span><\/label> <span class="subject-meta">Can act within the permissions below<\/span>/);
  assert.match(view, /data-caretaker="robin" data-standing="true" data-authority="not_established"><label[^>]*><input type="checkbox" id="care-select-robin" data-care-select="robin" data-person-id="sam" checked> <span class="setup-value">Robin<\/span><\/label> <span class="subject-meta">Can&#39;t act: no permissions given/);
  // Alex holds withdrawal only; Robin holds nothing. Each box is the grant as it stands.
  assert.match(view, /<legend>What Alex can do<\/legend>/);
  assert.match(view, /id="care-op-relationship~1-withdraw_consent" data-care-op="withdraw_consent" data-relationship-id="relationship~1" data-person-id="sam" checked> Withdraw Voice Identity consent/);
  assert.match(view, /id="care-op-relationship~1-provide_consent" data-care-op="provide_consent" data-relationship-id="relationship~1" data-person-id="sam"> Give or decline Voice Identity consent/);
  assert.ok(!/data-relationship-id="relationship~2" data-person-id="sam" checked/.test(view), "Robin holds nothing");
  // Unbuilt operations are never offered as working permissions.
  assert.ok(!view.includes('data-care-op="manage_enrollment"'));
  assert.ok(!view.includes('data-care-op="request_voiceprint_removal"'));
  assert.match(view, /data-care-later>Managing voice enrollment and asking to remove a Voiceprint can&#39;t be given yet/);
  // Kim may be chosen, and is not ticked; no permission is shown until she is.
  assert.match(view, /data-candidate="kim"><label class="care-permission" for="care-select-kim"><input type="checkbox" id="care-select-kim" data-care-select="kim" data-person-id="sam"> <span class="setup-value">Kim<\/span><\/label><\/li>/);
  assert.ok(!view.includes("data-care-add-op"), "no permission before a Person is ticked");
  assert.match(view, /A caretaker can do only what you select\. Being a caretaker gives no permission by itself\./);
  assert.ok(!view.includes("data-care-gap"), "a caretaker who can act is not a gap");
});

test("ticking a Person adds them with nothing preselected; unticking a caretaker removes them", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [CARETAKER({ operations: ["withdraw_consent"], delegated_authority: "established" })],
    candidates: [{ person_id: "kim", name: "Kim" }, { person_id: "lee", name: "Lee" }],
  });
  const draft = DRAFT({ selected: { kim: true, lee: true, alex: false }, adds: { lee: ["provide_consent"] } });
  assert.deepEqual(careDirty(care, draft), ["remove:relationship~1", "add:kim", "add:lee"]);
  const view = renderPersonSetup(PERSON(care), { isAdmin: true, care: { personId: "sam", pending: false, error: null, draft } }).value;
  assert.match(view, /data-care-select="kim" data-person-id="sam" checked> <span class="setup-value">Kim<\/span><\/label> <span class="subject-meta">Not saved yet<\/span>/);
  assert.match(view, /id="care-add-op-kim-provide_consent" data-care-add-op="provide_consent" data-caretaker-id="kim" data-person-id="sam"> Give/);
  assert.ok(!/data-caretaker-id="kim" data-person-id="sam" checked/.test(view), "nothing preselected for Kim");
  assert.match(view, /data-care-add-op="provide_consent" data-caretaker-id="lee" data-person-id="sam" checked>/);
  assert.match(view, /data-care-select="alex" data-person-id="sam"> <span class="setup-value">Alex/);
  assert.ok(!view.includes("care-op-relationship~1"), "an unticked caretaker shows no permissions");
  assert.match(view, /class="button accent" data-action="care-save"/);
});

test("changed permissions are compared with the grant, whatever the order chosen", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [CARETAKER({ operations: ["withdraw_consent"], delegated_authority: "established" })],
  });
  assert.deepEqual(careDirty(care, DRAFT({ rows: { "relationship~1": ["withdraw_consent", "provide_consent"] } })), ["row:relationship~1"]);
  assert.deepEqual(careDirty(care, DRAFT({ rows: { "relationship~1": ["withdraw_consent"] } })), []);
  // A caretaker being removed is a removal, not also a permission change.
  assert.deepEqual(careDirty(care, DRAFT({ selected: { alex: false }, rows: { "relationship~1": [] } })), ["remove:relationship~1"]);
});

test("a caretaker without a grant is a visible gap: being assigned is not being able to act", () => {
  const care = ADMIN_CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-care-gap>No one can act for this Person until a caretaker is assigned and given permission\./);
});

test("the earlier Needs a caretaker mark is shown and can only be cleared, as an unsaved choice", () => {
  const care = ADMIN_CARE({ setup: SETUP({ requires_caretaker: true, caretaker_required: true }) });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-care-legacy>This Person was marked earlier as needing a caretaker/);
  assert.match(view, /<input type="checkbox" id="care-clear-mark" data-care-clear-mark data-person-id="sam"> Clear the earlier mark/);
  const draft = DRAFT({ setup: { requires_caretaker: false } });
  assert.deepEqual(careDirty(care, draft), ["setup"]);
  assert.deepEqual(setupChanges(care, draft), { requires_caretaker: false });
  // Nobody can set the mark: it is not offered where it was never set.
  assert.ok(!renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true }).value.includes("data-care-clear-mark"));
});

test("the Person sees their caretakers' permissions read only, and what they may do for others", () => {
  const care = CARE({
    setup: SETUP({ household_role: "household", minor: true, caretaker_required: true }),
    caretakers: [CARETAKER({ operations: ["provide_consent", "withdraw_consent"], delegated_authority: "established" })],
    caretaker_of: [CARETAKER({ relationship_id: "relationship~9", person_id: "kim", name: "Kim", operations: ["withdraw_consent"], kind: "person" })],
  });
  const view = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.ok(!view.includes("data-care-op="), "no permission can be changed by the Person");
  assert.ok(!view.includes("<select") && !view.includes('type="radio"') && !view.includes("data-care-select"), "no controls");
  assert.match(view, /data-care-role>Household/);
  assert.match(view, /data-care-minor="true">Yes/);
  assert.match(view, /data-care-operations="provide_consent withdraw_consent">Give or decline Voice Identity consent, Withdraw Voice Identity consent/);
  assert.match(view, /data-caretaker-of="kim" data-kind="person">.*data-care-operations="withdraw_consent">Withdraw Voice Identity consent/);
});

test("unreadable permissions are said, never shown as none", () => {
  const care = ADMIN_CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()], grants_available: false });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /Permissions can&#39;t be read right now\./);
  assert.ok(!view.includes("data-care-op"));
});

test("a caretaker without standing says why, and losing every caretaker is a visible gap", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [
      CARETAKER({ standing: false, inactive_reason: "caretaker_not_household" }),
      CARETAKER({ relationship_id: "relationship~3", person_id: "jo", name: "Jo", standing: false, inactive_reason: "caretaker_minor" }),
      CARETAKER({ relationship_id: "relationship~0", person_id: "robin", name: "Robin", status: "revoked", standing: false, revoked_at: "2026-02-01T00:00:00+00:00", revoked_basis: "revoked" }),
    ],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-standing="false" data-authority="not_established">.*Alex<\/span><\/label> <span class="subject-meta">Not in effect: no Household role/);
  assert.match(view, /Jo<\/span><\/label> <span class="subject-meta">Not in effect: a minor can&#39;t be a caretaker of a Person/);
  assert.match(view, /data-care-gap>No one can act for this Person until a caretaker is assigned/);
  assert.match(view, /Earlier caretakers.*data-caretaker-earlier="robin"><span class="setup-value">Robin<\/span> <span class="subject-meta">Removed /s);
  assert.ok(!view.includes('data-care-select="robin"'), "a removed caretaker is history, not a choice");
  const empty = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true }).value;
  assert.match(empty, /data-care-no-candidates>No one else can be chosen\. A caretaker is another Person with the Household role who isn&#39;t a minor\./);
});

test("the Person sees their own care read only; another viewer sees no card at all", () => {
  const care = CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const own = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.match(own, /An administrator sets these\./);
  assert.match(own, /data-caretaker="alex"/);
  assert.ok(!own.includes('data-action="care-'), "no change controls for the Person themself");
  const other = renderPersonSetup(PERSON(undefined), { isAdmin: false }).value;
  assert.ok(!other.includes("person-care-title"));
  assert.ok(!other.includes("data-care"));
});

test("the Overview summarizes care; a busy or refused change says so", () => {
  const care = CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const overview = renderPersonOverview(PERSON(care)).value;
  assert.match(overview, /data-care-summary>Minor · 1 caretaker/);
  assert.match(renderPersonOverview(PERSON(CARE())).value, /data-care-summary>No designations/);
  // An adult with a caretaker: having one is what says it.
  const adult = CARE({ setup: SETUP({ caretaker_required: true }), caretakers: [CARETAKER()] });
  assert.match(renderPersonOverview(PERSON(adult)).value, /data-care-summary>1 caretaker/);
  const busy = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true, care: { personId: "sam", pending: true, error: null } }).value;
  assert.match(busy, /data-care-role-select data-person-id="sam" aria-label="Role" disabled>/);
  assert.match(busy, /value="yes" data-care-minor data-person-id="sam" disabled>/);
  assert.match(busy, /role="status" class="subject-meta">Saving…/);
  const refused = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true, care: { personId: "sam", pending: false, error: "caretaker_minor" } }).value;
  assert.match(refused, /role="alert" data-care-error>A minor can&#39;t be a caretaker of a Person\./);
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
