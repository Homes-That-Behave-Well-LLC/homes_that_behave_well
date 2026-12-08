"""Websocket commands for the BehavesWell Core application panel (Issue #226).

Every command requires a household user (authenticated, active, non-system), which
Home Assistant's ``ws_require_user(allow_system_user=False)`` enforces. Results are
minimized (Owner decision O3): never another user's Home Assistant user ID, secrets,
credentials, storage paths or privileged configuration.
"""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration

from .authorization import linked_person_id
from .const import DOMAIN

COMMAND_APP_INFO = "htbw/app/info"


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the panel's websocket commands (once per Home Assistant instance)."""
    websocket_api.async_register_command(hass, ws_app_info)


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
