"""How sure BehavesWell must be of who is asking (WP-24, CAP-023; DL-36, DL-39, DL-76, DL-248).

Operational Trust owns the Required Identity Band. A capability declares its Action-Risk Class
(``vocabulary.Capability.risk``); each class has a default band; and an administrator may set
another band for one device or service the Home or a Person has set up. That choice is kept
with what it protects, by Home Assistant's stable identifier, in ``htbw.trust``:

.. code-block:: text

    {"identity_levels": {"<registry id>": {
        "owner": "home" | "<person id>",
        "levels": {"view": "<band>", "control": "<band>"},
        "changed": {"at", "actor"},
        "history": [{"at", "actor", "levels"}, ...]}}}

- **One level for each operation** (DL-36): viewing and controlling are never collapsed.
- **Undeclared is Disclosure.** A capability that declares no risk class is treated as one that
  tells somebody something private, never as one that needs no identity.
- **``none`` is a requirement**, that no known Person is needed (DL-76 clause 10). It is never
  offered for a Person's own service: only somebody Identity resolved can be that Person.
- **A level belongs to one owner.** One kept for somebody else is never used, and a Person's
  goes when the service stops being theirs.
- **An entry with several devices or services** is as strict as the strictest of them.
- Malformed content is ``ValueError``: the reader fails closed.

A level is a requirement, not permission: roles, consent, confirmation and audience are each
evaluated on their own. Nothing here evaluates an identity.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Set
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
    RISK_GOVERNANCE,
    RISK_SAFETY,
    RISK_SECURITY,
    capability_definition,
)

SECTION_IDENTITY_LEVELS = "identity_levels"
OWNER_HOME = "home"

BAND_NONE = "none"
BAND_LOW = "low"
BAND_MODERATE = "moderate"
BAND_HIGH = "high"
BAND_VERY_HIGH = "very_high"
# Weakest first.
BANDS = (BAND_NONE, BAND_LOW, BAND_MODERATE, BAND_HIGH, BAND_VERY_HIGH)

# The default Required Identity Band of each Action-Risk Class (DL-76 clause 3).
CLASS_BANDS: dict[str, str] = {
    RISK_CONVENIENCE: BAND_NONE,
    RISK_DISCLOSURE: BAND_MODERATE,
    RISK_FINANCIAL: BAND_HIGH,
    RISK_SAFETY: BAND_HIGH,
    RISK_SECURITY: BAND_HIGH,
    RISK_GOVERNANCE: BAND_VERY_HIGH,
}

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_identity_level"
ERR_UNAVAILABLE = "identity_levels_unavailable"
ERR_NOT_SAVED = "identity_levels_not_saved"

_FIELDS = {"owner", "levels", "changed", "history"}


class IdentityLevelError(Exception):
    """An identity level change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def _levels(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and bool(raw)
        and set(raw) <= set(OPERATIONS)
        and all(band in BANDS for band in raw.values())
    )


def _event(raw: Any, extra: Set[str] = frozenset()) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"} | extra
        and all(isinstance(raw[k], str) and raw[k] for k in ("at", "actor"))
    )


def identity_levels(content: Mapping[str, Any]) -> dict[str, tuple[str, dict[str, str]]]:
    """Each device or service with levels of its own, as (owner, levels); ``ValueError`` if bad."""
    stored = content.get(SECTION_IDENTITY_LEVELS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_IDENTITY_LEVELS} must be a mapping")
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
            or (raw["owner"] != OWNER_HOME and BAND_NONE in raw["levels"].values())
        ):
            raise ValueError("Malformed identity level")
        result[resource] = (raw["owner"], dict(raw["levels"]))
    return result


