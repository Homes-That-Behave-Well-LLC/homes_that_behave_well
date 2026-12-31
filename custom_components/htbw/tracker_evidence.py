"""The device trackers a Person lets BehavesWell use to recognize them (WP-21, WP-23; DL-271).

The trackers are the ones on the Person in Home Assistant, read live. For each, the Person, or
a caretaker who may give their consent, chooses whether it may help recognize them; nobody
else can, an administrator included (DL-56, DL-187). It starts off. The Person can always turn
one off themselves, because that only ever stops something.

**The room.** What helps is that a tracker shows which Room the Person's device is in. Home
Assistant's Home or Away does not. A room tracking integration (Bermuda, or a room sensor from
MQTT) gives the device a sensor whose state is the name of a Home Assistant Area, on the
tracker's own device or on one Home Assistant links to it, so nothing about any integration is
hard-coded here. A sensor's ``area_id`` attribute alone is not enough: Bermuda's distance
sensors carry the Area of the proxy that heard the device, not of the device.

A tracker taken off the Person in Home Assistant loses its permission, and putting it back
needs a new choice. ``room_presence`` reads these permissions to show the Person where they
probably are (DL-280); voice requests will too (Milestone 4).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_STATE_CHANGED,
    STATE_UNAVAILABLE,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import IntegrationNotLoaded, async_get_loaded_integration
from homeassistant.util import dt as dt_util

from .assist_records import AssistRecord, assist_records
from .authorization import (
    ATTR_PERSON_ID,
    PERSON_DOMAIN,
    SubjectRelationship,
    subject_relationship,
)
from .consent import ConsentDecision, ConsentError
from .const import STORE_TRUST
from .models import HTBWConfigEntry
from .person_lifecycle import (
    ACTOR_HOME_ASSISTANT,
    delegated_authority,
    person_exists,
    trust_content,
)
from .person_setup import household_content
from .restore_integrity import confirm_consent
from .restore_state import paused
from .tracker_records import (
    BASIS_CARETAKER,
    BASIS_PERSON_REMOVED,
    BASIS_RESTORE_CHECK,
    BASIS_SELF,
    BASIS_TRACKER_REMOVED,
    TrackerPermission,
    allow,
    held_by,
    tracker_permissions,
    withdraw,
)
from .voice_enrollment import acting_caretaker

_LOGGER = logging.getLogger(__name__)

ATTR_DEVICE_TRACKERS = "device_trackers"
ATTR_AREA_ID = "area_id"
SENSOR_DOMAIN = "sensor"
LAST_SEEN = "last_seen"

ERR_NOT_ON_PERSON = "tracker_not_on_person"
ERR_UNAVAILABLE = "tracker_not_available"
ERR_NOT_SAVED = "not_saved"
ERR_STORE = "trust_unavailable"

# Why a tracker can't be turned on.
REASON_NOT_REGISTERED = "not_registered"
REASON_SHARED = "shared"
REASON_NO_ROOM = "no_room"


def person_state(hass: HomeAssistant, person_id: str) -> State | None:
    return next(
        (
            s
            for s in hass.states.async_all(PERSON_DOMAIN)
            if s.attributes.get(ATTR_PERSON_ID) == person_id
        ),
        None,
    )


def _native_trackers(state: State | None) -> list[str] | None:
    """The Person's trackers in Home Assistant; None when that can't be told now."""
    value = None if state is None else state.attributes.get(ATTR_DEVICE_TRACKERS)
    if state is None or state.state == STATE_UNAVAILABLE or not isinstance(value, list | tuple):
        return None
    return [t for t in value if isinstance(t, str)]


def own_trackers(hass: HomeAssistant, person_id: str) -> dict[str, str]:
    """The registry identifier of each tracker on the Person in Home Assistant now."""
    registry = er.async_get(hass)
    return {
        t: found.id
        for t in _native_trackers(person_state(hass, person_id)) or []
        if (found := registry.async_get(t)) is not None
    }


# --- The room -------------------------------------------------------------------------------


def _related_devices(hass: HomeAssistant, device_id: str | None) -> set[str]:
    """The tracker's device, and those Home Assistant links to it as the same hardware."""
    if device_id is None:
        return set()
    registry = dr.async_get(hass)
    device = registry.async_get(device_id)
    if not isinstance(device, dr.DeviceEntry):
        return {device_id}
    linked = registry.async_get_devices(
        identifiers=device.identifiers, connections=device.connections
    )
    return {device_id, *(d.id for d in linked)}


