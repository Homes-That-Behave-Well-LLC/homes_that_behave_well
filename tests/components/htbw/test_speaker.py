"""Whose voice request it is: the voice and the devices together (WP-23, #165; DL-293).

Synthetic Match Levels and devices only; the comparison itself is tested in test_speech.
"""

# ruff: noqa: F811

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.util import dt as dt_util

from custom_components.htbw import conversation as assistant
from custom_components.htbw import room_presence, speaker
from custom_components.htbw.consent import ConsentState
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.identity_fusion import Condition, Observation, Source
from custom_components.htbw.policy_evaluation import IdentityState
from custom_components.htbw.speaker import Speaker, recognize_speaker
from custom_components.htbw.stt import HeardVoice
from custom_components.htbw.voice_comparison import VoiceComparison
from custom_components.htbw.websocket import COMMAND_OPERATIONAL_TRUST_GET

from .test_assist import ALEX, SAM, House, _ok, house  # noqa: F401
from .test_tracker_evidence import AREA_SENSOR, WATCH, _register
from .test_tracker_evidence import _choose as _allow
from .test_voice_recognition import BAG, BAG_ROOM, _move, _second, heard  # noqa: F401


def _voice(*stretches: dict[str, str], reason: str | None = None) -> VoiceComparison:
    now = dt_util.utcnow()
    return VoiceComparison(
        tuple(
            tuple(
                Observation(
                    Source.VOICE,
                    now,
                    person_id=person,
                    condition=Condition.OBSERVED,
                    match=match,
                    correlation="voice",
                )
                for person, match in matches.items()
            )
            for matches in stretches
        ),
        reason,
    )


def _who(house: House, *stretches: dict[str, str]) -> Speaker:
    return recognize_speaker(house.hass, house.entry, house.den, _voice(*stretches))


def _told(found: Speaker) -> tuple[Any, ...]:
    return found.identity.person_id, found.identity.band, found.match, found.devices


@pytest.mark.parametrize(
    ("match", "here", "alone"),
    [
        ("very_high", "high", "moderate"),
        ("high", "high", "moderate"),
        ("moderate", "moderate", "moderate"),
    ],
)
async def test_voice_and_a_device_agree(heard: House, match: str, here: str, alone: str) -> None:
    """High needs both; the voice alone, or a match that is only Moderate, is never more.

    The watch is rated High, so a Very High match with it is High too: 45 points.
    """
    assert _told(_who(heard, {SAM: match})) == (SAM, here, match, True)
    # Without the device's evidence: the voice alone.
    assert (await _allow(heard.sam, None, SAM))["success"]
    assert _told(_who(heard, {SAM: match})) == (SAM, alone, match, False)


async def test_a_device_elsewhere_speaks_against_it(heard: House) -> None:
    _move(heard, AREA_SENSOR, "Office")
    assert _told(_who(heard, {SAM: "very_high"})) == (SAM, "low", "very_high", False)


@pytest.mark.parametrize(
    ("watch", "bag", "level"),
    [
        ("very_high", "high", "very_high"),
        ("high", "moderate", "high"),
        ("high", "high", "moderate"),
        ("high", "very_high", "moderate"),
        ("low", "low", "moderate"),
    ],
)
async def test_devices_that_disagree_are_weighed(
    heard: House, watch: str, bag: str, level: str
) -> None:
    """One elsewhere lowers it only when it is as reliable as the best one in the Room.

    One called Low never does.
    """
    _second(heard, SAM, WATCH)
    _move(heard, BAG_ROOM, "Office")
    assert (await _allow(heard.sam, watch, SAM))["success"]
    assert (await _allow(heard.sam, bag, SAM, BAG))["success"]
    assert _told(_who(heard, {SAM: "very_high"})) == (SAM, level, "very_high", True)


@pytest.mark.parametrize(("detected", "level"), [("off", "high"), ("on", "moderate")])
async def test_a_device_in_an_empty_room_says_nothing(
    heard: House, monkeypatch: pytest.MonkeyPatch, detected: str, level: str
) -> None:
    """DL-296: left where nobody is, it neither lowers here nor tells anybody there."""
    _second(heard, SAM, WATCH)
    _move(heard, BAG_ROOM, "Office")
    assert (await _allow(heard.sam, "very_high", SAM, BAG))["success"]
    office = heard.hass.states.get(BAG_ROOM)
    assert office is not None
    room = office.attributes["area_id"]
    sensor = _register(heard.hass, "binary_sensor.office_presence", None)
    heard.hass.states.async_set(
        "binary_sensor.office_presence", detected, {"device_class": "occupancy"}
    )
    there = {f"place:{room}": [NamedResources("Presence", "occupancy", (sensor,))]}
    monkeypatch.setattr(
        room_presence, "subject_vocabulary", lambda *a: ("place", there.get(a[-1], []))
    )
    assert _told(_who(heard, {SAM: "very_high"})) == (SAM, level, "very_high", True)
    asked_there = recognize_speaker(heard.hass, heard.entry, room, None)
    assert asked_there.identity.person_id == (None if detected == "off" else SAM)


