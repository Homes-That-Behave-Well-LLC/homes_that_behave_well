"""The Home's own resources in Entire Home > Setup (WP-26, CAP-012; DL-243).

What belongs to the Home is set up in the pattern Room vocabulary uses: the capability, what
the household calls it, then the devices or services (DL-247), beside the Home's one AI
source. Verifies BW-REQ-2390, BW-REQ-2391, BW-REQ-2393, BW-REQ-2394, BW-REQ-2395 and
BW-REQ-2418. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.home_resources import (
    SECTION_HOME_RESOURCES,
    HomeResourceError,
    HomeResources,
    apply_home_resources,
    home_resources,
)
from custom_components.htbw.storage import records_from_content
from custom_components.htbw.vocabulary import CATALOG, SCOPE_HOME
from custom_components.htbw.websocket import (
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming

AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def _content(entry: MockConfigEntry, key: str = STORE_HOUSEHOLD) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[key].document["content"]
    return content


def _entity(
    hass: HomeAssistant,
    entity_id: str,
    *,
    platform: str = "synthetic",
    device_id: str | None = None,
    device_class: str | None = None,
    state_class: str | None = None,
) -> str:
    """Register a synthetic entity with a state; returns its registry id."""
    domain, object_id = entity_id.split(".")
    entry = er.async_get(hass).async_get_or_create(
        domain,
        platform,
        object_id,
        suggested_object_id=object_id,
        device_id=device_id,
        original_device_class=device_class,
        capabilities={"state_class": state_class} if state_class else None,
    )
    hass.states.async_set(entity_id, "1", {"friendly_name": object_id.replace("_", " ").title()})
    return entry.id


@pytest.fixture
def source(hass: HomeAssistant) -> dict[str, str]:
    """An internet service device and a physical device, with readings, calendars and lists."""
    owner = MockConfigEntry(domain="synthetic", title="Synthetic service")
    owner.add_to_hass(hass)
    devices = dr.async_get(hass)
    service = devices.async_get_or_create(
        config_entry_id=owner.entry_id,
        identifiers={("synthetic", "service")},
        entry_type=dr.DeviceEntryType.SERVICE,
    ).id
    patio = devices.async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("synthetic", "patio")}
    ).id
    return {
        "forecast": _entity(hass, "weather.home_forecast"),
        "aqi": _entity(hass, "sensor.outdoor_aqi", device_id=service, device_class="aqi"),
        "pollen": _entity(
            hass, "sensor.grass_pollen", device_id=service, state_class="measurement"
        ),
        "sunset": _entity(hass, "sensor.next_setting", device_id=service, device_class="timestamp"),
        "ozone": _entity(hass, "sensor.outdoor_ozone", device_id=service, device_class="ozone"),
        "agent": _entity(hass, "conversation.synthetic"),
        "patio": _entity(hass, "sensor.patio_aqi", device_id=patio, device_class="aqi"),
        "battery": _entity(hass, "sensor.cloud_battery", device_id=service, device_class="battery"),
        "family": _entity(hass, "calendar.family"),
        "trash": _entity(hass, "calendar.trash"),
        "shopping": _entity(hass, "todo.shopping"),
    }


def _offered(view: dict[str, Any]) -> dict[str, set[str]]:
    return {c: {o["id"] for o in options} for c, options in view["home"]["capabilities"].items()}


def _group(name: str, capability: str, *resources: str) -> dict[str, Any]:
    return {"name": name, "capability": capability, "resources": list(resources)}


async def _view(client: Any) -> dict[str, Any]:
    response = await _call(client, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert response["success"], response
    return response["result"]


async def _save(client: Any, *groups: dict[str, Any]) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": list(groups)}}
    )


# The record (pure) -------------------------------------------------------------------------
def _apply(content: dict[str, Any], **changes: Any) -> None:
    apply_home_resources(
        content,
        changes=changes,
        allowed={"calendar": {"a", "b"}, "weather": {"w"}},
        providers={"p"},
        actor=ACTOR,
        at=AT,
    )


def test_the_vocabulary_and_the_ai_source_are_saved_apart_with_who_changed_them() -> None:
    """BW-REQ-2390: held once for the Home; saving one leaves the other as it was."""
    content: dict[str, Any] = {}
    assert home_resources(content) == HomeResources()
    _apply(content, vocabulary=[_group("  Family   calendar ", "calendar", "a", "b")])
    _apply(content, ai_source=["p"])
    held = home_resources(content)
    assert [(g.name, g.capability, g.resources) for g in held.vocabulary] == [
        ("Family calendar", "calendar", ("a", "b"))
    ]
    assert held.ai_source == ("p",)
    assert held.resources == {"a", "b"}
    assert content[SECTION_HOME_RESOURCES]["changed"] == {"at": AT, "actor": ACTOR}
    records_from_content(content)


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({}, "invalid_settings"),
        ({"garage": ["a"]}, "invalid_settings"),
        ({"web_search": "yes"}, "invalid_settings"),
        ({"ai_source": ["p", "q"]}, "invalid_settings"),
        ({"ai_source": ["q"]}, "home_resource_not_offered"),
        ({"vocabulary": [_group(" ", "calendar", "a")]}, "vocabulary_name"),
        ({"vocabulary": [_group("x" * 101, "calendar", "a")]}, "name_too_long"),
        ({"vocabulary": [_group("Family", "calendar")]}, "vocabulary_empty_group"),
        ({"vocabulary": [_group("Family", "calendar", "a", "a")]}, "invalid_settings"),
        ({"vocabulary": [_group("Family", "calendar", "w")]}, "home_resource_not_offered"),
        ({"vocabulary": [_group("Family", "garage", "a")]}, "home_resource_not_offered"),
        (
            {"vocabulary": [_group("Sky", "weather", "w"), _group("sky", "calendar", "a")]},
            "vocabulary_duplicate",
        ),
    ],
)
def test_a_change_that_is_not_valid_is_refused_whole(changes: dict[str, Any], code: str) -> None:
    """BW-REQ-2391: only what Home Assistant offers for that capability, under one name each."""
    content: dict[str, Any] = {}
    with pytest.raises(HomeResourceError) as err:
        _apply(content, **changes)
    assert err.value.code == code
    assert content == {}


CHANGED = {"at": AT, "actor": ACTOR}


@pytest.mark.parametrize(
    "section",
    [
        [],
        {"vocabulary": []},
        {"garage": [], "changed": CHANGED},
        {"ai_source": "p", "changed": CHANGED},
        {"web_search": "yes", "changed": CHANGED},
        {"ai_source": ["p", "q"], "changed": CHANGED},
        {"vocabulary": {}, "changed": CHANGED},
        {"vocabulary": [_group("Family", "calendar")], "changed": CHANGED},
        {"vocabulary": [_group("", "calendar", "a")], "changed": CHANGED},
        {"vocabulary": [_group("Family", "calendar", "a", "a")], "changed": CHANGED},
        {"vocabulary": [_group("A", "x", "a"), _group("a", "y", "b")], "changed": CHANGED},
        {"vocabulary": [], "changed": {"at": AT, "actor": ""}},
    ],
)
def test_a_malformed_section_fails_closed(section: Any) -> None:
    """The section is checked with the whole household document."""
    with pytest.raises(ValueError, match="Malformed Home"):
        records_from_content({SECTION_HOME_RESOURCES: section})


# Entire Home > Setup -----------------------------------------------------------------------------
async def test_what_is_offered_is_what_belongs_to_the_home(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2391, BW-REQ-2418: a service's reading is the Home's; a patio sensor is a device."""
    view = await _view(await hass_ws_client(hass))
    offered = _offered(view)
    assert offered["weather"] == {source["forecast"]}
    assert offered["calendar"] == {source["family"], source["trash"]}
    assert offered["todo"] == {source["shopping"]}
    # Outdoor conditions, derived or described, from an internet service.
    assert offered["sensor.aqi"] == {source["aqi"]}
    assert offered["ozone"] == {source["ozone"]}
    assert offered["sensor.timestamp"] == {source["sunset"]}
    assert source["patio"] not in set().union(*offered.values())
    assert "ai_conversation" not in offered, "AI answers through the AI source"
    assert set(view["home"]["capability_ids"]) == set(offered)
    assert view["home"]["vocabulary"] == [], "nothing is chosen for the Home"
    option = view["home"]["capabilities"]["weather"][0]
    assert (option["label"], option["entity_id"]) == ("Home Forecast", "weather.home_forecast")
    assert CATALOG["weather"].scope == SCOPE_HOME


