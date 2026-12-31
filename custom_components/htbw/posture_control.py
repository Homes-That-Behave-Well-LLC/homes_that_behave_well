"""Room Posture at a Place: participation (Place Setup) and current posture (Overview).

DL-236 established the three owners; DL-238 (the Owner's GAP-52 and GAP-53 resolutions)
makes the current posture survive a restart and keeps a Merged Place and its Areas on one
posture.

**Place Setup** records whether a Place uses Room Postures, as ``room_postures`` in the
Place's own record in ``htbw.household``; only a native Home Assistant administrator
changes it (DL-227), through the one verified commit every Place change uses (CR-2). A
Merged Place has the same flag in its own record and decides for all of its Areas.

**Place Overview** shows the current posture and changes it. Changing it is the **Room
Posture** function's Control operation (function-first permissions, DL-235): the signed-in
user's linked Person must hold a role the household permitted. Administrator status alone
permits nothing, and a user with no linked Person is not a resolved Person, so nothing is
permitted (no Guest fallback for a signed-in change). Seeing it needs View or Control.
Changing the current posture changes operational state only: never Place Setup, the
vocabulary or any default, and it creates no behaviour (Concierge owns that, WP-60).

**Current posture is operational state** (DL-238, GAP-52). It is kept in ``htbw.truth``,
the approved operational-records Store (Foundation contract, FR-05; its minimum portion,
Room Posture current state only), never in configuration. Only Physical Places hold a
posture; a Merged Place's posture is its Areas' common posture. At every read the record
is checked: the Place exists, takes part, and the posture is still active; otherwise the
Place's posture is *not established* and the stored record is kept as evidence. A restart
restores the record by reading it; nothing is replayed and no behaviour runs. If the
Store cannot be read, the posture is unavailable and every change is refused (fail
closed, C5); the rest of BehavesWell Core continues.

.. code-block:: text

    htbw.truth: {"room_postures": {"<area_id>": {
        "posture": "<posture id>" | null, "at": "<iso>", "actor": "<person id>" | null,
        "user": "<user id>", "via": "<merged id>" | null,
        "history": [{"posture", "at", "actor", "user", "via"}, ...]}}}

**Merged Places** (DL-238, GAP-53). While a Merge is active its Areas take part as the
Merged Place does, and share one effective posture: a change on the Merged Place is
written to every Area in one verified commit; an Area of an active Merge is changed only
through its Merged Place (it is shown through it already). Turning Room Postures on for a
Merged Place turns it on for its Areas in the same change; where the Areas' postures
differ the household chooses the posture then, and none is picked for it. Unmerge changes
nothing here: each Area keeps the posture it had and changes on its own afterwards.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .authorization import is_household_user, linked_person_id
from .capability_catalog import (
    CatalogEntry,
    effective_operations,
    live_catalog,
    stored_catalog,
)
from .change_history import HISTORY_PLACE, SavedBy
from .commissioning import (
    CommissioningError,
    MergedPlace,
    merged_by_area,
    merged_places,
    place_record_for,
    place_records,
)
from .const import MERGED_ID_PREFIX, STORE_TRUTH, StoreCondition
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    FunctionOutcome,
    evaluate_function,
)
from .household_energy import energy_configured
from .models import HTBWConfigEntry
from .person_lifecycle import trust_content
from .person_setup import household_content
from .room_postures import (
    CONF_ROOM_POSTURES,
    FUNCTION_ROOM_POSTURE,
    CurrentPosture,
    active_postures,
    participates,
)
from .storage import PlaceRecord, RecordChange, put

SECTION_ROOM_POSTURES = "room_postures"
HISTORY_LIMIT = 20
_RECORD_FIELDS = {"posture", "at", "actor", "user", "via", "history"}
_EVENT_FIELDS = _RECORD_FIELDS - {"history"}

ERR_NOT_AUTHORIZED = "not_authorized"
ERR_NOT_FOUND = "not_found"
ERR_NOT_SUPPORTED = "posture_not_supported"
ERR_NOT_PARTICIPATING = "posture_not_participating"
ERR_NO_POSTURE = "no_such_posture"
ERR_UNREADABLE = "unreadable_room"
ERR_NOT_SAVED = "not_saved"
ERR_MERGED_MEMBER = "posture_merged_member"
ERR_CHOICE_REQUIRED = "posture_choice_required"
ERR_UNAVAILABLE = "posture_unavailable"


class PostureControlError(Exception):
    """A Room Posture change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ActingAs:
    """Who changes a posture when it isn't the signed-in account's own Person: somebody known
    by their PIN at a shared screen, or nobody known, as the Guest role may be permitted.
    ``permits`` is asked again as the change is saved."""

    person_id: str | None
    account_id: str
    permits: Callable[[], bool]


