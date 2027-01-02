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

from custom_components.htbw.const import CONF_ASSIGNMENTS, CONF_VOCABULARY
from custom_components.htbw.operations import (
    LightingRequest,
    OperationError,
    PlannedCall,
    plan_lighting,
)

from .conftest import household_entry, room_record, update_place_data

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
# Owner-observed Den examples (#226, HA-DEV): integration settings, not household devices.
SONOS_SETTINGS = (
    "switch.den_sonos_crossfade",
    "switch.den_sonos_loudness",
    "switch.den_sonos_tv_autoplay",
    "switch.den_sonos_ungroup_on_autoplay",
)
VOICE_LED_RING = "light.den_voice_led_ring"
VOICE_MUTE = "switch.den_voice_mute"
VOICE_WAKE_SOUND = "switch.den_voice_wake_sound"
VOICE_CHIP_TEMP = "sensor.den_voice_chip_temperature"
DEN_DESK_LAMP = "light.den_desk_lamp"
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
    entity_category: er.EntityCategory | None = None,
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
        entity_category=entity_category,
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
    # A lamp plug the household classified in Home Assistant with "Show as: Light":
    # Core's switch_as_x hides the switch and exposes a light on the same device.
    _entity(hass, WRAPPED_PLUG, device_id=plug_device.id)
    er.async_get(hass).async_update_entity(
        WRAPPED_PLUG, hidden_by=er.RegistryEntryHider.INTEGRATION
    )
    _entity(
        hass, WRAPPED_LIGHT, device_id=plug_device.id, platform="switch_as_x", capabilities=ON_OFF
    )
    # Integration settings and readings about the devices themselves.
    config = er.EntityCategory.CONFIG
    for index, setting in enumerate(SONOS_SETTINGS):
        state = "unavailable" if index % 2 else "off"
        _entity(hass, setting, den.id, platform="sonos", entity_category=config, state=state)
    _entity(
        hass,
        VOICE_LED_RING,
        den.id,
        platform="esphome",
        capabilities=DIMMABLE,
        entity_category=config,
    )
    _entity(hass, VOICE_MUTE, den.id, platform="esphome", entity_category=config)
    _entity(hass, VOICE_WAKE_SOUND, den.id, platform="esphome", entity_category=config)
    _entity(
        hass,
        VOICE_CHIP_TEMP,
        den.id,
        platform="esphome",
        device_class="temperature",
        entity_category=er.EntityCategory.DIAGNOSTIC,
    )
    # A real Den lamp that is currently unavailable.
    _entity(hass, DEN_DESK_LAMP, den.id, capabilities=DIMMABLE, state="unavailable")
    _entity(hass, KITCHEN_LIGHT, kitchen.id, capabilities=DIMMABLE)
    _entity(hass, CLOSET_SWITCH, closet.id)
    _entity(hass, UNASSIGNED_LIGHT, None, capabilities=DIMMABLE)
    _entity(hass, WEATHER, None, state="sunny")
    _entity(hass, NEWS, closet.id, platform="feedreader", state="unknown")
    _entity(hass, DOORBELL, None, state="unknown")
    entry = household_entry(rooms=[room_record(den.id, "Den", [])])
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
    # Nothing configured provides covers, climate or media: no candidates, so the panel
    # offers no such capability.
    for capability in ("covers", "climate", "media"):
        assert place["capabilities"][capability] == []
    # Person capabilities follow the Person, never a Room (DL-242): not offered here.
    person = {"calendar", "todo", "news", "weather", "mail", "ai_conversation", "ai_tasks"}
    assert not person & set(place["capability_ids"])
    assert "reasoning" not in place["capability_ids"]


