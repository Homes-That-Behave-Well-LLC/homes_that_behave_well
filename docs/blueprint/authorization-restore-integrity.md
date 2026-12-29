# Authorization Restore Integrity (GAP-39)

> **Document status: Operational — Owner-approved as part of DEC-05 (DL-190, 2026-12-19); implemented 2026-12-29 with automated tests only, not deployed, not Owner accepted (section 19).**
> The normative text is incorporated into [operational-trust-contract.md](../contracts/operational-trust-contract.md) (*Authorization restore
> integrity*), which generates BW-REQ-2005 to BW-REQ-2042. This document keeps the evidence, rationale and
> traceability (section 18). Approval is not implementation acceptance.
> It resolves GAP-39 under the Owner directions recorded as DL-188 and DL-189 (2026-12-19, Issue #226).
> Creates no architecture authority: the [decision ledger](../governance/decision-ledger.md), accepted
> contracts and [authority order](../governance/authority-order.md) prevail. It supersedes the earlier
> proposal TR-1 to TR-7 in [identity-evidence-privacy-reconciliation.md](identity-evidence-privacy-reconciliation.md)
> (CA-2). Version 0.2.0-proposed, 2026-12-19, on `e2a789c`: the Owner's restore
> model (DL-189) is recorded in section 0; Voice Evidence restoration is verified against the code and
> rewritten (section 9); the reference's necessity is assessed per authorization class (section 4.1);
> Connected Storage is described as the governed storage it is; scenarios 16 to 19 and the Owner's
> acceptance criteria are added (section 13); the approval wording is revised (section 16). Version
> 0.1.0-proposed on `1601e8b`. Index: [README.md](README.md).

**Request classification (DL-180).** ENGINEERING (architecture governance). Secondary: security,
privacy, recovery, identity authorization, cross-capability contract reconciliation. Release 1.0
Foundation. Runtime implementation not authorized.

**Governing principles (DL-188):**
- Current trust is authoritative when available and trustworthy.
- A known later revocation overrides an older restored authorization.
- No evidence is not proof that no revocation occurred.
- Restoration never invents unknown history.
- A revocation reference may invalidate a grant but never grants authority.

**Governing principles added by DL-189:**
- Restored consent does not recreate a deleted Voiceprint.
- Voice Evidence uses the Voiceprints actually present.
- Restoration reuses the existing revocation and deletion logic.
- Connected Storage remains outside the Home Assistant backup and restore boundary.
- Core owns authorization; Voice Evidence owns biometrics; Explainability owns historical evidence.

---

## 0. Owner restore model (DL-189)

The Owner accepted this model on 2026-12-19. This section restates it; it is not a new decision.

| Responsibility | Owner of it | Restore behaviour |
|---|---|---|
| Backup and restoration of Core configuration and authorization records | Home Assistant | Restored from the chosen backup |
| Retained data on Connected Storage | The capability that owns each branch | Outside the backup and restore boundary: an older Home Assistant backup does not overwrite it |
| Voiceprints and their lifecycle | Voice Evidence | Never restored from Core configuration. The App uses the Voiceprints actually present |
| Person association, authorization and identity resolution | Core | Reconciled after a restore (sections 5 and 6) |
| Historical evidence | Explainability, when its optional App is installed | Its own restore and retention rules; never current authority |

**Four kinds of data stay distinct:**
1. Home Assistant backup data. Core's `.storage` and config entries are in every full backup. Each
   App's own `/data` is in that App's part of a backup.
2. App-owned historical or biometric data. Voiceprints and retained enrollment recordings are on
   Connected Storage (verified, section 9). Explainability history is held by its App.
3. Connected Storage. This is the governed BehavesWell household storage (P22; connected-storage.md;
   DL-151), reached through Home Assistant's own network storage. It holds asset documentation
   (Document Management) and the Voice Identity branch. It is not a recovery feature and not an
   unrelated option, and this contract creates no new storage foundation.
4. App-local technical storage. Voice Evidence's `/data` holds the model cache (excluded from App
   backups), App lifecycle state and the API secret, and nothing biometric.

**Backup standard.**
- Home Assistant owns backup scheduling and orchestration. Apps own their database consistency and
  their data lifecycle.
- There is no BehavesWell backup scheduler, no backup destination selector and no recovery-only App.
- Backup inclusion, restore ordering and App data persistence are verified in HA-DEV acceptance tests
  (section 13).

## 1. Verified Home Assistant restore capabilities (directive section 6)

