"""Place commissioning: Merged Places, vocabulary, and lossless writes (#226; DL-162, DL-163).

A **Merged Place** is the DL-159 Merged Room overlay presented as a Place: a stable
BehavesWell identity, a household name, and references to native Area IDs, stored as
one Merged Place record in ``htbw.household`` (DEC-03, DL-191; ``storage.py``). It is
never a Home Assistant Area, and its Floor is read live from its members, never stored
(DL-125 §9).

**Ownership (DL-162).** Each member Area keeps its own Room configuration. A
configuration saved through a Merged Place is distributed, never moved into the overlay
wholesale: an item already stored somewhere stays exactly where it is; a newly added
resource whose native Area is a member is stored in that member's Room (the Place
record is created only then, by that household save); anything else -- a resource in
another Area, with no Area, or a household name for a function -- is held by the overlay.
Unmerging therefore leaves Area-bound configuration where it already is, replicates
overlay names, and asks the household where each overlay-held item goes. Nothing is
guessed and nothing is discarded; every write is validated in full first and committed
as one unit: this module plans the record changes, and ``household.py`` commits them with
one verified write to ``htbw.household`` (CR-2).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr

from .const import (
    CONF_AREA_IDS,
    CONF_ASSIGNMENTS,
    CONF_FUNCTION_NAMES,
    CONF_ROOM_ID,
    CONF_VOCABULARY,
    MERGED_ID_PREFIX,
    RECORD_MERGED,
    RECORD_PLACE,
    InteractionFunction,
    ReferenceType,
)
from .environment import CONF_ENVIRONMENT_AUTHORITY, load_authority, plan_authority
from .foundation import reference_exists
from .interaction import DefaultChoice, apply_defaults, clear_stale_defaults
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .room_config import FIELD_REFERENCES, assignments_from_selections, current_by_field
from .storage import PlaceRecord, RecordChange, new_place_id, parse_assignments, put, remove
from .vocabulary import (
    NAME_MAX_LENGTH,
    VocabularyGroup,
    load_function_names,
    load_groups,
    normalize_name,
)

DESTINATION_ALL = "all"


class CommissioningError(ValueError):
    """A write that cannot be made as asked; ``code`` names the problem."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Keep the problem code; the detail is for logs only, never shown."""
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


# --- Stored configuration --------------------------------------------------------------


def household_records(entry: HTBWConfigEntry) -> list[PlaceRecord]:
    """The household configuration as last verified in ``htbw.household``.

    Empty while the entry is not loaded: configuration that cannot be read is never
    guessed (fail closed).
    """
    runtime = getattr(entry, "runtime_data", None)
    records: list[PlaceRecord] = getattr(runtime, "records", None) or []
    return records


def place_records(entry: HTBWConfigEntry) -> list[PlaceRecord]:
    """Every Place record (one native Area's configuration each)."""
    return [r for r in household_records(entry) if r.kind == RECORD_PLACE]


def merged_records(entry: HTBWConfigEntry) -> list[PlaceRecord]:
    """Every Merged Place record (DL-162)."""
    return [r for r in household_records(entry) if r.kind == RECORD_MERGED]


def place_record_for(entry: HTBWConfigEntry, area_id: str) -> PlaceRecord | None:
    """The Place record for an Area, if the household configured one."""
    return next((r for r in place_records(entry) if r.key == area_id), None)


# --- Stored configuration holders ------------------------------------------------------


@dataclass
class Holder:
    """One stored configuration: a member Area's Room, or a Merged Place's overlay."""

    key: str  # The area_id of a Room, or the merged id of an overlay.
    room_id: str  # The room_id its assignment records carry.
    record: PlaceRecord | None
    assignments: list[RoomInteractionFunctionAssignment] = field(default_factory=list)
    groups: list[VocabularyGroup] = field(default_factory=list)
    function_names: dict[str, str] = field(default_factory=dict)
    # The Place's Primary Authority record (DEC-13, DL-217): {purpose: entity_id}.
    authority: dict[str, str] = field(default_factory=dict)

    @property
    def is_overlay(self) -> bool:
        """True for a Merged Place's own configuration."""
        return self.key.startswith(MERGED_ID_PREFIX)