# --- Stored current posture (htbw.truth) -----------------------------------------------


@dataclass(frozen=True, slots=True)
class StoredPosture:
    """A Physical Place's stored current posture (None: ended or never chosen)."""

    posture_id: str | None
    at: str
    actor_person_id: str | None
    via: str | None


def _valid_event(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) >= _EVENT_FIELDS
        and (raw["posture"] is None or isinstance(raw["posture"], str))
        and isinstance(raw["at"], str)
        and (raw["actor"] is None or isinstance(raw["actor"], str))
        and isinstance(raw["user"], str)
        and (raw["via"] is None or isinstance(raw["via"], str))
    )


def _parse_record(raw: Any) -> StoredPosture:
    if not (
        _valid_event(raw)
        and set(raw) == _RECORD_FIELDS
        and isinstance(raw["history"], list)
        and all(_valid_event(e) and set(e) == _EVENT_FIELDS for e in raw["history"])
    ):
        raise ValueError("Malformed Room Posture record")
    return StoredPosture(raw["posture"], raw["at"], raw["actor"], raw["via"])


def _truth_store(entry: HTBWConfigEntry) -> Any:
    stores = entry.runtime_data.stores
    return None if stores is None else stores.stores.get(STORE_TRUTH)


def truth_readable(entry: HTBWConfigEntry) -> bool:
    """Whether the stored current postures can be read now."""
    store = _truth_store(entry)
    return store is not None and store.readable


def truth_writable(entry: HTBWConfigEntry) -> bool:
    """Whether a posture change can be written now (the Store accepts commits)."""
    store = _truth_store(entry)
    return store is not None and store.condition is StoreCondition.READY


def stored_postures(entry: HTBWConfigEntry) -> dict[str, StoredPosture] | None:
    """Every readable stored record by area_id; None if ``htbw.truth`` cannot be read.

    A malformed record is left out (that Place's posture is not established); it stays
    stored as evidence.
    """
    store = _truth_store(entry)
    if store is None or not store.readable or store.document is None:
        return None
    section = store.document["content"].get(SECTION_ROOM_POSTURES, {})
    if not isinstance(section, dict):
        return {}
    result: dict[str, StoredPosture] = {}
    for area_id, raw in section.items():
        try:
            result[area_id] = _parse_record(raw)
        except ValueError:
            continue
    return result


def write_postures(
    content: dict[str, Any],
    area_ids: list[str],
    posture_id: str | None,
    *,
    at: str,
    actor: str | None,
    user: str,
    via: str | None,
) -> None:
    """Record one posture for these Places, keeping each one's earlier records as history."""
    section = content.setdefault(SECTION_ROOM_POSTURES, {})
    if not isinstance(section, dict):
        raise ValueError(f"{SECTION_ROOM_POSTURES} must be a mapping")
    for area_id in area_ids:
        previous = section.get(area_id)
        history: list[dict[str, Any]] = []
        try:
            _parse_record(previous)
        except ValueError:
            # Nothing stored, or a record that cannot be read: a new choice starts afresh.
            previous = None
        if isinstance(previous, dict):
            history = [dict(e) for e in previous["history"]]
            history.append({k: previous[k] for k in sorted(_EVENT_FIELDS)})
        section[area_id] = {
            "posture": posture_id,
            "at": at,
            "actor": actor,
            "user": user,
            "via": via,
            "history": history[-HISTORY_LIMIT:],
        }


# --- Participation ----------------------------------------------------------------------


