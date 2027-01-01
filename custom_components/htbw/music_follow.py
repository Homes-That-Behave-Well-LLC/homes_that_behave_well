"""Music that follows a Person from Room to Room, once they asked for it (WP-62; DL-312).

"Have the music follow me" starts it and "Leave it here" ends it; it is never offered or started
without being asked for. There is no time limit (DL-128). It is kept in memory only, so after a
restart of Home Assistant the music stays where it is.

**When it moves.** Devices lose their Room for seconds at a time, and now and then name a wrong
one, so the music waits until their devices have settled. How long is the Person's own choice, by
how sure it is where they are (``FollowAfter``, DL-316). That is the level their page says, by the
same rule (``probable_rooms``): High when two or more devices name the new Room, Moderate for only
one, Low when they name different Rooms or one keeps switching. While nothing tells two Rooms
apart, the music stays.

A device in a Room whose sensors detect nobody was left there and doesn't count. Seconds without
any Room neither count nor start the wait over.

Where a Person is only decides where music they may move goes. It permits nothing: who may use
the music and each speaker is asked again for every Room.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .assist_requests import Asker
from .concierge_profiles import NO_PROFILE, FollowAfter, person_key, profiles
from .models import HTBWConfigEntry
from .person_setup import household_content
from .room_presence import Reading, person_devices, probable_rooms
from .room_volumes import active_place
from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH

_LOGGER = logging.getLogger(__name__)

EVERY = timedelta(seconds=5)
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
    person_id: str,
    devices: Iterable[Reading],
    place_of: Callable[[str], str],
    chosen: FollowAfter,
    at: datetime,
) -> tuple[str, float] | None:
    """The Place a Person's devices name, and how long to wait for it; None when they can't."""
    named = [replace(d, room=place_of(d.room)) for d in devices if d.room is not None]
    places = {d.room: None for d in named if d.room is not None}
    found, level = probable_rooms(person_id, named, places, at)
    if level is None or len(found) != 1:
        return None
    waits = {
        BAND_VERY_HIGH: chosen.high,
        BAND_HIGH: chosen.high,
        BAND_MODERATE: chosen.moderate,
        BAND_LOW: chosen.low,
    }
    return found[0], waits[level]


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
    went = where_they_went(
        following.person_id,
        devices,
        lambda room: active_place(entry, room),
        chosen,
        dt_util.utcnow(),
    )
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
