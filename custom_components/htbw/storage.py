"""Household configuration records in the ``htbw.household`` Store (WP-13; DEC-03, DL-191).

foundation-contract.md, *Configuration placement*: BehavesWell Core has one household config
entry without subentries, and household configuration is held in ``htbw.household``. Each
configured Place and each Merged Place is one record in that Store's content:

.. code-block:: text

    {"places": {"<area_id>": {"id": "place~<hex>", "title": <str>, "data": {...}}},
     "merged": {"merged~<hex>": {"title": <str>, "data": {...}}}}

A record's ``data`` is the configuration shape the accepted Room and Merged Place
contracts define (``room_id`` or ``area_ids``, the atomic Room Interaction records, and the
household vocabulary of DL-163). Native Areas stay the source of names (DL-31); a Place's
``title`` is kept for display only, so a Place whose Area was deleted can still be named.
A Place's ``id`` is its stable recovery identity, minted by Core and independent of the
area_id (P-09 recovery identity); a Merged Place's key is its identity.

Nothing here writes: ``household.py`` commits a change with one verified write (CR-2).
This module reads records and applies a list of changes to a content copy, refusing any
change whose record no longer matches what the caller read (no lost update).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .const import (
    CONF_ASSIGNMENTS,
    MERGED_ID_PREFIX,
    PLACE_ID_PREFIX,
    RECORD_MERGED,
    RECORD_PLACE,
)
from .models import RoomInteractionFunctionAssignment

SECTION_PLACES = "places"
SECTION_MERGED = "merged"
_SECTIONS = {RECORD_PLACE: SECTION_PLACES, RECORD_MERGED: SECTION_MERGED}


class StaleConfigurationError(Exception):
    """A record changed after the caller read it; the change is not applied."""


@dataclass(frozen=True, slots=True)
class PlaceRecord:
    """One Place or Merged Place record of ``htbw.household``."""

    kind: str  # RECORD_PLACE or RECORD_MERGED
    key: str  # The area_id of a Place, or the identifier of a Merged Place.
    record_id: str  # The stable recovery identity (P-09).
    title: str
    data: Mapping[str, Any]

    @property
    def is_merged(self) -> bool:
        """True for a Merged Place."""
        return self.kind == RECORD_MERGED


def new_place_id() -> str:
    """A new stable Place identity (CR-6: minted before the first write)."""
    return f"{PLACE_ID_PREFIX}{uuid.uuid4().hex}"


def _normalized(value: Any) -> Any:
    return json.loads(json.dumps(value))


def stored_form(record: PlaceRecord) -> dict[str, Any]:
    """A record as ``htbw.household`` stores it."""
    form: dict[str, Any] = {"title": record.title, "data": _normalized(dict(record.data))}
    if record.kind == RECORD_PLACE:
        form = {"id": record.record_id, **form}
    stored: dict[str, Any] = _normalized(form)
    return stored


def _record(kind: str, key: Any, raw: Any) -> PlaceRecord:
    """Parse one stored record; raises ``ValueError`` on anything but the expected shape."""
    if not isinstance(key, str) or not key or not isinstance(raw, dict):
        raise ValueError("A household record needs a key and a mapping")
    title, data = raw.get("title"), raw.get("data")
    if not isinstance(title, str) or not isinstance(data, dict):
        raise ValueError("A household record needs a title and data")
    if kind == RECORD_MERGED:
        if not key.startswith(MERGED_ID_PREFIX) or set(raw) != {"title", "data"}:
            raise ValueError("Malformed Merged Place record")
        return PlaceRecord(RECORD_MERGED, key, key, title, data)
    record_id = raw.get("id")
    if (
        key.startswith(MERGED_ID_PREFIX)
        or not isinstance(record_id, str)
        or not record_id.startswith(PLACE_ID_PREFIX)
        or set(raw) != {"id", "title", "data"}
    ):
        raise ValueError("Malformed Place record")
    return PlaceRecord(RECORD_PLACE, key, record_id, title, data)


def records_from_content(content: Mapping[str, Any]) -> list[PlaceRecord]:
    """Every record in ``htbw.household`` content; raises ``ValueError`` if malformed.

    The structure is checked in full, so configuration is either read whole or not at all
    (fail closed, room-configuration-contract.md: configuration is unreadable). The data
    inside a record is parsed by its consumers, which report an unreadable Place alone.
    """
    unknown = set(content) - set(_SECTIONS.values())
    if unknown:
        raise ValueError(f"Unknown household sections: {sorted(unknown)}")
    records: list[PlaceRecord] = []
    identities: set[str] = set()
    for kind, section in _SECTIONS.items():
        stored = content.get(section, {})
        if not isinstance(stored, dict):
            raise ValueError(f"{section} must be a mapping")
        for key, raw in stored.items():
            record = _record(kind, key, raw)
            if record.record_id in identities:
                raise ValueError("Two household records share an identity")
            identities.add(record.record_id)
            records.append(record)
    return records


def parse_assignments(raw: Mapping[str, Any]) -> list[RoomInteractionFunctionAssignment]:
    """Parse a stored mapping's assignment list into records."""
    return [
        RoomInteractionFunctionAssignment.from_dict(item) for item in raw.get(CONF_ASSIGNMENTS, [])
    ]


def load_assignments(record: PlaceRecord) -> list[RoomInteractionFunctionAssignment]:
    """Parse one record's stored data into assignment records."""
    return parse_assignments(record.data)


@dataclass(frozen=True, slots=True)
class RecordChange:
    """Put or remove one record, if it is still exactly as the caller read it.

    ``expected`` is the stored form the caller read, or None if the record was absent.
    """

    action: str  # "put" or "remove"
    record: PlaceRecord
    expected: Mapping[str, Any] | None


def put(record: PlaceRecord, previous: PlaceRecord | None) -> RecordChange:
    """Write ``record``; ``previous`` is the record as read (None: it must be new)."""
    return RecordChange("put", record, stored_form(previous) if previous else None)


def remove(record: PlaceRecord) -> RecordChange:
    """Remove ``record``, which must still be exactly as read."""
    return RecordChange("remove", record, stored_form(record))


def apply_changes(content: dict[str, Any], changes: list[RecordChange]) -> None:
    """Apply the changes to a content copy; raises ``StaleConfigurationError`` on a conflict.

    Every expectation is checked before anything is applied, so a refused list changes
    nothing. Callers pass a copy (``GovernedStore.async_commit`` does).
    """
    for change in changes:
        section = content.get(_SECTIONS[change.record.kind], {})
        current = section.get(change.record.key)
        expected = _normalized(dict(change.expected)) if change.expected is not None else None
        if (_normalized(current) if current is not None else None) != expected:
            raise StaleConfigurationError(change.record.key)
    for change in changes:
        section = content.setdefault(_SECTIONS[change.record.kind], {})
        if change.action == "put":
            section[change.record.key] = stored_form(change.record)
        else:
            section.pop(change.record.key, None)
