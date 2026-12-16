# HA-DEV Clean Baseline Plan (Deliverable 12)

> **Document status: Operational — PROPOSED plan, not authorized for execution.**
> Owner direction (directive of 2026-12-15, §29): *"The current experimental HA-DEV Room commissioning
> configuration does not require a complex legacy data migration. The Owner can recommission the
> current test configuration quickly."* This plan prepares that clean baseline. **It is not executed;
> HA-DEV is not reset; Production is not touched; Asset Intelligence records are out of scope.**
> Index: [README.md](README.md). Version 0.1.0-proposed, 2026-12-15.

**Preconditions:** DEC-03 (persistence Option B approved), DEC-16 (scope confirmed: HA-DEV is the only
installation holding Room configuration), and an implemented, Owner-accepted Store-based Places build
deployed to HA-DEV. Without DEC-16, the lossless migration in review §177 remains required (GAP-15).

| Step | Action | Who | Evidence |
|---|---|---|---|
| 1 Inventory | List Room and Merged Room subentries, recovery records, Repairs issues, Areas used, vocabulary groups (from Places and diagnostics; never by dumping `.storage/core.config_entries`) | Owner with agent-prepared checklist | Screenshot or diagnostics download |
| 2 Backup | Full HA-DEV backup through Settings → System → Backups | Owner | Backup name and time |
| 3 Dependency inspection | Automations, scripts, dashboards referencing BehavesWell (today Core exposes no entities, so dependencies are expected to be none) | Owner | Search results |
| 4 Discard scope | Exactly: BehavesWell Room and Merged Room configuration and P-09 recovery records on HA-DEV. **Not:** native Areas, Floors, Labels, People, devices, entities, External Storage contents, Voice Evidence App data, Asset Intelligence data | Owner confirms in writing | Recorded Owner statement |
| 5 Cleanup sequence | Remove the BehavesWell Integration entry through the native UI (M-6 Option A removes recovery records); confirm native Areas remain | Owner | Before/after Areas list |
| 6 New storage initialization | Install the approved build; add the Integration; the new Store initializes empty at the approved version | Owner after agent deploy (`deploy-to-ha.ps1`, dry run first, H: verified as HA-DEV) | Diagnostics shows store version |
| 7 Recommissioning | Recreate Places configuration in Places (Den, Bathrooms, etc.) | Owner | Places screenshots |
| 8 Verification | One household gear, no Room rows, no Add Room; Places shows every Area; restart persistence; Repairs clean | Owner | Review §181 acceptance tests |
| 9 Rollback checkpoint | If verification fails, restore the step 2 backup | Owner | Restore record |

Agents do not restart Home Assistant, do not manipulate `.storage` files, and do not read Production
secrets at any step.
