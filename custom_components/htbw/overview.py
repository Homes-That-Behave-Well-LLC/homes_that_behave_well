"""What a page's Overview may show of what is set up there (DL-273; #251, #248, #226).

The Overview is a dashboard: everything set up for the Home, a Place or a Person appears on
it, with its current details when the viewer may have them. **To view decides that**, by the
role first and then by how sure to be who asks:

- the viewer's role must be allowed to view the capability. On a Person's own page, for that
  Person and their caretaker, it is the Person's role that counts;
- a To view level of None, or a capability that doesn't confirm who asks, is open to every
  such viewer;
- any other level needs the viewer to be known. Somebody signed in to Home Assistant as a
  Person is; an account that is no Person, such as a wall tablet's, is not. What is a
  Person's own is only for them and the caretaker looking after their page, so nobody else is
  sure enough, administrators included.

Whatever the viewer may not have is named without its details ("private"), or left out where
the role can't view it at all. An administrator still sees the name of what is set up for the
Home or a Place, because they set it up. Home Assistant's own read permission applies too.

This module says which entities to show and nothing about their state: the panel reads that
from Home Assistant as the signed-in user. It stores nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .authorization import linked_person_id
from .capability_catalog import async_capability_names
from .function_permissions import OPERATION_VIEW, OPERATIONS, FunctionOutcome, evaluate_function
from .home_resources import NamedResources
from .models import HTBWConfigEntry
from .operational_trust_setup import subject_vocabulary
from .person_access import is_administrator
from .person_lifecycle import acts_as_caretaker, trust_content
from .person_setup import household_content
from .security_levels import (
    BAND_NONE,
    applicable_operations,
    entry_key,
    own_capability,
    required_level,
    split_level,
)

DETAILS_SHOWN = "shown"
DETAILS_PRIVATE = "private"
DETAILS_NOT_PERMITTED = "not_permitted"
# The capability has nothing to view, such as a wall panel: its name is all there is.
DETAILS_NONE = "none"

_PERSON = "person:"


def _resource(hass: HomeAssistant, user: User, identifier: str) -> dict[str, Any] | None:
    """One device or service to show; None when this account may not read it."""
    registry = er.async_get(hass)
    found = registry.entities.get_entry(identifier)
    entity_id = found.entity_id if found is not None else identifier
    if found is not None or "." in identifier:
        if not user.permissions.check_entity(entity_id, POLICY_READ):
            return None
        state = hass.states.get(entity_id)
        return {
            "entity_id": entity_id,
            "name": state.name if state else entity_id,
            "missing": state is None,
        }
    device = dr.async_get(hass).async_get(identifier)
    name = (device.name_by_user or device.name) if device is not None else None
    return {"entity_id": None, "name": name or "", "missing": device is None}


def _open_to_all(trust: Mapping[str, Any], group: NamedResources, owner: str) -> bool:
    """Whether viewing it asks nobody to be known: To view is None, or it doesn't confirm."""
    return all(
        split_level(
            required_level(
                trust,
                owner=owner,
                capability=group.capability,
                resource=resource,
                operation=OPERATION_VIEW,
            )
        )[0]
        == BAND_NONE
        for resource in group.resources
    )


def overview_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any]:
    """What is set up there, as this viewer may see it; ``items`` is None if unreadable.

    ``SecurityLevelError`` for a subject that is not the Home, a Place, a Person or Guest.
    """
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    if household is None or trust is None:
        return {"items": None}
    person_id = subject.removeprefix(_PERSON) if subject.startswith(_PERSON) else None
    viewer = linked_person_id(hass, user)
    # The Person themselves, or the caretaker looking after them, administrator or not.
    own = person_id is not None and (
        viewer == person_id or acts_as_caretaker(hass, entry, user, person_id)
    )
    try:
        owner, groups = subject_vocabulary(hass, entry, trust, subject)
        items = []
        for group in groups:
            # Energy, Room Posture and General Knowledge have a card of their own.
            if any(own_capability(resource) for resource in group.resources):
                continue
            viewable = OPERATION_VIEW in applicable_operations(group.capability)
            permitted = viewable and (
                evaluate_function(
                    household,
                    trust,
                    {group.capability: OPERATIONS},
                    resolved_person_id=person_id if own else viewer,
                    function=group.capability,
                    operation=OPERATION_VIEW,
                ).outcome
                is FunctionOutcome.ROLE_PERMITS
            )
            certain = own if person_id is not None else viewer is not None
            if not viewable:
                details = DETAILS_NONE
            elif not permitted:
                details = DETAILS_NOT_PERMITTED
            elif certain or _open_to_all(trust, group, owner):
                details = DETAILS_SHOWN
            else:
                details = DETAILS_PRIVATE
            if details == DETAILS_NOT_PERMITTED and (
                person_id is not None or not is_administrator(user)
            ):
                continue
            found = (
                [_resource(hass, user, resource) for resource in group.resources]
                if details in (DETAILS_SHOWN, DETAILS_NONE)
                else []
            )
            resources = [r for r in found if r is not None]
            if found and not resources:
                details = DETAILS_PRIVATE
            items.append(
                {
                    "key": entry_key(group),
                    "name": group.name,
                    "capability": group.capability,
                    "details": details,
                    "resources": resources,
                }
            )
    except ValueError:
        return {"items": None}
    return {"items": items}


async def async_overview_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any]:
    """``overview_view`` with Home Assistant's own name for each derived capability."""
    view = overview_view(hass, entry, user, subject)
    if view["items"]:
        view["capability_names"] = await async_capability_names(
            hass, sorted({item["capability"] for item in view["items"]})
        )
    return view
