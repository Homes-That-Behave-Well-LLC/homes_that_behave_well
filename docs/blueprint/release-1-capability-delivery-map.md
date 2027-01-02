# Release 1.0 Capability Delivery Map

> **Document status: Operational — delivery plan for the remainder of BehavesWell Core Release 1.0,
> prepared under the Owner's directive "CREATE THE RELEASE 1.0 CAPABILITY DELIVERY MAP" (2026-12-22,
> Issue #226); approved by the Owner on 2026-12-22 as the delivery organization for the remaining
> Release 1.0 work ([DL-221](../governance/decision-ledger.md)).** Creates no architecture authority,
> requirement, decision, acceptance or authorization. The [decision ledger](../governance/decision-ledger.md), accepted
> contracts, [foundation-architecture.md](foundation-architecture.md) and the
> [Release 1.0 Implementation Baseline](release-1-implementation-baseline.md) prevail
> ([authority order](../governance/authority-order.md)). Milestones are curated in
> [registers/delivery-milestones.json](registers/delivery-milestones.json); every table between
> `generated` markers is rebuilt by `python scripts/blueprint/blueprint.py inventory` into
> [registers/release-1-delivery-map.json](registers/release-1-delivery-map.json), which maps every
> requirement to its milestone. Version 0.22.0, 2026-12-28 (DL-243: the Home's resources and AI source in Core Settings, one conversation agent per permitted Person and one for Guest; BW-REQ-2390 to BW-REQ-2395 under CAP-012 and BW-REQ-2396 to BW-REQ-2405 under CAP-042; nothing accepted); 0.21.0, 2026-12-28 (DL-242: the capability catalog derived from the integrations installed in Home Assistant, each capability Person- or Place-scoped, Capability permissions listed alphabetically, the Home mailbox and calendar defined in Core Settings and each Person's own connections; BW-REQ-2379 to BW-REQ-2385 under CAP-041 and BW-REQ-2386 to BW-REQ-2389 under CAP-012; CAP-012 (WP-25, WP-26) and the Person Setup part of WP-83 moved from MS-4 to MS-2; GAP-56 allocated to MS-3 and WP-53; nothing accepted); 0.20.0, 2026-12-28 (DL-241: the reviewed Core 0.18.0 functionality Owner accepted, the Framework-aligned Places and People pages and Room Posture (BW-REQ-2325 to BW-REQ-2327 and BW-REQ-2336 to BW-REQ-2338), GAP-54 Owner accepted; BW-REQ-2371 to BW-REQ-2377 under CAP-041 and WP-24 and BW-REQ-2378 under CAP-021 and WP-21 give the Framework presentation its requirement identity; the Room Status refinement built in Core 0.19.0, not accepted; no milestone closed, no new work package); 0.19.0, 2026-12-28 (DL-240: BW-REQ-2345 to BW-REQ-2353 under CAP-041 and WP-24, BW-REQ-2354 to BW-REQ-2358 under CAP-092 (Explainability milestone, WP-30B, WP-30D, WP-32), BW-REQ-2359 to BW-REQ-2363 under CAP-021 (WP-21, WP-22), BW-REQ-2364 to BW-REQ-2370 under CAP-042 (WP-83); GAP-44, GAP-49, GAP-50 and GAP-55 resolved, GAP-54 corrected in Core 0.17.0, GAP-56 recorded without allocation; no new work package, no release change, nothing accepted); 0.18.0, 2026-12-28 (DL-239, documentation only: BW-REQ-2339 to BW-REQ-2344 under CAP-041 and WP-24 (Core Settings ownership, Explainability settings scope, the shared capability model, Person Setup eligibility, the Permission Change Impact Review, generic AI capability identities), the Framework-aligned section standard allocated to the packages that own each section, defect GAP-54 and open decisions GAP-55 and GAP-56 recorded; no new work package, no release change, nothing accepted); 0.17.0, 2026-12-28 (DL-238: the Owner's GAP-52 and GAP-53 resolutions, the current Room Posture kept in htbw.truth and restored at a restart without replay, a Merged Place and its Areas sharing one Posture chosen by the household where they differ, Unmerge keeping each Posture; BW-REQ-2325 and BW-REQ-2327 amended, BW-REQ-2336 to BW-REQ-2338 traced to MS-1; GAP-52 and GAP-53 resolved; Core 0.16.0 not Owner accepted; 0.16.0, 2026-12-28 (DL-237: one capability catalog shared by Room Vocabulary and Function Permissions with View and Take Action applicability, administrator Refresh Capabilities that never grants, Guest the default role of a Person with none, role-level caretaker eligibility, Function Permissions as Can view and Can control cards with one Save and Cancel; BW-REQ-2320 and BW-REQ-2321 reassigned to CAP-041; Core 0.15.0 not Owner accepted; 0.15.0, 2026-12-28 (DL-236: Room Posture configuration and interaction, the household vocabulary in Core Settings, Use Room Postures per Place, the current Posture in the Overview authorized by the Room Posture function, Settings cards saving independently; BW-REQ-2323 to BW-REQ-2329 traced to MS-1; GAP-52 and GAP-53 open; Core 0.14.0 not Owner accepted; 0.14.0, 2026-12-27 (DL-235: household roles and function-first view and control permissions in Core Settings, the Guest role profile, a chosen caretaker manages Voice Identity consent through an issued grant, Save and leave asks before removing a caretaker; BW-REQ-2318 to BW-REQ-2322 traced to WP-21 and WP-24, BW-REQ-2115 and BW-REQ-2123 amended; WP-24 IN PROGRESS; Core 0.13.0 not Owner accepted; 0.13.0, 2026-12-27 (DL-234: Person Setup Care and responsibility as three direct controls, Role, Minor and Caretaker, with one protected Save; caretaker-managed consent derived, no Requires Caretaker step; a Minor is never a caretaker of a Person; BW-REQ-2115 and BW-REQ-2300 amended, no new IDs; Core 0.12.0 not Owner accepted; 0.12.0, 2026-12-25 (DL-233: caretaker grants managed by an administrator in one Person Setup workflow, explicit operations, no automatic grant; BW-REQ-2314 to BW-REQ-2317 traced to WP-21, WP-22 and WP-72, BW-REQ-2123 and BW-REQ-2300 amended; MS-2 evidence adds the grant as PARTIAL; Core 0.11.0 not Owner accepted; 0.11.0, 2026-12-24 (DL-232: Owner caretaker correction, caretaker derived from assignments,
> consent one Person-scoped record that caretaker changes never change, current authority checked on the server, GAP-51 resolved;
> BW-REQ-2309 to BW-REQ-2313 traced to WP-21, WP-22, WP-24 and WP-72; Core 0.10.1 not Owner accepted; 0.10.0, 2026-12-24 (DL-230: the Core 0.9.0 WP-21 consent check Owner accepted at cb071af,
> BW-REQ-1217 accepted; DL-231: caretaker direction recorded, BW-REQ-2300 to BW-REQ-2308 traced to WP-21, WP-22, WP-24 and WP-72,
> MS-2 evidence adds the 0.9.0 acceptance and the caretaker records as PARTIAL, GAP-51 open; 0.9.0, 2026-12-24 (WP-21 IN PROGRESS, Core 0.9.0, Issue #225: the DL-56 Voice Identity
> consent record and the Person lifecycle coordinator built; MS-2 evidence adds WP-21 as PARTIAL pending the E-1 Owner
> check, and records the WP-22 to WP-24 dependencies; no requirement accepted; 0.8.1, 2026-12-24 (DL-229: the Core 0.8.1 WP-20 retest Owner accepted at 528afb9;
> eight CAP-020 requirements accepted; WP-20 stays IN PROGRESS with BW-REQ-2285 and BW-REQ-2286 carried into MA-2; MS-2
> implementation authorized within its conditions; 0.8.0, 2026-12-23: DL-228: Core never deletes a native Person; Guest wording
> corrected; the Person Setup reset contract allocated as inherited obligations on WP-21, WP-22, WP-24, WP-25, WP-30D,
> WP-61, WP-62, WP-71, WP-72 and WP-83, no new work package, nothing moved between releases; Core 0.8.1, WP-20 still IN
> PROGRESS, Issue #267; 0.7.0: DL-227: WP-20 People experience alignment and native Person
> administration, Core 0.8.0, WP-20 still IN PROGRESS, Issue #267; 0.6.1: WP-20 IN PROGRESS under the Owner directive of
> 2026-12-23, Issue #267; 0.6.0: DL-226: MA-1 accepted, DEC-06 Keep, WP-17
> evidence accepted, WP-10, WP-15, WP-16, WP-17 completed, CAP-112 reconciled; 0.5.0: DL-225, WP-19A
> Owner accepted, Issue #266 closed; 0.4.0: WP-19A built, DL-224; 0.3.0: DL-222, DL-223; 0.2.0:
> DL-221). Baseline: Core 0.6.1 at `d4b10c5` (WP-19A; the panel frontend only changed from Core 0.6.0
> at `f5d5d6d`).

## 1. How delivery and acceptance work from here

- **One milestone per coherent household capability.** Related work packages are built together. Each
  milestone ends in **one integrated Owner acceptance** on HA-DEV, run as a household scenario.
- **Continuous automated verification.** Automated tests run on every change. The Owner tests only at
  the milestone.
- **Evidence reuse.** An accepted result is reused unless the behaviour changed (STALE) or a gap is
  named (PARTIAL or MISSING). Each new Owner result is listed in section 4 with the reason it is needed.
- **Exceptions** to the one-session rule are allowed only at a privacy, safety, data-migration or
  dependency boundary. Each exception is stated with its reason in section 4.
- **Work packages and requirement IDs are unchanged.** A requirement's state comes from its own
  records, never from its capability or package. Feature-level acceptances are counted separately.

## 2. Summary for Owner review

<!-- generated:summary -->
| Seq | Milestone | Household experience | Requirements: accepted / verified / implemented / not implemented / blocked | Packages done / open | Depends on | Owner acceptance | Authorization |
|---|---|---|---|---|---|---|---|
| 1 | **MS-1 Places and Foundation** | An administrator commissions every Place (Physical and Merged, by Floor) through native Areas, Devices & Capabilities, vocabulary, Room Interaction and Room Environment; the household sees each Place's Overview; configuration persists, recovers and refuses unauthorized change. | 95 / 61 / 299 / 0 / 2 | 11 / 0 | — | MA-1 Places complete | DL-221: completion of the Places and Foundation scope authorized (WP-16 delta, WP-10 and WP-15 in one session, BW-REQ-2271 test, register corrections); WP-17 authorized (DL-210); WP-20 unchanged. DL-223: Unsaved Changes Protection approved as a standard; WP-19A implementation authorized by the Owner on 2026-12-23 (#266); DL-224: integration-wide scope and completion gate; DL-225: WP-19A Owner accepted, #266 closed, MS-1 evidence reconciled; DL-226: resource selector PASS, DEC-06 Keep, WP-17 evidence accepted, MA-1 accepted, WP-10, WP-15, WP-16, WP-17 completed, CAP-112 reconciled |
| 2 | **MS-2 People, Identity and Trust** | An administrator adds household People through native Persons, records each Person's consent, enrolls voices through the Voice Evidence App, and grants delegated access; BehavesWell asserts identity with stated confidence and applies policy and disclosure to every Person-scoped result. | 49 / 93 / 578 / 164 / 2 | 5 / 4 | MS-1 | MA-2 People and trust (exceptions E-1) | Owner directive 2026-12-24 (DL-229, #267): implementation within the Release 1.0 People, Identity and Trust capability is authorized only where architecture, requirements and contracts are approved, dependencies are satisfied and no unresolved Owner decision controls the behaviour; one consolidated HA-DEV deployment and Owner acceptance (MA-2) |
| 3 | **MS-5 Explainability and Evidence** | Every decision is captured with its correlation identity; a household member asks 'why' through Assist and receives a governed explanation; evidence packages, backup, retention, portability and erasure behave as contracted, with or without the optional App. | 0 / 0 / 4 / 216 / 0 | 0 / 10 | MS-1 | MA-5 Explainability | Not authorized |
| 4 | **MS-3 Home Awareness: Truth, Environment, Assets and Stewardship** | BehavesWell turns commissioned sources into current and historical Facts per Place and Person, evaluates Asset environmental risk and stewardship obligations, adopts Asset Intelligence records once, and exposes governed entities and events for native automations. | 0 / 0 / 0 / 378 / 21 | 0 / 7 | MS-1, MS-2 | MA-3 Home awareness (exceptions E-2) | Not authorized |
| 5 | **MS-4 Voice, Concierge, Communication and Continuity** | A household member asks by voice in a Place; Concierge resolves the request against the Room Capability Model and the Person's authority, delivers messages across surfaces, restores experiences and follows the Person, and routes general questions through governed reasoning. | 0 / 9 / 23 / 437 / 0 | 0 / 5 | MS-1, MS-2, MS-3 | MA-4 Voice and Concierge | Not authorized |
| 6 | **MS-6 Release Readiness** | BehavesWell Core installs, upgrades, backs up, diagnoses, repairs and removes cleanly; Gold is evidenced rule by rule with Platinum progress; performance meets the Owner's targets; product icons are approved; predecessor retirement criteria are set. | 1 / 14 / 106 / 0 / 95 | 3 / 7 | MS-1, MS-2, MS-3, MS-4, MS-5 | MA-6 Release readiness | WP-00 and WP-01 in Owner review; nothing else authorized |
<!-- /generated:summary -->

<!-- generated:comparison -->
Work-package approach: **32** open Release 1.0 packages each end in an Owner acceptance or decision (WP-00, WP-01, WP-02, WP-03, WP-23, WP-24, WP-30, WP-30A, WP-30B, WP-30C, WP-30D, WP-31, WP-32, WP-33, WP-40, WP-41, WP-42, WP-50, WP-51, WP-52, WP-53, WP-60, WP-61, WP-62, WP-70, WP-71, WP-72, WP-75, WP-76, WP-80, WP-83, WP-91). Consolidated approach: **6** integrated Owner acceptance milestones plus **2** documented exceptions.
<!-- /generated:comparison -->

## 3. Packages under each milestone

<!-- generated:packages -->
| Milestone | Capabilities | Completed packages | Open packages |
|---|---|---|---|
| MS-1 | CAP-001, CAP-002, CAP-003, CAP-004, CAP-005, CAP-006, CAP-007, CAP-008, CAP-009, CAP-010, CAP-011, CAP-013, CAP-040, CAP-110, CAP-112, CAP-113, CAP-115 | WP-10 (DL-226), WP-11 (DL-219), WP-12 (DL-219), WP-13 (DL-209), WP-13A (DL-200), WP-15 (DL-226), WP-16 (DL-226), WP-17 (DL-226), WP-18 (DL-213), WP-19 (DL-220), WP-19A (DL-225) | — |
| MS-2 | CAP-012, CAP-020, CAP-021, CAP-022, CAP-025, CAP-030, CAP-031, CAP-032, CAP-033, CAP-041, CAP-125 | WP-20 (DL-298), WP-21 (DL-298), WP-22 (DL-299), WP-25 (DL-298), WP-26 (DL-311) | WP-23 IN_PROGRESS, WP-24 IN_PROGRESS, WP-76 UNRESOLVED, WP-91 IN_PROGRESS |
| MS-5 | CAP-090, CAP-091, CAP-092, CAP-093, CAP-130 | — | WP-30 APPROVED_NOT_BUILT, WP-30A APPROVED_NOT_BUILT, WP-30B APPROVED_NOT_BUILT, WP-30C APPROVED_NOT_BUILT, WP-30D APPROVED_NOT_BUILT, WP-31 APPROVED_NOT_BUILT, WP-32 APPROVED_NOT_BUILT, WP-33 APPROVED_NOT_BUILT, WP-71 APPROVED_NOT_BUILT, WP-76 UNRESOLVED |
| MS-3 | CAP-024, CAP-050, CAP-051, CAP-052, CAP-060, CAP-061, CAP-062, CAP-063, CAP-064, CAP-065, CAP-114, CAP-122 | — | WP-40 APPROVED_NOT_BUILT, WP-41 APPROVED_NOT_BUILT, WP-42 APPROVED_NOT_BUILT, WP-50 APPROVED_NOT_BUILT, WP-51 APPROVED_NOT_BUILT, WP-52 APPROVED_NOT_BUILT, WP-53 APPROVED_NOT_BUILT |
| MS-4 | CAP-023, CAP-042, CAP-070, CAP-080, CAP-081, CAP-082, CAP-162 | — | WP-60 IN_PROGRESS, WP-61 IN_PROGRESS, WP-62 IN_PROGRESS, WP-80 APPROVED_NOT_BUILT, WP-83 IN_PROGRESS |
| MS-6 | CAP-100, CAP-120, CAP-121, CAP-131, CAP-140, CAP-170, CAP-190 | WP-14 (DL-219), WP-18 (DL-213), WP-73 (DL-298) | WP-00 IN_PROGRESS, WP-01 UNRESOLVED, WP-02 UNRESOLVED, WP-03 APPROVED_NOT_BUILT, WP-70 APPROVED_NOT_BUILT, WP-72 APPROVED_NOT_BUILT, WP-75 UNRESOLVED |
<!-- /generated:packages -->

<!-- generated:remaining -->
| Milestone | Remaining implementation | Deferred beyond this milestone or release |
|---|---|---|
| MS-1 | MA-1 accepted (DL-226); no MS-1 work package remains open; CAP-112 requirements kept in MS-1 (DL-226 (g)): BW-REQ-1921 and BW-REQ-2253 (one targeted Owner check each); BW-REQ-2059 and BW-REQ-2250 failure paths (release gates G-F, G-H); BW-REQ-2065 (no test of a native object kept after a failed commit); WP-13 D-1 Room Interaction assignment recovery after Store loss (BW-REQ-1832, BW-REQ-2051): release gate G-F | WP-19 Phase 2 (DL-215): Room Posture, Audio & Media, Occupancy and Identity, Room health, Device defaults, Activity & Evidence events and their detail dialog (needs the WP-30B Room event source, L-3 and L-4); Secondary/Corroborating sources and Explicit Exclusion (BW-REQ-0058, BW-REQ-1230): implemented only as Primary Authority; the remaining states are not decided (DL-217); P-06 solar geometry and P-07 lighting baseline: Owner decisions outstanding; not implemented (DL-217) |
| MS-2 | DL-242 Person Setup complete boundary: the capability catalog from Home Assistant with Person and Place capabilities and Capability permissions (WP-24, built in Core 0.20.0); the Home's resources and AI source in Core Settings (WP-26, moved from MS-4; DL-243); each Person's connections (WP-25); the Person's Concierge settings, Persona, preferred voice and Minor instructions, with one conversation agent per permitted Person and one for Guest (DL-243) (the WP-83 Person Setup part, DL-240 clauses 9 and 10, moved from MS-4); WP-20 Person discovery and Add Person; WP-21 Person Setup and DL-56 consent records; WP-25 external-resource associations; WP-22 voice enrollment; WP-91 runtime voice matching and speaker plurality; WP-76 Specialized App Standard conformance (shared with MS-5); WP-23 Identity Assertion and fusion; WP-24 policy, disclosure, autonomy and Delegated Access Grants | CAP-034 passive conversation-state evidence (release unassigned) |
| MS-5 | WP-30A benchmark (the Owner sets thresholds from the measurements: a decision, not a test); WP-30B Core reconstruction, outbox and capture API (also the Room event source WP-19 Phase 2 needs); WP-31 capture library: automated verification only, no Owner session; WP-30C optional App; WP-30D backup, retention and erasure; WP-32 explanation through Assist; WP-33 Evidence Packages; WP-71 portability and erasure | — |
| MS-3 | WP-40 Truth Facts (needs WP-31); WP-41 automation interfaces; WP-42 assessment artifacts; WP-50 Asset absorption; WP-53 stewardship; WP-51 adoption (DEC-17); WP-52 Person Environmental Requirements (DEC-20); GAP-56 solar Stewardship, per-shade solar-exposure configuration (DL-240 clause 13), with WP-53 (allocated by the Owner, DL-242 clause 6) | — |
| MS-4 | WP-60 command resolution and Room Capability Model; WP-61 delivery across surfaces; WP-62 preferences, restoration and Follow-Me; WP-83 Knowledge Concierge runtime (its Person Setup part moved to MS-2 by DL-242); WP-80 IF-11 boundary (Release 2.0 dependency built in 1.0), which also triggers the native reconfigure flow (DL-216, NF-5); Concierge behaviours from the Production inventory (Room Posture, learned brightness, speaker profiles, music continuity, TTS and duck volume, alarm state, shade solar exposure) are reconciled against CAP-023, CAP-070 and CAP-080 as each package is specified; Music Assistant or native replacement of a helper is a bounded verification item, never assumed | CAP-083 compound intent (release unassigned); CAP-150, CAP-151, CAP-152 Home Intelligence items (unassigned or unverified) |
| MS-6 | WP-70 Gold evidence completion (translation of the panel's text, DL-253; re-run the self-assessment on the final configuration model); WP-72 complete removal contract; WP-02 performance targets and measurement; WP-03 requirement-level test traceability; WP-73 product icons (Owner artwork approval); WP-75 predecessor retirement criteria (DEC-18); WP-00 and WP-01 blueprint and roadmap decisions (DEC-19, DEC-21, DEC-01) | CAP-180 distribution repository split (release unverified; WP-74) |
<!-- /generated:remaining -->

## 4. Consolidated acceptance and evidence

Classes: **SATISFIED** (existing evidence covers it), **PARTIAL**, **STALE**, **MISSING**, **BLOCKED**.
Provenance (version, commit, date, authority) is in the cited ledger entries.

<!-- generated:evidence -->
**MS-1 — MA-1 Places complete.** One HA-DEV session on Core 0.6.0 was run in part (DL-222): Floors, keyboard selection for a Merge, the Create Area dialog by keyboard, Narrator on the tested Places experience and the duplicate Area name passed; Rename saved correctly but did not show the blue unsaved state. To complete MA-1, after WP-19A is built and deployed: observe Unsaved Changes Protection on the Places surfaces (criteria A to F, including the Merged Place Rename) and the resource selector by keyboard, and decide DEC-06, how BW-REQ-2271 is evidenced (a P-09 Restore needs an X-1-style isolation that the Owner authorizes separately), the CAP-112 coverage statement and the WP-17 evidence review. Previously accepted behaviour is not retested. Status after DL-225 (2026-12-23): Unsaved Changes Protection and the Rename dirty state accepted with WP-19A; BW-REQ-2271 accepted on reused evidence; CAP-112 reviewed (no further acceptance). Remaining: the resource selector by keyboard, DEC-06, and the WP-17 evidence acceptance. MA-1 OWNER ACCEPTANCE: PASS (DL-226, 2026-12-23): the resource selector by keyboard passed, DEC-06 is Keep and the WP-17 evidence is accepted; WP-10, WP-15, WP-16 and WP-17 are COMPLETED.

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| WP-15 A: integration configuration consolidation | SATISFIED | DL-209 WP-13 qualified closure (Core 0.3.3, 72d62e6) over IC-1 DL-200, IC-2 DL-202, IC-3 DL-204, X-1 DL-208; WP-18 completed | CAP-112 accepted set (35) | — | none (reused) |
| WP-15 B, C, J: environmental authority, several sources and Merged Places; §59 decisions | SATISFIED | DL-216 to DL-219: WP-12 Owner accepted, Core 0.6.0, f5d5d6d | BW-REQ-2264 to BW-REQ-2270, BW-REQ-2272 | — | none (reused) |
| WP-15 F: narrow-width navigation | SATISFIED | DL-219: WP-11 Owner accepted, Core 0.6.0, f5d5d6d | BW-REQ-2273 | — | none (reused) |
| WP-15 G / WP-10 189.3 A: individual Place after a real restart | SATISFIED | DL-219 restart persistence of Place records on Core 0.6.0; DL-209 persistence after restart | CAP-003, CAP-112 | — | none (reused) |
| WP-15 L: individual Place deletion and recovery | SATISFIED | BW-REQ-1976 accepted through BW-REQ-2078 (DL-207; IC-2, DL-202) | BW-REQ-1976 | — | none (reused) |
| Places Overview and Setup presentation, administrator boundaries, responsive layout | SATISFIED | DL-220: WP-19 Owner accepted, Core 0.6.0, f5d5d6d | none of its own (L-8) | — | none (reused) |
| WP-15 D / WP-10 189.1: non-administrator | SATISFIED | DL-219 non-administrator Room Environment presentation; DL-220 administrator boundaries of Overview and Setup; backend require_admin tests. Areas editing (189.1 step 3) is Home Assistant's own permission; 189.1 step 4: Restore and Remove permanently exist only inside Home Assistant's own Repairs fix flow, whose flow endpoint Home Assistant restricts to administrators (test_merged_recovery.py: a household user is refused with 401 and nothing is restored) (DL-221) | CAP-040, CAP-002 | — | none (reused) |
| WP-15 E / WP-10 189.2: keyboard and screen reader | SATISFIED | DL-219 keyboard navigation, focus visibility and narrow width (189.2 steps 1 and 5, navigation); markup and keyboard tests | CAP-110, CAP-005 | PASS (DL-222): Merge selection by keyboard (Tab, Space); Create Area dialog Tab, Enter and Escape; Narrator on the tested Places experience (not generalized to every Core screen). PASS (DL-226): resource selector by keyboard (type to search, arrow keys, Enter, Escape) | none (reused) |
| WP-15 H / WP-10 189.3 B, E, F: duplicate Area name refused | SATISFIED | Modal refusal tests only | CAP-002 (DL-173) | PASS (DL-222): the duplicate was rejected with a readable message, the entered value kept, no duplicate Area created | none (reused) |
| WP-15 I / WP-10 189.3 C, D: Area create/update failure recovery | SATISFIED | Create and update success PASS (Slice 2 partial runtime pass); modal tests | CAP-002 (DL-173) | PASS through the duplicate-name refusal (DL-222): the modal kept its values | none (reused) |
| Five native buttons (§162) | SATISFIED | §162: a Node test checks variant, label, action and disabled state of each control in every state; headless rendering matched the Area modal's values (9999px radius, 40px height, 16px padding, 14px/500 type) in light, dark and 390px narrow. Save selections was used in the WP-12 acceptance (DL-219) and the Setup presentation accepted (DL-220) | DL-172; BW-REQ-2280 (Rename dirty state, DL-223) | Rename: FUNCTIONAL PASS (DL-222) and dirty state (blue when edited, clean when reverted) PASS with WP-19A (DL-225); the three Try again buttons rest on automated evidence | none (reused) |
| BW-REQ-2271: Primary Authority record restored through P-09 | SATISFIED | Automated P-09 restore tests (DL-221): test_merged_recovery.py test_recorded_environment_authority_is_restored_with_the_merged_place and test_recorded_environment_authority_is_restored_with_a_place (same record, same source, no other record holds it, native Area settings untouched). The restart test no longer cites BW-REQ-2271. IC-1 (DL-200) and X-1 (DL-208) restores ran before the record existed | BW-REQ-2271 | ACCEPTED on reused evidence under the Owner's direction (DL-225 (e)): the two automated P-09 restore tests and the X-1 runtime Restore (DL-208) over an unchanged recovery path; no HA-DEV restore of a Place holding a recorded source was observed | none (reused) |
| WP-17 Foundation conformance (CAP-013) | SATISFIED | foundation-conformance-evidence.md delivered (DL-210); four requirement-cited tests; awaiting Owner review | BW-REQ-0001 to BW-REQ-0044, BW-REQ-2043 | OWNER ACCEPTED (DL-226): the conformance evidence and its defined scope; 12 requirements accepted (CONFORMS and GOVERNANCE) | none (reused) |
| Floors (CAP-011) | SATISFIED | Implemented and reconciled (WP-16, DL-221): Floors read live, Unassigned grouping, same-Floor merge rule, Floor assignment on Area creation; Python and Node tests incl. the new rename and deletion test; IC-2 (DL-202) different-Floor refusal on Reattach | BW-REQ-1574, BW-REQ-1575, BW-REQ-1580 to BW-REQ-1582, BW-REQ-1584 | PASS (DL-222): the same-Floor restriction was enforced during Merged Place selection | none (reused) |
| WP-15 K: P-06 and P-07 | BLOCKED | Owner decisions outstanding | §27, §118 | Not decided; deferred beyond MS-1 by the approved Delivery Map (DL-221); open Owner decisions (DL-226) | None in MA-1 unless decided |
| CAP-112 requirements outside any completed package's accepted list | PARTIAL | WP-13 qualified closure (DL-209); WP-18 accepted (DL-213); named tests on BW-REQ-2051, BW-REQ-2249, BW-REQ-2250, BW-REQ-2253, BW-REQ-2259 | BW-REQ-1921, BW-REQ-2059, BW-REQ-2065, BW-REQ-2250, BW-REQ-2253 (kept in MS-1); BW-REQ-2051, BW-REQ-2053, BW-REQ-2056, BW-REQ-2242, BW-REQ-2244, BW-REQ-2245, BW-REQ-2249, BW-REQ-2259 (carried) | Reconciled (DL-226 (g)): none accepted; 9 carried to the milestones that realize them; 5 kept in MS-1 with named evidence (release-1-capability-delivery-map.md, CAP-112 reconciliation); not an MA-1 test and not a blocker of MA-1 or WP-20 | none (reused) |
| DEC-06: keep the Add hub (review D6) | SATISFIED | Review §163 and §185: Add hub is Home Assistant's own add-entry action for a hub integration; the second flow aborts already_configured (test_config_flow.py test_second_household_entry_is_refused); the only supported way to hide it (single_config_entry) would abort the Voice Evidence App's hassio rediscovery | DEC-06 (CAP-110) | OWNER APPROVED (DL-226): Keep Home Assistant's native Add hub; no custom hiding | none (reused) |
| Unsaved Changes Protection (DL-223; CAP-115, WP-19A) | SATISFIED | WP-19A built (commit 1788014): shared mechanism unsaved-changes.js on every existing explicit-save surface; Node tests in CI (unsaved-changes.test.mjs, room-setup-panel.test.mjs, area-dialog.test.mjs, places.test.mjs; 253 passed). Deployed to HA-DEV as Core 0.6.1 at d4b10c5 (60 files, 0 mismatches) and Owner accepted (DL-225). Sidebar navigation: platform limitation (ui-patterns.md) | BW-REQ-2274 to BW-REQ-2280 (DL-223 clauses 1 to 7); DL-224 clause 1; CAP-115 | PASS (DL-225): WP-19A accepted on HA-DEV, Core 0.6.1 at d4b10c5; sidebar navigation is a platform exception | none (reused) |
| Room Posture configuration and interaction: household vocabulary in Core Settings, per-Place Use Room Postures, current Posture in the Overview authorized by the Room Posture function; Settings cards save independently (DL-236, WP-24) | PARTIAL | Built with automated tests (Core 0.14.0); DL-238 (Core 0.16.0): the current Posture kept in htbw.truth and restored at a restart without replay (GAP-52 resolved), a Merged Place and its Areas share one Posture and Unmerge keeps each (GAP-53 resolved); no posture-dependent behaviour (WP-60); not Owner accepted | BW-REQ-2323 to BW-REQ-2329; BW-REQ-2336 to BW-REQ-2338 (DL-238) | PASS (DL-241, Core 0.18.0 at 355410e): initial posture selection, authorized changes, current posture presentation, persistence, Merged Place synchronization, existing Unmerge behaviour and Operational Trust enforcement; BW-REQ-2325, BW-REQ-2326, BW-REQ-2327, BW-REQ-2336, BW-REQ-2337 and BW-REQ-2338 accepted at requirement level. BW-REQ-2323, BW-REQ-2324, BW-REQ-2328 and BW-REQ-2329 keep their automated evidence; the Core 0.19.0 Room Status presentation refinement (DL-241 clause 3) is engineering verified, not Owner accepted | None for the accepted items: not retested |
| Framework-aligned Places Overview and Setup (DL-239, core-object-experience-standard section 14) | SATISFIED | DL-241: Owner PASS on HA-DEV, Core 0.18.0 at 355410e | BW-REQ-2371 to BW-REQ-2377 | PASS (DL-241) | none (reused) |

**MS-2 — MA-2 People and trust.** One HA-DEV session with synthetic People: add two People and a Guest, record consent, enroll, speak from two rooms, observe identity confidence and a refused disclosure, grant and revoke delegated access.

*Exception E-1 (privacy):* WP-21 consent records (DL-56) are checked by the Owner before WP-22 enrolls any real household voice. Biometric capture must never precede recorded consent; an earlier Owner check is the only way to show the gate before the first real enrollment.

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| Voice Evidence App runtime, Core connection and household Voice Identity settings | SATISFIED | IC-2 DL-202, IC-3 DL-204, X-1 DL-208 (Core 0.3.2 to 0.3.3); unchanged since | CAP-032 accepted set; CAP-112 Voice Identity settings | — | none (reused) |
| People cards, Person pages, native Person ownership, Guest Activity wording, no reset action, native administration authorization | SATISFIED | Core 0.8.1 retest PASS at 528afb9 (DL-229, #267) | BW-REQ-2282, BW-REQ-2284, BW-REQ-2287, BW-REQ-2288, BW-REQ-2290, BW-REQ-2291, BW-REQ-2297, BW-REQ-2299 | — | none (reused) |
| Add Person failure path and same-name confirmation; Allow login Local only and Administrator options | PARTIAL | Built in Core 0.8.0 and 0.8.1; automated tests only for these paths | BW-REQ-2285, BW-REQ-2286 | — | MA-2 checklist |
| Guest as the household's default treatment | BLOCKED | Needs identity resolution (WP-23) and Operational Trust Guest defaults (WP-24) | BW-REQ-2283, BW-REQ-2289 | — | MA-2 scenario |
| DL-56 Voice Identity consent: the Person's own record, given by Voice Enrollment, and Delete (withdrawal and deletion) through Contract D, Person deletion trigger (WP-21) | PARTIAL | Built in Core 0.9.0 with automated tests against the simulated App; not yet HA-DEV runtime verified | BW-REQ-0530, BW-REQ-0627, BW-REQ-1215 (self only), BW-REQ-1217, BW-REQ-1218, BW-REQ-2116, BW-REQ-2127 | — | E-1 Owner check before WP-22 |
| WP-21 consent (Core 0.9.0) | SATISFIED | DL-230: Owner PASS on HA-DEV at cb071af, observations A to K; BW-REQ-1217 accepted at requirement level; other WP-21 requirements keep their automated evidence | BW-REQ-1217 | — | None: not retested |
| Person Setup designations and caretaker relationships (DL-231, WP-21) | PARTIAL | Built with automated tests (Core 0.10.0); corrected by DL-232: caretaker derived from assignments, a Person may receive and provide care, consent one Person-scoped record that caretaker changes never change, current authority checked on the server; delegated actions refused until the WP-24 DL-57 grant; not Owner accepted | BW-REQ-2300 to BW-REQ-2313, BW-REQ-2116 | — | Owner check of the WP-21 owner_retest items |
| Caretaker grants: one administrator workflow, explicit operations, delegated consent under a current grant (DL-233, WP-21) | PARTIAL | Built with automated tests (Core 0.11.0); provide and withdraw consent grantable, enrollment and Voiceprint-removal operations wait for WP-22; not Owner accepted | BW-REQ-1222, BW-REQ-2123, BW-REQ-2305, BW-REQ-2312, BW-REQ-2314 to BW-REQ-2317 | — | Owner check of the WP-21 owner_retest items |
| Care and responsibility as Role, Minor and Caretaker with one Save; caretaker-managed consent derived; no Minor caretaker of a Person (DL-234, WP-21) | PARTIAL | Built with automated tests (Core 0.12.0); Role offers only the approved Household value, further Role values wait for an Owner decision; not Owner accepted | BW-REQ-2115, BW-REQ-2300, BW-REQ-2302, BW-REQ-2304, BW-REQ-2314, BW-REQ-2316 | — | Owner check of the WP-21 owner_retest items |
| Household roles and function-first permissions in Core Settings; the Guest role profile; a chosen caretaker manages consent; Save and leave asks before removing a caretaker (DL-235, WP-24, WP-21) | PARTIAL | Built with automated tests (Core 0.13.0); the function-permission evaluator has no Core interaction-path caller yet (WP-24, WP-83); not Owner accepted | BW-REQ-2115, BW-REQ-2123, BW-REQ-2318 to BW-REQ-2322 | — | Owner check of the WP-21 and WP-24 owner_retest items |
| One capability catalog for Room Vocabulary and Function Permissions with View and Take Action applicability; administrator Refresh Capabilities; Guest the default role; role-level caretaker eligibility; Function Permissions as Can view and Can control cards with one Save and Cancel (DL-237, WP-24, WP-21) | PARTIAL | Built with automated tests (Core 0.15.0); Home Assistant capabilities are available to function permissions only after the first Refresh Capabilities; not Owner accepted | BW-REQ-2319, BW-REQ-2320, BW-REQ-2321, BW-REQ-2330 to BW-REQ-2335; BW-REQ-2303 narrowed | — | Owner check of the WP-21 and WP-24 owner_retest items |
| Voice enrollment, identity assertion, runtime matching, policy and delegated access (WP-22, WP-23, WP-24, WP-91, WP-76) | BLOCKED | WP-22 waits for real-enrollment authorization and the PROPOSED recording-retention consent wording (GAP-43 decided in direction by DL-231; the caretaker grant is built by DL-233); WP-24 policy evaluation waits for GAP-44 and GAP-49; WP-23 and WP-91 follow WP-22 | CAP-022, CAP-030, CAP-031, CAP-033, CAP-041, CAP-125 | — | MA-2 scenario |
| Everything else in MS-2 | MISSING | Not built | MS-2 capabilities | — | MA-2 scenario |
| Framework-aligned People Overview and Setup (DL-239, core-object-experience-standard section 14) | SATISFIED | DL-241: Owner PASS on HA-DEV, Core 0.18.0 at 355410e; existing People configuration preserved; caretaker, Role, Minor and consent behaviour since Core 0.10.0 not accepted by it | BW-REQ-2378 (section obligations shared with Places: BW-REQ-2371 to BW-REQ-2377) | — | none (reused) |

**MS-5 — MA-5 Explainability.** Held with MA-4 where ready: ask 'why' for MA-4 decisions, with and without the App; export and erase a synthetic Person's records.

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| All MS-5 criteria | BLOCKED | Not built | MS-5 capabilities | — | MA-5 scenario; WP-30A measurements for the Owner's thresholds |

**MS-3 — MA-3 Home awareness.** One HA-DEV session: environmental Facts and history for the MA-1 Places, an Asset at risk, a stewardship obligation coming due, and a native automation triggered by a BehavesWell entity.

*Exception E-2 (data migration):* WP-51 Asset Intelligence adoption is validated per household before the predecessor's records are relied on (DEC-17). A one-time authoritative adoption of established records needs its own verification and rollback before it is trusted (AGENTS.md DL-180 rule 5).

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| Room Environment projection as the Truth input | SATISFIED | DL-219 (Core 0.6.0) | BW-REQ-2264 to BW-REQ-2270, BW-REQ-2272 | — | none (reused) |
| Everything else in MS-3 | BLOCKED | Not built; WP-51 by DEC-17, WP-52 by DEC-20 | MS-3 capabilities | — | MA-3 scenario |

**MS-4 — MA-4 Voice and Concierge.** One HA-DEV session of household requests across two Places and two People: commands, a refused command, a message delivered and acknowledged, a restored experience, Follow-Me, a general question; MA-5 'why' questions in the same session where ready.

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| Production Concierge behaviour to preserve | PARTIAL | concierge-helper-inventory.md and the production-behavior-preservation records (116 helpers, 44 scripts, 2026-10-13): behaviour documented, not yet requirements-reconciled per package | CAP-023, CAP-070, CAP-080 | — | Per-package reconciliation from the inventory (documentation); no new inventory |
| Everything else in MS-4 | BLOCKED | Not built; WP-83 unresolved | MS-4 capabilities | — | MA-4 scenario |

**MS-6 — MA-6 Release readiness.** One HA-DEV session on the release candidate: install, upgrade, backup and restore, diagnostics, Repairs, removal run; Gold and performance evidence reviewed as documents.

| Criterion | Class | Existing evidence | Requirements | Owner result | New result required |
|---|---|---|---|---|---|
| External Storage, Connected Storage and Dependency Lock | SATISFIED | WP-18 Owner accepted (DL-213, Core 0.4.1, 3bc17e6); IC-2 DL-202 | CAP-100, CAP-112 | — | none (reused) |
| Repairs projection | SATISFIED | IC-2 DL-202 and X-1 DL-208 (feature level) | CAP-121 | — | none (reused) |
| Gold reconfiguration-flow | SATISFIED | DL-216, DL-219 (WP-14 governance acceptance) | BW-REQ-1970 | — | none (reused) |
| Gold self-assessment | STALE | 2026-11-08 self-assessment predates the WP-13 configuration model | CAP-140 | — | Re-run against the release candidate (WP-70) |
| Removal, performance, icons | BLOCKED | Not built or not decided | CAP-131, CAP-190, CAP-170 | — | MA-6 scenario |
<!-- /generated:evidence -->

### WP-10 and WP-15

WP-10 and WP-15 are consolidated into **one shared Owner session inside MA-1** (DL-221):
- Both packages keep their identities and records.
- The session runs only the MS-1 rows classified PARTIAL or MISSING above.
- The non-administrator view of Repairs is no longer a session item. Restore and Remove permanently
  exist only inside Home Assistant's own Repairs fix flow, which Home Assistant restricts to
  administrators, and an automated test shows a household user refused.
- Every other §188 and §189 item is reused from DL-209, DL-219 and DL-220.

WP-16 no longer waits for WP-15. Its prerequisite is WP-13, with the condition **PLACES AUTOMATED
VERIFICATION PASSED**. Its engineering is complete before the session, and its Owner observation is
part of the session. WP-20 still lists WP-15 and is unchanged.

### MA-1 Owner results (DL-222)

The Owner ran six tests on HA-DEV with Core 0.6.0. The *Owner result* column above holds them.

| Test | Result |
|---|---|
| 1. Merged Place Floor restriction | PASS: the same-Floor restriction was enforced during Merged Place selection |
| 2. Keyboard selection | PASS: Tab and Space selected Rooms for merging |
| 3. Create Area dialog by keyboard | PASS: Tab navigation, Enter on the intended control, Escape closed it |
| 4. Screen reader | PASS: Narrator on the tested Places experience (no claim for every Core screen) |
| 5. Duplicate Area name | PASS: rejected with a readable message, value kept, no duplicate created |
| 6. Merged Place Rename | Functional PASS (saved, retained). UI consistency: REMEDIATION REQUIRED, the button did not turn blue when the name changed |

MA-1 is **not complete**. DL-225 accepts WP-19A (BW-REQ-2274 to BW-REQ-2280; Issue #266 closed) and
BW-REQ-2271 on reused evidence. DL-226 completes MA-1 (below).

### MA-1 checklist: complete (DL-226)

MA-1 OWNER ACCEPTANCE: **PASS** (2026-12-23). Previously accepted behaviour was not retested.

1. Unsaved Changes Protection and the Merged Place Rename dirty state: accepted with WP-19A (DL-225);
   sidebar navigation is an explicit platform exception.
2. Resource selector by keyboard (§189.2 step 2): **Owner test PASS** (DL-226), distinct from the
   keyboard Merge selection (DL-222 Test 2).
3. BW-REQ-2271: accepted on reused evidence (DL-225).
4. DEC-06: **OWNER APPROVED, Keep** Home Assistant's native Add hub; no custom hiding (DL-226).
5. WP-17: conformance evidence **Owner accepted** (DL-226).
6. CAP-112: reconciled below; not an MA-1 test.

WP-10, WP-15, WP-16 and WP-17 are COMPLETED (DL-226); Issues #238 and #241 are closed, and #226 stays
open for the work it still governs. WP-15 K (P-06 solar geometry, P-07 lighting baseline) stays an
open Owner decision, deferred beyond MS-1 (DL-221). WP-13 D-1 (Room Interaction assignment recovery
after Store loss) was never exercised on HA-DEV and is carried by release gate G-F.

### CAP-112 reconciliation (DL-226)

The 13 CAP-112 requirements outside any completed package's accepted list, from the requirements
register. Common to all: feature CAP-112, component CMP-CORE, governing contract
[foundation-contract.md](../contracts/foundation-contract.md) (BW-REQ-1921: DL-175 clause 5, rendering
decided by DL-176), work packages WP-13 and WP-18, Issue #226 (BW-REQ-2253 also #211). None is accepted:
no requirement-specific Owner evidence exists beyond DL-204, DL-209 and DL-213, and package completion
is not used as acceptance.

| Requirement | Statement (register) | Implementation | Automated evidence | Owner runtime evidence | Missing evidence or behaviour | Class and disposition |
|---|---|---|---|---|---|---|
| BW-REQ-1921 | 5. Icons. Home Assistant's icons are the foundation and BehavesWell-specific icons are additive; BehavesWell does not replace Home Assistant's native icon vocabulary with a smaller one. Native icon display, native icon selection and BehavesWell icons are separate responsibilities, and a curated picker never limits which existing native icons can be displayed. How native icons are rendered awaits the Owner's decision on the package in review Part XII; no alternative there is approved by this entry. | `frontend/area-icon.js` `nativeIcon` (`ha-icon`, DL-176); curated catalog `icons.js`, `area-icons.js` for selection only | `native-icon.test.mjs`, `area-dialog.test.mjs`, `places.test.mjs` (not BW-REQ-cited) | Places cards and Area modal seen in WP-19 and MA-1 sessions (DL-220, DL-222); not requirement-specific | An Owner check that a native Area icon outside the curated catalog is displayed on the Place card and in the Area modal; a BW-REQ-cited test | IMPLEMENTED / OWNER ACCEPTANCE PENDING: one targeted check, MS-1 |
| BW-REQ-2051 | htbw.household — Owner: FR-02 (partitions FR-03, FR-04); Holds: Household settings (Voice Identity household enablement, the enrollment-recording retention policy, and the household enablement of other Specialized App capabilities; DL-203), Home identity, Places, Merged Places, vocabulary, commissioning state, Room Interaction, environmental authority, Delivery Surface declarations, and the Person partition: Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association, not authorization). A generation counter and the pending-operations list.; Boundary: All configuration the household commissions and recovery may restore. One file means one commit for any configuration change, including the Person-to-Place and Person-to-surface references.; Privacy: private=True (contains Person data); Recovery: Yes: every record kind (DEC-05); Removal: Deleted (RM-1) | `household.py`, `stores.py`: Household Settings, Places, Merged Places, vocabulary, commissioning, Room Interaction and environmental authority in `htbw.household` | 6 linked tests (`test_household_settings.py`), `test_stores.py` | IC-3 (DL-204) Household Settings; X-1 (DL-208) household loss and recovery | Home identity (WP-26), Delivery Surface declarations (WP-61), Person partition (WP-20, WP-21); Room Interaction recovery after Store loss (WP-13 D-1, G-F) | DEFERRED: carried to MS-4 |
| BW-REQ-2053 | htbw.merged_place_recovery (key unchanged) — Owner: FR-14; Holds: Recovery evidence for every recoverable configuration record, the household generation it reflects, open recovery cases and the bounded event history (M-3).; Boundary: DL-179 M-2 forbids evidence inside what it protects; the evidence must survive loss of htbw.household. The OWNER ACCEPTED key is kept and its schema is versioned forward rather than replaced.; Privacy: private=True (now holds Person snapshots); Recovery: Is the recovery source; Removal: Deleted (RM-2) | `recovery.py` (`htbw.merged_place_recovery`, minor version 2): evidence, generation, cases, history | `test_merged_recovery.py`, `test_stores.py` (feature-level) | X-1 (DL-208): recovery from independent evidence after loss of `htbw.household` | Person snapshots (People not built); simultaneous loss automated only (WP-13 D-7, D-8) | DEFERRED: carried to MS-2 |
| BW-REQ-2056 | Native registries — Owner: Home Assistant; Holds: Areas, Floors, Persons, Users, devices, entities, labels.; Boundary: Core references native objects by identifier and never copies them.; Privacy: Home Assistant; Recovery: Never by Core; Removal: Never removed by Core except Core's own devices, entities and labels | `subjects.py`, `commissioning.py`, `authorization.py`: Areas, Floors, entities and Persons read live by identifier | `test_an_area_recreated_under_another_identity_is_never_adopted`, Floor no-copy tests (feature-level) | None requirement-specific (a no-copy rule is not observable at runtime) | The Person and User part, with People (WP-20); a BW-REQ-cited test | DEFERRED: carried to MS-2 |
| BW-REQ-2059 | CR-3 — Name: Evidence, authority, cleanup; Contract: Evidence protecting a destructive change exists before the commit (P-09 M-2 keeps it current after every commit); writes to other Stores follow the commit and are idempotent. | `recovery.py`, `operations.py`: evidence before a destructive commit; idempotent follow-ups | WP-13 D-3 tests (`test_merged_recovery.py`, `test_pending_follow_ups_resume_at_every_setup`), not BW-REQ-cited | X-1 successful path (DL-208) | Failure paths on HA-DEV (WP-13 D-3), which need an Owner-authorized Store manipulation; a BW-REQ-cited test | IMPLEMENTED / OWNER ACCEPTANCE PENDING: release gates G-F and G-H |
| BW-REQ-2065 | CR-9 — Name: Native objects are never rolled back by deletion; Contract: A native object Core created before a failed commit stays, and is shown as available for setup. | Native Area creation in the Area dialog; Places lists an Area without a Room as available for setup (`subjects.py`) | `test_every_native_area_is_discovered_with_its_room_status` (feature-level) | Area create PASS (Slice 2 runtime); duplicate refusal (DL-222) | An automated test that a native object created before a failed commit stays and is shown as available for setup | IMPLEMENTED / VERIFICATION INCOMPLETE: test to add, MS-1 |
| BW-REQ-2242 | Home Assistant discovers, connects, configures and manages native integrations, devices, entities and services. BehavesWell consumes eligible native capabilities through supported interfaces and never duplicates an integration or device-management system. | Places consumes native registries and Devices & Capabilities (DL-171); no device or integration management | Feature-level | Native Integration Settings (DL-213) and Setup (DL-220) observed; not requirement-specific | A cross-cutting check on the final configuration model | DEFERRED: carried to MS-6 (Release Readiness) |
| BW-REQ-2244 | The Core Integration UI (the household config entry and its native options flow) is the commissioning and lifecycle surface for platform extensions and foundational dependencies: installation, compatibility, household enablement, foundational configuration, connection and provisioning, dependencies, health and readiness, governed enablement and disablement, removal and recovery. It is never a catalog of every installed Home Assistant integration. | `config_flow.py` options menu (Connected Storage, Voice Evidence), `extensions.py` | `test_connected_storage_lock.py`, options-flow tests (feature-level) | WP-18 Integration Settings (DL-213) | Extension installation, compatibility, removal and recovery (WP-72); further extensions | DEFERRED: carried to MS-6 |
| BW-REQ-2245 | An installed extension is not automatically enabled, and an enabled extension is not automatically operationally ready. | `extensions.py` `DependencyState`; Voice Identity enablement separate from the App connection; enrollment readiness blocker (`voice_enrollment.py`) | Feature-level | IC-3 (DL-204) enable, disable, re-enable; DL-213 enablement needs available storage | The next extension (Explainability App, WP-30C); a BW-REQ-cited test | DEFERRED: carried to MS-5 |
| BW-REQ-2249 | The configuration surface does not determine where a setting is held. The Household Settings (External Storage Path, Voice Identity household enablement, enrollment-recording retention, Voice Evidence App provisioning, and Specialized App enablement and configuration) are managed through the native options flow. The External Storage Path and the Voice Evidence App connection are held in the household config entry; Voice Identity household enablement and the enrollment-recording retention policy are held in htbw.household. Person-level consent to retain recordings remains an identity-evidence authorization in htbw.trust. | `config_flow.py` options flow; `household.py` settings; entry connection data | 4 linked tests (`test_household_settings.py`) | IC-3 (DL-204): settings through the native options flow, placement in diagnostics | Person-level consent to retain recordings in `htbw.trust` (WP-21, WP-24) | DEFERRED: carried to MS-2 |
| BW-REQ-2250 | A save that changes settings held in both places commits htbw.household first, with one verified write, and then the entry (CR-2, CR-8). A refused or unverified household write changes neither. Disabling a capability completes its governed removal before either is written. | `config_flow.py` save order: `htbw.household` verified write, then the entry | 4 linked tests, including `test_an_unverified_household_write_saves_nothing` | IC-2, IC-3 combined saves; guided Voice Identity disable (DL-202, DL-204, DL-213) | The refused or unverified household write at runtime (fault injection; WP-13 D-3 class) | IMPLEMENTED / OWNER ACCEPTANCE PENDING: release gate G-H |
| BW-REQ-2253 | A newly selected Connected Storage path is saved even before Home Assistant authorizes it; Repairs guides the one-time authorization, and no other path is substituted (#211). | `external_storage.py` saves the path; `repairs_support.py` raises the authorization Repairs issue | 2 linked tests (`test_connected_storage_lock.py`) | None (DL-213 O-1) | Owner check: select a path Home Assistant has not yet authorized; it is saved, Repairs guides authorization, no other path is used | IMPLEMENTED / OWNER ACCEPTANCE PENDING: one targeted check, MS-1 |
| BW-REQ-2259 | When a storage dependency is added or changed, its contract, the inventory, the Connected Storage household text, dependency validation, cleanup, tests, documentation and requirement traceability change together, and the change is verified on HA-DEV. | Process obligation; Connected Storage text names every governed dependency | 2 linked tests (`test_connected_storage_lock.py`) | WP-18 (DL-213) for the Voice Evidence dependency | Each later storage dependency (DL-213 O-2) | DEFERRED: carried to MS-6 (cross-cutting) |

**Impact.** None of the 13 blocks MA-1 or WP-20. Eight are carried to the milestone that realizes the
remainder (section 6). Five stay in MS-1: BW-REQ-1921 and BW-REQ-2253 need one targeted Owner check
each; BW-REQ-2059 and BW-REQ-2250 need failure-path evidence at release gates G-F and G-H; BW-REQ-2065
needs an automated test. WP-20 (Add Person) is the first package to create a native object and then
commit; it verifies BW-REQ-2065 for Persons. No release allocation changes.

### Core-wide Unsaved Changes Protection (DL-223, DL-224)

1. **Standards governing save behaviour.** DL-223 (BW-REQ-2274 to BW-REQ-2280) and DL-224 (permanent,
   integration-wide scope; completion gate BW-REQ-2281), recorded in
   [ui-patterns.md](../patterns/ui-patterns.md) *Unsaved Changes Protection*. Earlier rules it
   builds on: the vocabulary Save, gray until a valid change and then blue (DL-172, BW-REQ-1898);
   *Save selections* only for a change (review §56); the Area dialog asks before discarding (DL-173);
   the *Rename* appearance (review §162), amended for the unsaved states.
2. **Dirty-state detection.** Each surface keeps its own check (`workspaceDirty`, `groupDirty`,
   `mergedNameDirty`, `mergeDirty`, the Area dialog's `dirty()`) and registers it with the one shared
   guard (`unsaved-changes.js`).
3. **Navigation protection (built).** Every panel link, tab, breadcrumb and Place switch, closing the
   Area dialog, and browser Back and Forward within the panel ask through the three-action dialog;
   refresh and closing the tab get the browser's own warning. The two browser `confirm` prompts are
   gone. Home Assistant's sidebar is a documented platform limitation and an explicit exception to the
   integration-wide standard (DL-225): it is not protected, and no unsupported hook is added.
4. **Screens conforming.** Room Interaction and Room Environment cards, vocabulary cards, the Merged
   Place name, the Merge and Unmerge forms, the Create/Update Area dialog. Vocabulary Delete is an
   immediate commit (no warning). Integration and Household Settings stay Home Assistant's options flow.
5. **Merged Place.** *Rename* is outlined when clean and blue while the name is unsaved, saving or
   after a failure; label and operation unchanged (BW-REQ-2280).
6. **Shared work.** One mechanism and dialog in the existing panel code (BW-REQ-2279); no framework.
7. **Requirements.** BW-REQ-2274 to BW-REQ-2280 OWNER ACCEPTED (DL-225), with requirement-level Node
   tests; BW-REQ-2281 is a standing gate (release gate G-L), met by WP-19A for its own surfaces and
   verified package by package. BW-REQ-1898 is reused, not duplicated.
8. **Package and issue.** WP-19A (MS-1) COMPLETED; Issue #266 under #226 CLOSED (DL-225). The
   Merged Place correction carried by WP-15 is resolved. WP-16 is not expanded.
9. **Future screens.** WP-20, WP-21, WP-24, WP-25, WP-26, WP-50, WP-52 and WP-62 carry the standard as
   an acceptance criterion (`ui_standard_acceptance`), and release gate G-L holds every configuration
   package to it (DL-224 clause 1).
10. **Automated verification.** Node tests in CI (253 passed; 32 new), the official HA pytest suite
    unchanged (549 passed).
11. **Owner acceptance.** PASS on HA-DEV, Core 0.6.1 at `d4b10c5` (DL-225): "WP-19A tests correctly."

## 5. Sequence and critical path

1. **MS-1 Places and Foundation.** The engineering delta is complete (DL-221). MA-1 ran in part:
   five tests PASS and Rename functional PASS (DL-222). WP-19A, the Unsaved Changes Protection
   (DL-223, DL-224), is Owner accepted (DL-225). MA-1 is accepted (DL-226), and WP-10, WP-15, WP-16
   and WP-17 are complete.
2. **MS-2 People, Identity and Trust.** This is the critical chain WP-20 → WP-21 → WP-23 → WP-24. It
   starts when its own Foundation, Identity and Trust prerequisites are met. WP-20's prerequisite
   WP-15 is complete (DL-226) and DEC-08, which it implements, is Owner approved, so WP-20 is
   dependency-ready.
   Exception E-1 applies.
3. **MS-5 Explainability.** Its enabling track (WP-30A → WP-30B → WP-31) needs no Owner session and
   runs in parallel from now, because it has no prerequisite. WP-30B also supplies the Room event
   source that WP-19 Phase 2 needs.
4. **MS-3 Home Awareness.** It needs WP-31 and MS-2. WP-51 waits for DEC-17 and WP-52 for DEC-20.
5. **MS-4 Voice, Concierge, Communication and Continuity.** It needs MS-2, MS-3 and WP-31, and WP-83
   is unresolved. MA-5 is held in the same session where ready.
6. **MS-6 Release Readiness** on the release candidate.

The baseline's critical chain (WP-13A → WP-13 → WP-12 → WP-15 → WP-20 → WP-21 → WP-23 → WP-24 →
WP-83 → WP-80) runs through MS-1, MS-2 and MS-4 unchanged.

**Current step: MS-2 "Person Setup complete" (DL-242), IN PROGRESS (Issues #225 and #267).** One
build, deployed once and Owner accepted once: the capability catalog derived from installed
integrations (built, not yet deployed), the Home's resources and AI source in Core Settings (WP-26,
DL-243), each Person's connections (WP-25), the Person Concierge settings and conversation agents (the
Person Setup part of WP-83, DL-243), then the
WP-24 remainder, WP-22 enrollment after the E-1 consent-wording check, WP-91's voice comparison and accuracy test, then WP-23 (DL-268).

## 6. Requirement map

Each milestone's requirements, by state. The full per-requirement list, with its work packages,
tests and acceptance, is in [registers/release-1-delivery-map.json](registers/release-1-delivery-map.json).

A requirement whose obligation is realized by a later milestone's capability is carried there, with
its reason (DL-221). It is counted in the milestone that delivers it.

<!-- generated:carried -->
| Requirements | From | To | Reason |
|---|---|---|---|
| BW-REQ-1577 to BW-REQ-1578 | MS-1 | MS-2 | Floor adds no policy-scope tier: it holds now (no Floor tier exists) and is verified with the policy scopes of WP-24 (CAP-041) (DL-221) |
| BW-REQ-1576, BW-REQ-1579, BW-REQ-1583 | MS-1 | MS-4 | A Floor-shaped household term is resolved, projected per Room or reported unresolvable by Concierge (CAP-080, WP-60); the Places part is implemented and tested in MS-1 (DL-221) |
| BW-REQ-1585 | MS-1 | MS-5 | Decision Trace names a Floor target (CAP-090, WP-30) (DL-221) |
| BW-REQ-2052, BW-REQ-2243, BW-REQ-2246, BW-REQ-2248 | MS-1 | MS-2 | htbw.trust, Person-specific authorization and Specialized App Standard eligibility are delivered with People, Identity and Trust (CAP-025, CAP-041, CAP-032 with WP-76) (DL-221) |
| BW-REQ-2054 | MS-1 | MS-4 | The operational Stores htbw.identity, htbw.truth, htbw.stewardship and htbw.communication are created in MS-2 to MS-4; the placement row is complete when the last exists (DL-221) |
| BW-REQ-2055, BW-REQ-2076 | MS-1 | MS-5 | The Explainability repository and Core outbox (C10) are built with CAP-091 (DL-221) |
| BW-REQ-1917 to BW-REQ-1920, BW-REQ-2247 | MS-1 | MS-6 | Cross-cutting obligations of every package (the DL-175 Native-First gate; the Core UI framework across Places, People, behaviours and results), verified once at Release Readiness (DL-221) |
| BW-REQ-2053, BW-REQ-2056, BW-REQ-2249 | MS-1 | MS-2 | The remainder needs People: Person snapshots in the recovery evidence, native Persons and Users referenced and never copied, and Person-level retention consent in htbw.trust (WP-20, WP-21, WP-24); the Places and Household Settings parts are implemented and tested in MS-1 (DL-226) |
| BW-REQ-2245 | MS-1 | MS-5 | Installed, enabled and ready stay distinct for Voice Evidence (IC-3 DL-204, DL-213); the next extension is the Explainability App (WP-30C), where the obligation is complete (DL-226) |
| BW-REQ-2051 | MS-1 | MS-4 | htbw.household holds every MS-1 record kind (IC-3 DL-204, X-1 DL-208); Home identity (WP-26), Delivery Surface declarations (WP-61) and the Person partition (WP-20, WP-21) complete the placement row (DL-226) |
| BW-REQ-2244 | MS-1 | MS-6 | Integration Settings is the lifecycle surface for Connected Storage and Voice Evidence (DL-213); extension installation, compatibility, removal and recovery are completed with the removal contract (WP-72) (DL-226) |
| BW-REQ-2242, BW-REQ-2259 | MS-1 | MS-6 | Cross-cutting obligations of every package (no duplicated integration or device management; every storage dependency change made together and verified on HA-DEV), verified once at Release Readiness as BW-REQ-1917 to BW-REQ-1920 (DL-226) |
<!-- /generated:carried -->

<!-- generated:ranges -->
**MS-1 Places and Foundation** (14 accepted at feature level)

| State | Requirements |
|---|---|
| OWNER ACCEPTED | BW-REQ-0009 to BW-REQ-0010, BW-REQ-0027, BW-REQ-0031, BW-REQ-0033 to BW-REQ-0035, BW-REQ-0037, BW-REQ-0039 to BW-REQ-0040, BW-REQ-0043, BW-REQ-0138 to BW-REQ-0143, BW-REQ-1581, BW-REQ-1895, BW-REQ-1897, BW-REQ-1901, BW-REQ-1976, BW-REQ-2043 to BW-REQ-2050, BW-REQ-2057 to BW-REQ-2058, BW-REQ-2060 to BW-REQ-2064, BW-REQ-2066 to BW-REQ-2075, BW-REQ-2077 to BW-REQ-2090, BW-REQ-2251 to BW-REQ-2252, BW-REQ-2254 to BW-REQ-2258, BW-REQ-2260 to BW-REQ-2280, BW-REQ-2325 to BW-REQ-2327, BW-REQ-2336 to BW-REQ-2338 |
| VERIFIED | BW-REQ-0002 to BW-REQ-0004, BW-REQ-0025, BW-REQ-0030, BW-REQ-0036, BW-REQ-0038, BW-REQ-0041 to BW-REQ-0042, BW-REQ-0044, BW-REQ-1243, BW-REQ-1254 to BW-REQ-1263, BW-REQ-1574 to BW-REQ-1575, BW-REQ-1580, BW-REQ-1582, BW-REQ-1821 to BW-REQ-1824, BW-REQ-1828, BW-REQ-1830 to BW-REQ-1833, BW-REQ-1835 to BW-REQ-1836, BW-REQ-2250, BW-REQ-2253, BW-REQ-2281, BW-REQ-2323 to BW-REQ-2324, BW-REQ-2328 to BW-REQ-2329, BW-REQ-2614 to BW-REQ-2615, BW-REQ-2617 to BW-REQ-2624, BW-REQ-2654 to BW-REQ-2657, BW-REQ-2667 to BW-REQ-2670 |
| IMPLEMENTED | BW-REQ-0001, BW-REQ-0005 to BW-REQ-0008, BW-REQ-0011 to BW-REQ-0024, BW-REQ-0026, BW-REQ-0028 to BW-REQ-0029, BW-REQ-0032, BW-REQ-0049 to BW-REQ-0137, BW-REQ-0144, BW-REQ-0146 to BW-REQ-0214, BW-REQ-1136 to BW-REQ-1137, BW-REQ-1141 to BW-REQ-1142, BW-REQ-1144 to BW-REQ-1146, BW-REQ-1228 to BW-REQ-1234, BW-REQ-1244 to BW-REQ-1245, BW-REQ-1338 to BW-REQ-1344, BW-REQ-1348 to BW-REQ-1354, BW-REQ-1584, BW-REQ-1774 to BW-REQ-1775, BW-REQ-1777 to BW-REQ-1778, BW-REQ-1812 to BW-REQ-1814, BW-REQ-1825 to BW-REQ-1827, BW-REQ-1829, BW-REQ-1834, BW-REQ-1837 to BW-REQ-1856, BW-REQ-1859 to BW-REQ-1891, BW-REQ-1893 to BW-REQ-1894, BW-REQ-1902 to BW-REQ-1916, BW-REQ-1921, BW-REQ-2059, BW-REQ-2065, BW-REQ-2660 |
| BLOCKED | BW-REQ-1892, BW-REQ-1977 |

**MS-2 People, Identity and Trust** (31 accepted at feature level)

| State | Requirements |
|---|---|
| OWNER ACCEPTED | BW-REQ-0691, BW-REQ-1217, BW-REQ-1331 to BW-REQ-1334, BW-REQ-1336, BW-REQ-1521 to BW-REQ-1524, BW-REQ-2282, BW-REQ-2284, BW-REQ-2287 to BW-REQ-2288, BW-REQ-2290 to BW-REQ-2291, BW-REQ-2297, BW-REQ-2299, BW-REQ-2371 to BW-REQ-2378, BW-REQ-2386 to BW-REQ-2395, BW-REQ-2406 to BW-REQ-2408, BW-REQ-2414, BW-REQ-2417 to BW-REQ-2418, BW-REQ-2431, BW-REQ-2460 to BW-REQ-2463, BW-REQ-2468 |
| VERIFIED | BW-REQ-0496, BW-REQ-0530, BW-REQ-0627, BW-REQ-0695, BW-REQ-0698, BW-REQ-0744, BW-REQ-0752, BW-REQ-1213, BW-REQ-1215, BW-REQ-1218, BW-REQ-1221 to BW-REQ-1222, BW-REQ-1703, BW-REQ-1706, BW-REQ-1776, BW-REQ-1857, BW-REQ-2009 to BW-REQ-2014, BW-REQ-2017 to BW-REQ-2024, BW-REQ-2032 to BW-REQ-2034, BW-REQ-2040 to BW-REQ-2041, BW-REQ-2056, BW-REQ-2123, BW-REQ-2249, BW-REQ-2289, BW-REQ-2296, BW-REQ-2300 to BW-REQ-2307, BW-REQ-2309 to BW-REQ-2322, BW-REQ-2330 to BW-REQ-2335, BW-REQ-2342 to BW-REQ-2343, BW-REQ-2349 to BW-REQ-2351, BW-REQ-2353, BW-REQ-2359 to BW-REQ-2361, BW-REQ-2380 to BW-REQ-2383, BW-REQ-2410, BW-REQ-2412, BW-REQ-2421, BW-REQ-2496 to BW-REQ-2502, BW-REQ-2553, BW-REQ-2600 |
| IMPLEMENTED | BW-REQ-0479 to BW-REQ-0495, BW-REQ-0497 to BW-REQ-0529, BW-REQ-0531 to BW-REQ-0602, BW-REQ-0620 to BW-REQ-0626, BW-REQ-0628 to BW-REQ-0629, BW-REQ-0641 to BW-REQ-0690, BW-REQ-0692 to BW-REQ-0694, BW-REQ-0696 to BW-REQ-0697, BW-REQ-0699 to BW-REQ-0743, BW-REQ-0745 to BW-REQ-0751, BW-REQ-0753 to BW-REQ-0817, BW-REQ-1211 to BW-REQ-1212, BW-REQ-1214, BW-REQ-1216, BW-REQ-1219 to BW-REQ-1220, BW-REQ-1224 to BW-REQ-1226, BW-REQ-1345 to BW-REQ-1347, BW-REQ-1537 to BW-REQ-1554, BW-REQ-1577 to BW-REQ-1578, BW-REQ-1704 to BW-REQ-1705, BW-REQ-1722, BW-REQ-1724, BW-REQ-1726 to BW-REQ-1727, BW-REQ-1729, BW-REQ-1731 to BW-REQ-1750, BW-REQ-1764 to BW-REQ-1773, BW-REQ-1804 to BW-REQ-1806, BW-REQ-1991 to BW-REQ-2008, BW-REQ-2015 to BW-REQ-2016, BW-REQ-2025 to BW-REQ-2031, BW-REQ-2035 to BW-REQ-2039, BW-REQ-2042, BW-REQ-2052 to BW-REQ-2053, BW-REQ-2108 to BW-REQ-2118, BW-REQ-2120 to BW-REQ-2122, BW-REQ-2124 to BW-REQ-2127, BW-REQ-2243, BW-REQ-2246, BW-REQ-2248, BW-REQ-2283, BW-REQ-2285 to BW-REQ-2286, BW-REQ-2292 to BW-REQ-2295, BW-REQ-2298, BW-REQ-2308, BW-REQ-2339 to BW-REQ-2341, BW-REQ-2344 to BW-REQ-2348, BW-REQ-2352, BW-REQ-2362 to BW-REQ-2363, BW-REQ-2379, BW-REQ-2384 to BW-REQ-2385, BW-REQ-2409, BW-REQ-2411, BW-REQ-2413, BW-REQ-2415 to BW-REQ-2416, BW-REQ-2419 to BW-REQ-2420, BW-REQ-2428 to BW-REQ-2429, BW-REQ-2432 to BW-REQ-2442, BW-REQ-2444 to BW-REQ-2445, BW-REQ-2448 to BW-REQ-2459, BW-REQ-2464 to BW-REQ-2467, BW-REQ-2469 to BW-REQ-2495, BW-REQ-2503 to BW-REQ-2527, BW-REQ-2540 to BW-REQ-2552, BW-REQ-2554, BW-REQ-2584 to BW-REQ-2585, BW-REQ-2594 to BW-REQ-2599, BW-REQ-2601, BW-REQ-2603 to BW-REQ-2613 |
| NOT IMPLEMENTED | BW-REQ-0613 to BW-REQ-0619, BW-REQ-0630 to BW-REQ-0640, BW-REQ-0818 to BW-REQ-0920, BW-REQ-1480 to BW-REQ-1493, BW-REQ-1525 to BW-REQ-1536, BW-REQ-1723, BW-REQ-1725, BW-REQ-1728, BW-REQ-1730, BW-REQ-1751 to BW-REQ-1763 |
| BLOCKED | BW-REQ-1858, BW-REQ-2119 |

**MS-5 Explainability and Evidence**

| State | Requirements |
|---|---|
| IMPLEMENTED | BW-REQ-1585, BW-REQ-2055, BW-REQ-2076, BW-REQ-2245 |
| NOT IMPLEMENTED | BW-REQ-0045 to BW-REQ-0048, BW-REQ-0145, BW-REQ-0320, BW-REQ-0395, BW-REQ-0478, BW-REQ-0603 to BW-REQ-0612, BW-REQ-0921, BW-REQ-1034 to BW-REQ-1035, BW-REQ-1403, BW-REQ-1406 to BW-REQ-1409, BW-REQ-1412, BW-REQ-1416, BW-REQ-1586 to BW-REQ-1613, BW-REQ-1616 to BW-REQ-1688, BW-REQ-1707 to BW-REQ-1709, BW-REQ-1791 to BW-REQ-1793, BW-REQ-2128 to BW-REQ-2185, BW-REQ-2233, BW-REQ-2354 to BW-REQ-2358, BW-REQ-2528 to BW-REQ-2539, BW-REQ-2649 to BW-REQ-2652, BW-REQ-2659 |

**MS-3 Home Awareness: Truth, Environment, Assets and Stewardship**

| State | Requirements |
|---|---|
| NOT IMPLEMENTED | BW-REQ-0215 to BW-REQ-0319, BW-REQ-0396 to BW-REQ-0477, BW-REQ-1130 to BW-REQ-1133, BW-REQ-1138 to BW-REQ-1140, BW-REQ-1156 to BW-REQ-1157, BW-REQ-1159 to BW-REQ-1160, BW-REQ-1162 to BW-REQ-1163, BW-REQ-1166, BW-REQ-1168 to BW-REQ-1184, BW-REQ-1236 to BW-REQ-1237, BW-REQ-1241, BW-REQ-1278 to BW-REQ-1312, BW-REQ-1335, BW-REQ-1404 to BW-REQ-1405, BW-REQ-1410 to BW-REQ-1411, BW-REQ-1413 to BW-REQ-1415, BW-REQ-1417 to BW-REQ-1454, BW-REQ-1469 to BW-REQ-1479, BW-REQ-1494 to BW-REQ-1520, BW-REQ-1779 to BW-REQ-1788, BW-REQ-1796, BW-REQ-1810 to BW-REQ-1811, BW-REQ-1815 to BW-REQ-1820, BW-REQ-2219 to BW-REQ-2221, BW-REQ-2223 to BW-REQ-2225, BW-REQ-2227 to BW-REQ-2232, BW-REQ-2685 to BW-REQ-2691 |
| BLOCKED | BW-REQ-1194 to BW-REQ-1196, BW-REQ-1223, BW-REQ-1227, BW-REQ-1235, BW-REQ-1238 to BW-REQ-1240, BW-REQ-1242, BW-REQ-1465 to BW-REQ-1468, BW-REQ-1555 to BW-REQ-1559, BW-REQ-2222, BW-REQ-2226 |

**MS-4 Voice, Concierge, Communication and Continuity**

| State | Requirements |
|---|---|
| VERIFIED | BW-REQ-2051, BW-REQ-2365, BW-REQ-2397 to BW-REQ-2403 |
| IMPLEMENTED | BW-REQ-1362 to BW-REQ-1365, BW-REQ-1367 to BW-REQ-1372, BW-REQ-1576, BW-REQ-1579, BW-REQ-1583, BW-REQ-2054, BW-REQ-2364, BW-REQ-2366 to BW-REQ-2370, BW-REQ-2396, BW-REQ-2404 to BW-REQ-2405 |
| NOT IMPLEMENTED | BW-REQ-0321 to BW-REQ-0394, BW-REQ-0922 to BW-REQ-0992, BW-REQ-1002 to BW-REQ-1033, BW-REQ-1134 to BW-REQ-1135, BW-REQ-1143, BW-REQ-1197 to BW-REQ-1210, BW-REQ-1264 to BW-REQ-1277, BW-REQ-1313 to BW-REQ-1322, BW-REQ-1366, BW-REQ-1373 to BW-REQ-1402, BW-REQ-1455 to BW-REQ-1464, BW-REQ-1560 to BW-REQ-1573, BW-REQ-1614 to BW-REQ-1615, BW-REQ-1689 to BW-REQ-1702, BW-REQ-1710 to BW-REQ-1721, BW-REQ-1984 to BW-REQ-1990, BW-REQ-2186 to BW-REQ-2218, BW-REQ-2234 to BW-REQ-2241, BW-REQ-2422 to BW-REQ-2426, BW-REQ-2430, BW-REQ-2555 to BW-REQ-2583, BW-REQ-2586 to BW-REQ-2593, BW-REQ-2625 to BW-REQ-2648, BW-REQ-2653, BW-REQ-2658, BW-REQ-2661 to BW-REQ-2665, BW-REQ-2671 to BW-REQ-2684 |

**MS-6 Release Readiness** (1 accepted at feature level)

| State | Requirements |
|---|---|
| OWNER ACCEPTED | BW-REQ-1982 |
| VERIFIED | BW-REQ-1246 to BW-REQ-1253, BW-REQ-1794, BW-REQ-1943, BW-REQ-1953, BW-REQ-1955, BW-REQ-1970, BW-REQ-2259 |
| IMPLEMENTED | BW-REQ-1147 to BW-REQ-1155, BW-REQ-1158, BW-REQ-1161, BW-REQ-1164 to BW-REQ-1165, BW-REQ-1167, BW-REQ-1355 to BW-REQ-1361, BW-REQ-1789 to BW-REQ-1790, BW-REQ-1795, BW-REQ-1797, BW-REQ-1807 to BW-REQ-1809, BW-REQ-1896, BW-REQ-1898 to BW-REQ-1900, BW-REQ-1917 to BW-REQ-1920, BW-REQ-1922 to BW-REQ-1942, BW-REQ-1944 to BW-REQ-1952, BW-REQ-1954, BW-REQ-1956 to BW-REQ-1969, BW-REQ-1971 to BW-REQ-1975, BW-REQ-2091 to BW-REQ-2107, BW-REQ-2242, BW-REQ-2244, BW-REQ-2247 |
| BLOCKED | BW-REQ-1036 to BW-REQ-1129, BW-REQ-1978 |
<!-- /generated:ranges -->

### Outside Release 1.0

<!-- generated:deferred -->
| Capability | Release | Name |
|---|---|---|
| CAP-034 | UNASSIGNED | Passive conversation-state evidence |
| CAP-083 | UNASSIGNED | Compound intent and compound parameter handling |
| CAP-150 | UNVERIFIED | Home Intelligence hosting boundary |
| CAP-151 | UNASSIGNED | Household Knowledge Provider pipeline |
| CAP-152 | UNASSIGNED | Generated behavior authoring |
| CAP-153 | R3-EXTENSION | Additional Editions: Layer 0 Foundation portability |
| CAP-160 | R2-COMMITTED | Extended Intelligence request/answer through a versioned interface |
| CAP-161 | UNASSIGNED | Private coding AI appliance boundary |
| CAP-163 | EXPLORATORY | Extended Intelligence directional capability families |
| CAP-165 | R2-COMMITTED | Advanced Analytics |
| CAP-180 | UNVERIFIED | Distribution repository split (Marketplace Integration plus App) |
<!-- /generated:deferred -->

## 7. Findings

Findings are recorded in
[registers/delivery-milestones.json](registers/delivery-milestones.json) `findings`:
- **F-1.** Room Posture, audio and Follow-Me belong to Continuity and Concierge (MS-4), not to
  Places. No approved Places requirement defines them.
- **F-2.** 23 CAP-112 requirements are open, yet they are assigned only to completed packages.
  *Resolved (DL-221):* CAP-112 readiness now matches the recorded WP-13 and WP-18 evidence. Ten of
  the 23 are carried to the milestones that realize them, with the governance obligations BW-REQ-1918
  and BW-REQ-1919. Thirteen stay in MS-1 for an Owner statement on coverage. No acceptance is
  inferred. *Reconciled (DL-226):* of the thirteen, eight are carried and five stay in MS-1 with
  named evidence (section *CAP-112 reconciliation*); none is accepted.
- **F-3.** The baseline still shows refactoring as required for CAP-003 and CAP-006, which is stale.
  *Resolved (DL-221):* a legacy module change counts as pending only while a package that makes it is
  open.
- **F-4.** CAP-012 (Home identity) needs contract text before it can be built, and is placed in MS-4.
- **F-5.** MA-1 showed that *Rename* did not signal an unsaved change (DL-222). The Owner approved a
  Core-wide standard (DL-223), and its new feature CAP-115 is placed in MS-1 with WP-19A.
- **F-6.** WP-19A could not use Home Assistant's own navigation guard: it is not part of the
  documented custom panel interface. Sidebar navigation is therefore not held; every Core-controlled
  route asks, and the browser's warning covers refresh and closing the tab. *Resolved (DL-225):* the
  Owner recorded the sidebar route as a documented platform limitation and an explicit exception to
  the integration-wide standard.

None of these is an architectural contradiction. Each is a record-state or definition item.

## Related documents

- [release-1-implementation-baseline.md](release-1-implementation-baseline.md)
- [requirements-baseline.md](requirements-baseline.md)
- [../patterns/core-object-experience-standard.md](../patterns/core-object-experience-standard.md)
- [../reference-home/production-behavior-preservation/concierge-helper-inventory.md](../reference-home/production-behavior-preservation/concierge-helper-inventory.md)
