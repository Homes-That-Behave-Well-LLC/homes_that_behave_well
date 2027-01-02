"""How an Asset's environment wears on it (DL-331; WP-50, CAP-061).

Verifies BW-REQ-2222 for the calculation alone: every value and time is passed in. Synthetic data.
"""

from __future__ import annotations

import pytest

from custom_components.htbw.asset_strain import (
    WEIGHTS,
    Limits,
    Status,
    Timing,
    Wear,
    advance,
    status,
    worst,
)

HOUR = 3600.0
HUMID = Limits(40, 60, 30, 70)
DAY = Timing(24 * HOUR)
HIGH = WEIGHTS["high"]


def _hours_to_red(value: float, limits: Limits = HUMID, weight: float = HIGH) -> float:
    wear, minutes = Wear(), 0
    while not wear.red:
        wear = advance(wear, value, 60, limits, DAY, weight=weight)
        minutes += 1
    return minutes / 60


@pytest.mark.parametrize(
    ("value", "hours"), [(61, 9.2), (65, 4.8), (39, 9.2), (72, 0.08), (28, 0.08)]
)
def test_further_out_is_faster_and_danger_is_at_once(value: float, hours: float) -> None:
    assert _hours_to_red(value) == pytest.approx(hours, abs=0.1)


def test_a_weight_sets_the_speed() -> None:
    near = Limits(high=60)
    found = [_hours_to_red(90, near, weight) for weight in WEIGHTS.values()]
    assert found == pytest.approx([48, 24, 12, 6], abs=0.1)
    assert _hours_to_red(61, near) == _hours_to_red(99, near), "no danger limit: none is invented"
    wrong = Limits(high=60, danger_high=50)
    assert _hours_to_red(61, wrong) == _hours_to_red(99, wrong)


def test_a_moment_outside_does_not_count_but_five_minutes_do() -> None:
    brief = advance(Wear(), 65, 240, HUMID, DAY)
    assert status(brief, 65, DAY) is Status.GREEN and brief.strain == 0
    assert status(advance(brief, 50, 60, HUMID, DAY), 50, DAY) is Status.GREEN
    settled = advance(brief, 65, 60, HUMID, DAY)
    assert status(settled, 65, DAY) is Status.YELLOW
    whole = advance(Wear(), 65, 300, HUMID, DAY)
    assert settled.strain == pytest.approx(whole.strain), "the first minutes count with the rest"


def test_it_recovers_slowly_and_red_waits_to_end() -> None:
    worn = advance(Wear(), 65, 3 * HOUR, HUMID, DAY, weight=HIGH)
    assert worn.strain == pytest.approx(0.625)
    later = advance(worn, 50, 21 * HOUR, HUMID, DAY, weight=HIGH)
    assert status(later, 50, DAY) is Status.YELLOW, "still recovering"
    again = advance(later, 65, 3 * HOUR, HUMID, DAY, weight=HIGH)
    assert status(again, 65, DAY) is Status.RED, "the same every day adds up"
    assert status(advance(worn, 50, 96 * HOUR, HUMID, DAY), 50, DAY) is Status.GREEN
    danger = advance(Wear(), 72, 300, HUMID, DAY)
    assert status(advance(danger, 50, 540, HUMID, DAY), 50, DAY) is Status.RED
    assert status(advance(danger, 50, 600, HUMID, DAY), 50, DAY) is Status.YELLOW


def test_some_readings_never_go_past_yellow() -> None:
    wear = advance(Wear(), 72, 100 * HOUR, HUMID, DAY, may_be_red=False)
    assert status(wear, 72, DAY) is Status.YELLOW and wear.strain == 1


def test_a_missing_reading_changes_nothing_and_is_never_green() -> None:
    worn = advance(Wear(), 65, 3 * HOUR, HUMID, DAY)
    assert advance(worn, None, HOUR, HUMID, DAY) is worn
    assert advance(worn, 65, 0, HUMID, DAY) is worn
    assert status(Wear(), None, DAY) is Status.UNKNOWN
    assert status(worn, None, DAY) is Status.YELLOW
    assert status(Wear(red=True), None, DAY) is Status.RED


def test_the_worst_reading_decides() -> None:
    assert worst([Status.GREEN, Status.UNKNOWN]) is Status.UNKNOWN
    assert worst([Status.UNKNOWN, Status.YELLOW]) is Status.YELLOW
    assert worst([Status.RED, Status.YELLOW, Status.GREEN]) is Status.RED
    assert worst([]) is Status.UNKNOWN
