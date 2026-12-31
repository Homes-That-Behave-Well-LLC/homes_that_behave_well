"""#164: Contract C (comparison). Synthetic tones only, never a voice."""

from __future__ import annotations

import base64
import logging
from dataclasses import replace
from typing import Any

import numpy as np
import pytest
from conftest import FakeEncoder, api_get, synthetic_pcm, synthetic_recordings
from test_contract_d import api_post

from htbw_voice_evidence.comparison import compare, similarity
from htbw_voice_evidence.encoder import EncoderError, EncoderInputError
from htbw_voice_evidence.match_levels import MatchLevel
from htbw_voice_evidence.storage import StorageError, VoiceprintState

FIRST, SECOND = "person-0001", "person-0002"
AT = "2026-12-29T12:00:00+00:00"


class SyntheticMapper:
    """Made-up steps for these tests only; not a calibration."""

    calibrated = True

    def map(self, value: float, *, language: str | None, seconds: float) -> MatchLevel:
        return MatchLevel.VERY_HIGH if value > 0.99 else MatchLevel.LOW


def _body(pcm: bytes, **changes: Any) -> dict[str, Any]:
    sample = base64.b64encode(pcm).decode()
    return {"request_id": "request-1", "observed_at": AT, "voice_sample": sample, **changes}


async def _compare(runtime: Any, pcm: bytes, **changes: Any) -> tuple[int, Any]:
    return await api_post(
        runtime, "/v1/comparisons", _body(pcm, **changes), runtime.secrets.current()
    )


