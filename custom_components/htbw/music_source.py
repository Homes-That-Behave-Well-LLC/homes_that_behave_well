"""Music Assistant, as Home Assistant has it (WP-60; DL-183, DL-301).

The one place BehavesWell reaches Music Assistant. Searching, playing and moving music go
through the documented actions of Home Assistant's own integration, as the account that asked.

**Two things go past them, by the Owner's approval for these uses only** (DL-175, DL-301): reading
the list of genres, and creating and removing BehavesWell's own speaker groups. Home Assistant has
no action for either, so they use the connection its integration already holds
(``runtime_data.mass``). ``_client`` is the only place that touches it. Whatever it does not
understand counts as absent: a genre is then searched for by its name, and a Merged Place links
its speakers with Home Assistant's own ``media_player.join``.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from typing import Any

import probatio
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .music_words import PLAYLIST, SEARCHED

_LOGGER = logging.getLogger(__name__)

MUSIC_ASSISTANT = "music_assistant"
# What says that a player is playing Music Assistant's own queue, not an app's music.
ATTR_ACTIVE_QUEUE = "active_queue"
_GROUP_PROVIDER = "sync_group"
_PAGE = 250
_MAX_PLAYLISTS = 2000
_RESULTS = {kind: kind if kind == "radio" else f"{kind}s" for kind in SEARCHED}


@dataclass(frozen=True, slots=True)
class Item:
    """Something that can be played."""

    kind: str
    uri: str
    name: str
    artists: tuple[str, ...] = ()
    favorite: bool = False


def source(hass: HomeAssistant) -> ConfigEntry[Any] | None:
    """The Music Assistant that is running; None while there is none."""
    return next(
        (
            entry
            for entry in hass.config_entries.async_entries(
                MUSIC_ASSISTANT, include_ignore=False, include_disabled=False
            )
            if entry.state is ConfigEntryState.LOADED
        ),
        None,
    )


def player_id(hass: HomeAssistant, speaker: str) -> str | None:
    """Music Assistant's identifier of a speaker, which may be set up by its own brand's entity.

    Both carry the speaker's own identifier. None when Music Assistant doesn't have it.
    """
    registry = er.async_get(hass)
    found = registry.async_get(speaker)
    if found is None or (
        found.platform != MUSIC_ASSISTANT
        and registry.async_get_entity_id(MEDIA_PLAYER_DOMAIN, MUSIC_ASSISTANT, found.unique_id)
        is None
    ):
        return None
    return found.unique_id


def player_named(hass: HomeAssistant, identifier: str) -> str | None:
    """Home Assistant's entity for one of Music Assistant's players; None while it can't work."""
    player = er.async_get(hass).async_get_entity_id(
        MEDIA_PLAYER_DOMAIN, MUSIC_ASSISTANT, identifier
    )
    state = hass.states.get(player) if player is not None else None
    return player if state is not None and state.state != STATE_UNAVAILABLE else None


def player_for(hass: HomeAssistant, speaker: str) -> str | None:
    """Music Assistant's player for a speaker; None when it can't play now."""
    identifier = player_id(hass, speaker)
    return player_named(hass, identifier) if identifier is not None else None


def has_queue(hass: HomeAssistant, player: str) -> bool:
    """Whether the music there is Music Assistant's own, so that it can be moved or continued."""
    state = hass.states.get(player)
    return state is not None and bool(state.attributes.get(ATTR_ACTIVE_QUEUE))


async def async_act(
    hass: HomeAssistant,
    context: Context,
    domain: str,
    action: str,
    data: dict[str, Any],
    *,
    answer: bool = False,
) -> dict[str, Any] | None:
    """Home Assistant's own action; None when it failed."""
    try:
        response = await hass.services.async_call(
            domain, action, data, blocking=True, context=context, return_response=answer
        )
    except HomeAssistantError, ValueError, probatio.Invalid:
        _LOGGER.debug("The action %s.%s failed", domain, action, exc_info=True)
        return None
    return response if isinstance(response, dict) else {}


def _item(raw: Any, kind: str) -> Item | None:
    if not isinstance(raw, dict) or not raw.get("uri") or not raw.get("name"):
        return None
    return Item(
        kind,
        str(raw["uri"]),
        str(raw["name"]),
        tuple(str(a["name"]) for a in raw.get("artists") or [] if a.get("name")),
        bool(raw.get("favorite")),
    )


async def async_search(
    hass: HomeAssistant,
    context: Context,
    what: str,
    kinds: tuple[str, ...],
    artist: str | None = None,
) -> dict[str, list[Item]] | None:
    """What every source set up in Music Assistant has by that name; None when it can't say."""
    if (entry := source(hass)) is None:
        return None
    data: dict[str, Any] = {
        "config_entry_id": entry.entry_id,
        "name": what,
        "media_type": list(kinds),
        "limit": 5,
    }
    if artist:
        data["artist"] = artist
    found = await async_act(hass, context, MUSIC_ASSISTANT, "search", data, answer=True)
    if found is None:
        return None
    return {
        kind: [i for raw in found.get(_RESULTS[kind]) or [] if (i := _item(raw, kind)) is not None]
        for kind in kinds
    }


async def async_library(
    hass: HomeAssistant, context: Context, kind: str, **wanted: Any
) -> list[Item] | None:
    """What is in the library of that kind, a page at most; None when it can't say."""
    if (entry := source(hass)) is None:
        return None
    data = {"config_entry_id": entry.entry_id, "media_type": kind, "limit": _PAGE, **wanted}
    found = await async_act(hass, context, MUSIC_ASSISTANT, "get_library", data, answer=True)
    if found is None:
        return None
    return [i for raw in found.get("items") or [] if (i := _item(raw, kind)) is not None]


