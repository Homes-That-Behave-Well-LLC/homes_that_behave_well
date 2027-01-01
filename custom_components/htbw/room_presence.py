"""Which Room somebody is probably in, and who it probably was there (WP-23; DL-280).

The first use of the Identity Fusion Function (``identity_fusion``) on live evidence: the Room
each tracker a Person allowed reports (DL-271), and whether the Room's own occupancy sensors
detect anybody. It answers for this moment only: for the Person and their caretaker to see, and to
tell who is speaking to a voice device there (``recognized_in``, DL-289), never above Moderate.
Where a Person's own devices are also tells where music goes that they asked to follow them
(``person_devices``, DL-312).

**Every home has different sensors.** What is missing counts for nothing, for or against, and
no integration is named here. A home with none gets "not known".

- One tracker alone is never more than Moderate: a device is put in the next Room easily, and
  may have been left behind. Two devices that agree reach High. Trackers alone never reach
  Very High.
- A device that lost its Room is remembered there for two minutes, counting for less after
  half a minute. One that keeps going back and forth counts for less.
- A device in another Room counts against this one. When that leaves two Rooms level, the device
  the Person called more reliable decides; when neither is, no Room is picked (DL-284).
- Occupancy says somebody is there and never who. When every occupancy sensor of the Room
  detects nobody, the device may have been left there, so it counts for less. A motion sensor
  that is off says nothing: people sit still.
- A tracker shows who is in the Room, not who did something there, so when more than one
  Person may be there, nobody is picked.

The last few Rooms of each allowed tracker are kept in memory for five minutes and never
stored, logged or added to diagnostics.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    EVENT_STATE_CHANGED,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .authorization import linked_person_id
from .commissioning import merged_by_area, merged_record, parse_merged
from .const import MERGED_ID_PREFIX
from .evidence_points import points, request_level
from .function_permissions import (
    OPERATION_VIEW,
    OPERATIONS,
    FunctionOutcome,
    evaluate_function,
)
from .identity_fusion import (
    Assertion,
    AssertionState,
    Condition,
    FusionPolicy,
    Observation,
    Purpose,
    PurposeRule,
    Source,
    SourceRule,
    fuse,
)
from .models import HTBWConfigEntry
from .operational_trust_setup import subject_vocabulary
from .person_lifecycle import trust_content
from .person_setup import household_content
from .policy_evaluation import CurrentIdentity, IdentityState
from .restore_state import paused
from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH, SecurityLevelError
from .tracker_evidence import (
    SENSOR_DOMAIN,
    current_room,
    device_group,
    device_names,
    may_see_trackers,
    person_state,
    reports_room,
    room_sensor_ids,
    room_source,
    usable_tracker,
)
from .tracker_records import tracker_permissions

REMEMBERED = timedelta(minutes=2)
JUST_LOST = timedelta(seconds=30)
# Any Room, for what evidence could show at best.
_SOMEWHERE = "somewhere"
TRAIL_KEPT = timedelta(minutes=5)
# Going back to the Room it just left this often within ``TRAIL_KEPT`` is switching.
SWITCHING_RETURNS = 2

# Engineering starting values, not the household's and not measured (DL-280; OD-16). They only
# order what is shown. A new version is a new decision.
ROOM_PRESENCE_POLICY = FusionPolicy(
    version="room-presence-2",
    bands={BAND_LOW: 1, BAND_MODERATE: 2, BAND_HIGH: 3, BAND_VERY_HIGH: 4},
    purposes={
        Purpose.ROOM_PRESENCE: PurposeRule(
            minimum=1,
            # The whole range: somebody else who may be there is never ruled out by being less
            # certain to be, because being there isn't the same as having done something.
            separation=4,
            sources={
                # Home Assistant doesn't say which device is a watch, so every tracker is a
                # device, and the Person's own reliability setting tells them apart.
                Source.DEVICE: SourceRule(
                    ceiling=3,
                    alone=2,
                    ages=((JUST_LOST, 0), (REMEMBERED, 2)),
                    reliabilities={
                        BAND_LOW: 1,
                        BAND_MODERATE: 2,
                        BAND_HIGH: 3,
                        BAND_VERY_HIGH: 3,
                    },
                    # Two, so that it also lowers one its own reliability already holds down.
                    degraded=2,
                    contradiction=1,
                ),
                Source.OCCUPANCY: SourceRule(ceiling=0, alone=0, ages=((timedelta(0), 0),)),
            },
        )
    },
)

_OCCUPANCY = frozenset({"occupancy", "presence"})
_MOTION = "motion"
FUNCTION_OCCUPANCY = "occupancy"

DETECTED_SOMEONE = "someone"
DETECTED_NOBODY = "nobody"
DETECTED_UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Reading:
    """Where one allowed tracker is; ``since`` is when it lost its Room, None while it has one."""

    person_id: str
    entity_id: str
    room: str | None
    since: datetime | None
    switching: bool
    reliability: str | None
    group: str | None
    source: str | None = None


class RoomTrail:
    """The last few Rooms of each allowed tracker, in memory only."""

    def __init__(self) -> None:
        self._seen: dict[str, list[tuple[str | None, datetime]]] = {}

    def keep_only(self, trackers: Iterable[str]) -> None:
        """Forget every tracker that is no longer allowed."""
        allowed = set(trackers)
        self._seen = {t: seen for t, seen in self._seen.items() if t in allowed}

    def knows(self, tracker: str) -> bool:
        """Whether anything is remembered of this tracker."""
        return tracker in self._seen

    def note(self, tracker: str, room: str | None, at: datetime) -> None:
        """Remember that the tracker is in this Room, or in none, from ``at``."""
        seen = self._seen.setdefault(tracker, [])
        if not seen or seen[-1][0] != room:
            seen.append((room, at))
        # The newest one from before the kept time still says where it was when that began.
        while len(seen) > 1 and seen[1][1] <= at - TRAIL_KEPT:
            seen.pop(0)

    def last_room(self, tracker: str, at: datetime) -> tuple[str, datetime] | None:
        """The Room a tracker without one just lost, and when; None if it is too long ago."""
        seen = self._seen.get(tracker, [])
        if len(seen) < 2 or seen[-1][0] is not None or at - seen[-1][1] > REMEMBERED:
            return None
        room = seen[-2][0]
        return (room, seen[-1][1]) if room is not None else None

    def switching(self, tracker: str, at: datetime) -> bool:
        """Whether it keeps going back to the Room it just left, which walking on does not."""
        rooms: list[tuple[str, datetime]] = []
        for room, when in self._seen.get(tracker, []):
            if room is not None and (not rooms or rooms[-1][0] != room):
                rooms.append((room, when))
        returns = [
            when
            for (before, _), (_, _), (room, when) in zip(rooms, rooms[1:], rooms[2:], strict=False)
            if room == before and at - when <= TRAIL_KEPT
        ]
        return len(returns) >= SWITCHING_RETURNS


def _allowed(
    hass: HomeAssistant, trust: Mapping[str, Any]
) -> list[tuple[str, er.RegistryEntry, str | None]]:
    """Each tracker that may be used now: its Person, the tracker and how reliable it is.

    Raises ``ValueError`` when the permissions can't be read, so nothing is used.
    """
    waiting = {key[0] for key in paused(trust)}
    return [
        (p.person_id, tracker, p.reliability)
        for p in tracker_permissions(trust)
        if p.active
        and p.key not in waiting
        and (tracker := usable_tracker(hass, p.person_id, p.tracker)) is not None
    ]


@callback
def async_follow_rooms(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Remember where each allowed tracker was, from now until the entry unloads."""
    trail = entry.runtime_data.room_trail

    def _note(before: State | None = None) -> None:
        trust = trust_content(entry.runtime_data.stores)
        try:
            allowed = _allowed(hass, trust) if trust is not None else []
        except ValueError:
            allowed = []
        trail.keep_only(tracker.id for _, tracker, _ in allowed)
        at = dt_util.utcnow()
        for _, tracker, _ in allowed:
            if before is None:
                trail.note(tracker.id, current_room(hass, tracker), at)
            elif before.entity_id in room_sensor_ids(hass, tracker):
                if not trail.knows(tracker.id):  # Allowed only since the last change.
                    was = ar.async_get(hass).async_get_area_by_name(before.state)
                    trail.note(tracker.id, was.id if was else None, before.last_updated)
                trail.note(tracker.id, current_room(hass, tracker), at)

    @callback
    def _names_a_room(data: EventStateChangedData) -> bool:
        old, new = data["old_state"], data["new_state"]
        if not data["entity_id"].startswith(f"{SENSOR_DOMAIN}.") or (
            old is not None and new is not None and old.state == new.state
        ):
            return False
        areas = ar.async_get(hass)
        return any(s is not None and areas.async_get_area_by_name(s.state) for s in (old, new))

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        state = event.data["old_state"] or event.data["new_state"]
        if getattr(entry, "runtime_data", None) is not None and state is not None:
            _note(state)

    _note()
    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_names_a_room)
    )