@pytest.fixture
async def enrolled(runtime_factory):
    """Two enrolled people and synthetic steps in place of a calibration."""
    runtime = await runtime_factory()
    runtime._mapper_factory = lambda _id: SyntheticMapper()
    runtime.lifecycle.create_voiceprint(FIRST, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(SECOND, synthetic_recordings(2))
    return runtime


def test_similarity_is_direction_only() -> None:
    voiceprint = np.array([[1.0, 0.0], [0.0, 5.0]])
    assert similarity(np.array([3.0, 3.0]), voiceprint) == pytest.approx(1.0)
    assert similarity(np.array([-1.0, -1.0]), voiceprint) == pytest.approx(-1.0)
    assert similarity(np.array([1.0, -1.0]), voiceprint) == pytest.approx(0.0)


@pytest.mark.parametrize(
    ("sample", "voiceprint"),
    [
        (np.zeros(2), np.ones((1, 2))),
        (np.ones(2), np.zeros((1, 2))),
        (np.ones(2), np.array([[1.0, 0.0], [-1.0, 0.0]])),
        (np.ones(3), np.ones((1, 2))),
        (np.ones(2), np.ones(2)),
    ],
)
def test_what_cannot_be_compared_fails(sample, voiceprint) -> None:
    with pytest.raises(EncoderError):
        similarity(sample, voiceprint)


def test_every_very_high_match_is_returned() -> None:
    same = np.ones((10, 4))
    levels = compare(
        np.ones(4),
        {FIRST: same, SECOND: same},
        SyntheticMapper(),
        language="en",
        seconds=2.0,
    )
    assert levels == {FIRST: MatchLevel.VERY_HIGH, SECOND: MatchLevel.VERY_HIGH}


async def test_every_current_voiceprint_gets_a_level_and_nothing_else(enrolled, caplog):
    caplog.set_level(logging.DEBUG)
    status, body = await _compare(enrolled, synthetic_pcm(5))
    assert status == 200
    assert set(body) == {"request_id", "compatibility_id", "results"}
    assert body["request_id"] == "request-1"
    assert body["compatibility_id"] == enrolled.encoder.identity.compatibility_id
    (result,) = body["results"]
    assert set(result) == {"matches"}
    assert [match["person_id"] for match in result["matches"]] == [FIRST, SECOND]
    levels = {level.value for level in MatchLevel}
    assert all(set(m) == {"person_id", "match_level"} for m in result["matches"])
    assert all(match["match_level"] in levels for match in result["matches"])
    assert FIRST not in caplog.text and "request-1" not in caplog.text


async def test_a_comparison_leaves_nothing_behind(enrolled, branch):
    before = sorted(branch.rglob("*"))
    await _compare(enrolled, synthetic_pcm(5))
    assert sorted(branch.rglob("*")) == before


async def test_nothing_is_rated_without_a_calibration(runtime_factory, enrolled):
    """An encoder nobody measured: no level is guessed, and nothing is offered (DL-268)."""
    _, report, _ = await api_get(enrolled, "/v1/status", enrolled.secrets.current())
    assert "comparison" in report["optional_capabilities"]
    shipped = await runtime_factory()
    _, body = await _compare(shipped, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "uncalibrated")
    assert "results" not in body
    _, report, _ = await api_get(shipped, "/v1/status", shipped.secrets.current())
    assert "comparison" not in report["optional_capabilities"]


async def test_no_one_enrolled_is_named(runtime_factory):
    runtime = await runtime_factory()
    _, body = await _compare(runtime, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "no_current_voiceprint")


async def test_an_incompatible_voiceprint_is_never_compared(enrolled, monkeypatch):
    records = enrolled.store.list_voiceprints()
    old = [replace(r, state=VoiceprintState.INCOMPATIBLE) for r in records]
    monkeypatch.setattr(enrolled.store, "list_voiceprints", lambda: [records[0], old[1]])
    _, body = await _compare(enrolled, synthetic_pcm(5))
    assert [match["person_id"] for match in body["results"][0]["matches"]] == [FIRST]
    monkeypatch.setattr(enrolled.store, "list_voiceprints", lambda: old)
    _, body = await _compare(enrolled, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == ("incompatible", "voiceprints_incompatible")


async def test_an_unavailable_app_compares_nothing(enrolled):
    enrolled.voiceprints_validated = False
    _, body = await _compare(enrolled, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "starting")


@pytest.mark.parametrize(
    ("error", "outcome", "reason"),
    [
        (EncoderInputError("synthetic"), "no_usable_observation", "unsupported_audio"),
        (EncoderError("synthetic"), "comparison_failed", "encoder_failed"),
    ],
)
async def test_a_sample_the_encoder_cannot_use(enrolled, monkeypatch, error, outcome, reason):
    def _fail(*_: Any) -> None:
        raise error

    monkeypatch.setattr(FakeEncoder, "embed", _fail)
    _, body = await _compare(enrolled, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == (outcome, reason)


async def test_silence_is_not_a_voice(enrolled):
    _, body = await _compare(enrolled, bytes(32000))
    assert body["outcome"] == "no_usable_observation"


@pytest.mark.parametrize("error", [StorageError("synthetic"), OSError("synthetic")])
async def test_one_unreadable_voiceprint_fails_the_whole_answer(enrolled, monkeypatch, error):
    """A partial set would hide a competing match."""
    load = enrolled.store.load_embeddings

    def _load(record: Any) -> Any:
        if record.person_id == SECOND:
            raise error
        return load(record)

    monkeypatch.setattr(enrolled.store, "load_embeddings", _load)
    _, body = await _compare(enrolled, synthetic_pcm(5))
    assert (body["outcome"], body["reason_code"]) == ("comparison_failed", "storage_error")
    assert "results" not in body


@pytest.mark.parametrize(
    "changes",
    [
        {"request_id": ""},
        {"request_id": 1},
        {"request_id": "x" * 129},
        {"observed_at": "2026-12-29T12:00:00"},
        {"observed_at": "today"},
        {"observed_at": None},
        {"voice_sample": "not base64!"},
        {"voice_sample": None},
        {"room": "synthetic"},
    ],
)
async def test_a_malformed_request_is_refused(enrolled, changes):
    status, body = await _compare(enrolled, synthetic_pcm(5), **changes)
    assert (status, body) == (400, {"error": "invalid_request"})


async def test_a_comparison_needs_the_secret(enrolled):
    status, _ = await api_post(enrolled, "/v1/comparisons", _body(synthetic_pcm(5)), "wrong")
    assert status == 401


async def test_a_body_that_is_not_json_is_refused(enrolled):
    status, _ = await api_post(enrolled, "/v1/comparisons", [], enrolled.secrets.current())
    assert status == 400
