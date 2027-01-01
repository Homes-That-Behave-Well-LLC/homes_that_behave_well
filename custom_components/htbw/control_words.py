"""Reads what is asked of a Room's lights, shades and the like, in the home's words (DL-305).

As ``assist_words``: the names are the household's, the words around them are few and fixed, and
only whole sentences are understood. What the name stands for is found by ``room_controls``.
Pure functions over text.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from .assist_words import plain


class Do(StrEnum):
    """What is wanted. Up and down are brighter and dimmer, or open and closed, and so on."""

    ON = "on"
    OFF = "off"
    SET = "set"
    UP = "up"
    DOWN = "down"
    OPEN = "open"
    CLOSE = "close"
    STOP = "stop"
    COLOR = "color"


# Colors people name: hue and saturation, or for a white how warm it is, in kelvin.
COLORS: dict[str, tuple[float, float] | int] = {
    "red": (0, 100),
    "orange": (30, 100),
    "yellow": (55, 100),
    "green": (120, 100),
    "turquoise": (174, 72),
    "cyan": (180, 100),
    "blue": (240, 100),
    "purple": (277, 87),
    "magenta": (300, 100),
    "pink": (330, 59),
    "warm white": 2700,
    "soft white": 2700,
    "white": 4000,
    "cool white": 6000,
    "daylight": 6000,
}


@dataclass(frozen=True, slots=True)
class ControlAsked:
    """A request for devices. ``names`` is what they were called; none means the lights.

    ``everything``: "all the lights", whatever each is called. ``room`` is None when none was named.
    """

    do: Do
    names: tuple[str, ...] = ()
    room: str | None = None
    everything: bool = False
    level: int | None = None
    color: str | None = None


_TURN = r"(?:turn|switch|put)"
_COLOR = "|".join(sorted(COLORS, key=len, reverse=True))
_SAID: tuple[tuple[re.Pattern[str], Do], ...] = tuple(
    (re.compile(pattern), do)
    for pattern, do in (
        (
            r"(?:set|turn|change|dim|brighten|put|lower|raise|open|close|make)(?: (?:up|down))?"
            r"(?P<what>(?: .+?)?)(?: (?:up|down))? (?:to|at) (?P<level>\d{1,3})"
            r"(?: (?:percent|degrees))?(?: brightness)?",
            Do.SET,
        ),
        (
            rf"(?:set|turn|change|make)(?P<what>(?: .+?)??)(?: to)? (?P<color>{_COLOR})",
            Do.COLOR,
        ),
        (rf"{_TURN} on(?P<what> .+)|{_TURN}(?P<what2> .+) on", Do.ON),
        (rf"{_TURN} off(?P<what> .+)|{_TURN}(?P<what2> .+) off", Do.OFF),
        (
            rf"(?:dim|lower|{_TURN} down)(?P<what>(?: .+)?)|{_TURN}(?P<what2> .+) down"
            r"|make(?P<what3> .+) (?:dimmer|darker|lower|slower|cooler|colder)",
            Do.DOWN,
        ),
        (
            rf"(?:brighten|raise|{_TURN} up)(?P<what>(?: .+)?)|{_TURN}(?P<what2> .+) up"
            r"|make(?P<what3> .+) (?:brighter|lighter|higher|faster|warmer)",
            Do.UP,
        ),
        (r"open(?P<what> .+?)(?: up)?", Do.OPEN),
        (r"(?:close|shut)(?P<what> .+)", Do.CLOSE),
        (r"stop(?P<what> .+)", Do.STOP),
        (r"(?P<what>.+) on", Do.ON),
        (r"(?P<what>.+) off", Do.OFF),
    )
)
# What protects the home, whatever is asked of it: BehavesWell doesn't operate it yet.
_PROTECTS = re.compile(
    r"^(?:lock|unlock|unlatch|arm|disarm)\b"
    r"|^(?:open|close|shut|turn|switch|raise|lower|stop)\b.*\b(?:doors?|gates?|garage|locks?|alarm)\b"
)
# Said of a room alone, these mean its lights: "dim the den".
_OF_LIGHT = re.compile(r"(?:dim|brighten)\b")
_ALL = re.compile(r"^(?:all|every|both)(?: of)?\s+(?:the |my |our )?")
_HALF = (
    (re.compile(r"\b(?:to )?half ?way(?: open)?$|\bto half(?: brightness)?$"), "to 50"),
    (re.compile(r"\bto (?:full|maximum|max)(?: brightness)?$"), "to 100"),
)


def _without_room(said: str, rooms: Mapping[str, str]) -> tuple[str | None, str]:
    """The Room named, and the sentence without it: "the den lights", or "the lights in the den"."""
    for name in sorted(rooms, key=len, reverse=True):
        found = re.search(
            rf"\s(?:(?:in|at|of|for)\s)?(?:the\s)?{re.escape(name)}(?:'s)?(?=\s|$)", f" {said}"
        )
        if found is not None:
            whole = f" {said}"
            rest = f"{whole[: found.start()]} {whole[found.end() :]}"
            return rooms[name], " ".join(rest.split())
    return None, re.sub(r"\s(?:in )?(?:here|this room)(?=\s|$)", "", said)


def _names(what: str) -> tuple[bool, tuple[str, ...]]:
    """Each thing in "the lights and the lamps", and whether all of a kind was meant."""
    said = what.strip()
    everything = _ALL.match(said) is not None
    said = _ALL.sub("", said)
    parts = [re.sub(r"^(?:the|my|our)\s+", "", p.strip()) for p in re.split(r"\band\b", said)]
    return everything, tuple("" if p in {"the", "my", "our"} else p for p in parts)


def protects(text: str) -> bool:
    """Whether this asks for a door, a lock or the alarm."""
    return _PROTECTS.search(plain(text)) is not None


def read_control(text: str, rooms: Mapping[str, str]) -> ControlAsked | None:
    """What was asked of devices, or None. ``rooms`` gives a Room's key for each plain name."""
    room, said = _without_room(plain(text.replace("%", " percent")), rooms)
    said = re.sub(r"\s(?:please|now|right now|for me)$", "", said)
    for pattern, means in _HALF:
        said = pattern.sub(means, said)
    for pattern, do in _SAID:
        if (found := pattern.fullmatch(said)) is None:
            continue
        held = found.groupdict()
        what = next((held[k] for k in ("what", "what2", "what3") if held.get(k)), "")
        everything, names = _names(what)
        if not what.strip():
            if room is None or (do is not Do.COLOR and _OF_LIGHT.match(said) is None):
                return None
            names = ()
        elif not all(names):
            return None
        level = int(held["level"]) if held.get("level") else None
        return ControlAsked(do, names, room, everything, level, held.get("color"))
    return None


__all__ = ["COLORS", "ControlAsked", "Do", "protects", "read_control"]
