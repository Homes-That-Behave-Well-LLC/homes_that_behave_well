"""Room Interaction, derived from Devices & Capabilities (#226; DL-169, DL-171).

Devices & Capabilities is the sole commissioning authority (DL-171). Room Interaction
never commissions a resource and never discovers one: a role's candidates are the
Place's commissioned resources that are **eligible for that role**. A stored Room
record that no group commissions is historical configuration and is never a candidate.

Capability membership and role eligibility stay distinct. A resource is a candidate
for a role only when it is a member of the role's source family in this Place **and**
satisfies the role's own native rule (the field's domain, exactly as the Room form's
selectors declare it).

Zero candidates: nothing in use. One: that one, with no confirmation and no record.
Several: the household's selection, stored as the ``is_default`` marker on the existing
atomic record (DL-169), when it is still a candidate; otherwise the household chooses.
Nothing is guessed, and a marker on a reference that is no longer commissioned is
cleared when the vocabulary is saved.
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
    CONF_MUSIC,
    CONF_MUSIC_DEVICES,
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
# One reference, several used together (DL-308), or an explicit removal.
Reference = tuple[ReferenceType, str]
DefaultChoice = Reference | frozenset[Reference] | None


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
    InteractionFunction.MUSIC: RoleSource(
        "media", CONF_MUSIC, CONF_MUSIC_DEVICES, ("media_player",)
    ),
    InteractionFunction.INTERFACE: RoleSource("interface", None, CONF_INTERFACE, None),
    InteractionFunction.PHYSICAL_REMOTE: RoleSource(
        "remote", CONF_PHYSICAL_REMOTE, CONF_PHYSICAL_REMOTE_DEVICES, ("remote",)
    ),
}

# The roles whose candidates one Room may use together (DL-308).
TOGETHER_ROLES = (InteractionFunction.SPOKEN_RESPONSE_OUTPUT, InteractionFunction.MUSIC)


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
    groups = list(groups)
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
        if value == {"together": True} and function in TOGETHER_ROLES:
            members = role_candidates(hass, function, groups)
            if len(members) < 2 or any(ref not in selections.get(n, []) for n, ref in members):
                raise InteractionError("invalid", f"{function.value}:together")
            defaults[function] = frozenset((FIELD_REFERENCES[n][1], ref) for n, ref in members)
            continue
        name, chosen = value.get("field"), value.get("id")
        if not isinstance(name, str) or not isinstance(chosen, str) or name not in FIELD_REFERENCES:
            raise InteractionError("invalid", function.value)
        field_function, reference_type = FIELD_REFERENCES[name]
        if field_function is not function or chosen not in selections.get(name, []):
            raise InteractionError("invalid", f"{function.value}:{name}")
        # A selection is made only among commissioned candidates (DL-171): a stored record
        # no group commissions is never selected, so the save never claims a marker it
        # would clear.
        if (name, chosen) not in role_candidates(hass, function, groups):
            raise InteractionError("not_commissioned", f"{function.value}:{chosen}")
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
            else:
                chosen = key in choice if isinstance(choice, frozenset) else key == choice
                if a.is_default != chosen:
                    a = replace(a, is_default=chosen)
            updated.append(a)
        result.append(updated)
    return result


# A role's projection: its commissioned candidates, as (Room field, reference id).
Candidate = tuple[str, str]


def role_candidates(
    hass: HomeAssistant, function: InteractionFunction, groups: Iterable[VocabularyGroup]
) -> list[Candidate]:
    """The role's candidates: commissioned, role-eligible members only (DL-171).

    Devices & Capabilities is the sole commissioning authority. A stored Room record
    that no group commissions is never a candidate, however it was saved.
    """
    source = ROLE_SOURCES[function]
    found = commissioned_candidates(hass, groups)
    return [
        (field, ref)
        for field in (source.entity_field, source.device_field)
        if field is not None
        for ref in found[field]
    ]


def project_role(
    hass: HomeAssistant,
    function: InteractionFunction,
    groups: Iterable[VocabularyGroup],
    assignments: Iterable[RoomInteractionFunctionAssignment],
) -> tuple[list[Candidate], Candidate | None]:
    """A role's candidates and the one in use (DL-171 zero / one / several).

    None: nothing. One: that one, with no confirmation and no record needed. Several:
    the household's explicit selection (the ``is_default`` marker) when it is still a
    candidate; otherwise none, and the household chooses. An unmarked legacy record is
    history, not a selection, so it never picks among candidates.
    """
    candidates = role_candidates(hass, function, groups)
    if len(candidates) == 1:
        return candidates, candidates[0]
    marked = {
        (_field_of(function, a.reference_type), a.reference_id)
        for a in _participating(assignments, function)
        if a.is_default
    } & set(candidates)
    if len(marked) == 1:
        return candidates, next(iter(marked))
    return candidates, None


def role_together(
    hass: HomeAssistant,
    function: InteractionFunction,
    groups: Iterable[VocabularyGroup],
    assignments: Iterable[RoomInteractionFunctionAssignment],
) -> list[Candidate]:
    """The candidates one Room uses together (DL-308); empty while it uses one, or none.

    Several marks in one Room's own records are that choice. Across the Rooms of a Merged
    Place they are only each Room's own, so this is asked for one Room at a time.
    """
    marked = {
        (_field_of(function, a.reference_type), a.reference_id)
        for a in _participating(assignments, function)
        if a.is_default
    }
    found = [c for c in role_candidates(hass, function, groups) if c in marked]
    return found if len(found) > 1 else []


def role_follows(
    hass: HomeAssistant,
    function: InteractionFunction,
    groups: Iterable[VocabularyGroup],
    assignments: Iterable[RoomInteractionFunctionAssignment],
) -> bool:
    """Whether music uses the speaker for spoken answers: none of several is chosen for it."""
    if function is not InteractionFunction.MUSIC:
        return False
    groups, assignments = list(groups), list(assignments)
    candidates, selected = project_role(hass, function, groups, assignments)
    return (
        len(candidates) > 1
        and selected is None
        and not role_together(hass, function, groups, assignments)
    )


def clear_stale_defaults(
    hass: HomeAssistant,
    holders_assignments: list[list[RoomInteractionFunctionAssignment]],
    groups: Iterable[VocabularyGroup],
) -> list[list[RoomInteractionFunctionAssignment]]:
    """Unmark every selection whose reference is no longer commissioned for its role.

    Only the marker is cleared (DL-171 §12). The record itself, and its participation,
    are historical Room configuration that other consumers may still read, so they
    are kept exactly as stored.
    """
    groups = list(groups)
    valid = {function: set(role_candidates(hass, function, groups)) for function in ROLE_SOURCES}
    return [
        [
            replace(a, is_default=False)
            if a.is_default
            and (_field_of(a.function, a.reference_type), a.reference_id) not in valid[a.function]
            else a
            for a in records
        ]
        for records in holders_assignments
    ]
