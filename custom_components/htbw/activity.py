"""Activity & Evidence from the records Core already keeps (WP-30B, CAP-090; DL-278; #234).

The first part of Core Explainability (Mode A, DL-194): what was changed, when and by whom, for
the Home, a Place or a Person, newest first. Nothing is recorded here and there is no new Store.
Each governed record already keeps its own dated evidence where it is owned (consent, caretakers,
connections, trackers, levels and permissions; the current Room Posture), household
configuration keeps what each Save changed (``change_history.py``, DL-279), and this module reads
them. **One Save is one item**, with what was different before and after. Every item therefore
has the provenance ``core_record``; nothing is reconstructed or inferred.

**Filtered before it is assembled** (Core Object Experience Standard, section 5). Home Assistant's
own logbook is not used, because it shows an integration's events to every account:

- **a Person's** is for that Person, signed in as themselves, and the caretaker looking after
  their page; nobody else, administrators included, is told whether there is any;
- **the Home's** is for administrators, who are the only ones who can set it up;
- **Guest's** is for administrators: what was chosen for Guest, and the requests of anybody the
  home didn't identify, with why (DL-307);
- **a Place's** Room Posture changes are for whoever may view its Room Posture. Who made one is
  said only to the one who did, because it tells where somebody was; its settings are for
  administrators. Who started, stopped or moved its music is said to household members who may
  ask what plays there, and not to Guests or a shared sign-in (DL-307).

A record from before Saves were recorded gives only its last change, without what it was
before. A record that can't be read makes
the whole list unreadable (``items`` is None), never shorter without saying so.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .authorization import ATTR_PERSON_ID, ATTR_USER_ID, PERSON_DOMAIN, linked_person_id
from .change_history import (
    ACTOR_REPAIRS,
    HISTORY_ASSET,
    HISTORY_HOME,
    HISTORY_LIMIT,
    HISTORY_PERSON,
    HISTORY_PLACE,
    change,
    change_history,
)
from .commissioning import merged_by_area
from .consent import records as consent_records
from .const import MERGED_ID_PREFIX, STORE_TRUTH
from .function_permissions import (
    LEGACY_FUNCTIONS,
    OPERATIONS,
    SECTION_FUNCTION_PERMISSIONS,
    function_permissions,
)
from .home_resources import SECTION_HOME_RESOURCES, home_resources
from .household_roles import GUEST_ROLE, SECTION_ROLES, role_registry
from .household_roles import SEED_NAMES as ROLE_NAMES
from .light_levels import light_history, lights_view
from .models import HTBWConfigEntry
from .music_requests import may_ask_what_plays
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
from .person_setup import NO_SETUP, SECTION_PEOPLE, household_content, people_setup, relationships
from .posture_control import (
    SECTION_ROOM_POSTURES,
    posture_view,
    stored_postures,
)
from .request_history import requests_made
from .room_postures import SECTION_POSTURES, posture_registry
from .room_volumes import volume_history, volumes_view
from .save_origin import saved_with
from .security_levels import (
    OWNER_CAPABILITY,
    OWNER_GUEST,
    OWNER_HOME,
    OWNER_PLACE,
    SECTION_SECURITY_LEVELS,
    keyed_capability,
    own_capability,
    security_levels,
)
from .tracker_records import SECTION_TRACKERS, tracker_permissions

# The most recent are sent; ``more`` says there are older ones.
ACTIVITY_LIMIT = HISTORY_LIMIT
PROVENANCE_CORE_RECORD = "core_record"

# Chosen for Guest, among the Home's own Saves.
_GUEST_FIELDS = frozenset({"persona", "web_search", "voice"})
_PERSON = "person:"
_PLACE = "place:"
_AUTOMATIC = {ACTOR_HOME_ASSISTANT, ACTOR_BEHAVESWELL}
KIND_SAVED = "saved"
KIND_MUSIC = "music"
# Done in the Place itself: another viewer isn't told who, or with what, as it says where.
_IN_THE_PLACE = frozenset({"posture", "volume", "light"})
BASIS_LEARNED = "volume_held"
BASIS_LIGHT_LEARNED = "light_held"
# What one Save can change together, and so is one item.
_TOGETHER = frozenset({KIND_SAVED, "permissions", "confirm", "levels", "connected", "disconnected"})
# All that is known of a Save made before they were recorded.
_LAST_ONLY = frozenset(
    {"person_setup", "home_setup"}
    | {
        f"{kind}_{what}"
        for kind in ("role", "posture")
        for what in ("created", "changed", "retired")
    }
)


@dataclass(frozen=True, slots=True)
class _Event:
    """One thing that was changed. ``name`` is what it is called, ``capability`` its kind."""

    at: str
    kind: str
    actor: str | None
    name: str | None = None
    capability: str | None = None
    basis: str | None = None
    changes: tuple[dict[str, Any], ...] = ()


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
        yield from _chosen(
            trust[SECTION_SECURITY_LEVELS][resource]["history"],
            "levels",
            lambda raw: raw["levels"],
            name=name,
            capability=capability,
        )


def _chosen(
    history: Iterable[Mapping[str, Any]],
    kind: str,
    chosen: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    *,
    name: str | None = None,
    capability: str | None = None,
) -> Iterable[_Event]:
    """One event for each entry of a history, with what differs from the entry before it."""
    before: Mapping[str, Any] = {}
    for raw in history:
        after = chosen(raw)
        yield _event(
            raw,
            kind,
            name=name,
            capability=capability,
            changes=tuple(
                change(
                    f"{kind}_{operation}",
                    before.get(operation),
                    after.get(operation),
                    name=name,
                    item=capability,
                )
                for operation in OPERATIONS
                if before.get(operation) != after.get(operation)
            ),
        )
        before = after


def _saves(household: Mapping[str, Any], subject: str) -> Iterable[_Event]:
    """What each Save changed; a Merged Place's are also those made on it in its Areas."""
    for owner, saves in change_history(household).items():
        for save in saves:
            if owner == subject or save["via"] == subject:
                yield _event(save, KIND_SAVED, basis=save["basis"], changes=tuple(save["changes"]))


