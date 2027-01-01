"""Personas, Minor instructions and the agents recorded for them (WP-83; DL-240, DL-243).

Each Person's Concierge configuration and the Guest profile's are household configuration in
``htbw.household``:

.. code-block:: text

    {"concierge": {
        "people": {"<person_id>": {"persona": str | null, "minor_instructions": str | null,
                   "voice": {"engine", "language", "voice"} | null,
                   "web_search": bool,        (left out: on for an adult, off for a Minor)
                   "by_name": true,           (left out: never called by name)
                   "preferred_name": str,     (left out: the first word of the Person's name)
                   "playlist": {"uri", "name"}, (left out: no playlist of their own, DL-301)
                   "music_talk": {"say", "music", "room", "first": bool}, (left out: DL-302)
                   "follow_after": {"high", "moderate", "low": int}, (left out: DL-316)
                   "share_taste": true,       (left out: kept from the AI source, DL-318)
                   "changed": {"at", "actor"}}},
        "guest": {the same; "minor_instructions" is always null, no names; its playlist is the
                  house playlist (DL-303)} | absent,
        "agents": {"person:<person_id>" | "guest": {
            "provider": "<config entry id>", "agent": "<subentry id>",
            "digest": "<what BehavesWell last wrote there>",
            "instructions": "<digest of the instructions it carries>",
            "changed": {"at", "actor"}}}}}

- Text that was never edited is stored as null and read as the Owner-approved suggestion, so
  *Restore Suggested Default* is simply clearing it.
- The AI provider's instructions field is a Home Assistant template, so text holding template
  code is refused: a Persona is only ever words (DL-243 clause 6).
- A Persona guides how the AI talks. It never grants anything and never overrides Operational
  Trust.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from typing import Any

from .preferred_voice import well_formed

SECTION_CONCIERGE = "concierge"
KEY_GUEST = "guest"
PERSON_KEY_PREFIX = "person:"

# Owner-approved text: DL-240 clause 18 (a) and DL-243 clause 8.
DEFAULT_PERSONA = (
    "Be conversational and friendly. Keep everyday answers brief, but explain technical "
    "subjects in greater detail. Base your responses on verifiable facts, distinguish facts "
    "from assumptions, and be honest when you don't know something. Ask follow-up questions "
    "when you need more information. Help me understand my options rather than making "
    "decisions for me."
)
DEFAULT_GUEST_PERSONA = (
    "Be friendly, polite and brief. Answer general questions using verifiable facts, and say "
    "so when you don't know something. Don't assume who is speaking, and don't share "
    "information about the people who live here or their schedules, messages or habits."
)
DEFAULT_MINOR_INSTRUCTIONS = (
    "Use clear, age-appropriate language. Be patient and encouraging. Help with learning by "
    "explaining the steps rather than just giving the answer. Avoid mature topics, and "
    "suggest asking a parent or caretaker about anything sensitive, medical or unsafe."
)

MAX_TEXT = 4000
_TEMPLATE_MARKS = ("{{", "{%", "{#")
_TEXT_FIELDS = ("persona", "minor_instructions")
_WEB, _BY_NAME, _NAME = "web_search", "by_name", "preferred_name"
_PLAYLIST = "playlist"
_TALK = "music_talk"
_FOLLOW = "follow_after"
_SHARE = "share_taste"
# Seconds in another Room before music that follows them comes along (DL-313).
FOLLOW_CHOICES = (10, 20, 30, 45, 60, 120, 180, 300)
# What was chosen by the number of devices reads as the level they reached (DL-316).
_BY_DEVICES = {"several": "high", "one": "moderate"}
# Only a name, never a sentence: it is put in what the AI is told.
_A_NAME = re.compile(r"[^\W\d_][^\W_]*(?:[ .'\u2019-]{1,2}[^\W_]+)*\.?")
NAME_MAX = 40

ERR_INVALID = "invalid_concierge"
ERR_TEMPLATE = "persona_template"
ERR_VOICE = "voice_not_offered"
ERR_NAME = "preferred_name_invalid"


class ConciergeError(Exception):
    """A Concierge change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class MusicTalk:
    """What is said aloud when this Person, or anybody as Guest, asks for music (DL-302, DL-303)."""

    say: bool = True
    music: bool = True
    room: bool = True
    first: bool = False  # Said before the music starts, not over it.


