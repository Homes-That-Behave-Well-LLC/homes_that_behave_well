# Owner Decision Package

> **Document status: Operational — PROPOSED, not Owner-approved.** The decisions the BehavesWell
> Master Blueprint needs from the Owner, with evidence, alternatives and a recommended sequence
> (Owner directive *Correct Release Classification* 2026-12-15, Issue #226, sections 13 – 15). Every
> recommendation here is a recommendation, not a decision. Nothing is recorded as decided until the
> Owner decides it. The [decision ledger](../governance/decision-ledger.md) prevails. Index:
> [README.md](README.md). Version 0.2.0-proposed, 2026-12-15.

Register: [owner-decisions.json](registers/owner-decisions.json). Decision identifiers are stable;
number 14 in the DEC series is not assigned.

---

## 1. Priority assessment of the first draft's order (Deliverable H)

The first draft recommended starting with DEC-19, DEC-21, DEC-01, DEC-03 and DEC-16. On examination,
that order put governance and terminology confirmations ahead of the decisions that block work:

| First-draft position | Decision | Assessment | New position |
|---|---|---|---|
| 1 | DEC-19 blueprint as development map | Blocks nothing. Phase 1 work is already authorized under #226, and the blueprint stays an Operational map either way | 12 |
| 2 | DEC-21 terminology | Blocks nothing until Phase 4 names entities and Phase 5 names Asset risk outputs. The evidence (section 2) supports keeping the governed terms, so the decision is low-risk but not urgent | 13 |
| 3 | DEC-01 release roadmap | After the Owner's release direction, DEC-01 is approval of a derived mapping, not a definition. Phase 1 is Release 1.0 foundation under #226 whatever DEC-01 says. It is needed before Phase 2 commitments and any release-status advance | 10 |
| 4 | DEC-03 Room persistence | Blocks WP-13, and therefore the Slice 2 review (WP-15), People Slice 3 and every later phase. **The true first decision** | 1 |
| 5 | DEC-16 HA-DEV clean baseline | Depends on DEC-03 | 4 |

**Recommended sequence (justified by critical-path impact):**
1. **DEC-03**, then DEC-05 and DEC-04, which are decided with it. These set the storage pattern every
   later extension reuses.
2. **DEC-16**, which lets the persistence move be verified on a clean HA-DEV baseline.
3. **DEC-13, DEC-15 and DEC-07.** These are the other blockers of the Slice 2 review.
4. **DEC-06.**
5. **DEC-08**, before People Slice 3.
6. **DEC-01 and DEC-23.** These fix the Release 1.0 scope and reveal any Release 1.0 interfaces
   Advanced Analytics needs, before Phase 3 and Phase 4 design.
7. **DEC-19 and DEC-21.**
8. Phase-entry decisions in phase order: **DEC-09** (before WP-30), **DEC-02**, **DEC-10** (before
   WP-80), **DEC-12** (before WP-41) and **DEC-20** (before WP-52).
9. **DEC-22, DEC-11, DEC-17 and DEC-18.** None of these is on the Release 1.0 critical path.

---

## 2. Terminology findings: GAP-02 ("health") (Deliverable I)

**Source decision.** The source decision is DL-61, read in full; quoted here:
- "A Room has no intrinsic universal health state."
- "no asset-health or room-health scale is invented".
- "Room Health, Room Confidence, and People Health are rejected as authoritative terms".
- "HTBW invents and validates no clinical or medical threshold".
- "Every Person, Pet, and Asset subject in a Room is evaluated independently — never averaged, never
  ranked, never merged into one verdict".
- "Room Environmental Status is a non-authoritative dashboard projection".

**What each term represents:**

| Term | Represents | Governed construct |
|---|---|---|
| Room Health | **Historical predecessor terminology** for several separate responsibilities, plus one **rejected concept** (an aggregate verdict) | Room Environment Facts (Truth); Environmental Coverage and Configuration Completeness (Foundation, non-collapsible); Environmental Stewardship Summary; Room Environmental Status (projection) |
| People Health | Predecessor terminology; the "health" framing is rejected | Person Environmental Requirements, evaluated per requirement by Stewardship while presence places the Person in the Room |
| Asset Health | **Not an Asset Intelligence construct**: `asset_intelligence` 9309771 has no "Asset Health". It has the asset **At Risk** evaluation and a room `human_health` evaluation with built-in MVP thresholds (`evaluation.py`, `DEFAULT_HUMAN_HEALTH_PROFILE`) | At Risk evaluation (CAP-061, OD-98); Stewardship obligation vocabulary; no asset-health scale |

These are **different responsibilities**: Truth, Foundation and Stewardship each own one, and the
status is a projection. They are not lifecycle stages or delivery mechanisms, and there are no
competing current definitions: the ledger rejects the aggregate term outright. asset_intelligence#12
already dropped the "room health" and "people health" assumptions when it closed. The room
`human_health` thresholds conflict with DL-61 and are not adopted (GAP-11).

**Proposed resolution:** keep the governed terms. In the Asset Intelligence migration, the directive's
"Asset Health" maps to the At Risk evaluation. Adopting any "Health" term needs an Owner-approved
amendment of DL-61 (DEC-21). No terminology was changed.

---

## 3. Terminology findings: GAP-13 ("message", "notification") (Deliverable J)

**Source decisions:**
- **DL-28:** "A Communication is never defined as a notification, push message, announcement, or
  indicator". Its Supersedes column lists "*Notification* and *Message* as HTBW domain terms".
- **DL-101:** "Notification and Message are formally superseded as HTBW-owned domain terms … it does
  not mean the literal character sequence may never appear". The words remain legitimate for "Home
  Assistant platform vocabulary for *Notification* (`notify`, `persistent_notification` …)" and for
  "externally-owned provider content/fields for *Message*".
- **Future-author rule (DL-101):** "use Communication for the HTBW domain object, Delivery/Delivery
  Attempt for the act of conveying".

**What the terms represent:**
- **Communication** is the domain object.
- **Delivery and Delivery Attempt** are the lifecycle of conveying it.
- **Notification and Message** remain only as Home Assistant platform vocabulary (`notify`, a
  **delivery mechanism**) or as external provider content.

There are no conflicting current definitions. The directive's "messaging" is historical and
colloquial wording for Communication plus delivery.

**Proposed resolution:** keep the governed terms; no rename (DEC-21).

---

## 4. Explainability storage: evidence for DEC-09 (Deliverable K)

No database engine is selected here, and no storage change is made.

| Question | Evidence |
|---|---|
| Approved requirements | DL-129: write-time assembly; Connected Storage is the authoritative location. Where Connected Storage is absent, durable trace persistence is `unavailable` and "this never stops the underlying governed action, non-action, suppression, or refusal". After an outage, Explainability records an honest coverage-gap record, "never fabricated traces". DL-137: "exactly one durable Explainability repository"; two origins; one household-configured retention policy; Tombstone on expiry |
| Proposed technology | DL-137: "SQLite is established as the default persistence technology for the Explainability repository, following Home Assistant's own verified Recorder-uses-SQLite precedent". It is a separate database, never the Recorder's. DL-151 keeps it as "its own sole, non-precedential exception" to the Storage-helper default |
| Physical storage assumption | Connected Storage is Home Assistant's network storage (NFS or CIFS, Home Assistant OS 10.2 or later), and DL-151 makes a **Share-usage** connection the default ([connected-storage.md](../architecture/connected-storage.md)). The Recorder precedent is a database in the host's configuration directory, not on a network share. **The precedent and the placement differ** |
| Transactional durability | SQLite's documentation warns that its locks are "known to operate incorrectly for some network filesystems" and advises a client/server database or same-host access ([SQLite over a network](https://www.sqlite.org/useovernet.html)). No accepted decision assesses durability on the share (GAP-03) |
| Offline behaviour | Specified by DL-129: capture is `unavailable`, actions proceed, and a gap record follows recovery. Option (b) in master-architecture.md section 8 would capture locally instead, which amends the location |
| Recovery | DL-129 gap records; connected-storage.md "unavailable / lost-after-creation" rules; no competing recovery model |
| Retention | DL-137: the retention value is household configuration (DL-47), with Tombstones; DL-47 and DL-132 floors and holds apply |
| Backup | DL-137: Connected Storage backup "must be deliberately configured and verified by the household … never assumed" (GAP-18) |
| Extended Intelligence dependencies | The appliance never reads the database; Core passes DL-104 correlation identifiers through IF-11 and records results in the Explainability Record (CAP-162) |

**What the evaluation must produce before WP-30:**
- a locking and power-loss test of option (a) against the household's actual network share;
- the journal mode it would use;
- the measured write latency against DEC-02 targets;
- a backup and restore drill;
- a statement of which ledger entries any alternative would amend.

---

## 5. Decisions (generated from the register)

Each entry gives the title, governing requirement, alternatives, recommendation, dependencies, release
impact, consequence of deferral, critical-path impact and the exact Owner approval required.

### 1. DEC-03 — Room configuration persistence (review D1-D3)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-08
- **Governing requirement:** DL-151 placement row (Room / Merged-Room configuration -> Config Subentry); #162 Owner decision B; DL-179 snapshot design; ledger note recording the Owner's target of integration-owned storage (review Part XXV)
- **Alternatives:** A: keep config subentries and accept Home Assistant's visible Rename and Delete actions; B: integration-owned Store with native objects unchanged (amends DL-151, #162 B, DL-179); C: hybrid (subentries as index, Store as content)
- **Recommendation:** B, as the only option that meets the Owner's target without an unsupported Home Assistant dependency; requires an explicit DL-175 deviation record for the Store placement
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-003, CAP-004, CAP-009, CAP-112)
- **Consequence of deferral:** WP-13 stays blocked, so the formal Slice 2 review (WP-15), People Slice 3 and every later phase wait
- **Critical-path impact:** On the critical path: first decision
- **Exact Owner approval required:** Approve Option A, B or C, and approve the amendments of DL-151, #162 decision B and DL-179 that the chosen option needs

