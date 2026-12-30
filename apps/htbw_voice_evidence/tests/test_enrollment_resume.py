"""#163, DL-264: an enrollment finished later. Synthetic tones only, never a voice."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import api_get, synthetic_recordings
from test_contract_d import api_post

from htbw_voice_evidence import storage
from htbw_voice_evidence.encoder import EncoderError
from htbw_voice_evidence.storage import StorageError, person_key

PERSON = "person-0001"
OTHER = "person-0002"
TEN = synthetic_recordings(1)


async def _save(runtime, index: Any, pcm: bytes, person_id: str = PERSON) -> dict[str, Any]:
    status, body = await api_post(
        runtime,
        "/v1/enrollments/recordings",
        {"person_id": person_id, "index": index, "recording": base64.b64encode(pcm).decode()},
        runtime.secrets.current(),
    )
    assert status == 200, body
    return body


async def _finish(runtime, person_id: str = PERSON) -> dict[str, Any]:
    body = {"person_id": person_id, "saved": True}
    _, answer = await api_post(runtime, "/v1/enrollments", body, runtime.secrets.current())
    return answer


async def _report(runtime) -> dict[str, Any]:
    _, report, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    return report


@pytest.fixture
async def runtime(runtime_factory):
    made = await runtime_factory()
    made.lifecycle.apply_retention(True)
    return made


def _draft_dir(branch, person_id: str = PERSON):
    return branch / "recordings" / "drafts" / person_key(person_id)


async def test_phrases_are_saved_one_at_a_time_and_survive_a_restart(runtime, branch):
    for index in range(4):
        body = await _save(runtime, index, TEN[index])
        assert body == {
            "person_id": PERSON,
            "outcome": "saved",
            "reason_code": None,
            "saved_recordings": index + 1,
        }
    runtime.store.sweep()  # what a restart does
    report = await _report(runtime)
    assert "enrollment_resume" in report["optional_capabilities"]
    assert report["voiceprints"] == []
    (unfinished,) = report["unfinished_enrollments"]
    assert (unfinished["person_id"], unfinished["saved_recordings"]) == (PERSON, 4)
    left = datetime.fromisoformat(unfinished["expires_at"]) - datetime.now(UTC)
    assert timedelta(days=29, hours=23) < left <= timedelta(days=30)

    # Too few is refused and loses nothing; the rest finishes it.
    assert (await _finish(runtime))["reason_code"] == "invalid_recording_count"
    for index in range(4, 10):
        await _save(runtime, index, TEN[index])
    assert (await _finish(runtime))["outcome"] == "created"
    assert runtime.store.load_retained(PERSON) == TEN
    assert not _draft_dir(branch).exists()
    assert (await _report(runtime))["unfinished_enrollments"] == []
    assert (await _save(runtime, 0, TEN[0]))["reason_code"] == "voiceprint_exists"


async def test_a_phrase_sent_again_replaces_it_and_none_is_skipped(runtime, branch):
    await _save(runtime, 0, TEN[0])
    assert (await _save(runtime, 0, TEN[5]))["saved_recordings"] == 1
    assert runtime.store.load_draft(PERSON) == [TEN[5]]
    assert len(list(_draft_dir(branch).iterdir())) == 2, "the replaced recording is gone"
    for index in (2, 10, -1):
        assert (await _save(runtime, index, TEN[0]))["reason_code"] == "invalid_recording_count"
    for pcm in (b"", b"odd"):
        assert (await _save(runtime, 1, pcm))["reason_code"] == "unsupported_audio"
    assert runtime.store.load_draft(PERSON) == [TEN[5]]


@pytest.mark.parametrize("retain", [False, None])
async def test_nothing_is_saved_unless_the_household_keeps_recordings(
    runtime_factory, branch, retain
):
    runtime = await runtime_factory()
    if retain is not None:
        runtime.lifecycle.apply_retention(retain)
    assert (await _save(runtime, 0, TEN[0]))["reason_code"] == "recordings_not_kept"
    assert not any((branch / "recordings" / "drafts").iterdir())


async def test_choosing_not_to_keep_recordings_deletes_an_unfinished_enrollment(runtime, branch):
    await _save(runtime, 0, TEN[0])
    assert runtime.store.holds_any_recordings()
    runtime.lifecycle.apply_retention(False)
    assert not _draft_dir(branch).exists()
    assert not runtime.store.holds_any_recordings()


async def test_deleting_a_person_or_the_household_deletes_what_was_saved(runtime, branch):
    for person in (PERSON, OTHER):
        await _save(runtime, 0, TEN[0], person)
    assert runtime.store.holds_enrollment_state(PERSON)
    assert runtime.delete_enrollment(PERSON)["outcome"] == "deleted"
    assert not _draft_dir(branch).exists() and _draft_dir(branch, OTHER).exists()
    assert runtime.delete_household()["outcome"] == "deleted"
    assert not _draft_dir(branch, OTHER).exists()
    assert (await _save(runtime, 0, TEN[0]))["reason_code"] == "voice_data_deleted"


async def test_it_is_deleted_thirty_days_after_the_first_phrase(runtime, branch, monkeypatch):
    await _save(runtime, 0, TEN[0])
    started = datetime.now(UTC)

    class Later(datetime):
        day = 29

        @classmethod
        def now(cls, tz=None):
            return started + timedelta(days=cls.day)

    monkeypatch.setattr(storage, "datetime", Later)
    # Saving another phrase never extends the time.
    assert (await _save(runtime, 1, TEN[1]))["saved_recordings"] == 2
    await runtime.expire_drafts()
    assert _draft_dir(branch).exists()
    Later.day = 31
    assert (await _report(runtime))["unfinished_enrollments"] == []
    assert (await _finish(runtime))["reason_code"] == "invalid_recording_count"
    await runtime.expire_drafts()
    assert not _draft_dir(branch).exists()
    # Starting again after that starts from the first phrase, with a new limit.
    assert (await _save(runtime, 1, TEN[1]))["reason_code"] == "invalid_recording_count"
    assert (await _save(runtime, 0, TEN[0]))["saved_recordings"] == 1


async def test_a_fault_keeps_the_phrases_and_unusable_ones_are_removed(
    runtime, branch, monkeypatch
):
    for index in range(10):
        await _save(runtime, index, TEN[index])
    with monkeypatch.context() as patched:

        def _fail(*_: Any) -> None:
            raise EncoderError("synthetic")

        patched.setattr(runtime.lifecycle, "_embed_all", _fail)
        assert (await _finish(runtime))["reason_code"] == "encoder_failed"
    assert len(runtime.store.load_draft(PERSON)) == 10
    next(iter(_draft_dir(branch).glob("*.pcm"))).write_bytes(b"damaged")
    assert (await _finish(runtime))["reason_code"] == "unsupported_audio"
    assert not _draft_dir(branch).exists()


async def test_a_saved_copy_that_cannot_be_removed_never_hides_the_voiceprint(runtime, monkeypatch):
    for index in range(10):
        await _save(runtime, index, TEN[index])

    def _fail(*_: Any) -> None:
        raise OSError("synthetic")

    monkeypatch.setattr(runtime.store, "remove_draft", _fail)
    assert (await _finish(runtime))["outcome"] == "created"


async def test_what_cannot_be_understood_is_removed(runtime, branch):
    drafts = branch / "recordings" / "drafts"
    (drafts / "stray").mkdir()
    await _save(runtime, 0, TEN[0])
    _draft_dir(branch).rename(drafts / person_key(OTHER))
    assert (await _report(runtime))["unfinished_enrollments"] == []
    await runtime.expire_drafts()
    assert not any(drafts.iterdir())


async def test_faults_and_an_unavailable_app_are_named(runtime, monkeypatch):
    def _fail(*_: Any) -> None:
        raise StorageError("synthetic")

    monkeypatch.setattr(runtime.store, "save_draft_recording", _fail)
    assert (await _save(runtime, 0, TEN[0]))["reason_code"] == "storage_error"
    with monkeypatch.context() as patched:
        patched.setattr(runtime.store, "remove_expired_drafts", _fail)
        await runtime.expire_drafts()
    runtime.voiceprints_validated = False
    assert (await _save(runtime, 0, TEN[0]))["reason_code"] == "app_unavailable"
    assert (await _report(runtime))["unfinished_enrollments"] == []
    runtime.store.set_biometric_root(None)
    await runtime.expire_drafts()
    assert runtime.store.list_drafts() == []
    assert runtime.store.remove_expired_drafts() == runtime.store.remove_all_drafts() == 0


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"person_id": PERSON, "index": 0},
        {"person_id": "", "index": 0, "recording": ""},
        {"person_id": PERSON, "index": True, "recording": ""},
        {"person_id": PERSON, "index": "0", "recording": ""},
        {"person_id": PERSON, "index": 0, "recording": "not base64!"},
        {"person_id": PERSON, "index": 0, "recording": "", "consent": True},
    ],
)
async def test_a_malformed_request_is_rejected(runtime, body):
    path = "/v1/enrollments/recordings"
    status, _ = await api_post(runtime, path, body, runtime.secrets.current())
    assert status == 400
    unsaid = {"person_id": PERSON, "saved": False}
    status, _ = await api_post(runtime, "/v1/enrollments", unsaid, runtime.secrets.current())
    assert status == 400


async def test_saving_needs_the_secret(runtime):
    assert (await api_post(runtime, "/v1/enrollments/recordings", {}, "wrong"))[0] == 401
