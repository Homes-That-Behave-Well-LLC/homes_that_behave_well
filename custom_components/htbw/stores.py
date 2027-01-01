"""Store persistence layer (WP-13A; DEC-03, DL-191; Issue #231).

The accepted contract is foundation-contract.md, *Configuration persistence and
consistency* (BW-REQ-2044 to BW-REQ-2090). Since WP-13 (Issue #232) ``htbw.household`` holds
the household configuration: Places, Merged Places, vocabulary and Room Interaction
(``storage.py`` describes the records; ``household.py`` commits them).

Native-First (DL-175): every Store is Home Assistant's own ``Store`` helper with
``atomic_writes=True`` (NF-1, NF-13), setup failures use ``ConfigEntryError`` and
``ConfigEntryNotReady`` (NF-16), and every household choice is a Repairs fix flow. No
transactional API is assumed or built (CR-8).

What this module provides:

- ``GovernedStore``: one Store with a versioned envelope (schema version, migrate
  function, generation counter, ``pending_operations``) and verified writes. A write is
  acknowledged only after a second Store instance reads the same document back from disk,
  because ``Store.async_save`` logs a failed write instead of raising it (C9).
- ``StoreSet``: the household entry's Stores (``htbw.household``, ``htbw.trust``) and the
  existing recovery Store. It classifies every load (C1 to C9) with the initialization
  marker in the entry, raises for ``htbw.household`` as the contract requires, keeps the
  other responsibilities running where it says so, raises the Repairs issues, and runs
  the reconciliation skeleton (CR-4, CR-7) at every setup.

A marked Store that loads as nothing is lost, never a fresh install, and nothing is
written to it. Home Assistant's ``.corrupt`` copy is never read or changed here.
Reconciliation never creates authority: a lost Store is started afresh only by the
household's explicit choice in Repairs.
"""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import secrets
import uuid
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import (
    ConfigEntryError,
    ConfigEntryNotReady,
    HomeAssistantError,
    UnsupportedStorageVersionError,
)
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RESTORE_KEY,
    CONF_STORE_MARKERS,
    DOMAIN,
    STORE_HOUSEHOLD,
    STORE_TRUST,
    STORE_TRUTH,
    STORE_UNREADABLE_ISSUE_THRESHOLD,
    StoreCondition,
)
from .models import HTBWConfigEntry
from .recovery import STORAGE_KEY as RECOVERY_KEY
from .recovery import STORAGE_VERSION as RECOVERY_VERSION
from .recovery import ConfigurationRecovery
from .restore_integrity import NO_SETTINGS, person_settings, record_change, setting_digest
from .restore_state import integrity
from .save_origin import noting_origin
from .storage import records_from_content

_LOGGER = logging.getLogger(__name__)

SCHEMA_VERSION = 1
SCHEMA_MINOR_VERSION = 1

ISSUE_PREFIX = "store_"

# Consecutive unreadable loads per entry and Store key, across setup retries (C6).
DATA_UNREADABLE: HassKey[dict[str, int]] = HassKey(f"{DOMAIN}_store_unreadable")
# The last verified document of a Store whose write was not verified, per entry and Store
# key. It outlives reloads, so a reload never takes an unverified file as authoritative
# (C9); a Home Assistant restart starts from what is on disk.
DATA_BLOCKED: HassKey[dict[str, dict[str, Any] | None]] = HassKey(f"{DOMAIN}_store_blocked")


class StoreRole(StrEnum):
    """How a Store's failure is answered (C2 to C5)."""

    HOUSEHOLD = "household"  # C2, C6: the entry does not load
    TRUST = "trust"  # C3: trust-dependent functions fail closed; home control continues
    RECOVERY = "recovery"  # C4: configuration continues; destructive changes unprotected
    GOVERNED = "governed"  # C5: that responsibility fails closed; others continue


class StoreMigrationError(HomeAssistantError):
    """Stored data could not be migrated to this schema version (C8)."""

    def __init__(self, key: str, version: str) -> None:
        """Name the Store and the stored version that could not be migrated."""
        super().__init__(f"{key}: no migration from schema version {version}")
        self.version = version