def _room_sensors(hass: HomeAssistant, tracker: er.RegistryEntry) -> list[State]:
    """The sensors beside a tracker that could name a Room, never one that remembers the last."""
    registry = er.async_get(hass)
    return [
        state
        for device_id in _related_devices(hass, tracker.device_id)
        for sensor in er.async_entries_for_device(registry, device_id)
        if sensor.domain == SENSOR_DOMAIN
        and LAST_SEEN not in sensor.unique_id
        and (state := hass.states.get(sensor.entity_id)) is not None
        and ATTR_UNIT_OF_MEASUREMENT not in state.attributes
    ]


def _area_named(hass: HomeAssistant, state: State) -> str | None:
    """The Area whose name is this sensor's state, unless the sensor says it means another."""
    area = ar.async_get(hass).async_get_area_by_name(state.state)
    if area is None or state.attributes.get(ATTR_AREA_ID, area.id) != area.id:
        return None
    return area.id


def room_named(hass: HomeAssistant, state: State) -> str | None:
    """The Area a room sensor's state, now or in history, names."""
    return _area_named(hass, state)


def current_room(hass: HomeAssistant, tracker: er.RegistryEntry) -> str | None:
    """The Area the tracker's device is in now; None when nothing says so, or two disagree."""
    areas = {a for s in _room_sensors(hass, tracker) if (a := _area_named(hass, s)) is not None}
    return areas.pop() if len(areas) == 1 else None


def room_sensor_ids(hass: HomeAssistant, tracker: er.RegistryEntry) -> set[str]:
    """The sensors that could name this tracker's Room."""
    return {s.entity_id for s in _room_sensors(hass, tracker)}


def room_source(hass: HomeAssistant, tracker: er.RegistryEntry) -> str | None:
    """The integration that says which Room this tracker is in now, by its own name (DL-281)."""
    registry = er.async_get(hass)
    for state in _room_sensors(hass, tracker):
        sensor = registry.async_get(state.entity_id)
        if sensor is not None and _area_named(hass, state) is not None:
            try:
                return async_get_loaded_integration(hass, sensor.platform).name
            except IntegrationNotLoaded:
                return sensor.platform
    return None


def device_group(hass: HomeAssistant, tracker: er.RegistryEntry) -> str | None:
    """What stands for the physical device, the same for each tracker of one device."""
    return min(_related_devices(hass, tracker.device_id), default=None)


def reports_room(hass: HomeAssistant, tracker: er.RegistryEntry) -> bool:
    """Whether something names this device's Room, also while the device is away."""
    return any(
        ATTR_AREA_ID in s.attributes or _area_named(hass, s) is not None
        for s in _room_sensors(hass, tracker)
    )


def _unusable(hass: HomeAssistant, person_id: str, entity_id: str) -> str | None:
    """Why this tracker can't be turned on for the Person; None if it can."""
    tracker = er.async_get(hass).async_get(entity_id)
    if tracker is None:
        return REASON_NOT_REGISTERED
    for other in hass.states.async_all(PERSON_DOMAIN):
        if other.attributes.get(ATTR_PERSON_ID) != person_id and entity_id in (
            _native_trackers(other) or []
        ):
            return REASON_SHARED  # On two People, it says nothing about either.
    return None if reports_room(hass, tracker) else REASON_NO_ROOM


def usable_tracker(
    hass: HomeAssistant, person_id: str, registry_id: str
) -> er.RegistryEntry | None:
    """An allowed tracker while it is on this Person and on nobody else; None otherwise."""
    tracker = er.async_get(hass).entities.get_entry(registry_id)
    if (
        tracker is None
        or tracker.entity_id not in (_native_trackers(person_state(hass, person_id)) or [])
        or _unusable(hass, person_id, tracker.entity_id) == REASON_SHARED
    ):
        return None
    return tracker


