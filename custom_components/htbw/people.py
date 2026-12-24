"""People for the BehavesWell Core panel (WP-20, CAP-020; Issue #267).

Home Assistant is authoritative for People and Users (DL-31, DL-166 clause 5): every Person
is read live from its native ``person`` entity, by its native identifier, and nothing is
copied or stored (foundation contract, *People boundary*: "Core stores person_id only and
reads the name live"). Creating, editing and deleting a Person, and adding a sign-in, are
Home Assistant's own commands, sent by the panel with the household's own session
(DL-149 Tier 1); Home Assistant enforces who may use each one (DL-227). BehavesWell Core
writes no Person record here. The Person's own Voice Identity consent (DL-56, WP-21, #225)
is held in ``htbw.trust`` and changed only through ``person_lifecycle``.

Results are minimized (Owner decision O3): no Home Assistant user identifier is ever
returned, only whether a Person is the caller's own. Sign-in details (whether a Person has
a Home Assistant account, its username, administrator and local-only settings) are
returned only to administrators, as Home Assistant's own user list (``config/auth/list``)
is administrator-only. A Person's Voice Identity readiness names the first unmet
prerequisite (``voice_enrollment``). The Person-specific steps (consent, an existing
Voiceprint, consent and when it was decided, deletion status and the actions offered) are shown
only to that Person: which other viewers may see a Person's information waits for policy
and disclosure evaluation (WP-24) and is never inferred from administrator status alone
(core-object-experience-standard.md section 8, L-6). Everyone else sees only the
household-wide prerequisites.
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
from .consent import ConsentState, summary
from .const import CONF_RETAIN_ENROLLMENT_RECORDINGS, RETENTION_RETAIN
from .models import HTBWConfigEntry
from .person_lifecycle import read_consent
from .storage import household_setting
from .voice_enrollment import enrollment_readiness, household_enrollment_blocker

# Shown in place of a Person-specific Voice Identity step to anyone but that Person.
VOICE_IDENTITY_PRIVATE = "private"

# Home Assistant's own Person entity attributes (person/entity.py).
ATTR_DEVICE_TRACKERS = "device_trackers"
ATTR_EDITABLE = "editable"
ATTR_ENTITY_PICTURE = "entity_picture"
# Home Assistant's own sign-in provider: its credentials carry the username.
HOME_ASSISTANT_AUTH_PROVIDER = "homeassistant"


def _person_id(state: State) -> str | None:
    value = state.attributes.get(ATTR_PERSON_ID)
    return value if isinstance(value, str) and value else None


def _picture(state: State) -> str | None:
    value = state.attributes.get(ATTR_ENTITY_PICTURE)
    return value if isinstance(value, str) and value else None


def _trackers(state: State) -> list[str]:
    value = state.attributes.get(ATTR_DEVICE_TRACKERS)
    return [t for t in value if isinstance(t, str)] if isinstance(value, list) else []


def _summary(state: State, user: User) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "person_id": _person_id(state),
        "name": state.name,
        "is_self": state.attributes.get(ATTR_USER_ID) == user.id,
        "picture": _picture(state),
        "device_trackers": len(_trackers(state)),
        # False for a Person defined in Home Assistant's YAML configuration.
        "editable": bool(state.attributes.get(ATTR_EDITABLE, False)),
    }
    if user.is_admin:
        summary["can_sign_in"] = bool(state.attributes.get(ATTR_USER_ID))
    return summary


def _people(hass: HomeAssistant) -> list[State]:
    return [state for state in hass.states.async_all(PERSON_DOMAIN) if _person_id(state)]


def list_people(hass: HomeAssistant, user: User) -> list[dict[str, Any]]:
    """Every native Person, by name. Read live; nothing is copied."""
    people = [_summary(state, user) for state in _people(hass)]
    return sorted(people, key=lambda person: (person["name"].casefold(), person["person_id"]))


async def _account(hass: HomeAssistant, state: State) -> dict[str, Any]:
    """The Person's Home Assistant sign-in, as Home Assistant's user list shows it."""
    user_id = state.attributes.get(ATTR_USER_ID)
    if not isinstance(user_id, str) or not user_id:
        return {"linked": False}
    account = await hass.auth.async_get_user(user_id)
    if account is None:
        return {"linked": True, "found": False}
    username = next(
        (
            cred.data.get("username")
            for cred in account.credentials
            if cred.auth_provider_type == HOME_ASSISTANT_AUTH_PROVIDER
        ),
        None,
    )
    return {
        "linked": True,
        "found": True,
        "name": account.name,
        "username": username,
        "administrator": account.is_admin,
        "local_only": account.local_only,
        "active": account.is_active,
    }


def _own_consent(entry: HTBWConfigEntry, person_id: str) -> dict[str, Any]:
    """The Person's own consent, deletion status and the decisions open to them now."""
    available, record = read_consent(entry, person_id)
    if not available:
        # The trust Store cannot be read: unknown, and nothing can be decided (C3).
        return {"state": "unknown", "decided_at": None, "deletion": None, "actions": []}
    result = summary(record)
    state = ConsentState(result["state"])
    outstanding = record is not None and record.deletion_outstanding
    actions: list[str] = []
    if state is not ConsentState.GRANTED and not outstanding:
        actions.append("grant")
    if state is ConsentState.NOT_GIVEN:
        actions.append("decline")
    if state is ConsentState.GRANTED:
        actions.append("withdraw")
    evidence = getattr(getattr(entry, "runtime_data", None), "voice_evidence", None)
    has_voiceprint = evidence.voiceprint_exists(person_id) if evidence is not None else None
    if state is ConsentState.GRANTED and not outstanding and has_voiceprint is True:
        actions.append("remove_voiceprint")
    if outstanding:
        actions.append("retry_deletion")
    result["actions"] = actions
    # Consent discloses the household's recording retention (DL-145 SS3; identity
    # contract, *Consent and retention at handoff*).
    retained = household_setting(entry, CONF_RETAIN_ENROLLMENT_RECORDINGS) == RETENTION_RETAIN
    result["recordings"] = "retain" if retained else "delete"
    return result


def _voice_identity(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        readiness = enrollment_readiness(entry, person_id)
        return {
            "blocker": readiness.blocker.value if readiness.blocker is not None else None,
            "consent": _own_consent(entry, person_id),
        }
    household = household_enrollment_blocker(entry)
    return {"blocker": household.value if household is not None else VOICE_IDENTITY_PRIVATE}


async def get_person(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """One native Person, its Home Assistant attributes and Voice Identity entry point.

    Read only; None if Home Assistant has no such Person.
    """
    state = next((s for s in _people(hass) if _person_id(s) == person_id), None)
    if state is None:
        return None
    trackers = []
    for entity_id in _trackers(state):
        tracker = hass.states.get(entity_id)
        trackers.append({"entity_id": entity_id, "name": tracker.name if tracker else None})
    person: dict[str, Any] = {
        **_summary(state, user),
        # Home Assistant's own presence for the Person (home, not_home, a zone, unknown),
        # as every Home Assistant user already sees it.
        "presence": state.state,
        "device_trackers": trackers,
        "voice_identity": _voice_identity(hass, entry, user, person_id),
    }
    if user.is_admin:
        person["account"] = await _account(hass, state)
    return person