### 2. DEC-05 — Individual Place recovery (review D5)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-09
- **Governing requirement:** DL-179 section 5 (M-5 direction) and Not authorized list
- **Alternatives:** Write the bounded requirement now and place it in Release 1.0; Decide with DEC-03: Option B may remove the native deletion path that creates the risk; Defer explicitly
- **Recommendation:** Decide together with DEC-03
- **Dependencies:** DEC-03
- **Release impact:** CAP-010 is UNVERIFIED until decided
- **Consequence of deferral:** Individual Places stay unprotected against native subentry deletion while subentries hold them
- **Critical-path impact:** Not blocking if decided with DEC-03
- **Exact Owner approval required:** Approve the bounded requirement and its release, or record that DEC-03 makes it unnecessary

### 3. DEC-04 — Removal semantics (extends review D4)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-10
- **Governing requirement:** DL-45, DL-47, DL-92, DL-132, DL-136, DL-179 M-6
- **Alternatives:** Remove active configuration, projections and recovery records; keep governed history under DL-47 and DL-132 with erasure through DL-136; Remove everything on Integration removal; Keep everything
- **Recommendation:** The first alternative
- **Dependencies:** DEC-03
- **Release impact:** Release 1.0 Gold evidence (CAP-131)
- **Consequence of deferral:** WP-72 stays blocked; Gold removal evidence incomplete
- **Critical-path impact:** Shapes WP-13; decide with DEC-03
- **Exact Owner approval required:** Approve the removal contract in master-architecture.md section 13

