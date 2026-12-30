"""DL-57 Delegated Access Grants for caretakers, in ``htbw.trust`` (WP-24, DL-233; #225).

A caretaker relationship records accountability only (DL-57, DL-232): acting for another
Person also needs a Delegated Access Grant naming its subject, grantee, specific
operations, scope, grant basis and its effective and revocation time (BW-REQ-1222). The
foundation contract holds every access-granting record in ``htbw.trust`` (DEC-08, DL-193),
so the grants live there, beside the consent records, and nowhere else.

.. code-block:: text

    {"grants": {"grant~<hex>": {
        "type": "delegated_access", "capability": "voice_identity",
        "subject": <native person id>, "grantee": <native person id of the caretaker>,
        "relationship": "relationship~<hex>", "basis": "caretaker_relationship",
        "operations": ["provide_consent", ...], "status": "active" | "revoked",
        "version": <opaque hex, new for every change>,
        "issued": {"at", "actor"}, "revoked": null | {"at", "actor", "basis"},
        "history": [{"event": "issued" | "changed" | "revoked", "at", "actor",
                     "operations", "version", "basis"}, ...]}}}

Rules this module enforces (pure; ``person_lifecycle.py`` commits them, DL-233):

- **Consent responsibility comes with the assignment** (DL-235, narrowing DL-233 clause
  1). Assigning a Person's caretaker issues a grant for exactly the Voice Identity
  consent operations (``CONSENT_OPERATIONS``: provide and withdraw consent), recorded as
  issued by the administrator who assigned them. Nothing else is granted by assignment,
  and only operations Core implements can be granted (``GRANTABLE_OPERATIONS``).
  Operations are never collapsed (DL-36): each is checked on its own.
- **One grant per relationship and capability.** The grant names the caretaker
  relationship it rests on. It is effective only while that relationship is active and
  gives standing (checked by the caller, live), so ending the relationship ends the grant
  at once even before its own revocation is recorded.
- **Changes append, nothing is rewritten.** Each change keeps a history event and a new
  version; removing every operation revokes the grant; a later grant is a new record.
  Revocation is immediate and prospective; earlier actions stay attributed to the grant
  valid at the time (DL-57).
- **Not recovered from configuration.** ``htbw.trust`` is not part of Place recovery, so a
  lost Store never brings a grant back (BW-REQ-2111).
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from .restore_state import paused

SECTION_GRANTS = "grants"
GRANT_ID_PREFIX = "grant~"
TYPE_DELEGATED_ACCESS = "delegated_access"
CAPABILITY_VOICE_IDENTITY = "voice_identity"
BASIS_CARETAKER_RELATIONSHIP = "caretaker_relationship"

# The Voice Identity operations DL-231 clause 5 names. Each is a separate permission.
OPERATION_PROVIDE_CONSENT = "provide_consent"
OPERATION_MANAGE_ENROLLMENT = "manage_enrollment"
OPERATION_WITHDRAW_CONSENT = "withdraw_consent"
OPERATION_REQUEST_VOICEPRINT_REMOVAL = "request_voiceprint_removal"
VOICE_IDENTITY_OPERATIONS = (
    OPERATION_PROVIDE_CONSENT,
    OPERATION_MANAGE_ENROLLMENT,
    OPERATION_WITHDRAW_CONSENT,
    OPERATION_REQUEST_VOICEPRINT_REMOVAL,
)
# The operations Core can carry out for a caretaker now. Enrollment (WP-22) and a
# caretaker's Voiceprint removal request are not built, so they are never granted as if
# they worked (DL-233 clause 4).
GRANTABLE_OPERATIONS = (OPERATION_PROVIDE_CONSENT, OPERATION_WITHDRAW_CONSENT)
# A Person's caretaker's ordinary consent responsibility (DL-235): assigning the caretaker
# grants exactly these, and nothing else. Enrolling uses the first, Delete the second (DL-263).
CONSENT_OPERATIONS = (OPERATION_PROVIDE_CONSENT, OPERATION_WITHDRAW_CONSENT)

REVOKED_BY_ADMINISTRATOR = "revoked"
REVOKED_RELATIONSHIP_ENDED = "relationship_ended"
REVOKED_PERSON_REMOVED = "person_removed"
# Revoked again after a restore: the revocation came after the backup (DL-190).
REVOKED_RESTORE_CHECK = "restore_check"
REVOCATION_BASES = (
    REVOKED_BY_ADMINISTRATOR,
    REVOKED_RELATIONSHIP_ENDED,
    REVOKED_PERSON_REMOVED,
    REVOKED_RESTORE_CHECK,
)

_FIELDS = {
    "type",
    "capability",
    "subject",
    "grantee",
    "relationship",
    "basis",
    "operations",
    "status",
    "version",
    "issued",
    "revoked",
    "history",
}


class GrantStatus(StrEnum):
    """Whether a grant is in force or was revoked."""

    ACTIVE = "active"
    REVOKED = "revoked"


class GrantError(Exception):
    """A grant change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


