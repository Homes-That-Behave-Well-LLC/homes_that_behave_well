"""Diagnostics support for HTBW Core.

Spec SS18.4: for each RoomInteractionFunctionAssignment record, whether its
reference still resolves (existence, not current availability). Issue #162
adds the household's Integration-scoped state: the retention choice and the
Voice Evidence App's DL-41 outcome and Contract A summary. Issue #211 adds
External Storage's DL-41 outcome -- configured/outcome/root-initialized
only, never the configured path (spec SS18: no arbitrary sibling filenames
or raw household file inventory). Reuses Home Assistant's native diagnostics
platform; does not invent a new health model.

Only explicitly selected fields are exported. Native identifiers, the App host,
and person identifiers are redacted; the App secret is never read here at all.
No biometric material exists in this integration to export.

WP-13 (#232) adds the deployment record: the installed version, the exact source
commit and the deployment time that the deployment script wrote after verifying
the installed files, and whether it agrees with the installed manifest.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .commissioning import merged_records, place_records
from .const import (
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    DEPLOYMENT_RECORD_FILE,
    DEPLOYMENT_RECORD_KEYS,
    DOMAIN,
    ParticipationState,
)
from .external_storage import ExternalStorageManager
from .foundation import reference_exists
from .models import HTBWConfigEntry
from .recovery import recovery_for
from .storage import HOUSEHOLD_SETTINGS, household_setting, load_assignments, stored_settings
from .voice_enrollment import household_enrollment_blocker
from .voice_evidence import (
    VoiceEvidenceConnection,
    VoiceEvidenceManager,
    voice_identity_enabled,
)
from .websocket import async_integration_version

DEPLOYMENT_RECORD_PATH = Path(__file__).parent / DEPLOYMENT_RECORD_FILE
_COMMIT = re.compile(r"^[0-9a-f]{40}$")

TO_REDACT = {"config_entry_id", "room_id", "reference_id", "place_id", "person_id"}


def _external_storage_diagnostics(entry: HTBWConfigEntry) -> dict[str, Any]:
    """Report health only. The configured path is never included (connected-storage.md:

    "physical storage paths are not exposed... where a governed identifier suffices").
    """
    manager = getattr(getattr(entry, "runtime_data", None), "external_storage", None)
    if not isinstance(manager, ExternalStorageManager):
        return {"configured": False}
    return {
        "configured": manager.outcome.value != "not_configured",
        "outcome": manager.outcome.value,
        "reason_code": manager.reason_code,
        "root_initialized": manager.is_available(),
    }


def _read_deployment_record_sync(path: Path) -> dict[str, str] | None:
    """The deployment script's record, or None when absent or not well formed."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    if not isinstance(payload, dict) or not all(
        isinstance(payload.get(key), str) and payload[key] for key in DEPLOYMENT_RECORD_KEYS
    ):
        return None
    if not _COMMIT.fullmatch(payload["source_commit"]):
        return None
    return {key: payload[key] for key in DEPLOYMENT_RECORD_KEYS}


async def async_deployment_diagnostics(hass: HomeAssistant) -> dict[str, Any]:
    """Installed version, source commit and deployment time (WP-13, #232).

    Without a record (an installation not made by the deployment script, or one
    made before records existed) the source is reported as unrecorded, never guessed.
    """
    version = await async_integration_version(hass)
    record = await hass.async_add_executor_job(_read_deployment_record_sync, DEPLOYMENT_RECORD_PATH)
    if record is None:
        return {"recorded": False, "installed_version": version}
    return {
        "recorded": True,
        "installed_version": version,
        "recorded_version": record["version"],
        "source_commit": record["source_commit"],
        "deployed_at": record["deployed_at"],
        "version_matches": record["version"] == version,
    }


