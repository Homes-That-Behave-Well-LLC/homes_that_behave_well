"""The household's capability catalog for Function Permissions, and Refresh Capabilities (DL-237).

The capabilities themselves are defined once, in ``vocabulary.CATALOG``: Room Vocabulary and
Function Permissions use the same stable identifiers, names and native rules. This module
does not define capabilities. It records **which of them the household's Home Assistant
has**, as last reviewed by an administrator, and reconciles that record with Home Assistant
when an administrator chooses **Refresh Capabilities**.

.. code-block:: text

    {"capability_catalog": {
        "refreshed": {"at", "actor"},
        "capabilities": {"<capability id>": {
            "available": bool, "view": bool, "control": bool, "sources": ["<integration>", ...],
            "changed": {"at", "actor"}}}}}

The record is household configuration in ``htbw.household`` (no new Store). It grants
nothing: a function permission names the roles, ``htbw.trust`` holds it, and the evaluator
decides (``function_permissions.evaluate_function``).

Rules:

- **Refresh is intentional.** Only an administrator's Refresh adds a capability to the
  record or changes what it supports. Nothing is discovered while a decision is made, and
  a Refresh grants nothing: a capability new to the record permits no role until one is
  chosen for it.
- **Live, fail closed.** Between refreshes the entity registry's own update events keep a
  live view of what Home Assistant has (``async_track_capabilities``). An operation is
  available only while both the record and the live view support it, so a capability that
  disappears permits nothing at once, and one that returns permits nothing until a Refresh
  has revalidated it.
- **Unavailable is kept.** A capability Home Assistant no longer has stays in the record,
  marked unavailable, with its permissions kept but not in effect.
- **What an operation needs.** View and control support come from the catalog's metadata
  and, where an operation needs a native entity feature, from an enabled primary entity
  that reports it; never from an entity's existence alone (``vocabulary.Capability``).
- **No substitution.** One stable identifier per capability, whichever integrations
  provide it (``sources``); a capability is never replaced by another.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .vocabulary import CATALOG, entity_capable

SECTION_CATALOG = "capability_catalog"
OPERATION_VIEW = "view"
OPERATION_CONTROL = "control"
SOURCE_BEHAVESWELL = "htbw"

_ENTRY_FIELDS = {"available", "view", "control", "sources", "changed"}

# Every capability Function Permissions may present: those that can be viewed or operated.
PERMISSION_CAPABILITIES: tuple[str, ...] = tuple(
    capability
    for capability, definition in CATALOG.items()
    if definition.view or definition.control
)


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    """What one capability supports in the household's Home Assistant."""

    view: bool
    control: bool
    sources: tuple[str, ...]

    def operations(self) -> frozenset[str]:
        """The operations it supports."""
        return frozenset(
            op
            for op, supported in ((OPERATION_VIEW, self.view), (OPERATION_CONTROL, self.control))
            if supported
        )


@dataclass(frozen=True, slots=True)
class StoredCapability:
    """One capability as the last Refresh recorded it."""

    available: bool
    entry: CatalogEntry


@dataclass(frozen=True, slots=True)
class RefreshResult:
    """What a Refresh found, by capability identifier."""

    new: tuple[str, ...]
    returned: tuple[str, ...]
    unavailable: tuple[str, ...]
    changed: tuple[str, ...]


def build_live(hass: HomeAssistant) -> dict[str, CatalogEntry]:
    """Every permission capability Home Assistant has now, from its entity registry.

    An enabled, primary entity that matches a capability's native rules makes it present
    (``vocabulary.entity_capable``); operation is supported where the capability can be
    operated and, if it needs a native feature, a matching entity reports it. BehavesWell
    capabilities are added by their own contracts (``live_catalog``).
    """
    by_domain: dict[str, list[str]] = {}
    for capability in PERMISSION_CAPABILITIES:
        for rule in CATALOG[capability].rules:
            by_domain.setdefault(rule.domain, []).append(capability)
    found: dict[str, dict[str, Any]] = {}
    for entry in er.async_get(hass).entities.values():
        if entry.disabled_by is not None:
            continue
        for capability in dict.fromkeys(by_domain.get(entry.domain, ())):
            if not entity_capable(hass, entry.entity_id, capability):
                continue
            definition = CATALOG[capability]
            held = found.setdefault(capability, {"control": False, "sources": set()})
            held["sources"].add(entry.platform)
            feature = definition.control_feature
            if definition.control and (
                feature is None or (entry.supported_features or 0) & feature
            ):
                held["control"] = True
    return {
        capability: CatalogEntry(
            view=CATALOG[capability].view,
            control=bool(held["control"]),
            sources=tuple(sorted(held["sources"])),
        )
        for capability, held in found.items()
    }


