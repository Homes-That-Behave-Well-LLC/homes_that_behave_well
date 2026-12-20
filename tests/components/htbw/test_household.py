"""The one commit path for household configuration (WP-13; DEC-03, DL-191; Issue #232).

foundation-contract.md, *Cross-store consistency*: one verified write to ``htbw.household``
(CR-2), recovery evidence refreshed in the same step (CR-3), no reload per save, and a
change made after a record was read is refused rather than lost. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.const import CONF_ASSIGNMENTS, CONF_ROOM_ID, RECORD_PLACE
from custom_components.htbw.household import async_commit
from custom_components.htbw.recovery import recovery_for
from custom_components.htbw.storage import PlaceRecord, new_place_id, put, remove
from custom_components.htbw.stores import GovernedStore

from .conftest import DEN_PLACE_ID, DEN_ROOM_ID, den, stored_household


def _renamed(record: PlaceRecord, title: str) -> PlaceRecord:
    return PlaceRecord(record.kind, record.key, record.record_id, title, dict(record.data))


async def test_a_save_commits_once_without_reloading_the_entry(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CR-2 and no reload per save: memory, disk and evidence agree straight away."""
    entry = setup_integration
    reloads: list[str] = []
    monkeypatch.setattr(
        hass.config_entries, "async_reload", lambda entry_id: reloads.append(entry_id)
    )
    generation = entry.runtime_data.stores.household.generation
    runtime = entry.runtime_data
    current = den(entry)
    assert await async_commit(hass, entry, [put(_renamed(current, "Study"), current)]) is True
    await hass.async_block_till_done()
    assert reloads == [] and entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data is runtime
    assert den(entry).title == "Study"
    assert stored_household(hass_storage)["places"][DEN_ROOM_ID]["title"] == "Study"
    assert entry.runtime_data.stores.household.generation == generation + 1
    evidence = recovery_for(hass, entry.entry_id).evidence(DEN_PLACE_ID)
    assert evidence is not None and evidence["snapshot"]["title"] == "Study"
    assert evidence["generation"] == generation + 1


async def test_a_change_made_after_the_record_was_read_is_refused(
    hass: HomeAssistant, hass_storage: dict[str, Any], setup_integration: MockConfigEntry
) -> None:
    """Optimistic concurrency: the second writer is told, never silently overwrites."""
    entry = setup_integration
    read_by_both = den(entry)
    await async_commit(hass, entry, [put(_renamed(read_by_both, "Study"), read_by_both)])
    with pytest.raises(CommissioningError) as err:
        await async_commit(hass, entry, [put(_renamed(read_by_both, "Office"), read_by_both)])
    assert err.value.code == "changed"
    assert den(entry).title == "Study"
    assert stored_household(hass_storage)["places"][DEN_ROOM_ID]["title"] == "Study"


async def test_a_new_record_for_a_configured_area_is_refused(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """One Place per Area: a second create for the same Area is a conflict."""
    entry = setup_integration
    duplicate = PlaceRecord(
        RECORD_PLACE,
        DEN_ROOM_ID,
        new_place_id(),
        "Den",
        {CONF_ROOM_ID: DEN_ROOM_ID, CONF_ASSIGNMENTS: []},
    )
    with pytest.raises(CommissioningError) as err:
        await async_commit(hass, entry, [put(duplicate, None)])
    assert err.value.code == "changed"
    assert [r.record_id for r in entry.runtime_data.records] == [DEN_PLACE_ID]


async def test_an_unverified_write_changes_nothing_in_memory(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C9: nothing is reported done, and the household's view stays as it was."""
    entry = setup_integration
    before = stored_household(hass_storage)

    async def unverified(*_: Any, **__: Any) -> bool:
        return False

    monkeypatch.setattr(GovernedStore, "_async_write_verified", unverified)
    with pytest.raises(CommissioningError) as err:
        await async_commit(hass, entry, [remove(den(entry))])
    assert err.value.code == "not_saved"
    assert [r.record_id for r in entry.runtime_data.records] == [DEN_PLACE_ID]
    assert stored_household(hass_storage) == before


async def test_a_governed_removal_is_released_not_reported_lost(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """CR-3: evidence is released in the commit step; no recovery issue follows."""
    entry = setup_integration
    recovery = recovery_for(hass, entry.entry_id)
    await async_commit(
        hass, entry, [remove(den(entry))], released={DEN_PLACE_ID: "removed_permanently"}
    )
    assert entry.runtime_data.records == []
    assert recovery.evidence(DEN_PLACE_ID) is None
    assert not recovery.is_missing(DEN_PLACE_ID)
