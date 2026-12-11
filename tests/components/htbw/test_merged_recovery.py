"""Merged Place recovery: the Configuration Recovery Foundation (#226, Owner M-1 – M-8).

Native deletion of a Merged Place subentry is simulated with the same Core call the
Integration page's delete command makes (``ConfigEntries.async_remove_subentry``).
Synthetic Areas, entities and users only.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any

import pytest
from homeassistant.components.repairs.websocket_api import RepairsFlowIndexView
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util.file import WriteError
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.repairs import (
    process_repair_fix_flow,
    start_repair_fix_flow,
)
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw import recovery as recovery_module
from custom_components.htbw.const import (
    CONF_FUNCTION_NAMES,
    CONF_VOCABULARY,
    DOMAIN,
    SUBENTRY_TYPE_MERGED_ROOM,
    SUBENTRY_TYPE_ROOM,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.recovery import (
    DATA_RECOVERY,
    ISSUE_UNPROTECTED,
    STORAGE_KEY,
    deleted_issue_id,
    recovery_for,
)

from .conftest import household_entry, room_subentry_data

KITCHEN_SPEAKER = "media_player.kitchen_speaker"
DINING_SPEAKER = "media_player.dining_speaker"
HALL_THERMOSTAT = "climate.hall_thermostat"
KITCHEN_LIGHT = "light.kitchen_ceiling"
DINING_LIGHT = "light.dining_pendant"
SYNTHETIC_SECRET = "synthetic-app-secret-never-copied"


def _entity(hass: HomeAssistant, entity_id: str, area_id: str | None) -> None:
    domain, object_id = entity_id.split(".")
    er.async_get(hass).async_get_or_create(
        domain, "synthetic", object_id, suggested_object_id=object_id
    )
    er.async_get(hass).async_update_entity(entity_id, area_id=area_id)
    hass.states.async_set(entity_id, "on", {"friendly_name": object_id.replace("_", " ")})


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _merged(entry: MockConfigEntry) -> dict[str, Any]:
    return {
        s.unique_id: s
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_TYPE_MERGED_ROOM
    }


def _rooms(entry: MockConfigEntry) -> dict[str, dict[str, Any]]:
    return {
        s.unique_id: dict(s.data)
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_TYPE_ROOM
    }


def _areas(hass: HomeAssistant) -> list[tuple[str, str, str | None]]:
    return [(a.id, a.name, a.floor_id) for a in ar.async_get(hass).async_list_areas()]


def _stored(hass_storage: dict[str, Any], entry: MockConfigEntry) -> dict[str, Any]:
    section: dict[str, Any] = hass_storage[STORAGE_KEY]["data"]["entries"][entry.entry_id]
    return section


def _kinds(section: dict[str, Any]) -> list[str]:
    return [e["kind"] for e in section["events"]]


@pytest.fixture
async def home(hass: HomeAssistant, hass_storage: dict[str, Any]) -> dict[str, Any]:
    """Ground Floor: Kitchen (a Room), Dining, Hall. Upper Floor: Bedroom."""
    assert await async_setup_component(hass, "repairs", {})
    floors = fr.async_get(hass)
    ground = floors.async_create("Ground Floor", level=0)
    upper = floors.async_create("Upper Floor", level=1)
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen", floor_id=ground.floor_id)
    dining = areas.async_create("Dining", floor_id=ground.floor_id)
    hall = areas.async_create("Hall", floor_id=ground.floor_id)
    bedroom = areas.async_create("Bedroom", floor_id=upper.floor_id)
    for entity_id, area in (
        (KITCHEN_SPEAKER, kitchen),
        (DINING_SPEAKER, dining),
        (HALL_THERMOSTAT, hall),
        (KITCHEN_LIGHT, kitchen),
        (DINING_LIGHT, dining),
    ):
        _entity(hass, entity_id, area.id)
    entry = household_entry(
        rooms=[room_subentry_data(kitchen.id, "Kitchen", [])],
        data={"voice_evidence_secret": SYNTHETIC_SECRET},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {
        "entry": entry,
        "ground": ground,
        "kitchen": kitchen,
        "dining": dining,
        "hall": hall,
        "bedroom": bedroom,
        "storage": hass_storage,
    }


async def _commissioned(hass: HomeAssistant, home: dict[str, Any], client: Any) -> str:
    """Create the Great Room and commission it; the Hall thermostat lives in the overlay."""
    created = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["dining"].id],
            "name": "Great Room",
        },
    )
    assert created["success"], created
    assert created["result"]["recovery_protected"] is True
    merged_id: str = created["result"]["merged_id"]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {"spoken_response_output": [KITCHEN_SPEAKER, DINING_SPEAKER]},
            "function_names": {"spoken_response_output": "Speakers"},
            "vocabulary": [
                {
                    "name": "Lights",
                    "capability": "lighting",
                    "entity_ids": [KITCHEN_LIGHT, DINING_LIGHT],
                },
                {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]},
                {
                    "name": "Music",
                    "capability": "media",
                    "entity_ids": [KITCHEN_SPEAKER, DINING_SPEAKER],
                },
            ],
        },
    )
    assert saved["success"], saved
    assert saved["result"]["recovery_protected"] is True
    await hass.async_block_till_done()
    return merged_id


async def _delete_natively(hass: HomeAssistant, entry: MockConfigEntry, merged_id: str) -> None:
    """What the Integration page's delete does: Core removes the subentry, no veto."""
    hass.config_entries.async_remove_subentry(entry, _merged(entry)[merged_id].subentry_id)
    await hass.async_block_till_done()


