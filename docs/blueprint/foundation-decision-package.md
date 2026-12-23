# BehavesWell Foundation Decision Package (Deliverable 17)

> **Document status: Operational — decision package of the Foundation architecture, SUBSTANTIALLY
> COMPLETE; OWNER APPROVED DESIGN BASIS (DEC-24, DL-198, at `def35ef7a1f989b45f565cfd6a923c9ff355ae46`).**
> The [decision ledger](../governance/decision-ledger.md) and accepted contracts prevail, then this package
> ([authority order](../governance/authority-order.md)). Revised 2026-12-21 (DL-205): the classification line's DEC-24
> status is annotated; nothing else changes. Version 0.11.0, 2026-12-20: section 31 records DEC-24
> (DL-198); execution follows [release-1-implementation-baseline.md](release-1-implementation-baseline.md). Nothing here amends an accepted
> requirement: every amendment is listed with its current text, proposed text and the approval it needs.
> Tables between `generated` markers are rebuilt from [registers/foundation.json](registers/foundation.json)
> (section `resolution`) and [registers/requirements.json](registers/requirements.json) by
> `python scripts/blueprint/blueprint.py inventory`. Companion to
> [foundation-architecture.md](foundation-architecture.md). Version 0.10.1-proposed, 2026-12-20: section 30
> reconciles DEC-10 and IF-11 (base IF-11 clauses integrated, two dropped units traced) and prepares DEC-24,
> which stays PROPOSED. Version 0.10.0-proposed, 2026-12-19, on
> `98e84c3`: section 29 records that the six component decisions are approved (DL-191 to DL-196) and the greenfield development direction is recorded (DL-197); DEC-24 stays PROPOSED. Version 0.9.0-proposed, 2026-12-19, on
> `3bf17ea`: section 28 reviews DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12 for formal approval;
> none is approved, because each needs the Owner's own statement (DL-184, DL-186). The DEC-04 statement
> names RM-9 as approved with DEC-05; duplicate contradiction X-6 is corrected (the restore contradiction
> is X-9). Version 0.8.0-proposed, 2026-12-19, on
> `3690e96`: **DEC-05 is OWNER APPROVED (DL-190)**; section 27 records the approval and its traceability.
> Every other decision, including DEC-24, stays PROPOSED. Version 0.7.0-proposed, 2026-12-19, on
> `e2a789c`: section 26 prepares DEC-05 for final approval under the Owner's restore model (DL-189); the
> DEC-05 statement is revised and the DEC-04 statement names RM-9 conditionally. Version 0.6.0-proposed, 2026-12-19, on
> `1601e8b`: section 25 added for authorization restore integrity (DL-188); the DEC-05 recommendation and
> approval statement gain the contract; section 24's GAP-39 row is superseded. Version 0.5.0-proposed, 2026-12-19, on
> `c222994`: section 24 added for the identity-evidence privacy direction (DL-187); no decision or
> approval statement changed except the DEC-05 recommendation sentence on native restore. Version
> 0.4.0-proposed, 2026-12-19, on
> baseline `b0e6364`: prepared for formal DEC-24 acceptance under the Owner's third direction, DL-186
> (directions accepted in principle; requirement split applied; RD-4 and RD-5 as directed; section 23
> added). Version 0.3.0 (DL-185) was on `b4e76c2`; 0.2.0 (DL-184) on `21fee92`; 0.1.0 on `5f2a03e`.

**Classification:** ENGINEERING (secondary: ARCHITECTURE GOVERNANCE) · **Release relationship:** Release
1.0 Foundation, Release 2.0 boundary · **Requirements:** the eight AMENDMENT REQUIRED requirements
(section 7) and the requirements of each decision's features (section 3) · **Implementation:** not
authorized · **DEC-24:** not approved; recorded only by the Owner. *(Annotation 2026-12-21, DL-205: the Owner
approved DEC-24 on 2026-12-20, DL-198; see section 31.)*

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

**Removal (DEC-04, Owner direction).** Configuration, recovery evidence, trust records and Core's
governed operational records are deleted. Historical Explainability evidence follows its own retention
and household-directed erasure and never restores authorization. Removing Core never deletes the
optional Explainability App's history. App and appliance data are deleted only on the household's explicit request.

**Explainability (DEC-09, revised to the Owner directions DL-184 and DL-185).** Explainability is the
Home's governed evidence memory, in two modes. **Core Explainability** is always present: it
reconstructs explanations on demand from Home Assistant evidence and Core's governed records and labels
every statement's provenance. **Extended Explainability** is the optional Explainability App (a Home
Assistant App with a SQLite repository), fed by a durable Core outbox that exists only while the App is
enabled and protected by native Home Assistant backup; the live database is never on Connected Storage.
Records hold changed fields only, in the Asset Intelligence model, and stay explainable after Home
Assistant purges its history. Reconstruction is never presented as repository-backed. Ordinary home
control never waits for an explanation and never stops because the App is absent; sensitive actions
stop safely only when their evidence cannot be durably committed. Performance thresholds are proposed,
none measured.

**Extended Intelligence (DEC-10) and automation (DEC-12).** IF-11 gains a handshake, knowledge-source
classes, revocation acknowledgement and capture before disclosure; the appliance never touches Core
storage. Ten automation outputs are catalogued; Person and identity outputs are withheld, because Home
Assistant cannot limit an entity to authorized users.

**What the Owner decides:** the seven approval statements in section 3 (no choice remains inside them
after the directions of DL-184 and DL-185), and then DEC-24. The full list, including choices that do not block
DEC-24, is section 20.

## 2. Decision summary

<!-- generated:pkg_summary -->
| Decision | Group | Title | Proposed change | Owner choice inside | Status |
|---|---|---|---|---|---|
| DEC-03 | A | Core configuration persistence and cross-store consistency | Two configuration Stores instead of subentries or three Stores: htbw.household with a private Person partition, and htbw.trust; the recovery Store keeps its key. A consistency contract (CR-1 to CR-9) and a corruption protocol (C1 to C10). | no | **OWNER APPROVED** |
| DEC-08 | A | People boundary: Person configuration in htbw.household, authority in htbw.trust | Fifteen People items assigned (13 after the Owner-directed review and 2 proposed under DL-187, GAP-40; people_boundary; the Voiceprint association is split into an identity association in the Person partition and voice authorization in htbw.trust): configuration in the Person partition of htbw.household; consent, associations that grant access, delegated access and voice authorization in htbw.trust; identity evidence in Explainability; Voiceprints in App storage; native Person and User untouched. | no | **OWNER APPROVED** |
| DEC-04 | A | Removal semantics for the whole Foundation | Removal deletes configuration, recovery evidence, trust and Core's operational records; historical Explainability evidence follows its own retention and erasure; App and appliance data follow their own lifecycles. | no | **OWNER APPROVED** |
| DEC-05 | A | Recovery scope: every configuration store, never trust | Recovery for every configuration record kind (Places, Merged Places, People), triggered by native-object deletion, Store loss and incomplete operations; whole-configuration restore after corruption; an explicit list of what is never restored. | no | **OWNER APPROVED** |
| DEC-09 | B | Explainability evidence memory: Core reconstruction and the optional Explainability App | Core reconstruction always (Mode A); the optional Explainability App (SQLite) with a durable Core outbox (Mode B); native Home Assistant backup with a consistent snapshot; six availability states; complete evidence coverage with change semantics in Mode B; the failure policy as directed; a performance acceptance plan with proposed thresholds. | no | **OWNER APPROVED** |
| DEC-10 | B | IF-11 Extended Intelligence interface as a Release 1.0 deliverable | Twelve IF-11 topics reviewed, with additions: handshake, request identifier, identity band, authorization reference, versioned field allowlist, knowledge-source classes, cancellation, health probe, revocation acknowledgement, capture before disclosure, native pairing. Eight Release 1.0 contracts. | no | **OWNER APPROVED** |
| DEC-12 | B | Automation outputs, projection devices and Delivery Surface declarations | A ten-row catalog (AC-01 to AC-10) with meaning, freshness, unknown and unavailable behaviour, authorization, Explainability, Gold rules and lifecycle; Person outputs and identity status withheld. | no | **OWNER APPROVED** |
| DEC-24 | C | Approve the Foundation architecture as the design basis for implementation | Approve the integrated Foundation (Groups A and B) as the design basis. | no | **OWNER APPROVED** |
<!-- /generated:pkg_summary -->

## 3. Owner decisions (fields A to O)

Each approval statement is text the Owner may make, amend or refuse; none is recorded here.

<!-- generated:pkg_decisions -->
### DEC-03 — Core configuration persistence and cross-store consistency (Group A, OWNER APPROVED)

- **A. Title:** Core configuration persistence and cross-store consistency
- **B. Governing requirements:** 445 active requirements of CAP-112 (Native Integration configuration consolidation (one household gear; no Room rows)), CAP-003 (Room Configuration (Physical Place commissioning)), CAP-004 (Merged Places), CAP-006 (Household vocabulary (contextual vocabulary groups)), CAP-007 (Room Interaction functions and defaults), CAP-008 (Room Environment (projection of commissioned environmental sources; environmental authority)), CAP-012 (Home identity and Home-owned resource associations (Home mailbox and calendar)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')), CAP-025 (Delegated Access Grants (proxy)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)); amended: BW-REQ-1825, BW-REQ-1827, BW-REQ-0143, BW-REQ-1836; ledger: DL-151, DL-162, DL-179
- **Owner direction:** Owner direction of 2026-12-19, recorded as DL-184: the Owner accepts the architectural direction of option D2. htbw.household owns household configuration, including private Person configuration; htbw.trust owns authorization and relationships that confer or govern access; the recovery store remains separately governed; no htbw.people without demonstrated necessity and explicit Owner approval; ownership follows the semantics of each relationship, because a relationship involving a Person does not by itself confer authority; the single-write consistency contract and fail-safe handling of missing or corrupt stores are preserved, never initializing empty stores over unreadable authoritative data. Direction is not approval: DEC-03 stays PROPOSED until the Owner makes its approval statement. Owner approval of 2026-12-19, recorded verbatim as DL-191: option D2 approved with CR-1 to CR-9 and C1 to C10; the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and subentry-deletion trigger) and the Room Configuration contract paragraph approved as listed; Store placement confirmed as a Native-First assessment using a supported helper, not a DL-175 deviation; P-09 acceptance continues for the current implementation and the adapted recovery trigger requires separate Owner runtime acceptance after implementation. Incorporated in the Foundation contract (Configuration persistence and consistency).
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
- **L. Gold/Platinum:** reconfiguration-flow exempt while the entry holds no household-entered setup data, and by a household reconfigure step (NF-5) as soon as it does, at the latest with IF-11 (amended by DL-216, DEC-07); repair-issues for C2 to C9; diagnostics with redaction; runtime-data, unique-config-entry and config-entry-unloading unchanged.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-03 option D2: one household config entry without subentries; configuration in htbw.household with a private Person partition; authority in htbw.trust; recovery evidence in htbw.merged_place_recovery with its schema versioned forward; the consistency contract CR-1 to CR-9; and the corruption protocol C1 to C10. I approve the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and the subentry-deletion trigger) and the Room Configuration contract paragraph, as listed in the amendment table. I confirm that Store placement is a Native-First assessment (a supported helper), not a DL-175 deviation. I understand that the P-09 acceptance continues for the current implementation and that the adapted recovery trigger needs my runtime acceptance after implementation."
- **N. Required implementation tests:** C1 to C10 load and write classification; CR-1 to CR-9 per operation OP-01 to OP-11; Restart between commit and follow-up; Migration per schema version; Diagnostics redaction of the Person partition; Owner HA-DEV check: one gear, no Room rows.
- **O. Open assumptions:** Whether a second Store instance reads from disk or from Home Assistant's storage cache, which limits read-back verification (test in WP-13A); Whether an OSError from async_load arrives wrapped in HomeAssistantError (NF-18; test in WP-13A); Whether Repairs fix flows run while the entry is in SETUP_ERROR (test in WP-13A; C2 depends on it).

### DEC-08 — People boundary: Person configuration in htbw.household, authority in htbw.trust (Group A, OWNER APPROVED)

- **A. Title:** People boundary: Person configuration in htbw.household, authority in htbw.trust
- **B. Governing requirements:** 149 active requirements of CAP-020 (People: native Person discovery and Add Person (Slice 3)), CAP-021 (Person Setup and consent records (DL-56)), CAP-022 (Person-to-external-resource associations (email, calendar, personal sources, General Questions)), CAP-023 (Person interaction preferences (Continuity)), CAP-024 (Person Environmental Requirements (governed replacement for 'People Health')); ledger: DL-151
- **Owner direction:** Owner direction of 2026-12-19, recorded as DL-184: accept the combined household configuration store. Person configuration belongs in the private Person partition of htbw.household; relationships that confer or govern access belong in htbw.trust; Person-related relationships are not placed in trust merely because they reference a Person; each item has one authoritative owner; the Voice Evidence App and Core split is preserved and Voiceprints and biometric evidence never move into a configuration store. Owner approval of 2026-12-19, recorded verbatim as DL-193: the People boundary table (all 15 rows), Person configuration in the private Person partition of htbw.household, every access-granting record in htbw.trust, never recovered from configuration snapshots contrary to the approved trust contract, and the DL-151 Person placement amendment approved. Core owns Person configuration, Person relationships, authorization, identity resolution, evidence eligibility and household policy; Specialized Apps keep their own data-processing and lifecycle responsibilities; the Voice Evidence/Core boundary and the DEC-05 behaviour are preserved. Incorporated in the Foundation contract (People boundary).
- **C. Current approved architecture:** No accepted People persistence (DL-151 places Person configuration in config entries or subentries). Proposed at 5f2a03e: htbw.people holding configuration and external associations.
- **D. Proposed change:** Fifteen People items assigned (13 after the Owner-directed review and 2 proposed under DL-187, GAP-40; people_boundary; the Voiceprint association is split into an identity association in the Person partition and voice authorization in htbw.trust): configuration in the Person partition of htbw.household; consent, associations that grant access, delegated access and voice authorization in htbw.trust; identity evidence in Explainability; Voiceprints in App storage; native Person and User untouched.
- **E. Native mechanism and Native-First assessment:** Person and User by reference; Store helper. Native Person and User remain authoritative and are never copied or written. Not a deviation.
- **F. Alternatives:**
  - Person partition of htbw.household plus htbw.trust: Recommended: no duplicate authority; erasure is one commit plus idempotent follow-ups.
  - htbw.people holding configuration and associations (5f2a03e): Associations would be recovered with configuration, restoring access the household may have revoked.
  - Person config subentries: Rejected: visible per-Person rows.
- **G. Recommendation:** Assign every People item as in the People boundary table (15 rows: 13 after the Owner-directed review and 2 proposed under DL-187): Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association) in the private Person partition of htbw.household; consent, external-resource associations, General Questions authorization, delegated access and voice authorization in htbw.trust; Identity Assertions in htbw.identity, captured into Explainability; Voiceprints in the App; native Person and User read by reference and never written by Core.
- **H. Trade-offs:** Person erasure spans three Stores through OP-06.
- **I. Failure and removal:** As DEC-03; trust failure fails People authorization closed while configuration continues. Security: private=True; self-service fields limited to the Person; proxy fails closed; redaction.
- **J. Release 1.0:** Required before WP-20 and WP-21.
- **K. Release 2.0:** Source-scope associations in htbw.trust feed IF-11 authorization. Release 3.0: n/a
- **L. Gold/Platinum:** No entity rule applies until DEC-20.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-08: the People boundary table, with Person configuration in the private Person partition of htbw.household and every access-granting record in htbw.trust, never recovered; and the amendment of DL-151's Person placement row."
- **N. Required implementation tests:** Person erasure removes partition entry, evidence and trust records (OP-06); Self-service write limits; Proxy fails closed; Diagnostics redaction.
- **O. Open assumptions:** DEC-20 Person-scoped entities; GAP-40 feature-level work for personal-device associations and identity-evidence authorization (the two rows are approved with the People boundary table, DL-193).

### DEC-04 — Removal semantics for the whole Foundation (Group A, OWNER APPROVED)

- **A. Title:** Removal semantics for the whole Foundation
- **B. Governing requirements:** 68 active requirements of CAP-131 (Integration removal contract), CAP-130 (Data portability and erasure); ledger: DL-92
- **Owner direction:** Owner direction of 2026-12-19, recorded as DL-184 (resolves X-3): removing BehavesWell Core removes active Core-owned configuration and authorization records; Core-owned operational artifacts are removed according to their governed lifecycle; native Home Assistant objects and independently owned Voice Evidence and Extended Intelligence data are preserved; historical Explainability evidence follows its separately governed retention and household-directed deletion; historical records never restore active authorization. DL-92's removal sentence needs the amendment in the ledger amendment table. Owner approval of 2026-12-19, recorded verbatim as DL-192: RM-1 to RM-8, the removal rules as revised to the Owner's direction of 2026-12-19, RM-9 (approved with DEC-05 in DL-190) and the DL-92 removal-sentence amendment approved; governed removal preserved, no unrelated household data deleted, nothing retained contrary to an approved deletion lifecycle; X-4 / OD-36 (Preservation Holds) preserved as an explicit deferred decision, with no resolution invented. Incorporated in the Foundation contract (Removal).
- **C. Current approved architecture:** Accepted: DL-45 parent removal, DL-92 (entry removal is not governed-record deletion), DL-47 retention, DL-136 erasure. Proposed at 5f2a03e: delete configuration, retain trust and records.
- **D. Proposed change:** Removal deletes configuration, recovery evidence, trust and Core's operational records; historical Explainability evidence follows its own retention and erasure; App and appliance data follow their own lifecycles.
- **E. Native mechanism and Native-First assessment:** async_remove_entry, Store.async_remove, entry-scoped device and entity cleanup, recorder.purge_entities (NF-15), persistent notification (NF-17). Native removal flow and cleanup; the pre-removal choice is a panel step because the native removal dialog has no options. Not a deviation.
- **F. Alternatives:**
  - Remove everything Core ever wrote: Contradicts DL-92 and DL-47; cannot reach backups or App and appliance data.
  - Matrix with household choice; default keep, inert and notified: Recommended: follows accepted DL-92 when no choice was made and never overrides a recorded erase choice.
  - Matrix with household choice; default erase: Honours removal intent most strongly but is irreversible and contradicts DL-92 unless amended.
  - Remove nothing: Leaves Core configuration and devices behind.
- **G. Recommendation:** Adopt the removal matrix as revised by the Owner direction: configuration (RM-1), recovery evidence (RM-2), Core's entities, devices, Repairs and labels (RM-3) and trust records (RM-4) are deleted when Core is removed; Core's governed operational records end with Core and are deleted, their explanatory content already held by Explainability (RM-5); the Core outbox is drained when possible and deleted, with undelivered records reported (RM-5); historical Explainability evidence stays with the Explainability service under its own retention and household-directed erasure (RM-5, RM-6); App and appliance data are deleted only on an explicit household request (RM-7, RM-8). Reinstall never re-applies configuration or authorization and never adopts historical evidence as active configuration.
- **H. Trade-offs:** Removal through the native page alone keeps history; the household must read the notification.
- **I. Failure and removal:** A failed deletion is named in the notification and never re-applied. Security: Retained trust records are inert; nothing is granted from them.
- **J. Release 1.0:** Required for CAP-131.
- **K. Release 2.0:** Pairing deleted; appliance data separately owned. Release 3.0: Each new Store declares its removal row.
- **L. Gold/Platinum:** docs-removal-instructions must describe every row.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-04: the removal matrix RM-1 to RM-8 and the removal rules as revised to my direction of 2026-12-19; RM-9 (the authorization revocation reference, approved with DEC-05 in DL-190); and the amendment of DL-92's removal sentence as listed in the ledger amendment table."
- **N. Required implementation tests:** Removal with each household choice and with none; Reinstall resurrects nothing; Native objects survive; Notification names residual data; Purge called only with Core entity_ids.
- **O. Open assumptions:** Whether recorder.purge_entities also removes long-term statistics (RM-3); OD-36 (Preservation Holds) for evidence under hold at erasure.

