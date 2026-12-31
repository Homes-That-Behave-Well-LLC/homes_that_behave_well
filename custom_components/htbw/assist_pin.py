"""A PIN that says who is at a shared screen (WP-60, WP-21; DL-285, DL-287).

A wall tablet is signed in to Home Assistant as itself, so BehavesWell doesn't know who is
using it. A Person's PIN tells it, and then counts as being signed in as them, for that one
Assist conversation only.

- **The PIN alone identifies**, so no two People have the same one. Four to eight digits.
- **Who sets it:** the Person, or the caretaker who looks after them. An administrator can
  remove one, and can never see it: only its hash is kept.
- **Guessing:** after five wrong PINs on one account, a minute's wait.
- **A conversation** ends when the Assist window closes or after Home Assistant's own five
  minutes without a request. Changing or removing a PIN ends it too.

Conversations and wrong tries are held in memory only.
"""

from __future__ import annotations

from asyncio import Lock
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import bcrypt
from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .assist_records import assist_records, set_name, set_pin
from .const import STORE_TRUST
from .models import HTBWConfigEntry
from .person_access import ACCESS_SELF, is_administrator, page_access
from .person_lifecycle import acts_as_caretaker, page_looked_after, person_exists, trust_content
from .person_setup import PersonSetupError
from .vocabulary import NAME_MAX_LENGTH, normalize_name

PIN_MIN = 4
PIN_MAX = 8
TRIES = 5
WAIT = timedelta(minutes=1)
# Home Assistant's own time for a conversation nobody continues (helpers/chat_session.py).
IDLE = timedelta(minutes=5)

ERR_NOT_AUTHORIZED = "pin_not_authorized"
ERR_LENGTH = "pin_length"
ERR_EASY = "pin_easy"
ERR_TAKEN = "pin_taken"
ERR_UNAVAILABLE = "pin_unavailable"
ERR_NOT_SAVED = "not_saved"
ERR_NAME_LONG = "name_too_long"
ERR_NAME_TAKEN = "tracker_name_taken"


