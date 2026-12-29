"""How sensitive each capability is, and what a voice request for it needs (WP-24, CAP-023, CAP-025;
DL-36, DL-39, DL-40, DL-76, DL-248, DL-257, DL-258).

Three **security levels**, chosen by the household:

- ``open``: nothing beyond the role's permission;
- ``confirm``: the person is recognized and says yes;
- ``strict``: a high certainty of who is asking, and approval on their own device.

A level says how sensitive something is. What each one asks of a voice request
(``LEVEL_BANDS``, ``LEVEL_CONFIRMATIONS``) is voice policy, here with its starting values. Somebody
signed in to Home Assistant is already known, so a level asks nothing more of them.

A capability starts at the level of its Action-Risk Class (DL-76), and an administrator may choose
another for it. A device or service the Home or a Person has set up follows its capability,
unless an administrator chose one for it alone. Both are kept in ``htbw.trust``:

.. code-block:: text

    {"security_levels": {"capability:<capability id>" | "<registry id>": {
        "owner": "capability" | "home" | "<person id>",
        "levels": {"view": "<level>", "control": "<level>"},
        "changed": {"at", "actor"},
        "history": [{"at", "actor", "levels"}, ...]}}}

- **One level for each operation** (DL-36): viewing and controlling are never collapsed.
- **Undeclared is ``confirm``.** A capability that declares no risk class is treated as one that
  tells somebody something private.
- **A Person's own stays theirs at every level.** Only that Person, recognized, may use it
  (``policy_evaluation``), and what may be said aloud follows the audience, not the level.
- **A level belongs to one owner.** One kept for somebody else is never used, and a Person's
  goes when the service stops being theirs.
- **An entry with several devices or services** is as strict as the strictest of them.
- **Only where there is a voice assistant** is a level offered (``voice_available``).
- Malformed content is ``ValueError``: the reader fails closed.

A level is a requirement, not permission: roles, consent and audience are each evaluated on
their own. Nothing here evaluates an identity.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Set
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .const import STORE_TRUST
from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW, OPERATIONS
from .home_resources import NamedResources, home_resources
from .models import HTBWConfigEntry
from .person_setup import household_content
from .vocabulary import (
    RISK_CONVENIENCE,
    RISK_DISCLOSURE,
    RISK_FINANCIAL,
    RISK_SAFETY,
    RISK_SECURITY,
    capability_definition,
)

SECTION_SECURITY_LEVELS = "security_levels"
OWNER_HOME = "home"
OWNER_CAPABILITY = "capability"
_CAPABILITY_PREFIX = "capability:"
_VOICE_CAPABILITY = "voice_assistant"

LEVEL_OPEN = "open"
LEVEL_CONFIRM = "confirm"
LEVEL_STRICT = "strict"
# Least sensitive first.
LEVELS = (LEVEL_OPEN, LEVEL_CONFIRM, LEVEL_STRICT)

BAND_NONE = "none"
BAND_LOW = "low"
BAND_MODERATE = "moderate"
BAND_HIGH = "high"
BAND_VERY_HIGH = "very_high"
# Weakest first.
BANDS = (BAND_NONE, BAND_LOW, BAND_MODERATE, BAND_HIGH, BAND_VERY_HIGH)

CONFIRM_NONE = "none"
CONFIRM_VERBAL = "verbal"
CONFIRM_AUTHENTICATED = "authenticated"
CONFIRM_STRONG = "strong"

# What a voice request needs at each level: the Required Identity Band and the Required
# Confirmation Strength (DL-76 clauses 3 and 4; DL-258).
LEVEL_BANDS: dict[str, str] = {
    LEVEL_OPEN: BAND_NONE,
    LEVEL_CONFIRM: BAND_MODERATE,
    LEVEL_STRICT: BAND_HIGH,
}
LEVEL_CONFIRMATIONS: dict[str, str] = {
    LEVEL_OPEN: CONFIRM_NONE,
    LEVEL_CONFIRM: CONFIRM_VERBAL,
    LEVEL_STRICT: CONFIRM_AUTHENTICATED,
}
# Where each Action-Risk Class starts. Governance (permissions, consent, enrollment) is stricter
# than any level (DL-76), is never a capability, and is never the household's choice.
CLASS_LEVELS: dict[str, str] = {
    RISK_CONVENIENCE: LEVEL_OPEN,
    RISK_DISCLOSURE: LEVEL_CONFIRM,
    RISK_FINANCIAL: LEVEL_STRICT,
    RISK_SAFETY: LEVEL_STRICT,
    RISK_SECURITY: LEVEL_STRICT,
}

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


def _levels(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and bool(raw)
        and set(raw) <= set(OPERATIONS)
        and all(level in LEVELS for level in raw.values())
    )


def _event(raw: Any, extra: Set[str] = frozenset()) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"} | extra
        and all(isinstance(raw[k], str) and raw[k] for k in ("at", "actor"))
    )


def security_levels(content: Mapping[str, Any]) -> dict[str, tuple[str, dict[str, str]]]:
    """Each device or service with levels of its own, as (owner, levels); ``ValueError`` if bad."""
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
            or not _levels(raw["levels"])
            or not _event(raw["changed"])
            or not isinstance(raw["history"], list)
            or not all(_event(h, {"levels"}) and _levels(h["levels"]) for h in raw["history"])
            or (raw["owner"] == OWNER_CAPABILITY) != resource.startswith(_CAPABILITY_PREFIX)
        ):
            raise ValueError("Malformed security level")
        result[resource] = (raw["owner"], dict(raw["levels"]))
    return result


def voice_available(capabilities: Collection[str]) -> bool:
    """Whether Home Assistant has a voice assistant: without one no level has any effect."""
    return _VOICE_CAPABILITY in capabilities


def capability_key(capability: str) -> str:
    """What the level of a capability as a whole is kept under."""
    return f"{_CAPABILITY_PREFIX}{capability}"


def keyed_capability(key: str) -> str | None:
    """The capability ``capability_key`` names; None for a device or service."""
    return key.removeprefix(_CAPABILITY_PREFIX) if key.startswith(_CAPABILITY_PREFIX) else None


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


def class_level(capability: str, operation: str) -> str:
    """The level BehavesWell suggests for one operation on the capability."""
    definition = capability_definition(capability)
    if operation == OPERATION_CONTROL and definition is not None and definition.spoken_control:
        return LEVEL_CONFIRM
    return CLASS_LEVELS[operation_risk(capability, operation)]


def starting_level(
    content: Mapping[str, Any], capability: str, operation: str, owner: str = OWNER_HOME
) -> str:
    """The level before a choice for this owner: a capability's own is what is suggested, and
    a device or service follows its capability. ``ValueError`` for malformed content."""
    if owner != OWNER_CAPABILITY:
        _, levels = security_levels(content).get(capability_key(capability), (None, {}))
        if operation in levels:
            return levels[operation]
    return class_level(capability, operation)


def required_level(
    content: Mapping[str, Any], *, owner: str, capability: str, resource: str, operation: str
) -> str:
    """The level of one operation on one device or service, or on a capability as a whole.

    The choice made for it, else where it starts. ``ValueError`` for malformed content.
    """
    held_for, levels = security_levels(content).get(resource, (None, {}))
    if held_for == owner and operation in levels:
        return levels[operation]
    return starting_level(content, capability, operation, owner)


def _shown(
    content: Mapping[str, Any], owner: str, capability: str, resources: Collection[str]
) -> dict[str, dict[str, Any]]:
    """Each operation's level, where it starts, and whether somebody chose it."""
    stored = security_levels(content)
    return {
        operation: {
            "level": max(
                (
                    required_level(
                        content,
                        owner=owner,
                        capability=capability,
                        resource=resource,
                        operation=operation,
                    )
                    for resource in resources
                ),
                key=LEVELS.index,
            ),
            "suggested": starting_level(content, capability, operation, owner),
            "chosen": any(
                stored[resource][0] == owner and operation in stored[resource][1]
                for resource in resources
                if resource in stored
            ),
        }
        for operation in applicable_operations(capability)
    }


