"""Saving what a Person chose on their Device Trackers card (WP-21, WP-23; DL-271, DL-287).

What each tracker is called, whether it may help recognize the Person and how reliable it is
are saved together with the card's Save button: all of it, or nothing.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .assist_pin import tracker_names
from .consent import ConsentError
from .const import STORE_TRUST
from .models import HTBWConfigEntry
from .person_lifecycle import trust_content
from .person_setup import household_content
from .tracker_evidence import ERR_NOT_SAVED, ERR_STORE, tracker_choice


async def async_save_trackers(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    changes: Sequence[Mapping[str, Any]],
) -> None:
    """Save these changes in one write; each has ``entity_id``, and ``name``, ``reliability``.

    Raises ``ConsentError`` or ``PersonSetupError``, having changed nothing.
    """
    at = dt_util.utcnow().isoformat()
    steps = [
        tracker_choice(hass, entry, user, person_id, c["entity_id"], c["reliability"], at)
        for c in changes
        if "reliability" in c
    ]
    if names := {c["entity_id"]: c["name"] for c in changes if "name" in c}:
        steps.append(tracker_names(hass, entry, user, person_id, names))
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None or household_content(entry) is None:
        raise ConsentError(ERR_STORE)

    def _change(content: dict[str, Any]) -> None:
        for step in steps:
            step(content)

    try:
        result = await stores.async_commit(STORE_TRUST, _change)
    except ValueError as err:
        raise ConsentError(ERR_STORE) from err
    if not result.verified:
        raise ConsentError(ERR_NOT_SAVED)
