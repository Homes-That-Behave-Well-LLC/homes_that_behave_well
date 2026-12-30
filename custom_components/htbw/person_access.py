"""Who may see and change a Person's page (WP-21, WP-24, WP-25, WP-83; DL-262).

One rule for everything a Person has set up: caretakers, Personal Concierge, their own
devices and services, and how sure BehavesWell must be who asks for each of those.

- **An administrator** changes all of it, and alone changes the Role and Minor
  (``person_lifecycle.async_update_setup``) and removes BehavesWell Setup.
- **The Person**, signed in as themselves, changes all the rest. While they have a caretaker,
  their caretaker or an administrator does all of it for them (DL-264). A Minor without one
  does their own page, except choosing a caretaker and what their Concierge is told because
  they are a Minor: those would let them stand in for the adult who decides (DL-264).
- **A caretaker** changes all the rest for the Person they care for, while their relationship
  has standing and their DL-57 grant is current.

Voice Identity consent is not decided here: an administrator never gives it (DL-187, DL-232).
Every write asks again inside itself, so access lost while it waited is never used.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .authorization import SubjectRelationship, is_household_user, subject_relationship
from .models import HTBWConfigEntry
from .person_lifecycle import acts_as_caretaker, is_minor, page_looked_after, person_exists

ACCESS_SELF = "self"
ACCESS_ADMINISTRATOR = "administrator"
ACCESS_CARETAKER = "caretaker"
ACCESS_NONE = "none"


def is_administrator(user: User) -> bool:
    """Home Assistant's own active administrator."""
    return bool(is_household_user(user) and user.is_admin)


def page_access(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    trust: Mapping[str, Any] | None = None,
) -> str:
    """Whom this user acts as on the Person's page; ``none`` sees nothing private.

    ``trust`` is the content being written when this is asked inside a trust write.
    """
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        return ACCESS_SELF
    if is_administrator(user):
        return ACCESS_ADMINISTRATOR if person_exists(hass, person_id) else ACCESS_NONE
    if acts_as_caretaker(hass, entry, user, person_id, trust):
        return ACCESS_CARETAKER
    return ACCESS_NONE


def may_change(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    trust: Mapping[str, Any] | None = None,
) -> bool:
    """Whether this user may change the Person's page, except the Role and Minor."""
    if is_administrator(user):
        return True
    access = page_access(hass, entry, user, person_id, trust)
    if access == ACCESS_SELF:
        # Records that can't be read never make somebody their own caretaker.
        return not page_looked_after(entry, person_id)
    return access == ACCESS_CARETAKER


def minor_acting_alone(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> bool:
    """Whether this is a Minor on their own page, and no administrator."""
    return (
        not is_administrator(user)
        and subject_relationship(hass, user, person_id) is SubjectRelationship.SELF
        and is_minor(entry, person_id)
    )


def may_choose_caretakers(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> bool:
    """A Minor's caretaker gives their consent, so the Minor never chooses one (DL-264)."""
    return may_change(hass, entry, user, person_id) and not minor_acting_alone(
        hass, entry, user, person_id
    )
