# BehavesWell Master Architecture & Development Blueprint

> **Document status: Operational — PROPOSED, not Owner-approved. Blueprint state: INCOMPLETE (see
> section 9).** The proposed single development map for BehavesWell (Owner directive *HTBW Execution
> Grounding Standard — Create the BehavesWell Master Architecture & Development Blueprint*, 2026-12-15,
> Issue #226). It creates no architecture authority: the
> [decision ledger](../governance/decision-ledger.md), accepted ADRs, contracts and models prevail
> ([authority order](../governance/authority-order.md)). GitHub issues remain execution records. It
> stays PROPOSED until the Owner reviews and accepts it. Version 0.2.0-proposed, 2026-12-15: release
> reconciliation (Owner directive *Correct Release Classification*, 2026-12-15) on baseline `1833813`;
> first version on `4b82dfb`. Revised 2026-12-16 on `7fea26b` for the Request Classification Gate
> ([AGENTS.md](../../AGENTS.md); DL-180): release class NOT-RELEASE-BOUND, traceability categories and
> research outcome states. No release assignment changed. Revised 2026-12-16 for the Requirements
> Baseline (DL-181, DL-182): [requirements-baseline.md](requirements-baseline.md), the numbered
> Requirements Register and the function hierarchy. Revised 2026-12-16 on `2bbf82c` for the Foundation
> architecture (Owner directive *Finalize the BehavesWell Foundation Architecture*):
> [foundation-architecture.md](foundation-architecture.md) and [registers/foundation.json](registers/foundation.json),
> PROPOSED for Owner decision DEC-24. Revised 2026-12-16 on `5f2a03e` for the consequential Foundation
> questions: [foundation-decision-package.md](foundation-decision-package.md) (Deliverable 17), generated
> from the `resolution` section of [registers/foundation.json](registers/foundation.json). Revised
> 2026-12-19 on `b4e76c2` for the Owner's second Explainability direction (DL-185): the Explainability
> App is optional, Core reconstructs on demand, and Voice Evidence and Explainability share one
> Specialized App Standard (foundation-architecture.md sections 25 and 26). Revised 2026-12-19 on
> `b0e6364` for DL-186: directions accepted in principle, the requirement split applied (2,004
> requirements) and the integrated DEC-24 approval package (foundation-decision-package.md section 23);
> DEC-24 is not approved. Revised 2026-12-19 on `c222994` for DL-187:
> [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md) (identity-evidence
> privacy, consent and authorization; GAP-39 to GAP-50; no DEC-24 blocker added). Revised 2026-12-19 on
> `1601e8b` for DL-188: [authorization-restore-integrity.md](authorization-restore-integrity.md) (GAP-39 authorization
> restore and revocation integrity; supersedes TR-1 to TR-7; no DEC-24 blocker added). Revised 2026-12-19 on
> `e2a789c` for DL-189: the Owner's restore model and the Voice Evidence restoration rule (contract 0.2.0;
> package section 26). Revised 2026-12-19 on `3690e96` for DL-190: **DEC-05 Owner-approved**; contract
> incorporated into the Operational Trust contract (BW-REQ-2005 to BW-REQ-2042; package section 27). Revised
> 2026-12-19 on `3bf17ea`: readiness review of the six remaining component decisions (package section 28);
> none approved. Revised 2026-12-19 on `98e84c3` for DL-191 to DL-197: **DEC-03, DEC-04, DEC-08, DEC-09,
> DEC-10 and DEC-12 Owner-approved** and incorporated in the Foundation contract (BW-REQ-2043 to
> BW-REQ-2232; package section 29); greenfield development baseline recorded; DEC-24 not approved. Revised 2026-12-21 (DL-205): document index rows
> 16 and 17 annotated with the DEC-24 approval (DL-198, 2026-12-20).

---

## 1. Executive overview (Deliverable 14)

**What we are building.** BehavesWell Core, Home Assistant Edition: a Home Assistant integration that
adds a governed household layer — the six BehavesWell Framework stages (Truth, Identity, Operational
Trust, Stewardship, Continuity, Concierge) over Home Assistant as Layer 0 — so the home is
**explainable, safe and honest** before it is helpful. Separately owned products sit beside it: the
Voice Evidence App (Voiceprints), the Asset Intelligence predecessor (adoption source only) and, for
Release 2.0, the Extended Intelligence appliance.

