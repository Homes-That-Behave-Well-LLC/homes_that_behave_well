"""How an Asset's environment wears on it: one reading's strain, and the color it gives.

Strain is a share from 0 to 1. It builds while a reading is outside its limits, faster the
further out it is and the more the Asset is affected by it, and drains slowly once the reading
is good again. Nothing here reads Home Assistant: every time and value is passed in.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum


class Status(StrEnum):
    """An Asset's color, from best to worst; unknown is not a color of its condition."""

    GREEN = "green"
    UNKNOWN = "unknown"
    YELLOW = "yellow"
    RED = "red"


WEIGHTS = {"low": 0.5, "moderate": 1.0, "high": 2.0, "very_high": 4.0}
# Uncomfortable or unusual, but not what harms an Asset by itself.
NEVER_RED = frozenset({"carbon_dioxide", "pressure", "noise"})
# How many times faster strain builds at the danger limit than at the limit.
FASTEST = 4.0
# Draining takes this many times as long as building, whatever the weight.
RECOVERY = 4.0


@dataclass(frozen=True, slots=True)
class Limits:
    """What is good for the Asset, and where a reading becomes dangerous at once."""

    low: float | None = None
    high: float | None = None
    danger_low: float | None = None
    danger_high: float | None = None


@dataclass(frozen=True, slots=True)
class Timing:
    """In seconds: to red at a limit, before a change counts, and before red may end."""

    to_red: float
    settle: float = 300.0
    clear: float = 600.0


@dataclass(frozen=True, slots=True)
class Wear:
    """One reading's strain, and for how long it has been outside, in danger or back."""

    strain: float = 0.0
    outside: float = 0.0
    danger: float = 0.0
    inside: float = 0.0
    red: bool = False


def _beyond(value: float, limits: Limits) -> tuple[float, bool] | None:
    """How far out, from 0 at the limit to 1 at the danger limit, and whether past that."""
    for limit, danger, sign in (
        (limits.low, limits.danger_low, -1.0),
        (limits.high, limits.danger_high, 1.0),
    ):
        if limit is None or (value - limit) * sign <= 0:
            continue
        if danger is None or (danger - limit) * sign <= 0:
            return 0.0, False  # No danger limit: distance isn't judged, and none is invented.
        return min(1.0, (value - limit) / (danger - limit)), (value - danger) * sign >= 0
    return None


def advance(
    wear: Wear,
    value: float | None,
    seconds: float,
    limits: Limits,
    timing: Timing,
    *,
    weight: float = 1.0,
    may_be_red: bool = True,
) -> Wear:
    """The reading was ``value`` for ``seconds``. Without a value nothing builds or drains."""
    if value is None or seconds <= 0:
        return wear
    beyond = _beyond(value, limits)
    if beyond is None:
        inside = wear.inside + seconds
        strain = max(0.0, wear.strain - seconds / (timing.to_red * RECOVERY))
        return Wear(strain=strain, inside=inside, red=wear.red and inside < timing.clear)
    distance, dangerous = beyond
    outside = wear.outside + seconds
    # A moment outside doesn't count. Once it has settled, all of it does.
    counted = 0.0 if outside < timing.settle else seconds
    if wear.outside < timing.settle <= outside:
        counted = outside
    speed = weight * (1.0 + (FASTEST - 1.0) * distance)
    strain = min(1.0, wear.strain + counted * speed / timing.to_red)
    danger = wear.danger + seconds if dangerous else 0.0
    red = may_be_red and (wear.red or strain >= 1.0 or danger >= timing.settle)
    return Wear(strain=strain, outside=outside, danger=danger, red=red)


def status(wear: Wear, value: float | None, timing: Timing) -> Status:
    """One reading's color. Red stays red while the reading is missing; green never does."""
    if wear.red:
        return Status.RED
    if wear.outside >= timing.settle or wear.strain > 0:
        return Status.YELLOW
    return Status.UNKNOWN if value is None else Status.GREEN


def without_red(wear: Wear) -> Wear:
    """The same wear for a reading that may no longer be red."""
    return replace(wear, red=False)


_ORDER = list(Status)


def worst(found: list[Status]) -> Status:
    """The worst reading decides; an average would hide it. No reading at all is unknown."""
    return max(found, key=_ORDER.index, default=Status.UNKNOWN)
