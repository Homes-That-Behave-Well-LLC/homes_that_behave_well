"""Configuration Recovery Foundation for Places and Merged Places (P-09; DEC-05, DL-190).

foundation-contract.md, *Recovery adaptation (P-09 preserved)*. Since WP-13 (Issue #232)
the household configuration is a set of records in ``htbw.household`` (``storage.py``).
This module keeps **recovery evidence only**: an exact copy of every Place and Merged
Place record, with the household generation it reflects, in the recovery Store, whose
key is kept (``htbw.merged_place_recovery``) and whose schema is versioned forward. It is
refreshed after every verified commit (M-2) and checked at every setup. It is never read
for ordinary behaviour, so it is not a second configuration registry (CR-1).

The configuration subentries, and their native Delete that bypassed the governed Unmerge,
are gone. The recovery triggers are adapted (DL-184, DL-191):

- **The native Area is deleted** (OP-04): a Place whose Area, or a Merged Place one of
  whose member Areas, no longer exists. The configuration is kept; a fixable Repairs
  issue offers **Reattach** to an existing Area the household chooses, or **Remove
  permanently**. Native Areas are never recreated, and nothing is ever associated with
  another Area because its name matches.
- **The configuration is lost**: a record that has evidence but is no longer in
  ``htbw.household`` without a governed change (for example an older file restored). A
  fixable issue offers **Restore** or **Remove permanently**, as P-09 did for a deleted
  Merged Place. A lost ``htbw.household`` (C2) is restored whole from this evidence by the
  Store layer's fix flow (``rebuild_household``), never partially.

The Household Settings held in ``htbw.household`` (PE-03, DL-203) have one evidence entry
of their own beside the records, refreshed the same way, so a restored ``htbw.household``
brings them back with the Places. They are never "lost" on their own: no governed change
removes them, and their evidence is only ever replaced by newer live settings.

Nothing happens without the household's explicit choice. A governed change that removes a
record (Unmerge, Reattach, Remove permanently) releases its evidence in the same step, so
it is never mistaken for a loss. Configuration recovery is not authorization recovery:
this evidence holds configuration only, never trust, credentials or secrets.

``RecoveryStore`` is the shared primitive (storage, verified writes, bounded events);
``ConfigurationRecovery`` is its consumer. The bounded event history is interim audit
evidence, not the BehavesWell Change Record capability (DL-104).
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
from collections.abc import Collection, Mapping
from enum import StrEnum
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, UnsupportedStorageVersionError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .commissioning import (
    CommissioningError,
    household_records,
    load_holder,
    merged_by_area,
    merged_record,
    parse_merged,
    place_record_for,
    validate_merge,
    validate_name,
)
from .const import (
    CONF_AREA_IDS,
    CONF_ASSIGNMENTS,
    CONF_ROOM_ID,
    DOMAIN,
    MERGED_ID_PREFIX,
    PLACE_ID_PREFIX,
    RECORD_MERGED,
    RECORD_PLACE,
    StoreCondition,
)
from .models import HTBWConfigEntry
from .storage import (
    SECTION_SETTINGS,
    PlaceRecord,
    RecordChange,
    put,
    remove,
    settings_from_content,
    stored_form,
    stored_settings,
)

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.merged_place_recovery"
STORAGE_VERSION = 1
# 1.1: Merged Place subentry snapshots (P-09). 1.2: Place and Merged Place records of
# htbw.household, with the household generation (WP-13); 1.1 files are migrated forward.
STORAGE_MINOR_VERSION = 2
MAX_EVENTS = 20

ISSUE_DELETED_PREFIX = "merged_place_deleted_"
ISSUE_PLACE_DELETED_PREFIX = "place_deleted_"
ISSUE_AREA_MISSING_PREFIX = "place_area_missing_"
ISSUE_UNPROTECTED = "merged_place_recovery_unavailable"
TRANSLATION_DELETED = {RECORD_MERGED: "merged_place_deleted", RECORD_PLACE: "place_deleted"}
TRANSLATION_AREA_MISSING = {
    RECORD_MERGED: "merged_place_area_missing",
    RECORD_PLACE: "place_area_missing",
}

DATA_RECOVERY: HassKey[dict[str, ConfigurationRecovery]] = HassKey(f"{DOMAIN}_recovery")


class RecoveryState(StrEnum):
    """A record's state: its configuration is live, or it went without a governed change."""

    TRACKING = "tracking"
    MISSING = "missing"