### DEC-05 — Recovery scope: every configuration store, never trust (Group A, OWNER APPROVED)

- **A. Title:** Recovery scope: every configuration store, never trust
- **B. Governing requirements:** 21 active requirements of CAP-009 (Configuration Recovery: Merged Places (P-09)), CAP-010 (Configuration Recovery: individual Places); ledger: no ledger entry amended
- **Owner direction:** Owner direction of 2026-12-19, recorded as DL-184: preserve the Owner-accepted P-09 behaviour and adapt its triggers to the D2 storage direction (native Area or Person deletion, configuration-store loss, interrupted operations, incomplete cleanup, corrupt configuration). Never recreate native Areas or People, never associate records with another native object because its name matches, keep stable identifiers, and require explicit household resolution where the native reference no longer exists. CONFIGURATION RECOVERY IS NOT AUTHORIZATION RECOVERY: never restore revoked grants, credentials, consent, voice authorization or native User privileges. X-1 stays the HA-DEV runtime gate. Owner approval of 2026-12-19, recorded verbatim as DL-190: DEC-05 and the authorization-restore integrity contract v0.2.0 approved; a restored consent record may support continued use of an existing, eligible Voiceprint, subject to valid authorization, and enrollment of a new Voiceprint requires renewed, Person-bound authorization confirmation; G-1 to G-3 remain implementation obligations; approval is not implementation acceptance. The contract is incorporated into the Operational Trust contract (Authorization restore integrity).
- **C. Current approved architecture:** OWNER ACCEPTED P-09 (DL-179): recovery of Merged Places after subentry deletion; individual Places unprotected (GAP-09).
- **D. Proposed change:** Recovery for every configuration record kind (Places, Merged Places, People), triggered by native-object deletion, Store loss and incomplete operations; whole-configuration restore after corruption; an explicit list of what is never restored.
- **E. Native mechanism and Native-First assessment:** Store helper; Repairs fix flows. Repairs fix flows and the Store helper. Not a deviation.
- **F. Alternatives:**
  - Merged Places only (today): Leaves Places and People unprotected; the subentry trigger disappears with DEC-03.
  - Every configuration record kind, never trust: Recommended.
  - Include htbw.trust: Rejected: configuration recovery is not authorization recovery.
- **G. Recommendation:** Extend the OWNER ACCEPTED Configuration Recovery Foundation to every record in htbw.household, keeping M-1 to M-4 semantics (snapshot, fingerprint, Repairs, explicit Restore or Remove permanently, validation, verification). Triggers: native Area or Person deletion, Store loss (C2), incomplete operations. Never restore revoked permissions, consent, credentials, provider access, voice authorization, delegated access or native User privileges. A native Home Assistant restore is not configuration recovery: the proposed authorization-restore integrity contract (authorization-restore-integrity.md, GAP-39, DL-188, DL-189) detects a restore through the native backup hooks, compares the restored trust with a revocation reference kept on the household's Connected Storage (outside Home Assistant backups), blocks known-revoked grants through the ordinary revocation lifecycle, and restores unknown cases as they were with a review notice. Under the Owner's restore model (DL-189), Voiceprints stay on Connected Storage outside Home Assistant backups, so a restore never recreates one; Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint, reusing the existing Contract A and Contract D lifecycle with no Voice Evidence-specific recovery records.
- **H. Trade-offs:** Evidence grows with records; bounded history stays at 20 events (M-3, technical debt).
- **I. Failure and removal:** No partial restore; Repairs keeps the case; evidence is never discarded by ignoring an issue. Security: Trust excluded; Person evidence erased with the Person.
- **J. Release 1.0:** Closes GAP-09.
- **K. Release 2.0:** n/a Release 3.0: New record kinds opt in by declaration.
- **L. Gold/Platinum:** repair-issues evidence for each subject.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-05: configuration recovery for Places, Merged Places and People as in the recovery table, keeping DL-179 M-1 to M-4, with the subentry trigger replaced; recovery never restores the listed authorization items. P-09 remains accepted for the current implementation until I accept the adapted behaviour at runtime. I also approve the authorization-restore integrity contract (authorization-restore-integrity.md, version 0.2.0), which applies the restore model I set out in DL-189: a restore marker written through Home Assistant's backup hooks; a revocation reference on the household's Connected Storage that records only trust heads, Core authorization revocations, household-policy narrowings, erasures and backup markers, never grants and no Voice Evidence-specific records; and a reconciliation gate, run before capability storage is provisioned again, that blocks known-revoked restored grants without waiting for acknowledgement, restores unknown cases as they were with a review notice, and keeps sensitive permissions inactive on contradictory, untrustworthy or unavailable evidence for the authorizations concerned. Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint; restored consent never recreates a deleted Voiceprint; known revocations are re-applied through the existing revocation and deletion lifecycles. I approve placing the revocation reference on Connected Storage for this use case only."
- **N. Required implementation tests:** P-09 tests unchanged and passing; Restore and Remove permanently per subject; Whole-configuration restore after C2; Trust never restored; Evidence generation consistency (question N); Authorization restore integrity scenarios 1 to 19 and the DL-189 acceptance criteria (authorization-restore-integrity.md section 13), as future HA-DEV verification and Owner acceptance gates; the requirements generated from the Operational Trust contract section Authorization restore integrity.
- **O. Open assumptions:** Whether Repairs fix flows run while the entry is in SETUP_ERROR (test in WP-13A; C2 depends on it); Whether Core can recreate a native Person through a supported Core API (People recovery assumes it cannot); Authorization restore integrity (GAP-39, DL-188): whether the pre-backup Store write is on disk before the Supervisor copies the folder, and the network-mount exclusion, to verify on HA-DEV; also restore ordering of Core and Apps and App data persistence (DL-189).

### DEC-09 — Explainability evidence memory: Core reconstruction and the optional Explainability App (Group B, OWNER APPROVED)

- **A. Title:** Explainability evidence memory: Core reconstruction and the optional Explainability App
- **B. Governing requirements:** 151 active requirements of CAP-090 (Decision Trace capture (write-time assembly, correlation, Room normalization)), CAP-091 (Explainability Record repository (SQLite in the optional Explainability App)), CAP-092 (Explanation presentation through Assist and governed historical retrieval), CAP-093 (Evidence Packages); amended: BW-REQ-1586, BW-REQ-1587, BW-REQ-1596, BW-REQ-1685; ledger: DL-92, DL-129, DL-137
- **Owner direction:** Owner direction of 2026-12-19, recorded as DL-184: Explainability is the Home's governed short-term and long-term evidence memory, a BehavesWell capability governed by BehavesWell, following the Voice Evidence precedent (bounded responsibility, explicit contracts, independent technical lifecycle where justified, governed access, defined retention and removal, performance as an acceptance criterion). It must stay useful after Home Assistant purges its history and traces, cover operational, configuration, identity and authorization, lifecycle and governance evidence, and preserve the Asset Intelligence change-audit model. Failure policy (X-2): sensitive actions requiring evidence stop safely when that evidence cannot be durably captured; ordinary authorized home control continues under its governed policy; external archive unavailability does not stop a sensitive action whose evidence is already durably committed locally. No live transactional database on network storage without a verified, explicitly approved justification; no new retention timeframe. Owner direction of 2026-12-19, second direction, recorded as DL-185: the Explainability App is optional and never a mandatory prerequisite; Core Explainability reconstructs on demand from available Home Assistant evidence, limited by source availability, preserving uncertainty; Extended Explainability adds a self-contained repository, indexed retrieval, longer household-governed retention and governed future intelligence access; reconstructed evidence is never represented as repository-backed; household-facing retention settings stay in Core and the App enforces them; native Home Assistant backup is the default with no BehavesWell scheduler; the outbox is used only when the App is configured; reconstruction never satisfies a durable-evidence requirement; the historical baseline is retention-bound (RD-4); Voice Evidence and Explainability follow one Specialized App Standard; the App is developed in this repository with independent boundaries. Owner direction of 2026-12-19, third direction, recorded as DL-186: the optional-App architecture, the one Specialized App Standard, native Home Assistant backup and the Concept A icon are accepted in principle; exact amendments still need the approval statements. RD-5 as directed: without the App, a sensitive action may proceed only if the responsible Core component durably commits the complete minimum evidence required by the action's governing audit and authorization contract; a configuration record alone is not sufficient unless it meets that requirement; reconstruction is never a substitute; with the App, the outbox may satisfy the requirement when its durability contract is met. RD-4 as directed: the smallest retention-bound baseline needed to interpret retained change records. Owner approval of 2026-12-19, recorded verbatim as DL-194: Core Explainability (always present) and Extended Explainability (the optional App, option B, outbox option E, native backup with a consistent snapshot; no live database on Connected Storage) approved, with the six availability states, Core fallback, evidence lifecycle, change-audit contract, retention-bound baseline, failure policy, RD-4 and RD-5 as directed in DL-186, LA-1 to LA-7 and the DL-92, DL-129 and DL-137 amendments, and the performance acceptance plan. The Foundation minimum durable-evidence envelope ME-1 to ME-10 is approved: the consistency check found it consistent with RD-5 and DEC-03, with no new material obligation. The App packaging and the outbox file are the Native-First deviations, for Extended Explainability only. Numeric thresholds are set after measurement; none is set. Incorporated in the Foundation contract (Explainability evidence memory).
- **C. Current approved architecture:** Accepted: DL-129 (Decision Trace persisted in Connected Storage; capture never stops a governed action; evaluation-triggered capture; diagnostic fallback; honest gaps), DL-137 (one SQLite repository residing in Connected Storage; household-configured retention; on-demand trace origin persisted), DL-92 (no copy of Recorder data), DL-73 (attribution). The previous DEC-09 revision (mandatory service, archives in Connected Storage, b4e76c2) is superseded by this revision.
- **D. Proposed change:** Core reconstruction always (Mode A); the optional Explainability App (SQLite) with a durable Core outbox (Mode B); native Home Assistant backup with a consistent snapshot; six availability states; complete evidence coverage with change semantics in Mode B; the failure policy as directed; a performance acceptance plan with proposed thresholds.
- **E. Native mechanism and Native-First assessment:** No native mechanism keeps governed evidence after Recorder purge (DL-129 verified); Home Assistant's state machine, Recorder, History, Logbook, automation traces and context identifiers support on-demand reconstruction within their own retention; Home Assistant Apps run separately managed, optional services under the Supervisor (the Voice Evidence App precedent: discovery, internal network, watchdog); App backups use the native backup options backup hot or cold, backup_pre, backup_post and backup_exclude (App configuration reference); the Store helper rewrites a whole file per save, so it offers no durable append queue. Mode A uses native Home Assistant sources only. No native mechanism holds governed evidence independent of Recorder purge; an App is Home Assistant's supported way to run a separate, optional service (Voice Evidence precedent); its backup uses the native App backup options; the outbox is a SQLite file because the Store helper has no append queue. The App and the outbox are material deviations under DL-175, scoped to Extended Explainability and named in the approval statement.
- **F. Alternatives:**
  - A. Embedded SQLite inside Home Assistant (Core opens the repository in the configuration directory): Least to install, but the repository shares Home Assistant's process, disk and failure domain; multi-year growth lands in every Home Assistant backup (against DL-137's backup-size sentence); long-horizon and Release 2.0 queries compete with the event loop's executor; retention and indexing work runs inside Home Assistant. Kept for the outbox only.
  - B. Optional BehavesWell Explainability App using SQLite (recommended for Extended Explainability): Separate process and lifecycle on the App's local storage; SQLite (DL-137) in WAL mode with full synchronous commits and a single writer; readers do not block the writer; no server to administer, no host packages; included in native Home Assistant backups through a consistent snapshot taken in backup_pre. Optional (DL-185): Core works without it. Limits: one writer (adequate for a household's write rate, to be measured); analytical scans share the process, so Release 2.0 workloads are bounded by the performance plan.
  - C. Dedicated BehavesWell Explainability service using PostgreSQL: Strong concurrency and analytical SQL, but a database server to operate inside the App: memory footprint, tuning, and major-version upgrades that need a dump and restore or pg_upgrade on household hardware. No evidence shows the household write rate needs it. Held as the measured fallback: the service interface hides the engine, so moving to C changes no contract.
  - D. Other: live SQLite on Connected Storage, Store-helper JSON segments, a time-series or analytical engine: Live database on network storage is rejected by Owner direction without a verified justification (NF-12, GAP-03); JSON segments give no transactions and scan-only retrieval; a time-series or columnar engine suits Release 2.0 analytics but not record retrieval and adds a second engine. No material advantage shown.
  - E. Durable local outbox in Core (Mode B only, evaluated with A to D): Exists only while the App is enabled: a bounded SQLite file in the configuration directory, written in an executor with full synchronous commits; the commit is the DURABLY COMMITTED point that gates sensitive actions in Mode B; delivered in order with idempotent, acknowledged upserts; deleted on acknowledgement and when the App is disabled. Not a repository: it answers no historical query, performs no analysis and cannot replace the App.
  - F. Core reconstruction only (Mode A, always present): Approved canon, not built (DL-129 clause 10, DL-73, DL-137 on-demand origin): explanations reconstructed on demand from Home Assistant evidence and Core's governed records, labelled by provenance, limited by Home Assistant's retention, with Unknown stated. Needs no App and no outbox. Not historically independent, so it does not satisfy DL-184's long-term evidence memory by itself; it is the household's default and the fallback whenever the App is absent or unavailable.
- **G. Recommendation:** Approve F as Core Explainability (Mode A) and option B with the outbox E as optional Extended Explainability (Mode B). Core always explains, reconstructing on demand from the evidence available and labelling every statement as repository-backed, Core record, reconstructed or unknown; it never presents reconstruction as repository-backed. The optional BehavesWell Explainability App, packaged like Voice Evidence and developed in this repository, holds a SQLite repository on its local storage, fed by Core's durable outbox with acknowledged, idempotent delivery; it is protected by native Home Assistant backup with a consistent SQLite snapshot prepared in backup_pre; no BehavesWell backup scheduler, no live database on Connected Storage. Six availability states, each with defined Core behaviour and household status. Records follow the change-audit contract (changed fields only, Asset Intelligence compatible) with the retention-bound baseline (RD-4). Sensitive actions require a committed governed record in either mode (X-2; RD-5). Retention settings stay in Core under DL-137, enforced by the App; no new timeframe. The performance thresholds are proposals the Owner sets after measurement.
- **H. Trade-offs:** Households without the App get explanations only as deep as Home Assistant's retained history; a second runtime to package, update and monitor for households that install it (the Voice Evidence pattern); App installation is a Supervisor feature, so Container installations use Mode A unless they run the image themselves; records not yet in a Home Assistant backup stored off the host are lost with the host (gap record); uninstalling the App removes its repository, which its documentation must state; PostgreSQL's analytical headroom is deferred until measurement shows it is needed.
- **I. Failure and removal:** As the availability states, failure policy, durability answers A to P and the failure model in section 25. Security: The App API is reachable only on the Supervisor internal network with an App-generated secret, discovered and rotated as Voice Evidence does; no client receives database credentials; records hold no credentials, biometric templates or secrets; retrieval governed by DL-130 and DL-34; reconstruction applies the same retrieval governance.
- **J. Release 1.0:** Mode A reconstruction with the Core features of CAP-090 to CAP-093; WP-30A evaluation and verification of the App backup and lifecycle UNKNOWNs, then WP-30B outbox, WP-30C App, WP-30D retention and backup consistency.
- **K. Release 2.0:** Extended Intelligence and Advanced Analytics consume authorized, read-only evidence through IF-11 evidence requests answered by Core; derived patterns and recommendations need their own governed retention before Release 2.0. Release 3.0: Record and segment formats are versioned; the service interface hides the engine.
- **L. Gold/Platinum:** Mode A adds no new entity rules; Core's reconstruction, outbox and App client run off the event loop (async-dependency, Platinum); diagnostics report the availability state, outbox depth, ingestion lag and last snapshot without record content; the App is outside the integration's Quality Scale (section 26 applies the Specialized App Standard).
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-09: Explainability as the Home's governed evidence memory in two modes. Core Explainability, always present, reconstructs explanations on demand from available evidence and labels every statement's provenance. Extended Explainability is the optional BehavesWell Explainability App, a Home Assistant App with a SQLite repository on its local storage (option B), fed by Core's durable outbox with acknowledged, idempotent delivery only while the App is enabled (E), protected by native Home Assistant backup with a consistent snapshot, never with a live database on Connected Storage. I approve the six availability states and the Core fallback, the evidence lifecycle, the change-audit contract and retention-bound baseline, the failure policy as I directed with RD-4 and RD-5 as I directed (DL-186), the amendments to DL-92, DL-129 clauses 1, 2, 7 and 11 and DL-137 as listed (LA-1 to LA-7), and the performance acceptance plan. Packaging Explainability as an App and the outbox file are the Native-First deviations this approval covers, both for Extended Explainability only. I will set the numeric thresholds after measurement."
- **N. Required implementation tests:** HA-independence acceptance test HI-1 (section 25.5): Mode B answers from retained evidence with Recorder, Logbook and traces purged; HI-2: Mode A answers labelled reconstructed or unknown, never repository-backed; Availability states: not installed, not configured, healthy, temporarily unavailable, recovering, incompatible; Performance plan PT-1 to PT-11 on the Reference Home host class; Outbox power-loss, corruption and backlog tests; duplicate and out-of-order delivery; Failure policy per action class, including STOP SAFELY gating at the durable commit in both modes; Asset Intelligence change-audit mapping round-trip; Retention and erasure across repository, indexes, baseline and outbox; Native backup and restore drill with the backup_pre snapshot, integrity and schema validation (GAP-18).
- **O. Open assumptions:** The household event rate and data volume (WP-30A measures them; no figure is assumed); Whether the Reference Home host meets the proposed thresholds with SQLite (WP-30A); Whether an App's /data is included in and restored from Home Assistant backups, and the backup_pre time limit (WP-30A on HA-DEV); Whether App data persists across App updates and is removed on uninstall (WP-30A on HA-DEV); Whether a household can leave one App out of automatic backups, and whether Core can see which backups contain the App; When EXCLUDE_DATABASE_FROM_BACKUP applies (NF-14); the outbox file name must not match it; The significance rule for measurement changes (Asset Intelligence groups snapshot changes); Retention for derived patterns and recommendations (Release 2.0; Owner decision RD-2); The minimum durable evidence per sensitive action class (GAP-38; defined in WP-30B).

### DEC-10 — IF-11 Extended Intelligence interface as a Release 1.0 deliverable (Group B, OWNER APPROVED)

