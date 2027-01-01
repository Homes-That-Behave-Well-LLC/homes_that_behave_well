"""Speaker groups BehavesWell makes and removes, for Merged Places and Rooms (DL-301, DL-308).

When Places are merged, BehavesWell has Music Assistant make a group of the speakers chosen in
each Room, so that music and answers are heard on all of them together. Nobody sets anything up
in Music Assistant. When they are unmerged the group is removed, and only ever one recorded here.
A Room whose speakers the household chose to use together has one too, where Music Assistant says
they can play in sync, until they are used apart or the Room is merged.

.. code-block:: text

    htbw.truth: {"speaker_groups": {"<Music Assistant's identifier>": {
        "place": "<merged_id or area_id>", "name": str, "members": [identifiers, in order],
        "origin": "<identifier>" | null}}}

- **Music from before the merge** is given to the group when one Room alone was playing some;
  ``origin`` is where it came from, and it goes back there at Unmerge. New music asked for
  clears it, so that music ends with the group.
- **Later is fine.** What Music Assistant can't do now is tried again every few minutes. Until
  then, and wherever no group can be made, each speaker plays by itself (``room_audio``) or
  linked by Home Assistant's own ``media_player.join`` (``music_requests``).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.media_player import ATTR_GROUP_MEMBERS
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_PLAYING
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.event import async_track_time_interval

from .commissioning import merged_places
from .const import MERGED_ID_PREFIX, STORE_TRUTH, InteractionFunction, StoreCondition
from .models import HTBWConfigEntry
from .music_source import (
    async_act,
    async_create_group,
    async_move,
    async_remove_group,
    group_gone,
    grouped_or_off,
    has_queue,
    in_sync,
    player_for,
    player_id,
    player_named,
    source,
)
from .room_audio import async_restore, async_start_at_resume
from .room_volumes import (
    MUSIC,
    SECTION_ROOM_VOLUMES,
    SECTION_SPEAKER_GROUPS,
    active_place,
    answer_speakers,
    group_speakers,
    place_speakers,
    room_together,
    speaker_group,
    truth_section,
)

_LOGGER = logging.getLogger(__name__)

RETRY = timedelta(minutes=5)
# How long Home Assistant may take to have a new group's player.
_APPEARS, _LOOK = 15, 0.5
# What to remove when BehavesWell itself is, once its own records are closed.
_KNOWN = "htbw_speaker_groups"
_FIELDS = {"place", "name", "members", "origin"}


@dataclass(frozen=True, slots=True)
class Group:
    """A group BehavesWell made."""

    place_id: str
    name: str
    members: tuple[str, ...]
    origin: str | None = None


def groups(entry: HTBWConfigEntry) -> dict[str, Group]:
    """Every group BehavesWell made and hasn't removed; ``ValueError`` if unreadable."""
    section = truth_section(entry, SECTION_SPEAKER_GROUPS)
    if section is None:
        raise ValueError("The speaker groups cannot be read")
    result = {}
    for group_id, raw in section.items():
        if (
            not isinstance(raw, dict)
            or set(raw) != _FIELDS
            or not isinstance(raw["place"], str)
            or not isinstance(raw["name"], str)
            or not isinstance(raw["members"], list)
            or not all(isinstance(m, str) for m in raw["members"])
            or not isinstance(raw["origin"], str | None)
        ):
            raise ValueError("Malformed speaker groups")
        result[group_id] = Group(raw["place"], raw["name"], tuple(raw["members"]), raw["origin"])
    return result


async def _async_change(entry: HTBWConfigEntry, apply: Callable[[dict[str, Any]], None]) -> bool:
    stores = entry.runtime_data.stores
    store = None if stores is None else stores.stores.get(STORE_TRUTH)
    if stores is None or store is None or store.condition is not StoreCondition.READY:
        return False
    return bool((await stores.async_commit(STORE_TRUTH, apply)).verified)


async def _async_record(entry: HTBWConfigEntry, group_id: str, group: Group | None) -> bool:
    def _apply(content: dict[str, Any]) -> None:
        section = content.setdefault(SECTION_SPEAKER_GROUPS, {})
        if group is None:
            section.pop(group_id, None)
            return
        section[group_id] = {
            "place": group.place_id,
            "name": group.name,
            "members": list(group.members),
            "origin": group.origin,
        }

    return await _async_change(entry, _apply)


def _playing(hass: HomeAssistant, player: str | None) -> bool:
    state = hass.states.get(player) if player is not None else None
    return state is not None and state.state == STATE_PLAYING


def _rooms(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, str]:
    """The Rooms that use several speakers together now, by name; not one that is merged."""
    areas = ar.async_get(hass)
    return {
        record.key: area.name
        for record in entry.runtime_data.records
        if (area := areas.async_get_area(record.key)) is not None
        and active_place(entry, record.key) == record.key
        and group_speakers(hass, entry, record.key)
    }


