"""Integration Settings structure and the Connected Storage Dependency Lock (DL-211).

Owner decision (DL-211): Integration Settings are a native menu with foundational
dependencies first (Connected Storage), then BehavesWell platform extensions (Voice
Evidence). Connected Storage cannot be changed, replaced or cleared while a governed
extension that depends on it is enabled, being turned off, has incomplete cleanup, or
has a state Core cannot establish. Each extension is turned off in its own section
through its own lifecycle; nothing is turned off or deleted automatically. The lock
supersedes the WP-13 IC-2 guided combined clear (DL-202), whose Voice Identity deletion
lifecycle (DL-151, #209) is preserved unchanged.

The letters name the directive's test list (A to P). The frontend leaves a cleared field
out of the submission, so a clear is submitted without the path, as the UI does.
These are mocked integration tests, not HA-DEV runtime acceptance.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw import config_flow, extensions
from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_VOICE_IDENTITY_ENABLED,
    ExternalStorageOutcome,
    VoiceEvidenceOutcome,
)
from custom_components.htbw.extensions import (
    DependencyState,
    StorageDependency,
    blocking_dependencies,
    voice_evidence_status,
)
from custom_components.htbw.repairs_support import async_project_voice_identity_disable_issue
from custom_components.htbw.voice_evidence import voice_identity_enabled

from .conftest import OPTIONS_SECTIONS, offered_fields, open_options_section
from .test_voice_identity import (
    URL,
    _branch,
    _entry,
    _issues,
    _options,
    _setup,
    _status,
    _storage,
)

INTEGRATION = Path(__file__).parents[3] / "custom_components" / "htbw"
DELETE_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments/delete"
DELETED = {"scope": "household", "outcome": "deleted", "reason_code": None}
SYNTHETIC_SECTION = "synthetic_section"


def _strings() -> dict[str, Any]:
    strings: dict[str, Any] = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))
    return strings


def _posts(aioclient_mock: AiohttpClientMocker) -> int:
    return sum(1 for call in aioclient_mock.mock_calls if call[0] == "POST")


def _unrelated(storage: Path) -> Path:
    """Household data beside HTBW's Voice Identity folder that must never be touched."""
    keep = storage / "HTBW" / "asset_documents" / "warranty.txt"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text("synthetic household document")
    return keep


def _synthetic(state: DependencyState | Exception) -> StorageDependency:
    """A synthetic governed extension: tests only, never shipped."""

    def report(_hass: HomeAssistant, _entry: Any) -> DependencyState:
        if isinstance(state, Exception):
            raise state
        return state

    return StorageDependency(
        extension_id="synthetic",
        name="Synthetic Extension",
        storage_use="synthetic files",
        state=report,
        section_step=SYNTHETIC_SECTION,
        disablement="synthetic",
        recovery="synthetic",
    )


async def _setup_on(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    storage: Path,
    *,
    enabled: bool,
) -> MockConfigEntry:
    hass.config.allowlist_external_dirs = {str(storage)}
    aioclient_mock.get(URL, json=_status())
    return await _setup(hass, _entry(storage, enabled=enabled))