@dataclass(frozen=True, slots=True)
class FollowAfter:
    """Seconds in another Room before this Person's music follows, by how sure it is (DL-316).

    The level is the one their page says for where they probably are. All start with engineering
    values, from how real devices changed Rooms (DL-312).
    """

    high: int = 10
    moderate: int = 45
    low: int = 120


@dataclass(frozen=True, slots=True)
class ConciergeProfile:
    """One Person's or Guest's texts; None where the suggestion is used."""

    persona: str | None = None
    minor_instructions: str | None = None
    voice: Mapping[str, str] | None = None
    web_search: bool | None = None
    by_name: bool = False
    preferred_name: str | None = None
    playlist: Mapping[str, str] | None = None
    talk: MusicTalk = MusicTalk()
    follow: FollowAfter = FollowAfter()
    share_taste: bool = False

    def may_search(self, key: str, *, minor: bool) -> bool:
        """Whether this Person's, or Guest's, Concierge may search where the Home allows it."""
        if self.web_search is None:
            return key != KEY_GUEST and not minor
        return self.web_search


@dataclass(frozen=True, slots=True)
class AgentRecord:
    """The conversation agent BehavesWell created for one Person or Guest."""

    provider: str
    agent: str
    digest: str
    instructions: str


NO_PROFILE = ConciergeProfile()


def person_key(person_id: str) -> str:
    """The key a Person's agent is recorded under."""
    return f"{PERSON_KEY_PREFIX}{person_id}"


def person_of(key: str) -> str | None:
    """The Person an agent key names; None for Guest."""
    return None if key == KEY_GUEST else key.removeprefix(PERSON_KEY_PREFIX)


