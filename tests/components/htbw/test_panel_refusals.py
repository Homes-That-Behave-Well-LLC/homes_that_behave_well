"""What the panel's commands answer when a change can't be made (WP-70, #259).

Every command answers with its own error while Core is not loaded, and a Place that is missing,
unreadable or changed by someone else is refused with nothing written. Synthetic data only.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import websocket
from custom_components.htbw.commissioning import CommissioningError, Holder
from custom_components.htbw.const import RECORD_MERGED, RECORD_PLACE

from .test_merged_places import _call, _merge, _records, home  # noqa: F401

NAME = "synthetic"
ROOM = {"area_id": NAME, "selections": {}}
COMMANDS: list[dict[str, Any]] = [
    {"type": websocket.COMMAND_PLACES_LIST},
    {"type": websocket.COMMAND_PLACES_GET, "area_id": NAME},
    {
        "type": websocket.COMMAND_PLACE_VOLUME_SET,
        "area_id": NAME,
        "volume": "duck",
        "value": 1,
    },
    {"type": websocket.COMMAND_PLACE_LIGHT_SET, "area_id": NAME, "light": NAME, "level": 1},
    {"type": websocket.COMMAND_ASSETS_RESEARCH, "asset_id": NAME},
    {"type": websocket.COMMAND_PEOPLE_LIST},
    {"type": websocket.COMMAND_PEOPLE_GET, "person_id": NAME},
    {"type": websocket.COMMAND_SETUP_RESET, "person_id": NAME},
    {"type": websocket.COMMAND_FOLLOW_STOP},
    {"type": websocket.COMMAND_PLAYLIST_GET, "person_id": NAME},
    {"type": websocket.COMMAND_PLAYLIST_SAVE, "person_id": NAME, "uri": None},
    {"type": websocket.COMMAND_ROOMS_CREATE, **ROOM},
    {"type": websocket.COMMAND_ROOMS_UPDATE, **ROOM},
    {"type": websocket.COMMAND_MERGED_CREATE, "area_ids": [NAME], "name": NAME},
    {"type": websocket.COMMAND_MERGED_UPDATE, "merged_id": NAME, "selections": {}},
    {"type": websocket.COMMAND_MERGED_UNMERGE_PLAN, "merged_id": NAME},
    {"type": websocket.COMMAND_MERGED_UNMERGE, "merged_id": NAME},
    {"type": websocket.COMMAND_ENVIRONMENT_UPDATE, "place_id": NAME, "authority": {}},
    {"type": websocket.COMMAND_SETTINGS_ROLES_GET},
    {"type": websocket.COMMAND_SETTINGS_ROLES_SAVE},
    {"type": websocket.COMMAND_SETTINGS_POSTURES_SAVE},
    {"type": websocket.COMMAND_SETTINGS_ASSET_TYPES_SAVE},
    {"type": websocket.COMMAND_SETTINGS_HOME_SAVE, "changes": {}},
    {"type": websocket.COMMAND_CONCIERGE_GET, "person_id": None},
    {"type": websocket.COMMAND_CONCIERGE_SAVE, "person_id": None},
    {"type": websocket.COMMAND_CONNECTIONS_GET, "person_id": NAME},
    {"type": websocket.COMMAND_CONNECTIONS_SAVE, "person_id": NAME, "vocabulary": []},
    {"type": websocket.COMMAND_OPERATIONAL_TRUST_GET, "subject": "home"},
    {"type": websocket.COMMAND_OPERATIONAL_TRUST_SAVE, "subject": "home", "changes": {}},
    {"type": websocket.COMMAND_SETTINGS_CAPABILITIES_REFRESH},
    {"type": websocket.COMMAND_ASSETS_LIST},
    {"type": websocket.COMMAND_ASSETS_GET, "asset_id": NAME},
    {"type": websocket.COMMAND_ASSETS_SAVE, "asset_id": None, "changes": {}},
    {"type": websocket.COMMAND_ASSETS_REMOVE, "asset_id": NAME},
    {"type": websocket.COMMAND_ASSETS_CHECKED, "asset_id": NAME},
    {"type": websocket.COMMAND_ASSETS_ADVICE, "key": NAME, "declined": True},
    {"type": websocket.COMMAND_ASSETS_PROFILE, "asset_id": NAME},
    {"type": websocket.COMMAND_ASSETS_INSURANCE, "asset_ids": [NAME]},
    {"type": websocket.COMMAND_ASSETS_DUTIES, "asset_id": NAME},
    {"type": websocket.COMMAND_PLACE_POSTURES_SETUP, "area_id": NAME, "enabled": True},
    {"type": websocket.COMMAND_PLACE_POSTURE_SET, "area_id": NAME, "posture_id": NAME},
]


async def test_every_command_says_so_while_core_is_not_loaded(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """The panel can stay open while Core is unloaded; nothing is answered as if it were."""
    client = await hass_ws_client(hass)
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    for command in COMMANDS:
        answer = await _call(client, command)
        assert answer["error"]["code"] == websocket.ERR_NOT_LOADED, command["type"]


def _swap(entry: MockConfigEntry, key: str, **data: Any) -> None:
    """Change what one loaded Place record holds."""
    entry.runtime_data.records = [
        replace(r, data={**r.data, **data}) if r.key == key else r
        for r in entry.runtime_data.records
    ]


def _refused(answer: dict[str, Any], code: str) -> None:
    assert not answer["success"], answer
    assert answer["error"]["code"] == code


async def test_a_room_that_is_missing_or_unreadable_is_not_saved(
    hass: HomeAssistant,
    home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A Room's save is refused with the reason, and what is stored stays."""
    entry, kitchen, dining = home["entry"], home["kitchen"].id, home["dining"].id
    client = await hass_ws_client(hass)
    create = {"type": websocket.COMMAND_ROOMS_CREATE, "selections": {}}
    update = {"type": websocket.COMMAND_ROOMS_UPDATE, "selections": {}}
    lights = {"type": websocket.COMMAND_ENVIRONMENT_UPDATE, "place_id": kitchen}
    nameless = [{"name": "", "capability": "lighting", "entity_ids": ["light.synthetic"]}]
    speaker = {"spoken_response_output": ["media_player.not_commissioned"]}
    before = dict(_records(entry, RECORD_PLACE))

    _refused(await _call(client, {**create, "area_id": "nowhere"}), websocket.ERR_NOT_FOUND)
    _refused(await _call(client, {**update, "area_id": "nowhere"}), websocket.ERR_NOT_FOUND)
    for command in ({**create, "area_id": dining}, {**update, "area_id": kitchen}):
        _refused(await _call(client, {**command, "vocabulary": nameless}), "vocabulary_empty_name")
        answer = await _call(client, {**command, "selections": speaker})
        _refused(answer, "interaction_not_commissioned")
    _refused(
        await _call(client, {**lights, "place_id": "nowhere", "authority": {}}),
        websocket.ERR_NOT_FOUND,
    )
    _refused(await _call(client, {**lights, "authority": {}}), websocket.ERR_INVALID_FORMAT)
    assert _records(entry, RECORD_PLACE) == before

    _swap(entry, kitchen, room_id=1)
    choice = {"authority": {"illuminance": "sensor.synthetic"}}
    _refused(await _call(client, {**update, "area_id": kitchen}), websocket.ERR_UNREADABLE_ROOM)
    _refused(await _call(client, {**lights, **choice}), websocket.ERR_UNREADABLE_ROOM)


