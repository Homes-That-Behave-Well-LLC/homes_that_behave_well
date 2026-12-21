"""Household Settings: clearing External Storage Path (WP-13 IC-2 remediation, #232).

Verifies BW-REQ-1794 and BW-REQ-1597 (household External Storage selection and Voice
Identity storage dependency): an explicitly cleared path is persisted as
unconfigured; clearing it while Voice Identity is on runs the guided, governed
Voice Identity removal first (Owner decision, #232); any other dependency without
an approved combined removal blocks the clear; nothing unrelated is deleted.

The frontend leaves a cleared field out of the submission
(``step-flow-form.ts`` drops ``""`` and ``undefined``), so these tests submit the
form *without* the path, exactly as Home Assistant's UI does.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import probatio
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw import config_flow
from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    ExternalStorageOutcome,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.voice_enrollment import household_enrollment_blocker
from custom_components.htbw.voice_evidence import voice_identity_enabled

from .test_voice_identity import URL, _branch, _entry, _issues, _setup, _status

DELETE_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments/delete"
DELETED = {"scope": "household", "outcome": "deleted", "reason_code": None}


def _posts(aioclient_mock: AiohttpClientMocker) -> int:
    return sum(1 for call in aioclient_mock.mock_calls if call[0] == "POST")


def _unrelated(storage: Path) -> Path:
    """Household data beside HTBW's Voice Identity folder that must never be touched."""
    keep = storage / "HTBW" / "asset_documents" / "warranty.txt"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text("synthetic household document")
    return keep


