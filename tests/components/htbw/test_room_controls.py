"""Lights, shades and the like by voice and in Assist (WP-60, WP-62; DL-305).

The devices are synthetic: each keeps the state it is given, as Home Assistant reports it.
Verifies what is asked for, where it happens, who may, and the level a light comes back to.
Synthetic data only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.htbw import light_levels, room_controls
from custom_components.htbw.assist_requests import UNSURE, Asker, Result
from custom_components.htbw.assist_tools import HANDLING, BehavesWellAPI, Handling
from custom_components.htbw.const import STORE_TRUTH
from custom_components.htbw.control_words import ControlAsked, Do, read_control
from custom_components.htbw.light_levels import Look
from custom_components.htbw.websocket import (
    COMMAND_OVERVIEW_GET,
    COMMAND_PLACE_LIGHT_SET,
    COMMAND_PLACES_GET,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
)

from .test_assist import ALEX, House, _call, _ok, _permit, house  # noqa: F401

CEILING, WALL, LAMP, STRIP = "light.ceiling", "light.wall", "light.lamp", "light.strip"
SHADE, FAN, PLUG = "cover.shade", "fan.fan", "switch.plug"
HEAT, DAMP, DOOR = "climate.heat", "humidifier.damp", "cover.garage"
DESK = "light.desk"
ROOMS = {"den": "den", "great room": "great room"}


@pytest.mark.parametrize(
    ("said", "asked"),
    [
        ("Turn off the lights", ControlAsked(Do.OFF, ("lights",))),
        ("Please turn the den lamps on", ControlAsked(Do.ON, ("lamps",), "den")),
        ("Turn off all the lights in the den", ControlAsked(Do.OFF, ("lights",), "den", True)),
        ("Lights off", ControlAsked(Do.OFF, ("lights",))),
        ("Turn the lights and the lamps off", ControlAsked(Do.OFF, ("lights", "lamps"))),
        ("Turn off the lights here please", ControlAsked(Do.OFF, ("lights",))),
        ("Dim the den", ControlAsked(Do.DOWN, (), "den")),
        ("Dim the den to 30%", ControlAsked(Do.SET, (), "den", level=30)),
        ("Turn the lights down to 20 percent", ControlAsked(Do.SET, ("lights",), level=20)),
        ("Make the lamps brighter", ControlAsked(Do.UP, ("lamps",))),
        ("Set the den to warm white", ControlAsked(Do.COLOR, (), "den", color="warm white")),
        ("Set the lamps to blue", ControlAsked(Do.COLOR, ("lamps",), color="blue")),
        ("Open the shades halfway", ControlAsked(Do.SET, ("shades",), level=50)),
        ("Set the lights to full brightness", ControlAsked(Do.SET, ("lights",), level=100)),
        ("Close the shades in the great room", ControlAsked(Do.CLOSE, ("shades",), "great room")),
        ("Stop the shades", ControlAsked(Do.STOP, ("shades",))),
        (
            "Set the den thermostat to 70 degrees",
            ControlAsked(Do.SET, ("thermostat",), "den", level=70),
        ),
        ("Set the den to 50", None),
        ("Turn off the and the lights", None),
        ("What's the weather?", None),
        (
            "Turn off the lights and tell me a joke about it",
            ControlAsked(Do.OFF, ("lights", "tell me a joke about it")),
        ),
    ],
)
def test_what_is_asked_of_devices(said: str, asked: ControlAsked | None) -> None:
    """Whole sentences only; a name nothing has is never acted on."""
    assert read_control(said, ROOMS) == asked


@dataclass
class Devices:
    """A Den's devices, and every action they were asked for."""

    house: House
    did: list[tuple[str, str]] = field(default_factory=list)
    data: dict[str, dict[str, Any]] = field(default_factory=dict)
    broken: set[str] = field(default_factory=set)

    @property
    def hass(self) -> HomeAssistant:
        return self.house.hass

    def set(self, entity_id: str, state: str, context: Context | None = None, **more: Any) -> None:
        held = self.hass.states.get(entity_id)
        attributes = {**(held.attributes if held is not None else {}), **more}
        self.hass.states.async_set(entity_id, state, attributes, context=context)

    def state(self, entity_id: str) -> str:
        found = self.hass.states.get(entity_id)
        assert found is not None
        return found.state

    async def say(self, text: str, who: str | None = "sam") -> str:
        self.did.clear()
        self.data.clear()
        said: str = (await self.house.say(text, who)).text
        await self.hass.async_block_till_done()
        return said

    async def later(self, seconds: float = 121) -> None:
        async_fire_time_changed(self.hass, dt_util.utcnow() + timedelta(seconds=seconds))
        await self.hass.async_block_till_done()

    def resume(self, entity_id: str) -> Look | None:
        return light_levels.resume_look(self.hass, self.house.entry, entity_id)