def _merged_participates(merged: MergedPlace) -> bool:
    try:
        return participates(merged.record.data)
    except ValueError:
        return False


def participating_places(entry: HTBWConfigEntry) -> dict[str, PlaceRecord]:
    """Every Physical Place that uses Room Postures now, by area_id.

    An Area of an active Merge takes part as its Merged Place does (DL-238). A Place whose
    stored choice cannot be read does not take part (fail closed).
    """
    members = merged_by_area(entry)
    result: dict[str, PlaceRecord] = {}
    for record in place_records(entry):
        merged = members.get(record.key)
        if merged is not None:
            if _merged_participates(merged):
                result[record.key] = record
            continue
        try:
            if participates(record.data):
                result[record.key] = record
        except ValueError:
            continue
    return result


def live_capabilities(
    entry: HTBWConfigEntry, *, room_postures: bool = False
) -> dict[str, CatalogEntry]:
    """The live capability view: Home Assistant's now, and Room Posture while a Place uses it.

    ``room_postures`` counts Room Posture as in use already: a Merged Place being turned on
    is checked as it will be once its change is saved.
    """
    return live_catalog(
        entry.runtime_data.capabilities,
        room_postures=room_postures or bool(participating_places(entry)),
        household_energy=energy_configured(entry.runtime_data.energy),
    )


def household_catalog(
    entry: HTBWConfigEntry, *, room_postures: bool = False
) -> dict[str, frozenset[str]]:
    """Each function available now, with the operations it supports (DL-237).

    What the administrator's last Refresh recorded and Home Assistant still has; a record
    that cannot be read makes nothing available (fail closed).
    """
    try:
        _refreshed, stored = stored_catalog(household_content(entry) or {})
    except ValueError:
        stored = {}
    return effective_operations(stored, live_capabilities(entry, room_postures=room_postures))


def _active_ids(entry: HTBWConfigEntry) -> dict[str, str] | None:
    try:
        return {p.posture_id: p.shown_name for p in active_postures(household_content(entry) or {})}
    except ValueError:
        return None


def current_postures(entry: HTBWConfigEntry) -> dict[str, CurrentPosture]:
    """Each Physical Place's effective current posture, checked as it is read (DL-238).

    A Place has one only if it takes part, its stored posture is still active, and, in an
    active Merge, every Area of the Merge holds the same posture. Anything else is not
    established. A Merged Place holds none of its own: see ``merged_current``.
    """
    stored = stored_postures(entry)
    active = _active_ids(entry)
    if stored is None or active is None:
        return {}
    places = participating_places(entry)
    members = merged_by_area(entry)
    result: dict[str, CurrentPosture] = {}
    for area_id in places:
        held = stored.get(area_id)
        if held is None or held.posture_id is None or held.posture_id not in active:
            continue
        merged = members.get(area_id)
        if merged is not None and not _agree(merged, stored):
            continue
        result[area_id] = CurrentPosture(held.posture_id, held.at, held.actor_person_id or "")
    return result


def _agree(merged: MergedPlace, stored: Mapping[str, StoredPosture]) -> bool:
    values = {(stored[a].posture_id if a in stored else None) for a in merged.area_ids}
    return len(values) == 1


def effective_posture(entry: HTBWConfigEntry, area_id: str) -> str | None:
    """The posture a device in this Physical Place evaluates (DL-238 decision 4)."""
    current = current_postures(entry).get(area_id)
    return current.posture_id if current is not None else None


def postures_in_use(entry: HTBWConfigEntry) -> dict[str, list[str]]:
    """Each posture that is some Place's current posture, with those Places' area_ids."""
    in_use: dict[str, list[str]] = {}
    for area_id, current in current_postures(entry).items():
        in_use.setdefault(current.posture_id, []).append(area_id)
    return in_use


def _member_values(
    merged: MergedPlace, stored: Mapping[str, StoredPosture], active: Mapping[str, str]
) -> dict[str, str | None]:
    """Each Area's own established posture before it shares the Merged Place's."""
    values: dict[str, str | None] = {}
    for area_id in merged.area_ids:
        held = stored.get(area_id)
        posture = held.posture_id if held is not None else None
        values[area_id] = posture if posture in active else None
    return values


