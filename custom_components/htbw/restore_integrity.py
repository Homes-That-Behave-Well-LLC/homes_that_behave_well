"""What a restored backup may not bring back: the pure rules (DL-188 to DL-190; WP-24, #251).

operational-trust-contract.md, *Authorization restore integrity*. Nothing here performs I/O
or knows Home Assistant; ``restore_check`` does the reading, writing and reporting.

- **The integrity section** of ``htbw.trust`` holds the lineage, the head (an opaque version of
  the records as last changed), the restore marker while a backup is being made, the entries
  still to be appended to the revocation reference, and what a restore left for review.
- **The revocation reference** is an append-only log on the household's Connected Storage, which
  no Home Assistant restore replaces. Each entry is authenticated and chained to the one before.
  It names revocations, never grants, and holds identifiers only.
- **Order is the log's own order.** A restored record is placed by the last entry both sides
  know; times are kept for display and never compared (DL-104).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .consent import ConsentState
from .consent import records as consent_records
from .delegated_access import grants
from .function_permissions import OPERATIONS, SECTION_FUNCTION_PERMISSIONS, function_permissions
from .person_connections import connections
from .restore_state import (
    FUNCTION_RECORD_PREFIX,
    SECTION_INTEGRITY,
    AuthorizationKey,
    integrity,
)

KIND_HEADER = "header"
KIND_HEAD = "head"
KIND_REVOCATION = "revocation"
KIND_NARROWING = "narrowing"
KIND_BACKUP = "backup"

NARROWED_VOICE_IDENTITY = "voice_identity_disabled"
NARROWED_RETENTION = "recording_retention_delete"

SOURCE_VOICE = "voice_identity"
PURPOSE_CONNECTION = "use"

_CHAIN_START = "0" * 64


class Coverage(StrEnum):
    """What the reference could say about a restore."""

    COMPLETE = "complete"
    NONE = "none"  # no reference: no Connected Storage, or no file there
    FOREIGN = "foreign"  # written by another installation
    UNTRUSTWORTHY = "untrustworthy"  # it fails its integrity check
    UNPLACED = "unplaced"  # intact, but the restored record cannot be placed in it


class ReviewState(StrEnum):
    """Why one restored authorization is paused."""

    CONTRADICTORY = "contradictory"
    UNTRUSTWORTHY = "untrustworthy"


@dataclass(frozen=True, slots=True)
class Reference:
    """The revocation reference as read. ``intact`` is False if any check failed."""

    lineage: str | None
    entries: tuple[dict[str, Any], ...]
    intact: bool


@dataclass(frozen=True, slots=True)
class Comparison:
    """What a comparison established; ``restored`` is False when nothing was rolled back."""

    restored: bool
    coverage: Coverage
    revoked: tuple[dict[str, Any], ...] = ()
    paused: tuple[tuple[ReviewState, dict[str, Any]], ...] = ()
    narrowed: frozenset[str] = field(default_factory=frozenset)


# --- The reference --------------------------------------------------------------------------


def _mac(key: str, previous: str, entry: Mapping[str, Any]) -> str:
    body = json.dumps(
        {k: v for k, v in entry.items() if k != "mac"}, sort_keys=True, separators=(",", ":")
    )
    return hmac.new(key.encode(), f"{previous}{body}".encode(), hashlib.sha256).hexdigest()


def extend(
    key: str, lineage: str, existing: Iterable[Mapping[str, Any]], new: Iterable[Mapping[str, Any]]
) -> bytes:
    """The whole log with ``new`` appended, each entry numbered and chained.

    ``existing`` is every signed entry already there, the header first; with none, a header
    starts the log. Signed entries are written back exactly as they were.
    """
    lines = [dict(e) for e in existing]
    pending = [dict(e) for e in new]
    if not lines:
        pending.insert(0, {"kind": KIND_HEADER, "id": lineage, "lineage": lineage})
    previous = lines[-1]["mac"] if lines else _CHAIN_START
    for entry in pending:
        entry["seq"] = len(lines)
        entry["mac"] = previous = _mac(key, previous, entry)
        lines.append(entry)
    return "".join(json.dumps(e, sort_keys=True) + "\n" for e in lines).encode()


def parse(data: bytes, key: str) -> Reference:
    """Read a log and check every entry. A log that fails is still read, never trusted."""
    entries: list[dict[str, Any]] = []
    intact = True
    previous = _CHAIN_START
    for line in data.decode("utf-8", "replace").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if not isinstance(entry, dict):
            intact = False
            continue
        mac = entry.get("mac")
        if (
            not isinstance(mac, str)
            or entry.get("seq") != len(entries)
            or not isinstance(entry.get("id"), str)
            or not hmac.compare_digest(mac.encode(), _mac(key, previous, entry).encode())
        ):
            intact = False
        previous = mac if isinstance(mac, str) else ""
        entries.append(entry)
    header = entries[0] if entries and entries[0].get("kind") == KIND_HEADER else None
    lineage = header.get("lineage") if header is not None else None
    return Reference(
        lineage if isinstance(lineage, str) else None,
        tuple(entries),
        intact and header is not None,
    )


# --- The integrity section ------------------------------------------------------------------


def _section(content: dict[str, Any]) -> dict[str, Any]:
    section = content.get(SECTION_INTEGRITY)
    if not isinstance(section, dict):
        section = {
            "lineage": uuid.uuid4().hex,
            "head": uuid.uuid4().hex,
            "since": None,
            "anchor": None,
            "outbox": [],
            "backup": None,
            "review": [],
            "confirm": [],
            "notice": None,
            "checks": [],
        }
        content[SECTION_INTEGRITY] = section
    return section


def _entry(kind: str, **fields: Any) -> dict[str, Any]:
    return {"kind": kind, "id": uuid.uuid4().hex, **fields}


def head_entry(section: Mapping[str, Any]) -> dict[str, Any]:
    """The current head, as the reference records it."""
    return _entry(KIND_HEAD, head=section["head"])


def _settle(section: dict[str, Any], anchor: str | None) -> None:
    """Drop the waiting entries now known to be in the reference, up to ``anchor``."""
    ids = [e["id"] for e in section["outbox"]]
    if anchor is None:
        return
    if anchor in ids:
        section["outbox"] = section["outbox"][ids.index(anchor) + 1 :]
        section["anchor"] = anchor
    elif not ids:
        section["anchor"] = anchor


def active_authorizations(content: Mapping[str, Any]) -> dict[AuthorizationKey, dict[str, Any]]:
    """Every authorization in force, by stable identity; ``ValueError`` if malformed."""
    result: dict[AuthorizationKey, dict[str, Any]] = {}
    for record in consent_records(content):
        if record.state is ConsentState.GRANTED:
            result[(record.key, record.purpose, SOURCE_VOICE)] = {
                "person": record.person_id,
                "version": record.version,
            }
    for grant in grants(content):
        if grant.active:
            for operation in grant.operations:
                result[(grant.key, operation, grant.relationship_id)] = {
                    "person": grant.subject_id,
                    "version": grant.version,
                }
    for connection in connections(content):
        if connection.active:
            result[(connection.key, PURPOSE_CONNECTION, connection.capability)] = {
                "person": connection.person_id,
                "version": connection.version,
            }
    for function, permission in function_permissions(content).items():
        for operation in OPERATIONS:
            for role in permission.roles(operation):
                result[(f"{FUNCTION_RECORD_PREFIX}{function}", operation, role)] = {
                    "person": None,
                    "version": None,
                }
    return result


def _version_and_actor(content: Mapping[str, Any], record: str) -> tuple[str | None, str]:
    """The record's version after its revocation, and the class of who acted (never who)."""
    for consent in consent_records(content):
        if consent.key == record:
            return consent.version, str(consent.decided_by["acting"])
    for grant in grants(content):
        if grant.key == record:
            basis = grant.history[-1].get("basis")
            return grant.version, "system" if basis == "person_removed" else "administrator"
    for connection in connections(content):
        if connection.key == record:
            return connection.version, "household"
    return None, "administrator"


