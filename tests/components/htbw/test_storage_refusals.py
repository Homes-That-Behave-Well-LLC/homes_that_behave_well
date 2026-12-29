"""Connected Storage when the file system fails part-way (Contract A, DL-151, DL-211).

A failure is named, leaves no partial file, and never counts as empty or healthy. Synthetic
data only.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.htbw import extensions
from custom_components.htbw import external_storage as storage
from custom_components.htbw.const import ExternalStorageOutcome

from .test_external_storage import _entry

FAILED = OSError(5, "synthetic")


def test_a_path_that_cannot_be_read_offers_and_claims_nothing(tmp_path: Path) -> None:
    """Discovery is only a convenience: it never raises."""
    with patch.object(Path, "resolve", side_effect=FAILED):
        assert not storage.is_media_path_sync(str(tmp_path), {"local": str(tmp_path)})
    with patch.object(storage.os, "scandir", side_effect=FAILED):
        assert storage.discover_share_candidates_sync(str(tmp_path)) == []


def test_a_write_that_fails_leaves_no_partial_file(tmp_path: Path) -> None:
    """The target keeps what it held; flushing a folder is best effort."""
    target = tmp_path / "record"
    target.write_bytes(b"before")
    with patch.object(storage.os, "replace", side_effect=FAILED), pytest.raises(OSError):
        storage._atomic_write_bytes(target, b"after")
    assert target.read_bytes() == b"before"
    assert os.listdir(tmp_path) == ["record"]
    storage._fsync_dir(tmp_path / "missing")
    with patch.object(storage.os, "fsync", side_effect=FAILED):
        storage._fsync_dir(tmp_path)


@pytest.mark.parametrize(
    ("error", "outcome", "reason"),
    [
        (PermissionError(), ExternalStorageOutcome.READ_ONLY, "root_not_writable"),
        (FAILED, ExternalStorageOutcome.UNAVAILABLE, "root_mkdir_failed:5"),
    ],
)
def test_a_folder_that_cannot_be_made_is_named(
    tmp_path: Path, error: OSError, outcome: ExternalStorageOutcome, reason: str
) -> None:
    """Read-only and unavailable are different problems."""
    with patch.object(Path, "mkdir", side_effect=error):
        assert storage.check_root_sync(tmp_path, tmp_path / "HTBW") == (outcome, reason, None)


def test_a_marker_that_cannot_be_written_is_not_a_healthy_folder(tmp_path: Path) -> None:
    """No identifier is reported for a root whose marker was not saved."""
    with patch.object(storage, "_atomic_write_bytes", side_effect=FAILED):
        outcome, _reason, root_id = storage.check_root_sync(tmp_path, tmp_path / "HTBW")
    assert outcome is not ExternalStorageOutcome.AVAILABLE and root_id is None


def test_a_probe_that_reads_back_something_else_fails(tmp_path: Path) -> None:
    """Healthy means what was written is what is read, and the probe is cleaned up."""
    with patch.object(storage, "_atomic_write_bytes", side_effect=FAILED):
        assert storage.probe_write_read_delete_sync(tmp_path) == (False, "probe_write_failed:5")
    with patch.object(Path, "read_bytes", return_value=b"other"):
        assert storage.probe_write_read_delete_sync(tmp_path) == (False, "probe_mismatch")
    assert os.listdir(tmp_path) == []


def test_what_cannot_be_listed_is_never_taken_for_empty(tmp_path: Path) -> None:
    """DL-211: an unreadable or unexpected branch is not removed."""
    (tmp_path / "file").write_text("synthetic")
    with pytest.raises(storage.CapabilityNotEmptyError):
        storage.remove_empty_capability_sync(tmp_path, "file")
    (tmp_path / "branch").mkdir()
    with patch.object(storage.os, "scandir", side_effect=FAILED), pytest.raises(OSError):
        storage.remove_empty_capability_sync(tmp_path, "branch")
    assert sorted(os.listdir(tmp_path)) == ["branch", "file"]


async def test_storage_that_stops_working_creates_and_removes_nothing(
    hass: HomeAssistant, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A failed probe is reported as such; a branch that can't be made is logged."""
    entry = _entry(str(tmp_path))
    entry.add_to_hass(hass)
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    manager = storage.ExternalStorageManager(hass, entry)
    with pytest.raises(storage.ExternalStorageUnavailableError):
        await manager.async_remove_empty_capability("voice_identity")
    for reason, outcome in (
        ("read_only", ExternalStorageOutcome.READ_ONLY),
        ("probe_mismatch", ExternalStorageOutcome.WRITE_FAILED),
    ):
        with patch.object(storage, "probe_write_read_delete_sync", return_value=(False, reason)):
            assert await manager.async_refresh() is outcome
        assert manager.root is None
    manager.root = tmp_path
    manager.enabled_capabilities = {"voice_identity"}
    with patch.object(manager, "async_provision_capability", AsyncMock(side_effect=FAILED)):
        await manager.async_provision_enabled()
    assert "could not create the voice_identity storage structure" in caplog.text


async def test_a_setting_that_cannot_be_read_never_unlocks_storage(hass: HomeAssistant) -> None:
    """DL-211: unknown keeps the lock, and is never shown as enabled."""
    entry = _entry(None)
    entry.runtime_data = SimpleNamespace(voice_evidence=None)
    with patch.object(extensions, "voice_identity_enabled", side_effect=ValueError):
        state = extensions._voice_evidence_state(hass, entry)
        assert state is extensions.DependencyState.UNRESOLVED
        assert not extensions.voice_evidence_status(entry).enabled
