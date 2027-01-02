"""The governed Person lifecycle coordinator (WP-21, CAP-021; Issue #225; DL-228).

One coordinator for every BehavesWell-owned Person lifecycle change, so that no work
package grows a cleanup path of its own (DL-228; WP-21 owns the reset entry point). Today
it coordinates the only BehavesWell-owned Person data that exists, the DL-56 Voice
Identity consent record in ``htbw.trust`` (``consent.py``), and its one external cleanup
obligation, Contract D with the Voice Evidence App (identity-contract.md):

- **Consent decisions** are the Person's own (DL-187 clause 3): give, decline, withdraw.
  Withdrawal makes voice evidence ineligible at once, because the consent gate reads the
  record (I3), and commits a Contract D follow-up with the same verified write (CR-4).
- **A caretaker's consent decision** (DL-232 clauses 3 and 4) goes through the same
  Person-scoped lifecycle, recorded as the caretaker's. Authority is evaluated on the
  server for every action, against the actor's current relationship, the Household
  role, the Voice Identity scope and a current DL-57 grant (``delegated_authority``);
  administrator status is never consulted.
- **Caretaker relationships and their grants** (DL-233) are managed by whoever may change the
  Person's page (``person_access``, DL-262) in one workflow: assign a caretaker with
  explicitly selected operations, change those
  operations, remove the caretaker. The relationship is written to ``htbw.household``
  first and its grant to ``htbw.trust`` second, so a save that stops half way leaves a
  relationship that grants nothing, never a grant without its relationship; removal ends
  the relationship first, which makes its grant ineffective at once, then records the
  grant's revocation. A grant whose relationship is no longer active is revoked by
  reconciliation at every setup.
- **Remove my Voiceprint** is the Person's own Contract D request; consent is unchanged.
- **A Person deleted in Home Assistant** (its entity registry entry removed: Home
  Assistant's own, confirmed administrator action) withdraws a granted consent with the
  basis ``person_removed`` and triggers Contract D, as the contract lists Person deletion
  among HTBW's triggers. A Person who merely is not loaded yet is never treated as deleted.
- **A consent with nothing to consent to** (DL-265): no Voiceprint and no unfinished
  enrollment, as the App itself reports, ends with the basis ``not_enrolled``.

Contract D runs through ``VoiceEvidenceManager.async_delete_enrollment``: the App alone
deletes Voiceprints and retained recordings, and BehavesWell records only what the App
confirmed. ``delete_failed`` or an unreachable App leaves the follow-up pending: it is
retried at every setup and on request, Home Assistant Repairs reports it
(``store_pending_unresolved_trust``), and it is never shown as deleted (DL-41). With no
App connection ever provisioned, no App-owned evidence can exist, which is recorded as
``not_required``, never as ``deleted``.

**Remove BehavesWell Setup** (DL-228 clauses 4 to 9) is ``person_reset.py``, which commits
through this coordinator.
"""

from __future__ import annotations

import copy
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_removed_domain
from homeassistant.util import dt as dt_util

from .assist_records import assist_records, forget_people
from .authorization import (
    ATTR_PERSON_ID,
    PERSON_DOMAIN,
    SubjectRelationship,
    is_household_user,
    linked_person_id,
    subject_relationship,
)
from .change_history import SavedBy, native_label, recorded
from .consent import (
    BASIS_CARETAKER,
    BASIS_NOT_ENROLLED,
    BASIS_PERSON_REMOVED,
    SURFACE_HOME_ASSISTANT_PEOPLE,
    SURFACE_VOICE_ENROLLMENT,
    ConsentDecision,
    ConsentError,
    ConsentRecord,
    ConsentState,
    DeletionStatus,
    apply_decision,
    current_state,
    find,
    record_capture,
    record_deletion_result,
    records,
)
from .const import STORE_HOUSEHOLD, STORE_TRUST, StoreCondition
from .delegated_access import (
    CONSENT_OPERATIONS,
    GRANTABLE_OPERATIONS,
    OPERATION_PROVIDE_CONSENT,
    OPERATION_WITHDRAW_CONSENT,
    REVOKED_PERSON_REMOVED,
    REVOKED_RELATIONSHIP_ENDED,
    DelegatedAccessGrant,
    GrantError,
    apply_operations,
    apply_relationship_ended,
    current_grant,
    grants,
)
from .household_roles import caretaker_eligible_roles
from .models import HTBWConfigEntry
from .person_connections import connections, end_for_people
from .person_setup import (
    BASIS_PERSON_REMOVED as RELATIONSHIP_PERSON_REMOVED,
)
from .person_setup import (
    NO_SETUP,
    SCOPE_VOICE_IDENTITY,
    CaretakerRelationship,
    PersonSetupError,
    apply_assignment,
    apply_revocation,
    apply_setup,
    caretaker_managed,
    household_content,
    inactive_reason,
    looked_after,
    people_setup,
    relationships,
)
from .restore_integrity import confirm_consent
from .restore_state import needs_confirmation, paused
from .stores import PENDING_HANDLERS, StoreSet

_LOGGER = logging.getLogger(__name__)

KIND_VOICE_CONTRACT_D = "voice_contract_d"
# How long a new consent may stand before its first phrase, or its Voiceprint, exists: far
# longer than one sitting takes, so nobody loses it while they are recording (DL-265).
CONSENT_WITHOUT_ENROLLMENT = timedelta(days=1)
ACTOR_HOME_ASSISTANT = "home_assistant"
ACTOR_BEHAVESWELL = "behaveswell"

