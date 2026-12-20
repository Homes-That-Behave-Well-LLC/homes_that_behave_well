# BehavesWell Master Architecture (Deliverable 1)

> **Document status: Operational — PROPOSED architecture blueprint, not Owner-approved.**
> Creates no architecture authority. Accepted ADRs, contracts, models and the
> [decision ledger](../governance/decision-ledger.md) prevail
> ([authority order](../governance/authority-order.md)). Where this document says **ACCEPTED**, it
> restates a ledger decision and changes nothing; where it says **PROPOSED** or **UNRESOLVED**, nothing
> is approved. Index: [README.md](README.md). Version 0.2.0-proposed, 2026-12-15 (release reconciliation
> on baseline `1833813`; first version on `4b82dfb`). Revised 2026-12-20 (DL-195): the IF-11 and
> coding AI appliance statuses in sections 3 and 18 now state that DEC-10 is approved; no other change.

**Status markers used throughout:** **IMPLEMENTED** (code exists at `4b82dfb`) · **OWNER ACCEPTED**
(recorded Owner acceptance) · **APPROVED BUT NOT BUILT** (accepted decision, no code) · **PROPOSED**
(this blueprint or an open review; not approved) · **UNRESOLVED** (no decision exists).

---

## 1. Purpose and evidence baseline

The blueprint answers what BehavesWell is, where each responsibility belongs, what exists, what is
verified and accepted, and what remains, for Releases 1.0, 2.0 and 3.0. It connects the governed
artifacts; it does not replace them. Registers under [registers/](registers/) hold the
machine-readable detail; this document explains it.

| Evidence | Value |
|---|---|
| `homes_that_behave_well` | `main` at `4b82dfb` = `origin/main`; clean working tree; 249 Markdown files classified by banner; ledger DL-01 – DL-179 and OD-01 – OD-100 (OD-97 – OD-100 open) |
| Code | 24 Core modules (7,395 lines), 21 frontend modules, 17 App modules; 25 Core test files, 12 frontend test files, 10 App test files |
| Issues | 228 issues, 23 open (snapshot [issues-snapshot.json](registers/issues-snapshot.json)); 6 milestones (Concierge V2 locks), none with open issues |
| `asset_intelligence` | `C:` working copy `9309771` = `origin/main` (v1.0.13); `r:` copy `07ddb86` is stale (GAP-19) |
| `voice_identity`, `concierge` | `e78c3d5`, `5700be2`; predecessor products to sunset (DL-51); inventoried at repository level only (GAP-27) |
| `home_steward` (Extended Intelligence) | `0bec5b8`; 705 files; integration contract **proposed** only |
| Home Assistant | HA-DEV 2026.12.2; boundary verification in [home-assistant-boundary.md](../architecture/home-assistant-boundary.md) |

---

## 2. Terminology reconciliation (directive terms versus governed terms)

The directive uses several names that the ledger has rejected or superseded. The blueprint keeps the
governed names (directive §43: "Do not introduce new names for existing governed concepts") and shows
the directive's label beside them. **Owner confirmation: DEC-21.** The evidence for each term (what it
represents and why the governed term stands) is in
[owner-decision-package.md](owner-decision-package.md) sections 2 and 3.

| Directive term | Governed term | Authority |
|---|---|---|
| Room Health | Room Environment Facts, Environmental Coverage, Configuration Completeness, Room Environmental Status, Environmental Stewardship Summary | DL-61; glossary *Rejected terms* |
| People Health | Person Environmental Requirements and their per-requirement Stewardship evaluations | DL-61 |
| Asset Health | Asset environmental risk evaluation (**At Risk**); no asset-health scale | DL-61, DL-158; OD-98 open |
| Messaging, message | Communication, Delivery Attempt, Delivery Surface | DL-28, DL-101 |
| Interaction surface registry | Delivery Surface declarations on native entities; no BehavesWell surface registry | DL-53, DL-140 |
| Release 1.0 / 2.0 / 3.0 | Release commitments exist across governed documentation (Owner release direction 2026-12-15; DL-50, DL-80, DL-81, DL-83 V1 exclusions; Gold gate; release-status lifecycle); a consolidated roadmap is PROPOSED in [release-reconciliation.md](release-reconciliation.md). Day-1 / Post-launch / North Star are Season 1 maturity tiers, not releases | GAP-01, GAP-31; DEC-01 |
| Places, People | Native Areas and Persons as BehavesWell subjects | #226, DL-31 |

---

## 3. Architectural responsibility model

One authority per fact; no competing registries; no unowned responsibility. Full fields per
component in [components.json](registers/components.json); views VIEW-A, VIEW-B, VIEW-C and VIEW-D in
[diagrams.md](diagrams.md).

