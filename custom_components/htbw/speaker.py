"""Whose voice request it is: the voice and the devices together (WP-23, #165; DL-289, DL-293).

A voice device is signed in to nobody. What tells who speaks is how close the voice came to each
enrolled voiceprint and which devices a Person allowed are in that Place. ``evidence_points``
says how sure the two together make it (DL-296); this module says whose request it is.

- **The surest Person is it**; two alike are nobody.
- **A voice that matched nobody** leaves the devices alone to tell, up to Moderate. When it
  clearly isn't the voice of the one Person whose devices are there, it is nobody.
- **A weak match is nobody** while the devices say it is somebody whose voice can't be compared.
- **Anything unclear is nobody**, and is treated as Guest.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .assist_setup import voices_compared
from .consent import ConsentState
from .evidence_points import POINTS, points, request_level
from .identity_fusion import IDENTITY_BANDS, Condition
from .models import HTBWConfigEntry
from .policy_evaluation import CurrentIdentity, IdentityState
from .room_presence import (
    DevicesSeen,
    Reading,
    best_readings,
    devices_seen,
    told_by_devices,
)
from .security_levels import BAND_LOW, BAND_MODERATE
from .tracker_evidence import device_names, may_see_trackers
from .voice_comparison import OUTCOME_NOTHING_USABLE, REASON_NOBODY_ENROLLED, VoiceComparison
from .voice_enrollment import voice_identity_consent

_WEAK = frozenset({BAND_LOW, BAND_MODERATE})
WHY_NO_COMPARISON = "no_comparison"
WHY_NOBODY_ENROLLED = "nobody_enrolled"
WHY_TOO_LITTLE = "too_little_speech"
WHY_NO_MATCH = "no_match"
WHY_TWO_VOICES = "two_voices"
WHY_TWO_PEOPLE = "two_people"
_WHY = {
    REASON_NOBODY_ENROLLED: WHY_NOBODY_ENROLLED,
    OUTCOME_NOTHING_USABLE: WHY_TOO_LITTLE,
}


@dataclass(frozen=True, slots=True)
class Speaker:
    """Who is speaking, and what told so. ``match`` is that Person's own voice match, if any.

    ``clear``: High or better by a close voice and their own device, with nobody else's device
    there, so the request may teach their voiceprint (DL-297).
    ``why`` says what was missing while nobody is known (DL-307).
    """

    identity: CurrentIdentity
    match: str | None = None
    devices: bool = False
    clear: bool = False
    why: str | None = None


def recognize_speaker(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    area_id: str | None,
    voice: VoiceComparison | None,
) -> Speaker:
    """Who is asking a voice device in this Area, from the voice and the allowed devices."""
    devices = devices_seen(hass, entry, area_id)
    by_devices = told_by_devices(devices)
    if voice is None or voice.reason is not None:
        known = by_devices.person_id is not None
        why = _WHY.get((voice.reason or "") if voice is not None else "", WHY_NO_COMPARISON)
        if by_devices.state is IdentityState.AMBIGUOUS:
            why = WHY_TWO_PEOPLE
        return Speaker(by_devices, devices=known, why=None if known else why)
    if len(voice.speech) != 1:
        # Two voices in one request: whose it is can't be told.
        return Speaker(CurrentIdentity(IdentityState.AMBIGUOUS), why=WHY_TWO_VOICES)
    matches = {
        seen.person_id: (seen.match, points(seen.match, fewer=int(seen.degraded)))
        for seen in voice.speech[0]
        if seen.condition is Condition.OBSERVED and seen.person_id and seen.match
    }
    found = {}
    for person_id, (_, matched) in matches.items():
        theirs = devices.get(person_id, DevicesSeen())
        if matched and (band := request_level(matched, theirs.here, theirs.elsewhere)):
            found[person_id] = band
    if not found:
        if by_devices.person_id is None or by_devices.person_id in matches:
            return Speaker(CurrentIdentity(), why=WHY_NO_MATCH)
        return Speaker(by_devices, devices=True)
    best = max(found.values(), key=IDENTITY_BANDS.index)
    surest = [person_id for person_id, band in found.items() if band == best]
    match = matches[surest[0]][0]
    others = by_devices.person_id not in {None, *matches} or (
        match == BAND_LOW and by_devices.state is IdentityState.AMBIGUOUS
    )
    if len(surest) > 1 or (match in _WEAK and others):
        return Speaker(CurrentIdentity(IdentityState.AMBIGUOUS), why=WHY_TWO_PEOPLE)
    present = {person_id for person_id, theirs in devices.items() if theirs.here}
    return Speaker(
        CurrentIdentity(IdentityState.KNOWN, surest[0], best),
        match,
        surest[0] in present,
        # High needs both a close voice and a device of theirs.
        clear=best not in _WEAK and present == {surest[0]},
    )


def _way(readings: tuple[Reading, ...], match: str | None) -> str | None:
    """How sure the best of those devices in the Room, and a voice that matched so, make it."""
    return request_level(
        points(match), max((points(reading.reliability) for reading in readings), default=0)
    )


def voice_reach(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """What it takes for a voice request to be this Person's, level by level (DL-295).

    Each of their allowed devices, or none, is tried with each voice match against the rules a
    real request goes through, and the least that is enough is kept. ``level`` is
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
    voices: tuple[str | None, ...] = (None, *POINTS)
    reached = [
        (IDENTITY_BANDS.index(band), voices.index(match), devices)
        for count in range(2)
        for devices in combinations(readings, count)
        for match in voices
        if (band := _way(devices, match)) is not None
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
