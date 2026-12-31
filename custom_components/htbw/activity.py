"""Activity & Evidence from the records Core already keeps (WP-30B, CAP-090; DL-278; #234).

The first part of Core Explainability (Mode A, DL-194): what was changed, when and by whom, for
the Home, a Place or a Person, newest first. Nothing is recorded here and there is no new Store.
Each governed record already keeps its own dated evidence where it is owned (consent, caretakers,
connections, trackers, levels and permissions; the current Room Posture), and this module reads
it. Every item therefore has the provenance ``core_record``; nothing is reconstructed or inferred.

**Filtered before it is assembled** (Core Object Experience Standard, section 5). Home Assistant's
own logbook is not used, because it shows an integration's events to every account:

- **a Person's** is for that Person, signed in as themselves, and the caretaker looking after
  their page; nobody else, administrators included, is told whether there is any;
- **the Home's** is for administrators, who are the only ones who can set it up;
- **a Place's** Room Posture changes are for whoever may view its Room Posture. Who made one is
  said only to the one who did, because it tells where somebody was; its settings are for
  administrators.

A record that keeps only its last change gives only that one. A record that can't be read makes
the whole list unreadable (``items`` is None), never shorter without saying so.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .authorization import ATTR_PERSON_ID, ATTR_USER_ID, PERSON_DOMAIN, linked_person_id
from .commissioning import merged_by_area
from .consent import records as consent_records
from .const import MERGED_ID_PREFIX, STORE_TRUTH
from .function_permissions import (
    LEGACY_FUNCTIONS,
    SECTION_FUNCTION_PERMISSIONS,
    function_permissions,
)
from .home_resources import SECTION_HOME_RESOURCES, home_resources
from .household_roles import SECTION_ROLES, role_registry
from .household_roles import SEED_NAMES as ROLE_NAMES
from .models import HTBWConfigEntry
from .operational_trust_setup import subject_vocabulary
from .people import person_names
from .person_access import is_administrator
from .person_connections import SECTION_CONNECTIONS, connections
from .person_lifecycle import (
    ACTOR_BEHAVESWELL,
    ACTOR_HOME_ASSISTANT,
    acts_as_caretaker,
    trust_content,
)
from .person_setup import SECTION_PEOPLE, household_content, people_setup, relationships
from .posture_control import (
    SECTION_ROOM_POSTURES,
    posture_view,
    stored_postures,
)
from .room_postures import SECTION_POSTURES, posture_registry
from .security_levels import (
    OWNER_CAPABILITY,
    OWNER_HOME,
    OWNER_PLACE,
    SECTION_SECURITY_LEVELS,
    keyed_capability,
    own_capability,
    security_levels,
)
from .tracker_records import SECTION_TRACKERS, tracker_permissions

# The most recent are sent; ``more`` says there are older ones.
ACTIVITY_LIMIT = 50
PROVENANCE_CORE_RECORD = "core_record"

_PERSON = "person:"
_PLACE = "place:"
_AUTOMATIC = {ACTOR_HOME_ASSISTANT, ACTOR_BEHAVESWELL}


@dataclass(frozen=True, slots=True)
class _Event:
    """One thing that was changed. ``name`` is what it is called, ``capability`` its kind."""

    at: str
    kind: str
    actor: str | None
    name: str | None = None
    capability: str | None = None
    basis: str | None = None


def _event(raw: Any, kind: str, **about: Any) -> _Event:
    """The event in a record's own ``{"at", "actor"}``; ``ValueError`` if it has neither."""
    if not isinstance(raw, Mapping) or not all(
        isinstance(raw.get(f), str) for f in ("at", "actor")
    ):
        raise ValueError("A record's evidence is malformed")
    return _Event(raw["at"], kind, raw["actor"], **about)


def _level_events(
    trust: Mapping[str, Any], owner: str, names: Mapping[str, tuple[str | None, str | None]]
) -> Iterable[_Event]:
    """Changes to how sure to be, for each of this owner's that ``names`` knows."""
    held = security_levels(trust)
    for resource, (whose, _) in held.items():
        if whose != owner or resource not in names:
            continue
        name, capability = names[resource]
        for raw in trust[SECTION_SECURITY_LEVELS][resource]["history"]:
            yield _event(raw, "levels", name=name, capability=capability)


