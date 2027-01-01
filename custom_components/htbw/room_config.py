"""Room configuration selectors and validation used by Places (Issue #226).

The native selectors (spec SS18) and the assignment rules every Places write uses.
Persistence is the Place record in ``htbw.household`` (WP-13, ``storage.py``);
nothing here stores anything.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import Any

from homeassistant.helpers import selector

from .const import InteractionFunction, ParticipationState, ReferenceType
from .models import RoomInteractionFunctionAssignment

CONF_VOICE_INPUT = InteractionFunction.VOICE_INPUT.value
CONF_SPOKEN_RESPONSE_OUTPUT = InteractionFunction.SPOKEN_RESPONSE_OUTPUT.value
CONF_MUSIC = InteractionFunction.MUSIC.value
CONF_INTERFACE = InteractionFunction.INTERFACE.value
CONF_PHYSICAL_REMOTE = InteractionFunction.PHYSICAL_REMOTE.value
CONF_VOICE_INPUT_DEVICES = "voice_input_devices"
CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES = "spoken_response_output_devices"
CONF_MUSIC_DEVICES = "music_devices"
CONF_PHYSICAL_REMOTE_DEVICES = "physical_remote_devices"

FIELD_REFERENCES: dict[str, tuple[InteractionFunction, ReferenceType]] = {
    CONF_VOICE_INPUT: (InteractionFunction.VOICE_INPUT, ReferenceType.ENTITY_ID),
    CONF_SPOKEN_RESPONSE_OUTPUT: (
        InteractionFunction.SPOKEN_RESPONSE_OUTPUT,
        ReferenceType.ENTITY_ID,
    ),
    CONF_MUSIC: (InteractionFunction.MUSIC, ReferenceType.ENTITY_ID),
    CONF_INTERFACE: (InteractionFunction.INTERFACE, ReferenceType.DEVICE_ID),
    CONF_PHYSICAL_REMOTE: (InteractionFunction.PHYSICAL_REMOTE, ReferenceType.ENTITY_ID),
    CONF_VOICE_INPUT_DEVICES: (InteractionFunction.VOICE_INPUT, ReferenceType.DEVICE_ID),
    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES: (
        InteractionFunction.SPOKEN_RESPONSE_OUTPUT,
        ReferenceType.DEVICE_ID,
    ),
    CONF_MUSIC_DEVICES: (InteractionFunction.MUSIC, ReferenceType.DEVICE_ID),
    CONF_PHYSICAL_REMOTE_DEVICES: (InteractionFunction.PHYSICAL_REMOTE, ReferenceType.DEVICE_ID),
}

# Entity domains each entity field accepts (None: any domain), exactly as the flow's
# selectors declare them (spec SS18 native selectors).
FIELD_DOMAINS: dict[str, tuple[str, ...] | None] = {
    CONF_VOICE_INPUT: None,
    CONF_SPOKEN_RESPONSE_OUTPUT: ("media_player",),
    CONF_MUSIC: ("media_player",),
    CONF_PHYSICAL_REMOTE: ("remote", "event", "button"),
}


def field_selector(field: str) -> selector.EntitySelector | selector.DeviceSelector:
    """The native selector for one Room field: the same object the flow renders."""
    function, reference_type = FIELD_REFERENCES[field]
    if reference_type is ReferenceType.DEVICE_ID:
        return selector.DeviceSelector(selector.DeviceSelectorConfig(multiple=True))
    domains = FIELD_DOMAINS[field]
    if domains is None:
        return selector.EntitySelector(selector.EntitySelectorConfig(multiple=True))
    domain: str | list[str] = domains[0] if len(domains) == 1 else list(domains)
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain, multiple=True))


def validate_selections(selections: dict[str, Any]) -> dict[str, list[str]]:
    """Validate selections with the flow's own selectors; unknown fields are refused.

    Raises ``probatio.Invalid`` (from the selector) or ``ValueError``.
    """
    unknown = set(selections) - set(FIELD_REFERENCES)
    if unknown:
        raise ValueError(f"Unknown Room fields: {sorted(unknown)}")
    validated: dict[str, list[str]] = {}
    for field, value in selections.items():
        result = field_selector(field)(value)
        validated[field] = [result] if isinstance(result, str) else list(result)
    return validated


def assignments_from_selections(
    room_id: str,
    user_input: dict[str, Any],
    current: list[RoomInteractionFunctionAssignment] | None = None,
) -> list[RoomInteractionFunctionAssignment]:
    """Build assignment records from selector output.

    Only functions the resident actually selected a reference for become
    records -- an omitted/cleared function is simply absent, never a
    silently-inferred assignment (spec SS5 "no silent assignment"; SS6).
    """
    previous: dict[
        tuple[InteractionFunction, ReferenceType, str], list[RoomInteractionFunctionAssignment]
    ] = defaultdict(list)
    for assignment in current or []:
        previous[(assignment.function, assignment.reference_type, assignment.reference_id)].append(
            assignment
        )
    assignments: list[RoomInteractionFunctionAssignment] = []
    selected: set[tuple[InteractionFunction, ReferenceType, str]] = set()
    for field, (function, reference_type) in FIELD_REFERENCES.items():
        for reference_id in dict.fromkeys(user_input.get(field, [])):
            key = (function, reference_type, reference_id)
            selected.add(key)
            old_records = previous.get(key, [])
            assignment = RoomInteractionFunctionAssignment(
                room_id=room_id,
                function=function,
                reference_type=reference_type,
                reference_id=reference_id,
            )
            if old_records:
                assignments.extend(
                    old
                    if old.participation_state is ParticipationState.PARTICIPATING
                    else replace(assignment, assigned_at=old.assigned_at)
                    for old in old_records
                )
            else:
                assignments.append(assignment)
    assignments.extend(
        a
        for a in current or []
        if a.participation_state is not ParticipationState.PARTICIPATING
        and (a.function, a.reference_type, a.reference_id) not in selected
    )
    return assignments


def current_by_field(
    assignments: list[RoomInteractionFunctionAssignment],
) -> dict[str, list[str]]:
    """The participating references of each field, as the forms pre-fill them."""
    return {
        field: [
            a.reference_id
            for a in assignments
            if a.function is function
            and a.reference_type is reference_type
            and a.participation_state is ParticipationState.PARTICIPATING
        ]
        for field, (function, reference_type) in FIELD_REFERENCES.items()
    }


def unsupported_assignments(
    assignments: list[RoomInteractionFunctionAssignment],
) -> bool:
    """True when a participating record uses a (function, reference type) no form edits."""
    supported = set(FIELD_REFERENCES.values())
    return any(
        a.participation_state is ParticipationState.PARTICIPATING
        and (a.function, a.reference_type) not in supported
        for a in assignments
    )
