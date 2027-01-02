"""What an Asset's own entities share (DL-331)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import override

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .asset_custody import Away
from .asset_duty import Duty
from .asset_status import AssetStatus, AssetWatch
from .const import DOMAIN
from .models import HTBWConfigEntry


class AssetEntity(Entity):
    """One fact about one Asset, on the device BehavesWell made for it."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, watch: AssetWatch, asset_id: str, key: str) -> None:
        """Belong to the Asset's device; its identifier never changes."""
        self._watch = watch
        self._asset_id = asset_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{asset_id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, asset_id)})

    @property
    def found(self) -> AssetStatus | None:
        """Its status now; None while it can't be read."""
        return self._watch.found.get(self._asset_id)

    @property
    def duties(self) -> list[Duty]:
        """Its care duties as they stand today, the soonest first."""
        return self._watch.care.get(self._asset_id, ("", []))[1]

    @property
    def away(self) -> Away | None:
        """Since when it is checked out; None while it isn't."""
        return self._watch.away.get(self._asset_id)

    @property
    @override
    def available(self) -> bool:
        """Unavailable only while the household's Assets can't be read."""
        return self.found is not None

    @override
    async def async_added_to_hass(self) -> None:
        """Follow the watch."""
        await super().async_added_to_hass()
        self.async_on_remove(self._watch.async_listen(self.async_write_ha_state))


@callback
def async_follow_assets(
    entry: HTBWConfigEntry,
    add: AddConfigEntryEntitiesCallback,
    make: Callable[[str], Iterable[AssetEntity]],
) -> None:
    """Add an Asset's entities now, and those of each Asset added later.

    Home Assistant removes them with the Asset's device.
    """
    watch: AssetWatch = entry.runtime_data.asset_watch
    known: set[str] = set()

    @callback
    def _add() -> None:
        current = set(watch.found)
        new = current - known
        known.intersection_update(current)
        known.update(new)
        if new:
            add([entity for asset_id in sorted(new) for entity in make(asset_id)])

    _add()
    entry.async_on_unload(watch.async_listen(_add))
