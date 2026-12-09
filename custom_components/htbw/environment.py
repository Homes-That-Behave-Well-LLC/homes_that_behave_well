"""Room Environment: a projection of commissioned sources (#226; DL-62, DL-157, DL-171).

Devices & Capabilities is the sole commissioning authority (DL-171). Room Environment
discovers nothing itself: each category's candidates are the Place's saved Devices &
Capabilities members of that capability. Zero: *Not configured*. One: that source, used
with no confirmation. Several: the household chooses where a Primary Authority can be
recorded; nothing is averaged and nothing is picked arbitrarily (DL-62).

- **Temperature and Humidity of a Physical Place** record the household's choice in the
  native Area settings ``temperature_entity_id`` and ``humidity_entity_id`` (DL-157). A
  native setting never populates the summary by itself, and BehavesWell never writes,
  clears, or rewrites it: a change goes through Home Assistant's own
  ``config/area_registry/update`` command, which requires an Administrator. Where the
  source in use differs from the native setting, both are reported and nothing changes.
- **Other environmental categories** and **a Merged Place** have no Primary Authority
  record yet: one commissioned source is shown; several are listed, none chosen.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.const import ATTR_DEVICE_CLASS, ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .vocabulary import VocabularyGroup, entity_capable

# Purpose -> the native Area field that holds its Primary Authority (DL-157). The
# purpose name is also the Devices & Capabilities capability and the sensor device class.
NATIVE_PURPOSES: dict[str, str] = {
    "temperature": "temperature_entity_id",
    "humidity": "humidity_entity_id",
}


def native_eligible(hass: HomeAssistant, purpose: str, entity_id: str) -> bool:
    """Whether Home Assistant would accept the entity for the purpose's Area setting now.

    Core checks the state's domain and device class; an unavailable source is never
    offered as a new choice.
    """
    state = hass.states.get(entity_id)
    return (
        state is not None
        and state.domain == "sensor"
        and state.attributes.get(ATTR_DEVICE_CLASS) == purpose
        and state.state != STATE_UNAVAILABLE
    )


def _source(hass: HomeAssistant, entity_id: str, label: Callable[[str], str]) -> dict[str, Any]:
    state = hass.states.get(entity_id)
    return {
        "id": entity_id,
        "label": label(entity_id),
        "exists": state is not None,
        "available": state is not None and state.state != STATE_UNAVAILABLE,
        "value": state.state if state is not None else None,
        "unit": state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state is not None else None,
    }


def _authority(area: ar.AreaEntry, purpose: str) -> str | None:
    value = getattr(area, NATIVE_PURPOSES[purpose], None)
    return value if isinstance(value, str) and value else None


# Environmental capabilities with no Primary Authority record yet (review §59).
OTHER_PURPOSES: tuple[str, ...] = (
    "dew_point",
    "illuminance",
    "carbon_dioxide",
    "carbon_monoxide",
    "voc",
    "formaldehyde",
    "ozone",
    "nitrogen_dioxide",
    "pm1",
    "pm25",
    "pm10",
    "noise",
    "pressure",
    "leak",
    "vibration",
    "occupancy",
    "airq_mold_index",
)


def commissioned_sources(
    hass: HomeAssistant, groups: Iterable[VocabularyGroup], purpose: str
) -> list[str]:
    """The Place's saved members of the purpose's capability that still qualify."""
    found: list[str] = []
    for group in groups:
        if group.capability != purpose:
            continue
        for entity_id in group.entity_ids:
            if entity_id not in found and entity_capable(hass, entity_id, purpose):
                found.append(entity_id)
    return found


def _others(
    hass: HomeAssistant, groups: list[VocabularyGroup], label: Callable[[str], str]
) -> dict[str, Any]:
    """Each other category with a commissioned source: its sources, one used if alone."""
    result: dict[str, Any] = {}
    for purpose in OTHER_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        if sources:
            result[purpose] = {
                "candidates": [_source(hass, e, label) for e in sources],
                "selected": sources[0] if len(sources) == 1 else None,
            }
    return result


def area_environment(
    hass: HomeAssistant,
    area: ar.AreaEntry,
    groups: Iterable[VocabularyGroup],
    *,
    is_admin: bool,
    label: Callable[[str], str],
) -> dict[str, Any]:
    """A Physical Place's Room Environment, derived from its commissioned sources.

    Everyone sees the source in use; administrators also receive every candidate and
    the native setting (Owner decision O3: minimized results).
    """
    groups = list(groups)
    purposes: dict[str, Any] = {}
    for purpose in NATIVE_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        native = _authority(area, purpose)
        if len(sources) == 1:
            selected: str | None = sources[0]
        else:
            selected = native if native in sources else None
        detail: dict[str, Any] = {
            "selected": _source(hass, selected, label) if selected else None,
            "count": len(sources),
        }
        if is_admin:
            detail["candidates"] = [
                {**_source(hass, e, label), "settable": native_eligible(hass, purpose, e)}
                for e in sources
            ]
            # The native setting is reported, never used to fill the summary by itself.
            detail["native"] = _source(hass, native, label) if native else None
        purposes[purpose] = detail
    return {
        "mode": "native",
        "can_change": is_admin,
        "purposes": purposes,
        "others": _others(hass, groups, label),
    }


def merged_environment(
    hass: HomeAssistant,
    groups: Iterable[VocabularyGroup],
    *,
    is_admin: bool,
    label: Callable[[str], str],
) -> dict[str, Any]:
    """A Merged Place: its commissioned sources; one is used, several await a decision."""
    groups = list(groups)
    purposes: dict[str, Any] = {}
    for purpose in NATIVE_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        purposes[purpose] = {
            "selected": _source(hass, sources[0], label) if len(sources) == 1 else None,
            "count": len(sources),
            **({"candidates": [_source(hass, e, label) for e in sources]} if is_admin else {}),
        }
    return {
        "mode": "merged",
        "can_change": False,
        "purposes": purposes,
        "others": _others(hass, groups, label),
    }
