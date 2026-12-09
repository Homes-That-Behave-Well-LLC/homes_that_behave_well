"""Websocket commands for the BehavesWell Core application panel (Issue #226).

Every command requires a household user (authenticated, active, non-system), which
Home Assistant's ``ws_require_user(allow_system_user=False)`` enforces. Writes also
require an administrator (``require_admin``), as Home Assistant requires for config
subentry flows. Results are minimized (Owner decision O3): never another user's Home
Assistant user ID, secrets, credentials, storage paths or privileged configuration.

Native Areas are never created here: the panel calls Home Assistant's own
``config/area_registry/create`` (DL-149 Tier 1). There are no delete commands; Rooms
are removed only where they are today, and native records never by BehavesWell Core.
"""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.loader import async_get_integration

from .authorization import linked_person_id
from .const import CONF_ROOM_ID, DOMAIN, SUBENTRY_TYPE_ROOM
from .room_config import assignments_from_selections, unsupported_assignments, validate_selections
from .storage import load_assignments, room_subentry_data
from .subjects import get_place, household_entry, list_places, room_for_area

COMMAND_APP_INFO = "htbw/app/info"
COMMAND_PLACES_LIST = "htbw/places/list"
COMMAND_PLACES_GET = "htbw/places/get"
COMMAND_ROOMS_CREATE = "htbw/rooms/create"
COMMAND_ROOMS_UPDATE = "htbw/rooms/update"

ERR_NOT_LOADED = "not_loaded"
ERR_NOT_FOUND = "not_found"
ERR_ALREADY_CONFIGURED = "already_configured"
ERR_INVALID_FORMAT = "invalid_format"
ERR_UNSUPPORTED_REFERENCE_TYPE = "unsupported_reference_type"
ERR_UNREADABLE_ROOM = "unreadable_room"

_ROOM_WRITE_SCHEMA: dict[Any, Any] = {
    probatio.Required("area_id"): str,
    probatio.Optional("selections", default=dict): {str: [str]},
}


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the panel's websocket commands (once per Home Assistant instance)."""
    for handler in (ws_app_info, ws_places_list, ws_places_get, ws_rooms_create, ws_rooms_update):
        websocket_api.async_register_command(hass, handler)


async def async_integration_version(hass: HomeAssistant) -> str:
    """The installed BehavesWell Core version, from the manifest."""
    integration = await async_get_integration(hass, DOMAIN)
    return str(integration.version)


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_APP_INFO})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_app_info(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the version, the caller's admin status, and the caller's own Person."""
    user = connection.user
    connection.send_result(
        msg["id"],
        {
            "version": await async_integration_version(hass),
            "is_admin": user.is_admin,
            "person_id": linked_person_id(hass, user),
        },
    )


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_PLACES_LIST})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_places_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every native Area, with its Room status (household users)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(msg["id"], list_places(hass, entry))


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_PLACES_GET, probatio.Required("area_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_places_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One Place; administrators also receive its references and edit candidates."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    place = get_place(hass, entry, msg["area_id"], is_admin=connection.user.is_admin)
    if place is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Place")
        return
    connection.send_result(msg["id"], place)


def _validated(
    connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> dict[str, list[str]] | None:
    try:
        return validate_selections(msg["selections"])
    except (probatio.Invalid, ValueError) as err:
        connection.send_error(msg["id"], ERR_INVALID_FORMAT, str(err))
        return None


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ROOMS_CREATE, **_ROOM_WRITE_SCHEMA}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@callback
def ws_rooms_create(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Make an existing Area a Room: the Add Room subentry, built the same way.

    Synchronous from check to write, so two requests cannot both create the Room.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    area_id = msg["area_id"]
    area = ar.async_get(hass).async_get_area(area_id)
    if area is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Area")
        return
    if room_for_area(entry, area_id) is not None:
        connection.send_error(msg["id"], ERR_ALREADY_CONFIGURED, "This Area is already a Room")
        return
    if (selections := _validated(connection, msg)) is None:
        return
    assignments = assignments_from_selections(area_id, selections)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=room_subentry_data(area_id, assignments),  # type: ignore[arg-type]
            subentry_type=SUBENTRY_TYPE_ROOM,
            title=area.name,
            unique_id=area_id,
        ),
    )
    connection.send_result(msg["id"], {"area_id": area_id})


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ROOMS_UPDATE, **_ROOM_WRITE_SCHEMA}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@callback
def ws_rooms_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change an existing Room's assignments: the Reconfigure Room write, unchanged."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    area_id = msg["area_id"]
    subentry = room_for_area(entry, area_id)
    if subentry is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Room")
        return
    try:
        current = load_assignments(subentry)
    except KeyError, TypeError, ValueError:
        connection.send_error(msg["id"], ERR_UNREADABLE_ROOM, "The Room's stored data is invalid")
        return
    if unsupported_assignments(current):
        connection.send_error(
            msg["id"], ERR_UNSUPPORTED_REFERENCE_TYPE, "The Room has an unsupported reference"
        )
        return
    if (selections := _validated(connection, msg)) is None:
        return
    room_id = str(subentry.data[CONF_ROOM_ID])
    assignments = assignments_from_selections(room_id, selections, current)
    hass.config_entries.async_update_subentry(
        entry, subentry, data=room_subentry_data(room_id, assignments)
    )
    connection.send_result(msg["id"], {"area_id": area_id})