# --- What the page shows --------------------------------------------------------------------


def _own_access(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> tuple[bool, str | None]:
    """Whether this user sees the Person's choices, and why they can't turn one on."""
    try:
        acting_caretaker(hass, entry, user, person_id)
    except ConsentError as err:
        own = subject_relationship(hass, user, person_id) is SubjectRelationship.SELF
        return own, err.code
    return True, None


def may_see_trackers(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> bool:
    """Whether this user is the Person or a caretaker who decides for them."""
    return _own_access(hass, entry, user, person_id)[0]


def device_names(hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str) -> dict[str, str]:
    """What this Person calls each of their trackers, else Home Assistant's name for it."""
    try:
        called = assist_records(trust_content(entry.runtime_data.stores) or {})
    except ValueError:
        called = {}
    own = called.get(person_id, AssistRecord()).names
    return {
        entity_id: own.get(tracker.id) or state.name
        for entity_id in _native_trackers(person_state(hass, person_id)) or ()
        if (tracker := er.async_get(hass).async_get(entity_id)) is not None
        and (state := hass.states.get(entity_id)) is not None
    }


def tracker_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """The Person's trackers and their choice for each: theirs, and their caretaker's, to see."""
    allowed, blocker = _own_access(hass, entry, user, person_id)
    if not allowed:
        return {"access": "private"}
    trust = trust_content(entry.runtime_data.stores)
    trackers = _native_trackers(person_state(hass, person_id))
    if trust is None or trackers is None or household_content(entry) is None:
        return {"access": "unavailable"}
    try:
        held = {p.tracker: p for p in tracker_permissions(trust) if p.person_id == person_id}
        names = assist_records(trust).get(person_id, AssistRecord()).names
    except ValueError:
        _LOGGER.error("BehavesWell Core tracker permissions do not have the expected shape")
        return {"access": "unavailable"}
    waiting = {key[0] for key in paused(trust)}
    return {
        "access": "open",
        "blocker": blocker,
        "trackers": [_tracker(hass, person_id, t, held, waiting, names) for t in trackers],
    }


def _tracker(
    hass: HomeAssistant,
    person_id: str,
    entity_id: str,
    held: Mapping[str, TrackerPermission],
    waiting: set[str],
    called: Mapping[str, str],
) -> dict[str, Any]:
    registered = er.async_get(hass).async_get(entity_id)
    state = hass.states.get(entity_id)
    permission = held.get(registered.id) if registered is not None else None
    on = permission is not None and permission.active
    room = current_room(hass, registered) if registered is not None else None
    area = ar.async_get(hass).async_get_area(room) if room is not None else None
    return {
        "entity_id": entity_id,
        "name": state.name if state is not None else None,
        "called": called.get(registered.id) if registered is not None else None,
        "allowed": on,
        "paused": permission is not None and on and permission.key in waiting,
        "restored_off": permission is not None and permission.basis == BASIS_RESTORE_CHECK,
        "reliability": permission.reliability if permission is not None else None,
        "reason": _unusable(hass, person_id, entity_id),
        "room": area.name if area is not None else None,
    }


# --- The choice -----------------------------------------------------------------------------


def tracker_choice(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    entity_id: str,
    reliability: str | None,
    at: str,
) -> Callable[[dict[str, Any]], None]:
    """The change that lets a tracker help recognize the Person, this reliably; None stops it.

    Both raise ``ConsentError``. Authority is asked now and again inside the write, so what
    was lost while it waited is never used.
    """
    own = subject_relationship(hass, user, person_id) is SubjectRelationship.SELF

    def _caretaker(trust: Mapping[str, Any] | None = None) -> str | None:
        if reliability is None:
            if own:
                return None  # Stopping is always the Person's own to do.
            decision = ConsentDecision.WITHDRAW
        else:
            # Refuses a Person whose caretaker decides, and everyone who is neither.
            acting_caretaker(hass, entry, user, person_id)
            if own:
                return None
            decision = ConsentDecision.GRANT
        return delegated_authority(hass, entry, user, person_id, decision, trust).caretaker_id

    _caretaker()

    def _change(content: dict[str, Any]) -> None:
        caretaker = _caretaker(content)
        registered = er.async_get(hass).async_get(entity_id)
        if registered is None or entity_id not in (
            _native_trackers(person_state(hass, person_id)) or []
        ):
            raise ConsentError(ERR_NOT_ON_PERSON)
        try:
            held = next(
                (p for p in held_by(content, person_id) if p.tracker == registered.id), None
            )
        except ValueError as err:
            raise ConsentError(ERR_STORE) from err
        if reliability is None:
            if held is not None:
                withdraw(
                    content,
                    {held.key},
                    actor=user.id,
                    at=at,
                    basis=BASIS_CARETAKER if caretaker else BASIS_SELF,
                    caretaker=caretaker,
                )
                confirm_consent(content, held.key)
            return
        if held is None and _unusable(hass, person_id, entity_id) is not None:
            raise ConsentError(ERR_UNAVAILABLE)
        key = allow(
            content,
            person_id=person_id,
            tracker=registered.id,
            reliability=reliability,
            actor=user.id,
            at=at,
            caretaker=caretaker,
        )
        confirm_consent(content, key)

    return _change


# --- When Home Assistant changes ------------------------------------------------------------


def _ended(hass: HomeAssistant, permission: TrackerPermission) -> str | None:
    """Why Home Assistant no longer supports a permission; None while it does, or can't say."""
    if not person_exists(hass, permission.person_id):
        return BASIS_PERSON_REMOVED
    trackers = _native_trackers(person_state(hass, permission.person_id))
    if trackers is None:
        return None  # Not loaded: never taken for a removal.
    registry = er.async_get(hass)
    on_person = {e.id for t in trackers if (e := registry.async_get(t)) is not None}
    return None if permission.tracker in on_person else BASIS_TRACKER_REMOVED


async def async_reconcile_trackers(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """End each permission whose tracker is no longer on its Person in Home Assistant."""
    stores = entry.runtime_data.stores
    content = trust_content(stores)
    if stores is None or content is None:
        return
    try:
        active = [p for p in tracker_permissions(content) if p.active]
    except ValueError:
        _LOGGER.error("BehavesWell Core tracker permissions do not have the expected shape")
        return
    ended: dict[str, set[str]] = {}
    for permission in active:
        if (basis := _ended(hass, permission)) is not None:
            ended.setdefault(basis, set()).add(permission.key)
    if not ended:
        return
    at = dt_util.utcnow().isoformat()

    def _end(content: dict[str, Any]) -> None:
        for basis, keys in ended.items():
            withdraw(content, keys, actor=ACTOR_HOME_ASSISTANT, at=at, basis=basis)

    if not (await stores.async_commit(STORE_TRUST, _end)).verified:
        _LOGGER.warning("BehavesWell Core could not record a removed tracker's ended permission")


@callback
def async_track_trackers(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Follow the trackers on each Person, and People and trackers Home Assistant removes."""

    async def _async_handle(event: Event[Any]) -> None:
        if getattr(entry, "runtime_data", None) is not None:
            await async_reconcile_trackers(hass, entry)

    @callback
    def _trackers_changed(data: EventStateChangedData) -> bool:
        if not data["entity_id"].startswith(f"{PERSON_DOMAIN}."):
            return False
        old, new = data["old_state"], data["new_state"]
        return new is None or old is None or _native_trackers(old) != _native_trackers(new)

    @callback
    def _registry_changed(data: er.EventEntityRegistryUpdatedData) -> bool:
        return data["action"] != "create" and data["entity_id"].startswith(
            (f"{PERSON_DOMAIN}.", "device_tracker.")
        )

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _async_handle, event_filter=_trackers_changed)
    )
    entry.async_on_unload(
        hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, _async_handle, event_filter=_registry_changed
        )
    )
