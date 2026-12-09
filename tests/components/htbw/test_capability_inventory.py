"""Capability inventory, Label filtering, and mixed Lighting groups (#226 Slice 2; DL-164).

Home Assistant knows what exists; the household says what it means. Synthetic Areas,
devices, entities, Labels and users only.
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

from custom_components.htbw.const import CONF_ASSIGNMENTS, CONF_VOCABULARY, SUBENTRY_TYPE_ROOM
from custom_components.htbw.operations import (
    LightingRequest,
    OperationError,
    PlannedCall,
    plan_lighting,
)

from .conftest import household_entry, room_subentry_data

DEN_DIMMER = "light.den_floor_lamp"
DEN_ONOFF_LIGHT = "light.den_string_lights"
DEN_PLUG = "switch.den_lamp_plug"
DEN_PUMP = "switch.den_aquarium_pump"
WRAPPED_PLUG = "switch.den_reading_plug"
WRAPPED_LIGHT = "light.den_reading_lamp"
KITCHEN_LIGHT = "light.kitchen_ceiling"
CLOSET_SWITCH = "switch.closet_fan"
UNASSIGNED_LIGHT = "light.porch"
AIR_TEMP = "sensor.den_air_temperature"
AIR_HUMIDITY = "sensor.den_air_humidity"
AIR_CO2 = "sensor.den_air_co2"
MULTI_TEMP = "sensor.den_multi_temperature"
MULTI_HUMIDITY = "sensor.den_multi_humidity"
MULTI_OCCUPANCY = "binary_sensor.den_multi_occupancy"
TRACKER = "device_tracker.den_air_network"
WEATHER = "weather.home_forecast"
NEWS = "event.morning_headlines"
DOORBELL = "event.front_doorbell"
DIMMABLE = {"supported_color_modes": ["brightness"]}
ON_OFF = {"supported_color_modes": ["onoff"]}


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _entity(
    hass: HomeAssistant,
    entity_id: str,
    area_id: str | None = None,
    *,
    device_id: str | None = None,
    platform: str = "synthetic",
    device_class: str | None = None,
    capabilities: dict[str, Any] | None = None,
    name: str | None = None,
    state: str = "on",
) -> None:
    domain, object_id = entity_id.split(".")
    registry = er.async_get(hass)
    registry.async_get_or_create(
        domain,
        platform,
        object_id,
        suggested_object_id=object_id,
        device_id=device_id,
        original_device_class=device_class,
        capabilities=capabilities,
    )
    registry.async_update_entity(entity_id, area_id=area_id)
    attributes: dict[str, Any] = {"friendly_name": name or object_id.replace("_", " ")}
    if capabilities:
        attributes.update(capabilities)
    hass.states.async_set(entity_id, state, attributes)


@pytest.fixture
async def home(hass: HomeAssistant) -> dict[str, Any]:
    """Den (a configured Room), Kitchen and Data Closet on one Floor; some unassigned."""
    floor = fr.async_get(hass).async_create("Main Floor", level=0)
    areas = ar.async_get(hass)
    den = areas.async_create("Den", floor_id=floor.floor_id)
    kitchen = areas.async_create("Kitchen", floor_id=floor.floor_id)
    closet = areas.async_create("Data Closet", floor_id=floor.floor_id)
    source = MockConfigEntry(domain="synthetic")
    source.add_to_hass(hass)
    devices = dr.async_get(hass)
    # One air-quality device: several independent capabilities, entity first.
    air = devices.async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("synthetic", "air")}, name="Air Den"
    )
    devices.async_update_device(air.id, area_id=den.id)
    # A second device that only shares the display name (a network tracker).
    tracker = devices.async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("synthetic", "tracker")}, name="Air Den"
    )
    devices.async_update_device(tracker.id, area_id=den.id)
    multi = devices.async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("synthetic", "multi")}, name="Den Multi"
    )
    devices.async_update_device(multi.id, area_id=den.id)
    plug_device = devices.async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("synthetic", "plug")}, name="Lamp Plug"
    )
    devices.async_update_device(plug_device.id, area_id=den.id)
    _entity(hass, AIR_TEMP, device_id=air.id, device_class="temperature", name="Air Den")
    _entity(hass, AIR_HUMIDITY, device_id=air.id, device_class="humidity", name="Air Den")
    _entity(hass, AIR_CO2, device_id=air.id, device_class="carbon_dioxide", name="Air Den")
    _entity(hass, TRACKER, device_id=tracker.id, name="Air Den", state="home")
    _entity(hass, MULTI_TEMP, device_id=multi.id, device_class="temperature")
    _entity(hass, MULTI_HUMIDITY, device_id=multi.id, device_class="humidity")
    _entity(hass, MULTI_OCCUPANCY, device_id=multi.id, device_class="occupancy")
    _entity(hass, DEN_DIMMER, den.id, capabilities=DIMMABLE)
    _entity(hass, DEN_ONOFF_LIGHT, den.id, capabilities=ON_OFF)
    _entity(hass, DEN_PLUG, device_id=plug_device.id, device_class="outlet")
    _entity(hass, DEN_PUMP, den.id)
    # Core's switch_as_x hides the switch it re-exposes as a light.
    _entity(hass, WRAPPED_PLUG, den.id)
    er.async_get(hass).async_update_entity(
        WRAPPED_PLUG, hidden_by=er.RegistryEntryHider.INTEGRATION
    )
    _entity(hass, WRAPPED_LIGHT, den.id, platform="switch_as_x", capabilities=ON_OFF)
    _entity(hass, KITCHEN_LIGHT, kitchen.id, capabilities=DIMMABLE)
    _entity(hass, CLOSET_SWITCH, closet.id)
    _entity(hass, UNASSIGNED_LIGHT, None, capabilities=DIMMABLE)
    _entity(hass, WEATHER, None, state="sunny")
    _entity(hass, NEWS, closet.id, platform="feedreader", state="unknown")
    _entity(hass, DOORBELL, None, state="unknown")
    entry = household_entry(rooms=[room_subentry_data(den.id, "Den", [])])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {"entry": entry, "den": den, "kitchen": kitchen, "closet": closet, "plug": plug_device}


async def _place(client: Any, area_id: str) -> dict[str, Any]:
    response = await _call(client, {"type": "htbw/places/get", "area_id": area_id})
    assert response["success"], response
    return response["result"]


def _ids(place: dict[str, Any], capability: str, *, scope: bool | None = None) -> set[str]:
    return {
        o["id"]
        for o in place["capabilities"][capability]
        if scope is None or o["in_scope"] is scope
    }


def _option(place: dict[str, Any], capability: str, entity_id: str) -> dict[str, Any]:
    return next(o for o in place["capabilities"][capability] if o["id"] == entity_id)


# --- Inventory and classification ---------------------------------------------------


async def test_discovery_reflects_what_home_assistant_actually_has(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    # Nothing configured provides covers, climate, media or calendars: no candidates,
    # so the panel offers no such capability.
    for capability in ("covers", "climate", "media", "calendar"):
        assert place["capabilities"][capability] == []
    # General Reasoning is never offered (DL-93).
    assert "reasoning" not in place["capability_ids"]
    assert "news" in place["capability_ids"]


async def test_entity_first_classification_of_multifunction_devices(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    # One device answers several capabilities, each through its own entity, once.
    assert _ids(place, "temperature", scope=True) == {AIR_TEMP, MULTI_TEMP}
    assert _ids(place, "humidity", scope=True) == {AIR_HUMIDITY, MULTI_HUMIDITY}
    assert [o["id"] for o in place["capabilities"]["temperature"]].count(AIR_TEMP) == 1
    # Entities with no matching capability (CO2, occupancy, a tracker) are never forced in.
    every = {o["id"] for options in place["capabilities"].values() for o in options}
    assert not every & {AIR_CO2, MULTI_OCCUPANCY, TRACKER}


async def test_duplicate_friendly_names_are_told_apart_by_registry_identity(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    temperature = _option(place, "temperature", AIR_TEMP)
    humidity = _option(place, "humidity", AIR_HUMIDITY)
    # The same display name, different stable identifiers; the tracker sharing the
    # device name is not a sensor and is never offered.
    assert temperature["label"] == humidity["label"] == "Air Den"
    assert temperature["id"] != humidity["id"]
    assert TRACKER not in {o["id"] for options in place["capabilities"].values() for o in options}


async def test_area_scope_merged_union_and_show_all(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    den = await _place(client, home["den"].id)
    # Default scope: the Den's own lights and switches (a device's Area counts).
    assert _ids(den, "lighting", scope=True) == {
        DEN_DIMMER,
        DEN_ONOFF_LIGHT,
        DEN_PLUG,
        DEN_PUMP,
        WRAPPED_LIGHT,
    }
    # Show all: every other Area, the Data Closet, and resources with no Area.
    assert _ids(den, "lighting", scope=False) == {KITCHEN_LIGHT, CLOSET_SWITCH, UNASSIGNED_LIGHT}
    # A Merged Place's default scope is the union of its members.
    merged = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["den"].id, home["kitchen"].id],
            "name": "Great Room",
        },
    )
    assert merged["success"], merged
    response = await _call(
        client, {"type": "htbw/places/get", "area_id": merged["result"]["merged_id"]}
    )
    assert KITCHEN_LIGHT in _ids(response["result"], "lighting", scope=True)
    assert _ids(response["result"], "lighting", scope=False) == {CLOSET_SWITCH, UNASSIGNED_LIGHT}


async def test_household_information_is_available_without_an_area(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["kitchen"].id)
    # Weather with no Area is in every Place's default scope.
    assert _ids(place, "weather", scope=True) == {WEATHER}
    # A feed in the Data Closet is News, offered under Show all; a doorbell event is
    # not News: the providing integration decides, never the name.
    assert _ids(place, "news") == {NEWS}
    assert _option(place, "news", NEWS)["in_scope"] is False
    # An ordinary light with no Area is not household-wide: Show all only.
    assert _option(place, "lighting", UNASSIGNED_LIGHT)["in_scope"] is False


async def test_supported_operations_are_detected_not_assumed(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    assert _option(place, "lighting", DEN_DIMMER)["operations"] == ["on_off", "brightness"]
    assert _option(place, "lighting", DEN_ONOFF_LIGHT)["operations"] == ["on_off"]
    assert _option(place, "lighting", DEN_PLUG)["operations"] == ["on_off"]
    assert _option(place, "temperature", AIR_TEMP)["operations"] == []
    # The switch Core re-exposes as a light is offered once, as the light.
    assert WRAPPED_PLUG not in _ids(place, "lighting")
    assert WRAPPED_LIGHT in _ids(place, "lighting")


# --- Labels -------------------------------------------------------------------------


async def test_labels_come_from_home_assistant_and_match_like_a_target(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    labels = lr.async_get(hass)
    lamps = labels.async_create("Lamps", color="amber")
    audio = labels.async_create("Audio")
    labels.async_create("Unused")
    # A Label on the plug's device tags the plug, exactly as a service target would.
    dr.async_get(hass).async_update_device(home["plug"].id, labels={lamps.label_id})
    er.async_get(hass).async_update_entity(DEN_DIMMER, labels={lamps.label_id, audio.label_id})
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    assert [label["name"] for label in place["labels"]] == ["Audio", "Lamps"]
    assert place["labels"][1]["color"] == "amber"
    assert _option(place, "lighting", DEN_PLUG)["labels"] == [lamps.label_id]
    assert sorted(_option(place, "lighting", DEN_DIMMER)["labels"]) == sorted(
        [lamps.label_id, audio.label_id]
    )
    # Unlabeled resources stay listed: Labels filter discovery, never eligibility.
    assert _option(place, "lighting", DEN_PUMP)["labels"] == []
    # Places never creates, renames or changes a Label.
    assert {label.name for label in labels.async_list_labels()} == {"Lamps", "Audio", "Unused"}


async def test_assignments_survive_label_changes(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    labels = lr.async_get(hass)
    lamps = labels.async_create("Lamps")
    er.async_get(hass).async_update_entity(DEN_PLUG, labels={lamps.label_id})
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, DEN_PLUG]}
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    er.async_get(hass).async_update_entity(DEN_PLUG, labels=set())
    labels.async_delete(lamps.label_id)
    await hass.async_block_till_done()
    place = await _place(client, home["den"].id)
    assert [t["id"] for t in place["vocabulary"][0]["targets"]] == [DEN_DIMMER, DEN_PLUG]
    assert place["labels"] == []


# --- Mixed-domain Lighting membership -----------------------------------------------


async def test_mixed_light_and_switch_group_saves_with_operations(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, DEN_PLUG]}
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": den.id, "vocabulary": [group]}
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    room = next(s for s in entry.subentries.values() if s.subentry_type == SUBENTRY_TYPE_ROOM)
    # Persistence is unchanged: name, capability, explicit identifiers only.
    assert room.data[CONF_VOCABULARY] == [group]
    assert room.data[CONF_ASSIGNMENTS] == []
    place = await _place(client, den.id)
    targets = {t["id"]: t["operations"] for t in place["vocabulary"][0]["targets"]}
    assert targets == {DEN_DIMMER: ["on_off", "brightness"], DEN_PLUG: ["on_off"]}


@pytest.mark.parametrize(
    ("capability", "entity_id"),
    [("temperature", DEN_PLUG), ("covers", DEN_PLUG), ("lighting", AIR_TEMP)],
)
async def test_a_switch_is_only_ever_lighting(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    capability: str,
    entity_id: str,
) -> None:
    client = await hass_ws_client(hass)
    group = {"name": "Thing", "capability": capability, "entity_ids": [entity_id]}
    response = await _call(
        client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
    )
    assert response["error"]["code"] == "vocabulary_ineligible"


async def test_an_unavailable_member_keeps_its_assignment_and_says_so(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, DEN_PLUG]}
    assert (
        await _call(
            client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
        )
    )["success"]
    await hass.async_block_till_done()
    hass.states.async_set(DEN_PLUG, "unavailable")
    await hass.async_block_till_done()
    place = await _place(client, home["den"].id)
    plug = next(t for t in place["vocabulary"][0]["targets"] if t["id"] == DEN_PLUG)
    assert plug["exists"] is True
    assert plug["available"] is False


async def test_non_admin_receives_no_inventory_or_labels(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    place = await _place(client, home["den"].id)
    for key in ("capabilities", "labels", "vocabulary", "candidates"):
        assert key not in place


# --- Lighting operation mapping (DL-164) ---------------------------------------------

MEMBERS = [
    (DEN_DIMMER, ["on_off", "brightness"]),
    (DEN_ONOFF_LIGHT, ["on_off"]),
    (DEN_PLUG, ["on_off"]),
    ("light.missing", []),
]


def test_level_dims_what_can_dim_and_turns_on_the_rest() -> None:
    plan = plan_lighting(LightingRequest("level", 50), MEMBERS)
    assert plan.calls == (
        PlannedCall(DEN_DIMMER, "light", "turn_on", {"brightness_pct": 50}),
        PlannedCall(DEN_ONOFF_LIGHT, "light", "turn_on"),
        PlannedCall(DEN_PLUG, "switch", "turn_on"),
    )
    assert plan.skipped == ("light.missing",)


@pytest.mark.parametrize("request_", [LightingRequest("level", 0), LightingRequest("off")])
def test_zero_and_off_turn_every_member_off(request_: LightingRequest) -> None:
    plan = plan_lighting(request_, MEMBERS)
    assert plan.calls == (
        PlannedCall(DEN_DIMMER, "light", "turn_off"),
        PlannedCall(DEN_ONOFF_LIGHT, "light", "turn_off"),
        PlannedCall(DEN_PLUG, "switch", "turn_off"),
    )


def test_on_turns_every_member_on_without_forcing_a_level() -> None:
    plan = plan_lighting(LightingRequest("on"), MEMBERS)
    assert all(call.service == "turn_on" and not call.data for call in plan.calls)
    assert len(plan.calls) == 3


@pytest.mark.parametrize(
    "request_",
    [
        LightingRequest("level", 101),
        LightingRequest("level", -1),
        LightingRequest("level", None),
        LightingRequest("on", 50),
        LightingRequest("dim", None),  # type: ignore[arg-type]
    ],
)
def test_undefined_requests_are_refused(request_: LightingRequest) -> None:
    with pytest.raises(OperationError):
        plan_lighting(request_, MEMBERS)


def test_the_fallback_never_reaches_other_families() -> None:
    plan = plan_lighting(
        LightingRequest("level", 50), [("cover.den_shade", ["on_off"]), (AIR_TEMP, [])]
    )
    assert plan.calls == ()
    assert plan.skipped == ("cover.den_shade", AIR_TEMP)
