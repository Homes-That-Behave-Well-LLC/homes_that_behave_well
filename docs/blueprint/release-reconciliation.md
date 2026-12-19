# Release Reconciliation and Consolidated Release Mapping

> **Document status: Operational — PROPOSED, not Owner-approved.** Release reconciliation for the
> BehavesWell Master Blueprint under the Owner directive *Correct Release Classification, Reconcile
> Existing Release Commitments, and Advance Master Architecture Traceability and Completeness*
> (2026-12-15, Issue #226). It consolidates release evidence that already exists. It creates no
> architecture authority and records no roadmap as accepted: the consolidated mapping stays PROPOSED
> until the Owner decides DEC-01. The [decision ledger](../governance/decision-ledger.md) prevails
> ([authority order](../governance/authority-order.md)). Index: [README.md](README.md). Version
> 0.2.0-proposed, 2026-12-15, baseline commit `1833813`.

The per-capability record is [registers/capabilities.json](registers/capabilities.json). Each entry
has `release`, `release_evidence` (rank, source and statement) and `release_conflicts`.

---

## 1. Method

**The Owner's release direction (2026-12-15), quoted:**

- "All governed, committed BehavesWell requirements currently in the repository belong to Release 1.0
  unless explicitly deferred to a later release."
- "Advanced Analytics and Extended Intelligence have been explicitly identified as Release 2.0
  capabilities."
- "Only explicitly governed future commitments and architectural extension points belong to
  Release 3.0."
- "Research, hypotheses, investigations, unapproved proposals and future ideas do not become
  Release 1.0 commitments merely because they appear in a repository."

**Evidence hierarchy** (strongest first, as the directive orders it):

| Rank | Evidence |
|---|---|
| 1 | Explicit Owner-approved release decision |
| 2 | Current authoritative release contract or approved roadmap |
| 3 | Current governing requirement with explicit release assignment |
| 4 | Current Decision Ledger entry |
| 5 | Accepted architecture or specification |
| 6 | Approved implementation issue with a governed release commitment |
| 7 | The Owner's Release 1.0 default for committed requirements without explicit deferral |

**Classes:** R1-COMMITTED, R1-FOUNDATION, R2-COMMITTED, R2-DEPENDENCY, R3-COMMITTED, R3-EXTENSION,
EXPLORATORY, CONFLICTING, UNVERIFIED, UNASSIGNED, NOT-RELEASE-BOUND. Definitions are in the register.
NOT-RELEASE-BOUND was added on 2026-12-16 by the Request Classification Gate ([AGENTS.md](../../AGENTS.md);
DL-180) for operational and other work that is not a product release deliverable. No capability uses it,
and no assignment in this document changed.

These classes replace the first draft's release vocabulary ("1.0 REQUIRED", "1.0 FOUNDATION",
"UNRESOLVED", and others). That vocabulary could not represent dependencies, exploratory material or
conflicts, so the replacement is a substitution, not a competing system.

**Searches behind this document** (2026-12-15), across all five workspace repositories (each at its
origin/main) and the organization's GitHub issues:
- "Release 1.0", "Release 2.0", "Release 3.0" and their variants;
- "Advanced Analytics" and "analytics";
- "V1", "Day-1", "Post-launch", "North Star", "Season 1";
- "Private Preview", "Public Preview", "Release Candidate";
- "defer", "not authorized", "no implementation", in every ledger row.

---

## 2. Corrected GAP-01 assessment (Deliverable A)

**The first draft was wrong in one respect.** It said that no governed Release 1.0/2.0/3.0 roadmap
exists, and it treated that as if no release decisions existed. The evidence shows that release
decisions exist, distributed across the ledger, the governance standards and Owner direction. What does
not exist is one consolidated, Owner-approved roadmap document.

**Verified conclusion.** The proposed wording is supported by the evidence and is adopted for GAP-01:

> **"Release commitments exist across governed documentation, but a single authoritative
> consolidated roadmap has not yet been established."**

Two qualifications apply:
- the repository never uses the labels "Release 1.0/2.0/3.0" for product scope;
- the "V1" exclusions below name no later release.

