"""The conditions an Asset should be kept in (DL-326; WP-50).

The household declares them: a low and a high for each reading, or that the reading doesn't
apply. They are part of the Asset's record (Foundation); nothing here is made up, and nothing
here says that an Asset is at risk (OD-98). Each keeps the unit it was written in, so a change
of Home Assistant's units never changes what was meant.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from homeassistant.const import (
    CONCENTRATION_PARTS_PER_MILLION,
    LIGHT_LUX,
    PERCENTAGE,
    UnitOfSoundPressure,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.unit_conversion import PressureConverter, TemperatureConverter

BELOW = "below"
ABOVE = "above"
INSIDE = "inside"
NEAR_LOW = "near_low"
NEAR_HIGH = "near_high"
UNKNOWN = "unknown"
OTHER_UNIT = "other_unit"

UNIT_MAX = 20
_MICROGRAMS = "µg/m³"
# What may be declared, as the page lists it, each with the unit offered where the Asset's room
# has no reading. None: Home Assistant's own unit system says.
PURPOSES: dict[str, str | None] = {
    "temperature": None,
    "humidity": PERCENTAGE,
    "dew_point": None,
    "illuminance": LIGHT_LUX,
    "voc": _MICROGRAMS,
    "formaldehyde": _MICROGRAMS,
    "ozone": _MICROGRAMS,
    "nitrogen_dioxide": _MICROGRAMS,
    "pm1": _MICROGRAMS,
    "pm25": _MICROGRAMS,
    "pm10": _MICROGRAMS,
    "carbon_dioxide": CONCENTRATION_PARTS_PER_MILLION,
    "carbon_monoxide": CONCENTRATION_PARTS_PER_MILLION,
    "airq_mold_index": PERCENTAGE,
    "noise": UnitOfSoundPressure.DECIBEL,
    "pressure": None,
}
_CONVERTERS = {
    "temperature": TemperatureConverter,
    "dew_point": TemperatureConverter,
    "pressure": PressureConverter,
}
NOT_APPLICABLE: dict[str, Any] = {"applies": False}
# How close to a limit is close: this part of the range, or of the limit where there is only one.
_CLOSE = 0.1
# Where a reading near its low is worth saying. Of what harms, less is never close to harm.
_LOW_MATTERS = frozenset({"temperature", "humidity", "dew_point", "illuminance", "pressure"})
_BELOW_ZERO = frozenset({"temperature", "dew_point"})


def default_unit(hass: HomeAssistant, purpose: str) -> str:
    """The unit offered where nothing else says which."""
    if unit := PURPOSES[purpose]:
        return str(unit)
    units = hass.config.units
    return str(units.pressure_unit if purpose == "pressure" else units.temperature_unit)


def number(raw: Any) -> float | None:
    """A finite number, or None for anything else."""
    if isinstance(raw, bool) or not isinstance(raw, int | float | str):
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _stored_number(raw: Any) -> bool:
    return raw is None or (
        isinstance(raw, int | float) and not isinstance(raw, bool) and math.isfinite(raw)
    )


def limit_valid(raw: Any) -> bool:
    """Whether one stored limit is well formed."""
    if raw == NOT_APPLICABLE:
        return raw["applies"] is False
    return (
        isinstance(raw, dict)
        and set(raw) == {"low", "high", "unit"}
        and _stored_number(raw["low"])
        and _stored_number(raw["high"])
        and not (raw["low"] is None and raw["high"] is None)
        and isinstance(raw["unit"], str)
        and 0 < len(raw["unit"]) <= UNIT_MAX
    )


def ordered(limit: Mapping[str, Any]) -> bool:
    """Whether the low isn't above the high."""
    low, high = limit.get("low"), limit.get("high")
    return low is None or high is None or bool(low <= high)


def limits_valid(raw: Any) -> bool:
    """Whether an Asset's stored limits are well formed."""
    return isinstance(raw, dict) and all(
        purpose in PURPOSES and limit_valid(limit) for purpose, limit in raw.items()
    )


def limit_text(limit: Mapping[str, Any] | None) -> str | None:
    """One limit as its history keeps it."""
    if limit is None:
        return None
    if "applies" in limit:
        return "not_applicable"
    low, high = (None if limit[k] is None else f"{limit[k]:g}" for k in ("low", "high"))
    values = f"{low} – {high}" if low and high else f"≥ {low}" if low else f"≤ {high}"
    return f"{values} {limit['unit']}"


def _same_unit(one: str, other: str) -> bool:
    # The micro sign and the Greek letter look the same.
    return one.replace("\u03bc", "\u00b5") == other.replace("\u03bc", "\u00b5")


def compared(
    purpose: str, limit: Mapping[str, Any], value: float | None, unit: str | None
) -> float | None:
    """A reading in the limit's own unit, or nothing when it can't be compared."""
    if value is None or _same_unit(unit or "", limit["unit"]):
        return value
    converter = _CONVERTERS.get(purpose)
    try:
        return None if converter is None else converter.convert(value, unit, limit["unit"])
    except HomeAssistantError:
        return None


def standing(purpose: str, limit: Mapping[str, Any], value: float | None, unit: str | None) -> str:
    """Where a reading is against a declared limit, without saying what follows from it."""
    if value is None:
        return UNKNOWN
    if (value := compared(purpose, limit, value, unit)) is None:
        return OTHER_UNIT
    low, high = limit["low"], limit["high"]
    if low is not None and value < low:
        return BELOW
    if high is not None and value > high:
        return ABOVE
    only = abs(high if low is None else low)
    close = _CLOSE * (only if low is None or high is None else high - low)
    if high is not None and close > 0 and high - value <= close:
        return NEAR_HIGH
    if (
        low is not None
        and close > 0
        and purpose in _LOW_MATTERS
        and (low > 0 or purpose in _BELOW_ZERO)
        and value - low <= close
    ):
        return NEAR_LOW
    return INSIDE
