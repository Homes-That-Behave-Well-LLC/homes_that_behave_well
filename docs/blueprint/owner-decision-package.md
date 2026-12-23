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

<!-- generated:owner_decisions -->
### 1. DEC-03 — Core configuration persistence and cross-store consistency (review D1-D3)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-08, GAP-34
- **Governing requirement:** DL-151 placement row (Room / Merged-Room configuration -> Config Subentry); #162 Owner decision B; DL-179 snapshot design; ledger note recording the Owner's target of integration-owned storage (review Part XXV)
- **Alternatives:** A. Keep Room and Merged Room config subentries: Supported, but each subentry is a separately added, changed and removed row on the entry page (NF-4): it fails the one-gear target, keeps a second Room workflow, and has no home for People; B. Everything in config entry options: Every edit rewrites core.config_entries and reloads the entry; no migration; no lifecycle partition; C. One Store for configuration and trust: Recovery would filter authority from a mixed file; trust failure would block configuration; D. Three Stores: htbw.household, htbw.people, htbw.trust (5f2a03e): Workable, but adds cross-store references and a second commit and corruption path with no lifecycle difference (store_alternatives); D2. Two Stores: htbw.household with a private Person partition, and htbw.trust: Recommended: the fewest files that keep the one lifecycle boundary that matters, configuration (recoverable) against authority (never recovered); E. One Store per Place or Person record: Many files; Merge membership and Person-to-Place references would span files
- **Recommendation:** D2. One household config entry (no subentries) for installation and provider-connection settings, with a household-level reconfigure step. Configuration in htbw.household (private=True: Home, Places, Merged Places, vocabulary, commissioning, Room Interaction, environmental authority, Delivery Surface declarations and the Person partition); authority in htbw.trust (private=True). Recovery evidence stays in the OWNER ACCEPTED Store htbw.merged_place_recovery, with its schema versioned forward. Every Store uses atomic_writes=True, a schema version with a migrate function, a generation counter and an initialization marker in the entry. Consistency follows CR-1 to CR-9: one owner per fact, one verified commit per operation, pending follow-ups in the committed write, references checked when read, no cross-store transaction. Corruption follows C1 to C10: a marked Store that loads as None is never treated as a fresh install; Core writes nothing, raises ConfigEntryError and offers governed recovery through Repairs; Home Assistant's .corrupt copy is never read or touched. (Foundation decision package, foundation-decision-package.md, 2026-12-16; PROPOSED)
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-112, CAP-003, CAP-004, CAP-009, CAP-012, CAP-021 to CAP-025, CAP-082)
- **Consequence of deferral:** WP-13 stays blocked, so the formal Slice 2 review (WP-15), People Slice 3 and every later phase wait
- **Critical-path impact:** On the critical path: first decision
- **Exact Owner approval required:** I approve DEC-03 option D2: one household config entry without subentries; configuration in htbw.household with a private Person partition; authority in htbw.trust; recovery evidence in htbw.merged_place_recovery with its schema versioned forward; the consistency contract CR-1 to CR-9; and the corruption protocol C1 to C10. I approve the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and the subentry-deletion trigger) and the Room Configuration contract paragraph, as listed in the amendment table. I confirm that Store placement is a Native-First assessment (a supported helper), not a DL-175 deviation. I understand that the P-09 acceptance continues for the current implementation and that the adapted recovery trigger needs my runtime acceptance after implementation.

