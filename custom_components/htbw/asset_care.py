"""How quickly each reading harms an Asset, and what a change must last to count (DL-331; WP-50).

The home's own times and weights are defaults (Entire Home > Setup). Only what the household
chose is stored, in ``htbw.household`` under the Home's resources:

.. code-block:: text

    {"asset_care": {"settle": 5, "clear": 10,
                    "readings": {"humidity": {"weight": "high", "hours": 24}}}}

An Asset follows them, also when they change later, until its own limit says otherwise. Nothing
is copied into it. This module is pure.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .asset_limits import HOURS_MAX, PURPOSES, hours_valid
from .asset_strain import NEVER_RED, WEIGHTS, Limits, Timing

SETTLE, CLEAR = MINUTES = ("settle", "clear")
MINUTES_MAX = 120
_MINUTES = {SETTLE: 5, CLEAR: 10}
_WEIGHT = "moderate"
# Hours at a limit, with Moderate weight, until the strain is full.
_HOURS = 24
_OTHER_HOURS = {"illuminance": 8}


@dataclass(frozen=True, slots=True)
class Care:
    """How one reading wears on one Asset."""

    limits: Limits
    timing: Timing
    weight: float
    may_be_red: bool


def _minutes(raw: Any) -> bool:
    return isinstance(raw, int) and not isinstance(raw, bool) and 1 <= raw <= MINUTES_MAX


def care_valid(raw: Any) -> bool:
    """Whether the home's stored choices are well formed."""
    return (
        isinstance(raw, dict)
        and set(raw) <= {*MINUTES, "readings"}
        and all(_minutes(raw[key]) for key in MINUTES if key in raw)
        and isinstance(readings := raw.get("readings", {}), dict)
        and all(
            purpose in PURPOSES
            and purpose not in NEVER_RED
            and isinstance(one, dict)
            and set(one) == {"weight", "hours"}
            and one["weight"] in WEIGHTS
            and hours_valid(one["hours"])
            for purpose, one in readings.items()
        )
    )


def _default(held: Mapping[str, Any], purpose: str) -> dict[str, Any]:
    start = {"weight": _WEIGHT, "hours": _OTHER_HOURS.get(purpose, _HOURS)}
    return {**start, **held.get("readings", {}).get(purpose, {})}


def care_view(held: Mapping[str, Any]) -> dict[str, Any]:
    """The home's choices with what each starts with, for Entire Home > Setup."""
    return {
        **{key: held.get(key, _MINUTES[key]) for key in MINUTES},
        "minutes_max": MINUTES_MAX,
        "hours_max": HOURS_MAX,
        "weights": list(WEIGHTS),
        "readings": [
            {"purpose": purpose, **_default(held, purpose)}
            for purpose in PURPOSES
            if purpose not in NEVER_RED
        ],
    }


def care_for(held: Mapping[str, Any], purpose: str, limit: Mapping[str, Any]) -> Care:
    """What counts for this reading of this Asset: its own, else the home's."""
    default = _default(held, purpose)
    return Care(
        Limits(limit["low"], limit["high"], limit.get("danger_low"), limit.get("danger_high")),
        Timing(
            to_red=float(limit.get("hours", default["hours"])) * 3600,
            settle=float(held.get(SETTLE, _MINUTES[SETTLE])) * 60,
            clear=float(held.get(CLEAR, _MINUTES[CLEAR])) * 60,
        ),
        WEIGHTS[limit.get("weight", default["weight"])],
        purpose not in NEVER_RED,
    )
