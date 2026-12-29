"""The pure rules of the restore check (DL-190; WP-24, #251).

What the revocation reference holds, how it is verified, and what a comparison concludes.
Synthetic data only; ``test_restore_check`` runs the same rules through Home Assistant.
"""

from __future__ import annotations

import copy
import json
from typing import Any

import pytest

from custom_components.htbw.consent import (
    ConsentDecision,
    DeletionStatus,
    apply_decision,
    record_deletion_result,
)
from custom_components.htbw.delegated_access import (
    CONSENT_OPERATIONS,
    apply_operations,
    current_grant,
    end_operations,
    grants,
)
from custom_components.htbw.function_permissions import apply_function_permissions
from custom_components.htbw.restore_integrity import (
    KIND_GIVEN_AGAIN,
    KIND_HEADER,
    KIND_NARROWING,
    KIND_REVOCATION,
    NARROWED_RETENTION,
    Comparison,
    Coverage,
    Reference,
    ReviewState,
    acknowledge,
    active_authorizations,
    clear_backup,
    compare,
    confirm_consent,
    extend,
    mark_backup,
    opening_entries,
    parse,
    record_change,
    resolve,
    settle_comparison,
)
from custom_components.htbw.restore_state import needs_confirmation, paused, under_review

from .test_person_connections import _apply as _connect

AT = "2026-01-01T00:00:00+00:00"
KEY = "synthetic-key"
SAM = "synthetic_sam"
ALEX = "synthetic_alex"
RELATIONSHIP = "caretaker~synthetic"


def _consent(content: dict[str, Any], decision: ConsentDecision, person: str = SAM) -> None:
    apply_decision(content, person_id=person, decision=decision, actor="synthetic-user", at=AT)


def _permit(content: dict[str, Any], *roles: str) -> None:
    apply_function_permissions(
        content,
        changes={"lighting": {"control": list(roles)}},
        roles={"household", "guest"},
        actor="synthetic-user",
        at=AT,
    )


def _grant(content: dict[str, Any], *operations: str) -> None:
    apply_operations(
        content,
        relationship_id=RELATIONSHIP,
        subject_id=SAM,
        grantee_id=ALEX,
        operations=operations,
        actor="synthetic-user",
        at=AT,
    )


class Home:
    """Trust records and their reference, changed and appended as Core does."""

    def __init__(self, *, referenced: bool = True) -> None:
        self.content: dict[str, Any] = {}
        self.referenced = referenced
        self.log = b""

    def change(self, apply: Any, *args: Any, narrowed: tuple[str, ...] = ()) -> None:
        before = copy.deepcopy(self.content)
        apply(self.content, *args)
        record_change(
            before,
            self.content,
            referenced=self.referenced,
            anchor=None,
            at=AT,
            narrowed=narrowed,
        )

    @property
    def reference(self) -> Reference | None:
        return parse(self.log, KEY) if self.log else None

    def append(self) -> None:
        section = self.content["integrity"]
        existing = self.reference.entries if self.reference else ()
        present = {e["id"] for e in existing}
        new = [e for e in section["outbox"] if e["id"] not in present]
        if not existing:
            new = [*opening_entries(self.content, AT), *new]
        self.log = extend(KEY, section["lineage"], existing, new)

    def backup(self) -> dict[str, Any]:
        mark_backup(self.content, referenced=self.referenced, anchor=None, at=AT)
        copied = copy.deepcopy(self.content)
        if self.referenced:
            self.append()
        clear_backup(self.content)
        return copied


@pytest.fixture
def home() -> Home:
    """Everything a household can authorize, saved and in the reference."""
    home = Home()
    home.change(_consent, ConsentDecision.GRANT)
    home.change(_permit, "household", "guest")
    home.change(_grant, *CONSENT_OPERATIONS)
    home.change(lambda content: _connect(content, ALEX, calendar=["c1"]))
    home.append()
    return home


