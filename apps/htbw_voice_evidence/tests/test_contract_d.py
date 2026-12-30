"""#212: Contract D (delete and enrollment cleanup) and verified retention disposal.

Synthetic data only.
"""

from __future__ import annotations

import asyncio
import shutil
import threading
import time
from typing import Any

import aiohttp
import pytest
from conftest import api_get, provision_branch, synthetic_recordings

from htbw_voice_evidence import const
from htbw_voice_evidence import storage as storage_module
from htbw_voice_evidence.storage import (
    BiometricWritesBlockedError,
    StorageError,
    person_key,
)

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
    shutil.rmtree(branch.parents[1])  # the selected root is gone
    await runtime.refresh_external_storage()
    _, body = await _delete(runtime)
    assert body == {
        "person_id": PERSON,
        "outcome": "delete_failed",
        "reason_code": const.REASON_EXTERNAL_STORAGE_UNAVAILABLE,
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


# Contract D, household scope (Voice Identity disable) -----------------------------------
HOUSEHOLD = {"scope": "household"}


async def _delete_household(runtime) -> tuple[int, Any]:
    return await api_post(runtime, "/v1/enrollments/delete", HOUSEHOLD, runtime.secrets.current())


def _populate(runtime, branch, data_dir) -> dict[str, Any]:
    """Synthetic biometric evidence of every kind, plus non-biometric data to keep."""
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings(2))
    vps = branch / "voiceprints"
    # Orphans: an artifact directory with no record, and kept recordings with no Voiceprint.
    (vps / "orphan-dir").mkdir()
    (vps / "orphan-dir" / "embeddings.npy").write_bytes(b"\x00synthetic")
    (branch / "recordings" / "retained" / "orphan-recordings").mkdir()
    (branch / "recordings" / "retained" / "orphan-recordings" / "rec-00.pcm").write_bytes(b"\x01")
    # Corrupt and unreadable records.
    (vps / "corrupt").mkdir()
    (vps / "corrupt" / "record.json").write_text("{not json", encoding="utf-8")
    (vps / "garbage.bin").write_bytes(b"\xff" * 16)
    # A record filed under another Person's key (a damaged restore).
    shutil.copytree(vps / person_key(PERSON), vps / "misplaced")
    # A staged (handed-off) recording set and a hidden leftover.
    (branch / "recordings" / "incoming" / f"{person_key(PERSON)}.abc").mkdir()
    (branch / "recordings" / "incoming" / f"{person_key(PERSON)}.abc" / "rec-00.pcm").write_bytes(
        b"\x02"
    )
    (vps / ".hidden-leftover").write_bytes(b"\x03")
    # Legacy Phase 2 evidence in App-private storage.
    legacy_vp = data_dir / "voiceprints" / "legacy-person"
    legacy_vp.mkdir(parents=True)
    (legacy_vp / "record.json").write_text("{}", encoding="utf-8")
    legacy_rec = data_dir / "recordings" / "retained" / "legacy-person"
    legacy_rec.mkdir(parents=True)
    (legacy_rec / "rec-00.pcm").write_bytes(b"\x04")
    # Non-biometric data that must survive.
    model = runtime.store.models_dir / "synthetic-model.bin"
    model.write_bytes(b"model")
    unrelated_app = data_dir / "unrelated" / "keep.txt"
    unrelated_app.parent.mkdir()
    unrelated_app.write_text("keep", encoding="utf-8")
    unrelated_share = branch.parents[1] / "household-files" / "keep.txt"
    unrelated_share.parent.mkdir()
    unrelated_share.write_text("keep", encoding="utf-8")
    return {
        "model": model,
        "unrelated_app": unrelated_app,
        "unrelated_share": unrelated_share,
        "secret": runtime.secrets.current(),
        "secret_file": runtime.store.secret_file.read_bytes(),
        "state": runtime.store.read_app_state(),
    }


def _biometric_entries(branch, data_dir) -> list[str]:
    found = []
    for location in (
        branch / "voiceprints",
        branch / "recordings",
        data_dir / "voiceprints",
        data_dir / "recordings",
    ):
        if location.exists():
            found += [str(p) for p in location.rglob("*") if not p.is_dir()]
    return found


