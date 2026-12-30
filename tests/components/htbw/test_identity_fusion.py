"""WP-23 (#247; DL-38, DL-39, DL-64): the Identity Fusion Function as pure rules.

Verifies BW-REQ-0613, BW-REQ-0614, BW-REQ-0615, BW-REQ-0616, BW-REQ-0619, BW-REQ-0818,
BW-REQ-0819, BW-REQ-0821, BW-REQ-0822, BW-REQ-0823, BW-REQ-0824, BW-REQ-0825, BW-REQ-0829,
BW-REQ-0830, BW-REQ-0831, BW-REQ-0832, BW-REQ-0833, BW-REQ-0834, BW-REQ-0835, BW-REQ-0836,
BW-REQ-0839, BW-REQ-0840, BW-REQ-0841, BW-REQ-0842, BW-REQ-0844, BW-REQ-0856, BW-REQ-0858,
BW-REQ-0888, BW-REQ-0889, BW-REQ-0890, BW-REQ-0891, BW-REQ-0892, BW-REQ-0893, BW-REQ-0894,
BW-REQ-0895, BW-REQ-0896, BW-REQ-0903, BW-REQ-0904, BW-REQ-0905, BW-REQ-0906, BW-REQ-0907,
BW-REQ-0909, BW-REQ-0910, BW-REQ-0911, BW-REQ-0912, BW-REQ-0913, BW-REQ-0914.

No hardware, no household data. The policy below is
synthetic: its values are chosen to exercise the rules and are no recommendation (OD-16).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import combinations_with_replacement, permutations
from typing import Any

import pytest

from custom_components.htbw.identity_fusion import (
    IDENTITY_BANDS,
    Assertion,
    AssertionState,
    Condition,
    FusionPolicy,
    Observation,
    Purpose,
    PurposeRule,
    Reason,
    Source,
    SourceRule,
    current_identity,
    fuse,
)
from custom_components.htbw.policy_evaluation import CurrentIdentity, IdentityState

NOW = datetime(2030, 1, 1, 12, tzinfo=UTC)
ALEX, SAM = "person-alex", "person-sam"
PEOPLE = frozenset({ALEX, SAM})
SPEAKER = Purpose.SPEAKER_ATTRIBUTION
AGES = ((timedelta(seconds=30), 0), (timedelta(minutes=2), 1))
MATCHES = {"no_match": 0, "low": 1, "moderate": 2, "high": 3, "very_high": 4}
RELIABLE = {"low": 1, "moderate": 2, "high": 4}
VOICE = SourceRule(4, 3, AGES, matches=MATCHES, degraded=1, contradiction=1)
NEAR = SourceRule(2, 0, AGES, reliabilities=RELIABLE, contradiction=1)
CARRIED = SourceRule(3, 3, AGES, reliabilities=RELIABLE, contradiction=1)
POLICY = FusionPolicy(
    "synthetic-1",
    dict(zip(IDENTITY_BANDS, (1, 2, 3, 4), strict=True)),
    {
        SPEAKER: PurposeRule(
            2,
            1,
            {
                Source.VOICE: VOICE,
                Source.WEARABLE: NEAR,
                Source.DEVICE: NEAR,
                Source.OCCUPANCY: SourceRule(0, 0, AGES),
            },
            frozenset({Source.VOICE}),
        ),
        Purpose.ROOM_PRESENCE: PurposeRule(
            1, 1, {Source.WEARABLE: CARRIED, Source.DEVICE: CARRIED}
        ),
    },
)


def voice(person: str | None = ALEX, match: str | None = "high", **more: Any) -> Observation:
    return Observation(Source.VOICE, NOW, person, match=match, correlation="voice", **more)


def watch(person: str | None = ALEX, **more: Any) -> Observation:
    given = {"correlation": f"{person}-watch", "reliability": "high", **more}
    return Observation(Source.WEARABLE, NOW, person, **given)


def phone(person: str | None = ALEX, **more: Any) -> Observation:
    given = {"correlation": f"{person}-phone", "reliability": "high", **more}
    return Observation(Source.DEVICE, NOW, person, **given)


def ask(*seen: Observation, purpose: Purpose = SPEAKER, **more: Any) -> Assertion:
    given: dict[str, Any] = {"policy": POLICY, "people": PEOPLE, "at": NOW, **more}
    return fuse(purpose, seen, **given)


def band(*seen: Observation, purpose: Purpose = SPEAKER) -> str | None:
    return ask(*seen, purpose=purpose).band


def why(result: Assertion) -> list[tuple[Reason, ...]]:
    return [finding.reasons for finding in result.findings]


def test_voice_with_a_watch_and_phone_is_surer_than_voice_alone() -> None:
    assert band(voice()) == "high"
    together = ask(voice(match="very_high"), watch(), phone())
    assert (together.state, together.person_id, together.band) == (
        AssertionState.KNOWN,
        ALEX,
        "very_high",
    )
    assert together.reasons == (Reason.CORROBORATED,)
    assert (together.purpose, together.policy_version) == (SPEAKER, "synthetic-1")


def test_a_match_level_is_kept_as_reported_and_is_not_the_band() -> None:
    result = ask(voice(match="very_high"))
    assert result.findings[0].observation.match == "very_high"
    assert result.band == "high"


def test_one_device_counts_once_however_many_entities_report_it() -> None:
    weak = voice(match="moderate")
    once = band(weak, phone())
    assert once == "high"
    assert band(weak, phone(), phone(), phone()) == once


def test_things_not_known_to_be_independent_count_as_one() -> None:
    weak = voice(match="moderate")
    assert band(weak, phone(correlation=None)) == band(weak) == "moderate"
    assert band(weak, phone(correlation=None), watch(correlation=None)) == "moderate"
    assert band(weak, phone(), watch(correlation=None)) == band(weak, phone())


def test_a_watch_or_phone_never_says_who_is_speaking() -> None:
    result = ask(voice(None), watch(), phone())
    assert (result.state, result.person_id, result.band) == (AssertionState.UNKNOWN, None, None)
    assert result.human_participant
    # The same evidence does answer where the watch is.
    assert ask(watch(), purpose=Purpose.ROOM_PRESENCE).person_id == ALEX


def test_a_missing_watch_is_never_held_against_anybody() -> None:
    alone = band(voice())
    for condition in set(Condition) - {Condition.OBSERVED}:
        result = ask(voice(), watch(condition=condition))
        assert result.band == alone
        assert why(result)[1] and result.findings[1].level is None


@pytest.mark.parametrize(
    ("seen", "reason"),
    [
        (voice(condition=Condition.CONSENT_ABSENT), Reason.CONSENT_ABSENT),
        (voice(condition=Condition.DISABLED), Reason.DISABLED),
        (voice(match=None), Reason.MATCH_NOT_RECOGNIZED),
        (voice(match="certain"), Reason.MATCH_NOT_RECOGNIZED),
        (voice("person-visitor"), Reason.PERSON_UNKNOWN),
        (replace(voice(), observed_at=None), Reason.TIME_NOT_VALID),
        (replace(voice(), observed_at=NOW + timedelta(seconds=1)), Reason.TIME_NOT_VALID),
        (replace(voice(), observed_at=NOW - timedelta(minutes=3)), Reason.TOO_OLD),
        (watch(reliability=None), Reason.RELIABILITY_NOT_SET),
        (watch(reliability="unset"), Reason.RELIABILITY_NOT_SET),
        (Observation(Source.ENDPOINT, NOW, ALEX), Reason.NOT_APPLICABLE),
    ],
)
def test_what_may_not_be_used_is_left_out_and_says_why(seen: Observation, reason: Reason) -> None:
    result = ask(voice(SAM), seen)
    assert why(result)[1] == (reason,)
    assert result.findings[1].level is None
    assert (result.person_id, result.band) == (SAM, "high")


def test_age_quality_and_reliability_only_lower() -> None:
    old = replace(voice(match="very_high", degraded=True), observed_at=NOW - timedelta(minutes=1))
    result = ask(old)
    assert result.band == "moderate"
    assert why(result) == [(Reason.OBSERVATION_QUALITY, Reason.AGE)]
    room = Purpose.ROOM_PRESENCE
    assert band(watch(), purpose=room) == "high"
    assert band(watch(reliability="low"), purpose=room) == "low"


def test_two_close_voices_are_ambiguous_and_both_are_named() -> None:
    result = ask(voice(ALEX), voice(SAM))
    assert result.state is AssertionState.AMBIGUOUS
    assert (result.candidates, result.person_id, result.band) == ((ALEX, SAM), None, None)
    # Something else that is only Alex's can separate them; nothing picks one otherwise.
    assert ask(voice(ALEX), voice(SAM), watch(ALEX)).person_id == ALEX


def test_a_weak_candidate_is_never_forced() -> None:
    result = ask(voice(match="low"))
    assert (result.state, result.person_id, result.band) == (AssertionState.UNKNOWN, None, None)
    assert result.reasons == (Reason.BELOW_MINIMUM,)


def test_contradiction_lowers_only_that_candidate_and_is_kept() -> None:
    against = watch(contradicts=True)
    result = ask(voice(), against)
    assert (result.band, result.reasons) == ("moderate", (Reason.CONTRADICTED,))
    assert result.findings[1].observation is against
    assert band(voice(SAM), against) == "high"
    # The same device again takes nothing more, and neither does one that may be the same.
    assert band(voice(), against, against) == "moderate"
    assert band(voice(), against, phone(contradicts=True, correlation=None)) == "moderate"
    assert ask(voice(), against, phone(contradicts=True)).state is AssertionState.UNKNOWN


def test_nobody_matching_is_unknown_and_a_broken_source_is_unavailable() -> None:
    nobody = ask(voice(ALEX, "no_match"), voice(SAM, "no_match"))
    assert (nobody.state, nobody.human_participant) == (AssertionState.UNKNOWN, True)
    silent = ask(voice(None, None, condition=Condition.NOT_OBSERVED))
    assert (silent.state, silent.human_participant) == (AssertionState.UNKNOWN, False)
    broken = ask(voice(None, None, condition=Condition.UNAVAILABLE), watch())
    assert broken.state is AssertionState.UNAVAILABLE
    assert broken.reasons == (Reason.REQUIRED_SOURCE_UNAVAILABLE,)
    assert ask().state is AssertionState.UNAVAILABLE


def test_somebody_in_the_room_is_never_who() -> None:
    room = Observation(Source.OCCUPANCY, NOW, None, correlation="den")
    result = ask(voice(None, None, condition=Condition.NOT_OBSERVED), room)
    assert (result.state, result.human_participant) == (AssertionState.UNKNOWN, True)


def test_without_a_policy_nobody_is_known() -> None:
    for policy in (None, FusionPolicy("empty", POLICY.bands, {})):
        result = ask(voice(match="very_high"), watch(), policy=policy)
        assert (result.state, result.reasons) == (AssertionState.UNAVAILABLE, (Reason.NO_POLICY,))
    nobody_asked = ask(voice(), policy=None, required=False)
    assert nobody_asked.state is AssertionState.NOT_REQUIRED
    assert nobody_asked.findings == ()


def test_the_order_of_the_evidence_never_matters() -> None:
    seen = [voice(ALEX), voice(SAM, "moderate"), watch(SAM), phone(ALEX, contradicts=True)]
    results = {
        (r.state, r.person_id, r.band, r.candidates, r.reasons)
        for r in (ask(*order) for order in permutations(seen))
    }
    assert len(results) == 1


def _level(*seen: Observation) -> int:
    """The level Alex reaches, with a policy whose minimum hides nothing."""
    rule = replace(POLICY.purposes[SPEAKER], minimum=1, required=frozenset())
    result = ask(*seen, policy=replace(POLICY, purposes={SPEAKER: rule}))
    return 1 + IDENTITY_BANDS.index(result.band) if result.band else 0


def test_more_support_never_lowers_and_more_contradiction_never_raises() -> None:
    """Every set of up to three observations, and every single one added to it (F2, F9)."""
    kinds = [voice(match=m) for m in ("low", "high", "very_high")]
    for make in (watch, phone):
        for correlation in (f"{ALEX}-watch", f"{ALEX}-phone", None):
            for reliability in ("low", "high"):
                kinds.append(make(correlation=correlation, reliability=reliability))
                kinds.append(
                    make(correlation=correlation, reliability=reliability, contradicts=True)
                )
    levels: dict[tuple[int, ...], int] = {}
    for size in range(5):
        for chosen in combinations_with_replacement(range(len(kinds)), size):
            if size < 4 or len(set(chosen)) == 4:
                levels[chosen] = _level(*(kinds[i] for i in chosen))
    checked = 0
    for chosen, after in levels.items():
        for i in set(chosen):
            rest = list(chosen)
            rest.remove(i)
            if (before := levels.get(tuple(rest))) is None:
                continue
            checked += 1
            if kinds[i].contradicts:
                assert after <= before, chosen
            else:
                assert after >= before, chosen
    assert checked > 10_000


@pytest.mark.parametrize(
    "changes",
    [
        {"alone": 5},
        {"ages": ()},
        {"ages": ((timedelta(seconds=-1), 0),)},
        {"ages": ((timedelta(minutes=1), 0), (timedelta(seconds=30), 1))},
        {"ages": ((timedelta(seconds=30), 1), (timedelta(minutes=1), 0))},
        {"degraded": -1},
        {"contradiction": -1},
        {"matches": {"high": -1}},
    ],
)
def test_a_source_rule_can_only_lower(changes: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="only lower"):
        replace(VOICE, **changes)


@pytest.mark.parametrize(
    ("purpose", "rule"),
    [
        (Purpose.ENDPOINT_CONTEXT, PurposeRule(1, 1, {})),
        (SPEAKER, PurposeRule(0, 1, {})),
        (SPEAKER, PurposeRule(1, 0, {})),
        # A watch may support who is speaking and never say it; occupancy says nothing.
        (SPEAKER, PurposeRule(1, 1, {Source.WEARABLE: CARRIED})),
        (SPEAKER, PurposeRule(1, 1, {Source.OCCUPANCY: NEAR})),
        (Purpose.ROOM_PRESENCE, PurposeRule(1, 1, {Source.VOICE: VOICE})),
        (SPEAKER, PurposeRule(1, 1, {}, frozenset({Source.VOICE}))),
    ],
)
def test_no_policy_can_break_what_a_source_establishes(purpose: Purpose, rule: PurposeRule) -> None:
    with pytest.raises(ValueError, match=r"."):
        FusionPolicy("broken", POLICY.bands, {purpose: rule})


@pytest.mark.parametrize(
    ("version", "starts"), [("", (1, 2, 3, 4)), ("v", (0, 1, 2, 3)), ("v", (1, 1, 2, 3))]
)
def test_a_policy_needs_a_version_and_four_rising_bands(
    version: str, starts: tuple[int, ...]
) -> None:
    with pytest.raises(ValueError, match="four rising bands"):
        FusionPolicy(version, dict(zip(IDENTITY_BANDS, starts, strict=True)), {})


def test_what_operational_trust_gets_from_an_assertion() -> None:
    known = ask(voice())
    assert current_identity(known, SPEAKER) == CurrentIdentity(IdentityState.KNOWN, ALEX, "high")
    assert current_identity(ask(voice(), voice(SAM)), SPEAKER).state is IdentityState.AMBIGUOUS
    for nobody in (ask(voice(match="low")), ask(voice(), policy=None), ask(required=False)):
        assert current_identity(nobody, SPEAKER) == CurrentIdentity()
    with pytest.raises(ValueError, match="never answers another"):
        current_identity(known, Purpose.ROOM_PRESENCE)
