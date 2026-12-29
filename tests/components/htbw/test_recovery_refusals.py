"""Place recovery when the evidence, the household or the flow can't be trusted (P-09, CR-2, C8).

Nothing is guessed, and nothing is reported as restored, moved or removed that is not.
Synthetic data only.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import repairs
from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.const import (
    RECORD_MERGED,
    RECORD_PLACE,
    STORE_HOUSEHOLD,
    StoreCondition,
)
from custom_components.htbw.recovery import (
    STORAGE_KEY,
    ConfigurationRecovery,
    RecoveryStore,
    fingerprint,
    missing_areas,
    rebuild_household,
    record_from_evidence,
    settings_from_evidence,
)
from custom_components.htbw.storage import PlaceRecord

DEN, MERGED = "place~den", "merged~downstairs"


def _place(area_id: str = "den", record_id: str = DEN, **data: Any) -> PlaceRecord:
    return PlaceRecord(
        RECORD_PLACE, area_id, record_id, "Den", {"room_id": area_id, "assignments": [], **data}
    )


def _merged(area_ids: Any, key: str = MERGED, title: str = "Downstairs") -> PlaceRecord:
    return PlaceRecord(RECORD_MERGED, key, key, title, {"area_ids": area_ids, "assignments": []})


def _entry(*records: PlaceRecord) -> Any:
    return SimpleNamespace(
        entry_id="synthetic", runtime_data=SimpleNamespace(records=list(records), stores=None)
    )


@pytest.fixture
def recovery(hass: HomeAssistant) -> ConfigurationRecovery:
    """Recovery with its Store loaded and empty."""
    recovery = ConfigurationRecovery(hass, "synthetic")
    recovery.store.loaded = recovery.store.verified = True
    return recovery


def _evidence(recovery: ConfigurationRecovery, record: PlaceRecord) -> dict[str, Any]:
    assert recovery.track(record, 3)
    evidence: dict[str, Any] = recovery.store.records[record.record_id]
    return evidence


def _signed(evidence: dict[str, Any], **content: Any) -> dict[str, Any]:
    """The evidence with other content whose fingerprint does match."""
    changed = {**evidence["snapshot"], **content}
    return {**evidence, "snapshot": changed, "fingerprint": fingerprint(changed)}


# The evidence itself ------------------------------------------------------------------------
async def test_only_evidence_that_reads_exactly_can_restore_a_record(
    recovery: ConfigurationRecovery,
) -> None:
    """P-09: a changed, mislabelled or unreadable copy restores nothing."""
    evidence = _evidence(recovery, _place())
    restored = record_from_evidence(DEN, evidence)
    assert restored is not None and restored.key == "den"
    assert record_from_evidence(DEN, "text") is None
    assert record_from_evidence(DEN, {**evidence, "fingerprint": "sha256:other"}) is None
    assert record_from_evidence(DEN, _signed(evidence, kind=RECORD_MERGED)) is None
    assert record_from_evidence(DEN, _signed(evidence, data={"room_id": 1})) is None
    merged = _evidence(recovery, _merged("den"))
    assert record_from_evidence(MERGED, merged) is None


def test_only_settings_that_read_exactly_are_restored() -> None:
    """DL-203: the Household Settings' copy is used whole or not at all."""
    good = {"snapshot": {}, "fingerprint": fingerprint({})}
    assert settings_from_evidence(good) == {}
    unknown = {"unknown": True}
    for bad in ("text", {**good, "fingerprint": "sha256:other"}, {"snapshot": []}):
        assert settings_from_evidence(bad) is None
    signed = {"snapshot": unknown, "fingerprint": fingerprint(unknown)}
    assert settings_from_evidence(signed) is None
    assert rebuild_household({}, signed) == "record_invalid"
    assert rebuild_household({}, {**good, "generation": 7}) == (
        {"places": {}, "merged": {}, "settings": {}},
        8,
    )


