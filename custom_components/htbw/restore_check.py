"""The restore check: a backup never brings back what was removed since (DL-190; WP-24, #251).

operational-trust-contract.md, *Authorization restore integrity*. The rules are
``restore_integrity``'s; this module reads and writes the revocation reference, holds the
gate, applies what the check found through the ordinary lifecycles, and reports it in Repairs.

- **The gate.** Records carrying the restore marker serve nothing (``StoreSet.restore_pending``)
  until they were compared. It runs at setup before any storage branch is provisioned.
- **The commit never waits for the reference.** What must be appended is saved with the change
  itself and written afterwards, again and again until it is there.
- **Known removals are applied at once**, by the same operations a household uses. What is
  contradictory or cannot be trusted is paused; nothing about it is deleted.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Collection, Iterable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .commissioning import CommissioningError
from .consent import (
    BASIS_RESTORE_CHECK,
    CONSENT_ID_PREFIX,
    SURFACE_RESTORE_CHECK,
    ConsentDecision,
    apply_decision,
)
from .const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RESTORE_KEY,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    RETENTION_DELETE,
    RETENTION_RETAIN,
    STORE_TRUST,
    StoreCondition,
)
from .delegated_access import GRANT_ID_PREFIX, end_operations
from .external_storage import (
    ExternalStorageManager,
    ExternalStorageUnavailableError,
    _atomic_write_bytes,
    async_evaluate_storage_path,
    deprovision_capability_sync,
)
from .function_permissions import OPERATIONS, apply_function_permissions, function_permissions
from .home_resources import NamedResources, home_resources
from .household import async_commit_settings
from .models import HTBWConfigEntry
from .operational_trust_setup import shared_devices
from .person_connections import CONNECTION_ID_PREFIX, connections, end_after_restore
from .person_lifecycle import ACTOR_HOME_ASSISTANT, KIND_VOICE_CONTRACT_D
from .restore_integrity import (
    NARROWED_RETENTION,
    NARROWED_VOICE_IDENTITY,
    NO_SETTINGS,
    Coverage,
    LevelKey,
    Reference,
    acknowledge,
    active_authorizations,
    clear_backup,
    compare,
    extend,
    head_entry,
    level_digest,
    mark_backup,
    opening_entries,
    parse,
    person_settings,
    persons_own,
    resolve,
    setting_digest,
    settle_comparison,
)
from .restore_report import PausedChoice, async_describe_changes, async_paused_choices
from .restore_state import FUNCTION_RECORD_PREFIX, AuthorizationKey, integrity, paused
from .security_levels import (
    OWNER_CAPABILITY,
    OWNER_HOME,
    OWNER_PLACE,
    applicable_operations,
    chosen_level,
    confirms,
    keyed_capability,
    own_capability,
    suggested_confirm,
    suggested_level,
    switch,
)
from .storage import household_setting
from .tracker_records import BASIS_RESTORE_CHECK as TRACKER_RESTORE
from .tracker_records import TRACKER_ID_PREFIX, withdraw
from .voice_evidence import voice_identity_enabled

if TYPE_CHECKING:
    from .stores import StoreSet

_LOGGER = logging.getLogger(__name__)

REFERENCE_CAPABILITY_ID = "revocation_reference"
REFERENCE_FILE = "revocations.jsonl"
UNVERIFIED_FILE = "revocations.unverified.jsonl"
# A backup never waits longer than this for the household's storage.
BACKUP_APPEND_TIMEOUT = 10

ISSUE_WAITING = "restore_waiting"
ISSUE_NOTICE = "restore_notice"
ISSUE_CHANGES = "restore_changes"
ISSUE_PAUSED = "restore_paused"
ISSUE_CONSENT = "restore_consent"
ISSUE_REFERENCE = "restore_reference_not_saved"


def _read(root: Path) -> bytes | None:
    try:
        return (root / REFERENCE_CAPABILITY_ID / REFERENCE_FILE).read_bytes()
    except FileNotFoundError:
        return None


def _write(branch: Path, data: bytes, *, set_aside: bool) -> None:
    target = branch / REFERENCE_FILE
    if set_aside and target.exists():
        target.replace(branch / UNVERIFIED_FILE)
    _atomic_write_bytes(target, data)
    if target.read_bytes() != data:
        raise OSError("The revocation reference did not read back as written")


def _now() -> str:
    return dt_util.utcnow().isoformat()


def _apply_revocations(
    content: dict[str, Any], revoked: Iterable[Mapping[str, Any]], *, at: str
) -> None:
    """End these authorizations with the operation that ordinarily ends each kind."""
    operations: dict[str, set[str]] = {}
    changes: dict[str, dict[str, list[str]]] = {}
    held = function_permissions(content)
    for entry in revoked:
        record, purpose = str(entry["record"]), str(entry["purpose"])
        if record.startswith(CONSENT_ID_PREFIX):
            apply_decision(
                content,
                person_id=str(entry["person"]),
                purpose=purpose,
                decision=ConsentDecision.WITHDRAW,
                actor=ACTOR_HOME_ASSISTANT,
                at=at,
                basis=BASIS_RESTORE_CHECK,
                surface=SURFACE_RESTORE_CHECK,
            )
        elif record.startswith(GRANT_ID_PREFIX):
            operations.setdefault(record, set()).add(purpose)
        elif record.startswith(CONNECTION_ID_PREFIX):
            end_after_restore(content, record, actor=ACTOR_HOME_ASSISTANT, at=at)
        elif record.startswith(TRACKER_ID_PREFIX):
            withdraw(content, {record}, actor=ACTOR_HOME_ASSISTANT, at=at, basis=TRACKER_RESTORE)
        else:
            function = record.removeprefix(FUNCTION_RECORD_PREFIX)
            change = changes.setdefault(function, {})
            roles = change.setdefault(purpose, list(held[function].roles(purpose)))
            roles.remove(str(entry["source"]))
    for record, ended in operations.items():
        end_operations(content, record, ended, actor=ACTOR_HOME_ASSISTANT, at=at)
    if changes:
        # Every role already saved stays allowed: only what was removed since goes.
        known = {r for p in held.values() for op in OPERATIONS for r in p.roles(op)}
        apply_function_permissions(
            content, changes=changes, roles=known, actor=ACTOR_HOME_ASSISTANT, at=at
        )


def changed_levels(
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    levels: Mapping[LevelKey, str],
    ended: Collection[str],
    key: str,
    shared: Iterable[NamedResources] = (),
) -> dict[LevelKey, str]:
    """Of the choices made after the backup, those the restore really put back to another one:
    Confirm who is asking for a capability, and the level of one thing. ``shared`` is what Rooms
    have.

    A device or service nobody has set up any longer, or whose connection the check ends
    (``ended``), has no level to tell about. Raises ``ValueError`` for malformed records.
    """
    if not levels:
        return {}
    named: Iterable[NamedResources] = home_resources(household).vocabulary
    capabilities = {(OWNER_HOME, r): group.capability for group in named for r in group.resources}
    capabilities |= {
        (c.person_id, c.resource): c.capability
        for c in connections(trust)
        if c.active and c.key not in ended
    }
    capabilities |= {
        (owner, resource): capability
        for owner, resource, _ in levels
        if (capability := keyed_capability(resource) or own_capability(resource)) is not None
    }
    capabilities |= {(OWNER_PLACE, r): g.capability for g in shared for r in g.resources}
    changed: dict[LevelKey, str] = {}
    for level, last in levels.items():
        owner, resource, operation = level
        capability = capabilities.get((owner, resource))
        if capability is None or operation not in applicable_operations(capability):
            continue
        if owner == OWNER_CAPABILITY:
            start = switch(suggested_confirm(capability, operation))
            restored = switch(confirms(trust, capability, operation))
        else:
            start = suggested_level(capability, operation)
            restored = chosen_level(trust, owner, capability, resource, operation)
        # A level that was cleared, and one set to where it starts, are the same level.
        same = {level_digest(key, level, restored)}
        if restored == start:
            same.add(level_digest(key, level, None))
        if last not in same:
            changed[level] = last
    return changed


class RestoreCheck:
    """The household entry's restore check and its revocation reference."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: HTBWConfigEntry,
        stores: StoreSet,
        storage: ExternalStorageManager,
    ) -> None:
        """Bind the check; nothing is read until ``async_check``."""
        self.hass = hass
        self.entry = entry
        self.stores = stores
        self.storage = storage
        self.compared = False
        self.coverage: Coverage | None = None
        self.append_failed = False
        self._start_over = False
        self._set_aside = False
        self._lock = asyncio.Lock()

    @property
    def _key(self) -> str:
        return str(self.entry.data[CONF_RESTORE_KEY])

    @property
    def _configured(self) -> bool:
        return bool(self.entry.options.get(CONF_EXTERNAL_STORAGE_PATH))

    def _content(self) -> dict[str, Any] | None:
        """The trust records as loaded, gate or no gate; None when they cannot be read."""
        document = self.stores.stores[STORE_TRUST].document
        return document["content"] if document is not None else None

    def _household(self) -> dict[str, Any]:
        """``htbw.household`` as loaded, for each Person's Role and Minor and for names."""
        document = self.stores.household.document
        return document["content"] if document is not None else {}

    async def _async_read(self) -> Reference | None:
        """The reference, or None if there is none; ``OSError`` if it cannot be reached."""
        if not self.storage.is_available() or self.storage.root is None:
            raise OSError("Connected Storage is not available")
        data = await self.hass.async_add_executor_job(_read, self.storage.root)
        return parse(data, self._key) if data is not None else None

    # -- The check -----------------------------------------------------------------------

    async def async_check(self, *, without_reference: bool = False) -> bool:
        """Compare the loaded records once; True once that is settled.

        ``without_reference`` is an administrator's explicit choice to stop waiting for the
        storage: the records are then taken as restored, with nothing known to be later.
        """
        async with self._lock:
            settled = self.compared or await self._async_compare(without_reference)
            if settled:
                self.compared = True
                self.stores.restore_pending = False
                await self._async_flush()
        self.project_issues()
        return settled

    async def _async_compare(self, without_reference: bool) -> bool:
        content = self._content()
        if content is None:
            return False
        reference: Reference | None = None
        if self._configured and not without_reference:
            try:
                reference = await self._async_read()
            except OSError:
                return False
        try:
            settings = person_settings(self._household())
            comparison = compare(
                content,
                reference,
                lambda person, setting: setting_digest(
                    self._key, person, setting, settings.get(person, NO_SETTINGS)[setting]
                ),
            )
        except ValueError:
            _LOGGER.error("BehavesWell Core trust records could not be compared after a restore")
            return False
        self.coverage = comparison.coverage
        self._start_over = comparison.coverage in (Coverage.UNTRUSTWORTHY, Coverage.FOREIGN)
        self._set_aside = self._start_over
        if self._start_over:
            _LOGGER.warning(
                "BehavesWell Core could not verify its record of removed permissions on "
                "Connected Storage; it is set aside and started again"
            )
        narrowed = self._narrowed_settings(comparison.narrowed)
        try:
            levels = changed_levels(
                self._household(),
                content,
                comparison.levels,
                {str(e["record"]) for e in comparison.revoked},
                self._key,
                shared_devices(self.hass, self.entry),
            )
        except ValueError:
            levels = {}  # Unreadable levels permit nothing, so there is none to tell about.
        comparison = replace(comparison, narrowed=frozenset(narrowed), levels=levels)
        marked = integrity(content).get("backup") is not None
        if not comparison.restored and not marked:
            return True
        if narrowed:
            values = dict(narrowed.values())
            try:
                await async_commit_settings(self.hass, self.entry, values, record=False)
            except CommissioningError:
                return False
        at = _now()

        def _settle(current: dict[str, Any]) -> None:
            _apply_revocations(current, comparison.revoked, at=at)
            settle_comparison(current, comparison, reference, at=at, continued=without_reference)

        result = await self.stores.async_commit(
            STORE_TRUST, _settle, self._deletions(comparison.revoked)
        )
        if result.verified and comparison.restored:
            _LOGGER.warning(
                "BehavesWell Core was restored from a backup: %s later removals were applied "
                "again and %s permissions are paused for review",
                len(comparison.revoked) + len(narrowed),
                len(comparison.paused),
            )
        return result.verified

    def _narrowed_settings(self, names: Iterable[str]) -> dict[str, tuple[str, Any]]:
        """The household settings a later narrowing changes back, by narrowing."""
        settings: dict[str, tuple[str, Any]] = {}
        for name in names:
            if name == NARROWED_VOICE_IDENTITY and voice_identity_enabled(self.entry):
                settings[name] = (CONF_VOICE_IDENTITY_ENABLED, False)
            elif name == NARROWED_RETENTION and (
                household_setting(self.entry, CONF_RETAIN_ENROLLMENT_RECORDINGS) == RETENTION_RETAIN
            ):
                settings[name] = (CONF_RETAIN_ENROLLMENT_RECORDINGS, RETENTION_DELETE)
        return settings

    def _deletions(self, revoked: Iterable[Mapping[str, Any]]) -> tuple[Mapping[str, Any], ...]:
        """The Contract D follow-up of each withdrawal, unless one is already waiting."""
        waiting = {
            op.get("record")
            for op in self.stores.stores[STORE_TRUST].pending_operations
            if op["kind"] == KIND_VOICE_CONTRACT_D
        }
        return tuple(
            {"kind": KIND_VOICE_CONTRACT_D, "person_id": e["person"], "record": e["record"]}
            for e in revoked
            if str(e["record"]).startswith(CONSENT_ID_PREFIX) and e["record"] not in waiting
        )

    async def async_storage_checked(self) -> None:
        """Connected Storage was checked: compare if that still waits, and append what does."""
        if self.compared:
            async with self._lock:
                await self._async_flush()
            self.project_issues()
            return
        waited = self.stores.restore_pending
        enabled = voice_identity_enabled(self.entry)
        if await self.async_check() and (waited or enabled != voice_identity_enabled(self.entry)):
            # Everything the gate held back starts as it does at setup.
            self.storage.enabled_capabilities = ()
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    # -- The reference -------------------------------------------------------------------

    @callback
    def trust_saved(self) -> None:
        """The records changed: tell the reference afterwards, never before or instead."""
        self.project_issues()
        if self.compared and self._configured:
            self.entry.async_create_task(self.hass, self.async_flush())

    async def async_flush(self) -> None:
        """Append what waits; what cannot be written stays waiting with the records."""
        async with self._lock:
            await self._async_flush()
        self.project_issues()

    async def _async_flush(self) -> None:
        content = self._content()
        section = integrity(content)
        if (
            content is None
            or not section
            or not self.compared
            or not self._configured
            or not self.storage.is_available()
        ):
            return
        waiting = section["outbox"]
        written = self.stores.reference_anchor
        if (
            written is not None
            and not self._start_over
            and (not waiting or waiting[-1]["id"] == written)
        ):
            return
        try:
            reference = None if self._start_over else await self._async_read()
            if reference is not None and (
                not reference.intact or reference.lineage != section["lineage"]
            ):
                reference, self._set_aside = None, True
            if reference is None:
                existing: tuple[dict[str, Any], ...] = ()
                new = [*opening_entries(content, _now()), *(waiting or [head_entry(section)])]
            else:
                existing = reference.entries
                present = {e["id"] for e in existing}
                new = [e for e in waiting if e["id"] not in present]
            if new:
                data = extend(self._key, section["lineage"], existing, new)
                handle = await self.storage.async_provision_capability(REFERENCE_CAPABILITY_ID)
                set_aside = self._set_aside
                await self.hass.async_add_executor_job(
                    lambda: _write(handle.path, data, set_aside=set_aside)
                )
        except (ExternalStorageUnavailableError, OSError, ValueError) as err:
            _LOGGER.warning(
                "BehavesWell Core could not save its record of removed permissions to "
                "Connected Storage and will try again: %s",
                type(err).__name__,
            )
            self.append_failed = True
            return
        self._start_over = self._set_aside = self.append_failed = False
        self.stores.reference_anchor = (new or existing)[-1]["id"]

    async def async_exists(self) -> bool:
        """Whether the reference is on the storage in use now."""
        if not self.storage.is_available() or self.storage.root is None:
            return False
        branch = self.storage.root / REFERENCE_CAPABILITY_ID
        return await self.hass.async_add_executor_job(branch.exists)

    async def async_remove_reference(self) -> bool:
        """Remove the reference, as the household confirmed (RM-9)."""
        try:
            await self.storage.async_deprovision_capability(REFERENCE_CAPABILITY_ID, confirmed=True)
        except ExternalStorageUnavailableError, OSError:
            return False
        return True

    # -- Backups -------------------------------------------------------------------------

    async def async_backup_started(self) -> None:
        """Mark the records as being captured, before Home Assistant copies them."""
        if self.stores.restore_pending:
            return  # The marker of an unsettled restore stays: this backup carries it too.
        at = _now()
        if not await self._async_mark(
            lambda content: mark_backup(
                content,
                referenced=self._configured,
                anchor=self.stores.reference_anchor,
                at=at,
            )
        ):
            _LOGGER.warning("BehavesWell Core could not mark its trust records for this backup")
            return
        try:
            async with asyncio.timeout(BACKUP_APPEND_TIMEOUT):
                await self.async_flush()
        except TimeoutError:
            _LOGGER.warning("Connected Storage did not answer in time for this backup")

    async def async_backup_finished(self) -> None:
        """The copy is done: the running records are not a backup."""
        if self.stores.restore_pending or integrity(self._content()).get("backup") is None:
            return
        if not await self._async_mark(clear_backup):
            _LOGGER.warning("BehavesWell Core could not clear its backup marker")

    async def _async_mark(self, change: Any) -> bool:
        if self.stores.stores[STORE_TRUST].condition is not StoreCondition.READY:
            return False
        return (await self.stores.async_commit(STORE_TRUST, change)).verified

    # -- Review --------------------------------------------------------------------------

    def _reviewable(self, content: Mapping[str, Any]) -> frozenset[AuthorizationKey]:
        """What an administrator may decide: never a Person's own consent."""
        return frozenset(k for k in paused(content) if not persons_own(k))

    async def async_choices(self) -> list[PausedChoice]:
        """Each paused household permission, for an administrator to decide."""
        content = self._content() or {}
        return await async_paused_choices(
            self.hass, self._household(), content, self._reviewable(content)
        )

    async def async_changes(self) -> str:
        """What the restore changed, as the notice lists it."""
        content = self._content() or {}
        notice = integrity(content).get("notice") or {"changes": []}
        return await async_describe_changes(
            self.hass,
            self._household(),
            content,
            notice["changes"],
            shared_devices(self.hass, self.entry),
        )

    async def async_review(
        self, shown: Collection[AuthorizationKey], turned_on: Collection[AuthorizationKey]
    ) -> bool:
        """Of the paused permissions shown, turn the chosen ones on again and end the others."""
        at = _now()

        def _decide(content: dict[str, Any]) -> None:
            keys = self._reviewable(content) & frozenset(shown)
            held = active_authorizations(content)
            _apply_revocations(
                content,
                [
                    {"record": k[0], "purpose": k[1], "source": k[2]}
                    for k in sorted(keys)
                    if k in held and k not in turned_on
                ],
                at=at,
            )
            resolve(content, keys, at=at)

        return (await self.stores.async_commit(STORE_TRUST, _decide)).verified

    async def async_acknowledge(self) -> bool:
        """The household read the restore notice."""
        at = _now()
        return (
            await self.stores.async_commit(STORE_TRUST, lambda content: acknowledge(content, at=at))
        ).verified

    # -- Repairs and diagnostics -----------------------------------------------------------

    def _awaiting_person(self, content: Mapping[str, Any]) -> int:
        """How many restored consents and trackers their Person has yet to confirm."""
        section = integrity(content)
        waiting = {
            *section.get("confirm", []),
            *(k[0] for k in paused(content) if persons_own(k)),
        }
        try:
            return len(waiting & {k[0] for k in active_authorizations(content)})
        except ValueError:
            return 0

    @callback
    def project_issues(self) -> None:
        """One Repairs issue for each thing a restore left open; none otherwise (DL-65)."""
        content = self._content() or {}
        notice = integrity(content).get("notice")
        wanted: dict[str, tuple[bool, dict[str, str]]] = {}
        if self.stores.restore_pending:
            wanted[ISSUE_WAITING] = (True, {})
        if notice is not None:
            made = dt_util.parse_datetime(notice["backup_at"] or "")
            wanted[ISSUE_CHANGES if notice["changes"] else ISSUE_NOTICE] = (
                True,
                {"date": dt_util.as_local(made).strftime("%Y-%m-%d %H:%M") if made else "?"},
            )
        if count := len(self._reviewable(content)):
            wanted[ISSUE_PAUSED] = (True, {"count": str(count)})
        if count := self._awaiting_person(content):
            wanted[ISSUE_CONSENT] = (False, {"count": str(count)})
        if self.append_failed:
            wanted[ISSUE_REFERENCE] = (False, {})
        for issue in (
            ISSUE_WAITING,
            ISSUE_NOTICE,
            ISSUE_CHANGES,
            ISSUE_PAUSED,
            ISSUE_CONSENT,
            ISSUE_REFERENCE,
        ):
            if issue not in wanted:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
                continue
            fixable, placeholders = wanted[issue]
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue,
                config_entry_id=self.entry.entry_id,
                data={"entry_id": self.entry.entry_id} if fixable else None,
                is_fixable=fixable,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=issue,
                translation_placeholders=placeholders,
            )

    @callback
    def diagnostics(self) -> dict[str, Any]:
        """States and counts only: no identifier, Person or permission."""
        content = self._content()
        section = integrity(content)
        return {
            "pending": self.stores.restore_pending,
            "compared": self.compared,
            "coverage": self.coverage.value if self.coverage is not None else None,
            "reference_written": self.stores.reference_anchor is not None,
            "append_failed": self.append_failed,
            "waiting_entries": len(section.get("outbox", [])),
            "paused": len(section.get("review", [])),
            "checks": len(section.get("checks", [])),
        }


async def async_remove_reference(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Delete the reference with the Integration (RM-9). Nothing else there is touched."""
    path = entry.options.get(CONF_EXTERNAL_STORAGE_PATH)
    if not path:
        return
    root = (await async_evaluate_storage_path(hass, path)).root
    try:
        if root is None:
            raise OSError("Connected Storage is not available")
        await hass.async_add_executor_job(
            deprovision_capability_sync, root, REFERENCE_CAPABILITY_ID
        )
    except OSError:
        _LOGGER.warning(
            "BehavesWell Core could not reach Connected Storage, so its %s folder is still there",
            REFERENCE_CAPABILITY_ID,
        )