@dataclass(frozen=True, slots=True)
class StoreSpec:
    """One Store of the household entry."""

    key: str
    role: StoreRole
    label: str


DEFAULT_SPECS = (
    StoreSpec(STORE_HOUSEHOLD, StoreRole.HOUSEHOLD, "household configuration"),
    StoreSpec(STORE_TRUST, StoreRole.TRUST, "trust records"),
    StoreSpec(STORE_TRUTH, StoreRole.GOVERNED, "operational records"),
)
RECOVERY_LABEL = "Place recovery copies"

# Follow-up handlers by operation kind (CR-4). A handler completes one pending operation
# idempotently and returns True once it is done. The work packages that commit operations
# with follow-ups register their handlers; WP-13A registers none.
type PendingHandler = Callable[[HomeAssistant, StoreSet, Mapping[str, Any]], Awaitable[bool]]
PENDING_HANDLERS: dict[str, PendingHandler] = {}


def _normalized(value: Any) -> Any:
    """A JSON-shaped deep copy, so stored and compared forms agree."""
    return json.loads(json.dumps(value))


def empty_document() -> dict[str, Any]:
    """The envelope of a newly initialized Store."""
    return {"generation": 0, "pending_operations": [], "content": {}}


def _valid_document(raw: Any) -> bool:
    if not isinstance(raw, dict) or set(raw) != {"generation", "pending_operations", "content"}:
        return False
    generation = raw["generation"]
    operations = raw["pending_operations"]
    return (
        isinstance(generation, int)
        and not isinstance(generation, bool)
        and generation >= 0
        and isinstance(raw["content"], dict)
        and isinstance(operations, list)
        and all(
            isinstance(op, dict)
            and isinstance(op.get("id"), str)
            and isinstance(op.get("kind"), str)
            for op in operations
        )
    )


class _VersionedStore(Store[dict[str, Any]]):
    """Home Assistant's Store with this layer's migrate function."""

    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Refuse a newer stored schema (C7); schema 1.1 has nothing older to migrate (C8)."""
        if (old_major_version, old_minor_version) > (self.version, self.minor_version):
            # Home Assistant raises this itself for a newer major version; a newer minor
            # version is refused here too, so a newer file is never rewritten (C7).
            raise UnsupportedStorageVersionError(self.key, old_major_version, self.version)
        raise StoreMigrationError(self.key, f"{old_major_version}.{old_minor_version}")


@dataclass(frozen=True, slots=True)
class CommitResult:
    """A commit's outcome: acknowledged only when verified on disk (CR-2)."""

    verified: bool
    generation: int
    operation_ids: tuple[str, ...] = ()


