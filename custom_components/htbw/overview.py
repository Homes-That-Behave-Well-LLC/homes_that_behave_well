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
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .activity import async_activity_view
from .asset_records import asset_of
from .assist_setup import assist_view
from .authorization import linked_person_id
from .capability_catalog import async_capability_names
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    OPERATIONS,
    FunctionOutcome,
    evaluate_function,
)
from .home_resources import NamedResources, ai_source_view
from .household_energy import FUNCTION_HOUSEHOLD_ENERGY, energy_view
from .models import HTBWConfigEntry
from .operational_trust_setup import GENERAL_KNOWLEDGE, subject_vocabulary
from .person_access import is_administrator
from .person_lifecycle import acts_as_caretaker, trust_content
from .person_setup import household_content
from .posture_control import participating_places
from .room_postures import active_postures
from .security_levels import (
    BAND_NONE,
    OWNER_HOME,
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
    view = {"entity_id": None, "name": name or "", "missing": device is None}
    # An Asset has its own page to open (DL-322).
    asset_id = asset_of(device) if device is not None else None
    return view | ({"asset_id": asset_id} if asset_id is not None else {})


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


def _energy(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, details: str
) -> dict[str, Any]:
    """The home's meters, each with the statistic the panel reads as this user."""
    meters: list[dict[str, Any]] = []
    if details == DETAILS_SHOWN:
        meters = [
            meter
            for meter in energy_view(hass, entry.runtime_data.energy, statistics=True)["meters"]
            if not valid_entity_id(meter["statistic"])
            or user.permissions.check_entity(meter["statistic"], POLICY_READ)
        ]
    return {"details": details if meters or details != DETAILS_SHOWN else DETAILS_PRIVATE} | {
        "meters": meters
    }


def _home(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    energy: dict[str, Any] | None,
) -> dict[str, Any]:
    """What else is set up for the entire home: its meters, AI source and Room Postures.

    The AI source is named for administrators and for whoever may ask it something.
    """
    asks = is_administrator(user) or (
        evaluate_function(
            household,
            trust,
            {GENERAL_KNOWLEDGE: OPERATIONS},
            resolved_person_id=linked_person_id(hass, user),
            function=GENERAL_KNOWLEDGE,
            operation=OPERATION_CONTROL,
        ).outcome
        is FunctionOutcome.ROLE_PERMITS
    )
    source = ai_source_view(hass, household)
    chosen = [c for c in source["choices"] if asks and c["id"] in source["chosen"]]
    postures = active_postures(household) if participating_places(entry) else []
    return {
        "energy": energy,
        "ai_source": (
            {k: chosen[0][k] for k in ("name", "available")}
            | {"web_search": source["web_search"] if chosen[0]["web_search"] else None}
            if chosen
            else None
        ),
        "assist": assist_view(hass, entry, user),
        "postures": [
            {
                "posture_id": p.posture_id,
                "name": p.name,
                "default_name": None if p.name else p.shown_name,
            }
            for p in postures
        ],
    }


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
        energy = None
        for group in groups:
            # Room Posture and General Knowledge have a card of their own; so has energy, by
            # the same rule.
            own_card = {own_capability(resource) for resource in group.resources} - {None}
            if own_card and own_card != {FUNCTION_HOUSEHOLD_ENERGY}:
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
            if own_card:
                energy = _energy(hass, entry, user, details)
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
        if subject != OWNER_HOME:
            return {"items": items}
        return {"items": items, "home": _home(hass, entry, user, household, trust, energy)}
    except ValueError:
        return {"items": None}


async def async_overview_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any]:
    """``overview_view`` with its activity, and Home Assistant's names for derived capabilities."""
    view = overview_view(hass, entry, user, subject)
    view["activity"] = await async_activity_view(hass, entry, user, subject)
    named = {item["capability"] for item in view["items"] or []}
    for item in (view["activity"] or {}).get("items") or []:
        named.update(item["capabilities"])
    if named:
        view["capability_names"] = await async_capability_names(hass, sorted(named))
    return view