def digest(value: Any) -> str:
    """A stable fingerprint of a JSON-like value."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def _strings(raw: Any, fields: set[str]) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == fields
        and all(isinstance(v, str) and v for v in raw.values())
    )


def _text_problem(text: str) -> str | None:
    if not text.strip() or len(text) > MAX_TEXT:
        return ERR_INVALID
    return ERR_TEMPLATE if any(mark in text for mark in _TEMPLATE_MARKS) else None


def _is_name(value: Any) -> bool:
    return isinstance(value, str) and len(value) <= NAME_MAX and bool(_A_NAME.fullmatch(value))


def _is_talk(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {f.name for f in fields(MusicTalk)}
        and all(isinstance(v, bool) for v in value.values())
    )


def _is_follow(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) in ({f.name for f in fields(FollowAfter)}, set(_BY_DEVICES))
        and all(type(v) is int and v in FOLLOW_CHOICES for v in value.values())
    )


def _profile(raw: Any) -> ConciergeProfile:
    if not isinstance(raw, dict) or set(raw) - {
        *(_WEB, _BY_NAME, _NAME, _PLAYLIST, _TALK, _FOLLOW, _SHARE)
    } != {
        *_TEXT_FIELDS,
        "voice",
        "changed",
    }:
        raise ValueError("Malformed Concierge profile")
    if not _strings(raw["changed"], {"at", "actor"}):
        raise ValueError("Malformed Concierge evidence")
    for field in _TEXT_FIELDS:
        text = raw[field]
        if text is not None and (not isinstance(text, str) or _text_problem(text)):
            raise ValueError("Malformed Concierge text")
    if raw["voice"] is not None and not well_formed(raw["voice"]):
        raise ValueError("Malformed Concierge voice")
    if (
        not isinstance(raw.get(_WEB, False), bool)
        or not isinstance(raw.get(_BY_NAME, False), bool)
        or not isinstance(raw.get(_SHARE, False), bool)
        or (_NAME in raw and not _is_name(raw[_NAME]))
        or (_PLAYLIST in raw and not _strings(raw[_PLAYLIST], {"uri", "name"}))
        or (_TALK in raw and not _is_talk(raw[_TALK]))
        or (_FOLLOW in raw and not _is_follow(raw[_FOLLOW]))
    ):
        raise ValueError("Malformed Concierge choice")
    return ConciergeProfile(
        raw["persona"],
        raw["minor_instructions"],
        raw["voice"],
        raw.get(_WEB),
        raw.get(_BY_NAME, False),
        raw.get(_NAME),
        raw.get(_PLAYLIST),
        MusicTalk(**raw.get(_TALK, {})),
        FollowAfter(**{_BY_DEVICES.get(k, k): v for k, v in raw.get(_FOLLOW, {}).items()}),
        raw.get(_SHARE, False),
    )


def _section(content: Mapping[str, Any]) -> Mapping[str, Any]:
    raw = content.get(SECTION_CONCIERGE, {})
    if not isinstance(raw, dict) or not set(raw) <= {"people", "guest", "agents"}:
        raise ValueError("Malformed Concierge section")
    return raw


def profiles(content: Mapping[str, Any]) -> dict[str, ConciergeProfile]:
    """Every stored profile by agent key; raises ``ValueError`` if malformed (fail closed)."""
    section = _section(content)
    people = section.get("people", {})
    if not isinstance(people, dict) or not all(isinstance(p, str) and p for p in people):
        raise ValueError("Malformed Concierge people")
    result = {person_key(person_id): _profile(raw) for person_id, raw in people.items()}
    if "guest" in section:
        result[KEY_GUEST] = guest = _profile(section["guest"])
        if (
            guest.by_name
            or guest.preferred_name
            or guest.share_taste
            or guest.follow != FollowAfter()
        ):
            raise ValueError("Malformed Guest profile")
    return result


def agents(content: Mapping[str, Any]) -> dict[str, AgentRecord]:
    """Every agent BehavesWell created, by key; raises ``ValueError`` if malformed."""
    raw = _section(content).get("agents", {})
    if not isinstance(raw, dict):
        raise ValueError("Malformed Concierge agents")
    result: dict[str, AgentRecord] = {}
    for key, record in raw.items():
        if key != KEY_GUEST and not (
            isinstance(key, str) and key.startswith(PERSON_KEY_PREFIX) and person_of(key)
        ):
            raise ValueError("Malformed Concierge agent key")
        fields = {"provider", "agent", "digest", "instructions"}
        if (
            not isinstance(record, dict)
            or set(record) != {*fields, "changed"}
            or not _strings({f: record[f] for f in fields}, fields)
            or not _strings(record["changed"], {"at", "actor"})
        ):
            raise ValueError("Malformed Concierge agent")
        result[key] = AgentRecord(**{f: record[f] for f in fields})
    return result


def validate_content(content: Mapping[str, Any]) -> None:
    """Check the whole section (fail closed)."""
    profiles(content)
    agents(content)


def default_persona(key: str) -> str:
    """The suggested Persona: a Person's, or Guest's."""
    return DEFAULT_GUEST_PERSONA if key == KEY_GUEST else DEFAULT_PERSONA


def instructions(key: str, profile: ConciergeProfile, *, minor: bool) -> str:
    """What the agent is told: the Persona, then a Minor's instructions (DL-243 clause 5)."""
    persona = profile.persona or default_persona(key)
    if not minor:
        return persona
    return f"{persona}\n\n{profile.minor_instructions or DEFAULT_MINOR_INSTRUCTIONS}"


