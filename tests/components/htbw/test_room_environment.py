"""Room Environment in Room Setup (#226 Slice 2 remediation; DL-62, DL-157).

Temperature and Humidity of a Physical Place are the native Area settings: BehavesWell
reads them and offers commissioned candidates, never stores a copy and never writes the
setting itself. A Merged Place chooses no constituent's sensor. Synthetic data only.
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

from custom_components.htbw.const import SUBENTRY_TYPE_ROOM

from .conftest import household_entry, room_subentry_data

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
    entry = household_entry(rooms=[room_subentry_data(den.id, "Den", [])])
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
    return next(
        dict(s.data)
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_TYPE_ROOM and s.unique_id == area_id
    )


async def test_native_authority_and_commissioned_candidates(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass)
    await _commission_temperature(client, den.id)
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    env = place["environment"]
    assert env["mode"] == "native" and env["can_change"] is True
    temperature = env["purposes"]["temperature"]
    assert temperature["authority"] == {
        "id": AUTHORITY,
        "label": "den_air_temperature",
        "exists": True,
        "available": True,
        "value": "21.5",
        "unit": "°C",
        # A native authority outside Devices & Capabilities needs commissioning (DL-170 J).
        "commissioned": False,
    }
    # Commissioned and available only: the offline sensor is never offered as a new choice,
    # and the native authority is not duplicated as a candidate it never was.
    assert [c["id"] for c in temperature["candidates"]] == [PRESENCE_T]
    # Humidity: nothing configured natively and nothing commissioned. Not configured.
    assert env["purposes"]["humidity"] == {"authority": None, "candidates": []}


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


async def test_non_admin_reads_the_authority_only(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    env = place["environment"]
    assert env["can_change"] is False
    assert env["purposes"]["temperature"]["authority"]["id"] == AUTHORITY
    assert "candidates" not in env["purposes"]["temperature"]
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
    assert place["environment"]["purposes"]["humidity"]["authority"]["id"] == HUMIDITY
    assert place["environment"]["purposes"]["temperature"]["authority"]["id"] == AUTHORITY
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
    assert env["mode"] == "merged" and env["can_change"] is False
    constituents = env["purposes"]["temperature"]["constituents"]
    assert {(c["name"], c["authority"]["id"]) for c in constituents} == {
        ("Kitchen", "sensor.kitchen_temperature"),
        ("Dining", "sensor.dining_temperature"),
    }
    # No Merged Place authority is picked from a constituent, and nothing is averaged.
    assert "authority" not in env["purposes"]["temperature"]
    assert "candidates" not in env["purposes"]["temperature"]


def test_backend_never_writes_the_native_setting() -> None:
    import custom_components.htbw as package

    root = Path(package.__file__).parent
    for path in root.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "temperature_entity_id=" not in source, path.name
        assert "humidity_entity_id=" not in source, path.name
        assert '"config/area_registry/update"' not in source, path.name
