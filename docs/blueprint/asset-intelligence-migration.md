# Asset Intelligence Absorption and Migration Plan (Deliverable 11)

> **Document status: Operational — PROPOSED plan, not Owner-approved. Nothing is migrated.**
> Governing decisions: DL-51, DL-52, DL-110, DL-121 (adoption), DL-150, DL-158 (Model B), DL-61, DL-75;
> execution issue #222 (with its #155 parity rule and row numbering). This plan adds the migration
> mechanics that #222 item 16 cites as "the #155 §10 Asset-by-Asset migration", and it does not
> restate #222's implementation list. Index: [README.md](README.md). Version 0.2.1-proposed, 2026-12-19
> (production boundary of the Owner's greenfield direction, DL-197); 0.2.0-proposed, 2026-12-15
> (source findings re-verified on 2026-12-15).

**The experimental HA-DEV Room reset authorization (directive §29) does not apply to Asset Intelligence
records.** Established Asset data is preserved, and the predecessor is never modified or removed by
Core.

**Neither does the Owner's greenfield development direction (DL-197, 2026-12-19).** That direction lets
experimental HA-DEV configuration be abandoned without migration. It "does not authorize deletion,
abandonment or migration of Production household data", and the Owner directed that this separate,
governed Asset Intelligence production-data migration be preserved. This plan therefore stays the only
route for established Asset data, under its own verification, rollback and retirement criteria.

---

## 1. Source inventory (asset_intelligence `9309771`, v1.0.13)

| Source | Location | Content |
|---|---|---|
| Store | `.storage/asset_intelligence.storage`, version 1, no migrate func | `assets`, `rooms`, `document_storage`, `label_profiles`, `system_defaults` |
| Asset record | `assets[asset_id]` | `asset_id`, `name`, `asset_type`, `area_id`, `labels`, `links` (`device_id`, `entity_ids`), `placement`, `documents`, `physical_documents`, `trackers`, `loans`, `audit_log`, environment requirements (`temperature`, `humidity`, `light`, `debounce`, `hysteresis`), custody |
| Room record | `rooms[area_id]` | `environment_config`, `windows`, `room_events`, `human_health`, `human_health_profile` |
| Defaults | `system_defaults`, `label_profiles` | debounce defaults; `human_health_profile` (temperature, humidity, CO2, PM2.5, VOC thresholds) |
| Devices | One integration-owned Device per Asset, identifiers `(asset_intelligence, asset_id)`, `asset` label | — |
| Entities | `sensor.*` `unique_id asset_intelligence_<asset_id>` (icon `mdi:archive`); `binary_sensor` `asset_intelligence_<asset_id>_at_risk` (`mdi:shield-alert-outline`); room environment sensors `asset_intelligence_room_environment_<area_id>`; count and list sensors; document-storage availability | — |
| Services | 26 services (`add_asset` … `get_document_by_id`) | Household automations may call them |
| Documents | `document_storage.root_path` on the filesystem | Digital files |
| Frontend | Panel (`panel.js`, `panel_v5.js`) | — |

### 1.1 Source findings, re-verified 2026-12-15 (GAP-11, GAP-19)

**Authoritative source.**
- `C:\HomesPlatformRepos\asset_intelligence` at `9309771` equals origin/main and the remote
  `refs/heads/main` (v1.0.13, 2026-12-06). Two uncommitted deploy-script changes were not touched.
- The `r:` copy at `07ddb86` (2026-11-08) is stale and is not used as evidence.

**What the source code does:**

| Finding | Location | Consequence for adoption |
|---|---|---|
| A stored payload that is not a dict loads as an empty inventory and is not saved immediately | `storage.py` `async_load` | The next save persists the empty state |
| A non-dict asset or room record is replaced with `{}`, and the normalized store is saved during load (forward-only normalization) | `storage.py` `async_load` | A malformed record is silently lost on the next start |
| Store version 1 with no migrate function | `storage.py` (`STORAGE_VERSION = 1`) | No schema history to rely on |
| Home Assistant 2026.11 Store renames a JSON-corrupt file to `<key>.corrupt.<UTC time>` and raises a `storage_corruption` Repair, then returns no data | Home Assistant `helpers/storage.py` (installed 2026.11.0) | After corruption, the original survives on disk, but Asset Intelligence runs on an empty inventory |
| Rooms carry a `human_health` evaluation with built-in MVP thresholds (`DEFAULT_HUMAN_HEALTH_PROFILE`: temperature, humidity, CO2, PM2.5, VOC) | `evaluation.py`, `sensor.py` | Conflicts with DL-61 ("HTBW invents and validates no clinical or medical threshold"); not adopted |
| No "Asset Health" construct exists. Asset condition is the At Risk evaluation (`binary_sensor` `…_at_risk`) | `binary_sensor.py`, `evaluation.py` | The directive's "Asset Health" maps to CAP-061 (At Risk, OD-98) |

**Adoption guard (adds to section 5).** Adoption aborts before any write when the source inventory is
empty while either of the following exists:
- a `asset_intelligence.storage.corrupt.*` sibling file;
- an open `storage_corruption` Repair for that key.

Adoption also reconciles counts (Assets, documents, devices) before and after each run.

**What adoption retains, as the directive requires (§16):**
- stable Asset identity (`asset_id` preserved);
- existing Asset records (read-only source; the predecessor is never modified);
- native Home Assistant relationships (Area, Device, Tracker references re-resolved);
- environmental relationships (Asset environmental limits; Room Environment Facts from Truth);
- the condition evaluation the directive calls "Asset Health" (the At Risk evaluation);
- Explainability (an adoption Decision Trace, once WP-31 exists);
- automation dependencies (dependency inventory and impact report);
- coexistence, rollback and retirement criteria (sections 3, 5 and 6).

Nothing is migrated and standalone Asset Intelligence is not removed.

**Dependency inventory (to be produced per household before adoption):** automations, scripts, scenes,
dashboards and templates that reference the entities or services above. Production data is read-only
(#224); the inventory method is read-only observation.

## 2. Target (Core) schema and mapping

Target is #222's Model B: Asset Record (Foundation `asset.md`) → HTBW-owned Asset Device with managed
Asset label (DL-150) → Asset-derived Entities; Attached Device and Attached Tracker by reference.

| Source field | Target | Rule |
|---|---|---|
| `asset_id` | Asset Record stable ID | **Preserved unchanged** (identity mapping 1:1) |
| `name`, `asset_type` | Asset Record | Copied |
| `area_id` | Room relationship through the native Area | Copied if the Area exists; otherwise flagged, never invented |
| `labels` | Resident labels referenced; managed Asset label created | Predecessor `asset` label never adopted by name (#222 item 3) |
| `links.device_id`, `links.entity_ids` | Attached Device by reference | Resolve by `device_id`, not identifier tuple (defect D2) |
| `trackers` | Attached Tracker (Truth location source) | No cached state (DL-46) |
| Environment requirements | Per-Asset limit declarations | Vendor defaults become **proposals until accepted** (DL-75); silent defaults retired |
| `debounce`, `hysteresis` | Input to OD-98 semantics | Not taken over as they are: DL-331 uses the home's settling and clearing times, which a household may change for each asset |
| `documents` | Digital documents under the Connected Storage root (DL-151) | Copy, then verify checksum |
| `physical_documents` | Blocked on OD-99 | Not adopted until decided |
| `loans`, custody | DL-49 Custody Periods with DL-48 Care Evidence | Mapped |
| `audit_log` | Not adopted as history; summarized in the adoption Decision Trace | DL-52 terminating adoption |
| `rooms[].environment_config`, `windows` | Room Configuration environmental commissioning (DL-62, DL-157) | Proposed to the administrator; never overrides Core's Primary Authority |
| `rooms[].human_health_profile`, `human_health` | **Not adopted as authority** | Conflicts with DL-61 (no clinical thresholds); may seed Person Environmental Requirement proposals only with explicit acceptance (GAP-11) |
| `system_defaults`, `label_profiles` | Proposals | Never silent |

**Research after adoption (DL-342):** an adopted Asset is a normal Asset Record, so **Research this** and
**Suggest a care profile** work on it at once. They start from the details that were taken over and add to
them: nothing taken over is replaced unless a person chooses it. An Asset without a maker, model or
materials needs a photo or something typed about it first. Limits taken over for something its place
doesn't measure are proposed as advice, not as limits.

**Native entity and device mapping:** new Core Device per Asset with identifiers `(htbw, asset_id)`;
new entity `unique_id`s under the `htbw` domain. **Entity IDs change** (#222 item 2); the adoption
report lists every old → new entity ID so the household can update automations (DL-52). **Icon
fidelity:** Asset icons follow DL-178's approved use case and the native icon pipeline (DL-176,
DL-177); the predecessor's `mdi:archive` and `mdi:shield-alert-outline` choices are recorded in the
report, not hard-coded.

## 3. Coexistence and write-authority transition

| Stage | Predecessor | Core | Write authority |
|---|---|---|---|
| Before adoption | Running | No Asset data | Predecessor |
| During adoption of Asset N | Running, unmodified | Read-only load; writes Asset N | Predecessor for all other Assets |
| After Asset N verified | Running | Asset N live | **Core for Asset N** (DL-52 terminating); household told not to edit Asset N in the predecessor |
| All Assets adopted | Running until household removes it | Authoritative | Core |

**Duplicate prevention:** Core refuses to adopt an `asset_id` it already holds; a second run reports
adopted Assets and skips them. Core never creates a Device with the predecessor's identifiers.

## 4. Verification (per Asset)

1. Field-by-field comparison of source and target per section 2.
2. Area, Attached Device and Tracker references resolve.
3. Documents copied with matching checksums.
4. New Device and entities exist with expected `unique_id`s; At Risk is `unknown` until evaluated, not
   copied.
5. Adoption Decision Trace written (when WP-31 exists; until then the adoption report is the record).

## 5. Rollback

Per Asset: delete the new Core Asset Record, Device and entities, and the copied documents; the
predecessor is untouched, so the household's previous state remains. Whole-run rollback repeats this
for every adopted Asset. An unreadable source store **aborts before any write** (the predecessor's own
loader treats an unreadable store as empty; Core must not).

## 6. Predecessor retirement criteria (proposal for DEC-18)

All Assets adopted and verified; no automation references predecessor entities or services (dependency
inventory empty); documents verified; the Owner confirms parity under #155's parity rule. Retirement
(removing the predecessor Integration) is the household's action; Core never removes it.