class GovernedStore:
    """One versioned Store with verified writes, a generation counter and pending follow-ups."""

    def __init__(self, hass: HomeAssistant, key: str, role: StoreRole, label: str) -> None:
        """Bind the Store; nothing is read until ``async_load``."""
        self.hass = hass
        self.key = key
        self.role = role
        self.label = label
        self._store = self._make_store()
        self.condition = StoreCondition.NOT_LOADED
        self.stored_version: str | None = None
        self._verified: dict[str, Any] | None = None
        # One commit at a time: a commit starts from the last verified document, so two
        # interleaved commits would otherwise lose one of the changes.
        self._lock = asyncio.Lock()

    def _make_store(self) -> _VersionedStore:
        return _VersionedStore(
            self.hass,
            SCHEMA_VERSION,
            self.key,
            private=True,
            atomic_writes=True,
            minor_version=SCHEMA_MINOR_VERSION,
        )

    @property
    def readable(self) -> bool:
        """Whether the last verified document is available to read."""
        return self._verified is not None and self.condition in (
            StoreCondition.READY,
            StoreCondition.WRITE_BLOCKED,
        )

    @property
    def document(self) -> dict[str, Any] | None:
        """A copy of the last verified document, or None if there is none."""
        return copy.deepcopy(self._verified) if self.readable else None

    @property
    def generation(self) -> int | None:
        """The generation of the last verified document."""
        return self._verified["generation"] if self._verified is not None else None

    @property
    def pending_operations(self) -> list[dict[str, Any]]:
        """The follow-ups committed with the last verified document (CR-4)."""
        if not self.readable or self._verified is None:
            return []
        operations: list[dict[str, Any]] = copy.deepcopy(self._verified["pending_operations"])
        return operations

    async def async_load(self, *, marked: bool) -> StoreCondition:
        """Load and classify (C1 to C8). Nothing is written here."""
        self._verified = None
        self.stored_version = None
        try:
            raw = await self._store.async_load()
        except UnsupportedStorageVersionError as err:
            self.stored_version = str(err.found_version)
            self.condition = StoreCondition.NEWER_VERSION
        except StoreMigrationError as err:
            self.stored_version = err.version
            self.condition = StoreCondition.MIGRATION_FAILED
        except HomeAssistantError as err:
            _LOGGER.error("BehavesWell Core could not read %s: %s", self.key, err)
            self.condition = StoreCondition.UNREADABLE
        except KeyError, TypeError, ValueError:
            self.condition = StoreCondition.INVALID
        else:
            if raw is None:
                # Home Assistant returns None for a missing and for a corrupt file; only
                # the marker tells a first run from a loss (NF-18).
                self.condition = StoreCondition.LOST if marked else StoreCondition.NEW
            elif _valid_document(raw):
                if marked or _normalized(raw) == empty_document():
                    # Unmarked and still initial: a restart came between the first write
                    # and its marker (C1 resumed).
                    self._verified = _normalized(raw)
                    self.condition = StoreCondition.READY
                else:
                    self.condition = StoreCondition.RESIDUAL
            else:
                self.condition = StoreCondition.INVALID
        if self.condition is StoreCondition.LOST:
            _LOGGER.error(
                "BehavesWell Core %s was initialized before but is now missing or corrupt; "
                "it is not treated as new and nothing is written to it",
                self.key,
            )
        elif self.condition in (StoreCondition.NEWER_VERSION, StoreCondition.MIGRATION_FAILED):
            _LOGGER.error(
                "BehavesWell Core %s has schema version %s, which this version cannot use; "
                "the stored file is left as it is",
                self.key,
                self.stored_version,
            )
        elif self.condition is StoreCondition.INVALID:
            _LOGGER.error("BehavesWell Core %s does not have the expected shape", self.key)
        elif self.condition is StoreCondition.RESIDUAL:
            _LOGGER.error(
                "BehavesWell Core %s holds content from an earlier installation; it is not "
                "adopted, and nothing is written to it until the household decides in Repairs",
                self.key,
            )
        return self.condition

    async def _async_write_verified(self, document: dict[str, Any]) -> bool:
        """Write, then read back through a second Store instance (C9).

        A second instance has no pending data of its own, so it reads what is on disk;
        a write deferred while Home Assistant stops is therefore not acknowledged.
        """
        payload = _normalized(document)
        await self._store.async_save(payload)
        try:
            stored = await self._make_store().async_load()
        except HomeAssistantError, KeyError, TypeError, ValueError:
            stored = None
        if stored == payload:
            self._verified = payload
            self.condition = StoreCondition.READY
            return True
        _LOGGER.error(
            "BehavesWell Core could not confirm that %s was saved; the change is not "
            "acknowledged and no further changes are written until a save succeeds",
            self.key,
        )
        self.condition = StoreCondition.WRITE_BLOCKED
        return False

    async def async_initialize(self) -> bool:
        """C1: write the first document; the caller sets the marker only if verified."""
        if self.condition is not StoreCondition.NEW:
            return False
        if await self._async_write_verified(empty_document()):
            return True
        self._verified = None
        return False

    async def async_commit(
        self,
        change: Callable[[dict[str, Any]], None],
        follow_ups: tuple[Mapping[str, Any], ...] = (),
    ) -> CommitResult:
        """Apply ``change`` to the content and commit it with one verified write (CR-2).

        Operation identifiers are minted before the first write (CR-6) and travel with the
        commit in ``pending_operations`` (CR-4). If the write is not verified, memory stays
        at the last verified document and the Store accepts no further commit (C9).
        """
        async with self._lock:
            if self.condition is not StoreCondition.READY or self._verified is None:
                return CommitResult(False, self.generation or 0)
            candidate = copy.deepcopy(self._verified)
            # ``change`` may refuse by raising; nothing has been written then.
            change(candidate["content"])
            minted: list[str] = []
            for follow_up in follow_ups:
                operation = {**copy.deepcopy(dict(follow_up)), "id": uuid.uuid4().hex}
                if not isinstance(operation.get("kind"), str):
                    raise ValueError("A pending operation needs a kind")
                minted.append(operation["id"])
                candidate["pending_operations"].append(operation)
            candidate["generation"] += 1
            verified = await self._async_write_verified(candidate)
            return CommitResult(verified, self.generation or 0, tuple(minted) if verified else ())

    async def async_complete_operation(self, operation_id: str) -> bool:
        """Remove one follow-up once it is verified done (CR-4). Not a household change."""
        if self.condition is not StoreCondition.READY or self._verified is None:
            return False
        candidate = copy.deepcopy(self._verified)
        candidate["pending_operations"] = [
            op for op in candidate["pending_operations"] if op["id"] != operation_id
        ]
        return await self._async_write_verified(candidate)

    async def async_retry_write(self) -> bool:
        """C9 recovery: rewrite the last verified document; the next verified write unblocks."""
        if self.condition is not StoreCondition.WRITE_BLOCKED:
            return self.condition is StoreCondition.READY
        return await self._async_write_verified(
            self._verified if self._verified is not None else empty_document()
        )

    async def async_reset(self) -> bool:
        """Start afresh, only on the household's explicit choice in Repairs (C2, C3, C5).

        Nothing is restored. Home Assistant's ``.corrupt`` copy is left where it is.
        """
        return await self._async_write_verified(empty_document())

    async def async_restore(self, content: dict[str, Any], generation: int) -> bool:
        """C2: write configuration rebuilt from recovery evidence, on the household's choice.

        Only the Repairs fix flow calls this, for a lost ``htbw.household``, after the whole
        rebuild was validated (never partial). ``generation`` continues past the newest
        generation the evidence reflects. Home Assistant's ``.corrupt`` copy is left alone.
        """
        document = {**empty_document(), "generation": generation, "content": content}
        return await self._async_write_verified(document)

    @callback
    def hold_blocked(self, document: dict[str, Any] | None) -> None:
        """Resume C9 after a reload: keep the last verified document; write nothing yet."""
        self._verified = copy.deepcopy(document)
        self.stored_version = None
        self.condition = StoreCondition.WRITE_BLOCKED

    async def async_remove(self) -> None:
        """Delete the Store's file (Integration removal only, RM-1 and RM-4)."""
        await self._store.async_remove()
        self._verified = None
        self.condition = StoreCondition.NOT_LOADED


