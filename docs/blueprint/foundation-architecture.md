# BehavesWell Foundation Architecture (Deliverable 16)

> **Document status: Operational — Foundation architecture SUBSTANTIALLY COMPLETE; OWNER APPROVED DESIGN
> BASIS (DEC-24, DL-198, at `def35ef7a1f989b45f565cfd6a923c9ff355ae46`).** The design basis for
> implementation, read with DL-190 to DL-197. Where documents differ, the
> [decision ledger](../governance/decision-ledger.md) and accepted contracts prevail, then the decision
> package ([authority order](../governance/authority-order.md)). Governance is exception-driven (DL-198);
> execution follows [release-1-implementation-baseline.md](release-1-implementation-baseline.md).
> Every amendment a recommendation needs is named under its decision; nothing is amended here. Tables
> between `generated` markers are rebuilt from [registers/foundation.json](registers/foundation.json) and
> [registers/requirements.json](registers/requirements.json) by `python scripts/blueprint/blueprint.py
> inventory`; edit the register, not the table. Index: [README.md](README.md). Version 0.9.0-proposed,
> 2026-12-19, on `c222994` (DL-187: identity-evidence privacy notes in sections 8 and 14; GAP-39, GAP-40);
> section 14 note revised on `1601e8b` for DL-188 (authorization restore integrity) and on `e2a789c` for
> DL-189 (Owner restore model; Voice Evidence restoration), and on `3690e96` for DL-190 (DEC-05 approved). Revised on `98e84c3`: the six component decisions are approved (DL-191 to DL-196) and the greenfield development direction is recorded (DL-197) (decision package section 29; DEC-24 stays PROPOSED). Section 4 holders revised 2026-12-21 for DL-203 (PE-03): the household Voice Identity settings are held in `htbw.household`; the entry keeps installation and provider-connection settings.
> Version 0.8.0-proposed, 2026-12-19, on baseline `b0e6364` (Owner direction DL-186: the directions accepted in principle,
> RD-4 and RD-5 as directed, GAP-37 assigned to WP-76, GAP-38 recorded; earlier version 0.7.0 on
> `b4e76c2` for DL-184 and DL-185). **The consequential questions (DEC-03, DEC-04, DEC-05, DEC-08,
> DEC-09, DEC-10, DEC-12) are resolved for Owner decision in
> [foundation-decision-package.md](foundation-decision-package.md)**; where the two differ, the package
> states the current recommendation (notably: two configuration Stores, not three).

**Classification:** ENGINEERING (architecture and governance) · **Release relationship:** Release 1.0
Foundation, Release 2.0 architectural dependencies, Release 3.0 extensibility · **Requirements:** the
whole baseline as a coverage instrument (section 18), assigned to the Foundation responsibilities FR-01 to
FR-21 · **Implementation:** not authorized.

**Status markers:** **IMPLEMENTED** · **OWNER ACCEPTED** · **APPROVED BUT NOT BUILT** · **PROPOSED** ·
**UNRESOLVED** (as in [master-architecture.md](master-architecture.md)). This document finalizes, for
Owner decision, what the master architecture left open; where they differ, this document states the
recommendation and the master architecture states the governed baseline.

---

## 1. The architecture in one page

**What components exist.** Home Assistant (CMP-HA) owns every native object. BehavesWell Core (CMP-CORE)
is one Home Assistant integration with 21 Foundation responsibilities (section 2), grouped by what they
own, not one component per requirement. Three separately owned products sit beside it: the Voice
Evidence App (CMP-VE), the Asset Intelligence predecessor (CMP-AI, until its records are adopted and it
is retired) and, in Release 2.0, the Extended Intelligence appliance (CMP-EI).

**What each owns.** Home Assistant: Areas, Floors, Labels, People, Users, Devices, Entities, config
entries, Recorder. Core: its extensions keyed by native IDs (Places configuration, Person extensions,
trust records), its governed records (Facts, evidence, Communications, Asset Records, Explainability
Records) and the native objects it creates for itself (a household service device, Asset Devices,
managed labels, its entities and Repairs issues). The App: Voiceprints and matching. The appliance: its
inference and knowledge store.

**How they communicate.** Core reads native registries and state, and writes native objects only through
Home Assistant's own commands. The panel talks to Core over the `htbw/*` websocket API (IF-04).
Automations see Core through entities, event entities and actions (IF-10). The App is reached through
Supervisor discovery (IF-07). The appliance will be reached only through the versioned IF-11 contract,
after Core has authorized the Person and the purpose.

**Where data lives.** One household config entry holds installation and provider-connection settings.
Core configuration lives in two Store files: `htbw.household` (with a private Person partition) and
`htbw.trust` (every authority record), beside the existing recovery Store (section 4; consistency and
corruption rules in the decision package). Governed records live in
Store files per owning responsibility (DL-92). Core always explains by reconstruction; where the household installs
the optional Explainability App, Explainability Records are committed to Core's durable outbox and held
by the App, protected by native Home Assistant backup (sections 6 and 25). Voiceprints stay in the App's branch of
Connected Storage, and external knowledge stays on the appliance.

**What happens when something fails.** Nothing loads as empty, no fallback authority is invented and a
decision never waits for an explanation to be written. The per-responsibility matrix is in section 15.

**What happens when Core is removed.** Configuration, recovery evidence, Core-owned devices, entities,
labels and Repairs issues are removed, and so are trust records and Core's governed operational records
(Owner direction, DL-184). Historical Explainability evidence follows its own retention and
household-directed erasure and never restores authorization (removal matrix in the decision package). Native objects and separately owned data are never touched (section 14).

**How Release 2.0 extends it.** Through IF-11 and the Explainability correlation already built for
Release 1.0, without redesigning Core (section 12).

**What is reserved for Release 3.0.** Versioned interfaces, per-responsibility schema versions and
provider roles; no framework is built for features nobody has defined (section 13).

**Why.** Each choice starts from the native mechanism. A BehavesWell extension appears only where the
native mechanism cannot hold the governed meaning, and each is the smallest one that serves every known
consumer (sections 3 and 17).

---

## 2. Recommended Foundation responsibilities (Deliverable A)

The checklist letters are the directive's coverage list (A native relationships … X Release 3.0
boundaries). Every item A to X has at least one home; several share one responsibility. Full fields
(does-not-own, native mechanisms, interfaces, authorization, failure, removal, reuse) are in
[foundation.json](registers/foundation.json); the component architecture is VIEW-C in
[diagrams.md](diagrams.md).

