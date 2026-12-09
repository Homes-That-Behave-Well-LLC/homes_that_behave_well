"""Room Interaction defaults derived from Devices & Capabilities (#226; DL-167, DL-168, DL-169).

Devices & Capabilities is the single resource-commissioning interface. Room Interaction
never commissions a resource itself: a role's candidates are the Place's commissioned
resources that are **eligible for that role**, plus the role's existing records, which
were commissioned when the household saved them and are kept as they are.

Capability membership and role eligibility stay distinct. A resource is a candidate
for a role only when it is a member of the role's source family in this Place **and**
satisfies the role's own native rule (the field's domain, exactly as the Room form's
selectors declare it). Membership alone never makes something a candidate for another
role.

The confirmed default is the record marked ``is_default``; where no record is marked
and the function has exactly one participating record, that record is the default
(the legacy rule, which covers every Room saved before DL-169, including the Den).
Several unmarked records are never resolved by guessing. Nothing here infers a binding:
a default is written only when the household's save names it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import InteractionFunction, ParticipationState, ReferenceType
from .models import RoomInteractionFunctionAssignment
from .room_config import (
    CONF_INTERFACE,
    CONF_PHYSICAL_REMOTE,
    CONF_PHYSICAL_REMOTE_DEVICES,
    CONF_SPOKEN_RESPONSE_OUTPUT,
    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES,
    CONF_VOICE_INPUT,
    CONF_VOICE_INPUT_DEVICES,
    FIELD_REFERENCES,
)
from .vocabulary import VocabularyGroup

# A default choice: the record's (reference type, reference id), or None for an
# explicitly removed default.
DefaultChoice = tuple[ReferenceType, str] | None


class InteractionError(ValueError):
    """A Room Interaction write the household must correct; ``code`` names it."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Keep the problem code; the detail is for logs only, never shown."""
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


@dataclass(frozen=True, slots=True)
class RoleSource:
    """Where a role's candidates come from, and the role's own eligibility rule.

    ``capability``: the Devices & Capabilities family whose members may serve the
    role. ``entity_field``/``device_field``: the Room fields the role is stored in.
    ``domains``: the entity domains the role accepts (None: any member).
    """

    capability: str
    entity_field: str | None
    device_field: str | None
    domains: tuple[str, ...] | None


ROLE_SOURCES: dict[InteractionFunction, RoleSource] = {
    InteractionFunction.VOICE_INPUT: RoleSource(
        "voice_assistant", CONF_VOICE_INPUT, CONF_VOICE_INPUT_DEVICES, ("assist_satellite",)
    ),
    InteractionFunction.SPOKEN_RESPONSE_OUTPUT: RoleSource(
        "media", CONF_SPOKEN_RESPONSE_OUTPUT, CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES, ("media_player",)
    ),
    InteractionFunction.INTERFACE: RoleSource("interface", None, CONF_INTERFACE, None),
    InteractionFunction.PHYSICAL_REMOTE: RoleSource(
        "remote", CONF_PHYSICAL_REMOTE, CONF_PHYSICAL_REMOTE_DEVICES, ("remote",)
    ),
}


def _participating(
    assignments: Iterable[RoomInteractionFunctionAssignment], function: InteractionFunction
) -> list[RoomInteractionFunctionAssignment]:
    return [
        a
        for a in assignments
        if a.function is function and a.participation_state is ParticipationState.PARTICIPATING
    ]


def resolve_default(
    assignments: Iterable[RoomInteractionFunctionAssignment], function: InteractionFunction
) -> tuple[ReferenceType, str] | None:
    """The function's confirmed default across the given records, or None.

    One distinct marked reference is the default. With none marked, exactly one
    distinct participating reference is (the legacy rule). Anything else is None:
    the household chooses; nothing is guessed.
    """
    records = _participating(assignments, function)
    marked = {(a.reference_type, a.reference_id) for a in records if a.is_default}
    if len(marked) == 1:
        return next(iter(marked))
    if marked:
        return None
    distinct = {(a.reference_type, a.reference_id) for a in records}
    return next(iter(distinct)) if len(distinct) == 1 else None


def declined(
    assignments: Iterable[RoomInteractionFunctionAssignment], function: InteractionFunction
) -> bool:
    """True when the household removed the function's default and chose no other.

    A function with no participating record but a ``not_selected`` record was set
    up and then explicitly cleared: it needs attention, never a new proposal.
    """
    items = list(assignments)
    return not _participating(items, function) and any(
        a.function is function and a.participation_state is ParticipationState.NOT_SELECTED
        for a in items
    )


def role_eligible(hass: HomeAssistant, function: InteractionFunction, field: str, ref: str) -> bool:
    """The role's own native rule for one reference in one of its fields."""
    source = ROLE_SOURCES[function]
    if FIELD_REFERENCES[field][1] is ReferenceType.DEVICE_ID:
        if source.domains is None:
            return True
        registry = er.async_get(hass)
        return any(
            entry.domain in source.domains and entry.disabled_by is None
            for entry in er.async_entries_for_device(registry, ref)
        )
    return source.domains is None or ref.split(".", 1)[0] in source.domains


