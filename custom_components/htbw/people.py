"""People discovery for the BehavesWell Core panel (WP-20, CAP-020; #226 scope item 3).

Home Assistant is authoritative for People (DL-31, DL-166 clause 5): every Person is
read live from its native ``person`` entity, by its native identifier, and nothing is
copied or stored (foundation contract, *People boundary*: "Core stores person_id only
and reads the name live"). Adding a Person is Home Assistant's own ``person/create``,
called by the panel with the household's own session (DL-149 Tier 1); Home Assistant
requires an administrator for it. BehavesWell Core writes no Person record here: Person
Setup and consent (WP-21, #225) are the first Person partition records.

Results are minimized (Owner decision O3): no Home Assistant user identifier is ever
returned, only whether a Person is the caller's own. A Person's Voice Identity readiness
names the first unmet prerequisite (``voice_enrollment``). The Person-specific steps
(consent, an existing Voiceprint) are shown only to that Person: which other viewers may see
a Person's information waits for policy and disclosure evaluation (WP-24) and is never
inferred from administrator status alone (core-object-experience-standard.md section 8, L-6).
Everyone else sees only the household-wide prerequisites.
"""

from __future__ import annotations

from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant, State

from .authorization import (
    ATTR_PERSON_ID,
    ATTR_USER_ID,
    PERSON_DOMAIN,
    SubjectRelationship,
    subject_relationship,
)
from .models import HTBWConfigEntry
from .voice_enrollment import enrollment_readiness, household_enrollment_blocker

# Shown in place of a Person-specific Voice Identity step to anyone but that Person.
VOICE_IDENTITY_PRIVATE = "private"


def _person_id(state: State) -> str | None:
    value = state.attributes.get(ATTR_PERSON_ID)
    return value if isinstance(value, str) and value else None


def _summary(state: State, user: User) -> dict[str, Any]:
    return {
        "person_id": _person_id(state),
        "name": state.name,
        "is_self": state.attributes.get(ATTR_USER_ID) == user.id,
    }


def _people(hass: HomeAssistant) -> list[State]:
    return [state for state in hass.states.async_all(PERSON_DOMAIN) if _person_id(state)]


def list_people(hass: HomeAssistant, user: User) -> list[dict[str, Any]]:
    """Every native Person, by name. Read live; nothing is copied."""
    people = [_summary(state, user) for state in _people(hass)]
    return sorted(people, key=lambda person: (person["name"].casefold(), person["person_id"]))


def get_person(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """One native Person and its Voice Identity entry point (read only); None if unknown."""
    state = next((s for s in _people(hass) if _person_id(s) == person_id), None)
    if state is None:
        return None
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        readiness = enrollment_readiness(entry, person_id)
        blocker = readiness.blocker.value if readiness.blocker is not None else None
    else:
        household = household_enrollment_blocker(entry)
        blocker = household.value if household is not None else VOICE_IDENTITY_PRIVATE
    return {**_summary(state, user), "voice_identity": {"blocker": blocker}}
