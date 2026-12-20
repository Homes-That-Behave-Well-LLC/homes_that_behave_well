# BehavesWell Development Dependency Plan (Deliverables 3, 7, 9 and 13)

> **Document status: Operational — planning background; execution is governed by the
> [Release 1.0 Implementation Baseline](release-1-implementation-baseline.md) (DEC-24 approved, DL-198;
> the baseline accepted by the Owner, DL-199).** Where this plan and the baseline differ on sequence, work
> packages, dependencies or gates, the baseline prevails. GitHub issues remain execution records.
> Index: [README.md](README.md). Version 0.3.0, 2026-12-20 (DEC-24 approved, DL-198; execution
> sequence superseded by release-1-implementation-baseline.md); 0.2.4-proposed, 2026-12-19 (greenfield development baseline,
> DL-197; DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12 approved, DL-191 to DL-196);
> 0.2.3-proposed, 2026-12-19 (WP-76 added for GAP-37, DL-186);
> 0.2.2-proposed, 2026-12-19 (WP-30 revised for the optional
> Explainability App, DL-185); 0.2.1-proposed, 2026-12-19 (WP-30 split proposed for the DEC-09
> revision, DL-184); 0.2.0-proposed, 2026-12-15 (release reconciliation on baseline `1833813`).

Registers: [capabilities.json](registers/capabilities.json) (release capability register),
[work-packages.json](registers/work-packages.json) (work packages and phases),
[owner-decisions.json](registers/owner-decisions.json). Dependency map: VIEW-P in
[diagrams.md](diagrams.md).

---

## 1. What exists today

