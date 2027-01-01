"""Whose voice does this sound like: Identity's side of Contract C (WP-23, WP-91; DL-50, DL-147).

Asks the Voice Evidence App to compare one voice sample with every current Voiceprint and
turns its answer into observations for ``identity_fusion``. It decides nothing: a Match Level
is the App's own value, kept as reported, and never a confidence band.

Everyday requests reach it through ``stt`` (DL-293); ``speaker`` decides what the answer means.

The App is told an opaque request id, when the voice was heard, the household's language and the
sound, nothing else.
An answer is used whole or not at all: one that misses a Person, or that was made with another
encoder, is rejected and the App is asked for its state again. Somebody whose consent does not
stand is left out, also when it was withdrawn while the App was working.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import uuid4

from .consent import ConsentState
from .identity_fusion import Condition, Observation, Source
from .models import HTBWConfigEntry
from .voice_enrollment import voice_identity_consent
from .voice_evidence import VoiceEvidenceManager

MATCH_LEVELS = ("no_match", "low", "moderate", "high", "very_high")
QUALITY_ADEQUATE = "adequate"
QUALITY_DEGRADED = "degraded"
OUTCOME_NOTHING_USABLE = "no_usable_observation"
_OUTCOMES = {"unavailable", "incompatible", "comparison_failed", OUTCOME_NOTHING_USABLE}

REASON_NOT_AVAILABLE = "not_available"
REASON_NOBODY_ENROLLED = "nobody_enrolled"
REASON_NOT_SUPPORTED = "comparison_not_supported"
REASON_MALFORMED = "malformed_response"

# One voice is one confirmation, however many microphones or regions it was heard in (F2).
CORRELATION = "voice"


@dataclass(frozen=True, slots=True)
class VoiceComparison:
    """One group of observations for each stretch of speech; each is identified on its own.

    ``reason`` says why there is no comparison, and is None when there is one. ``request_id``
    names one the App answered, for a minute (DL-297).
    """

    speech: tuple[tuple[Observation, ...], ...]
    reason: str | None = None
    request_id: str | None = None


def _none(observed_at: datetime, reason: str, condition: Condition) -> VoiceComparison:
    seen = Observation(Source.VOICE, observed_at, condition=condition, correlation=CORRELATION)
    return VoiceComparison(((seen,),), reason)


def _levels(result: Any, people: frozenset[str]) -> tuple[dict[str, str], bool] | None:
    """One result's Match Levels and whether it was degraded; None unless it is complete."""
    if not isinstance(result, dict) or not isinstance(result.get("matches"), list):
        return None
    quality = result.get("observation_quality", QUALITY_ADEQUATE)
    levels: dict[str, str] = {}
    for match in result["matches"]:
        if not isinstance(match, dict):
            return None
        person_id, level = match.get("person_id"), match.get("match_level")
        if not isinstance(person_id, str) or person_id in levels or level not in MATCH_LEVELS:
            return None
        levels[person_id] = level
    if levels.keys() != people or quality not in (QUALITY_ADEQUATE, QUALITY_DEGRADED):
        return None
    return levels, quality == QUALITY_DEGRADED


async def async_compare_voice(
    entry: HTBWConfigEntry, sound: bytes, observed_at: datetime
) -> VoiceComparison:
    """What the voice in ``sound`` (raw 16 kHz 16-bit mono), heard at ``observed_at``, shows.

    Never raises for the App: without a usable answer it says that voice was unavailable, which
    is never evidence for or against anybody.
    """
    if observed_at.tzinfo is None:
        raise ValueError("observed_at needs a time zone")
    evidence: VoiceEvidenceManager | None = entry.runtime_data.voice_evidence

    def consenting(people: frozenset[str]) -> frozenset[str]:
        return frozenset(
            p for p in people if voice_identity_consent(entry, p) is ConsentState.GRANTED
        )

    def unavailable(reason: str) -> VoiceComparison:
        return _none(observed_at, reason, Condition.UNAVAILABLE)

    if evidence is None or evidence.reported_person_ids() is None or evidence.removal_in_progress:
        return unavailable(REASON_NOT_AVAILABLE)
    if not consenting(evidence.current_voiceprints()):
        return unavailable(REASON_NOBODY_ENROLLED)
    if not evidence.supports_comparison():
        return unavailable(REASON_NOT_SUPPORTED)

    request_id = uuid4().hex
    answer, reason = await evidence.async_compare(request_id, observed_at.isoformat(), sound)
    if answer is None:
        return unavailable(reason)
    # Read again: an enrollment, a deletion or a withdrawal may have happened meanwhile.
    people = evidence.current_voiceprints()
    status = evidence.status
    results, outcome = answer.get("results"), answer.get("outcome")
    if answer.get("request_id") != request_id or (results is None) is (outcome is None):
        return unavailable(REASON_MALFORMED)
    if outcome is not None:
        if outcome not in _OUTCOMES:
            return unavailable(REASON_MALFORMED)
        if outcome == OUTCOME_NOTHING_USABLE:
            return _none(observed_at, outcome, Condition.NOT_OBSERVED)
        return unavailable(outcome)
    read = [_levels(result, people) for result in results] if isinstance(results, list) else []
    complete = [levels for levels in read if levels is not None]
    if (
        not complete
        or len(complete) != len(read)
        or status is None
        or status.compatibility_id is None
        or answer.get("compatibility_id") != status.compatibility_id
    ):
        await evidence.async_refresh()
        return unavailable(REASON_MALFORMED)

    allowed = consenting(people)
    return VoiceComparison(
        tuple(
            tuple(
                Observation(
                    Source.VOICE,
                    observed_at,
                    person_id,
                    correlation=CORRELATION,
                    match=level,
                    degraded=degraded,
                )
                if person_id in allowed
                else Observation(
                    Source.VOICE,
                    observed_at,
                    person_id,
                    Condition.CONSENT_ABSENT,
                    correlation=CORRELATION,
                )
                for person_id, level in sorted(levels.items())
            )
            for levels, degraded in complete
        ),
        request_id=request_id,
    )
