"""Whose voice request it is: the voice and the devices together (WP-23, #165; DL-293).

Synthetic Match Levels and devices only; the comparison itself is tested in test_speech.
"""

# ruff: noqa: F811

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.util import dt as dt_util

from custom_components.htbw import conversation as assistant
from custom_components.htbw import room_presence
from custom_components.htbw.identity_fusion import Condition, Observation, Source
from custom_components.htbw.policy_evaluation import IdentityState
from custom_components.htbw.speaker import Speaker, recognize_speaker
from custom_components.htbw.stt import HeardVoice
from custom_components.htbw.voice_comparison import VoiceComparison

from .test_assist import ALEX, SAM, House, house  # noqa: F401
from .test_tracker_evidence import AREA_SENSOR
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
    """High needs both; the voice alone, or a match that is only Moderate, is never more."""
    assert _told(_who(heard, {SAM: match})) == (SAM, here, match, True)
    # Without the device's evidence: the voice alone.
    assert (await _allow(heard.sam, None, SAM))["success"]
    assert _told(_who(heard, {SAM: match})) == (SAM, alone, match, False)


async def test_a_device_elsewhere_speaks_against_it(heard: House) -> None:
    _move(heard, AREA_SENSOR, "Office")
    assert _told(_who(heard, {SAM: "very_high"})) == (SAM, "low", "very_high", False)


async def test_two_devices_never_pass_the_match(heard: House) -> None:
    _second(heard, SAM, "device_tracker.synthetic_watch")
    _move(heard, BAG_ROOM, "Den")
    assert (await _allow(heard.sam, "very_high", SAM, BAG))["success"]
    assert _who(heard, {SAM: "high"}).identity.band == "high"
    assert _who(heard, {SAM: "very_high"}).identity.band == "very_high"


async def test_without_a_clear_voice_the_devices_tell(heard: House) -> None:
    """As before, up to Moderate; not when it clearly isn't their voice."""
    assert _told(_who(heard, {SAM: "low"})) == (SAM, "moderate", "low", True)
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