**Why it is architected this way.** Home Assistant First (DL-16, DL-30): native objects stay native and
are referenced, never copied (DL-31). Each kind of data lives where its owner and lifecycle say it
should (DL-151). Every decision is explainable through one repository (DL-137). Gold is the release
gate and Platinum the north star (DL-155); every deviation needs explicit Owner approval (DL-175).

**What is built.** Places commissioning (Areas, Room Configuration, Merged Places, Devices &
Capabilities, vocabulary, Room Interaction, Room Environment projection), the application shell,
command authorization, External Storage, the Voice Evidence App and its connection, Repairs,
diagnostics and Configuration Recovery.

**What is accepted.** Slice 1 application shell (2026-12-08) and the P-09 Merged Place recovery
lifecycle (2026-12-15). Slice 2 is a PARTIAL OWNER RUNTIME PASS with overall acceptance pending; #226
stays open.

**What remains.** People (Slice 3 onward), Identity fusion, policy, Truth, Explainability, automation
interfaces, Asset absorption, Concierge, Communication, Continuity and release hardening for Release
1.0; then Extended Intelligence and Advanced Analytics for Release 2.0. Of 68 capabilities, 54 are
proposed for Release 1.0 (20 R1-FOUNDATION, 34 R1-COMMITTED). Of those 54, 14 are implemented, 2 are
Owner accepted, and none is release-ready.

**Major dependencies and critical path.** Persistence decision (DEC-03) → close Slice 2 → People and
consent → Identity → policy → Concierge → Communication → release hardening. The Decision Trace and
Explainability store run on a parallel path that every explainable feature, Asset absorption and the
Release 1.0 Extended Intelligence boundary (WP-80) depend on (development-plan.md section 5;
VIEW-P).

**What must be decided now.** These are, in critical-path order:
- Room persistence, with individual Place recovery and removal (DEC-03, DEC-05, DEC-04);
- the HA-DEV clean baseline (DEC-16);
- the other Slice 2 blockers (DEC-13, DEC-15, DEC-07, DEC-06);
- People storage (DEC-08);
- the consolidated release roadmap and an Advanced Analytics definition (DEC-01, DEC-23).

The full analysis and sequence are in [owner-decision-package.md](owner-decision-package.md).

**Most important findings:**
1. **Release commitments exist across governed documentation,** but a single consolidated roadmap has
   not yet been established. GAP-01 is corrected: the first draft wrongly read the missing document as
   missing decisions ([release-reconciliation.md](release-reconciliation.md)).
2. **Advanced Analytics has no definition or governing record** anywhere in the workspace, although the
   Owner assigns it to Release 2.0 (GAP-29).
3. **The Explainability database may not be durable where it is placed.** It is SQLite on a network
   share, which SQLite's own documentation warns against, and its Recorder precedent sits on local disk
   (GAP-03). The DEC-09 proposal moves it to the optional Explainability App's local storage, protected
   by native Home Assistant backup (DL-185); not approved.
4. **Gold exemptions will end inside Release 1.0.** Release 1.0 now includes Asset Devices and
   automation entities, so the entity and device exemptions that Gold rules currently pass on end there
   (master-architecture.md section 21).
5. **The directive's "health" and "messaging" names** are rejected or superseded governed terms; the
   governed terms stand (GAP-02, GAP-13).

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    P0["PH-0 decisions"]:::proposed
    P1["PH-1 Places and persistence: built, partly accepted"]:::impl
    P2["PH-2 People and Identity"]:::approved
    P3["PH-3 Explainability"]:::approved
    P4["PH-4 Truth and automation"]:::approved
    P5["PH-5 Assets"]:::approved
    P6["PH-6 Concierge and Communication"]:::approved
    P7["PH-7 Release hardening"]:::approved
    P8["PH-8 Release 2.0: Extended Intelligence, Advanced Analytics"]:::proposed
    P0 --> P1 --> P2 --> P6 --> P7 --> P8
    P0 --> P3 --> P4 --> P5 --> P7
    P3 --> P6
