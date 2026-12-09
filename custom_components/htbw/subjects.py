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

Room Interaction offers only commissioned resources (DL-169): a role's candidates are
the Place's Devices & Capabilities members that meet the role's own rule, and its
default is resolved from the stored records (``interaction``).
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids

from .commissioning import (
    Holder,
    MergedPlace,
    commissioning_counts,
    load_holder,
    merged_by_area,
    merged_floor,
    merged_places,
    merged_subentry,
    parse_merged,
    place_holders,
    union_current,
    union_function_names,
    union_groups,
)
from .completeness import adoption, commissioned, dependency_detail
from .const import (
    DOMAIN,
    HOUSEHOLD_UNIQUE_ID,
    MERGED_ID_PREFIX,
    InteractionFunction,
    ParticipationState,
    ReferenceType,
)
from .environment import area_environment, merged_environment
from .foundation import reference_exists
from .interaction import ROLE_SOURCES, interaction_detail
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .room_config import FIELD_REFERENCES
from .storage import load_assignments, room_subentries
from .vocabulary import (
    CAPABILITIES,
    VocabularyGroup,
    device_capable,
    device_exists,
    entity_available,
    entity_capable,
    entity_exists,
    entity_operations,
)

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


def _area_holders(entry: HTBWConfigEntry, area_id: str) -> list[Holder] | None:
    """The Area's Room as a holder list; None when its stored data cannot be read."""
    try:
        return [load_holder(area_id, room_for_area(entry, area_id))]
    except KeyError, TypeError, ValueError:
        return None


def _merged_summary(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    subentry: ConfigSubentry,
    merged: MergedPlace | None,
) -> dict[str, Any]:
    """A Merged Place as the Places list shows it (household users)."""
    if merged is None:
        return {
            "merged_id": subentry.unique_id,
            "name": subentry.title,
            "readable": False,
            "floor_id": None,
            "floor": None,
            "members": [],
            "attention": [],
            "commissioning": None,
        }
    areas = ar.async_get(hass)
    floor_id, attention = merged_floor(hass, merged.area_ids)
    floor = _floor(hass, floor_id)
    members = [
        {"area_id": area_id, "name": area.name if area else None, "exists": area is not None}
        for area_id in merged.area_ids
        for area in (areas.async_get_area(area_id),)
    ]
    try:
        holders, overlay = place_holders(hass, entry, merged)
        counts: dict[str, int] | None = commissioning_counts(hass, [*holders, overlay])
    except KeyError, TypeError, ValueError:
        counts = None
    return {
        "merged_id": merged.merged_id,
        "name": merged.name,
        "readable": counts is not None,
        "floor_id": floor.floor_id if floor else None,
        "floor": floor.name if floor else None,
        "members": members,
        "attention": attention,
        "commissioning": counts,
    }


