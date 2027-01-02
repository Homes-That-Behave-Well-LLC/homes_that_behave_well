"""Configured-integration discovery, derived summaries and vocabulary deletion (#226).

DL-170 discovery and DL-171 commissioning, against a synthetic home modelled on the
representative integrations: air-Q, OpenAI, Shopping List, Asset Intelligence, Sonos
and Home Assistant Voice. Everything is synthetic; nothing is read from a real instance.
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

from custom_components.htbw.const import CONF_ASSIGNMENTS
from custom_components.htbw.vocabulary import validate_groups

from .conftest import household_entry, place, room_record, stored_household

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
VOICE_SPEAKER = "media_player.voice_den_speaker"
SONOS_LOUDNESS = "switch.office_sonos_loudness"
CONVERSATION = "conversation.openai_conversation"
AI_TASK = "ai_task.openai_ai_task"
STT = "stt.openai_stt"
TTS = "tts.openai_tts"
SHOPPING = "todo.shopping_list"
SCENE = "scene.movie_night"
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
    h.entity(esphome, VOICE_SPEAKER, device_id=voice, device_class="speaker", state="idle")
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

    scenes = h.integration("scene_provider", "Scenes")
    h.entity(scenes, SCENE, state="unknown")

    assets = h.integration("asset_intelligence", "Asset Intelligence")
    h.entity(assets, PIANO, device_id=h.device(assets, "Grand Piano", den.id), state="ok")
    h.entity(assets, LOANED, device_id=h.device(assets, "Loaned Painting", None), state="ok")
    h.entity(assets, AI_DIAGNOSTIC, category=EntityCategory.DIAGNOSTIC)

    # The household's Den predates Devices & Capabilities: two role records, and a native
    # Area temperature source, with no vocabulary (DL-171: history, not commissioning).
    h.areas.async_update(den.id, temperature_entity_id=AIRQ_T)
    entry = household_entry(
        rooms=[
            room_record(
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
    # A reading Home Assistant gives no device class is the derived Sensor capability (DL-242).
    assert state(AIRQ_HEALTH) == ("commissionable", ["sensor"], None)
    # A device's own adjustment is part of its device, not a capability of its own (DL-242).
    assert state(AIRQ_LED)[0] == "unclassified"
    assert state(DISABLED)[0] == "disabled"
    assert len({found[e]["device_id"] for e in (AIRQ_T, AIRQ_DEW, AIRQ_CO2, AIRQ_NOISE)}) == 1
    # Home Assistant Voice and Sonos.
    assert state(SATELLITE) == ("commissionable", ["voice_assistant"], None)
    assert state(SONOS) == ("commissionable", ["media"], None)
    assert state(VOICE_SPEAKER) == ("commissionable", ["media"], None)
    assert state(VOICE_SWITCH) == ("excluded_category", [], "config")
    assert state(SONOS_LOUDNESS) == ("excluded_category", [], "config")
    # A button event is not a remote: it is the derived Event capability (DL-242).
    assert state(VOICE_BUTTON) == ("commissionable", ["event"], None)
    # OpenAI: every capability it provides is in the catalog, by provider-independent names
    # (DL-240 clause 1, DL-242).
    assert state(CONVERSATION) == ("commissionable", ["ai_conversation"], None)
    assert state(AI_TASK) == ("commissionable", ["ai_tasks"], None)
    assert state(STT) == ("commissionable", ["speech_to_text"], None)
    assert state(TTS) == ("commissionable", ["text_to_speech"], None)
    # Shopping List and Asset Intelligence, whose sensors are never the household's Assets:
    # those are BehavesWell's own records (DL-322).
    assert state(SHOPPING) == ("commissionable", ["todo"], None)
    assert state(PIANO) == ("commissionable", ["sensor"], None)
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
    assert scope("assets") == {}, "Asset Intelligence's sensors are not Assets"
    assert scope("scenes") == {SCENE: False}  # no Area: Show all, like everything else
    # Speech is a Place capability (DL-242), offered from the Data Closet under Show all.
    assert scope("speech_to_text") == {STT: False}
    assert scope("text_to_speech") == {TTS: False}
    # Never offered to a Room: Person capabilities (AI, lists), settings, diagnostics.
    every = {o["id"] for options in caps.values() for o in options}
    assert not every & {CONVERSATION, AI_TASK, SHOPPING, VOICE_SWITCH, AI_DIAGNOSTIC}
    assert "todo" not in caps and "ai_conversation" not in caps
    den = (await _call(client, {"type": "htbw/places/get", "area_id": home["den"].id}))["result"]
    sensors = {o["id"]: o["in_scope"] for o in den["capabilities"]["sensor"]}
    assert (sensors[PIANO], sensors[LOANED]) == (True, False)
    assert AIRQ_DEW not in {o["id"] for o in den["capabilities"]["temperature"]}


async def test_a_room_is_offered_every_device_it_has(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """DL-242 clause 2: locks, fans, cameras and the rest are Place capabilities, so a
    Room is offered them and can save one, as it can a light."""
    h = Home(hass)
    provider = h.integration("synthetic_devices", "Synthetic devices")
    domains = (
        *("alarm_control_panel", "camera", "fan", "humidifier", "lawn_mower", "lock"),
        *("siren", "switch", "vacuum", "valve", "water_heater"),
    )
    kitchen = home["kitchen"].id
    for domain in domains:
        device = h.device(provider, f"Kitchen {domain}", kitchen)
        h.entity(provider, f"{domain}.kitchen_{domain}", device_id=device, state="off")
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    caps = (await _get(client, kitchen))["capabilities"]
    for domain in domains:
        offered = {o["id"]: o["in_scope"] for o in caps[domain]}
        assert offered[f"{domain}.kitchen_{domain}"] is True, domain
    groups = validate_groups(
        hass,
        [{"name": "Back door", "capability": "lock", "entity_ids": ["lock.kitchen_lock"]}],
        [],
    )
    assert [g.targets for g in groups] == [("lock.kitchen_lock",)]


async def test_resources_carry_device_and_area_names_for_display_only(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """DL-172: each resource shows its native Device and Area, as Home Assistant's own
    pickers do. Display only: eligibility, scope and saved vocabulary are unchanged."""
    client = await hass_ws_client(hass)
    kitchen = await _get(client, home["kitchen"].id)
    co2 = {o["id"]: o for o in kitchen["capabilities"]["carbon_dioxide"]}
    assert (co2[KITCHEN_CO2]["device_name"], co2[KITCHEN_CO2]["area_name"]) == (
        "airQ-Kitchen",
        "Kitchen",
    )
    # The Area is the device's when the entity has none (Core's rule), even out of scope.
    assert (co2[AIRQ_CO2]["device_name"], co2[AIRQ_CO2]["area_name"]) == ("airQ-Den", "Den")
    assert co2[AIRQ_CO2]["in_scope"] is False
    # No device and no Area: both absent, never invented.
    scenes = {o["id"]: o for o in kitchen["capabilities"]["scenes"]}
    assert (scenes[SCENE]["device_name"], scenes[SCENE]["area_name"]) == (None, None)
    # Saved vocabulary members carry the same context.
    assert (await _save(client, home["den"].id, [SPEAKERS]))["success"]
    den = await _get(client, home["den"].id)
    target = den["vocabulary"][0]["targets"][0]
    assert (target["id"], target["device_name"], target["area_name"]) == (
        SONOS,
        "Office Sonos",
        "Den",
    )


ASSISTANT = {"name": "Assistant", "capability": "voice_assistant", "entity_ids": [SATELLITE]}
SPEAKERS = {"name": "Speakers", "capability": "media", "entity_ids": [SONOS]}
DEN_TEMPERATURE = {"name": "Den temperature", "capability": "temperature", "entity_ids": [AIRQ_T]}
DEN_HUMIDITY = {"name": "Den humidity", "capability": "humidity", "entity_ids": [AIRQ_RH]}
KITCHEN_AIR = {"name": "Kitchen air", "capability": "carbon_dioxide", "entity_ids": [KITCHEN_CO2]}


async def _get(client: Any, area_id: str) -> dict[str, Any]:
    return (await _call(client, {"type": "htbw/places/get", "area_id": area_id}))["result"]


async def _save(client: Any, area_id: str, vocabulary: list[dict[str, Any]]) -> dict[str, Any]:
    place = await _get(client, area_id)
    return await _call(
        client,
        {
            "type": "htbw/rooms/update" if place["room"] else "htbw/rooms/create",
            "area_id": area_id,
            "selections": place["current"],
            "vocabulary": vocabulary,
        },
    )


def _summary(place: dict[str, Any]) -> dict[str, Any]:
    """What the two summary cards show: each role's and purpose's resource, or None."""
    roles = {fn: d["selected"] and d["selected"]["id"] for fn, d in place["interaction"].items()}
    purposes = {
        p: d["selected"] and d["selected"]["id"]
        for p, d in place["environment"]["purposes"].items()
    }
    return {**roles, **purposes}


NOTHING = {
    "voice_input": None,
    "spoken_response_output": None,
    "music": None,
    "interface": None,
    "physical_remote": None,
    "temperature": None,
    "humidity": None,
}


async def test_legacy_den_shows_nothing_until_commissioned_and_keeps_its_records(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """DL-171 C, D, I: no legacy display, no adoption, and history kept as stored."""
    entry, den = home["entry"], home["den"]
    stored = _room(entry, den.id)
    client = await hass_ws_client(hass)
    place = await _get(client, den.id)
    # Stored role records and the native Area temperature populate nothing by themselves.
    assert _summary(place) == NOTHING
    assert "adoption" not in place and "dependencies" not in place
    assert all(not d["candidates"] for d in place["interaction"].values())
    assert place["environment"]["purposes"]["temperature"]["native"]["id"] == AIRQ_T
    assert place["commissioning"] == {"vocabulary": 0, "resources": 0, "missing": 0}
    # Reading writes nothing, names nothing, and copies nothing.
    assert _room(entry, den.id) == stored
    assert "vocabulary" not in stored


async def test_recommissioning_acceptance_sequence(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """The Owner's tests A – J (DL-171 §15), from a Place with no vocabulary."""
    entry, den = home["entry"], home["den"]
    client = await hass_ws_client(hass)
    records = _room(entry, den.id)[CONF_ASSIGNMENTS]

    async def summary() -> dict[str, Any]:
        return _summary(await _get(client, den.id))

    # A – D: each commissioned resource appears with no confirmation.
    groups = [ASSISTANT, SPEAKERS, DEN_TEMPERATURE, DEN_HUMIDITY]
    assert (await _save(client, den.id, groups))["success"]
    await hass.async_block_till_done()
    assert await summary() == {
        **NOTHING,
        "voice_input": SATELLITE,
        "spoken_response_output": SONOS,
        "music": SONOS,
        "temperature": AIRQ_T,
        "humidity": AIRQ_RH,
    }
    # E – G: removing a vocabulary removes its contribution, and is never blocked by it.
    for removed, key in ((ASSISTANT, "voice_input"), (SPEAKERS, "spoken_response_output")):
        groups = [g for g in groups if g is not removed]
        response = await _save(client, den.id, groups)
        assert response["success"], response
        await hass.async_block_till_done()
        assert (await summary())[key] is None
    groups = [DEN_HUMIDITY]
    assert (await _save(client, den.id, groups))["success"]
    await hass.async_block_till_done()
    assert await summary() == {**NOTHING, "humidity": AIRQ_RH}
    # The native Area setting and the stored role records are never changed.
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AIRQ_T
    assert _room(entry, den.id)[CONF_ASSIGNMENTS] == records
    # H: recommissioning shows it again immediately.
    assert (await _save(client, den.id, [ASSISTANT, DEN_HUMIDITY]))["success"]
    await hass.async_block_till_done()
    assert (await summary())["voice_input"] == SATELLITE
    # I: two eligible speakers need the household's choice.
    two = {**SPEAKERS, "entity_ids": [SONOS, VOICE_SPEAKER]}
    assert (await _save(client, den.id, [ASSISTANT, two]))["success"]
    await hass.async_block_till_done()
    place = await _get(client, den.id)
    spoken = place["interaction"]["spoken_response_output"]
    assert len(spoken["candidates"]) == 2 and spoken["selected"] is None
    assert place["room"]["functions"]["spoken_response_output"]["choose"] is True
    # J: removing one leaves the other in use, with no confirmation.
    assert (await _save(client, den.id, [ASSISTANT, {**SPEAKERS, "entity_ids": [VOICE_SPEAKER]}]))[
        "success"
    ]
    await hass.async_block_till_done()
    assert (await summary())["spoken_response_output"] == VOICE_SPEAKER


