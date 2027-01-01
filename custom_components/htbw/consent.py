"""DL-56 consent records in ``htbw.trust`` (WP-21, CAP-021; Issue #225).

The canonical consent record (person-and-identity.md, *The canonical consent record*) is
held by Foundation in the trust Store (DEC-08, DL-193: "Every access-granting record is held
in htbw.trust"; BW-REQ-2116, BW-REQ-2127). One record per Person, evidence source and
purpose (DL-187 clause 11: purposes are separate and never bundled). Release 1.0 Person
Setup records one purpose, **voice enrollment and use**: the Voice Evidence App may create
a Voiceprint for the Person and BehavesWell may use it as eligible identity evidence.

.. code-block:: text

    {"consent": {"consent~<hex>": {
        "person_id": <native person id>, "participation": "voice",
        "purpose": "voice_enrollment", "state": "granted" | "declined" | "withdrawn",
        "version": <opaque hex, new for every change (DL-104)>,
        "history": [{"event", "at", "actor", "basis", "surface", "version",
                     "acting", "authority"}, ...],
        "capture": [{"index", "at", "actor", "acting", "caretaker", "channel",
                     "microphone", "device_id", "area_id"}, ...],
        "learning": [{"event": "learning_on" | "learning_off", "at", "actor", "basis"}, ...],
        "deletion": null | {"status": "pending" | "deleted" | "failed" | "not_required",
                            "requested_at", "completed_at", "reason", "trigger"}}}}

Rules this module enforces (pure; ``person_lifecycle.py`` commits them):

- An absent record is **consent not given**: never authorization (BW-REQ-0530).
- **The consent belongs to the subject Person** (DL-232 clause 3): one record per Person
  and purpose, whoever acted. The actor is the authenticated user whose native Person is
  the subject (``acting: "self"``, DL-187 clause 3) or a caretaker acting under current
  delegated authority (``acting: "caretaker"``, with the relationship, the caretaker's
  Person and the DL-57 grant it rested on in ``authority``). A caretaker's action is
  never recorded as the Person's own (BW-REQ-1215), and the caretaker never owns the
  record: changing caretakers changes who may act, never the consent. Older events have
  no ``acting`` field and were all the Person's own.
- Every change appends a history event and a new opaque version; nothing is rewritten.
  Withdrawal keeps the DL-47 structural floor: that consent existed, its scope, who
  recorded it and when it ended, and that deletion was triggered (BW-REQ-1217). No
  biometric content is ever stored here.
- Consent never silently expires (BW-REQ-1218), and the record is never restored from
  configuration recovery: ``htbw.trust`` is not part of Place recovery (BW-REQ-2111).
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SECTION_CONSENT = "consent"
CONSENT_ID_PREFIX = "consent~"
PARTICIPATION_VOICE = "voice"
PURPOSE_VOICE_ENROLLMENT = "voice_enrollment"
BASIS_SELF = "self"
# A currently authorized caretaker acted for the Person (DL-232 clauses 3 and 4).
BASIS_CARETAKER = "caretaker"
ACTING_SELF = "self"
ACTING_CARETAKER = "caretaker"
BASIS_PERSON_REMOVED = "person_removed"
# An administrator removed another Person's BehavesWell Setup (DL-244). It only withdraws:
# nobody but the Person, or a caretaker with authority, ever gives consent.
BASIS_ADMINISTRATOR = "administrator"
SURFACE_PERSON_SETUP = "person_setup"
SURFACE_HOME_ASSISTANT_PEOPLE = "home_assistant_people"
# Withdrawn by Remove BehavesWell Setup (DL-228).
SURFACE_SETUP_RESET = "person_setup_reset"
# Withdrawn again after a restore: the withdrawal came after the backup (DL-190).
BASIS_RESTORE_CHECK = "restore_check"
SURFACE_RESTORE_CHECK = "restore_check"
# Ended because there is no Voiceprint and no unfinished enrollment to consent to (DL-265).
BASIS_NOT_ENROLLED = "not_enrolled"
SURFACE_VOICE_ENROLLMENT = "voice_enrollment"


# How a phrase was recorded (DL-144, Pattern 4). A browser can't say which Room it is in, so
# its device and Room are recorded as unknown (null), never guessed.
CHANNEL_BROWSER = "browser"
CHANNEL_VOICE_ASSISTANT = "voice_assistant"
CAPTURE = "capture"
# Whether everyday requests may join the Voiceprint (DL-269, DL-297), newest last; absent is off.
LEARNING = "learning"
LEARNING_ON = "learning_on"
LEARNING_OFF = "learning_off"
_MICROPHONE_LENGTH = 120


class ConsentState(StrEnum):
    """DL-56 consent states (person-and-identity.md, *The canonical consent record*)."""

    NOT_GIVEN = "not_given"
    DECLINED = "declined"
    GRANTED = "granted"
    WITHDRAWN = "withdrawn"


class ConsentDecision(StrEnum):
    """What the Person chose in Person Setup."""

    GRANT = "grant"
    DECLINE = "decline"
    WITHDRAW = "withdraw"
    # Given anew after a restore: restored consent alone never permits enrollment (DL-190).
    CONFIRM = "confirm"


class DeletionStatus(StrEnum):
    """Contract D for the Person's voice data, as last confirmed (never assumed)."""

    PENDING = "pending"
    DELETED = "deleted"
    FAILED = "failed"
    # No Voice Evidence App connection was ever provisioned, so no App-owned evidence can
    # exist (the precedent of the Voice Identity disable, config_flow.py). Never "deleted".
    NOT_REQUIRED = "not_required"


