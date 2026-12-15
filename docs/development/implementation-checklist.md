# Implementation Checklist

> **Document status: Operational.**
> Non-architectural process/checklist document. Canonical architecture:
> [../architecture/framework.md](../architecture/framework.md). Terminology:
> [../models/glossary.md](../models/glossary.md).
> Where this document names **Voice Identity** or **Asset Intelligence** as an ownership domain, it
> refers to the separately released **repository**, not to an HTBW Core layer. HTBW Core has no Voice
> Identity layer: the responsibility is **Identity**, and voice is one evidence source. See
> [../models/glossary.md](../models/glossary.md) section "Products versus responsibilities".

## E12-R1 Validation Requirements

Before executing E12 readiness work:

- verify R1 reviewed
- verify HACS readiness criteria documented
- verify Platinum readiness criteria documented
- verify diagnostics readiness documented
- verify repairs readiness documented
- verify translation readiness documented
- verify accessibility readiness documented
- verify testing readiness documented
- verify documentation readiness documented
- verify upgradeability readiness documented
- verify release readiness documented
- verify migration readiness documented
- verify readiness matrix documented
- verify governance traceability documented

## E15-G1 Execution-Governance Validation Requirements

Before executing any issue:

- verify ADR review completed
- verify Contract review completed
- verify Model review completed
- verify Existing Implementation review completed
- verify GitHub Issue review completed
- verify authority order followed
- verify no conflicts identified
- verify stop conditions checked
- verify governance traceability documented

## E15-G2 Prompt-Governance Requirements

Before executing implementation work:

- verify standard prompt header used
- verify ADR review completed
- verify Contract review completed
- verify Model review completed
- verify Existing Implementation review completed
- verify GitHub Issue review completed
- verify authority order followed
- verify no conflicts identified
- verify governance traceability documented

## E15-G3 Execution-Review Validation Requirements

Before issue closure:

- verify Architecture Alignment reviewed
- verify Contract Alignment reviewed
- verify Model Alignment reviewed
- verify Ownership Alignment reviewed
- verify Existing Implementation Alignment reviewed
- verify all five review categories completed
- verify no conflicts identified
- verify governance traceability documented
- verify review evidence documented

## E15-G4 Ownership-Drift Validation Requirements

Before approving any roadmap or implementation review:

- verify HTBW ownership preserved
- verify Concierge ownership preserved
- verify Voice Identity ownership preserved
- verify Asset Intelligence ownership preserved
- verify governance ownership remains explicit
- verify ownership drift review completed
- verify no ownership ambiguity exists
- verify correction workflow executed if drift detected
- verify governance traceability documented

## E15-G5 Roadmap Coverage Validation Requirements

Before roadmap closure review:

- verify roadmap coverage review completed
- verify dependency review completed
- verify ownership drift review completed
- verify readiness reviews completed
- verify no roadmap gaps identified
- verify governance traceability documented

## E15-G6 Closure Validation Requirements

Before future implementation work:

- verify E15 closure review completed
- verify roadmap closure approved
- verify governed implementation required
- verify architecture amendment path reviewed
- verify authority order followed
- verify governance traceability maintained
## Native-First Deviation Approval Gate (DL-175, Issue #226)

Before implementing, and again before merging, any change:

- verify the issue records the Native-First assessment from
  [../governance/home-assistant-distribution-and-quality-standard.md](../governance/home-assistant-distribution-and-quality-standard.md)
  §6.2 (native mechanism, supported API, deviation required, deviation record, Owner approval, Quality
  Scale impact, security impact, test evidence, runtime acceptance)
- verify every interface relied on is classified (supported public, documented internal, undocumented
  internal, supported third-party, BehavesWell-specific)
- verify every material deviation has a deviation record (A – P) and the Owner's explicit approval for
  that use case, quoted with its source; otherwise stop: the issue does not pass implementation
  governance
- verify no approval is inferred from earlier implementation, tests, CI, deployment, unrelated
  acceptance, or a similar approved deviation
- verify `ha-icon` is written only by `nativeIcon()` in `frontend/area-icon.js`, only on the five
  DL-176 surfaces, and that no other `ha-*` element, private loader, cache or icon file is used
  (`tests/frontend/native-icon.test.mjs`); for a Home Assistant frontend release, run the DL-176
  re-verification
- verify `ha-state-icon` is written only by `frontend/entity-icon.js`, opted into only by the two
  DL-177 Devices & Capabilities surfaces and called from `places.js` only for the DL-178 Room
  Environment selected-source icon, given only Home Assistant's own state object, and that no
  private icon-translation API, icon file or loader is used (`tests/frontend/entity-icon.test.mjs`); for
  a Home Assistant frontend release, run the DL-177 re-verification
- verify every resource icon comes from its authoritative source (DL-178 §7): no icon inferred from a
  name, category or Asset Type, no type-to-icon table, and no duplicate icon metadata

## Home Assistant Native UI and Gold/Platinum (DL-172, Issue #226)

Before merging any BehavesWell Core change:

