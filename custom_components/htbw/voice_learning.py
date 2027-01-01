"""Learning from everyday voice requests (WP-22, WP-91; DL-269, DL-297).

Off until the Person, or the caretaker who may enroll them, turns it on. The choice is part of
their voice consent and ends with it. A request then joins their voiceprint only when more than
the voice shows that they asked:

- the voice matched High or better, and a device of theirs is in the Place, so that the request
  is High or better;
- nobody else's allowed device is there.

BehavesWell only names the request. The App holds its voice numbers for a minute, checks the
match again, keeps the enrollment phrases and the newest 30 added, and never the sound. Nothing
here changes the answer to the request, or waits for it.
"""

from __future__ import annotations

from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .authorization import SubjectRelationship, subject_relationship
from .consent import (
    BASIS_CARETAKER,
    BASIS_SELF,
    ConsentError,
    ConsentState,
    learning_on,
    record_learning,
)
from .models import HTBWConfigEntry
from .person_lifecycle import async_commit_consent, confirmation_needed, read_consent
from .voice_comparison import VoiceComparison
from .voice_enrollment import acting_caretaker, voice_identity_consent
from .voice_evidence import VoiceEvidenceManager

ERR_LEARNING_UNAVAILABLE = "learning_unavailable"


def _available(entry: HTBWConfigEntry, person_id: str) -> VoiceEvidenceManager | None:
    """The App, while this Person is enrolled, their consent stands and it can learn."""
    evidence: VoiceEvidenceManager | None = entry.runtime_data.voice_evidence
    if (
        evidence is None
        or not evidence.supports_learning()
        or person_id not in evidence.current_voiceprints()
        or voice_identity_consent(entry, person_id) is not ConsentState.GRANTED
    ):
        return None
    return evidence


def _may_choose(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str, *, on: bool
) -> str | None:
    """The caretaker when one acts, else None; raises ``ConsentError`` for anybody else.

    The Person can always turn it off, also when a caretaker decides for them.
    """
    if not on and subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        return None
    return acting_caretaker(hass, entry, user, person_id)


def learning_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, bool] | None:
    """The choice as this user may see it; None while there is nothing to choose."""
    if _available(entry, person_id) is None:
        return None
    on = learning_on(read_consent(entry, person_id)[1])
    try:
        _may_choose(hass, entry, user, person_id, on=not on)
    except ConsentError:
        return {"on": on, "can_change": False}
    return {"on": on, "can_change": True}


async def async_save_learning(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str, on: bool
) -> None:
    """Turn it on or off for the Person. Raises ``ConsentError``."""
    _may_choose(hass, entry, user, person_id, on=on)
    if on and _available(entry, person_id) is None:
        raise ConsentError(ERR_LEARNING_UNAVAILABLE)
    at = dt_util.utcnow().isoformat()

    def _change(content: dict[str, Any]) -> None:
        # Again under the Store's lock: authority may have ended while the write waited.
        caretaker = _may_choose(hass, entry, user, person_id, on=on)
        record_learning(
            content,
            person_id,
            on=on,
            at=at,
            actor=user.id,
            basis=BASIS_SELF if caretaker is None else BASIS_CARETAKER,
        )

    await async_commit_consent(entry, _change)


def _wanted(entry: HTBWConfigEntry, person_id: str) -> VoiceEvidenceManager | None:
    record = read_consent(entry, person_id)[1]
    # After a restore, a choice turned off since the backup may be back: it waits to be confirmed.
    if not learning_on(record) or confirmation_needed(entry, record):
        return None
    return _available(entry, person_id)


async def _async_learn(entry: HTBWConfigEntry, person_id: str, request_id: str) -> None:
    evidence = _wanted(entry, person_id)
    # Nothing is learned while somebody enrolls, trains or deletes.
    if evidence is None or evidence.enrollment_lock.locked():
        return
    async with evidence.enrollment_lock:
        # It may have been turned off meanwhile.
        if (evidence := _wanted(entry, person_id)) is not None:
            await evidence.async_accuracy(
                "voiceprints/learn", {"person_id": person_id, "request_id": request_id}
            )


def learn_from(
    hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str, voice: VoiceComparison
) -> None:
    """Have the App add this request, in the background, if the Person chose that."""
    if voice.request_id is None or _wanted(entry, person_id) is None:
        return
    entry.async_create_background_task(
        hass, _async_learn(entry, person_id, voice.request_id), "htbw voice learning"
    )