class ConsentError(Exception):
    """A consent change that is not allowed; ``code`` names why (DL-41: never generic)."""

    def __init__(self, code: str) -> None:
        """Keep the reason code."""
        super().__init__(code)
        self.code = code


# The state a decision leads to, from each state it is allowed in. Anything else is
# refused: a decision is never applied twice, and declining is an answer to an offer that
# was never accepted (person-and-identity.md, *State distinctions*).
_TRANSITIONS: dict[ConsentDecision, dict[ConsentState, ConsentState]] = {
    ConsentDecision.GRANT: {
        ConsentState.NOT_GIVEN: ConsentState.GRANTED,
        ConsentState.DECLINED: ConsentState.GRANTED,
        ConsentState.WITHDRAWN: ConsentState.GRANTED,
    },
    ConsentDecision.DECLINE: {ConsentState.NOT_GIVEN: ConsentState.DECLINED},
    ConsentDecision.WITHDRAW: {ConsentState.GRANTED: ConsentState.WITHDRAWN},
    ConsentDecision.CONFIRM: {ConsentState.GRANTED: ConsentState.GRANTED},
}
_EVENTS = {
    ConsentState.GRANTED: "granted",
    ConsentState.DECLINED: "declined",
    ConsentState.WITHDRAWN: "withdrawn",
}


@dataclass(frozen=True, slots=True)
class ConsentRecord:
    """One stored consent record, read-only."""

    key: str
    person_id: str
    purpose: str
    state: ConsentState
    version: str
    history: tuple[Mapping[str, Any], ...]
    deletion: Mapping[str, Any] | None
    capture: tuple[Any, ...] = ()
    learning: tuple[Mapping[str, Any], ...] = ()

    @property
    def deletion_status(self) -> DeletionStatus | None:
        """The last confirmed Contract D status, or None if none was ever requested."""
        status = self.deletion.get("status") if self.deletion else None
        return DeletionStatus(status) if status in set(DeletionStatus) else None

    @property
    def deletion_outstanding(self) -> bool:
        """True while a requested deletion is not confirmed by the Voice Evidence App."""
        return self.deletion_status in (DeletionStatus.PENDING, DeletionStatus.FAILED)

    @property
    def decided_at(self) -> str | None:
        """When the current state was recorded."""
        return str(self.history[-1].get("at")) if self.history else None

    @property
    def decided_by(self) -> Mapping[str, Any]:
        """Who recorded the current state: the Person, a caretaker (and which), or neither.

        Events written before DL-232 carry no ``acting`` field: they were all the Person's
        own, or Home Assistant's for a Person deleted there.
        """
        last = self.history[-1] if self.history else {}
        acting = last.get("acting")
        if acting is None:
            acting = ACTING_SELF if last.get("basis", BASIS_SELF) == BASIS_SELF else last["basis"]
        authority = last.get("authority")
        caretaker = authority.get("caretaker") if isinstance(authority, Mapping) else None
        return {"acting": acting, "caretaker": caretaker}