async def async_playlists(hass: HomeAssistant, context: Context) -> list[Item] | None:
    """Every playlist this account may use, by name; None when Music Assistant can't say."""
    result: dict[str, Item] = {}
    for offset in range(0, _MAX_PLAYLISTS, _PAGE):
        page = await async_library(hass, context, PLAYLIST, offset=offset)
        if page is None:
            return None
        result |= {i.uri: i for i in page}
        if len(page) < _PAGE:
            break
    return sorted(result.values(), key=lambda i: (i.name.casefold(), i.uri))


async def async_play(
    hass: HomeAssistant,
    context: Context,
    player: str,
    uris: list[str],
    *,
    shuffle: bool = False,
    enqueue: str | None = None,
    similar: bool = False,
) -> bool:
    """Play these on a Music Assistant player; False when it couldn't."""
    data: dict[str, Any] = {
        ATTR_ENTITY_ID: player,
        "media_id": uris,
        "enqueue": enqueue or "replace",
    }
    if shuffle:
        data["shuffle"] = True
    if similar:
        data["radio_mode"] = True
    return await async_act(hass, context, MUSIC_ASSISTANT, "play_media", data) is not None


async def async_move(hass: HomeAssistant, context: Context, origin: str, target: str) -> bool:
    """Move the whole queue, playing on, to another player; False when it couldn't."""
    data = {ATTR_ENTITY_ID: target, "source_player": origin, "auto_play": True}
    return await async_act(hass, context, MUSIC_ASSISTANT, "transfer_queue", data) is not None


# --- Past Home Assistant's actions (DL-175, DL-301) -----------------------------------------


def _client(hass: HomeAssistant) -> Any | None:
    """The connection Home Assistant's integration holds; None when there is none to use."""
    entry = source(hass)
    return getattr(getattr(entry, "runtime_data", None), "mass", None)


async def async_genre(hass: HomeAssistant, name: str) -> Item | None:
    """Music Assistant's own genre of that name, if its list can be read."""
    try:
        found = await _client(hass).music.get_library_genres(  # type: ignore[union-attr]
            search=name, content_type="music", hide_empty=True
        )
        for genre in found:
            if str(genre.name).casefold() == name.casefold() and genre.uri:
                return Item("genre", str(genre.uri), str(genre.name))
    except Exception:  # noqa: BLE001 - nothing it does is promised
        _LOGGER.debug("Music Assistant's genres couldn't be read", exc_info=True)
    return None


async def async_any_genre(hass: HomeAssistant) -> tuple[Item | None, bool]:
    """One of Music Assistant's genres by chance, and whether they could be read at all."""
    try:
        found = await _client(hass).music.get_library_genres(  # type: ignore[union-attr]
            content_type="music", hide_empty=True
        )
        genres = [Item("genre", str(g.uri), str(g.name)) for g in found if g.uri]
    except Exception:  # noqa: BLE001 - nothing it does is promised
        _LOGGER.debug("Music Assistant's genres couldn't be read", exc_info=True)
        return None, False
    return (random.choice(genres) if genres else None), True  # noqa: S311


def in_sync(hass: HomeAssistant, members: list[str]) -> dict[str, set[str]] | None:
    """Who of these Music Assistant says can play in sync with whom (DL-308); None if unknown."""
    try:
        players = _client(hass).players  # type: ignore[union-attr]
        can = {m: set(players.get(m).can_group_with) for m in members}
    except Exception:  # noqa: BLE001 - nothing it does is promised
        _LOGGER.debug("Music Assistant's speakers couldn't be read", exc_info=True)
        return None
    return {m: {o for o in members if o != m and (o in can[m] or m in can[o])} for m in members}


def grouped_or_off(hass: HomeAssistant, member: str) -> bool:
    """Whether a player says nothing about syncing now: it is grouped already, or unavailable."""
    try:
        player = _client(hass).players.get(member)  # type: ignore[union-attr]
        return bool(not player.available or player.synced_to or len(set(player.group_members)) > 1)
    except Exception:  # noqa: BLE001 - nothing it does is promised
        return True


async def async_create_group(hass: HomeAssistant, name: str, members: list[str]) -> str | None:
    """A group of these players, all by Music Assistant's identifiers; None when it couldn't."""
    try:
        group = await _client(hass).players.create_group_player(  # type: ignore[union-attr]
            _GROUP_PROVIDER, name, members, dynamic=True
        )
        return str(group.player_id) or None
    except Exception:  # noqa: BLE001 - nothing it does is promised
        _LOGGER.debug("Music Assistant couldn't create a group", exc_info=True)
        return None


def group_gone(hass: HomeAssistant, group_id: str, members: list[str]) -> bool:
    """Whether somebody removed a group there, and not only that it is still starting."""
    try:
        players = _client(hass).players  # type: ignore[union-attr]
        return players.get(group_id) is None and all(players.get(m) is not None for m in members)
    except Exception:  # noqa: BLE001 - nothing it does is promised
        return False


async def async_remove_group(hass: HomeAssistant, group_id: str) -> bool:
    """Remove a group BehavesWell created; True when Music Assistant did."""
    try:
        await _client(hass).players.remove_group_player(group_id)  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001 - nothing it does is promised
        _LOGGER.debug("Music Assistant couldn't remove a group", exc_info=True)
        return False
    return True


__all__ = [
    "Item",
    "async_create_group",
    "async_genre",
    "grouped_or_off",
    "in_sync",
    "async_library",
    "async_move",
    "async_play",
    "async_playlists",
    "async_act",
    "async_remove_group",
    "async_search",
    "group_gone",
    "has_queue",
    "player_for",
    "player_id",
    "player_named",
    "source",
]
