"""Person Setup attributes and caretaker relationships (WP-21, CAP-021; DL-231; Issue #225).

BehavesWell's extended Person configuration, held in the Person partition of
``htbw.household`` (foundation-contract.md, *People boundary*: "Person Setup | Household
(Person partition) | Admin"). Home Assistant's own Person record is never changed: every
record here is keyed by the native ``person_id`` only, and names are always read live.

.. code-block:: text

    {"people": {"<person_id>": {
        "household_role": "household" | null, "minor": bool, "requires_caretaker": bool,
        "changed": {"at", "actor"}}},
     "relationships": {"relationship~<hex>": {
        "type": "caretaker_of", "subject": {"kind": "person", "id": "<person_id>"},
        "caretaker": "<person_id>", "caretaker_role": "household",
        "scopes": ["voice_identity"], "status": "active" | "revoked",
        "assigned": {"at", "actor"}, "revoked": null | {"at", "actor", "basis"}}}}

Rules this module enforces (pure; ``person_lifecycle.py`` commits them, DL-231):

- **Explicit designations only.** Household role, Minor and Requires Caretaker are set by
  an administrator and never inferred from a name, a date of birth, a voice, identity
  evidence or Home Assistant permissions. Minor implies the caretaker requirement for
  delegated Voice Identity consent; an adult may require a caretaker without being a
  minor. A designation is household configuration, never a legal determination (DL-57).
- **Relationship is not authority.** A ``caretaker_of`` record names the subject, the
  caretaker, the caretaker's Household role, the capability scopes and its assignment and
  revocation evidence. It grants nothing: acting for the subject also needs a current
  DL-57 Delegated Access Grant (``htbw.trust``, WP-24), which does not exist yet, so
  delegated actions stay closed.
- **Many caretakers, revoked one at a time.** No single-caretaker limit (DL-71); a
  revocation ends that relationship's future authority only and keeps its record.
- **Valid references only.** Stable Person identifiers, never display names; a Person is
  never their own caretaker; a caretaker holds the Household role and does not themself
  require a caretaker.

These records are household configuration, not access-granting records, so they live in
``htbw.household``; the Place recovery copies do not carry them, so a lost Store never
brings a relationship back.
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SECTION_PEOPLE = "people"
SECTION_RELATIONSHIPS = "relationships"
SECTIONS = (SECTION_PEOPLE, SECTION_RELATIONSHIPS)

HOUSEHOLD_ROLE = "household"
HOUSEHOLD_ROLES = (HOUSEHOLD_ROLE,)
RELATIONSHIP_ID_PREFIX = "relationship~"
TYPE_CARETAKER_OF = "caretaker_of"
SUBJECT_PERSON = "person"
# The capabilities a caretaker relationship may govern. Each capability defines its own
# authorization (DL-231 clause 7); only Voice Identity exists in Release 1.0.
SCOPE_VOICE_IDENTITY = "voice_identity"
CARETAKER_SCOPES = (SCOPE_VOICE_IDENTITY,)

BASIS_REVOKED = "revoked"
BASIS_PERSON_REMOVED = "person_removed"
REVOCATION_BASES = (BASIS_REVOKED, BASIS_PERSON_REMOVED)

_SETUP_FIELDS = {"household_role", "minor", "requires_caretaker", "changed"}
_RELATIONSHIP_FIELDS = {
    "type",
    "subject",
    "caretaker",
    "caretaker_role",
    "scopes",
    "status",
    "assigned",
    "revoked",
}


class RelationshipStatus(StrEnum):
    """Whether a caretaker relationship is in force or was revoked."""

    ACTIVE = "active"
    REVOKED = "revoked"


class CareInactiveReason(StrEnum):
    """Why an active relationship gives no caretaker standing now (checked live)."""

    PERSON_MISSING = "person_missing"
    CARE_NOT_REQUIRED = "care_not_required"
    CARETAKER_NOT_HOUSEHOLD = "caretaker_not_household"
    CARETAKER_REQUIRES_CARE = "caretaker_requires_care"


class PersonSetupError(Exception):
    """A Person Setup or caretaker change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


