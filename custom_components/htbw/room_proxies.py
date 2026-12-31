"""The Bluetooth proxies Home Assistant has in a Place, shown and nothing else (#247; DL-281).

Home Assistant's Bluetooth integration keeps one entry and one device for every proxy and
adapter, whichever integration provides it, so nothing here depends on a brand or on the
integration that works out Rooms.

- **Area:** the Bluetooth device's own, else its provider's. Bermuda reads them in that order,
  so this is the Area such an integration goes by.
- **For people to see only.** A probable Room still comes only from a reading that names the
  tracker's own Room, never from the Area of a proxy (DL-271).
"""

from __future__ import annotations

from collections.abc import Set
from typing import Any

from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr

BLUETOOTH = "bluetooth"

LISTENING = "listening"
NOT_CONNECTED = "not_connected"
TURNED_OFF = "turned_off"


@callback
def _listening(hass: HomeAssistant, source: str | None) -> bool:
    """Whether Home Assistant has this proxy's scanner now."""
    if source is None or BLUETOOTH not in hass.config.components:
        return False
    # Imported only where Bluetooth runs: its libraries are not installed in every home.
    from homeassistant.components import bluetooth  # noqa: PLC0415

    return bluetooth.async_scanner_by_source(hass, source) is not None


@callback
def _status(
    hass: HomeAssistant,
    entry: ConfigEntry,
    device: dr.DeviceEntry,
    provider: Any,
) -> str:
    provider_entry = hass.config_entries.async_get_entry(
        str(entry.data.get("source_config_entry_id"))
    )
    if any(part is not None and part.disabled_by for part in (entry, device, provider)) or (
        provider_entry is not None and provider_entry.disabled_by
    ):
        return TURNED_OFF
    return LISTENING if _listening(hass, entry.unique_id) else NOT_CONNECTED


@callback
def proxies_in(hass: HomeAssistant, area_ids: Set[str]) -> list[dict[str, Any]] | None:
    """The Bluetooth proxies and adapters in these Areas, by name; None if the home has none."""
    registry = dr.async_get(hass)
    found: list[dict[str, Any]] = []
    any_proxy = False
    for entry in hass.config_entries.async_entries(BLUETOOTH):
        if entry.source == SOURCE_IGNORE:
            continue
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
            any_proxy = True
            provider = registry.async_get(device.via_device_id) if device.via_device_id else None
            area_id = dr.async_get_effective_area_id(hass, device) or (
                dr.async_get_effective_area_id(hass, provider) if provider else None
            )
            if area_id not in area_ids:
                continue
            named = provider or device
            found.append(
                {
                    "name": named.name_by_user or named.name or entry.title,
                    "status": _status(hass, entry, device, provider),
                }
            )
    if not any_proxy:
        return None
    return sorted(found, key=lambda proxy: str(proxy["name"]).casefold())
