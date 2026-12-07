"""#212: Contract D coordination and the destructive household Voice Identity disable.

The App is simulated by a stateful fake over the mocked HTTP client. The Integration
never touches a biometric file: every deletion below is the fake App's.
Synthetic data only.
"""

from __future__ import annotations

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
from custom_components.htbw.voice_evidence import async_request_delete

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
    """Contract A status plus Contract D deletion over synthetic enrollment state."""

    people: list[str] = field(default_factory=list)
    available: bool = True
    # person_id -> behaviour: "fail" answers delete_failed; "lie" answers deleted but keeps it.
    behaviour: dict[str, str] = field(default_factory=dict)
    deletes: list[str] = field(default_factory=list)
    status_code: int = 200

    async def status(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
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
        person_id = data["person_id"]
        self.deletes.append(person_id)
        if self.status_code != 200:
            return AiohttpClientMockResponse(method, url, status=self.status_code, json={})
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


@pytest.fixture
def app(aioclient_mock: AiohttpClientMocker) -> FakeApp:
    fake = FakeApp(people=[ALICE, BOB])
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
    from custom_components.htbw.voice_evidence import VoiceEvidenceConnection

    aioclient_mock.post(DELETE_URL, **response)
    connection = VoiceEvidenceConnection("local-htbw-voice-evidence", 8099, "Q" * 43, None)
    assert await async_request_delete(hass, connection, ALICE) == ("delete_failed", reason)


async def test_contract_d_sends_the_person_in_the_body_with_the_secret(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    from custom_components.htbw.voice_evidence import VoiceEvidenceConnection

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
async def test_disable_deletes_through_the_app_before_removing_the_folder(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    (_branch(tmp_path) / "voiceprints").mkdir()
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert sorted(app.deletes) == [ALICE, BOB]
    assert app.people == []
    assert not _branch(tmp_path).exists()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is False
    assert _disable_issue(hass) is None


async def test_disable_stops_when_the_app_cannot_delete(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.behaviour[BOB] = "fail"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert _branch(tmp_path).is_dir()  # folder kept: deletion did not complete
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True
    issue = _disable_issue(hass)
    assert issue is not None
    assert issue.translation_placeholders == {"reason_code": "storage_error"}


async def test_disable_stops_when_the_app_acknowledges_but_still_reports(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.behaviour[ALICE] = "lie"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_delete_failed"}
    assert _branch(tmp_path).is_dir()
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_disable_with_an_unavailable_app_never_removes_files(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.available = False
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    artifact = _branch(tmp_path) / "voiceprints" / "synthetic-key" / "record.json"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("{}")
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_app_unavailable"}
    assert artifact.read_text() == "{}"
    assert app.deletes == []
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True
    assert _disable_issue(hass) is not None


async def test_disable_with_an_unavailable_app_and_no_files_completes(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.available = False
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not _branch(tmp_path).exists()


async def test_disable_keeps_the_folder_when_unattributed_files_remain(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    leftover = _branch(tmp_path) / "voiceprints" / "misplaced" / "record.json"
    leftover.parent.mkdir(parents=True)
    leftover.write_text("{}")
    result = await _confirm_disable(hass, entry)
    assert result["errors"] == {"base": "voice_identity_evidence_present"}
    assert sorted(app.deletes) == [ALICE, BOB]
    assert leftover.read_text() == "{}"
    assert entry.options[CONF_VOICE_IDENTITY_ENABLED] is True


async def test_failed_disable_issue_clears_after_a_later_success(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    app.behaviour[ALICE] = "fail"
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await _confirm_disable(hass, entry)
    assert _disable_issue(hass) is not None
    app.behaviour.clear()
    result = await _confirm_disable(hass, entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _disable_issue(hass) is None


async def test_reenabling_starts_with_an_empty_folder(
    hass: HomeAssistant, app: FakeApp, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    entry = await _setup(hass, _entry(tmp_path, enabled=True))
    await _confirm_disable(hass, entry)
    await hass.async_block_till_done()
    result = await _options(hass, entry, **{CONF_VOICE_IDENTITY_ENABLED: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert _branch(tmp_path).is_dir()
    assert list(_branch(tmp_path).iterdir()) == []
    assert app.people == []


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
