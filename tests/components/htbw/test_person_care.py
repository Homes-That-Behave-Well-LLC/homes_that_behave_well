"""WP-21 Person Setup: Role, Minor, caretakers and consent (DL-231 to DL-234).

Person Setup attributes and ``caretaker_of`` relationships are held in the Person partition
of ``htbw.household``; only a Home Assistant administrator changes them. A relationship
records accountability and scope, never authority: delegated consent also needs a DL-57
grant naming the operation, which an administrator issues in the same workflow (DL-233),
and a Person whose consent is caretaker-managed (a Minor, or a Person with an active
caretaker, DL-234) does not give or decline consent alone. A Minor is never a caretaker of
another Person (DL-234). Caretaker
is derived from active assignments, never a flag, and a Person may receive care and
provide it (DL-232 clauses 1 and 2). Consent belongs to the Person: a caretaker's
decision is recorded as theirs on the Person's one record, and changing caretakers
changes who may act, never the consent (clauses 3 and 4).

The delegated-consent tests issue real grants through the administrator workflow and
read them back from ``htbw.trust``. Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.consent import (
    ConsentDecision,
    ConsentError,
    ConsentState,
    apply_decision,
    find,
    records,
)
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.delegated_access import grants as grant_records
from custom_components.htbw.household_roles import caretaker_eligible_roles
from custom_components.htbw.person_lifecycle import (
    DelegationRefused,
    async_decide,
    async_reconcile_removed_people,
    async_set_caretaker_operations,
)
from custom_components.htbw.person_setup import (
    CareInactiveReason,
    PersonSetup,
    PersonSetupError,
    apply_assignment,
    apply_revocation,
    apply_setup,
    caretaker_assignments,
    caretaker_managed,
    inactive_reason,
    is_caretaker,
    people_setup,
    relationships,
)
from custom_components.htbw.storage import records_from_content
from custom_components.htbw.voice_enrollment import (
    EnrollmentBlocker,
    evaluate_enrollment_readiness,
)
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CARETAKER_PERMISSIONS,
    COMMAND_CARETAKER_REVOKE,
    COMMAND_PEOPLE_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
    COMMAND_VOICE_CONSENT,
    COMMAND_VOICE_RETRY,
)

from .access_review import confirming
from .test_contract_d import DELETE_URL, FakeApp
from .test_person_setup import _household, _person, _ws
from .test_voice_identity import READY, URL, _branch

SELF = "synthetic_a"
OTHER = "synthetic_b"
THIRD = "synthetic_c"
AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"
ELIGIBLE = frozenset({"household"})


# The records themselves (pure) ---------------------------------------------------------
def _set(content: dict[str, Any], person: str, **changes: Any) -> PersonSetup:
    return apply_setup(content, person_id=person, changes=changes, actor=ACTOR, at=AT)


def _assign(content: dict[str, Any], subject: str, caretaker: str) -> str:
    return apply_assignment(
        content,
        subject_id=subject,
        caretaker_id=caretaker,
        scopes=["voice_identity"],
        actor=ACTOR,
        at=AT,
    )


def _family() -> dict[str, Any]:
    """OTHER is a minor; SELF and THIRD hold the Household role."""
    content: dict[str, Any] = {}
    _set(content, OTHER, minor=True)
    _set(content, SELF, household_role="household")
    _set(content, THIRD, household_role="household")
    return content


def test_designations_are_explicit_and_minor_implies_the_caretaker_requirement() -> None:
    """Role and Minor are explicit; nothing is designated by default (DL-231, DL-234)."""
    content: dict[str, Any] = {}
    assert people_setup(content) == {}
    minor = _set(content, OTHER, minor=True)
    assert minor.caretaker_required and not minor.requires_caretaker
    # Who changed it, and when, is recorded with the designation.
    assert content["people"][OTHER]["changed"] == {"at": AT, "actor": ACTOR}
    # Leaving Minor status ends the requirement; nothing else is changed.
    assert not _set(content, OTHER, minor=False).caretaker_required
    # Only approved Role values; no invented one, and no inferred field.
    for invalid in ({"household_role": "owner"}, {"minor": "yes"}, {"date_of_birth": "x"}, {}):
        with pytest.raises(PersonSetupError, match="invalid_setup"):
            _set(content, OTHER, **invalid)
    # No separate Needs a Caretaker step: the earlier mark can never be set again.
    with pytest.raises(PersonSetupError, match="invalid_setup"):
        _set(content, THIRD, requires_caretaker=True)
    assert THIRD not in people_setup(content)


def test_having_a_caretaker_is_what_makes_consent_caretaker_managed() -> None:
    """DL-234: a Minor, an active caretaker assignment, or the earlier stored mark."""
    content = _family()
    setups = people_setup(content)
    assert caretaker_managed(setups, relationships(content), OTHER), "a Minor"
    assert not caretaker_managed(setups, relationships(content), THIRD)
    # An adult with no designation is given a caretaker: assigning is enough.
    key = _assign(content, THIRD, SELF)
    assert caretaker_managed(people_setup(content), relationships(content), THIRD)
    # Responsibility for an animal never makes the animal's carer caretaker-managed.
    _responsible_for(content, "animal", "synthetic_dog", SELF)
    assert not caretaker_managed(people_setup(content), relationships(content), SELF)
    # Removing the last caretaker ends it; the record is kept.
    apply_revocation(content, key=key, actor=ACTOR, at=AT)
    assert not caretaker_managed(people_setup(content), relationships(content), THIRD)
    # The earlier stored mark is still honoured, so nothing loosens by itself, until an
    # administrator clears it.
    content["people"][THIRD] = {
        "household_role": "household",
        "minor": False,
        "requires_caretaker": True,
    }
    assert caretaker_managed(people_setup(content), relationships(content), THIRD)
    _set(content, THIRD, requires_caretaker=False)
    assert not caretaker_managed(people_setup(content), relationships(content), THIRD)


def test_a_person_may_have_several_caretakers_each_explicitly_assigned() -> None:
    content = _family()
    first = _assign(content, OTHER, SELF)
    second = _assign(content, OTHER, THIRD)
    records = relationships(content)
    assert {r.key for r in records} == {first, second}
    for record in records:
        assert record.subject_id == OTHER and record.active
        assert record.caretaker_role == "household"
        assert record.scopes == ("voice_identity",)
        assert record.assigned == {"at": AT, "actor": ACTOR}
        assert record.revoked is None
    stored = content["relationships"][first]
    # Stable Person identifiers only: no display name is stored.
    assert stored["subject"] == {"kind": "person", "id": OTHER}
    assert stored["caretaker"] == SELF


@pytest.mark.parametrize(
    ("subject", "caretaker", "code"),
    [
        (OTHER, OTHER, "self_assignment"),
        (OTHER, "synthetic_d", "caretaker_role_not_eligible"),
        (SELF, OTHER, "caretaker_role_not_eligible"),
        (SELF, "synthetic_minor", "caretaker_minor"),
    ],
)
def test_invalid_assignments_are_refused(subject: str, caretaker: str, code: str) -> None:
    content = _family()
    # A Minor with the Household role is still not a caretaker of a Person (DL-234).
    _set(content, "synthetic_minor", household_role="household", minor=True)
    before = repr(content)
    with pytest.raises(PersonSetupError, match=code):
        _assign(content, subject, caretaker)
    assert repr(content) == before


def _responsible_for(content: dict[str, Any], kind: str, subject: str, caretaker: str) -> str:
    """An animal or asset assignment, as Stewardship would record it (no Core command)."""
    key = f"relationship~{kind}{subject}{caretaker}"
    content.setdefault("relationships", {})[key] = {
        "type": "caretaker_of",
        "subject": {"kind": kind, "id": subject},
        "caretaker": caretaker,
        "caretaker_role": None,
        "scopes": [],
        "status": "active",
        "assigned": {"at": AT, "actor": ACTOR},
        "revoked": None,
    }
    return key


def test_a_person_who_receives_care_may_also_provide_it_and_duplicates_are_refused() -> None:
    """DL-232 clause 2: Requires Caretaker never bars a Person's own responsibilities."""
    content = _family()
    _assign(content, OTHER, SELF)
    with pytest.raises(PersonSetupError, match="already_assigned"):
        _assign(content, OTHER, SELF)
    # THIRD receives care and is also assigned as a caretaker: both are valid.
    _assign(content, THIRD, SELF)
    key = _assign(content, OTHER, THIRD)
    record = next(r for r in relationships(content) if r.key == key)
    present = {SELF, OTHER, THIRD}.__contains__
    assert inactive_reason(record, people_setup(content), present, ELIGIBLE) is None
    # The minor (OTHER) is responsible for the household dog and an asset.
    _responsible_for(content, "animal", "synthetic_dog", OTHER)
    _responsible_for(content, "asset", "synthetic_bike", OTHER)
    assert {r.subject_kind for r in caretaker_assignments(relationships(content), OTHER)} == {
        "animal",
        "asset",
    }
    with pytest.raises(PersonSetupError, match="invalid_setup"):
        apply_assignment(
            content, subject_id=OTHER, caretaker_id=SELF, scopes=["finance"], actor=ACTOR, at=AT
        )