def test_the_reference_names_revocations_only_and_never_a_grant(home: Home) -> None:
    """BW-REQ-2017, BW-REQ-2018: opaque identifiers and what ended; nothing that permits."""
    assert KIND_REVOCATION not in {e["kind"] for e in home.reference.entries}
    home.change(_consent, ConsentDecision.WITHDRAW)
    home.change(_permit, "household")
    home.change(_grant, "withdraw_consent")
    home.change(lambda content: _connect(content, ALEX), narrowed=(NARROWED_RETENTION,))
    home.append()
    entries = home.reference.entries
    assert entries[0]["kind"] == KIND_HEADER
    named = [e for e in entries if e["kind"] == KIND_REVOCATION]
    assert [(e["purpose"], e["source"]) for e in named] == [
        ("voice_enrollment", "voice_identity"),
        ("control", "guest"),
        ("provide_consent", RELATIONSHIP),
        ("use", "calendar"),
    ]
    assert [e["setting"] for e in entries if e["kind"] == KIND_NARROWING] == [NARROWED_RETENTION]
    assert all(
        '"c1"' not in json.dumps(e) and "synthetic-user" not in json.dumps(e) for e in entries
    )


def test_a_change_that_ends_nothing_and_changes_nothing_adds_nothing(home: Home) -> None:
    before = copy.deepcopy(home.content)
    home.change(lambda _content: None)
    assert home.content == before
    unreferenced = Home(referenced=False)
    unreferenced.change(_consent, ConsentDecision.GRANT)
    assert unreferenced.content["integrity"]["outbox"] == []
    assert compare(unreferenced.backup(), None) == Comparison(True, Coverage.NONE)


@pytest.mark.parametrize(
    "damage",
    [
        lambda lines: [*lines[:-1], lines[-1].replace(b'"head"', b'"heads"')],
        lambda lines: lines[1:],
        lambda lines: [lines[0], *lines[2:]],
        lambda lines: [*lines, b"not json"],
        lambda lines: [*lines, b"[]"],
        lambda lines: [*lines, b'{"id": "x"}'],
    ],
)
def test_any_changed_missing_or_added_entry_is_noticed(home: Home, damage: Any) -> None:
    """BW-REQ-2020: the log is still read, but never trusted."""
    assert home.reference.intact
    data = b"\n".join(damage(home.log.splitlines()))
    assert not parse(data, KEY).intact
    assert not parse(home.log, "another-key").intact


def test_an_ordinary_start_and_an_interrupted_backup_are_no_restore(home: Home) -> None:
    """A marker without anything later in the log is a backup that never finished."""
    assert not compare(home.content, home.reference).restored
    copied = home.backup()
    assert not compare(copied, home.reference).restored
    assert not compare(home.content, home.reference).restored


def test_known_later_revocations_are_named_exactly(home: Home) -> None:
    """BW-REQ-2009, BW-REQ-2012, BW-REQ-2014: placed by the log's order, never by time."""
    copied = home.backup()
    home.change(_consent, ConsentDecision.WITHDRAW)
    home.change(_permit, "household", narrowed=(NARROWED_RETENTION,))
    home.append()
    result = compare(copied, home.reference)
    assert result.restored and result.coverage is Coverage.COMPLETE
    assert {e["purpose"] for e in result.revoked} == {"voice_enrollment", "control"}
    assert result.paused == () and result.narrowed == {NARROWED_RETENTION}
    # The running records already know all of it.
    assert not compare(home.content, home.reference).restored


