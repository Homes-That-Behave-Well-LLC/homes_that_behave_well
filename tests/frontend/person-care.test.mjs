// Care and responsibility (WP-21, DL-231 to DL-234; Issue #225): Person Setup's three
// direct controls, Role, Minor and Caretaker, as pure views. An administrator chooses the
// Role from the values the backend sends, answers Minor Yes or No, and ticks the People
// who are caretakers, and saves once. A caretaker chosen manages the Person's Voice
// Identity consent and nothing else (DL-235, narrowing DL-233 clause 1); the Person sees
// their own, read only; anyone else sees nothing. A caretaker without standing is never
// shown as able to act, and a Person whose consent is caretaker-managed is not offered
// consent choices alone. Synthetic data only.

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
const CONSENT = ["provide_consent", "withdraw_consent"];
const ROLES = [{ role_id: "household", name: null }, { role_id: "guest", name: null }];
const ADMIN_CARE = (extra = {}) => CARE({ roles: ROLES, candidates: [], consent_operations: CONSENT, ...extra });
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

test("three direct controls: Role from the household's roles, Minor Yes or No, Caretaker", () => {
  const view = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true }).value;
  assert.match(view, /id="person-care-title"[^>]*>Care and responsibility/);
  assert.match(view, /not legal determinations/);
  // Role: one dropdown, with exactly the household's roles the backend sent. No role saved is
  // the Guest role, shown by its name (DL-237); there is no Not set.
  assert.match(view, /<dt><span>Role<\/span><\/dt><dd><select id="care-role" class="care-select" data-care-role-select data-person-id="sam" aria-label="Role"><option value="household">Household<\/option><option value="guest" selected>Guest<\/option><\/select>/);
  assert.ok(!view.includes("Not set"));
  // A renamed role shows its household name; the stored value stays its stable id.
  const renamed = renderPersonSetup(PERSON(ADMIN_CARE({ roles: [{ role_id: "household", name: "Family" }, { role_id: "role~ab", name: "Nanny" }] })), { isAdmin: true }).value;
  assert.match(renamed, /<option value="household">Family<\/option><option value="role~ab">Nanny<\/option>/);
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
  assert.match(none, /<select id="care-role"[^>]*><option value="guest" selected>Guest<\/option><\/select>/);
  // The household's own name for the Guest role is shown; choosing it again changes nothing.
  const visitor = ADMIN_CARE({ roles: [{ role_id: "household", name: null }, { role_id: "guest", name: "Visitor" }] });
  assert.match(renderPersonSetup(PERSON(visitor), { isAdmin: true }).value, /<option value="guest" selected>Visitor<\/option>/);
  assert.deepEqual(setupChanges(visitor, DRAFT({ setup: { household_role: "guest" } })), {});
  assert.deepEqual(setupChanges(visitor, DRAFT({ setup: { household_role: "household" } })), { household_role: "household" });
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

