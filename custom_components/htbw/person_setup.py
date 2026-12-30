"""Person Setup attributes and caretaker relationships (WP-21, CAP-021; DL-231 to DL-234; #225).

BehavesWell's extended Person configuration, held in the Person partition of
``htbw.household`` (foundation-contract.md, *People boundary*: "Person Setup | Household
(Person partition) | Admin"). Home Assistant's own Person record is never changed: every
record here is keyed by the native ``person_id`` only, and names are always read live.

.. code-block:: text

    {"people": {"<person_id>": {
        "household_role": "household" | null, "minor": bool, "requires_caretaker": bool,
        "changed": {"at", "actor"}}},
     "relationships": {"relationship~<hex>": {
        "type": "caretaker_of",
        "subject": {"kind": "person" | "animal" | "asset", "id": "<subject id>"},
        "caretaker": "<person_id>", "caretaker_role": "<role id>" | null,
        "scopes": ["voice_identity"] | [], "status": "active" | "revoked",
        "assigned": {"at", "actor"}, "revoked": null | {"at", "actor", "basis"}}}}

Rules this module enforces (pure; ``person_lifecycle.py`` commits them, DL-231 as corrected
by DL-232):

- **Explicit designations only.** Role and Minor are set by an administrator and never
  inferred from a name, a date of birth, a voice, identity evidence or Home Assistant
  permissions. A designation is household configuration, never a legal determination
  (DL-57). A Person holds at most one role, chosen from the household's own Role
  registry (``household_roles.py``, DL-235): any active role, referenced by its stable
  identifier. A Person with no role saved has the Guest role (DL-237).
- **Caretaker eligibility is the role's** (DL-237). A caretaker of a Person holds a role
  the household has made caretaker-eligible in Entire Home > Setup (``household_roles``), and
  is not a Minor. It is checked live: when the role stops being eligible, or the Person's
  role changes to one that is not, the assignment gives no standing at once, and nothing
  is deleted, transferred or withdrawn. ``caretaker_role`` records the role held when the
  assignment was made, as evidence.
- **Caretaker-managed consent is derived** (DL-234). A Person's Voice Identity consent is
  caretaker-managed while they are a Minor or have at least one active caretaker
  assignment (``caretaker_managed``): the assignment itself says the Person has a
  caretaker, with no separate Needs a Caretaker step. The earlier stored
  ``requires_caretaker`` mark is still honoured, so nothing loosens by itself, and can
  only be cleared, never set again.
- **Relationship is not authority.** A ``caretaker_of`` record names the subject, the
  caretaker, the caretaker's Household role, the capability scopes and its assignment and
  revocation evidence. It grants nothing by itself: acting for the subject also needs a
  current DL-57 Delegated Access Grant (``htbw.trust``). Assigning a Person's caretaker
  issues that grant for the Voice Identity consent operations at the same time (DL-235),
  so the assignment is what makes the caretaker responsible for the Person's consent.
- **Caretaker is a relationship, not a flag** (DL-232 clause 1). A Person is a caretaker
  exactly while they hold at least one active assignment for a Person, an animal or an
  asset (``caretaker_assignments``); nothing else records it, and it ends with their last
  active assignment.
- **Receiving and providing care** (DL-232 clause 2). Receiving care never bars a Person
  from caretaker assignments of their own and never implies incapacity. The one exception
  is the Owner's (DL-234): a Minor is not a caretaker of another Person; animals and
  assets are not restricted. Only an assignment for a Person, with the Voice Identity
  scope, ever bears on that Person's consent; responsibility for an animal or an asset
  never does.
- **Many caretakers, revoked one at a time.** No single-caretaker limit (DL-71); a
  revocation ends that relationship's future authority only and keeps its record. It
  never changes the subject's consent (DL-232 clause 3).
- **Valid references only.** Stable identifiers, never display names; a Person is never
  their own caretaker; a caretaker of a Person holds the Household role (DL-231 clause 3)
  and is not a Minor (DL-234).
  Animal and asset assignments are owned by Stewardship (BW-REQ-0413): this record format
  carries them, but nothing in Core creates them yet.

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

from .household_roles import (
    GUEST_ROLE,
    SECTION_ROLES,
    caretaker_eligible_roles,
    role_registry,
)

SECTION_PEOPLE = "people"
SECTION_RELATIONSHIPS = "relationships"
# The household's Role registry is validated with the Person partition it serves (DL-235).
SECTIONS = (SECTION_PEOPLE, SECTION_RELATIONSHIPS, SECTION_ROLES)
RELATIONSHIP_ID_PREFIX = "relationship~"
TYPE_CARETAKER_OF = "caretaker_of"
SUBJECT_PERSON = "person"
SUBJECT_ANIMAL = "animal"
SUBJECT_ASSET = "asset"
SUBJECT_KINDS = (SUBJECT_PERSON, SUBJECT_ANIMAL, SUBJECT_ASSET)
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
    CARETAKER_ROLE_NOT_ELIGIBLE = "caretaker_role_not_eligible"
    CARETAKER_MINOR = "caretaker_minor"


class PersonSetupError(Exception):
    """A Person Setup or caretaker change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