async def async_align(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Make and remove groups until they are what the Places need."""
    async with entry.runtime_data.groups_lock:
        try:
            held = groups(entry)
        except ValueError:
            return
        places = {m.merged_id: r.title for r, m in merged_places(entry) if m is not None}
        if any(m is None for _, m in merged_places(entry)):
            return  # Unreadable: nothing is taken for gone.
        await _async_forget_volumes(entry, places)
        try:
            places |= (rooms := _rooms(hass, entry))
            speakers = {p: group_speakers(hass, entry, p) for p in places}
        except KeyError, TypeError, ValueError:
            return
        hass.data[_KNOWN] = set(held)
        if source(hass) is None:
            return
        wanted = {}
        for place_id, name in places.items():
            members = tuple(
                dict.fromkeys(m for s in speakers[place_id] if (m := player_id(hass, s)))
            )
            if len(members) > 1:
                wanted[place_id] = (name, members)
        kept = set()
        for group_id, group in held.items():
            if not await _async_keep(hass, entry, group_id, group, wanted, places):
                continue
            kept.add(group.place_id)
        for place_id, (name, members) in wanted.items():
            # In one Room, speakers out of sync would echo.
            if place_id not in kept and (
                place_id not in rooms or sync_problem(hass, speakers[place_id]) is None
            ):
                await _async_make(hass, entry, Group(place_id, name, members))
        hass.data[_KNOWN] = set(truth_section(entry, SECTION_SPEAKER_GROUPS) or {})


async def _async_keep(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    group_id: str,
    group: Group,
    wanted: dict[str, tuple[str, tuple[str, ...]]],
    places: dict[str, str],
) -> bool:
    """Whether this group stays; else it is removed, and stays recorded until it is."""
    player = player_named(hass, group_id)
    need = wanted.get(group.place_id)
    gone = group_gone(hass, group_id, list(group.members))
    same = need is not None and need[0] == group.name and set(need[1]) == set(group.members)
    # Anything else new waits until nobody is listening.
    if not gone and (same or (group.place_id in places and _playing(hass, player))):
        return True
    if not gone and group.place_id in entry.runtime_data.audio:
        # Lowered for a moment: its speakers get their volume back while it still has them.
        await async_restore(hass, entry, group.place_id)
    if not gone and player is not None and _playing(hass, player):
        origin = player_named(hass, group.origin) if group.origin is not None else None
        if not group.place_id.startswith(MERGED_ID_PREFIX):
            # Used apart again: it plays on in the Room, on the speaker used now.
            now = next(iter(place_speakers(hass, entry, group.place_id)), None)
            origin = player_for(hass, now) if now is not None else None
        if origin is None or not await async_move(hass, Context(), player, origin):
            stop = {ATTR_ENTITY_ID: player}
            await async_act(hass, Context(), MEDIA_PLAYER_DOMAIN, "media_stop", stop)
    if not gone and not await async_remove_group(hass, group_id):
        return True
    return not await _async_record(entry, group_id, None)


async def _async_make(hass: HomeAssistant, entry: HTBWConfigEntry, group: Group) -> None:
    group_id = await async_create_group(hass, group.name, list(group.members))
    if group_id is None:
        return
    if not await _async_record(entry, group_id, group):
        # It couldn't be remembered, so it could never be removed later.
        await async_remove_group(hass, group_id)
        return
    for _ in range(int(_APPEARS / _LOOK)):
        if player_named(hass, group_id) is not None:
            break
        await asyncio.sleep(_LOOK)
    if (target := player_named(hass, group_id)) is None:
        return
    # One Room's music spreads to all. Two Rooms' different music carries on as it is.
    used = place_speakers(hass, entry, group.place_id)
    if len(used) < 2:
        return  # A Room's group for answers only: its music stays where it is.
    speakers = [s for s in used if _playing(hass, s)]
    origin = player_for(hass, speakers[0]) if len(speakers) == 1 else None
    if origin is None or not has_queue(hass, origin):
        return
    await async_start_at_resume(hass, entry, group.place_id, leave=speakers[0])
    if await async_move(hass, Context(), origin, target):
        came_from = player_id(hass, speakers[0])
        await _async_record(
            entry, group_id, Group(group.place_id, group.name, group.members, came_from)
        )


async def _async_forget_volumes(entry: HTBWConfigEntry, places: dict[str, str]) -> None:
    """A Merged Place's own volumes end with it."""
    section = truth_section(entry, SECTION_ROOM_VOLUMES) or {}
    ended = [p for p in section if p.startswith(MERGED_ID_PREFIX) and p not in places]
    if not ended:
        return

    def _apply(content: dict[str, Any]) -> None:
        for place_id in ended:
            content[SECTION_ROOM_VOLUMES].pop(place_id, None)

    await _async_change(entry, _apply)


async def async_new_music(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> None:
    """New music was asked for in a Place with a group: it ends there, with the group."""
    try:
        held = next(((g, r) for g, r in groups(entry).items() if r.place_id == place_id), None)
    except ValueError:
        return
    if held is not None and held[1].origin is not None:
        group_id, group = held
        await _async_record(entry, group_id, Group(group.place_id, group.name, group.members))


def async_align_soon(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Align in the background: a Save never waits for Music Assistant."""
    entry.async_create_background_task(hass, async_align(hass, entry), "htbw speaker groups")


def async_follow_groups(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Align now and every few minutes, until the entry unloads."""

    async def _again(_now: datetime) -> None:
        await async_align(hass, entry)

    entry.async_on_unload(async_track_time_interval(hass, _again, RETRY))
    async_align_soon(hass, entry)


async def async_remove_all(hass: HomeAssistant) -> None:
    """As BehavesWell is removed from Home Assistant: whatever Music Assistant can remove now."""
    for group_id in hass.data.pop(_KNOWN, ()):
        await async_remove_group(hass, group_id)


def _named(hass: HomeAssistant, speaker: str) -> str:
    state = hass.states.get(speaker)
    return state.name if state is not None else speaker


def sync_problem(hass: HomeAssistant, speakers: list[str]) -> tuple[str, list[str]] | None:
    """Why these can't play in sync, and which of them it is about; None when they can (DL-308).

    ``music_assistant``: there is none. ``missing``: it doesn't have them. ``unknown``: it says
    nothing now, as while they are grouped or off. ``apart``: they can't.
    """
    if source(hass) is None:
        return "music_assistant", speakers
    members = {s: m for s in speakers if (m := player_id(hass, s)) is not None}
    if len(members) < len(speakers):
        return "missing", [s for s in speakers if s not in members]
    can = in_sync(hass, list(members.values()))
    if can is None:
        return "unknown", speakers
    best: list[str] = []
    for first in speakers:
        fit = [first]
        for other in speakers:
            if all(members[other] in can[members[f]] for f in fit):
                fit.append(other)
        best = max(best, fit, key=len)
    if len(best) == len(speakers):
        return None
    if unsure := [s for s in speakers if grouped_or_off(hass, members[s])]:
        return "unknown", unsure
    return "apart", speakers if len(best) == 1 else [s for s in speakers if s not in best]


def may_play_together(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speakers: list[str]
) -> tuple[str, list[str]] | None:
    """``sync_problem``, unless this Room uses just these together already."""
    if set(group_speakers(hass, entry, place_id)) == set(speakers):
        return None
    return sync_problem(hass, speakers)


def together_choice(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    place_id: str,
    speakers: list[str],
    function: InteractionFunction,
    *,
    follows: bool,
) -> dict[str, Any] | None:
    """Whether a Room may use all these speakers together, for Setup; None with fewer than two.

    ``follows``: nothing was chosen for this role itself.
    """
    if place_id.startswith(MERGED_ID_PREFIX) or len(speakers) < 2:
        return None
    chosen = [] if follows else room_together(hass, entry, place_id, function)
    everyone = set(chosen) == set(speakers)
    problem = may_play_together(hass, entry, place_id, speakers)
    return {
        "chosen": [_named(hass, s) for s in chosen],
        "all": everyone,
        "offered": problem is None,
        "reason": problem[0] if problem is not None else None,
        "about": [_named(hass, s) for s in problem[1]] if problem is not None else [],
    }


def together_view(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    place_id: str,
    function: InteractionFunction = MUSIC,
) -> dict[str, Any] | None:
    """How a Place's speakers work as one; None while it uses fewer than two together."""
    merged = place_id.startswith(MERGED_ID_PREFIX)
    group = speaker_group(hass, entry, place_id)
    if not merged:
        speakers = room_together(hass, entry, place_id, function)
    elif function is MUSIC:
        speakers = list(place_speakers(hass, entry, place_id))
    else:
        speakers, _ = answer_speakers(hass, entry, place_id)
    if len(speakers) < 2:
        return None
    if function is not MUSIC and answer_speakers(hass, entry, place_id)[1] is None:
        group = None  # It is for other speakers than these.

    def _name(speaker: str) -> str:
        return _named(hass, speaker)

    state = hass.states.get(group[1]) if group is not None else None
    # Only a group that plays says who plays along.
    playing = state is not None and state.state == STATE_PLAYING
    along = state.attributes.get(ATTR_GROUP_MEMBERS) if state is not None and playing else None
    left_out = [
        _name(s)
        for s in speakers
        if (player := player_for(hass, s)) is None or (along and player not in along)
    ]
    return {
        "speakers": [_name(s) for s in speakers],
        "grouped": group is not None,
        "left_out": left_out if source(hass) is not None else [],
        "music_assistant": source(hass) is not None,
        # A Room's are used one at a time until its group works.
        "until": None if merged else _name(speakers[0]),
    }


__all__ = [
    "Group",
    "async_align",
    "async_align_soon",
    "async_follow_groups",
    "async_new_music",
    "async_remove_all",
    "groups",
    "sync_problem",
    "together_choice",
    "together_view",
]
