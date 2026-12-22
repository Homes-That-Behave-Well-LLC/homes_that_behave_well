"""Place recovery: the Configuration Recovery Foundation, adapted (WP-13; P-09, #232).

foundation-contract.md, *Recovery adaptation*: every Place and Merged Place in
``htbw.household`` is tracked; a record that leaves the household configuration without a
governed change is **missing** (Restore or Remove permanently); a Place's native Area, or a
Merged Place's member Area, that is deleted opens an **Area case** (Reattach to an Area the
household chooses, or Remove permanently; DL-184: Areas are never recreated or matched by
name); a lost ``htbw.household`` is restored **whole** from the evidence or not at all (C2).

A record "lost without a governed change" is produced the only way it can be now: the
``htbw.household`` file on disk no longer holds it (an external edit or an older copy put
back), then Home Assistant restarts. Synthetic Areas, entities and users only.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any

import pytest
from homeassistant.components.repairs.websocket_api import RepairsFlowIndexView
from homeassistant.config_entries import ConfigEntryState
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

from custom_components.htbw.const import (
    CONF_AREA_IDS,
    CONF_ASSIGNMENTS,
    CONF_FUNCTION_NAMES,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_ROOM_ID,
    CONF_VOCABULARY,
    DOMAIN,
    RECORD_MERGED,
    STORE_HOUSEHOLD,
    StoreCondition,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.environment import CONF_ENVIRONMENT_AUTHORITY
from custom_components.htbw.recovery import (
    DATA_RECOVERY,
    ISSUE_UNPROTECTED,
    STORAGE_KEY,
    area_issue_id,
    deleted_issue_id,
    recovery_for,
)
from custom_components.htbw.storage import stored_settings
from custom_components.htbw.stores import GovernedStore, issue_id

from .conftest import household_entry, room_record, stored_household, update_place_data

KITCHEN_SPEAKER = "media_player.kitchen_speaker"
DINING_SPEAKER = "media_player.dining_speaker"
HALL_THERMOSTAT = "climate.hall_thermostat"
KITCHEN_LIGHT = "light.kitchen_ceiling"
DINING_LIGHT = "light.dining_pendant"
SYNTHETIC_SECRET = "synthetic-app-secret-never-copied"
KITCHEN_PLACE = "place~kitchen"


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
    return {r.key: r for r in entry.runtime_data.records if r.is_merged}


def _rooms(entry: MockConfigEntry) -> dict[str, dict[str, Any]]:
    return {r.key: dict(r.data) for r in entry.runtime_data.records if not r.is_merged}


def _areas(hass: HomeAssistant) -> list[tuple[str, str, str | None]]:
    return [(a.id, a.name, a.floor_id) for a in ar.async_get(hass).async_list_areas()]


def _stored(hass_storage: dict[str, Any], entry: MockConfigEntry) -> dict[str, Any]:
    section: dict[str, Any] = hass_storage[STORAGE_KEY]["data"]["entries"][entry.entry_id]
    return section


def _kinds(section: dict[str, Any]) -> list[str]:
    return [e["kind"] for e in section["events"]]


@pytest.fixture
async def home(hass: HomeAssistant, hass_storage: dict[str, Any]) -> dict[str, Any]:
    """Ground Floor: Kitchen (a Place), Dining, Hall. Upper Floor: Bedroom."""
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
        rooms=[room_record(kitchen.id, "Kitchen", [], place_id=KITCHEN_PLACE)],
        data={"voice_evidence_secret": SYNTHETIC_SECRET},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {
        "entry": entry,
        "ground": ground,
        "upper": upper,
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


async def _restart(hass: HomeAssistant, entry: MockConfigEntry, *, loads: bool = True) -> None:
    """A fresh process: nothing in memory, non-persistent issues gone, storage kept."""
    if entry.state is ConfigEntryState.LOADED:
        assert await hass.config_entries.async_unload(entry.entry_id)
    hass.data.pop(DATA_RECOVERY, None)
    registry = ir.async_get(hass)
    for domain, issue in list(registry.issues):
        if domain == DOMAIN and not registry.issues[(domain, issue)].is_persistent:
            ir.async_delete_issue(hass, DOMAIN, issue)
    assert await hass.config_entries.async_setup(entry.entry_id) is loads
    await hass.async_block_till_done()


async def _lose(hass: HomeAssistant, home: dict[str, Any], record_id: str) -> None:
    """The record leaves htbw.household on disk without a governed change; then restart."""
    content = stored_household(home["storage"])
    if record_id.startswith("merged~"):
        del content["merged"][record_id]
    else:
        (key,) = [k for k, v in content["places"].items() if v["id"] == record_id]
        del content["places"][key]
    await _restart(hass, home["entry"])


def _issue(hass: HomeAssistant, record_id: str) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, deleted_issue_id(record_id))


def _area_issue(hass: HomeAssistant, record_id: str) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, area_issue_id(record_id))


# --- Evidence --------------------------------------------------------------------------------


async def test_snapshot_created_with_the_merged_place(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """M-2: every Place and Merged Place is recorded in the same step as its commit."""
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
        "kind": RECORD_MERGED,
        "key": merged_id,
        "title": "Great Room",
        "data": dict(live.data),
    }
    assert record["fingerprint"].startswith("sha256:")
    assert record["generation"] == entry.runtime_data.stores.household.generation
    assert record["missing_since"] is None and record["recorded_at"]
    assert section["records"][KITCHEN_PLACE]["snapshot"]["key"] == home["kitchen"].id
    created_for = [e["subject"] for e in section["events"] if e["kind"] == "snapshot_created"]
    assert created_for.count("household_settings") == 1
    assert len([s for s in created_for if s != "household_settings"]) == 2
    # The Household Settings have evidence of their own (DL-203, BW-REQ-2051).
    assert section["settings"]["snapshot"] == {CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete"}
    saved = home["storage"][STORAGE_KEY]
    assert (saved["version"], saved["minor_version"]) == (1, 2)


async def test_snapshot_updated_after_governed_changes(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """Each committed change is recorded straight away, not only at the next setup."""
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
    assert section["records"][merged_id]["generation"] == (
        entry.runtime_data.stores.household.generation
    )


async def test_snapshot_survives_restart_and_reload(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """Reload and restart keep the evidence and raise nothing."""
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


# --- A record lost without a governed change ---------------------------------------------


async def test_a_lost_record_is_detected_and_raises_an_integration_issue(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """M-3: detected at setup; one fixable issue on the Integration; nothing else changes."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    rooms_before, areas_before = _rooms(entry), _areas(hass)
    await _lose(hass, home, merged_id)

    section = _stored(home["storage"], entry)
    record = section["records"][merged_id]
    assert record["state"] == "missing" and record["missing_since"]
    assert _kinds(section)[-2:] == ["missing_detected", "repairs_issue_created"]
    issue = _issue(hass, merged_id)
    assert issue is not None and issue.is_fixable and not issue.is_persistent
    assert issue.config_entry_id == entry.entry_id
    assert issue.translation_key == "merged_place_deleted"
    assert issue.data == {"entry_id": entry.entry_id, "record_id": merged_id}
    assert issue.translation_placeholders == {
        "name": "Great Room",
        "areas": "Kitchen, Dining",
        "missing": "none",
        "vocabulary": "1",
        "resources": "1",
        "interaction": "0",
        "names": "1",
    }
    # Only the Merged Place went: member Places and native Areas are unchanged.
    assert _rooms(entry) == rooms_before
    assert _areas(hass) == areas_before