| Category | Evidence found |
|---|---|
| **A. Existing release commitments, distributed** | Owner release direction 2026-12-15 (Release 1.0 default; Advanced Analytics and Extended Intelligence are Release 2.0); DL-80 and DL-83 ("Zero V1 implementation is authorized"); DL-81 ("no V1 implementation mandate"); DL-50 (passive conversation-state evidence "is a North Star and no implementation is authorised"); DL-155 and [distribution and quality standard](../governance/home-assistant-distribution-and-quality-standard.md) §6.1 (Gold is the minimum release gate); the same standard §11 (release-status lifecycle, current status Development, advanced only by explicit Owner decision); #210 (distribution split is a release-readiness gate before Marketplace catalog submission) |
| **B. Commitments with conflicting release assignments** | The [Season 1 baseline](../governance/season-1-architectural-baseline.md) §9 classes 11 capabilities wholly or partly as Post-launch or North Star (GAP-31); the Room persistence target conflicts with DL-151 (CAP-112) |
| **C. Approved requirements without an explicit release label** | 54 capabilities whose accepted decisions state no deferral. They are placed in Release 1.0 by the Owner default (rank 7), always alongside their ledger evidence (rank 4) |
| **D. Exploratory material without an approved commitment** | DL-131 "directional capability families (non-committal, no implementation or connector authorized)"; home_steward scenarios and research (VISION and proposed content); research issues #186, #187 and #190 |
| **E. Truly missing Owner decisions** | Advanced Analytics has no definition or governing record (GAP-29, DEC-23); placement of V1-excluded and unplaced capabilities (GAP-30, DEC-22); whether Release 1.0 includes official Marketplace catalog submission (CAP-180) |

**What "Season 1" and "V1" mean in the repository.**
- **"Season 1".** In the ledger, "Season 1" names the article series (Episodes 4–7). The Season 1
  baseline is an Operational snapshot dated 2026-08-25. It says it "creates no authority" and that
  "where it disagrees with decision-ledger.md … this document is wrong". Its Day-1, Post-launch and
  North Star tiers describe capability maturity for the series. No ledger entry adopts them as product
  releases.
- **"V1" as a product-scope exclusion.** "V1" in DL-80, DL-81 and DL-83 is a product-scope exclusion
  from the first version.
- **"V1" as a historical label.** "Concierge V1/V2" (ADR-013) and the DL-161 "Concierge lineage V1" are
  historical labels for predecessor behaviour. They are not releases.
- **"v1.0" of the Framework.** "v1.0" in the Framework documents is the public Framework
  specification's version, not a product release.

---

## 3. Evidence-based Release 1.0 baseline (Deliverable B)

**54 capabilities: 20 R1-FOUNDATION and 34 R1-COMMITTED** (PROPOSED until DEC-01).

| Class | Capabilities | Basis |
|---|---|---|
| **R1-FOUNDATION** (20) | CAP-001 Places · 002 Add Place · 003 Room Configuration · 004 Merged Places · 005 Devices & Capabilities · 006 vocabulary · 007 Room Interaction · 008 Room Environment · 009 Merged Place recovery · 011 Floors · 020 People discovery (Slice 3) · 040 command authorization · 100 External Storage · 110 application shell · 113 Review & Readiness · 120 diagnostics · 121 Repairs · 131 removal contract · 140 Gold evidence · 190 performance and determinism | Accepted decisions with no deferral; #226 for the application; DL-155 and standard §6.1 for the Gold gate; DL-161 for the explicit "performance and determinism requirement" |
| **R1-COMMITTED** (34) | CAP-012 Home identity · 021 consent · 022 Person associations · 023 preferences · 024 Person Environmental Requirements · 025 Delegated Access · 030 Identity Assertion · 031 voice enrollment · 032 Voice Evidence App · 033 runtime matching and plurality · 041 policy and disclosure · 042 General Reasoning authorization · 050 Truth Facts · 051 Historical Truth · 052 occupancy and presence · 060 Asset Records · 061 At Risk evaluation · 062 Asset documents · 063 custody · 064 obligations · 065 Asset Intelligence adoption · 070 restoration and Follow-Me · 080 Concierge resolution · 081 Communication · 082 Delivery Surfaces · 090 Decision Trace · 091 Explainability Record repository · 092 explanation · 093 Evidence Packages · 114 Assessment-to-Platform · 122 automation interfaces · 125 learning and adaptive-behaviour boundary · 130 portability and erasure · 170 iconography | Accepted decisions with no deferral, plus the Owner default |

### Corrections to the first draft

Reconciling the 45 previously unlinked DL entries showed that the first draft was wrong in these
places:
- **Four governed capabilities were missing:** CAP-012 (DL-84, DL-85, DL-115), CAP-093 (DL-135),
  CAP-114 (DL-22, DL-105, DL-107) and CAP-125 (DL-112, DL-118).
