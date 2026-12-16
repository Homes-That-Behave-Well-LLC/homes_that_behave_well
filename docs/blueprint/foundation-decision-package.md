# BehavesWell Foundation Decision Package (Deliverable 17)

> **Document status: Operational — PROPOSED resolutions for Owner decision, not Owner-approved.**
> Creates no architecture authority; the [decision ledger](../governance/decision-ledger.md) and accepted
> contracts prevail ([authority order](../governance/authority-order.md)). Nothing here amends an accepted
> requirement: every amendment is listed with its current text, proposed text and the approval it needs.
> Tables between `generated` markers are rebuilt from [registers/foundation.json](registers/foundation.json)
> (section `resolution`) and [registers/requirements.json](registers/requirements.json) by
> `python scripts/blueprint/blueprint.py inventory`. Companion to
> [foundation-architecture.md](foundation-architecture.md). Version 0.1.0-proposed, 2026-12-16, on
> baseline `5f2a03e`.

**Classification:** ENGINEERING (secondary: ARCHITECTURE GOVERNANCE) · **Release relationship:** Release
1.0 Foundation, Release 2.0 boundary · **Requirements:** the eight AMENDMENT REQUIRED requirements
(section 7) and the requirements of each decision's features (section 3) · **Implementation:** not
authorized · **DEC-24:** not approved; recorded only by the Owner.

---

## 1. The resolution in one page

**Configuration (DEC-03, DEC-08).** One household config entry without subentries, and **two**
configuration Stores, not three. `htbw.household` holds everything the household commissions and
recovery may restore, including a private Person partition. `htbw.trust` holds everything that grants
access, which recovery never restores. The challenge to the three-Store design found one real lifecycle
boundary, configuration against authority. A separate People file added cross-store references
(Person requirements to Places, messaging preferences to surfaces) and gave no lifecycle benefit. The
OWNER ACCEPTED recovery Store keeps its key.

**Consistency.** Home Assistant replaces one file atomically and offers no transaction across files
(NF-1, NF-13), so none is assumed. Every operation commits with one verified write to its owning Store.
Follow-ups travel inside that write and resume after a restart. References are checked when read and
fail closed. Reconciliation never creates authority (CR-1 to CR-9).

**Corruption.** A missing file and a corrupt file look the same through the supported API (NF-18). An
initialization marker in the entry tells first run from loss. A marked Store that loads as nothing is
never treated as a fresh install: Core writes nothing, fails closed and offers governed recovery through
Repairs. Home Assistant's own `.corrupt` copy is never read or touched (C1 to C10).

**Recovery (DEC-05).** The accepted P-09 machinery extends to every configuration record. Its triggers
become native-object deletion, Store loss and incomplete operations, because subentries disappear.
Configuration recovery is not authorization recovery: grants, consent, credentials, voice authorization
and User privileges are never restored.

**Removal (DEC-04).** Configuration and recovery evidence are deleted. Trust records and history follow
the household's recorded choice. Archives are never silently deleted. App and appliance data are deleted
only on the household's explicit request. The default when no choice was recorded is the Owner's
decision.

**Explainability (DEC-09).** Records are captured locally and archived as sealed, verified segments. Home
control never waits for an explanation. Extended Intelligence never runs without a captured record.
The Owner chooses the rule for identity-sensitive actions and private disclosure. Seven numeric targets
are left to the Owner, none invented.

**Extended Intelligence (DEC-10) and automation (DEC-12).** IF-11 gains a handshake, knowledge-source
classes, revocation acknowledgement and capture before disclosure; the appliance never touches Core
storage. Ten automation outputs are catalogued; Person and identity outputs are withheld, because Home
Assistant cannot limit an entity to authorized users.

**What the Owner decides:** the seven approval statements in section 3, three explicit choices inside
them (marked `[ ... ]`), and then DEC-24.

## 2. Decision summary

<!-- generated:pkg_summary -->
| Decision | Group | Title | Proposed change | Owner choice inside | Status |
|---|---|---|---|---|---|
| DEC-03 | A | Core configuration persistence and cross-store consistency | Two configuration Stores instead of subentries or three Stores: htbw.household with a private Person partition, and htbw.trust; the recovery Store keeps its key. A consistency contract (CR-1 to CR-9) and a corruption protocol (C1 to C10). | no | **PROPOSED** |
| DEC-08 | A | People boundary: Person configuration in htbw.household, authority in htbw.trust | Twelve People items assigned (people_boundary): configuration in the Person partition of htbw.household; consent, associations, delegated access and Voiceprint associations in htbw.trust; identity evidence in Explainability; Voiceprints in App storage; native Person and User untouched. | no | **PROPOSED** |
| DEC-04 | A | Removal semantics for the whole Foundation | An eight-row removal matrix (RM-1 to RM-8); an explicit household choice before removal; a default for removal without a choice; persistent notification of residual data. | yes | **PROPOSED** |
| DEC-05 | A | Recovery scope: every configuration store, never trust | Recovery for every configuration record kind (Places, Merged Places, People), triggered by native-object deletion, Store loss and incomplete operations; whole-configuration restore after corruption; an explicit list of what is never restored. | no | **PROPOSED** |
| DEC-09 | B | Explainability storage responsibility split | Local working store plus sealed archive segments; a durability model (A to P); an archival protocol; a failure policy for six action classes; seven numeric targets left to the Owner. | yes | **PROPOSED** |
| DEC-10 | B | IF-11 Extended Intelligence interface as a Release 1.0 deliverable | Twelve IF-11 topics reviewed, with additions: handshake, request identifier, identity band, authorization reference, versioned field allowlist, knowledge-source classes, cancellation, health probe, revocation acknowledgement, capture before disclosure, native pairing. Eight Release 1.0 contracts. | no | **PROPOSED** |
| DEC-12 | B | Automation outputs, projection devices and Delivery Surface declarations | A ten-row catalog (AC-01 to AC-10) with meaning, freshness, unknown and unavailable behaviour, authorization, Explainability, Gold rules and lifecycle; Person outputs and identity status withheld. | no | **PROPOSED** |
| DEC-24 | C | Approve the Foundation architecture as the design basis for implementation | Approve the integrated Foundation (Groups A and B) as the design basis. | no | **PROPOSED** |
<!-- /generated:pkg_summary -->

## 3. Owner decisions (fields A to O)

Each approval statement is text the Owner may make, amend or refuse; none is recorded here.

<!-- generated:pkg_decisions -->
### DEC-03 — Core configuration persistence and cross-store consistency (Group A, PROPOSED)

