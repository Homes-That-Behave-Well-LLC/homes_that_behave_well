"""Reads what is asked of a calendar, mail, news, weather or list (WP-60; DL-288).

As ``assist_words``: the names are the household's, the words around them are few and fixed, and
a sentence is understood only when nothing in it is left over. Pure functions over text.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from .assist_words import plain, stems

CALENDAR, MAIL, NEWS, WEATHER, TODO = "calendar", "mail", "news", "weather", "todo"
SERVICES = (CALENDAR, MAIL, NEWS, WEATHER, TODO)

# What anybody calls these, whatever the household named its own.
_GENERIC = {
    stems(words): capability
    for capability, names in {
        CALENDAR: ("calendar", "schedule", "agenda", "appointment", "meeting", "event"),
        MAIL: ("email", "e mail", "mail", "inbox"),
        NEWS: ("news", "headline", "news headline"),
        WEATHER: ("weather", "forecast", "weather forecast", "outside", "rain", "snow", "umbrella"),
        TODO: ("list", "to do", "to do list", "todo", "todo list", "task", "task list"),
    }.items()
    for words in names
}
_OURS = frozenset({"our", "home", "house", "family", "household"})
_AROUND = _OURS | {
    *("what", "how", "is", "are", "do", "does", "i", "we", "have", "has", "got", "any", "there"),
    *("anything", "on", "in", "for", "the", "a", "an", "my", "me", "of", "at", "to", "it"),
    *("show", "tell", "read", "give", "check", "about", "please", "now", "right", "current"),
    *("many", "going", "happening", "look", "like", "today"),
}
_ALSO = {
    CALENDAR: frozenset({"when", "scheduled", "planned", "up", "coming", "next", "upcoming"}),
    MAIL: frozenset({"new", "unread", "message", "messages"}),
    NEWS: frozenset({"latest", "new", "today's"}),
    WEATHER: frozenset(
        {"will", "be", "need", "hot", "cold", "warm", "cool", "temperature", "humid", "humidity"}
        | {"high", "low", "windy", "rainy", "sunny", "should", "expect"}
    ),
    TODO: frozenset({"left", "still"}),
}
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_PART = r"(?: (?:morning|afternoon|evening|night))?"


@dataclass(frozen=True, slots=True)
class When:
    """Which days: the first one, how many, and how to say it."""

    first: date
    days: int
    said: str


class Ask(StrEnum):
    """What is wanted of it."""

    VIEW = "view"
    COUNT = "count"
    NEXT = "next"


@dataclass(frozen=True, slots=True)
class ServiceAsked:
    """A request about services: those with this name, or every one of a kind."""

    capability: str
    name: tuple[str, ...] | None = None
    mine: bool = False
    ours: bool = False
    ask: Ask = Ask.VIEW
    when: When | None = None
    unread: bool = False
    add: tuple[str, ...] = ()
    done: tuple[str, ...] = ()


def _when(said: str, today: date) -> tuple[When | None, str]:
    """The days named in the words, and the words without them."""
    weekday = today.weekday()

    def _day(ahead: int, name: str) -> When:
        return When(today + timedelta(days=ahead), 1, name)

    saturday = max(5 - weekday, 0)
    choices: list[tuple[str, When]] = [
        (r"next week", When(today + timedelta(days=7 - weekday), 7, "next week")),
        (
            r"(?:this |the )?weekend",
            When(today + timedelta(days=saturday), 1 if weekday == 6 else 2, "this weekend"),
        ),
        (
            r"(?:this |the )?week|(?:the )?next (?:7|seven|few) days",
            When(today, 7, "in the next 7 days"),
        ),
        (rf"tomorrow(?:'s)?{_PART}", _day(1, "tomorrow")),
        (r"today(?:'s)?|tonight(?:'s)?|this (?:morning|afternoon|evening)", _day(0, "today")),
        *(
            (
                rf"(?<!next )(?:this )?{name}(?:'s)?{_PART}",
                _day((index - weekday) % 7, f"on {name.capitalize()}"),
            )
            for index, name in enumerate(_DAYS)
        ),
    ]
    for pattern, when in choices:
        if (found := re.search(rf"(?<!\S){pattern}(?!\S)", said)) is not None:
            return when, " ".join(f"{said[: found.start()]} {said[found.end() :]}".split())
    return None, said


def _longest(words: list[str], names: Iterable[tuple[str, ...]]) -> tuple[int, int] | None:
    """Where the longest of these names stands in the words; None when none does."""
    said = [stems(w)[0] for w in words]
    best: tuple[int, int] | None = None
    for name in names:
        for start in range(len(said) - len(name) + 1):
            if tuple(said[start : start + len(name)]) == name and (
                best is None or len(name) > best[1] - best[0]
            ):
                best = (start, start + len(name))
    return best


def _named(
    phrase: str, names: Mapping[tuple[str, ...], str]
) -> tuple[str, tuple[str, ...] | None, bool, bool] | None:
    """A whole phrase as one list's name, or as "my list"."""
    words = plain(phrase).split()
    found = stems(" ".join(words))
    if names.get(found) == TODO:
        return TODO, found, False, False
    mine, ours = "my" in words, bool(_OURS & set(words))
    rest = stems(" ".join(w for w in words if w not in _OURS | {"my", "the"}))
    if names.get(rest) == TODO:
        return TODO, rest, mine, ours
    return (TODO, None, mine, ours) if _GENERIC.get(rest) == TODO else None


