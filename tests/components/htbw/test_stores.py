"""Store persistence layer (WP-13A, Issue #231; DEC-03, DL-191).

Verifies the DEC-03 Store requirements of CAP-112 in foundation-contract.md,
*Configuration persistence and consistency*: configuration placement (BW-REQ-2044 to
BW-REQ-2056), cross-store consistency CR-1 to CR-9 (BW-REQ-2057 to BW-REQ-2065) and the
corruption and failure responses C1 to C9 (BW-REQ-2066 to BW-REQ-2075), with the recovery
adaptations WP-13A carries (BW-REQ-2077, BW-REQ-2083, BW-REQ-2084, BW-REQ-2086,
BW-REQ-2087, BW-REQ-2090). Home Assistant's own Store helper runs unmodified over the
harness's storage dictionary; a missing, corrupt, unreadable, newer or unwritable file is
produced through that helper's real code paths. Synthetic data only.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Iterator, Mapping
from typing import Any
from unittest.mock import AsyncMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers import storage as storage_helper
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util.file import WriteError
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.repairs import (
    process_repair_fix_flow,
    start_repair_fix_flow,
)
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.htbw import stores as stores_module
from custom_components.htbw.const import (
    CONF_RESTORE_KEY,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_STORE_MARKERS,
    DOMAIN,
    RETENTION_DELETE,
    STORE_HOUSEHOLD,
    STORE_TRUST,
    STORE_UNREADABLE_ISSUE_THRESHOLD,
    StoreCondition,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.recovery import DATA_RECOVERY, ISSUE_UNPROTECTED, recovery_for
from custom_components.htbw.recovery import STORAGE_KEY as RECOVERY_KEY
from custom_components.htbw.stores import (
    DATA_BLOCKED,
    DATA_UNREADABLE,
    StoreRole,
    StoreSet,
    StoreSpec,
    empty_document,
    issue_id,
    pending_issue_id,
)

from .conftest import INITIALIZED_MARKERS, household_entry, room_record

SYNTHETIC_SECRET = "synthetic-app-secret-never-copied"


def _envelope(key: str, data: Any, version: int = 1, minor: int = 1) -> dict[str, Any]:
    return {"version": version, "minor_version": minor, "key": key, "data": data}


def _recovery_file(entry_id: str) -> dict[str, Any]:
    return _envelope(RECOVERY_KEY, {"entries": {entry_id: {"records": {}, "events": []}}})


@pytest.fixture
async def repairs(hass: HomeAssistant) -> None:
    """The native Repairs integration, for fixable issues and their fix flows."""
    assert await async_setup_component(hass, "repairs", {})


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> bool:
    entry.add_to_hass(hass)
    result = await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return result


async def _restart(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A fresh process: nothing in memory, non-persistent issues gone, storage kept."""
    await hass.config_entries.async_unload(entry.entry_id)
    hass.data.pop(DATA_RECOVERY, None)
    hass.data.pop(DATA_UNREADABLE, None)
    hass.data.pop(DATA_BLOCKED, None)
    registry = ir.async_get(hass)
    for domain, issue in list(registry.issues):
        if domain == DOMAIN and not registry.issues[(domain, issue)].is_persistent:
            ir.async_delete_issue(hass, DOMAIN, issue)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _issue(hass: HomeAssistant, issue: str) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, issue)


def _store_set(entry: MockConfigEntry) -> StoreSet:
    stores: StoreSet = entry.runtime_data.stores
    return stores


def _marked_entry(**kwargs: Any) -> MockConfigEntry:
    """An entry whose Stores were all initialized before; none is on disk unless seeded.

    No Household Setting awaits the move into htbw.household (DL-203), so setup writes
    nothing the Store tests do not arrange themselves.
    """
    kwargs.setdefault("options", {})
    return household_entry(
        data={CONF_STORE_MARKERS: dict(INITIALIZED_MARKERS)}, seed=False, **kwargs
    )


