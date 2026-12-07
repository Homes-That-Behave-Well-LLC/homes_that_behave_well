"""#212: Voice Identity capability, Enroll Voice readiness, and App DL-41 outcomes.

Synthetic data only: no recording, Voiceprint, or household identifier.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    VOICE_EVIDENCE_INSTALL_URL,
    VOICE_EVIDENCE_REASON_OUTCOMES,
    VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD,
    VOICE_IDENTITY_CAPABILITY_ID,
    ExternalStorageOutcome,
    VoiceEvidenceOutcome,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.external_storage import (
    CapabilityNotEmptyError,
    CapabilityOwnershipError,
    remove_empty_capability_sync,
)
from custom_components.htbw.voice_enrollment import (
    ConsentState,
    EnrollmentBlocker,
    enrollment_readiness,
    evaluate_enrollment_readiness,
    voice_identity_consent,
)

from .conftest import household_entry

SECRET = "Q" * 43
URL = "http://local-htbw-voice-evidence:8099/v1/status"
INTEGRATION_DIR = Path(__file__).parents[3] / "custom_components" / "htbw"
PERSON = "person.synthetic_member"


def _status(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "contract_version": "1.0",
        "app_version": "0.1.2",
        "status": "available",
        "reason_code": None,
        "compatibility_id": "cmp-1",
        "encoder_family": "fake",
        "encoder_version": "1",
        "audio_contract_version": "pcm_s16le_16000hz_mono.v1",
        "model_artifact": {"state": "valid", "model_id": "m", "revision": "r", "sha256": "0" * 64},
        "storage": {"state": "available"},
        "optional_capabilities": [],
        "retention": {"applied_retain_enrollment_recordings": False},
        "voiceprints": [],
    }
    payload.update(overrides)
    return payload


def _entry(
    storage: Path | None = None, *, enabled: bool = False, provisioned: bool = True
) -> MockConfigEntry:
    options: dict[str, Any] = {CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete"}
    if storage is not None:
        options[CONF_EXTERNAL_STORAGE_PATH] = str(storage)
    if enabled:
        options[CONF_VOICE_IDENTITY_ENABLED] = True
    data = (
        {
            "voice_evidence": {
                "host": "local-htbw-voice-evidence",
                "port": 8099,
                "api_secret": SECRET,
                "app_slug": "local_htbw_voice_evidence",
            }
        }
        if provisioned
        else {}
    )
    return household_entry(data=data, options=options)


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> MockConfigEntry:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


def _issues(hass: HomeAssistant, prefix: str = "voice_evidence_") -> list[str]:
    return sorted(
        issue_id
        for domain, issue_id in ir.async_get(hass).issues
        if domain == DOMAIN and issue_id.startswith(prefix)
    )


def _branch(storage: Path) -> Path:
    return storage / "HTBW" / VOICE_IDENTITY_CAPABILITY_ID


# Readiness gate: each prerequisite independently (#212 item 5) --------------------------
READY: dict[str, Any] = {
    "external_storage": ExternalStorageOutcome.AVAILABLE,
    "voice_identity_enabled": True,
    "voice_evidence": VoiceEvidenceOutcome.AVAILABLE,
    "consent": ConsentState.GRANTED,
    "voiceprint_exists": False,
}


def test_all_prerequisites_met_makes_enrollment_available() -> None:
    readiness = evaluate_enrollment_readiness(**READY)
    assert readiness.available is True
    assert readiness.blocker is None


@pytest.mark.parametrize(
    ("override", "blocker"),
    [
        (
            {"external_storage": ExternalStorageOutcome.NOT_CONFIGURED},
            EnrollmentBlocker.EXTERNAL_STORAGE_NOT_CONFIGURED,
        ),
        *[
            ({"external_storage": outcome}, EnrollmentBlocker.EXTERNAL_STORAGE_UNHEALTHY)
            for outcome in ExternalStorageOutcome
            if outcome
            not in (ExternalStorageOutcome.AVAILABLE, ExternalStorageOutcome.NOT_CONFIGURED)
        ],
        ({"voice_identity_enabled": False}, EnrollmentBlocker.VOICE_IDENTITY_DISABLED),
        (
            {"voice_evidence": VoiceEvidenceOutcome.NOT_CONFIGURED},
            EnrollmentBlocker.APP_NOT_INSTALLED,
        ),
        ({"voice_evidence": VoiceEvidenceOutcome.UNREACHABLE}, EnrollmentBlocker.APP_UNREACHABLE),
        (
            {"voice_evidence": VoiceEvidenceOutcome.AUTHENTICATION_FAILED},
            EnrollmentBlocker.APP_AUTHENTICATION_FAILED,
        ),
        (
            {"voice_evidence": VoiceEvidenceOutcome.INCOMPATIBLE},
            EnrollmentBlocker.APP_INCOMPATIBLE,
        ),
        (
            {"voice_evidence": VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE},
            EnrollmentBlocker.APP_EXTERNAL_STORAGE_UNAVAILABLE,
        ),
        ({"voice_evidence": VoiceEvidenceOutcome.NOT_READY}, EnrollmentBlocker.APP_NOT_READY),
        (
            {"voice_evidence": VoiceEvidenceOutcome.APP_UNAVAILABLE},
            EnrollmentBlocker.APP_NOT_READY,
        ),
        (
            {"voice_evidence": VoiceEvidenceOutcome.MODEL_UNAVAILABLE},
            EnrollmentBlocker.MODEL_UNAVAILABLE,
        ),
        (
            {"voice_evidence": VoiceEvidenceOutcome.ENCODER_UNAVAILABLE},
            EnrollmentBlocker.ENCODER_UNAVAILABLE,
        ),
        *[
            ({"consent": state}, EnrollmentBlocker.CONSENT_NOT_GRANTED)
            for state in ConsentState
            if state is not ConsentState.GRANTED
        ],
        ({"voiceprint_exists": True}, EnrollmentBlocker.VOICEPRINT_EXISTS),
        ({"voiceprint_exists": None}, EnrollmentBlocker.VOICEPRINT_EXISTS),
    ],
)
def test_each_missing_prerequisite_blocks_independently(
    override: dict[str, Any], blocker: EnrollmentBlocker
) -> None:
    readiness = evaluate_enrollment_readiness(**{**READY, **override})
    assert readiness.available is False
    assert readiness.blocker is blocker


def test_every_voice_evidence_outcome_is_gated() -> None:
    for outcome in VoiceEvidenceOutcome:
        readiness = evaluate_enrollment_readiness(**{**READY, "voice_evidence": outcome})
        assert readiness.available is (outcome is VoiceEvidenceOutcome.AVAILABLE)


def test_earlier_prerequisite_is_reported_first() -> None:
    readiness = evaluate_enrollment_readiness(
        external_storage=ExternalStorageOutcome.UNAVAILABLE,
        voice_identity_enabled=False,
        voice_evidence=VoiceEvidenceOutcome.NOT_CONFIGURED,
        consent=ConsentState.NOT_GIVEN,
        voiceprint_exists=True,
    )
    assert readiness.blocker is EnrollmentBlocker.EXTERNAL_STORAGE_UNHEALTHY


async def test_consent_fails_closed_when_everything_else_is_ready(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """No DL-56 consent record exists yet: absence is never authorization."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    assert voice_identity_consent(entry, PERSON) is ConsentState.NOT_GIVEN
    readiness = enrollment_readiness(entry, PERSON)
    assert readiness.blocker is EnrollmentBlocker.CONSENT_NOT_GRANTED