def live_catalog(
    base: Mapping[str, CatalogEntry] | None, *, room_postures: bool
) -> dict[str, CatalogEntry]:
    """The live view: Home Assistant's, and Room Posture while a Place uses it (DL-236)."""
    live = dict(base or {})
    if room_postures:
        definition = CATALOG["room_posture"]
        live["room_posture"] = CatalogEntry(
            view=definition.view, control=definition.control, sources=(SOURCE_BEHAVESWELL,)
        )
    return live


@callback
def async_track_capabilities(hass: HomeAssistant, entry: Any) -> None:
    """Keep the entry's live capability view current with the entity registry (lifecycle)."""
    runtime = entry.runtime_data
    runtime.capabilities = build_live(hass)

    @callback
    def _changed(_event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        runtime.capabilities = build_live(hass)

    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _changed))


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
    )


def stored_catalog(
    content: Mapping[str, Any],
) -> tuple[dict[str, str] | None, dict[str, StoredCapability]]:
    """The last Refresh's evidence and record; ``ValueError`` if malformed.

    A household that has never refreshed has no record: nothing is available yet.
    """
    raw = content.get(SECTION_CATALOG)
    if raw is None:
        return None, {}
    if (
        not isinstance(raw, dict)
        or set(raw) != {"refreshed", "capabilities"}
        or not _evidence(raw["refreshed"])
        or not isinstance(raw["capabilities"], dict)
    ):
        raise ValueError("Malformed capability catalog")
    result: dict[str, StoredCapability] = {}
    for capability, held in raw["capabilities"].items():
        if capability not in PERMISSION_CAPABILITIES:
            raise ValueError("Unknown capability")
        if (
            not isinstance(held, dict)
            or set(held) != _ENTRY_FIELDS
            or not all(isinstance(held[f], bool) for f in ("available", "view", "control"))
            or not isinstance(held["sources"], list)
            or not all(isinstance(s, str) and s for s in held["sources"])
            or not _evidence(held["changed"])
        ):
            raise ValueError("Malformed capability record")
        result[capability] = StoredCapability(
            held["available"],
            CatalogEntry(held["view"], held["control"], tuple(held["sources"])),
        )
    return dict(raw["refreshed"]), result


def differences(
    stored: Mapping[str, StoredCapability], live: Mapping[str, CatalogEntry]
) -> RefreshResult:
    """How the live view differs from the record: what a Refresh would change."""
    new = tuple(sorted(c for c in live if c not in stored))
    returned = tuple(sorted(c for c in live if c in stored and not stored[c].available))
    unavailable = tuple(sorted(c for c, s in stored.items() if s.available and c not in live))
    changed = tuple(
        sorted(
            c
            for c, e in live.items()
            if c in stored and stored[c].available and stored[c].entry != e
        )
    )
    return RefreshResult(new, returned, unavailable, changed)


def apply_refresh(
    content: dict[str, Any], *, live: Mapping[str, CatalogEntry], actor: str, at: str
) -> RefreshResult:
    """Reconcile the record with the live view; returns what changed.

    A capability Home Assistant no longer has is kept, unavailable. Permissions live in
    ``htbw.trust`` and are never touched here.
    """
    _refreshed, stored = stored_catalog(content)
    result = differences(stored, live)
    evidence = {"at": at, "actor": actor}
    section: dict[str, Any] = copy.deepcopy(content.get(SECTION_CATALOG) or {"capabilities": {}})
    records: dict[str, Any] = section.setdefault("capabilities", {})
    touched = {*result.new, *result.returned, *result.unavailable, *result.changed}
    for capability in sorted(touched):
        entry = live.get(capability)
        if entry is None:
            held = stored[capability]
            records[capability] = {
                "available": False,
                "view": held.entry.view,
                "control": held.entry.control,
                "sources": list(held.entry.sources),
                "changed": dict(evidence),
            }
        else:
            records[capability] = {
                "available": True,
                "view": entry.view,
                "control": entry.control,
                "sources": list(entry.sources),
                "changed": dict(evidence),
            }
    section["refreshed"] = dict(evidence)
    content[SECTION_CATALOG] = section
    stored_catalog(content)
    return result


def effective_operations(
    stored: Mapping[str, StoredCapability], live: Mapping[str, CatalogEntry]
) -> dict[str, frozenset[str]]:
    """Each capability's operations available now: recorded by a Refresh and live now.

    A BehavesWell capability is governed by its own contract, not by Home Assistant's
    registry, so it is available exactly while that contract makes it live (Room Posture:
    while a Place uses Room Postures, DL-236); it needs no Refresh.
    """
    result: dict[str, frozenset[str]] = {}
    for capability, own in live.items():
        if CATALOG[capability].behaveswell and own.operations():
            result[capability] = own.operations()
    for capability, held in stored.items():
        if CATALOG[capability].behaveswell:
            continue
        current = live.get(capability)
        if not held.available or current is None:
            continue
        operations = held.entry.operations() & current.operations()
        if operations:
            result[capability] = operations
    return result
