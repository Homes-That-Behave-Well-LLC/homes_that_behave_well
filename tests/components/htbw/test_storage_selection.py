"""#212 HA-DEV remediation: authoritative storage root selection and no silent relocation.

D1: while Voice Identity is on, the External Storage path cannot change or be removed.
D2: HTBW mirrors the household-selected root's opaque identifier (never a path) into
the App's own options (identity-contract.md, Contract A amendment). Synthetic data only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_VOICE_IDENTITY_ENABLED,
    EXTERNAL_STORAGE_ROOT_MARKER,
)
from custom_components.htbw.voice_evidence import APP_OPTION_STORAGE_ROOT, voice_identity_enabled

from .conftest import offered_fields, open_options_section
from .test_voice_identity import URL, _branch, _entry, _options, _setup, _status, _storage

DELETE_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments/delete"
KNOWN_ID = "0123456789abcdef0123456789abcdef"
MIRROR = "custom_components.htbw.voice_evidence.async_mirror_app_options"


def _marker(storage: Path) -> dict[str, Any]:
    return json.loads((storage / "HTBW" / EXTERNAL_STORAGE_ROOT_MARKER).read_text())


def _write_marker(storage: Path, **payload: Any) -> Path:
    root = storage / "HTBW"
    root.mkdir(parents=True, exist_ok=True)
    marker = root / EXTERNAL_STORAGE_ROOT_MARKER
    marker.write_text(json.dumps({"version": 1, **payload}))
    return marker


def _selection(root_id: str | None) -> dict[str, Any]:
    return {"storage_selection": {"root_id": root_id}}


@pytest.fixture
def mirror() -> Any:
    with patch(MIRROR, AsyncMock(return_value=True)) as mocked:
        yield mocked


def _root_mirrors(mirror: Any) -> list[str]:
    return [
        call.args[2][APP_OPTION_STORAGE_ROOT]
        for call in mirror.await_args_list
        if APP_OPTION_STORAGE_ROOT in call.args[2]
    ]


# D2: the selected root's identifier reaches the App -------------------------------------
async def test_setup_mirrors_the_selected_root_identifier(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(**_selection(None)))
    await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    root_id = _marker(tmp_path)["root_id"]
    assert _root_mirrors(mirror) and set(_root_mirrors(mirror)) == {root_id}
    # Only the identifier crosses: never a path.
    assert str(tmp_path) not in json.dumps([c.args[2] for c in mirror.await_args_list])


async def test_nothing_is_mirrored_when_the_app_already_applies_it(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    _write_marker(tmp_path, created_at="2026-12-07T00:00:00+00:00", root_id=KNOWN_ID)
    aioclient_mock.get(URL, json=_status(**_selection(KNOWN_ID)))
    await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    # Only the same root is confirmed in the App's options (WP-13, #232): the App may
    # apply one root while its options already hold another. The helper writes
    # nothing when the options already hold it (test_resilience_paths.py).
    assert set(_root_mirrors(mirror)) == {KNOWN_ID}


async def test_an_app_without_root_selection_is_sent_nothing_new(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())  # e.g. App 0.1.4: no storage_selection
    await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    assert _root_mirrors(mirror) == []


async def test_voice_identity_off_clears_the_selection(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(**_selection(KNOWN_ID)))
    await _setup(hass, _entry(tmp_path, enabled=False))
    await hass.async_block_till_done()
    assert set(_root_mirrors(mirror)) == {""}


async def test_unavailable_or_unauthorized_storage_leaves_the_selection_alone(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    # Not in allowlist_external_dirs: an unauthorized selection, never used or guessed.
    hass.config.allowlist_external_dirs = set()
    aioclient_mock.get(URL, json=_status(**_selection(KNOWN_ID)))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    assert entry.runtime_data.external_storage.root_id is None
    assert _root_mirrors(mirror) == []
    assert not (tmp_path / "HTBW").exists()


async def test_existing_marker_is_migrated_and_unselected_markers_untouched(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    selected, stale = tmp_path / "has_share", tmp_path / "files"
    selected.mkdir()
    stale.mkdir()
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    created = "2026-12-07T17:58:58.824574+00:00"
    _write_marker(selected, created_at=created)
    stale_marker = _write_marker(stale, created_at="2026-11-09T23:06:01.898198+00:00")
    (stale / "HTBW" / "voice_identity" / "voiceprints").mkdir(parents=True)
    stale_before = stale_marker.read_bytes()
    aioclient_mock.get(URL, json=_status(**_selection(None)))
    await _setup(hass, _entry(selected, enabled=True))
    await hass.async_block_till_done()
    migrated = _marker(selected)
    assert migrated["created_at"] == created
    assert migrated["version"] == 1
    assert len(migrated["root_id"]) == 32
    assert set(_root_mirrors(mirror)) == {migrated["root_id"]}
    assert stale_marker.read_bytes() == stale_before
    assert (stale / "HTBW" / "voice_identity" / "voiceprints").is_dir()


async def test_identifier_is_stable_across_restarts_and_health_checks(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(**_selection(None)))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    first = _marker(tmp_path)
    await entry.runtime_data.external_storage.async_refresh()
    assert await hass.config_entries.async_reload(entry.entry_id)  # as after an HA restart
    await hass.async_block_till_done()
    assert _marker(tmp_path) == first
    assert entry.runtime_data.external_storage.root_id == first["root_id"]
    assert set(_root_mirrors(mirror)) == {first["root_id"]}


# D1: no silent relocation while Voice Identity is on -----------------------------------
# The Connected Storage Dependency Lock (DL-211) supersedes the guided combined clear:
# neither section offers the path while Voice Identity is on, and nothing changes;
# test_connected_storage_lock.py verifies the lock and its backend enforcement.
async def test_storage_cannot_change_while_voice_identity_is_on(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    other = tmp_path / "other"
    other.mkdir()
    result = await open_options_section(hass, entry, "connected_storage")
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "connected_storage_locked"
    result = await open_options_section(hass, entry, "voice_evidence")
    assert CONF_EXTERNAL_STORAGE_PATH not in offered_fields(result)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"retain_enrollment_recordings": "delete"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    assert voice_identity_enabled(entry) is True
    assert _branch(tmp_path).is_dir()
    assert not (other / "HTBW").exists()


async def test_storage_changes_freely_while_voice_identity_is_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    other = tmp_path / "other"
    other.mkdir()
    result = await _storage(hass, entry, str(other))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(other)


async def test_governed_relocation_sequence(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    """Disable (App deletes) -> change storage -> re-enable: new root, old root kept."""
    first, second = tmp_path / "files", tmp_path / "has_share"
    first.mkdir()
    second.mkdir()
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(**_selection(None)))
    aioclient_mock.post(
        DELETE_URL, json={"scope": "household", "outcome": "deleted", "reason_code": None}
    )
    entry = await _setup(hass, _entry(first, enabled=True))
    first_id = _marker(first)["root_id"]

    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: False})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    result = await _storage(hass, entry, str(second))  # unlocked once the deletion verified
    assert result["step_id"] == "connected_storage_confirm"  # its record goes with it (RM-9)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    second_id = _marker(second)["root_id"]
    assert second_id != first_id
    assert _branch(second).is_dir()
    assert not _branch(first).exists()  # removed by the governed disable
    assert _marker(first)["root_id"] == first_id  # the old root itself is never deleted
    assert _root_mirrors(mirror)[-1] == second_id
