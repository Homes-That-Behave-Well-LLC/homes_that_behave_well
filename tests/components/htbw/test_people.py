"""People for the BehavesWell Core panel (WP-20, CAP-020; Issue #267).

Home Assistant owns People and Users: the panel adds and edits a Person, and adds a
sign-in, through Home Assistant's own commands, and BehavesWell Core reads every Person
live, storing nothing. Deleting a Person stays Home Assistant's own administrative
operation; Core never sends it (DL-228). Home Assistant's own permissions decide who may
do what (DL-227, DL-228).
Synthetic users and Persons only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import people
from custom_components.htbw.people import VOICE_IDENTITY_PRIVATE
from custom_components.htbw.voice_enrollment import EnrollmentBlocker
from custom_components.htbw.websocket import COMMAND_PEOPLE_GET, COMMAND_PEOPLE_LIST

SYNTHETIC_PASSWORD = "synthetic-Passw0rd-for-tests"


def _set_person(
    hass: HomeAssistant,
    slug: str,
    name: str,
    user_id: str | None = None,
    **attributes: Any,
) -> None:
    attrs: dict[str, Any] = {"id": slug, "friendly_name": name, "editable": True, **attributes}
    if user_id is not None:
        attrs["user_id"] = user_id
    hass.states.async_set(f"person.{slug}", "home", attrs)


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    response: dict[str, Any] = await client.receive_json()
    return response


def _card(person_id: str, name: str, **extra: Any) -> dict[str, Any]:
    card: dict[str, Any] = {
        "person_id": person_id,
        "name": name,
        "is_self": False,
        "picture": None,
        "device_trackers": 0,
        "editable": True,
    }
    card.update(extra)
    return card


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
    _set_person(
        hass,
        "sam",
        "Sam",
        "another-user-id",
        entity_picture="/api/image/serve/0123456789abcdef0123456789abcdef/512x512",
        device_trackers=["device_tracker.sam_phone"],
    )
    _set_person(hass, "alex", "alex", hass_admin_user.id)
    _set_person(hass, "robin", "Robin", editable=False)
    hass.states.async_set("person.no_id", "home", {"friendly_name": "Not a stored Person"})
    client = await hass_ws_client(hass)

    response = await _call(client, {"type": COMMAND_PEOPLE_LIST})

    assert response["success"], response
    assert response["result"]["people"] == [
        _card("alex", "alex", is_self=True, can_sign_in=True, set_up=False),
        _card("robin", "Robin", editable=False, can_sign_in=False, set_up=False),
        _card(
            "sam",
            "Sam",
            picture="/api/image/serve/0123456789abcdef0123456789abcdef/512x512",
            device_trackers=1,
            can_sign_in=True,
            set_up=False,
        ),
    ]
    assert "another-user-id" not in str(response)
    assert hass_admin_user.id not in str(response)

    # A native rename shows at once: the name is read live, never kept.
    _set_person(hass, "sam", "Samantha", "another-user-id")
    renamed = await _call(client, {"type": COMMAND_PEOPLE_LIST})
    assert [p["name"] for p in renamed["result"]["people"]] == ["alex", "Robin", "Samantha"]


async def test_a_household_user_reads_people_and_a_system_user_is_refused(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    """A household member sees the People, but not who can sign in (admin only)."""
    _set_person(hass, "sam", "Sam", "another-user-id")
    reader = await hass_ws_client(hass, hass_read_only_access_token)
    listed = await _call(reader, {"type": COMMAND_PEOPLE_LIST})
    assert listed["result"]["people"] == [_card("sam", "Sam")]
    opened = await _call(reader, {"type": COMMAND_PEOPLE_GET, "person_id": "sam"})
    assert opened["success"], opened
    assert "account" not in opened["result"]
    assert "another-user-id" not in str(opened)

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


async def test_a_person_page_reads_home_assistant_attributes_and_voice_identity(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """The Person page shows Home Assistant's own attributes and Voice Identity status.

    Verifies BW-REQ-2056 (native Persons read by identifier, never copied).
    """
    hass.states.async_set("device_tracker.alex_phone", "home", {"friendly_name": "Alex phone"})
    _set_person(
        hass, "alex", "Alex", hass_admin_user.id, device_trackers=["device_tracker.alex_phone"]
    )
    client = await hass_ws_client(hass)

    response = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": "alex"})

    assert response["success"], response
    result = response["result"]
    assert result["presence"] == "home"
    assert result["device_trackers"] == [
        {"entity_id": "device_tracker.alex_phone", "name": "Alex phone"}
    ]
    # The test household has no Connected Storage: the first household prerequisite.
    assert result["voice_identity"]["blocker"] == (
        EnrollmentBlocker.EXTERNAL_STORAGE_NOT_CONFIGURED.value
    )
    # Alex is the caller's own Person: their consent shows (WP-21), none given yet.
    assert result["voice_identity"]["consent"]["state"] == "not_given"
    # Administrators see the sign-in, as Home Assistant's own user list shows it.
    assert result["account"]["linked"] is True
    assert result["account"]["administrator"] is True
    assert hass_admin_user.id not in str(response)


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

    async def blocker(user: MockUser, person_id: str) -> str | None:
        person = await people.get_person(hass, setup_integration, user, person_id)
        assert person is not None
        value: str | None = person["voice_identity"]["blocker"]
        return value

    # No consent record exists yet (#225), so a Person's own next step is consent.
    consent = EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    assert await blocker(hass_read_only_user, "sam") != VOICE_IDENTITY_PRIVATE
    assert await blocker(hass_read_only_user, "alex") == VOICE_IDENTITY_PRIVATE
    assert await blocker(hass_admin_user, "alex") == VOICE_IDENTITY_PRIVATE
    others = {await blocker(hass_read_only_user, "alex"), await blocker(hass_admin_user, "alex")}
    assert consent not in others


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
    hass.states.async_set("device_tracker.robin_phone", "home", {"friendly_name": "Robin phone"})
    client = await hass_ws_client(hass)

    created = await _call(
        client,
        {
            "type": "person/create",
            "name": "Robin",
            "device_trackers": ["device_tracker.robin_phone"],
        },
    )
    assert created["success"], created
    person_id = created["result"]["id"]
    await hass.async_block_till_done()

    opened = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert opened["success"], opened
    assert opened["result"]["name"] == "Robin"
    assert opened["result"]["device_trackers"][0]["name"] == "Robin phone"
    assert opened["result"]["account"] == {"linked": False}
    listed = await _call(client, {"type": COMMAND_PEOPLE_LIST})
    assert [p["person_id"] for p in listed["result"]["people"]] == [person_id]
    # Nothing about the Person is written to any BehavesWell Core Store.
    assert person_id not in str({k: v for k, v in hass_storage.items() if k.startswith("htbw")})


async def test_edit_is_native_and_home_assistant_keeps_person_deletion(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Editing is Home Assistant's own person/update; Home Assistant owns the record.

    Core never deletes a Person (DL-228 clause 3): when Home Assistant's own People
    settings delete one, Core reads that live and the Person is gone from BehavesWell.
    Verifies BW-REQ-2291.
    """
    assert await async_setup_component(hass, "person", {})
    client = await hass_ws_client(hass)
    person_id = (await _call(client, {"type": "person/create", "name": "Robin"}))["result"]["id"]
    await hass.async_block_till_done()

    updated = await _call(
        client,
        {"type": "person/update", "person_id": person_id, "name": "Robin Q", "device_trackers": []},
    )
    assert updated["success"], updated
    await hass.async_block_till_done()
    opened = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert opened["result"]["name"] == "Robin Q"

    # Home Assistant's own Settings > People deletion, not BehavesWell Core.
    deleted = await _call(client, {"type": "person/delete", "person_id": person_id})
    assert deleted["success"], deleted
    await hass.async_block_till_done()
    gone = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert gone["error"]["code"] == "not_found"