def test_caretaker_status_is_derived_from_active_assignments_only() -> None:
    """DL-232 clause 1: no caretaker flag; it starts and ends with active assignments."""
    content = _family()
    # Neither the Household role nor any designation makes a caretaker, and no flag exists.
    assert not is_caretaker(relationships(content), SELF)
    with pytest.raises(PersonSetupError, match="invalid_setup"):
        _set(content, SELF, is_caretaker=True)
    key = _assign(content, OTHER, SELF)
    assert is_caretaker(relationships(content), SELF)
    assert not is_caretaker(relationships(content), OTHER)
    apply_revocation(content, key=key, actor=ACTOR, at=AT)
    assert not is_caretaker(relationships(content), SELF)
    # Responsibility for an animal alone makes a caretaker too; the record stays valid.
    dog = _responsible_for(content, "animal", "synthetic_dog", OTHER)
    assert is_caretaker(relationships(content), OTHER)
    apply_revocation(content, key=dog, actor=ACTOR, at=AT)
    assert not is_caretaker(relationships(content), OTHER)
    # An animal assignment never carries a Household role or a Voice Identity scope.
    bad = {**content["relationships"][dog], "scopes": ["voice_identity"]}
    with pytest.raises(ValueError, match="caretaker relationship"):
        relationships({"relationships": {dog: bad}})


