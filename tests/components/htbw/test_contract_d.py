"""#212: Contract D coordination and the destructive household Voice Identity disable.

The App is simulated by a stateful fake over the mocked HTTP client. The Integration
never touches a biometric file: every deletion below is the fake App's.
Synthetic data only.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.htbw.const import CONF_VOICE_IDENTITY_ENABLED, DOMAIN
from custom_components.htbw.voice_evidence import (
    VoiceEvidenceConnection,
    async_request_delete,
    async_request_delete_household,
)

from .test_voice_identity import (
    URL,
    _branch,
    _entry,
    _options,
    _setup,
    _status,
)

DELETE_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments/delete"
ALICE = "person.synthetic_a"
BOB = "person.synthetic_b"


@dataclass
class FakeApp:
    """Contract A status plus both Contract D forms over synthetic enrollment state.

    The household form deletes the App's own biometric locations in the branch, as
    the real App does; the Integration never touches them.
    """

    people: list[str] = field(default_factory=list)
    available: bool = True
    reachable: bool = True
    branch: Path | None = None
    # person_id -> behaviour: "fail" answers delete_failed; "lie" answers deleted but keeps it.
    behaviour: dict[str, str] = field(default_factory=dict)
    # Household behaviour: "ok", "fail" (delete_failed), "lie" (deleted, keeps everything).
    household: str = "ok"
    deletes: list[str] = field(default_factory=list)
    household_deletes: list[bool] = field(default_factory=list)  # branch existed at the time
    status_code: int = 200

    async def status(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        if not self.reachable:
            raise ConnectionError("synthetic: App not running")
        payload = (
            _status(
                voiceprints=[
                    {
                        "person_id": pid,
                        "voiceprint_exists": True,
                        "voiceprint_state": "current",
                        "retained_recordings": True,
                    }
                    for pid in self.people
                ]
            )
            if self.available
            else _status(status="unavailable", reason_code="encoder_load_failed", voiceprints=[])
        )
        return AiohttpClientMockResponse(method, url, json=payload)

    async def delete(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        if not self.reachable:
            raise ConnectionError("synthetic: App not running")
        if self.status_code != 200:
            return AiohttpClientMockResponse(method, url, status=self.status_code, json={})
        if "scope" in data:
            return AiohttpClientMockResponse(method, url, json=self._delete_household(data))
        person_id = data["person_id"]
        self.deletes.append(person_id)
        mode = self.behaviour.get(person_id)
        if mode == "fail":
            body = {
                "person_id": person_id,
                "outcome": "delete_failed",
                "reason_code": "storage_error",
            }
        else:
            if mode != "lie" and person_id in self.people:
                self.people.remove(person_id)
            body = {"person_id": person_id, "outcome": "deleted", "reason_code": None}
        return AiohttpClientMockResponse(method, url, json=body)

    def _delete_household(self, data: dict[str, Any]) -> dict[str, Any]:
        assert data == {"scope": "household"}
        self.household_deletes.append(self.branch is not None and self.branch.is_dir())
        if self.household == "fail":
            return {
                "scope": "household",
                "outcome": "delete_failed",
                "reason_code": "storage_error",
            }
        if self.household == "ok":
            self.people.clear()
            if self.branch is not None:
                for location in ("voiceprints", "recordings"):
                    target = self.branch / location
                    if target.is_dir():
                        for entry in list(target.iterdir()):
                            if entry.is_dir():
                                shutil.rmtree(entry)
                            else:
                                entry.unlink()
        return {"scope": "household", "outcome": "deleted", "reason_code": None}


@pytest.fixture
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    fake = FakeApp(people=[ALICE, BOB], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


def _disable_issue(hass: HomeAssistant) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, "voice_identity_disable_failed")


async def _confirm_disable(hass: HomeAssistant, entry: Any) -> Any:
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: False})
    assert result["step_id"] == "voice_identity_disable"
    return await hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})


# Person-scoped deletion -------------------------------------------------------------------
async def test_person_deletion_is_confirmed_by_the_app_and_contract_a(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    manager = entry.runtime_data.voice_evidence
    assert manager.voiceprint_exists(ALICE) is True
    assert await manager.async_delete_enrollment(ALICE) == ("deleted", None)
    assert app.deletes == [ALICE]
    assert manager.voiceprint_exists(ALICE) is False
    assert manager.voiceprint_exists(BOB) is True


async def test_person_deletion_failure_is_reported(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.behaviour[ALICE] = "fail"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    manager = entry.runtime_data.voice_evidence
    assert await manager.async_delete_enrollment(ALICE) == ("delete_failed", "storage_error")
    assert manager.voiceprint_exists(ALICE) is True


async def test_acknowledged_deletion_still_reported_is_a_failure(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.behaviour[ALICE] = "lie"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    manager = entry.runtime_data.voice_evidence
    assert await manager.async_delete_enrollment(ALICE) == ("delete_failed", "still_reported")


@pytest.mark.parametrize(
    ("response", "reason"),
    [
        ({"status": 401, "json": {"error": "unauthorized"}}, "credential_rejected"),
        ({"status": 500, "json": {}}, "http_500"),
        ({"json": {"person_id": "someone.else", "outcome": "deleted"}}, "malformed_response"),
        ({"json": {"person_id": ALICE, "outcome": "gone"}}, "malformed_response"),
        ({"text": "not json"}, "malformed_response"),
        ({"exc": TimeoutError()}, "timeout"),
        ({"exc": ConnectionError("refused")}, "connection_failed"),
    ],
)
async def test_contract_d_never_assumes_success(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
    reason: str,
) -> None:
    aioclient_mock.post(DELETE_URL, **response)
    connection = VoiceEvidenceConnection("local-htbw-voice-evidence", 8099, "Q" * 43, None)
    assert await async_request_delete(hass, connection, ALICE) == ("delete_failed", reason)


async def test_contract_d_sends_the_person_in_the_body_with_the_secret(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.post(
        DELETE_URL, json={"person_id": ALICE, "outcome": "deleted", "reason_code": None}
    )
    connection = VoiceEvidenceConnection("local-htbw-voice-evidence", 8099, "Q" * 43, None)
    assert await async_request_delete(hass, connection, ALICE) == ("deleted", None)
    (_, url, data, headers) = aioclient_mock.mock_calls[-1]
    assert data == {"person_id": ALICE}
    assert ALICE not in str(url)
    assert headers["Authorization"] == f"Bearer {'Q' * 43}"


# Household disable: destructive, App-first, verified ---------------------------------------
def _app_owned_evidence(branch: Path) -> list[Path]:
    """Synthetic App-owned biometric files of every kind, in the App's own locations."""
    files = [
        branch / "voiceprints" / "key-a" / "record.json",
        branch / "voiceprints" / "misplaced" / "record.json",
        branch / "voiceprints" / "corrupt" / "record.json",
        branch / "voiceprints" / "orphan" / "embeddings.npy",
        branch / "recordings" / "retained" / "key-a" / "rec-00.pcm",
        branch / "recordings" / "incoming" / "key-b.abc" / "rec-00.pcm",
    ]
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x00synthetic")
    return files