- **CAP-052 cited a Historical ADR.** Its governing entries are now DL-06, DL-46 and DL-113.
- **CAP-033 was placed in Release 3.0 because of a North Star tier.** The open decision behind that
  tier, OD-84, has since been resolved by accepted DL-147.
- **CAP-042 was coupled to Extended Intelligence.** DL-93 makes Reasoning, Home Intelligence and
  Extended Intelligence three distinct concepts.
- **The Season 1 classes of two capabilities were recorded wrongly:** CAP-023 is Day-1 (it was
  recorded as Post-launch), and CAP-051 is Post-launch (it was recorded as Day-1).

**Parts of R1 capabilities that are excluded from Release 1.0:**
- **CAP-012:** disclosure to Home Intelligence is "never a V1 requirement"
  ([Home Identity ADR](../architecture/adr-home-identity-and-home-intelligence-governance.md)).
- **CAP-042:** only the authorization model is in Release 1.0. A configured Reasoning provider is not
  required, because "no Reasoning provider configured" is a legitimate posture (DL-93). The room-scoped
  part waits on OD-100.

### Lower-authority conflicts recorded for Owner confirmation (GAP-31)

The Season 1 snapshot classes all or part of the 11 capabilities below as Post-launch or North Star.
They are classified R1-COMMITTED for three reasons:
- the snapshot yields to the ledger by its own terms;
- no ledger entry adopts its tiers;
- two of its North Star items rest on open decisions that are now resolved.

Each conflict is kept in `release_conflicts`, and the validator reports it as a warning.

| Capability | Season 1 class |
|---|---|
| CAP-031 voice enrollment · CAP-032 Voice Evidence App | Post-launch (voice as an evidence family) |
| CAP-033 runtime matching and plurality | North Star (OD-84, since resolved by DL-147) |
| CAP-041 policy | Day-1, except Required Confirmation Strength classes (DL-40): Post-launch |
| CAP-051 Historical Truth | Post-launch |
| CAP-063 custody | Post-launch (DL-49) |
| CAP-064 obligations | Day-1, except the escalation ladder: Post-launch |
| CAP-070 restoration | Post-launch |
| CAP-081 Communication | Day-1, except channel selection, deferral and re-presentation: Post-launch |
| CAP-092 explanation | Day-1, except historical reconstruction: Post-launch |
| CAP-093 Evidence Packages | North Star (OD-40, since resolved by DL-135) |

**Owner choice inside DEC-01:** confirm these 11 as Release 1.0, or defer named ones explicitly. A
deferral is a new release decision; the blueprint does not make it.

---

## 4. Explicit Release 2.0 deferrals (Deliverable C)

| Capability | Class | Evidence |
|---|---|---|
| CAP-160 Extended Intelligence (appliance, knowledge store, inference, governed ingestion, lifecycle) | **R2-COMMITTED** | Owner statements 2026-12-15 (rank 1); DL-131 and DL-153 make it a separate product |
| CAP-165 Advanced Analytics | **R2-COMMITTED** | Owner statement 2026-12-15 (rank 1) only; no definition or record found (GAP-29) |
| CAP-162 Core-side Extended Intelligence boundary (IF-11 contract, authorization, governed context, correlation, unavailable handling) | **R2-DEPENDENCY** (a Release 1.0 deliverable) | Owner: "RELEASE 1.0: Required interface and architectural boundary. RELEASE 2.0: Extended Intelligence implementation." DL-41, DL-81, DL-93, DL-131 |

### Extended Intelligence: what Release 1.0 must provide

Release 1.0 must provide Core-side Foundation responsibilities. None of them needs the appliance to
exist:
- the versioned IF-11 contract (version, timeout, failure vocabulary, revocation, provenance);
- Identity Assertion and Operational Trust decisions for Person and purpose (CAP-030, CAP-041);
- the General Reasoning authorization model (CAP-042);
- Person external-resource associations for source scope (CAP-022);
- DL-104 correlation identifiers in every Explainability Record (CAP-090, CAP-091);
- Concierge request coordination (CAP-080);
- DL-41 "unavailable" handling, which is the absence behaviour.

### Extended Intelligence: what stays in Release 2.0

These stay with Extended Intelligence, outside Core:
- the appliance and its inference environment;
- the independent knowledge store, which never moves into Core;
- governed ingestion;
- authorized knowledge exchange;
- the independent lifecycle.

### Advanced Analytics: what the evidence shows (directive §7)