def test_revoking_one_caretaker_leaves_the_others_and_keeps_the_evidence() -> None:
    content = _family()
    first = _assign(content, OTHER, SELF)
    second = _assign(content, OTHER, THIRD)
    apply_revocation(content, key=first, actor=ACTOR, at="2026-02-01T00:00:00+00:00")
    by_key = {r.key: r for r in relationships(content)}
    assert not by_key[first].active
    assert by_key[first].revoked == {
        "at": "2026-02-01T00:00:00+00:00",
        "actor": ACTOR,
        "basis": "revoked",
    }
    assert by_key[first].assigned == {"at": AT, "actor": ACTOR}
    assert by_key[second].active and by_key[second].revoked is None
    with pytest.raises(PersonSetupError, match="no_relationship"):
        apply_revocation(content, key=first, actor=ACTOR, at=AT)
    # A revoked caretaker may be assigned again, as a new relationship with its own record.
    third = _assign(content, OTHER, SELF)
    assert third not in (first, second)


def test_standing_is_checked_live_and_never_preserved_without_its_basis() -> None:
    content = _family()
    key = _assign(content, OTHER, SELF)
    record = next(r for r in relationships(content) if r.key == key)
    present = {SELF, OTHER, THIRD}

    def reason() -> CareInactiveReason | None:
        return inactive_reason(
            record, people_setup(content), present.__contains__, caretaker_eligible_roles(content)
        )

    assert reason() is None
    # No role saved is the Guest role, which is not eligible by default (DL-237).
    _set(content, SELF, household_role=None)
    assert reason() is CareInactiveReason.CARETAKER_ROLE_NOT_ELIGIBLE
    _set(content, SELF, household_role="household")
    # The relationship itself says OTHER has a caretaker, Minor or not (DL-234).
    _set(content, OTHER, minor=False)
    assert reason() is None
    # A caretaker who becomes a Minor has no standing for a Person (DL-234).
    _set(content, SELF, minor=True)
    assert reason() is CareInactiveReason.CARETAKER_MINOR
    _set(content, SELF, minor=False)
    present.discard(SELF)
    assert reason() is CareInactiveReason.PERSON_MISSING


def test_the_household_store_reads_the_person_partition_whole_or_not_at_all() -> None:
    content = _family()
    _assign(content, OTHER, SELF)
    assert records_from_content(content) == []
    broken = {**content, "people": {OTHER: {"minor": "yes"}}}
    with pytest.raises(ValueError, match="designation"):
        records_from_content(broken)
    key = next(iter(content["relationships"]))
    self_care = {
        **content,
        "relationships": {key: {**content["relationships"][key], "caretaker": OTHER}},
    }
    with pytest.raises(ValueError, match="caretaker relationship"):
        records_from_content(self_care)


def _caretaker_decision(
    content: dict[str, Any], decision: ConsentDecision, caretaker: str, at: str = AT
) -> str:
    return apply_decision(
        content,
        person_id=OTHER,
        decision=decision,
        actor=f"user-of-{caretaker}",
        at=at,
        basis="caretaker",
        authority={
            "relationship": f"relationship~{caretaker}",
            "caretaker": caretaker,
            "grant": f"grant~{caretaker}",
        },
    )


