"""Configuration Recovery Foundation, first used for Merged Places (Owner M-1 – M-8, #226).

A Merged Place is a ``merged_room`` config subentry (DL-162), and that subentry is the
only authority over it. Home Assistant lets an administrator delete a subentry from the
Integration page with no veto or pre-delete hook, which bypasses the governed Unmerge.
This module keeps **recovery evidence only**: an exact copy of each Merged Place
subentry in a Home Assistant ``Store``, written after every governed change and checked
at every setup. It is never read for ordinary behaviour (Places, discovery, Room
Interaction and Room Environment read the subentries), so it is not a second
configuration registry.

After an unexpected deletion the record turns ``missing`` and a fixable Repairs issue
asks the household to **Restore** or **Remove permanently**; nothing happens without
that choice. A governed Unmerge releases its record before the subentry is removed, so
it is never mistaken for a deletion.

``RecoveryStore`` is the shared primitive (storage, verified writes, bounded events);
``MergedPlaceRecovery`` is the only consumer. Individual Places, People and Assets are
not covered (Owner direction M-5, M-8).

Write ordering: a governed change commits the subentry in memory (Core saves its own
file on a short delay); the same callback, with no await in between, updates the
in-memory record, then awaits a Store write that is read back to verify it. A crash
between the two writes is resolved at the next setup, where the live subentry always
wins: a record is refreshed from a live subentry, never the reverse. The bounded event
history is interim audit evidence, not the BehavesWell Change Record capability
(DL-104), which does not exist yet.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from enum import StrEnum
from types import MappingProxyType
from typing import Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, UnsupportedStorageVersionError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .commissioning import (
    CommissioningError,
    load_holder,
    merged_subentry,
    parse_merged,
    validate_merge,
    validate_name,
)
from .const import DOMAIN, MERGED_ID_PREFIX, SUBENTRY_TYPE_MERGED_ROOM, StoreCondition
from .models import HTBWConfigEntry
from .storage import merged_subentries

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.merged_place_recovery"
STORAGE_VERSION = 1
STORAGE_MINOR_VERSION = 1
MAX_EVENTS = 20

ISSUE_DELETED_PREFIX = "merged_place_deleted_"
ISSUE_UNPROTECTED = "merged_place_recovery_unavailable"
TRANSLATION_DELETED = "merged_place_deleted"

DATA_RECOVERY: HassKey[dict[str, MergedPlaceRecovery]] = HassKey(f"{DOMAIN}_recovery")


class RecoveryState(StrEnum):
    """A record's state: its subentry is live, or it disappeared without an Unmerge."""

    TRACKING = "tracking"
    MISSING = "missing"


class RecoveryEvent(StrEnum):
    """Recovery-related events kept in the bounded history (Owner M-3)."""

    SNAPSHOT_CREATED = "snapshot_created"
    SNAPSHOT_UPDATED = "snapshot_updated"
    SNAPSHOT_RELEASED = "snapshot_released"
    MISSING_DETECTED = "missing_detected"
    ISSUE_CREATED = "repairs_issue_created"
    RESTORE_REQUESTED = "restore_requested"
    RESTORE_REJECTED = "restore_rejected"
    RESTORE_SUCCEEDED = "restore_succeeded"
    REMOVAL_REQUESTED = "removal_requested"
    REMOVAL_CONFIRMED = "removal_confirmed"
    RECOVERY_FAILED = "recovery_failed"
    EVIDENCE_REBUILT = "evidence_rebuilt"


# Why a restore cannot go ahead, grouped into what the household can act on. Every
# reason is a Repairs abort reason ``restore_<reason>``; the evidence and issue stay.
_REJECTION = {
    "unknown_area": "areas_missing",
    "too_few": "areas_missing",
    "no_floor": "floor",
    "floor_mismatch": "floor",
    "already_merged": "already_merged",
    "name_taken": "name_taken",
    "already_active": "already_active",
}


# --- Shared primitives ------------------------------------------------------------------


