"""Reads the requests BehavesWell answers itself, in the home's own words (WP-60; DL-287).

The names come from the household: its Rooms, its Room Postures and what it calls things. The
words around them are few and fixed. A sentence is understood only when nothing in it is left
over, so BehavesWell never acts on half of what somebody said; anything else goes to the
home's AI source or the assistant the household chose.

Pure functions over text. English for now; the AI source understands the others.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from enum import StrEnum

_POLITE = re.compile(r"^(?:please|hey|ok|okay|can you|could you|would you)\s+")
_FIND = re.compile(
    r"^(?:where (?:is|are|did i (?:leave|put|lose))|find|locate|have you seen|do you know where)"
    r"\s+(?P<what>.+?)(?:\s+(?:is|are|right now|now|please|at))*$"
)
_WHO = re.compile(
    r"^(?:(?:do you know |tell me )?who (?:am i|i am)|what is my name|do you know (?:me|my name)"
    r"|who is (?:asking|speaking|talking)|who do you think i am)(?: right now| now| please)*$"
)
_CHANGE = frozenset({"set", "change", "switch", "put", "make", "turn", "start"})
_AROUND = frozenset(
    {"the", "room", "posture", "to", "in", "into", "on", "for", "mode", "this", "a", "now", "here"}
)
_ASK = frozenset({"what", "which", "how", "is", "are", "tell", "show", "give"})
_VALUE = _ASK | {
    *("the", "me", "current", "value", "values", "of", "in", "for", "now", "right", "this"),
    *("room", "here", "it", "about", "status", "happening", "going", "on", "doing", "state"),
    *("reading", "at", "there", "please"),
}
# "How many shades do we have in the Den?" "Are on" is kept: it asks for only some of them.
_COUNT = (_VALUE - {"on"}) | {"many", "do", "does", "have", "has", "we", "i", "you", "got"}
_POSTURE = _ASK | {
    "the",
    "current",
    "posture",
    "mode",
    "room",
    "in",
    "of",
    "this",
    "for",
    "me",
    "now",
}
_MEANS = {
    **dict.fromkeys(("warm", "hot", "cold", "cool"), "temperature"),
    "humid": "humidity",
}


# English words the endings below don't cover.
_IRREGULAR = {
    **{f"{w}ves": f"{w}f" for w in ("shel", "lea", "hal", "loa", "cal", "sel")},
    **{"knives": "knife", "wives": "wife", "lives": "life"},
    **{"children": "child", "people": "person", "feet": "foot", "teeth": "tooth", "mice": "mouse"},
    **{"movies": "movie", "cookies": "cookie", "buses": "bus", "gases": "gas"},
}


class Kind(StrEnum):
    """What was asked."""

    FIND = "find"
    VALUES = "values"
    POSTURE = "posture"
    CHANGE_POSTURE = "change_posture"
    WHO = "who"


@dataclass(frozen=True, slots=True)
class Asked:
    """A request in the household's own names. ``room`` is None when none was named."""

    kind: Kind
    what: str = ""
    room: str | None = None
    posture: str | None = None
    count: bool = False


def plain(text: str) -> str:
    """Lower case, without punctuation, with the short forms written out."""
    said = text.casefold().replace("\u2019", "'")
    said = re.sub(r"\b(what|where|how|who)(?:'s|s)\b", r"\1 is", said)
    said = " ".join(re.sub(r"[^\w'\s]", " ", said).split())
    while (shorter := _POLITE.sub("", said)) != said:
        said = shorter
    return said


def _one(word: str) -> str:
    """A word as it is for one of them: "shades" is "shade", "batteries" is "battery"."""
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    for end, one in (("ies", "y"), ("ches", "ch"), ("shes", "sh"), ("xes", "x"), ("sses", "ss")):
        if word.endswith(end) and len(word) > len(end) + 1:
            return word.removesuffix(end) + one
    return word[:-1] if len(word) > 3 and word.endswith("s") and word[-2] != "s" else word


def stems(text: str) -> tuple[str, ...]:
    """The words of a name in their order, each as it is for one of them."""
    return tuple(_one(w) for w in plain(text).split())


def words_of(text: str) -> frozenset[str]:
    """The words of a name, for one or for several of them alike."""
    return frozenset(stems(text))


def possessive(person: str, thing: str) -> str:
    """``Sam's watch``."""
    return f"{person}'s {thing}"


def the(name: str) -> str:
    """A Room's name in a sentence: "the Den", but "Tom's Office"."""
    said = name.replace("\u2019", "'").casefold()
    return name if "'s " in said or said.startswith("the ") else f"the {name}"


def sentence(text: str) -> str:
    """The text with its first letter in upper case."""
    return text[:1].upper() + text[1:]


def short_names(name: str, person: str | None = None) -> frozenset[str]:
    """A thing's name, and without its owner: "Sam's Watch" and "My Watch" are also "Watch"."""
    name = name.replace("\u2019", "'")
    names = {name}
    if person:
        for owner in (person, person.split()[0]):
            if name.casefold().startswith(start := possessive(owner, "").casefold()):
                names.add(name[len(start) :])
    names |= {re.sub(r"^(?:my|the)\s+", "", n, flags=re.IGNORECASE) for n in names}
    return frozenset(n for n in names if n)


def _take(said: str, names: Collection[str]) -> tuple[str | None, str]:
    """The longest of these names in the sentence, and the sentence without it."""
    for name in sorted(names, key=len, reverse=True):
        found = re.search(rf"(?<!\w){re.escape(name)}(?:'s)?(?!\w)", said)
        if found is not None:
            return name, " ".join(f"{said[: found.start()]} {said[found.end() :]}".split())
    return None, said


def read(text: str, rooms: Mapping[str, str], postures: Mapping[str, str]) -> Asked | None:
    """What was asked, or None. The maps give a Place or posture for each plain name."""
    said = plain(text)
    if _WHO.match(said) is not None:
        return Asked(Kind.WHO)
    if (found := _FIND.match(said)) is not None:
        return Asked(Kind.FIND, found["what"])
    name, rest = _take(said, rooms)
    room = rooms[name] if name is not None else None
    first = rest.split()[0] if rest else ""
    if first in _CHANGE:
        chosen, left = _take(rest, postures)
        if chosen is not None and set(left.split()) <= _CHANGE | _AROUND:
            return Asked(Kind.CHANGE_POSTURE, room=room, posture=postures[chosen])
        return None
    words = rest.split()
    if first not in _ASK:
        return None
    if {"posture", "mode"} & set(words) and set(words) <= _POSTURE:
        return Asked(Kind.POSTURE, room=room)
    if words[:2] == ["how", "many"]:
        what = " ".join(w for w in words if w not in _COUNT)
        return Asked(Kind.VALUES, what, room=room, count=True) if what else None
    what = " ".join(_MEANS.get(w, w) for w in words if w not in _VALUE)
    if not what and room is None and not {"room", "here"} & set(words):
        return None
    return Asked(Kind.VALUES, what, room=room)