class RecoveryEvent(StrEnum):
    """Recovery-related events kept in the bounded history (Owner M-3)."""

    SNAPSHOT_CREATED = "snapshot_created"
    SNAPSHOT_UPDATED = "snapshot_updated"
    SNAPSHOT_RELEASED = "snapshot_released"
    MISSING_DETECTED = "missing_detected"
    ISSUE_CREATED = "repairs_issue_created"
    AREA_MISSING_DETECTED = "area_missing_detected"
    AREA_MISSING_RESOLVED = "area_missing_resolved"
    REATTACH_REQUESTED = "reattach_requested"
    REATTACH_SUCCEEDED = "reattach_succeeded"
    RESTORE_REQUESTED = "restore_requested"
    RESTORE_REJECTED = "restore_rejected"
    RESTORE_SUCCEEDED = "restore_succeeded"
    REMOVAL_REQUESTED = "removal_requested"
    REMOVAL_CONFIRMED = "removal_confirmed"
    RECOVERY_FAILED = "recovery_failed"
    EVIDENCE_REBUILT = "evidence_rebuilt"
    MIGRATED = "migrated"


# Why a restore or reattach cannot go ahead, grouped into what the household can act on.
# Every reason is a Repairs abort reason ``restore_<reason>``; the evidence and issue stay.
_REJECTION = {
    "unknown_area": "areas_missing",
    "too_few": "areas_missing",
    "no_floor": "floor",
    "floor_mismatch": "floor",
    "already_merged": "already_merged",
    "name_taken": "name_taken",
    "already_active": "already_active",
    "already_configured": "already_configured",
}


# --- Shared primitives ------------------------------------------------------------------


def _normalized(value: Any) -> Any:
    """A JSON-shaped deep copy, so stored, compared and fingerprinted forms agree."""
    return json.loads(json.dumps(value))


def snapshot(record: PlaceRecord) -> dict[str, Any]:
    """An exact, JSON-shaped copy of a record's recoverable content."""
    content: dict[str, Any] = _normalized(
        {"kind": record.kind, "key": record.key, "title": record.title, "data": dict(record.data)}
    )
    return content


def fingerprint(content: Mapping[str, Any]) -> str:
    """A stable digest of a snapshot: canonical JSON, SHA-256."""
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return f"sha256:{hashlib.sha256(canonical.encode()).hexdigest()}"


class RecoveryMigrationError(HomeAssistantError):
    """Stored recovery evidence could not be migrated forward (C8)."""


def _migrate_1_1(data: dict[str, Any]) -> dict[str, Any]:
    """1.1 → 1.2: Merged Place subentry snapshots become Merged Place record snapshots.

    The subentry's identity, title and data are kept exactly; its ``subentry_id`` is
    retired, as the subentry is. A record whose old fingerprint does not match its content
    keeps a fingerprint that cannot match, so it is never restored.
    """
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        raise RecoveryMigrationError("Unexpected recovery evidence shape")
    for section in entries.values():
        records = section.get("records") if isinstance(section, dict) else None
        if not isinstance(records, dict):
            continue
        for merged_id, record in records.items():
            old = record.get("snapshot") if isinstance(record, dict) else None
            if not isinstance(old, dict) or old.get("subentry_type") != "merged_room":
                continue
            valid = record.get("fingerprint") == fingerprint(old)
            new = {
                "kind": RECORD_MERGED,
                "key": old.get("unique_id"),
                "title": old.get("title"),
                "data": old.get("data"),
            }
            record.pop("last_subentry_id", None)
            record["snapshot"] = new
            record["fingerprint"] = fingerprint(new) if valid else "sha256:invalid"
            record.setdefault("generation", None)
            record.setdefault("area_missing_since", None)
            _LOGGER.info("BehavesWell Core migrated recovery evidence for %s", merged_id)
        events = section.get("events")
        if isinstance(events, list):
            events.append(
                {"at": dt_util.utcnow().isoformat(), "kind": RecoveryEvent.MIGRATED.value}
                | {"subject": "all", "detail": "1.1_to_1.2"}
            )
    return data


class _RecoveryHelperStore(Store[dict[str, Any]]):
    """Home Assistant's Store with the recovery schema's forward migration."""

    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: dict[str, Any]
    ) -> dict[str, Any]:
        if (old_major_version, old_minor_version) > (self.version, self.minor_version):
            raise UnsupportedStorageVersionError(self.key, old_major_version, self.version)
        if (old_major_version, old_minor_version) == (1, 1):
            return _migrate_1_1(old_data)
        raise RecoveryMigrationError(f"No migration from {old_major_version}.{old_minor_version}")


