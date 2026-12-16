# BehavesWell Master Architecture & Development Blueprint

> **Document status: Operational — PROPOSED, not Owner-approved. Blueprint state: INCOMPLETE (see
> section 9).** The proposed single development map for BehavesWell (Owner directive *HTBW Execution
> Grounding Standard — Create the BehavesWell Master Architecture & Development Blueprint*, 2026-12-15,
> Issue #226). It creates no architecture authority: the
> [decision ledger](../governance/decision-ledger.md), accepted ADRs, contracts and models prevail
> ([authority order](../governance/authority-order.md)). GitHub issues remain execution records. It
> stays PROPOSED until the Owner reviews and accepts it. Version 0.1.0-proposed, 2026-12-15, baseline
> commit `4b82dfb`.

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
interfaces, Asset absorption, Concierge, Communication, Continuity, release hardening, then Extended
Intelligence. Of 56 governed capabilities, 14 are implemented, 2 are Owner accepted, none is
release-ready.

**Major dependencies and critical path.** Persistence decision → close Slice 2 → People and consent →
Identity → policy → Concierge → Communication → release hardening, with the Decision Trace and
Explainability store on a parallel path that every explainable feature and Release 2.0 depend on
(development-plan.md section 5; VIEW-P).

**What must be decided now.** Release scope (DEC-01), the terminology mapping (DEC-21), Room persistence
with removal and People storage (DEC-03, DEC-04, DEC-08), performance targets (DEC-02), and the coding AI
boundary (DEC-11). The full sequence is in [gaps-and-decisions.md](gaps-and-decisions.md) section 3.

**Most important findings.** (1) No governed Release 1.0/2.0/3.0 roadmap exists (GAP-01). (2) The
approved Explainability database is SQLite on a network share, which SQLite's own documentation warns
against (GAP-03). (3) Many Gold rules currently pass only as exemptions because Core has no entities;
automation interfaces and Asset Devices will remove those exemptions (master-architecture.md section 21).
(4) The directive's "health" and "messaging" names are rejected or superseded governed terms (GAP-02,
GAP-13).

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
    P8["PH-8 Release 2.0 Extended Intelligence"]:::proposed
    P0 --> P1 --> P2 --> P6 --> P7 --> P8
    P0 --> P3 --> P4 --> P5 --> P7
    P3 --> P6