# --- Authorization ----------------------------------------------------------------------


def _decide(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    operation: str,
    *,
    room_postures: bool = False,
) -> FunctionOutcome:
    """The user's linked Person's role decision for one Room Posture operation."""
    if not is_household_user(user):
        return FunctionOutcome.NOT_PERMITTED
    person_id = linked_person_id(hass, user)
    if person_id is None:
        return FunctionOutcome.NO_ROLE
    stores = entry.runtime_data.stores
    decision = evaluate_function(
        household_content(entry),
        trust_content(stores) if stores is not None else None,
        household_catalog(entry, room_postures=room_postures),
        resolved_person_id=person_id,
        function=FUNCTION_ROOM_POSTURE,
        operation=operation,
    )
    return decision.outcome


def _merged(entry: HTBWConfigEntry, merged_id: str) -> MergedPlace:
    for record, merged in merged_places(entry):
        if record.key == merged_id:
            if merged is None:
                raise PostureControlError(ERR_UNREADABLE)
            return merged
    raise PostureControlError(ERR_NOT_FOUND)


def _scope(entry: HTBWConfigEntry, area_id: str) -> tuple[PlaceRecord, MergedPlace | None]:
    """The record a posture Place is configured in, and its Merge for a Merged Place.

    An Area of an active Merge is reached only through its Merged Place.
    """
    if area_id.startswith(MERGED_ID_PREFIX):
        merged = _merged(entry, area_id)
        return merged.record, merged
    if area_id in merged_by_area(entry):
        raise PostureControlError(ERR_MERGED_MEMBER)
    record = place_record_for(entry, area_id)
    if record is None:
        raise PostureControlError(ERR_NOT_FOUND)
    return record, None


# --- View -------------------------------------------------------------------------------


def posture_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str, user: User
) -> dict[str, Any]:
    """A Place's Room Posture for this user: participation, current posture, choices, rights.

    The current posture and the choices are sent only to someone whose role may view or
    control the Room Posture function.
    """
    try:
        record, merged = _scope(entry, area_id)
        enabled = participates(record.data)
    except PostureControlError as err:
        if err.code == ERR_MERGED_MEMBER:
            return {"supported": False, "merged_id": merged_by_area(entry)[area_id].merged_id}
        if err.code == ERR_UNREADABLE:
            return {"supported": True, "readable": False}
        return {"supported": False}
    except ValueError:
        return {"supported": True, "readable": False}
    view: dict[str, Any] = {
        "supported": True,
        "readable": True,
        "enabled": enabled,
        "merged": merged is not None,
    }
    stored = stored_postures(entry)
    active = _active_ids(entry)
    view["available"] = stored is not None
    if merged is not None:
        areas = ar.async_get(hass)
        values = _member_values(merged, stored or {}, active or {})
        view["members"] = [
            {
                "area_id": a,
                "name": area.name if (area := areas.async_get_area(a)) else a,
                "posture_id": values.get(a),
            }
            for a in merged.area_ids
        ]
        view["members_agree"] = len(set(values.values())) <= 1
    if not enabled:
        if merged is not None and active is not None:
            view["setup_options"] = [{"posture_id": p, "name": n} for p, n in active.items()]
        return view
    can_view = _decide(hass, entry, user, OPERATION_VIEW) is FunctionOutcome.ROLE_PERMITS
    can_control = _decide(hass, entry, user, OPERATION_CONTROL) is FunctionOutcome.ROLE_PERMITS
    view["can_control"] = can_control and truth_writable(entry)
    view["can_view"] = can_view or can_control
    # GAP-54 (DL-240): someone who may see the posture but not change it is told why, so
    # a missing choice is never a silent absence: their role is not permitted Control, or
    # the operational records cannot be written now. Nothing is granted by saying so.
    if view["can_view"] and not view["can_control"]:
        view["control_blocked"] = "unavailable" if can_control else "not_permitted"
    if not view["can_view"]:
        return view
    if active is None:
        view["readable"] = False
        return view
    current = _current_for(entry, area_id, merged)
    view["current"] = (
        {"posture_id": current.posture_id, "name": active[current.posture_id], "at": current.at}
        if current is not None
        else None
    )
    # A posture was stored but cannot be used now (retired, unreadable, or the Areas of a
    # Merge disagree): the Place shows not established and the record stays as evidence.
    held = (stored or {}).get(area_id)
    view["not_restored"] = current is None and (
        (merged is None and held is not None and held.posture_id is not None)
        or (merged is not None and not view.get("members_agree", True))
    )
    view["options"] = [{"posture_id": p, "name": n} for p, n in active.items()]
    return view