def load_holder(key: str, record: PlaceRecord | None) -> Holder:
    """A holder from its record (or an empty one); raises on malformed stored data."""
    if record is None:
        return Holder(key=key, room_id=key, record=None)
    data = record.data
    room_id = key if record.is_merged else data[CONF_ROOM_ID]
    if not isinstance(room_id, str):
        raise TypeError("room_id must be text")
    return Holder(
        key=key,
        room_id=room_id,
        record=record,
        assignments=parse_assignments(data),
        groups=load_groups(data),
        function_names=load_function_names(data),
        authority=load_authority(data, merged=record.is_merged),
    )


def holder_data(holder: Holder) -> dict[str, Any]:
    """The holder's record data, keeping every other stored key.

    The vocabulary keys are written only when they hold something or were already
    stored, so a Room the household never named anything in keeps its exact data.
    """
    data = dict(holder.record.data) if holder.record is not None else {}
    if not holder.is_overlay:
        data[CONF_ROOM_ID] = holder.room_id
    data[CONF_ASSIGNMENTS] = [a.to_dict() for a in holder.assignments]
    for key, value in (
        (CONF_VOCABULARY, [g.to_dict() for g in holder.groups]),
        (CONF_FUNCTION_NAMES, dict(holder.function_names)),
        (CONF_ENVIRONMENT_AUTHORITY, dict(holder.authority)),
    ):
        if value or key in data:
            data[key] = value
    return data


# --- Merged Places ---------------------------------------------------------------------


@dataclass(frozen=True)
class MergedPlace:
    """A parsed Merged Place record."""

    record: PlaceRecord
    merged_id: str
    name: str
    area_ids: tuple[str, ...]


def parse_merged(record: PlaceRecord) -> MergedPlace:
    """Parse a Merged Place record; raises on malformed stored data."""
    if not record.is_merged:
        raise TypeError("Not a Merged Place record")
    area_ids = record.data[CONF_AREA_IDS]
    if not isinstance(area_ids, list) or not all(isinstance(a, str) for a in area_ids):
        raise TypeError("area_ids must be a list of text")
    return MergedPlace(
        record=record,
        merged_id=record.key,
        name=record.title,
        area_ids=tuple(area_ids),
    )


def merged_places(entry: HTBWConfigEntry) -> list[tuple[PlaceRecord, MergedPlace | None]]:
    """Every Merged Place record, parsed, or None where its stored data is invalid."""
    result: list[tuple[PlaceRecord, MergedPlace | None]] = []
    for record in merged_records(entry):
        try:
            result.append((record, parse_merged(record)))
        except KeyError, TypeError, ValueError:
            result.append((record, None))
    return result


def merged_by_area(entry: HTBWConfigEntry) -> dict[str, MergedPlace]:
    """Which Merged Place each member Area belongs to (DL-67: at most one)."""
    return {
        area_id: merged
        for _, merged in merged_places(entry)
        if merged is not None
        for area_id in merged.area_ids
    }


def merged_record(entry: HTBWConfigEntry, merged_id: str) -> PlaceRecord | None:
    """The Merged Place record with this identifier, if any."""
    return next((r for r in merged_records(entry) if r.key == merged_id), None)


def merged_floor(hass: HomeAssistant, area_ids: Iterable[str]) -> tuple[str | None, list[str]]:
    """The members' common Floor, and what needs the household's attention.

    Attention: ``member_missing`` (a member Area was deleted), ``floors_differ`` (a
    member moved Floor in Home Assistant), ``too_few_members``. Nothing is ever
    dissolved automatically; the household decides.
    """
    areas = ar.async_get(hass)
    floors = fr.async_get(hass)
    present = [area for area_id in area_ids if (area := areas.async_get_area(area_id))]
    attention: list[str] = []
    if len(present) < len(list(area_ids)):
        attention.append("member_missing")
    if len(present) < 2:
        attention.append("too_few_members")
    floor_ids = {
        area.floor_id if area.floor_id and floors.async_get_floor(area.floor_id) else None
        for area in present
    }
    if len(floor_ids) > 1:
        attention.append("floors_differ")
        return None, attention
    return (next(iter(floor_ids)) if floor_ids else None), attention


def validate_name(entry: HTBWConfigEntry, raw: Any, *, merged_id: str | None = None) -> str:
    """A Merged Place name: present, not too long, not another Merged Place's name."""
    name = normalize_name(raw)
    if not name:
        raise CommissioningError("name_required")
    if len(name) > NAME_MAX_LENGTH:
        raise CommissioningError("name_too_long")
    for record in merged_records(entry):
        if record.key != merged_id and record.title.casefold() == name.casefold():
            raise CommissioningError("name_taken")
    return name