```

## 2. Deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Master architecture document | [master-architecture.md](master-architecture.md) |
| 2 | Architecture diagram set (VIEW-A – VIEW-P) | [diagrams.md](diagrams.md) |
| 3 | Release capability register | [registers/capabilities.json](registers/capabilities.json); development-plan.md section 3 |
| 4 | Architecture decision matrix | [registers/architecture-decisions.json](registers/architecture-decisions.json) |
| 5 | Data ownership and lifecycle matrix | [registers/data-categories.json](registers/data-categories.json); master-architecture.md section 6 |
| 6 | Behavioral scenario catalog (SCN-01 – SCN-14) | [scenarios.md](scenarios.md); [registers/scenarios.json](registers/scenarios.json) |
| 7 | Development dependency plan | [development-plan.md](development-plan.md); [registers/work-packages.json](registers/work-packages.json) |
| 8 | Repository traceability register | [registers/inventory.json](registers/inventory.json), [registers/code-map.json](registers/code-map.json), [registers/issues-snapshot.json](registers/issues-snapshot.json) |
| 9 | Verification and acceptance plan | development-plan.md sections 6 – 8 |
| 10 | Architecture gap and decision register | [gaps-and-decisions.md](gaps-and-decisions.md); [registers/gaps.json](registers/gaps.json); [registers/owner-decisions.json](registers/owner-decisions.json) |
| 11 | Asset Intelligence migration plan | [asset-intelligence-migration.md](asset-intelligence-migration.md) |
| 12 | HA-DEV clean baseline plan | [ha-dev-clean-baseline.md](ha-dev-clean-baseline.md) |
| 13 | Release evolution map | development-plan.md sections 3 and 9; VIEW-O |
| 14 | Executive overview | Section 1 above |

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

## 4. How the blueprint relates to governed artifacts

Requirement (ledger, contract) → architecture (CMP, DAT, IF) → capability (CAP) → work package (WP) →
implementation (code-map) → test (code-map) → issue → acceptance status. Forward and reverse lookups are
by ID in the JSON registers; `inventory.json` gives the reverse view for every artifact. The change
process is master-architecture.md section 22.

## 5. Validation

`python scripts/blueprint/blueprint.py inventory` regenerates the inventory;
`python scripts/blueprint/blueprint.py validate` checks identifiers, duplicates, references, release
and phase values, artifact existence, ledger references, decision links, work-package cycles, Mermaid
structure, banners, links and register entries. It is report-only and not wired into CI (stage 1 of the
enforcement proposal).

## 6. Coverage report (Phase A)

Generated by `scripts/blueprint/blueprint.py inventory` at baseline `4b82dfb` plus this blueprint;
classification rules are in [registers/inventory.json](registers/inventory.json). These are evidence
counts, not completeness claims.

| Artifact type | Total | MAPPED | CONFLICTING | ORPHANED | SUPERSEDED | PROPOSED | UNVERIFIED |
|---|---|---|---|---|---|---|---|
| Markdown documents (`docs/` and root) | 259 | 33 | 0 | 0 | 85 | 8 | 133 |
| Ledger entries (DL-01 – DL-179, OD-01 – OD-100) | 279 | 137 | 6 | 0 | 0 | 4 | 132 |
| Source modules (Core, frontend, App) | 62 | 62 | 0 | 0 | 0 | 0 | 0 |
| Test files (Core, frontend, App) | 47 | 47 | 0 | 0 | 0 | 0 | 0 |
| GitHub issues | 228 | 28 | 0 | 0 | 0 | 0 | 200 |

| Question (directive §41) | Answer from evidence |
|---|---|
| Total inventoried requirements | 56 capabilities (requirement units) traced to 279 ledger entries and the canonical contracts |
| Mapped requirements | 56 of 56 capabilities have a component, data placement and work package; 143 of 279 ledger entries are cited (137 MAPPED, 6 CONFLICTING) |
| Unresolved requirements | Release assignment UNRESOLVED for 55 of 56 capabilities (GAP-01); 4 open decisions (OD-97 – OD-100); 14 capabilities not fully defined |
| Conflicting requirements | 5 conflicts (GAP-01, GAP-02, GAP-10, GAP-13, GAP-19); 6 ledger entries are party to them (DL-28, DL-47, DL-61, DL-92, DL-101, DL-132) and are not thereby wrong |
| Contracts without owners | 0 of 9 canonical contracts; the Active performance contract has no numeric targets (GAP-04); pre-refoundation contracts are SUPERSEDED |
| Decisions requiring reconciliation | 132 ledger entries not yet linked to a capability (UNVERIFIED); no ledger entry is wholly superseded (partial supersessions, such as DL-164 in part by DL-170, are recorded in the ledger itself) |
| Source modules without mapping | 0 |
| Tests without behavioral mapping | 0 at file level; test cases are not individually mapped (GAP-16) |
| Issues without work packages | 0 open issues; 200 closed issues are inventoried but not cited (historical execution records) |
| Release requirements without adequate architectural support | 14 capabilities: CAP-008, CAP-010, CAP-042, CAP-061, CAP-062, CAP-091, CAP-112, CAP-122, CAP-131, CAP-150, CAP-160, CAP-161, CAP-180, CAP-190 |
| Other repositories | `asset_intelligence` inventoried at data-model level; `voice_identity`, `concierge`, `home_steward` at repository and key-document level only (GAP-27) |

## 7. Owner acceptance gate (directive §50) — assessment

| # | Criterion | State |
|---|---|---|
| 1 | Every governed Release 1.0 requirement has an architectural home | **Not assessable**: no governed Release 1.0 exists (GAP-01). Every capability in the register has a component, data placement and work package |
| 2 | Release 2.0 dependencies defined or explicitly unresolved | Met as explicit: IF-11 requirements PROPOSED; GAP-06, GAP-23, OD-100 open |
| 3 | Release 3.0 extension points identified without speculation | Met: development-plan.md section 9 |
| 4 | Every relevant artifact inventoried and mapped or classified | **Partly**: every artifact in `homes_that_behave_well` and the `issues` list is classified; other repositories at repository level only (GAP-27) |
| 5 | Consequential choices have rationale and alternatives | Met for 19 ADX rows |
| 6 | Data categories have authority, lifecycle and removal | Met for 15 categories |
| 7 | Critical household behaviors have an end-to-end path | Met for 14 scenarios |
| 8 | Significant failure modes have a governed response | Met: master-architecture.md section 17 |
| 9 | Phases have dependencies and acceptance criteria | Met: 42 work packages |
| 10 | Contradictions and gaps visible | Met: 28 gaps, 20 Owner decisions |

**Ready for Owner architecture review: yes, with criteria 1 and 4 explicitly incomplete.** Not approved.

## 8. What this blueprint did not do

No runtime code, persistence, HA-DEV, Production, Asset Intelligence, Voice Evidence, Extended
Intelligence or CI gate was changed. No implementation issue was created. Slice 2 is not accepted;
#226 is open; People Slice 3 has not begun.

## 9. Continuation plan (why the blueprint is INCOMPLETE)

1. **Cross-repository artifact inventory (GAP-27):** classify every document and module in
   `voice_identity` (`e78c3d5`), `concierge` (`5700be2`) and `home_steward` (`0bec5b8`) with the same
   rules; extend `blueprint.py` with a repository argument.
2. **Ledger reconciliation depth:** ledger entries counted UNVERIFIED in section 6 are inventoried but
   not yet linked to a capability; link each accepted DL to a CAP or record it as cross-cutting.
3. **Documents counted UNVERIFIED:** link or classify each current document (models, patterns,
   scenarios not yet cited).
4. **Production behavior preservation (GAP-28):** map `production-to-htbw-reconciliation-matrix.csv`
   rows to capabilities.
5. **Test-case level mapping (GAP-16):** map individual tests to capabilities.
6. **Owner decisions:** after DEC-01, set release values and remove UNRESOLVED warnings.
