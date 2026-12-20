"""Entries from before the Store-backed configuration are refused (WP-13, DEC-16; #232).

The Owner decided (DEC-16) that experimental HA-DEV Room configuration is disposable and is
not migrated. A version 1 (#201 per-Room entry) or version 2 (Room and Merged Place
subentries) entry fails to migrate: nothing in it is read, copied or deleted, nothing is
written to ``htbw.household``, and the household is told in the log how to start again.
Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import async_migrate_entry
from custom_components.htbw.const import (
    CONF_ASSIGNMENTS,
    CONF_ROOM_ID,
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_UNIQUE_ID,
    STORE_HOUSEHOLD,
    STORE_TRUST,
)
from custom_components.htbw.recovery import STORAGE_KEY as RECOVERY_KEY

_ASSIGNMENT = {
    "room_id": "den",
    "function": "voice_input",
    "reference_type": "entity_id",
    "reference_id": "assist_satellite.synthetic_den",
    "participation_state": "participating",
    "assigned_at": "2026-11-02T14:03:11.123456+00:00",
    "updated_at": "2026-11-03T09:41:52.654321+00:00",
}


def _per_room_entry() -> MockConfigEntry:
    """A #201 per-Room entry (version 1)."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Den",
        unique_id="den",
        version=1,
        data={CONF_ROOM_ID: "den", CONF_ASSIGNMENTS: [dict(_ASSIGNMENT)]},
    )


def _subentry_household() -> MockConfigEntry:
    """A version 2 household entry holding a Room subentry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="BehavesWell Core",
        unique_id=HOUSEHOLD_UNIQUE_ID,
        version=2,
        minor_version=1,
        data={},
        subentries_data=[
            ConfigSubentryData(
                data={CONF_ROOM_ID: "area_den", CONF_ASSIGNMENTS: [dict(_ASSIGNMENT)]},
                subentry_type="room",
                title="Den",
                unique_id="area_den",
            )
        ],
    )


@pytest.mark.parametrize("build", [_per_room_entry, _subentry_household], ids=["v1", "v2"])
async def test_an_entry_from_before_the_store_is_refused_and_nothing_is_read(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
    build: Any,
) -> None:
    """DEC-16: no migration. The entry stays as it was and no Store is created from it."""
    entry = build()
    entry.add_to_hass(hass)
    before = (entry.version, dict(entry.data), dict(entry.options), dict(entry.subentries))
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    assert (entry.version, dict(entry.data), dict(entry.options), dict(entry.subentries)) == before
    assert hass.config_entries.async_get_entry(entry.entry_id) is not None
    for key in (STORE_HOUSEHOLD, STORE_TRUST, RECOVERY_KEY):
        assert key not in hass_storage
    assert "does not migrate configuration" in caplog.text


async def test_migration_refuses_every_earlier_version_and_accepts_the_current(
    hass: HomeAssistant,
) -> None:
    for version in range(1, HOUSEHOLD_ENTRY_VERSION):
        entry = MockConfigEntry(domain=DOMAIN, version=version, data={})
        assert await async_migrate_entry(hass, entry) is False
    current = MockConfigEntry(domain=DOMAIN, version=HOUSEHOLD_ENTRY_VERSION, data={})
    assert await async_migrate_entry(hass, current) is True


async def test_removing_a_refused_entry_leaves_no_store_behind(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """The household deletes the old entry and adds BehavesWell Core again."""
    entry = _subentry_household()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.config_entries.async_entries(DOMAIN) == []
    for key in (STORE_HOUSEHOLD, STORE_TRUST, RECOVERY_KEY):
        assert key not in hass_storage
