# BehavesWell Development Dependency Plan (Deliverables 3, 7, 9 and 13)

> **Document status: Operational — PROPOSED development plan, not Owner-approved.**
> The sequence is dependency-driven, not issue-number order. No implementation issue is created from
> it until the Owner approves the plan (directive §48). GitHub issues remain execution records.
> Index: [README.md](README.md). Version 0.1.0-proposed, 2026-12-15.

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
| **Unresolved** | Release scope, performance targets, Explainability store physical design, automation catalog, Extended Intelligence interface, coding AI boundary, OD-97 – OD-100 |

## 2. Planning rules

1. A work package starts only when its prerequisites are complete and its decisions are recorded.
2. Foundational decisions are made before any implementation that would be expensive to reverse.
3. Interfaces that later releases depend on are defined now even when implementation waits.
4. Every work package has test obligations and Owner acceptance criteria; automated tests are never
   acceptance.

## 3. Proposed release mapping (DEC-01; nothing here is approved)

The repository defines no Releases 1.0, 2.0 or 3.0 (GAP-01). The proposal uses the season-1
baseline's own principle — *"Day-1 is what makes the home explainable, safe, and honest. Post-launch is
what makes it helpful. North Star is what makes it anticipatory."* — plus the Owner's statement that
Extended Intelligence is Release 2.0.

| Proposed release | Content | Capabilities (register `release_candidate`) |
|---|---|---|
| **1.0 FOUNDATION** | Native subjects, commissioning, persistence boundary, recovery, External Storage, app shell, diagnostics, Repairs, removal, iconography | 19 capabilities |
| **1.0 REQUIRED** | Explainable, safe and honest home: consent, Identity Assertion, policy and disclosure, Truth Facts and history, Decision Trace and Explainability Record, explanation through Assist, Concierge command resolution, Communication and Delivery Surfaces, automation interfaces, Gold evidence, performance targets | 14 capabilities |
| **Post-launch (unassigned)** | Voice enrollment and App runtime as an evidence family, preferences, restoration and Follow-Me | 4 capabilities |
| **2.0 REQUIRED** | Extended Intelligence (Owner directive); General Reasoning authorization (coupled) | 2 capabilities |
| **3.0 EXTENSION** | North Star identity (runtime matching, plurality), Home Intelligence hosting, further Editions | 2 capabilities + WP-90 |
| **UNRESOLVED / UNASSIGNED** | Assets and adoption, obligations, custody, occupancy, Person associations, Person Environmental Requirements, portability, coding AI, Floors, distribution split, individual Place recovery | 15 capabilities |

