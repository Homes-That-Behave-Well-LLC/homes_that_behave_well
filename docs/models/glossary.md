# HTBW Canonical Glossary

> **Document status: Canonical (constitutional).**
> This is the single canonical terminology source for the HTBW repository.
> Where any other document uses a term differently, this glossary prevails.

Terms are grouped for readability. Every canonical responsibility document links here.

---

## Places

**Home**
The complete governed household. The outermost scope. Owns home-scoped policy such as security
posture, quiet hours, the global autonomy ceiling, and default privacy policy.
Model: [home.md](home.md)

**Physical Room**
An actual physical space, normally corresponding to a Home Assistant Area. Retained for asset
location, maintenance, environmental evidence, sensor provenance, diagnostics, and more precise
facts.

**Room**
The HTBW interaction context. A Room may be composed of exactly one Physical Room or of several.
A Room is the unit residents talk to and about.
Model: [room.md](room.md)

**Merged Room**
A Room configuration composed of more than one underlying Physical Room or Home Assistant Area.
Example: *Living Space* = Kitchen + Dining Room + Living Room.
**A Room and a Merged Room behave identically from the resident and runtime perspective.** No
separate orchestration logic exists for merged rooms.
**A Physical Room participates in at most one Merged Room at a time (DL-67)**: a Merged Room is a
curated conversational interaction context, not a general grouping mechanism, and Home Assistant's own
Floor/Area targeting meets the household's need for a broader or different grouping.
**A Merged Room has no native Home Assistant representation (DL-68)**: no proven consumer requires
one, and Assist/Conversation must never receive one.
**Clarified by DL-159 (2026-12-01):** a Merged Room is a named contextual **overlay** over explicitly
configured member Rooms, which continue to exist; member-Room commissioned capabilities are inherited
subject to capability-specific merge rules, exclusions, authorization, and availability; an unqualified
room-relative request from a member Room is promoted to the Merged Room, while an explicitly named Room
is targeted alone.
This is the canonical public term. Do not rename it.

**Floor**
A native Home Assistant physical-hierarchy object grouping Areas (never Rooms directly — Area carries
the native `floor_id`). **Referenced by HTBW for targeting only; never a first-class HTBW scope, never
a Merged Room, never a Truth subject, and never an Operational Trust precedence tier (DL-125, resolved
OD-10).** Native Floor targeting already expands to every entity in every Area on that Floor; HTBW
never enumerates constituent Areas itself. A Floor-level query is answered as a Concierge-assembled
projection over constituent Rooms' own Facts, never a persisted Floor Fact.
Model: [room-configuration.md](room-configuration.md)

**Constituent Room**
A Physical Room that is a member of a Merged Room. Constituent membership is retained and remains
addressable for location, maintenance, evidence, and diagnostics.

**Room Configuration**
The interaction-definition model that declares which resources participate in a Room, which are
exposed, what residents call them, what Room Help says, and which sensors feed composite facts.
Owned by Foundation. **It is not an inventory screen and not merely a location model.**
Model: [room-configuration.md](room-configuration.md)

**Vocabulary**
The governed household-language layer mapping a natural word or phrase to a referenced Room, Merged
Room, device, target set, Asset, service, information source, capability, or another accepted HTBW
meaning within an applicable context (**DL-69**). Contextual, never globally unique. Scoped to Home
(Global), Room, Merged Room, or Person; a Home-scoped term is inherited everywhere no narrower term
exists, and a Room or Merged Room may shadow it (**DL-70**). Owned by Foundation as part of Room
Configuration; Person-scoped Vocabulary is coordinated through Person Setup under the same concept —
**no new responsibility is created**. Not a native identifier, a formal Asset name, a permission, an
exposure decision, or an execution authorization. **A change, retargeting, or withdrawal takes effect
immediately; no implicit alias, deprecation window, or grace period exists absent explicit household
configuration of both terms as current vocabulary — historical vocabulary evidence may be recognized
for Explainability only, never executed (DL-143)**.
Model: [contextual-vocabulary.md](contextual-vocabulary.md)

**Fulfillment**
Which provider, target, script, Asset, capability, or source currently satisfies a Vocabulary term —
distinct from the word itself (**DL-70**). A term may stay Home-scoped and stable while its
Fulfillment varies by Room, Merged Room, or Person (for example "News" everywhere, with different
configured sources per Room). Not a new store or a new responsibility — Fulfillment is the existing
Room/Merged-Room/Person configuration fields Vocabulary resolves to.
Model: [contextual-vocabulary.md](contextual-vocabulary.md)

**Room Context**
The Room that a request is evaluated against. Normally established by the participating voice
assistant that received the request, or by an explicit resident statement.

> **Where the interaction arrives through a surface that is not bound to a Room** — a phone, a wearable, a
> Companion App action, or a browser session — **Room Context is resolved as DL-113 (OD-73)**: by a Room
> explicitly supplied by the current interaction (an explicit statement, a Room-specific UI/dashboard
> page, or a clarification response — each an ordinary request parameter, never a Truth Fact), then by a
> household-declared default Room for the **surface** (never the Person — no accepted Foundation
> relationship expresses a Person-to-Room default), then **`unresolved`**: ask which Room, or refuse.
> **Room Context is never inferred from device naming, device location, zone, or BLE proximity.**
> Every Decision Trace must record Room Context **and how it was resolved**.
> Model: [room-configuration.md](room-configuration.md)

**Superseded terms**

| Old term | Canonical mapping |
|---|---|
| Composite Room | **Merged Room**. Historical contracts and models used "Composite Room" as the internal term and "Merged Room" as the user-facing term. HTBW now uses **Merged Room** for both. Not to be confused with **Composite Fact**, which is a Truth concept and remains canonical. |
| Operational Space | **Room** (and **Merged Room** where more than one Physical Room participates). |
| Interaction Space | **Room Context**. |
| Listening Area | The **Room** assigned to a participating voice assistant. |
| Space | Ambiguous. Use **Home**, **Physical Room**, **Room**, or **Merged Room**. |

---

## Things

**Asset**
An HTBW-known thing that matters, whether or not it is device-backed: appliances, equipment,
artwork, instruments, furniture, vehicles, collections, documents. Carries authoritative identity
and descriptive knowledge.
Model: [asset.md](asset.md)

**Home Assistant Device**
A Home Assistant registry object representing a physical or logical device. **Not** the same object
as an HTBW Asset. One Asset may map to zero, one, or several Devices.

**Asset Device**
The **HTBW-owned** Home Assistant Device that is the native projection point of one governed Asset
(**DL-158**, Model B). It carries the managed Asset label and the Asset-derived Entities (for example
**At Risk**). Its identifiers derive from the stable HTBW Asset identifier, never a name. It is a
projection, not the Asset.
Model: [asset.md](asset.md)

**Attached Device**
A native Home Assistant Device, owned by another integration, whose integration provides operational or
technical representation related to an Asset. Held **by reference**; never made HTBW's Device. It may seed
durable Asset identity (manufacturer, model, serial number) with household acceptance; its changing
technical state stays Device-owned (**DL-158**).

**Attached Tracker**
A tracking source providing evidence about an Asset's **location** — a Truth Location Fact source. **The
tracker is not the Asset** (**DL-158**).

**Asset Health**
A **household-facing view or capability** derived from governed asset-model and Stewardship evaluations —
At Risk, environmental-limit evaluation, maintenance and stewardship conditions, and other accepted
Asset-derived evaluations. **Not a state model, score, or state machine**; no asset-health scale exists
(**DL-61**, **DL-158**).

**Home Assistant Entity**
A Home Assistant state-bearing object belonging to a Device or standing alone. **Not** the same
object as an Asset and **not** the same object as a resident-facing capability.

**Sensor**
An evidence-producing source. A Sensor may exist without being exposed and without participating in
any composite fact.

**Person**
A human known to the household. Distinct from a Home Assistant `person` entity, which is one
possible backing primitive. **A Person is never an Asset.** A Person may carry a Stewardship care
obligation without being modelled as property, inventory, or a tracked object.

