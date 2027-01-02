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
            "scopes": ["place" | "person" | "home", ...],  # since DL-246; before it, "scope"
            "changed": {"at", "actor"}}}}}

The record is household configuration in ``htbw.household`` (no new Store). It grants
nothing: a function permission names the roles, ``htbw.trust`` holds it, and the evaluator
decides (``function_permissions.evaluate_function``).

Rules:

- **Refresh is intentional.** Only an administrator's Refresh adds a capability to the
  record or changes what it supports. Nothing is discovered while a decision is made, and
  the record itself grants nothing: a capability permits no role until a permission is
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
- **Everything Home Assistant has** (DL-242). Besides the capabilities ``CATALOG``
  describes, every derived capability (``vocabulary.derived_capability``) is in the live
  view. A derived capability can be viewed, and operated where its domain offers an
  action that is not only a query (``hass.services``); it belongs wherever its entities
  do, which may be more than one of a Room, a Person and the Home (``placement``, DL-246).
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.core import Event, HomeAssistant, SupportsResponse, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import translation
from homeassistant.loader import Integration, async_get_integrations

from .music_source import MUSIC_ASSISTANT
from .placement import async_load_categories, entity_place
from .vocabulary import (
    CATALOG,
    SCOPE_HOME,
    SCOPE_PERSON,
    SCOPE_PLACE,
    capability_definition,
    derived_capability,
    entity_capable,
    is_derived_id,
)

SECTION_CATALOG = "capability_catalog"
OPERATION_VIEW = "view"
OPERATION_CONTROL = "control"
SOURCE_BEHAVESWELL = "htbw"

_ENTRY_FIELDS = {"available", "view", "control", "sources", "changed"}
_SCOPES = (SCOPE_PLACE, SCOPE_PERSON, SCOPE_HOME)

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
    scopes: tuple[str, ...] = (SCOPE_PLACE,)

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


def is_capability(capability: str) -> bool:
    """True for an identifier a permission or the record may name (DL-237, DL-242)."""
    return capability in PERMISSION_CAPABILITIES or is_derived_id(capability)


def capability_scopes(
    capability: str, live: Mapping[str, CatalogEntry] | None = None
) -> tuple[str, ...]:
    """What BehavesWell suggests: as ``CATALOG`` says, else wherever its entities belong now.

    The household's own choice comes first (``placement.placements``).
    """
    if capability in CATALOG:
        definition = CATALOG[capability]
        return (definition.scope, SCOPE_HOME) if definition.home_too else (definition.scope,)
    if live is not None and capability in live:
        return live[capability].scopes
    return (SCOPE_PLACE,)


def domain_operable(hass: HomeAssistant, domain: str) -> bool:
    """True when the domain offers an action that is not only a query."""
    return any(
        service.supports_response is not SupportsResponse.ONLY
        for service in hass.services.async_services_for_domain(domain).values()
    )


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
    live = {
        capability: CatalogEntry(
            view=CATALOG[capability].view,
            control=bool(held["control"]),
            sources=tuple(sorted(held["sources"])),
            scopes=capability_scopes(capability),
        )
        for capability, held in found.items()
    }
    derived: dict[str, dict[str, Any]] = {}
    for entry in er.async_get(hass).entities.values():
        derived_id = derived_capability(hass, entry)
        if derived_id is None:
            continue
        held = derived.setdefault(derived_id, {"sources": set(), "scopes": set()})
        held["sources"].add(entry.platform)
        held["scopes"].add(entity_place(hass, entry))
    for capability, held in derived.items():
        domain = capability.partition(".")[0]
        live[capability] = CatalogEntry(
            view=True,
            control=domain_operable(hass, domain),
            sources=tuple(sorted(held["sources"])),
            scopes=tuple(s for s in _SCOPES if s in held["scopes"]),
        )
    # Finding things that have a tracker (DL-287): BehavesWell's own, while there is one.
    trackers = {
        e.platform
        for e in er.async_get(hass).entities.values()
        if e.domain == "device_tracker" and e.disabled_by is None
    }
    if trackers:
        live["shared_trackers"] = CatalogEntry(
            view=True, control=False, sources=tuple(sorted(trackers)), scopes=(SCOPE_HOME,)
        )
    # The music itself (DL-301): Music Assistant's, while it is installed. Its speakers are Media.
    if any(
        e.platform == MUSIC_ASSISTANT and e.domain == "media_player" and e.disabled_by is None
        for e in er.async_get(hass).entities.values()
    ):
        live["music"] = CatalogEntry(
            view=True, control=True, sources=(MUSIC_ASSISTANT,), scopes=(SCOPE_HOME,)
        )
    return live