- **A. Title:** IF-11 Extended Intelligence interface as a Release 1.0 deliverable
- **B. Governing requirements:** 49 active requirements of CAP-162 (Core-side Extended Intelligence boundary: versioned IF-11 contract, authorization, governed context, correlation, unavailable handling), CAP-160 (Extended Intelligence request/answer through a versioned interface); ledger: no ledger entry amended
- **Owner direction:** Owner approval of 2026-12-19, recorded verbatim as DL-195: Release 1.0 delivers the Core-side IF-11 interface contracts and a stub-tested Core implementation; the appliance is a Release 2.0 deliverable and is not implemented in Release 1.0. IF-11 with the twelve additions, the eight Release 1.0 contracts and the coding AI appliance boundary approved. The Release 1.0 interface stays dormant unless a compatible appliance is explicitly configured and authorized; Release 1.0 functions fully without Extended Intelligence; General Reasoning, Home Intelligence and Extended Intelligence stay separate. Stub-based acceptance covers contract compatibility, pairing and setup boundaries, credential handling, explicit authorization, unauthorized access rejection, unavailable appliance behaviour, failure isolation, no unintended fallback and no implied access to unrelated household data or capabilities. Incorporated in the Foundation contract (Extended Intelligence interface).
- **C. Current approved architecture:** Proposed IF-11 (master-architecture.md section 18), not approved.
- **D. Proposed change:** Twelve IF-11 topics reviewed, with additions: handshake, request identifier, identity band, authorization reference, versioned field allowlist, knowledge-source classes, cancellation, health probe, revocation acknowledgement, capture before disclosure, native pairing. Eight Release 1.0 contracts.
- **E. Native mechanism and Native-First assessment:** Assist and conversation agent as the entry point; injected aiohttp session. Assist and the conversation agent as the entry point; zeroconf discovery and a config flow for pairing; the injected aiohttp session. Not a deviation.
- **F. Alternatives:**
  - Define IF-11 now, implement the appliance in Release 2.0: Recommended.
  - Defer the interface to Release 2.0: Rejected: Release 2.0 would redesign Core authorization and Explainability.
- **G. Recommendation:** Approve IF-11 as a Release 1.0 deliverable with the twelve-topic additions and the eight Release 1.0 contracts, tested against a stub appliance. The appliance never reads Core storage or the archive; it asks for evidence through an authorized request. The coding AI appliance gets no pairing or household data unless the Owner authorizes a specific governed source.
- **H. Trade-offs:** A contract without a consumer until Release 2.0; contract tests use a stub appliance.
- **I. Failure and removal:** Typed unavailable, refused, insufficient_knowledge, timeout. Security: No unrestricted access between Core and the appliance; least data.
- **J. Release 1.0:** Core-side IF-11 interface contracts and a stub-tested Core implementation (DL-195); the interface stays dormant unless a compatible appliance is explicitly configured and authorized; Release 1.0 functions fully without Extended Intelligence.
- **K. Release 2.0:** The Extended Intelligence appliance implements the contract (DL-195). Release 3.0: Major-version negotiation rule.
- **L. Gold/Platinum:** inject-websession and async-dependency apply to the client.
- **M. Exact approval statement (for the Owner to make or amend):** "I approve DEC-10: IF-11 with the additions in the IF-11 review table and the eight Release 1.0 contracts, and the coding AI appliance boundary as stated."
- **N. Required implementation tests:** Stub-appliance contract tests for every IF-11 message; Revocation with and without acknowledgement; STOP SAFELY without local capture; Late result discarded.
- **O. Open assumptions:** DEC-02 timeout value; OD-100 Room-scoped authorization; GAP-05 coding AI appliance record.

### DEC-12 — Automation outputs, projection devices and Delivery Surface declarations (Group B, OWNER APPROVED)

- **A. Title:** Automation outputs, projection devices and Delivery Surface declarations
- **B. Governing requirements:** 126 active requirements of CAP-122 (Home Assistant automation interfaces (entities, events, actions)), CAP-082 (Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes)), CAP-081 (Communication and delivery lifecycle (the directive's 'messaging')); ledger: no ledger entry amended
- **Owner direction:** Owner approval of 2026-12-19, recorded verbatim as DL-196: the automation catalog AC-01 to AC-10, device anchoring and the event entity for outcomes approved, with AC-03 and AC-05 withheld and AC-04 (Asset At Risk) withheld until OD-98 is explicitly decided; its meaning is not defined. DEC-21 governed names (Room Environmental Status, Communication) preserved; existing Concierge and automation behaviour unchanged; Native Home Assistant first; no unsupported custom interface without explicit approval. Incorporated in the Foundation contract (Automation interface).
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

### DEC-24 — Approve the Foundation architecture as the design basis for implementation (Group C, OWNER APPROVED)

- **A. Title:** Approve the Foundation architecture as the design basis for implementation
- **B. Governing requirements:** 106 active requirements of CAP-013 (Foundation object model and stable identity), CAP-140 (Gold quality gate evidence (Platinum north star)); ledger: no ledger entry amended
- **Owner direction:** Owner approval of 2026-12-20, recorded verbatim as DL-198: the Foundation architecture at def35ef7a1f989b45f565cfd6a923c9ff355ae46 is the design basis for implementation; SUBSTANTIALLY COMPLETE; governance becomes exception-driven. Implementation needs a separate authorization per work package after the Owner accepts the Release 1.0 Implementation Baseline.
- **C. Current approved architecture:** No Foundation architecture approval.
- **D. Proposed change:** Approve the integrated Foundation (Groups A and B) as the design basis.
- **E. Native mechanism and Native-First assessment:** All of the above. Aggregate of the decisions above.
- **F. Alternatives:**
  - Approve as recommended: Recommended once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided.
  - Approve with amendments: Each amendment is applied to foundation.json and re-validated.
  - Reject: Foundational implementation stays paused.
- **G. Recommendation:** Approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md and foundation.json) once DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 are decided and ledger amendments LA-1 to LA-7 are approved; the Owner directions of DL-184 and DL-185 already settle X-2, X-3 and the optional App. OD-36 and OD-98 do not block it (DEC-24 readiness in the decision package). Then finalize the development sequence, starting with WP-13A.
- **H. Trade-offs:** None beyond the individual decisions.
- **I. Failure and removal:** n/a Security: n/a
- **J. Release 1.0:** Releases the proposed sequence for authorization.
- **K. Release 2.0:** Confirms the Release 2.0 boundary. Release 3.0: Confirms the extension rules.
- **L. Gold/Platinum:** n/a
- **M. Exact approval statement (for the Owner to make or amend):** "I approve the Foundation architecture (foundation-architecture.md, foundation-decision-package.md, and registers/foundation.json at commit def35ef7a1f989b45f565cfd6a923c9ff355ae46), as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 (DL-190 through DL-196), and read with DL-197, as the design basis for implementation. Where these documents differ, the Decision Ledger and accepted contracts prevail, followed by the decision package. This approval establishes the architecture baseline for refactoring existing BehavesWell Core implementations and completing the governed Release 1.0 scope. Open decisions remain governed and must be resolved before implementing the specific behavior they control. An unrelated open decision does not block implementation work whose requirements and contracts are already settled. This approval does not constitute runtime acceptance and does not authorize Production deployment, Production data deletion, Production migration, or Production configuration changes."
- **N. Required implementation tests:** blueprint.py validate --strict; Owner review of this package.
- **O. Open assumptions:** X-1 to X-5.
<!-- /generated:pkg_decisions -->

## 4. Group A: configuration, consistency, corruption, removal, recovery, People

### 4.1 Store boundaries

<!-- generated:pkg_stores -->
| Store | Owner | Holds | Why this boundary | File mode | Recovery | Removal |
|---|---|---|---|---|---|---|
| Household config entry | FR-02 | Installation settings, provider-connection settings (Connected Storage root, Voice Evidence App connection, IF-11 pairing in Release 2.0) and one initialization marker per Store. | Native lifecycle object; every update rewrites core.config_entries and fires the update listener, so it holds only rarely changed settings. | Home Assistant core file | Not by Core (Home Assistant backup) | Deleted by Home Assistant |
| htbw.household | FR-02 (partitions FR-03, FR-04) | Home identity, Places, Merged Places, vocabulary, commissioning state, Room Interaction, environmental authority, Delivery Surface declarations, and the Person partition: Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association, not authorization). A generation counter and the pending-operations list. | All configuration the household commissions and recovery may restore. One file means one commit for any configuration change, including the Person-to-Place and Person-to-surface references. | private=True (contains Person data) | Yes: every record kind (DEC-05) | Deleted (RM-1) |
| htbw.trust | FR-08 | Consent, grants and roles beyond native admin, General Questions authorization, external-resource authorizations, voice authorization, delegated access, private-delivery and escalation policy, Preservation Holds. Governed record with history (DL-92). | Authority that recovery must never restore, that must be audited with history, and whose failure must fail closed without stopping home control. | private=True | Never | Deleted at Core removal (RM-4, Owner direction) |
| htbw.merged_place_recovery (key unchanged) | FR-14 | Recovery evidence for every recoverable configuration record, the household generation it reflects, open recovery cases and the bounded event history (M-3). | DL-179 M-2 forbids evidence inside what it protects; the evidence must survive loss of htbw.household. The OWNER ACCEPTED key is kept and its schema is versioned forward rather than replaced. | private=True (now holds Person snapshots) | Is the recovery source | Deleted (RM-2) |
| htbw.truth, htbw.identity, htbw.stewardship, htbw.communication | FR-05, FR-07, FR-06/FR-13, FR-09 | Governed operational records with history (DL-92), unchanged by this resolution. | Operational state, not configuration; one Store per owning responsibility. | private=True where Person data is held | Never (records, not configuration) | Deleted at Core removal; explanatory content already in Explainability (RM-5) |
| Explainability repository (optional App) and Core outbox (Mode B) | FR-11, FR-15 | Explainability Records in the optional App's SQLite repository on its local storage; undelivered records in Core's bounded outbox while the App is enabled; protected by native Home Assistant backup (DEC-09). Without the App no Explainability repository exists. | Evidence memory, not configuration: different engine, write pattern, process, backup lifecycle and failure domain. | App storage (/data); outbox file in the configuration directory | Never restored as configuration or authorization; gaps recorded (DL-129 cl. 11) | Outbox: RM-5; repository: the App's lifecycle (RM-5); backups: Home Assistant (RM-6) |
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
| OP-10 | Integration removal | All Core Stores | Home Assistant removes the entry | async_remove_entry applies the removal matrix (Owner direction, DL-184) | A failed file removal is reported in a persistent notification; never re-applied on reinstall. |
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
| C10 | Explainability outbox unreadable or corrupt | Evidence cannot be durably committed; the failure policy applies (sensitive actions STOP SAFELY); Core's file is quarantined unchanged. | None to the old file | Fixable issue: start a new outbox after acknowledgement; a gap record follows (DL-129 clause 11). | New outbox; undelivered records in the quarantined file are reported |
<!-- /generated:pkg_corruption -->

### 4.4 Removal matrix

<!-- generated:pkg_removal -->
| ID | Category | Owner | Physical storage | Removal | Retention authority | Notice or consent | Cleanup | Verification | Residual data |
|---|---|---|---|---|---|---|---|---|---|
| RM-1 | Active configuration | Core (FR-02) | Household config entry; htbw.household | Deleted at removal | None: configuration has no retention | Prepare-to-remove summary in the panel; docs-removal-instructions | Home Assistant deletes the entry; async_remove_entry calls Store.async_remove | Removal test: files gone, native objects intact; reinstall test: nothing resurrected | Home Assistant backups (NF-14) |
| RM-2 | Recovery evidence | Core (FR-14) | htbw.merged_place_recovery | Deleted at removal | None: its purpose ends with the configuration, and it holds Person snapshots | As RM-1 | Store.async_remove in async_remove_entry | As RM-1 | Home Assistant backups |
| RM-3 | Operational entities | Core (FR-12, FR-16) | Device and entity registries; Repairs; labels Core created | Home Assistant removes the entry's devices and entities; Core deletes its Repairs issues and the labels it created that nothing else uses | Recorder keeps past states under its own purge settings | Summary states that entity history stays unless purged | Optional household choice before removal: recorder.purge_entities for Core entities (NF-15) | Registry assertions; purge called with Core entity_ids only | Recorder history if not purged; long-term statistics (to verify) |
| RM-4 | Trust records | Core (FR-08) | htbw.trust | Deleted at Core removal (Owner direction) | None after removal: authorization ends with Core; its history is Explainability evidence (category C) | Prepare-to-remove summary names what is deleted; persistent notification after removal (NF-17) | Store.async_remove in async_remove_entry | Removal test: file gone; reinstall test: no grant, consent, voice authorization or association is re-applied | Home Assistant backups |
| RM-5 | Explainability history and governed records | Core (FR-05, FR-06, FR-07, FR-09, FR-11); optional Explainability App | htbw.truth, htbw.identity, htbw.stewardship, htbw.communication; Core outbox (Mode B); App repository | Core's governed operational records and the outbox end with Core and are deleted (the outbox is drained first when the App is reachable). Historical Explainability evidence stays in the App under the retention Core last mirrored, with household-directed erasure through the App. Uninstalling the App is expected to remove its repository (to verify, WP-30A); its documentation warns first | DL-137 household-configured retention for Explainability; Preservation Holds (OD-36) | Summary states that Explainability history remains under its retention and how to erase it; undelivered outbox records are reported | Store.async_remove for the four Stores; outbox drain then delete; erasure request to the App only when the household asks | Files gone; outbox drained or its loss recorded; App still enforces retention; reinstall adopts nothing as configuration or authorization | Home Assistant backups; the App repository until retention, erasure or App uninstall |
| RM-6 | Connected Storage archives | None in Release 1.0 (no BehavesWell archive); Home Assistant for backups the household stores there | Home Assistant backup locations the household chose, possibly on Connected Storage | BehavesWell writes no archive to Connected Storage in Release 1.0 (DL-185: native backup); Home Assistant backups the household stores there are never deleted by BehavesWell | Home Assistant backup retention, set by the household; DL-137 for the live repository | Erasure confirmation states that copies in existing backups age out by the household's backup rotation | None by BehavesWell; the household's backup rotation | No BehavesWell files in Connected Storage outside the Voice Evidence branch | Home Assistant backups, NAS snapshots and the household's NAS backups |
| RM-7 | Separately owned App data | Voice Evidence App | App storage and the App's branch of Connected Storage | Core removal never deletes it | The App's own lifecycle | Summary says Voiceprints stay with the App | Optional household choice: Core sends an IF-07 deletion request for Core-associated Voiceprints; the App confirms | App confirmation recorded before removal | Everything not requested; App backups |
| RM-8 | Separately owned appliance data | Extended Intelligence appliance (Release 2.0) | Appliance-local | Core removal deletes the pairing, which ends access; appliance data stays | The appliance's own lifecycle | Summary says the appliance keeps its knowledge | Optional IF-11 deletion request | Pairing absent; appliance acknowledgement if requested | Appliance knowledge store |
| RM-9 | Authorization revocation reference | Core (FR-08) | Connected Storage, HTBW namespace branch (DEC-05, DL-190; GAP-39) | Deleted at integration removal, and when the household removes HTBW's Connected Storage selection after confirmation | None: lives for the trust lineage; holds identifiers only | Included in the prepare-to-remove summary | async_remove_entry deletes the branch when the storage is reachable; otherwise Repairs names the residual file | Removal test: branch gone; reinstall creates a new lineage and ignores any residual reference | Household-made copies of its own storage |

- Native Areas, Floors, Persons, Users, labels Core did not create and other integrations' devices are never removed.
- Core removal deletes active configuration (RM-1), recovery evidence (RM-2) and authorization records (RM-4), and ends Core's governed operational records with their lifecycle (RM-5) (Owner direction, DL-184).
- Historical Explainability evidence follows its own retention and household-directed erasure, independently of Core removal; retention never silently overrides a household erasure request.
- Historical evidence never restores active authorization; reinstall never re-applies configuration or trust and never adopts history as configuration.
- Removing Core never authorizes deleting Voice Evidence, Explainability service or appliance data; only an explicit household request does.
- Distinct operations: Core removal, historical evidence retention, household-directed erasure, reinstallation, configuration recovery (DEC-05), authorization recovery (never automatic) and App and appliance lifecycles (RM-7, RM-8).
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
| Identity evidence | Explainability | FR-07 (Identity Assertions in htbw.identity, short retention) | Core | Identity Assertions in htbw.identity (short retention); captured into Explainability as evidence, never configuration or authorization. |
| Voiceprint associations (identity association) | Household (Person partition) | FR-04; Voiceprints in App storage (FR-07) | Enrollment flow (OP-08) | Core-minted voice subject identifier to Person: says whose voice it is, confers no authority. Recovered only with explicit household confirmation; the App holds the Voiceprint. |
| Voice authorization | Trust | FR-08 | Admin; the Person with consent | Whether a voice-identified Person may act or receive private content by voice. Never recovered (DEC-05). |
| Delegated access | Trust | FR-08 | Admin; the delegating Person | Never recovered. |
| Messaging preferences | Household (Person partition) | FR-04 | The Person | Channels, quiet hours, preferred surfaces; private-content eligibility is trust policy. |
| Person Environmental Requirements | Household (Person partition) | FR-04 | The Person; admin with consent | Sensitive: redacted in diagnostics; no entity without DEC-20. |
| Personal device associations (identity association) | Household (Person partition) | FR-04 (DL-56) | The Person; admin with the Person's recorded consent | Which Person a phone, watch, tablet or BLE tag belongs to. Confers no authority and contributes no identity evidence without a current authorization in htbw.trust. Recovered only with explicit household confirmation (approved with the table, DL-193; GAP-40, DL-187). |
| Identity-evidence authorization | Trust | FR-08 (DL-56) | The Person (self); proxy only through a DL-57 grant (fails closed) | One record per Person, evidence source and purpose (enrollment, recording retention, presence, room context, identity evidence, historical attribution), each with history; never bundled; never recovered; reconciled against the revocation reference after a native restore (DEC-05 approved, DL-190; row approved with the table, DL-193; GAP-40, DL-187). |
<!-- /generated:pkg_people -->

## 5. Group B: Explainability, Extended Intelligence, automation

### 5.1 Explainability durability (questions A to P)

<!-- generated:pkg_durability -->
| Q | Question | Answer | Owner target |
|---|---|---|---|
| A | What is authoritative? | With the App (Mode B): the App repository is authoritative for history from ingestion; before that, the durably committed outbox entry is the record (same record identifier); backup snapshots are copies. Without the App (Mode A): no Explainability repository exists; Core's governed records (DL-92) are authoritative for what they hold, and reconstruction is labelled as such. One logical repository (DL-137). | — |
| B | When is a record durable? | DURABLY COMMITTED when the outbox transaction commits with full synchronous writes on the host's local disk (power-loss test required); INGESTED when the App acknowledges its own committed transaction; ARCHIVED when a consistent snapshot containing it is taken for a native Home Assistant backup (backup_post ran). In Mode A the durability of sensitive-action evidence is the owner's governed record commit (RD-5). | — |
| C | Host fails before archival? | Records not in a Home Assistant backup stored off the host are lost with the host. After restore a gap record covers the interval from the restored snapshot to the outbox's oldest held record (DL-129 clause 11). A separate process on the same host is not physical failure protection. | — |
| D | Connected Storage, backup destination or App unavailable? | App unavailable: Core explains in Mode A, labelled, and the outbox buffers; Repairs once the condition persists past the Owner's threshold. Backup destination unavailable: Home Assistant reports its own backup failure; Core's readiness shows the last snapshot time. No action stops for either when its evidence is already committed. | yes |
| E | Maximum unarchived exposure? | Exposure to host loss is the time since the last Home Assistant backup containing the App was stored off the host; the household sets its backup schedule in Home Assistant; Core shows the last snapshot time. | yes |
| F | How are backup snapshots created? | backup_pre runs the App's snapshot command: the SQLite Online Backup API (or VACUUM INTO) through the App's single writer writes /data/backup/explainability.snapshot.db and fsyncs it; backup_exclude omits the live database and its -wal and -shm files; backup_post deletes the snapshot. Fallback: backup cold. No separate archive segments in Release 1.0. | yes |
| G | How is backup and restore confirmed? | The snapshot command verifies the snapshot (integrity check) before backup_pre returns success; on start after a restore the App runs an integrity and schema compatibility check, promotes the snapshot, reports RECOVERING, accepts redelivery, then HEALTHY. | yes |
| H | Duplicate archives? | Delivery: the record identifier is the idempotency key; a repeat is acknowledged without a second row, so redelivery after a restore is safe. | — |
| I | Interrupted writes? | Outbox and repository use transactions; the snapshot is a consistent copy, never a file copy of the live database; interrupted delivery resumes from the oldest unacknowledged record. | — |
| J | Integrity? | Outbox and repository integrity checks at start and on each snapshot; a failure raises Repairs and a gap record; corrupt files are quarantined, never silently replaced. | yes |
| K | Retention? | Per record class under DL-137's household-configured retention, set in Core and enforced by the App: expiry deletes the record from the repository, its indexes, baseline and derived artifacts and leaves a Tombstone; copies in existing backups age out by the household's backup rotation, stated in the panel. | yes |
| L | Sensitive evidence? | Records hold governed references and minimal content, never credentials, biometric templates or raw audio; Person-private fields are marked for redaction on retrieval; sensitive values are represented safely. | — |
| M | Backups? | Native Home Assistant backup owns scheduling, destination and restore; the App contributes a consistent snapshot (F); the live files are excluded; Core's outbox is inside Home Assistant backups and bounded; Core shows the repository size so it is never a silent backup-size driver; backup copies age out by the household's rotation, stated honestly. | — |
| N | Retrieval? | Mode B: Core retrieves through the App's retrieval and explanation interfaces and completes from reconstruction where the repository is silent, labelling each statement. Mode A: reconstruction only. The outbox is never queried as a repository. | — |
| O | Removal? | RM-5 and RM-6. | — |
| P | Extended Intelligence access? | The appliance never has repository access. It asks Core through an authorized IF-11 evidence request; Core asks the App (or reconstructs in Mode A) for the minimal records, redacts them for the purpose and records the disclosure. | — |

