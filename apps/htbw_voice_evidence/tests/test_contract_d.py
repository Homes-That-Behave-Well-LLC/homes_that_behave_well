"""#212: Contract D (delete and enrollment cleanup) and verified retention disposal.

Synthetic data only.
"""

from __future__ import annotations

import shutil
from typing import Any

import aiohttp
import pytest
from conftest import api_get, synthetic_recordings

from htbw_voice_evidence import const
from htbw_voice_evidence.storage import StorageError, person_key

PERSON = "person-0001"
OTHER = "person-0002"


async def api_post(runtime, path: str, body: Any, token: str | None) -> tuple[int, Any]:
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    async with (
        aiohttp.ClientSession() as session,
        session.post(
            f"http://127.0.0.1:{runtime.bound_port}{path}", json=body, headers=headers
        ) as resp,
    ):
        return resp.status, await resp.json(content_type=None)


async def _delete(runtime, person_id: Any = PERSON) -> tuple[int, Any]:
    return await api_post(
        runtime, "/v1/enrollments/delete", {"person_id": person_id}, runtime.secrets.current()
    )


async def test_delete_removes_voiceprint_and_retained_recordings(runtime_factory, branch):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings(2))

    status, body = await _delete(runtime)
    assert status == 200
    assert body == {"person_id": PERSON, "outcome": "deleted", "reason_code": None}
    key = person_key(PERSON)
    assert not (branch / "voiceprints" / key).exists()
    assert not (branch / "recordings" / "retained" / key).exists()
    # Person-scoped: another Person's enrollment is untouched.
    assert runtime.store.get_voiceprint(OTHER) is not None
    assert runtime.store.has_retained(OTHER)
    _, status_body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert [v["person_id"] for v in status_body["voiceprints"]] == [OTHER]


async def test_delete_of_an_absent_enrollment_succeeds(runtime_factory):
    runtime = await runtime_factory()
    status, body = await _delete(runtime)
    assert status == 200
    assert body["outcome"] == "deleted"
    status, body = await _delete(runtime)
    assert body["outcome"] == "deleted"


async def test_delete_works_without_a_ready_model(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    runtime._encoder = None  # model/encoder unavailable: deletion needs neither
    _, body = await _delete(runtime)
    assert body["outcome"] == "deleted"
    assert runtime.store.get_voiceprint(PERSON) is None


async def test_delete_requires_the_bearer_secret(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    status, _ = await api_post(runtime, "/v1/enrollments/delete", {"person_id": PERSON}, None)
    assert status == 401
    status, _ = await api_post(runtime, "/v1/enrollments/delete", {"person_id": PERSON}, "wrong")
    assert status == 401
    assert runtime.store.get_voiceprint(PERSON) is not None


@pytest.mark.parametrize("body", [{}, {"person_id": ""}, {"person_id": 7}, [], "text"])
async def test_delete_rejects_an_invalid_request(runtime_factory, body):
    runtime = await runtime_factory()
    status, response = await api_post(
        runtime, "/v1/enrollments/delete", body, runtime.secrets.current()
    )
    assert status == 400
    assert "outcome" not in response


async def test_delete_without_storage_fails_and_says_why(runtime_factory, branch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    shutil.rmtree(branch.parents[1])
    await runtime.refresh_external_storage()
    _, body = await _delete(runtime)
    assert body == {
        "person_id": PERSON,
        "outcome": "delete_failed",
        "reason_code": const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED,
    }


async def test_delete_storage_error_is_reported_not_hidden(runtime_factory, monkeypatch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())

    def broken(_person_id: str) -> bool:
        raise OSError("disk gone")

    monkeypatch.setattr(runtime.store, "remove_voiceprint", broken)
    _, body = await _delete(runtime)
    assert body["outcome"] == "delete_failed"
    assert body["reason_code"] == "storage_error"


async def test_delete_that_leaves_evidence_is_never_reported_as_deleted(
    runtime_factory, monkeypatch
):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    monkeypatch.setattr(runtime.store, "remove_retained", lambda _pid: False)
    _, body = await _delete(runtime)
    assert body["outcome"] == "delete_failed"
    assert body["reason_code"] == "delete_incomplete"
    assert runtime.store.has_retained(PERSON)


# Verified retention disposal (retention-only change, not Contract D) --------------------
async def test_retention_off_deletes_recordings_and_keeps_voiceprints(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings(2))
    await runtime.reconcile_options({"retain_enrollment_recordings": False})
    assert not runtime.store.holds_any_recordings()
    assert runtime.store.get_voiceprint(PERSON) is not None
    assert runtime.store.get_voiceprint(OTHER) is not None
    assert runtime.status_payload()["retention"] == {"applied_retain_enrollment_recordings": False}


async def test_retention_off_that_cannot_delete_is_not_reported_applied(
    runtime_factory, monkeypatch
):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    monkeypatch.setattr(runtime.store, "remove_all_retained", lambda: 0)
    with pytest.raises(StorageError):
        runtime.lifecycle.apply_retention(False)
    assert runtime.lifecycle.applied_retention is True
    assert runtime.status_payload()["retention"] == {"applied_retain_enrollment_recordings": True}
    assert runtime.store.has_retained(PERSON)


async def test_failed_retention_apply_does_not_stop_reconciliation(runtime_factory, monkeypatch):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    monkeypatch.setattr(runtime.store, "remove_all_retained", lambda: 0)
    assert await runtime.reconcile_options({"retain_enrollment_recordings": False}) is False
    assert runtime.lifecycle.applied_retention is True
    monkeypatch.undo()
    assert await runtime.reconcile_options({"retain_enrollment_recordings": False}) is True
    assert runtime.lifecycle.applied_retention is False
    assert not runtime.store.holds_any_recordings()
