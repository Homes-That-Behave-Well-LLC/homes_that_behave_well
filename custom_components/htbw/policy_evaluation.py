"""May this happen, and may it be said here (WP-24, CAP-025; DL-34, DL-57, DL-72, DL-126).

Operational Trust's two decisions, as pure rules over ``htbw.household`` and ``htbw.trust``.
Nothing here performs an action, reads a device, identifies anybody or chooses a speaker.

**Access** (``evaluate_access``). Each scope that applies gives one ruling, and
``combine`` puts them together exactly as DL-126 clause 7 says:

1. any ``prohibited`` is ``prohibited``;
2. else any ``undecidable`` is ``undecidable``, which is never shown as permitted;
3. else every confirmation and escalation is required, each on its own;
4. only when every scope permits is the outcome ``permitted``.

The rulings kept with a decision say which scope restricted it and why.

**Can it happen at all** is a different question (DL-41): for something that is not installed,
not set up or cannot do the operation, Operational Trust evaluates nothing. The decision then
has no outcome, and is never told to the household as a refusal.

**Disclosure** (``evaluate_disclosure``) is separate: that somebody may have the content does
not mean it may be said where others can hear it. The audience identifies nobody and keeps its
uncertainty; nothing detected is never taken as nobody there. Uncertainty changes how the
content may be delivered, never who may have it.

**A request made by voice** is what this evaluates. Somebody signed in to Home Assistant is known
without evidence from a Room, so the app and the panel ask for the role's permission and nothing
more (DL-258).

**Evidence first, then the phone** (DL-259). Where the capability confirms who asks, evidence that
reaches the level set for the device or service is enough by itself. When it falls short, or a 2nd
approval is set, the person approves on their own phone or tablet; ``AccessDecision.approver``
says whose. An approval answers one request and never changes how sure Identity is. For a shared
device with nobody known there is no one to ask, and the likeliest Person is never guessed.

**A required strength is never lowered.** Approval on a device has no verified mechanism yet
(DL-40), so an operation that needs one cannot be confirmed now (``AccessDecision.confirmable``).

Not evaluated here: what a Room exposes, household mode, quiet times and the autonomy level.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from .function_permissions import OPERATION_VIEW, FunctionOutcome, evaluate_function
from .home_resources import home_resources
from .person_connections import connections
from .restore_integrity import PURPOSE_CONNECTION
from .restore_state import paused
from .security_levels import (
    BAND_NONE,
    BANDS,
    CONFIRM_AUTHENTICATED,
    CONFIRM_NONE,
    CONFIRM_VERBAL,
    OWNER_HOME,
    SHARED_OWNERS,
    operation_risk,
    own_resource,
    required_level,
    split_level,
)
from .vocabulary import RISK_CONVENIENCE


class Outcome(StrEnum):
    """What Operational Trust decides (operational-trust-contract.md)."""

    PERMITTED = "permitted"
    PROHIBITED = "prohibited"
    WITH_CONFIRMATION = "permitted_with_confirmation"
    WITH_ESCALATION = "permitted_with_escalation"
    UNDECIDABLE = "undecidable"


class Scope(StrEnum):
    """Where a ruling comes from."""

    HOME = "home"  # the household's permission for the role
    PERSON = "person"  # whose the device or service is
    ACTION_RISK = "action_risk"  # how sure to be who is asking


class Reason(StrEnum):
    """Why a ruling restricts, or why nothing was evaluated."""

    NOT_PERMITTED = "not_permitted"
    IGNORED = "ignored"
    NOT_REVIEWED = "not_reviewed"
    RESTORE_REVIEW = "restore_review"
    CONFIGURATION_UNAVAILABLE = "configuration_unavailable"
    ANOTHER_PERSONS = "another_persons"
    IDENTITY_UNRESOLVED = "identity_unresolved"
    IDENTITY_AMBIGUOUS = "identity_ambiguous"
    IDENTITY_BELOW_LEVEL = "identity_below_level"
    APPROVAL_REQUIRED = "approval_required"
    # Nothing was evaluated: it cannot happen at all (DL-41).
    CAPABILITY_UNAVAILABLE = "capability_unavailable"
    NOT_SET_UP = "not_set_up"
    NOT_APPLICABLE = "not_applicable"


# The strengths a verified mechanism exists for (DL-40; Issue #146 item 10). Approval on the
# person's own phone or tablet is the approved mechanism for ``authenticated`` (DL-257). It is
# added here only once it is built and has passed a test on real devices.
VERIFIED_CONFIRMATIONS = frozenset({CONFIRM_VERBAL})


class IdentityState(StrEnum):
    """What Identity established for this interaction."""

    KNOWN = "known"
    UNKNOWN = "unknown"
    AMBIGUOUS = "ambiguous"


@dataclass(frozen=True, slots=True)
class CurrentIdentity:
    """The current identity assertion: a Person and a band only when somebody is known."""

    state: IdentityState = IdentityState.UNKNOWN
    person_id: str | None = None
    band: str | None = None

    def __post_init__(self) -> None:
        """Refuse a candidate nobody resolved, and a band that is not Identity's to give."""
        known = self.state is IdentityState.KNOWN
        if known != bool(self.person_id) or known != (self.band in BANDS[1:]):
            raise ValueError("Only a known Person has an identifier and a band")