async def test_a_lost_place_is_detected_and_restored_with_its_identity(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """A Place is protected like a Merged Place: same identity and data, once."""
    entry = home["entry"]
    before = dict(_rooms(entry)[home["kitchen"].id])
    await _lose(hass, home, KITCHEN_PLACE)
    assert home["kitchen"].id not in _rooms(entry)
    issue = _issue(hass, KITCHEN_PLACE)
    assert issue is not None and issue.translation_key == "place_deleted"
    assert issue.translation_placeholders["areas"] == "Kitchen"

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(KITCHEN_PLACE))
    assert flow["menu_options"] == ["restore", "remove"]
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    done = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()
    (record,) = [r for r in entry.runtime_data.records if not r.is_merged]
    assert (record.record_id, record.key, dict(record.data)) == (
        KITCHEN_PLACE,
        home["kitchen"].id,
        before,
    )
    assert _issue(hass, KITCHEN_PLACE) is None
    place = await _call(
        await hass_ws_client(hass), {"type": "htbw/places/get", "area_id": home["kitchen"].id}
    )
    assert place["result"]["room"] is not None


async def test_evidence_and_issue_survive_restart_and_ignoring(
    hass: HomeAssistant, home: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """Restart re-raises the issue; ignoring it is never removal."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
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
    """CR-3: Unmerge is not a loss: evidence released, no issue, distribution unchanged."""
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
    assert "snapshot_released" in _kinds(section)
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
    await _lose(hass, home, merged_id)
    assert _issue(hass, merged_id) is not None


# --- Restore -------------------------------------------------------------------------------


async def test_restore_requires_an_administrator_and_an_explicit_confirmation(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_read_only_access_token: str,
) -> None:
    """A household user cannot open the fix flow; opening it restores nothing."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
    issue = deleted_issue_id(merged_id)

    user = await hass_client(hass_read_only_access_token)
    refused = await user.post(RepairsFlowIndexView.url, json={"handler": DOMAIN, "issue_id": issue})
    assert refused.status == HTTPStatus.UNAUTHORIZED

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, issue)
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
    """Same identity and data, verified, once; Areas untouched."""
    entry = home["entry"]
    client = await hass_ws_client(hass)
    merged_id = await _commissioned(hass, home, client)
    original_data = dict(_merged(entry)[merged_id].data)
    place_before = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))[
        "result"
    ]
    areas_before = _areas(hass)
    await _lose(hass, home, merged_id)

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
    assert merged_id in stored_household(home["storage"])["merged"]
    assert _issue(hass, merged_id) is None
    section = _stored(home["storage"], entry)
    assert section["records"][merged_id]["state"] == "tracking"
    assert _kinds(section)[-1] == "restore_succeeded"
    assert "restore_requested" in _kinds(section)
    client = await hass_ws_client(hass)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": merged_id}))["result"]
    assert place["vocabulary"] == place_before["vocabulary"]
    targets = [t["id"] for g in place["vocabulary"] for t in g["targets"]]
    assert len(targets) == len(set(targets))  # no duplicate assignment
    assert _areas(hass) == areas_before

    # A second restore adds nothing.
    recovery = recovery_for(hass, entry.entry_id)
    assert recovery.restore_problem(entry, merged_id) == "already_active"
    assert list(_merged(entry)) == [merged_id]