ERR_PROXY_NOT_ESTABLISHED = "proxy_not_established"
ERR_TRUST_UNAVAILABLE = "trust_unavailable"
ERR_RESTORE_CHECK = "restore_check_in_progress"
ERR_NOTHING_TO_CONFIRM = "nothing_to_confirm"
ERR_NOT_SAVED = "not_saved"
ERR_NO_DELETION = "no_deletion_outstanding"
# A Person who requires a caretaker does not give or decline consent alone (DL-231).
ERR_CARETAKER_REQUIRED = "caretaker_required"
ERR_NOT_ADMIN = "not_authorized"
ERR_NO_PERSON = "no_such_person"
# The caretaker workflow (DL-233): what an administrator is told when a save stops.
ERR_INVALID = "invalid_setup"
ERR_NO_RELATIONSHIP = "no_relationship"
ERR_NOT_ELIGIBLE = "caretaker_not_eligible"
# The relationship was saved but its operations were not: it grants nothing.
ERR_PERMISSIONS_NOT_SAVED = "permissions_not_saved"
# The caretaker was removed and can no longer act; the grant's own revocation record is
# written by reconciliation.
ERR_REVOCATION_PENDING = "permissions_revocation_pending"

# Why a delegated consent action was refused (DL-232 clause 4). The client sees one code,
# proxy_not_established, whatever the reason; the reason is kept for the record and tests.
REFUSED_NOT_HOUSEHOLD_USER = "not_household_user"
REFUSED_NO_LINKED_PERSON = "no_linked_person"
REFUSED_NO_PERSON = "no_such_person"
REFUSED_SETUP_UNREADABLE = "setup_unreadable"
REFUSED_SELF_MANAGED = "self_managed"
REFUSED_NOT_CURRENT_CARETAKER = "not_current_caretaker"
REFUSED_NO_STANDING = "no_standing"
REFUSED_SCOPE = "scope_not_assigned"
REFUSED_NO_GRANT = "grant_not_established"
REFUSED_TRUST_UNAVAILABLE = "trust_unavailable"

# The DL-231 clause 5 Voice Identity permission each consent decision needs.
_OPERATIONS = {
    ConsentDecision.GRANT: OPERATION_PROVIDE_CONSENT,
    # Declining answers the consent offer: the same permission as providing consent.
    ConsentDecision.DECLINE: OPERATION_PROVIDE_CONSENT,
    ConsentDecision.WITHDRAW: OPERATION_WITHDRAW_CONSENT,
    ConsentDecision.CONFIRM: OPERATION_PROVIDE_CONSENT,
}


class DelegationRefused(ConsentError):
    """A caretaker consent action the actor has no current authority for."""

    def __init__(self, reason: str) -> None:
        """Refuse as proxy_not_established; keep the specific reason."""
        super().__init__(ERR_PROXY_NOT_ESTABLISHED)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class DelegatedAuthority:
    """The current authority a caretaker acts under, recorded with their decision."""

    relationship_id: str
    caretaker_id: str
    grant_id: str
    grant_version: str

    def record(self) -> dict[str, str]:
        """The authority as the consent event stores it, with the grant's version then."""
        return {
            "relationship": self.relationship_id,
            "caretaker": self.caretaker_id,
            "grant": self.grant_id,
            "grant_version": self.grant_version,
        }


def _stores(entry: HTBWConfigEntry) -> StoreSet | None:
    stores = getattr(getattr(entry, "runtime_data", None), "stores", None)
    return stores if isinstance(stores, StoreSet) else None


def trust_content(stores: StoreSet | None) -> dict[str, Any] | None:
    """The last verified ``htbw.trust`` content, or None when it cannot be read."""
    return _trust_content(stores)


def _trust_content(stores: StoreSet | None) -> dict[str, Any] | None:
    """The trust Store's content, or None when it cannot be read (fail closed, C3)."""
    if stores is None or not stores.trust_available:
        return None
    document = stores.stores[STORE_TRUST].document
    return document["content"] if document is not None else None


def read_consent(entry: HTBWConfigEntry, person_id: str) -> tuple[bool, ConsentRecord | None]:
    """``(available, record)``; unavailable when the trust Store or its record is unreadable."""
    content = _trust_content(_stores(entry))
    if content is None:
        return False, None
    try:
        return True, find(content, person_id)
    except ValueError:
        _LOGGER.error("BehavesWell Core consent records do not have the expected shape")
        return False, None


def read_grants(entry: HTBWConfigEntry) -> list[DelegatedAccessGrant] | None:
    """Every caretaker grant, or None when ``htbw.trust`` cannot be read (fail closed)."""
    content = _trust_content(_stores(entry))
    if content is None:
        return None
    try:
        return grants(content)
    except ValueError:
        _LOGGER.error("BehavesWell Core caretaker grants do not have the expected shape")
        return None


def _now() -> str:
    return dt_util.utcnow().isoformat()


def page_looked_after(entry: HTBWConfigEntry, person_id: str) -> bool:
    """Whether the Person leaves their page to a caretaker (DL-264); True if it can't be read."""
    content = household_content(entry)
    if content is None:
        return True
    try:
        return looked_after(people_setup(content), relationships(content), person_id)
    except ValueError:
        return True


def is_minor(entry: HTBWConfigEntry, person_id: str) -> bool:
    """Whether the Person is set up as a Minor; True if it can't be read."""
    content = household_content(entry)
    if content is None:
        return True
    try:
        return people_setup(content).get(person_id, NO_SETUP).minor
    except ValueError:
        return True


def self_consent_blocked(entry: HTBWConfigEntry, person_id: str) -> bool:
    """Whether the Person may not give or decline consent alone (DL-231; fails closed).

    True while their consent is caretaker-managed: a Minor, a Person with an active
    caretaker assignment, or the earlier stored mark (DL-234).
    """
    content = household_content(entry)
    if content is None:
        return False
    try:
        return caretaker_managed(people_setup(content), relationships(content), person_id)
    except ValueError:
        return True


