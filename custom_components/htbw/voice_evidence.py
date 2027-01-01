"""HTBW Integration side of the Voice Evidence App boundary (Issue #162).

The Voice Evidence App is an external runtime (DL-50 D1/D4). This module is
the Integration's only connection to it: a Contract A (handshake and
synchronization) client over the App's private, authenticated API, plus the
household configuration mirror for "Retain Enrollment Recordings".

Boundaries this module keeps (docs/contracts/identity-contract.md):
- It never loads a model, encodes audio, compares voices, or emulates the App
  when it is absent (DL-41, DL-50 D2). App absence is a named outcome only.
- It stores no biometric artifact. Contract A carries Voiceprint existence by
  person_id, never a Voiceprint, embedding, recording, or raw score.
- It never pushes a retention policy or disposition through Contracts A-D. The
  household setting is mirrored into the App's own official app options (Owner
  decision, #162); the App reads its options and owns every artifact decision.
- Every App call is bounded by a timeout; Home Assistant startup never waits on
  the App, and App failure never fails the household entry or any Room.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import (
    CONF_API_SECRET,
    CONF_APP_SLUG,
    CONF_HOST,
    CONF_PORT,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_EVIDENCE,
    CONF_VOICE_IDENTITY_ENABLED,
    RETENTION_RETAIN,
    VOICE_EVIDENCE_CONTRACT_MAJOR,
    VOICE_EVIDENCE_ENROLL_TIMEOUT_SECONDS,
    VOICE_EVIDENCE_REASON_OUTCOMES,
    VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS,
    VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS,
    VOICE_EVIDENCE_TRANSIENT_OUTCOMES,
    VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD,
    ExternalStorageOutcome,
    VoiceEvidenceOutcome,
)
from .models import HTBWConfigEntry
from .repairs_support import (
    async_create_retention_sync_issue,
    async_delete_retention_sync_issue,
    async_project_voice_evidence_issue,
)
from .storage import household_setting

_LOGGER = logging.getLogger(__name__)

APP_OPTION_RETAIN = "retain_enrollment_recordings"
# The opaque identifier of the household-selected storage root (Contract A amendment, #212).
APP_OPTION_STORAGE_ROOT = "voice_identity_root_id"
_STATUS_VALUES = {"available", "unavailable", "incompatible"}
_VOICEPRINT_STATES = {"current", "incompatible"}


@dataclass(frozen=True, slots=True)
class VoiceEvidenceConnection:
    """App endpoint and credential provisioned through Supervisor Discovery."""

    host: str
    port: int
    api_secret: str
    app_slug: str | None = None

    @classmethod
    def from_entry(cls, entry: HTBWConfigEntry) -> VoiceEvidenceConnection | None:
        """Return the stored connection, or None when the App was never provisioned."""
        raw = entry.data.get(CONF_VOICE_EVIDENCE)
        if not isinstance(raw, dict):
            return None
        host, port, secret = raw.get(CONF_HOST), raw.get(CONF_PORT), raw.get(CONF_API_SECRET)
        if not isinstance(host, str) or not host or not isinstance(secret, str) or not secret:
            return None
        try:
            port_number = int(port)  # type: ignore[arg-type]
        except TypeError, ValueError:
            return None
        if not 0 < port_number < 65536:
            return None
        slug = raw.get(CONF_APP_SLUG)
        return cls(host, port_number, secret, slug if isinstance(slug, str) else None)

    def __repr__(self) -> str:
        """Never render the secret."""
        return (
            f"VoiceEvidenceConnection(host=<redacted>, port={self.port}, app_slug={self.app_slug})"
        )


@dataclass(frozen=True, slots=True)
class VoiceprintState:
    """Contract A synchronization state for one person_id. No biometric content."""

    person_id: str
    voiceprint_exists: bool
    voiceprint_state: str
    retained_recordings: bool


@dataclass(frozen=True, slots=True)
class UnfinishedEnrollment:
    """How far one Person's saved enrollment got, and when the App deletes it (DL-264)."""

    person_id: str
    saved_recordings: int
    expires_at: str


@dataclass(frozen=True, slots=True)
class VoiceEvidenceStatus:
    """A validated Contract A status report."""

    contract_version: str
    app_version: str | None
    status: str
    reason_code: str | None
    compatibility_id: str | None
    encoder_family: str | None
    encoder_version: str | None
    audio_contract_version: str | None
    model_state: str | None
    optional_capabilities: tuple[str, ...]
    applied_retain_enrollment_recordings: bool | None
    voiceprints: tuple[VoiceprintState, ...]
    # Enrollments saved part way (DL-264); an App without them reports none.
    unfinished: tuple[UnfinishedEnrollment, ...] = ()
    # The storage root identifier the App applies; supported only by Apps reporting it.
    storage_selection_supported: bool = False
    applied_storage_root_id: str | None = None