async def test_a_save_someone_else_got_to_first_is_refused(
    hass: HomeAssistant,
    home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """CR-2: a commit refused for any reason is reported, never shown as saved."""
    kitchen, dining, hall = home["kitchen"].id, home["dining"].id, home["hall"].id
    client = await hass_ws_client(hass)
    merged_id = (await _merge(client, [kitchen, dining]))["result"]["merged_id"]
    create = {"type": websocket.COMMAND_ROOMS_CREATE, "area_id": hall, "selections": {}}
    update = {"type": websocket.COMMAND_ROOMS_UPDATE, "area_id": kitchen, "selections": {}}
    merged = {"type": websocket.COMMAND_MERGED_UPDATE, "merged_id": merged_id, "selections": {}}
    source = {
        "type": websocket.COMMAND_ENVIRONMENT_UPDATE,
        "place_id": kitchen,
        "authority": {"illuminance": "sensor.synthetic"},
    }
    with (
        patch.object(websocket, "async_commit", side_effect=CommissioningError("changed")),
        patch.object(websocket, "choice_eligible", return_value=True),
    ):
        _refused(await _call(client, create), websocket.ERR_ALREADY_CONFIGURED)
        for command in (update, merged, source):
            _refused(await _call(client, command), "changed")
    with patch.object(websocket, "async_commit", side_effect=CommissioningError("not_saved")):
        _refused(await _call(client, create), "not_saved")


async def test_a_merged_place_that_cannot_be_saved_is_refused(
    hass: HomeAssistant,
    home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-162: a bad name, selection or group, no Area left, or stored data that can't be read."""
    entry, kitchen, dining = home["entry"], home["kitchen"].id, home["dining"].id
    client = await hass_ws_client(hass)
    merged_id = (await _merge(client, [kitchen, dining]))["result"]["merged_id"]
    update = {"type": websocket.COMMAND_MERGED_UPDATE, "merged_id": merged_id, "selections": {}}
    plan = {"type": websocket.COMMAND_MERGED_UNMERGE_PLAN, "merged_id": merged_id}
    before = dict(_records(entry, RECORD_MERGED))

    _refused(await _call(client, {**update, "name": " "}), "name_required")
    _refused(await _call(client, {**update, "name": "x" * 500}), "name_too_long")
    answer = await _call(client, {**update, "selections": {"unknown": ["light.synthetic"]}})
    _refused(answer, websocket.ERR_INVALID_FORMAT)
    nameless = [{"name": "", "capability": "lighting", "entity_ids": ["light.synthetic"]}]
    _refused(await _call(client, {**update, "vocabulary": nameless}), "vocabulary_empty_name")
    speaker = {"spoken_response_output": ["media_player.not_commissioned"]}
    answer = await _call(client, {**update, "selections": speaker})
    _refused(answer, "interaction_not_commissioned")
    assert _records(entry, RECORD_MERGED) == before

    with patch.object(websocket, "unsupported_assignments", return_value=["synthetic"]):
        room = {"type": websocket.COMMAND_ROOMS_UPDATE, "area_id": kitchen, "selections": {}}
        for command in (plan, room):
            _refused(await _call(client, command), websocket.ERR_UNSUPPORTED_REFERENCE_TYPE)
    with patch.object(
        websocket, "place_holders", return_value=([], Holder(merged_id, merged_id, None))
    ):
        _refused(await _call(client, update), websocket.ERR_NOT_FOUND)
    _swap(entry, merged_id, area_ids="kitchen")
    for command in (plan, update):
        _refused(await _call(client, command), websocket.ERR_UNREADABLE_ROOM)
    # The Places list still answers: only the unreadable Merged Place is affected.
    assert (await _call(client, {"type": websocket.COMMAND_PLACES_LIST}))["success"]
    assert ar.async_get(hass).async_get_area(kitchen) is not None