async def test_entity_first_classification_of_multifunction_devices(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    # One device answers several capabilities, each through its own entity, once.
    assert _ids(place, "temperature", scope=True) == {AIR_TEMP, MULTI_TEMP}
    assert _ids(place, "humidity", scope=True) == {AIR_HUMIDITY, MULTI_HUMIDITY}
    assert [o["id"] for o in place["capabilities"]["temperature"]].count(AIR_TEMP) == 1
    # CO2 and occupancy now have governed capabilities (DL-170), each through its own
    # entity of the same device and only there; a tracker has none and is never forced in.
    assert _ids(place, "carbon_dioxide", scope=True) == {AIR_CO2}
    assert _ids(place, "occupancy", scope=True) == {MULTI_OCCUPANCY}
    homes = {
        capability
        for capability, options in place["capabilities"].items()
        for o in options
        if o["id"] in {AIR_CO2, MULTI_OCCUPANCY}
    }
    assert homes == {"carbon_dioxide", "occupancy"}
    every = {o["id"] for options in place["capabilities"].values() for o in options}
    assert TRACKER not in every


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
    # Default scope: the Den's own primary lights (a device's Area counts), including
    # the lamp plug shown as a light. The unavailable desk lamp is listed, marked, for
    # the panel to keep out of new choices.
    assert _ids(den, "lighting", scope=True) == {
        DEN_DIMMER,
        DEN_ONOFF_LIGHT,
        WRAPPED_LIGHT,
        DEN_DESK_LAMP,
    }
    assert _option(den, "lighting", DEN_DESK_LAMP)["available"] is False
    # Show all widens the Area scope only: other Areas, the Data Closet, no Area, and
    # still no switch and no integration setting.
    assert _ids(den, "lighting", scope=False) == {KITCHEN_LIGHT, UNASSIGNED_LIGHT}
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
    assert _ids(response["result"], "lighting", scope=False) == {UNASSIGNED_LIGHT}


async def test_information_without_an_area_is_offered_under_show_all(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["kitchen"].id)
    # Weather and News are Person capabilities (DL-242): information follows the Person,
    # so neither is offered to a Room, and neither resource appears under another one.
    assert "weather" not in place["capabilities"] and "news" not in place["capabilities"]
    offered = {o["id"] for options in place["capabilities"].values() for o in options}
    assert WEATHER not in offered and NEWS not in offered
    # An ordinary light with no Area is not household-wide: Show all only.
    assert _option(place, "lighting", UNASSIGNED_LIGHT)["in_scope"] is False


async def test_supported_operations_are_detected_not_assumed(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    assert _option(place, "lighting", DEN_DIMMER)["operations"] == ["on_off", "brightness"]
    assert _option(place, "lighting", DEN_ONOFF_LIGHT)["operations"] == ["on_off"]
    # The lamp plug shown as a light is on/off only; offered once, as the light.
    assert _option(place, "lighting", WRAPPED_LIGHT)["operations"] == ["on_off"]
    assert WRAPPED_PLUG not in _ids(place, "lighting")
    assert _option(place, "temperature", AIR_TEMP)["operations"] == []


# --- Lighting eligibility: on/off is not lighting (Owner correction, #226) -----------


async def test_owner_observed_den_settings_are_never_lighting(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    every = {o["id"] for options in place["capabilities"].values() for o in options}
    # Sonos settings, the voice satellite's Mute, Wake Sound and LED Ring, its chip
    # temperature: none is offered for any capability, in scope or under Show all,
    # available or not.
    for entity_id in (
        *SONOS_SETTINGS,
        VOICE_LED_RING,
        VOICE_MUTE,
        VOICE_WAKE_SOUND,
        VOICE_CHIP_TEMP,
    ):
        assert entity_id not in every, entity_id
    # An ordinary switch is offered as a Switch (DL-242) and as nothing else.
    for entity_id in (DEN_PLUG, DEN_PUMP, CLOSET_SWITCH):
        assert [c for c in place["capabilities"] if entity_id in _ids(place, c)] == ["switch"]
    # A switch shown as a light is offered once, as the light.
    assert WRAPPED_PLUG not in every
    # The capability list offers Lighting because real lights exist, not because of them.
    assert all(o["id"].startswith("light.") for o in place["capabilities"]["lighting"])


@pytest.mark.parametrize(
    ("capability", "entity_id"),
    [
        ("lighting", SONOS_SETTINGS[0]),
        ("lighting", SONOS_SETTINGS[1]),
        ("lighting", VOICE_MUTE),
        ("lighting", VOICE_WAKE_SOUND),
        ("lighting", VOICE_LED_RING),
        ("lighting", DEN_PLUG),
        ("lighting", DEN_PUMP),
        ("lighting", AIR_TEMP),
        ("temperature", VOICE_CHIP_TEMP),
        ("temperature", DEN_PLUG),
        ("covers", DEN_PLUG),
    ],
)
async def test_save_validation_refuses_what_discovery_never_offers(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    capability: str,
    entity_id: str,
) -> None:
    room = next(r for r in home["entry"].runtime_data.records if not r.is_merged)
    before = dict(room.data)
    client = await hass_ws_client(hass)
    group = {"name": "Thing", "capability": capability, "entity_ids": [entity_id]}
    response = await _call(
        client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
    )
    assert response["error"]["code"] == "vocabulary_ineligible"
    assert dict(room.data) == before


async def test_a_lamps_label_never_makes_a_resource_lighting(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    lamps = lr.async_get(hass).async_create("Lamps")
    registry = er.async_get(hass)
    for entity_id in (DEN_PLUG, AIR_TEMP, SONOS_SETTINGS[0]):
        registry.async_update_entity(entity_id, labels={lamps.label_id})
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    lighting = _ids(place, "lighting")
    # A labeled plug, a labeled temperature sensor and a labeled Sonos setting stay
    # out of Lighting: a Label narrows discovery and never declares a capability.
    assert not lighting & {DEN_PLUG, AIR_TEMP, SONOS_SETTINGS[0]}
    # The temperature sensor is still Temperature, and only Temperature.
    assert AIR_TEMP in _ids(place, "temperature")
    response = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": home["den"].id,
            "vocabulary": [{"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_PLUG]}],
        },
    )
    assert response["error"]["code"] == "vocabulary_ineligible"


async def test_a_lamp_plug_shown_as_a_light_qualifies(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, WRAPPED_LIGHT]}
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
    )
    assert saved["success"], saved


async def test_a_previously_saved_switch_is_kept_and_marked(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """Saved before the correction, a switch stays assigned; it is never rewritten."""
    entry, den = home["entry"], home["den"]
    room = next(r for r in entry.runtime_data.records if not r.is_merged)
    old = {"name": "Lights", "capability": "lighting", "entity_ids": [DEN_DIMMER, DEN_PLUG]}
    await update_place_data(hass, entry, room, {**room.data, CONF_VOCABULARY: [old]})
    client = await hass_ws_client(hass)
    place = await _place(client, den.id)
    targets = {t["id"]: t for t in place["vocabulary"][0]["targets"]}
    assert list(targets) == [DEN_DIMMER, DEN_PLUG]
    assert targets[DEN_PLUG]["eligible"] is False
    assert targets[DEN_PLUG]["operations"] == []
    assert targets[DEN_DIMMER]["eligible"] is True
    # Saving the group unchanged keeps it exactly as it was.
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": den.id, "vocabulary": [old]}
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    room = next(r for r in entry.runtime_data.records if not r.is_merged)
    assert room.data[CONF_VOCABULARY] == [old]


# --- Labels -------------------------------------------------------------------------


async def test_labels_come_from_home_assistant_and_match_like_a_target(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    labels = lr.async_get(hass)
    lamps = labels.async_create("Lamps", color="amber")
    audio = labels.async_create("Audio")
    labels.async_create("Unused")
    before = {label.name for label in labels.async_list_labels()}
    # A Label on the plug's device tags its light, exactly as a service target would.
    dr.async_get(hass).async_update_device(home["plug"].id, labels={lamps.label_id})
    er.async_get(hass).async_update_entity(DEN_DIMMER, labels={lamps.label_id, audio.label_id})
    client = await hass_ws_client(hass)
    place = await _place(client, home["den"].id)
    assert [label["name"] for label in place["labels"]] == ["Audio", "Lamps"]
    assert place["labels"][1]["color"] == "amber"
    assert _option(place, "lighting", WRAPPED_LIGHT)["labels"] == [lamps.label_id]
    assert sorted(_option(place, "lighting", DEN_DIMMER)["labels"]) == sorted(
        [lamps.label_id, audio.label_id]
    )
    # Unlabeled resources stay listed: Labels filter discovery, never eligibility.
    assert _option(place, "lighting", DEN_ONOFF_LIGHT)["labels"] == []
    # Places never creates, renames or changes a Label.
    assert {label.name for label in labels.async_list_labels()} == before


async def test_assignments_survive_label_changes(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    labels = lr.async_get(hass)
    lamps = labels.async_create("Lamps")
    er.async_get(hass).async_update_entity(WRAPPED_LIGHT, labels={lamps.label_id})
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, WRAPPED_LIGHT]}
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    er.async_get(hass).async_update_entity(WRAPPED_LIGHT, labels=set())
    labels.async_delete(lamps.label_id)
    await hass.async_block_till_done()
    place = await _place(client, home["den"].id)
    assert [t["id"] for t in place["vocabulary"][0]["targets"]] == [DEN_DIMMER, WRAPPED_LIGHT]
    assert place["labels"] == []


# --- Mixed Lighting membership ------------------------------------------------------


async def test_mixed_dimmable_and_on_off_group_saves_with_operations(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, WRAPPED_LIGHT]}
    saved = await _call(
        client, {"type": "htbw/rooms/update", "area_id": den.id, "vocabulary": [group]}
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    room = next(r for r in entry.runtime_data.records if not r.is_merged)
    # Persistence is unchanged: name, capability, explicit identifiers only.
    assert room.data[CONF_VOCABULARY] == [group]
    assert room.data[CONF_ASSIGNMENTS] == []
    place = await _place(client, den.id)
    targets = {t["id"]: t["operations"] for t in place["vocabulary"][0]["targets"]}
    assert targets == {DEN_DIMMER: ["on_off", "brightness"], WRAPPED_LIGHT: ["on_off"]}


async def test_an_unavailable_member_keeps_its_assignment_and_says_so(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [DEN_DIMMER, WRAPPED_LIGHT]}
    assert (
        await _call(
            client, {"type": "htbw/rooms/update", "area_id": home["den"].id, "vocabulary": [group]}
        )
    )["success"]
    await hass.async_block_till_done()
    hass.states.async_set(WRAPPED_LIGHT, "unavailable")
    await hass.async_block_till_done()
    place = await _place(client, home["den"].id)
    plug = next(t for t in place["vocabulary"][0]["targets"] if t["id"] == WRAPPED_LIGHT)
    # Unavailable is not incompatible: still eligible, still assigned, marked.
    assert plug["exists"] is True
    assert plug["available"] is False
    assert plug["eligible"] is True


async def test_reading_places_never_changes_the_den_room(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    room = next(r for r in home["entry"].runtime_data.records if not r.is_merged)
    before = dict(room.data)
    client = await hass_ws_client(hass)
    await _place(client, home["den"].id)
    await _call(client, {"type": "htbw/places/list"})
    assert dict(room.data) == before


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
    (WRAPPED_LIGHT, ["on_off"]),
    ("light.missing", []),
]


def test_level_dims_what_can_dim_and_turns_on_the_rest() -> None:
    plan = plan_lighting(LightingRequest("level", 50), MEMBERS)
    assert plan.calls == (
        PlannedCall(DEN_DIMMER, "light", "turn_on", {"brightness_pct": 50}),
        PlannedCall(DEN_ONOFF_LIGHT, "light", "turn_on"),
        PlannedCall(WRAPPED_LIGHT, "light", "turn_on"),
    )
    assert plan.skipped == ("light.missing",)


@pytest.mark.parametrize("request_", [LightingRequest("level", 0), LightingRequest("off")])
def test_zero_and_off_turn_every_member_off(request_: LightingRequest) -> None:
    plan = plan_lighting(request_, MEMBERS)
    assert plan.calls == (
        PlannedCall(DEN_DIMMER, "light", "turn_off"),
        PlannedCall(DEN_ONOFF_LIGHT, "light", "turn_off"),
        PlannedCall(WRAPPED_LIGHT, "light", "turn_off"),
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
