"""Room Environment: the Primary Authority each Place reads (#226 Slice 2; DL-62, DL-157).

Only the governed, available part is implemented here:

- **Temperature and Humidity of a Physical Place** use the native Area settings
  ``temperature_entity_id`` and ``humidity_entity_id``. Where set, that native setting
  *is* the Primary Authority (DL-157). BehavesWell stores no competing field and never
  writes the setting itself: a change goes through Home Assistant's own
  ``config/area_registry/update`` command, which requires an Administrator. This module
  only reads.
- **Candidates** are commissioned Devices & Capabilities resources: members of the
  Place's Temperature or Humidity vocabulary groups (DL-166, DL-169). A candidate is
  offered only where Home Assistant would accept it for the native setting: an
  available ``sensor`` whose device class matches the purpose. The current authority
  is always shown, and marked if it is unavailable. Nothing is averaged, and nothing is
  ever selected automatically (DL-62).
- **A Merged Place** has no native Area of its own. DL-157 leaves its environmental
  authority as BehavesWell configuration, which has no stored record yet, so each
  constituent Area's native source is shown with its Area named, and none is chosen on
  the Merged Place's behalf.

Every other Environmental Purpose (DL-60) has no Devices & Capabilities family and no
Primary Authority record yet; the panel lists those as awaiting a decision.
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


def area_environment(
    hass: HomeAssistant,
    area: ar.AreaEntry,
    groups: Iterable[VocabularyGroup],
    *,
    is_admin: bool,
    label: Callable[[str], str],
) -> dict[str, Any]:
    """A Physical Place's native Temperature and Humidity authorities.

    Administrators also receive the commissioned candidates; everyone else sees the
    authority only (Owner decision O3: minimized results).
    """
    groups = list(groups)
    purposes: dict[str, Any] = {}
    for purpose in NATIVE_PURPOSES:
        authority = _authority(area, purpose)
        detail: dict[str, Any] = {
            "authority": _source(hass, authority, label) if authority else None,
        }
        if detail["authority"] is not None:
            # A native authority outside Devices & Capabilities is kept, and marked as
            # needing commissioning (DL-170 J); nothing is rewritten.
            detail["authority"]["commissioned"] = any(
                group.capability == purpose and authority in group.entity_ids for group in groups
            )
        if is_admin:
            candidates: list[str] = []
            for group in groups:
                if group.capability != purpose:
                    continue
                for entity_id in group.entity_ids:
                    if (
                        entity_id not in candidates
                        and entity_capable(hass, entity_id, purpose)
                        and native_eligible(hass, purpose, entity_id)
                    ):
                        candidates.append(entity_id)
            detail["candidates"] = [_source(hass, e, label) for e in candidates]
        purposes[purpose] = detail
    return {"mode": "native", "can_change": is_admin, "purposes": purposes}


def merged_environment(
    hass: HomeAssistant, areas: Iterable[ar.AreaEntry], *, label: Callable[[str], str]
) -> dict[str, Any]:
    """A Merged Place: each constituent Area's native source, none chosen for it."""
    areas = list(areas)
    return {
        "mode": "merged",
        "can_change": False,
        "purposes": {
            purpose: {
                "constituents": [
                    {
                        "area_id": area.id,
                        "name": area.name,
                        "authority": (
                            _source(hass, authority, label)
                            if (authority := _authority(area, purpose))
                            else None
                        ),
                    }
                    for area in areas
                ]
            }
            for purpose in NATIVE_PURPOSES
        },
    }