<!-- generated:responsibilities -->
| ID | Responsibility | Checklist | Owns | Placement | Features | Requirements (R1) | Status |
|---|---|---|---|---|---|---|---|
| FR-01 | Native subject reference and provisioning | A C D | Nothing native. Owns the reference rules (DL-31, DL-104) and the Foundation object model (CAP-013). | none (native registries) | CAP-001 CAP-002 CAP-011 CAP-013 CAP-020 | 104 (104) | **IMPLEMENTED** — Places discovery and Add Place IMPLEMENTED and Slice 1 OWNER ACCEPTED; Add Person not begun (Slice 3 not authorized); CAP-013 conformance is WP-17. |
| FR-02 | Core configuration persistence and the household entry | B S V | Storage layout, schema versions, migrations, initialization markers, write verification and corruption handling for Core configuration. | Config entry: installation and provider-connection settings and Store initialization markers. Configuration Stores htbw.household (private, with the Person partition) and htbw.trust (private); recovery evidence in the existing Store htbw.merged_place_recovery. | CAP-112 | 63 (63) | **PROPOSED** — Today Room and Merged Room configuration are config subentries (IMPLEMENTED); the Store layout is the DEC-03 recommendation. |
| FR-03 | Places commissioning | C E F G H | Room Configuration, Merged Place overlays (DL-159), commissioned relationships (DL-171), vocabulary groups (DL-163), interaction function assignments, Primary Authority per Environmental Purpose, Delivery Surface declarations keyed by entity_id. | htbw.household | CAP-003 CAP-004 CAP-005 CAP-006 CAP-007 CAP-008 CAP-012 | 331 (331) | **IMPLEMENTED** — Slice 2 PARTIAL OWNER RUNTIME PASS; overall acceptance pending; environmental authority DEC-13 approved (DL-217), implemented by WP-12 in Core 0.6.0 and Owner accepted (DL-219). |
| FR-04 | People and Person extensions | D | Person extension configuration. | Person partition of htbw.household (private=True); authority records in htbw.trust | CAP-021 CAP-022 CAP-023 CAP-024 | 209 (209) | **APPROVED BUT NOT BUILT** — Placement in governed storage is DEC-08 (recommended with DEC-03). |
| FR-05 | Truth: observations, Facts and evidence foundation | M R H | Fact meaning and the common evidence envelope used by Room, Person and Asset evaluations. | Store htbw.truth (Current Projections and Change Records, DL-92) | CAP-050 CAP-051 CAP-052 CAP-114 | 206 (206) | **APPROVED BUT NOT BUILT** — Room Environment projection exists in FR-03; the Truth responsibility itself is not built. |
| FR-06 | Stewardship evaluations | H Q R | Evaluation results and Stewardship records. | Store htbw.stewardship | CAP-061 CAP-063 CAP-064 | 102 (102) | **APPROVED BUT NOT BUILT** — At Risk semantics depend on OD-98 (#220). |
| FR-07 | Identity and Voice Evidence | I | Core: Voiceprint-to-Person association references, contextual evidence, fusion, ambiguity handling. App: Voiceprints and their lifecycle. | Store htbw.identity (Identity Assertions, short retention); Voiceprints in the App's branch of Connected Storage | CAP-030 CAP-031 CAP-032 CAP-033 CAP-034 | 401 (392) | **IMPLEMENTED** — App runtime and Core connection IMPLEMENTED (experimental); enrollment, fusion and runtime matching not built. |
| FR-08 | Operational Trust: authorization, consent, policy and disclosure | J | Authorization decisions and the trust records they rely on. | Store htbw.trust (private=True) | CAP-040 CAP-041 CAP-042 CAP-025 CAP-125 CAP-130 | 362 (362) | **IMPLEMENTED** — Command authorization IMPLEMENTED (authorization.py); policy, consent records and grants not built. |
| FR-09 | Communication and delivery | K | Communications and Delivery Attempts (DL-28, DL-142). | Store htbw.communication (Communications and Delivery Attempts; committed before any deferred delivery, DL-142) | CAP-081 CAP-082 | 95 (95) | **APPROVED BUT NOT BUILT** — Nothing built; acknowledgement per surface unverified (GAP-17). |
| FR-10 | Concierge, Continuity and General Reasoning | G L | Orchestration decisions; no data authority of its own beyond session state. | Transient session state; Continuity records in Store htbw.truth or htbw.household (Person partition) per owner | CAP-070 CAP-080 CAP-083 CAP-150 CAP-151 CAP-152 | 250 (235) | **APPROVED BUT NOT BUILT** — CAP-083, CAP-151, CAP-152 have no release (DEC-22); CAP-150 unverified. |
| FR-11 | Decision Trace and Explainability | N | Explainability Records (DAT-06). | Recommended: Mode A keeps no Explainability repository; Mode B: the optional App's repository on its local storage and a bounded outbox in the configuration directory; native Home Assistant backup (DEC-09) | CAP-090 CAP-091 CAP-092 CAP-093 | 173 (173) | **APPROVED BUT NOT BUILT** — DL-137 SQLite is accepted; DL-137's Connected Storage location conflicts with the Owner direction (X-7); Core reconstruction is approved canon, not built; the optional App and outbox model is PROPOSED (DL-185). |
| FR-12 | Native projection: automation-facing entities, events, actions and devices | O | Core-owned devices (household service device, Asset Devices, Place service devices only where a Place exposes entities) and their entities, event entities and actions. | Native entity and device registries | CAP-122 | 46 (46) | **PROPOSED** — PLATFORMS = [] today; catalog principles DEC-12. |
| FR-13 | Asset domain and Asset Intelligence absorption | P Q | Asset Records (DAT-15) and Asset Devices. | Store htbw.stewardship (records); Connected Storage (documents) | CAP-060 CAP-062 CAP-065 | 47 (47) | **APPROVED BUT NOT BUILT** — Adoption plan acceptance DEC-17; retirement criteria DEC-18; no Asset record is migrated by this assignment. |
| FR-14 | Configuration Recovery | S | Recovery records (DAT-11). | Existing recovery Store | CAP-009 CAP-010 | 21 (21) | **OWNER ACCEPTED** — P-09 Merged Place recovery OWNER ACCEPTED (checkpoints A-E); individual Places DEC-05. |
| FR-15 | External Storage | T | The governed namespace layout, not the storage itself (HA is the provider, DL-44). | Connected Storage namespace | CAP-100 | 18 (18) | **IMPLEMENTED** — #211 closed. |
| FR-16 | Diagnostics, Repairs and readiness | U | Nothing authoritative (ADX-09). | Native issue registry | CAP-113 CAP-120 CAP-121 | 18 (18) | **IMPLEMENTED** — Gold diagnostics and repair-issues need re-assessment as the product grows. |
| FR-17 | Installation, upgrade, backup and removal | V | Lifecycle sequencing. | n/a | CAP-131 CAP-180 | 32 (31) | **IMPLEMENTED** — Installation and entry lifecycle IMPLEMENTED; complete removal contract PROPOSED (DEC-04); distribution split unverified (CAP-180). |
| FR-18 | Household application surface | B C D | Presentation only. | none | CAP-110 CAP-170 CAP-115 | 15 (15) | **OWNER ACCEPTED** — Slice 1 shell OWNER ACCEPTED; narrow-screen defect DEC-15. Unsaved Changes Protection (CAP-115, DL-223) approved, not implemented (WP-19A). |
| FR-19 | Release 2.0 boundary: Extended Intelligence and Advanced Analytics | W | Core side of IF-11 only. | none in Core (appliance-local) | CAP-162 CAP-160 CAP-163 CAP-165 CAP-161 | 53 (45) | **PROPOSED** — IF-11 requirements DEC-10; Advanced Analytics has no definition (GAP-29, DEC-23). |
| FR-20 | Release 3.0 extension boundaries | X | Compatibility rules only. | n/a | CAP-153 | 4 (0) | **PROPOSED** — No framework is built for hypothetical expansion. |
| FR-21 | Quality, performance and release evidence | V | Evidence, not behaviour. | n/a | CAP-140 CAP-190 | 123 (123) | **IMPLEMENTED** — Gates run in CI; Gold not claimed; performance targets DEC-02. |
<!-- /generated:responsibilities -->

**Not one component per requirement.** 2,004 requirements map onto 21 responsibilities. One requirement
may involve several (the register lists secondary responsibilities per feature).

---

## 3. Native Home Assistant mechanism assessment (Deliverable D)

The official documentation now redirects from developers.home-assistant.io to
contributors.home-assistant.io; both are cited. Findings read on 2026-12-16 that change the design:

<!-- generated:native -->
| ID | Mechanism | Finding | Source |
|---|---|---|---|
| NF-1 | Store helper | Atomic writes are off by default (`atomic_writes: bool = False`); every BehavesWell Store must pass `atomic_writes=True`, as RecoveryStore already does. | https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/helpers/storage.py |
| NF-10 | Recorder attribute exclusion | `_unrecorded_attributes` (class attribute) keeps attributes such as record references out of Recorder history. | https://contributors.home-assistant.io/core/entities/state-attributes/ |
| NF-11 | Assist satellite | ANNOUNCE and START_CONVERSATION feature flags expose announce, start_conversation and ask_question; a surface's native capability is therefore discoverable from supported_features and must not be re-declared by BehavesWell. | https://contributors.home-assistant.io/core/entities/assist-satellite/ |
| NF-12 | SQLite on network filesystems | Locking 'has been known to operate incorrectly for some network filesystems'; WAL is unsuitable across a network (GAP-03). | https://www.sqlite.org/useovernet.html |
| NF-13 | Atomic file write | write_utf8_file_atomic writes through AtomicWriter ("Writes all or nothing", "uses fsync under the hood"); the non-atomic write_utf8_file writes a temporary file and calls os.replace with no fsync. Both wrap OSError in WriteError. private=True skips the chmod to 0o644. | https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/util/file.py |
| NF-14 | Backup contents | EXCLUDE_FROM_BACKUP lists caches, logs, **/*.db-shm, tts and backup archives, and does not list .storage, so Store files travel in every backup. EXCLUDE_DATABASE_FROM_BACKUP names only home-assistant_v2.db and its -wal; const.py does not state when that list applies. | https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/components/backup/const.py |
| NF-15 | Recorder purge | recorder.purge_entities removes recorded data for entity_id, domains or entity_globs (at least one required); keep_days defaults to 0, which removes all matching data at once. | https://www.home-assistant.io/actions/recorder.purge_entities/ |
| NF-16 | Setup failures | ConfigEntryNotReady: SETUP_RETRY with a growing delay up to 10 minutes. ConfigEntryError: SETUP_ERROR, no retry. ConfigEntryAuthFailed: SETUP_ERROR and a reauthentication flow. Raised from a platform they only skip that platform. | https://contributors.home-assistant.io/core/integrations/setup-failures/ |
| NF-17 | Persistent notification | The persistent_notification component exports async_create and async_dismiss; the signature is defined in its helpers module and was not read. | https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/components/persistent_notification/__init__.py |
| NF-18 | Store load results | async_load returns None for a missing file and for a corrupt file (the corrupt file is first moved to .corrupt.<time>); other HomeAssistantError values are re-raised; a newer stored version raises UnsupportedStorageVersionError. Whether an OSError reaches the caller wrapped or unwrapped is not stated in storage.py. | https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/helpers/storage.py |
<!-- /generated:native -->

**Native-First applied to each consequential choice** (DL-175 steps; the deviation gate is stated once,
in §6.2 of [the quality standard](../governance/home-assistant-distribution-and-quality-standard.md)):

| Choice | Governing requirement | Native mechanism and coverage | Remaining gap | Smallest extension | Deviation? |
|---|---|---|---|---|---|
| Subject authority | DL-31, CAP-001, CAP-020 | Registries cover subjects fully | none | none | No |
| Core configuration | CAP-112, CAP-003, CAP-021 | Config entry: settings and credentials; subentries: per-item rows (NF-4); Store: integration data (NF-1 to NF-3) | One gear and no Room rows cannot be met by subentries; Store lacks corruption distinction | Store per owning responsibility plus initialization markers (DEC-03) | Not from Home Assistant standards (Store is the documented helper); amends governed placements (DL-151, DL-162) and the DL-179 snapshot source |
| Explainability | DL-15, DL-129, DL-137 | No native store holds governed explanation records (DL-129 verified); Logbook is not authoritative | Durable repository; live SQLite on a network filesystem is unsafe (NF-12) | Core reconstruction (native sources only); the optional Explainability App with Core's durable outbox, protected by native Home Assistant backup (DEC-09, section 25) | Material deviations, scoped to the optional App, named in the DEC-09 approval (DL-175) |
| Automation outputs | DL-46, DL-61, CAP-122 | Entities, event entities, actions, service devices (NF-7, NF-8) cover every proposed output | none | Catalog rule (DEC-12) | No |
| Delivery surfaces | DL-53, CAP-082 | notify, tts, media_player, assist_satellite features (NF-6, NF-11) cover capability; nothing covers perceptibility, location privacy or acknowledgement for notify | perceptibility, privacy, acknowledgement | Declarations keyed by entity_id (DEC-12) | No |
| Identity | DL-36, DL-154 | Assist pipeline and Supervisor Apps; Home Assistant has no voice identity | Person resolution | Identity fusion in Core, Voiceprints in the App (accepted) | No (accepted ADR) |
| Recovery | DL-179, CAP-009 | Repairs fix flows; no pre-delete hook | Snapshot and restore | Recovery Foundation (OWNER ACCEPTED) | No |
| External Storage | DL-44, DL-151 | Network storage mounts; `is_allowed_path` | Governed namespace | Namespace and lifecycle states (IMPLEMENTED) | No |

---

## 4. Core configuration persistence (Deliverable E; DEC-03 evaluated against the whole Foundation)

**Recommendation: DEC-03 option D2** (revised from option D in the decision package: the Person
configuration moves into a private partition of `htbw.household`, and every access-granting record into
`htbw.trust`).

| Holder | Contents | Why here | Native mechanism |
|---|---|---|---|
| Household config entry (single instance) | Installation settings (options: the External Storage Path); provider-connection settings and secrets (data: Voice Evidence discovery secret, External Storage connection, later IF-11 pairing); **initialization markers** for each Store | Installation-level, small, changed through native options and a household **reconfigure** step | Config entry, options flow, `async_step_reconfigure` (NF-5) |
| `htbw.household` | Household settings (Voice Identity household enablement, the enrollment-recording retention policy; DL-203); Home identity; Places (Room Configuration keyed by `area_id`); Merged Places; household vocabulary; Devices & Capabilities commissioning; Room Interaction functions and defaults; Room Environment commissioning and environmental authority; Delivery Surface declarations keyed by `entity_id`; **Person partition**: Person Setup, preferences, messaging preferences, Person Environmental Requirements | One household commissioning document whose invariants (Merged membership, vocabulary uniqueness, capability inheritance DL-159, Person-to-Place references) must save atomically | Store, `atomic_writes=True`, `private=True` |
| `htbw.trust` | Consent records (DL-56), Delegated Access Grants, General Questions authorization, external-resource associations, Voiceprint-to-Person associations, policy, Preservation Holds, delivery escalation policy (DL-97) | Recovery must never restore them; they carry Change Record history | Store, `atomic_writes=True`, `private=True` |
| Recovery Store (existing) | P-09 recovery records and bounded events | OWNER ACCEPTED; unchanged | Store, `atomic_writes=True` |

**Integrity protocol** (new, from NF-1 and NF-2):

1. Every Store is created with `atomic_writes=True`, a schema version, `minor_version` and a migrate
   function.
2. When Core first creates a Store, it records the store key and schema version in the config entry's
   data (the marker).
3. On setup, an initialized Store that loads as `None` is treated as **corrupt or missing, never new**
   (refined per Store as C1 to C10 in the decision package).
   Setup raises `ConfigEntryError` with a translated reason, and a Repairs issue points to backup restore.
   Home Assistant has already renamed the corrupt file and raised its own CRITICAL repair.
4. Every governed write is read back before the change is acknowledged, as RecoveryStore already does.
5. A Store version above the readable version fails closed (UnsupportedStorageVersionError); downgrade
   is never silent.

**Compatibility with the whole Foundation** (directive section 12):

| Capability | How option D serves it |
|---|---|
| Places | `htbw.household`; panel is the only editor; no Room rows |
| People | Person partition of `htbw.household`; authority in `htbw.trust`; no visible subentries (DEC-08) |
| Messaging | Surface declarations in `htbw.household`; escalation policy in `htbw.trust`; Communications are records in `htbw.communication`, not configuration |
| Identity | Voiceprint associations in `htbw.trust`; Voiceprints stay in the App |
| Environmental authority | `htbw.household`: the Primary Authority record in the Place record (DEC-13 approved, DL-217) |
| Evidence | Not configuration: owner Stores per DL-92 |
| Recovery | Evidence for every `htbw.household` record; never `htbw.trust` (DEC-05) |
| Asset absorption | Asset Records are governed records (`htbw.stewardship`); adoption never writes configuration Stores |
| Integration removal | Configuration Stores removed with the entry (DEC-04) |
| External Storage | Connection in the entry; nothing configuration-related lives on the share |
| Release 2.0 interfaces | IF-11 pairing in the entry; source-scope associations in `htbw.trust` |

**Why this is the smallest supported architecture.**
- **Fewer files would merge lifecycles that must differ.** Trust records must never be restored by
  recovery. (A separate People file was rejected in the decision package: it shares configuration's
  lifecycle and only added cross-store references.)
- **More files would split invariants that must save together.** Per-Place files would need multi-file
  transactions, and the Store helper has none.
- **Configuration in options would be heavy.** Every commissioning edit would rewrite the shared
  `core.config_entries` file and reload Core through the update listener.
- **A configuration database would be a deviation with no requirement behind it.**

The alternatives and their assessment are in the DEC-03 package (section 19).

**What does not change:** native objects, the P-09 Recovery Foundation, the panel and the Owner-accepted
Places behaviour. No Room record is deleted by this document; the move is executed only after approval,
through the clean baseline in [ha-dev-clean-baseline.md](ha-dev-clean-baseline.md).

---

## 5. Data lifecycle separation (directive section 13)

Ten categories with incompatible lifecycles stay separate. The physical placement of each data category
is in [data-categories.json](registers/data-categories.json); this table adds the recommended
placement.

<!-- generated:lifecycle -->
| ID | Category | Data | Authority | Persistence | Durability | Retention | Authorization | Backup | Recovery | Failure | Removal | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LC-01 | Configuration | DAT-02 | Owning responsibility (FR-03, FR-04) | Config entry (installation, provider connections) and Store htbw.household, including the private Person partition | Atomic write, read-back verified, initialization marker | Until changed or removed | Admin writes; Person self-service for own extensions | Home Assistant Backup of the configuration directory | Configuration Recovery snapshots (FR-14) | Fail closed; never load as empty | Removed with the entry | PROPOSED |
| LC-02 | Operational state | DAT-03 | Owning responsibility | Store per owning responsibility (DL-92); transient session state not persisted | Debounced atomic writes | Current Projection: current only; Change Records per declared retention | By owner | HA Backup | Recomputed from native state where possible | Unknown until recomputed | Deleted at Core removal (DEC-04, Owner direction) | APPROVED BUT NOT BUILT |
| LC-03 | Observations | DAT-05 | Home Assistant | State machine and Recorder | Native | Recorder purge settings | Native | HA Backup | Native | Native | Not removed by Core | IMPLEMENTED |
| LC-04 | Evidence | DAT-04 DAT-12 | Truth, Identity, Stewardship; Voice Evidence App for Voiceprints | Store htbw.identity / htbw.stewardship; Voiceprints in the App branch of Connected Storage | Atomic writes; App-owned for Voiceprints | Purpose-bound, declared per evidence family | Consent-gated (DL-56, DL-32) | HA Backup; Connected Storage backed up deliberately | Not restored by configuration recovery | Evidence family unavailable; never guessed | Core evidence retained under declared retention; App data preserved | APPROVED BUT NOT BUILT |
| LC-05 | Decision Trace | DAT-06 | Explainability (FR-11) | Recommended: Mode A keeps no Explainability repository (reconstruction); Mode B: the optional App's repository (SQLite) fed by Core's durable outbox (DEC-09, DL-185) | DURABLY COMMITTED at the outbox commit (Mode B) or the owner's governed record commit for sensitive actions (Mode A, RD-5); transactional in the App | Household-configured (DL-137); Preservation Hold aware (DL-132) | Governed retrieval (DL-130) | Native Home Assistant backup: Core's bounded outbox inside it; the App's repository through a consistent backup_pre snapshot, live files excluded | Restore the Home Assistant backup; the App validates and promotes the snapshot; Core redelivers from its outbox; gap record for the rest | Ordinary control never waits (DL-129); sensitive actions stop safely only when evidence cannot be durably committed (DL-184, DL-185); an absent App stops nothing ordinary; gaps recorded | Follows its own retention and household erasure; never restores authorization | PROPOSED |
| LC-06 | Messages (Communications) | DAT-07 | Concierge (FR-09) | Store htbw.communication | Committed before any deferred delivery (DL-142) | DL-138 | Audience composition (DL-34) | HA Backup | Outstanding deliveries resume | Not accepted without durable commit | Retained under declared retention | APPROVED BUT NOT BUILT |
| LC-07 | Delivery outcomes | DAT-08 | Concierge (FR-09) | Store htbw.communication with the Communication | Per attempt | With the Communication | As the Communication | HA Backup | As LC-06 | Unknown outcome recorded as unknown | As LC-06 | APPROVED BUT NOT BUILT |
| LC-08 | History | DAT-05 DAT-10 DAT-03 | Home Assistant for native history; owners for governed Change Records | Recorder and Logbook; Change Records in owner Stores; optional External History Retention (DL-42) | Native; Store | Native purge; declared retention | Native; governed retrieval | HA Backup | Native | Native | Native history of past Core entity states remains until purged | APPROVED BUT NOT BUILT |
| LC-09 | Recovery evidence | DAT-11 | Configuration Recovery (FR-14) | Recovery Store | Atomic, read-back verified | Bounded events | Admin | HA Backup | n/a | Repairs | Removed with the entry (DL-179) | OWNER ACCEPTED |
| LC-10 | External knowledge | DAT-13 | Extended Intelligence appliance | Appliance-local | Appliance | Appliance lifecycle; revocation purges derived knowledge | Core authorizes the request; appliance authorizes source access | Appliance | Appliance | Typed unavailable or timeout | Preserved on Core removal | PROPOSED |
<!-- /generated:lifecycle -->

---

## 6. Evidence and Explainability (Deliverable F; directive sections 14 and 15)

**One Explainability Foundation (ACCEPTED, restated).** There is one repository and one record shape for
every explainable capability: Voice Identity, Communication, Room and Person evidence, Asset evaluation,
Home Intelligence, automations and Extended Intelligence.
- **Correlation:** by Governed Reference (DL-104). There is no separate correlation token, and Home
  Assistant Context is supporting evidence only.
- **Evidence provenance and observation time:** Truth Facts carry confidence, provenance, freshness and
  coverage, and are referenced, never copied.
- **Decision content:** identity resolution as an Identity Assertion reference; the authorization outcome
  and policy references; the decision context; the selected action; Delivery Attempts and outcomes.
- **Uncertainty:** explicit `unknown`, `unavailable` and `ambiguous`.
- **Retrieval and retention:** retrieval is authorized and presented through Assist (DL-130, DL-140).
  Retention is household-configured and Preservation-Hold aware (DL-137, DL-132).

No feature creates its own explanation store. The record elements are in
[master-architecture.md](master-architecture.md) section 7.

**Storage responsibility split (DEC-09 recommendation, revised 2026-12-19 to the Owner directions
DL-184 and DL-185; the full design is section 25):**

| Responsibility | Recommended | Basis |
|---|---|---|
| Logical database authority | One Explainability repository (DL-137), governed by Core, present only where the household enables the optional App | DL-137, DL-185; LA-7 |
| Core Explainability (Mode A) | Always present: reconstruction on demand from Home Assistant evidence and Core's governed records, every statement labelled by provenance | DL-129 clause 10, DL-73, DL-185 |
| Repository (Mode B) | The optional BehavesWell Explainability App, a Home Assistant App, SQLite on the App's local storage, single writer | Owner direction (Voice Evidence precedent); no live database on network storage |
| Capture | Mode B: Core's bounded durable outbox, whose commit is DURABLY COMMITTED. Mode A: sensitive actions need the owner's governed record committed first (RD-5) | X-2 direction |
| Backup | Native Home Assistant backup; the App prepares a consistent SQLite snapshot in backup_pre; no BehavesWell scheduler or archive | DL-185 |
| Offline behaviour | App unavailable: Core explains by labelled reconstruction and the outbox buffers; a sensitive action stops safely only when no durable commit is possible | DL-184 clause 9, DL-185 |
| Recovery | A lost host loses what no off-host Home Assistant backup holds, reported as a gap, never fabricated | DL-129 clause 11 |
| Retention | Set in Core under DL-137's household-configured policy, enforced by the App; Preservation Holds respected | DL-137, DL-132, DL-185 |

The engine stays DL-137's SQLite; PostgreSQL is the measured fallback (section 25.13). Nothing is
implemented.

---

## 7. Environmental and operational evidence (directive section 18)

One shared evidence foundation feeds three evaluations that keep their own rules:
**Observation** (native state) → **Truth Fact** (confidence, provenance, freshness, coverage, explicit
`unknown`; truth contract) → **Stewardship evaluation** against a declaration → **Explainability Record**
→ optional **projection**.

| Subject | Declaration | Evaluation (governed term) | Output | Open decision |
|---|---|---|---|---|
| Room | Room Environment commissioning; Primary Authority per Environmental Purpose | Room Environmental Status, Environmental Coverage, Configuration Completeness | Place sensors (DEC-12) | DEC-13 |
| Person | Person Environmental Requirements | Per-requirement Stewardship evaluation | None by default | DEC-20 |
| Asset | Per-Asset limits (vendor defaults are proposals) | At Risk | Asset Device `binary_sensor` | OD-98 (#220) |
| Occupancy and presence | Truth contract | Occupancy and presence Facts | Through Facts only | none |
| Current and Historical Truth | DL-92 record kinds | Current Projection, Change Record | Facts | none |
| Reassessment | Assessment-to-Platform (CAP-114) | Reassessment cadence | Artifact | none |

The governed terms stand; no "health" score is introduced (DL-61; DEC-21).

---

## 8. Identity and authorization (Deliverable H; directive sections 16 and 23)

| Voice Evidence App | BehavesWell Core |
|---|---|
| Enrollment recording intake; Voiceprint lifecycle; comparison; ordinal match results | Native Person relationships; Voiceprint-to-Person associations (`htbw.trust`); contextual evidence; fusion into purpose-scoped Identity Assertions with four bands, `unknown` and `ambiguous`; authorization; Decision Trace |
| Never resolves a Person | Never holds a Voiceprint |

**Authorization boundaries:**
- **Native administrator authority** is necessary for admin writes but never sufficient for governed
  authority (DL-109).
- **Person identity** comes from Identity Assertions. **Users** relate to People through `person.user_id`.
- **Delegated access** uses grants in `htbw.trust`; proxy fails closed until they exist (DL-57).
- **Provider authorization** is per Person and per source (CAP-022).
- **Messaging permission** is not implied by permission to act (DL-29).
- **Evidence disclosure** follows audience composition (DL-34).
- **Voice Identity uncertainty** never grants anything: an unresolved identity only reduces what is
  permitted.
- **External Storage access** goes only through Core.
- **Extended Intelligence access** requires Core to authorize the Person and the purpose before any
  request; the appliance authorizes its own sources.
- **Automation execution authority** belongs to the automation's own context, and Core actions pass
  Operational Trust.
- **Identity evidence never authorizes** (DL-36). Configuration recovery never restores permissions,
  consent or revoked access, which is why trust records have their own Store.
- **Authentication is not Person identity** (DL-166, DL-187): the User is authenticated, Identity
  resolves the Person, Operational Trust authorizes. Enrollment requires the User, the associated
  Person and the enrollee to match by `person_id`, enforced in the backend (proposed sequence E-1 to
  E-9). A device association confers nothing; each evidence purpose is its own DL-56 record in
  `htbw.trust` (proposed People boundary rows, GAP-40). Detail:
  [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md).

---

## 9. Communication and delivery (Deliverable G; directive section 17)

One lifecycle, unchanged from the accepted decisions (DL-28, DL-29, DL-53 to DL-55, DL-71, DL-97, DL-138,
DL-141, DL-142):
**intent** → **originator and requester** (Identity) → **audience** (private Person or shared Room) →
**classification** → **authorization** (Operational Trust; disclosure by audience composition) →
**delivery policy** (escalation ladder in `htbw.trust`) → **surface eligibility** → **surface selection**
→ **Delivery Attempt** (committed to `htbw.communication` before any deferred step) →
**acknowledgement** where the surface supports it → **retry and escalation** → **outcome** →
**Explainability Record** → **retention**.

**Surface capability without a surface registry.** Each surface stays a native entity of its own
integration:
- assist_satellite announce, conversation and questions;
- media_player and tts for Sonos and speakers;
- notify for phones;
- dashboards on wall kiosks;
- physical remotes as input surfaces.

Native capability is read from `supported_features` (NF-11). BehavesWell declares only what Home
Assistant cannot know: Potential Perceptibility and location privacy, keyed by `entity_id` in
`htbw.household`.

**Acknowledgement.** A notify entity cannot confirm delivery (NF-6). Acknowledgement is therefore
recorded as supported only where the surface provides it, such as answers through assist_satellite and
Companion App notification actions. Each surface must be verified on HA-DEV before WP-61 (GAP-17).
**Private messaging versus shared announcements** is the audience specification and is preserved.

---

## 10. Automation interfaces (Deliverable I; directive section 19)

**Catalog rule (DEC-12):** expose an output only when a governed record owns its meaning, an automation
has a real use, and nothing private about a Person is revealed.

| Output | Native shape | Meaning and authority | Update | unknown / unavailable | Automation safety | Explainability | Quality Scale obligations |
|---|---|---|---|---|---|---|---|
| Asset At Risk | `binary_sensor` (device class problem) on the Asset Device | Stewardship (DL-61, DL-158; OD-98) | On evaluation change | `unknown` when a required Fact is unknown; `unavailable` when the owner is not loaded | Read-only | Record reference in an unrecorded attribute (NF-10) | devices, entity-*, icon-translations, stale-devices |
| Room Environmental Status | `sensor` (enum) on a Place service device | Truth and Stewardship | On Fact change | As above | Read-only | As above | devices, dynamic-devices, entity-* |
| Configuration Completeness | `sensor`, diagnostic category, on a Place service device | Foundation | On commissioning change | Never unknown | Read-only | n/a | entity-category |
| Communication outcome | event entity on the household service device; event types such as delivered, failed, acknowledged | Concierge | Per attempt | n/a (stateless) | No private content in event data | Record reference | entity-event-setup, entity-translations |
| Governed commands | Actions registered in `async_setup`, SupportsResponse where data returns | Operational Trust per call | Per call | Errors raise ServiceValidationError or HomeAssistantError | Authorized per call | Trace per call | action-setup, action-exceptions, docs-actions |
| Recovery and storage conditions | Repairs issues | Owning responsibility | Per lifecycle | n/a | Admin | Issue text | repair-issues |
| Person-scoped outputs | none by default | — | — | — | GAP-20 | — | DEC-20 |

**Not exposed:** identity evidence, Identity Assertions, consent, raw Facts about a Person, and every
internal fact without an automation use.

---

## 11. Asset Intelligence absorption boundary (Deliverable J; directive section 20)

The target architecture supports:
- **Asset identity and representation:** stable Asset identity (DL-158), an HTBW-owned Asset Device with
  a managed Asset label (Model B, DL-150), and Asset Records and metadata in `htbw.stewardship`.
- **Presentation and documents:** icons through translations and icons.json, and documents in Connected
  Storage (DL-151).
- **Evaluation and care:** environmental relationships to Places and Facts, At Risk evaluation, and
  custody and care evidence through Stewardship.
- **Interfaces:** automation outputs (section 10) and Explainability.

**Coexistence and authority transfer** follow [asset-intelligence-migration.md](asset-intelligence-migration.md)
(DEC-17):
- **Asset Intelligence stays authoritative** for each Asset until that Asset is adopted.
- **Adoption is one-time, authoritative and terminating** (ADX-12). It is verified per Asset with
  rollback, and after it Core is authoritative.
- **No dual writes.** Asset Intelligence's own devices are never forked.
- **Retirement** waits for DEC-18.

Experimental HA-DEV Room data needs no migration (DEC-16). That direction never applies to Asset records.
**No Asset record is migrated and Asset Intelligence is not retired by this assignment.**

---

## 12. Release 2.0 boundary (Deliverable K; directive section 21)

**Release 1.0 builds:**
- the Core side of IF-11 (DEC-10): versioned contract, Person and purpose authorization before any
  request, minimal data, provenance, DL-104 correlation, typed failures (`unavailable`, `refused`,
  `insufficient_knowledge`, `timeout`) and revocation;
- source-scope associations in `htbw.trust`;
- correlation in Explainability Records;
- a client using the injected aiohttp session (inject-websession).

**Release 2.0 adds:**
- the private appliance with its own inference environment;
- an independent knowledge store (DAT-13), never Core storage and never read by Core;
- governed ingestion (CAP-151);
- independent lifecycle and audit.

Core and the appliance have no unrestricted access to each other. **Advanced Analytics** is a known
Release 2.0 requirement without a definition (GAP-29), so no Foundation interface can be derived for it
yet. The architecture does not invent one: DEC-23 asks for the definition, and FR-11 and FR-05 are the
likely consumers.

---

## 13. Release 3.0 extensibility (Deliverable L; directive section 22)

The extension boundaries are:
- **Versioned interfaces:** IF-07, IF-10 and IF-11.
- **Explicit ownership:** one Store per owning responsibility, each with its own schema version.
- **Provider roles with capability declarations:** Reasoning Provider and Household Knowledge Provider.
- **Stable identities:** DL-104.
- **Compatibility:** config entry VERSION/MINOR_VERSION and Store migrations.

A new responsibility adds its own Store and interface without migrating others. The only Release 3.0
commitment is Additional Editions (CAP-153), which these boundaries already serve. **Nothing is built
for hypothetical expansion.**

---

## 14. Recovery and removal (Deliverable M; directive section 25)

| Artifact | On Core removal (DEC-04 recommendation) |
|---|---|
| Household config entry, `htbw.household` | Removed (`async_remove_entry`, `Store.async_remove`) |
| Recovery Store | Removed (M-6 Option A, DL-179) |
| Core-owned devices, entities, managed labels, Repairs issues; panel | Removed with the entry; panel unregistered |
| `htbw.trust` and governed record Stores (Truth, Identity, Stewardship, Communication) | Removed (Owner direction, DL-184; RM-4, RM-5) |
| Core outbox (Mode B) | Drained to the App when reachable, then removed; undelivered records reported (RM-5) |
| Optional Explainability App repository | Kept under the retention Core last mirrored and household-directed erasure; never restores authorization; removed only if the household uninstalls the App (RM-5, RM-6) |
| Native Areas, Floors, resident Labels, People, Users, other integrations' devices and entities | Preserved |
| Voice Evidence App data, Extended Intelligence data, Asset Intelligence data | Preserved (separately owned) |
| Home Assistant backups, Recorder history of past Core entity states | Remain until their own retention; **no claim of historical erasure** |

**Reinstall.** No configuration is resurrected. The config flow tells the Owner that retained history
exists and offers an explicit choice: adopt it as history, or erase it through DL-136. **Recovery**
covers every `htbw.household` record and never `htbw.trust` (DEC-05).

**Native restore (GAP-39, DL-187).** A native Home Assistant restore is not configuration recovery: it
returns `htbw.trust` to the backup's state. Home Assistant gives integrations backup hooks but no restore
hook (verified, DL-188). The proposed authorization-restore integrity contract
([authorization-restore-integrity.md](authorization-restore-integrity.md)) has three parts:

- a restore marker written through the backup hooks;
- a revocation reference on the household's Connected Storage, which Home Assistant backups exclude;
- a reconciliation gate.

Known later revocations are re-applied through the ordinary lifecycle. Unknown cases are restored as they
were, with a review notice. Contradictory or unavailable evidence fails closed for the authorizations
concerned. Removal: RM-9.

Under the Owner's restore model (DL-189), Home Assistant restores Core configuration and authorization.
Connected Storage, including the Voice Identity branch, lies outside the restore. A restore therefore
never recreates a Voiceprint, and Core uses Voice Evidence only with a valid authorization and an
existing eligible Voiceprint.

**DEC-05 is Owner-approved (DL-190).** The contract is now normative in the Operational Trust contract,
section *Authorization restore integrity* (BW-REQ-2005 to BW-REQ-2042). Built 2026-12-29 with
automated tests only; obligation G-3 remains open, and approval is not implementation acceptance.

---

## 15. Failure and degradation (directive section 24)

Classes: CONTINUE, DEGRADE, STOP SAFELY, RECOVER, EXPLAIN, NOT AFFECTED. No fallback authority is
invented.

<!-- generated:failure -->
| Responsibility | S01 Home Assistant restarts | S02 Core reloads | S03 External Storage is unavailable | S04 Configuration storage fails (write error or corrupt file) | S05 Voice Evidence is unavailable | S06 Identity is unresolved (unknown or ambiguous) | S07 Delivery surfaces fail | S08 Explainability writes fail | S09 Extended Intelligence is unavailable | S10 Recovery fails | S11 Core is removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FR-01 Native subject reference and provisioning | CONTINUE | CONTINUE | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-02 Core configuration persistence and the household entry | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | EXPLAIN | CONTINUE |
| FR-03 Places commissioning | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | EXPLAIN | CONTINUE |
| FR-04 People and Person extensions | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | DEGRADE | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-05 Truth: observations, Facts and evidence foundation | DEGRADE | DEGRADE | CONTINUE | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-06 Stewardship evaluations | DEGRADE | DEGRADE | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-07 Identity and Voice Evidence | DEGRADE | DEGRADE | DEGRADE | STOP SAFELY | DEGRADE | EXPLAIN | NOT AFFECTED | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-08 Operational Trust: authorization, consent, policy and disclosure | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | STOP SAFELY | CONTINUE |
| FR-09 Communication and delivery | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | DEGRADE | DEGRADE | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-10 Concierge, Continuity and General Reasoning | DEGRADE | DEGRADE | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | DEGRADE | NOT AFFECTED | NOT AFFECTED | DEGRADE | NOT AFFECTED | CONTINUE |
| FR-11 Decision Trace and Explainability | RECOVER | RECOVER | CONTINUE | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-12 Native projection: automation-facing entities, events, actions and devices | DEGRADE | DEGRADE | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-13 Asset domain and Asset Intelligence absorption | DEGRADE | DEGRADE | DEGRADE | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-14 Configuration Recovery | RECOVER | RECOVER | NOT AFFECTED | EXPLAIN | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | STOP SAFELY | CONTINUE |
| FR-15 External Storage | RECOVER | RECOVER | DEGRADE | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-16 Diagnostics, Repairs and readiness | RECOVER | RECOVER | NOT AFFECTED | EXPLAIN | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-17 Installation, upgrade, backup and removal | RECOVER | RECOVER | NOT AFFECTED | STOP SAFELY | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-18 Household application surface | RECOVER | RECOVER | NOT AFFECTED | EXPLAIN | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | CONTINUE |
| FR-19 Release 2.0 boundary: Extended Intelligence and Advanced Analytics | CONTINUE | CONTINUE | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | DEGRADE | NOT AFFECTED | CONTINUE |
| FR-20 Release 3.0 extension boundaries | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED |
| FR-21 Quality, performance and release evidence | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED | NOT AFFECTED |

- **FR-01** S01: CONTINUE: registries reload natively; S04: NOT AFFECTED: native data is not in Core storage; S11: CONTINUE: native objects are preserved (DL-31)
- **FR-02** S01: RECOVER: stores reload; markers checked; S02: RECOVER: same as restart; S04: STOP SAFELY: an initialized store that loads as None or fails migration raises ConfigEntryError with a translated reason; nothing loads as empty; Repairs points to backup restore; S10: EXPLAIN: Repairs keeps the failure visible; S11: CONTINUE: async_remove_entry removes the configuration stores (DEC-04)
- **FR-03** S04: STOP SAFELY: no partial household configuration is loaded; S11: CONTINUE: Places configuration removed; Areas preserved
- **FR-04** S04: STOP SAFELY: People features unavailable; Places unaffected; S06: DEGRADE: personal preferences not applied when the Person is unresolved; S11: CONTINUE: Person extensions removed; native People preserved
- **FR-05** S01: DEGRADE: Facts are unknown until recomputed from current native state; never last-known as current; S02: DEGRADE: same; S03: CONTINUE: baseline never needs External Storage (DL-92); S04: STOP SAFELY: Truth unavailable; projections unavailable; S11: CONTINUE: governed history retained under declared retention (DEC-04)
- **FR-06** S01: DEGRADE: evaluations unknown until Facts are current; S04: STOP SAFELY: no evaluation from missing declarations; S08: CONTINUE: evaluation proceeds; record marked not captured; S11: CONTINUE: records retained under declared retention
- **FR-07** S01: DEGRADE: identity unknown until evidence returns; S03: DEGRADE: enrollment blocked; comparison per App readiness; S04: STOP SAFELY: no association loaded means no voice identity; S05: DEGRADE: voice evidence family unavailable; never guess; S06: EXPLAIN: unknown or ambiguous outcome recorded; confirmation may be requested (DL-37); S11: CONTINUE: App data preserved (separately owned)
- **FR-08** S01: RECOVER: trust records reload; nothing is granted while loading; S04: STOP SAFELY: every non-admin and every Person-scoped action is refused; S06: STOP SAFELY: personal actions refused; non-personal continue; S10: STOP SAFELY: recovery never restores permissions, consent or revoked access; S11: CONTINUE: trust records retained under declared retention; never re-granted on reinstall
- **FR-09** S01: RECOVER: outstanding Communications resume from Store; S04: STOP SAFELY: no Communication is accepted without durable commit; S06: DEGRADE: private content withheld from an unresolved audience; S07: DEGRADE: next eligible surface, then escalation (DL-97); never an ineligible surface; S08: CONTINUE: delivery proceeds; record marked not captured; S11: CONTINUE: records retained under declared retention
- **FR-10** S01: DEGRADE: sessions end; restoration per Continuity records; S04: STOP SAFELY: no resolution against missing configuration; S06: DEGRADE: non-personal resolution only; S09: DEGRADE: knowledge answers report unavailable
- **FR-11** S01: RECOVER: outbox reopens; undelivered records resume delivery; S03: CONTINUE: Connected Storage holds no live Explainability data; a Home Assistant backup to it may fail and is reported by Home Assistant; S08: CONTINUE: ordinary control continues with a gap record; sensitive actions STOP SAFELY when their evidence cannot be durably committed, in either mode (DL-184, DL-185); S11: CONTINUE: Core's outbox drained then deleted; the optional App keeps history under retention (DEC-04)
- **FR-12** S01: DEGRADE: entities unavailable until their owner is loaded; S04: STOP SAFELY: entities unavailable, never stale values; S11: CONTINUE: Core-owned devices and entities removed with the entry
- **FR-13** S01: DEGRADE: Asset entities unavailable until loaded; S03: DEGRADE: documents unavailable; records unaffected; S11: CONTINUE: Core-owned Asset Devices removed; records retained under declared retention; Asset Intelligence untouched
- **FR-14** S01: RECOVER: records persist (P-09 D); S04: EXPLAIN: Repairs keeps the issue; S10: STOP SAFELY: no partial restore; original state kept; S11: CONTINUE: recovery records removed with the entry (M-6 Option A)
- **FR-15** S01: RECOVER: availability re-evaluated; S03: DEGRADE: dependents report unavailable; baseline continues (DL-92); S11: CONTINUE: namespace contents never silently deleted; household instructed (DL-43)
- **FR-16** S01: RECOVER: issues re-raised by their owners; S04: EXPLAIN: the storage failure is a Repairs issue; S11: CONTINUE: Core-owned issues removed
- **FR-17** S04: STOP SAFELY: failed migration enters MIGRATION_ERROR; no partial schema; S11: CONTINUE: removal contract, foundation-architecture.md section 14
- **FR-18** S01: RECOVER: panel re-registered without duplicates; S04: EXPLAIN: translated error, no empty household shown; S11: CONTINUE: panel unregistered
- **FR-19** S09: DEGRADE: typed unavailable or timeout; Core features continue; S11: CONTINUE: appliance data preserved
<!-- /generated:failure -->

---

## 16. Gold and Platinum architectural assessment (Deliverable P)

| Rule | Current compliance | Release 1.0 applicability | How the Foundation satisfies it | Blocking until |
|---|---|---|---|---|
| entity-unique-id, has-entity-name, entity-event-setup, entity-unavailable, parallel-updates | EXEMPT (no entities) | Applies once FR-12 ships | `unique_id` from stable IDs (household, Area, Asset); translated names; subscriptions in `async_added_to_hass`; availability from the owner's load state; `PARALLEL_UPDATES = 0` (push, no polling) | WP-41 evidence |
| devices, dynamic-devices, stale-devices | EXEMPT | Applies with Asset Devices and Place service devices | Devices created with their record, removed with it; `async_remove_config_entry_device` refuses removal of live records | WP-50, WP-41 evidence |
| entity-category, entity-device-class, entity-disabled-by-default, entity-translations, icon-translations | EXEMPT | Applies with FR-12 | Diagnostic category for completeness; `problem` and enum device classes; low-value entities disabled by default; strings.json and icons.json | WP-41 evidence |
| reconfiguration-flow | EXEMPT (DL-216) | Applies | Exempt while the entry holds no household-entered setup data (official exception 1); the household `async_step_reconfigure` (NF-5) is added when it does, at the latest with IF-11 pairing | DEC-03, DEC-07 (DL-216), WP-14 |
| diagnostics | PASS, re-assess | Applies | Diagnostics cover every Store and the Explainability state with redaction | WP-70 |
| repair-issues | PASS, re-assess | Applies | Store corruption, storage unavailability, recovery and stale references raise actionable issues | WP-70 |
| docs-removal-instructions | PASS | Applies | Must describe the section 14 table | WP-72 |
| Platinum strict-typing, async-dependency, inject-websession | PASS | North star | Maintained; IF-11 client uses the injected session | continuous |

**Gold is not claimed.** The 16 open Release 1.0 rules are listed in
[requirements-baseline.md](requirements-baseline.md) section 7. Every rule's architectural home is in
foundation.json (`quality_rule_homes`).

---

## 17. Cross-capability impact (Deliverable N; directive section 28)

No recommended Foundation choice needs later redesign for a known capability. CONDITIONAL marks an exact
unresolved decision, not a redesign.

<!-- generated:impact -->
| Decision | Places | People | Messaging | Identity | Environmental authority | Evidence | Recovery | Asset absorption | Removal | External Storage | Automation | Release 2.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DEC-03 persistence | SUPPORTS: htbw.household | SUPPORTS: Person partition of htbw.household | SUPPORTS: escalation policy in htbw.trust; records in htbw.communication | SUPPORTS: Voiceprint and source associations in htbw.trust | SUPPORTS: htbw.household | SUPPORTS: records stay in owner Stores, not configuration | SUPPORTS: DEC-05 | SUPPORTS: Asset Records in htbw.stewardship | SUPPORTS: DEC-04 | NOT AFFECTED | SUPPORTS: projections read owners | SUPPORTS: pairing in the entry |
| DEC-09 Explainability split | SUPPORTS | SUPPORTS | SUPPORTS: Delivery Attempts by reference | SUPPORTS: Identity Assertions by reference | SUPPORTS | SUPPORTS | NOT AFFECTED | SUPPORTS: adoption traced | SUPPORTS: archive retained | SUPPORTS: archive segments, no live database on the share | SUPPORTS: record reference attribute, unrecorded | SUPPORTS: results by reference with correlation |
| Identity boundary (accepted, DL-36, DL-154) | SUPPORTS: originating Room | SUPPORTS | SUPPORTS: originator and audience resolution | SUPPORTS | NOT AFFECTED | SUPPORTS | NOT AFFECTED | NOT AFFECTED | SUPPORTS: App data preserved | SUPPORTS: Voiceprints in the App branch | SUPPORTS: no identity entities by default | SUPPORTS: Person and purpose before any request |
| DEC-12 automation outputs | SUPPORTS: Place service device when needed | CONDITIONAL: DEC-20 | SUPPORTS: delivery outcome event entity | SUPPORTS: nothing private exposed | SUPPORTS: Room Environmental Status | SUPPORTS | SUPPORTS: Repairs | SUPPORTS: Asset Device At Risk | SUPPORTS: entry-scoped | NOT AFFECTED | SUPPORTS | SUPPORTS: same catalog rule |
| Delivery Surface model (DEC-12) | SUPPORTS: declarations in htbw.household | SUPPORTS: private versus shared audience | SUPPORTS | SUPPORTS | NOT AFFECTED | NOT AFFECTED | SUPPORTS: with household snapshots | NOT AFFECTED | SUPPORTS | NOT AFFECTED | SUPPORTS | SUPPORTS |
| Evidence foundation (Truth Fact dimensions, accepted) | SUPPORTS: Room Environment Facts | CONDITIONAL: DEC-20 for outputs | NOT AFFECTED | SUPPORTS: evidence families | SUPPORTS: DEC-13 approved (DL-217) | SUPPORTS | NOT AFFECTED | CONDITIONAL: OD-98 At Risk semantics | SUPPORTS: retained | SUPPORTS: optional history retention | SUPPORTS | CONDITIONAL: Advanced Analytics undefined (DEC-23) |
| DEC-04 removal | SUPPORTS | SUPPORTS | SUPPORTS: retained | SUPPORTS | SUPPORTS | SUPPORTS | SUPPORTS | SUPPORTS: Asset Intelligence untouched | SUPPORTS | SUPPORTS: never silently deleted | SUPPORTS | SUPPORTS |
<!-- /generated:impact -->

---

## 18. Requirements architecture coverage (Deliverable O; directive sections 4 and 27)

**Method.** Each requirement gets a mechanical class:
- **QUALITY OBLIGATION:** Quality Scale rules.
- **DUPLICATE STATEMENT:** the exact same normalized text as an earlier requirement; a candidate to
  verify.
- **DEFINITION GAP:** no verifiable obligation is defined.
- **SOURCE REQUIRING REVIEW:** compound statements or LOW-confidence decision sentences.
- **GOVERNANCE OBLIGATION:** process obligations.
- **ARCHITECTURAL CONSTRAINT:** prohibitions and limits.
- **CONFIRMED REQUIREMENT:** the rest. "Confirmed" means traced to an accepted governed source; it is not
  independently re-validated.

The architectural home comes from the feature's assignment in foundation.json, and from the rule's home
for Quality Scale rules. Coverage states:
- **HOME:** Release 1.0 has a home.
- **HOME, CONDITIONAL ON A DECISION:** the home depends on an open Owner decision that shapes it.
- **AMENDMENT REQUIRED:** the governing text conflicts with the recommendation.
- **INTERFACE DEFINED (PROPOSED):** Release 2.0, through IF-11.
- **EXTENSION POINT:** Release 3.0.
- **NOT ASSESSABLE (DEFINITION GAP).**
- **NOT COMMITTED (HOME AVAILABLE):** no release commitment.
- **NOT COVERED.**

No mapping is invented per requirement. Requirement-level design is confirmed at implementation.

<!-- generated:coverage -->
| Requirement class (section 4) | Requirements |
|---|---|
| ARCHITECTURAL CONSTRAINT | 1017 |
| CONFIRMED REQUIREMENT | 835 |
| DEFINITION GAP | 106 |
| DUPLICATE STATEMENT | 5 |
| GOVERNANCE OBLIGATION | 11 |
| QUALITY OBLIGATION | 54 |
| SOURCE REQUIRING REVIEW | 645 |

| Release 1.0 architecture coverage | Requirements |
|---|---|
| HOME | 2515 |
| HOME, CONDITIONAL ON A DECISION | 19 |
| NOT ASSESSABLE (DEFINITION GAP) | 102 |

| All releases: coverage | Requirements |
|---|---|
| EXTENSION POINT | 4 |
| HOME | 2515 |
| HOME, CONDITIONAL ON A DECISION | 19 |
| INTERFACE DEFINED (PROPOSED) | 5 |
| NOT ASSESSABLE (DEFINITION GAP) | 106 |
| NOT COMMITTED (HOME AVAILABLE) | 24 |

| Release 1.0 requirements conditional on | Requirements | Decision |
|---|---|---|
| DEC-17 | 12 | existing Owner decision (owner-decision-package.md) |
| DEC-20 | 7 | existing Owner decision (owner-decision-package.md) |

**Requirements the recommended Foundation would amend** (their governing text must change if the Owner approves the decision; flagged, not hidden):

| ID | Feature | Decision | Statement (start) |
|---|---|---|---|

**Release 1.0 definition gaps by feature** (no architectural assessment is possible until the obligation is defined): CAP-005 (1), CAP-020 (1), CAP-021 (1), CAP-040 (1), CAP-120 (1), CAP-122 (2), CAP-170 (1), CAP-190 (94).

**NOT COVERED:** 0 requirements. No requirement lacks an architectural home at feature level; requirement-level design is confirmed when each requirement is implemented (DL-182).
<!-- /generated:coverage -->

**Review of the eight amendment flags.** The flags come from a text match; each was read in full
(2026-12-16):

| ID | Finding |
|---|---|
| BW-REQ-1586, BW-REQ-1587 | **Amendment.** DL-129 places the authoritative trace and durable capture in Connected Storage; DEC-09 (revised 2026-12-19, DL-185) moves the live repository to the optional Explainability App, protected by native Home Assistant backup, with Core reconstruction where the App is absent; clause 2 takes the Owner's X-2 direction |
| BW-REQ-1825, BW-REQ-1827 | **Amendment.** DL-162 placement of Room and Merged Room configuration in subentries; replaced by `htbw.household` under DEC-03 |
| BW-REQ-0143, BW-REQ-1836 | **Amendment that resolves a residual.** Both describe recovery or deletion of a subentry from the Integration page; under DEC-03 that path no longer exists |
| BW-REQ-1596 | **Compatible; scope narrows.** The honest gap record still applies, but only when no durable commit was possible or the host was lost before archive or backup |
| BW-REQ-1685 | **Compatible; constrains the design.** The repository leaves Home Assistant backups; the bounded outbox stays in them |

---

## 19. Owner architecture decisions (Deliverable Q; directive section 30)

Existing decisions DEC-02, DEC-07, DEC-13, DEC-15 to DEC-18, DEC-20 to DEC-23 are unchanged and stay in
[owner-decision-package.md](owner-decision-package.md) (2026-12-22: DEC-07, DEC-13 and DEC-15 are since
Owner approved, DL-216 to DL-218). The packages below give each Foundation-shaping
decision's full record; DEC-24 is new.

<!-- generated:decisions -->
### DEC-03 — Core configuration persistence and cross-store consistency

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 579 requirements of CAP-112 (Native Integration configuration consolidation (one household gear; no Room rows)), CAP-003 (Room Configuration (Physical Place commissioning)), CAP-004 (Merged Places), CAP-006 (Household vocabulary (contextual vocabulary groups)), CAP-007 (Room Interaction functions and defaults), CAP-008 (Room Environment (projection of commissioned environmental sources; environmental authority)), CAP-012 (Home identity and Home-owned resource associations (Home mailbox and calendar)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')), CAP-025 (Delegated Access Grants (proxy)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)); first IDs BW-REQ-0049, BW-REQ-0050, BW-REQ-0051, BW-REQ-0052, BW-REQ-0053, BW-REQ-0054, BW-REQ-0055, BW-REQ-0056 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** Config entry, Store helper and Repairs (NF-1 to NF-5, NF-13, NF-16, NF-18). Home Assistant's own registries persist through the same Store helper.
- **Alternatives considered:**
  - A. Keep Room and Merged Room config subentries: Supported, but each subentry is a separately added, changed and removed row on the entry page (NF-4): it fails the one-gear target, keeps a second Room workflow, and has no home for People.
  - B. Everything in config entry options: Every edit rewrites core.config_entries and reloads the entry; no migration; no lifecycle partition.
  - C. One Store for configuration and trust: Recovery would filter authority from a mixed file; trust failure would block configuration.
  - D. Three Stores: htbw.household, htbw.people, htbw.trust (5f2a03e): Workable, but adds cross-store references and a second commit and corruption path with no lifecycle difference (store_alternatives).
  - D2. Two Stores: htbw.household with a private Person partition, and htbw.trust: Recommended: the fewest files that keep the one lifecycle boundary that matters, configuration (recoverable) against authority (never recovered).
  - E. One Store per Place or Person record: Many files; Merge membership and Person-to-Place references would span files.
- **Recommended approach:** D2. One household config entry (no subentries) for installation and provider-connection settings, with a household-level reconfigure step. Configuration in htbw.household (private=True: Home, Places, Merged Places, vocabulary, commissioning, Room Interaction, environmental authority, Delivery Surface declarations and the Person partition); authority in htbw.trust (private=True). Recovery evidence stays in the OWNER ACCEPTED Store htbw.merged_place_recovery, with its schema versioned forward. Every Store uses atomic_writes=True, a schema version with a migrate function, a generation counter and an initialization marker in the entry. Consistency follows CR-1 to CR-9: one owner per fact, one verified commit per operation, pending follow-ups in the committed write, references checked when read, no cross-store transaction. Corruption follows C1 to C10: a marked Store that loads as None is never treated as a fresh install; Core writes nothing, raises ConfigEntryError and offers governed recovery through Repairs; Home Assistant's .corrupt copy is never read or touched.
- **Rationale:** It keeps the only boundary with a real lifecycle difference (recoverable configuration against authority that recovery must never restore) and removes the People-to-Places cross-store references that the three-Store layout created, so every configuration edit commits in one atomic file write. It uses only supported helpers and reuses the accepted P-09 machinery.
- **Trade-offs:** A corrupt htbw.household stops Places and People together (recovered from evidence); configuration leaves the native Integration page, so the panel is the only editing surface; existing subentries need the clean baseline (DEC-16); P-09's subentry trigger is replaced and must be re-accepted at runtime.
- **Failure behaviour:** C1 to C10. A marked Store that loads as None: ConfigEntryError for htbw.household, fail closed for htbw.trust, protected changes blocked for the recovery Store; nothing initialized empty; Repairs offers governed recovery. Write failure: not acknowledged, read-only until a verified write.
- **Security:** htbw.household, htbw.trust and the recovery Store use private=True; diagnostics redact the Person partition; recovery never restores trust.
- **Quality Scale:** reconfiguration-flow exempt while the entry holds no household-entered setup data, and by a household reconfigure step (NF-5) as soon as it does, at the latest with IF-11 (amended by DL-216, DEC-07); repair-issues for C2 to C9; diagnostics with redaction; runtime-data, unique-config-entry and config-entry-unloading unchanged.
- **Release 1.0:** Unblocks WP-13A (Store layer), then WP-13 (Places move) and People (WP-20, WP-21). · **Release 2.0:** IF-11 pairing in the entry; source-scope associations in htbw.trust; no Release 2.0 data in configuration. · **Release 3.0:** A new responsibility adds its own Store with a declared lifecycle, recovery class and removal class.
- **Verification obligations:** As tests.
- **Ledger entries amended if approved:** DL-151, DL-162, DL-179
- **Exact Owner approval required:** I approve DEC-03 option D2: one household config entry without subentries; configuration in htbw.household with a private Person partition; authority in htbw.trust; recovery evidence in htbw.merged_place_recovery with its schema versioned forward; the consistency contract CR-1 to CR-9; and the corruption protocol C1 to C10. I approve the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and the subentry-deletion trigger) and the Room Configuration contract paragraph, as listed in the amendment table. I confirm that Store placement is a Native-First assessment (a supported helper), not a DL-175 deviation. I understand that the P-09 acceptance continues for the current implementation and that the adapted recovery trigger needs my runtime acceptance after implementation.

### DEC-08 — People boundary: Person configuration in htbw.household, authority in htbw.trust

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 230 requirements of CAP-020 (People: native Person discovery and Add Person (Slice 3)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')); first IDs BW-REQ-0327, BW-REQ-0328, BW-REQ-0329, BW-REQ-0330, BW-REQ-0331, BW-REQ-0332, BW-REQ-0333, BW-REQ-0334 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** Person and User by reference; Store helper.
- **Alternatives considered:**
  - Person partition of htbw.household plus htbw.trust: Recommended: no duplicate authority; erasure is one commit plus idempotent follow-ups.
  - htbw.people holding configuration and associations (5f2a03e): Associations would be recovered with configuration, restoring access the household may have revoked.
  - Person config subentries: Rejected: visible per-Person rows.
- **Recommended approach:** Assign every People item as in the People boundary table (15 rows: 13 after the Owner-directed review and 2 proposed under DL-187): Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association) in the private Person partition of htbw.household; consent, external-resource associations, General Questions authorization, delegated access and voice authorization in htbw.trust; Identity Assertions in htbw.identity, captured into Explainability; Voiceprints in the App; native Person and User read by reference and never written by Core.
- **Rationale:** Each item has exactly one authority; everything that grants access is in the Store that recovery never restores.
- **Trade-offs:** Person erasure spans three Stores through OP-06.
- **Failure behaviour:** As DEC-03; trust failure fails People authorization closed while configuration continues.
- **Security:** private=True; self-service fields limited to the Person; proxy fails closed; redaction.
- **Quality Scale:** No entity rule applies until DEC-20.
- **Release 1.0:** Required before WP-20 and WP-21. · **Release 2.0:** Source-scope associations in htbw.trust feed IF-11 authorization. · **Release 3.0:** n/a
- **Verification obligations:** As tests.
- **Ledger entries amended if approved:** DL-151
- **Exact Owner approval required:** I approve DEC-08: the People boundary table, with Person configuration in the private Person partition of htbw.household and every access-granting record in htbw.trust, never recovered; and the amendment of DL-151's Person placement row.

### DEC-04 — Removal semantics for the whole Foundation

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 68 requirements of CAP-131 (Integration removal contract), CAP-130 (Data portability and erasure); first IDs BW-REQ-0603, BW-REQ-0604, BW-REQ-0605, BW-REQ-0606, BW-REQ-0607, BW-REQ-0608, BW-REQ-0609, BW-REQ-0610 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** async_remove_entry, Store.async_remove, entry-scoped device and entity cleanup, recorder.purge_entities (NF-15), persistent notification (NF-17).
- **Alternatives considered:**
  - Remove everything Core ever wrote: Contradicts DL-92 and DL-47; cannot reach backups or App and appliance data.
  - Matrix with household choice; default keep, inert and notified: Recommended: follows accepted DL-92 when no choice was made and never overrides a recorded erase choice.
  - Matrix with household choice; default erase: Honours removal intent most strongly but is irreversible and contradicts DL-92 unless amended.
  - Remove nothing: Leaves Core configuration and devices behind.
- **Recommended approach:** Adopt the removal matrix as revised by the Owner direction: configuration (RM-1), recovery evidence (RM-2), Core's entities, devices, Repairs and labels (RM-3) and trust records (RM-4) are deleted when Core is removed; Core's governed operational records end with Core and are deleted, their explanatory content already held by Explainability (RM-5); the Core outbox is drained when possible and deleted, with undelivered records reported (RM-5); historical Explainability evidence stays with the Explainability service under its own retention and household-directed erasure (RM-5, RM-6); App and appliance data are deleted only on an explicit household request (RM-7, RM-8). Reinstall never re-applies configuration or authorization and never adopts historical evidence as active configuration.
- **Rationale:** Separates configuration and record lifecycles as DL-92 requires, puts the household's intent first when expressed, and is honest about residual copies.
- **Trade-offs:** Removal through the native page alone keeps history; the household must read the notification.
- **Failure behaviour:** A failed deletion is named in the notification and never re-applied.
- **Security:** Retained trust records are inert; nothing is granted from them.
- **Quality Scale:** docs-removal-instructions must describe every row.
- **Release 1.0:** Required for CAP-131. · **Release 2.0:** Pairing deleted; appliance data separately owned. · **Release 3.0:** Each new Store declares its removal row.
- **Verification obligations:** As tests.
- **Ledger entries amended if approved:** DL-92
- **Exact Owner approval required:** I approve DEC-04: the removal matrix RM-1 to RM-8 and the removal rules as revised to my direction of 2026-12-19; RM-9 (the authorization revocation reference, approved with DEC-05 in DL-190); and the amendment of DL-92's removal sentence as listed in the ledger amendment table.

### DEC-05 — Recovery scope: every configuration store, never trust

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 21 requirements of CAP-009 (Configuration Recovery: Merged Places (P-09)), CAP-010 (Configuration Recovery: individual Places); first IDs BW-REQ-0138, BW-REQ-0139, BW-REQ-0140, BW-REQ-0141, BW-REQ-0142, BW-REQ-0143, BW-REQ-1976, BW-REQ-2077 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** Store helper; Repairs fix flows.
- **Alternatives considered:**
  - Merged Places only (today): Leaves Places and People unprotected; the subentry trigger disappears with DEC-03.
  - Every configuration record kind, never trust: Recommended.
  - Include htbw.trust: Rejected: configuration recovery is not authorization recovery.
- **Recommended approach:** Extend the OWNER ACCEPTED Configuration Recovery Foundation to every record in htbw.household, keeping M-1 to M-4 semantics (snapshot, fingerprint, Repairs, explicit Restore or Remove permanently, validation, verification). Triggers: native Area or Person deletion, Store loss (C2), incomplete operations. Never restore revoked permissions, consent, credentials, provider access, voice authorization, delegated access or native User privileges. A native Home Assistant restore is not configuration recovery: the proposed authorization-restore integrity contract (authorization-restore-integrity.md, GAP-39, DL-188, DL-189) detects a restore through the native backup hooks, compares the restored trust with a revocation reference kept on the household's Connected Storage (outside Home Assistant backups), blocks known-revoked grants through the ordinary revocation lifecycle, and restores unknown cases as they were with a review notice. Under the Owner's restore model (DL-189), Voiceprints stay on Connected Storage outside Home Assistant backups, so a restore never recreates one; Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint, reusing the existing Contract A and Contract D lifecycle with no Voice Evidence-specific recovery records.
- **Rationale:** Reuses accepted machinery, closes GAP-09 and survives the move away from subentries.
- **Trade-offs:** Evidence grows with records; bounded history stays at 20 events (M-3, technical debt).
- **Failure behaviour:** No partial restore; Repairs keeps the case; evidence is never discarded by ignoring an issue.
- **Security:** Trust excluded; Person evidence erased with the Person.
- **Quality Scale:** repair-issues evidence for each subject.
- **Release 1.0:** Closes GAP-09. · **Release 2.0:** n/a · **Release 3.0:** New record kinds opt in by declaration.
- **Verification obligations:** As tests.
- **Ledger entries amended if approved:** none
- **Exact Owner approval required:** I approve DEC-05: configuration recovery for Places, Merged Places and People as in the recovery table, keeping DL-179 M-1 to M-4, with the subentry trigger replaced; recovery never restores the listed authorization items. P-09 remains accepted for the current implementation until I accept the adapted behaviour at runtime. I also approve the authorization-restore integrity contract (authorization-restore-integrity.md, version 0.2.0), which applies the restore model I set out in DL-189: a restore marker written through Home Assistant's backup hooks; a revocation reference on the household's Connected Storage that records only trust heads, Core authorization revocations, household-policy narrowings, erasures and backup markers, never grants and no Voice Evidence-specific records; and a reconciliation gate, run before capability storage is provisioned again, that blocks known-revoked restored grants without waiting for acknowledgement, restores unknown cases as they were with a review notice, and keeps sensitive permissions inactive on contradictory, untrustworthy or unavailable evidence for the authorizations concerned. Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint; restored consent never recreates a deleted Voiceprint; known revocations are re-applied through the existing revocation and deletion lifecycles. I approve placing the revocation reference on Connected Storage for this use case only.

### DEC-09 — Explainability evidence memory: Core reconstruction and the optional Explainability App

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 173 requirements of CAP-090 (Decision Trace capture (write-time assembly, correlation, Room normalization)), CAP-091 (Explainability Record repository (SQLite in the optional Explainability App)), CAP-092 (Explanation presentation through Assist and governed historical retrieval), CAP-093 (Evidence Packages); first IDs BW-REQ-0045, BW-REQ-0046, BW-REQ-0047, BW-REQ-0048, BW-REQ-0145, BW-REQ-0320, BW-REQ-0395, BW-REQ-0478 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** No native mechanism keeps governed evidence after Recorder purge (DL-129 verified); Home Assistant's state machine, Recorder, History, Logbook, automation traces and context identifiers support on-demand reconstruction within their own retention; Home Assistant Apps run separately managed, optional services under the Supervisor (the Voice Evidence App precedent: discovery, internal network, watchdog); App backups use the native backup options backup hot or cold, backup_pre, backup_post and backup_exclude (App configuration reference); the Store helper rewrites a whole file per save, so it offers no durable append queue.
- **Alternatives considered:**
  - A. Embedded SQLite inside Home Assistant (Core opens the repository in the configuration directory): Least to install, but the repository shares Home Assistant's process, disk and failure domain; multi-year growth lands in every Home Assistant backup (against DL-137's backup-size sentence); long-horizon and Release 2.0 queries compete with the event loop's executor; retention and indexing work runs inside Home Assistant. Kept for the outbox only.
  - B. Optional BehavesWell Explainability App using SQLite (recommended for Extended Explainability): Separate process and lifecycle on the App's local storage; SQLite (DL-137) in WAL mode with full synchronous commits and a single writer; readers do not block the writer; no server to administer, no host packages; included in native Home Assistant backups through a consistent snapshot taken in backup_pre. Optional (DL-185): Core works without it. Limits: one writer (adequate for a household's write rate, to be measured); analytical scans share the process, so Release 2.0 workloads are bounded by the performance plan.
  - C. Dedicated BehavesWell Explainability service using PostgreSQL: Strong concurrency and analytical SQL, but a database server to operate inside the App: memory footprint, tuning, and major-version upgrades that need a dump and restore or pg_upgrade on household hardware. No evidence shows the household write rate needs it. Held as the measured fallback: the service interface hides the engine, so moving to C changes no contract.
  - D. Other: live SQLite on Connected Storage, Store-helper JSON segments, a time-series or analytical engine: Live database on network storage is rejected by Owner direction without a verified justification (NF-12, GAP-03); JSON segments give no transactions and scan-only retrieval; a time-series or columnar engine suits Release 2.0 analytics but not record retrieval and adds a second engine. No material advantage shown.
  - E. Durable local outbox in Core (Mode B only, evaluated with A to D): Exists only while the App is enabled: a bounded SQLite file in the configuration directory, written in an executor with full synchronous commits; the commit is the DURABLY COMMITTED point that gates sensitive actions in Mode B; delivered in order with idempotent, acknowledged upserts; deleted on acknowledgement and when the App is disabled. Not a repository: it answers no historical query, performs no analysis and cannot replace the App.
  - F. Core reconstruction only (Mode A, always present): Approved canon, not built (DL-129 clause 10, DL-73, DL-137 on-demand origin): explanations reconstructed on demand from Home Assistant evidence and Core's governed records, labelled by provenance, limited by Home Assistant's retention, with Unknown stated. Needs no App and no outbox. Not historically independent, so it does not satisfy DL-184's long-term evidence memory by itself; it is the household's default and the fallback whenever the App is absent or unavailable.
- **Recommended approach:** Approve F as Core Explainability (Mode A) and option B with the outbox E as optional Extended Explainability (Mode B). Core always explains, reconstructing on demand from the evidence available and labelling every statement as repository-backed, Core record, reconstructed or unknown; it never presents reconstruction as repository-backed. The optional BehavesWell Explainability App, packaged like Voice Evidence and developed in this repository, holds a SQLite repository on its local storage, fed by Core's durable outbox with acknowledged, idempotent delivery; it is protected by native Home Assistant backup with a consistent SQLite snapshot prepared in backup_pre; no BehavesWell backup scheduler, no live database on Connected Storage. Six availability states, each with defined Core behaviour and household status. Records follow the change-audit contract (changed fields only, Asset Intelligence compatible) with the retention-bound baseline (RD-4). Sensitive actions require a committed governed record in either mode (X-2; RD-5). Retention settings stay in Core under DL-137, enforced by the App; no new timeframe. The performance thresholds are proposals the Owner sets after measurement.
- **Rationale:** It honours the Owner's direction that the App is optional (DL-185) while keeping evidence independent of Home Assistant's history wherever the household chooses Extended Explainability; it keeps a live database off network storage, separates the evidence memory's process and failure domain from Home Assistant without host packages, keeps the accepted SQLite engine, and reuses Home Assistant's own backup orchestration instead of inventing one. The outbox lets the action path commit locally in milliseconds while the App is busy, restarting or upgrading.
- **Trade-offs:** Households without the App get explanations only as deep as Home Assistant's retained history; a second runtime to package, update and monitor for households that install it (the Voice Evidence pattern); App installation is a Supervisor feature, so Container installations use Mode A unless they run the image themselves; records not yet in a Home Assistant backup stored off the host are lost with the host (gap record); uninstalling the App removes its repository, which its documentation must state; PostgreSQL's analytical headroom is deferred until measurement shows it is needed.
- **Failure behaviour:** As the availability states, failure policy, durability answers A to P and the failure model in section 25.
- **Security:** The App API is reachable only on the Supervisor internal network with an App-generated secret, discovered and rotated as Voice Evidence does; no client receives database credentials; records hold no credentials, biometric templates or secrets; retrieval governed by DL-130 and DL-34; reconstruction applies the same retrieval governance.
- **Quality Scale:** Mode A adds no new entity rules; Core's reconstruction, outbox and App client run off the event loop (async-dependency, Platinum); diagnostics report the availability state, outbox depth, ingestion lag and last snapshot without record content; the App is outside the integration's Quality Scale (section 26 applies the Specialized App Standard).
- **Release 1.0:** Mode A reconstruction with the Core features of CAP-090 to CAP-093; WP-30A evaluation and verification of the App backup and lifecycle UNKNOWNs, then WP-30B outbox, WP-30C App, WP-30D retention and backup consistency. · **Release 2.0:** Extended Intelligence and Advanced Analytics consume authorized, read-only evidence through IF-11 evidence requests answered by Core; derived patterns and recommendations need their own governed retention before Release 2.0. · **Release 3.0:** Record and segment formats are versioned; the service interface hides the engine.
- **Verification obligations:** Performance acceptance plan PT-1 to PT-11; HA-independence acceptance tests HI-1 (Mode B) and HI-2 (Mode A labelling); availability-state transitions; power-loss, App-restart and duplicate-delivery tests; native backup and restore drill with the backup_pre snapshot (GAP-18).
- **Ledger entries amended if approved:** DL-92, DL-129, DL-137
- **Exact Owner approval required:** I approve DEC-09: Explainability as the Home's governed evidence memory in two modes. Core Explainability, always present, reconstructs explanations on demand from available evidence and labels every statement's provenance. Extended Explainability is the optional BehavesWell Explainability App, a Home Assistant App with a SQLite repository on its local storage (option B), fed by Core's durable outbox with acknowledged, idempotent delivery only while the App is enabled (E), protected by native Home Assistant backup with a consistent snapshot, never with a live database on Connected Storage. I approve the six availability states and the Core fallback, the evidence lifecycle, the change-audit contract and retention-bound baseline, the failure policy as I directed with RD-4 and RD-5 as I directed (DL-186), the amendments to DL-92, DL-129 clauses 1, 2, 7 and 11 and DL-137 as listed (LA-1 to LA-7), and the performance acceptance plan. Packaging Explainability as an App and the outbox file are the Native-First deviations this approval covers, both for Extended Explainability only. I will set the numeric thresholds after measurement.

### DEC-10 — IF-11 Extended Intelligence interface as a Release 1.0 deliverable

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 50 requirements of CAP-162 (Core-side Extended Intelligence boundary: versioned IF-11 contract, authorization, governed context, correlation, unavailable handling), CAP-160 (Extended Intelligence request/answer through a versioned interface); first IDs BW-REQ-1143, BW-REQ-1324, BW-REQ-1325, BW-REQ-1326, BW-REQ-1366, BW-REQ-1614, BW-REQ-1615, BW-REQ-1801 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** Assist and conversation agent as the entry point; injected aiohttp session.
- **Alternatives considered:**
  - Define IF-11 now, implement the appliance in Release 2.0: Recommended.
  - Defer the interface to Release 2.0: Rejected: Release 2.0 would redesign Core authorization and Explainability.
- **Recommended approach:** Approve IF-11 as a Release 1.0 deliverable with the twelve-topic additions and the eight Release 1.0 contracts, tested against a stub appliance. The appliance never reads Core storage or the archive; it asks for evidence through an authorized request. The coding AI appliance gets no pairing or household data unless the Owner authorizes a specific governed source.
- **Rationale:** Release 1.0 must establish the Foundation interfaces Release 2.0 needs (DL-181).
- **Trade-offs:** A contract without a consumer until Release 2.0; contract tests use a stub appliance.
- **Failure behaviour:** Typed unavailable, refused, insufficient_knowledge, timeout.
- **Security:** No unrestricted access between Core and the appliance; least data.
- **Quality Scale:** inject-websession and async-dependency apply to the client.
- **Release 1.0:** Core-side IF-11 interface contracts and a stub-tested Core implementation (DL-195); the interface stays dormant unless a compatible appliance is explicitly configured and authorized; Release 1.0 functions fully without Extended Intelligence. · **Release 2.0:** The Extended Intelligence appliance implements the contract (DL-195). · **Release 3.0:** Major-version negotiation rule.
- **Verification obligations:** Contract tests with a stub appliance.
- **Ledger entries amended if approved:** none
- **Exact Owner approval required:** I approve DEC-10: IF-11 with the additions in the IF-11 review table and the eight Release 1.0 contracts, and the coding AI appliance boundary as stated.

### DEC-12 — Automation outputs, projection devices and Delivery Surface declarations

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 126 requirements of CAP-122 (Home Assistant automation interfaces (entities, events, actions)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)), CAP-081 (Communication and delivery lifecycle (the directive's 'messaging')); first IDs BW-REQ-0986, BW-REQ-0987, BW-REQ-0988, BW-REQ-0989, BW-REQ-0990, BW-REQ-0991, BW-REQ-0992, BW-REQ-1134 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** sensor, binary_sensor and event entities; actions in async_setup; DeviceEntryType.SERVICE devices; supported_features of notify and assist_satellite (NF-6 to NF-11).
- **Alternatives considered:**
  - Expose every internal fact as an entity: Rejected by DL-61 and privacy.
  - Catalog rule plus native shapes: entities for durable state, event entities for momentary signals, actions for commands, devices to anchor them: Recommended.
  - Custom bus events only: Rejected: not discoverable in the automation editor; no entity lifecycle.
- **Recommended approach:** Approve the catalog: Room Environmental Status and completeness on Place service devices, Asset At Risk on Asset Devices (meaning pending OD-98), a Communication outcome event entity, operational readiness diagnostics, the htbw.send_communication action and Repairs. No Person environmental entity until DEC-20, and no identity entity, because Home Assistant cannot limit entity visibility to authorized users.
- **Rationale:** Uses the native shapes the Quality Scale evaluates, keeps one authority per fact, and avoids a surface registry.
- **Trade-offs:** Place service devices add device rows; justified only where a Place exposes outputs.
- **Failure behaviour:** Entities unavailable, never stale, when their owner is not loaded.
- **Security:** No Person-scoped entity without DEC-20.
- **Quality Scale:** Ends the EXEMPT status of devices, dynamic-devices, stale-devices, entity-* and icon-translations, action rules: each needs real evidence (section 21).
- **Release 1.0:** Required for WP-41 and WP-50. · **Release 2.0:** Extended Intelligence outputs follow the same rule. · **Release 3.0:** Catalog entries are versioned by unique_id stability.
- **Verification obligations:** Per-rule Quality Scale evidence; per-surface acknowledgement verification on HA-DEV.
- **Ledger entries amended if approved:** none
- **Exact Owner approval required:** I approve DEC-12: the automation catalog AC-01 to AC-10, the device anchoring, the event entity for outcomes and the withholding of AC-03 and AC-05.

### DEC-24 — Approve the Foundation architecture as the design basis for implementation

- **Status:** OWNER APPROVED (not Owner-approved)
- **Governing requirements:** 106 requirements of CAP-013 (Foundation object model and stable identity), CAP-140 (Gold quality gate evidence (Platinum north star)); first IDs BW-REQ-0001, BW-REQ-0002, BW-REQ-0003, BW-REQ-0004, BW-REQ-0005, BW-REQ-0006, BW-REQ-0007, BW-REQ-0008 (full list: requirements.json, filter by feature)
- **Native Home Assistant mechanism:** All of the above.
- **Alternatives considered:**
  - Approve as recommended: Recommended once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided.
  - Approve with amendments: Each amendment is applied to foundation.json and re-validated.
  - Reject: Foundational implementation stays paused.
- **Recommended approach:** Approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md and foundation.json) once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided and ledger amendments LA-1 to LA-7 are approved; the Owner directions of DL-184 and DL-185 already settle X-2, X-3 and the optional App. OD-36 and OD-98 do not block it (DEC-24 readiness in the decision package). Then finalize the development sequence, starting with WP-13A.
- **Rationale:** The Owner requires the Foundation to be designed against the complete product before another foundational implementation decision.
- **Trade-offs:** None beyond the individual decisions.
- **Failure behaviour:** n/a
- **Security:** n/a
- **Quality Scale:** n/a
- **Release 1.0:** Releases the proposed sequence for authorization. · **Release 2.0:** Confirms the Release 2.0 boundary. · **Release 3.0:** Confirms the extension rules.
- **Verification obligations:** blueprint.py validate; Owner review of the package.
- **Ledger entries amended if approved:** none
- **Exact Owner approval required:** I approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md, and registers/foundation.json at commit def35ef7a1f989b45f565cfd6a923c9ff355ae46), as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 (DL-190 through DL-196), and read with DL-197, as the design basis for implementation. Where these documents differ, the Decision Ledger and accepted contracts prevail, followed by the decision package. This approval establishes the architecture baseline for refactoring existing BehavesWell Core implementations and completing the governed Release 1.0 scope. Open decisions remain governed and must be resolved before implementing the specific behavior they control. An unrelated open decision does not block implementation work whose requirements and contracts are already settled. This approval does not constitute runtime acceptance and does not authorize Production deployment, Production data deletion, Production migration, or Production configuration changes.
<!-- /generated:decisions -->

---

## 20. Proposed implementation dependencies and sequence (Deliverable R; directive section 33)

**Proposed only: the sequence becomes authoritative after DEC-24.** It preserves the Owner-accepted Slice
1 shell, the Places behaviour and P-09 recovery, and it starts no implementation.

| Step | Work | Depends on | Existing work packages |
|---|---|---|---|
| F0 | Owner decisions DEC-03, DEC-04, DEC-05, DEC-08, then DEC-24 | — | WP-00 |
| F1 | Persistence layer: the three configuration Stores with markers, migrations and read-back verification; household reconfigure step; recovery extended to every configuration Store; removal contract for the Store layout | F0 | WP-13 (rescoped from Rooms to the whole configuration layer), WP-14, part of WP-72 |
| F2 | HA-DEV clean baseline and recommissioning; then the formal Slice 2 review | F1, DEC-16, WP-10 to WP-12 | WP-15 |
| F3 | Foundation object model conformance | F1 | WP-17 |
| F4 | Explainability evaluation (DEC-09); can run during F1 because it is evaluation only | F0 | WP-30 |
| F5 | Decision Trace library, the most shared prerequisite | F4 | WP-31 |
| F6 | Trust records and People: consent, grants, Person Setup, Add Person | F1, F2 | WP-20, WP-21, WP-24, WP-25 |
| F7 | Identity fusion and voice enrollment | F6 | WP-22, WP-23, WP-91 |
| F8 | Truth Facts, then automation outputs with the device model (DEC-12) | F2, F5 | WP-40, WP-41, WP-42 |
| F9 | Asset domain and Asset Intelligence adoption | F1, F5, F8, DEC-17 | WP-50, WP-51, WP-53, WP-52 |
| F10 | Concierge, Communication (surface acknowledgement verified first), Continuity | F5, F6, F8 | WP-60, WP-61, WP-62 |
| F11 | Core-side IF-11 boundary | F5, F6, DEC-10 | WP-80, WP-83 |
| F12 | Release hardening: Gold evidence, portability and erasure, removal, documentation | all | WP-70, WP-71, WP-72 |

**What must be refactored** is in the reuse table below:
- persistence adapters (storage.py, commissioning holders, `__init__.py` setup and update listener);
- the recovery snapshot source;
- `async_remove_entry`;
- `PLATFORMS`.

**What can be retired** after the clean baseline: the Room and Merged Room subentry types and the subentry
migration path.

<!-- generated:reuse -->
| Responsibility | Reuse | Refactor | Retire |
|---|---|---|---|
| FR-01 Native subject reference and provisioning | subjects.py, foundation.py, inventory.py | — | — |
| FR-02 Core configuration persistence and the household entry | recovery.py RecoveryStore write-verification pattern, config_flow.py household flow | storage.py (subentry readers become Store readers), __init__.py (setup from Store; update listener no longer reloads on commissioning edits), commissioning.py holders | Room and Merged Room subentry types and the subentry migration path, after the HA-DEV clean baseline (DEC-16) |
| FR-03 Places commissioning | commissioning.py, room_config.py, vocabulary.py, interaction.py, environment.py, frontend places.js | persistence adapters only (FR-02) | — |
| FR-04 People and Person extensions | voice_enrollment.py readiness gate | — | — |
| FR-05 Truth: observations, Facts and evidence foundation | environment.py projection logic | — | — |
| FR-06 Stewardship evaluations | — | — | — |
| FR-07 Identity and Voice Evidence | voice_evidence.py, voice_enrollment.py, apps/htbw_voice_evidence | — | — |
| FR-08 Operational Trust: authorization, consent, policy and disclosure | authorization.py | — | — |
| FR-09 Communication and delivery | — | — | — |
| FR-10 Concierge, Continuity and General Reasoning | — | — | — |
| FR-11 Decision Trace and Explainability | external_storage.py namespace and allowed-path checks | — | — |
| FR-12 Native projection: automation-facing entities, events, actions and devices | — | __init__.py PLATFORMS | — |
| FR-13 Asset domain and Asset Intelligence absorption | — | — | — |
| FR-14 Configuration Recovery | recovery.py, repairs.py, repairs_support.py | snapshot source moves from subentries to htbw.household (DEC-03) | — |
| FR-15 External Storage | external_storage.py | — | — |
| FR-16 Diagnostics, Repairs and readiness | diagnostics.py, repairs.py, repairs_support.py | — | — |
| FR-17 Installation, upgrade, backup and removal | config_flow.py, __init__.py lifecycle | async_remove_entry for the Store layout | — |
| FR-18 Household application surface | panel.py, frontend | — | — |
| FR-19 Release 2.0 boundary: Extended Intelligence and Advanced Analytics | — | — | — |
| FR-20 Release 3.0 extension boundaries | — | — | — |
| FR-21 Quality, performance and release evidence | tests, CI workflows | — | — |
<!-- /generated:reuse -->

---

## 21. HA-DEV clean baseline (Deliverable T)

The execution plan is [ha-dev-clean-baseline.md](ha-dev-clean-baseline.md), revised for the recommended
Store layout. It is not executed: HA-DEV is not reset, native objects are never deleted, Production is
untouched and Asset Intelligence records are out of scope.

**Greenfield development baseline (Owner direction DL-197).** The approved Foundation is the authoritative
configuration baseline for future development and testing. Experimental HA-DEV configuration and test
setup may be abandoned and rebuilt under it. This covers test People, Rooms and associations,
experimental authorization records, device relationships, configuration entries, enrollment state and
other development-only data. That data is never migrated, and no migration tooling is designed for it.

Engineering knowledge is preserved: findings, test evidence, accepted requirements, decisions, defect
findings, lessons, patterns and acceptance scenarios. The direction applies only to experimental and
development data. It authorizes no deletion, abandonment or migration of Production household data, and
the Asset Intelligence production migration (#222) stays separately governed. It authorizes no HA-DEV
reset either: that still needs its own explicit authorization.

---

## 22. Remaining material architectural gaps

| Gap | Effect on the Foundation | Resolution |
|---|---|---|
| GAP-03, GAP-18 network-filesystem durability and backup | No live database on network storage (DL-184); native Home Assistant backup with a consistent snapshot (DL-185); App /data inclusion and restore still need evidence | DEC-09; WP-30A measurement and restore drill |
| GAP-34 Store corruption reads as empty | Silent loss of household configuration if unhandled | Integrity protocol (section 4), DEC-03 |
| GAP-17 acknowledgement per surface | Which surfaces support acknowledgement | HA-DEV verification before WP-61 |
| GAP-20 Person output privacy | People-scoped automation outputs | DEC-20 |
| GAP-26 environmental authority | Room evaluation rules, not their home | DEC-13 |
| OD-98 At Risk semantics (#220) | Asset evaluation rules, not their home | Owner decision on #220 |
| GAP-29 Advanced Analytics undefined | No derivable Release 1.0 interface | DEC-23 |
| GAP-05, GAP-25 coding AI appliance | No exchange with Extended Intelligence by default | DEC-11 |
| GAP-30 capabilities with no release | CAP-083, CAP-151, CAP-152, CAP-034, CAP-161 have homes but no commitment | DEC-22 |
| 104 definition gaps | Not assessable until defined | Requirement definition at intake (DL-182) |

---

## 23. Foundation approval gate (directive section 32)

| Criterion | State |
|---|---|
| 1. Every committed Release 1.0 responsibility has an architectural home | **Met at feature level**: 0 NOT COVERED; 99 Release 1.0 requirements not assessable until defined; 8 need ledger amendments if the recommendations are approved |
| 2. Release 2.0 dependencies have defined Foundation interfaces | **Met for Extended Intelligence** (IF-11, approved with DEC-10, DL-195); **not met for Advanced Analytics** (GAP-29, DEC-23) |
| 3. Release 3.0 extensibility without speculative implementation | **Met** (section 13) |
| 4. Native mechanisms evaluated first | **Met** (section 3, with current official sources) |
| 5. Data ownership and lifecycle explicit | **Met** (sections 4 and 5) |
| 6. Security and authorization boundaries explicit | **Met** (section 8) |
| 7. Failure and removal behaviour defined | **Met** (sections 14 and 15) |
| 8. Alternatives and trade-offs documented | **Met** (section 19) |
| 9. Cross-capability impact assessed | **Met** (section 17) |
| 10. Unresolved decisions visible | **Met** (sections 19 and 22) |

The architecture is ready for Owner review. **Architecture approval is not implementation completion,
and nothing here is Owner-approved.**

---

## 24. Architecture diagrams (Deliverable C)

Editable Mermaid views in [diagrams.md](diagrams.md), styled by status (IMPLEMENTED, OWNER ACCEPTED,
APPROVED BUT NOT BUILT, PROPOSED, UNRESOLVED). Existing views are reused; none is duplicated to raise
the count.

| Directive diagram | View | Revised 2026-12-16 |
|---|---|---|
| A. Complete product context | VIEW-A | no |
| B. Foundation component architecture | VIEW-C (FR-01 to FR-21), with VIEW-B containers | yes |
| C. Native Home Assistant versus Core ownership | VIEW-D | no |
| D. Configuration persistence | VIEW-E | yes |
| E. Evidence and Explainability storage | VIEW-F | yes |
| F. Identity and authorization | VIEW-G | no |
| G. Messaging and delivery | VIEW-H | no |
| H. Automation-facing outputs | VIEW-J | no |
| I. Asset Intelligence absorption | VIEW-L | no |
| J. Extended Intelligence boundary | VIEW-K | no |
| K. Recovery and removal | VIEW-M | yes |
| L. Release 1.0 to 3.0 evolution | VIEW-O | no |
| M. Foundation implementation dependencies | VIEW-P (DEC-24 gate) | yes |
| N. Explainability evidence lifecycle (2026-12-19) | VIEW-R, with VIEW-F | yes |

---

## 25. Explainability evidence memory (DEC-09 revision, Owner directions DL-184 and DL-185)

> **Approved 2026-12-19 (DL-194):** the Owner approved DEC-09, including the minimum durable-evidence
> envelope ME-1 to ME-10. The normative text is now the Foundation contract, section *Explainability
> evidence memory*. Nothing is built, deployed or measured, and the 25.10 figures stay proposals: the Owner
> sets thresholds after measurement (WP-30A).
>
> Revised 2026-12-19 to the Owner's second direction (DL-185): the Explainability App is **optional**.
> **PROPOSED** design for DEC-09: nothing in it is built, deployed or measured. Numbers in 25.10 are
> proposals for the Owner, not results. Requirements: CAP-090 to CAP-093 (92 active requirements; four
> need amendment: BW-REQ-1586, BW-REQ-1587, BW-REQ-1596, BW-REQ-1685). State words: **IMPLEMENTED**,
> **APPROVED** (accepted canon, not built), **PROPOSED**, **UNKNOWN** (needs evidence).

### 25.1 Two operating modes

Explainability is the Home's governed short-term and long-term evidence memory: what happened, what
changed, what was known, what evidence was available, what was decided, what action was attempted,
what resulted, and what remains unknown. It covers operational events, manual interactions,
configuration and commissioning changes, Asset Intelligence history, identity, authorization and
consent changes, system lifecycle and governance decisions. **Core always provides it; the optional
App extends it.**

| | **Mode A: Core Explainability** | **Mode B: Extended Explainability** |
|---|---|---|
| Needs | BehavesWell Core only | Core plus the optional BehavesWell Explainability App |
| How an explanation is produced | Reconstructed on demand from the evidence available at question time (25.3) | Retrieved from the App's self-contained, indexed repository, then completed by reconstruction where the repository is silent |
| Historical depth | Bounded by Home Assistant's retained history and Core's own governed records; uncertainty stated explicitly | The household-configured retention (DL-137), independent of Home Assistant purges |
| Coverage | What Home Assistant and Core's records still hold | Categories A to E captured at the time, with change records (25.4) |
| Durable evidence for sensitive actions | Core's governed records of the owning responsibility (25.7, RD-5) | The outbox commit (25.6) |
| Future intelligence access | IF-11 evidence requests answered from available evidence | IF-11 evidence requests answered from the repository |
| Outbox | **None** | Bounded durable outbox in Core |

Core reconstruction never claims the historical completeness of repository-backed Explainability.

### 25.2 App availability states

Core derives the state from Supervisor discovery, its own enablement setting and the App's versioned
status endpoint, as it does for Voice Evidence (`custom_components/htbw/voice_evidence.py`,
IMPLEMENTED for Voice Evidence; PROPOSED here).

| State | Meaning | Core explains with | Outbox | Household status | Repairs |
|---|---|---|---|---|---|
| **APP NOT INSTALLED** | No discovery | Mode A | None | "Core Explainability"; Extended Explainability offered as optional | None (optional, no nagging, as DL-148 for Voice Evidence) |
| **APP NOT CONFIGURED** | Discovered, not enabled in Core | Mode A | None | "Extended Explainability available, not enabled" | None |
| **APP CONFIGURED AND HEALTHY** | Enabled; status `available`; compatible contract | Mode B | Delivering | "Extended Explainability active", with retention and last backup | None |
| **APP TEMPORARILY UNAVAILABLE** | Enabled; status endpoint unreachable or `unavailable` | Mode A, labelled (25.3) | Buffering | "Extended history temporarily unavailable" | After the condition persists (the Voice Evidence persistence rule) |
| **APP RECOVERING** | The App reports restore validation, integrity checking or backlog intake | Repository where it answers, else Mode A, labelled | Delivering as the App accepts | "Extended history recovering" | None unless it persists |
| **APP INCOMPATIBLE** | Contract major version differs (the `contract_compatible` rule Voice Evidence uses) | Mode A, labelled | Buffering until its bound, then gap records | "Extended Explainability needs an update" | Yes |

Whenever extended history is unavailable, the household is told; reconstructed evidence is never
presented as repository-backed.

### 25.3 Core reconstruction fallback contract (Mode A)

**Status: APPROVED canon, not built** (DL-129 clause 10 diagnostic explanation, DL-73 attribution,
DL-137 `on_demand_decision_trace` origin, `explainability.md` Category 7).

- **Inputs:** the Home Assistant state machine, Recorder, History and Logbook within their retention,
  automation traces, context identifiers; Core's governed records (DL-92: Truth, Identity, Trust,
  Stewardship, Communication) under their own retention; current configuration only as current.
- **Method:** DL-73 attribution (Known, Probable or Unknown Source; Decision Authority; Execution),
  deepest truthful level, never causality from timing alone, never presence as proof of action.
- **Output provenance, per statement:** `repository` (Mode B only), `core_record`, `reconstructed`
  (Home Assistant evidence available now), or `unknown`. Current configuration used to read an old
  event is labelled "configuration now; it may have differed then".
- **Limits stated to the household:** events older than Home Assistant's retained history cannot be
  explained; the answer says so rather than inventing facts.
- **Persistence:** in Mode A no durable Explainability repository exists, so on-demand records are not
  retained as Explainability Records; records an owning responsibility must keep (for example a
  disclosure's Communication record, DL-142) stay in that owner's Store. This narrows DL-137 and needs
  ledger amendment LA-7.
- **Never satisfies a durable-evidence requirement** (25.7).

### 25.4 Change-audit contract and historical context (Mode B)

Unchanged from the revision of `b4e76c2`, which the Owner's direction preserves: **record what
changed; never snapshot the whole object for every change.** One record per originating operation:
`record_id`, `occurred_at`, `recorded_at`, `event_type`, `change_kind` (configuration, measurement,
requested, committed, failed, observed state, derived interpretation), `epistemic_class` (observed
fact, inference, unknown, request, decision, action, outcome), `object_ref` with the label captured at
the time, `summary`, `changes[]` (`property`, `before`, `after`, `unit`, `redaction`), `actor` only
when established, `source`, `correlation_id`, `outcome`, `evaluation`, `schema_version`. A failed write
is never recorded as committed; credentials, biometric templates and secrets are never recorded.

**Asset Intelligence mapping** (asset_intelligence HEAD `9309771`, read only): `type` → `event_type`;
`occurred_at`; `summary` ("N room measurement(s) changed"); `changed_fields` and `field_changes
{path: {before, after}}` → `changes[]`; `risk_state` and `candidate_state` (out-of-tolerance) →
`evaluation`; `asset_id`, `room_area_id` → `object_ref`; audit `actor` ("unknown" default) → `actor`;
the compact `room_environment` snapshot → evaluation inputs (DL-129 clause 5). The 200-entry ring
buffer is not carried (DL-92). The household activity view is reproduced without redesign.

**Historical baseline (RD-4, Owner direction DL-185 and DL-186 clause 7).** Explanations use the configuration effective at the
time. Change records carry history; where a retained record cannot be interpreted without earlier
state, the App keeps a **retention-bound baseline**: for each object that retained records still
reference, only the governed properties those records need, as of the oldest retained record. It
advances as records expire, holds no expired event history, is never a full snapshot per change, and
is deleted when no retained record needs it; household-directed erasure removes it with the records.
It is therefore not an "indefinite shadow summary" (DL-137) and needs no ledger amendment; retention
periods are unchanged. The Owner's directed wording and its DL-137 reconciliation are in the decision
package, section 22.3.

### 25.5 HA-independence acceptance test (Mode B)

**HI-1 (proposed; HA-DEV, synthetic data, never Production):** capture categories A to E, purge
Recorder history, delete automation traces, rename an Area and remove a light from its Room. The App
must answer from its own records why the Den lights turned on; who operated the switch, or that the
actor is unknown; why an Asset alerted; why the shades did not close; why an action was rejected; who
changed the temperature range; what changed during commissioning; and which Room held the removed
light at the time, citing records, stating uncertainty and using configuration effective then.
**HI-2 (Mode A):** the same questions with the App absent must return reconstructed or unknown
answers, each labelled, never repository claims.

### 25.6 Durable outbox (Mode B only)

The outbox exists only while the App is enabled. It is a bounded SQLite file in Core's configuration
directory, written off the event loop. **It is not a second repository: it answers no historical
query, performs no analysis and cannot replace the App.**

| Concern | Contract |
|---|---|
| Durable commit | The transaction commits with full synchronous writes on the host's local disk: **DURABLY COMMITTED** |
| Delivery acknowledgement | The App commits the batch, then acknowledges the highest contiguous producer sequence; Core deletes acknowledged records |
| Idempotency | `record_id` is the key; a repeat is acknowledged without a second row |
| Retry | Background, in commit order, with backoff; never in the action path |
| Backlog limit | Owner-set bound; a full outbox is "cannot durably commit" |
| Corruption | Integrity check at start; a corrupt file is quarantined unchanged, a new outbox starts, a gap record and Repairs follow |
| Crash recovery | Undelivered records stay; delivery resumes from the oldest unacknowledged record |
| Gap reporting | A missing sequence range that Core no longer holds, or an interval with no durable commit, becomes a gap record (DL-129 clause 11) |
| Removal | Disabling the App or removing Core drains the outbox when the App is reachable, then deletes it; undelivered records are reported |

Evidence states: CONSTRUCTED → DURABLY COMMITTED (outbox) → INGESTED (App acknowledged) → ARCHIVED
(contained in a consistent snapshot taken for a native Home Assistant backup, 25.8) → RETAINED →
EXPIRED (Tombstone) or ERASED.

### 25.7 X-2: sensitive actions

| Situation | Ordinary authorized home control, messaging, evaluations | Identity-sensitive actions, private information access, Extended Intelligence requests |
|---|---|---|
| Mode A (App absent or not enabled) | CONTINUE | Proceed only after the responsible Core component durably commits the complete minimum evidence the action's governing audit and authorization contract requires (for example the Identity Assertion in `htbw.identity`, the authorization outcome in `htbw.trust` history, the disclosure's Communication record in `htbw.communication`); a configuration record alone does not qualify unless it meets that requirement; if the commit fails, **STOP SAFELY**. Reconstruction never satisfies the requirement (RD-5, DL-186). The minimum evidence per action class is not yet enumerated by the contracts (GAP-38) |
| Mode B, outbox commit succeeds | CONTINUE | CONTINUE: evidence is DURABLY COMMITTED, provided the record holds the same minimum evidence and the outbox meets its durability contract (25.6) |
| Mode B, outbox cannot commit (unwritable, corrupt, full) | CONTINUE with a gap record | **STOP SAFELY** |
| Mode B, App unavailable or recovering, or Connected Storage or backup unavailable | CONTINUE | CONTINUE (evidence already committed locally) |

An absent App never stops ordinary household functions. Operational Trust is not weakened: every
sensitive action has its complete minimum evidence durably committed before it proceeds, in either
mode. DL-129 clause 2 ("never stops the underlying governed action") is amended as LA-2; until that
amendment is approved, DL-129 prevails and nothing is built against it.

### 25.8 Backup and restore contract

**Home Assistant owns** backup scheduling, orchestration, destination selection, App inclusion and
restore. BehavesWell adds no scheduler and no backup-location management.

**Verified App options** (official App configuration reference,
https://contributors.home-assistant.io/apps/reference/configuration/): `backup` (`hot` backs up the App
while it runs; `cold` stops it during the backup), `backup_pre` and `backup_post` (commands run in the
container before and after a hot backup; ignored with `cold`), `backup_exclude` (glob patterns left out).

**Why a plain hot backup is not enough.** SQLite documents that copying a database file while a
transaction is active can produce a corrupt copy (https://www.sqlite.org/howtocorrupt.html §1.2).
The Online Backup API produces "a consistent and up-to-date snapshot", restarting if another
connection writes (https://www.sqlite.org/backup.html); `VACUUM INTO` produces "a consistent snapshot
of the original database" (https://www.sqlite.org/lang_vacuum.html).

**Recommended (PROPOSED):** `backup: hot`; `backup_pre` runs the App's snapshot command, which uses the
Online Backup API (or `VACUUM INTO`) through the App's single writer to write
`/data/backup/explainability.snapshot.db` and fsyncs it; `backup_exclude` lists the live database and
its `-wal` and `-shm` files; `backup_post` deletes the snapshot. On start, if the live database is
missing and a snapshot is present (a restore), the App runs an integrity check and a schema
compatibility check, promotes the snapshot, reports **APP RECOVERING**, and then accepts redelivery:
Core resends what its outbox still holds and records a gap for anything older. **Fallback:** `backup:
cold` (the App stops; the outbox buffers), the simplest consistent option, if the snapshot command's
time limit proves insufficient.

**The App owns** snapshot preparation, integrity, schema compatibility, recovery readiness and restore
validation. **Core owns** household-facing readiness: whether the App is in recent backups, the last
snapshot time, the repository size (so growth is never a silent backup-size driver, DL-137), and
errors.

**UNKNOWN until verified on HA-DEV (WP-30A):** that `/data` is included and restored with the App (the
fetched reference does not say; the Voice Evidence DOCS states the App's data folder is in its backups);
the `backup_pre` time limit; whether a household can leave one App out of automatic backups; whether
Core can see which backups contain the App. Connected Storage may be the household's chosen backup
destination through Home Assistant's own backup locations; BehavesWell manages none. A separate process
on the same host is **not** physical failure protection: only a backup stored off the host protects
against host loss.

### 25.9 App data lifecycle

| Event | Behaviour | Evidence |
|---|---|---|
| App upgrade | `/data` persists; the App migrates its schema forward on start, refusing to open a newer schema (APP INCOMPATIBLE) | Persistence across updates: UNKNOWN (not in the fetched reference; verify) |
| App removal (uninstall) | The Supervisor removes the App; its `/data`, and so the repository, is expected to go with it. The App's DOCS must warn first, because Core cannot intercept an uninstall | UNKNOWN (verify); documentation required |
| Core removal | The outbox is drained and deleted; the App keeps its history under the retention Core last mirrored; household-directed erasure stays available through the App | DEC-04, RM-5 (PROPOSED) |
| Household-directed erasure | Core sends the erasure request; the App deletes from repository, indexes, baselines and derived artifacts, verifies, then reports (the Voice Evidence Contract D pattern); copies in existing backups age out by the household's backup rotation, stated in the panel | PROPOSED |
| Retention expiry | The App applies the policy mirrored from Core; Tombstone kept (DL-137) | PROPOSED |
| Backup and restore | 25.8 | PROPOSED |
| Host replacement | Restore a Home Assistant backup containing the App onto the new host; the App validates and recovers | Native restore; App behaviour PROPOSED |
| Move to another household-controlled device | The same: restore the backup there. A standalone container outside the Supervisor is not a Release 1.0 deployment | PROPOSED |

### 25.10 Performance acceptance plan

Unchanged from `b4e76c2`: **proposed thresholds, nothing measured.** PT-1 capture to outbox commit
p95 ≤ 20 ms; PT-2 durable commit added to a gated sensitive action p95 ≤ 50 ms; PT-3 recent retrieval
p95 ≤ 250 ms; PT-4 12-month retrieval p95 ≤ 1 s; PT-5 50-record explanation p95 ≤ 1.5 s; PT-6
configuration audit p95 ≤ 1 s; PT-7 burst ingestion with query (PT-3 holds, outbox empty within 10 s);
PT-8 12-month analytical query ≤ 30 s; PT-9 one day's expiry ≤ 60 s, no stall over 1 s; PT-10 10,000
waiting records drained ≤ 5 min, no loss or duplicate. Added: **PT-11** Mode A reconstruction of one
event within Home Assistant's retained history, p95 ≤ 2 s (proposed). Workloads W-1 to W-4 are
calibrated from an HA-DEV event-rate measurement.

### 25.11 Retention

All household-facing retention settings live in Core (DL-137's household-configured policy: DL-47 and
DL-122 presets, custom, Integration default and Room override; no floor or ceiling; zero honoured).
Core mirrors the policy to the App, which enforces it and never redefines it. **No new timeframe.**

| Kind | Rule |
|---|---|
| Detailed evidence | The household policy, per record class |
| Historical evidence | The same policy: a longer horizon is the household choosing a longer setting; a separate tier needs Owner approval (RD-1) |
| Historical baseline | Retention-bound (25.4, RD-4) |
| Derived patterns, recommendations | Not governed yet; must be before Release 2.0 (RD-2) |
| Archives | The App's snapshots exist only for the duration of a backup; no separate archive in Release 1.0 |
| Backups | Owned by Home Assistant; erased evidence leaves backups by the household's rotation, stated in the panel (RD-3) |
| Household-directed erasure | Applied to every copy the App controls, verified before it reports success |

### 25.12 Interfaces and boundaries

Ingestion, retrieval, historical explanation, retention management (policy mirroring, erasure,
Preservation Holds), health and availability, and future intelligence access, as in `b4e76c2`. The
App is never the authority for current state, Person configuration, authorization, device
configuration or automation execution. Extended Intelligence and Advanced Analytics get authorized,
read-only, purpose-bound evidence through Core (IF-11), never database credentials. Historical
observations never become authorization; recommendations never become automations without household
approval.

### 25.13 Database and deployment (unchanged)

Recommendation kept (DL-185): a dedicated App using SQLite (WAL, full synchronous commits, single
writer) on the App's local storage; PostgreSQL only if WP-30A measurements show a need; the interface
hides the engine; the live database never runs on Connected Storage. The engine comparison of
`b4e76c2` is not reopened.

## 26. Specialized App Standard (Voice Evidence and Explainability)

> Added 2026-12-19 (Owner direction DL-185; accepted in principle, DL-186). One standard for both specialized Apps, derived from the
> **implemented** Voice Evidence App (`apps/htbw_voice_evidence`, version 0.1.5, Contract A 1.0 and
> Contract D). Voice Evidence state is from the repository; nothing is claimed without a file.
> Explainability is PROPOSED throughout.

| # | Item | Voice Evidence current state | Explainability proposed | Shared standard | Remediation |
|---|---|---|---|---|---|
| 1 | Core/App boundary | IMPLEMENTED: App package `apps/htbw_voice_evidence/htbw_voice_evidence/`; Core client `custom_components/htbw/voice_evidence.py`; no imports across | `apps/htbw_explainability/`; Core client `custom_components/htbw/explainability_app.py` | One folder per App under `apps/`; one Core client module per App; no shared code across the boundary | None |
| 2 | Versioned contracts | IMPLEMENTED: `CONTRACT_VERSION = "1.0"`; `audio_contract_version`; Contracts A and D in `identity-contract.md` | Contract E (ingestion, retrieval, retention, erasure, health) with `contract_version` | Every endpoint versioned; major mismatch = INCOMPATIBLE; the contract lives in `docs/contracts/` | None |
| 3 | Authentication | IMPLEMENTED: App-generated API secret, bearer on every route, `401` otherwise; rotation through `hassio.app_stdin` `rotate-secret` | Same | App-generated secret, bearer auth, stdin rotation, rediscovery | None |
| 4 | Capability discovery | IMPLEMENTED: Supervisor `discovery: [htbw]` provisions host, port and secret | Same | Supervisor discovery to `htbw`; manual entry only outside the Supervisor | None |
| 5 | Health and readiness | IMPLEMENTED: `GET /v1/status`, `GET /v1/health`; `watchdog: tcp://[HOST]:[PORT:8099]`; reason codes | Same, plus backlog, last snapshot and schema state | Status with reason codes; health; watchdog | Voice Evidence uses a TCP watchdog; the reference also supports an HTTP watchdog on a health URL. Optional alignment, not required |
| 6 | Configuration ownership | IMPLEMENTED: options "managed by HTBW", mirrored by Core and overwritten if edited | Retention policy and enablement mirrored the same way | Core owns household policy and mirrors it into App options; the App owns technical settings (section 26.1) | None |
| 7 | App-owned persistence | IMPLEMENTED: private `/data`; Voiceprints in the Voice Identity branch of Connected Storage (DL-151) | Repository on private `/data` only; never on Connected Storage | Private `/data` for live state; a live transactional database never on network storage | Difference justified: Voiceprints are low-rate atomic files; the evidence repository is a transactional database |
| 8 | Retention enforcement | IMPLEMENTED: `retain_enrollment_recordings` applied by the App, verified before reporting | Household policy applied by the App, verified | Core sets, the App enforces and verifies | None |
| 9 | Backup and restore | IMPLEMENTED: `backup_exclude: models/*`; atomic writes (`fsutil.atomic_write_bytes`: temp file, fsync, `os.replace`); restore re-validation of every Voiceprint | Hot backup with a `backup_pre` SQLite snapshot (25.8) | Native Home Assistant backup; each App states its consistency mechanism and validates on restore | None for Voice Evidence: atomic file writes are consistent per file |
| 10 | Schema migration | PARTIAL: records carry `encoder_version` and `audio_contract_version`; household-authorized encoder migration; no explicit on-disk storage-format version found | Explicit `schema_version`; forward migration on start; refuse newer | Every App-owned store carries a format version; forward-only migration; refuse unknown newer formats | **Implementation gap (minor), GAP-37 → WP-76**: add a storage-format version to Voice Evidence under a separate authorized App issue |
| 11 | Error handling | IMPLEMENTED: reason codes; fail closed (no fallback to private storage); verify-then-report deletion | Same | Reason codes; fail closed; verify before reporting | None |
| 12 | Logging and diagnostics | IMPLEMENTED: stderr to the Supervisor through `SecretRedactionFilter`; no secrets, audio, embeddings or person identifiers in paths; Core diagnostics redaction | Same; no record content in logs | Redacted structured logs; Core diagnostics without personal content | None |
| 13 | Independent packaging | IMPLEMENTED: own `config.yaml`, `Dockerfile` (pinned HA Debian base), `rootfs/`, `translations/`, `CHANGELOG.md`, `DOCS.md`; shared root `repository.yaml` | Same layout | Per-App packaging; one shared App repository manifest until extraction | None |
| 14 | Independent tests | IMPLEMENTED: App pytest and Ruff gates (`apps/htbw_voice_evidence/tests`, CI job `app`); Core-side client tests (`tests/components/htbw/test_voice_evidence.py`, `test_contract_d.py`) | Same | Each App has its own gates and CI job; Core tests its client against the contract | **Test gap (minor), GAP-37 → WP-76**: no shared contract fixture checked on both sides |
| 15 | Release compatibility | IMPLEMENTED: `contract_compatible` (major version) in Core; status reports versions | Same | Core accepts a compatible major contract; the App reports App and contract versions | None |
| 16 | Repository extraction readiness | PARTIAL: self-contained folder and package; depends on the root `repository.yaml` and a path-scoped CI job; no written extraction checklist | Same | A written extraction checklist for both Apps | **Documentation gap, GAP-37 → WP-76** |
| 17 | Installation and removal | IMPLEMENTED: install from the repository; Core offers the install link (`VOICE_EVIDENCE_INSTALL_URL`); Repairs only when Voice Identity is enabled. Uninstall data effect not documented in DOCS | Same; DOCS warns that uninstall removes the repository | Optional App; no nagging; DOCS states the uninstall effect | **Documentation gap, GAP-37 → WP-76**: state the uninstall effect in Voice Evidence DOCS |
| 18 | Upgrade | IMPLEMENTED: versioned releases (0.1.0 to 0.1.5) with CHANGELOG; data persistence across updates not documented | Same, with schema migration | CHANGELOG per release; persistence across updates verified and documented | **Documentation gap, GAP-37 → WP-76** |
| 19 | Household-facing status | IMPLEMENTED: status reasons table in DOCS; Core Repairs issues prefixed `voice_evidence_` | States of 25.2; Repairs prefixed `explainability_` | Core presents App state; the App never addresses the household directly | None |
| 20 | Native Home Assistant integration | IMPLEMENTED: Supervisor App, discovery, watchdog, `hassio.app_stdin`, translations, internal network only, no host privileges, `map: share` only | Same, no `map` needed | Native App mechanisms only; no host packages; least privilege | None |

**Result.** No conflicting conventions: Explainability adopts the Voice Evidence pattern in every row,
differing only where its capability needs it (item 7, transactional database on local storage; item 9,
snapshot before backup). Voice Evidence needs no runtime change; the bounded remediation is GAP-37,
assigned to the one work item WP-76 for both Apps (DL-186 clause 3): App data lifecycle documentation,
shared Core/App contract tests, and explicit stored-data format versioning.
Material changes to Voice Evidence contracts need explicit Owner approval; none is proposed.

### 26.1 Configuration ownership

| BehavesWell Core owns (household policy) | Explainability App owns (technical implementation) |
|---|---|
| Explainability enablement (Mode A or B) | Database initialization, engine and schema |
| Retention choices, mirrored to the App | Technical storage configuration and maintenance |
| Privacy settings and redaction rules | Integrity checks |
| Evidence access permissions (DL-130, DL-34) | Technical logging |
| Household-directed deletion | Service health |
| Future intelligence authorization (IF-11) | Backup consistency (25.8) |
| Capability binding (discovery, secret) | Technical connectivity |
| Household-facing readiness and status | Schema migration and restore validation |

The App enforces policy received from Core and never establishes household authorization.

### 26.2 Development and repository strategy

Develop the App in this repository as `apps/htbw_explainability/`, beside `apps/htbw_voice_evidence/`,
with its own package, packaging, tests, CI job, CHANGELOG and DOCS, and a Core client module. The
extraction checklist (GAP-37, WP-76) applies to both Apps: no import across the boundary, a versioned contract
in `docs/contracts/`, self-contained tests, the App linter, its own release notes, and a manifest
ready to move from the shared `repository.yaml`. No new repository is created now; the split happens
at the release milestone the Owner chooses.
