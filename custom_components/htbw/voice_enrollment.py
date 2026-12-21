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
6. No Voiceprint exists for that Person (DL-144; I1).

The first unmet prerequisite is the single, named reason enrollment is unavailable;
reasons are never collapsed into one generic failure (DL-41).

**Consent fails closed.** The canonical DL-56 consent record and Person Setup are not
implemented in this integration yet (Issue #225). Until they are, consent
is always :attr:`ConsentState.NOT_GIVEN`: an absent record is never authorization,
so enrollment can never be available. That matches the first-real-enrollment gate.

This module decides availability only. It runs no enrollment, captures nothing, and
sends nothing to the App; the enrollment experience is #163's.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from .const import ExternalStorageOutcome, VoiceEvidenceOutcome
from .models import HTBWConfigEntry
from .voice_evidence import voice_identity_enabled


class ConsentState(StrEnum):
    """DL-56 consent states (person-and-identity.md, *The canonical consent record*)."""

    NOT_GIVEN = "not_given"
    DECLINED = "declined"
    GRANTED = "granted"
    WITHDRAWN = "withdrawn"


class EnrollmentBlocker(StrEnum):
    """Why Enroll Voice is unavailable: one value per prerequisite, in gate order."""

    EXTERNAL_STORAGE_NOT_CONFIGURED = "external_storage_not_configured"
    EXTERNAL_STORAGE_UNHEALTHY = "external_storage_unhealthy"
    VOICE_IDENTITY_DISABLED = "voice_identity_disabled"
    APP_NOT_INSTALLED = "app_not_installed"
    APP_UNREACHABLE = "app_unreachable"
    APP_AUTHENTICATION_FAILED = "app_authentication_failed"
    APP_INCOMPATIBLE = "app_incompatible"
    APP_EXTERNAL_STORAGE_UNAVAILABLE = "app_external_storage_unavailable"
    APP_NOT_READY = "app_not_ready"
    MODEL_UNAVAILABLE = "model_unavailable"
    ENCODER_UNAVAILABLE = "encoder_unavailable"
    CONSENT_NOT_GRANTED = "consent_not_granted"
    VOICEPRINT_EXISTS = "voiceprint_exists"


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
    if consent is not ConsentState.GRANTED:
        return EnrollmentReadiness(EnrollmentBlocker.CONSENT_NOT_GRANTED)
    if voiceprint_exists is not False:
        return EnrollmentReadiness(EnrollmentBlocker.VOICEPRINT_EXISTS)
    return EnrollmentReadiness(None)


def voice_identity_consent(entry: HTBWConfigEntry, person_id: str) -> ConsentState:
    """Return the Person's DL-56 Voice Identity consent state. Fails closed.

    No canonical consent record exists in this integration yet (DL-56 / Person
    Setup is unimplemented; Issue #225), so there is no evidence of consent
    and the answer is always NOT_GIVEN. Nothing here may be read as authorization.
    """
    del entry, person_id
    return ConsentState.NOT_GIVEN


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
    return evaluate_enrollment_readiness(
        external_storage=storage_outcome,
        voice_identity_enabled=_voice_identity_usable(entry),
        voice_evidence=evidence_outcome,
        consent=voice_identity_consent(entry, person_id),
        voiceprint_exists=(evidence.voiceprint_exists(person_id) if evidence is not None else None),
    )