def pin_problem(pin: str) -> str | None:
    """Why this can't be a PIN; None if it can."""
    if not (pin.isascii() and pin.isdigit() and PIN_MIN <= len(pin) <= PIN_MAX):
        return ERR_LENGTH
    steps = {(int(b) - int(a)) % 10 for a, b in zip(pin, pin[1:], strict=False)}
    if steps in ({0}, {1}, {9}) or pin == pin[:2] * (len(pin) // 2):
        return ERR_EASY
    return None


def _hash(pin: str) -> str:
    return bcrypt.hashpw(pin.encode(), bcrypt.gensalt(rounds=12)).decode()


def _whose(pin: str, held: Mapping[str, str]) -> str | None:
    """The Person whose PIN this is. Every one is checked, so the time taken tells nothing."""
    found = [p for p, h in held.items() if bcrypt.checkpw(pin.encode(), h.encode())]
    return found[0] if len(found) == 1 else None


@dataclass
class _Conversation:
    person_id: str
    pin: str
    until: datetime


@dataclass
class PinDesk:
    """Who has said who they are, in which conversation, and how many wrong PINs there were."""

    lock: Lock = field(default_factory=Lock)
    known: dict[tuple[str, str], _Conversation] = field(default_factory=dict)
    waiting: dict[tuple[str, str], str] = field(default_factory=dict)
    wrong: dict[str, int] = field(default_factory=dict)
    blocked: dict[str, datetime] = field(default_factory=dict)

    def person(self, entry: HTBWConfigEntry, account: str, conversation: str) -> str | None:
        """Who is using this conversation, while their PIN is still the one they gave."""
        now = dt_util.utcnow()
        self.known = {k: c for k, c in self.known.items() if c.until > now}
        held = self.known.get((account, conversation))
        if held is None or pins(entry).get(held.person_id) != held.pin:
            self.known.pop((account, conversation), None)
            return None
        held.until = now + IDLE
        return held.person_id

    def wait(self, account: str) -> bool:
        """Whether this account must wait after too many wrong PINs."""
        until = self.blocked.get(account)
        if until is not None and until <= dt_util.utcnow():
            del self.blocked[account]
            return False
        return until is not None

    async def async_identify(
        self, hass: HomeAssistant, entry: HTBWConfigEntry, account: str, conversation: str, pin: str
    ) -> str | None:
        """The Person this PIN belongs to, now known in this conversation; None if nobody's."""
        async with self.lock:
            if self.wait(account):
                return None
            held = pins(entry)
            person_id = await hass.async_add_executor_job(_whose, pin, held)
            if person_id is None or not person_exists(hass, person_id):
                self.known.pop((account, conversation), None)
                self.wrong[account] = self.wrong.get(account, 0) + 1
                if self.wrong[account] >= TRIES:
                    del self.wrong[account]
                    self.blocked[account] = dt_util.utcnow() + WAIT
                return None
            self.wrong.pop(account, None)
            self.known[(account, conversation)] = _Conversation(
                person_id, held[person_id], dt_util.utcnow() + IDLE
            )
            return person_id


def pins(entry: HTBWConfigEntry) -> dict[str, str]:
    """Each Person's PIN hash; empty when the records can't be read, so nobody is known."""
    trust = trust_content(entry.runtime_data.stores)
    try:
        records = assist_records(trust or {})
    except ValueError:
        return {}
    return {person: r.pin for person, r in records.items() if r.pin is not None}


# --- The Person page ------------------------------------------------------------------------


def may_set(hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str) -> bool:
    """The Person themselves unless somebody looks after them; then their caretaker."""
    if page_access(hass, entry, user, person_id) == ACCESS_SELF:
        return not page_looked_after(entry, person_id)
    return acts_as_caretaker(hass, entry, user, person_id)


def pin_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """Whether the Person has a PIN and what this user may do about it; never the PIN."""
    trust = trust_content(entry.runtime_data.stores)
    try:
        held = assist_records(trust).get(person_id) if trust is not None else None
        readable = trust is not None
    except ValueError:
        held, readable = None, False
    has = held is not None and held.pin is not None
    can_set = readable and may_set(hass, entry, user, person_id)
    own = page_access(hass, entry, user, person_id) == ACCESS_SELF
    return {
        "available": readable,
        "set": has,
        "can_set": can_set,
        "can_remove": has and (can_set or own or is_administrator(user)),
    }


async def _async_save(entry: HTBWConfigEntry, change: Any) -> None:
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None:
        raise PersonSetupError(ERR_UNAVAILABLE)
    try:
        result = await stores.async_commit(STORE_TRUST, change)
    except ValueError as err:
        raise PersonSetupError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise PersonSetupError(ERR_NOT_SAVED)


async def async_save_pin(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str, pin: str | None
) -> None:
    """Set the Person's PIN, or remove it with None. Raises ``PersonSetupError``."""

    def _permitted() -> bool:
        view = pin_view(hass, entry, user, person_id)
        if not view["available"]:
            raise PersonSetupError(ERR_UNAVAILABLE)
        return bool(view["can_remove"] if pin is None else view["can_set"])

    if not _permitted():
        raise PersonSetupError(ERR_NOT_AUTHORIZED)
    if pin is not None and (problem := pin_problem(pin)) is not None:
        raise PersonSetupError(problem)
    # One at a time, so that two People can't choose the same one at the same moment.
    async with entry.runtime_data.pin_desk.lock:
        hashed = None
        if pin is not None:
            others = {p: h for p, h in pins(entry).items() if p != person_id}
            if await hass.async_add_executor_job(_whose, pin, others) is not None:
                raise PersonSetupError(ERR_TAKEN)
            hashed = await hass.async_add_executor_job(_hash, pin)
        at = dt_util.utcnow().isoformat()

        def _change(content: dict[str, Any]) -> None:
            if not _permitted():
                raise PersonSetupError(ERR_NOT_AUTHORIZED)
            assist_records(content)
            set_pin(content, person_id, hashed, actor=user.id, at=at)

        await _async_save(entry, _change)


def tracker_names(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    names: Mapping[str, str],
) -> Callable[[dict[str, Any]], None]:
    """The change to what the Person calls these trackers; empty for Home Assistant's own name."""
    # Imported here: tracker_evidence imports the modules that set up a Person.
    from .tracker_evidence import own_trackers  # noqa: PLC0415

    chosen = {entity_id: normalize_name(name) for entity_id, name in names.items()}
    if any(len(name) > NAME_MAX_LENGTH for name in chosen.values()):
        raise PersonSetupError(ERR_NAME_LONG)

    def _change(content: dict[str, Any]) -> None:
        if not may_set(hass, entry, user, person_id):
            raise PersonSetupError(ERR_NOT_AUTHORIZED)
        mine = own_trackers(hass, person_id)
        if not set(chosen) <= set(mine):
            raise PersonSetupError(ERR_UNAVAILABLE)
        held = assist_records(content).get(person_id)
        # Compared as they will be, so that two devices can exchange their names in one save.
        after = dict(held.names if held else {}) | {mine[e]: n for e, n in chosen.items()}
        given = [name.casefold() for name in after.values() if name]
        if len(given) != len(set(given)):
            raise PersonSetupError(ERR_NAME_TAKEN)
        for entity_id, name in chosen.items():
            set_name(content, person_id, mine[entity_id], name or None)

    return _change