ERR_INVALID_OPERATIONS = "invalid_operations"


@dataclass(frozen=True, slots=True)
class DelegatedAccessGrant:
    """One stored grant, read-only."""

    key: str
    capability: str
    subject_id: str
    grantee_id: str
    relationship_id: str
    operations: tuple[str, ...]
    status: GrantStatus
    version: str
    issued: Mapping[str, Any]
    revoked: Mapping[str, Any] | None
    history: tuple[Mapping[str, Any], ...]

    @property
    def active(self) -> bool:
        """Whether the grant has not been revoked."""
        return self.status is GrantStatus.ACTIVE

    @property
    def changed_at(self) -> str:
        """When the grant was last issued, changed or revoked."""
        return str(self.history[-1]["at"])


def _evidence(raw: Any, fields: Iterable[str]) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == set(fields)
        and all(isinstance(raw[f], str) and raw[f] for f in fields)
    )


def _operations(raw: Any) -> tuple[str, ...]:
    if (
        not isinstance(raw, list)
        or not all(op in VOICE_IDENTITY_OPERATIONS for op in raw)
        or len(set(raw)) != len(raw)
    ):
        raise ValueError("Malformed grant operations")
    return tuple(raw)


def _grant(key: Any, raw: Any) -> DelegatedAccessGrant:
    if (
        not isinstance(key, str)
        or not key.startswith(GRANT_ID_PREFIX)
        or not isinstance(raw, dict)
        or set(raw) != _FIELDS
        or raw["type"] != TYPE_DELEGATED_ACCESS
        or raw["capability"] != CAPABILITY_VOICE_IDENTITY
        or raw["basis"] != BASIS_CARETAKER_RELATIONSHIP
    ):
        raise ValueError("Malformed delegated access grant")
    for field in ("subject", "grantee", "relationship", "version"):
        if not isinstance(raw[field], str) or not raw[field]:
            raise ValueError("Malformed delegated access grant")
    if raw["subject"] == raw["grantee"]:
        raise ValueError("A Person is never granted authority over themself")
    operations = _operations(raw["operations"])
    status = GrantStatus(raw["status"])
    if status is GrantStatus.ACTIVE and (not operations or raw["revoked"] is not None):
        raise ValueError("An active grant names an operation and no revocation")
    if status is GrantStatus.REVOKED and (
        not _evidence(raw["revoked"], ("at", "actor", "basis"))
        or raw["revoked"]["basis"] not in REVOCATION_BASES
    ):
        raise ValueError("Malformed grant revocation evidence")
    if not _evidence(raw["issued"], ("at", "actor")):
        raise ValueError("Malformed grant issuance evidence")
    history = raw["history"]
    if not (isinstance(history, list) and history and all(isinstance(e, dict) for e in history)):
        raise ValueError("Malformed grant history")
    return DelegatedAccessGrant(
        key=key,
        capability=raw["capability"],
        subject_id=raw["subject"],
        grantee_id=raw["grantee"],
        relationship_id=raw["relationship"],
        operations=operations,
        status=status,
        version=raw["version"],
        issued=dict(raw["issued"]),
        revoked=dict(raw["revoked"]) if raw["revoked"] is not None else None,
        history=tuple(history),
    )


def grants(content: Mapping[str, Any] | None) -> list[DelegatedAccessGrant]:
    """Every grant in ``htbw.trust`` content; raises ``ValueError`` if malformed or doubled."""
    section = (content or {}).get(SECTION_GRANTS, {})
    if not isinstance(section, dict):
        raise ValueError("Malformed grants section")
    result = [_grant(key, raw) for key, raw in section.items()]
    active = [(g.relationship_id, g.capability) for g in result if g.active]
    if len(active) != len(set(active)):
        raise ValueError("Two active grants for the same relationship and capability")
    return sorted(result, key=lambda g: (str(g.issued["at"]), g.key))


def active_grant(
    content: Mapping[str, Any] | None,
    relationship_id: str,
    capability: str = CAPABILITY_VOICE_IDENTITY,
) -> DelegatedAccessGrant | None:
    """The relationship's grant in force for ``capability``, if there is one."""
    return next(
        (
            g
            for g in grants(content)
            if g.active and g.relationship_id == relationship_id and g.capability == capability
        ),
        None,
    )


def current_grant(
    content: Mapping[str, Any] | None,
    *,
    relationship_id: str,
    subject_id: str,
    grantee_id: str,
    operation: str,
) -> DelegatedAccessGrant | None:
    """The grant that permits ``operation`` now, by this grantee for this subject, or None.

    The grant must rest on this relationship and name this subject, grantee and operation;
    whether the relationship itself still gives standing is the caller's check.
    """
    grant = active_grant(content, relationship_id)
    if (
        grant is None
        or grant.subject_id != subject_id
        or grant.grantee_id != grantee_id
        or operation not in grant.operations
        # Paused after a restore until the household decides (DL-190).
        or (grant.key, operation, relationship_id) in paused(content)
    ):
        return None
    return grant


