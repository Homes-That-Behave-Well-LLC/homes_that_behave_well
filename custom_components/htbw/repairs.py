"""Repairs fix flows for BehavesWell Core (P-09 adapted, DEC-05, DL-191; Issue #232).

Every flow explains what happened and acts only on the household's explicit choice. Home
Assistant runs fix flows for administrators only. Closing or ignoring an issue changes
nothing. Configuration recovery is not authorization recovery: nothing here restores
trust, credentials or secrets.

- ``RecordRecoveryFlow``: a Place or Merged Place record left ``htbw.household`` without a
  governed change. **Restore** it exactly as recorded, or **Remove permanently** its
  evidence (P-09, M-4).
- ``AreaRecoveryFlow``: the native Area of a Place, or a member Area of a Merged Place, was
  deleted (OP-04). **Reattach** to an existing Area the household chooses, or **Remove
  permanently**. Areas are never recreated or matched by name; redistribution to member
  Areas stays in the governed Unmerge.
- ``StoreLostFlow``: a Store that was initialized loads as nothing (C2 to C5), or a Store
  holds content from an earlier installation. ``htbw.household`` can be restored whole
  from recovery evidence (C2, never partial) or started empty; ``htbw.trust`` starts
  empty (never restored); lost recovery evidence is rebuilt from the configuration.
"""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from .change_history import ACTOR_REPAIRS, SavedBy
from .commissioning import CommissioningError
from .const import DOMAIN, STORE_HOUSEHOLD, StoreCondition
from .household import async_commit
from .models import HTBWConfigEntry
from .recovery import (
    ISSUE_AREA_MISSING_PREFIX,
    ISSUE_DELETED_PREFIX,
    ISSUE_PLACE_DELETED_PREFIX,
    ConfigurationRecovery,
    RecoveryEvent,
    RecoveryStore,
    rebuild_household,
    recovery_for,
)
from .recovery import (
    STORAGE_KEY as RECOVERY_KEY,
)
from .restore_check import (
    ISSUE_CHANGES,
    ISSUE_NOTICE,
    ISSUE_PAUSED,
    ISSUE_WAITING,
    RestoreCheck,
)
from .restore_report import PausedChoice
from .stores import ISSUE_PREFIX as STORE_ISSUE_PREFIX
from .stores import issue_id, spec_for, store_for

CONFIRM = "confirm"
TURN_ON = "turn_on"
AREA = "area_id"


def _saved() -> SavedBy:
    """A repair flow isn't told which administrator is using it (DL-279)."""
    return SavedBy(ACTOR_REPAIRS, dt_util.utcnow().isoformat())


class _RecordFlow(RepairsFlow):
    """A fix flow bound to one household entry and one record identity."""

    def __init__(self, entry_id: str, record_id: str) -> None:
        """Bind the flow to one household entry and one record identity."""
        self._entry_id = entry_id
        self._record_id = record_id

    def _context(self) -> tuple[HTBWConfigEntry, ConfigurationRecovery] | None:
        entry: HTBWConfigEntry | None = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return None
        recovery = recovery_for(self.hass, self._entry_id)
        if recovery is None or not recovery.store.loaded:
            return None
        return entry, recovery

    def _confirm_form(
        self, step_id: str, recovery: ConfigurationRecovery, errors: dict[str, str]
    ) -> RepairsFlowResult:
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema({probatio.Required(CONFIRM, default=False): bool}),
            errors=errors,
            description_placeholders=recovery.placeholders(self._record_id),
        )