_STARTS: dict[str, tuple[str, dict[str, Any]]] = {
    CEILING: ("off", {"supported_color_modes": ["brightness"]}),
    WALL: ("off", {"supported_color_modes": ["onoff"]}),
    LAMP: ("off", {"supported_color_modes": ["brightness"]}),
    STRIP: ("off", {"supported_color_modes": ["hs", "color_temp"]}),
    DESK: ("off", {"supported_color_modes": ["brightness"]}),
    SHADE: ("open", {"supported_features": 15, "current_position": 100}),
    FAN: ("off", {"supported_features": 49}),
    PLUG: ("off", {}),
    HEAT: (
        "heat",
        {"supported_features": 385, "temperature": 68, "min_temp": 50, "max_temp": 90},
    ),
    DAMP: ("off", {}),
    DOOR: ("closed", {"supported_features": 3, "device_class": "garage"}),
}
_DEN = [
    ("Lights", "lighting", [CEILING, WALL]),
    ("Lamps", "lighting", [LAMP, STRIP]),
    ("Shades", "covers", [SHADE]),
    ("Fan", "fan", [FAN]),
    ("Coffee", "switch", [PLUG]),
    ("Thermostat", "climate", [HEAT]),
    ("Damp", "humidifier", [DAMP]),
    ("Garage Door", "door_access", [DOOR]),
]


@pytest.fixture
async def devices(house: House) -> Devices:  # noqa: F811
    """Lights and Lamps are two names; the Study has a light of its own on the same floor."""
    hass, made = house.hass, Devices(house)
    registry, areas = er.async_get(hass), ar.async_get(hass)
    floor = fr.async_get(hass).async_create("Synthetic Floor").floor_id
    study = areas.async_create("Study", floor_id=floor).id
    areas.async_update(house.den, floor_id=floor)
    for entity_id, (state, attributes) in _STARTS.items():
        domain, name = entity_id.split(".")
        registry.async_get_or_create(
            domain,
            "synthetic",
            name,
            suggested_object_id=name,
            original_device_class=attributes.get("device_class"),
        )
        registry.async_update_entity(entity_id, area_id=study if entity_id == DESK else house.den)
        made.set(entity_id, state, friendly_name=f"Synthetic {name}", **attributes)

    async def _act(call: ServiceCall) -> None:
        entity_id = call.data["entity_id"]
        entity_id = entity_id[0] if isinstance(entity_id, list) else entity_id
        made.did.append((entity_id, call.service))
        if entity_id in made.broken:
            raise HomeAssistantError("no")
        made.data[entity_id] = {k: v for k, v in call.data.items() if k != "entity_id"}
        if call.domain != "light":
            return
        more: dict[str, Any] = {"brightness": None}
        if on := call.service == "turn_on":
            held = hass.states.get(entity_id)
            assert held is not None
            level = call.data.get("brightness_pct")
            before = held.attributes.get("brightness") or 255
            more["brightness"] = round(level * 255 / 100) if level else before
            if "hs_color" in call.data:
                more |= {"color_mode": "hs", "hs_color": tuple(call.data["hs_color"])}
            if "color_temp_kelvin" in call.data:
                more |= {
                    "color_mode": "color_temp",
                    "color_temp_kelvin": call.data["color_temp_kelvin"],
                }
        made.set(entity_id, "on" if on else "off", call.context, **more)

    for domain, services in {
        "light": ("turn_on", "turn_off"),
        "switch": ("turn_on", "turn_off"),
        "fan": ("turn_on", "turn_off", "set_percentage", "increase_speed", "decrease_speed"),
        "cover": ("open_cover", "close_cover", "stop_cover", "set_cover_position"),
        "climate": ("turn_on", "turn_off", "set_temperature"),
        "humidifier": ("turn_on", "turn_off", "set_humidity"),
    }.items():
        for service in services:
            hass.services.async_register(domain, service, _act)
    await _ok(house.sam, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    for capability in dict.fromkeys(c for _, c, _ in _DEN):
        await _permit(
            house.sam,
            capability,
            ["household"],
            ["household"],
            placements={capability: "place"},
        )
    await _ok(
        house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": house.den,
            "vocabulary": [{"name": n, "capability": c, "entity_ids": ids} for n, c, ids in _DEN],
        },
    )
    await _ok(
        house.sam,
        {
            "type": "htbw/rooms/create",
            "area_id": study,
            "vocabulary": [{"name": "Lights", "capability": "lighting", "entity_ids": [DESK]}],
        },
    )
    await hass.async_block_till_done()
    return made