| Item | Finding |
|---|---|
| Capability definition | **None found** in any workspace repository or issue |
| Original release decision | **Not found.** The only evidence is the Owner's statement of 2026-12-15 that it "was explicitly excluded from Release 1.0 and assigned to Release 2.0" |
| Current decision status | Owner statement; no ledger entry |
| Dependencies | Cannot be determined without a definition |
| Required Release 1.0 Foundation interfaces | Cannot be derived. Candidate dependencies (Historical Truth, CAP-051; Explainability Record access, CAP-091) are **UNVERIFIED** and are not recorded as R2-DEPENDENCY |
| Release 2.0 implementation responsibilities | Undefined |
| Relevant contracts, tests, issues | None |

"Analytics" appears in the repository only in two places:
- the native Home Assistant `analytics` integration, in Reference Home discovery documents;
- a use DL-133 prohibits for conflict-retained payload.

The blueprint does not reclassify Advanced Analytics, invent a definition, or implement it. DEC-23
asks the Owner for the record or a definition.

---

## 5. Release 3.0 commitments and extension boundaries (Deliverable D)

**There is no explicit Release 3.0 commitment** (R3-COMMITTED: none). No feature roadmap is created to
fill the diagram.

**Governed architectural extension points:**

| Extension point | Governed basis | Class |
|---|---|---|
| Additional Editions (another Layer 0 platform) | DL-153: "another platform may supply Layer 0 only through a separately governed edition with its own mapping, compatibility review, and acceptance"; DL-20 vendor-agnostic | **R3-EXTENSION** (CAP-153) |
| Per-capability execution host | DL-50: "a capability may declare an execution host". Already used by the Voice Evidence App, so it is a Release 1.0 mechanism, not a Release 3.0 feature | Release 1.0 mechanism |
| Versioned interfaces | IF-01 – IF-14 in [interfaces.json](registers/interfaces.json); IF-11 is versioned by requirement | Future-compatibility requirement, not a feature |

The first draft put CAP-033 (runtime matching and plurality) and CAP-150 (Home Intelligence) in
Release 3.0. Both moves are corrected:
- CAP-033 is governed by accepted DL-144 and DL-147, so it is Release 1.0.
- CAP-150's placement needs Owner evidence (UNVERIFIED; DEC-22).

---

## 6. Exploratory material

| Item | Class | Why |
|---|---|---|
| CAP-163 Extended Intelligence directional capability families (local AI reasoning, document semantic ingestion, correspondence, calendar and financial intelligence) | **EXPLORATORY** | DL-131: non-committal; no implementation or connector authorized. Extended Intelligence itself is Release 2.0; these families are not committed |
| home_steward scenarios and research (535 of its 710 files carry a status marking them proposed, vision, draft or awaiting acceptance; [cross-repository.json](registers/cross-repository.json)) | EXPLORATORY | Scenario documents describe themselves as "not architecture, a roadmap or delivered functionality" |
| #186 Household Knowledge Provider mechanics, #187 generated-behaviour mechanics, #190 Home Intelligence mechanics | EXPLORATORY | Open non-decision research issues |

---

## 7. Excluded from V1, conflicting and unverified

| Capability | Class | Evidence |
|---|---|---|
| CAP-034 passive conversation-state evidence | UNASSIGNED | DL-50: North Star, no implementation authorised |
| CAP-083 compound intent | UNASSIGNED | DL-80: zero V1 implementation authorized |
| CAP-151 Household Knowledge Provider pipeline | UNASSIGNED | DL-81: no V1 implementation mandate |
| CAP-152 generated behavior authoring | UNASSIGNED | DL-83: zero V1 implementation authorized |
| CAP-161 private coding AI appliance boundary | UNASSIGNED | Owner statement; no record (GAP-05) |
| CAP-150 Home Intelligence hosting | UNVERIFIED | DL-86: optional product, never required; release unstated |
| CAP-180 distribution repository split | UNVERIFIED | #210: a gate before Marketplace catalog submission; whether Release 1.0 includes submission is undecided |
| CAP-010 individual Place recovery | UNVERIFIED | DL-179 M-5: directed, not authorized, requirement not written |
| CAP-112 Room configuration consolidation | CONFLICTING (resolved 2026-12-19: R1-FOUNDATION, DL-191) | Owner target versus DL-151, #162 decision B and DL-179, which "stand unchanged until the Owner decides"; the Owner decided DEC-03 (DL-191), which amends them |

The four UNASSIGNED items excluded from V1 are not Release 2.0 by inference. Assigning them is DEC-22.

---

## 8. Reconciliation of the first draft (Deliverables E and F)

### Recalculated counts

