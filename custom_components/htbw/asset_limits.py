"""The conditions an Asset should be kept in (DL-326; WP-50).

The household declares them: a low and a high for each reading, or that the reading doesn't
apply. They are part of the Asset's record (Foundation); nothing here is made up, and nothing
here says that an Asset is at risk: ``asset_status.py`` does, from these (DL-331). Each keeps the
unit it was written in, so a change of Home Assistant's units never changes what was meant.

A limit may also say where the reading becomes dangerous at once (``danger_low``,
``danger_high``), how much it affects this Asset (``weight``) and how many hours at the limit it
can take (``hours``). Without them the home's own apply (``asset_care.py``). Water has no limit:
it can only be said not to apply.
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

from .asset_strain import WEIGHTS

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
WATER = "leak"
DANGER = ("danger_low", "danger_high")
# What a limit may say beyond its low and high.
_MORE = {*DANGER, "weight", "hours"}
HOURS_MAX = 8760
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


def hours_valid(raw: Any) -> bool:
    """Whether this is a time an Asset can take a reading at its limit."""
    return raw is not None and _stored_number(raw) and 0 < raw <= HOURS_MAX


def limit_valid(raw: Any) -> bool:
    """Whether one stored limit is well formed."""
    if raw == NOT_APPLICABLE:
        return raw["applies"] is False
    return (
        isinstance(raw, dict)
        and set(raw) - _MORE == {"low", "high", "unit"}
        and _stored_number(raw["low"])
        and _stored_number(raw["high"])
        and not (raw["low"] is None and raw["high"] is None)
        and isinstance(raw["unit"], str)
        and 0 < len(raw["unit"]) <= UNIT_MAX
        and all(raw[end] is not None and _stored_number(raw[end]) for end in DANGER if end in raw)
        and raw.get("weight", "moderate") in WEIGHTS
        and ("hours" not in raw or hours_valid(raw["hours"]))
    )


def ordered(limit: Mapping[str, Any]) -> bool:
    """Whether the low isn't above the high."""
    low, high = limit.get("low"), limit.get("high")
    return low is None or high is None or bool(low <= high)


def danger_outside(limit: Mapping[str, Any]) -> bool:
    """Whether each danger limit lies beyond the limit it belongs to."""
    low, high = limit.get("low"), limit.get("high")
    danger_low, danger_high = (limit.get(end) for end in DANGER)
    return (danger_low is None or (low is not None and danger_low < low)) and (
        danger_high is None or (high is not None and danger_high > high)
    )


def limit_words(limit: Mapping[str, Any]) -> str:
    """A range as it is said: "40 to 60 %"."""
    low, high, unit = limit["low"], limit["high"], limit["unit"]
    if low is None:
        return f"up to {high:g} {unit}"
    return f"at least {low:g} {unit}" if high is None else f"{low:g} to {high:g} {unit}"


def limits_valid(raw: Any) -> bool:
    """Whether an Asset's stored limits are well formed."""
    return isinstance(raw, dict) and all(
        limit_valid(limit)
        and (purpose in PURPOSES or (purpose == WATER and limit == NOT_APPLICABLE))
        for purpose, limit in raw.items()
    )


def limit_text(limit: Mapping[str, Any] | None) -> str | None:
    """One limit as its history keeps it."""
    if limit is None:
        return None
    if "applies" in limit:
        return "not_applicable"
    return f"{_range(limit['low'], limit['high'])} {limit['unit']}"


def danger_text(limit: Mapping[str, Any] | None) -> str | None:
    """A limit's danger limits as their history keeps them, or None without any."""
    low, high = ((limit or {}).get(end) for end in DANGER)
    return None if limit is None or low is high is None else f"{_range(low, high)} {limit['unit']}"


def _range(low: float | None, high: float | None) -> str:
    if low is None:
        return f"≤ {high:g}"
    return f"≥ {low:g}" if high is None else f"{low:g} – {high:g}"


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
