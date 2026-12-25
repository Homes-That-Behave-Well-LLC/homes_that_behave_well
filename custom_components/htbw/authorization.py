"""Authorization primitives for the BehavesWell Core application (Issue #226).

Home Assistant authenticates every panel request; this module decides what an
authenticated user may do with BehavesWell Core subjects. It is enforced in backend
operations, never by panel visibility (decision-ledger note *HTBW application
experience mechanism Owner direction (#226)*, item 4).

- A household user is an authenticated, active, non-system Home Assistant user.
  Websocket commands enforce this with Home Assistant's own
  ``ws_require_user(allow_system_user=False)``.
- The relationship between a user and a Person is ``self`` only when the Person is
  linked to that user. Proxy authority needs a DL-57 Delegated Access Grant, and no
  grant mechanism exists, so it is never established: it fails closed, and
  administrator status never establishes it.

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


def voice_identity_grant(
    hass: HomeAssistant, caretaker_id: str, subject_id: str, operation: str
) -> str | None:
    """The DL-57 Delegated Access Grant for one Voice Identity operation, if one is current.

    Returns the grant's identifier, or None. A grant names its subject, grantee, specific
    operations, scope, grant basis and effective and revocation time (BW-REQ-1222), and
    who may establish one for a Person who requires a caretaker is WP-24's to define. No
    grant mechanism exists yet, so there is never a current grant: every delegated
    consent action fails closed here, whoever asks (BW-REQ-1221, BW-REQ-2305).
    """
    return None


def proxy_authority(hass: HomeAssistant, user: User, person_id: str) -> SubjectRelationship:
    """Delegated authority over another Person: never established (fails closed).

    DL-57 requires a Delegated Access Grant, a Stewardship-owned record that does not
    exist yet. Until it does, no user, administrator or not, holds proxy authority.
    """
    return SubjectRelationship.PROXY_NOT_ESTABLISHED