def _revocation(
    content: Mapping[str, Any], key: AuthorizationKey, held: Mapping[str, Any], at: str
) -> dict[str, Any]:
    record, purpose, source = key
    version, actor = _version_and_actor(content, record)
    return _entry(
        KIND_REVOCATION,
        record=record,
        purpose=purpose,
        source=source,
        person=held["person"],
        revoked_version=held["version"],
        version=version,
        actor=actor,
        at=at,
    )


def record_change(
    before: Mapping[str, Any],
    content: dict[str, Any],
    *,
    referenced: bool,
    anchor: str | None,
    at: str,
    narrowed: Iterable[str] = (),
) -> None:
    """Give a changed record its new head, and queue what the reference must be told.

    Runs inside the write of every change to ``htbw.trust``, so the queue is saved with the
    change it describes. ``referenced`` is whether the household has Connected Storage;
    without it there is no reference and nothing waits. ``anchor`` is the last entry known to
    be in the reference.
    """
    narrowings = [_entry(KIND_NARROWING, setting=name, at=at) for name in narrowed]
    rest = {k: v for k, v in content.items() if k != SECTION_INTEGRITY}
    if not narrowings and rest == {k: v for k, v in before.items() if k != SECTION_INTEGRITY}:
        return
    held, still = active_authorizations(before), active_authorizations(content)
    section = _section(content)
    _settle(section, anchor)
    if not section["outbox"]:
        section["since"] = section["head"]
    section["head"] = uuid.uuid4().hex
    if not referenced:
        section["outbox"] = []
        return
    section["outbox"] += [
        *(_revocation(content, key, held[key], at) for key in held if key not in still),
        *narrowings,
        head_entry(section),
    ]