def test_what_was_given_again_is_paused_and_what_ended_once_more_is_not(home: Home) -> None:
    """DL-254: given again under a new record, it stands or falls with that record."""
    copied = home.backup()
    home.change(_consent, ConsentDecision.WITHDRAW)
    (record,) = home.content["consent"]
    record_deletion_result(
        home.content, key=record, status=DeletionStatus.DELETED, at=AT, reason=None
    )
    home.change(_consent, ConsentDecision.GRANT)
    home.change(lambda content: _connect(content, ALEX))
    home.change(lambda content: _connect(content, ALEX, calendar=["c1"]))
    home.append()
    again = [e for e in home.reference.entries if e["kind"] == KIND_GIVEN_AGAIN]
    assert [e["purpose"] for e in again] == ["voice_enrollment", "use"]
    assert '"c1"' not in json.dumps(again)
    result = compare(copied, home.reference)
    assert result.revoked == ()
    assert {(s, e["purpose"]) for s, e in result.paused} == {
        (ReviewState.GIVEN_AGAIN, "voice_enrollment"),
        (ReviewState.GIVEN_AGAIN, "use"),
    }
    home.change(lambda content: _connect(content, ALEX))
    home.append()
    result = compare(copied, home.reference)
    assert [e["purpose"] for e in result.revoked] == ["use"]
    assert result.revoked[0]["record"] in copied["connections"]
    # Something given for the first time is not noted at all: the reference names no grant.
    home.change(lambda content: _connect(content, SAM, calendar=["c2"]))
    home.append()
    assert len([e for e in home.reference.entries if e["kind"] == KIND_GIVEN_AGAIN]) == 2


def test_a_change_still_waiting_at_the_backup_is_placed(home: Home) -> None:
    """The backup was made before its last entries reached the reference."""
    home.change(_permit, "household")
    mark_backup(home.content, referenced=True, anchor=None, at=AT)
    copied = copy.deepcopy(home.content)
    home.append()
    home.change(_consent, ConsentDecision.WITHDRAW)
    home.append()
    result = compare(copied, home.reference)
    assert [e["purpose"] for e in result.revoked] == ["voice_enrollment"]


def test_records_from_before_this_protection_are_a_restore(home: Home) -> None:
    """Their place in the log is unknown, so what it names as removed is paused."""
    old = {k: copy.deepcopy(v) for k, v in home.content.items() if k != "integrity"}
    assert compare(old, home.reference) == Comparison(True, Coverage.FOREIGN)
    assert not compare({}, home.reference).restored
    home.change(_permit, "household")
    home.append()
    result = compare(old, home.reference)
    assert result.revoked == () and [e["source"] for _, e in result.paused] == ["guest"]
    # Another installation's reference says nothing about records that weren't restored.
    other = Home()
    other.change(_permit, "household", "guest")
    assert compare(other.content, home.reference) == Comparison(False, Coverage.FOREIGN)


def test_evidence_that_cannot_be_trusted_only_pauses_what_it_names(home: Home) -> None:
    """BW-REQ-2013: nothing is revoked on it, and nothing else is touched."""
    copied = home.backup()
    home.change(_consent, ConsentDecision.WITHDRAW)
    home.append()
    broken = parse(home.log + b"junk\n", KEY)
    result = compare(copied, broken)
    assert result.coverage is Coverage.UNTRUSTWORTHY and result.revoked == ()
    assert [(s, e["purpose"]) for s, e in result.paused] == [
        (ReviewState.UNTRUSTWORTHY, "voice_enrollment")
    ]
    assert not compare(home.content, broken).restored
    settle_comparison(copied, result, broken, at=AT)
    assert {k[1] for k in paused(copied)} == {"voice_enrollment"}
    assert under_review(copied)
    # Records the intact log has never heard of cannot be placed in it either.
    lost = copy.deepcopy(home.backup())
    lost["integrity"].update(head="elsewhere", since=None, anchor=None, outbox=[])
    assert compare(lost, home.reference).coverage is Coverage.UNPLACED


@pytest.mark.parametrize("change", [{"person": "synthetic_other"}, {"source": "elsewhere"}])
def test_an_entry_that_disagrees_with_its_record_pauses_the_record(
    home: Home, change: dict[str, str]
) -> None:
    """Contradictory evidence: paused, never applied as a revocation."""
    copied = home.backup()
    home.change(_consent, ConsentDecision.WITHDRAW)
    entry = next(e for e in home.content["integrity"]["outbox"] if e["kind"] == KIND_REVOCATION)
    entry.update(change)
    home.append()
    result = compare(copied, home.reference)
    assert result.revoked == () and [s for s, _ in result.paused] == [ReviewState.CONTRADICTORY]
    settle_comparison(copied, result, home.reference, at=AT)
    (item,) = copied["integrity"]["review"]
    assert item["state"] == "contradictory"
    settle_comparison(copied, result, home.reference, at=AT)
    assert len(copied["integrity"]["review"]) == 1, "never listed twice"