async def _locked(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    result = await open_options_section(hass, entry, "connected_storage")
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "connected_storage_locked"
    return result


async def _unlocked(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    result = await open_options_section(hass, entry, "connected_storage")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "connected_storage"
    assert offered_fields(result) == [CONF_EXTERNAL_STORAGE_PATH]
    return result


# L. Native menu: Connected Storage first, then the extensions --------------------------
async def test_integration_settings_are_a_menu_with_connected_storage_first(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["connected_storage", "voice_evidence"] == OPTIONS_SECTIONS
    options = _strings()["options"]["step"]
    for step in ("init", "connected_storage_locked"):
        menu = options[step]
        assert set(menu["menu_options"]) == set(menu["menu_option_descriptions"])
    assert list(options["init"]["menu_options"]) == OPTIONS_SECTIONS
    description = options["init"]["description"]
    assert description.index("FOUNDATIONAL DEPENDENCIES") < description.index(
        "BEHAVESWELL PLATFORM EXTENSIONS"
    )


# A, K. Locked while Voice Identity is enabled; the blocker is named exactly ---------------
async def test_storage_is_locked_while_voice_identity_is_enabled(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=True)
    before = dict(entry.options)
    result = await _locked(hass, entry)
    # The path stays visible; no field is offered, so it cannot be edited.
    assert list(result["data_schema"].schema) == ["next_step_id"]  # a menu: no path field
    assert result["description_placeholders"] == {
        "path": str(tmp_path),
        "blocking": "- Voice Evidence: Enabled",
    }
    # L. The route to the blocking extension's own section.
    assert result["menu_options"] == ["voice_evidence"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "voice_evidence"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "voice_evidence"
    # While locked, the Voice Evidence section offers no storage path either.
    assert CONF_EXTERNAL_STORAGE_PATH not in offered_fields(result)
    hass.config_entries.options.async_abort(result["flow_id"])
    assert dict(entry.options) == before
    assert voice_identity_enabled(entry) is True
    assert _branch(tmp_path).is_dir()
    assert _posts(aioclient_mock) == 0


# B. Unlocked after a verified turn-off; then the household clears storage ----------------
async def test_storage_unlocks_after_voice_identity_is_turned_off_in_its_section(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    aioclient_mock.post(DELETE_URL, json=DELETED)
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=True)
    keep = _unrelated(tmp_path)
    for sub in ("voiceprints", "recordings/incoming", "recordings/retained"):
        (_branch(tmp_path) / sub).mkdir(parents=True)
    result = await _locked(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "voice_evidence"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"retain_enrollment_recordings": "delete", CONF_VOICE_IDENTITY_ENABLED: False},
    )
    # The existing biometric deletion warning, unchanged: an unchecked, required checkbox.
    assert result["step_id"] == "voice_identity_disable"
    ((key, validator),) = result["data_schema"].schema.items()
    assert key == "confirm"
    assert key.default() is False
    assert validator is bool
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"confirm": False}
    )
    assert result["errors"] == {"base": "voice_identity_disable_not_confirmed"}
    assert _posts(aioclient_mock) == 0
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    # E. No cascade: turning Voice Identity off does not touch the storage location.
    assert voice_identity_enabled(entry) is False
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    assert _posts(aioclient_mock) == 1
    assert not _branch(tmp_path).exists()
    assert _issues(hass, "voice_identity_disable_failed") == []

    # Every blocker has cleared: Connected Storage is editable, and clearing deletes nothing.
    result = await _unlocked(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["step_id"] == "connected_storage_confirm"  # its record goes with it (RM-9)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
    assert entry.runtime_data.external_storage.outcome is ExternalStorageOutcome.NOT_CONFIGURED
    assert keep.read_text() == "synthetic household document"
    assert (tmp_path / "HTBW").is_dir()
    assert _posts(aioclient_mock) == 1


# C. Locked while the turn-off runs ------------------------------------------------------
async def test_storage_stays_locked_while_voice_identity_is_being_turned_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=True)
    entry.runtime_data.voice_evidence.removal_in_progress = True
    result = await _locked(hass, entry)
    assert result["description_placeholders"]["blocking"] == "- Voice Evidence: Turning off"
    # A second turn-off is refused, never run twice, and claims nothing.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "voice_evidence"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"retain_enrollment_recordings": "delete", CONF_VOICE_IDENTITY_ENABLED: False},
    )
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_removal_in_progress"}
    assert _posts(aioclient_mock) == 0
    assert _issues(hass, "voice_identity_disable_failed") == []
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)


# D, O. Locked after a failed cleanup; Repairs explains; a retry unlocks ------------------
async def test_storage_stays_locked_after_a_failed_turn_off_until_a_retry_succeeds(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    aioclient_mock.post(
        DELETE_URL,
        json={"scope": "household", "outcome": "delete_failed", "reason_code": "synthetic"},
    )
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=True)
    before = dict(entry.options)
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: False})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert _issues(hass, "voice_identity_disable_failed") == ["voice_identity_disable_failed"]
    assert voice_identity_enabled(entry) is True
    assert dict(entry.options) == before
    assert _branch(tmp_path).is_dir()

    locked = await _locked(hass, entry)
    assert locked["description_placeholders"]["blocking"] == (
        "- Voice Evidence: Turning off did not complete"
    )
    hass.config_entries.options.async_abort(locked["flow_id"])

    # The same turn-off, retried once the App can delete, completes and unlocks storage.
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=_status())
    aioclient_mock.post(DELETE_URL, json=DELETED)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert _issues(hass, "voice_identity_disable_failed") == []
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    await _unlocked(hass, entry)


