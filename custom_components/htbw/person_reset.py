"""Remove BehavesWell Setup: return one Person to their unconfigured state (DL-228, DL-244; WP-21).

A reset, never a deletion: Home Assistant's Person, User, picture and trackers are not touched
(BW-REQ-2293). It clears only what BehavesWell holds for this Person and has built today:

- in ``htbw.trust``: a granted Voice Identity consent is withdrawn, which starts Contract D;
  their connections end; the grants their caretakers hold for them end;
- the conversation agent BehavesWell created for them (BW-REQ-2404);
- in ``htbw.household``: Role, Minor, their caretakers, Persona, Minor instructions and voice.

**In that order**, so a reset that stops half way never leaves less protection than before:
Minor and the caretakers, which stop a Person consenting alone, go last. What is left can be
reset again. The Voice Evidence App alone deletes a Voiceprint; until it confirms, the
deletion stays pending, is retried and is never shown as done (BW-REQ-2295).

**Kept:** consent, connection, grant and caretaker history (evidence, giving no authority), and
assignments where this Person is somebody else's caretaker. Those are the other Person's
configuration; they give no standing once this Person's role no longer allows it.

**Who may.** An administrator, for any Person (DL-244). A reset only ever ends consent, never
gives it, and another Person's withdrawal is recorded as the administrator's act, not theirs.
The administrator is told whether deleting voice data is still outstanding, and nothing else
about that Person's consent.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .assist_records import assist_records, forget_people
from .authorization import SubjectRelationship, is_household_user, subject_relationship
from .change_history import SavedBy
from .concierge_profiles import clear_profile, person_key, profiles
from .consent import (
    BASIS_ADMINISTRATOR,
    BASIS_SELF,
    SURFACE_SETUP_RESET,
    ConsentDecision,
    ConsentError,
    ConsentState,
    apply_decision,
    current_state,
    find,
)
from .const import STORE_TRUST
from .delegated_access import apply_relationship_ended
from .models import HTBWConfigEntry
from .person_connections import ENDED_SETUP_RESET, connections, end_for_people
from .person_lifecycle import (
    ERR_NOT_SAVED,
    async_commit_household,
    async_commit_with_deletion,
    async_resume_deletion,
    person_exists,
    trust_content,
)
from .person_setup import (
    PersonSetupError,
    apply_revocation,
    clear_setup,
    household_content,
    people_setup,
    relationships,
)
from .tracker_records import BASIS_SETUP_RESET, held_by, withdraw

ERR_NOT_AUTHORIZED = "reset_not_authorized"
ERR_NOTHING = "nothing_to_reset"
ERR_UNAVAILABLE = "reset_unavailable"


def _may_reset(hass: HomeAssistant, user: User, person_id: str) -> bool:
    return is_household_user(user) and user.is_admin and person_exists(hass, person_id)


def _caretakers(household: Mapping[str, Any], person_id: str) -> list[str]:
    return [
        r.key
        for r in relationships(household)
        if r.active and r.for_person and r.subject_id == person_id
    ]


def _trust_held(trust: Mapping[str, Any], person_id: str) -> tuple[bool, bool, bool]:
    """Whether consent is granted, anything is connected, and any tracker is used or PIN set."""
    return (
        current_state(find(trust, person_id)) is ConsentState.GRANTED,
        any(c.active and c.person_id == person_id for c in connections(trust)),
        bool(held_by(trust, person_id)) or person_id in assist_records(trust),
    )


def _removable(household: Mapping[str, Any], trust: Mapping[str, Any], person_id: str) -> bool:
    """Whether the household or the Person configured anything (BW-REQ-2297).

    An agent alone does not count: BehavesWell makes one for any permitted Person. Every
    record is read whatever the others hold, so an unreadable one always raises ``ValueError``.
    """
    return any(
        (
            person_id in people_setup(household),
            person_key(person_id) in profiles(household),
            bool(_caretakers(household, person_id)),
            *_trust_held(trust, person_id),
        )
    )


def is_set_up(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> bool | None:
    """Whether anything is configured for the Person; None when this user may not know or it
    can't be read."""
    if not _may_reset(hass, user, person_id):
        return None
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    if household is None or trust is None:
        return None
    try:
        return _removable(household, trust, person_id)
    except ValueError:
        return None


def reset_offered(hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str) -> bool:
    """Whether to show the action to this user now; False when anything can't be read."""
    return is_set_up(hass, entry, user, person_id) is True


def voice_deletion_outstanding(entry: HTBWConfigEntry, person_id: str) -> bool:
    """Whether deleting this Person's voice data is unconfirmed; True when it can't be read."""
    trust = trust_content(entry.runtime_data.stores)
    if trust is None:
        return True
    try:
        record = find(trust, person_id)
    except ValueError:
        return True
    return record is not None and record.deletion_outstanding


async def async_reset_setup(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> None:
    """Reset the Person's BehavesWell setup. Raises ``PersonSetupError`` or ``ConsentError``.

    Refused before anything changes when either Store can't be read.
    """
    # Imported here: conversation_agents imports people, which imports this module.
    from .conversation_agents import async_remove_agent  # noqa: PLC0415

    if not _may_reset(hass, user, person_id):
        raise PersonSetupError(ERR_NOT_AUTHORIZED)
    stores = entry.runtime_data.stores
    household, trust = household_content(entry), trust_content(stores)
    if stores is None or household is None or trust is None:
        raise PersonSetupError(ERR_UNAVAILABLE)
    try:
        if not _removable(household, trust, person_id):
            raise PersonSetupError(ERR_NOTHING)
        granted, connected, tracked = _trust_held(trust, person_id)
        caretakers = _caretakers(household, person_id)
    except ValueError as err:
        raise PersonSetupError(ERR_UNAVAILABLE) from err
    at = dt_util.utcnow().isoformat()
    own = subject_relationship(hass, user, person_id) is SubjectRelationship.SELF

    def _end_trust(content: dict[str, Any]) -> None:
        end_for_people(content, {person_id}, actor=user.id, at=at, basis=ENDED_SETUP_RESET)
        apply_relationship_ended(content, relationship_ids=caretakers, actor=user.id, at=at)
        allowed = {t.key for t in held_by(content, person_id)}
        withdraw(content, allowed, actor=user.id, at=at, basis=BASIS_SETUP_RESET)
        forget_people(content, {person_id})

    def _withdraw(content: dict[str, Any]) -> str:
        _end_trust(content)
        return apply_decision(
            content,
            person_id=person_id,
            decision=ConsentDecision.WITHDRAW,
            actor=user.id,
            at=at,
            basis=BASIS_SELF if own else BASIS_ADMINISTRATOR,
            surface=SURFACE_SETUP_RESET,
        )

    operation_id: str | None = None
    if granted:
        _, operation_id = await async_commit_with_deletion(stores, person_id, _withdraw)
    elif connected or tracked or caretakers:
        result = await stores.async_commit(STORE_TRUST, _end_trust)
        if not result.verified:
            raise ConsentError(ERR_NOT_SAVED)

    def _clear(content: dict[str, Any]) -> None:
        for key in _caretakers(content, person_id):
            apply_revocation(content, key=key, actor=user.id, at=at)
        clear_profile(content, person_id)
        clear_setup(content, person_id)

    try:
        await async_remove_agent(hass, entry, person_id, actor=user.id)
        await async_commit_household(
            hass, entry, _clear, by=SavedBy(user.id, at, BASIS_SETUP_RESET)
        )
    finally:
        # Withdrawn already: the deletion starts whether or not the rest was saved.
        await async_resume_deletion(stores, operation_id)
