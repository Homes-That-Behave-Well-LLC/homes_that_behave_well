"""The household's Role registry (Core Settings; DL-235, DL-71; #225).

Roles are household-defined (DL-71; glossary *Role*): the household adds, renames and
retires its own roles in Core Settings, and Person Setup assigns one of them to a Person
(single-role assignment, DL-231). Foundation keeps roles (DL-31, DL-71), so the registry
lives in ``htbw.household`` beside the Person partition, never in a new Store.

.. code-block:: text

    {"roles": {"<role id>": {
        "name": "<household name>" | null, "status": "active" | "retired",
        "created": null | {"at", "actor"}, "changed": null | {"at", "actor"},
        "retired": null | {"at", "actor"}}}}

Rules this module enforces (pure; ``role_settings.py`` commits them):

- **Seeded from governed definitions only.** The registry starts with the two roles
  the repository defines: **Household** (``household``, DL-231; a caretaker of a Person
  must hold it) and **Guest** (``guest``, the role the Guest profile uses, DL-228,
  DL-235). Nothing else is seeded; the glossary's other Role examples are examples, not
  approved values (DL-234 clause 5 (c)). A seeded role stored with no ``name`` shows its
  default name in the household's language.
- **Stable identifiers.** Every role is referenced by its identifier, never its name, so
  renaming changes nothing that refers to it: Person assignments, the Guest profile,
  function permissions and evidence keep working.
- **Governed retirement.** A role is retired, never deleted, so its evidence stays. A role
  assigned to any Person is not retired, and the two seeded roles are never retired:
  caretaker eligibility (DL-231 clause 3) and the Guest profile need them.
- **No inheritance.** A role carries no other role's permissions, and no role is a
  default for another (DL-71: no runtime inheritance).
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SECTION_ROLES = "roles"
HOUSEHOLD_ROLE = "household"
GUEST_ROLE = "guest"
# The roles the registry is seeded with; both are required and never retired.
SEEDED_ROLES = (HOUSEHOLD_ROLE, GUEST_ROLE)
# Used only to keep names unique while a seeded role still has its default name.
SEED_NAMES = {HOUSEHOLD_ROLE: "Household", GUEST_ROLE: "Guest"}
ROLE_ID_PREFIX = "role~"
NAME_MAX_LENGTH = 64

_FIELDS = {"name", "status", "created", "changed", "retired"}


class RoleStatus(StrEnum):
    """Whether a role may be assigned and permitted, or was retired."""

    ACTIVE = "active"
    RETIRED = "retired"


class RoleError(Exception):
    """A Role registry change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


ERR_INVALID = "invalid_settings"
ERR_NAME_TAKEN = "role_name_taken"
ERR_ROLE_IN_USE = "role_in_use"
ERR_ROLE_REQUIRED = "role_required"
ERR_NO_ROLE = "no_such_role"


@dataclass(frozen=True, slots=True)
class Role:
    """One household role."""

    role_id: str
    name: str | None
    status: RoleStatus

    @property
    def active(self) -> bool:
        """Whether the role may be assigned and given function permissions."""
        return self.status is RoleStatus.ACTIVE

    @property
    def seeded(self) -> bool:
        """Whether this is one of the two governed seeded roles (never retired)."""
        return self.role_id in SEEDED_ROLES

    @property
    def compare_name(self) -> str:
        """The name used to keep names unique (case and surrounding space ignored)."""
        return (self.name or SEED_NAMES.get(self.role_id, self.role_id)).strip().casefold()


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
    )


def _valid_name(name: Any) -> bool:
    return isinstance(name, str) and bool(name.strip()) and len(name.strip()) <= NAME_MAX_LENGTH


def _role(role_id: Any, raw: Any) -> Role:
    if not isinstance(role_id, str) or not (
        role_id in SEEDED_ROLES or role_id.startswith(ROLE_ID_PREFIX)
    ):
        raise ValueError("Malformed role identifier")
    if not isinstance(raw, dict) or set(raw) != _FIELDS:
        raise ValueError("Malformed role")
    name = raw["name"]
    if name is None:
        if role_id not in SEEDED_ROLES:
            raise ValueError("A household role needs a name")
    elif not _valid_name(name):
        raise ValueError("Malformed role name")
    try:
        status = RoleStatus(raw["status"])
    except (ValueError, TypeError) as err:
        raise ValueError("Malformed role status") from err
    if status is RoleStatus.RETIRED and (role_id in SEEDED_ROLES or not _evidence(raw["retired"])):
        raise ValueError("Malformed role retirement")
    if status is RoleStatus.ACTIVE and raw["retired"] is not None:
        raise ValueError("Malformed role retirement")
    for field in ("created", "changed"):
        if raw[field] is not None and not _evidence(raw[field]):
            raise ValueError("Malformed role evidence")
    return Role(role_id, name.strip() if isinstance(name, str) else None, status)


