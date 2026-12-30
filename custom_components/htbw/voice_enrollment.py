"""Voice Enrollment readiness gate (Issue #212 item 5; #209 provisioning chain).

Enroll Voice is available for a Person only when every prerequisite holds, in this
accepted order (#209 "Voice Identity capability provisioning and lifecycle"):

1. External Storage is configured, then healthy and writable (DL-151, #211).
2. Household Voice Identity is enabled (DL-151 SS2.3, placed by DL-148 SS8).
3. The Voice Evidence App is installed and discovered, reachable, authenticated, and
   speaks a compatible Contract A (#162, identity-contract.md Contract A).
4. The App is ready: its Voice Identity storage is attached, and its model and encoder
   are ready.
5. The Person's Voice Identity consent is granted (DL-56; I3).
6. No deletion of the Person's voice data is still outstanding (Contract D; I1).
7. No Voiceprint exists for that Person (DL-144; I1).

The first unmet prerequisite is the single, named reason enrollment is unavailable;
reasons are never collapsed into one generic failure (DL-41).

**Consent fails closed.** Consent is read from the Person's DL-56 record in
``htbw.trust`` (``consent.py``, WP-21, Issue #225). An absent record, or a trust Store
that cannot be read, is :attr:`ConsentState.NOT_GIVEN`: never authorization.

**Enrollment** (WP-22, #163; DL-263). Going through enrollment is what gives consent:
``enrollment_offer`` says whether this signed-in user may start, leaving out only the consent
the first screen asks for. ``async_enroll`` takes the ten recordings the Person made, checks
every prerequisite again, consent included, and hands them to the App (Contract B). They are
held in memory only and never kept or logged here (DL-43).

**Finishing later** (DL-264). While the household keeps recordings, ``async_save_phrase`` hands
each phrase to the App as it is recorded, and the App keeps an unfinished enrollment for 30
days. The Person or their caretaker carries on from there; each step asks again who they are.
Otherwise nothing is saved and all ten are recorded in one sitting.

**Recording through a voice assistant** (DL-267). ``async_capture_phrase`` has a household voice
assistant record a phrase, once consent stands. The page gets a token for it, never the sound,
and hands that back where a browser recording would go; everything after is the same.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .authorization import SubjectRelationship, subject_relationship
from .consent import (
    ACTING_CARETAKER,
    ACTING_SELF,
    CHANNEL_BROWSER,
    CHANNEL_VOICE_ASSISTANT,
    ConsentDecision,
    ConsentError,
    ConsentState,
    current_state,
    microphone_name,
)
from .const import ExternalStorageOutcome, VoiceEvidenceOutcome
from .models import HTBWConfigEntry
from .person_lifecycle import (
    ERR_CARETAKER_REQUIRED,
    async_record_capture,
    confirmation_needed,
    consent_paused,
    delegated_authority,
    read_consent,
    self_consent_blocked,
)
from .voice_assistant_capture import (
    ERR_ASSISTANT_UNAVAILABLE,
    MIN_SECONDS,
    CaptureError,
    HeldPhrase,
    assistants,
    async_record,
    phrase_prompt,
)
from .voice_evidence import VoiceEvidenceManager, voice_identity_enabled

__all__ = ["ConsentState", "EnrollmentBlocker", "EnrollmentReadiness"]


class EnrollmentBlocker(StrEnum):
    """Why Enroll Voice is unavailable: one value per prerequisite, in gate order."""

    EXTERNAL_STORAGE_NOT_CONFIGURED = "external_storage_not_configured"
    EXTERNAL_STORAGE_UNHEALTHY = "external_storage_unhealthy"
    VOICE_IDENTITY_DISABLED = "voice_identity_disabled"
    APP_NOT_INSTALLED = "app_not_installed"
    APP_UNREACHABLE = "app_unreachable"
    APP_AUTHENTICATION_FAILED = "app_authentication_failed"
    APP_INCOMPATIBLE = "app_incompatible"
    APP_UPDATE_NEEDED = "app_update_needed"
    RETENTION_PENDING = "retention_pending"
    APP_EXTERNAL_STORAGE_UNAVAILABLE = "app_external_storage_unavailable"
    APP_NOT_READY = "app_not_ready"
    MODEL_UNAVAILABLE = "model_unavailable"
    ENCODER_UNAVAILABLE = "encoder_unavailable"
    CARETAKER_REQUIRED = "caretaker_required"
    CONSENT_NOT_GRANTED = "consent_not_granted"
    CONSENT_UNCONFIRMED = "consent_unconfirmed"
    DELETION_PENDING = "deletion_pending"
    VOICEPRINT_EXISTS = "voiceprint_exists"


# Exactly ten recordings (I8). The bounds keep out an empty or runaway recording; they are
# not a measure of whether a voice can be recognized, which is the App's (DL-36).
RECORDING_COUNT = 10
_BYTES_PER_SECOND = 16000 * 2
MIN_RECORDING_BYTES = _BYTES_PER_SECOND
MAX_RECORDING_BYTES = 20 * _BYTES_PER_SECOND + 2
ERR_INVALID_RECORDINGS = "invalid_recordings"
ERR_ENROLLMENT_FAILED = "enrollment_failed"
REASON_NOT_KEPT = "recordings_not_kept"


# Voice Evidence outcome -> the prerequisite it leaves unmet. AVAILABLE is absent.
_APP_BLOCKERS: dict[VoiceEvidenceOutcome, EnrollmentBlocker] = {
    VoiceEvidenceOutcome.NOT_CONFIGURED: EnrollmentBlocker.APP_NOT_INSTALLED,
    VoiceEvidenceOutcome.UNREACHABLE: EnrollmentBlocker.APP_UNREACHABLE,
    VoiceEvidenceOutcome.AUTHENTICATION_FAILED: EnrollmentBlocker.APP_AUTHENTICATION_FAILED,
    VoiceEvidenceOutcome.INCOMPATIBLE: EnrollmentBlocker.APP_INCOMPATIBLE,
    VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE: (
        EnrollmentBlocker.APP_EXTERNAL_STORAGE_UNAVAILABLE
    ),
    VoiceEvidenceOutcome.NOT_READY: EnrollmentBlocker.APP_NOT_READY,
    VoiceEvidenceOutcome.APP_UNAVAILABLE: EnrollmentBlocker.APP_NOT_READY,
    VoiceEvidenceOutcome.MODEL_UNAVAILABLE: EnrollmentBlocker.MODEL_UNAVAILABLE,
    VoiceEvidenceOutcome.ENCODER_UNAVAILABLE: EnrollmentBlocker.ENCODER_UNAVAILABLE,
}


@dataclass(frozen=True, slots=True)
class EnrollmentReadiness:
    """Result of the gate: available, or the first unmet prerequisite."""

    blocker: EnrollmentBlocker | None

    @property
    def available(self) -> bool:
        return self.blocker is None


def household_blocker(
    *,
    external_storage: ExternalStorageOutcome,
    voice_identity_enabled: bool,
    voice_evidence: VoiceEvidenceOutcome,
) -> EnrollmentBlocker | None:
    """Prerequisites 1-4, which are the same for every Person. Pure."""
    if external_storage is ExternalStorageOutcome.NOT_CONFIGURED:
        return EnrollmentBlocker.EXTERNAL_STORAGE_NOT_CONFIGURED
    if external_storage is not ExternalStorageOutcome.AVAILABLE:
        return EnrollmentBlocker.EXTERNAL_STORAGE_UNHEALTHY
    if not voice_identity_enabled:
        return EnrollmentBlocker.VOICE_IDENTITY_DISABLED
    return _APP_BLOCKERS.get(voice_evidence)


def evaluate_enrollment_readiness(
    *,
    external_storage: ExternalStorageOutcome,
    voice_identity_enabled: bool,
    voice_evidence: VoiceEvidenceOutcome,
    consent: ConsentState,
    voiceprint_exists: bool | None,
    deletion_outstanding: bool = False,
    caretaker_required: bool = False,
    consent_unconfirmed: bool = False,
) -> EnrollmentReadiness:
    """Apply the full prerequisite chain. Pure: no I/O and no side effects.

    ``voiceprint_exists`` is the App-authoritative Contract A answer; ``None``
    (unknown) is possible only while the App is not available, and that case is
    already blocked by the App prerequisites (Contract A: never infer absence).
    """
    blocker = household_blocker(
        external_storage=external_storage,
        voice_identity_enabled=voice_identity_enabled,
        voice_evidence=voice_evidence,
    )
    if blocker is not None:
        return EnrollmentReadiness(blocker)
    if caretaker_required:
        # A Person who requires a caretaker is enrolled only with a caretaker's
        # authorization (DL-231), which needs a DL-57 grant that does not exist yet:
        # their own consent alone never opens enrollment.
        return EnrollmentReadiness(EnrollmentBlocker.CARETAKER_REQUIRED)
    if consent_unconfirmed:
        # Restored consent never permits a new Voiceprint until given anew (DL-190). Asked
        # first: a consent paused after a restore reads as not given.
        return EnrollmentReadiness(EnrollmentBlocker.CONSENT_UNCONFIRMED)
    if consent is not ConsentState.GRANTED:
        return EnrollmentReadiness(EnrollmentBlocker.CONSENT_NOT_GRANTED)
    if deletion_outstanding:
        # Re-enrollment only after deletion is confirmed (Contract D; I1).
        return EnrollmentReadiness(EnrollmentBlocker.DELETION_PENDING)
    if voiceprint_exists is not False:
        return EnrollmentReadiness(EnrollmentBlocker.VOICEPRINT_EXISTS)
    return EnrollmentReadiness(None)


def voice_identity_consent(entry: HTBWConfigEntry, person_id: str) -> ConsentState:
    """Return the Person's DL-56 Voice Identity consent state. Fails closed.

    Read from the Person's record in ``htbw.trust``. No record, a trust Store that cannot be
    read, or a consent paused after a restore is NOT_GIVEN: nothing here may be read as
    authorization.
    """
    available, record = read_consent(entry, person_id)
    if not available or consent_paused(entry, record):
        return ConsentState.NOT_GIVEN
    return current_state(record)


def _runtime_outcomes(
    entry: HTBWConfigEntry,
) -> tuple[ExternalStorageOutcome, VoiceEvidenceOutcome, Any]:
    runtime = getattr(entry, "runtime_data", None)
    storage = getattr(runtime, "external_storage", None)
    evidence = getattr(runtime, "voice_evidence", None)
    return (
        storage.outcome if storage is not None else ExternalStorageOutcome.NOT_CONFIGURED,
        evidence.outcome if evidence is not None else VoiceEvidenceOutcome.NOT_CONFIGURED,
        evidence,
    )


def _voice_identity_usable(entry: HTBWConfigEntry) -> bool:
    """Enabled, and not in the middle of its governed removal (WP-13, #232)."""
    evidence = getattr(getattr(entry, "runtime_data", None), "voice_evidence", None)
    return voice_identity_enabled(entry) and not getattr(evidence, "removal_in_progress", False)


def household_enrollment_blocker(entry: HTBWConfigEntry) -> EnrollmentBlocker | None:
    """The first unmet household-wide prerequisite, from current runtime state."""
    storage_outcome, evidence_outcome, _ = _runtime_outcomes(entry)
    return household_blocker(
        external_storage=storage_outcome,
        voice_identity_enabled=_voice_identity_usable(entry),
        voice_evidence=evidence_outcome,
    )


def enrollment_readiness(entry: HTBWConfigEntry, person_id: str) -> EnrollmentReadiness:
    """Evaluate Enroll Voice availability for ``person_id`` from current runtime state."""
    storage_outcome, evidence_outcome, evidence = _runtime_outcomes(entry)
    available, record = read_consent(entry, person_id)
    return evaluate_enrollment_readiness(
        external_storage=storage_outcome,
        voice_identity_enabled=_voice_identity_usable(entry),
        voice_evidence=evidence_outcome,
        consent=current_state(record) if available else ConsentState.NOT_GIVEN,
        voiceprint_exists=(evidence.voiceprint_exists(person_id) if evidence is not None else None),
        deletion_outstanding=record is not None and record.deletion_outstanding,
        caretaker_required=self_consent_blocked(entry, person_id),
        consent_unconfirmed=confirmation_needed(entry, record),
    )


@dataclass(frozen=True, slots=True)
class EnrollmentOffer:
    """What the Voice Enrollment button is for this user, and why it can't be used."""

    allowed: bool
    blocker: EnrollmentBlocker | None

    @property
    def available(self) -> bool:
        return self.allowed and self.blocker is None


def acting_caretaker(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> str | None:
    """The caretaker's Person when the user acts as one, None for the Person themselves.

    Anyone else is refused.

    Enrolling is the consent the caretaker is responsible for (DL-235, DL-245), so it needs
    the same current authority as giving it. Administrator status is never consulted.
    """
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        if self_consent_blocked(entry, person_id):
            raise ConsentError(ERR_CARETAKER_REQUIRED)
        return None
    return delegated_authority(hass, entry, user, person_id, ConsentDecision.GRANT).caretaker_id


def _app_blocker(entry: HTBWConfigEntry) -> EnrollmentBlocker | None:
    """What an available App still lacks: enrollment itself, or the recordings choice."""
    evidence = _runtime_outcomes(entry)[2]
    if evidence is None or not evidence.supports_enrollment():
        return EnrollmentBlocker.APP_UPDATE_NEEDED
    return None if evidence.retention_applied() else EnrollmentBlocker.RETENTION_PENDING


def enrollment_offer(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> EnrollmentOffer:
    """Whether this user may start enrolling the Person now (DL-187 clause 3, DL-245).

    Consent is the first step of enrolling, so its absence doesn't stop it starting; an
    unreadable consent record does, because it couldn't be recorded.
    """
    try:
        acting_caretaker(hass, entry, user, person_id)
    except ConsentError as err:
        required = err.code == ERR_CARETAKER_REQUIRED
        return EnrollmentOffer(False, EnrollmentBlocker.CARETAKER_REQUIRED if required else None)
    storage_outcome, evidence_outcome, evidence = _runtime_outcomes(entry)
    available, record = read_consent(entry, person_id)
    blocker = evaluate_enrollment_readiness(
        external_storage=storage_outcome,
        voice_identity_enabled=_voice_identity_usable(entry),
        voice_evidence=evidence_outcome,
        consent=ConsentState.GRANTED if available else ConsentState.NOT_GIVEN,
        voiceprint_exists=(evidence.voiceprint_exists(person_id) if evidence is not None else None),
        deletion_outstanding=record is not None and record.deletion_outstanding,
    ).blocker
    return EnrollmentOffer(True, blocker or _app_blocker(entry))


def _valid_recording(pcm: bytes) -> bool:
    return MIN_RECORDING_BYTES <= len(pcm) <= MAX_RECORDING_BYTES and len(pcm) % 2 == 0


@asynccontextmanager
async def _ready_to_enroll(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> AsyncIterator[VoiceEvidenceManager]:
    """The App, ready for this user to enroll this Person, held until they are done.

    Who is asking and every prerequisite are checked here, against the App's current report,
    whatever the page showed. Raises ``ConsentError`` with the blocker.
    """
    acting_caretaker(hass, entry, user, person_id)
    evidence: VoiceEvidenceManager | None = _runtime_outcomes(entry)[2]
    if evidence is None:
        raise ConsentError(EnrollmentBlocker.APP_NOT_INSTALLED.value)
    async with evidence.enrollment_lock:
        await evidence.async_refresh()
        delegated = acting_caretaker(hass, entry, user, person_id)
        storage_outcome, evidence_outcome, _ = _runtime_outcomes(entry)
        available, record = read_consent(entry, person_id)
        blocker = evaluate_enrollment_readiness(
            external_storage=storage_outcome,
            voice_identity_enabled=_voice_identity_usable(entry),
            voice_evidence=evidence_outcome,
            consent=current_state(record) if available else ConsentState.NOT_GIVEN,
            voiceprint_exists=evidence.voiceprint_exists(person_id),
            deletion_outstanding=record is not None and record.deletion_outstanding,
            caretaker_required=delegated is None and self_consent_blocked(entry, person_id),
            consent_unconfirmed=confirmation_needed(entry, record),
        ).blocker
        blocker = blocker or _app_blocker(entry)
        if blocker is not None:
            raise ConsentError(blocker.value)
        yield evidence


@dataclass(frozen=True, slots=True)
class HeldToken:
    """Stands for a phrase a voice assistant recorded, which this page never received."""

    token: str


type Recording = bytes | HeldToken


def _heard(
    entry: HTBWConfigEntry, user: User, person_id: str, index: int, recording: Recording
) -> tuple[bytes, HeldPhrase | None]:
    """The sound itself, and what recorded it when a voice assistant did."""
    if isinstance(recording, bytes):
        return recording, None
    held = entry.runtime_data.held_phrases.get(user.id, person_id, index, recording.token)
    if held is None:
        raise ConsentError(ERR_INVALID_RECORDINGS)
    return held.recording, held


async def async_capture_phrase(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    index: int,
    entity_id: str,
) -> str:
    """Record one phrase through a voice assistant; the answer is its token (DL-267)."""
    acting_caretaker(hass, entry, user, person_id)
    if not 0 <= index < RECORDING_COUNT:
        raise ConsentError(ERR_INVALID_RECORDINGS)
    # Consent and everything else first, before anything listens (I3).
    async with _ready_to_enroll(hass, entry, user, person_id):
        pass
    assistant = next((a for a in assistants(hass, user) if a.entity_id == entity_id), None)
    if assistant is None:
        raise ConsentError(ERR_ASSISTANT_UNAVAILABLE)
    try:
        recording = await async_record(hass, user, assistant, phrase_prompt(index), MIN_SECONDS)
    except CaptureError as err:
        raise ConsentError(err.code) from err
    # Consent withdrawn or authority ended while it listened: the phrase is dropped.
    acting_caretaker(hass, entry, user, person_id)
    if voice_identity_consent(entry, person_id) is not ConsentState.GRANTED:
        raise ConsentError(EnrollmentBlocker.CONSENT_NOT_GRANTED.value)
    token: str = entry.runtime_data.held_phrases.hold(
        user.id, person_id, index, recording, assistant
    )
    return token


def _phrase(
    user: User, caretaker: str | None, index: int, microphone: Any, held: HeldPhrase | None
) -> dict[str, Any]:
    """How one phrase was recorded, and who was signed in (DL-144, DL-264, DL-267)."""
    assistant = held.assistant if held is not None else None
    return {
        "index": index,
        "at": dt_util.utcnow().isoformat(),
        "actor": user.id,
        "acting": ACTING_SELF if caretaker is None else ACTING_CARETAKER,
        "caretaker": caretaker,
        "channel": CHANNEL_BROWSER if assistant is None else CHANNEL_VOICE_ASSISTANT,
        "microphone": microphone_name(microphone if assistant is None else assistant.name),
        "device_id": assistant.device_id if assistant is not None else None,
        "area_id": assistant.area_id if assistant is not None else None,
    }


async def async_save_phrase(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    index: int,
    recording: Recording,
    microphone: Any = None,
) -> None:
    """Have the App save one phrase, so this enrollment can be finished later (DL-264)."""
    caretaker = acting_caretaker(hass, entry, user, person_id)
    pcm, held = _heard(entry, user, person_id, index, recording)
    if not 0 <= index < RECORDING_COUNT or not _valid_recording(pcm):
        raise ConsentError(ERR_INVALID_RECORDINGS)
    async with _ready_to_enroll(hass, entry, user, person_id) as evidence:
        if not evidence.resumable():
            raise ConsentError(f"{ERR_ENROLLMENT_FAILED}_{REASON_NOT_KEPT}")
        outcome, reason = await evidence.async_save_recording(person_id, index, pcm)
        if outcome == "saved":
            await async_record_capture(
                entry, person_id, [_phrase(user, caretaker, index, microphone, held)]
            )
    if outcome != "saved":
        raise ConsentError(f"{ERR_ENROLLMENT_FAILED}_{reason}")


async def async_enroll(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    recordings: Sequence[Recording] | None,
    microphones: Any = None,
) -> None:
    """Have the App create the Person's Voiceprint from these ten recordings.

    With None, from the ten phrases it saved (DL-264). Raises ``ConsentError`` with the
    blocker, or ``enrollment_failed_<reason>`` when the App couldn't create it.
    """
    caretaker = acting_caretaker(hass, entry, user, person_id)
    heard: list[tuple[bytes, HeldPhrase | None]] | None = None
    if recordings is not None:
        if len(recordings) != RECORDING_COUNT:
            raise ConsentError(ERR_INVALID_RECORDINGS)
        heard = [_heard(entry, user, person_id, i, r) for i, r in enumerate(recordings)]
        if not all(_valid_recording(pcm) for pcm, _ in heard):
            raise ConsentError(ERR_INVALID_RECORDINGS)
    async with _ready_to_enroll(hass, entry, user, person_id) as evidence:
        if heard is None:
            unfinished = evidence.unfinished(person_id)
            if unfinished is None or unfinished.saved_recordings != RECORDING_COUNT:
                raise ConsentError(ERR_INVALID_RECORDINGS)
        outcome, reason = await evidence.async_create_enrollment(
            person_id, None if heard is None else [pcm for pcm, _ in heard]
        )
        if outcome == "created" and heard is not None:
            named = microphones if isinstance(microphones, list) else []
            named = [*named, *[None] * RECORDING_COUNT][:RECORDING_COUNT]
            await async_record_capture(
                entry,
                person_id,
                [_phrase(user, caretaker, i, m, heard[i][1]) for i, m in enumerate(named)],
            )
        if outcome == "created":
            entry.runtime_data.held_phrases.forget(person_id)
    if outcome != "created":
        raise ConsentError(f"{ERR_ENROLLMENT_FAILED}_{reason}")