**Numeric targets the Owner sets (none invented):** Outbox backlog bound (records or bytes); Availability persistence before Repairs (App temporarily unavailable); Performance thresholds PT-1 to PT-11 (proposals in section 25.10); Retention per record class (DL-47 classes; unchanged, household-configured); Integrity check frequency beyond start and snapshot.
<!-- /generated:pkg_durability -->

### 5.2 Explainability failure policy

Policy words: CONTINUE, DEGRADE, STOP SAFELY, RECOVER, EXPLAIN.

<!-- generated:pkg_policy -->
| Action class | Evidence cannot be durably committed (either mode) | App unavailable or recovering, or backup unavailable | Outbox backlog full (Mode B) | Afterwards | Basis |
|---|---|---|---|---|---|
| Ordinary home control | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER: gap record; outbox catch-up (Mode B) | DL-129 clause 2; Owner direction DL-184; an absent App never stops it (DL-185) |
| Identity-sensitive actions | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | Owner direction, DL-184 (X-2); amends DL-129 clause 2; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |
| Private information access | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | Owner direction, DL-184 (X-2); amends DL-129 clause 2; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |
| Messaging | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER | DL-129 clause 2; the Communication record itself is committed before deferred delivery (DL-142), and its failure STOPS deferred delivery SAFELY; an absent App never stops it (DL-185) |
| Automation-facing evaluations | CONTINUE | CONTINUE | DEGRADE: evaluation references omitted | RECOVER | Entity state is the output; the trace is supplementary; an absent App never stops it (DL-185) |
| Extended Intelligence requests | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | New rule in IF-11 (DEC-10): household data never leaves Core without a captured record; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |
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
| AC-01 | Room Environmental Status | sensor (enum) on a Place service device | CAP-008, CAP-050; DL-61 | sensor entity; DeviceEntryType.SERVICE device placed in the Place's Area | FR-05 evaluation of Room declarations | Whether the Room is within its declared environment | Inherits its inputs' freshness; stale inputs give unknown | unknown when inputs are stale or missing; unavailable when Core is not loaded | Room scope; visible to every Home Assistant user | Record reference in an unrecorded attribute (NF-10) | devices, entity-unique-id, has-entity-name, entity-translations, entity-unavailable, icon-translations | Created when a Place declares environmental authority; removed with the Place or the integration | APPROVED (DL-196); not built |
| AC-02 | Room environmental completeness | diagnostic sensor on the Place service device | CAP-008 | sensor with entity_category diagnostic | FR-05 | Share of declared sources currently reporting | Live | unavailable when Core is not loaded | Room scope | None needed | entity-category, entity-disabled-by-default | As AC-01 | APPROVED (DL-196); not built |
| AC-03 | Person environmental evidence | Not exposed | CAP-024; DEC-20 (open) | No per-user entity visibility exists in Home Assistant | FR-04, FR-05 | n/a | n/a | n/a | An entity would reveal a Person's requirements to every user | Available through authorized Assist answers only | EXEMPT: no entity | n/a | WITHHELD PENDING DEC-20 (DL-196) |
| AC-04 | Asset At Risk | binary_sensor (device class problem) on the Asset Device | CAP-061; OD-98 (open) | binary_sensor | FR-06 | Not defined: withheld until OD-98 is decided | Inherits inputs | unknown when inputs are stale | Household scope | Record reference in an unrecorded attribute | entity-device-class, devices, stale-devices | With the Asset Device | WITHHELD until OD-98 is explicitly decided (DL-196); meaning not defined |
| AC-05 | Identity resolution status | Not exposed | CAP-030; DL-36 | Native person entities remain the presence surface | FR-07 | n/a | n/a | n/a | Entities cannot be limited to authorized users, so an identity entity would disclose to all | n/a | EXEMPT: no entity | n/a | WITHHELD (DL-196) |
| AC-06 | Communication outcome | event entity on the household service device | CAP-081; DL-142 | event entity (NF-7); notify has no acknowledgement (NF-6) | FR-09 | Event types: delivered to surface, failed, escalated, expired | Momentary | unavailable when Core is not loaded | Audience class only, never content or Person identity | Communication reference in an unrecorded attribute | entity-translations, exception-translations | With the integration | APPROVED (DL-196); not built |
| AC-07 | Operational readiness | diagnostic sensors and binary_sensors on the household service device | CAP-113; DL-41 | Diagnostic entities plus Repairs | FR-16 | Connected Storage state, archive backlog count and age, App connection, recovery protection | Live | unavailable when Core is not loaded | Household scope | None needed | entity-category, diagnostics, repair-issues | With the integration | APPROVED (DL-196); not built |
| AC-08 | Send a Communication | action htbw.send_communication | CAP-081, CAP-122 | Action registered in async_setup with SupportsResponse; ServiceValidationError and HomeAssistantError (NF-8) | FR-09 with FR-08 policy | Returns the Communication identifier | n/a | Typed errors | Person audiences governed by trust policy | Every call recorded | action-setup, action-exceptions, exception-translations | With the integration | APPROVED (DL-196); not built |
| AC-09 | Repairs issues | Native issue registry | CAP-113 | Repairs | FR-16 | Conditions that need the household | Live | n/a | Admin | Issue text | repair-issues | Deleted on removal | IMPLEMENTED (P-09) |
| AC-10 | Asset measurements and maintenance | sensors on Asset Devices adopted from Asset Intelligence | CAP-061; #222 | sensor entities | FR-13 | As the migrated entities | As source | unknown when stale | Household scope | Record references | As AC-04 | Governed migration (VIEW-L) | APPROVED (DL-196); not built |
<!-- /generated:pkg_catalog -->

## 6. Group C: integrated readiness for DEC-24

Groups A and B were checked against each other, and again after the revision of 2026-12-19.
Explainability Records reference Place and Person identifiers that stay stable through recovery. Trust
revocation reaches IF-11. The removal matrix covers the outbox, the service repository and the archive.
The failure policy uses the same fail-closed rule as trust corruption. No contradiction remains between
the groups. The items below are open choices, settled directions or existing open decisions; readiness
is assessed in section 19.

<!-- generated:pkg_readiness -->
| Area | Integrated support |
|---|---|
| Places | htbw.household; OP-01 to OP-04; recovery extended; accepted behaviours preserved |
| People | Person partition plus trust boundary (DEC-08); erasure OP-06 |
| Messaging | Preferences in the Person partition, policy in trust, records in htbw.communication; AC-06, AC-08 |
| Identity | Voice subject association in the Person partition, voice authorization in trust (OP-08); identity never exposed as an entity (AC-05) |
| Environmental authority | htbw.household; AC-01, AC-02; Person outputs withheld (AC-03) |
| Evidence and Explainability | Core reconstruction (Mode A) and the optional App with outbox (Mode B, DEC-09); six availability states; evidence lifecycle; change-audit contract; durability A to P; failure policy as directed; stable Place and Person identifiers keep records resolving |
| Recovery | DEC-05 adaptation; configuration recovery never restores authorization |
| Asset absorption | OP-11; AC-04, AC-10; governed migration unchanged |
| Removal | Removal matrix RM-1 to RM-9 and the removal rules, approved (DL-192) |
| External Storage | No BehavesWell archive in Release 1.0; native Home Assistant backup to the household's chosen location; RM-6 |
| Automation | Catalog AC-01 to AC-10 approved with AC-03, AC-04 and AC-05 withheld (DL-196) |
| Release 2.0 | IF-11 additions; evidence request; no archive access; trust revocation reaches the appliance |

**Remaining contradictions and open choices:**

| ID | Contradiction | Resolution |
|---|---|---|
| X-1 | P-09 acceptance covers recovery after Merged Place subentry deletion; DEC-03 removes subentries. The machinery is reused, but the adapted trigger needs new Owner runtime acceptance after implementation. | Owner direction (DL-184): P-09 preserved, triggers adapted; X-1 stays the HA-DEV runtime acceptance gate after implementation; DEC-03 approved (DL-191) with the adapted trigger requiring separate Owner runtime acceptance after implementation |
| X-2 | DL-129 clause 2 says trace persistence never stops a governed action; STOP SAFELY for identity-sensitive actions and private disclosure would amend it. | Resolved by Owner direction (DL-184): STOP SAFELY for sensitive actions when evidence cannot be durably committed; the DL-129 clause 2 wording amendment needs approval; RD-5 as directed (DL-186); minimum evidence per sensitive action to define (GAP-38) Amendment approved and the ME-1 to ME-10 envelope approved (DL-194). |
| X-3 | DL-92 says entry removal is not governed-record deletion; the directive warns that retention must not override removal intent. | Resolved by Owner direction (DL-184): removal deletes configuration and authorization; the DL-92 removal amendment needs approval DL-92 removal amendment approved (DL-192). |
| X-4 | Preservation Holds (OD-36) are open, but removal, retention and compaction depend on them. | OD-36 stays open; affects erasure and retention under hold in WP-30D, not DEC-24; preserved by the Owner as an explicit deferred decision with DEC-04 (DL-192); no resolution recorded |
| X-5 | At Risk meaning (OD-98) is open; AC-04 can be built but not given meaning. | OD-98 stays open; affects AC-04 meaning, not DEC-24; AC-04 withheld until OD-98 is explicitly decided (DL-196) |
| X-6 | Complete evidence coverage (manual operations, measurements, configuration changes) conflicts with DL-129 clause 7 (no trace without a governed evaluation) and must be reconciled with DL-92 and DL-46 (no copy of Recorder data). | Ledger amendments LA-3 and LA-4: change records of governed resources hold governed meaning (changed fields, actor, source, correlation, outcome), not a Recorder stream; Owner approval in DEC-09 Approved (DL-194). |
| X-7 | DL-129 clause 1 and DL-137 place the live Explainability database in Connected Storage; the Owner directs no live transactional database on network storage without an approved justification. | Ledger amendments LA-1 and LA-5: the live repository is local to the optional App and protected by native Home Assistant backup; Owner approval in DEC-09 Approved (DL-194). |
| X-8 | DL-137 provides exactly one durable Explainability repository and persists every on-demand trace; with the App optional (DL-185), a household without it has no repository, and durable evidence for sensitive actions must come from somewhere other than the outbox. | Ledger amendment LA-7 narrows DL-137 for Mode A; RD-5 names the owning responsibility's governed record (DL-92) as the durable evidence in Mode A; Owner approval in DEC-09 Approved (DL-194). |
| X-9 | DEC-05 excludes htbw.trust from Core configuration recovery and DL-186 (C) says revoked authorization is never restored, but a native Home Assistant restore returns htbw.trust to the backup's state and could reactivate a withdrawal or revocation made after the backup. | Resolved: DEC-05 approved by the Owner (DL-190); authorization-restore integrity contract v0.2.0 incorporated into the Operational Trust contract (BW-REQ-2005 to BW-REQ-2042; GAP-39). Numbered X-6 in error from DL-187 to DL-190; renumbered X-9. |
<!-- /generated:pkg_readiness -->

## 7. Requirements coverage and the eight amendments

Coverage is unchanged by this package (the counts were verified against `5f2a03e` and again on
2026-12-19); approving the amendments changes the governing text, not the requirement IDs (DL-182
rule 6). The four DEC-03 amendments are retained unchanged; the four DEC-09 amendments are revised to
the service and outbox model. The DEC-09 revision also needs ledger-level amendments whose clauses carry
no AMENDMENT REQUIRED requirement; they are listed in section 7.1.

<!-- generated:pkg_coverage -->
| Release 1.0 coverage | Requirements |
|---|---|
| HOME | 2141 |
| HOME, CONDITIONAL ON A DECISION | 19 |
| NOT ASSESSABLE (DEFINITION GAP) | 102 |

Total Release 1.0: 2262. Amendments by decision: . Every AMENDMENT REQUIRED requirement appears in the amendment table above (checked by blueprint.py validate).
<!-- /generated:pkg_coverage -->

<!-- generated:pkg_amendments -->
#### BW-REQ-1586 — AMENDMENT (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 1
- **Current text:** Authoritative location: the single Explainability repository (DL-137), held by the optional BehavesWell Explainability App on its local storage, outside Home Assistant's configuration directory and never on Connected Storage. While the App is enabled, Core captures through a durable local outbox, which is a delivery mechanism, not a second repository. Without the App, Core reconstructs explanations on demand and keeps no Explainability repository. Native Activity and Logbook are never the authoritative Decision Trace; no second Explainability model, no second Recorder and no HTBW Activity responsibility or store is created.
- **Proposed text:** Authoritative location: the single Explainability repository (DL-137), held by the optional BehavesWell Explainability App on its local storage, outside Home Assistant's configuration directory and never on Connected Storage. While the App is enabled, Core captures through a durable local outbox, which is a delivery mechanism, not a second repository. Without the App, Core reconstructs explanations on demand and keeps no Explainability repository. Native Activity and Logbook are never the authoritative Decision Trace; no second Explainability model, no second Recorder and no HTBW Activity responsibility or store is created.
- **Rationale:** Owner directions: no live database on network storage (X-7); the App is optional (DL-185); the Voice Evidence precedent for a separately run service; replaces the Storage-helper wording already superseded by DL-137's SQLite repository.
- **Disposition:** REVISED to the optional App (DL-185)
- **Approval status:** OWNER APPROVED (DL-194); applied as listed
- **Owner approval:** "Approve the amended DL-129 clause 1 (ledger amendment LA-1) as proposed in DEC-09."

#### BW-REQ-1587 — AMENDMENT (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 2
- **Current text:** Durable capture is the local outbox commit (DURABLY COMMITTED) where the optional Explainability App is enabled, and the owning responsibility's governed record commit (DL-92) for sensitive actions where it is not; reconstruction never counts as durable capture. Connected Storage absence or outage, App unavailability and backup unavailability delay ingestion or backup only: reported, never rendered as a trust, identity or permission failure, and never stopping the governed action, non-action, suppression or refusal. Where evidence cannot be durably committed, ordinary home control, messaging and automation-facing evaluations continue with a gap record; identity-sensitive actions, private information access and Extended Intelligence requests stop safely. An absent App never stops an ordinary function, and a sensitive action whose evidence is durably committed is never stopped by App or storage unavailability.
- **Proposed text:** Durable capture is the local outbox commit (DURABLY COMMITTED) where the optional Explainability App is enabled, and the owning responsibility's governed record commit (DL-92) for sensitive actions where it is not; reconstruction never counts as durable capture. Connected Storage absence or outage, App unavailability and backup unavailability delay ingestion or backup only: reported, never rendered as a trust, identity or permission failure, and never stopping the governed action, non-action, suppression or refusal. Where evidence cannot be durably committed, ordinary home control, messaging and automation-facing evaluations continue with a gap record; identity-sensitive actions, private information access and Extended Intelligence requests stop safely. An absent App never stops an ordinary function, and a sensitive action whose evidence is durably committed is never stopped by App or storage unavailability.
- **Rationale:** Owner directions X-2 (DL-184) and DL-185 clause 12. The accepted CONTINUE guarantee stands for storage, App and backup outages; the stop applies only when no durable commit is possible.
- **Disposition:** REVISED to the optional App (DL-185)
- **Approval status:** OWNER APPROVED (DL-194); applied as listed
- **Owner approval:** "Approve the amended DL-129 clause 2 (ledger amendment LA-2)."

#### BW-REQ-1825 — AMENDMENT (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 2
- **Current text:** A Place configuration record is created in htbw.household only when the household commissions and saves configuration, never merely because an Area appears or joins a merge; the household-facing status of an Area with none is No BehavesWell Setup Yet, a commissioning status, not an error.
- **Proposed text:** A Place configuration record is created in htbw.household only when the household commissions and saves configuration, never merely because an Area appears or joins a merge; the household-facing status of an Area with none is No BehavesWell Setup Yet, a commissioning status, not an error.
- **Rationale:** Same rule; the record moves from a Room subentry to htbw.household.
- **Disposition:** RETAINED unchanged: consistent with the Owner's D2 direction (DL-184)
- **Approval status:** OWNER APPROVED (DL-191); applied as listed
- **Owner approval:** "Approve the amended DL-162 sentence 2."

#### BW-REQ-1827 — AMENDMENT (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 4
- **Current text:** It is persisted as one Merged Place record in htbw.household (DEC-03), never a parallel persistence subsystem; its Floor is read live from its members and never stored (DL-125 sections 2 and 9).
- **Proposed text:** It is persisted as one Merged Place record in htbw.household (DEC-03), never a parallel persistence subsystem; its Floor is read live from its members and never stored (DL-125 sections 2 and 9).
- **Rationale:** Same rule; the record moves from a Merged Room subentry to htbw.household.
- **Disposition:** RETAINED unchanged: consistent with the Owner's D2 direction (DL-184)
- **Approval status:** OWNER APPROVED (DL-191); applied as listed
- **Owner approval:** "Approve the amended DL-162 sentence 4."

#### BW-REQ-0143 — AMENDMENT RESOLVING A RESIDUAL (DEC-03)

- **Source:** docs/contracts/room-configuration-contract.md, Failure and degradation behavior > Merged Place recovery after unexpected deletion (DL-179)
- **Current text:** Not guaranteed: recovery of a Place or Merged Place whose configuration was lost before protection began, and a complete Change Record of recovery (Configuration history below; the recovery event history is interim). Recovery of an individual Place's configuration is provided by the Configuration Recovery Foundation (DEC-05).
- **Proposed text:** Not guaranteed: recovery of a Place or Merged Place whose configuration was lost before protection began, and a complete Change Record of recovery (Configuration history below; the recovery event history is interim). Recovery of an individual Place's configuration is provided by the Configuration Recovery Foundation (DEC-05).
- **Rationale:** Room subentries no longer exist, and DEC-05 extends recovery to individual Places.
- **Disposition:** RETAINED unchanged: consistent with the Owner's D2 direction (DL-184)
- **Approval status:** OWNER APPROVED (DL-191); applied as listed
- **Owner approval:** "Approve the amended Room Configuration contract paragraph."

#### BW-REQ-1836 — AMENDMENT RESOLVING A RESIDUAL (DEC-03)