| State | Work |
|---|---|
| **Completed and Owner-accepted** | Slice 1 application shell (accepted 2026-12-08 on `bb3e4d2`); P-09 Merged Place recovery lifecycle A – E (accepted 2026-12-15, DL-179) |
| **Completed, not Owner-accepted** | Places discovery, Add Place and Area modal, Room Configuration, Merged Places, Devices & Capabilities, vocabulary, Room Interaction, Room Environment projection, External Storage foundation (#211), Voice Evidence App runtime and connection (#162, #212), command authorization, Repairs, diagnostics |
| **In progress** | WP-00 (this review), WP-10 (Owner runtime procedures) — Slice 2 is PARTIAL OWNER RUNTIME PASS / OVERALL ACCEPTANCE PENDING; #226 stays open |
| **Approved but unbuilt** | Truth, Identity fusion, Operational Trust policy, Stewardship and Asset absorption (#222), Continuity, Concierge, Communication, Explainability |
| **Blocked** | WP-11, WP-12, WP-13, WP-14, WP-15, WP-20, WP-72 (Owner decisions) |
| **Unresolved** | Owner approval of the consolidated release mapping (DEC-01), Advanced Analytics definition (DEC-23), placement of V1-excluded items (DEC-22), performance targets, Explainability store physical design, automation catalog, Extended Intelligence interface acceptance, coding AI boundary, OD-97 – OD-100 |

## 2. Planning rules

- **Greenfield development baseline (Owner direction DL-197).** The approved Foundation architecture is
  the authoritative configuration baseline for development and testing. Experimental HA-DEV
  configuration and test setup may be abandoned and rebuilt. No work package migrates disposable HA-DEV
  data or builds migration tooling for it. Engineering knowledge is preserved in the repository.
  Production household data is excluded, and the Asset Intelligence production migration (#222) keeps
  its own governed plan. An HA-DEV reset still needs its own authorization
  ([ha-dev-clean-baseline.md](ha-dev-clean-baseline.md)).

1. A work package starts only when its prerequisites are complete and its decisions are recorded.
2. Foundational decisions are made before any implementation that would be expensive to reverse.
3. Interfaces that later releases depend on are defined now even when implementation waits.
4. Every work package has test obligations and Owner acceptance criteria; automated tests are never
   acceptance.

## 3. Consolidated release mapping (DEC-01; PROPOSED, not approved)

Derived in [release-reconciliation.md](release-reconciliation.md) from existing governed decisions under
the Owner's release direction of 2026-12-15: governed committed requirements without explicit deferral
are Release 1.0; Advanced Analytics and Extended Intelligence are Release 2.0; Release 3.0 holds only
governed commitments and extension points; exploratory material is not committed.

| Class | Count | Capabilities |
|---|---|---|
| **R1-FOUNDATION** | 20 | CAP-001 – 009, 011, 020, 040, 100, 110, 113, 120, 121, 131, 140, 190 |
| **R1-COMMITTED** | 34 | CAP-012, 021 – 025, 030 – 033, 041, 042, 050 – 052, 060 – 065, 070, 080 – 082, 090 – 093, 114, 122, 125, 130, 170 |
| **R2-COMMITTED** | 2 | CAP-160 Extended Intelligence; CAP-165 Advanced Analytics (undefined, GAP-29) |
| **R2-DEPENDENCY** | 1 | CAP-162 Core-side Extended Intelligence boundary (built in Release 1.0) |
| **R3-COMMITTED** | 0 | No explicit Release 3.0 commitment exists |
| **R3-EXTENSION** | 1 | CAP-153 additional Editions (DL-153) |
| **EXPLORATORY** | 1 | CAP-163 Extended Intelligence directional families (DL-131) |
| **CONFLICTING** | 1 | CAP-112 Room configuration consolidation (DEC-03) |
| **UNVERIFIED** | 3 | CAP-010 individual Place recovery; CAP-150 Home Intelligence; CAP-180 distribution split |
| **UNASSIGNED** | 5 | CAP-034, CAP-083, CAP-151, CAP-152 (excluded from V1 by DL-50, DL-80, DL-81, DL-83); CAP-161 coding AI boundary |

**Owner questions inside DEC-01:** confirm or defer the 11 capabilities the Season 1 snapshot classed
wholly or partly Post-launch or North Star (GAP-31). Asset absorption (#222) and voice identity are
Release 1.0 under the Owner default: their accepted decisions state no deferral.

## 4. Phases and work packages

The release corrections changed phase membership as follows:
- **WP-80 moved to PH-4.** The Core-side Extended Intelligence boundary is a Release 1.0 deliverable.
- **WP-83 moved to PH-2.** The General Reasoning authorization model is Release 1.0.
- **WP-91 moved to PH-2.** Runtime voice matching and plurality are Release 1.0 under DL-144 and
  DL-147.
- **WP-92 moved to PH-8.** It awaits release placement.
- **Four work packages were added:** WP-26 (Home identity), WP-33 (Evidence Packages), WP-42
  (Assessment-to-Platform) and WP-85 (Advanced Analytics definition).
- **WP-24 gains CAP-125.**

Completed implementation and Owner-acceptance evidence are unchanged. No phase is an approved
development commitment.

| Phase | Work packages | Exit criterion |
|---|---|---|
| PH-0 Governance | WP-00 blueprint review · WP-01 consolidated release roadmap approval · WP-02 performance targets | DEC-19, DEC-01, DEC-02 recorded |
| PH-1 Close Slice 2 | WP-10 procedures · WP-11 narrow nav · WP-12 environmental authority · WP-13 persistence move + HA-DEV clean baseline · WP-14 Gold reconfiguration · WP-15 Slice 2 review · WP-16 Floors | Owner Slice 2 acceptance |
| PH-2 People and Identity | WP-20 Slice 3 · WP-21 consent (#225) · WP-22 voice enrollment (#163) · WP-23 Identity fusion · WP-24 policy, grants, adaptive-behaviour boundary · WP-25 associations · WP-26 Home identity · WP-83 General Reasoning authorization · WP-91 runtime matching and plurality | Owner People acceptance |
| PH-3 Explainability | WP-30 evidence memory: 30A evaluation and App backup verification, 30B Core reconstruction and outbox, 30C optional App, 30D backup consistency and erasure (DEC-09 revision, DL-184, DL-185) · WP-31 Decision Trace library · WP-32 explanation through Assist · WP-33 Evidence Packages | Owner asks "why" and gets a governed answer |
| PH-4 Truth, automation and Release 2.0 dependency interfaces | WP-40 Truth · WP-41 automation interfaces · WP-42 Assessment-to-Platform · WP-80 Core-side Extended Intelligence boundary (IF-11) | Owner automation on a governed entity; IF-11 contract tests against a stubbed appliance |
| PH-5 Stewardship and Assets | WP-50 #222 · WP-51 adoption · WP-52 Person requirements · WP-53 obligations | Owner parity review (#155 parity rule) |
| PH-6 Concierge | WP-60 resolution · WP-61 Communication · WP-62 Continuity | Owner multi-surface run |
| PH-7 Release hardening | WP-70 Gold · WP-71 portability · WP-72 removal · WP-73 icons · WP-74 distribution (UNVERIFIED release) · WP-75 predecessor retirement · WP-76 Specialized App Standard conformance, Voice Evidence and Explainability (GAP-37) | Gold review; Owner release-status decision (standard section 11) |
| PH-8 Release 2.0 and items awaiting placement | WP-81 Extended Intelligence implementation · WP-85 Advanced Analytics definition · WP-82 Household Knowledge Provider (UNASSIGNED) · WP-84 coding AI record (UNASSIGNED) · WP-92 Home Intelligence (UNVERIFIED) | Owner 2.0 acceptance |
| PH-9 Release 3.0 extension points | WP-90 additional Editions | Extension points only |

## 5. Critical path and decision timing

**Superseded for execution (2026-12-20, DL-198).** DEC-24 is approved. The execution order, work-package
dependencies (including WP-13A and WP-30A to WP-30D), the longest dependency chain and the release gates
are now generated in [release-1-implementation-baseline.md](release-1-implementation-baseline.md)
sections 5, 6 and 10. The text below is retained as the planning history that led to them.

**Foundation-first sequence (2026-12-16, PROPOSED).** The Owner directed that the Foundation architecture
be designed against the whole product before another foundational implementation decision. The
recommended Foundation and its proposed sequence (steps F0 to F12, reusing the work packages below) are in
[foundation-architecture.md](foundation-architecture.md) sections 19 and 20. **DEC-24 (Foundation
architecture approval) now gates WP-13**, and WP-13 is proposed to cover the whole configuration layer
(`htbw.household` with its Person partition, and `htbw.trust`), not Rooms alone. The critical path below stays the
proposed order until DEC-24; it becomes final only after Owner architecture approval.

**Decision package (2026-12-16, PROPOSED).** [foundation-decision-package.md](foundation-decision-package.md)
resolves DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 for Owner decision and revises DEC-03
to two configuration Stores. It proposes **WP-13A, a Store persistence layer with no household-visible
change**, as the first bounded work package after DEC-24 and an explicit authorization: initialization
markers, the corruption cases C1 to C10, verified writes, pending follow-ups and reconciliation, all
tested in WSL, then an Owner no-change check on HA-DEV. WP-13 (moving Places out of subentries) follows
WP-13A. The critical path is not finalized before DEC-24.

**Requirements-driven plan (2026-12-16, DL-181).** The Release 1.0 planning baseline is now numbered:
1,940 Release 1.0 requirements across 56 features (R1-COMMITTED, R1-FOUNDATION and the R2-DEPENDENCY interfaces), each with its work package
([requirements-baseline.md](requirements-baseline.md) section 11 lists every work package in phase
order with the requirements its features carry, its decisions and its status). Two work packages were
added: **WP-03** (requirement-level test traceability; PH-0) and **WP-17** (Foundation contract
conformance, CAP-013; PH-1). The critical path below is unchanged by the baseline; the baseline adds two
release-gate findings to the end of it:
- **Gold for Release 1.0 is not yet evidenced.** 13 Quality Scale rules are exempt only while BehavesWell
  creates no entities or devices, and the Release 1.0 Asset Device (CAP-060, WP-50) and automation
  interfaces (CAP-122, WP-41) end that exemption; 2 more need re-assessment and `reconfiguration-flow`
  is at risk until DEC-03 and WP-14 (requirements-baseline.md section 7). WP-70 must close all 16.
- **Requirement-level verification is minimal.** 9 of 2,004 requirements have a requirement-level test
  link. WP-03 makes tests name the requirements they verify, so later Owner acceptance can be judged per
  requirement.

**Critical path to Release 1.0 (proposed):** DEC-03 (with DEC-04, DEC-05) → WP-13 with DEC-16 →
WP-14 (DEC-07) and WP-11, WP-12 (DEC-15, DEC-13) → **WP-15 Slice 2 review** → WP-20 (DEC-08) → WP-21 →
WP-23 → WP-24 → WP-60 → WP-61 → WP-70 / WP-72 → Owner release-status decision.

In parallel: WP-30 (DEC-09) → WP-31 → WP-40 → WP-41 / WP-42 / WP-80, joining at WP-50 and WP-60.
WP-31 (Decision Trace) remains the most-shared prerequisite: WP-32, WP-40, WP-50, WP-60, WP-71 and
WP-80 depend on it.

**What the release correction changed:**
- **Release 1.0 is larger.** It now holds 54 capabilities against the first draft's 33. Asset
  absorption (PH-5), voice identity (WP-22, WP-91) and Evidence Packages are on the Release 1.0 path.
  PH-5 is therefore no longer "safe to defer" past Release 1.0; it is deferrable only within it,
  behind PH-1 and PH-3.
- **DEC-01 leaves the critical path.** PH-1 is authorized under #226 regardless. DEC-01 must precede
  PH-2 commitments and any release-status advance.
- **DEC-23 joins the decision path.** If Advanced Analytics needs Release 1.0 interfaces, they must be
  known before WP-30 and WP-40 design.
- **WP-80 is a Release 1.0 deliverable.** It sits in PH-4 and needs DEC-10.

| Dependency | Blocks | Timing | Rationale |
|---|---|---|---|
| Core persistence (DEC-03) | Slice 2, People storage (DEC-08), removal, recovery, Gold reconfiguration | **FOUNDATIONAL DECISION NOW** | Every later extension follows the same storage pattern; changing it later means a second migration |
| Open release placements (DEC-01, narrowed by DL-181) | Placement of the 9 CONFLICTING, UNVERIFIED and UNASSIGNED features only | **FOUNDATIONAL DECISION NOW**, off the PH-1 critical path | DL-181 made the Release 1.0 default the governing planning baseline; what remains is the open items |
| Advanced Analytics definition (DEC-23) | Release 1.0 interface design for analytics, if any | **INTERFACE NOW, IMPLEMENTATION LATER** | Release 1.0 interfaces may need rework if found later |
| Identity and authorization (WP-23, WP-24, WP-83) | Communication, Concierge, Extended Intelligence, Person requirements | **IMPLEMENTATION NOW** (after Slice 3) | Every personal action depends on it |
| Evidence and correlation contract (DL-104 IDs, Explainability Record shape) | All explainable capabilities, Release 2.0 | **INTERFACE NOW, IMPLEMENTATION LATER** | Retrofitting correlation IDs is a refactor of every feature |
| Explainability storage (DEC-09) | WP-30, then WP-31 durability | **INTERFACE NOW, IMPLEMENTATION LATER** | WP-30A measures SQLite in the optional App against the proposed thresholds and verifies the App backup lifecycle before data is written; no live database on network storage (DL-184); Core reconstruction needs no App (DL-185) |
| Communication lifecycle | Concierge, Stewardship obligations | **SAFE TO DEFER** past PH-5, within Release 1.0 | Accepted decisions already fix the model |
| Automation interfaces (DEC-12) | Asset At Risk, Room status | **INTERFACE NOW, IMPLEMENTATION LATER** | Entity IDs become household contracts once exposed |
| Asset absorption (WP-50/51) | Retirement of the predecessor | **Within Release 1.0**, behind PH-1 and PH-3 | Predecessor keeps running (DL-110); OD-98/OD-99 open |
| Extended Intelligence boundary (DEC-10, DEC-11) | Release 2.0 | **INTERFACE NOW (Release 1.0), IMPLEMENTATION LATER (Release 2.0)** | Core must not grow assumptions the appliance contradicts |
| Performance targets (DEC-02) | Acceptance of voice and control features | **FOUNDATIONAL DECISION NOW** | Unmeasurable otherwise |

No circular dependency exists among work packages (validated by
`scripts/blueprint/blueprint.py validate`).

## 6. Release readiness model

Seven statuses are kept separate; none implies another. Counts are across all 68 capabilities at
`1833813`, with Release 1.0 (54) in brackets:

| Status | yes | partial | no |
|---|---|---|---|
| Architecturally defined | 48 (46) | 16 (7) | 4 (1) |
| Owner approved (accepted decisions) | 48 (45) | 13 (8) | 7 (1) |
| Implemented | 14 (14) | 5 (5) | 49 (35) |
| Automated verified | 15 (15) | 4 (4) | 49 (35) |
| HA-DEV runtime verified | 4 (4) | 13 (13) | 51 (37) |
| Owner accepted | 2 (2) | 10 (10) | 56 (42) |
| Release ready | 0 (0) | 0 (0) | 68 (54) |

**Release 1.0 status:**
- 14 capabilities are implemented, 5 are partially implemented and 35 are not started.
- 2 are Owner accepted: CAP-009 (P-09) and CAP-110 (Slice 1), each with its evidence recorded in
  `owner_acceptance_evidence`.
- The one Release 1.0 capability neither defined nor approved is CAP-190 (performance targets, GAP-04).

**Issue #226 is not complete; Slice 2 is not accepted.**

## 7. Verification and acceptance plan (Deliverable 9)

| Level | Mechanism | Evidence | Runs where |
|---|---|---|---|
| Static | Ruff check and format, strict mypy | CI and Windows gate | Windows, CI |
| Unit and integration | Official HA pytest harness (`tests/`); App pytest; Node tests (`tests/frontend`) | CI | WSL2, CI |
| Contract | Stubbed App (exists), stubbed appliance (WP-80), Store migration fixtures | CI | WSL2, CI |
| Distribution | HACS action, hassfest | Validate workflow | CI |
| Architecture traceability | `scripts/blueprint/blueprint.py validate` (report-only) | Report in checkpoint | Windows |
| Performance | Methods in master-architecture.md section 16 once DEC-02 sets targets | Measurement record | HA-DEV, Owner |
| Security and privacy | Authorization tests (non-admin, self, proxy fails closed); diagnostics redaction; disclosure tests | CI | WSL2 |
| Runtime | HA-DEV deployment via `deploy-to-ha.ps1` | Owner observations | HA-DEV, Owner only |
| Owner acceptance | Recorded Owner statement per gate | Ledger note | Owner |

Each work package's `tests` and `acceptance` fields in the register are its obligations. Gold
evidence is re-assessed whenever a package introduces entities, devices or actions (section 21 of
the master architecture).

**Music acceptance evidence (DL-183, 2026-12-19).** Music Assistant MCP adds **no Release 1.0
implementation dependency and no work package**. Core uses the native Home Assistant Music Assistant
integration, and WP-60 (Concierge) and WP-62 (Continuity) are unchanged. When those packages are
authorized, and not before, their HA-DEV runtime evidence includes:
- native playback and music discovery through the Music Assistant actions;
- queue transfer (`music_assistant.transfer_queue`): position preservation, playback continuity,
  transfer between players and involving speaker groups, interrupted transfers;
- player grouping and player unavailability;
- Sonos announcements: duck versus pause and resume, and announcement interruption;
- Person-scoped preferences and Person-specific continuity;
- Room-scoped settings (last song and genre, music, duck and TTS volume);
- competing household experiences and conflict resolution;
- end-to-end latency (an acceptance criterion; targets per DEC-02);
- failure recovery.

The Production pause, duck, TTS and resume scripts are reference behaviour. They are not implemented
Core functionality. Detail: [../architecture/music-assistant-mcp-impact-assessment.md](../architecture/music-assistant-mcp-impact-assessment.md)
sections 0, 9, 10 and 19.

## 8. Staged traceability enforcement (proposal, DEC-19)

| Stage | Behavior | Trigger |
|---|---|---|
| 1 (now) | Report-only validator run by agents before blueprint commits; no CI gate | This assignment |
| 2 | Structural errors (`--strict`) block only changes to `docs/blueprint/` | Owner approval |
| 3 | New work packages must reference capabilities and tests; new code files must appear in `code-map.json` | Owner approval after Release 1.0 scope |
| 4 | Full coverage enforced in CI | Owner approval |

No blocking CI gate is enabled by this assignment.

## 9. Release 2.0 dependencies and Release 3.0 extension boundaries (Deliverable 13)

**Release 2.0 Extended Intelligence needs these from Release 1.0** (CAP-162, R2-DEPENDENCY):
- DL-104 correlation IDs in every Explainability Record;
- Identity Assertion and Operational Trust decisions for Person and purpose;
- the General Reasoning authorization model (DL-93; OD-100 for Room scope);
- Concierge request coordination;
- Person external-resource associations (DL-139) for source scope;
- an accepted IF-11 contract with version, timeout, failure vocabulary and revocation;
- DL-41 `unavailable` handling.

None of these requires Extended Intelligence to exist first. Its knowledge store never moves into
Core.

**Music Assistant MCP (DL-183).** This is a Release 2.0 research opportunity, explored when Extended
Intelligence development begins. It is not an approved dependency, not an implementation commitment
and not a Release 1.0 blocker. The transport is not selected, and IF-11 needs no change for it
(GAP-23).

**Release 2.0 Advanced Analytics:** no Release 1.0 dependency can be derived until it is defined
(GAP-29, DEC-23). Historical Truth and Explainability Record access are candidates only (UNVERIFIED).

**Release 3.0:** no explicit commitment exists. Stable extension points:

| Extension point | Governed basis | Stable contract to keep |
|---|---|---|
| Additional Editions (Layer 0 platforms) | DL-153; DL-20 | Core never depends on Home Assistant beyond the Layer 0 interfaces listed in interfaces.json |
| Per-capability execution host | DL-50 (already used in Release 1.0 by the Voice Evidence App) | Execution host declaration |
| Versioned interfaces | interfaces.json; IF-11 versioning requirement | Version fields and refusal of unknown major versions |

The first draft listed North Star identity, Home Intelligence hosting, learned suggestions, Evidence
Packages and Preservation Holds as Release 3.0 extension points. On review:
- **Release 1.0 under accepted decisions:** runtime matching and plurality (DL-147), Evidence Packages
  (DL-135), Preservation Holds (DL-132, inside CAP-092) and learned suggestions (DL-21, DL-123,
  governed by CAP-023 and CAP-125).
- **UNVERIFIED:** Home Intelligence (DEC-22).

## 10. Issue and milestone governance

**Recommendation (not executed):** create one architecture issue, *"BehavesWell Master Architecture &
Development Blueprint — Owner review"*, to carry WP-00 and the DEC sequence, and one milestone per
approved phase **after** the Owner approves the plan. No implementation issues are created now.

**Open issues outside the product development sequence** (governance and publication work, tracked as
execution records, not work packages): #158 portfolio operational refinement register (planning
input), #176 Home Architecture Workbook governance, #178 monthly Home Assistant release review
(standing), #180 Season 1 public-contract alignment, #213 External Storage walkthrough screenshots
(part of WP-70), #224 engineering-agent Production access.