| First-draft class | Count | Now |
|---|---|---|
| 1.0 FOUNDATION | 19 | 17 R1-FOUNDATION · 1 R1-COMMITTED (CAP-170) · 1 CONFLICTING (CAP-112) |
| 1.0 REQUIRED | 14 | 12 R1-COMMITTED · 2 R1-FOUNDATION (CAP-140, CAP-190) |
| Post-launch | 4 | 4 R1-COMMITTED (CAP-023, CAP-031, CAP-032, CAP-070) |
| 2.0 REQUIRED | 2 | 1 R2-COMMITTED (CAP-160) · 1 R1-COMMITTED (CAP-042) |
| 3.0 EXTENSION | 2 | 1 R1-COMMITTED (CAP-033) · 1 UNVERIFIED (CAP-150) |
| UNRESOLVED / UNASSIGNED | 15 | 11 R1-COMMITTED · 1 R1-FOUNDATION (CAP-011) · 2 UNVERIFIED (CAP-010, CAP-180) · 1 UNASSIGNED (CAP-161) |
| New entries | 12 | 4 R1-COMMITTED · 1 R2-COMMITTED · 1 R2-DEPENDENCY · 1 R3-EXTENSION · 1 EXPLORATORY · 4 UNASSIGNED |

**Totals now (68 capabilities):**

| Class | Count |
|---|---|
| R1-FOUNDATION | 20 |
| R1-COMMITTED | 34 |
| R2-COMMITTED | 2 |
| R2-DEPENDENCY | 1 |
| R3-COMMITTED | 0 |
| R3-EXTENSION | 1 |
| EXPLORATORY | 1 |
| CONFLICTING | 1 |
| UNVERIFIED | 3 |
| UNASSIGNED | 5 |

### The 55 warnings

The first validator run produced 55 "release UNRESOLVED" warnings, one for every first-draft
capability except CAP-160. Each was reviewed against its ledger entries:

| Outcome | Count | Capabilities |
|---|---|---|
| Committed Release 1.0 requirement (R1-COMMITTED) | 30 | All R1-COMMITTED entries except the four new ones |
| Foundation for Release 1.0 (R1-FOUNDATION) | 20 | All R1-FOUNDATION entries |
| Conflicting evidence | 1 | CAP-112 |
| More evidence needed | 3 | CAP-010, CAP-150, CAP-180 |
| Genuinely missing decision | 1 | CAP-161 |
| Explicit Release 2.0 or 3.0 deferral; exploratory | 0 | None of the 55 |

**50 warnings are resolved by evidence and 5 remain.** The validator no longer warns on resolved
classes. It still warns on every CONFLICTING, UNVERIFIED or UNASSIGNED entry (9 now), on every Release
1.0 entry that differs from a Season 1 class (11), and on capabilities with no work package. No warning
was suppressed without its cause being resolved.

---

## 9. Release-status lifecycle and release gates (existing governance)

[Distribution and quality standard](../governance/home-assistant-distribution-and-quality-standard.md)
§11 already governs how a release advances:
- **The lifecycle:** Development → Private Preview → Public Preview → Release Candidate
  ("feature-complete for the stated scope") → Production.
- **One step at a time:** status advances one step at a time, never skipped.
- **Owner decision required:** status advances "only through an explicit governed Owner decision".
- **Current status:** Development.

The consolidated mapping supplies the "stated scope" a Release Candidate needs for Release 1.0. Three
gates already apply:
- Gold (DL-155, §6.1);
- #210, before Marketplace catalog submission;
- the Native-First Deviation Approval Gate (DL-175, §6.2).

---

## 10. Revised DEC-01 package (Deliverable G)

**Revised scope.** DEC-01 is no longer "define Releases 1.0, 2.0 and 3.0". It is **formal approval of
the consolidated release roadmap derived from existing governed decisions**. It does not reopen any
existing commitment.

| Part | Content |
|---|---|
| Existing commitments | Section 2, category A |
| Proposed consolidated mapping | Sections 3 – 7; [capabilities.json](registers/capabilities.json) |
| Genuine conflicts | GAP-31 (11 Season 1 differences); CAP-112 (persistence target, decided in DEC-03) |
| Missing decisions | DEC-23 Advanced Analytics; DEC-22 placement of V1-excluded and unplaced items, including whether Release 1.0 includes Marketplace catalog submission |
| Owner approval required | Approve the mapping, or approve it with named deferrals; then record it in the ledger. Until then nothing in this document is an accepted roadmap |

The full decision analysis and the recommended sequence are in
[owner-decision-package.md](owner-decision-package.md).