async def test_an_unresolved_disable_failure_keeps_storage_locked_after_voice_identity_is_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """Incomplete cleanup blocks on its own, even where Voice Identity is recorded off."""
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    async_project_voice_identity_disable_issue(hass, entry, "synthetic")
    result = await _locked(hass, entry)
    assert result["description_placeholders"]["blocking"] == (
        "- Voice Evidence: Turning off did not complete"
    )


# E, I, J. Backend enforcement at submit: rejected, explained, path kept, no cascade ------
@pytest.mark.parametrize("submitted", ["other", "cleared", "unchanged"])
async def test_a_change_submitted_after_the_lock_applies_is_rejected(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path, submitted: str
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    other = tmp_path / "other"
    other.mkdir()
    form = await _unlocked(hass, entry)  # shown while nothing depended on the storage
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert voice_identity_enabled(entry) is True
    before = dict(entry.options)

    user_input = {
        "other": {CONF_EXTERNAL_STORAGE_PATH: str(other)},
        "cleared": {},
        "unchanged": {CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)},
    }[submitted]
    result = await hass.config_entries.options.async_configure(form["flow_id"], user_input)
    await hass.async_block_till_done()
    if submitted == "unchanged":
        # Not a change: nothing to refuse, and nothing changes.
        assert result["type"] is FlowResultType.CREATE_ENTRY
    else:
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "storage_locked"}
        assert result["description_placeholders"] == {"blocking": "- Voice Evidence: Enabled"}
    assert dict(entry.options) == before
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)
    assert voice_identity_enabled(entry) is True
    assert _branch(tmp_path).is_dir()
    assert not (other / "HTBW").exists()
    assert _posts(aioclient_mock) == 0


# H. Installed but not enabled does not block ---------------------------------------------
async def test_an_installed_extension_that_is_not_enabled_does_not_block(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    status = voice_evidence_status(entry)
    assert (status.installed, status.available, status.enabled) == (True, True, False)
    assert blocking_dependencies(hass, entry) == []
    other = tmp_path / "other"
    other.mkdir()
    result = await _unlocked(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_EXTERNAL_STORAGE_PATH: str(other)}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(other)


# F, G. The governed inventory, not Voice Evidence alone, decides the lock ----------------
@pytest.mark.parametrize(
    ("voice_identity_on", "synthetic", "expected_lines", "expected_routes"),
    [
        (
            True,
            DependencyState.ENABLED,
            ["- Voice Evidence: Enabled", "- Synthetic Extension: Enabled"],
            ["voice_evidence", SYNTHETIC_SECTION],
        ),
        (
            False,
            DependencyState.ENABLED,
            ["- Synthetic Extension: Enabled"],
            [SYNTHETIC_SECTION],
        ),
        (
            True,
            DependencyState.INACTIVE,
            ["- Voice Evidence: Enabled"],
            ["voice_evidence"],
        ),
        (
            False,
            DependencyState.CLEANUP_INCOMPLETE,
            ["- Synthetic Extension: Turning off did not complete"],
            [SYNTHETIC_SECTION],
        ),
    ],
    ids=["both_enabled", "one_off_one_on", "one_on_one_off", "cleanup_incomplete"],
)
async def test_every_governed_dependency_is_evaluated(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    voice_identity_on: bool,
    synthetic: DependencyState,
    expected_lines: list[str],
    expected_routes: list[str],
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=voice_identity_on)
    with patch.object(
        extensions,
        "STORAGE_DEPENDENCIES",
        (*extensions.STORAGE_DEPENDENCIES, _synthetic(synthetic)),
    ):
        result = await _locked(hass, entry)
    assert result["description_placeholders"]["blocking"] == "\n".join(expected_lines)
    assert result["menu_options"] == expected_routes
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)


