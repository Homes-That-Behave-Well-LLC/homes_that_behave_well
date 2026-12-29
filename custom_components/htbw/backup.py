"""Home Assistant's backup hooks (DL-190; WP-24, #251).

Home Assistant makes and restores the backup. BehavesWell Core only marks its trust records
while they are copied, so that records carrying the mark at a later start are known to have
been restored. A failing hook would fail the household's backup, so neither ever raises.
"""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .restore_check import RestoreCheck

_LOGGER = logging.getLogger(__name__)


def _checks(hass: HomeAssistant) -> list[RestoreCheck]:
    return [
        check
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        if (check := entry.runtime_data.restore) is not None
    ]


async def async_pre_backup(hass: HomeAssistant) -> None:
    """Prepare for a backup."""
    try:
        for check in _checks(hass):
            await check.async_backup_started()
    except Exception:
        _LOGGER.exception("BehavesWell Core could not prepare its records for a backup")


async def async_post_backup(hass: HomeAssistant) -> None:
    """Resume after a backup."""
    try:
        for check in _checks(hass):
            await check.async_backup_finished()
    except Exception:
        _LOGGER.exception("BehavesWell Core could not resume after a backup")