def _require_self(hass: HomeAssistant, user: User, person_id: str) -> None:
    """Consent and Voiceprint decisions are the Person's own (DL-187 clause 3).

    Anyone else is refused; administrator status is never proxy authority (DL-57).
    """
    if subject_relationship(hass, user, person_id) is not SubjectRelationship.SELF:
        raise ConsentError(ERR_PROXY_NOT_ESTABLISHED)


def _require_stores(entry: HTBWConfigEntry, *, withdrawing: bool = False) -> StoreSet:
    """The Stores a decision is written to. A restore check that waits stops every decision
    but a withdrawal, which nothing ever delays (DL-190)."""
    stores = _stores(entry)
    if stores is not None and stores.restore_pending:
        if withdrawing:
            return stores
        raise ConsentError(ERR_RESTORE_CHECK)
    if stores is None or _trust_content(stores) is None:
        raise ConsentError(ERR_TRUST_UNAVAILABLE)
    return stores


def restore_pending(entry: HTBWConfigEntry) -> bool:
    """Whether a restored backup is still being checked (DL-190)."""
    stores = _stores(entry)
    return stores is not None and stores.restore_pending


def consent_waiting(entry: HTBWConfigEntry, person_id: str) -> bool:
    """Whether the Person's granted consent is held by a restore check that still waits."""
    stores = _stores(entry)
    if stores is None or not stores.restore_pending:
        return False
    document = stores.stores[STORE_TRUST].document
    try:
        record = find(document["content"], person_id) if document is not None else None
    except ValueError:
        return False
    return current_state(record) is ConsentState.GRANTED


def consent_paused(entry: HTBWConfigEntry, record: ConsentRecord | None) -> bool:
    """Whether a restore paused this consent: it is not in effect (DL-190)."""
    return record is not None and any(
        key[0] == record.key for key in paused(_trust_content(_stores(entry)))
    )


def confirmation_needed(entry: HTBWConfigEntry, record: ConsentRecord | None) -> bool:
    """Whether a restore left this consent for its Person to confirm (BW-REQ-2041)."""
    return (
        record is not None
        and record.state is ConsentState.GRANTED
        and needs_confirmation(_trust_content(_stores(entry)), record.key)
    )


def _operation_for(stores: StoreSet, key: str) -> Mapping[str, Any] | None:
    return next(
        (
            op
            for op in stores.stores[STORE_TRUST].pending_operations
            if op.get("kind") == KIND_VOICE_CONTRACT_D and op.get("record") == key
        ),
        None,
    )


async def async_commit_with_deletion(
    stores: StoreSet, person_id: str, change: Any
) -> tuple[str, str | None]:
    """Commit a change that leaves a deletion outstanding, with its Contract D follow-up.

    ``change(content)`` returns the record key. The follow-up is added only when the
    record has none pending yet, so one deletion is never requested twice.
    """
    keys: list[str] = []

    def _apply(content: dict[str, Any]) -> None:
        keys.append(change(content))

    # The record key is known only once the change ran; existing records already have it.
    existing_content = _trust_content(stores) or {}
    existing = find(existing_content, person_id)
    follow_up: tuple[Mapping[str, Any], ...] = ()
    if existing is None or _operation_for(stores, existing.key) is None:
        follow_up = ({"kind": KIND_VOICE_CONTRACT_D, "person_id": person_id, "record": None},)
    if follow_up and existing is not None:
        follow_up = ({**follow_up[0], "record": existing.key},)
    result = await stores.async_commit(STORE_TRUST, _apply, follow_up)
    if not result.verified:
        raise ConsentError(ERR_NOT_SAVED)
    return keys[0], result.operation_ids[0] if result.operation_ids else None