def mark_backup(content: dict[str, Any], *, referenced: bool, anchor: str | None, at: str) -> None:
    """Mark these exact records as being captured into a backup."""
    section = _section(content)
    _settle(section, anchor)
    if not section["outbox"]:
        section["since"] = section["head"]
    entry = _entry(KIND_BACKUP, head=section["head"])
    section["backup"] = {"nonce": entry["id"], "at": at}
    if referenced:
        section["outbox"].append(entry)


def clear_backup(content: dict[str, Any]) -> None:
    """The backup is done, or a comparison settled it: the marker goes."""
    if isinstance(content.get(SECTION_INTEGRITY), dict):
        content[SECTION_INTEGRITY]["backup"] = None


def opening_entries(content: Mapping[str, Any], at: str) -> list[dict[str, Any]]:
    """What a new reference starts with: every revocation the current records still show.

    So a reference started late, or again after one was lost, can still name what an older
    backup would bring back.
    """
    active = active_authorizations(content)
    ended: dict[AuthorizationKey, dict[str, Any]] = {}
    for consent in consent_records(content):
        ended[(consent.key, consent.purpose, SOURCE_VOICE)] = {
            "person": consent.person_id,
            "version": None,
        }
    for grant in grants(content):
        for event in grant.history:
            for operation in event.get("operations", []):
                ended[(grant.key, operation, grant.relationship_id)] = {
                    "person": grant.subject_id,
                    "version": None,
                }
    for connection in connections(content):
        ended[(connection.key, PURPOSE_CONNECTION, connection.capability)] = {
            "person": connection.person_id,
            "version": None,
        }
    for function in function_permissions(content):
        raw = content[SECTION_FUNCTION_PERMISSIONS].get(function, {"history": []})
        for event in raw["history"]:
            for operation in OPERATIONS:
                for role in event[operation]:
                    ended[(f"{FUNCTION_RECORD_PREFIX}{function}", operation, role)] = {
                        "person": None,
                        "version": None,
                    }
    waiting = {
        (e["record"], e["purpose"], e["source"])
        for e in integrity(content).get("outbox", [])
        if e["kind"] == KIND_REVOCATION
    }
    return [
        _revocation(content, key, held, at)
        for key, held in ended.items()
        if key not in active and key not in waiting and _was_granted(content, key)
    ]