ERR_INVALID = "invalid_setup"
ERR_SELF_ASSIGNMENT = "self_assignment"
ERR_CARE_NOT_REQUIRED = "care_not_required"
ERR_CARETAKER_NOT_HOUSEHOLD = "caretaker_not_household"
ERR_CARETAKER_REQUIRES_CARE = "caretaker_requires_care"
ERR_ALREADY_ASSIGNED = "already_assigned"
ERR_NO_RELATIONSHIP = "no_relationship"


@dataclass(frozen=True, slots=True)
class PersonSetup:
    """One Person's BehavesWell Person Setup attributes."""

    household_role: str | None = None
    minor: bool = False
    requires_caretaker: bool = False

    @property
    def caretaker_required(self) -> bool:
        """Minor implies the caretaker requirement for delegated Voice Identity consent."""
        return self.minor or self.requires_caretaker

    @property
    def has_household_role(self) -> bool:
        """Whether the Person holds the Household role (assigned explicitly)."""
        return self.household_role == HOUSEHOLD_ROLE


NO_SETUP = PersonSetup()


@dataclass(frozen=True, slots=True)
class CaretakerRelationship:
    """One ``caretaker_of`` record: accountability and scope, never authority by itself."""

    key: str
    subject_id: str
    caretaker_id: str
    caretaker_role: str
    scopes: tuple[str, ...]
    status: RelationshipStatus
    assigned: Mapping[str, Any]
    revoked: Mapping[str, Any] | None

    @property
    def active(self) -> bool:
        """Whether the relationship has not been revoked."""
        return self.status is RelationshipStatus.ACTIVE


def _evidence(raw: Any, fields: Iterable[str]) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == set(fields)
        and all(isinstance(raw[f], str) and raw[f] for f in fields)
    )


def _setup(raw: Any) -> PersonSetup:
    if not isinstance(raw, dict) or not set(raw) <= _SETUP_FIELDS:
        raise ValueError("Malformed Person Setup")
    role = raw.get("household_role")
    minor = raw.get("minor", False)
    requires = raw.get("requires_caretaker", False)
    if role is not None and role not in HOUSEHOLD_ROLES:
        raise ValueError("Unknown household role")
    if not isinstance(minor, bool) or not isinstance(requires, bool):
        raise ValueError("Malformed Person Setup designation")
    if "changed" in raw and not _evidence(raw["changed"], ("at", "actor")):
        raise ValueError("Malformed Person Setup evidence")
    return PersonSetup(role, minor, requires)


def people_setup(content: Mapping[str, Any]) -> dict[str, PersonSetup]:
    """Every Person's Setup in ``htbw.household`` content; raises ``ValueError`` if malformed."""
    stored = content.get(SECTION_PEOPLE, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_PEOPLE} must be a mapping")
    result: dict[str, PersonSetup] = {}
    for person_id, raw in stored.items():
        if not isinstance(person_id, str) or not person_id:
            raise ValueError("Malformed Person identifier")
        result[person_id] = _setup(raw)
    return result