async def test_allow_login_is_home_assistants_own_user_and_sign_in(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict[str, Any],
) -> None:
    """Allow login: Home Assistant creates the User and its sign-in; Core keeps neither.

    The panel's sequence: person/create, config/auth/create, then
    config/auth_provider/homeassistant/create, then person/update with the user_id.
    Verifies BW-REQ-1857 (Home Assistant is authoritative for Users and Person-User
    associations; a Person may exist without a User).
    """
    assert await async_setup_component(hass, "person", {})
    assert await async_setup_component(hass, "config", {})
    client = await hass_ws_client(hass)
    person_id = (await _call(client, {"type": "person/create", "name": "Robin"}))["result"]["id"]
    user = await _call(
        client,
        {"type": "config/auth/create", "name": "Robin", "group_ids": ["system-users"]},
    )
    assert user["success"], user
    user_id = user["result"]["user"]["id"]
    credentials = await _call(
        client,
        {
            "type": "config/auth_provider/homeassistant/create",
            "user_id": user_id,
            "username": "robin",
            "password": SYNTHETIC_PASSWORD,
        },
    )
    assert credentials["success"], credentials
    linked = await _call(
        client,
        {
            "type": "person/update",
            "person_id": person_id,
            "name": "Robin",
            "user_id": user_id,
            "device_trackers": [],
        },
    )
    assert linked["success"], linked
    await hass.async_block_till_done()

    opened = await _call(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert opened["result"]["account"] == {
        "linked": True,
        "found": True,
        "name": "Robin",
        "username": "robin",
        "administrator": False,
        "local_only": False,
        "active": True,
    }
    assert opened["result"]["can_sign_in"] is True
    assert user_id not in str(opened)
    # The password never reaches BehavesWell Core: no response and no Store holds it.
    assert SYNTHETIC_PASSWORD not in str(opened)
    htbw = {k: v for k, v in hass_storage.items() if k.startswith("htbw")}
    assert SYNTHETIC_PASSWORD not in str(htbw)
    assert user_id not in str(htbw)


async def test_native_administration_stays_with_home_assistant_permissions(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    hass_read_only_user: MockUser,
) -> None:
    """A non-administrator is refused every native administrator operation, directly.

    Hiding a control is never the security (DL-166 clause 5, DL-227): Home Assistant
    itself refuses Person, User and Area administration to a non-administrator, and
    BehavesWell Core has no command of its own that could do it for them. Verifies
    BW-REQ-1857 (backend enforcement; never a privileged proxy) and BW-REQ-2299 (the
    native administration standard).
    """
    assert await async_setup_component(hass, "person", {})
    assert await async_setup_component(hass, "config", {})
    admin = await hass_ws_client(hass)
    person_id = (await _call(admin, {"type": "person/create", "name": "Robin"}))["result"]["id"]
    den = ar.async_get(hass).async_create("Den")
    reader = await hass_ws_client(hass, hass_read_only_access_token)

    for message in (
        {"type": "person/create", "name": "Mallory"},
        {"type": "person/update", "person_id": person_id, "name": "Mallory"},
        {"type": "person/delete", "person_id": person_id},
        {"type": "config/auth/create", "name": "Mallory"},
        {"type": "config/auth/list"},
        {
            "type": "config/auth_provider/homeassistant/create",
            "user_id": hass_read_only_user.id,
            "username": "mallory",
            "password": SYNTHETIC_PASSWORD,
        },
        {"type": "config/area_registry/create", "name": "Pantry"},
        {"type": "config/area_registry/update", "area_id": den.id, "name": "Lair"},
        {"type": "config/area_registry/delete", "area_id": den.id},
    ):
        refused = await _call(reader, message)
        assert not refused["success"], message
        assert refused["error"]["code"] == "unauthorized", message

    await hass.async_block_till_done()
    assert [s.name for s in hass.states.async_all("person")] == ["Robin"]
    assert ar.async_get(hass).async_get_area(den.id) is not None
    assert ar.async_get(hass).async_get_area(den.id).name == "Den"  # type: ignore[union-attr]
    assert ar.async_get(hass).async_get_area_by_name("Pantry") is None


async def test_a_person_may_change_their_own_name_and_picture_natively(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    hass_read_only_user: MockUser,
) -> None:
    """Home Assistant's own person/update_own_profile: the caller's own Person only.

    A household member who is not an administrator may change their own name and picture,
    exactly as Home Assistant permits, and nothing more (DL-227).
    """
    assert await async_setup_component(hass, "person", {})
    admin = await hass_ws_client(hass)
    own = await _call(
        admin, {"type": "person/create", "name": "Sam", "user_id": hass_read_only_user.id}
    )
    person_id = own["result"]["id"]
    reader = await hass_ws_client(hass, hass_read_only_access_token)

    changed = await _call(reader, {"type": "person/update_own_profile", "name": "Samantha"})
    assert changed["success"], changed
    await hass.async_block_till_done()
    opened = await _call(reader, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert opened["result"]["name"] == "Samantha"
    assert opened["result"]["is_self"] is True