async def test_labels_narrow_what_is_offered(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2418: Home Assistant's own Labels are there to filter with, as for a Room."""
    label = lr.async_get(hass).async_create("Shared")
    er.async_get(hass).async_update_entity("calendar.family", labels={label.label_id})
    home = (await _view(await hass_ws_client(hass)))["home"]
    assert [item["name"] for item in home["labels"]] == ["Shared"]
    tagged = {o["id"]: o["labels"] for o in home["capabilities"]["calendar"]}
    assert tagged == {source["family"]: [label.label_id], source["trash"]: []}


async def test_choosing_saves_the_home_only_and_grants_nothing(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2390, BW-REQ-2393, BW-REQ-2394: the choice is stored; no permission changes."""
    entry, client = setup_integration, await hass_ws_client(hass)
    trust = copy.deepcopy(_content(entry, STORE_TRUST))
    functions = (await _view(client))["functions"]
    groups = [
        _group("Forecast", "weather", source["forecast"]),
        _group("Family calendar", "calendar", source["family"], source["trash"]),
    ]
    response = await _save(client, *groups)
    assert response["success"], response
    assert response["result"]["functions"] == functions
    assert _content(entry, STORE_TRUST) == trust
    # Only names and stable identifiers are kept: no location, time zone, unit or presence.
    stored = _content(entry)[SECTION_HOME_RESOURCES]
    assert set(stored) == {"asset_labels", "vocabulary", "changed"}
    assert stored["vocabulary"] == groups
    # A rename in Home Assistant never loses a resource, and its new name is shown (DL-248).
    er.async_get(hass).async_update_entity("weather.home_forecast", new_entity_id="weather.sky")
    hass.states.async_set("weather.sky", "sunny", {"friendly_name": "Sky"})
    forecast = (await _view(client))["home"]["vocabulary"][0]
    target = forecast["targets"][0]
    assert (forecast["name"], target["id"]) == ("Forecast", source["forecast"])
    assert (target["label"], target["available"], target["eligible"]) == ("Sky", True, True)


async def test_the_households_choice_of_home_moves_a_capability_here_and_back(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2418 with DL-247 clause 1: Belongs to decides, devices in an Area included.

    Given back to Rooms, what the Home called it is removed once that is confirmed (DL-276).
    """
    client = await hass_ws_client(hass)
    lamp = _entity(hass, "light.porch")
    area = ar.async_get(hass).async_create("Porch")
    er.async_get(hass).async_update_entity("light.porch", area_id=area.id)

    async def _place(place: str | None) -> dict[str, Any]:
        message = {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {}}
        response = await confirming(_call, client, {**message, "placements": {"lighting": place}})
        assert response["success"], response
        result: dict[str, Any] = response["result"]
        return result

    assert "lighting" not in _offered(await _view(client))
    refused = await _save(client, _group("Porch", "lighting", lamp))
    assert refused["error"]["code"] == "home_resource_not_offered"
    assert _offered(await _place("home"))["lighting"] == {lamp}
    assert (await _save(client, _group("Porch", "lighting", lamp)))["success"]
    # Ignored, it is kept and not used, until it is removed (DL-247).
    home = (await _place("ignore"))["home"]
    assert "lighting" not in home["capability_ids"]
    assert [g["name"] for g in home["vocabulary"]] == ["Porch"]
    assert (await _save(client, _group("Porch lamp", "lighting", lamp)))["success"]
    await _place("home")
    home = (await _place(None))["home"]
    assert "lighting" not in home["capability_ids"] and home["vocabulary"] == []
    assert (await _view(client))["home"]["vocabulary"] == []


async def test_a_missing_resource_is_kept_unavailable_and_never_replaced(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2395: kept and shown missing, through another save, until it is let go."""
    client = await hass_ws_client(hass)
    assert (await _save(client, _group("Family", "calendar", source["family"])))["success"]
    er.async_get(hass).async_remove("calendar.family")
    er.async_get(hass).async_remove("calendar.trash")
    home = (await _view(client))["home"]
    assert home["vocabulary"][0]["targets"] == [
        {"id": source["family"], "label": None, "exists": False, "available": False}
    ]
    assert "calendar" in home["capability_ids"], "still the Home's while none is there"
    both = _group("Family", "calendar", source["family"], source["trash"])
    assert (await _save(client, both))["error"]["code"] == "home_resource_not_offered"
    assert (await _save(client, _group("Ours", "calendar", source["family"])))["success"]
    # Once let go, what Home Assistant no longer has can't be chosen again.
    assert (await _save(client))["success"]
    refused = await _save(client, _group("Ours", "calendar", source["family"]))
    assert refused["error"]["code"] == "home_resource_not_offered"


async def test_the_ai_source_is_a_provider_that_can_add_conversation_agents(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """BW-REQ-2395: one provider for the Home; one that isn't loaded stays, unavailable."""
    capable = MockConfigEntry(
        domain="synthetic_ai", title="Synthetic AI", state=ConfigEntryState.LOADED
    )
    capable.add_to_hass(hass)
    MockConfigEntry(domain="synthetic_other", title="Not an AI").add_to_hass(hass)
    monkeypatch.setattr(
        MockConfigEntry,
        "supported_subentry_types",
        property(lambda self: {"conversation": {}} if self.domain == "synthetic_ai" else {}),
    )
    client = await hass_ws_client(hass)
    choices = (await _view(client))["ai_source"]["choices"]
    assert choices == [
        {
            "id": capable.entry_id,
            "name": "Synthetic AI",
            "source": "synthetic_ai",
            "available": True,
            "web_search": False,
        }
    ]
    chosen = {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"ai_source": [capable.entry_id]}}
    assert (await _call(client, chosen))["success"]
    capable.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    ai_source = (await _view(client))["ai_source"]
    assert ai_source["chosen"] == [capable.entry_id]
    assert ai_source["choices"][0]["available"] is False


async def test_only_an_administrator_chooses_for_the_home(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    """BW-REQ-2393: a non-administrator's save is refused and nothing is written."""
    before = copy.deepcopy(_content(setup_integration))
    member = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _save(member, _group("Forecast", "weather", source["forecast"]))
    assert refused["error"]["code"] == "unauthorized"
    assert _content(setup_integration) == before
