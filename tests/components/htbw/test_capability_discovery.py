"""Configured-integration discovery, adoption and removal safety (#226; DL-170).

A synthetic home modelled on the representative integrations: air-Q, OpenAI, Shopping
List, Asset Intelligence, Sonos and Home Assistant Voice. Everything is synthetic;
nothing is read from a real instance.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import CONF_ASSIGNMENTS, SUBENTRY_TYPE_ROOM

from .conftest import household_entry, room_subentry_data

AIRQ_T = "sensor.airq_den_temperature"
AIRQ_RH = "sensor.airq_den_humidity"
AIRQ_DEW = "sensor.airq_den_dew_point"
AIRQ_CO = "sensor.airq_den_carbon_monoxide"
AIRQ_CO2 = "sensor.airq_den_carbon_dioxide"
AIRQ_HCHO = "sensor.airq_den_formaldehyde"
AIRQ_NOISE = "sensor.airq_den_noise"
AIRQ_MOLD = "sensor.airq_den_mold_index"
AIRQ_HEALTH = "sensor.airq_den_health_index"
AIRQ_LED = "number.airq_den_led_brightness"
KITCHEN_CO2 = "sensor.airq_kitchen_carbon_dioxide"
SATELLITE = "assist_satellite.voice_den"
VOICE_BUTTON = "event.voice_den_button_press"
VOICE_SWITCH = "switch.voice_den_mute"
SONOS = "media_player.office_sonos"
SONOS_LOUDNESS = "switch.office_sonos_loudness"
CONVERSATION = "conversation.openai_conversation"
AI_TASK = "ai_task.openai_ai_task"
STT = "stt.openai_stt"
TTS = "tts.openai_tts"
SHOPPING = "todo.shopping_list"
PIANO = "sensor.grand_piano"
LOANED = "sensor.loaned_painting"
AI_DIAGNOSTIC = "sensor.asset_intelligence_count"
DISABLED = "sensor.airq_den_virus_index"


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


class Home:
    """A synthetic home built through Home Assistant's own registries."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.entities = er.async_get(hass)
        self.devices = dr.async_get(hass)
        self.areas = ar.async_get(hass)

    def integration(self, domain: str, title: str) -> MockConfigEntry:
        entry = MockConfigEntry(domain=domain, title=title)
        entry.add_to_hass(self.hass)
        return entry

    def device(self, entry: MockConfigEntry, name: str, area_id: str | None) -> str:
        device = self.devices.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={(entry.domain, name)}, name=name
        )
        self.devices.async_update_device(device.id, area_id=area_id)
        return device.id

    def entity(
        self,
        entry: MockConfigEntry,
        entity_id: str,
        *,
        device_id: str | None = None,
        device_class: str | None = None,
        translation_key: str | None = None,
        category: EntityCategory | None = None,
        state: str = "1",
        disabled: bool = False,
    ) -> None:
        domain, object_id = entity_id.split(".", 1)
        self.entities.async_get_or_create(
            domain,
            entry.domain,
            object_id,
            suggested_object_id=object_id,
            config_entry=entry,
            device_id=device_id,
            original_device_class=device_class,
            translation_key=translation_key,
            entity_category=category,
            disabled_by=er.RegistryEntryDisabler.USER if disabled else None,
        )
        if not disabled:
            attributes = {"device_class": device_class} if device_class else {}
            self.hass.states.async_set(entity_id, state, attributes)