def _sensor(hass: HomeAssistant, entity_id: str, area_id: str, device_class: str) -> None:
    object_id = entity_id.split(".", 1)[1]
    registry = er.async_get(hass)
    registry.async_get_or_create("sensor", "synthetic", object_id, suggested_object_id=object_id)
    registry.async_update_entity(entity_id, area_id=area_id)
    unit = "°C" if device_class == "temperature" else "lx"
    hass.states.async_set(
        entity_id,
        "21" if device_class == "temperature" else "150",
        {"device_class": device_class, "unit_of_measurement": unit, "friendly_name": object_id},
    )


def _authorities(entry: MockConfigEntry) -> dict[str, dict[str, str]]:
    """Every recorded Environmental Primary Authority, by record id."""
    return {
        r.record_id: dict(r.data[CONF_ENVIRONMENT_AUTHORITY])
        for r in entry.runtime_data.records
        if CONF_ENVIRONMENT_AUTHORITY in r.data
    }


async def _restore(hass: HomeAssistant, admin: Any, record_id: str) -> None:
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(record_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    done = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()


async def test_recorded_environment_authority_is_restored_with_the_merged_place(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """P-09 Restore brings back the Merged Place's recorded Environmental Primary Authority
    in its own record: the chosen source, not another eligible one, and once.

    Verifies BW-REQ-2271.
    """
    entry = home["entry"]
    kitchen_t, dining_t = "sensor.kitchen_temperature", "sensor.dining_temperature"
    _sensor(hass, kitchen_t, home["kitchen"].id, "temperature")
    _sensor(hass, dining_t, home["dining"].id, "temperature")
    client = await hass_ws_client(hass)
    created = await _call(
        client,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [home["kitchen"].id, home["dining"].id],
            "name": "Great Room",
        },
    )
    assert created["success"], created
    merged_id: str = created["result"]["merged_id"]
    saved = await _call(
        client,
        {
            "type": "htbw/merged_places/update",
            "merged_id": merged_id,
            "selections": {},
            "vocabulary": [
                {
                    "name": "Temperatures",
                    "capability": "temperature",
                    "entity_ids": [kitchen_t, dining_t],
                }
            ],
        },
    )
    assert saved["success"], saved
    chosen = await _call(
        client,
        {
            "type": "htbw/places/environment/update",
            "place_id": merged_id,
            "authority": {"temperature": dining_t},
        },
    )
    assert chosen["success"] and chosen["result"]["recovery_protected"] is True, chosen
    await hass.async_block_till_done()
    assert _authorities(entry) == {merged_id: {"temperature": dining_t}}

    await _lose(hass, home, merged_id)
    assert _authorities(entry) == {}
    await _restore(hass, await hass_client(), merged_id)

    # The same record, the same source; no other record carries it.
    assert _authorities(entry) == {merged_id: {"temperature": dining_t}}
    stored = stored_household(home["storage"])
    assert stored["merged"][merged_id]["data"][CONF_ENVIRONMENT_AUTHORITY] == {
        "temperature": dining_t
    }
    assert all(CONF_ENVIRONMENT_AUTHORITY not in p["data"] for p in stored["places"].values())
    assert ar.async_get(hass).async_get_area(home["dining"].id).temperature_entity_id is None
    environment = (
        await _call(await hass_ws_client(hass), {"type": "htbw/places/get", "area_id": merged_id})
    )["result"]["environment"]
    temperature = environment["purposes"]["temperature"]
    assert temperature["selected"]["id"] == dining_t and temperature["count"] == 2


async def test_recorded_environment_authority_is_restored_with_a_place(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """P-09 Restore of a Place brings back its recorded source unchanged and once.

    Verifies BW-REQ-2271.
    """
    entry = home["entry"]
    window, shelf = "sensor.kitchen_window_illuminance", "sensor.kitchen_shelf_illuminance"
    _sensor(hass, window, home["kitchen"].id, "illuminance")
    _sensor(hass, shelf, home["kitchen"].id, "illuminance")
    client = await hass_ws_client(hass)
    saved = await _call(
        client,
        {
            "type": "htbw/rooms/update",
            "area_id": home["kitchen"].id,
            "selections": {},
            "vocabulary": [
                {"name": "Light level", "capability": "illuminance", "entity_ids": [window, shelf]}
            ],
        },
    )
    assert saved["success"], saved
    chosen = await _call(
        client,
        {
            "type": "htbw/places/environment/update",
            "place_id": home["kitchen"].id,
            "authority": {"illuminance": shelf},
        },
    )
    assert chosen["success"] and chosen["result"]["recovery_protected"] is True, chosen
    await hass.async_block_till_done()
    assert _authorities(entry) == {KITCHEN_PLACE: {"illuminance": shelf}}

    await _lose(hass, home, KITCHEN_PLACE)
    assert _authorities(entry) == {}
    await _restore(hass, await hass_client(), KITCHEN_PLACE)

    assert _authorities(entry) == {KITCHEN_PLACE: {"illuminance": shelf}}
    (record,) = [r for r in entry.runtime_data.records if not r.is_merged]
    assert record.key == home["kitchen"].id
    detail = (
        await _call(
            await hass_ws_client(hass), {"type": "htbw/places/get", "area_id": home["kitchen"].id}
        )
    )["result"]["environment"]["others"]["illuminance"]
    assert detail["selected"]["id"] == shelf and detail["recorded"] is True
    assert detail["count"] == 2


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
    """Nothing is substituted; the evidence, issue and reason are kept."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
    client = await hass_ws_client(hass)
    areas = ar.async_get(hass)
    if change == "delete_area":
        areas.async_delete(home["dining"].id)
    elif change == "move_floor":
        areas.async_update(home["dining"].id, floor_id=home["upper"].floor_id)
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
    """CR-2, C9: an unverified household write restores nothing and says so."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
    admin = await hass_client()

    async def unverified(*_: Any, **__: Any) -> bool:
        return False

    monkeypatch.setattr(GovernedStore, "_async_write_verified", unverified)
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    failed = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert failed["type"] == "abort" and failed["reason"] == "restore_failed"
    await hass.async_block_till_done()
    assert merged_id not in _merged(entry)
    assert merged_id not in stored_household(home["storage"])["merged"]
    section = _stored(home["storage"], entry)
    assert section["records"][merged_id]["state"] == "missing"
    assert [e.get("detail") for e in section["events"] if e["kind"] == "recovery_failed"] == [
        "not_saved"
    ]
    assert _issue(hass, merged_id) is not None


# --- Remove permanently --------------------------------------------------------------------


async def test_remove_permanently_needs_confirmation_and_touches_nothing_else(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """M-4: only the chosen evidence is deleted, after an explicit confirmation."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
    client = await hass_ws_client(hass)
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


# --- A deleted native Area (OP-04, DL-184) -------------------------------------------------


async def test_a_deleted_area_opens_a_case_and_reattach_moves_the_place(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """The Place keeps its identity and configuration; only its Area changes, to an Area
    the household chose. A new Area with the old name is never matched."""
    entry = home["entry"]
    kitchen = home["kitchen"].id
    (current,) = [r for r in entry.runtime_data.records if not r.is_merged]
    await update_place_data(
        hass,
        entry,
        current,
        {
            CONF_ROOM_ID: kitchen,
            CONF_ASSIGNMENTS: [
                {
                    "room_id": kitchen,
                    "function": "spoken_response_output",
                    "reference_type": "entity_id",
                    "reference_id": KITCHEN_SPEAKER,
                    "participation_state": "participating",
                    "assigned_at": "2026-12-01T00:00:00+00:00",
                    "updated_at": "2026-12-01T00:00:00+00:00",
                }
            ],
        },
    )
    before = dict(_rooms(entry)[home["kitchen"].id])
    ar.async_get(hass).async_delete(home["kitchen"].id)
    await hass.async_block_till_done()

    issue = _area_issue(hass, KITCHEN_PLACE)
    assert issue is not None and issue.is_fixable
    assert issue.translation_key == "place_area_missing"
    assert issue.data == {"entry_id": entry.entry_id, "record_id": KITCHEN_PLACE}
    assert _kinds(_stored(home["storage"], entry))[-2:] == [
        "area_missing_detected",
        "repairs_issue_created",
    ]
    # Another Area is never adopted: the household chooses (DL-184).
    ar.async_get(hass).async_create("Scullery", floor_id=home["ground"].floor_id)
    await hass.async_block_till_done()
    assert _area_issue(hass, KITCHEN_PLACE) is not None
    assert home["kitchen"].id not in [a[0] for a in _areas(hass)]

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, area_issue_id(KITCHEN_PLACE))
    assert flow["type"] == "menu" and flow["menu_options"] == ["reattach", "remove"]
    form = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "reattach"})
    assert form["step_id"] == "reattach"
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"area_id": home["hall"].id})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()

    (record,) = [r for r in entry.runtime_data.records if not r.is_merged]
    assert (record.record_id, record.key) == (KITCHEN_PLACE, home["hall"].id)
    assert record.data[CONF_ROOM_ID] == home["hall"].id
    assert [a["reference_id"] for a in record.data["assignments"]] == [
        a["reference_id"] for a in before["assignments"]
    ]
    assert {a["room_id"] for a in record.data["assignments"]} == {home["hall"].id}
    assert _area_issue(hass, KITCHEN_PLACE) is None
    section = _stored(home["storage"], entry)
    assert section["records"][KITCHEN_PLACE]["snapshot"]["key"] == home["hall"].id
    assert section["records"][KITCHEN_PLACE]["area_missing_since"] is None
    assert "reattach_succeeded" in _kinds(section)


async def test_reattach_refuses_an_area_that_already_has_a_place(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    entry = home["entry"]
    ws = await hass_ws_client(hass)
    hall = await _call(ws, {"type": "htbw/rooms/create", "area_id": home["hall"].id})
    assert hall["success"], hall
    ar.async_get(hass).async_delete(home["kitchen"].id)
    await hass.async_block_till_done()
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, area_issue_id(KITCHEN_PLACE))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "reattach"})
    refused = await process_repair_fix_flow(admin, flow["flow_id"], {"area_id": home["hall"].id})
    assert refused["errors"] == {"area_id": "already_configured"}
    # The refusal names the Area that was chosen and the Place (WP-13 IC-2, #232).
    assert refused["description_placeholders"]["chosen"] == "Hall"
    assert refused["description_placeholders"]["name"] == "Kitchen"
    assert {r.key for r in entry.runtime_data.records} == {home["kitchen"].id, home["hall"].id}
    assert _area_issue(hass, KITCHEN_PLACE) is not None


async def test_remove_permanently_after_an_area_was_deleted_releases_the_evidence(
    hass: HomeAssistant, home: dict[str, Any], hass_client: ClientSessionGenerator
) -> None:
    """The record goes with a governed removal: no 'missing' case follows."""
    entry = home["entry"]
    ar.async_get(hass).async_delete(home["kitchen"].id)
    await hass.async_block_till_done()
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, area_issue_id(KITCHEN_PLACE))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "remove"})
    unconfirmed = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": False})
    assert unconfirmed["errors"] == {"confirm": "confirm_required"}
    assert len(entry.runtime_data.records) == 1
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()
    assert entry.runtime_data.records == []
    assert stored_household(home["storage"])["places"] == {}
    section = _stored(home["storage"], entry)
    assert KITCHEN_PLACE not in section["records"]
    assert _area_issue(hass, KITCHEN_PLACE) is None and _issue(hass, KITCHEN_PLACE) is None
    await _restart(hass, entry)
    assert _issue(hass, KITCHEN_PLACE) is None


async def test_a_deleted_member_area_is_reattached_under_the_merge_rules(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """A Merged Place replaces the deleted member with an Area the household chose, on the
    same Floor; its own configuration is kept. Member Places are untouched."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    data_before = dict(_merged(entry)[merged_id].data)
    rooms_before = _rooms(entry)
    ar.async_get(hass).async_delete(home["dining"].id)
    await hass.async_block_till_done()
    issue = _area_issue(hass, merged_id)
    assert issue is not None and issue.translation_key == "merged_place_area_missing"
    assert issue.translation_placeholders["areas"] == "Kitchen, Dining (deleted)"
    assert issue.translation_placeholders["missing"] == "Dining"

    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, area_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "reattach"})
    refused = await process_repair_fix_flow(admin, flow["flow_id"], {"area_id": home["bedroom"].id})
    assert refused["errors"] == {"area_id": "floor_mismatch"}
    assert refused["description_placeholders"]["chosen"] == "Bedroom"
    assert _merged(entry)[merged_id].data[CONF_AREA_IDS] == data_before[CONF_AREA_IDS]
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"area_id": home["hall"].id})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()

    live = _merged(entry)[merged_id]
    assert live.data[CONF_AREA_IDS] == [home["kitchen"].id, home["hall"].id]
    assert {k: v for k, v in live.data.items() if k != CONF_AREA_IDS} == {
        k: v for k, v in data_before.items() if k != CONF_AREA_IDS
    }
    assert _rooms(entry) == rooms_before
    assert _area_issue(hass, merged_id) is None


