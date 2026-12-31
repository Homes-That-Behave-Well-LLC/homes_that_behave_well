"""The household voice accuracy test (WP-91, #164; DL-268, DL-270).

A Person who has a voiceprint reads everyday commands to a voice assistant, near it and across
the Room, and the App says how often it told them apart from everyone else enrolled.

Only the Person, or the caretaker who may enroll them, can run it, and only after agreeing for
that Person: the first screen says the assistant's speech-to-text service hears the commands
too. ``voice_assistant_capture`` records each one, which ends at speech-to-text, so none is ever
carried out. The sound goes to the App once and is not kept here or there. The App keeps the
results and answers with counts; nothing is stored in Home Assistant.

Agreement is for this run of Home Assistant and is never consent to anything else.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .consent import ConsentError, ConsentState
from .models import HTBWConfigEntry
from .person_lifecycle import forget_accuracy_agreement
from .voice_assistant_capture import (
    ERR_ASSISTANT_UNAVAILABLE,
    CaptureError,
    assistants,
    async_record,
)
from .voice_enrollment import (
    EnrollmentBlocker,
    acting_caretaker,
    household_enrollment_blocker,
    voice_identity_consent,
)
from .voice_evidence import VoiceEvidenceManager

# The commands themselves are the page's (``voice-accuracy-dialog.js``): the first ten are
# short, the rest longer.
COMMAND_COUNT = 20
SHORT_COMMANDS = 10
DISTANCES = ("near", "far")
PROMPT = "Read the command now."
# "Stop the music" takes about this long; less is the start of a command, not a whole one.
MIN_SECONDS = 0.5

ERR_NOT_AGREED = "accuracy_not_agreed"
ERR_NOT_ENROLLED = "accuracy_not_enrolled"
ERR_INVALID_COMMAND = "accuracy_invalid_command"
ERR_FAILED = "accuracy_failed"
BLOCKER_NO_ASSISTANT = "no_assistant"

_GROUP_COUNTS = ("tested", "compared", "right")


def _blocker(entry: HTBWConfigEntry, person_id: str) -> str | None:
    """Why the Person can't be tested now, whoever is asking."""
    if (household := household_enrollment_blocker(entry)) is not None:
        return household.value
    if voice_identity_consent(entry, person_id) is not ConsentState.GRANTED:
        return EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    evidence: VoiceEvidenceManager = entry.runtime_data.voice_evidence
    if not evidence.voiceprint_exists(person_id):
        return ERR_NOT_ENROLLED
    if not evidence.supports_accuracy_test():
        return EnrollmentBlocker.APP_UPDATE_NEEDED.value
    return None