def list_places(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """Every native Area, every Merged Place, plus Rooms whose Area was removed.

    Floors and Areas keep the household's own order from Home Assistant's registries
    (the order Home Assistant's Areas page shows and its reorder commands set). A member
    Area carries its ``merged_id``; the panel shows its Merged Place card instead.
    """
    areas = list(ar.async_get(hass).async_list_areas())
    area_ids = {area.id for area in areas}
    membership = merged_by_area(entry)
    places = []
    for area in areas:
        subentry = room_for_area(entry, area.id)
        holders = _area_holders(entry, area.id) if subentry else None
        merged = membership.get(area.id)
        places.append(
            {
                **_place(hass, area),
                "room": _room_summary(hass, subentry) if subentry else None,
                "commissioning": commissioning_counts(hass, holders) if holders else None,
                "merged_id": merged.merged_id if merged else None,
            }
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
    merged_list = [
        _merged_summary(hass, entry, subentry, merged) for subentry, merged in merged_places(entry)
    ]
    return {"floors": floors, "places": places, "merged_places": merged_list, "stale_rooms": stale}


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


def reference_label(hass: HomeAssistant, reference_type: ReferenceType, reference_id: str) -> str:
    if reference_type is ReferenceType.ENTITY_ID:
        return _entity_label(hass, reference_id)
    return _device_label(hass, reference_id)


def _registry_pools(
    hass: HomeAssistant, area_ids: set[str]
) -> tuple[dict[str, str | None], dict[str, tuple[bool, set[str]]]]:
    """Enabled, visible entities with their Area, and enabled devices.

    Entities: ``entity_id -> area_id`` (the entity's own Area, else its device's Area,
    Home Assistant's own rule; ``None`` when neither has one). Devices:
    ``device_id -> (in_area, entity domains)``.
    """
    devices = dr.async_get(hass)
    device_info: dict[str, tuple[bool, set[str]]] = {
        device.id: (device.area_id in area_ids, set())
        for device in devices.devices
        if device.disabled_by is None
    }
    entities: dict[str, str | None] = {}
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
        entities[entry.entity_id] = area_id
    return entities, device_info


def _label_members(hass: HomeAssistant) -> dict[str, set[str]]:
    """Each Home Assistant Label's entities, expanded exactly as Core expands a target.

    Core's own target resolution (``helpers.target``) includes an entity a Label tags
    directly, the entities of a device it tags, and those in an Area it tags. Reusing
    it keeps the panel's Label filter identical to what the Label means everywhere
    else in Home Assistant. The Label registry stays the only source; nothing is kept.
    """
    members: dict[str, set[str]] = {}
    for label in lr.async_get(hass).async_list_labels():
        selected = async_extract_referenced_entity_ids(
            hass, TargetSelection({"label_id": [label.label_id]})
        )
        members[label.label_id] = selected.referenced | selected.indirectly_referenced
    return members


def _capability_candidates(
    hass: HomeAssistant, area_ids: set[str], label_members: dict[str, set[str]]
) -> dict[str, list[dict[str, Any]]]:
    """Every enabled, visible entity Home Assistant reports for each capability.

    The one eligibility model (DL-163, DL-164) for both the capability selector and the
    resource selectors: a capability is offered only where it has a candidate, and a
    candidate is offered only for a capability it has. The capability list is global
    (DL-170 B): every capability with a candidate anywhere in Home Assistant.
    ``in_scope`` marks a resource selector's default scope: this Place's Area(s), the
    same rule for every capability and integration (DL-170 F); **Show all** adds every
    other Area and resources with no Area. ``labels`` lists the Home Assistant
    Labels that tag the resource, for the optional Label filter. An empty list means
    no installed and configured integration provides the capability.
    """
    entities, _ = _registry_pools(hass, area_ids)
    result: dict[str, list[dict[str, Any]]] = {}
    for capability, definition in CAPABILITIES.items():
        if definition.is_device_family:
            result[capability] = _device_candidates(hass, capability, area_ids)
            continue
        options = [
            {
                "id": entity_id,
                "kind": "entity",
                "domain": entity_id.split(".", 1)[0],
                "label": _entity_label(hass, entity_id),
                "in_area": area_id in area_ids,
                "in_scope": area_id in area_ids,
                "exists": True,
                "available": entity_available(hass, entity_id),
                "operations": entity_operations(hass, entity_id, capability),
                "labels": sorted(
                    label_id for label_id, members in label_members.items() if entity_id in members
                ),
            }
            for entity_id, area_id in entities.items()
            if entity_capable(hass, entity_id, capability)
        ]
        options.sort(key=lambda o: (not o["in_scope"], str(o["label"]).casefold()))
        result[capability] = options
    return result


def _device_labels(hass: HomeAssistant, device: dr.DeviceEntry) -> list[str]:
    """The Labels that tag a device, directly or through its Area (Core's target rule)."""
    labels = set(device.labels)
    if device.area_id and (area := ar.async_get(hass).async_get_area(device.area_id)):
        labels |= area.labels
    return sorted(labels)


def _device_candidates(
    hass: HomeAssistant, capability: str, area_ids: set[str]
) -> list[dict[str, Any]]:
    """A device family's candidates: enabled devices its governed rule admits (DL-169).

    Only devices whose own integration is one the family names qualify (for Interface:
    the Home Assistant Companion App or Fully Kiosk Browser), never arbitrary devices.
    """
    options = [
        {
            "id": device.id,
            "kind": "device",
            "domain": None,
            "label": _device_label(hass, device.id),
            "in_area": device.area_id in area_ids,
            "in_scope": device.area_id in area_ids,
            "exists": True,
            "available": True,
            "operations": [],
            "labels": _device_labels(hass, device),
        }
        for device in dr.async_get(hass).devices
        if device_capable(hass, device.id, capability)
    ]
    options.sort(key=lambda o: (not o["in_scope"], str(o["label"]).casefold()))
    return options


def _labels(
    hass: HomeAssistant, capabilities: dict[str, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    """The Home Assistant Labels tagging at least one candidate, by name."""
    used = {
        label_id for options in capabilities.values() for o in options for label_id in o["labels"]
    }
    registry = lr.async_get(hass)
    labels = [
        {"label_id": label.label_id, "name": label.name, "color": label.color, "icon": label.icon}
        for label in registry.async_list_labels()
        if label.label_id in used
    ]
    return sorted(labels, key=lambda label: str(label["name"]).casefold())


def _device_target(hass: HomeAssistant, device_id: str, capability: str) -> dict[str, Any]:
    exists = device_exists(hass, device_id)
    return {
        "id": device_id,
        "kind": "device",
        "label": _device_label(hass, device_id),
        "exists": exists,
        "available": exists,
        "operations": [],
        "eligible": device_capable(hass, device_id, capability),
    }


def _vocabulary_detail(hass: HomeAssistant, groups: list[VocabularyGroup]) -> list[dict[str, Any]]:
    return [
        {
            "name": group.name,
            "capability": group.capability,
            "targets": [
                {
                    "id": entity_id,
                    "kind": "entity",
                    "label": _entity_label(hass, entity_id),
                    "exists": entity_exists(hass, entity_id),
                    "available": entity_available(hass, entity_id),
                    "operations": entity_operations(hass, entity_id, group.capability),
                    # Kept, never removed, when no longer eligible (for example a switch
                    # saved before the DL-164 correction); the panel marks it.
                    "eligible": entity_capable(hass, entity_id, group.capability),
                }
                for entity_id in group.entity_ids
            ]
            + [_device_target(hass, device_id, group.capability) for device_id in group.device_ids],
        }
        for group in groups
    ]


def _interaction(hass: HomeAssistant, holders: list[Holder]) -> dict[str, Any]:
    """Room Interaction for the panel: each role's records, default and source (DL-169).

    ``records`` are the role's participating stored records, with ``is_default`` when
    the household confirmed it; ``default`` is resolved from the records (one marked
    reference, else the single legacy record, else none: the household chooses).
    ``source`` names the Devices & Capabilities family and the Room fields the role
    draws from, and the entity domains it accepts.
    """
    assignments = [a for holder in holders for a in holder.assignments]
    detail = interaction_detail(assignments)
    # A stored record outside Devices & Capabilities is kept and marked (DL-170 J).
    saved = commissioned(union_groups(holders))
    for function, source in ROLE_SOURCES.items():
        records: dict[tuple[str, str], dict[str, Any]] = {}
        for a in _participating(assignments):
            if a.function is not function:
                continue
            field = next(
                f for f, pair in FIELD_REFERENCES.items() if pair == (function, a.reference_type)
            )
            record = records.setdefault(
                (field, a.reference_id),
                {
                    "field": field,
                    "id": a.reference_id,
                    "label": reference_label(hass, a.reference_type, a.reference_id),
                    "exists": reference_exists(hass, a.reference_type, a.reference_id),
                    "is_default": False,
                    "commissioned": a.reference_id in saved.get(source.capability, set()),
                },
            )
            record["is_default"] = record["is_default"] or a.is_default
        detail[function.value].update(
            records=list(records.values()),
            source={
                "capability": source.capability,
                "entity_field": source.entity_field,
                "device_field": source.device_field,
                "domains": list(source.domains) if source.domains is not None else None,
            },
        )
    return detail


def _references(hass: HomeAssistant, holders: list[Holder]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str]] = set()
    references = []
    for holder in holders:
        for a in _participating(holder.assignments):
            key = (a.function.value, a.reference_type.value, a.reference_id)
            if key in seen:
                continue
            seen.add(key)
            references.append(
                {
                    "function": a.function.value,
                    "reference_type": a.reference_type.value,
                    "reference_id": a.reference_id,
                    "label": reference_label(hass, a.reference_type, a.reference_id),
                    "exists": reference_exists(hass, a.reference_type, a.reference_id),
                }
            )
    return references


def _configuration(
    hass: HomeAssistant, holders: list[Holder], area_ids: set[str], *, is_admin: bool
) -> dict[str, Any]:
    """A Place's commissioned configuration: counts for everyone, detail for admins."""
    assignments = [a for holder in holders for a in holder.assignments]
    result: dict[str, Any] = {
        "functions": _function_summary(hass, _unique_assignments(assignments)),
        "commissioning": commissioning_counts(hass, holders),
    }
    if is_admin:
        current = union_current(holders)
        capabilities = _capability_candidates(hass, area_ids, _label_members(hass))
        result.update(
            references=_references(hass, holders),
            current=current,
            interaction=_interaction(hass, holders),
            adoption=adoption(hass, holders, union_groups(holders)),
            dependencies=dependency_detail(hass, holders),
            function_names=union_function_names(holders),
            vocabulary=_vocabulary_detail(hass, union_groups(holders)),
            capabilities=capabilities,
            capability_ids=list(CAPABILITIES),
            capability_kinds={
                capability: "device" if definition.is_device_family else "entity"
                for capability, definition in CAPABILITIES.items()
            },
            labels=_labels(hass, capabilities),
        )
    return result


def _unique_assignments(
    assignments: list[RoomInteractionFunctionAssignment],
) -> list[RoomInteractionFunctionAssignment]:
    seen: set[tuple[str, str, str, str]] = set()
    unique = []
    for a in assignments:
        key = (a.function.value, a.reference_type.value, a.reference_id, a.participation_state)
        if key not in seen:
            seen.add(key)
            unique.append(a)
    return unique


def get_place(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, *, is_admin: bool
) -> dict[str, Any] | None:
    """One Place, a Merged Place, or a stale Room whose Area was removed; else None."""
    if place_id.startswith(MERGED_ID_PREFIX):
        return _merged_place(hass, entry, place_id, is_admin=is_admin)
    area = ar.async_get(hass).async_get_area(place_id)
    subentry = room_for_area(entry, place_id)
    if area is None and subentry is None:
        return None
    merged = merged_by_area(entry).get(place_id)
    result: dict[str, Any] = {
        "kind": "area",
        "area_id": place_id,
        "area": _place(hass, area) if area else None,
        "stale": area is None,
        "name": area.name if area else subentry.title if subentry else place_id,
        "merged": {"merged_id": merged.merged_id, "name": merged.name} if merged else None,
        "room": None,
    }
    holders = _area_holders(entry, place_id)
    if area is not None:
        # Room Environment (DL-157): the native Area's own settings, readable by everyone.
        result["environment"] = area_environment(
            hass,
            area,
            union_groups(holders) if holders else [],
            is_admin=is_admin,
            label=lambda entity_id: _entity_label(hass, entity_id),
        )
    if subentry is not None:
        result["room"] = {"configured": True, "readable": holders is not None}
    if holders is None:
        return result
    configuration = _configuration(
        hass, holders, {place_id}, is_admin=is_admin and area is not None
    )
    if result["room"] is not None:
        result["room"]["functions"] = configuration.pop("functions")
        if "references" in configuration:
            result["room"]["references"] = configuration.pop("references")
        result["commissioning"] = configuration.pop("commissioning")
    else:
        configuration.pop("functions")
        configuration.pop("references", None)
        configuration.pop("commissioning")
    if is_admin and area is not None:
        # The form starts from the stored references in their stored order; every
        # field is present, empty where nothing is assigned.
        result.update(configuration)
    return result


def _merged_place(
    hass: HomeAssistant, entry: HTBWConfigEntry, merged_id: str, *, is_admin: bool
) -> dict[str, Any] | None:
    subentry = merged_subentry(entry, merged_id)
    if subentry is None:
        return None
    summary = _merged_summary(
        hass, entry, subentry, next((m for s, m in merged_places(entry) if s is subentry), None)
    )
    result: dict[str, Any] = {
        "kind": "merged",
        "area_id": merged_id,
        "area": None,
        "stale": False,
        "name": subentry.title,
        "merged": summary,
        "room": {"configured": True, "readable": summary["readable"]},
    }
    if not summary["readable"]:
        return result
    merged = parse_merged(subentry)
    members, overlay = place_holders(hass, entry, merged)
    area_ids = {m["area_id"] for m in summary["members"] if m["exists"]}
    registry = ar.async_get(hass)
    result["environment"] = merged_environment(
        hass,
        [
            area
            for m in summary["members"]
            if m["exists"] and (area := registry.async_get_area(m["area_id"])) is not None
        ],
        label=lambda entity_id: _entity_label(hass, entity_id),
    )
    configuration = _configuration(hass, [*members, overlay], area_ids, is_admin=is_admin)
    result["room"]["functions"] = configuration.pop("functions")
    if "references" in configuration:
        result["room"]["references"] = configuration.pop("references")
    result["commissioning"] = configuration.pop("commissioning")
    if is_admin:
        result.update(configuration)
    return result