class RecoveryStore:
    """One household entry's recovery records and bounded events, in a ``Store``.

    Evidence only. Other entries' sections in the same file are kept untouched and never
    read. A write is confirmed by reading it back, because ``Store.async_save`` logs a
    failed write rather than raising it.
    """

    def __init__(self, hass: HomeAssistant, key: str, entry_id: str) -> None:
        """Bind the store; nothing is read until ``async_load``."""
        self._store: Store[dict[str, Any]] = _RecoveryHelperStore(
            hass,
            STORAGE_VERSION,
            key,
            private=True,
            minor_version=STORAGE_MINOR_VERSION,
            atomic_writes=True,
        )
        self.entry_id = entry_id
        self.records: dict[str, Any] = {}
        # Evidence of the Household Settings (DL-203); None while none were saved.
        self.settings: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []
        self._others: dict[str, Any] = {}
        self.loaded = False
        self.verified = False
        # Set from the household entry's initialization marker before loading (WP-13A).
        self.marked = False
        self.condition = StoreCondition.NOT_LOADED

    async def async_load(self) -> bool:
        """Load this entry's section; refuse (and never overwrite) anything unreadable.

        Core moves an undecodable file aside and reports it itself. An empty store starts
        clean only on a first run; once the store is marked as initialized, an empty
        result means the evidence was lost (C4): nothing is written and protection stays
        off until the household acknowledges the loss in Repairs. A store from a newer
        version, or one whose shape is not ours, is left on disk untouched and protection
        stays off.
        """
        try:
            raw = await self._store.async_load()
        except UnsupportedStorageVersionError as err:
            _LOGGER.error("BehavesWell Core could not read its recovery records: %s", err)
            self.condition = StoreCondition.NEWER_VERSION
            return False
        except RecoveryMigrationError as err:
            _LOGGER.error("BehavesWell Core could not migrate its recovery records: %s", err)
            self.condition = StoreCondition.MIGRATION_FAILED
            return False
        except HomeAssistantError as err:
            _LOGGER.error("BehavesWell Core could not read its recovery records: %s", err)
            self.condition = StoreCondition.UNREADABLE
            return False
        if raw is None and self.marked:
            _LOGGER.error(
                "BehavesWell Core recovery records were saved before but are now missing or "
                "corrupt; they are not started again until the loss is acknowledged in Repairs"
            )
            self.condition = StoreCondition.LOST
            return False
        entries = {} if raw is None else raw.get("entries") if isinstance(raw, dict) else None
        if not isinstance(entries, dict):
            _LOGGER.error("BehavesWell Core recovery records have an unexpected shape")
            self.condition = StoreCondition.INVALID
            return False
        section = entries.get(self.entry_id, {"records": {}, "events": []})
        if (
            not isinstance(section, dict)
            or not isinstance(section.get("records"), dict)
            or not isinstance(section.get("events"), list)
        ):
            _LOGGER.error("BehavesWell Core recovery records have an unexpected shape")
            self.condition = StoreCondition.INVALID
            return False
        self._others = {k: v for k, v in entries.items() if k != self.entry_id}
        self.records = dict(section["records"])
        settings = section.get("settings")
        self.settings = settings if isinstance(settings, dict) else None
        self.events = [e for e in section["events"] if isinstance(e, dict)][-MAX_EVENTS:]
        self.loaded = self.verified = True
        self.condition = StoreCondition.NEW if raw is None else StoreCondition.READY
        return True

    @callback
    def start_after_loss(self) -> None:
        """C4: the household acknowledged the lost evidence; start an empty record set.

        Only the Repairs fix flow calls this. The caller rebuilds evidence from current
        configuration and saves it.
        """
        self.records, self.events, self._others = {}, [], {}
        self.settings = None
        self.loaded, self.verified = True, False
        self.condition = StoreCondition.READY

    def _payload(self) -> dict[str, Any]:
        section: dict[str, Any] = {"records": self.records, "events": self.events}
        if self.settings is not None:
            section["settings"] = self.settings
        payload: dict[str, Any] = _normalized({"entries": {**self._others, self.entry_id: section}})
        return payload

    @callback
    def event(self, kind: RecoveryEvent, subject: str, detail: str | None = None) -> None:
        """Append an event, keeping the latest ``MAX_EVENTS``; log it without data."""
        self.events.append(
            {"at": dt_util.utcnow().isoformat(), "kind": kind.value, "subject": subject}
            | ({"detail": detail} if detail else {})
        )
        del self.events[:-MAX_EVENTS]
        _LOGGER.info("BehavesWell Core recovery: %s (%s)", kind.value, detail or "-")

    async def async_save(self) -> bool:
        """Write and read back; ``verified`` says whether the evidence on disk is current."""
        if not self.loaded:
            self.verified = False
            return False
        payload = self._payload()
        await self._store.async_save(payload)
        try:
            stored = await self._store.async_load()
        except HomeAssistantError:
            stored = None
        self.verified = stored == payload
        if not self.verified:
            _LOGGER.error("BehavesWell Core could not confirm its recovery records were saved")
        return self.verified

    async def async_remove_all(self) -> None:
        """Delete the whole store, readable or not (Integration removal only, M-6, RM-2).

        Only one household entry can exist, so everything in the store belongs to the
        Integration being removed, including an unreadable store or a section an
        earlier household entry left behind.
        """
        self.records, self.events, self._others = {}, [], {}
        self.settings = None
        await self._store.async_remove()
        self.loaded = self.verified = False
        self.condition = StoreCondition.NOT_LOADED


# --- Evidence ---------------------------------------------------------------------------


def _listed(source: Mapping[str, Any], key: str) -> list[Any]:
    value = source.get(key)
    return value if isinstance(value, list) else []


def _issue_suffix(record_id: str) -> str:
    return hashlib.sha256(record_id.encode()).hexdigest()[:24]


