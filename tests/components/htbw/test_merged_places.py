"""Merged Places and household vocabulary (#226, Slice 2 remediation; DL-162, DL-163).

A Merged Place is a BehavesWell overlay over native Areas; its members keep their own
Room configuration. Synthetic Areas, entities and users only.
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

from custom_components.htbw import commissioning
from custom_components.htbw.const import (
    CONF_ASSIGNMENTS,
    CONF_FUNCTION_NAMES,
    CONF_VOCABULARY,
    RECORD_MERGED,
    RECORD_PLACE,
)
from custom_components.htbw.stores import GovernedStore

from .conftest import household_entry, room_record, update_place_data

KITCHEN_SPEAKER = "media_player.kitchen_speaker"
DINING_SPEAKER = "media_player.dining_speaker"
HALL_THERMOSTAT = "climate.hall_thermostat"
KITCHEN_LIGHT = "light.kitchen_ceiling"
DINING_LIGHT = "light.dining_pendant"
KITCHEN_TEMP = "sensor.kitchen_temperature"
KITCHEN_HUMIDITY = "sensor.kitchen_humidity"
WEATHER = "weather.home_forecast"
# Room Interaction uses only commissioned resources (DL-169): the speakers are
# commissioned under Devices & Capabilities as a Media group.
MUSIC = {"name": "Music", "capability": "media", "entity_ids": [KITCHEN_SPEAKER, DINING_SPEAKER]}


def _record(room_id: str, function: str, reference_id: str) -> dict[str, Any]:
    return {
        "room_id": room_id,
        "function": function,
        "reference_type": "entity_id",
        "reference_id": reference_id,
        "participation_state": "participating",
        "assigned_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _entity(
    hass: HomeAssistant,
    entity_id: str,
    area_id: str | None,
    *,
    device_class: str | None = None,
    state: str = "on",
) -> None:
    domain, object_id = entity_id.split(".")
    er.async_get(hass).async_get_or_create(
        domain,
        "synthetic",
        object_id,
        suggested_object_id=object_id,
        original_device_class=device_class,
    )
    er.async_get(hass).async_update_entity(entity_id, area_id=area_id)
    hass.states.async_set(entity_id, state, {"friendly_name": object_id.replace("_", " ")})


def _records(entry: MockConfigEntry, kind: str) -> dict[str, Any]:
    return {r.key: r for r in entry.runtime_data.records if r.kind == kind}


@pytest.fixture
async def home(hass: HomeAssistant) -> dict[str, Any]:
    """Ground Floor: Kitchen (a Room), Dining, Hall. Upper Floor: Bedroom. Attic: no Floor."""
    floors = fr.async_get(hass)
    ground = floors.async_create("Ground Floor", level=0)
    upper = floors.async_create("Upper Floor", level=1)
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen", floor_id=ground.floor_id)
    dining = areas.async_create("Dining", floor_id=ground.floor_id)
    hall = areas.async_create("Hall", floor_id=ground.floor_id)
    bedroom = areas.async_create("Bedroom", floor_id=upper.floor_id)
    attic = areas.async_create("Attic")
    _entity(hass, KITCHEN_SPEAKER, kitchen.id, state="idle")
    _entity(hass, DINING_SPEAKER, dining.id, state="idle")
    _entity(hass, HALL_THERMOSTAT, hall.id, state="heat")
    _entity(hass, KITCHEN_LIGHT, kitchen.id)
    _entity(hass, DINING_LIGHT, dining.id)
    _entity(hass, KITCHEN_TEMP, kitchen.id, device_class="temperature", state="21")
    _entity(hass, KITCHEN_HUMIDITY, kitchen.id, device_class="humidity", state="40")
    _entity(hass, WEATHER, None, state="sunny")
    entry = household_entry(
        rooms=[
            room_record(
                kitchen.id,
                "Kitchen",
                [_record(kitchen.id, "spoken_response_output", KITCHEN_SPEAKER)],
            )
        ]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {
        "entry": entry,
        "ground": ground,
        "upper": upper,
        "kitchen": kitchen,
        "dining": dining,
        "hall": hall,
        "bedroom": bedroom,
        "attic": attic,
    }


async def _merge(client: Any, area_ids: list[str], name: str = "Great Room") -> dict[str, Any]:
    return await _call(
        client, {"type": "htbw/merged_places/create", "area_ids": area_ids, "name": name}
    )


# --- Merge rules, enforced by the backend ---------------------------------------------


async def test_merge_creates_an_overlay_and_never_a_native_area_or_room(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen, dining = home["entry"], home["kitchen"], home["dining"]
    areas_before = [(a.id, a.name, a.floor_id) for a in ar.async_get(hass).async_list_areas()]
    kitchen_before = dict(_records(entry, RECORD_PLACE)[kitchen.id].data)
    client = await hass_ws_client(hass)
    created = await _merge(client, [kitchen.id, dining.id])
    assert created["success"], created
    merged_id = created["result"]["merged_id"]
    await hass.async_block_till_done()

    assert merged_id.startswith("merged~")
    merged = _records(entry, RECORD_MERGED)[merged_id]
    assert merged.title == "Great Room"
    assert dict(merged.data) == {"area_ids": [kitchen.id, dining.id], CONF_ASSIGNMENTS: []}
    # Native Areas unchanged; no Area created; no member Room created or changed.
    after = [(a.id, a.name, a.floor_id) for a in ar.async_get(hass).async_list_areas()]
    assert after == areas_before
    assert set(_records(entry, RECORD_PLACE)) == {kitchen.id}
    assert dict(_records(entry, RECORD_PLACE)[kitchen.id].data) == kitchen_before

    # The Merged Place card replaces its members' cards; it has one Floor.
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    by_id = {p["area_id"]: p for p in listed["places"]}
    assert by_id[kitchen.id]["merged_id"] == merged_id
    assert by_id[dining.id]["merged_id"] == merged_id
    assert by_id[home["hall"].id]["merged_id"] is None
    (card,) = listed["merged_places"]
    assert card["name"] == "Great Room"
    assert card["floor_id"] == home["ground"].floor_id
    assert [m["name"] for m in card["members"]] == ["Kitchen", "Dining"]
    assert card["attention"] == []
    # Only Devices & Capabilities counts (DL-171): the Kitchen's stored speaker record
    # is history, not commissioning.
    assert card["commissioning"] == {"vocabulary": 0, "resources": 0, "missing": 0}


@pytest.mark.parametrize(
    ("members", "code"),
    [
        (["kitchen"], "too_few"),
        (["kitchen", "kitchen"], "too_few"),
        (["kitchen", "bedroom"], "floor_mismatch"),
        (["kitchen", "attic"], "no_floor"),
        (["kitchen", "nowhere"], "unknown_area"),
    ],
)
async def test_merge_rules_are_enforced_by_the_backend(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    members: list[str],
    code: str,
) -> None:
    area_ids = [home[m].id if m in home else m for m in members]
    client = await hass_ws_client(hass)
    response = await _merge(client, area_ids)
    assert response["error"]["code"] == code
    assert _records(home["entry"], RECORD_MERGED) == {}


async def test_exclusive_membership_and_no_nested_merges(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    # A name is required.
    unnamed = await _merge(client, [home["kitchen"].id, home["dining"].id], " ")
    assert unnamed["error"]["code"] == "name_required"
    first = (await _merge(client, [home["kitchen"].id, home["dining"].id]))["result"]["merged_id"]
    # Rule 1: an Area already merged cannot join another Merged Place.
    again = await _merge(client, [home["dining"].id, home["hall"].id], "Other")
    assert again["error"]["code"] == "already_merged"
    # Rule 3: a Merged Place is never a member.
    nested = await _merge(client, [first, home["hall"].id], "Nested")
    assert nested["error"]["code"] == "unknown_area"
    assert set(_records(home["entry"], RECORD_MERGED)) == {first}
    # Names are unique among Merged Places (case-insensitive); renaming to itself is fine.
    with pytest.raises(commissioning.CommissioningError, match="name_taken"):
        commissioning.validate_name(home["entry"], "great room")
    assert (
        commissioning.validate_name(home["entry"], "Great  Room", merged_id=first) == "Great Room"
    )


async def test_native_floor_move_is_reported_and_never_dissolves(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    await _merge(client, [home["kitchen"].id, home["dining"].id])
    ar.async_get(hass).async_update(home["dining"].id, floor_id=home["upper"].floor_id)
    (card,) = (await _call(client, {"type": "htbw/places/list"}))["result"]["merged_places"]
    assert card["attention"] == ["floors_differ"]
    assert card["floor_id"] is None
    assert len(_records(home["entry"], RECORD_MERGED)) == 1


async def test_native_floor_rename_and_deletion_are_read_live_and_never_fabricated(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """A Floor rename is read live; a deleted Floor leaves its Places with no Floor (shown
    under Unassigned), never a remembered or substituted one; nothing is dissolved.

    Verifies BW-REQ-1575, BW-REQ-1582.
    """
    entry, ground = home["entry"], home["ground"]
    client = await hass_ws_client(hass)
    merged_id = (await _merge(client, [home["kitchen"].id, home["dining"].id]))["result"][
        "merged_id"
    ]
    stored_before = {k: dict(r.data) for k, r in _records(entry, RECORD_MERGED).items()}

    fr.async_get(hass).async_update(ground.floor_id, name="Main Level")
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert "Main Level" in [f["name"] for f in listed["floors"]]
    kitchen = next(p for p in listed["places"] if p["area_id"] == home["kitchen"].id)
    assert kitchen["floor"] == "Main Level"
    (card,) = listed["merged_places"]
    assert card["floor_id"] == ground.floor_id and card["attention"] == []

    fr.async_get(hass).async_delete(ground.floor_id)
    await hass.async_block_till_done()
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert [f["name"] for f in listed["floors"]] == ["Upper Floor"]
    for area_id in (home["kitchen"].id, home["dining"].id, home["hall"].id):
        place = next(p for p in listed["places"] if p["area_id"] == area_id)
        assert place["floor_id"] is None and place["floor"] is None
    (card,) = listed["merged_places"]
    assert card["merged_id"] == merged_id and card["floor_id"] is None
    assert card["attention"] == []
    # No Floor is held in any record, before or after.
    assert {k: dict(r.data) for k, r in _records(entry, RECORD_MERGED).items()} == stored_before
    assert "floor" not in str(stored_before)


# --- Configuring a Merged Place: Area-bound items stay with their Area ------------------


async def test_merged_save_distributes_to_member_rooms_and_holds_the_rest(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen, dining = home["entry"], home["kitchen"], home["dining"]
    client = await hass_ws_client(hass)
    merged_id = (await _merge(client, [kitchen.id, dining.id]))["result"]["merged_id"]
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    assert place["kind"] == "merged"
    # Union of members: Kitchen's stored speaker; Dining's speaker is in-area by default.
    assert place["current"]["spoken_response_output"] == [KITCHEN_SPEAKER]
    options = {o["id"]: o["in_area"] for o in place["capabilities"]["media"]}
    assert options == {KITCHEN_SPEAKER: True, DINING_SPEAKER: True}
    # The Kitchen's stored speaker record is kept but not commissioned: no candidate.
    spoken = place["interaction"]["spoken_response_output"]
    assert spoken["candidates"] == [] and spoken["selected"] is None
    assert {o["id"]: o["in_area"] for o in place["capabilities"]["climate"]} == {
        HALL_THERMOSTAT: False
    }

    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "name": "Great Room",
            "selections": {"spoken_response_output": [KITCHEN_SPEAKER, DINING_SPEAKER]},
            "function_names": {"spoken_response_output": "Speakers"},
            "vocabulary": [
                {
                    "name": "Lights",
                    "capability": "lighting",
                    "entity_ids": [KITCHEN_LIGHT, DINING_LIGHT],
                },
                # Show all: the Hall thermostat serves the Great Room.
                {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]},
                MUSIC,
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    rooms = _records(entry, RECORD_PLACE)
    overlay = _records(entry, RECORD_MERGED)[merged_id]
    # Dining's Room is created by this household save, holding only Dining's items.
    assert set(rooms) == {kitchen.id, dining.id}
    dining_refs = [a["reference_id"] for a in rooms[dining.id].data[CONF_ASSIGNMENTS]]
    assert dining_refs == [DINING_SPEAKER]
    assert rooms[dining.id].data[CONF_VOCABULARY] == [
        {"name": "Lights", "capability": "lighting", "entity_ids": [DINING_LIGHT]},
        {"name": "Music", "capability": "media", "entity_ids": [DINING_SPEAKER]},
    ]
    assert rooms[kitchen.id].data[CONF_VOCABULARY] == [
        {"name": "Lights", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]},
        {"name": "Music", "capability": "media", "entity_ids": [KITCHEN_SPEAKER]},
    ]
    # The cross-Area thermostat and the function name are held by the overlay.
    assert overlay.data[CONF_VOCABULARY] == [
        {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]}
    ]
    assert overlay.data[CONF_FUNCTION_NAMES] == {"spoken_response_output": "Speakers"}
    # The thermostat's native Area is never moved.
    assert er.async_get(hass).async_get(HALL_THERMOSTAT).area_id == home["hall"].id

    # Counts: distinct groups; their distinct resources once each (DL-171).
    (card,) = (await _call(client, {"type": "htbw/places/list"}))["result"]["merged_places"]
    assert card["commissioning"] == {"vocabulary": 3, "resources": 5, "missing": 0}
    # Re-reading shows the same union (persisted, joined by name and capability).
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    assert place["vocabulary"][0]["name"] == "Lights"
    assert [t["id"] for t in place["vocabulary"][0]["targets"]] == [KITCHEN_LIGHT, DINING_LIGHT]
    assert place["function_names"] == {"spoken_response_output": "Speakers"}
    # Derived from the union's vocabulary (DL-171): Music commissions both speakers, so
    # Spoken response output needs the household's choice; nothing is guessed.
    spoken = place["interaction"]["spoken_response_output"]
    assert {c["id"] for c in spoken["candidates"]} == {KITCHEN_SPEAKER, DINING_SPEAKER}
    assert spoken["selected"] is None


async def _configured_merge(hass: HomeAssistant, home: dict[str, Any], client: Any) -> str:
    merged_id = (await _merge(client, [home["kitchen"].id, home["dining"].id]))["result"][
        "merged_id"
    ]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {"spoken_response_output": [KITCHEN_SPEAKER, DINING_SPEAKER]},
            "function_names": {"spoken_response_output": "Speakers"},
            "vocabulary": [
                {
                    "name": "Lights",
                    "capability": "lighting",
                    "entity_ids": [KITCHEN_LIGHT, DINING_LIGHT],
                },
                {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]},
                MUSIC,
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    return merged_id


# --- Unmerge: lossless, explicit, atomic ------------------------------------------------


async def test_unmerge_requires_a_destination_for_every_ambiguous_item(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    merged_id = await _configured_merge(hass, home, client)
    before = {r.record_id: dict(r.data) for r in home["entry"].runtime_data.records}
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]
    (item,) = plan["items"]
    assert item["kind"] == "vocabulary" and item["group_name"] == "HVAC"
    assert plan["names"] == [
        {
            "function": "spoken_response_output",
            "name": "Speakers",
            "applies_to": [home["kitchen"].id, home["dining"].id],
            "keeps_own": [],
        }
    ]
    refused = await _call(client, {"type": "htbw/merged_places/unmerge", "merged_id": merged_id})
    assert refused["error"]["code"] == "destination_required"
    wrong = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {item["key"]: home["hall"].id},
        },
    )
    assert wrong["error"]["code"] == "invalid_destination"
    # Nothing changed: the Merged Place and every configuration are intact.
    assert {r.record_id: dict(r.data) for r in home["entry"].runtime_data.records} == before


async def test_unmerge_restores_cards_and_preserves_every_assignment(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen, dining = home["entry"], home["kitchen"], home["dining"]
    client = await hass_ws_client(hass)
    merged_id = await _configured_merge(hass, home, client)
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]
    response = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {plan["items"][0]["key"]: "all"},
        },
    )
    assert response["success"], response
    await hass.async_block_till_done()
    assert _records(entry, RECORD_MERGED) == {}
    rooms = _records(entry, RECORD_PLACE)
    for area, speaker, light in (
        (kitchen, KITCHEN_SPEAKER, KITCHEN_LIGHT),
        (dining, DINING_SPEAKER, DINING_LIGHT),
    ):
        data = rooms[area.id].data
        assert [a["reference_id"] for a in data[CONF_ASSIGNMENTS]] == [speaker]
        assert data[CONF_VOCABULARY] == [
            {"name": "Lights", "capability": "lighting", "entity_ids": [light]},
            {"name": "Music", "capability": "media", "entity_ids": [speaker]},
            {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]},
        ]
        assert data[CONF_FUNCTION_NAMES] == {"spoken_response_output": "Speakers"}
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    assert listed["merged_places"] == []
    assert all(p["merged_id"] is None for p in listed["places"])
    # Native Areas, entities and their Areas are untouched.
    assert er.async_get(hass).async_get(HALL_THERMOSTAT).area_id == home["hall"].id
    assert ar.async_get(hass).async_get_area(dining.id) is not None


async def test_unmerge_to_one_member_and_member_names_are_never_overwritten(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen = home["entry"], home["kitchen"]
    client = await hass_ws_client(hass)
    merged_id = await _configured_merge(hass, home, client)
    # The Kitchen names its own output differently (set directly on its Room).
    room = _records(entry, RECORD_PLACE)[kitchen.id]
    await update_place_data(
        hass, entry, room, {**room.data, CONF_FUNCTION_NAMES: {"spoken_response_output": "Sonos"}}
    )
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]
    assert plan["names"][0]["keeps_own"] == [{"area_id": kitchen.id, "name": "Sonos"}]
    response = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {plan["items"][0]["key"]: kitchen.id},
        },
    )
    assert response["success"], response
    await hass.async_block_till_done()
    rooms = _records(entry, RECORD_PLACE)
    assert rooms[kitchen.id].data[CONF_FUNCTION_NAMES] == {"spoken_response_output": "Sonos"}
    assert rooms[home["dining"].id].data[CONF_FUNCTION_NAMES] == {
        "spoken_response_output": "Speakers"
    }
    assert [g["name"] for g in rooms[kitchen.id].data[CONF_VOCABULARY]] == [
        "Lights",
        "Music",
        "HVAC",
    ]
    assert [g["name"] for g in rooms[home["dining"].id].data[CONF_VOCABULARY]] == [
        "Lights",
        "Music",
    ]


async def test_failed_unmerge_leaves_everything_as_it_was(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _configured_merge(hass, home, client)
    before = {r.record_id: (r.title, dict(r.data)) for r in entry.runtime_data.records}
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]

    async def unverified(*_: Any, **__: Any) -> bool:
        return False

    # The one household write cannot be verified: nothing is reported done (CR-2, C9).
    monkeypatch.setattr(GovernedStore, "_async_write_verified", unverified)
    response = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {plan["items"][0]["key"]: "all"},
        },
    )
    monkeypatch.undo()
    assert response["error"]["code"] == "not_saved"
    await hass.async_block_till_done()
    assert {r.record_id: (r.title, dict(r.data)) for r in entry.runtime_data.records} == before


# --- Vocabulary on a single Place -------------------------------------------------------


async def test_vocabulary_persists_and_survives_reconfigure_and_reload(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen = home["entry"], home["kitchen"]
    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": kitchen.id}))["result"]
    # Capability eligibility comes from the domain and device class, never the name.
    assert {o["id"] for o in place["capabilities"]["temperature"]} == {KITCHEN_TEMP}
    assert {o["id"] for o in place["capabilities"]["humidity"]} == {KITCHEN_HUMIDITY}
    assert {o["id"]: o["in_area"] for o in place["capabilities"]["weather"]} == {WEATHER: False}
    assert place["capability_ids"][:2] == ["lighting", "covers"]
    saved = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": kitchen.id,
            "selections": place["current"],
            "function_names": {"spoken_response_output": "Speakers", "voice_input": ""},
            "vocabulary": [
                {
                    "name": "  Temperature ",
                    "capability": "temperature",
                    "entity_ids": [KITCHEN_TEMP],
                },
                {
                    "name": "Lamps",
                    "capability": "lighting",
                    "entity_ids": [KITCHEN_LIGHT, KITCHEN_LIGHT],
                },
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    stored = dict(_records(entry, RECORD_PLACE)[kitchen.id].data)
    assert stored[CONF_VOCABULARY] == [
        {"name": "Temperature", "capability": "temperature", "entity_ids": [KITCHEN_TEMP]},
        {"name": "Lamps", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]},
    ]
    assert stored[CONF_FUNCTION_NAMES] == {"spoken_response_output": "Speakers"}

    # Restart: the entry reloads from its stored household record (htbw.household).
    assert await hass.config_entries.async_reload(entry.entry_id)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": kitchen.id}))["result"]
    assert [g["name"] for g in place["vocabulary"]] == ["Temperature", "Lamps"]
    # Two groups and their two members; the stored speaker record is not counted.
    assert place["commissioning"] == {"vocabulary": 2, "resources": 2, "missing": 0}


@pytest.mark.parametrize(
    ("group", "code"),
    [
        ({"name": "", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]}, "empty_name"),
        ({"name": "Lamps", "capability": "lighting", "entity_ids": []}, "empty_group"),
        (
            {"name": "Xbox", "capability": "xbox", "entity_ids": [KITCHEN_LIGHT]},
            "unknown_capability",
        ),
        (
            {"name": "Reasoning", "capability": "reasoning", "entity_ids": [WEATHER]},
            "unknown_capability",
        ),
        # A light is never a temperature source, whatever the household calls it.
        (
            {"name": "Temperature", "capability": "temperature", "entity_ids": [KITCHEN_LIGHT]},
            "ineligible",
        ),
        # A humidity sensor is not a temperature sensor: device class decides.
        (
            {"name": "Temperature", "capability": "temperature", "entity_ids": [KITCHEN_HUMIDITY]},
            "ineligible",
        ),
        (
            {"name": "Ghost", "capability": "lighting", "entity_ids": ["light.not_installed"]},
            "ineligible",
        ),
    ],
)
async def test_invalid_vocabulary_is_rejected_and_changes_nothing(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    group: dict[str, Any],
    code: str,
) -> None:
    room = _records(home["entry"], RECORD_PLACE)[home["kitchen"].id]
    before = dict(room.data)
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        {"type": "htbw/rooms/update", "area_id": home["kitchen"].id, "vocabulary": [group]},
    )
    assert response["error"]["code"] == f"vocabulary_{code}"
    assert dict(_records(home["entry"], RECORD_PLACE)[home["kitchen"].id].data) == before


async def test_duplicate_group_names_are_rejected(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": home["kitchen"].id,
            "vocabulary": [
                {"name": "Lights", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]},
                {"name": "lights", "capability": "media", "entity_ids": [KITCHEN_SPEAKER]},
            ],
        },
    )
    assert response["error"]["code"] == "vocabulary_duplicate_name"


async def test_a_missing_integration_keeps_the_saved_assignment(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, kitchen = home["entry"], home["kitchen"]
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]}
    assert (
        await _call(
            client, {"type": "htbw/rooms/update", "area_id": kitchen.id, "vocabulary": [group]}
        )
    )["success"]
    await hass.async_block_till_done()
    # The integration providing the light goes away.
    er.async_get(hass).async_remove(KITCHEN_LIGHT)
    hass.states.async_remove(KITCHEN_LIGHT)
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": kitchen.id}))["result"]
    (target,) = place["vocabulary"][0]["targets"]
    assert target == {
        "id": KITCHEN_LIGHT,
        "kind": "entity",
        "label": KITCHEN_LIGHT,
        "exists": False,
        "available": False,
        # Home Assistant reports no operation for a resource it no longer has.
        "operations": [],
        "eligible": False,
        # No Device or Area context for a resource Home Assistant no longer has (DL-172).
        "device_name": None,
        "area_name": None,
    }
    assert place["commissioning"]["missing"] == 1
    assert KITCHEN_LIGHT not in {o["id"] for o in place["capabilities"]["lighting"]}
    # Saving again keeps it: never silently removed.
    assert (
        await _call(
            client, {"type": "htbw/rooms/update", "area_id": kitchen.id, "vocabulary": [group]}
        )
    )["success"]
    stored = _records(entry, RECORD_PLACE)[kitchen.id].data[CONF_VOCABULARY]
    assert stored == [group]


async def test_room_created_from_places_carries_vocabulary(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    dining = home["dining"]
    listed = (await _call(client, {"type": "htbw/places/list"}))["result"]
    card = next(p for p in listed["places"] if p["area_id"] == dining.id)
    assert card["room"] is None and card["commissioning"] is None  # No BehavesWell Setup Yet
    response = await _call(
        client,
        {
            "type": "htbw/rooms/create",
            "area_id": dining.id,
            "vocabulary": [
                {"name": "Pendant", "capability": "lighting", "entity_ids": [DINING_LIGHT]}
            ],
        },
    )
    assert response["success"], response
    await hass.async_block_till_done()
    data = _records(home["entry"], RECORD_PLACE)[dining.id].data
    assert data[CONF_VOCABULARY] == [
        {"name": "Pendant", "capability": "lighting", "entity_ids": [DINING_LIGHT]}
    ]


# --- Authorization ----------------------------------------------------------------------


async def test_non_admin_reads_merged_places_minimized_and_cannot_write(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    admin = await hass_ws_client(hass)
    merged_id = await _configured_merge(hass, home, admin)
    before = {r.record_id: dict(r.data) for r in home["entry"].runtime_data.records}
    client = await hass_ws_client(hass, hass_read_only_access_token)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    assert place["commissioning"] == {"vocabulary": 3, "resources": 5, "missing": 0}
    for key in ("vocabulary", "interaction", "capabilities", "current", "function_names"):
        assert key not in place
    assert "references" not in place["room"]
    assert HALL_THERMOSTAT not in str(place) and KITCHEN_SPEAKER not in str(place)
    for message in (
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["hall"].id, home["kitchen"].id],
            "name": "X",
        },
        {"type": "htbw/merged_places/update", "merged_id": merged_id, "selections": {}},
        {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id},
        {"type": "htbw/merged_places/unmerge", "merged_id": merged_id},
        {"type": "htbw/rooms/update", "area_id": home["kitchen"].id, "vocabulary": []},
    ):
        response = await _call(client, message)
        assert response["error"]["code"] == "unauthorized", message
    assert {r.record_id: dict(r.data) for r in home["entry"].runtime_data.records} == before


async def test_unknown_merged_place_is_not_found(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": "htbw/places/get", "area_id": "merged~nothing"})
    assert response["error"]["code"] == "not_found"
    response = await _call(
        client, {"type": "htbw/merged_places/unmerge", "merged_id": "merged~nothing"}
    )
    assert response["error"]["code"] == "not_found"


async def test_commissioning_never_deletes_native_records() -> None:
    import custom_components.htbw.commissioning as module

    source = open(module.__file__, encoding="utf-8").read()
    for forbidden in ("async_delete", "area_registry/delete", "async_remove_device"):
        assert forbidden not in source
    # The only record ever removed is the Merged Place's own, in unmerge.
    assert source.count("remove(merged.record)") == 1
    assert source.count("remove(") == 1