def _relationship(key: Any, raw: Any) -> CaretakerRelationship:
    if (
        not isinstance(key, str)
        or not key.startswith(RELATIONSHIP_ID_PREFIX)
        or not isinstance(raw, dict)
        or set(raw) != _RELATIONSHIP_FIELDS
        or raw["type"] != TYPE_CARETAKER_OF
    ):
        raise ValueError("Malformed caretaker relationship")
    subject = raw["subject"]
    if (
        not isinstance(subject, dict)
        or set(subject) != {"kind", "id"}
        or subject["kind"] != SUBJECT_PERSON
        or not isinstance(subject["id"], str)
        or not subject["id"]
    ):
        raise ValueError("Malformed caretaker relationship subject")
    caretaker = raw["caretaker"]
    scopes = raw["scopes"]
    if (
        not isinstance(caretaker, str)
        or not caretaker
        or caretaker == subject["id"]
        or raw["caretaker_role"] not in HOUSEHOLD_ROLES
        or not isinstance(scopes, list)
        or not scopes
        or not all(scope in CARETAKER_SCOPES for scope in scopes)
        or len(set(scopes)) != len(scopes)
    ):
        raise ValueError("Malformed caretaker relationship")
    status = RelationshipStatus(raw["status"])
    if not _evidence(raw["assigned"], ("at", "actor")):
        raise ValueError("Malformed caretaker assignment evidence")
    revoked = raw["revoked"]
    if status is RelationshipStatus.ACTIVE and revoked is not None:
        raise ValueError("An active relationship carries no revocation")
    if status is RelationshipStatus.REVOKED and (
        not _evidence(revoked, ("at", "actor", "basis")) or revoked["basis"] not in REVOCATION_BASES
    ):
        raise ValueError("Malformed caretaker revocation evidence")
    return CaretakerRelationship(
        key=key,
        subject_id=subject["id"],
        caretaker_id=caretaker,
        caretaker_role=raw["caretaker_role"],
        scopes=tuple(scopes),
        status=status,
        assigned=dict(raw["assigned"]),
        revoked=dict(revoked) if revoked is not None else None,
    )


def relationships(content: Mapping[str, Any]) -> list[CaretakerRelationship]:
    """Every caretaker relationship; raises ``ValueError`` if malformed or duplicated."""
    stored = content.get(SECTION_RELATIONSHIPS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_RELATIONSHIPS} must be a mapping")
    result = [_relationship(key, raw) for key, raw in stored.items()]
    pairs = [(r.subject_id, r.caretaker_id) for r in result if r.active]
    if len(pairs) != len(set(pairs)):
        raise ValueError("Two active relationships for the same caretaker and subject")
    return sorted(result, key=lambda r: (str(r.assigned["at"]), r.key))


def validate_content(content: Mapping[str, Any]) -> None:
    """Check the Person partition in full (fail closed, as for every household section)."""
    people_setup(content)
    relationships(content)


def setup_for(content: Mapping[str, Any], person_id: str) -> PersonSetup:
    """One Person's Setup; ``NO_SETUP`` (nothing designated) when none was saved."""
    return people_setup(content).get(person_id, NO_SETUP)


def inactive_reason(
    relationship: CaretakerRelationship,
    setups: Mapping[str, PersonSetup],
    exists: Any,
) -> CareInactiveReason | None:
    """Why an active relationship gives no caretaker standing now; None if it does.

    Checked live (DL-231 clause 5): a basis that is no longer valid is never preserved.
    ``exists(person_id)`` answers whether Home Assistant still has the Person.
    """
    if not exists(relationship.subject_id) or not exists(relationship.caretaker_id):
        return CareInactiveReason.PERSON_MISSING
    if not setups.get(relationship.subject_id, NO_SETUP).caretaker_required:
        return CareInactiveReason.CARE_NOT_REQUIRED
    caretaker = setups.get(relationship.caretaker_id, NO_SETUP)
    if not caretaker.has_household_role:
        return CareInactiveReason.CARETAKER_NOT_HOUSEHOLD
    if caretaker.caretaker_required:
        return CareInactiveReason.CARETAKER_REQUIRES_CARE
    return None


def apply_setup(
    content: dict[str, Any],
    *,
    person_id: str,
    changes: Mapping[str, Any],
    actor: str,
    at: str,
) -> PersonSetup:
    """Replace the named Person Setup attributes and record who changed them, and when."""
    if not changes or not set(changes) <= {"household_role", "minor", "requires_caretaker"}:
        raise PersonSetupError(ERR_INVALID)
    current = people_setup(content).get(person_id, NO_SETUP)
    merged = {
        "household_role": current.household_role,
        "minor": current.minor,
        "requires_caretaker": current.requires_caretaker,
        **changes,
    }
    try:
        updated = _setup(merged)
    except ValueError as err:
        raise PersonSetupError(ERR_INVALID) from err
    section = content.setdefault(SECTION_PEOPLE, {})
    section[person_id] = {**merged, "changed": {"at": at, "actor": actor}}
    return updated


