"""Voiceprint lifecycle foundation (internal library functions, no public API).

* :meth:`VoiceprintLifecycle.create_voiceprint` - internal Voiceprint-creation proof.
* :meth:`VoiceprintLifecycle.apply_retention` - retention apply and YES->NO reconciliation.
* :meth:`VoiceprintLifecycle.delete_enrollment` - Contract D foundation.
* :meth:`VoiceprintLifecycle.migrate` - encoder-migration rebuild/remove, only under an
  HTBW-issued household ``migration_authorization`` for the active compatibility_id;
  without it, mismatched Voiceprints are only marked incompatible.

The Voiceprint artifact is the set of per-recording embeddings; no aggregation policy is
applied. Embeddings never leave the App.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from .accuracy import (
    Trial,
    enrolled_part,
    from_json,
    to_json,
    with_commands,
    with_learned,
    with_trial,
)
from .comparison import similarity
from .const import ENROLLMENT_RECORDING_COUNT
from .encoder import Encoder, EncoderError, EncoderInputError, validate_embedding
from .features import AudioContractError, pcm_s16le_to_array
from .heard import Heard
from .logs import get_logger, log_event
from .match_levels import MatchLevel, MatchLevelMapper
from .storage import (
    ArtifactIntegrityError,
    BiometricWritesBlockedError,
    EvidenceStore,
    StorageError,
    StorageUnavailableError,
    UnsafeBiometricLocationError,
    VoiceprintAlreadyExistsError,
    VoiceprintNotFoundError,
    VoiceprintRecord,
    VoiceprintState,
    utc_now,
    validate_person_id,
)

_LOGGER = get_logger("lifecycle")

__all__ = [
    "BiometricWritesBlockedError",
    "EncoderUnavailableError",
    "EnrollmentCardinalityError",
    "InvalidRecordingError",
    "MigrationOutcome",
    "RecordingsNotKeptError",
    "RetentionResult",
    "VoiceprintAlreadyExistsError",
    "VoiceprintLifecycle",
]


MIGRATION_NOT_AUTHORIZED = "migration_not_authorized"
_STATE_WRITES_BLOCKED = "biometric_writes_blocked"
_STATE_BRANCH_RELEASED = "blocked_branch_released"


class EnrollmentCardinalityError(ValueError):
    """Enrollment did not supply exactly the governed number of recordings."""

    reason_code = "invalid_recording_count"


class RecordingsNotKeptError(RuntimeError):
    """A phrase can't be saved for later: the household keeps no recordings."""

    reason_code = "recordings_not_kept"


class InvalidRecordingError(ValueError):
    """A recording does not satisfy the audio contract."""

    reason_code = "unsupported_audio"


class EncoderUnavailableError(RuntimeError):
    """No validated encoder is active."""

    reason_code = "app_unavailable"


