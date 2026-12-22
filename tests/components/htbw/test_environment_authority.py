"""Environmental Primary Authority record (WP-12; DEC-13, DL-217).

Room configuration contract, *Primary Authority record*: one recorded source per Place and
Environmental Purpose, held in the Place's own record in ``htbw.household``; a Physical
Place's Temperature and Humidity stay the native Area settings (DL-157); a Merged Place
records one constituent source per purpose, Temperature and Humidity included. A sole
candidate is recorded when the Place is saved; a recorded source is never silently
replaced; an unavailable or no-longer-commissioned source is kept and reported. The air-Q
mold-free index is a provider indicator, shown as reported. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.environment import CONF_ENVIRONMENT_AUTHORITY, load_authority
from custom_components.htbw.household import async_commit
from custom_components.htbw.storage import remove

from .conftest import household_entry, merged, place, room_record

LUX_A = "sensor.den_window_illuminance"
LUX_B = "sensor.den_shelf_illuminance"
LUX_C = "sensor.den_door_illuminance"
DEN_T = "sensor.den_air_temperature"
MOLD = "sensor.den_air_q_mold_free_index"
KITCHEN_T = "sensor.kitchen_temperature"
DINING_T = "sensor.dining_temperature"
KITCHEN_LUX = "sensor.kitchen_illuminance"


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _sensor(
    hass: HomeAssistant,
    entity_id: str,
    area_id: str,
    device_class: str | None,
    state: str,
    unit: str,
    *,
    platform: str = "synthetic",
    translation_key: str | None = None,
) -> None:
    object_id = entity_id.split(".", 1)[1]
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor",
        platform,
        object_id,
        suggested_object_id=object_id,
        translation_key=translation_key,
    )
    registry.async_update_entity(entity_id, area_id=area_id)
    attributes = {"unit_of_measurement": unit, "friendly_name": object_id}
    if device_class:
        attributes["device_class"] = device_class
    hass.states.async_set(entity_id, state, attributes)


@pytest.fixture
async def den(hass: HomeAssistant) -> ar.AreaEntry:
    area = ar.async_get(hass).async_create("Den")
    for entity_id, value in ((LUX_A, "120"), (LUX_B, "80"), (LUX_C, "95")):
        _sensor(hass, entity_id, area.id, "illuminance", value, "lx")
    _sensor(hass, DEN_T, area.id, "temperature", "21.5", "°C")
    _sensor(hass, MOLD, area.id, None, "82", "%", platform="airq", translation_key="mold")
    return ar.async_get(hass).async_update(area.id, temperature_entity_id=DEN_T)


@pytest.fixture
async def household(hass: HomeAssistant, den: ar.AreaEntry) -> MockConfigEntry:
    entry = household_entry(rooms=[room_record(den.id, "Den", [])])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _vocabulary(client: Any, area_id: str, groups: list[tuple[str, list[str]]]) -> None:
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": area_id,
            "selections": {},
            "vocabulary": [
                {"name": f"Den {capability}", "capability": capability, "entity_ids": ids}
                for capability, ids in groups
            ],
        },
    )
    assert response["success"], response


async def _environment(client: Any, place_id: str) -> dict[str, Any]:
    response = await _call(client, {"type": "htbw/places/get", "area_id": place_id})
    environment: dict[str, Any] = response["result"]["environment"]
    return environment


async def _choose(client: Any, place_id: str, authority: dict[str, str]) -> dict[str, Any]:
    return await _call(
        client,
        {"type": "htbw/places/environment/update", "place_id": place_id, "authority": authority},
    )


def _authority(record: Any) -> dict[str, str]:
    return dict(record.data.get(CONF_ENVIRONMENT_AUTHORITY, {}))


async def test_sole_candidate_is_recorded_and_never_silently_replaced(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """BW-REQ-1243: one eligible source is recorded when the Place is saved; a later
    source never replaces it.

    Verifies BW-REQ-2264, BW-REQ-2266, BW-REQ-2267.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("illuminance", [LUX_A])])
    await hass.async_block_till_done()
    assert _authority(place(household, den.id)) == {"illuminance": LUX_A}

    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B])])
    await hass.async_block_till_done()
    assert _authority(place(household, den.id)) == {"illuminance": LUX_A}
    detail = (await _environment(client, den.id))["others"]["illuminance"]
    assert detail["selected"]["id"] == LUX_A and detail["recorded"] is True
    assert detail["count"] == 2 and detail["commissioned"] is True


