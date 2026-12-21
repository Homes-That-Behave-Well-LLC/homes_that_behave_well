# HA-DEV Clean Baseline Plan (Deliverable 12)

> **Document status: Operational — DEC-16 decided (DL-201, 2026-12-20); the reset in the steps below
> is not performed.**
> Owner direction (directive of 2026-12-15, §29): *"The current experimental HA-DEV Room commissioning
> configuration does not require a complex legacy data migration. The Owner can recommission the
> current test configuration quickly."* This plan prepares that clean baseline for the recommended
> Foundation ([foundation-architecture.md](foundation-architecture.md) section 4). **It is not executed;
> HA-DEV is not reset; Production is not touched; Asset Intelligence records are out of scope.**
> Index: [README.md](README.md). Revised 2026-12-21 (DL-205): the DEC-24 precondition is annotated; DEC-24 was approved
> on 2026-12-20 (DL-198). Nothing else changes. Version 0.5.0, 2026-12-20: DEC-16 decided (DL-201) and the Owner's
> clean-baseline update; see the next section. Version 0.4.0-proposed, 2026-12-19: the Owner's greenfield development
> direction (DL-197) and the approvals of DEC-03, DEC-04, DEC-05 and DEC-08 (DL-190 to DL-193); DEC-24 is
> not approved. Version 0.3.0-proposed, 2026-12-16 (revised for the two-Store layout
> of [foundation-decision-package.md](foundation-decision-package.md) on `5f2a03e`; 0.2.0 on `2bbf82c`;
> first version 2026-12-15).

## DEC-16 decided (DL-201, 2026-12-20; Issue #232)

The Owner decided that the existing experimental HA-DEV Room configuration is disposable and is not
migrated; unrelated Home Assistant configuration and integrations, Voice Evidence enrollment data and
Voiceprints, connected-storage contents and Production are preserved, and new configuration is
commissioned under the Foundation architecture. The same day the Owner reported having already deleted
the experimental BehavesWell Core configuration, including its integration entry, and directed that the
controlled reset is no longer required and must not be performed. The steps below are therefore
overtaken: steps 1 to 5 were done by the Owner or are not needed, and no agent deletes anything.

- **Before deployment** an agent inspected HA-DEV read-only: no BehavesWell Core config entry (counted,
  never dumped) and no `htbw.*` Store file. Residual files are never deleted automatically.
- **Step 6 applies as written** once the WP-13 build is deployed: a new entry (version 3, no
  subentries) creates `htbw.household` and `htbw.trust` empty, each with its marker (C1). A Store left
  with content by an earlier installation is never adopted; Repairs asks the household to start it
  afresh (residual condition).
- **An entry of version 1 or 2 is refused** ("failed to migrate"); nothing in it is read, copied or
  deleted. The household deletes it and adds BehavesWell Core again.
- **Steps 7 and 8** are the Owner's recommissioning and WP-13 runtime acceptance (Issue #232).

## Greenfield development baseline (Owner direction DL-197)

The Owner directed on 2026-12-19:

- All experimental configuration and test setup created under the earlier development architecture may
  be abandoned, and HA-DEV will be reconfigured using the approved Foundation architecture.
- There is no requirement to migrate experimental development configuration. This covers disposable
  test People, test Rooms, test associations, experimental authorization records, test device
  relationships, experimental configuration entries, test enrollment state and other development-only
  setup data.
- No migration tooling is designed for disposable HA-DEV data, and obsolete configuration is not kept
  merely because it exists.
- The Foundation architecture is the authoritative configuration baseline for future development and
  testing.

**Preserved:** validated behavioural findings, test results and evidence, accepted requirements,
architectural decisions, defect findings, lessons learned, reusable implementation patterns and relevant
acceptance scenarios. These live in the repository (ledger, contracts, registers, reviews and tests),
not in HA-DEV's configuration.

