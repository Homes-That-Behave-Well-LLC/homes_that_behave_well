"""Who is this, and how sure are we (WP-23, CAP-030; DL-38, DL-39, DL-64).

The Identity Fusion Function as pure rules: it turns current observations into one Identity
Assertion for one stated purpose. It reads no device, keeps nothing, permits nothing and is
the only place identity evidence is combined (identity-contract.md, *What Identity guarantees
about fusion*).

**No Fusion Policy ships here.** The only one in use is ``room_presence``'s, which shows a Person
where they probably are and permits nothing (DL-280). How far each source counts, for how long, and
what a Match Level is worth are policy values, set from the household's voice accuracy results
(DL-268; OD-16). They are always given by the caller, and without them every answer is
``unavailable``. What a source can never establish is architecture, not policy: ``FusionPolicy``
refuses values that break it.

**How a result is reached** (person-and-identity.md, F1 to F9). For each candidate:

1. Observations that may not be used are excluded first, never weighed less.
2. Each remaining one starts at its source's ceiling for the purpose. Its match, its quality, its
   age and how reliable this source is *for this Person* may each only lower or hold it.
3. Observations of one physical device are one confirmation, however many entities report it.
   When it is not known that two are independent they are treated as the same one.
4. The strongest sets the level and each further independent one raises it by one step, never
   above the highest ceiling among them. Nothing is added up, averaged or multiplied.
5. Contradicting evidence lowers that candidate, and is always reported.

A missing source changes nothing: it is never evidence against anybody. A result is what the
evidence supports, never a probability. A confirmation is not evidence and cannot be given here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum

from .policy_evaluation import CurrentIdentity, IdentityState
from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH

IDENTITY_BANDS = (BAND_LOW, BAND_MODERATE, BAND_HIGH, BAND_VERY_HIGH)


class Purpose(StrEnum):
    """The one question an assertion answers; one purpose never answers another."""

    SPEAKER_ATTRIBUTION = "speaker_attribution"
    ROOM_PRESENCE = "room_presence"
    HOUSEHOLD_PRESENCE = "household_presence"
    INTERACTION_INITIATOR = "interaction_initiator"
    AUTHENTICATED_SESSION = "authenticated_session_identity"
    ENDPOINT_CONTEXT = "endpoint_context"


class Source(StrEnum):
    """What kind of thing made an observation."""

    VOICE = "voice"
    WEARABLE = "wearable"
    DEVICE = "device"  # a phone, tablet or laptop that is near
    NATIVE_PRESENCE = "native_presence"  # Home Assistant's own Person or device tracker
    AUTHENTICATED_USER = "authenticated_user"
    ENDPOINT = "endpoint"  # a kiosk or voice assistant: a thing, never who is using it
    OCCUPANCY = "occupancy"  # somebody is there, never who


# person-and-identity.md, *What each evidence source establishes*. A source may set the level
# for a purpose, or only support another that does; one not listed counts for nothing there.
ESTABLISHES: Mapping[Purpose, frozenset[Source]] = {
    Purpose.SPEAKER_ATTRIBUTION: frozenset({Source.VOICE}),
    Purpose.ROOM_PRESENCE: frozenset({Source.WEARABLE, Source.DEVICE}),
    Purpose.HOUSEHOLD_PRESENCE: frozenset({Source.WEARABLE, Source.DEVICE, Source.NATIVE_PRESENCE}),
    Purpose.INTERACTION_INITIATOR: frozenset({Source.AUTHENTICATED_USER}),
    Purpose.AUTHENTICATED_SESSION: frozenset({Source.AUTHENTICATED_USER}),
    Purpose.ENDPOINT_CONTEXT: frozenset(),
}
CORROBORATES: Mapping[Purpose, frozenset[Source]] = {
    Purpose.SPEAKER_ATTRIBUTION: frozenset({Source.WEARABLE, Source.DEVICE}),
}
# Seen or heard from a human. A watch or phone near the Room is not somebody in it.
_HUMAN = frozenset({Source.VOICE, Source.AUTHENTICATED_USER, Source.OCCUPANCY})
# What belongs to a Person only through an association, whose reliability is that Person's own.
_ASSOCIATED = frozenset({Source.WEARABLE, Source.DEVICE})


class Condition(StrEnum):
    """Whether an observation could be made and may be used; each stays distinct."""

    OBSERVED = "observed"
    NOT_OBSERVED = "not_observed"
    UNAVAILABLE = "unavailable"
    DISABLED = "disabled"
    CONSENT_ABSENT = "consent_absent"


class Reason(StrEnum):
    """Why an observation counted as it did, or why the outcome is what it is."""

    # Not used at all.
    CONSENT_ABSENT = "consent_absent"
    DISABLED = "disabled"
    SOURCE_UNAVAILABLE = "source_unavailable"
    NOT_OBSERVED = "not_observed"
    PERSON_UNKNOWN = "person_unknown"
    NOT_APPLICABLE = "not_applicable"
    RELIABILITY_NOT_SET = "reliability_not_set"
    MATCH_NOT_RECOGNIZED = "match_not_recognized"
    TIME_NOT_VALID = "time_not_valid"
    TOO_OLD = "too_old"
    # Lowered.
    MATCH_VALUE = "match_value"
    OBSERVATION_QUALITY = "observation_quality"
    AGE = "age"
    CONFIGURED_RELIABILITY = "configured_reliability"
    # The outcome.
    NOT_REQUIRED = "not_required"
    NO_POLICY = "no_policy"
    REQUIRED_SOURCE_UNAVAILABLE = "required_source_unavailable"
    NO_CANDIDATE = "no_candidate"
    SEPARATION_NOT_MET = "separation_not_met"
    BELOW_MINIMUM = "below_minimum"
    CORROBORATED = "corroborated"
    CONTRADICTED = "contradicted"


class AssertionState(StrEnum):
    """The five outcomes, never collapsed into one another."""

    KNOWN = "known"
    AMBIGUOUS = "ambiguous"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"
    NOT_REQUIRED = "not_required"


@dataclass(frozen=True, slots=True)
class Observation:
    """One thing one source reported, before anything is made of it.

    ``correlation`` names what physically produced it, so several entities of one phone count
    once; None means that is not known. ``reliability`` is the household's own setting for this
    source and this Person. ``match`` is the provider's value, kept exactly as reported.
    """

    source: Source
    observed_at: datetime | None = None
    person_id: str | None = None
    condition: Condition = Condition.OBSERVED
    contradicts: bool = False
    correlation: str | None = None
    match: str | None = None
    degraded: bool = False
    reliability: str | None = None


@dataclass(frozen=True, slots=True)
class SourceRule:
    """How far one source counts for one purpose; every value is policy.

    ``alone`` is how far it gets without another source: 0 when it can only support one.
    ``ages`` are steps of (oldest age, how much it lowers), and past the last one the
    observation is too old to use. ``matches`` and ``reliabilities`` are the highest level each
    value allows. ``contradiction`` is the most one contradicting observation can take away.
    """

    ceiling: int
    alone: int
    ages: tuple[tuple[timedelta, int], ...]
    matches: Mapping[str, int] = field(default_factory=dict)
    reliabilities: Mapping[str, int] = field(default_factory=dict)
    degraded: int = 0
    contradiction: int = 0

    def __post_init__(self) -> None:
        """Refuse values with which more or fresher evidence could count for less."""
        reductions = [lowers for _, lowers in self.ages]
        limits = [limit for limit, _ in self.ages]
        if (
            not 0 <= self.alone <= self.ceiling
            or not self.ages
            or limits[0] < timedelta(0)
            or any(a >= b for a, b in zip(limits, limits[1:], strict=False))
            or reductions != sorted(reductions)
            or min(
                *reductions,
                self.degraded,
                self.contradiction,
                *self.matches.values(),
                *self.reliabilities.values(),
            )
            < 0
        ):
            raise ValueError("A source rule must only lower with age, quality and match")


@dataclass(frozen=True, slots=True)
class PurposeRule:
    """What one purpose needs. ``required`` sources must have been readable to answer at all."""

    minimum: int
    separation: int
    sources: Mapping[Source, SourceRule]
    required: frozenset[Source] = frozenset()


@dataclass(frozen=True, slots=True)
class FusionPolicy:
    """The governed, versioned values. ``bands`` gives the lowest level of each band."""

    version: str
    bands: Mapping[str, int]
    purposes: Mapping[Purpose, PurposeRule]

    def __post_init__(self) -> None:
        """Refuse a policy that lets a source establish what it cannot (DL-06, F1)."""
        starts = [self.bands.get(band, 0) for band in IDENTITY_BANDS]
        if (
            not self.version
            or set(self.bands) != set(IDENTITY_BANDS)
            or starts[0] < 1
            or any(a >= b for a, b in zip(starts, starts[1:], strict=False))
        ):
            raise ValueError("A policy needs a version and four rising bands")
        for purpose, rule in self.purposes.items():
            if purpose is Purpose.ENDPOINT_CONTEXT:
                raise ValueError("An endpoint is a thing and never identifies a Person")
            if rule.minimum < starts[0] or rule.separation < 1:
                raise ValueError("A known Person needs a band and a clear lead")
            supports = ESTABLISHES[purpose] | CORROBORATES.get(purpose, frozenset())
            for source, values in rule.sources.items():
                if (values.ceiling and source not in supports) or (
                    values.alone and source not in ESTABLISHES[purpose]
                ):
                    raise ValueError(f"{source.value} cannot establish {purpose.value}")
            if not rule.required <= set(rule.sources):
                raise ValueError("A required source needs a rule")


@dataclass(frozen=True, slots=True)
class Finding:
    """What became of one observation. ``level`` is None when it was not used."""

    observation: Observation
    level: int | None
    reasons: tuple[Reason, ...] = ()


@dataclass(frozen=True, slots=True)
class Assertion:
    """One answer to one question at one moment; a record, never a session (DL-64).

    ``band`` and ``person_id`` are set only when somebody is known. ``candidates`` are the
    People left in question when it is ambiguous. ``human_participant`` is whether anybody was
    seen or heard at all, known or not. ``findings`` keeps everything, for and against.
    """

    purpose: Purpose
    state: AssertionState
    produced_at: datetime
    reasons: tuple[Reason, ...]
    policy_version: str | None = None
    person_id: str | None = None
    band: str | None = None
    candidates: tuple[str, ...] = ()
    human_participant: bool = False
    findings: tuple[Finding, ...] = ()


_NOT_USED = {
    Condition.CONSENT_ABSENT: Reason.CONSENT_ABSENT,
    Condition.DISABLED: Reason.DISABLED,
    Condition.UNAVAILABLE: Reason.SOURCE_UNAVAILABLE,
    Condition.NOT_OBSERVED: Reason.NOT_OBSERVED,
}


def _qualify(seen: Observation, rule: SourceRule | None, people: Set[str], at: datetime) -> Finding:
    """Whether an observation may be used and how far it counts; nothing ever raises it."""

    def excluded(reason: Reason) -> Finding:
        return Finding(seen, None, (reason,))

    if seen.condition is not Condition.OBSERVED:
        return excluded(_NOT_USED[seen.condition])
    if rule is None:
        return excluded(Reason.NOT_APPLICABLE)
    if seen.person_id is not None and seen.person_id not in people:
        return excluded(Reason.PERSON_UNKNOWN)
    if seen.observed_at is None or seen.observed_at > at:
        return excluded(Reason.TIME_NOT_VALID)
    age = at - seen.observed_at
    lowered = next((lowers for limit, lowers in rule.ages if age <= limit), None)
    if lowered is None:
        return excluded(Reason.TOO_OLD)

    level = rule.ceiling
    reasons: list[Reason] = []

    def lower(to: int, reason: Reason) -> None:
        nonlocal level
        if to < level:
            level = max(to, 0)
            reasons.append(reason)

    if seen.source is Source.VOICE and seen.person_id is not None:
        if seen.match is None or seen.match not in rule.matches:
            return excluded(Reason.MATCH_NOT_RECOGNIZED)
        lower(rule.matches[seen.match], Reason.MATCH_VALUE)
    if seen.degraded:
        lower(level - rule.degraded, Reason.OBSERVATION_QUALITY)
    lower(level - lowered, Reason.AGE)
    if seen.source in _ASSOCIATED and seen.person_id is not None:
        # Never a value for the kind of device: it is about this Person's habits.
        if seen.reliability is None or seen.reliability not in rule.reliabilities:
            return excluded(Reason.RELIABILITY_NOT_SET)
        lower(rule.reliabilities[seen.reliability], Reason.CONFIGURED_RELIABILITY)
    return Finding(seen, level, tuple(reasons))


def _support(
    findings: Iterable[Finding], sources: Mapping[Source, SourceRule]
) -> tuple[int, tuple[Reason, ...]]:
    """The level one candidate reaches, from that candidate's own findings."""
    supporting: list[tuple[str | None, int, int]] = []
    reductions: dict[str | None, int] = {}
    for finding in findings:
        if not finding.level:
            continue
        seen, rule = finding.observation, sources[finding.observation.source]
        if seen.contradicts:
            taken = min(rule.contradiction, finding.level)
            reductions[seen.correlation] = max(reductions.get(seen.correlation, 0), taken)
        else:
            supporting.append((seen.correlation, min(finding.level, rule.alone), rule.ceiling))
    # An unknown group (None) may be any of the others, so it never counts as a further one.
    further = max(len({group for group, _, _ in supporting if group is not None}) - 1, 0)
    # One observation speaks for each group, so the level and the ceiling come from the same
    # observation or from different known groups.
    level = max(
        (
            min(alone + further, ceiling)
            for i, (group, alone, _) in enumerate(supporting)
            for j, (other, _, ceiling) in enumerate(supporting)
            if alone and (i == j or (None not in (group, other) and group != other))
        ),
        default=0,
    )
    # An unknown contradicting group is counted as the strongest known one, not beside it.
    unknown = reductions.pop(None, 0)
    reduced = sum(reductions.values()) + max(unknown - max(reductions.values(), default=0), 0)
    reasons: list[Reason] = []
    if level and further:
        reasons.append(Reason.CORROBORATED)
    if reduced:
        reasons.append(Reason.CONTRADICTED)
    return max(level - reduced, 0), tuple(reasons)