### 4. DEC-16 — HA-DEV clean baseline scope and execution authorization

- **Timing:** IMPLEMENTATION NOW · **Gaps:** GAP-15
- **Governing requirement:** Owner statement 2026-12-15 (directive section 29); #224 (Production read-only)
- **Alternatives:** Authorize ha-dev-clean-baseline.md after DEC-03; Keep the lossless migration for every installation
- **Recommendation:** Confirm HA-DEV is the only installation holding Room configuration; authorize the plan after DEC-03
- **Dependencies:** DEC-03
- **Release impact:** None directly
- **Consequence of deferral:** WP-13 cannot be runtime-verified on a clean baseline
- **Critical-path impact:** Follows DEC-03 on the critical path
- **Exact Owner approval required:** Confirm the installation scope and authorize executing the plan

### 5. DEC-13 — Environmental authority (review sections 59.1-59.5) and P-06/P-07

- **Timing:** IMPLEMENTATION NOW · **Gaps:** GAP-26
- **Governing requirement:** DL-62, DL-157, DL-168, DL-171
- **Alternatives:** As set out in the review sections 59.1-59.5
- **Recommendation:** Decide before the Slice 2 review
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-008)
- **Consequence of deferral:** WP-12 stays blocked, so WP-15 does
- **Critical-path impact:** On the critical path (WP-12 -> WP-15)
- **Exact Owner approval required:** Decide each review item 59.1-59.5