def _readings(
    hass: HomeAssistant, trail: RoomTrail, trust: Mapping[str, Any], at: datetime
) -> list[Reading]:
    readings = []
    for person_id, tracker, reliability in _allowed(hass, trust):
        room, since = current_room(hass, tracker), None
        if room is None and (last := trail.last_room(tracker.id, at)) is not None:
            room, since = last
        readings.append(
            Reading(
                person_id,
                tracker.entity_id,
                room,
                since,
                trail.switching(tracker.id, at),
                reliability,
                device_group(hass, tracker),
                room_source(hass, tracker),
            )
        )
    return readings


def _detected(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User | None,
    trust: Mapping[str, Any],
    room: str,
) -> str | None:
    """Whether the Room's sensors detect anybody; None when it has none set up to say.

    Only sensors set up for that Place, and that this account may read. Without an account it is
    BehavesWell's own question, and nobody is told the answer.
    """
    try:
        _, groups = subject_vocabulary(hass, entry, trust, f"place:{room}")
    except ValueError, SecurityLevelError:
        return None
    registry = er.async_get(hass)
    states = [
        state
        for identifier in {r for group in groups for r in group.resources}
        if (found := registry.entities.get_entry(identifier) or registry.async_get(identifier))
        and found.domain == "binary_sensor"
        and (user is None or user.permissions.check_entity(found.entity_id, POLICY_READ))
        and (state := hass.states.get(found.entity_id)) is not None
        and state.attributes.get(ATTR_DEVICE_CLASS) in {*_OCCUPANCY, _MOTION}
    ]
    if not states:
        return None
    if any(s.state == STATE_ON for s in states):
        return DETECTED_SOMEONE
    steady = [s.state for s in states if s.attributes[ATTR_DEVICE_CLASS] in _OCCUPANCY]
    if steady and all(s == STATE_OFF for s in steady):
        return DETECTED_NOBODY
    return DETECTED_UNKNOWN