test("a minor with two caretakers: choosing a caretaker is what gives consent responsibility, and nothing else", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [
      CARETAKER({ operations: CONSENT, consent_responsibility: true, delegated_authority: "established" }),
      // An earlier caretaker, assigned before DL-235, holds no grant: a visible gap with one fix.
      CARETAKER({ relationship_id: "relationship~2", person_id: "robin", name: "Robin" }),
    ],
    candidates: [{ person_id: "kim", name: "Kim" }],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /<fieldset class="care-choices"><legend class="visually-hidden">Caretakers for Sam &lt;b&gt;<\/legend>/);
  assert.match(view, /data-caretaker="alex" data-standing="true" data-authority="established"><label class="care-permission" for="care-select-alex"><input type="checkbox" id="care-select-alex" data-care-select="alex" data-person-id="sam" checked> <span class="setup-value">Alex<\/span><\/label> <span class="subject-meta">Manages Voice Identity consent<\/span>/);
  assert.match(view, /data-caretaker="robin" data-standing="true" data-authority="not_established"><label[^>]*><input type="checkbox" id="care-select-robin" data-care-select="robin" data-person-id="sam" checked> <span class="setup-value">Robin<\/span><\/label> <span class="subject-meta">Doesn&#39;t manage consent yet<\/span> <button type="button" class="button outlined" data-action="care-grant" data-relationship-id="relationship~2" data-person-id="sam" aria-label="Give Robin responsibility for Voice Identity consent">Give consent responsibility<\/button>/);
  assert.ok(!view.includes('data-relationship-id="relationship~1" data-person-id="sam" aria-label="Give'), "Alex already manages it");
  // No separate permission step: no per-operation boxes, and unbuilt operations are never offered.
  assert.ok(!view.includes("data-care-op"), "no permission-selection step");
  assert.ok(!view.includes("data-care-add-op"));
  assert.ok(!view.includes("manage_enrollment") && !view.includes("request_voiceprint_removal"));
  assert.match(view, /data-care-assignment>A caretaker you choose manages this Person&#39;s Voice Identity consent: giving, declining and withdrawing it\. They can also see and change everything on this page except the role and minor\./);
  assert.match(view, /data-care-later>Managing voice enrollment and asking to remove a Voiceprint aren&#39;t part of it yet/);
  // Kim may be chosen, and is not ticked.
  assert.match(view, /data-candidate="kim"><label class="care-permission" for="care-select-kim"><input type="checkbox" id="care-select-kim" data-care-select="kim" data-person-id="sam"> <span class="setup-value">Kim<\/span><\/label><\/li>/);
  assert.ok(!view.includes("data-care-gap"), "a caretaker who can act is not a gap");
});

test("ticking a Person adds them as a caretaker once saved; unticking a caretaker removes them", () => {
  const care = ADMIN_CARE({
    setup: SETUP({ minor: true, caretaker_required: true }),
    caretakers: [CARETAKER({ operations: CONSENT, consent_responsibility: true, delegated_authority: "established" })],
    candidates: [{ person_id: "kim", name: "Kim" }, { person_id: "lee", name: "Lee" }],
  });
  const draft = DRAFT({ selected: { kim: true, lee: true, alex: false } });
  assert.deepEqual(careDirty(care, draft), ["remove:relationship~1", "add:kim", "add:lee"]);
  const view = renderPersonSetup(PERSON(care), { isAdmin: true, care: { personId: "sam", pending: false, error: null, draft } }).value;
  assert.match(view, /data-care-select="kim" data-person-id="sam" checked> <span class="setup-value">Kim<\/span><\/label> <span class="subject-meta">Will manage Voice Identity consent once saved<\/span>/);
  assert.match(view, /data-care-select="alex" data-person-id="sam"> <span class="setup-value">Alex/);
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
  assert.match(view, /data-care-gap>No one can enroll this Person&#39;s voice until a caretaker is assigned\./);
  // Giving the earlier caretaker responsibility is an unsaved change until Save.
  assert.deepEqual(careDirty(care, DRAFT({ rows: { "relationship~1": CONSENT } })), ["row:relationship~1"]);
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
      CARETAKER({ standing: false, inactive_reason: "caretaker_role_not_eligible" }),
      CARETAKER({ relationship_id: "relationship~3", person_id: "jo", name: "Jo", standing: false, inactive_reason: "caretaker_minor" }),
      CARETAKER({ relationship_id: "relationship~0", person_id: "robin", name: "Robin", status: "revoked", standing: false, revoked_at: "2026-02-01T00:00:00+00:00", revoked_basis: "revoked" }),
    ],
  });
  const view = renderPersonSetup(PERSON(care), { isAdmin: true }).value;
  assert.match(view, /data-standing="false" data-authority="not_established">.*Alex<\/span><\/label> <span class="subject-meta">Not in effect: their role isn&#39;t eligible as caretaker/);
  assert.match(view, /Jo<\/span><\/label> <span class="subject-meta">Not in effect: a minor can&#39;t be a caretaker of a Person/);
  assert.match(view, /data-care-gap>No one can enroll this Person&#39;s voice until a caretaker is assigned/);
  assert.match(view, /Earlier caretakers.*data-caretaker-earlier="robin"><span class="setup-value">Robin<\/span> <span class="subject-meta">Removed /s);
  assert.ok(!view.includes('data-care-select="robin"'), "a removed caretaker is history, not a choice");
  const empty = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true }).value;
  assert.match(empty, /data-care-no-candidates>No one else can be chosen\. A caretaker is another Person whose role is eligible as caretaker in Entire Home &gt; Setup, and who isn&#39;t a minor\./);
});

test("the Person sees their own care read only; another viewer sees no card at all", () => {
  const care = CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const own = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.match(own, /Only an administrator changes the role and minor\./);
  assert.match(own, /data-care-managed>A caretaker or an administrator looks after this page for you/);
  assert.match(own, /data-caretaker="alex"/);
  assert.ok(!own.includes('data-action="care-'), "no change controls for the Person themself");
  const other = renderPersonSetup(PERSON(undefined), { isAdmin: false }).value;
  assert.ok(!other.includes("person-care-title"));
  assert.ok(!other.includes("data-care"));
});

test("DL-262: the Person or a caretaker changes caretakers; the Role and Minor stay an administrator's", () => {
  const care = ADMIN_CARE({ can_change: true, can_choose_caretakers: true, candidates: [{ person_id: "kim", name: "Kim" }] });
  const own = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false }).value;
  assert.match(own, /data-care-role>Guest/);
  assert.match(own, /data-care-minor="false">No/);
  assert.ok(!own.includes("data-care-role-select") && !own.includes('type="radio"'));
  assert.match(own, /data-care-select="kim"/);
  assert.match(own, /data-care-first>Once you have a caretaker, they or an administrator look after this page/);
  const draft = DRAFT({ selected: { kim: true } });
  const chosen = renderPersonSetup(PERSON(care, { is_self: true }), { isAdmin: false, care: { personId: "sam", pending: false, error: null, draft } }).value;
  assert.match(chosen, /class="button accent" data-action="care-save"/);
  const caretaker = renderPersonSetup(PERSON({ ...care, setup: SETUP({ requires_caretaker: true }) }), { isAdmin: false }).value;
  assert.match(caretaker, /This Person&#39;s role, whether/);
  assert.match(caretaker, /data-care-select="kim"/);
  assert.ok(!caretaker.includes("data-care-first") && !caretaker.includes("data-care-managed"));
  assert.ok(!caretaker.includes("data-care-clear-mark"), "the earlier mark is an administrator's to clear");
  // A Minor nobody looks after does their own page, except choosing a caretaker (DL-264).
  const minor = { ...care, can_choose_caretakers: false, setup: SETUP({ minor: true, caretaker_required: true }) };
  const alone = renderPersonSetup(PERSON(minor, { is_self: true }), { isAdmin: false }).value;
  assert.match(alone, /data-care-managed>You look after this page yourself, except your role, minor and caretakers/);
  assert.ok(!alone.includes("data-care-select"));
});

