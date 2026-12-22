"""Foundation contract conformance (WP-17, Issue #238; CAP-013).

Verifies the foundation-contract.md guarantees that BehavesWell Core implements today against
the approved Foundation architecture (DEC-24, DL-198): stable identity of Places and Merged
Places, the separation of HTBW objects from native Home Assistant objects, vocabulary as a
household label that never renames a native object, and unknown never rendered as a default.
Guarantees whose object types are not built yet (Assets, People, Pets, Services, Experiences,
Facts and their relationships) are recorded in the WP-17 conformance evidence, not here.
Synthetic Areas, Floors and entities only.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import CONF_ASSIGNMENTS, CONF_ROOM_ID, CONF_VOCABULARY

from .conftest import (
    household_entry,
    merged,
    merged_place_record,
    place,
    room_record,
    stored_household,
    update_place_data,
)

LAMP = "light.study_lamp"
LAMP_NAME = "Study Lamp"
STABLE_PLACE_ID = "place~conformance-0001"
MERGED_ID = "merged~conformance-0002"


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> MockConfigEntry:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _lamp(hass: HomeAssistant, area_id: str) -> None:
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "light",
        "synthetic",
        "study_lamp",
        suggested_object_id="study_lamp",
        original_name=LAMP_NAME,
    )
    registry.async_update_entity(LAMP, area_id=area_id)
    hass.states.async_set(
        LAMP, "off", {"friendly_name": LAMP_NAME, "supported_color_modes": ["brightness"]}
    )


async def test_place_identity_survives_reconfiguration_area_rename_and_reload(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """BW-REQ-0002 and BW-REQ-0030: a Place keeps its HTBW identity through a configuration
    change, a rename of its native Area and a reload of the Integration; the identity is
    Core's own, not the native Area's."""
    area = ar.async_get(hass).async_create("Study")
    _lamp(hass, area.id)
    entry = await _setup(
        hass,
        household_entry(rooms=[room_record(area.id, "Study", [], place_id=STABLE_PLACE_ID)]),
    )
    record = place(entry, area.id)
    assert record is not None and record.record_id == STABLE_PLACE_ID
    assert record.record_id != area.id

    await update_place_data(
        hass,
        entry,
        record,
        {
            CONF_ROOM_ID: area.id,
            CONF_ASSIGNMENTS: [],
            CONF_VOCABULARY: [{"name": "Reading", "capability": "lighting", "entity_ids": [LAMP]}],
        },
    )
    record = place(entry, area.id)
    assert record is not None and record.record_id == STABLE_PLACE_ID

    ar.async_get(hass).async_update(area.id, name="Library")
    await hass.async_block_till_done()
    record = place(entry, area.id)
    assert record is not None and record.record_id == STABLE_PLACE_ID

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    record = place(entry, area.id)
    assert record is not None and record.record_id == STABLE_PLACE_ID
    assert stored_household(hass_storage)["places"][area.id]["id"] == STABLE_PLACE_ID


async def test_merged_place_identity_is_its_own_and_survives_reload(hass: HomeAssistant) -> None:
    """BW-REQ-0002 and BW-REQ-0030: a Merged Place is an HTBW object with its own identity,
    never a native Area; its identity and membership survive a reload of the Integration."""
    floor = fr.async_get(hass).async_create("Ground")
    areas = ar.async_get(hass)
    north = areas.async_create("North Wing", floor_id=floor.floor_id)
    south = areas.async_create("South Wing", floor_id=floor.floor_id)
    entry = await _setup(
        hass,
        household_entry(
            rooms=[
                room_record(north.id, "North Wing", []),
                room_record(south.id, "South Wing", []),
                merged_place_record(MERGED_ID, "Wings", [north.id, south.id]),
            ]
        ),
    )
    native_area_ids = {a.id for a in areas.async_list_areas()}
    assert MERGED_ID not in native_area_ids
    assert len(native_area_ids) == 2  # merging created no native Area

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    (record,) = merged(entry, MERGED_ID)
    assert record.key == MERGED_ID
    assert record.data["area_ids"] == [north.id, south.id]


async def test_a_vocabulary_name_never_renames_the_native_entity(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """BW-REQ-0031: a household vocabulary term is a label beside the native object; it
    never renames or replaces the entity's authoritative name in Home Assistant."""
    area = ar.async_get(hass).async_create("Study")
    _lamp(hass, area.id)
    entry = await _setup(hass, household_entry(rooms=[room_record(area.id, "Study", [])]))
    client = await hass_ws_client(hass)
    current = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    saved = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": area.id,
            "selections": current["current"],
            "vocabulary": [
                {"name": "Reading light", "capability": "lighting", "entity_ids": [LAMP]}
            ],
        },
    )
    assert saved["success"], saved
    record = place(entry, area.id)
    assert record is not None
    assert record.data[CONF_VOCABULARY][0]["name"] == "Reading light"

    registry_entry = er.async_get(hass).async_get(LAMP)
    assert registry_entry is not None
    assert registry_entry.name is None  # no household rename was written to the registry
    assert registry_entry.original_name == LAMP_NAME
    state = hass.states.get(LAMP)
    assert state is not None and state.attributes["friendly_name"] == LAMP_NAME


async def test_an_area_with_no_floor_reports_no_floor_rather_than_a_default(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """BW-REQ-0036 and BW-REQ-0038: a property the household has not recorded (here, the
    Area's Floor) is reported as unknown, never filled with a default value."""
    floors = fr.async_get(hass)
    floors.async_create("Upstairs")
    area = ar.async_get(hass).async_create("Attic")
    await _setup(hass, household_entry(rooms=[room_record(area.id, "Attic", [])]))
    client = await hass_ws_client(hass)
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    (attic,) = [p for p in listed["places"] if p["area_id"] == area.id]
    assert attic["floor_id"] is None
    assert attic["floor"] is None