def _current_relationship(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> CaretakerRelationship:
    """The actor's caretaker relationship to the Person with standing now, or refuse."""
    if not is_household_user(user):
        raise DelegationRefused(REFUSED_NOT_HOUSEHOLD_USER)
    actor = linked_person_id(hass, user)
    if actor is None or actor == person_id:
        raise DelegationRefused(REFUSED_NO_LINKED_PERSON)
    if not person_exists(hass, person_id):
        raise DelegationRefused(REFUSED_NO_PERSON)
    content = household_content(entry) or {}
    try:
        setups = people_setup(content)
        records = relationships(content)
        eligible = caretaker_eligible_roles(content)
    except ValueError as err:
        raise DelegationRefused(REFUSED_SETUP_UNREADABLE) from err
    current = [
        r
        for r in records
        if r.active and r.for_person and r.subject_id == person_id and r.caretaker_id == actor
    ]
    if not caretaker_managed(setups, records, person_id):
        raise DelegationRefused(REFUSED_SELF_MANAGED)
    if not current:
        raise DelegationRefused(REFUSED_NOT_CURRENT_CARETAKER)
    relationship = current[0]
    if (
        inactive_reason(relationship, setups, lambda pid: person_exists(hass, pid), eligible)
        is not None
    ):
        raise DelegationRefused(REFUSED_NO_STANDING)
    if SCOPE_VOICE_IDENTITY not in relationship.scopes:
        raise DelegationRefused(REFUSED_SCOPE)
    return relationship


def acts_as_caretaker(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    trust: Mapping[str, Any] | None = None,
) -> bool:
    """Whether this user looks after the Person's page now (DL-262).

    A caretaker with standing whose DL-57 grant is current for at least one operation: a
    grant an administrator emptied, or a restored backup paused, looks after nothing.
    Whatever cannot be read says no.
    """
    try:
        relationship = _current_relationship(hass, entry, user, person_id)
        content = trust if trust is not None else _trust_content(_stores(entry))
        return content is not None and any(
            current_grant(
                content,
                relationship_id=relationship.key,
                subject_id=person_id,
                grantee_id=relationship.caretaker_id,
                operation=operation,
            )
            is not None
            for operation in GRANTABLE_OPERATIONS
        )
    except DelegationRefused, ValueError:
        return False


def delegated_authority(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    decision: ConsentDecision,
    trust_content: Mapping[str, Any] | None = None,
) -> DelegatedAuthority:
    """The actor's current authority to make ``decision`` for another Person, or refuse.

    Evaluated now, from the records as they stand, never from what a page showed
    (DL-232 clause 4): the actor is a household user linked to a Person; the subject
    exists and their consent is caretaker-managed (DL-234); the actor holds an active
    caretaker relationship to the subject with standing now (the Household role and not a
    Minor, DL-231 clause 3, DL-234) and the Voice
    Identity scope; and a current DL-57 grant in ``htbw.trust``, resting on that
    relationship, names the operation (BW-REQ-1221, 2305; DL-233). ``trust_content`` is
    the content being written when this runs inside a trust write; otherwise the loaded
    Store is read, and an unreadable one refuses (fail closed, C3). Administrator status
    is never consulted: managing grants is not holding one. A former caretaker has no
    active relationship, so they are refused, whatever they did before.
    """
    relationship = _current_relationship(hass, entry, user, person_id)
    actor = relationship.caretaker_id
    trust = trust_content if trust_content is not None else _trust_content(_stores(entry))
    if trust is None:
        raise DelegationRefused(REFUSED_TRUST_UNAVAILABLE)
    try:
        grant = current_grant(
            trust,
            relationship_id=relationship.key,
            subject_id=person_id,
            grantee_id=actor,
            operation=_OPERATIONS[decision],
        )
    except ValueError as err:
        raise DelegationRefused(REFUSED_TRUST_UNAVAILABLE) from err
    if grant is None:
        raise DelegationRefused(REFUSED_NO_GRANT)
    return DelegatedAuthority(relationship.key, actor, grant.key, grant.version)


def forget_accuracy_agreement(entry: HTBWConfigEntry, person_id: str) -> None:
    """End every agreement to the voice accuracy test made for the Person (DL-270)."""
    agreed = entry.runtime_data.accuracy_agreed
    agreed.difference_update({key for key in agreed if key[1] == person_id})


async def async_decide(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    decision: ConsentDecision,
) -> None:
    """Record a consent decision for the Person; withdrawal starts Contract D at once.

    The Person's own decision, or a currently authorized caretaker's (DL-232): both use
    this one Person-scoped lifecycle and record. A Person who requires a caretaker
    (DL-231) may not give or decline consent alone; an unreadable Person Setup counts as
    requiring one (fail closed). Their own withdrawal is still accepted, because it only
    ever stops processing.
    """
    authority: DelegatedAuthority | None = None
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        if decision is not ConsentDecision.WITHDRAW and self_consent_blocked(entry, person_id):
            raise ConsentError(ERR_CARETAKER_REQUIRED)
    else:
        authority = delegated_authority(hass, entry, user, person_id, decision)
    stores = _require_stores(entry, withdrawing=decision is ConsentDecision.WITHDRAW)
    at = _now()

    def _change(content: dict[str, Any]) -> str:
        if decision is ConsentDecision.CONFIRM:
            restored = find(content, person_id)
            if restored is None or not needs_confirmation(content, restored.key):
                raise ConsentError(ERR_NOTHING_TO_CONFIRM)
        key = _decided(content)
        confirm_consent(content, key)
        return key

    def _decided(content: dict[str, Any]) -> str:
        if authority is None:
            return apply_decision(
                content, person_id=person_id, decision=decision, actor=user.id, at=at
            )
        # Checked again inside the write, under the Store's lock: authority revoked while
        # the write waited is never used (DL-232 clause 4). A refusal writes nothing.
        current = delegated_authority(hass, entry, user, person_id, decision, content)
        return apply_decision(
            content,
            person_id=person_id,
            decision=decision,
            actor=user.id,
            at=at,
            basis=BASIS_CARETAKER,
            authority=current.record(),
        )

    if decision is ConsentDecision.WITHDRAW:
        _, operation_id = await async_commit_with_deletion(stores, person_id, _change)
        # Nothing recorded under that consent outlives it (DL-267).
        if (held := entry.runtime_data.held_phrases) is not None:
            held.forget(person_id)
        forget_accuracy_agreement(entry, person_id)
        await async_resume_deletion(stores, operation_id)
        return

    def _record_only(content: dict[str, Any]) -> None:
        _change(content)

    result = await stores.async_commit(STORE_TRUST, _record_only)
    if not result.verified:
        raise ConsentError(ERR_NOT_SAVED)


async def async_commit_consent(
    entry: HTBWConfigEntry, change: Callable[[dict[str, Any]], None]
) -> None:
    """Commit one change beside a consent; raises ``ConsentError`` unless it was saved."""
    if not (await _require_stores(entry).async_commit(STORE_TRUST, change)).verified:
        raise ConsentError(ERR_NOT_SAVED)


async def async_record_capture(
    entry: HTBWConfigEntry, person_id: str, phrases: list[dict[str, Any]]
) -> None:
    """Record how phrases were captured, beside the consent they rest on.

    The recordings are already with the App, so a failure here undoes nothing: how those
    phrases were captured is then unknown, which is never an identity failure (DL-144).
    """
    stores = _stores(entry)
    try:
        if (
            stores is not None
            and (
                await stores.async_commit(
                    STORE_TRUST, lambda c: record_capture(c, person_id, phrases)
                )
            ).verified
        ):
            return
    except ConsentError:
        pass
    _LOGGER.warning("BehavesWell Core could not record how an enrollment phrase was captured")


async def async_retry_deletion(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> None:
    """Try an outstanding Contract D again, on the Person's own request."""
    _require_self(hass, user, person_id)
    stores = _require_stores(entry)
    _, record = read_consent(entry, person_id)
    if record is None or not record.deletion_outstanding:
        raise ConsentError(ERR_NO_DELETION)
    operation = _operation_for(stores, record.key)
    if operation is None:
        raise ConsentError(ERR_NO_DELETION)
    await async_resume_deletion(stores, str(operation["id"]))


async def async_resume_deletion(stores: StoreSet, operation_id: str | None) -> None:
    if operation_id is not None:
        await stores.async_resume(STORE_TRUST, operation_id)


async def _async_contract_d(
    hass: HomeAssistant, stores: StoreSet, operation: Mapping[str, Any]
) -> bool:
    """Pending handler: request Contract D and record what the App confirmed.

    True only once the outcome is recorded; anything else leaves the follow-up pending.
    """
    person_id = operation.get("person_id")
    key = operation.get("record")
    content = _trust_content(stores)
    if not isinstance(person_id, str) or content is None:
        return False
    if not isinstance(key, str):
        record = find(content, person_id)
        if record is None:
            return False
        key = record.key
    evidence = getattr(getattr(stores.entry, "runtime_data", None), "voice_evidence", None)
    if evidence is None or not evidence.app_configured():
        status, reason = DeletionStatus.NOT_REQUIRED, "app_not_configured"
    else:
        outcome, reason = await evidence.async_delete_enrollment(person_id)
        status = DeletionStatus.DELETED if outcome == "deleted" else DeletionStatus.FAILED
    at = _now()
    record_key = key
    result = await stores.async_commit(
        STORE_TRUST,
        lambda c: record_deletion_result(c, key=record_key, status=status, at=at, reason=reason),
    )
    return result.verified and status is not DeletionStatus.FAILED


PENDING_HANDLERS[KIND_VOICE_CONTRACT_D] = _async_contract_d


def _person_exists(hass: HomeAssistant, registry: er.EntityRegistry, person_id: str) -> bool:
    """Whether Home Assistant still has this Person (registry entry or live state)."""
    if registry.async_get_entity_id(PERSON_DOMAIN, PERSON_DOMAIN, person_id) is not None:
        return True
    return any(
        state.attributes.get(ATTR_PERSON_ID) == person_id
        for state in hass.states.async_all(PERSON_DOMAIN)
    )


def person_exists(hass: HomeAssistant, person_id: str) -> bool:
    """Whether Home Assistant has this Person now (registry entry or live state)."""
    return _person_exists(hass, er.async_get(hass), person_id)


def _require_admin(user: User) -> None:
    """The Role and Minor are an administrator's alone (DL-231 clause 1, DL-262).

    Home Assistant's native administrator, as for every other administrative change
    (DL-227); never a parallel BehavesWell role.
    """
    if not (user.is_active and not user.system_generated and user.is_admin):
        raise PersonSetupError(ERR_NOT_ADMIN)


def _require_change(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> None:
    """Caretakers are changed by whoever may change the page, never a Minor's own (DL-264)."""
    # Imported here: person_access asks this module who is a caretaker.
    from .person_access import may_choose_caretakers  # noqa: PLC0415

    if not may_choose_caretakers(hass, entry, user, person_id):
        raise PersonSetupError(ERR_NOT_ADMIN)


def _require_person(hass: HomeAssistant, person_id: str) -> None:
    if not any(
        state.attributes.get(ATTR_PERSON_ID) == person_id
        for state in hass.states.async_all(PERSON_DOMAIN)
    ):
        raise PersonSetupError(ERR_NO_PERSON)


async def async_commit_household(
    hass: HomeAssistant, entry: HTBWConfigEntry, change: Any, *, by: SavedBy | None = None
) -> Any:
    """One verified write to ``htbw.household`` (CR-2); returns what ``change`` returned.

    Raises ``PersonSetupError(not_saved)`` when the Store is not ready or the write
    could not be verified: nothing changed then. ``by`` is whose Save it is, recorded with
    what it changed in the same write (DL-279); None for what nobody saved.
    """
    # Imported here: recovery imports modules that import this one.
    from .recovery import recovery_for  # noqa: PLC0415

    stores = _stores(entry)
    if stores is None or stores.household.condition is not StoreCondition.READY:
        raise PersonSetupError(ERR_NOT_SAVED)
    outcome: list[Any] = []
    save = recorded(change, by, native_label(hass))

    def _apply(content: dict[str, Any]) -> None:
        outcome.append(save(content))

    async with stores.configuration_lock:
        result = await stores.async_commit(STORE_HOUSEHOLD, _apply)
        if not result.verified:
            raise PersonSetupError(ERR_NOT_SAVED)
        recovery = recovery_for(hass, entry.entry_id)
        if recovery is not None:
            await recovery.async_reconcile(entry)
    return outcome[0] if outcome else None


async def async_update_setup(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    changes: Mapping[str, Any],
    confirmed: str | None = None,
) -> None:
    """Set a Person's Role or Minor, or clear the earlier Needs a Caretaker mark (admins).

    Explicit designations only, never inferred (DL-231 clauses 1 and 2; DL-234). A
    caretaker relationship whose basis this change ends (the caretaker loses the Household
    role or becomes a Minor) stays recorded but gives no standing, and its grant has no
    effect; the subject's consent is never changed. A change that removes access somebody
    has now raises ``AccessReviewRequired`` until ``confirmed`` names that review.
    """
    from .permission_impact import async_require_confirmation  # noqa: PLC0415

    _require_admin(user)
    _require_person(hass, person_id)
    at = _now()
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    if household is None or (trust is None and "household_role" in changes):
        # Who would lose access can't be told, so a role is never changed blind.
        raise PersonSetupError(ERR_NOT_SAVED)
    changed = copy.deepcopy(dict(household))
    try:
        apply_setup(changed, person_id=person_id, changes=changes, actor=user.id, at=at)
        await async_require_confirmation(
            hass, entry, (household, trust or {}), (changed, trust or {}), confirmed
        )
    except ValueError as err:
        raise PersonSetupError(ERR_NOT_SAVED) from err
    await async_commit_household(
        hass,
        entry,
        lambda content: apply_setup(
            content, person_id=person_id, changes=changes, actor=user.id, at=at
        ),
        by=SavedBy(user.id, at),
    )
    # The Role decides whether they have an agent, and Minor what it is told (DL-243).
    await _async_sync_agents(hass, entry, user.id)


async def _async_sync_agents(hass: HomeAssistant, entry: HTBWConfigEntry, actor: str) -> None:
    # Imported here: conversation_agents uses this module's commit path.
    from .conversation_agents import async_sync_agents  # noqa: PLC0415

    await async_sync_agents(hass, entry, actor=actor)


def _operations_chosen(operations: list[str]) -> list[str]:
    """The operations an administrator selected; only grantable ones (DL-233 clause 4)."""
    chosen = list(dict.fromkeys(operations))
    if not all(op in GRANTABLE_OPERATIONS for op in chosen):
        raise PersonSetupError(ERR_INVALID)
    return chosen


def _eligible_roles(entry: HTBWConfigEntry) -> frozenset[str]:
    """The caretaker-eligible roles now (DL-237); none if the registry cannot be read."""
    try:
        return caretaker_eligible_roles(household_content(entry) or {})
    except ValueError:
        return frozenset()


def _relationship_for(
    entry: HTBWConfigEntry, person_id: str, relationship_id: str
) -> tuple[Any, Any]:
    """The Person's active caretaker relationship ``relationship_id`` and every Setup."""
    content = household_content(entry) or {}
    try:
        setups = people_setup(content)
        found = next((r for r in relationships(content) if r.key == relationship_id), None)
    except ValueError as err:
        raise PersonSetupError(ERR_NOT_SAVED) from err
    if found is None or not found.active or not found.for_person or found.subject_id != person_id:
        raise PersonSetupError(ERR_NO_RELATIONSHIP)
    return found, setups


async def _async_write_operations(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    *,
    relationship: Any,
    operations: list[str],
    actor: str,
    at: str,
) -> None:
    """Write the relationship's grant to ``htbw.trust`` (one verified write, CR-2).

    Raises ``PersonSetupError(permissions_not_saved)`` when the trust Store cannot take
    the write: nothing in ``htbw.trust`` changed then.
    """
    stores = _stores(entry)
    if stores is None or _trust_content(stores) is None:
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED)

    def _change(content: dict[str, Any]) -> None:
        apply_operations(
            content,
            relationship_id=relationship.key,
            subject_id=relationship.subject_id,
            grantee_id=relationship.caretaker_id,
            operations=operations,
            actor=actor,
            at=at,
        )

    try:
        result = await stores.async_commit(STORE_TRUST, _change)
    except (GrantError, ValueError) as err:
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED) from err
    if not result.verified:
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED)