def apply_profile(
    content: dict[str, Any], *, key: str, changes: Mapping[str, Any], actor: str, at: str
) -> None:
    """Set or restore what is named; the suggestion's own words are stored as null.

    A None web search or preferred name goes back to what it is when never chosen.

    Raises ``ConciergeError``; ``ValueError`` if what is stored is malformed.
    """
    if not changes or not set(changes) <= {
        *_TEXT_FIELDS,
        "voice",
        _WEB,
        _BY_NAME,
        _NAME,
        _PLAYLIST,
        _TALK,
        _FOLLOW,
        _SHARE,
    }:
        raise ConciergeError(ERR_INVALID)
    personal = {"minor_instructions", _BY_NAME, _NAME, _FOLLOW, _SHARE}
    if key == KEY_GUEST and set(changes) & personal:
        raise ConciergeError(ERR_INVALID)
    held = profiles(content).get(key, NO_PROFILE)
    updated: dict[str, Any] = {
        "persona": held.persona,
        "minor_instructions": held.minor_instructions,
        "voice": held.voice,
    }
    chosen: dict[str, Any] = {
        _WEB: held.web_search,
        _BY_NAME: held.by_name or None,
        _SHARE: held.share_taste or None,
        _NAME: held.preferred_name,
        _PLAYLIST: held.playlist,
        _TALK: asdict(held.talk) if held.talk != MusicTalk() else None,
        _FOLLOW: asdict(held.follow) if held.follow != FollowAfter() else None,
    }
    suggested = {
        "persona": default_persona(key),
        "minor_instructions": DEFAULT_MINOR_INSTRUCTIONS,
    }
    for field, value in changes.items():
        if field in (_WEB, _BY_NAME, _SHARE):
            if value is not None and not isinstance(value, bool):
                raise ConciergeError(ERR_INVALID)
            chosen[field] = value if field == _WEB else value or None
            continue
        if field == _NAME:
            name = " ".join(value.split()) if isinstance(value, str) else None
            if name and not _is_name(name):
                raise ConciergeError(ERR_NAME)
            chosen[field] = name or None
            continue
        if field == _PLAYLIST:
            if value is not None and not _strings(value, {"uri", "name"}):
                raise ConciergeError(ERR_INVALID)
            chosen[field] = value
            continue
        if field == _TALK:
            if not _is_talk(value):
                raise ConciergeError(ERR_INVALID)
            chosen[field] = value if value != asdict(MusicTalk()) else None
            continue
        if field == _FOLLOW:
            if not _is_follow(value):
                raise ConciergeError(ERR_INVALID)
            chosen[field] = value if value != asdict(FollowAfter()) else None
            continue
        if field == "voice":
            if value is not None and not well_formed(value):
                raise ConciergeError(ERR_INVALID)
            updated[field] = value
            continue
        text = value.strip() if value is not None else None
        if text is not None and (problem := _text_problem(text)) is not None:
            raise ConciergeError(problem)
        updated[field] = None if text == suggested[field] else text
    stored = {
        **updated,
        **{field: value for field, value in chosen.items() if value is not None},
        "changed": {"at": at, "actor": actor},
    }
    section = content.setdefault(SECTION_CONCIERGE, {})
    person_id = person_of(key)
    if person_id is None:
        section["guest"] = stored
    else:
        section.setdefault("people", {})[person_id] = stored


def clear_profile(content: dict[str, Any], person_id: str) -> None:
    """Drop a Person's Persona, Minor instructions and voice (DL-228)."""
    profiles(content)
    content.get(SECTION_CONCIERGE, {}).get("people", {}).pop(person_id, None)


def apply_agent(
    content: dict[str, Any], *, key: str, record: AgentRecord | None, actor: str, at: str
) -> None:
    """Record the agent created or changed for ``key``, or that it has none any more."""
    recorded = content.setdefault(SECTION_CONCIERGE, {}).setdefault("agents", {})
    if record is None:
        recorded.pop(key, None)
        return
    recorded[key] = {
        "provider": record.provider,
        "agent": record.agent,
        "digest": record.digest,
        "instructions": record.instructions,
        "changed": {"at": at, "actor": actor},
    }