ERR_INVALID = "invalid_setup"
ERR_SELF_ASSIGNMENT = "self_assignment"
ERR_CARETAKER_ROLE_NOT_ELIGIBLE = "caretaker_role_not_eligible"
ERR_CARETAKER_MINOR = "caretaker_minor"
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
        """Designated as needing a caretaker: a Minor, or the earlier stored mark.

        Whether consent is caretaker-managed also counts active caretaker assignments;
        use ``caretaker_managed`` for that (DL-234).
        """
        return self.minor or self.requires_caretaker

    @property
    def effective_role(self) -> str:
        """The role the Person holds: the saved one, or Guest when none is saved (DL-237)."""
        return self.household_role or GUEST_ROLE


NO_SETUP = PersonSetup()


@dataclass(frozen=True, slots=True)
class CaretakerRelationship:
    """One ``caretaker_of`` record: accountability and scope, never authority by itself."""

    key: str
    subject_id: str
    caretaker_id: str
    caretaker_role: str | None
    scopes: tuple[str, ...]
    status: RelationshipStatus
    assigned: Mapping[str, Any]
    revoked: Mapping[str, Any] | None
    subject_kind: str = SUBJECT_PERSON

    @property
    def active(self) -> bool:
        """Whether the relationship has not been revoked."""
        return self.status is RelationshipStatus.ACTIVE

    @property
    def for_person(self) -> bool:
        """Whether the subject is a Person (only these bear on a Person's consent)."""
        return self.subject_kind == SUBJECT_PERSON


def _evidence(raw: Any, fields: Iterable[str]) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == set(fields)
        and all(isinstance(raw[f], str) and raw[f] for f in fields)
    )


def _setup(raw: Any, roles: Iterable[str]) -> PersonSetup:
    if not isinstance(raw, dict) or not set(raw) <= _SETUP_FIELDS:
        raise ValueError("Malformed Person Setup")
    role = raw.get("household_role")
    minor = raw.get("minor", False)
    requires = raw.get("requires_caretaker", False)
    if role is not None and role not in roles:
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
    # A Person holds a role of the household's registry (DL-235): never a retired one,
    # because a role is retired only while nobody holds it.
    roles = {r.role_id for r in role_registry(content).values() if r.active}
    result: dict[str, PersonSetup] = {}
    for person_id, raw in stored.items():
        if not isinstance(person_id, str) or not person_id:
            raise ValueError("Malformed Person identifier")
        result[person_id] = _setup(raw, roles)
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
        or subject["kind"] not in SUBJECT_KINDS
        or not isinstance(subject["id"], str)
        or not subject["id"]
    ):
        raise ValueError("Malformed caretaker relationship subject")
    caretaker = raw["caretaker"]
    scopes = raw["scopes"]
    for_person = subject["kind"] == SUBJECT_PERSON
    if (
        not isinstance(caretaker, str)
        or not caretaker
        or (for_person and caretaker == subject["id"])
        or not isinstance(scopes, list)
        or not all(scope in CARETAKER_SCOPES for scope in scopes)
        or len(set(scopes)) != len(scopes)
    ):
        raise ValueError("Malformed caretaker relationship")
    # A caretaker of a Person records the role they held and a capability scope (DL-231,
    # DL-237); an animal or asset assignment carries neither until Stewardship defines them.
    role = raw["caretaker_role"]
    if for_person and (not isinstance(role, str) or not role or not scopes):
        raise ValueError("Malformed caretaker relationship")
    if not for_person and (raw["caretaker_role"] is not None or scopes):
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
        subject_kind=subject["kind"],
    )