async def async_assign_caretaker(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    caretaker_id: str,
    scopes: list[str],
) -> str:
    """Assign a Person's caretaker, responsible for the Person's consent (DL-235).

    Whoever may change the Person's page (DL-262). The relationship records
    accountability; with the Voice Identity scope, the same save issues its
    DL-57 grant for exactly the consent operations (``CONSENT_OPERATIONS``),
    attributed to this user. Nothing else is granted.
    The relationship is saved first: if the grant cannot then be saved, the caretaker
    stays assigned with no permissions and ``permissions_not_saved`` is raised, so no
    grant ever exists without its relationship and the card offers to give it again.
    Returns the relationship key.
    """
    _require_change(hass, entry, user, person_id)
    _require_person(hass, person_id)
    _require_person(hass, caretaker_id)
    chosen = list(CONSENT_OPERATIONS) if SCOPE_VOICE_IDENTITY in scopes else []
    stores = _stores(entry)
    if chosen and (stores is None or _trust_content(stores) is None):
        # Refused before anything is written: the caretaker is not half saved.
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED)
    at = _now()

    def _assign(content: dict[str, Any]) -> str:
        _require_change(hass, entry, user, person_id)
        return apply_assignment(
            content,
            subject_id=person_id,
            caretaker_id=caretaker_id,
            scopes=scopes,
            actor=user.id,
            at=at,
        )

    key: str = await async_commit_household(hass, entry, _assign)
    if chosen:
        relationship, _ = _relationship_for(entry, person_id, key)
        await _async_write_operations(
            hass, entry, relationship=relationship, operations=chosen, actor=user.id, at=at
        )
    return key