### 6. DEC-15 — Authorize the bounded narrow-screen navigation fix (review section 190)

- **Timing:** IMPLEMENTATION NOW · **Gaps:** GAP-21
- **Governing requirement:** #226; DL-172
- **Alternatives:** Authorize the bounded fix; Accept the overflow as a known limitation
- **Recommendation:** Authorize
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-110)
- **Consequence of deferral:** WP-11 stays blocked, so WP-15 does
- **Critical-path impact:** On the critical path (WP-11 -> WP-15)
- **Exact Owner approval required:** Authorize the fix described in review section 190

### 7. DEC-07 — Gold reconfiguration-flow evidence (review D7)

- **Timing:** IMPLEMENTATION NOW · **Gaps:** GAP-22
- **Governing requirement:** DL-155; distribution and quality standard section 6.1
- **Alternatives:** Record an exemption with rationale; Build a reconfigure flow
- **Recommendation:** Exemption, evidenced against the official rule
- **Dependencies:** DEC-03
- **Release impact:** Release 1.0 Gold gate (CAP-140)
- **Consequence of deferral:** WP-14 stays blocked, so WP-15 does
- **Critical-path impact:** On the critical path after DEC-03
- **Exact Owner approval required:** Approve the exemption or require the flow

### 8. DEC-06 — Keep the Add hub (review D6)

- **Timing:** IMPLEMENTATION NOW · **Gaps:** none
- **Governing requirement:** #226; DL-172
- **Alternatives:** Keep; Remove
- **Recommendation:** Keep
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-110)
- **Consequence of deferral:** Slice 2 review leaves one UI question open
- **Critical-path impact:** Minor; part of the Slice 2 review
- **Exact Owner approval required:** Keep or remove the Add hub

### 9. DEC-08 — People extensions use governed storage, never visible subentries (review D8)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** none
- **Governing requirement:** DL-151; DL-179 section 9 (future People direction)
- **Alternatives:** Governed storage; Config subentries
- **Recommendation:** Approve governed storage, consistent with DEC-03
- **Dependencies:** DEC-03
- **Release impact:** Release 1.0 foundation (CAP-020, CAP-021)
- **Consequence of deferral:** People Slice 3 design cannot start
- **Critical-path impact:** Before WP-20
- **Exact Owner approval required:** Approve the People extension placement

### 10. DEC-01 — Approve the consolidated release roadmap derived from existing governed decisions