- verify each changed UI control names its Home Assistant Design System reference, and any deviation is
  recorded ([../patterns/ui-patterns.md](../patterns/ui-patterns.md), "Home Assistant Design System
  authority")
- verify no `ha-*` element, framework, npm toolchain, or undocumented frontend dependency was added
  without Owner approval
- verify native Home Assistant fields (Area, Person, Floor) are reached through Home Assistant's own
  experience, never duplicated
- verify light and dark themes, narrow width, keyboard focus, and touch targets for changed controls
- verify the change-specific Quality Scale assessment lists affected rules as satisfied, partially
  satisfied, not satisfied, not applicable, or evidence unavailable, and claims nothing without evidence

## Create/Update Area modal (DL-173, Issue #226)

Before merging any change to the Create/Update Area modal or its callers:

- verify it reads and writes only Home Assistant's Area, Floor and Label registries and
  `/api/image/upload`, with the household's own session, and stores nothing in BehavesWell
- verify an update sends only changed fields, and never the Temperature or Humidity source (DL-157)
- verify no Delete Area, inline Floor creation, private dialog hook, or version-specific frontend import
  is added
- verify refusals keep the modal open with every pending value, and success is reported only after Home
  Assistant confirms
- verify the icon catalog stays bounded and regenerated only by `scripts/mdi_icons/build_area_icons.py`
  (`tests/test_area_icons.py`)
- verify listing cards carry no pencil and Merged Places never show one
- verify Place cards and the selected Place header show the native Area picture or icon before the generic
  Places icon, never an inferred icon, and Merged Places keep the generic icon (DL-174)
- verify the Places toolbar buttons share `.button` geometry: secondary outlined, *Add Place* accent
  (DL-174)
- verify Merge and Unmerge form actions use `.button.accent` / `.button.plain` in every state, with no
  legacy `.action`/`.secondary` (review Part XXI)
- verify a visual change in a real browser (computed radius, height, padding), not only class names,
  and remember the panel's modules are fingerprinted per Home Assistant start (`panel.py`)
- verify a frontend-only deployment is reported as visible only after the next Home Assistant restart.
  The fingerprint does not change on deploy or entry reload (review §155). Keep the fingerprinted URLs;
  add no other caching mechanism

## Configuration recovery (DL-179, Issue #226)

Merged Place recovery is implemented (review Part XX); the P-09 proposal (Part XIX) is historical.
Before merging any change to Merged Places, Room subentries, their persistence, or `recovery.py` /
`repairs.py`:

- verify the active subentry stays the only authority and the recovery record is never read for
  ordinary behaviour (Places, discovery, Room Interaction, Room Environment)
- verify every governed Merged Place write updates the evidence right after its commit and reports
  `recovery_protected` from a confirmed (read-back) write
- verify any new code path that removes or re-adds a Merged Place subentry runs inside
  `MergedPlaceRecovery.governed`, so a mid-change reload is not misread as a deletion
- verify nothing is restored, discarded or distributed without a completed Repairs fix-flow choice, and
  that a failed or mismatched restore keeps the evidence and the issue
- verify no pre-delete hook, private storage access, or subentry ID reuse is relied on
- verify records copy only the Merged Place subentry, and logs and diagnostics carry no identifiers,
  names, configuration or secrets
- verify individual Place, Person and Asset recovery are not added without their own Owner approval
  (DL-179 §5, §8, §9); configuration recovery never restores authorization
- verify Owner runtime acceptance follows the review §156 checkpoints. They use disposable Merged Places
  only, one checkpoint at a time, and are run by the Owner; agents perform no deletion, restore or
  removal on the Owner's behalf. The Owner ran A – E on 2026-12-11: core recovery lifecycle Owner
  runtime PASS (review §164). Confirmation refusal, disabled-Integration recovery, corrupt files, write
  failures and complete removal remain automated evidence only. The Owner formally accepted the tested
  lifecycle on 2026-12-15 (review §184); a change to recovery must not weaken any accepted checkpoint
- verify narrow-width navigation work follows review §190 (existing compact menu, Home Assistant
  tokens, no new navigation model) and is authorized before code
- verify any change to `async_get_supported_subentry_types` or the Room subentry flow keeps every
  existing Room subentry loading, listed and deletable, and changes no Room data (review §166). Removing
  `room` there also removes the Room cog, which `home-assistant-quality.md` cites as the Gold
  reconfiguration-flow evidence: re-assess that rule first. Do not set `single_config_entry`, which
  would abort the App's hassio rediscovery
- verify no change moves Room or Merged Place configuration out of config subentries, or retires the
  `room` subentry flow, before the Owner approves review §182 (D1 – D3). The Owner's 2026-12-15 target
  (one household entry, no visible Room subentries) is direction, not an approved design. Any approved
  migration must follow the §177 pre-conditions, verify-before-remove order, major version bump and
  stop rules, and must never start with empty configuration when a store is unreadable
- verify Integration removal still deletes the whole recovery store, readable or not (DL-179 M-6,
  Option A, Owner decision 2026-12-11; review §161), while deleting one Merged Place keeps its
  evidence and a normal Unmerge retires it; no removal-interception mechanism is added

## Operation Security Declaration (DL-166, Issue #226)

Before merging any BehavesWell operation (UI action, backend command, WebSocket handler, configuration
mutation, provider access, automation authorization, Asset relationship, Person or Place
configuration):

- verify the operation has its own Operation Security Declaration, never one shared by a whole screen
  ([../governance/behaveswell-core-architecture-consolidation-review.md](../governance/behaveswell-core-architecture-consolidation-review.md) §19)
- verify the declaration names the operation identifier, resource type, read/write classification,
  required effective role, required native Home Assistant permission, Person/Place scope, Operational
  Trust requirements, backend enforcement location, and audit requirement
- verify enforcement is in the backend, never only by hiding a control
- verify automated tests prove refusal for each insufficient role and for system users
- verify no native administrator operation is performed for a non-administrator through the
  integration's own identity
