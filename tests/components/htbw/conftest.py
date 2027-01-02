"""Pytest fixtures for HTBW Core tests.

WP-13 (DEC-03, DL-191; Issue #232): one household HTBW config entry (version 3) without
subentries; the household configuration -- every Place and Merged Place -- is a record in
the ``htbw.household`` Store. ``mock_config_entry`` is that household entry with one
unconfigured Den Place. Seeded records are written to Home Assistant's mocked storage
(``hass_storage``) before setup, with the initialization marker that says the Store was
created by this installation. Room-level helpers read and write the Den Place through
the governed commit path, as the Places workspace does.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
from homeassistant.components import file_upload
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw.const import (
    CONF_AREA_IDS,
    CONF_ASSIGNMENTS,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_ROOM_ID,
    CONF_STORE_MARKERS,
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_TITLE,
    HOUSEHOLD_UNIQUE_ID,
    RECORD_MERGED,
    RECORD_PLACE,
    RETENTION_DELETE,
    STORE_HOUSEHOLD,
)
from custom_components.htbw.storage import HOUSEHOLD_SETTINGS, SECTION_SETTINGS, PlaceRecord

# The initialization markers a first setup records in the household entry (WP-13A, C1):
# each Store's key and schema version. They are the entry's only data until a provider
# connection is added.
INITIALIZED_MARKERS = {
    "htbw.household": 1,
    "htbw.trust": 1,
    "htbw.truth": 1,
    "htbw.merged_place_recovery": 1,
}

DEN_ROOM_ID = "area_den"
DEN_PLACE_ID = "place~area_den"

# Home Assistant's mocked storage for the running test (``hass_storage``).
_STORAGE: dict[str, Any] = {}


@pytest.fixture(autouse=True)
def _household_storage(hass_storage: dict[str, Any]) -> dict[str, Any]:
    """Let ``household_entry`` seed ``htbw.household`` in the mocked storage."""
    global _STORAGE  # noqa: PLW0603
    _STORAGE = hass_storage
    return hass_storage


@pytest.fixture(autouse=True)
def _own_upload_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep what is uploaded apart from tests that run at the same time."""
    monkeypatch.setattr(file_upload, "TEMP_DIR_NAME", str(tmp_path / "uploads"))