- **Source:** docs/governance/decision-ledger.md, DL-162 sentence 21
- **Current text:** Residuals (not decided here): whether Areas with no native Floor may merge with one another (the implementation refuses them, pending Owner confirmation); how a constituent's later native Floor move is resolved (reported as needing attention, never dissolving the Merged Place); and partial membership editing (ui-patterns.md section 23 Composite Edit). A Merged Place can no longer be deleted from the Integration page, because it is not a config subentry (DEC-03); its unexpected loss is handled by DEC-05 recovery.
- **Proposed text:** Residuals (not decided here): whether Areas with no native Floor may merge with one another (the implementation refuses them, pending Owner confirmation); how a constituent's later native Floor move is resolved (reported as needing attention, never dissolving the Merged Place); and partial membership editing (ui-patterns.md section 23 Composite Edit). A Merged Place can no longer be deleted from the Integration page, because it is not a config subentry (DEC-03); its unexpected loss is handled by DEC-05 recovery.
- **Rationale:** The fourth residual disappears with subentries; the other three are unchanged.
- **Disposition:** RETAINED unchanged: consistent with the Owner's D2 direction (DL-184)
- **Approval status:** OWNER APPROVED (DL-191); applied as listed
- **Owner approval:** "Approve the amended DL-162 sentence 21."

#### BW-REQ-1596 — COMPATIBLE; SCOPE NARROWS (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-129 clause 11
- **Current text:** 11. External-storage outage produces an honest coverage-gap record on recovery, never fabricated traces. When Connected Storage returns after an outage, Explainability creates a durable recovery/gap record identifying the affected interval with only the temporal precision the evidence actually supports (a known last-successful write, or a Truth-held storage-unavailable Fact, where either exists) — it never invents an exact boundary it does not have evidence for, and it never retroactively fabricates traces for the gap. A later question about an event inside that interval is answered honestly: durable Explainability coverage was unavailable for that interval, and HTBW may attempt the clause-10 diagnostic fallback from surviving evidence, never presented as the missing historical trace. Where the optional Explainability App is enabled, an App, Connected Storage or backup outage delays ingestion or backup without creating a coverage gap; a gap record is created only for intervals with no durable commit, or for records lost with the host or a restore before an off-host backup held them.
- **Proposed text:** Unchanged text, with one added sentence: Where the optional Explainability App is enabled, an App, Connected Storage or backup outage delays ingestion or backup without creating a coverage gap; a gap record is created only for intervals with no durable commit, or for records lost with the host or a restore before an off-host backup held them.
- **Rationale:** The honest-gap rule stands; fewer situations create a gap.
- **Disposition:** REVISED to the optional App (DL-185)
- **Approval status:** OWNER APPROVED (DL-194); applied as listed
- **Owner approval:** "Approve the added sentence to DL-129 clause 11 (ledger amendment LA-6)."

#### BW-REQ-1685 — COMPATIBLE; CONSTRAINS THE DESIGN (DEC-09)

- **Source:** docs/governance/decision-ledger.md, DL-137 sentence 12
- **Current text:** Connected Storage Backup coverage must be deliberately configured/verified by the household and is never assumed included in ordinary Home Assistant Backup merely because the database is reachable; multi-year Explainability growth is therefore never a silent Backup-size driver. Where the household installs the optional Explainability App, its repository is included in native Home Assistant backups through a consistent snapshot, and Core shows its size and Core's outbox is bounded by an Owner-set limit, so neither is a silent Backup-size driver.
- **Proposed text:** Unchanged text, with one added sentence: Where the household installs the optional Explainability App, its repository is included in native Home Assistant backups through a consistent snapshot, and Core shows its size and Core's outbox is bounded by an Owner-set limit, so neither is a silent Backup-size driver.
- **Rationale:** Native Home Assistant backup is the default (DL-185); visibility, not exclusion, keeps growth from being silent.
- **Disposition:** REVISED to native Home Assistant backup (DL-185)
- **Approval status:** OWNER APPROVED (DL-194); applied as listed
- **Owner approval:** "Approve the added sentence to DL-137 sentence 12 (ledger amendment LA-5) and set the outbox bound."

#### BW-REQ-1581 — AMENDMENT (SUPERSEDED CLAUSE) (DL-162)

- **Source:** docs/governance/decision-ledger.md, DL-125 clause 8
- **Current text:** 8. Every constituent Physical Room of a Merged Room belongs to the same native Floor; a Merged Room never spans Floors. The first Area selected for a merge sets the Floor, and Areas on other Floors are not eligible. The Floor is read live from the members and never stored. The existing "at most one Merged Room at a time" per Physical Room invariant applies unchanged.
- **Proposed text:** 8. Every constituent Physical Room of a Merged Room belongs to the same native Floor; a Merged Room never spans Floors. The first Area selected for a merge sets the Floor, and Areas on other Floors are not eligible. The Floor is read live from the members and never stored. The existing "at most one Merged Room at a time" per Physical Room invariant applies unchanged.
- **Rationale:** DL-162 merge rule (2) narrows DL-125 §8 ("read through this entry and is not rewritten"); the Owner restated it on 2026-12-22: "Merged Places cannot span Floors." "When the first Area is selected for a Merge, Areas belonging to other Floors become unavailable for selection." The extracted DL-125 clause 8 text was stale.
- **Disposition:** AMENDED to DL-162 merge rule (2); ID kept (DL-182 rule 6)
- **Approval status:** OWNER APPROVED (DL-162; restated in DL-221); applied as listed
- **Owner approval:** "Owner statement recorded in DL-221 (directive "PRODUCT DELIVERY - BOUNDED IMPLEMENTATION AND CONSOLIDATED ACCEPTANCE PREPARATION", 2026-12-22, Issue #226)."
<!-- /generated:pkg_amendments -->

### 7.1 Ledger amendments (DEC-04 and DEC-09)

Exact wording for the accepted ledger clauses the DEC-09 revision and the DEC-04 direction touch. Nothing is applied until the Owner approves the decision that lists it.

