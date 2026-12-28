"""Room Postures: household vocabulary, Place participation and current posture (DL-236).

Core Settings keeps the household's Room Posture vocabulary (seeded Awake, Night and
Disrupted, the vocabulary the Reference Home operates); Place Setup says whether a Room
uses it; Place Overview shows the current posture and lets a Person whose role is permitted
the Room Posture function change it. No default posture is invented, the current posture
is operational state held for the running Core only, and adding a posture creates no
behaviour. Each Settings card saves on its own. Verifies the DL-236 obligations listed in
the test-requirement map. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import (
    FUNCTIONS,
    FunctionOutcome,
    apply_function_permissions,
    evaluate_function,
)
from custom_components.htbw.room_postures import (
    CONF_ROOM_POSTURES,
    FUNCTION_ROOM_POSTURE,
    PostureError,
    active_postures,
    apply_posture_changes,
    participates,
    posture_registry,
)
from custom_components.htbw.storage import records_from_content
from custom_components.htbw.websocket import (
    COMMAND_PLACE_POSTURE_SET,
    COMMAND_PLACE_POSTURES_SETUP,
    COMMAND_PLACES_GET,
    COMMAND_SETTINGS_POSTURES_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .conftest import household_entry, room_record
from .test_person_setup import _person

AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"
ADMIN_PERSON = "synthetic_admin_person"
MEMBER_PERSON = "synthetic_member_person"


# The vocabulary itself (pure) -------------------------------------------------------------
def _postures(content: dict[str, Any], **changes: Any) -> None:
    apply_posture_changes(
        content,
        adds=changes.get("adds", {}),
        renames=changes.get("renames", {}),
        retires=changes.get("retires", []),
        in_use=changes.get("in_use", set()),
        actor=ACTOR,
        at=AT,
    )


def test_the_vocabulary_is_seeded_with_the_postures_in_operation_and_nothing_else() -> None:
    """A: seeded Awake, Night, Disrupted (the Reference Home's); no other default."""
    postures = active_postures({})
    assert [(p.posture_id, p.shown_name, p.seeded) for p in postures] == [
        ("awake", "Awake", True),
        ("night", "Night", True),
        ("disrupted", "Disrupted", True),
    ]
    # Nothing is stored until the household changes something.
    assert posture_registry({})["awake"].name is None


def test_postures_are_added_renamed_and_retired_by_stable_identifier() -> None:
    """B, C, D: add and rename keep identifiers; a current posture is never retired."""
    content: dict[str, Any] = {}
    _postures(content, adds={"posture~nap": "Nap"}, renames={"night": "Sleep"})
    registry = posture_registry(content)
    assert registry["night"].shown_name == "Sleep"
    assert registry["posture~nap"].name == "Nap"
    assert content["postures"]["night"]["changed"] == {"at": AT, "actor": ACTOR}
    # Names stay unique, case ignored; an added posture needs a minted identifier.
    with pytest.raises(PostureError, match="posture_name_taken"):
        _postures(copy.deepcopy(content), adds={"posture~x": " sleep "})
    with pytest.raises(PostureError, match="invalid_settings"):
        _postures(copy.deepcopy(content), adds={"nap2": "Nap two"})
    # D: the current posture of a Place is not retired; another one is, and stays recorded.
    with pytest.raises(PostureError, match="posture_in_use"):
        _postures(copy.deepcopy(content), retires=["posture~nap"], in_use={"posture~nap"})
    _postures(content, retires=["disrupted"])
    assert content["postures"]["disrupted"]["status"] == "retired"
    assert [p.posture_id for p in active_postures(content)] == ["awake", "night", "posture~nap"]
    with pytest.raises(PostureError, match="no_such_posture"):
        _postures(copy.deepcopy(content), renames={"disrupted": "Back"})
    # The vocabulary is part of htbw.household and is checked whole with it (fail closed).
    records_from_content(content)
    with pytest.raises(ValueError):
        records_from_content({"postures": {"awake": {"name": 3}}})


def test_participation_is_an_explicit_choice_that_defaults_to_no() -> None:
    """E, F, K: a Place takes part only when chosen; a malformed choice is unreadable."""
    assert participates({}) is False
    assert participates({CONF_ROOM_POSTURES: True}) is True
    with pytest.raises(ValueError):
        participates({CONF_ROOM_POSTURES: "yes"})


def test_room_posture_is_a_default_denied_function_of_its_own() -> None:
    """H, I, F (DL-235): Room Posture permits nobody until roles are chosen."""
    assert FUNCTION_ROOM_POSTURE in FUNCTIONS
    household: dict[str, Any] = {"people": {}}
    trust: dict[str, Any] = {}

    def decide(catalog: dict[str, frozenset[str]]) -> FunctionOutcome:
        return evaluate_function(
            household,
            trust,
            catalog,
            resolved_person_id=None,
            function=FUNCTION_ROOM_POSTURE,
            operation="control",
        ).outcome

    catalog = {FUNCTION_ROOM_POSTURE: frozenset({"view", "control"})}
    assert decide(catalog) is FunctionOutcome.NOT_PERMITTED
    apply_function_permissions(
        trust,
        changes={FUNCTION_ROOM_POSTURE: {"control": ["guest"]}},
        roles={"household", "guest"},
        actor=ACTOR,
        at=AT,
    )
    assert decide(catalog) is FunctionOutcome.ROLE_PERMITS
    # No Place uses Room Postures: the function is unavailable and permits nothing.
    assert decide({}) is FunctionOutcome.FUNCTION_UNAVAILABLE


# Through Home Assistant -------------------------------------------------------------------
async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    response: dict[str, Any] = await client.receive_json()
    return response


async def _member(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> tuple[Any, Any]:
    """A non-administrator user linked to a Person, and their client."""
    user = MockUser(name="member").add_to_hass(hass)
    _person(hass, MEMBER_PERSON, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return user, await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


@pytest.fixture
async def home(hass: HomeAssistant, hass_admin_user: MockUser) -> dict[str, Any]:
    """Two Rooms on one Floor (Den and Study) and an unconfigured Area (Hall)."""
    floor = fr.async_get(hass).async_create("Ground")
    areas = ar.async_get(hass)
    den = areas.async_create("Den", floor_id=floor.floor_id)
    study = areas.async_create("Study", floor_id=floor.floor_id)
    hall = areas.async_create("Hall", floor_id=floor.floor_id)
    _person(hass, ADMIN_PERSON, hass_admin_user.id)
    entry = household_entry(
        rooms=[room_record(den.id, "Den", []), room_record(study.id, "Study", [])]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {"entry": entry, "den": den.id, "study": study.id, "hall": hall.id}


def _content(entry: MockConfigEntry, key: str = STORE_HOUSEHOLD) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[key].document["content"]
    return content


def _record_data(entry: MockConfigEntry, area_id: str) -> dict[str, Any]:
    data: dict[str, Any] = _content(entry)["places"][area_id]["data"]
    return data


async def _posture(client: Any, area_id: str) -> dict[str, Any]:
    response = await _call(client, {"type": COMMAND_PLACES_GET, "area_id": area_id})
    assert response["success"], response
    posture: dict[str, Any] = response["result"]["posture"]
    return posture


async def _participate(client: Any, area_id: str, enabled: bool) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": area_id, "enabled": enabled}
    )


async def _set(client: Any, area_id: str, posture_id: str) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_PLACE_POSTURE_SET, "area_id": area_id, "posture_id": posture_id}
    )


async def _permit(client: Any, **operations: list[str]) -> None:
    response = await _call(
        client,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {FUNCTION_ROOM_POSTURE: operations}},
    )
    assert response["success"], response


