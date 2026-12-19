# Architecture Gap, Decision and Coverage Register (Deliverables 4 and 10)

> **Document status: Operational — PROPOSED, not Owner-approved.** Records conflicts, gaps and the
> decisions the Owner must make. **No Owner decision is recorded here.** Detail:
> [gaps.json](registers/gaps.json), [owner-decisions.json](registers/owner-decisions.json),
> [architecture-decisions.json](registers/architecture-decisions.json). Index: [README.md](README.md).
> Version 0.3.9-proposed, 2026-12-19 (DL-191 to DL-197: DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12 approved by the Owner;
> GAP-03, GAP-07, GAP-08, GAP-10, GAP-24 and GAP-34 resolved, GAP-06 and GAP-18 resolved at the contract level, GAP-38 and GAP-40
> partly resolved, GAP-15 HA-DEV part settled; DEC-24 not approved).
> Previously 0.3.8-proposed, 2026-12-19 (DL-190: DEC-05 approved; GAP-39 resolved at the architectural contract level; G-1 to G-3 open).
> Previously 0.3.7-proposed, 2026-12-19 (DL-189: GAP-39 resolution revised to the Owner's restore model; contract 0.2.0).
> Previously 0.3.6-proposed, 2026-12-19 (DL-188: GAP-39 resolution proposed in [authorization-restore-integrity.md](authorization-restore-integrity.md);
> GAP-45 and GAP-49 refined). Previously 0.3.5-proposed, 2026-12-19 (DL-187: GAP-39 to GAP-50 added; GAP-38 reconciled into a Foundation
> envelope and feature-level enumerations; detail in [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md)).
> Previously 0.3.4-proposed, 2026-12-19 (DL-186: GAP-35 split applied; GAP-37 assigned to WP-76; GAP-38 added).
> Previously 0.3.3-proposed, 2026-12-19 (GAP-37 added and GAP-18 updated for the optional Explainability App, DL-185).
> Previously 0.3.2-proposed, 2026-12-19 (GAP-35 extended to the identity-contract tables, corrected; GAP-03 and
> GAP-18 updated for the DEC-09 revision after the Owner direction DL-184). Previously 0.3.1-proposed, 2026-12-19 (GAP-35 and GAP-36 added and GAP-23 updated for DL-183, the Release 1.0
> music decision). Previously 0.3.0-proposed, 2026-12-16 (Foundation architecture on `2bbf82c`: GAP-34 and DEC-24 added; the
> recommendations for DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are in
> [foundation-architecture.md](foundation-architecture.md) section 19).

---

## 1. Conflicts (reported, not silently resolved)

| ID | Conflict | Evidence | Proposed resolution | Decision |
|---|---|---|---|---|
| GAP-01 | Release commitments exist across governed documentation, but a single authoritative consolidated roadmap has not yet been established (corrected 2026-12-15; the first draft's "no governed roadmap" conflated the two) | release-reconciliation.md section 2 | Consolidated mapping, release-reconciliation.md | DEC-01 |
| GAP-31 | Season 1 snapshot classes (Post-launch, North Star) versus the Release 1.0 default for 11 capabilities | season-1-architectural-baseline.md section 9 (Operational, no authority) | R1-COMMITTED with each conflict recorded; Owner confirms or defers | DEC-01 |
| CAP-112 | Owner target (integration-owned storage) versus DL-151, #162 decision B, DL-179 | Ledger note, review Part XXV | Decide the persistence option | DEC-03 |
| GAP-02 | Room/People/Asset Health versus DL-61 rejected terms | DL-61; glossary *Rejected terms*; Asset Intelligence has no "Asset Health" construct | Governed terms; evidence in owner-decision-package.md section 2 | DEC-21 |
| GAP-13 | Messaging versus DL-28/DL-101 superseded terms | DL-28, DL-101 | Communication and Delivery terms; evidence in owner-decision-package.md section 3 | DEC-21 |
| GAP-10 | Directive removal list versus DL-92 governed-record retention | DL-92, DL-47, M-6 | Removal contract, master-architecture.md section 13 | DEC-04 |
| GAP-39 | DEC-05 and DL-186 (C) say authorization is never restored, but a native Home Assistant restore returns `htbw.trust` to the backup's state | DEC-05; DL-186; DL-187 clause 12; identity-contract restore revalidation covers Voiceprints only | **Resolved at the architectural contract level (DL-190; DEC-05 approved):** Operational Trust contract, *Authorization restore integrity* (BW-REQ-2005 to BW-REQ-2042), from [authorization-restore-integrity.md](authorization-restore-integrity.md) 0.2.0. Open implementation obligations: G-1 (WP-13, #226), G-2 (WP-21, #225), G-3 (WP-22, #163) | DEC-05 (approved) |
| GAP-19 | Two Asset Intelligence working copies (`r:` stale `07ddb86`; `C:` `9309771` = origin) and an earlier session summary citing `07ddb86` | `git log` in both copies | Cite `9309771` | none |

## 2. Gaps by class

| Class | IDs |
|---|---|
| Missing decisions | GAP-01 consolidated roadmap approval · GAP-29 Advanced Analytics definition · GAP-30 placement of V1-excluded and unplaced items · GAP-05 coding AI boundary · GAP-08 persistence · GAP-09 individual Place recovery · GAP-12 predecessor retirement · GAP-15 clean-baseline scope · GAP-20 Person requirement privacy · GAP-22 Gold reconfiguration · GAP-23 Release 2.0 research · GAP-24 surface declaration placement · GAP-25 inter-appliance exchange · GAP-26 environmental authority · GAP-41 to GAP-50 identity-evidence privacy questions (DL-187: real-time versus historical attribution, adults without accounts, minors and representatives, Explainability access classes, biometric backup, retained identity evidence, jurisdiction, employees and visitors, emergency revocation, legal holds; none blocks DEC-24) |
| Missing interfaces | GAP-06 Extended Intelligence · GAP-07 automation catalog · GAP-17 delivery acknowledgement · GAP-38 minimum durable evidence per sensitive action (RD-5, DL-186; Foundation envelope ME-1 to ME-10 and feature-level enumerations, DL-187) |
| Missing targets | GAP-04 performance · GAP-18 Explainability backup procedure (native Home Assistant backup, DL-185) · GAP-37 Voice Evidence reconciliation against the Specialized App Standard (work item WP-76) · GAP-40 People boundary rows for personal-device association and identity-evidence authorization (DEC-08, DL-187) |
| Risks | GAP-03 SQLite on a network filesystem · GAP-11 Asset Intelligence source risks · GAP-34 Store helper reads a corrupt file as empty · GAP-36 Production MCP re-serves Music Assistant tools through an administrator per-API URL (#224; not release-bound) |
| Defects | GAP-21 narrow-screen navigation · GAP-35 requirements extraction dropped the scope label of peer-column table rows (corrected: continuity table under DL-183 clause 7, identity tables 2026-12-19; split applied under DL-186: BW-REQ-1984 to BW-REQ-2004) |
| Stale records | GAP-14 season-1 blocker table (superseded as a release question by release-reconciliation.md) |
| Inventory limits | GAP-16 no prior machine traceability · GAP-27 cross-repository reconciliation (file-level inventory now exists) · GAP-28 production behavior mapping · GAP-32 governed capability inventory completeness · GAP-33 test-case behaviour mapping |

Challenges to the current design that the review found **no** problem with, recorded so they are not
re-raised: no competing native registry exists in code; no duplicate authoritative identity exists
(Room by `area_id`, Merged Place by `merged~` ID, Asset by `asset_id`); the Voiceprint boundary holds
(no Voiceprint in Core); Explainability has one authoritative store by decision (DL-137); Voice Evidence has no convention that conflicts with the proposed Specialized App Standard (GAP-37 lists bounded gaps).

**Future refactoring risks found:** (1) adding entities will remove many Gold exemptions
(master-architecture.md section 21); (2) a second persistence migration if People extensions start in
subentries before DEC-08; (3) correlation IDs retrofitted after features ship; (4) automation entity
IDs become household contracts the moment they are exposed.

## 3. Recommended Owner approval sequence

Revised 2026-12-15. The order follows critical-path impact, not identifier order. Every decision is
analysed in [owner-decision-package.md](owner-decision-package.md): governing requirement,
alternatives, recommendation, dependencies, release impact, consequence of deferral, critical-path
impact and the exact approval required. That document's section 1 explains why the first draft's
order (DEC-19, DEC-21, DEC-01, DEC-03, DEC-16) was changed.

| Order | Decision | Why now |
|---|---|---|
| 1 – 3 | DEC-03 persistence, with DEC-05 individual Place recovery and DEC-04 removal | Blocks WP-13, therefore the Slice 2 review and everything after it |
| 3a | DEC-24 Foundation architecture approval (with DEC-08, DEC-09, DEC-10, DEC-12 as recommended in foundation-architecture.md) | Added 2026-12-16: the Owner requires the Foundation designed against the whole product before another foundational implementation decision; gates WP-13 |
| 4 | DEC-16 HA-DEV clean baseline | Verifies WP-13 |
| 5 – 8 | DEC-13 environmental authority · DEC-15 narrow-nav fix · DEC-07 Gold reconfiguration · DEC-06 Add hub | The other blockers of WP-15 |
| 9 | DEC-08 People storage | Before People Slice 3 |
| 10 – 11 | DEC-01 consolidated roadmap · DEC-23 Advanced Analytics definition | Before PH-2 commitments and PH-3/PH-4 interface design |
| 12 – 13 | DEC-19 blueprint as map · DEC-21 terminology | Before PH-4 entity naming |
| 14 – 18 | DEC-09 · DEC-02 · DEC-10 · DEC-12 · DEC-20 | Phase-entry decisions, in phase order |
| 19 – 22 | DEC-22 · DEC-11 · DEC-17 · DEC-18 | Not on the Release 1.0 critical path |

## 4. Architecture coverage and contradiction report (Phase A)

Produced from repository evidence by `scripts/blueprint/blueprint.py` at the baseline commit; counts
are in [inventory.json](registers/inventory.json) and reproduced in [README.md](README.md) section 6.
Classification rules are stated in the inventory file. Coverage of an artifact is not implementation
completeness, and automated verification is not Owner acceptance.

Capabilities whose `defined` status is `no` or `partial` in
[capabilities.json](registers/capabilities.json) (20 of 68):
- **Release 1.0 (8):** CAP-008 (environmental authority open), CAP-042 (OD-100), CAP-061 (OD-98),
  CAP-062 (OD-99), CAP-091 (physical design, DEC-09), CAP-122 (automation catalog), CAP-131 (removal
  semantics) and CAP-190 (performance targets).
- **Built in Release 1.0 for Release 2.0 (1):** CAP-162 (IF-11 boundary, DEC-10).
- **Outside Release 1.0 or undecided (11):** CAP-010, CAP-034, CAP-112, CAP-150, CAP-151, CAP-153,
  CAP-160, CAP-161, CAP-163, CAP-165 and CAP-180.