| Component | Authority | Owned data | Security boundary | Removal | Status |
|---|---|---|---|---|---|
| CMP-HA Home Assistant | Native registries, config entries, auth, Recorder, Repairs, Assist, Backup | DAT-01, DAT-05, DAT-10 | HA auth; admin flag; Supervisor network | Never removed by BehavesWell | IMPLEMENTED |
| CMP-CORE BehavesWell Core | Extensions and governed records of the six stages over Layer 0 | DAT-02 – DAT-04, DAT-06 – DAT-09, DAT-11 | Authenticated active non-system users; admin writes | Section 13 | IMPLEMENTED (partial) |
| CMP-VE Voice Evidence App | Voiceprints, comparison lifecycle | DAT-12 | Supervisor internal network; per-install secret; HA-Prod local | Owns its data | IMPLEMENTED |
| CMP-AI Asset Intelligence | Its own store, devices, entities | DAT-14 | Its services | Unchanged by Core | IMPLEMENTED (predecessor) |
| CMP-EI Extended Intelligence | Inference, knowledge store, ingestion, appliance lifecycle | DAT-13 | Private network; governed source authorization | Independent | Interface APPROVED BUT NOT BUILT (DEC-10, DL-195) |
| CMP-XST External Storage | Governed namespace on HA-managed network storage (HA is the provider) | none itself | HA mount; `is_allowed_path` | Never deletes household storage silently | IMPLEMENTED |
| CMP-SURF surfaces | Native entities of their own integrations | none | Audience composition | Untouched | IMPLEMENTED (native) |
| CMP-HKP, CMP-RP, CMP-HI | Roles and boundaries without authority of their own | none | DL-119 | Independent | APPROVED BUT NOT BUILT / UNRESOLVED |
| CMP-CODEAI coding AI appliance | Owner-stated only | none | Unrecorded | Unrecorded | UNRESOLVED (GAP-05) |

Core's internal components follow the Framework: Foundation extensions (CMP-FND), Truth (CMP-TRU),
Identity (CMP-IDN), Operational Trust (CMP-OPT), Stewardship (CMP-STW), Continuity (CMP-CNT), Concierge
(CMP-CON), with cross-cutting Explainability (CMP-EXP), External Storage (CMP-XST), Configuration
Recovery (CMP-REC), the application (CMP-APP) and native projection (CMP-PRJ). Dependency direction is
[dependency-view.md](../architecture/dependency-view.md): Foundation feeds everything and consumes
nothing; everything flows toward Concierge; no cycles.

---

## 4. Native object and extension ownership

**ACCEPTED (DL-31, DL-149):** Home Assistant owns Areas, Floors, Labels, People, Users, Devices,
Entities and native integration configuration. Core references them by stable native IDs (`area_id`,
`person_id`, `user_id`, `device_id`, `entity_id`) and stores only its extensions. Objects created
through BehavesWell (Add Place, Add Person) are created by native commands and remain native.

| Native object | Core extension | Where the extension lives today | Exception |
|---|---|---|---|
| Area | Room Configuration (assignments, vocabulary, function names) | Room config subentry, `unique_id = area_id` | None. Native Area **settings** (name, icon, picture, `temperature_entity_id`, `humidity_entity_id`) are edited through native `config/area_registry/update` by the Create/Update Area modal (DL-173); this edits the native object through its own API, not a Core copy |
| Merged Place | Merged Room configuration | Merged Room subentry `merged~…` | A Merged Place has **no native object** (DL-68: no native representation); it is a Core-owned contextual overlay over native Areas |
| Person | Person Setup, consent, associations, preferences (planned) | Not built | None |
| Device / Entity | Commissioned relationships, vocabulary groups, Delivery Surface declarations (planned) | Room subentries | None |
| Label | Managed Asset label (DL-150) | Not built | Core **creates and owns** the managed label it projects; it never adopts a resident label by name |
| Asset Device | HTBW-owned Device per Asset (DL-158 Model B) | Not built | Core-owned native Device; removed with the entry |

Removing Core removes its owned configuration and Core-owned native projections (its own devices,
entities, managed labels, Repairs issues) and never deletes unrelated native objects (section 13).

---

## 5. Logical and physical architecture

**Logical:** Layer 0 Foundation (Home Assistant) → Truth → Identity → Operational Trust → Stewardship →
Continuity → Concierge, with Explainability cross-cutting ([north-star.md](../architecture/north-star.md),
DL-153).

**Physical (VIEW-B, VIEW-N):**