### 2. DEC-05 — Individual Place recovery (review D5)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-09, GAP-39
- **Governing requirement:** DL-179 section 5 (M-5 direction) and Not authorized list
- **Alternatives:** Merged Places only (today): Leaves Places and People unprotected; the subentry trigger disappears with DEC-03; Every configuration record kind, never trust: Recommended; Include htbw.trust: Rejected: configuration recovery is not authorization recovery
- **Recommendation:** Extend the OWNER ACCEPTED Configuration Recovery Foundation to every record in htbw.household, keeping M-1 to M-4 semantics (snapshot, fingerprint, Repairs, explicit Restore or Remove permanently, validation, verification). Triggers: native Area or Person deletion, Store loss (C2), incomplete operations. Never restore revoked permissions, consent, credentials, provider access, voice authorization, delegated access or native User privileges. (Foundation decision package, foundation-decision-package.md, 2026-12-16; PROPOSED)
- **Dependencies:** DEC-03
- **Release impact:** CAP-010 is UNVERIFIED until decided
- **Consequence of deferral:** Individual Places stay unprotected against native subentry deletion while subentries hold them
- **Critical-path impact:** Not blocking if decided with DEC-03
- **Exact Owner approval required:** I approve DEC-05: configuration recovery for Places, Merged Places and People as in the recovery table, keeping DL-179 M-1 to M-4, with the subentry trigger replaced; recovery never restores the listed authorization items. P-09 remains accepted for the current implementation until I accept the adapted behaviour at runtime. I also approve the authorization-restore integrity contract (authorization-restore-integrity.md, version 0.2.0), which applies the restore model I set out in DL-189: a restore marker written through Home Assistant's backup hooks; a revocation reference on the household's Connected Storage that records only trust heads, Core authorization revocations, household-policy narrowings, erasures and backup markers, never grants and no Voice Evidence-specific records; and a reconciliation gate, run before capability storage is provisioned again, that blocks known-revoked restored grants without waiting for acknowledgement, restores unknown cases as they were with a review notice, and keeps sensitive permissions inactive on contradictory, untrustworthy or unavailable evidence for the authorizations concerned. Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint; restored consent never recreates a deleted Voiceprint; known revocations are re-applied through the existing revocation and deletion lifecycles. I approve placing the revocation reference on Connected Storage for this use case only.

### 3. DEC-04 — Removal semantics (extends review D4)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-10
- **Governing requirement:** DL-45, DL-47, DL-92, DL-132, DL-136, DL-179 M-6; DL-184 (Owner direction)
- **Alternatives:** Remove everything Core ever wrote: Would also erase historical Explainability evidence and App and appliance data, against the Owner direction; Remove configuration, recovery evidence, authorization and Core's operational records; history follows its own retention and erasure: Recommended; the Owner direction of 2026-12-19 (DL-184); needs the DL-92 removal amendment; Matrix with household keep-or-erase choice for trust and governed records: Superseded by the Owner direction; Remove nothing: Leaves Core configuration and authorization behind
- **Recommendation:** Adopt the removal matrix as revised by the Owner direction: configuration (RM-1), recovery evidence (RM-2), Core's entities, devices, Repairs and labels (RM-3) and trust records (RM-4) are deleted when Core is removed; Core's governed operational records end with Core and are deleted, their explanatory content already held by Explainability (RM-5); the Core outbox is drained when possible and deleted, with undelivered records reported (RM-5); historical Explainability evidence stays with the Explainability service under its own retention and household-directed erasure (RM-5, RM-6); App and appliance data are deleted only on an explicit household request (RM-7, RM-8). Reinstall never re-applies configuration or authorization and never adopts historical evidence as active configuration. (Foundation decision package, foundation-decision-package.md, revised 2026-12-19 to the Owner directions of DL-184; PROPOSED)
- **Dependencies:** DEC-03
- **Release impact:** Release 1.0 Gold evidence (CAP-131)
- **Consequence of deferral:** WP-72 stays blocked; Gold removal evidence incomplete
- **Critical-path impact:** Shapes WP-13; decide with DEC-03
- **Exact Owner approval required:** I approve DEC-04: the removal matrix RM-1 to RM-8 and the removal rules as revised to my direction of 2026-12-19; RM-9 (the authorization revocation reference, approved with DEC-05 in DL-190); and the amendment of DL-92's removal sentence as listed in the ledger amendment table.

### 4. DEC-16 — HA-DEV clean baseline scope and execution authorization