async def _submit_cleared(hass: HomeAssistant, entry: MockConfigEntry, **values: Any) -> Any:
    """Open Household Settings and submit with the path cleared (omitted, as the UI does)."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete",
            CONF_VOICE_IDENTITY_ENABLED: voice_identity_enabled(entry),
            **values,
        },
    )


def _path_field(result: Any) -> Any:
    (key,) = [k for k in result["data_schema"].schema if k == CONF_EXTERNAL_STORAGE_PATH]
    return key


# A. Voice Identity off: the clear is persisted --------------------------------------------
@pytest.mark.parametrize("submitted", [None, ""], ids=["omitted", "empty"])
async def test_clearing_with_voice_identity_off_persists_unconfigured(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    submitted: str | None,
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    keep = _unrelated(tmp_path)
    values = {} if submitted is None else {CONF_EXTERNAL_STORAGE_PATH: submitted}
    result = await _submit_cleared(hass, entry, **values)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
    assert entry.runtime_data.external_storage.outcome is ExternalStorageOutcome.NOT_CONFIGURED
    # J. Nothing in the storage location is deleted by clearing the selection.
    assert keep.read_text() == "synthetic household document"
    assert (tmp_path / "HTBW").is_dir()
    assert _posts(aioclient_mock) == 0


# K. Reopening shows no path; the field is suggested, never defaulted --------------------
async def test_reopening_after_clearing_shows_no_path(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    form = await hass.config_entries.options.async_init(entry.entry_id)
    key = _path_field(form)
    # The root cause: a schema default would refill an omitted (cleared) field.
    assert key.default is probatio.UNDEFINED
    assert key.description == {"suggested_value": str(tmp_path)}
    hass.config_entries.options.async_abort(form["flow_id"])

    await _submit_cleared(hass, entry)
    await hass.async_block_till_done()
    reopened = await hass.config_entries.options.async_init(entry.entry_id)
    assert _path_field(reopened).description == {"suggested_value": ""}


# L. Diagnostics report the unconfigured state ---------------------------------------------
async def test_diagnostics_after_clearing_report_storage_unconfigured(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    await _submit_cleared(hass, entry)
    await hass.async_block_till_done()
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["household"]["external_storage"] == {
        "configured": False,
        "outcome": "not_configured",
        "reason_code": None,
        "root_initialized": False,
    }
    assert str(tmp_path) not in json.dumps(diagnostics)


# B. Voice Identity on: the dependency warning comes first, nothing changes -------------
async def _start_guided_clear(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, storage: Path
) -> tuple[MockConfigEntry, Any]:
    hass.config.allowlist_external_dirs = {str(storage)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(storage, enabled=True))
    result = await _submit_cleared(hass, entry)
    return entry, result


async def test_clearing_with_voice_identity_on_shows_the_dependency_warning(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "storage_clear"
    assert result["menu_options"] == ["storage_clear_cancel", "voice_identity_disable"]
    # Nothing is deleted or changed at this stage.
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    assert voice_identity_enabled(entry) is True
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


# C. Cancel at the dependency warning --------------------------------------------------
async def test_cancelling_the_dependency_warning_keeps_both_settings(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    before = dict(entry.options)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "storage_clear_cancel"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "storage_clear_cancelled"
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


async def _continue(hass: HomeAssistant, result: Any) -> Any:
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "voice_identity_disable"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "voice_identity_disable"
    return result


# D. Cancel at the biometric deletion warning ------------------------------------------
async def test_cancelling_the_deletion_warning_deletes_and_changes_nothing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    before = dict(entry.options)
    result = await _continue(hass, result)
    hass.config_entries.options.async_abort(result["flow_id"])  # the dialog is closed
    await hass.async_block_till_done()
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


# E. The acknowledgment is an unchecked checkbox, and it is required ------------------
async def test_deletion_needs_the_acknowledgment_checkbox(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    before = dict(entry.options)
    result = await _continue(hass, result)
    ((key, validator),) = result["data_schema"].schema.items()
    assert key == "confirm"
    assert key.default() is False  # initially unchecked
    assert validator is bool  # rendered as a checkbox; a BooleanSelector is a switch
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"confirm": False}
    )
    assert result["errors"] == {"base": "voice_identity_disable_not_confirmed"}
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


# F. Verified deletion, then both settings are saved -----------------------------------
async def test_verified_deletion_then_storage_is_cleared(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    aioclient_mock.post(DELETE_URL, json=DELETED)
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    keep = _unrelated(tmp_path)
    for sub in ("voiceprints", "recordings/incoming", "recordings/retained"):
        (_branch(tmp_path) / sub).mkdir(parents=True)
    result = await _continue(hass, result)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert voice_identity_enabled(entry) is False
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
    assert _posts(aioclient_mock) == 1
    assert not _branch(tmp_path).exists()
    # J. Only the empty Voice Identity folder went; household data and HTBW's root stay.
    assert keep.read_text() == "synthetic household document"
    assert (tmp_path / "HTBW").is_dir()
    assert entry.runtime_data.external_storage.outcome is ExternalStorageOutcome.NOT_CONFIGURED
    assert _issues(hass, "voice_identity_disable_failed") == []
    # K. Reopened, both settings show the completed operation.
    reopened = await hass.config_entries.options.async_init(entry.entry_id)
    assert _path_field(reopened).description == {"suggested_value": ""}
    schema = {str(k): k for k in reopened["data_schema"].schema}
    assert schema[CONF_VOICE_IDENTITY_ENABLED].default() is False


# G. Deletion fails: nothing is claimed, the path stays for retry ----------------------
async def test_failed_deletion_keeps_voice_identity_and_the_path(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    aioclient_mock.post(
        DELETE_URL,
        json={"scope": "household", "outcome": "delete_failed", "reason_code": "synthetic"},
    )
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    before = dict(entry.options)
    result = await _continue(hass, result)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()
    # The existing Repairs issue explains the failure.
    assert _issues(hass, "voice_identity_disable_failed") == ["voice_identity_disable_failed"]
    assert entry.runtime_data.voice_evidence.removal_in_progress is False

    # Idempotent retry once the App can delete: the same flow completes.
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=_status())
    aioclient_mock.post(DELETE_URL, json=DELETED)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
    assert voice_identity_enabled(entry) is False
    assert _issues(hass, "voice_identity_disable_failed") == []


# H. Storage unavailable during removal ------------------------------------------------
async def test_unavailable_storage_stops_removal_before_any_deletion(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    before = dict(entry.options)
    hass.config.allowlist_external_dirs = set()
    await entry.runtime_data.external_storage.async_refresh()
    result = await _continue(hass, result)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_storage_unavailable"}
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


async def test_voice_identity_is_unusable_and_not_rerun_while_removal_runs(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry, result = await _start_guided_clear(hass, aioclient_mock, tmp_path)
    assert household_enrollment_blocker(entry) is None
    entry.runtime_data.voice_evidence.removal_in_progress = True
    assert household_enrollment_blocker(entry) is not None
    result = await _continue(hass, result)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_removal_in_progress"}
    assert _posts(aioclient_mock) == 0
    assert _issues(hass, "voice_identity_disable_failed") == []
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)


# I. Another dependency without an approved combined removal blocks the clear ----------
@pytest.mark.parametrize("voice_identity_on", [False, True])
async def test_another_storage_dependency_blocks_clearing(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    voice_identity_on: bool,
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=voice_identity_on))
    before = dict(entry.options)
    synthetic = config_flow.StorageDependency("Synthetic Capability", lambda _entry: True)
    with patch.object(
        config_flow,
        "STORAGE_DEPENDENCIES",
        (*config_flow.STORAGE_DEPENDENCIES, synthetic),
    ):
        result = await _submit_cleared(hass, entry)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_EXTERNAL_STORAGE_PATH: "storage_in_use"}
    assert result["description_placeholders"] == {"dependency": "Synthetic Capability"}
    assert dict(entry.options) == before
    assert _posts(aioclient_mock) == 0


def test_voice_identity_is_the_registered_dependency_with_a_guided_removal() -> None:
    (dependency,) = config_flow.STORAGE_DEPENDENCIES
    assert dependency.name == "Voice Identity"
    assert dependency.guided_removal_step == "voice_identity_disable"


# O. #211 is unchanged: an unauthorized path is kept with its Repair, and can be cleared --
async def test_unauthorized_path_is_kept_with_its_repair_then_cleared(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = set()
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    assert entry.runtime_data.external_storage.outcome is ExternalStorageOutcome.PATH_NOT_ALLOWED
    assert _issues(hass, "external_storage_") == ["external_storage_path_not_allowed"]
    await _submit_cleared(hass, entry)
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
    assert _issues(hass, "external_storage_") == []


async def test_a_different_path_is_still_refused_while_voice_identity_is_on(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """Clearing is guided; relocation stays refused (DL-151 SS2.4, no silent move)."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    other = tmp_path / "other"
    other.mkdir()
    result = await _submit_cleared(hass, entry, **{CONF_EXTERNAL_STORAGE_PATH: str(other)})
    assert result["errors"] == {CONF_EXTERNAL_STORAGE_PATH: "voice_identity_storage_locked"}
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
