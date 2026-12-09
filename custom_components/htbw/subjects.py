"""Read-only discovery of BehavesWell Core subjects (Issue #226).

Home Assistant Areas are authoritative for Places (DL-09, DL-31). This module reads
the native area registry and the household entry's existing Room subentries on every
request. It persists nothing and keeps no copy of either registry. A Place is the
native Area; its BehavesWell Room, if any, is the existing Room subentry whose
``unique_id`` is the ``area_id``.

Results are minimized (Owner decision O3). Every household user may read Place
summaries (name, icon, floor, whether a Room is configured, and how many references
each Interaction Function has). Only administrators receive the references
themselves and the candidates for editing them.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr

from .const import (
    DOMAIN,
    HOUSEHOLD_UNIQUE_ID,
    InteractionFunction,
    ParticipationState,
    ReferenceType,
)
from .foundation import reference_exists
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .room_config import FIELD_DOMAINS, FIELD_REFERENCES, current_by_field
from .storage import load_assignments, room_subentries

HOUSEHOLD_ENTRY_VERSION = 2


def household_entry(hass: HomeAssistant) -> HTBWConfigEntry | None:
    """The enabled household entry, in any load state.

    Room subentries are configuration, readable and writable whatever the entry's
    runtime state. Every Room change reloads the entry, and Places must keep working
    while that reload runs.
    """
    for entry in hass.config_entries.async_entries(DOMAIN):
        if (
            entry.unique_id == HOUSEHOLD_UNIQUE_ID
            and entry.version == HOUSEHOLD_ENTRY_VERSION
            and entry.disabled_by is None
        ):
            return entry
    return None


def room_for_area(entry: HTBWConfigEntry, area_id: str) -> ConfigSubentry | None:
    """The existing Room subentry for an Area (``unique_id == area_id``), if any."""
    return next((s for s in room_subentries(entry) if s.unique_id == area_id), None)


def _participating(
    assignments: list[RoomInteractionFunctionAssignment],
) -> list[RoomInteractionFunctionAssignment]:
    return [a for a in assignments if a.participation_state is ParticipationState.PARTICIPATING]


def _function_summary(
    hass: HomeAssistant, assignments: list[RoomInteractionFunctionAssignment]
) -> dict[str, dict[str, int]]:
    """References and missing references per Interaction Function (no identifiers)."""
    summary = {function.value: {"count": 0, "missing": 0} for function in InteractionFunction}
    for assignment in _participating(assignments):
        item = summary[assignment.function.value]
        item["count"] += 1
        if not reference_exists(hass, assignment.reference_type, assignment.reference_id):
            item["missing"] += 1
    return summary


def _room_summary(hass: HomeAssistant, subentry: ConfigSubentry) -> dict[str, Any]:
    try:
        assignments = load_assignments(subentry)
    except KeyError, TypeError, ValueError:
        return {"configured": True, "readable": False, "functions": None}
    return {
        "configured": True,
        "readable": True,
        "functions": _function_summary(hass, assignments),
    }


def _floor_name(hass: HomeAssistant, floor_id: str | None) -> str | None:
    if floor_id is None:
        return None
    floor = fr.async_get(hass).async_get_floor(floor_id)
    return floor.name if floor else None


def _place(hass: HomeAssistant, area: ar.AreaEntry) -> dict[str, Any]:
    return {
        "area_id": area.id,
        "name": area.name,
        "icon": area.icon,
        "floor": _floor_name(hass, area.floor_id),
    }


def list_places(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """Every native Area, with or without a Room, plus Rooms whose Area was removed."""
    areas = ar.async_get(hass).async_list_areas()
    area_ids = {area.id for area in areas}
    places = []
    for area in sorted(areas, key=lambda a: a.name.casefold()):
        subentry = room_for_area(entry, area.id)
        places.append(
            {**_place(hass, area), "room": _room_summary(hass, subentry) if subentry else None}
        )
    stale = [
        {"area_id": subentry.unique_id, "name": subentry.title}
        for subentry in room_subentries(entry)
        if subentry.unique_id not in area_ids
    ]
    return {"places": places, "stale_rooms": stale}


def _entity_label(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    if state is not None and state.name:
        return state.name
    entity = er.async_get(hass).async_get(entity_id)
    if entity is not None:
        return entity.name or entity.original_name or entity_id
    return entity_id


def _device_label(hass: HomeAssistant, device_id: str) -> str:
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return device_id
    return device.name_by_user or device.name or device_id


def _label(hass: HomeAssistant, reference_type: ReferenceType, reference_id: str) -> str:
    if reference_type is ReferenceType.ENTITY_ID:
        return _entity_label(hass, reference_id)
    return _device_label(hass, reference_id)


def _area_entity_ids(hass: HomeAssistant, area_id: str) -> list[str]:
    """Enabled entities in the Area: directly, or through a device in the Area."""
    entities = er.async_get(hass)
    found = [e.entity_id for e in er.async_entries_for_area(entities, area_id)]
    for device in dr.async_entries_for_area(dr.async_get(hass), area_id):
        found.extend(
            e.entity_id
            for e in er.async_entries_for_device(entities, device.id)
            if e.area_id is None
        )
    return [
        entity_id
        for entity_id in dict.fromkeys(found)
        if (entry := entities.async_get(entity_id)) is not None and entry.disabled_by is None
    ]


def _area_device_ids(hass: HomeAssistant, area_id: str) -> list[str]:
    return [
        device.id
        for device in dr.async_entries_for_area(dr.async_get(hass), area_id)
        if device.disabled_by is None
    ]


def _candidates(
    hass: HomeAssistant, area_id: str, current: dict[str, list[str]]
) -> dict[str, list[dict[str, Any]]]:
    """Choices for each Room field: the Area's own references plus every current one.

    Current references are always included, even outside the Area, so saving from
    Places never drops a reference the form could not otherwise show.
    """
    entity_ids = _area_entity_ids(hass, area_id)
    device_ids = _area_device_ids(hass, area_id)
    result: dict[str, list[dict[str, Any]]] = {}
    for field, (_, reference_type) in FIELD_REFERENCES.items():
        if reference_type is ReferenceType.ENTITY_ID:
            domains = FIELD_DOMAINS[field]
            pool = [e for e in entity_ids if domains is None or e.split(".", 1)[0] in domains]
        else:
            pool = list(device_ids)
        ids = list(dict.fromkeys([*current.get(field, []), *pool]))
        options = [
            {
                "id": reference_id,
                "label": _label(hass, reference_type, reference_id),
                "exists": reference_exists(hass, reference_type, reference_id),
                "selected": reference_id in current.get(field, []),
            }
            for reference_id in ids
        ]
        options.sort(key=lambda o: (not o["selected"], str(o["label"]).casefold()))
        result[field] = options
    return result


def _room_detail(
    hass: HomeAssistant, subentry: ConfigSubentry, *, is_admin: bool
) -> dict[str, Any]:
    detail = _room_summary(hass, subentry)
    if not detail["readable"] or not is_admin:
        return detail
    assignments = load_assignments(subentry)
    detail["references"] = [
        {
            "function": a.function.value,
            "reference_type": a.reference_type.value,
            "reference_id": a.reference_id,
            "label": _label(hass, a.reference_type, a.reference_id),
            "exists": reference_exists(hass, a.reference_type, a.reference_id),
        }
        for a in _participating(assignments)
    ]
    return detail


def get_place(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str, *, is_admin: bool
) -> dict[str, Any] | None:
    """One Place, or a stale Room whose Area was removed; None when neither exists."""
    area = ar.async_get(hass).async_get_area(area_id)
    subentry = room_for_area(entry, area_id)
    if area is None and subentry is None:
        return None
    result: dict[str, Any] = {
        "area_id": area_id,
        "area": _place(hass, area) if area else None,
        "stale": area is None,
        "name": area.name if area else subentry.title if subentry else area_id,
        "room": _room_detail(hass, subentry, is_admin=is_admin) if subentry else None,
    }
    if is_admin and area is not None:
        current: dict[str, list[str]] = {}
        if subentry is not None and result["room"]["readable"]:
            current = current_by_field(load_assignments(subentry))
        result["candidates"] = _candidates(hass, area_id, current)
    return result