def apply_assignment(
    content: dict[str, Any],
    *,
    subject_id: str,
    caretaker_id: str,
    scopes: Iterable[str],
    actor: str,
    at: str,
) -> str:
    """Assign a caretaker to a Person; returns the new relationship's key.

    The subject must require a caretaker; the caretaker must be another Person who holds
    the Household role and does not themself require a caretaker. Existence of both
    Persons in Home Assistant is checked by the caller, which reads them live.
    """
    chosen = list(dict.fromkeys(scopes))
    if not chosen or not all(scope in CARETAKER_SCOPES for scope in chosen):
        raise PersonSetupError(ERR_INVALID)
    if subject_id == caretaker_id:
        raise PersonSetupError(ERR_SELF_ASSIGNMENT)
    setups = people_setup(content)
    if not setups.get(subject_id, NO_SETUP).caretaker_required:
        raise PersonSetupError(ERR_CARE_NOT_REQUIRED)
    caretaker = setups.get(caretaker_id, NO_SETUP)
    if not caretaker.has_household_role:
        raise PersonSetupError(ERR_CARETAKER_NOT_HOUSEHOLD)
    if caretaker.caretaker_required:
        raise PersonSetupError(ERR_CARETAKER_REQUIRES_CARE)
    if any(
        r.active and r.subject_id == subject_id and r.caretaker_id == caretaker_id
        for r in relationships(content)
    ):
        raise PersonSetupError(ERR_ALREADY_ASSIGNED)
    key = f"{RELATIONSHIP_ID_PREFIX}{uuid.uuid4().hex}"
    content.setdefault(SECTION_RELATIONSHIPS, {})[key] = {
        "type": TYPE_CARETAKER_OF,
        "subject": {"kind": SUBJECT_PERSON, "id": subject_id},
        "caretaker": caretaker_id,
        "caretaker_role": HOUSEHOLD_ROLE,
        "scopes": chosen,
        "status": RelationshipStatus.ACTIVE.value,
        "assigned": {"at": at, "actor": actor},
        "revoked": None,
    }
    return key


def apply_revocation(
    content: dict[str, Any], *, key: str, actor: str, at: str, basis: str = BASIS_REVOKED
) -> None:
    """Revoke one relationship; every other relationship is left exactly as it was."""
    if basis not in REVOCATION_BASES:
        raise PersonSetupError(ERR_INVALID)
    current = next((r for r in relationships(content) if r.key == key), None)
    if current is None or not current.active:
        raise PersonSetupError(ERR_NO_RELATIONSHIP)
    stored = copy.deepcopy(content[SECTION_RELATIONSHIPS][key])
    stored["status"] = RelationshipStatus.REVOKED.value
    stored["revoked"] = {"at": at, "actor": actor, "basis": basis}
    content[SECTION_RELATIONSHIPS][key] = stored


def household_content(entry: Any) -> Mapping[str, Any] | None:
    """The last verified ``htbw.household`` content, or None when there is none."""
    stores = getattr(getattr(entry, "runtime_data", None), "stores", None)
    document = getattr(getattr(stores, "household", None), "document", None)
    if not isinstance(document, dict) or not isinstance(document.get("content"), dict):
        return None
    content: Mapping[str, Any] = document["content"]
    return content


def read_setup(entry: Any, person_id: str) -> PersonSetup | None:
    """One Person's Setup from the loaded configuration; None when it cannot be read."""
    content = household_content(entry)
    if content is None:
        return NO_SETUP
    try:
        return setup_for(content, person_id)
    except ValueError:
        return None
