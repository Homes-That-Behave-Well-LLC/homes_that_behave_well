"""New capabilities are found by BehavesWell itself and wait for a review (DL-272).

Once Home Assistant has started, and again whenever its integrations, entities or devices
change, the capability catalog's record is brought up to date
(``role_settings.async_reconcile_catalog``). What is new is only marked for review: it is
offered nowhere and permits nothing until an administrator chooses where it belongs or accepts
what BehavesWell suggests. This module grants nothing and changes no choice.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from homeassistant.const import EVENT_COMPONENT_LOADED
from homeassistant.core import CALLBACK_TYPE, Event, HassJob, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started

from .models import HTBWConfigEntry
from .person_lifecycle import ACTOR_BEHAVESWELL
from .role_settings import SettingsError, async_reconcile_catalog

_LOGGER = logging.getLogger(__name__)

# Integrations add their entities one after another: they are recorded together.
SETTLE_SECONDS = 10


@callback
def async_track_new_capabilities(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Keep the catalog's record current while this entry is loaded."""
    pending: CALLBACK_TYPE | None = None

    async def _reconcile(_now: datetime) -> None:
        nonlocal pending
        pending = None
        try:
            await async_reconcile_catalog(hass, entry, actor=ACTOR_BEHAVESWELL, only_changes=True)
        except SettingsError as err:
            # Nothing is permitted meanwhile; the next change or a Refresh tries again.
            _LOGGER.warning("The capability list could not be brought up to date: %s", err.code)

    job = HassJob(_reconcile, "htbw capability review", cancel_on_shutdown=True)

    @callback
    def _cancel() -> None:
        nonlocal pending
        if pending is not None:
            pending()
            pending = None

    @callback
    def _schedule(_event: Event[Any] | None = None) -> None:
        nonlocal pending
        _cancel()
        pending = async_call_later(hass, SETTLE_SECONDS, job)

    @callback
    def _started(_hass: HomeAssistant) -> None:
        _schedule()
        entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _schedule))
        entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _schedule))
        entry.async_on_unload(hass.bus.async_listen(EVENT_COMPONENT_LOADED, _schedule))

    entry.async_on_unload(_cancel)
    entry.async_on_unload(async_at_started(hass, _started))
