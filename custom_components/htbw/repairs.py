"""Repairs fix flows for BehavesWell Core (Owner decision M-4, Issue #226).

A Merged Place deleted from the Integration page without a governed Unmerge raises a
fixable issue (``recovery.py``). Its fix flow explains what was lost and offers two
explicit choices, **Restore** and **Remove permanently**. Home Assistant runs fix flows
for administrators only. Closing or ignoring the issue changes nothing, and
redistribution to member Areas stays in the governed Unmerge, never here.
"""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .models import HTBWConfigEntry
from .recovery import (
    ISSUE_DELETED_PREFIX,
    MergedPlaceRecovery,
    RecoveryEvent,
    RecoveryState,
    recovery_for,
)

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


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None
) -> RepairsFlow:
    """The fix flow for a fixable BehavesWell Core issue."""
    entry_id = data.get("entry_id") if data else None
    merged_id = data.get("merged_id") if data else None
    if (
        issue_id.startswith(ISSUE_DELETED_PREFIX)
        and isinstance(entry_id, str)
        and isinstance(merged_id, str)
    ):
        return MergedPlaceRecoveryFlow(entry_id, merged_id)
    raise ValueError(f"No fix flow for issue {issue_id}")
