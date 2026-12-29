"""May this happen, and may it be said here (WP-24, CAP-025; DL-34, DL-72, DL-126).

The rules on synthetic records: every scope's ruling, how they combine, and what may be
conveyed to whom. No device, no identity evidence and no spoken word is involved.
"""

from __future__ import annotations

import itertools
from typing import Any

import pytest

from custom_components.htbw import policy_evaluation as policy
from custom_components.htbw.function_permissions import apply_function_permissions
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.policy_evaluation import (
    AccessDecision,
    Audience,
    AudienceCondition,
    CurrentIdentity,
    Disclosure,
    IdentityState,
    Outcome,
    Reason,
    Ruling,
    Scope,
    combine,
    eligible_listeners,
    evaluate_access,
    evaluate_disclosure,
    is_private,
)
from custom_components.htbw.security_levels import (
    OWNER_GUEST,
    OWNER_HOME,
    OWNER_PLACE,
    apply_confirms,
    apply_security_levels,
    own_resource,
)

AT = "2026-01-01T00:00:00+00:00"
ALEX, SAM, GUEST = "alex", "sam", "visitor"
HOME_CAPABILITIES = {"weather": "w1", "calendar": "c1", "lock": "l1", "climate": "t1"}
CATALOG = {
    "weather": {"view"},
    "calendar": {"view", "control"},
    "climate": {"view", "control"},
    "lock": {"view", "control"},
}


def _known(person: str = ALEX, band: str = "moderate") -> CurrentIdentity:
    return CurrentIdentity(IdentityState.KNOWN, person, band)


UNKNOWN = CurrentIdentity()
AMBIGUOUS = CurrentIdentity(IdentityState.AMBIGUOUS)