async def test_records_that_claim_the_same_thing_rebuild_nothing(
    recovery: ConfigurationRecovery,
) -> None:
    """C2: two records for one Area, one name or one member are never chosen between."""
    assert rebuild_household({}) == "no_evidence"
    _evidence(recovery, _place())
    rebuilt = rebuild_household(recovery.store.records)
    assert not isinstance(rebuilt, str) and rebuilt[1] == 4
    _evidence(recovery, _place(record_id="place~again"))
    assert rebuild_household(recovery.store.records) == "conflict"
    for second in (
        _merged(["hall", "attic"], "merged~second", "DOWNSTAIRS"),
        _merged(["den", "attic"], "merged~second", "Other"),
    ):
        recovery.store.records.clear()
        _evidence(recovery, _merged(["den", "study"]))
        _evidence(recovery, second)
        assert rebuild_household(recovery.store.records) == "conflict"


# The recovery Store -------------------------------------------------------------------------
def _file(data: Any, major: int = 1, minor: int = 2) -> dict[str, Any]:
    return {"version": major, "minor_version": minor, "key": STORAGE_KEY, "data": data}


@pytest.mark.parametrize(
    ("stored", "condition"),
    [
        (_file({"entries": []}, minor=1), StoreCondition.MIGRATION_FAILED),
        (_file({"entries": {}}, minor=0), StoreCondition.MIGRATION_FAILED),
        (_file({"entries": {}}, major=9), StoreCondition.NEWER_VERSION),
        (_file({"entries": {}}, minor=9), StoreCondition.NEWER_VERSION),
        (_file({"entries": {"synthetic": {"records": []}}}), StoreCondition.INVALID),
    ],
)
async def test_an_evidence_file_that_cannot_be_read_is_left_as_it_is(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    stored: dict[str, Any],
    condition: StoreCondition,
) -> None:
    """C8: protection stays off and the file is never overwritten."""
    hass_storage[STORAGE_KEY] = copy.deepcopy(stored)
    store = RecoveryStore(hass, STORAGE_KEY, "synthetic")
    assert not await store.async_load()
    assert store.condition is condition
    assert not await store.async_save()
    assert hass_storage[STORAGE_KEY] == stored


async def test_a_read_failure_is_unreadable_and_a_failed_read_back_is_not_saved(
    hass: HomeAssistant, recovery: ConfigurationRecovery
) -> None:
    """CR-2: evidence counts as saved only once it was read back."""
    failing = AsyncMock(side_effect=HomeAssistantError("synthetic"))
    store = RecoveryStore(hass, STORAGE_KEY, "synthetic")
    with patch.object(store._store, "async_load", failing):
        assert not await store.async_load()
    assert store.condition is StoreCondition.UNREADABLE
    with patch.object(recovery.store._store, "async_load", failing):
        assert not await recovery.store.async_save()
    assert not recovery.protected