def allowed_bands(owner: str) -> tuple[str, ...]:
    """The bands an administrator may choose for what this owner has set up."""
    return BANDS if owner == OWNER_HOME else BANDS[1:]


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
    the class belongs to the protected operation (DL-76 clause 8). Occupancy says who is home,
    so seeing it is a security matter itself (DL-257).
    """
    definition = capability_definition(capability)
    risk = RISK_DISCLOSURE if definition is None else definition.risk
    if operation == OPERATION_VIEW and definition is not None and definition.view_risk:
        return definition.view_risk
    if operation == OPERATION_VIEW and risk != RISK_CONVENIENCE:
        return RISK_DISCLOSURE
    return risk


def spoken_confirmation(capability: str, operation: str) -> bool:
    """Whether a spoken yes from somebody recognized is enough, whatever the class asks."""
    definition = capability_definition(capability)
    return operation == OPERATION_CONTROL and definition is not None and definition.spoken_control


def starting_band(capability: str, operation: str, owner: str) -> str:
    """The band the operation starts from, before any household choice."""
    band = CLASS_BANDS[operation_risk(capability, operation)]
    if spoken_confirmation(capability, operation):
        band = BAND_MODERATE
    return max(band, allowed_bands(owner)[0], key=BANDS.index)


def required_band(
    content: Mapping[str, Any], *, owner: str, capability: str, resource: str, operation: str
) -> str:
    """The Required Identity Band for one operation on one device or service.

    The household's choice, else its class's default. ``ValueError`` for malformed content.
    """
    held_for, levels = identity_levels(content).get(resource, (None, {}))
    if held_for == owner and operation in levels:
        return levels[operation]
    return starting_band(capability, operation, owner)


def levels_view(
    content: Mapping[str, Any], owner: str, groups: Iterable[NamedResources]
) -> list[dict[str, Any]]:
    """Each entry the owner has set up, with the level each operation needs and starts from."""
    view = []
    for group in groups:
        levels = {
            operation: {
                "level": max(
                    (
                        required_band(
                            content,
                            owner=owner,
                            capability=group.capability,
                            resource=resource,
                            operation=operation,
                        )
                        for resource in group.resources
                    ),
                    key=BANDS.index,
                ),
                "suggested": starting_band(group.capability, operation, owner),
            }
            for operation in applicable_operations(group.capability)
        }
        if levels:
            view.append({"name": group.name, "capability": group.capability, "levels": levels})
    return view


def apply_identity_levels(
    content: dict[str, Any],
    *,
    owner: str,
    groups: Iterable[NamedResources],
    changes: Mapping[str, Mapping[str, str]],
    actor: str,
    at: str,
) -> None:
    """Set the levels of the named entries, for everything each one holds.

    Raises ``IdentityLevelError``, having changed nothing, or ``ValueError`` if what is stored
    is malformed.
    """
    held = {group.name: group for group in groups}
    current = identity_levels(content)
    for name, levels in changes.items():
        if (
            name not in held
            or not levels
            or not set(levels) <= set(applicable_operations(held[name].capability))
            or not set(levels.values()) <= set(allowed_bands(owner))
        ):
            raise IdentityLevelError(ERR_INVALID)
    if not changes:
        raise IdentityLevelError(ERR_INVALID)
    section = content.setdefault(SECTION_IDENTITY_LEVELS, {})
    for name, levels in changes.items():
        for resource in held[name].resources:
            held_for, before = current.get(resource, (None, {}))
            mine = held_for == owner
            after = {**(before if mine else {}), **levels}
            if mine and after == before:
                continue
            history = section[resource]["history"] if mine else []
            section[resource] = {
                "owner": owner,
                "levels": after,
                "changed": {"at": at, "actor": actor},
                "history": [*history, {"at": at, "actor": actor, "levels": dict(after)}],
            }
            current[resource] = (owner, after)


def drop_unheld(content: dict[str, Any], held: Set[tuple[str, str]]) -> None:
    """Remove each Person's level for what is no longer theirs; ``held`` is (person, resource)."""
    kept = {
        resource: owner
        for resource, (owner, _) in identity_levels(content).items()
        if owner == OWNER_HOME or (owner, resource) in held
    }
    if SECTION_IDENTITY_LEVELS in content:
        section = content[SECTION_IDENTITY_LEVELS]
        content[SECTION_IDENTITY_LEVELS] = {r: raw for r, raw in section.items() if r in kept}


async def async_save_identity_levels(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str | None,
    changes: Mapping[str, Mapping[str, str]],
) -> None:
    """Save levels for the Home, or for a Person when named: one verified ``htbw.trust`` write.

    Administrators only: a Person sees the level their own services need, and never sets it.
    """
    # Imported here: person_connections drops levels with this module.
    from .person_connections import held_vocabulary  # noqa: PLC0415
    from .person_lifecycle import trust_content  # noqa: PLC0415

    if not (user.is_active and not user.system_generated and user.is_admin):
        raise IdentityLevelError(ERR_NOT_ADMIN)
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None:
        raise IdentityLevelError(ERR_UNAVAILABLE)
    at = datetime.now(UTC).isoformat()

    def _change(content: dict[str, Any]) -> None:
        household = household_content(entry)
        if household is None:
            raise IdentityLevelError(ERR_UNAVAILABLE)
        groups: Iterable[NamedResources] = (
            home_resources(household).vocabulary
            if person_id is None
            else held_vocabulary(content, person_id)
        )
        apply_identity_levels(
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
            raise IdentityLevelError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise IdentityLevelError(ERR_NOT_SAVED)