async def test_several_sources_record_none_until_an_administrator_chooses(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den: ar.AreaEntry,
) -> None:
    """With several sources nothing is recorded until an administrator chooses; a
    non-administrator and an ineligible source are refused.

    Verifies BW-REQ-2265, BW-REQ-2268.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B])])
    await hass.async_block_till_done()
    detail = (await _environment(client, den.id))["others"]["illuminance"]
    assert detail["selected"] is None and detail["recorded"] is False
    assert CONF_ENVIRONMENT_AUTHORITY not in place(household, den.id).data

    user = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _choose(user, den.id, {"illuminance": LUX_B})
    assert refused["error"]["code"] == "unauthorized"

    chosen = await _choose(client, den.id, {"illuminance": LUX_B})
    assert chosen["success"], chosen
    assert _authority(place(household, den.id)) == {"illuminance": LUX_B}
    # Not commissioned for the purpose: refused, nothing changes.
    refused = await _choose(client, den.id, {"illuminance": LUX_C})
    assert refused["error"]["code"] == "environment_ineligible"
    assert _authority(place(household, den.id)) == {"illuminance": LUX_B}


async def test_recorded_authority_persists_across_restart(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """The record is household configuration in htbw.household (DEC-03): it survives a
    reload with the rest of the Place. A restart is not a P-09 restore: the restore of the
    record is verified in test_merged_recovery.py.

    Verifies BW-REQ-2264, BW-REQ-2267.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B])])
    assert (await _choose(client, den.id, {"illuminance": LUX_B}))["success"]
    document = household.runtime_data.stores.household.document
    stored = document["content"]["places"][den.id]["data"]
    assert stored[CONF_ENVIRONMENT_AUTHORITY] == {"illuminance": LUX_B}

    assert await hass.config_entries.async_reload(household.entry_id)
    await hass.async_block_till_done()
    assert _authority(place(household, den.id)) == {"illuminance": LUX_B}
    client = await hass_ws_client(hass)
    detail = (await _environment(client, den.id))["others"]["illuminance"]
    assert detail["selected"]["id"] == LUX_B and detail["recorded"] is True


async def test_unavailable_authority_is_kept_reported_and_never_substituted(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """An unavailable recorded source is kept, reported and never substituted; an
    unavailable choice is refused; the administrator may replace the source.

    Verifies BW-REQ-2267, BW-REQ-2268.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B])])
    assert (await _choose(client, den.id, {"illuminance": LUX_A}))["success"]
    hass.states.async_set(LUX_A, "unavailable", {"device_class": "illuminance"})
    await hass.async_block_till_done()

    detail = (await _environment(client, den.id))["others"]["illuminance"]
    assert detail["selected"]["id"] == LUX_A
    assert detail["selected"]["available"] is False
    assert detail["recorded"] is True
    # A save keeps it, although another source is available.
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B])])
    assert _authority(place(household, den.id)) == {"illuminance": LUX_A}
    # An unavailable source is never a new choice; a replacement is.
    hass.states.async_set(LUX_C, "unavailable", {"device_class": "illuminance"})
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B, LUX_C])])
    assert (await _choose(client, den.id, {"illuminance": LUX_C}))["error"][
        "code"
    ] == "environment_ineligible"
    assert (await _choose(client, den.id, {"illuminance": LUX_B}))["success"]
    assert _authority(place(household, den.id)) == {"illuminance": LUX_B}


async def test_decommissioning_the_recorded_source_clears_it(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """A selection never outlives its commissioning (DL-171): the household's own save
    removing the recorded source clears it; the sole remaining source is then recorded.

    Verifies BW-REQ-2269.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("illuminance", [LUX_A, LUX_B, LUX_C])])
    assert (await _choose(client, den.id, {"illuminance": LUX_A}))["success"]
    await _vocabulary(client, den.id, [("illuminance", [LUX_B, LUX_C])])
    assert _authority(place(household, den.id)) == {}
    await _vocabulary(client, den.id, [("illuminance", [LUX_B])])
    assert _authority(place(household, den.id)) == {"illuminance": LUX_B}