async def test_more_devices_never_pass_the_match(heard: House) -> None:
    _second(heard, SAM, "device_tracker.synthetic_watch")
    _move(heard, BAG_ROOM, "Den")
    assert (await _allow(heard.sam, "very_high", SAM, BAG))["success"]
    assert _who(heard, {SAM: "high"}).identity.band == "high"
    assert _who(heard, {SAM: "very_high"}).identity.band == "very_high"


async def test_without_a_clear_voice_the_devices_tell(heard: House) -> None:
    """Up to Moderate, and not when it clearly isn't their voice. A Low match stays Low (DL-296)."""
    assert _told(_who(heard, {SAM: "low"})) == (SAM, "low", "low", True)
    assert _told(_who(heard, {ALEX: "no_match"})) == (SAM, "moderate", None, True)
    assert _told(_who(heard, {SAM: "no_match"})) == (None, None, None, False)
    for voice in (None, _voice({}, reason="unavailable")):
        found = recognize_speaker(heard.hass, heard.entry, heard.den, voice)
        assert _told(found) == (SAM, "moderate", None, True)
    _move(heard, AREA_SENSOR, "Office")
    assert _who(heard, {SAM: "low"}).identity.person_id is None


async def test_unclear_is_nobody(heard: House) -> None:
    """Two alike, two speaking, or a weak match while only somebody else's devices are there."""
    unclear = (IdentityState.AMBIGUOUS, None)
    two = _who(heard, {SAM: "high"}, {SAM: "high"})
    assert (two.identity.state, two.identity.person_id) == unclear
    assert (await _allow(heard.sam, None, SAM))["success"]
    alike = _who(heard, {SAM: "high", ALEX: "high"})
    assert (alike.identity.state, alike.identity.person_id) == unclear
    assert (await _allow(heard.sam, "high", SAM))["success"]
    weak = _who(heard, {ALEX: "moderate"})
    assert (weak.identity.state, weak.identity.person_id) == unclear
    # A closer voice than that is theirs.
    assert _told(_who(heard, {ALEX: "high"})) == (ALEX, "moderate", "high", False)
    # The devices settle it between two alike.
    assert _who(heard, {SAM: "high", ALEX: "high"}).identity.person_id == SAM