async def test_household_delete_removes_all_biometric_evidence(runtime_factory, branch, data_dir):
    runtime = await runtime_factory()
    kept = _populate(runtime, branch, data_dir)
    assert len(_biometric_entries(branch, data_dir)) > 10

    status, body = await _delete_household(runtime)
    assert status == 200
    assert body == {"scope": "household", "outcome": "deleted", "reason_code": None}
    assert _biometric_entries(branch, data_dir) == []
    # Preserved: model cache, App state, authentication secret, unrelated data.
    assert kept["model"].read_bytes() == b"model"
    assert kept["unrelated_app"].read_text(encoding="utf-8") == "keep"
    assert kept["unrelated_share"].read_text(encoding="utf-8") == "keep"
    assert runtime.secrets.current() == kept["secret"]
    assert runtime.store.secret_file.read_bytes() == kept["secret_file"]
    # App state is kept; household deletion only adds its write-block record.
    state = runtime.store.read_app_state()
    assert {k: state[k] for k in kept["state"]} == kept["state"]
    assert state["biometric_writes_blocked"] is True
    # Contract A then reports no Person at all.
    _, status_body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert status_body["voiceprints"] == []


async def test_household_delete_is_repeatable(runtime_factory, branch, data_dir):
    runtime = await runtime_factory()
    _populate(runtime, branch, data_dir)
    for _ in range(3):
        _, body = await _delete_household(runtime)
        assert body["outcome"] == "deleted"
    assert _biometric_entries(branch, data_dir) == []


async def test_household_delete_partial_failure_is_reported(
    runtime_factory, branch, data_dir, monkeypatch
):
    runtime = await runtime_factory()
    _populate(runtime, branch, data_dir)
    real_remove = storage_module.remove_path

    def flaky(path):
        if path.name == "corrupt":
            raise PermissionError("synthetic failure")
        return real_remove(path)

    monkeypatch.setattr(storage_module, "remove_path", flaky)
    _, body = await _delete_household(runtime)
    assert body == {
        "scope": "household",
        "outcome": "delete_failed",
        "reason_code": "storage_error",
    }
    # Every other entry was still attempted; the failing one is preserved, not hidden.
    assert (branch / "voiceprints" / "corrupt" / "record.json").exists()
    assert not (branch / "voiceprints" / person_key(OTHER)).exists()
    # Retrying once the cause is gone completes.
    monkeypatch.undo()
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"


async def test_household_delete_never_reports_deleted_while_evidence_remains(
    runtime_factory, branch, data_dir, monkeypatch
):
    runtime = await runtime_factory()
    _populate(runtime, branch, data_dir)
    monkeypatch.setattr(runtime.store, "remove_all_biometric", lambda: 0)
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "delete_failed"
    assert body["reason_code"] == "delete_incomplete"