def _chosen(operations: Iterable[str]) -> list[str]:
    chosen = list(dict.fromkeys(operations))
    if not all(op in GRANTABLE_OPERATIONS for op in chosen):
        raise GrantError(ERR_INVALID_OPERATIONS)
    # Stored in a fixed order, so a change is a change of set, never of ordering.
    return [op for op in GRANTABLE_OPERATIONS if op in chosen]


def _revoke(stored: dict[str, Any], *, actor: str, at: str, basis: str) -> None:
    version = uuid.uuid4().hex
    stored["status"] = GrantStatus.REVOKED.value
    stored["revoked"] = {"at": at, "actor": actor, "basis": basis}
    stored["version"] = version
    stored["history"] = [
        *stored["history"],
        {
            "event": "revoked",
            "at": at,
            "actor": actor,
            "operations": [],
            "version": version,
            "basis": basis,
        },
    ]


def end_operations(
    content: dict[str, Any], key: str, ended: Collection[str], *, actor: str, at: str
) -> None:
    """End these operations of one grant after a restore; with none left, revoke it."""
    stored = content[SECTION_GRANTS][key]
    left = [op for op in stored["operations"] if op not in ended]
    if not left:
        _revoke(stored, actor=actor, at=at, basis=REVOKED_RESTORE_CHECK)
        return
    apply_operations(
        content,
        relationship_id=stored["relationship"],
        subject_id=stored["subject"],
        grantee_id=stored["grantee"],
        operations=left,
        actor=actor,
        at=at,
    )


def apply_operations(
    content: dict[str, Any],
    *,
    relationship_id: str,
    subject_id: str,
    grantee_id: str,
    operations: Iterable[str],
    actor: str,
    at: str,
) -> str | None:
    """Set the operations a caretaker holds through one relationship; returns the grant key.

    Issues a grant, changes it, or, when no operation is left, revokes it (None). The same
    set again changes nothing. Only ``GRANTABLE_OPERATIONS`` can be granted.
    """
    chosen = _chosen(operations)
    if subject_id == grantee_id:
        raise GrantError(ERR_INVALID_OPERATIONS)
    current = active_grant(content, relationship_id)
    section = content.setdefault(SECTION_GRANTS, {})
    if current is not None and (current.subject_id, current.grantee_id) != (subject_id, grantee_id):
        raise GrantError(ERR_INVALID_OPERATIONS)
    if current is None:
        if not chosen:
            return None
        key = f"{GRANT_ID_PREFIX}{uuid.uuid4().hex}"
        version = uuid.uuid4().hex
        section[key] = {
            "type": TYPE_DELEGATED_ACCESS,
            "capability": CAPABILITY_VOICE_IDENTITY,
            "subject": subject_id,
            "grantee": grantee_id,
            "relationship": relationship_id,
            "basis": BASIS_CARETAKER_RELATIONSHIP,
            "operations": chosen,
            "status": GrantStatus.ACTIVE.value,
            "version": version,
            "issued": {"at": at, "actor": actor},
            "revoked": None,
            "history": [
                {
                    "event": "issued",
                    "at": at,
                    "actor": actor,
                    "operations": list(chosen),
                    "version": version,
                    "basis": BASIS_CARETAKER_RELATIONSHIP,
                }
            ],
        }
        return key
    if list(current.operations) == chosen:
        return current.key
    stored = copy.deepcopy(section[current.key])
    if not chosen:
        _revoke(stored, actor=actor, at=at, basis=REVOKED_BY_ADMINISTRATOR)
        section[current.key] = stored
        return None
    version = uuid.uuid4().hex
    stored["operations"] = chosen
    stored["version"] = version
    stored["history"] = [
        *stored["history"],
        {
            "event": "changed",
            "at": at,
            "actor": actor,
            "operations": list(chosen),
            "version": version,
            "basis": BASIS_CARETAKER_RELATIONSHIP,
        },
    ]
    section[current.key] = stored
    return current.key


def apply_relationship_ended(
    content: dict[str, Any],
    *,
    relationship_ids: Iterable[str],
    actor: str,
    at: str,
    basis: str = REVOKED_RELATIONSHIP_ENDED,
) -> list[str]:
    """Revoke every grant in force that rests on one of these relationships; returns keys."""
    if basis not in REVOCATION_BASES:
        raise GrantError(ERR_INVALID_OPERATIONS)
    ended = set(relationship_ids)
    revoked: list[str] = []
    section = content.get(SECTION_GRANTS, {})
    for grant in grants(content):
        if grant.active and grant.relationship_id in ended:
            stored = copy.deepcopy(section[grant.key])
            _revoke(stored, actor=actor, at=at, basis=basis)
            section[grant.key] = stored
            revoked.append(grant.key)
    return revoked