async def _restart(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A fresh process: nothing in memory, non-persistent issues gone, storage kept."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.data.pop(DATA_RECOVERY, None)
    registry = ir.async_get(hass)
    for domain, issue_id in list(registry.issues):
        if domain == DOMAIN and not registry.issues[(domain, issue_id)].is_persistent:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _issue(hass: HomeAssistant, merged_id: str) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, deleted_issue_id(merged_id))


# --- Evidence --------------------------------------------------------------------------------


async def test_snapshot_created_with_the_merged_place(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """1. Creating a Merged Place records it before any deletion can happen."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    created = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["dining"].id],
            "name": "Great Room",
        },
    )
    assert created["result"]["recovery_protected"] is True
    merged_id = created["result"]["merged_id"]
    section = _stored(home["storage"], entry)
    record = section["records"][merged_id]
    live = _merged(entry)[merged_id]
    assert record["state"] == "tracking"
    assert record["snapshot"] == {
        "subentry_type": SUBENTRY_TYPE_MERGED_ROOM,
        "unique_id": merged_id,
        "title": "Great Room",
        "data": dict(live.data),
    }
    assert record["fingerprint"].startswith("sha256:")
    assert record["last_subentry_id"] == live.subentry_id
    assert record["missing_since"] is None and record["recorded_at"]
    assert _kinds(section) == ["snapshot_created"]
    assert home["storage"][STORAGE_KEY]["version"] == 1


async def test_snapshot_updated_after_governed_changes(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """2. Each committed change is recorded straight away, not only at the next setup."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    record = _stored(home["storage"], entry)["records"][merged_id]
    assert record["snapshot"]["data"][CONF_VOCABULARY] == [
        {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]}
    ]
    assert record["snapshot"]["data"][CONF_FUNCTION_NAMES] == {"spoken_response_output": "Speakers"}
    renamed = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "name": "Family Room",
            "selections": {"spoken_response_output": [KITCHEN_SPEAKER, DINING_SPEAKER]},
        },
    )
    assert renamed["result"]["recovery_protected"] is True
    section = _stored(home["storage"], entry)
    assert section["records"][merged_id]["snapshot"]["title"] == "Family Room"
    assert _kinds(section).count("snapshot_updated") == 2