def relationships(content: Mapping[str, Any]) -> list[CaretakerRelationship]:
    """Every caretaker relationship; raises ``ValueError`` if malformed or duplicated."""
    stored = content.get(SECTION_RELATIONSHIPS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_RELATIONSHIPS} must be a mapping")
    result = [_relationship(key, raw) for key, raw in stored.items()]
    pairs = [(r.subject_kind, r.subject_id, r.caretaker_id) for r in result if r.active]
    if len(pairs) != len(set(pairs)):
        raise ValueError("Two active relationships for the same caretaker and subject")
    return sorted(result, key=lambda r: (str(r.assigned["at"]), r.key))


def validate_content(content: Mapping[str, Any]) -> None:
    """Check the Person partition and the Role registry in full (fail closed)."""
    role_registry(content)
    people_setup(content)
    relationships(content)


def setup_for(content: Mapping[str, Any], person_id: str) -> PersonSetup:
    """One Person's Setup; ``NO_SETUP`` (nothing designated) when none was saved."""
    return people_setup(content).get(person_id, NO_SETUP)


def caretaker_assignments(
    records: Iterable[CaretakerRelationship], person_id: str
) -> list[CaretakerRelationship]:
    """The Person's active caretaker assignments; they are a caretaker while any exist.

    Derived from the relationship records alone (DL-232 clause 1): there is no stored
    caretaker flag, and Household membership or a designation never makes one.
    """
    return [r for r in records if r.active and r.caretaker_id == person_id]


def is_caretaker(records: Iterable[CaretakerRelationship], person_id: str) -> bool:
    """Whether the Person holds at least one active caretaker assignment now."""
    return bool(caretaker_assignments(records, person_id))


def has_caretaker(records: Iterable[CaretakerRelationship], person_id: str) -> bool:
    """Whether at least one active caretaker assignment is for this Person."""
    return any(r.active and r.for_person and r.subject_id == person_id for r in records)


def caretaker_managed(
    setups: Mapping[str, PersonSetup], records: Iterable[CaretakerRelationship], person_id: str
) -> bool:
    """Whether the Person's Voice Identity consent is managed by a caretaker (DL-234).

    True for a Minor, for a Person with an active caretaker assignment, and for the
    earlier stored Needs a Caretaker mark. Such a Person does not give or decline consent
    alone; their own withdrawal stays available (DL-231).
    """
    return setups.get(person_id, NO_SETUP).caretaker_required or has_caretaker(records, person_id)


def looked_after(
    setups: Mapping[str, PersonSetup], records: Iterable[CaretakerRelationship], person_id: str
) -> bool:
    """Whether a caretaker, or an administrator, does this Person's page for them (DL-264).

    True with an active caretaker assignment or the earlier stored mark. A Minor nobody
    looks after does their own page, though never their own consent (``caretaker_managed``).
    """
    return setups.get(person_id, NO_SETUP).requires_caretaker or has_caretaker(records, person_id)