class MalformedStatusError(ValueError):
    """The App returned a Contract A payload HTBW cannot accept (rejected, never partially used)."""


def _parse_unfinished(raw: Any) -> tuple[UnfinishedEnrollment, ...]:
    if not isinstance(raw, list):
        raise MalformedStatusError("unfinished_enrollments is not a list")
    found: dict[str, UnfinishedEnrollment] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise MalformedStatusError("unfinished enrollment is not an object")
        person_id = item.get("person_id")
        saved = item.get("saved_recordings")
        expires_at = item.get("expires_at")
        if (
            not isinstance(person_id, str)
            or not person_id
            or person_id in found
            or type(saved) is not int
            or not isinstance(expires_at, str)
            or dt_util.parse_datetime(expires_at) is None
        ):
            raise MalformedStatusError("invalid unfinished enrollment")
        found[person_id] = UnfinishedEnrollment(person_id, saved, expires_at)
    return tuple(found.values())


def parse_status(payload: Any) -> VoiceEvidenceStatus:
    """Validate a Contract A status payload, rejecting anything malformed."""
    if not isinstance(payload, dict):
        raise MalformedStatusError("status payload is not an object")
    contract_version = payload.get("contract_version")
    status = payload.get("status")
    if not isinstance(contract_version, str) or status not in _STATUS_VALUES:
        raise MalformedStatusError("missing contract_version or status")

    def _opt_str(key: str) -> str | None:
        value = payload.get(key)
        if value is not None and not isinstance(value, str):
            raise MalformedStatusError(f"{key} is not a string")
        return value

    capabilities = payload.get("optional_capabilities", [])
    if not isinstance(capabilities, list) or not all(isinstance(c, str) for c in capabilities):
        raise MalformedStatusError("optional_capabilities is not a list of strings")

    retention = payload.get("retention") or {}
    applied = (
        retention.get("applied_retain_enrollment_recordings")
        if isinstance(retention, dict)
        else None
    )
    if applied is not None and not isinstance(applied, bool):
        raise MalformedStatusError("applied retention is not a boolean")

    selection = payload.get("storage_selection")
    selection_supported = isinstance(selection, dict)
    applied_root = selection.get("root_id") if isinstance(selection, dict) else None
    if applied_root is not None and not isinstance(applied_root, str):
        raise MalformedStatusError("storage_selection root_id is not a string")

    model = payload.get("model_artifact")
    model_state = model.get("state") if isinstance(model, dict) else None

    voiceprints: list[VoiceprintState] = []
    raw_voiceprints = payload.get("voiceprints", [])
    if not isinstance(raw_voiceprints, list):
        raise MalformedStatusError("voiceprints is not a list")
    seen: set[str] = set()
    for item in raw_voiceprints:
        if not isinstance(item, dict):
            raise MalformedStatusError("voiceprint entry is not an object")
        person_id = item.get("person_id")
        exists = item.get("voiceprint_exists")
        state = item.get("voiceprint_state")
        retained = item.get("retained_recordings")
        if (
            not isinstance(person_id, str)
            or not person_id
            or person_id in seen
            or not isinstance(exists, bool)
            or state not in _VOICEPRINT_STATES
            or not isinstance(retained, bool)
        ):
            raise MalformedStatusError("invalid voiceprint entry")
        seen.add(person_id)
        voiceprints.append(VoiceprintState(person_id, exists, state, retained))

    return VoiceEvidenceStatus(
        contract_version=contract_version,
        app_version=_opt_str("app_version"),
        status=status,
        reason_code=_opt_str("reason_code"),
        compatibility_id=_opt_str("compatibility_id"),
        encoder_family=_opt_str("encoder_family"),
        encoder_version=_opt_str("encoder_version"),
        audio_contract_version=_opt_str("audio_contract_version"),
        model_state=model_state if isinstance(model_state, str) else None,
        optional_capabilities=tuple(capabilities),
        applied_retain_enrollment_recordings=applied,
        voiceprints=tuple(voiceprints),
        unfinished=_parse_unfinished(payload.get("unfinished_enrollments", [])),
        storage_selection_supported=selection_supported,
        applied_storage_root_id=applied_root,
    )