async def test_snapshot_survives_restart_and_reload(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """3, 4. Reload and restart keep the evidence and raise nothing."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    before = json.dumps(_stored(home["storage"], entry)["records"], sort_keys=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert json.dumps(_stored(home["storage"], entry)["records"], sort_keys=True) == before
    await _restart(hass, entry)
    assert json.dumps(_stored(home["storage"], entry)["records"], sort_keys=True) == before
    assert recovery_for(hass, entry.entry_id).protected
    assert _issue(hass, merged_id) is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_UNPROTECTED) is None


# --- Detection and Repairs -----------------------------------------------------------------


async def test_native_deletion_is_detected_and_raises_an_integration_issue(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """5, 6, 7, 20. Detected after deletion; one fixable issue on the Integration."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    rooms_before, areas_before = _rooms(entry), _areas(hass)
    await _delete_natively(hass, entry, merged_id)

    section = _stored(home["storage"], entry)
    record = section["records"][merged_id]
    assert record["state"] == "missing" and record["missing_since"]
    assert _kinds(section)[-2:] == ["missing_detected", "repairs_issue_created"]
    issue = _issue(hass, merged_id)
    assert issue is not None and issue.is_fixable and not issue.is_persistent
    assert issue.config_entry_id == entry.entry_id
    assert issue.translation_key == "merged_place_deleted"
    assert issue.data == {"entry_id": entry.entry_id, "merged_id": merged_id}
    assert issue.translation_placeholders == {
        "name": "Great Room",
        "areas": "Kitchen, Dining",
        "vocabulary": "1",
        "resources": "1",
        "interaction": "0",
        "names": "1",
    }
    # Only the Merged Place went: member Rooms and native Areas are unchanged.
    assert _rooms(entry) == rooms_before
    assert _areas(hass) == areas_before


async def test_deletion_while_disabled_is_detected_after_enabling(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """18. No BehavesWell code runs during the delete; the next setup detects it."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    await _delete_natively(hass, entry, merged_id)
    assert _stored(home["storage"], entry)["records"][merged_id]["state"] == "tracking"
    hass.data.pop(DATA_RECOVERY, None)  # and a restart while disabled
    await hass.config_entries.async_set_disabled_by(entry.entry_id, None)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert _stored(home["storage"], entry)["records"][merged_id]["state"] == "missing"
    assert _issue(hass, merged_id) is not None


async def test_evidence_and_issue_survive_restart_and_ignoring(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """11, 12. Restart re-raises the issue; ignoring it is never removal."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _delete_natively(hass, entry, merged_id)
    ir.async_ignore_issue(hass, DOMAIN, deleted_issue_id(merged_id), True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _stored(home["storage"], entry)["records"][merged_id]["state"] == "missing"
    await _restart(hass, entry)
    assert _stored(home["storage"], entry)["records"][merged_id]["state"] == "missing"
    assert _issue(hass, merged_id) is not None


async def test_governed_unmerge_raises_no_recovery_issue(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """17, 22. Unmerge is not a deletion: no record left, no issue, distribution unchanged."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    plan = (
        await _call(client, {"type": "htbw/merged_places/unmerge_plan", "merged_id": merged_id})
    )["result"]
    done = await _call(
        client,
        {
            "type": "htbw/merged_places/unmerge",
            "merged_id": merged_id,
            "destinations": {item["key"]: "all" for item in plan["items"]},
        },
    )
    assert done["success"], done
    await hass.async_block_till_done()
    section = _stored(home["storage"], entry)
    assert merged_id not in section["records"]
    assert _kinds(section)[-1] == "snapshot_released"
    assert _issue(hass, merged_id) is None
    rooms = _rooms(entry)
    assert {"name": "HVAC", "capability": "climate", "entity_ids": [HALL_THERMOSTAT]} in rooms[
        home["dining"].id
    ][CONF_VOCABULARY]
    await _restart(hass, entry)
    assert _issue(hass, merged_id) is None


async def test_a_refused_unmerge_keeps_the_evidence(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """A failed governed Unmerge changes nothing, including the recovery record."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    before = _stored(home["storage"], entry)["records"][merged_id]
    refused = await _call(client, {"type": "htbw/merged_places/unmerge", "merged_id": merged_id})
    assert refused["error"]["code"] == "destination_required"
    assert recovery_for(hass, entry.entry_id).store.records[merged_id] == before
    await _delete_natively(hass, entry, merged_id)
    assert _issue(hass, merged_id) is not None


# --- Restore -------------------------------------------------------------------------------


async def test_restore_requires_an_administrator_and_an_explicit_confirmation(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_read_only_access_token: str,
) -> None:
    """8. A household user cannot open the fix flow; opening it restores nothing."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _delete_natively(hass, entry, merged_id)
    issue_id = deleted_issue_id(merged_id)

    user = await hass_client(hass_read_only_access_token)
    refused = await user.post(
        RepairsFlowIndexView.url, json={"handler": DOMAIN, "issue_id": issue_id}
    )
    assert refused.status == HTTPStatus.UNAUTHORIZED

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, issue_id)
    assert flow["type"] == "menu" and flow["menu_options"] == ["restore", "remove"]
    assert flow["description_placeholders"]["areas"] == "Kitchen, Dining"
    form = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert form["type"] == "form" and form["step_id"] == "restore"
    await hass.async_block_till_done()
    assert merged_id not in _merged(entry)  # nothing yet: the household has not confirmed
    assert _issue(hass, merged_id) is not None


async def test_restore_recreates_the_place_with_its_identity_and_configuration(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """11, 12, 13, 15, 20. Same identity and data, verified, once; Areas untouched."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    original = _merged(entry)[merged_id]
    original_data, original_id = dict(original.data), original.subentry_id
    place_before = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))[
        "result"
    ]
    areas_before = _areas(hass)
    await _delete_natively(hass, entry, merged_id)

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    done = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()

    restored = _merged(entry)
    assert list(restored) == [merged_id]
    live = restored[merged_id]
    assert live.title == "Great Room" and dict(live.data) == original_data
    assert live.subentry_id != original_id  # Core's new subentry ID; identity is the unique_id
    assert _issue(hass, merged_id) is None
    section = _stored(home["storage"], entry)
    record = section["records"][merged_id]
    assert record["state"] == "tracking" and record["last_subentry_id"] == live.subentry_id
    assert _kinds(section)[-2:] == ["restore_requested", "restore_succeeded"]
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    assert place["vocabulary"] == place_before["vocabulary"]
    targets = [t["id"] for g in place["vocabulary"] for t in g["targets"]]
    assert len(targets) == len(set(targets))  # no duplicate assignment
    assert _areas(hass) == areas_before

    # A second restore adds nothing.
    recovery = recovery_for(hass, entry.entry_id)
    assert recovery.restore(entry, merged_id) == "restore_already_active"
    assert list(_merged(entry)) == [merged_id]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("delete_area", "restore_areas_missing"),
        ("move_floor", "restore_floor"),
        ("merge_elsewhere", "restore_already_merged"),
        ("take_name", "restore_name_taken"),
    ],
)
async def test_restore_is_refused_when_the_household_relationships_changed(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    change: str,
    reason: str,
) -> None:
    """9, 10, 14. Nothing is substituted; the evidence, issue and reason are kept."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    await _delete_natively(hass, entry, merged_id)
    areas = ar.async_get(hass)
    if change == "delete_area":
        areas.async_delete(home["dining"].id)
    elif change == "move_floor":
        upper = fr.async_get(hass).async_get_floor_by_name("Upper Floor")
        areas.async_update(home["dining"].id, floor_id=upper.floor_id)
    else:
        members, name = [home["kitchen"].id, home["hall"].id], "Open Plan"
        if change == "take_name":
            pantry = areas.async_create("Pantry", floor_id=home["ground"].floor_id)
            members, name = [home["hall"].id, pantry.id], "Great Room"
        made = await _call(
            client, {"type": "htbw/merged_places/create", "area_ids": members, "name": name}
        )
        assert made["success"], made
    await hass.async_block_till_done()
    before = dict(_merged(entry))

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    result = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert result["type"] == "abort" and result["reason"] == reason
    await hass.async_block_till_done()
    assert dict(_merged(entry)) == before
    section = _stored(home["storage"], entry)
    assert section["records"][merged_id]["state"] == "missing"
    assert _kinds(section)[-1] == "restore_rejected"
    assert _issue(hass, merged_id) is not None


async def test_a_failed_restore_keeps_the_evidence_and_claims_nothing(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """14. A Core refusal adds nothing; a mismatch is taken out again."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _delete_natively(hass, entry, merged_id)
    admin = await hass_client()

    real_add = hass.config_entries.async_add_subentry

    def refuse(*_: Any) -> bool:
        raise ValueError("synthetic refusal")

    monkeypatch.setattr(hass.config_entries, "async_add_subentry", refuse)
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    failed = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert failed["type"] == "abort" and failed["reason"] == "restore_failed"
    assert merged_id not in _merged(entry)

    monkeypatch.setattr(hass.config_entries, "async_add_subentry", real_add)
    real_snapshot = recovery_module.snapshot
    monkeypatch.setattr(
        recovery_module, "snapshot", lambda s: {**real_snapshot(s), "title": "Something Else"}
    )
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    mismatched = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert mismatched["type"] == "abort" and mismatched["reason"] == "verification_failed"
    await hass.async_block_till_done()
    assert merged_id not in _merged(entry)  # never kept as a partial or different result
    section = _stored(home["storage"], entry)
    assert section["records"][merged_id]["state"] == "missing"
    assert [e.get("detail") for e in section["events"] if e["kind"] == "recovery_failed"] == [
        "add_failed",
        "verification_failed",
    ]
    assert _issue(hass, merged_id) is not None