@dataclass(frozen=True, slots=True)
class Ruling:
    """What one scope says; ``confirmation`` is the strength it asks for."""

    scope: Scope
    outcome: Outcome
    reason: Reason | None = None
    confirmation: str = CONFIRM_NONE


@dataclass(frozen=True, slots=True)
class AccessDecision:
    """The combined outcome and every ruling behind it.

    ``outcome`` is None when nothing was evaluated because it cannot happen at all;
    ``unavailable`` then says why. ``approver`` is the Person whose own device is asked, when
    an approval is needed.
    """

    outcome: Outcome | None
    rulings: tuple[Ruling, ...] = ()
    unavailable: Reason | None = None
    approver: str | None = None

    @property
    def confirmations(self) -> tuple[str, ...]:
        """Every confirmation still needed: one never stands in for another."""
        if self.outcome not in (Outcome.WITH_CONFIRMATION, Outcome.WITH_ESCALATION):
            return ()
        return tuple(r.confirmation for r in self.rulings if r.confirmation != CONFIRM_NONE)

    @property
    def confirmable(self) -> bool:
        """Whether each confirmation needed has a verified way to be given."""
        return bool(self.confirmations) and set(self.confirmations) <= VERIFIED_CONFIRMATIONS


def combine(rulings: Iterable[Ruling]) -> AccessDecision:
    """The most restrictive combination of every applicable scope (DL-126 clause 7).

    With both kinds of requirement the outcome is an escalation and the rulings keep both.
    No ruling at all is ``undecidable``: silence is never permission.
    """
    given = tuple(rulings)
    outcomes = {ruling.outcome for ruling in given}
    for outcome in (
        Outcome.PROHIBITED,
        Outcome.UNDECIDABLE,
        Outcome.WITH_ESCALATION,
        Outcome.WITH_CONFIRMATION,
        Outcome.PERMITTED,
    ):
        if outcome in outcomes:
            return AccessDecision(outcome, given)
    return AccessDecision(Outcome.UNDECIDABLE)


def _unavailable(reason: Reason) -> AccessDecision:
    return AccessDecision(None, unavailable=reason)


_ROLE_RULINGS: dict[FunctionOutcome, tuple[Outcome, Reason | None]] = {
    FunctionOutcome.ROLE_PERMITS: (Outcome.PERMITTED, None),
    FunctionOutcome.NOT_PERMITTED: (Outcome.PROHIBITED, Reason.NOT_PERMITTED),
    FunctionOutcome.NO_ROLE: (Outcome.PROHIBITED, Reason.NOT_PERMITTED),
    FunctionOutcome.FUNCTION_IGNORED: (Outcome.PROHIBITED, Reason.IGNORED),
    FunctionOutcome.FUNCTION_NEW: (Outcome.PROHIBITED, Reason.NOT_REVIEWED),
    FunctionOutcome.RESTORE_REVIEW: (Outcome.UNDECIDABLE, Reason.RESTORE_REVIEW),
}


