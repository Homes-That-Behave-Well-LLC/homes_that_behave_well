"""#163, DL-269: a Voiceprint grows from everyday requests. Synthetic data only."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from conftest import api_get, synthetic_recordings
from test_contract_c import FIRST, SECOND, _compare
from test_contract_c import enrolled as two_enrolled  # noqa: F401
from test_contract_d import api_post
from test_training import _held

from htbw_voice_evidence import accuracy, heard
from htbw_voice_evidence.heard import Heard, HeardRequests
from htbw_voice_evidence.match_levels import MatchLevel


class _Steps:
    """Made-up steps between the two synthetic people; not a calibration."""

    calibrated = True

    def map(self, value: float, *, language: str | None, seconds: float) -> MatchLevel:
        return MatchLevel.VERY_HIGH if value > 0.9 else MatchLevel.LOW


@pytest.fixture
async def enrolled(two_enrolled):  # noqa: F811
    two_enrolled._mapper_factory = lambda _id: _Steps()
    return two_enrolled


def _own() -> bytes:
    return synthetic_recordings(1)[0]


async def _learn(runtime: Any, person: str = FIRST, request: str = "request-1") -> tuple[int, Any]:
    body = {"person_id": person, "request_id": request}
    return await api_post(runtime, "/v1/voiceprints/learn", body, runtime.secrets.current())


def _voice(**levels: MatchLevel) -> Heard:
    return Heard(np.ones(2), 1.0, "en", "synthetic", levels)


async def test_a_request_joins_the_voiceprint_of_who_made_it(enrolled):
    before = _held(enrolled)
    await _compare(enrolled, _own())
    assert np.array_equal(_held(enrolled), before), "comparing alone adds nothing"
    done = {"person_id": FIRST, "outcome": "learned", "reason_code": None, "added": 1}
    assert await _learn(enrolled) == (200, done)
    assert np.array_equal(_held(enrolled)[:10], before)
    assert (len(_held(enrolled)), len(_held(enrolled, SECOND))) == (11, 10)
    # Each request once.
    assert (await _learn(enrolled))[1]["reason_code"] == "not_heard"
    assert len(_held(enrolled)) == 11


async def test_only_a_clear_match_is_added(enrolled):
    await _compare(enrolled, _own())
    assert (await _learn(enrolled, SECOND))[1]["reason_code"] == "not_clear"
    assert len(_held(enrolled, SECOND)) == 10


def test_clear_means_high_and_better_than_everybody_else() -> None:
    high, very_high = MatchLevel.HIGH, MatchLevel.VERY_HIGH
    assert _voice(a=high, b=MatchLevel.MODERATE).clearly("a")
    assert not _voice(a=high, b=high).clearly("a")
    assert not _voice(a=high, b=very_high).clearly("a")
    assert not _voice(a=MatchLevel.MODERATE).clearly("a")
    assert not _voice(b=very_high).clearly("a")


async def test_it_must_still_be_close_to_the_enrollment_phrases(enrolled):
    """What was added can't carry the voiceprint away from the ten."""
    await _compare(enrolled, _own())
    held = enrolled.heard._held["request-1"][1]
    away = Heard(-held.vector, 1.0, None, held.compatibility_id, {FIRST: MatchLevel.VERY_HIGH})
    enrolled.heard.add("away", away)
    assert (await _learn(enrolled, request="away"))[1]["reason_code"] == "not_clear"
    other = Heard(held.vector, 1.0, None, "another", {FIRST: MatchLevel.VERY_HIGH})
    enrolled.heard.add("other", other)
    assert (await _learn(enrolled, request="other"))[1]["reason_code"] == "not_clear"
    assert len(_held(enrolled)) == 10


def test_the_latest_thirty_stay_beside_the_ten() -> None:
    voiceprint = np.zeros((10, 2))
    for n in range(1, 34):
        voiceprint = accuracy.with_learned(voiceprint, np.array([float(n), 1.0]))
    assert voiceprint.shape == (40, 2)
    assert not voiceprint[:10].any()
    assert list(voiceprint[10:, 0]) == [float(n) for n in range(4, 34)]


def test_numbers_are_forgotten_in_a_minute_and_few_are_held(monkeypatch) -> None:
    now = [0.0]
    monkeypatch.setattr(heard.time, "monotonic", lambda: now[0])
    held = HeardRequests()
    for n in range(10):
        held.add(str(n), _voice())
    assert held.take("1") is None
    assert held.take("2") is not None
    now[0] = 61.0
    held.forget_old()
    assert not held._held


async def test_deleting_forgets_what_was_heard(enrolled):
    await _compare(enrolled, _own())
    enrolled.delete_enrollment(FIRST)
    assert not enrolled.heard._held


async def test_what_cannot_be_learned_is_named(enrolled, monkeypatch):
    await _compare(enrolled, _own())

    def _fail(*_: Any, **__: Any) -> None:
        raise OSError("synthetic")

    with monkeypatch.context() as broken:
        broken.setattr(enrolled.store, "write_voiceprint", _fail)
        assert (await _learn(enrolled))[1]["reason_code"] == "storage_error"
    await _compare(enrolled, _own())
    enrolled.store.remove_voiceprint(FIRST)
    assert (await _learn(enrolled))[1]["reason_code"] == "no_current_voiceprint"
    enrolled.voiceprints_validated = False
    assert (await _learn(enrolled))[1]["outcome"] == "unavailable"


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"person_id": FIRST},
        {"person_id": FIRST, "request_id": ""},
        {"person_id": FIRST, "request_id": 1},
        {"person_id": " ", "request_id": "r"},
        {"person_id": FIRST, "request_id": "r", "voice_sample": ""},
    ],
)
async def test_anything_else_is_refused(enrolled, body):
    secret = enrolled.secrets.current()
    assert (await api_post(enrolled, "/v1/voiceprints/learn", body, secret))[0] == 400


async def test_it_is_offered_with_calibrated_levels(enrolled):
    _, report, _ = await api_get(enrolled, "/v1/status", enrolled.secrets.current())
    assert "continued_learning" in report["optional_capabilities"]
