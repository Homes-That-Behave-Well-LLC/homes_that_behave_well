"""Voice Identity provisioning converges after storage is selected (WP-13, #232; DL-212).

Controlled reproduction of the Owner's IC-2 runtime evidence (Core 0.3.1, App 0.1.5).
Core runs under the official Home Assistant harness. The Voice Evidence App is a
simulation of its 0.1.5 runtime (``runtime.py``): it keeps its own options, applies a
changed storage root at its options check (every 30 s), re-discovers its Voice
Identity branch at its storage check (every 30 s) using the App's **real**
``discover_branch``, and reports the cached result through Contract A until the next
check. Core's own five-minute check is driven by Home Assistant's timer. Neither the
App nor Core is restarted and Voice Identity is never toggled to make a case pass.

Verifies BW-REQ-1794, BW-REQ-1597 and BW-REQ-0691, BW-REQ-0695, BW-REQ-1248. These are
mocked integration tests, not HA-DEV runtime acceptance.
"""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS,
    VoiceEvidenceOutcome,
)
from custom_components.htbw.voice_enrollment import household_enrollment_blocker
from custom_components.htbw.voice_evidence import APP_OPTION_STORAGE_ROOT, voice_identity_enabled

from .conftest import offered_fields, open_options_section
from .test_voice_identity import URL, _entry, _issues, _setup, _status, _storage

APP_SOURCE = Path(__file__).parents[3] / "apps" / "htbw_voice_evidence"
if str(APP_SOURCE) not in sys.path:
    sys.path.insert(0, str(APP_SOURCE))

from htbw_voice_evidence.external_storage import (  # noqa: E402
    discover_branch,
    valid_root_id,
)

MIRROR = "custom_components.htbw.voice_evidence.async_mirror_app_options"
DELETE_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments/delete"
NOT_PROVISIONED = "external_storage_not_provisioned"


class SimulatedApp:
    """The App 0.1.5 storage-selection behaviour around its real branch discovery."""

    def __init__(self, share_dir: Path) -> None:
        self.share_dir = share_dir
        self.options: dict[str, Any] = {"retain_enrollment_recordings": False}
        self.applied: str | None = None  # runtime.storage_root_id
        self.branch: Path | None = None  # store.biometric_root (cached)
        self.reason: str | None = NOT_PROVISIONED  # external_storage_reason
        self.options_check_works = True

    # Supervisor: Core's AddonManager write, merged into the App's options.
    async def mirror(self, _hass: Any, _connection: Any, changes: dict[str, Any]) -> bool:
        options = {**self.options, **changes}
        if options.get(APP_OPTION_STORAGE_ROOT) == "":
            options.pop(APP_OPTION_STORAGE_ROOT)
        self.options = options
        return True

    def _refresh_storage(self) -> None:  # runtime.refresh_external_storage
        found = discover_branch(self.share_dir, self.applied)
        self.branch = found.branch
        self.reason = None if found.branch else (found.reason_code or NOT_PROVISIONED)

    def check(self) -> None:
        """One pass of the App's two 30-second loops: options, then storage."""
        if self.options_check_works:  # runtime.poll_options_once / apply_storage_selection
            value = self.options.get(APP_OPTION_STORAGE_ROOT)
            root = value if valid_root_id(value) else None
            if root != self.applied:
                self.applied = root
                self._refresh_storage()
        self._refresh_storage()

    def status(self) -> dict[str, Any]:
        selection = {"storage_selection": {"root_id": self.applied}}
        if self.branch is not None and self.reason is None:
            return _status(**selection)
        return _status(status="unavailable", reason_code=self.reason, **selection)

    def serve(self, aioclient_mock: AiohttpClientMocker) -> None:
        async def _respond(method: str, url: Any, _data: Any) -> AiohttpClientMockResponse:
            return AiohttpClientMockResponse(method, url, json=self.status())

        aioclient_mock.get(URL, side_effect=_respond)
        aioclient_mock.post(
            DELETE_URL, json={"scope": "household", "outcome": "deleted", "reason_code": None}
        )