def _owner_ruling(
    trust: Mapping[str, Any], owner: str, connection: str, capability: str, who: CurrentIdentity
) -> Ruling:
    """A Person's own is used by that Person only; no role and no relationship opens it.

    With nobody known it is still theirs to approve (``_certainty_ruling``).
    """
    if (connection, PURPOSE_CONNECTION, capability) in paused(trust):
        return Ruling(Scope.PERSON, Outcome.UNDECIDABLE, Reason.RESTORE_REVIEW)
    if who.state is IdentityState.KNOWN and who.person_id != owner:
        return Ruling(Scope.PERSON, Outcome.PROHIBITED, Reason.ANOTHER_PERSONS)
    return Ruling(Scope.PERSON, Outcome.PERMITTED)


def _unresolved(who: CurrentIdentity) -> Reason:
    if who.state is IdentityState.AMBIGUOUS:
        return Reason.IDENTITY_AMBIGUOUS
    return Reason.IDENTITY_UNRESOLVED


def _certainty_ruling(level: str, who: CurrentIdentity, approver: str | None) -> Ruling:
    """Enough evidence permits; too little asks ``approver`` to approve on their own device."""
    band, approval = split_level(level)
    if approval:
        reason = Reason.APPROVAL_REQUIRED if who.band is not None else _unresolved(who)
    elif who.band is not None:
        if BANDS.index(who.band) >= BANDS.index(band):
            return Ruling(Scope.ACTION_RISK, Outcome.PERMITTED)
        reason = Reason.IDENTITY_BELOW_LEVEL
    elif approver is None and band == BAND_NONE:
        return Ruling(Scope.ACTION_RISK, Outcome.PERMITTED)
    else:
        reason = _unresolved(who)
    if approver is None:
        return Ruling(Scope.ACTION_RISK, Outcome.UNDECIDABLE, reason)
    return Ruling(Scope.ACTION_RISK, Outcome.WITH_CONFIRMATION, reason, CONFIRM_AUTHENTICATED)


def evaluate_access(
    household: Mapping[str, Any] | None,
    trust: Mapping[str, Any] | None,
    catalog: Mapping[str, Iterable[str]] | None,
    *,
    who: CurrentIdentity,
    owner: str,
    capability: str,
    resource: str,
    operation: str,
) -> AccessDecision:
    """Whether ``who`` may do one operation on one device or service.

    ``owner`` is ``OWNER_HOME``, ``OWNER_PLACE`` for a shared device in a Room, ``OWNER_GUEST``,
    or a Person, and ``resource`` what its level is kept under (``security_levels``); that a Room
    has the device is the caller's to establish. General Knowledge is each one's own.
    ``catalog`` is what is available now (``capability_catalog.effective_operations``). Somebody
    Identity did not resolve has the Guest role and is never taken for the likeliest Person.
    What is a Person's own names who to ask, so then that Person's role is the one that counts,
    and nothing is permitted until they approve. Records that are missing or
    malformed are ``undecidable``. Raises ``ValueError`` for an unknown capability or operation.
    """
    personal = owner not in SHARED_OWNERS
    own = resource == own_resource(capability, owner)
    approver = who.person_id or (owner if personal else None)
    role = evaluate_function(
        household,
        trust,
        catalog,
        resolved_person_id=approver,
        function=capability,
        operation=operation,
    )
    unreadable = combine(
        [Ruling(Scope.HOME, Outcome.UNDECIDABLE, Reason.CONFIGURATION_UNAVAILABLE)]
    )
    if role.outcome is FunctionOutcome.CONFIGURATION_UNAVAILABLE or household is None:
        return unreadable
    if role.outcome is FunctionOutcome.FUNCTION_UNAVAILABLE or trust is None:
        return _unavailable(Reason.CAPABILITY_UNAVAILABLE)
    if role.outcome is FunctionOutcome.NOT_APPLICABLE:
        return _unavailable(Reason.NOT_APPLICABLE)
    outcome, reason = _ROLE_RULINGS[role.outcome]
    rulings = [Ruling(Scope.HOME, outcome, reason)]
    try:
        if own and personal:
            held = True
            if who.person_id not in (None, owner):
                rulings.append(Ruling(Scope.PERSON, Outcome.PROHIBITED, Reason.ANOTHER_PERSONS))
        elif own or (not personal and owner != OWNER_HOME):
            held = True
        elif owner == OWNER_HOME:
            held = any(
                group.capability == capability and resource in group.resources
                for group in home_resources(household).vocabulary
            )
        else:
            connection = next(
                (
                    c.key
                    for c in connections(trust)
                    if c.active
                    and (c.person_id, c.capability, c.resource) == (owner, capability, resource)
                ),
                None,
            )
            held = connection is not None
            if connection is not None:
                rulings.append(_owner_ruling(trust, owner, connection, capability, who))
        level = required_level(
            trust, owner=owner, capability=capability, resource=resource, operation=operation
        )
    except ValueError:
        return unreadable
    if not held:
        return _unavailable(Reason.NOT_SET_UP)
    decision = combine([*rulings, _certainty_ruling(level, who, approver)])
    return replace(decision, approver=approver) if decision.confirmations else decision


