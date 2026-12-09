"""Places: native Area discovery and Room configuration from the panel (#226, Slice 2).

Home Assistant Areas are authoritative; a Place's Room is the existing Room subentry.
Synthetic Areas, entities and users only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant import config_entries
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import (
    CONF_ASSIGNMENTS,
    CONF_ROOM_ID,
    DOMAIN,
    SUBENTRY_TYPE_ROOM,
)
from custom_components.htbw.panel import PANEL_URL_PATH

from .conftest import household_entry, room_subentry_data

SPEAKER = "media_player.den_speaker"
SATELLITE = "assist_satellite.den_satellite"


def _record(room_id: str, function: str, reference_id: str, state: str = "participating") -> dict:
    return {
        "room_id": room_id,
        "function": function,
        "reference_type": "entity_id",
        "reference_id": reference_id,
        "participation_state": state,
        "assigned_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


def _rooms(entry: MockConfigEntry) -> dict[str, Any]:
    return {
        s.unique_id: s for s in entry.subentries.values() if s.subentry_type == SUBENTRY_TYPE_ROOM
    }


def _without_times(data: Any) -> dict[str, Any]:
    return {
        CONF_ROOM_ID: data[CONF_ROOM_ID],
        CONF_ASSIGNMENTS: [
            {k: v for k, v in a.items() if k not in {"assigned_at", "updated_at"}}
            for a in data[CONF_ASSIGNMENTS]
        ],
    }


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


@pytest.fixture
async def den_area(hass: HomeAssistant) -> ar.AreaEntry:
    """A native Den Area with a speaker and a satellite in it."""
    area = ar.async_get(hass).async_create("Den")
    registry = er.async_get(hass)
    for entity_id in (SPEAKER, SATELLITE):
        domain, object_id = entity_id.split(".")
        registry.async_get_or_create(domain, "synthetic", object_id, suggested_object_id=object_id)
        registry.async_update_entity(entity_id, area_id=area.id)
        hass.states.async_set(entity_id, "idle", {"friendly_name": object_id.replace("_", " ")})
    return area


@pytest.fixture
async def household(hass: HomeAssistant, den_area: ar.AreaEntry) -> MockConfigEntry:
    """The household entry with the existing Den Room, made through the Integration."""
    entry = household_entry(
        rooms=[
            room_subentry_data(
                den_area.id,
                "Den",
                [
                    _record(den_area.id, "spoken_response_output", SPEAKER),
                    _record(den_area.id, "voice_input", "sensor.retired", "deliberately_excluded"),
                ],
            )
        ]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


# --- Discovery ---------------------------------------------------------------------


async def test_every_native_area_is_discovered_with_its_room_status(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    ar.async_get(hass).async_create("Kitchen")
    client = await hass_ws_client(hass)
    result = (await _call(client, {"type": "htbw/places/list"}))["result"]
    by_name = {place["name"]: place for place in result["places"]}
    assert set(by_name) == {"Den", "Kitchen"}
    assert by_name["Kitchen"]["room"] is None
    den = by_name["Den"]["room"]
    assert den["configured"] and den["readable"]
    assert den["functions"]["spoken_response_output"] == {"count": 1, "missing": 0}
    assert den["functions"]["voice_input"] == {"count": 0, "missing": 0}
    assert result["stale_rooms"] == []


async def test_empty_areas_list(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    entry = household_entry(rooms=[])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    client = await hass_ws_client(hass)
    result = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert result == {"floors": [], "places": [], "merged_places": [], "stale_rooms": []}


async def test_existing_den_room_is_read_unchanged(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator, den_area
) -> None:
    before = dict(_rooms(household)[den_area.id].data)
    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den_area.id}))["result"]
    assert place["name"] == "Den" and place["stale"] is False
    (reference,) = place["room"]["references"]
    assert reference["reference_id"] == SPEAKER and reference["exists"] is True
    assert dict(_rooms(household)[den_area.id].data) == before
    assert _rooms(household)[den_area.id].unique_id == den_area.id


async def test_area_without_a_room_offers_its_own_candidates(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    attic = ar.async_get(hass).async_create("Attic")
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "media_player", "synthetic", "attic_speaker", suggested_object_id="attic_speaker"
    )
    registry.async_update_entity("media_player.attic_speaker", area_id=attic.id)
    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": attic.id}))["result"]
    assert place["room"] is None
    assert place["current"] == {field: [] for field in place["candidates"]}
    spoken = {c["id"]: c["in_area"] for c in place["candidates"]["spoken_response_output"]}
    # The Area's own speaker by default; the Den speaker only under Show all.
    assert spoken == {"media_player.attic_speaker": True, SPEAKER: False}
    # Capability filtering: no speaker is offered as a remote, in or out of the Area.
    assert place["candidates"]["physical_remote"] == []


async def test_unknown_area_is_not_found(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": "htbw/places/get", "area_id": "no_such_area"})
    assert response["error"]["code"] == "not_found"


def _device(hass: HomeAssistant, name: str, area_id: str | None, *entity_ids: str) -> str:
    """A synthetic native device in an Area, with entities attached to it."""
    source = MockConfigEntry(domain="synthetic_devices")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("synthetic_devices", name)}, name=name
    )
    if area_id is not None:
        dr.async_get(hass).async_update_device(device.id, area_id=area_id)
    registry = er.async_get(hass)
    for entity_id in entity_ids:
        domain, object_id = entity_id.split(".")
        registry.async_get_or_create(
            domain, "synthetic", object_id, suggested_object_id=object_id, device_id=device.id
        )
    return device.id


# --- Floors (native order, Unassigned) ----------------------------------------------


async def test_places_carry_native_floors_and_keep_the_household_order(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    floors = fr.async_get(hass)
    ground = floors.async_create("Ground Floor", level=0)
    upper = floors.async_create("Upper Floor", level=1)
    floors.async_reorder([upper.floor_id, ground.floor_id])  # the household's own order
    areas = ar.async_get(hass)
    areas.async_update(den_area.id, floor_id=ground.floor_id, picture="/api/image/serve/x/512x512")
    bedroom = areas.async_create("Bedroom", floor_id=upper.floor_id)
    attic = areas.async_create("Attic")
    areas.async_reorder([bedroom.id, attic.id, den_area.id])

    client = await hass_ws_client(hass)
    result = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert [f["name"] for f in result["floors"]] == ["Upper Floor", "Ground Floor"]
    assert [p["name"] for p in result["places"]] == ["Bedroom", "Attic", "Den"]
    by_name = {p["name"]: p for p in result["places"]}
    assert by_name["Den"]["floor_id"] == ground.floor_id
    assert by_name["Den"]["floor"] == "Ground Floor"
    assert by_name["Den"]["picture"] == "/api/image/serve/x/512x512"
    assert by_name["Attic"]["floor_id"] is None  # Unassigned
    # Read live, never copied: a native Floor move needs no synchronisation.
    areas.async_update(den_area.id, floor_id=upper.floor_id)
    result = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert next(p for p in result["places"] if p["name"] == "Den")["floor_id"] == upper.floor_id
    assert "floor" not in str(dict(_rooms(household)[den_area.id].data))


# --- Capability-filtered candidates and Show all ------------------------------------


async def test_candidates_are_capability_filtered_and_marked_by_area(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    registry = er.async_get(hass)
    for entity_id, area_id in (
        ("assist_satellite.kitchen_satellite", kitchen.id),
        ("light.den_lamp", den_area.id),
        ("media_player.den_hidden", den_area.id),
    ):
        domain, object_id = entity_id.split(".")
        registry.async_get_or_create(domain, "synthetic", object_id, suggested_object_id=object_id)
        registry.async_update_entity(entity_id, area_id=area_id)
    registry.async_update_entity("media_player.den_hidden", hidden_by=er.RegistryEntryHider.USER)
    den_speaker_device = _device(hass, "Den Soundbar", den_area.id, "media_player.den_soundbar")
    den_hub = _device(hass, "Den Hub", den_area.id, "sensor.den_hub_status")
    kitchen_tablet = _device(hass, "Kitchen Tablet", kitchen.id)

    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den_area.id}))["result"]
    candidates = place["candidates"]

    def scoped(field: str) -> dict[str, bool]:
        return {c["id"]: c["in_area"] for c in candidates[field]}

    # Voice input: Assist satellites only; the Den's by default, the Kitchen's under Show all.
    assert scoped("voice_input") == {SATELLITE: True, "assist_satellite.kitchen_satellite": False}
    # Spoken output: media players only; a light or a hidden entity is never offered.
    assert set(scoped("spoken_response_output")) == {SPEAKER, "media_player.den_soundbar"}
    assert "light.den_lamp" not in str(candidates)
    assert "media_player.den_hidden" not in str(candidates)
    # A device qualifies through its own entities' capability.
    assert scoped("spoken_response_output_devices") == {den_speaker_device: True}
    assert scoped("voice_input_devices") == {}
    # Interface: no native capability exists, so every device is a candidate.
    assert scoped("interface") == {den_speaker_device: True, den_hub: True, kitchen_tablet: False}
    # The current assignment comes first in "current" and is marked selected.
    assert place["current"]["spoken_response_output"] == [SPEAKER]
    assert next(c for c in candidates["spoken_response_output"] if c["id"] == SPEAKER)["selected"]


# --- Den regression (the primary compatibility case) ---------------------------------


async def test_den_regression_every_function_and_cross_area_assignment_survive_a_save(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, den_area: ar.AreaEntry
) -> None:
    ground = fr.async_get(hass).async_create("Ground Floor")
    ar.async_get(hass).async_update(den_area.id, floor_id=ground.floor_id)
    hall = ar.async_get(hass).async_create("Hall")
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "media_player", "synthetic", "hall_speaker", suggested_object_id="hall_speaker"
    )
    registry.async_update_entity("media_player.hall_speaker", area_id=hall.id)
    tablet = _device(hass, "Den Tablet", den_area.id)
    remote = _device(hass, "Den Remote", den_area.id, "remote.den_remote")
    interface_record = {
        **_record(den_area.id, "interface", tablet),
        "reference_type": "device_id",
    }
    entry = household_entry(
        rooms=[
            room_subentry_data(
                den_area.id,
                "Den",
                [
                    _record(den_area.id, "voice_input", SATELLITE),
                    _record(den_area.id, "spoken_response_output", SPEAKER),
                    # A legitimate cross-Area assignment, made earlier through the Integration.
                    _record(den_area.id, "spoken_response_output", "media_player.hall_speaker"),
                    interface_record,
                    _record(den_area.id, "physical_remote", "remote.den_remote"),
                    _record(den_area.id, "voice_input", "sensor.retired", "deliberately_excluded"),
                ],
            )
        ]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    den_room = _rooms(entry)[den_area.id]
    subentry_id, before = den_room.subentry_id, dict(den_room.data)

    client = await hass_ws_client(hass)
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    den = next(p for p in listed["places"] if p["area_id"] == den_area.id)
    assert den["floor_id"] == ground.floor_id
    assert den["room"]["functions"]["spoken_response_output"] == {"count": 2, "missing": 0}

    place = (await _call(client, {"type": "htbw/places/get", "area_id": den_area.id}))["result"]
    assert place["current"]["voice_input"] == [SATELLITE]
    assert place["current"]["spoken_response_output"] == [SPEAKER, "media_player.hall_speaker"]
    assert place["current"]["interface"] == [tablet]
    assert place["current"]["physical_remote"] == ["remote.den_remote"]
    hall_option = next(
        c
        for c in place["candidates"]["spoken_response_output"]
        if c["id"] == "media_player.hall_speaker"
    )
    assert hall_option["selected"] and not hall_option["in_area"]
    assert remote in {c["id"] for c in place["candidates"]["physical_remote_devices"]}

    # Saving the form unchanged writes the same Room subentry with the same records.
    saved = await _call(
        client,
        {"type": "htbw/rooms/update", "area_id": den_area.id, "selections": place["current"]},
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    rooms = _rooms(entry)
    assert list(rooms) == [den_area.id]  # no duplicate Den Room
    assert rooms[den_area.id].subentry_id == subentry_id
    assert dict(rooms[den_area.id].data) == before  # nothing lost, nothing recreated


# --- Room create and update ---------------------------------------------------------


async def test_room_created_in_places_matches_add_room_exactly(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    registry = ar.async_get(hass)
    places_area = registry.async_create("Study")
    flow_area = registry.async_create("Office")
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        {
            "type": "htbw/rooms/create",
            "area_id": places_area.id,
            "selections": {"spoken_response_output": [SPEAKER], "voice_input": [SATELLITE]},
        },
    )
    assert response["success"], response
    await hass.async_block_till_done()

    result = await hass.config_entries.subentries.async_init(
        (household.entry_id, SUBENTRY_TYPE_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"area_id": flow_area.id, "spoken_response_output": [SPEAKER], "voice_input": [SATELLITE]},
    )
    await hass.async_block_till_done()

    rooms = _rooms(household)
    from_places, from_flow = rooms[places_area.id], rooms[flow_area.id]
    assert from_places.title == "Study" and from_flow.title == "Office"
    normalized = _without_times(from_places.data)
    flow_normalized = _without_times(from_flow.data)
    for record in flow_normalized[CONF_ASSIGNMENTS]:
        record["room_id"] = places_area.id
    assert normalized == {**flow_normalized, CONF_ROOM_ID: places_area.id}


async def test_room_update_preserves_untouched_records_and_persists(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": den_area.id,
            "selections": {"spoken_response_output": [SPEAKER], "voice_input": [SATELLITE]},
        },
    )
    assert response["success"], response
    await hass.async_block_till_done()
    records = _rooms(household)[den_area.id].data[CONF_ASSIGNMENTS]
    speaker = next(r for r in records if r["reference_id"] == SPEAKER)
    assert speaker["assigned_at"] == "2026-01-01T00:00:00+00:00"  # kept, not recreated
    assert any(r["reference_id"] == SATELLITE for r in records)
    excluded = next(r for r in records if r["reference_id"] == "sensor.retired")
    assert excluded["participation_state"] == "deliberately_excluded"

    # Persistence: a full reload (as after a restart) reads the same Room.
    assert await hass.config_entries.async_reload(household.entry_id)
    await hass.async_block_till_done()
    assert _rooms(household)[den_area.id].data[CONF_ASSIGNMENTS] == records


async def test_room_create_refuses_an_area_that_is_already_a_room(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": "htbw/rooms/create", "area_id": den_area.id})
    assert response["error"]["code"] == "already_configured"
    assert len(_rooms(household)) == 1


async def test_invalid_selections_change_nothing(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    before = dict(_rooms(household)[den_area.id].data)
    client = await hass_ws_client(hass)
    for selections in (
        {"spoken_response_output": ["light.not_a_media_player"]},
        {"unknown_field": ["media_player.x"]},
    ):
        response = await _call(
            client,
            {"type": "htbw/rooms/update", "area_id": den_area.id, "selections": selections},
        )
        assert response["error"]["code"] == "invalid_format"
    assert dict(_rooms(household)[den_area.id].data) == before


# --- Native Area creation (DL-149 Tier 1) -------------------------------------------


async def test_native_area_creation_then_room_setup_continues(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    assert await async_setup_component(hass, "config", {})
    client = await hass_ws_client(hass)
    created = await _call(client, {"type": "config/area_registry/create", "name": "Sunroom"})
    assert created["success"], created
    area_id = created["result"]["area_id"]
    assert ar.async_get(hass).async_get_area(area_id) is not None

    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]["places"]
    assert any(p["area_id"] == area_id and p["room"] is None for p in listed)
    response = await _call(client, {"type": "htbw/rooms/create", "area_id": area_id})
    assert response["success"], response
    await hass.async_block_till_done()
    assert _rooms(household)[area_id].data == {CONF_ROOM_ID: area_id, CONF_ASSIGNMENTS: []}


async def test_failed_native_creation_creates_nothing(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    assert await async_setup_component(hass, "config", {})
    areas_before = len(ar.async_get(hass).areas)
    client = await hass_ws_client(hass)
    duplicate = await _call(client, {"type": "config/area_registry/create", "name": "Den"})
    assert duplicate["error"]["code"] == "invalid_info"
    assert len(ar.async_get(hass).areas) == areas_before
    assert len(_rooms(household)) == 1


async def test_room_failure_after_native_creation_keeps_the_area_and_allows_retry(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    assert await async_setup_component(hass, "config", {})
    client = await hass_ws_client(hass)
    area_id = (await _call(client, {"type": "config/area_registry/create", "name": "Porch"}))[
        "result"
    ]["area_id"]
    failed = await _call(
        client,
        {
            "type": "htbw/rooms/create",
            "area_id": area_id,
            "selections": {"spoken_response_output": ["light.wrong"]},
        },
    )
    assert failed["error"]["code"] == "invalid_format"
    assert ar.async_get(hass).async_get_area(area_id) is not None  # never deleted
    assert area_id not in _rooms(household)
    retry = await _call(client, {"type": "htbw/rooms/create", "area_id": area_id})
    assert retry["success"]


# --- Authorization -------------------------------------------------------------------


async def test_non_admin_reads_minimized_places(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den_area: ar.AreaEntry,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    listed = await _call(client, {"type": "htbw/places/list"})
    assert listed["success"]
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den_area.id}))["result"]
    assert place["room"]["functions"]["spoken_response_output"]["count"] == 1
    assert "references" not in place["room"]
    assert "candidates" not in place
    assert SPEAKER not in str(place)


async def test_non_admin_writes_are_rejected_and_change_nothing(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    den_area: ar.AreaEntry,
) -> None:
    assert await async_setup_component(hass, "config", {})
    attic = ar.async_get(hass).async_create("Attic")
    before = dict(_rooms(household)[den_area.id].data)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for message in (
        {"type": "htbw/rooms/create", "area_id": attic.id},
        {"type": "htbw/rooms/update", "area_id": den_area.id, "selections": {}},
        {"type": "config/area_registry/create", "name": "Pantry"},
    ):
        response = await _call(client, message)
        assert response["error"]["code"] == "unauthorized", message
    assert set(_rooms(household)) == {den_area.id}
    assert dict(_rooms(household)[den_area.id].data) == before
    assert ar.async_get(hass).async_get_area_by_name("Pantry") is None


async def test_system_user_cannot_read_places(
    hass: HomeAssistant, household: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    system_user = await hass.auth.async_create_system_user("Synthetic system user")
    token = hass.auth.async_create_access_token(
        await hass.auth.async_create_refresh_token(system_user)
    )
    client = await hass_ws_client(hass, token)
    response = await _call(client, {"type": "htbw/places/list"})
    assert response["error"]["code"] == "not_system_user"


# --- Stale Areas and no destructive cleanup ------------------------------------------


async def test_room_whose_area_was_removed_is_kept_and_reported(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    ar.async_get(hass).async_delete(den_area.id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert listed["places"] == []
    assert listed["stale_rooms"] == [{"area_id": den_area.id, "name": "Den"}]
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den_area.id}))["result"]
    assert place["stale"] is True and place["area"] is None
    assert "candidates" not in place
    assert den_area.id in _rooms(household)  # the Room is never removed automatically


async def test_places_never_deletes_native_areas_or_rooms() -> None:
    import custom_components.htbw.websocket as module

    source = open(module.__file__, encoding="utf-8").read()
    for forbidden in ("async_delete", "async_remove_subentry", "area_registry/delete"):
        assert forbidden not in source


# --- Panel stays registered while a Room change reloads the entry ------------------


async def test_room_change_reload_keeps_the_panel_registered(
    hass: HomeAssistant,
    household: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    den_area: ar.AreaEntry,
) -> None:
    removed: list[str] = []
    hass.bus.async_listen(frontend.EVENT_PANELS_UPDATED, lambda event: removed.append("updated"))
    client = await hass_ws_client(hass)
    await _call(client, {"type": "htbw/rooms/update", "area_id": den_area.id, "selections": {}})
    await hass.async_block_till_done()
    assert frontend.async_panel_exists(hass, PANEL_URL_PATH)
    assert removed == []


async def test_disabling_or_deleting_the_household_entry_removes_the_panel(
    hass: HomeAssistant, household: MockConfigEntry
) -> None:
    await hass.config_entries.async_set_disabled_by(
        household.entry_id, config_entries.ConfigEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert not frontend.async_panel_exists(hass, PANEL_URL_PATH)

    await hass.config_entries.async_set_disabled_by(household.entry_id, None)
    await hass.async_block_till_done()
    assert frontend.async_panel_exists(hass, PANEL_URL_PATH)

    assert await hass.config_entries.async_remove(household.entry_id)
    await hass.async_block_till_done()
    assert not frontend.async_panel_exists(hass, PANEL_URL_PATH)
    assert not hass.config_entries.async_entries(DOMAIN)
