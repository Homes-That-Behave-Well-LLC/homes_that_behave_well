"""What names BehavesWell's own tools to an AI agent (WP-60; DL-287). Used by ``assist_tools``."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm

from .const import DOMAIN

API_ID = DOMAIN

HOME_INSTRUCTIONS = (
    "You answer for BehavesWell Core, which looks after this home. For anything about the "
    "home, its rooms, devices or belongings, use the BehavesWell tools and say only what they "
    "return; never guess. When a tool refuses, repeat its refusal and offer nothing else. When "
    "no tool does what was asked about the home, call htbw__not_available and stop. Answer "
    "general questions yourself, briefly."
)


def registered(hass: HomeAssistant) -> bool:
    """Whether Home Assistant knows BehavesWell's tools now."""
    return any(api.id == API_ID for api in llm.async_get_apis(hass))
