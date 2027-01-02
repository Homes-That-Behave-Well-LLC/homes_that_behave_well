"""The tracker on an Asset: where the thing is now (DL-158, DL-327; WP-50).

An Asset may have one tracker that says which Room it is in, such as a Bluetooth tag, and a
tracker is on one Asset at most. Only trackers on things are offered: never one on a Person, nor
another report of a device that is on one. The Asset keeps the tracker's registry identifier, so
renaming it changes nothing. Where it is, is read live and never saved (DL-46).

A tracker that is later put on a Person stays on the record but says nothing here: where a
Person's devices are is theirs.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.const import STATE_HOME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er

from .assets import Asset, assets
from .assist_requests import native_name, shared_trackers
from .tracker_evidence import current_room, device_group

WHERE_ROOM = "room"
WHERE_HOME = "home"
WHERE_UNKNOWN = "unknown"


def _device(hass: HomeAssistant, tracker: er.RegistryEntry) -> str:
    """What stands for the thing itself: several integrations can report one tag."""
    return device_group(hass, tracker) or tracker.id


def asset_tracker(hass: HomeAssistant, asset: Asset) -> er.RegistryEntry | None:
    """Its tracker while that may say where it is; None without one, or when it can't."""
    if asset.tracker_id is None:
        return None
    tracker = er.async_get(hass).entities.get_entry(asset.tracker_id)
    if tracker is None or tracker.disabled_by is not None:
        return None
    wanted = _device(hass, tracker)
    return tracker if any(_device(hass, t) == wanted for t in shared_trackers(hass)) else None


def _taken(hass: HomeAssistant, content: Mapping[str, Any], except_for: str | None) -> set[str]:
    """The devices whose tracker is on an Asset, other than the one named."""
    registry = er.async_get(hass)
    return {
        _device(hass, tracker)
        for asset in assets(content).values()
        if asset.asset_id != except_for
        and asset.tracker_id is not None
        and (tracker := registry.entities.get_entry(asset.tracker_id)) is not None
    }


def free_trackers(
    hass: HomeAssistant, content: Mapping[str, Any], asset_id: str | None
) -> dict[str, er.RegistryEntry]:
    """Those this Asset may have: on no Person and on no other Asset."""
    taken = _taken(hass, content, asset_id)
    return {t.id: t for t in shared_trackers(hass) if _device(hass, t) not in taken}


def unattached_trackers(hass: HomeAssistant, content: Mapping[str, Any]) -> list[er.RegistryEntry]:
    """Trackers on things that are no Asset; an Asset's own permissions are for its tracker."""
    return list(free_trackers(hass, content, None).values())


def tracker_view(hass: HomeAssistant, asset: Asset) -> dict[str, Any] | None:
    """What its page says: which tracker, and the Room it is in now."""
    if asset.tracker_id is None:
        return None
    registered = er.async_get(hass).entities.get_entry(asset.tracker_id)
    tracker = asset_tracker(hass, asset)
    view: dict[str, Any] = {
        "tracker_id": asset.tracker_id,
        # A name that is now a Person's device isn't told either.
        "name": native_name(hass, tracker) if tracker is not None else None,
        "missing": registered is None,
        "where": WHERE_UNKNOWN,
        "area_id": None,
        "area": None,
    }
    if tracker is None:
        return view
    room = current_room(hass, tracker)
    if room is not None and (area := ar.async_get(hass).async_get_area(room)) is not None:
        return view | {"where": WHERE_ROOM, "area_id": area.id, "area": area.name}
    state = hass.states.get(tracker.entity_id)
    return view | {"where": WHERE_HOME} if state and state.state == STATE_HOME else view


def tracker_choices(
    hass: HomeAssistant, content: Mapping[str, Any], asset_id: str
) -> list[dict[str, Any]]:
    """What the page offers, each with the Room it is in now, to tell them apart."""
    registry = ar.async_get(hass)
    offered = []
    for tracker in free_trackers(hass, content, asset_id).values():
        room = current_room(hass, tracker)
        area = registry.async_get_area(room) if room is not None else None
        offered.append(
            {
                "tracker_id": tracker.id,
                "name": native_name(hass, tracker) or tracker.entity_id,
                "area": area.name if area is not None else None,
            }
        )
    return sorted(offered, key=lambda one: str(one["name"]).casefold())