def room_record(
    room_id: str,
    title: str,
    assignments: list[dict[str, Any]],
    *,
    place_id: str | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One Place record to seed: an Area's Room configuration."""
    return {
        "kind": RECORD_PLACE,
        "key": room_id,
        "id": place_id or f"place~{room_id}",
        "title": title,
        "data": data
        if data is not None
        else {CONF_ROOM_ID: room_id, CONF_ASSIGNMENTS: assignments},
    }


def merged_place_record(
    merged_id: str,
    title: str,
    area_ids: list[str],
    *,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One Merged Place record to seed (DL-162)."""
    return {
        "kind": RECORD_MERGED,
        "key": merged_id,
        "title": title,
        "data": data if data is not None else {CONF_AREA_IDS: area_ids, CONF_ASSIGNMENTS: []},
    }


def household_content(records: list[dict[str, Any]]) -> dict[str, Any]:
    """``htbw.household`` content holding the given records."""
    content: dict[str, Any] = {"places": {}, "merged": {}}
    for record in records:
        if record["kind"] == RECORD_MERGED:
            content["merged"][record["key"]] = {
                "title": record["title"],
                "data": copy.deepcopy(record["data"]),
            }
        else:
            content["places"][record["key"]] = {
                "id": record["id"],
                "title": record["title"],
                "data": copy.deepcopy(record["data"]),
            }
    return content


def seed_household(
    storage: dict[str, Any],
    records: list[dict[str, Any]],
    settings: dict[str, Any] | None = None,
) -> None:
    """Write ``htbw.household`` holding the records (and Household Settings), as a verified
    Store would."""
    content = household_content(records)
    if settings is not None:
        content[SECTION_SETTINGS] = dict(settings)
    storage[STORE_HOUSEHOLD] = {
        "version": 1,
        "minor_version": 1,
        "key": STORE_HOUSEHOLD,
        "data": {"generation": 1, "pending_operations": [], "content": content},
    }


def household_entry(
    *,
    rooms: list[dict[str, Any]] | None = None,
    data: dict[str, Any] | None = None,
    options: dict[str, Any] | None = None,
    seed: bool = True,
) -> MockConfigEntry:
    """Build the household HTBW entry and seed its configuration records.

    ``rooms`` are ``room_record`` and ``merged_place_record`` results; by default, one
    unconfigured Den Place. The household Store is marked as initialized by this
    installation, as it is after a first setup. ``seed=False`` writes no Store and adds no
    marker: a first installation, or a test that arranges the Stores itself.

    Household Settings (DL-203) in ``options`` (by default the DL-145 retention choice) are
    where they are after a first setup: in the seeded ``htbw.household``, not in the entry.
    With ``seed=False`` they stay in the entry, as the config flow leaves them, and setup
    moves them.
    """
    entry_data = dict(data or {})
    entry_options = (
        dict(options)
        if options is not None
        else {CONF_RETAIN_ENROLLMENT_RECORDINGS: RETENTION_DELETE}
    )
    if seed:
        records = rooms if rooms is not None else [room_record(DEN_ROOM_ID, "Den", [])]
        settings = {k: v for k, v in entry_options.items() if k in HOUSEHOLD_SETTINGS}
        entry_options = {k: v for k, v in entry_options.items() if k not in HOUSEHOLD_SETTINGS}
        seed_household(_STORAGE, records, settings or None)
        markers = dict(entry_data.get(CONF_STORE_MARKERS, {}))
        markers.setdefault(STORE_HOUSEHOLD, 1)
        entry_data[CONF_STORE_MARKERS] = markers
    return MockConfigEntry(
        domain=DOMAIN,
        title=HOUSEHOLD_TITLE,
        unique_id=HOUSEHOLD_UNIQUE_ID,
        version=HOUSEHOLD_ENTRY_VERSION,
        minor_version=1,
        data=entry_data,
        options=entry_options,
    )


def place(entry: MockConfigEntry, area_id: str) -> PlaceRecord | None:
    """The live Place record for an Area, if any."""
    return next(
        (r for r in entry.runtime_data.records if not r.is_merged and r.key == area_id), None
    )


def merged(entry: MockConfigEntry, merged_id: str | None = None) -> list[PlaceRecord]:
    """The live Merged Place records (or the one with this identifier)."""
    return [
        r
        for r in entry.runtime_data.records
        if r.is_merged and (merged_id is None or r.key == merged_id)
    ]


def den(entry: MockConfigEntry) -> PlaceRecord:
    """Return the Den Place record."""
    record = place(entry, DEN_ROOM_ID)
    assert record is not None
    return record


async def set_den_assignments(
    hass: HomeAssistant, entry: MockConfigEntry, assignments: list[dict[str, Any]]
) -> None:
    """Write the Den Place's records through the governed commit path."""
    from custom_components.htbw.household import async_commit  # noqa: PLC0415
    from custom_components.htbw.storage import put  # noqa: PLC0415

    current = den(entry)
    record = PlaceRecord(
        RECORD_PLACE,
        current.key,
        current.record_id,
        current.title,
        {**current.data, CONF_ROOM_ID: DEN_ROOM_ID, CONF_ASSIGNMENTS: assignments},
    )
    await async_commit(hass, entry, [put(record, current)])
    await hass.async_block_till_done()


def stored_household(storage: dict[str, Any]) -> dict[str, Any]:
    """The ``htbw.household`` content on (mocked) disk."""
    content: dict[str, Any] = storage[STORE_HOUSEHOLD]["data"]["content"]
    return content


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return the household HTBW entry with one unconfigured Den Place."""
    return household_entry()


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """Set up the HTBW Core integration for tests."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry


# Integration Settings sections (DL-211), in the order the native menu offers them.
OPTIONS_SECTIONS = ["connected_storage", "voice_evidence"]


async def open_options_section(hass: HomeAssistant, entry: MockConfigEntry, section: str) -> Any:
    """Open Integration Settings and choose one section from its native menu."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "init"
    assert result["menu_options"] == OPTIONS_SECTIONS
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": section}
    )


def offered_fields(result: Any) -> list[str]:
    """The field names a form offers, in order."""
    return [key.schema for key in result["data_schema"].schema]


async def update_place_data(
    hass: HomeAssistant, entry: MockConfigEntry, record: PlaceRecord, data: dict[str, Any]
) -> None:
    """Replace one record's data through the governed commit path."""
    from custom_components.htbw.household import async_commit  # noqa: PLC0415
    from custom_components.htbw.storage import put  # noqa: PLC0415

    new = PlaceRecord(record.kind, record.key, record.record_id, record.title, data)
    await async_commit(hass, entry, [put(new, record)])
    await hass.async_block_till_done()