def _names(groups: Iterable[Any]) -> dict[str, tuple[str | None, str | None]]:
    """What each device or service is called; what stands for itself has only its capability."""
    return {
        resource: (None if own_capability(resource) else group.name, group.capability)
        for group in groups
        for resource in group.resources
    }


def _connection(about: Mapping[str, str], *, now: bool) -> dict[str, Any]:
    return change("connection", not now, now, name=about["name"], item=about["capability"])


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
        for raw in consent.learning:
            yield _event(raw, str(raw["event"]), basis=raw.get("basis"))
        deletion = consent.deletion
        if deletion and deletion.get("status") == "deleted" and deletion.get("completed_at"):
            yield _Event(deletion["completed_at"], "voice_deleted", ACTOR_BEHAVESWELL)
    for connection in connections(trust):
        if connection.person_id != person_id:
            continue
        raw = trust[SECTION_CONNECTIONS][connection.key]
        about = {"name": connection.name, "capability": connection.capability}
        yield _event(
            raw["connected"], "connected", changes=(_connection(about, now=True),), **about
        )
        if raw["ended"] is not None:
            yield _event(
                raw["ended"],
                "disconnected",
                basis=raw["ended"]["basis"],
                changes=(_connection(about, now=False),),
                **about,
            )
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
    yield from _saves(household, f"{HISTORY_PERSON}{person_id}")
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
    roles = {r.role_id: r.name or ROLE_NAMES[r.role_id] for r in role_registry(household).values()}

    def _allowed(raw: Mapping[str, Any]) -> dict[str, list[str]]:
        return {o: [roles[r] for r in raw[o] if r in roles] for o in OPERATIONS}

    function_permissions(trust)
    for capability, raw in trust.get(SECTION_FUNCTION_PERMISSIONS, {}).items():
        yield from _chosen(
            raw["history"],
            "permissions",
            _allowed,
            capability=LEGACY_FUNCTIONS.get(capability, capability),
        )
    for key, (owner, _) in security_levels(trust).items():
        if owner == OWNER_CAPABILITY:
            yield from _chosen(
                trust[SECTION_SECURITY_LEVELS][key]["history"],
                "confirm",
                lambda raw: raw["levels"],
                capability=keyed_capability(key),
            )
    yield from _saves(household, HISTORY_HOME)
    _, groups = subject_vocabulary(hass, entry, trust, OWNER_HOME)
    yield from _level_events(trust, OWNER_HOME, _names(groups))
    home_resources(household)
    changed = household.get(SECTION_HOME_RESOURCES, {}).get("changed")
    if changed is not None:
        yield _event(changed, "home_setup")
    postures = {p.posture_id: p.shown_name for p in posture_registry(household).values()}
    for section, kind, names in (
        (SECTION_ROLES, "role", roles),
        (SECTION_POSTURES, "posture", postures),
    ):
        for identifier, raw in household.get(section, {}).items():
            for field in ("created", "changed", "retired"):
                if raw[field] is not None:
                    yield _event(raw[field], f"{kind}_{field}", name=names[identifier])