def role_registry(content: Mapping[str, Any]) -> dict[str, Role]:
    """Every household role, seeded roles first; raises ``ValueError`` if malformed."""
    stored = content.get(SECTION_ROLES, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_ROLES} must be a mapping")
    registry = {role_id: Role(role_id, None, RoleStatus.ACTIVE) for role_id in SEEDED_ROLES}
    for role_id, raw in stored.items():
        registry[role_id] = _role(role_id, raw)
    active = [r.compare_name for r in registry.values() if r.active]
    if len(active) != len(set(active)):
        raise ValueError("Two active roles share a name")
    return registry


def active_roles(content: Mapping[str, Any]) -> list[Role]:
    """The roles that may be assigned now: seeded roles first, then by name."""
    registry = role_registry(content)
    seeded = [registry[r] for r in SEEDED_ROLES]
    others = sorted(
        (r for r in registry.values() if r.active and not r.seeded),
        key=lambda r: (r.compare_name, r.role_id),
    )
    return seeded + others


def new_role_id() -> str:
    """A new stable role identifier."""
    return f"{ROLE_ID_PREFIX}{uuid.uuid4().hex}"


def _stored(content: dict[str, Any], role: Role) -> dict[str, Any]:
    section = content.setdefault(SECTION_ROLES, {})
    if role.role_id not in section:
        section[role.role_id] = {
            "name": role.name,
            "status": role.status.value,
            "created": None,
            "changed": None,
            "retired": None,
        }
    stored: dict[str, Any] = copy.deepcopy(section[role.role_id])
    return stored


def apply_role_changes(
    content: dict[str, Any],
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: Iterable[str],
    assigned: Iterable[str],
    actor: str,
    at: str,
) -> None:
    """Add, rename and retire roles in one change, checked in full before anything is kept.

    ``adds`` maps a new role identifier (``new_role_id``) to its name; ``assigned`` is
    every role identifier a Person holds now. Raises ``RoleError``; on error ``content``
    may be partly changed, so callers apply this to a copy (as ``GovernedStore`` does).
    """
    registry = role_registry(content)
    retiring = list(dict.fromkeys(retires))
    in_use = set(assigned)
    for role_id in retiring:
        role = registry.get(role_id)
        if role is None or not role.active:
            raise RoleError(ERR_NO_ROLE)
        if role.seeded:
            raise RoleError(ERR_ROLE_REQUIRED)
        if role_id in in_use:
            raise RoleError(ERR_ROLE_IN_USE)
    for role_id, name in renames.items():
        role = registry.get(role_id)
        if role is None or not role.active or role_id in retiring:
            raise RoleError(ERR_NO_ROLE)
        if not _valid_name(name):
            raise RoleError(ERR_INVALID)
    for role_id, name in adds.items():
        if role_id in registry or not role_id.startswith(ROLE_ID_PREFIX) or not _valid_name(name):
            raise RoleError(ERR_INVALID)
    names: list[str] = []
    for role in registry.values():
        if not role.active or role.role_id in retiring:
            continue
        renamed = renames.get(role.role_id)
        names.append(renamed.strip().casefold() if renamed is not None else role.compare_name)
    names.extend(name.strip().casefold() for name in adds.values())
    if len(names) != len(set(names)):
        raise RoleError(ERR_NAME_TAKEN)
    evidence = {"at": at, "actor": actor}
    section = content.setdefault(SECTION_ROLES, {})
    for role_id, name in renames.items():
        stored = _stored(content, registry[role_id])
        stored["name"] = name.strip()
        stored["changed"] = dict(evidence)
        section[role_id] = stored
    for role_id in retiring:
        stored = _stored(content, registry[role_id])
        stored["status"] = RoleStatus.RETIRED.value
        stored["retired"] = dict(evidence)
        section[role_id] = stored
    for role_id, name in adds.items():
        section[role_id] = {
            "name": name.strip(),
            "status": RoleStatus.ACTIVE.value,
            "created": dict(evidence),
            "changed": None,
            "retired": None,
        }
    role_registry(content)
