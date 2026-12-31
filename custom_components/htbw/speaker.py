"""Whose voice request it is: the voice and the devices together (WP-23, #165; DL-289, DL-293).

A voice device is signed in to nobody. What tells who speaks is how close the voice came to each
enrolled voiceprint and which devices a Person allowed are in that Place. Both go through the
Identity Fusion Function; this module only holds the policy and what follows from its answer.

- **The voice alone is never more than Moderate.** It may be a recording, and in a home with one
  voiceprint there is nobody to compare it with. Each of the Person's devices in the Place raises
  it by one level, and each that is somewhere else lowers it by one.
- **Never surer than the match itself**: a High match never gives Very High.
- **A voice that matched nobody well** leaves the devices alone to tell, up to Moderate, as
  before. When it clearly isn't the voice of the one Person whose devices are there, it is nobody.
- **Anything unclear is nobody**, and is treated as Guest.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from itertools import combinations
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .assist_setup import voices_compared
from .consent import ConsentState
from .identity_fusion import (
    IDENTITY_BANDS,
    AssertionState,
    Condition,
    FusionPolicy,
    Observation,
    Purpose,
    PurposeRule,
    Source,
    SourceRule,
    fuse,
)
from .models import HTBWConfigEntry
from .policy_evaluation import CurrentIdentity, IdentityState
from .room_presence import (
    REMEMBERED,
    Reading,
    best_readings,
    device_observations,
    devices_reach,
    recognized_in,
)
from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH
from .tracker_evidence import device_names, may_see_trackers
from .voice_comparison import VoiceComparison
from .voice_enrollment import voice_identity_consent

NO_MATCH = "no_match"
# The most each match can give, whatever else agrees. A lower match tells nobody apart.
_MOST = {"moderate": BAND_MODERATE, "high": BAND_HIGH, "very_high": BAND_VERY_HIGH}

# Engineering starting values, not measured in this home (DL-293; OD-16). A new version is a new
# decision.
SPEAKER_POLICY = FusionPolicy(
    version="speaker-1",
    bands={BAND_LOW: 1, BAND_MODERATE: 2, BAND_HIGH: 3, BAND_VERY_HIGH: 4},
    purposes={
        Purpose.SPEAKER_ATTRIBUTION: PurposeRule(
            minimum=1,
            separation=1,
            required=frozenset({Source.VOICE}),
            sources={
                Source.VOICE: SourceRule(
                    ceiling=4,
                    alone=2,
                    ages=((timedelta(minutes=2), 0),),
                    matches={NO_MATCH: 0, "low": 0, "moderate": 2, "high": 3, "very_high": 4},
                    degraded=1,
                ),
                Source.DEVICE: SourceRule(
                    ceiling=3,
                    alone=0,
                    ages=((timedelta(seconds=30), 0), (REMEMBERED, 2)),
                    # One its Person calls Low neither raises nor lowers: it is often elsewhere.
                    reliabilities={
                        BAND_LOW: 0,
                        BAND_MODERATE: 2,
                        BAND_HIGH: 3,
                        BAND_VERY_HIGH: 3,
                    },
                    degraded=2,
                    contradiction=1,
                ),
            },
        )
    },
)


@dataclass(frozen=True, slots=True)
class Speaker:
    """Who is speaking, and what told so. ``match`` is that Person's own voice match, if any."""

    identity: CurrentIdentity
    match: str | None = None
    devices: bool = False