Sources read 2026-12-19:
- the contributor documentation for the integration backup platform
  (https://contributors.home-assistant.io/core/integrations/backup/);
- Home Assistant Core `homeassistant/components/backup/{manager,websocket,const}.py`,
  `homeassistant/backup_restore.py` and `homeassistant/components/hassio/backup.py` (branch `dev`);
- Supervisor `supervisor/homeassistant/module.py` and `supervisor/backups/{backup,manager}.py`
  (branch `main`);
- the user documentation on backups and network storage.

| Question | Finding | Status |
|---|---|---|
| A. Supported pre-restore callback | None. The backup platform documents `async_pre_backup(hass)` ("Prepare for a backup") and `async_post_backup(hass)` ("Resume after a backup"). No restore hook exists in the documentation or in the restore code paths | VERIFIED (no hook) |
| B. Is Core running during restore? | No. Supervisor: `restore_homeassistant` calls `core.stop(remove_container=True)` before the configuration folder is replaced, and the manager starts Core in a `finally` block. Core installation: `CoreBackupReaderWriter` writes `.HA_RESTORE` and restarts; `backup_restore.restore_backup` restores during startup ("Restore complete, restarting") | VERIFIED |
| C. Pre-restore snapshot of current state | Not possible through a supported mechanism: no hook, and Core is stopped (Supervisor) or not yet running (Core installation) when the folder is replaced | VERIFIED |
| D. Restore detected after startup | Only through internal mechanisms: `.HA_RESTORE_RESULT`, the `SUPERVISOR_RESTORE_JOB_ID` environment variable, and the backup manager's `RestoreBackupEvent` and `last_action_event`, used by the backup integration itself. None is documented for other integrations. A restore started outside Core may not produce them | VERIFIED (internal only; not a supported contract) |
| E. Generation metadata in the restored config entry | Home Assistant adds none. The restored `.storage` files are exactly the backup's | VERIFIED |
| F. Do App and Core data restore together? | Not necessarily. Supervisor `do_restore_partial` takes Home Assistant, Apps and folders as independent options, and the restore dialog lets each part be chosen | VERIFIED |
| G. Can backup scope exclude a narrow recovery reference? | Integrations cannot add exclusions: `EXCLUDE_FROM_BACKUP`, `EXCLUDE_DATABASE_FROM_BACKUP` and Supervisor `HOMEASSISTANT_BACKUP_EXCLUDE` are fixed lists. A Supervisor restore replaces the whole configuration folder (`remove_folder(..., content_only=True)`); a Core restore keeps only `backups` and optionally the database | VERIFIED |
| H. Supported way to keep evidence outside the restored set | Yes, on Home Assistant OS and Supervised: the Supervisor excludes network-storage mounts under `share` and `media` from backups (`_folder_save`: "Ignoring %s because it is a network mount"). Content on the household's Connected Storage is therefore not replaced by a Home Assistant restore. Container and Core installations have no network storage | VERIFIED (source); behaviour on HA-DEV not yet observed |

**Also verified.** Supervisor backups call Core's `backup/start` and `backup/end` (`begin_backup` and
`end_backup` in `module.py`). These are handled by `handle_backup_start` and `handle_backup_end`, which
call the manager's `async_pre_backup_actions` and `async_post_backup_actions`. Core-installation
backups call the same actions in `_async_create_backup`. **So an integration's pre and post backup hooks
run for every Home Assistant backup.** Two details are not verified:
- the literal WebSocket type strings in Supervisor's constants, which were not read;
- whether the pre-backup hook's Store write is on disk before the Supervisor copies the folder. The
  hook is awaited before the copy begins, but this must be tested.

## 2. Recommended design

One design, three parts. Every part is native or an already-governed placement.

1. **Restore marker (native backup hooks).** `async_pre_backup` writes to `htbw.trust`:
   - a marker that this exact file state is being captured into a backup;
   - an opaque backup nonce and the trust head version (DL-104).

   `async_post_backup` removes the marker. In normal operation the marker is never present at
   startup, so a loaded `htbw.trust` that carries the marker was restored from that backup. The
   alternative is that a backup was interrupted by a crash, and the reconciliation treats both
   cases the same way.
2. **Revocation reference (household Connected Storage).** A small append-only, integrity-protected log
   in a new branch of the HTBW governed namespace on the household's Connected Storage (P22, DL-151):
   one new artifact class on existing storage, not a new storage foundation. Home Assistant backups do not contain it (section 1, H). It records only what is
   needed to recognize a later revocation (section 4). It never grants authority.
3. **Reconciliation gate (Core, at setup).** Before `htbw.trust` serves any sensitive purpose, Core runs
   the reconciliation in section 6. It compares the restored records with the reference by stable
   authorization identity and by log order, never by wall-clock time.

## 3. Current-versus-backup comparison

Current state cannot be captured before a restore (section 1, A to C). The design therefore preserves
the two parts of current state that matter outside the restored set:

- **the current trust head**, an opaque version identifier recorded in the reference at every
  committed trust change;
- **every revocation**, recorded at the moment it is committed.

A restored `htbw.trust` is compared with those:

| Restored | Reference | Meaning |
|---|---|---|
| Head H equals the reference's latest head | — | No rollback; nothing to reconcile |
| Head H found earlier in the reference log, at position p | Revocations after p | The restored state is older. Every revocation logged after p is a known later revocation (Scenario B) |
| Head H found at p | No revocation after p | Older state, no later revocation known: Scenario A, with the honest notice |
| Head H not in the reference | — | Order cannot be established (the reference may be from another installation, rolled back on the storage itself, or lost). No revocation is invented; any revocation it names for a restored grant is untrustworthy evidence (state D) |

**Compared fields, by stable identity:**
- the authorization identifier (opaque; DL-56 record identity);
- the stable `person_id`;
- the evidence source or resource reference;
- the purpose;
- the grant or revocation state;
- the record version identifier and the version it supersedes (DL-104 chain);
- the policy version.

The effective timestamp is recorded and shown to the household but **never used for ordering**. Clocks
can be wrong or set back, and DL-104 rejects monotonic counters across restore. Order comes from the
reference's own append order.

## 4. Revocation reference

