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
from .room_config import (
    CONF_INTERFACE,
    CONF_PHYSICAL_REMOTE,
    CONF_PHYSICAL_REMOTE_DEVICES,
    CONF_SPOKEN_RESPONSE_OUTPUT,
    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES,
    CONF_VOICE_INPUT,
    CONF_VOICE_INPUT_DEVICES,
    FIELD_REFERENCES,
    current_by_field,
)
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


def _floor(hass: HomeAssistant, floor_id: str | None) -> fr.FloorEntry | None:
    return fr.async_get(hass).async_get_floor(floor_id) if floor_id is not None else None


def _place(hass: HomeAssistant, area: ar.AreaEntry) -> dict[str, Any]:
    """The native Area as Places shows it; read live, never copied (DL-31).

    ``floor_id`` is ``None`` when the Area has no Floor, or names a Floor that no longer
    exists; Places groups both under Unassigned. ``picture`` is the Area's own image
    path, served by Home Assistant's image upload view.
    """
    floor = _floor(hass, area.floor_id)
    return {
        "area_id": area.id,
        "name": area.name,
        "icon": area.icon,
        "picture": area.picture,
        "floor_id": floor.floor_id if floor else None,
        "floor": floor.name if floor else None,
    }


def list_places(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """Every native Area, with or without a Room, plus Rooms whose Area was removed.

    Floors and Areas keep the household's own order from Home Assistant's registries
    (the order Home Assistant's Areas page shows and its reorder commands set).
    """
    areas = list(ar.async_get(hass).async_list_areas())
    area_ids = {area.id for area in areas}
    places = []
    for area in areas:
        subentry = room_for_area(entry, area.id)
        places.append(
            {**_place(hass, area), "room": _room_summary(hass, subentry) if subentry else None}
        )
    floors = [
        {"floor_id": floor.floor_id, "name": floor.name, "level": floor.level}
        for floor in fr.async_get(hass).async_list_floors()
    ]
    stale = [
        {"area_id": subentry.unique_id, "name": subentry.title}
        for subentry in room_subentries(entry)
        if subentry.unique_id not in area_ids
    ]
    return {"floors": floors, "places": places, "stale_rooms": stale}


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


# The capability each Room field's candidates are filtered to, by native entity domain
# (spec SS4.1: voice input is "typically an assist_satellite", spoken response output
# "typically a media_player"; a physical remote is a remote, event, or button). For a
# device field, a device qualifies when it has an enabled entity in one of the domains.
# None: Home Assistant reports no native capability for it (an interface is any device
# with a native representation, SS4.1), so every device is a candidate.
#
# This narrows what Places offers; it never narrows what is accepted. Writes are still
# validated by the integration's own selectors (room_config.field_selector), and every
# current reference is always offered, so nothing Add Room accepts is lost here.
CANDIDATE_DOMAINS: dict[str, tuple[str, ...] | None] = {
    CONF_VOICE_INPUT: ("assist_satellite",),
    CONF_VOICE_INPUT_DEVICES: ("assist_satellite",),
    CONF_SPOKEN_RESPONSE_OUTPUT: ("media_player",),
    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES: ("media_player",),
    CONF_INTERFACE: None,
    CONF_PHYSICAL_REMOTE: ("remote", "event", "button"),
    CONF_PHYSICAL_REMOTE_DEVICES: None,
}


def _registry_pools(
    hass: HomeAssistant, area_ids: set[str]
) -> tuple[dict[str, bool], dict[str, tuple[bool, set[str]]]]:
    """Enabled, visible entities and enabled devices, with whether each is in the Areas.

    Entities: ``entity_id -> in_area`` (the entity's own Area, else its device's Area,
    Home Assistant's own rule). Devices: ``device_id -> (in_area, entity domains)``.
    """
    devices = dr.async_get(hass)
    device_info: dict[str, tuple[bool, set[str]]] = {
        device.id: (device.area_id in area_ids, set())
        for device in devices.devices
        if device.disabled_by is None
    }
    entities: dict[str, bool] = {}
    for entry in er.async_get(hass).entities.values():
        if entry.disabled_by is not None:
            continue
        domain = entry.entity_id.split(".", 1)[0]
        if entry.device_id in device_info:
            device_info[entry.device_id][1].add(domain)
        if entry.hidden_by is not None:
            continue
        area_id = entry.area_id
        if area_id is None and entry.device_id is not None:
            device = devices.async_get(entry.device_id)
            area_id = device.area_id if device else None
        entities[entry.entity_id] = area_id in area_ids
    return entities, device_info


def _candidates(
    hass: HomeAssistant, area_id: str, current: dict[str, list[str]]
) -> dict[str, list[dict[str, Any]]]:
    """Choices for each Room field, filtered to the field's capability.

    Every capable reference in Home Assistant is listed, each marked ``in_area``; the
    panel shows the Area's own by default and the rest under **Show all**. Current
    references are always included and marked ``selected``, wherever they are, so
    saving from Places never drops one.
    """
    entities, devices = _registry_pools(hass, {area_id})
    result: dict[str, list[dict[str, Any]]] = {}
    for field, (_, reference_type) in FIELD_REFERENCES.items():
        domains = CANDIDATE_DOMAINS[field]
        pool: dict[str, bool]
        if reference_type is ReferenceType.ENTITY_ID:
            pool = {
                entity_id: in_area
                for entity_id, in_area in entities.items()
                if domains is None or entity_id.split(".", 1)[0] in domains
            }
        else:
            pool = {
                device_id: in_area
                for device_id, (in_area, device_domains) in devices.items()
                if domains is None or device_domains.intersection(domains)
            }
        selected = current.get(field, [])
        ids = list(dict.fromkeys([*selected, *pool]))
        options = [
            {
                "id": reference_id,
                "label": _label(hass, reference_type, reference_id),
                "exists": reference_exists(hass, reference_type, reference_id),
                "selected": reference_id in selected,
                "in_area": pool.get(reference_id, False),
            }
            for reference_id in ids
        ]
        options.sort(key=lambda o: (not o["in_area"], str(o["label"]).casefold()))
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
        assignments: list[RoomInteractionFunctionAssignment] = []
        if subentry is not None and result["room"]["readable"]:
            assignments = load_assignments(subentry)
        current = current_by_field(assignments)
        # The form starts from the stored references in their stored order; every
        # field is present, empty where nothing is assigned.
        result["current"] = current
        result["candidates"] = _candidates(hass, area_id, current)
    return result
