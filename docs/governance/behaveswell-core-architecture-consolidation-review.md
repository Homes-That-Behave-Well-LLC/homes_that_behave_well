# BehavesWell Core Architecture Consolidation and Security Governance Review

> **Document status: Operational.**
> Governance review record for Issue #226, compiled 2026-12-09. **Creates no architecture authority.**
> [authority-order.md](authority-order.md) governs. Where this record and
> [decision-ledger.md](decision-ledger.md) differ, the ledger prevails. The Owner clarifications this
> review identified are recorded in the ledger as **DL-166**. Everything else here marked *Proposed*,
> *Unresolved*, *Conflict*, or *Future* is **not accepted architecture**, and nothing here is
> implemented by this record. Terminology: [../models/glossary.md](../models/glossary.md).

---

## 1. Purpose and boundaries

The Owner and Microsoft Copilot discussed BehavesWell Core commissioning, Room Interaction, capability
discovery, Labels, Room Environment, Asset Intelligence parity, windows and solar exposure, calibration,
Stewardship, People and Users, security roles, Guest participation, and operation-level authorization.
The Owner directed (2026-12-09, Issue #226, *Architecture Consolidation and Security Governance*) that
these requirements be reconciled with governed architecture before further implementation.

This record:

- classifies every requirement as **A** existing governed requirement, **B** Owner-approved
  clarification, **C** proposed architecture, **D** unresolved Owner decision, **E** conflict with
  existing governance, or **F** future implementation requirement (§3);
- states each area's specification at the level governance supports (§4–§17);
- audits existing authorization (§18), proposes a security tagging standard (§19), and traces each
  requirement (§20);
- reviews GitHub issue impact (§21) and prepares Owner decision packages (§22).

**It changes no application code, persistence, authorization behaviour, or Home Assistant instance.**
No deployment was made. Production was read for evidence only (Issue #224), and `secrets.yaml` and
`.storage/core.config_entries` were not read. Slice 2 remains **REMEDIATION REQUIRED / OWNER
ACCEPTANCE PENDING**. Issue #226 stays open.

---

## 2. Grounding performed

| Source | What was read |
|---|---|
| Governance | `AGENTS.md`, [authority-order.md](authority-order.md), [document-lifecycle.md](document-lifecycle.md), [decision-ledger.md](decision-ledger.md) (DL-33, DL-37, DL-40, DL-57, DL-60, DL-62, DL-71, DL-76, DL-88, DL-90, DL-93, DL-97, DL-109, DL-125, DL-149, DL-151, DL-153, DL-157 – DL-165; OD-97 – OD-100; the #155 harvest and #226 Notes), [open-decision-issue-index.md](open-decision-issue-index.md), [document-register.md](document-register.md) |
| Architecture | [../architecture/foundation-room-interaction-roles-specification.md](../architecture/foundation-room-interaction-roles-specification.md), [../architecture/htbw-framework-aligned-ux-and-information-architecture.md](../architecture/htbw-framework-aligned-ux-and-information-architecture.md) (Canonical UX/IA, §18, §20), [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md), [../architecture/adr-htbw-persistence-placement-and-external-storage-lifecycle.md](../architecture/adr-htbw-persistence-placement-and-external-storage-lifecycle.md) |
| Models and patterns | [../models/room-configuration.md](../models/room-configuration.md), [../models/operational-trust.md](../models/operational-trust.md), [../models/person-and-identity.md](../models/person-and-identity.md), [../models/glossary.md](../models/glossary.md), [../models/asset.md](../models/asset.md), [../models/stewardship.md](../models/stewardship.md), [../patterns/ui-patterns.md](../patterns/ui-patterns.md); Historical evidence `environment-model.md`, `room-model.md`, `exposure-model.md` |
| Implementation | `custom_components/htbw/` (`websocket.py`, `authorization.py`, `panel.py`, `config_flow.py`, `room_config.py`, `models.py`, `vocabulary.py`, `subjects.py`, the panel frontend) and its tests |
| Predecessor | `asset_intelligence` v1.0.12 (`const.py`, `environment.py`, `evaluation.py`, `services.yaml`, `__init__.py`), read only |
| Home Assistant Core 2026.11.0 | `components/config/config_entries.py`, `config_entries.py`, `components/config/core.py`, `core_config.py`, `helpers/selector.py`, `components/sun/`, sensor and binary-sensor device classes |
| Reference Home (Production, read only) | `.storage/core.entity_registry` and `.storage/input_number`; YAML outside `secrets.yaml` |
| Issues | #226 (body and recent checkpoints), #155 harvest matrix, #222, #223, #225, #220, #221, #158, #202, and an issue search for existing Steward, security role, Guest, window, and solar work (none found) |

**Not available.** The Reference Home's six sun-position helpers are UI template helpers whose
definitions live in `.storage/core.config_entries`, which is not read. Their thresholds are
**UNKNOWN** (§11). HA-DEV Room subentry contents were not re-read; the Den regression bindings are
taken from the Owner's report and the Slice 2 checkpoints and are **UNVERIFIED** against storage here.

---

## 3. Consolidation summary and requirement classification

The governing principles map onto the accepted stack without change: Home Assistant (Layer 0) knows
what exists; Foundation and Room Configuration establish relationships; Truth evaluates evidence;
Identity resolves who is engaging; Operational Trust governs authority; Stewardship determines what
matters; Continuity preserves context; Concierge orchestrates responses (**DL-153**).

**Most of the commissioning direction is already governed** (DL-162 – DL-165). The genuinely new areas
are four: how Room Interaction defaults derive from Devices & Capabilities; a BehavesWell security role
model; the window and solar-exposure model; and calibration and window Stewardship. **Two conflicts**
need an Owner decision before implementation: the Steward role against **DL-109**, and Steward-initiated
native operations against Home Assistant's admin-only commands (§15).

| ID | Requirement (brief §) | Class | Governing source / note |
|---|---|---|---|
| R-01 | One commissioning experience; Devices & Capabilities is the household-facing assignment interface (§4) | **B** | DL-166 §1; builds on DL-163, DL-164 |
| R-02 | Sequence Capability → What do you call this? → Filter by Labels → assign → Add another → Show All → Save Vocabulary (§4) | **A** | DL-163, DL-164 (order and steps); wording **B**, DL-166 §2 |
| R-03 | Home Assistant authoritative for devices, entities, Areas, integrations; no competing registries (§4) | **A** | DL-16, DL-30, DL-31, DL-153 |
| R-04 | Commission once; reuse the relationship across consumers (§4) | **B** principle; **D** per consumer | DL-166 §1; P-01, P-02 |
| R-05 | Four Room Interaction functions stay visible at the top of Place Foundation (§5) | **A** | DL-88, DL-90, DL-163; DL-166 §3 |
| R-06 | Role candidates derived from Devices & Capabilities, not a separate assignment interface (§5) | **D** | P-01; no capability family yet represents Voice Input, Interface, or Physical Remote |
| R-07 | Zero candidates → *Not configured*; several → selector (§5) | **A** | Roles spec §5 *All-absent is valid*; DL-163 |
| R-08 | One candidate → shown as the default (§5) | **E** unless confirmed explicitly | Roles spec §5 *No silent assignment*; P-01 recommends proposal plus explicit save |
| R-09 | Adding a resource never silently changes a confirmed default; unavailable default preserved and marked; removal requires a governed replacement (§5) | **B** | DL-166 §3; consistent with DL-163, DL-165 |
| R-10 | Den regression bindings preserved without recreation (§5) | **B** | DL-166 §3; §6 below |
| R-11 | Unified presentation without migration (§5) | **A** for 0–1 records per function; **D** for several | §6 |
| R-12 | Dynamic, entity-first, device-, integration-, operation-, Area-aware inventory (§6) | **A** | DL-164, DL-165 |
| R-13 | Group needs name, capability, and at least one valid resource; never save empty groups (§6) | **A** | DL-163 |
| R-14 | Capability family ≠ supported operations ≠ household vocabulary; no inference from names (§6) | **A** | DL-164, DL-165 |
| R-15 | Labels: native registry, OR semantics, discovery only, never capability evidence (§7) | **A** | DL-164, DL-165 |
| R-16 | Lighting classification (primary lights; *Show as: Light*; config/diagnostic excluded) (§7) | **A** | DL-165 (not reopened) |
| R-17 | Searchable selectors consistent with Home Assistant for devices, entities, Labels (§7) | **D** approach; **F** build | P-10; §7 below |
| R-18 | Wording *Capability*, *Filter by Labels*; ~2 px theme-compatible card border (§7) | **B**, then **F** | DL-166 §2 |
| R-19 | Mixed-domain Lighting mapping; no LLM improvisation; no generalization; Operational Trust mandatory (§8) | **A** | DL-164 |
| R-20 | Environmental Purpose set, household vocabulary, one commissioned relationship for every consumer (§9) | **A** | DL-60, DL-62 (*one configuration serves every consumer*) |
| R-21 | Native Area temperature and humidity authoritative where configured (§9) | **A** | DL-157 |
| R-22 | Reconcile the Asset Intelligence source-selection model; no arbitrary primary sensors (§9) | **A**; **E** with the predecessor mechanism | DL-62 rejects averaging; the predecessor uses `aggregation: mean` (§9) |
| R-23 | Environmental vocabulary group and Primary Authority as one relationship (§9) | **D** | DL-163 says a group *is not* a Primary Authority designation; P-02 |
| R-24 | Full functional parity with Asset Intelligence; mechanisms need not match (§10) | **A** | Owner Acceptance on #155 (2026-12-02); #222 |
| R-25 | Windows are physical Place features; windows without covers supported (§11) | **B** | DL-166 §6; DL-60 names window/orientation/exposure characteristics |
| R-26 | Window record fields, phone-compass commissioning, home location reuse (§11) | **C** | P-05 |
| R-27 | Core eventually owns solar-exposure calculation; helpers are reference only (§12, §15) | **B** direction | DL-166 §6, subject to Home Assistant First (DL-30, DL-155); #222 dependency |
| R-28 | Orientation, calculated position, predicted, observed, and validated exposure kept distinct (§12) | **B** | DL-166 §6 |
| R-29 | Exposure-group count follows commissioned geometry, never hard-coded; household confirms grouping (§13) | **B** | DL-166 §6 |
| R-30 | Visual calibration UI; eight thresholds (§14) | **C**; meaning **UNKNOWN** | P-06 |
| R-31 | Native exposure entities (§15) | **C** | P-06 |
| R-32 | Environmental lighting baseline conditions (§16) | **C** | P-07 |
| R-33 | Observe / Recommend / Authorized Automation; Observe default (§17) | **C**, mapped onto **A** | Operational Trust autonomy model (Explicit / Assisted / Autonomous); P-08 |
| R-34 | Commissioning never silently enables automatic cover movement (§17) | **A** | P26, DL-109 (*technical setup is not household acceptance*); DL-166 §7 |
| R-35 | Assets in this Place through the existing Asset model; no device Area changes (§18) | **A** | DL-158, UX/IA §20 (Home Place vs Truth location); #222 |
| R-36 | Merged Place safety rules (§19) | **A** | DL-162, DL-159, DL-67 |
| R-37 | Integration-page Merged Place deletion bypasses Unmerge (§19) | **A** defect (DL-162 residual) → **F** fix; approach **D** | DL-166 §4; P-09; §16 |
| R-38 | Home Assistant authoritative for People, Users, links, and admin status; Core adopts both (§20) | **B** | DL-166 §5; DL-31, DL-149 |
| R-39 | Administrator / Steward / Household Member / Guest classifications (§21) | **E** with DL-109 as an independent tier; **D** as a DL-71 Role | P-03 |
| R-40 | Role resolution order; system and unauthenticated excluded (§22) | **D** | P-03; current code already excludes system and inactive users |
| R-41 | Steward grants tied to stable User IDs; no transfer on relink (§22) | **D** | P-03; DL-71 Roles are Person-scoped today |
| R-42 | People > Person > Security administration and audit (§23) | **D** | P-03; placement within Operational Trust per UX/IA §18 |
| R-43 | Operation-level authorization matrix (§24) | **D** | P-04; §15 |
| R-44 | Steward never a privileged proxy; no elevated-identity bypass; backend enforcement (§25) | **B** | DL-166 §5; DL-149; #226 Notes item 4 |
| R-45 | Mandatory security declaration for every operation (§26) | **B** | DL-166 §5; standard in §19 |
| R-46 | Audit of existing functionality; keep admin-only mutation until accepted (§27) | **B** | DL-166 §5; §18 |
| R-47 | Reasoning: reconcile DL-93 (§28) | **A** (already routed) | OD-100 (#223); §17 |

---

## 4. Foundation commissioning and unified Devices & Capabilities (A, B)

**Accepted today.** A Place's Foundation layer presents the four Room Interaction functions at the top
(DL-88, DL-163), then vocabulary groups. Each group is built in this order: capability → *What do you
call this?* → optional Label filter → assigned resources → *Add another* with its own Show All →
*Save Vocabulary* (DL-163, DL-164). Discovery is Area-first; Show All widens to every Area and to
resources with no Area, without removing compatibility checks. Assignments are explicit native
identifiers in the Room (or Merged Place) config subentry and survive filter changes (DL-163, DL-164).
One eligibility rule serves the capability list, the selectors, and save validation (DL-165).

**Owner clarification (DL-166).** Devices & Capabilities is the authoritative household-facing
assignment interface, and the household commissions a resource once. The wording is *Capability* and
*Filter by Labels*. Vocabulary cards carry a solid, approximately 2 px, theme-compatible border within
the existing card hierarchy. These are future implementation items (**F**); nothing was implemented by
this review.

**Reuse of the commissioned relationship.** One commissioned relationship should serve every consumer.
Reuse is already governed for some consumers and needs a decision for others:

| Consumer | Reuse today | Status |
|---|---|---|
| Household vocabulary | The vocabulary group itself | **A** (DL-163) |
| Concierge execution | Room Capability Model projection over Room Configuration | **A** (DL-161); runtime not implemented |
| Merged Places | Member-Room commissioned capabilities inherited by the overlay | **A** (DL-159) |
| Room Interaction | Candidates for each function | **D** (P-01) |
| Environmental interpretation | Environmental Purpose Primary Authority / Secondary / Exclusion | **D** (P-02): DL-163 keeps a group distinct from a Primary Authority designation |
| Asset relationships | Asset Record → Asset Device; Attached Device by reference | **A** (DL-158); Place association waits on #222 |
| Stewardship | Consumes Truth Facts derived from the same Room Configuration | **A** (DL-60 *one configuration serves every consumer*) |

---

## 5. Labels and native selectors (A, D)

Label behaviour is fully governed (DL-164, DL-165) and is not reopened: native Label registry only;
OR across Labels; matching the Label's entities, its devices' entities, and its Areas' entities, as
Home Assistant target resolution does; discovery only; never capability evidence; saved assignments
independent of Labels.

### Searchable selector feasibility (P-10)

| Option | Supported boundary | Compatibility risk | Fit |
|---|---|---|---|
| Home Assistant's own `ha-*` pickers inside the panel | **Unsupported.** Home Assistant's frontend documentation states that no `ha-*` element is a supported API for custom UI (finding recorded under DL-164) | Elements are lazy-loaded and change between monthly releases without notice; a picker may simply be undefined in the panel | Rejected unless Home Assistant publishes a supported component API |
| Native selectors in a config or subentry flow | **Supported.** Core 2026.11.0 provides `DeviceSelector`, `EntitySelector`, `LabelSelector`, `AreaSelector`, and `TargetSelector` (`helpers/selector.py`); the existing Room subentry flow already uses entity and device selectors | Flows are admin-only, carry no requesting-user identity (VERIFIED_NEGATIVE, `home-assistant-boundary.md`), and are modal steps; opening one from a custom panel relies on frontend internals (UNVERIFIED) | Native look and search; does not fit the inline card or a future non-admin Steward |
| One in-house accessible combobox component in the panel | Plain JavaScript, no framework or npm dependency (keeps `test_panel_frontend_is_flat_unbuilt_javascript` true), fed by the existing backend candidate lists | Owned code to maintain; must track Home Assistant's look by theme variables | **Narrowest maintainable alternative**; one component serves devices, entities, and Labels |

**Accessibility requirements** for any option: the WAI-ARIA combobox pattern (`role="combobox"`,
`aria-expanded`, `aria-controls`, `aria-activedescendant`) with a listbox popup; full keyboard use
(arrow keys, Enter, Escape, Home, End); a visible label and visible focus; a polite live region
announcing the result count; multi-select chips removable by keyboard; text, never colour alone, for
*unavailable* and *needs attention*; WCAG 2.2 contrast (4.5:1 text) and target size (24 × 24 CSS px
minimum).

**Theme requirements:** Home Assistant theme CSS variables only (text, secondary text, card
background, divider, primary, error); no hard-coded colours; correct in light and dark themes; the
2 px card border uses a theme variable. Exact variable names are verified at implementation.

---

## 6. Room Interaction role binding (A, B, D, E)

**Accepted model.** DL-90's triad applies: **Capability** (what a resource can do, read from Home
Assistant), **Participation** (explicitly selected to take part in the Room), and **Interaction
Function Assignment** (which function it fulfils). The roles specification requires each function to be
configured independently, forbids silent assignment ("discovery identifies candidates; the household's
explicit choice establishes the assignment"), and treats all-absent as valid (§5). It deliberately
introduces **no priority, preferred-endpoint, fallback, or selection semantics** among several records
for one function (§4.1).

**Reconciliation.** The Owner's model fits the triad directly: Devices & Capabilities commissioning is
the **Participation** step, and the role default is the **Interaction Function Assignment**. What the
triad does not yet define is shown below.

| Owner behaviour | Fit with canon | Status |
|---|---|---|
| Zero eligible commissioned resources → *Not configured* | Matches *All-absent is valid* | **A** |
| One eligible resource → shown as the default | Conflicts with *No silent assignment* if it becomes an assignment without a household act | **E** → P-01 recommends: shown as the proposed default and established by the household's explicit save |
| Several → selector to choose the default | Consistent; needs a governed meaning of "default" among several | **D** (P-01) |
| Adding another never silently changes a default | Consistent with no silent assignment | **B** (DL-166 §3) |
| Unavailable default preserved, *Needs Attention* | Consistent with DL-163 and DL-165 preservation | **B** |
| Removal requires a governed replacement; never silently select another | Consistent | **B** |

**Can the existing Room contract support this without migration?** Each assignment is stored as an
atomic record: Room, function, reference type, native reference, participation state, and timestamps
(`RoomInteractionFunctionAssignment`). There is no default marker.

- **Zero or one participating record per function (the Den today): yes, no migration.** The single
  record is the confirmed default; the unified view reads it as a commissioned resource.
- **Several participating records for one function: no governed rule exists.** Either an additive,
  optional default marker is persisted (a persistence change needing approval, with no rewrite of
  existing records), or the rule becomes "exactly one participating record per function is the
  default" and extra candidates live only in Devices & Capabilities. P-01 asks the Owner to choose.
- **Candidate derivation needs a capability source.** Today's capability families (Lighting, Covers,
  Climate, Media, Temperature, Humidity, Weather, News, Calendar) do not represent a voice satellite, a
  wall interface device, or a physical remote. A unified view therefore either adds governed capability
  families for these, or reads existing role assignments as commissioned resources. P-01.

**Den regression (B).** Voice Input *Voice Assistant - DEV*, Spoken Response Output *Tom's Office
Sonos*, and Interface *Tom's iPad Air* are one record per function. They appear in the unified view as
the established defaults, with their native identifiers and Room subentry data unchanged, and the
household never recreates them. **Verification at implementation:** a regression test built from the
Den's stored shape, plus Owner HA-DEV observation. (Bindings UNVERIFIED against storage in this review,
§2.)

**Merged Places.** DL-159 inherits member-Room commissioned capabilities into the overlay. Whether an
overlay's default for a function is a member's default or a separately chosen one is part of P-01.

---

## 7. Mixed-domain operation mapping (A)

Governed by DL-164 and unchanged by DL-165. For a Lighting group: **On** turns every member on without
forcing a level (DL-69); **Off** and **0%** turn every member off; **1–100%** sets the level on members
that support brightness and turns on/off-only members on; a member with no reported operation is
skipped and reported. The mapping is deterministic, testable, Lighting-only, and never improvised by an
LLM. `custom_components/htbw/operations.py` plans calls without executing them. Execution, Operational
Trust authorization, and result reporting belong to the Concierge runtime and are **F**.

---

## 8. Room Environment (A, D)

**Accepted.** Room Configuration's extensible Environmental Purpose set (DL-60) already names every
measurement in the Owner's list, and *window/orientation/exposure characteristics*. A purpose with no
source is unavailable, never invented. Every directly measured configured purpose has exactly one
**Primary Authority**, with optional Secondary/Corroborating sources and Explicit Exclusions (DL-62).
Runtime never arbitrates among equivalent sources. Native Area temperature and humidity are the Primary
Authority where their semantics fit, and HTBW keeps no competing setting (DL-157). One configuration
serves direct questions, Composite Facts, Asset evaluation, Stewardship, and explanation (DL-60).

**Home Assistant classification evidence (Core 2026.11.0).** Device classes exist for temperature,
humidity, illuminance, irradiance, VOC (`volatile_organic_compounds`, `_parts`), ozone,
nitrogen dioxide, carbon dioxide, PM1, PM2.5, PM10, pressure, atmospheric pressure, and sound pressure;
binary-sensor classes exist for moisture (leak), vibration, and window. **No device class exists for
UV, formaldehyde, dew point, or mold index.** Those purposes cannot be classified by device class alone
and need governed evidence (for example the providing integration and its documented entity), never a
name match (DL-164). Mold uses a provider-derived indicator or is unavailable (DL-62).

**Unresolved (P-02).** Whether an environmental vocabulary group's assignment *is* the purpose's
Primary Authority, or the same card captures Primary / Secondary / Exclusion as a distinct step.
DL-163 currently says a group is not a Primary Authority designation.

---

## 9. Asset Intelligence parity matrix (A, with routed dependencies)

**Parity rule (Owner Acceptance on #155, 2026-12-02):** every household capability the predecessor
actually delivers survives; its mechanisms need not. The implementation vehicle is **#222**. Rows
follow the #155 catalog. *Foundation config* is what the household commissions in BehavesWell Core.
Acceptance for every row is: the household outcome is demonstrable on HA-DEV with governed provenance,
and the predecessor stays installed until #222 is accepted.

| # | Household outcome | Predecessor implementation | Current authoritative data | Framework responsibility | Foundation config required | Core relationship | Specific acceptance | Migration / compatibility |
|---|---|---|---|---|---|---|---|---|
| 1–2 | Register, correct, delete a valued object | `add_asset` / `update_asset` / `delete_asset` | Predecessor `.storage` | Foundation | Asset Record | Asset Record → HTBW Asset Device (DL-158) | Stable Subject ID; cascade per DL-133 | DL-52 one-time adoption with lineage (#155 §10) |
| 3 | Rooms are Areas | `store.rooms[area_id]` | HA Areas | Foundation | None (Places, DL-162) | Every Area is a Place | No parallel registry | None |
| 4 | These sensors describe this room | `environment_config` with `source_entities[]` + `aggregation: mean` | Predecessor `.storage` | Room Configuration → Truth | Primary Authority per purpose; native Area slots | Environmental Purposes (DL-60, DL-62, DL-157) | One Primary per purpose; no averaging | **Household chooses a Primary** for each multi-source signal; mean aggregation is not carried forward (**E** with the mechanism only) |
| 5 | What caring for it means | `environment_requirements` | Predecessor | Foundation (declared) | Per-Asset limits | Declarations; vendor defaults are proposals (DL-75) | No silent shipped default | Adoption as accepted declarations |
| 6 | Is it at risk, and why | Coordinator, five-minute evaluation | Predecessor events | Truth + Stewardship | — | At Risk projection (DL-61, DL-158) | Reason carries observation, limit, mechanism | **Blocked on OD-98 (#220)** |
| 7 | Advisory | `advisory_events` | Predecessor | Stewardship | — | Advisory (`stewardship.md`) | Never presented as violation | None |
| 8 | How much of the room is seen | Room confidence | Computed | Truth / Stewardship | — | Environmental Coverage (DL-61) | No health score | Vocabulary retired |
| 9 | Comfortable for people | `human_health` profile | Predecessor | Stewardship | Person Environmental Requirements | DL-61, DL-57 | No "People Health" score | Vocabulary retired |
| 10–11 | Who has it; loans | `custody`, `loans[]` | Predecessor | Foundation + Stewardship | Custody Periods | DL-49, DL-48 | History preserved | Adoption per DL-110 |
| 12, 14 | Papers live with the thing; still there? | Upload/attach; availability checks | `/media` files | Foundation + Connected Storage | External Storage root | DL-43/44/45, DL-151 | Broken-anchor reporting | #155 §10 copy → verify → update |
| 13 | Original is in the safe deposit box | `physical_documents[]` | Predecessor | Foundation | — | — | — | **Blocked on OD-99 (#221)** |
| 15 | This asset is that device | `links{device_id}` | Predecessor | Foundation | Attached Device | By reference only (DL-158) | No identifier-tuple misuse (D2) | Re-attachment is a household act |
| 16, 30 | Where is it now / last known | Tracker listener, cached state | Tracker entity | Truth | Attached Tracker | Truth Location Fact source (DL-59) | Stale is `unknown` | No cached state adopted |
| 17 | Watch this room for a while | Measurement session | Predecessor | Foundation / Truth | — | DL-106 Domain Events | Bounded, explained | — |
| 18, 23 | What changed, who, why | Typed history lists; bus events | Predecessor; Recorder | Each responsibility | — | Change Records (DL-26, DL-104); native bus (DL-46) | Semantic deltas | Predecessor history not relabelled |
| 19 | Export an inventory | 60-second temp file | — | Operational Trust / Foundation | — | Portability export (DL-136) | Governed retention | — |
| 20 | New assets are findable | Default labels | Options | Foundation | — | Managed label on Asset Device (DL-150) | No adoption by name match | — |
| 21 | The sun is on it | `windows[]` (8-point direction, `exposure_type`, `glass`, `area`); sector match on `sun.sun` azimuth with elevation > 0 | Predecessor | Room Configuration → Truth | **Windows as Place features** (§10) | Formula-Derived Fact after the Home Assistant First burden of proof (#222 dependency) | Orientation alone never claims exposure | Adopt each window's direction as a **proposal** for household confirmation (P-05) |
| 22 | Automations can react | `binary_sensor.*_at_risk`, sensors | HA state machine | Foundation projection | — | Asset-derived Entities keyed on stable ID (DL-158) | Gold entity rules | Entity IDs change; DL-52 transition |
| 24 | Support | Diagnostics | — | — | — | Redacted diagnostics | No secrets | — |
| — | Environmental signals | `ENVIRONMENT_SECTIONS`: temperature, humidity, dew point, lux, UV, VOC, formaldehyde, ozone, NO₂, PM2.5, PM10, mold index, leak, pressure, vibration, noise, CO₂; external sun, UV index, forecast | Predecessor | Room Configuration → Truth | Primary Authority per purpose | DL-60 purposes; §8 classification evidence | Each signal answerable or honestly unavailable | Per-signal Primary chosen on adoption |

**Security lesson (no predecessor change).** The predecessor registers its 27 services with
`hass.services.async_register`, without admin gating, so any authenticated caller can add or delete an
Asset. Core's Asset operations must each carry a security declaration (§19) and backend enforcement.

---

## 10. Windows (B, C)

**Owner clarification (DL-166 §6).** A window is a **physical feature of a Place**, not a cover entity.
Windows without covers are supported. This is consistent with DL-60, which places window, orientation,
and exposure characteristics in Room Configuration.

**Proposed window record (P-05, not accepted):**

| Field | Source | Note |
|---|---|---|
| Stable window ID | BehavesWell (DL-104 Subject ID) | Never derived from the name |
| Household name | Household | Vocabulary, not classification |
| Place | Native Area or Merged Place (DL-162) | Area-bound configuration stays with its Area |
| Floor | Read live from the Area's native Floor | Never stored (DL-125) |
| Facing azimuth (true north, degrees) | Commissioning | The authoritative orientation |
| Compass direction | Derived from azimuth | Presentation only |
| Associated cover | Optional native `cover` reference | A window may have none |
| Optional window contact | Optional native `binary_sensor` (`window` class) | Evidence of open/closed, not orientation |
| Exposure characteristics | Commissioning | For example glazing, overhang, obstruction notes |
| Calibration status and history | §12 | Calculated and validated values kept separately |

**Geographic reference.** Home Assistant's configured latitude, longitude, and elevation
(`core_config.py`) are the single source. They are readable through Home Assistant's configuration
interface and changeable only through the admin-only `config/core/update`. Windows never duplicate them.

**Phone-compass commissioning (C, feasibility UNVERIFIED).** The household stands inside, faces the
window, holds the phone level, and points its top outward perpendicular to the glass. The open
questions are these:

- Browser orientation APIs differ by platform. iOS reports a magnetic compass heading after a
  user-gesture permission prompt, and Android reports an absolute orientation whose reference must be
  verified. Both require a secure context.
- A magnetic heading needs a magnetic declination correction at the home location to become true
  north. Home Assistant provides no declination source, so one would need governance.
- Steel frames, speakers, and appliances distort magnetometers.
- The Home Assistant Companion app has no verified heading sensor.

A manual azimuth entry or map alignment is the fallback. The Home Assistant First burden of proof
(DL-30, DL-155) applies before any commissioning mechanism is chosen.

---

## 11. Solar exposure geometry and exposure groups (B, C)

**Owner clarifications (DL-166 §6).** BehavesWell Core is the intended eventual owner of solar-exposure
configuration, calculation, calibration lifecycle, and exposure-group relationships, through the
governed **Formula-Derived Fact** path. That path opens only after the Home Assistant First burden of
proof is discharged (#222's existing dependency). The Reference Home helpers are reference
implementations, not the target, and Core does not reproduce them as numerous input helpers.
Exposure-group count follows the commissioned building geometry, never a hard-coded six or four. The
household confirms any suggested grouping.

**Five distinct quantities, never collapsed:**

| Quantity | Meaning | Owner |
|---|---|---|
| Window orientation | Facing azimuth of the glass | Room Configuration (commissioned) |
| Calculated solar position | Sun azimuth and elevation now | Home Assistant `sun` integration (from the configured location) |
| Predicted solar exposure | Geometry says direct sun can reach the glass | Truth (Formula-Derived Fact) |
| Observed solar exposure | Sensor evidence that it did (illuminance, irradiance, household report) | Truth |
| Household-validated calibration | Boundaries the household confirmed by observation | Room Configuration, with provenance |

**Basic front-facing test.** The sun is above the horizon, and its azimuth is within 90° of the window
azimuth. This is **necessary, not sufficient**: overhangs, reveals, trees, and neighbouring buildings
block sun that passes the test. The predecessor used a narrower 45–90° sector per compass point
(§9 row 21), which is still orientation-only. **No exact exposure is claimed from orientation alone.**

**Exposure groups (C).** A suggestion groups windows by floor, facing azimuth within a tolerance, and
matching geometry. Same-facing windows are never assumed identical: an overhang or obstruction makes a
separate profile. The household confirms, splits, or merges groups.

**Reference Home evidence.** Production has six UI template binary sensors, all assigned to the Data
Closet Area: *Sun in SE Upper Windows*, *Sun in SE Lower Window*, *Sun in NE Window*, *Sun in SW High
Window*, *Sun in SW Low Window – Piano Window*, and *Sun in SW Low Window – Den Corner*. Production also
has `sun` sensors for solar azimuth and elevation, Ecowitt outdoor solar radiation and lux sensors,
and AccuWeather irradiance forecasts, which are candidate observed-exposure evidence. **The templates'
thresholds are UNKNOWN**: their definitions are in `.storage/core.config_entries`, which is not read.

---

## 12. Solar calibration and native exposure entities (C, D)

**Proposed calibration (P-06).** A window illustration maps azimuth left (low) to right (high) and
elevation bottom (low) to top (high). The household adjusts the boundaries to observed sunlight. The
display shows current sun azimuth and elevation, the calculated status, the calibration status, and the
last validation date. Calculated initial values and household-validated values are stored separately.
A validation records who, when, and against what observation.

**The eight thresholds are UNKNOWN.** Candidate geometries, none chosen:

| Candidate | Numbers | What it can express |
|---|---|---|
| G1 one azimuth/elevation rectangle | 4 | A simple unobstructed opening |
| G2 two rectangles | 8 | Two openings or upper and lower panes |
| G3 a quadrilateral of four (azimuth, elevation) vertices | 8 | A sloped cut-off such as an overhang edge |
| G4 an azimuth-dependent elevation profile | Variable | Overhangs and horizon obstructions precisely |

**The recommendation is to read the six Reference Home templates first**, with the Owner supplying
their text or authorizing a bounded read. The geometry should then be chosen to reproduce them before
it is generalized.

**Native entities (C).** Operational results should be consumable by Home Assistant automations and
dashboards. Candidates per exposure group: a *Sun exposure* binary sensor (predicted), a *Solar
alignment* sensor (angular difference), an *Exposure status* enum sensor, and a diagnostic *Calibration
status* sensor. BehavesWell Core currently forwards **no entity platforms**, so these would be its
first. That requires decisions on platform, unique IDs from stable window or group IDs, device
grouping, naming and translation keys, availability when `sun` is unavailable, Recorder behaviour, and
the Gold quality rules. Entity projections reuse owned vocabularies (DL-61).

---

## 13. Environmental lighting baseline (C)

Proposed observations: lights off and shade closed; lights on and shade closed; lights off, shade open,
sun in the exposure region; lights off, shade open, cloudy. **Not an accepted protocol (P-07).** Each
observation would preserve sensor identity, measurement context, weather conditions, solar geometry,
cover state, lighting state, timestamp, and evidence quality. **One illuminance sensor measures its own
location, not glare or brightness throughout the room.** Conclusions are qualified to that sensor
(P15, DL-79 evidence-proportionate conclusions).

---

## 14. Stewardship behaviour (A, C)

The proposed modes map onto the existing Operational Trust **autonomy model**. P-08 recommends reusing
it rather than creating a second mode vocabulary.

| Proposed mode | Existing level | Meaning |
|---|---|---|
| Observe (default) | Explicit | No action except on direct instruction; observations and explanations only |
| Recommend | Assisted | Propose, then act on confirmation |
| Authorized Automation | Autonomous | Act within policy, after household acceptance by a person with authority (P26) |

The ceiling rule applies: the most restrictive of Home, Room, Person, Asset, and Action-Risk Class
policy sets the level. **Commissioning never silently enables automatic cover movement** (A; DL-109,
P26). Hysteresis, sustained-condition periods, and minimum movement intervals are the same
stability-before-commitment primitives as **OD-98** (#220). P-08 asks whether window behaviour reuses
OD-98's outcome. Manual-override respect, missing-sensor behaviour (unavailable, never a default value;
DL-60), Operational Trust authorization per mutation (DL-76), and explainable decisions (DL-129) are
required. **Nothing is implemented.**

---

## 15. People, Users, security roles, and Guest participation (B, D, E)

### Native facts (verified; `home-assistant-boundary.md`, Core 2026.11.0)

- `person/list` is not admin-only. `person/create`, `person/update`, and `person/delete` are always
  `require_admin`. A Person may have no User (`user_id` is optional).
- `config/area_registry/create`, `config/floor_registry/create`, config, options, and subentry flows,
  `config_entries/subentries/delete`, and `config/core/update` are admin-only.
- WebSocket handlers receive the authenticated `connection.user`, with `is_admin`, `is_owner`,
  `system_generated`, `is_active`, and `id`.

### Owner clarification (DL-166 §5)

- Home Assistant is authoritative for People, Users, Person–User links, and admin status. BehavesWell
  Core adopts both and keeps no competing identity registry.
- Person recognition never grants authenticated commissioning authority.
- Unknown and known Guest stay distinguishable.
- BehavesWell never acts as a privileged proxy for Home Assistant Administrator operations.
- Backend enforcement is mandatory.

### Reconciliation with accepted canon

| Proposed element | Accepted canon | Assessment |
|---|---|---|
| **Administrator** = authenticated HA admin | DL-109: "Administrator" exists only as the native admin flag. It confers no care, guardianship, or proxy authority (DL-57) and does not by itself grant Preservation Hold, Explainability detail, or portability authority (`operational-trust.md`) | **Consistent** if BehavesWell Administrator is limited to commissioning and policy operations |
| **Steward** = explicit, revocable commissioning grant | DL-109 rejects an independent configuration-authority tier. A "more capable or trusted configuration role" uses **DL-71's Role/Authority Class**, never a new construct. Change authority is Operational Trust's per mutation (DL-76) | **E** as a fourth tier. **Reconcilable** as a DL-71 household-configured Role whose holders may *request* commissioning mutations, each still evaluated under DL-76 |
| Steward grant tied to a User ID | DL-71 Roles are held by Persons. DL-57 grants name a grantee | **D**: binding a Role to a User ID rather than a Person is new; it is how the "no transfer on relink" rule would be met |
| **Household Member** baseline | Current code: authenticated, active, non-system user (`authorization.is_household_user`) | **A** for the mechanism; "eligible" needs definition (D) |
| **Guest** | DL-33 Unknown Person (never a Person); Known Non-Resident Person (glossary); DL-71 Guest fallback Person; DL-57 minimal Person record; Foundation Role values include *guest* | **A** for the concepts. A Guest who *has* a User is restricted, not a Household Member (D) |
| Grant audit record | DL-109 generalizes the DL-56/DL-79 acceptance-record shape (actor, scope, time, version). DL-151 places Operational Trust policy in Config Entry/options plus a Storage helper for growing records | **A** for the shape; placement **D** |
| People > Person > **Security** | UX/IA §18: Subject → Framework responsibility → configuration | **Placement**: within the Person's **Operational Trust** perspective, presented as *Security* (D) |

### Proposed operation matrix (P-04, not accepted)

| Operation | Owner initial direction | Native fact | Assessment |
|---|---|---|---|
| View permitted People/Places | Authenticated household access | `person/list`, `config/area_registry/list` not admin-only | A; "permitted" scope not yet defined |
| Use commissioned capabilities | Governed operational authorization | — | A (Operational Trust, Concierge); runtime F |
| Edit vocabulary; assign devices/entities; Room Interaction defaults; associate Assets; merge/unmerge; configure windows | Steward or Administrator | Writes HTBW-owned subentry data; Home Assistant's own flows for these subentries are admin-only | D: whether a Steward writing HTBW-owned household configuration through HTBW's commands is an HTBW-authorized operation or a bypass of the admin-only flows. Recommendation: HTBW-owned extension data is HTBW's to authorize (DL-31); native objects remain admin |
| Configure environmental sources | Steward or Administrator | Writing a native Area temperature/humidity slot (DL-157) is native Area update, admin-only | **E** for the native write: Steward may propose; an Administrator accepts the native write. HTBW-only Primary Authority data follows the row above |
| Create native Area | Administrator | `require_admin` | A (DL-149 Tier 1, Core-enforced) |
| Create User; credentials; admin status | Administrator | `config/auth/*` admin-only | A; HTBW implements none of these |
| Install or configure integrations; provider credentials | Administrator | Config flows admin-only | A |
| Grant or revoke Steward; change security policy | Administrator | — | D (P-03) |
| Add native Person | Steward-intended, pending verification | **Verified: `person/create` is always `require_admin`** | **E**: no supported mechanism lets a non-admin create a Person; creating one with the integration's identity would be the elevated-identity bypass the brief's §25 prohibits. Recommendation: Administrator only, or a Steward request completed by an Administrator |
| Edit Person household information | Steward-intended | Native Person fields need `person/update` (admin) | D: native fields stay admin-only; HTBW Person Extension fields could be Steward-editable |
| Classify Resident/Guest | Steward or Administrator | Foundation Role | D; likely a Governance-class mutation under DL-76 |
| Manage own preferences | Household Member where authorized | `self` relationship verified by Person–User link | A (mechanism exists); preference scope per Continuity |
| Guest operations | Explicitly governed | — | A (DL-33 unidentified-person policy; DL-71) + D for Guests with Users |

**UI rule (B, #226 Notes item 4).** Controls reflect effective authorization (Add Place only where
native Area creation is authorized, Add User only for Administrators, Merge for authorized roles), and
**hiding a control is never the security boundary**.

---

## 16. Merged Place safety (A, F)

The DL-162 rules stand: same Floor only, exclusive membership, no nested merges, no native Area
deletion or recreation, Area-bound assignments keep ownership, place-independent settings replicate on
unmerge, and unmerge is lossless and atomic.

**Known gap, verified in Core 2026.11.0.** The integration page lists the Merged Place's
`merged_room` subentry. Home Assistant's `config_entries/subentries/delete` (admin-only) calls
`ConfigEntries.async_remove_subentry`, which drops the subentry with **no veto or pre-removal hook**.
BehavesWell Core sees only the resulting update-listener reload. Configuration held by the Merged Place
itself is lost without the unmerge distribution. Area-bound assignments are unaffected, because they
live in member Room subentries. Deleting a *member* Room's subentry while it is merged is a related path
whose effect on the overlay is **UNVERIFIED** and must be tested.

**Required remediation (F; approach P-09).** No supported removal path may silently discard
commissioning configuration (DL-166 §4). Candidate approaches, none chosen:

1. Detect the removal from the last loaded state and apply the governed unmerge distribution
   automatically. This fails if the entry was not loaded.
2. Keep a governed recovery record of each Merged Place's own configuration. This is a persistence
   change.
3. Raise a Repairs issue that explains the loss and offers recovery.
4. A combination of these.

Tests must cover deletion while loaded, after a restart, and with the entry disabled.

---

## 17. Reasoning governance (A)

The DL-93 conflict is already routed, and nothing is amended here. **Authoritative chronology:** DL-93
was accepted on 2026-10-27 (#132) as Person-scoped only. A Room-scoped model existed only in its first
draft and was removed before acceptance. DL-131 (#206, 2026-11-05) reaffirmed the Person-scoped model.
The Owner's later Room-scoped intent is recorded as **OD-100** (#223, open). DL-163 and DL-164 keep
General Reasoning selection blocked.

The required preservations are already OD-100's items: Person-first authorization; explicit Person NO
terminal; Room authorization; configured providers only; no runtime discovery; Home Intelligence
separate. **Required amendment:** an accepted OD-100 decision reconciles DL-93, DL-131,
`adr-reasoning-provider-strategy.md`, `room-configuration.md`, Person Configuration,
`operational-trust.md`, the glossary, and Integration configuration.

---

## 18. Existing-operation authorization audit

Current enforcement is safe: every BehavesWell write is admin-only. Per DL-166 §5, it stays so until a
new model is accepted and implemented.

| Operation | Current enforcement | Proposed authority | Gap or conflict | Required test | Implementation issue |
|---|---|---|---|---|---|
| Sidebar panel | `panel_custom`, `require_admin=False` | Authenticated household | None: the shell holds no data | Existing panel tests | — |
| `htbw/app/info` | `ws_require_user(allow_system_user=False)` | Household Member+ | Will need to return the effective role | Exists: `test_app_info_*` | P-03 follow-on |
| `htbw/places/list` | Household user | Authenticated household | "Permitted" Places undefined (all visible) | Exists: system user refused | P-04 |
| `htbw/places/get` | Household user; references and edit candidates for admins only | View: household; candidates: Steward/Admin | Steward not modelled (fails safe) | Exists: non-admin minimized | P-03 |
| `htbw/rooms/create`, `htbw/rooms/update` | `require_admin` | Steward or Admin | P-03; the native-write portion of P-02 stays admin | Exists: non-admin rejected; add Steward tests later | P-03 |
| `htbw/merged_places/create`, `/update`, `/unmerge_plan`, `/unmerge` | `require_admin` | Steward or Admin | P-03 | Exists: non-admin cannot write | P-03 |
| Add Place (native `config/area_registry/create`) | Core `require_admin`; button shown to admins only | Administrator | None | Panel rendering test | — |
| Add Person (native `person/create`) | Not implemented in the panel; Core `require_admin` | Administrator (Steward-intended) | **E** (§15) | Future | #225 / P-04 |
| Room subentry flow (integration page) | Core admin-only | Administrator | None | Existing flow tests | — |
| Subentry delete (integration page) | Core admin-only | Administrator | **Merged Place bypass** (§16) | Future: three deletion cases | P-09 |
| Options flow (Voice Evidence, External Storage, Voice Identity, retention) | Core admin-only | Administrator (provider credentials, policy) | None | Existing | — |
| Diagnostics, Repairs | Core admin surfaces | Administrator | None | Existing redaction tests | — |
| Label filtering | Labels returned only within admin candidates | Steward/Admin, with editing | Follows P-03 | Exists: non-admin gets no labels | — |
| Person relationship (`self`, proxy) | `self` only by Person–User link; proxy fails closed | Unchanged (DL-57) | None | Exists | — |
| Asset operations | None in BehavesWell Core | Steward/Admin to associate; per-operation | Predecessor services ungated (§9) | Future | #222 |

---

## 19. Security tagging standard: Operation Security Declaration (B)

**Every existing and future BehavesWell operation declares the following before it is merged.** This
covers UI actions, backend commands, WebSocket handlers, configuration mutations, provider access,
automation authorization, Asset relationships, and Person and Place configuration. One declaration
covers one operation, never a whole screen.

| Field | Content |
|---|---|
| Operation identifier | Stable name, for example `htbw/rooms/update#vocabulary` |
| Resource type | Place, Merged Place, Person, Asset, Window, Integration setting, provider, … |
| Read or write | Read / write / delete / govern (the DL-76 Operation Type) |
| Required effective role | Today: Administrator for every write. Future values follow P-03 |
| Required native permission | The Home Assistant gate, for example `require_admin`, or none |
| Person/Place scope | Which subjects the caller may act on |
| Operational Trust requirements | Action-Risk Class, Required Identity Band, Required Confirmation Strength (DL-76, DL-40) |
| Backend enforcement location | File and function that enforce it |
| Audit requirement | Change Record (DL-104), grant record, or none, with reason |
| Automated authorization tests | Tests proving refusal for each insufficient role and system users |

**Example.** `htbw/rooms/update#vocabulary`:

| Field | Value |
|---|---|
| Resource type | Place configuration |
| Read or write | Write |
| Required effective role | Administrator (until P-03) |
| Required native permission | `require_admin` |
| Scope | The Place's own subentry |
| Operational Trust requirements | Convenience class, Band None, Confirmation None (provisional; P-04) |
| Backend enforcement location | `websocket.py` `ws_rooms_update` |
| Audit requirement | Subentry change; Change Record when DL-104 records exist |
| Automated authorization tests | `test_non_admin_writes_are_rejected_and_change_nothing` |

The standard is added to the implementation checklist
([../development/implementation-checklist.md](../development/implementation-checklist.md)). Retrofitting
declarations for the operations in §18 is future work (**F**).

---

## 20. Traceability matrix

Requirement → governing source → current implementation → required change → verification → evidence →
acceptance status. "Not implemented" is stated wherever true. Nothing here is marked accepted at runtime.

| Area (§29) | Governing source | Current implementation | Required change | Verification | Evidence | Acceptance |
|---|---|---|---|---|---|---|
| A Foundation commissioning | DL-163, DL-164, DL-165, DL-166 §1–§2 | Card sequence implemented (3e7fd0b, b9c5fef) | Wording and border (F) | Node and pytest; Owner HA-DEV | #226 checkpoints | Slice 2 Owner acceptance pending |
| B Unified Devices & Capabilities | DL-166 §1; P-01, P-02 | Vocabulary groups only | Role and environmental reuse after decisions | Regression tests; HA-DEV | — | Not accepted |
| C Room Interaction binding | DL-88, DL-90, roles spec, DL-166 §3 | Separate function selectors (aefbb89) | Unified presentation after P-01 | Den regression test; HA-DEV | — | Not implemented |
| D Environmental parity | DL-60, DL-62, DL-157; P-02 | Temperature/Humidity groups only | Purpose commissioning; adoption choice of Primary | Tests per purpose | §8, §9 | Not implemented |
| E Windows and solar | DL-60, DL-166 §6; P-05, P-06 | None | Window model, geometry, entities | HA First record; geometry tests | §10–§12 | Not accepted |
| F Environmental calibration | P-07 | None | Protocol decision | — | §13 | Not accepted |
| G Stewardship behaviour | Autonomy model; DL-76; P26; P-08 | None | Mode mapping; OD-98 primitives | — | §14 | Not accepted |
| H People and Users | DL-31, DL-149, DL-166 §5 | Own Person via link; proxy fails closed | People views (#225) | Existing tests | `authorization.py` | Partially implemented (read) |
| I Security roles | DL-109, DL-71, DL-57; P-03 | Admin-only writes | Role model after decision | Authorization tests | §15 | Not accepted |
| J Operation authorization | P-04; §19 standard | §18 inventory | Declarations; Steward paths after P-03 | Per-operation tests | §18 | Standard recorded (DL-166); matrix not accepted |
| K Guest participation | DL-33, DL-71, DL-57 | None | Guest-with-User rule (P-03) | — | §15 | Concepts accepted; Users undecided |
| L Asset parity | #155 Owner Acceptance; DL-158; #222 | Predecessor in use | #222 | #222 criteria | §9 | Not started |
| M Outstanding decisions | §22 packages | — | Owner decisions | — | — | Pending |
| Merged Place removal safety | DL-162 residual; DL-166 §4 | Bypass exists | P-09 remediation | Three deletion tests | §16 | Defect open |
| Reasoning | DL-93, DL-131, OD-100 | Blocked | OD-100 decision | — | §17 | Open (#223) |

---

## 21. GitHub issue impact review

| Issue | Impact | Action taken or prepared |
|---|---|---|
| **#226** application shell | Gains DL-166 and this review; Slice 2 remains REMEDIATION REQUIRED / OWNER ACCEPTANCE PENDING. Proposed refinements: wording and border (F); Room Interaction unification gated on P-01; Merged Place deletion remediation gated on P-09 | **Checkpoint comment posted** after push. Not closed |
| **#225** Person Setup and consent | People > Person > Security depends on P-03. Native Person create and update remain admin-only. Steward-facing Person editing waits on P-04 | Prepared: §22 P-03 and P-04; not posted |
| **#222** Asset absorption | Parity matrix (§9) refines rows 4 and 21 (windows as Place features, adopted directions as proposals); adds the predecessor security lesson; "Assets in this Place" association | Prepared; not posted |
| **#223** OD-100 | Unchanged; chronology reconfirmed (§17) | None needed |
| **#220** OD-98 | Window Stewardship's hysteresis and sustained-condition primitives may reuse OD-98's outcome (P-08) | Prepared cross-reference; not posted |
| **#221**, **#219**, **#158** | No change | — |
| **#178** monthly HA review | Track any supported frontend component API (P-10) and any subentry-removal hook (P-09) | Prepared; not posted |
| **New issues** | Required only after the Owner approves the packages in §23 (each Open Decision gets its own issue under [open-decision-issue-index.md](open-decision-issue-index.md)). Implementation candidates: Merged Place removal-path remediation (P-09); Operation Security Declaration retrofit (§19); searchable selector component (P-10) | **Not created**: the Owner authorized decision packages, not new decisions or issues |
| Closure candidates | None. No issue meets its exit criteria from this review | — |

**No issue was closed, and no Open Decision identifier was issued.**

---

## 22. Outstanding Owner decisions (decision packages)

Each package is prepared for Owner review. Approving one would issue the next free OD identifier and an
issue, or record the decision directly in the ledger. **None is accepted.**

| Package | Question | Options and recommendation | Canon touched |
|---|---|---|---|
| **P-01** Room Interaction from Devices & Capabilities | (a) Which governed capability evidence makes a resource eligible for each function? (b) Is a single candidate assigned automatically? (c) How is a default stored when a function has several participating records? (d) What is a Merged Place's default? | (a) New capability families (for example voice satellite, spoken-response media player, interface device, remote), or read existing assignments as commissioned. (b) **Recommend:** proposed default, established by the household's explicit save; keeps *No silent assignment*. (c) Additive optional marker, or one participating record per function. (d) Member default, or an overlay choice | Roles spec §4.1 and §5; DL-90; DL-163; Room subentry shape |
| **P-02** Environmental sources through Devices & Capabilities | Is a Temperature (etc.) group's assignment the purpose's Primary Authority, or does the card add a distinct Primary / Secondary / Exclusion step? Native slot writes stay admin-accepted (DL-157) | **Recommend** a distinct step in the same card, keeping DL-163's distinction and DL-62's three states | DL-60, DL-62, DL-157, DL-163 |
| **P-03** BehavesWell security role model | Administrator scope; Steward as a DL-71 Role bound to a User ID; Household Member eligibility; Guest with a User; grant audit record and placement; relationship to DL-76 | **Recommend:** Steward as a DL-71 household-configured Role, granted by an Administrator to a stable User ID, revocable, never transferred; every mutation still evaluated under DL-76; Administrator limited to commissioning and policy. This needs an explicit reconciliation note against DL-109 | DL-109, DL-71, DL-57, DL-76, DL-151, glossary, `operational-trust.md` |
| **P-04** Operation authorization matrix | Accept §15's matrix, including HTBW-owned versus native writes, native Person creation, and Resident/Guest classification | **Recommend:** native objects remain Administrator-only; HTBW-owned extension data is Steward-capable after P-03 | `operational-trust.md`, `home-assistant-boundary.md` |
| **P-05** Window record and commissioning | Window fields; compass method and declination source; adoption of predecessor windows | **Recommend:** azimuth authoritative; manual entry as baseline; phone compass only after verification | DL-60, `room-configuration.md` |
| **P-06** Solar geometry, calibration, entities | Meaning of the eight thresholds; geometry (G1–G4); exposure groups; calibration lifecycle; entity platforms, naming, count, lifecycle | **Recommend:** read the six Reference Home templates first | DL-61, DL-62, #222 dependency, Gold rules |
| **P-07** Environmental lighting baseline | Calibration conditions; evidence-quality rules | Proposal only | Truth, Room Configuration |
| **P-08** Window Stewardship | Mode mapping to the autonomy model; reuse of OD-98 primitives; manual override | **Recommend** reuse of Explicit / Assisted / Autonomous with Observe as Explicit | `operational-trust.md`, `stewardship.md`, OD-98 |
| **P-09** Merged Place removal path | Remediation approach (§16) | Owner choice; a recovery record is a persistence change | DL-162, DL-151 |
| **P-10** Searchable selectors | Approach (§5) | **Recommend** one in-house accessible combobox component | DL-164 native-selector finding, `ui-patterns.md` |

**Already open and unchanged:** OD-100 (#223, Reasoning); OD-98 (#220); OD-99 (#221). Also unchanged are
DL-162's residuals (Areas with no Floor merging, a constituent's later Floor move, and partial
membership editing) and DL-164's *not decided* items (persisting Label filter choices, household-wide
calendars).

---

## 23. Recommended implementation sequence

1. **Owner review** of this package and of DL-166 as recorded; correct anything misstated.
2. **Security first.** Decide P-03 and P-04. Until then, every write stays admin-only. Retrofit
   Operation Security Declarations and tests for the existing operations (§18, §19).
3. **Slice 2 completion within accepted architecture,** if the Owner authorizes it:
   - the wording and border (DL-166 §2);
   - Merged Place removal-path remediation after P-09;
   - the unified Room Interaction presentation after P-01, reading existing records without migration
     where one record exists per function, and covered by the Den regression test.
4. **Searchable selector component** after P-10.
5. **Environmental sources** in Devices & Capabilities after P-02, with Administrator-accepted native
   slot writes.
6. **#222 Asset absorption**, then Assets in this Place.
7. **Windows** (P-05), then **solar geometry and native exposure entities** (P-06) after the Home
   Assistant First record, then **calibration** (P-07), then **window Stewardship** in Observe by
   default (P-08, after OD-98).
8. **#225 People and Security** after P-03.
9. **Reasoning** after OD-100.

No Slice 3 work is implied.

---

## 24. Validation record

The repository has **no automated documentation validation process**, and none was invented. CI runs
code, distribution, and Visual Canon tests only. Manual checks performed:

- every changed or new Markdown file carries its status banner;
- the new file is registered in [document-register.md](document-register.md);
- DL-166 is cross-referenced consistently (annotation, Part 1 row, Part 3 row, Notes);
- no new Open Decision identifier conflicts with the index;
- relative links in the changed files resolve (an ad-hoc local check, reported as such, not a
  repository process).

---

## Related documents

- [decision-ledger.md](decision-ledger.md) (DL-166 and its Notes)
- [open-decision-issue-index.md](open-decision-issue-index.md)
- [../models/room-configuration.md](../models/room-configuration.md)
- [../models/operational-trust.md](../models/operational-trust.md)
- [../architecture/foundation-room-interaction-roles-specification.md](../architecture/foundation-room-interaction-roles-specification.md)
- [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md)
- [../patterns/ui-patterns.md](../patterns/ui-patterns.md)
- [../development/implementation-checklist.md](../development/implementation-checklist.md)