def _record(key: Any, raw: Any) -> ConsentRecord:
    if not (isinstance(key, str) and key.startswith(CONSENT_ID_PREFIX) and isinstance(raw, dict)):
        raise ValueError("Malformed consent record")
    person_id, purpose, state = raw.get("person_id"), raw.get("purpose"), raw.get("state")
    history, version, deletion = raw.get("history"), raw.get("version"), raw.get("deletion")
    if (
        not isinstance(person_id, str)
        or not isinstance(purpose, str)
        or state not in {s.value for s in ConsentState if s is not ConsentState.NOT_GIVEN}
        or not isinstance(version, str)
        or not isinstance(history, list)
        or not history
        or not (deletion is None or isinstance(deletion, dict))
    ):
        raise ValueError("Malformed consent record")
    capture, learning = raw.get(CAPTURE), raw.get(LEARNING, [])
    if not isinstance(learning, list) or not all(
        isinstance(e, dict) and e.get("event") in (LEARNING_ON, LEARNING_OFF) for e in learning
    ):
        raise ValueError("Malformed consent record")
    return ConsentRecord(
        key,
        person_id,
        purpose,
        ConsentState(state),
        version,
        tuple(history),
        deletion,
        tuple(capture) if isinstance(capture, list) else (),
        tuple(learning),
    )


def records(content: Mapping[str, Any] | None) -> list[ConsentRecord]:
    """Every consent record in ``htbw.trust`` content; raises ``ValueError`` if malformed."""
    section = (content or {}).get(SECTION_CONSENT, {})
    if not isinstance(section, dict):
        raise ValueError("Malformed consent section")
    return [_record(key, raw) for key, raw in section.items()]


def find(
    content: Mapping[str, Any] | None, person_id: str, purpose: str = PURPOSE_VOICE_ENROLLMENT
) -> ConsentRecord | None:
    """The Person's record for ``purpose``, if one was ever recorded."""
    return next(
        (r for r in records(content) if r.person_id == person_id and r.purpose == purpose), None
    )


def current_state(record: ConsentRecord | None) -> ConsentState:
    """An absent record is consent not given, never consent (BW-REQ-0530)."""
    return record.state if record is not None else ConsentState.NOT_GIVEN


def next_state(current: ConsentState, decision: ConsentDecision) -> ConsentState:
    """The state ``decision`` leads to; raises ``ConsentError`` if it is not allowed now."""
    target = _TRANSITIONS[decision].get(current)
    if target is None:
        raise ConsentError(f"not_allowed_when_{current.value}")
    return target


def apply_decision(
    content: dict[str, Any],
    *,
    person_id: str,
    decision: ConsentDecision,
    actor: str,
    at: str,
    basis: str = BASIS_SELF,
    surface: str = SURFACE_PERSON_SETUP,
    purpose: str = PURPOSE_VOICE_ENROLLMENT,
    authority: Mapping[str, str] | None = None,
) -> str:
    """Apply one decision to a content copy; returns the record key.

    ``authority`` is given exactly when a caretaker acts (basis ``caretaker``): the
    relationship, the caretaker's Person and the grant, as they stood at the time.

    Refuses (``ConsentError``) a transition that is not allowed, and a new grant while
    a deletion requested by an earlier withdrawal is not yet confirmed: the Person's voice
    data must be gone before Voice Identity can start again (I1, BW-REQ-0627).
    """
    if (basis == BASIS_CARETAKER) != (authority is not None):
        raise ConsentError("authority_mismatch")
    existing = find(content, person_id, purpose)
    target = next_state(current_state(existing), decision)
    if decision is ConsentDecision.GRANT and existing is not None and existing.deletion_outstanding:
        raise ConsentError("deletion_outstanding")
    version = uuid.uuid4().hex
    event = {
        "event": "confirmed" if decision is ConsentDecision.CONFIRM else _EVENTS[target],
        "at": at,
        "actor": actor,
        "basis": basis,
        "surface": surface,
        "version": version,
        "acting": ACTING_CARETAKER if authority is not None else ACTING_SELF,
        "authority": dict(authority) if authority is not None else None,
    }
    if basis not in (BASIS_SELF, BASIS_CARETAKER):
        # A Person deleted in Home Assistant, an administrator's reset, or an enrollment
        # with nothing left: neither the Person nor a caretaker acted.
        event["acting"] = basis
    section = content.setdefault(SECTION_CONSENT, {})
    if existing is None:
        key = f"{CONSENT_ID_PREFIX}{uuid.uuid4().hex}"
        section[key] = {
            "person_id": person_id,
            "participation": PARTICIPATION_VOICE,
            "purpose": purpose,
            "state": target.value,
            "version": version,
            "history": [event],
            "deletion": None,
        }
        return key
    stored = section[existing.key]
    stored["state"] = target.value
    stored["version"] = version
    stored["history"] = [*copy.deepcopy(list(existing.history)), event]
    if decision is not ConsentDecision.CONFIRM:
        # It describes one enrollment: a new one starts empty, and a deleted one keeps none.
        stored.pop(CAPTURE, None)
        stored.pop(LEARNING, None)
    if decision is ConsentDecision.WITHDRAW and not existing.deletion_outstanding:
        # DL-43: withdrawal triggers deletion; the floor records that it was triggered.
        # A deletion already under way simply continues.
        stored["deletion"] = {
            "status": DeletionStatus.PENDING.value,
            "requested_at": at,
            "completed_at": None,
            "reason": None,
            "trigger": "withdrawal" if basis in (BASIS_SELF, BASIS_CARETAKER) else basis,
        }
    return existing.key