async def async_set_caretaker_operations(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    relationship_id: str,
    operations: list[str],
) -> None:
    """Change the operations a caretaker holds for the Person (DL-262).

    Removing an operation takes effect at once; removing every operation revokes the
    grant. Adding one needs a relationship that gives standing now (the caretaker holds
    the Household role and is not a Minor, DL-233 clause 3, DL-234). A caretaker never adds
    one to their own: an administrator who took it away would otherwise be undone.
    """
    _require_change(hass, entry, user, person_id)
    chosen = _operations_chosen(operations)
    relationship, setups = _relationship_for(entry, person_id, relationship_id)
    stores = _stores(entry)
    content = _trust_content(stores)
    if content is None:
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED)
    try:
        held = {
            op
            for g in grants(content)
            if g.active and g.relationship_id == relationship.key
            for op in g.operations
        }
    except ValueError as err:
        raise PersonSetupError(ERR_PERMISSIONS_NOT_SAVED) from err
    if (
        set(chosen) - held
        and not user.is_admin
        and (relationship.caretaker_id == linked_person_id(hass, user))
    ):
        raise PersonSetupError(ERR_NOT_ADMIN)
    if set(chosen) - held and (
        inactive_reason(
            relationship, setups, lambda pid: person_exists(hass, pid), _eligible_roles(entry)
        )
        is not None
    ):
        raise PersonSetupError(ERR_NOT_ELIGIBLE)
    await _async_write_operations(
        hass, entry, relationship=relationship, operations=chosen, actor=user.id, at=_now()
    )