def _first_install() -> MockConfigEntry:
    """A first installation with no Household Setting awaiting the move (DL-203).

    The move of the installation retention choice is verified on its own
    (``test_first_run_initializes_each_store_then_marks_it_without_a_reload`` and
    ``test_household_settings.py``).
    """
    return household_entry(seed=False, options={})


def _synthetic_places(title: str) -> dict[str, Any]:
    """``htbw.household`` ``places`` content holding one synthetic Place."""
    return {"area_synthetic": {"id": "place~synthetic", "title": title, "data": {}}}


def _fail_reads(
    monkeypatch: pytest.MonkeyPatch, storage: dict[str, Any], key: str, cause: Exception
) -> dict[str, Any]:
    """Make one key's file fail to read through Home Assistant's own Store code path.

    A JSON decode error is corruption: Home Assistant moves the file aside (recorded in
    the returned dictionary) and the load returns None. Any other cause is re-raised.
    """
    io_class = storage_helper._FileStoreIO
    original_load = io_class.async_load
    moved: dict[str, Any] = {}

    async def load(self: Any) -> Any:
        if self._key == key and (key in storage or not isinstance(cause, json.JSONDecodeError)):
            raise HomeAssistantError(f"Error while loading {key}") from cause
        return await original_load(self)

    async def move_corrupt(self: Any, postfix: str) -> str:
        moved[f"{self._key}{postfix}"] = storage.pop(self._key)
        return f"{self.path}{postfix}"

    monkeypatch.setattr(io_class, "async_load", load)
    monkeypatch.setattr(io_class, "async_move_corrupt", move_corrupt)
    return moved


def _corrupt(monkeypatch: pytest.MonkeyPatch, storage: dict[str, Any], key: str) -> dict[str, Any]:
    return _fail_reads(monkeypatch, storage, key, json.JSONDecodeError("synthetic", "{", 1))


# --- Configuration placement and C1 ----------------------------------------------------------


@pytest.fixture(autouse=True)
def only_the_stores(request: pytest.FixtureRequest) -> Iterator[None]:
    """How a Store saves and loads, without the one thing a new installation records by itself.

    The first run below keeps it, and shows exactly what is written; its own behaviour is in
    ``test_assets.py``.
    """
    with pytest.MonkeyPatch.context() as patched:
        if "first_run" not in request.node.name:
            patched.setattr("custom_components.htbw.async_seed_asset_label", AsyncMock())
        yield


