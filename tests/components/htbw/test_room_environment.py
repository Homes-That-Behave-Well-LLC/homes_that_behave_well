"""Room Environment in Room Setup (#226 Slice 2; DL-62, DL-157, DL-171).

Room Environment is derived from commissioned Devices & Capabilities sources only: zero
is not configured, one is used, several need the household's choice. A native Area
setting never fills a row by itself; BehavesWell never stores a copy and never writes
it. A Merged Place chooses none among several until an administrator records one
(test_environment_authority.py). Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from .conftest import household_entry, place, room_record

AUTHORITY = "sensor.den_air_temperature"
PRESENCE_T = "sensor.den_presence_temperature"
OFFLINE_T = "sensor.den_offline_temperature"
HUMIDITY = "sensor.den_air_humidity"


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _sensor(
    hass: HomeAssistant, entity_id: str, area_id: str, device_class: str, state: str, unit: str
) -> None:
    object_id = entity_id.split(".", 1)[1]
    registry = er.async_get(hass)
    registry.async_get_or_create("sensor", "synthetic", object_id, suggested_object_id=object_id)
    registry.async_update_entity(entity_id, area_id=area_id)
    hass.states.async_set(
        entity_id,
        state,
        {"device_class": device_class, "unit_of_measurement": unit, "friendly_name": object_id},
    )


@pytest.fixture
async def den(hass: HomeAssistant) -> ar.AreaEntry:
    """A Den whose native Area names its temperature source; humidity is unset."""
    area = ar.async_get(hass).async_create("Den")
    _sensor(hass, AUTHORITY, area.id, "temperature", "21.5", "°C")
    _sensor(hass, PRESENCE_T, area.id, "temperature", "22.1", "°C")
    _sensor(hass, OFFLINE_T, area.id, "temperature", "unavailable", "°C")
    _sensor(hass, HUMIDITY, area.id, "humidity", "48", "%")
    return ar.async_get(hass).async_update(area.id, temperature_entity_id=AUTHORITY)


@pytest.fixture
async def household(hass: HomeAssistant, den: ar.AreaEntry) -> MockConfigEntry:
    entry = household_entry(rooms=[room_record(den.id, "Den", [])])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _commission_temperature(client: Any, area_id: str) -> None:
    """Commission two more temperature sensors through Devices & Capabilities."""
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": area_id,
            "selections": {},
            "vocabulary": [
                {
                    "name": "Den sensors",
                    "capability": "temperature",
                    "entity_ids": [PRESENCE_T, OFFLINE_T],
                }
            ],
        },
    )
    assert response["success"], response


def _room_data(entry: MockConfigEntry, area_id: str) -> dict[str, Any]:
    record = place(entry, area_id)
    assert record is not None
    return dict(record.data)


async def _set_vocabulary(client: Any, area_id: str, entity_ids: list[str]) -> None:
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": area_id,
            "selections": {},
            "vocabulary": (
                [{"name": "Den sensors", "capability": "temperature", "entity_ids": entity_ids}]
                if entity_ids
                else []
            ),
        },
    )
    assert response["success"], response


async def test_environment_derives_only_from_commissioned_sources(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass)

    async def temperature() -> dict[str, Any]:
        place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
        return place["environment"]["purposes"]["temperature"]

    native = {
        "id": AUTHORITY,
        "label": "den_air_temperature",
        "exists": True,
        "available": True,
        "value": "21.5",
        "unit": "°C",
    }
    # Nothing commissioned: not configured, although the native Area names a source. The
    # native setting is reported to administrators, never used to fill the row.
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    env = place["environment"]
    assert env["mode"] == "native" and env["can_change"] is True
    assert env["purposes"]["temperature"] == {
        "selected": None,
        "count": 0,
        "candidates": [],
        "native": native,
    }
    assert env["purposes"]["humidity"] == {
        "selected": None,
        "count": 0,
        "candidates": [],
        "native": None,
    }
    assert env["others"] == {}
    # One commissioned source: used at once, with no confirmation. It differs from the
    # native setting, which is reported and not changed.
    await _set_vocabulary(client, den.id, [PRESENCE_T])
    await hass.async_block_till_done()
    detail = await temperature()
    assert detail["selected"]["id"] == PRESENCE_T and detail["count"] == 1
    assert detail["native"]["id"] == AUTHORITY
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AUTHORITY
    # Several: none is chosen unless the native setting is one of them; nothing averaged.
    await _set_vocabulary(client, den.id, [PRESENCE_T, OFFLINE_T])
    await hass.async_block_till_done()
    detail = await temperature()
    assert detail["selected"] is None and detail["count"] == 2
    assert {c["id"]: c["settable"] for c in detail["candidates"]} == {
        PRESENCE_T: True,
        OFFLINE_T: False,  # unavailable: never offered as a new choice
    }
    await _set_vocabulary(client, den.id, [PRESENCE_T, AUTHORITY])
    await hass.async_block_till_done()
    assert (await temperature())["selected"]["id"] == AUTHORITY
    # Removing the vocabulary: not configured again; the native setting is untouched.
    await _set_vocabulary(client, den.id, [])
    await hass.async_block_till_done()
    detail = await temperature()
    assert detail["selected"] is None and detail["count"] == 0
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AUTHORITY


async def test_adding_a_sensor_never_replaces_the_native_authority(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass)
    await _commission_temperature(client, den.id)
    await hass.async_block_till_done()
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AUTHORITY
    # BehavesWell keeps no copy of the native setting in the Room.
    assert AUTHORITY not in str(_room_data(household, den.id))


async def test_non_admin_reads_the_source_in_use_only(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    temperature = place["environment"]["purposes"]["temperature"]
    # Not commissioned: not configured, and the native setting is not exposed here.
    assert temperature == {"selected": None, "count": 0}
    admin = await hass_ws_client(hass)
    await _set_vocabulary(admin, den.id, [AUTHORITY])
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    env = place["environment"]
    assert env["can_change"] is False
    assert env["purposes"]["temperature"]["selected"]["id"] == AUTHORITY
    assert "candidates" not in env["purposes"]["temperature"]
    assert "native" not in env["purposes"]["temperature"]
    assert PRESENCE_T not in str(place)


async def test_native_change_needs_an_administrator_through_home_assistant(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den: ar.AreaEntry,
) -> None:
    """The panel changes the native setting only through Core's admin-only Area update."""
    assert await async_setup_component(hass, "config", {})
    user = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _call(
        user,
        {"type": "config/area_registry/update", "area_id": den.id, "humidity_entity_id": HUMIDITY},
    )
    assert refused["error"]["code"] == "unauthorized"
    assert ar.async_get(hass).async_get_area(den.id).humidity_entity_id is None

    admin = await hass_ws_client(hass)
    accepted = await _call(
        admin,
        {"type": "config/area_registry/update", "area_id": den.id, "humidity_entity_id": HUMIDITY},
    )
    assert accepted["success"]
    place = (await _call(admin, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    humidity = place["environment"]["purposes"]["humidity"]
    assert humidity["native"]["id"] == HUMIDITY
    # A native setting alone never configures the BehavesWell row (DL-171 §7).
    assert humidity["selected"] is None
    assert place["environment"]["purposes"]["temperature"]["native"]["id"] == AUTHORITY
    # Core refuses a source of the wrong kind; nothing changes.
    wrong = await _call(
        admin,
        {"type": "config/area_registry/update", "area_id": den.id, "humidity_entity_id": AUTHORITY},
    )
    assert not wrong["success"]
    assert ar.async_get(hass).async_get_area(den.id).humidity_entity_id == HUMIDITY


async def test_merged_place_shows_each_area_and_chooses_none(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    floor = fr.async_get(hass).async_create("Ground")
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen", floor_id=floor.floor_id)
    dining = areas.async_create("Dining", floor_id=floor.floor_id)
    _sensor(hass, "sensor.kitchen_temperature", kitchen.id, "temperature", "20", "°C")
    _sensor(hass, "sensor.dining_temperature", dining.id, "temperature", "23", "°C")
    areas.async_update(kitchen.id, temperature_entity_id="sensor.kitchen_temperature")
    areas.async_update(dining.id, temperature_entity_id="sensor.dining_temperature")
    entry = household_entry(rooms=[])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    created = await _call(
        client,
        {"type": "htbw/merged_places/create", "area_ids": [kitchen.id, dining.id], "name": "Great"},
    )
    assert created["success"], created
    await hass.async_block_till_done()
    merged_id = created["result"]["merged_id"]
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    env = place["environment"]
    # An administrator may record the Merged Place's own choice (DEC-13 59.2(a)).
    assert env["mode"] == "merged" and env["can_change"] is True
    # The constituents' native settings never fill the Merged Place's rows.
    assert env["purposes"]["temperature"] == {
        "selected": None,
        "count": 0,
        "candidates": [],
        "recorded": False,
        "commissioned": True,
    }
    temperatures = ["sensor.kitchen_temperature", "sensor.dining_temperature"]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {},
            "vocabulary": [
                {"name": "Temperatures", "capability": "temperature", "entity_ids": temperatures}
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    temperature = place["environment"]["purposes"]["temperature"]
    # Several: listed, none picked on the Merged Place's behalf, nothing averaged.
    assert temperature["selected"] is None and temperature["count"] == 2
    assert {c["id"] for c in temperature["candidates"]} == set(temperatures)


def test_backend_never_writes_the_native_setting() -> None:
    import custom_components.htbw as package

    root = Path(package.__file__).parent
    for path in root.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "temperature_entity_id=" not in source, path.name
        assert "humidity_entity_id=" not in source, path.name
        assert '"config/area_registry/update"' not in source, path.name