@pytest.fixture
async def home(hass: HomeAssistant) -> dict[str, Any]:
    h = Home(hass)
    den = h.areas.async_create("Den")
    kitchen = h.areas.async_create("Kitchen")
    closet = h.areas.async_create("Data Closet")

    airq = h.integration("airq", "airQ-Den")
    air_den = h.device(airq, "airQ-Den", den.id)
    h.entity(airq, AIRQ_T, device_id=air_den, device_class="temperature", state="21.5")
    h.entity(airq, AIRQ_RH, device_id=air_den, device_class="humidity", state="48")
    h.entity(
        airq, AIRQ_DEW, device_id=air_den, device_class="temperature", translation_key="dew_point"
    )
    h.entity(airq, AIRQ_CO, device_id=air_den, translation_key="carbon_monoxide")
    h.entity(airq, AIRQ_CO2, device_id=air_den, device_class="carbon_dioxide")
    h.entity(airq, AIRQ_HCHO, device_id=air_den, translation_key="formaldehyde")
    h.entity(airq, AIRQ_NOISE, device_id=air_den, device_class="sound_pressure")
    h.entity(airq, AIRQ_MOLD, device_id=air_den, translation_key="mold")
    h.entity(airq, AIRQ_HEALTH, device_id=air_den, translation_key="health_index")
    h.entity(airq, AIRQ_LED, device_id=air_den)
    h.entity(airq, DISABLED, device_id=air_den, translation_key="virus_index", disabled=True)
    airq_kitchen = h.integration("airq", "airQ-Kitchen")
    air_kitchen = h.device(airq_kitchen, "airQ-Kitchen", kitchen.id)
    h.entity(airq_kitchen, KITCHEN_CO2, device_id=air_kitchen, device_class="carbon_dioxide")

    esphome = h.integration("esphome", "Home Assistant Voice")
    voice = h.device(esphome, "Voice Assistant - DEV", den.id)
    h.entity(esphome, SATELLITE, device_id=voice, state="idle")
    h.entity(esphome, VOICE_BUTTON, device_id=voice, device_class="button")
    h.entity(esphome, VOICE_SWITCH, device_id=voice, category=EntityCategory.CONFIG)

    sonos = h.integration("sonos", "Sonos")
    speaker = h.device(sonos, "Office Sonos", den.id)
    h.entity(sonos, SONOS, device_id=speaker, device_class="speaker", state="idle")
    h.entity(sonos, SONOS_LOUDNESS, device_id=speaker, category=EntityCategory.CONFIG)

    openai = h.integration("openai_conversation", "ChatGPT")
    for entity_id in (CONVERSATION, AI_TASK, STT, TTS):
        h.entity(openai, entity_id, device_id=h.device(openai, entity_id, closet.id))

    shopping = h.integration("shopping_list", "Shopping list")
    h.entity(shopping, SHOPPING, state="2")

    assets = h.integration("asset_intelligence", "Asset Intelligence")
    h.entity(assets, PIANO, device_id=h.device(assets, "Grand Piano", den.id), state="ok")
    h.entity(assets, LOANED, device_id=h.device(assets, "Loaned Painting", None), state="ok")
    h.entity(assets, AI_DIAGNOSTIC, category=EntityCategory.DIAGNOSTIC)

    # The household's Den predates Devices & Capabilities: two role records, and a native
    # Area temperature source, with no vocabulary.
    h.areas.async_update(den.id, temperature_entity_id=AIRQ_T)
    entry = household_entry(
        rooms=[
            room_subentry_data(
                den.id,
                "Den",
                [
                    _record(den.id, "voice_input", SATELLITE),
                    _record(den.id, "spoken_response_output", SONOS),
                ],
            )
        ]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {"den": den, "kitchen": kitchen, "entry": entry}


def _resources(inventory: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["id"]: r for i in inventory["integrations"] for r in i["resources"]}


async def test_inventory_covers_every_configured_integration(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    inventory = (await _call(client, {"type": "htbw/capabilities/inventory"}))["result"]
    configured = {(e.domain, e.title) for e in hass.config_entries.async_entries()}
    assert {(i["domain"], i["title"]) for i in inventory["integrations"]} == configured
    found = _resources(inventory)

    def state(entity_id: str) -> tuple[str, list[str], str | None]:
        r = found[entity_id]
        return r["status"], r["capabilities"], r["reason"]

    # air-Q: each measurement through its own entity of one device, never by name.
    assert state(AIRQ_T) == ("commissionable", ["temperature"], None)
    assert state(AIRQ_DEW) == ("commissionable", ["dew_point"], None)  # not Temperature
    assert state(AIRQ_CO) == ("commissionable", ["carbon_monoxide"], None)
    assert state(AIRQ_HCHO) == ("commissionable", ["formaldehyde"], None)
    assert state(AIRQ_NOISE) == ("commissionable", ["noise"], None)
    assert state(AIRQ_MOLD) == ("commissionable", ["airq_mold_index"], None)
    assert state(AIRQ_HEALTH)[0] == "unclassified"  # reported, not forced into a capability
    assert state(AIRQ_LED)[0] == "unclassified"
    assert state(DISABLED)[0] == "disabled"
    assert len({found[e]["device_id"] for e in (AIRQ_T, AIRQ_DEW, AIRQ_CO2, AIRQ_NOISE)}) == 1
    # Home Assistant Voice and Sonos.
    assert state(SATELLITE) == ("commissionable", ["voice_assistant"], None)
    assert state(SONOS) == ("commissionable", ["media"], None)
    assert state(VOICE_SWITCH) == ("excluded_category", [], "config")
    assert state(SONOS_LOUDNESS) == ("excluded_category", [], "config")
    assert state(VOICE_BUTTON)[0] == "unclassified"  # a button event is not a remote
    # OpenAI: discovered, never commissionable; General Reasoning stays governed (DL-93).
    assert state(CONVERSATION) == ("requires_governance", [], "general_reasoning")
    assert state(AI_TASK) == ("requires_governance", [], "general_reasoning")
    assert state(STT) == ("requires_governance", [], "speech_provider")
    assert state(TTS) == ("requires_governance", [], "speech_provider")
    # Shopping List and Asset Intelligence.
    assert state(SHOPPING) == ("commissionable", ["todo"], None)
    assert state(PIANO) == ("commissionable", ["assets"], None)
    assert state(AI_DIAGNOSTIC) == ("excluded_category", [], "diagnostic")
    # The Place relationship is the native one, read and never changed.
    assert found[PIANO]["area_id"] == home["den"].id
    assert found[LOANED]["area_id"] is None
    assert found[CONVERSATION]["area_id"] is not None


async def test_inventory_is_administrator_only(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    response = await _call(client, {"type": "htbw/capabilities/inventory"})
    assert response["error"]["code"] == "unauthorized"


async def test_capabilities_are_global_and_resources_place_first(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    kitchen = (await _call(client, {"type": "htbw/places/get", "area_id": home["kitchen"].id}))[
        "result"
    ]
    caps = kitchen["capabilities"]

    def scope(capability: str) -> dict[str, bool]:
        return {o["id"]: o["in_scope"] for o in caps[capability]}

    # Every capability with a resource anywhere is listed for the Kitchen, whatever its
    # own Area holds; the selector's default scope is the Kitchen's Area only.
    assert scope("carbon_dioxide") == {KITCHEN_CO2: True, AIRQ_CO2: False}
    assert scope("formaldehyde") == {AIRQ_HCHO: False}
    assert scope("assets") == {PIANO: False, LOANED: False}
    assert scope("todo") == {SHOPPING: False}  # no Area: Show all, like everything else
    # Never offered, anywhere: General Reasoning, speech providers, settings, diagnostics.
    every = {o["id"] for options in caps.values() for o in options}
    assert not every & {CONVERSATION, AI_TASK, STT, TTS, VOICE_SWITCH, AI_DIAGNOSTIC}
    den = (await _call(client, {"type": "htbw/places/get", "area_id": home["den"].id}))["result"]
    assert {o["id"]: o["in_scope"] for o in den["capabilities"]["assets"]} == {
        PIANO: True,
        LOANED: False,
    }
    assert AIRQ_DEW not in {o["id"] for o in den["capabilities"]["temperature"]}


async def test_legacy_den_is_proposed_for_adoption_without_change(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, den = home["entry"], home["den"]
    stored = _room(entry, den.id)
    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    proposals = {(p["kind"], p["key"]): p for p in place["adoption"]}
    assert set(proposals) == {
        ("interaction", "voice_input"),
        ("interaction", "spoken_response_output"),
        ("environment", "temperature"),
    }
    assert proposals[("interaction", "voice_input")]["capability"] == "voice_assistant"
    assert proposals[("environment", "temperature")]["id"] == AIRQ_T
    assert all(p["eligible"] and p["groups"] == [] for p in proposals.values())
    assert place["interaction"]["voice_input"]["records"][0]["commissioned"] is False
    assert place["environment"]["purposes"]["temperature"]["authority"]["commissioned"] is False
    # Reading proposes; it never writes, names, or copies anything.
    assert _room(entry, den.id) == stored
    assert "vocabulary" not in stored

    # The household names the satellite: it is adopted, and the binding is untouched.
    saved = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": den.id,
            "selections": {"voice_input": [SATELLITE], "spoken_response_output": [SONOS]},
            "vocabulary": [
                {"name": "Assistant", "capability": "voice_assistant", "entity_ids": [SATELLITE]}
            ],
        },
    )
    assert saved["success"], saved
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": den.id}))["result"]
    assert {(p["kind"], p["key"]) for p in place["adoption"]} == {
        ("interaction", "spoken_response_output"),
        ("environment", "temperature"),
    }
    assert place["interaction"]["voice_input"]["records"][0]["commissioned"] is True
    assert place["interaction"]["voice_input"]["default"]["reference_id"] == SATELLITE
    records = _room(entry, den.id)[CONF_ASSIGNMENTS]
    assert sorted(r["reference_id"] for r in records) == [SATELLITE, SONOS]  # no duplicates
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AIRQ_T


async def test_a_member_an_established_relationship_needs_is_never_removed_silently(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    selections = {"voice_input": [SATELLITE], "spoken_response_output": [SONOS]}
    commissioned = [
        {"name": "Assistant", "capability": "voice_assistant", "entity_ids": [SATELLITE]},
        {"name": "Den temperature", "capability": "temperature", "entity_ids": [AIRQ_T]},
    ]
    first = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": den.id,
            "selections": selections,
            "vocabulary": commissioned,
        },
    )
    assert first["success"], first
    await hass.async_block_till_done()
    before = _room(entry, den.id)
    for remaining, dependent in (
        ([commissioned[1]], "interaction:voice_input"),
        ([commissioned[0]], "environment:temperature"),
    ):
        refused = await _call(
            client,
            {
                "type": "htbw/rooms/update",
                "area_id": den.id,
                "selections": selections,
                "vocabulary": remaining,
            },
        )
        assert refused["error"]["code"] == "vocabulary_in_use"
        assert dependent in refused["error"]["message"]
        assert _room(entry, den.id) == before
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AIRQ_T


def _room(entry: MockConfigEntry, area_id: str) -> dict[str, Any]:
    return next(
        dict(s.data)
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_TYPE_ROOM and s.unique_id == area_id
    )