# What is asked for -------------------------------------------------------------------------------


async def test_lights_and_lamps_are_what_the_household_named(devices: Devices) -> None:
    """One name is only its own devices; "all the lights" is every light."""
    assert await devices.say("Turn on the den lights") == "Turned on the lights in the Den."
    assert {e for e, _ in devices.did} == {CEILING, WALL}
    assert await devices.say("Turn on the lamps in the den") == "Turned on the lamps in the Den."
    assert {e for e, _ in devices.did} == {LAMP, STRIP}
    assert await devices.say("Turn on the den lamps") == "That's how it is already."
    assert not devices.did
    said = await devices.say("Turn off all the lights in the den")
    assert said == "Turned off all the lights in the Den."
    assert {e for e, _ in devices.did} == {CEILING, WALL, LAMP, STRIP}


async def test_a_light_by_its_own_name_and_one_only_one_room_has(devices: Devices) -> None:
    """Without a Room, only a name that a single Place has is enough."""
    assert await devices.say("Turn on the synthetic strip") == (
        "Turned on the synthetic strip in the Den."
    )
    assert await devices.say("Turn on the coffee") == "Turned on the coffee in the Den."
    assert await devices.say("Turn on the lights") == "Which room do you mean?"
    assert await devices.say("Turn on the fans in the study") == (
        "Nothing called fans is set up in the Study."
    )
    assert "one room at a time" in await devices.say("Turn off all the lights in the house")
    assert not devices.did


async def test_levels_steps_and_colors(devices: Devices) -> None:
    """Dimmer and brighter go by a step; what a light can't do is said."""
    await devices.say("Set the den lamps to 50 percent")
    assert devices.data[LAMP] == {"brightness_pct": 50}
    await devices.say("Dim the den lamps")
    assert devices.data[LAMP] == {"brightness_pct": 30}
    await devices.say("Brighten the den lamps")
    assert devices.data[LAMP] == {"brightness_pct": 50}
    said = await devices.say("Set the den lamps to blue")
    assert said == "Set the lamps in the Den to blue. 1 of them can't do that."
    assert devices.data == {STRIP: {"hs_color": [240, 100]}}
    await devices.say("Set the den lamps to warm white")
    assert devices.data == {STRIP: {"color_temp_kelvin": 2700}}
    assert await devices.say("Set the synthetic wall to 40%") == (
        "The synthetic wall in the Den can't do that."
    )
    await devices.say("Set the den lamps to 0")
    assert set(devices.did) == {(LAMP, "turn_off"), (STRIP, "turn_off")}
    await devices.say("Dim the den lamps")
    assert not devices.did


@pytest.mark.parametrize(
    ("said", "entity_id", "service", "data"),
    [
        ("Close the den shades", SHADE, "close_cover", {}),
        ("Lower the den shades", SHADE, "close_cover", {}),
        ("Stop the den blinds", SHADE, "stop_cover", {}),
        ("Set the den shades to 40%", SHADE, "set_cover_position", {"position": 40}),
        ("Open the den shades", SHADE, None, {}),
        ("Turn on the den fan", FAN, "turn_on", {}),
        ("Set the den fan to 60%", FAN, "set_percentage", {"percentage": 60}),
        ("Turn up the den fan", FAN, "increase_speed", {}),
        ("Turn down the den fan", FAN, None, {}),
        ("Turn off the den thermostat", HEAT, "turn_off", {}),
        ("Set the den thermostat to 70", HEAT, "set_temperature", {"temperature": 70}),
        ("Make the den thermostat warmer", HEAT, "set_temperature", {"temperature": 69}),
        ("Turn on the den damp", DAMP, "turn_on", {}),
        ("Set the den humidifier to 45", DAMP, "set_humidity", {"humidity": 45}),
    ],
)
async def test_each_kind_of_device(
    devices: Devices, said: str, entity_id: str, service: str | None, data: dict[str, Any]
) -> None:
    """Each by Home Assistant's own action, and none when it is that way already."""
    await devices.say(said)
    assert devices.did == ([(entity_id, service)] if service else [])
    assert devices.data.get(entity_id, {}) == data