| Aspect | Contract |
|---|---|
| Purpose | Only to identify known later revocations that invalidate restored grants (DL-188 clause 4) |
| Content | A lineage header and append-only entries. **Head:** the trust head version identifier. **Revocation:** the authorization identifier, `person_id`, evidence source reference, purpose, revoked version identifier, new version identifier, actor class (self, proxy, system), and the time (display only). **Narrowing:** a household-policy change that reduces sensitive processing (Voice Identity disabled; recording retention changed from keep to delete; an emergency suspension, GAP-49). **Erasure:** a `person_id` whose authorizations and Core data were erased (DL-136). **Backup:** a backup nonce and the head at that backup. Every entry carries a sequence number and an integrity code |
| Never contains | Grants, consent text, Voiceprints or recordings, BLE or presence history, credentials, Person configuration, display names, Explainability records. **No Voice Evidence-specific entries** (DL-189): no Voiceprint existence, deletion result or App state. A Person's voice consent withdrawal is an ordinary Core authorization revocation, recorded like any other purpose |
| Integrity | An HMAC over each entry, chained to the previous entry. The key is a random secret created with the household config entry and held in the entry's data. The lineage identifier is created with `htbw.trust` and restored with it. An entry that fails the check, or a chain break, makes the evidence untrustworthy (state D), never verified |
| Location | Connected Storage, in a new branch of the single HTBW namespace (connected-storage.md, "Governed namespace"), named by stable identifier only. It is one new artifact class on the governed storage (P22), introduced with the complete lifecycle declaration below, as DL-43 requires |
| Write rule | The trust commit is authoritative and never waits for the reference. A revocation is committed in `htbw.trust` and takes effect at once; the reference entry is appended after it, with retries. If the append fails, Repairs reports it. A revocation is never blocked or delayed because Connected Storage is unavailable |
| Lifecycle | Created when Connected Storage is first selected, or when the first trust change is committed with storage present. Kept for the life of the trust lineage. Head entries may be compacted, but the head recorded at each backup entry and every entry after the oldest backup entry still listed are kept. Revocation, narrowing and erasure entries are kept for the lineage's life (they are small and hold no personal content beyond identifiers). Deleted with the integration (DEC-04, as a new removal matrix row) and when the household removes HTBW's Connected Storage selection after confirmation (DL-151) |
| Without Connected Storage | No reference exists. Every restore is Scenario A (section 7). Voice Identity already requires Connected Storage, so the reference exists whenever a Voiceprint can exist |
| Rejected locations | See section 15 |

### 4.1 Is the reference needed? (DL-189 clause 5)

The reference is needed only where a revocation would otherwise leave no surviving trace outside the
Home Assistant backup.

| Authorization | Surviving trace without the reference | Reference needed? |
|---|---|---|
| Use of Voice Evidence for a Person | Yes. The withdrawal ran Contract D, so the Voiceprint is gone from Connected Storage. Use needs both a valid authorization and an existing eligible Voiceprint (section 9) | **No.** The existing lifecycle already prevents use |
| New voice enrollment after a withdrawal | No. Restored consent reads as granted, and the absence of a Voiceprint does not prove a withdrawal | Yes, as an ordinary authorization entry (otherwise Scenario A with review; see the Owner question in section 9) |
| Personal-device identity-evidence purposes (phone, watch, BLE) | No. The purpose lives only in `htbw.trust` | **Yes.** This is the verified gap |
| Delegated access, voice authorization, General Questions, historical access | No. Core-only records | Yes |
| Household narrowings: Voice Identity disabled, recording retention changed from keep to delete, emergency suspension | Partly. The biometric deletion survives on Connected Storage, but the restored setting reverts. A restored "keep" is mirrored to the App, and a restored "enabled" re-provisions the branch (section 9, gap G-1) | Yes, for the Core household setting only |
| Person erasure | No. Core-owned data | Yes |

Without the reference, every row that says "Yes" falls back to Scenario A: the backup's state is
restored with notice A and household review. The Voice Evidence use row is unaffected, because it
relies on the Voiceprints actually present.

## 5. Restore state classification

States apply per restored authorization. "Sensitive purposes" are:
- the DL-56 identity-evidence and biometric purposes;
- voice authorization;
- delegated access;
- General Questions authorization;
- historical access grants.

| State | Active? | Sensitive use | Household notice | Cleanup | Retry and Repairs | Evidence recorded | Final verification |
|---|---|---|---|---|---|---|---|
| A. No later revocation evidence | Yes, as restored (Owner Scenario A) | Permitted | Notice A: restored, please review | None | None | Reconciliation record: restored head, reference coverage (present, absent, unreachable), outcome | The restored record unchanged; notice delivered |
| B. Verified later revocation | **No.** The revocation is re-applied as a new version that references the reference entry | Blocked immediately | Notice B | The existing revocation lifecycle for that purpose (section 8) | Retried until verified; Repairs on failure (state F) | Reconciliation record with the reference entry | Purpose inactive; dependent data state verified (for example Contract D `deleted`) |
| C. Contradictory evidence | **No** for the named authorization | Blocked | Notice C, with a review action | None until the household decides; nothing deleted | Repairs until resolved | Both versions of the evidence | The household's decision recorded as a new event |
| D. Untrustworthy evidence | **No** for the authorizations the untrustworthy entry names; others as in A | Blocked for those | Notice C | None; nothing deleted | Repairs | The failed check | The household reviews, or the reference is repaired and re-read |
| E. Cleanup in progress | No | Blocked | None until complete or failed | Running | Automatic retry with backoff | Progress | Moves to G or F |
| F. Cleanup failed | No (the revocation stands) | Blocked | Notice D | Retried | Repairs, never shown as complete | Failure reason | The issue stays open until verified |
| G. Reconciled | As decided: B → inactive; A → active | Per outcome | Notice E (summary) | Done | Repairs closed | Final record | All authorizations in a terminal state |
| H. Pending (reference configured but unreachable after a detected restore) | Restored grants not yet usable for sensitive purposes; ordinary home control continues | Blocked | Notice F; the Repairs fix flow offers "retry" or "continue without the revocation reference" (an administrator's explicit choice, then state A) | None | Retried while the storage returns | Reachability | Reconciled once reachable, or the household's choice recorded |

**Contradiction (C)** covers these cases:
- the same authorization identifier with a different Person, source or purpose;
- a Voiceprint the App holds for a Person whose restored trust has no voice consent (section 9);
- an Explainability record of a later revocation that the reference does not hold (section 10).

**Restored grant used before reconciliation (scenario 14).** The gate runs during setup, before any
sensitive purpose is served. Until a restored state reaches A, B or G, sensitive purposes fail closed
with a named reason (DL-41). On a normal start with no marker and the storage not yet reachable, Core
proceeds and reconciles when the reference becomes reachable.

## 6. Reconciliation sequence

1. **Identify.** At setup, load `htbw.trust`. A restore marker, or a head that differs from the
   reference's latest head, means "restored". Enter the gate: sensitive purposes fail closed. Capability
   branches are not provisioned again until household narrowings are reconciled (gap G-1).
2. **Obtain evidence.** Read the reference. Verify the lineage and the integrity chain. Read the Voice
   Evidence App's Contract A state where configured: the Voiceprints actually present, never inferred. Read Explainability (optional, corroboration only;
   section 10).
