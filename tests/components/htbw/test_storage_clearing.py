"""Integration Settings: clearing the Connected Storage path (WP-13 IC-2 remediation, #232).

Verifies BW-REQ-1794 and BW-REQ-1597 (household External Storage selection and Voice
Identity storage dependency): an explicitly cleared path is persisted as unconfigured
and nothing in the storage location is deleted. Clearing while Voice Identity is on
is no longer a guided combined removal: the Connected Storage Dependency Lock
(DL-211) supersedes it, and ``test_connected_storage_lock.py`` verifies the lock and
the unchanged Voice Identity deletion lifecycle that now precedes a clear.

The frontend leaves a cleared field out of the submission
(``step-flow-form.ts`` drops ``""`` and ``undefined``), so these tests submit the
form *without* the path, exactly as Home Assistant's UI does.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import probatio
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    ExternalStorageOutcome,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics

from .conftest import open_options_section
from .test_voice_identity import URL, _entry, _issues, _setup, _status


def _posts(aioclient_mock: AiohttpClientMocker) -> int:
    return sum(1 for call in aioclient_mock.mock_calls if call[0] == "POST")


def _unrelated(storage: Path) -> Path:
    """Household data beside HTBW's Voice Identity folder that must never be touched."""
    keep = storage / "HTBW" / "asset_documents" / "warranty.txt"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text("synthetic household document")
    return keep


async def _submit_cleared(hass: HomeAssistant, entry: MockConfigEntry, **values: Any) -> Any:
    """Open Connected Storage and submit with the path cleared (omitted, as the UI does)."""
    result = await open_options_section(hass, entry, "connected_storage")
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.options.async_configure(result["flow_id"], values)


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
    form = await open_options_section(hass, entry, "connected_storage")
    key = _path_field(form)
    # The root cause: a schema default would refill an omitted (cleared) field.
    assert key.default is probatio.UNDEFINED
    assert key.description == {"suggested_value": str(tmp_path)}
    hass.config_entries.options.async_abort(form["flow_id"])

    await _submit_cleared(hass, entry)
    await hass.async_block_till_done()
    reopened = await open_options_section(hass, entry, "connected_storage")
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