def _items(text: str) -> tuple[str, ...]:
    """The things named. Only commas part them: "macaroni and cheese" is one thing."""
    parts = re.split(r"\s*,\s*(?:and\s+)?", text) if "," in text else [text]
    return tuple(" ".join(p.split()) for p in parts if p.strip())


def _list_change(text: str, names: Mapping[tuple[str, ...], str]) -> ServiceAsked | None:
    """ "Add milk to the shopping list" and "Check milk off the shopping list"."""
    said = re.sub(r"[\s.!?]+$", "", text.replace("\u2019", "'").strip())
    said = re.sub(
        r"^(?:(?:please|hey|ok|okay|can you|could you|would you)[\s,]+)+", "", said, flags=re.I
    )
    said = re.sub(r"\s+(?:please|for me)$", "", said, flags=re.I)
    verb, _, rest = said.partition(" ")
    verb = verb.casefold()
    if verb in ("add", "put"):
        between = r"\s(?:to|on|onto)\s"
    elif verb in ("check", "cross", "tick", "take", "remove", "mark", "delete"):
        between = r"\s(?:off of|off|from|on)\s"
    else:
        return None
    for found in reversed(list(re.finditer(between, rest, flags=re.I))):
        if (named := _named(rest[found.end() :], names)) is None:
            continue
        what, word = rest[: found.start()], found.group().strip().casefold()
        if verb in ("add", "put"):
            return _change(named, add=_items(what))
        if re.match(r"off\s", what, flags=re.I):
            what = what[4:]
        elif verb == "mark":
            what = re.sub(r"\s+(?:as\s+)?(?:done|completed?|bought)$", "", what, flags=re.I)
        elif word == "on":
            return None
        return _change(named, done=_items(what))
    return None


def _change(
    named: tuple[str, tuple[str, ...] | None, bool, bool],
    *,
    add: tuple[str, ...] = (),
    done: tuple[str, ...] = (),
) -> ServiceAsked | None:
    capability, name, mine, ours = named
    if not (add or done):
        return None
    return ServiceAsked(capability, name, mine, ours, add=add, done=done)


def read_service(
    text: str,
    names: Mapping[tuple[str, ...], str],
    rooms: Collection[str],
    today: date,
) -> ServiceAsked | None:
    """What was asked of a service, or None.

    ``names`` gives the capability of each household name, by its ``stems``; ``rooms`` holds
    every Room's plain name, because "outside" may be one.
    """
    if (change := _list_change(text, names)) is not None:
        return change
    said = plain(text)
    when, said = _when(said, today)
    words = said.split()
    own = _longest(words, names)
    generic = _longest(words, _GENERIC)
    if own is None and generic is None:
        return None
    named = own is not None and (generic is None or own[1] - own[0] >= generic[1] - generic[0])
    start, end = own if named and own is not None else generic or (0, 0)
    name = stems(" ".join(words[start:end]))
    capability = names[name] if named else _GENERIC[name]
    if not named and any(f" {room} " in f" {plain(text)} " for room in rooms):
        return None
    left = words[:start] + words[end:]
    # "Do I have any meetings on my calendar", "will it rain or snow": the same kind again.
    left = [w for w in left if _GENERIC.get(stems(w)) != capability and w != "or"]
    if not set(left) <= _AROUND | _ALSO[capability]:
        return None
    following = capability == CALENDAR and "next" in left
    many = "how many" in " ".join(left)
    return ServiceAsked(
        capability,
        name if named else None,
        mine="my" in left,
        ours=bool(_OURS & set(left)),
        ask=Ask.NEXT if following else Ask.COUNT if many else Ask.VIEW,
        when=when,
        unread="unread" in left or "new" in left,
    )
