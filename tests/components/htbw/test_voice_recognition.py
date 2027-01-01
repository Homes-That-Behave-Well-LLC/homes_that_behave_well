"""Whose voice request it is, from the devices people allowed (WP-23, WP-24; DL-289).

One Person's devices in the voice assistant's Place make it theirs, never above Moderate;
anything unclear is Guest's. Synthetic data only.
"""

# The fixtures are imported by name and used as arguments.
# ruff: noqa: F811

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr

from custom_components.htbw import room_presence
from custom_components.htbw.policy_evaluation import IdentityState
from custom_components.htbw.room_presence import recognized_in
from custom_components.htbw.websocket import (
    COMMAND_OPERATIONAL_TRUST_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_TRACKERS_SAVE,
)

from .access_review import confirming
from .test_assist import (  # noqa: F401
    ALEX,
    SAM,
    House,
    _call,
    _choose,
    _expose,
    _ok,
    house,  # noqa: F401
    listed,
)
from .test_assist import house as with_house  # noqa: F401
from .test_assist_services import Actions, served  # noqa: F401
from .test_tracker_evidence import (
    AREA_SENSOR,
    PHONE,
    WATCH,
    _device,
    _on_person,
    _register,
    _tracked,
)
from .test_tracker_evidence import _choose as _allow

UNSURE = "I'm not sure enough that it's you asking. Please ask in the app, where you're signed in."
BAG, BAG_ROOM = "device_tracker.synthetic_bag", "sensor.synthetic_bag_area"


def _move(house: House, sensor: str, name: str) -> None:
    area = ar.async_get(house.hass).async_get_or_create(name)
    house.hass.states.async_set(sensor, name, {"area_id": area.id})


def _second(house: House, person_id: str, *others: str) -> None:
    """A bag's tracker, with a room sensor of its own, on this Person."""
    known = {("synthetic_ble", "bag")}
    _register(house.hass, BAG, _device(house.hass, "synthetic_ble", identifiers=known))
    _register(house.hass, BAG_ROOM, _device(house.hass, "synthetic_finder", identifiers=known))
    _on_person(house.hass, person_id, *others, BAG)


@pytest.fixture
async def heard(house: House) -> House:
    """A voice assistant in the Den, and Sam's watch there, which Sam allowed."""
    _tracked(house.hass, SAM)
    _move(house, AREA_SENSOR, "Den")
    assert (await _allow(house.sam, "high", SAM))["success"]
    named = {"entity_id": WATCH, "name": "Watch"}
    await _ok(house.sam, {"type": COMMAND_TRACKERS_SAVE, "person_id": SAM, "changes": [named]})
    device = _device(house.hass, "synthetic_voice", identifiers={("voice", "den")})
    dr.async_get(house.hass).async_update_device(device, area_id=house.den)
    house.room = device
    return house


async def _level(house: House, subject: str, key: str, level: str) -> None:
    await _ok(
        house.sam,
        {
            "type": COMMAND_OPERATIONAL_TRUST_SAVE,
            "subject": subject,
            "changes": {key: {"view": level}},
        },
    )


async def test_the_one_person_there_is_asking(heard: House) -> None:
    """Their role, and their own devices; never surer than Moderate."""
    who = recognized_in(heard.hass, heard.entry, heard.den)
    assert (who.state, who.person_id, who.band) == (IdentityState.KNOWN, SAM, "moderate")
    assert "71.5" in (await heard.say("What's the temperature?", None)).text
    assert (await heard.say("Where is my watch?", None)).text == "Your Watch is in the Den."
    probably = "You're probably Sam, going by your devices in this room."
    assert (await heard.say("Who am I?", None)).text == probably
    # Elsewhere, or with no Area, nobody is.
    assert recognized_in(heard.hass, heard.entry, None).person_id is None
    _move(heard, AREA_SENSOR, "Office")
    assert recognized_in(heard.hass, heard.entry, heard.den).person_id is None
    assert "can't tell you" in (await heard.say("What's the temperature?", None)).text


