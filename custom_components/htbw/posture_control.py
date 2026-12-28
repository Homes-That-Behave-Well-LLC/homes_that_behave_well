"""Room Posture at a Place: participation (Place Setup) and current posture (Overview; DL-236).

**Place Setup** records whether a Place uses Room Postures, as ``room_postures`` in the
Place's own record in ``htbw.household``; only a native Home Assistant administrator
changes it (DL-227), through the one verified commit every Place change uses (CR-2).

**Place Overview** shows the current posture and changes it. Changing it is the **Room
Posture** function's Control operation (function-first permissions, DL-235): the signed-in
user's linked Person must hold a role the household permitted. Administrator status alone
permits nothing, and a user with no linked Person is not a resolved Person, so nothing is
permitted (no Guest fallback for a signed-in change). Seeing it needs View or Control.
Changing the current posture changes operational state only: never Place Setup, the
vocabulary or any default, and it creates no behaviour (Concierge owns that, WP-60).

The current posture is held in memory for the running Core (``room_postures``): no
approved contract defines its persistence or restart behaviour, so after a restart it is
again *not established*. Turning participation off ends the Place's current posture.

**Merged Places:** no approved contract says whether a Merged Place takes part in Room
Posture apart from its constituent Rooms, so neither a Merged Place nor a member Area of
one is offered Room Posture; a member's stored choice is kept unchanged (DL-236 clause 12).
"""

from __future__ import annotations

from dataclasses import replace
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
from .commissioning import CommissioningError, merged_by_area, place_record_for, place_records
from .const import MERGED_ID_PREFIX
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    FunctionOutcome,
    evaluate_function,
)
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
from .storage import PlaceRecord, put

ERR_NOT_AUTHORIZED = "not_authorized"
ERR_NOT_FOUND = "not_found"
ERR_NOT_SUPPORTED = "posture_not_supported"
ERR_NOT_PARTICIPATING = "posture_not_participating"
ERR_NO_POSTURE = "no_such_posture"
ERR_UNREADABLE = "unreadable_room"
ERR_NOT_SAVED = "not_saved"


class PostureControlError(Exception):
    """A Room Posture change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def participating_places(entry: HTBWConfigEntry) -> dict[str, PlaceRecord]:
    """Every Place that uses Room Postures now, by area_id (Merged Place members excluded).

    A Place whose stored choice cannot be read does not take part (fail closed).
    """
    members = merged_by_area(entry)
    result: dict[str, PlaceRecord] = {}
    for record in place_records(entry):
        if record.key in members:
            continue
        try:
            if participates(record.data):
                result[record.key] = record
        except ValueError:
            continue
    return result


def live_capabilities(entry: HTBWConfigEntry) -> dict[str, CatalogEntry]:
    """The live capability view: Home Assistant's now, and Room Posture while a Place uses it."""
    return live_catalog(
        entry.runtime_data.capabilities, room_postures=bool(participating_places(entry))
    )


def household_catalog(entry: HTBWConfigEntry) -> dict[str, frozenset[str]]:
    """Each function available now, with the operations it supports (DL-237).

    What the administrator's last Refresh recorded and Home Assistant still has; a record
    that cannot be read makes nothing available (fail closed).
    """
    try:
        _refreshed, stored = stored_catalog(household_content(entry) or {})
    except ValueError:
        stored = {}
    return effective_operations(stored, live_capabilities(entry))


def current_postures(entry: HTBWConfigEntry) -> dict[str, CurrentPosture]:
    """Each participating Place's current posture; a Place that stopped taking part has none."""
    places = participating_places(entry)
    held: dict[str, CurrentPosture] = entry.runtime_data.postures
    for area_id in [a for a in held if a not in places]:
        del held[area_id]
    return dict(held)


def postures_in_use(entry: HTBWConfigEntry) -> dict[str, list[str]]:
    """Each posture that is some Place's current posture, with those Places' area_ids."""
    in_use: dict[str, list[str]] = {}
    for area_id, current in current_postures(entry).items():
        in_use.setdefault(current.posture_id, []).append(area_id)
    return in_use


def _decide(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, operation: str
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
        household_catalog(entry),
        resolved_person_id=person_id,
        function=FUNCTION_ROOM_POSTURE,
        operation=operation,
    )
    return decision.outcome


