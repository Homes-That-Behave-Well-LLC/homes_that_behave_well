"""App-owned storage for Voice Evidence artifacts, split by placement (DL-151, #212).

Biometric artifacts live below the **biometric root**: the Voice Identity branch of the
canonical HTBW Connected Storage root, discovered by :mod:`external_storage` (DL-151
Decision 7). There is no fallback: while no branch is attached, biometric storage is
unavailable and nothing biometric is written anywhere.

* ``voiceprints/<person-key>/`` - (A) Voiceprint artifacts: ``record.json`` (metadata and
  commit point) and the per-recording embedding matrix it references, with ``accuracy.json``
  when the Person took the accuracy test (DL-270).
* ``recordings/incoming/`` - (B) handed-off enrollment recordings awaiting processing.
* ``recordings/retained/<person-key>/`` - (B) retained enrollment recordings.
* ``recordings/drafts/<person-key>/`` - (B) phrases saved by an unfinished enrollment, kept only
  while the household keeps recordings and for at most ``DRAFT_MAX_AGE`` (DL-264).

App operational state stays below the **operational root** (the App's private ``/data``):

* ``models/`` - (C) model artifacts (managed by :mod:`model_artifact`).
* ``state/app_state.json`` - (D) minimal App lifecycle metadata.
* ``auth/`` - the API secret (managed by :mod:`secret_store`).

Phase 2 placed biometric artifacts below ``/data`` (test/runtime foundation only). Those
legacy artifacts are never read, promoted, migrated or deleted by this store; they are
only counted (:meth:`EvidenceStore.legacy_artifact_counts`).

Person identifiers are never used as path components; they are hashed.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import secrets
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

import numpy as np

from .const import DRAFT_MAX_AGE_DAYS
from .fsutil import (
    atomic_write_bytes,
    atomic_write_json,
    ensure_private_dir,
    fsync_dir,
    read_json,
    remove_path,
)

_PERSON_KEY_DOMAIN = b"htbw-voice-evidence/person-id/v1\x00"
RECORD_FILE = "record.json"
MANIFEST_FILE = "manifest.json"
ACCURACY_FILE = "accuracy.json"
MAX_PERSON_ID_LENGTH = 256


DELETED_MARKER = ".voice-data-deleted"


class StorageError(Exception):
    """Base class for storage failures."""


class StorageUnavailableError(StorageError):
    """The storage root cannot be used."""


class BiometricStorageUnavailableError(StorageUnavailableError):
    """No usable Voice Identity branch is attached (never falls back to ``/data``)."""


class UnsafeBiometricLocationError(StorageError):
    """A biometric location is a symlink or resolves outside its App-owned parent."""


class BiometricWritesBlockedError(StorageError):
    """Household deletion ran: no biometric write until a Voice Identity branch re-attaches."""


class VoiceprintAlreadyExistsError(StorageError):
    """A Voiceprint already exists for this person_id (re-enrollment requires delete)."""


class VoiceprintNotFoundError(StorageError):
    """No Voiceprint exists for this person_id."""


class ArtifactIntegrityError(StorageError):
    """A stored artifact does not match its recorded digest."""


class InvalidPersonIdError(ValueError):
    """The person_id is not an acceptable identifier."""


class VoiceprintState(StrEnum):
    CURRENT = "current"
    INCOMPATIBLE = "incompatible"


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_person_id(person_id: Any) -> str:
    if not isinstance(person_id, str) or not person_id.strip():
        raise InvalidPersonIdError("person_id must be a non-empty string")
    if len(person_id) > MAX_PERSON_ID_LENGTH or not person_id.isprintable():
        raise InvalidPersonIdError("person_id is not an acceptable identifier")
    return person_id


def person_key(person_id: str) -> str:
    validate_person_id(person_id)
    return hashlib.sha256(_PERSON_KEY_DOMAIN + person_id.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class VoiceprintRecord:
    person_id: str
    compatibility_id: str
    encoder_family: str
    encoder_version: str
    audio_contract_version: str
    created_at: str
    state: VoiceprintState
    artifact_file: str
    artifact_sha256: str
    embedding_count: int
    embedding_dim: int
    state_reason: str | None = None

    def to_json(self) -> dict[str, Any]:
        data = asdict(self)
        data["state"] = self.state.value
        return data

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> VoiceprintRecord:
        return cls(
            person_id=str(data["person_id"]),
            compatibility_id=str(data["compatibility_id"]),
            encoder_family=str(data["encoder_family"]),
            encoder_version=str(data["encoder_version"]),
            audio_contract_version=str(data["audio_contract_version"]),
            created_at=str(data["created_at"]),
            state=VoiceprintState(data["state"]),
            artifact_file=str(data["artifact_file"]),
            artifact_sha256=str(data["artifact_sha256"]),
            embedding_count=int(data["embedding_count"]),
            embedding_dim=int(data["embedding_dim"]),
            state_reason=data.get("state_reason"),
        )


@dataclass(frozen=True)
class StagedRecordings:
    person_id: str
    path: Path


DRAFT_MAX_AGE = timedelta(days=DRAFT_MAX_AGE_DAYS)


@dataclass(frozen=True)
class EnrollmentDraft:
    """The phrases an unfinished enrollment saved: file names and digests, in order."""

    person_id: str
    started_at: datetime
    files: tuple[tuple[str, str], ...]

    @property
    def expires_at(self) -> datetime:
        return self.started_at + DRAFT_MAX_AGE

    def expired(self) -> bool:
        return datetime.now(UTC) >= self.expires_at


def _encode_matrix(matrix: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    np.save(buffer, np.ascontiguousarray(matrix, dtype=np.float32), allow_pickle=False)
    return buffer.getvalue()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class EvidenceStore:
    """Private, atomic storage for Voiceprints, recordings and App metadata."""

    def __init__(self, root: Path, biometric_root: Path | None = None) -> None:
        self._root = root
        self._biometric_root = biometric_root

    # Layout -------------------------------------------------------------------------
    @property
    def root(self) -> Path:
        return self._root

    @property
    def biometric_root(self) -> Path | None:
        return self._biometric_root

    def set_biometric_root(self, path: Path | None) -> None:
        """Attach (or, with ``None``, detach) the Voice Identity branch."""
        self._biometric_root = path

    def _bio(self) -> Path:
        if self._biometric_root is None:
            raise BiometricStorageUnavailableError("no Voice Identity storage is attached")
        return self._biometric_root

    @property
    def voiceprints_dir(self) -> Path:
        return self._bio() / "voiceprints"

    @property
    def incoming_dir(self) -> Path:
        return self._bio() / "recordings" / "incoming"

    @property
    def retained_dir(self) -> Path:
        return self._bio() / "recordings" / "retained"

    @property
    def drafts_dir(self) -> Path:
        return self._bio() / "recordings" / "drafts"

    @property
    def models_dir(self) -> Path:
        return self._root / "models"

    @property
    def state_file(self) -> Path:
        return self._root / "state" / "app_state.json"

    @property
    def secret_file(self) -> Path:
        return self._root / "auth" / "api_secret"

    def _voiceprint_dir(self, person_id: str) -> Path:
        return self.voiceprints_dir / person_key(person_id)

    def _retained_path(self, person_id: str) -> Path:
        return self.retained_dir / person_key(person_id)

    def _draft_path(self, person_id: str) -> Path:
        return self.drafts_dir / person_key(person_id)

    # Lifecycle ----------------------------------------------------------------------
    @staticmethod
    def _prove_writable(directory: Path) -> None:
        probe = directory / f".probe-{secrets.token_hex(4)}"
        atomic_write_bytes(probe, b"ok")
        probe.unlink()

    def initialize(self) -> None:
        """Create the operational layout and prove the operational root is writable."""
        try:
            for directory in (
                self._root,
                self.models_dir,
                self.state_file.parent,
                self.secret_file.parent,
            ):
                ensure_private_dir(directory)
            self._prove_writable(self.state_file.parent)
        except OSError as err:
            raise StorageUnavailableError("storage root is not usable") from err

    def initialize_biometric(self) -> None:
        """Create the biometric layout inside the attached branch and prove it writable.

        Never creates the branch itself: HTBW provisions it just-in-time (DL-151 SS2.3).
        """
        branch = self._bio()
        try:
            if not branch.is_dir():
                raise BiometricStorageUnavailableError("Voice Identity branch is missing")
            for directory in (
                self.voiceprints_dir,
                self.incoming_dir,
                self.retained_dir,
                self.drafts_dir,
            ):
                ensure_private_dir(directory)
            self._prove_writable(self.incoming_dir)
        except OSError as err:
            raise BiometricStorageUnavailableError("Voice Identity branch is not usable") from err

    def is_available(self) -> bool:
        try:
            return self._root.is_dir() and os.access(self._root, os.W_OK)
        except OSError:
            return False

    def is_biometric_available(self) -> bool:
        branch = self._biometric_root
        if branch is None:
            return False
        try:
            return self.voiceprints_dir.is_dir() and os.access(branch, os.W_OK)
        except OSError:
            return False

    def legacy_artifact_counts(self) -> dict[str, int]:
        """Count Phase 2 biometric artifacts left below ``/data`` (household delete only)."""
        counts = {"voiceprints": 0, "retained_recordings": 0}
        for key, directory in (
            ("voiceprints", self._root / "voiceprints"),
            ("retained_recordings", self._root / "recordings" / "retained"),
        ):
            try:
                counts[key] = sum(1 for entry in directory.iterdir() if entry.is_dir())
            except OSError:
                counts[key] = 0
        return counts

    def sweep(self) -> dict[str, int]:
        """Remove crash leftovers in the attached branch: handed-off recordings, orphans."""
        removed = {"incoming": 0, "orphan_artifacts": 0, "orphan_recordings": 0, "misplaced": 0}
        if self._biometric_root is None:
            return removed
        for entry in list(self.incoming_dir.iterdir()):
            remove_path(entry)
            removed["incoming"] += 1
        live_keys: set[str] = set()
        for vp_dir in list(self.voiceprints_dir.iterdir()):
            record = self._read_record_file(vp_dir / RECORD_FILE)
            if record is None:
                remove_path(vp_dir)
                removed["orphan_artifacts"] += 1
                continue
            if vp_dir.name != person_key(record.person_id):
                # Not addressable as that Person (e.g. a damaged restore): never current,
                # never reported, and never "cleaned up" - its bytes are left untouched.
                removed["misplaced"] += 1
                live_keys.add(vp_dir.name)
                continue
            live_keys.add(vp_dir.name)
            for child in list(vp_dir.iterdir()):
                if child.name not in (RECORD_FILE, ACCURACY_FILE, record.artifact_file):
                    remove_path(child)
                    removed["orphan_artifacts"] += 1
        for retained in list(self.retained_dir.iterdir()):
            if retained.name not in live_keys:
                remove_path(retained)
                removed["orphan_recordings"] += 1
        self.remove_expired_drafts()
        return removed

    # Voiceprints --------------------------------------------------------------------
    @staticmethod
    def _read_record_file(path: Path) -> VoiceprintRecord | None:
        try:
            return VoiceprintRecord.from_json(read_json(path))
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def get_voiceprint(self, person_id: str) -> VoiceprintRecord | None:
        record = self._read_record_file(self._voiceprint_dir(person_id) / RECORD_FILE)
        return record if record is not None and record.person_id == person_id else None

    def list_voiceprints(self) -> list[VoiceprintRecord]:
        records: list[VoiceprintRecord] = []
        if self._biometric_root is None or not self.voiceprints_dir.is_dir():
            return records
        for vp_dir in sorted(self.voiceprints_dir.iterdir()):
            record = self._read_record_file(vp_dir / RECORD_FILE)
            # A record stored under another Person's key is not that Person's Voiceprint.
            if record is not None and vp_dir.name == person_key(record.person_id):
                records.append(record)
        return sorted(records, key=lambda rec: rec.person_id)

    def write_voiceprint(
        self,
        record: VoiceprintRecord,
        embeddings: np.ndarray,
        *,
        replace_existing: bool,
    ) -> VoiceprintRecord:
        """Persist and validate a Voiceprint, then commit it via its record file.

        With ``replace_existing`` the previous artifact is removed only after the new
        record has been committed.
        """
        vp_dir = self._voiceprint_dir(record.person_id)
        previous = self.get_voiceprint(record.person_id)
        if previous is not None and not replace_existing:
            raise VoiceprintAlreadyExistsError("a Voiceprint already exists for this person")
        if previous is None and replace_existing:
            raise VoiceprintNotFoundError("no Voiceprint to replace")
        matrix = np.asarray(embeddings, dtype=np.float32)
        if matrix.ndim != 2 or matrix.shape[0] == 0 or not np.all(np.isfinite(matrix)):
            raise StorageError("embedding matrix is not valid")
        payload = _encode_matrix(matrix)
        artifact_file = f"embeddings-{secrets.token_hex(8)}.npy"
        committed = replace(
            record,
            artifact_file=artifact_file,
            artifact_sha256=_sha256(payload),
            embedding_count=int(matrix.shape[0]),
            embedding_dim=int(matrix.shape[1]),
        )
        artifact_path = vp_dir / artifact_file
        try:
            atomic_write_bytes(artifact_path, payload)
            # Validate what is on disk before it can become authoritative.
            self._load_matrix(artifact_path, committed.artifact_sha256)
            atomic_write_json(vp_dir / RECORD_FILE, committed.to_json())
        except BaseException:
            remove_path(artifact_path)
            if previous is None and not any(vp_dir.glob(RECORD_FILE)):
                remove_path(vp_dir)
            raise
        if previous is not None and previous.artifact_file != artifact_file:
            remove_path(vp_dir / previous.artifact_file)
        return committed

    @staticmethod
    def _load_matrix(path: Path, expected_sha256: str) -> np.ndarray:
        data = path.read_bytes()
        if _sha256(data) != expected_sha256:
            raise ArtifactIntegrityError("Voiceprint artifact digest mismatch")
        return np.load(io.BytesIO(data), allow_pickle=False)

    def load_embeddings(self, record: VoiceprintRecord) -> np.ndarray:
        path = self._voiceprint_dir(record.person_id) / record.artifact_file
        return self._load_matrix(path, record.artifact_sha256)

    def validate_voiceprint(
        self,
        record: VoiceprintRecord,
        *,
        compatibility_id: str,
        encoder_family: str,
        encoder_version: str,
        audio_contract_version: str,
    ) -> str | None:
        """Re-validate a stored Voiceprint before it may be current (#209, #212).

        Returns ``None`` when the Voiceprint may be current, otherwise the reason it must
        not be. Checks the Person relationship (the record is stored under its own
        person key), the Voiceprint Compatibility Contract identity, and the artifact's
        integrity and shape. Never modifies anything.
        """
        if self.get_voiceprint(record.person_id) != record:
            return "person_relationship_invalid"
        if record.compatibility_id != compatibility_id:
            return "compatibility_mismatch"
        if (
            record.encoder_family != encoder_family
            or record.encoder_version != encoder_version
            or record.audio_contract_version != audio_contract_version
        ):
            return "encoder_identity_mismatch"
        try:
            matrix = self.load_embeddings(record)
        except ArtifactIntegrityError:
            return "artifact_integrity_failed"
        except (OSError, ValueError):
            return "artifact_unreadable"
        if (
            matrix.ndim != 2
            or matrix.shape != (record.embedding_count, record.embedding_dim)
            or record.embedding_count == 0
            or not np.all(np.isfinite(matrix))
        ):
            return "artifact_shape_invalid"
        return None

    def set_voiceprint_state(
        self, person_id: str, state: VoiceprintState, reason: str | None = None
    ) -> VoiceprintRecord:
        record = self.get_voiceprint(person_id)
        if record is None:
            raise VoiceprintNotFoundError("no Voiceprint for this person")
        updated = replace(record, state=state, state_reason=reason)
        atomic_write_json(self._voiceprint_dir(person_id) / RECORD_FILE, updated.to_json())
        return updated

    def remove_voiceprint(self, person_id: str) -> bool:
        """Remove the record (commit point) first, then the artifacts and directory."""
        vp_dir = self._voiceprint_dir(person_id)
        existed = (vp_dir / RECORD_FILE).exists()
        record_path = vp_dir / RECORD_FILE
        if record_path.exists():
            record_path.unlink()
            fsync_dir(vp_dir)
        remove_path(vp_dir)
        return existed

    # Accuracy test (DL-270) ---------------------------------------------------------
    def read_accuracy(self, person_id: str) -> Any:
        """The Person's saved test results; None when there are none that can be read."""
        try:
            return read_json(self._voiceprint_dir(person_id) / ACCURACY_FILE)
        except (OSError, ValueError):
            return None

    def write_accuracy(self, person_id: str, results: dict[str, Any]) -> None:
        atomic_write_json(self._voiceprint_dir(person_id) / ACCURACY_FILE, results)

    def remove_accuracy(self, person_id: str) -> bool:
        return remove_path(self._voiceprint_dir(person_id) / ACCURACY_FILE)

    # Enrollment recordings ----------------------------------------------------------
    def stage_recordings(self, person_id: str, recordings: Sequence[bytes]) -> StagedRecordings:
        """Persist handed-off recordings for processing (swept at startup if abandoned)."""
        staged = self.incoming_dir / f"{person_key(person_id)}.{secrets.token_hex(6)}"
        ensure_private_dir(staged)
        files = []
        try:
            for index, pcm in enumerate(recordings):
                name = f"rec-{index:02d}.pcm"
                atomic_write_bytes(staged / name, bytes(pcm))
                files.append({"name": name, "sha256": _sha256(bytes(pcm)), "bytes": len(pcm)})
            atomic_write_json(
                staged / MANIFEST_FILE,
                {"person_id": person_id, "created_at": utc_now(), "files": files},
            )
        except BaseException:
            remove_path(staged)
            raise
        return StagedRecordings(person_id=person_id, path=staged)

    def discard_staged(self, staged: StagedRecordings) -> None:
        remove_path(staged.path)

    def retain_staged(self, staged: StagedRecordings, audio_contract_version: str) -> None:
        target = self._retained_path(staged.person_id)
        manifest = read_json(staged.path / MANIFEST_FILE)
        manifest["audio_contract_version"] = audio_contract_version
        atomic_write_json(staged.path / MANIFEST_FILE, manifest)
        if target.exists():
            remove_path(target)
        ensure_private_dir(target.parent)
        os.replace(staged.path, target)
        fsync_dir(target.parent)

    def has_retained(self, person_id: str) -> bool:
        return (self._retained_path(person_id) / MANIFEST_FILE).is_file()

    def retained_audio_contract(self, person_id: str) -> str | None:
        try:
            manifest = read_json(self._retained_path(person_id) / MANIFEST_FILE)
        except (OSError, ValueError):
            return None
        value = manifest.get("audio_contract_version")
        return str(value) if value is not None else None

    def load_retained(self, person_id: str) -> list[bytes]:
        path = self._retained_path(person_id)
        manifest = read_json(path / MANIFEST_FILE)
        recordings: list[bytes] = []
        for entry in manifest["files"]:
            data = (path / entry["name"]).read_bytes()
            if _sha256(data) != entry["sha256"]:
                raise ArtifactIntegrityError("retained recording digest mismatch")
            recordings.append(data)
        return recordings

    # Unfinished enrollments (DL-264) ------------------------------------------------
    @staticmethod
    def _read_draft(path: Path) -> EnrollmentDraft | None:
        """The draft in ``path``; None when it has none or it can't be understood."""
        try:
            manifest = read_json(path / MANIFEST_FILE)
            started = datetime.fromisoformat(manifest["started_at"])
            files = [(str(f["name"]), str(f["sha256"])) for f in manifest["files"]]
            person_id = validate_person_id(manifest["person_id"])
        except (OSError, ValueError, KeyError, TypeError, InvalidPersonIdError):
            return None
        if started.tzinfo is None or path.name != person_key(person_id):
            return None
        return EnrollmentDraft(person_id, started, tuple(files))

    def get_draft(self, person_id: str) -> EnrollmentDraft | None:
        """The Person's saved phrases; None when there are none or their time has passed."""
        draft = self._read_draft(self._draft_path(person_id))
        return None if draft is None or draft.expired() else draft

    def list_drafts(self) -> list[EnrollmentDraft]:
        if self._biometric_root is None or not self.drafts_dir.is_dir():
            return []
        drafts = [self._read_draft(entry) for entry in sorted(self.drafts_dir.iterdir())]
        return [d for d in drafts if d is not None and not d.expired()]

    def save_draft_recording(self, person_id: str, index: int, pcm: bytes) -> int:
        """Save one phrase: the next one, or one recorded again. Returns how many are saved.

        The manifest is the commit point: a phrase it doesn't name was never saved. The time
        limit runs from the first phrase and saving another never extends it.
        """
        path = self._draft_path(person_id)
        draft = self.get_draft(person_id)
        if draft is None:
            remove_path(path)
            draft = EnrollmentDraft(person_id, datetime.now(UTC), ())
        if not 0 <= index <= len(draft.files):
            raise ValueError("phrases are saved in order")
        ensure_private_dir(path)
        name = f"rec-{index:02d}.{secrets.token_hex(4)}.pcm"
        atomic_write_bytes(path / name, pcm)
        files = list(draft.files)
        files[index : index + 1] = [(name, _sha256(pcm))]
        atomic_write_json(
            path / MANIFEST_FILE,
            {
                "person_id": person_id,
                "started_at": draft.started_at.isoformat(),
                "files": [{"name": n, "sha256": digest} for n, digest in files],
            },
        )
        for child in list(path.iterdir()):
            if child.name != MANIFEST_FILE and child.name not in {n for n, _ in files}:
                remove_path(child)
        return len(files)

    def load_draft(self, person_id: str) -> list[bytes]:
        draft = self.get_draft(person_id)
        recordings: list[bytes] = []
        for name, digest in draft.files if draft is not None else ():
            data = (self._draft_path(person_id) / name).read_bytes()
            if _sha256(data) != digest:
                raise ArtifactIntegrityError("saved recording digest mismatch")
            recordings.append(data)
        return recordings

    def remove_draft(self, person_id: str) -> bool:
        return remove_path(self._draft_path(person_id))

    def remove_expired_drafts(self) -> int:
        """Delete every draft past its time, and anything there that can't be understood."""
        count = 0
        if self._biometric_root is None or not self.drafts_dir.is_dir():
            return count
        for entry in list(self.drafts_dir.iterdir()):
            draft = self._read_draft(entry)
            if (draft is None or draft.expired()) and remove_path(entry):
                count += 1
        return count

    def remove_all_drafts(self) -> int:
        count = 0
        if self._biometric_root is None or not self.drafts_dir.is_dir():
            return count
        for entry in list(self.drafts_dir.iterdir()):
            if remove_path(entry):
                count += 1
        return count

    def holds_enrollment_state(self, person_id: str) -> bool:
        """Whether any enrollment state remains for ``person_id`` (deletion verification)."""
        prefix = person_key(person_id) + "."
        incoming = self.incoming_dir.is_dir() and any(
            entry.name.startswith(prefix) for entry in self.incoming_dir.iterdir()
        )
        return (
            self._voiceprint_dir(person_id).exists()
            or self._retained_path(person_id).exists()
            or self._draft_path(person_id).exists()
            or incoming
        )

    # Household-scope deletion (Contract D, household scope) -----------------------
    def _biometric_locations(self) -> list[tuple[Path, Path]]:
        """The App-owned biometric locations, each with the parent it must sit in.

        The attached Voice Identity branch's ``voiceprints`` and ``recordings``
        directories, and the same directories in earlier App-owned storage below
        ``/data`` (legacy Phase 2 layout). Nothing else - never the model cache, App
        state, authentication secret, or any directory outside these.
        """
        branch = self._bio()
        return [
            (branch / "voiceprints", branch),
            (branch / "recordings", branch),
            (self._root / "voiceprints", self._root),
            (self._root / "recordings", self._root),
        ]

    @staticmethod
    def _verified_location(location: Path, parent: Path) -> bool:
        """Whether ``location`` exists; raise if it is not a real directory in ``parent``.

        A symlink or a location resolving elsewhere is never followed or deleted.
        """
        if not location.exists() and not location.is_symlink():
            return False
        if location.is_symlink() or not location.is_dir():
            raise UnsafeBiometricLocationError("biometric location is not a plain directory")
        if location.resolve().parent != parent.resolve():
            raise UnsafeBiometricLocationError("biometric location resolves elsewhere")
        return True

    def remove_all_biometric(self) -> int:
        """Delete every entry in every App-owned biometric location.

        Covers Voiceprints (current, incompatible, misplaced, unreadable), retained
        and staged recordings, and legacy ``/data`` artifacts. Every entry is
        attempted; the first error is raised after the rest were tried, so a partial
        deletion is never silent. Symlinks are removed, never followed.
        """
        removed = 0
        first_error: OSError | None = None
        for location, parent in self._biometric_locations():
            if not self._verified_location(location, parent):
                continue
            for entry in list(location.iterdir()):
                try:
                    if remove_path(entry):
                        removed += 1
                except OSError as err:
                    first_error = first_error or err
        if first_error is not None:
            raise first_error
        return removed

    def biometric_evidence_remains(self) -> bool:
        """Whether any entry remains in any App-owned biometric location."""
        for location, parent in self._biometric_locations():
            if self._verified_location(location, parent) and any(location.iterdir()):
                return True
        return False

    # A folder, not a file: Core removes the branch only while it holds no file.
    @property
    def _deleted_marker(self) -> Path:
        return self._bio() / DELETED_MARKER

    def mark_deleted(self) -> None:
        """Mark this branch as the one whose voice data was deleted."""
        self._deleted_marker.mkdir(exist_ok=True)

    def marked_deleted(self) -> bool:
        """Whether this is still that branch; one provisioned since doesn't carry the mark."""
        return self._deleted_marker.is_dir()

    def clear_deleted_mark(self) -> None:
        with contextlib.suppress(FileNotFoundError):
            self._deleted_marker.rmdir()

    def holds_any_recordings(self) -> bool:
        """Whether any retained, saved or handed-off recording remains in the attached branch."""
        if self._biometric_root is None:
            return False
        return any(
            directory.is_dir() and any(directory.iterdir())
            for directory in (self.retained_dir, self.incoming_dir, self.drafts_dir)
        )

    def remove_retained(self, person_id: str) -> bool:
        return remove_path(self._retained_path(person_id))

    def remove_all_retained(self) -> int:
        count = 0
        if self._biometric_root is None or not self.retained_dir.is_dir():
            return count
        for entry in list(self.retained_dir.iterdir()):
            if remove_path(entry):
                count += 1
        return count

    def remove_incoming_for(self, person_id: str) -> int:
        prefix = person_key(person_id) + "."
        count = 0
        if self._biometric_root is None or not self.incoming_dir.is_dir():
            return count
        for entry in list(self.incoming_dir.iterdir()):
            if entry.name.startswith(prefix) and remove_path(entry):
                count += 1
        return count

    def remove_all_incoming(self) -> int:
        count = 0
        if self._biometric_root is None or not self.incoming_dir.is_dir():
            return count
        for entry in list(self.incoming_dir.iterdir()):
            if remove_path(entry):
                count += 1
        return count

    # App lifecycle metadata ---------------------------------------------------------
    def read_app_state(self) -> dict[str, Any]:
        try:
            data = read_json(self.state_file)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def update_app_state(self, **changes: Any) -> dict[str, Any]:
        state = self.read_app_state()
        state.update(changes)
        atomic_write_json(self.state_file, state)
        return state
