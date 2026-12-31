"""#164, DL-270: the household accuracy test. Synthetic tones only, never a voice.

Verifies BW-REQ-2491: only results are kept, never the sound.
"""

from __future__ import annotations

import base64
import json
import logging
from typing import Any

import numpy as np
import pytest
from conftest import FakeEncoder, api_get, synthetic_pcm, synthetic_recordings
from test_contract_d import api_post

from htbw_voice_evidence import accuracy
from htbw_voice_evidence.accuracy import Trial
from htbw_voice_evidence.encoder import EncoderError, EncoderInputError
from htbw_voice_evidence.storage import ACCURACY_FILE, StorageError

FIRST, SECOND = "person-0001", "person-0002"


def _body(**changes: Any) -> dict[str, Any]:
    return {
        "person_id": FIRST,
        "command": 0,
        "distance": "near",
        "length": "short",
        "voice_sample": base64.b64encode(synthetic_pcm(5)).decode(),
        **changes,
    }


async def _send(runtime: Any, **changes: Any) -> tuple[int, Any]:
    secret = runtime.secrets.current()
    return await api_post(runtime, "/v1/accuracy/samples", _body(**changes), secret)


async def _results(runtime: Any) -> Any:
    _, body, _ = await api_get(runtime, "/v1/accuracy", runtime.secrets.current())
    return body


def _names(read: list[dict[str, Any]]) -> list[tuple[int, str]]:
    return [(r["command"], r["distance"]) for r in read]


@pytest.fixture
async def enrolled(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(FIRST, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(SECOND, synthetic_recordings(2))
    return runtime


def _trial(command: int = 0, own: float = 0.5, others: tuple[float, ...] = (0.1,), **kw: Any):
    distance, length = kw.get("distance", "near"), kw.get("length", "short")
    return Trial(command, distance, length, 1.0, own, others, kw.get("vector", (1.0, 0.0)))


def test_right_means_closer_to_the_speaker_than_to_anyone_else() -> None:
    assert _trial(own=0.5, others=(0.4, 0.1)).right
    assert not _trial(own=0.4, others=(0.5, 0.1)).right
    assert not _trial(own=0.5, others=(0.5,)).right
    alone = _trial(others=())
    assert not alone.compared and not alone.right


def test_the_speaker_is_scored_against_their_own_voiceprint() -> None:
    prints = {FIRST: np.array([[1.0, 0.0]]), SECOND: np.array([[0.0, 1.0]])}
    assert accuracy.score(np.array([2.0, 0.0]), prints, FIRST) == (1.0, (0.0,))
    assert accuracy.score(np.array([2.0, 0.0]), prints, SECOND) == (0.0, (1.0,))


def test_counts_are_kept_apart_by_distance_and_length() -> None:
    trials = [
        _trial(0),
        _trial(1, own=0.0),
        _trial(2, others=()),
        _trial(3, length="longer"),
        _trial(0, distance="far"),
    ]
    counts = {
        (g["distance"], g["length"]): (g["tested"], g["compared"], g["right"])
        for g in accuracy.summarize(trials)
    }
    assert counts == {
        ("near", "short"): (3, 2, 1),
        ("near", "longer"): (1, 1, 1),
        ("far", "short"): (1, 1, 1),
        ("far", "longer"): (0, 0, 0),
    }


async def test_a_command_is_scored_and_only_counts_come_back(enrolled, branch, caplog):
    caplog.set_level(logging.DEBUG)
    before = set(branch.rglob("*"))
    status, body = await _send(enrolled)
    scored = {"person_id": FIRST, "outcome": "scored", "reason_code": None}
    assert (status, body) == (200, {**scored, "level_before": None, "level_now": None})
    (added,) = set(branch.rglob("*")) - before
    assert added.name == ACCURACY_FILE
    saved = added.read_text(encoding="utf-8")
    assert FIRST not in saved and SECOND not in saved
    assert set(json.loads(saved)["trials"][0]) == {
        "command",
        "distance",
        "length",
        "seconds",
        "own",
        "others",
        "vector",
    }
    report = await _results(enrolled)
    first, second = report["people"]
    assert set(first) == {"person_id", "read", "groups", "added"}
    assert _names(first["read"]) == [(0, "near")]
    assert (first["groups"][0]["tested"], first["groups"][0]["compared"]) == (1, 1)
    assert set(first["groups"][0]) == {"distance", "length", "tested", "compared", "right"}
    assert second["read"] == []
    assert FIRST not in caplog.text


async def test_reading_a_command_again_replaces_its_result(enrolled):
    await _send(enrolled)
    await _send(enrolled)
    await _send(enrolled, distance="far")
    await _send(enrolled, command=19, length="longer")
    first = (await _results(enrolled))["people"][0]
    assert _names(first["read"]) == [(0, "near"), (0, "far"), (19, "near")]
    await _send(enrolled)
    first = (await _results(enrolled))["people"][0]
    assert _names(first["read"])[-1] == (0, "near"), "in the order they were read"


async def test_results_survive_a_restart_and_go_with_the_voiceprint(enrolled, branch):
    await _send(enrolled)
    enrolled.store.sweep()
    assert (await _results(enrolled))["people"][0]["read"]
    secret = enrolled.secrets.current()
    await api_post(enrolled, "/v1/enrollments/delete", {"person_id": FIRST}, secret)
    assert not list(branch.rglob(ACCURACY_FILE))
    assert [p["person_id"] for p in (await _results(enrolled))["people"]] == [SECOND]


async def test_results_can_be_deleted_and_the_voiceprint_stays(enrolled, branch):
    await _send(enrolled)
    secret = enrolled.secrets.current()
    for _ in range(2):
        _, body = await api_post(enrolled, "/v1/accuracy/delete", {"person_id": FIRST}, secret)
        assert body == {"person_id": FIRST, "outcome": "deleted", "reason_code": None}
    assert not list(branch.rglob(ACCURACY_FILE))
    assert enrolled.lifecycle.voiceprint_exists(FIRST)


async def test_a_failed_deletion_says_so(enrolled, monkeypatch):
    def _fail(_person: str) -> None:
        raise OSError("synthetic")

    monkeypatch.setattr(enrolled.store, "remove_accuracy", _fail)
    assert enrolled.delete_accuracy(FIRST)["reason_code"] == "storage_error"
    enrolled.store.set_biometric_root(None)
    assert enrolled.delete_accuracy(FIRST) == {
        "person_id": FIRST,
        "outcome": "delete_failed",
        "reason_code": "external_storage_unavailable",
    }


async def test_only_someone_with_a_voiceprint_is_tested(enrolled, branch):
    _, body = await _send(enrolled, person_id="person-0003")
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "no_current_voiceprint")
    assert not list(branch.rglob(ACCURACY_FILE))


async def test_a_voiceprint_deleted_during_the_test_leaves_nothing(enrolled, monkeypatch, branch):
    embed = FakeEncoder.embed

    def _delete_first(self: FakeEncoder, pcm: bytes) -> Any:
        found = embed(self, pcm)
        records = enrolled._current_voiceprints(enrolled.encoder.identity.compatibility_id)
        prints = {key: enrolled.store.load_embeddings(r) for key, r in records.items()}
        monkeypatch.setattr(
            enrolled.store, "load_embeddings", lambda record: prints[record.person_id]
        )
        enrolled.lifecycle.delete_enrollment(FIRST)
        return found

    monkeypatch.setattr(FakeEncoder, "embed", _delete_first)
    _, body = await _send(enrolled)
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "no_current_voiceprint")
    assert not list(branch.rglob(ACCURACY_FILE))