def validate_merge(hass: HomeAssistant, entry: HTBWConfigEntry, area_ids: Any) -> list[str]:
    """Enforce the Owner's merge rules (DL-162) and return the member Area IDs.

    1. An Area belongs to at most one Merged Place. 2. Every member is on the same
    native Floor; an Area with no Floor is not eligible. 3./4. Only individual native
    Areas may be selected, so a Merged Place can never be a member. At least two.
    """
    if not isinstance(area_ids, list) or not all(isinstance(a, str) for a in area_ids):
        raise CommissioningError("invalid")
    members = list(dict.fromkeys(area_ids))
    if len(members) < 2:
        raise CommissioningError("too_few")
    areas = ar.async_get(hass)
    floors = fr.async_get(hass)
    taken = merged_by_area(entry)
    floor_ids: set[str] = set()
    for area_id in members:
        area = areas.async_get_area(area_id)
        if area is None:
            raise CommissioningError("unknown_area", area_id)
        if area_id in taken:
            raise CommissioningError("already_merged", area_id)
        if not area.floor_id or floors.async_get_floor(area.floor_id) is None:
            raise CommissioningError("no_floor", area_id)
        floor_ids.add(area.floor_id)
    if len(floor_ids) > 1:
        raise CommissioningError("floor_mismatch")
    return members


def create_merged(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_ids: Any, name: Any
) -> tuple[str, list[RecordChange]]:
    """Plan a new Merged Place. Member Rooms are not created or changed (DL-162).

    The identity is minted before the first write (CR-6).
    """
    members = validate_merge(hass, entry, area_ids)
    title = validate_name(entry, name)
    merged_id = f"{MERGED_ID_PREFIX}{uuid.uuid4().hex}"
    record = PlaceRecord(
        RECORD_MERGED, merged_id, merged_id, title, {CONF_AREA_IDS: members, CONF_ASSIGNMENTS: []}
    )
    return merged_id, [put(record, None)]


# --- Reading a Place's configuration ---------------------------------------------------


def reference_area(
    hass: HomeAssistant, reference_type: ReferenceType, reference_id: str
) -> str | None:
    """A reference's native Area: an entity's own, else its device's; a device's own."""
    devices = dr.async_get(hass)
    if reference_type is ReferenceType.DEVICE_ID:
        device = devices.async_get(reference_id)
        return device.area_id if device else None
    entity = er.async_get(hass).async_get(reference_id)
    if entity is None:
        return None
    if entity.area_id is not None:
        return entity.area_id
    device = devices.async_get(entity.device_id) if entity.device_id else None
    return device.area_id if device else None


def union_current(holders: list[Holder]) -> dict[str, list[str]]:
    """Every field's references across the holders, in holder then stored order, once."""
    union: dict[str, list[str]] = {f: [] for f in FIELD_REFERENCES}
    for holder in holders:
        for field_key, ids in current_by_field(holder.assignments).items():
            union[field_key].extend(i for i in ids if i not in union[field_key])
    return union


def _names_apart(groups: Iterable[VocabularyGroup]) -> list[VocabularyGroup]:
    """The groups, each other name kept only where it means nothing else (DL-288)."""
    held = list(groups)
    taken = {group.name.casefold() for group in held}
    result = []
    for group in held:
        others = {n.casefold(): n for n in reversed(group.also_called) if n.casefold() not in taken}
        taken |= set(others)
        result.append(replace(group, also_called=tuple(reversed(others.values()))))
    return result


def union_groups(holders: list[Holder]) -> list[VocabularyGroup]:
    """Groups across the holders, joined by name and capability (DL-159 inheritance)."""
    joined: dict[tuple[str, str], VocabularyGroup] = {}
    for holder in holders:
        for group in holder.groups:
            existing = joined.get(group.key)
            if existing is None:
                joined[group.key] = group
            else:
                extra = tuple(e for e in group.entity_ids if e not in existing.entity_ids)
                devices = tuple(d for d in group.device_ids if d not in existing.device_ids)
                joined[group.key] = replace(
                    existing,
                    entity_ids=existing.entity_ids + extra,
                    device_ids=existing.device_ids + devices,
                    also_called=existing.also_called + group.also_called,
                )
    return _names_apart(joined.values())


def union_function_names(holders: list[Holder]) -> dict[str, str]:
    """The overlay's names first, then a member's where the overlay has none."""
    names: dict[str, str] = {}
    for holder in sorted(holders, key=lambda h: not h.is_overlay):
        for function, name in holder.function_names.items():
            names.setdefault(function, name)
    return names


