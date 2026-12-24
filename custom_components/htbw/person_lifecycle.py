"""The governed Person lifecycle coordinator (WP-21, CAP-021; Issue #225; DL-228).

One coordinator for every BehavesWell-owned Person lifecycle change, so that no work
package grows a cleanup path of its own (DL-228; WP-21 owns the reset entry point). Today
it coordinates the only BehavesWell-owned Person data that exists, the DL-56 Voice
Identity consent record in ``htbw.trust`` (``consent.py``), and its one external cleanup
obligation, Contract D with the Voice Evidence App (identity-contract.md):

- **Consent decisions** are the Person's own (DL-187 clause 3): give, decline, withdraw.
  Withdrawal makes voice evidence ineligible at once, because the consent gate reads the
  record (I3), and commits a Contract D follow-up with the same verified write (CR-4).
- **Remove my Voiceprint** is the Person's own Contract D request; consent is unchanged.
- **A Person deleted in Home Assistant** (its entity registry entry removed: Home
  Assistant's own, confirmed administrator action) withdraws a granted consent with the
  basis ``person_removed`` and triggers Contract D, as the contract lists Person deletion
  among HTBW's triggers. A Person who merely is not loaded yet is never treated as deleted.

Contract D runs through ``VoiceEvidenceManager.async_delete_enrollment``: the App alone
deletes Voiceprints and retained recordings, and BehavesWell records only what the App
confirmed. ``delete_failed`` or an unreachable App leaves the follow-up pending: it is
retried at every setup and on request, Home Assistant Repairs reports it
(``store_pending_unresolved_trust``), and it is never shown as deleted (DL-41). With no
App connection ever provisioned, no App-owned evidence can exist, which is recorded as
``not_required``, never as ``deleted``.

**Remove BehavesWell Setup** (DL-228 clauses 5 to 9) is not offered: its other cleanup
owners (WP-22 to WP-83) and the open administrator-authority and preservation-hold
decisions (GAP-49, GAP-50 / OD-36) are not implemented, and an executable reset waits for
them. When it arrives it extends this coordinator.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .authorization import (
    ATTR_PERSON_ID,
    PERSON_DOMAIN,
    SubjectRelationship,
    subject_relationship,
)
from .consent import (
    BASIS_PERSON_REMOVED,
    SURFACE_HOME_ASSISTANT_PEOPLE,
    ConsentDecision,
    ConsentError,
    ConsentRecord,
    ConsentState,
    DeletionStatus,
    apply_decision,
    find,
    record_deletion_result,
    records,
    request_voiceprint_removal,
)
from .const import STORE_TRUST
from .models import HTBWConfigEntry
from .stores import PENDING_HANDLERS, StoreSet

_LOGGER = logging.getLogger(__name__)

KIND_VOICE_CONTRACT_D = "voice_contract_d"
ACTOR_HOME_ASSISTANT = "home_assistant"

ERR_PROXY_NOT_ESTABLISHED = "proxy_not_established"
ERR_TRUST_UNAVAILABLE = "trust_unavailable"
ERR_NOT_SAVED = "not_saved"
ERR_NO_DELETION = "no_deletion_outstanding"


def _stores(entry: HTBWConfigEntry) -> StoreSet | None:
    stores = getattr(getattr(entry, "runtime_data", None), "stores", None)
    return stores if isinstance(stores, StoreSet) else None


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


def _now() -> str:
    return dt_util.utcnow().isoformat()


def _require_self(hass: HomeAssistant, user: User, person_id: str) -> None:
    """Consent and Voiceprint decisions are the Person's own (DL-187 clause 3).

    Anyone else is refused; administrator status is never proxy authority (DL-57).
    """
    if subject_relationship(hass, user, person_id) is not SubjectRelationship.SELF:
        raise ConsentError(ERR_PROXY_NOT_ESTABLISHED)


def _require_stores(entry: HTBWConfigEntry) -> StoreSet:
    stores = _stores(entry)
    if stores is None or _trust_content(stores) is None:
        raise ConsentError(ERR_TRUST_UNAVAILABLE)
    return stores


def _operation_for(stores: StoreSet, key: str) -> Mapping[str, Any] | None:
    return next(
        (
            op
            for op in stores.stores[STORE_TRUST].pending_operations
            if op.get("kind") == KIND_VOICE_CONTRACT_D and op.get("record") == key
        ),
        None,
    )


async def _async_commit_with_deletion(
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


async def async_decide(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    decision: ConsentDecision,
) -> None:
    """Record the Person's own consent decision; withdrawal starts Contract D at once."""
    _require_self(hass, user, person_id)
    stores = _require_stores(entry)
    at = _now()

    def _change(content: dict[str, Any]) -> str:
        return apply_decision(content, person_id=person_id, decision=decision, actor=user.id, at=at)

    if decision is ConsentDecision.WITHDRAW:
        _, operation_id = await _async_commit_with_deletion(stores, person_id, _change)
        await _async_resume(stores, operation_id)
        return

    def _record_only(content: dict[str, Any]) -> None:
        _change(content)

    result = await stores.async_commit(STORE_TRUST, _record_only)
    if not result.verified:
        raise ConsentError(ERR_NOT_SAVED)


async def async_remove_voiceprint(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> None:
    """The Person's own Remove my Voiceprint: Contract D, consent unchanged (I1)."""
    _require_self(hass, user, person_id)
    stores = _require_stores(entry)
    at = _now()
    _, operation_id = await _async_commit_with_deletion(
        stores,
        person_id,
        lambda content: request_voiceprint_removal(content, person_id=person_id, at=at),
    )
    await _async_resume(stores, operation_id)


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
    await _async_resume(stores, str(operation["id"]))


async def _async_resume(stores: StoreSet, operation_id: str | None) -> None:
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


async def async_reconcile_removed_people(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Withdraw granted consent of Persons Home Assistant deleted, and start Contract D.

    Only a Person with neither an entity registry entry nor a live state counts as
    deleted, so a Person whose integration has not loaded yet is never affected.
    """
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
            _, operation_id = await _async_commit_with_deletion(stores, person_id, _change)
        except ConsentError:
            _LOGGER.warning("BehavesWell Core could not record a deleted Person's withdrawal")
            continue
        await _async_resume(stores, operation_id)


@callback
def async_track_removed_people(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Reconcile whenever Home Assistant removes a Person's entity registry entry."""

    async def _async_handle(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        if getattr(entry, "runtime_data", None) is None:
            return
        await async_reconcile_removed_people(hass, entry)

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