3. **Compare.** Compare each restored grant with the reference entries after the restored head
   (section 3).
4. **Classify.** Give each authorization one state, A to H.
5. **Prevent.** States B, C, D and H are inactive at once. No household acknowledgement is required
   to disable a known-revoked permission (DL-188 clause 3).
6. **Revoke.** For B, run the existing revocation lifecycle for that purpose (section 8).
7. **Clean up.** Run the purpose's dependent cleanup (Contract D for voice; nothing extra for device
   purposes).
8. **Verify.** Confirm the dependent state, for example the App's `deleted` result or the purpose's
   absence from eligibility.
9. **Record.** Commit the reconciliation outcome in `htbw.trust` history as a governed change. It
   meets the GAP-38 envelope (CA-3) and is captured into Explainability where the App is enabled.
   Append a head entry to the reference.
10. **Notify.** Notices A to F (section 12), through Repairs and a governed System Communication
    (DL-142).
11. **Review.** Present states A, C, D and H for household review. Each decision is a new event, made
    by the subject for their own records (DL-56, DL-57).

Afterwards the backup marker is cleared and trust continues from the restored head with new
version identifiers (DL-104 opaque identity, so no counter collides).

## 7. Core-only behaviour (no Apps, possibly no Connected Storage)

| Situation | What Core can compare | What may be lost | Behaviour |
|---|---|---|---|
| Connected Storage selected, no Apps | Restored trust against the reference | Revocations made while the storage was unreachable and never appended | Full design; states A to H |
| No Connected Storage | Nothing outside the restored set | Every change after the backup | The marker identifies the restore, or an interrupted backup. Every restored authorization is state A with notice A. Nothing is invented and nothing is claimed |
| Restore of a backup made before this feature existed | No marker; the reference (if any) has heads | — | Detected by head mismatch when a reference exists; otherwise not detectable. Disclosed as a residual limit |

No Explainability App is needed in any row. Core never claims to have detected a revocation whose
evidence no longer exists. Notice A says that changes after the backup may not be shown.

## 8. Revocation cleanup reuses the ordinary lifecycle

Restoration reconciliation calls the same governed operation as an ordinary withdrawal or revocation.
There is no second deletion implementation.

| Purpose | Ordinary lifecycle reused | Not affected |
|---|---|---|
| Device identity evidence, presence or room context (for example a watch) | DL-56 purpose withdrawal: that purpose's evidence becomes ineligible | The device association and other authorized purposes stay |
| Voice enrollment and use | DL-56 withdrawal: evidence ineligible immediately; Contract D deletes the Voiceprint and retained recordings, verified (BW-REQ-0743) | Other identity sources |
| Recording retention (narrowing) | DL-145 keep-to-delete transition: recordings deleted, verified by the App | The Voiceprint |
| Delegated access, voice authorization, General Questions authorization | DL-57 revocation: immediate and prospective | Past actions stay attributed to the grant valid at the time |
| Historical access or attribution | Purpose withdrawal; past records are not rewritten | Records under their own retention and individual-rights rules (DL-122, DL-136) |
| Person erasure | DL-136 erasure of Core-owned data (OP-06), re-run; Contract D | The native Person, which Core never deletes; Repairs tells the household |

## 9. Voice Evidence restoration (DL-189)

**Rule.** Core may use Voice Evidence for a Person only when both of these hold at the time of use:
1. a valid authorization: reconciled Voice Identity consent (DL-56), with Voice Identity enabled for the
   household;
2. an existing eligible Voiceprint: the App reports it through Contract A as existing and current.

Restored consent is never proof that a Voiceprint exists. A deleted Voiceprint is never recreated from
restored Core configuration. Voice Evidence uses the Voiceprints actually present.

### 9.1 Existing implementation, verified at `e2a789c`

Read-only inspection; nothing was changed.