def commissioning_counts(hass: HomeAssistant, holders: list[Holder]) -> dict[str, int]:
    """What the household commissioned in Devices & Capabilities (DL-171 A).

    ``vocabulary``: distinct saved groups. ``resources``: distinct native entities and
    devices those groups hold, each once however many groups hold it. ``missing``: those
    resources Home Assistant no longer knows. Stored Room Interaction records and
    household function names are historical configuration and are not counted.
    """
    resources: set[tuple[ReferenceType, str]] = set()
    for holder in holders:
        for group in holder.groups:
            resources.update((ReferenceType.ENTITY_ID, e) for e in group.entity_ids)
            resources.update((ReferenceType.DEVICE_ID, d) for d in group.device_ids)
    missing = sum(1 for kind, ref in resources if not reference_exists(hass, kind, ref))
    return {
        "vocabulary": len({g.key for g in union_groups(holders)}),
        "resources": len(resources),
        "missing": missing,
    }


def place_holders(
    hass: HomeAssistant, entry: HTBWConfigEntry, merged: MergedPlace
) -> tuple[list[Holder], Holder]:
    """A Merged Place's member holders (existing Areas or stored Rooms) and its overlay.

    Raises on malformed stored data, so nothing is shown or written from it.
    """
    areas = ar.async_get(hass)
    members = []
    for area_id in merged.area_ids:
        record = place_record_for(entry, area_id)
        if record is None and areas.async_get_area(area_id) is None:
            continue
        members.append(load_holder(area_id, record))
    return members, load_holder(merged.merged_id, merged.record)


# --- Writing ---------------------------------------------------------------------------


def _new_place(hass: HomeAssistant, holder: Holder) -> PlaceRecord:
    """A new Place record for an Area; its identity is minted now (CR-6)."""
    area = ar.async_get(hass).async_get_area(holder.key)
    return PlaceRecord(
        RECORD_PLACE,
        holder.key,
        new_place_id(),
        area.name if area else holder.key,
        holder_data(holder),
    )


def _holder_changes(
    hass: HomeAssistant, holders: list[Holder], *, title: str | None = None
) -> list[RecordChange]:
    """Record changes for holders whose data changed; a new Place only if non-empty."""
    areas = ar.async_get(hass)
    changes: list[RecordChange] = []
    for holder in holders:
        data = holder_data(holder)
        if holder.record is None:
            if holder.assignments or holder.groups or holder.function_names:
                changes.append(put(_new_place(hass, holder), None))
            continue
        # A Place's title follows its Area's current name, for display only (DL-31).
        area = None if holder.is_overlay else areas.async_get_area(holder.key)
        new_title = title if holder.is_overlay else area.name if area else None
        if data != dict(holder.record.data) or (
            new_title is not None and new_title != holder.record.title
        ):
            changes.append(
                put(
                    replace(
                        holder.record,
                        data=data,
                        title=new_title if new_title is not None else holder.record.title,
                    ),
                    holder.record,
                )
            )
    return changes