async def test_removed_vocabulary_stays_removed_across_navigation_reload_and_restart(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict[str, Any],
) -> None:
    """DL-171 §9 – §10: the deletion is persisted, not only removed from the card."""
    entry, den, kitchen = home["entry"], home["den"], home["kitchen"]
    client = await hass_ws_client(hass)
    assert (await _save(client, den.id, [ASSISTANT, SPEAKERS, DEN_TEMPERATURE]))["success"]
    kitchen_group = KITCHEN_AIR
    assert (await _save(client, kitchen.id, [kitchen_group]))["success"]
    await hass.async_block_till_done()
    records = _room(entry, den.id)[CONF_ASSIGNMENTS]
    # Remove Vocabulary for every Den group (the clean-slate baseline the Owner sets up).
    response = await _save(client, den.id, [])
    assert response["success"], response
    await hass.async_block_till_done()

    def den_vocabulary() -> list[Any]:
        return _room(entry, den.id).get("vocabulary", [])

    # Navigation: a fresh read.
    place = await _get(client, den.id)
    assert place["vocabulary"] == [] and _summary(place) == NOTHING
    assert place["commissioning"] == {"vocabulary": 0, "resources": 0, "missing": 0}
    assert den_vocabulary() == []
    # Integration reload.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert den_vocabulary() == []
    assert (await _get(client, den.id))["vocabulary"] == []
    # Restart: what BehavesWell writes to htbw.household, which a restart reads.
    stored = stored_household(hass_storage)["places"]
    den_saved = stored[den.id]
    assert den_saved["data"].get("vocabulary", []) == []
    assert den_saved["data"][CONF_ASSIGNMENTS] == records  # historical records kept
    # The other Place's vocabulary, native settings and devices are unchanged.
    kitchen_saved = stored[kitchen.id]
    assert kitchen_saved["data"]["vocabulary"] == [kitchen_group]
    assert ar.async_get(hass).async_get_area(den.id).temperature_entity_id == AIRQ_T
    assert er.async_get(hass).async_get(SATELLITE) is not None


