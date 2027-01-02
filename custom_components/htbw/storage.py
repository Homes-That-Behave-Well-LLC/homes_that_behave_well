"""Household configuration records in the ``htbw.household`` Store (WP-13; DEC-03, DL-191).

foundation-contract.md, *Configuration placement*: BehavesWell Core has one household config
entry without subentries, and household configuration is held in ``htbw.household``. Each
configured Place and each Merged Place is one record in that Store's content:

.. code-block:: text

    {"places": {"<area_id>": {"id": "place~<hex>", "title": <str>, "data": {...}}},
     "merged": {"merged~<hex>": {"title": <str>, "data": {...}}},
     "settings": {"voice_identity_enabled": <bool>, "retain_enrollment_recordings": <str>}}

A record's ``data`` is the configuration shape the accepted Room and Merged Place
contracts define (``room_id`` or ``area_ids``, the atomic Room Interaction records, and the
household vocabulary of DL-163). Native Areas stay the source of names (DL-31); a Place's
``title`` is kept for display only, so a Place whose Area was deleted can still be named.
A Place's ``id`` is its stable recovery identity, minted by Core and independent of the
area_id (P-09 recovery identity); a Merged Place's key is its identity.

``settings`` holds the Household Settings that are household configuration (PE-03, DL-203):
Voice Identity household enablement and the enrollment-recording retention policy. The
External Storage Path and the Voice Evidence App connection are provider-connection settings
and stay in the config entry. The native options flow is the surface for all of them.

``postures`` is the household's Room Posture vocabulary, and a Place record's
``room_postures`` says whether the Place uses it (DL-236, ``room_postures.py``).

``change_history`` is what each Save changed (DL-279, ``change_history.py``).

``people`` and ``relationships`` are the Person partition (DL-231): Person Setup attributes
and caretaker relationships, described and validated by ``person_setup.py``.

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

from .asset_types import SECTION_ASSET_TYPES
from .assets import SECTION_ASSETS, assets
from .capability_catalog import SECTION_CATALOG, stored_catalog
from .change_history import SECTION_HISTORY, change_history
from .concierge_profiles import SECTION_CONCIERGE
from .concierge_profiles import validate_content as validate_concierge
from .const import (
    CONF_ASSIGNMENTS,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    MERGED_ID_PREFIX,
    PLACE_ID_PREFIX,
    RECORD_MERGED,
    RECORD_PLACE,
    RETENTION_DELETE,
    RETENTION_RETAIN,
)
from .home_resources import SECTION_HOME_RESOURCES, home_resources
from .learned_behavior import SECTION_LEARNED_BEHAVIOR, learned_behavior
from .models import RoomInteractionFunctionAssignment
from .person_setup import SECTIONS as PERSON_SECTIONS
from .person_setup import validate_content as validate_person_content
from .placement import SECTION_PLACEMENT, placements
from .room_postures import SECTION_POSTURES, posture_registry
from .save_origin import SECTION_ORIGINS

SECTION_PLACES = "places"
SECTION_MERGED = "merged"
_SECTIONS = {RECORD_PLACE: SECTION_PLACES, RECORD_MERGED: SECTION_MERGED}
SECTION_SETTINGS = "settings"
# The Household Settings held in htbw.household (PE-03, DL-203), with their valid values.
HOUSEHOLD_SETTINGS: dict[str, tuple[Any, ...]] = {
    CONF_VOICE_IDENTITY_ENABLED: (True, False),
    CONF_RETAIN_ENROLLMENT_RECORDINGS: (RETENTION_RETAIN, RETENTION_DELETE),
}


def valid_setting(key: str, value: Any) -> bool:
    """Whether ``value`` is a valid value of the Household Setting ``key``."""
    allowed = HOUSEHOLD_SETTINGS.get(key)
    return allowed is not None and any(
        value is option if isinstance(option, bool) else value == option for option in allowed
    )


def settings_from_content(content: Mapping[str, Any]) -> dict[str, Any] | None:
    """The Household Settings in ``htbw.household`` content; None if none were ever saved.

    Raises ``ValueError`` if the section is malformed, so configuration is read whole or not
    at all (fail closed), as for the records.
    """
    stored = content.get(SECTION_SETTINGS)
    if stored is None:
        return None
    if not isinstance(stored, dict) or not all(
        valid_setting(key, value) for key, value in stored.items()
    ):
        raise ValueError("Malformed household settings")
    return dict(stored)


def stored_settings(entry: Any) -> dict[str, Any] | None:
    """The Household Settings saved in the loaded ``htbw.household``; None if none or unknown.

    Read from the last verified document; a malformed section reads as unknown here (setup
    already refused it, ``records_from_content``).
    """
    stores = getattr(getattr(entry, "runtime_data", None), "stores", None)
    household = getattr(stores, "household", None)
    document = getattr(household, "document", None)
    if not isinstance(document, dict) or not isinstance(document.get("content"), dict):
        return None
    try:
        return settings_from_content(document["content"])
    except ValueError:
        return None


def household_setting(entry: Any, key: str) -> Any:
    """One Household Setting: as saved in ``htbw.household``, else as chosen at installation.

    The choice made when the Integration was added (DL-145) passes through the config entry
    only until ``htbw.household`` first holds it (DL-203); once held there, the entry's
    copy is never read. None while the household has not chosen.
    """
    held = stored_settings(entry)
    if held is not None and key in held:
        return held[key]
    value = getattr(entry, "options", {}).get(key)
    return value if valid_setting(key, value) else None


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
    unknown = (
        set(content)
        - set(_SECTIONS.values())
        - {SECTION_SETTINGS, SECTION_POSTURES, SECTION_CATALOG, SECTION_HOME_RESOURCES}
        - {SECTION_CONCIERGE, SECTION_PLACEMENT, SECTION_HISTORY, SECTION_ORIGINS}
        - {SECTION_LEARNED_BEHAVIOR, SECTION_ASSETS, SECTION_ASSET_TYPES}
        - set(PERSON_SECTIONS)
    )
    if unknown:
        raise ValueError(f"Unknown household sections: {sorted(unknown)}")
    settings_from_content(content)
    # The Person partition (DL-231): Person Setup and caretaker relationships.
    validate_person_content(content)
    # The household's Room Posture vocabulary (DL-236).
    posture_registry(content)
    # The capability catalog's last Refresh (DL-237).
    stored_catalog(content)
    # Where the household chose each capability belongs (DL-247).
    placements(content)
    # The Home's resources (DL-243).
    home_resources(content)
    # Personas and the conversation agents created for them (DL-243).
    validate_concierge(content)
    # What each Save changed (DL-279).
    change_history(content)
    # Learned behavior (DL-248, DL-300).
    learned_behavior(content)
    # What matters in the home, and what each of it is (DL-322, DL-329).
    assets(content)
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
