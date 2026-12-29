"""Caretaker relationships and their DL-57 grants in one administrator workflow (DL-233).

Assigning a Person's caretaker gives them exactly the Voice Identity consent operations
(DL-235, narrowing DL-233 clause 1): the assignment is the consent responsibility, and
nothing else is granted by it. An administrator may still narrow or revoke a grant. The relationship
lives in ``htbw.household`` and its Delegated Access Grant in ``htbw.trust``, the one
Store the foundation contract names for access-granting records. Changing operations
takes effect at once; removing the caretaker ends the grant at once, even before its own
revocation is recorded. A save that stops half way never leaves an effective grant.
Verifies BW-REQ-1222, BW-REQ-2123, BW-REQ-2305, BW-REQ-2312 and BW-REQ-2314 to BW-REQ-2317.
Synthetic data only.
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

from custom_components.htbw.consent import ConsentDecision, find
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.delegated_access import (
    CONSENT_OPERATIONS,
    GRANTABLE_OPERATIONS,
    GrantError,
    active_grant,
    apply_operations,
    apply_relationship_ended,
    current_grant,
    grants,
)
from custom_components.htbw.person_lifecycle import (
    DelegationRefused,
    async_decide,
    async_reconcile_removed_people,
)
from custom_components.htbw.person_setup import relationships
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CARETAKER_PERMISSIONS,
    COMMAND_CARETAKER_REVOKE,
    COMMAND_PEOPLE_GET,
    COMMAND_SETUP_UPDATE,
    COMMAND_VOICE_CONSENT,
)

from .access_review import confirming
from .test_contract_d import DELETE_URL, FakeApp
from .test_person_setup import OTHER, _household, _person, _ws
from .test_voice_identity import URL, _branch

AT = "2026-01-01T00:00:00+00:00"
LATER = "2026-01-02T00:00:00+00:00"
ACTOR = "synthetic-admin"
CHILD = OTHER
ALEX = "synthetic_alex"
ROBIN = "synthetic_robin"


# The grant record (pure) -----------------------------------------------------------------
def _issue(content: dict[str, Any], relationship: str, grantee: str, *ops: str) -> str | None:
    return apply_operations(
        content,
        relationship_id=relationship,
        subject_id=CHILD,
        grantee_id=grantee,
        operations=ops,
        actor=ACTOR,
        at=AT,
    )


def test_a_grant_names_each_operation_and_keeps_every_change() -> None:
    """BW-REQ-1222: subject, grantee, operations, basis, issuance; changes append."""
    content: dict[str, Any] = {}
    assert _issue(content, "relationship~a", ALEX) is None, "no operation, no grant"
    key = _issue(content, "relationship~a", ALEX, "withdraw_consent", "provide_consent")
    (grant,) = grants(content)
    assert grant.key == key and grant.active
    assert (grant.subject_id, grant.grantee_id) == (CHILD, ALEX)
    assert grant.operations == ("provide_consent", "withdraw_consent")
    assert grant.issued == {"at": AT, "actor": ACTOR}
    first_version = grant.version
    # The same set again changes nothing.
    assert _issue(content, "relationship~a", ALEX, "provide_consent", "withdraw_consent") == key
    assert grants(content)[0].version == first_version
    # Removing one operation is a change, recorded with a new version.
    assert _issue(content, "relationship~a", ALEX, "withdraw_consent") == key
    (grant,) = grants(content)
    assert grant.operations == ("withdraw_consent",)
    assert [e["event"] for e in grant.history] == ["issued", "changed"]
    assert grant.version != first_version
    # Removing every operation revokes the grant; a later grant is a new record.
    assert _issue(content, "relationship~a", ALEX) is None
    (revoked,) = grants(content)
    assert not revoked.active and revoked.revoked == {"at": AT, "actor": ACTOR, "basis": "revoked"}
    assert [e["event"] for e in revoked.history] == ["issued", "changed", "revoked"]
    again = _issue(content, "relationship~a", ALEX, "provide_consent")
    assert again is not None and again != key
    assert len(grants(content)) == 2


@pytest.mark.parametrize(
    "operations", [["manage_enrollment"], ["request_voiceprint_removal"], ["everything"]]
)
def test_only_implemented_operations_can_be_granted(operations: list[str]) -> None:
    """DL-233 clause 4: enrollment and removal requests are not granted as if they worked."""
    with pytest.raises(GrantError):
        _issue({}, "relationship~a", ALEX, *operations)
    assert set(GRANTABLE_OPERATIONS) == {"provide_consent", "withdraw_consent"}


def test_a_person_is_never_granted_authority_over_themself() -> None:
    with pytest.raises(GrantError):
        apply_operations(
            {},
            relationship_id="relationship~a",
            subject_id=CHILD,
            grantee_id=CHILD,
            operations=["provide_consent"],
            actor=ACTOR,
            at=AT,
        )


def test_a_grant_permits_only_its_relationship_grantee_subject_and_operations() -> None:
    content: dict[str, Any] = {}
    _issue(content, "relationship~a", ALEX, "provide_consent")
    found = current_grant(
        content,
        relationship_id="relationship~a",
        subject_id=CHILD,
        grantee_id=ALEX,
        operation="provide_consent",
    )
    assert found is not None
    for relationship, subject, grantee, operation in (
        ("relationship~a", CHILD, ALEX, "withdraw_consent"),
        ("relationship~b", CHILD, ALEX, "provide_consent"),
        ("relationship~a", "synthetic_x", ALEX, "provide_consent"),
        ("relationship~a", CHILD, ROBIN, "provide_consent"),
    ):
        assert (
            current_grant(
                content,
                relationship_id=relationship,
                subject_id=subject,
                grantee_id=grantee,
                operation=operation,
            )
            is None
        )


def test_ending_a_relationship_revokes_only_its_own_grant() -> None:
    content: dict[str, Any] = {}
    _issue(content, "relationship~a", ALEX, "provide_consent")
    _issue(content, "relationship~b", ROBIN, "withdraw_consent")
    ended = apply_relationship_ended(
        content, relationship_ids=["relationship~a"], actor=ACTOR, at=LATER
    )
    assert len(ended) == 1
    assert active_grant(content, "relationship~a") is None
    robin = active_grant(content, "relationship~b")
    assert robin is not None and robin.operations == ("withdraw_consent",)
    (alex,) = [g for g in grants(content) if g.grantee_id == ALEX]
    assert alex.revoked == {"at": LATER, "actor": ACTOR, "basis": "relationship_ended"}


def test_the_grant_records_are_read_whole_or_not_at_all() -> None:
    content: dict[str, Any] = {}
    key = _issue(content, "relationship~a", ALEX, "provide_consent")
    assert key is not None
    broken = {"grants": {key: {**content["grants"][key], "operations": ["anything"]}}}
    with pytest.raises(ValueError):
        grants(broken)
    doubled = {"grants": {**content["grants"], "grant~other": content["grants"][key]}}
    with pytest.raises(ValueError):
        grants(doubled)


# Through the panel ------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    """The Voice Evidence App, answered locally (no network)."""
    fake = FakeApp(people=[], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


async def _member(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, person_id: str
) -> tuple[MockUser, Any]:
    """A non-administrator household user linked to their own Person, and their client."""
    user = MockUser(name=person_id).add_to_hass(hass)
    _person(hass, person_id, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return user, await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


async def _family(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: WebSocketGenerator, admin: MockUser
) -> tuple[MockConfigEntry, Any, dict[str, tuple[MockUser, Any]]]:
    entry = await _household(hass, tmp_path, admin)
    client = await hass_ws_client(hass)
    members = {pid: await _member(hass, hass_ws_client, pid) for pid in (ALEX, ROBIN)}
    assert (await _ws(client, {"type": COMMAND_SETUP_UPDATE, "person_id": CHILD, "minor": True}))[
        "success"
    ]
    for pid in members:
        await _ws(
            client,
            {"type": COMMAND_SETUP_UPDATE, "person_id": pid, "household_role": "household"},
        )
    return entry, client, members


async def _assign(client: Any, caretaker: str, *operations: str) -> dict[str, Any]:
    """Assign a caretaker (DL-235: with the consent operations); then, if ``operations``
    name a narrower set, an administrator narrows the grant to it (DL-233)."""
    response = await _ws(
        client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": CHILD, "caretaker_id": caretaker}
    )
    if response["success"] and operations and set(operations) != set(CONSENT_OPERATIONS):
        relationship = _caretakers(response["result"])[caretaker]["relationship_id"]
        response = await _permit(client, relationship, *operations)
    return response


async def _permit(client: Any, relationship: str, *operations: str) -> dict[str, Any]:
    return await _ws(
        client,
        {
            "type": COMMAND_CARETAKER_PERMISSIONS,
            "person_id": CHILD,
            "relationship_id": relationship,
            "operations": list(operations),
        },
    )


def _trust(entry: MockConfigEntry) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[STORE_TRUST].document["content"]
    return content


def _relationship(entry: MockConfigEntry, caretaker: str) -> Any:
    content = entry.runtime_data.stores.stores[STORE_HOUSEHOLD].document["content"]
    return next(r for r in relationships(content) if r.caretaker_id == caretaker and r.active)


def _caretakers(person: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {c["person_id"]: c for c in person["care"]["caretakers"] if c["status"] == "active"}


async def _refusal(
    hass: HomeAssistant, entry: MockConfigEntry, user: MockUser, decision: ConsentDecision
) -> str:
    with pytest.raises(DelegationRefused) as refused:
        await async_decide(hass, entry, user, CHILD, decision)
    return refused.value.reason


def _fail_trust_writes(entry: MockConfigEntry, monkeypatch: pytest.MonkeyPatch) -> None:
    """The trust Store cannot confirm a write (C9): nothing is written to it."""
    store = entry.runtime_data.stores.stores[STORE_TRUST]

    async def _unverified(document: Any) -> bool:
        return False

    monkeypatch.setattr(store, "_async_write_verified", _unverified)


async def test_assigning_a_caretaker_gives_exactly_the_consent_responsibility(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """A to E (DL-235): the assignment is the consent responsibility, and nothing more.

    Assigning a Person's caretaker issues a DL-57 grant for exactly the consent
    operations, attributed to the administrator; no separate permission step exists, no
    other operation is granted, and each caretaker's grant is independent.
    """
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, alex = members[ALEX]
    robin_user, _ = members[ROBIN]

    # Nothing is selected: the command takes no operations at all.
    chosen = await _ws(
        admin,
        {
            "type": COMMAND_CARETAKER_ASSIGN,
            "person_id": CHILD,
            "caretaker_id": ALEX,
            "operations": ["provide_consent"],
        },
    )
    assert chosen["error"]["code"] == "invalid_format"
    response = await _assign(admin, ALEX)
    assert response["success"], response
    view = _caretakers(response["result"])[ALEX]
    assert view["operations"] == list(CONSENT_OPERATIONS)
    assert view["consent_responsibility"] is True
    assert view["delegated_authority"] == "established"
    assert "grantable_operations" not in response["result"]["care"]
    (grant,) = grants(_trust(entry))
    relationship = _relationship(entry, ALEX)
    assert (grant.subject_id, grant.grantee_id, grant.relationship_id) == (
        CHILD,
        ALEX,
        relationship.key,
    )
    assert grant.operations == CONSENT_OPERATIONS
    assert grant.issued["actor"] == hass_admin_user.id
    # Enrollment and Voiceprint removal are never part of it.
    assert not {"manage_enrollment", "request_voiceprint_removal"} & set(grant.operations)

    # A second caretaker gets their own grant; Alex's is untouched.
    response = await _assign(admin, ROBIN)
    assert response["success"], response
    by_grantee = {g.grantee_id: g for g in grants(_trust(entry))}
    assert by_grantee[ROBIN].relationship_id == _relationship(entry, ROBIN).key
    assert by_grantee[ALEX].version == grant.version
    # A caretaker narrowed by an administrator acts only within what is left (DL-233).
    assert (await _permit(admin, _relationship(entry, ROBIN).key, "withdraw_consent"))["success"]
    assert await _refusal(hass, entry, robin_user, ConsentDecision.GRANT) == (
        "grant_not_established"
    )
    # Alex sees the delegated controls and gives consent, recorded as Alex's.
    voice = (await _ws(alex, {"type": COMMAND_PEOPLE_GET, "person_id": CHILD}))["result"][
        "voice_identity"
    ]
    assert voice["consent"]["actions"] == ["grant", "decline"]
    granted = await _ws(
        alex, {"type": COMMAND_VOICE_CONSENT, "person_id": CHILD, "decision": "grant"}
    )
    assert granted["success"], granted
    record = find(_trust(entry), CHILD)
    assert record is not None and record.state.value == "granted"
    assert alex_user.id != hass_admin_user.id


async def test_changing_and_removing_permissions_take_effect_at_once(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """G, H, I: a caretaker acts only within the grant as it stands now."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, _ = members[ALEX]
    await _assign(admin, ALEX, "provide_consent", "withdraw_consent")
    relationship = _relationship(entry, ALEX).key
    await async_decide(hass, entry, alex_user, CHILD, ConsentDecision.GRANT)

    # Withdrawal removed from the grant: Alex can no longer withdraw.
    assert (await _permit(admin, relationship, "provide_consent"))["success"]
    assert await _refusal(hass, entry, alex_user, ConsentDecision.WITHDRAW) == (
        "grant_not_established"
    )
    # Every operation removed: the grant is revoked, with its history kept.
    response = await _permit(admin, relationship)
    assert response["success"], response
    assert _caretakers(response["result"])[ALEX]["operations"] == []
    (grant,) = grants(_trust(entry))
    assert not grant.active and grant.revoked is not None
    assert grant.revoked["basis"] == "revoked"
    assert [e["event"] for e in grant.history] == ["issued", "changed", "revoked"]
    assert await _refusal(hass, entry, alex_user, ConsentDecision.GRANT) == (
        "grant_not_established"
    )
    # The Person's consent is untouched by any of it.
    record = find(_trust(entry), CHILD)
    assert record is not None and record.state.value == "granted"


