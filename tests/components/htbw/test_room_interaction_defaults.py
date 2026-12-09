"""Room Interaction derived from commissioned resources (#226, Slice 2; DL-169, DL-171).

Devices & Capabilities is the sole commissioning authority. Room Interaction never
commissions or discovers a resource: zero commissioned candidates is not configured,
one is used, several need the household's choice. Stored Room records are kept as
they are and never add a candidate. Synthetic Areas, entities and users.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import CONF_ASSIGNMENTS, SUBENTRY_TYPE_ROOM
from custom_components.htbw.vocabulary import VocabularyGroup

from .conftest import household_entry, room_subentry_data

SPEAKER = "media_player.den_speaker"
SECOND_SPEAKER = "media_player.den_soundbar"
SATELLITE = "assist_satellite.den_satellite"
SPEAKERS = {"name": "Speakers", "capability": "media", "entity_ids": [SPEAKER]}


def _record(room_id: str, function: str, reference_id: str) -> dict[str, Any]:
    return {
        "room_id": room_id,
        "function": function,
        "reference_type": "entity_id",
        "reference_id": reference_id,
        "participation_state": "participating",
        "assigned_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _room(entry: MockConfigEntry, area_id: str) -> Any:
    return next(
        s
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_TYPE_ROOM and s.unique_id == area_id
    )


@pytest.fixture
async def den(hass: HomeAssistant) -> dict[str, Any]:
    """A Den with two speakers and a satellite; its Room stores one legacy speaker."""
    area = ar.async_get(hass).async_create("Den")
    registry = er.async_get(hass)
    for entity_id in (SPEAKER, SECOND_SPEAKER, SATELLITE):
        domain, object_id = entity_id.split(".")
        registry.async_get_or_create(domain, "synthetic", object_id, suggested_object_id=object_id)
        registry.async_update_entity(entity_id, area_id=area.id)
        hass.states.async_set(entity_id, "idle", {"friendly_name": object_id.replace("_", " ")})
    entry = household_entry(
        rooms=[
            room_subentry_data(
                area.id, "Den", [_record(area.id, "spoken_response_output", SPEAKER)]
            )
        ]
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return {"entry": entry, "area": area}


def _update(area_id: str, **extra: Any) -> dict[str, Any]:
    return {"type": "htbw/rooms/update", "area_id": area_id, **extra}


def _spoken(field_id: str) -> dict[str, str]:
    return {"field": "spoken_response_output", "id": field_id}


async def test_uncommissioned_references_are_refused_and_change_nothing(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, area = den["entry"], den["area"]
    before = dict(_room(entry, area.id).data)
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        _update(area.id, selections={"spoken_response_output": [SPEAKER, SECOND_SPEAKER]}),
    )
    assert response["error"]["code"] == "interaction_not_commissioned"
    # Commissioned under another family is still not commissioned for this role.
    response = await _call(
        client,
        _update(
            area.id,
            selections={"voice_input": [SATELLITE]},
            vocabulary=[{"name": "Speakers", "capability": "media", "entity_ids": [SPEAKER]}],
        ),
    )
    assert response["error"]["code"] == "interaction_not_commissioned"
    assert dict(_room(entry, area.id).data) == before


async def test_one_commissioned_candidate_is_used_with_no_confirmation_or_record(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, area = den["entry"], den["area"]
    client = await hass_ws_client(hass)
    before = list(_room(entry, area.id).data[CONF_ASSIGNMENTS])
    assistant = {"name": "Assistant", "capability": "voice_assistant", "entity_ids": [SATELLITE]}
    response = await _call(
        client,
        _update(area.id, selections={"spoken_response_output": [SPEAKER]}, vocabulary=[assistant]),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    # Commissioning alone configures the role: no default and no new record is written.
    assert _room(entry, area.id).data[CONF_ASSIGNMENTS] == before
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    voice = place["interaction"]["voice_input"]
    assert voice == {
        "candidates": [
            {"field": "voice_input", "id": SATELLITE, "label": "den satellite", "exists": True}
        ],
        "selected": {"field": "voice_input", "id": SATELLITE},
        "source": {"capability": "voice_assistant"},
    }
    assert place["room"]["functions"]["voice_input"] == {"count": 1, "missing": 0, "choose": False}
    # The stored speaker record is not commissioned: not configured, and still stored.
    assert place["interaction"]["spoken_response_output"]["selected"] is None
    assert place["current"]["spoken_response_output"] == [SPEAKER]


async def test_several_candidates_need_a_choice_and_a_new_one_never_replaces_it(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, area = den["entry"], den["area"]
    client = await hass_ws_client(hass)
    both = {"name": "Speakers", "capability": "media", "entity_ids": [SPEAKER, SECOND_SPEAKER]}
    # The household assigns the second speaker too, and chooses the first as default.
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER, SECOND_SPEAKER]},
            vocabulary=[both],
            defaults={"spoken_response_output": _spoken(SPEAKER)},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    assert place["interaction"]["spoken_response_output"]["selected"]["id"] == SPEAKER
    # Without a mark, two assignments would need a choice; with one, saving again
    # (no defaults sent) leaves the confirmed default exactly as it was.
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER, SECOND_SPEAKER]},
            vocabulary=[both],
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    records = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    assert {r["reference_id"]: r.get("is_default", False) for r in records} == {
        SPEAKER: True,
        SECOND_SPEAKER: False,
    }
    # Choosing the other one moves the mark; no record is added or removed.
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER, SECOND_SPEAKER]},
            defaults={"spoken_response_output": _spoken(SECOND_SPEAKER)},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    records = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    assert len(records) == 2
    assert {r["reference_id"]: r.get("is_default", False) for r in records} == {
        SPEAKER: False,
        SECOND_SPEAKER: True,
    }


async def test_removing_a_commissioned_candidate_recalculates_the_role(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """DL-171 §11 – §12: zero / one / several after removal; no stale selection."""
    entry, area = den["entry"], den["area"]
    client = await hass_ws_client(hass)
    both = {"name": "Speakers", "capability": "media", "entity_ids": [SPEAKER, SECOND_SPEAKER]}
    selections = {"spoken_response_output": [SPEAKER, SECOND_SPEAKER]}

    async def role() -> dict[str, Any]:
        place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
        return place["interaction"]["spoken_response_output"]

    response = await _call(
        client,
        _update(
            area.id,
            selections=selections,
            vocabulary=[both],
            defaults={"spoken_response_output": _spoken(SECOND_SPEAKER)},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    assert (await role())["selected"]["id"] == SECOND_SPEAKER
    # Removing the selected speaker from the vocabulary: the other is used at once, and
    # the stale marker is cleared. Both records are kept as stored history.
    response = await _call(client, _update(area.id, selections=selections, vocabulary=[SPEAKERS]))
    assert response["success"], response
    await hass.async_block_till_done()
    assert (await role())["selected"] == {"field": "spoken_response_output", "id": SPEAKER}
    records = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    assert {r["reference_id"]: r.get("is_default", False) for r in records} == {
        SPEAKER: False,
        SECOND_SPEAKER: False,
    }
    assert {r["participation_state"] for r in records} == {"participating"}
    # Removing the group: not configured; nothing is recreated from the stored records.
    response = await _call(client, _update(area.id, selections=selections, vocabulary=[]))
    assert response["success"], response
    await hass.async_block_till_done()
    assert await role() == {"candidates": [], "selected": None, "source": {"capability": "media"}}
    assert len(_room(entry, area.id).data[CONF_ASSIGNMENTS]) == 2
    # Recommissioning shows it again immediately.
    response = await _call(client, _update(area.id, selections=selections, vocabulary=[SPEAKERS]))
    assert response["success"], response
    await hass.async_block_till_done()
    assert (await role())["selected"]["id"] == SPEAKER


async def test_explicit_default_removal_keeps_the_record(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """The DL-169 removal write still keeps its record as not_selected, never deleted."""
    entry, area = den["entry"], den["area"]
    client = await hass_ws_client(hass)
    for message, code in (
        (_update(area.id, selections={}, defaults={"voice_input": None}), "interaction_no_default"),
        (
            _update(area.id, selections={}, defaults={"spoken_response_output": None}),
            "interaction_invalid",
        ),
        (
            _update(
                area.id,
                selections={"spoken_response_output": [SPEAKER]},
                defaults={"spoken_response_output": _spoken(SECOND_SPEAKER)},
            ),
            "interaction_invalid",
        ),
        # A stored record no vocabulary commissions is never selected (DL-171).
        (
            _update(
                area.id,
                selections={"spoken_response_output": [SPEAKER]},
                defaults={"spoken_response_output": _spoken(SPEAKER)},
            ),
            "interaction_not_commissioned",
        ),
    ):
        response = await _call(client, message)
        assert response["error"]["code"] == code, message
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER]},
            defaults={"spoken_response_output": None},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    (record,) = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    assert record["reference_id"] == SPEAKER
    assert record["participation_state"] == "not_selected"  # kept, never deleted
    assert record["assigned_at"] == "2026-01-01T00:00:00+00:00"
    # Commissioning and choosing it restores the same record, marked: no duplicate.
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER]},
            vocabulary=[SPEAKERS],
            defaults={"spoken_response_output": _spoken(SPEAKER)},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    (record,) = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    assert record["participation_state"] == "participating"
    assert record["is_default"] is True


async def test_an_unavailable_commissioned_resource_stays_in_use_and_is_reported(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, area = den["entry"], den["area"]
    client = await hass_ws_client(hass)
    response = await _call(
        client,
        _update(area.id, selections={"spoken_response_output": [SPEAKER]}, vocabulary=[SPEAKERS]),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    before = dict(_room(entry, area.id).data)
    er.async_get(hass).async_remove(SPEAKER)
    hass.states.async_remove(SPEAKER)
    await hass.async_block_till_done()
    place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    spoken = place["interaction"]["spoken_response_output"]
    assert spoken["selected"]["id"] == SPEAKER and spoken["candidates"][0]["exists"] is False
    assert place["room"]["functions"]["spoken_response_output"]["missing"] == 1
    # Nothing is cleaned up: saving unchanged keeps it.
    response = await _call(client, _update(area.id, selections=place["current"]))
    assert response["success"], response
    await hass.async_block_till_done()
    assert dict(_room(entry, area.id).data) == before


async def test_household_users_read_without_detail_and_cannot_set_defaults(
    hass: HomeAssistant,
    den: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    entry, area = den["entry"], den["area"]
    before = dict(_room(entry, area.id).data)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    for key in ("interaction", "capabilities", "capability_kinds", "current"):
        assert key not in place
    assert SPEAKER not in str(place)
    # Derived and minimized: the stored record is not commissioned, so not configured.
    assert place["room"]["functions"]["spoken_response_output"] == {
        "count": 0,
        "missing": 0,
        "choose": False,
    }
    for message in (
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER]},
            defaults={"spoken_response_output": _spoken(SPEAKER)},
        ),
        {"type": "htbw/rooms/create", "area_id": area.id, "defaults": {}},
    ):
        response = await _call(client, message)
        assert response["error"]["code"] == "unauthorized", message
    assert dict(_room(entry, area.id).data) == before


def test_device_groups_round_trip_and_entity_groups_keep_their_shape() -> None:
    """DL-169: a device family stores device_ids only; entity groups are unchanged."""
    entity = {"name": "Lights", "capability": "lighting", "entity_ids": ["light.a"]}
    device = {"name": "Tablet", "capability": "interface", "device_ids": ["dev-1"]}
    for stored in (entity, device):
        assert VocabularyGroup.from_dict(stored).to_dict() == stored
    assert VocabularyGroup.from_dict(device).targets == ("dev-1",)
    with pytest.raises(KeyError):
        VocabularyGroup.from_dict({"name": "Lights", "capability": "lighting"})
    with pytest.raises(TypeError):
        VocabularyGroup.from_dict({**device, "device_ids": "dev-1"})


async def test_device_members_count_as_commissioned_resources(
    hass: HomeAssistant, den: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    entry, area = den["entry"], den["area"]
    source = MockConfigEntry(domain="mobile_app")
    source.add_to_hass(hass)
    ipad = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("mobile_app", "ipad")}, name="Den iPad"
    )
    dr.async_get(hass).async_update_device(ipad.id, area_id=area.id)
    client = await hass_ws_client(hass)
    tablet = {"name": "Tablet", "capability": "interface", "device_ids": [ipad.id]}
    response = await _call(
        client,
        _update(
            area.id,
            selections={"spoken_response_output": [SPEAKER], "interface": [ipad.id]},
            vocabulary=[tablet],
            defaults={"interface": {"field": "interface", "id": ipad.id}},
        ),
    )
    assert response["success"], response
    await hass.async_block_till_done()
    records = _room(entry, area.id).data[CONF_ASSIGNMENTS]
    interface = next(r for r in records if r["function"] == "interface")
    assert interface["reference_type"] == "device_id" and interface["is_default"] is True
    place = (await _call(client, {"type": "htbw/places/get", "area_id": area.id}))["result"]
    (target,) = place["vocabulary"][0]["targets"]
    assert target["id"] == ipad.id and target["kind"] == "device" and target["eligible"]
    # One vocabulary group holding the iPad; the stored speaker record is not counted.
    assert place["commissioning"] == {"vocabulary": 1, "resources": 1, "missing": 0}