def _current_for(
    entry: HTBWConfigEntry, area_id: str, merged: MergedPlace | None
) -> CurrentPosture | None:
    current = current_postures(entry)
    if merged is None:
        return current.get(area_id)
    found = [c for a in merged.area_ids if (c := current.get(a)) is not None]
    if not found or len(found) != len(merged.area_ids):
        return None
    first = found[0]
    return first if all(c.posture_id == first.posture_id for c in found) else None


def current_posture_id(entry: HTBWConfigEntry, place_id: str) -> str | None:
    """A Place's or Merged Place's current posture; None when it has none now."""
    merged = next((m for r, m in merged_places(entry) if r.key == place_id), None)
    current = _current_for(entry, place_id, merged)
    return current.posture_id if current is not None else None


# --- Changes ----------------------------------------------------------------------------


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def _commit_truth(entry: HTBWConfigEntry, change: Callable[[dict[str, Any]], None]) -> None:
    stores = entry.runtime_data.stores
    if not truth_writable(entry) or stores is None:
        raise PostureControlError(ERR_UNAVAILABLE)
    result = await stores.async_commit(STORE_TRUTH, change)
    if not result.verified:
        raise PostureControlError(ERR_NOT_SAVED)


async def _commit_household(
    hass: HomeAssistant, entry: HTBWConfigEntry, changes: list[RecordChange], by: SavedBy
) -> None:
    # Imported here: household imports the modules that import this one.
    from .household import async_commit  # noqa: PLC0415

    try:
        await async_commit(hass, entry, changes, by=by)
    except CommissioningError as err:
        raise PostureControlError(ERR_NOT_SAVED) from err


async def async_set_participation(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    area_id: str,
    enabled: bool,
    posture_id: str | None = None,
) -> None:
    """Record whether a Place uses Room Postures (administrators; Place Setup).

    For a Room only its flag changes. For a Merged Place its flag and every Area's flag
    change in one commit (DL-238); where the Areas' postures differ, turning it on needs
    ``posture_id``, the household's choice, which is a Room Posture change (Control).
    Turning it off ends the posture first, so a Place never keeps one it no longer uses.
    Raises ``PostureControlError``.
    """
    if not (is_household_user(user) and user.is_admin):
        raise PostureControlError(ERR_NOT_AUTHORIZED)
    record, merged = _scope(entry, area_id)
    try:
        was = participates(record.data)
    except ValueError as err:
        raise PostureControlError(ERR_UNREADABLE) from err
    targets = [record]
    if merged is not None:
        for member in merged.area_ids:
            member_record = place_record_for(entry, member)
            if member_record is None:
                continue
            try:
                participates(member_record.data)
            except ValueError as err:
                raise PostureControlError(ERR_UNREADABLE) from err
            targets.append(member_record)
    if enabled and merged is not None and not was:
        await _synchronize_on_enable(hass, entry, user, merged, posture_id)
    if not enabled and was:
        area_ids = list(merged.area_ids) if merged is not None else [area_id]
        person = linked_person_id(hass, user)
        at = _now()

        def _end(content: dict[str, Any]) -> None:
            write_postures(
                content,
                area_ids,
                None,
                at=at,
                actor=person,
                user=user.id,
                via=merged.merged_id if merged is not None else None,
            )

        await _commit_truth(entry, _end)
    changes = [
        put(replace(r, data={**r.data, CONF_ROOM_POSTURES: enabled}), r)
        for r in targets
        if r.data.get(CONF_ROOM_POSTURES, False) is not enabled
    ]
    if changes:
        via = f"{HISTORY_PLACE}{area_id}" if merged is not None else None
        await _commit_household(hass, entry, changes, SavedBy(user.id, _now(), via=via))