def deleted_issue_id(record_id: str) -> str:
    """The Repairs issue for one lost record (stable, opaque)."""
    prefix = (
        ISSUE_DELETED_PREFIX
        if record_id.startswith(MERGED_ID_PREFIX)
        else (ISSUE_PLACE_DELETED_PREFIX)
    )
    return f"{prefix}{_issue_suffix(record_id)}"


def area_issue_id(record_id: str) -> str:
    """The Repairs issue for one record whose native Area was deleted (stable, opaque)."""
    return f"{ISSUE_AREA_MISSING_PREFIX}{_issue_suffix(record_id)}"


def _evidence(record: PlaceRecord, generation: int | None) -> dict[str, Any]:
    content = snapshot(record)
    return {
        "state": RecoveryState.TRACKING.value,
        "snapshot": content,
        "fingerprint": fingerprint(content),
        "generation": generation,
        "recorded_at": dt_util.utcnow().isoformat(),
        "missing_since": None,
        "area_missing_since": None,
    }


def record_from_evidence(record_id: str, evidence: Any) -> PlaceRecord | None:
    """The record valid evidence would restore, or None if the evidence is unusable.

    Valid means: the expected shape, a fingerprint that matches its content, an identity
    of the right kind, and data the Place or Merged Place parser accepts.
    """
    if not isinstance(evidence, dict):
        return None
    content = evidence.get("snapshot")
    if (
        not isinstance(content, dict)
        or evidence.get("fingerprint") != fingerprint(content)
        or not isinstance(content.get("key"), str)
        or not isinstance(content.get("title"), str)
        or not isinstance(content.get("data"), dict)
    ):
        return None
    kind, key = content.get("kind"), content["key"]
    if kind == RECORD_MERGED and key == record_id and key.startswith(MERGED_ID_PREFIX):
        record = PlaceRecord(RECORD_MERGED, key, key, content["title"], content["data"])
    elif (
        kind == RECORD_PLACE
        and record_id.startswith(PLACE_ID_PREFIX)
        and not key.startswith(MERGED_ID_PREFIX)
    ):
        record = PlaceRecord(RECORD_PLACE, key, record_id, content["title"], content["data"])
    else:
        return None
    try:
        if record.is_merged:
            parse_merged(record)
        load_holder(record.key, record)
    except KeyError, TypeError, ValueError:
        return None
    return record


def settings_from_evidence(evidence: Any) -> dict[str, Any] | None:
    """The Household Settings valid evidence would restore, or None if it is unusable."""
    if not isinstance(evidence, dict):
        return None
    content = evidence.get("snapshot")
    if not isinstance(content, dict) or evidence.get("fingerprint") != fingerprint(content):
        return None
    try:
        return settings_from_content({SECTION_SETTINGS: content})
    except ValueError:
        return None


def rebuild_household(
    records: Mapping[str, Any], settings: Mapping[str, Any] | None = None
) -> tuple[dict[str, Any], int] | str:
    """C2: the whole configuration rebuilt from evidence, or why it cannot be.

    Record by record, never partial: if any record or the Household Settings cannot be
    rebuilt exactly, or two records claim the same Area or name, nothing is rebuilt and the
    reason is returned. The generation continues past the newest one the evidence reflects.
    """
    if not records and settings is None:
        return "no_evidence"
    content: dict[str, Any] = {"places": {}, "merged": {}}
    generation = 0
    if settings is not None:
        restored = settings_from_evidence(settings)
        if restored is None:
            return "record_invalid"
        content[SECTION_SETTINGS] = restored
        recorded = settings.get("generation")
        if isinstance(recorded, int) and not isinstance(recorded, bool):
            generation = recorded
    titles: set[str] = set()
    for record_id, evidence in records.items():
        record = record_from_evidence(record_id, evidence)
        if record is None:
            return "record_invalid"
        section = content["merged"] if record.is_merged else content["places"]
        if record.key in section:
            return "conflict"
        if record.is_merged:
            if record.title.casefold() in titles:
                return "conflict"
            titles.add(record.title.casefold())
        section[record.key] = stored_form(record)
        recorded = evidence.get("generation")
        if isinstance(recorded, int) and not isinstance(recorded, bool):
            generation = max(generation, recorded)
    members = [
        area_id for merged in content["merged"].values() for area_id in merged["data"]["area_ids"]
    ]
    if len(members) != len(set(members)):
        return "conflict"
    return content, generation + 1


def missing_areas(hass: HomeAssistant, record: PlaceRecord) -> list[str]:
    """The native Areas a live record references that no longer exist (OP-04)."""
    areas = ar.async_get(hass)
    if record.is_merged:
        try:
            area_ids: Collection[str] = parse_merged(record).area_ids
        except KeyError, TypeError, ValueError:
            return []
    else:
        area_ids = (record.key,)
    return [area_id for area_id in area_ids if areas.async_get_area(area_id) is None]


