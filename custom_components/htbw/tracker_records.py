"""Which of a Person's device trackers may help recognize them (WP-21, WP-23; DL-56, DL-271).

Home Assistant holds which trackers belong to a Person, and BehavesWell keeps no list of its
own (BW-REQ-0826). ``htbw.trust`` holds only the Person's permission to use one of them as
evidence of who is there, with how reliable they consider it (BW-REQ-0819):

.. code-block:: text

    {"identity_evidence": {"tracker~<hex>": {
        "person": <native person id>, "tracker": <entity registry id>,
        "version": <opaque hex, new for every change (DL-104)>,
        "history": [{"event": "allowed" | "withdrawn", "at", "actor", "basis",
                     "caretaker": null | <person id>, "reliability": null | <band>}, ...]}}}

One record for each Person and tracker, so a tracker allowed again is the same permission. The
last event is what holds now; nothing is rewritten. No record means not allowed. Pure: nothing
here performs I/O or knows Home Assistant.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

from .security_levels import BAND_NONE, BANDS

SECTION_TRACKERS = "identity_evidence"
TRACKER_ID_PREFIX = "tracker~"
PURPOSE_IDENTITY_EVIDENCE = "identity_evidence"

# How reliably a tracker shows where its Person is (BW-REQ-0819): the established bands.
RELIABILITIES = tuple(band for band in BANDS if band != BAND_NONE)

EVENT_ALLOWED = "allowed"
EVENT_WITHDRAWN = "withdrawn"

BASIS_SELF = "self"
BASIS_CARETAKER = "caretaker"
BASIS_TRACKER_REMOVED = "tracker_removed"  # no longer on the Home Assistant Person
BASIS_PERSON_REMOVED = "person_removed"
BASIS_SETUP_RESET = "setup_reset"
BASIS_RESTORE_CHECK = "restore_check"
_BASES = frozenset(
    {
        BASIS_SELF,
        BASIS_CARETAKER,
        BASIS_TRACKER_REMOVED,
        BASIS_PERSON_REMOVED,
        BASIS_SETUP_RESET,
        BASIS_RESTORE_CHECK,
    }
)
_FIELDS = frozenset({"person", "tracker", "version", "history"})
_EVENT_FIELDS = frozenset({"event", "at", "actor", "basis", "caretaker", "reliability"})


@dataclass(frozen=True, slots=True)
class TrackerPermission:
    """One Person's permission for one tracker, as it stands now."""

    key: str
    person_id: str
    tracker: str
    active: bool
    reliability: str | None
    version: str
    basis: str
    changed_at: str


def _valid_event(raw: Any) -> bool:
    if not isinstance(raw, dict) or set(raw) != _EVENT_FIELDS or raw["basis"] not in _BASES:
        return False
    allowed = raw["event"] == EVENT_ALLOWED
    return bool(
        (allowed or raw["event"] == EVENT_WITHDRAWN)
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
        and (raw["caretaker"] is None or (isinstance(raw["caretaker"], str) and raw["caretaker"]))
        and (raw["reliability"] in RELIABILITIES if allowed else raw["reliability"] is None)
    )


def tracker_permissions(content: Mapping[str, Any]) -> list[TrackerPermission]:
    """Every permission in ``htbw.trust`` content; ``ValueError`` if malformed (fail closed)."""
    stored = content.get(SECTION_TRACKERS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_TRACKERS} must be a mapping")
    result: list[TrackerPermission] = []
    seen: set[tuple[str, str]] = set()
    for key, raw in stored.items():
        if (
            not isinstance(key, str)
            or not key.startswith(TRACKER_ID_PREFIX)
            or not isinstance(raw, dict)
            or set(raw) != _FIELDS
            or not all(isinstance(raw[f], str) and raw[f] for f in ("person", "tracker", "version"))
            or not isinstance(raw["history"], list)
            or not raw["history"]
            or not all(map(_valid_event, raw["history"]))
            or (raw["person"], raw["tracker"]) in seen
        ):
            raise ValueError("Malformed tracker permission")
        seen.add((raw["person"], raw["tracker"]))
        last = raw["history"][-1]
        result.append(
            TrackerPermission(
                key,
                raw["person"],
                raw["tracker"],
                last["event"] == EVENT_ALLOWED,
                last["reliability"],
                raw["version"],
                last["basis"],
                last["at"],
            )
        )
    return result


def _append(raw: dict[str, Any], event: str, **fields: Any) -> None:
    raw["version"] = uuid.uuid4().hex
    raw["history"].append({"event": event, "caretaker": None, "reliability": None, **fields})


def allow(
    content: dict[str, Any],
    *,
    person_id: str,
    tracker: str,
    reliability: str,
    actor: str,
    at: str,
    caretaker: str | None = None,
) -> str:
    """Allow a tracker, or change how reliable it is; returns the record's key."""
    if reliability not in RELIABILITIES:
        raise ValueError("Unknown reliability")
    held = next(
        (
            p
            for p in tracker_permissions(content)
            if (p.person_id, p.tracker) == (person_id, tracker)
        ),
        None,
    )
    section = content.setdefault(SECTION_TRACKERS, {})
    key = held.key if held is not None else f"{TRACKER_ID_PREFIX}{uuid.uuid4().hex}"
    raw = section.setdefault(key, {"person": person_id, "tracker": tracker, "history": []})
    _append(
        raw,
        EVENT_ALLOWED,
        at=at,
        actor=actor,
        basis=BASIS_CARETAKER if caretaker else BASIS_SELF,
        caretaker=caretaker,
        reliability=reliability,
    )
    return key


def withdraw(
    content: dict[str, Any],
    keys: Collection[str],
    *,
    actor: str,
    at: str,
    basis: str,
    caretaker: str | None = None,
) -> None:
    """End these permissions; one that isn't in force stays exactly as it is."""
    for held in tracker_permissions(content):
        if held.active and held.key in keys:
            _append(
                content[SECTION_TRACKERS][held.key],
                EVENT_WITHDRAWN,
                at=at,
                actor=actor,
                basis=basis,
                caretaker=caretaker,
            )


def held_by(content: Mapping[str, Any], person_id: str) -> list[TrackerPermission]:
    """The permissions in force for one Person."""
    return [p for p in tracker_permissions(content) if p.active and p.person_id == person_id]