def _normalized(value: Any) -> Any:
    """A JSON-shaped deep copy, so stored, compared and fingerprinted forms agree."""
    return json.loads(json.dumps(value))


def snapshot(subentry: ConfigSubentry) -> dict[str, Any]:
    """An exact, JSON-shaped copy of a subentry's recoverable content."""
    content: dict[str, Any] = _normalized(
        {
            "subentry_type": subentry.subentry_type,
            "unique_id": subentry.unique_id,
            "title": subentry.title,
            "data": dict(subentry.data),
        }
    )
    return content


def fingerprint(content: Mapping[str, Any]) -> str:
    """A stable digest of a snapshot: canonical JSON, SHA-256."""
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return f"sha256:{hashlib.sha256(canonical.encode()).hexdigest()}"


class RecoveryStore:
    """One household entry's recovery records and bounded events, in a ``Store``.

    Evidence only. Other entries' sections in the same file are kept untouched and never
    read. A write is confirmed by reading it back, because ``Store.async_save`` logs a
    failed write rather than raising it.
    """

    def __init__(self, hass: HomeAssistant, key: str, entry_id: str) -> None:
        """Bind the store; nothing is read until ``async_load``."""
        self._store: Store[dict[str, Any]] = Store(
            hass,
            STORAGE_VERSION,
            key,
            minor_version=STORAGE_MINOR_VERSION,
            atomic_writes=True,
        )
        self.entry_id = entry_id
        self.records: dict[str, Any] = {}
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
        self.loaded, self.verified = True, False
        self.condition = StoreCondition.READY

    def _payload(self) -> dict[str, Any]:
        section = {"records": self.records, "events": self.events}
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
        """Delete the whole store, readable or not (Integration removal only, M-6).

        Only one household entry can exist, so everything in the store belongs to the
        Integration being removed, including an unreadable store or a section an
        earlier household entry left behind.
        """
        self.records, self.events, self._others = {}, [], {}
        await self._store.async_remove()
        self.loaded = self.verified = False
        self.condition = StoreCondition.NOT_LOADED


# --- Merged Places ------------------------------------------------------------------------


def _listed(source: Mapping[str, Any], key: str) -> list[Any]:
    value = source.get(key)
    return value if isinstance(value, list) else []


def deleted_issue_id(merged_id: str) -> str:
    """The Repairs issue for one deleted Merged Place (stable, opaque)."""
    return f"{ISSUE_DELETED_PREFIX}{hashlib.sha256(merged_id.encode()).hexdigest()[:24]}"


def _record(subentry: ConfigSubentry) -> dict[str, Any]:
    content = snapshot(subentry)
    return {
        "state": RecoveryState.TRACKING.value,
        "snapshot": content,
        "fingerprint": fingerprint(content),
        "last_subentry_id": subentry.subentry_id,
        "recorded_at": dt_util.utcnow().isoformat(),
        "missing_since": None,
    }


def _subentry_from(merged_id: str, record: Any) -> ConfigSubentry | None:
    """The subentry a valid record would restore, or None if the record is unusable.

    Valid means: the expected shape, the Merged Place type and identity, a fingerprint
    that matches its content, and data the Merged Place parser accepts.
    """
    if not isinstance(record, dict):
        return None
    content = record.get("snapshot")
    if (
        not isinstance(content, dict)
        or record.get("fingerprint") != fingerprint(content)
        or content.get("subentry_type") != SUBENTRY_TYPE_MERGED_ROOM
        or content.get("unique_id") != merged_id
        or not merged_id.startswith(MERGED_ID_PREFIX)
        or not isinstance(content.get("title"), str)
        or not isinstance(content.get("data"), dict)
    ):
        return None
    subentry = ConfigSubentry(
        data=MappingProxyType(copy.deepcopy(content["data"])),
        subentry_type=SUBENTRY_TYPE_MERGED_ROOM,
        title=content["title"],
        unique_id=merged_id,
    )
    try:
        parse_merged(subentry)
        load_holder(merged_id, subentry)
    except KeyError, TypeError, ValueError:
        return None
    return subentry