def assess_room(
    room: str,
    readings: Iterable[Reading],
    detected: str | None,
    *,
    people: frozenset[str],
    at: datetime,
) -> Assertion:
    """Who is probably in this Room, among ``people``, from what is known at ``at``."""
    observations = [
        Observation(
            Source.DEVICE,
            observed_at=reading.since or at,
            person_id=reading.person_id,
            condition=Condition.OBSERVED if reading.room else Condition.NOT_OBSERVED,
            contradicts=reading.room is not None and reading.room != room,
            correlation=reading.group,
            degraded=reading.switching or (reading.room == room and detected == DETECTED_NOBODY),
            reliability=reading.reliability,
        )
        for reading in readings
        if reading.person_id in people
    ]
    if detected is not None:
        condition = {
            DETECTED_SOMEONE: Condition.OBSERVED,
            DETECTED_NOBODY: Condition.NOT_OBSERVED,
        }.get(detected, Condition.UNAVAILABLE)
        observations.append(Observation(Source.OCCUPANCY, observed_at=at, condition=condition))
    return fuse(
        Purpose.ROOM_PRESENCE,
        observations,
        policy=ROOM_PRESENCE_POLICY,
        people=people,
        at=at,
    )


_BANDS = (None, BAND_LOW, BAND_MODERATE, BAND_HIGH, BAND_VERY_HIGH)


