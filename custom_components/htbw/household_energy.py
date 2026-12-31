"""The household's energy, water and gas meters, read from Home Assistant (WP-26, DL-252).

The household chooses its meters once, in Home Assistant's Energy dashboard. BehavesWell reads
that choice and never asks for it again, copies it, or changes it.

- **Read-only, for every kind of meter.** This module is the only place BehavesWell touches the
  Energy integration. It reads ``EnergyManager.data`` and calls nothing that writes.
- **An approved Native-First deviation** (DL-175, DL-252, this use only): ``async_get_manager``
  is exported by Home Assistant's Energy integration, but its documentation does not describe
  reading the chosen meters. A test checks it against the pinned Home Assistant version.
- **Fails safe.** If it cannot be read, household energy is unavailable and nothing else is
  affected. With Energy not turned on, or no meter chosen, the capability is not available and
  Entire Home > Setup says which.
- Individual devices the dashboard tracks are not household meters: what they use is already
  inside the whole home's figure, so they are not listed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)

ENERGY_DOMAIN = "energy"
FUNCTION_HOUSEHOLD_ENERGY = "household_energy"

STATUS_READY = "ready"
STATUS_NOT_ENABLED = "not_enabled"
STATUS_NOT_SET_UP = "not_set_up"
STATUS_UNAVAILABLE = "unavailable"

KIND_RETURNED = "returned"
KIND_OTHER = "other"
# The dashboard's own source types. One it gains later is shown as another kind of meter.
_KINDS = frozenset({"grid", "solar", "home", "battery", "gas", "water"})
_METER_PREFIX = "stat_energy_"


@dataclass(frozen=True, slots=True)
class Meter:
    """One meter the household chose: its kind, Home Assistant's identifier and its name."""

    kind: str
    statistic: str
    name: str | None


async def async_energy_manager(hass: HomeAssistant) -> Any:
    """Home Assistant's own Energy preferences object, or None when there is none to read."""
    if ENERGY_DOMAIN not in hass.config.components:
        return None
    try:
        # Imported here: the Energy integration may not be part of this Home Assistant.
        from homeassistant.components.energy import async_get_manager  # noqa: PLC0415

        return await async_get_manager(hass)
    except AttributeError, HomeAssistantError, ImportError, OSError, TypeError, ValueError:
        _LOGGER.warning("Home Assistant's Energy dashboard settings could not be read")
        return None


def household_meters(manager: Any) -> tuple[Meter, ...] | None:
    """The meters chosen now, in the dashboard's order; None when they cannot be read."""
    if manager is None:
        return None
    try:
        data = manager.data
        if data is None:
            return ()
        meters: dict[tuple[str, str], Meter] = {}
        for source in data["energy_sources"]:
            kind = source["type"] if source["type"] in _KINDS else KIND_OTHER
            for key, statistic in source.items():
                if not key.startswith(_METER_PREFIX) or not statistic:
                    continue
                if not isinstance(statistic, str):
                    return None
                returned = kind == "grid" and key == "stat_energy_to"
                meter = Meter(KIND_RETURNED if returned else kind, statistic, source.get("name"))
                meters.setdefault((meter.kind, statistic), meter)
    except AttributeError, KeyError, TypeError:
        return None
    return tuple(meters.values())


def energy_configured(manager: Any) -> bool:
    """True while the household has chosen at least one meter that can be read."""
    return bool(household_meters(manager))


def energy_view(hass: HomeAssistant, manager: Any, *, statistics: bool = False) -> dict[str, Any]:
    """The home's meters for Entire Home, or why there are none.

    ``statistics`` adds Home Assistant's identifier of each, to read how much it counted.
    """
    if ENERGY_DOMAIN not in hass.config.components:
        return {"status": STATUS_NOT_ENABLED, "meters": []}
    meters = household_meters(manager)
    if meters is None:
        return {"status": STATUS_UNAVAILABLE, "meters": []}
    shown = []
    for meter in meters:
        name = meter.name
        available = True
        # A meter may be a statistic an integration imports, which has no entity.
        if valid_entity_id(meter.statistic):
            state = hass.states.get(meter.statistic)
            name = name or (state.name if state is not None else None)
            available = state is not None and state.state != STATE_UNAVAILABLE
        view = {"kind": meter.kind, "name": name, "available": available}
        shown.append(view | ({"statistic": meter.statistic} if statistics else {}))
    return {"status": STATUS_READY if shown else STATUS_NOT_SET_UP, "meters": shown}
