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

import hashlib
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
_FINGERPRINT = f"{DOMAIN}_frontend_fingerprint"


def frontend_fingerprint(directory: Path) -> str:
    """Return a digest of every frontend file's path and content."""
    digest = hashlib.sha256()
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        digest.update(path.relative_to(directory).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def frontend_url(hass: HomeAssistant) -> str:
    """Return the fingerprinted URL that the panel's modules are served from."""
    return f"{STATIC_URL}/{hass.data[_FINGERPRINT]}"


async def async_register_static_frontend(hass: HomeAssistant) -> None:
    """Serve the panel's modules under a content fingerprint.

    Home Assistant's own frontend uses fingerprinted asset URLs. Static files carry no
    Cache-Control header, so a browser may reuse a cached module without asking. Only
    the panel's entry module is named in the panel config, and the modules it imports
    resolve relative to it. With the fingerprint in the path, every changed frontend gets
    new module URLs at the next Home Assistant start, and no stale module is reused.
    (Owner-observed defect, #226, 2026-12-11.)
    """
    if hass.data.get(_FINGERPRINT):
        return
    fingerprint = await hass.async_add_executor_job(frontend_fingerprint, FRONTEND_DIR)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"{STATIC_URL}/{fingerprint}", str(FRONTEND_DIR), cache_headers=False)]
    )
    hass.data[_FINGERPRINT] = fingerprint


async def async_register_panel(hass: HomeAssistant) -> None:
    """Add BehavesWell Core to Home Assistant's sidebar."""
    if frontend.async_panel_exists(hass, PANEL_URL_PATH):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{frontend_url(hass)}/{PANEL_MODULE}",
        embed_iframe=False,
        require_admin=False,
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    """Remove BehavesWell Core from Home Assistant's sidebar."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