async def test_removing_a_caretaker_ends_their_grant_and_keeps_the_others(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """J: the relationship ends, its grant ends with it, other caretakers are unchanged."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, _ = members[ALEX]
    await _assign(admin, ALEX, "provide_consent", "withdraw_consent")
    await _assign(admin, ROBIN, "withdraw_consent")
    alex_relationship = _relationship(entry, ALEX).key
    await async_decide(hass, entry, alex_user, CHILD, ConsentDecision.GRANT)
    before = find(_trust(entry), CHILD)

    response = await _ws(
        admin,
        {
            "type": COMMAND_CARETAKER_REVOKE,
            "person_id": CHILD,
            "relationship_id": alex_relationship,
        },
    )
    assert response["success"], response
    by_grantee = {g.grantee_id: g for g in grants(_trust(entry))}
    assert not by_grantee[ALEX].active
    assert by_grantee[ALEX].revoked is not None
    assert by_grantee[ALEX].revoked["basis"] == "relationship_ended"
    assert by_grantee[ROBIN].active and by_grantee[ROBIN].operations == ("withdraw_consent",)
    assert _caretakers(response["result"])[ROBIN]["delegated_authority"] == "established"
    assert await _refusal(hass, entry, alex_user, ConsentDecision.WITHDRAW) == (
        "not_current_caretaker"
    )
    after = find(_trust(entry), CHILD)
    assert after is not None and before is not None
    assert (after.state, after.version, after.deletion) == (before.state, before.version, None)


async def test_a_save_that_stops_half_way_leaves_no_effective_grant(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """K: the relationship is saved first; a failed grant write reports and grants nothing."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, _ = members[ALEX]
    _fail_trust_writes(entry, monkeypatch)
    response = await _assign(admin, ALEX, "provide_consent")
    assert not response["success"]
    assert response["error"]["code"] == "permissions_not_saved"
    # The caretaker is assigned and holds nothing: never a grant without its relationship.
    assert _relationship(entry, ALEX).active
    assert grants(_trust(entry)) == []
    assert await _refusal(hass, entry, alex_user, ConsentDecision.GRANT) == (
        "grant_not_established"
    )
    person = (await _ws(admin, {"type": COMMAND_PEOPLE_GET, "person_id": CHILD}))["result"]
    assert _caretakers(person)[ALEX]["operations"] == []

    # Changing permissions fails the same way and changes nothing.
    response = await _permit(admin, _relationship(entry, ALEX).key, "withdraw_consent")
    assert response["error"]["code"] == "permissions_not_saved"
    assert grants(_trust(entry)) == []


async def test_a_trust_store_that_cannot_be_read_refuses_before_anything_is_written(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry, admin, _ = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    monkeypatch.setattr(
        type(entry.runtime_data.stores), "trust_available", property(lambda s: False)
    )
    response = await _assign(admin, ALEX, "provide_consent")
    assert response["error"]["code"] == "permissions_not_saved"
    content = entry.runtime_data.stores.stores[STORE_HOUSEHOLD].document["content"]
    assert relationships(content) == []


async def test_a_removal_whose_grant_record_cannot_be_written_still_ends_authority(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The relationship ends first; reconciliation records the grant's revocation later."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, _ = members[ALEX]
    await _assign(admin, ALEX, "provide_consent")
    relationship = _relationship(entry, ALEX).key
    store = entry.runtime_data.stores.stores[STORE_TRUST]
    writes = store._async_write_verified
    _fail_trust_writes(entry, monkeypatch)
    response = await _ws(
        admin,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": CHILD, "relationship_id": relationship},
    )
    assert response["error"]["code"] == "permissions_revocation_pending"
    (grant,) = grants(_trust(entry))
    assert grant.active, "the record is not written yet"
    assert await _refusal(hass, entry, alex_user, ConsentDecision.GRANT) == (
        "not_current_caretaker"
    )
    # Once the Store takes writes again, reconciliation records it.
    monkeypatch.setattr(store, "_async_write_verified", writes)
    await async_reconcile_removed_people(hass, entry)
    (grant,) = grants(_trust(entry))
    assert not grant.active and grant.revoked is not None
    assert (grant.revoked["basis"], grant.revoked["actor"]) == (
        "relationship_ended",
        "home_assistant",
    )


async def test_permissions_need_a_caretaker_with_standing_and_an_administrator(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Household eligibility and native administrator authority (DL-233 clauses 1, 3)."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    _, robin = members[ROBIN]
    await _assign(admin, ALEX, "provide_consent")
    relationship = _relationship(entry, ALEX).key
    # Only an administrator may manage grants; Home Assistant refuses anyone else.
    refused = await _permit(robin, relationship, "withdraw_consent")
    assert refused["error"]["code"] == "unauthorized"
    refused = await _ws(
        robin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": CHILD, "caretaker_id": ROBIN}
    )
    assert refused["error"]["code"] == "unauthorized"
    # Without the Household role, Alex cannot be granted more; removing stays possible.
    unset = {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "household_role": None}
    assert (await confirming(_ws, admin, unset))["success"]
    response = await _permit(admin, relationship, "provide_consent", "withdraw_consent")
    assert response["error"]["code"] == "caretaker_not_eligible"
    person = (await _ws(admin, {"type": COMMAND_PEOPLE_GET, "person_id": CHILD}))["result"]
    assert _caretakers(person)[ALEX]["delegated_authority"] == "not_established"
    assert (await _permit(admin, relationship))["success"]
    # A relationship that is not this Person's is never changed through them.
    other = await _ws(
        admin,
        {
            "type": COMMAND_CARETAKER_PERMISSIONS,
            "person_id": ALEX,
            "relationship_id": relationship,
            "operations": [],
        },
    )
    assert other["error"]["code"] == "no_relationship"
    # An operation Core does not implement is refused by the command itself.
    unbuilt = await _permit(admin, relationship, "manage_enrollment")
    assert unbuilt["error"]["code"] == "invalid_format"


async def test_a_person_deleted_in_home_assistant_ends_the_grants_resting_on_them(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry, admin, _ = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    await _assign(admin, ALEX, "provide_consent")
    await _assign(admin, ROBIN, "withdraw_consent")
    er.async_get(hass).async_remove(f"person.{ALEX}")
    hass.states.async_remove(f"person.{ALEX}")
    await hass.async_block_till_done()
    await async_reconcile_removed_people(hass, entry)
    by_grantee = {g.grantee_id: g for g in grants(_trust(entry))}
    assert by_grantee[ALEX].revoked is not None
    assert by_grantee[ALEX].revoked["basis"] == "person_removed"
    assert by_grantee[ROBIN].active