# --- Remove permanently --------------------------------------------------------------------


async def test_remove_permanently_needs_confirmation_and_touches_nothing_else(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """16, 20. Only the chosen evidence is deleted, after an explicit confirmation."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    await _delete_natively(hass, entry, merged_id)
    other = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["hall"].id],
            "name": "Open Plan",
        },
    )
    other_id = other["result"]["merged_id"]
    await hass.async_block_till_done()
    rooms_before, areas_before = _rooms(entry), _areas(hass)

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    form = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "remove"})
    assert form["type"] == "form" and form["step_id"] == "remove"
    unconfirmed = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": False})
    assert unconfirmed["errors"] == {"confirm": "confirm_required"}
    assert merged_id in recovery_for(hass, entry.entry_id).store.records
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()

    section = _stored(home["storage"], entry)
    assert merged_id not in section["records"]
    assert section["records"][other_id]["state"] == "tracking"
    assert _kinds(section)[-2:] == ["removal_requested", "removal_confirmed"]
    assert _issue(hass, merged_id) is None
    assert list(_merged(entry)) == [other_id]
    assert _rooms(entry) == rooms_before and _areas(hass) == areas_before


# --- Stale, corrupt and failed evidence ----------------------------------------------------


async def test_stale_and_invalid_records_are_handled_safely(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """19. The live subentry wins over a stale record; an invalid one is never restored."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    records = home["storage"][STORAGE_KEY]["data"]["entries"][entry.entry_id]["records"]
    records[merged_id]["snapshot"]["title"] = "Stale Name"
    records["merged~0000"] = {"state": "tracking", "snapshot": "not a snapshot"}
    await _restart(hass, entry)

    records = _stored(home["storage"], entry)["records"]
    assert records[merged_id]["snapshot"]["title"] == "Great Room"
    assert records["merged~0000"]["state"] == "missing"
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id("merged~0000"))
    assert flow["description_placeholders"]["name"] == "Merged Place"
    refused = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert refused["reason"] == "restore_record_invalid"
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id("merged~0000"))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "remove"})
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry"
    assert "merged~0000" not in _stored(home["storage"], entry)["records"]