def probable_rooms(
    person_id: str, own: list[Reading], detected: Mapping[str, str | None], at: datetime
) -> tuple[list[str], str | None]:
    """Where this Person probably is, and the level: one Room, or several nothing tells apart.

    ``detected`` has every Room their devices report. Between Rooms at the same level, the one
    whose device the Person called more reliable is it (DL-284). The level stays lowered.
    """
    found = {
        room: answer.band
        for room, seen in detected.items()
        if (answer := assess_room(room, own, seen, people=frozenset({person_id}), at=at)).state
        is AssertionState.KNOWN
    }
    best = max(found.values(), key=_BANDS.index, default=None)
    rooms = [room for room, band in found.items() if band == best]
    if len(rooms) > 1:
        trust = {
            room: max(_BANDS.index(r.reliability) for r in own if r.room == room) for room in rooms
        }
        rooms = [room for room in rooms if trust[room] == max(trust.values())]
    return rooms, best


def _place(entry: HTBWConfigEntry, area_id: str) -> frozenset[str]:
    """The Area, with every other one of its Merged Place."""
    merged = merged_by_area(entry).get(area_id)
    return frozenset({area_id, *(merged.area_ids if merged is not None else ())})


def best_readings(hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str) -> list[Reading]:
    """This Person's allowed devices that can tell a Room, as if all were seen in one just now."""
    trust = trust_content(entry.runtime_data.stores)
    try:
        allowed = _allowed(hass, trust or {})
    except ValueError:
        return []
    return [
        Reading(person, tracker.entity_id, _SOMEWHERE, None, False, reliability, group, None)
        for person, tracker, reliability in allowed
        if person == person_id and reports_room(hass, tracker)
        for group in (device_group(hass, tracker),)
    ]


def person_devices(
    hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str
) -> list[Reading] | None:
    """This Person's allowed devices that are in a Room now, for music to follow them (DL-312).

    One in a Room whose sensors detect nobody was left there, so it is left out. None when they
    allow no device; one that only lost its Room for now is still allowed.
    """
    trust = trust_content(entry.runtime_data.stores) or {}
    try:
        found = _readings(hass, entry.runtime_data.room_trail, trust, dt_util.utcnow())
    except ValueError:
        return None
    if all(r.person_id != person_id for r in found):
        return None
    return [
        r
        for r in found
        if r.person_id == person_id
        and r.room is not None
        and r.since is None
        and _detected(hass, entry, None, trust, r.room) != DETECTED_NOBODY
    ]


def likely_area(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    person_id: str,
    place_of: Callable[[str], str | None],
) -> str | None:
    """An Area of the one Place this Person is in, when that is High or better (DL-319)."""
    own = [r for r in person_devices(hass, entry, person_id) or [] if r.room is not None]
    areas = {place: r.room for r in own if r.room and (place := place_of(r.room)) is not None}
    named = [replace(r, room=place) for r in own if r.room and (place := place_of(r.room))]
    found, level = probable_rooms(person_id, named, dict.fromkeys(areas), dt_util.utcnow())
    if level is None or len(found) != 1 or _BANDS.index(level) < _BANDS.index(BAND_HIGH):
        return None
    return areas[found[0]]


@dataclass(frozen=True, slots=True)
class DevicesSeen:
    """The points of a Person's best device in a Place, and of their best one elsewhere."""

    here: int = 0
    elsewhere: int = 0