| Runtime unit | Hosts | Process boundary |
|---|---|---|
| Home Assistant (HA-Prod or HA-DEV) | Core integration `htbw`, panel, Store files, Recorder | HA process |
| Supervisor App `htbw_voice_evidence` | Voice comparison runtime | Container on the Supervisor internal network |
| Network storage (NAS) | Connected Storage namespace: Voice Identity branch, documents, Explainability database (planned) | Mounted by HA as Share/Media storage |
| Extended Intelligence appliance | Inference, knowledge store | Separate host on the private Home network (Release 2.0) |
| Asset Intelligence (when installed) | Predecessor integration | HA process |

---

## 6. Data architecture

> **Foundation architecture (2026-12-16, PROPOSED).** The recommended Foundation, including Core
> configuration persistence across the whole product (DEC-03, revised to option D2 in
> [foundation-decision-package.md](foundation-decision-package.md): `htbw.household` with a private Person
> partition, and `htbw.trust`), the data lifecycle separation, the Explainability storage split (DEC-09), the removal
> table (DEC-04) and the requirements coverage report, is in
> [foundation-architecture.md](foundation-architecture.md). It finalizes, for Owner decision DEC-24, what
> this section and sections 8, 13 and 14 leave open.

Fifteen data categories with authority, placement, durability, transactions, retention, privacy,
authorization, backup, recovery, availability, versioning, removal and consumers are in
[data-categories.json](registers/data-categories.json) (Deliverable 5). The directive's categories map
as follows; physical placement follows the DL-151 decision tree.

| Directive category | Blueprint category | Placement | Status |
|---|---|---|---|
| Configuration | DAT-02 | Config entry/subentries today; Store proposed (DEC-03) | IMPLEMENTED |
| Operational state | DAT-03, DAT-09 | Store per owning responsibility (DL-92); projections native | APPROVED BUT NOT BUILT |
| Observations | DAT-05 | Native Recorder | IMPLEMENTED (native) |
| Evidence | DAT-04, DAT-12 | Store; Voiceprints in App branch of Connected Storage | PARTIAL |
| Decision trace | DAT-06 | SQLite in Connected Storage (DL-137) | APPROVED BUT NOT BUILT; GAP-03 |
| Messages | DAT-07 | Store (DL-142) | APPROVED BUT NOT BUILT |
| Delivery outcomes | DAT-08 | Store | APPROVED BUT NOT BUILT |
| Activity history | DAT-05, DAT-10 | Native; Experience History DL-122 | IMPLEMENTED (native) |
| Recovery evidence | DAT-11 | Store | OWNER ACCEPTED |
| External knowledge | DAT-13 | Appliance-local | PROPOSED |

**Not one database.** Configuration stays native or in Store, growing governed records in Store,
Explainability in its own SQLite database, biometric and document content in External Storage, external
knowledge on the appliance (DL-151).

---

## 7. Explainability architecture

**ACCEPTED (DL-15, DL-24, DL-27, DL-104, DL-129, DL-130, DL-137, DL-140):** one durable Explainability
repository; Decision Trace is the process, the Explainability Record the persisted result; two origins
(`outcome_generated`, `on_demand_decision_trace`); write-time assembly; inputs by reference, never
copied; opaque identifiers with correlation and causation (DL-104); Room normalization; durable capture
is a DL-41 dependency on Connected Storage, and a storage outage never blocks the decision itself.

Every explainable capability uses the **same** record (VIEW-F):

| Record element | Source | Used by |
|---|---|---|
| Correlation ID, causation ID | Minted by Core (DL-104); HA Context is insufficient (verified negative) | All |
| Observation provenance | Truth Facts by reference | Room environment, At Risk, Person requirements |
| Identity resolution | Identity Assertion by reference (band, outcome, evidence families) | Voice, Communication, Concierge |
| Authorization decision | Operational Trust outcome and policy references | All actions and disclosures |
| Selected action | Concierge plan | Commands, automations |
| Delivery attempts and outcomes | Delivery Attempt references | Communication |
| External knowledge | Extended Intelligence result with provenance (Release 2.0) | Knowledge answers |
| Unknown or insufficient evidence | Explicit `unknown`/`unavailable`/`ambiguous` (DL-33, DL-69) | All |

Retrieval is governed (DL-130) and presented through Assist (DL-140); disclosure follows audience
composition (DL-34). Retention is household-configured (DL-137) and Preservation-Hold aware (DL-132).
**No feature may create its own explanation store.**

---

## 8. External Storage and the Explainability database