**Owner question inside DEC-01:** whether Asset absorption (#222) and voice identity are Release 1.0.
The season-1 baseline classifies voice as Post-launch; Asset absorption has no release class anywhere.

## 4. Phases and work packages

| Phase | Work packages | Exit criterion |
|---|---|---|
| PH-0 Governance | WP-00 blueprint review · WP-01 release scope · WP-02 performance targets | DEC-19, DEC-01, DEC-02 recorded |
| PH-1 Close Slice 2 | WP-10 procedures · WP-11 narrow nav · WP-12 environmental authority · WP-13 persistence move + HA-DEV clean baseline · WP-14 Gold reconfiguration · WP-15 Slice 2 review · WP-16 Floors | Owner Slice 2 acceptance |
| PH-2 People and Identity | WP-20 Slice 3 · WP-21 consent (#225) · WP-22 voice enrollment (#163) · WP-23 Identity fusion · WP-24 policy and grants · WP-25 associations | Owner People acceptance |
| PH-3 Explainability | WP-30 store evaluation and build · WP-31 Decision Trace library · WP-32 explanation through Assist | Owner asks "why" and gets a governed answer |
| PH-4 Truth and automation | WP-40 Truth · WP-41 automation interfaces | Owner automation on a governed entity |
| PH-5 Stewardship and Assets | WP-50 #222 · WP-51 adoption · WP-52 Person requirements · WP-53 obligations | Owner parity review (#155 parity rule) |
| PH-6 Concierge | WP-60 resolution · WP-61 Communication · WP-62 Continuity | Owner multi-surface run |
| PH-7 Release hardening | WP-70 Gold · WP-71 portability · WP-72 removal · WP-73 icons · WP-74 distribution · WP-75 predecessor retirement | Gold review; release decision |
| PH-8 Release 2.0 | WP-80 IF-11 · WP-81 implementation · WP-82 ingestion · WP-83 OD-100 · WP-84 coding AI record | Owner 2.0 acceptance |
| PH-9 Release 3.0 | WP-90 Editions · WP-91 North Star identity · WP-92 Home Intelligence | Extension points only |

## 5. Critical path and decision timing

**Critical path to Release 1.0 (proposed):** WP-00 → DEC-01/DEC-03 → WP-13 → WP-15 → WP-20 → WP-21 →
WP-23 → WP-24 → WP-60 → WP-61 → WP-70/WP-72 → release decision; in parallel WP-30 → WP-31 → WP-40 →
WP-41, joining at WP-60. WP-31 (Decision Trace) is the most-shared prerequisite: WP-32, WP-40, WP-50,
WP-60, WP-71 and WP-80 all depend on it.

| Dependency | Blocks | Timing | Rationale |
|---|---|---|---|
| Core persistence (DEC-03) | Slice 2, People storage (DEC-08), removal, recovery, Gold reconfiguration | **FOUNDATIONAL DECISION NOW** | Every later extension follows the same storage pattern; changing it later means a second migration |
| Release scope (DEC-01) | Prioritization of everything | **FOUNDATIONAL DECISION NOW** | Gate criterion 1 needs a governed scope |
| Identity and authorization (WP-23, WP-24) | Communication, Concierge, Extended Intelligence, Person requirements | **IMPLEMENTATION NOW** (after Slice 3) | Every personal action depends on it |
| Evidence and correlation contract (DL-104 IDs, Explainability Record shape) | All explainable capabilities, Release 2.0 | **INTERFACE NOW, IMPLEMENTATION LATER** | Retrofitting correlation IDs is a refactor of every feature |
| Explainability storage (DEC-09) | WP-31 durability | **INTERFACE NOW, IMPLEMENTATION LATER** | Evaluate GAP-03 before writing data |
| Communication lifecycle | Concierge, Stewardship obligations | **SAFE TO DEFER** past PH-5 | Accepted decisions already fix the model |
| Automation interfaces (DEC-12) | Asset At Risk, Room status | **INTERFACE NOW, IMPLEMENTATION LATER** | Entity IDs become household contracts once exposed |
| Asset absorption (WP-50/51) | Retirement of the predecessor | **SAFE TO DEFER** behind PH-1 and PH-3 | Predecessor keeps running (DL-110); OD-98/OD-99 open |
| Extended Intelligence boundary (DEC-10, DEC-11) | Release 2.0 | **INTERFACE NOW, IMPLEMENTATION LATER** | Core must not grow assumptions the appliance contradicts |
| Performance targets (DEC-02) | Acceptance of voice and control features | **FOUNDATIONAL DECISION NOW** | Unmeasurable otherwise |

No circular dependency exists among work packages (validated by
`scripts/blueprint/blueprint.py validate`).

## 6. Release readiness model

Seven statuses are kept separate; none implies another. Counts across all 56 capabilities at
`4b82dfb`:

| Status | yes | partial | no |
|---|---|---|---|
| Architecturally defined | 42 | 11 | 3 |
| Owner approved (accepted decisions) | 41 | 10 | 5 |
| Implemented | 14 | 5 | 37 |
| Automated verified | 15 | 4 | 37 |
| HA-DEV runtime verified | 4 | 13 | 39 |
| Owner accepted | 2 | 10 | 44 |
| Release ready | 0 | 0 | 56 |

For the 33 capabilities proposed for Release 1.0: 13 implemented, 4 partially implemented, 16 not
started; 2 Owner accepted (CAP-009 P-09, CAP-110 Slice 1). **Issue #226 is not complete; Slice 2 is
not accepted.**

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

## 8. Staged traceability enforcement (proposal, DEC-19)

| Stage | Behavior | Trigger |
|---|---|---|
| 1 (now) | Report-only validator run by agents before blueprint commits; no CI gate | This assignment |
| 2 | Structural errors (`--strict`) block only changes to `docs/blueprint/` | Owner approval |
| 3 | New work packages must reference capabilities and tests; new code files must appear in `code-map.json` | Owner approval after Release 1.0 scope |
| 4 | Full coverage enforced in CI | Owner approval |

No blocking CI gate is enabled by this assignment.

## 9. Release 2.0 dependencies and Release 3.0 extension boundaries (Deliverable 13)

**Release 2.0 (Extended Intelligence) needs from Release 1.0:** DL-104 correlation IDs in every
Explainability Record; Identity Assertion and Operational Trust decisions for Person and purpose;
Concierge request coordination; Person external-resource associations (DL-139) for source scope; an
accepted IF-11 contract with version, timeout, failure vocabulary and revocation; OD-100 resolved.
None of these requires Extended Intelligence to exist first.

**Release 3.0 stable extension points (no speculative implementation):**

| Extension point | Governed basis | Stable contract to keep |
|---|---|---|
| Additional Editions (Layer 0 platforms) | Edition model (DL-153 ADR §6) | Core never depends on Home Assistant beyond Layer 0 interfaces listed in interfaces.json |
| North Star identity (plurality, conversation-active evidence) | DL-147; #164 – #167 | Identity Assertion shape; ordinal results from the App |
| Home Intelligence hosting | DL-86; #190 | Execution host declaration (DL-50) |
| Learned suggestions | DL-21, DL-123 | Suggestion is a Communication, never an autonomous policy |
| Evidence Packages, Preservation Holds | DL-132, DL-134 | Explainability Record references |

## 10. Issue and milestone governance

**Recommendation (not executed):** create one architecture issue, *"BehavesWell Master Architecture &
Development Blueprint — Owner review"*, to carry WP-00 and the DEC sequence, and one milestone per
approved phase **after** the Owner approves the plan. No implementation issues are created now.

**Open issues outside the product development sequence** (governance and publication work, tracked as
execution records, not work packages): #158 portfolio operational refinement register (planning
input), #176 Home Architecture Workbook governance, #178 monthly Home Assistant release review
(standing), #180 Season 1 public-contract alignment, #213 External Storage walkthrough screenshots
(part of WP-70), #224 engineering-agent Production access.