async def _async_end_grants(
    entry: HTBWConfigEntry, relationship_ids: list[str], actor: str, basis: str
) -> bool:
    """Record the revocation of every grant resting on these relationships.

    True when nothing was left in force or the revocation was saved. The relationships
    have already ended, so these grants were already ineffective.
    """
    stores = _stores(entry)
    content = _trust_content(stores)
    if stores is None or content is None:
        return False
    try:
        outstanding = [
            g for g in grants(content) if g.active and g.relationship_id in set(relationship_ids)
        ]
    except ValueError:
        return False
    if not outstanding:
        return True
    at = _now()

    def _change(content: dict[str, Any]) -> None:
        apply_relationship_ended(
            content, relationship_ids=relationship_ids, actor=actor, at=at, basis=basis
        )

    result = await stores.async_commit(STORE_TRUST, _change)
    return result.verified


async def async_revoke_caretaker(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    relationship_id: str,
) -> None:
    """Remove one of the Person's caretakers (DL-262); every other caretaker is untouched.

    The relationship ends first, which ends its grant's effect at once; then the grant's
    revocation is recorded. If that second write fails, the caretaker still cannot act,
    ``permissions_revocation_pending`` is raised, and reconciliation records it later.
    The Person's consent is never changed (DL-232 clause 3).
    """
    _require_change(hass, entry, user, person_id)
    _relationship_for(entry, person_id, relationship_id)
    at = _now()

    def _revoke(content: dict[str, Any]) -> None:
        _require_change(hass, entry, user, person_id)
        apply_revocation(content, key=relationship_id, actor=user.id, at=at)

    await async_commit_household(hass, entry, _revoke)
    if not await _async_end_grants(entry, [relationship_id], user.id, REVOKED_RELATIONSHIP_ENDED):
        raise PersonSetupError(ERR_REVOCATION_PENDING)


async def async_reconcile_grants(entry: HTBWConfigEntry) -> None:
    """Revoke every grant in force whose relationship is no longer active (at setup).

    Such a grant is already ineffective, because authority needs an active relationship;
    this records it, with the basis the relationship ended on.
    """
    content = household_content(entry)
    trust = _trust_content(_stores(entry))
    if content is None or trust is None:
        return
    try:
        by_key = {r.key: r for r in relationships(content)}
        in_force = [g for g in grants(trust) if g.active]
    except ValueError:
        return
    ended: dict[str, list[str]] = {}
    for grant in in_force:
        relationship = by_key.get(grant.relationship_id)
        if relationship is not None and relationship.active:
            continue
        removed = (
            relationship is not None
            and relationship.revoked is not None
            and relationship.revoked.get("basis") == RELATIONSHIP_PERSON_REMOVED
        )
        basis = REVOKED_PERSON_REMOVED if removed else REVOKED_RELATIONSHIP_ENDED
        ended.setdefault(basis, []).append(grant.relationship_id)
    for basis, keys in ended.items():
        if not await _async_end_grants(entry, keys, ACTOR_HOME_ASSISTANT, basis):
            _LOGGER.warning("BehavesWell Core could not record an ended caretaker grant")