> **Status note.** Owner, 2026-12-20 (Issue #232): the experimental HA-DEV Room configuration is disposable and is not migrated; unrelated configuration, Voice Evidence enrollment data and Voiceprints, connected-storage contents and Production are preserved; new configuration is commissioned under the Foundation architecture. The Owner had already deleted the experimental entry; the controlled reset is no longer required and is not performed (Owner update, DL-201 section 3). DL-197 stands.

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

> **Status note.** Owner, 2026-12-22 (Issue #226): 59.1(a) a stored Primary Authority record per Place and Environmental Purpose in htbw.household, chosen by an administrator in the Core Places UI (Setup); a Physical Place's Temperature and Humidity stay native (DL-157); a sole eligible source may be recorded when the Place is saved; no silent replacement; an unavailable selection is kept and reported; Secondary/Corroborating and Explicit Exclusion stay open Release 1.0 obligations. 59.2(a) a Merged Place selects one constituent source per purpose, Temperature and Humidity included, in its own record; Unmerge removes it and copies nothing. 59.3(a) the air-Q mold-free index as a Provider-Derived Environmental Indicator, higher is better; the Asset Intelligence heuristic is untouched. 59.4(b) no editing surface for function names or default removal. 59.5 obsolete Reconfigure Room wording corrected (DL-191). P-06 and P-07 not implemented under WP-12.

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

> **Status note.** Owner, 2026-12-22 (Issue #226): the bounded narrow-screen correction of review section 190 is authorized: no horizontal page scrolling and no clipped destination down to 320 px, light and dark; every destination reachable by pointer and keyboard with the current one indicated; limited to the overflowing navigation element, the Home Assistant Design System and the existing compact menu; desktop and tablet behaviour preserved where the navigation fits. Completion needs Owner runtime acceptance on HA-DEV.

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

> **Status note.** Owner, 2026-12-22 (Issue #226): outcome C. reconfiguration-flow is recorded EXEMPT under the official exception 'Integrations without settings in their config flow are exempt from this rule.', for the current configuration model only: the config entry holds no household-entered setup data; the DL-145 retention choice is an optional household setting changed through Integration Settings; connection data is reconciled through discovery. NF-5 stays authoritative for future household-entered connection configuration; a native reconfigure flow becomes required when the entry holds such data, at the latest with IF-11 appliance pairing. WP-14 is governance only. No Gold claim.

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

> **Status note.** Owner, 2026-12-23 (Issue #226): "DEC-06: KEEP" "The Owner approves retaining Home Assistant's native Add hub button." "Do not implement custom hiding behavior." "Preserve the existing duplicate-configuration refusal and Voice Evidence reconnection compatibility." No code change (ADX-17).

- **Timing:** IMPLEMENTATION NOW · **Gaps:** none
- **Governing requirement:** #226; DL-172
- **Alternatives:** Keep; Remove
- **Recommendation:** Keep
- **Dependencies:** none
- **Release impact:** Release 1.0 foundation (CAP-110)
- **Consequence of deferral:** Slice 2 review leaves one UI question open
- **Critical-path impact:** Minor; part of the Slice 2 review
- **Exact Owner approval required:** Keep or remove the Add hub

### 9. DEC-08 — People boundary: Person configuration in htbw.household, authority in htbw.trust (review D8)

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-40
- **Governing requirement:** DL-151; DL-179 section 9 (future People direction)
- **Alternatives:** Person partition of htbw.household plus htbw.trust: Recommended: no duplicate authority; erasure is one commit plus idempotent follow-ups; htbw.people holding configuration and associations (5f2a03e): Associations would be recovered with configuration, restoring access the household may have revoked; Person config subentries: Rejected: visible per-Person rows
- **Recommendation:** Assign every People item as in the People boundary table (15 rows: 13 after the Owner-directed review and 2 proposed under DL-187): Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association) in the private Person partition of htbw.household; consent, external-resource associations, General Questions authorization, delegated access and voice authorization in htbw.trust; Identity Assertions in htbw.identity, captured into Explainability; Voiceprints in the App; native Person and User read by reference and never written by Core. (Foundation decision package, foundation-decision-package.md, revised 2026-12-19 to the Owner directions of DL-184; PROPOSED)
- **Dependencies:** DEC-03
- **Release impact:** Release 1.0 foundation (CAP-020, CAP-021)
- **Consequence of deferral:** People Slice 3 design cannot start
- **Critical-path impact:** Before WP-20
- **Exact Owner approval required:** I approve DEC-08: the People boundary table, with Person configuration in the private Person partition of htbw.household and every access-granting record in htbw.trust, never recovered; and the amendment of DL-151's Person placement row.

### 10. DEC-01 — Approve the consolidated release roadmap derived from existing governed decisions

> **Status note.** 2026-12-16: the Owner recorded the Release 1.0 default as the governing planning baseline (DL-181) and directed that existing committed requirements are not reclassified. DEC-01 is narrowed to placing the open-release features: CAP-112 (CONFLICTING); CAP-010, CAP-150, CAP-180 (UNVERIFIED); CAP-034, CAP-083, CAP-151, CAP-152, CAP-161 (UNASSIGNED; DEC-22 covers the four V1 exclusions).

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** GAP-01, GAP-14, GAP-31
- **Governing requirement:** Owner release direction 2026-12-15; DL-50, DL-80, DL-81, DL-83, DL-131, DL-153, DL-155; distribution and quality standard sections 6 and 11; #210
- **Alternatives:** Approve the mapping in release-reconciliation.md as recorded; Approve with named deferrals (for example items the Season 1 snapshot called Post-launch, GAP-31); Reject and supply a different consolidation
- **Recommendation:** Approve the mapping, deciding the 11 GAP-31 items explicitly; it does not reopen any existing commitment
- **Dependencies:** none
- **Release impact:** Fixes the Release 1.0 baseline (54 capabilities as proposed)
- **Consequence of deferral:** Planning continues on the PROPOSED mapping; release readiness cannot be assessed against an approved scope
- **Critical-path impact:** Not blocking PH-1 (approved under #226); needed before PH-2 commitments and any release-status advance
- **Exact Owner approval required:** Place the open-release features named in status_note (or confirm they stay open); the Release 1.0 baseline itself is already governed by DL-181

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

### 14. DEC-09 — Explainability evidence memory: Core reconstruction and the optional Explainability App

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-03, GAP-18, GAP-38
- **Governing requirement:** DL-73, DL-92, DL-129, DL-137, DL-151, DL-184, DL-185 and DL-186 (Owner directions); connected-storage.md
- **Alternatives:** A. Embedded SQLite inside Home Assistant (Core opens the repository in the configuration directory): Least to install, but the repository shares Home Assistant's process, disk and failure domain; multi-year growth lands in every Home Assistant backup (against DL-137's backup-size sentence); long-horizon and Release 2.0 queries compete with the event loop's executor; retention and indexing work runs inside Home Assistant. Kept for the outbox only.; B. Optional BehavesWell Explainability App using SQLite (recommended for Extended Explainability): Separate process and lifecycle on the App's local storage; SQLite (DL-137) in WAL mode with full synchronous commits and a single writer; readers do not block the writer; no server to administer, no host packages; included in native Home Assistant backups through a consistent snapshot taken in backup_pre. Optional (DL-185): Core works without it. Limits: one writer (adequate for a household's write rate, to be measured); analytical scans share the process, so Release 2.0 workloads are bounded by the performance plan.; C. Dedicated BehavesWell Explainability service using PostgreSQL: Strong concurrency and analytical SQL, but a database server to operate inside the App: memory footprint, tuning, and major-version upgrades that need a dump and restore or pg_upgrade on household hardware. No evidence shows the household write rate needs it. Held as the measured fallback: the service interface hides the engine, so moving to C changes no contract.; D. Other: live SQLite on Connected Storage, Store-helper JSON segments, a time-series or analytical engine: Live database on network storage is rejected by Owner direction without a verified justification (NF-12, GAP-03); JSON segments give no transactions and scan-only retrieval; a time-series or columnar engine suits Release 2.0 analytics but not record retrieval and adds a second engine. No material advantage shown.; E. Durable local outbox in Core (Mode B only, evaluated with A to D): Exists only while the App is enabled: a bounded SQLite file in the configuration directory, written in an executor with full synchronous commits; the commit is the DURABLY COMMITTED point that gates sensitive actions in Mode B; delivered in order with idempotent, acknowledged upserts; deleted on acknowledgement and when the App is disabled. Not a repository: it answers no historical query, performs no analysis and cannot replace the App.; F. Core reconstruction only (Mode A, always present): Approved canon, not built (DL-129 clause 10, DL-73, DL-137 on-demand origin): explanations reconstructed on demand from Home Assistant evidence and Core's governed records, labelled by provenance, limited by Home Assistant's retention, with Unknown stated. Needs no App and no outbox. Not historically independent, so it does not satisfy DL-184's long-term evidence memory by itself; it is the household's default and the fallback whenever the App is absent or unavailable.
- **Recommendation:** Approve F as Core Explainability (Mode A) and option B with the outbox E as optional Extended Explainability (Mode B). Core always explains, reconstructing on demand from the evidence available and labelling every statement as repository-backed, Core record, reconstructed or unknown; it never presents reconstruction as repository-backed. The optional BehavesWell Explainability App, packaged like Voice Evidence and developed in this repository, holds a SQLite repository on its local storage, fed by Core's durable outbox with acknowledged, idempotent delivery; it is protected by native Home Assistant backup with a consistent SQLite snapshot prepared in backup_pre; no BehavesWell backup scheduler, no live database on Connected Storage. Six availability states, each with defined Core behaviour and household status. Records follow the change-audit contract (changed fields only, Asset Intelligence compatible) with the retention-bound baseline (RD-4). Sensitive actions require a committed governed record in either mode (X-2; RD-5). Retention settings stay in Core under DL-137, enforced by the App; no new timeframe. The performance thresholds are proposals the Owner sets after measurement. (Foundation decision package, foundation-decision-package.md, revised 2026-12-19 to the Owner directions of DL-184 and DL-185; PROPOSED)
- **Dependencies:** DEC-23
- **Release impact:** Release 1.0 (CAP-091, CAP-090)
- **Consequence of deferral:** WP-30 cannot start; PH-3 waits
- **Critical-path impact:** Before WP-30
- **Exact Owner approval required:** I approve DEC-09: Explainability as the Home's governed evidence memory in two modes. Core Explainability, always present, reconstructs explanations on demand from available evidence and labels every statement's provenance. Extended Explainability is the optional BehavesWell Explainability App, a Home Assistant App with a SQLite repository on its local storage (option B), fed by Core's durable outbox with acknowledged, idempotent delivery only while the App is enabled (E), protected by native Home Assistant backup with a consistent snapshot, never with a live database on Connected Storage. I approve the six availability states and the Core fallback, the evidence lifecycle, the change-audit contract and retention-bound baseline, the failure policy as I directed with RD-4 and RD-5 as I directed (DL-186), the amendments to DL-92, DL-129 clauses 1, 2, 7 and 11 and DL-137 as listed (LA-1 to LA-7), and the performance acceptance plan. Packaging Explainability as an App and the outbox file are the Native-First deviations this approval covers, both for Extended Explainability only. I will set the numeric thresholds after measurement.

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
- **Alternatives:** Define IF-11 now, implement the appliance in Release 2.0: Recommended; Defer the interface to Release 2.0: Rejected: Release 2.0 would redesign Core authorization and Explainability
- **Recommendation:** Approve IF-11 as a Release 1.0 deliverable with the twelve-topic additions and the eight Release 1.0 contracts, tested against a stub appliance. The appliance never reads Core storage or the archive; it asks for evidence through an authorized request. The coding AI appliance gets no pairing or household data unless the Owner authorizes a specific governed source. (Foundation decision package, foundation-decision-package.md, 2026-12-16; PROPOSED)
- **Dependencies:** DEC-01
- **Release impact:** Release 1.0 R2-DEPENDENCY (CAP-162); Release 2.0 (CAP-160)
- **Consequence of deferral:** Release 2.0 may require Core rework
- **Critical-path impact:** Before WP-80
- **Exact Owner approval required:** I approve DEC-10: IF-11 with the additions in the IF-11 review table and the eight Release 1.0 contracts, and the coding AI appliance boundary as stated.

### 17. DEC-12 — Automation output catalog principles; Delivery Surface declaration placement; acknowledgement verification

- **Timing:** INTERFACE NOW, IMPLEMENTATION LATER · **Gaps:** GAP-07, GAP-17, GAP-24
- **Governing requirement:** DL-46, DL-53, DL-55, DL-114, DL-156
- **Alternatives:** Expose every internal fact as an entity: Rejected by DL-61 and privacy; Catalog rule plus native shapes: entities for durable state, event entities for momentary signals, actions for commands, devices to anchor them: Recommended; Custom bus events only: Rejected: not discoverable in the automation editor; no entity lifecycle
- **Recommendation:** Approve the catalog: Room Environmental Status and completeness on Place service devices, Asset At Risk on Asset Devices (meaning pending OD-98), a Communication outcome event entity, operational readiness diagnostics, the htbw.send_communication action and Repairs. No Person environmental entity until DEC-20, and no identity entity, because Home Assistant cannot limit entity visibility to authorized users. (Foundation decision package, foundation-decision-package.md, 2026-12-16; PROPOSED)
- **Dependencies:** DEC-21
- **Release impact:** Release 1.0 (CAP-122, CAP-082)
- **Consequence of deferral:** WP-41 stays UNRESOLVED
- **Critical-path impact:** Before WP-41
- **Exact Owner approval required:** I approve DEC-12: the automation catalog AC-01 to AC-10, the device anchoring, the event entity for outcomes and the withholding of AC-03 and AC-05.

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

### 23. DEC-24 — Approve the Foundation architecture as the design basis for implementation

- **Timing:** FOUNDATIONAL DECISION NOW · **Gaps:** none
- **Governing requirement:** Owner directive 2026-12-16 (Foundation architecture, sections 32 and 33); DL-175, DL-180, DL-181, DL-182
- **Alternatives:** Approve as recommended: Recommended once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided; Approve with amendments: Each amendment is applied to foundation.json and re-validated; Reject: Foundational implementation stays paused
- **Recommendation:** Approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md and foundation.json) once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided and ledger amendments LA-1 to LA-7 are approved; the Owner directions of DL-184 and DL-185 already settle X-2, X-3 and the optional App. OD-36 and OD-98 do not block it (DEC-24 readiness in the decision package). Then finalize the development sequence, starting with WP-13A. (Foundation decision package, foundation-decision-package.md, revised 2026-12-19 to the Owner directions of DL-184 and DL-185; PROPOSED)
- **Dependencies:** DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10, DEC-12
- **Release impact:** Release 1.0 Foundation; Release 2.0 boundary; Release 3.0 extension rules
- **Consequence of deferral:** Foundational implementation stays paused; the development sequence cannot be finalized
- **Critical-path impact:** On the critical path: gates F1 (WP-13) and the final development sequence
- **Exact Owner approval required:** I approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md, and registers/foundation.json at commit def35ef7a1f989b45f565cfd6a923c9ff355ae46), as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 (DL-190 through DL-196), and read with DL-197, as the design basis for implementation. Where these documents differ, the Decision Ledger and accepted contracts prevail, followed by the decision package. This approval establishes the architecture baseline for refactoring existing BehavesWell Core implementations and completing the governed Release 1.0 scope. Open decisions remain governed and must be resolved before implementing the specific behavior they control. An unrelated open decision does not block implementation work whose requirements and contracts are already settled. This approval does not constitute runtime acceptance and does not authorize Production deployment, Production data deletion, Production migration, or Production configuration changes.
<!-- /generated:owner_decisions -->
