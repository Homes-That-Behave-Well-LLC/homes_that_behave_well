"""What names BehavesWell's own tools to an AI agent (WP-60; DL-287). Used by ``assist_tools``."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm

from .const import DOMAIN

API_ID = DOMAIN
# What an AI agent says when nothing here does what was asked. Never said to anybody: an agent may
# repeat it from earlier in the conversation without calling the tool again.
NOT_AVAILABLE = "NOT_AVAILABLE"

HOME_INSTRUCTIONS = (
    "You answer for BehavesWell Core, which looks after this home. For anything about the "
    "home, its rooms, devices or belongings, use the BehavesWell tools and say only what they "
    "return; never guess. Call a tool again for every request, also when the same was asked "
    "before: earlier answers are out of date. When a tool refuses, repeat its refusal and offer "
    "nothing else. When no tool does what was asked about the home, call htbw__not_available and "
    f"answer only {NOT_AVAILABLE}. Answer general questions yourself, briefly."
)


def registered(hass: HomeAssistant) -> bool:
    """Whether Home Assistant knows BehavesWell's tools now."""
    return any(api.id == API_ID for api in llm.async_get_apis(hass))
