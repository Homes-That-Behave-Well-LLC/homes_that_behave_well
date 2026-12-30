"""Confirming who asks by voice: whether to, and how sure to be (WP-24, CAP-023, CAP-025; DL-36,
DL-39, DL-40, DL-76, DL-248, DL-257 to DL-260).

Two choices, each made in one place:

- **Confirm who is asking**, on a capability's card, to view and to control. Off, the role's
  permission is enough. On, everything of that capability asks the Operational Trust question.
- **The level**, where each thing is set up: the Home, a Room, a Person or Guest. It is how sure
  to be who is asking, as the Required Identity Band (``none``, ``low``, ``moderate``, ``high`` or
  ``very_high``; DL-39), and whether the person must also approve on their own phone or tablet
  (``+approval``).

Evidence that reaches the level is enough. When it falls short the person approves on their own
device; with ``+approval`` they always do. Somebody signed in to Home Assistant is already known, so
none of this applies to them.

The level belongs to what is protected, never to who asks. Both choices start where BehavesWell
suggests, by Action-Risk Class (DL-76), and are kept in ``htbw.trust``:

.. code-block:: text

    {"security_levels": {"capability:<capability id>" | "<resource>": {
        "owner": "capability" | "home" | "place" | "guest" | "<person id>",
        "levels": {"view": "<value>", "control": "<value>"},
        "changed": {"at", "actor"},
        "history": [{"at", "actor", "levels"}, ...]}}}

- **One choice for each operation** (DL-36): viewing and controlling are never collapsed.
- **Undeclared is confirmed.** A capability that declares no risk class is treated as one that
  tells somebody something private.
- **A device in several Rooms has one level**, wherever it is shown.
- **A Person's own stays theirs at every level.** Nobody else known may use it
  (``policy_evaluation``), and what may be said aloud follows the audience, not the level.
- **A level belongs to one owner.** One kept for somebody else is never used, and a Person's
  goes when the service stops being theirs.
- **An entry with several devices or services** is as strict as the strictest of them.
- **Only where there is a voice assistant** is either offered (``voice_available``).
- Malformed content is ``ValueError``: the reader fails closed.

A level is a requirement, not permission: roles, consent and audience are each evaluated on
their own. Nothing here evaluates an identity.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Set
from typing import Any

from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW, OPERATIONS
from .home_resources import NamedResources
from .vocabulary import (
    RISK_CONVENIENCE,
    RISK_DISCLOSURE,
    capability_definition,
)

SECTION_SECURITY_LEVELS = "security_levels"
OWNER_HOME = "home"
OWNER_PLACE = "place"
OWNER_GUEST = "guest"
OWNER_CAPABILITY = "capability"
SHARED_OWNERS = frozenset({OWNER_HOME, OWNER_PLACE, OWNER_GUEST, OWNER_CAPABILITY})
_CAPABILITY_PREFIX = "capability:"
_OWN_PREFIX = "own:"
_VOICE_CAPABILITY = "voice_assistant"

CONFIRM_ON = "on"
CONFIRM_OFF = "off"

BAND_NONE = "none"
BAND_LOW = "low"
BAND_MODERATE = "moderate"
BAND_HIGH = "high"
BAND_VERY_HIGH = "very_high"
# Weakest first.
BANDS = (BAND_NONE, BAND_LOW, BAND_MODERATE, BAND_HIGH, BAND_VERY_HIGH)
APPROVAL = "+approval"
LEVELS = frozenset({*BANDS, *(f"{band}{APPROVAL}" for band in BANDS)})

CONFIRM_NONE = "none"
CONFIRM_VERBAL = "verbal"
CONFIRM_AUTHENTICATED = "authenticated"
CONFIRM_STRONG = "strong"

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_security_level"
ERR_UNAVAILABLE = "security_levels_unavailable"
ERR_NOT_SAVED = "security_levels_not_saved"

_FIELDS = {"owner", "levels", "changed", "history"}


class SecurityLevelError(Exception):
    """A security level change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def _levels(raw: Any, allowed: Collection[str]) -> bool:
    return (
        isinstance(raw, dict)
        and bool(raw)
        and set(raw) <= set(OPERATIONS)
        and all(isinstance(level, str) and level in allowed for level in raw.values())
    )


def _allowed(resource: str) -> Collection[str]:
    return (CONFIRM_ON, CONFIRM_OFF) if keyed_capability(resource) is not None else LEVELS


def _event(raw: Any, extra: Set[str] = frozenset()) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"} | extra
        and all(isinstance(raw[k], str) and raw[k] for k in ("at", "actor"))
    )