async def _give_role(client: Any, person_id: str, role: str = "household") -> None:
    response = await _call(
        client,
        {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, "household_role": role},
    )
    assert response["success"], response


async def test_a_place_takes_part_only_when_setup_says_so_and_nothing_else_changes(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """E, F, K, L: the flag is the only change; no default posture; off ends the posture."""
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    assert await _posture(client, den) == {"supported": True, "readable": True, "enabled": False}
    before = copy.deepcopy(_record_data(entry, den))
    trust_before = copy.deepcopy(_content(entry, STORE_TRUST))
    response = await _participate(client, den, True)
    assert response["success"], response
    after = _record_data(entry, den)
    assert after == {**before, CONF_ROOM_POSTURES: True}
    assert _content(entry, STORE_TRUST) == trust_before
    # Room Posture is now an available function; nobody may use it until roles are chosen.
    view = (await _call(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    (function,) = [f for f in view["functions"] if f["function"] == FUNCTION_ROOM_POSTURE]
    assert function == {
        "function": FUNCTION_ROOM_POSTURE,
        "category": "behaveswell",
        "applies": {"view": True, "control": True},
        "available": True,
        "view": [],
        "control": [],
    }
    assert view["posture_places"] == ["Den"]
    posture = await _posture(client, den)
    assert posture["enabled"] is True and posture["can_view"] is False
    assert "current" not in posture and "options" not in posture
    # Saving the Room's other Setup keeps the choice (Place configuration preserved).
    saved = await _call(client, {"type": "htbw/rooms/update", "area_id": den, "selections": {}})
    assert saved["success"], saved
    assert _record_data(entry, den)[CONF_ROOM_POSTURES] is True
    # Permitted now: no posture is assumed (not established).
    await _give_role(client, ADMIN_PERSON)
    await _permit(client, view=["household"], control=["household"])
    posture = await _posture(client, den)
    assert posture["current"] is None and posture["can_control"] is True
    assert [o["name"] for o in posture["options"]] == ["Awake", "Night", "Disrupted"]
    assert (await _set(client, den, "night"))["success"]
    # Turning participation off ends the current posture; on again, not established.
    assert (await _participate(client, den, False))["success"]
    assert _record_data(entry, den)[CONF_ROOM_POSTURES] is False
    assert (await _set(client, den, "awake"))["error"]["code"] == "posture_not_participating"
    assert (await _participate(client, den, True))["success"]
    assert (await _posture(client, den))["current"] is None
    # An Area that is not a Room has no Room Posture.
    assert (await _participate(client, home["hall"], True))["error"]["code"] == "not_found"


async def test_only_a_permitted_role_changes_the_current_posture(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
) -> None:
    """G, H, I, Q: server-side, by the linked Person's role; administration permits nothing."""
    entry, den, study = home["entry"], home["den"], home["study"]
    admin = await hass_ws_client(hass)
    _, member = await _member(hass, hass_ws_client)
    assert (await _participate(admin, den, True))["success"]
    configured = copy.deepcopy(_record_data(entry, den))
    # Nobody is permitted yet: not the administrator, not the member.
    assert (await _set(admin, den, "night"))["error"]["code"] == "not_authorized"
    assert (await _set(member, den, "night"))["error"]["code"] == "not_authorized"
    await _give_role(admin, MEMBER_PERSON)
    await _permit(admin, control=["household"])
    # The member's role is permitted; the administrator holds no role, so still nothing.
    response = await _set(member, den, "night")
    assert response["success"], response
    current = response["result"]["current"]
    assert current["posture_id"] == "night" and current["name"] == "Night"
    assert entry.runtime_data.postures[den].actor_person_id == MEMBER_PERSON
    assert (await _set(admin, den, "awake"))["error"]["code"] == "not_authorized"
    admin_view = await _posture(admin, den)
    assert admin_view["can_view"] is False and "current" not in admin_view
    # Not a Room that takes part, not an active posture, or a non-admin Setup change.
    assert (await _set(member, study, "night"))["error"]["code"] == "posture_not_participating"
    assert (await _set(member, den, "posture~none"))["error"]["code"] == "no_such_posture"
    assert (await _participate(member, study, True))["error"]["code"] == "unauthorized"
    assert (
        await _call(member, {"type": COMMAND_SETTINGS_POSTURES_SAVE, "adds": {"new:1": "Nap"}})
    )["error"]["code"] == "unauthorized"
    # Removing the role's permission takes effect at once.
    await _permit(admin, control=[])
    assert (await _set(member, den, "awake"))["error"]["code"] == "not_authorized"
    # Changing the current posture never touches configuration.
    assert _record_data(entry, den) == configured
    assert "postures" not in _content(entry)


async def test_the_posture_vocabulary_saves_on_its_own_and_creates_no_behaviour(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """B, C, D, J, N, O, P: each Settings card's save changes only its own records."""
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    assert (await _participate(client, den, True))["success"]
    await _give_role(client, ADMIN_PERSON)
    await _permit(client, view=["household"], control=["household"])
    assert (await _set(client, den, "night"))["success"]
    trust_before = copy.deepcopy(_content(entry, STORE_TRUST))
    roles_before = copy.deepcopy(_content(entry).get("roles"))
    places_before = copy.deepcopy(_content(entry)["places"])
    response = await _call(
        client,
        {
            "type": COMMAND_SETTINGS_POSTURES_SAVE,
            "adds": {"new:1": "Nap"},
            "renames": {"night": "Sleep"},
        },
    )
    assert response["success"], response
    view = response["result"]
    postures = {p["name"] or p["default_name"]: p for p in view["postures"]}
    assert set(postures) == {"Awake", "Sleep", "Disrupted", "Nap"}
    assert postures["Sleep"]["posture_id"] == "night"
    assert postures["Sleep"]["current_in"] == ["Den"]
    assert postures["Nap"]["posture_id"].startswith("posture~")
    # C: the rename keeps the Den's current posture; it now shows the new name.
    assert (await _posture(client, den))["current"]["name"] == "Sleep"
    # J, N, O: nothing else changed: no permission, role or Place configuration.
    assert _content(entry, STORE_TRUST) == trust_before
    assert _content(entry).get("roles") == roles_before
    assert _content(entry)["places"] == places_before
    # D: the Den's current posture cannot be retired; once changed, it can.
    refused = await _call(client, {"type": COMMAND_SETTINGS_POSTURES_SAVE, "retires": ["night"]})
    assert refused["error"]["code"] == "posture_in_use"
    assert (await _set(client, den, "awake"))["success"]
    retired = await _call(client, {"type": COMMAND_SETTINGS_POSTURES_SAVE, "retires": ["night"]})
    assert retired["success"], retired
    assert _content(entry)["postures"]["night"]["status"] == "retired"
    assert "night" not in {o["posture_id"] for o in (await _posture(client, den))["options"]}
    # N: the Roles card's save leaves the vocabulary as it is.
    postures_before = copy.deepcopy(_content(entry)["postures"])
    saved = await _call(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "adds": {"new:1": "Nanny"}})
    assert saved["success"], saved
    assert _content(entry)["postures"] == postures_before


async def test_current_posture_is_not_kept_across_a_restart(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """S: the vocabulary and participation persist; the current posture does not."""
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    assert (await _participate(client, den, True))["success"]
    await _give_role(client, ADMIN_PERSON)
    await _permit(client, view=["household"], control=["household"])
    assert (
        await _call(client, {"type": COMMAND_SETTINGS_POSTURES_SAVE, "adds": {"new:1": "Nap"}})
    )["success"]
    assert (await _set(client, den, "night"))["success"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    posture = await _posture(client, den)
    assert posture["enabled"] is True and posture["current"] is None
    assert "Nap" in {o["name"] for o in posture["options"]}


async def test_a_merged_place_and_its_members_are_not_offered_room_posture(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """M: no approved Merged Place rule, so nothing is propagated or offered."""
    entry, den, study = home["entry"], home["den"], home["study"]
    client = await hass_ws_client(hass)
    assert (await _participate(client, den, True))["success"]
    merged = await _call(
        client,
        {"type": "htbw/merged_places/create", "area_ids": [den, study], "name": "Great Room"},
    )
    assert merged["success"], merged
    merged_id = merged["result"]["merged_id"]
    # The member's own stored choice is kept, but neither member nor overlay takes part.
    assert _record_data(entry, den)[CONF_ROOM_POSTURES] is True
    assert (await _posture(client, merged_id)) == {"supported": False}
    assert (await _participate(client, den, False))["error"]["code"] == "posture_not_supported"
    assert (await _participate(client, merged_id, True))["error"]["code"] == (
        "posture_not_supported"
    )
    view = (await _call(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert view["posture_places"] == []
    assert FUNCTION_ROOM_POSTURE not in {f["function"] for f in view["functions"]}
