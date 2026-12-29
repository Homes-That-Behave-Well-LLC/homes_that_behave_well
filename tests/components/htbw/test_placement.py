"""Where a derived capability belongs: its Area's Room, else its category's place (DL-246)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant import components
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, MockModule, mock_integration

from custom_components.htbw.capability_catalog import build_live
from custom_components.htbw.placement import (
    CATEGORY_PLACES,
    async_load_categories,
    entity_place,
    suggested_place,
)
from custom_components.htbw.subjects import _capability_candidates, room_capabilities

from .most_used_integrations import COMMUNITY, COMMUNITY_STARTS_IN_ROOMS, HOME, PERSON, ROOM

_COMPONENTS = Path(components.__path__[0])


def _manifest(domain: str) -> dict[str, object]:
    path = _COMPONENTS / domain / "manifest.json"
    manifest: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return manifest


def _add(
    hass: HomeAssistant,
    platform: str,
    *,
    categories: list[str],
    area: str | None = None,
    service: bool = False,
    name: str = "one",
) -> er.RegistryEntry:
    """One synthetic sensor on a device of an integration with these categories."""
    mock_integration(hass, MockModule(platform, partial_manifest={"categories": categories}))
    entry = MockConfigEntry(domain=platform)
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(platform, name)},
        entry_type=dr.DeviceEntryType.SERVICE if service else None,
    )
    if area:
        devices.async_update_device(device.id, area_id=area)
    return er.async_get(hass).async_get_or_create(
        "sensor", platform, name, original_device_class="data_size", device_id=device.id
    )


async def test_a_device_in_an_area_belongs_to_that_room_whatever_its_category(
    hass: HomeAssistant,
) -> None:
    """BW-REQ-2410: a rack in a Data Closet, a meter there, and an entity's own Area."""
    closet = ar.async_get(hass).async_create("Data Closet").id
    rack = _add(hass, "synthetic_rack", categories=["computers_network"], area=closet)
    meter = _add(hass, "synthetic_meter", categories=["energy.meters_monitoring"], area=closet)
    feed = _add(hass, "synthetic_feed", categories=["news_social_media"], service=True)
    await async_load_categories(hass)
    assert entity_place(hass, rack) == "place"
    assert entity_place(hass, meter) == "place"
    assert entity_place(hass, feed) == "person"
    moved = er.async_get(hass).async_update_entity(
        feed.entity_id, name="Closet feed", area_id=closet
    )
    assert entity_place(hass, moved) == "place", "the entity's own Area counts too"


async def test_one_capability_can_belong_to_a_room_and_to_the_home(hass: HomeAssistant) -> None:
    """DL-246 clause 1: each entity is placed by itself, and a Room is offered only its own."""
    closet = ar.async_get(hass).async_create("Data Closet").id
    here = _add(hass, "synthetic_rack", categories=["computers_network"], area=closet)
    home = _add(hass, "synthetic_meter", categories=["energy"])
    await async_load_categories(hass)
    assert build_live(hass)["sensor.data_size"].scopes == ("place", "home")
    assert room_capabilities(hass, {}) == (("sensor.data_size",), frozenset())
    offered = {o["id"] for o in _capability_candidates(hass, {closet}, {})["sensor.data_size"]}
    assert offered == {here.entity_id}
    assert home.entity_id not in offered


async def test_an_integration_home_assistant_has_not_read_is_placed_by_its_device(
    hass: HomeAssistant,
) -> None:
    """DL-246 clause 3: with nothing known, a device is a Room's and a service the Home's."""
    entry = MockConfigEntry(domain="synthetic_unknown")
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for name, kind, place in (
        ("box", None, "place"),
        ("cloud", dr.DeviceEntryType.SERVICE, "home"),
    ):
        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={("x", name)}, entry_type=kind
        )
        sensor = registry.async_get_or_create(
            "sensor", "synthetic_unknown", name, device_id=device.id
        )
        assert entity_place(hass, sensor) == place


@pytest.mark.parametrize(
    ("categories", "kind", "device", "marked", "place"),
    [
        (["garden_plants"], "hub", True, False, "place"),
        (["water.pools_spas"], "hub", True, False, "place"),
        (["water.meters_leak_detection"], "hub", True, False, "home"),
        (["computers_network.cloud_developer_tools"], "service", True, False, "home"),
        (["computers_network.printers"], "device", True, False, "place"),
        (["productivity_information"], "service", True, True, "person"),
        # MQTT's own type is a service; its devices are not.
        (["diy_makers"], "service", True, False, "place"),
        (["diy_makers"], "service", False, False, "home"),
        # Community integrations often have no category.
        ([], "hub", True, False, "place"),
        ([], "service", True, True, "home"),
        # A category added by a later Home Assistant.
        (["something_new.part"], "hub", True, False, "place"),
    ],
)
def test_the_category_suggests_a_place(
    categories: list[str], kind: str, device: bool, marked: bool, place: str
) -> None:
    """DL-246 clauses 1 to 3: something in no Area."""
    assert suggested_place(categories, kind, device=device, marked=marked) == place


def test_the_200_most_used_integrations_have_their_reviewed_place() -> None:
    """DL-246 clause 5: a change in Home Assistant's categories shows up here."""
    expected = {
        **dict.fromkeys(ROOM, "place"),
        **dict.fromkeys(HOME, "home"),
        **dict.fromkeys(PERSON, "person"),
    }
    assert len(expected) == 200
    found = {}
    for domain in expected:
        manifest = _manifest(domain)
        categories = manifest.get("categories", [])
        assert isinstance(categories, list)
        kind = str(manifest.get("integration_type", "hub"))
        found[domain] = suggested_place(categories, kind, device=True, marked=False)
    assert found == expected


def test_popular_community_integrations_all_have_a_place() -> None:
    """DL-246 clause 5: every one is placed; those that start in the wrong place are known."""
    found: dict[str, str] = {}
    for (category, kind), domains in COMMUNITY.items():
        assert not category or category.partition(".")[0] in CATEGORY_PLACES
        place = suggested_place([category] if category else [], kind, device=True, marked=False)
        found.update(dict.fromkeys(domains, place))
    assert len(found) == 123
    counts = {place: list(found.values()).count(place) for place in ("place", "home", "person")}
    assert counts == {"place": 110, "home": 10, "person": 3}
    # A device its integration marks as a service starts under the Home instead.
    assert suggested_place([], None, device=True, marked=True) == "home"
    assert {found[domain] for domain in COMMUNITY_STARTS_IN_ROOMS} == {"place"}


def test_every_home_assistant_category_is_mapped() -> None:
    """DL-246 clause 1: no shipped integration has a category this rule has not considered."""
    used = {
        str(category).partition(".")[0]
        for path in _COMPONENTS.glob("*/manifest.json")
        for category in json.loads(path.read_text(encoding="utf-8")).get("categories", [])
    }
    assert used <= set(CATEGORY_PLACES)
    assert used
