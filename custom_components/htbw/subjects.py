"""Read-only discovery of BehavesWell Core subjects (Issue #226).

Home Assistant Areas are authoritative for Places (DL-09, DL-31). This module reads
the native area registry and the household configuration in ``htbw.household`` on every
request. It persists nothing and keeps no copy of the native registry. A Place is the
native Area; its BehavesWell Room, if any, is the Place record keyed by its ``area_id``.

Results are minimized (Owner decision O3). Every household user may read Place
summaries (name, icon, floor, whether a Room is configured, and how many references
each Interaction Function has). Only administrators receive the references
themselves and the candidates for editing them.

Room Interaction and Room Environment are projections of the saved Devices &
Capabilities assignments (DL-171): a role's candidates are the Place's commissioned
members that meet the role's own rule, and nothing else. Stored Room records are
historical configuration; they never add a candidate.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence, Set
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids

from .assets import CAPABILITY_ASSETS
from .capability_catalog import build_live, capability_scopes
from .commissioning import (
    Holder,
    MergedPlace,
    commissioning_counts,
    household_records,
    load_holder,
    merged_by_area,
    merged_floor,
    merged_places,
    merged_record,
    parse_merged,
    place_holders,
    place_record_for,
    place_records,
    union_current,
    union_function_names,
    union_groups,
)
from .const import (
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_UNIQUE_ID,
    MERGED_ID_PREFIX,
    InteractionFunction,
    ParticipationState,
    ReferenceType,
)
from .environment import area_environment, merged_environment
from .foundation import reference_exists
from .home_resources import NamedResources, owner_offers
from .interaction import ROLE_SOURCES, project_role, role_follows, role_together
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .person_setup import household_content
from .placement import entity_place, placements
from .room_config import FIELD_REFERENCES
from .room_proxies import proxies_in
from .storage import PlaceRecord
from .vocabulary import (
    CAPABILITIES,
    CATALOG,
    SCOPE_HOME,
    SCOPE_PLACE,
    VocabularyGroup,
    also_called_field,
    capability_definition,
    derived_capability,
    device_capable,
    device_exists,
    entity_available,
    entity_capable,
    entity_exists,
    entity_operations,
)


def household_entry(hass: HomeAssistant) -> HTBWConfigEntry | None:
    """The loaded household entry whose configuration can be read, or None.

    Configuration is read from ``htbw.household`` only once it loaded and verified (C1 to
    C9); otherwise there is nothing to show or change, and Places fails closed. A
    configuration change needs no reload, so Places keeps working while the household
    saves.
    """
    for entry in hass.config_entries.async_entries(DOMAIN):
        if (
            entry.unique_id == HOUSEHOLD_UNIQUE_ID
            and entry.version == HOUSEHOLD_ENTRY_VERSION
            and entry.disabled_by is None
            and entry.state is ConfigEntryState.LOADED
            and (stores := getattr(getattr(entry, "runtime_data", None), "stores", None))
            is not None
            and stores.household.readable
        ):
            return entry
    return None


def household_placements(entry: HTBWConfigEntry) -> dict[str, str]:
    """Where the household chose each capability belongs (DL-247)."""
    return placements(household_content(entry) or {})


def _room_groups(groups: list[VocabularyGroup], placed: Mapping[str, str]) -> list[VocabularyGroup]:
    """The groups a Room uses: not one the household placed elsewhere or ignores (DL-247)."""
    return [g for g in groups if placed.get(g.capability, SCOPE_PLACE) == SCOPE_PLACE]


def places_holding(
    hass: HomeAssistant, entry: HTBWConfigEntry, placed: Mapping[str, str]
) -> dict[str, list[str]]:
    """The Places that still have a capability set up that no Room has any more (DL-272).

    By capability, the Places' names. A Place whose stored data can't be read is left out.
    """
    used = {*CAPABILITIES, *room_capabilities(hass, placed)[0]}
    used -= {c for c, place in placed.items() if place != SCOPE_PLACE}
    return {c: names for c, names in _place_setups(hass, entry).items() if c not in used}


def places_using(
    hass: HomeAssistant, entry: HTBWConfigEntry, placed: Mapping[str, str]
) -> dict[str, list[str]]:
    """The Places that have each capability set up where it belongs, by name (DL-273)."""
    return {
        c: names
        for c, names in _place_setups(hass, entry).items()
        if placed.get(c, SCOPE_PLACE) == SCOPE_PLACE
    }


def _place_setups(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, list[str]]:
    areas = ar.async_get(hass)
    found: dict[str, set[str]] = {}
    for record in household_records(entry):
        try:
            groups = load_holder(record.key, record).groups
        except KeyError, TypeError, ValueError:
            continue
        area = areas.async_get_area(record.key)
        for group in groups:
            found.setdefault(group.capability, set()).add(area.name if area else record.title)
    return {c: sorted(names, key=str.casefold) for c, names in found.items()}


def places_calling(
    hass: HomeAssistant, entry: HTBWConfigEntry, device_id: str
) -> list[tuple[str, str]]:
    """What each Place calls a device, as (Place, name). A Place that can't be read is left out."""
    areas = ar.async_get(hass)
    found: set[tuple[str, str]] = set()
    for record in household_records(entry):
        try:
            groups = load_holder(record.key, record).groups
        except KeyError, TypeError, ValueError:
            continue
        area = areas.async_get_area(record.key)
        found.update(
            (area.name if area else record.title, group.name)
            for group in groups
            if device_id in group.device_ids
        )
    return sorted(found, key=lambda f: (f[0].casefold(), f[1].casefold()))