async def test_readiness_reflects_runtime_prerequisites(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(None, enabled=True))
    assert (
        enrollment_readiness(entry, PERSON).blocker
        is EnrollmentBlocker.EXTERNAL_STORAGE_NOT_CONFIGURED
    )


# App DL-41 outcomes (#212 item 7) -------------------------------------------------------
@pytest.mark.parametrize(("reason", "outcome"), sorted(VOICE_EVIDENCE_REASON_OUTCOMES.items()))
async def test_each_app_reason_maps_to_its_distinct_outcome(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    reason: str,
    outcome: VoiceEvidenceOutcome,
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(status="unavailable", reason_code=reason))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    manager = entry.runtime_data.voice_evidence
    assert manager.outcome is outcome
    assert manager.reason_code == reason
    assert manager.voiceprint_exists(PERSON) is None
    for _ in range(VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD):
        await manager.async_refresh()
    assert _issues(hass) == [f"voice_evidence_{outcome.value}"]


async def test_unknown_app_reason_stays_generic(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(URL, json=_status(status="unavailable", reason_code="storage_unavailable"))
    entry = await _setup(hass, _entry())
    assert entry.runtime_data.voice_evidence.outcome is VoiceEvidenceOutcome.APP_UNAVAILABLE
    assert _issues(hass) == ["voice_evidence_app_unavailable"]


@pytest.mark.parametrize("reason", ["starting", "model_downloading"])
async def test_self_clearing_outcomes_are_raised_only_after_they_persist(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, reason: str
) -> None:
    aioclient_mock.get(URL, json=_status(status="unavailable", reason_code=reason))
    entry = await _setup(hass, _entry())
    manager = entry.runtime_data.voice_evidence
    for _ in range(VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD - 2):
        await manager.async_refresh()
    assert _issues(hass) == []
    await manager.async_refresh()
    assert _issues(hass) == [f"voice_evidence_{manager.outcome.value}"]


async def test_app_storage_outcome_is_quiet_while_voice_identity_is_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(
        URL,
        json=_status(status="unavailable", reason_code="external_storage_not_provisioned"),
    )
    entry = await _setup(hass, _entry())
    manager = entry.runtime_data.voice_evidence
    assert manager.outcome is VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE
    assert _issues(hass) == []


async def test_app_not_installed_is_quiet_while_voice_identity_is_off(hass: HomeAssistant) -> None:
    entry = await _setup(hass, _entry(provisioned=False))
    assert entry.runtime_data.voice_evidence.outcome is VoiceEvidenceOutcome.NOT_CONFIGURED
    assert _issues(hass) == []


async def test_app_not_installed_gives_install_guidance_when_voice_identity_is_on(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True, provisioned=False))
    assert entry.runtime_data.voice_evidence.outcome is VoiceEvidenceOutcome.NOT_CONFIGURED
    assert _issues(hass) == ["voice_evidence_not_configured"]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "voice_evidence_not_configured")
    assert issue is not None
    assert issue.learn_more_url == VOICE_EVIDENCE_INSTALL_URL
    assert issue.learn_more_url.startswith(
        "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/"
    )
    assert enrollment_readiness(entry, PERSON).blocker is EnrollmentBlocker.APP_NOT_INSTALLED