async def test_an_unreadable_store_is_never_overwritten_and_protection_is_reported(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """19. A store of an unexpected shape stays untouched; changes say unprotected."""
    entry = home["entry"]
    unexpected = {"entries": ["not", "ours"]}
    home["storage"][STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": STORAGE_KEY,
        "data": unexpected,
    }
    await _restart(hass, entry)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_UNPROTECTED) is not None
    created = await _call(
        await hass_ws_client(hass),
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["dining"].id],
            "name": "Great Room",
        },
    )
    assert created["success"] and created["result"]["recovery_protected"] is False
    await hass.async_block_till_done()
    assert home["storage"][STORAGE_KEY]["data"] == unexpected


async def test_a_failed_write_is_detected_and_reported(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Core's Store logs a failed write without raising; the read-back catches it."""
    client = await hass_ws_client(hass)

    async def fail(self: Store[Any], data: dict[str, Any]) -> None:
        raise WriteError("synthetic disk failure")

    monkeypatch.setattr(Store, "_async_write_data", fail)
    created = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["dining"].id],
            "name": "Great Room",
        },
    )
    assert created["success"] and created["result"]["recovery_protected"] is False
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_UNPROTECTED) is not None
    monkeypatch.undo()
    assert await hass.config_entries.async_reload(home["entry"].entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_UNPROTECTED) is None


