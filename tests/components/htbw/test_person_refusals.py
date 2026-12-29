"""Consent, caretakers and Person Setup when something can't be read or saved (WP-21, WP-24).

Whatever fails, nobody gains authority and nothing is reported as done that is not (DL-231 to
DL-233, CR-2). Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, MockUser

from custom_components.htbw import person_lifecycle as lifecycle
from custom_components.htbw import person_reset
from custom_components.htbw.consent import ConsentDecision, ConsentError
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.delegated_access import grants
from custom_components.htbw.person_setup import PersonSetupError, relationships
from custom_components.htbw.stores import StoreSet
from custom_components.htbw.websocket import COMMAND_CARETAKER_ASSIGN

from .test_conversation_agents import _ok, ai  # noqa: F401
from .test_person_reset import ALEX, SAM, _content, client  # noqa: F401

DAMAGED_TRUST: dict[str, Any] = {"grants": [], "consent": [], "connections": []}
DAMAGED_HOUSEHOLD: dict[str, Any] = {"people": [], "relationships": [], "roles": []}
UNSAVED = AsyncMock(return_value=SimpleNamespace(verified=False, operation_ids=()))
SCOPES = ["voice_identity"]


@pytest.fixture
async def household(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> MockConfigEntry:
    """Sam, an administrator, is Alex's caretaker with the consent operations."""
    await _ok(client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ALEX, "caretaker_id": SAM})
    return setup_integration


def _key(entry: MockConfigEntry) -> str:
    (relationship,) = relationships(_content(entry, STORE_HOUSEHOLD))
    return relationship.key


def _trust(content: Any) -> Any:
    return patch.object(lifecycle, "_trust_content", return_value=content)


def _setup(content: Any) -> Any:
    return patch.object(lifecycle, "household_content", return_value=content)


def _unsaved() -> Any:
    return patch.object(StoreSet, "async_commit", UNSAVED)


async def test_unreadable_records_read_as_unknown_never_as_none(
    household: MockConfigEntry,
) -> None:
    """C3, DL-231: unknown consent, grants or setup is never shown as nothing recorded."""
    with _trust(DAMAGED_TRUST):
        assert lifecycle.read_consent(household, ALEX) == (False, None)
        assert lifecycle.read_grants(household) is None
    with _trust(None):
        assert lifecycle.read_consent(household, ALEX) == (False, None)
        assert lifecycle.read_grants(household) is None
    with _setup(DAMAGED_HOUSEHOLD):
        assert lifecycle.self_consent_blocked(household, SAM)
        assert lifecycle._eligible_roles(household) == frozenset()
    with _setup(None):
        assert not lifecycle.self_consent_blocked(household, SAM)
    damaged = SimpleNamespace(
        restore_pending=True,
        stores={STORE_TRUST: SimpleNamespace(document={"content": DAMAGED_TRUST})},
    )
    with patch.object(lifecycle, "_stores", return_value=damaged):
        assert not lifecycle.consent_waiting(household, ALEX)


