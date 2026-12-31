"""The Bluetooth proxies shown in a Place's Room Environment (DL-281). Synthetic data only."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import MERGED_ID_PREFIX
from custom_components.htbw.room_proxies import proxies_in

from .conftest import household_entry, merged_place_record, room_record

ADDRESS = "AA:BB:CC:00:00:01"


def _proxy(
    hass: HomeAssistant,
    address: str,
    name: str,
    *,
    area: str | None = None,
    provider_area: str | None = None,
    provider_disabled: bool = False,
) -> MockConfigEntry:
    """A proxy as Home Assistant keeps it: the provider's device and the Bluetooth one."""
    registry = dr.async_get(hass)
    provider = MockConfigEntry(
        domain="esphome",
        title=name,
        disabled_by=ConfigEntryDisabler.USER if provider_disabled else None,
    )
    provider.add_to_hass(hass)
    made = registry.async_get_or_create(
        config_entry_id=provider.entry_id, identifiers={("esphome", address)}, name=name
    )
    registry.async_update_device(made.id, area_id=provider_area)
    entry = MockConfigEntry(
        domain="bluetooth",
        unique_id=address,
        data={"source": address, "source_config_entry_id": provider.entry_id},
    )
    entry.add_to_hass(hass)
    device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        connections={(dr.CONNECTION_BLUETOOTH, address)},
        name=f"Bluetooth Proxy ({address})",
    )
    registry.async_update_device(device.id, area_id=area, via_device_id=made.id)
    return entry


@pytest.fixture
def scanners(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """Home Assistant's Bluetooth integration running, with these scanners connected."""
    connected: set[str] = set()
    fake = SimpleNamespace(
        async_scanner_by_source=lambda _hass, source: object() if source in connected else None
    )
    monkeypatch.setitem(sys.modules, "homeassistant.components.bluetooth", fake)
    monkeypatch.setattr("homeassistant.components.bluetooth", fake, raising=False)
    hass.config.components.add("bluetooth")
    return connected


async def test_a_home_without_bluetooth_has_nothing_to_show(hass: HomeAssistant) -> None:
    MockConfigEntry(domain="bluetooth", source=SOURCE_IGNORE).add_to_hass(hass)
    assert proxies_in(hass, {"den"}) is None


async def test_the_bluetooth_devices_area_comes_before_its_providers(
    hass: HomeAssistant, scanners: set[str]
) -> None:
    areas = ar.async_get(hass)
    den, office = areas.async_create("Den").id, areas.async_create("Office").id
    _proxy(hass, ADDRESS, "Moved proxy", area=den, provider_area=office)
    _proxy(hass, "AA:BB:CC:00:00:02", "Office proxy", provider_area=office)
    _proxy(hass, "AA:BB:CC:00:00:03", "Unplaced proxy")

    def names(area: str) -> list[str]:
        return [p["name"] for p in proxies_in(hass, {area}) or []]

    assert names(den) == ["Moved proxy"]
    assert names(office) == ["Office proxy"]
    assert proxies_in(hass, {"attic"}) == [], "the home has proxies; this Place has none"


async def test_whether_it_is_listening_not_connected_or_turned_off(
    hass: HomeAssistant, scanners: set[str]
) -> None:
    den = ar.async_get(hass).async_create("Den").id
    _proxy(hass, ADDRESS, "A", area=den)
    _proxy(hass, "AA:BB:CC:00:00:02", "B", area=den)
    _proxy(hass, "AA:BB:CC:00:00:03", "C", area=den, provider_disabled=True)
    scanners.add(ADDRESS)
    assert proxies_in(hass, {den}) == [
        {"name": "A", "status": "listening"},
        {"name": "B", "status": "not_connected"},
        {"name": "C", "status": "turned_off"},
    ]
    hass.config.components.remove("bluetooth")
    assert (proxies_in(hass, {den}) or [])[0]["status"] == "not_connected"


async def test_a_place_and_a_merged_place_show_their_proxies(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, scanners: set[str]
) -> None:
    areas = ar.async_get(hass)
    den, kitchen, dining = (areas.async_create(n).id for n in ("Den", "Kitchen", "Dining"))
    merged_id = f"{MERGED_ID_PREFIX}synthetic"
    joined = merged_place_record(merged_id, "Kitchen and Dining", [kitchen, dining])
    entry = household_entry(rooms=[room_record(den, "Den", []), joined])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)

    async def environment(place_id: str) -> dict[str, Any]:
        await client.send_json_auto_id({"type": "htbw/places/get", "area_id": place_id})
        result: dict[str, Any] = (await client.receive_json())["result"]
        return dict(result["environment"])

    assert "proxies" not in await environment(den)
    _proxy(hass, ADDRESS, "Dining proxy", area=dining)
    scanners.add(ADDRESS)
    assert (await environment(den))["proxies"] == []
    assert (await environment(merged_id))["proxies"] == [
        {"name": "Dining proxy", "status": "listening"}
    ]
