"""BehavesWell Core as Home Assistant's assistant (WP-60, WP-21; DL-285 to DL-287).

Home Assistant's own conversation integration runs; the AI and the assistants list are
synthetic. Verifies BW-REQ-2569 to BW-REQ-2571 and the DL-285 rules: who asks, what is
permitted, what is true now, and that a refusal or a PIN never reaches another assistant.
Synthetic data only.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import intent, llm
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import assist_pin, assist_requests, assist_words
from custom_components.htbw import conversation as assistant
from custom_components.htbw.assist_pin import PinDesk, pin_problem
from custom_components.htbw.assist_records import assist_records, forget_pins, set_name, set_pin
from custom_components.htbw.assist_setup import AssistSetupError, async_add_to_assist
from custom_components.htbw.assist_tools import HANDLING
from custom_components.htbw.const import STORE_TRUST
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.music_words import Pick
from custom_components.htbw.posture_control import PostureControlError
from custom_components.htbw.websocket import (
    COMMAND_ASSIST_ADD,
    COMMAND_CONCIERGE_SAVE,
    COMMAND_OVERVIEW_GET,
    COMMAND_PEOPLE_GET,
    COMMAND_PIN_SAVE,
    COMMAND_PLACE_POSTURES_SETUP,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_RESET,
    COMMAND_SETUP_UPDATE,
    COMMAND_TRACKERS_SAVE,
)

from .access_review import confirming
from .conftest import household_entry, room_record
from .test_conversation_agents import ai as provider  # noqa: F401
from .test_person_setup import _person
from .test_tracker_evidence import AREA_SENSOR, WATCH, _device, _on_person, _tracked

AGENT = "conversation.behaveswell_core"
SAM, ALEX = "synthetic_sam", "synthetic_alex"
PIN = "4826"


# The words (pure) --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "asked"),
    [
        ("Where's my watch?", ("find", "my watch", None, None)),
        ("Please find Maisey\u2019s collar", ("find", "maisey's collar", None, None)),
        ("Where did I leave my phone right now", ("find", "my phone", None, None)),
        ("What is the temperature in the den?", ("values", "temperature", "d", None)),
        ("How warm is it in the den", ("values", "temperature", "d", None)),
        ("What's the den's humidity", ("values", "humidity", "d", None)),
        ("How is the den?", ("values", "", "d", None)),
        ("What's happening in the TV Den", ("values", "", "t", None)),
        ("What posture is the den in", ("posture", "", "d", None)),
        ("Set the den to Night", ("change_posture", "", "d", "m")),
        ("switch this room to night mode", ("change_posture", "", None, "m")),
        ("Set the den to Night and lock the door", None),
        ("Turn on the lights in the den", None),
        ("How many shades do we have in the den?", ("values", "shades", "d", None)),
        ("How many lights are on in the den?", ("values", "lights on", "d", None)),
        ("How many are there", None),
        ("How are you", ("values", "you", None, None)),
        ("Who am I?", ("who", "", None, None)),
        ("What's my name?", ("who", "", None, None)),
        ("Do you know who I am", ("who", "", None, None)),
        ("Who's speaking please", ("who", "", None, None)),
        ("Who am I meeting tomorrow", None),
        ("Who is in the den", None),
        ("Tell me a joke", ("values", "a joke", None, None)),
        ("Write a poem about the den", None),
        ("", None),
    ],
)
def test_a_sentence_is_understood_whole_or_not_at_all(said: str, asked: Any) -> None:
    """Nothing is left over, so BehavesWell never acts on half of what was said."""
    found = assist_words.read(said, {"den": "d", "tv den": "t"}, {"night": "m"})
    assert (None if found is None else (found.kind, found.what, found.room, found.posture)) == asked


def test_a_things_name_is_known_with_and_without_its_owner() -> None:
    """ "Sam's Watch" is Sam's "watch"."""
    assert assist_words.short_names("Sam\u2019s Watch", "Sam Synthetic") == {"Sam's Watch", "Watch"}
    assert assist_words.short_names("Watch") == {"Watch"}


@pytest.mark.parametrize(
    ("pin", "problem"),
    [
        (PIN, None),
        ("48261735", None),
        ("482", "pin_length"),
        ("482617359", "pin_length"),
        ("48a6", "pin_length"),
        ("\u0664\u0668\u0662\u0666", "pin_length"),
        ("7777", "pin_easy"),
        ("1234", "pin_easy"),
        ("9876", "pin_easy"),
        ("4848", "pin_easy"),
    ],
)
def test_a_pin_is_four_to_eight_digits_and_not_an_easy_one(pin: str, problem: str | None) -> None:
    """The household may choose any other."""
    assert pin_problem(pin) == problem


def test_the_record_is_never_read_in_part_and_a_restore_forgets_pins() -> None:
    """A malformed record gives nobody a PIN; names outlive the PIN."""
    content: dict[str, Any] = {}
    set_pin(content, SAM, "hash", actor="u", at="t")
    set_name(content, SAM, "t1", "Watch")
    set_pin(content, ALEX, "hash", actor="u", at="t")
    forget_pins(content)
    assert {p: (r.pin, dict(r.names)) for p, r in assist_records(content).items()} == {
        SAM: (None, {"t1": "Watch"})
    }
    set_name(content, SAM, "t1", None)
    assert content["assist"] == {}
    for broken in ([], {SAM: []}, {SAM: {"pin": "4826", "names": {}}}, {SAM: {"pin": None}}):
        with pytest.raises(ValueError, match=r"assist|Assist"):
            assist_records({"assist": broken})


# With Home Assistant ------------------------------------------------------------------------


@dataclass
class House:
    """A Den with a thermometer, Sam (an administrator), Alex, and a wall tablet."""

    hass: HomeAssistant
    entry: MockConfigEntry
    sam: Any
    alex: Any
    tablet: Any
    users: dict[str, MockUser]
    den: str
    asked: list[tuple[str, str, str]] = field(default_factory=list)
    act: Callable[[str, str], Any] | None = None
    room: str | None = None
    # What the last AI agent was told beside the words.
    told: str | None = None

    async def say(self, text: str, who: str | None = "sam", window: str | None = None) -> Any:
        """Say it to BehavesWell Core; the answer and its conversation."""
        user = self.users[who].id if who else None
        result = await conversation.async_converse(
            self.hass, text, window, Context(user_id=user), "en", AGENT, self.room
        )
        return SimpleNamespace(
            text=result.response.speech["plain"]["speech"],
            window=result.conversation_id,
            more=result.continue_conversation,
        )

    @property
    def trust(self) -> dict[str, Any]:
        content: dict[str, Any] = self.entry.runtime_data.stores.stores[STORE_TRUST].document[
            "content"
        ]
        return content


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    response: dict[str, Any] = await client.receive_json()
    return response


