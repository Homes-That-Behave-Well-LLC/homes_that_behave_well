"""Remove BehavesWell Setup (WP-21; DL-228; #225).

Covers DL-228 clauses 4 to 9 for the Person configuration built so far. Clauses 4, 6 and 7 also
bind packages that are not built, so their requirements are not claimed here: each test names
the clause. Synthetic data only.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.person_connections import connections
from custom_components.htbw.person_setup import people_setup, relationships
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CONCIERGE_SAVE,
    COMMAND_CONNECTIONS_SAVE,
    COMMAND_PEOPLE_GET,
    COMMAND_PEOPLE_LIST,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_RESET,
    COMMAND_SETUP_UPDATE,
    COMMAND_VOICE_CONSENT,
)

from .test_conversation_agents import _agents, _call, _ok, _permit, _source, ai  # noqa: F401
from .test_home_resources import _entity
from .test_person_setup import _person

ALEX = "synthetic_alex"
SAM = "synthetic_sam"


def _content(entry: MockConfigEntry, store: str) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[store].document["content"]
    return content


async def _setup(client: Any, person_id: str, **changes: Any) -> None:
    await _ok(client, {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, **changes})


async def _get(client: Any, person_id: str) -> dict[str, Any]:
    person: dict[str, Any] = await _ok(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    return person


async def _reset(client: Any, person_id: str) -> dict[str, Any]:
    return await _call(client, {"type": COMMAND_SETUP_RESET, "person_id": person_id})


@pytest.fixture
async def client(
    hass: HomeAssistant,
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
    hass_admin_user: MockUser,
    hass_ws_client: WebSocketGenerator,
) -> Any:
    """An administrator who is Sam. Alex and Sam have the Household role, which may use AI."""
    _person(hass, SAM, hass_admin_user.id)
    _person(hass, ALEX, None)
    client = await hass_ws_client(hass)
    for person_id in (ALEX, SAM):
        await _setup(client, person_id, household_role="household")
    await _permit(client, "household")
    assert (await _source(client, ai))["success"]
    return client


async def _configure_sam(hass: HomeAssistant, client: Any) -> str:
    """Everything a Person can have today: consent, a connection, a Persona and a caretaker."""
    calendar = _entity(hass, "calendar.sam")
    either = {"view": ["household"], "control": []}
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"calendar": either}})
    await _ok(client, {"type": COMMAND_VOICE_CONSENT, "person_id": SAM, "decision": "grant"})
    await _ok(
        client,
        {
            "type": COMMAND_CONNECTIONS_SAVE,
            "person_id": SAM,
            "vocabulary": [{"name": "Work", "capability": "calendar", "resources": [calendar]}],
        },
    )
    await _ok(
        client,
        {"type": COMMAND_CONCIERGE_SAVE, "person_id": SAM, "changes": {"persona": "Be brief."}},
    )
    await _ok(client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": SAM, "caretaker_id": ALEX})
    return calendar


async def test_a_reset_returns_everything_to_unconfigured_and_keeps_the_person(
    hass: HomeAssistant,
    client: Any,
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-228 clauses 4 to 7, DL-243: cleared with evidence kept; the native Person is untouched."""
    await _configure_sam(hass, client)
    names = set(_agents(ai))
    assert len(names) == 2
    native = hass.states.get(f"person.{SAM}")
    others = copy.deepcopy(_content(setup_integration, STORE_HOUSEHOLD)["people"][ALEX])
    assert (await _get(client, SAM))["reset_offered"] is True
    listed = (await _ok(client, {"type": COMMAND_PEOPLE_LIST}))["people"]
    assert next(p for p in listed if p["person_id"] == SAM)["set_up"] is True

    result = await _reset(client, SAM)
    assert result["success"], result
    assert result["result"]["reset_offered"] is False, "nothing is left to reset"
    assert result["result"]["set_up"] is False

    household = _content(setup_integration, STORE_HOUSEHOLD)
    trust = _content(setup_integration, STORE_TRUST)
    assert SAM not in people_setup(household)
    assert household["people"][ALEX] == others
    assert SAM not in household["concierge"]["people"]
    assert len(_agents(ai)) == 1 and set(_agents(ai)) < names
    assert list(household["concierge"]["agents"]) == [f"person:{ALEX}"]
    # Ended, never erased.
    (relationship,) = relationships(household)
    assert not relationship.active
    (connection,) = connections(trust)
    assert not connection.active
    assert next(iter(trust["connections"].values()))["ended"]["basis"] == "setup_reset"
    (consent,) = trust["consent"].values()
    assert consent["state"] == "withdrawn"
    assert consent["history"][-1]["surface"] == "person_setup_reset"
    # No Voice Evidence App was ever set up, so there was nothing to delete.
    assert consent["deletion"]["status"] == "not_required"
    assert all(g["status"] != "active" for g in trust["grants"].values())
    # Home Assistant's own Person is exactly as it was.
    assert hass.states.get(f"person.{SAM}") == native
    # Setup can begin again.
    await _setup(client, SAM, household_role="household")
    await _ok(client, {"type": COMMAND_VOICE_CONSENT, "person_id": SAM, "decision": "grant"})