def _with_room(record: PlaceRecord, area_id: str) -> PlaceRecord:
    """A Place record moved to another Area: its Room Interaction records follow it."""
    data = copy.deepcopy(dict(record.data))
    data[CONF_ROOM_ID] = area_id
    data[CONF_ASSIGNMENTS] = [
        {**item, "room_id": area_id} if isinstance(item, dict) else item
        for item in _listed(data, CONF_ASSIGNMENTS)
    ]
    return PlaceRecord(RECORD_PLACE, area_id, record.record_id, record.title, data)


class ConfigurationRecovery:
    """Recovery evidence, detection and the household's choices for Places (P-09)."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """One instance per household entry; it outlives reloads (``DATA_RECOVERY``)."""
        self.hass = hass
        self.store = RecoveryStore(hass, STORAGE_KEY, entry_id)

    @property
    def protected(self) -> bool:
        """Whether the evidence on disk is known to match the live configuration."""
        return self.store.loaded and self.store.verified

    def evidence(self, record_id: str) -> dict[str, Any] | None:
        """One record's evidence, if any."""
        evidence = self.store.records.get(record_id)
        return evidence if isinstance(evidence, dict) else None

    def kind(self, record_id: str) -> str:
        """Whether the record is a Place or a Merged Place."""
        return RECORD_MERGED if record_id.startswith(MERGED_ID_PREFIX) else RECORD_PLACE

    # -- Evidence -----------------------------------------------------------------------

    @callback
    def track(self, record: PlaceRecord, generation: int | None) -> bool:
        """Copy a live record into its evidence; True if the evidence changed (M-2)."""
        if not self.store.loaded:
            return False
        current = self.evidence(record.record_id)
        new = _evidence(record, generation)
        if (
            current is not None
            and current.get("state") == RecoveryState.TRACKING
            and current.get("fingerprint") == new["fingerprint"]
            and isinstance(current.get("snapshot"), dict)
            and fingerprint(current["snapshot"]) == new["fingerprint"]
        ):
            if current.get("generation") != generation:
                current["generation"] = generation
                return True
            return False
        if current is not None:
            new["area_missing_since"] = current.get("area_missing_since")
        self.store.records[record.record_id] = new
        self.store.event(
            RecoveryEvent.SNAPSHOT_CREATED if current is None else RecoveryEvent.SNAPSHOT_UPDATED,
            record.record_id,
        )
        return True

    @callback
    def track_settings(self, settings: Mapping[str, Any] | None, generation: int | None) -> bool:
        """Copy the live Household Settings into their evidence; True if it changed (M-2).

        Settings that are absent leave any evidence untouched: nothing removes them.
        """
        if not self.store.loaded or settings is None:
            return False
        content: dict[str, Any] = _normalized(dict(settings))
        new = {
            "snapshot": content,
            "fingerprint": fingerprint(content),
            "generation": generation,
            "recorded_at": dt_util.utcnow().isoformat(),
        }
        current = self.store.settings
        if (
            current is not None
            and current.get("fingerprint") == new["fingerprint"]
            and settings_from_evidence(current) is not None
        ):
            if current.get("generation") != generation:
                current["generation"] = generation
                return True
            return False
        self.store.settings = new
        self.store.event(
            RecoveryEvent.SNAPSHOT_CREATED if current is None else RecoveryEvent.SNAPSHOT_UPDATED,
            "household_settings",
        )
        return True

    @callback
    def release(self, record_id: str, reason: str) -> None:
        """A governed change removed the record: its evidence goes with it, never 'missing'."""
        if self.store.records.pop(record_id, None) is not None:
            self.store.event(RecoveryEvent.SNAPSHOT_RELEASED, record_id, reason)

    async def async_commit(self, entry: HTBWConfigEntry) -> bool:
        """Save the records, then report protection through Repairs; True if verified."""
        saved = await self.store.async_save()
        self._project_protection(entry)
        return saved

    async def async_rebuild_after_loss(self, entry: HTBWConfigEntry) -> bool:
        """C4: after the household acknowledged the loss, rebuild from current configuration.

        Open recovery cases in the lost evidence cannot be recovered; every live record is
        copied again and saved. True once the new evidence is verified.
        """
        if self.store.condition is not StoreCondition.LOST:
            return False
        self.store.start_after_loss()
        self.store.event(RecoveryEvent.EVIDENCE_REBUILT, "all", "loss_acknowledged")
        await self.async_reconcile(entry)
        return self.protected

    # -- Detection ----------------------------------------------------------------------

    async def async_reconcile(
        self, entry: HTBWConfigEntry, released: Mapping[str, str] | None = None
    ) -> None:
        """After every verified commit and at every setup: compare evidence with the live
        configuration (M-2, CR-7).

        ``released`` names the records a governed change removed, with the reason. A live
        record refreshes its evidence (the live configuration is authoritative). Evidence
        whose record is gone without a governed change becomes ``missing``. A live record
        whose native Area was deleted opens an Area case. Each gets a fixable Repairs
        issue. Nothing is restored, reattached or discarded here.
        """
        if not self.store.loaded and not await self.store.async_load():
            self._project_protection(entry)
            return
        stores = getattr(getattr(entry, "runtime_data", None), "stores", None)
        generation = stores.household.generation if stores is not None else None
        changed = False
        for record_id, reason in (released or {}).items():
            changed |= record_id in self.store.records
            self.release(record_id, reason)
        live = {record.record_id: record for record in household_records(entry)}
        for record in live.values():
            changed |= self.track(record, generation)
        changed |= self.track_settings(stored_settings(entry), generation)
        now = dt_util.utcnow().isoformat()
        for record_id, evidence in list(self.store.records.items()):
            if record_id in live:
                gone = missing_areas(self.hass, live[record_id])
                since = evidence.get("area_missing_since")
                if gone and since is None:
                    evidence["area_missing_since"] = now
                    self.store.event(RecoveryEvent.AREA_MISSING_DETECTED, record_id)
                    self.store.event(RecoveryEvent.ISSUE_CREATED, record_id, "area_missing")
                    changed = True
                elif not gone and since is not None:
                    evidence["area_missing_since"] = None
                    self.store.event(RecoveryEvent.AREA_MISSING_RESOLVED, record_id)
                    changed = True
                continue
            if not isinstance(evidence, dict):
                evidence = self.store.records[record_id] = {
                    "state": "invalid",
                    "content": evidence,
                }
            if evidence.get("state") != RecoveryState.MISSING:
                evidence["state"] = RecoveryState.MISSING.value
                evidence["missing_since"] = now
                evidence["area_missing_since"] = None
                self.store.event(RecoveryEvent.MISSING_DETECTED, record_id)
                self.store.event(RecoveryEvent.ISSUE_CREATED, record_id)
                changed = True
                _LOGGER.warning(
                    "A BehavesWell Core Place configuration is no longer in the household "
                    "configuration without a governed change; its recovery evidence is "
                    "kept and Repairs offers restoration"
                )
        self._project_issues(entry, live)
        if changed or not self.store.verified:
            await self.store.async_save()
        self._project_protection(entry)

    @callback
    def _project_issues(self, entry: HTBWConfigEntry, live: Mapping[str, PlaceRecord]) -> None:
        """One fixable issue per open case; none for anything else (DL-65)."""
        registry = ir.async_get(self.hass)
        wanted: set[str] = set()
        for record_id, evidence in self.store.records.items():
            if not isinstance(evidence, dict):
                continue
            kind = self.kind(record_id)
            if record_id in live:
                if evidence.get("area_missing_since") is None:
                    continue
                issue_id = area_issue_id(record_id)
                translation = TRANSLATION_AREA_MISSING[kind]
                severity = ir.IssueSeverity.WARNING
            elif evidence.get("state") == RecoveryState.MISSING:
                issue_id = deleted_issue_id(record_id)
                translation = TRANSLATION_DELETED[kind]
                severity = ir.IssueSeverity.WARNING
            else:
                continue
            wanted.add(issue_id)
            existing = registry.async_get_issue(DOMAIN, issue_id)
            if existing is not None and existing.active:
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                config_entry_id=entry.entry_id,
                data={"entry_id": entry.entry_id, "record_id": record_id},
                is_fixable=True,
                is_persistent=False,
                severity=severity,
                translation_key=translation,
                translation_placeholders=self.placeholders(record_id),
            )
        prefixes = (ISSUE_DELETED_PREFIX, ISSUE_PLACE_DELETED_PREFIX, ISSUE_AREA_MISSING_PREFIX)
        for domain, issue_id in list(registry.issues):
            if domain == DOMAIN and issue_id.startswith(prefixes) and issue_id not in wanted:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    @callback
    def _project_protection(self, entry: HTBWConfigEntry) -> None:
        """Say so in Repairs whenever the evidence on disk cannot be relied on.

        Lost evidence (C4) has its own fixable issue, raised by the Store layer, so this
        general issue is not shown as well.
        """
        if self.protected or self.store.condition is StoreCondition.LOST:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_UNPROTECTED)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_UNPROTECTED,
            config_entry_id=entry.entry_id,
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UNPROTECTED,
        )

    @callback
    def placeholders(self, record_id: str) -> dict[str, str]:
        """What the household is told: the name, its Areas and what can be restored."""
        evidence = self.evidence(record_id) or {}
        content: dict[str, Any] = (
            evidence["snapshot"] if isinstance(evidence.get("snapshot"), dict) else {}
        )
        data: dict[str, Any] = content["data"] if isinstance(content.get("data"), dict) else {}
        areas = ar.async_get(self.hass)
        area_ids = (
            _listed(data, CONF_AREA_IDS)
            if self.kind(record_id) == RECORD_MERGED
            else [content.get("key")]
        )
        names: list[str] = []
        missing: list[str] = []
        for area_id in (str(a) for a in area_ids if a):
            if (area := areas.async_get_area(area_id)) is not None:
                names.append(area.name)
                continue
            # Home Assistant no longer knows the deleted Area's name: say which Area it
            # was by the Place it held, never by matching a name to another Area.
            label = self._place_title_for(area_id)
            missing.append(label or "an Area that no longer exists")
            names.append(f"{label} (deleted)" if label else "a deleted Area")
        groups = [g for g in _listed(data, "vocabulary") if isinstance(g, dict)]
        resources = {
            str(target)
            for group in groups
            for key in ("entity_ids", "device_ids")
            for target in _listed(group, key)
        }
        function_names = data.get("function_names")
        default = "Merged Place" if self.kind(record_id) == RECORD_MERGED else "Place"
        return {
            "name": str(content.get("title") or default),
            "areas": ", ".join(names) or "none recorded",
            "missing": ", ".join(missing) or "none",
            "vocabulary": str(len(groups)),
            "resources": str(len(resources)),
            "interaction": str(len(_listed(data, CONF_ASSIGNMENTS))),
            "names": str(len(function_names) if isinstance(function_names, dict) else 0),
        }

    def _place_title_for(self, area_id: str) -> str | None:
        """The recorded title of the Place whose Area this was, if one is recorded."""
        for evidence in self.store.records.values():
            content = evidence.get("snapshot") if isinstance(evidence, dict) else None
            if (
                isinstance(content, dict)
                and content.get("kind") == RECORD_PLACE
                and content.get("key") == area_id
                and isinstance(content.get("title"), str)
                and content["title"]
            ):
                return str(content["title"])
        return None

    # -- The household's choices: a lost record -------------------------------------------

    def is_missing(self, record_id: str) -> bool:
        """Whether the record's configuration is lost (Restore or Remove permanently)."""
        evidence = self.evidence(record_id)
        return evidence is not None and evidence.get("state") == RecoveryState.MISSING

    @callback
    def restore_problem(self, entry: HTBWConfigEntry, record_id: str) -> str | None:
        """Why the record cannot be restored as it is, or None. Never substitutes."""
        if any(r.record_id == record_id for r in household_records(entry)):
            return "already_active"
        if not self.is_missing(record_id):
            return "record_invalid"
        record = record_from_evidence(record_id, self.evidence(record_id))
        if record is None:
            return "record_invalid"
        if not record.is_merged:
            if ar.async_get(self.hass).async_get_area(record.key) is None:
                return "areas_missing"
            if place_record_for(entry, record.key) is not None:
                return "already_configured"
            return None
        if merged_record(entry, record.key) is not None:
            return "already_active"
        area_ids = record.data[CONF_AREA_IDS]
        try:
            if validate_merge(self.hass, entry, area_ids) != area_ids:
                return "record_invalid"
            if validate_name(entry, record.title) != record.title:
                return "record_invalid"
        except CommissioningError as err:
            return _REJECTION.get(err.code, "record_invalid")
        return None

    @callback
    def restore_changes(self, entry: HTBWConfigEntry, record_id: str) -> list[RecordChange]:
        """The record exactly as recorded, to commit; raises if it cannot be restored."""
        if (problem := self.restore_problem(entry, record_id)) is not None:
            raise CommissioningError(f"restore_{problem}")
        record = record_from_evidence(record_id, self.evidence(record_id))
        if record is None:  # restore_problem already refuses this
            raise CommissioningError("restore_record_invalid")
        return [put(record, None)]

    @callback
    def verify_restored(self, entry: HTBWConfigEntry, record_id: str) -> bool:
        """True if the live record now matches its evidence exactly; closes the case."""
        evidence = self.evidence(record_id)
        live = next((r for r in household_records(entry) if r.record_id == record_id), None)
        if evidence is None or live is None:
            return False
        if fingerprint(snapshot(live)) != evidence.get("fingerprint"):
            self.store.event(RecoveryEvent.RECOVERY_FAILED, record_id, "verification_failed")
            return False
        evidence.update(
            state=RecoveryState.TRACKING.value,
            recorded_at=dt_util.utcnow().isoformat(),
            missing_since=None,
        )
        self.store.event(RecoveryEvent.RESTORE_SUCCEEDED, record_id)
        return True

    @callback
    def discard(self, record_id: str) -> Any:
        """Remove one lost record's evidence, as the household confirmed; return it."""
        evidence = self.store.records.pop(record_id, None)
        if evidence is not None:
            self.store.event(RecoveryEvent.REMOVAL_CONFIRMED, record_id)
        return evidence

    @callback
    def reinstate(self, record_id: str, evidence: Any) -> None:
        """Put discarded evidence back when its removal could not be saved."""
        if evidence is not None:
            self.store.records[record_id] = evidence

    # -- The household's choices: a deleted native Area -----------------------------------

    def live_record(self, entry: HTBWConfigEntry, record_id: str) -> PlaceRecord | None:
        """The live record with this identity, if any."""
        return next((r for r in household_records(entry) if r.record_id == record_id), None)

    def area_case_open(self, entry: HTBWConfigEntry, record_id: str) -> bool:
        """Whether the record is live and references a deleted native Area."""
        record = self.live_record(entry, record_id)
        return record is not None and bool(missing_areas(self.hass, record))

    @callback
    def reattach_changes(
        self, entry: HTBWConfigEntry, record_id: str, area_id: Any
    ) -> list[RecordChange]:
        """Reattach to an existing Area the household chose; raises if not allowed.

        A Place moves to the chosen Area, which must exist and have no Place of its own;
        its Room Interaction records follow it. A Merged Place replaces one deleted member
        with the chosen Area under the merge rules (one Floor, no other Merged Place).
        Native Areas are never created and nothing is matched by name.
        """
        record = self.live_record(entry, record_id)
        if record is None:
            raise CommissioningError("already_resolved")
        gone = missing_areas(self.hass, record)
        if not gone:
            raise CommissioningError("already_resolved")
        if not isinstance(area_id, str) or ar.async_get(self.hass).async_get_area(area_id) is None:
            raise CommissioningError("unknown_area")
        if not record.is_merged:
            if place_record_for(entry, area_id) is not None:
                raise CommissioningError("already_configured")
            return [remove(record), put(_with_room(record, area_id), None)]
        merged = parse_merged(record)
        if area_id in merged.area_ids:
            raise CommissioningError("already_merged")
        if (other := merged_by_area(entry).get(area_id)) is not None and (
            other.merged_id != merged.merged_id
        ):
            raise CommissioningError("already_merged")
        members = [area_id if a == gone[0] else a for a in merged.area_ids]
        remaining = [a for a in members if a not in gone[1:]]
        self._validate_reattached_floor(remaining)
        data = {**copy.deepcopy(dict(record.data)), CONF_AREA_IDS: members}
        return [put(PlaceRecord(RECORD_MERGED, record.key, record.key, record.title, data), record)]

    def _validate_reattached_floor(self, area_ids: list[str]) -> None:
        areas = ar.async_get(self.hass)
        floors = fr.async_get(self.hass)
        floor_ids: set[str] = set()
        for area_id in area_ids:
            area = areas.async_get_area(area_id)
            if area is None:
                continue
            if not area.floor_id or floors.async_get_floor(area.floor_id) is None:
                raise CommissioningError("no_floor")
            floor_ids.add(area.floor_id)
        if len(floor_ids) > 1:
            raise CommissioningError("floor_mismatch")

    @callback
    def remove_changes(self, entry: HTBWConfigEntry, record_id: str) -> list[RecordChange]:
        """Remove a live record whose Area was deleted, as the household confirmed.

        A Merged Place's own record goes; its member Areas keep their own Places.
        """
        record = self.live_record(entry, record_id)
        if record is None or not missing_areas(self.hass, record):
            raise CommissioningError("already_resolved")
        return [remove(record)]

    @callback
    def diagnostics(self) -> dict[str, Any]:
        """Counts and event kinds only: no identifiers, names or configuration."""
        records = [r for r in self.store.records.values() if isinstance(r, dict)]
        states = [r.get("state") for r in records]
        return {
            "loaded": self.store.loaded,
            "protected": self.protected,
            "tracking": states.count(RecoveryState.TRACKING.value),
            "missing": states.count(RecoveryState.MISSING.value),
            "area_missing": sum(1 for r in records if r.get("area_missing_since")),
            "household_settings_protected": self.store.settings is not None,
            "events": [{"at": e.get("at"), "kind": e.get("kind")} for e in self.store.events],
        }