**What is approved:** the External Storage Foundation (DL-42 – DL-45, DL-151, DL-152; implemented in
`external_storage.py`, #211 closed) and the Explainability database as **SQLite in the Connected
Storage namespace** (DL-129 location, DL-137 technology). The schema is implementation design
(DL-137). **What is not approved:** any engine other than SQLite, any location other than Connected
Storage, the schema, and the backup procedure (GAP-18).

**Finding (GAP-03).** Connected Storage is an NFS or CIFS mount. SQLite's documentation states that
its exclusive write locks "have been known to operate incorrectly for some network filesystems",
that network-filesystem reliability varies ("Rely upon it at your (and your customers') peril"), and
that WAL mode is unsuitable across a network
([SQLite over a network](https://www.sqlite.org/useovernet.html),
[How to corrupt an SQLite database](https://www.sqlite.org/howtocorrupt.html), read 2026-12-15).
DL-137 does not assess this.

| Requirement | (a) SQLite on the share, rollback journal, single writer | (b) Local SQLite on the HA host + governed export to Connected Storage | (c) Store-helper JSON segments on the share | (d) Client/server database (e.g. PostgreSQL) |
|---|---|---|---|---|
| Transactional durability | Depends on NAS locking; unverified | Strong locally; export lag | Per-file atomic rename; no multi-record transactions | Strong |
| Concurrency | One writer (Core) only | One writer | One writer | Many |
| Network-share locking risk | **High** | None at write time | Low (no locks) | n/a |
| Schema migration | SQL migrations | SQL migrations | Store migrate func | SQL migrations |
| Backup | NAS backup; outside HA Backup | Local file inside HA Backup unless excluded; growth risk DL-137 forbids silently | NAS backup | Separate service |
| Offline behavior | Capture unavailable (DL-129) | Capture continues locally; export later | Capture unavailable | Capture unavailable |
| Explainability queries | SQL | SQL | Scan | SQL |
| Extended Intelligence access | Never direct; through Core | Same | Same | Same |
| Native-First fit | Matches DL-137 | Amends DL-129 location | Amends DL-137 technology | New service; heaviest deviation |
| Ledger change needed | None | Yes (location) | Yes (technology) | Yes |

**Recommendation (PROPOSED, DEC-09):** a bounded technical evaluation of (a) against the household's
actual NAS (locking test, power-loss test) before implementation; if (a) fails, Owner chooses between
(b) and (c). Encryption at rest is the NAS's responsibility (HA is the storage provider, DL-44); access
is only through Core. **The database is not implemented by this blueprint.** The evidence the DEC-09
evaluation needs (approved requirements, physical assumption, durability, offline behaviour, recovery,
retention, backup, Extended Intelligence dependencies) is in
[owner-decision-package.md](owner-decision-package.md) section 4. Note that DL-137's Recorder precedent
is a database in the host's configuration directory, while DL-151 places Connected Storage on a
Share-usage network mount.

---

## 9. Communication and multi-surface delivery (the directive's "messaging")

**ACCEPTED:** Communication is separate from delivery (DL-28); permission to act is not permission to
announce (DL-29); Delivery Surfaces declare capability dimensions and Potential Perceptibility
(DL-53); Presentation Outcome per attempt (DL-54); one endpoint, several representations (DL-55);
Audience Specification (DL-71); escalation ladder (DL-97); retention (DL-138); inbox projection
(DL-141); persistence and HA representation (DL-142). **Nothing is built.**

Lifecycle (VIEW-H, SCN-04): intent → originator and requester (Identity) → audience specification
(private Person versus shared Room) → classification (category, urgency) → authorization (Operational
Trust; disclosure by audience composition) → delivery policy → surface eligibility (declarations on
native entities: Assist satellites, Sonos and other media players via `media_player`/`tts`, wall kiosks
and dashboards, phones via Companion App `notify`, physical remotes as input surfaces) → surface
selection → Delivery Attempt → acknowledgement where the surface supports it → retry and escalation
(DL-97) → outcome → Explainability Record → retention.

**Surface placement (GAP-24, PROPOSED):** Delivery Surface declarations are configuration keyed by the
native `entity_id`, held with other place configuration; no surface registry. **Acknowledgement
(GAP-17):** must be verified per native surface before WP-61.

---

## 10. Identity and Voice Evidence

**ACCEPTED (DL-36, DL-38, DL-39, DL-56, DL-119, DL-120, DL-144, DL-145, DL-154):**

| Voice Evidence App (CMP-VE) | BehavesWell Core (CMP-IDN, CMP-OPT) |
|---|---|
| Receives enrollment recordings; produces and owns Voiceprints (Voice Identity branch of Connected Storage) | References native People; associates Voiceprints with People by reference |
| Owns comparison lifecycle; returns governed ordinal match results (`match_levels.py`) | Combines authorized contextual evidence (DL-32 evidence families, consent-gated) |
| Never resolves Person identity | Handles competing matches; disambiguates; resolves or declines (`unknown`, `ambiguous`) with four bands (DL-39) |
| HA-Prod-local biometric processing (DL-120) | Applies authorization separately: identity never implies authorization (DL-36) |
| Provisioned through Supervisor discovery; secret rotation via stdin | Produces the Decision Trace |

**IMPLEMENTED:** App runtime v0.1.5 (experimental), Core connection and discovery
(`voice_evidence.py`), enrollment readiness gate (`voice_enrollment.py`). **Not built:** enrollment
(#163), Identity fusion (WP-23), runtime matching (#164). Voiceprints never move into Core.

---

## 11. Home Assistant automation interfaces

**Today:** Core registers **no** entities, events or actions (`PLATFORMS = []`). **ACCEPTED
principles:** HA retains native activity, HTBW the governed meaning (DL-46); projected entities reuse
the owning responsibility's state and are never a second authority or externally writable (DL-61);
exposure and self-consumption (DL-114); entity-level Assist exposure (DL-156).

**PROPOSED catalog rules (DEC-12):** expose an output only when (1) a governed record owns its meaning,
(2) an automation has a real use, and (3) it reveals nothing sensitive about a Person. Do not expose
every internal fact.

| Proposed output | Platform | Meaning and authority | Update and freshness | Unknown / unavailable | Authorization and safety | Explainability | Versioning |
|---|---|---|---|---|---|---|---|
| Asset **At Risk** (per Asset Device) | `binary_sensor` | Stewardship evaluation (DL-61, DL-158; OD-98 semantics) | On evaluation change | `unknown` when a required Fact is unknown; `unavailable` when the source integration is unavailable | Read-only | `attributes` carry the Explainability Record reference | `unique_id` on stable Asset ID |
| Room Environmental Status (per Place) | `sensor` (enum) | Truth/Stewardship projection of Room Environment Facts | On Fact change | As above | Read-only | Record reference | `unique_id` on Area ID |
| Configuration Completeness (per Place) | `sensor` | Foundation | On commissioning change | Never unknown | Read-only | n/a | Area ID |
| Communication delivery outcome | event (`htbw_delivery_outcome`) | Concierge | Per attempt | n/a | Event data contains no private content | Record reference | `schema_version` field |
| Recovery issue raised/cleared | Repairs (existing) | Recovery Foundation | Per lifecycle | n/a | Admin | Issue text | Existing |
| Person Environmental Requirement met | none by default | — | — | — | GAP-20: no Person-scoped entity without Owner decision | — | — |

Device triggers are deferred until Asset Devices exist. Every entity gets translations, entity
category, availability and removal per Gold rules (section 21).

---

## 12. People and Places commissioning

One commissioning architecture for both subjects (DL-149, #226): discover native subjects → select →
Framework perspectives for that subject → admin writes through native commands for native data and
Core APIs for extensions → failure keeps native records and offers Continue setup → no parallel
registry.

| Places (IMPLEMENTED, Slice 2 PARTIAL OWNER RUNTIME PASS) | People (Slice 3 not begun; not authorized) |
|---|---|
| Native Area authority; Add Place via `config/area_registry/create` | Native Person authority; Add Person via `person/create` |
| Merged Places as Core overlay (DL-159) | Native User relationship: self verified via `user_id`; proxy fails closed until DL-57 grants |
| Devices & Capabilities as sole commissioning authority (DL-171) | Person-scoped commissioning: consent (DL-56), external resources (DL-139: email, calendar, personal sources, General Questions under DL-93/OD-100) |
| Household vocabulary (DL-163) | Interaction preferences (Continuity) |
| Room Interaction functions; Room Environment projection; environmental authority (DEC-13 open) | Person Environmental Requirements (DL-61; privacy DEC-20) |
| Persistence: subentries today; Store proposed (DEC-03) | Persistence: governed storage, never visible subentries (DEC-08) |

---

## 13. Removal contract

**ACCEPTED parts:** native objects are never deleted (DL-31); every artifact declares a governing
parent and parent removal cleans up (DL-45); config-entry removal is distinct from governed-record
deletion (DL-92); recovery evidence is deleted with the entry (M-6 Option A, DL-179). **PROPOSED
completion (DEC-04):**

| Artifact | On Integration removal | Basis |
|---|---|---|
| Household config entry, Room and Merged Room configuration, vocabulary, commissioning relationships | Removed | Native entry removal; proposed Store `async_remove` (D4) |
| Recovery records | Removed | M-6 Option A |
| Core-owned entities, devices, managed labels | Removed | Entry-scoped registries |
| Core-owned Repairs issues | Removed | Issue registry cleanup |
| Panel registration | Removed on unload | `panel.py` |
| Governed history (Explainability Records, Communications, Change Records) | **Retained** under declared retention; erasure only through DL-136 | DL-47, DL-92, DL-132 (GAP-10) |
| Connected Storage namespace contents | Not silently deleted; household instructed | DL-43, DL-151 |
| Native Areas, Floors, Labels (resident), People, Users, other integrations' devices and entities | Preserved | DL-31 |
| Voice Evidence App data, Extended Intelligence data | Preserved (separately owned) | DL-154, DL-131 |
| HA Backups, Recorder history of past Core entity states | Remain until their own retention | No claim of historical erasure |

---

## 14. Configuration recovery reconciled with persistence

P-09 (DL-179) is **OWNER ACCEPTED** for checkpoints A – E and is not changed. Under the proposed Store
(DEC-03): the *unexpected subentry deletion* scenario disappears for Rooms and Merged Places because
the Integration page no longer offers per-Room Delete; the recovery responsibility that remains is
corrupt or failed Store writes and accidental governed deletes inside Places. New failure modes: Store
corruption (fail closed, quarantine; never load as empty, unlike Asset Intelligence) and migration
interruption (premigration backup). Individual Places then share the same Store protection (DEC-05).
People extensions later use the same Recovery Foundation. Recovery evidence stays in Store and surfaces
through Repairs. **Configuration recovery never restores permissions, credentials, consent or revoked
access.**

---

## 15. Environmental evaluation for Rooms, People and Assets (the directive's "health")

Shared foundation (VIEW-I): Observation (native state) → Truth Fact with provenance, freshness and
`unknown` → Stewardship evaluation against a declaration → Explainability Record → optional projection.

| Subject | Declaration | Evaluation | Output | Status |
|---|---|---|---|---|
| Room | Room Environment commissioning; Primary Authority per Environmental Purpose (DL-62, DL-157) | Room Environmental Status, Coverage, Completeness | Proposed sensor | Projection IMPLEMENTED; evaluation APPROVED BUT NOT BUILT |
| Person | Person Environmental Requirements (DL-61) | Per-requirement Stewardship evaluation | None by default (GAP-20) | APPROVED BUT NOT BUILT |
| Asset | Per-Asset limits as declarations; vendor defaults are proposals (DL-75, #222) | At Risk (OD-98 semantics open) | `binary_sensor` | APPROVED BUT NOT BUILT; blocked on OD-98 |

No diagnosis, wellness score, medical claim or invented health scale (DL-61). Asset Intelligence's
`human_health_profile` thresholds are not adopted as authority (GAP-11).

---

## 16. Performance and capacity

No numeric target exists in the repository (GAP-04). The blueprint invents none. **Owner decision
DEC-02** for each measure:

| Measure | Definition | Acceptance method (proposed) |
|---|---|---|
| Voice response latency | End of utterance to start of spoken response (Assist pipeline timestamps) | HA-DEV pipeline debug timings, p50/p95 over a scripted set |
| Home control latency | Intent resolved to native service call completion | Trace timestamps |
| Identity resolution latency | Evidence received to Identity Assertion | Trace timestamps |
| Delivery latency | Communication creation to first Delivery Attempt outcome | Delivery Attempt timestamps |
| Environmental evidence freshness | Age of the Fact used at evaluation | Fact metadata |
| Automation update latency | Fact change to projected entity state change | Recorder timestamps |
| Explainability write latency | Decision to durable record commit | Store timings; GAP-03 evaluation |
| Extended Intelligence timeout | Request to answer or timeout | Contract tests with stubbed appliance |

---

## 17. Failure and degradation matrix

Vocabulary from [failure-and-degradation.md](../architecture/failure-and-degradation.md) (DL-41
dependency states; fail closed). No fallback authority is invented.

| Failure | Continue | Degrade | Stop safely | Recover | Explain |
|---|---|---|---|---|---|
| HA restart | Configuration reloads | Projections `unavailable` until setup | n/a | Store reload; recovery records persist (P-09 D) | Repairs persist |
| Integration reload | Same | Same | n/a | Same | Same |
| External storage unavailable | Decisions continue | Durable trace capture `unavailable` (DL-129); documents unavailable; voice enrollment blocked | Writes to storage refused | Repairs when restored | DL-41 state in Review & Readiness |
| Configuration store corruption | Nothing loads as empty | Setup fails with translated error | Fail closed; quarantine file | Owner restore from backup / recommission | Repairs/`ConfigEntryError` |
| Voice Evidence unavailable | Non-voice identity evidence | Voice evidence family `unavailable`; identity may be `unknown` | Never guess identity | Rediscovery | Identity outcome in trace |
| Extended Intelligence unavailable | Core features | Knowledge answers unavailable | Timeout returns honest unavailable | Retry next request | Trace records timeout |
| Delivery surface unavailable | Other eligible surfaces | Escalation (DL-97) | Never announce on an ineligible surface | Retry policy | Delivery Attempt outcome |
| Identity unresolved | Non-personal actions | Personal disclosure withheld | Personal actions refused | Ask for confirmation (DL-37) | `unknown`/`ambiguous` outcome |
| Provider authorization denied | Other providers | Source excluded | Refuse | Re-authorization by Person | Authorization outcome |
| Network partition (NAS or appliance) | Local functions | As storage / EI unavailable | As above | Automatic on reconnect | DL-41 states |
| Failed message delivery | — | Escalate | Stop at ladder end | — | Outcome recorded |
| Failed evidence write | Decision completes | Record marked not captured | n/a | No backfill invented | Gap noted in retrieval |
| Failed recovery | Original state kept | — | No partial restore | Retry fix flow | Repairs text (P-09 automated evidence) |
| Integration removal | — | — | Section 13 | Reinstall does not resurrect configuration | User guide |

---

## 18. Extended Intelligence (Release 2.0) and the coding AI appliance

**ACCEPTED:** Extended Intelligence (formerly Home Steward) is a separate AI knowledge-assistant
product behind Concierge and Assist; not a stage, not Stewardship, not a competing surface (DL-131,
DL-153); it consumes the Household Knowledge Provider pipeline (DL-81) with provenance-aware answers
(DL-82); General Reasoning authorization is Person-only (DL-93), Room scope open (OD-100). **Owner
directive (2026-12-15):** Release 2.0; private appliance on the governed Home network.

**Release split (Owner direction 2026-12-15).** *Release 1.0:* the Core-side boundary (CAP-162,
R2-DEPENDENCY): the versioned IF-11 contract, Person and purpose authorization (CAP-030, CAP-041), the
General Reasoning authorization model (CAP-042), source-scope associations (CAP-022), DL-104 correlation
in Explainability Records, Concierge coordination and DL-41 `unavailable` handling. *Release 2.0:* the
appliance, its inference, its independent knowledge store (never moved into Core), governed ingestion,
authorized knowledge exchange and its lifecycle (CAP-160). DL-131's directional capability families
are EXPLORATORY (CAP-163). **Advanced Analytics** is also Release 2.0 by Owner statement (CAP-165), but
no definition or governing record exists, so its Release 1.0 dependencies cannot be derived (GAP-29,
DEC-23).

**Interface now, implementation later (IF-11, APPROVED BUT NOT BUILT: DEC-10 approved, DL-195; the approved base clauses and additions are in the Foundation contract, *Extended Intelligence interface*):**

| Concern | Requirement |
|---|---|
| Versioning | Explicit contract version in every request and result; Core refuses unknown major versions |
| Identity and authorization | Core resolves the effective Person and purpose and authorizes before any request; the appliance authorizes source access itself; both recorded |
| Minimal data | Only eligible fields, source references and Room context the purpose needs |
| Provenance | Every answer carries source references and derivation |
| Correlation | DL-104 correlation ID passed through |
| Timeout and failure | Owner-set timeout (DEC-02); typed failures: `unavailable`, `refused`, `insufficient_knowledge`, `timeout` |
| Revocation | Revoking a source or a Person's authorization stops use immediately; appliance purges derived knowledge per its lifecycle |
| Auditability | Core's Explainability Record references the request and result; the appliance keeps its own audit |
| Storage ownership | Appliance-local knowledge store; never Core storage; Core never reads it directly |

**Coding AI appliance (GAP-05, GAP-25):** a separate appliance named in the directive with no
repository record. Default, approved with DEC-10 (DL-195): no knowledge exchange with Extended Intelligence unless the Owner
authorizes a specific governed source. Nothing is implemented.

---

## 19. Deployment and operations

| Lifecycle step | Product mechanism | Developer procedure (unchanged) |
|---|---|---|
| Installation | HACS custom repository; App repository (`repository.yaml`) | `scripts/deploy-to-ha.ps1` dry run then deploy to HA-DEV only |
| Household setup | Config flow (retention option); App discovery | — |
| Commissioning | Places (People later) | Owner runtime validation |
| Provider connection | External Storage guided authorization (DL-152) | — |
| Restart / reload | Entry setup; panel re-registration without duplicates | Owner restarts HA; agents never do |
| Upgrade / schema migration | `async_migrate_entry` (VERSION/MINOR); Store migrate func | Gates before commit |
| Backup / restore | HA Backup covers `.storage`; Connected Storage backed up deliberately | — |
| Diagnostics / Repairs | Native | — |
| Removal | Section 13 | — |
| App and appliance coordination | Supervisor discovery; IF-11 (2.0) | — |

Execution governance stays as recorded: Windows owns Git and deployment; WSL2 runs the HA pytest
harness and never runs Git, H:, deployment or Home Assistant; Production is read-only (#224).

---

## 20. Native-First compliance findings

| Area | Native mechanism | Finding |
|---|---|---|
| Subject authority | Registries | Compliant (DL-31); no parallel registry exists |
| Room configuration presentation | Subentries (unhideable rows) | Gap to the Owner target; supported remedy is Store (DEC-03) |
| Provisioning | Native websocket commands (DL-149) | Compliant |
| UI | HA Design System (DL-172); approved deviations DL-176 – DL-178 | Compliant within recorded approvals; narrow-screen defect (GAP-21) |
| Persistence | Config entries, Store | Compliant; Explainability SQLite is the one recorded exception (DL-137) with GAP-03 |
| Automation exposure | Entities, events | Not yet used (GAP-07) |
| Explanation | Assist (DL-140) | Approved, not built |
| Storage | HA network storage (DL-44) | Compliant |
| Voice | Supervisor App, Wyoming-compatible runtime | Compliant per accepted ADR |

No new deviation is proposed by this blueprint except where marked PROPOSED, and each needs explicit
Owner approval under DL-175 before implementation.

---

## 21. Gold and Platinum assessment

> **Requirements Baseline finding (2026-12-16, DL-181).** Each Quality Scale rule is now a numbered
> requirement (type HA-QUALITY). For Release 1.0, 16 Bronze, Silver and Gold rules are open: 13 are exempt
> only while no entities or devices exist (the Release 1.0 Asset Device and automation interfaces end
> that), 2 need re-assessment, and `reconfiguration-flow` is at risk until DEC-03. See
> [requirements-baseline.md](requirements-baseline.md) section 7. No tier is claimed.

Gold is the release gate, Platinum the north star (DL-155). Current evidence is in
[home-assistant-quality.md](../governance/home-assistant-quality.md). **Gold is not claimed.**

| Finding | Evidence | Release impact |
|---|---|---|
| Many Gold rules PASS as **EXEMPT** because Core has no entities, devices or actions | Quality rows: devices, dynamic-devices, stale-devices, entity-category, entity-device-class, entity-disabled-by-default, entity-translations, icon-translations, docs-examples, action-exceptions, entity-unavailable, parallel-updates | Automation interfaces (WP-41) and Asset Devices (WP-50) **remove these exemptions**; each needs real evidence before release |
| `reconfiguration-flow` evidence depends on the Room subentry flow | Quality row; review section 186 | DEC-07 before WP-13 |
| `docs-removal-instructions` | User guide | Must be updated with section 13 |
| Test coverage 100 % of every module | Quality row | Must be maintained as code grows |
| Platinum `strict-typing`, `async-dependency`, `inject-websession` | Quality rows PASS | Maintain |

**Effect of the release reconciliation (2026-12-15).**
- **Exemptions that disappear within Release 1.0.** The reconciliation places automation interfaces
  (CAP-122), Asset Records and Asset Devices (CAP-060), the At Risk evaluation (CAP-061) and Asset
  Intelligence adoption (CAP-065) in Release 1.0. Every entity, device and action exemption above
  therefore disappears **within** Release 1.0, not after it, and Gold must then be evidenced for real.
- **No quality gap is hidden.** No quality gap moves out of Release 1.0 because of a reclassification:
  the only capabilities that left Release 1.0 are excluded by accepted decisions (DL-50, DL-80, DL-81,
  DL-83) or are undecided (section 7 of [release-reconciliation.md](release-reconciliation.md)).
- **Interfaces before implementation.** For Release 2.0 dependencies, Gold applies to the Release 1.0
  Core-side interfaces (CAP-162) when they are built. The appliance is a separate product with its own
  quality obligations.

---

## 22. Blueprint governance and change process

GitHub issues remain execution records; the ledger remains the decision record; contracts remain
behavioral specifications. The blueprint connects them and is reconciled after each change:

1. New requirement → 2. architecture impact (component, data, interfaces) → 3. Native-First review
(DL-30, DL-175) → 4. Owner decision recorded in the ledger → 5. contract/model update → 6. work-package
update in [work-packages.json](registers/work-packages.json) → 7. implementation under an authorized
issue → 8. verification (gates) → 9. Owner acceptance → 10. blueprint reconciliation:
`python scripts/blueprint/blueprint.py inventory` then `validate`.