def room_for_area(entry: HTBWConfigEntry, area_id: str) -> PlaceRecord | None:
    """The Place record for an Area, if the household configured one."""
    return place_record_for(entry, area_id)


def _participating(
    assignments: list[RoomInteractionFunctionAssignment],
) -> list[RoomInteractionFunctionAssignment]:
    return [a for a in assignments if a.participation_state is ParticipationState.PARTICIPATING]


def _function_summary(
    hass: HomeAssistant, holders: list[Holder], placed: Mapping[str, str]
) -> dict[str, dict[str, Any]]:
    """Each role's derived state, with no identifiers (DL-171; Owner decision O3).

    ``count`` is 1 when the role has a resource in use, ``missing`` when that resource
    no longer exists, and ``choose`` when several are commissioned and none is chosen.
    """
    groups = _room_groups(union_groups(holders), placed)
    assignments = [a for holder in holders for a in holder.assignments]
    summary: dict[str, dict[str, Any]] = {}
    for function in ROLE_SOURCES:
        candidates, selected = project_role(hass, function, groups, assignments)
        missing = False
        if selected is not None:
            missing = not reference_exists(hass, FIELD_REFERENCES[selected[0]][1], selected[1])
        # Used together by one Room (DL-308): a choice like any other.
        both = role_together(hass, function, groups, assignments) if len(holders) == 1 else []
        if both:
            missing = any(not reference_exists(hass, FIELD_REFERENCES[f][1], r) for f, r in both)
        summary[function.value] = {
            "count": int(selected is not None or bool(both)),
            "missing": int(missing),
            "choose": selected is None and not both and len(candidates) > 1,
        }
        if role_follows(hass, function, groups, assignments):
            # Music uses the speaker for spoken answers until one is chosen for it (DL-314).
            spoken = summary[InteractionFunction.SPOKEN_RESPONSE_OUTPUT.value]
            summary[function.value] = {**spoken, "choose": False}
    return summary