def security_levels(content: Mapping[str, Any]) -> dict[str, tuple[str, dict[str, str]]]:
    """Every choice made, as (owner, values) by what it is for; ``ValueError`` if malformed."""
    stored = content.get(SECTION_SECURITY_LEVELS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_SECURITY_LEVELS} must be a mapping")
    result: dict[str, tuple[str, dict[str, str]]] = {}
    for resource, raw in stored.items():
        if (
            not isinstance(raw, dict)
            or set(raw) != _FIELDS
            or not isinstance(raw["owner"], str)
            or not raw["owner"]
            or not _levels(raw["levels"], _allowed(resource))
            or not _event(raw["changed"])
            or not isinstance(raw["history"], list)
            or not all(
                _event(h, {"levels"}) and _levels(h["levels"], _allowed(resource))
                for h in raw["history"]
            )
            or (raw["owner"] == OWNER_CAPABILITY) != resource.startswith(_CAPABILITY_PREFIX)
        ):
            raise ValueError("Malformed security level")
        result[resource] = (raw["owner"], dict(raw["levels"]))
    return result


def voice_available(capabilities: Collection[str]) -> bool:
    """Whether Home Assistant has a voice assistant: without one no level has any effect."""
    return _VOICE_CAPABILITY in capabilities


def capability_key(capability: str) -> str:
    """What a capability's Confirm who is asking choice is kept under."""
    return f"{_CAPABILITY_PREFIX}{capability}"


def keyed_capability(key: str) -> str | None:
    """The capability ``capability_key`` names; None for a device or service."""
    return key.removeprefix(_CAPABILITY_PREFIX) if key.startswith(_CAPABILITY_PREFIX) else None


def own_resource(capability: str, owner: str) -> str:
    """What stands for something no device or service does: an owner's General Knowledge,
    the Home's energy, or Room Posture."""
    return f"{_OWN_PREFIX}{capability}:{owner}"


def own_capability(resource: str) -> str | None:
    """The capability ``own_resource`` names; None for a device or service."""
    if not resource.startswith(_OWN_PREFIX):
        return None
    return resource.removeprefix(_OWN_PREFIX).partition(":")[0]


def entry_key(group: NamedResources) -> str:
    """Which entry of its owner this is: two may share a name and differ in capability."""
    return f"{group.capability}|{group.name}"


def applicable_operations(capability: str) -> tuple[str, ...]:
    """What can be done with the capability; none for one BehavesWell does not know."""
    definition = capability_definition(capability)
    if definition is None:
        return ()
    applies = {OPERATION_VIEW: definition.view, OPERATION_CONTROL: definition.control}
    return tuple(operation for operation in OPERATIONS if applies[operation])


def operation_risk(capability: str, operation: str) -> str:
    """The Action-Risk Class of one operation on the capability.

    Seeing the state of something whose control is a safety or security matter is Disclosure:
    the class belongs to the protected operation (DL-76 clause 8).
    """
    definition = capability_definition(capability)
    risk = RISK_DISCLOSURE if definition is None else definition.risk
    if operation == OPERATION_VIEW and risk != RISK_CONVENIENCE:
        return RISK_DISCLOSURE
    return risk


def switch(on: bool) -> str:
    """How a Confirm who is asking choice is kept."""
    return CONFIRM_ON if on else CONFIRM_OFF


def suggested_confirm(capability: str, operation: str) -> bool:
    """Whether BehavesWell suggests confirming who asks: for anything but everyday comfort."""
    return operation_risk(capability, operation) != RISK_CONVENIENCE


def confirms(content: Mapping[str, Any], capability: str, operation: str) -> bool:
    """Whether who asks is confirmed: the household's choice, else what is suggested."""
    _, chosen = security_levels(content).get(capability_key(capability), (None, {}))
    if operation in chosen:
        return chosen[operation] == CONFIRM_ON
    return suggested_confirm(capability, operation)


def suggested_level(capability: str, operation: str) -> str:
    """Where one thing's level starts (Owner, DL-261): Moderate, or Very High with an approval
    for operating what was Strict, such as a lock."""
    definition = capability_definition(capability)
    risk = operation_risk(capability, operation)
    if risk in (RISK_CONVENIENCE, RISK_DISCLOSURE) or (definition and definition.evidence_enough):
        return BAND_MODERATE
    return f"{BAND_VERY_HIGH}{APPROVAL}"


def split_level(level: str) -> tuple[str, bool]:
    """The Required Identity Band, and whether an approval is always needed."""
    return level.removesuffix(APPROVAL), level.endswith(APPROVAL)


def strictest(levels: Iterable[str]) -> str:
    """The highest of these, with an approval if any of them needs one."""
    parts = [split_level(level) for level in levels]
    band = max((band for band, _ in parts), key=BANDS.index)
    return f"{band}{APPROVAL}" if any(approval for _, approval in parts) else band


def chosen_level(
    content: Mapping[str, Any], owner: str, capability: str, resource: str, operation: str
) -> str:
    """One thing's level, whether or not its capability confirms who asks now."""
    held_for, levels = security_levels(content).get(resource, (None, {}))
    if held_for == owner and operation in levels:
        return levels[operation]
    return suggested_level(capability, operation)


def required_level(
    content: Mapping[str, Any], *, owner: str, capability: str, resource: str, operation: str
) -> str:
    """How sure to be for one operation on one thing: ``none`` when nobody is confirmed.

    ``ValueError`` for malformed content.
    """
    if not confirms(content, capability, operation):
        return BAND_NONE
    return chosen_level(content, owner, capability, resource, operation)