# --- Privacy, diagnostics and removal -------------------------------------------------------


async def test_no_credentials_are_copied_and_diagnostics_are_minimal(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """21. Only the Merged Place subentry is copied; diagnostics carry counts only."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    stored = json.dumps(home["storage"][STORAGE_KEY])
    assert SYNTHETIC_SECRET not in stored
    for word in ("secret", "token", "password", "credential"):
        assert word not in stored.lower()
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    summary = diagnostics["merged_place_recovery"]
    assert summary["loaded"] and summary["protected"]
    assert (summary["tracking"], summary["missing"]) == (1, 0)
    assert merged_id not in json.dumps(summary) and "Great Room" not in json.dumps(summary)


async def test_deleting_the_integration_deletes_its_recovery_evidence(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """M-6. A deliberate Integration removal leaves no household configuration behind."""
    entry = home["entry"]
    await _commissioned(hass, home, await hass_ws_client(hass))
    assert STORAGE_KEY in home["storage"]
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert STORAGE_KEY not in home["storage"]
    assert DATA_RECOVERY not in hass.data or entry.entry_id not in hass.data[DATA_RECOVERY]


@pytest.mark.parametrize(
    "data",
    [
        {"entries": ["not", "ours"]},
        {"entries": {"an-earlier-household-entry": {"records": {"merged~old": {}}, "events": []}}},
    ],
    ids=["unreadable", "an earlier entry's section"],
)
async def test_integration_removal_leaves_no_recovery_evidence_of_any_kind(
    hass: HomeAssistant, home: dict[str, Any], data: dict[str, Any]
) -> None:
    """M-6 Option A (Owner, 2026-12-11). Only one household entry can exist, so every
    record in the store belongs to the Integration being removed. That includes one
    the store cannot read and one left by an earlier household entry."""
    entry = home["entry"]
    home["storage"][STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": STORAGE_KEY,
        "data": data,
    }
    await _restart(hass, entry)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert STORAGE_KEY not in home["storage"]
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_UNPROTECTED) is None


async def test_fix_flow_refuses_unknown_issues_and_unloaded_entries(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """The flow acts only on a loaded household entry's missing record."""
    from custom_components.htbw.repairs import async_create_fix_flow

    with pytest.raises(ValueError):
        await async_create_fix_flow(hass, "missing_reference_x", None)
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _delete_natively(hass, entry, merged_id)
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    assert await hass.config_entries.async_unload(entry.entry_id)
    result = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert result["type"] == "abort" and result["reason"] == "not_loaded"