class Clock:
    """Advances Home Assistant's clock so Core's own five-minute check runs."""

    def __init__(self) -> None:
        self.offset = 0

    async def core_check(self, hass: HomeAssistant) -> None:
        self.offset += VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS + 1
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=self.offset))
        await hass.async_block_till_done(wait_background_tasks=True)


@pytest.fixture
def share(tmp_path: Path) -> Path:
    connection = tmp_path / "share" / "NAS_Share"  # a Share-usage connection
    connection.mkdir(parents=True)
    return connection


@pytest.fixture
def app(share: Path, aioclient_mock: AiohttpClientMocker) -> Any:
    simulated = SimulatedApp(share.parent)
    simulated.serve(aioclient_mock)
    with patch(MIRROR, side_effect=simulated.mirror):
        yield simulated


async def _save(hass: HomeAssistant, entry: MockConfigEntry, path: str, enabled: bool) -> Any:
    """Select storage in Connected Storage when it changes, then submit Voice Evidence.

    Connected Storage is configured only in its own section (DL-212); the combined save
    of WP-13 IC-2 is retired.
    """
    if path != entry.options.get(CONF_EXTERNAL_STORAGE_PATH, ""):
        stored = await _storage(hass, entry, path)
        assert stored["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done(wait_background_tasks=True)
    flow = await open_options_section(hass, entry, "voice_evidence")
    assert CONF_EXTERNAL_STORAGE_PATH not in offered_fields(flow)
    user_input: dict[str, Any] = {
        CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete",
        CONF_VOICE_IDENTITY_ENABLED: enabled,
    }
    result = await hass.config_entries.options.async_configure(flow["flow_id"], user_input)
    await hass.async_block_till_done(wait_background_tasks=True)
    return result


async def _disable_then_clear(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Stop using storage while Voice Identity is on (Dependency Lock, DL-211).

    Voice Identity is turned off in its own section first (verified deletion), and only
    then is Connected Storage cleared; it replaces the earlier guided combined clear.
    """
    path = entry.options[CONF_EXTERNAL_STORAGE_PATH]
    result = await _save(hass, entry, path, False)
    assert result["step_id"] == "voice_identity_disable"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    result = await _storage(hass, entry, "")
    assert result["step_id"] == "connected_storage_confirm"  # its record goes with it (RM-9)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)


def _state(entry: MockConfigEntry, app: SimulatedApp, hass: HomeAssistant) -> dict[str, Any]:
    manager = entry.runtime_data.voice_evidence
    blocker = household_enrollment_blocker(entry)
    return {
        "storage": entry.runtime_data.external_storage.outcome.value,
        "voice_identity": voice_identity_enabled(entry),
        "core_outcome": manager.outcome.value,
        "core_reason": manager.reason_code,
        "blocker": blocker.value if blocker is not None else None,
        "app_option_root": app.options.get(APP_OPTION_STORAGE_ROOT),
        "app_applied_root": app.applied,
        "app_attached": app.branch is not None and app.reason is None,
        "repairs": _issues(hass) + _issues(hass, "external_storage_"),
    }


def _healthy(root_id: str) -> dict[str, Any]:
    return {
        "storage": "available",
        "voice_identity": True,
        "core_outcome": "available",
        "core_reason": None,
        "blocker": None,
        "app_option_root": root_id,
        "app_applied_root": root_id,
        "app_attached": True,
        "repairs": [],
    }


async def _start_unconfigured(
    hass: HomeAssistant, share: Path, app: SimulatedApp
) -> MockConfigEntry:
    """Same initial state for every path: no storage, Voice Identity off, App settled."""
    hass.config.allowlist_external_dirs = {str(share)}
    entry = await _setup(hass, _entry(None))
    await hass.async_block_till_done(wait_background_tasks=True)
    app.check()
    assert app.applied is None
    assert entry.runtime_data.voice_evidence.outcome is (
        VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE
    )
    assert _issues(hass) == []  # expected while Voice Identity is off
    return entry


# A-J. Storage first, then Voice Identity: the transient, convergence and final state -----
# The combined save is retired (DL-212); its convergence obligations hold for this sequence.
async def test_storage_then_voice_identity_reaches_the_converged_state(
    hass: HomeAssistant, share: Path, app: SimulatedApp
) -> None:
    clock = Clock()
    entry = await _start_unconfigured(hass, share, app)
    await _save(hass, entry, str(share), False)
    app.check()
    assert app.applied is None  # Voice Identity off: no root is mirrored
    result = await _save(hass, entry, str(share), True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    root_id = entry.runtime_data.external_storage.root_id
    assert root_id is not None

    # I. Saved, mirrored, not yet applied: an expected, quiet transient.
    state = _state(entry, app, hass)
    assert state["app_option_root"] == root_id
    assert state["app_applied_root"] is None
    assert state["core_outcome"] == "external_storage_unavailable"
    assert state["core_reason"] == NOT_PROVISIONED
    assert state["blocker"] == "app_external_storage_unavailable"
    assert state["repairs"] == []
    assert entry.runtime_data.voice_evidence.storage_selection_pending is True

    # The App applies it at its next 30-second check; Core has not looked again yet.
    # This is the state the Owner's diagnostics captured (Core's report is stale).
    app.check()
    assert app.branch is not None
    assert _state(entry, app, hass)["core_reason"] == NOT_PROVISIONED

    # J. Core's own next check (within five minutes): converged, no restart, no toggle.
    await clock.core_check(hass)
    assert _state(entry, app, hass) == _healthy(root_id)


# The verified defect: a change made again within the App's 30-second window ------------
@pytest.mark.parametrize("second_change", ["disable_then_clear", "enable_again"])
async def test_a_quick_second_change_never_leaves_a_stale_app_selection(
    hass: HomeAssistant, share: Path, app: SimulatedApp, second_change: str
) -> None:
    """Owner sequences A and C, performed faster than the App's options check.

    Core mirrored "no root" on the first change; the second change returns to the
    same root before the App read that. Core must still leave the App's options
    holding the selected root, or the App later applies the stale "no root" and
    detaches from a healthy branch.
    """
    clock = Clock()
    hass.config.allowlist_external_dirs = {str(share)}
    entry = await _setup(hass, _entry(None))
    await _save(hass, entry, str(share), True)
    app.check()
    await clock.core_check(hass)
    root_id = entry.runtime_data.external_storage.root_id
    assert _state(entry, app, hass) == _healthy(root_id)

    # First change: storage cleared (A) or Voice Identity turned off (C).
    if second_change == "disable_then_clear":
        await _disable_then_clear(hass, entry)
    else:
        result = await _save(hass, entry, str(share), False)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"confirm": True}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done(wait_background_tasks=True)
    assert app.options.get(APP_OPTION_STORAGE_ROOT) is None  # "no root" mirrored

    # Second change, before the App's next check.
    await _save(hass, entry, str(share), True)

    for _ in range(3):  # the App's checks, then Core's, repeatedly
        app.check()
        await clock.core_check(hass)
        assert _state(entry, app, hass) == _healthy(root_id)


# K. Persistent provisioning failure is still reported -----------------------------------
async def test_an_app_that_never_applies_the_selection_is_still_reported(
    hass: HomeAssistant, share: Path, app: SimulatedApp
) -> None:
    clock = Clock()
    entry = await _start_unconfigured(hass, share, app)
    app.options_check_works = False
    await _save(hass, entry, str(share), True)
    for _ in range(3):
        app.check()
        await clock.core_check(hass)
    state = _state(entry, app, hass)
    assert state["core_outcome"] == "external_storage_unavailable"
    assert state["repairs"] == ["voice_evidence_external_storage_unavailable"]
    assert state["blocker"] == "app_external_storage_unavailable"