@pytest.fixture
def household(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Alex and Sam have the Household role; what the Home has set up is given directly."""
    groups = tuple(NamedResources(c, c, (r,)) for c, r in HOME_CAPABILITIES.items())
    monkeypatch.setattr(
        policy, "home_resources", lambda _content: type("Home", (), {"vocabulary": groups})
    )
    setups = {
        person: type("Setup", (), {"household_role": "household"})() for person in (ALEX, SAM)
    }
    monkeypatch.setattr("custom_components.htbw.person_setup.people_setup", lambda _content: setups)
    return {}


@pytest.fixture
def trust(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Household may do everything, Guest may see the weather, and Alex has a calendar."""
    content: dict[str, Any] = {}
    apply_function_permissions(
        content,
        changes={
            "weather": {"view": ["household", "guest"]},
            "calendar": {"view": ["household"], "control": ["household"]},
            "climate": {"view": ["household"], "control": ["household"]},
            "lock": {"view": ["household"], "control": ["household"]},
        },
        roles=["household", "guest"],
        actor="synthetic",
        at=AT,
    )
    own = type(
        "Connection",
        (),
        {
            "key": "connection~1",
            "active": True,
            "person_id": ALEX,
            "capability": "calendar",
            "resource": "own",
        },
    )()
    monkeypatch.setattr(policy, "connections", lambda _content: [own])
    return content


def _access(
    household: Any,
    trust: Any,
    who: CurrentIdentity,
    capability: str = "calendar",
    *,
    owner: str = OWNER_HOME,
    resource: str | None = None,
    operation: str = "view",
    catalog: Any = CATALOG,
) -> AccessDecision:
    return evaluate_access(
        household,
        trust,
        catalog,
        who=who,
        owner=owner,
        capability=capability,
        resource=resource or HOME_CAPABILITIES[capability],
        operation=operation,
    )


def _reasons(decision: AccessDecision) -> set[Reason]:
    return {r.reason for r in decision.rulings if r.reason is not None}


# Combination (DL-126 clause 7) -----------------------------------------------------------------
RANK = (
    Outcome.PROHIBITED,
    Outcome.UNDECIDABLE,
    Outcome.WITH_ESCALATION,
    Outcome.WITH_CONFIRMATION,
    Outcome.PERMITTED,
)


def test_the_most_restrictive_scope_always_decides_in_any_order() -> None:
    for outcomes in itertools.product(Outcome, repeat=3):
        decision = combine(Ruling(s, o) for s, o in zip(Scope, outcomes, strict=True))
        assert decision.outcome is min(outcomes, key=RANK.index), outcomes
        assert len(decision.rulings) == 3


def test_no_ruling_is_never_permission() -> None:
    assert combine([]).outcome is Outcome.UNDECIDABLE


def test_each_confirmation_is_needed_and_none_replaces_another() -> None:
    verbal = Ruling(Scope.HOME, Outcome.WITH_CONFIRMATION, confirmation="verbal")
    strong = Ruling(Scope.ACTION_RISK, Outcome.WITH_CONFIRMATION, confirmation="strong")
    both = combine([verbal, strong])
    assert both.confirmations == ("verbal", "strong")
    assert not both.confirmable, "no verified mechanism is strong"
    assert combine([verbal]).confirmable
    escalated = combine([verbal, Ruling(Scope.PERSON, Outcome.WITH_ESCALATION)])
    assert escalated.outcome is Outcome.WITH_ESCALATION
    assert escalated.confirmations == ("verbal",)
    refused = combine([verbal, Ruling(Scope.PERSON, Outcome.PROHIBITED)])
    assert not refused.confirmations and not refused.confirmable


# Access ----------------------------------------------------------------------------------------
def test_something_convenient_needs_no_identity(household: Any, trust: Any) -> None:
    for who in (UNKNOWN, AMBIGUOUS, _known(band="low")):
        assert _access(household, trust, who, "weather").outcome is Outcome.PERMITTED


def test_a_phone_approval_is_not_counted_before_it_is_verified() -> None:
    """DL-257 clause 5: approved is not built; until it is proven nothing above spoken counts."""
    assert frozenset({"verbal"}) == policy.VERIFIED_CONFIRMATIONS


def test_comfort_needs_the_permission_and_nothing_more(household: Any, trust: Any) -> None:
    """DL-256: a thermostat is comfort, so only the role decides."""
    low = _access(household, trust, _known(band="low"), "climate", operation="control")
    assert low.outcome is Outcome.PERMITTED
    guest = _access(household, trust, UNKNOWN, "climate", operation="control")
    assert guest.outcome is Outcome.PROHIBITED and _reasons(guest) == {Reason.NOT_PERMITTED}


def _set(trust: Any, level: str, operation: str = "view", capability: str = "calendar") -> None:
    apply_security_levels(
        trust,
        owner=OWNER_HOME,
        groups=[NamedResources("", capability, (HOME_CAPABILITIES[capability],))],
        changes={f"{capability}|": {operation: level}},
        actor="synthetic",
        at=AT,
    )


def test_enough_evidence_is_enough_and_too_little_asks_their_phone(
    household: Any, trust: Any
) -> None:
    """DL-259: the watch, phone and voice together, or an approval; never both, never a yes."""
    sure = _access(household, trust, _known())
    assert sure.outcome is Outcome.PERMITTED and not sure.confirmations
    low = _access(household, trust, _known(band="low"))
    assert low.outcome is Outcome.WITH_CONFIRMATION
    assert _reasons(low) == {Reason.IDENTITY_BELOW_LEVEL}
    assert low.confirmations == ("authenticated",) and low.approver == ALEX
    assert not low.confirmable, "asking a phone is not built yet"


def test_the_level_set_for_it_is_the_one_that_counts(household: Any, trust: Any) -> None:
    _set(trust, "high")
    assert _access(household, trust, _known(band="moderate")).approver == ALEX
    assert _access(household, trust, _known(band="high")).outcome is Outcome.PERMITTED
    _set(trust, "none")
    assert _access(household, trust, _known(band="low")).outcome is Outcome.PERMITTED
    apply_confirms(trust, changes={"calendar": {"view": False}}, actor="s", at=AT)
    _set(trust, "high+approval")
    assert _access(household, trust, _known(band="low")).outcome is Outcome.PERMITTED


@pytest.mark.parametrize("required", ["low", "moderate", "high", "very_high"])
def test_each_established_level_is_met_at_that_level_and_above(
    household: Any, trust: Any, required: str
) -> None:
    """DL-39, DL-260: the setting and the evidence are rated on one scale."""
    _set(trust, required)
    scale = ("low", "moderate", "high", "very_high")
    for band in scale:
        enough = scale.index(band) >= scale.index(required)
        outcome = _access(household, trust, _known(band=band)).outcome
        assert outcome is (Outcome.PERMITTED if enough else Outcome.WITH_CONFIRMATION)


def test_a_second_approval_is_asked_however_sure_the_room_is(household: Any, trust: Any) -> None:
    """DL-257, DL-259: how locks start; one approval covers both."""
    for band in ("low", "very_high"):
        decision = _access(household, trust, _known(band=band), "lock", operation="control")
        assert decision.confirmations == ("authenticated",) and decision.approver == ALEX
        assert _reasons(decision) == {Reason.APPROVAL_REQUIRED}
    _set(trust, "high", "control", "lock")
    sure = _access(household, trust, _known(band="high"), "lock", operation="control")
    assert sure.outcome is Outcome.PERMITTED


def test_a_rooms_device_is_whoevers_role_permits(household: Any, trust: Any) -> None:
    """DL-259: the certainty belongs to the lock; with nobody known there is no one to ask."""
    room = {"owner": OWNER_PLACE, "resource": "front"}
    known = _access(household, trust, _known(SAM, "high"), "lock", operation="control", **room)
    assert known.approver == SAM
    nobody = _access(household, trust, UNKNOWN, "lock", operation="control", **room)
    assert nobody.outcome is Outcome.PROHIBITED and nobody.approver is None
    apply_function_permissions(
        trust,
        changes={"lock": {"control": ["household", "guest"]}},
        roles=["household", "guest"],
        actor="synthetic",
        at=AT,
    )
    nobody = _access(household, trust, UNKNOWN, "lock", operation="control", **room)
    assert nobody.outcome is Outcome.UNDECIDABLE and nobody.approver is None


def test_a_persons_own_stays_theirs_when_nobody_is_confirmed(household: Any, trust: Any) -> None:
    """Turning the question off never changes whose it is or who may hear it."""
    apply_confirms(trust, changes={"calendar": {"view": False}}, actor="s", at=AT)
    own = {"owner": ALEX, "resource": "own"}
    assert _access(household, trust, _known(band="low"), **own).outcome is Outcome.PERMITTED
    assert _access(household, trust, _known(SAM), **own).outcome is Outcome.PROHIBITED
    assert _access(household, trust, UNKNOWN, **own).outcome is not Outcome.PERMITTED
    assert is_private("calendar")


def test_general_knowledge_is_each_ones_own(household: Any, trust: Any) -> None:
    for owner, who, outcome in (
        (ALEX, _known(), Outcome.PERMITTED),
        (ALEX, _known(SAM), Outcome.PROHIBITED),
        (OWNER_GUEST, UNKNOWN, Outcome.PERMITTED),
    ):
        apply_function_permissions(
            trust,
            changes={"ai_conversation": {"control": ["household", "guest"]}},
            roles=["household", "guest"],
            actor="synthetic",
            at=AT,
        )
        decision = _access(
            household,
            trust,
            who,
            "ai_conversation",
            owner=owner,
            resource=own_resource("ai_conversation", owner),
            operation="control",
            catalog={"ai_conversation": {"view", "control"}},
        )
        assert decision.outcome is outcome, (owner, who)


def test_somebody_unresolved_is_a_guest_and_nobody_likely(household: Any, trust: Any) -> None:
    for who, reason in (
        (UNKNOWN, Reason.IDENTITY_UNRESOLVED),
        (AMBIGUOUS, Reason.IDENTITY_AMBIGUOUS),
    ):
        decision = _access(household, trust, who)
        assert decision.outcome is Outcome.PROHIBITED, "Guest has no permission for it"
        assert _reasons(decision) == {Reason.NOT_PERMITTED, reason}
        own = _access(household, trust, who, owner=ALEX, resource="own")
        assert own.outcome is Outcome.WITH_CONFIRMATION and _reasons(own) == {reason}
        assert own.approver == ALEX, "whose it is may approve on their own phone"


def test_a_persons_own_is_theirs_alone(household: Any, trust: Any) -> None:
    mine = _access(household, trust, _known(), owner=ALEX, resource="own")
    assert mine.outcome is Outcome.PERMITTED
    other = _access(household, trust, _known(SAM, "very_high"), owner=ALEX, resource="own")
    assert other.outcome is Outcome.PROHIBITED
    assert _reasons(other) == {Reason.ANOTHER_PERSONS} and other.approver is None


@pytest.mark.parametrize(
    ("key", "owner", "resource"),
    [
        (("function~calendar", "view", "household"), OWNER_HOME, "c1"),
        (("connection~1", "use", "calendar"), ALEX, "own"),
    ],
)
def test_what_a_restore_paused_is_not_in_effect(
    household: Any, trust: Any, key: tuple[str, str, str], owner: str, resource: str
) -> None:
    record, purpose, source = key
    trust["integrity"] = {"review": [{"record": record, "purpose": purpose, "source": source}]}
    decision = _access(household, trust, _known(), owner=owner, resource=resource)
    assert decision.outcome is Outcome.UNDECIDABLE
    assert Reason.RESTORE_REVIEW in _reasons(decision)


def test_what_cannot_happen_is_never_a_refusal(household: Any, trust: Any) -> None:
    """DL-41: a missing dependency is not a Trust decision."""
    for decision, reason in (
        (_access(household, trust, _known(), catalog={}), Reason.CAPABILITY_UNAVAILABLE),
        (
            _access(household, trust, _known(), "weather", operation="control"),
            Reason.NOT_APPLICABLE,
        ),
        (_access(household, trust, _known(), resource="elsewhere"), Reason.NOT_SET_UP),
        (_access(household, trust, _known(SAM), owner=SAM, resource="own"), Reason.NOT_SET_UP),
    ):
        assert (decision.outcome, decision.unavailable) == (None, reason)
        assert not decision.rulings and not decision.confirmations


def test_unreadable_records_permit_nothing(household: Any, trust: Any) -> None:
    malformed = {**trust, "security_levels": {"c1": "low"}}
    for house, records in ((None, trust), (household, None), (household, malformed)):
        decision = _access(house, records, _known())
        assert decision.outcome is Outcome.UNDECIDABLE
        assert _reasons(decision) == {Reason.CONFIGURATION_UNAVAILABLE}


@pytest.mark.parametrize(
    ("state", "person", "band"),
    [
        (IdentityState.KNOWN, None, "high"),
        (IdentityState.KNOWN, ALEX, None),
        (IdentityState.KNOWN, ALEX, "none"),
        (IdentityState.UNKNOWN, None, "low"),
        (IdentityState.AMBIGUOUS, ALEX, None),
    ],
)
def test_only_a_known_person_has_a_name_and_a_band(
    state: IdentityState, person: str | None, band: str | None
) -> None:
    with pytest.raises(ValueError, match="known Person"):
        CurrentIdentity(state, person, band)


# Disclosure ------------------------------------------------------------------------------------
PERMITTED = combine([Ruling(Scope.HOME, Outcome.PERMITTED)])
CONFIRM = combine([Ruling(Scope.ACTION_RISK, Outcome.WITH_CONFIRMATION, confirmation="verbal")])


def _audience(*people: str, unidentified: bool = False) -> Audience:
    return Audience(AudienceCondition.ESTABLISHED, frozenset(people), unidentified)


def _tell(audience: Audience, access: AccessDecision = PERMITTED, **options: Any) -> Disclosure:
    settings = {"private": True, "listeners": {ALEX}, "private_surface": False, **options}
    return evaluate_disclosure(access, audience=audience, **settings)


def test_the_room_changes_the_answer_and_the_person_does_not() -> None:
    assert _tell(_audience(ALEX)) is Disclosure.ALLOWED
    assert _tell(_audience(ALEX), CONFIRM) is Disclosure.REQUIRES_CONFIRMATION
    assert _tell(_audience(ALEX, SAM)) is Disclosure.NOT_APPROPRIATE
    assert _tell(_audience(ALEX, SAM), listeners={ALEX, SAM}) is Disclosure.ALLOWED
    assert _tell(_audience(ALEX, unidentified=True)) is Disclosure.INSUFFICIENT


@pytest.mark.parametrize(
    "audience",
    [
        *(Audience(c, frozenset({ALEX})) for c in AudienceCondition if c != "established"),
        _audience(),
        _audience(ALEX, SAM),
        _audience(ALEX, unidentified=True),
    ],
)
def test_uncertainty_moves_the_answer_and_never_widens_it(audience: Audience) -> None:
    """Nobody detected is not nobody there, and each uncertainty is treated alike (DL-72)."""
    for access in (PERMITTED, CONFIRM):
        assert _tell(audience, access) in (Disclosure.INSUFFICIENT, Disclosure.NOT_APPROPRIATE)
        assert _tell(audience, access, private_surface=True) is Disclosure.PRIVATE_DELIVERY
        assert _tell(audience, PERMITTED, private=False) is Disclosure.ALLOWED


def test_without_access_no_surface_helps() -> None:
    for outcome, told in (
        (Outcome.PROHIBITED, Disclosure.ACCESS_DENIED),
        (Outcome.UNDECIDABLE, Disclosure.INSUFFICIENT),
    ):
        access = combine([Ruling(Scope.HOME, outcome)])
        assert _tell(_audience(ALEX), access, private_surface=True, private=False) is told
    with pytest.raises(ValueError, match="unavailable"):
        _tell(_audience(ALEX), AccessDecision(None, unavailable=Reason.NOT_SET_UP))


def test_an_unmarked_item_is_not_public_and_a_marked_one_is_private() -> None:
    assert is_private("calendar") and is_private("lock")
    assert not is_private("weather") and not is_private("climate")
    assert not is_private("occupancy") and not is_private("temperature")
    assert is_private("weather", marked_private=True)


def test_who_may_listen(household: Any, trust: Any) -> None:
    people = {ALEX, SAM, GUEST}
    for owner, capability, expected in (
        (ALEX, "calendar", {ALEX}),
        (OWNER_HOME, "calendar", {ALEX, SAM}),
        (OWNER_HOME, "weather", people),
    ):
        assert (
            eligible_listeners(
                household, trust, CATALOG, owner=owner, capability=capability, people=people
            )
            == expected
        )