def levels_view(
    content: Mapping[str, Any], owner: str, groups: Iterable[NamedResources]
) -> list[dict[str, Any]]:
    """Each entry the owner has set up that confirms who asks, with each operation's level."""
    view = []
    for group in groups:
        levels = {
            operation: {
                "level": strictest(
                    chosen_level(content, owner, group.capability, resource, operation)
                    for resource in group.resources
                ),
                "suggested": suggested_level(group.capability, operation),
            }
            for operation in applicable_operations(group.capability)
            if group.resources and confirms(content, group.capability, operation)
        }
        if levels:
            view.append(
                {
                    "key": entry_key(group),
                    "name": group.name,
                    "capability": group.capability,
                    "levels": levels,
                }
            )
    return view


def confirm_view(content: Mapping[str, Any], capability: str) -> dict[str, dict[str, bool]]:
    """A capability's Confirm who is asking choice for each operation, and what is suggested."""
    return {
        operation: {
            "on": confirms(content, capability, operation),
            "suggested": suggested_confirm(capability, operation),
        }
        for operation in applicable_operations(capability)
    }


def _valid(capability: str, levels: Mapping[str, str | None], allowed: Collection[str]) -> bool:
    return (
        bool(levels)
        and set(levels) <= set(applicable_operations(capability))
        and all(level is None or level in allowed for level in levels.values())
    )


def _set(
    content: dict[str, Any],
    owner: str,
    targets: Mapping[str, Mapping[str, str | None]],
    actor: str,
    at: str,
) -> None:
    """Keep each choice with who made it and when; None goes back to where it starts."""
    current = security_levels(content)
    section = content.setdefault(SECTION_SECURITY_LEVELS, {})
    for resource, levels in targets.items():
        held_for, before = current.get(resource, (None, {}))
        mine = held_for == owner
        chosen = {**(before if mine else {}), **levels}
        after = {operation: level for operation, level in chosen.items() if level is not None}
        if after == (before if mine else {}):
            continue
        if not after:
            del section[resource]
            continue
        history = section[resource]["history"] if mine else []
        section[resource] = {
            "owner": owner,
            "levels": after,
            "changed": {"at": at, "actor": actor},
            "history": [*history, {"at": at, "actor": actor, "levels": dict(after)}],
        }


def apply_security_levels(
    content: dict[str, Any],
    *,
    owner: str,
    groups: Iterable[NamedResources],
    changes: Mapping[str, Mapping[str, str | None]],
    actor: str,
    at: str,
) -> None:
    """Set the levels of the named entries, for everything each one holds.

    Raises ``SecurityLevelError``, having changed nothing, or ``ValueError`` if what is stored
    is malformed.
    """
    held = {entry_key(group): group for group in groups}
    if not changes or not all(
        key in held and _valid(held[key].capability, levels, LEVELS)
        for key, levels in changes.items()
    ):
        raise SecurityLevelError(ERR_INVALID)
    # A device or service in two entries takes the last one's level.
    targets = {r: levels for key, levels in changes.items() for r in held[key].resources}
    _set(content, owner, targets, actor, at)


def apply_confirms(
    content: dict[str, Any],
    *,
    changes: Mapping[str, Mapping[str, bool | None]],
    actor: str,
    at: str,
) -> None:
    """Set Confirm who is asking for capabilities; None goes back to what is suggested."""
    chosen = {
        c: {op: None if on is None else switch(on) for op, on in ops.items()}
        for c, ops in changes.items()
    }
    if not all(_valid(c, ops, (CONFIRM_ON, CONFIRM_OFF)) for c, ops in chosen.items()):
        raise SecurityLevelError(ERR_INVALID)
    targets = {capability_key(capability): ops for capability, ops in chosen.items()}
    _set(content, OWNER_CAPABILITY, targets, actor, at)


def drop_levels(content: dict[str, Any], removed: Set[tuple[str, str]]) -> None:
    """Remove the levels of what is no longer set up there; ``removed`` is (owner, resource)."""
    gone = {r for r, (owner, _) in security_levels(content).items() if (owner, r) in removed}
    if gone:
        section = content[SECTION_SECURITY_LEVELS]
        content[SECTION_SECURITY_LEVELS] = {r: raw for r, raw in section.items() if r not in gone}


def drop_unheld(content: dict[str, Any], held: Set[tuple[str, str]]) -> None:
    """Remove each Person's level for what is no longer theirs; ``held`` is (person, resource)."""
    kept = {
        resource
        for resource, (owner, _) in security_levels(content).items()
        if owner in SHARED_OWNERS
        or (owner, resource) in held
        or resource == own_resource("ai_conversation", owner)
    }
    if SECTION_SECURITY_LEVELS in content:
        section = content[SECTION_SECURITY_LEVELS]
        content[SECTION_SECURITY_LEVELS] = {r: raw for r, raw in section.items() if r in kept}