async def test_what_a_device_cannot_do_is_said(devices: Devices) -> None:
    """Out of its range, or not something it has."""
    for said in ("Set the den thermostat to 99", "Turn on the den shades", "Dim the den coffee"):
        assert "can't do that" in await devices.say(said)
        assert not devices.did
    devices.set(SHADE, "closed", current_position=0)
    assert await devices.say("Raise the den shades") == "Opened the shades in the Den."


async def test_a_garage_door_is_never_opened_or_passed_on(devices: Devices) -> None:
    """Nothing that protects the home is operated from here (DL-305)."""
    for said in (
        "Open the den garage door",
        "Open the garage",
        "Turn off the alarm",
        "Unlock the front door",
        "Disarm the house",
    ):
        answer = await devices.say(said)
        assert answer == "I can't do that yet. Please use its own control.", said
    assert not devices.did and not devices.house.asked


# Who may -----------------------------------------------------------------------------------------


async def test_only_whoever_may_control_it(devices: Devices, monkeypatch: Any) -> None:
    """Guest may not; somebody not surely known is told; a second approval is not skipped."""
    assert "You can't control" in await devices.say("Turn on the den lights", None)
    hass, entry, den = devices.hass, devices.house.entry, devices.house.den
    monkeypatch.setattr(room_controls, "allowed", lambda *a, **k: a[2].band is None)
    unsure = Asker(ALEX, voice=True, area_id=den, band="low")
    reply = await room_controls.async_control_by_words(hass, entry, unsure, "Turn on the lights")
    assert (reply.result, reply.text) == (Result.REFUSED, UNSURE)
    monkeypatch.undo()
    monkeypatch.setattr(room_controls, "required_level", lambda *a, **k: "high+approval")
    assert "second approval" in await devices.say("Turn on the den lights")
    monkeypatch.setattr(
        room_controls,
        "required_level",
        lambda *a, **k: (
            "none" if k["resource"] != er.async_get(hass).async_get(WALL).id else "none+approval"  # type: ignore[union-attr]
        ),
    )
    said = await devices.say("Turn on the den lights")
    assert said.startswith("Turned on the lights in the Den. 1 of them needs a second approval")
    assert devices.did == [(CEILING, "turn_on")]


async def test_what_fails_is_said(devices: Devices) -> None:
    """One device that doesn't answer never hides that the other did."""
    devices.broken = {LAMP}
    said = await devices.say("Turn on the den lamps")
    assert said == "Turned on the lamps in the Den. I couldn't reach 1 of them."
    devices.set(WALL, "unavailable")
    devices.broken = {CEILING}
    assert await devices.say("Turn on the den lights") == "I couldn't reach 2 of them."
    devices.hass.states.async_remove(FAN)
    assert "can't be found" in await devices.say("Turn on the den fan")


async def test_settings_that_cannot_be_read_do_nothing(devices: Devices, monkeypatch: Any) -> None:
    """Fail closed."""
    monkeypatch.setattr(room_controls, "trust_content", lambda _: None)
    assert "can't read its settings" in await devices.say("Turn on the den lights")
    assert not devices.did
    assert room_controls.offered(devices.house.entry)

    def _broken(*_: Any) -> Any:
        raise KeyError("synthetic")

    monkeypatch.setattr(room_controls, "load_holder", _broken)
    assert not room_controls.offered(devices.house.entry)


async def test_what_is_not_a_level_or_a_device_is_left_to_others(devices: Devices) -> None:
    """Nothing is guessed: another assistant, or nobody, gets it."""
    for said in ("Set the den lamps to 300", "Turn on the den jukebox", "Turn on the jukebox"):
        assert await devices.say(said) == "I don't know how to do that yet."
    assert not devices.did


# A Merged Place ----------------------------------------------------------------------------------