def _room_summary(
    hass: HomeAssistant, holders: list[Holder] | None, placed: Mapping[str, str]
) -> dict[str, Any]:
    if holders is None:
        return {"configured": True, "readable": False, "functions": None}
    functions = _function_summary(hass, holders, placed)
    return {"configured": True, "readable": True, "functions": functions}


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
    record: PlaceRecord,
    merged: MergedPlace | None,
) -> dict[str, Any]:
    """A Merged Place as the Places list shows it (household users)."""
    if merged is None:
        return {
            "merged_id": record.key,
            "name": record.title,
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
    placed = household_placements(entry)
    places = []
    for area in areas:
        record = room_for_area(entry, area.id)
        holders = _area_holders(entry, area.id) if record else None
        merged = membership.get(area.id)
        places.append(
            {
                **_place(hass, area),
                "room": _room_summary(hass, holders, placed) if record else None,
                "commissioning": commissioning_counts(hass, holders) if holders else None,
                "merged_id": merged.merged_id if merged else None,
            }
        )
    floors = [
        {"floor_id": floor.floor_id, "name": floor.name, "level": floor.level}
        for floor in fr.async_get(hass).async_list_floors()
    ]
    stale = [
        {"area_id": record.key, "name": record.title}
        for record in place_records(entry)
        if record.key not in area_ids
    ]
    merged_list = [
        _merged_summary(hass, entry, record, merged) for record, merged in merged_places(entry)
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


def _area_name(hass: HomeAssistant, area_id: str | None) -> str | None:
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    return area.name if area is not None else None


def _entity_context(hass: HomeAssistant, entity_id: str) -> dict[str, str | None]:
    """The native Device and Area names shown beside a resource, as Home Assistant's
    pickers show them. Display only: the Area is the entity's own, else its device's
    (Core's rule); nothing here changes eligibility or scope."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        return {"device_name": None, "area_name": None}
    device = dr.async_get(hass).async_get(entry.device_id) if entry.device_id else None
    area_id = entry.area_id or (device.area_id if device is not None else None)
    return {
        "device_name": (device.name_by_user or device.name) if device is not None else None,
        "area_name": _area_name(hass, area_id),
    }


def _device_context(hass: HomeAssistant, device_id: str) -> dict[str, str | None]:
    device = dr.async_get(hass).async_get(device_id)
    return {"device_name": None, "area_name": _area_name(hass, device.area_id if device else None)}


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
    hass: HomeAssistant,
    area_ids: set[str],
    label_members: dict[str, set[str]],
    placed: Mapping[str, str] | None = None,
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

    ``placed`` is the household's own choice (DL-247): a capability it gave to Rooms is offered
    with everything that provides it, and one it gave to the Home or People, or ignores, is not.
    """
    placed = placed or {}
    entities, _ = _registry_pools(hass, area_ids)
    result: dict[str, list[dict[str, Any]]] = {}
    # Capabilities beyond the described Place ones (DL-242), each entity classified once.
    registry = er.async_get(hass)
    added, elsewhere = room_capabilities(hass, placed)
    derived = [c for c in added if c not in CATALOG]
    derived_of: dict[str, str | None] = {}
    if derived:
        for entity_id in entities:
            entry = registry.async_get(entity_id)
            if entry is None or (capability := derived_capability(hass, entry)) is None:
                continue
            # Only what belongs to a Room: the Home's and a Person's are set up elsewhere.
            if capability in placed or entity_place(hass, entry) == SCOPE_PLACE:
                derived_of[entity_id] = capability

    def _capable(entity_id: str, capability: str) -> bool:
        if capability in derived:
            return derived_of.get(entity_id) == capability
        return entity_capable(hass, entity_id, capability)

    for capability in (*CAPABILITIES, *added):
        if capability in elsewhere:
            continue
        definition = capability_definition(capability)
        if definition is not None and definition.is_device_family:
            found = _device_candidates(hass, capability, area_ids)
            # An Asset is offered where it belongs and nowhere else (DL-322).
            result[capability] = (
                [d for d in found if d["in_scope"]] if capability == CAPABILITY_ASSETS else found
            )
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
                **_entity_context(hass, entity_id),
            }
            for entity_id, area_id in entities.items()
            if _capable(entity_id, capability)
        ]
        options.sort(key=lambda o: (not o["in_scope"], str(o["label"]).casefold()))
        result[capability] = options
    return result


def room_capabilities(
    hass: HomeAssistant, placed: Mapping[str, str]
) -> tuple[tuple[str, ...], frozenset[str]]:
    """What Room Vocabulary offers besides ``CAPABILITIES``, and what it doesn't offer.

    Added: a capability the household gave to Rooms (DL-247), and a derived one with something
    in a Room (DL-246). Not offered: one the household gave to the Home or People, or ignores.
    """
    elsewhere = frozenset(c for c, place in placed.items() if place != SCOPE_PLACE)
    added = sorted(
        capability
        for capability, entry in build_live(hass).items()
        if capability not in CAPABILITIES
        and capability not in elsewhere
        and (capability in placed or (capability not in CATALOG and SCOPE_PLACE in entry.scopes))
    )
    return tuple(added), elsewhere