# --- Lifecycle helpers ------------------------------------------------------------------


@callback
def recovery_for(hass: HomeAssistant, entry_id: str) -> ConfigurationRecovery | None:
    """The recovery instance for a household entry, if setup created one."""
    return hass.data.get(DATA_RECOVERY, {}).get(entry_id)


@callback
def async_get_recovery(hass: HomeAssistant, entry: HTBWConfigEntry) -> ConfigurationRecovery:
    """The entry's recovery instance, created once and kept across reloads."""
    instances = hass.data.setdefault(DATA_RECOVERY, {})
    if entry.entry_id not in instances:
        instances[entry.entry_id] = ConfigurationRecovery(hass, entry.entry_id)
    return instances[entry.entry_id]


async def async_remove_recovery(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """The household deleted the Integration: delete its recovery evidence too.

    DL-179 M-6, Option A (Owner decision, 2026-12-11), RM-2. Deliberately removing the
    whole Integration removes the recovery evidence it owns. That is different from losing
    one record, whose evidence is kept for Repairs.
    """
    recovery = hass.data.get(DATA_RECOVERY, {}).pop(entry.entry_id, None)
    store = recovery.store if recovery else RecoveryStore(hass, STORAGE_KEY, entry.entry_id)
    await store.async_remove_all()
    ir.async_delete_issue(hass, DOMAIN, ISSUE_UNPROTECTED)