@pytest.mark.parametrize("merged", [False, True])
async def test_recreating_the_original_area_restores_its_identity_and_closes_the_case(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    merged: bool,
) -> None:
    """What the repair promises (WP-13 IC-2, #232): Home Assistant derives a new Area's
    identity from the name it is created with, so the original name normally restores
    the original identity, and BehavesWell reconnects by that identity alone."""
    entry = home["entry"]
    record_id = (
        await _commissioned(hass, home, await hass_ws_client(hass)) if merged else KITCHEN_PLACE
    )
    deleted = home["dining"] if merged else home["kitchen"]
    floor_id = deleted.floor_id
    rooms_before = _rooms(entry)
    registry = ar.async_get(hass)
    registry.async_delete(deleted.id)
    await hass.async_block_till_done()
    assert _area_issue(hass, record_id) is not None

    recreated = registry.async_create(deleted.name, floor_id=floor_id)
    await hass.async_block_till_done()
    assert recreated.id == deleted.id
    assert _area_issue(hass, record_id) is None
    assert _rooms(entry) == rooms_before
    section = _stored(home["storage"], entry)
    assert section["records"][record_id]["area_missing_since"] is None


async def test_an_area_recreated_under_another_identity_is_never_adopted(
    hass: HomeAssistant, home: dict[str, Any]
) -> None:
    """A different identity is a different Area, whatever its name."""
    registry = ar.async_get(hass)
    kitchen = home["kitchen"]
    registry.async_delete(kitchen.id)
    await hass.async_block_till_done()
    other = registry.async_create("Scullery")
    registry.async_update(other.id, name=kitchen.name)
    await hass.async_block_till_done()
    assert other.id != kitchen.id
    assert _area_issue(hass, KITCHEN_PLACE) is not None