def accuracy_offer(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """The test as this user may start it; None when it isn't theirs or no one is enrolled."""
    try:
        acting_caretaker(hass, entry, user, person_id)
    except ConsentError:
        return None
    evidence: VoiceEvidenceManager | None = entry.runtime_data.voice_evidence
    if evidence is None or not evidence.voiceprint_exists(person_id):
        return None
    blocker = _blocker(entry, person_id)
    found = assistants(hass, user) if blocker is None else []
    if blocker is None and not found:
        blocker = BLOCKER_NO_ASSISTANT
    return {
        "available": blocker is None,
        "blocker": blocker,
        # Nobody else is enrolled: the test could compare this voice with no one.
        "alone": not any(
            evidence.voiceprint_exists(other)
            for other in evidence.reported_person_ids() or ()
            if other != person_id
        ),
        "assistants": [{"entity_id": a.entity_id, "name": a.name, "area": a.area} for a in found],
    }


@asynccontextmanager
async def _ready(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> AsyncIterator[VoiceEvidenceManager]:
    """The App, ready to test this Person for this user, against its current report."""
    acting_caretaker(hass, entry, user, person_id)
    evidence: VoiceEvidenceManager | None = entry.runtime_data.voice_evidence
    if evidence is None:
        raise ConsentError(EnrollmentBlocker.APP_NOT_INSTALLED.value)
    async with evidence.enrollment_lock:
        await evidence.async_refresh()
        acting_caretaker(hass, entry, user, person_id)
        if (blocker := _blocker(entry, person_id)) is not None:
            raise ConsentError(blocker)
        yield evidence


async def _call(
    evidence: VoiceEvidenceManager, path: str = "", body: dict[str, Any] | None = None
) -> dict[str, Any]:
    payload, reason = await evidence.async_accuracy(path, body)
    if payload is None:
        raise ConsentError(f"{ERR_FAILED}_{reason}")
    return payload


def _expect(payload: dict[str, Any], person_id: str, outcome: str) -> None:
    """Success only on the App's explicit answer for the same Person."""
    if payload.get("person_id") != person_id:
        raise ConsentError(f"{ERR_FAILED}_malformed_response")
    if payload.get("outcome") != outcome:
        raise ConsentError(f"{ERR_FAILED}_{payload.get('reason_code') or 'unknown'}")


async def _results(evidence: VoiceEvidenceManager, person_id: str) -> dict[str, Any]:
    """This Person's counts and which commands they have read; never anyone else's."""
    payload = await _call(evidence)
    if payload.get("outcome") != "reported":
        raise ConsentError(f"{ERR_FAILED}_{payload.get('reason_code') or 'unknown'}")
    try:
        own = next(p for p in payload["people"] if p["person_id"] == person_id)
        return {
            "read": [
                {"command": int(r["command"]), "distance": str(r["distance"])} for r in own["read"]
            ],
            "groups": [
                {
                    "distance": str(g["distance"]),
                    "length": str(g["length"]),
                    **{count: int(g[count]) for count in _GROUP_COUNTS},
                }
                for g in own["groups"]
            ],
        }
    except (KeyError, StopIteration, TypeError, ValueError) as err:
        raise ConsentError(f"{ERR_FAILED}_malformed_response") from err


async def async_agree(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """Take part in the test; answers with what was read before."""
    async with _ready(hass, entry, user, person_id) as evidence:
        results = await _results(evidence, person_id)
    entry.runtime_data.accuracy_agreed.add((user.id, person_id))
    return results


async def async_results(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    async with _ready(hass, entry, user, person_id) as evidence:
        return await _results(evidence, person_id)


async def async_test_command(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    command: int,
    distance: str,
    entity_id: str,
) -> None:
    """Have the assistant record one command, and the App score it."""
    acting_caretaker(hass, entry, user, person_id)
    if not 0 <= command < COMMAND_COUNT or distance not in DISTANCES:
        raise ConsentError(ERR_INVALID_COMMAND)
    agreed = entry.runtime_data.accuracy_agreed
    if (user.id, person_id) not in agreed:
        raise ConsentError(ERR_NOT_AGREED)
    # Everything is checked before anything listens, and again before the sound goes anywhere.
    async with _ready(hass, entry, user, person_id):
        pass
    assistant = next((a for a in assistants(hass, user) if a.entity_id == entity_id), None)
    if assistant is None:
        raise ConsentError(ERR_ASSISTANT_UNAVAILABLE)
    try:
        sound = await async_record(hass, user, assistant, PROMPT, MIN_SECONDS)
    except CaptureError as err:
        raise ConsentError(err.code) from err
    async with _ready(hass, entry, user, person_id) as evidence:
        if (user.id, person_id) not in agreed:
            raise ConsentError(ERR_NOT_AGREED)
        length = "short" if command < SHORT_COMMANDS else "longer"
        payload = await evidence.async_score_accuracy(person_id, command, distance, length, sound)
        if payload[0] is None:
            raise ConsentError(f"{ERR_FAILED}_{payload[1]}")
        _expect(payload[0], person_id, "scored")


async def async_forget_results(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> None:
    """Delete the Person's results and end their agreement; the voiceprint stays."""
    async with _ready(hass, entry, user, person_id) as evidence:
        payload = await _call(evidence, "/delete", {"person_id": person_id})
        _expect(payload, person_id, "deleted")
    forget_accuracy_agreement(entry, person_id)
