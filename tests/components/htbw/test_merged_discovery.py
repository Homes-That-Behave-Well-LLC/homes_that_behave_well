"""Merged Place resource discovery: the union of every constituent Area (#226; DL-125, DL-170 F).

Modelled on the Owner's HA-DEV report (a Second-Floor Merged Place of Living Room, Dining
Room and Kitchen whose Media selector did not offer the Kitchen speaker): every eligible
resource in any constituent Area is in the default scope, for every capability, by Home
Assistant's own Area rule (the entity's Area, else its device's). Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from .conftest import household_entry

LIVING_SONOS = "media_player.living_room_sonos"
LIVING_BEAM = "media_player.living_room_sonos_beam"
KITCHEN_SONOS = "media_player.kitchen_sonos"  # device in Kitchen; entity has no Area
DINING_SPEAKER = "media_player.dining_speaker"  # device in the Den; entity set to Dining
DINING_OFFLINE = "media_player.dining_sonos"  # in Dining, unavailable
KITCHEN_MOVED = "media_player.kitchen_radio"  # device in Kitchen; entity set to the Den
DEN_SONOS = "media_player.den_sonos"
KITCHEN_SONOS_MA = "media_player.kitchen_sonos_2"  # a second integration's copy, no Area
LIVING_LIGHT = "light.living_room_ceiling"
DINING_LIGHT = "light.dining_chandelier"
KITCHEN_LIGHT = "light.kitchen_pendants"
DEN_LIGHT = "light.den_lamp"
KITCHEN_CO2 = "sensor.kitchen_air_co2"
DINING_CO2 = "sensor.dining_air_co2"


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


@pytest.fixture
async def home(hass: HomeAssistant) -> dict[str, Any]:
    floors = fr.async_get(hass)
    second = floors.async_create("Second Floor", level=2)
    first = floors.async_create("First Floor", level=1)
    areas = ar.async_get(hass)
    living = areas.async_create("Living Room", floor_id=second.floor_id)
    dining = areas.async_create("Dining Room", floor_id=second.floor_id)
    kitchen = areas.async_create("Kitchen", floor_id=second.floor_id)
    den = areas.async_create("Den", floor_id=first.floor_id)
    source = MockConfigEntry(domain="sonos")
    source.add_to_hass(hass)
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    label = lr.async_get(hass).async_create("Music")

    def device(name: str, area_id: str | None) -> str:
        entry = devices.async_get_or_create(
            config_entry_id=source.entry_id, identifiers={("sonos", name)}, name=name
        )
        devices.async_update_device(entry.id, area_id=area_id)
        return entry.id

    def entity(
        entity_id: str,
        *,
        device_id: str | None = None,
        area_id: str | None = None,
        state: str = "idle",
        device_class: str | None = None,
        labels: set[str] | None = None,
    ) -> None:
        domain, object_id = entity_id.split(".")
        entities.async_get_or_create(
            domain,
            "sonos",
            object_id,
            suggested_object_id=object_id,
            device_id=device_id,
            original_device_class=device_class,
            original_name=object_id.replace("_", " "),
            has_entity_name=True,  # an entity's own Area needs its own name (Core rule)
        )
        entities.async_update_entity(entity_id, area_id=area_id, labels=labels or set())
        attributes: dict[str, Any] = {"friendly_name": object_id.replace("_", " ")}
        if device_class:
            attributes["device_class"] = device_class
        hass.states.async_set(entity_id, state, attributes)

    entity(LIVING_SONOS, device_id=device("Living Room Sonos", living.id))
    entity(LIVING_BEAM, device_id=device("Living Room Sonos Beam", living.id))
    kitchen_device = device("Kitchen Sonos", kitchen.id)
    entity(KITCHEN_SONOS, device_id=kitchen_device, labels={label.label_id})
    entity(DINING_SPEAKER, device_id=device("Den Speaker", den.id), area_id=dining.id)
    entity(DINING_OFFLINE, device_id=device("Dining Sonos", dining.id), state="unavailable")
    entity(KITCHEN_MOVED, device_id=device("Kitchen Radio", kitchen.id), area_id=den.id)
    entity(DEN_SONOS, device_id=device("Den Sonos", den.id))
    entity(KITCHEN_SONOS_MA, device_id=device("Kitchen Sonos MA", None))
    entity(LIVING_LIGHT, area_id=living.id, state="on")
    entity(DINING_LIGHT, area_id=dining.id, state="on")
    entity(KITCHEN_LIGHT, device_id=device("Kitchen Pendants", kitchen.id), state="off")
    entity(DEN_LIGHT, area_id=den.id, state="on")
    entity(KITCHEN_CO2, area_id=kitchen.id, state="640", device_class="carbon_dioxide")
    entity(DINING_CO2, area_id=dining.id, state="unavailable", device_class="carbon_dioxide")
    entry = household_entry(rooms=[])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {
        "entry": entry,
        "living": living,
        "dining": dining,
        "kitchen": kitchen,
        "den": den,
        "label": label.label_id,
    }


async def _merge(client: Any, home: dict[str, Any]) -> str:
    response = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["living"].id, home["dining"].id, home["kitchen"].id],
            "name": "Great Room",
        },
    )
    assert response["success"], response
    return str(response["result"]["merged_id"])


async def _get(client: Any, area_id: str) -> dict[str, Any]:
    response = await _call(client, {"type": "htbw/places/get", "area_id": area_id})
    assert response["success"], response
    return dict(response["result"])


def _scope(place: dict[str, Any], capability: str) -> dict[str, bool]:
    return {o["id"]: o["in_scope"] for o in place["capabilities"][capability]}


async def test_default_scope_is_the_union_of_every_constituent_area(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    merged_id = await _merge(client, home)
    place = await _get(client, merged_id)
    assert {m["area_id"] for m in place["merged"]["members"]} == {
        home["living"].id,
        home["dining"].id,
        home["kitchen"].id,
    }
    # Media: every member Area's speaker, by the entity's Area, else its device's.
    assert _scope(place, "media") == {
        LIVING_SONOS: True,
        LIVING_BEAM: True,
        KITCHEN_SONOS: True,  # device Area fallback (the Owner's Kitchen speaker)
        DINING_SPEAKER: True,  # entity Area takes precedence over its Den device
        DINING_OFFLINE: True,  # in scope, but unavailable (never offered as new)
        KITCHEN_MOVED: False,  # its entity Area (Den) takes precedence over Kitchen
        DEN_SONOS: False,  # another Area: Show all
        KITCHEN_SONOS_MA: False,  # no Area: Show all, whatever its name says
    }
    # The same rule for every other capability: Lighting and an environmental sensor.
    assert _scope(place, "lighting") == {
        LIVING_LIGHT: True,
        DINING_LIGHT: True,
        KITCHEN_LIGHT: True,
        DEN_LIGHT: False,
    }
    assert _scope(place, "carbon_dioxide") == {KITCHEN_CO2: True, DINING_CO2: True}
    # One candidate per resource, each with its stable native identifier and its state.
    media = place["capabilities"]["media"]
    assert len(media) == len({o["id"] for o in media})
    options = {o["id"]: o for o in media}
    assert options[DINING_OFFLINE]["available"] is False
    assert options[KITCHEN_SONOS]["available"] is True
    assert options[KITCHEN_SONOS]["area_name"] == "Kitchen"
    # Label filtering keeps working on the union: the Label tags the Kitchen speaker.
    assert options[KITCHEN_SONOS]["labels"] == [home["label"]]
    assert options[LIVING_SONOS]["labels"] == []
    # Discovery never changes a native Area assignment.
    assert er.async_get(hass).async_get(KITCHEN_SONOS).area_id is None
    assert er.async_get(hass).async_get(KITCHEN_MOVED).area_id == home["den"].id


async def test_individual_places_keep_their_own_area_scope(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    den = await _get(client, home["den"].id)
    assert {i for i, s in _scope(den, "media").items() if s} == {DEN_SONOS, KITCHEN_MOVED}
    living = await _get(client, home["living"].id)
    assert {i for i, s in _scope(living, "media").items() if s} == {LIVING_SONOS, LIVING_BEAM}


async def test_selection_persists_and_unmerge_keeps_each_members_resources(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    merged_id = await _merge(client, home)
    speakers = {
        "name": "Speakers",
        "capability": "media",
        "entity_ids": [LIVING_SONOS, KITCHEN_SONOS, DINING_SPEAKER],
    }
    lights = {"name": "Lights", "capability": "lighting", "entity_ids": [KITCHEN_LIGHT]}
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "name": "Great Room",
            "selections": {},
            "function_names": {},
            "vocabulary": [speakers, lights],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    place = await _get(client, merged_id)
    assert {g["name"]: sorted(t["id"] for t in g["targets"]) for g in place["vocabulary"]} == {
        "Speakers": sorted(speakers["entity_ids"]),
        "Lights": [KITCHEN_LIGHT],
    }
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]
    unmerged = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {item["key"]: "all" for item in plan["items"]},
        },
    )
    assert unmerged["success"], unmerged
    await hass.async_block_till_done()
    kitchen = await _get(client, home["kitchen"].id)
    kitchen_targets = {t["id"] for g in kitchen["vocabulary"] for t in g["targets"]}
    assert {KITCHEN_SONOS, KITCHEN_LIGHT} <= kitchen_targets
    dining = await _get(client, home["dining"].id)
    assert DINING_SPEAKER in {t["id"] for g in dining["vocabulary"] for t in g["targets"]}
    # After unmerge each Place is back to its own Area's scope.
    assert {i for i, s in _scope(kitchen, "media").items() if s} == {KITCHEN_SONOS}
    # Re-merging the same Areas shows the combined vocabulary again, each resource once.
    again = await _get(client, await _merge(client, home))
    combined = {g["name"]: [t["id"] for t in g["targets"]] for g in again["vocabulary"]}
    assert sorted(combined["Speakers"]) == sorted(speakers["entity_ids"])
    assert combined["Lights"] == [KITCHEN_LIGHT]
    assert all(len(ids) == len(set(ids)) for ids in combined.values())
    # The stored order follows the members, not the order saved; the panel treats both as
    # the same assignment (the Merged Place Save defect, #226).
    assert speakers["entity_ids"] == [LIVING_SONOS, KITCHEN_SONOS, DINING_SPEAKER]
    assert combined["Speakers"] == [LIVING_SONOS, DINING_SPEAKER, KITCHEN_SONOS]


async def test_merge_stays_same_floor_and_administrator_only(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    client = await hass_ws_client(hass)
    across = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["den"].id],
            "name": "Across",
        },
    )
    assert not across["success"]
    merged_id = await _merge(client, home)
    user = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _call(
        user,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["living"].id, home["dining"].id],
            "name": "Mine",
        },
    )
    assert refused["error"]["code"] == "unauthorized"
    # A household user reads the Place but never receives the resource candidates.
    place = await _get(user, merged_id)
    assert "capabilities" not in place
    assert KITCHEN_SONOS not in str(place)