def test_every_repairs_outcome_has_translations() -> None:
    for name in ("strings.json", "translations/en.json"):
        issues = json.loads((INTEGRATION_DIR / name).read_text(encoding="utf-8"))["issues"]
        for outcome in VoiceEvidenceOutcome:
            if outcome is VoiceEvidenceOutcome.AVAILABLE:
                continue
            text = issues[f"voice_evidence_{outcome.value}"]
            assert text["title"]
            assert text["description"]


# Household Voice Identity capability (#212; DL-151 SS2.3/SS2.4) ---------------------------
async def test_setup_provisions_the_branch_just_in_time(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    assert _branch(tmp_path).is_dir()
    # Replaced or restored storage: the branch is recreated on the next healthy check.
    _branch(tmp_path).rmdir()
    await entry.runtime_data.external_storage.async_refresh()
    assert _branch(tmp_path).is_dir()


async def test_branch_is_never_created_while_voice_identity_is_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    await _setup(hass, _entry(tmp_path))
    assert (tmp_path / "HTBW").is_dir()
    assert not _branch(tmp_path).exists()


async def _options(hass: HomeAssistant, entry: MockConfigEntry, **values: Any) -> Any:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete",
            CONF_EXTERNAL_STORAGE_PATH: entry.options.get(CONF_EXTERNAL_STORAGE_PATH, ""),
            **values,
        },
    )


async def test_enabling_with_healthy_storage_creates_the_branch(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True
    assert _branch(tmp_path).is_dir()


async def test_enabling_without_healthy_storage_is_refused(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(None))
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_VOICE_IDENTITY_ENABLED: "voice_identity_requires_storage"}
    assert CONF_VOICE_IDENTITY_ENABLED not in entry.options


async def test_enabling_together_with_a_new_storage_path_is_refused(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path))
    other = tmp_path / "other"
    other.mkdir()
    result = await _options(
        hass,
        entry,
        **{CONF_VOICE_IDENTITY_ENABLED: True, CONF_EXTERNAL_STORAGE_PATH: str(other)},
    )
    assert result["errors"] == {CONF_VOICE_IDENTITY_ENABLED: "voice_identity_storage_changed"}
    assert not _branch(other).exists()


