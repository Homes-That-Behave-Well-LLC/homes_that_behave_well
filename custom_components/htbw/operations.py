"""Governed operation mapping for mixed Lighting vocabulary groups (DL-164).

A household vocabulary group may mix dimmable lights with on/off-only members (a
smart plug powering a lamp). The Owner fixed how one request applies to every member;
this module is that mapping, as a pure function, so it is explicit and testable and
never improvised at runtime:

| Request        | Light with brightness        | On/off-only member |
|----------------|------------------------------|--------------------|
| On             | ``light.turn_on``            | turn on            |
| Off            | ``light.turn_off``           | turn off           |
| Level 1-100 %  | ``light.turn_on`` at level   | turn on            |
| Level 0 %      | ``light.turn_off``           | turn off           |

"On" passes no level, so a generic activation preserves the household's existing
accepted state (DL-69). A member Home Assistant reports no operation for (missing or
unavailable integration) is skipped and reported, never guessed at. The mapping is
Lighting-only: no other capability family borrows the on/off fallback.

Nothing here calls a service. Execution, authorization (Operational Trust) and the
result report belong to the future Concierge runtime, not Slice 2.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .vocabulary import OPERATION_BRIGHTNESS, OPERATION_ON_OFF

RequestKind = Literal["on", "off", "level"]


class OperationError(ValueError):
    """A request the mapping does not define; ``code`` names the problem."""

    def __init__(self, code: str) -> None:
        """Keep the problem code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class LightingRequest:
    """What was asked of the group: on, off, or a level from 0 to 100 percent."""

    kind: RequestKind
    percent: int | None = None


@dataclass(frozen=True, slots=True)
class PlannedCall:
    """One member's mapped action: a Home Assistant service and its data."""

    entity_id: str
    domain: str
    service: str
    data: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class LightingPlan:
    """Every member's mapped action, and the members skipped for want of an operation."""

    calls: tuple[PlannedCall, ...]
    skipped: tuple[str, ...]


def _validate(request: LightingRequest) -> None:
    if request.kind not in ("on", "off", "level"):
        raise OperationError("unknown_request")
    if request.kind == "level":
        percent = request.percent
        if isinstance(percent, bool) or not isinstance(percent, int) or not 0 <= percent <= 100:
            raise OperationError("invalid_level")
    elif request.percent is not None:
        raise OperationError("invalid_level")


def plan_lighting(
    request: LightingRequest, members: Sequence[tuple[str, Sequence[str]]]
) -> LightingPlan:
    """Map one request onto each ``(entity_id, supported operations)`` member."""
    _validate(request)
    turn_on = request.kind == "on" or (request.kind == "level" and request.percent != 0)
    calls: list[PlannedCall] = []
    skipped: list[str] = []
    for entity_id, operations in members:
        domain = entity_id.split(".", 1)[0]
        if OPERATION_ON_OFF not in operations or domain not in ("light", "switch"):
            skipped.append(entity_id)
            continue
        if not turn_on:
            calls.append(PlannedCall(entity_id, domain, "turn_off"))
        elif request.kind == "level" and OPERATION_BRIGHTNESS in operations:
            calls.append(
                PlannedCall(entity_id, domain, "turn_on", {"brightness_pct": request.percent})
            )
        else:
            calls.append(PlannedCall(entity_id, domain, "turn_on"))
    return LightingPlan(calls=tuple(calls), skipped=tuple(skipped))
