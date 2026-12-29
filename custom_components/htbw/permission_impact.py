"""Permission Change Impact Review (WP-24; DL-239 clause 8; BW-REQ-2343).

Before a role, permission, eligibility or Minor change, or ignoring a capability (DL-247),
removes access somebody has now, this module says who loses what, and the change is refused
until an administrator confirms exactly that. The review carries a digest of what was shown;
if what would be lost has changed by the time it is confirmed, the new review is shown instead.

It compares the configuration as it is with a copy the change was applied to, so every kind of
change is judged by its effect. Counted for each Person, and for the Guest role when nobody is
identified:

- each capability they lose viewing or control of, if Home Assistant has it now or they have
  something of their own set up for it;
- what they set up that stops being used: connections, which stay connected (DL-242), and
  their conversation agent, which is removed while the Persona is kept (DL-243);
- each Person they stop having caretaker standing for (DL-237).

It grants and removes nothing itself.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant

from .capability_catalog import async_capability_names
from .concierge_profiles import KEY_GUEST, agents, person_key
from .function_permissions import OPERATION_CONTROL, OPERATIONS, function_permissions
from .household_roles import GUEST_ROLE, caretaker_eligible_roles, role_registry
from .models import HTBWConfigEntry
from .person_connections import CONNECTION_KINDS, connections
from .person_setup import NO_SETUP, inactive_reason, people_setup, relationships
from .placement import PLACE_IGNORE, placements

FUNCTION_AI_CONVERSATION = "ai_conversation"


class AccessReviewRequired(Exception):
    """The change removes access and has not been confirmed; ``review`` says what it removes."""

    def __init__(self, review: dict[str, Any]) -> None:
        """Keep the review."""
        super().__init__("access_review")
        self.review = review


def _role_access(
    household: Mapping[str, Any], trust: Mapping[str, Any]
) -> dict[str, dict[str, set[str]]]:
    """What each active role is permitted, by capability; availability is not considered."""
    access: dict[str, dict[str, set[str]]] = {
        role.role_id: {} for role in role_registry(household).values() if role.active
    }
    chosen = placements(household)
    for function, held in function_permissions(trust).items():
        if chosen.get(function) == PLACE_IGNORE:
            continue
        for operation in OPERATIONS:
            for role_id in held.roles(operation):
                if role_id in access:
                    access[role_id].setdefault(function, set()).add(operation)
    return access


def _cared_for(household: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, set[str]]:
    """Whom each Person has caretaker standing for."""
    setups = people_setup(household)
    eligible = caretaker_eligible_roles(household)
    result: dict[str, set[str]] = {}
    for relationship in relationships(household):
        if (
            relationship.active
            and relationship.for_person
            and inactive_reason(relationship, setups, names.__contains__, eligible) is None
        ):
            result.setdefault(relationship.caretaker_id, set()).add(relationship.subject_id)
    return result


def affected(
    before: tuple[Mapping[str, Any], Mapping[str, Any]],
    after: tuple[Mapping[str, Any], Mapping[str, Any]],
    catalog: Mapping[str, Any],
    names: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Everybody who loses something, each as ``(household, trust)`` content compared.

    Raises ``ValueError`` if anything stored is malformed: nothing is guessed.
    """
    access_before, access_after = _role_access(*before), _role_access(*after)
    setups_before, setups_after = people_setup(before[0]), people_setup(after[0])
    cared_before, cared_after = _cared_for(before[0], names), _cared_for(after[0], names)
    with_agent = agents(before[0])
    held: dict[str, set[str]] = {}
    for connection in connections(before[1]):
        if connection.active:
            held.setdefault(connection.person_id, set()).add(connection.kind)
    result = []
    for person_id in [None, *sorted(names)]:
        if person_id is None:
            role_before = role_after = GUEST_ROLE
            key, kinds, dropped = KEY_GUEST, set[str](), set[str]()
        else:
            role_before = setups_before.get(person_id, NO_SETUP).effective_role
            role_after = setups_after.get(person_id, NO_SETUP).effective_role
            key, kinds = person_key(person_id), held.get(person_id, set())
            dropped = cared_before.get(person_id, set()) - cared_after.get(person_id, set())
        could, can = access_before.get(role_before, {}), access_after.get(role_after, {})
        own = {CONNECTION_KINDS[kind] for kind in kinds}
        if key in with_agent:
            own.add(FUNCTION_AI_CONVERSATION)
        lost = {}
        for function, operations in could.items():
            usable = set(OPERATIONS) if function in own else set(catalog.get(function, ()))
            if gone := (operations - can.get(function, set())) & usable:
                lost[function] = [op for op in OPERATIONS if op in gone]
        if not lost and not dropped:
            continue
        result.append(
            {
                "person_id": person_id,
                "capabilities": [{"function": f, "lost": lost[f]} for f in sorted(lost)],
                "connections": [
                    kind
                    for kind, function in CONNECTION_KINDS.items()
                    if kind in kinds and function in lost and not can.get(function)
                ],
                "agent": key in with_agent
                and OPERATION_CONTROL in lost.get(FUNCTION_AI_CONVERSATION, []),
                "caretaker_for": sorted(dropped),
            }
        )
    return result


async def async_require_confirmation(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    before: tuple[Mapping[str, Any], Mapping[str, Any]],
    after: tuple[Mapping[str, Any], Mapping[str, Any]],
    confirmed: str | None,
) -> None:
    """Raise ``AccessReviewRequired`` unless nothing is lost or exactly this was confirmed."""
    # Imported here: both import person_lifecycle, which uses this module.
    from .people import person_names  # noqa: PLC0415
    from .posture_control import household_catalog  # noqa: PLC0415

    names = person_names(hass)
    people = affected(before, after, household_catalog(entry), names)
    if not people:
        return
    digest = hashlib.sha256(json.dumps(people, sort_keys=True).encode()).hexdigest()
    if confirmed == digest:
        return
    functions = sorted({c["function"] for p in people for c in p["capabilities"]})
    labels = await async_capability_names(hass, functions)
    for person in people:
        person["name"] = names.get(person["person_id"])
        person["caretaker_for"] = [names[pid] for pid in person["caretaker_for"]]
        for capability in person["capabilities"]:
            if capability["function"] in labels:
                capability["name"] = labels[capability["function"]]
    raise AccessReviewRequired({"digest": digest, "people": people})