class RecordRecoveryFlow(_RecordFlow):
    """Restore a lost Place or Merged Place, or remove its recovery evidence for good."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Explain what happened and offer the two choices."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        _, recovery = context
        if not recovery.is_missing(self._record_id):
            return self.async_abort(reason="already_resolved")
        return self.async_show_menu(
            step_id="init",
            menu_options=["restore", "remove"],
            description_placeholders=recovery.placeholders(self._record_id),
        )

    async def async_step_restore(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Check, explain and ask for confirmation; restore only once it is given."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        placeholders = recovery.placeholders(self._record_id)
        if user_input is None:
            if (problem := recovery.restore_problem(entry, self._record_id)) is not None:
                recovery.store.event(RecoveryEvent.RESTORE_REJECTED, self._record_id, problem)
                await recovery.async_commit(entry)
                return self.async_abort(
                    reason=f"restore_{problem}", description_placeholders=placeholders
                )
            return self.async_show_form(
                step_id="restore",
                data_schema=probatio.Schema({}),
                description_placeholders=placeholders,
            )
        recovery.store.event(RecoveryEvent.RESTORE_REQUESTED, self._record_id)
        try:
            await async_commit(
                self.hass, entry, recovery.restore_changes(entry, self._record_id), by=_saved()
            )
        except CommissioningError as err:
            recovery.store.event(RecoveryEvent.RECOVERY_FAILED, self._record_id, err.code)
            await recovery.async_commit(entry)
            reason = err.code if err.code.startswith("restore_") else "restore_failed"
            return self.async_abort(reason=reason, description_placeholders=placeholders)
        verified = recovery.verify_restored(entry, self._record_id)
        await recovery.async_commit(entry)
        if not verified:
            return self.async_abort(
                reason="verification_failed", description_placeholders=placeholders
            )
        return self.async_create_entry(data={})

    async def async_step_remove(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Say exactly what is discarded; remove only after explicit confirmation."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        if not recovery.is_missing(self._record_id):
            return self.async_abort(reason="already_resolved")
        errors: dict[str, str] = {}
        if user_input is None:
            recovery.store.event(RecoveryEvent.REMOVAL_REQUESTED, self._record_id)
            await recovery.async_commit(entry)
        elif user_input.get(CONFIRM) is True:
            evidence = recovery.discard(self._record_id)
            if not await recovery.async_commit(entry):
                # The evidence on disk still holds the record: keep it in memory too,
                # so nothing is reported as removed that is not.
                recovery.reinstate(self._record_id, evidence)
                recovery.store.event(
                    RecoveryEvent.RECOVERY_FAILED, self._record_id, "removal_not_saved"
                )
                return self.async_abort(reason="storage_failed")
            return self.async_create_entry(data={})
        else:
            errors[CONFIRM] = "confirm_required"
        return self._confirm_form("remove", recovery, errors)


class AreaRecoveryFlow(_RecordFlow):
    """A Place's native Area, or a Merged Place's member Area, was deleted (OP-04)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Explain what happened and offer the two choices."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        if not recovery.area_case_open(entry, self._record_id):
            return self.async_abort(reason="already_resolved")
        return self.async_show_menu(
            step_id="init",
            menu_options=["reattach", "remove"],
            description_placeholders=recovery.placeholders(self._record_id),
        )

    async def async_step_reattach(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """The household chooses an existing Area; it is checked before anything changes."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        if not recovery.area_case_open(entry, self._record_id):
            return self.async_abort(reason="already_resolved")
        errors: dict[str, str] = {}
        placeholders = {**recovery.placeholders(self._record_id), "chosen": "the chosen Area"}
        if user_input is not None:
            if (
                isinstance(chosen := user_input.get(AREA), str)
                and (area := ar.async_get(self.hass).async_get_area(chosen)) is not None
            ):
                placeholders["chosen"] = area.name
            recovery.store.event(RecoveryEvent.REATTACH_REQUESTED, self._record_id)
            try:
                changes = recovery.reattach_changes(entry, self._record_id, user_input.get(AREA))
                await async_commit(self.hass, entry, changes, by=_saved())
            except CommissioningError as err:
                errors[AREA] = err.code if err.code != "changed" else "already_resolved"
                await recovery.async_commit(entry)
            else:
                recovery.store.event(RecoveryEvent.REATTACH_SUCCEEDED, self._record_id)
                await recovery.async_commit(entry)
                return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="reattach",
            data_schema=probatio.Schema(
                {probatio.Required(AREA): selector.AreaSelector(selector.AreaSelectorConfig())}
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_remove(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Say exactly what is discarded; remove only after explicit confirmation."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        if not recovery.area_case_open(entry, self._record_id):
            return self.async_abort(reason="already_resolved")
        stores = entry.runtime_data.stores
        if stores.destructive_changes_blocked:
            # CR-3: a destructive change needs its evidence first; it cannot be written.
            return self.async_abort(reason="unprotected")
        errors: dict[str, str] = {}
        if user_input is None:
            recovery.store.event(RecoveryEvent.REMOVAL_REQUESTED, self._record_id, "area_missing")
            await recovery.async_commit(entry)
        elif user_input.get(CONFIRM) is True:
            try:
                await async_commit(
                    self.hass,
                    entry,
                    recovery.remove_changes(entry, self._record_id),
                    by=_saved(),
                    released={self._record_id: "removed_permanently"},
                )
            except CommissioningError:
                return self.async_abort(reason="storage_failed")
            recovery.store.event(RecoveryEvent.REMOVAL_CONFIRMED, self._record_id)
            await recovery.async_commit(entry)
            return self.async_create_entry(data={})
        else:
            errors[CONFIRM] = "confirm_required"
        return self._confirm_form("remove", recovery, errors)


class StoreLostFlow(RepairsFlow):
    """A Store that was initialized loads as nothing (C2 to C5), or is residual.

    The household confirms what happens before anything is written. ``htbw.household``
    is restored whole from recovery evidence (C2), or started empty; ``htbw.trust``
    starts afresh and empty, never restored (configuration recovery is not authorization
    recovery); Home Assistant's ``.corrupt`` copy is kept. Lost recovery evidence is
    rebuilt from the current configuration. A residual Store (content from an earlier
    installation) is never adopted; it is started afresh only on explicit confirmation.
    """

    def __init__(self, entry_id: str, key: str, condition: StoreCondition) -> None:
        """Bind the flow to one household entry, one Store key and its condition."""
        self._entry_id = entry_id
        self._key = key
        self._condition = condition

    def _open(self) -> bool:
        if self._key == RECOVERY_KEY:
            recovery = recovery_for(self.hass, self._entry_id)
            return recovery is not None and recovery.store.condition is StoreCondition.LOST
        issue = ir.async_get(self.hass).async_get_issue(
            DOMAIN, issue_id(self._condition, self._key)
        )
        return issue is not None

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Say what was lost; offer restoring the household configuration where it can be."""
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or not self._open():
            return self.async_abort(reason="already_resolved")
        if self._key == STORE_HOUSEHOLD and self._condition is StoreCondition.LOST:
            return self.async_show_menu(step_id="init", menu_options=["restore", "start_empty"])
        return await self.async_step_start_empty(user_input)

    async def async_step_restore(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """C2: rebuild the whole configuration from recovery evidence, or nothing."""
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or not self._open():
            return self.async_abort(reason="already_resolved")
        recovery = recovery_for(self.hass, self._entry_id)
        if recovery is not None and recovery.store.loaded:
            store = recovery.store
        else:
            store = RecoveryStore(self.hass, RECOVERY_KEY, self._entry_id)
            if not await store.async_load():
                return self.async_abort(reason="restore_no_evidence")
        rebuilt = rebuild_household(store.records, store.settings)
        if isinstance(rebuilt, str):
            return self.async_abort(reason=f"restore_{rebuilt}")
        content, generation = rebuilt
        if user_input is None:
            return self.async_show_form(
                step_id="restore",
                data_schema=probatio.Schema({}),
                description_placeholders={
                    "places": str(len(content["places"])),
                    "merged": str(len(content["merged"])),
                },
            )
        spec = spec_for(self._key)
        if spec is None or not await store_for(self.hass, spec).async_restore(content, generation):
            return self.async_abort(reason="storage_failed")
        store.event(RecoveryEvent.RESTORE_SUCCEEDED, "all", "household_restored")
        await store.async_save()
        self.hass.config_entries.async_schedule_reload(self._entry_id)
        return self.async_create_entry(data={})

    async def async_step_start_empty(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Start afresh, only after explicit confirmation."""
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or not self._open():
            return self.async_abort(reason="already_resolved")
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONFIRM) is not True:
                errors[CONFIRM] = "confirm_required"
            elif not await self._async_start_again(entry):
                return self.async_abort(reason="storage_failed")
            else:
                self.hass.config_entries.async_schedule_reload(self._entry_id)
                return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="start_empty",
            data_schema=probatio.Schema({probatio.Required(CONFIRM, default=False): bool}),
            errors=errors,
        )

    async def _async_start_again(self, entry: HTBWConfigEntry) -> bool:
        if self._key == RECOVERY_KEY:
            recovery = recovery_for(self.hass, self._entry_id)
            if recovery is None or entry.state is not ConfigEntryState.LOADED:
                return False
            return await recovery.async_rebuild_after_loss(entry)
        spec = spec_for(self._key)
        return spec is not None and await store_for(self.hass, spec).async_reset()


class _RestoreFlow(RepairsFlow):
    """One question a restored backup left open (DL-190)."""

    def __init__(self, entry_id: str, issue: str) -> None:
        """Bind the flow to one household entry and one issue."""
        self._entry_id = entry_id
        self._issue = issue

    def _check(self) -> RestoreCheck | None:
        """The entry's restore check while the issue is still open."""
        entry: HTBWConfigEntry | None = self.hass.config_entries.async_get_entry(self._entry_id)
        if (
            entry is None
            or entry.state is not ConfigEntryState.LOADED
            or ir.async_get(self.hass).async_get_issue(DOMAIN, self._issue) is None
        ):
            return None
        check: RestoreCheck | None = entry.runtime_data.restore
        return check

    def _placeholders(self) -> dict[str, str]:
        issue = ir.async_get(self.hass).async_get_issue(DOMAIN, self._issue)
        return dict(issue.translation_placeholders or {}) if issue is not None else {}

    def _done(self, saved: bool) -> RepairsFlowResult:
        if not saved:
            return self.async_abort(reason="storage_failed")
        return self.async_create_entry(data={})


class RestoreNoticeFlow(_RestoreFlow):
    """The household reads that a backup was restored, and says so."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Home Assistant starts every fix flow here, with its own data: show the notice."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Say what the restore means; close the notice once it is read."""
        if (check := self._check()) is None:
            return self.async_abort(reason="already_resolved")
        if user_input is not None:
            return self._done(await check.async_acknowledge())
        return self.async_show_form(
            step_id="confirm",
            data_schema=probatio.Schema({}),
            description_placeholders=await self._async_placeholders(check),
        )

    async def _async_placeholders(self, check: RestoreCheck) -> dict[str, str]:
        return self._placeholders()


class RestoreWaitingFlow(_RestoreFlow):
    """Connected Storage is not back yet: try again, or continue without it."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Offer the two choices."""
        if self._check() is None:
            return self.async_abort(reason="already_resolved")
        return self.async_show_menu(step_id="init", menu_options=["retry", "continue_without"])

    async def async_step_retry(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Check the storage again now."""
        if (check := self._check()) is None:
            return self.async_abort(reason="already_resolved")
        await check.storage.async_refresh()
        if check.stores.restore_pending:
            return self.async_abort(reason="still_waiting")
        return self.async_create_entry(data={})

    async def async_step_continue_without(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Take the backup as it is, only after explicit confirmation."""
        if (check := self._check()) is None:
            return self.async_abort(reason="already_resolved")
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONFIRM) is True:
                settled = await check.async_check(without_reference=True)
                if settled:
                    self.hass.config_entries.async_schedule_reload(self._entry_id)
                return self._done(settled)
            errors[CONFIRM] = "confirm_required"
        return self.async_show_form(
            step_id="continue_without",
            data_schema=probatio.Schema({probatio.Required(CONFIRM, default=False): bool}),
            errors=errors,
        )


class RestoreChangesFlow(RestoreNoticeFlow):
    """What the restore changed, and only that (DL-254)."""

    async def _async_placeholders(self, check: RestoreCheck) -> dict[str, str]:
        return {**self._placeholders(), "changes": await check.async_changes()}


class RestorePausedFlow(_RestoreFlow):
    """Permissions paused after a restore: an administrator decides each one."""

    _choices: list[PausedChoice]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Home Assistant starts every fix flow here, with its own data: show the choices."""
        return await self.async_step_choose()

    async def async_step_choose(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Turn on what is chosen; what isn't chosen stays off."""
        if (check := self._check()) is None:
            return self.async_abort(reason="already_resolved")
        if user_input is not None:
            chosen = user_input.get(TURN_ON, [])
            return self._done(
                await check.async_review(
                    {key for choice in self._choices for key in choice.keys},
                    {key for c in self._choices if c.value in chosen for key in c.keys},
                )
            )
        self._choices = await check.async_choices()
        options = [selector.SelectOptionDict(value=c.value, label=c.label) for c in self._choices]
        return self.async_show_form(
            step_id="choose",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(TURN_ON, default=[]): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
            description_placeholders=self._placeholders(),
        )


_RESTORE_FLOWS: dict[str, type[_RestoreFlow]] = {
    ISSUE_WAITING: RestoreWaitingFlow,
    ISSUE_NOTICE: RestoreNoticeFlow,
    ISSUE_CHANGES: RestoreChangesFlow,
    ISSUE_PAUSED: RestorePausedFlow,
}


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None
) -> RepairsFlow:
    """The fix flow for a fixable BehavesWell Core issue."""
    entry_id = data.get("entry_id") if data else None
    record_id = data.get("record_id") if data else None
    store_key = data.get("store") if data else None
    condition = data.get("condition") if data else None
    if isinstance(entry_id, str) and issue_id in _RESTORE_FLOWS:
        return _RESTORE_FLOWS[issue_id](entry_id, issue_id)
    if isinstance(entry_id, str) and isinstance(record_id, str):
        if issue_id.startswith((ISSUE_DELETED_PREFIX, ISSUE_PLACE_DELETED_PREFIX)):
            return RecordRecoveryFlow(entry_id, record_id)
        if issue_id.startswith(ISSUE_AREA_MISSING_PREFIX):
            return AreaRecoveryFlow(entry_id, record_id)
    if (
        issue_id.startswith(STORE_ISSUE_PREFIX)
        and isinstance(entry_id, str)
        and isinstance(store_key, str)
    ):
        try:
            store_condition = StoreCondition(
                condition if isinstance(condition, str) else StoreCondition.LOST.value
            )
        except ValueError:
            store_condition = StoreCondition.LOST
        return StoreLostFlow(entry_id, store_key, store_condition)
    raise ValueError(f"No fix flow for issue {issue_id}")
