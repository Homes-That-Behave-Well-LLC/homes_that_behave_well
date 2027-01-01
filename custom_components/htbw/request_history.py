"""Who started, stopped or moved the music, or had it follow them, by asking (WP-30B; DL-307).

One record for each request that did something; a question, or a request that failed, leaves none.
Kept for ten days in ``htbw.truth``, because it is something that happened in the home, and
then removed. Nothing here decides anything.

A request is a Person's only when they signed in, gave their PIN, or were recognized with at
least Moderate. Any other is Guest's, **with why the home didn't know**, and never with whose it
might have been: a record of a guess would be read as a fact.

**Where it came from** is kept too (DL-309): the voice assistant that heard it, or the browser or
app it was typed in, and a shared screen's account.

A record that can't be saved never holds up or undoes the music.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .assist_requests import Asker, Room, room_of
from .authorization import linked_person_id
from .const import STORE_TRUTH
from .models import HTBWConfigEntry
from .room_volumes import truth_section
from .save_origin import current_origin
from .security_levels import BAND_MODERATE, BANDS

_LOGGER = logging.getLogger(__name__)

SECTION_REQUESTS = "requests"
KEPT = timedelta(days=10)
LIMIT = 1000

STARTED, STOPPED, PAUSED, RESUMED, MOVED = "started", "stopped", "paused", "resumed", "moved"
# Asked for the music to follow them, and to stay (DL-313).
FOLLOW, STAY = "follow", "stay"
ACTS = frozenset({STARTED, STOPPED, PAUSED, RESUMED, MOVED, FOLLOW, STAY})

HOW_SIGNED_IN, HOW_PIN, HOW_EVIDENCE = "signed_in", "pin", "evidence"
WHY_NO_PIN = "no_pin"
WHY_NOT_SURE = "not_sure"

_TEXT = ("at", "act", "place", "place_name")
_MAYBE = (
    *("to", "to_name", "what", "person", "how", "why", "band", "match", "asked_in"),
    *("with", "device", "account"),
)


def _place(room: Room) -> str:
    return room.names[0]


def _who(hass: HomeAssistant, asker: Asker) -> dict[str, Any]:
    """Whose it was and how that was known, or why it wasn't."""
    person, band = asker.person_id, asker.band
    evidence = {"band": band, "match": asker.match, "devices": asker.devices}
    if person is None:
        why = asker.why if asker.voice else WHY_NO_PIN
        return {"person": None, "how": None, "why": why, **evidence}
    if band is None:
        own = asker.user is not None and linked_person_id(hass, asker.user) == person
        return {
            "person": person,
            "how": HOW_SIGNED_IN if own else HOW_PIN,
            "why": None,
            **evidence,
        }
    if BANDS.index(band) < BANDS.index(BAND_MODERATE):
        return {"person": None, "how": None, "why": WHY_NOT_SURE, **evidence}
    return {"person": person, "how": HOW_EVIDENCE, "why": None, **evidence}


def _from(hass: HomeAssistant, asker: Asker) -> dict[str, Any]:
    """Where it came from, by the names it has now; None for what isn't known (DL-309)."""
    device = account = origin = None
    if asker.voice:
        if asker.satellite_id is not None:
            found = er.async_get(hass).async_get(asker.satellite_id)
            held = dr.async_get(hass).async_get(found.device_id or "") if found else None
            state = hass.states.get(asker.satellite_id)
            device = (held.name_by_user or held.name) if held else state.name if state else None
    elif asker.user is not None:
        current = current_origin(hass)
        if current is not None and current[0] == asker.user.id:
            origin = current[1]
        own = linked_person_id(hass, asker.user)
        if asker.person_id is None or own != asker.person_id:
            account = asker.user.name
    return {"with": origin, "device": device, "account": account}


def _parse(raw: Any) -> dict[str, Any]:
    """One record; ``ValueError`` if malformed."""
    if (
        not isinstance(raw, dict)
        or not all(isinstance(raw.get(f), str) for f in _TEXT)
        or raw["act"] not in ACTS
        or not all(raw.get(f) is None or isinstance(raw[f], str) for f in _MAYBE)
        or not all(isinstance(raw.get(f), bool) for f in ("voice", "devices"))
        or not isinstance(raw.get("followed", False), bool)
        or (at := dt_util.parse_datetime(raw["at"])) is None
        or at.tzinfo is None
    ):
        raise ValueError("A request's record is malformed")
    return raw


def _recent(records: list[Any], now: datetime) -> list[dict[str, Any]]:
    oldest = now - KEPT
    return [
        r
        for r in map(_parse, records)
        if dt_util.parse_datetime(r["at"], raise_on_error=True) > oldest
    ]


def requests_made(entry: HTBWConfigEntry) -> list[dict[str, Any]]:
    """Those of the last ten days, oldest first. ``ValueError`` if they can't be read."""
    section = truth_section(entry, SECTION_REQUESTS)
    if section is None or not isinstance(held := section.get("music", []), list):
        raise ValueError("The requests cannot be read")
    return _recent(held, dt_util.utcnow())


async def _async_change(
    entry: HTBWConfigEntry, change: Callable[[list[dict[str, Any]]], list[dict[str, Any]]]
) -> None:
    def _apply(content: dict[str, Any]) -> None:
        section = content.setdefault(SECTION_REQUESTS, {})
        content[SECTION_REQUESTS] = {
            **section,
            "music": change(_recent(section.get("music", []), dt_util.utcnow()))[-LIMIT:],
        }

    stores = entry.runtime_data.stores
    try:
        if stores is None:
            raise ValueError("There is nowhere to keep it")
        await stores.async_commit(STORE_TRUTH, _apply)
    except Exception:  # noqa: BLE001
        # A malformed section is left as it is, and said on the page.
        _LOGGER.debug("A request couldn't be recorded", exc_info=True)


def async_note(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    act: str,
    room: Room,
    *,
    what: str | None = None,
    to: Room | None = None,
    followed: bool = False,
) -> None:
    """Record it after the answer, so nobody waits for it.

    ``followed``: nobody asked for this move, but for the music to follow them (DL-312).
    """
    asked_in = room_of(hass, entry, asker.area_id)
    record = {
        "at": dt_util.utcnow().isoformat(),
        "act": act,
        "place": room.place_id,
        "place_name": _place(room),
        "to": to.place_id if to is not None else None,
        "to_name": _place(to) if to is not None else None,
        "what": what,
        "voice": asker.voice,
        "followed": followed,
        "asked_in": _place(asked_in) if asked_in is not None and asker.voice else None,
        **_from(hass, asker),
        **_who(hass, asker),
    }
    entry.async_create_task(hass, _async_change(entry, lambda held: [*held, record]), "htbw note")


def async_forget_old(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Remove what is older than ten days, also where nobody has asked for anything since."""
    section: Mapping[str, Any] = truth_section(entry, SECTION_REQUESTS) or {}
    held = section.get("music")
    try:
        if not isinstance(held, list) or len(requests_made(entry)) == len(held):
            return
    except ValueError:
        return
    entry.async_create_task(hass, _async_change(entry, lambda kept: kept), "htbw forget")


__all__ = [
    "FOLLOW",
    "MOVED",
    "PAUSED",
    "RESUMED",
    "STARTED",
    "STAY",
    "STOPPED",
    "async_forget_old",
    "async_note",
    "requests_made",
]
