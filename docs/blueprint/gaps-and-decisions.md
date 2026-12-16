# Architecture Gap, Decision and Coverage Register (Deliverables 4 and 10)

> **Document status: Operational — PROPOSED, not Owner-approved.** Records conflicts, gaps and the
> decisions the Owner must make. **No Owner decision is recorded here.** Detail:
> [gaps.json](registers/gaps.json), [owner-decisions.json](registers/owner-decisions.json),
> [architecture-decisions.json](registers/architecture-decisions.json). Index: [README.md](README.md).
> Version 0.1.0-proposed, 2026-12-15.

---

## 1. Conflicts (reported, not silently resolved)

| ID | Conflict | Evidence | Proposed resolution | Decision |
|---|---|---|---|---|
| GAP-01 | Directive's Release 1.0/2.0/3.0 versus no governed roadmap | No document defines them; season-1 Day-1/Post-launch/North Star is Operational | Proposed mapping, development-plan.md section 3 | DEC-01 |
| GAP-02 | Room/People/Asset Health versus DL-61 rejected terms | glossary *Rejected terms* | Governed terms (master-architecture.md section 2) | DEC-21 |
| GAP-13 | Messaging versus DL-28/DL-101 superseded terms | DL-101 | Communication and Delivery terms | DEC-21 |
| GAP-10 | Directive removal list versus DL-92 governed-record retention | DL-92, DL-47, M-6 | Removal contract, master-architecture.md section 13 | DEC-04 |
| GAP-19 | Two Asset Intelligence working copies (`r:` stale `07ddb86`; `C:` `9309771` = origin) and an earlier session summary citing `07ddb86` | `git log` in both copies | Cite `9309771` | none |

## 2. Gaps by class

| Class | IDs |
|---|---|
| Missing decisions | GAP-05 coding AI boundary · GAP-08 persistence · GAP-09 individual Place recovery · GAP-12 predecessor retirement · GAP-15 clean-baseline scope · GAP-20 Person requirement privacy · GAP-22 Gold reconfiguration · GAP-23 Release 2.0 research · GAP-24 surface declaration placement · GAP-25 inter-appliance exchange · GAP-26 environmental authority |
| Missing interfaces | GAP-06 Extended Intelligence · GAP-07 automation catalog · GAP-17 delivery acknowledgement |
| Missing targets | GAP-04 performance · GAP-18 Explainability backup procedure |
| Risks | GAP-03 SQLite on a network filesystem · GAP-11 Asset Intelligence source risks |
| Defects | GAP-21 narrow-screen navigation |
| Stale records | GAP-14 season-1 blocker table |
| Inventory limits | GAP-16 no prior machine traceability · GAP-27 cross-repository depth · GAP-28 production behavior mapping |

Challenges to the current design that the review found **no** problem with, recorded so they are not
re-raised: no competing native registry exists in code; no duplicate authoritative identity exists
(Room by `area_id`, Merged Place by `merged~` ID, Asset by `asset_id`); the Voiceprint boundary holds
(no Voiceprint in Core); Explainability has one authoritative store by decision (DL-137).

**Future refactoring risks found:** (1) adding entities will remove many Gold exemptions
(master-architecture.md section 21); (2) a second persistence migration if People extensions start in
subentries before DEC-08; (3) correlation IDs retrofitted after features ship; (4) automation entity
IDs become household contracts the moment they are exposed.

## 3. Recommended Owner approval sequence

The order follows dependency. Items marked *now* are needed before implementation resumes.

| Order | Decision | Timing |
|---|---|---|
| 1 | DEC-19 accept this blueprint as the proposed development map; stage-1 enforcement only | now |
| 2 | DEC-21 terminology mapping | now |
| 3 | DEC-01 release scope (record Extended Intelligence as 2.0 at the same time, DEC-10) | now |
| 4 | DEC-03 persistence (review D1 – D3) with DEC-04 (D4 removal) and DEC-08 (People storage) | now |
| 5 | DEC-16 HA-DEV clean-baseline scope | before WP-13 |
| 6 | DEC-06, DEC-07 Add hub and Gold reconfiguration evidence | before WP-13 |
| 7 | DEC-13 environmental authority, P-06/P-07; DEC-15 narrow-nav fix | before WP-15 |
| 8 | DEC-02 performance targets | before PH-2 acceptance |
| 9 | DEC-09 Explainability store evaluation | before PH-3 |
| 10 | DEC-12 automation catalog, surface declarations; DEC-20 privacy | before PH-4 |
| 11 | DEC-11 coding AI boundary and exchange; DEC-10 IF-11 requirements | before PH-8 |
| 12 | DEC-05, DEC-17, DEC-18 | may be deferred |

## 4. Architecture coverage and contradiction report (Phase A)

Produced from repository evidence by `scripts/blueprint/blueprint.py` at the baseline commit; counts
are in [inventory.json](registers/inventory.json) and reproduced in [README.md](README.md) section 6.
Classification rules are stated in the inventory file. Coverage of an artifact is not implementation
completeness, and automated verification is not Owner acceptance.

Release requirements without adequate architectural support: every capability whose `defined` status
is `no` or `partial` in [capabilities.json](registers/capabilities.json) — CAP-008 (environmental
authority open), CAP-010, CAP-042, CAP-061, CAP-062, CAP-091 (physical design),
CAP-112, CAP-122, CAP-131, CAP-150, CAP-160, CAP-161, CAP-180, CAP-190.
