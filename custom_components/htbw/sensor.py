"""Each Asset's status as a Home Assistant sensor (DL-331)."""

from __future__ import annotations

from datetime import date
from typing import Any, override

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoredExtraData, RestoreEntity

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
    """Add a status, the next care date and the day it is expected back for every Asset."""
    watch: AssetWatch = entry.runtime_data.asset_watch
    async_follow_assets(
        entry,
        async_add_entities,
        lambda one: [
            AssetStatusSensor(watch, one),
            AssetNextCare(watch, one),
            AssetExpectedBack(watch, one),
        ],
    )


class AssetStatusSensor(AssetEntity, RestoreEntity, SensorEntity):
    """Green, yellow or red; unknown without what it takes to tell."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """Offer the three colors."""
        super().__init__(watch, asset_id, "asset_status")
        self._attr_options = [one.value for one in Status if one is not Status.UNKNOWN]

    @override
    async def async_added_to_hass(self) -> None:
        """Take back the strain from before a restart."""
        await super().async_added_to_hass()
        if (kept := await self.async_get_last_extra_data()) is not None:
            self._watch.restore(self._asset_id, kept.as_dict().get("wear"))

    @property
    @override
    def extra_restore_state_data(self) -> RestoredExtraData:
        """The strain so far, which Home Assistant keeps."""
        return RestoredExtraData({"wear": self._watch.kept(self._asset_id)})

    @property
    @override
    def native_value(self) -> str | None:
        """The color."""
        found = self.found
        return None if found is None or found.status is Status.UNKNOWN else found.status.value

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Which readings it comes from, and the most strained one in percent."""
        found = self.found
        return None if found is None else {"because": found.because, "strain": found.strain}


class AssetNextCare(AssetEntity, SensorEntity):
    """The day its next care is due; unknown while nobody said when (DL-334)."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """One for each Asset."""
        super().__init__(watch, asset_id, "asset_next_care")

    @property
    @override
    def native_value(self) -> date | None:
        """The earliest day, also when it has passed."""
        return next((one.due for one in self.duties if one.due is not None), None)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """What is due then."""
        return {"care": next((one.name for one in self.duties if one.due is not None), None)}


class AssetExpectedBack(AssetEntity, SensorEntity):
    """The day it is expected back while it is checked out, also once that has passed (DL-336)."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """One for each Asset."""
        super().__init__(watch, asset_id, "asset_expected_back")

    @property
    @override
    def native_value(self) -> date | None:
        """Unknown while it isn't checked out, or nobody said when."""
        return self.away.expected if self.away is not None else None
