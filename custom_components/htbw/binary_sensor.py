"""Whether each Asset is at risk, as a Home Assistant problem (AC-04; DL-331)."""

from __future__ import annotations

from typing import Any, override

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .asset_duty import Condition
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
    """Add At risk, Care due and Checked out for every Asset."""
    watch: AssetWatch = entry.runtime_data.asset_watch
    async_follow_assets(
        entry,
        async_add_entities,
        lambda one: [
            AssetAtRisk(watch, one),
            AssetCareDue(watch, one),
            AssetCheckedOut(watch, one),
        ],
    )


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


class AssetCareDue(AssetEntity, BinarySensorEntity):
    """On while any care duty is due or overdue; unknown when nobody said when (DL-334)."""

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """One for each Asset."""
        super().__init__(watch, asset_id, "asset_care_due")

    def _names(self, *conditions: Condition) -> list[str]:
        return [one.name for one in self.duties if one.condition in conditions]

    @property
    @override
    def is_on(self) -> bool | None:
        """Whether something is due; its absence is only known for duties that have a day."""
        if self._names(Condition.DUE, Condition.OVERDUE):
            return True
        return False if self._names(Condition.MET) else None

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Which duties."""
        return {
            "due": self._names(Condition.DUE),
            "overdue": self._names(Condition.OVERDUE),
        }


class AssetCheckedOut(AssetEntity, BinarySensorEntity):
    """On from its check-out to its check-in; off never says that it is here (DL-336)."""

    def __init__(self, watch: AssetWatch, asset_id: str) -> None:
        """One for each Asset."""
        super().__init__(watch, asset_id, "asset_checked_out")

    @property
    @override
    def is_on(self) -> bool:
        """Whether somebody else answers for it now. Who that is stays on its page."""
        return self.away is not None
