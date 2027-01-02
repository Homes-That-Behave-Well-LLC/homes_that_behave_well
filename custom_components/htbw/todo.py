"""The care that is due for the home's Assets, as a Home Assistant to-do list (DL-117; DL-334).

It shows what its Assets' pages say and is never a second list of its own: a duty is on it while
it is due, and ticking one records on the Asset that somebody says it was done. Whoever uses this
Home Assistant can see the list, so it names only the Asset and the duty.
"""

from __future__ import annotations

from typing import override

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .asset_duty import Condition
from .asset_records import async_save_asset
from .asset_status import AssetWatch
from .assets import AssetError
from .const import DOMAIN
from .models import HTBWConfigEntry

PARALLEL_UPDATES = 1
_SHOWN = (Condition.DUE, Condition.OVERDUE)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: HTBWConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the one list."""
    async_add_entities([AssetCareList(entry)])


class AssetCareList(TodoListEntity):
    """What is due now, soonest first."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "asset_care"
    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    def __init__(self, entry: HTBWConfigEntry) -> None:
        """One for the home."""
        self._entry = entry
        self._watch: AssetWatch = entry.runtime_data.asset_watch
        self._attr_unique_id = f"{entry.entry_id}_asset_care"

    @override
    async def async_added_to_hass(self) -> None:
        """Follow the watch."""
        await super().async_added_to_hass()
        self.async_on_remove(self._watch.async_listen(self.async_write_ha_state))

    @property
    @override
    def todo_items(self) -> list[TodoItem]:
        """Each duty that is due or overdue."""
        due = [
            (one.due, name, asset_id, one)
            for asset_id, (name, duties) in self._watch.care.items()
            for one in duties
            if one.condition in _SHOWN
        ]
        return [
            TodoItem(
                uid=f"{asset_id}/{one.duty_id}",
                summary=f"{name}: {one.name}",
                status=TodoItemStatus.NEEDS_ACTION,
                due=day,
            )
            for day, name, asset_id, one in sorted(due, key=lambda row: (str(row[0]), row[1]))
        ]

    @override
    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Take a tick as somebody saying that it was done today; nothing else can be changed."""
        asset_id, _, duty_id = (item.uid or "").partition("/")
        user_id = self._context.user_id if self._context else None
        user = await self.hass.auth.async_get_user(user_id) if user_id else None
        if item.status != TodoItemStatus.COMPLETED:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="care_only_done"
            )
        if user is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="care_who")
        visit = {"duty": duty_id, "date": dt_util.now().date().isoformat()}
        try:
            await async_save_asset(self.hass, self._entry, user, asset_id, {"visit": visit})
        except AssetError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="care_not_saved"
            ) from err