async def test_disable_asks_the_app_to_delete_everything_before_removing_the_folder(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    evidence = _app_owned_evidence(_branch(tmp_path))
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    # One household-scope request, sent while the folder still existed; no Person loop.
    assert app.household_deletes == [True]
    assert app.deletes == []
    assert app.people == []
    assert not any(path.exists() for path in evidence)
    assert not _branch(tmp_path).exists()
    assert (tmp_path / "HTBW").is_dir()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is False
    assert _disable_issue(hass) is None


async def test_disable_works_when_the_app_is_running_but_not_ready(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.available = False  # model/encoder unavailable: deletion needs neither
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    evidence = _app_owned_evidence(_branch(tmp_path))
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not any(path.exists() for path in evidence)
    assert not _branch(tmp_path).exists()


async def test_disable_stops_when_the_app_cannot_delete(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.household = "fail"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    evidence = _app_owned_evidence(_branch(tmp_path))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert all(path.exists() for path in evidence)  # nothing removed by HTBW
    assert _branch(tmp_path).is_dir()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True
    issue = _disable_issue(hass)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.translation_placeholders == {"reason_code": "storage_error"}


async def test_disable_stops_when_the_app_acknowledges_but_still_reports(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.household = "lie"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert _disable_issue(hass).translation_placeholders == {"reason_code": "still_reported"}
    assert _branch(tmp_path).is_dir()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_disable_keeps_the_folder_when_the_app_leaves_files(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    """The App says deleted but files remain: HTBW's file-safe removal refuses."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    app.people.clear()
    app.household = "lie"
    evidence = _app_owned_evidence(_branch(tmp_path))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_evidence_present"}
    assert all(path.exists() for path in evidence)
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


@pytest.mark.parametrize("has_files", [True, False])
async def test_disable_with_an_unreachable_app_fails_and_removes_nothing(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path, has_files: bool
) -> None:
    """An installed App that cannot be reached may still hold evidence (any location)."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    app.reachable = False
    evidence = _app_owned_evidence(_branch(tmp_path)) if has_files else []
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert _disable_issue(hass).translation_placeholders == {"reason_code": "connection_failed"}
    assert all(path.exists() for path in evidence)
    assert _branch(tmp_path).is_dir()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_disable_without_an_installed_app_never_removes_files(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True, provisioned=False))
    evidence = _app_owned_evidence(_branch(tmp_path))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_app_unavailable"}
    assert _disable_issue(hass).translation_placeholders == {"reason_code": "app_not_configured"}
    assert all(path.exists() for path in evidence)
    assert not any(call[0] == "POST" for call in aioclient_mock.mock_calls)


async def test_disable_without_an_installed_app_and_no_files_completes(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True, provisioned=False))
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not _branch(tmp_path).exists()


async def test_disable_never_deletes_files_outside_the_app_locations(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    stray = _branch(tmp_path) / "notes.txt"
    stray.write_text("not App-owned")
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_evidence_present"}
    assert _disable_issue(hass).translation_placeholders == {
        "reason_code": "unexpected_files_remain"
    }
    assert app.household_deletes == [True]
    assert stray.read_text() == "not App-owned"
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_disable_with_storage_unavailable_requests_no_deletion(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    evidence = _app_owned_evidence(_branch(tmp_path))
    hass.config.allowlist_external_dirs = set()
    await entry.runtime_data.external_storage.async_refresh()
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_storage_unavailable"}
    assert app.household_deletes == []
    assert all(path.exists() for path in evidence)
    assert _disable_issue(hass) is not None


async def test_household_deletion_is_repeatable(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    manager = entry.runtime_data.voice_evidence
    assert await manager.async_delete_household() == (True, None)
    assert await manager.async_delete_household() == (True, None)
    assert len(app.household_deletes) == 2


async def test_failed_disable_issue_clears_after_a_later_success(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.household = "fail"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await _confirm_disable(hass, entry)
    assert _disable_issue(hass) is not None
    app.household = "ok"
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _disable_issue(hass) is None


async def test_reenabling_starts_with_an_empty_folder(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    _app_owned_evidence(_branch(tmp_path))
    await _confirm_disable(hass, entry)
    await hass.async_block_till_done()
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert _branch(tmp_path).is_dir()
    assert list(_branch(tmp_path).iterdir()) == []
    assert app.people == []


@pytest.mark.parametrize(
    ("response", "reason"),
    [
        ({"status": 401, "json": {"error": "unauthorized"}}, "credential_rejected"),
        ({"status": 500, "json": {}}, "http_500"),
        ({"json": {"person_id": ALICE, "outcome": "deleted"}}, "malformed_response"),
        ({"json": {"scope": "person", "outcome": "deleted"}}, "malformed_response"),
        ({"json": {"scope": "household", "outcome": "gone"}}, "malformed_response"),
        ({"exc": TimeoutError()}, "timeout"),
        ({"exc": ConnectionError("refused")}, "connection_failed"),
    ],
)
async def test_household_request_never_assumes_success(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
    reason: str,
) -> None:
    aioclient_mock.post(DELETE_URL, **response)
    connection = VoiceEvidenceConnection("local-htbw-voice-evidence", 8099, "Q" * 43, None)
    assert await async_request_delete_household(hass, connection) == ("delete_failed", reason)


async def test_household_request_is_one_exclusive_form(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.post(
        DELETE_URL, json={"scope": "household", "outcome": "deleted", "reason_code": None}
    )
    connection = VoiceEvidenceConnection("local-htbw-voice-evidence", 8099, "Q" * 43, None)
    assert await async_request_delete_household(hass, connection) == ("deleted", None)
    (_, _url, data, headers) = aioclient_mock.mock_calls[-1]
    assert data == {"scope": "household"}
    assert headers["Authorization"] == f"Bearer {'Q' * 43}"


# Retention ON -> OFF: HTBW communicates, the App deletes and verifies ---------------------
async def test_retention_not_applied_by_the_app_is_reported_after_it_persists(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    from unittest.mock import AsyncMock, patch

    from custom_components.htbw.const import VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD

    # The household chose Delete; the App keeps reporting Retain (deletion unverified).
    aioclient_mock.get(URL, json=_status(retention={"applied_retain_enrollment_recordings": True}))
    with patch(
        "custom_components.htbw.voice_evidence.async_mirror_retention_to_app",
        AsyncMock(return_value=True),
    ):
        entry = await _setup(hass, _entry())
        manager = entry.runtime_data.voice_evidence
        issue_id = "voice_evidence_retention_sync_failed"
        assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
        for _ in range(VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD - 1):
            await manager.async_refresh()
        assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None
        aioclient_mock.clear_requests()
        aioclient_mock.get(
            URL, json=_status(retention={"applied_retain_enrollment_recordings": False})
        )
        await manager.async_refresh()
        assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
        assert manager.retention_synchronized is True