async def test_physical_place_temperature_and_humidity_stay_native(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """DL-157: BehavesWell records no Temperature or Humidity for a Physical Place.

    Verifies BW-REQ-2264.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("temperature", [DEN_T])])
    refused = await _choose(client, den.id, {"temperature": DEN_T})
    assert refused["error"]["code"] == "environment_native"
    assert _authority(place(household, den.id)) == {}
    assert DEN_T not in str(place(household, den.id).data.get(CONF_ENVIRONMENT_AUTHORITY, {}))
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == DEN_T
    environment = await _environment(client, den.id)
    assert environment["purposes"]["temperature"]["native"]["id"] == DEN_T
    # A stored Temperature entry on a Physical Place is malformed (fail closed).
    with pytest.raises(ValueError):
        load_authority({CONF_ENVIRONMENT_AUTHORITY: {"temperature": DEN_T}}, merged=False)
    assert load_authority({CONF_ENVIRONMENT_AUTHORITY: {"temperature": DEN_T}}, merged=True)


async def test_mold_free_index_is_selectable_with_its_native_meaning(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den: ar.AreaEntry,
) -> None:
    """DEC-13 59.3(a): the air-Q index is recorded as reported; no heuristic is offered.

    Verifies BW-REQ-2272.
    """
    client = await hass_ws_client(hass)
    await _vocabulary(client, den.id, [("airq_mold_index", [MOLD])])
    assert _authority(place(household, den.id)) == {"airq_mold_index": MOLD}
    detail = (await _environment(client, den.id))["others"]["airq_mold_index"]
    assert detail["selected"]["id"] == MOLD
    assert detail["selected"]["value"] == "82" and detail["selected"]["unit"] == "%"
    environment = await _environment(client, den.id)
    assert "mold_risk" not in str(environment) and "asset_intelligence" not in str(environment)


async def _merged_place(
    hass: HomeAssistant, factory: Any
) -> tuple[MockConfigEntry, str, ar.AreaEntry, ar.AreaEntry]:
    floor = fr.async_get(hass).async_create("Ground")
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen", floor_id=floor.floor_id)
    dining = areas.async_create("Dining", floor_id=floor.floor_id)
    _sensor(hass, KITCHEN_T, kitchen.id, "temperature", "20", "°C")
    _sensor(hass, DINING_T, dining.id, "temperature", "23", "°C")
    _sensor(hass, KITCHEN_LUX, kitchen.id, "illuminance", "300", "lx")
    entry = household_entry(rooms=[])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await factory(hass)
    created = await _call(
        client,
        {"type": "htbw/merged_places/create", "area_ids": [kitchen.id, dining.id], "name": "Great"},
    )
    assert created["success"], created
    merged_id = created["result"]["merged_id"]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {},
            "vocabulary": [
                {
                    "name": "Temperatures",
                    "capability": "temperature",
                    "entity_ids": [KITCHEN_T, DINING_T],
                },
                {"name": "Light level", "capability": "illuminance", "entity_ids": [KITCHEN_LUX]},
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    return entry, merged_id, kitchen, dining


async def test_merged_place_records_one_constituent_source_per_purpose(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """DEC-13 59.2(a): the Merged Place's own record, Temperature included; member Places
    are untouched.

    Verifies BW-REQ-2264, BW-REQ-2270.
    """
    entry, merged_id, kitchen, dining = await _merged_place(hass, hass_ws_client)
    client = await hass_ws_client(hass)
    environment = await _environment(client, merged_id)
    assert environment["mode"] == "merged" and environment["can_change"] is True
    temperature = environment["purposes"]["temperature"]
    assert temperature["selected"] is None and temperature["count"] == 2
    # A sole source (illuminance) is recorded in the Merged Place record.
    assert _authority(merged(entry, merged_id)[0]) == {"illuminance": KITCHEN_LUX}

    assert (await _choose(client, merged_id, {"temperature": DINING_T}))["success"]
    assert _authority(merged(entry, merged_id)[0]) == {
        "illuminance": KITCHEN_LUX,
        "temperature": DINING_T,
    }
    for area in (kitchen, dining):
        record = place(entry, area.id)
        assert record is None or CONF_ENVIRONMENT_AUTHORITY not in record.data
    # Native Area settings are never written.
    assert ar.async_get(hass).async_get_area(dining.id).temperature_entity_id is None
    environment = await _environment(client, merged_id)
    assert environment["purposes"]["temperature"]["selected"]["id"] == DINING_T

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _authority(merged(entry, merged_id)[0])["temperature"] == DINING_T


async def test_unmerge_removes_the_selection_and_copies_nothing(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Unmerge removes the Merged Place with its record and copies no selection.

    Verifies BW-REQ-2270.
    """
    entry, merged_id, kitchen, dining = await _merged_place(hass, hass_ws_client)
    client = await hass_ws_client(hass)
    assert (await _choose(client, merged_id, {"temperature": DINING_T}))["success"]
    members_before = {a.id: dict(place(entry, a.id).data) for a in (kitchen, dining)}
    plan = await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    assert plan["success"], plan
    done = await _call(client, {"type": "htbw/merged_places/unmerge", "merged_id": merged_id})
    assert done["success"], done
    await hass.async_block_till_done()
    assert merged(entry) == []
    for area in (kitchen, dining):
        data = dict(place(entry, area.id).data)
        assert data == members_before[area.id]
        assert DINING_T not in str(data.get(CONF_ENVIRONMENT_AUTHORITY, {}))


async def test_member_area_removal_keeps_and_reports_the_selection(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A recorded source whose member Place is removed permanently is kept and reported
    as no longer commissioned; nothing is substituted, even by a later save.

    Verifies BW-REQ-2267, BW-REQ-2270.
    """
    entry, merged_id, kitchen, dining = await _merged_place(hass, hass_ws_client)
    client = await hass_ws_client(hass)
    assert (await _choose(client, merged_id, {"temperature": DINING_T}))["success"]
    # The member Area is deleted, then its Place is removed permanently through Repairs,
    # which commits the record's removal as below (repairs.py, recovery.remove_changes).
    record = place(entry, dining.id)
    ar.async_get(hass).async_delete(dining.id)
    await hass.async_block_till_done()
    await async_commit(
        hass, entry, [remove(record)], released={record.record_id: "removed_permanently"}
    )
    await hass.async_block_till_done()

    temperature = (await _environment(client, merged_id))["purposes"]["temperature"]
    assert temperature["selected"]["id"] == DINING_T
    assert temperature["recorded"] is True and temperature["commissioned"] is False
    assert [c["id"] for c in temperature["candidates"]] == [KITCHEN_T]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {},
            "vocabulary": [
                {"name": "Temperatures", "capability": "temperature", "entity_ids": [KITCHEN_T]},
                {"name": "Light level", "capability": "illuminance", "entity_ids": [KITCHEN_LUX]},
            ],
        },
    )
    assert saved["success"], saved
    assert _authority(merged(entry, merged_id)[0])["temperature"] == DINING_T
    # An administrator may choose the replacement.
    assert (await _choose(client, merged_id, {"temperature": KITCHEN_T}))["success"]
    assert _authority(merged(entry, merged_id)[0])["temperature"] == KITCHEN_T
