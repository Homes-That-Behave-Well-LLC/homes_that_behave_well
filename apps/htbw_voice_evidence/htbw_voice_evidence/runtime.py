"""App runtime orchestration: storage, auth, discovery, model, encoder, retention.

Biometric artifacts live only in the Voice Identity branch of HTBW Connected Storage,
which the runtime discovers and re-discovers (DL-151 Decision 7, #212); operational
state stays in ``/data``.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import sys
import threading
from collections.abc import Callable, Coroutine
from typing import Any

from aiohttp import web

from . import accuracy, const
from .api import create_app
from .calibration import CALIBRATED_COMPATIBILITY_ID, CalibratedMatchLevelMapper
from .comparison import compare
from .encoder import (
    Encoder,
    EncoderContractMismatchError,
    EncoderError,
    EncoderIdentity,
    EncoderInputError,
    OnnxSpeakerEncoder,
    governed_identity,
)
from .external_storage import discover_branch, valid_root_id
from .fsutil import read_json
from .heard import Heard, HeardRequests
from .lifecycle import (
    EncoderUnavailableError,
    EnrollmentCardinalityError,
    InvalidRecordingError,
    RecordingsNotKeptError,
    VoiceprintLifecycle,
)
from .logs import get_logger, log_event
from .match_levels import (
    MatchLevelMapper,
    MatchLevelUncalibratedError,
    UncalibratedMatchLevelMapper,
)
from .model_artifact import (
    GOVERNED_MODEL_PIN,
    AiohttpDownloader,
    Downloader,
    ModelArtifactManager,
    ModelIntegrityError,
    ModelPin,
    ModelState,
)
from .secret_store import SecretStore
from .settings import Settings
from .storage import (
    BiometricWritesBlockedError,
    EvidenceStore,
    StorageError,
    StorageUnavailableError,
    VoiceprintAlreadyExistsError,
    VoiceprintNotFoundError,
    VoiceprintRecord,
    VoiceprintState,
)
from .supervisor import SupervisorClient, SupervisorError

_LOGGER = get_logger("runtime")

RETENTION_OPTION = "retain_enrollment_recordings"
# The opaque storage root identifier HTBW mirrors (Contract A amendment; never a path).
STORAGE_ROOT_OPTION = "voice_identity_root_id"
ROTATE_SECRET_COMMAND = "rotate-secret"

EncoderFactory = Callable[[bytes, EncoderIdentity], Encoder]
# The Match Level calibration for one Voiceprint Compatibility Contract, by its identifier.
MapperFactory = Callable[[str], MatchLevelMapper]


def default_mapper_factory(compatibility_id: str) -> MatchLevelMapper:
    """The measured levels, for the one encoder they were measured with (DL-292)."""
    if compatibility_id == CALIBRATED_COMPATIBILITY_ID:
        return CalibratedMatchLevelMapper()
    return UncalibratedMatchLevelMapper()


def _seconds(pcm: bytes) -> float:
    return len(pcm) / (const.AUDIO_SAMPLE_RATE_HZ * const.AUDIO_SAMPLE_WIDTH_BYTES)


def default_encoder_factory(model_bytes: bytes, identity: EncoderIdentity) -> Encoder:
    return OnnxSpeakerEncoder(model_bytes, identity)


def _root_option(options: dict[str, Any]) -> str | None:
    value = options.get(STORAGE_ROOT_OPTION)
    return value if valid_root_id(value) else None


def parse_stdin_command(line: str) -> str | None:
    """Home Assistant JSON-encodes ``hassio.app_stdin`` input; accept string or object."""
    text = line.strip()
    if not text:
        return None
    try:
        value: Any = json.loads(text)
    except ValueError:
        value = text
    if isinstance(value, dict):
        value = value.get("command")
    return value.strip() if isinstance(value, str) else None


class EvidenceRuntime:
    def __init__(
        self,
        settings: Settings,
        *,
        encoder_factory: EncoderFactory = default_encoder_factory,
        mapper_factory: MapperFactory = default_mapper_factory,
        downloader: Downloader | None = None,
        supervisor: SupervisorClient | None = None,
        model_pin: ModelPin = GOVERNED_MODEL_PIN,
    ) -> None:
        self.settings = settings
        self.store = EvidenceStore(settings.data_dir)
        self.secrets = SecretStore(self.store.secret_file)
        self.model = ModelArtifactManager(
            self.store.models_dir, model_pin, downloader or AiohttpDownloader()
        )
        self._encoder_factory = encoder_factory
        self._mapper_factory = mapper_factory
        self._encoder: Encoder | None = None
        self._encoder_reason: str | None = None
        self.lifecycle: VoiceprintLifecycle | None = None
        if supervisor is None and settings.supervisor_token:
            supervisor = SupervisorClient(
                settings.supervisor_url,
                settings.supervisor_token,
                timeout_s=settings.supervisor_timeout_s,
            )
        self.supervisor = supervisor
        self.storage_ok = False
        # Voice Identity branch: why it is not attached, and whether the attached
        # branch's Voiceprints have been re-validated against the active encoder.
        self.external_storage_reason: str | None = const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED
        # The household-selected root, as HTBW mirrored it into this App's options.
        self.storage_root_id: str | None = None
        self.voiceprints_validated = False
        self._storage_lock = asyncio.Lock()
        self.discovery_uuid: str | None = None
        self.bound_port: int | None = None
        self._runner: web.AppRunner | None = None
        self._tasks: set[asyncio.Task[Any]] = set()
        self._rotation_lock = asyncio.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self.model_ready = asyncio.Event()
        self.last_migration: list[Any] = []
        self.heard = HeardRequests()

    # Encoder access -----------------------------------------------------------------
    @property
    def encoder(self) -> Encoder | None:
        return self._encoder

    # Startup / shutdown -------------------------------------------------------------
    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        await self._init_storage()
        options = await self._read_options_file()
        if options is not None:
            # The selected root must be known before the first discovery pass.
            self.storage_root_id = _root_option(options)
        await self.refresh_external_storage()
        await self._start_http()
        if options is not None:
            await self.reconcile_options(options, force=True)
        self._spawn(self._provision_discovery())
        self._spawn(self.bring_up_model())
        if self.supervisor is not None and self.settings.options_poll_interval_s:
            self._spawn(self._poll_options_loop(self.settings.options_poll_interval_s))
        if self.storage_ok and self.settings.external_storage_refresh_interval_s:
            self._spawn(
                self._external_storage_loop(self.settings.external_storage_refresh_interval_s)
            )
        if self.settings.read_stdin:
            self._start_stdin_reader()
        log_event(_LOGGER, logging.INFO, "app_started", version=const.APP_VERSION)

    async def stop(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        for task in list(self._tasks):
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        if self._runner is not None:
            await self._runner.cleanup()
            self._runner = None
        if self.supervisor is not None:
            await self.supervisor.close()
        log_event(_LOGGER, logging.INFO, "app_stopped")

    def _spawn(self, coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any]:
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def _init_storage(self) -> None:
        try:
            await asyncio.to_thread(self.store.initialize)
            await asyncio.to_thread(self.secrets.load_or_create)
            await asyncio.to_thread(self.store.sweep)
            self.storage_ok = True
        except (StorageUnavailableError, OSError):
            self.storage_ok = False
            self.secrets.use_ephemeral()
            log_event(_LOGGER, logging.ERROR, "storage_unavailable")
            return
        self.lifecycle = VoiceprintLifecycle(self.store, lambda: self._encoder)
        state = self.store.read_app_state()
        stored_uuid = state.get("discovery_uuid")
        self.discovery_uuid = stored_uuid if isinstance(stored_uuid, str) else None
        legacy = await asyncio.to_thread(self.store.legacy_artifact_counts)
        if any(legacy.values()):
            # Phase 2 test-foundation artifacts: never read, promoted or migrated; deleted
            # only by household-scope Contract D (Voice Identity disable).
            log_event(_LOGGER, logging.WARNING, "legacy_data_artifacts_present", **legacy)

    # Voice Identity branch (HTBW Connected Storage) ---------------------------------
    def _detach_external_storage(self, reason: str) -> None:
        if self.store.biometric_root is not None or self.external_storage_reason != reason:
            log_event(_LOGGER, logging.WARNING, "external_storage_detached", reason=reason)
        self.store.set_biometric_root(None)
        self.external_storage_reason = reason
        self.voiceprints_validated = False
        if self.lifecycle is not None and reason == const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED:
            # The branch no longer exists (HTBW removed it after household deletion).
            try:
                self.lifecycle.note_branch_released()
            except (StorageError, OSError):
                log_event(_LOGGER, logging.ERROR, "app_state_write_failed")

    async def refresh_external_storage(self) -> None:
        """Discover, attach, re-validate or detach the Voice Identity branch.

        Runs at startup and periodically: the branch appears when the household enables
        Voice Identity and disappears on disable or when the connection fails. Attaching
        a branch (first time, after reconnect, reinstall or restore) always re-validates
        its Voiceprints before any can be reported current.
        """
        if not self.storage_ok:
            return
        async with self._storage_lock:
            found = await asyncio.to_thread(
                discover_branch, self.settings.share_dir, self.storage_root_id
            )
            if found.branch is None:
                reason = found.reason_code or const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED
                self._detach_external_storage(reason)
                return
            if self.store.biometric_root == found.branch:
                if not await asyncio.to_thread(self.store.is_biometric_available):
                    self._detach_external_storage(const.REASON_EXTERNAL_STORAGE_UNAVAILABLE)
                return
            self.store.set_biometric_root(found.branch)
            self.voiceprints_validated = False
            try:
                await asyncio.to_thread(self.store.initialize_biometric)
                await asyncio.to_thread(self.store.sweep)
            except (StorageError, OSError):
                self._detach_external_storage(const.REASON_EXTERNAL_STORAGE_UNAVAILABLE)
                return
            self.external_storage_reason = None
            log_event(_LOGGER, logging.INFO, "external_storage_attached")
            if self.lifecycle is not None:
                # Lifts the household-deletion write block only for a re-provisioned branch.
                try:
                    self.lifecycle.allow_biometric_writes()
                except (StorageError, OSError):
                    log_event(_LOGGER, logging.ERROR, "app_state_write_failed")
            if self.lifecycle is not None and self.lifecycle.applied_retention is False:
                # Household policy is NO: dispose of any recordings in the attached branch.
                try:
                    await asyncio.to_thread(self.lifecycle.apply_retention, False)
                except (StorageError, OSError):
                    log_event(_LOGGER, logging.ERROR, "retention_apply_failed")
        await self._revalidate_voiceprints()

    async def _revalidate_voiceprints(self) -> None:
        if self._encoder is None or self.lifecycle is None or self.store.biometric_root is None:
            return
        try:
            outcomes = await asyncio.to_thread(self.lifecycle.migrate, None)
        except (StorageError, OSError):
            self._detach_external_storage(const.REASON_EXTERNAL_STORAGE_UNAVAILABLE)
            return
        self.last_migration = outcomes
        self.voiceprints_validated = True
        if outcomes:
            counts: dict[str, int] = {}
            for item in outcomes:
                counts[item.outcome] = counts.get(item.outcome, 0) + 1
            log_event(_LOGGER, logging.INFO, "voiceprints_revalidated", **counts)

    async def _external_storage_loop(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            await self.refresh_external_storage()
            await self.expire_drafts()
            self.heard.forget_old()

    async def expire_drafts(self) -> None:
        """Delete unfinished enrollments whose time has passed (DL-264)."""
        if self.lifecycle is None or self.store.biometric_root is None:
            return
        try:
            await asyncio.to_thread(self.lifecycle.remove_expired_drafts)
        except (StorageError, OSError):
            log_event(_LOGGER, logging.ERROR, "unfinished_enrollment_removal_failed")

    async def _start_http(self) -> None:
        self._runner = web.AppRunner(create_app(self), access_log=None)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.settings.listen_host, self.settings.port)
        await site.start()
        server = getattr(site, "_server", None)
        sockets = getattr(server, "sockets", None) or []
        self.bound_port = sockets[0].getsockname()[1] if sockets else self.settings.port
        log_event(_LOGGER, logging.INFO, "http_listening", port=self.bound_port)

    # Model and encoder --------------------------------------------------------------
    async def bring_up_model(self) -> None:
        """Acquire/verify the pinned model, load the encoder, then reconcile Voiceprints.

        Startup never holds a migration authorization (its transport is later-phase
        scope), so mismatched Voiceprints are only marked incompatible here.
        """
        allow = self.settings.model_auto_download
        state = await self.model.ensure(allow_download=allow)
        retry = self.settings.model_retry_interval_s
        while state is not ModelState.VALID and allow and retry:
            await asyncio.sleep(retry)
            state = await self.model.ensure(allow_download=True)
        if state is ModelState.VALID:
            await asyncio.to_thread(self.load_encoder)
            await self._revalidate_voiceprints()
        self.model_ready.set()

    def load_encoder(self) -> Encoder | None:
        """Verify the artifact digest (every load) and construct the encoder."""
        try:
            model_bytes = self.model.read_verified()
        except ModelIntegrityError:
            self._encoder = None
            self._encoder_reason = None
            log_event(_LOGGER, logging.ERROR, "model_verification_failed")
            return None
        identity = governed_identity(self.model.pin.sha256)
        try:
            encoder = self._encoder_factory(model_bytes, identity)
        except EncoderContractMismatchError:
            self._encoder = None
            self._encoder_reason = const.REASON_ENCODER_CONTRACT_MISMATCH
            log_event(_LOGGER, logging.ERROR, "encoder_contract_mismatch")
            return None
        except Exception:  # any construction failure leaves the App unavailable
            self._encoder = None
            self._encoder_reason = const.REASON_ENCODER_LOAD_FAILED
            log_event(_LOGGER, logging.ERROR, "encoder_load_failed")
            return None
        self._encoder = encoder
        self._encoder_reason = None
        log_event(
            _LOGGER,
            logging.INFO,
            "encoder_loaded",
            compatibility_id=encoder.identity.compatibility_id,
        )
        return encoder

    # Discovery and secret rotation --------------------------------------------------
    def _discovery_config(self) -> dict[str, Any]:
        return {
            "host": self.settings.advertised_host,
            "port": self.settings.port,
            "api_secret": self.secrets.current(),
        }

    def _remember_uuid(self, uuid: str | None) -> None:
        self.discovery_uuid = uuid
        if self.storage_ok:
            with contextlib.suppress(OSError):
                self.store.update_app_state(discovery_uuid=uuid)

    async def _provision_discovery(self) -> bool:
        if self.supervisor is None:
            log_event(
                _LOGGER,
                logging.WARNING,
                "discovery_skipped",
                detail="no Supervisor token; manual provisioning required",
            )
            return False
        previous = self.discovery_uuid
        attempts = max(1, self.settings.discovery_attempts)
        for attempt in range(1, attempts + 1):
            try:
                uuid = await self.supervisor.post_discovery(
                    const.DISCOVERY_SERVICE, self._discovery_config()
                )
            except SupervisorError as err:
                log_event(
                    _LOGGER, logging.WARNING, "discovery_failed", attempt=attempt, error=str(err)
                )
                if attempt < attempts:
                    await asyncio.sleep(self.settings.discovery_retry_delay_s)
                continue
            if previous and previous != uuid:
                with contextlib.suppress(SupervisorError):
                    await self.supervisor.delete_discovery(previous)
            self._remember_uuid(uuid)
            log_event(_LOGGER, logging.INFO, "discovery_sent", uuid=uuid)
            return True
        return False

    async def rotate_secret(self) -> bool:
        async with self._rotation_lock:
            try:
                await asyncio.to_thread(self.secrets.rotate)
            except OSError:
                log_event(_LOGGER, logging.ERROR, "secret_rotation_failed")
                return False
            log_event(_LOGGER, logging.INFO, "secret_rotated")
            if self.supervisor is None:
                log_event(
                    _LOGGER,
                    logging.WARNING,
                    "discovery_skipped",
                    detail="no Supervisor token; manual provisioning required",
                )
                return True
            old_uuid = self.discovery_uuid
            if old_uuid:
                try:
                    await self.supervisor.delete_discovery(old_uuid)
                except SupervisorError as err:
                    log_event(_LOGGER, logging.WARNING, "discovery_delete_failed", error=str(err))
                self._remember_uuid(None)
            return await self._provision_discovery()

    async def handle_stdin_line(self, line: str) -> None:
        command = parse_stdin_command(line)
        if command is None:
            return
        if command == ROTATE_SECRET_COMMAND:
            await self.rotate_secret()
        else:
            log_event(_LOGGER, logging.WARNING, "stdin_command_unknown")

    def _start_stdin_reader(self) -> None:
        loop = self._loop
        assert loop is not None

        def reader() -> None:
            for raw in sys.stdin:
                asyncio.run_coroutine_threadsafe(self.handle_stdin_line(raw), loop)

        threading.Thread(target=reader, name="stdin-reader", daemon=True).start()

    # Retention options --------------------------------------------------------------
    async def _read_options_file(self) -> dict[str, Any] | None:
        try:
            options = await asyncio.to_thread(read_json, self.settings.options_file)
        except (OSError, ValueError):
            log_event(_LOGGER, logging.WARNING, "options_unavailable")
            return None
        return options if isinstance(options, dict) else None

    async def apply_storage_selection(self, options: dict[str, Any]) -> bool:
        """Follow the household-selected root HTBW mirrored; re-discover when it changes."""
        root_id = _root_option(options)
        if root_id == self.storage_root_id:
            return False
        self.storage_root_id = root_id
        log_event(_LOGGER, logging.INFO, "storage_selection_changed", selected=root_id is not None)
        await self.refresh_external_storage()
        return True

    async def reconcile_options(self, options: dict[str, Any], *, force: bool = False) -> bool:
        value = options.get(RETENTION_OPTION)
        if not isinstance(value, bool) or self.lifecycle is None:
            return False
        if not force and value == self.lifecycle.applied_retention:
            return False
        try:
            await asyncio.to_thread(self.lifecycle.apply_retention, value)
        except (StorageError, OSError):
            # Not applied: Contract A keeps reporting the previous value, so HTBW sees
            # the divergence; the next poll retries.
            log_event(_LOGGER, logging.ERROR, "retention_apply_failed")
            return False
        return True

    async def poll_options_once(self) -> bool:
        if self.supervisor is None:
            return False
        try:
            options = await self.supervisor.get_own_options()
        except SupervisorError as err:
            log_event(_LOGGER, logging.WARNING, "options_poll_failed", error=str(err))
            return False
        await self.apply_storage_selection(options)
        return await self.reconcile_options(options)

    async def _poll_options_loop(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            await self.poll_options_once()

    # Contract A ---------------------------------------------------------------------
    def _storage_available(self) -> bool:
        return self.storage_ok and self.store.is_available()

    def _external_storage_available(self) -> bool:
        # Cached from the last refresh pass: never stats a network share on the loop.
        return self.store.biometric_root is not None and self.external_storage_reason is None

    def availability(self) -> tuple[str, str | None]:
        if not self._storage_available():
            return "unavailable", const.REASON_STORAGE_UNAVAILABLE
        if not self._external_storage_available():
            return "unavailable", (
                self.external_storage_reason or const.REASON_EXTERNAL_STORAGE_UNAVAILABLE
            )
        if self.model.state is not ModelState.VALID:
            return "unavailable", self.model.reason_code
        if self._encoder is None:
            if self._encoder_reason == const.REASON_ENCODER_CONTRACT_MISMATCH:
                return "incompatible", self._encoder_reason
            return "unavailable", self._encoder_reason or const.REASON_STARTING
        if not self.voiceprints_validated:
            return "unavailable", const.REASON_STARTING
        return "available", None

    def _voiceprints_payload(self) -> list[dict[str, Any]]:
        # Only re-validated state is reported: while the App is unavailable, Voiceprint
        # existence is unknown (Contract A), never inferred from unvalidated files.
        if self.availability()[0] != "available":
            return []
        active = self._encoder.identity.compatibility_id if self._encoder else None
        entries = []
        for record in self.store.list_voiceprints():
            current = record.state is VoiceprintState.CURRENT and (
                active is None or record.compatibility_id == active
            )
            entries.append(
                {
                    "person_id": record.person_id,
                    "voiceprint_exists": True,
                    "voiceprint_state": "current" if current else "incompatible",
                    "retained_recordings": self.store.has_retained(record.person_id),
                }
            )
        return entries

    def status_payload(self) -> dict[str, Any]:
        status, reason = self.availability()
        identity = self._encoder.identity if self._encoder is not None else None
        pin = self.model.pin
        return {
            "contract_version": const.CONTRACT_VERSION,
            "app_version": const.APP_VERSION,
            "status": status,
            "reason_code": reason,
            "compatibility_id": identity.compatibility_id if identity else None,
            "encoder_family": identity.encoder_family if identity else None,
            "encoder_version": identity.encoder_version if identity else None,
            "audio_contract_version": identity.audio_contract_version if identity else None,
            "model_artifact": {
                "state": self.model.state.value,
                "model_id": pin.model_id,
                "revision": pin.revision,
                "sha256": pin.sha256,
            },
            "storage": {
                "state": (
                    "available"
                    if self._storage_available() and self._external_storage_available()
                    else "unavailable"
                )
            },
            "optional_capabilities": [
                const.CAPABILITY_ENROLLMENT,
                const.CAPABILITY_ENROLLMENT_RESUME,
                const.CAPABILITY_ACCURACY_TEST,
                *(
                    [
                        const.CAPABILITY_COMPARISON,
                        const.CAPABILITY_TRAINING,
                        const.CAPABILITY_LEARNING,
                    ]
                    if identity and self._mapper_factory(identity.compatibility_id).calibrated
                    else []
                ),
            ],
            "retention": {
                "applied_retain_enrollment_recordings": (
                    self.lifecycle.applied_retention if self.lifecycle else None
                )
            },
            # The storage root identifier being applied (never a path), so HTBW can detect
            # divergence and re-mirror, as for retention (Contract A amendment).
            "storage_selection": {"root_id": self.storage_root_id},
            "voiceprints": self._voiceprints_payload(),
            "unfinished_enrollments": self._drafts_payload(),
        }

    def _drafts_payload(self) -> list[dict[str, Any]]:
        """How far each unfinished enrollment got, and when what it saved is deleted."""
        if self.availability()[0] != "available":
            return []
        return [
            {
                "person_id": draft.person_id,
                "saved_recordings": len(draft.files),
                "expires_at": draft.expires_at.isoformat(),
            }
            for draft in self.store.list_drafts()
        ]

    def save_recording(self, person_id: str, index: int, pcm: bytes) -> dict[str, Any]:
        """Contract B: save one phrase of an unfinished enrollment (blocking)."""
        reason: str | None = None
        saved: int | None = None
        if self.lifecycle is None or self.availability()[0] != "available":
            reason = const.REASON_APP_UNAVAILABLE
        else:
            try:
                saved = self.lifecycle.save_recording(person_id, index, pcm)
            except (
                EnrollmentCardinalityError,
                InvalidRecordingError,
                RecordingsNotKeptError,
            ) as err:
                reason = err.reason_code
            except VoiceprintAlreadyExistsError:
                reason = const.REASON_VOICEPRINT_EXISTS
            except BiometricWritesBlockedError:
                reason = const.REASON_VOICE_DATA_DELETED
            except (StorageError, OSError, ValueError):
                reason = const.REASON_ENROLLMENT_STORAGE_ERROR
        outcome = "saved" if reason is None else "enrollment_failed"
        if reason is not None:
            log_event(_LOGGER, logging.WARNING, "enrollment_phrase_not_saved", reason=reason)
        return {
            "person_id": person_id,
            "outcome": outcome,
            "reason_code": reason,
            "saved_recordings": saved,
        }

    def create_enrollment(self, person_id: str, recordings: list[bytes] | None) -> dict[str, Any]:
        """Contract B for one ``person_id`` (blocking; the API runs it off the loop).

        ``recordings`` None uses the ten saved phrases (DL-264). The lifecycle keeps or
        disposes of the recordings by the household setting; recordings handed over here are
        always disposed of on failure.
        """
        reason: str | None = None
        if self.lifecycle is None or self.availability()[0] != "available":
            reason = const.REASON_APP_UNAVAILABLE
        else:
            try:
                if recordings is None:
                    self.lifecycle.create_from_saved(person_id)
                else:
                    self.lifecycle.create_voiceprint(person_id, recordings)
            except (
                EnrollmentCardinalityError,
                InvalidRecordingError,
                EncoderUnavailableError,
            ) as err:
                reason = err.reason_code
            except VoiceprintAlreadyExistsError:
                reason = const.REASON_VOICEPRINT_EXISTS
            except EncoderError:
                reason = const.REASON_ENROLLMENT_ENCODER_FAILED
            except BiometricWritesBlockedError:
                reason = const.REASON_VOICE_DATA_DELETED
            except (StorageError, OSError, ValueError):
                reason = const.REASON_ENROLLMENT_STORAGE_ERROR
        outcome = "created" if reason is None else "enrollment_failed"
        log_event(_LOGGER, logging.INFO, "contract_b_enrollment", outcome=outcome, reason=reason)
        return {"person_id": person_id, "outcome": outcome, "reason_code": reason}

    def compare_voice(
        self, request_id: str, pcm: bytes, language: str | None = None
    ) -> dict[str, Any]:
        """Contract C for one voice sample (blocking; the API runs it off the loop).

        Either one Match Level for every current Voiceprint, or one technical outcome. The
        sample is held in memory only and is never stored or logged.
        """
        encoder = self._encoder
        answer: dict[str, Any] = {
            "request_id": request_id,
            "compatibility_id": encoder.identity.compatibility_id if encoder else None,
        }
        outcome, reason, matches = self._compare(encoder, request_id, pcm, language)
        log_event(_LOGGER, logging.INFO, "contract_c_comparison", outcome=outcome, reason=reason)
        if matches is None:
            return {**answer, "outcome": outcome, "reason_code": reason}
        return {**answer, "results": [{"matches": matches}]}

    def _compare(
        self, encoder: Encoder | None, request_id: str, pcm: bytes, language: str | None
    ) -> tuple[str, str | None, list[dict[str, str]] | None]:
        status, reason = self.availability()
        if encoder is None or status != "available":
            return status, reason, None
        active = encoder.identity.compatibility_id
        try:
            records = self.store.list_voiceprints()
            current = [
                record
                for record in records
                if record.state is VoiceprintState.CURRENT and record.compatibility_id == active
            ]
            if not current:
                if records:
                    return const.OUTCOME_INCOMPATIBLE, const.REASON_VOICEPRINTS_INCOMPATIBLE, None
                return const.OUTCOME_UNAVAILABLE, const.REASON_NO_CURRENT_VOICEPRINT, None
            mapper = self._mapper_factory(active)
            if not mapper.calibrated:
                return const.OUTCOME_UNAVAILABLE, MatchLevelUncalibratedError.reason_code, None
            if not any(pcm):
                raise EncoderInputError("the sample is silent")
            vector = encoder.embed(pcm)
            levels = compare(
                vector,
                {record.person_id: self.store.load_embeddings(record) for record in current},
                mapper,
                language=language,
                seconds=_seconds(pcm),
            )
        except EncoderInputError:
            return const.OUTCOME_NO_USABLE_OBSERVATION, const.REASON_UNSUPPORTED_SAMPLE, None
        except EncoderError:
            return (
                const.OUTCOME_COMPARISON_FAILED,
                const.REASON_ENROLLMENT_ENCODER_FAILED,
                None,
            )
        except (StorageError, OSError, ValueError):
            return const.OUTCOME_COMPARISON_FAILED, const.REASON_ENROLLMENT_STORAGE_ERROR, None
        self.heard.add(request_id, Heard(vector, _seconds(pcm), language, active, levels))
        return (
            "compared",
            None,
            [{"person_id": key, "match_level": level.value} for key, level in levels.items()],
        )

    def _current_voiceprints(self, compatibility_id: str) -> dict[str, VoiceprintRecord]:
        return {
            record.person_id: record
            for record in self.store.list_voiceprints()
            if record.state is VoiceprintState.CURRENT
            and record.compatibility_id == compatibility_id
        }

    def score_accuracy(
        self,
        person_id: str,
        command: int,
        distance: str,
        length: str,
        pcm: bytes,
        language: str | None = None,
    ) -> dict[str, Any]:
        """Score one command ``person_id`` read for the accuracy test (blocking; DL-270).

        The sample is held in memory only. Answers ``scored`` with its Match Levels, or why
        not; never the score.
        """
        outcome, reason = self._score_accuracy(person_id, command, distance, length, pcm)
        log_event(_LOGGER, logging.INFO, "accuracy_sample", outcome=outcome, reason=reason)
        answer = {"person_id": person_id, "outcome": outcome, "reason_code": reason}
        if outcome != "scored":
            return answer
        encoder = self._encoder
        current = self._current_voiceprints(encoder.identity.compatibility_id) if encoder else {}
        read = self._read_commands(current[person_id], language) if person_id in current else []
        latest = read[-1] if read else {}
        return {**answer, **{key: latest.get(key) for key in ("level_before", "level_now")}}

    def _read_commands(
        self, record: VoiceprintRecord, language: str | None
    ) -> list[dict[str, Any]]:
        """The commands read, in order, each with its two Match Levels (DL-292).

        ``level_before`` is with the enrollment phrases alone and ``level_now`` with the
        commands read before it too. None when the encoder has no calibration.
        """
        trials = accuracy.from_json(
            self.store.read_accuracy(record.person_id), record.compatibility_id
        )
        mapper = self._mapper_factory(record.compatibility_id)
        levels: list[tuple[str | None, str | None]] = [(None, None)] * len(trials)
        if trials and mapper.calibrated:
            try:
                found = accuracy.matches(self.store.load_embeddings(record), trials)
            except (EncoderError, StorageError, OSError, ValueError):
                found = []
            if found:
                levels = [
                    (
                        mapper.map(before, language=language, seconds=trial.seconds).value,
                        mapper.map(now, language=language, seconds=trial.seconds).value,
                    )
                    for (before, now), trial in zip(found, trials, strict=True)
                ]
        return [
            {
                "command": trial.command,
                "distance": trial.distance,
                "level_before": before,
                "level_now": now,
            }
            for trial, (before, now) in zip(trials, levels, strict=True)
        ]

    def _score_accuracy(
        self, person_id: str, command: int, distance: str, length: str, pcm: bytes
    ) -> tuple[str, str | None]:
        encoder = self._encoder
        status, reason = self.availability()
        if encoder is None or self.lifecycle is None or status != "available":
            return const.OUTCOME_UNAVAILABLE, reason
        try:
            current = self._current_voiceprints(encoder.identity.compatibility_id)
            if person_id not in current:
                return const.OUTCOME_UNAVAILABLE, const.REASON_NO_CURRENT_VOICEPRINT
            if not any(pcm):
                raise EncoderInputError("the sample is silent")
            sample = encoder.embed(pcm)
            prints = {key: self.store.load_embeddings(record) for key, record in current.items()}
            # Without anything added: a command read again must not be compared with itself.
            prints[person_id] = accuracy.enrolled_part(prints[person_id])
            own, others = accuracy.score(sample, prints, person_id)
            self.lifecycle.save_accuracy(
                current[person_id],
                accuracy.Trial(
                    command,
                    distance,
                    length,
                    round(_seconds(pcm), 2),
                    own,
                    others,
                    tuple(float(value) for value in sample),
                ),
            )
        except EncoderInputError:
            return const.OUTCOME_NO_USABLE_OBSERVATION, const.REASON_UNSUPPORTED_SAMPLE
        except EncoderError:
            return const.OUTCOME_COMPARISON_FAILED, const.REASON_ENROLLMENT_ENCODER_FAILED
        except VoiceprintNotFoundError:
            return const.OUTCOME_UNAVAILABLE, const.REASON_NO_CURRENT_VOICEPRINT
        except (StorageError, OSError, ValueError):
            return const.OUTCOME_COMPARISON_FAILED, const.REASON_ENROLLMENT_STORAGE_ERROR
        return "scored", None

    def accuracy_results(self, language: str | None = None) -> dict[str, Any]:
        """What the accuracy test found so far: counts and Match Levels (blocking; DL-270)."""
        encoder = self._encoder
        status, reason = self.availability()
        if encoder is None or status != "available":
            return {"outcome": const.OUTCOME_UNAVAILABLE, "reason_code": reason}
        active = encoder.identity.compatibility_id
        people = []
        for person_id, record in self._current_voiceprints(active).items():
            trials = accuracy.from_json(self.store.read_accuracy(person_id), active)
            people.append(
                {
                    "person_id": person_id,
                    "read": self._read_commands(record, language),
                    "groups": accuracy.summarize(trials),
                    "added": max(0, record.embedding_count - const.ENROLLMENT_RECORDING_COUNT),
                }
            )
        return {"outcome": "reported", "reason_code": None, "people": people}

    def keep_commands(self, person_id: str) -> dict[str, Any]:
        """Add the commands read to the Person's Voiceprint (blocking; DL-292)."""
        return self._change_voiceprint(person_id, "kept", keep=True)

    def forget_added(self, person_id: str) -> dict[str, Any]:
        """Take everything added to the Voiceprint out again (blocking; DL-269)."""
        return self._change_voiceprint(person_id, "reset", keep=False)

    def learn(self, person_id: str, request_id: str) -> dict[str, Any]:
        """Add a request just compared to the Voiceprint of who made it (blocking; DL-269).

        BehavesWell Core says who asked, from more than the voice. The App still refuses one that
        didn't clearly match that Person. A request can be used once, within a minute.
        """
        heard = self.heard.take(request_id)
        status, reason = self.availability()
        outcome, added = "not_changed", None
        if self.lifecycle is None or status != "available":
            outcome = const.OUTCOME_UNAVAILABLE
        elif heard is None:
            reason = const.REASON_NOT_HEARD
        elif not heard.clearly(person_id):
            reason = const.REASON_NOT_CLEAR
        else:
            try:
                mapper = self._mapper_factory(heard.compatibility_id)
                added = self.lifecycle.learn(person_id, heard, mapper)
                if added is None:
                    reason = const.REASON_NOT_CLEAR
                else:
                    outcome = "learned"
            except VoiceprintNotFoundError:
                reason = const.REASON_NO_CURRENT_VOICEPRINT
            except (
                EncoderUnavailableError,
                EncoderError,
                MatchLevelUncalibratedError,
                StorageError,
                OSError,
                ValueError,
            ):
                reason = const.REASON_ENROLLMENT_STORAGE_ERROR
        log_event(_LOGGER, logging.INFO, "voiceprint_learning", outcome=outcome, reason=reason)
        return {
            "person_id": person_id,
            "outcome": outcome,
            "reason_code": reason,
            "added": added,
        }

    def _change_voiceprint(self, person_id: str, done: str, *, keep: bool) -> dict[str, Any]:
        status, reason = self.availability()
        if self.lifecycle is None or status != "available":
            outcome = const.OUTCOME_UNAVAILABLE
        else:
            outcome = "not_changed"
            try:
                if not keep:
                    self.lifecycle.forget_added(person_id)
                elif not self.lifecycle.keep_commands(person_id):
                    reason = const.REASON_NOTHING_TO_KEEP
                if reason is None:
                    outcome = done
            except VoiceprintNotFoundError:
                reason = const.REASON_NO_CURRENT_VOICEPRINT
            except (EncoderUnavailableError, StorageError, OSError, ValueError):
                reason = const.REASON_ENROLLMENT_STORAGE_ERROR
        log_event(_LOGGER, logging.INFO, "voiceprint_training", outcome=outcome, reason=reason)
        return {"person_id": person_id, "outcome": outcome, "reason_code": reason}

    def delete_accuracy(self, person_id: str) -> dict[str, Any]:
        """Delete the Person's accuracy test results; their Voiceprint stays (blocking)."""
        reason: str | None = None
        if self.lifecycle is None or not self._external_storage_available():
            reason = const.REASON_EXTERNAL_STORAGE_UNAVAILABLE
        else:
            try:
                self.lifecycle.delete_accuracy(person_id)
            except (StorageError, OSError):
                reason = const.REASON_ENROLLMENT_STORAGE_ERROR
        outcome = "deleted" if reason is None else "delete_failed"
        return {"person_id": person_id, "outcome": outcome, "reason_code": reason}

    def delete_enrollment(self, person_id: str) -> dict[str, Any]:
        """Contract D for one ``person_id`` (blocking; the API runs it off the loop).

        Works whenever the Voice Identity branch is attached: deletion needs no model
        or encoder. Never reports ``deleted`` while biometric evidence remains.
        """
        self.heard.clear()
        if self.lifecycle is None or not self.storage_ok:
            return {
                "person_id": person_id,
                "outcome": "delete_failed",
                "reason_code": const.REASON_STORAGE_UNAVAILABLE,
            }
        if self.store.biometric_root is None:
            return {
                "person_id": person_id,
                "outcome": "delete_failed",
                "reason_code": self.external_storage_reason
                or const.REASON_EXTERNAL_STORAGE_UNAVAILABLE,
            }
        outcome, reason = self.lifecycle.delete_enrollment_verified(person_id)
        log_event(_LOGGER, logging.INFO, "contract_d_delete", outcome=outcome, reason=reason)
        return {"person_id": person_id, "outcome": outcome, "reason_code": reason}

    def delete_household(self) -> dict[str, Any]:
        """Contract D, household scope (blocking; the API runs it off the loop).

        Needs the attached Voice Identity branch: without it, what exists there cannot
        be deleted or verified, so the result is ``delete_failed`` - never ``deleted``.
        """
        self.heard.clear()
        if self.lifecycle is None or not self.storage_ok:
            return {
                "scope": "household",
                "outcome": "delete_failed",
                "reason_code": const.REASON_STORAGE_UNAVAILABLE,
            }
        if self.store.biometric_root is None:
            return {
                "scope": "household",
                "outcome": "delete_failed",
                "reason_code": self.external_storage_reason
                or const.REASON_EXTERNAL_STORAGE_UNAVAILABLE,
            }
        outcome, reason = self.lifecycle.delete_household_verified()
        log_event(
            _LOGGER, logging.INFO, "contract_d_household_delete", outcome=outcome, reason=reason
        )
        return {"scope": "household", "outcome": outcome, "reason_code": reason}

    def health_payload(self) -> dict[str, Any]:
        status, reason = self.availability()
        return {
            "status": status,
            "reason_code": reason,
            "checks": {
                "process": True,
                "model": self.model.state is ModelState.VALID,
                "encoder": self._encoder is not None,
                "storage": self._storage_available(),
                "external_storage": self._external_storage_available(),
            },
        }