def _names(groups: Iterable[Any]) -> dict[str, tuple[str | None, str | None]]:
    """What each device or service is called; what stands for itself has only its capability."""
    return {
        resource: (None if own_capability(resource) else group.name, group.capability)
        for group in groups
        for resource in group.resources
    }


def _person(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    person_id: str,
) -> Iterable[_Event]:
    for consent in consent_records(trust):
        if consent.person_id != person_id:
            continue
        for raw in consent.history:
            yield _event(raw, f"consent_{raw.get('event')}", basis=raw.get("basis"))
        deletion = consent.deletion
        if deletion and deletion.get("status") == "deleted" and deletion.get("completed_at"):
            yield _Event(deletion["completed_at"], "voice_deleted", ACTOR_BEHAVESWELL)
    for connection in connections(trust):
        if connection.person_id != person_id:
            continue
        raw = trust[SECTION_CONNECTIONS][connection.key]
        about = {"name": connection.name, "capability": connection.capability}
        yield _event(raw["connected"], "connected", **about)
        if raw["ended"] is not None:
            yield _event(raw["ended"], "disconnected", basis=raw["ended"]["basis"], **about)
    for tracker in tracker_permissions(trust):
        if tracker.person_id != person_id:
            continue
        state = hass.states.get(tracker.tracker)
        for raw in trust[SECTION_TRACKERS][tracker.key]["history"]:
            yield _event(
                raw,
                f"tracker_{raw['event']}",
                name=state.name if state else None,
                basis=raw["basis"],
            )
    called = person_names(hass)
    for relationship in relationships(household):
        if not relationship.for_person or relationship.subject_id != person_id:
            continue
        name = called.get(relationship.caretaker_id)
        yield _event(relationship.assigned, "caretaker_assigned", name=name)
        if relationship.revoked is not None:
            yield _event(
                relationship.revoked,
                "caretaker_removed",
                name=name,
                basis=relationship.revoked["basis"],
            )
    people_setup(household)
    changed = household.get(SECTION_PEOPLE, {}).get(person_id, {}).get("changed")
    if changed is not None:
        yield _event(changed, "person_setup")
    # Named from every connection there has been, so a level outlives the service it was for.
    names: dict[str, tuple[str | None, str | None]] = {
        c.resource: (c.name, c.capability) for c in connections(trust) if c.person_id == person_id
    }
    _, groups = subject_vocabulary(hass, entry, trust, f"{_PERSON}{person_id}")
    yield from _level_events(trust, person_id, names | _names(groups))


def _home(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
) -> Iterable[_Event]:
    function_permissions(trust)
    for capability, raw in trust.get(SECTION_FUNCTION_PERMISSIONS, {}).items():
        for change in raw["history"]:
            yield _event(
                change, "permissions", capability=LEGACY_FUNCTIONS.get(capability, capability)
            )
    for key, (owner, _) in security_levels(trust).items():
        if owner == OWNER_CAPABILITY:
            for change in trust[SECTION_SECURITY_LEVELS][key]["history"]:
                yield _event(change, "confirm", capability=keyed_capability(key))
    _, groups = subject_vocabulary(hass, entry, trust, OWNER_HOME)
    yield from _level_events(trust, OWNER_HOME, _names(groups))
    home_resources(household)
    changed = household.get(SECTION_HOME_RESOURCES, {}).get("changed")
    if changed is not None:
        yield _event(changed, "home_setup")
    roles = {r.role_id: r.name or ROLE_NAMES[r.role_id] for r in role_registry(household).values()}
    postures = {p.posture_id: p.shown_name for p in posture_registry(household).values()}
    for section, kind, names in (
        (SECTION_ROLES, "role", roles),
        (SECTION_POSTURES, "posture", postures),
    ):
        for identifier, raw in household.get(section, {}).items():
            for field in ("created", "changed", "retired"):
                if raw[field] is not None:
                    yield _event(raw[field], f"{kind}_{field}", name=names[identifier])