async def test_only_an_allowed_device_counts(heard: House) -> None:
    """Turned off by its Person, it says nothing about who asks."""
    assert (await _allow(heard.sam, None, SAM))["success"]
    assert recognized_in(heard.hass, heard.entry, heard.den).person_id is None
    assert "need to know who you are" in (await heard.say("Where is my watch?", None)).text


async def test_two_people_there_is_nobody(heard: House) -> None:
    """Two who may be asking: neither is picked."""
    _second(heard, ALEX)
    _move(heard, BAG_ROOM, "Den")
    assert (await _allow(heard.alex, "very_high", ALEX, BAG))["success"]
    who = recognized_in(heard.hass, heard.entry, heard.den)
    assert (who.state, who.person_id) == (IdentityState.AMBIGUOUS, None)
    assert (await heard.say("Who am I?", None)).text == "I can't tell who's asking."
    assert "can't tell you" in (await heard.say("What's the temperature?", None)).text


async def test_the_more_reliable_device_tells(heard: House) -> None:
    """DL-296: one elsewhere counts as much as its Person relies on it."""
    _second(heard, SAM, WATCH, PHONE)
    _move(heard, BAG_ROOM, "Office")
    assert (await _allow(heard.sam, "low", SAM, BAG))["success"]
    for bag, told in (
        ("low", (SAM, "moderate")),
        ("high", (SAM, "low")),
        ("very_high", (None, None)),
    ):
        assert (await _allow(heard.sam, bag, SAM, BAG))["success"]
        who = recognized_in(heard.hass, heard.entry, heard.den)
        assert (who.person_id, who.band) == told, bag
    _move(heard, BAG_ROOM, "Den")
    who = recognized_in(heard.hass, heard.entry, heard.den)
    assert (who.person_id, who.band) == (SAM, "moderate"), "two devices, and still Moderate"


async def test_less_sure_than_needed_says_so(heard: House) -> None:
    """The role permits it and the evidence is short: that is what is said."""
    assert (await _allow(heard.sam, "low", SAM))["success"]
    assert (await heard.say("Where is my watch?", None)).text == UNSURE
    on = {
        "type": COMMAND_SETTINGS_ROLES_SAVE,
        "confirms": {"temperature": {"view": True}},
    }
    assert (await confirming(_call, heard.sam, on))["success"]
    assert (await heard.say("What's the temperature?", None)).text == UNSURE
    assert "71.5" in (await heard.say("What's the temperature?")).text, "signed in is known"


async def test_a_persons_own_calendar_by_its_level(
    served: tuple[House, Actions],
) -> None:
    """Moderate is answered to the one Person there; High is not."""
    house, actions = served
    _tracked(house.hass, SAM)
    _move(house, AREA_SENSOR, "Den")
    assert (await _allow(house.sam, "high", SAM))["success"]
    device = _device(house.hass, "synthetic_voice", identifiers={("voice", "den")})
    dr.async_get(house.hass).async_update_device(device, area_id=house.den)
    house.room = device
    actions.events["calendar.sam"] = [
        {"start": "2026-12-30", "end": "2026-12-31", "summary": "Synthetic plan"}
    ]
    assert "Synthetic plan" in (await house.say("What's on my calendar?", None)).text
    await _level(house, f"person:{SAM}", "calendar|My Calendar", "high")
    assert (await house.say("What's on my calendar?", None)).text == UNSURE
    assert "Synthetic plan" in (await house.say("What's on my calendar?")).text


async def test_the_fallback_gets_only_what_guests_would(
    heard: House,
    listed: list[Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Recognized by devices, Sam may see the temperature; the fallback is still Guest's."""
    _expose(monkeypatch, "sensor.den_temperature")
    assert (await _choose(heard, "local"))["success"]
    assert "Synthetic answer" in (await heard.say("Dim the lamps")).text
    heard.asked.clear()
    await heard.say("Dim the lamps", None)
    assert not heard.asked


async def test_unreadable_records_recognize_nobody(
    heard: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What can't be read is no evidence."""

    def _broken(*_: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(room_presence, "_readings", _broken)
    assert recognized_in(heard.hass, heard.entry, heard.den).person_id is None
    assert "can't tell you" in (await heard.say("What's the temperature?", None)).text