def inactive_reason(
    relationship: CaretakerRelationship,
    setups: Mapping[str, PersonSetup],
    exists: Any,
    eligible_roles: frozenset[str],
) -> CareInactiveReason | None:
    """Why an active relationship gives no caretaker standing now; None if it does.

    Checked live (DL-231 clause 7): a basis that is no longer valid is never preserved.
    ``exists(person_id)`` answers whether Home Assistant still has the Person;
    ``eligible_roles`` are the caretaker-eligible roles now (``caretaker_eligible_roles``).
    A caretaker of a Person needs such a role and must not be a Minor (DL-234, DL-237); whether they
    otherwise receive care does not matter (DL-232 clause 2). The relationship itself
    says the subject has a caretaker (DL-234). For an animal or asset subject, only the
    caretaker's existence is checked here; Stewardship owns the rest.
    """
    if not exists(relationship.caretaker_id) or (
        relationship.for_person and not exists(relationship.subject_id)
    ):
        return CareInactiveReason.PERSON_MISSING
    if not relationship.for_person:
        return None
    caretaker = setups.get(relationship.caretaker_id, NO_SETUP)
    if caretaker.effective_role not in eligible_roles:
        return CareInactiveReason.CARETAKER_ROLE_NOT_ELIGIBLE
    if caretaker.minor:
        return CareInactiveReason.CARETAKER_MINOR
    return None


def apply_setup(
    content: dict[str, Any],
    *,
    person_id: str,
    changes: Mapping[str, Any],
    actor: str,
    at: str,
) -> PersonSetup:
    """Replace the named Person Setup attributes and record who changed them, and when.

    The earlier Needs a Caretaker mark can only be cleared, never set (DL-234): assigning
    a caretaker is what says a Person has one.
    """
    if not changes or not set(changes) <= {"household_role", "minor", "requires_caretaker"}:
        raise PersonSetupError(ERR_INVALID)
    if changes.get("requires_caretaker", False) is not False:
        raise PersonSetupError(ERR_INVALID)
    current = people_setup(content).get(person_id, NO_SETUP)
    merged = {
        "household_role": current.household_role,
        "minor": current.minor,
        "requires_caretaker": current.requires_caretaker,
        **changes,
    }
    roles = {r.role_id for r in role_registry(content).values() if r.active}
    try:
        updated = _setup(merged, roles)
    except ValueError as err:
        raise PersonSetupError(ERR_INVALID) from err
    section = content.setdefault(SECTION_PEOPLE, {})
    section[person_id] = {**merged, "changed": {"at": at, "actor": actor}}
    return updated


def clear_setup(content: dict[str, Any], person_id: str) -> None:
    """Return a Person's Role and designations to unconfigured (DL-228)."""
    people_setup(content)
    content.get(SECTION_PEOPLE, {}).pop(person_id, None)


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

    Choosing the caretaker is what says the Person has one (DL-234): no separate
    designation is needed first. The caretaker must be another Person whose role is
    caretaker-eligible and who is not a Minor (DL-234, DL-237); whether they otherwise
    receive care does not matter (DL-232 clause 2). Existence of both Persons in Home
    Assistant is checked by the caller, which reads them live.
    """
    chosen = list(dict.fromkeys(scopes))
    if not chosen or not all(scope in CARETAKER_SCOPES for scope in chosen):
        raise PersonSetupError(ERR_INVALID)
    if subject_id == caretaker_id:
        raise PersonSetupError(ERR_SELF_ASSIGNMENT)
    try:
        caretaker = people_setup(content).get(caretaker_id, NO_SETUP)
        eligible = caretaker_eligible_roles(content)
    except ValueError as err:
        raise PersonSetupError(ERR_INVALID) from err
    if caretaker.effective_role not in eligible:
        raise PersonSetupError(ERR_CARETAKER_ROLE_NOT_ELIGIBLE)
    if caretaker.minor:
        raise PersonSetupError(ERR_CARETAKER_MINOR)
    if any(
        r.active and r.for_person and r.subject_id == subject_id and r.caretaker_id == caretaker_id
        for r in relationships(content)
    ):
        raise PersonSetupError(ERR_ALREADY_ASSIGNED)
    key = f"{RELATIONSHIP_ID_PREFIX}{uuid.uuid4().hex}"
    content.setdefault(SECTION_RELATIONSHIPS, {})[key] = {
        "type": TYPE_CARETAKER_OF,
        "subject": {"kind": SUBJECT_PERSON, "id": subject_id},
        "caretaker": caretaker_id,
        "caretaker_role": caretaker.effective_role,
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