async def test_removing_a_merged_place_whose_member_was_deleted_keeps_member_places(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    rooms_before = _rooms(entry)
    ar.async_get(hass).async_delete(home["dining"].id)
    await hass.async_block_till_done()
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, area_issue_id(merged_id))
    await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "remove"})
    done = await process_repair_fix_flow(admin, flow["flow_id"], {"confirm": True})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()
    assert _merged(entry) == {}
    assert _rooms(entry) == rooms_before
    assert merged_id not in _stored(home["storage"], entry)["records"]
    assert _area_issue(hass, merged_id) is None and _issue(hass, merged_id) is None


# --- C2: htbw.household lost, restored whole ----------------------------------------------


async def test_a_lost_household_is_restored_whole_from_recovery_evidence(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """C2: every Place and Merged Place comes back exactly, with a later generation.

    BW-REQ-2051 (DL-203): the Household Settings come back with them.
    """
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    settings_before = stored_settings(entry)
    assert settings_before
    records_before = {
        r.record_id: (r.key, r.title, dict(r.data)) for r in entry.runtime_data.records
    }
    generation_before = home["storage"][STORE_HOUSEHOLD]["data"]["generation"]
    del home["storage"][STORE_HOUSEHOLD]
    await _restart(hass, entry, loads=False)
    assert entry.state is ConfigEntryState.SETUP_ERROR

    admin = await hass_client()
    issue = issue_id(StoreCondition.LOST, STORE_HOUSEHOLD)
    flow = await start_repair_fix_flow(admin, DOMAIN, issue)
    assert flow["type"] == "menu" and flow["menu_options"] == ["restore", "start_empty"]
    form = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert form["step_id"] == "restore"
    assert form["description_placeholders"] == {"places": "2", "merged": "1"}
    assert STORE_HOUSEHOLD not in home["storage"]  # nothing before the confirmation
    done = await process_repair_fix_flow(admin, flow["flow_id"], {})
    assert done["type"] == "create_entry", done
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert {
        r.record_id: (r.key, r.title, dict(r.data)) for r in entry.runtime_data.records
    } == records_before
    assert home["storage"][STORE_HOUSEHOLD]["data"]["generation"] > generation_before
    assert merged_id in _merged(entry)
    assert stored_settings(entry) == settings_before
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue) is None


