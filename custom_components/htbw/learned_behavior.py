"""Learned behavior, by capability: on or off, and how long a level must hold (DL-248, DL-251).

Kept in ``htbw.household``. It is not a permission: it gives nobody access and takes none
away. Only a capability with a level that is learned has it, and it starts on, at 2 minutes.

.. code-block:: text

    htbw.household: {"learned_behavior": {"media": {
        "on": true, "minutes": 2, "changed": {"at": "<iso>", "actor": "<user id>"}}}}
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

SECTION_LEARNED_BEHAVIOR = "learned_behavior"
# The capabilities with a level BehavesWell learns now: a Room's speakers, and each light.
LEARNS = ("media", "lighting")
MINUTES_MIN = 1
MINUTES_MAX = 60


@dataclass(frozen=True, slots=True)
class Learning:
    """One capability's choice; the defaults are what it starts with."""

    on: bool = True
    minutes: int = 2


def _valid(on: Any, minutes: Any) -> bool:
    return (
        isinstance(on, bool)
        and isinstance(minutes, int)
        and not isinstance(minutes, bool)
        and MINUTES_MIN <= minutes <= MINUTES_MAX
    )


def learned_behavior(household: Mapping[str, Any]) -> dict[str, Learning]:
    """Every capability that learns, with its choice. ``ValueError`` if unreadable."""
    section = household.get(SECTION_LEARNED_BEHAVIOR, {})
    if not isinstance(section, dict):
        raise ValueError("Malformed learned behavior")
    result = {}
    for capability in LEARNS:
        raw = section.get(capability)
        if raw is None:
            result[capability] = Learning()
        elif isinstance(raw, dict) and _valid(raw.get("on"), raw.get("minutes")):
            result[capability] = Learning(raw["on"], raw["minutes"])
        else:
            raise ValueError("Malformed learned behavior")
    return result


def learning_for(household: Mapping[str, Any] | None, capability: str) -> timedelta | None:
    """How long a level must hold; None while nothing is learned, or that can't be read."""
    if household is None:
        return None
    try:
        learning = learned_behavior(household).get(capability)
    except ValueError:
        return None
    return timedelta(minutes=learning.minutes) if learning is not None and learning.on else None


def apply_learning(
    content: dict[str, Any], *, changes: Mapping[str, Mapping[str, Any]], actor: str, at: str
) -> None:
    """Save the household's choices. ``ValueError`` for one that is not valid."""
    learned_behavior(content)  # Malformed choices are never changed in part.
    for capability, choice in changes.items():
        if (
            capability not in LEARNS
            or set(choice) != {"on", "minutes"}
            or not _valid(choice["on"], choice["minutes"])
        ):
            raise ValueError("Invalid learned behavior")
        content.setdefault(SECTION_LEARNED_BEHAVIOR, {})[capability] = {
            **choice,
            "changed": {"at": at, "actor": actor},
        }
