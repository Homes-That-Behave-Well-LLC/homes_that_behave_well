"""The Home's own resources in Core Settings (WP-26, CAP-012; DL-243).

Weather, outdoor conditions, household calendars, shared lists, the household mailbox and
the Home's AI source are chosen once for the Home. Verifies BW-REQ-2390, BW-REQ-2391,
BW-REQ-2393, BW-REQ-2394 and BW-REQ-2395. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.home_resources import (
    KINDS,
    SECTION_HOME_RESOURCES,
    HomeResourceError,
    apply_home_resources,
    home_resources,
)
from custom_components.htbw.storage import records_from_content
from custom_components.htbw.vocabulary import CATALOG, SCOPE_HOME
from custom_components.htbw.websocket import (
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
)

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
        "sunset": _entity(hass, "sensor.next_setting", platform="sun", device_class="timestamp"),
        "patio": _entity(hass, "sensor.patio_aqi", device_id=patio, device_class="aqi"),
        "battery": _entity(hass, "sensor.cloud_battery", device_id=service, device_class="battery"),
        "family": _entity(hass, "calendar.family"),
        "trash": _entity(hass, "calendar.trash"),
        "shopping": _entity(hass, "todo.shopping"),
    }


def _kinds(view: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {k["kind"]: k for k in view["home"]}


def _ids(kind: dict[str, Any]) -> set[str]:
    return {c["id"] for c in kind["choices"]}


async def _view(client: Any) -> dict[str, Any]:
    response = await _call(client, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert response["success"], response
    return response["result"]


async def _save(client: Any, **changes: list[str]) -> dict[str, Any]:
    return await _call(client, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": changes})


# The record (pure) -------------------------------------------------------------------------
def _apply(content: dict[str, Any], allowed: set[str], **changes: list[str]) -> None:
    apply_home_resources(
        content, changes=changes, allowed=dict.fromkeys(KINDS, allowed), actor=ACTOR, at=AT
    )


def test_one_change_replaces_only_its_kind_and_records_who_made_it() -> None:
    """BW-REQ-2390: each kind is held once for the Home, with who changed it and when."""
    content: dict[str, Any] = {}
    assert home_resources(content) == {kind: () for kind in KINDS}
    _apply(content, {"a", "b"}, calendars=["a", "b"])
    _apply(content, {"w"}, weather=["w"])
    held = home_resources(content)
    assert held["calendars"] == ("a", "b") and held["weather"] == ("w",)
    assert content[SECTION_HOME_RESOURCES]["changed"] == {"at": AT, "actor": ACTOR}
    records_from_content(content)


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({}, "invalid_settings"),
        ({"garage": ["a"]}, "invalid_settings"),
        ({"weather": ["a", "b"]}, "invalid_settings"),
        ({"calendars": ["a", "a"]}, "invalid_settings"),
        ({"calendars": ["elsewhere"]}, "home_resource_not_offered"),
    ],
)
def test_a_change_that_is_not_valid_is_refused_whole(
    changes: dict[str, list[str]], code: str
) -> None:
    """BW-REQ-2391: only what Home Assistant offers, and one where the Home has one."""
    content: dict[str, Any] = {}
    with pytest.raises(HomeResourceError) as err:
        _apply(content, {"a", "b"}, **changes)
    assert err.value.code == code
    assert content == {}


@pytest.mark.parametrize(
    "section",
    [
        [],
        {"weather": ["a"]},
        {"garage": [], "changed": {"at": AT, "actor": ACTOR}},
        {"weather": "a", "changed": {"at": AT, "actor": ACTOR}},
        {"weather": ["a", "b"], "changed": {"at": AT, "actor": ACTOR}},
        {"calendars": ["a", "a"], "changed": {"at": AT, "actor": ACTOR}},
        {"weather": ["a"], "changed": {"at": AT, "actor": ""}},
    ],
)
def test_a_malformed_section_fails_closed(section: Any) -> None:
    """The section is checked with the whole household document."""
    with pytest.raises(ValueError, match="Malformed Home"):
        records_from_content({SECTION_HOME_RESOURCES: section})


# Core Settings -----------------------------------------------------------------------------
async def test_what_is_offered_is_what_home_assistant_has(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2391: services and the Sun are outdoor conditions; a patio sensor is a device."""
    kinds = _kinds(await _view(await hass_ws_client(hass)))
    assert list(kinds) == ["weather", "outdoor", "calendars", "lists", "mailbox", "ai_source"]
    assert _ids(kinds["weather"]) == {source["forecast"]}
    assert _ids(kinds["outdoor"]) == {source["aqi"], source["pollen"], source["sunset"]}
    assert _ids(kinds["calendars"]) == {source["family"], source["trash"]}
    assert _ids(kinds["lists"]) == {source["shopping"]}
    assert _ids(kinds["mailbox"]) == _ids(kinds["ai_source"]) == set()
    assert all(k["chosen"] == [] for k in kinds.values()), "nothing is chosen for the Home"
    assert CATALOG["weather"].scope == SCOPE_HOME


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
    response = await _save(
        client, weather=[source["forecast"]], calendars=[source["family"], source["trash"]]
    )
    assert response["success"], response
    kinds = _kinds(response["result"])
    assert kinds["weather"]["chosen"] == [source["forecast"]]
    assert set(kinds["calendars"]["chosen"]) == {source["family"], source["trash"]}
    assert response["result"]["functions"] == functions
    assert _content(entry, STORE_TRUST) == trust
    # Only bindings are kept: no name, location, time zone, unit or presence.
    assert set(_content(entry)[SECTION_HOME_RESOURCES]) == {*KINDS, "changed"}
    # A rename in Home Assistant never breaks a binding, and the new name is shown.
    er.async_get(hass).async_update_entity("weather.home_forecast", new_entity_id="weather.sky")
    hass.states.async_set("weather.sky", "sunny", {"friendly_name": "Sky"})
    weather = _kinds(await _view(client))["weather"]
    assert weather["chosen"] == [source["forecast"]]
    assert [(c["name"], c["available"]) for c in weather["choices"]] == [("Sky", True)]


async def test_a_missing_resource_is_kept_unavailable_and_never_replaced(
    hass: HomeAssistant,
    source: dict[str, str],
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2395: kept and shown unavailable, through another save, until it is unchosen."""
    client = await hass_ws_client(hass)
    assert (await _save(client, calendars=[source["family"]]))["success"]
    er.async_get(hass).async_remove("calendar.family")
    calendars = _kinds(await _view(client))["calendars"]
    assert calendars["chosen"] == [source["family"]]
    held = next(c for c in calendars["choices"] if c["id"] == source["family"])
    assert held["available"] is False
    both = [source["family"], source["trash"]]
    assert (await _save(client, calendars=both))["success"]
    assert (await _save(client, calendars=[source["trash"]]))["success"]
    # Once let go, what Home Assistant no longer has can't be chosen again.
    refused = await _save(client, calendars=both)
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
    choices = _kinds(await _view(client))["ai_source"]["choices"]
    assert choices == [
        {
            "id": capable.entry_id,
            "name": "Synthetic AI",
            "source": "synthetic_ai",
            "available": True,
        }
    ]
    assert (await _save(client, ai_source=[capable.entry_id]))["success"]
    capable.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    ai_source = _kinds(await _view(client))["ai_source"]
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
    member = await hass_ws_client(hass, hass_read_only_access_token)
    refused = await _save(member, weather=[source["forecast"]])
    assert refused["error"]["code"] == "unauthorized"
    assert SECTION_HOME_RESOURCES not in _content(setup_integration)