# --- Disclosure ------------------------------------------------------------------------------


class AudienceCondition(StrEnum):
    """How well it is known who could perceive an answer; each uncertainty is kept (DL-72)."""

    ESTABLISHED = "established"
    UNRESOLVED_PLURALITY = "unresolved_plurality"
    UNKNOWN = "unknown"
    DETECTION_UNAVAILABLE = "detection_unavailable"
    CONTRADICTORY = "contradictory"


@dataclass(frozen=True, slots=True)
class Audience:
    """Who could perceive the answer on the proposed surface, from what is already accepted.

    ``people`` are the known People there; ``unidentified`` is whether somebody else is too.
    """

    condition: AudienceCondition = AudienceCondition.UNKNOWN
    people: frozenset[str] = frozenset()
    unidentified: bool = False

    @property
    def certain(self) -> bool:
        """Whether everybody there is known. Nobody detected is not nobody there."""
        return (
            self.condition is AudienceCondition.ESTABLISHED
            and bool(self.people)
            and not self.unidentified
        )


class Disclosure(StrEnum):
    """What may be conveyed on the proposed surface (operational-trust.md)."""

    ALLOWED = "allowed"
    REQUIRES_CONFIRMATION = "requires_confirmation"
    NOT_APPROPRIATE = "not_appropriate"
    PRIVATE_DELIVERY = "private_delivery_available"
    ACCESS_DENIED = "access_denied"
    INSUFFICIENT = "identity_or_audience_insufficient"


def is_private(capability: str, *, marked_private: bool = False) -> bool:
    """Whether what the capability tells is only for those who may have it.

    By its declared class, or because the item itself is marked private. An item without a
    mark is never public for that reason: its capability's class still counts.
    """
    return marked_private or operation_risk(capability, OPERATION_VIEW) != RISK_CONVENIENCE


def eligible_listeners(
    household: Mapping[str, Any] | None,
    trust: Mapping[str, Any] | None,
    catalog: Mapping[str, Iterable[str]] | None,
    *,
    owner: str,
    capability: str,
    people: Set[str],
) -> frozenset[str]:
    """Of these People, those the content may be told to: its owner, or for what is
    shared each one whose role may view it."""
    if owner not in SHARED_OWNERS:
        return frozenset(people & {owner})
    return frozenset(
        person
        for person in people
        if evaluate_function(
            household,
            trust,
            catalog,
            resolved_person_id=person,
            function=capability,
            operation=OPERATION_VIEW,
        ).outcome
        is FunctionOutcome.ROLE_PERMITS
    )


def evaluate_disclosure(
    access: AccessDecision,
    *,
    private: bool,
    audience: Audience,
    listeners: Set[str],
    private_surface: bool,
) -> Disclosure:
    """Whether content somebody may have can be conveyed on the proposed surface.

    ``listeners`` is ``eligible_listeners`` of the audience; ``private_surface`` is whether a
    qualified private one is available to the requestor. Raises ``ValueError`` when access was
    never evaluated: something unavailable has nothing to tell.
    """
    if access.outcome is None:
        raise ValueError("Nothing unavailable is disclosed")
    if access.outcome is Outcome.PROHIBITED:
        return Disclosure.ACCESS_DENIED
    if access.outcome is Outcome.UNDECIDABLE:
        return Disclosure.INSUFFICIENT
    if private and not (audience.certain and audience.people <= listeners):
        if private_surface:
            return Disclosure.PRIVATE_DELIVERY
        # Somebody known who may not have it is certain, whoever else is there.
        if audience.people - listeners:
            return Disclosure.NOT_APPROPRIATE
        return Disclosure.INSUFFICIENT
    if access.outcome is not Outcome.PERMITTED:
        return Disclosure.REQUIRES_CONFIRMATION
    return Disclosure.ALLOWED