def _place(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    place_id: str,
) -> Iterable[_Event]:
    if is_administrator(user):
        _, groups = subject_vocabulary(hass, entry, trust, f"{_PLACE}{place_id}")
        yield from _level_events(trust, OWNER_PLACE, _names(groups))
    if not posture_view(hass, entry, place_id, user).get("can_view"):
        return
    if (stored := stored_postures(entry)) is None:
        raise ValueError("The current postures cannot be read")
    stores = entry.runtime_data.stores
    assert stores is not None
    document = stores.stores[STORE_TRUTH].document
    assert document is not None
    names = {p.posture_id: p.shown_name for p in posture_registry(household).values()}
    merged = place_id.startswith(MERGED_ID_PREFIX)
    areas = (
        [a for a, m in merged_by_area(entry).items() if m.merged_id == place_id]
        if merged
        else [place_id]
    )
    kept = document["content"].get(SECTION_ROOM_POSTURES, {})
    for area_id in areas:
        if area_id not in kept:
            continue
        if area_id not in stored:
            raise ValueError("A stored posture is malformed")
        raw = kept[area_id]
        for change in [*raw["history"], raw]:
            # A Merged Place's are the ones made on it; what an Area did before stays its own.
            if change["posture"] is not None and (not merged or change["via"] == place_id):
                yield _Event(
                    change["at"],
                    "posture",
                    change["user"],
                    name=names.get(change["posture"]),
                )


def _collected(events: Iterable[_Event]) -> list[tuple[_Event, list[str]]]:
    """Newest first, with what one save changed together as one item."""
    together: dict[tuple[Any, ...], tuple[_Event, list[str]]] = {}
    for event in events:
        if dt_util.parse_datetime(event.at) is None:
            raise ValueError("A record's time is malformed")
        many = event.kind in ("permissions", "confirm")
        key = (event.at, event.kind, event.actor, event.basis) + (
            () if many else (event.name, event.capability)
        )
        capabilities = together.setdefault(key, (event, []))[1]
        if event.capability is not None and event.capability not in capabilities:
            capabilities.append(event.capability)
    return sorted(
        together.values(),
        key=lambda item: dt_util.as_utc(dt_util.parse_datetime(item[0].at, raise_on_error=True)),
        reverse=True,
    )


async def _async_actor(
    hass: HomeAssistant, viewer: User, actor: str | None, *, named: bool
) -> dict[str, Any]:
    """Who did it, read live: the viewer, a Person or account by name, Core, or unknown."""
    if actor == viewer.id:
        return {"who": "you", "name": None}
    if actor in _AUTOMATIC:
        return {"who": "automatic", "name": None}
    if not named:
        return {"who": "someone", "name": None}
    for state in hass.states.async_all(PERSON_DOMAIN):
        if state.attributes.get(ATTR_USER_ID) == actor and state.attributes.get(ATTR_PERSON_ID):
            return {"who": "person", "name": state.name}
    account = await hass.auth.async_get_user(actor) if actor else None
    if account is not None and account.name:
        return {"who": "person", "name": account.name}
    return {"who": "unknown", "name": None}


async def async_activity_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any] | None:
    """What was changed there, as this viewer may see it; None when it isn't theirs to see."""
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    person_id = subject.removeprefix(_PERSON) if subject.startswith(_PERSON) else None
    if person_id is not None:
        if linked_person_id(hass, user) != person_id and not acts_as_caretaker(
            hass, entry, user, person_id
        ):
            return None
    elif subject.startswith(_PLACE):
        place_id = subject.removeprefix(_PLACE)
        if not is_administrator(user) and not posture_view(hass, entry, place_id, user).get(
            "can_view"
        ):
            return None
    elif subject != OWNER_HOME or not is_administrator(user):
        return None
    if household is None or trust is None:
        return {"items": None, "more": False}
    try:
        if person_id is not None:
            found = _collected(_person(hass, entry, household, trust, person_id))
        elif subject == OWNER_HOME:
            found = _collected(_home(hass, entry, household, trust))
        else:
            found = _collected(_place(hass, entry, user, household, trust, place_id))
    except ValueError:
        return {"items": None, "more": False}
    return {
        "items": [
            {
                "at": event.at,
                "kind": event.kind,
                "name": event.name,
                "capabilities": capabilities,
                "basis": event.basis,
                "actor": await _async_actor(hass, user, event.actor, named=event.kind != "posture"),
                "provenance": PROVENANCE_CORE_RECORD,
            }
            for event, capabilities in found[:ACTIVITY_LIMIT]
        ],
        "more": len(found) > ACTIVITY_LIMIT,
    }