def microphone_name(value: Any) -> str | None:
    """The microphone's name as the browser gave it, shortened; None when it gave none."""
    if not isinstance(value, str):
        return None
    return (
        " ".join("".join(c if c.isprintable() else " " for c in value).split())[:_MICROPHONE_LENGTH]
        or None
    )


def record_capture(content: dict[str, Any], person_id: str, phrases: list[dict[str, Any]]) -> None:
    """Record how each phrase was captured (DL-144; identity-contract.md, Contract B).

    Provenance only: never identity, never authorization, never a recording. A phrase
    recorded again replaces its entry. Refused once consent no longer stands.
    """
    record = find(content, person_id)
    if record is None or record.state is not ConsentState.GRANTED:
        raise ConsentError(f"not_allowed_when_{current_state(record).value}")
    stored = content[SECTION_CONSENT][record.key]
    kept = {p["index"]: p for p in captured(record)}
    kept.update({p["index"]: p for p in phrases})
    stored[CAPTURE] = [kept[index] for index in sorted(kept)]


def learning_on(record: ConsentRecord | None) -> bool:
    """Whether everyday requests may join the Voiceprint: only as last chosen, under consent."""
    return (
        record is not None
        and record.state is ConsentState.GRANTED
        and bool(record.learning)
        and record.learning[-1]["event"] == LEARNING_ON
    )


def record_learning(
    content: dict[str, Any], person_id: str, *, on: bool, at: str, actor: str, basis: str
) -> None:
    """Record the choice beside the consent it rests on; the same choice again changes nothing."""
    record = find(content, person_id)
    if record is None or record.state is not ConsentState.GRANTED:
        raise ConsentError(f"not_allowed_when_{current_state(record).value}")
    if learning_on(record) is on:
        return
    event = {
        "event": LEARNING_ON if on else LEARNING_OFF,
        "at": at,
        "actor": actor,
        "basis": basis,
    }
    content[SECTION_CONSENT][record.key][LEARNING] = [*record.learning, event]


def captured(record: ConsentRecord | None) -> list[dict[str, Any]]:
    """How the current enrollment's phrases were recorded, in order; unknown ones are absent."""
    return [
        dict(p)
        for p in (record.capture if record is not None else ())
        if isinstance(p, dict) and type(p.get("index")) is int
    ]


def record_deletion_result(
    content: dict[str, Any], *, key: str, status: DeletionStatus, at: str, reason: str | None
) -> None:
    """Record what the Voice Evidence App confirmed; never ``deleted`` without its answer."""
    stored = content.get(SECTION_CONSENT, {}).get(key)
    if not isinstance(stored, dict) or not isinstance(stored.get("deletion"), dict):
        raise ConsentError("no_deletion_requested")
    stored["deletion"] = {
        **stored["deletion"],
        "status": status.value,
        "completed_at": (
            at if status in (DeletionStatus.DELETED, DeletionStatus.NOT_REQUIRED) else None
        ),
        "reason": reason,
    }


def summary(record: ConsentRecord | None) -> dict[str, Any]:
    """What the Person's own Setup shows: state, when, and the deletion status.

    A finished deletion is no longer news once consent stands again: what it deleted was the
    voice data of the consent before it (DL-273). One still outstanding is always shown.
    """
    deletion = record.deletion if record is not None else None
    state = current_state(record)
    if (
        deletion
        and state is ConsentState.GRANTED
        and deletion.get("status")
        in (DeletionStatus.DELETED.value, DeletionStatus.NOT_REQUIRED.value)
    ):
        deletion = None
    return {
        "state": state.value,
        "decided_at": record.decided_at if record is not None else None,
        "decided_by": dict(record.decided_by) if record is not None else None,
        "deletion": (
            {
                "status": deletion.get("status"),
                "reason": deletion.get("reason"),
                "trigger": deletion.get("trigger"),
            }
            if deletion
            else None
        ),
    }
