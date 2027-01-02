"""Authorization primitives for the BehavesWell Core application (Issue #226).

Home Assistant authenticates every panel request; this module decides what an
authenticated user may do with BehavesWell Core subjects. It is enforced in backend
operations, never by panel visibility (decision-ledger note *HTBW application
experience mechanism Owner direction (#226)*, item 4).

- A household user is an authenticated, active, non-system Home Assistant user.
  Websocket commands enforce this with Home Assistant's own
  ``ws_require_user(allow_system_user=False)``.
- The relationship between a user and a Person is ``self`` only when the Person is
  linked to that user. Acting for another Person needs a DL-57 Delegated Access Grant
  for one capability and operation, held in ``htbw.trust`` (``delegated_access.py``) and
  evaluated with the caretaker relationship it rests on by
  ``person_lifecycle.delegated_authority`` (DL-233). There is no general proxy status,
  and administrator status never establishes authority.

Home Assistant People stay authoritative (DL-31): Persons are read from their native
``person`` entities and never copied.
"""

from __future__ import annotations

from enum import StrEnum

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant, State

PERSON_DOMAIN = "person"
ATTR_PERSON_ID = "id"
ATTR_USER_ID = "user_id"


class SubjectRelationship(StrEnum):
    """How an authenticated user relates to a Person subject."""

    SELF = "self"
    NONE = "none"
    PROXY_NOT_ESTABLISHED = "proxy_not_established"


def _person_states(hass: HomeAssistant) -> list[State]:
    return hass.states.async_all(PERSON_DOMAIN)


def linked_person_id(hass: HomeAssistant, user: User) -> str | None:
    """Return the ID of the Person linked to this user, if exactly one is linked."""
    matches = [
        state.attributes.get(ATTR_PERSON_ID)
        for state in _person_states(hass)
        if state.attributes.get(ATTR_USER_ID) == user.id
    ]
    if len(matches) != 1 or not isinstance(matches[0], str):
        return None
    return matches[0]


def is_household_user(user: User) -> bool:
    """An authenticated, active, non-system Home Assistant user."""
    return user.is_active and not user.system_generated


def subject_relationship(hass: HomeAssistant, user: User, person_id: str) -> SubjectRelationship:
    """``SELF`` only when the Person is linked to this household user; otherwise ``NONE``."""
    if not is_household_user(user):
        return SubjectRelationship.NONE
    for state in _person_states(hass):
        if state.attributes.get(ATTR_PERSON_ID) == person_id:
            if state.attributes.get(ATTR_USER_ID) == user.id:
                return SubjectRelationship.SELF
            return SubjectRelationship.NONE
    return SubjectRelationship.NONE


def proxy_authority(hass: HomeAssistant, user: User, person_id: str) -> SubjectRelationship:
    """General proxy authority over another Person: never established (fails closed).

    DL-57 authority exists only per capability and operation, through a Delegated Access
    Grant (DL-233; ``person_lifecycle.delegated_authority``). Nothing holds authority over
    a Person in general, and no user, administrator or not, is a proxy by status.
    """
    return SubjectRelationship.PROXY_NOT_ESTABLISHED


def user_name(hass: HomeAssistant, user_id: str) -> str | None:
    """The Person a user is linked to, by name; None without one."""
    return next(
        (s.name for s in _person_states(hass) if s.attributes.get(ATTR_USER_ID) == user_id), None
    )


def linked_name(hass: HomeAssistant, person_id: str) -> str | None:
    """What Home Assistant calls a Person now; None if there is no such Person."""
    return next(
        (s.name for s in _person_states(hass) if s.attributes.get(ATTR_PERSON_ID) == person_id),
        None,
    )