def recognize_speaker(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    area_id: str | None,
    voice: VoiceComparison | None,
) -> Speaker:
    """Who is asking a voice device in this Area, from the voice and the allowed devices."""
    by_devices = recognized_in(hass, entry, area_id)
    compared = voice is not None and voice.reason is None
    if voice is None or not compared:
        return Speaker(by_devices, devices=by_devices.person_id is not None)
    if len(voice.speech) != 1:
        # Two voices in one request: whose it is can't be told.
        return Speaker(CurrentIdentity(IdentityState.AMBIGUOUS))
    (speech,) = voice.speech
    matches = {
        seen.person_id: seen.match
        for seen in speech
        if seen.condition is Condition.OBSERVED and seen.person_id and seen.match
    }
    if not any(match in _MOST for match in matches.values()):
        own = matches.get(by_devices.person_id or "")
        if by_devices.person_id is None or own == NO_MATCH:
            return Speaker(CurrentIdentity())
        return Speaker(by_devices, own, devices=True)
    devices = device_observations(hass, entry, area_id)
    answer = fuse(
        Purpose.SPEAKER_ATTRIBUTION,
        (*speech, *devices),
        policy=SPEAKER_POLICY,
        people=frozenset(matches),
        at=dt_util.utcnow(),
    )
    if answer.state is AssertionState.AMBIGUOUS:
        return Speaker(CurrentIdentity(IdentityState.AMBIGUOUS))
    if answer.person_id is None or answer.band is None:
        return Speaker(CurrentIdentity())
    match = matches[answer.person_id]
    if match == "moderate" and by_devices.person_id not in {None, *matches}:
        # The devices say it is somebody whose voice couldn't be compared, and the match is weak.
        return Speaker(CurrentIdentity(IdentityState.AMBIGUOUS))
    band = min(answer.band, _MOST[match], key=IDENTITY_BANDS.index)
    return Speaker(
        CurrentIdentity(IdentityState.KNOWN, answer.person_id, band),
        match,
        any(
            f.level and f.observation.source is Source.DEVICE and not f.observation.contradicts
            for f in answer.findings
            if f.observation.person_id == answer.person_id
        ),
    )


def _way(readings: tuple[Reading, ...], match: str | None, person_id: str) -> str | None:
    """How sure those devices in the Room, and a voice that matched this well, would make it."""
    at = dt_util.utcnow()
    if match is None:
        return devices_reach(list(readings), at)
    seen = [
        Observation(
            Source.VOICE,
            at,
            person_id=person_id,
            condition=Condition.OBSERVED,
            match=match,
            correlation="voice",
        ),
        *(
            Observation(
                Source.DEVICE,
                at,
                person_id=person_id,
                condition=Condition.OBSERVED,
                correlation=reading.group,
                reliability=reading.reliability,
            )
            for reading in readings
        ),
    ]
    band = fuse(
        Purpose.SPEAKER_ATTRIBUTION,
        seen,
        policy=SPEAKER_POLICY,
        people=frozenset({person_id}),
        at=at,
    ).band
    return min(band, _MOST[match], key=IDENTITY_BANDS.index) if band is not None else None


def voice_reach(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """What it takes for a voice request to be this Person's, level by level (DL-295).

    Every combination of up to two of their allowed devices and a voice match is tried against
    the rules a real request goes through, and the least that is enough is kept. ``level`` is
    the most they can reach with what is set up now. For them and their caretaker; None for
    anybody else, because it tells what they allowed.
    """
    if not may_see_trackers(hass, entry, user, person_id):
        return None
    evidence = entry.runtime_data.voice_evidence
    enrolled = (
        evidence is not None
        and person_id in evidence.current_voiceprints()
        and voice_identity_consent(entry, person_id) is ConsentState.GRANTED
    )
    compared = voices_compared(hass, entry)
    readings = best_readings(hass, entry, person_id)
    voices: tuple[str | None, ...] = (None, *_MOST)
    reached = [
        (IDENTITY_BANDS.index(band), voices.index(match), devices)
        for count in range(3)
        for devices in combinations(readings, count)
        for match in voices
        if (band := _way(devices, match, person_id)) is not None
    ]
    names = device_names(hass, entry, person_id)
    levels = []
    now = None
    for rank, level in enumerate(IDENTITY_BANDS):
        enough = [(voice, devices) for band, voice, devices in reached if band >= rank]
        least = [
            (voice, devices)
            for voice, devices in enough
            if not any(
                (other, fewer) != (voice, devices) and other <= voice and set(fewer) <= set(devices)
                for other, fewer in enough
            )
        ]
        if any(voice == 0 or (enrolled and compared) for voice, _ in least):
            now = level
        levels.append(
            {
                "level": level,
                "ways": [
                    {
                        "voice": voices[voice],
                        "devices": [names.get(d.entity_id, d.entity_id) for d in devices],
                    }
                    for voice, devices in least
                ],
            }
        )
    return {
        "level": now,
        "enrolled": enrolled,
        "compared": compared,
        "devices": bool(readings),
        "levels": levels,
    }