def _guest(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
) -> Iterable[_Event]:
    """What was chosen for Guest: part of the Home's Saves, and how sure to be there."""
    for event in _saves(household, HISTORY_HOME):
        changes = tuple(
            # On Guest's own page, the setting alone says what it was.
            {**c, "name": None}
            for c in event.changes
            if c["field"] == "house_playlist"
            or (
                c["name"] == "Guest"
                and (c["field"] in _GUEST_FIELDS or c["field"].startswith("music_"))
            )
        )
        if changes:
            yield replace(event, changes=changes)
    _, groups = subject_vocabulary(hass, entry, trust, OWNER_GUEST)
    yield from _level_events(trust, OWNER_GUEST, _names(groups))


def _requests(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    household: Mapping[str, Any],
    subject: str,
) -> tuple[list[dict[str, Any]], dict[str, int] | None]:
    """Music started, stopped or moved by asking, newest first (DL-307), and Guest's count.

    How somebody was known is for them, their caretaker and, where nobody was, administrators.
    """
    if subject == OWNER_HOME or subject.startswith(HISTORY_ASSET):
        return [], None
    made = requests_made(entry)
    viewer = linked_person_id(hass, user)
    role = people_setup(household).get(viewer or "", NO_SETUP).effective_role
    named = is_administrator(user) or (viewer is not None and role != GUEST_ROLE)
    called = person_names(hass)
    count = None
    if subject == OWNER_GUEST:
        found = [r for r in made if r["person"] is None]
        count = {"requests": len(made), "unidentified": len(found)}
    elif subject.startswith(_PERSON):
        found = [r for r in made if r["person"] == subject.removeprefix(_PERSON)]
    else:
        place_id = subject.removeprefix(_PLACE)
        if not may_ask_what_plays(hass, entry, user, place_id):
            return [], None
        found = [r for r in made if place_id in (r["place"], r["to"])]
    items = []
    for made_by in reversed(found[-ACTIVITY_LIMIT:]):
        person_id = made_by["person"]
        if person_id is None:
            actor: dict[str, Any] = {"who": "guest", "name": None}
        elif person_id == viewer:
            actor = {"who": "you", "name": None}
        elif not named:
            actor = {"who": "someone", "name": None}
        elif person_id in called:
            actor = {"who": "person", "name": called[person_id]}
        else:
            actor = {"who": "unknown", "name": None}
        # Nobody's request is nobody's own, also for an account without a Person.
        private = subject.startswith(_PLACE) and (person_id is None or person_id != viewer)
        hidden = private and not named
        items.append(
            {
                "at": made_by["at"],
                "kind": f"{KIND_MUSIC}_{made_by['act']}",
                "name": made_by["what"],
                "capabilities": [],
                "basis": None,
                "changes": [change("music_place", made_by["place_name"], made_by["to_name"])]
                if made_by["to"] is not None
                else [],
                "actor": actor,
                "with": None,
                "provenance": PROVENANCE_CORE_RECORD,
                "request": {
                    "place": made_by["place_name"],
                    "voice": made_by["voice"],
                    "followed": made_by.get("followed", False),
                    "asked_in": None if hidden else made_by["asked_in"],
                    # Where it came from (DL-309); not in older records.
                    **{
                        f: None if hidden else made_by.get(f) for f in ("with", "device", "account")
                    },
                    "known": None
                    if private
                    else {f: made_by[f] for f in ("how", "why", "band", "match", "devices")},
                },
            }
        )
    return items, count