```

## 2. Deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Master architecture document | [master-architecture.md](master-architecture.md) |
| 2 | Architecture diagram set (VIEW-A – VIEW-P) | [diagrams.md](diagrams.md) |
| 3 | Release capability register and release reconciliation | [registers/capabilities.json](registers/capabilities.json); [release-reconciliation.md](release-reconciliation.md); development-plan.md section 3 |
| 4 | Architecture decision matrix | [registers/architecture-decisions.json](registers/architecture-decisions.json) |
| 5 | Data ownership and lifecycle matrix | [registers/data-categories.json](registers/data-categories.json); master-architecture.md section 6 |
| 6 | Behavioral scenario catalog (SCN-01 – SCN-14) | [scenarios.md](scenarios.md); [registers/scenarios.json](registers/scenarios.json) |
| 7 | Development dependency plan | [development-plan.md](development-plan.md); [registers/work-packages.json](registers/work-packages.json) |
| 8 | Repository traceability register | [registers/inventory.json](registers/inventory.json), [registers/code-map.json](registers/code-map.json), [registers/test-cases.json](registers/test-cases.json), [registers/cross-repository.json](registers/cross-repository.json), [registers/issues-snapshot.json](registers/issues-snapshot.json) |
| 9 | Verification and acceptance plan | development-plan.md sections 6 – 8 |
| 10 | Architecture gap and decision register | [gaps-and-decisions.md](gaps-and-decisions.md); [owner-decision-package.md](owner-decision-package.md); [registers/gaps.json](registers/gaps.json); [registers/owner-decisions.json](registers/owner-decisions.json) |
| 11 | Asset Intelligence migration plan | [asset-intelligence-migration.md](asset-intelligence-migration.md) |
| 12 | HA-DEV clean baseline plan | [ha-dev-clean-baseline.md](ha-dev-clean-baseline.md) |
| 13 | Release evolution map | [release-reconciliation.md](release-reconciliation.md); development-plan.md sections 3 and 9; VIEW-O |
| 14 | Executive overview | Section 1 above |
| 15 | Requirements Baseline and Release Delivery Inventory (DL-181; IDs authoritative under DL-182) | [requirements-baseline.md](requirements-baseline.md) (generated summary, views A – K); [requirements-inventory.html](requirements-inventory.html) (generated, filterable Owner view); [registers/requirements.json](registers/requirements.json) (BW-REQ IDs); [registers/functions.json](registers/functions.json) (BW-FN functions); [registers/test-requirement-map.json](registers/test-requirement-map.json); [registers/issue-traceability.json](registers/issue-traceability.json) |
| 16 | Foundation architecture (PROPOSED for DEC-24; Owner approved as the design basis 2026-12-20, DEC-24, DL-198): responsibilities FR-01 – FR-21, Native-First assessment, configuration persistence, data lifecycles, Explainability split, failure and removal, cross-capability impact, requirements architecture coverage, decision packages, proposed sequence, reuse/refactor/retire | [foundation-architecture.md](foundation-architecture.md); [registers/foundation.json](registers/foundation.json); requirement classes and coverage in [registers/requirements.json](registers/requirements.json) |
| 17 | Foundation decision package (PROPOSED; DEC-24 approved 2026-12-20, DL-198, section 31): Group A (Stores, cross-store consistency, corruption, removal matrix, recovery adaptation, People boundary), Group B (Explainability durability and failure policy, IF-11 review, automation catalog), Group C (DEC-24 readiness), the eight amendments with current and proposed text, Gold/Platinum, approval statements, first work package | [foundation-decision-package.md](foundation-decision-package.md); `resolution` in [registers/foundation.json](registers/foundation.json); VIEW-Q and VIEW-R in [diagrams.md](diagrams.md) |
| 18 | Identity-evidence privacy, consent and authorization reconciliation (PROPOSED; DL-187): traceability, enrollment authorization, device consent, Explainability attribution and access, backup and restore, UI placement, open decisions, legal research limits | [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md) |
| 19 | Authorization restore and revocation integrity (Owner-approved with DEC-05, DL-190; DL-188, DL-189): verified Home Assistant restore behaviour, restore marker, revocation reference, reconciliation states, cleanup reuse, Voice Evidence and Explainability interaction, household notices, security scenarios | [authorization-restore-integrity.md](authorization-restore-integrity.md) |
| 20 | Release 1.0 Implementation Baseline (Owner accepted at 4514adc, DL-199; DEC-24 approved, DL-198): requirement-to-delivery matrix, completeness metrics, work-package plan and dependencies, legacy architecture reconciliation, release gates, change control | [release-1-implementation-baseline.md](release-1-implementation-baseline.md); [registers/release-1-baseline.json](registers/release-1-baseline.json) (generated) |
| 21 | Foundation contract conformance evidence (WP-17, CAP-013; awaiting Owner acceptance) | [foundation-conformance-evidence.md](foundation-conformance-evidence.md); `tests/components/htbw/test_foundation_conformance.py`; [registers/test-requirement-map.json](registers/test-requirement-map.json) |
| 22 | Slice 2 decision preparation (DEC-13, DEC-15, DEC-07; PROPOSED, approves nothing) | [slice-2-decision-preparation.md](slice-2-decision-preparation.md) |
| 23 | Conversation agent provisioning (Owner-approved Native-First deviation, DL-175, DL-243) | [authorization-conversation-agent-provisioning.md](authorization-conversation-agent-provisioning.md) |

Supporting interfaces register: [registers/interfaces.json](registers/interfaces.json); components:
[registers/components.json](registers/components.json).

## 3. Identifier scheme

One scheme, checked for collisions against the repository (none of these prefixes was in use). IDs do
not depend on issue numbers or file names; existing identifiers (DL, OD, P-nn, C-nn, review D-items) are
reused, never renamed.

| Prefix | Meaning |
|---|---|
| `CMP-` | Architecture component |
| `IF-` | Interface |
| `DAT-` | Data category |
| `CAP-` | Capability (requirement-bearing unit, traced to DL/OD/contracts) |
| `WP-`, `PH-` | Work package, phase |
| `SCN-` | Behavioral scenario |
| `VIEW-` | Diagram view |
| `ADX-` | Architecture decision matrix row (restates or proposes; never a ledger entry) |
| `GAP-` | Gap or conflict |
| `DEC-` | Owner decision required (not a decision) |
| `FR-` | Foundation responsibility (foundation.json; groups features, never one per requirement) |

## 4. How the blueprint relates to governed artifacts

Requirement (ledger, contract) → architecture (CMP, DAT, IF) → capability (CAP) → work package (WP) →
implementation (code-map) → test (code-map) → issue → acceptance status. Forward and reverse lookups are
by ID in the JSON registers; `inventory.json` gives the reverse view for every artifact. The change
process is master-architecture.md section 22.

## 5. Validation

- **Inventory.** `python scripts/blueprint/blueprint.py inventory` regenerates `inventory.json`,
  `test-cases.json` and `cross-repository.json`.
- **Validate.** `python scripts/blueprint/blueprint.py validate` checks:
  - identifiers, duplicates and references;
  - ledger references, decision links and work-package cycles;
  - artifact existence, Mermaid structure, banners, links and register entries;
  - release consistency, added for the reconciliation:
    - every capability has ranked release evidence;
    - rank-1 evidence cites an Owner decision;
    - R2-COMMITTED and R3-COMMITTED need rank 1–3 evidence;
    - no Release 1.0 capability is governed by a V1 exclusion;
    - every R2-DEPENDENCY enables an R2-COMMITTED capability;
    - Release 1.0 work is in PH-0 – PH-7 and later-release work in PH-8 – PH-9;
    - work packages and capabilities list each other;
    - `owner_accepted=yes` carries recorded evidence.
  - requirements, added for the Requirements Baseline (DL-181, DL-182):
    - BW-REQ identifiers are well formed and unique, and none below `next_number` is deleted (a removed
      source leaves its ID SUPERSEDED);
    - every active requirement has a known feature, an existing source file, its feature's release
      class, and a work package when it is Release 1.0; no product requirement is NOT-RELEASE-BOUND;
    - every feature sits in exactly one function and has a description;
    - curated test links name existing test cases and active requirements;
    - two summary warnings report definition gaps, compound and LOW-confidence requirements, and
      requirements without a requirement-level test.
  - request classification, added for the Request Classification Gate (DL-180):
    - the register's release vocabulary matches the validator, and every class is defined;
    - no capability is NOT-RELEASE-BOUND (a capability is a product deliverable);
    - every EXPLORATORY capability carries `research_outcome` (null while open), and any outcome is
      ANSWERED, PROMOTED, DEFERRED or CLOSED;
    - every gap kind maps to a primary request class;
    - every inventory artifact's traceability category is in the vocabulary.
  - Foundation architecture, added 2026-12-16 (foundation.json):
    - every feature has exactly one primary Foundation responsibility, and its release role matches the
      feature's release (Release 1.0 home, Release 2.0 boundary, Release 3.0 extension point);
    - checklist items A – X each have a home; every Quality Scale rule has a home;
    - statuses use the five-state vocabulary; OWNER ACCEPTED needs an Owner-accepted feature;
    - every responsibility defines ownership, removal and failure behaviour for restart, reload,
      storage failure and removal, each in a failure class;
    - every Foundation decision exists in owner-decisions, has every package field, at least two
      alternatives, status PROPOSED (only the Owner approves) and known ledger amendments;
    - ten data lifecycles with every attribute; every impact row assesses every capability family;
    - every active requirement carries a class and architecture coverage; a summary warning reports
      Release 1.0 coverage;
    - foundation-architecture.md and foundation-decision-package.md state they are not
      Owner-approved, make no approval claim and have no empty generated table;
    - the decision resolution has every section: consistency questions A to N, durability questions A
      to P, the seven removal categories with every field, at least the twelve People items, six failure-policy
      classes using the policy words, twelve IF-11 topics, every catalog field, a Gold/Platinum row per
      decision, and an amendment table identical to the AMENDMENT REQUIRED requirements.
- **Warnings it keeps reporting:** every CONFLICTING, UNVERIFIED or UNASSIGNED release; every Release
  1.0 capability that differs from a Season 1 class; every capability without a work package.

It is report-only and not wired into CI (stage 1 of the enforcement proposal).

## 6. Coverage report

Generated by `scripts/blueprint/blueprint.py inventory` at baseline `1833813` plus this revision. These
are evidence counts, not completeness claims. MAPPED includes `mapped_via` links (see the
[inventory.json](registers/inventory.json) rules):
- a resolved open decision is mapped through the DL entry that resolved it;
- a document or closed issue is mapped through a mapped DL entry that names it as its ADR or source
  issue.

Mapped means "has an architectural home", not "reconciled in depth".

| Artifact type | Total | MAPPED (via) | CONFLICTING | SUPERSEDED | PROPOSED | UNVERIFIED | First draft UNVERIFIED |
|---|---|---|---|---|---|---|---|
| Markdown documents (`docs/` and root) | 261 | 105 (69) | 0 | 85 | 10 | 61 | 133 |
| Ledger entries (DL-01 – DL-180, OD-01 – OD-100) | 280 | 267 (82) | 9 | 0 | 4 | 0 | 132 |
| Source modules (Core, frontend, App) | 62 | 62 | 0 | 0 | 0 | 0 | 0 |
| Test files (Core, frontend, App) | 47 | 47 | 0 | 0 | 0 | 0 | 0 |
| Individual test cases (new register) | 662 | 22 cite a requirement; 640 file-level only | — | — | — | — | not mapped |
| GitHub issues | 228 | 98 (62) | 0 | 0 | 0 | 130 | 200 |
| Other repositories, tracked files (new register) | 1,331 | 3 | 0 | 0 | 535 | 793 | repository level only |

**Traceability categories (Request Classification Gate, DL-180).** Every artifact is accounted for, but
not every artifact belongs to a product release. Categories are derived mechanically from path, banner,
labels and title (rules in [inventory.json](registers/inventory.json)); UNCLASSIFIED means not yet
classified and blocks nothing. Source and test files are traced by the code map instead. New issues are
classified at intake (issue template).

| Category (primary class) | Documents | Ledger entries | Issues |
|---|---|---|---|
| COMMITTED-REQUIREMENT (PRODUCT) | 93 | 0 | 0 |
| ENGINEERING-DEPENDENCY (ENGINEERING) | 14 | 0 | 0 |
| DEFECT (DEFECT) | 0 | 0 | 0 |
| RESEARCH-FINDING (RESEARCH) | 0 | 0 | 3 |
| OPERATIONAL-WORK (OPERATIONS) | 20 | 0 | 0 |
| GOVERNANCE-RECORD (GOVERNANCE) | 34 | 280 | 86 |
| SUPERSEDED | 85 | 0 | 0 |
| EXPLORATORY-PROPOSAL (RESEARCH) | 0 | 0 | 0 |
| UNCLASSIFIED | 15 | 0 | 139 |

Capabilities and gaps carry the class through their register: `request_class_by_release` in
[capabilities.json](registers/capabilities.json) and `request_class_by_kind` in
[gaps.json](registers/gaps.json). Research items carry `research_outcome` (ANSWERED, PROMOTED,
DEFERRED or CLOSED; null while open).

| Question | Answer from evidence |
|---|---|
| Total inventoried requirements | 68 capabilities, traced to 280 ledger entries and the canonical contracts. Capability inventory completeness is not yet verified (GAP-32) |
| Release assignment | 54 Release 1.0 (20 R1-FOUNDATION, 34 R1-COMMITTED), 2 R2-COMMITTED, 1 R2-DEPENDENCY, 1 R3-EXTENSION, 1 EXPLORATORY, 1 CONFLICTING, 3 UNVERIFIED, 5 UNASSIGNED. All PROPOSED until DEC-01 |
| Conflicting requirements | GAP-01 (restated), GAP-02, GAP-10, GAP-13, GAP-19, GAP-31 and CAP-112. 9 ledger entries are party to them (DL-28, DL-47, DL-50, DL-61, DL-92, DL-101, DL-132, DL-135, DL-147) and are not thereby wrong |
| Decisions requiring reconciliation | None unlinked. Every DL is cited by a register or mapped through the constitutional sources of CMP-CORE; every resolved OD is mapped through its resolving DL |
| Tests without behavioural mapping | 640 of 662 test cases are mapped to a component and capability only through their file (GAP-33) |
| Release requirements without adequate architectural support | 8 Release 1.0 capabilities not fully defined: CAP-008, CAP-042, CAP-061, CAP-062, CAP-091, CAP-122, CAP-131, CAP-190 |
| Other repositories | asset_intelligence `9309771`, home_steward `0bec5b8`, voice_identity `e78c3d5` and concierge `5700be2` are inventoried file by file; reconciliation to capabilities remains (GAP-27) |

## 7. Owner acceptance gate (directive §50) — assessment

| # | Criterion | State |
|---|---|---|
| 1 | Every governed Release 1.0 requirement has an architectural home | **Met for the 54 capabilities in the PROPOSED Release 1.0 baseline**: each has a component, data placement, work package and ranked release evidence. Open points: the baseline awaits DEC-01, and the capability inventory's completeness is unverified (GAP-32) |
| 2 | Release 2.0 dependencies defined or explicitly unresolved | Met for Extended Intelligence (CAP-162, IF-11 approved with DEC-10, DL-195). Explicitly unresolved for Advanced Analytics (GAP-29) |
| 3 | Release 3.0 extension points identified without speculation | Met: no Release 3.0 commitment exists, and one governed extension point is recorded (release-reconciliation.md section 5) |
| 4 | Every relevant artifact inventoried and mapped or classified | **Partly**: every artifact in this repository and every tracked file in the four related repositories is classified; 61 documents, 130 closed issues and 793 cross-repository files are UNVERIFIED |
| 5 | Consequential choices have rationale and alternatives | Met for 19 ADX rows and 22 Owner decisions |
| 6 | Data categories have authority, lifecycle and removal | Met for 15 categories |
| 7 | Critical household behaviors have an end-to-end path | Met for 14 scenarios |
| 8 | Significant failure modes have a governed response | Met: master-architecture.md section 17 |
| 9 | Phases have dependencies and acceptance criteria | Met: 46 work packages |
| 10 | Contradictions and gaps visible | Met: 33 gaps, 22 Owner decisions |

**Ready for Owner architecture review: yes. Criterion 1 is met only provisionally (pending DEC-01 and
GAP-32), and criterion 4 is explicitly incomplete.** Not approved.

## 8. What this blueprint did not do

No runtime code, persistence, HA-DEV, Production, Asset Intelligence, Voice Evidence, Extended
Intelligence or CI gate was changed. No implementation issue was created. Slice 2 is not accepted;
#226 is open; People Slice 3 has not begun.

## 9. Continuation plan (why the blueprint is INCOMPLETE)

1. **Cross-repository reconciliation (GAP-27).** Reconcile the home_steward architecture documents to
   CAP-160, CAP-162 and CAP-163. Reconcile the concierge and voice_identity documents to the
   capabilities they preceded, and the Asset Intelligence modules to CAP-060 – CAP-065.
2. **Governed capability inventory (GAP-32).** Extract capabilities contract by contract, so that
   every contract obligation has a CAP.
3. **Documents still UNVERIFIED (61).** Mostly Reference Home discovery material, patterns and
   operational governance; link or classify each one.
4. **Closed issues still UNVERIFIED (130).** These are historical execution records not named by a
   mapped decision; classify them in bulk by milestone.
5. **Production behaviour preservation (GAP-28).** Map `production-to-htbw-reconciliation-matrix.csv`
   rows to capabilities.
6. **Test-case behaviour mapping (GAP-33).** Map each of the 640 file-level test cases to the
   behaviour it verifies, starting with the Slice 2 acceptance tests.
7. **Owner decisions.** After DEC-01, DEC-22 and DEC-23, update the release values and the release
   warnings.