async def test_a_room_of_a_merged_place_is_that_room_alone(devices: Devices) -> None:
    """Its own name, or nobody naming a Room in it, is every Room of it."""
    study = ar.async_get(devices.hass).async_get_area_by_name("Study")
    assert study is not None
    den = devices.house.den
    made = await _ok(
        devices.house.sam,
        {"type": "htbw/merged_places/create", "area_ids": [den, study.id], "name": "Great Room"},
    )
    assert await devices.say("Turn on the study lights") == "Turned on the lights in the Study."
    assert devices.did == [(DESK, "turn_on")]
    await devices.say("Turn on the den lights")
    assert {e for e, _ in devices.did} == {CEILING, WALL}
    said = await devices.say("Turn off the great room lights")
    assert said == "Turned off the lights in the Great Room."
    assert {e for e, _ in devices.did} == {CEILING, WALL, DESK}
    asker = Asker(ALEX, area_id=study.id)
    devices.did.clear()
    await room_controls.async_control_by_words(
        devices.hass, devices.house.entry, asker, "Turn on the lights"
    )
    assert {e for e, _ in devices.did} == {CEILING, WALL, DESK}
    # Something added to the Merged Place itself belongs to the Area it is in.
    extra = "light.extra"
    er.async_get(devices.hass).async_get_or_create(
        "light", "synthetic", "extra", suggested_object_id="extra"
    )
    er.async_get(devices.hass).async_update_entity(extra, area_id=study.id)
    devices.set(extra, "off", supported_color_modes=["onoff"])
    await _ok(
        devices.house.sam,
        {
            "type": "htbw/merged_places/update",
            "merged_id": made["merged_id"],
            "vocabulary": [
                {
                    "name": "Lights",
                    "capability": "lighting",
                    "entity_ids": [CEILING, WALL, DESK, extra],
                },
                {"name": "Lamps", "capability": "lighting", "entity_ids": [LAMP, STRIP]},
            ],
        },
    )
    await devices.say("Turn off the study lights")
    await devices.say("Turn on the study lights")
    assert {e for e, _ in devices.did} == {DESK, extra}


# The level a light comes back to -----------------------------------------------------------------


async def test_a_light_comes_back_to_its_own_level_and_color(devices: Devices) -> None:
    """Each light its own, once it has held for the household's time."""
    await devices.say("Set the den lamps to 40%")
    await devices.say("Set the den lamps to blue")
    assert devices.resume(LAMP) is None
    await devices.later()
    assert devices.resume(LAMP) == Look(40)
    assert devices.resume(STRIP) == Look(40, hs=(240, 100))
    await devices.say("Turn off the den lamps")
    await devices.say("Turn on the den lamps")
    assert devices.data == {
        LAMP: {"brightness_pct": 40},
        STRIP: {"brightness_pct": 40, "hs_color": [240, 100]},
    }
    await devices.say("Turn off the den lamps")
    await devices.say("Set the den lamps to 70%")
    assert devices.data[STRIP] == {"brightness_pct": 70, "hs_color": [240, 100]}
    await devices.say("Turn off the den lamps")
    await devices.say("Set the den lamps to white")
    assert devices.data[STRIP] == {"color_temp_kelvin": 4000, "brightness_pct": 40}
    await devices.later()
    assert devices.resume(STRIP) == Look(40, kelvin=4000)
    await devices.say("Turn off the den lamps")
    await devices.say("Brighten the den lamps")
    assert devices.data[STRIP] == {"brightness_pct": 40, "color_temp_kelvin": 4000}


async def test_what_somebody_sets_is_learned_and_what_passes_is_not(devices: Devices) -> None:
    """Not from being switched on, an automation, a short change, or a light nobody set up."""
    user = Context(user_id=devices.house.users["alex"].id)
    devices.set(LAMP, "on", user, brightness=255)
    await devices.later()
    assert devices.resume(LAMP) is None, "only switched on"
    devices.set(LAMP, "on", user, brightness=102)
    devices.set(LAMP, "off", user, brightness=None)
    await devices.later()
    assert devices.resume(LAMP) is None, "it did not hold"
    devices.set(LAMP, "on", user, brightness=255)
    devices.set(LAMP, "on", user, brightness=102)
    await devices.later()
    assert devices.resume(LAMP) == Look(40)
    run = Context()
    devices.hass.bus.async_fire("automation_triggered", {}, context=run)
    devices.set(LAMP, "on", run, brightness=26)
    await devices.later()
    assert devices.resume(LAMP) == Look(40), "an automation set it"
    devices.set("light.other", "on", user, brightness=255)
    devices.set("light.other", "on", user, brightness=26)
    await devices.later()
    assert devices.resume("light.other") is None
    section = devices.house.entry.runtime_data.stores.stores[STORE_TRUTH].document["content"][
        "light_levels"
    ]
    (held,) = section.values()
    (event,) = held["history"]
    assert (event["user"], event["was"], event["now"]) == (
        user.user_id,
        None,
        {"level": 40, "color": None},
    )