def commissioned_candidates(
    hass: HomeAssistant, groups: Iterable[VocabularyGroup]
) -> dict[str, list[str]]:
    """Each Room field's commissioned, role-eligible references from the groups.

    Entity members fill a role's entity field. A device family's members fill its
    device field. An entity member's device does not become a device candidate:
    the household commissioned the entity, not the device.
    """
    result: dict[str, list[str]] = {field: [] for field in FIELD_REFERENCES}
    for function, source in ROLE_SOURCES.items():
        for group in groups:
            if group.capability != source.capability:
                continue
            for field, members in (
                (source.entity_field, group.entity_ids),
                (source.device_field, group.device_ids),
            ):
                if field is None:
                    continue
                for ref in members:
                    if ref not in result[field] and role_eligible(hass, function, field, ref):
                        result[field].append(ref)
    return result


def _field_of(function: InteractionFunction, reference_type: ReferenceType) -> str:
    return next(
        field for field, pair in FIELD_REFERENCES.items() if pair == (function, reference_type)
    )


def validate_interaction(
    hass: HomeAssistant,
    stored: Iterable[RoomInteractionFunctionAssignment],
    selections: Mapping[str, list[str]],
    groups: Iterable[VocabularyGroup],
    raw_defaults: Any,
) -> dict[InteractionFunction, DefaultChoice]:
    """Enforce that Room Interaction commissions nothing itself, and parse defaults.

    A reference the Place has not stored before must be a commissioned, role-eligible
    member of the submitted groups. ``raw_defaults`` maps a function to
    ``{"field": ..., "id": ...}`` (the household's confirmed or chosen default) or to
    ``None`` (an explicit removal, which keeps the previous default among the
    selections so its record is retained as ``not_selected``). A named default must
    be among the function's submitted selections. Omitted functions keep their stored marks.
    """
    stored = list(stored)
    existing = {
        (field, a.reference_id)
        for a in stored
        for field, pair in FIELD_REFERENCES.items()
        if pair == (a.function, a.reference_type)
    }
    candidates = commissioned_candidates(hass, groups)
    for field, refs in selections.items():
        for ref in refs:
            if (field, ref) not in existing and ref not in candidates.get(field, []):
                raise InteractionError("not_commissioned", f"{field}:{ref}")
    if raw_defaults is None:
        return {}
    if not isinstance(raw_defaults, dict):
        raise InteractionError("invalid")
    defaults: dict[InteractionFunction, DefaultChoice] = {}
    for key, value in raw_defaults.items():
        try:
            function = InteractionFunction(key)
        except ValueError as err:
            raise InteractionError("invalid", str(key)) from err
        if value is None:
            previous = resolve_default(stored, function)
            if previous is None:
                raise InteractionError("no_default", function.value)
            # Kept, so the record becomes not_selected rather than disappearing.
            if previous[1] not in selections.get(_field_of(function, previous[0]), []):
                raise InteractionError("invalid", f"{function.value}:removed")
            defaults[function] = None
            continue
        if not isinstance(value, dict):
            raise InteractionError("invalid", function.value)
        name, chosen = value.get("field"), value.get("id")
        if not isinstance(name, str) or not isinstance(chosen, str) or name not in FIELD_REFERENCES:
            raise InteractionError("invalid", function.value)
        field_function, reference_type = FIELD_REFERENCES[name]
        if field_function is not function or chosen not in selections.get(name, []):
            raise InteractionError("invalid", f"{function.value}:{name}")
        defaults[function] = (reference_type, chosen)
    return defaults


def apply_defaults(
    holders_assignments: list[list[RoomInteractionFunctionAssignment]],
    previous: Iterable[RoomInteractionFunctionAssignment],
    defaults: Mapping[InteractionFunction, DefaultChoice],
) -> list[list[RoomInteractionFunctionAssignment]]:
    """Apply the household's default choices to each holder's planned records.

    A chosen default is marked on every record of that reference (one reference may
    be stored by several holders of a Merged Place) and unmarked elsewhere for the
    function. An explicit removal makes the previous default's records
    ``not_selected`` (kept, never deleted) and clears every mark for the function,
    so the function needs a replacement and is never silently re-proposed.
    """
    previous_defaults = {
        function: resolve_default(previous, function) for function in InteractionFunction
    }
    now = datetime.now(UTC).isoformat()
    result: list[list[RoomInteractionFunctionAssignment]] = []
    for records in holders_assignments:
        updated: list[RoomInteractionFunctionAssignment] = []
        for a in records:
            if a.function not in defaults or (
                a.participation_state is not ParticipationState.PARTICIPATING
            ):
                updated.append(a)
                continue
            choice = defaults[a.function]
            key = (a.reference_type, a.reference_id)
            if choice is None:
                if key == previous_defaults[a.function]:
                    a = replace(
                        a,
                        participation_state=ParticipationState.NOT_SELECTED,
                        is_default=False,
                        updated_at=now,
                    )
                elif a.is_default:
                    a = replace(a, is_default=False)
            elif a.is_default != (key == choice):
                a = replace(a, is_default=key == choice)
            updated.append(a)
        result.append(updated)
    return result


def interaction_detail(
    assignments: Iterable[RoomInteractionFunctionAssignment],
) -> dict[str, dict[str, Any]]:
    """Per function: the stored records' marks, resolved default, and declined state."""
    items = list(assignments)
    detail: dict[str, dict[str, Any]] = {}
    for function in InteractionFunction:
        default = resolve_default(items, function)
        detail[function.value] = {
            "default": (
                {"reference_type": default[0].value, "reference_id": default[1]}
                if default
                else None
            ),
            "marked": any(a.is_default for a in _participating(items, function)),
            "declined": declined(items, function),
        }
    return detail