def _supported(entry: HTBWConfigEntry, area_id: str) -> PlaceRecord:
    """The Place record of a Room that may use Room Postures; raises otherwise."""
    if area_id.startswith(MERGED_ID_PREFIX) or area_id in merged_by_area(entry):
        raise PostureControlError(ERR_NOT_SUPPORTED)
    record = place_record_for(entry, area_id)
    if record is None:
        raise PostureControlError(ERR_NOT_FOUND)
    return record


def posture_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str, user: User
) -> dict[str, Any]:
    """A Place's Room Posture for this user: participation, current posture, choices, rights.

    The current posture and the choices are sent only to someone whose role may view or
    control the Room Posture function.
    """
    try:
        record = _supported(entry, area_id)
        enabled = participates(record.data)
    except PostureControlError:
        return {"supported": False}
    except ValueError:
        return {"supported": True, "readable": False}
    view: dict[str, Any] = {"supported": True, "readable": True, "enabled": enabled}
    if not enabled:
        return view
    can_view = _decide(hass, entry, user, OPERATION_VIEW) is FunctionOutcome.ROLE_PERMITS
    can_control = _decide(hass, entry, user, OPERATION_CONTROL) is FunctionOutcome.ROLE_PERMITS
    view["can_control"] = can_control
    view["can_view"] = can_view or can_control
    if not view["can_view"]:
        return view
    try:
        postures = active_postures(household_content(entry) or {})
    except ValueError:
        view["readable"] = False
        return view
    names = {p.posture_id: p.shown_name for p in postures}
    current = current_postures(entry).get(area_id)
    view["current"] = (
        {"posture_id": current.posture_id, "name": names[current.posture_id], "at": current.at}
        if current is not None and current.posture_id in names
        else None
    )
    view["options"] = [{"posture_id": p.posture_id, "name": p.shown_name} for p in postures]
    return view


async def async_set_participation(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, area_id: str, enabled: bool
) -> None:
    """Record whether a Room uses Room Postures (administrators; Place Setup).

    Only the flag changes; the record is checked unchanged since it was read. Turning it
    off ends the Place's current posture. Raises ``PostureControlError``.
    """
    if not (is_household_user(user) and user.is_admin):
        raise PostureControlError(ERR_NOT_AUTHORIZED)
    record = _supported(entry, area_id)
    try:
        participates(record.data)
    except ValueError as err:
        raise PostureControlError(ERR_UNREADABLE) from err
    updated = replace(record, data={**record.data, CONF_ROOM_POSTURES: enabled})
    # Imported here: household imports the modules that import this one.
    from .household import async_commit  # noqa: PLC0415

    try:
        await async_commit(hass, entry, [put(updated, record)])
    except CommissioningError as err:
        raise PostureControlError(ERR_NOT_SAVED) from err
    if not enabled:
        entry.runtime_data.postures.pop(area_id, None)


def set_posture(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, area_id: str, posture_id: str
) -> CurrentPosture:
    """Change a participating Place's current posture (Room Posture Control; DL-235, DL-236).

    Checked and applied in one step (nothing awaits in between), so a posture retired or a
    permission removed meanwhile is never used. Raises ``PostureControlError``.
    """
    record = _supported(entry, area_id)
    try:
        enabled = participates(record.data)
    except ValueError as err:
        raise PostureControlError(ERR_UNREADABLE) from err
    if not enabled:
        raise PostureControlError(ERR_NOT_PARTICIPATING)
    if _decide(hass, entry, user, OPERATION_CONTROL) is not FunctionOutcome.ROLE_PERMITS:
        raise PostureControlError(ERR_NOT_AUTHORIZED)
    person_id = linked_person_id(hass, user)
    try:
        postures = {p.posture_id for p in active_postures(household_content(entry) or {})}
    except ValueError as err:
        raise PostureControlError(ERR_UNREADABLE) from err
    if posture_id not in postures or person_id is None:
        raise PostureControlError(ERR_NO_POSTURE)
    current = CurrentPosture(posture_id, datetime.now(UTC).isoformat(), person_id)
    entry.runtime_data.postures[area_id] = current
    return current


def place_names(hass: HomeAssistant, area_ids: list[str]) -> list[str]:
    """The native Area names of these Places, sorted (an Area since deleted shows its id)."""
    areas = ar.async_get(hass)
    return sorted(
        ((area.name if (area := areas.async_get_area(a)) else a) for a in area_ids),
        key=str.casefold,
    )