async def _start_disable(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: False})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "voice_identity_disable"
    return result


async def test_disabling_requires_explicit_confirmation(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _start_disable(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"confirm": False}
    )
    assert result["errors"] == {"base": "voice_identity_disable_not_confirmed"}
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True
    assert _branch(tmp_path).is_dir()


async def test_disabling_removes_a_branch_that_holds_no_files(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    # The App's own (empty) layout inside the branch.
    for sub in ("voiceprints", "recordings/incoming", "recordings/retained"):
        (_branch(tmp_path) / sub).mkdir(parents=True)
    result = await _start_disable(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is False
    assert not _branch(tmp_path).exists()
    assert (tmp_path / "HTBW").is_dir()
    # Disabled: the next healthy check does not recreate it.
    await entry.runtime_data.external_storage.async_refresh()
    assert not _branch(tmp_path).exists()


async def test_disabling_never_deletes_biometric_files(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status(status="unavailable", reason_code="starting"))
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    artifact = _branch(tmp_path) / "voiceprints" / "synthetic-key" / "record.json"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("{}")
    result = await _start_disable(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_evidence_present"}
    assert artifact.read_text() == "{}"
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_disabling_is_refused_while_the_app_reports_voiceprints(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(
        URL,
        json=_status(
            voiceprints=[
                {
                    "person_id": PERSON,
                    "voiceprint_exists": True,
                    "voiceprint_state": "current",
                    "retained_recordings": False,
                }
            ]
        ),
    )
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _start_disable(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_evidence_present"}
    assert _branch(tmp_path).is_dir()


async def test_disabling_is_refused_while_storage_is_unavailable(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    hass.config.allowlist_external_dirs = set()
    await entry.runtime_data.external_storage.async_refresh()
    result = await _start_disable(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    assert result["errors"] == {"base": "voice_identity_storage_unavailable"}
    assert _branch(tmp_path).is_dir()


# File-safe removal -----------------------------------------------------------------------
def test_remove_empty_capability_removes_only_empty_trees(tmp_path: Path) -> None:
    root = tmp_path / "HTBW"
    (root / "voice_identity" / "a" / "b").mkdir(parents=True)
    sibling = root / "asset_documents" / "keep.txt"
    sibling.parent.mkdir()
    sibling.write_text("sibling")
    assert remove_empty_capability_sync(root, "voice_identity") is True
    assert not (root / "voice_identity").exists()
    assert sibling.read_text() == "sibling"
    assert remove_empty_capability_sync(root, "voice_identity") is False


def test_remove_empty_capability_refuses_any_file(tmp_path: Path) -> None:
    root = tmp_path / "HTBW"
    deep = root / "voice_identity" / "recordings" / "retained" / "k"
    deep.mkdir(parents=True)
    (root / "voice_identity" / "voiceprints").mkdir()
    (deep / "rec-00.pcm").write_bytes(b"\x00\x01")
    with pytest.raises(CapabilityNotEmptyError):
        remove_empty_capability_sync(root, "voice_identity")
    # Nothing at all was removed, not even the empty sibling directory.
    assert (deep / "rec-00.pcm").read_bytes() == b"\x00\x01"
    assert (root / "voice_identity" / "voiceprints").is_dir()


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_remove_empty_capability_refuses_links(tmp_path: Path) -> None:
    root = tmp_path / "HTBW"
    (root / "voice_identity").mkdir(parents=True)
    target = tmp_path / "elsewhere"
    target.mkdir()
    (root / "voice_identity" / "link").symlink_to(target, target_is_directory=True)
    with pytest.raises(CapabilityNotEmptyError):
        remove_empty_capability_sync(root, "voice_identity")
    assert target.is_dir()


def test_remove_empty_capability_rejects_escaping_ids(tmp_path: Path) -> None:
    root = tmp_path / "HTBW"
    root.mkdir()
    with pytest.raises(CapabilityOwnershipError):
        remove_empty_capability_sync(root, "..")


# Diagnostics ------------------------------------------------------------------------------
async def test_diagnostics_report_voice_identity_without_paths_or_people(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    rendered = json.dumps(diagnostics)
    assert str(tmp_path) not in rendered
    assert SECRET not in rendered
    voice = diagnostics["household"]["voice_evidence"]["voice_identity"]
    assert voice == {"enabled": True, "household_enrollment_blocker": None}