def owner_setup(
    hass: HomeAssistant,
    vocabulary: Sequence[NamedResources],
    placed: Mapping[str, str],
    taken: Set[str] | None,
    *,
    scope: str = SCOPE_HOME,
    permitted: Callable[[str], bool] = lambda capability: True,
    readable: Callable[[str], bool] = lambda identifier: True,
) -> dict[str, Any]:
    """The Home's or one Person's vocabulary, in the shape a Place's is given (DL-247).

    Each resource is named by Home Assistant's stable identifier. Everything offered belongs
    to this owner, so there is no other scope to show. ``taken`` is what belongs to somebody
    else: it is left out, and nothing says so. None offers nothing new: what is taken can't be
    read, or this account may not add. A capability that isn't ``permitted`` is not offered and
    what is held of it counts as unused; what isn't ``readable`` is not offered and is
    unavailable.
    """
    registry = er.async_get(hass)
    members = _label_members(hass)

    def _resource(identifier: str, capability: str) -> dict[str, Any]:
        entry = registry.entities.get_entry(identifier)
        if entry is None:
            if device_exists(hass, identifier):
                return _device_target(hass, identifier, capability)
            return {"id": identifier, "label": None, "exists": False, "available": False}
        entity_id = entry.entity_id
        return {
            "id": identifier,
            "entity_id": entity_id,
            "kind": "entity",
            "domain": entry.domain,
            "label": _entity_label(hass, entity_id),
            "exists": True,
            "available": entity_available(hass, entity_id),
            "operations": entity_operations(hass, entity_id, capability),
            "eligible": entity_capable(hass, entity_id, capability),
            **_entity_context(hass, entity_id),
        }

    capabilities: dict[str, list[dict[str, Any]]] = {}
    offers = {c: ids for c, ids in owner_offers(hass, placed, scope).items() if permitted(c)}
    for capability, identifiers in offers.items() if taken is not None else ():
        definition = capability_definition(capability)
        if definition is not None and definition.is_device_family:
            options = [
                o
                for o in _device_candidates(hass, capability, set())
                if capability != CAPABILITY_ASSETS or o["id"] in identifiers
            ]
        else:
            options = [_resource(identifier, capability) for identifier in identifiers]
            for option in options:
                option["labels"] = sorted(
                    label for label, held in members.items() if option["entity_id"] in held
                )
        options = [
            {**o, "in_scope": True}
            for o in options
            if o["id"] not in (taken or ()) and readable(o["id"])
        ]
        if options:
            capabilities[capability] = sorted(options, key=lambda o: str(o["label"]).casefold())

    def _still_owned(group: NamedResources) -> bool:
        # Kept as this owner's capability while Home Assistant has none of it to offer: the
        # household's choice, else its own scope, else what it named is only missing.
        if not permitted(group.capability):
            return False
        if group.capability in placed:
            return placed[group.capability] == scope
        if group.capability in offers or scope in capability_scopes(group.capability):
            return True
        return not any(
            registry.entities.get_entry(r) is not None or device_exists(hass, r)
            for r in group.resources
        )

    held = {group.capability for group in vocabulary if _still_owned(group)}
    shown = sorted({*capabilities, *held})
    return {
        "vocabulary": [
            {
                "name": group.name,
                "capability": group.capability,
                "targets": [
                    target if readable(r) else {**target, "available": False}
                    for r in group.resources
                    for target in (_resource(r, group.capability),)
                ],
                **also_called_field(group.also_called),
            }
            for group in vocabulary
        ],
        "capabilities": capabilities,
        "capability_ids": shown,
        "labels": _labels(hass, capabilities),
    }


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
            **_device_context(hass, device.id),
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
        **_device_context(hass, device_id),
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
                    **_entity_context(hass, entity_id),
                }
                for entity_id in group.entity_ids
            ]
            + [_device_target(hass, device_id, group.capability) for device_id in group.device_ids],
            **also_called_field(group.also_called),
        }
        for group in groups
    ]


def _interaction(
    hass: HomeAssistant, holders: list[Holder], placed: Mapping[str, str]
) -> dict[str, Any]:
    """Room Interaction for the panel: each role's projection (DL-171).

    ``candidates`` are the role's commissioned, role-eligible members; ``selected`` is
    the one in use (the only candidate, else the household's still-valid selection,
    else None: the household chooses). ``source`` names the Devices & Capabilities
    family the role draws from.
    """
    groups = _room_groups(union_groups(holders), placed)
    assignments = [a for holder in holders for a in holder.assignments]
    detail: dict[str, Any] = {}
    for function, source in ROLE_SOURCES.items():
        candidates, selected = project_role(hass, function, groups, assignments)
        detail[function.value] = {
            "candidates": [
                {
                    "field": field,
                    "id": ref,
                    "label": reference_label(hass, FIELD_REFERENCES[field][1], ref),
                    "exists": reference_exists(hass, FIELD_REFERENCES[field][1], ref),
                }
                for field, ref in candidates
            ],
            "selected": {"field": selected[0], "id": selected[1]} if selected else None,
            "source": {"capability": source.capability},
        }
        if role_follows(hass, function, groups, assignments):
            detail[function.value]["follows"] = InteractionFunction.SPOKEN_RESPONSE_OUTPUT.value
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
    hass: HomeAssistant,
    holders: list[Holder],
    area_ids: set[str],
    placed: Mapping[str, str],
    *,
    is_admin: bool,
) -> dict[str, Any]:
    """A Place's commissioned configuration: counts for everyone, detail for admins."""
    result: dict[str, Any] = {
        "functions": _function_summary(hass, holders, placed),
        "commissioning": commissioning_counts(hass, holders),
    }
    if is_admin:
        current = union_current(holders)
        capabilities = _capability_candidates(hass, area_ids, _label_members(hass), placed)
        result.update(
            references=_references(hass, holders),
            current=current,
            interaction=_interaction(hass, holders, placed),
            function_names=union_function_names(holders),
            vocabulary=_vocabulary_detail(hass, union_groups(holders)),
            capabilities=capabilities,
            capability_ids=list(capabilities),
            capability_kinds={
                capability: "device"
                if capability in CAPABILITIES and CAPABILITIES[capability].is_device_family
                else "entity"
                for capability in capabilities
            },
            labels=_labels(hass, capabilities),
        )
    return result