def _was_granted(content: Mapping[str, Any], key: AuthorizationKey) -> bool:
    """A declined consent was never an authorization, so it is not a revocation."""
    return all(
        r.key != key[0] or r.state is ConsentState.WITHDRAWN for r in consent_records(content)
    )


# --- The comparison -------------------------------------------------------------------------


def _key(entry: Mapping[str, Any]) -> AuthorizationKey:
    return (str(entry.get("record")), str(entry.get("purpose")), str(entry.get("source")))


def _contradicts(
    active: Mapping[AuthorizationKey, Mapping[str, Any]], entry: Mapping[str, Any]
) -> bool:
    """The entry names a record in force, but says it is somebody else's or something else."""
    record, purpose, source = _key(entry)
    if record.startswith(FUNCTION_RECORD_PREFIX):
        return False  # Many roles share the record: another role is another authorization.
    held = active.get((record, purpose, source))
    if held is not None:
        return bool(held["person"] != entry.get("person"))
    return any(
        key[0] == record and (key[1] == purpose or value["person"] != entry.get("person"))
        for key, value in active.items()
    )


def _position(section: Mapping[str, Any], entries: tuple[dict[str, Any], ...]) -> int | None:
    """Where the loaded records stand in the log: after the last entry both sides know."""
    known = {section.get("anchor"), *(e["id"] for e in section.get("outbox", []))}
    heads = {section.get("head"), section.get("since")} - {None}
    found = [
        index
        for index, e in enumerate(entries)
        if e["id"] in known or (e["kind"] == KIND_HEAD and e.get("head") in heads)
    ]
    return found[-1] if found else None


def compare(content: Mapping[str, Any], reference: Reference | None) -> Comparison:
    """Compare the loaded records with the reference (contract, *Knowledge-aware restoration*).

    Raises ``ValueError`` for malformed records: the caller keeps them unused.
    """
    section = integrity(content)
    marked = section.get("backup") is not None
    active = active_authorizations(content)
    lineage = section.get("lineage")
    if reference is None:
        return Comparison(marked, Coverage.NONE)
    named: dict[AuthorizationKey, dict[str, Any]] = {}
    if reference.lineage is not None and reference.lineage != lineage:
        # Records with authorizations but no lineage, beside a reference, are from a backup
        # made before this protection existed. What the reference names is then paused.
        if not marked and (lineage is not None or not active):
            return Comparison(False, Coverage.FOREIGN)
        later, coverage = reference.entries, Coverage.FOREIGN
    elif not reference.intact:
        if not marked:
            return Comparison(False, Coverage.UNTRUSTWORTHY)
        later, coverage = reference.entries, Coverage.UNTRUSTWORTHY
    elif (position := _position(section, reference.entries)) is None:
        later, coverage = reference.entries, Coverage.UNPLACED
    else:
        later, coverage = reference.entries[position + 1 :], Coverage.COMPLETE
        if all(e["kind"] == KIND_BACKUP for e in later):
            return Comparison(False, coverage)
    for entry in later:
        if entry.get("kind") == KIND_REVOCATION:
            named[_key(entry)] = entry
    if coverage is not Coverage.COMPLETE:
        # The order is unknown, so nothing is called a later revocation: what the entries
        # name is paused for review. Household settings are not authorizations; they stay.
        return Comparison(
            True,
            coverage,
            paused=tuple(
                (ReviewState.UNTRUSTWORTHY, e)
                for k, e in named.items()
                if k in active or _contradicts(active, e)
            ),
        )
    return Comparison(
        True,
        coverage,
        revoked=tuple(e for k, e in named.items() if k in active and not _contradicts(active, e)),
        paused=tuple(
            (ReviewState.CONTRADICTORY, e) for e in named.values() if _contradicts(active, e)
        ),
        narrowed=frozenset(str(e.get("setting")) for e in later if e.get("kind") == KIND_NARROWING),
    )


