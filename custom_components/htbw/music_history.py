"""The last song played in a Place, from Home Assistant's own history (WP-60; DL-304).

Nothing is kept for this: Home Assistant's recorder has what each speaker played, for as long as
the household lets it (10 days unless changed).

``get_significant_states`` is asked for every change. ``state_changes_during_period`` leaves out
what changes while a speaker keeps playing, which is when one song follows another.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial

from homeassistant.components.media_player import (
    ATTR_MEDIA_ARTIST,
    ATTR_MEDIA_CONTENT_ID,
    ATTR_MEDIA_TITLE,
)
from homeassistant.const import STATE_PLAYING
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

DAYS = 10
# A speaker and Music Assistant's player for it report the same song moments apart.
_TOGETHER = timedelta(minutes=2)
# What speakers give as a title that isn't music.
_NOT_MUSIC = frozenset({"announcement", "tv", "line-in"})


@dataclass(frozen=True, slots=True)
class Song:
    """What was played, by its name."""

    title: str
    artist: str | None = None

    @property
    def called(self) -> str:
        """Its name, with the artist where there is one."""
        return f"{self.title} by {self.artist}" if self.artist else self.title


def song(state: State | None) -> Song | None:
    """What a speaker plays in this state; None for nothing, a spoken message or the television."""
    if state is None or state.state != STATE_PLAYING:
        return None
    title, artist, source = (
        state.attributes.get(a)
        for a in (ATTR_MEDIA_TITLE, ATTR_MEDIA_ARTIST, ATTR_MEDIA_CONTENT_ID)
    )
    if not title or str(title).casefold() in _NOT_MUSIC or "tts" in str(source or "").casefold():
        return None
    return Song(str(title), str(artist) if artist else None)


def keeps_history(hass: HomeAssistant) -> bool:
    """Whether Home Assistant keeps a history at all."""
    return "recorder" in hass.config.components


def _last(
    states: Iterable[State], until: datetime, now: Collection[Song]
) -> tuple[datetime, Song] | None:
    """The newest song that isn't playing now, and when it ended."""
    for state in reversed(list(states)):
        if (found := song(state)) is not None and found not in now:
            return until, found
        until = state.last_updated
    return None


async def async_last_song(
    hass: HomeAssistant, players: list[str], now: Collection[Song]
) -> tuple[Song, datetime] | None:
    """The last song on any of these and when it ended; the first player's word goes first.

    One day at a time, newest first, so that a busy speaker's whole history is seldom read.
    """
    from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415

    end = dt_util.utcnow()
    until = dict.fromkeys(players, end)
    for _ in range(DAYS):
        start = end - timedelta(days=1)
        changes = await get_instance(hass).async_add_executor_job(
            partial(
                history.get_significant_states,
                hass,
                start,
                end,
                players,
                include_start_time_state=False,
                significant_changes_only=False,
            )
        )
        found: list[tuple[datetime, Song]] = []
        for player in players:
            states = [s for s in changes.get(player, []) if isinstance(s, State)]
            if (last := _last(states, until[player], now)) is not None:
                found.append(last)
            if states:
                until[player] = states[0].last_updated
        if found:
            newest = max(at for at, _ in found)
            at, played = next(f for f in found if newest - f[0] <= _TOGETHER)
            return played, at
        end = start
    return None