def levels_view(
    content: Mapping[str, Any], owner: str, groups: Iterable[NamedResources]
) -> list[dict[str, Any]]:
    """Each entry the owner has set up, with the level of each operation and where it starts."""
    view = []
    for group in groups:
        levels = _shown(content, owner, group.capability, group.resources)
        if levels:
            view.append({"name": group.name, "capability": group.capability, "levels": levels})
    return view


def capability_levels(content: Mapping[str, Any], capability: str) -> dict[str, dict[str, Any]]:
    """The level of each operation on a capability as a whole (DL-258)."""
    return _shown(content, OWNER_CAPABILITY, capability, (capability_key(capability),))


def _valid(capability: str, levels: Mapping[str, str | None]) -> bool:
    return (
        bool(levels)
        and set(levels) <= set(applicable_operations(capability))
        and all(level is None or level in LEVELS for level in levels.values())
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
    held = {group.name: group for group in groups}
    if not changes or not all(
        name in held and _valid(held[name].capability, levels) for name, levels in changes.items()
    ):
        raise SecurityLevelError(ERR_INVALID)
    # A device or service in two entries takes the last one's level.
    targets = {r: levels for name, levels in changes.items() for r in held[name].resources}
    _set(content, owner, targets, actor, at)


def apply_capability_levels(
    content: dict[str, Any],
    *,
    changes: Mapping[str, Mapping[str, str | None]],
    actor: str,
    at: str,
) -> None:
    """Set the levels of capabilities as a whole (DL-258); refused like the entries'."""
    if not all(_valid(capability, levels) for capability, levels in changes.items()):
        raise SecurityLevelError(ERR_INVALID)
    targets = {capability_key(capability): levels for capability, levels in changes.items()}
    _set(content, OWNER_CAPABILITY, targets, actor, at)


def drop_unheld(content: dict[str, Any], held: Set[tuple[str, str]]) -> None:
    """Remove each Person's level for what is no longer theirs; ``held`` is (person, resource)."""
    kept = {
        resource
        for resource, (owner, _) in security_levels(content).items()
        if owner in (OWNER_HOME, OWNER_CAPABILITY) or (owner, resource) in held
    }
    if SECTION_SECURITY_LEVELS in content:
        section = content[SECTION_SECURITY_LEVELS]
        content[SECTION_SECURITY_LEVELS] = {r: raw for r, raw in section.items() if r in kept}


async def async_save_security_levels(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str | None,
    changes: Mapping[str, Mapping[str, str | None]],
) -> None:
    """Save levels for the Home, or for a Person when named: one verified ``htbw.trust`` write.

    Administrators only: a Person sees the level their own services need, and never sets it.
    """
    # Imported here: person_connections drops levels with this module.
    from .person_connections import held_vocabulary  # noqa: PLC0415
    from .person_lifecycle import trust_content  # noqa: PLC0415

    if not (user.is_active and not user.system_generated and user.is_admin):
        raise SecurityLevelError(ERR_NOT_ADMIN)
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None:
        raise SecurityLevelError(ERR_UNAVAILABLE)
    at = datetime.now(UTC).isoformat()

    def _change(content: dict[str, Any]) -> None:
        household = household_content(entry)
        if household is None:
            raise SecurityLevelError(ERR_UNAVAILABLE)
        groups: Iterable[NamedResources] = (
            home_resources(household).vocabulary
            if person_id is None
            else held_vocabulary(content, person_id)
        )
        apply_security_levels(
            content,
            owner=person_id or OWNER_HOME,
            groups=groups,
            changes=changes,
            actor=user.id,
            at=at,
        )

    # The lock the Home's and People's vocabularies are saved under too.
    async with stores.configuration_lock:
        try:
            result = await stores.async_commit(STORE_TRUST, _change)
        except ValueError as err:
            raise SecurityLevelError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise SecurityLevelError(ERR_NOT_SAVED)
