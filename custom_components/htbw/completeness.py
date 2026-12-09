"""Commissioning completeness, legacy adoption, and removal safety (#226; DL-170 I – K).

Devices & Capabilities is the one commissioning interface: every established Room
Interaction default and every native Temperature or Humidity authority of a Place should
also be a saved Devices & Capabilities assignment of that Place. Relationships made
before that model (such as the Den's) are kept exactly as stored and marked *needs
commissioning*. The household adopts each one by naming it in Devices & Capabilities.
Nothing here writes, invents a household name, or copies a record.

A Devices & Capabilities member that an established relationship depends on is never
removed silently. A save that would remove it is refused until the household resolves
the dependent relationship first.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .commissioning import Holder
from .const import InteractionFunction
from .environment import NATIVE_PURPOSES
from .interaction import ROLE_SOURCES, resolve_default
from .vocabulary import VocabularyGroup, target_capable


@dataclass(frozen=True, slots=True)
class Dependency:
    """One established relationship that rests on a resource.

    ``kind``: ``interaction`` (a Room Interaction default) or ``environment`` (a native
    Area authority). ``key``: the role or purpose. ``capability``: the Devices &
    Capabilities family that commissions it. ``area_id``: the Area whose native setting
    it is (environment only).
    """

    kind: str
    key: str
    capability: str
    target: str
    area_id: str | None = None


def commissioned(groups: Iterable[VocabularyGroup]) -> dict[str, set[str]]:
    """Each capability's saved members across the groups."""
    result: dict[str, set[str]] = {}
    for group in groups:
        result.setdefault(group.capability, set()).update(group.targets)
    return result


def dependency_detail(hass: HomeAssistant, holders: list[Holder]) -> list[dict[str, Any]]:
    """The established relationships, for the panel's removal check."""
    return [
        {"kind": d.kind, "key": d.key, "capability": d.capability, "id": d.target}
        for d in dependencies(hass, holders)
    ]


def dependencies(hass: HomeAssistant, holders: list[Holder]) -> list[Dependency]:
    """The Place's established relationships: role defaults, then native authorities."""
    assignments = [a for holder in holders for a in holder.assignments]
    found: list[Dependency] = []
    for function in InteractionFunction:
        default = resolve_default(assignments, function)
        if default is None:
            continue
        # A record the family cannot commission (such as a device stored for an entity
        # family) is still listed: adoption reports it as not eligible.
        found.append(
            Dependency("interaction", function.value, ROLE_SOURCES[function].capability, default[1])
        )
    registry = ar.async_get(hass)
    for holder in holders:
        if holder.is_overlay or (area := registry.async_get_area(holder.key)) is None:
            continue
        for purpose, field in NATIVE_PURPOSES.items():
            value = getattr(area, field, None)
            if isinstance(value, str) and value:
                found.append(Dependency("environment", purpose, purpose, value, area.id))
    return found


def adoption(
    hass: HomeAssistant, holders: list[Holder], groups: list[VocabularyGroup]
) -> list[dict[str, Any]]:
    """The established relationships not yet commissioned, as proposals to adopt.

    ``eligible`` is False when the resource no longer meets its family's rule, so it
    cannot be commissioned and needs attention instead. ``groups`` names the Place's
    existing groups of that capability the household may add it to; otherwise a new
    group is proposed, and the household names it.
    """
    saved = commissioned(groups)
    proposals = []
    for dep in dependencies(hass, holders):
        if dep.target in saved.get(dep.capability, set()):
            continue
        proposals.append(
            {
                "kind": dep.kind,
                "key": dep.key,
                "capability": dep.capability,
                "id": dep.target,
                "area_id": dep.area_id,
                "eligible": target_capable(hass, dep.target, dep.capability),
                "groups": [g.name for g in groups if g.capability == dep.capability],
            }
        )
    return proposals


def removal_conflicts(
    hass: HomeAssistant,
    holders: list[Holder],
    previous: Iterable[VocabularyGroup],
    submitted: Iterable[VocabularyGroup],
) -> list[Dependency]:
    """Established relationships whose commissioned member the submission removes."""
    before = commissioned(previous)
    after = commissioned(submitted)
    return [
        dep
        for dep in dependencies(hass, holders)
        if dep.target in before.get(dep.capability, set())
        and dep.target not in after.get(dep.capability, set())
    ]