async def test_a_state_core_cannot_establish_blocks(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    with patch.object(
        extensions,
        "STORAGE_DEPENDENCIES",
        (*extensions.STORAGE_DEPENDENCIES, _synthetic(RuntimeError("synthetic"))),
    ):
        result = await _locked(hass, entry)
    assert result["description_placeholders"]["blocking"] == (
        "- Synthetic Extension: State unknown"
    )
    # A loaded entry is what lets Core read Voice Evidence: without it, the state is unknown.
    unloaded = _entry(tmp_path)
    assert extensions.STORAGE_DEPENDENCIES[0].state(hass, unloaded) is DependencyState.UNRESOLVED


# K, M, N. The governed inventory, the household text and no unapproved controls ---------
def test_voice_evidence_is_the_only_governed_storage_dependency() -> None:
    (dependency,) = extensions.STORAGE_DEPENDENCIES
    assert dependency.extension_id == "voice_evidence"
    assert dependency.name == "Voice Evidence"
    assert dependency.section_step == "voice_evidence"
    assert dependency.storage_use and dependency.disablement and dependency.recovery
    # The superseded guided combined clear (DL-202) is gone from the options flow.
    assert not hasattr(config_flow.HTBWOptionsFlow, "async_step_storage_clear")
    assert not hasattr(config_flow, "STORAGE_DEPENDENCIES")


def test_connected_storage_text_names_every_governed_dependency() -> None:
    """Functionality and household explanation evolve together (DL-211)."""
    step = _strings()["options"]["step"]
    description = step["connected_storage"]["description"]
    uses = description[description.index("What uses it:") : description.index("Changing")]
    for dependency in extensions.STORAGE_DEPENDENCIES:
        assert f"- {dependency.name} (available)" in uses
        assert dependency.section_step in step["connected_storage_locked"]["menu_options"]
    # Approved but not built is never presented as available; Explainability is not here.
    assert "- Asset Intelligence documents (approved, not available yet)" in uses
    assert "Explainab" not in description
    assert "not an App" in description
    assert (
        "you cannot change or remove this storage location while an extension that "
        "depends on it is enabled"
    ) in description
    assert "does not automatically delete unrelated household files" in description
    locked = step["connected_storage_locked"]["description"]
    assert locked.startswith("STORAGE LOCATION LOCKED")
    assert "{path}" in locked and "{blocking}" in locked


def test_no_unapproved_extension_control_is_offered() -> None:
    step = _strings()["options"]["step"]
    assert set(step) == {
        "init",
        "connected_storage",
        "connected_storage_confirm",
        "connected_storage_locked",
        "voice_evidence",
        "voice_identity_disable",
    }
    flow_steps = {
        name for name in vars(config_flow.HTBWOptionsFlow) if name.startswith("async_step_")
    }
    assert flow_steps == {f"async_step_{name}" for name in step}
    # Extended Explainability is described as planned, with no control (DL-211).
    init = step["init"]["description"]
    assert "Extended Explainability is planned but not available yet" in init
    assert "Explainability is planned and not available yet" in init
    assert "not Connected Storage" in init
    assert not any("explainab" in name.lower() for name in step["init"]["menu_options"])
    translations = json.loads(
        (INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8")
    )
    assert translations["options"] == _strings()["options"]


# Voice Evidence section: the four states and "Enable Core access" ------------------------
async def test_the_switch_is_not_offered_without_an_installed_app(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, provisioned=False))
    result = await open_options_section(hass, entry, "voice_evidence")
    assert CONF_VOICE_IDENTITY_ENABLED not in offered_fields(result)
    placeholders = result["description_placeholders"]
    assert {key: placeholders[key] for key in ("installed", "available", "enabled", "ready")} == {
        "installed": "no",
        "available": "no",
        "enabled": "no",
        "ready": "no",
    }


async def test_the_section_reports_installed_available_enabled_and_ready_distinctly(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    result = await open_options_section(hass, entry, "voice_evidence")
    assert offered_fields(result)[-1] == CONF_VOICE_IDENTITY_ENABLED
    assert result["description_placeholders"]["installed"] == "yes"
    assert result["description_placeholders"]["enabled"] == "no"
    assert result["description_placeholders"]["ready"] == "no"
    hass.config_entries.options.async_abort(result["flow_id"])

    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    evidence = entry.runtime_data.voice_evidence
    evidence.outcome = VoiceEvidenceOutcome.AVAILABLE
    assert voice_evidence_status(entry).as_dict() == {
        "installed": True,
        "available": True,
        "enabled": True,
        "ready": True,
    }
    # Enabled for Core, and the App answers, but it is still getting ready: not ready.
    evidence.outcome = VoiceEvidenceOutcome.NOT_READY
    assert voice_evidence_status(entry).as_dict() == {
        "installed": True,
        "available": True,
        "enabled": True,
        "ready": False,
    }
    evidence.outcome = VoiceEvidenceOutcome.AVAILABLE
    evidence.removal_in_progress = True
    assert voice_evidence_status(entry).ready is False
    evidence.removal_in_progress = False


async def test_enabling_is_refused_when_the_app_stops_being_available(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    before = dict(entry.options)
    form = await open_options_section(hass, entry, "voice_evidence")
    assert CONF_VOICE_IDENTITY_ENABLED in offered_fields(form)
    entry.runtime_data.voice_evidence.outcome = VoiceEvidenceOutcome.UNREACHABLE
    result = await hass.config_entries.options.async_configure(
        form["flow_id"],
        {
            "retain_enrollment_recordings": "delete",
            CONF_VOICE_IDENTITY_ENABLED: True,
        },
    )
    assert result["errors"] == {CONF_VOICE_IDENTITY_ENABLED: "voice_evidence_app_not_available"}
    assert dict(entry.options) == before
    assert voice_identity_enabled(entry) is False
    assert not _branch(tmp_path).exists()


# DL-212: Voice Evidence consumes Connected Storage; it never configures it ---------------
@pytest.mark.parametrize(
    ("storage", "enabled", "expected_path", "expected_health"),
    [
        ("tmp", True, "tmp", "available"),  # A. enabled
        ("tmp", False, "tmp", "available"),  # B. disabled
        (None, False, "not configured", "not configured"),  # C. storage unconfigured
    ],
    ids=["voice_identity_on", "voice_identity_off", "storage_unconfigured"],
)
async def test_voice_evidence_never_offers_a_storage_selector(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    storage: str | None,
    enabled: bool,
    expected_path: str,
    expected_health: str,
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path if storage else None, enabled=enabled))
    result = await open_options_section(hass, entry, "voice_evidence")
    assert result["step_id"] == "voice_evidence"
    # A, B, C. Retention and the Core access switch only: never a storage field.
    assert offered_fields(result) == [
        "retain_enrollment_recordings",
        CONF_VOICE_IDENTITY_ENABLED,
    ]
    # D. The current location and its health are shown, read-only.
    placeholders = result["description_placeholders"]
    assert placeholders["path"] == (str(tmp_path) if expected_path == "tmp" else expected_path)
    assert placeholders["storage_health"] == expected_health


async def test_unavailable_storage_health_is_reported_read_only(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = set()  # selected, not yet allowed (#211)
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    result = await open_options_section(hass, entry, "voice_evidence")
    assert CONF_EXTERNAL_STORAGE_PATH not in offered_fields(result)
    assert result["description_placeholders"]["path"] == str(tmp_path)
    assert result["description_placeholders"]["storage_health"] == (
        "not available (see Settings > System > Repairs)"
    )


async def test_without_storage_voice_identity_is_refused_and_points_to_connected_storage(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """E, F. The prerequisite is explained, enablement refused, storage stays its own."""
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(None))
    before = dict(entry.options)
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["errors"] == {CONF_VOICE_IDENTITY_ENABLED: "voice_identity_requires_storage"}
    assert dict(entry.options) == before
    assert voice_identity_enabled(entry) is False
    error = _strings()["options"]["error"]["voice_identity_requires_storage"]
    assert "open Connected Storage" in error
    # G. Connected Storage stays configurable in its own section.
    await _unlocked(hass, entry)


def test_voice_evidence_text_explains_the_storage_prerequisite_without_a_selector() -> None:
    """E, L. The storage prerequisite is explained; the retired combined save is gone."""
    step = _strings()["options"]["step"]["voice_evidence"]
    description = step["description"]
    assert "Connected Storage must be configured and available before you can turn on" in (
        description
    )
    assert "go back to Integration Settings and open Connected Storage" in description
    assert "While Voice Identity is on, the storage location is locked." in description
    assert "{path}" in description and "{storage_health}" in description
    assert "belong to the Voice Evidence App" in description
    assert "Voice Identity folder" in description
    assert "same save" not in description
    assert CONF_EXTERNAL_STORAGE_PATH not in step["data"]
    assert CONF_EXTERNAL_STORAGE_PATH not in step["data_description"]
    errors = _strings()["options"]["error"]
    assert "voice_identity_storage_not_allowed" not in errors  # proposed-path checks retired
    assert "voice_identity_storage_unhealthy" not in errors
    assert not any("same save" in text for text in errors.values())


async def test_clearing_storage_in_its_section_is_kept_with_voice_identity_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    entry = await _setup_on(hass, aioclient_mock, tmp_path, enabled=False)
    result = await _storage(hass, entry, "")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == ""