async def test_nothing_is_learned_while_it_is_off_or_cannot_be_read(devices: Devices) -> None:
    """BW-REQ-2615's switch covers lights too, and what can't be read is never written over."""
    save = {"type": "htbw/settings/roles/save"}
    await _ok(
        devices.house.sam,
        {**save, "learning": {"lighting": {"on": False, "minutes": 2}}},
    )
    await devices.say("Set the den lamps to 40%")
    await devices.later()
    assert devices.resume(LAMP) is None
    await _ok(
        devices.house.sam,
        {**save, "learning": {"lighting": {"on": True, "minutes": 1}}},
    )
    key = light_levels.light_key(devices.hass, LAMP)
    stores = devices.house.entry.runtime_data.stores
    for broken in (
        {"level": 400, "color": None, "history": []},
        {"level": 40, "color": {"hs": [400, 1]}, "history": []},
        {"level": 40},
    ):
        await stores.async_commit(
            STORE_TRUTH, lambda c, b=broken: c.__setitem__("light_levels", {key: b})
        )
        assert devices.resume(LAMP) is None
        await devices.say("Set the den lamps to 30%")
        await devices.say("Set the den lamps to 60%")
        await devices.later()
        section = stores.stores[STORE_TRUTH].document["content"]["light_levels"]
        assert section[key] == broken


async def test_whoever_may_control_a_light_changes_its_level_and_color(devices: Devices) -> None:
    """Shown for each light that has a level, changed in place, and kept as who did it."""
    alex, den = devices.house.alex, devices.house.den
    place = {"type": COMMAND_PLACES_GET, "area_id": den}
    view = (await _ok(alex, place))["lights"]
    assert (view["available"], view["can_control"]) == (True, True)
    lights = {light["name"]: light for light in view["lights"]}
    # The one that only turns on and off has nothing to come back to.
    assert set(lights) == {"Synthetic ceiling", "Synthetic lamp", "Synthetic strip"}
    strip = lights["Synthetic strip"]
    assert {k: v for k, v in strip.items() if k != "id"} == {
        "name": "Synthetic strip",
        "group": "Lamps",
        "colors": True,
        "level": None,
        "color": None,
    }
    change = {"type": COMMAND_PLACE_LIGHT_SET, "area_id": den, "light": strip["id"]}
    await _ok(alex, {**change, "level": 35})
    changed = await _ok(alex, {**change, "hs": [120, 80]})
    assert next(x for x in changed["lights"] if x["id"] == strip["id"]) == {
        **strip,
        "level": 35,
        "color": {"hs": [120.0, 80.0]},
    }
    await _ok(alex, {**change, "level": 35})
    await devices.say("Turn on the synthetic strip in the den")
    assert devices.data[STRIP] == {"brightness_pct": 35, "hs_color": [120.0, 80.0]}
    lamp = {**change, "light": lights["Synthetic lamp"]["id"]}
    for wrong, code in (
        ({**change, "level": 0}, "invalid_level"),
        (change, "invalid_level"),
        ({**change, "level": 5, "hs": [1, 1]}, "invalid_level"),
        ({**change, "hs": [1]}, "invalid_level"),
        ({**change, "hs": [400, 1]}, "invalid_level"),
        ({**lamp, "hs": [1, 1]}, "invalid_level"),
        ({**change, "light": "another", "level": 5}, "no_light"),
    ):
        assert (await _call(alex, wrong))["error"]["code"] == code
    await devices.say("Set the synthetic lamp in the den to 20%")
    await devices.later()
    activity = (await _ok(alex, {"type": COMMAND_OVERVIEW_GET, "subject": f"place:{den}"}))[
        "activity"
    ]
    found = [
        (i["name"], i["basis"], [(c["field"], c["before"], c["after"]) for c in i["changes"]])
        for i in activity["items"]
        if i["kind"] == "light"
    ]
    assert sorted(found, key=str) == [
        ("Synthetic lamp", "light_held", [("light_level", None, 20)]),
        ("Synthetic strip", None, [("light_color", None, "hs 120 80")]),
        ("Synthetic strip", None, [("light_level", None, 35)]),
    ]
    # Somebody who may only view sees them, and somebody who may not sees nothing.
    await _permit(devices.house.sam, "lighting", ["household"], [])
    view = (await _ok(alex, place))["lights"]
    assert view["can_control"] is False
    assert (await _call(alex, {**change, "level": 5}))["error"]["code"] == "not_authorized"
    await _permit(devices.house.sam, "lighting", [], [])
    assert (await _ok(alex, place))["lights"] is None


