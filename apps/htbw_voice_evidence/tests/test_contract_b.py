"""#163: Contract B (enrollment). Synthetic tones only, never a voice."""

from __future__ import annotations

import base64
from typing import Any

import pytest
from conftest import FakeEncoder, api_get, synthetic_pcm, synthetic_recordings
from test_contract_d import api_post

from htbw_voice_evidence.encoder import EncoderError
from htbw_voice_evidence.storage import StorageError, person_key

PERSON = "person-0001"


def _encoded(recordings: list[bytes]) -> list[str]:
    return [base64.b64encode(pcm).decode() for pcm in recordings]


async def _enroll(runtime, recordings: Any, person_id: Any = PERSON) -> tuple[int, Any]:
    return await api_post(
        runtime,
        "/v1/enrollments",
        {"person_id": person_id, "recordings": recordings},
        runtime.secrets.current(),
    )


@pytest.mark.parametrize("retain", [True, False])
async def test_ten_recordings_create_one_voiceprint(runtime_factory, branch, retain):
    """The household's choice decides whether the recordings are kept (DL-145)."""
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(retain)
    status, body = await _enroll(runtime, _encoded(synthetic_recordings(1)))
    assert status == 200
    assert body == {"person_id": PERSON, "outcome": "created", "reason_code": None}
    assert runtime.store.has_retained(PERSON) is retain
    assert not any((branch / "recordings" / "incoming").iterdir())
    _, report, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert [v["person_id"] for v in report["voiceprints"]] == [PERSON]
    # Never a second one (I1).
    _, body = await _enroll(runtime, _encoded(synthetic_recordings(2)))
    assert body["outcome"] == "enrollment_failed"
    assert body["reason_code"] == "voiceprint_exists"


async def test_the_longest_recordings_fit_in_one_request(runtime_factory):
    runtime = await runtime_factory()
    longest = [synthetic_pcm(i, seconds=20.0) for i in range(10)]
    _, body = await _enroll(runtime, _encoded(longest))
    assert body["outcome"] == "created"


@pytest.mark.parametrize(
    ("recordings", "reason"),
    [
        (_encoded(synthetic_recordings(1, count=9)), "invalid_recording_count"),
        (_encoded(synthetic_recordings(1, count=11)), "invalid_recording_count"),
        (_encoded([*synthetic_recordings(1, count=9), b"odd"]), "unsupported_audio"),
        (_encoded([*synthetic_recordings(1, count=9), b""]), "unsupported_audio"),
    ],
)
async def test_unusable_recordings_create_and_keep_nothing(
    runtime_factory, branch, recordings, reason
):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    status, body = await _enroll(runtime, recordings)
    assert (status, body["outcome"], body["reason_code"]) == (200, "enrollment_failed", reason)
    assert runtime.store.get_voiceprint(PERSON) is None
    assert not (branch / "recordings" / "retained" / person_key(PERSON)).exists()


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (EncoderError("synthetic"), "encoder_failed"),
        (StorageError("synthetic"), "storage_error"),
        (OSError("synthetic"), "storage_error"),
    ],
)
async def test_an_app_fault_is_named(runtime_factory, monkeypatch, error, reason):
    runtime = await runtime_factory()

    def _fail(*_: Any) -> None:
        raise error

    monkeypatch.setattr(runtime.lifecycle, "create_voiceprint", _fail)
    _, body = await _enroll(runtime, _encoded(synthetic_recordings(1)))
    assert (body["outcome"], body["reason_code"]) == ("enrollment_failed", reason)


async def test_an_unavailable_app_enrolls_no_one(runtime_factory):
    runtime = await runtime_factory()
    runtime.voiceprints_validated = False
    _, body = await _enroll(runtime, _encoded(synthetic_recordings(1)))
    assert body["reason_code"] == "app_unavailable"


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"person_id": PERSON},
        {"person_id": PERSON, "recordings": "ten"},
        {"person_id": PERSON, "recordings": [1] * 10},
        {"person_id": PERSON, "recordings": ["not base64!"] * 10},
        {"person_id": "", "recordings": []},
        # Nothing but the Person and the recordings ever crosses this boundary.
        {"person_id": PERSON, "recordings": [], "consent": True},
    ],
)
async def test_a_malformed_request_is_rejected(runtime_factory, body):
    runtime = await runtime_factory()
    status, _ = await api_post(runtime, "/v1/enrollments", body, runtime.secrets.current())
    assert status == 400


async def test_enrollment_needs_the_secret(runtime_factory):
    runtime = await runtime_factory()
    status, _ = await api_post(runtime, "/v1/enrollments", {}, "wrong")
    assert status == 401
    assert FakeEncoder().calls == 0