class MergedPlaceRecovery:
    """Recovery evidence, detection and the household's two choices for Merged Places."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """One instance per household entry; it outlives reloads (``DATA_RECOVERY``)."""
        self.hass = hass
        self.store = RecoveryStore(hass, STORAGE_KEY, entry_id)
        self._governed: set[str] = set()

    @property
    def protected(self) -> bool:
        """Whether the evidence on disk is known to match the live Merged Places."""
        return self.store.loaded and self.store.verified

    # -- Evidence -----------------------------------------------------------------------

    @contextmanager
    def governed(self, merged_id: str) -> Iterator[None]:
        """Mark a governed change to one Merged Place while it is being applied.

        Core starts update-listener tasks eagerly, so the entry reload (and its
        reconcile) can run in the middle of a governed change. Inside this window the
        reconcile leaves the Merged Place's record and issue alone; it sees the settled
        result at the next setup.
        """
        self._governed.add(merged_id)
        try:
            yield
        finally:
            self._governed.discard(merged_id)

    @callback
    def track(self, subentry: ConfigSubentry) -> bool:
        """Copy a live Merged Place into its record; True if the record changed."""
        merged_id = subentry.unique_id
        if not self.store.loaded or not isinstance(merged_id, str):
            return False
        current = self.store.records.get(merged_id)
        record = _record(subentry)
        if (
            isinstance(current, dict)
            and current.get("state") == RecoveryState.TRACKING
            and current.get("fingerprint") == record["fingerprint"]
            and isinstance(current.get("snapshot"), dict)
            and fingerprint(current["snapshot"]) == record["fingerprint"]
            and current.get("last_subentry_id") == subentry.subentry_id
        ):
            return False
        self.store.records[merged_id] = record
        self.store.event(
            RecoveryEvent.SNAPSHOT_CREATED if current is None else RecoveryEvent.SNAPSHOT_UPDATED,
            merged_id,
        )
        return True

    @callback
    def track_id(self, entry: HTBWConfigEntry, merged_id: str) -> None:
        """Track the live Merged Place with this identifier, after a governed change."""
        if (subentry := merged_subentry(entry, merged_id)) is not None:
            self.track(subentry)

    @callback
    def release(self, merged_id: str) -> Any:
        """Take a record out before a governed Unmerge, so it is never seen as missing."""
        return self.store.records.pop(merged_id, None)

    @callback
    def reinstate(self, merged_id: str, record: Any) -> None:
        """Put a released record back when the Unmerge did not happen."""
        if record is not None:
            self.store.records[merged_id] = record

    async def async_commit(self, entry: HTBWConfigEntry) -> bool:
        """Save the records, then report protection through Repairs; True if verified."""
        saved = await self.store.async_save()
        self._project_protection(entry)
        return saved

    async def async_rebuild_after_loss(self, entry: HTBWConfigEntry) -> bool:
        """C4: after the household acknowledged the loss, rebuild from current configuration.

        Open recovery cases in the lost evidence cannot be recovered; every live Merged
        Place is copied again and saved. True once the new evidence is verified.
        """
        if self.store.condition is not StoreCondition.LOST:
            return False
        self.store.start_after_loss()
        self.store.event(RecoveryEvent.EVIDENCE_REBUILT, "all", "loss_acknowledged")
        await self.async_reconcile(entry)
        return self.protected

    # -- Detection ----------------------------------------------------------------------

    async def async_reconcile(self, entry: HTBWConfigEntry) -> None:
        """At every setup (start, reload, enable): compare records with live subentries.

        A live Merged Place refreshes its record (the subentry is authoritative). A
        record whose Merged Place is gone, with no governed Unmerge, becomes ``missing``
        and gets a fixable Repairs issue. Nothing is restored or discarded here.
        """
        if not self.store.loaded and not await self.store.async_load():
            self._project_protection(entry)
            return
        live = {
            s.unique_id: s
            for s in merged_subentries(entry)
            if isinstance(s.unique_id, str) and s.unique_id not in self._governed
        }
        changed = False
        for subentry in live.values():
            changed |= self.track(subentry)
        now = dt_util.utcnow().isoformat()
        for merged_id, record in self.store.records.items():
            if merged_id in live or merged_id in self._governed:
                continue
            if not isinstance(record, dict):
                record = self.store.records[merged_id] = {"state": "invalid", "content": record}
            if record.get("state") != RecoveryState.MISSING:
                record["state"] = RecoveryState.MISSING.value
                record["missing_since"] = now
                self.store.event(RecoveryEvent.MISSING_DETECTED, merged_id)
                self.store.event(RecoveryEvent.ISSUE_CREATED, merged_id)
                changed = True
                _LOGGER.warning(
                    "A BehavesWell Core Merged Place was removed without a governed "
                    "Unmerge; its recovery evidence is kept and Repairs offers restoration"
                )
        self._project_issues(entry)
        if changed or not self.store.verified:
            await self.store.async_save()
        self._project_protection(entry)

    @callback
    def _project_issues(self, entry: HTBWConfigEntry) -> None:
        """One fixable issue per missing record; none for anything else (DL-65)."""
        registry = ir.async_get(self.hass)
        wanted: set[str] = set()
        for merged_id, record in self.store.records.items():
            if merged_id in self._governed:
                wanted.add(deleted_issue_id(merged_id))
                continue
            if record.get("state") != RecoveryState.MISSING:
                continue
            issue_id = deleted_issue_id(merged_id)
            wanted.add(issue_id)
            existing = registry.async_get_issue(DOMAIN, issue_id)
            if existing is not None and existing.active:
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                config_entry_id=entry.entry_id,
                data={"entry_id": entry.entry_id, "merged_id": merged_id},
                is_fixable=True,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=TRANSLATION_DELETED,
                translation_placeholders=self.placeholders(merged_id),
            )
        for domain, issue_id in list(registry.issues):
            if (
                domain == DOMAIN
                and issue_id.startswith(ISSUE_DELETED_PREFIX)
                and issue_id not in wanted
            ):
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
    def placeholders(self, merged_id: str) -> dict[str, str]:
        """What the household is told: the name, its Areas and what can be restored."""
        record = self.store.records.get(merged_id)
        content: dict[str, Any] = {}
        if isinstance(record, dict) and isinstance(record.get("snapshot"), dict):
            content = record["snapshot"]
        data: dict[str, Any] = content["data"] if isinstance(content.get("data"), dict) else {}

        areas = ar.async_get(self.hass)
        names = [
            area.name if (area := areas.async_get_area(str(a))) else f"{a} (deleted)"
            for a in _listed(data, "area_ids")
        ]
        groups = [g for g in _listed(data, "vocabulary") if isinstance(g, dict)]
        resources = {
            str(target)
            for group in groups
            for key in ("entity_ids", "device_ids")
            for target in _listed(group, key)
        }
        function_names = data.get("function_names")
        return {
            "name": str(content.get("title") or "Merged Place"),
            "areas": ", ".join(names) or "none recorded",
            "vocabulary": str(len(groups)),
            "resources": str(len(resources)),
            "interaction": str(len(_listed(data, "assignments"))),
            "names": str(len(function_names) if isinstance(function_names, dict) else 0),
        }

    # -- The household's choices ----------------------------------------------------------

    @callback
    def restore_problem(self, entry: HTBWConfigEntry, merged_id: str) -> str | None:
        """Why the record cannot be restored as it is, or None. Never substitutes."""
        if merged_subentry(entry, merged_id) is not None or any(
            s.unique_id == merged_id for s in entry.subentries.values()
        ):
            return "already_active"
        record = self.store.records.get(merged_id)
        if not isinstance(record, dict) or record.get("state") != RecoveryState.MISSING:
            return "record_invalid"
        subentry = _subentry_from(merged_id, record)
        if subentry is None:
            return "record_invalid"
        area_ids = subentry.data["area_ids"]
        try:
            if validate_merge(self.hass, entry, area_ids) != area_ids:
                return "record_invalid"
            if validate_name(entry, subentry.title) != subentry.title:
                return "record_invalid"
        except CommissioningError as err:
            return _REJECTION.get(err.code, "record_invalid")
        return None

    @callback
    def restore(self, entry: HTBWConfigEntry, merged_id: str) -> str | None:
        """Re-add the Merged Place exactly as recorded, then verify it; None on success.

        Runs without an await, so nothing interleaves. A result that does not match the
        record is taken out again: a partial or different Merged Place is never kept.
        """
        if (problem := self.restore_problem(entry, merged_id)) is not None:
            self.store.event(RecoveryEvent.RESTORE_REJECTED, merged_id, problem)
            return f"restore_{problem}"
        record = self.store.records[merged_id]
        if (subentry := _subentry_from(merged_id, record)) is None:
            return "restore_record_invalid"  # restore_problem already refuses this
        with self.governed(merged_id):
            try:
                self.hass.config_entries.async_add_subentry(entry, subentry)
            except HomeAssistantError, ValueError:
                _LOGGER.exception("BehavesWell Core could not restore a Merged Place")
                self.store.event(RecoveryEvent.RECOVERY_FAILED, merged_id, "add_failed")
                return "restore_failed"
            live = merged_subentry(entry, merged_id)
            if live is None or fingerprint(snapshot(live)) != record["fingerprint"]:
                if live is not None:
                    self.hass.config_entries.async_remove_subentry(entry, live.subentry_id)
                self.store.event(RecoveryEvent.RECOVERY_FAILED, merged_id, "verification_failed")
                return "verification_failed"
        record.update(
            state=RecoveryState.TRACKING.value,
            last_subentry_id=live.subentry_id,
            recorded_at=dt_util.utcnow().isoformat(),
            missing_since=None,
        )
        self.store.event(RecoveryEvent.RESTORE_SUCCEEDED, merged_id)
        return None

    @callback
    def discard(self, merged_id: str) -> Any:
        """Remove one missing record, as the household confirmed; return it."""
        record = self.store.records.pop(merged_id, None)
        if record is not None:
            self.store.event(RecoveryEvent.REMOVAL_CONFIRMED, merged_id)
        return record

    @callback
    def diagnostics(self) -> dict[str, Any]:
        """Counts and event kinds only: no identifiers, names or configuration."""
        states = [r.get("state") for r in self.store.records.values() if isinstance(r, dict)]
        return {
            "loaded": self.store.loaded,
            "protected": self.protected,
            "tracking": states.count(RecoveryState.TRACKING.value),
            "missing": states.count(RecoveryState.MISSING.value),
            "events": [{"at": e.get("at"), "kind": e.get("kind")} for e in self.store.events],
        }


# --- Lifecycle helpers ------------------------------------------------------------------


@callback
def recovery_for(hass: HomeAssistant, entry_id: str) -> MergedPlaceRecovery | None:
    """The recovery instance for a household entry, if setup created one."""
    return hass.data.get(DATA_RECOVERY, {}).get(entry_id)


@callback
def async_get_recovery(hass: HomeAssistant, entry: HTBWConfigEntry) -> MergedPlaceRecovery:
    """The entry's recovery instance, created once and kept across reloads."""
    instances = hass.data.setdefault(DATA_RECOVERY, {})
    if entry.entry_id not in instances:
        instances[entry.entry_id] = MergedPlaceRecovery(hass, entry.entry_id)
    return instances[entry.entry_id]


async def async_remove_recovery(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """The household deleted the Integration: delete its recovery evidence too.

    DL-179 M-6, Option A (Owner decision, 2026-12-11). Deliberately removing the whole
    Integration removes the recovery evidence it owns. That is different from deleting
    one Merged Place, whose evidence is kept for Repairs.
    """
    recovery = hass.data.get(DATA_RECOVERY, {}).pop(entry.entry_id, None)
    store = recovery.store if recovery else RecoveryStore(hass, STORAGE_KEY, entry.entry_id)
    await store.async_remove_all()
    ir.async_delete_issue(hass, DOMAIN, ISSUE_UNPROTECTED)
