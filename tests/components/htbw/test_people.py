"""People discovery and Add Person for the BehavesWell Core panel (WP-20, CAP-020, #226).

Home Assistant owns People: the panel adds a Person through Home Assistant's own
``person/create`` and BehavesWell Core reads every Person live, storing nothing.
Synthetic users and Persons only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import people
from custom_components.htbw.people import VOICE_IDENTITY_PRIVATE
from custom_components.htbw.voice_enrollment import EnrollmentBlocker
from custom_components.htbw.websocket import COMMAND_PEOPLE_GET, COMMAND_PEOPLE_LIST


def _set_person(hass: HomeAssistant, slug: str, name: str, user_id: str | None = None) -> None:
    attributes: dict[str, Any] = {"id": slug, "friendly_name": name}
    if user_id is not None:
        attributes["user_id"] = user_id
    hass.states.async_set(f"person.{slug}", "home", attributes)


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    response: dict[str, Any] = await client.receive_json()
    return response


async def test_every_native_person_is_listed_by_name_without_user_identifiers(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Native People are discovered and read live; no user identifier leaves Core.

    Verifies BW-REQ-1857 (Home Assistant is authoritative for People; no competing
    registry) and BW-REQ-2056 (native Persons referenced by identifier, never copied).
    """
    _set_person(hass, "sam", "Sam", "another-user-id")
    _set_person(hass, "alex", "alex", hass_admin_user.id)
    _set_person(hass, "guest", "Guest")
    hass.states.async_set("person.no_id", "home", {"friendly_name": "Not a stored Person"})
    client = await hass_ws_client(hass)

    response = await _call(client, {"type": COMMAND_PEOPLE_LIST})

    assert response["success"], response
    assert response["result"]["people"] == [
        {"person_id": "alex", "name": "alex", "is_self": True},
        {"person_id": "guest", "name": "Guest", "is_self": False},
        {"person_id": "sam", "name": "Sam", "is_self": False},
    ]
    assert "another-user-id" not in str(response)
    assert hass_admin_user.id not in str(response)

    # A native rename shows at once: the name is read live, never kept.
    _set_person(hass, "sam", "Samantha", "another-user-id")
    renamed = await _call(client, {"type": COMMAND_PEOPLE_LIST})
    assert {"person_id": "sam", "name": "Samantha", "is_self": False} in renamed["result"]["people"]


async def test_a_household_user_reads_people_and_a_system_user_is_refused(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    _set_person(hass, "sam", "Sam")
    reader = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await _call(reader, {"type": COMMAND_PEOPLE_LIST}))["result"]["people"] == [
        {"person_id": "sam", "name": "Sam", "is_self": False}
    ]

    system_user = await hass.auth.async_create_system_user("Synthetic system user")
    token = hass.auth.async_create_access_token(
        await hass.auth.async_create_refresh_token(system_user)
    )
    system = await hass_ws_client(hass, token)
    refused = await _call(system, {"type": COMMAND_PEOPLE_LIST})
    assert not refused["success"]
    assert refused["error"]["code"] == "not_system_user"


async def test_an_unknown_person_is_not_found(
    hass: HomeAssistant, setup_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": "nobody"})
    assert not response["success"]
    assert response["error"]["code"] == "not_found"


async def test_a_person_shows_the_existing_voice_identity_blocker(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """The read-only Voice Identity entry point names the first unmet prerequisite."""
    _set_person(hass, "alex", "Alex", hass_admin_user.id)
    client = await hass_ws_client(hass)

    response = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": "alex"})

    assert response["success"], response
    assert response["result"] == {
        "person_id": "alex",
        "name": "Alex",
        "is_self": True,
        # The test household has no Connected Storage: the first household prerequisite.
        "voice_identity": {"blocker": EnrollmentBlocker.EXTERNAL_STORAGE_NOT_CONFIGURED.value},
    }


async def test_person_specific_voice_identity_steps_are_private(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_admin_user: MockUser,
    hass_read_only_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Consent and Voiceprint steps show only to the Person, not even to administrators.

    Which viewers may see a Person's information waits for WP-24 and is never inferred from
    administrator status alone (core-object-experience-standard.md section 8, L-6).
    """
    monkeypatch.setattr(people, "household_enrollment_blocker", lambda entry: None)
    _set_person(hass, "sam", "Sam", hass_read_only_user.id)
    _set_person(hass, "alex", "Alex", "another-user-id")

    def blocker(user: MockUser, person_id: str) -> str | None:
        person = people.get_person(hass, setup_integration, user, person_id)
        assert person is not None
        return person["voice_identity"]["blocker"]

    # No consent record exists yet (#225), so a Person's own next step is consent.
    consent = EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    assert blocker(hass_read_only_user, "sam") != VOICE_IDENTITY_PRIVATE
    assert blocker(hass_read_only_user, "alex") == VOICE_IDENTITY_PRIVATE
    assert blocker(hass_admin_user, "alex") == VOICE_IDENTITY_PRIVATE
    assert consent not in {blocker(hass_read_only_user, "alex"), blocker(hass_admin_user, "alex")}


async def test_add_person_is_native_and_the_new_person_opens_at_once(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict[str, Any],
) -> None:
    """Tier 1: Home Assistant creates the Person and returns its stable identifier.

    Verifies BW-REQ-1776 (native creation and its returned identifier in one governed
    interaction) and BW-REQ-2056 (BehavesWell Core keeps no copy of the Person).
    """
    assert await async_setup_component(hass, "person", {})
    client = await hass_ws_client(hass)

    created = await _call(client, {"type": "person/create", "name": "Robin"})
    assert created["success"], created
    person_id = created["result"]["id"]
    await hass.async_block_till_done()

    opened = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert opened["success"], opened
    assert opened["result"]["name"] == "Robin"
    listed = await _call(client, {"type": COMMAND_PEOPLE_LIST})
    assert {"person_id": person_id, "name": "Robin", "is_self": False} in listed["result"]["people"]
    # Nothing about the Person is written to any BehavesWell Core Store.
    assert person_id not in str({k: v for k, v in hass_storage.items() if k.startswith("htbw")})


async def test_only_an_administrator_can_add_a_person(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    """Home Assistant itself refuses a non-administrator's native creation.

    Verifies BW-REQ-1857 (backend enforcement; BehavesWell Core is never a privileged
    proxy for a native administrator operation: it has no People write command).
    """
    assert await async_setup_component(hass, "person", {})
    reader = await hass_ws_client(hass, hass_read_only_access_token)

    refused = await _call(reader, {"type": "person/create", "name": "Robin"})

    assert not refused["success"]
    assert refused["error"]["code"] == "unauthorized"
    assert hass.states.async_all("person") == []