| Concern | Verified behaviour | Where |
|---|---|---|
| Voiceprint storage location | Voiceprints (`voiceprints/<hashed person key>/`) and retained recordings live only below the Voice Identity branch of HTBW Connected Storage, with no fallback: while no branch is attached, nothing biometric is written anywhere | `apps/htbw_voice_evidence/htbw_voice_evidence/storage.py` (module docstring, `BiometricStorageUnavailableError`); `external_storage.py`; `config.yaml` (`map: share`) |
| App-local storage | `/data` holds `models/` (excluded from App backups by `backup_exclude`), `state/app_state.json` and `auth/`. Legacy Phase 2 biometric artifacts in `/data` are counted but never read, promoted or migrated | `storage.py`, `runtime.py` `_init_storage`, `config.yaml` |
| Startup initialization and branch attach | At startup and periodically, the App discovers the branch by the opaque root identifier Core mirrors into its options, and fails closed on no match or several matches. On every attach, including after a restore or reinstall, it revalidates every Voiceprint before any is reported | `runtime.py` `refresh_external_storage`, `_revalidate_voiceprints`; `external_storage.py` `discover_branch` |
| App health | `/v1/health` and the Contract A status report availability; Core projects it into a Repairs issue, at most one, after repeated transient failures | `runtime.py` `availability`, `health_payload`; `custom_components/htbw/voice_evidence.py` `async_project_issue` |
| Voiceprint inventory | Contract A lists only revalidated Voiceprints, and only while the App is available. The state is `current` or `incompatible` | `runtime.py` `_voiceprints_payload` |
| Person association | Keyed by the stable `person_id`, hashed for paths; one Voiceprint per Person (a second requires deletion first) | `storage.py`, `VoiceprintAlreadyExistsError` |
| Existence as Core sees it | App-authoritative: `voiceprint_exists` returns None (unknown) unless the App is available, and is never read as "not enrolled" | `voice_evidence.py` `VoiceEvidenceManager.voiceprint_exists` |
| Enrollment state and re-enrollment eligibility | Enrollment is offered only when storage and the App are healthy, Voice Identity is enabled, consent is granted and no Voiceprint exists | `custom_components/htbw/voice_enrollment.py` `evaluate_enrollment_readiness` |
| Consent | No canonical consent record exists yet, so consent is always NOT_GIVEN and enrollment is never available (#225) | `voice_enrollment.py` `voice_identity_consent` |
| Missing Voiceprint | Absent from Contract A. Nothing is inferred, and no Voiceprint is rebuilt from Core data (Core holds none) | as above |
| Deletion lifecycle | Contract D per Person and per household. It is confirmed only by the App's `deleted` answer followed by a Contract A report without the Person. Household deletion blocks biometric writes until a branch is provisioned again | `voice_evidence.py` `async_delete_enrollment`, `async_delete_household`; `lifecycle.py` `delete_household_verified`, `allow_biometric_writes` |
| Retention | Core mirrors the household setting into the App's options, and the App reports it as applied only after verified disposal | `voice_evidence.py` `_async_reconcile_retention`; `lifecycle.py` `apply_retention` |
| Use (comparison) | Not implemented: the App API has only status, health and deletion (#163) | `api.py` |

**Conclusion.** The existing design already gives the Owner's Voice Evidence restore behaviour for
biometrics. A restore cannot bring a Voiceprint back, because it is not in the backup. Core reads
existence from the App and never infers it. Deletion is verified. The App revalidates whatever is
present. **This is reused and not redesigned. No Voice Evidence recovery infrastructure is added.**

### 9.2 Outcomes

| Restored Core authorization | App (current) | Later revocation known? | Outcome |
|---|---|---|---|
| Consent granted | No Voiceprint | No | A: consent restored with notice A. Voice Evidence is not used, because no Voiceprint exists. Re-enrollment: see the Owner question below |
| Consent granted | No Voiceprint | Yes | B: withdrawal re-applied; nothing to delete; absence verified through Contract A |
| Consent granted | Current Voiceprint | No | A: usable, because both conditions hold, with notice A and review |
| Consent granted | Current Voiceprint | Yes | B: inactive at once; Contract D deletes the Voiceprint and recordings; verified |
| No consent (the backup predates it) | Voiceprint exists | — (a grant is never in the reference) | C: never used, because the authorization is missing. The Person chooses "confirm my consent" (a new grant) or "remove my Voiceprint" (Contract D). Nothing is deleted automatically |
| Any | App unavailable | Any | Existence unknown: Voice Evidence is not used, and nothing is inferred or deleted. Reconciled when the App reports |
| Voice Identity enabled (restored) | Branch removed after a later disable | Yes (narrowing entry) | B: Voice Identity stays disabled and the branch is not provisioned again (requires remediation G-1) |
| Voice Identity enabled (restored) | Branch removed after a later disable | No | A: Voice Identity restored as enabled with notice A. The branch is provisioned empty, and nothing biometric returns |
| Retention keep (restored) | Recordings already deleted | Yes (narrowing entry) | B: delete re-applied; the App reports none remain |

The one-Voiceprint rule (I1) is unchanged. Core never holds Voiceprints. Explainability never decides
Voiceprint state.

### 9.3 Gaps found (documented only, not implemented)

| ID | Gap | Effect | Smallest remediation |
|---|---|---|---|
| G-1 | At setup, Core re-provisions every enabled capability's branch (`external_storage.py` `async_refresh`, with Voice Identity enabled from the restored configuration) before any restore reconciliation. When the App sees the branch again, it lifts its household-deletion write block (`allow_biometric_writes`) | A restore taken before a household Voice Identity disable turns Voice Identity back on with an empty branch. No Voiceprint is recreated, and enrollment still needs per-Person consent | An ordering rule in the reconciliation gate (section 6, step 1): reconcile household narrowings before capability provisioning, and do not re-provision a branch whose disable is known. No new subsystem |
| G-2 | The canonical consent record does not exist (#225) | Restored-consent behaviour cannot run or be tested yet. The current code fails closed | Implement the consent record under #225 with the restore fields this contract names (stable identity, DL-104 versions). No change here |
| G-3 | No comparison request exists (#163) | The two-condition rule has nothing to guard yet | When comparison is implemented, check both conditions per request: reconciled authorization, and Contract A existence in state `current`. Treat unknown as not eligible |

**Answered by the Owner (DL-190):** "A restored consent record may support continued use of an existing,
eligible Voiceprint, subject to valid authorization. However, enrollment of a new Voiceprint requires
renewed, Person-bound authorization confirmation." (BW-REQ-2040, BW-REQ-2041.) The original question
follows as history.

**Owner question (re-enrollment after an unreviewed restore).** Restored consent with no Voiceprint
passes today's enrollment prerequisites once #225 exists. Scenario A keeps restored grants active with
review, but enrollment creates a new biometric.

Recommendation: a restored voice consent that has not been reviewed does not satisfy the enrollment
prerequisite. It does not block use of a Voiceprint that already exists. The change is one prerequisite
in the existing enrollment gate.

This question is listed in section 16 and is not decided here.

## 10. Explainability restoration

The optional App may hold authorization-change events as historical evidence. It is never current
authority and never a prerequisite.

- **Corroboration only.** An App record of a later revocation that the reference also holds adds
  provenance. An App record that the reference lacks makes the authorization C (contradictory): it is
  inactive and goes to review, with no destructive cleanup. A permission is never restored from a
  historical record.
- **Its own restore.** The App validates its snapshot and never reactivates authorization (DL-186;
  architecture section 25.8). Its history follows its own retention and individual-rights rules.
- **Record.** The reconciliation outcome is a governed change in `htbw.trust` history. It is captured
  into Explainability where the App is enabled (Mode B), and otherwise kept in the owner Store
  (Mode A, RD-5).

## 11. Failure and recovery

| Failure | Behaviour |
|---|---|
| Reference unreachable after a detected restore | State H; ordinary control continues; Repairs offers retry or an explicit choice to continue without it |
| Reference integrity failure or chain break | State D for the entries concerned; Repairs; nothing deleted |
| Reference from another lineage (reinstall) | Ignored for comparison and reported; Scenario A |
| Reference older than the restored trust (storage rolled back) | The restored head is not in the reference: no invention; Repairs reports that the reference is behind |
| Cleanup interrupted (restart) | Idempotent: the revocation is already committed; cleanup resumes at setup (E → G or F) |
| Cleanup fails | State F; the revocation stands; Repairs until verified; never shown as complete |
| Backup interrupted (marker without a restore) | Reconciled exactly as a restore. With a reference, the head matches and the result is G with no notice; without one, notice A says a restore "may have happened" |
| Append to the reference fails at revocation time | The revocation stays in force; append retried; Repairs. If a restore happens before the append succeeds, that revocation is unknown (Scenario A, disclosed) |

## 12. Household notifications (proposed wording)

The wording is natural language, with no legal claim, and never implies that restored items were
independently verified.

- **A. Restored, no later changes known.** "BehavesWell was restored from a backup made on [date].
  Permissions are as they were then. Changes made after that backup may not be shown here. Please
  review the permissions for each person."
- **B. Later revocation applied.** "After the backup, [Person] turned off [purpose]. That choice still
  applies, so BehavesWell has turned it off again. [Voice profile removed. / Nothing else changed.]"
- **C. Conflicting information.** "BehavesWell found conflicting information about [Person]'s
  [purpose] after a restore. It is paused until it is reviewed. Nothing has been deleted."
- **D. Cleanup could not finish.** "[Person]'s [purpose] is off, but BehavesWell could not finish
  removing [voice profile / recordings]. It will keep trying. [Fix: check the storage connection.]"
- **E. Completed.** "Restore check complete: [n] permissions restored for review, [m] turned off
  again because they were turned off after the backup."
- **F. Waiting for storage.** "BehavesWell was restored from a backup and is waiting for your storage
  to check for later changes. Voice and device recognition are paused until then."

## 13. Security acceptance scenarios

None has run. Owner acceptance is the Owner's runtime validation on HA-DEV after implementation.
Automated tests are not acceptance.

| # | Setup | Expected authorization state | Required evidence | Backend enforcement | Cleanup | Verification |
|---|---|---|---|---|---|---|
| 1 | Grant, backup, revoke, restore; reference intact | B: inactive | Reference revocation after the restored head | Gate blocks before use | Ordinary lifecycle | Purpose ineligible; record and notice B |
| 2 | Grant, backup, revoke, restore; no Connected Storage | A: active, flagged | Marker only | None beyond notice | None | Notice A; no invented revocation |
| 3 | Current trust readable before restore | Not applicable: no pre-restore capture exists (section 1) | — | — | — | Documented limitation; the design does not depend on it |
| 4 | Current trust corrupt before restore (C2) | Restored per the reference: B or A | Reference | Gate | As B | The corruption protocol and then the gate, in order |
| 5 | Restored trust holds a grant the reference revoked | B | Reference entry | Gate | Lifecycle | As 1 |
| 6 | Reference names the same identifier with a different Person or purpose | C | Both | Inactive | None | Review recorded |
| 7 | Cleanup interrupted by a restart | E → G | Committed revocation | Inactive throughout | Resumed | Idempotent completion |
| 8 | Contract D fails | F | App `delete_failed` | Inactive | Retried | Repairs open; never shown deleted |
| 9 | Core only, reference present | A or B | Reference | Gate | Lifecycle | No App needed |
| 10 | Voice Evidence App installed | Section 9 table | Contract A plus reference | Gate; App never used for an ineligible Person | Contract D | App reports the expected state |
| 11 | Explainability App installed | Unchanged decision; corroboration | Reference (App optional) | Gate | — | The App record alone never revokes or grants |
| 12 | Both Apps installed | As 10 and 11 | — | — | — | — |
| 13 | App and Core restored from different backups | Core per the reference; App revalidates (BW-REQ-0769); a mismatch is C | Both | Gate | Contract D only on B | No resurrection; no use without consent |
| 14 | Restored grant requested before reconciliation completes | Denied with reason "restore check in progress" | Gate state | Gate | — | Request refused; ordinary control unaffected |
| 15 | Household review after notice A | Each review a new event by the subject | Review records | Self-service rules (DL-56) | — | An administrator cannot confirm another adult's consent |
| 16 | Restored consent, no Voiceprint (deleted after the backup), no later revocation known | A: consent restored; Voice Evidence not used | Contract A shows no Voiceprint | Use requires both conditions | None | No Voiceprint recreated; notice A; enrollment per the Owner question in section 9 |
| 17 | Restored consent, current Voiceprint, no later revocation known | A: usable | Contract A `current` | Both conditions checked before use | None | Notice A; review offered |
| 18 | Voice Evidence App unavailable after a restore | Voice Evidence not used; existence unknown | Contract A unavailable | Unknown is not eligible | None; nothing deleted | Reconciled when the App reports |
| 19 | Connected Storage unavailable after a restore | Reference-dependent authorizations: state H; Voice Evidence unavailable (no biometric storage) | Reachability | Gate | None | Reconciled when storage returns, or the household's explicit choice is recorded |

**Owner acceptance criteria (DL-189) mapped to scenarios.** None has passed. All are future HA-DEV
verification and Owner acceptance gates.

| Criterion | Scenarios |
|---|---|
| Restored consent with no Voiceprint | 16 |
| Restored consent with a valid Voiceprint | 17 |
| Known later revocation | 1, 5 |
| Unknown later revocation | 2 |
| Contradictory authorization evidence | 6 |
| Interrupted revocation cleanup | 7, 8 |
| Core-only installation | 2, 9 |
| Voice Evidence App available | 10, 17 |
| Voice Evidence App unavailable | 18 |
| Connected Storage unavailable | 19 |
| Partial Core and App restoration | 13 |
| Household review notification | 2, 15 |
| Authorization reconciliation before use | 14 |

HA-DEV verification also covers the facts this contract relies on:
- the backup hooks run, and the marker is on disk before the copy;
- network-storage mounts are not in backups;
- Core and Apps can be restored in either order;
- App `/data` persists across App updates and restores.

## 14. Foundation reconciliation

| Item | Effect |
|---|---|
| DEC-03 | `htbw.trust` gains a lineage identifier, a head version identifier and the backup marker field; the config entry's data gains the reference key. Schema versioned forward |
| DEC-04 | New removal matrix row: the revocation reference is removed with the integration, and with the Connected Storage selection after confirmation |
| DEC-05 | Carries this contract (replacing TR-1 to TR-7) |
| DEC-08 | Unchanged (CA-1 rows stand). Core owns Person association and authorization; Voice Evidence owns biometrics (DL-189) |
| DEC-09 | Explainability is corroboration only and never a prerequisite; the outcome is recorded under RD-5 |
| DEC-10 | IF-11 requests are served from reconciled trust only (the gate) |
| DEC-12 | None (no automation entity) |
| DEC-24 | No new blocking decision: GAP-39 stays inside DEC-05 |
| DL-56 | Scenario A keeps restored consent effective and flagged for review, so the earlier TR-4 tension with "never silently expires" is gone. A re-applied withdrawal references the original record's actor class; a proxy is never shown as self |
| DL-57 | Revocation stays immediate and prospective; the reference never grants |
| DL-92, DL-129, DL-137 | The reconciliation is a governed change in the owner Store; no new repository |
| DL-104 | Ordering by opaque versions and log order, never a counter or a clock |
| DL-151, connected-storage.md, P22 | One new artifact class in the governed namespace, with a complete lifecycle declaration (section 4). No new storage foundation. The Voice Identity branch is unchanged |
| DL-189 | Owner restore model (section 0), Voice Evidence rule (section 9), reference scope (section 4.1) |
| DL-175 | **Native-First assessment.** Home Assistant's backup hooks and network storage are used, and Home Assistant keeps backup scheduling and orchestration. No native mechanism keeps integration data outside a restore (section 1). The reference is a Core-owned record placed on the governed Connected Storage (P22) rather than in `.storage`. That placement departs from Home Assistant's default for integration data, so the approval statement names it explicitly for this use case only, and nothing is inferred |
| Requirements | None created now. On approval, the contract text moves into the Operational Trust contract (a new section, "Authorization restore integrity"), which generates its requirements |

## 15. Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Capture current trust before restore | No supported hook; Core is stopped or not yet started (verified) |
| Read internal restore signals (`.HA_RESTORE_RESULT`, `SUPERVISOR_RESTORE_JOB_ID`, backup manager events) | Not a documented integration contract; a restore started outside Core may not produce them |
| Mirror the whole of `htbw.trust` off the host | A second authorization store (DL-188 clause 4) |
| Fail closed on every sensitive purpose after any restore (the earlier TR-4) | Contradicts Owner Scenario A |
| A local file in `/config`, `/share` or `/media` | Restored with the backup (folders are backup parts); exclusions cannot be added |
| The Voice Evidence App's data folder | Restored with the App, possibly from a different backup |
| The optional Explainability App | Optional; restored with its own backups; historical evidence is not authority |
| Order by timestamps | Clocks can be wrong; DL-104 rejects counters across restore |
| A new service | Not needed; the reference is a file on existing storage |
| Voice Evidence-specific recovery records (Voiceprint existence or deletion mirrored in Core or in the reference) | Redundant: Voiceprints already live outside the backup, and the App reports what is present (DL-189) |
| A BehavesWell backup scheduler, destination selector or recovery App | Home Assistant owns backup orchestration (DL-189) |

## 16. Exact Owner approval wording (approved; DL-190)

The Owner approved DEC-05 and this contract v0.2.0 on 2026-12-19 in their own words, recorded verbatim
as DL-190. The proposed wording below is kept as history.

"I approve the authorization-restore integrity contract (authorization-restore-integrity.md, version
0.2.0) as part of DEC-05. It applies the restore model I set out in DL-189:
- a restore marker written through Home Assistant's backup hooks;
- a revocation reference on the household's Connected Storage. It records only trust heads, Core
  authorization revocations, household-policy narrowings, erasures and backup markers. It never
  grants, and it holds no Voice Evidence-specific records;
- a reconciliation gate that runs before capability storage is provisioned again. The gate:
  - blocks known-revoked restored grants without waiting for acknowledgement;
  - restores unknown cases as they were, with a review notice;
  - keeps sensitive permissions inactive on contradictory, untrustworthy or unavailable evidence for
    the authorizations concerned.

Core uses Voice Evidence only with a valid authorization and an existing eligible Voiceprint. Restored
consent never recreates a deleted Voiceprint. Known revocations are re-applied through the existing
revocation and deletion lifecycles. I approve placing the revocation reference on Connected Storage for
this use case only."

**Separate Owner question (section 9):** "A restored Voice Identity consent that has not been reviewed
[does / does not] satisfy the enrollment prerequisite." Recommended: does not.

GAP-41 to GAP-50 remain separate decisions; section 17 records only how this contract affects them.

## 17. Effect on GAP-41 to GAP-50

| Gap | Change in recommended disposition |
|---|---|
| GAP-41 | None. Each purpose is its own reference entry, so separate authorizations work as recommended |
| GAP-45 | **Refined:** Home Assistant backups do not contain Voiceprints or recordings on Connected Storage (verified). Biometric copies exist only where the household backs up its own storage. Recommendation (c) stands, with this fact disclosed |
| GAP-49 | **Refined:** an emergency suspension is a narrowing entry, so a restore cannot undo it |
| GAP-50 | None (legal holds never resurrect) |
| Others | None |

## 18. Traceability and implementation obligations (DL-190)

**Chain.** DEC-05 (OWNER APPROVED) → DL-190 → GAP-39 (resolved at the architectural contract level) →
the Operational Trust contract, *Authorization restore integrity* → BW-REQ-2005 to BW-REQ-2042 →
implementation obligations → verification (scenarios 1 to 19, section 13) → Owner acceptance.

| Contract subsection | Requirements | Feature (work package, issue) |
|---|---|---|
| Restore model | BW-REQ-2005 to BW-REQ-2008 | CAP-041 (WP-24) |
| Knowledge-aware restoration | BW-REQ-2009 to BW-REQ-2014 | CAP-041 (WP-24) |
| Restore detection and the revocation reference | BW-REQ-2015 to BW-REQ-2022 | CAP-041 (WP-24) |
| Reconciliation gate, including the state table | BW-REQ-2023 to BW-REQ-2033 | CAP-041 (WP-24) |
| Revocation lifecycle reuse | BW-REQ-2034 to BW-REQ-2037 | CAP-041 (WP-24) |
| Voice Evidence after a restore | BW-REQ-2038 to BW-REQ-2042 | CAP-031 (WP-22, #163) |

**Implementation obligations.** Each is subject to verification and Owner acceptance. G-1 and G-2 were
built on 2026-12-29 (section 19); G-3 is open.

| ID | Obligation | Requirements | Work package and issue |
|---|---|---|---|
| G-1 | Run restore reconciliation before capability storage branches are provisioned again, and never re-provision a branch whose later disable is known | BW-REQ-2023, BW-REQ-2034 | **Built 2026-12-29** by WP-24, #251 and #226 |
| G-2 | Implement the canonical consent record (DL-56), including renewed, Person-bound authorization confirmation before a new Voiceprint is created | BW-REQ-2040, BW-REQ-2041 | **Built 2026-12-29** by WP-21 and WP-24, #225 and #251 |
| G-3 | Check both conditions per Voice Evidence use: a valid, reconciled authorization and a Contract A `current` Voiceprint, with unknown treated as not eligible | BW-REQ-2038, BW-REQ-2039, BW-REQ-2042 | WP-22, #163 |

The rest of the contract (BW-REQ-2005 to BW-REQ-2037) belongs to WP-24; what is built is in section 19.

## 19. Implementation (2026-12-29, WP-24, #251)

Automated tests only. None of the section 13 scenarios has run on HA-DEV, and nothing is Owner accepted.

| Part | Where |
|---|---|
| Restore marker, written and cleared by Home Assistant's backup hooks, which never fail a backup | `backup.py` |
| Rules: the reference's chain, what each change records, comparison and review | `restore_integrity.py`, `restore_state.py` |
| Gate, re-applied revocations, reference file, Repairs and diagnostics | `restore_check.py`, `repairs.py` |
| What changed, in the household's words, and one choice for each paused permission (DL-254) | `restore_report.py` |
| G-1: the check runs before any storage branch is provisioned | `__init__.py`, `external_storage.py` |
| G-2: consent is confirmed anew before a new Voiceprint | `consent.py`, `person_lifecycle.py`, `voice_enrollment.py`, `people.py` |
| RM-9: the reference is removed with the Integration, or after confirmation when its location is left | `config_flow.py`, `__init__.py` |

Automated scenarios: 1, 2, 5, 6, 9, 14, 15 and 19. Scenarios 10 to 13 and 16 to 18 need the Apps on
HA-DEV. Tests: `test_restore_integrity.py` and `test_restore_check.py`.

**How the contract's open points were built.**
- The reference is `HTBW/revocation_reference/revocations.jsonl` on Connected Storage. Its key is kept in
  the household config entry, which Home Assistant's backup restores with the records.
- A restored record is placed by the last entry both sides know. If it cannot be placed, the permissions
  the reference names are paused, not revoked.
- A withdrawal is accepted while the check waits for Connected Storage; every other decision waits.
- An administrator decides each paused household permission on its own (DL-254). A Person's consent is decided only
  by that Person or their caretaker (DL-245).
- A reference that fails its check is kept beside the new one as `revocations.unverified.jsonl`.

**Limits.**
- A permission removed after the backup and given again before the restore is paused until it is confirmed,
  and a Voiceprint is kept (DL-254). The reference notes only that the removal was reversed, so what was
  given for the first time after the backup is lost with the restore and is not listed.
- Roles, Minor and other household configuration return to the backup's state. A changed Role or Minor is
  listed (DL-254); other household configuration, such as names and vocabulary, is not.
- A backup made before this was built carries no marker. It is recognized only where a reference exists;
  the permissions that reference names as removed are then paused for review.
- The notice is in Repairs only; spoken and other communication (DL-142) is not built.
- Erasure entries (DL-136) are not written because erasure is not built, and the log is not compacted.