async def test_a_household_restore_is_never_partial(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """C2: one record that cannot be rebuilt exactly refuses the whole restore."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    records = home["storage"][STORAGE_KEY]["data"]["entries"][entry.entry_id]["records"]
    records[merged_id]["snapshot"]["title"] = "Tampered"
    del home["storage"][STORE_HOUSEHOLD]
    await _restart(hass, entry, loads=False)
    admin = await hass_client()
    flow = await start_repair_fix_flow(
        admin, DOMAIN, issue_id(StoreCondition.LOST, STORE_HOUSEHOLD)
    )
    refused = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert refused["type"] == "abort" and refused["reason"] == "restore_record_invalid"
    assert STORE_HOUSEHOLD not in home["storage"]
    assert entry.state is ConfigEntryState.SETUP_ERROR


# --- Stale, corrupt and failed evidence ----------------------------------------------------


async def test_stale_and_invalid_records_are_handled_safely(
    hass: HomeAssistant,
    home: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
) -> None:
    """The live record wins over a stale copy; an invalid one is never restored."""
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
    """A store of an unexpected shape stays untouched; changes say unprotected."""
    entry = home["entry"]
    unexpected = {"entries": ["not", "ours"]}
    home["storage"][STORAGE_KEY] = {
        "version": 1,
        "minor_version": 2,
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
    real_write = Store._async_write_data

    async def fail(self: Store[Any], data: dict[str, Any]) -> None:
        if self.key == STORAGE_KEY:
            raise WriteError("synthetic disk failure")
        await real_write(self, data)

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
    """Only Place configuration is copied; diagnostics carry counts only."""
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    stored = json.dumps(home["storage"][STORAGE_KEY])
    assert SYNTHETIC_SECRET not in stored
    for word in ("secret", "token", "password", "credential"):
        assert word not in stored.lower()
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    summary = diagnostics["merged_place_recovery"]
    assert summary["loaded"] and summary["protected"]
    assert (summary["tracking"], summary["missing"], summary["area_missing"]) == (3, 0, 0)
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
    assert STORE_HOUSEHOLD not in home["storage"]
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
        "minor_version": 2,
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
    from custom_components.htbw.repairs import async_create_fix_flow  # noqa: PLC0415

    with pytest.raises(ValueError):
        await async_create_fix_flow(hass, "missing_reference_x", None)
    entry = home["entry"]
    merged_id = await _commissioned(hass, home, await hass_ws_client(hass))
    await _lose(hass, home, merged_id)
    admin = await hass_client()
    flow = await start_repair_fix_flow(admin, DOMAIN, deleted_issue_id(merged_id))
    assert await hass.config_entries.async_unload(entry.entry_id)
    result = await process_repair_fix_flow(admin, flow["flow_id"], {"next_step_id": "restore"})
    assert result["type"] == "abort" and result["reason"] == "not_loaded"