async def _async_revoke_for_removed_people(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Revoke every active caretaker relationship whose subject or caretaker was deleted."""
    content = household_content(entry)
    if content is None:
        return
    try:
        active = [r for r in relationships(content) if r.active]
    except ValueError:
        return
    registry = er.async_get(hass)
    gone = [
        r.key
        for r in active
        if (r.for_person and not _person_exists(hass, registry, r.subject_id))
        or not _person_exists(hass, registry, r.caretaker_id)
    ]
    if not gone:
        return
    at = _now()

    def _revoke(content: dict[str, Any]) -> None:
        for key in gone:
            apply_revocation(
                content,
                key=key,
                actor=ACTOR_HOME_ASSISTANT,
                at=at,
                basis=RELATIONSHIP_PERSON_REMOVED,
            )

    try:
        await async_commit_household(hass, entry, _revoke)
    except PersonSetupError:
        _LOGGER.warning("BehavesWell Core could not record a deleted Person's caretaker change")
        return
    if not await _async_end_grants(entry, gone, ACTOR_HOME_ASSISTANT, REVOKED_PERSON_REMOVED):
        _LOGGER.warning("BehavesWell Core could not record a deleted Person's ended grant")


async def _async_end_connections_for_removed_people(
    hass: HomeAssistant, entry: HTBWConfigEntry
) -> None:
    """End a deleted Person's own connections and PIN: none stays usable without them (DL-139)."""
    stores = _stores(entry)
    content = _trust_content(stores)
    if stores is None or content is None:
        return
    registry = er.async_get(hass)
    try:
        held = {c.person_id for c in connections(content) if c.active} | set(
            assist_records(content)
        )
        gone = {p for p in held if not _person_exists(hass, registry, p)}
    except ValueError:
        _LOGGER.error("BehavesWell Core Person connections do not have the expected shape")
        return
    if not gone:
        return
    at = _now()

    def _end(content: dict[str, Any]) -> None:
        end_for_people(content, gone, actor=ACTOR_HOME_ASSISTANT, at=at)
        # Their PIN, and what they called their trackers (DL-287).
        forget_people(content, gone)

    result = await stores.async_commit(STORE_TRUST, _end)
    if not result.verified:
        _LOGGER.warning("BehavesWell Core could not record a deleted Person's ended connections")


async def async_reconcile_removed_people(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Act on Persons Home Assistant deleted: consent, Contract D, caretakers and connections.

    A granted consent is withdrawn and Contract D starts; every caretaker relationship
    naming the Person, as subject or caretaker, is revoked (DL-231 clause 5), and so is
    every grant resting on one (DL-233). Only a
    Person with neither an entity registry entry nor a live state counts as deleted, so
    a Person whose integration has not loaded yet is never affected.
    """
    await _async_revoke_for_removed_people(hass, entry)
    await async_reconcile_grants(entry)
    await _async_end_connections_for_removed_people(hass, entry)
    stores = _stores(entry)
    content = _trust_content(stores)
    if stores is None or content is None:
        return
    try:
        granted = [r for r in records(content) if r.state is ConsentState.GRANTED]
    except ValueError:
        return
    registry = er.async_get(hass)
    for record in granted:
        if _person_exists(hass, registry, record.person_id):
            continue
        at = _now()
        person_id = record.person_id

        def _change(content: dict[str, Any], person_id: str = person_id, at: str = at) -> str:
            return apply_decision(
                content,
                person_id=person_id,
                decision=ConsentDecision.WITHDRAW,
                actor=ACTOR_HOME_ASSISTANT,
                at=at,
                basis=BASIS_PERSON_REMOVED,
                surface=SURFACE_HOME_ASSISTANT_PEOPLE,
            )

        try:
            _, operation_id = await async_commit_with_deletion(stores, person_id, _change)
        except ConsentError:
            _LOGGER.warning("BehavesWell Core could not record a deleted Person's withdrawal")
            continue
        await async_resume_deletion(stores, operation_id)


def _consent_to_nothing(entry: HTBWConfigEntry) -> list[str]:
    """People whose consent stands with no Voiceprint and no unfinished enrollment (DL-265).

    Only an available App reporting on the household's selected storage says so; unknown is
    never "nothing", and nothing is decided while a restored backup is being checked.
    """
    stores = _stores(entry)
    evidence = getattr(getattr(entry, "runtime_data", None), "voice_evidence", None)
    content = _trust_content(stores)
    if content is None or evidence is None or restore_pending(entry):
        return []
    if evidence.storage_selection_pending or evidence.removal_in_progress:
        return []
    reported = evidence.reported_person_ids()
    if reported is None:
        return []
    before = dt_util.utcnow() - CONSENT_WITHOUT_ENROLLMENT
    try:
        return [
            r.person_id
            for r in records(content)
            if r.state is ConsentState.GRANTED
            and r.person_id not in reported
            and (at := dt_util.parse_datetime(r.decided_at or "")) is not None
            and at <= before
        ]
    except ValueError:
        return []


async def async_end_consent_to_nothing(entry: HTBWConfigEntry) -> None:
    """End each consent that has nothing left to be consent to (DL-265).

    Voice Identity consent is the right to have a Voiceprint and use it as evidence. Once an
    unfinished enrollment has expired there is neither, so enrolling starts over, consent
    included. Checked again on a fresh report while no enrollment runs. The usual withdrawal
    is recorded, so Contract D confirms that nothing is left.
    """
    stores = _stores(entry)
    if stores is None or not _consent_to_nothing(entry):
        return
    evidence = entry.runtime_data.voice_evidence
    operations: list[str | None] = []
    async with evidence.enrollment_lock:
        await evidence.async_refresh()
        for person_id in _consent_to_nothing(entry):
            at = _now()

            def _change(content: dict[str, Any], person_id: str = person_id, at: str = at) -> str:
                return apply_decision(
                    content,
                    person_id=person_id,
                    decision=ConsentDecision.WITHDRAW,
                    actor=ACTOR_BEHAVESWELL,
                    at=at,
                    basis=BASIS_NOT_ENROLLED,
                    surface=SURFACE_VOICE_ENROLLMENT,
                )

            try:
                _, operation_id = await async_commit_with_deletion(stores, person_id, _change)
            except ConsentError:
                _LOGGER.warning("BehavesWell Core could not end a consent with no enrollment")
                continue
            operations.append(operation_id)
    # Contract D takes the same lock.
    for operation_id in operations:
        await async_resume_deletion(stores, operation_id)


@callback
def async_track_removed_people(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Reconcile whenever Home Assistant deletes a Person.

    Home Assistant removes the entity registry entry first, and the Person's state may still
    be there when that event arrives, so both removals are followed: whichever comes last
    finds the Person gone. A state that goes while the registry entry stays is a Person who
    is not loaded, and nothing happens.
    """

    async def _async_handle(
        event: Event[er.EventEntityRegistryUpdatedData] | Event[EventStateChangedData],
    ) -> None:
        if getattr(entry, "runtime_data", None) is None:
            return
        await async_reconcile_removed_people(hass, entry)
        # Their conversation agent goes with them (DL-243).
        await _async_sync_agents(hass, entry, ACTOR_HOME_ASSISTANT)

    @callback
    def _is_person_removal(event_data: er.EventEntityRegistryUpdatedData) -> bool:
        return event_data["action"] == "remove" and event_data["entity_id"].startswith(
            f"{PERSON_DOMAIN}."
        )

    entry.async_on_unload(
        hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, _async_handle, event_filter=_is_person_removal
        )
    )
    entry.async_on_unload(async_track_state_removed_domain(hass, PERSON_DOMAIN, _async_handle))