async def test_a_caretaker_without_provable_authority_is_refused(
    hass: HomeAssistant, household: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """DL-232 clause 4, DL-233: each missing proof refuses, and says which it was."""

    def refused(reason: str, user: Any = hass_admin_user, person: str = ALEX) -> None:
        with pytest.raises(lifecycle.DelegationRefused) as err:
            lifecycle.delegated_authority(hass, household, user, person, ConsentDecision.GRANT)
        assert err.value.reason == reason
        assert err.value.code == lifecycle.ERR_PROXY_NOT_ESTABLISHED

    authority = lifecycle.delegated_authority(
        hass, household, hass_admin_user, ALEX, ConsentDecision.GRANT
    )
    assert authority.caretaker_id == SAM
    system = MockUser(system_generated=True)
    refused(lifecycle.REFUSED_NOT_HOUSEHOLD_USER, user=system)
    refused(lifecycle.REFUSED_NO_LINKED_PERSON, user=MockUser(name="Synthetic"))
    refused(lifecycle.REFUSED_NO_PERSON, person="synthetic_nobody")
    with _setup(DAMAGED_HOUSEHOLD):
        refused(lifecycle.REFUSED_SETUP_UNREADABLE)
    for content in (None, DAMAGED_TRUST):
        with _trust(content):
            refused(lifecycle.REFUSED_TRUST_UNAVAILABLE)
    with patch.object(lifecycle, "SCOPE_VOICE_IDENTITY", "another_scope"):
        refused(lifecycle.REFUSED_SCOPE)


async def test_a_decision_that_was_not_saved_is_not_reported_as_made(
    hass: HomeAssistant, household: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """CR-2: consent, its withdrawal and a deletion request each say so."""
    before = _content(household, STORE_TRUST)
    with _unsaved():
        for decision in (ConsentDecision.GRANT, ConsentDecision.WITHDRAW):
            with pytest.raises(ConsentError) as err:
                await lifecycle.async_decide(hass, household, hass_admin_user, SAM, decision)
            assert err.value.code == lifecycle.ERR_NOT_SAVED
    with pytest.raises(ConsentError) as err:
        await lifecycle.async_retry_deletion(hass, household, hass_admin_user, SAM)
    assert err.value.code == lifecycle.ERR_NO_DELETION
    outstanding = SimpleNamespace(deletion_outstanding=True, key="synthetic")
    with (
        patch.object(lifecycle, "read_consent", return_value=(True, outstanding)),
        pytest.raises(ConsentError) as err,
    ):
        await lifecycle.async_retry_deletion(hass, household, hass_admin_user, SAM)
    assert err.value.code == lifecycle.ERR_NO_DELETION
    assert _content(household, STORE_TRUST) == before


async def test_a_deletion_with_nothing_to_delete_for_stays_pending(
    hass: HomeAssistant, household: MockConfigEntry
) -> None:
    """Contract D: a follow-up that names nobody Core knows is never marked done."""
    stores = household.runtime_data.stores
    for operation in ({}, {"person_id": "synthetic_nobody"}):
        assert not await lifecycle._async_contract_d(hass, stores, operation)


async def test_a_caretaker_change_that_cannot_be_made_grants_nothing(
    hass: HomeAssistant, household: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """DL-233: unreadable records, unknown operations and failed writes are all refused."""
    admin, key = hass_admin_user, _key(household)
    before = (_content(household, STORE_HOUSEHOLD), _content(household, STORE_TRUST))
    operations = ["withdraw_consent"]

    async def refused(code: str, change: Any) -> None:
        with pytest.raises(PersonSetupError) as err:
            await change
        assert err.value.code == code

    def permit(chosen: list[str], relationship: str = key) -> Any:
        return lifecycle.async_set_caretaker_operations(
            hass, household, admin, ALEX, relationship, chosen
        )

    def assign(person: str, caretaker: str) -> Any:
        return lifecycle.async_assign_caretaker(hass, household, admin, person, caretaker, SCOPES)

    await refused(lifecycle.ERR_INVALID, permit(["everything"]))
    await refused(lifecycle.ERR_NO_RELATIONSHIP, permit(operations, "relationship~none"))
    await refused(lifecycle.ERR_NO_PERSON, assign("synthetic_nobody", SAM))
    outsider = MockUser(name="Synthetic", is_owner=False)
    await refused(
        lifecycle.ERR_NOT_ADMIN,
        lifecycle.async_revoke_caretaker(hass, household, outsider, ALEX, key),
    )
    with _setup(DAMAGED_HOUSEHOLD):
        await refused(lifecycle.ERR_NOT_SAVED, permit(operations))
        await refused(
            lifecycle.ERR_NOT_SAVED,
            lifecycle.async_update_setup(hass, household, admin, ALEX, {"minor": True}),
        )
    with _setup(None):
        await refused(
            lifecycle.ERR_NOT_SAVED,
            lifecycle.async_update_setup(hass, household, admin, ALEX, {"minor": True}),
        )
    for content in (None, DAMAGED_TRUST):
        with _trust(content):
            await refused(lifecycle.ERR_PERMISSIONS_NOT_SAVED, permit(operations))
    with _trust(None):
        await refused(lifecycle.ERR_PERMISSIONS_NOT_SAVED, assign(SAM, ALEX))
    with _unsaved():
        await refused(lifecycle.ERR_PERMISSIONS_NOT_SAVED, permit(operations))
        await refused(lifecycle.ERR_NOT_SAVED, assign(SAM, ALEX))
    with patch.object(StoreSet, "async_commit", AsyncMock(side_effect=ValueError)):
        await refused(lifecycle.ERR_PERMISSIONS_NOT_SAVED, permit(operations))
    with patch.object(lifecycle, "_stores", return_value=None):
        await refused(lifecycle.ERR_NOT_SAVED, assign_household(hass, household))
    assert before == (_content(household, STORE_HOUSEHOLD), _content(household, STORE_TRUST))


def assign_household(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    """A household write with nothing to change."""
    return lifecycle.async_commit_household(hass, entry, lambda content: None)


async def test_a_removed_person_is_never_half_handled_in_silence(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_admin_user: MockUser,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """DL-231 clause 5: with nothing readable nothing is changed; a failed write is logged."""
    await lifecycle.async_decide(hass, household, hass_admin_user, ALEX, ConsentDecision.GRANT)
    er.async_get(hass).async_remove(f"person.{ALEX}")
    trust = _content(household, STORE_TRUST)
    with _trust(DAMAGED_TRUST), _setup(DAMAGED_HOUSEHOLD), _unsaved():
        hass.states.async_remove(f"person.{ALEX}")
        await lifecycle.async_reconcile_removed_people(hass, household)
        await hass.async_block_till_done()
    with _trust(DAMAGED_TRUST), _setup(None):
        await lifecycle.async_reconcile_removed_people(hass, household)
        assert not await lifecycle._async_end_grants(household, ["x"], "synthetic", "revoked")
    with _trust(None):
        assert not await lifecycle._async_end_grants(household, ["x"], "synthetic", "revoked")
    assert _content(household, STORE_TRUST) == trust
    with _unsaved():
        await lifecycle.async_reconcile_removed_people(hass, household)
    assert "deleted Person's caretaker change" in caplog.text
    assert "deleted Person's withdrawal" in caplog.text
    with patch.object(lifecycle, "_async_end_grants", AsyncMock(return_value=False)):
        await lifecycle._async_revoke_for_removed_people(hass, household)
        await lifecycle.async_reconcile_grants(household)
    assert "deleted Person's ended grant" in caplog.text
    assert "could not record an ended caretaker grant" in caplog.text
    # Once it can be saved, it is: the grant ends and consent is withdrawn.
    await lifecycle.async_reconcile_removed_people(hass, household)
    assert not any(g.active for g in grants(_content(household, STORE_TRUST)))
    available, record = lifecycle.read_consent(household, ALEX)
    assert available and record is not None and record.state == "withdrawn"


async def test_a_reset_is_not_offered_or_started_when_it_cannot_be_checked(
    hass: HomeAssistant, household: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """DL-228: unreadable records refuse the reset before anything changes."""

    def offered(user: Any = hass_admin_user) -> bool:
        return person_reset.reset_offered(hass, household, user, ALEX)

    assert offered()
    assert not offered(MockUser(name="Synthetic", is_owner=False))
    assert not person_reset.voice_deletion_outstanding(household, ALEX)
    before = _content(household, STORE_HOUSEHOLD)
    for content in (None, DAMAGED_TRUST):
        with patch.object(person_reset, "trust_content", return_value=content):
            assert not offered()
            assert person_reset.voice_deletion_outstanding(household, ALEX)
            with pytest.raises(PersonSetupError) as err:
                await person_reset.async_reset_setup(hass, household, hass_admin_user, ALEX)
            assert err.value.code == person_reset.ERR_UNAVAILABLE
    with _unsaved(), pytest.raises(ConsentError):
        await person_reset.async_reset_setup(hass, household, hass_admin_user, ALEX)
    assert _content(household, STORE_HOUSEHOLD) == before