def contract_compatible(contract_version: str) -> bool:
    """Return whether the App speaks a compatible Contract A major version."""
    major, _, _ = contract_version.partition(".")
    return major.isdigit() and int(major) == VOICE_EVIDENCE_CONTRACT_MAJOR


async def async_fetch_status(
    hass: HomeAssistant, connection: VoiceEvidenceConnection
) -> tuple[VoiceEvidenceOutcome, VoiceEvidenceStatus | None, str | None]:
    """Run one bounded Contract A status request and classify the DL-41 outcome."""
    session = async_get_clientsession(hass)
    url = f"http://{connection.host}:{connection.port}/v1/status"
    try:
        async with asyncio.timeout(VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS):
            async with session.get(
                url,
                headers={"Authorization": f"Bearer {connection.api_secret}"},
                allow_redirects=False,
            ) as response:
                if response.status in (401, 403):
                    return VoiceEvidenceOutcome.AUTHENTICATION_FAILED, None, "credential_rejected"
                if response.status != 200:
                    return VoiceEvidenceOutcome.UNREACHABLE, None, f"http_{response.status}"
                payload = await response.json(content_type=None)
    except TimeoutError:
        return VoiceEvidenceOutcome.UNREACHABLE, None, "timeout"
    except aiohttp.ClientError, OSError:
        return VoiceEvidenceOutcome.UNREACHABLE, None, "connection_failed"
    except ValueError:
        return VoiceEvidenceOutcome.INCOMPATIBLE, None, "malformed_status"

    try:
        status = parse_status(payload)
    except MalformedStatusError:
        return VoiceEvidenceOutcome.INCOMPATIBLE, None, "malformed_status"
    if not contract_compatible(status.contract_version):
        return VoiceEvidenceOutcome.INCOMPATIBLE, status, "contract_version_mismatch"
    if status.status == "incompatible":
        return VoiceEvidenceOutcome.INCOMPATIBLE, status, status.reason_code
    if status.status == "unavailable":
        outcome = VOICE_EVIDENCE_REASON_OUTCOMES.get(
            status.reason_code or "", VoiceEvidenceOutcome.APP_UNAVAILABLE
        )
        return outcome, status, status.reason_code
    return VoiceEvidenceOutcome.AVAILABLE, status, None


DELETE_OUTCOMES = {"deleted", "delete_failed"}
# What the App lists in ``optional_capabilities`` when it accepts Contract B.
CAPABILITY_ENROLLMENT = "enrollment"
# ... and when it saves phrases one at a time, so an enrollment can be finished later (DL-264).
CAPABILITY_ENROLLMENT_RESUME = "enrollment_resume"
# ... and when it scores commands for the household accuracy test (DL-270).
CAPABILITY_ACCURACY_TEST = "accuracy_test"
# ... and when it says how each command matched and can add them to the Voiceprint (DL-292).
CAPABILITY_TRAINING = "voiceprint_training"
# ... and when it can add a request it just compared to a Voiceprint (DL-269).
CAPABILITY_LEARNING = "continued_learning"
# ... and when its Match Levels are calibrated, so it can answer Contract C (DL-268).
CAPABILITY_COMPARISON = "comparison"


async def async_request_enrollment(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    person_id: str,
    recordings: list[bytes] | None,
) -> tuple[str, str | None]:
    """Contract B: have the App create the Voiceprint; never assume success.

    From the ten recordings sent, or, with None, from the ten it saved (DL-264). Nothing but
    the stable ``person_id`` goes with them.
    """
    body: dict[str, Any] = {"person_id": person_id}
    if recordings is None:
        body["saved"] = True
    else:
        body["recordings"] = [base64.b64encode(pcm).decode("ascii") for pcm in recordings]
    return await _async_post_enrollment(hass, connection, "", body, "created")


async def async_request_save_recording(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    person_id: str,
    index: int,
    recording: bytes,
) -> tuple[str, str | None]:
    """Contract B, one phrase: have the App save it for an enrollment finished later."""
    body = {
        "person_id": person_id,
        "index": index,
        "recording": base64.b64encode(recording).decode("ascii"),
    }
    return await _async_post_enrollment(hass, connection, "/recordings", body, "saved")


