"""Music that follows a Person from Room to Room, once they asked for it (WP-62; DL-312).

"Have the music follow me" starts it and "Leave it here" ends it; it is never offered or started
without being asked for. There is no time limit (DL-128). It is kept in memory only, so after a
restart of Home Assistant the music stays where it is.

**When it moves.** Devices lose their Room for seconds at a time, and now and then name a wrong
one, so the music waits until their devices have settled:

- two or more that all name the new Room, or only one that names a Room at all: each as long as
  the Person chose (``FollowAfter``, DL-313);
- they name different Rooms: the one their Person calls more reliable counts, after ``APART``
  seconds at least. When none is more reliable, the music stays.

A device in a Room whose sensors detect nobody was left there and doesn't count. Seconds without
any Room neither count nor start the wait over.

Where a Person is only decides where music they may move goes. It permits nothing: who may use
the music and each speaker is asked again for every Room.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .assist_requests import Asker
from .concierge_profiles import NO_PROFILE, FollowAfter, person_key, profiles
from .evidence_points import points
from .models import HTBWConfigEntry
from .person_setup import household_content
from .room_presence import Reading, person_devices
from .room_volumes import active_place

_LOGGER = logging.getLogger(__name__)

EVERY = timedelta(seconds=5)
# An engineering value, from how real devices changed Rooms (DL-312); not the household's.
APART = 120
# Between two songs nothing plays for a moment; longer than this, the music was stopped.
SILENT = 60.0


@dataclass(slots=True)
class Following:
    """One Person's music: who asked, where it is, and where they seem to have gone."""

    person_id: str
    asker: Asker
    place_id: str
    going: str | None = None
    settled: float = 0.0
    silent: float = 0.0
    # The Place already told that the music can't come, and the one it couldn't be moved to.
    told: str | None = None
    failed: str | None = None
    # For their page (DL-315): the music waits while paused, and couldn't come where they are.
    paused: bool = False
    stays: bool = False


# What the music does there: whether any does, and whether it plays now.
type Music = Callable[[str], tuple[bool, bool]]
# Takes it along; whether it is there now.
type Carry = Callable[[Following, str], Awaitable[bool]]


@dataclass
class Followed:
    """Everybody's, by Person, and the clock that runs only while there is any."""

    people: dict[str, Following] = field(default_factory=dict)
    clock: CALLBACK_TYPE | None = None
    at: datetime | None = None
    busy: bool = False

    @callback
    def stop(self) -> None:
        """Follow nobody any more."""
        self.people.clear()
        self.rest()

    @callback
    def rest(self) -> None:
        """Stop the clock when nobody is followed."""
        if not self.people and self.clock is not None:
            self.clock()
            self.clock = None


def where_they_went(
    devices: Iterable[Reading], place_of: Callable[[str], str], chosen: FollowAfter
) -> tuple[str, float] | None:
    """The Place a Person's devices name, and how long to wait for it; None when they can't."""
    best: dict[str, int] = {}
    known: dict[str, str] = {}
    for device in devices:
        if device.room is not None:
            place = place_of(device.room)
            # Two trackers of one device are one.
            known[device.group or device.entity_id] = place
            best[place] = max(best.get(place, 0), points(device.reliability))
    if not best:
        return None
    if len(best) == 1:
        return next(iter(best)), chosen.several if len(known) > 1 else chosen.one
    first, second = sorted(best, key=lambda place: best[place], reverse=True)[:2]
    return (first, max(APART, chosen.several, chosen.one)) if best[first] > best[second] else None


def _chosen(entry: HTBWConfigEntry, person_id: str) -> FollowAfter:
    """How long this Person chose to wait."""
    try:
        held = profiles(household_content(entry) or {})
    except ValueError:
        return FollowAfter()
    return held.get(person_key(person_id), NO_PROFILE).follow


def followed_in(entry: HTBWConfigEntry, place_id: str) -> Following | None:
    """Whose music follows them from this Place now."""
    people = entry.runtime_data.followed.people.values()
    return next((f for f in people if active_place(entry, f.place_id) == place_id), None)


@callback
def async_unfollow(entry: HTBWConfigEntry, following: Following | None) -> None:
    """Leave the music where it is."""
    followed: Followed = entry.runtime_data.followed
    if following is not None and followed.people.get(following.person_id) is following:
        del followed.people[following.person_id]
        followed.rest()


@callback
def async_follow(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    place_id: str,
    music: Music,
    carry: Carry,
) -> None:
    """Have this Place's music follow them; what followed them before no longer does."""
    followed: Followed = entry.runtime_data.followed
    person_id = asker.person_id or ""
    followed.people[person_id] = Following(person_id, asker, place_id)
    if followed.clock is not None:
        return
    followed.at = dt_util.utcnow()

    async def _look(_now: datetime) -> None:
        if followed.busy:
            return
        followed.busy = True
        try:
            at = dt_util.utcnow()
            passed = (at - followed.at).total_seconds() if followed.at is not None else 0.0
            followed.at = at
            for following in list(followed.people.values()):
                await _async_look(hass, entry, following, passed, music, carry)
        except Exception:  # noqa: BLE001
            # The next look tries again; the music stays where it is until then.
            _LOGGER.warning("The music couldn't follow somebody", exc_info=True)
        finally:
            followed.busy = False

    followed.clock = async_track_time_interval(
        hass, _look, EVERY, name="BehavesWell music that follows", cancel_on_shutdown=True
    )


async def _async_look(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    following: Following,
    passed: float,
    music: Music,
    carry: Carry,
) -> None:
    """One look at one Person: end it, wait, or take the music along."""
    following.place_id = active_place(entry, following.place_id)
    some, playing = music(following.place_id)
    following.silent = 0.0 if some else following.silent + passed
    following.paused = some and not playing
    devices = person_devices(hass, entry, following.person_id)
    if devices is None or following.silent >= SILENT:
        async_unfollow(entry, following)
        return
    chosen = _chosen(entry, following.person_id)
    went = where_they_went(devices, lambda room: active_place(entry, room), chosen)
    if went is None:
        return
    place, wait = went
    if place != following.going:
        following.going, following.settled = place, 0.0
        following.told = following.failed = None
        following.stays = False
    else:
        following.settled += passed
    if place == following.place_id or not playing or following.settled < wait:
        return
    following.stays = not await carry(following, place)
    if not following.stays:
        following.place_id = place


__all__ = [
    "Followed",
    "Following",
    "async_follow",
    "async_unfollow",
    "followed_in",
    "where_they_went",
]