def devices_seen(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str | None
) -> dict[str, DevicesSeen]:
    """What each Person's allowed devices say about them being in this Area's Place (DL-296).

    One in a Room whose sensors detect nobody was left there, so it says nothing; nor does one
    that is nowhere. One that lost its Room, or keeps switching, counts two levels less.
    """
    trust = trust_content(entry.runtime_data.stores)
    if area_id is None or trust is None:
        return {}
    at = dt_util.utcnow()
    try:
        readings = _readings(hass, entry.runtime_data.room_trail, trust, at)
    except ValueError:
        return {}
    place = _place(entry, area_id)
    empty = {
        room
        for room in {r.room for r in readings if r.room is not None}
        if _detected(hass, entry, None, trust, room) == DETECTED_NOBODY
    }
    found: dict[str, DevicesSeen] = {}
    for reading in readings:
        if reading.room is None or reading.room in empty:
            continue
        lost = reading.since is not None and at - reading.since > JUST_LOST
        counted = points(reading.reliability, fewer=2 if lost or reading.switching else 0)
        seen = found.get(reading.person_id, DevicesSeen())
        found[reading.person_id] = (
            DevicesSeen(max(seen.here, counted), seen.elsewhere)
            if reading.room in place
            else DevicesSeen(seen.here, max(seen.elsewhere, counted))
        )
    return found


def told_by_devices(seen: Mapping[str, DevicesSeen]) -> CurrentIdentity:
    """Who is speaking to a voice device, as far as allowed devices tell (DL-289, DL-296).

    Somebody only when exactly one Person is probably there: one whose more reliable device is
    elsewhere probably is too. Devices show who is there, not who speaks, so they never give more
    than Moderate. A visitor without a device is never seen. Anything unclear is nobody.
    """
    nearby = [p for p, devices in seen.items() if devices.here >= max(devices.elsewhere, 1)]
    if len(nearby) > 1:
        return CurrentIdentity(IdentityState.AMBIGUOUS)
    for person_id in nearby:
        devices = seen[person_id]
        if (band := request_level(0, devices.here, devices.elsewhere)) is not None:
            return CurrentIdentity(IdentityState.KNOWN, person_id, band)
    return CurrentIdentity()


def recognized_in(
    hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str | None
) -> CurrentIdentity:
    """``told_by_devices`` for this Area; ``speaker`` adds the voice to it (DL-293)."""
    return told_by_devices(devices_seen(hass, entry, area_id))


def room_presence_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """Where the Person probably is now and why: for them and their caretaker, nobody else.

    ``rooms`` has one Room, or several when the evidence can't tell which. Others who may be in
    the Room are named only to whoever may see their trackers too.
    """
    if not may_see_trackers(hass, entry, user, person_id):
        return {"access": "private"}
    trust = trust_content(entry.runtime_data.stores)
    at = dt_util.utcnow()
    try:
        readings = _readings(hass, entry.runtime_data.room_trail, trust or {}, at)
    except ValueError:
        return {"access": "unavailable"}
    if trust is None:
        return {"access": "unavailable"}
    own = [r for r in readings if r.person_id == person_id]
    detected = {
        room: _detected(hass, entry, user, trust, room)
        for room in sorted({r.room for r in own if r.room is not None})
    }
    rooms, best = probable_rooms(person_id, own, detected, at)

    areas = ar.async_get(hass)

    def _name(room: str | None) -> str | None:
        area = areas.async_get_area(room) if room is not None else None
        return area.name if area is not None else None

    names = device_names(hass, entry, person_id)
    others: dict[str, Any] | None = None
    if len(rooms) == 1:
        everyone = frozenset(r.person_id for r in readings)
        answer = assess_room(rooms[0], readings, detected[rooms[0]], people=everyone, at=at)
        rest = [p for p in answer.candidates if p != person_id]
        seen = [p for p in rest if may_see_trackers(hass, entry, user, p)]
        others = {
            "names": sorted(_person_name(hass, p) for p in seen),
            "unnamed": len(seen) < len(rest),
        }
    return {
        "access": "open",
        "rooms": [_name(room) for room in rooms],
        "band": best,
        "detected": detected[rooms[0]] if len(rooms) == 1 else None,
        "others": others,
        "trackers": [
            {
                "name": names.get(r.entity_id, r.entity_id),
                "room": _name(r.room),
                "remembered": r.since is not None,
                "switching": r.switching,
                "reliability": r.reliability,
            }
            for r in own
        ],
    }