def plan_place_save(
    hass: HomeAssistant,
    members: list[Holder],
    overlay: Holder | None,
    selections: dict[str, list[str]],
    groups: list[VocabularyGroup],
    function_names: dict[str, str],
    defaults: dict[InteractionFunction, DefaultChoice] | None = None,
) -> list[Holder]:
    """Distribute a complete Place configuration across its holders (DL-162).

    For a single Area there is one member and no overlay: everything is that Room's.
    An item already stored keeps every holder that stores it; a new item goes to the
    member Room of its native Area, else to the overlay. ``defaults`` are the
    household's Room Interaction default choices (DL-169), already validated.
    """
    holders = [*members, *([overlay] if overlay else [])]
    by_area = {h.key: h for h in members}
    fallback = overlay if overlay is not None else members[0]

    def new_home(reference_type: ReferenceType, reference_id: str) -> Holder:
        area_id = reference_area(hass, reference_type, reference_id)
        return by_area.get(area_id or "", fallback)

    # Room Interaction assignments.
    stored: dict[tuple[str, str], list[Holder]] = {}
    for holder in holders:
        for field_key, ids in current_by_field(holder.assignments).items():
            for reference_id in ids:
                stored.setdefault((field_key, reference_id), []).append(holder)
    subsets: dict[str, dict[str, list[str]]] = {h.key: {} for h in holders}
    for field_key, ids in selections.items():
        reference_type = FIELD_REFERENCES[field_key][1]
        for reference_id in ids:
            targets = stored.get((field_key, reference_id)) or [
                new_home(reference_type, reference_id)
            ]
            for holder in targets:
                subsets[holder.key].setdefault(field_key, []).append(reference_id)

    # Vocabulary group members: entities, or a device family's devices (DL-169).
    group_home: dict[tuple[str, str], list[Holder]] = {}
    for holder in holders:
        for group in holder.groups:
            for target in group.targets:
                homes = group_home.setdefault((group.capability, target), [])
                if holder not in homes:
                    homes.append(holder)
    per_holder_groups: dict[str, list[VocabularyGroup]] = {h.key: [] for h in holders}
    for group in groups:
        entities_by_holder: dict[str, list[str]] = {}
        devices_by_holder: dict[str, list[str]] = {}
        for group_members, kind, by_holder in (
            (group.entity_ids, ReferenceType.ENTITY_ID, entities_by_holder),
            (group.device_ids, ReferenceType.DEVICE_ID, devices_by_holder),
        ):
            for target in group_members:
                homes = group_home.get((group.capability, target)) or [new_home(kind, target)]
                for home in homes:
                    by_holder.setdefault(home.key, []).append(target)
        for key in dict.fromkeys([*entities_by_holder, *devices_by_holder]):
            per_holder_groups[key].append(
                replace(
                    group,
                    entity_ids=tuple(entities_by_holder.get(key, [])),
                    device_ids=tuple(devices_by_holder.get(key, [])),
                )
            )

    result = []
    for holder in holders:
        names = (
            function_names
            if holder is (overlay if overlay is not None else members[0])
            else holder.function_names
        )
        result.append(
            replace(
                holder,
                assignments=assignments_from_selections(
                    holder.room_id, subsets[holder.key], holder.assignments
                ),
                groups=per_holder_groups[holder.key],
                function_names=dict(names),
            )
        )
    # The Primary Authority record belongs to the Place being saved: the Merged Place's
    # overlay, or the single Area's Room. Member Rooms keep their own (DL-217).
    owner = overlay if overlay is not None else members[0]
    authority = plan_authority(
        hass, owner.authority, union_groups(holders), groups, merged=overlay is not None
    )
    result = [replace(h, authority=authority) if h.key == owner.key else h for h in result]
    if defaults:
        previous = [a for holder in holders for a in holder.assignments]
        marked = apply_defaults([h.assignments for h in result], previous, defaults)
        result = [replace(h, assignments=a) for h, a in zip(result, marked, strict=True)]
    # A selection never outlives its commissioning (DL-171): removing a group or member
    # clears any marker on a reference no longer commissioned for its role.
    cleared = clear_stale_defaults(hass, [h.assignments for h in result], groups)
    return [replace(h, assignments=a) for h, a in zip(result, cleared, strict=True)]


def save_place(
    hass: HomeAssistant,
    members: list[Holder],
    overlay: Holder | None,
    selections: dict[str, list[str]],
    groups: list[VocabularyGroup],
    function_names: dict[str, str],
    *,
    title: str | None = None,
    defaults: dict[InteractionFunction, DefaultChoice] | None = None,
) -> list[RecordChange]:
    """Validate one Place save in full and return its record changes, as one unit."""
    planned = plan_place_save(hass, members, overlay, selections, groups, function_names, defaults)
    for holder in planned:
        names = [g.name.casefold() for g in holder.groups]
        if len(names) != len(set(names)):
            raise CommissioningError("vocabulary_conflict", holder.key)
    return _holder_changes(hass, planned, title=title)


# --- Unmerge ---------------------------------------------------------------------------


@dataclass(frozen=True)
class UnmergeItem:
    """One overlay-held item the household must place (DL-162: never guessed)."""

    key: str
    kind: str  # "assignment" or "vocabulary"
    function: str | None
    group_name: str | None
    capability: str | None
    reference_type: ReferenceType
    reference_id: str
    assignment: RoomInteractionFunctionAssignment | None = None