def test_a_caretakers_decision_is_theirs_on_the_persons_one_record() -> None:
    """DL-232 clause 3, BW-REQ-1215: the consent is the Person's, the action the caretaker's."""
    content: dict[str, Any] = {}
    key = _caretaker_decision(content, ConsentDecision.GRANT, SELF)
    record = find(content, OTHER)
    assert record is not None and record.state is ConsentState.GRANTED
    assert record.person_id == OTHER
    granted = record.history[-1]
    assert granted["acting"] == "caretaker" and granted["basis"] == "caretaker"
    assert granted["authority"] == {
        "relationship": f"relationship~{SELF}",
        "caretaker": SELF,
        "grant": f"grant~{SELF}",
    }
    assert record.decided_by == {"acting": "caretaker", "caretaker": SELF}
    # Another caretaker acts on the same record, through the same lifecycle.
    assert _caretaker_decision(content, ConsentDecision.WITHDRAW, THIRD, "later") == key
    assert len(records(content)) == 1
    record = find(content, OTHER)
    assert record is not None and record.state is ConsentState.WITHDRAWN
    assert [e["authority"]["caretaker"] for e in record.history] == [SELF, THIRD]
    assert record.deletion is not None and record.deletion["trigger"] == "withdrawal"
    # A caretaker's action always names its authority, and the Person's own never does.
    with pytest.raises(ConsentError, match="authority_mismatch"):
        apply_decision(
            content,
            person_id=OTHER,
            decision=ConsentDecision.GRANT,
            actor="x",
            at=AT,
            basis="caretaker",
        )
    own = apply_decision({}, person_id=SELF, decision=ConsentDecision.GRANT, actor="x", at=AT)
    assert own.startswith("consent~")


def test_a_person_who_requires_a_caretaker_is_never_enrolled_on_their_own_consent() -> None:
    readiness = evaluate_enrollment_readiness(**READY, caretaker_required=True)
    assert readiness.blocker is EnrollmentBlocker.CARETAKER_REQUIRED


