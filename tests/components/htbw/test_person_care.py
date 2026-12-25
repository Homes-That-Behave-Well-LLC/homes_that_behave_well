"""WP-21 Person Setup: Minor, Requires Caretaker and caretaker relationships (DL-231; #225).

Person Setup attributes and ``caretaker_of`` relationships are held in the Person partition
of ``htbw.household``; only a Home Assistant administrator changes them. A relationship
records accountability and scope, never authority: delegated consent still needs a DL-57
grant (WP-24), so it stays closed, and a Person who requires a caretaker does not give or
decline consent alone. Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD
from custom_components.htbw.person_lifecycle import async_reconcile_removed_people
from custom_components.htbw.person_setup import (
    CareInactiveReason,
    PersonSetup,
    PersonSetupError,
    apply_assignment,
    apply_revocation,
    apply_setup,
    inactive_reason,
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
    COMMAND_CARETAKER_REVOKE,
    COMMAND_PEOPLE_GET,
    COMMAND_SETUP_UPDATE,
    COMMAND_VOICE_CONSENT,
)

from .test_contract_d import DELETE_URL, FakeApp
from .test_person_setup import _household, _person, _ws
from .test_voice_identity import READY, URL, _branch

SELF = "synthetic_a"
OTHER = "synthetic_b"
THIRD = "synthetic_c"
AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"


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
    """Minor and Requires Caretaker are separate; nothing is designated by default."""
    content: dict[str, Any] = {}
    assert people_setup(content) == {}
    minor = _set(content, OTHER, minor=True)
    assert minor.caretaker_required and not minor.requires_caretaker
    adult = _set(content, THIRD, requires_caretaker=True)
    assert adult.caretaker_required and not adult.minor
    # Who changed it, and when, is recorded with the designation.
    assert content["people"][OTHER]["changed"] == {"at": AT, "actor": ACTOR}
    # Leaving Minor status ends the requirement; nothing else is changed.
    assert not _set(content, OTHER, minor=False).caretaker_required
    for invalid in ({"household_role": "owner"}, {"minor": "yes"}, {"date_of_birth": "x"}, {}):
        with pytest.raises(PersonSetupError, match="invalid_setup"):
            _set(content, OTHER, **invalid)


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
        (SELF, THIRD, "care_not_required"),
        (OTHER, "synthetic_d", "caretaker_not_household"),
    ],
)
def test_invalid_assignments_are_refused(subject: str, caretaker: str, code: str) -> None:
    content = _family()
    before = repr(content)
    with pytest.raises(PersonSetupError, match=code):
        _assign(content, subject, caretaker)
    assert repr(content) == before


def test_a_caretaker_who_requires_care_and_a_duplicate_are_refused() -> None:
    content = _family()
    _assign(content, OTHER, SELF)
    with pytest.raises(PersonSetupError, match="already_assigned"):
        _assign(content, OTHER, SELF)
    _set(content, THIRD, requires_caretaker=True)
    with pytest.raises(PersonSetupError, match="caretaker_requires_care"):
        _assign(content, OTHER, THIRD)
    with pytest.raises(PersonSetupError, match="invalid_setup"):
        apply_assignment(
            content, subject_id=OTHER, caretaker_id=SELF, scopes=["finance"], actor=ACTOR, at=AT
        )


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
        return inactive_reason(record, people_setup(content), present.__contains__)

    assert reason() is None
    _set(content, SELF, household_role=None)
    assert reason() is CareInactiveReason.CARETAKER_NOT_HOUSEHOLD
    _set(content, SELF, household_role="household")
    _set(content, OTHER, minor=False)
    assert reason() is CareInactiveReason.CARE_NOT_REQUIRED
    _set(content, OTHER, minor=True)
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
    return await _ws(client, {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, **changes})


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
    assert "candidates" not in person["care"]

    for subject, changes in ((OTHER, {"minor": True}), (SELF, {"household_role": "household"})):
        response = await _setup_update(client, subject, **changes)
        assert response["success"], response
    await _setup_update(client, THIRD, household_role="household")
    person = await _get(client, OTHER)
    assert [c["person_id"] for c in person["care"]["candidates"]] == [SELF, THIRD]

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
        # A relationship is never authority: acting for OTHER needs a DL-57 grant.
        assert caretaker["delegated_authority"] == "not_established"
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

    # Delegated consent stays closed for every caretaker, an administrator included.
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
    await _family_household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    granted = await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": SELF, "decision": "grant"}
    )
    assert granted["success"], granted

    marked = await _setup_update(client, SELF, requires_caretaker=True)
    voice = marked["result"]["voice_identity"]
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

    # Leaving the designation restores self-managed consent.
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
        assert response["error"]["code"] == "unauthorized"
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
