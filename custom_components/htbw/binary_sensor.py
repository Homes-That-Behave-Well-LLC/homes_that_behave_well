"""Whether each Asset is at risk, as a Home Assistant problem (AC-04; DL-331)."""

from __future__ import annotations

from typing import Any, override

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .asset_entity import AssetEntity, async_follow_assets
from .asset_status import AssetWatch
from .asset_strain import Status
from .models import HTBWConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: HTBWConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add At risk for every Asset."""
    watch: AssetWatch = entry.runtime_data.asset_watch
    async_follow_assets(entry, async_add_entities, lambda one: [AssetAtRisk(watch, one)])


class AssetAtRisk(AssetEntity, BinarySensorEntity):
    """On only for red; unknown when the status is."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """One for each Asset."""
        super().__init__(watch, asset_id, "asset_at_risk")

    @property
    @override
    def is_on(self) -> bool | None:
        """Whether it is red."""
        found = self.found
        return None if found is None or found.status is Status.UNKNOWN else self._red

    @property
    def _red(self) -> bool:
        found = self.found
        return found is not None and found.status is Status.RED

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Which readings put it at risk."""
        found = self.found
        return {"because": found.because if found is not None and self._red else []}
