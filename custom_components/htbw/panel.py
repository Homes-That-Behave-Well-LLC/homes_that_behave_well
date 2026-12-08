"""The BehavesWell Core application panel (Issue #226).

A native Home Assistant custom panel registered through ``panel_custom``, the
mechanism DL-149 §8a identifies for Tier 1 native provisioning and the decision-ledger
note *HTBW application experience mechanism Owner direction (#226)* selects. Home
Assistant's sidebar stays visible and unchanged; BehavesWell Core is one entry in it
(Owner navigation decision, 2026-12-08). The panel is not an iframe, so it keeps the
authenticated ``hass`` connection.

The static frontend is registered once per Home Assistant instance. The panel is
registered by the household entry and removed when that entry unloads, so a reload
re-registers it without duplication.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

FRONTEND_DIR = Path(__file__).parent / "frontend"
STATIC_URL = "/htbw_static"
PANEL_URL_PATH = "htbw"
PANEL_TITLE = "BehavesWell Core"
PANEL_ICON = "mdi:layers-triple"
PANEL_ELEMENT = "htbw-panel"
PANEL_MODULE = "htbw-panel.js"
_STATIC_REGISTERED = f"{DOMAIN}_static_registered"


async def async_register_static_frontend(hass: HomeAssistant) -> None:
    """Serve the panel's modules. Revalidated on load, so an update is never stale."""
    if hass.data.get(_STATIC_REGISTERED):
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
    )
    hass.data[_STATIC_REGISTERED] = True


async def async_register_panel(hass: HomeAssistant, version: str) -> None:
    """Add BehavesWell Core to Home Assistant's sidebar."""
    if frontend.async_panel_exists(hass, PANEL_URL_PATH):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/{PANEL_MODULE}?v={version}",
        embed_iframe=False,
        require_admin=False,
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    """Remove BehavesWell Core from Home Assistant's sidebar."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