- **A. Title:** Core configuration persistence and cross-store consistency
- **B. Governing requirements:** 354 active requirements of CAP-112 (Native Integration configuration consolidation (one household gear; no Room rows)), CAP-003 (Room Configuration (Physical Place commissioning)), CAP-004 (Merged Places), CAP-006 (Household vocabulary (contextual vocabulary groups)), CAP-007 (Room Interaction functions and defaults), CAP-008 (Room Environment (projection of commissioned environmental sources; environmental authority)), CAP-012 (Home identity and Home-owned resource associations (Home mailbox and calendar)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')), CAP-025 (Delegated Access Grants (proxy)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)); amended: BW-REQ-1825, BW-REQ-1827, BW-REQ-0143, BW-REQ-1836; ledger: DL-151, DL-162, DL-179
- **C. Current approved architecture:** Accepted ledger: Room and Merged Room configuration in config subentries (DL-151, DL-162, #162 B); Merged Place recovery after subentry deletion (DL-179, OWNER ACCEPTED P-09). Proposed at 5f2a03e: three Stores (htbw.household, htbw.people, htbw.trust).
- **D. Proposed change:** Two configuration Stores instead of subentries or three Stores: htbw.household with a private Person partition, and htbw.trust; the recovery Store keeps its key. A consistency contract (CR-1 to CR-9) and a corruption protocol (C1 to C10).
- **E. Native mechanism and Native-First assessment:** Config entry, Store helper and Repairs (NF-1 to NF-5, NF-13, NF-16, NF-18). Home Assistant's own registries persist through the same Store helper. Native-first: config entry plus the supported Store helper; no subentries because NF-4 makes them visible rows; no private storage-file access. Not a deviation.
- **F. Alternatives:**
  - A. Keep Room and Merged Room config subentries: Supported, but each subentry is a separately added, changed and removed row on the entry page (NF-4): it fails the one-gear target, keeps a second Room workflow, and has no home for People.
  - B. Everything in config entry options: Every edit rewrites core.config_entries and reloads the entry; no migration; no lifecycle partition.
  - C. One Store for configuration and trust: Recovery would filter authority from a mixed file; trust failure would block configuration.
  - D. Three Stores: htbw.household, htbw.people, htbw.trust (5f2a03e): Workable, but adds cross-store references and a second commit and corruption path with no lifecycle difference (store_alternatives).
  - D2. Two Stores: htbw.household with a private Person partition, and htbw.trust: Recommended: the fewest files that keep the one lifecycle boundary that matters, configuration (recoverable) against authority (never recovered).
  - E. One Store per Place or Person record: Many files; Merge membership and Person-to-Place references would span files.
- **G. Recommendation:** D2. One household config entry (no subentries) for installation and provider-connection settings, with a household-level reconfigure step. Configuration in htbw.household (private=True: Home, Places, Merged Places, vocabulary, commissioning, Room Interaction, environmental authority, Delivery Surface declarations and the Person partition); authority in htbw.trust (private=True). Recovery evidence stays in the OWNER ACCEPTED Store htbw.merged_place_recovery, with its schema versioned forward. Every Store uses atomic_writes=True, a schema version with a migrate function, a generation counter and an initialization marker in the entry. Consistency follows CR-1 to CR-9: one owner per fact, one verified commit per operation, pending follow-ups in the committed write, references checked when read, no cross-store transaction. Corruption follows C1 to C10: a marked Store that loads as None is never treated as a fresh install; Core writes nothing, raises ConfigEntryError and offers governed recovery through Repairs; Home Assistant's .corrupt copy is never read or touched.
- **H. Trade-offs:** A corrupt htbw.household stops Places and People together (recovered from evidence); configuration leaves the native Integration page, so the panel is the only editing surface; existing subentries need the clean baseline (DEC-16); P-09's subentry trigger is replaced and must be re-accepted at runtime.
- **I. Failure and removal:** C1 to C10. A marked Store that loads as None: ConfigEntryError for htbw.household, fail closed for htbw.trust, protected changes blocked for the recovery Store; nothing initialized empty; Repairs offers governed recovery. Write failure: not acknowledged, read-only until a verified write. Security: htbw.household, htbw.trust and the recovery Store use private=True; diagnostics redact the Person partition; recovery never restores trust.
- **J. Release 1.0:** Unblocks WP-13A (Store layer), then WP-13 (Places move) and People (WP-20, WP-21).
- **K. Release 2.0:** IF-11 pairing in the entry; source-scope associations in htbw.trust; no Release 2.0 data in configuration. Release 3.0: A new responsibility adds its own Store with a declared lifecycle, recovery class and removal class.
- **L. Gold/Platinum:** reconfiguration-flow by a household reconfigure step (NF-5); repair-issues for C2 to C9; diagnostics with redaction; runtime-data, unique-config-entry and config-entry-unloading unchanged.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-03 option D2: one household config entry without subentries; configuration in htbw.household with a private Person partition; authority in htbw.trust; recovery evidence in htbw.merged_place_recovery with its schema versioned forward; the consistency contract CR-1 to CR-9; and the corruption protocol C1 to C10. I approve the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and the subentry-deletion trigger) and the Room Configuration contract paragraph, as listed in the amendment table. I confirm that Store placement is a Native-First assessment (a supported helper), not a DL-175 deviation. I understand that the P-09 acceptance continues for the current implementation and that the adapted recovery trigger needs my runtime acceptance after implementation."
- **N. Required implementation tests:** C1 to C10 load and write classification; CR-1 to CR-9 per operation OP-01 to OP-11; Restart between commit and follow-up; Migration per schema version; Diagnostics redaction of the Person partition; Owner HA-DEV check: one gear, no Room rows.
- **O. Open assumptions:** Whether a second Store instance reads from disk or from Home Assistant's storage cache, which limits read-back verification (test in WP-13A); Whether an OSError from async_load arrives wrapped in HomeAssistantError (NF-18; test in WP-13A); Whether Repairs fix flows run while the entry is in SETUP_ERROR (test in WP-13A; C2 depends on it).

### DEC-08 — People boundary: Person configuration in htbw.household, authority in htbw.trust (Group A, PROPOSED)

- **A. Title:** People boundary: Person configuration in htbw.household, authority in htbw.trust
- **B. Governing requirements:** 104 active requirements of CAP-020 (People: native Person discovery and Add Person (Slice 3)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')); ledger: DL-151
- **C. Current approved architecture:** No accepted People persistence (DL-151 places Person configuration in config entries or subentries). Proposed at 5f2a03e: htbw.people holding configuration and external associations.
- **D. Proposed change:** Twelve People items assigned (people_boundary): configuration in the Person partition of htbw.household; consent, associations, delegated access and Voiceprint associations in htbw.trust; identity evidence in Explainability; Voiceprints in App storage; native Person and User untouched.
- **E. Native mechanism and Native-First assessment:** Person and User by reference; Store helper. Native Person and User remain authoritative and are never copied or written. Not a deviation.
- **F. Alternatives:**
  - Person partition of htbw.household plus htbw.trust: Recommended: no duplicate authority; erasure is one commit plus idempotent follow-ups.
  - htbw.people holding configuration and associations (5f2a03e): Associations would be recovered with configuration, restoring access the household may have revoked.
  - Person config subentries: Rejected: visible per-Person rows.
- **G. Recommendation:** Assign every People item as in the People boundary table: Person Setup, preferences, messaging preferences and Person Environmental Requirements in the private Person partition of htbw.household; consent, external-resource associations, General Questions authorization, delegated access and Voiceprint associations in htbw.trust; Identity Assertions in htbw.identity, referenced by Explainability; Voiceprints in the App; native Person and User read by reference and never written by Core.
- **H. Trade-offs:** Person erasure spans three Stores through OP-06.
- **I. Failure and removal:** As DEC-03; trust failure fails People authorization closed while configuration continues. Security: private=True; self-service fields limited to the Person; proxy fails closed; redaction.
- **J. Release 1.0:** Required before WP-20 and WP-21.
- **K. Release 2.0:** Source-scope associations in htbw.trust feed IF-11 authorization. Release 3.0: n/a
- **L. Gold/Platinum:** No entity rule applies until DEC-20.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-08: the People boundary table, with Person configuration in the private Person partition of htbw.household and every access-granting record in htbw.trust, never recovered; and the amendment of DL-151's Person placement row."
- **N. Required implementation tests:** Person erasure removes partition entry, evidence and trust records (OP-06); Self-service write limits; Proxy fails closed; Diagnostics redaction.
- **O. Open assumptions:** DEC-20 Person-scoped entities.

### DEC-04 — Removal semantics for the whole Foundation (Group A, PROPOSED)

- **A. Title:** Removal semantics for the whole Foundation
- **B. Governing requirements:** 51 active requirements of CAP-131 (Integration removal contract), CAP-130 (Data portability and erasure); ledger: no ledger entry amended
- **C. Current approved architecture:** Accepted: DL-45 parent removal, DL-92 (entry removal is not governed-record deletion), DL-47 retention, DL-136 erasure. Proposed at 5f2a03e: delete configuration, retain trust and records.
- **D. Proposed change:** An eight-row removal matrix (RM-1 to RM-8); an explicit household choice before removal; a default for removal without a choice; persistent notification of residual data.
- **E. Native mechanism and Native-First assessment:** async_remove_entry, Store.async_remove, entry-scoped device and entity cleanup, recorder.purge_entities (NF-15), persistent notification (NF-17). Native removal flow and cleanup; the pre-removal choice is a panel step because the native removal dialog has no options. Not a deviation.
- **F. Alternatives:**
  - Remove everything Core ever wrote: Contradicts DL-92 and DL-47; cannot reach backups or App and appliance data.
  - Matrix with household choice; default keep, inert and notified: Recommended: follows accepted DL-92 when no choice was made and never overrides a recorded erase choice.
  - Matrix with household choice; default erase: Honours removal intent most strongly but is irreversible and contradicts DL-92 unless amended.
  - Remove nothing: Leaves Core configuration and devices behind.
- **G. Recommendation:** Adopt the removal matrix: configuration, recovery evidence and Core's entities, devices, Repairs and labels are deleted; trust, governed records and Explainability history follow the household's recorded choice (keep or erase); Connected Storage archives are never silently deleted; App and appliance data are deleted only on an explicit household request. Without a recorded choice, keep RM-4 and RM-5 inert and post a persistent notification saying what remains and how to erase it. Never re-apply anything on reinstall.
- **H. Trade-offs:** Removal through the native page alone keeps history; the household must read the notification.
- **I. Failure and removal:** A failed deletion is named in the notification and never re-applied. Security: Retained trust records are inert; nothing is granted from them.
- **J. Release 1.0:** Required for CAP-131.
- **K. Release 2.0:** Pairing deleted; appliance data separately owned. Release 3.0: Each new Store declares its removal row.
- **L. Gold/Platinum:** docs-removal-instructions must describe every row.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-04: the removal matrix RM-1 to RM-8, the pre-removal household choice, and [keep inert with notification | erase] as the default when no choice was recorded."
- **N. Required implementation tests:** Removal with each household choice and with none; Reinstall resurrects nothing; Native objects survive; Notification names residual data; Purge called only with Core entity_ids.
- **O. Open assumptions:** Whether recorder.purge_entities also removes long-term statistics (RM-3); The persistent_notification.async_create signature (NF-17); OD-36 Preservation Holds.

### DEC-05 — Recovery scope: every configuration store, never trust (Group A, PROPOSED)

- **A. Title:** Recovery scope: every configuration store, never trust
- **B. Governing requirements:** 7 active requirements of CAP-009 (Configuration Recovery: Merged Places (P-09)), CAP-010 (Configuration Recovery: individual Places); ledger: no ledger entry amended
- **C. Current approved architecture:** OWNER ACCEPTED P-09 (DL-179): recovery of Merged Places after subentry deletion; individual Places unprotected (GAP-09).
- **D. Proposed change:** Recovery for every configuration record kind (Places, Merged Places, People), triggered by native-object deletion, Store loss and incomplete operations; whole-configuration restore after corruption; an explicit list of what is never restored.
- **E. Native mechanism and Native-First assessment:** Store helper; Repairs fix flows. Repairs fix flows and the Store helper. Not a deviation.
- **F. Alternatives:**
  - Merged Places only (today): Leaves Places and People unprotected; the subentry trigger disappears with DEC-03.
  - Every configuration record kind, never trust: Recommended.
  - Include htbw.trust: Rejected: configuration recovery is not authorization recovery.
- **G. Recommendation:** Extend the OWNER ACCEPTED Configuration Recovery Foundation to every record in htbw.household, keeping M-1 to M-4 semantics (snapshot, fingerprint, Repairs, explicit Restore or Remove permanently, validation, verification). Triggers: native Area or Person deletion, Store loss (C2), incomplete operations. Never restore revoked permissions, consent, credentials, provider access, voice authorization, delegated access or native User privileges.
- **H. Trade-offs:** Evidence grows with records; bounded history stays at 20 events (M-3, technical debt).
- **I. Failure and removal:** No partial restore; Repairs keeps the case; evidence is never discarded by ignoring an issue. Security: Trust excluded; Person evidence erased with the Person.
- **J. Release 1.0:** Closes GAP-09.
- **K. Release 2.0:** n/a Release 3.0: New record kinds opt in by declaration.
- **L. Gold/Platinum:** repair-issues evidence for each subject.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-05: configuration recovery for Places, Merged Places and People as in the recovery table, keeping DL-179 M-1 to M-4, with the subentry trigger replaced; recovery never restores the listed authorization items. P-09 remains accepted for the current implementation until I accept the adapted behaviour at runtime."
- **N. Required implementation tests:** P-09 tests unchanged and passing; Restore and Remove permanently per subject; Whole-configuration restore after C2; Trust never restored; Evidence generation consistency (question N).
- **O. Open assumptions:** Whether Repairs fix flows run while the entry is in SETUP_ERROR (test in WP-13A; C2 depends on it); Whether Core can recreate a native Person through a supported Core API (People recovery assumes it cannot).

### DEC-09 — Explainability storage responsibility split (Group B, PROPOSED)

- **A. Title:** Explainability storage responsibility split
- **B. Governing requirements:** 92 active requirements of CAP-090 (Decision Trace capture (write-time assembly, correlation, Room normalization)), CAP-091 (Explainability Record repository (SQLite in Connected Storage)), CAP-092 (Explanation presentation through Assist and governed historical retrieval), CAP-093 (Evidence Packages); amended: BW-REQ-1586, BW-REQ-1587, BW-REQ-1596, BW-REQ-1685; ledger: DL-129
- **C. Current approved architecture:** Accepted: DL-129 (Decision Trace in Connected Storage; outage never stops a decision; honest gaps), DL-137 (one SQLite repository).
- **D. Proposed change:** Local working store plus sealed archive segments; a durability model (A to P); an archival protocol; a failure policy for six action classes; seven numeric targets left to the Owner.
- **E. Native mechanism and Native-First assessment:** No native mechanism holds governed explanation records (DL-129 verified); backup hooks (NF-9); network storage mounts (DL-44). No native mechanism holds governed explanation records (DL-129 verified); backup hooks (NF-9) are native; the archive uses the Connected Storage foundation. Not a deviation beyond the accepted DL-42 extension.
- **F. Alternatives:**
  - (a) SQLite on the share, single writer, rollback journal: Matches DL-137 but depends on NAS locking (NF-12); unverified.
  - (b) Local working store on the host plus sealed immutable archive segments published to Connected Storage: Recommended split: no live database on a network filesystem; capture continues offline; archive in Connected Storage as DL-129 requires for durable history.
  - (c) Store-helper JSON segments on the share: No multi-record transactions; scan-only retrieval.
  - (d) Client/server database: Heaviest deviation; a new service to operate.
- **G. Recommendation:** Approve the split: one logical Explainability repository owned by Core; a bounded local single-writer working store in the configuration directory; sealed, immutable, hash-chained segments in Connected Storage, written as .partial, renamed, read back and verified before local pruning; read-only retrieval; backup hooks that seal and checkpoint. Apply the failure policy (CONTINUE for home control, messaging and evaluations; STOP SAFELY for Extended Intelligence without local capture; the Owner's choice for identity-sensitive actions and private disclosure). Keep SQLite (DL-137) unless the evaluation fails. The Owner sets the numeric targets after the evaluation.
- **H. Trade-offs:** Retrieval spans two places; the working window is in Home Assistant backups and must be bounded; host loss before archival loses unarchived records (recorded as a gap).
- **I. Failure and removal:** As the failure policy and durability answers C, D, H, I and J. Security: Access only through Core; encryption at rest is the NAS's (DL-44); retrieval governed by DL-130.
- **J. Release 1.0:** Unblocks WP-30 design after the evaluation.
- **K. Release 2.0:** Extended Intelligence results are recorded by reference with DL-104 correlation; the appliance never reads the repository. Release 3.0: Segment format is versioned.
- **L. Gold/Platinum:** No new entity rules; diagnostics must report working-store and export state without record content.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-09: the working-store and archive split, the durability model, the archival protocol and the failure policy with [STOP SAFELY | CONTINUE] for identity-sensitive actions and private disclosure when local capture is unavailable; the amendments to DL-129 clauses 1, 2 and 11 and DL-137 sentence 12 as listed; and the evaluation matrix. I will set the numeric targets after the evaluation."
- **N. Required implementation tests:** Evaluation matrix on the household NAS (write rate, power loss, offline); Archive protocol G to J, including duplicates and partials; Failure policy per action class; Backup and restore drill (GAP-18).
- **O. Open assumptions:** When EXCLUDE_DATABASE_FROM_BACKUP applies (NF-14), and the working store's file name must not match it; The numeric Explainability targets (owner_targets); GAP-03 evaluation result.

### DEC-10 — IF-11 Extended Intelligence interface as a Release 1.0 deliverable (Group B, PROPOSED)

- **A. Title:** IF-11 Extended Intelligence interface as a Release 1.0 deliverable
- **B. Governing requirements:** 8 active requirements of CAP-162 (Core-side Extended Intelligence boundary: versioned IF-11 contract, authorization, governed context, correlation, unavailable handling), CAP-160 (Extended Intelligence request/answer through a versioned interface); ledger: no ledger entry amended
- **C. Current approved architecture:** Proposed IF-11 (master-architecture.md section 18), not approved.
- **D. Proposed change:** Twelve IF-11 topics reviewed, with additions: handshake, request identifier, identity band, authorization reference, versioned field allowlist, knowledge-source classes, cancellation, health probe, revocation acknowledgement, capture before disclosure, native pairing. Eight Release 1.0 contracts.
- **E. Native mechanism and Native-First assessment:** Assist and conversation agent as the entry point; injected aiohttp session. Assist and the conversation agent as the entry point; zeroconf discovery and a config flow for pairing; the injected aiohttp session. Not a deviation.
- **F. Alternatives:**
  - Define IF-11 now, implement the appliance in Release 2.0: Recommended.
  - Defer the interface to Release 2.0: Rejected: Release 2.0 would redesign Core authorization and Explainability.
- **G. Recommendation:** Approve IF-11 as a Release 1.0 deliverable with the twelve-topic additions and the eight Release 1.0 contracts, tested against a stub appliance. The appliance never reads Core storage or the archive; it asks for evidence through an authorized request. The coding AI appliance gets no pairing or household data unless the Owner authorizes a specific governed source.
- **H. Trade-offs:** A contract without a consumer until Release 2.0; contract tests use a stub appliance.
- **I. Failure and removal:** Typed unavailable, refused, insufficient_knowledge, timeout. Security: No unrestricted access between Core and the appliance; least data.
- **J. Release 1.0:** Core-side boundary only.
- **K. Release 2.0:** Appliance implements the contract. Release 3.0: Major-version negotiation rule.
- **L. Gold/Platinum:** inject-websession and async-dependency apply to the client.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-10: IF-11 with the additions in the IF-11 review table and the eight Release 1.0 contracts, and the coding AI appliance boundary as stated."
- **N. Required implementation tests:** Stub-appliance contract tests for every IF-11 message; Revocation with and without acknowledgement; STOP SAFELY without local capture; Late result discarded.
- **O. Open assumptions:** DEC-02 timeout value; OD-100 Room-scoped authorization; GAP-05 coding AI appliance record.

### DEC-12 — Automation outputs, projection devices and Delivery Surface declarations (Group B, PROPOSED)

- **A. Title:** Automation outputs, projection devices and Delivery Surface declarations
- **B. Governing requirements:** 112 active requirements of CAP-122 (Home Assistant automation interfaces (entities, events, actions)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)), CAP-081 (Communication and delivery lifecycle (the directive's 'messaging')); ledger: no ledger entry amended
- **C. Current approved architecture:** Repairs only (P-09); proposed catalog rule at 5f2a03e.
- **D. Proposed change:** A ten-row catalog (AC-01 to AC-10) with meaning, freshness, unknown and unavailable behaviour, authorization, Explainability, Gold rules and lifecycle; Person outputs and identity status withheld.
- **E. Native mechanism and Native-First assessment:** sensor, binary_sensor and event entities; actions in async_setup; DeviceEntryType.SERVICE devices; supported_features of notify and assist_satellite (NF-6 to NF-11). sensor, binary_sensor and event entities, actions in async_setup, service devices, unrecorded attributes. Not a deviation.
- **F. Alternatives:**
  - Expose every internal fact as an entity: Rejected by DL-61 and privacy.
  - Catalog rule plus native shapes: entities for durable state, event entities for momentary signals, actions for commands, devices to anchor them: Recommended.
  - Custom bus events only: Rejected: not discoverable in the automation editor; no entity lifecycle.
- **G. Recommendation:** Approve the catalog: Room Environmental Status and completeness on Place service devices, Asset At Risk on Asset Devices (meaning pending OD-98), a Communication outcome event entity, operational readiness diagnostics, the htbw.send_communication action and Repairs. No Person environmental entity until DEC-20, and no identity entity, because Home Assistant cannot limit entity visibility to authorized users.
- **H. Trade-offs:** Place service devices add device rows; justified only where a Place exposes outputs.
- **I. Failure and removal:** Entities unavailable, never stale, when their owner is not loaded. Security: No Person-scoped entity without DEC-20.
- **J. Release 1.0:** Required for WP-41 and WP-50.
- **K. Release 2.0:** Extended Intelligence outputs follow the same rule. Release 3.0: Catalog entries are versioned by unique_id stability.
- **L. Gold/Platinum:** Ends the EXEMPT status of devices, dynamic-devices, stale-devices, entity-* and icon-translations, action rules: each needs real evidence (section 21).
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-12: the automation catalog AC-01 to AC-10, the device anchoring, the event entity for outcomes and the withholding of AC-03 and AC-05."
- **N. Required implementation tests:** Per-entity Quality Scale evidence; Unavailable, never stale, when Core is unloaded; Unrecorded attributes not in Recorder; Action typed errors; Owner HA-DEV check of each output in the automation editor.
- **O. Open assumptions:** OD-98 At Risk meaning; DEC-20 Person entities.

### DEC-24 — Approve the Foundation architecture as the design basis for implementation (Group C, PROPOSED)

- **A. Title:** Approve the Foundation architecture as the design basis for implementation
- **B. Governing requirements:** 105 active requirements of CAP-013 (Foundation object model and stable identity), CAP-140 (Gold quality gate evidence (Platinum north star)); ledger: no ledger entry amended
- **C. Current approved architecture:** No Foundation architecture approval.
- **D. Proposed change:** Approve the integrated Foundation (Groups A and B) as the design basis.
- **E. Native mechanism and Native-First assessment:** All of the above. Aggregate of the decisions above.
- **F. Alternatives:**
  - Approve as recommended: Recommended once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided.
  - Approve with amendments: Each amendment is applied to foundation.json and re-validated.
  - Reject: Foundational implementation stays paused.
- **G. Recommendation:** Approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md and foundation.json) once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided, including the choices in X-1 to X-3; then finalize the development sequence, starting with WP-13A.
- **H. Trade-offs:** None beyond the individual decisions.
- **I. Failure and removal:** n/a Security: n/a
- **J. Release 1.0:** Releases the proposed sequence for authorization.
- **K. Release 2.0:** Confirms the Release 2.0 boundary. Release 3.0: Confirms the extension rules.
- **L. Gold/Platinum:** n/a
- **M. Exact approval statement (for the Owner to make or amend):** "I approve the Foundation architecture as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 as the design basis for implementation. The decision is recorded in the ledger by the Owner."
- **N. Required implementation tests:** blueprint.py validate --strict; Owner review of this package.
- **O. Open assumptions:** X-1 to X-5.
<!-- /generated:pkg_decisions -->

## 4. Group A: configuration, consistency, corruption, removal, recovery, People

### 4.1 Store boundaries

<!-- generated:pkg_stores -->
| Store | Owner | Holds | Why this boundary | File mode | Recovery | Removal |
|---|---|---|---|---|---|---|
| Household config entry | FR-02 | Installation settings, provider-connection settings (Connected Storage root, Voice Evidence App connection, IF-11 pairing in Release 2.0) and one initialization marker per Store. | Native lifecycle object; every update rewrites core.config_entries and fires the update listener, so it holds only rarely changed settings. | Home Assistant core file | Not by Core (Home Assistant backup) | Deleted by Home Assistant |
| htbw.household | FR-02 (partitions FR-03, FR-04) | Home identity, Places, Merged Places, vocabulary, commissioning state, Room Interaction, environmental authority, Delivery Surface declarations, and the Person partition: Person Setup, preferences, messaging preferences, Person Environmental Requirements. A generation counter and the pending-operations list. | All configuration the household commissions and recovery may restore. One file means one commit for any configuration change, including the Person-to-Place and Person-to-surface references. | private=True (contains Person data) | Yes: every record kind (DEC-05) | Deleted (RM-1) |
| htbw.trust | FR-08 | Consent, grants and roles beyond native admin, General Questions authorization, external-resource authorizations, Voiceprint associations, delegated access, private-delivery and escalation policy, Preservation Holds. Governed record with history (DL-92). | Authority that recovery must never restore, that must be audited with history, and whose failure must fail closed without stopping home control. | private=True | Never | Household removal choice (RM-4) |
| htbw.merged_place_recovery (key unchanged) | FR-14 | Recovery evidence for every recoverable configuration record, the household generation it reflects, open recovery cases and the bounded event history (M-3). | DL-179 M-2 forbids evidence inside what it protects; the evidence must survive loss of htbw.household. The OWNER ACCEPTED key is kept and its schema is versioned forward rather than replaced. | private=True (now holds Person snapshots) | Is the recovery source | Deleted (RM-2) |
| htbw.truth, htbw.identity, htbw.stewardship, htbw.communication | FR-05, FR-07, FR-06/FR-13, FR-09 | Governed operational records with history (DL-92), unchanged by this resolution. | Operational state, not configuration; one Store per owning responsibility. | private=True where Person data is held | Never (records, not configuration) | Household removal choice (RM-5) |
| Explainability working store and archive | FR-11, FR-15 | Explainability Records: local single-writer working store; sealed segments in Connected Storage (DEC-09). | Different engine, write pattern and durability model from configuration. | Host file mode; NAS protection for the archive (DL-44) | Never restored; gaps recorded (DL-129 clause 11) | RM-5 and RM-6 |
| Native registries | Home Assistant | Areas, Floors, Persons, Users, devices, entities, labels. | Core references native objects by identifier and never copies them. | Home Assistant | Never by Core | Never removed by Core except Core's own devices, entities and labels |

**Rejected storage alternatives:**

| Alternative | Assessment |
|---|---|
| Keep htbw.people as a third configuration Store (the 5f2a03e proposal) | Rejected: both files hold configuration with the same lifecycle (private, recovered, removed with the entry), yet the split creates cross-store references (Person Environmental Requirements to Places, messaging preferences to surface declarations), a second commit for every Place deletion and a second corruption path. Its one benefit, Places surviving a People-only corruption, is provided instead by recovery evidence. |
| One Store for configuration and trust | Rejected: recovery would have to filter authority out of a mixed file; a trust write failure would block configuration; consent history retention differs from configuration. |
| Trust records in the config entry | Rejected: every grant change would rewrite core.config_entries and reload the entry. |
| Recovery evidence inside htbw.household | Rejected: forbidden by DL-179 M-2; lost with the file it protects. |
| Recover from Home Assistant's .corrupt.<time> copy | Not recommended: reading it is custom private storage-file access, which needs explicit Owner approval; recovery evidence makes it unnecessary. Core never deletes or overwrites that copy. |
<!-- /generated:pkg_stores -->

### 4.2 Cross-store consistency contract

<!-- generated:pkg_consistency -->
| Rule | Name | Contract |
|---|---|---|
| CR-1 | One owner per fact | Each fact lives in exactly one Store; others hold stable identifiers, never copies. Recovery evidence is a copy marked as evidence and is never read as authority. |
| CR-2 | One commit point | A household operation commits with one verified write to its owning Store. Nothing is reported done before that write. |
| CR-3 | Evidence, authority, cleanup | Evidence protecting a destructive change exists before the commit (P-09 M-2 keeps it current after every commit); writes to other Stores follow the commit and are idempotent. |
| CR-4 | Pending follow-ups travel with the commit | A commit that needs follow-up writes lists them in pending_operations inside the same write; each follow-up removes its entry once verified; startup and reload resume the list. |
| CR-5 | References are checked when read | A reference to a missing record or native object is treated as absent, fails closed for authorization, grants nothing, and is reported by reconciliation. |
| CR-6 | Identity before the first attempt | Operation and record identifiers are minted before the first write; native objects are found by their native key (area_id, person_id, device identifiers), so a retry finds rather than duplicates. |
| CR-7 | Reconciliation never creates authority | It completes pending follow-ups, refreshes recovery evidence, removes derived data whose owner is gone and raises Repairs; it never restores configuration or trust on its own. |
| CR-8 | No cross-store transaction | The Store helper replaces one file atomically (NF-1, NF-13). No transactional Home Assistant API is assumed or built. |
| CR-9 | Native objects are never rolled back by deletion | A native object Core created before a failed commit stays, and is shown as available for setup. |

| Q | Question | Answer |
|---|---|---|
| A | Which operations touch one Store? | Every configuration edit (Place commissioning, Merge, Unmerge, Person Setup, preferences, surface declarations) writes only htbw.household. Every authorization change writes only htbw.trust. The recovery-evidence refresh that follows is CR-3 cleanup. |
| B | Which operations touch several Stores? | Only OP-03 governed deletion, OP-06 Person removal, OP-08 voice association, OP-09 restore and OP-10 integration removal, plus native-object creation before a commit (OP-01, OP-11). Each has one commit point and idempotent follow-ups. |
| C | What crosses Stores? | Identifiers only: trust to Person and Place, evidence to record, governed records to Place and Person, configuration to native objects (CR-1). |
| D | Where is the commit point? | The verified write of the owning Store. A native registry call is a precondition, never the commit. |
| E | What does a partial failure leave? | Before the commit: nothing, except a native object Core created (CR-9). After the commit: pending follow-ups that are retried, and Repairs if they keep failing. |
| F | What if Home Assistant restarts between writes? | pending_operations in the committed file resumes the follow-ups; evidence one change behind is refreshed at startup, and the change is not reported protected until then (M-2). |
| G | How are stale references handled? | Read as absent and fail closed (CR-5). Reconciliation removes derived references or raises Repairs where the household must choose, for example a Place whose native Area was deleted. |
| H | When does reconciliation run? | At startup, at reload and after a failed follow-up. It is idempotent and logs to the bounded event history. |
| I | How are duplicates prevented? | Minted identifiers, native lookup by key before creation, and the single-instance config entry. |
| J | How is retry made safe? | Every step is idempotent: the same write gives the same file; native creation is look-up-then-create; requests to the App or the appliance carry the operation identifier. |
| K | How is corruption told apart from a missing file? | The supported API cannot tell them apart: both return None (NF-18). The entry's initialization marker decides: no marker means first run; a marker means loss, never first run. Home Assistant's own repair issue and .corrupt copy show corruption; Core does not read that copy. |
| L | What if a Store is unreadable? | htbw.household: ConfigEntryNotReady, retried by Home Assistant (NF-16). htbw.trust: the entry loads and every trust-dependent function fails closed until a reload reads it. A newer stored version: ConfigEntryError, never overwritten. |
| M | What if a Store is unwritable? | The change is not acknowledged, memory returns to the last verified state, Core stops writing that Store until a verified write succeeds, and a Repairs issue explains it. |
| N | How does recovery evidence stay consistent? | Evidence records the household generation it reflects. Household ahead: refresh. Evidence ahead: htbw.household was replaced or rolled back, so Core stops writing it and asks the household (restore from evidence, or accept the current file). |

| ID | Operation | Stores | Commit point | Follow-up | Partial failure |
|---|---|---|---|---|---|
| OP-01 | Commission or edit a Place, creating a native Area when asked | Area registry, then htbw.household | htbw.household write | Evidence refresh | Area created but commit failed: the Area stays as No BehavesWell Setup Yet; retry finds it by name. |
| OP-02 | Merge or Unmerge | htbw.household | htbw.household write (membership and distribution in one write) | Evidence refresh | Nothing changed before the commit; Merge/Unmerge preservation and re-merge reconstruction keep their accepted behaviour. |
| OP-03 | Governed Place or Merged Place deletion | htbw.household, recovery Store | htbw.household write with pending evidence release | Release evidence; remove Place service device | Evidence kept until released; device removal retried. |
| OP-04 | Native Area deleted outside BehavesWell | htbw.household | htbw.household write marking the Place native-object-missing | Repairs issue | Configuration is never deleted by this path; the household chooses Reattach or Remove permanently. |
| OP-05 | Person Setup or preference edit | htbw.household | htbw.household write | Evidence refresh | Not acknowledged; memory rolled back. |
| OP-06 | Person removal with erasure | htbw.household, htbw.trust, recovery Store, App | htbw.household write removing the Person partition entry, with pending follow-ups | Revoke trust records; erase that Person's evidence; send the App deletion request if chosen | Trust records referring to the removed Person grant nothing (CR-5) while revocation is pending. |
| OP-07 | Consent or grant change | htbw.trust | htbw.trust write | None | Not acknowledged; the previous authority stands (fail closed for new grants). |
| OP-08 | Voice enrollment association | App, then htbw.trust | htbw.trust write of the Core-minted voice subject identifier | Reconciliation reports App Voiceprints with no association | An App Voiceprint without an association is never used for recognition. |
| OP-09 | Restore from recovery evidence | recovery Store, htbw.household | htbw.household write after validation and household authorization | Verify against the snapshot; close the case | No partial restore; the case and its evidence stay. |
| OP-10 | Integration removal | All Core Stores | Home Assistant removes the entry | async_remove_entry applies the removal matrix and the household's recorded choice | A failed file removal is reported in a persistent notification; never re-applied on reinstall. |
| OP-11 | Asset Record with Asset Device | htbw.stewardship, device registry | htbw.stewardship write | Device get-or-create by identifiers | Device creation is idempotent; an orphan Core device is removed by reconciliation. |
<!-- /generated:pkg_consistency -->

### 4.3 Corruption and failure response

Safeguards: never initialize empty over unreadable data; never overwrite surviving evidence; never treat
loss as a fresh install; preserve recovery evidence; raise Repairs; require governed recovery before
unsafe writes resume; never touch native objects; no private storage-file access.

<!-- generated:pkg_corruption -->
| ID | Condition | Response | Writes | Repairs | Recovery |
|---|---|---|---|---|---|
| C1 | No marker; load returns None | First run: initialize, verified write, then set the marker. | Initial file only | None | n/a |
| C2 | htbw.household has a marker; load returns None (missing or corrupt) | ConfigEntryError with a translated reason (NF-16); nothing written; never treated as a fresh install; native objects untouched. | None | Fixable issue: Restore configuration from recovery evidence; or, explicitly, start with empty configuration and keep Home Assistant's .corrupt copy. | OP-09 for every record, then reload the entry. |
| C3 | htbw.trust has a marker; load returns None | Entry loads; every trust-dependent function fails closed; home control continues. | None to htbw.trust | Fixable issue: re-establish trust records. Nothing is restored; the household grants again. | Never from evidence (configuration recovery is not authorization recovery). |
| C4 | Recovery Store has a marker; load returns None | Configuration continues; destructive governed changes are blocked because they would be unprotected. | None | Fixable issue: acknowledge the loss of open recovery cases, then rebuild evidence from current configuration. | Rebuild after acknowledgement. |
| C5 | A governed-record Store has a marker; load returns None | That responsibility fails closed; others continue; an Explainability gap is recorded. | None | Fixable issue: start that record set afresh after acknowledgement. | Never fabricated. |
| C6 | Read error that is not corruption | htbw.household: ConfigEntryNotReady (retried). Other Stores: that function unavailable until reload. | None | After repeated failure | Automatic retry |
| C7 | Stored version newer than the code (UnsupportedStorageVersionError) | ConfigEntryError; never overwritten. | None | Issue: install a compatible BehavesWell version | Upgrade |
| C8 | Migration fails | ConfigEntryError; the stored file is left as it was. | None | Issue with the failing version | Fixed release |
| C9 | Write fails or read-back differs | Change not acknowledged; memory returns to the last verified state; no further writes to that Store until a verified write succeeds. | Blocked | Issue explaining the unsaved change | Next verified write |
| C10 | Explainability working store unreadable | Capture unavailable; the failure policy applies; Core's own file is set aside unchanged. | None to the old file | Fixable issue: start a new working store after acknowledgement; a gap record follows (DL-129 clause 11). | New working store |
<!-- /generated:pkg_corruption -->

### 4.4 Removal matrix

<!-- generated:pkg_removal -->
| ID | Category | Owner | Physical storage | Removal | Retention authority | Notice or consent | Cleanup | Verification | Residual data |
|---|---|---|---|---|---|---|---|---|---|
| RM-1 | Active configuration | Core (FR-02) | Household config entry; htbw.household | Deleted at removal | None: configuration has no retention | Prepare-to-remove summary in the panel; docs-removal-instructions | Home Assistant deletes the entry; async_remove_entry calls Store.async_remove | Removal test: files gone, native objects intact; reinstall test: nothing resurrected | Home Assistant backups (NF-14) |
| RM-2 | Recovery evidence | Core (FR-14) | htbw.merged_place_recovery | Deleted at removal | None: its purpose ends with the configuration, and it holds Person snapshots | As RM-1 | Store.async_remove in async_remove_entry | As RM-1 | Home Assistant backups |
| RM-3 | Operational entities | Core (FR-12, FR-16) | Device and entity registries; Repairs; labels Core created | Home Assistant removes the entry's devices and entities; Core deletes its Repairs issues and the labels it created that nothing else uses | Recorder keeps past states under its own purge settings | Summary states that entity history stays unless purged | Optional household choice before removal: recorder.purge_entities for Core entities (NF-15) | Registry assertions; purge called with Core entity_ids only | Recorder history if not purged; long-term statistics (to verify) |
| RM-4 | Trust records | Core (FR-08) | htbw.trust | Household choice: keep (inert, nothing granted from it) or erase | DL-92 and DL-47 retention; Preservation Holds (OD-36, open) | Choice before removal; persistent notification after removal (NF-17) naming what remains | Store.async_remove when erase is chosen | Reinstall test: no grant, consent or association is re-applied | Home Assistant backups |
| RM-5 | Explainability history and governed records | Core (FR-11, FR-05, FR-06, FR-07, FR-09) | Local working store; htbw.truth, htbw.identity, htbw.stewardship, htbw.communication | Household choice: keep or erase | DL-47 retention; Preservation Holds (OD-36) | As RM-4 | Delete Core's own files when erase is chosen; keep archives as RM-6 | File assertions per choice | Home Assistant backups |
| RM-6 | Connected Storage archives | Core logically; household storage physically | Core namespace in Connected Storage | Never silently deleted. Erase deletes Core's segments if storage is reachable and no Preservation Hold applies | DL-47; DL-129; holds | Notification names what could not be deleted and where | Segment deletion by Core with household confirmation | Listing of Core's namespace after erase | NAS snapshots and the household's NAS backups |
| RM-7 | Separately owned App data | Voice Evidence App | App storage and the App's branch of Connected Storage | Core removal never deletes it | The App's own lifecycle | Summary says Voiceprints stay with the App | Optional household choice: Core sends an IF-07 deletion request for Core-associated Voiceprints; the App confirms | App confirmation recorded before removal | Everything not requested; App backups |
| RM-8 | Separately owned appliance data | Extended Intelligence appliance (Release 2.0) | Appliance-local | Core removal deletes the pairing, which ends access; appliance data stays | The appliance's own lifecycle | Summary says the appliance keeps its knowledge | Optional IF-11 deletion request | Pairing absent; appliance acknowledgement if requested | Appliance knowledge store |

- Native Areas, Floors, Persons, Users, labels Core did not create and other integrations' devices are never removed.
- The household's choice is recorded in htbw.household through the panel before removal and read by async_remove_entry; removing through the native Integrations page alone applies the default.
- Default without a recorded choice (Owner decision): keep RM-4 and RM-5 inert, as DL-92 requires (entry removal is not governed-record deletion), and post a persistent notification saying what remains and how to erase it. The alternative default is erase. Retention never silently overrides a recorded erase choice.
- Reinstall never re-applies configuration or trust; retained history is adopted or erased only by explicit household choice.
- Removing Core never authorizes deleting App or appliance data; only an explicit household request does.
<!-- /generated:pkg_removal -->

### 4.5 Recovery adaptation (P-09 preserved)

<!-- generated:pkg_recovery -->
| Subject | P-09 | Behaviour |
|---|---|---|
| Individual Places | EXTENDED | Trigger: the Place's native Area is deleted (OP-04) or htbw.household is lost (C2). The configuration is kept; Repairs offers Reattach to an existing Area or Remove permanently. |
| Merged Places | PRESERVED, TRIGGER ADAPTED | Snapshot, fingerprint, Repairs, Restore validation (one Floor, no other Merged Place, name available, identity free), verification and Remove permanently unchanged (M-1 to M-4). The subentry-deletion trigger disappears with subentries; triggers become member-Area deletion and Store loss. |
| People | EXTENDED | Trigger: the native Person is deleted. Core cannot recreate a native Person through a supported Core API (to verify); Repairs offers Attach to an existing Person (admin, explicit) or Remove permanently (erasure, OP-06). Trust is never carried across. |
| Snapshots | PRESERVED | Per record, refreshed after every verified commit (M-2), with the household generation; never include trust, credentials or secrets. |
| Recovery identity | PRESERVED | Stable logical identifiers minted by Core, independent of area_id and person_id. |
| Repairs | PRESERVED | Fixable issues on the Integration; ignoring or dismissing never destroys evidence; nothing happens automatically. |
| Restart | PRESERVED | Reconciliation at startup and reload (CR-7). |
| Corruption | NEW | C2 to C4: whole-configuration restore from evidence, record by record, with conflicts reported, never partial. |
| Failed writes | PRESERVED | Not acknowledged; evidence untouched; never reported as protected while stale. |
| Incomplete operations | NEW | pending_operations resumed (CR-4); unresolvable entries raise Repairs. |
| Restore | PRESERVED | Validate, explain, require household authorization, restore configuration only, verify against the snapshot, then close the case; re-evaluate authorization from current trust. |
| Permanent removal | PRESERVED | Discards the record's evidence; Person evidence is erased. |

**Never restored by configuration recovery:** revoked permissions, grants and roles; consent records; credentials, tokens and provider access (they live in native provider entries); voice authorization and Voiceprint associations; native Home Assistant User privileges (Core never writes them); delegated access; General Questions authorization.
<!-- /generated:pkg_recovery -->

### 4.6 People boundary

<!-- generated:pkg_people -->
| Item | Home | Authority | Writer | Note |
|---|---|---|---|---|
| Native Person | Native | Home Assistant person registry | Household through Home Assistant's own person API | Core stores person_id only and reads the name live. |
| Native User | Native | Home Assistant auth | Household through Home Assistant | Core reads is_admin; never writes users or privileges. |
| Person Setup | Household (Person partition) | FR-04 | Admin; the Person for self-service fields | Setup status, household role, display choices. |
| Consent | Trust | FR-08 (DL-56) | The Person, or an admin where policy allows | Governed record with history; never recovered. |
| Preferences | Household (Person partition) | FR-04 | The Person; admin | Interaction and Continuity preferences; learned Continuity records stay in htbw.truth. |
| External-resource associations | Trust | FR-08 | The Person with consent | Moved from htbw.people: an association authorizes Core to read a Person's resource, so revocation must be immediate and never recovered. Credentials stay in the provider's native entry. |
| General Questions authorization | Trust | FR-08 (DL-93, CAP-042) | Admin | Person-only scope; Room scope open (OD-100). |
| Identity evidence | Explainability | FR-07 (Identity Assertions in htbw.identity, short retention) | Core | Referenced by Explainability Records; never configuration. |
| Voiceprint associations | Trust | FR-08; Voiceprints in App storage (FR-07) | Enrollment flow (OP-08) | Core-minted voice subject identifier to Person; the App holds the Voiceprint. |
| Delegated access | Trust | FR-08 | Admin; the delegating Person | Never recovered. |
| Messaging preferences | Household (Person partition) | FR-04 | The Person | Channels, quiet hours, preferred surfaces; private-content eligibility is trust policy. |
| Person Environmental Requirements | Household (Person partition) | FR-04 | The Person; admin with consent | Sensitive: redacted in diagnostics; no entity without DEC-20. |
<!-- /generated:pkg_people -->

## 5. Group B: Explainability, Extended Intelligence, automation

### 5.1 Explainability durability (questions A to P)

<!-- generated:pkg_durability -->
| Q | Question | Answer | Owner target |
|---|---|---|---|
| A | What is authoritative? | The record committed to the local working store is authoritative from commit. A sealed, verified segment is its durable copy; Core never edits a sealed record. One logical repository (DL-137) spans both, unique by record identifier. | — |
| B | When is a record durable? | Captured: durable against process crash and power loss on the host once the working-store transaction commits (power-loss test required). Archived-verified: durable against host loss. | — |
| C | Host fails before archival? | Captured, unarchived records are lost with the host unless a Home Assistant backup holds the working store (NF-14). After recovery a gap record covers the interval from the archive's last verified segment (DL-129 clause 11). | — |
| D | Connected Storage unavailable? | Capture and sealing continue locally; export waits; Review & Readiness shows the backlog; Repairs once the backlog passes the Owner's alert threshold. | yes |
| E | Maximum unarchived exposure? | The lesser of the working-window bound and the time since the last verified archive. No number is proposed: the Owner sets it after the evaluation. | yes |
| F | How are segments created? | Sealed by size or age, and on pre-backup, shutdown and removal. Header: format version, household identifier, deterministic segment identifier from its first and last sequence numbers, record count, content hash, previous segment hash. | yes |
| G | How is archival confirmed? | Write <id>.partial, flush, rename to the final name, read it back and verify the hash, then mark archived-verified in the local manifest. Local copies are pruned only after that and a grace period. | yes |
| H | Duplicate archives? | The same identifier and hash is an idempotent success. The same identifier with a different hash is an integrity incident: never overwritten, kept beside it, Repairs raised. | — |
| I | Interrupted writes? | Readers ignore .partial files; the next attempt replaces only Core's own partial with the same identifier; the working store uses transactions. | — |
| J | Integrity? | Per-record and per-segment hashes with a chain to the previous segment, verified on archival, on retrieval and by periodic sampling. A failure raises Repairs and a gap record; a sealed segment is never rewritten to repair it. | yes |
| K | Retention? | Per record class (DL-47), applied per segment: a segment is deleted when all its records have expired and no Preservation Hold applies; otherwise it is compacted into a new sealed segment with a manifest of what was removed. | yes |
| L | Sensitive evidence? | Records hold governed references and minimal content (DL-129), never raw audio or credentials; Person-private fields are marked for redaction on retrieval. Encryption at rest is the NAS's responsibility (DL-44): a residual risk, recorded. Segment encryption by Core is not recommended now because the key would be lost with the host. | — |
| M | Backups? | async_pre_backup seals and checkpoints the working store and pauses writes until async_post_backup (NF-9); the working store sits in the configuration directory, so it is in Home Assistant backups (NF-14). The archive is backed up by the household's NAS backup, which the household configures deliberately (BW-REQ-1685). | — |
| N | Retrieval? | One query over the working store and an index of archived segments; segments are opened read-only in a format that needs no network-filesystem locking (an evaluation item). | — |
| O | Removal? | RM-5 and RM-6. | — |
| P | Extended Intelligence access? | The appliance never has archive-share access. It asks Core through an authorized IF-11 evidence request; Core retrieves the minimal records, redacts them for the purpose and records the disclosure. | — |

**Numeric targets the Owner sets (none invented):** Maximum unarchived exposure (time); Working-window bound (records, bytes or days); Segment seal size and age; Archive backlog alert threshold for Repairs; Local grace period before pruning archived records; Retention per record class (DL-47 classes); Integrity sampling frequency.
<!-- /generated:pkg_durability -->

### 5.2 Explainability failure policy

Policy words: CONTINUE, DEGRADE, STOP SAFELY, RECOVER, EXPLAIN.

<!-- generated:pkg_policy -->
| Action class | Local capture unavailable | Connected Storage unavailable | Working window full | Afterwards | Basis |
|---|---|---|---|---|---|
| Ordinary home control | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER: gap record; export catch-up | DL-129 clause 2 (accepted) |
| Identity-sensitive actions | STOP SAFELY (recommended) or CONTINUE + EXPLAIN | CONTINUE | STOP SAFELY (recommended) or CONTINUE + EXPLAIN | RECOVER | New rule; DL-129 clause 2 says trace persistence never stops a governed action, so STOP SAFELY amends it |
| Private information access | STOP SAFELY (recommended) or CONTINUE + EXPLAIN | CONTINUE | STOP SAFELY (recommended) or CONTINUE + EXPLAIN | RECOVER | As above; disclosure without an audit record cannot be explained later |
| Messaging | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER | DL-129 clause 2; the Communication record itself is committed before deferred delivery (DL-142), and its failure STOPS deferred delivery SAFELY |
| Automation-facing evaluations | CONTINUE | CONTINUE | DEGRADE: evaluation references omitted | RECOVER | Entity state is the output; the trace is supplementary |
| Extended Intelligence requests | STOP SAFELY | CONTINUE | STOP SAFELY | RECOVER | New rule in IF-11 (DEC-10): household data never leaves Core without a captured record |
<!-- /generated:pkg_policy -->

### 5.3 IF-11 review

<!-- generated:pkg_if11 -->
| Topic | Current IF-11 | Finding | Addition |
|---|---|---|---|
| Version negotiation | Version in every message; unknown major refused | No discovery of what the other side supports | Capability handshake at pairing and reconnect: supported versions and features; additive minor versions; result echoes the version used. |
| Correlation | DL-104 correlation passed through | Retry identity missing | Core-minted request identifier besides the correlation identifier; both echoed; retries are idempotent by request identifier. |
| Identity context | Core resolves Person and purpose | Unknown and ambiguous identity not specified | Send the identity band and resolution status, never raw evidence; unknown or ambiguous identity limits the request to household-scope purposes. |
| Authorization | Both sides authorize; both recorded | Result can exceed what the requester may see | Request carries an authorization reference and scopes; the appliance refuses outside them; Core re-checks the result before disclosure. |
| Minimal context | Eligible fields, source references, Room context | No versioned list | Versioned field allowlist per purpose; never raw audio, credentials or another Person's private data. |
| Provenance | Source references and derivation | Sufficient | Every answer element cites its source; Core shows it in the explanation. |
| Knowledge-source classification | Not defined | Gap | Classes: Core-governed household source, appliance-ingested household source, general model knowledge, public external source. Each answer element is labelled; Core may restrict classes per purpose. |
| Timeout | Owner-set timeout (DEC-02); typed timeout | Late results not specified | Cancellation message; a late result is discarded and recorded. |
| Unavailability | DL-41 unavailable | No health state | Health probe; a diagnostic readiness entity for pairing and health. |
| Revocation | Revoking stops use immediately | No confirmation | Revocation message with acknowledgement; Core stops sending at once and raises Repairs if no acknowledgement arrives. |
| Explainability | Core record references request and result | Capture failure not specified | Captured before any disclosure; STOP SAFELY when local capture is unavailable (failure policy). |
| Independent lifecycle | Appliance-local storage | Pairing not specified | Pairing through zeroconf discovery and a config flow (native), credentials in the entry, reauthentication flow; Core removal revokes pairing; appliance removal leaves Core reporting unavailable. |

**Release 1.0 contracts needed before Release 2.0:**

1. IF-11 message schema version 1: handshake, request, result, typed failure, cancellation, revocation and acknowledgement
2. Identity context and authorization-reference schema (CAP-030, CAP-041, CAP-042)
3. Knowledge-source classification vocabulary
4. Evidence request contract for authorized Explainability retrieval
5. Pairing contract: discovery, config flow, credential storage, reauthentication
6. Explainability Record fields for Extended Intelligence (DL-104 correlation, request identifier, source classes)
7. Source-scope association records in htbw.trust (CAP-022)
8. Contract tests against a stub appliance

**Coding AI appliance:** Separate appliance with no repository record (GAP-05, GAP-25). It receives no IF-11 pairing by default and no household data; any exchange needs an Owner decision for a specific governed source, and then the same contract applies.
<!-- /generated:pkg_if11 -->

### 5.4 Automation catalog

<!-- generated:pkg_catalog -->
| ID | Output | Native shape | Governing | Mechanism | Data authority | State meaning | Freshness | Unknown / unavailable | Authorization | Explainability | Gold rules | Lifecycle and removal | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AC-01 | Room Environmental Status | sensor (enum) on a Place service device | CAP-008, CAP-050; DL-61 | sensor entity; DeviceEntryType.SERVICE device placed in the Place's Area | FR-05 evaluation of Room declarations | Whether the Room is within its declared environment | Inherits its inputs' freshness; stale inputs give unknown | unknown when inputs are stale or missing; unavailable when Core is not loaded | Room scope; visible to every Home Assistant user | Record reference in an unrecorded attribute (NF-10) | devices, entity-unique-id, has-entity-name, entity-translations, entity-unavailable, icon-translations | Created when a Place declares environmental authority; removed with the Place or the integration | PROPOSED |
| AC-02 | Room environmental completeness | diagnostic sensor on the Place service device | CAP-008 | sensor with entity_category diagnostic | FR-05 | Share of declared sources currently reporting | Live | unavailable when Core is not loaded | Room scope | None needed | entity-category, entity-disabled-by-default | As AC-01 | PROPOSED |
| AC-03 | Person environmental evidence | Not exposed | CAP-024; DEC-20 (open) | No per-user entity visibility exists in Home Assistant | FR-04, FR-05 | n/a | n/a | n/a | An entity would reveal a Person's requirements to every user | Available through authorized Assist answers only | EXEMPT: no entity | n/a | WITHHELD PENDING DEC-20 |
| AC-04 | Asset At Risk | binary_sensor (device class problem) on the Asset Device | CAP-061; OD-98 (open) | binary_sensor | FR-06 | OD-98 semantics, unresolved | Inherits inputs | unknown when inputs are stale | Household scope | Record reference in an unrecorded attribute | entity-device-class, devices, stale-devices | With the Asset Device | PROPOSED; meaning blocked on OD-98 |
| AC-05 | Identity resolution status | Not exposed | CAP-030; DL-36 | Native person entities remain the presence surface | FR-07 | n/a | n/a | n/a | Entities cannot be limited to authorized users, so an identity entity would disclose to all | n/a | EXEMPT: no entity | n/a | WITHHELD |
| AC-06 | Communication outcome | event entity on the household service device | CAP-081; DL-142 | event entity (NF-7); notify has no acknowledgement (NF-6) | FR-09 | Event types: delivered to surface, failed, escalated, expired | Momentary | unavailable when Core is not loaded | Audience class only, never content or Person identity | Communication reference in an unrecorded attribute | entity-translations, exception-translations | With the integration | PROPOSED |
| AC-07 | Operational readiness | diagnostic sensors and binary_sensors on the household service device | CAP-113; DL-41 | Diagnostic entities plus Repairs | FR-16 | Connected Storage state, archive backlog count and age, App connection, recovery protection | Live | unavailable when Core is not loaded | Household scope | None needed | entity-category, diagnostics, repair-issues | With the integration | PROPOSED |
| AC-08 | Send a Communication | action htbw.send_communication | CAP-081, CAP-122 | Action registered in async_setup with SupportsResponse; ServiceValidationError and HomeAssistantError (NF-8) | FR-09 with FR-08 policy | Returns the Communication identifier | n/a | Typed errors | Person audiences governed by trust policy | Every call recorded | action-setup, action-exceptions, exception-translations | With the integration | PROPOSED |
| AC-09 | Repairs issues | Native issue registry | CAP-113 | Repairs | FR-16 | Conditions that need the household | Live | n/a | Admin | Issue text | repair-issues | Deleted on removal | IMPLEMENTED (P-09) |
| AC-10 | Asset measurements and maintenance | sensors on Asset Devices adopted from Asset Intelligence | CAP-061; #222 | sensor entities | FR-13 | As the migrated entities | As source | unknown when stale | Household scope | Record references | As AC-04 | Governed migration (VIEW-L) | PROPOSED |
<!-- /generated:pkg_catalog -->

## 6. Group C: integrated readiness for DEC-24

Groups A and B were checked against each other. Explainability Records reference Place and Person
identifiers that stay stable through recovery. Trust revocation reaches IF-11. The removal matrix
covers the archive. The failure policy uses the same fail-closed rule as trust corruption. No
contradiction remains between the groups. The items below are open choices or existing open decisions.

<!-- generated:pkg_readiness -->
| Area | Integrated support |
|---|---|
| Places | htbw.household; OP-01 to OP-04; recovery extended; accepted behaviours preserved |
| People | Person partition plus trust boundary (DEC-08); erasure OP-06 |
| Messaging | Preferences in the Person partition, policy in trust, records in htbw.communication; AC-06, AC-08 |
| Identity | Voiceprint associations in trust (OP-08); identity never exposed as an entity (AC-05) |
| Environmental authority | htbw.household; AC-01, AC-02; Person outputs withheld (AC-03) |
| Evidence and Explainability | Durability model A to P; failure policy; Place and Person identifiers stay stable through recovery, so records keep resolving |
| Recovery | DEC-05 adaptation; configuration recovery never restores authorization |
| Asset absorption | OP-11; AC-04, AC-10; governed migration unchanged |
| Removal | Removal matrix RM-1 to RM-8 |
| External Storage | Archive protocol; RM-6 |
| Automation | Catalog AC-01 to AC-10 |
| Release 2.0 | IF-11 additions; evidence request; no archive access; trust revocation reaches the appliance |

**Remaining contradictions and open choices:**

| ID | Contradiction | Resolution |
|---|---|---|
| X-1 | P-09 acceptance covers recovery after Merged Place subentry deletion; DEC-03 removes subentries. The machinery is reused, but the adapted trigger needs new Owner runtime acceptance after implementation. | Owner decision in the DEC-03 and DEC-05 approval statements |
| X-2 | DL-129 clause 2 says trace persistence never stops a governed action; STOP SAFELY for identity-sensitive actions and private disclosure would amend it. | Owner choice in DEC-09 |
| X-3 | DL-92 says entry removal is not governed-record deletion; the directive warns that retention must not override removal intent. | Owner choice of removal default in DEC-04 |
| X-4 | Preservation Holds (OD-36) are open, but removal, retention and compaction depend on them. | Existing Owner decision OD-36 |
| X-5 | At Risk meaning (OD-98) is open; AC-04 can be built but not given meaning. | Existing Owner decision OD-98 |
<!-- /generated:pkg_readiness -->

## 7. Requirements coverage and the eight amendments

Coverage is unchanged by this package (the counts were verified against `5f2a03e`); approving the
amendments changes the governing text, not the requirement IDs (DL-182 rule 6).

<!-- generated:pkg_coverage -->
| Release 1.0 coverage | Requirements |
|---|---|
| AMENDMENT REQUIRED | 8 |
| HOME | 1516 |
| HOME, CONDITIONAL ON A DECISION | 317 |
| NOT ASSESSABLE (DEFINITION GAP) | 99 |

Total Release 1.0: 1940. Amendments by decision: DEC-03 4, DEC-09 4. Every AMENDMENT REQUIRED requirement appears in the amendment table above (checked by blueprint.py validate).
<!-- /generated:pkg_coverage -->

<!-- generated:pkg_amendments -->
#### BW-REQ-1586 — AMENDMENT (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 1
- **Current text:** 1. Authoritative location: Connected Storage, reusing DL-92's persistence mechanism, never a competing one. The Decision Trace is persisted durably in Connected Storage (one governed JSON-backed record class per DL-92's already-accepted Storage-helper-based mechanism, deployed as the already-accepted External History Retention extension, DL-42, because Decision Trace needs longer-than-native-practical retention, no per-record purge exemption natively, and a structured record native Activity cannot represent — exactly the gap connected-storage.md already lists). Native Home Assistant Activity/Logbook is never the authoritative Decision Trace; no second Explainability model, no second Recorder, no HTBW Activity responsibility or store is created.
- **Proposed text:** Authoritative location: the single Explainability repository owned by Core (DL-137), held as a bounded local single-writer working store in the Home Assistant configuration directory for records not yet archived, and as sealed, immutable archive segments in Connected Storage for durable history. Native Activity and Logbook are never the authoritative Decision Trace; no second Explainability model, no second Recorder and no HTBW Activity responsibility or store is created.
- **Rationale:** Removes the live database on a network filesystem (NF-12, GAP-03), lets capture continue offline and keeps one logical repository; replaces the Storage-helper wording already superseded by DL-137's SQLite repository.
- **Owner approval:** "Approve the amended DL-129 clause 1 as proposed in DEC-09."

#### BW-REQ-1587 — AMENDMENT (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 2
- **Current text:** 2. Durable Decision Trace capture is therefore a Connected-Storage capability dependency (DL-41), and this governs only itself. Where Connected Storage is absent or unconfigured, durable Decision Trace persistence is unavailable as an ordinary dependency outcome — reported, never rendered as a trust, identity, or permission failure. CRITICAL: this never stops the underlying governed action, non-action, suppression, or refusal from proceeding according to its own governance. Explainability capture and the Home's governed operation are separate; a storage-dependent capability that itself requires storage (for example, saving an Asset document) still depends on storage per DL-41 unchanged — only durable trace *persistence* degrades, never the decision the trace would have explained.
- **Proposed text:** Durable archival of the Decision Trace is a Connected Storage capability dependency (DL-41). Where Connected Storage is absent or unavailable, records are captured in the local working store and archived when it returns; the delay is reported, never rendered as a trust, identity or permission failure, and never stops the governed action, non-action, suppression or refusal. Where the local working store cannot capture, the Explainability failure policy applies.
- **Rationale:** Connected Storage absence no longer prevents capture; the accepted CONTINUE guarantee is kept for storage outages. If the Owner chooses STOP SAFELY for identity-sensitive actions and private disclosure, the last sentence carries that exception.
- **Owner approval:** "Approve the amended DL-129 clause 2, and choose CONTINUE or STOP SAFELY for identity-sensitive actions and private disclosure when local capture is unavailable."

#### BW-REQ-1825 — AMENDMENT (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 2
- **Current text:** A Room subentry is created only when the household commissions and saves configuration — never merely because an Area appears or joins a merge; the household-facing status of an Area with none is *No BehavesWell Setup Yet*, a commissioning status, not an error.
- **Proposed text:** A Place configuration record is created in htbw.household only when the household commissions and saves configuration, never merely because an Area appears or joins a merge; the household-facing status of an Area with none is No BehavesWell Setup Yet, a commissioning status, not an error.
- **Rationale:** Same rule; the record moves from a Room subentry to htbw.household.
- **Owner approval:** "Approve the amended DL-162 sentence 2."

#### BW-REQ-1827 — AMENDMENT (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 4
- **Current text:** It is persisted as one Merged Room config subentry beneath the household entry (the DL-148/DL-151 placement for Merged-Room configuration), never a parallel persistence subsystem; its Floor is read live from its members and never stored (DL-125 §2, §9).
- **Proposed text:** It is persisted as one Merged Place record in htbw.household (DEC-03), never a parallel persistence subsystem; its Floor is read live from its members and never stored (DL-125 sections 2 and 9).
- **Rationale:** Same rule; the record moves from a Merged Room subentry to htbw.household.
- **Owner approval:** "Approve the amended DL-162 sentence 4."

#### BW-REQ-0143 — AMENDMENT RESOLVING A RESIDUAL (DEC-03)

- **Source:** docs/contracts/room-configuration-contract.md, Failure and degradation behavior > Merged Place recovery after unexpected deletion (DL-179)
- **Current text:** Not guaranteed: recovery of a Merged Place deleted before protection began (DL-179 §7); recovery of an individual Place's own configuration after native Room subentry deletion (DL-179 §5, future); a complete Change Record of recovery (*Configuration history* below; the recovery event history is interim).
- **Proposed text:** Not guaranteed: recovery of a Place or Merged Place whose configuration was lost before protection began, and a complete Change Record of recovery (Configuration history below; the recovery event history is interim). Recovery of an individual Place's configuration is provided by the Configuration Recovery Foundation (DEC-05).
- **Rationale:** Room subentries no longer exist, and DEC-05 extends recovery to individual Places.
- **Owner approval:** "Approve the amended Room Configuration contract paragraph."

#### BW-REQ-1836 — AMENDMENT RESOLVING A RESIDUAL (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 21
- **Current text:** Residuals (not decided here): whether Areas with no native Floor may merge with one another (the implementation refuses them, the most conservative reading of rule 2, pending Owner confirmation); how a constituent's later native Floor move is resolved (the implementation reports it as needing attention and never dissolves the Merged Place); partial membership editing (ui-patterns.md §23 *Composite Edit*); and a Merged Place subentry deleted directly from the integration page, which bypasses the unmerge distribution
- **Proposed text:** Residuals (not decided here): whether Areas with no native Floor may merge with one another (the implementation refuses them, pending Owner confirmation); how a constituent's later native Floor move is resolved (reported as needing attention, never dissolving the Merged Place); and partial membership editing (ui-patterns.md section 23 Composite Edit). A Merged Place can no longer be deleted from the Integration page, because it is not a config subentry (DEC-03); its unexpected loss is handled by DEC-05 recovery.
- **Rationale:** The fourth residual disappears with subentries; the other three are unchanged.
- **Owner approval:** "Approve the amended DL-162 sentence 21."

#### BW-REQ-1596 — COMPATIBLE; SCOPE NARROWS (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 11
- **Current text:** 11. External-storage outage produces an honest coverage-gap record on recovery, never fabricated traces. When Connected Storage returns after an outage, Explainability creates a durable recovery/gap record identifying the affected interval with only the temporal precision the evidence actually supports (a known last-successful write, or a Truth-held storage-unavailable Fact, where either exists) — it never invents an exact boundary it does not have evidence for, and it never retroactively fabricates traces for the gap. A later question about an event inside that interval is answered honestly: durable Explainability coverage was unavailable for that interval, and HTBW may attempt the clause-10 diagnostic fallback from surviving evidence, never presented as the missing historical trace.
- **Proposed text:** Unchanged text, with one added sentence: With the local working store (DEC-09), a Connected Storage outage delays archival without creating a coverage gap; a gap record is created for intervals with no local capture, or for records lost with the host before archival.
- **Rationale:** The honest-gap rule stands; fewer situations create a gap.
- **Owner approval:** "Approve the added sentence to DL-129 clause 11."

#### BW-REQ-1685 — COMPATIBLE; CONSTRAINS THE DESIGN (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-137 sentence 12
- **Current text:** Connected Storage Backup coverage must be deliberately configured/verified by the household and is never assumed included in ordinary Home Assistant Backup merely because the database is reachable; multi-year Explainability growth is therefore never a silent Backup-size driver.
- **Proposed text:** Unchanged text, with one added sentence: The local working window is inside Home Assistant backups (NF-14) and is bounded by an Owner-set limit, so it is never a silent Backup-size driver either.
- **Rationale:** The working store is in the configuration directory and therefore in every backup.
- **Owner approval:** "Approve the added sentence to DL-137 sentence 12 and set the working-window bound."
<!-- /generated:pkg_amendments -->

## 8. Home Assistant Gold and Platinum

A rule that does not apply is EXEMPT with its reason and is never counted as a failure. Gold is claimed
only on evidence against the official rules, never from passing tests.

<!-- generated:pkg_gold -->
| Decision | Current compliance | Release 1.0 applicability | Future applicability | Blocking deficiency | Valid exemptions |
|---|---|---|---|---|---|
| DEC-03 | config-flow, unique-config-entry, runtime-data and config-entry-unloading evidenced today; reconfiguration rests on subentries | reconfiguration-flow through a household reconfigure step; diagnostics with redaction of the Person partition; test-coverage of C1 to C10 | strict-typing (Platinum) unchanged | None, if diagnostics redaction and the corruption tests land with WP-13A | None |
| DEC-04 | docs-removal-instructions partial | docs-removal-instructions names retained data and erasure; stale-devices | None | Removal default (Owner) | None |
| DEC-05 | repair-issues evidenced by P-09 | repair-issues for C2 to C5 and OP-04 | None | None | None |
| DEC-08 | No People entities | diagnostics redaction | Entity rules if DEC-20 allows Person entities | None | Person entity rules EXEMPT while no Person entity exists |
| DEC-09 | None | async-dependency (Platinum): database work off the event loop; diagnostics report export state without record content | None | GAP-03 evaluation | Entity rules do not apply |
| DEC-10 | None | Client-side only: inject-websession and async-dependency (Platinum) | discovery, reauthentication-flow when the appliance exists (Release 2.0) | None for Release 1.0 | reauthentication-flow EXEMPT until credentials exist |
| DEC-12 | Repairs only; entity rules EXEMPT because no entities exist | devices, dynamic-devices, stale-devices, entity-category, entity-device-class, entity-disabled-by-default, entity-translations, icon-translations, exception-translations, action-setup, action-exceptions | None | OD-98 for AC-04 meaning | AC-03 and AC-05 withheld: EXEMPT, not failures |
<!-- /generated:pkg_gold -->

## 9. Native evidence

NF-13 to NF-18 were read for this package on 2026-12-16; NF-1 to NF-12 are from `5f2a03e`.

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

## 10. Diagrams

The diagrams are in [diagrams.md](diagrams.md) and are not repeated here:

| Presentation item | View | What it shows |
|---|---|---|
| Configuration and lifecycle | [VIEW-E](diagrams.md#view-e-configuration-and-persistence) (revised) | Entry, two configuration Stores, recovery evidence, record Stores, Explainability |
| Cross-store consistency | [VIEW-Q](diagrams.md#view-q-cross-store-consistency) (new) | Commit point, follow-ups, restart and reconciliation |
| Explainability archival lifecycle | [VIEW-R](diagrams.md#view-r-explainability-archival-lifecycle) (new) | Captured, sealed, archived-verified, pruned; failure states |
| Identity and authorization | [VIEW-G](diagrams.md#view-g-identity-and-authorization) (revised) | Trust as the single authority; nothing restored by recovery |
| Automation interface | [VIEW-J](diagrams.md#view-j-home-assistant-automation-interfaces) (revised) | Catalog AC-01 to AC-10 and withheld outputs |
| Release 1.0 to 2.0 extension | [VIEW-K](diagrams.md#view-k-extended-intelligence) (revised) | IF-11 additions; the appliance never reaches Core storage |
| Removal and recovery | [VIEW-M](diagrams.md#view-m-recovery-and-removal) (revised) | Removal matrix and recovery triggers |

## 11. Development impact

- **Reuse:** RecoveryStore (versioned Store, atomic writes, events, Repairs fix flow), the P-09 tests,
  the Places panel, native Area creation and editing, Merge/Unmerge and re-merge reconstruction.
- **Refactor:** Room and Merged Room persistence from subentries to `htbw.household` (WP-13, after
  WP-13A); recovery triggers (DEC-05); the recovery Store schema (versioned forward).
- **Retire:** Room subentry flows and the subentry-deletion recovery trigger, only after the replacement
  is accepted at runtime.
- **Dependencies:** DEC-24 before any of it; OD-36 before retention and removal of records; OD-98
  before AC-04 meaning; DEC-20 before any Person entity; the GAP-03 evaluation before WP-30.
- **Critical path:** not finalized before DEC-24. Historical document reconciliation is not the next
  priority.

**First bounded work package (proposed, not authorized):**

<!-- generated:pkg_work_package -->
**WP-13A Store persistence layer (no household-visible change)** — only after DEC-24 approval and an explicit implementation authorization.

- A StoreSet for htbw.household, htbw.trust and the versioned recovery Store, with initialization markers in the entry
- Load classification C1 to C9 with ConfigEntryNotReady and ConfigEntryError (NF-16) and the Repairs issues
- Verified write with a generation counter, pending_operations (CR-4), read-only on failure (C9)
- Reconciliation skeleton (CR-7) and diagnostics with redaction
- **Reuse:** RecoveryStore patterns (recovery.py): versioned Store, atomic writes, event history
- **Excludes:** Moving Rooms out of subentries, People, trust content, Explainability, HA-DEV reset
- **Verification:** WSL pytest for C1 to C10 and CR-1 to CR-9 (a missing and a corrupt file with and without a marker, an unwritable file, restart between writes, a read-back check through a second Store instance); ruff and strict mypy
- **Owner runtime acceptance:** After deployment to HA-DEV: the Owner confirms Places and P-09 behave as before. This is a no-change check; the clean baseline comes later.
<!-- /generated:pkg_work_package -->

## 12. HA-DEV clean baseline

Prepared, not executed: [ha-dev-clean-baseline.md](ha-dev-clean-baseline.md) (version 0.3, two
configuration Stores). The reset needs its own explicit authorization (DL-180 rule 5).

## 13. Existing acceptances preserved

Slice 1; tested Places commissioning; native Area creation and editing; Merge/Unmerge preservation;
re-merge reconstruction; resource selection corrections; native icons; rounded buttons; P-09 (it remains
accepted for the current implementation until the Owner accepts the adapted behaviour). Nothing in this
package changes them; WP-13 must re-verify each before the subentry code is retired.

## 14. Remaining unknowns

<!-- generated:pkg_unknowns -->
- Whether a second Store instance reads from disk or from Home Assistant's storage cache, which limits read-back verification (test in WP-13A).
- Whether an OSError from async_load arrives wrapped in HomeAssistantError (NF-18; test in WP-13A).
- Whether Repairs fix flows run while the entry is in SETUP_ERROR (test in WP-13A; C2 depends on it).
- Whether Core can recreate a native Person through a supported Core API (People recovery assumes it cannot).
- Whether recorder.purge_entities also removes long-term statistics (RM-3).
- When EXCLUDE_DATABASE_FROM_BACKUP applies (NF-14), and the working store's file name must not match it.
- The numeric Explainability targets (owner_targets).
- The persistent_notification.async_create signature (NF-17).
<!-- /generated:pkg_unknowns -->