def _may_know_somebody_is_there(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> bool:
    """Whether this account's role may view whether somebody is in a Room, never who."""
    trust = trust_content(entry.runtime_data.stores)
    decision = evaluate_function(
        household_content(entry),
        trust,
        {FUNCTION_OCCUPANCY: OPERATIONS},
        resolved_person_id=linked_person_id(hass, user),
        function=FUNCTION_OCCUPANCY,
        operation=OPERATION_VIEW,
    )
    return decision.outcome is FunctionOutcome.ROLE_PERMITS


def _areas_of(entry: HTBWConfigEntry, place_id: str) -> frozenset[str]:
    """The Place's Areas: its own, or those of a Merged Place."""
    if not place_id.startswith(MERGED_ID_PREFIX):
        return frozenset({place_id})
    record = merged_record(entry, place_id)
    try:
        return frozenset(parse_merged(record).area_ids) if record is not None else frozenset()
    except KeyError, TypeError, ValueError:
        return frozenset()  # Unreadable: its page says so.


def place_presence_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str
) -> dict[str, Any]:
    """Who is probably in this Place now and why, as this account may know it (DL-281).

    A Person is named only to whoever may see their trackers (DL-280). Anybody else is only
    somebody, and only to an account whose role may view whether somebody is there. ``access``
    is ``none`` when there is nothing this account could ever be told. A named Person with a
    device here who is probably elsewhere has no ``band``; ``elsewhere`` has the other Rooms.
    """
    trust = trust_content(entry.runtime_data.stores)
    at = dt_util.utcnow()
    try:
        readings = _readings(hass, entry.runtime_data.room_trail, trust or {}, at)
    except ValueError:
        return {"access": "unavailable"}
    if trust is None:
        return {"access": "unavailable"}
    tracked = sorted({r.person_id for r in readings})
    visible = {p for p in tracked if may_see_trackers(hass, entry, user, p)}
    somebody = len(visible) < len(tracked) and _may_know_somebody_is_there(hass, entry, user)
    if not visible and not somebody:
        return {"access": "none"}

    here = _areas_of(entry, place_id)
    detected = {
        room: _detected(hass, entry, user, trust, room)
        for room in sorted({r.room for r in readings if r.room is not None})
    }
    areas = ar.async_get(hass)
    viewer = linked_person_id(hass, user)
    people: list[dict[str, Any]] = []
    unnamed = False
    for person_id in tracked:
        own = [r for r in readings if r.person_id == person_id]
        theirs = {r.room for r in own if r.room is not None}
        rooms, band = probable_rooms(
            person_id, own, {room: detected[room] for room in detected if room in theirs}, at
        )
        probably_here = not here.isdisjoint(rooms)
        if person_id not in visible:
            unnamed = unnamed or (somebody and probably_here)
            continue
        if not rooms or here.isdisjoint(theirs):
            continue
        trackers = []
        names = device_names(hass, entry, person_id)
        for r in own:
            area = areas.async_get_area(r.room) if r.room is not None else None
            trackers.append(
                {
                    "name": names.get(r.entity_id, r.entity_id),
                    "room": area.name if area is not None else None,
                    "here": r.room in here,
                    "remembered": r.since is not None,
                    "switching": r.switching,
                    "source": r.source,
                }
            )
        people.append(
            {
                "name": _person_name(hass, person_id),
                "is_self": person_id == viewer,
                "band": band if probably_here else None,
                "elsewhere": [
                    area.name
                    for room in rooms
                    if room not in here and (area := areas.async_get_area(room)) is not None
                ],
                "trackers": trackers,
            }
        )
    people.sort(key=lambda p: (-_BANDS.index(p["band"]), p["name"].casefold()))
    return {"access": "open", "people": people, "unnamed": unnamed}


def _person_name(hass: HomeAssistant, person_id: str) -> str:
    state = person_state(hass, person_id)
    return state.name if state is not None else ""