async def test_a_level_that_cannot_be_kept_is_said(devices: Devices, monkeypatch: Any) -> None:
    """Nothing is claimed to be saved that wasn't."""
    alex, den = devices.house.alex, devices.house.den
    lights = (await _ok(alex, {"type": COMMAND_PLACES_GET, "area_id": den}))["lights"]["lights"]
    change = {
        "type": COMMAND_PLACE_LIGHT_SET,
        "area_id": den,
        "light": lights[0]["id"],
        "level": 5,
    }
    stores = devices.house.entry.runtime_data.stores
    key = lights[0]["id"]
    await stores.async_commit(STORE_TRUTH, lambda c: c.__setitem__("light_levels", {key: 3}))
    assert (await _call(alex, change))["error"]["code"] == "levels_unavailable"
    await stores.async_commit(STORE_TRUTH, lambda c: c.pop("light_levels"))

    async def _unverified(*_: Any) -> Any:
        return type("Result", (), {"verified": False})()

    monkeypatch.setattr(stores, "async_commit", _unverified, raising=False)
    assert (await _call(alex, change))["error"]["code"] == "not_saved"
    monkeypatch.undo()
    monkeypatch.setattr(light_levels, "trust_content", lambda _: None)
    assert light_levels.place_lights(devices.hass, devices.house.entry, den) == []


def test_how_alike_two_levels_look() -> None:
    """A light may report a level, or a color, a little beside the one it was given."""
    assert Look(40).near(Look(41)) and not Look(40).near(Look(45))
    assert Look(40, hs=(359, 100)).near(Look(40, hs=(1, 100)))
    assert not Look(40, hs=(0, 100)).near(Look(40))
    assert not Look(40, kelvin=2700).near(Look(40, kelvin=4000))


# The home's AI source ----------------------------------------------------------------------------


async def test_the_ai_source_asks_for_the_same(devices: Devices) -> None:
    """One permission check and one result, whoever understood the words."""
    handling = Handling(devices.house.entry, Asker(ALEX, devices.house.users["alex"]))
    token = HANDLING.set(handling)
    try:
        api = BehavesWellAPI(hass=devices.hass, id="synthetic", name="Synthetic")
        instance = await api.async_get_api_instance(None)  # type: ignore[arg-type]
        tool: Any = next(t for t in instance.tools if t.name == "htbw__control_devices")
    finally:
        HANDLING.reset(token)

    async def _ask(**args: Any) -> str:
        reply = await tool._async_reply(devices.hass, args)
        text: str = reply.text
        return text

    assert await _ask(action="on", what=["the Lamps"], room="Den") == (
        "Turned on the lamps in the Den."
    )
    assert await _ask(action="set", what=["lamps"], room="the den", level=20) == (
        "Set the lamps in the Den to 20%."
    )
    assert await _ask(action="color", what=["synthetic strip"], room="den", color="red") == (
        "Set the synthetic strip in the Den to red."
    )
    assert await _ask(action="off", what=["lights"], room="den", all=True) == (
        "Turned off all the lights in the Den."
    )
    assert await _ask(action="on", what=["lamps"], room="Attic") == "There's no room called Attic."
    assert await _ask(action="on", what=[" "]) == "What should it be?"
    assert await _ask(action="set", what=["lamps"]) == "What level should it be?"
    assert await _ask(action="color", what=["lamps"]) == "Which color should it be?"