def get_place(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, *, is_admin: bool
) -> dict[str, Any] | None:
    """One Place, a Merged Place, or a stale Room whose Area was removed; else None."""
    if place_id.startswith(MERGED_ID_PREFIX):
        return _merged_place(hass, entry, place_id, is_admin=is_admin)
    area = ar.async_get(hass).async_get_area(place_id)
    record = room_for_area(entry, place_id)
    if area is None and record is None:
        return None
    merged = merged_by_area(entry).get(place_id)
    result: dict[str, Any] = {
        "kind": "area",
        "area_id": place_id,
        "area": _place(hass, area) if area else None,
        "stale": area is None,
        "name": area.name if area else record.title if record else place_id,
        "merged": {"merged_id": merged.merged_id, "name": merged.name} if merged else None,
        "room": None,
    }
    holders = _area_holders(entry, place_id)
    placed = household_placements(entry)
    if area is not None:
        # Room Environment (DL-157): the native Area's own settings, readable by everyone.
        result["environment"] = area_environment(
            hass,
            area,
            _room_groups(union_groups(holders), placed) if holders else [],
            is_admin=is_admin,
            label=lambda entity_id: _entity_label(hass, entity_id),
            authority=holders[0].authority if holders else None,
        )
        _add_proxies(hass, result, {place_id})
    if record is not None:
        result["room"] = {"configured": True, "readable": holders is not None}
    if holders is None:
        return result
    configuration = _configuration(
        hass, holders, {place_id}, placed, is_admin=is_admin and area is not None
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


def _add_proxies(hass: HomeAssistant, result: dict[str, Any], area_ids: Set[str]) -> None:
    """The Bluetooth proxies in the Place, where the home has any (DL-281)."""
    if (proxies := proxies_in(hass, area_ids)) is not None:
        result["environment"]["proxies"] = proxies


def _merged_place(
    hass: HomeAssistant, entry: HTBWConfigEntry, merged_id: str, *, is_admin: bool
) -> dict[str, Any] | None:
    record = merged_record(entry, merged_id)
    if record is None:
        return None
    summary = _merged_summary(
        hass, entry, record, next((m for r, m in merged_places(entry) if r is record), None)
    )
    result: dict[str, Any] = {
        "kind": "merged",
        "area_id": merged_id,
        "area": None,
        "stale": False,
        "name": record.title,
        "merged": summary,
        "room": {"configured": True, "readable": summary["readable"]},
    }
    if not summary["readable"]:
        return result
    merged = parse_merged(record)
    members, overlay = place_holders(hass, entry, merged)
    area_ids = {m["area_id"] for m in summary["members"] if m["exists"]}
    placed = household_placements(entry)
    result["environment"] = merged_environment(
        hass,
        _room_groups(union_groups([*members, overlay]), placed),
        is_admin=is_admin,
        label=lambda entity_id: _entity_label(hass, entity_id),
        authority=overlay.authority,
    )
    _add_proxies(hass, result, area_ids)
    configuration = _configuration(hass, [*members, overlay], area_ids, placed, is_admin=is_admin)
    result["room"]["functions"] = configuration.pop("functions")
    if "references" in configuration:
        result["room"]["references"] = configuration.pop("references")
    result["commissioning"] = configuration.pop("commissioning")
    if is_admin:
        result.update(configuration)
    return result