async def async_capability_names(hass: HomeAssistant, capabilities: list[str]) -> dict[str, str]:
    """Home Assistant's own names for derived capabilities, in its configured language.

    A domain's title (``Button``), or a device class's name (``Wind speed``); a capability
    Home Assistant has no name for is left out and the panel shows its identifier.
    """
    derived = [c for c in capabilities if is_derived_id(c)]
    domains = sorted({c.partition(".")[0] for c in derived})
    if not domains:
        return {}
    language = hass.config.language
    titles = await translation.async_get_translations(hass, language, "title", domains)
    classes = await translation.async_get_translations(hass, language, "entity_component", domains)
    names: dict[str, str] = {}
    for capability in derived:
        domain, _, device_class = capability.partition(".")
        name: str | None = (
            classes.get(f"component.{domain}.entity_component.{device_class}.name")
            if device_class
            else titles.get(f"component.{domain}.title")
        ) or classes.get(f"component.{domain}.entity_component._.name")
        if name:
            names[capability] = name
    return names


async def async_provider_names(
    hass: HomeAssistant, sources: Mapping[str, Iterable[str]]
) -> dict[str, list[str]]:
    """The integrations providing each capability, by their own names; the identifier of one
    Home Assistant no longer has."""
    found = await async_get_integrations(hass, {s for held in sources.values() for s in held})
    return {
        capability: sorted(
            (
                item.name if isinstance(item := found.get(source), Integration) else source
                for source in held
            ),
            key=str.casefold,
        )
        for capability, held in sources.items()
    }


def live_catalog(
    base: Mapping[str, CatalogEntry] | None, *, room_postures: bool, household_energy: bool = False
) -> dict[str, CatalogEntry]:
    """The live view: Home Assistant's, and what its own contract makes available.

    Room Posture while a Place uses it (DL-236); household energy while the household has
    chosen a meter in Home Assistant's Energy dashboard (DL-252).
    """
    live = dict(base or {})
    # BehavesWell's own records (DL-322): there from the start, so that they can be permitted.
    live["assets"] = CatalogEntry(
        view=True, control=True, sources=(SOURCE_BEHAVESWELL,), scopes=(SCOPE_PLACE, SCOPE_HOME)
    )
    if room_postures:
        definition = CATALOG["room_posture"]
        live["room_posture"] = CatalogEntry(
            view=definition.view, control=definition.control, sources=(SOURCE_BEHAVESWELL,)
        )
    if household_energy:
        live["household_energy"] = CatalogEntry(
            view=True, control=False, sources=("energy",), scopes=(SCOPE_HOME,)
        )
    return live


async def async_track_capabilities(hass: HomeAssistant, entry: Any) -> None:
    """Keep the entry's live capability view current with Home Assistant (lifecycle).

    The entity registry says what there is; the device registry, which Area a device is in.
    """
    runtime = entry.runtime_data
    await async_load_categories(hass)
    runtime.capabilities = build_live(hass)

    @callback
    def _changed(_event: Event[Any]) -> None:
        runtime.capabilities = build_live(hass)

    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _changed))
    entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _changed))


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
    )


def _stored_scopes(held: Mapping[str, Any]) -> tuple[str, ...]:
    """A record's scopes; one written before DL-246 has a single ``scope``, or none."""
    raw = held.get("scopes", [held.get("scope", SCOPE_PLACE)])
    if (
        not isinstance(raw, list)
        or not raw
        or not all(isinstance(s, str) and s in _SCOPES for s in raw)
        or len(set(raw)) != len(raw)
    ):
        raise ValueError("Malformed capability scopes")
    return tuple(s for s in _SCOPES if s in raw)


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
        if not is_capability(capability):
            raise ValueError("Unknown capability")
        if (
            not isinstance(held, dict)
            or set(held) - {"scope", "scopes"} != _ENTRY_FIELDS
            or not all(isinstance(held[f], bool) for f in ("available", "view", "control"))
            or not isinstance(held["sources"], list)
            or not all(isinstance(s, str) and s for s in held["sources"])
            or not _evidence(held["changed"])
        ):
            raise ValueError("Malformed capability record")
        result[capability] = StoredCapability(
            held["available"],
            CatalogEntry(
                held["view"],
                held["control"],
                tuple(held["sources"]),
                capability_scopes(capability) if capability in CATALOG else _stored_scopes(held),
            ),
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
                "scopes": list(held.entry.scopes),
                "changed": dict(evidence),
            }
        else:
            records[capability] = {
                "available": True,
                "view": entry.view,
                "control": entry.control,
                "sources": list(entry.sources),
                "scopes": list(entry.scopes),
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
    while a Place uses Room Postures, DL-236; household energy: while the household has a
    meter in the Energy dashboard, DL-252); it needs no Refresh.
    """
    result: dict[str, frozenset[str]] = {}
    for capability, own in live.items():
        if is_behaveswell(capability) and own.operations():
            result[capability] = own.operations()
    for capability, held in stored.items():
        if is_behaveswell(capability):
            continue
        current = live.get(capability)
        if not held.available or current is None:
            continue
        operations = held.entry.operations() & current.operations()
        if operations:
            result[capability] = operations
    return result


def is_behaveswell(capability: str) -> bool:
    """True for a BehavesWell capability, governed by its own contract (DL-236)."""
    definition = capability_definition(capability)
    return definition is not None and definition.behaveswell