async def test_first_run_initializes_each_store_then_marks_it_without_a_reload(
    hass: HomeAssistant, hass_storage: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """C1, BW-REQ-2044, BW-REQ-2049, BW-REQ-2067: a verified first write, then the marker.

    The marker is recorded before the update listener exists, so the entry is not reloaded
    and nothing the household sees changes. BW-REQ-2050, BW-REQ-2051 (DL-203): the
    retention choice the config flow left in the entry is then committed to htbw.household
    with one verified write, given evidence, and removed from the entry, still without a
    reload.
    """
    reloads: list[str] = []
    original_reload = hass.config_entries.async_reload

    async def reload(entry_id: str) -> bool:
        reloads.append(entry_id)
        return await original_reload(entry_id)

    monkeypatch.setattr(hass.config_entries, "async_reload", reload)
    entry = household_entry(seed=False)
    assert await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert reloads == []
    assert entry.data[CONF_STORE_MARKERS] == INITIALIZED_MARKERS
    assert set(entry.data) == {CONF_STORE_MARKERS, CONF_RESTORE_KEY}
    assert entry.options == {}
    assert hass_storage[STORE_TRUST]["data"] == empty_document()
    # The label new Assets start with is the only other thing a new installation records (DL-322).
    label = lr.async_get(hass).async_get_label_by_name("Asset")
    assert label is not None
    home = hass_storage[STORE_HOUSEHOLD]["data"]["content"]["home_resources"]
    assert home == {"asset_labels": [label.label_id], "changed": home["changed"]}
    assert home["changed"]["actor"] == "behaveswell"
    assert hass_storage[STORE_HOUSEHOLD]["data"] == {
        "generation": 2,
        "pending_operations": [],
        "content": {
            "settings": {CONF_RETAIN_ENROLLMENT_RECORDINGS: RETENTION_DELETE},
            "home_resources": home,
        },
    }
    for key in (STORE_HOUSEHOLD, STORE_TRUST):
        assert (hass_storage[key]["version"], hass_storage[key]["minor_version"]) == (1, 1)
    section = hass_storage[RECOVERY_KEY]["data"]["entries"][entry.entry_id]
    assert section["records"] == {}
    assert section["settings"]["snapshot"] == {CONF_RETAIN_ENROLLMENT_RECORDINGS: RETENTION_DELETE}
    assert section["settings"]["generation"] == 2
    assert not [i for (d, i) in ir.async_get(hass).issues if d == DOMAIN]
    stores = _store_set(entry)
    assert stores.trust_available and not stores.destructive_changes_blocked


async def test_household_and_trust_stores_are_private_atomic_and_separate(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """BW-REQ-2045, BW-REQ-2046, BW-REQ-2048, BW-REQ-2064 (CR-8), NF-1: the native Store
    helper with atomic_writes and private; one Store per responsibility; Places stay in
    ``htbw.household`` and nowhere else (CR-1, BW-REQ-2057); the entry has no subentries."""
    entry = household_entry(data={"voice_evidence_secret": SYNTHETIC_SECRET})
    assert await _setup(hass, entry)
    stores = _store_set(entry)
    for key, role in ((STORE_HOUSEHOLD, StoreRole.HOUSEHOLD), (STORE_TRUST, StoreRole.TRUST)):
        store = stores.stores[key]
        assert store.role is role
        io = store._store._io
        assert io._atomic_writes is True and io._private is True
    serialized = json.dumps({k: hass_storage[k] for k in (STORE_HOUSEHOLD, STORE_TRUST)})
    assert SYNTHETIC_SECRET not in serialized
    assert "area_den" in json.dumps(hass_storage[STORE_HOUSEHOLD])
    assert "area_den" not in json.dumps(hass_storage[STORE_TRUST])
    assert "area_den" not in json.dumps(dict(entry.data)) and entry.subentries == {}


async def test_existing_stores_load_unchanged_on_restart(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """BW-REQ-2084: a restart reads what was saved; nothing is reinitialized."""
    entry = _first_install()
    assert await _setup(hass, entry)
    result = await _store_set(entry).async_commit(
        STORE_HOUSEHOLD, lambda content: content.update(places=_synthetic_places("Synthetic Home"))
    )
    assert result.verified and result.generation == 1
    saved = copy.deepcopy(hass_storage[STORE_HOUSEHOLD])
    await _restart(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass_storage[STORE_HOUSEHOLD] == saved
    household = _store_set(entry).household
    assert household.condition is StoreCondition.READY and household.generation == 1
    assert entry.data[CONF_STORE_MARKERS] == INITIALIZED_MARKERS


async def test_a_store_written_before_its_marker_is_adopted_not_reset(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """C1 ordering: a restart between the first write and the marker keeps the file.

    The first write is the initial document, so only that is adopted without a marker.
    """
    document = empty_document()
    hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, document)
    entry = _first_install()
    assert await _setup(hass, entry)
    assert hass_storage[STORE_HOUSEHOLD]["data"] == document
    assert entry.data[CONF_STORE_MARKERS] == INITIALIZED_MARKERS


@pytest.mark.parametrize("key", [STORE_HOUSEHOLD, STORE_TRUST])
async def test_a_residual_store_from_an_earlier_installation_is_never_adopted(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    repairs: None,
    hass_client: ClientSessionGenerator,
    key: str,
) -> None:
    """C1, BW-REQ-2067 (WP-13; HA-DEV clean baseline): a new entry finds a Store with
    content it did not write. It is never adopted and never deleted automatically; the
    household is told, and only an explicit confirmation starts it afresh."""
    residual = {
        "generation": 7,
        "pending_operations": [],
        "content": {"places": _synthetic_places("Synthetic Residual")}
        if key == STORE_HOUSEHOLD
        else {"synthetic": True},
    }
    hass_storage[key] = _envelope(key, copy.deepcopy(residual))
    entry = _first_install()
    loaded = await _setup(hass, entry)
    issue = issue_id(StoreCondition.RESIDUAL, key)
    assert (found := _issue(hass, issue)) is not None and found.is_fixable
    assert hass_storage[key]["data"] == residual
    if key == STORE_HOUSEHOLD:
        assert not loaded and entry.state is ConfigEntryState.SETUP_ERROR
    else:
        assert loaded and not _store_set(entry).trust_available
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, issue)
    assert flow["step_id"] == "start_empty"
    refused = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": False})
    assert refused["errors"] == {"confirm": "confirm_required"}
    assert hass_storage[key]["data"] == residual
    done = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass_storage[key]["data"] == empty_document()
    assert _issue(hass, issue) is None


# --- C2: htbw.household lost -------------------------------------------------------------


@pytest.mark.parametrize("cause", ["missing", "corrupt"])
async def test_a_lost_household_store_is_never_a_fresh_install(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    repairs: None,
    monkeypatch: pytest.MonkeyPatch,
    cause: str,
) -> None:
    """C2, BW-REQ-2066, BW-REQ-2068: ConfigEntryError, nothing written, a fixable issue;
    native objects are untouched; the .corrupt copy is kept."""
    hass_storage[STORE_TRUST] = _envelope(STORE_TRUST, empty_document())
    moved: dict[str, Any] = {}
    if cause == "corrupt":
        hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, {"damaged": True})
        moved = _corrupt(monkeypatch, hass_storage, STORE_HOUSEHOLD)
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.reason is not None and "missing or damaged" in entry.reason
    assert STORE_HOUSEHOLD not in hass_storage
    issue = _issue(hass, issue_id(StoreCondition.LOST, STORE_HOUSEHOLD))
    assert issue is not None and issue.is_fixable
    if cause == "corrupt":
        (corrupt_copy,) = moved.values()
        assert corrupt_copy["data"] == {"damaged": True}


async def test_household_fix_flow_starts_again_only_after_confirmation(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    repairs: None,
    hass_client: ClientSessionGenerator,
) -> None:
    """C2: the household chooses, while the entry is in SETUP_ERROR; then it loads.

    Starting empty restores nothing from recovery evidence and is never the default.
    """
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    client = await hass_client()
    issue = issue_id(StoreCondition.LOST, STORE_HOUSEHOLD)
    flow = await start_repair_fix_flow(client, DOMAIN, issue)
    assert flow["type"] == "menu" and flow["menu_options"] == ["restore", "start_empty"]
    flow = await process_repair_fix_flow(client, flow["flow_id"], {"next_step_id": "start_empty"})
    assert flow["step_id"] == "start_empty"
    refused = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": False})
    assert refused["errors"] == {"confirm": "confirm_required"}
    assert STORE_HOUSEHOLD not in hass_storage
    done = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass_storage[STORE_HOUSEHOLD]["data"] == empty_document()
    assert _issue(hass, issue) is None
    assert entry.runtime_data.records == []


# --- C3: htbw.trust lost --------------------------------------------------------------------


async def test_lost_trust_fails_closed_while_home_control_continues(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    repairs: None,
    hass_client: ClientSessionGenerator,
) -> None:
    """C3, BW-REQ-2069, CR-7 (BW-REQ-2063), BW-REQ-2090: the entry loads; trust is
    unavailable; reconciliation never recreates it; the household grants again."""
    hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, empty_document())
    entry = _marked_entry()
    assert await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert not _store_set(entry).trust_available
    issue = issue_id(StoreCondition.LOST, STORE_TRUST)
    assert (found := _issue(hass, issue)) is not None and found.is_fixable
    for _ in range(2):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert STORE_TRUST not in hass_storage and not _store_set(entry).trust_available
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, issue)
    done = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert hass_storage[STORE_TRUST]["data"] == empty_document()
    assert _store_set(entry).trust_available and _issue(hass, issue) is None