def store_for(hass: HomeAssistant, spec: StoreSpec) -> GovernedStore:
    """A Store bound to ``spec``, for fix flows that run while the entry is not loaded."""
    return GovernedStore(hass, spec.key, spec.role, spec.label)


def spec_for(key: str, specs: tuple[StoreSpec, ...] = DEFAULT_SPECS) -> StoreSpec | None:
    """The spec of a Store key."""
    return next((s for s in specs if s.key == key), None)


def issue_id(condition: StoreCondition, key: str) -> str:
    """The Repairs issue for one Store condition (stable; no household data)."""
    return f"{ISSUE_PREFIX}{condition.value}_{key.removeprefix(f'{DOMAIN}.')}"


def pending_issue_id(key: str) -> str:
    """The Repairs issue for unresolved follow-ups of one Store (CR-4)."""
    return f"{ISSUE_PREFIX}pending_unresolved_{key.removeprefix(f'{DOMAIN}.')}"


class StoreSet:
    """The household entry's Stores, classified and reconciled at every setup."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: HTBWConfigEntry,
        recovery: ConfigurationRecovery,
        specs: tuple[StoreSpec, ...] = DEFAULT_SPECS,
    ) -> None:
        """Bind the Stores; nothing is read until ``async_setup``."""
        self.hass = hass
        self.entry = entry
        self.recovery = recovery
        self.specs = specs
        self.stores = {spec.key: store_for(hass, spec) for spec in specs}
        self._unresolved: dict[str, int] = {}
        # Held for one whole governed configuration change: the commit, then its recovery
        # evidence (CR-3), so no other change or evidence refresh sees a half-done one.
        self.configuration_lock = asyncio.Lock()
        # The restore check (DL-190). While it is pending, records a backup may have brought
        # back serve nothing. The anchor is the last entry known to be in the reference.
        self.restore_pending = False
        self.reference_anchor: str | None = None
        self.on_trust_saved: Callable[[], None] | None = None

    @property
    def household(self) -> GovernedStore:
        """``htbw.household``."""
        return self.stores[STORE_HOUSEHOLD]

    @property
    def trust_available(self) -> bool:
        """False whenever ``htbw.trust`` cannot be read: trust-dependent functions fail
        closed (C3, C6, CR-5), while home control continues. False too while a restore is
        still being checked (DL-190)."""
        store = self.stores.get(STORE_TRUST)
        return store is not None and store.readable and not self.restore_pending

    @property
    def destructive_changes_blocked(self) -> bool:
        """True while recovery evidence cannot be written (C4, CR-3).

        A governed destructive change needs its evidence before the commit. Removing a
        Place or a Merged Place permanently (Repairs) consults it; the governed Unmerge is
        lossless and releases its own evidence.
        """
        return not self.recovery.protected

    @property
    def markers(self) -> dict[str, int]:
        """The initialization markers recorded in the entry."""
        raw = self.entry.data.get(CONF_STORE_MARKERS)
        return {k: v for k, v in raw.items() if isinstance(k, str)} if isinstance(raw, dict) else {}

    # -- Setup ---------------------------------------------------------------------------

    async def async_setup(self) -> None:
        """Load and classify every Store; set new markers; raise where the contract says.

        Call before the entry's update listener is registered: the marker update must not
        reload the entry.
        """
        markers = self.markers
        new_markers: dict[str, int] = {}

        recovery_store = self.recovery.store
        recovery_store.marked = RECOVERY_KEY in markers
        if not recovery_store.loaded:
            await recovery_store.async_load()
        if recovery_store.condition is StoreCondition.NEW:
            # C1 for the existing recovery Store: write the first file, then mark it.
            await recovery_store.async_save()
        if recovery_store.loaded and recovery_store.verified and RECOVERY_KEY not in markers:
            recovery_store.condition = StoreCondition.READY
            new_markers[RECOVERY_KEY] = RECOVERY_VERSION

        blocked = self.hass.data.get(DATA_BLOCKED, {})
        for key, store in self.stores.items():
            if (counter := self._counter(key)) in blocked:
                store.hold_blocked(blocked[counter])
                continue
            condition = await store.async_load(marked=key in markers)
            if condition is StoreCondition.NEW:
                await store.async_initialize()
            # A Store read or written successfully but not yet marked: this setup
            # initialized it, or a restart came between its first write and its marker.
            if store.readable and key not in markers:
                new_markers[key] = SCHEMA_VERSION
            self._count_unreadable(key, store.condition is StoreCondition.UNREADABLE)

        trust = self.stores.get(STORE_TRUST)
        self.restore_pending = trust is not None and (
            integrity((trust.document or {}).get("content")).get("backup") is not None
        )
        additions: dict[str, Any] = {}
        if new_markers:
            additions[CONF_STORE_MARKERS] = markers | new_markers
        if CONF_RESTORE_KEY not in self.entry.data:
            additions[CONF_RESTORE_KEY] = secrets.token_hex(32)
        if additions:
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, **additions}
            )
        self._remember_blocked()
        self.project_issues()
        self._raise_if_entry_cannot_load()

    def _counter(self, key: str) -> str:
        return f"{self.entry.entry_id}:{key}"

    @callback
    def _remember_blocked(self) -> None:
        """Keep each blocked Store's last verified document across reloads (C9)."""
        blocked = self.hass.data.setdefault(DATA_BLOCKED, {})
        for key, store in self.stores.items():
            if store.condition is StoreCondition.WRITE_BLOCKED:
                blocked[self._counter(key)] = store._verified
            else:
                blocked.pop(self._counter(key), None)

    @callback
    def _count_unreadable(self, key: str, unreadable: bool) -> None:
        counts = self.hass.data.setdefault(DATA_UNREADABLE, {})
        counter = self._counter(key)
        if unreadable:
            counts[counter] = counts.get(counter, 0) + 1
        else:
            counts.pop(counter, None)

    def _unreadable_count(self, key: str) -> int:
        return self.hass.data.get(DATA_UNREADABLE, {}).get(self._counter(key), 0)

    def _raise_if_entry_cannot_load(self) -> None:
        """C2, C6 for ``htbw.household``; C7, C8 for every Store; never a fresh install."""
        for store in self.stores.values():
            placeholders = {"store": store.label, "version": store.stored_version or "unknown"}
            if store.condition in (StoreCondition.NEWER_VERSION, StoreCondition.MIGRATION_FAILED):
                raise ConfigEntryError(
                    translation_domain=DOMAIN,
                    translation_key=f"store_{store.condition.value}",
                    translation_placeholders=placeholders,
                )
            if store.role is not StoreRole.HOUSEHOLD:
                continue
            if store.condition is StoreCondition.UNREADABLE:
                raise ConfigEntryNotReady(
                    translation_domain=DOMAIN,
                    translation_key="household_store_unreadable",
                )
            if store.condition in (
                StoreCondition.LOST,
                StoreCondition.INVALID,
                StoreCondition.RESIDUAL,
            ):
                raise ConfigEntryError(
                    translation_domain=DOMAIN,
                    translation_key=f"household_store_{store.condition.value}",
                )
        if self.recovery.store.condition is StoreCondition.NEWER_VERSION:
            raise ConfigEntryError(
                translation_domain=DOMAIN,
                translation_key="store_newer_version",
                translation_placeholders={"store": RECOVERY_LABEL, "version": "newer"},
            )

    # -- Repairs -------------------------------------------------------------------------

    @callback
    def project_issues(self) -> None:
        """One issue per Store problem; none for a healthy Store (DL-65)."""
        wanted: dict[str, dict[str, Any]] = {}
        conditions = [
            (key, store.condition, store.role, store.label, store.stored_version)
            for key, store in self.stores.items()
        ]
        conditions.append(
            (
                RECOVERY_KEY,
                self.recovery.store.condition,
                StoreRole.RECOVERY,
                RECOVERY_LABEL,
                None,
            )
        )
        for key, condition, role, label, version in conditions:
            placeholders = {"store": label, "version": version or "unknown"}
            if condition in (StoreCondition.LOST, StoreCondition.RESIDUAL):
                wanted[issue_id(condition, key)] = {
                    "is_fixable": True,
                    "translation_key": f"store_{condition.value}_{role.value}",
                    "data": {
                        "entry_id": self.entry.entry_id,
                        "store": key,
                        "condition": condition.value,
                    },
                    "severity": ir.IssueSeverity.ERROR,
                    "placeholders": placeholders,
                }
            elif (
                condition is StoreCondition.UNREADABLE
                and self._unreadable_count(key) >= STORE_UNREADABLE_ISSUE_THRESHOLD
            ) or condition in (
                StoreCondition.NEWER_VERSION,
                StoreCondition.MIGRATION_FAILED,
                StoreCondition.INVALID,
                StoreCondition.WRITE_BLOCKED,
            ):
                if key == RECOVERY_KEY:
                    # The recovery Store's own "not protected" issue covers these.
                    continue
                wanted[issue_id(condition, key)] = {
                    "is_fixable": False,
                    "translation_key": f"store_{condition.value}",
                    "data": None,
                    "severity": ir.IssueSeverity.ERROR,
                    "placeholders": placeholders,
                }
            if self._unresolved.get(key):
                wanted[pending_issue_id(key)] = {
                    "is_fixable": False,
                    "translation_key": "store_pending_unresolved",
                    "data": None,
                    "severity": ir.IssueSeverity.WARNING,
                    "placeholders": {**placeholders, "count": str(self._unresolved[key])},
                }
        registry = ir.async_get(self.hass)
        for issue, spec in wanted.items():
            existing = registry.async_get_issue(DOMAIN, issue)
            if existing is not None and existing.active:
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue,
                config_entry_id=self.entry.entry_id,
                data=spec["data"],
                is_fixable=spec["is_fixable"],
                is_persistent=False,
                severity=spec["severity"],
                translation_key=spec["translation_key"],
                translation_placeholders=spec["placeholders"],
            )
        for domain, issue in list(registry.issues):
            if domain == DOMAIN and issue.startswith(ISSUE_PREFIX) and issue not in wanted:
                ir.async_delete_issue(self.hass, DOMAIN, issue)

    # -- Commits ---------------------------------------------------------------------------

    async def async_commit(
        self,
        key: str,
        change: Callable[[dict[str, Any]], None],
        follow_ups: tuple[Mapping[str, Any], ...] = (),
    ) -> CommitResult:
        """Commit to one Store, then report its condition in Repairs (CR-2, C9)."""
        settings: dict[tuple[str, str], str] = {}
        change = noting_origin(self.hass, change)
        if key == STORE_TRUST:
            change = self._recorded(change)
        elif key == STORE_HOUSEHOLD:
            change = self._loading_again(self._noting_settings(change, settings))
        result = await self.stores[key].async_commit(change, follow_ups)
        self._remember_blocked()
        self.project_issues()
        if key == STORE_TRUST and result.verified and self.on_trust_saved is not None:
            self.on_trust_saved()
        if (
            settings
            and result.verified
            and not await self.async_record_narrowing((), settings=settings)
        ):
            _LOGGER.warning(
                "BehavesWell Core could not record a changed role for a later restore check"
            )
        return result

    @staticmethod
    def _loading_again(
        change: Callable[[dict[str, Any]], None],
    ) -> Callable[[dict[str, Any]], None]:
        """``change``, refused with ``ValueError`` if the next start could not read the result.

        What is saved is read whole or not at all, so one part the start doesn't accept would
        keep BehavesWell Core from starting. Refused here, nothing is written.
        """

        def _change(content: dict[str, Any]) -> None:
            change(content)
            records_from_content(content)

        return _change

    @staticmethod
    def _noting_settings(
        change: Callable[[dict[str, Any]], None], changed: dict[tuple[str, str], str]
    ) -> Callable[[dict[str, Any]], None]:
        """``change``, noting in ``changed`` each Person's new Role or Minor (DL-254)."""

        def _change(content: dict[str, Any]) -> None:
            before = copy.deepcopy(content)
            change(content)
            try:
                held, now = person_settings(before), person_settings(content)
            except ValueError:
                return  # The Store's own validation reports malformed records.
            changed.clear()
            for person in held.keys() | now.keys():
                was, new = held.get(person, NO_SETTINGS), now.get(person, NO_SETTINGS)
                changed.update({(person, s): new[s] for s in new if new[s] != was[s]})

        return _change

    def _recorded(
        self,
        change: Callable[[dict[str, Any]], None],
        narrowed: Iterable[str] = (),
        settings: Iterable[tuple[str, str, str]] = (),
    ) -> Callable[[dict[str, Any]], None]:
        """``change``, with what the revocation reference must learn saved beside it (DL-190)."""

        def _change(content: dict[str, Any]) -> None:
            before = copy.deepcopy(content)
            change(content)
            record_change(
                before,
                content,
                referenced=bool(self.entry.options.get(CONF_EXTERNAL_STORAGE_PATH)),
                anchor=self.reference_anchor,
                at=dt_util.utcnow().isoformat(),
                narrowed=narrowed,
                settings=settings,
                key=str(self.entry.data.get(CONF_RESTORE_KEY, "")),
            )

        return _change

    async def async_record_narrowing(
        self, narrowed: Iterable[str], *, settings: Mapping[tuple[str, str], str] | None = None
    ) -> bool:
        """Tell the reference the household turned sensitive processing down (DL-190), or
        changed a Person's Role or Minor (DL-254)."""
        if not self.entry.options.get(CONF_EXTERNAL_STORAGE_PATH):
            return True
        store = self.stores[STORE_TRUST]
        key = str(self.entry.data[CONF_RESTORE_KEY])
        digests = [
            (person, setting, setting_digest(key, person, setting, value))
            for (person, setting), value in sorted((settings or {}).items())
        ]
        result = await store.async_commit(self._recorded(lambda _content: None, narrowed, digests))
        self._remember_blocked()
        self.project_issues()
        if result.verified and self.on_trust_saved is not None:
            self.on_trust_saved()
        return result.verified

    # -- Reconciliation (CR-7) -------------------------------------------------------------

    async def async_reconcile(self) -> None:
        """At every setup: retry blocked writes and resume pending follow-ups (CR-4, C9).

        Never creates authority: a lost Store stays lost until the household chooses in
        Repairs, and nothing is restored from evidence here.
        """
        for key, store in self.stores.items():
            await store.async_retry_write()
            unresolved = 0
            for operation in store.pending_operations:
                if not await self._async_run(store, operation):
                    unresolved += 1
            self._unresolved[key] = unresolved
        self._remember_blocked()
        self.project_issues()

    async def async_resume(self, key: str, operation_id: str) -> bool:
        """Run one pending follow-up now, right after the commit that created it (CR-4).

        An operation that does not complete stays pending, is retried at every setup and
        is reported in Repairs like any other unresolved follow-up.
        """
        store = self.stores[key]
        operation = next((op for op in store.pending_operations if op["id"] == operation_id), None)
        done = operation is None or await self._async_run(store, operation)
        self._unresolved[key] = len(store.pending_operations)
        self._remember_blocked()
        self.project_issues()
        return done

    async def _async_run(self, store: GovernedStore, operation: Mapping[str, Any]) -> bool:
        handler = PENDING_HANDLERS.get(operation["kind"])
        done = False
        if handler is not None:
            try:
                done = await handler(self.hass, self, operation)
            except Exception:
                _LOGGER.exception(
                    "BehavesWell Core could not complete a pending %s operation",
                    operation["kind"],
                )
        if done:
            done = await store.async_complete_operation(operation["id"])
        return done

    # -- Diagnostics ---------------------------------------------------------------------

    @callback
    def diagnostics(self) -> dict[str, Any]:
        """Conditions and counts only: no configuration, Person or trust content."""
        markers = self.markers
        result: dict[str, Any] = {
            key: {
                "role": store.role.value,
                "condition": store.condition.value,
                "marked": key in markers,
                "generation": store.generation,
                "pending_operations": len(store.pending_operations),
                "unresolved_operations": self._unresolved.get(key, 0),
            }
            for key, store in self.stores.items()
        }
        result[RECOVERY_KEY] = {
            "role": StoreRole.RECOVERY.value,
            "condition": self.recovery.store.condition.value,
            "marked": RECOVERY_KEY in markers,
        }
        result["trust_available"] = self.trust_available
        result["destructive_changes_blocked"] = self.destructive_changes_blocked
        return result


async def async_remove_stores(
    hass: HomeAssistant, specs: tuple[StoreSpec, ...] = DEFAULT_SPECS
) -> None:
    """Delete this layer's Store files when the household deletes the Integration.

    Deleting the Integration is a deliberate administrator action that Home Assistant
    confirms itself: active configuration (RM-1) and trust records (RM-4) are deleted with
    it, and reinstalling starts afresh. WP-72 completes the removal contract (RM-1 to RM-9).
    """
    for spec in specs:
        await store_for(hass, spec).async_remove()