test("the Overview names the role and each caretaker; a busy or refused change says so", () => {
  const care = CARE({ setup: SETUP({ minor: true, caretaker_required: true }), caretakers: [CARETAKER()] });
  const overview = renderPersonOverview(PERSON(care)).value;
  assert.match(overview, /data-care-minor>Yes/);
  assert.match(overview, new RegExp(`<span>Caretaker</span></dt><dd><ul[^>]*data-care-people><li><a href="/htbw/people/${CARETAKER().person_id}" data-nav>${CARETAKER().name}</a></li></ul>`));
  const none = renderPersonOverview(PERSON(CARE())).value;
  assert.match(none, /data-care-role>/);
  assert.ok(!none.includes("data-care-minor") && !none.includes("data-care-people"), "only what is set");
  // An adult with a caretaker: having one is what says it.
  const adult = CARE({ setup: SETUP({ caretaker_required: true }), caretakers: [CARETAKER()] });
  assert.match(renderPersonOverview(PERSON(adult)).value, /data-care-people/);
  const busy = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true, care: { personId: "sam", pending: true, error: null } }).value;
  assert.match(busy, /data-care-role-select data-person-id="sam" aria-label="Role" disabled>/);
  assert.match(busy, /value="yes" data-care-minor data-person-id="sam" disabled>/);
  assert.match(busy, /role="status" class="subject-meta">Saving…/);
  const refused = renderPersonSetup(PERSON(ADMIN_CARE()), { isAdmin: true, care: { personId: "sam", pending: false, error: "caretaker_minor" } }).value;
  assert.match(refused, /role="alert" data-care-error>A minor can&#39;t be a caretaker of a Person\./);
});

test("a Person who needs a caretaker can't enroll alone, but can still delete", () => {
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
      voice_identity: { blocker: "caretaker_required", consent, enrollment: { available: false, allowed: false, blocker: "caretaker_required" } },
    }),
    { isAdmin: false },
  ).value;
  assert.match(view, /data-consent-caretaker>A caretaker does Voice Enrollment with you/);
  assert.match(view, /data-action="voice-enroll"[^>]* disabled/);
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
  assert.match(overview, /<span>Caretaker of<\/span><\/dt><dd><ul[^>]*><li><a href="\/htbw\/people\/sam2" data-nav>Sam&#39;s brother<\/a><\/li><\/ul><span class="setup-value">Animal/);
  const plain = renderPersonOverview(PERSON(CARE()), { isAdmin: true }).value;
  assert.ok(!plain.includes("Caretaker of"));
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
    actions: ["grant"],
    recordings: "delete",
    delegated: true,
    decided_by: null,
  };
  const view = renderPersonSetup(PERSON(null, { voice_identity: { blocker: null, consent, enrollment: { available: true, allowed: true, blocker: null } } }), { isAdmin: false }).value;
  assert.match(view, /Sam &lt;b&gt;&#39;s consent/);
  assert.match(view, /data-consent="not_given">Not decided yet\./);
  // The disclosure in the Person's name is the enrollment dialog's first screen (DL-263).
  assert.match(view, /class="button accent" data-action="voice-enroll" data-person-id="sam" data-for-name="Sam &lt;b&gt;">Voice Enrollment</);
  assert.ok(!view.includes("voice-consent"), "no separate consent choice is offered");
  // Without the backend's delegated consent there is nothing: no state and no buttons.
  const none = renderPersonSetup(PERSON(null), { isAdmin: false }).value;
  assert.ok(!none.includes("data-consent"));
});