**Pet**
A non-human household member that may carry Stewardship obligations (medication, food, walks,
veterinary appointments) and may be relevant to Truth and safety. **A Pet is not a Person and is not
an Asset**, and must never be reduced to an equipment record. A Pet is a Truth Fact **Subject** and is
never routed through Identity. Consolidated model: [pet.md](pet.md) (Issue #144).

**Service**
An external provider relationship, such as a service company, technician, or subscription. Not a
Home Assistant service call.

**Asset Type**
The authoritative classification of what an Asset is, owned by **Foundation** as descriptive
knowledge. It is not a user-interface filter, and it is not owned by a Home Assistant Label.
Model: [asset.md](asset.md)

**Native Representation**
A Home Assistant object that makes an HTBW concept visible, targetable, or automatable natively — a
Device created for an Asset, an Entity publishing a determined value, a Label projecting a
classification. A native representation is a **projection**. It never becomes the authoritative HTBW
record, and its absence or deletion never changes what HTBW holds to be true. See **DL-31**.

**Managed Label**
A Home Assistant Label within a reserved set that HTBW creates and maintains as a derived projection
of an authoritative HTBW classification. Home Assistant owns the Label object. **Resident-created
labels are never removed or overwritten**, and removing a Managed Label changes no classification.
Identified by a stable internal HTBW taxonomy key plus the native `label_id` Home Assistant returns on
creation — a name match alone never proves ownership — and **never read back as a classification,
Significance, Trust, or behavioral-policy input** (**DL-150**). Model:
[asset.md](asset.md), [../architecture/adr-managed-label-projection-mechanism.md](../architecture/adr-managed-label-projection-mechanism.md).

**Extension**
Additional governed HTBW information attached **to** a referenced Home Assistant object by its stable
identifier. An extension never absorbs the native object and never copies the properties that object
natively owns. See **DL-31**.

---

## Knowledge

**Evidence**
A raw or lightly processed observation. Evidence has a source, a timestamp, and a freshness. Evidence
is **not** Truth.

**Identity Evidence**
Evidence usable for deciding who a person is: voice match, BLE proximity, assigned phone/watch/tablet
signals, companion-app reports, presence trackers, Wi-Fi association, room transitions, vehicle
association.

**Identity Evidence Association**
The governed binding between **one Person and one evidence source**, holding the HTBW-specific
interpretation of that source for that Person: which claims it may support, its **configured
reliability** and provenance, freshness rule, evidence family, consent requirement, enabled state,
known limitations, and whether corroboration is required. Owned by **Identity**. It references native
objects and **copies no native property** (**DL-31**), and it is **not** a second Person record or a
duplicate person-to-tracker registry.
Model: [person-and-identity.md](person-and-identity.md)

**Assertion Purpose**
The question a given Identity Assertion answers — Speaker Attribution, Room Presence, Household
Presence, Interaction Initiator, Authenticated Session Identity, or Endpoint Context. **There is no
general-purpose identity score**, and an assertion for one purpose never answers another.

**Configured Association Reliability**
A governed household configuration expressing how strongly an evidence source should contribute **for
a specific Person and claim**. Stated as a band, optionally backed by a normalised contribution
weight. **It is not measured accuracy**, and must never be presented as such. A device type may supply
a default suggestion; the authoritative value belongs to the association.

**Evidence Family**
The correlation group an observation belongs to. Observations originating from **one physical device**
or one provider share a family and are **not counted as independent confirmations**. Independence is
never assumed merely because evidence arrived through different entities.

**Provider Match Value**
The candidate and match value reported by an evidence provider, such as a voice matcher. It is
**evidence**, retained as reported. **It is never rewritten as the fused identity confidence** and is
never presented as the home's own belief. For voice, it crosses the App boundary only as a
**Voiceprint Match Level**.

**Voiceprint Match Level (#161)**
The ordinal form of the voice provider's Provider Match Value: `no_match` < `low` < `moderate` <
`high` < `very_high`, reported by the Voice Evidence Provider Runtime for **every** eligible enrolled
Voiceprint, keyed by stable `person_id`. **The App alone translates** its native numeric similarity
into a level, and raw scores never cross the boundary. Calibration is provider-specific
implementation mapping (**OD-16**). **Not a confidence band, not Identity confidence, not a probability,
and not a threshold verdict.** Its labels share words with the **DL-39** bands, but Identity applies it
only at **DL-38** qualification stage 3 and never copies it into a band. Several `very_high` results
are valid evidence for Identity to disambiguate, never for the App to resolve.
Contract: [../contracts/identity-contract.md](../contracts/identity-contract.md#voice-evidence-app-boundary--four-contracts-phase-1-161)

**Assertion**
A claim produced by a responsibility from evidence, carrying confidence and attribution.

**Identity Assertion**
Identity's output: a candidate person, **the purpose it answers**, a confidence value, and the evidence
that produced it. **Not** a contextual person-presence fact.

**Voiceprint (DL-144)**
A Person's **one** governed voice identity profile — never per Room, per microphone, per voice
satellite, per phone, or per capture channel. Derived from one or more enrollment samples, which may be
channel-diverse; capture-channel and provenance context (endpoint, microphone/source identity, Room,
capture distance, audio characteristics, encoder family/version, audio-contract version) are recorded
as **evidence provenance and quality context**, never as a reason to create a second governed
voiceprint. Owned by **Identity**; retained while the profile is enabled and consent remains valid,
deleted on profile removal or consent withdrawal (**DL-43**). Internal representation (one embedding,
several enrollment embeddings, an aggregated structure) is implementation mapping beneath this one
governed artifact, never a second identity. **Voice contributes at most one evidence contribution per
correlation family** (**DL-38 F2**), regardless of how many channels or samples informed it. The
enrollment recordings it is derived from may be retained for future regeneration only under explicit
household policy and Person consent (**DL-145**). **Where a Breaking Identity Update leaves a Person's
Voiceprint unavailable pending manual re-enrollment, this is a DL-41 capability outcome only — never
identity, trust, or permission failure (DL-146).**
Model: [person-and-identity.md](person-and-identity.md),
[../architecture/adr-voiceprint-gallery-structure-under-channel-diversity.md](../architecture/adr-voiceprint-gallery-structure-under-channel-diversity.md),
[../architecture/adr-identity-artifact-invalidation-as-a-governed-household-event.md](../architecture/adr-identity-artifact-invalidation-as-a-governed-household-event.md)

**Voice Identity Encoder Migration Policy (DL-145)**
The household's standing, Integration-scoped choice — made during initial Integration configuration,
before any Voice Identity enrollment — of whether enrollment recordings are retained (**Option A**) for
possible future Voiceprint regeneration, or deleted after Voiceprint creation (**Option B**). Persists
across future Voice Identity updates until deliberately changed; never Room-scoped or redefined
Person-by-Person. Independent of, and never overriding, Person consent.
Model: [../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md](../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md)

**Voiceprint Compatibility Contract (DL-145)**
The deterministic identity/version the required Voice Identity application/runtime exposes to
establish, **before any comparison is attempted**, whether a stored Voiceprint remains valid against a
given encoder/audio-contract/preprocessing state. Distinct from a bare encoder-version string — an
encoder package may update without breaking compatibility, and compatibility may break without the
nominal encoder name changing. Never discovered from degrading recognition scores.
Model: [../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md](../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md)

**Breaking Identity Update (DL-145)**
Any update — originating from the HTBW Integration, the required Voice Identity application, an
encoder/model package, a preprocessing change, an audio-contract dependency, or another
compatibility-boundary component — that intentionally invalidates previously valid enrolled
Voiceprints. Classified by **household consequence**, never by package ownership or version
semantics. Requires a documented **compelling reason** and administrator acknowledgement before being
applied; per-Person pre-migration classification (auto-regeneration possible / manual re-enrollment
required / unaffected) determines each Person's own outcome.
Model: [../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md](../architecture/adr-voice-identity-enrollment-evidence-retention-and-regeneration.md)

**Identity Fusion Function**
The deterministic, ordinal, purpose-scoped function by which Identity converts eligible evidence into
an Identity Assertion. Support is set by one **anchor family** and raised by bounded corroboration
steps; it is **never summed, averaged, or multiplied**. Owned by **Identity** alone — Truth,
Operational Trust, Concierge, Communication, and reasoning providers never fuse identity evidence, and
**confirmation is never an input**.
Model: [person-and-identity.md](person-and-identity.md)

**Fusion Policy**
The governed, versioned record holding purpose minimums, family ceilings, corroboration and reduction
rules, separation requirements, freshness rules, the band map, and the reason-code set. **Every
Identity Assertion references the version that produced it**, and a change never recalculates an
earlier assertion.

**Candidate Set**
The bounded set of Persons evaluated for one assertion purpose. Members enter from a nominating
provider, an Identity Evidence Association, an authenticated user, a consumed native association, or a
governed interaction. **Never from an unassociated source, a synthetic Guest, a reasoning provider's
suggestion, or household membership alone.**

**Evidence Eligibility**
The gate applied **before any weighting**. Evidence lacking consent, disabled, prohibited by policy,
inapplicable to the claim, beyond its freshness bound, or belonging to another Person or purpose is
**excluded with a reason** — never merely down-weighted.

**Candidate Separation**
The governed requirement that the leading candidate exceed the next by a stated margin before `known`
may be asserted. Where it is not met, the outcome is `ambiguous`. **The numerically highest candidate
is never silently selected.**

**Speech Region (DL-50, DL-147)**
A portion of a voice capture the Voice Identity runtime has sufficient technical basis to treat as
belonging to one detected speaker, for the purpose of producing a Voice Identity evidence observation.
**Not a new governed record class** — it is the existing speech-region-segmentation input/implementation
concept named in [../architecture/adr-wyoming-compatible-voice-evidence-runtime.md](../architecture/adr-wyoming-compatible-voice-evidence-runtime.md)
§13, reused unchanged. The governed evidence artifact remains the **Voice Identity evidence record**
(the existing unbound Voice Evidence Record, **DL-50**), produced per qualified speech region, never
per capture. A capture may contain zero, one, or several supportably distinguished speech regions.
Model: [../architecture/adr-multi-speaker-evidence-and-speaker-plurality.md](../architecture/adr-multi-speaker-evidence-and-speaker-plurality.md)

**Speaker Plurality (DL-147)**
The evidence that a voice capture contains **more than one** supportably distinguished speech region,
distinct from `ambiguous` (**DL-38 F8**, one speech region whose leading candidate fails separation).
A capture may therefore yield zero, one, or multiple Voice Identity evidence records — one per
supportably distinguished speech region, each independently fused through the existing Identity Fusion
Function. Multiple records never multiply confirmation for the same Person within one correlation
family (**DL-38 F2**); an unresolved second speaker uses existing **DL-33** Unknown Person semantics;
resolved speakers never establish audience composition on their own (**DL-34**). **Distinct from
audience composition's own "Unresolved plurality" state** in
[communication.md](communication.md), which answers who could perceive a delivery rather than who
spoke. Overlapping speech that cannot be supportably separated is never fabricated into plurality.
Model: [../architecture/adr-multi-speaker-evidence-and-speaker-plurality.md](../architecture/adr-multi-speaker-evidence-and-speaker-plurality.md)

**Confidence Normalisation**
The mapping from an ordinal support level to a **confidence band** through a versioned band map. A
normalised numeric may accompany the band as a deterministic ordering value; **the band is
authoritative**, and the numeric is never a probability, a likelihood, or a measured accuracy. The band
enumeration and its meaning are **DL-39**.

**Unknown Person**
A **valid** Identity Assertion outcome: a human participant is supported for the stated purpose, but no
eligible known Person can be established. Momentary, expiring with the assertion. **Not** an error,
not `unavailable`, not an ambiguous choice among known candidates, **not a Home Assistant Person**,
not a profile, and not a permission. **Distinct from a known Person whose Voiceprint is specifically
unavailable pending manual re-enrollment (DL-146)** — the latter is a named, known Person with a
capability-availability condition, never reported or treated as Unknown Person; an unidentified
speaker encountered during such a migration is still an ordinary Unknown Person outcome, and is never
told which known Person requires re-enrollment.
Model: [person-and-identity.md](person-and-identity.md)

**Known Non-Resident Person**
A specific, intentionally configured Person who is not a resident — and who may therefore carry a
native Person reference, consent, permissions, and governed extensions. **Known**, and therefore never
an Unknown Person.

**Person Extension**
A household-facing, collective name for the totality of HTBW's governed configuration for a Person —
permissions, Vocabulary, preferences, relationships, and consent (**DL-71**). **Not a new store or a
new responsibility**: each piece remains owned by the responsibility that already owns it (**DL-31**
— "distributed, each extension keeps its own owner"). Person Setup is the shared configuration
experience across that distributed ownership.

**Guest fallback Person Extension**
Exactly one existing, deliberately configured Person a household may designate as the default
consulted when Identity yields **Unknown Person** (**DL-71**). Consulting its settings as interaction
defaults creates **no Identity Assertion** binding Unknown Person to it; Unknown Person remains
exactly what it already is (**DL-33**). May hold resources, Vocabulary, permissions, and relationships
if deliberately configured — none of that is prohibited by default.

**Copy Settings From Person**
A setup-time convenience that copies permissions/allowed interactions, Person Vocabulary, and
preferences/presentation defaults from one Person Extension into another, persisted independently at
the destination (**DL-71**). **Never copies** resources, relationships, consent records, identity
evidence, or other Person-bound state. Creates no runtime inheritance and no Role.

**Unknown Evidence Source**
An observed evidence source that is associated with no Person — an unassociated proximity source, an
unassociated device tracker, an unmatched voice sample, an unauthenticated interaction, or occupancy
without identity evidence. It may support an Unknown Person assertion. It **never** independently
establishes a Person, a role, a recurring individual, the same actor across time, permission, or
intent, and it creates no durable identity record.

**Unidentified-Person Policy**
The Operational-Trust-owned policy applied to a request attributed to an Unknown Person. **A policy
subject, never a profile and never a person**: it holds no preferences, no history, and no learning,
and it inherits nothing from any resident.
Model: [operational-trust.md](operational-trust.md)

**Fact**
An authoritative, governed statement about what is true now, owned by Truth, carrying provenance,
confidence, and validity.
Model: [truth.md](truth.md)

**Composite Fact**
A Fact that Truth derives by combining **more than one different Environmental Purpose's** current
Fact through a named, versioned formula — for example Dew Point, derived from Temperature and
Humidity. Also called a **Formula-Derived Fact**. It is never a same-purpose combination of equivalent
sensors: for an ordinary directly measured Environmental Purpose, Truth reads one selected **Primary
Authority**'s current state as an **Authority-Derived Fact** instead (**DL-62**, resolving OD-17).

> **Composite Fact is not related to the superseded term "Composite Room".** A Composite Fact is about
> combining *different-purpose evidence*. A Merged Room is about combining *Physical Rooms*. A
> Composite Fact may be scoped to a Room or to a Merged Room.

**Authority-Derived Fact**
The ordinary product of Room Configuration's Primary Authority selection: a Truth Fact read from one
selected source's current state, carrying Truth Confidence, provenance, freshness, and validity, but
**no contributor coverage** — it states that the household selected this source to represent the Room
purpose, never that every possible sensor agrees (**DL-62**).
Model: [truth.md](truth.md)

**Formula-Derived Fact**
A Composite Fact that combines more than one **different** Environmental Purpose's current Fact
through a named, versioned deterministic formula. Preserves its input Fact references, input validity
and confidence, derivation identity and version, formula or provider provenance, produced value, unit,
Truth Confidence, validity, and a named failure reason where not produced. A missing or invalid
mandatory input publishes it as `unknown` — never a partial calculation, never a retained last value
(**DL-62**).
Model: [truth.md](truth.md)

**Genuine Truth Conflict**
Two or more currently eligible, semantically comparable claims addressing the same Subject,
predicate/Fact purpose, context, and evaluation time, remaining independently eligible after Truth's
qualification order runs, and mutually incompatible, with no accepted authority-selection, validity,
availability, configuration, Identity, or Stewardship rule already explaining the difference. Truth
publishes a reduced-confidence Fact, an `unresolved` Fact, or `unknown` — never an average, a majority
vote, or a universal provenance-class precedence (**DL-63**).
Model: [truth.md](truth.md)

**Truth Conflict Policy**
The versioned, Fact-class-scoped configuration governing disagreement thresholds, semantic
comparability, publication minimums, confidence-reduction rules, range eligibility, and persistence
conditions for a **Genuine Truth Conflict**. Never contains Identity Fusion rules, person-ranking
rules, universal provenance precedence, or Stewardship significance. Every conflict outcome references
the policy version used; a later policy change never rewrites a Historical Fact (**DL-63**).
Model: [truth.md](truth.md)

**Environmental Purpose**
One of Room Configuration's extensible, household-oriented environmental meanings a source may be
mapped to in a Room — for example temperature, humidity, dew point, illuminance, UV, VOC, particulates,
CO2, mold index, leak, pressure, vibration, or noise. The set is never closed and never claims a
household has every sensor (**DL-60**).
Model: [room-configuration.md](room-configuration.md)

**Primary Authority**
For an Environmental Purpose in a Room, the single **required** source a direct Room-level question
resolves to — at most one per purpose, deterministic, and identical for a Physical Room and a Merged
Room. Distinct from **Secondary/Corroborating** participation, and never runtime-arbitrated among
equivalent sources (**DL-60**, **DL-62**).
Model: [room-configuration.md](room-configuration.md)

**Direct Environmental Measurement**
A value a device or integration reports as its own observation of an environmental property — for
example a thermostat's temperature reading. May be selected as a Room's Primary Authority for the
corresponding Environmental Purpose, producing an Authority-Derived Fact (**DL-62**).
Model: [truth.md](truth.md)

**Provider-Derived Environmental Indicator**
A value an external device, integration, or service **calculates** from one or more measurements,
historical trends, or a provider-owned algorithm, and exposes to Home Assistant as a native entity —
for example a device's Dew Point, Mold-Free Index, Health Index, Performance Index, or Virus Index
entity. May be selected as a Room's Primary Authority for a compatible Environmental Purpose, producing
an **Authority-Derived Fact that preserves the provider's identity and provider-qualified name — never
an HTBW Formula-Derived Fact merely because the provider's calculation used more than one measurement
internally.** HTBW makes no independent scientific claim about the provider's algorithm or cited limits;
it states only that the selected entity currently reports this value. Distinct from Foundation's
**Service** (an external provider *relationship*, `asset.md`) — this term describes an external
provider's calculated *environmental value* (**DL-62**).
Model: [truth.md](truth.md), [room-configuration.md](room-configuration.md)

**Person Environmental Requirement**
A Person-scoped declared minimum, maximum, or acceptable range for a **DL-60** Environmental Purpose,
reusing the Asset environmental-limit pattern without treating the Person as an Asset. Held by
Foundation, coordinated through Person Setup, self- or proxy-declared (**DL-56**, **DL-57**), and
evaluated by Stewardship against current Room Environment Facts only while a valid Contextual
Person-Presence Fact places the Person in that Room (**DL-61**). Never a diagnosis, a clinical
threshold, or a medical determination.
Model: [stewardship.md](stewardship.md)

**Configuration Completeness**
Of the Environmental Purposes a household has selected as *applicable* to a Room, the fraction that
currently have a configured source. A **Room Configuration** concern, distinct from Environmental
Coverage and Truth Confidence. An inapplicable, unconfigured purpose never counts against it (**DL-61**).
Model: [room-configuration.md](room-configuration.md)

**Environmental Coverage**
Of a Room's *configured* Environmental Purposes, the fraction currently available with a valid Fact — a
projection over Truth's per-Fact validity (**DL-59**), never itself a Truth Fact, never Truth Confidence,
and never Configuration Completeness (**DL-61**).
Model: [stewardship.md](stewardship.md)

**Room Environmental Status**
A non-authoritative household-facing projection over current per-subject Stewardship evaluations for a
Room's applicable Persons, Pets, and Assets. Never a Truth Fact, never a probability, never a medical or
clinical status, and never a replacement for an individual requirement evaluation; any presentation
color is presentation only, and every projected state drills through to its subject, Fact, requirement,
evaluation, significance, provenance, confidence, and validity (**DL-61**).
Model: [stewardship.md](stewardship.md)

**Presence**
A Truth fact that a specific person is in a specific Room.

**Occupancy**
A Truth fact that a Room contains one or more people, whether or not they are identified.

**Contextual Person-Presence Fact**
The authoritative combination: *this identified person is present in this Room now.* Produced by
Truth, not by Identity.

**Fact Subject**
The Foundation object a Fact is about, referenced by its stable identifier: **Home, Room, Merged Room,
Person, Pet, Asset, or Device**. The Fact is **one extensible model across every Subject**; no parallel
assertion type exists for any of them.
Model: [truth.md](truth.md)

**Location Fact**
A Truth Fact whose Statement places its Subject somewhere in the Home **now**, carrying confidence,
provenance, freshness, and validity. A **Person**-subject Location Fact is the **Contextual
Person-Presence Fact** and requires an Identity Assertion first. A **Pet**, **Asset**, or **Device**
subject requires **no Identity Assertion and must not be routed through Identity**. A Room-level Location
Fact is published only from evidence whose Room granularity is actually grounded. Where nothing can be
asserted, Truth publishes `unknown` and **never defaults to a Room**.
Model: [truth.md](truth.md)

**Declared Location**
The configured, durable statement of where something belongs or is kept, held by **Foundation** as the
`located-in` relationship. It carries no confidence, is not evidence-derived, and **is never the current
Location Fact**.
Contract: [../contracts/foundation-contract.md](../contracts/foundation-contract.md)

**Current Location**
Where something **is now** — a **Truth** Location Fact. Where declared and current location disagree,
**current location prevails as the Fact** and the declared relationship is unchanged.
Model: [truth.md](truth.md)

**Engagement Fact**
A Truth Fact stating that **an interaction is occurring**. It may carry the interaction channel, the
interaction surface, the Room Context or `unresolved`, freshness, and provenance. **It must never
identify the engaging Person.** It is not an Identity Assertion, never nominates a candidate Person, and
is **not** *Current Engager*.
Model: [truth.md](truth.md)

**Interaction Surface**
The device or endpoint through which an interaction arrived — a participating voice assistant, a kiosk,
a Companion App, a wearable, a browser session, or a physical control. A surface may be **room-bound**,
in which case Room Configuration supplies the Room Context, or **not room-bound**, in which case Room
Context resolution is **open decision OD-73**. A surface identifies a **thing, never a person**; who is
engaging is answered only by a purpose-specific Identity Assertion.

**Historical Fact**
A Fact that is no longer current — superseded, withdrawn, operationally expired, or otherwise past.
Owned by **Truth**, which is the system of record for both present and historical Facts. A Historical
Fact is never presented as current, is never actionable, must not silently become current again, and
is not a retained raw evidence payload.
Model: [truth.md](truth.md), [temporal-record.md](temporal-record.md)

**Provenance**
The recorded lineage of a piece of evidence, assertion, fact, decision, or record: where it came
from, who or what produced it, and when.

**Confidence**
A stated degree of belief attached to an assertion or fact. Confidence is never silently discarded.
**This is a general term, never itself a machine-form field.** The two governed, separately-typed
forms are **Truth Confidence Band** (Truth-owned, **DL-58**) and **Identity Confidence Band**
(Identity-owned, **DL-39**) — they share household-facing labels and nothing else, and are never
converted, averaged, or compared as though they measured the same thing.

**Truth Confidence Band**
One of exactly four ordered levels — **Low < Moderate < High < Very High** — expressing the strength
of qualified evidentiary support for a Truth Fact under the applicable Truth evaluation policy. Applies
identically across every Fact Subject (Home, Room, Merged Room, Person, Pet, Asset, Device) and Fact
class. **Never probability, measured accuracy, or certainty; never a DL-39 Identity Confidence Band;
never authorizes anything.** Independent of freshness, provenance, and contributor coverage. An
optional normalised numeric may accompany the band as a non-authoritative deterministic ordering value
only. `None`, `unknown`, `unresolved`, `stale`, and `withdrawn` remain first-class Fact states, never a
fifth band.
Model: [truth.md](truth.md)

**Freshness**
How recently the underlying evidence was observed, and whether it remains valid.

**Current-State Source**
A Fact source whose integration intends its state to represent Home Assistant's **current** state
(e.g. a presence sensor, a door, a valve, an environmental sensor, device availability, a current BLE
nearest-proxy state). Classified by documented integration semantics, never by domain or device class
alone. Remains a valid current Fact while available and while its documented semantics support a
current claim; never aged by an HTBW-imposed generic delay (**DL-59**).
Model: [truth.md](truth.md)

**Point-in-Time Observation Source**
A Fact source whose value names a **prior event or observation** (e.g. last motion detected, last
doorbell ring, last-seen timestamp). Carries an operational validity window and **never becomes a
current-state claim merely because its timestamp exists** (**DL-59**).
Model: [truth.md](truth.md)

**Fact Validity**
Whether a Fact remains current — a dimension **separate from Truth Confidence** (**DL-58**),
provenance, and coverage. Governed for a Current-State Source by availability and documented
integration semantics; governed for a Point-in-Time Observation Source by an operational validity
window. Operational expiration is a Truth lifecycle transition (**DL-25**) and never rewrites the
Fact's Historical confidence (**DL-59**).
Model: [truth.md](truth.md)

**Context**
The assembled set of resolved room context, identity assertions, facts, preferences, obligations,
and policies available when a decision is evaluated.

**Rejected terms**

| Rejected term | Canonical mapping |
|---|---|
| **Current Engager** | **Not an HTBW architectural term, and it must not be introduced.** Who is engaging is answered by the applicable **Assertion Purpose**, produced by **Identity**: **Speaker Attribution** (who most likely spoke), **Room Presence** (who is likely physically present in this Room), **Household Presence** (who is likely home), **Interaction Initiator** (who initiated this digital action), **Authenticated Session Identity** (which authenticated account initiated the request), or **Endpoint Context** (through which managed endpoint this arrived). **Use the existing purpose-specific assertions.** A single fused "engager" result would recreate the general-purpose identity score prohibited by **DL-32** and **DL-38**, break the **F1** purpose ceilings, break **DL-36**'s four independent consumers, and break **DL-34**'s separation of Requestor, Speaker, Present Person, Potential Listener, Authorized Recipient, and Delivery Target. **That one Person may be High for Household Presence, High for Room Presence, Moderate as the current speaker, confirmed as an authenticated account, and `unknown` as the physical holder of the device is the point — the architecture preserves those differences rather than averaging them away.** The Truth-side counterpart is the **Engagement Fact**, which states that an interaction is occurring and **never who is engaging** |
| **Room Health**, **Room Confidence**, **People Health** | **Not HTBW architectural terms; no synthetic authoritative state exists under any of these names** (`stewardship.md`, *"Room health" is not an HTBW term*; **OD-69**). A household-facing environmental summary must decompose into individual Truth Facts (each with its own Truth Confidence Band — **DL-58** — validity, and provenance) and separately owned Stewardship obligation states; it may summarize, but may never create a new determination or present one aggregate verdict as authoritative. **A conflict was found, not resolved**: current Concierge implementation evidence offers "People Health" and "Room Confidence" as selectable household-facing output labels, inconsistent with this prohibition — tracked as implementation-remediation evidence on **OD-69** |
| **Composite Contributor** (same-purpose sensor aggregation) | **Not an ordinary-path HTBW mechanism.** Room Configuration's earlier four-state disambiguation model (**DL-60**) included a same-purpose aggregation role; **no accepted household use case ever required combining multiple equivalent measurements of one Environmental Purpose into a single Room Fact**, and the role was removed from the ordinary path, narrowing Room Configuration to **Primary Authority** (required), **Secondary/Corroborating**, and **Explicit Exclusion** (**DL-62**, resolving OD-17). Use **Primary Authority** for the ordinary Room-level question, and a **Formula-Derived Fact** for a genuinely different-purpose derivation (for example Dew Point) |
| **HTBW Health Index**, **HTBW Performance Index**, **Aggregate Room Confidence** | **Not HTBW architectural terms; HTBW invents no such score.** A selected provider's own indicator (for example *"air-Q Health Index"* or *"air-Q Performance Index"*) may be displayed as a **Provider-Derived Environmental Indicator** with its provider-qualified name intact; **HTBW never adopts, recreates, or shortens it into an unqualified HTBW-owned health, wellness, or performance claim**, never presents it as a Person's health or performance, and never lets it override a subject-specific Environmental Requirement evaluation. **A provider's product name remains a valid label for the provider's own output; the unqualified HTBW terms above remain rejected regardless of what any provider names its indicator** (**DL-62**) |

> A **rejected** term differs from a **superseded** one. A superseded term named something real that has
> since been renamed. **A rejected term names a construct the architecture does not have, and adopting it
> would collapse distinctions that are deliberately kept apart.**

**Household Knowledge Provider**
**Accepted 2026-11-05 (Issue #188, formal acceptance review PASS).** (**DL-81**) The
architecture-only boundary governing retrieval over household documents and
records for AI-assisted answers: authoritative sources → governed ingestion or query connector →
extraction and classification → asset/document association, consumed by reference from Asset
Intelligence → structured indexes and embeddings → retrieval → a replaceable Reasoning Provider →
a provenance-aware answer (**DL-82**) → Identity- and Operational-Trust-governed disclosure. **It is
not a responsibility, not a second asset catalog, and not a competing document repository.** Household
knowledge is durable; the Reasoning Provider it consults is replaceable. **BehavesWell Extended
Intelligence** (formerly **Home Steward**; **DL-131**, renamed by **DL-153**, below) is accepted as this
pipeline's household-facing product consumer — the pipeline itself remains
a provider-agnostic architectural boundary/role, never itself a product name.
ADR: [../architecture/adr-household-knowledge-provider-governance.md](../architecture/adr-household-knowledge-provider-governance.md)

**Incident**
**Accepted 2026-11-05 (Issue #87, formal acceptance review PASS).** (**DL-134**) A bounded, governed
event scope used for historical reconstruction, retrieval, preservation scope, Evidence Package
projection, or related explainability where several authoritative records must be considered
together. Constructed from existing authoritative records and scope constraints (time, Room/spatial,
governed Subject, Correlation/Causation Identity, record classes, explicit inclusion/exclusion) when a
governed operation requires a bounded event context. **An Incident is not**: a persisted Home object;
a Case; an artifact; a **DL-45** Governing Parent; a durable actor profile; a store; or a new
responsibility. Nothing creates a durable Incident — a governed operation constructs an Incident scope
when needed, and when the operation ends no separate Incident object survives unless some other
already-accepted durable construct (a Decision Trace, a Preservation Hold, an Evidence Package)
independently persists information under its own lifecycle. **Incident has no lifecycle and no DL-47
retention of its own.** A Historical Reconstruction, a Preservation Hold, and an Evidence Package
describing the same household event may reuse a coherent Incident scope definition; none of them is
owned by it, and none may treat it as a shared container.
ADR: [../architecture/adr-incident-and-case-object-model.md](../architecture/adr-incident-and-case-object-model.md)

**Identity Subject**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** (**DL-84**) The name for
Foundation's existing, general concept — not new in substance — that **every**
Foundation object type (Home, Room, Person, Asset, Pet) already carries a stable, canonical, governed
identifier other records reference ([home.md](home.md)'s "Provides: Canonical identifiers for every
household object"). Contrast **Identity Participant**, below.

**Identity Participant**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** (**DL-84**) The name for the
narrower subset of **Identity Subjects** additionally evaluated by the
**Identity** responsibility's confidence/attribution/evidence-fusion model (**DL-32**, **DL-38**).
**Person is currently the only Identity Participant.** Home is an Identity Subject and is **never** an
Identity Participant — it is never confidence-scored and produces no Identity Assertion.

**Home Identity**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The formalization (**DL-84**)
of the Home as a first-class **Identity Subject**, distinct from Person
(Individual, an Identity Participant) and from Guest (a Role, never an identity class). Foundation
owns the authoritative Home record unchanged; Concierge resolves "Home" as the addressed conversational
subject by consuming a Foundation/Room-Configuration-owned Contextual Vocabulary resolution extended
to Home scope; the resolved identifier is Foundation's existing canonical Home identifier; the
addressed Home appears in the Decision Trace as a resolved vocabulary target, never as an Actor or
**DL-73** Person Attribution outcome. Relates to, but does not decide, **OD-01** (the Home's
Home-Assistant-level backing representation). **Does not create an eighth responsibility, a third
identity category, or a confidence/attribution model for the Home**, and does not reopen **DL-33**'s
or this glossary's existing **Role** and **Caretaker** entries, which already correctly treat Guest and
caretaker as Roles/relationships, not a fourth identity class.
ADR: [../architecture/adr-home-identity-and-home-intelligence-governance.md](../architecture/adr-home-identity-and-home-intelligence-governance.md)

**Home-Owned Resource**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The category (**DL-85**) of
resource or responsibility that belongs to the Home rather than to one
individual's caretaking of it — for example a **Home Mailbox** or a **Home Calendar**, below.
Consistent with [home.md](home.md)'s existing "Owns" list and Home-scoped state. **Foundation owns the
binding (the assignment) between the Home and the actual external account directly** (**DL-115**); see
**Home-to-External-Resource Association Ownership (OD-90)** below.

**Home Calendar**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The (**DL-85**) Home-owned,
Stewardship-scheduled authoritative record of *what the Home is responsible
for, and when* — service appointments, inspections, deliveries, housesitter periods — distinct from a
person's own personal or caretaker calendar, which answers a different question and never marks a
Home obligation scheduled or completed merely by holding a reminder. Formalizes, without creating new
ownership, the "home maintenance calendar" already named in [home.md](home.md) and the
"caretaker-calendar projections" already owned by Stewardship
([stewardship-contract.md](../contracts/stewardship-contract.md)).

**Home Mailbox**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The (**DL-85**) Home-owned
mailbox category for service, vendor, warranty, invoice, and appointment
correspondence directed at the household rather than at one resident. See **Home-to-External-Resource
Association Ownership (OD-90)** for the account-binding decision (**DL-115**: Foundation).

**External-Resource Association**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The (**DL-85**) Foundation
relationship type — a **subject** (a Home or a Person), an **external resource
reference** (never its content or credentials, **DL-46**), and a fixed minimal lifecycle (creation,
disclosure, reassignment, revocation, stale-detection, retention under **DL-47**, Decision Trace
citation under **P30**). Restates the existing Foundation-defines-the-relationship /
responsibility-owns-the-assignment split already used for `caretaker-of`
([foundation-contract.md](../contracts/foundation-contract.md)). **Person-to-External-Resource
Association Ownership (OD-77, resolved as DL-139)** and **Home-to-External-Resource Association
Ownership (OD-90, resolved as DL-115)** are two separate, independently closed **assignment-ownership**
decisions that both specialize this one relationship-type shape and both selected **Foundation**,
conforming to it unchanged in lifecycle, revocation, provenance, and Decision Trace behaviour.

**Home-to-External-Resource Association Ownership (OD-90)**
**Resolved as DL-115 (accepted 2026-11-02, Issue #189, formal acceptance review PASS).** **Foundation
owns** the Home-scoped **assignment** of the **External-Resource Association** relationship type,
above, between the Home and an external mailbox/calendar account — directly on the Home object, by the
same Foundation-held-declarative-binding pattern already used for `located-in`/`owner-of`.
**Reconciled with, and resolved alongside,** **Person-to-External-Resource Association Ownership
(OD-77)**, below — both share the same relationship-type shape and were decided separately, because
the Home carries no equivalent of the **DL-71** Person Extension's distributed-ownership model.
See [decision-ledger.md](../governance/decision-ledger.md).

**Person-to-External-Resource Association Ownership (OD-77)**
**Resolved as DL-139 (accepted 2026-11-05, Issue #148, formal acceptance review PASS).** **Foundation
owns** the Person-scoped **assignment** of the **External-Resource Association** relationship type,
above, between a Person and an external calendar, mailbox, media profile, audiobook account,
reasoning-provider profile, or other supported external resource — mirroring **DL-115**'s Home-scoped
assignment in shape, differing only in subject (Person, sitting inside the **DL-71** Person Extension's
distributed-ownership model) and consuming the identical Foundation-defines-the-relationship/
responsibility-owns-the-assignment split already used for `caretaker-of`. **Internal Person-device
associations (BLE, phone, watch) are not Foundation's** — they remain Identity's **Identity Evidence
Association** (**DL-32**) or Continuity's delivery-surface preference, unchanged; this decision is
grounded directly in DL-115's precedent, not in an (inaccurate) claim that internal associations are
already Foundation's.
See [decision-ledger.md](../governance/decision-ledger.md).

**Share with Home Intelligence**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** The (**DL-85**) governed,
revocable, source-specific disclosure control exposed by the HTBW capability
that already owns a source's meaning (a Home Mailbox, a Home Calendar, an Individual's permitted
personal calendar, or Asset Intelligence under **DL-81**), making that source available to a Home
Intelligence consumer. **It means governed availability, never automatic, permanent, bulk copying into
an AI/vector datastore.** Reuses existing Operational Trust disclosure evaluation (**DL-34**,
**DL-36**) and the **DL-56** consent-record shape; creates no second consent or provenance model.

**Home Intelligence**
**Accepted 2026-10-14 (Issue #191, formal acceptance review PASS).** (**DL-86**) The optional,
separately deployable product/deployment boundary that may host the **Household
Knowledge Provider** pipeline (**accepted DL-81**, Issue #188) and a **Reasoning Provider**
(**accepted DL-93**, **OD-67** closed, Issue #132). Analogous to the
already-accepted standalone Asset Intelligence product boundary (**DL-08**, narrowed by **OD-20**): it
may have its own repository, lifecycle, failure domain, installable package, and versioned API
boundary, but **no HTBW Core capability may require it to be installed**, and its absence is a
declared-dependency **unavailable** outcome (**DL-41**), never a Home Core failure. Discovery and
trust-establishment mechanics are explicitly not decided (**#190**). **Home Core** is the paired term
for Home Assistant, HTBW, and Concierge operating independently of Home Intelligence. **Home
Intelligence is the deployment/hosting boundary — it is not, by itself, the household-facing
commercial product name for a specific capability it may host.** Contrast **BehavesWell Extended
Intelligence** (formerly **Home Steward**; accepted by **DL-131**, renamed by **DL-153**), below: it
**may optionally** be deployed within the Home Intelligence hosting boundary but is never required to
be, and Home Intelligence is never renamed or redefined by its acceptance. Ordinary questions about
governed operational Home state (*"why are the Den shades closed"*) are answered by
Truth/Stewardship/Explainability/Concierge directly and are not routed to BehavesWell Extended
Intelligence merely because it exists.
ADR: [../architecture/adr-home-identity-and-home-intelligence-governance.md](../architecture/adr-home-identity-and-home-intelligence-governance.md)

**BehavesWell Extended Intelligence** (formerly **Home Steward**)
**Successor public product name, DL-153 (2026-11-10, Issue #214), for the product DL-131 accepted as
Home Steward** — one product renamed, not a second product. An **independent, separately installed**
product for private/local reasoning across explicitly authorized sources. **It is not a BehavesWell
Framework stage, not Layer 0 Foundation, not part of BehavesWell Core, not an Edition, not Stewardship,
not Concierge, not Home Intelligence, and not General Reasoning.** *"Extended"* describes extension of
authorized **reasoning context**, never of operational authority: connecting more sources grants no
additional authority, and Operational Trust and every other governed authorization boundary continue to
apply. Formal branded notation: **BehavesWell © Extended Intelligence** (never in an identifier). The
Home Steward repository and its technical identifiers are **not** renamed by DL-153. The accepted
definition below is DL-131's, recorded under the former name and unchanged in substance:

**Accepted 2026-11-05 (Issue #206, Governance Review, formal acceptance review PASS).** (**DL-131**)
HTBW's locally governed AI knowledge assistant: it reasons over HTBW/Home Intelligence context
supplied through governed boundaries plus additional household knowledge the household has explicitly
authorized it to consume (documents, financial/banking records, Asset manuals, insurance, maintenance,
and administrative information), so that Concierge and other responsible HTBW capabilities may obtain
an answer from authorized household knowledge the Home would otherwise need to ask a Person to
provide. **It is an AI extension to HTBW: it does not replace HTBW, and does not assume ownership of
any HTBW responsibility merely because AI/LLM reasoning enhances that responsibility.** It **consumes**
the accepted **Household Knowledge Provider** pipeline (**DL-81**) as one capability it is built on,
without being identical to it; it **may optionally** be deployed within the accepted **Home
Intelligence** (**DL-86**) hosting boundary, without requiring it; and it **may optionally** be
explicitly configured as a **DL-93** Reasoning Provider entry, subject to DL-93's existing, unchanged
Person → Integration-default → unavailable resolution order (no Room step, no runtime discovery) and
never auto-substituted into the General Reasoning fallback chain. Home Steward may substitute for
asking a Person for already-authorized **knowledge**; it may never substitute for asking a Person for
current **intent**, consent, confirmation, or authorization absent separate, explicit HTBW delegation.
No currently accepted HTBW responsibility (Stewardship, calendar, Asset documents, email, Identity,
Operational Trust, Concierge, etc.) is transferred to Home Steward by this acceptance; a capability may
be HTBW-owned and Home-Steward-enhanced without becoming Home-Steward-owned.
ADR: [../architecture/adr-home-steward-product-boundary.md](../architecture/adr-home-steward-product-boundary.md),
[../architecture/adr-behaveswell-framework-foundation-core-edition-and-context-identity.md](../architecture/adr-behaveswell-framework-foundation-core-edition-and-context-identity.md)

**Home Steward**
The **former/working name** of **BehavesWell Extended Intelligence** (**DL-153**); see that entry. Retained
in historical text (DL-131, its ADR) and in that product's repository identifiers. Not a separate product.

---


## Time and history

All terms in this section are defined by the Foundation-owned shared temporal model.
Model: [temporal-record.md](temporal-record.md)

**Current Projection**
The representation answering *what is true or configured now* for a governed record. Mutable,
optimised for runtime, owned by the responsibility that owns the record. Determining current state
must never require replaying complete history.

**Change Record**
An immutable record of *what changed* to a governed record: subject, change type, Effective Time,
Recorded Time, actor, prior and new version references, changed fields, provenance, and privacy and
retention classification. Owned by the responsibility owning the changed record.

**Domain Event**
A meaningful occurrence **in the household** — a door opening, occupancy becoming established, a
transfer being requested.

> **A Domain Event is something that happened in the household. A Change Record is something that
> happened to a governed record.** They are distinct object kinds and must never be collapsed into a
> single generic event type. Neither revives the superseded [event-model.md](event-model.md).

**Snapshot**
Governed state at a point in time for a bounded scope, identifying the exact record versions included
and the last-applied Change Records. **An accelerator for reconstruction, never an independent source
of truth.** A Snapshot never rewrites history, never replaces provenance, never reinstates content
removed under privacy policy, and never hides a gap.

**Governed Reference**
An immutable pointer to an **exact version** of a governed record. Transfers no ownership, permits no
re-derivation, and must resolve or be explicitly reported as unavailable. A dangling reference is
reported, never silently rendered as though the source record never existed.

**Version Identity (DL-104)**
The identity by which one exact revision of a continuously-revised Subject is addressed, so that
dependent records may reference versions rather than mutable objects. **An opaque, per-version
identifier** — never a monotonic counter (restore/migration cannot be relied upon to reconstruct "the
last number used" without risking reuse), content hash (its only motivation is already met by the
constitutionally required Changed Fields element), or a bare timestamp (clock skew makes it unsafe as
an exact identity). Paired with **Governed Object Identity** (Subject Type + Subject ID) to form a
complete exact-version reference. Ordering comes from the existing Prior/New Version Reference chain
and Effective/Recorded Time, never from the identifier's own value.
Model: [temporal-record.md](temporal-record.md), "Identifier, Version Identity, Correlation, and
Causation (DL-104)"

**Governed Object Identity (DL-104)**
The stable identity of a logical governed object across every revision it undergoes — **Subject Type**
+ **Subject ID**, already required on every Change Record. Distinct from **Version Identity**, which
names exactly one revision of that object. Applies only to a record kind with a continuously-revised
Subject; a one-shot immutable occurrence (a Domain Event, a Snapshot, a Decision Trace) instead carries
a single immutable **Record Identity**, collapsing object and version identity into one value.

**Correlation Identity (DL-104)**
Not a separately-generated or independently threaded field. Correlation is a **derived property of the
Governed Reference graph**: every record cites the reference or Record Identity of whatever triggered
it, and "what belongs to one governed evaluation" is reconstructed by following that chain. For the
ordinary one-trigger/one-evaluation case, a Decision Trace's own Trace ID already serves as the
practical anchor. Bounded to one governed-evaluation chain; never a durable cross-visit identity for an
Unknown Person (**DL-33**, **DL-35**).

**Causation Reference (DL-104)**
A directed Governed Reference or Record Identity citation expressing that one specific record caused
another, used only where accepted evidence actually establishes the relationship — never inferred from
correlation, shared Home Assistant Context, or timing alone. Within one Decision Trace, causation is
already carried by its own owned, ordered fields; across traces, the downstream record cites the exact
upstream record that triggered it.

**Trace ID (DL-104)**
A Decision Trace's own immutable **Record Identity** — a trace is produced once, for one evaluation,
and is never revised in place, so its object identity and version identity collapse into this one
value. Not Correlation Identity: see **Correlation Identity (DL-104)**.
Model: [decision-trace.md](decision-trace.md)

**Effective Time**
When a change took effect in the household.

**Recorded Time**
When HTBW recorded the change. Distinct from Effective Time; both are constitutional. A correction is
a **new** Change Record, never an overwrite.

**Export Generation Time (DL-136)**
When a Portability Export itself was assembled. Describes the export *operation*, never a record's own
Effective Time or Recorded Time, and the two are never confused.

**Historical Reconstruction**
A projection of governed state or activity for a past time or range, assembled from the nearest valid
Snapshot plus subsequent Change Records in Effective Time order. **A projection — never a store and
never a source of truth.** A reconstruction containing an unreported gap is a defect.

**Preservation Hold**
A policy marker protecting applicable records from normal purge, truncation, archival deletion, or
retention-driven deletion. Authorised by **Operational Trust**; enforced by each responsibility over
its own records. An HTBW architectural term, **not a claim of legal effect**.

**Unknown Actor Reference**
A bounded, non-Person reference within a **single** Historical Reconstruction, grouping observations
sufficiently supported as belonging to one actor. Part of the projection — **never a store, never an
identity, never a role, and never proof that the observations share one human**. Temporal proximity
alone never establishes one. Carries a **Primary Hypothesis Label**, a **Criteria Satisfaction
Record**, **Supporting Evidence**, and **Contradicting Evidence** (**DL-74**). **Never retrospectively
convertible into a Person Association, for any evidence class, by any authority (DL-108).**
Model: [temporal-record.md](temporal-record.md)

**Primary Hypothesis Label (DL-74)**
The sole summarising output of an Unknown Actor Reference reconstruction: **Probably One Actor**,
**Probably Multiple Actors**, or **Unresolved Plurality**. Never a numeric score, probability,
percentage, or weighted calculation. Derived from the pattern of a **Criteria Satisfaction Record**,
never from a calculation. **Unresolved Plurality is a first-class, non-ordered outcome, never a
synonym for low confidence in a one-actor hypothesis.** ⚠️ **Name collision, not a reuse.** This is
**not** Audience Composition's existing *"Unresolved plurality"* state (**DL-34**): that state answers
*who could perceive* a delivery; this answers *was this the same actor*. The two are never
convertible, never compared, and never collapsed into one meaning. Structurally distinct from **DL-39**
Identity confidence, **DL-58** Truth confidence, **DL-73** Behaviour Source confidence, **DL-40**
Required Confirmation Strength, and **DL-34** Audience Composition — confirmed by a full repository
vocabulary review before this term was accepted.

**Criteria Satisfaction Record (DL-74)**
The combination mechanism for a Primary Hypothesis Label. Each of **DL-35**'s six accepted correlation
factors — adjacency, travel plausibility, evidence continuity, entry and exit, contradictions, and
competing-actor evidence — is individually recorded as exactly one of **Supports Hypothesis**,
**Contradicts Hypothesis**, **Unavailable**, or **Not Applicable**. **No weighting, ranking,
averaging, scoring, or probability is applied.** A contradiction is surfaced directly as its own entry
and is never averaged away; a material contradiction may force **Probably Multiple Actors** or
**Unresolved Plurality** instead of **Probably One Actor**.

**Evidence Package**
A governed assembly of records for a stated scope, produced on demand, recording its own scope,
filters, redactions, missing records, and known gaps. **Never an alternative source of truth** and
never authoritative over the records it summarises. An HTBW architectural term, **not a claim of
legal effect**.

**Portability Export (DL-136)**
A comprehensive governed export of every applicable record/artifact class within an authorized scope
(Person, Home, Asset, Room/Merged Room, responsibility, record class, time range, or a combination),
assembled on demand from authoritative sources. **Distinct from an Evidence Package**, which is a
curated, bounded account for a stated question — a Portability Export is never a curated subset, and
an Evidence Package is never a substitute for one. **No permanent Portability Store is created.**
Model: [temporal-record.md](temporal-record.md)

**Transient Export Artifact (DL-136)**
The materialized, durable delivery copy of a Portability Export, created only by an explicit,
separately authorized action distinct from assembly. **Managed Content**, short-lived by household-
configured design, with a Governing Parent reusing the same anchor-ownership rule as an Evidence
Package. **Never a loophole that outlives a subsequent erasure request.**

**Erasure (DL-136)**
Removal of governed content within an authorized scope (Person, Asset, Room, governing parent, record/
artifact class, a specific record, or a combination), reconciled against retention floors and
Preservation Holds under **DL-133**'s existing conflict model. **Fully distributed** — no central
Erasure responsibility, store, or service; each responsibility deletes, redacts, minimizes, and
Tombstones its own records under its own already-accepted rules.

**Completeness Manifest (DL-136)**
The mandatory record accompanying a Portability Export resolving every applicable governed class to
exactly one of: included, included by reference, excluded by scope, withheld by policy, unavailable,
no longer retained, deleted/tombstoned, unsupported by native source, or no responsive records. **No
class is silently omitted, and completeness is never falsely claimed.**

**Tombstone**
The marker left when a governed record is deleted, purged, or truncated, so that *"a record existed
and was removed"* never becomes indistinguishable from *"nothing happened"*.

**Capability Dependency**
A stated precondition without which a capability cannot exist in this home — a native Home Assistant
capability, an integration, a provider, Connected Storage, consent, or configuration. Declared by the
responsibility that owns the capability. **Creates no Capability responsibility, registry, or
broker.**
Architecture: [../architecture/failure-and-degradation.md](../architecture/failure-and-degradation.md)

**Capability Unavailable**
The outcome when a declared dependency is missing. **A dependency failure — never a trust failure, an
identity failure, or a permission failure.** Identity and requirement are not evaluated, the missing
dependency is named, and the capability is never emulated, approximated, or silently reduced.
Architecture: [../architecture/failure-and-degradation.md](../architecture/failure-and-degradation.md)

**HTBW Defect State**
The authoritative, owning-responsibility-held record that a configuration or dependency condition is
wrong — a missing capability dependency, a broken governed reference, or a violated configuration
invariant. **Always held by the responsibility that detected it** (Room Configuration, Foundation,
Identity, Truth, or Operational Trust); never Repairs' own. A Repairs issue is a projection of this
state, never the reverse (**DL-65**).
Architecture: [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md)

**Repairs Issue**
The Home Assistant issue-registry entry an owning responsibility creates to surface an **HTBW Defect
State** to an administrator. **A projection, never a second authority**: the owning responsibility
creates and deletes it as its own Defect State changes; Home Assistant performs no independent defect
detection. Never an obligation store, a Communication, or an acknowledgement mechanism. Ignoring one
neither deletes nor resolves it, and never changes the underlying Defect State (**DL-65**).
Architecture: [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md)

**Artifact Declaration**
The five properties every artifact stored outside Home Assistant must state before it is introduced:
**Artifact Type, Owner, Storage Location, Retention Strategy, Deletion Strategy**. An artifact with
an undeclared lifecycle **must not be created**.
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Governed Namespace**
The single HTBW-owned branch of connected storage, separated by artifact-owning function or artifact
class. Requires collision-resistant references, traceability to a governing object, and no
cross-capability mixing. **Root and folder names, path depth, and file naming are implementation
mapping, not architecture.**
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Artifact Reference**
The governed record by which HTBW locates and controls an externally stored artifact — identifier,
class, owner, creating capability, governing parent, native anchor, storage class, relative locator,
lifecycle, retention, deletion trigger, consent and preservation effects, availability, and
reconciliation state. **The reference, never a typed path or a display name, is the authoritative
way to reach an artifact.** No universal payload schema is implied.
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Governing Parent Object**
The object whose existence justifies an artifact's existence — an Asset for its documents, a voice
profile for its voiceprint, a Person for that profile.
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Parent Removal Behavior**
The declared rule for what happens to an artifact when its governing parent is removed. **The
ordinary default is cleanup; continued existence requires an accepted reason.** Never silently
overrides a Preservation Hold or a retention floor, and **distinct from retention** — a time window
and a governing object answer different questions.
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Interaction Model**
The classification every artifact class declares alongside its lifecycle: **Managed Content**
(resident-facing, reached through the owning capability — an Asset document), **Internal Runtime
Artifact** (never browsed by residents — a voiceprint or enrollment sample), or **Queryable
Historical Record** (reached by asking a question, never by opening a file).
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**External History Retention**
The single configured period by which Connected Storage extends retention beyond the Home Assistant
window. **Both the retention window and the purge window** — anything older is removed
automatically, and no separate archive tier is introduced. A **ceiling**, never an authority: it
overrides no retention floor and no Preservation Hold. Disabled by default, in which case HTBW
follows Home Assistant retention.
Architecture: [../architecture/connected-storage.md](../architecture/connected-storage.md)

**Incident**
A **retrieval scope** over governed records — a bounded set of records relating to a single situation.
Whether an Incident or Case may become a persisted object is open decision **OD-41**, and is not
decided.

**Historical Explainability**
Cross-cutting architecture requiring that the home be able to reconstruct what it observed, believed,
knew, and decided, and why. It **assembles** governed records held by their canonical owners. It owns
no store and is **not** a responsibility.
Architecture: [../architecture/explainability.md](../architecture/explainability.md)

---

## Configuration and interaction

**Room Capability Model**
The commissioned, Room-scoped execution context consumed by Concierge, prepared by Guided Commissioning
from governed information owned by the applicable HTBW responsibilities: Room identity, interaction
surfaces, participating Entities, preferred/authoritative sources, Room capabilities, Assets, and
intelligence. A **projection, never an authority store**, and not a list of Devices. Combined at runtime
with the resolved Person/Guest context, current state and availability, and authorization to give the
capabilities available for an interaction (**DL-161**).
Model: [room-configuration.md](room-configuration.md)

**Household Doctrine**
The household's governing choices, **operationalized through the governed settings they control**. Each
Guided Commissioning question maps to one or more authoritative settings, each distinguishing **allowed,
denied, unset, and not applicable** where applicable; **unset is never no**, and "we don't know yet"
leaves a setting unset. No separate Doctrine store exists (**DL-160**).

**Entity name and aliases (native)**
For an ordinary single-Entity capability, the Home Assistant Entity name — the **first alias** when the
native *Default name* option is enabled — and the Entity's additional aliases are **authoritative**
household vocabulary (**DL-156**). Assist uses all aliases equally; Alexa uses only the first; Google uses
the first as the main name. Contextual terms remain HTBW **Vocabulary Terms**.

**Vocabulary Term**
A human word used in a Room, such as "Lights", "Lamps", "Shades", "Speakers", "TV", "Media Player",
"Piano". The configured term is **authoritative**, in whatever form the household chose, and is the
only value they maintain.

**Recognition Form**
A system-generated variation of an authoritative Vocabulary Term, used only for matching and
understanding. **It is not an independently maintained vocabulary entry**, resolves to exactly that
term's target set, and is always outranked by a configured term. A plural recognition form does not
imply a group.
Model: [contextual-vocabulary.md](contextual-vocabulary.md)

**Vocabulary Mapping**
The explicit, persisted, deterministic association between a Vocabulary Term in a Room and its
target set. Resolution must not require a runtime search of Room devices and must not guess from
entity names.
Model: [contextual-vocabulary.md](contextual-vocabulary.md)

**Home Assistant Native Name**
The name Home Assistant holds for a Device or Entity, including a registry name a resident set.
**Home Assistant is authoritative for it**, and HTBW reads it through the native object reference
rather than storing its own copy.

**Home Assistant Assist Alias**
An alternate term a resident configures in Home Assistant for an **entity, an Area, or a Floor**, used
by Assist alongside native names, and usable by other assistants where those are set up. **Home
Assistant is authoritative for it.** No native Device-level alias is documented.
See [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md).

**Vocabulary Seed**
A native name or Assist alias used to **initialise** a Vocabulary Term that has no household value
yet. A seed is a starting point attributed to Home Assistant. It is **not** a second authority, not
continuous synchronisation, and **never a write-back instruction**.
Model: [contextual-vocabulary.md](contextual-vocabulary.md)

**Customized Contextual Term**
A Vocabulary Term the household supplied or edited. It is **never automatically overwritten** when the
native name or alias later changes, and it is **never automatically written back** into Home
Assistant. Recorded as `household_defined` mapping source.

**Existence**
The asset, device, entity, sensor, person, pet, service, or relationship is known.

**Participation**
The item has been explicitly selected to contribute to a Room capability, experience, composite
fact, or interaction.

**Deliberate Exclusion (DL-103)**
Governed metadata explaining a **Deliberately Excluded** Participation value — never a fifth
Existence/Participation/Exposure/Authority state. Requires a structured reason: `privacy`
(participation would conflict with a household privacy choice), `designated_use` (the asset is
technically capable but intentionally designated for a different use or role — for example, the Beam
excluded from music while participating as TV audio), or `other` (does not fit a governed class;
requires a mandatory explanatory note). `household_choice` is rejected as tautological — the
Deliberately Excluded state already establishes household intent; `not_suitable` is rejected as
ambiguous between a capability fact and `designated_use`; `broken` is never a valid reason (Truth's own
fact, **DL-46**); `temporary` is temporality, not rationale. Scope is inherited from the Participation
record itself; temporality follows Consent's (**DL-56**) "in effect until changed" pattern; native
Home Assistant `hidden`/`disabled`/absent-Assist-exposure flags are never copied into this metadata and
never proof of household intent on their own.
Model: [room-configuration.md](room-configuration.md)

**Exposure**
The item or grouped capability is intentionally made available to residents through vocabulary, Room
Help, UI, conversation, or another interaction surface.

**Home Assistant Assist Exposure**
A **Home Assistant platform setting**, not an HTBW concept, controlling whether an assistant may
target or interact with an entity. It is configured per entity and per assistant, and exists so that
sensitive devices cannot be controlled inadvertently by voice — a **safety precondition**, not an
informational seed. **It is not HTBW Exposure**, which governs whether something may be perceptible to
a resident at all. For voice- and conversation-mediated interaction, HTBW Exposure may **narrow** this
platform boundary but must **never widen past it or bypass it**; a non-voice surface (a UI panel, a
dashboard) is independently governed and not bounded by it (**DL-66**).
See [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md).

**Authority**
A person or automated process is permitted to use, change, query, or act on the exposed capability.

**Capability**
Something that can be done or asked in a Room, expressed in household terms rather than platform
terms. **Not a first-class precedence scope** — declares the Action-Risk Class that governs it
(**DL-76**'s Capability Default tier); an applicability/condition dimension, never a scope (**DL-126**).

**Interaction Function Assignment** *(DL-90, accepted; extended by DL-88, accepted)*
Which specific experience-endpoint function a participating capability is assigned to fulfill in a
Room — for example `voice_input`, `spoken_response_output`, `interface`, `physical_remote`, `music`,
`video`, `announcement`, `conversation`. **Deliberately not Role** — a device is never assigned a Role;
**Role** below remains a person-authority class only. A device possessing a capability does not imply
an assigned Interaction Function Assignment.
Architecture: [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md)

**voice_input** *(DL-90, accepted)*
An Interaction Function Assignment representing the configured device or devices used to hear voice
interactions associated with a Room. Capturing an utterance does not by itself establish person
identity, authority, intent, presence truth, or final Room context — it is evidence of interaction
origin, consumed by Concierge alongside Foundation configuration and Truth facts.
Architecture: [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md)

**spoken_response_output** *(DL-90, accepted)*
An Interaction Function Assignment representing the Room's configured destination for Concierge's own
spoken responses (acknowledgements, answers). Distinct from `music`/media-capability experience
endpoints. May be the same device as `voice_input`, or a different one; consumed by, and does not
alter, Concierge's existing Response Delivery Space.
Architecture: [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md)

**interface** *(DL-88, accepted; Issue #196)*
An Interaction Function Assignment representing the Room's configured visual/manual interaction
surface (for example, a wall kiosk). Independently configurable from `voice_input`,
`spoken_response_output`, and `physical_remote`; a device does not acquire this assignment merely by
possessing display capability. Requires a Home Assistant-native device/entity reference
([foundation-room-interaction-roles-specification.md](../architecture/foundation-room-interaction-roles-specification.md)
§18.1); an endpoint with no native Home Assistant representation is not yet eligible for this
assignment, a recorded limitation rather than a fabricated identity.
Architecture: [../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md](../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md)

**physical_remote** *(DL-88, accepted; Issue #196)*
An Interaction Function Assignment representing the Room's configured physical remote-control
interaction surface. Independently configurable from `voice_input`, `spoken_response_output`, and
`interface`; like `voice_input`, it is an interaction-input surface only and is never itself a
response-delivery target. Requires a Home Assistant-native device/entity reference
([foundation-room-interaction-roles-specification.md](../architecture/foundation-room-interaction-roles-specification.md)
§18.1).
Architecture: [../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md](../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md)

**Group**
An explicitly configured set of targets addressed as one. Residents need not know its members.

**Room Help**
The answer to *"What can I do here?"*, generated from configured exposure — never from inventory.

---

## Behavior

**Preference**
A person-scoped or room-scoped statement of what is wanted. A preference is not a fact and not a
policy.
Model: [continuity.md](continuity.md)

**Person-Borne Requirement (DL-100)**
A statement of what a Person **needs** to reliably understand and use the Home — accessibility/
accommodation need and required-comprehension language — distinct from an ordinary **Preference**
(a statement of what is merely *wanted*). **Never overridable by Room decorative character, by an
ordinary preference, or by any other presentation setting.** Held by **Continuity** as a distinct
record class, not an ordinary preference and not a new responsibility; Identity supplies the
assertion (**DL-38**); Operational Trust gates application through the existing **Capability Access
Threshold** (**DL-36**, **DL-39**) — no new threshold model. Where it cannot currently be satisfied,
the capability gap is named plainly and never silently substituted or approximated (**DL-41**). Choice
among multiple reliably understood supported languages, and locale, remain ordinary Person-scoped
**Preferences**, not requirements.
Model: [continuity.md](continuity.md)

**Room Decorative Character (DL-100)**
A Room's persona (title/description) and configured TTS voice — the Room's durable, household-
authored presentation identity. Owned by **Foundation / Room Configuration**, as part of the Room's
interaction definition, distinct from and never changed merely by altering which device fulfils the
Room's `voice_input`/`spoken_response_output` equipment assignment. Serves as the **presentation
baseline**: always yields to a Person-Borne Requirement; yields to an applicable ordinary Person
preference on the same axis; applies unmodified, inheriting no resident preference or history, when
Identity is insufficient for Person-scoped presentation or for an Unknown Person/Guest. Grants no
disclosure authority, selects no Reasoning Provider, and never alters a Fact, threshold, authority
outcome, or conclusion.
Model: [../models/room-configuration.md](room-configuration.md)

**Policy**
A governed rule stating what is permitted, required, prohibited, or prioritized. Owned by Operational
Trust.
Model: [operational-trust.md](operational-trust.md)

**Scope and Precedence (DL-126)**
The ordered set of policy-authorship units across which Operational Trust's ceiling rule is evaluated:
**Home, Room (including Merged Room, behaving identically — DL-13), Person, Asset, Relationship,
Experience class, Action-Risk Class, External Decision Authority**. Floor is excluded (**DL-125**); Mode,
capability, and operation are applicability/condition dimensions that select which scope's policy
applies, never independent scopes; a Person-scoped statement is either a Policy (ceiling-relevant) or a
Preference (candidate-value-relevant only), never both at once.
Model: [operational-trust.md](operational-trust.md)

**Ceiling Rule**
*"The most restrictive applicable policy sets the ceiling."* A broader autonomy or permission setting
is a maximum; a more specific policy may be more restrictive but never silently more permissive than a
governing ceiling. **Most-restrictive combination across applicable scopes (DL-126)** is precise: any
applicable `prohibited` makes the final outcome `prohibited`; absent that, any applicable `undecidable`
makes the final outcome `undecidable`; absent both, every applicable `permitted_with_confirmation` and
`permitted_with_escalation` requirement combines cumulatively, each independently discharged; only if
every applicable scope yields `permitted` does the final outcome become `permitted`.
Model: [operational-trust.md](operational-trust.md)

**Policy Precedence Order (DL-126)**
The four-operation decomposition resolving how a policy, preference, explicit request, and competing
Communication are evaluated: **(A)** Candidate Value/Preference Resolution (Continuity); **(B)**
Authority/Policy Ceiling Evaluation (Operational Trust, the Ceiling Rule above); **(C)** Current
Explicit Request (an input to A — outranks a stored preference as evidence of present intent, never a
ceiling bypass); **(D)** Competing-Communication Ordering (Concierge, applying only to Communications
whose authority outcome already cleared B). Same-scope conflict resolution distinguishes policy-version
evolution (temporal, never precedence) from an independent-policy conflict (combined under the Ceiling
Rule) from two competing preferences (resolved by specificity/current-intent, never granting
permission).
Model: [../architecture/behavioral-governance.md](../architecture/behavioral-governance.md),
[operational-trust.md](operational-trust.md)

**Competing-Communication Ordering (DL-126)**
The deterministic algorithm ordering simultaneously eligible Communications: an eligibility gate
(authority outcome not `prohibited`/`undecidable`, and Urgency currently permits the interruption);
Urgency (**DL-77**) as primary discriminator; Significance (**DL-75**) as secondary discriminator where
Urgency ties; a household-configured Equal-priority policy as final tie-break where both tie — no
HTBW-wide default order is invented. Category (**DL-78**) plays no role in ordering. Defer and Redirect
remain Concierge's expression of Operational Trust's underlying constraint, never relocated into
Operational Trust.
Model: [../models/communication.md](../models/communication.md)

**Identity Confidence Band**
One of **exactly four** ordered levels — **Low < Moderate < High < Very High** — carried by a `known`
Identity Assertion to express **the strength of identity support for its assertion purpose**. Produced
by the Identity Fusion Function (**DL-38**), enumerated by **DL-39**. A band carries **no access,
presentation, personalization, disclosure, confirmation, or authentication meaning**. `ambiguous`,
`unknown`, `unavailable`, and `not required` carry **no band**, and `None` is not a band.
Model: [person-and-identity.md](person-and-identity.md)

**Required Identity Band**
The Operational Trust configuration value stating what a protected capability or protected operation
requires of identity. It takes one of **five** values — **`None`, Low, Moderate, High, Very High** —
and is owned by Operational Trust wherever it is surfaced in configuration.
Model: [operational-trust.md](operational-trust.md)

**No Identity Required**
The Required Identity Band value **`None`**, meaning *this operation does not require a known-Person
identity*. **It is a Trust requirement, never an Identity output**, and it is not the bottom of the
band scale. An operation permitted under `None` is explained as *identity was not required* — never as
a band exceeding `None`. It is **not** an absence of governance: every other applicable policy still
applies.
Model: [operational-trust.md](operational-trust.md)

**Address by Name Threshold**
The general HTBW Operational Trust setting governing whether the home may speak a Person's name, and
the minimum **current** Identity band required to do so. Owned by Operational Trust because speaking a
name is a disclosure; applied by Concierge. Below the threshold, or when disabled, the home speaks
**neutrally** — which never denies the requested action.
Model: [operational-trust.md](operational-trust.md)

**Assertion Validity**
Whether an Identity Assertion remains a correct historical record of what evidence supported, for its
stated purpose, at the moment it was produced. **Permanent** — never revoked, decayed, or invalidated
by elapsed time alone. Retention of the persisted record is a separate matter (**DL-47**), and neither
is a fixed duration by confidence band or Assertion Purpose (**DL-64**).
Model: [person-and-identity.md](person-and-identity.md)

**Current-Interaction Applicability**
Whether an Identity Assertion is evidence-appropriate for **this** interaction, participant, and
assertion purpose. **Distinct from Assertion Validity:** an assertion may remain valid as a historical
record while being inapplicable to a new interaction. Answered by re-running the Identity Fusion
Function against current eligible evidence — never by consulting a stored expiry timestamp — so a
prior assertion is never revived because Room occupancy continued (**DL-64**).
Model: [person-and-identity.md](person-and-identity.md)

**Required Confirmation Strength**
The Operational Trust configuration value stating **what a confirmation must be worth** for a
protected operation, on the ordered class set **`None` < Verbal < Authenticated < Strong**. The
classes are distinguished by **independence from the evidence and channel that produced the
assertion**, not by friction. **A strength class is not a mechanism**: it is satisfied only by a
mechanism the deployment has verified as meeting it, and where none is available the outcome is
`Unavailable` — **never a silent downgrade**.
Model: [operational-trust.md](operational-trust.md)

**Action-Risk Class (DL-76)**
The six constitutional, consequence-based Operational Trust classifications: **Convenience**,
**Disclosure**, **Financial**, **Safety**, **Security**, **Governance**. Answers *"what happens if
this is wrong?"* — never *"what kind of action is occurring?"* (Operation Type, below). Each class
carries an HTBW-default **Required Identity Band**, **Required Confirmation Strength**, **Address by
Name** setting, and **Identity Presentation Threshold** — governed defaults, never fixed values, and
always subject to household and object-specific override.
Model: [operational-trust.md](operational-trust.md)

**Operation Type (DL-36, restated DL-76)**
Read, Write, Delete, or Govern. A separate concern from **Action-Risk Class**: the two axes are
independent and are never collapsed into a matrix. Write+Convenience, Write+Security, and
Delete+Governance may all exist simultaneously for different protected operations. **Not a first-class
precedence scope** — an applicability/condition dimension selecting which threshold within a Risk
Class applies (**DL-126**).
Model: [operational-trust.md](operational-trust.md)

**Interruption Classification — see Urgency (DL-77)**
What a Communication is entitled to interrupt — a **formally separate, independent axis from Action-
Risk Class** (**DL-76**). A Medication Reminder may carry low Action Risk and high Interruption; an
Unlock Door Request may carry high Action Risk and low Interruption. Neither axis is derived from the
other. The canonical term and ladder are **Urgency**, above (**DL-77**).
Model: [operational-trust.md](operational-trust.md)

**Default Configuration Model (DL-76)**
Every Action-Risk Class default is **HTBW Default Configuration, never HTBW Fixed Configuration**.
Three-tier ownership: **Capability Default** (the capability or protected operation declares its
Action-Risk Class) → **HTBW Default** (Operational Trust's default Required Identity Band and
Confirmation Strength for that class) → **Household Override** (governed configuration). **Object-
specific overrides** are explicitly supported and restate **DL-36** — two objects sharing one
capability (a Safe Lock and a Closet Lock, both using the lock capability) may carry different
requirements, because the requirement belongs to what is being protected, never to the capability
alone.
Model: [operational-trust.md](operational-trust.md)

**Operation-Scoped Confirmation**
A confirmation is **consumed by the protected operation for which it was requested**. It has no
occupancy grace period, establishes no authenticated session, does not carry into the next operation
by default, and **never changes the Identity band** (**DL-37**). A bounded multi-step task must state
its bound explicitly.
Model: [operational-trust.md](operational-trust.md)

**Identity Presentation Threshold**
The confidence at which the home may speak as though a candidate identity is likely — addressing a
Person by name, greeting them, or offering a person-scoped suggestion. Owned by **Operational Trust**
because speaking a name is a disclosure; applied by Concierge. **It grants no access, implies no
confirmation, and is never met by an Unknown Person.**
Model: [operational-trust.md](operational-trust.md)

**Capability Access Threshold**
The minimum identity confidence, or confirmation state, required before a capability, protected
resource, or protected operation may be exercised. It belongs to **what is being protected** — never
to the person, the evidence source, or Identity. **There is no universal threshold.**
Model: [operational-trust.md](operational-trust.md)

**Protected Resource**
Something an Operational Trust requirement attaches to — a person-scoped calendar or mailbox, an
asset record, household history. A person-scoped external resource is referenced through its **Person
anchor** (**DL-31**), and **ownership is never inferred from a connection's name**.

**Protected Operation**
A specific operation against a protected resource. Read, write, delete, and governance operations
**are never collapsed into one threshold**, and operation-specific requirements never force duplicate
resource definitions.

**Confirmation Opportunity**
A governed confirmation offered **instead of refusal** when identity confidence falls below what a
capability requires. Offering it is policy, not obligation, and declining it leaves the original
refusal standing.

**Confirmation Requirement**
A confirmation an operation demands **regardless of confidence**, because the act is consequential.
High probabilistic confidence never satisfies it.

**Confirmed Interaction**
The state produced by a successful governed confirmation, **bounded by its scope**. It is a scoped
interaction state, **not the top of the confidence scale**, not authentication, and not a session. It
**never rewrites the Identity Assertion it was raised against**, and is never rendered as a
percentage or as certainty.

**Confirmation Scope**
The bounds of a successful confirmation: purpose, capability and operation, interaction, channel,
Room, Person, and time — **and never audience**. Confirming identity or access confirms nothing about
disclosure (**DL-34**).

**Obligation**
A care responsibility owned by Stewardship, carrying **two orthogonal fields** (**DL-48**): a
**condition state** — `met`, `due`, `unmet`, `overdue`, `waived`, `unknown` — describing what is true
of the world relative to the care expectation, where **`met` means satisfied to date rather than
completed**; and a **lifecycle state** — `raised`, `active`, `deferred`, `closed`, `reopened` —
describing what has happened to the record itself. **An obligation
is not an action**, and its existence implies neither permission to act nor a Communication. It arises
from a **household declaration**, never from a framework judgement about what the household ought to
value. It is closed by a **Care Evidence Record**, never by a dismissed reminder, a ticked projection,
a requested action, or an executor reporting success.
Model: [stewardship.md](stewardship.md)

**Care Evidence Record**
What closes an obligation (**DL-48**). Carries exactly one evidence kind: `observed` — Truth
established that the condition resolved; `attested` — a person with accountability recorded that care
occurred where Truth cannot observe it; `performed` — an executor reported completion **and** Truth or
an attestation confirms it; or `waived` — a household decision closing the obligation **without
asserting that care occurred**. Declares its own Retention Classification (**DL-47**).
Model: [stewardship.md](stewardship.md)

**Fulfilment Step (DL-116)**
A governed, optional sub-record of an obligation's progression toward completion, modelled on the
**Custody Period** (**DL-49**) precedent — never a new top-level "Occurrence" object, and never a full,
independent Obligation. A recurring obligation remains **one continuously-identified record** cycling
through its existing Lifecycle States (**DL-48**'s "reopened retains identity," restated); a Fulfilment
Step scopes to the obligation's **current cycle**. The simple, single-activity case needs none. Where a
household's fulfilment definition decomposes a cycle into more than one activity, each Fulfilment Step
declares its own accepted completion-evidence kind(s) (reusing **DL-48**'s four kinds unchanged) and may
always be completed by a governed human `attested` fallback — **never configurable as absolutely
non-overridable** — authorized and confirmation-gated by the existing **DL-57**/**DL-76** model
unchanged. Predecessor timing is calendar-day-only, relative to the next step, with cumulative offsets
and planned dates derived and materialized at cycle start, never recomputed from a later-edited
definition. Recurrence anchors to the **Effective Time** of actual, successful completion — never the
prior target, never the Recorded Time, and never advanced by a waived or incomplete cycle.
Model: [stewardship.md](stewardship.md)

**Completion Mode**
Explanatory vocabulary describing which of two already-accepted obligation configurations applies —
never a new stored state (**DL-71**). **One Completion Satisfies All**: one obligation names multiple
current caretakers, any of whom may produce the Care Evidence Record that closes it once for everyone.
**Each Recipient Must Complete**: multiple independent obligations exist, one per accountable Person,
each closed by its own Care Evidence Record. Both are ordinary applications of **DL-48**/**DL-57**.
Model: [stewardship.md](stewardship.md)

**Custody Period**
A **time-bounded accountability record** answering *who is accountable for this, for how long, and
under what agreement* (**DL-49**). Foundation defines the object type; **Stewardship owns the record,
its lifecycle, and its history**. **Custody is not ownership, not caretaking, and not location.** It
opens on a recorded Check-Out and closes only on a recorded Check-In — **physical return is evidence
toward closure, never closure**. **HTBW adopts no fixed custody-status enumeration**; the governed
lifecycle is `opened`, `updated`, `closed`, `corrected`, `adversely_resolved`. *In transit* and *in
storage* are Custody Periods with a carrier or storage provider as custodian; *overdue*, *lost*, and
*stolen* are not custody states, and **nothing is ever in the custody of "lost"**. **A custody record
declares accountability and expected location context; it never establishes current physical
location**, which requires a Truth Location Fact.
Model: [stewardship.md](stewardship.md)

**Significance**
A **Stewardship judgement about a household declaration** — why something matters, and how strongly —
represented as a **Significance Declaration** (**DL-75**). It is **not** a Truth fact and **not** an
Operational Trust policy. **Price, appraisal, sensor count, Identity participation, residency, and
registration confer no significance**, and **HTBW defines no ranking of people, animals, possessions,
spaces, or households**.
Model: [stewardship.md](stewardship.md)

**Significance Declaration (DL-75)**
The structured, machine-readable representation of Significance: **Derivation Source**, **Base
Significance**, **Provenance**, and **Effective Version** — four independently addressable fields,
never collapsed into one combined text value, a numeric score, or a probability. A household-facing
explanation may use natural language; the canonical model retains the structured fields underneath it.

**Derivation Source (DL-75)**
Answers *why does this obligation matter?* — Safety, Health, Security, Preservation, Value, Routine
Maintenance, Cost of Deferral, or Household Declaration. Mandatory for an accepted, declared
Significance. Independent of **Base Significance**: the same Derivation Source may later coexist with
a different Base Significance if the household's declaration changes.

**Base Significance (DL-75)**
Answers *how much does this matter, under its accepted declaration?* — exactly four canonical ordered
levels: **Routine < Important < Significant < Critical**. Importance language only — **never**
confidence, probability, truth, identity, accuracy, evidence quality, risk, urgency, issue severity, or
confirmation strength. Structurally typed and owned by Stewardship; never represented as an unqualified
`level`, `confidence`, `priority`, or `severity` field. **Comparable across every Stewardship subject in
a household** (Person, Pet, Asset, Device, Room, Home, Care Definition, Obligation) as one ordinal
meaning — but equal Base Significance never means equal action, equal risk, an erased Derivation
Source, or a silently resolved conflict between obligations. Structurally distinct from **DL-39**
Identity Confidence, **DL-58** Truth Confidence, **DL-73** Behaviour Source Confidence, **DL-74**
Unknown Actor hypothesis vocabulary, Operational Trust risk classification, and **OD-22**'s escalation
ladder — no conversion is ever made between Base Significance and any of these.

**Research-Based Recommendation (DL-75)**
A non-authoritative **Suggestion**-stage proposal (the existing **P26**/**DL-21** learning promotion
ladder) informed by external knowledge — manufacturer guidance, veterinary or conservation guidance,
professional standards, or cited LLM-assisted research — proposing a Derivation Source and/or Base
Significance. Preserves source citations, research date, scope, subject applicability, limitations,
and research provenance. **LLM output alone is not household authority** and never becomes policy
automatically.

**Observed-Household Recommendation (DL-75)**
A non-authoritative **Suggestion**-stage proposal based on governed observations of household behaviour
(the same **P26**/**DL-21** ladder), proposing a Derivation Source and/or Base Significance change.
Preserves supporting observations, observation period or scope, provenance, limits, and consent/privacy
constraints. **Observed behaviour alone is not household intent** and never becomes policy
automatically.

**Role**
A named position a person holds in the Home or in a Room, used by Operational Trust to derive
authority. Examples: resident, owner, child, guest, caretaker, service provider. **A bare Role is
unscoped to any subject** — distinct from a Relationship-based Audience Specification, below
(**DL-71**).

**Caretaker**
A person accountable for a specific Stewardship obligation or asset. **Accountability is not access**:
what a Caretaker or any other person may view, receive, declare, update, or close requires an explicit
**Delegated Access Grant** (**DL-57**), never inferred from the relationship or a Role alone. **The
`caretaker-of` relationship is many-to-many**: one Person may be caretaker-of multiple subjects, and
one subject may have multiple current caretakers (**DL-71**). Stewardship owns the current assignment
records; the Person view and the subject view are both projections over the same records, never
independently editable copies.

**Delegated Access Grant**
A Foundation-typed, Stewardship-operated record of explicit, scoped authority one Person holds over
another Person's, Asset's, or Pet's Stewardship content — subject, grantee, the specific operations
granted (view / receive / declare / update / schedule / complete / manage), scope, grant basis
(self or proxy), and effective/revocation time. Never conveys identity evidence, never implies access
beyond its stated scope, and is revocable at any time by the subject or an authorized proxy (**DL-57**).

**Owner**
The person or household entity with primary accountability for an asset.

**Experience**
A coherent household-facing activity that can be started, transferred, resumed, suppressed, or
ended — for example a music session, a video session, a briefing, or a Good Night routine.
Model: [experience-and-session.md](experience-and-session.md)

**Session**
A specific running instance of an Experience, with an owner, participants, an origin Room, a current
Room, and a lifecycle.

**Pending Follow-Me Intent (DL-128)**
The lifecycle state of an explicit "follow me" request for a currently active, eligible Experience,
carried on the Session's own Resume-eligibility field. Lifecycle-bound, never time-bound: **Current**
(an eligible active experience exists) → **Pending** (the explicit request established intent) →
**Settled** (successfully continued somewhere) | **Cancelled** (explicitly withdrawn) | **Superseded**
(a newer Follow-Me request for a different active experience replaced it) | **Blocked** (a governed
condition currently prevents settlement; remains Pending). There is no "Expired" state — elapsed time
alone is never a reason to drop a Pending intent. Exactly one Pending Follow-Me intent exists per
Person at a time.
Model: [experience-and-session.md](experience-and-session.md), [continuity.md](continuity.md)

**Last Stable Observed Value (DL-124)**
A remembered-value class: a native Home-Assistant-held operational value (lamp/lighting level, media
volume, room temperature, or a similar channel) captured only once it has remained unchanged for a
household-configured dwell interval and, where Person-scoped, is independently attributed to a Known
Person under **DL-73**/**DL-112**. Room-scoped capture requires no Person attribution. **Dwell alone
never establishes resident authorship or preference.** Home Assistant owns the stored value (a Helper
or equivalent native object); Continuity governs only the capture-eligibility rule, scope, restoration
decision, and explainability — never a second copy of the value (**DL-46**).
Model: [continuity.md](continuity.md)

**Configured Default (DL-124)**
A remembered-value class: a resident-authored declared value for a capability, distinct from any
observed/remembered value and from a shipped platform default. May exist at Person or Room scope;
governed as an ordinary Continuity preference once declared.
Model: [continuity.md](continuity.md)

**Reproduction (DL-124)**
The only restoration mode DL-124 authorizes: applying a governed remembered value unchanged, subject
to the full precondition set (current Truth, Room mode, Identity band, Operational Trust outcome,
audience, safety, target/capability availability).

**Derivation (DL-124)**
A currently appropriate value computed from a remembered value plus current Truth, distinct from
Reproduction. **Not authorised by DL-124 for any value class**; a future capability separately
accepted to derive a value must record, explain, and Decision-Trace-label the result as a derivation,
never narrate it as the remembered value, and never silently substitute it for a failed reproduction.

**Activity**
What is currently happening, expressed as a Truth fact — for example "a conversation is active".

> ⚠️ **Name collision.** *Activity* is also the name of the Home Assistant integration that records
> state changes and events, formerly called the Logbook. **The HTBW record of a meaningful occurrence
> in the household is a Domain Event**, owned by the responsibility that observed it. There is no
> HTBW Activity model, no Activity responsibility, and no Activity store.
> See [temporal-record.md](temporal-record.md).

**Behaviour Source**
What initiated an observed change — direct resident interaction (voice or dashboard/app), a native
Home Assistant automation, a native script, a scene activation, manual physical interaction with a
device, an external non-autonomous integration, or **unknown**. Recorded as attribution on a Domain
Event. **Never inferred from timing alone.** Carries a **Source Confidence** tier (**DL-73**):
**Known Source** (direct evidence — a same-context sibling execution event, or a `context_user_id`
match), **Probable Source** (evidence-supported inference — no competing source evidence, consistent
with a per-integration-verified device pattern), or **Unknown Source** (insufficient evidence — a
valid, sufficient, final answer, never a guess). **An HTBW-governed decision, an HTBW learned or
adaptive policy, an external autonomous policy engine, and a reasoning-provider recommendation are
not Behaviour Sources** — they are **Decision Authorities** (**DL-73**).

**Alternative-explanation handling (DL-73)**: HTBW never presents competing candidate sources as
parallel explainability outputs. It returns the single best-supportable attribution, or **Unknown
Source** where no candidate reaches the Known or Probable threshold. A recurring Unknown Source is
itself governance evidence — a signal of missing telemetry, missing integration support, or an
uncovered category — never a defect to conceal.

**Decision Authority**
*Why was the decision made* — which responsibility, configured policy, or reasoning process
determined an outcome. Representative examples: **Asset Intelligence** (a significance evaluation),
**Stewardship** (an obligation determination), **Continuity** (a restored preference), **Concierge**
(a household-decision evaluation), the **resident** (a direct request), an **Occupancy Automation**
(its own configured rule), an **HTBW-governed decision**, an **HTBW learned or adaptive policy**, an
**external autonomous policy engine**, or a **reasoning-provider recommendation**. Formally distinct
from **Behaviour Source** (*what initiated this*) and from **Execution** (*what Home Assistant or
another authorized environment actually did*) (**DL-73**). The explainability preference order is
Decision Authority, else Source, else the originating integration, else **unknown** — applied only
where the Decision Trace's own evidence supports the richer explanation; **unknown** remains fully
valid and sufficient. **HTBW Attribution applies in both directions**: to activities HTBW merely
observes within Home Assistant, and to activities HTBW itself decides and executes through Home
Assistant — in the latter case the resulting Domain Event's Decision Authority attribution references
the Decision Trace that produced it, without merging the two record kinds.

**Canonical Explainability Chain (DL-73)**
**Actor → Source → Decision Authority → Execution → Outcome → Explanation.** A sequencing
clarification layered over already-accepted architecture, never a replacement: Actor is Identity's
existing assertion-purpose model; Source is the Behaviour Source enumeration carrying its Source
Confidence tier; the triggering occurrence is the existing **Trigger**/**Domain Event** concept,
folded into Source rather than a separate stage; Execution, Outcome, and Explanation are the existing,
already-owned concepts this chain names in sequence.

**Person Attribution (DL-73)**
The person-dimension of Behaviour Attribution, carrying exactly three states: **Known Person** (a
`known` Identity Assertion exists), **Unknown Person** (a person may have been involved but Identity
cannot determine who — the existing **Unknown Person** state above, unchanged), or **No Person** (no
person participated in the decision at all — the attributed Decision Authority or Source is itself
non-person, for example Asset Intelligence, Stewardship, Continuity, a schedule, or an automation).
**No Person is not a fourth Identity state**; it is the attribution-layer statement that Identity was
never invoked for this occurrence. **Guest remains a trust-and-permissions construct, never an
attribution state**; an Unknown Person may receive Guest-equivalent permissions through Operational
Trust without creating any Identity Assertion binding the two (**DL-33**, **DL-71**).

**Learned Suggestion**
An observed Pattern offered for approval. It is not a preference and not a policy until a person with
authority accepts it (**P26**). **Formulated and presented by Concierge as an ordinary Communication
(resolved OD-28, DL-123)**; a Pattern itself is never a persisted record or a store.

**Adaptive Policy**
An approved learned behaviour the home may act on within an authorised ceiling. It is governed,
revocable, versioned, and explainable. **Lifecycle resolved as OD-28/DL-123**: acceptance writes two
separate Change Records (Continuity's preference, Operational Trust's permission); correction is a
further Change Record on the same preference; **pause** suspends only the permission's active state,
resumably, leaving the preference untouched; **revocation** terminates the permission and stops future
autonomous authority immediately, without rewriting the Decision Traces that explain past actions
taken while it was active.

**"Forgotten" (superseded as a learned-policy lifecycle term, DL-123)**
Not adopted as a canonical state. As used in the prior OD-28 issue text it collapsed at least three
genuinely distinct governed operations, replaced by already-existing vocabulary: **Revocation**
(Operational Trust stops future autonomous authority; the Decision Traces that explain past actions
survive unchanged); **Preference deletion** (a resident-directed removal of the Continuity preference
record, governed like any other deletion under **DL-47**'s structural floors and **DL-56**'s "remains
effective until explicitly withdrawn" discipline); and **source-evidence expiration** (the underlying
Domain Events/Experience History expiring under their own retention, **DL-122**/**DL-47**, entirely
independent of whether the preference or permission still exists). Using "forgotten" for any one of
these, or indiscriminately for more than one, is prohibited.

**Delegated Adaptive Behaviour**
**Resolved as DL-118 (Issue #131, formal acceptance review PASS).** Behaviour decided and executed by
an external policy engine within a declared **Delegation Boundary** — a new scope within Operational
Trust's existing autonomy-ceiling model (`operational-trust.md`), never a new policy type. HTBW
observes it and discloses, honestly and in plain language, that it does not hold the external engine's
reasoning. **Declaration is explicit only, never detected or inferred.** A mediated (**Type 1**)
request through an HTBW-governed capability is evaluated identically to any other request, with no
caller-origin exception; an unmediated (**Type 2**) direct action is observed only after the fact and
is constitutionally capped at the **Convenience** and **Disclosure** Risk Classes — HTBW cannot
pre-enforce Confirmation Strength for an action it never mediates, and never claims otherwise.

**Mode**
A governed Room or Home state that changes what is permitted or appropriate — for example Nighttime
mode, Privacy mode, Quiet hours. **Not a first-class precedence scope** — an applicability/condition
dimension that selects which Room/Home policy applies (**DL-126**).

**Trigger**
The event that begins a decision evaluation: an utterance, a state change, a schedule, an obligation
becoming due, a room transition, or a UI action.

**Decision**
The evaluated conclusion about what should happen now. Owned by Concierge.

**Action**
The execution requested as a result of a Decision.

**Intentional Non-Action**
A Decision to do nothing, for a stated reason. It is a first-class outcome and must be as explainable
as an Action.

**Decision Trace**
The governed reasoning process/content of a decision evaluation, sufficient to answer why something
happened and why something did not. **Distinguished from Explainability Record (DL-137) by persistence
ownership, not by renaming**: Decision Trace names the process/content; Explainability Record names the
persisted, durable record of its result. There is one durable Explainability repository, never a
duplicate store.
Model: [decision-trace.md](decision-trace.md)

**Explainability Record (DL-137)**
The persisted, durable governed record of a Decision Trace's result. Carries one of exactly two
canonical **Explainability Origins**: `outcome_generated` (HTBW performed a governed evaluation and
produced an outcome) or `on_demand_decision_trace` (a Person asked an Explainability question requiring
research/reconstruction). **Every on-demand invocation produces a new Explainability Record — never
deduplicated, never backdated** — even where the historical scope and resulting explanation are
identical to an earlier request. Both origins share one retention policy; origin is provenance, never a
retention classification.
Model: [decision-trace.md](decision-trace.md)

**Explainability Projection (DL-140)**
**Accepted 2026-11-05 (Issue #80, formal acceptance review PASS).** Resolves **OD-30** in full. The
non-persisted, audience-governed rendering assembled from an **Explainability Record** for the current
requester, audience, endpoint, and context, assembled fresh at read time and delivered through
**Assist** — the canonical household-facing Explainability interaction path. One Explainability Record
may produce many projections; no projection is itself persisted as a second authority, and no
projection assembled for one requester/audience/endpoint is reused for another without fresh
evaluation. Companion App, dashboard/kiosk, and voice are **Assist endpoints** through which this
projection is requested and delivered — never independent Explainability capabilities or independent
authorization paths. No administrator bypass, no passive dashboard exposure, no raw Decision Trace
browsing.
ADR: [../architecture/adr-explainability-presentation-and-assist-interaction-path.md](../architecture/adr-explainability-presentation-and-assist-interaction-path.md)

**Compound Intent**
A single utterance requesting more than one distinct outcome (*"lock the doors, turn off the
downstairs lights, and play jazz in my bedroom"*). Concierge decomposes it into independently governed
item references — never a new responsibility or a single pass/fail outcome (**DL-80**).
Contract: [../contracts/concierge-contract.md](../contracts/concierge-contract.md)

**Compound Parameter**
A single requested outcome naming more than one object (*"add milk, eggs, bananas, Diet Coke, and dog
treats to the shopping list"*). Governed identically to a Compound Intent's decomposed items
(**DL-80**).
Contract: [../contracts/concierge-contract.md](../contracts/concierge-contract.md)

**Generated Behavior**
A persistent, standing rule governing future Home behavior (a native automation, script, scene, or
HTBW-equivalent rule) authored from natural language. Distinct from a one-time desired outcome and from
an unpersisted scene proposal. Becomes persistent only by completing the
**Behavior Authoring Lifecycle** (**DL-83**).
ADR: [../architecture/adr-generated-behavior-authoring-governance.md](../architecture/adr-generated-behavior-authoring-governance.md)

**Behavior Authoring Lifecycle**
The governance sequence for a **Generated Behavior**: Generate → Validate → Explain →
Authorize → Persist → Observe → Review → Revise or Retire. No stage may be skipped or silently
collapsed; a proposal is never silently promoted to persistent (**DL-83**).
ADR: [../architecture/adr-generated-behavior-authoring-governance.md](../architecture/adr-generated-behavior-authoring-governance.md)

---

## Communication

**Communication**
A household interaction that must be conveyed — what must be conveyed, to whom, and about what. It
exists independently of the mechanism used to convey it, and is **never** defined as a notification,
push message, announcement, or indicator. Governed by **P31**.
Model: [communication.md](communication.md)

**Communication Content (DL-138)**
The substance actually conveyed, or intended to be conveyed, to the recipient — the Communication's
Minimal rendering projection. **Referenced source material (an Asset document, email, Truth Fact, or
similar) is never automatically Communication Content**; it retains its own owning responsibility and
is never duplicated. A separately, independently household-configured retention class from
Communication Metadata — **HTBW imposes no independent numeric architectural floor or ceiling**.

**Communication Metadata (DL-138)**
The minimum governed information describing a Communication event and its lifecycle — identity,
timestamps, provenance, audience, Category, Urgency, lifecycle state, delivery/acknowledgement
history — **without retaining Content**. Must never contain enough substantive information to
reconstruct expired Content. A separately, independently household-configured retention class from
Communication Content.

**System-Initiated Communication**
A Communication HTBW originates without a current explicit request — a medication reminder, new
private Mail, a Calendar reminder, a Stewardship warning (**DL-72**). Under audience uncertainty, the
accepted default prefers authorized private delivery. Distinct from a **Person-Requested Response**.

**Person-Requested Response**
A response to a Person's current explicit request — *"What is on my Calendar?"*, *"Read my Mail"*
(**DL-72**). The request is evidence of willingness to receive an authorized response through the
current interaction context — **never unrestricted consent**, and never authorization for another
Person's information.

**Audience-Uncertainty Routing Preference**
A Continuity-owned Person Setup preference, distinct from the ordinary delivery preference, answering
where a Communication should route when audience composition cannot be safely established for that
Person (**DL-72**). Supplies a desired degradation path only; Operational Trust determines whether it
is currently permitted and safe.

**Delivery**
The act of conveying a Communication through a surface. Distinct from the Communication itself.

**Delivery Attempt**
One bounded act of delivery to one surface, with its own outcome. A Communication may have many.

**Delivery Surface**
A governed capability abstraction of a place through which delivery may occur, declaring its
**capability dimensions**, its **Potential Perceptibility**, and whether it can attest presentation.
Never a device list, and **never declares itself private** (**DL-53**).

**Potential Perceptibility**
Which people could potentially perceive a delivery through a proposed Delivery Surface, given its
declared capability and current Truth evidence. Distinct from **Audience Composition** (Operational
Trust's disclosure-time evaluation) and from **Potential Listener** (a specific Person or Unknown
Person within a composition). Never sufficient on its own to declare a surface private (**DL-53**).

**Presentation Attestation Capability**
A Delivery Surface's declared capacity to attest that content was presented. Defaults to
**Unsupported**. Where unsupported, or where attestation evidence is absent, `Presented` is recorded
as **unknown**, never inferred as *not presented* (**DL-53**, **OD-55**).

**Presentation Outcome**
The technical determination of whether a Delivery Attempt's artifact was rendered, displayed, shown,
spoken, played, or otherwise made available through the selected surface. Exactly one of **Presented**,
**Failed**, **Unknown**, or **Attestation Unavailable** (**DL-54**). A technical claim only — it never
asserts perception, acknowledgement, correctness, or that the household's request was satisfied.

**Acknowledgement**
An **explicit, Communication-specific responsive act** by an **identified person** — closing,
dismissing, confirming, denying, or answering — never an incidental, bulk, or non-responsive
clearing action. A bare interaction event (for example a notification-cleared event with no
further context) is **acknowledgement-adjacent evidence**, not itself a sufficient Acknowledgement,
unless it is independently established as a genuine responsive act directed at that Communication.
Distinct from **Presentation Outcome**: a surface attesting that content was technically
presented is never acknowledgement, and acknowledgement never rewrites a historical Presentation
Outcome (**DL-54**, **DL-96**).

**Recipient Attribution Capability**
A Delivery Surface's declared capacity to supply evidence about who received, perceived,
acknowledged, or interacted with a delivery. A capability declaration only — it is never itself an
assurance level, a confirmation, or an Identity Assertion; evidence it supplies is consumed through
the existing **Required Confirmation Strength** (**DL-40**) and Identity confidence machinery
(**DL-38**, **DL-39**), never through a second scale (**DL-53**).

**Intended Audience**
The specification of who a Communication or Stewardship obligation is *for* — one of five accepted
forms: **Named Person**, **Role / Authority Class**, **Relationship-based**, **Anyone Present With
Authority**, or **Household** (**DL-71**). Distinct from **Audience Composition** (who may perceive
it) and from **Delivery Target** (which surface was selected). Never a device or surface list.
Model: [communication.md](communication.md)

**Relationship-based Audience Specification**
An Intended Audience form scoped to a specific Subject — a Person, Pet, or Asset — resolved through a
governed relationship record (for example `caretaker-of`), never through presence or identity
evidence (**DL-71**). Distinct from a bare **Role**, which is unscoped to any subject.
Model: [communication.md](communication.md)

**Audience Composition**
Who may be able to **perceive** content through a proposed Delivery Surface. A governed input to
disclosure, evaluated by Operational Trust. Distinct from **Intended Audience**, which is who the
Communication is *for*. It consumes accepted identity assertions and presence Facts, **identifies
nobody, and is never a second identity fusion**. It must retain its uncertainty.
Model: [communication.md](communication.md)

**Potential Listener**
A Person or Unknown Person who may perceive a proposed delivery. **Not** the requestor, **not**
necessarily an Authorized Recipient, and never established by an occupancy count.

**Authorized Recipient**
A subject Operational Trust permits to receive specific content on a specific surface. Being the
requestor does not make everyone present an Authorized Recipient (**P32**).

**Delivery Target**
The surface, device, application, Room, or endpoint selected for a Delivery Attempt. **A surface is
not private merely because it is a phone.**

**Announcement**
A Delivery made **audibly to a shared surface**. It is a delivery outcome, never an object, and is
the primary target of **P32**.

**Indication**
A content-free Delivery asserting only that something is outstanding. It discloses nothing, and is
the required degradation where content may not be delivered. **Also the accepted degradation path
where a granted Urgency cannot be exercised without violating audience, privacy, consent, or
disclosure governance** (**DL-77**).

**Category (DL-78)**
Communication **metadata** identifying its immediate household purpose or content domain — never
Urgency, severity, priority, interruption entitlement, delivery form, surface, outcome, deferral,
retry, escalation, precedence, retention policy, disclosure policy, re-presentation policy, an
architectural responsibility, a handling state, an importance label, a platform ladder, or a
household-created label. Selected by the **originating responsibility** at creation, drawn from a
single **closed, canonical, seven-value enumeration** Foundation owns: **Stewardship**, **Security**,
**Care**, **Environment**, **Experience**, **System**, **Safety**. Exactly **one** Category per
Communication — never multiple, primary-and-secondary, tagged, weighted, or compound. Stable for the
Communication's life except a controlled, **originator-only** correction. Orthogonal to Urgency; the
two axes must never be merged.

**Immediate Household Purpose (DL-78)**
The classification test for Category: what the Communication is immediately about, from the
household's perspective — never device type alone, the responsibility involved, every possible
downstream consequence, current Urgency, severity, delivery method, audience, or platform
terminology. A smoke-detector battery replacement is **Stewardship** even as its Urgency rises; smoke
detected is **Safety**.

**Category Correction (DL-78)**
A controlled, **originator-only** revision of a Communication's Category, permitted only where the
immediate subject was materially misidentified or the underlying subject materially changed — never
for an ordinary risk or Urgency increase. The prior Category remains historical fact; the new Category
is versioned; the reason is explainable through the Decision Trace; completed delivery history is
never rewritten.

**Household Inbox**
**Resolved as DL-141 (accepted 2026-11-05, Issue #116, formal acceptance review PASS).** A
**projection** over outstanding Communications only (never obligations, which remain **DL-117**'s own
`todo`/Calendar projection), assembled fresh on every request and filtered by the viewer's authority at
read time — no cache, no store, no owning responsibility. Accessed through **Assist** (**DL-140**),
scoped per requester rather than per Room or per household. Viewing does not automatically constitute
acknowledgement but may constitute a Presentation event (**DL-95**/**DL-96**); a filtered item receives
a content-free Indication, a Room-Delivery Authorization Challenge, or is omitted entirely where its
existence is protected (**DL-94**). **The Inbox is not itself a Delivery Surface** (**DL-53**) — the
invoking Assist endpoint supplies presentation/surface context.
ADR: [../architecture/adr-household-inbox-projection-semantics.md](../architecture/adr-household-inbox-projection-semantics.md)

**Urgency (DL-77)**
The **maximum interruption entitlement** Operational Trust grants to a Communication. Answers *"what
may this interrupt now?"* — never Category, severity, a delivery surface or command, precedence,
retry, escalation, audience, permission to disclose, an originator assertion, or a requirement that
Concierge use the maximum permitted interruption. The originator may **propose**; Operational Trust
**determines and grants**. Risk-informed but formally independent of **DL-76** Action-Risk
Classification — no required mapping between the two.

**The canonical Urgency ladder (DL-77)**
Exactly four levels, fixed and **cumulative** — each a maximum permitted interruption, never a
mandatory delivery behaviour:

| Level | Entitlement adds |
|---|---|
| **No Interruption** | Retained; presented when context permits; may not interrupt a current activity, active Mode, protected time, or a sleeping person |
| **Interrupt Current Activity** | May interrupt a current activity or active Mode when other governance permits; may not override protected time or wake/disturb merely by this level |
| **Override Protected Time** | May override quiet hours or another governed protected-time condition when other governance permits; may not wake/disturb merely by this level |
| **Wake or Disturb** | May wake or deliberately disturb the intended audience when all other governance permits |

**Originator Proposal (DL-77)**
The optional Urgency level an originating responsibility proposes. Advisory only — never the granted
entitlement merely because proposed, never prescriptive of surface or timing, never able to bypass
Operational Trust. Its absence is itself recorded.

**Canonical HTBW Recommendation (DL-77)**
The current baseline Urgency recommendation Operational Trust provides for a governed scenario or
configuration scope. Remains permanently, separately identifiable from any Household Override or
Learned Household Recommendation.

**Learned Household Recommendation (DL-77)**
A Suggestion-stage proposal (the existing **P26**/**DL-21** learning promotion ladder, **resolved as
OD-28/DL-123**) whose subject is an Urgency default, derived from repeated accepted Household Overrides.
Never silently applied; requires explicit acceptance by an authorized identity; rejection never alters
current configuration. Reuses the same mechanism **DL-75** established for Significance — no new
learning or recommendation responsibility is created.

**Configured Value (DL-77)**
The Urgency value currently accepted for an applicable configuration scope — a household default, an
asset class, an individual asset, or another scope **DL-76**'s override model already supports.

**Household Override State (DL-77)**
Whether a Configured Value differs from the applicable Canonical HTBW Recommendation, with provenance.
Extends **DL-76**'s three-tier override model (Capability Default → HTBW Default → Household
Override); a governed **Reset** removes the override and any unaccepted Learned Household
Recommendation, restoring the Canonical HTBW Recommendation, without rewriting history.

**Granted Runtime Entitlement (DL-77)**
The Urgency level Operational Trust actually grants to a specific Communication, after evaluating
configured policy and current facts. Reevaluated — a new Operational Trust determination, never
automatically retry or escalation — when material inputs change; a decrease immediately governs
pending delivery and never rewrites completed, historical delivery.

**Delivery retry**
Repeating delivery to the **same, already-resolved** audience under an unchanged Intended Audience
Specification — same or different surface, same or changed intrusiveness. A Concierge concern,
household-configured (**DL-98**, resolving **OD-54**); it is never called escalation. **No HTBW-wide
default retry count or interval exists.** Formally distinct from **DL-54**'s single-failure graceful
cross-surface fallback (never "one free retry") and from **Re-presentation** (**DL-99**), which is
triggered by a Person's room transition, never a delivery outcome.

**Re-presentation**
A **new Delivery Attempt** on a newly appropriate surface, triggered by a Person's Room transition
(Truth-owned Fact) while an outstanding Communication remains in a non-terminal lifecycle state — never
a travelling Communication, never a duplication (**DL-99**, resolving **OD-48**). Continuity holds the
preference, strictly **opt-in** and Person-scoped, optionally refined by Category (**DL-78**) and/or
Urgency (**DL-77**); Operational Trust (**P32**) evaluates permission on the new surface; Concierge
decides whether, where, and how to attempt it. **No HTBW-wide default repetition count or cooldown
exists**; where enabled, the household configures the permitted repetition behaviour during Integration
setup, and absence of that configuration is never license to re-present on every qualifying Room
transition indefinitely. `Acknowledged`, `Resolved by origin`, `Expired`, `Superseded`, and
`Undeliverable` each stop further re-presentation. A sibling within the informal Follow-Me preference
family, its own object — **not coupled** to Follow-Me's media-transfer eligibility rules. Formally
distinct from **Delivery retry** (**DL-98**); non-compounding is structural (Concierge's existing
"exactly one governed outcome" rule).
Model: [communication.md](communication.md), [continuity.md](continuity.md)

**Escalation**
A governed change of **who is accountable**, expressed as a **new recorded Intended Audience
Specification** (reusing the existing five accepted forms — never a sixth, separate rung vocabulary).
Re-resolving an **unchanged** dynamic specification to its current eligible Person is not escalation.
No trigger is self-authorizing; Stewardship's own accepted escalation intent, followed by Operational
Trust's authorization, is required before Concierge executes. Stewardship owns the ladder
(**DL-97**, resolving **OD-22**); Operational Trust owns the authority; Concierge executes. **There is
one escalation ladder.**

**Advisory**
A **Stewardship judgement** about what could be improved, distinct from an Alert, which indicates
that something is wrong. See [../patterns/advisory-patterns.md](../patterns/advisory-patterns.md).
Advisory is **not** a Communication category; a Communication conveying an advisory carries the
**Stewardship** category.

**Informational — not a Category (DL-78)**
Explicitly rejected as a Communication Category. "Informational" names significance, priority,
severity, delivery expectation, interruption intent, or presentation style — never a content domain.
Every Category can carry information, so adopting it would recreate the superseded Info/Attention/
Urgent conflation.

**The seven canonical Communication Categories (DL-78)**

| Category | Immediate household purpose |
|---|---|
| **Stewardship** | Condition, care, maintenance, obligation, lifecycle, preservation, readiness of assets, systems, or spaces |
| **Security** | Access, intrusion, unauthorised presence, credential compromise, protective controls |
| **Care** | Personal well-being, health-adjacent matters, medication, wellness, animal well-being |
| **Environment** | Weather, temperature, humidity, air or water quality as observed condition |
| **Experience** | Comfort, convenience, hospitality, preference, routine, arrival/departure |
| **System** | Technical health, availability, configuration, integration, platform behaviour |
| **Safety** | Conditions, events, warnings, or guidance whose immediate purpose is reducing risk of injury or harm |

Full inclusion/exclusion boundaries and worked examples: [communication.md](communication.md). None
of these names an HTBW responsibility, a platform classification (Home Assistant `EntityCategory`,
Repairs `IssueSeverity`, a notification channel or priority), or a household-created label.

**Non-Life-Safety Acknowledgement (DL-79)**
A **one-time, authenticated-Administrator acceptance** required before Safety capabilities are
enabled for a Home, stating that HTBW is not a life-safety system and guarantees no detection,
observation, classification, monitoring, delivery, interruption, acknowledgement, response,
mitigation, protection, or outcome. Reuses **DL-56**'s consent-record shape for a Home-level
governance-boundary acceptance. An installer's technical setup is never household acceptance.
Reviewable, exportable, and required to be re-accepted only for a material governance-boundary
change. **The onboarding/commissioning surface that captures it is OD-85's own residual, not decided
here.**
Model: [operational-trust.md](operational-trust.md)

**Certified-Device Deference (DL-79)**
A certified life-safety or protective device remains authoritative for its own domain. HTBW may
communicate that the device reported a condition; it must never reinterpret, restate as stronger,
expand, certify, or replace that claim, and must never suppress, delay, or defer the native alarm.
Model: [communication.md](communication.md)

**Investigation Needed (DL-79)**
A governed conclusion/handling outcome — **never a Category, an Urgency level, an alarm state, a
native platform state, a guarantee, or a new responsibility** — applied where available evidence
shows something deserves household attention but is insufficient to support a stronger conclusion and
human observation is required. Never automatically authorises audible delivery, repeated delivery,
protected-time override, waking a resident, a broader audience, or a disclosure bypass.
Model: [communication.md](communication.md)

**Material Uncertainty (DL-79)**
Evidence quality that materially affects interpretation, significance, or action, which must be
disclosed in resident-understandable language (*reported*, *likely*, *possible*, *uncertain*, *unable
to determine*, *current state unavailable*, *evidence is conflicting*) — never only in Decision Trace
metadata reachable solely through a later Explainability request. Maps to the existing **DL-58**/
**DL-38** confidence models; no Safety-specific ladder is created.
Model: [communication.md](communication.md)

**Superseded terms**

| Old term | Canonical mapping |
|---|---|
| Notification | **Communication**, where the household interaction is meant; **Delivery** or **Delivery Attempt**, where the act of conveying is meant. *Notification* is retained only when faithfully naming Home Assistant platform vocabulary (`notify`, `persistent_notification`, `mobile_app_notification_action`, `mobile_app_notification_cleared`, and similar native identifiers) and must not be used as an HTBW domain term (**DL-101**) |
| Message | **Communication**. *Message* is retained only when faithfully naming externally-owned provider content or fields where the provider is the system of record, and must not be used as an HTBW domain term (**DL-101**) |
| Push, Toast, Banner, Ring, Indicator | Not domain terms. They are Home Assistant or device presentation concerns. See [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md). **Bare "Indicator" is unrelated to the current, accepted "Provider-Derived Environmental Indicator"** (**DL-62**), which names a different, fully current concept and is never abbreviated to the bare word. |
| Completed (as a Communication state) | Ambiguous. Use **Resolved by origin** where the underlying condition cleared, or **Acknowledged** where an identified person acknowledged it. |
| Follow-Me Communication | Not a kind of Communication. A Communication has no location. Use a **new Delivery Attempt** on a newly appropriate surface. |

**Notification and Message are formally superseded as HTBW domain terms (DL-101, resolving OD-58)** —
a scope/interpretation ratification of the supersession DL-28 already states, not a new rule.
Source-faithful quotation (explaining supersession, citing Historical evidence, or reproducing
external documentation) is not semantic reuse and remains permitted. Historical documents are
unaffected (`document-lifecycle.md`). No implementation, API, service, or storage identifier rename
is required (**DL-19**).

---

## Autonomy

**Explicit**
The home acts only after direct human instruction.

**Assisted**
The home may suggest or ask for confirmation.

**Autonomous**
The home may act without asking when all required facts, permissions, confidence thresholds, and
policies are satisfied.

**Reasoning Provider**
An external or local model consulted to improve wording, summarisation, or presentation. **A
reasoning provider owns nothing**: not facts, not authority, not the reasoning of record. Its output
never silently becomes a Fact, and its recommendation never silently becomes an authorised action.
Strategy is **accepted DL-93** (**OD-67**, closed; Issue #132, formal acceptance review PASS).

**General Reasoning**
**Accepted 2026-10-27 (Issue #132, formal acceptance review PASS).** The
(**DL-93**) capability served by a configured **Reasoning Provider**: general knowledge questions,
conversational wording, summarisation, natural-language interpretation, and reasoning over explicitly
authorized supplied context. **Configured at Integration and Person scope only — there is no Room
scope for General Reasoning authorization or provider assignment.** Every evaluation resolves to exactly
one effective Person (the resolved household Person, otherwise the household's designated Guest
fallback Person Extension — **DL-71** — otherwise the **DL-33** unidentified-person policy); that
Person's own **Allow General Questions** authorization is evaluated before provider resolution, with
**no Room involvement and no Person-versus-Room precedence**. **Separate from Home Intelligence** —
neither implies the other's availability, and Home Intelligence is never a General Reasoning fallback.
**Separate from Home Steward** — a second, independent Person-scoped capability gate (Allow Home
Steward); denial of one never affects the other. ADR:
[../architecture/adr-reasoning-provider-strategy.md](../architecture/adr-reasoning-provider-strategy.md)

---

## Trust

**Operational Trust**
The responsibility that answers *what is allowed?*
Contract: [../contracts/operational-trust-contract.md](../contracts/operational-trust-contract.md)

**Human Trust**
The **outcome** of understandable, consistent, respectful, and reliable behavior. Human Trust is not
a layer and is never implemented directly.

**Stewardship**
The responsibility that answers *what matters, and what must be cared for?*

**Continuity**
The responsibility that answers *what should be remembered, restored, resumed, or transferred?*

**Concierge**
The responsibility that answers *what should happen now?*

**Identity**
The responsibility that answers *who do we believe this is?*

**Truth**
The responsibility that answers *what is actually true now?*

**Foundation**
**Layer 0** of the BehavesWell Core architectural stack — the platform substrate on which the six
BehavesWell Framework stages are applied. **Foundation is not a Framework stage** (**DL-153**). It
answers *what platform model and native capabilities provide the substrate on which BehavesWell Core
applies the Framework?*, and guarantees to the six stages *what exists, and how we describe it*. In the
current edition, Home Assistant supplies the native substrate, and Foundation's governed models (Room
Configuration, Contextual Vocabulary, the asset, temporal, and communication models) are BehavesWell
Core's Layer 0 extensions of it. Every previously accepted Foundation ownership is unchanged.
Contract: [../contracts/foundation-contract.md](../contracts/foundation-contract.md)

**Home Production (HA-Prod)**
The governed trust/residency boundary within which a household's live production processing and
storage is treated as "inside the Home." Membership is an explicit, Operational-Trust-owned
admission record citing a Foundation-typed stable resource reference — never inferred from network
location, VLAN, subnet, IP address, physical co-location, process or host placement, or Home
Assistant discovery/configuration alone (**DL-119**).
Model: [operational-trust.md](operational-trust.md), [home-assistant-boundary.md](../architecture/home-assistant-boundary.md#home-production-ha-prod-trust-boundary-dl-119).

**HA-Prod member**
A specific, narrowly-scoped resource (a service, App instance, execution host, or storage
connection/namespace — never a whole physical machine by default) currently named by a valid HA-Prod
admission record (**DL-119**).

**Governed external dependency**
A provider or service an HA-Prod capability is configured to use whose own compute or storage occurs
outside the Home Production trust boundary — "configured by Prod" never means "inside Prod"
(**DL-119**).

**HA-Dev (Home Development)**
A household-controlled, non-production environment explicitly outside the Home Production trust
boundary, regardless of physical co-location, private addressing, or running Home Assistant itself
(**DL-119**).

**Speaker-biometric Identity processing**
Enrollment audio used to produce speaker evidence, voiceprint/speaker-embedding generation, the
retained voiceprint, runtime comparison audio and embedding, and the matching/comparison operation
itself — mandated **Home Production (HA-Prod)-local only**, with no disclosure-based override and no
cloud fallback (**DL-120**). Distinct from the resulting speaker-evidence assertion, which carries no
biometric payload and is not subject to this ceiling, and from speech-to-text, text-to-speech, and
Reasoning, each a separate flow with its own, lighter residency policy.
Model: [person-and-identity.md](person-and-identity.md), [identity-contract.md](../contracts/identity-contract.md#what-a-voice-evidence-provider-may-and-may-not-return).

---

## BehavesWell Framework, Core, Edition, and context

Defined by **DL-153**
([../architecture/adr-behaveswell-framework-foundation-core-edition-and-context-identity.md](../architecture/adr-behaveswell-framework-foundation-core-edition-and-context-identity.md)).

**BehavesWell**
The overarching brand for the platform-neutral Framework and the products that implement or extend it.
It names no responsibility, layer, or object.

**BehavesWell Framework**
The platform-neutral behavioral architecture of **six stages**, in Framework stage order: **Truth,
Identity, Operational Trust, Stewardship, Continuity, Concierge**. *"The BehavesWell Framework consists
of six stages … BehavesWell Core applies those six stages over a Layer 0 Foundation supplied by the
implementation platform. Foundation is part of the complete BehavesWell Core architectural stack, but it
is not a seventh stage of the BehavesWell Framework."* Variants *BWF*, *Behaves Well Framework*, and
*Behaves Well Framework™* refer to it. Human Trust is its outcome, not a stage.

**Framework stage**
One of the six BehavesWell Framework stages. Each stage is also an architectural **responsibility** with
an owner, contract, and models; *stage* names its place in the Framework, *responsibility* its ownership
boundary. The **Framework stage order** is how the Framework is taught, assessed, and presented. It is
distinct from the dependency view and the runtime sequence and is never reordered to match them.

**Layer 0**
The bottom layer of the BehavesWell Core architectural stack: **Foundation**, supplied by the
implementation platform and natively extended by BehavesWell Core. Not a Framework stage.

**BehavesWell Core architectural stack**
The **seven layers** of a complete BehavesWell Core implementation, bottom to top: **0 Foundation,
1 Truth, 2 Identity, 3 Operational Trust, 4 Stewardship, 5 Continuity, 6 Concierge** — Layer 0 plus the
six Framework stages. This is what **DL-01** historically called "seven responsibilities."

**BehavesWell Core**
The **product**: the governed software implementation of the BehavesWell Framework over an eligible
Layer 0 Foundation. One product identity across editions; not the Framework, not a stage or layer, not
tied permanently to one environment type, and not the owner of every BehavesWell-related product.
Formerly presented publicly as **HTBW Core**. Formal branded notation: **BehavesWell © Core** (never in
an identifier or a Home Assistant-native searchable name).

**Edition**
The designation of the Layer 0 Foundation platform on which BehavesWell Core runs. Editions share the
BehavesWell Core product identity; edition-specific behavior is governed separately per edition. Only one
edition exists. Other platforms (for example Josh.ai, Control4, Homey) are illustrative only — no other
edition is authorized, available, or committed.

**BehavesWell Core, Home Assistant Edition**
The current and only edition: BehavesWell Core over a Home Assistant Layer 0 Foundation. It extends Home
Assistant and does not replace it; Home Assistant remains authoritative for its native concepts,
registries, interaction patterns, and platform mechanics. Public language spells out "Home Assistant";
"HA Edition" is never the primary public name. Its Home Assistant integration domain remains `htbw`.

**Homes That Behave Well**
The **residential context ecosystem**: the residential problem, research, education, evidence,
storytelling, and lived-outcome work (the Reference Home, scenarios, articles, YouTube, Substack,
workbooks, research journals, residential guidance). It discovers, teaches, tests, and socializes
residential questions and outcomes. **It is not the name of BehavesWell Core** and is not a software
integration. Its architectural-house mark is its own context identity. *Homes That Behave Well LLC* is the
legal entity.

**HTBW**
Abbreviation of **Homes That Behave Well**. In architecture documents written before **DL-153** it is also
shorthand for the governed architecture and its implementation. Read it as BehavesWell Core (Home
Assistant Edition) applying the Framework where it names software behavior, and as Homes That Behave
Well where it names the residential context. Not a product name. Stable technical identifiers (`htbw`,
`HTBW/`) keep it permanently.

**HTBW Core** (historical)
The pre-**DL-153** name used both for the seven-responsibility architecture (**DL-01**) and for the Home
Assistant integration's display name. Retained in historical text, never rewritten. Current readings:
the architecture is the **BehavesWell Core architectural stack**; the product is **BehavesWell Core,
Home Assistant Edition**.

**Product, responsibility, and context**
Three distinct kinds of thing that must never be conflated. A **product** is something installed or
released (BehavesWell Core; BehavesWell Voice Evidence; BehavesWell Extended Intelligence; Asset Intelligence).
A **responsibility** is an ownership boundary — Layer 0 Foundation or one of the six Framework stages. A
**context** is an environment class in which the Framework is researched and applied (Homes That Behave
Well). A product may sunset while a responsibility is unchanged (**DL-51**), and a product name is never
a responsibility name (*BehavesWell Extended Intelligence* is not *Stewardship*; *BehavesWell Voice
Evidence* is not *Identity*).

**BehavesWell Steward**
A delegated BehavesWell configuration classification (**DL-169**, amending **DL-109**). An
Administrator grants it to an authenticated Home Assistant User, and may revoke it. The grant is
auditable and limited to approved BehavesWell-owned operations. It is **eligibility only**: every
request is still evaluated by Operational Trust and enforced in the backend, and it never covers an
operation Home Assistant restricts to administrators. Recognition, a DL-71 Role, Resident status, a
voiceprint, or a Person–User link never grants it. **Always written in full**: it is not
*Stewardship* (the Framework stage, DL-57), and it is not *Home Steward* (the former name of
BehavesWell Extended Intelligence, DL-131). The grant system is not yet implemented.

**BehavesWell Voice Evidence**
An **independent, environment-neutral, bounded product** (**DL-154**). It creates and manages one
**Voiceprint** per Person from handed-off enrollment recordings, manages retained recordings where
configured, encodes runtime utterances, and compares each against **every** eligible Voiceprint,
returning the complete set of ordinal **Voiceprint Match Levels**. It may supply governed
voice-comparison evidence to BehavesWell Core **Identity** through an explicit contract; its current
and only consumer is BehavesWell Core, Home Assistant Edition. **It never resolves a Person**, fuses or
disambiguates evidence, evaluates context, or decides Trust. Its Home Assistant packaging is the
**BehavesWell Voice Evidence App**. Its stable technical identifiers keep the former name
(`htbw_voice_evidence`, `htbw-voice-evidence`, `HTBW_VE_*`, and the `htbw-voice-evidence/person-id/v1`
key-derivation domain), so no Voiceprint or recording becomes unreachable. Formal branded notation:
**BehavesWell © Voice Evidence**.
Contract: [../contracts/identity-contract.md](../contracts/identity-contract.md#voice-evidence-app-boundary--four-contracts-phase-1-161).
ADR: [../architecture/adr-behaveswell-voice-evidence-product-identity.md](../architecture/adr-behaveswell-voice-evidence-product-identity.md)

**HTBW Voice Evidence** (historical)
The former public name of **BehavesWell Voice Evidence** (to 2026-11-10). It is retained in historical
text and in technical identifiers. It is not a separate product, and it is not the earlier standalone
**Voice Identity** product.

---

## Products versus responsibilities

Several names in this repository refer to **repositories and released products**, not to HTBW Core
responsibilities. The distinction matters, because the same word appears in both senses.

| Name | As a product/repository | As an HTBW Core boundary |
|---|---|---|
| **Voice Identity** | A real, separately released Home Assistant integration. It remains a valid repository, deployment unit, and governance subject for cross-repo work. | **Superseded.** There is no "Voice Identity" layer in HTBW Core. The responsibility is **Identity**, and voice is one evidence source among many. |
| **Asset Intelligence** | A real, separately released Home Assistant integration; a **predecessor product**, not an earlier version of the same product. | **Not a layer, and not a runtime evidence source or dependency, mandatory or optional (DL-121).** Foundation owns the descriptive asset model; Stewardship owns obligations. Asset Intelligence is solely an **optional predecessor-product migration source**, adopted once under **DL-52**/**DL-110**. |
| **Concierge** | A real, separately released Home Assistant integration. | Also a genuine HTBW Core responsibility — *what should happen now?* |
| **BehavesWell Core** (formerly *HTBW Core*) | The product; current edition **BehavesWell Core, Home Assistant Edition** (integration domain `htbw`). | **Not a layer.** It implements the seven-layer stack (**DL-153**). |
| **BehavesWell Voice Evidence** (formerly *HTBW Voice Evidence*) | An independent, separately installed product; its Home Assistant packaging is the **BehavesWell Voice Evidence App** (slug `htbw_voice_evidence`, unchanged). A voice-evidence provider (**DL-154**). | **Not Identity, not a layer, not a Core Edition.** It returns governed Voiceprint Match Levels; Identity alone resolves who a person is. |
| **BehavesWell Extended Intelligence** (formerly *Home Steward*) | An independent, separately installed product (**DL-131**, renamed by **DL-153**). | **Not a layer, not Stewardship**, and never a source of operational authority. |

"HTBW Core" in this table's heading and rows is historical wording (**DL-153**): read it as the BehavesWell
Core architectural stack.

Where an operational, cross-repo, or release-governance document names Voice Identity or Asset
Intelligence as an ownership domain, it is referring to the **repository**, not to an HTBW Core layer.
That usage is legitimate and is not a contradiction.

See [../architecture/framework.md](../architecture/framework.md) and
[../architecture/greenfield-mandate.md](../architecture/greenfield-mandate.md).

---

## Document status

**Superseded**
A document or section that is retained as architectural evidence but is no longer authority. It must
name its canonical replacement. See
[../governance/document-lifecycle.md](../governance/document-lifecycle.md).

---

## Related documents

- [../architecture/north-star.md](../architecture/north-star.md)
- [../architecture/framework.md](../architecture/framework.md)
- [../architecture/principles.md](../architecture/principles.md)
- [../governance/document-register.md](../governance/document-register.md)
