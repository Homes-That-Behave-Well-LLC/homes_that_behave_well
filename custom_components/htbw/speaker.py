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

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .identity_fusion import (
    IDENTITY_BANDS,
    AssertionState,
    Condition,
    FusionPolicy,
    Purpose,
    PurposeRule,
    Source,
    SourceRule,
    fuse,
)
from .models import HTBWConfigEntry
from .policy_evaluation import CurrentIdentity, IdentityState
from .room_presence import REMEMBERED, device_observations, recognized_in
from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH
from .voice_comparison import VoiceComparison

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
