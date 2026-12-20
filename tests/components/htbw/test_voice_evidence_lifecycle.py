"""WP-13 IC-2 remediation (#232), Defect C: Voice Evidence storage convergence.

The App follows the household-selected storage root that Core mirrors into its options;
it applies a new selection at its next options check, after which Core's next status
report shows it. Until the App applies the selection Core sent, its "External Storage
unavailable" is synchronization, not a fault: no Repairs issue is raised for it, unless
the App never applies the selection (the existing threshold) or applies it and still
cannot reach the storage (raised at once). Synthetic data only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.const import (
    EXTERNAL_STORAGE_ROOT_MARKER,
    VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD,
    VoiceEvidenceOutcome,
)
from custom_components.htbw.voice_evidence import APP_OPTION_STORAGE_ROOT

from .test_voice_identity import URL, _entry, _issues, _setup, _status

MIRROR = "custom_components.htbw.voice_evidence.async_mirror_app_options"
ISSUE = "voice_evidence_external_storage_unavailable"


@pytest.fixture
def mirror() -> Any:
    with patch(MIRROR, AsyncMock(return_value=True)) as mocked:
        yield mocked


def _root_id(storage: Path) -> str:
    marker = json.loads((storage / "HTBW" / EXTERNAL_STORAGE_ROOT_MARKER).read_text())
    return str(marker["root_id"])


def _app(root_id: str | None, *, attached: bool) -> dict[str, Any]:
    """The App's Contract A report: the root it applies, and whether it is attached."""
    if attached:
        return _status(storage_selection={"root_id": root_id})
    reason = "external_storage_unavailable" if root_id else "external_storage_not_provisioned"
    return _status(
        status="unavailable",
        reason_code=reason,
        storage_selection={"root_id": root_id},
    )


def _report(aioclient_mock: AiohttpClientMocker, payload: dict[str, Any]) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)


def _mirrored(mirror: Any) -> list[str]:
    return [
        call.args[2][APP_OPTION_STORAGE_ROOT]
        for call in mirror.await_args_list
        if APP_OPTION_STORAGE_ROOT in call.args[2]
    ]


async def test_core_installed_after_the_app_converges_without_a_repairs_issue(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    """App running first (or kept through a Core reinstall): it reports no selection."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_app(None, attached=False))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    manager = entry.runtime_data.voice_evidence
    root_id = _root_id(tmp_path)

    # The root was known before the App's first report, and was mirrored to it.
    assert set(_mirrored(mirror)) == {root_id}
    assert manager.outcome is VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE
    assert manager.storage_selection_pending is True
    assert _issues(hass) == []

    # The App applies the selection at its next options check and attaches the branch.
    _report(aioclient_mock, _app(root_id, attached=True))
    await manager.async_refresh()
    assert manager.outcome is VoiceEvidenceOutcome.AVAILABLE
    assert manager.storage_selection_pending is False
    assert _issues(hass) == []


async def test_an_app_that_kept_another_root_is_synchronized_quietly(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    """Storage transition: the App still applies an earlier root."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_app("f" * 32, attached=False))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    assert set(_mirrored(mirror)) == {_root_id(tmp_path)}
    assert entry.runtime_data.voice_evidence.storage_selection_pending is True
    assert _issues(hass) == []


async def test_an_app_that_never_applies_the_selection_is_reported_at_the_threshold(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_app(None, attached=False))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    manager = entry.runtime_data.voice_evidence
    for _ in range(VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD - 2):
        await manager.async_refresh()
    assert _issues(hass) == []
    await manager.async_refresh()
    assert _issues(hass) == [ISSUE]
    # Mirroring is retried on every report, never abandoned.
    assert len(_mirrored(mirror)) >= VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD

    # The App applies it at last (e.g. after an App restart): the issue clears.
    _report(aioclient_mock, _app(_root_id(tmp_path), attached=True))
    await manager.async_refresh()
    assert manager.outcome is VoiceEvidenceOutcome.AVAILABLE
    assert _issues(hass) == []


async def test_an_app_that_applies_the_selection_but_cannot_reach_it_is_reported_at_once(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    # Set up healthy first, so the root identifier exists to be reported back.
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    manager = entry.runtime_data.voice_evidence
    _report(aioclient_mock, _app(_root_id(tmp_path), attached=False))
    await manager.async_refresh()
    assert manager.storage_selection_pending is False
    assert _issues(hass) == [ISSUE]


async def test_app_restart_is_transient_and_reconciles(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await hass.async_block_till_done()
    manager = entry.runtime_data.voice_evidence
    root_id = _root_id(tmp_path)

    # Restarting: unreachable for one report, then back with the selection applied.
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, exc=ConnectionError("restarting"))
    await manager.async_refresh()
    assert manager.outcome is VoiceEvidenceOutcome.UNREACHABLE
    assert _issues(hass) == []
    _report(aioclient_mock, _app(root_id, attached=True))
    await manager.async_refresh()
    assert manager.outcome is VoiceEvidenceOutcome.AVAILABLE
    assert _issues(hass) == []


async def test_without_voice_identity_nothing_is_pending_or_reported(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, mirror: Any
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_app(None, attached=False))
    entry = await _setup(hass, _entry(tmp_path, enabled=False))
    await hass.async_block_till_done()
    assert entry.runtime_data.voice_evidence.storage_selection_pending is False
    assert _issues(hass) == []