def _volumes(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str
) -> Iterable[_Event]:
    """What was set or learned for its speaker, for whoever may see the volumes (DL-300)."""
    if volumes_view(hass, entry, place_id, user) is None:
        return
    for raw in volume_history(entry, place_id):
        learned = raw["learned"]
        yield _Event(
            raw["at"],
            "volume",
            ACTOR_BEHAVESWELL if learned else raw["user"],
            name=raw["volume"],
            basis=BASIS_LEARNED if learned else None,
            changes=(
                change(
                    f"volume_{raw['volume']}",
                    raw["was"],
                    raw["now"],
                    # Whose it is, where a Room uses several together (DL-308).
                    name=(
                        state.name
                        if (state := hass.states.get(raw.get("speaker", ""))) is not None
                        else raw.get("speaker")
                    ),
                ),
            ),
        )


def _color(look: Mapping[str, Any]) -> str | None:
    """A light's color as one value: what kind it is, and its numbers."""
    return next(
        (
            " ".join([kind, *(f"{n:g}" for n in (held if isinstance(held, list) else [held]))])
            for kind, held in (look["color"] or {}).items()
        ),
        None,
    )


def _lights(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str
) -> Iterable[_Event]:
    """What each light comes back to, as it was set or learned, for whoever may see it (DL-305)."""
    if lights_view(hass, entry, place_id, user) is None:
        return
    for name, raw in light_history(hass, entry, place_id):
        was, now = raw["was"] or {"level": None, "color": None}, raw["now"]
        # Everything Core 0.45.0 recorded was learned.
        learned = raw.get("learned", True)
        changes = [change("light_level", was["level"], now["level"])]
        if (before := _color(was)) != (after := _color(now)):
            changes.append(change("light_color", before, after))
        yield _Event(
            raw["at"],
            "light",
            ACTOR_BEHAVESWELL if learned else raw["user"],
            name=name,
            basis=BASIS_LIGHT_LEARNED if learned else None,
            changes=tuple(c for c in changes if c["before"] != c["after"]),
        )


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
        yield from _saves(household, f"{HISTORY_PLACE}{place_id}")
    yield from _volumes(hass, entry, user, place_id)
    yield from _lights(hass, entry, user, place_id)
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
        before: str | None = None
        for held in [*raw["history"], raw]:
            was, before = before, held["posture"]
            # A Merged Place's are the ones made on it; what an Area did before stays its own.
            if held["posture"] is not None and (not merged or held["via"] == place_id):
                name = names.get(held["posture"])
                yield _Event(
                    held["at"],
                    "posture",
                    held["user"],
                    name=name,
                    changes=(change("posture", names.get(was) if was else None, name),),
                )


@dataclass(slots=True)
class _Item:
    """What is shown as one: usually an event, or everything one Save changed."""

    at: str
    actor: str | None
    basis: str | None
    kinds: list[str]
    names: list[str]
    capabilities: list[str]
    changes: list[dict[str, Any]]

    def add(self, event: _Event) -> None:
        """Add an event, keeping nothing twice."""
        for held, new in (
            (self.kinds, [event.kind]),
            (self.names, [event.name]),
            (self.capabilities, [event.capability]),
        ):
            held.extend(n for n in new if n is not None and n not in held)
        self.changes.extend(c for c in event.changes if c not in self.changes)


def _collected(events: Iterable[_Event]) -> list[_Item]:
    """Newest first, with what one save changed together as one item."""
    found = list(events)
    if any(dt_util.parse_datetime(event.at) is None for event in found):
        raise ValueError("A record's time is malformed")
    saves = {(event.at, event.actor) for event in found if event.kind == KIND_SAVED}
    together: dict[tuple[Any, ...], _Item] = {}
    for event in found:
        # The same Save, recorded with all it changed.
        if event.kind in _LAST_ONLY and (event.at, event.actor) in saves:
            continue
        key: tuple[Any, ...] = (event.at, event.actor, event.basis)
        if event.kind not in _TOGETHER:
            key = (*key, event.kind, event.name, event.capability)
        together.setdefault(key, _Item(event.at, event.actor, event.basis, [], [], [], [])).add(
            event
        )
    return sorted(
        together.values(),
        key=lambda item: dt_util.as_utc(dt_util.parse_datetime(item.at, raise_on_error=True)),
        reverse=True,
    )