async def test_removing_one_group_keeps_the_others_and_targets_the_right_place(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, den, kitchen = home["entry"], home["den"], home["kitchen"]
    client = await hass_ws_client(hass)
    assert (await _save(client, den.id, [ASSISTANT, SPEAKERS]))["success"]
    kitchen_group = KITCHEN_AIR
    assert (await _save(client, kitchen.id, [kitchen_group]))["success"]
    await hass.async_block_till_done()
    response = await _save(client, den.id, [SPEAKERS])
    assert response["success"], response
    await hass.async_block_till_done()
    assert _room(entry, den.id)["vocabulary"] == [SPEAKERS]
    assert _room(entry, kitchen.id)["vocabulary"] == [kitchen_group]
    assert (await _get(client, den.id))["commissioning"]["vocabulary"] == 1


async def test_vocabulary_deletion_needs_an_administrator(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    entry, den = home["entry"], home["den"]
    admin = await hass_ws_client(hass)
    assert (await _save(admin, den.id, [ASSISTANT]))["success"]
    await hass.async_block_till_done()
    before = _room(entry, den.id)
    user = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _call(
        user,
        {"type": "htbw/rooms/update", "area_id": den.id, "selections": {}, "vocabulary": []},
    )
    assert refused["error"]["code"] == "unauthorized"
    assert _room(entry, den.id) == before
    # A household user still reads the derived, minimized summary.
    place = await _get(user, den.id)
    assert place["room"]["functions"]["voice_input"] == {"count": 1, "missing": 0, "choose": False}
    assert SATELLITE not in str(place)


def _room(entry: MockConfigEntry, area_id: str) -> dict[str, Any]:
    record = place(entry, area_id)
    assert record is not None
    return dict(record.data)