async def test_unreadable_choices_leave_the_voice_alone(
    heard: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _broken(*_: Any) -> Any:
        raise ValueError("malformed")

    monkeypatch.setattr(room_presence, "_readings", _broken)
    assert _told(_who(heard, {SAM: "very_high"})) == (SAM, "moderate", "very_high", False)
    nowhere = recognize_speaker(heard.hass, heard.entry, None, _voice({SAM: "high"}))
    assert nowhere.identity.band == "moderate"


async def test_what_may_teach_a_voiceprint(heard: House, monkeypatch: pytest.MonkeyPatch) -> None:
    """DL-297: a close voice and their own device, with nobody else's device there."""
    taught: list[str] = []
    monkeypatch.setattr(assistant, "learn_from", lambda *a: taught.append(a[2]))
    assert _who(heard, {SAM: "high"}).clear
    assert not _who(heard, {SAM: "moderate"}).clear
    assert not _who(heard, {SAM: "low"}).clear
    assert not recognize_speaker(heard.hass, heard.entry, heard.den, None).clear

    async def _heard(_: Any) -> VoiceComparison:
        return _voice({SAM: "high"})

    monkeypatch.setattr(assistant, "async_heard_voice", _heard)
    await heard.say("Who am I?", None)
    assert taught == [SAM]
    _second(heard, ALEX)
    _move(heard, BAG_ROOM, "Den")
    assert (await _allow(heard.alex, "low", ALEX, BAG))["success"]
    found = _who(heard, {SAM: "high"})
    assert (found.identity.band, found.clear) == ("high", False), "answered, and not learned from"
    await heard.say("Who am I?", None)
    assert taught == [SAM]
    _move(heard, BAG_ROOM, "Office")
    assert (await _allow(heard.sam, None, SAM))["success"]
    assert not _who(heard, {SAM: "very_high"}).clear, "a voice alone"


async def test_who_am_i_says_how_well_the_voice_matched(
    heard: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only to the one it recognized, in words."""
    answer: list[VoiceComparison | None] = [None]

    async def _heard(_: Any) -> VoiceComparison | None:
        return answer[0]

    monkeypatch.setattr(assistant, "async_heard_voice", _heard)

    async def _ask(*stretches: dict[str, str]) -> str:
        answer[0] = _voice(*stretches)
        text: str = (await heard.say("Who am I?", None)).text
        return text

    assert await _ask({SAM: "very_high"}) == (
        "You're Sam. Your voice was a very high match, and you have a device in this room."
    )
    assert await _ask({SAM: "moderate"}) == (
        "You're probably Sam. Your voice was a moderate match, and you have a device in this room."
    )
    assert "Your voice was only a low match." in await _ask({SAM: "low"})
    assert await _ask({SAM: "no_match"}) == "I can't tell who's asking."
    assert (await _allow(heard.sam, None, SAM))["success"]
    assert await _ask({SAM: "high"}) == "You're probably Sam. Your voice was a high match."
    # Signed in, the voice is never asked about.
    assert "match" not in (await heard.say("Who am I?")).text


async def test_the_words_lead_the_assistant_to_the_voice(heard: House) -> None:
    """BW-REQ-2600: the whole way from the words heard to who is asking, once."""

    async def _compared() -> VoiceComparison:
        return _voice({SAM: "very_high"})

    def _hears(words: str) -> None:
        task = heard.hass.async_create_task(_compared())
        heard.entry.runtime_data.heard_voices.append(HeardVoice(words, dt_util.utcnow(), task))

    _hears("Who am I?")
    assert "very high match" in (await heard.say("Who am I?", None)).text
    assert "match" not in (await heard.say("Who am I?", None)).text
    # Said by somebody signed in: not theirs to use, and not left for the next one.
    _hears("Who am I?")
    await heard.say("Who am I?")
    assert not heard.entry.runtime_data.heard_voices


async def test_the_most_a_voice_request_can_reach(
    heard: House, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-295: by the same rules as a request, with what this Person has now."""
    enrolled, compared = [False], [False]
    evidence = heard.entry.runtime_data.voice_evidence
    monkeypatch.setattr(
        evidence, "current_voiceprints", lambda: frozenset({SAM} if enrolled[0] else ())
    )
    monkeypatch.setattr(speaker, "voices_compared", lambda *_: compared[0])
    monkeypatch.setattr(speaker, "voice_identity_consent", lambda *_: ConsentState.GRANTED)

    def _reach(who: str = "sam") -> dict[str, Any] | None:
        return speaker.voice_reach(heard.hass, heard.entry, heard.users[who], SAM)

    def _level() -> str | None:
        found = _reach()
        assert found is not None
        level: str | None = found["level"]
        return level

    # Also while the device is elsewhere: it is about what could be, not what is.
    _move(heard, AREA_SENSOR, "Office")
    found = _reach()
    assert found is not None
    assert (found["level"], found["enrolled"], found["compared"]) == ("moderate", False, False)
    ways = {row["level"]: row["ways"] for row in found["levels"]}
    assert ways["moderate"] == [
        {"voice": "moderate", "devices": []},
        {"voice": None, "devices": ["Watch"]},
    ], "either is enough"
    assert ways["high"] == [{"voice": "high", "devices": ["Watch"]}], "both, in their own words"
    assert ways["very_high"] == [], "the watch is rated High"
    enrolled[0] = True
    assert _level() == "moderate", "enrolled, but voices are not compared"
    compared[0] = True
    assert _level() == "high"
    _second(heard, SAM, WATCH)
    _move(heard, BAG_ROOM, "Office")
    assert (await _allow(heard.sam, "very_high", SAM, BAG))["success"]
    assert _level() == "very_high", "one rated Very High is enough"
    for tracker in (WATCH, BAG):
        assert (await _allow(heard.sam, None, SAM, tracker))["success"]
    assert _level() == "moderate", "a voice alone"
    enrolled[0] = False
    found = _reach()
    assert found is not None
    assert (found["level"], found["devices"]) == (None, False)
    assert [len(row["ways"]) for row in found["levels"]] == [1, 1, 0, 0]
    assert _reach("alex") is None, "nobody else is told"


async def test_a_seldom_carried_device_reaches_less(heard: House) -> None:
    assert (await _allow(heard.sam, "low", SAM))["success"]
    found = speaker.voice_reach(heard.hass, heard.entry, heard.users["sam"], SAM)
    assert found is not None
    assert found["level"] == "low"
    who = recognize_speaker(heard.hass, heard.entry, heard.den, None)
    assert who.identity.band == "low", "as a real request"


async def test_it_comes_with_what_is_asked_of_them(heard: House) -> None:
    ask = {"type": COMMAND_OPERATIONAL_TRUST_GET, "subject": f"person:{SAM}"}
    seen = await _ok(heard.sam, ask)
    assert ("reach" in seen) == bool(seen["entries"])
    assert "reach" not in await _ok(heard.alex, ask)


@pytest.mark.parametrize(
    ("stretches", "reason", "why"),
    [
        ((), "nobody_enrolled", "nobody_enrolled"),
        ((), "no_usable_observation", "too_little_speech"),
        ((), "not_available", "no_comparison"),
        (({},), None, "no_match"),
        (({ALEX: "high"}, {SAM: "high"}), None, "two_voices"),
    ],
)
async def test_why_nobody_is_known_is_told(
    house: House, stretches: tuple[dict[str, str], ...], reason: str | None, why: str
) -> None:
    """DL-307: what was missing, and never who it might have been."""
    found = recognize_speaker(house.hass, house.entry, house.den, _voice(*stretches, reason=reason))
    assert (found.identity.person_id, found.why) == (None, why)