def fuse(
    purpose: Purpose,
    observations: Iterable[Observation],
    *,
    policy: FusionPolicy | None,
    people: Set[str],
    at: datetime,
    required: bool = True,
) -> Assertion:
    """The Identity Assertion for ``purpose`` from what is current at ``at``.

    ``people`` are the household's own People; nobody else is ever a candidate. ``required``
    is False when nobody needs to know, and then nothing is evaluated. The same arguments
    always give the same answer, in whatever order the observations come.
    """
    if not required:
        return Assertion(purpose, AssertionState.NOT_REQUIRED, at, (Reason.NOT_REQUIRED,))
    rule = policy.purposes.get(purpose) if policy is not None else None
    if policy is None or rule is None:
        return Assertion(purpose, AssertionState.UNAVAILABLE, at, (Reason.NO_POLICY,))

    findings = tuple(_qualify(o, rule.sources.get(o.source), people, at) for o in observations)
    human = any(f.level is not None and f.observation.source in _HUMAN for f in findings)

    def answer(
        state: AssertionState,
        *reasons: Reason,
        person_id: str | None = None,
        band: str | None = None,
        candidates: tuple[str, ...] = (),
    ) -> Assertion:
        return Assertion(
            purpose,
            state,
            at,
            reasons,
            policy.version,
            person_id,
            band,
            candidates,
            human,
            findings,
        )

    readable = {
        f.observation.source
        for f in findings
        if f.level is not None or f.observation.condition is Condition.NOT_OBSERVED
    }
    if not rule.required <= readable:
        return answer(AssertionState.UNAVAILABLE, Reason.REQUIRED_SOURCE_UNAVAILABLE)

    reached = {
        person: _support((f for f in findings if f.observation.person_id == person), rule.sources)
        for person in {f.observation.person_id for f in findings if f.level}
        if person is not None
    }
    # Strongest first; the identifier only makes the order the same every time.
    ranked = sorted(
        ((level, person) for person, (level, _) in reached.items() if level),
        key=lambda pair: (-pair[0], pair[1]),
    )
    if not ranked:
        return answer(AssertionState.UNKNOWN, Reason.NO_CANDIDATE)
    lead, person = ranked[0]
    close = tuple(sorted(p for level, p in ranked if lead - level < rule.separation))
    if len(close) > 1:
        return answer(AssertionState.AMBIGUOUS, Reason.SEPARATION_NOT_MET, candidates=close)
    reasons = reached[person][1]
    if lead < rule.minimum:
        return answer(AssertionState.UNKNOWN, Reason.BELOW_MINIMUM, *reasons)
    band = [band for band in IDENTITY_BANDS if policy.bands[band] <= lead][-1]
    return answer(AssertionState.KNOWN, *reasons, person_id=person, band=band)


def current_identity(assertion: Assertion, purpose: Purpose) -> CurrentIdentity:
    """What Operational Trust may use of an assertion made for exactly this ``purpose``.

    Everything but ``known`` and ``ambiguous`` is nobody known, so it is treated as Guest.
    Raises ``ValueError`` for an assertion that answered another question.
    """
    if assertion.purpose is not purpose:
        raise ValueError("An assertion for one purpose never answers another")
    if assertion.state is AssertionState.KNOWN:
        return CurrentIdentity(IdentityState.KNOWN, assertion.person_id, assertion.band)
    if assertion.state is AssertionState.AMBIGUOUS:
        return CurrentIdentity(IdentityState.AMBIGUOUS)
    return CurrentIdentity()
