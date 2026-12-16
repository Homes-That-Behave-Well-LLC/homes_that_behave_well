# HA-DEV Clean Baseline Plan (Deliverable 12)

> **Document status: Operational — PROPOSED plan, not authorized for execution.**
> Owner direction (directive of 2026-12-15, §29): *"The current experimental HA-DEV Room commissioning
> configuration does not require a complex legacy data migration. The Owner can recommission the
> current test configuration quickly."* This plan prepares that clean baseline for the recommended
> Foundation ([foundation-architecture.md](foundation-architecture.md) section 4). **It is not executed;
> HA-DEV is not reset; Production is not touched; Asset Intelligence records are out of scope.**
> Index: [README.md](README.md). Version 0.3.0-proposed, 2026-12-16 (revised for the two-Store layout
> of [foundation-decision-package.md](foundation-decision-package.md) on `5f2a03e`; 0.2.0 on `2bbf82c`;
> first version 2026-12-15).

**Preconditions:**
- DEC-03 option D2 approved (the household config entry plus `htbw.household`, with its Person
  partition, and `htbw.trust`; the recovery Store keeps its key), with DEC-04, DEC-05, DEC-08 and DEC-24.
- WP-13A (Store persistence layer) accepted by the Owner as a no-change check on HA-DEV.
- DEC-16 confirmed: HA-DEV is the only installation holding Room configuration.
- An implemented, gate-verified Store-based build, deployed to HA-DEV by `scripts/deploy-to-ha.ps1` (dry
  run first; H: verified as HA-DEV).

Without DEC-16, the lossless migration in review §177 remains required (GAP-15).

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
