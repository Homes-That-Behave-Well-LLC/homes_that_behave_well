"""The one commit path for household configuration (WP-13; DEC-03, DL-191; Issue #232).

foundation-contract.md, *Cross-store consistency*:

- **CR-2 One commit point.** A household operation commits with one verified write to
  ``htbw.household``. Nothing is reported done before that write; an unverified write
  changes nothing in memory (C9, ``stores.GovernedStore``).
- **CR-3 Evidence, authority, cleanup.** Recovery evidence is refreshed straight after
  every verified commit (P-09 M-2), inside the same configuration lock, so no other change
  or evidence refresh sees a half-done one. A governed removal releases its evidence in
  that step and is never reported as a loss.
- **No reload per save** (consolidation review §176.4): the runtime view of the
  configuration is refreshed in memory from the verified document, and the referenced
  native entities are tracked again.

Every caller has already validated its change in full; ``storage.apply_changes`` refuses
it if a record changed after it was read, so a concurrent change is never lost.
"""

from __future__ import annotations

from collections.abc import Mapping

from homeassistant.core import HomeAssistant, callback

from .commissioning import CommissioningError
from .const import STORE_HOUSEHOLD, StoreCondition
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .recovery import recovery_for
from .storage import (
    RecordChange,
    StaleConfigurationError,
    apply_changes,
    load_assignments,
    records_from_content,
)


@callback
def async_refresh_runtime(entry: HTBWConfigEntry) -> None:
    """Rebuild the in-memory configuration from the last verified ``htbw.household``.

    Raises ``ValueError`` (and friends) if the stored configuration is malformed, so the
    caller fails closed instead of guessing.
    """
    runtime = entry.runtime_data
    document = runtime.stores.household.document
    records = records_from_content(document["content"]) if document is not None else []
    rooms: dict[str, list[RoomInteractionFunctionAssignment]] = {}
    for record in records:
        if not record.is_merged:
            rooms[record.key] = load_assignments(record)
    runtime.records = records
    runtime.rooms = rooms
    runtime.assignments = [a for assignments in rooms.values() for a in assignments]


async def async_commit(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    changes: list[RecordChange],
    *,
    released: Mapping[str, str] | None = None,
) -> bool:
    """Commit one governed configuration change; True if its recovery evidence is current.

    Raises ``CommissioningError``: ``not_saved`` if the write could not be verified (the
    household is told nothing changed), ``changed`` if a record changed after it was read.
    ``released`` names records the change removes on purpose, with the reason.
    """
    # Imported here: __init__ imports this module's callers.
    from . import async_track_references  # noqa: PLC0415

    runtime = getattr(entry, "runtime_data", None)
    stores = getattr(runtime, "stores", None)
    if stores is None or stores.household.condition is not StoreCondition.READY:
        raise CommissioningError("not_saved")
    async with stores.configuration_lock:
        if not changes:
            recovery = recovery_for(hass, entry.entry_id)
            return recovery is not None and recovery.protected
        try:
            result = await stores.async_commit(
                STORE_HOUSEHOLD, lambda content: apply_changes(content, changes)
            )
        except StaleConfigurationError as err:
            raise CommissioningError("changed", str(err)) from err
        if not result.verified:
            raise CommissioningError("not_saved")
        async_refresh_runtime(entry)
        recovery = recovery_for(hass, entry.entry_id)
        if recovery is not None:
            await recovery.async_reconcile(entry, released)
        protected = recovery is not None and recovery.protected
    await async_track_references(hass, entry)
    return protected