async def _alex_consents(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Any:
    """Alex, signed in as themselves, gives consent; their connection is returned."""
    user = MockUser(name="Alex").add_to_hass(hass)
    user.mock_policy({"entities": True})
    _person(hass, ALEX, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    alex = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    await _ok(alex, {"type": COMMAND_VOICE_CONSENT, "person_id": ALEX, "decision": "grant"})
    return alex


async def test_an_administrator_resets_another_person_and_the_record_says_so(
    hass: HomeAssistant,
    client: Any,
    hass_admin_user: MockUser,
    hass_ws_client: WebSocketGenerator,
    setup_integration: MockConfigEntry,
) -> None:
    """DL-244: a reset ends another Person's consent, never recorded as their own act."""
    alex = await _alex_consents(hass, hass_ws_client)
    assert (await _get(client, ALEX))["reset_offered"] is True
    result = await _reset(client, ALEX)
    assert result["success"], result
    assert result["result"]["voice_deletion_outstanding"] is False
    assert ALEX not in people_setup(_content(setup_integration, STORE_HOUSEHOLD))
    (consent,) = _content(setup_integration, STORE_TRUST)["consent"].values()
    assert consent["state"] == "withdrawn"
    last = consent["history"][-1]
    assert (last["acting"], last["basis"]) == ("administrator", "administrator")
    assert last["actor"] == hass_admin_user.id and last["authority"] is None
    own = (await _get(alex, ALEX))["voice_identity"]["consent"]
    assert own["state"] == "withdrawn" and own["decided_by"]["acting"] == "administrator"


async def test_an_administrator_never_gives_another_persons_consent(
    client: Any, setup_integration: MockConfigEntry
) -> None:
    """DL-244: consent is given by the Person, signed in as themselves."""
    refused = await _call(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": ALEX, "decision": "grant"}
    )
    assert not refused["success"]
    assert not _content(setup_integration, STORE_TRUST).get("consent")


async def test_an_administrator_is_told_another_persons_voice_deletion_is_outstanding(
    hass: HomeAssistant,
    client: Any,
    hass_ws_client: WebSocketGenerator,
    setup_integration: MockConfigEntry,
) -> None:
    """DL-228 clause 7, DL-244: said in the answer, without showing the consent itself."""
    await _alex_consents(hass, hass_ws_client)
    evidence = setup_integration.runtime_data.voice_evidence
    with (
        patch.object(type(evidence), "app_configured", return_value=True),
        patch.object(
            type(evidence),
            "async_delete_enrollment",
            AsyncMock(return_value=("delete_failed", "unreachable")),
        ),
    ):
        result = (await _reset(client, ALEX))["result"]
    assert result["voice_deletion_outstanding"] is True
    assert "consent" not in result["voice_identity"]


async def test_a_person_who_does_not_exist_is_refused(client: Any) -> None:
    """DL-228: only a current Home Assistant Person has a setup to reset."""
    assert (await _reset(client, "synthetic_nobody"))["error"]["code"] == "reset_not_authorized"


async def test_a_person_who_is_not_an_administrator_is_refused(
    hass: HomeAssistant,
    client: Any,
    hass_admin_user: MockUser,
    setup_integration: MockConfigEntry,
) -> None:
    """BW-REQ-2297: Role and Persona are an administrator's to change."""
    before = copy.deepcopy(_content(setup_integration, STORE_HOUSEHOLD))
    hass_admin_user.groups = []
    assert (await _reset(client, SAM))["error"]["code"] == "unauthorized"
    assert _content(setup_integration, STORE_HOUSEHOLD) == before


async def test_nothing_configured_offers_nothing(client: Any) -> None:
    """BW-REQ-2297: no action until there is something to remove."""
    assert (await _reset(client, SAM))["success"]
    assert (await _get(client, SAM))["reset_offered"] is False
    assert (await _reset(client, SAM))["error"]["code"] == "nothing_to_reset"


async def test_an_unconfirmed_voice_deletion_stays_pending_after_the_reset(
    hass: HomeAssistant, client: Any, setup_integration: MockConfigEntry
) -> None:
    """DL-228 clause 7: never reported complete before the Voice Evidence App confirms."""
    await _configure_sam(hass, client)
    evidence = setup_integration.runtime_data.voice_evidence
    with (
        patch.object(type(evidence), "app_configured", return_value=True),
        patch.object(
            type(evidence),
            "async_delete_enrollment",
            AsyncMock(return_value=("delete_failed", "unreachable")),
        ),
    ):
        result = await _reset(client, SAM)
    assert result["result"]["voice_identity"]["consent"]["deletion"]["status"] == "failed"
    assert result["result"]["voice_deletion_outstanding"] is True
    pending = setup_integration.runtime_data.stores.stores[STORE_TRUST].pending_operations
    assert [op["person_id"] for op in pending] == [SAM]


async def test_a_reset_that_stops_half_way_keeps_the_protection_and_can_be_repeated(
    hass: HomeAssistant, client: Any, setup_integration: MockConfigEntry
) -> None:
    """DL-228 clause 7: consent ends first; Minor and the caretakers go last."""
    await _configure_sam(hass, client)
    await _setup(client, SAM, minor=True)
    stores = setup_integration.runtime_data.stores
    commit = type(stores).async_commit

    async def _fail_household(self: Any, key: str, *args: Any, **kwargs: Any) -> Any:
        if key == STORE_HOUSEHOLD:
            return SimpleNamespace(verified=False, operation_ids=())
        return await commit(self, key, *args, **kwargs)

    with patch.object(type(stores), "async_commit", _fail_household):
        assert (await _reset(client, SAM))["error"]["code"] == "not_saved"
    household = _content(setup_integration, STORE_HOUSEHOLD)
    assert people_setup(household)[SAM].minor
    (consent,) = _content(setup_integration, STORE_TRUST)["consent"].values()
    assert consent["state"] == "withdrawn"
    assert consent["deletion"]["status"] == "not_required", "the deletion still ran"
    assert (await _get(client, SAM))["reset_offered"] is True
    assert (await _reset(client, SAM))["success"]
    assert SAM not in people_setup(_content(setup_integration, STORE_HOUSEHOLD))


async def test_being_somebody_elses_caretaker_is_their_configuration(
    client: Any, setup_integration: MockConfigEntry
) -> None:
    """DL-228 clause 6: another Person's caretaker record stays, and gives no standing."""
    await _ok(client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ALEX, "caretaker_id": SAM})
    assert (await _reset(client, SAM))["success"]
    (relationship,) = relationships(_content(setup_integration, STORE_HOUSEHOLD))
    assert relationship.active
    (caretaker,) = (await _get(client, ALEX))["care"]["caretakers"]
    assert caretaker["standing"] is False