def unmerge_items(overlay: Holder) -> list[UnmergeItem]:
    """Every overlay-held assignment and vocabulary target, keyed for confirmation."""
    items = [
        UnmergeItem(
            key=f"a|{a.function.value}|{a.reference_type.value}|{a.reference_id}",
            kind="assignment",
            function=a.function.value,
            group_name=None,
            capability=None,
            reference_type=a.reference_type,
            reference_id=a.reference_id,
            assignment=a,
        )
        for a in overlay.assignments
    ]
    items.extend(
        UnmergeItem(
            key=f"g|{g.capability}|{target}|{g.name.casefold()}",
            kind="vocabulary",
            function=None,
            group_name=g.name,
            capability=g.capability,
            reference_type=kind,
            reference_id=target,
        )
        for g in overlay.groups
        for kind, members in (
            (ReferenceType.ENTITY_ID, g.entity_ids),
            (ReferenceType.DEVICE_ID, g.device_ids),
        )
        for target in members
    )
    return items


def name_replication(members: list[Holder], overlay: Holder) -> list[dict[str, Any]]:
    """Overlay function names, replicated to every member that has none of its own.

    A member that already names the function keeps its own name: replication never
    overwrites a member Room's setting. Reported so the household sees it first.
    """
    return [
        {
            "function": function,
            "name": name,
            "applies_to": [m.key for m in members if function not in m.function_names],
            "keeps_own": [
                {"area_id": m.key, "name": m.function_names[function]}
                for m in members
                if function in m.function_names and m.function_names[function] != name
            ],
        }
        for function, name in overlay.function_names.items()
    ]


def plan_unmerge(
    members: list[Holder], overlay: Holder, destinations: Any, area_exists: Callable[[str], bool]
) -> list[Holder]:
    """The members' configuration after unmerging; raises if any item is unplaced."""
    if not isinstance(destinations, dict):
        raise CommissioningError("invalid")
    eligible = [m for m in members if area_exists(m.key)]
    if not eligible:
        raise CommissioningError("no_member")
    eligible_keys = {m.key for m in eligible}
    result = {
        m.key: replace(m, assignments=list(m.assignments), groups=list(m.groups)) for m in members
    }
    for item in unmerge_items(overlay):
        destination = destinations.get(item.key)
        if destination is None:
            raise CommissioningError("destination_required", item.key)
        if destination != DESTINATION_ALL and destination not in eligible_keys:
            raise CommissioningError("invalid_destination", item.key)
        keys = sorted(eligible_keys) if destination == DESTINATION_ALL else [destination]
        for key in keys:
            holder = result[key]
            if item.assignment is not None:
                same = [
                    a
                    for a in holder.assignments
                    if (a.function, a.reference_type, a.reference_id)
                    == (item.assignment.function, item.reference_type, item.reference_id)
                    and a.participation_state is item.assignment.participation_state
                ]
                if not same:
                    holder.assignments.append(replace(item.assignment, room_id=holder.room_id))
                continue
            if item.group_name is None or item.capability is None:
                raise CommissioningError("invalid", item.key)
            wanted = (item.group_name.casefold(), item.capability)
            is_device = item.reference_type is ReferenceType.DEVICE_ID
            others = next((g.also_called for g in overlay.groups if g.key == wanted), ())
            for index, group in enumerate(holder.groups):
                if group.key == wanted:
                    if item.reference_id not in group.targets:
                        holder.groups[index] = (
                            replace(group, device_ids=(*group.device_ids, item.reference_id))
                            if is_device
                            else replace(group, entity_ids=(*group.entity_ids, item.reference_id))
                        )
                    break
                if group.name.casefold() == wanted[0]:
                    raise CommissioningError("vocabulary_conflict", item.group_name)
            else:
                holder.groups.append(
                    VocabularyGroup(
                        item.group_name,
                        item.capability,
                        () if is_device else (item.reference_id,),
                        (item.reference_id,) if is_device else (),
                        others,
                    )
                )
    for function, name in overlay.function_names.items():
        for key in eligible_keys:
            holder = result[key]
            if function not in holder.function_names:
                holder.function_names = {**holder.function_names, function: name}
    for key in eligible_keys:
        result[key].groups = _names_apart(result[key].groups)
    return [result[m.key] for m in members]


def unmerge(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    merged: MergedPlace,
    destinations: Any,
) -> list[RecordChange]:
    """Plan dissolving a Merged Place losslessly, as one unit (DL-162).

    Native Areas, devices, entities and Assets are never touched.
    """
    members, overlay = place_holders(hass, entry, merged)
    areas = ar.async_get(hass)
    planned = plan_unmerge(
        members, overlay, destinations, lambda a: areas.async_get_area(a) is not None
    )
    return [*_holder_changes(hass, planned), remove(merged.record)]
