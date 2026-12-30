"""Moving a capability to another place in the home, asked first (DL-276; WP-24, WP-25).

Where a capability belongs is the household's choice (DL-247). When an administrator gives one
to the Home, a Place or a Person while it is still set up somewhere it will no longer belong,
that would be hidden and unused, and a Person's own would still keep its resources from the Home
(BW-REQ-2392). So the change names every such setup and is refused until exactly that is
confirmed, in the one review a change that removes access already has
(``permission_impact.async_require_confirmation``).

Confirmed, the new choice is saved first and then what was named is removed: the entries and
their Confirm who is asking levels, nothing in Home Assistant or at a provider. If a removal
can't be saved, the entry is only unused and is shown that way with Delete. Nothing is ever
moved or shared by itself: a resource joins its new owner when somebody adds it there.
**Ignore keeps every setup** (DL-247), so it is never asked about here.
"""

from __future__ import annotations

from collections.abc import Mapping, Set
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .capability_catalog import CatalogEntry, async_provider_names, capability_scopes
from .commissioning import (
    Holder,
    household_records,
    load_holder,
    parse_merged,
    place_holders,
    save_place,
    union_current,
    union_function_names,
    union_groups,
)
from .home_resources import KEY_VOCABULARY, SECTION_HOME_RESOURCES, home_resources
from .models import HTBWConfigEntry
from .operational_trust_setup import shared_resources
from .person_connections import connections, end_for_capabilities
from .person_setup import household_content
from .placement import PLACES_UNUSED, placements
from .posture_control import live_capabilities
from .security_levels import OWNER_HOME, OWNER_PLACE, drop_levels
from .storage import RecordChange
from .vocabulary import SCOPE_HOME, SCOPE_PERSON, SCOPE_PLACE


@dataclass(slots=True)
class CapabilityMoves:
    """What is set up where it will no longer belong; ``review`` is what the household is shown."""

    people: set[str] = field(default_factory=set)
    home: set[str] = field(default_factory=set)
    places: set[str] = field(default_factory=set)
    review: list[dict[str, Any]] = field(default_factory=list)


def find_moves(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    live: Mapping[str, CatalogEntry],
    placed: Mapping[str, str | None],
    names: Mapping[str, str],
) -> CapabilityMoves:
    """What ``placed``, a save's new choices, leaves set up elsewhere.

    ``ValueError`` if anything stored is malformed. A Place whose own data can't be read is not
    named and not touched.
    """
    moves = CapabilityMoves()
    held_home = {group.capability for group in home_resources(household).vocabulary}
    held_people: dict[str, set[str]] = {}
    for connection in connections(trust):
        if connection.active:
            held_people.setdefault(connection.capability, set()).add(connection.person_id)
    held_places: dict[str, set[str]] = {}
    for name, holders in _places(hass, entry):
        for group in union_groups(holders):
            held_places.setdefault(group.capability, set()).add(name)
    for capability, place in sorted(placed.items()):
        if place in PLACES_UNUSED:
            continue
        belongs = {place} if place else set(capability_scopes(capability, live))
        where: list[dict[str, str]] = []
        if SCOPE_HOME not in belongs and capability in held_home:
            moves.home.add(capability)
            where.append({"kind": "home", "name": ""})
        if SCOPE_PLACE not in belongs and capability in held_places:
            moves.places.add(capability)
            where.extend(
                {"kind": "place", "name": name}
                for name in sorted(held_places[capability], key=str.casefold)
            )
        if SCOPE_PERSON not in belongs and capability in held_people:
            moves.people.add(capability)
            where.extend(
                {"kind": "person", "name": name}
                for name in sorted(
                    (names.get(p, "") for p in held_people[capability]), key=str.casefold
                )
            )
        if where:
            moves.review.append({"function": capability, "to": place, "where": where})
    return moves