class MigrationError(Exception):
    """A replacement Voiceprint could not be built or validated."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class RetentionResult:
    applied_retain_enrollment_recordings: bool
    removed_recording_sets: int


@dataclass(frozen=True)
class MigrationOutcome:
    person_id: str
    outcome: str  # "regenerated" | "removed" | "failed" | "deferred" | "invalid"
    reason_code: str | None = None


EncoderProvider = Callable[[], Encoder | None]


class VoiceprintLifecycle:
    def __init__(self, store: EvidenceStore, encoder_provider: EncoderProvider) -> None:
        self._store = store
        self._encoder_provider = encoder_provider
        self._lock = threading.RLock()
        # Set by household deletion and persisted, so a restart never lifts it. Cleared only
        # when a branch is attached after the deleted one was seen gone (re-enable).
        state = store.read_app_state()
        self._writes_blocked = state.get(_STATE_WRITES_BLOCKED) is True
        self._branch_released = state.get(_STATE_BRANCH_RELEASED) is True
        applied = state.get("applied_retain_enrollment_recordings")
        self._retain: bool | None = applied if isinstance(applied, bool) else None

    @property
    def applied_retention(self) -> bool | None:
        return self._retain

    @property
    def biometric_writes_blocked(self) -> bool:
        return self._writes_blocked

    def note_branch_released(self) -> None:
        """The Voice Identity branch is gone (HTBW removed it after household deletion)."""
        with self._lock:
            if self._writes_blocked and not self._branch_released:
                self._branch_released = True
                self._store.update_app_state(**{_STATE_BRANCH_RELEASED: True})

    def allow_biometric_writes(self) -> None:
        """A branch was attached: lift the household-deletion block only for a new one.

        Re-attaching the same, never-removed branch (an App restart, a reconnect, or a
        failed disable) keeps the block: it still carries the deletion's mark. A branch
        without it was provisioned since, so Voice Identity was turned back on, whether
        or not the App happened to look while the deleted one was gone.
        """
        with self._lock:
            if self._writes_blocked and (self._branch_released or not self._store.marked_deleted()):
                self._store.clear_deleted_mark()
                self._writes_blocked = False
                self._branch_released = False
                self._store.update_app_state(
                    **{_STATE_WRITES_BLOCKED: False, _STATE_BRANCH_RELEASED: False}
                )

    def _require_writes_allowed(self) -> None:
        if self._writes_blocked:
            raise BiometricWritesBlockedError("household deletion has run; no biometric writes")

    # Internal helpers ---------------------------------------------------------------
    def _require_encoder(self) -> Encoder:
        encoder = self._encoder_provider()
        if encoder is None:
            raise EncoderUnavailableError("no validated encoder is active")
        return encoder

    @staticmethod
    def _validate_recordings(recordings: Sequence[bytes]) -> list[bytes]:
        if isinstance(recordings, (bytes, bytearray, str)) or not isinstance(recordings, Sequence):
            raise EnrollmentCardinalityError("recordings must be a sequence")
        if len(recordings) != ENROLLMENT_RECORDING_COUNT:
            raise EnrollmentCardinalityError(
                f"exactly {ENROLLMENT_RECORDING_COUNT} recordings are required"
            )
        validated: list[bytes] = []
        for pcm in recordings:
            if not isinstance(pcm, (bytes, bytearray, memoryview)) or len(pcm) == 0:
                raise InvalidRecordingError("recording must be non-empty PCM bytes")
            try:
                pcm_s16le_to_array(bytes(pcm))
            except AudioContractError as err:
                raise InvalidRecordingError(str(err)) from err
            validated.append(bytes(pcm))
        return validated

    @staticmethod
    def _embed_all(encoder: Encoder, recordings: Sequence[bytes]) -> np.ndarray:
        vectors = []
        for pcm in recordings:
            try:
                vectors.append(validate_embedding(encoder.embed(pcm)))
            except (AudioContractError, EncoderInputError) as err:
                raise InvalidRecordingError(str(err)) from err
        if len({vec.shape[0] for vec in vectors}) != 1:
            raise EncoderError("inconsistent embedding dimensions")
        return np.stack(vectors).astype(np.float32)

    @staticmethod
    def _new_record(person_id: str, encoder: Encoder, matrix: np.ndarray) -> VoiceprintRecord:
        identity = encoder.identity
        return VoiceprintRecord(
            person_id=person_id,
            compatibility_id=identity.compatibility_id,
            encoder_family=identity.encoder_family,
            encoder_version=identity.encoder_version,
            audio_contract_version=identity.audio_contract_version,
            created_at=utc_now(),
            state=VoiceprintState.CURRENT,
            artifact_file="",
            artifact_sha256="",
            embedding_count=int(matrix.shape[0]),
            embedding_dim=int(matrix.shape[1]),
        )

    # Creation (internal proof) ------------------------------------------------------
    def create_voiceprint(self, person_id: str, recordings: Sequence[bytes]) -> VoiceprintRecord:
        """Create the single Voiceprint for ``person_id`` from exactly ten recordings."""
        validate_person_id(person_id)
        validated = self._validate_recordings(recordings)
        encoder = self._require_encoder()
        with self._lock:
            self._require_writes_allowed()
            if self._store.get_voiceprint(person_id) is not None:
                raise VoiceprintAlreadyExistsError("a Voiceprint already exists for this person")
            staged = self._store.stage_recordings(person_id, validated)
            try:
                matrix = self._embed_all(encoder, validated)
                record = self._store.write_voiceprint(
                    self._new_record(person_id, encoder, matrix),
                    matrix,
                    replace_existing=False,
                )
            except BaseException:
                self._store.discard_staged(staged)
                raise
            if self._retain is True:
                try:
                    self._store.retain_staged(staged, encoder.identity.audio_contract_version)
                except (OSError, StorageError, ValueError):
                    self._store.discard_staged(staged)
                    log_event(_LOGGER, logging.WARNING, "recording_retention_failed")
            else:
                self._store.discard_staged(staged)
            log_event(
                _LOGGER,
                logging.INFO,
                "voiceprint_created",
                retained_recordings=self._retain is True,
            )
            return record

    # Unfinished enrollments (DL-264) ------------------------------------------------
    def save_recording(self, person_id: str, index: int, pcm: bytes) -> int:
        """Save one phrase of an enrollment to be finished later; returns how many are saved.

        Only while the household keeps recordings: otherwise nothing but the Voiceprint is
        ever kept (DL-145), and an enrollment is made in one sitting.
        """
        validate_person_id(person_id)
        if not 0 <= index < ENROLLMENT_RECORDING_COUNT:
            raise EnrollmentCardinalityError("no such phrase")
        try:
            if not pcm:
                raise AudioContractError("empty recording")
            pcm_s16le_to_array(pcm)
        except AudioContractError as err:
            raise InvalidRecordingError(str(err)) from err
        with self._lock:
            self._require_writes_allowed()
            if self._retain is not True:
                raise RecordingsNotKeptError("the household keeps no recordings")
            if self._store.get_voiceprint(person_id) is not None:
                raise VoiceprintAlreadyExistsError("a Voiceprint already exists for this person")
            try:
                saved = self._store.save_draft_recording(person_id, index, pcm)
            except ValueError as err:
                raise EnrollmentCardinalityError(str(err)) from err
            log_event(_LOGGER, logging.INFO, "enrollment_phrase_saved")
            return saved

    def create_from_saved(self, person_id: str) -> VoiceprintRecord:
        """Create the Voiceprint from the ten saved phrases, then remove the saved copy.

        A failure keeps them, so it can be tried again, unless they can't be used at all.
        """
        validate_person_id(person_id)
        with self._lock:
            try:
                record = self.create_voiceprint(person_id, self._store.load_draft(person_id))
            except (InvalidRecordingError, ArtifactIntegrityError) as err:
                self._store.remove_draft(person_id)
                raise InvalidRecordingError("the saved phrases can't be used") from err
            try:
                self._store.remove_draft(person_id)
            except OSError:
                # Its time limit still removes it; the Voiceprint exists and is reported.
                log_event(_LOGGER, logging.WARNING, "saved_phrases_removal_failed")
            return record

    def remove_expired_drafts(self) -> int:
        with self._lock:
            removed = self._store.remove_expired_drafts()
            if removed:
                log_event(_LOGGER, logging.INFO, "unfinished_enrollments_expired", removed=removed)
            return removed

    # Retention ----------------------------------------------------------------------
    def apply_retention(self, retain: bool) -> RetentionResult:
        """Apply the HTBW-managed retention setting; NO deletes recordings, never Voiceprints."""
        if not isinstance(retain, bool):
            raise TypeError("retain must be a bool")
        with self._lock:
            previous = self._retain
            removed = 0
            if not retain:
                removed = self._store.remove_all_retained()
                self._store.remove_all_incoming()
                self._store.remove_all_drafts()
                # Verified disposal: the setting is reported as applied only once no
                # recording remains, so a failed deletion is never shown as done.
                if self._store.holds_any_recordings():
                    log_event(_LOGGER, logging.ERROR, "retention_delete_incomplete")
                    raise StorageError("retained recordings remain after deletion")
            self._store.update_app_state(applied_retain_enrollment_recordings=retain)
            self._retain = retain
            if previous != retain or removed:
                log_event(
                    _LOGGER,
                    logging.INFO,
                    "retention_applied",
                    retain=retain,
                    removed_recording_sets=removed,
                )
            return RetentionResult(retain, removed)

    # Deletion (Contract D foundation) -----------------------------------------------
    def delete_enrollment(self, person_id: str) -> bool:
        """Remove all enrollment state for ``person_id``; idempotent."""
        validate_person_id(person_id)
        with self._lock:
            removed_recordings = self._store.remove_retained(person_id)
            removed_incoming = self._store.remove_incoming_for(person_id) > 0
            removed_voiceprint = self._store.remove_voiceprint(person_id)
            removed_draft = self._store.remove_draft(person_id)
            removed = removed_recordings or removed_incoming or removed_voiceprint or removed_draft
            log_event(_LOGGER, logging.INFO, "enrollment_deleted", removed=removed)
            return removed

    def save_accuracy(self, record: VoiceprintRecord, trial: Trial) -> None:
        """Keep one accuracy test result, only beside the Voiceprint it was scored against."""
        with self._lock:
            self._require_writes_allowed()
            if self._store.get_voiceprint(record.person_id) != record:
                raise VoiceprintNotFoundError("the Voiceprint changed during the test")
            saved = from_json(self._store.read_accuracy(record.person_id), record.compatibility_id)
            self._store.write_accuracy(
                record.person_id, to_json(record.compatibility_id, with_trial(saved, trial))
            )

    def keep_commands(self, person_id: str) -> int:
        """Add the commands read in the test to the Voiceprint; returns how many it now has.

        They take the place of what was added before. The enrollment phrases always stay.
        """
        validate_person_id(person_id)
        with self._lock:
            record = self._changeable(person_id)
            saved = from_json(self._store.read_accuracy(person_id), record.compatibility_id)
            if not saved:
                return 0
            old = self._store.load_embeddings(record)
            return self._replace_elements(record, with_commands(old, saved))

    def learn(self, person_id: str, heard: Heard, mapper: MatchLevelMapper) -> int | None:
        """Add a request this Person just made; returns how many phrases are added, or None.

        None when it isn't close enough to the enrollment phrases alone: whatever was added
        since must never carry the Voiceprint away from them (DL-269).
        """
        validate_person_id(person_id)
        with self._lock:
            record = self._changeable(person_id)
            if record.compatibility_id != heard.compatibility_id:
                return None
            old = self._store.load_embeddings(record)
            level = mapper.map(
                similarity(heard.vector, enrolled_part(old)),
                language=heard.language,
                seconds=heard.seconds,
            )
            if level < MatchLevel.MODERATE:
                return None
            return self._replace_elements(record, with_learned(old, heard.vector))

    def forget_added(self, person_id: str) -> None:
        """Put the Voiceprint back to its enrollment phrases alone; idempotent."""
        validate_person_id(person_id)
        with self._lock:
            record = self._changeable(person_id)
            old = self._store.load_embeddings(record)
            if len(old) > ENROLLMENT_RECORDING_COUNT:
                self._replace_elements(record, enrolled_part(old))

    def _changeable(self, person_id: str) -> VoiceprintRecord:
        """The Person's current Voiceprint, for the active encoder."""
        self._require_writes_allowed()
        active = self._require_encoder().identity.compatibility_id
        record = self._store.get_voiceprint(person_id)
        if (
            record is None
            or record.state is not VoiceprintState.CURRENT
            or record.compatibility_id != active
        ):
            raise VoiceprintNotFoundError("no current Voiceprint for this person")
        return record

    def _replace_elements(self, record: VoiceprintRecord, matrix: np.ndarray) -> int:
        self._store.write_voiceprint(record, matrix, replace_existing=True)
        log_event(_LOGGER, logging.INFO, "voiceprint_updated", elements=len(matrix))
        return len(matrix) - ENROLLMENT_RECORDING_COUNT

    def delete_accuracy(self, person_id: str) -> bool:
        with self._lock:
            return self._store.remove_accuracy(person_id)

    def delete_enrollment_verified(self, person_id: str) -> tuple[str, str | None]:
        """Contract D: delete, then verify. Returns ``(outcome, reason_code)``.

        ``deleted`` only when no Voiceprint and no retained, saved or handed-off recording
        remains for ``person_id``; otherwise ``delete_failed`` with the reason. Deleting
        an absent enrollment succeeds (idempotent, identity-contract.md Contract D).
        """
        validate_person_id(person_id)
        with self._lock:
            try:
                self.delete_enrollment(person_id)
                remains = self._store.holds_enrollment_state(person_id)
            except StorageUnavailableError:
                return "delete_failed", "external_storage_unavailable"
            except (OSError, StorageError):
                log_event(_LOGGER, logging.ERROR, "enrollment_delete_failed")
                return "delete_failed", "storage_error"
        if remains:
            log_event(_LOGGER, logging.ERROR, "enrollment_delete_incomplete")
            return "delete_failed", "delete_incomplete"
        return "deleted", None

    def delete_household_verified(self) -> tuple[str, str | None]:
        """Contract D, household scope: delete ALL App-owned biometric evidence, verify.

        Runs only on HTBW's request after the household confirmed disabling Voice
        Identity. Blocks every biometric write first (and keeps it blocked until a
        branch is attached afresh), so no enrollment can race the deletion. Deletes
        every entry in the App-owned biometric locations - attributable to a Person or
        not, readable or not, including legacy ``/data`` artifacts - and returns
        ``deleted`` only when none remains. Model cache, App state and the
        authentication secret are never touched. Repeating it is safe.
        """
        with self._lock:
            self._writes_blocked = True
            self._branch_released = False
            try:
                self._store.update_app_state(
                    **{_STATE_WRITES_BLOCKED: True, _STATE_BRANCH_RELEASED: False}
                )
                self._store.mark_deleted()
                removed = self._store.remove_all_biometric()
                remains = self._store.biometric_evidence_remains()
            except StorageUnavailableError:
                return "delete_failed", "external_storage_unavailable"
            except UnsafeBiometricLocationError:
                log_event(_LOGGER, logging.ERROR, "household_delete_unsafe_location")
                return "delete_failed", "biometric_location_unsafe"
            except (OSError, StorageError):
                log_event(_LOGGER, logging.ERROR, "household_delete_failed")
                return "delete_failed", "storage_error"
        if remains:
            log_event(_LOGGER, logging.ERROR, "household_delete_incomplete")
            return "delete_failed", "delete_incomplete"
        log_event(_LOGGER, logging.INFO, "household_biometric_deleted", removed_entries=removed)
        return "deleted", None

    def voiceprint_exists(self, person_id: str) -> bool:
        return self._store.get_voiceprint(person_id) is not None

    # Encoder migration --------------------------------------------------------------
    def _rebuild(self, record: VoiceprintRecord, encoder: Encoder) -> VoiceprintRecord:
        if self._store.retained_audio_contract(record.person_id) != (
            encoder.identity.audio_contract_version
        ):
            raise MigrationError("retained_recordings_incompatible")
        try:
            recordings = self._store.load_retained(record.person_id)
        except (OSError, StorageError, ValueError, KeyError) as err:
            raise MigrationError("retained_recordings_unreadable") from err
        if len(recordings) != ENROLLMENT_RECORDING_COUNT:
            raise MigrationError("retained_recordings_insufficient")
        try:
            matrix = self._embed_all(encoder, recordings)
        except (EncoderError, InvalidRecordingError) as err:
            raise MigrationError("rebuild_failed") from err
        replacement = self._new_record(record.person_id, encoder, matrix)
        try:
            return self._store.write_voiceprint(replacement, matrix, replace_existing=True)
        except (OSError, StorageError, ValueError) as err:
            raise MigrationError("validation_failed") from err

    def migrate(self, authorized_compatibility_id: str | None = None) -> list[MigrationOutcome]:
        """Bring every Voiceprint to the active compatibility identity (failure-safe).

        Rebuild/removal runs only when HTBW has issued a household-level migration
        authorization for the active ``compatibility_id``. Otherwise mismatched Voiceprints
        are only marked ``incompatible`` (``migration_not_authorized``); nothing is
        rebuilt or destroyed.
        """
        encoder = self._encoder_provider()
        if encoder is None:
            return []
        active = encoder.identity.compatibility_id
        authorized = authorized_compatibility_id is not None and (
            authorized_compatibility_id == active
        )
        outcomes: list[MigrationOutcome] = []
        with self._lock:
            if self._writes_blocked:
                return []  # household deletion ran: nothing to validate, nothing to write
            for record in self._store.list_voiceprints():
                pid = record.person_id
                if record.compatibility_id == active:
                    # Restore governance (#209, #212): a Voiceprint becomes or stays
                    # current only after full re-validation against the active encoder.
                    # Anything that fails is marked incompatible, never silently current.
                    identity = encoder.identity
                    invalid = self._store.validate_voiceprint(
                        record,
                        compatibility_id=active,
                        encoder_family=identity.encoder_family,
                        encoder_version=identity.encoder_version,
                        audio_contract_version=identity.audio_contract_version,
                    )
                    if invalid is not None:
                        if record.state is not VoiceprintState.INCOMPATIBLE or (
                            record.state_reason != invalid
                        ):
                            self._store.set_voiceprint_state(
                                pid, VoiceprintState.INCOMPATIBLE, invalid
                            )
                        outcomes.append(MigrationOutcome(pid, "invalid", invalid))
                        log_event(_LOGGER, logging.WARNING, "voiceprint_invalid", reason=invalid)
                        continue
                    if record.state is not VoiceprintState.CURRENT:
                        self._store.set_voiceprint_state(pid, VoiceprintState.CURRENT)
                    continue
                if not authorized:
                    if record.state_reason != MIGRATION_NOT_AUTHORIZED or (
                        record.state is not VoiceprintState.INCOMPATIBLE
                    ):
                        self._store.set_voiceprint_state(
                            pid, VoiceprintState.INCOMPATIBLE, MIGRATION_NOT_AUTHORIZED
                        )
                    outcomes.append(MigrationOutcome(pid, "deferred", MIGRATION_NOT_AUTHORIZED))
                    continue
                has_recordings = self._store.has_retained(pid)
                if has_recordings and self._retain is None:
                    self._store.set_voiceprint_state(
                        pid, VoiceprintState.INCOMPATIBLE, "retention_unknown"
                    )
                    outcomes.append(MigrationOutcome(pid, "deferred", "retention_unknown"))
                    continue
                if has_recordings and self._retain is True:
                    try:
                        self._rebuild(record, encoder)
                    except Exception as err:  # failure-safe: the old Voiceprint stays
                        reason = str(getattr(err, "reason_code", "rebuild_failed"))
                        try:
                            self._store.set_voiceprint_state(
                                pid, VoiceprintState.INCOMPATIBLE, reason
                            )
                        except (OSError, StorageError):
                            # Status still reports it incompatible via compatibility_id.
                            pass
                        outcomes.append(MigrationOutcome(pid, "failed", reason))
                        log_event(_LOGGER, logging.WARNING, "migration_failed", reason=reason)
                    else:
                        outcomes.append(MigrationOutcome(pid, "regenerated"))
                        log_event(_LOGGER, logging.INFO, "migration_regenerated")
                    continue
                self._store.remove_retained(pid)
                self._store.remove_voiceprint(pid)
                outcomes.append(MigrationOutcome(pid, "removed", "no_retained_recordings"))
                log_event(_LOGGER, logging.INFO, "migration_removed")
        return outcomes