async def _synchronize_on_enable(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    merged: MergedPlace,
    posture_id: str | None,
) -> None:
    """Establish one posture for a Merge's Areas before it takes part (DL-238 decision 7).

    Areas that already agree keep their posture and need no choice. Otherwise the
    household chooses one from the vocabulary; none is picked for it.
    """
    stored = stored_postures(entry)
    active = _active_ids(entry)
    if stored is None:
        raise PostureControlError(ERR_UNAVAILABLE)
    if active is None:
        raise PostureControlError(ERR_UNREADABLE)
    values = _member_values(merged, stored, active)
    if len(set(values.values())) <= 1 and posture_id is None:
        return
    if posture_id is None:
        raise PostureControlError(ERR_CHOICE_REQUIRED)
    permitted = _decide(hass, entry, user, OPERATION_CONTROL, room_postures=True)
    if permitted is not FunctionOutcome.ROLE_PERMITS:
        raise PostureControlError(ERR_NOT_AUTHORIZED)
    if posture_id not in active:
        raise PostureControlError(ERR_NO_POSTURE)
    person = linked_person_id(hass, user)
    at = _now()

    def _apply(content: dict[str, Any]) -> None:
        if posture_id not in (_active_ids(entry) or {}):
            raise PostureControlError(ERR_NO_POSTURE)
        write_postures(
            content,
            list(merged.area_ids),
            posture_id,
            at=at,
            actor=person,
            user=user.id,
            via=merged.merged_id,
        )

    await _commit_truth(entry, _apply)


async def async_set_posture(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User | ActingAs,
    area_id: str,
    posture_id: str,
) -> CurrentPosture:
    """Change a participating Place's current posture (Room Posture Control; DL-235, DL-238).

    A Merged Place's change is written to every one of its Areas in one verified commit; an
    Area of an active Merge is changed only through its Merged Place. Every check runs
    again inside the commit, so a posture retired, a permission removed or a Merge changed
    meanwhile is never used. Nothing is reported changed unless the write is verified.
    Raises ``PostureControlError``.
    """
    if isinstance(user, ActingAs):
        person_id, account_id = user.person_id, user.account_id
    else:
        person_id, account_id = linked_person_id(hass, user), user.id

    def _permitted() -> bool:
        if isinstance(user, ActingAs):
            return user.permits()
        return _decide(hass, entry, user, OPERATION_CONTROL) is FunctionOutcome.ROLE_PERMITS

    def _check() -> list[str]:
        record, merged = _scope(entry, area_id)
        try:
            enabled = participates(record.data)
        except ValueError as err:
            raise PostureControlError(ERR_UNREADABLE) from err
        if not enabled:
            raise PostureControlError(ERR_NOT_PARTICIPATING)
        if not _permitted():
            raise PostureControlError(ERR_NOT_AUTHORIZED)
        active = _active_ids(entry)
        if active is None:
            raise PostureControlError(ERR_UNREADABLE)
        if posture_id not in active or (person_id is None and not isinstance(user, ActingAs)):
            raise PostureControlError(ERR_NO_POSTURE)
        return list(merged.area_ids) if merged is not None else [area_id]

    _check()
    at = _now()

    def _apply(content: dict[str, Any]) -> None:
        area_ids = _check()
        write_postures(
            content,
            area_ids,
            posture_id,
            at=at,
            actor=person_id,
            user=account_id,
            via=area_id if area_id.startswith(MERGED_ID_PREFIX) else None,
        )

    await _commit_truth(entry, _apply)
    return CurrentPosture(posture_id, at, person_id or "")


def place_names(hass: HomeAssistant, area_ids: list[str]) -> list[str]:
    """The native Area names of these Places, sorted (an Area since deleted shows its id)."""
    areas = ar.async_get(hass)
    return sorted(
        ((area.name if (area := areas.async_get_area(a)) else a) for a in area_ids),
        key=str.casefold,
    )
