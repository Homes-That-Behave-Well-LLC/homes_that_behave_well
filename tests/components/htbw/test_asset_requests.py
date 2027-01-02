"""What the home says about an Asset when it is asked (DL-322; WP-50, WP-60).

Verifies BW-REQ-2688 and BW-REQ-2690. Synthetic data only.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from custom_components.htbw.asset_requests import about_asset, where_asset
from custom_components.htbw.assist_requests import Asker, Result
from custom_components.htbw.const import DOMAIN
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_SAVE,
    COMMAND_OVERVIEW_GET,
    COMMAND_ROOMS_UPDATE,
)

from .test_assist import House, _ok, _permit, _tool, ai, house  # noqa: F401
from .test_security_levels import _confirm

NAME = "Synthetic Grand Piano"
FOR_GUEST, FOR_US = "A piano from long ago.", "A synthetic gift to the family."


async def _asset(home: House, name: str = NAME, **changes: Any) -> str:
    saved = await _ok(
        home.sam,
        {"type": COMMAND_ASSETS_SAVE, "asset_id": None, "changes": {"name": name, **changes}},
    )
    device = dr.async_get(home.hass).async_get_device_by_identifier(
        (DOMAIN, saved["asset_id"]), home.entry.entry_id
    )
    assert device is not None
    return device.id


async def _call_them(home: House, name: str, *devices: str, **more: Any) -> None:
    await _ok(
        home.sam,
        {
            "type": COMMAND_ROOMS_UPDATE,
            "area_id": home.den,
            "selections": {},
            "vocabulary": [
                {"name": name, "capability": "assets", "device_ids": list(devices), **more}
            ],
        },
    )


async def test_it_is_described_for_whoever_asks(house: House) -> None:  # noqa: F811
    """A role's own description, Guest's for the others, and nothing else of the record."""
    await _permit(house.sam, "assets", ["household"], [])
    await _asset(
        house,
        area_id=house.den,
        details={"serial_number": "SYN-123", "maker": "A Maker"},
        descriptions={"guest": FOR_GUEST, "household": FOR_US},
    )
    for said in (
        "Tell me about the synthetic grand piano",
        "What can you tell me about our Synthetic Grand Piano?",
        "Describe the synthetic grand piano in the den please",
    ):
        assert (await house.say(said, "alex")).text == FOR_US
    assert (await house.say("Where is the synthetic grand piano?", "alex")).text == (
        f"{NAME} belongs in the Den."
    )
    for said in ("Tell me about", "Where is"):
        answer = (await house.say(f"{said} the synthetic grand piano", "tablet")).text
        assert answer == "I can't tell you about that."
    # Somebody recognized only a little is told to ask where they are signed in.
    unsure = Asker("synthetic_alex", voice=True, band="low")
    assert "not sure enough" in about_asset(house.hass, house.entry, unsure, NAME).text
    await _permit(house.sam, "assets", ["household", "guest"], [])
    # A Guest's role isn't enough while viewing confirms who asks.
    guest = about_asset(house.hass, house.entry, Asker(), NAME)
    assert guest.result is Result.REFUSED and guest.identify
    assert (await _confirm(house.sam, "assets", view=False))["success"]
    guest = about_asset(house.hass, house.entry, Asker(), NAME)
    assert guest.text == FOR_GUEST


async def test_it_answers_to_what_the_rooms_call_it(house: House) -> None:  # noqa: F811
    await _permit(house.sam, "assets", ["household"], [])
    blue = await _asset(house, "Blue Synthetic", area_id=house.den)
    red = await _asset(house, "Red Synthetic", area_id=house.den)
    await _call_them(house, "Painting", blue, red, also_called=["Art"])
    for name in ("art", "paintings"):
        assert (await house.say(f"Tell me about the {name}", "alex")).text == (
            "There's Blue Synthetic and Red Synthetic. Ask about one of them by its name."
        )
    assert (await house.say("What art is in the den?", "alex")).text == (
        "In the Den, Painting: Blue Synthetic and Red Synthetic."
    )
    assert (await house.say("How many paintings are in the den?", "alex")).text == (
        "There are 2 in the Den: Blue Synthetic, Red Synthetic."
    )
    assert (await house.say("Tell me about the blue synthetic", "alex")).text == (
        "Nothing is written about Blue Synthetic yet, but it belongs in the Den."
    )
    assert (await house.say("Where is the art?", "alex")).text == (
        "Blue Synthetic belongs in the Den. Red Synthetic belongs in the Den."
    )
    # The Room's Overview can open its page.
    seen = await _ok(house.sam, {"type": COMMAND_OVERVIEW_GET, "subject": f"place:{house.den}"})
    assert str(seen).count("'asset_id': 'asset~") == 2


async def test_one_in_the_room_comes_first_and_an_unknown_one_is_left_to_others(
    house: House,  # noqa: F811
) -> None:
    await _permit(house.sam, "assets", ["household"], [])
    for number in range(14):
        await _asset(house, f"Synthetic {number:02} clock")
    here = await _asset(house, "Den clock", area_id=house.den, descriptions={"guest": "Ours."})
    assert here
    alex = Asker("synthetic_alex")
    everywhere = about_asset(house.hass, house.entry, alex, "the clock", part=True)
    assert everywhere.text.startswith("There's Den clock, Synthetic 00 clock")
    assert "and 3 more" in everywhere.text
    for asker, what in (
        (Asker("synthetic_alex", area_id=house.den), "the clock"),
        (alex, "the clock in the den"),
    ):
        assert about_asset(house.hass, house.entry, asker, what, part=True).text == "Ours."
    for what in ("the", "a submarine", "the clock in the office"):
        found = about_asset(house.hass, house.entry, alex, what, part=True)
        assert found.result is Result.UNKNOWN
    assert where_asset(house.hass, house.entry, alex, "Synthetic 01 clock").text == (
        "Synthetic 01 clock has no room of its own."
    )
    with patch("custom_components.htbw.asset_requests.household_content", return_value=None):
        for ask in (about_asset, where_asset):
            assert ask(house.hass, house.entry, alex, "clock").result is Result.REFUSED


async def test_the_ai_is_told_what_the_household_wrote(ai: House) -> None:  # noqa: F811
    """By part of its name, and only while there is an Asset."""

    async def _act(_agent: str, _text: str) -> str:
        try:
            return str((await _tool(ai, "about_item", item="piano"))["say"])
        except HomeAssistantError:
            return "No such tool"

    ai.act = _act
    assert (await ai.say("What do I need to know of that piano?")).text == "No such tool"
    await _permit(ai.sam, "assets", ["household"], [])
    await _asset(ai, descriptions={"guest": FOR_GUEST})
    assert (await ai.say("What do I need to know of that piano?")).text == FOR_GUEST