async def _async_post_enrollment(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    path: str,
    body: dict[str, Any],
    success: str,
) -> tuple[str, str | None]:
    """``success`` only on the App's explicit answer for the same Person.

    Anything else is ``enrollment_failed`` with a reason.
    """
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(VOICE_EVIDENCE_ENROLL_TIMEOUT_SECONDS):
            async with session.post(
                f"http://{connection.host}:{connection.port}/v1/enrollments{path}",
                json=body,
                headers={"Authorization": f"Bearer {connection.api_secret}"},
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    return "enrollment_failed", f"http_{response.status}"
                payload = await response.json(content_type=None)
    except TimeoutError:
        return "enrollment_failed", "timeout"
    except aiohttp.ClientError, OSError:
        return "enrollment_failed", "connection_failed"
    except ValueError:
        return "enrollment_failed", "malformed_response"
    if (
        not isinstance(payload, dict)
        or payload.get("person_id") != body["person_id"]
        or payload.get("outcome") not in (success, "enrollment_failed")
    ):
        return "enrollment_failed", "malformed_response"
    if payload["outcome"] == success:
        return success, None
    reason = payload.get("reason_code")
    return "enrollment_failed", reason if isinstance(reason, str) else "unknown"


async def async_request_accuracy(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    path: str,
    body: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, str]:
    """One accuracy test request (DL-270). Without a body it reads."""
    return await _async_request_json(
        hass, connection, f"/v1/{path}", body, VOICE_EVIDENCE_ENROLL_TIMEOUT_SECONDS
    )


async def _async_request_json(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    path: str,
    body: dict[str, Any] | None,
    timeout: float,
) -> tuple[dict[str, Any] | None, str]:
    """The App's answer, or None and why there is none. Never raises."""
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(timeout):
            async with session.request(
                "GET" if body is None else "POST",
                f"http://{connection.host}:{connection.port}{path}",
                json=body,
                headers={"Authorization": f"Bearer {connection.api_secret}"},
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    return None, f"http_{response.status}"
                payload = await response.json(content_type=None)
    except TimeoutError:
        return None, "timeout"
    except aiohttp.ClientError, OSError:
        return None, "connection_failed"
    except ValueError:
        return None, "malformed_response"
    return (payload, "") if isinstance(payload, dict) else (None, "malformed_response")


async def _async_post_delete(
    hass: HomeAssistant,
    connection: VoiceEvidenceConnection,
    body: dict[str, str],
) -> tuple[str, str | None]:
    """Send one Contract D request; never assume success.

    ``body`` is exactly one form: ``{"person_id": ...}`` or ``{"scope": "household"}``.
    Returns ``("deleted", None)`` only on the App's explicit ``deleted`` answer that
    echoes the same ``person_id`` or ``scope``. Every other result (transport failure,
    rejection, malformed or mismatched answer) is ``delete_failed`` with a reason
    (DL-41; Contract D).
    """
    session = async_get_clientsession(hass)
    url = f"http://{connection.host}:{connection.port}/v1/enrollments/delete"
    try:
        async with asyncio.timeout(VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS):
            async with session.post(
                url,
                json=body,
                headers={"Authorization": f"Bearer {connection.api_secret}"},
                allow_redirects=False,
            ) as response:
                if response.status in (401, 403):
                    return "delete_failed", "credential_rejected"
                if response.status != 200:
                    return "delete_failed", f"http_{response.status}"
                payload = await response.json(content_type=None)
    except TimeoutError:
        return "delete_failed", "timeout"
    except aiohttp.ClientError, OSError:
        return "delete_failed", "connection_failed"
    except ValueError:
        return "delete_failed", "malformed_response"
    ((key, value),) = body.items()
    if (
        not isinstance(payload, dict)
        or payload.get(key) != value
        or payload.get("outcome") not in DELETE_OUTCOMES
    ):
        return "delete_failed", "malformed_response"
    if payload["outcome"] == "deleted":
        return "deleted", None
    reason = payload.get("reason_code")
    return "delete_failed", reason if isinstance(reason, str) else "unknown"


async def async_request_delete(
    hass: HomeAssistant, connection: VoiceEvidenceConnection, person_id: str
) -> tuple[str, str | None]:
    """Contract D, Person scope: that Person's enrollment state only."""
    return await _async_post_delete(hass, connection, {"person_id": person_id})


async def async_request_delete_household(
    hass: HomeAssistant, connection: VoiceEvidenceConnection
) -> tuple[str, str | None]:
    """Contract D, household scope: every App-owned biometric artifact.

    Sent only after the household explicitly confirmed disabling Voice Identity.
    """
    return await _async_post_delete(hass, connection, {"scope": "household"})


def voice_identity_enabled(entry: HTBWConfigEntry) -> bool:
    """Return the household Voice Identity capability setting (#212; default disabled).

    Capability enablement only: never Person consent (DL-56). Household configuration held
    in htbw.household (PE-03, DL-203), edited through the native options flow.
    """
    return household_setting(entry, CONF_VOICE_IDENTITY_ENABLED) is True


def configured_retention(entry: HTBWConfigEntry) -> bool | None:
    """Return the household retention choice, or None while it has not been made."""
    value: str | None = household_setting(entry, CONF_RETAIN_ENROLLMENT_RECORDINGS)
    if value is None:
        return None
    return value == RETENTION_RETAIN


async def async_mirror_app_options(
    hass: HomeAssistant, connection: VoiceEvidenceConnection, changes: dict[str, Any]
) -> bool:
    """Mirror household settings into the App's own options (official hassio helper).

    Configuration synchronization only, never part of Contracts A-D: the household
    retention choice and the opaque identifier of the household-selected storage root
    (never a path, I5). Setting options replaces them all, so the App's current options
    are read and only ``changes`` are merged in (as Core's Z-Wave JS integration does).
    An empty root identifier removes the option (no selected root). Options that
    already hold ``changes`` are not written again (WP-13, #232).
    """
    if connection.app_slug is None or "hassio" not in hass.config.components:
        return False
    from homeassistant.components.hassio import AddonError, AddonManager

    manager = AddonManager(hass, _LOGGER, "BehavesWell Voice Evidence", connection.app_slug)
    try:
        async with asyncio.timeout(VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS):
            info = await manager.async_get_addon_info()
            options = {**info.options, **changes}
            if options.get(APP_OPTION_STORAGE_ROOT) == "":
                options.pop(APP_OPTION_STORAGE_ROOT)
            if options != info.options:
                await manager.async_set_addon_options(options)
    except AddonError, TimeoutError:
        return False
    return True


async def async_mirror_retention_to_app(
    hass: HomeAssistant, connection: VoiceEvidenceConnection, retain: bool
) -> bool:
    """Mirror the household retention choice (kept for the existing call sites)."""
    return await async_mirror_app_options(hass, connection, {APP_OPTION_RETAIN: retain})


@dataclass
class VoiceEvidenceManager:
    """Household-entry runtime state for the optional Voice Evidence dependency."""

    hass: HomeAssistant
    entry: HTBWConfigEntry
    outcome: VoiceEvidenceOutcome = VoiceEvidenceOutcome.NOT_CONFIGURED
    reason_code: str | None = None
    status: VoiceEvidenceStatus | None = None
    consecutive_unreachable: int = 0
    retention_synchronized: bool | None = None
    # Consecutive reports in which the App has not applied the household setting.
    retention_divergent_reports: int = 0
    # The App reports another storage root than the household selected: HTBW has (or
    # is about to have) mirrored the selection and the App applies it at its next
    # options check, so its "storage unavailable" is synchronization, not a fault.
    storage_selection_pending: bool = False
    # Set while the governed Voice Identity removal runs (WP-13, #232): Voice Identity
    # is treated as unavailable until it ends, successfully or not.
    removal_in_progress: bool = False
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # Held while a Voiceprint is created or deleted: a withdrawal made during enrollment
    # deletes after the App has finished, so nothing is left behind (Contracts B and D).
    enrollment_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # Run after each periodic report: ends a consent with nothing left to consent to (DL-265).
    on_synchronized: Callable[[], Awaitable[None]] | None = None

    def supports_enrollment(self) -> bool:
        """Whether the installed App accepts Contract B (Contract A optional capability)."""
        return self.status is not None and CAPABILITY_ENROLLMENT in (
            self.status.optional_capabilities
        )

    def supports_accuracy_test(self) -> bool:
        """Whether the installed App scores commands and can train with them (DL-270, DL-292)."""
        return self.status is not None and {CAPABILITY_ACCURACY_TEST, CAPABILITY_TRAINING} <= set(
            self.status.optional_capabilities
        )

    def supports_learning(self) -> bool:
        """Whether the installed App can add an everyday request to a Voiceprint (DL-269)."""
        return self.status is not None and CAPABILITY_LEARNING in self.status.optional_capabilities

    def current_voiceprints(self) -> frozenset[str]:
        """The People a comparison must answer for; empty when that is not known."""
        if self.outcome is not VoiceEvidenceOutcome.AVAILABLE or self.status is None:
            return frozenset()
        return frozenset(
            v.person_id
            for v in self.status.voiceprints
            if v.voiceprint_exists and v.voiceprint_state == "current"
        )

    def supports_comparison(self) -> bool:
        """Whether the App can compare a voice: not before its levels are calibrated (DL-268)."""
        return self.status is not None and CAPABILITY_COMPARISON in (
            self.status.optional_capabilities
        )

    async def async_compare(
        self, request_id: str, observed_at: str, sound: bytes
    ) -> tuple[dict[str, Any] | None, str]:
        """One Contract C request, with nothing about who, where or on what device.

        The household's language sets how close a match must be (DL-292).
        """
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return None, "app_not_configured"
        body = {
            "request_id": request_id,
            "observed_at": observed_at,
            "language": self.hass.config.language,
            "voice_sample": base64.b64encode(sound).decode("ascii"),
        }
        return await _async_request_json(
            self.hass, connection, "/v1/comparisons", body, VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS
        )

    async def async_accuracy(
        self, path: str, body: dict[str, Any] | None
    ) -> tuple[dict[str, Any] | None, str]:
        """One accuracy test request to the App. Holds ``enrollment_lock``."""
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return None, "app_not_configured"
        return await async_request_accuracy(self.hass, connection, path, body)

    async def async_score_accuracy(
        self, person_id: str, command: int, distance: str, length: str, sound: bytes
    ) -> tuple[dict[str, Any] | None, str]:
        """Send one command the Person read; the App keeps its result, never the sound."""
        body = {
            "person_id": person_id,
            "command": command,
            "distance": distance,
            "length": length,
            "language": self.hass.config.language,
            "voice_sample": base64.b64encode(sound).decode("ascii"),
        }
        return await self.async_accuracy("accuracy/samples", body)

    def retention_applied(self) -> bool:
        """Whether the App reports the household's choice about recordings as applied.

        Consent says what happens to the recordings, so none are sent until the App will do
        exactly that. No choice made yet is the household default: they are deleted.
        """
        applied = (
            self.status.applied_retain_enrollment_recordings if self.status is not None else None
        )
        return applied is bool(configured_retention(self.entry))

    def resumable(self) -> bool:
        """Whether an enrollment can be finished later (DL-264).

        Only while the household keeps recordings and the App says it does, and can.
        """
        return (
            self.status is not None
            and CAPABILITY_ENROLLMENT_RESUME in self.status.optional_capabilities
            and configured_retention(self.entry) is True
            and self.retention_applied()
        )

    def unfinished(self, person_id: str) -> UnfinishedEnrollment | None:
        """The Person's saved enrollment, as the App reports it."""
        if self.outcome is not VoiceEvidenceOutcome.AVAILABLE or self.status is None:
            return None
        return next((u for u in self.status.unfinished if u.person_id == person_id), None)

    async def async_save_recording(
        self, person_id: str, index: int, recording: bytes
    ) -> tuple[str, str | None]:
        """Contract B, one phrase, then the App's own report. Holds ``enrollment_lock``."""
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return "enrollment_failed", "app_not_configured"
        outcome, reason = await async_request_save_recording(
            self.hass, connection, person_id, index, recording
        )
        await self.async_refresh()
        return outcome, reason

    async def async_create_enrollment(
        self, person_id: str, recordings: list[bytes] | None
    ) -> tuple[str, str | None]:
        """Contract B for one Person, then the App's own report. Holds ``enrollment_lock``.

        The caller checked that no Voiceprint existed. When the answer was lost, the App's
        report that one exists now is what says it was created.
        """
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return "enrollment_failed", "app_not_configured"
        outcome, reason = await async_request_enrollment(
            self.hass, connection, person_id, recordings
        )
        await self.async_refresh()
        if self.voiceprint_exists(person_id):
            return "created", None
        if outcome != "created":
            _LOGGER.warning("Voice Evidence enrollment failed (%s)", reason)
        return outcome, reason

    def voiceprint_exists(self, person_id: str) -> bool | None:
        """Return App-authoritative existence; None means unknown (never "not enrolled")."""
        if self.outcome is not VoiceEvidenceOutcome.AVAILABLE or self.status is None:
            return None
        return any(
            v.person_id == person_id and v.voiceprint_exists for v in self.status.voiceprints
        )

    def reported_person_ids(self) -> tuple[str, ...] | None:
        """Person ids the App reports any enrollment state for; None while unknown."""
        if self.outcome is not VoiceEvidenceOutcome.AVAILABLE or self.status is None:
            return None
        return tuple(
            dict.fromkeys(
                [v.person_id for v in self.status.voiceprints]
                + [u.person_id for u in self.status.unfinished]
            )
        )

    async def async_delete_enrollment(self, person_id: str) -> tuple[str, str | None]:
        """Coordinate Contract D for one Person, then confirm absence (Contract A).

        ``deleted`` requires the App's acknowledgement and, when the App is available
        afterwards, its synchronized report that the Person has no enrollment state.
        """
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return "delete_failed", "app_not_configured"
        async with self.enrollment_lock:
            outcome, reason = await async_request_delete(self.hass, connection, person_id)
        await self.async_refresh()
        if outcome != "deleted":
            _LOGGER.warning("Voice Evidence deletion failed (%s)", reason)
            return outcome, reason
        remaining = self.reported_person_ids()
        if remaining is not None and person_id in remaining:
            _LOGGER.warning("Voice Evidence still reports a deleted enrollment")
            return "delete_failed", "still_reported"
        return "deleted", None

    def app_configured(self) -> bool:
        """Whether an App connection was ever provisioned (installed and discovered)."""
        return VoiceEvidenceConnection.from_entry(self.entry) is not None

    async def async_delete_household(self) -> tuple[bool, str | None]:
        """Coordinate Contract D, household scope (Voice Identity disable).

        Call only after the household confirmed the destructive disable. Success
        requires the App's explicit, verified ``deleted`` answer and, when the App is
        available afterwards, its synchronized report of no Person at all.
        """
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None:
            return False, "app_not_configured"
        async with self.enrollment_lock:
            outcome, reason = await async_request_delete_household(self.hass, connection)
        await self.async_refresh()
        if outcome != "deleted":
            _LOGGER.warning("Voice Evidence household deletion failed (%s)", reason)
            return False, reason
        remaining = self.reported_person_ids()
        if remaining:
            _LOGGER.warning("Voice Evidence still reports enrollments after household deletion")
            return False, "still_reported"
        return True, None

    async def async_refresh(self) -> VoiceEvidenceOutcome:
        """Synchronize Contract A state once and reconcile the household retention mirror."""
        async with self._lock:
            connection = VoiceEvidenceConnection.from_entry(self.entry)
            if connection is None:
                self._set(VoiceEvidenceOutcome.NOT_CONFIGURED, None, None)
                return self.outcome
            outcome, status, reason = await async_fetch_status(self.hass, connection)
            self.storage_selection_pending = self._selection_differs(status)
            self._set(outcome, status, reason)
            if outcome is not VoiceEvidenceOutcome.UNREACHABLE and status is not None:
                await self._async_reconcile_retention(connection, status)
                await self._async_reconcile_storage_root(connection, status)
            return self.outcome

    def _set(
        self,
        outcome: VoiceEvidenceOutcome,
        status: VoiceEvidenceStatus | None,
        reason: str | None,
    ) -> None:
        previous = self.outcome
        self.outcome, self.status, self.reason_code = outcome, status, reason
        # Counts consecutive observations of the same self-clearing outcome.
        if self._transient(outcome) and outcome is previous:
            self.consecutive_unreachable += 1
        elif self._transient(outcome):
            self.consecutive_unreachable = 1
        else:
            self.consecutive_unreachable = 0
        self.async_project_issue()
        if outcome is not previous:
            _LOGGER.info(
                "BehavesWell Voice Evidence capability is %s%s",
                outcome.value,
                f" ({reason})" if reason else "",
            )

    @callback
    def async_project_issue(self) -> None:
        """Project the current outcome through Repairs (at most one issue).

        Without household Voice Identity, an App that is not installed, or that has
        no Voice Identity storage to use, is the expected state: nothing to repair.
        """
        outcome, reason = self.outcome, self.reason_code
        projected: VoiceEvidenceOutcome | None = outcome
        if (
            self._transient(outcome)
            and self.consecutive_unreachable < VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD
        ):
            projected = None
        if not voice_identity_enabled(self.entry) and outcome in (
            VoiceEvidenceOutcome.NOT_CONFIGURED,
            VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE,
        ):
            projected = None
        async_project_voice_evidence_issue(self.hass, self.entry, projected, reason)

    def _transient(self, outcome: VoiceEvidenceOutcome) -> bool:
        """Self-clearing outcomes, raised only once they persist (threshold reports).

        "External storage unavailable" is one only while the App still applies another
        storage root than the household selected (WP-13, #232): after a Core install,
        reinstall or storage change, HTBW mirrors the selection and the App follows it
        at its next options check. If it never does, the existing threshold raises the
        issue all the same; an App that applies the selection and still cannot reach
        the storage is reported at once.
        """
        if outcome in VOICE_EVIDENCE_TRANSIENT_OUTCOMES:
            return True
        return (
            outcome is VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE
            and self.storage_selection_pending
        )

    def _selection_differs(self, status: VoiceEvidenceStatus | None) -> bool:
        """Whether the App reports applying another root than the household selected."""
        if status is None or not status.storage_selection_supported:
            return False
        desired = self.desired_storage_root_id()
        return bool(desired) and (status.applied_storage_root_id or "") != desired

    async def async_reconcile_storage_selection(self) -> None:
        """Mirror the selected root now (after a storage check), from the last report."""
        connection = VoiceEvidenceConnection.from_entry(self.entry)
        if connection is None or self.status is None:
            return
        async with self._lock:
            await self._async_reconcile_storage_root(connection, self.status)

    def desired_storage_root_id(self) -> str | None:
        """The root identifier the App should apply: ``""`` for none, None if unknown.

        While Voice Identity is on, it is the household-selected root's identifier,
        known only while that root is healthy; unknown means the App's option is left
        as it is (never cleared merely because storage is temporarily unavailable).
        """
        if not voice_identity_enabled(self.entry):
            return ""
        storage = getattr(getattr(self.entry, "runtime_data", None), "external_storage", None)
        if storage is None:
            return None
        if storage.outcome is ExternalStorageOutcome.NOT_CONFIGURED:
            return ""
        root_id: str | None = storage.root_id
        return root_id

    async def _async_reconcile_storage_root(
        self, connection: VoiceEvidenceConnection, status: VoiceEvidenceStatus
    ) -> None:
        """Keep the App's options holding the selected root's identifier.

        Checked against the App's options, not only the root it reports applying
        (WP-13, #232): the App applies its options at its next check, so a selection
        changed and changed back within that window leaves the App applying the right
        root while its options still hold the intermediate one, which it would apply
        next. The helper writes only when the options differ.
        """
        if not status.storage_selection_supported:
            return  # an App version without root selection: send it nothing new
        desired = self.desired_storage_root_id()
        if desired is None:
            return
        if not await async_mirror_app_options(
            self.hass, connection, {APP_OPTION_STORAGE_ROOT: desired}
        ):
            _LOGGER.warning("Could not mirror the Voice Identity storage selection to the App")

    async def _async_reconcile_retention(
        self, connection: VoiceEvidenceConnection, status: VoiceEvidenceStatus
    ) -> None:
        retain = configured_retention(self.entry)
        if retain is None:
            return
        if status.applied_retain_enrollment_recordings is retain:
            self.retention_synchronized = True
            self.retention_divergent_reports = 0
            async_delete_retention_sync_issue(self.hass)
            return
        self.retention_divergent_reports += 1
        if await async_mirror_retention_to_app(self.hass, connection, retain):
            self.retention_synchronized = False  # written; confirmed on a later report
            # The App reports the setting as applied only after verified disposal; if
            # it keeps not applying it (e.g. recordings it cannot delete), say so.
            if self.retention_divergent_reports >= VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD:
                async_create_retention_sync_issue(self.hass, self.entry)
            else:
                async_delete_retention_sync_issue(self.hass)
        else:
            self.retention_synchronized = False
            async_create_retention_sync_issue(self.hass, self.entry)


async def async_setup_voice_evidence(
    hass: HomeAssistant, entry: HTBWConfigEntry
) -> VoiceEvidenceManager:
    """Create the manager and schedule non-blocking, periodic synchronization.

    With no provisioned App there is nothing to poll: the outcome is
    NOT_CONFIGURED, and Supervisor Discovery provisioning reloads the entry.
    """
    manager = VoiceEvidenceManager(hass, entry)
    if VoiceEvidenceConnection.from_entry(entry) is None:
        await manager.async_refresh()
        return manager

    async def _refresh(_now: Any = None) -> None:
        await manager.async_refresh()
        if manager.on_synchronized is not None:
            await manager.on_synchronized()

    entry.async_create_background_task(hass, _refresh(), "htbw voice evidence initial sync")
    entry.async_on_unload(
        async_track_time_interval(
            hass, _refresh, timedelta(seconds=VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS)
        )
    )
    return manager