# --- C4: recovery evidence lost --------------------------------------------------------------


async def test_lost_recovery_evidence_is_not_restarted_until_acknowledged(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    repairs: None,
    hass_client: ClientSessionGenerator,
) -> None:
    """C4, BW-REQ-2070, BW-REQ-2083, BW-REQ-2086: configuration continues; nothing is
    written; destructive changes report blocked; the household acknowledges, then the
    evidence is rebuilt from current configuration."""
    for key in (STORE_HOUSEHOLD, STORE_TRUST):
        hass_storage[key] = _envelope(key, empty_document())
    entry = _marked_entry()
    assert await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert RECOVERY_KEY not in hass_storage
    stores = _store_set(entry)
    assert stores.destructive_changes_blocked
    issue = issue_id(StoreCondition.LOST, RECOVERY_KEY)
    assert (found := _issue(hass, issue)) is not None and found.is_fixable
    assert _issue(hass, ISSUE_UNPROTECTED) is None
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert RECOVERY_KEY not in hass_storage
    client = await hass_client()
    flow = await start_repair_fix_flow(client, DOMAIN, issue)
    done = await process_repair_fix_flow(client, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    section = hass_storage[RECOVERY_KEY]["data"]["entries"][entry.entry_id]
    assert [e["kind"] for e in section["events"]] == ["evidence_rebuilt"]
    recovery = recovery_for(hass, entry.entry_id)
    assert recovery is not None and recovery.protected
    assert not _store_set(entry).destructive_changes_blocked
    assert _issue(hass, issue) is None


# --- C5: a governed-record Store lost ---------------------------------------------------------


async def test_a_lost_governed_record_store_fails_only_its_own_responsibility(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """C5, BW-REQ-2071: that responsibility fails closed; others continue; nothing is
    fabricated. Governed-record Stores arrive with later work packages; a synthetic one
    exercises the shared classification."""
    entry = _first_install()
    assert await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    governed = StoreSpec(f"{DOMAIN}.synthetic_records", StoreRole.GOVERNED, "synthetic records")
    markers = {**entry.data[CONF_STORE_MARKERS], governed.key: 1}
    hass.config_entries.async_update_entry(entry, data={CONF_STORE_MARKERS: markers})
    stores = StoreSet(
        hass,
        entry,
        recovery_for(hass, entry.entry_id),  # type: ignore[arg-type]
        specs=(*stores_module.DEFAULT_SPECS, governed),
    )
    await stores.async_setup()
    assert stores.stores[governed.key].condition is StoreCondition.LOST
    assert not stores.stores[governed.key].readable
    assert stores.household.readable and stores.trust_available
    assert governed.key not in hass_storage
    found = _issue(hass, issue_id(StoreCondition.LOST, governed.key))
    assert found is not None and found.translation_key == "store_lost_governed"


# --- C6: unreadable ---------------------------------------------------------------------------


async def test_an_unreadable_household_store_is_retried_then_reported(
    hass: HomeAssistant, hass_storage: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """C6, BW-REQ-2072: ConfigEntryNotReady (retried); Repairs only after repeated failure;
    the OSError reaches Core wrapped in HomeAssistantError (NF-18)."""
    hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, empty_document())
    saved = copy.deepcopy(hass_storage[STORE_HOUSEHOLD])
    _fail_reads(monkeypatch, hass_storage, STORE_HOUSEHOLD, OSError(5, "synthetic I/O error"))
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    issue = issue_id(StoreCondition.UNREADABLE, STORE_HOUSEHOLD)
    assert _issue(hass, issue) is None
    for _ in range(STORE_UNREADABLE_ISSUE_THRESHOLD - 1):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert _issue(hass, issue) is not None
    assert hass_storage[STORE_HOUSEHOLD] == saved
    monkeypatch.undo()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert _issue(hass, issue) is None


async def test_unreadable_trust_leaves_the_entry_running_and_fails_closed(
    hass: HomeAssistant, hass_storage: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """C6, CR-5 (BW-REQ-2061): another Store's function is unavailable until reload."""
    for key in (STORE_HOUSEHOLD, STORE_TRUST):
        hass_storage[key] = _envelope(key, empty_document())
    hass_storage[RECOVERY_KEY] = _recovery_file("placeholder")
    _fail_reads(monkeypatch, hass_storage, STORE_TRUST, OSError(13, "synthetic denial"))
    entry = _marked_entry()
    assert await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert not _store_set(entry).trust_available
    monkeypatch.undo()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _store_set(entry).trust_available


# --- C7, C8 and unexpected shapes ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "version", "minor"),
    [(STORE_HOUSEHOLD, 2, 1), (STORE_HOUSEHOLD, 1, 2), (STORE_TRUST, 2, 1)],
    ids=["household newer major", "household newer minor", "trust newer major"],
)
async def test_a_newer_stored_version_is_never_overwritten(
    hass: HomeAssistant, hass_storage: dict[str, Any], key: str, version: int, minor: int
) -> None:
    """C7, BW-REQ-2073: ConfigEntryError and an issue; the newer file stays as it is."""
    for other in (STORE_HOUSEHOLD, STORE_TRUST):
        hass_storage[other] = _envelope(other, empty_document())
    hass_storage[key] = _envelope(key, {"future": True}, version, minor)
    newer = copy.deepcopy(hass_storage[key])
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert hass_storage[key] == newer
    found = _issue(hass, issue_id(StoreCondition.NEWER_VERSION, key))
    assert found is not None and found.translation_placeholders["version"] == str(version)


async def test_a_failed_migration_leaves_the_stored_file_as_it_was(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """C8, BW-REQ-2074: ConfigEntryError; an issue naming the failing version."""
    hass_storage[STORE_TRUST] = _envelope(STORE_TRUST, empty_document())
    hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, {"old": True}, 0, 3)
    older = copy.deepcopy(hass_storage[STORE_HOUSEHOLD])
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert hass_storage[STORE_HOUSEHOLD] == older
    found = _issue(hass, issue_id(StoreCondition.MIGRATION_FAILED, STORE_HOUSEHOLD))
    assert found is not None and found.translation_placeholders["version"] == "0.3"


@pytest.mark.parametrize(
    "data",
    [
        {"generation": -1, "pending_operations": [], "content": {}},
        {"generation": 0, "pending_operations": [{"kind": "no id"}], "content": {}},
        {"places": []},
    ],
    ids=["negative generation", "operation without id", "not an envelope"],
)
async def test_a_household_store_of_another_shape_is_never_overwritten(
    hass: HomeAssistant, hass_storage: dict[str, Any], data: dict[str, Any]
) -> None:
    """An undetected shape problem is not a fresh install either; the file is kept."""
    hass_storage[STORE_HOUSEHOLD] = _envelope(STORE_HOUSEHOLD, data)
    entry = _marked_entry()
    assert not await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert hass_storage[STORE_HOUSEHOLD]["data"] == data


# --- C9 and the commit point (CR-2, CR-4, CR-6) -----------------------------------------------


async def test_a_commit_is_acknowledged_only_after_a_verified_read_back(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """CR-2 (BW-REQ-2058), CR-6 (BW-REQ-2062), BW-REQ-2049: one verified write, a higher
    generation, operation identifiers minted before the write and saved with it."""
    entry = _first_install()
    assert await _setup(hass, entry)
    stores = _store_set(entry)
    result = await stores.async_commit(
        STORE_HOUSEHOLD,
        lambda content: content.update(places=_synthetic_places("Synthetic Home")),
        ({"kind": "synthetic_follow_up", "target": "synthetic"},),
    )
    assert result.verified and result.generation == 1
    (operation_id,) = result.operation_ids
    reader: Store[dict[str, Any]] = Store(hass, 1, STORE_HOUSEHOLD, minor_version=1)
    on_disk = await reader.async_load()
    assert on_disk is not None
    assert on_disk["generation"] == 1
    assert on_disk["content"] == {"places": _synthetic_places("Synthetic Home")}
    assert on_disk["pending_operations"] == [
        {"kind": "synthetic_follow_up", "target": "synthetic", "id": operation_id}
    ]


@pytest.mark.parametrize("failure", ["write error", "read-back differs"])
async def test_an_unverified_write_is_not_acknowledged_and_blocks_further_writes(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    """C9, BW-REQ-2075, BW-REQ-2086: memory returns to the last verified state, writes stop
    until a verified write succeeds (the next setup), and Repairs explains it."""
    entry = _first_install()
    assert await _setup(hass, entry)
    stores = _store_set(entry)
    household = stores.household
    before = household.document
    if failure == "write error":

        async def fail(self: Store[Any], data: dict[str, Any]) -> None:
            raise WriteError("synthetic disk failure")

        monkeypatch.setattr(Store, "_async_write_data", fail)
    else:
        io_class = storage_helper._FileStoreIO
        original_write = io_class.async_write

        async def altered(self: Any, mode: str, json_data: str | bytes) -> None:
            await original_write(self, mode, json_data)
            if self._key == STORE_HOUSEHOLD:
                hass_storage[STORE_HOUSEHOLD]["data"]["content"] = {"altered": True}

        monkeypatch.setattr(io_class, "async_write", altered)
    result = await stores.async_commit(
        STORE_HOUSEHOLD, lambda c: c.update(places=_synthetic_places("Synthetic 1"))
    )
    assert not result.verified and result.operation_ids == ()
    assert household.condition is StoreCondition.WRITE_BLOCKED
    assert household.document == before and household.generation == 0
    issue = issue_id(StoreCondition.WRITE_BLOCKED, STORE_HOUSEHOLD)
    assert _issue(hass, issue) is not None
    monkeypatch.undo()
    refused = await stores.async_commit(
        STORE_HOUSEHOLD, lambda c: c.update(places=_synthetic_places("Synthetic 2"))
    )
    assert not refused.verified
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _store_set(entry).household.condition is StoreCondition.READY
    assert hass_storage[STORE_HOUSEHOLD]["data"] == empty_document()
    assert _issue(hass, issue) is None


async def test_a_write_deferred_while_home_assistant_stops_is_not_acknowledged(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """C9 read-back through a second Store instance: a deferred write is not on disk."""
    entry = _first_install()
    assert await _setup(hass, entry)
    stores = _store_set(entry)
    hass.set_state(CoreState.stopping)
    try:
        result = await stores.async_commit(
            STORE_HOUSEHOLD, lambda c: c.update(places=_synthetic_places("Synthetic 1"))
        )
    finally:
        hass.set_state(CoreState.running)
    assert not result.verified
    assert stores.household.generation == 0


async def test_pending_follow_ups_resume_at_every_setup(
    hass: HomeAssistant, hass_storage: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """CR-4 (BW-REQ-2060), BW-REQ-2087, CR-7: a follow-up travels with the commit, is
    resumed after a restart, raises Repairs while unresolved, and is removed once done."""
    entry = _first_install()
    assert await _setup(hass, entry)
    result = await _store_set(entry).async_commit(
        STORE_HOUSEHOLD, lambda c: None, ({"kind": "synthetic_follow_up"},)
    )
    assert result.verified
    issue = pending_issue_id(STORE_HOUSEHOLD)

    await _restart(hass, entry)
    assert (found := _issue(hass, issue)) is not None
    assert found.translation_placeholders["count"] == "1"

    async def failing(hass: HomeAssistant, stores: StoreSet, op: Mapping[str, Any]) -> bool:
        raise HomeAssistantError("synthetic follow-up failure")

    monkeypatch.setitem(stores_module.PENDING_HANDLERS, "synthetic_follow_up", failing)
    await _restart(hass, entry)
    assert _issue(hass, issue) is not None
    assert len(hass_storage[STORE_HOUSEHOLD]["data"]["pending_operations"]) == 1

    seen: list[str] = []

    async def complete(hass: HomeAssistant, stores: StoreSet, op: Mapping[str, Any]) -> bool:
        seen.append(op["id"])
        return True

    monkeypatch.setitem(stores_module.PENDING_HANDLERS, "synthetic_follow_up", complete)
    await _restart(hass, entry)
    assert seen == list(result.operation_ids)
    assert hass_storage[STORE_HOUSEHOLD]["data"]["pending_operations"] == []
    assert hass_storage[STORE_HOUSEHOLD]["data"]["generation"] == 1
    assert _issue(hass, issue) is None


# --- Existing behaviour, diagnostics and removal -----------------------------------------------


async def test_existing_recovery_evidence_is_migrated_and_tracks_every_place(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """BW-REQ-2077, Recovery adaptation (P-09): evidence written by WP-13A (schema 1.1) is
    migrated forward, its history kept, and every Place is tracked at its generation."""
    entry = household_entry(
        rooms=[
            room_record("area_kitchen", "Kitchen", []),
            room_record("area_hall", "Hall", []),
        ]
    )
    history = [{"at": "2026-12-15T00:00:00+00:00", "kind": "snapshot_created"}]
    evidence = {"entries": {entry.entry_id: {"records": {}, "events": list(history)}}}
    hass_storage[RECOVERY_KEY] = _envelope(RECOVERY_KEY, evidence)
    assert await _setup(hass, entry)
    saved = hass_storage[RECOVERY_KEY]
    assert (saved["version"], saved["minor_version"]) == (1, 2)
    section = saved["data"]["entries"][entry.entry_id]
    assert section["events"][: len(history)] == history
    assert set(section["records"]) == {"place~area_kitchen", "place~area_hall"}
    assert {r["generation"] for r in section["records"].values()} == {1}
    assert entry.data[CONF_STORE_MARKERS][RECOVERY_KEY] == 1
    assert {r.key for r in entry.runtime_data.records} == {"area_kitchen", "area_hall"}
    assert len(entry.runtime_data.rooms) == 2


async def test_diagnostics_report_conditions_and_counts_only(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """BW-REQ-2050 privacy: no configuration, Person or trust content in diagnostics."""
    entry = _first_install()
    assert await _setup(hass, entry)
    await _store_set(entry).async_commit(
        STORE_HOUSEHOLD,
        lambda c: c.update(places=_synthetic_places("Synthetic Home")),
        ({"kind": "synthetic_follow_up", "target": "synthetic-target"},),
    )
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    summary = diagnostics["stores"]
    assert summary[STORE_HOUSEHOLD] == {
        "role": "household",
        "condition": "ready",
        "marked": True,
        "generation": 1,
        "pending_operations": 1,
        "unresolved_operations": 0,
    }
    assert summary[RECOVERY_KEY]["condition"] == "ready"
    assert summary["trust_available"] is True
    text = json.dumps(summary)
    assert "Synthetic Home" not in text and "synthetic-target" not in text


async def test_deleting_the_integration_removes_its_stores(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """The Stores hold no configuration or trust content yet; deletion leaves none behind."""
    entry = _first_install()
    assert await _setup(hass, entry)
    assert STORE_HOUSEHOLD in hass_storage and STORE_TRUST in hass_storage
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    for key in (STORE_HOUSEHOLD, STORE_TRUST, RECOVERY_KEY):
        assert key not in hass_storage