async def test_household_delete_refuses_a_symlinked_location(runtime_factory, branch, tmp_path):
    runtime = await runtime_factory()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "precious.txt").write_text("not App-owned", encoding="utf-8")
    shutil.rmtree(branch / "recordings")
    try:
        (branch / "recordings").symlink_to(elsewhere, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "delete_failed"
    assert body["reason_code"] == "biometric_location_unsafe"
    assert (elsewhere / "precious.txt").exists()


async def test_household_delete_without_storage_fails(runtime_factory, branch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    shutil.rmtree(branch.parents[1])  # the selected root is gone
    await runtime.refresh_external_storage()
    _, body = await _delete_household(runtime)
    assert body == {
        "scope": "household",
        "outcome": "delete_failed",
        "reason_code": const.REASON_EXTERNAL_STORAGE_UNAVAILABLE,
    }


async def test_household_delete_with_unavailable_app_storage_fails(runtime_factory):
    runtime = await runtime_factory()
    runtime.storage_ok = False
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "delete_failed"
    assert body["reason_code"] == const.REASON_STORAGE_UNAVAILABLE


async def test_household_delete_works_without_a_ready_model(runtime_factory, branch, data_dir):
    runtime = await runtime_factory()
    _populate(runtime, branch, data_dir)
    runtime._encoder = None
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"


@pytest.mark.parametrize(
    "body",
    [
        {"scope": "household", "person_id": PERSON},
        {"scope": "person"},
        {"scope": "HOUSEHOLD"},
        {"scope": None},
    ],
)
async def test_household_delete_rejects_mixed_or_unknown_scope(runtime_factory, body):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    status, _ = await api_post(runtime, "/v1/enrollments/delete", body, runtime.secrets.current())
    assert status == 400
    assert runtime.store.get_voiceprint(PERSON) is not None


async def test_household_delete_requires_the_bearer_secret(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    status, _ = await api_post(runtime, "/v1/enrollments/delete", HOUSEHOLD, None)
    assert status == 401
    assert runtime.store.get_voiceprint(PERSON) is not None


async def test_person_delete_stays_person_scoped_with_unattributable_evidence(
    runtime_factory, branch, data_dir
):
    runtime = await runtime_factory()
    _populate(runtime, branch, data_dir)
    _, body = await _delete(runtime)
    assert body["outcome"] == "deleted"
    # Person scope never widens: other and unattributable evidence is untouched.
    assert runtime.store.get_voiceprint(OTHER) is not None
    assert (branch / "voiceprints" / "corrupt").exists()
    assert (branch / "voiceprints" / "misplaced").exists()
    assert (data_dir / "voiceprints" / "legacy-person").exists()


async def test_no_enrollment_after_household_delete_until_reenabled(runtime_factory, branch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"
    with pytest.raises(BiometricWritesBlockedError):
        runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings())
    assert _biometric_entries(branch, branch) == []

    # HTBW removes the empty folder; the App detaches. Re-enabling provisions a new, empty
    # folder: the App attaches it, reports nothing, and accepts enrollment again.
    shutil.rmtree(branch)
    await runtime.refresh_external_storage()
    assert runtime.store.biometric_root is None
    new_branch = provision_branch(branch.parents[2])
    await runtime.refresh_external_storage()
    assert runtime.store.biometric_root == new_branch
    _, status_body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert status_body["voiceprints"] == []
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings())
    assert runtime.store.get_voiceprint(OTHER) is not None
    assert runtime.store.get_voiceprint(PERSON) is None


async def test_branch_replaced_between_two_checks_accepts_enrollment(runtime_factory, branch):
    """Turned off and on again before the App looked: the new folder is still recognized."""
    runtime = await runtime_factory()
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"
    shutil.rmtree(branch)
    provision_branch(branch.parents[2])  # The App never saw the folder missing.
    await runtime.refresh_external_storage()
    await runtime.refresh_external_storage()
    assert runtime.store.biometric_root == branch
    assert runtime.lifecycle.biometric_writes_blocked is False
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings())
    assert runtime.store.get_voiceprint(OTHER) is not None


async def test_enrollment_racing_household_delete_cannot_write(runtime_factory, monkeypatch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    real = runtime.store.remove_all_biometric
    started = threading.Event()

    def slow_remove() -> int:
        started.set()
        time.sleep(0.3)
        return real()

    monkeypatch.setattr(runtime.store, "remove_all_biometric", slow_remove)

    def enroll() -> str:
        started.wait(5)
        try:
            runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings(3))
        except BiometricWritesBlockedError:
            return "blocked"
        return "written"

    enroll_task = asyncio.create_task(asyncio.to_thread(enroll))
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"
    assert await enroll_task == "blocked"
    assert runtime.store.get_voiceprint(OTHER) is None
    assert not runtime.store.biometric_evidence_remains()


async def test_write_block_survives_restart_and_reconnect_of_the_same_branch(
    runtime_factory, branch
):
    runtime = await runtime_factory()
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "deleted"
    # A transient loss of the same branch (not its removal) keeps the block.
    runtime.store.set_biometric_root(None)
    runtime._detach_external_storage(const.REASON_EXTERNAL_STORAGE_UNAVAILABLE)
    await runtime.refresh_external_storage()
    assert runtime.store.biometric_root == branch
    with pytest.raises(BiometricWritesBlockedError):
        runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings())
    # An App restart with the folder still present keeps it too.
    await runtime.stop()
    restarted = await runtime_factory()
    assert restarted.store.biometric_root == branch
    assert restarted.lifecycle.biometric_writes_blocked is True
    with pytest.raises(BiometricWritesBlockedError):
        restarted.lifecycle.create_voiceprint(OTHER, synthetic_recordings())


async def test_blocked_enrollment_says_why(runtime_factory):
    """The household is told voice data was deleted, not that its storage is at fault."""
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    await _delete_household(runtime)
    recordings = synthetic_recordings()
    saved = runtime.save_recording(PERSON, 0, recordings[0])
    assert (saved["outcome"], saved["reason_code"]) == ("enrollment_failed", "voice_data_deleted")
    created = runtime.create_enrollment(PERSON, recordings)
    assert created["reason_code"] == "voice_data_deleted"


async def test_deletion_mark_never_stops_core_removing_the_branch(runtime_factory, branch):
    """Core removes a branch only while it holds no file; the mark is a folder."""
    runtime = await runtime_factory()
    await _delete_household(runtime)
    assert runtime.store.marked_deleted()
    assert not [p for p in branch.rglob("*") if not p.is_dir()]


async def test_failed_household_delete_keeps_writes_blocked(runtime_factory, monkeypatch):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    monkeypatch.setattr(runtime.store, "remove_all_biometric", lambda: 0)
    _, body = await _delete_household(runtime)
    assert body["outcome"] == "delete_failed"
    with pytest.raises(BiometricWritesBlockedError):
        runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings())