def test_a_restore_is_reviewed_confirmed_and_acknowledged(home: Home) -> None:
    """BW-REQ-2033, BW-REQ-2041: each open point closes with a record of how."""
    copied = home.backup()
    home.change(_grant, "withdraw_consent")
    home.append()
    broken = parse(home.log + b"junk\n", KEY)
    settle_comparison(copied, compare(copied, broken), broken, at=AT)
    key = (next(iter(copied["grants"])), "provide_consent", RELATIONSHIP)
    assert paused(copied) == {key}
    held: dict[str, Any] = {
        "relationship_id": RELATIONSHIP,
        "subject_id": SAM,
        "grantee_id": ALEX,
    }
    assert current_grant(copied, operation="provide_consent", **held) is None
    assert current_grant(copied, operation="withdraw_consent", **held) is not None
    resolve(copied, {key}, at=AT)
    assert not paused(copied)
    assert copied["integrity"]["checks"][-1]["reviewed"][0]["kept"] is True
    resolve(copied, {key}, at=AT)
    (record,) = copied["consent"]
    assert needs_confirmation(copied, record)
    confirm_consent(copied, record)
    assert not needs_confirmation(copied, record)
    confirm_consent({}, record)
    acknowledge(copied, at=AT)
    acknowledge(copied, at=AT)
    assert not under_review(copied)
    assert [c for c in copied["integrity"]["checks"] if "acknowledged" in c] == [
        {"at": AT, "acknowledged": AT}
    ]


def test_a_new_reference_starts_with_every_revocation_still_on_record(home: Home) -> None:
    """A household that connects storage later is protected from backups older than that."""
    copied = home.backup()
    home.change(_consent, ConsentDecision.WITHDRAW)
    home.change(_permit, "household")
    home.change(_grant)
    home.change(lambda content: _connect(content, ALEX))
    home.change(_consent, ConsentDecision.DECLINE, ALEX)
    named = {(e["purpose"], e["source"]) for e in opening_entries(home.content, AT)}
    assert named == set(), "what still waits is appended itself"
    home.content["integrity"]["outbox"] = []
    named = {(e["purpose"], e["source"]) for e in opening_entries(home.content, AT)}
    assert named == {
        ("voice_enrollment", "voice_identity"),
        ("control", "guest"),
        ("provide_consent", RELATIONSHIP),
        ("withdraw_consent", RELATIONSHIP),
        ("use", "calendar"),
    }
    home.log = b""
    home.append()
    result = compare(copied, home.reference)
    assert result.coverage is Coverage.UNPLACED and len(result.paused) == 5


def test_a_grant_ends_in_part_or_whole() -> None:
    content: dict[str, Any] = {}
    _grant(content, *CONSENT_OPERATIONS)
    (key,) = content["grants"]
    end_operations(content, key, {"provide_consent"}, actor="home_assistant", at=AT)
    assert grants(content)[0].operations == ("withdraw_consent",)
    end_operations(content, key, {"withdraw_consent"}, actor="home_assistant", at=AT)
    (grant,) = grants(content)
    assert not grant.active and grant.history[-1]["basis"] == "restore_check"
    assert active_authorizations(content) == {}


@pytest.mark.parametrize(
    "change",
    [
        {"control": "household"},
        {"control": ["household", "household"]},
        {"changed": {"at": AT}},
        {"history": [{}]},
        {"extra": 1},
    ],
)
def test_malformed_permissions_are_never_compared_in_part(change: dict[str, Any]) -> None:
    """Fail closed: the check keeps such records unused instead of guessing."""
    content: dict[str, Any] = {}
    _permit(content, "household")
    content["function_permissions"]["lighting"].update(change)
    with pytest.raises(ValueError):
        compare(content, None)
