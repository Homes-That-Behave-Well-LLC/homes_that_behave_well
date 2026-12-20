"""Repairs fix flows for BehavesWell Core (Owner decision M-4, Issue #226).

A Merged Place deleted from the Integration page without a governed Unmerge raises a
fixable issue (``recovery.py``). Its fix flow explains what was lost and offers two
explicit choices, **Restore** and **Remove permanently**. Home Assistant runs fix flows
for administrators only. Closing or ignoring the issue changes nothing, and
redistribution to member Areas stays in the governed Unmerge, never here.

A Store that was initialized but loads as nothing (WP-13A, C2 to C5) raises a fixable
issue whose flow starts it again only after explicit confirmation (``StoreLostFlow``).
"""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN, StoreCondition
from .models import HTBWConfigEntry
from .recovery import (
    ISSUE_DELETED_PREFIX,
    MergedPlaceRecovery,
    RecoveryEvent,
    RecoveryState,
    recovery_for,
)
from .recovery import STORAGE_KEY as RECOVERY_KEY
from .stores import ISSUE_PREFIX as STORE_ISSUE_PREFIX
from .stores import issue_id, spec_for, store_for

CONFIRM = "confirm"


class MergedPlaceRecoveryFlow(RepairsFlow):
    """Restore a deleted Merged Place, or remove its recovery evidence for good."""

    def __init__(self, entry_id: str, merged_id: str) -> None:
        """Bind the flow to one household entry and one Merged Place identity."""
        self._entry_id = entry_id
        self._merged_id = merged_id

    def _context(self) -> tuple[HTBWConfigEntry, MergedPlaceRecovery] | None:
        entry: HTBWConfigEntry | None = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return None
        recovery = recovery_for(self.hass, self._entry_id)
        if recovery is None or not recovery.store.loaded:
            return None
        return entry, recovery

    def _missing(self, recovery: MergedPlaceRecovery) -> bool:
        record = recovery.store.records.get(self._merged_id)
        return isinstance(record, dict) and record.get("state") == RecoveryState.MISSING

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Explain what happened and offer the two choices."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        _, recovery = context
        if not self._missing(recovery):
            return self.async_abort(reason="already_resolved")
        return self.async_show_menu(
            step_id="init",
            menu_options=["restore", "remove"],
            description_placeholders=recovery.placeholders(self._merged_id),
        )

    async def async_step_restore(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Check, explain and ask for confirmation; restore only once it is given."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        placeholders = recovery.placeholders(self._merged_id)
        if user_input is None:
            if (problem := recovery.restore_problem(entry, self._merged_id)) is not None:
                recovery.store.event(RecoveryEvent.RESTORE_REJECTED, self._merged_id, problem)
                await recovery.async_commit(entry)
                return self.async_abort(
                    reason=f"restore_{problem}", description_placeholders=placeholders
                )
            return self.async_show_form(
                step_id="restore",
                data_schema=probatio.Schema({}),
                description_placeholders=placeholders,
            )
        recovery.store.event(RecoveryEvent.RESTORE_REQUESTED, self._merged_id)
        failure = recovery.restore(entry, self._merged_id)
        await recovery.async_commit(entry)
        if failure is not None:
            return self.async_abort(reason=failure, description_placeholders=placeholders)
        return self.async_create_entry(data={})

    async def async_step_remove(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Say exactly what is discarded; remove only after explicit confirmation."""
        if (context := self._context()) is None:
            return self.async_abort(reason="not_loaded")
        entry, recovery = context
        if not self._missing(recovery):
            return self.async_abort(reason="already_resolved")
        errors: dict[str, str] = {}
        if user_input is None:
            recovery.store.event(RecoveryEvent.REMOVAL_REQUESTED, self._merged_id)
            await recovery.async_commit(entry)
        elif user_input.get(CONFIRM) is True:
            record = recovery.discard(self._merged_id)
            if not await recovery.async_commit(entry):
                # The evidence on disk still holds the record: keep it in memory too,
                # so nothing is reported as removed that is not.
                recovery.reinstate(self._merged_id, record)
                recovery.store.event(
                    RecoveryEvent.RECOVERY_FAILED, self._merged_id, "removal_not_saved"
                )
                return self.async_abort(reason="storage_failed")
            return self.async_create_entry(data={})
        else:
            errors[CONFIRM] = "confirm_required"
        return self.async_show_form(
            step_id="remove",
            data_schema=probatio.Schema({probatio.Required(CONFIRM, default=False): bool}),
            errors=errors,
            description_placeholders=recovery.placeholders(self._merged_id),
        )


class StoreLostFlow(RepairsFlow):
    """A Store that was initialized loads as nothing (C2 to C5, WP-13A).

    The household confirms what is lost before anything is written. ``htbw.household``
    and ``htbw.trust`` start afresh and empty; nothing is restored, and Home Assistant's
    ``.corrupt`` copy is kept (configuration recovery is not authorization recovery).
    Lost recovery evidence is rebuilt from the current configuration. Restoring
    configuration from recovery evidence (C2) arrives with WP-13, which puts
    configuration in ``htbw.household``.
    """

    def __init__(self, entry_id: str, key: str) -> None:
        """Bind the flow to one household entry and one Store key."""
        self._entry_id = entry_id
        self._key = key

    def _lost(self) -> bool:
        if self._key == RECOVERY_KEY:
            recovery = recovery_for(self.hass, self._entry_id)
            return recovery is not None and recovery.store.condition is StoreCondition.LOST
        issue = ir.async_get(self.hass).async_get_issue(
            DOMAIN, issue_id(StoreCondition.LOST, self._key)
        )
        return issue is not None

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Say what was lost; act only after explicit confirmation."""
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or not self._lost():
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
            step_id="init",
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


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None
) -> RepairsFlow:
    """The fix flow for a fixable BehavesWell Core issue."""
    entry_id = data.get("entry_id") if data else None
    merged_id = data.get("merged_id") if data else None
    store_key = data.get("store") if data else None
    if (
        issue_id.startswith(ISSUE_DELETED_PREFIX)
        and isinstance(entry_id, str)
        and isinstance(merged_id, str)
    ):
        return MergedPlaceRecoveryFlow(entry_id, merged_id)
    if (
        issue_id.startswith(STORE_ISSUE_PREFIX)
        and isinstance(entry_id, str)
        and isinstance(store_key, str)
    ):
        return StoreLostFlow(entry_id, store_key)
    raise ValueError(f"No fix flow for issue {issue_id}")
