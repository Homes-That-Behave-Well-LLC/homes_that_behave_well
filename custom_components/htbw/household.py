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

The Household Settings held here (PE-03, DL-203: Voice Identity household enablement and the
enrollment-recording retention policy) are committed the same way by the native options
flow (``async_commit_settings``), and an installation choice still in the config entry is
moved here at setup (``async_adopt_installation_settings``).

Every caller has already validated its change in full; ``storage.apply_changes`` refuses
it if a record changed after it was read, so a concurrent change is never lost.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant, callback

from .change_history import SavedBy, native_label, recorded
from .commissioning import CommissioningError
from .const import (
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    RETENTION_DELETE,
    RETENTION_RETAIN,
    STORE_HOUSEHOLD,
    StoreCondition,
)
from .models import HTBWConfigEntry, RoomInteractionFunctionAssignment
from .recovery import recovery_for
from .restore_integrity import NARROWED_RETENTION, NARROWED_VOICE_IDENTITY
from .storage import (
    HOUSEHOLD_SETTINGS,
    SECTION_SETTINGS,
    RecordChange,
    StaleConfigurationError,
    apply_changes,
    load_assignments,
    records_from_content,
    stored_settings,
    valid_setting,
)

_LOGGER = logging.getLogger(__name__)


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
    by: SavedBy | None = None,
    released: Mapping[str, str] | None = None,
) -> bool:
    """Commit one governed configuration change; True if its recovery evidence is current.

    Raises ``CommissioningError``: ``not_saved`` if the write could not be verified (the
    household is told nothing changed), ``changed`` if a record changed after it was read.
    ``by`` is whose Save it is, recorded with what it changed in the same write (DL-279).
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
                STORE_HOUSEHOLD,
                recorded(lambda content: apply_changes(content, changes), by, native_label(hass)),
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


async def async_commit_settings(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    settings: Mapping[str, Any],
    *,
    record: bool = True,
) -> None:
    """Commit Household Settings to ``htbw.household`` with one verified write (CR-2).

    ``settings`` replaces the named settings and keeps the others. Raises
    ``CommissioningError("not_saved")`` if the Store is not ready or the write could not be
    verified: nothing changed then. The recovery evidence is refreshed in the same lock
    (M-2), so a restored ``htbw.household`` brings the settings back with the Places.
    Turning Voice Identity off, or keeping recordings no longer, is also recorded for the
    restore check (DL-190), unless ``record`` is False: the check itself is applying it.
    """
    if not all(valid_setting(key, value) for key, value in settings.items()):
        raise ValueError("Invalid household setting")
    runtime = getattr(entry, "runtime_data", None)
    stores = getattr(runtime, "stores", None)
    if stores is None or stores.household.condition is not StoreCondition.READY:
        raise CommissioningError("not_saved")

    held = stored_settings(entry) or {}
    narrowed = [
        name
        for name, key, wide, narrow in (
            (NARROWED_VOICE_IDENTITY, CONF_VOICE_IDENTITY_ENABLED, True, False),
            (
                NARROWED_RETENTION,
                CONF_RETAIN_ENROLLMENT_RECORDINGS,
                RETENTION_RETAIN,
                RETENTION_DELETE,
            ),
        )
        if held.get(key) == wide and settings.get(key) == narrow
    ]

    def _apply(content: dict[str, Any]) -> None:
        content[SECTION_SETTINGS] = {**content.get(SECTION_SETTINGS, {}), **settings}

    async with stores.configuration_lock:
        result = await stores.async_commit(STORE_HOUSEHOLD, _apply)
        if not result.verified:
            raise CommissioningError("not_saved")
        recovery = recovery_for(hass, entry.entry_id)
        if recovery is not None:
            await recovery.async_reconcile(entry)
    if record and narrowed and not await stores.async_record_narrowing(narrowed):
        _LOGGER.warning("BehavesWell Core could not record a setting for a later restore check")


async def async_adopt_installation_settings(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Move Household Settings still in the config entry into ``htbw.household`` (DL-203).

    The household makes the DL-145 retention choice when it adds the Integration, before
    ``htbw.household`` exists, so the config flow leaves it in the entry. At setup, once
    the Store is loaded, every such setting not yet held there is committed, and then the
    entry's copies are removed (CR-1: one owner per fact). If the commit cannot be
    verified, the entry keeps them and they are moved at the next setup; a value already
    held in the Store always wins. Runs before the update listener exists, so changing the
    entry does not reload it.
    """
    in_entry = {key: entry.options[key] for key in HOUSEHOLD_SETTINGS if key in entry.options}
    if not in_entry:
        return
    held = stored_settings(entry) or {}
    adopt = {
        key: value
        for key, value in in_entry.items()
        if key not in held and valid_setting(key, value)
    }
    if adopt:
        try:
            await async_commit_settings(hass, entry, adopt)
        except CommissioningError:
            _LOGGER.warning(
                "BehavesWell Core could not yet save its household settings; they are kept "
                "where they are and saved at the next start"
            )
            return
    hass.config_entries.async_update_entry(
        entry,
        options={
            key: value for key, value in entry.options.items() if key not in HOUSEHOLD_SETTINGS
        },
    )