async def _async_actor(
    hass: HomeAssistant, viewer: User, actor: str | None, *, named: bool
) -> dict[str, Any]:
    """Who did it, read live: a Person's own sign-in names them; another account is only that."""
    if actor == viewer.id:
        if linked_person_id(hass, viewer) is None:
            # A shared sign-in, such as a kiosk's: the account is known, not who used it.
            return {"who": "account", "name": viewer.name}
        return {"who": "you", "name": None}
    if actor in _AUTOMATIC:
        return {"who": "automatic", "name": None}
    if actor == ACTOR_REPAIRS:
        return {"who": "repairs", "name": None}
    if not named:
        return {"who": "someone", "name": None}
    for state in hass.states.async_all(PERSON_DOMAIN):
        if state.attributes.get(ATTR_USER_ID) == actor and state.attributes.get(ATTR_PERSON_ID):
            return {"who": "person", "name": state.name}
    account = await hass.auth.async_get_user(actor) if actor else None
    if account is not None and account.name:
        return {"who": "account", "name": account.name}
    return {"who": "unknown", "name": None}


async def async_activity_view(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    subject: str,
    *,
    changes_assets: bool = False,
) -> dict[str, Any] | None:
    """What was changed there, as this viewer may see it; None when it isn't theirs to see.

    An Asset's is for whoever may change Assets, which ``asset_records`` decides and passes as
    ``changes_assets``. Every other request for one is refused.
    """
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    person_id = subject.removeprefix(_PERSON) if subject.startswith(_PERSON) else None
    if person_id is not None:
        if linked_person_id(hass, user) != person_id and not acts_as_caretaker(
            hass, entry, user, person_id
        ):
            return None
    elif subject.startswith(_PLACE):
        place_id = subject.removeprefix(_PLACE)
        if (
            not is_administrator(user)
            and not posture_view(hass, entry, place_id, user).get("can_view")
            and volumes_view(hass, entry, place_id, user) is None
            and not may_ask_what_plays(hass, entry, user, place_id)
        ):
            return None
    elif subject.startswith(HISTORY_ASSET):
        if not changes_assets:
            return None
    elif subject not in (OWNER_HOME, OWNER_GUEST) or not is_administrator(user):
        return None
    if household is None or trust is None:
        return {"items": None, "more": False}
    try:
        if person_id is not None:
            found = _collected(_person(hass, entry, household, trust, person_id))
        elif subject.startswith(HISTORY_ASSET):
            found = _collected(_saves(household, subject))
        elif subject == OWNER_GUEST:
            found = _collected(_guest(hass, entry, household, trust))
        elif subject == OWNER_HOME:
            found = _collected(_home(hass, entry, household, trust))
        else:
            found = _collected(_place(hass, entry, user, household, trust, place_id))
        requests, count = _requests(hass, entry, user, household, subject)
    except ValueError:
        return {"items": None, "more": False}
    stores = entry.runtime_data.stores
    assert stores is not None
    truth = stores.stores[STORE_TRUTH].document
    kept = (household, trust, truth["content"] if truth else {})
    changed = [
        {
            "at": item.at,
            # Several kinds in one Save are simply a Save.
            "kind": item.kinds[0] if len(item.kinds) == 1 else KIND_SAVED,
            "name": item.names[0] if len(item.names) == 1 else None,
            "capabilities": item.capabilities,
            "basis": item.basis,
            "changes": item.changes,
            "actor": await _async_actor(
                hass, user, item.actor, named=_IN_THE_PLACE.isdisjoint(item.kinds)
            ),
            # Where somebody else did this isn't said, so nor is what with.
            "with": saved_with(kept, item.at, item.actor)
            if _IN_THE_PLACE.isdisjoint(item.kinds) or item.actor == user.id
            else None,
            "provenance": PROVENANCE_CORE_RECORD,
        }
        for item in found[:ACTIVITY_LIMIT]
    ]
    view: dict[str, Any] = {
        "items": sorted(
            [*changed, *requests],
            key=lambda i: dt_util.as_utc(dt_util.parse_datetime(i["at"], raise_on_error=True)),
            reverse=True,
        ),
        "more": len(found) > ACTIVITY_LIMIT,
    }
    return view if count is None else {**view, "identified": count}