async def test_earlier_evidence_is_migrated_and_a_changed_copy_never_becomes_valid(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """C8: 1.1 to 1.2 keeps each record's content, and keeps a bad fingerprint bad."""
    old = {
        "subentry_type": "merged_room",
        "unique_id": MERGED,
        "title": "Downstairs",
        "data": {"area_ids": ["den", "study"], "assignments": []},
    }
    good = {"state": "tracking", "snapshot": old, "fingerprint": fingerprint(old)}
    records = {
        MERGED: {**good, "last_subentry_id": "old"},
        "merged~changed": {**good, "fingerprint": "sha256:other"},
        "merged~other": {"snapshot": {"subentry_type": "other"}},
    }
    entries = {"synthetic": {"records": records, "events": []}, "damaged": {"records": []}}
    hass_storage[STORAGE_KEY] = _file({"entries": entries}, minor=1)
    store = RecoveryStore(hass, STORAGE_KEY, "synthetic")
    assert await store.async_load()
    restored = record_from_evidence(MERGED, store.records[MERGED])
    assert restored is not None and restored.title == "Downstairs"
    assert "last_subentry_id" not in store.records[MERGED]
    assert record_from_evidence("merged~changed", store.records["merged~changed"]) is None
    assert store.records["merged~other"] == records["merged~other"]
    assert store.events[-1]["kind"] == "migrated"


# What the household may choose --------------------------------------------------------------
async def test_nothing_is_tracked_or_rebuilt_while_the_evidence_is_not_loaded(
    hass: HomeAssistant,
) -> None:
    """Evidence that was never read is not written over."""
    recovery = ConfigurationRecovery(hass, "synthetic")
    assert not recovery.track(_place(), 1)
    assert not recovery.track_settings({}, 1)
    assert not await recovery.async_rebuild_after_loss(_entry())
    assert recovery.store.records == {} and recovery.store.settings is None


async def test_unchanged_settings_only_move_their_generation(
    recovery: ConfigurationRecovery,
) -> None:
    """M-2: the same settings are not a new copy."""
    assert not recovery.track_settings(None, 1)
    assert recovery.track_settings({}, 1)
    assert not recovery.track_settings({}, 1)
    assert recovery.track_settings({}, 2)
    assert recovery.store.settings is not None
    assert recovery.store.settings["generation"] == 2
    assert [e["kind"] for e in recovery.store.events] == ["snapshot_created"]


async def test_a_restore_is_refused_for_what_changed_since(
    hass: HomeAssistant, recovery: ConfigurationRecovery
) -> None:
    """P-09: a live, unknown, unreadable or displaced record is not restored."""
    area = ar.async_get(hass).async_create("Den")
    place = _place(area.id)
    evidence = _evidence(recovery, place)
    assert recovery.restore_problem(_entry(place), DEN) == "already_active"
    assert recovery.restore_problem(_entry(), DEN) == "record_invalid"
    evidence["state"] = "missing"
    assert recovery.restore_problem(_entry(), DEN) is None
    assert len(recovery.restore_changes(_entry(), DEN)) == 1
    other = _place(area.id, "place~other")
    assert recovery.restore_problem(_entry(other), DEN) == "already_configured"
    with pytest.raises(CommissioningError, match="restore_already_configured"):
        recovery.restore_changes(_entry(other), DEN)
    ar.async_get(hass).async_delete(area.id)
    assert recovery.restore_problem(_entry(), DEN) == "areas_missing"


async def test_a_merged_place_is_restored_only_as_it_was(
    hass: HomeAssistant, recovery: ConfigurationRecovery
) -> None:
    """DL-162: a repeated member or a name that no longer reads the same is refused."""
    floor = fr.async_get(hass).async_create("Ground")
    areas = [
        ar.async_get(hass).async_create(name, floor_id=floor.floor_id).id
        for name in ("Den", "Study")
    ]
    for record, problem in (
        (_merged(areas), None),
        (_merged([*areas, areas[0]]), "record_invalid"),
        (_merged(areas, title=" Downstairs "), "record_invalid"),
    ):
        _evidence(recovery, record)["state"] = "missing"
        assert recovery.restore_problem(_entry(), MERGED) == problem
    twin = PlaceRecord(RECORD_MERGED, MERGED, "merged~twin", "Twin", {"area_ids": []})
    assert recovery.restore_problem(_entry(twin), MERGED) == "already_active"


async def test_a_restore_that_did_not_take_is_not_reported_as_done(
    recovery: ConfigurationRecovery,
) -> None:
    """CR-2: the live record must match its evidence exactly."""
    _evidence(recovery, _place())["state"] = "missing"
    assert not recovery.verify_restored(_entry(), DEN)
    assert not recovery.verify_restored(_entry(_place(function_names={"x": "y"})), DEN)
    assert recovery.is_missing(DEN)
    assert recovery.store.events[-1]["detail"] == "verification_failed"
    kept = recovery.discard(DEN)
    recovery.reinstate(DEN, None)
    assert DEN not in recovery.store.records
    recovery.reinstate(DEN, kept)
    assert recovery.is_missing(DEN)


async def test_a_place_is_reattached_only_where_the_rules_allow(
    hass: HomeAssistant, recovery: ConfigurationRecovery
) -> None:
    """DL-184: no closed case, unknown Area, member twice, or Area on no or another Floor."""
    floors, areas = fr.async_get(hass), ar.async_get(hass)
    ground, upper = floors.async_create("Ground"), floors.async_create("Upper")
    den = areas.async_create("Den", floor_id=ground.floor_id).id
    study = areas.async_create("Study", floor_id=ground.floor_id).id
    loft = areas.async_create("Loft", floor_id=upper.floor_id).id
    shed = areas.async_create("Shed").id

    def refused(entry: Any, record_id: str, area_id: Any, code: str) -> None:
        with pytest.raises(CommissioningError) as err:
            recovery.reattach_changes(entry, record_id, area_id)
        assert err.value.code == code

    refused(_entry(), DEN, den, "already_resolved")
    refused(_entry(_place(den)), DEN, study, "already_resolved")
    with pytest.raises(CommissioningError):
        recovery.remove_changes(_entry(_place(den)), DEN)
    refused(_entry(_place("gone")), DEN, "nowhere", "unknown_area")
    refused(_entry(_place("gone")), DEN, None, "unknown_area")
    entry = _entry(_merged([den, "gone"]))
    refused(entry, MERGED, den, "already_merged")
    refused(entry, MERGED, loft, "floor_mismatch")
    refused(entry, MERGED, shed, "no_floor")
    other = _merged([study, loft], "merged~other", "Other")
    refused(_entry(_merged([den, "gone"]), other), MERGED, study, "already_merged")
    assert len(recovery.reattach_changes(entry, MERGED, study)) == 1
    # Stored data that can't be read opens no case: which Areas it names is unknown.
    assert missing_areas(hass, _merged("den")) == []


async def test_what_the_household_is_told_never_fails_on_damaged_evidence(
    hass: HomeAssistant, recovery: ConfigurationRecovery
) -> None:
    """The issue still names what it can: an Area by the Place it held, or none."""
    recovery.store.records = {"damaged": "text"}
    assert recovery.placeholders(MERGED)["areas"] == "none recorded"
    _evidence(recovery, _merged(["den", "gone"]))
    _evidence(recovery, _place())
    told = recovery.placeholders(MERGED)
    assert told["areas"] == "Den (deleted), a deleted Area"
    assert told["missing"] == "Den, an Area that no longer exists"
    entry = MockConfigEntry(domain="htbw", entry_id="synthetic")
    entry.add_to_hass(hass)
    entry.runtime_data = SimpleNamespace(records=[], stores=None)
    await recovery.async_reconcile(entry)
    assert recovery.store.records["damaged"]["content"] == "text"
    assert recovery.is_missing("damaged")


# The Repairs flows --------------------------------------------------------------------------
STEPS = {
    repairs.RecordRecoveryFlow: ("init", "restore", "remove"),
    repairs.AreaRecoveryFlow: ("init", "reattach", "remove"),
}


@pytest.fixture
def loaded(hass: HomeAssistant) -> MockConfigEntry:
    """A loaded household entry with nothing to recover."""
    entry = MockConfigEntry(domain="htbw", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    entry.runtime_data = SimpleNamespace(
        records=[], stores=SimpleNamespace(destructive_changes_blocked=False)
    )
    return entry


@pytest.mark.parametrize("kind", STEPS)
async def test_a_flow_whose_case_closed_changes_nothing(
    hass: HomeAssistant, loaded: MockConfigEntry, recovery: ConfigurationRecovery, kind: Any
) -> None:
    """A dialog left open answers from what is true now."""
    flow = kind(loaded.entry_id, DEN)
    flow.hass = hass
    commit = AsyncMock()
    with patch.object(repairs, "async_commit", commit):
        for step in STEPS[kind]:
            result = await getattr(flow, f"async_step_{step}")()
            assert result["reason"] == "not_loaded"
        with patch.object(repairs, "recovery_for", return_value=recovery):
            for step in STEPS[kind]:
                result = await getattr(flow, f"async_step_{step}")()
                assert result["reason"] in ("already_resolved", "restore_record_invalid")
    commit.assert_not_awaited()


async def test_a_removal_that_was_not_saved_is_not_reported_as_removed(
    hass: HomeAssistant, loaded: MockConfigEntry, recovery: ConfigurationRecovery
) -> None:
    """CR-3: the evidence is put back, and a live record stays."""
    _evidence(recovery, _place("gone"))["state"] = "missing"
    lost = repairs.RecordRecoveryFlow(loaded.entry_id, DEN)
    displaced = repairs.AreaRecoveryFlow(loaded.entry_id, DEN)
    lost.hass = displaced.hass = hass
    confirmed = {repairs.CONFIRM: True}
    with patch.object(repairs, "recovery_for", return_value=recovery):
        with (
            patch.object(recovery, "async_commit", AsyncMock(return_value=True)),
            patch.object(repairs, "async_commit", AsyncMock()),
            patch.object(recovery, "restore_changes", return_value=[]),
        ):
            result = await lost.async_step_restore({})
            assert result["reason"] == "verification_failed"
        with patch.object(recovery, "async_commit", AsyncMock(return_value=False)):
            result = await lost.async_step_remove(confirmed)
        assert result["reason"] == "storage_failed" and recovery.is_missing(DEN)
        loaded.runtime_data.records = [_place("gone")]
        refused = AsyncMock(side_effect=CommissioningError("not_saved"))
        with patch.object(repairs, "async_commit", refused):
            result = await displaced.async_step_remove(confirmed)
        assert result["reason"] == "storage_failed"
        loaded.runtime_data.stores.destructive_changes_blocked = True
        assert (await displaced.async_step_remove(confirmed))["reason"] == "unprotected"


async def test_a_lost_store_is_started_again_only_when_it_can_be(
    hass: HomeAssistant, loaded: MockConfigEntry, recovery: ConfigurationRecovery
) -> None:
    """C2 to C5: a closed case, missing evidence or a failed write changes nothing."""
    flow = repairs.StoreLostFlow(loaded.entry_id, STORE_HOUSEHOLD, StoreCondition.LOST)
    evidence = repairs.StoreLostFlow(loaded.entry_id, STORAGE_KEY, StoreCondition.LOST)
    flow.hass = evidence.hass = hass
    for step in (flow.async_step_init, flow.async_step_restore, flow.async_step_start_empty):
        assert (await step())["reason"] == "already_resolved"
    failing = SimpleNamespace(
        async_restore=AsyncMock(return_value=False), async_reset=AsyncMock(return_value=False)
    )
    with (
        patch.object(repairs.StoreLostFlow, "_open", return_value=True),
        patch.object(repairs, "store_for", return_value=failing),
    ):
        with patch.object(repairs.RecoveryStore, "async_load", AsyncMock(return_value=False)):
            assert (await flow.async_step_restore())["reason"] == "restore_no_evidence"
        _evidence(recovery, _place())
        with patch.object(repairs, "recovery_for", return_value=recovery):
            assert (await flow.async_step_restore({}))["reason"] == "storage_failed"
        for each in (flow, evidence):
            result = await each.async_step_start_empty({repairs.CONFIRM: True})
            assert result["reason"] == "storage_failed"


async def test_an_unknown_condition_is_treated_as_lost(hass: HomeAssistant) -> None:
    """An issue an older or newer version raised still opens the careful flow."""
    flow = await repairs.async_create_fix_flow(
        hass,
        f"{repairs.STORE_ISSUE_PREFIX}synthetic",
        {"entry_id": "synthetic", "store": STORE_HOUSEHOLD, "condition": "unknown"},
    )
    assert isinstance(flow, repairs.StoreLostFlow)
    assert flow._condition is StoreCondition.LOST