<!-- generated:pkg_ledger_amendments -->
| ID | Ledger entry | Decision | Current wording | Proposed wording | Rationale | Requirements | Approval status | Remaining contradiction |
|---|---|---|---|---|---|---|---|---|
| LA-1 | DL-129 clause 1 | DEC-09 | Authoritative location: Connected Storage, reusing DL-92's persistence mechanism, never a competing one. The Decision Trace is persisted durably in Connected Storage (one governed JSON-backed record class per DL-92's Storage-helper mechanism, deployed as the External History Retention extension, DL-42). | Authoritative location: the single Explainability repository (DL-137), held by the optional BehavesWell Explainability App on its local storage, outside Home Assistant's configuration directory and never on Connected Storage. While the App is enabled, Core captures through a durable local outbox, which is a delivery mechanism, not a second repository. Without the App, Core reconstructs explanations on demand and keeps no Explainability repository. Native Activity and Logbook are never the authoritative Decision Trace; no second Explainability model, no second Recorder and no HTBW Activity responsibility or store is created. | Owner directions: no live database on network storage (DL-184 clause 10); the App is optional (DL-185, DL-186). | BW-REQ-1586 | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-7 (with LA-5) |
| LA-2 | DL-129 clause 2 | DEC-09 | Durable Decision Trace capture is a Connected-Storage capability dependency (DL-41) ... this never stops the underlying governed action, non-action, suppression, or refusal from proceeding according to its own governance. | As the BW-REQ-1587 amendment (revised for Mode A and Mode B, DL-185). | Owner direction X-2 and RD-5 (DL-184 clause 9, DL-186): sensitive actions stop safely without durable evidence; an absent App stops nothing ordinary. | BW-REQ-1587 | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-2; RD-5 needs the minimum-evidence enumeration (GAP-38) before implementation |
| LA-3 | DL-129 clause 7 | DEC-09 | A Decision Trace is created when HTBW participates in a governed evaluation, never merely because a raw entity or sensor state changed. A repeated sensor fluctuation causing no governed evaluation creates no trace (Home Assistant's own history is sufficient). | Unchanged for Decision Traces, with an added sentence: Separately, Explainability records change records for operational activity, configuration, identity and authorization, lifecycle and governance changes of resources under BehavesWell governance (DEC-09 coverage A to E), including manual operations, as changed-field records; a measurement creates a change record only under a governed significance rule (for example a tolerance crossing or the Asset Intelligence measurement-change grouping), so a repeated fluctuation still creates none. Home Assistant history is supplementary provenance, never the explanation. | Complete coverage in Mode B (DL-184 clauses 7 and 8) needs change records beyond governed evaluations. | None flagged (the clause is extracted under CAP-090; coverage unchanged) | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-6 (with LA-4) |
| LA-4 | DL-92 (Recorder sentence and removal sentence) | DEC-09 and DEC-04 | No second Recorder is created: this decision persists only the governed meaning Home Assistant does not already represent (DL-46), never a copy of native Recorder, Logbook or statistics data. Config-entry removal is distinguished from governed-record deletion: removing or reinstalling the config entry does not, by itself, delete or recreate governed records. | Recorder sentence unchanged, with an added sentence: Explainability change records (DEC-09) hold governed meaning (changed fields with before and after values, actor where established, source, correlation and outcome) for resources under BehavesWell governance, not a copy of the Recorder stream. Removal sentence replaced: Removing BehavesWell Core deletes its active configuration, recovery evidence and authorization records and ends its governed operational records with their lifecycle (DEC-04); historical Explainability evidence follows its own retention and household-directed erasure, never restores authorization, and is never adopted as configuration on reinstall. | Change records hold governed meaning, not a Recorder copy; removal semantics as directed (DL-184 clause 2). | BW-REQ-1360 (no second Recorder) stays HOME: the added sentence is compatible | OWNER APPROVED (DL-194; removal sentence DL-192); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-6 and X-3 |
| LA-5 | DL-137 (location sentence and sentence 12) | DEC-09 | The Explainability database resides in Connected Storage (DL-129's authoritative location, unchanged); Connected Storage Backup coverage must be deliberately configured ... multi-year Explainability growth is never a silent Backup-size driver. | The Explainability database, when the household installs the optional App, resides on the App's local storage and is protected by native Home Assistant backup through a consistent snapshot (never a copy of the live file); Connected Storage may be the household's backup destination through Home Assistant. Sentence 12 as the BW-REQ-1685 amendment. SQLite, origins and the household-configured retention are unchanged. | Native Home Assistant backup (DL-185, DL-186 H); the repository leaves Connected Storage. | BW-REQ-1685 | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-7 (with LA-1) |
| LA-6 | DL-129 clause 11 | DEC-09 | External-storage outage produces an honest coverage-gap record on recovery, never fabricated traces. | As the BW-REQ-1596 amendment. | The honest-gap rule stands; the outbox and native backup narrow when a gap arises. | BW-REQ-1596 | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | None |
| LA-7 | DL-137 (one repository; on-demand trace origin persisted) | DEC-09 | There is exactly one durable Explainability repository ... every on-demand invocation is persisted (the on_demand_decision_trace origin). | Unchanged where the optional Explainability App is enabled. Added: Where the household has not enabled the App, Core Explainability keeps no Explainability repository; on-demand explanations are reconstructed, labelled as reconstructed, and not retained as Explainability Records, while records an owning responsibility must keep (for example a disclosure's Communication record, DL-142) stay in that owner's Store under its own retention. | Optional App (DL-185, DL-186 F): without it Core keeps no Explainability repository. | None flagged (the on-demand origin is extracted under CAP-090; coverage unchanged; verify in WP-30A) | OWNER APPROVED (DL-194); applied by the DL-191 – DL-197 annotation in the decision ledger | Resolves X-8 |
<!-- /generated:pkg_ledger_amendments -->

## 8. Home Assistant Gold and Platinum

A rule that does not apply is EXEMPT with its reason and is never counted as a failure. Gold is claimed
only on evidence against the official rules, never from passing tests.

<!-- generated:pkg_gold -->
| Decision | Current compliance | Release 1.0 applicability | Future applicability | Blocking deficiency | Valid exemptions |
|---|---|---|---|---|---|
| DEC-03 | config-flow, unique-config-entry, runtime-data and config-entry-unloading evidenced today; reconfiguration rests on subentries | reconfiguration-flow exempt while the entry holds no household-entered setup data (DL-216), and through a household reconfigure step (NF-5) as soon as it does; diagnostics with redaction of the Person partition; test-coverage of C1 to C10 | strict-typing (Platinum) unchanged | None, if diagnostics redaction and the corruption tests land with WP-13A | None |
| DEC-04 | docs-removal-instructions partial | docs-removal-instructions names retained data and erasure; stale-devices | None | None: removal default settled by Owner direction (DL-184) | None |
| DEC-05 | repair-issues evidenced by P-09 | repair-issues for C2 to C5 and OP-04 | None | None | None |
| DEC-08 | No People entities | diagnostics redaction | Entity rules if DEC-20 allows Person entities | None | Person entity rules EXEMPT while no Person entity exists |
| DEC-09 | None: not built | Mode A (Core): diagnostics (Gold) report the availability state; repair-issues (Gold) for an incompatible or persistently unavailable App only when Extended Explainability is enabled, never nagging; async-dependency (Platinum): reconstruction, outbox writes and App calls off the event loop; docs-removal-instructions (Bronze) explain RM-5 and the App uninstall effect; docs-known-limitations (Gold) state Mode A's depth | discovery-update-info (Gold) for the App's hassio discovery when it is built; inject-websession (Platinum) if the App client uses HTTP | WP-30A measurement against the proposed thresholds and verification of the App backup and lifecycle UNKNOWNs | Entity rules do not apply; the App is outside the integration Quality Scale and follows the Specialized App Standard (section 26) |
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
| Explainability evidence lifecycle | [VIEW-R](diagrams.md#view-r-explainability-evidence-lifecycle) (revised 2026-12-19), with [VIEW-F](diagrams.md#view-f-evidence-and-explainability) | Constructed, durably committed, ingested, archived, retained, expired or erased; failure states |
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
  before AC-04 meaning; DEC-20 before any Person entity; WP-30A measurement before WP-30B to 30D.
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
- The persistent_notification.async_create signature (NF-17).
- When EXCLUDE_DATABASE_FROM_BACKUP applies (NF-14); the outbox file name must not match it.
- The household event rate and data volume, and SQLite's margin on the Reference Home host (WP-30A).
- Whether App /data is included in and restored from native backups, persists across App updates and is removed on uninstall (WP-30A, HA-DEV).
- Restore behaviour verified from source, to observe on HA-DEV: no integration restore hook exists; backup hooks run for every backup; the pre-backup Store write reaches disk before the copy; network-storage mounts are excluded from backups; App and Core can restore from different backups (GAP-39, authorization-restore-integrity.md section 1).
<!-- /generated:pkg_unknowns -->

## 15. Consolidated Owner decision record (2026-12-19)

The Owner's directions of 2026-12-19 are recorded in the ledger as **DL-184** and, for the second
direction, **DL-185**, and for the third, **DL-186** (the Owner's wording; no agent decided anything). A direction is not approval: every DEC below stays **PROPOSED** until the Owner
makes its approval statement in section 3.

| Decision | Owner direction (DL-184) | Effect on this package |
|---|---|---|
| DEC-03 | D2 accepted as the direction: `htbw.household` (with the private Person partition) and `htbw.trust`; recovery store separate; no `htbw.people` | Recommendation unchanged; approval statement unchanged |
| DEC-04, X-3 | Removal deletes active configuration and authorization records; operational artifacts follow their governed lifecycle; history follows its own retention and erasure; never restores authorization | Choice removed from the approval statement; RM-4 and RM-5 revised; DL-92 amendment LA-4 prepared |
| DEC-05 | P-09 preserved, triggers adapted; no recreation of native objects, no name matching, household resolution; configuration recovery is not authorization recovery; X-1 is the runtime gate | Recommendation unchanged; voice authorization split from the voice association (section 4.6) |
| DEC-08 | Person configuration in the Person partition, access relationships in trust; one owner per item; Voiceprints stay in the App | People boundary reviewed: 12 items become 13 (below) |
| DEC-09, X-2 | Explainability is the Home's governed evidence memory; HA-independent; complete coverage; Asset Intelligence change audit; sensitive actions stop safely without durable capture; no live database on network storage; retention unchanged | DEC-09 rewritten (section 3; design in [foundation-architecture.md](foundation-architecture.md) section 25) |
| Music Assistant | DL-183 authoritative, not reopened | Section 16 |
| Requirements | Independently governed requirements independently traceable; new IDs only with explicit approval | Section 17 |
| DEC-09 (DL-185) | The Explainability App is optional; Core Explainability reconstructs on demand; six availability states; retention settings in Core, enforced by the App; native Home Assistant backup; outbox only with the App; reconstruction never satisfies durable evidence; retention-bound baseline; one Specialized App Standard; develop in this repository | DEC-09 revised again (section 3; architecture sections 25 and 26); LA-1, LA-2, LA-5 and four requirement amendments revised; LA-7 added; section 22 |
| Music Assistant (DL-185) | DL-183 preserved; #224 separate; no Production change | Section 16 unchanged |
| Requirements (DL-185) | The 21 identifiers prepared for explicit approval; no cardinality change before it | Section 17 approval wording |
| Foundation directions (DL-186) | Configuration, removal, recovery, People, Music Assistant, Explainability, Specialized Apps, backup and product identity accepted in principle; exact amendments presented before DEC-24 | Section 23; every DEC stays PROPOSED |
| RD-4, RD-5 (DL-186) | Directed wording | Sections 22.3 and 22.4; GAP-38 recorded |
| Requirements (DL-186) | Both splits approved, subject to mapping verification | Applied (section 17): 2,004 active |
| Icon (DL-186) | Concept A selected | Finalized in the visual canon |

**People boundary review (DEC-08).** Eleven of the twelve items already had one owner each. The
twelfth, "Voiceprint associations", combined two relationships with different semantics, which the
direction says to keep distinct: the **identity association** (which Person a Core-minted voice subject
belongs to) confers no authority, so it moves to the Person partition of `htbw.household` and is
recovered only with explicit household confirmation; **voice authorization** (whether that Person may
act or receive private content by voice) confers access, so it stays in `htbw.trust` and is never
recovered. Identity evidence stays in `htbw.identity`, captured into Explainability as evidence.
Voiceprints and biometric evidence stay in the App. The table in section 4.6 has 13 rows; each has one
owner.

## 16. Music Assistant reconciliation (DL-183)

DL-183 is authoritative and is not reopened. The revised Foundation is consistent with it:

- **Configuration.** Person-scoped music preferences sit in the Person partition of `htbw.household`
  (DEC-08); Room-scoped music settings sit with the Place (DEC-03); a music-library or account access
  relationship would sit in `htbw.trust`. A music queue is not a Person preference record.
- **Explainability.** Music operations are category A operational evidence; Concierge decisions about
  music are Decision Traces. Music Assistant owns the queue, so Explainability records Concierge's
  request and the observed outcome, never a copy of the queue.
- **Release 2.0.** Extended Intelligence reads music evidence only through IF-11 evidence requests
  (section 25.12 of the architecture); it never bypasses Concierge playback authority. GAP-23 is
  preserved. IF-11 needs no amendment for Music Assistant MCP.
- **Security.** #224 owns the Production MCP investigation (EXPOSED, AUTHENTICATED, AUTHORIZED,
  EXECUTABLE, OBSERVED EXECUTION stay distinct); nothing here duplicates it.
- **Runtime acceptance.** WP-60 and WP-62 keep the HA-DEV music acceptance items; none was run.

## 17. Requirements remediation

**Identity contract tables (GAP-35), corrected.** The two tables in
[identity-contract.md](../contracts/identity-contract.md) (lines 109 to 114 and 164 to 173) have peer
columns ("The provider returns" / "The provider never returns"; "HTBW Integration (acting for
Identity) owns" / "The App owns, as authoritative technical store and lifecycle executor"). The
extractor dropped the first column's label, so each statement read as if the second column qualified
the first. The extractor now labels both cells. Sixteen requirements were corrected: BW-REQ-0642 to
BW-REQ-0647 and BW-REQ-0663 to BW-REQ-0672. Identifiers, source lines, cardinality and every register
count are unchanged; each changed record keeps its previous statement in `amendments` (BW-REQ-0647 and
BW-REQ-0672 have one cell, so their key did not change). The source contract was not changed.

**Split applied (Owner direction DL-186 clause 8, after mapping verification).** In all three tables
the two cells of a row are independent obligations placed side by side. Each is now its own requirement:
the existing ID keeps the first cell, whose meaning is unchanged, and the second cell takes its new ID.
No ID is renumbered.

| Existing ID keeps | New ID | Second cell |
|---|---|---|
| BW-REQ-0327 Person-scoped: Preferred artist | BW-REQ-1984 | Room-scoped: Last song played in the room |
| BW-REQ-0328 Person-scoped: Preferred genre | BW-REQ-1985 | Room-scoped: Last genre played in the room |
| BW-REQ-0329 Person-scoped: Preferred album | BW-REQ-1986 | Room-scoped: Music volume |
| BW-REQ-0330 Person-scoped: Preferred playlist | BW-REQ-1987 | Room-scoped: Duck volume |
| BW-REQ-0331 Person-scoped: Personal media defaults | BW-REQ-1988 | Room-scoped: TTS volume |
| BW-REQ-0332 Person-scoped: Personal Follow-Me setting | BW-REQ-1989 | Room-scoped: Current room experience |
| BW-REQ-0333 Person-scoped: Current personal media session | BW-REQ-1990 | Room-scoped: Room-specific resume state |
| BW-REQ-0642 The provider returns (complete result) | BW-REQ-1991 | The provider never returns (its row's cell) |
| BW-REQ-0643 The provider returns (nothing further) | BW-REQ-1992 | The provider never returns: a confidence band |
| BW-REQ-0644 The provider returns (encoder versions) | BW-REQ-1993 | The provider never returns (its row's cell) |
| BW-REQ-0645 The provider returns (quality summary) | BW-REQ-1994 | The provider never returns: a threshold verdict |
| BW-REQ-0646 The provider returns (technical outcomes) | BW-REQ-1995 | The provider never returns: authorization, permission |
| BW-REQ-0663 Integration owns: Person Setup and person_id | BW-REQ-1996 | The App owns: receipt of the handed-off recordings |
| BW-REQ-0664 Integration owns: the consent gate | BW-REQ-1997 | The App owns: encoder execution |
| BW-REQ-0665 Integration owns: enrollment UX and handoff | BW-REQ-1998 | The App owns (its row's cell) |
| BW-REQ-0666 Integration owns: the retention policy | BW-REQ-1999 | The App owns (its row's cell) |
| BW-REQ-0667 Integration owns: the live interaction | BW-REQ-2000 | The App owns: reading the household policy |
| BW-REQ-0668 Integration owns: contextual evidence | BW-REQ-2001 | The App owns: Voiceprint rebuild |
| BW-REQ-0669 Integration owns: Identity fusion and resolution | BW-REQ-2002 | The App owns (its row's cell) |
| BW-REQ-0670 Integration owns: Breaking Identity Update governance | BW-REQ-2003 | The App owns (its row's cell) |
| BW-REQ-0671 Integration owns: Operational Trust handoff | BW-REQ-2004 | The App owns: comparison against the eligible set |

BW-REQ-0647 and BW-REQ-0672 have one cell and are unchanged. **Verification.** The mapping above is the
one proposed in version 0.3.0 and matched the source tables row for row
([continuity-contract.md](../contracts/continuity-contract.md) *Scope rules*;
[identity-contract.md](../contracts/identity-contract.md) lines 109 to 113 and 164 to 172), so it was
applied without Owner re-review. The generator pins it (`SPLIT_IDS` in `scripts/blueprint/requirements.py`)
instead of fuzzy matching. Each statement is the source cell with its column label; the feature stays
the row's (CAP-023 for the continuity rows, CAP-032 for the identity rows). Each of the 42 records holds
the combined statement and the split in `amendments` (DL-182 rule 6). Results: **2,004 active
requirements** (1,983 + 21), 0 superseded; no other requirement changed; no test linked to any of the
21 split IDs before or after; Release 1.0 coverage HOME 1,516 → 1,537; rebuild idempotent; `validate
--strict` 0 errors.

## 18. Blueprint technical-debt baseline

`mypy` on `scripts/blueprint` reports 19 errors, all typing-only. None changes what the generator writes
or what the validator checks: every flagged value has the runtime type the code expects.

| Count | File and kind | Cause | Correctness impact |
|---|---|---|---|
| 13 | `blueprint.py` type-arg | Bare `dict` annotations | None |
| 1 | `blueprint.py` no-any-return | `json.loads` returns `Any` | None |
| 2 | `blueprint.py` union-attr | A heterogeneous row dict; `id` is always a string | None |
| 1 | `blueprint.py` dict-item | An integer file count in a dict inferred as string-valued | None (print summary only) |
| 1 | `blueprint.py` assignment | The name `row` reused in the validate summary | None |
| 1 | `requirements.py` var-annotated | Unannotated local `rel` | None |

The scripts are outside the strict-mypy gate, which covers `custom_components/htbw`. No material
correctness defect was found. Remediation is not part of this package.

## 19. DEC-24 readiness

| Item | Blocks DEC-24? | Reason |
|---|---|---|
| X-1 P-09 adapted trigger | No | Runtime acceptance after implementation (Owner direction) |
| X-2 failure policy, X-3 removal default | No | Settled by Owner direction (DL-184, DL-186); the wording amendments are approved with DEC-09 and DEC-04 |
| X-6 coverage against DL-129 clause 7 and DL-92 | No, if LA-3 and LA-4 are approved with DEC-09 | Wording prepared |
| X-7 live database location | No, if LA-1 and LA-5 are approved with DEC-09 | Wording prepared |
| X-8 one repository and durable evidence without the App | No, if LA-7 is approved with DEC-09 | Wording prepared; RD-5 directed (DL-186) |
| GAP-38 minimum durable evidence per sensitive action | No | Changes no store's location or owner; it must be defined before WP-30B builds sensitive-action gating |
| App backup and lifecycle UNKNOWNs (backup inclusion, restore, update persistence, uninstall, host replacement) | No | They change the App's documentation and the backup fallback (`backup: cold`), not where anything lives or who owns it; verified in WP-30A on HA-DEV |
| GAP-37 Voice Evidence and Explainability conformance | No | Bounded work item WP-76; no conflicting convention |
| OD-36 Preservation Holds | **No** | Affects erasure and retention under hold (WP-30D) and RM-4 history, not where anything lives or who owns it; the Hold record already has a home in `htbw.trust` |
| OD-98 At Risk meaning | **No** | Affects AC-04's meaning and the Asset evaluation rules, not the AC-04 entity's home or the Foundation |
| Performance thresholds | No | Set after WP-30A measurement; the architecture does not depend on their values |
| Requirement split (21 IDs) | No: **applied** (section 17) | DL-186 clause 8 |

**Genuine architectural blockers.** Only the Owner's seven decision statements (section 23.1), which
carry the ledger amendments LA-1 to LA-7 and the eight requirement amendments. Nothing in this package
approves them or DEC-24.

## 20. Remaining Owner decisions

1. The seven approval statements (section 23.1), including LA-1 to LA-7 and the eight requirement
   amendments (section 7). The DEC-09 statement also covers the two Native-First deviations, both
   scoped to Extended Explainability (section 22.5).
2. DEC-24, after item 1 (section 23.6).
3. Explainability options that do not block DEC-24: **RD-1** a separate historical retention tier
   (default: none); **RD-2** retention for derived patterns and recommendations (before Release 2.0);
   **RD-3** how long backups may hold erased evidence before rotation (stated honestly in the panel).
   RD-4 and RD-5 are directed (DL-186) and enter through the DEC-09 statement.
4. The numeric thresholds PT-1 to PT-11, the outbox bound and the availability persistence before
   Repairs, after WP-30A measures them.
5. The contract additions that define the minimum durable evidence per sensitive action (GAP-38), when
   WP-30B proposes them.
6. Existing open decisions: OD-36 and OD-98.

Decided since version 0.3.0 and no longer open: the requirement split (applied) and the Explainability
icon (Concept A, finalized in the canon).

## 21. Recommended first implementation work packages

Proposed, not authorized; each needs DEC-24 and its own implementation authorization. None is started.

1. **WP-13A Store persistence layer** stays first (section 11): it unblocks every configuration
   decision and changes nothing the household sees.
2. **WP-30A Explainability evaluation and benchmark:** measure the HA-DEV event rate, build the
   synthetic workloads W-1 to W-4, run PT-1 to PT-11, HI-1 and HI-2 against a SQLite prototype outside
   Home Assistant, a power-loss test of the outbox, and verify on HA-DEV (synthetic data, with the
   Owner) the App backup lifecycle: `/data` inclusion and restore, the consistent snapshot, the
   `backup_pre` time limit, restore integrity and schema compatibility, persistence across App updates,
   host replacement, independent restoration and the uninstall effect. Output: measurements for the
   Owner's thresholds, the B-or-C confirmation and the backup mechanism (`backup_pre` snapshot or
   `cold`; if neither satisfies a requirement, the smallest supported alternative). No deployment, no
   Production, no HA-DEV reset.
3. Then **WP-30B** Core reconstruction (Mode A), outbox, capture API and the minimum-evidence contract
   additions (GAP-38); **WP-30C** the optional Explainability App (`htbw_explainability`: repository,
   ingestion, retrieval, retention enforcement, availability states); **WP-30D** backup consistency,
   restore validation, retention and erasure; **WP-31** onto the capture API. The Asset Intelligence
   change-audit mapping (architecture section 25.4) is a WP-30C test.
4. **WP-76** Specialized App Standard conformance for both Apps (GAP-37), under a separately authorized
   issue; no change to accepted Voice Evidence behaviour.

The controlled HA-DEV clean-baseline plan (section 12) is unchanged.

## 22. Ledger, deviation and decision reconciliation (DL-185, DL-186)

### 22.1 Decisions

| Decision | Status | Owner direction | Effect |
|---|---|---|---|
| DEC-03 | PROPOSED | D2 accepted in principle (DL-184, DL-186 A) | Explainability enablement and mirrored retention live in `htbw.household` |
| DEC-04 | PROPOSED | Removal accepted in principle (DL-184, DL-186 B) | RM-5 and RM-6: no BehavesWell archive; App history stays under retention after Core removal; App removal and erasure are separate |
| DEC-05 | PROPOSED | P-09 preserved; revoked authority never restored (DL-186 C) | None |
| DEC-08 | PROPOSED | Person configuration in the household store, authority in trust (DL-186 D) | None |
| DEC-09 | PROPOSED | Optional App, standard, backup, RD-4, RD-5 (DL-185, DL-186) | Mode A and Mode B, availability states, native backup, outbox only with the App, LA-7 |
| DEC-10 | PROPOSED | None new | IF-11 evidence requests answered from the repository in Mode B and by labelled reconstruction in Mode A |
| DEC-12 | PROPOSED | None new | None |
| DEC-24 | PROPOSED | Prepare for formal acceptance (DL-186) | Section 23 |
| DL-183 | Accepted | Preserved (DL-186 E) | Not reopened; MCP stays Release 2.0 |

### 22.2 Ledger and requirement amendment dispositions

The full current and proposed wording, rationale, approval status and remaining contradiction of each
ledger amendment is the generated table in section 7.1; the requirement amendments are in section 7.

| Amendment | Still needed with the optional App? | Disposition |
|---|---|---|
| LA-1 (DL-129 clause 1; BW-REQ-1586) | Yes | PROPOSED, revised for the optional App |
| LA-2 (DL-129 clause 2; BW-REQ-1587) | Yes | PROPOSED; carries X-2 and RD-5 |
| LA-3 (DL-129 clause 7) | Yes, for Mode B coverage | PROPOSED, unchanged |
| LA-4 (DL-92) | Yes | PROPOSED, unchanged; approved with DEC-09 and DEC-04 |
| LA-5 (DL-137; BW-REQ-1685) | Yes | PROPOSED, native Home Assistant backup |
| LA-6 (DL-129 clause 11; BW-REQ-1596) | Yes | PROPOSED, revised wording |
| LA-7 (DL-137) | Yes | PROPOSED |
| BW-REQ-1825, 1827, 0143, 1836 (DEC-03) | Yes | PROPOSED, unchanged |

No amendment is applied: DL-186 accepts the directions in principle and asks for the exact amendments
to be presented before DEC-24. **Remaining contradiction:** none, once LA-1 to LA-7 are approved; until
then the accepted wording of DL-92, DL-129 and DL-137 prevails and nothing is built against the
proposals.

### 22.3 RD-4: the directed historical baseline

Owner direction (DL-186 clause 7), recorded as architecture wording:

> Explainability keeps the smallest retention-bound historical baseline needed to interpret retained
> change records: for each governed object still referenced by retained evidence, only the governed
> properties those records need. The baseline advances as records expire, preserves only necessary
> context, retains no expired history, takes no full snapshot per change, never becomes an indefinite
> shadow configuration store, and expires when no retained record needs it. Household-directed erasure
> removes it with the records.

**DL-137 reconciliation.** DL-137 forbids indefinite shadow summaries; the baseline is bounded by the
same retention as the records it serves, so it needs no amendment and changes no retention period. It
enters through the DEC-09 approval statement.

### 22.4 RD-5: durable evidence for sensitive actions

Owner direction (DL-186 clause 6), recorded as architecture wording:

> Sensitive actions requiring durable evidence stop safely when that evidence cannot be captured.
> Ordinary authorized home control continues under existing policy, and an absent Explainability App
> does not block ordinary household operations. When the App is absent, a sensitive action may proceed
> only if the responsible Core component durably commits the complete minimum evidence required by the
> action's governing audit and authorization contract; a configuration record alone is not sufficient
> unless it meets that requirement. Reconstructed evidence is never a substitute for durable capture.
> When the App is enabled, the durable outbox may satisfy the capture requirement if its durability
> contract is met.

**DL-129 reconciliation.** DL-129 clause 2 says capture never stops a governed action; LA-2 amends it
for sensitive actions only, and keeps CONTINUE for storage, App and backup outages when the evidence is
already committed. Operational Trust is not weakened: every sensitive action has its minimum evidence
durably committed before it proceeds, in either mode. **Gap:** no contract enumerates the minimum
evidence per sensitive action class (GAP-38); it is defined before WP-30B implements the gate.

### 22.5 DL-175 deviations

| Deviation | Still needed? | Scope | Approval |
|---|---|---|---|
| Explainability packaged as a Home Assistant App | Yes | Extended Explainability only; Core works without it | With the DEC-09 statement |
| The outbox SQLite file in the configuration directory | Yes | Exists only while the App is enabled | With the DEC-09 statement |

Mode A uses only native Home Assistant sources and Core's Stores, so it needs no deviation. Native
backup removes the earlier service-managed backups to Connected Storage from Release 1.0.

## 23. Integrated DEC-24 approval package (DL-186)

> Prepared for the Owner's formal acceptance. **Nothing here is approved:** each decision is approved
> only by the Owner's statement, recorded in the ledger by the Owner.

### 23.1 The seven decision statements

The exact statements, generated from [registers/foundation.json](registers/foundation.json); the
evidence for each is in section 3.

<!-- generated:pkg_approval_statements -->
1. **DEC-03** (OWNER APPROVED): "I approve DEC-03 option D2: one household config entry without subentries; configuration in htbw.household with a private Person partition; authority in htbw.trust; recovery evidence in htbw.merged_place_recovery with its schema versioned forward; the consistency contract CR-1 to CR-9; and the corruption protocol C1 to C10. I approve the amendments to DL-151 (placement row), DL-162 sentences 2, 4 and 21, #162 decision B, DL-179 (snapshot source and the subentry-deletion trigger) and the Room Configuration contract paragraph, as listed in the amendment table. I confirm that Store placement is a Native-First assessment (a supported helper), not a DL-175 deviation. I understand that the P-09 acceptance continues for the current implementation and that the adapted recovery trigger needs my runtime acceptance after implementation."
2. **DEC-08** (OWNER APPROVED): "I approve DEC-08: the People boundary table, with Person configuration in the private Person partition of htbw.household and every access-granting record in htbw.trust, never recovered; and the amendment of DL-151's Person placement row."
3. **DEC-04** (OWNER APPROVED): "I approve DEC-04: the removal matrix RM-1 to RM-8 and the removal rules as revised to my direction of 2026-12-19; RM-9 (the authorization revocation reference, approved with DEC-05 in DL-190); and the amendment of DL-92's removal sentence as listed in the ledger amendment table."
4. **DEC-05** (OWNER APPROVED): "I approve DEC-05: configuration recovery for Places, Merged Places and People as in the recovery table, keeping DL-179 M-1 to M-4, with the subentry trigger replaced; recovery never restores the listed authorization items. P-09 remains accepted for the current implementation until I accept the adapted behaviour at runtime. I also approve the authorization-restore integrity contract (authorization-restore-integrity.md, version 0.2.0), which applies the restore model I set out in DL-189: a restore marker written through Home Assistant's backup hooks; a revocation reference on the household's Connected Storage that records only trust heads, Core authorization revocations, household-policy narrowings, erasures and backup markers, never grants and no Voice Evidence-specific records; and a reconciliation gate, run before capability storage is provisioned again, that blocks known-revoked restored grants without waiting for acknowledgement, restores unknown cases as they were with a review notice, and keeps sensitive permissions inactive on contradictory, untrustworthy or unavailable evidence for the authorizations concerned. Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint; restored consent never recreates a deleted Voiceprint; known revocations are re-applied through the existing revocation and deletion lifecycles. I approve placing the revocation reference on Connected Storage for this use case only."
5. **DEC-09** (OWNER APPROVED): "I approve DEC-09: Explainability as the Home's governed evidence memory in two modes. Core Explainability, always present, reconstructs explanations on demand from available evidence and labels every statement's provenance. Extended Explainability is the optional BehavesWell Explainability App, a Home Assistant App with a SQLite repository on its local storage (option B), fed by Core's durable outbox with acknowledged, idempotent delivery only while the App is enabled (E), protected by native Home Assistant backup with a consistent snapshot, never with a live database on Connected Storage. I approve the six availability states and the Core fallback, the evidence lifecycle, the change-audit contract and retention-bound baseline, the failure policy as I directed with RD-4 and RD-5 as I directed (DL-186), the amendments to DL-92, DL-129 clauses 1, 2, 7 and 11 and DL-137 as listed (LA-1 to LA-7), and the performance acceptance plan. Packaging Explainability as an App and the outbox file are the Native-First deviations this approval covers, both for Extended Explainability only. I will set the numeric thresholds after measurement."
6. **DEC-10** (OWNER APPROVED): "I approve DEC-10: IF-11 with the additions in the IF-11 review table and the eight Release 1.0 contracts, and the coding AI appliance boundary as stated."
7. **DEC-12** (OWNER APPROVED): "I approve DEC-12: the automation catalog AC-01 to AC-10, the device anchoring, the event entity for outcomes and the withholding of AC-03 and AC-05."
<!-- /generated:pkg_approval_statements -->

### 23.2 Explainability App architecture

Core always explains by reconstruction, labelling every statement's provenance and preserving Unknown
(Mode A). The optional App adds a self-contained SQLite repository on its local storage, indexed
retrieval, longer household-controlled retention, independent history and governed intelligence
access (Mode B), fed by a bounded outbox that exists only while it is enabled, protected by native Home
Assistant backup. Six availability states define Core's behaviour and the household's status. Core owns
household policy; the App owns its technical implementation and historical data. Design: architecture
sections 25 and 26.

### 23.3 Voice Evidence consistency

The 20-item Specialized App Standard (architecture section 26) was derived from Voice Evidence 0.1.5 as
implemented; no convention conflicts. Three shared gaps (App data lifecycle documentation, shared
Core/App contract tests, explicit stored-data format versioning) are one work item for both Apps,
WP-76 (GAP-37). No Voice Evidence runtime change.

### 23.4 Requirements split evidence

Applied under DL-186 clause 8 after mapping verification (section 17): 21 new requirements, 2,004
active in total, 0 superseded; every pre-existing ID present; no other requirement's statement, feature,
release or coverage changed; Release 1.0 coverage HOME rose by 21; rebuild idempotent; `validate
--strict` 0 errors.

### 23.5 Runtime acceptance gates (none has run)

- X-1: P-09 recovery under the adapted triggers, on HA-DEV, after WP-13A.
- WP-30A: PT-1 to PT-11, HI-1, HI-2, outbox power loss and crash recovery, App backup consistency,
  restore validation, App upgrade persistence, host replacement and independent restoration.
- WP-30B to WP-30D: availability states and fallback; failure policy per action class in both modes;
  retention enforcement and erasure; concurrent ingestion and retrieval; query latency.
- WP-76: shared contract fixtures; stored-data format refusal; App update and uninstall behaviour.
- Every Owner runtime acceptance stays the Owner's; automated tests are not acceptance.

### 23.6 DEC-24 statement

"I approve the Foundation architecture as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08,
DEC-09, DEC-10 and DEC-12 as the design basis for implementation. The decision is recorded in the
ledger by the Owner." (Section 3, DEC-24.) First implementation: WP-13A, then WP-30A (section 21), each
with its own execution authorization.

## 24. Identity-evidence privacy and DEC-24 (DL-187)

> Added 2026-12-19. The Owner direction recorded as DL-187 precedes DEC-24 and must not widen its blocking
> scope without a verified architectural dependency. Detail:
> [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md). **Nothing here is approved.**

Three findings affect Foundation contracts. Each sits inside a decision DEC-24 already depends on, so
**no decision is added to DEC-24's blocking set**:

| Finding | Inside | Proposed | Approval |
|---|---|---|---|
| GAP-39: a native Home Assistant restore returns `htbw.trust` to the backup's state and could reactivate a later withdrawal or revocation (X-9; numbered X-6 in error until DL-190) | DEC-05 | **Superseded by section 25 (DL-188).** Was: trust-restore contract TR-1 to TR-7 (CA-2): trust generation; restore detection (UNKNOWN, verify); sensitive purposes restore-unconfirmed and fail closed until the subject reconfirms | Approve with DEC-05, or separately before WP-13A; TR-4 touches DL-56's never-expires wording |
| GAP-40: no People boundary row for personal-device association or purpose-scoped identity-evidence authorization | DEC-08 | Two rows added to the PROPOSED table (section 4.6; CA-1) | Covered by the DEC-08 statement ("the People boundary table") |
| GAP-38: the minimum durable evidence for sensitive actions | LA-2 (DEC-09) | Foundation envelope ME-1 to ME-10, each field in its owner Store (CA-3); per-action enumerations in feature contracts before each feature | Approve with DEC-09/LA-2, or separately before WP-30B |

Everything else in DL-187 is already governed (DL-56, DL-57, DL-108, DL-120, DL-145 to DL-147, DL-166,
DL-73, DL-34, DL-130), is a feature-level decision before implementation (GAP-41 to GAP-46, GAP-48 to
GAP-50; CA-4 to CA-6), or needs jurisdiction-specific legal review (GAP-47), which never blocks DEC-24.

## 25. Authorization restore integrity (DL-188)

> Added 2026-12-19. Resolves GAP-39 at the contract level under the Owner direction recorded as DL-188.
> Detail: [authorization-restore-integrity.md](authorization-restore-integrity.md). It supersedes the trust-restore proposal TR-1 to TR-7 in section 24's GAP-39 row.
> **Nothing here is approved.**

- **Verified Home Assistant behaviour (official sources, 2026-12-19).** Integrations get backup hooks
  (`async_pre_backup`, `async_post_backup`) but no restore hook. A restore replaces the configuration
  folder, then Home Assistant starts. Integrations cannot add to the backup exclusion lists. The
  Supervisor leaves network-storage mounts out of backups.
- **Proposed design.** Three parts:
  - a restore marker written through the backup hooks;
  - a revocation reference on the household's Connected Storage, outside Home Assistant backups. It is
    append-only and integrity-chained. It can invalidate a grant but never grants, and it holds no
    biometrics, location history, credentials or Person configuration;
  - a reconciliation gate at setup.
- **Outcomes.**
  - A known later revocation takes precedence. The authorization stays inactive, and the ordinary
    revocation lifecycle runs without waiting for household acknowledgement.
  - Where no later revocation is known, the backup's state is restored with a review notice; no
    revocation is invented.
  - Contradictory or untrustworthy evidence fails closed for the authorizations concerned only.
  - Without Connected Storage, every restore is treated as having no later evidence, and the notice
    says so.
- **Explainability.** The optional Explainability App is never a restore prerequisite. Its evidence
  corroborates only.
- **Approval.** The DEC-05 approval statement now includes the contract and one Native-First deviation:
  the reference's Connected Storage placement, for this use case only (DL-175). Removal is RM-9.
  *(Revised under DL-189: see section 26.)*
- **DEC-24.** No decision is added to DEC-24's blocking set. HA-DEV verification of the backup-hook
  timing and the network-mount exclusion is listed in DEC-05's unknowns.

## 26. DEC-05 final recommendation under the Owner's restore model (DL-189)

> Added 2026-12-19. The Owner's direction recorded as DL-189 accepts the restore model, sets the Voice
> Evidence restoration rule and narrows the revocation reference. Detail: [authorization-restore-integrity.md](authorization-restore-integrity.md) (0.2.0).
> **Nothing here is approved.** No new Foundation decision is created; everything stays inside DEC-05.

**1. Final DEC-05 recommendation.** Approve DEC-05 as generated in section 3, with the
authorization-restore integrity contract 0.2.0. Configuration recovery (M-1 to M-4) is unchanged. A
native Home Assistant restore is reconciled by the gate:
- known later revocations are re-applied (Scenario B);
- unknown cases are restored with notice and household review (Scenario A);
- contradictory or untrustworthy evidence keeps the permissions concerned inactive (Scenario C).

**2. GAP-39 disposition.** Resolution proposed, awaiting approval with DEC-05. The remaining evidence is
the HA-DEV verification listed in DEC-05's unknowns.

**3. Voice Evidence restoration compatibility.** Compatible with no runtime change. Verified at
`e2a789c`:
- Voiceprints and retained recordings live only on the Connected Storage Voice Identity branch;
- Core reads existence from the App through Contract A and never infers it;
- deletion is verified through Contract D followed by Contract A;
- the App revalidates on every branch attach.

Three gaps are documented and not implemented:
- G-1: at setup, Core provisions storage again before reconciling;
- G-2: the consent record does not exist yet (#225);
- G-3: comparison does not exist yet (#163).

**4. Connected Storage clarification.** Connected Storage is the governed BehavesWell household
storage (P22, DL-151). It is used for asset documentation and the Voice Identity branch, and lies
outside the Home Assistant backup boundary. The reference is one new artifact class on it, not a new
storage foundation.

**5. Revocation-reference necessity.** The reference is kept only where a revocation leaves no
surviving trace: personal-device identity-evidence purposes, other Core authorizations, voice consent
(for re-enrollment), household narrowings and erasure. It holds no Voice Evidence-specific records.
Voice Evidence use needs no reference, because the deleted Voiceprint is absent (contract section 4.1).

**6. Existing lifecycle reuse.** These lifecycles are reused, with no second deletion implementation:
- DL-56 purpose withdrawal (a device association stays while other purposes remain);
- DL-57 revocation;
- Contract D, with Contract A confirmation;
- DL-145 retention disposal;
- DL-136 erasure.

**7. Contract amendments (proposed):**
- the contract 0.2.0 (sections 0, 4.1, 9, 13 and 16);
- the DEC-05 recommendation, approval statement, tests and unknowns;
- the DEC-04 statement names RM-9 as conditional on the DEC-05 contract;
- on approval, the text moves into the Operational Trust contract as "Authorization restore
  integrity", which generates its requirements;
- the identity contract gains the two-condition use rule when comparison is specified (#163).

**8. Remaining implementation tests.** Scenarios 1 to 19 and the 13 DL-189 acceptance criteria
(contract section 13), plus the HA-DEV facts: backup hooks, network-mount exclusion, restore ordering
and App data persistence. None has run. They are future HA-DEV verification and Owner acceptance
gates.

**9. DEC-24 readiness.** No decision is added to DEC-24's blocking set. DEC-24 still requires the
Owner's statements on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 (section 23.1). This
direction removes the last open design question inside DEC-05. One Owner question remains inside
DEC-05: re-enrollment after an unreviewed restore. It can be answered with the DEC-05 statement and
does not block DEC-24.

**10. Exact Owner approval language.** The DEC-05 statement in section 23.1 (generated) and the
contract's section 16, including the separate re-enrollment question.

## 27. DEC-05 approved (DL-190)

> Added 2026-12-19. The Owner approved DEC-05 and the authorization-restore integrity contract v0.2.0. The
> approval is recorded verbatim as DL-190. **Approval is not implementation acceptance.** DEC-24 and
> every other Foundation decision stay PROPOSED.

- **Status.** DEC-05 is OWNER APPROVED in `foundation.json` and `owner-decisions.json`, with
  `approved_by: DL-190`. The generated statement in section 23.1 shows the status. Requirements that
  DEC-05 conditioned are no longer conditional on it; they stay conditional on DEC-03 and DEC-04 where
  those apply.
- **Owner's ruling on enrollment.** A restored consent record may support continued use of an
  existing, eligible Voiceprint, subject to valid authorization. Enrollment of a new Voiceprint requires
  renewed, Person-bound authorization confirmation.
- **GAP-39.** Resolved at the architectural contract level.
- **Contract.** The approved contract is incorporated into [operational-trust-contract.md](../contracts/operational-trust-contract.md) as the section *Authorization restore
  integrity*, with subsections for the restore model, knowledge-aware restoration, restore detection and
  the revocation reference, the reconciliation gate, revocation lifecycle reuse, and Voice Evidence
  after a restore. It adds no new decision, authorization mechanism or recovery subsystem.
- **Requirements.** BW-REQ-2005 to BW-REQ-2042 (38 new), generated by the established process; 2,042
  active. BW-REQ-2005 to BW-REQ-2037 are CAP-041 (WP-24); BW-REQ-2038 to BW-REQ-2042 are CAP-031 (WP-22,
  #163). No existing requirement's statement, feature, release or coverage class changed.
- **Open implementation obligations:**
  - G-1: WP-13, #226;
  - G-2: WP-21, #225;
  - G-3: WP-22, #163.

  The traceability table is in [authorization-restore-integrity.md](authorization-restore-integrity.md) section 18.
- **Verification and acceptance.** Scenarios 1 to 19 and the DL-189 criteria are future HA-DEV
  verification and Owner acceptance gates. None has run.

## 28. Readiness review of the six remaining component decisions

> **Superseded by section 29:** the Owner has since made the six statements (DL-191 to DL-196). This
> section is kept as the record of the review.
>
> Added 2026-12-19 under the Owner's directive *Final Owner Decision Reconciliation and Formal Closure of
> Six Foundation Components* (Issue #226). **Nothing here is approved.**
>
> That directive authorizes recording an approval only where the repository's governance permits it
> (its condition 6). The ledger does not: DL-184 and DL-186 state that DEC-03, DEC-04, DEC-08, DEC-09,
> DEC-10, DEC-12 and DEC-24 "stay PROPOSED until the Owner makes the approval statements". Every decision
> therefore stays PROPOSED until the Owner makes its decision-specific statement (section 23.1),
> exactly as DEC-05 was approved (DL-190). An agent never records an approval the Owner has not stated
> (AGENTS.md).

| Decision | Owner direction already recorded | Requirements | Open Owner choice | Classification |
|---|---|---|---|---|
| DEC-03 Configuration storage | DL-184 (D2 two-store model), DL-186 | 361 | None | **READY FOR FORMAL APPROVAL**; needs the Owner's statement |
| DEC-04 Removal | DL-184 (resolves X-3), DL-186, DL-190 (RM-9) | 51 | None | **READY FOR FORMAL APPROVAL**; needs the Owner's statement |
| DEC-08 People and Trust | DL-184, DL-186, DL-187 (GAP-40 rows), DL-189, DL-190 | 111 | None | **READY FOR FORMAL APPROVAL**; needs the Owner's statement (with or after DEC-03) |
| DEC-09 Explainability | DL-184, DL-185, DL-186 (RD-4, RD-5) | 92 | Optional: include the GAP-38 envelope (CA-3) now, or separately before WP-30B | **READY FOR FORMAL APPROVAL**; needs the Owner's statement |
| DEC-10 Extended Intelligence interface | None on the IF-11 additions or the eight contracts | 8 | Release 1.0 scope of the Core-side IF-11 contracts (question 1) | **BLOCKED BY SPECIFIC OWNER DECISION** |
| DEC-12 Automation interfaces | None on the catalog | 112 | AC-04 Asset At Risk while OD-98 is open (question 2) | **BLOCKED BY SPECIFIC OWNER DECISION** |

### 28.1 Per-decision review

**DEC-03 — Configuration storage.**
- **Statement:** section 23.1, item 1.
- **Direction:** DL-184 accepts D2 (htbw.household with a private Person partition; htbw.trust for
  authority; the recovery store separately governed; no htbw.people), and DL-186 accepts it in
  principle.
- **Contracts:** the Room Configuration contract paragraph, and the DL-151, DL-162 and DL-179 amendments
  (amendment table).
- **Contradictions:** none open. The approved DEC-05 contract adds a lineage identifier, a head version
  and a backup marker to htbw.trust, and a reference key to the config entry's data. These are schema
  content inside the D2 model, versioned forward, so the statement needs no change.
- **Unknowns:** Store cache read-back, `async_load` error wrapping and Repairs in SETUP_ERROR. All three
  are WP-13A test items, not architectural choices.
- **Implementation:** WP-13, plus G-1 (DEC-05).
- **Verification:** WP-13A, and X-1 on HA-DEV.

**DEC-04 — Removal.**
- **Statement:** section 23.1, item 3, now naming RM-9 as approved with DEC-05 (DL-190).
- **Direction:** DL-184 resolves X-3:
  - removal deletes Core configuration and authorization;
  - native objects and independently owned App data are preserved;
  - historical evidence follows its own retention.
- **Removal rules:** these cover integration, capability, Person and authorization removal, App data,
  Connected Storage, retention, the revocation reference (RM-9), failure handling and idempotent
  cleanup.
- **Contradictions:** X-4 (OD-36, Preservation Holds) stays open. It affects erasure under a hold in
  WP-30D, not the removal architecture or DEC-24.
- **Unknowns:** whether `recorder.purge_entities` removes long-term statistics (RM-3). This is a WP-72
  test item.
- **Verification:** removal tests per RM row.

**DEC-08 — People and Trust.**
- **Statement:** section 23.1, item 2. "The People boundary table" includes the two GAP-40 rows (DL-187).
- **Direction:** DL-184 sets the boundary: Person configuration in htbw.household, and access-granting
  records in htbw.trust. The Voice Evidence and Core split is preserved, with Person-bound enrollment
  and evidence-source authorization. DL-189 and DL-190 add the approved recovery model.
- **Contracts:** the identity contract (Contracts A to D) already states that the App compares eligible
  Voiceprints and returns match levels, and that Core combines evidence and resolves identity. No
  change is needed.
- **Unknowns:** DEC-20 (Person-scoped entities) is a separate decision; its output AC-03 is withheld
  under DEC-12.
- **Implementation:** WP-20 and WP-21 (#225), WP-22 (#163); G-2 and G-3.

**DEC-09 — Explainability.**
- **Statement:** section 23.1, item 5.
- **Direction:** DL-184 sets evidence memory as a BehavesWell capability. DL-185 makes the App optional.
  DL-186 sets the ownership split, RD-4 and RD-5, and the performance criteria.
- **Contradictions:** X-2, X-6, X-7 and X-8 are resolved by direction. They are carried by LA-1 to LA-7,
  which apply only on approval.
- **Unknowns:** measurement and App-backup questions; these are WP-30A test items. RD-2 is Release 2.0.
- **Dependencies:** DEC-23 (Advanced Analytics) sequences WP-30 and WP-40 design but does not change
  the statement.
- **Optional:** the Owner may add "and the Foundation minimum durable-evidence envelope ME-1 to ME-10
  (GAP-38, CA-3)", or approve it separately before WP-30B.

**DEC-10 — Extended Intelligence interface.**
- **Statement:** section 23.1, item 6.
- **Direction:** no earlier Owner direction covers the IF-11 additions or the eight Release 1.0 contracts.
  The directive of 2026-12-19 states that Extended Intelligence is a Release 2.0 capability, and that
  the Foundation accommodates it "without requiring Release 1.0 implementation" or "a mandatory
  Release 1.0 dependency".
- **The conflict:** the proposed statement makes the Core side of IF-11 a Release 1.0 deliverable,
  implemented and tested against a stub appliance. Its eight contracts include pairing (discovery,
  config flow, credentials) and the evidence request contract.
- **Classification:** it is unclear whether "without requiring Release 1.0 implementation" excludes that
  Core-side work. Choosing is an Owner decision, so DEC-10 stays blocked (question 1).
- **Also open:** OD-100 (Room-scoped authorization), the DEC-02 timeout value and GAP-05 are parameters
  of the interface, not blockers.

**DEC-12 — Automation interfaces.**
- **Statement:** section 23.1, item 7.
- **Direction:** no earlier Owner direction covers the catalog. The directive of 2026-12-19 gives
  principles: Native Home Assistant first, stable interfaces, and no redesign of working Concierge or
  automation behaviour. The catalog follows those principles: native sensor, binary_sensor and event
  entities, actions and service devices, with no deviation.
- **The conflict:** the statement approves AC-01 to AC-10, including AC-04 Asset At Risk. AC-04's meaning
  is "OD-98 semantics, unresolved" (X-5). Approving an output with an undefined meaning needs an Owner
  choice (question 2).
- **Dependencies:** DEC-21 (keep the governed terms) affects naming only. It can be confirmed with
  DEC-12.
- **Withheld outputs:** AC-03 (DEC-20) and AC-05 are not exposed, as proposed.

### 28.2 Exact Owner questions

1. **DEC-10, Release 1.0 scope of IF-11.** Choose one:
   - "Release 1.0 delivers the Core-side IF-11 contracts and stub-tested Core implementation; the
     appliance is Release 2.0" (the current recommendation);
   - "Release 1.0 defines and versions the IF-11 contracts only; the Core-side implementation and the
     appliance are Release 2.0".

   The DEC-10 statement is then made with the chosen wording.
2. **DEC-12, AC-04 Asset At Risk.** Choose one:
   - decide OD-98's meaning now;
   - approve the catalog with AC-04 withheld until OD-98 is decided: "…the automation catalog AC-01 to
     AC-10, the device anchoring, the event entity for outcomes and the withholding of AC-03, AC-05 and,
     until OD-98 is decided, AC-04".

### 28.3 Cross-decision consistency

- **DEC-05 (approved):**
  - DEC-04 now names RM-9 without the condition.
  - The DEC-08 identity-evidence row cites DL-190.
  - The duplicate X-6 is corrected: X-6 is the evidence-coverage contradiction (LA-3 and LA-4, with
    DEC-09), and the restore contradiction is X-9, resolved by DL-190.
- **Two-store model:**
  - DEC-03, DEC-04, DEC-05 and DEC-08 agree: configuration in htbw.household, authority in htbw.trust,
    recovery separate, and no third authority.
  - The restore reference is not an authority (BW-REQ-2017).
- **Specialized Apps:** Voice Evidence (DEC-08, DEC-05) and Explainability (DEC-09) own their data. Core
  owns policy and authorization. The two Apps never become authority (BW-REQ-2008).
- **Connected Storage:** no live Explainability database on it (DEC-09). The Voice Identity branch and
  the revocation reference are governed branches (DEC-05). Removal covers both (RM-9 and the capability
  rows).
- **Concierge and automation:** DEC-12 adds native outputs only. No working behaviour changes.
- **Requirements:** no new requirement is generated, because no decision was approved. The 2,042 active
  requirements keep their traceability.

### 28.4 DEC-24 readiness

DEC-24 needs the Owner's statements on DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12; DEC-05 is
approved. DEC-03, DEC-04, DEC-08 and DEC-09 can be stated now. DEC-10 and DEC-12 each need one answer
first (section 28.2). DEC-24 stays PROPOSED.

## 29. Six component decisions approved (DL-191 to DL-196); greenfield baseline (DL-197)

> Added 2026-12-19. The Owner approved DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12 with
> decision-specific statements after reviewing `98e84c3`, and authorized recording them. The statements are
> recorded verbatim as DL-191 to DL-196; the greenfield development direction is DL-197. **Architectural
> approval is not runtime acceptance.** DEC-24 stays PROPOSED: this section does not approve it.

### 29.1 Statuses and integration

| Decision | Status | Ledger | Contract section ([foundation-contract.md](../contracts/foundation-contract.md)) | New requirements | Gates that stay open |
|---|---|---|---|---|---|
| DEC-03 Configuration storage | OWNER APPROVED | DL-191 | Configuration persistence and consistency | BW-REQ-2044 to BW-REQ-2090 (47: CAP-112 33, CAP-009 14) | WP-13A, WP-13; X-1 Owner runtime acceptance of the adapted recovery trigger |
| DEC-04 Removal | OWNER APPROVED | DL-192 | Removal | BW-REQ-2091 to BW-REQ-2107 (17, CAP-131) | WP-72 removal verification; OD-36 (X-4) deferred |
| DEC-05 Configuration recovery | OWNER APPROVED (unchanged) | DL-190 | Operational Trust, Authorization restore integrity | BW-REQ-2005 to BW-REQ-2042 (earlier) | G-1, G-2, G-3 |
| DEC-08 People and Trust | OWNER APPROVED | DL-193 | People boundary | BW-REQ-2108 to BW-REQ-2127 (20, CAP-021) | WP-20, WP-21 (#225), WP-22 (#163); DEC-20 |
| DEC-09 Explainability | OWNER APPROVED | DL-194 | Explainability evidence memory | BW-REQ-2128 to BW-REQ-2185 (58: CAP-091 35, CAP-090 18, CAP-092 5) | WP-30A measurement and App UNKNOWNs; thresholds and the outbox bound set after measurement |
| DEC-10 Extended Intelligence interface | OWNER APPROVED | DL-195 | Extended Intelligence interface | BW-REQ-2186 to BW-REQ-2218 (33, CAP-162); BW-REQ-1979 defined (CAP-161) | WP-80 interface and stub testing; DEC-02 timeout; OD-100 |
| DEC-12 Automation interfaces | OWNER APPROVED | DL-196 | Automation interface | BW-REQ-2219 to BW-REQ-2232 (14, CAP-122) | OD-98 (X-5) for AC-04; DEC-20 for AC-03 |
| DEC-24 Foundation as design basis | **PROPOSED** | None | None | None | The Owner's own statement (section 23.6) |

BW-REQ-2043 (CAP-013) is the contract's introduction: architectural approval is not runtime acceptance.

### 29.2 Amendments applied

- **Requirement amendments (section 7), IDs kept:** BW-REQ-1825, BW-REQ-1827 and BW-REQ-1836 (DL-162
  sentences 2, 4 and 21) and BW-REQ-0143 (the Room Configuration contract paragraph), approved with DEC-03;
  BW-REQ-1586, BW-REQ-1587, BW-REQ-1596 and BW-REQ-1685 (DL-129 clauses 1, 2 and 11; DL-137 sentence 12),
  approved with DEC-09. Each statement now reads as amended, and each keeps its previous text and the
  approving ledger entry in its amendment history. No other requirement's statement or feature changed.
- **Ledger amendments LA-1 to LA-7 (section 7.1)** apply to DL-92, DL-129 and DL-137 through the
  *DL-191 – DL-197 annotation* in the decision ledger, which quotes the approved wording. Ledger rows are
  not rewritten.
- **DL-151 placement and Person rows, #162 decision B and DL-179 (snapshot source and subentry-deletion
  trigger).** The amendment tables name these amendments but give no replacement sentences. The
  annotation therefore states only what the approved items already fix: configuration in `htbw.household`
  (Person configuration in its private partition), authority in `htbw.trust`, one config entry without
  subentries, the snapshot source `htbw.household`, and the Merged Place triggers of the recovery
  adaptation (section 4.5). Nothing beyond the approved D2 items, the store table and section 4.5 is added.
- **Coverage.** No requirement is flagged AMENDMENT REQUIRED any more; the eight amendments are applied.

### 29.3 ME-1 to ME-10 consistency check (DEC-09 condition)

**Result: CONSISTENT; no discrepancy, so the envelope is approved with DEC-09.** CA-3 restates RD-5 as
the Owner directed it in DL-186. Without the App, the responsible component durably commits the complete
minimum evidence before a sensitive action proceeds. Reconstruction never satisfies the requirement, and
an absent App stops nothing ordinary. The ten fields are what an audit and authorization record needs:
action and contract version, times, mechanism, User, resolution outcome, subject Persons, purpose,
authorization outcome with the record versions it relied on, result, and correlation. They go only into
Stores DEC-03 already assigns: `htbw.identity`, `htbw.trust` history and `htbw.communication`. The
envelope adds no Store, no retention period and no biometric payload. Per-action enumerations stay with
the feature contracts (WP-30B, #163, #225).

### 29.4 DEC-10 Release 1.0 scope

Release 1.0 delivers the Core-side IF-11 contracts and a stub-tested Core implementation. The appliance
is Release 2.0 and is not built in Release 1.0. The interface stays dormant unless a compatible
appliance is explicitly configured and authorized, and Release 1.0 functions fully without Extended
Intelligence. Stub acceptance covers the nine items in DL-195. CAP-162 keeps R2-DEPENDENCY (a Release
1.0 interface for a Release 2.0 capability), now with the Owner's rank-1 evidence. CAP-160 stays Release
2.0. CAP-161 (the coding AI appliance) stays UNASSIGNED, and DEC-11 stays open. Its approved boundary
statement now defines BW-REQ-1979, which keeps its ID and replaces the feature placeholder.

### 29.5 DEC-12 withheld outputs

- AC-03: Person environmental evidence, withheld until DEC-20.
- AC-04: Asset At Risk, withheld until OD-98 is explicitly decided. Its meaning is not defined.
- AC-05: identity resolution status, withheld because Home Assistant cannot limit an entity's
  visibility to authorized users.

AC-01, AC-02 and AC-06 to AC-10 are approved and not built (AC-09 is implemented for P-09). The DEC-21
governed names (Room Environmental Status, Communication) are unchanged.

### 29.6 Greenfield development baseline and the Production boundary (DL-197)

Experimental HA-DEV configuration and test setup may be abandoned. HA-DEV will be reconfigured under the
approved Foundation, with no migration and no migration tooling for disposable HA-DEV data. Engineering
knowledge is preserved: findings, test evidence, accepted requirements, decisions, defects, lessons,
patterns and acceptance scenarios. The direction is recorded in
[ha-dev-clean-baseline.md](ha-dev-clean-baseline.md), [development-plan.md](development-plan.md),
[asset-intelligence-migration.md](asset-intelligence-migration.md) and
[foundation-architecture.md](foundation-architecture.md) section 21.

**Production boundary.** The direction does not authorize deleting, abandoning or migrating Production
household data. The Asset Intelligence production-data migration (#222) stays separately governed.
HA-DEV is not reset and no data is deleted.

### 29.7 Traceability changes

- **CAP-112.** CONFLICTING becomes R1-FOUNDATION on the Owner's DL-191 (rank 1). Its five earlier
  requirements, BW-REQ-1917 to BW-REQ-1921, move from *Unassigned (conflicting evidence)* to Release 1.0.
  No other existing requirement changed release.
- **CAP-091** is renamed "SQLite in the optional Explainability App", which LA-1 requires. Its keywords
  are unchanged, so no ledger unit moves feature.
- **Gaps resolved:** GAP-03, GAP-07, GAP-08, GAP-10, GAP-24 and GAP-34, plus GAP-06 and GAP-18 at the
  contract level.
- **Gaps partly resolved:** GAP-38 (Foundation part) and GAP-40 (rows).
- **Gaps with notes:** GAP-15 (HA-DEV part) and GAP-23.
- **Contradictions resolved by approval:** X-2, X-3, X-6, X-7 and X-8. X-1 stays the runtime gate; X-4
  (OD-36) and X-5 (OD-98) stay open.
- **Requirements:** 2,232 active (190 new, BW-REQ-2043 to BW-REQ-2232). None superseded and none
  renumbered.

### 29.8 Open obligations (unchanged)

- G-1 (WP-13, #226), G-2 (WP-21, #225), G-3 (WP-22, #163).
- WP-13A recovery verification, WP-30A Explainability measurement, WP-72 removal verification and WP-80
  interface testing.
- OD-36 (Preservation Holds) and OD-98 (Asset At Risk).

None is closed by this approval.

### 29.9 DEC-24 readiness

All seven component decisions DEC-24 depends on are approved (DL-190 to DL-196), and LA-1 to LA-7 are
approved with them. The section 19 items that depended on those approvals are therefore settled. OD-36,
OD-98, the performance thresholds and the App UNKNOWNs do not block DEC-24 (section 19).

**DEC-24 is ready for the Owner's decision and stays PROPOSED.** Its statement is in section 23.6.
WP-13A starts only after the Owner approves DEC-24 and gives an explicit implementation authorization.

## 30. DEC-10 and IF-11 reconciliation; DEC-24 decision preparation (2026-12-20)

> Governance reconciliation under the Owner's DEC-10 clarification of 2026-12-20 (Issue #226).
> Documentation only: no runtime code, appliance, deployment, HA-DEV or Production action, and no data
> action. **DEC-24 stays PROPOSED**; nothing here approves it or records a decision.

### 30.1 DEC-10 clarification against the accepted record

The Owner's clarification matches DL-195 and the Foundation contract (*Extended Intelligence
interface*). Release 1.0 delivers the Core-side IF-11 contracts and boundary, verified against a stub
appliance, inactive unless a compatible appliance is explicitly configured and authorized, with Core
fully functional without it (BW-REQ-2186 to BW-REQ-2188). Release 2.0 delivers the appliance, its
inference, its knowledge store, governed ingestion and the exchange itself (CAP-160, master-architecture.md
section 18). No new decision or requirement is needed for the clarification.

**Core is not a universal data gateway.** The accepted record already establishes this:

- the appliance authorizes source access itself (base IF-11, BW-REQ-2235);
- its knowledge store is appliance-local, never Core storage and never read by Core (BW-REQ-2240, RM-8);
- answers distinguish Core-governed from appliance-ingested household sources (BW-REQ-2197);
- source authorizations are independent of each other (DL-131, BW-REQ-1615);
- connecting more sources grants no operational authority (DL-153, BW-REQ-1801).

Source release allocations stay as governed:

- A Person's associations with their own email, calendar and other sources: CAP-022, Release 1.0.
- The Household Knowledge Provider pipeline: CAP-151, UNASSIGNED. DL-81 authorizes no mailbox or
  financial connector.
- The directional capability families: CAP-163, EXPLORATORY.

None of these sources is implemented.

### 30.2 Corrections

| # | Finding | Correction | Requirements |
|---|---|---|---|
| 1 | DEC-10 approved "IF-11 with the additions", but the Foundation contract carried only the twelve additions. Seven base clauses had no contract and no requirement: unknown major versions refused, authorization before any request with the appliance authorizing its own sources, the typed failures, revocation and purge, both-side audit, storage ownership, and derivation in provenance. | New contract subsection *IF-11 base contract*, quoting master-architecture.md section 18 verbatim. Minimal data and Correlation are carried by the additions, so they were not repeated. | BW-REQ-2234 to BW-REQ-2240 |
| 2 | The extractor's 20-character fragment guard dropped two approved units: "failure isolation" (DL-195 stub acceptance) and "ME-7: the purpose" (DL-194). | `requirements.py` keeps both verbatim through an explicit exception. Section 29.4's nine stub items are now all traced. | BW-REQ-2241, BW-REQ-2233 |
| 3 | Several documents still called IF-11 PROPOSED: master-architecture.md sections 3 and 18 (including the coding AI default), README criterion 2, foundation-architecture.md section 23 criterion 2 and the context diagram. | Status wording corrected. The historical records in sections 3, 5.3 and 22.1 are unchanged. | None |

Result: 2,241 active requirements and 0 superseded.
- No ID is renumbered.
- No existing requirement's statement, feature, release or decision links changed.

### 30.3 IF-11 contract assessment

**Satisfied by the accepted contract:**
- Identification and compatibility: handshake with versions and features; unknown major versions
  refused.
- Explicit configuration through a config flow. Zeroconf only offers that flow, and the interface
  stays dormant until the household configures and authorizes it.
- Authorization: before any request, with an authorization reference and scopes, independent source
  authorizations, re-check before disclosure, and revocation with acknowledgement.
- Request boundaries: correlation and idempotent retries, typed failures, a late result discarded,
  and the unavailable state (DL-41).
- Evidence: element-level provenance and source classes, minimal context, capture before disclosure
  (STOP SAFELY), and audit on both sides.

**Recovery:**
- Reconnection after a restart of either side goes through the reconnect handshake.
- Appliance removal leaves Core reporting unavailable.
- Core removal revokes the pairing (RM-8).
- Restored authorization is never automatic: source-scope associations live in `htbw.trust`, which
  is never recovered (DL-190, DL-193).

**Incomplete: implementation design within the contract, settled in WP-80 and needing no new
decision:**
- how an incompatible appliance is surfaced: the DL-41 "configured but invalid" state is the
  governed basis;
- the field allowlist contents per purpose;
- the stub's fixture set.

**Open:** the timeout value (DEC-02); Room context for General Questions (OD-100).

**Contradictory:** none in IF-11.

**Stub limits:** stub tests verify Core's conformance only. They are not evidence that the appliance
works, and they say nothing about end-to-end performance. Automated tests are not acceptance (AGENTS.md
*Verification*).

### 30.4 Open decisions and the Release 1.0 IF-11 scope

| Decision | Class | Reason |
|---|---|---|
| DEC-24 | A: blocks Release 1.0 implementation | No Foundation work package starts before it (section 21) |
| DEC-02 (performance and IF-11 timeout) | B: blocks a specific acceptance test | Timeout behaviour can be stub-tested with a configurable value; the accepted value needs measurement and the Owner |
| OD-100 (Room-scoped General Questions) | B | Room context in the allowlist for General Questions only |
| Performance thresholds, outbox bound | B | WP-30A measurement, then the Owner |
| DEC-11 (coding AI appliance) | C: Release 2.0 or later | No pairing by default (BW-REQ-1979) |
| DEC-20, OD-98, OD-36, DEC-16 | D: no effect on IF-11 | Person outputs, AC-04 meaning, holds and HA-DEV reset are outside IF-11 |

### 30.5 DEC-24 review

**Statement (section 23.6, verbatim).** "I approve the Foundation architecture as amended by my
decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 as the design basis for
implementation. The decision is recorded in the ledger by the Owner."

**What it decides.** It adopts foundation-architecture.md, this package and foundation.json, as
amended by the seven approvals, as the design basis for implementation. It does not authorize any
work package.

**Prerequisites.** All seven component decisions are approved (DL-190 to DL-196), and LA-1 to LA-7
are approved with them.

**Evidence for approval:**
- no remaining contradiction among the seven decisions (section 19);
- IF-11 is now complete in the contract (section 30.2);
- release allocations are unchanged;
- no product boundary changes;
- every open decision is named and none is resolved.

**Strongest counterargument.** "The Foundation architecture" names no version, and two parts of the
basis disagree with the record:
- The architecture document defers to this package where the two differ, notably on the number of
  configuration Stores. Approving all of it without a precedence rule could adopt superseded text.
- OD-36 is recorded as **closed by DL-133** in the open-decision index (and OD-39 by DL-132). This
  package, foundation.json and the Owner's DL-192 statement ("Preserve X-4 / OD-36 as an explicit
  deferred decision concerning Preservation Holds") treat it as open.

A further point: the statement says the Owner records the decision in the ledger, whereas DL-190 to
DL-197 were recorded by the engineering agent under the Owner's explicit authorization.

**New obligations.** The architecture's own content, beyond the seven decisions, would become the
design basis:
- the responsibilities FR-01 to FR-21;
- the implementation sequence (section 20);
- the Specialized App Standard (section 26);
- the IF-11 failure vocabulary.

None of these changes a release or a product boundary, and none adds a requirement. The requirements
stay governed by the contracts and the ledger.

**Recommended disposition:** approve, with narrower wording that pins the version, states which
source prevails, keeps open decisions open and matches the recording practice. Before approval, the
Owner may wish to say what the OD-36 deferral refers to (section 30.6).

**Proposed replacement wording (for the Owner to use, amend or reject):** "I approve the Foundation
architecture (foundation-architecture.md, foundation-decision-package.md and registers/foundation.json
at commit <sha>), as amended by my decisions on DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and
DEC-12 (DL-190 to DL-196) and read with DL-197, as the design basis for implementation. Where these
documents differ, the decision ledger and the contracts prevail, then the decision package. This
approval resolves no open decision, authorizes no implementation, deployment, HA-DEV reset or data
action, each of which needs its own authorization, and is not runtime or Owner acceptance. Record this
decision in the ledger."

### 30.6 Owner question (not blocking IF-11)

OD-36 is recorded as closed by DL-133 (deletion versus preservation) and OD-39 by DL-132 (Hold
governance). Does "X-4 / OD-36 … Preservation Holds" in DL-192 refer to a question those entries
leave open? For example: how holds apply to Core-removal erasure and to Explainability App evidence.
Or should the blueprint cite DL-132 and DL-133 instead? This review records no answer.

## 31. DEC-24 approved (DL-198); architecture-governed implementation

> Added 2026-12-20. Records the Owner's approval; changes no design content.

- **DEC-24: OWNER APPROVED** (DL-198). The design basis is foundation-architecture.md, this package and
  registers/foundation.json at `def35ef7a1f989b45f565cfd6a923c9ff355ae46`, as amended by DL-190 to DL-196 and
  read with DL-197. The decision ledger and accepted contracts prevail, then this package.
- **Status:** SUBSTANTIALLY COMPLETE. Governance is exception-driven: only the six escalation conditions in
  DL-198 reopen a specific architectural question, and only for the affected requirement, contract and
  work package.
- **Open decisions keep their status.** Each is resolved before the behaviour it controls is built; an
  unrelated open decision blocks nothing whose requirements and contracts are settled.
- **Not authorized:** runtime implementation (each work package needs its own authorization after the Owner
  accepts the Release 1.0 Implementation Baseline), Production deployment, Production data deletion or
  migration, Production configuration changes, HA-DEV reset.
- **OD-36** is recorded as planning exception PE-01 in
  [release-1-implementation-baseline.md](release-1-implementation-baseline.md) for targeted reconciliation; it
  blocks no unrelated work.
- Section 30.5's recommendation is superseded by the Owner's approval; section 23.6 is historical.