@pytest.mark.parametrize(
    ("error", "outcome", "reason"),
    [
        (EncoderInputError("synthetic"), "no_usable_observation", "unsupported_audio"),
        (EncoderError("synthetic"), "comparison_failed", "encoder_failed"),
        (StorageError("synthetic"), "comparison_failed", "storage_error"),
    ],
)
async def test_what_cannot_be_scored_is_named_and_not_kept(
    enrolled, monkeypatch, branch, error, outcome, reason
):
    def _fail(*_: Any) -> None:
        raise error

    monkeypatch.setattr(FakeEncoder, "embed", _fail)
    _, body = await _send(enrolled)
    assert (body["outcome"], body["reason_code"]) == (outcome, reason)
    assert not list(branch.rglob(ACCURACY_FILE))


async def test_silence_is_not_scored(enrolled):
    _, body = await _send(enrolled, voice_sample=base64.b64encode(bytes(32000)).decode())
    assert body["outcome"] == "no_usable_observation"


async def test_an_unavailable_app_tests_nothing(enrolled):
    enrolled.voiceprints_validated = False
    _, body = await _send(enrolled)
    assert (body["outcome"], body["reason_code"]) == ("unavailable", "starting")
    assert await _results(enrolled) == {"outcome": "unavailable", "reason_code": "starting"}


@pytest.mark.parametrize("saved", ["not json", "[]", '{"compatibility_id": "another"}'])
async def test_results_that_do_not_apply_are_not_reported(enrolled, branch, saved):
    await _send(enrolled)
    (path,) = branch.rglob(ACCURACY_FILE)
    path.write_text(saved, encoding="utf-8")
    assert (await _results(enrolled))["people"][0]["read"] == []


@pytest.mark.parametrize(
    "changes",
    [
        {"command": -1},
        {"command": 20},
        {"command": True},
        {"command": "0"},
        {"distance": "outside"},
        {"length": "long"},
        {"voice_sample": "not base64!"},
        {"room": "synthetic"},
        {"language": ""},
        {"language": 5},
        {"language": "x" * 36},
    ],
)
async def test_a_malformed_sample_is_refused(enrolled, changes):
    assert await _send(enrolled, **changes) == (400, {"error": "invalid_request"})


async def test_a_malformed_person_or_body_is_refused(enrolled):
    secret = enrolled.secrets.current()
    assert (await _send(enrolled, person_id=""))[0] == 400
    changes = ("/v1/accuracy/delete", "/v1/accuracy/keep", "/v1/voiceprints/reset")
    for path in ("/v1/accuracy/samples", *changes):
        assert (await api_post(enrolled, path, [], secret))[0] == 400
    for path in changes:
        assert (await api_post(enrolled, path, {"person_id": ""}, secret))[0] == 400
    assert (await api_get(enrolled, "/v1/accuracy?language=", secret))[0] == 400


async def test_the_test_needs_the_secret_and_is_offered(enrolled):
    assert (await api_post(enrolled, "/v1/accuracy/samples", _body(), "wrong"))[0] == 401
    _, report, _ = await api_get(enrolled, "/v1/status", enrolled.secrets.current())
    assert "accuracy_test" in report["optional_capabilities"]