# Through the panel ----------------------------------------------------------------------
@pytest.fixture
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    fake = FakeApp(people=[], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


async def _family_household(hass: HomeAssistant, tmp_path: Path, user: MockUser) -> MockConfigEntry:
    entry = await _household(hass, tmp_path, user)
    _person(hass, THIRD, None)
    return entry


async def _get(client: Any, person_id: str) -> dict[str, Any]:
    response = await _ws(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert response["success"], response
    person: dict[str, Any] = response["result"]
    return person


async def _setup_update(client: Any, person_id: str, **changes: Any) -> dict[str, Any]:
    message = {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, **changes}
    return await confirming(_ws, client, message)


def _household_content(entry: MockConfigEntry) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[STORE_HOUSEHOLD].document["content"]
    return content


async def test_an_administrator_designates_and_assigns_caretakers(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)

    person = await _get(client, OTHER)
    assert person["care"]["setup"] == {
        "household_role": None,
        "minor": False,
        "requires_caretaker": False,
        "caretaker_required": False,
    }
    # The Role values come from the household's Role registry (DL-235): the seeded
    # Household and Guest roles, by stable identifier, with no name of their own yet.
    assert person["care"]["roles"] == [
        {"role_id": "household", "name": None, "caretaker_eligible": True},
        {"role_id": "guest", "name": None, "caretaker_eligible": False},
    ]
    # No role saved is the Guest role (DL-237).
    assert person["care"]["default_role"] == "guest"
    assert person["care"]["candidates"] == []

    for subject, changes in ((OTHER, {"minor": True}), (SELF, {"household_role": "household"})):
        response = await _setup_update(client, subject, **changes)
        assert response["success"], response
    await _setup_update(client, THIRD, household_role="household")
    person = await _get(client, OTHER)
    assert [c["person_id"] for c in person["care"]["candidates"]] == [SELF, THIRD]
    # A Minor is never offered, nor accepted, as a caretaker of a Person (DL-234).
    await _setup_update(client, THIRD, minor=True)
    assert [c["person_id"] for c in (await _get(client, OTHER))["care"]["candidates"]] == [SELF]
    refused = await _ws(
        client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": THIRD}
    )
    assert refused["error"]["code"] == "caretaker_minor"
    await _setup_update(client, THIRD, minor=False)

    for caretaker in (SELF, THIRD):
        assigned = await _ws(
            client,
            {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": caretaker},
        )
        assert assigned["success"], assigned
    care = assigned["result"]["care"]
    assert [c["person_id"] for c in care["caretakers"]] == [SELF, THIRD]
    for caretaker in care["caretakers"]:
        assert caretaker["standing"] is True
        assert caretaker["scopes"] == ["voice_identity"]
        # The assignment is the consent responsibility (DL-235): its DL-57 grant for the
        # consent operations was issued in the same save.
        assert caretaker["consent_responsibility"] is True
        assert caretaker["delegated_authority"] == "established"
    assert care["candidates"] == []
    # The caretaker's own page shows whom they care for (one record set, DL-71).
    mine = (await _get(client, SELF))["care"]["caretaker_of"]
    assert [c["person_id"] for c in mine] == [OTHER]
    # The actor is recorded in the Store, and no user identifier is ever returned.
    stored = list(_household_content(entry)["relationships"].values())
    assert {r["assigned"]["actor"] for r in stored} == {hass_admin_user.id}
    assert hass_admin_user.id not in str(assigned)

    # Revoke one caretaker: the other keeps its standing.
    first = care["caretakers"][0]["relationship_id"]
    revoked = await _ws(
        client,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": OTHER, "relationship_id": first},
    )
    assert revoked["success"], revoked
    caretakers = {c["person_id"]: c for c in revoked["result"]["care"]["caretakers"]}
    assert caretakers[SELF]["status"] == "revoked" and caretakers[SELF]["standing"] is False
    assert caretakers[SELF]["revoked_basis"] == "revoked"
    assert caretakers[THIRD]["status"] == "active" and caretakers[THIRD]["standing"] is True

    # The administrator's own Person (SELF) is no longer a caretaker: refused.
    proxy = await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "grant"}
    )
    assert proxy["error"]["code"] == "proxy_not_established"


async def test_a_person_who_requires_a_caretaker_does_not_consent_alone(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-234: having a caretaker is what makes an adult's consent caretaker-managed."""
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    granted = await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": SELF, "decision": "grant"}
    )
    assert granted["success"], granted

    # The earlier Needs a Caretaker step is gone: it can't be set.
    marked = await _setup_update(client, SELF, requires_caretaker=True)
    assert marked["error"]["code"] == "invalid_setup"
    # An adult with no designation is given a caretaker; nothing else is needed first.
    await _setup_update(client, THIRD, household_role="household")
    assigned = await _ws(
        client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": SELF, "caretaker_id": THIRD}
    )
    assert assigned["success"], assigned
    relationship = assigned["result"]["care"]["caretakers"][0]["relationship_id"]
    assert assigned["result"]["care"]["setup"]["caretaker_required"] is True
    voice = assigned["result"]["voice_identity"]
    # Their earlier consent is kept as recorded, but it no longer opens enrollment, and
    # only withdrawal (which only stops processing) is offered.
    assert voice["consent"]["state"] == "granted"
    assert voice["consent"]["caretaker_required"] is True
    assert voice["consent"]["actions"] == ["withdraw"]
    assert voice["blocker"] == EnrollmentBlocker.CARETAKER_REQUIRED.value

    withdrawn = await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": SELF, "decision": "withdraw"}
    )
    assert withdrawn["success"], withdrawn
    refused = await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": SELF, "decision": "grant"}
    )
    assert refused["error"]["code"] == "caretaker_required"

    # Removing the last caretaker restores self-managed consent; the consent itself is
    # whatever the Person's record says.
    removed = await _ws(
        client,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": SELF, "relationship_id": relationship},
    )
    assert removed["result"]["voice_identity"]["consent"]["actions"] == ["grant"]

    # The earlier stored mark (written before DL-234) is still honoured until an
    # administrator clears it.
    def _earlier_mark(content: dict[str, Any]) -> None:
        content.setdefault("people", {})[SELF] = {
            "household_role": None,
            "minor": False,
            "requires_caretaker": True,
        }

    stored = await entry.runtime_data.stores.stores[STORE_HOUSEHOLD].async_commit(_earlier_mark)
    assert stored.verified
    person = await _get(client, SELF)
    assert person["care"]["setup"]["requires_caretaker"] is True
    assert person["voice_identity"]["consent"]["actions"] == []
    cleared = await _setup_update(client, SELF, requires_caretaker=False)
    assert cleared["result"]["voice_identity"]["consent"]["actions"] == ["grant"]


async def test_only_an_administrator_changes_person_setup_and_others_see_nothing(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    hass_read_only_access_token: str,
) -> None:
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    await _setup_update(admin, OTHER, minor=True)
    await _setup_update(admin, SELF, household_role="household")
    before = repr(_household_content(entry))

    reader = await hass_ws_client(hass, hass_read_only_access_token)
    for message in (
        {"type": COMMAND_SETUP_UPDATE, "person_id": OTHER, "minor": False},
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": SELF},
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": OTHER, "relationship_id": "x"},
    ):
        response = await _ws(reader, message)
        assert not response["success"]
        assert response["error"]["code"] in {"unauthorized", "not_authorized"}
    assert repr(_household_content(entry)) == before
    # Whether a Person is a minor, and who cares for them, is not shown to other users.
    assert "care" not in await _get(reader, OTHER)

    for bad in (
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": OTHER},
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": "nobody"},
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": OTHER, "relationship_id": "nobody"},
    ):
        response = await _ws(admin, bad)
        assert not response["success"]
        assert response["error"]["code"] in {"self_assignment", "no_such_person", "no_relationship"}
    assert repr(_household_content(entry)) == before