def _places(hass: HomeAssistant, entry: HTBWConfigEntry) -> list[tuple[str, list[Holder]]]:
    """Every configured Place that can be read, by name: a Merged Place as one, else its Area."""
    areas = ar.async_get(hass)
    found: list[tuple[str, list[Holder]]] = []
    merged_areas: set[str] = set()
    records = household_records(entry)
    for record in records:
        if record.is_merged:
            try:
                merged = parse_merged(record)
                merged_areas.update(merged.area_ids)
                members, overlay = place_holders(hass, entry, merged)
            except KeyError, TypeError, ValueError:
                continue
            found.append((record.title, [*members, overlay]))
    for record in records:
        if record.is_merged or record.key in merged_areas:
            continue
        try:
            holder = load_holder(record.key, record)
        except KeyError, TypeError, ValueError:
            continue
        area = areas.async_get_area(record.key)
        found.append((area.name if area else record.title, [holder]))
    return found


def place_changes(
    hass: HomeAssistant, entry: HTBWConfigEntry, capabilities: Set[str]
) -> list[RecordChange]:
    """The record changes that remove these capabilities from every Place's vocabulary.

    Each Place is saved as its own Setup saves it, so its choices stay consistent.
    """
    changes: list[RecordChange] = []
    for _, holders in _places(hass, entry):
        groups = union_groups(holders)
        kept = [group for group in groups if group.capability not in capabilities]
        if len(kept) == len(groups):
            continue
        *members, last = holders
        overlay = last if last.is_overlay else None
        changes.extend(
            save_place(
                hass,
                members if overlay else [last],
                overlay,
                union_current(holders),
                kept,
                union_function_names(holders),
            )
        )
    return changes


def place_resources(
    hass: HomeAssistant, entry: HTBWConfigEntry, capabilities: Set[str]
) -> set[str]:
    """What only these capabilities name in any Place, whose levels go with them."""
    gone: set[str] = set()
    kept: set[str] = set()
    for _, holders in _places(hass, entry):
        for group in union_groups(holders):
            held = shared_resources(hass, [group])[0].resources
            (gone if group.capability in capabilities else kept).update(held)
    return gone - kept


async def async_capability_context(
    hass: HomeAssistant, entry: HTBWConfigEntry, view: Mapping[str, Any]
) -> dict[str, Any]:
    """What a page's vocabulary needs to name its capabilities apart, and to say where one that
    is no longer used there belongs: its providers, and the household's own choice."""
    live = live_capabilities(entry)
    chosen = placements(household_content(entry) or {})
    held = {*view["capability_ids"], *(g["capability"] for g in view.get("vocabulary") or [])}
    return {
        "capability_providers": await async_provider_names(
            hass, {c: live[c].sources for c in sorted(held) if c in live}
        ),
        "capability_places": {c: chosen[c] for c in sorted(held) if c in chosen},
    }


def remove_from_home(
    content: dict[str, Any], capabilities: Set[str], *, actor: str, at: str
) -> None:
    """Remove these capabilities from the Home's vocabulary, in ``htbw.household`` content."""
    if not capabilities:
        return
    home_resources(content)
    section = dict(content.get(SECTION_HOME_RESOURCES) or {})
    section[KEY_VOCABULARY] = [
        group
        for group in section.get(KEY_VOCABULARY, [])
        if group["capability"] not in capabilities
    ]
    content[SECTION_HOME_RESOURCES] = {**section, "changed": {"at": at, "actor": actor}}


def remove_from_trust(
    content: dict[str, Any],
    moves: CapabilityMoves,
    *,
    home: Set[str],
    places: Set[str],
    actor: str,
    at: str,
) -> None:
    """End the People's connections and drop every level of what is removed (``htbw.trust``).

    ``home`` and ``places`` are the resources removed there.
    """
    end_for_capabilities(content, moves.people, actor=actor, at=at)
    drop_levels(content, {(OWNER_HOME, r) for r in home} | {(OWNER_PLACE, r) for r in places})