**Production boundary:** the direction applies to experimental and development data only. It does not
authorize deleting, abandoning or migrating Production household data, and the Asset Intelligence
production-data migration ([asset-intelligence-migration.md](asset-intelligence-migration.md), #222)
stays separately governed.

**Not authorized by the direction:** an HA-DEV reset, or the deletion of any data. The steps below
still run only under their own explicit authorization.

The discard scope in step 4 widens accordingly. It covers every experimental BehavesWell record on
HA-DEV that the steps remove: Room and Merged Room configuration, P-09 recovery records, test People
setup, associations, authorization records, device relationships and enrollment state. Native objects
and separately owned data stay out of it.

## Clean-baseline steps

**Preconditions:**
- DEC-03 option D2 approved (the household config entry plus `htbw.household`, with its Person
  partition, and `htbw.trust`; the recovery Store keeps its key), with DEC-04, DEC-05, DEC-08 and DEC-24.
  DEC-03, DEC-04, DEC-05 and DEC-08 are approved (DL-190 to DL-193); DEC-24 is not.
  *Annotation 2026-12-21 (DL-205): DEC-24 was approved on 2026-12-20 (DL-198), so every decision in
  this precondition is now approved.*
- WP-13A (Store persistence layer) accepted by the Owner as a no-change check on HA-DEV.
- DEC-16 confirmed: HA-DEV is the only installation holding Room configuration.
- An implemented, gate-verified Store-based build, deployed to HA-DEV by `scripts/deploy-to-ha.ps1` (dry
  run first; H: verified as HA-DEV).

Without DEC-16, the lossless migration in review §177 remains required (GAP-15). For HA-DEV, the
greenfield direction (DL-197) removes that requirement: experimental HA-DEV data is never migrated. Any
other installation holding BehavesWell configuration is outside that direction and is not decided here.

| Step | Action | Who | Evidence |
|---|---|---|---|
| 1 Inventory | List from Places and a diagnostics download, never by dumping `.storage/core.config_entries`: Places with Room configuration, Merged Places, vocabulary groups, commissioned devices, Room Interaction functions, environmental sources, P-09 recovery records, Repairs issues | Owner, with an agent-prepared checklist | Diagnostics file and screenshots |
| 2 Backup | Full HA-DEV backup through Settings → System → Backups | Owner | Backup name and time |
| 3 Dependency review | Automations, scripts and dashboards referencing BehavesWell. Core exposes no entities today, so none are expected; any found are recorded before cleanup | Owner | Search results |
| 4 Discard scope | Exactly: BehavesWell Room and Merged Room configuration and P-09 recovery records on HA-DEV. **Not:** native Areas, Floors, Labels, People, Users, devices or entities; External Storage contents; Voice Evidence App data; Asset Intelligence data | Owner confirms in writing | Recorded Owner statement |
| 5 Controlled cleanup | Remove the BehavesWell Integration entry through the native UI. Its subentries and recovery records go with it (M-6 Option A). Confirm native Areas remain. Agents never delete or edit `.storage` files | Owner | Before and after Areas list |
| 6 New storage initialization | Deploy the approved build; add the Integration. The config entry is created; `htbw.household` and `htbw.trust` are created empty at schema version 1, each with an initialization marker in the entry (corruption cases C1 to C10 apply from this point) | Owner after agent deploy | Diagnostics shows Store versions and markers |
| 7 Recommissioning | Recreate the Places configuration in Places | Owner | Places screenshots |
| 8 Verification | One household gear; no Room or Merged Room rows; no Add Room; Places shows every Area; configuration survives a restart (Owner restarts); Repairs clean; diagnostics redact Person data | Owner | Review §181 acceptance tests and the DEC-03 verification list |
| 9 Rollback | If verification fails, restore the step 2 backup, which restores the previous build's configuration and recovery records together | Owner | Restore record |

The integrity protocol is verified by automated tests before deployment, never by corrupting files on
HA-DEV: an initialized Store that loads empty fails closed, and a downgrade fails closed.

Agents do not restart Home Assistant, do not manipulate `.storage` files, and do not read Production
secrets at any step.