async def test_a_person_deleted_in_home_assistant_ends_their_caretaker_relationships(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _setup_update(client, OTHER, minor=True)
    for caretaker in (SELF, THIRD):
        await _setup_update(client, caretaker, household_role="household")
        await _ws(
            client,
            {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": caretaker},
        )

    registry = er.async_get(hass)
    registry.async_remove(f"person.{THIRD}")
    hass.states.async_remove(f"person.{THIRD}")
    await hass.async_block_till_done()
    await async_reconcile_removed_people(hass, entry)

    records = {r.caretaker_id: r for r in relationships(_household_content(entry))}
    assert not records[THIRD].active
    assert records[THIRD].revoked is not None
    assert records[THIRD].revoked["basis"] == "person_removed"
    assert records[THIRD].revoked["actor"] == "home_assistant"
    assert records[SELF].active


# Caretaker-managed consent (DL-232) -----------------------------------------------------
DAD = "synthetic_dad"
MOM = "synthetic_mom"
UNCLE = "synthetic_uncle"


async def _member(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, person_id: str
) -> tuple[MockUser, Any]:
    """A non-administrator household user linked to their own Person, and their client."""
    user = MockUser(name=person_id).add_to_hass(hass)
    _person(hass, person_id, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return user, await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


async def _permit(admin: Any, relationship_id: str, *operations: str) -> dict[str, Any]:
    """An administrator sets the operations one caretaker holds (DL-233)."""
    response = await _ws(
        admin,
        {
            "type": COMMAND_CARETAKER_PERMISSIONS,
            "person_id": OTHER,
            "relationship_id": relationship_id,
            "operations": list(operations),
        },
    )
    assert response["success"], response
    return response["result"]


def _trust(entry: MockConfigEntry) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[STORE_TRUST].document["content"]
    return content


def _consent_record(entry: MockConfigEntry) -> Any:
    return find(entry.runtime_data.stores.stores[STORE_TRUST].document["content"], OTHER)


async def _refusal(
    hass: HomeAssistant, entry: MockConfigEntry, user: MockUser, decision: ConsentDecision
) -> str:
    with pytest.raises(DelegationRefused) as refused:
        await async_decide(hass, entry, user, OTHER, decision)
    return refused.value.reason


async def test_changing_caretakers_changes_authority_never_the_consent(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-232 clauses 3 to 5 with DL-233 grants: the Dad-to-Mom scenario, on the server."""
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    dad_user, dad = await _member(hass, hass_ws_client, DAD)
    mom_user, mom = await _member(hass, hass_ws_client, MOM)
    uncle_user, uncle = await _member(hass, hass_ws_client, UNCLE)
    await _setup_update(admin, OTHER, minor=True)
    for member in (DAD, MOM, UNCLE, SELF):
        await _setup_update(admin, member, household_role="household")
    assigned = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": DAD}
    )
    dad_relationship = assigned["result"]["care"]["caretakers"][0]["relationship_id"]

    # Assigning Dad made him responsible for the consent (DL-235): his grant exists.
    (dad_grant,) = grant_records(_trust(entry))
    assert dad_grant.grantee_id == DAD
    assert set(dad_grant.operations) == {"provide_consent", "withdraw_consent"}

    # Dad, the current caretaker with a grant, sees the controls and gives consent.
    voice = (await _get(dad, OTHER))["voice_identity"]
    assert voice["consent"]["delegated"] is True
    assert voice["consent"]["actions"] == ["grant", "decline"]
    granted = await _ws(
        dad, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "grant"}
    )
    assert granted["success"], granted
    decided_by = granted["result"]["voice_identity"]["consent"]["decided_by"]
    assert decided_by == {"acting": "caretaker", "caretaker": DAD, "name": DAD}
    record = _consent_record(entry)
    assert record.state is ConsentState.GRANTED
    assert record.history[-1]["actor"] == dad_user.id
    assert record.history[-1]["authority"] == {
        "relationship": dad_relationship,
        "caretaker": DAD,
        "grant": dad_grant.key,
        "grant_version": dad_grant.version,
    }

    # Nobody else may act: an unrelated Household member, Mom (not yet assigned), the
    # administrator by that flag alone, and the minor through caretaker authority.
    assert await _refusal(hass, entry, uncle_user, ConsentDecision.WITHDRAW) == (
        "not_current_caretaker"
    )
    assert await _refusal(hass, entry, mom_user, ConsentDecision.WITHDRAW) == (
        "not_current_caretaker"
    )
    for client in (uncle, mom, admin):
        assert "consent" not in (await _get(client, OTHER))["voice_identity"]
    refused = await _ws(
        admin, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "withdraw"}
    )
    assert refused["error"]["code"] == "proxy_not_established"

    # The caretaker changes: Dad's assignment ends and Mom's begins.
    await _ws(
        admin,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": OTHER, "relationship_id": dad_relationship},
    )
    await _ws(admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": MOM})
    # The consent is unchanged: still granted, Dad's action kept, no deletion started.
    after = _consent_record(entry)
    assert after.state is ConsentState.GRANTED
    assert after.history == record.history and after.version == record.version
    assert after.deletion is None and app.deletes == []
    # Dad keeps no authority: his grant ended with his relationship, and is kept.
    (ended,) = [g for g in grant_records(_trust(entry)) if g.grantee_id == DAD]
    assert not ended.active and ended.revoked is not None
    assert ended.revoked["basis"] == "relationship_ended"
    assert await _refusal(hass, entry, dad_user, ConsentDecision.WITHDRAW) == (
        "not_current_caretaker"
    )
    assert "consent" not in (await _get(dad, OTHER))["voice_identity"]
    # Mom gains only what her own authority covers: her own new grant, which an
    # administrator narrows here to withdrawal alone (DL-233).
    mom_relationship = next(
        r.key
        for r in relationships(_household_content(entry))
        if r.active and r.caretaker_id == MOM
    )
    await _permit(admin, mom_relationship, "withdraw_consent")
    voice = (await _get(mom, OTHER))["voice_identity"]
    assert voice["consent"]["actions"] == ["withdraw"]
    assert voice["consent"]["decided_by"]["caretaker"] == DAD

    # Mom withdraws through the existing lifecycle; the App fails to delete, so the
    # deletion stays outstanding and is never shown as done.
    app.behaviour[OTHER] = "fail"
    withdrawn = await _ws(
        mom, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "withdraw"}
    )
    assert withdrawn["success"], withdrawn
    record = _consent_record(entry)
    assert record.state is ConsentState.WITHDRAWN
    assert record.deletion["status"] == "failed" and record.deletion["trigger"] == "withdrawal"
    assert app.deletes == [OTHER]
    assert [e["authority"]["caretaker"] for e in record.history] == [DAD, MOM]
    assert len(records(entry.runtime_data.stores.stores[STORE_TRUST].document["content"])) == 1
    # Consent is never silently reactivated: a new grant waits for confirmed deletion,
    # and Dad's old grant gives him nothing.
    await _permit(admin, mom_relationship, "provide_consent", "withdraw_consent")
    with pytest.raises(ConsentError, match="deletion_outstanding"):
        await async_decide(hass, entry, mom_user, OTHER, ConsentDecision.GRANT)
    assert await _refusal(hass, entry, dad_user, ConsentDecision.GRANT) == "not_current_caretaker"

    # Retrying the deletion stays the Person's own; a caretaker cannot.
    retried = await _ws(mom, {"type": COMMAND_VOICE_RETRY, "person_id": OTHER})
    assert not retried["success"]

    # Mom's authority ends with its basis: without the Household role she is refused.
    await _setup_update(admin, MOM, household_role=None)
    assert await _refusal(hass, entry, mom_user, ConsentDecision.GRANT) == "no_standing"
    # Nor as a Minor (DL-234); the Person's consent is never changed by either.
    await _setup_update(admin, MOM, household_role="household", minor=True)
    assert await _refusal(hass, entry, mom_user, ConsentDecision.WITHDRAW) == "no_standing"
    assert _consent_record(entry).state is ConsentState.WITHDRAWN
    # The minor still cannot give consent alone, and is never their own caretaker.
    child_user = MockUser(name="child").add_to_hass(hass)
    _person(hass, OTHER, child_user.id)
    with pytest.raises(ConsentError, match="caretaker_required"):
        await async_decide(hass, entry, child_user, OTHER, ConsentDecision.GRANT)


async def test_without_a_grant_no_caretaker_can_manage_consent_in_core(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """BW-REQ-2305: a current relationship whose grant was revoked is not authority."""
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    dad_user, dad = await _member(hass, hass_ws_client, DAD)
    await _setup_update(admin, OTHER, minor=True)
    await _setup_update(admin, DAD, household_role="household")
    assigned = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": DAD}
    )
    relationship = assigned["result"]["care"]["caretakers"][0]["relationship_id"]
    # An administrator removes every operation: the relationship stays, the grant ends.
    narrowed = await _permit(admin, relationship)
    assert narrowed["care"]["caretakers"][0]["consent_responsibility"] is False
    for decision in ConsentDecision:
        assert await _refusal(hass, entry, dad_user, decision) == "grant_not_established"
    assert "consent" not in (await _get(dad, OTHER))["voice_identity"]
    response = await _ws(
        dad, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "grant"}
    )
    assert response["error"]["code"] == "proxy_not_established"
    assert _consent_record(entry) is None


async def test_authority_is_checked_again_inside_the_write(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-232 clause 4: a grant revoked while the write waits is never used (DL-233)."""
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    dad_user, _ = await _member(hass, hass_ws_client, DAD)
    await _setup_update(admin, OTHER, minor=True)
    await _setup_update(admin, DAD, household_role="household")
    assigned = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": DAD}
    )
    relationship = assigned["result"]["care"]["caretakers"][0]["relationship_id"]
    stores = entry.runtime_data.stores
    commit = stores.async_commit
    revoked: list[bool] = []

    async def _revoked_first(key: str, change: Any, follow_ups: Any = ()) -> Any:
        # The administrator's revocation lands just before the consent write starts.
        if key == STORE_TRUST and not revoked:
            revoked.append(True)
            await async_set_caretaker_operations(
                hass, entry, hass_admin_user, OTHER, relationship, []
            )
        return await commit(key, change, follow_ups)

    monkeypatch.setattr(stores, "async_commit", _revoked_first)
    with pytest.raises(DelegationRefused) as refused:
        await async_decide(hass, entry, dad_user, OTHER, ConsentDecision.GRANT)
    assert refused.value.reason == "grant_not_established"
    assert revoked == [True]
    assert _consent_record(entry) is None


async def test_the_role_decides_who_may_be_a_caretaker_and_losing_it_changes_no_consent(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-237 (K, L, M, N): caretaker eligibility is the role's, checked live, server-side.

    A household-defined role can be made eligible; Household is not the only one. When a
    role stops being eligible, its holders' assignments give no standing at once, the
    record is kept, nothing transfers, and the subject Person's consent is unchanged.
    """
    entry = await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    dad_user, dad = await _member(hass, hass_ws_client, DAD)
    await _member(hass, hass_ws_client, MOM)
    await _setup_update(admin, OTHER, minor=True)
    # A Nanny role, eligible as caretaker, saved with the Roles card.
    saved = await _ws(
        admin,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "adds": {"new:1": "Nanny"},
            "eligibility": {"new:1": True},
        },
    )
    assert saved["success"], saved
    nanny = next(r for r in saved["result"]["roles"] if r["name"] == "Nanny")
    assert nanny["caretaker_eligible"] is True
    await _setup_update(admin, DAD, household_role=nanny["role_id"])
    # MOM has no role: the Guest role, not eligible, so she is not offered (default).
    candidates = [c["person_id"] for c in (await _get(admin, OTHER))["care"]["candidates"]]
    assert DAD in candidates and MOM not in candidates
    refused = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": MOM}
    )
    assert refused["error"]["code"] == "caretaker_role_not_eligible"
    assigned = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": DAD}
    )
    assert assigned["success"], assigned
    (relationship,) = [r for r in relationships(_household_content(entry)) if r.active]
    assert relationship.caretaker_role == nanny["role_id"]
    granted = await _ws(
        dad, {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "grant"}
    )
    assert granted["success"], granted
    record = _consent_record(entry)

    # The Nanny role stops being eligible: Dad's assignment gives no standing at once.
    saved = await confirming(
        _ws,
        admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "eligibility": {nanny["role_id"]: False}},
    )
    assert saved["success"], saved
    care = (await _get(admin, OTHER))["care"]
    (caretaker,) = care["caretakers"]
    assert caretaker["status"] == "active" and caretaker["standing"] is False
    assert caretaker["inactive_reason"] == "caretaker_role_not_eligible"
    assert caretaker["delegated_authority"] == "not_established"
    assert await _refusal(hass, entry, dad_user, ConsentDecision.WITHDRAW) == "no_standing"
    assert "consent" not in (await _get(dad, OTHER))["voice_identity"]
    # The consent and its history are unchanged; nothing is deleted or transferred.
    after = _consent_record(entry)
    assert after.state is ConsentState.GRANTED
    assert after.history == record.history and after.version == record.version
    assert after.deletion is None and app.deletes == []
    assert [r.caretaker_id for r in relationships(_household_content(entry)) if r.active] == [DAD]

    # Making Guest eligible makes a Person without a role eligible too (Guest default).
    await _ws(admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "eligibility": {"guest": True}})
    candidates = [c["person_id"] for c in (await _get(admin, OTHER))["care"]["candidates"]]
    assert MOM in candidates
    # Ticking Nanny again restores Dad's standing from his own assignment, checked live.
    await _ws(admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "eligibility": {nanny["role_id"]: True}})
    (caretaker,) = (await _get(admin, OTHER))["care"]["caretakers"]
    assert caretaker["standing"] is True
