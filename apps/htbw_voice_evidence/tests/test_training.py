"""#164, DL-292: Match Levels by language, and training a Voiceprint. Synthetic data only."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from conftest import api_get
from test_accuracy import FIRST, SECOND, _results, _send, _trial, enrolled  # noqa: F401
from test_contract_d import api_post

from htbw_voice_evidence import accuracy
from htbw_voice_evidence.calibration import (
    CALIBRATED_COMPATIBILITY_ID,
    CalibratedMatchLevelMapper,
    least_similarities,
)
from htbw_voice_evidence.encoder import governed_identity
from htbw_voice_evidence.match_levels import MatchLevel
from htbw_voice_evidence.runtime import default_mapper_factory
from htbw_voice_evidence.storage import StorageError


async def _post(runtime: Any, path: str, person: str = FIRST) -> Any:
    return (await api_post(runtime, path, {"person_id": person}, runtime.secrets.current()))[1]


def _held(runtime: Any, person: str = FIRST) -> np.ndarray:
    return np.asarray(runtime.store.load_embeddings(runtime.store.get_voiceprint(person)))


def test_the_levels_belong_to_the_encoder_they_were_measured_with() -> None:
    """Changing the model or its features changes this id: measure again, never edit the id."""
    assert governed_identity().compatibility_id == CALIBRATED_COMPATIBILITY_ID
    assert default_mapper_factory(CALIBRATED_COMPATIBILITY_ID).calibrated
    assert not default_mapper_factory("another").calibrated


def test_every_level_needs_a_closer_match_than_the_one_below() -> None:
    for language in ("ca", "en", "es", "gu", "ta", "xx"):
        for seconds in (0.2, 1.0, 1.7, 3.0, 20.0):
            least = least_similarities(language, seconds)
            assert least == sorted(set(least))


def test_a_language_nobody_measured_gets_the_strictest() -> None:
    known = [least_similarities(language, 2.0) for language in ("ca", "en", "es", "gu", "ta")]
    strictest = pytest.approx([max(column) for column in zip(*known, strict=True)])
    for language in (None, "", "xx", "english"):
        assert least_similarities(language, 2.0) == strictest
    assert least_similarities("en-GB", 2.0) == least_similarities("EN_us", 2.0) == known[1]


def test_a_level_is_the_highest_one_reached() -> None:
    mapper = CalibratedMatchLevelMapper()
    low, moderate, high, very_high = least_similarities("en", 2.0)
    found = [
        mapper.map(value, language="en", seconds=2.0)
        for value in (-1.0, low - 0.001, low, moderate, high, very_high, 1.0)
    ]
    assert [level.value for level in found] == [
        "no_match",
        "no_match",
        "low",
        "moderate",
        "high",
        "very_high",
        "very_high",
    ]


def test_a_command_is_matched_before_it_is_added() -> None:
    """Never with itself, nor with the same words read at the other distance."""
    voiceprint = np.tile(np.array([[1.0, 0.0]]), (10, 1))
    side = (0.0, 1.0)
    trials = [
        _trial(0, vector=side),
        _trial(0, vector=side, distance="far"),
        _trial(1, vector=side),
    ]
    found = accuracy.matches(voiceprint, trials)
    assert [before for before, _ in found] == pytest.approx([0.0, 0.0, 0.0])
    assert [now for _, now in found[:2]] == pytest.approx([0.0, 0.0])
    assert found[2][1] > 0.1


def test_the_enrollment_phrases_stay_and_the_latest_commands_fit() -> None:
    voiceprint = np.tile(np.array([[1.0, 0.0]]), (15, 1))
    voiceprint[10:] = 9.0
    trials = [_trial(n, vector=(float(n), 1.0)) for n in range(35)]
    grown = accuracy.with_commands(voiceprint, trials)
    assert grown.shape == (40, 2)
    assert np.array_equal(grown[:10], voiceprint[:10])
    assert list(grown[10:, 0]) == [float(n) for n in range(5, 35)]
    assert len(accuracy.with_commands(voiceprint, [])) == 10


async def test_each_command_answers_with_both_levels(enrolled):  # noqa: F811
    mapper = _Recording()
    enrolled._mapper_factory = lambda _id: mapper
    _, body = await _send(enrolled, language="es-MX")
    assert (body["level_before"], body["level_now"]) == ("low", "low")
    assert {language for language, _ in mapper.asked} == {"es-MX"}
    assert all(seconds > 0 for _, seconds in mapper.asked)
    secret = enrolled.secrets.current()
    _, report, _ = await api_get(enrolled, "/v1/accuracy?language=es-MX", secret)
    (read,) = report["people"][0]["read"]
    assert read == {
        "command": 0,
        "distance": "near",
        "level_before": "low",
        "level_now": "low",
    }


class _Recording:
    """A made-up level that remembers what it was asked."""

    calibrated = True

    def __init__(self) -> None:
        self.asked: set[tuple[str | None, float]] = set()

    def map(self, value: float, *, language: str | None, seconds: float) -> MatchLevel:
        self.asked.add((language, seconds))
        return MatchLevel.LOW


async def test_what_cannot_be_matched_again_has_no_level(enrolled, monkeypatch):  # noqa: F811
    await _send(enrolled)
    enrolled._mapper_factory = lambda _id: _Recording()

    def _fail(*_: Any) -> None:
        raise StorageError("synthetic")

    monkeypatch.setattr(enrolled.store, "load_embeddings", _fail)
    (read,) = (await _results(enrolled))["people"][0]["read"]
    assert (read["level_before"], read["level_now"]) == (None, None)


async def test_commands_join_the_voiceprint_only_when_kept(enrolled):  # noqa: F811
    before = _held(enrolled)
    await _send(enrolled)
    await _send(enrolled, command=1)
    assert np.array_equal(_held(enrolled), before)
    kept = {"person_id": FIRST, "outcome": "kept", "reason_code": None}
    for _ in range(2):  # Keeping them twice adds them once.
        assert await _post(enrolled, "/v1/accuracy/keep") == kept
        assert np.array_equal(_held(enrolled)[:10], before)
        assert len(_held(enrolled)) == 12
    assert [p["added"] for p in (await _results(enrolled))["people"]] == [2, 0]
    assert enrolled.store.get_voiceprint(FIRST).embedding_count == 12
    assert len(_held(enrolled, SECOND)) == 10


async def test_what_was_added_can_be_taken_out_again(enrolled):  # noqa: F811
    before = _held(enrolled)
    await _send(enrolled)
    await _post(enrolled, "/v1/accuracy/keep")
    reset = {"person_id": FIRST, "outcome": "reset", "reason_code": None}
    for _ in range(2):
        assert await _post(enrolled, "/v1/voiceprints/reset") == reset
        assert np.array_equal(_held(enrolled), before)


async def test_a_trained_voiceprint_is_still_current_after_a_restart(enrolled):  # noqa: F811
    await _send(enrolled)
    await _post(enrolled, "/v1/accuracy/keep")
    assert enrolled.lifecycle.migrate() == []
    assert FIRST in enrolled._current_voiceprints(enrolled.encoder.identity.compatibility_id)


async def test_what_cannot_be_kept_is_named(enrolled, monkeypatch):  # noqa: F811
    async def reason(path: str, person: str = FIRST) -> tuple[str, str]:
        body = await _post(enrolled, path, person)
        return body["outcome"], body["reason_code"]

    assert await reason("/v1/accuracy/keep") == ("not_changed", "nothing_to_keep")
    for path in ("/v1/accuracy/keep", "/v1/voiceprints/reset"):
        found = await reason(path, "person-0003")
        assert found == ("not_changed", "no_current_voiceprint")
    await _send(enrolled)

    def _fail(*_: Any, **__: Any) -> None:
        raise OSError("synthetic")

    monkeypatch.setattr(enrolled.store, "write_voiceprint", _fail)
    assert await reason("/v1/accuracy/keep") == ("not_changed", "storage_error")
    enrolled.voiceprints_validated = False
    assert await reason("/v1/accuracy/keep") == ("unavailable", "starting")


async def test_the_shipped_levels_are_offered_for_the_shipped_encoder(enrolled):  # noqa: F811
    secret = enrolled.secrets.current()
    _, report, _ = await api_get(enrolled, "/v1/status", secret)
    assert "voiceprint_training" not in report["optional_capabilities"]
    enrolled._mapper_factory = lambda _id: CalibratedMatchLevelMapper()
    _, report, _ = await api_get(enrolled, "/v1/status", secret)
    assert {"comparison", "voiceprint_training"} <= set(report["optional_capabilities"])