def _voice_evidence_diagnostics(entry: HTBWConfigEntry) -> dict[str, Any]:
    connection = VoiceEvidenceConnection.from_entry(entry)
    manager = getattr(getattr(entry, "runtime_data", None), "voice_evidence", None)
    result: dict[str, Any] = {
        "connection_provisioned": connection is not None,
        "provisioned_by_supervisor_discovery": bool(connection and connection.app_slug),
    }
    if not isinstance(manager, VoiceEvidenceManager):
        return result
    result["outcome"] = manager.outcome.value
    result["reason_code"] = manager.reason_code
    result["retention_synchronized"] = manager.retention_synchronized
    # Household-wide Enroll Voice prerequisites only (#212). Per-Person consent and
    # Voiceprint existence are not summarized; no path or biometric data is included.
    blocker = household_enrollment_blocker(entry)
    result["voice_identity"] = {
        "enabled": voice_identity_enabled(entry),
        "removal_in_progress": manager.removal_in_progress,
        "household_enrollment_blocker": blocker.value if blocker is not None else None,
    }
    status = manager.status
    if status is not None:
        result["contract"] = {
            "contract_version": status.contract_version,
            "app_version": status.app_version,
            "status": status.status,
            "reason_code": status.reason_code,
            "compatibility_id": status.compatibility_id,
            "encoder_family": status.encoder_family,
            "encoder_version": status.encoder_version,
            "audio_contract_version": status.audio_contract_version,
            "model_state": status.model_state,
            "optional_capabilities": list(status.optional_capabilities),
            "applied_retain_enrollment_recordings": status.applied_retain_enrollment_recordings,
            "voiceprints": [
                {
                    "person_id": v.person_id,
                    "voiceprint_exists": v.voiceprint_exists,
                    "voiceprint_state": v.voiceprint_state,
                    "retained_recordings": v.retained_recordings,
                }
                for v in status.voiceprints
            ],
        }
    return result


def _settings_held_in(entry: HTBWConfigEntry) -> str:
    """Where the Household Settings are read from: never their values (DL-203)."""
    if any(key in entry.options for key in HOUSEHOLD_SETTINGS):
        return "entry"
    return "htbw.household" if stored_settings(entry) is not None else "not_set"


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: HTBWConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for the household entry and its Places (htbw.household)."""
    rooms_diag: list[dict[str, Any]] = []
    for record in place_records(entry):
        assignments_diag: list[dict[str, Any]] = []
        try:
            assignments = load_assignments(record)
        except KeyError, TypeError, ValueError:
            assignments = []
        for assignment in assignments:
            exists = reference_exists(hass, assignment.reference_type, assignment.reference_id)
            assignments_diag.append(
                {
                    "function": assignment.function.value,
                    "reference_type": assignment.reference_type.value,
                    "reference_id": assignment.reference_id,
                    "participation_state": assignment.participation_state.value,
                    "assigned_at": assignment.assigned_at,
                    "updated_at": assignment.updated_at,
                    "reference_exists": exists,
                    "standing_defect": (
                        not exists
                        and assignment.participation_state is ParticipationState.PARTICIPATING
                    ),
                }
            )
        rooms_diag.append(
            {
                "place_id": record.record_id,
                "title": record.title,
                "room_id": record.data.get("room_id"),
                "assignments": assignments_diag,
            }
        )

    return async_redact_data(
        {
            "domain": DOMAIN,
            "integration_version": await async_integration_version(hass),
            "deployment": await async_deployment_diagnostics(hass),
            "config_entry_id": entry.entry_id,
            "config_entry_version": entry.version,
            "household": {
                CONF_RETAIN_ENROLLMENT_RECORDINGS: household_setting(
                    entry, CONF_RETAIN_ENROLLMENT_RECORDINGS
                )
                or "not_set",
                # Where the Household Settings are held (DL-203): "htbw.household" once
                # saved there; "entry" while an installation choice still awaits the move.
                "settings_held_in": _settings_held_in(entry),
                "voice_evidence": _voice_evidence_diagnostics(entry),
                "external_storage": _external_storage_diagnostics(entry),
            },
            # Counts and event kinds only: no identifiers, names or configuration.
            "merged_place_recovery": (
                recovery.diagnostics()
                if (recovery := recovery_for(hass, entry.entry_id)) is not None
                else {"loaded": False}
            ),
            # WP-13A: each Store's condition, marker, generation and operation counts;
            # never configuration, Person or trust content.
            "stores": (
                stores.diagnostics()
                if (stores := getattr(getattr(entry, "runtime_data", None), "stores", None))
                is not None
                else {"loaded": False}
            ),
            # DL-190: the restore check's states and counts, never what was permitted to whom.
            "restore_check": (
                restore.diagnostics()
                if (restore := getattr(getattr(entry, "runtime_data", None), "restore", None))
                is not None
                else {"loaded": False}
            ),
            "rooms": rooms_diag,
            # How many Merged Places are configured; their names and Areas stay private.
            "merged_places": len(merged_records(entry)),
        },
        TO_REDACT,
    )