> **Narrowed 2026-12-16 (DL-181).** The Owner recorded the Release 1.0 default as the governing planning
> baseline and directed that existing committed requirements are not reclassified. What remains of DEC-01
> is placing the open-release features: CAP-112 (CONFLICTING); CAP-010, CAP-150 and CAP-180
> (UNVERIFIED); CAP-034, CAP-083, CAP-151, CAP-152 and CAP-161 (UNASSIGNED; DEC-22 covers the four V1
> exclusions). The analysis below is retained as history.

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-01, GAP-14, GAP-31
- **Governing requirement:** Owner release direction 2026-12-15; DL-50, DL-80, DL-81, DL-83, DL-131, DL-153, DL-155; distribution and quality standard sections 6 and 11; #210
- **Alternatives:** Approve the mapping in release-reconciliation.md as recorded; Approve with named deferrals (for example items the Season 1 snapshot called Post-launch, GAP-31); Reject and supply a different consolidation
- **Recommendation:** Approve the mapping, deciding the 11 GAP-31 items explicitly; it does not reopen any existing commitment
- **Dependencies:** none
- **Release impact:** Fixes the Release 1.0 baseline (54 capabilities as proposed)
- **Consequence of deferral:** Planning continues on the PROPOSED mapping; release readiness cannot be assessed against an approved scope
- **Critical-path impact:** Not blocking PH-1 (approved under #226); needed before PH-2 commitments and any release-status advance
- **Exact Owner approval required:** Approve the consolidated mapping (with any named changes) for recording in the ledger

### 11. DEC-23 — Advanced Analytics: identify the governing record or approve a capability definition

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-29
- **Governing requirement:** Owner release direction 2026-12-15 only; no repository record found
- **Alternatives:** Owner points to the original decision record; Owner approves a capability definition now; Record Advanced Analytics as Release 2.0 with definition deferred, accepting that Release 1.0 dependencies are unknown
- **Recommendation:** Approve a short capability definition now, so its Release 1.0 dependency interfaces (likely Historical Truth and Explainability Record access) are identified before PH-3 and PH-4 design
- **Dependencies:** none
- **Release impact:** Release 2.0 scope; possible Release 1.0 interfaces
- **Consequence of deferral:** Release 1.0 interfaces may need rework when Advanced Analytics is defined
- **Critical-path impact:** Before WP-30 and WP-40 design
- **Exact Owner approval required:** Supply the record or approve the definition

### 12. DEC-19 — Accept, amend or reject this blueprint as the proposed development map; approve staged traceability enforcement

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-16
- **Governing requirement:** Owner directive 2026-12-15 (Master Architecture); authority-order.md
- **Alternatives:** Accept as an Operational map subordinate to the ledger, enforcement stage 1 (report-only); Accept with a later enforcement stage; Reject
- **Recommendation:** Accept as Operational, stage 1 only
- **Dependencies:** DEC-01
- **Release impact:** None directly
- **Consequence of deferral:** Registers stay PROPOSED; no traceability enforcement
- **Critical-path impact:** Not blocking PH-1
- **Exact Owner approval required:** Accept, amend or reject; choose the enforcement stage

### 13. DEC-21 — Confirm the governed terms for the directive's 'health' and 'messaging' terms

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-02, GAP-13
- **Governing requirement:** DL-61; DL-28; DL-101; glossary.md Rejected terms
- **Alternatives:** Keep the governed terms (no change); Amend DL-61 to adopt a 'Health' term (needs a new decision); Amend DL-28/DL-101 (needs a new decision)
- **Recommendation:** Keep the governed terms
- **Dependencies:** none
- **Release impact:** Naming of Release 1.0 entities and UI (CAP-024, CAP-061, CAP-081, CAP-122)
- **Consequence of deferral:** Entity and UI naming in PH-4 and PH-5 stays provisional
- **Critical-path impact:** Before WP-41 and WP-50
- **Exact Owner approval required:** Confirm the governed terms or direct an amendment

### 14. DEC-09 — Explainability database: authorize a bounded technical evaluation of physical placement and durability

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-03, GAP-18
- **Governing requirement:** DL-129, DL-137, DL-151; connected-storage.md
- **Alternatives:** (a) SQLite on the share, single writer, rollback journal, verified locking; (b) local SQLite on the host with governed export or replication to Connected Storage; (c) a client/server database; (d) the Storage helper (JSON) per DL-151's default
- **Recommendation:** Authorize the evaluation only; no engine or location is chosen in this assignment. Any change of location or engine amends DL-137 or DL-129
- **Dependencies:** DEC-23
- **Release impact:** Release 1.0 (CAP-091, CAP-090)
- **Consequence of deferral:** WP-30 cannot start; PH-3 waits
- **Critical-path impact:** Before WP-30
- **Exact Owner approval required:** Authorize the evaluation and its test matrix

### 15. DEC-02 — Performance targets

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-04
- **Governing requirement:** DL-161 (explicit performance and determinism requirement); performance-contract.md
- **Alternatives:** Set targets for the measures in master-architecture.md section 16; Measure first, then set targets
- **Recommendation:** Measure first on HA-DEV, then set targets
- **Dependencies:** none
- **Release impact:** Release 1.0 acceptance criteria (CAP-190)
- **Consequence of deferral:** No objective performance acceptance
- **Critical-path impact:** Before PH-4 and PH-6 acceptance
- **Exact Owner approval required:** Approve the measures and how targets are set

### 16. DEC-10 — Approve the IF-11 interface requirements as a Release 1.0 deliverable (Extended Intelligence implementation stays Release 2.0)

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-06, GAP-23
- **Governing requirement:** Owner statements 2026-12-15; DL-41, DL-81, DL-93, DL-131, DL-153
- **Alternatives:** Approve the IF-11 requirements in master-architecture.md section 18; Defer the interface to Release 2.0
- **Recommendation:** Approve the requirements; schedule research #186 and #190 afterwards
- **Dependencies:** DEC-01
- **Release impact:** Release 1.0 R2-DEPENDENCY (CAP-162); Release 2.0 (CAP-160)
- **Consequence of deferral:** Release 2.0 may require Core rework
- **Critical-path impact:** Before WP-80
- **Exact Owner approval required:** Approve the IF-11 requirements and the Release 1.0 / 2.0 split

### 17. DEC-12 — Automation output catalog principles; Delivery Surface declaration placement; acknowledgement verification

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-07, GAP-17, GAP-24
- **Governing requirement:** DL-46, DL-53, DL-55, DL-114, DL-156
- **Alternatives:** Approve the principles in master-architecture.md sections 9 and 11; Amend
- **Recommendation:** Approve the principles
- **Dependencies:** DEC-21
- **Release impact:** Release 1.0 (CAP-122, CAP-082)
- **Consequence of deferral:** WP-41 stays UNRESOLVED
- **Critical-path impact:** Before WP-41
- **Exact Owner approval required:** Approve or amend the principles

### 18. DEC-20 — Privacy of Person Environmental Requirement outputs

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-20
- **Governing requirement:** DL-34, DL-56, DL-61
- **Alternatives:** No Person-scoped entities by default; Person-scoped entities with disclosure evaluation
- **Recommendation:** No Person-scoped entities by default
- **Dependencies:** DEC-12
- **Release impact:** Release 1.0 (CAP-024)
- **Consequence of deferral:** WP-52 output design waits
- **Critical-path impact:** Before WP-52
- **Exact Owner approval required:** Approve the default

### 19. DEC-22 — Release placement of V1-excluded and unplaced capabilities

- **Timing:** SAFE TO DEFER · **Gaps:** GAP-30
- **Governing requirement:** DL-50, DL-80, DL-81, DL-83, DL-86; #210
- **Alternatives:** Assign each to Release 2.0; Assign each to Release 3.0; Record no release (exploratory)
- **Recommendation:** Decide per item; record that Release 1.0 includes or excludes official Marketplace catalog submission (CAP-180)
- **Dependencies:** DEC-01, DEC-23
- **Release impact:** Release 2.0 and 3.0 scope; Release 1.0 distribution scope
- **Consequence of deferral:** These items remain unscheduled
- **Critical-path impact:** Not on the Release 1.0 critical path, except CAP-180 before any Release Candidate
- **Exact Owner approval required:** Assign a release (or none) to CAP-034, CAP-083, CAP-150, CAP-151, CAP-152, CAP-180

### 20. DEC-11 — Private coding AI appliance boundary and inter-appliance knowledge exchange

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-05, GAP-25
- **Governing requirement:** Owner statement 2026-12-15 (Master Architecture directive)
- **Alternatives:** Record the boundary; default deny exchange; Record the boundary with governed exchange
- **Recommendation:** Record the boundary; default deny exchange
- **Dependencies:** none
- **Release impact:** None committed (CAP-161 UNASSIGNED)
- **Consequence of deferral:** The boundary exists only in a directive
- **Critical-path impact:** Not on the critical path
- **Exact Owner approval required:** Approve the boundary record

### 21. DEC-17 — Asset Intelligence adoption plan acceptance

- **Timing:** SAFE TO DEFER · **Gaps:** GAP-11
- **Governing requirement:** DL-52, DL-110, DL-121; #155; #222
- **Alternatives:** Accept asset-intelligence-migration.md as the plan; execution later; Amend
- **Recommendation:** Accept as the plan; execution later
- **Dependencies:** DEC-03, DEC-21
- **Release impact:** Release 1.0 (CAP-065)
- **Consequence of deferral:** WP-51 cannot be scheduled
- **Critical-path impact:** Before WP-51
- **Exact Owner approval required:** Accept or amend the plan

### 22. DEC-18 — Predecessor retirement criteria (Voice Identity, Concierge, Asset Intelligence)

- **Timing:** SAFE TO DEFER · **Gaps:** GAP-12
- **Governing requirement:** DL-51, DL-52
- **Alternatives:** Define with WP-75
- **Recommendation:** Define with WP-75
- **Dependencies:** DEC-17
- **Release impact:** Release 1.0 cut-over
- **Consequence of deferral:** Predecessors keep running alongside Core
- **Critical-path impact:** Before WP-75
- **Exact Owner approval required:** Approve the criteria