async def _ok(client: Any, message: dict[str, Any]) -> Any:
    response = await _call(client, message)
    assert response["success"], response
    return response["result"]


async def _permit(
    client: Any, capability: str, view: list[str], control: list[str], **more: Any
) -> None:
    response = await confirming(
        _call,
        client,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {capability: {"view": view, "control": control}},
            **more,
        },
    )
    assert response["success"], response


async def _pin(client: Any, person: str, pin: str | None) -> dict[str, Any]:
    return await _call(client, {"type": COMMAND_PIN_SAVE, "person_id": person, "pin": pin})


@pytest.fixture
async def house(
    hass: HomeAssistant,
    hass_admin_user: MockUser,
    hass_ws_client: WebSocketGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> House:
    """Household may see temperatures and postures and change postures; Guest may do neither."""
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    areas = ar.async_get(hass)
    den = areas.async_create("Den")
    areas.async_create("Office")
    hass.states.async_set(
        "sensor.den_temperature",
        "71.5",
        {"device_class": "temperature", "unit_of_measurement": "\u00b0F"},
    )
    er.async_get(hass).async_get_or_create(
        "sensor",
        "synthetic",
        "den_temperature",
        suggested_object_id="den_temperature",
        original_device_class="temperature",
    )
    areas.async_update(den.id, temperature_entity_id="sensor.den_temperature")
    entry = household_entry(rooms=[room_record(den.id, "Den", [])])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    async def _account(name: str, person_id: str | None) -> tuple[MockUser, Any]:
        user = MockUser(name=name).add_to_hass(hass)
        user.mock_policy({"entities": True})
        if person_id:
            _person(hass, person_id, user.id)
        refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
        return user, await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))

    _person(hass, SAM, hass_admin_user.id)
    sam = await hass_ws_client(hass)
    alex_user, alex = await _account("Alex", ALEX)
    tablet_user, tablet = await _account("Den tablet", None)
    for person_id, name in ((SAM, "Sam Synthetic"), (ALEX, "Alex Synthetic")):
        state = hass.states.get(f"person.{person_id}")
        assert state is not None
        hass.states.async_set(
            state.entity_id, state.state, {**state.attributes, "friendly_name": name}
        )
        await _ok(
            sam,
            {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, "household_role": "household"},
        )
    await _ok(sam, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    await _ok(sam, {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": den.id, "enabled": True})
    await _permit(sam, "temperature", ["household"], [], placements={"temperature": "place"})
    await _permit(sam, "room_posture", ["household"], ["household"])
    made = House(
        hass,
        entry,
        sam,
        alex,
        tablet,
        {"sam": hass_admin_user, "alex": alex_user, "tablet": tablet_user},
        den.id,
    )

    real = conversation.async_converse

    async def _converse(h: Any, text: str, conv: Any, context: Any, *rest: Any, **kw: Any) -> Any:
        agent = rest[1]
        if agent == AGENT:
            return await real(h, text, conv, context, *rest, **kw)
        made.asked.append((agent, text, conv))
        made.told = rest[4] if len(rest) > 4 else None
        said = made.act(agent, text) if made.act else "Synthetic answer"
        if hasattr(said, "__await__"):
            said = await said
        response = intent.IntentResponse(language="en")
        if said is None:
            response.async_set_error(intent.IntentResponseErrorCode.UNKNOWN, "no")
        else:
            response.async_set_speech(said)
        return conversation.ConversationResult(
            response=response,
            conversation_id=conv,
            continue_conversation=str(said).endswith("?"),
        )

    monkeypatch.setattr(conversation, "async_converse", _converse)
    return made


async def test_a_rooms_values_and_posture_by_what_the_role_permits(house: House) -> None:
    """DL-258, DL-285: signed in needs only the role; everybody hears what is true now."""
    assert (await house.say("What's the temperature in the den?")).text == (
        "In the Den, Temperature: 71.5 \u00b0F."
    )
    house.hass.states.async_set("sensor.den_temperature", "unavailable")
    assert "not available" in (await house.say("What's the temperature in the den?")).text
    assert (await house.say("Set the den to Night")).text == "The Den is now in Night."
    assert (await house.say("Set the den to Night")).text == "The Den is already in Night."
    assert (await house.say("What posture is the den in?", "alex")).text == "The Den is in Night."
    await _permit(house.sam, "room_posture", ["household"], [])
    assert (await house.say("Set the den to Disrupted", "alex")).text == (
        "You can't change the Den's posture."
    )
    await _permit(house.sam, "room_posture", [], [])
    assert "can't tell you" in (await house.say("What posture is the den in?")).text
    assert not house.asked, "a refusal is never passed on"
    await _permit(house.sam, "temperature", [], [])
    assert (await house.say("What's the temperature in the den?")).text == (
        "I can't tell you that about the Den."
    )


async def test_which_room_is_asked_or_is_the_voice_devices_own(house: House) -> None:
    """A room nobody named: the device's own Area, or a question answered with just its name."""
    first = await house.say("What's the temperature?")
    assert (first.text, first.more) == ("Which room do you mean?", True)
    assert "71.5" in (await house.say("the den", window=first.window)).text
    device = _device(house.hass, "synthetic_voice", identifiers={("voice", "den")})
    dr.async_get(house.hass).async_update_device(device, area_id=house.den)
    house.room = device
    assert "71.5" in (await house.say("What's the temperature?")).text
    # A voice is Guest until voice evidence is connected.
    assert "can't tell you" in (await house.say("What's the temperature?", None)).text
    assert "out loud" not in (await house.say("What's the temperature?", None)).text


async def test_a_shared_screen_asks_for_a_pin_only_when_it_matters(house: House) -> None:
    """DL-285: the PIN alone says who it is, for that window only, and is never repeated."""
    assert (
        "can't tell you" in (await house.say("What's the temperature in the den?", "tablet")).text
    )
    assert "Nobody has set a PIN" in (await house.say(PIN, "tablet")).text
    assert (await _pin(house.alex, ALEX, PIN))["success"]
    asked = await house.say("What's the temperature in the den?", "tablet")
    assert (asked.text, asked.more) == ("What's your PIN?", True)
    wrong = await house.say("5937", "tablet", asked.window)
    assert (wrong.text, wrong.more) == ("I don't know that PIN. Please try again.", True)
    given = await house.say("48 26", "tablet", asked.window)
    assert given.text == "Thanks, Alex. In the Den, Temperature: 71.5 \u00b0F."
    # Not asked again in this window.
    assert (await house.say("Set the den to Night", "tablet", asked.window)).text == (
        "The Den is now in Night."
    )
    # Another window knows nobody.
    assert (await house.say("Set the den to Disrupted", "tablet")).text == "What's your PIN?"
    # Changing the PIN ends it.
    assert (await _pin(house.alex, ALEX, "7391"))["success"]
    assert (await house.say("Set the den to Disrupted", "tablet", asked.window)).text == (
        "What's your PIN?"
    )
    # It opens no setup, and somebody signed in never needs one.
    assert not (await _pin(house.tablet, ALEX, None))["success"]
    assert "signed in" in (await house.say("7391")).text
    assert "out loud" in (await house.say("7391", None)).text
    assert not house.asked


async def test_who_am_i_says_who_and_why(house: House) -> None:
    """DL-290: signed in, by PIN, or not known; without the AI source."""
    assert (await house.say("Who am I?")).text == "You're Sam. You're signed in."
    assert (await house.say("Who am I?", "alex")).text == "You're Alex. You're signed in."
    unknown = "This screen isn't signed in as a person, so I can't tell who's asking."
    assert (await house.say("Who am I?", "tablet")).text == unknown
    assert (await house.say("Who am I?", None)).text == "I can't tell who's asking."
    assert (await _pin(house.sam, SAM, PIN))["success"]
    asked = await house.say("Who am I?", "tablet")
    assert (asked.text, asked.more) == ("What's your PIN?", True)
    told = await house.say(PIN, "tablet", asked.window)
    assert told.text == "Thanks, Sam. You're Sam. You gave your PIN."
    assert not house.asked


def _without_times(kept: Any) -> str:
    """Everything kept but the times, whose fractions of a second can hold any four digits."""
    return re.sub(r"datetime\.datetime\([^()]*\)|:\d\d\.\d+", "", str(kept))


async def test_a_pin_is_masked_before_it_becomes_conversation(house: House) -> None:
    """Nothing Home Assistant keeps of the conversation has the digits."""
    assert (await _pin(house.alex, ALEX, PIN))["success"]
    given = await house.say(PIN, "tablet")
    assert given.text == "Thanks, Alex. What can I do for you?"
    logs = house.hass.data["conversation_chat_logs"]
    assert "\u2022\u2022\u2022\u2022" in str(logs[given.window].content)
    assert PIN not in _without_times(logs[given.window].content)
    assert PIN not in _without_times(house.trust)


async def test_five_wrong_pins_wait_a_minute(house: House, freezer: Any) -> None:
    """Guessing is slow; the right PIN works again afterwards."""
    assert (await _pin(house.alex, ALEX, PIN))["success"]
    for _ in range(4):
        assert "don't know that PIN" in (await house.say("5937", "tablet")).text
    assert "wait a minute" in (await house.say("5937", "tablet")).text
    assert "wait a minute" in (await house.say(PIN, "tablet")).text
    freezer.tick(61)
    assert (await house.say(PIN, "tablet")).text.startswith("Thanks, Alex.")


async def test_a_conversation_is_forgotten_after_five_minutes(house: House, freezer: Any) -> None:
    """As Home Assistant's own conversations are."""
    assert (await _pin(house.alex, ALEX, PIN))["success"]
    desk: PinDesk = house.entry.runtime_data.pin_desk
    account = house.users["tablet"].id
    assert await desk.async_identify(house.hass, house.entry, account, "w", PIN) == ALEX
    freezer.tick(299)
    assert desk.person(house.entry, account, "w") == ALEX
    freezer.tick(301)
    assert desk.person(house.entry, account, "w") is None


async def test_who_sets_and_removes_a_pin(house: House) -> None:
    """BW-REQ-2572: an administrator can only remove it; nobody is told whose it is."""

    async def _view(client: Any, person: str) -> dict[str, Any]:
        found = await _ok(client, {"type": COMMAND_PEOPLE_GET, "person_id": person})
        view: dict[str, Any] = found["assist_pin"]
        return view

    assert (await _view(house.alex, ALEX)) == {
        "available": True,
        "set": False,
        "can_set": True,
        "can_remove": False,
    }
    assert (await _pin(house.sam, ALEX, PIN))["error"]["code"] == "pin_not_authorized"
    assert (await _pin(house.alex, ALEX, "1234"))["error"]["code"] == "pin_easy"
    saved = await _pin(house.alex, ALEX, PIN)
    assert saved["result"]["assist_pin"]["set"] and PIN not in str(saved)
    assert (await _pin(house.sam, SAM, PIN))["error"]["code"] == "pin_taken"
    seen = await _view(house.sam, ALEX)
    assert (seen["set"], seen["can_set"], seen["can_remove"]) == (True, False, True)
    assert (await _pin(house.sam, ALEX, None))["success"]
    assert assist_records(house.trust) == {}
    assert (await _pin(house.sam, ALEX, None))["error"]["code"] == "pin_not_authorized"
    # Remove BehavesWell Setup and deleting the Person take it with them.
    assert (await _pin(house.alex, ALEX, PIN))["success"]
    await _ok(house.sam, {"type": COMMAND_SETUP_RESET, "person_id": ALEX})
    assert assist_records(house.trust) == {}


async def test_finding_ones_own_things(house: House, monkeypatch: pytest.MonkeyPatch) -> None:
    """BW-REQ-2574: one's own, by the name given it; now, then the past; never a person."""
    _tracked(house.hass, ALEX)
    assert (await house.say("Where is my watch?", "alex")).text == (
        "You don't have a tracker called watch."
    )
    named = await _ok(
        house.alex,
        {
            "type": COMMAND_TRACKERS_SAVE,
            "person_id": ALEX,
            "changes": [{"entity_id": WATCH, "name": "Alex's Watch"}],
        },
    )
    assert named["tracker_evidence"]["trackers"][0]["called"] == "Alex's Watch"
    assert (await house.say("Where is my watch?", "alex")).text == "Your Watch is in the Office."
    # Not Sam's to find, and where a person is isn't said.
    assert "only for them" in (await house.say("Where is Alex's watch?")).text
    assert (await house.say("Where is Alex?")).text == "I don't tell anyone where a person is."
    assert "don't have a tracker" in (await house.say("Where is my watch?")).text
    house.hass.states.async_set(AREA_SENSOR, "unknown", {})
    assert "at home, but I can't tell which room" in (await house.say("find my watch", "alex")).text

    async def _seen(*_: Any) -> Any:
        return "Office", dt_util.utcnow()

    monkeypatch.setattr(assist_requests, "_async_last_seen", _seen)
    house.hass.states.async_set(WATCH, "not_home")
    assert (
        "I can't find your Watch right now. It was last seen in the Office at"
        in (await house.say("find my watch", "alex")).text
    )
    assert not house.asked
    # The same name twice, or somebody else's tracker, is refused.
    for client, entity, name, code in (
        (house.alex, "device_tracker.synthetic_phone", "alex's watch", "tracker_name_taken"),
        (house.alex, "device_tracker.elsewhere", "Bag", "pin_unavailable"),
        (house.alex, WATCH, "x" * 200, "name_too_long"),
        (house.sam, WATCH, "Mine", "pin_not_authorized"),
    ):
        answer = await _call(
            client,
            {
                "type": COMMAND_TRACKERS_SAVE,
                "person_id": ALEX,
                "changes": [{"entity_id": entity, "name": name}],
            },
        )
        assert answer["error"]["code"] == code


async def test_my_watch_is_the_only_one_with_watch_in_its_name(house: House) -> None:
    """BW-REQ-2567: a longer name in Home Assistant is enough while only one device fits."""
    _tracked(house.hass, ALEX)
    phone = "device_tracker.synthetic_phone"
    house.hass.states.async_set(WATCH, "home", {"friendly_name": "Alex's Watch BLE"})
    house.hass.states.async_set(phone, "home", {"friendly_name": "Alex's Phone BLE"})
    find = "Where is my watch?"
    assert (await house.say(find, "alex")).text == "Your Watch BLE is in the Office."
    assert (await house.say("Where is my BLE?", "alex")).text == (
        "Do you mean your Phone BLE or your Watch BLE? Please ask with its full name."
    )
    assert "don't have a tracker" in (await house.say("Where is my wat?", "alex")).text
    # Somebody else's is still not theirs to find.
    assert "don't have a tracker" in (await house.say(find)).text


@pytest.mark.parametrize("name", ["My Watch", "my watch", "Watch", "Alex's Watch"])
async def test_a_device_called_my_watch_is_found(house: House, name: str) -> None:
    """BW-REQ-2567: however its owner wrote the name, "my watch" finds it and reads well."""
    _tracked(house.hass, ALEX)
    await _ok(
        house.alex,
        {
            "type": COMMAND_TRACKERS_SAVE,
            "person_id": ALEX,
            "changes": [{"entity_id": WATCH, "name": name}],
        },
    )
    answer = (await house.say("Where is my watch?", "alex")).text
    assert answer.casefold() == "your watch is in the office."
    assert "My" not in answer
    assert assist_words.short_names("My") == {"My"}


async def test_a_shared_thing_named_with_the_is_found(house: House) -> None:
    """BW-REQ-2575: "The Camera Bag" is what "the camera bag" asks for."""
    _tracked(house.hass, ALEX)
    _on_person(house.hass, ALEX)
    house.hass.states.async_set(WATCH, "home", {"friendly_name": "The Camera Bag"})
    await house.hass.async_block_till_done()
    await _permit(house.sam, "shared_trackers", ["household"], [])
    assert (await house.say("Where's the camera bag?")).text == "The Camera Bag is in the Office."


async def test_a_room_named_for_somebody_has_no_the(house: House) -> None:
    """ "Tom's Office", never "the Tom's Office"."""
    assert [assist_words.the(n) for n in ("Den", "Tom\u2019s Office", "The Loft")] == [
        "the Den",
        "Tom\u2019s Office",
        "The Loft",
    ]
    ar.async_get(house.hass).async_update(house.den, name="Tom's Office")
    assert (await house.say("Set Tom's Office to Night")).text == "Tom's Office is now in Night."
    assert (await house.say("What's the temperature in Tom's Office?")).text.startswith(
        "In Tom's Office, Temperature: 71.5"
    )


async def test_a_thing_on_no_person_is_found_by_permission(house: House) -> None:
    """BW-REQ-2575: a tracker on a bag; Household may, Guest may not, never one on a person."""
    _tracked(house.hass, ALEX)
    _on_person(house.hass, ALEX)
    house.hass.states.async_set(WATCH, "home", {"friendly_name": "Camera bag"})
    await house.hass.async_block_till_done()
    await _permit(house.sam, "shared_trackers", ["household"], [])
    assert (await house.say("Where's the camera bag?")).text == "Camera bag is in the Office."
    assert "can't use that" in (await house.say("Where's the camera bag?", "tablet")).text
    _on_person(house.hass, ALEX, WATCH)
    house.asked.clear()
    assert (await house.say("Where's the camera bag?")).text == "I don't know how to do that yet."


# The AI source ------------------------------------------------------------------------------


@pytest.fixture
def ai(house: House, monkeypatch: pytest.MonkeyPatch) -> House:
    """Everybody known, and Guest, has an AI agent; ``act`` says what it does."""
    monkeypatch.setattr(
        assistant.BehavesWellAssistant,
        "_agent",
        lambda _s, asker: f"conversation.ai_{asker.person_id}",
    )
    return house


async def _tool(house: House, tool: str, **args: Any) -> dict[str, Any]:
    context = llm.LLMContext("synthetic", None, "en", "conversation", None)
    api = await llm.async_get_api(house.hass, "htbw", context)
    result = await api.async_call_tool(llm.ToolInput(f"htbw__{tool}", args))
    data: dict[str, Any] = result.data
    return data


async def test_the_ai_uses_behaveswells_tools_as_the_person_asking(ai: House) -> None:
    """DL-285: the AI works out what was meant; permission is decided where it always is."""

    async def _act(_agent: str, text: str) -> str:
        if "cosy" in text:
            return (await _tool(ai, "set_room_posture", room="the Den", posture="Night"))["say"]
        if "stuffy" in text:
            return (await _tool(ai, "get_room_values", room="Den", what="temperature"))["say"]
        if "mood" in text:
            return (await _tool(ai, "get_room_values", room="Den", what="posture"))["say"]
        if "lost" in text:
            return (await _tool(ai, "find_item", item="my kite"))["say"]
        return (await _tool(ai, "get_room_values"))["say"]

    ai.act = _act
    assert (await ai.say("Make it cosy in there")).text == "The Den is now in Night."
    assert "71.5" in (await ai.say("Is it getting stuffy?")).text
    assert (await ai.say("Describe the mood")).text == "The Den is in Night."
    assert "don't have a tracker" in (await ai.say("I lost my kite")).text
    assert (await ai.say("And over there?")).text == "Which room do you mean?"
    # Refused by a tool: final, and at a shared screen a PIN is asked for.
    assert "can't change" in (await ai.say("Make it cosy", "tablet")).text
    assert (await _pin(ai.alex, ALEX, PIN))["success"]
    asked = await ai.say("Make it cosy", "tablet")
    assert asked.text == "What's your PIN?"
    assert (await ai.say(PIN, "tablet", asked.window)).text == (
        "Thanks, Alex. The Den is already in Night."
    )
    # Each Person has an AI conversation of their own, and no PIN is in any.
    assert ai.asked[-1][0] == f"conversation.ai_{ALEX}" and ai.asked[-1][2].endswith(ALEX)
    assert PIN not in str(ai.asked)


async def test_the_ai_hears_a_name_only_from_whoever_chose_it(ai: House) -> None:
    """DL-291: their own agent, once they ask to be called by name; never at a shared screen."""
    await ai.say("Tell me a joke")
    assert ai.told is None
    changes = {"by_name": True, "preferred_name": "Sammy"}
    await _ok(ai.sam, {"type": COMMAND_CONCIERGE_SAVE, "person_id": SAM, "changes": changes})
    await ai.say("Tell me a joke")
    assert ai.told is not None and "is called Sammy" in ai.told
    assert (await ai.say("Who am I?")).text == "You're Sammy. You're signed in."
    for other in ("alex", "tablet"):
        await ai.say("Tell me a joke", other)
        assert "Sammy" not in (ai.told or "")
    assert (await _pin(ai.sam, SAM, PIN))["success"]
    asked = await ai.say("Who am I?", "tablet")
    assert (await ai.say(PIN, "tablet", asked.window)).text.startswith("Thanks, Sammy.")


async def test_it_listens_again_when_the_ai_asks_something(ai: House) -> None:
    """DL-320: as Home Assistant's own assistants do."""
    for answer in ("Which city do you mean?", "It is sunny."):
        ai.act = lambda _agent, _text, answer=answer: answer
        assert (await ai.say("How is it there?")).more is answer.endswith("?")


async def test_a_pick_is_told_to_the_ai_with_whoever_asked(
    ai: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-318: only with a request to pick music, and as the Person who made it."""

    async def _about(_hass: Any, _entry: Any, asker: Any, pick: Pick) -> str:
        return f"{pick} for {asker.person_id}"

    monkeypatch.setattr(assistant, "async_about", _about)
    monkeypatch.setattr(
        assistant, "picks", lambda _h, _e, text: Pick.PLAY if "Pick" in text else None
    )
    await ai.say("Pick something for me to listen to", "alex")
    assert ai.told is not None and f"play for {ALEX}" in ai.told
    await ai.say("Tell me a joke", "alex")
    assert ai.told is None


async def test_what_the_ai_cannot_do_is_never_said_in_its_own_code(ai: House) -> None:
    """The agent calls the tool once, then only repeats what it said: both are "not known"."""

    async def _act(_agent: str, text: str) -> str:
        if "cosy" in text:
            await _tool(ai, "set_room_posture", room="Den", posture="Night")
        if "news" in text:
            return (await _tool(ai, "not_available"))["say"]
        return "NOT_AVAILABLE."

    ai.act = _act
    for asked in ("Any news?", "Read me the home calendar"):
        assert (await ai.say(asked)).text == "I don't know how to do that yet."
    assert (await ai.say("Make it cosy", "tablet")).text == "You can't use that here."


async def test_the_tools_exist_only_while_behaveswell_handles_a_request(house: House) -> None:
    """BW-REQ-2576: the same AI agent used another way can do nothing with them."""
    assert HANDLING.get() is None
    context = llm.LLMContext("synthetic", None, "en", "conversation", None)
    assert (await llm.async_get_api(house.hass, "htbw", context)).tools == []
    assert await house.hass.config_entries.async_unload(house.entry.entry_id)
    assert "htbw" not in [a.id for a in llm.async_get_apis(house.hass)]


async def test_the_ai_agent_is_the_persons_own_while_they_may_ask(house: House) -> None:
    """Without the permission, or an agent, the AI source is not asked."""
    entity = house.hass.states.get(AGENT)
    assert entity is not None
    assert (await house.say("Tell me a joke")).text == "I don't know how to do that yet."
    assert not house.asked


# The fallback and Home Assistant's list -----------------------------------------------------


@dataclass
class Pipeline:
    """An assistant as Home Assistant lists it."""

    id: str
    name: str
    conversation_engine: str
    prefer_local_intents: bool = False
    stt_engine: str | None = "stt.synthetic"
    tts_engine: str | None = "tts.synthetic"
    conversation_language: str = "en"
    language: str = "en"
    stt_language: str | None = "en"
    tts_language: str | None = "en"
    tts_voice: str | None = None
    wake_word_entity: str | None = None
    wake_word_id: str | None = None


@pytest.fixture
def listed(house: House, monkeypatch: pytest.MonkeyPatch) -> list[Pipeline]:
    """Home Assistant's assistants; the first is the preferred one."""
    every = [
        Pipeline("dev", "Dev Assistant", "conversation.synthetic_ai"),
        Pipeline("local", "Full local", "conversation.home_assistant"),
    ]
    return assistants(house.hass, monkeypatch, every)


def assistants(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch, every: list[Pipeline]
) -> list[Pipeline]:
    """Home Assistant's voice assistants, without the packages it needs for them."""

    async def _create(_h: Any, stt: str, tts: str, name: str) -> Pipeline | None:
        if stt == "stt.gone":
            return None
        every.append(Pipeline("made", name, "conversation.home_assistant", True, stt, tts))
        return every[-1]

    async def _update(_h: Any, pipeline: Pipeline, **changes: Any) -> None:
        for key, value in changes.items():
            setattr(pipeline, key, value)

    fake = ModuleType("homeassistant.components.assist_pipeline")
    fake.async_get_pipelines = lambda _h: every  # type: ignore[attr-defined]
    fake.async_get_pipeline = lambda _h: every[0]  # type: ignore[attr-defined]
    fake.async_create_default_pipeline = _create  # type: ignore[attr-defined]
    fake.async_update_pipeline = _update  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    import homeassistant.components as components  # noqa: PLC0415

    monkeypatch.setattr(components, "assist_pipeline", fake, raising=False)
    hass.config.components.add("assist_pipeline")
    return every


async def _choose(house: House, *chosen: str) -> dict[str, Any]:
    return await _call(
        house.sam,
        {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"assist_fallback": list(chosen)}},
    )


def _expose(monkeypatch: pytest.MonkeyPatch, *entities: str) -> None:
    from homeassistant.components.homeassistant import exposed_entities  # noqa: PLC0415

    monkeypatch.setattr(
        exposed_entities, "async_should_expose", lambda _h, _a, entity_id: entity_id in entities
    )


async def test_what_is_not_recognized_goes_to_the_chosen_assistant(
    house: House, listed: list[Pipeline], monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2570: none until chosen; only for who may use everything it reaches."""
    _expose(monkeypatch, "sensor.den_temperature")
    view = (await _ok(house.sam, {"type": COMMAND_SETTINGS_ROLES_GET}))["assist_fallback"]
    assert view["chosen"] is None
    assert [(c["name"], c["suggested"]) for c in view["choices"]] == [
        ("Dev Assistant", True),
        ("Full local", False),
    ]
    assert (await house.say("Dim the lamps")).text == "I don't know how to do that yet."
    assert (await _choose(house, "nowhere"))["error"]["code"] == "home_resource_not_offered"
    assert (await _choose(house, "dev", "local"))["error"]["code"] == "invalid_settings"
    assert (await _choose(house, "local"))["success"]
    said = await house.say("Dim the lamps")
    assert said.text == "Full local: Synthetic answer"
    assert house.asked == [
        ("conversation.home_assistant", "Dim the lamps", f"{said.window}-fallback-{SAM}")
    ]
    house.act = lambda *_: None
    assert "couldn't help either" in (await house.say("Dim the lamps")).text
    # Guest may not see the temperature, so nothing of Guest's is passed on.
    house.asked.clear()
    assert (await house.say("Dim the lamps", "tablet")).text == "I don't know how to do that yet."
    # A script, or an assistant that thinks with an AI, is more than the role permits.
    house.hass.states.async_set("script.synthetic", "off")
    _expose(monkeypatch, "sensor.den_temperature", "script.synthetic")
    assert "aren't permitted to use: script" in (await house.say("Dim the lamps")).text
    _expose(monkeypatch)
    assert (await _choose(house, "dev"))["success"]
    assert "ai conversation" in (await house.say("Dim the lamps")).text
    assert not house.asked
    # One Home Assistant no longer has is nobody, and stays shown.
    del listed[0]
    assert (await house.say("Dim the lamps")).text == "I don't know how to do that yet."
    view = (await _ok(house.sam, {"type": COMMAND_SETTINGS_ROLES_GET}))["assist_fallback"]
    assert view["choices"][-1] == {
        "id": "dev",
        "name": None,
        "available": False,
        "suggested": False,
    }


async def test_whether_behaveswell_is_in_assist_and_adding_it(
    house: House, listed: list[Pipeline]
) -> None:
    """BW-REQ-2571: read from Home Assistant; adding changes no other assistant."""

    async def _view(client: Any) -> dict[str, Any]:
        view: dict[str, Any] = (
            await _ok(client, {"type": COMMAND_OVERVIEW_GET, "subject": "home"})
        )["home"]["assist"]
        return view

    assert (await _view(house.sam))["can_add"]
    theirs = await _view(house.alex)
    assert (theirs["available"], theirs["added"], theirs["can_add"]) == (True, False, False)
    assert not (await _call(house.alex, {"type": COMMAND_ASSIST_ADD}))["success"]
    before = [vars(p).copy() for p in listed]
    added = await _ok(house.sam, {"type": COMMAND_ASSIST_ADD})
    assert added["added"] and not added["preferred"] and not added["can_add"]
    assert [vars(p) for p in listed[:2]] == before
    made = listed[2]
    assert (made.name, made.conversation_engine) == ("BehavesWell Core", AGENT)
    assert not made.prefer_local_intents
    again = await _call(house.sam, {"type": COMMAND_ASSIST_ADD})
    assert again["error"]["code"] == "assist_already_added"
    # The voice device follows the preferred assistant; another is named.
    for name, state in (("satellite", "preferred"), ("other", "Full local")):
        er.async_get(house.hass).async_get_or_create(
            "select", "synthetic", f"{name}-pipeline", suggested_object_id=name
        )
        house.hass.states.async_set(f"select.{name}", state, {"friendly_name": name})
    assert (await _view(house.sam))["other_devices"] == ["other", "satellite"]
    listed.insert(0, listed.pop())
    made.prefer_local_intents = True
    view = await _view(house.sam)
    assert view["preferred"] and view["local_first"] and view["other_devices"] == ["other"]


async def test_adding_by_hand_when_home_assistant_cannot(
    house: House, listed: list[Pipeline]
) -> None:
    """No speech engines to copy, or ones Home Assistant no longer has."""
    for engine in (None, "stt.gone"):
        listed[0].stt_engine = engine
        answer = await _call(house.sam, {"type": COMMAND_ASSIST_ADD})
        assert answer["error"]["code"] == "assist_add_by_hand"
    with pytest.raises(AssistSetupError, match="not_authorized"):
        await async_add_to_assist(house.hass, house.entry, house.users["alex"])
    listed.clear()
    house.hass.config.components.remove("assist_pipeline")
    assert (await _call(house.sam, {"type": COMMAND_ASSIST_ADD}))["error"]["code"] == (
        "assist_unavailable"
    )


async def test_nothing_is_said_when_the_records_cannot_be_read(
    house: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fail closed: no name, no PIN, no value."""
    assert (await _pin(house.alex, ALEX, PIN))["success"]

    def _broken(_content: Any) -> Any:
        raise ValueError("synthetic")

    for module in (assist_pin, assist_requests):
        monkeypatch.setattr(module, "assist_records", _broken)
    assert "Nobody has set a PIN" in (await house.say(PIN, "tablet")).text
    assert "can't read its settings" in (await house.say("Where is my watch?", "alex")).text
    assert (await _pin(house.alex, ALEX, "7391"))["error"]["code"] == "pin_unavailable"


# What can't be answered, said plainly -------------------------------------------------------


async def test_one_or_several_are_found_and_counted(
    house: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-285: "shades" is what the household called "Shade"; only what may be seen is counted."""
    for entity, name in (("one", "Den Shade 1"), ("two", "Piano Shade")):
        house.hass.states.async_set(f"sensor.{entity}", "open", {"friendly_name": name})
    shades = NamedResources("Shade", "temperature", ("sensor.one", "sensor.two"))
    groups = [shades, NamedResources("Lamp heat", "temperature", ("sensor.den_temperature",))]
    monkeypatch.setattr(assist_requests, "room_groups", lambda *_: list(groups))
    both = "Den Shade 1: open, Piano Shade: open."
    assert (await house.say("How many shades are in the den?")).text == (
        f"There are 2 in the Den: {both}"
    )
    # The same device under two names is one device.
    groups.append(NamedResources("Shades", "temperature", ("sensor.one",)))
    assert (await house.say("How many shades do we have in the den?")).text.startswith(
        "There are 2"
    )
    groups.pop()
    for said in ("What are the shades in the den?", "What is the shade in the den?"):
        assert (await house.say(said)).text == (
            "In the Den, Shade (Den Shade 1): open, Shade (Piano Shade): open."
        )
    assert (await house.say("How is the piano shade in the den?")).text == (
        "In the Den, Piano Shade: open."
    )
    assert (await house.say("What is the lamp in the den?")).text.startswith(
        "In the Den, Lamp heat: 71.5"
    )
    # What isn't there is left to the AI, never answered as nothing.
    assert "don't know how" in (await house.say("How many kites are in the den?")).text
    asker = assist_requests.Asker(SAM)
    room = assist_requests.rooms(house.hass, house.entry)[0]
    assert (
        "Nothing called"
        in assist_requests.room_values(house.hass, house.entry, asker, room, "?").text
    )
    may = assist_requests.allowed
    monkeypatch.setattr(
        assist_requests, "allowed", lambda *a, **k: k["resource"] != "sensor.two" and may(*a, **k)
    )
    assert (await house.say("How many shades are in the den?")).text == (
        "There is 1 in the Den that you can see: Den Shade 1: open."
    )
    groups.clear()
    empty = assist_requests.room_values(house.hass, house.entry, asker, room)
    assert empty.text == "Nothing is set up in the Den yet."


@pytest.mark.parametrize(
    ("several", "one"),
    [("shades", "shade"), ("batteries", "battery"), ("switches", "switch"), ("glass", "glass")],
)
def test_several_are_named_like_one(several: str, one: str) -> None:
    """Whether the household typed one or several makes no difference."""
    assert assist_words.words_of(several) == assist_words.words_of(one)


async def test_a_room_says_what_is_and_is_not_there(
    house: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-285: only what a device reports now; nothing is guessed."""
    groups = [NamedResources("Lamp heat", "temperature", ("sensor.den_temperature", "sensor.no"))]
    monkeypatch.setattr(assist_requests, "room_groups", lambda *_: list(groups))
    said = (await house.say("How is the den?")).text
    assert said.startswith("In the Den, Lamp heat (") and "71.5" in said
    assert (await house.say("What's the paint colour in the den?")).text == (
        "I don't know how to do that yet."
    )
    asker = assist_requests.Asker(SAM)
    room = assist_requests.rooms(house.hass, house.entry)[0]
    nothing = assist_requests.room_values(house.hass, house.entry, asker, room, "kite")
    assert nothing.text == "Nothing called kite is set up in the Den."
    groups[:] = [NamedResources("Lamp heat", "temperature", ("sensor.no",))]
    assert "is reporting right now" in (await house.say("How is the den?")).text
    assert (await house.say("What posture is this room in?")).text == "Which room do you mean?"

    def _broken(*_: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(assist_requests, "room_groups", _broken)
    assert "can't read its settings" in (await house.say("How is the den?")).text
    assert "don't know how" in (await house.say("What's the temperature in the den?")).text


async def test_a_value_is_rounded_and_put_in_words(house: House) -> None:
    """As Home Assistant shows it: its own rounding, and a word instead of a code."""
    value = assist_requests.value_in_words
    assert value(house.hass, State("sensor.wet", "45", {"unit_of_measurement": "%"})) == "45%"
    # Core has sensors of its own since DL-331, so Home Assistant's words for them are there.
    door = State("binary_sensor.door", "on", {"device_class": "door"})
    assert value(house.hass, door) == "open"
    house.hass.config.components.remove("binary_sensor")
    assert value(house.hass, door) == "on", "the code itself where there is no word"
    house.hass.config.components.add("binary_sensor")
    state = house.hass.states.get("sensor.den_temperature")
    assert state is not None and value(house.hass, state) == "71.5 \u00b0F"


async def test_a_posture_that_cannot_be_told_or_changed(
    house: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing is claimed that didn't happen."""
    hass, entry, asker = house.hass, house.entry, assist_requests.Asker(SAM)
    room = assist_requests.rooms(hass, entry)[0]
    assert (await house.say("What posture is the den in?")).text == (
        "The Den has no posture right now."
    )
    change = assist_requests.async_change_posture
    assert "no Room Posture called" in (await change(hass, entry, asker, room, "none")).text

    async def _fails(*_: Any) -> None:
        raise PostureControlError("posture_not_saved")

    with monkeypatch.context() as patched:
        patched.setattr(assist_requests, "async_set_posture", _fails)
        assert "Nothing was changed" in (await house.say("Set the den to Night")).text
    await _ok(
        house.sam,
        {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": house.den, "enabled": False},
    )
    for asked in ("What posture is the den in?", "Set the den to Night"):
        assert (await house.say(asked)).text == "The Den doesn't use Room Postures."

    def _broken(_content: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(assist_requests, "active_postures", _broken)
    assert assist_requests.posture_names(entry) == {}


async def test_where_something_was_last_seen_comes_from_home_assistants_history(
    house: House, monkeypatch: pytest.MonkeyPatch, freezer: Any
) -> None:
    """DL-285: when it left the last room, not when it arrived, and always said as the past."""
    await house.hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-03-10T15:00:00+00:00")
    _tracked(house.hass, ALEX)
    house.hass.states.async_set(AREA_SENSOR, "unknown", {})
    house.hass.states.async_set(WATCH, "not_home", {"friendly_name": "Watch"})
    kept: list[State] = []
    fake = ModuleType("homeassistant.components.recorder")

    async def _job(job: Callable[[], Any]) -> Any:
        return job()

    def _changes(_h: Any, _start: Any, _end: Any, sensor: str, **_: Any) -> dict[str, Any]:
        return {sensor: kept} if sensor == AREA_SENSOR else {}

    fake.get_instance = lambda _h: SimpleNamespace(  # type: ignore[attr-defined]
        async_add_executor_job=_job
    )
    fake.history = SimpleNamespace(  # type: ignore[attr-defined]
        state_changes_during_period=_changes
    )
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    house.hass.config.components.add("recorder")
    find = "Where is my watch?"
    assert (await house.say(find, "alex")).text == "I can't find your Watch right now."

    def _state(value: str, at: str) -> State:
        when = dt_util.parse_datetime(at)
        return State(AREA_SENSOR, value, {}, last_changed=when, last_updated=when)

    for left, said in (
        ("2026-03-10T09:05:00+00:00", "at 9:05 AM"),
        ("2026-03-09T22:30:00+00:00", "yesterday at 10:30 PM"),
        ("2026-03-05T12:00:00+00:00", "Thursday, March 5 at 12:00 PM"),
    ):
        kept[:] = [_state("unknown", left), _state("Office", "2026-03-05T08:00:00+00:00")]
        assert (await house.say(find, "alex")).text == (
            f"I can't find your Watch right now. It was last seen in the Office {said}."
        )


async def test_nobody_known_is_asked_who_they_are_before_finding(house: House) -> None:
    """ "My" means nothing without a Person; an empty request is not a request."""
    assert "need to know who you are" in (await house.say("Where is my watch?", "tablet")).text
    assert (
        await assist_requests.async_find(house.hass, house.entry, assist_requests.Asker(SAM), "")
    ).result is assist_requests.Result.UNKNOWN


async def test_the_ai_agent_behaveswell_made_is_asked_with_its_own_tools(
    house: House,
    provider: MockConfigEntry,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-243, DL-287: the Person's agent has only BehavesWell's tools, and is theirs alone."""
    await _permit(
        house.sam,
        "ai_conversation",
        ["household"],
        ["household"],
        placements={"ai_conversation": "person"},
    )
    await _ok(
        house.sam,
        {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"ai_source": [provider.entry_id]}},
    )
    await house.hass.async_block_till_done()
    made = {s.title.split(": ")[1]: s for s in provider.subentries.values()}
    sams = made["Sam Synthetic"]
    assert sams.data["llm_hass_api"] == ["htbw"]
    assert "htbw__not_available" in sams.data["prompt"]
    assert (await house.say("Tell me a joke")).text == "I don't know how to do that yet."
    entity = er.async_get(house.hass).async_get_or_create(
        "conversation",
        "synthetic_ai",
        "sam",
        config_entry=provider,
        config_subentry_id=sams.subentry_id,
    )
    said = await house.say("Tell me a joke")
    assert said.text == "Synthetic answer"
    assert house.asked == [(entity.entity_id, "Tell me a joke", f"{said.window}-ai-{SAM}")]
    # Not Guest's to use, and a provider that fails is no answer.
    house.asked.clear()
    assert "don't know how" in (await house.say("Tell me a joke", "tablet")).text
    assert not house.asked

    def _fails(*_: Any) -> Any:
        raise HomeAssistantError("synthetic")

    house.act = _fails
    assert "don't know how" in (await house.say("Tell me a joke")).text

    def _broken(_content: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(assistant, "agents", _broken)
    house.asked.clear()
    assert "don't know how" in (await house.say("Tell me a joke")).text
    assert not house.asked


async def test_the_voice_devices_room_and_language(house: House) -> None:
    """The room of the voice device that heard it, even when only its entity has one."""
    registry = er.async_get(house.hass)
    satellite = registry.async_get_or_create("assist_satellite", "synthetic", "den")
    registry.async_update_entity(satellite.entity_id, area_id=house.den)
    result = await conversation.async_converse(
        house.hass,
        "What's the temperature?",
        None,
        Context(user_id=house.users["sam"].id),
        "en",
        AGENT,
        None,
        satellite.entity_id,
    )
    assert "In the Den" in result.response.speech["plain"]["speech"]
    assert assistant.BehavesWellAssistant(house.entry).supported_languages == "*"


async def test_nothing_is_passed_on_when_its_reach_cannot_be_told(
    house: House, listed: list[Pipeline], monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2570: unreadable settings or exposure close the fallback."""
    from homeassistant.components.homeassistant import exposed_entities  # noqa: PLC0415

    from custom_components.htbw import assist_setup  # noqa: PLC0415

    assert (await _choose(house, "local"))["success"]

    def _broken(*_: Any) -> Any:
        raise ValueError("synthetic")

    def _missing(*_: Any) -> Any:
        raise KeyError("synthetic")

    _expose(monkeypatch)
    for target, name, broken in (
        (exposed_entities, "async_should_expose", _missing),
        (assist_setup, "connections", _broken),
        (assist_setup, "home_resources", _broken),
        (assist_setup, "trust_content", lambda _s: None),
    ):
        with monkeypatch.context() as patched:
            patched.setattr(target, name, broken)
            assert (await house.say("Dim the lamps")).text == "I don't know how to do that yet."
    assert not house.asked
    assert (await house.say("Dim the lamps")).text == "Full local: Synthetic answer"