def settle_comparison(
    content: dict[str, Any],
    comparison: Comparison,
    reference: Reference | None,
    *,
    at: str,
    continued: bool = False,
) -> None:
    """Record a comparison's outcome in the integrity section (contract, *Reconciliation gate*).

    Run after the revocations it found were applied to ``content``, in the same write.
    """
    section = _section(content)
    marker = section["backup"]
    section["backup"] = None
    if reference is not None and comparison.coverage in (Coverage.COMPLETE, Coverage.UNPLACED):
        present = {e["id"] for e in reference.entries}
        section["outbox"] = [e for e in section["outbox"] if e["id"] not in present]
        section["anchor"] = reference.entries[-1]["id"]
    if not comparison.restored:
        return
    active = active_authorizations(content)
    waiting = {_key(item) for item in section["review"]}
    for state, entry in comparison.paused:
        # The authorization the entry names; if they disagree, everything in its record.
        whole = state is ReviewState.CONTRADICTORY or _key(entry) not in active
        for key in active:
            if key not in waiting and (
                key == _key(entry)
                or (
                    whole
                    and key[0] == entry.get("record")
                    and not key[0].startswith(FUNCTION_RECORD_PREFIX)
                )
            ):
                waiting.add(key)
                section["review"].append(
                    {
                        "record": key[0],
                        "purpose": key[1],
                        "source": key[2],
                        "state": state.value,
                        "entry": entry.get("id"),
                    }
                )
    # Restored consent alone never permits a new Voiceprint (DL-190): it is confirmed anew.
    section["confirm"] = sorted(key[0] for key in active if key[2] == SOURCE_VOICE)
    outcome = {
        "at": at,
        "backup_at": marker["at"] if marker else None,
        "head": section["head"],
        "coverage": "continued_without" if continued else comparison.coverage.value,
        "revoked": [
            {"entry": e["id"], "record": e["record"], "purpose": e["purpose"], "actor": e["actor"]}
            for e in comparison.revoked
        ],
        "narrowed": sorted(comparison.narrowed),
        "paused": len(comparison.paused),
    }
    section["checks"].append(outcome)
    if active or comparison.revoked or comparison.narrowed:
        section["notice"] = {
            "at": at,
            "backup_at": outcome["backup_at"],
            "revoked": len(comparison.revoked) + len(comparison.narrowed),
        }


# --- What the household decides afterwards ---------------------------------------------------


def resolve(content: dict[str, Any], keys: Collection[AuthorizationKey], *, at: str) -> None:
    """End the pause of these authorizations, decided; the decision is kept with the check."""
    section = _section(content)
    decided = [item for item in section["review"] if _key(item) in keys]
    section["review"] = [item for item in section["review"] if _key(item) not in keys]
    if decided:
        still = active_authorizations(content)
        section["checks"].append(
            {
                "at": at,
                "reviewed": [{**item, "kept": _key(item) in still} for item in decided],
            }
        )


def confirm_consent(content: dict[str, Any], record: str) -> None:
    """The Person decided their restored consent anew: nothing about it waits any longer."""
    section = content.get(SECTION_INTEGRITY)
    if isinstance(section, dict):
        section["confirm"] = [r for r in section["confirm"] if r != record]
        section["review"] = [i for i in section["review"] if i["record"] != record]


def acknowledge(content: dict[str, Any], *, at: str) -> None:
    """The household read the notice."""
    section = _section(content)
    if section["notice"] is not None:
        section["checks"].append({"at": at, "acknowledged": section["notice"]["at"]})
        section["notice"] = None
