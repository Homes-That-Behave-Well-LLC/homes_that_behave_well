# BehavesWell Core Architecture Consolidation and Security Governance Review

> **Document status: Operational.**
> Governance review record for Issue #226, compiled 2026-12-09. **Creates no architecture authority.**
> [authority-order.md](authority-order.md) governs. Where this record and
> [decision-ledger.md](decision-ledger.md) differ, the ledger prevails. The Owner clarifications this
> review identified are recorded in the ledger as **DL-166**; the Owner decision reconciliation in
> Part II (§25 – §37) is recorded as **DL-167**, and the final reconciliation in Part III
> (§38 – §51) as **DL-168**. The Owner then accepted the §40 DL-109 amendment and approved §41 and the
Part IV items, recorded as **DL-169**; Part IV (§52 – §55) records the Slice 2 implementation against
them, and Part V (§56 – §60) the Room Setup remediation and Room Environment work, with the decisions it
could not make. Everything else here marked *Proposed*,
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
taken from the Owner's report and the Slice 2 checkpoints and are **UNVERIFIED** against storage here. *Update 2026-12-09 (Part II, §31):* under the Owner's later authorization of read-only access to the helper logic, a filtered parse extracted only the six template definitions; nothing else in that file was output or recorded.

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
| R-22 | Reconcile the Asset Intelligence source-selection model; no arbitrary primary sensors (§9) | **A** | DL-62. *Corrected 2026-12-09 (Part II, §25):* the predecessor contains a latent averaging capability, but no stored configuration and no served UI path uses it; each predecessor signal has one source, which maps onto a DL-62 Primary Authority. The earlier **E** classification is withdrawn |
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
| 4 | These sensors describe this room | `environment_config` with one entity in `source_entities[]` per signal (the served panel writes one; *corrected 2026-12-09, §25*: the list and an `aggregation` key exist, but averaging is latent and unused) | Predecessor `.storage` | Room Configuration → Truth | Primary Authority per purpose; native Area slots | Environmental Purposes (DL-60, DL-62, DL-157) | One Primary per purpose; no averaging | Each predecessor single source is a **proposed Primary Authority** for household acceptance (§25.4); the latent averaging mechanism is not carried forward and no outcome depends on it (*corrected 2026-12-09*) |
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
| — | Environmental signals | `ENVIRONMENT_SECTIONS`: temperature, humidity, dew point, lux, UV, VOC, formaldehyde, ozone, NO₂, PM2.5, PM10, mold index, leak, pressure, vibration, noise, CO₂; external sun, UV index, forecast | Predecessor | Room Configuration → Truth | Primary Authority per purpose | DL-60 purposes; §8 classification evidence | Each signal answerable or honestly unavailable | Per-signal single source proposed as Primary on adoption; derived mold index is a parity conflict (§25.3) |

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
thresholds are UNKNOWN**: their definitions are in `.storage/core.config_entries`, which is not read. *Update 2026-12-09 (Part II, §31):* under the Owner's later authorization of read-only access to the helper logic, a filtered parse extracted only the six template definitions; nothing else in that file was output or recorded.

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

*Status update 2026-12-09:* the Owner has since given direction on every package. Part II (§27)
reconciles that direction; DL-167 records the explicit, nonconflicting parts. The table below is kept
as originally prepared.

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

## Part II — Owner decision reconciliation (2026-12-09)

On 2026-12-09 the Owner gave direction on packages P-01 – P-10 and questioned Part I's statement that
Asset Intelligence averages several sensors. Part II records the evidence and the reconciliation.
The explicit, nonconflicting Owner direction is recorded in the ledger as **DL-167**. Everything else
in Part II is a proposal, an amendment prepared for Owner review, or an open decision. **Nothing in
Part II is implemented.** No application code, persistence, authorization behaviour, Home Assistant
entity, or Production configuration was changed.

Evidence sources used in Part II, all read-only:

- the Asset Intelligence repository at commit `07ddb86`;
- the stored Asset Intelligence data on Production and HA-DEV, of which only counts and key names were
  output;
- six template definitions from Production's `.storage/core.config_entries`, extracted by a filtered
  parse under the Owner's authorization of read-only access to the helper logic. Nothing else in that
  file was output or recorded;
- Production's `automations.yaml` and entity registry;
- Home Assistant Core 2026.11.0 source and the frontend `dev` branch;
- the W3C and vendor compass sources cited in §30.

---

## 25. Asset Intelligence environmental source investigation

### 25.1 Finding

**Asset Intelligence does not average environmental sensors today.** It contains an averaging
capability that is implemented but unused: no stored configuration on either instance uses it, and
the served user interface cannot create it. Part I's averaging statement (R-22, §9 row 4, and the
environmental-signals row) was not established by evidence. It has been corrected in place with a
dated note. §38 restates the finding in four parts: code capability, configured functionality, observed runtime behaviour, and proposed future functionality.

### 25.2 Evidence

| # | Evidence | Location (Asset Intelligence `07ddb86`) |
|---|---|---|
| E1 | `_aggregate_numeric(values, strategy)` returns `values[0]` for `primary`, the median for `median`, and otherwise the arithmetic mean. An actual multi-observation calculation exists in the code | `custom_components/asset_intelligence/environment.py` |
| E2 | `_resolve_numeric_signal` reads `source_entities` (a list) and `aggregation` (default `mean`), and passes every available value to E1. Binary signals (`leak`, `vibration`) use `any_true` | `environment.py`; `const.py` `BINARY_SIGNALS` |
| E3 | `get_room_environment` runs E2 for every section and signal. It derives `dew_point` (Magnus formula) and `mold_index` (an RH-weighted 0–100 score) when no source is configured. It is called from the coordinator | `environment.py`; `coordinator.py:622` |
| E4 | The served panel is `panel_v5.js`; `panel.js` is not served | `panel.py` (`panel_candidates = ["panel_v5.js"]`) |
| E5 | The panel's room-environment save builds `{ source_entities: selectedEntity ? [selectedEntity] : [] }`. It writes **one entity or none** per signal, and never an `aggregation` key | `frontend/panel_v5.js`, `_buildRoomEnvironmentConfig` |
| E6 | The `set_room_environment` service validates and stores whatever `environment_config` it receives, including a list of several entities and any `aggregation` in `mean`, `median`, or `primary` | `__init__.py:2814`; `validation.py` |
| E7 | Production stored data covers 18 rooms: 109 signals with one source, 197 empty, **0 with more than one source**, and no `aggregation` key | Production `.storage/asset_intelligence.storage`, counts only |
| E8 | HA-DEV stored data covers 8 rooms: 77 signals with one source, 31 empty, **0 with more than one source**. `aggregation: mean` is stored 51 times, but with one source the mean equals that source | HA-DEV `.storage/asset_intelligence.storage`, counts only |

### 25.3 Answers to the Owner's questions

| Question | Answer, from the evidence above |
|---|---|
| **A.** Does Asset Intelligence average? | **Not in practice.** The code can (E1, E2); no stored configuration does (E7, E8) |
| **B.** Where is the calculation? | `_aggregate_numeric`, called by `_resolve_numeric_signal`, called by `get_room_environment` (E1 – E3) |
| **C.** Which signals could it affect? | Every numeric signal. Binary signals use any-true, which is also a multi-source combination (E2) |
| **D.** Where do its inputs come from? | The `environment_config` stored through the `set_room_environment` service (E6) |
| **E.** Can the UI select several sensors? | **No.** The served panel writes one entity per signal (E4, E5). This confirms the Owner's observation |
| **F.** How could averaging occur? | Only through a direct service call with several entities, from Developer Tools, a script, or an automation (E6). None exists in stored data |
| **G.** Is it active? | No (E7, E8) |
| **H.** What kind of capability is it? | An implemented but unused service-level capability, not a household-facing feature |
| **I.** Where would a result appear? | As the room's value for that signal in the environment snapshot, and in its confidence (`GOOD`, `PARTIAL`, `DEGRADED`, `STALE`) |
| **J.** Does it contradict DL-62? | **Not as used.** One selected source per signal is a DL-62 Primary Authority. The unused path would contradict DL-62 if it were used, and its `primary` strategy (first available value) would be runtime arbitration, which DL-62 also rejects |
| **K.** Is any outcome lost by not carrying averaging forward? | **No.** No household outcome depends on it. The outcomes actually at risk are the **derived values**: derived dew point for 8 of 18 Production rooms, which DL-62's Formula-Derived Fact class preserves, and the derived mold index for 13 of 18 Production rooms, which DL-62 leaves unresolved (§25.5) |

### 25.4 Primary Authority reconciliation

Three things must stay distinct.

| Kind | Meaning | Governing decision | Asset Intelligence adoption |
|---|---|---|---|
| **Primary Authority** | The one deterministic source Truth reads for a purpose in a Place | DL-62; DL-157 for native Area temperature and humidity | Each single configured source becomes a **proposed** Primary Authority. The household accepts it; adoption never confirms it silently (DL-52, DL-167) |
| **Supporting observation** | Another commissioned resource of the same purpose, explicitly marked *Secondary/Corroborating*, or explicitly excluded | DL-62's three states | None exists in stored data. A commissioned resource is never a supporting observation merely because it exists in the Place |
| **Derived measurement** | A value calculated from **different** purposes' Facts, such as dew point from temperature and humidity | DL-62 Formula-Derived Fact | Dew point is preserved this way where no direct source exists. Mold index needs an Owner decision (§25.5) |

Temperature and humidity are adopted through the native Area slots, which Home Assistant restricts to
administrators (DL-157). Any future same-purpose aggregate is a Home Assistant Min/Max helper entity,
selected as an ordinary single source (DL-62). The household's choice of a Primary Authority remains a
separate governed responsibility within Devices & Capabilities (P-02, DL-167).

### 25.5 Parity conflict: derived mold index

Asset Intelligence shows a derived mold index (an RH-weighted 0–100 score) for 13 of 18 Production
rooms, and a configured source for the other 5. DL-62 states that Mold Index has no HTBW-endorsed
formula and that HTBW invents no safety-threshold formula. Full functional parity (#155, #222) and
DL-62 therefore conflict for this outcome. **Owner decision required:** accept a provider-derived
indicator where one exists (DL-62's Provider-Derived Environmental Indicator), adopt a named and
versioned formula as a governed decision, or accept the loss of the derived value as a recorded parity
exception.

### 25.6 Related predecessor defect: window exposure

The panel saves windows as `{direction, exposure}`. The evaluator (`evaluation.py`
`_normalize_window_entry`) and the coordinator read `exposure_type` or `type`, never `exposure`, and
pass `exposure_type` through without using it in any decision. The household's *direct* or *indirect*
choice therefore has no effect in Asset Intelligence. Window direction is the only window outcome that
must carry forward. This is recorded for #222.

---

## 26. P-01: Room Interaction derivation and the required Room contract change

The Owner's direction (DL-167 §1) needs one change the current Room data cannot represent.
**It is identified here and not implemented.**

| Gap | Current state (HTBW code) | Required change |
|---|---|---|
| A default among several records | `RoomInteractionFunctionAssignment` has `room_id`, `function`, `reference_type`, `reference_id`, `participation_state`, and timestamps, but no default marker | An additive, optional *default* marker, with at most one per Room and function. A legacy function with exactly one record reads as its confirmed default, so **no migration** is needed. A legacy function with several records and no marker shows *Needs attention*, and the default is never guessed |
| Candidate derivation from Devices & Capabilities | Candidates come from domain lists (`subjects.py` `CANDIDATE_DOMAINS`). The capability families (`vocabulary.py` `CAPABILITIES`) include Media (`media_player`) but no voice-satellite, interface, or remote family | Governed capability families: voice satellite (`assist_satellite`), remote (primary `remote`, `event`, and `button` entities), and an interface family whose eligibility evidence is still open. Spoken Response Output derives from Media. Adding a family is a vocabulary change and needs its own decision |
| Saving confirms a sole candidate | The roles specification §5 forbids silent assignment and has no "proposed default" | A proposed default is shown, never stored as confirmed, until the household saves the Place. Saving confirms only a sole eligible proposed default. Discovery never activates a binding |

The Den's three bindings are single records, so they read as confirmed defaults unchanged.

---

## 27. P-01 – P-10 reconciliation matrix

Status key: **Recorded** means the explicit, nonconflicting direction is recorded in DL-167.
**Amendment prepared** means accepted canon must change, and the amendment awaits Owner review.
**Open** means an Owner decision is still required. No package is implemented.

| Package | Existing source | Owner direction (2026-12-09) | Conflict | Proposed amendment or record | Implementation impact | Verification | Status |
|---|---|---|---|---|---|---|---|
| **P-01** | Roles spec §4.1, §5; DL-88, DL-90; DL-163; DL-166 §3 | Devices & Capabilities is the single commissioning interface. Candidates derive from commissioned resources: none → *Not configured*; one → proposed default; several → selection. Saving the Place confirms a sole proposed default. Existing bindings are preserved | None with §5 *No silent assignment*: the save is the explicit act. §4.1's domain-based candidate list is narrowed | DL-167 §1; §26 change identified | Room data change (default marker); new capability families; derivation logic; Den regression test | Code reading of `models.py`, `subjects.py`, `vocabulary.py`, `room_config.py` | **Recorded**; the persistence change and capability families are **Open** |
| **P-02** | DL-60, DL-62, DL-157, DL-163; DL-166 §1 | Shared Devices & Capabilities relationship for vocabulary, environmental status, Room questions, and Stewardship evidence. Preferred sources are a separate governed responsibility. No duplicate assignments or competing registry. Preserve Asset Intelligence outcomes | None. DL-163 already says a group is not a Primary Authority designation | DL-167 §2; §25.4 | Primary Authority selection within the card; native slot writes stay administrator-only | §25 | **Recorded**; mold parity **Open** (§25.5) |
| **P-03** | DL-109, DL-71, DL-57, DL-76, DL-131 | Four roles: HA Administrator, BehavesWell Steward, Household Member, Guest. Distinguish household responsibility, authenticated configuration authority, and operational authorization. Do not silently reinterpret DL-109 | **Yes.** DL-109 rejects an invented authority role and an independent tier | §28 | None until accepted; then #225 | Ledger text of DL-109 and DL-57 | **Amendment prepared** |
| **P-04** | Home Assistant boundary; DL-149, DL-157; DL-166 §5 | Administrator-required and Steward-intended lists; native permissions and Operational Trust always apply; no elevated bypass; UI follows effective authorization; backend enforcement mandatory; current administrator-only writes stay | The administrator-required list has none. The Steward list depends on P-03 | DL-167 §3; §29 | None now. Later, per-operation security declarations and backend checks | Core 2026.11.0 `require_admin` evidence | **Recorded** (administrator list and interim rule); Steward list **contingent on P-03** |
| **P-05** | DL-60; DL-166 §6 | Window records, Place relationships, facing azimuth, derived compass direction, optional covers, Asset Intelligence window parity; Home Assistant home location, never per-window coordinates; investigate the phone compass | None | DL-167 §4; §30 | A window record (persistence change, not authorized) | §30 sources | **Recorded** direction; compass method **Open** (true-north reference) |
| **P-06** | DL-61, DL-62; DL-166 §6 | Core-owned configuration and calculation, calibrated groups, optional covers, native entities, no manual helper recreation; geometry open; do not invent thresholds | None with the direction. The geometry is undecided | §31 evidence only | None | §31 | **Open** (geometry, the eight thresholds) |
| **P-07** | Truth, Room Configuration | Document the requirements; do not implement | None | §32 proposal | None | Production automation evidence | **Open** (proposal for review) |
| **P-08** | Operational Trust autonomy model; OD-98 | Observe, Recommend, Authorized Automation, with Observe as the default; no competing model | None if the modes are read as names for the existing levels | DL-167 §5; §33 | None | `operational-trust.md` | **Recorded** |
| **P-09** | DL-162; DL-166 §4; DL-151 | Answer questions A – D; no invented interception API; do not weaken the lossless requirement | None | §34 | A Repairs restore flow; a recovery record is a persistence change | Core 2026.11.0, frontend `dev` | **Open** (remediation choice) |
| **P-10** | DL-164 native selector finding; `ui-patterns.md` §34 | HA-consistent searchable selectors; if native ones are unsupported, a small accessible HA-styled alternative; listed requirements; no framework | None | DL-167 §6; §35 | A component (not authorized) | Core selector and frontend evidence (§5) | **Recorded** |

---

## 28. Proposed DL-109 amendment (P-03) — prepared for Owner review, not accepted

*Superseded 2026-12-09 by §40, the exact amendment text prepared after the Owner's final direction. This
section is kept as the first draft.*

### 28.1 What DL-109 says

DL-109 (#193) creates no configuration-authority tier model. It rejects "an invented Administrator or
Integrator authority role". It limits "Administrator" to Home Assistant's native administrator flag.
It separates configuration ownership from change authority, which Operational Trust evaluates per
mutation (DL-76). And it names DL-71's Role/Authority Class ("a household-configured Role") as the
accepted way to express "a more capable or trusted configuration role".

### 28.2 Why an amendment is needed

The Owner's Steward is close to DL-109's own route, but it differs in three ways that should not be
read in silently:

1. it is bound to an **authenticated Home Assistant User**, not to a Person or an audience Role;
2. it is **granted and revoked only by a Home Assistant administrator**, not configured by the household
   generally;
3. it **gates a named set of BehavesWell-owned commissioning operations**, which DL-71 Roles, defined
   for audience specification, do not do.

### 28.3 Proposed amendment text

> **DL-109 amendment (proposed, Issue #226).** DL-109 stands, with one clarification of its refinement
> (3). The *more capable or trusted configuration role* it permits may take one concrete form, the
> **BehavesWell Steward**: an explicit, revocable delegation of authority over approved,
> BehavesWell-owned commissioning operations. It is granted to a stable Home Assistant User ID only by
> a native Home Assistant administrator, recorded as a DL-56-shaped record (grantor, grantee User,
> scope, granted and effective time, version), and never inferred from a Person, a Role, household
> membership, or recognition. It is not a tier. It confers no Home Assistant administrator capability,
> and it never lets BehavesWell perform a native administrator operation on a non-administrator's
> behalf (DL-149, DL-166). Each Steward-requested mutation is still evaluated under DL-76's Action-Risk
> Class and Confirmation Strength and under the ceiling rule. Steward status is a precondition, never a
> bypass. Three concepts stay distinct and are never collapsed:
>
> - **household responsibility**: who the household is and who is cared for (DL-71 Roles, DL-33);
> - **authenticated configuration authority**: who may request a BehavesWell configuration change
>   (the native administrator, or a Steward, within the declared operations);
> - **operational authorization**: whether a specific request is permitted now (Operational Trust,
>   DL-76).
>
> **Household Member** is a household responsibility (a Resident Person classification), not a
> configuration authority. **Guest** remains DL-71's fallback Person, or a Known Non-Resident Person,
> with or without a User. A Guest User gains no configuration authority from having a User.
> "Administrator" continues to mean only the native flag.

### 28.4 Consequences to confirm

- **Naming.** *Steward* collides with **Stewardship** (DL-57 Delegated Access Grants) and with the
  product term *Home Steward* (DL-131). The Owner should confirm the name, or choose another such as
  *BehavesWell Steward* everywhere, never shortened.
- **Grant record placement.** A Storage-helper record under DL-151 is a persistence change.
- **Audit.** Grant, revoke, and every Steward mutation need a change record.
- **DL-57 is unaffected.** A Steward has no authority over another Person's Stewardship content.
- **Until accepted and implemented**, every BehavesWell write stays administrator-only (DL-166 §5,
  DL-167 §3).

---

## 29. Native administrator boundaries and Steward operations (P-04)

**Administrator-required** (native Home Assistant restriction, verified at Core 2026.11.0, or an
Owner-designated governance operation). Recorded in DL-167 §3:

| Operation | Basis |
|---|---|
| Create Areas (and Floors) | Area and Floor registry create is `require_admin` |
| Create or edit native People | `person/create`, `person/update`, `person/delete` are always `require_admin` |
| Create or manage Users; change administrator status | Native User administration is administrator-only |
| Install or configure integrations; manage provider credentials | Every config and options flow is administrator-only |
| Change native Area temperature and humidity sources | Area registry update is `require_admin` (DL-157) |
| Grant or revoke Steward | Owner designation (P-03); a governance operation |

**Steward-intended** (BehavesWell-owned data only, **contingent on the §28 amendment**): edit
vocabulary; associate resources with Places; change Room Interaction defaults; configure environmental
relationships; configure windows; associate Assets; merge and unmerge Places; manage authorized Person
extensions; classify a Person as Resident or Guest.

Two caveats are recorded, not decided:

- **Merge and unmerge** today write Config Entry subentries. The native subentry endpoints are
  administrator-only, so a Steward path needs a BehavesWell service that performs the same governed
  operation under its own declaration. A Steward could never use the native integration page.
- **Choosing a temperature or humidity Primary Authority** that is a native Area slot remains an
  administrator write. A Steward may propose it.

In every case native permissions and Operational Trust apply, nothing bypasses them, the interface
shows only what the user is authorized to do, and the backend enforces it.

---

## 30. Window record and compass commissioning (P-05)

### 30.1 Window record (direction recorded in DL-167 §4)

A window belongs to a Place and records:

- a facing azimuth in degrees from **true** north, which is authoritative, with how it was obtained
  (method, magnetic or true reference, and any correction applied);
- a compass direction derived from the azimuth, never stored as a separate authority;
- optional covers;
- the information needed for later solar geometry (P-06).

Home Assistant's configured location is the only geographic source. Asset Intelligence windows record
only a direction name (Production: northeast, southeast, southwest; HA-DEV: E, east, northeast, west).
Adoption proposes the direction name's nominal azimuth as an **unverified** value for the household
to measure and confirm. Its `exposure` value is not carried forward as evidence, because Asset
Intelligence never used it (§25.6).

### 30.2 Compass findings

| Question | Finding | Source |
|---|---|---|
| Does a web page's compass give true north? | **Not guaranteed.** The W3C DeviceOrientation specification leaves the north reference to the implementation. The W3C Devices and Sensors group describes `deviceorientationabsolute` as relative to magnetic north | W3C DeviceOrientation Event specification; W3C Devices and Sensors material |
| Safari on iOS | `webkitCompassHeading` is reported as a magnetic heading. Permission needs `DeviceOrientationEvent.requestPermission()` from a user gesture, in a secure context | W3C specification (permission and secure context); caniuse data (secondary source for the magnetic reference) |
| Interference | Magnetometer readings are disturbed by nearby metal and electronics, such as window frames, appliances, and speakers | Chrome developer documentation on device orientation |
| Vendor true-north settings | Apple documents a *Use True North* setting for the Apple Watch Compass app. The iPhone Compass app's equivalent was **not verified** here | Apple support documentation |
| Declination in Home Assistant | Home Assistant has no magnetic-declination source. A correction would need a geomagnetic model such as the World Magnetic Model, which HTBW does not have and must not invent | Core source; DL-30 |

**Conclusion.** A phone compass reading is magnetic unless a verified true-north setting is used, and
it is never more accurate than its surroundings allow. **No phone-compass commissioning method is
verified yet.**

### 30.3 Proposed commissioning method (for Owner field verification, not accepted)

1. Enter the azimuth manually. This is the baseline, and works with any source the household trusts,
   such as a compass app with a verified true-north setting, or a measurement from a map.
2. If a phone compass is used, hold it flat with its top edge pointing straight out through the window,
   at right angles to the glass and clear of metal frames. Take at least two readings, and re-measure if
   they differ by more than about 10°.
3. Record whether the reading was true or magnetic. A magnetic reading needs a declination correction
   for the home location, whose source is an **Owner decision**.
4. Show the derived compass direction for the household to confirm.

**Acceptance evidence:** the Owner measures at least one Reference Home window by two methods, such as a
phone compass with true north set and a map, and confirms that the results agree within the stated
tolerance.

---

## 31. Reference Home solar helpers (P-06)

### 31.1 The six helper definitions (Production, read-only)

Each template reads `state_attr('sun.sun', 'azimuth')` and `state_attr('sun.sun', 'elevation')` with
`float(0)`, and turns on when every condition holds. All six are in the Data Closet Area.

| Template title (entity name) | Elevation | Azimuth | Limits |
|---|---|---|---|
| Sun in SE Window (*Sun in SE Upper Windows*) | ≥ 6° | 70° – 209° | 3 |
| Sun in SE Lower Window | ≥ 30° | 147° – 209° | 3 |
| Sun in NE Window | > 10° | 40° – 125° | 3 |
| Sun in SW High Window | > 3° | 152° – 290° | 3 |
| Sun in SW Low Window (*… Piano Window*) | > 4.19° and < 24° | 220° – 290° | 4 |
| Sun in SW Low Window - Den Corner | > 4.19° and < 24° | 220° – 290° | 4 |

**Observations, not decisions:**

- the limits are literal constants in each template. No `input_number` helper holds them (none of
  Production's 54 `input_number` helpers is a solar one);
- no template has hysteresis or a delay. Debouncing happens in the automations;
- the SW Low upper limit of 24° is the only overhang cut-off. The automation descriptions say the sun
  has "dropped below the 30' overhang";
- SW Low and Den Corner are identical, so one geometry serves two outcomes;
- **the meaning of "eight thresholds" is not established by this evidence.** The templates use 3 or 4
  limits each (20 in total). A reading such as four limits (azimuth start and end, minimum and maximum
  elevation) for each of two states is plausible, but it is not evidenced and is not adopted. **The
  Owner is asked to state what the eight thresholds are.**

### 31.2 Outcomes the automations deliver (to keep)

Fourteen shade automations combine a helper, a room light sensor, weather, and timing:

- **Close:** the helper is on; the room's light sensor exceeds a room-specific threshold (900, 1200,
  700, 800, 300, or 280 lux) for about a minute; the AccuWeather condition is sunny or partly cloudy.
  Some close actions use a cover, and some use a PowerView scene.
- **Open:** the helper turns off, the light falls below a lower threshold (180 or 350 lux) for about two
  minutes, or the weather turns cloudy or rainy.
- The upper and lower lux thresholds are hysteresis, which is evidence for OD-98 (#220).

These are the outcomes to preserve: geometric eligibility, confirmation by observed light, weather
gating, hysteresis, and a per-window or per-group cover action. They are not a target mechanism.
Recreating these helpers manually is excluded (DL-166 §6). The geometry model (G1 – G4 in §11) needs
**Owner acceptance** before anything is finalized.

---

## 32. Environmental lighting baseline requirements (P-07) — proposal

| Area | Requirement (proposed) |
|---|---|
| Required sensors | One indoor illuminance Primary Authority per Place with windows. An outdoor reference: the Reference Home has an Ecowitt solar-radiation or lux sensor. Cover position where covers exist |
| Measurement context | Cover position, known artificial lighting state, sun azimuth and elevation, and which window group is geometrically eligible at the time |
| Weather evidence | The current condition from the weather entity, and outdoor irradiance where available. Forecast irradiance is context only, never an observation |
| Conditions | Clear-sky baselines at several sun positions, and an overcast baseline. Seasonal re-checks, because the sun's path changes |
| Limitations | Sensor placement and orientation, saturation in direct sun, reflections, and occupants moving covers. A baseline is per Place and per sensor, never transferable |
| Acceptance evidence | Paired observations where predicted exposure matches a measured indoor rise, confirmed by the household. Calculated, predicted, observed, and validated values stay separate (DL-166 §6) |

The Reference Home's per-room lux thresholds (§31.2) are evidence for the baseline, not defaults.

---

## 33. Window Stewardship modes (P-08)

The Owner's modes are household-facing names for the existing autonomy levels. **No competing model is
created** (DL-167 §5).

| Owner mode | Operational Trust level | Meaning |
|---|---|---|
| **Observe** (default) | Explicit | BehavesWell reports exposure and takes no initiative. Covers move only on direct instruction |
| **Recommend** | Assisted | BehavesWell proposes a cover action and acts only on confirmation |
| **Authorized Automation** | Autonomous | BehavesWell acts within accepted policy, under the ceiling rule |

Moving to Authorized Automation grants an autonomy permission. It is accepted explicitly (DL-123,
*learned suggestion versus autonomous policy*) and never enabled by commissioning (DL-166 §7). Manual
override and hysteresis remain OD-98's (#220).

---

## 34. Merged Place removal path (P-09)

| Question | Finding (Core 2026.11.0, frontend `dev`) |
|---|---|
| **A.** Can the native delete be removed or restricted? | **No supported mechanism.** The frontend subentry row always renders Delete. `supported_subentry_types` declares only `supports_reconfigure`. The WebSocket command is already administrator-only, which is its only restriction |
| **B.** Can the lifecycle preserve configuration before deletion? | **No pre-deletion hook.** `async_remove_subentry` removes the subentry, clears device and entity links, and then notifies update listeners. An integration that still holds the subentry's data in memory can detect the loss **after** it happens. The data is gone from the entry by then |
| **C.** Is a different persistence relationship needed? | Holding Merged Place definitions only in a Storage helper, with the subentry as a projection, would close the gap. It would change DL-162's native representation, so it needs an amendment, not a remediation |
| **D.** Is a residual limitation unavoidable? | **Yes, without persistence.** A deletion while the entry is not loaded (disabled, or failed at setup) runs no BehavesWell code. An in-memory snapshot cannot cover it |

**Smallest supported remediation (recommended, not implemented):**

1. On setup and after every governed change, hold an in-memory snapshot of each Merged Place
   subentry.
2. In the update listener, a Merged Place missing from the entry without a governed unmerge raises a
   **Repairs issue**. Its fix flow restores the subentry through the public `async_add_subentry`,
   using the snapshot data, or completes a governed unmerge distribution. Nothing is restored
   silently. Whether the original subentry ID can be reused, which affects device and entity links,
   needs verification.
3. To close residual D, a **recovery record** in a Storage helper (DL-151), written on every governed
   change. This is a **persistence change and needs Owner approval**. Without it, residual D is
   documented as a known limitation.

**Acceptance tests:**

- delete a Merged Place while the entry is loaded: a Repairs issue appears, and restoring brings back
  identical membership, vocabulary, Room Interaction, and environmental data;
- the same after a restart between the deletion and the repair;
- delete while the entry is disabled, then enable it. With the recovery record, the Place is
  recoverable; without it, the limitation is reported, never hidden;
- delete a member Physical Room's subentry: the Merged Place is marked as needing attention, never
  silently reduced;
- a governed unmerge raises no Repairs issue.

---

## 35. Searchable selector requirements (P-10)

Recorded in DL-167 §6. Home Assistant's selectors are first choice wherever their behaviour fits.
Otherwise there is one small, in-house, accessible, HA-styled combobox, with no framework. It must
provide:

- search across devices, entities, and Labels;
- full keyboard operation following the WAI-ARIA combobox pattern;
- touch operation;
- light and dark themes, using Home Assistant theme variables;
- exclusion of resources already selected;
- filtering to the Place's Area;
- optional filtering by Label;
- a *Show all* control that applies only to its own selector;
- explicit assignments that persist when filters change.

DL-164's finding that native selectors do not meet the full requirement stands. Implementation needs
its own authorization.

---

## 36. Outstanding Owner decisions

*Updated 2026-12-09:* Part III (§39, §50) gives the current status of each item below. Items 1, 3, 5, 7,
and 8 remain open in their revised form. The Owner settled the Steward name (item 1) and the P-09
direction (item 8).

| # | Decision | Section |
|---|---|---|
| 1 | Accept, revise, or reject the proposed DL-109 amendment, including the *Steward* name | §28 |
| 2 | Accept the Steward-intended operation list once §28 is decided | §29 |
| 3 | Approve the Room Interaction default marker (a persistence change) | §26 |
| 4 | Approve the voice-satellite, interface, and remote capability families, and the interface family's eligibility evidence | §26 |
| 5 | Mold index parity: provider indicator, governed formula, or recorded exception | §25.5 |
| 6 | The true-north reference and declination source for compass commissioning; field verification | §30 |
| 7 | The meaning of the eight thresholds, and the solar geometry model | §31 |
| 8 | Merged Place remediation, and whether to approve the recovery record | §34 |
| 9 | Approve the window record persistence | §30.1 |
| 10 | Confirm the wording recorded in DL-167 | ledger |

**Unchanged:** OD-98 (#220), OD-99 (#221), OD-100 (#223); DL-162's residuals; DL-164's *not decided*
items.

---

## 37. Part II validation record

The same manual checks as §24, repeated for the files changed in Part II:

- banners present;
- register entries updated;
- DL-167 consistent across its row, annotation, and Notes;
- no new Open Decision identifier issued;
- relative links resolve (an ad-hoc local check, not a repository process).

The evidence reads in §25 and §31 were read-only, and they wrote nothing to any Home Assistant
instance or to the Asset Intelligence repository.

---

## Part III — Final Owner decision reconciliation (2026-12-09)

The Owner reviewed Parts I and II and gave final direction on P-01 – P-10 and the mold index
("Final Owner Decision Reconciliation", 2026-12-09, baseline `27edfdf`). Part III records the further
evidence that direction required, reconciles each package with the ledger, and prepares what remains
for Owner review. The settled, nonconflicting direction is recorded in the ledger as **DL-168**. The
DL-109 amendment is **prepared, not accepted** (§40). **Nothing in Part III is implemented.** No
application code, persistence, migration, authorization behaviour, Home Assistant entity, or Production
configuration was changed, and nothing was deployed.

New read-only evidence used in Part III:

- the Asset Intelligence mold index code, panel, and stored event history (counts and value ranges only);
- Production's entity, device, Area, and Floor registries;
- Production's shade automations;
- Core's `airq` sensor source;
- air-Q's published description of its index.

---

## 38. Asset Intelligence averaging: four-way classification

The Owner asked for four things to be kept apart. Part II's finding stands, restated precisely:

| Kind | Finding | Evidence |
|---|---|---|
| **Implemented code capability** | Yes. `_aggregate_numeric` computes a mean or median over several sources | §25.2 E1 – E3 |
| **Configured functionality** | No. Every configured signal has exactly one source: 109 on Production, 77 on HA-DEV, 0 with several | §25.2 E7, E8 |
| **Observed runtime behaviour** | **Not observed directly.** Runtime values were not sampled. Code and configuration together mean a one-source "mean" returns that source unchanged | §25.2 E1, E7, E8 |
| **Proposed future functionality** | None. DL-62 removes same-purpose aggregation from the ordinary path. Any narrow future need uses Home Assistant's Min/Max helper | DL-62 |

Averaging is therefore **not an active Asset Intelligence household behaviour**, and no BehavesWell
document may describe it as one. The dormant code is left in Asset Intelligence untouched. No
replacement aggregation model is proposed. A repository-wide search found no other document that
describes Asset Intelligence averaging as active.

The body of #222, which predates this investigation, still lists `aggregation` as *Active* in three
rows. It is corrected by comment rather than rewritten (§49).

---

## 39. Ledger reconciliation, P-01 – P-10

Status values: **Recorded (DL-167/DL-168)** means settled, nonconflicting direction is recorded.
**Approved in principle** means the direction is recorded, but its exact design needs review.
**Amendment prepared** means an accepted decision must change and awaits Owner acceptance.
**Open** means an Owner decision or evidence is still needed. "Current implementation" describes the
HTBW code at `27edfdf`.

| Package | Existing governing decision | Owner direction | Required amendment | Current implementation | Remaining unknowns | Implementation dependency | Verification required | Acceptance status |
|---|---|---|---|---|---|---|---|---|
| **P-01** Room Interaction defaults | Roles spec §4.1, §5; DL-88, DL-90; DL-166 §3; DL-167 §1 | Approved. Devices & Capabilities is the only commissioning interface; Room Interaction derives candidates and never commissions; a confirmed default is durable; the Den's three bindings are preserved | None. §4.1's "no preferred-endpoint semantics" is narrowed once the §41 change is accepted | Participation records only; no default marker; candidates from domain lists (`subjects.py`) | The §41 schema review; capability families for voice satellite, interface, and remote | Accept §41, then the capability families | Den regression; default durability; no auto-activation | **Recorded** (DL-167 §1, DL-168 §1); schema **Open** |
| **P-02** Environmental sources | DL-60, DL-62, DL-157, DL-163; DL-167 §2 | Approved. One shared relationship (now including future Continuity); one Primary Authority per signal; native Area temperature and humidity; Asset Intelligence single-source selection reconciled; supporting relationships need governed classification; derived values distinct; no automatic averaging | None | Vocabulary groups only; no Primary Authority step | Mold index (§43) | Primary Authority step in the card | Asset Intelligence single sources adopted as *proposed* Primaries | **Recorded** (DL-167 §2, DL-168 §2) |
| **P-03** Security classifications | DL-109, DL-71, DL-33, DL-57, DL-76, DL-131 | Proceed with a formal amendment; name *BehavesWell Steward*; three concepts kept distinct; Administrator, Steward, Household Member, Guest | **Yes** (§40). Supersedes part of DL-109 | Every write `require_admin` | Exact amendment acceptance; grant record placement | Amendment acceptance, then #225 and a new authorization implementation item | Authorization tests per operation (§19) | **Amendment prepared**; the name and three-concept separation are **Recorded** (DL-168 §3) |
| **P-04** Operation authorization | DL-149, DL-157, DL-166 §5, DL-167 §3; review §19 | Approved in principle. Administrator list; Steward-eligible list; UI examples; security tagging fields | Steward-eligible operations depend on §40 | Every write administrator-only | The Steward merge/unmerge service path (§29) | §40 acceptance | Backend refusal tests for each role | Administrator list **Recorded** (DL-167 §3); matrix **Approved in principle** (DL-168 §4) |
| **P-05** Windows | DL-60, DL-125, DL-166 §6, DL-167 §4 | Approved in principle. Window field set; uncovered windows supported; home location reused; compass unverified; storage subject to contract review | None | No window record | Window persistence; the compass reference and declination source (§46) | Contract review of the window record | Field measurement by two methods | **Approved in principle** (DL-168 §5) |
| **P-06** Solar exposure | DL-61, DL-62, DL-166 §6 | Direction approved; Core owns configuration, groups, calculation, calibration, and window-to-cover relationships; native entities where appropriate; helpers kept as historical evidence; geometry unresolved | None | None | Geometry; the eight thresholds (§44) | Owner acceptance of the §44 model | §44 falsification tests | Direction **Recorded** (DL-168 §6); geometry **Open** |
| **P-07** Lighting baseline | Truth, Room Configuration | Approved for further design and evidence gathering; four candidate conditions | None | None | The baseline design (§45) | P-05, P-06 | §45 evidence | **Approved for design** (DL-168 §7) |
| **P-08** Window Stewardship | Operational Trust autonomy model; DL-123; DL-167 §5; OD-98 | Approved in principle; candidate future inputs; no silent automation | None | None | Movement policy; OD-98 | P-06, P-07, OD-98 | Mode tests; no silent enablement | **Recorded** (DL-167 §5, DL-168 §8) |
| **P-09** Merged Place deletion | DL-162; DL-166 §4; DL-151 | Lossless unmerge is mandatory; Repairs alone is insufficient; investigate a durable recovery record; no silent recreation | None to DL-162 if the record is a recovery copy, not the authority | No protection | Record placement and shape (§47) | Owner acceptance of §47 | §47 tests | Direction **Recorded** (DL-168 §9); design **Open** |
| **P-10** Selectors | DL-164; `ui-patterns.md` §34; DL-167 §6 | Approved. One reusable component; no framework; no npm for selectors; existing eligibility and persistence behaviour preserved | None | Plain HTML selectors | None of substance | Implementation authorization | §48 requirement tests | **Recorded** (DL-167 §6, DL-168 §10) |

---

## 40. DL-109 amendment (P-03) — exact text prepared for Owner acceptance

> **Accepted as written, 2026-12-09: DL-169 §1.** The text below is unchanged.

### 40.1 The restrictions it supersedes

DL-109 (#193) stands except in three exact respects:

| DL-109 text | Effect of the amendment |
|---|---|
| Rejected: "A four-tier (or any independent) configuration-authority model" | **Narrowed.** Exactly one bounded, delegated configuration authority, the BehavesWell Steward, is permitted. Any other configuration-authority role or tier remains rejected. The Steward is not independent: an administrator grants it, and Operational Trust evaluates each of its mutations |
| Rejected: "an invented Administrator or Integrator authority role" | **Narrowed.** The BehavesWell Steward is permitted. "Administrator" still means only the native flag, and "Integrator" remains rejected |
| Refinement (3): a more capable or trusted configuration role uses "DL-71's Role/Authority Class … never a newly invented Administrator or Integrator construct" | **Superseded for configuration authority.** The Steward is bound to an authenticated Home Assistant User, not to a DL-71 Role. DL-71 Roles keep their audience-specification meaning and confer no configuration authority |

Everything else in DL-109 is unchanged, including that ownership and change authority are distinct,
that technical setup is not household acceptance, and that acceptance records use the DL-56 shape.

### 40.2 Amendment text

> **DL-109 amendment (prepared 2026-12-09, Issue #226; for Owner acceptance).** **Bounded BehavesWell
> commissioning delegation.**
>
> **1. Three concepts are never collapsed:**
>
> - **household responsibility**: who belongs to and is cared for in the household (DL-33, DL-71);
> - **authenticated configuration authority**: who may request a change to BehavesWell-owned
>   configuration;
> - **operational authorization**: whether a specific request is permitted now (Operational Trust,
>   DL-76, DL-40).
>
> **2. Effective classifications:**
>
> - **Administrator**: authority derives solely from Home Assistant's authenticated administrator flag.
> - **BehavesWell Steward**: an explicit, revocable grant to one authenticated Home Assistant User ID,
>   made or revoked only by an Administrator. It is recorded with grantor, grantee User, scope, granted
>   and effective time, revocation time, and version (the DL-56 record shape). Its authority is limited
>   to the approved BehavesWell-owned commissioning operations listed in the operation matrix. It never
>   includes any operation Home Assistant restricts to administrators, and BehavesWell never performs
>   such an operation for a Steward (DL-149, DL-166 §5).
> - **Household Member**: baseline authenticated household participation. No configuration authority.
> - **Guest**: restricted participation under household policy, as DL-71's Guest fallback Person or a
>   Known Non-Resident Person, with or without a User. A Guest's User confers no configuration
>   authority. A known Guest and an unknown identity remain distinct (DL-33).
>
> **3. Never inferred.** Person recognition, a DL-71 Role, Resident status, a voiceprint, or a
> Person–User link never grants Steward or Administrator authority.
>
> **4. Precondition, never bypass.** Steward status only makes a caller eligible to request an approved
> operation. Each request is still evaluated under DL-76 and the ceiling rule, and enforced in the
> backend. Hiding a control is never the enforcement.
>
> **5. Supersession.** This amendment narrows DL-109's rejection of "any independent
> configuration-authority model" and of "an invented Administrator or Integrator authority role" to
> permit only the BehavesWell Steward, and supersedes refinement (3) for configuration authority. All
> other DL-109 text stands. DL-57 is unaffected: a Steward gains no authority over another Person's
> Stewardship content.

### 40.3 Consequences on acceptance

- a Part 3 supersession row for the narrowed DL-109 text;
- a glossary entry for *BehavesWell Steward*, always written in full to avoid confusion with
  Stewardship (DL-57) and *Home Steward* (DL-131), which the Owner chose to accept;
- the grant record's placement, a persistence change;
- `operational-trust.md` and the §19 standard gaining the Steward value;
- implementation sequenced after acceptance (§50).

---

## 41. Room Interaction default persistence — smallest compatible change (P-01)

> **Approved and implemented, 2026-12-09: DL-169 §4 and §52.** The optional `MINOR_VERSION` bump was not
> needed: the key is optional and read-compatible. Removal keeps the record as `not_selected`.

**Existing contract.** Room Interaction assignments are atomic `RoomInteractionFunctionAssignment`
records (roles spec §4.1), stored in the Room subentry. `from_dict` reads named keys only. The
participation states are `participating`, `not_selected`, and the third existing state. Config entry
schema: `VERSION 2`, `MINOR_VERSION 1`.

**Proposal (for schema review; not implemented):**

1. **One optional record key, `is_default`** (boolean). It is written `true` on at most one
   participating record per Room and function, and it is absent or `false` everywhere else. It needs no
   new collection and no list-valued field, so §4.1's atomic-record rule holds.
2. **Reading:**
   - a record with `is_default: true` is the confirmed default;
   - if no record is marked and exactly one participating record exists, that record is the confirmed
     default (the legacy rule, which covers the Den);
   - if no record is marked and several participating records exist, the function shows *Needs
     attention* and the default is never guessed.
3. **Writing.** Saving the Place writes `is_default: true` for the confirmed default, including a sole
   proposed default. This makes the default durable before a second candidate can appear.
4. **Invariants:**
   - adding a participating record never moves the marker;
   - an unavailable default keeps its marker and shows *Needs attention*;
   - removing the default, or making it non-participating, clears the marker and requires a governed
     replacement, with no automatic promotion;
   - the marker is valid only on a participating record.
5. **Compatibility:**
   - **No migration.** Existing data has no marker, and the legacy rule reads it unchanged.
   - Optionally, `MINOR_VERSION` goes from 1 to 2 with a no-op migration, to make the schema change
     traceable.
   - A downgrade reads the records and ignores the key. A later save by older code drops the key, and
     the legacy rule then applies.
6. **Tests:**
   - the Den's three bindings read as confirmed defaults with identifiers unchanged;
   - one candidate, saved, is durable after a second candidate is added;
   - several legacy records show *Needs attention*;
   - an unavailable default is preserved;
   - removing the default clears the marker without auto-promotion;
   - discovery alone writes nothing.

**Rejected alternative.** A per-Room map `{function: reference}` would duplicate the reference held in
the records and could drift from them.

---

## 42. Environmental Primary Authority conclusion (P-02)

- **One Primary Authority per signal per Place** (DL-62).
- **Temperature and humidity** use the native Area slots where configured (DL-157). Writing a slot is an
  administrator operation; a Steward may propose one.
- **Other signals** adopt Asset Intelligence's single configured source as a *proposed* Primary
  Authority, which the household accepts or skips (DL-52, DL-167 §2).
- **Supporting observations** exist only by explicit *Secondary/Corroborating* classification, never
  because a sensor shares the Area. **Explicit Exclusion** is also available.
- **Derived measurements** stay Formula-Derived Facts, distinct from Primary Authorities. Dew point is
  governed this way; the mold index is not (§43).
- **No automatic averaging.**
- **One commissioned relationship** serves vocabulary, environmental status, Room questions,
  Stewardship evidence, and future Continuity.

---

## 43. Mold index investigation

### 43.1 Findings

| # | Question | Finding | Evidence |
|---|---|---|---|
| 1 | Exact formula | A step score from 0 to 100. **Relative humidity:** below 55% adds 0; 55 – 60% adds 20; 60 – 65% adds 40; 65 – 70% adds 60; 70 – 75% adds 80; 75% or more adds 100. **Temperature:** 80°F or more adds 15; 72°F or more adds 10; 65°F or more adds 5. **Dew point:** 65°F or more adds 10; 60°F or more adds 5. The total is capped at 100. Without relative humidity there is no result | `environment.py` `_calculate_mold_index` |
| 2 | Inputs | The room's temperature (°F) and relative humidity Primary sources, and dew point (configured, or derived with the Magnus formula). Current values only, with no time history | `environment.py` `get_room_environment` |
| 3 | Source of the formula | **None cited.** The docstring calls it a "simple preservation-oriented mold risk index … intentionally a derived environmental indicator, not a diagnosis". It predates the repository restructuring (`dcb07ab`, 2026-06-27), with no earlier provenance | Code and Git history |
| 4 | Scientific or technical basis | **None established.** The bands are not traced to any published model. Growth models in the literature use humidity *duration* and material susceptibility; this formula uses neither. That comparison is general, and no specific model was reviewed here | Code; air-Q's description of its own approach (§43.2) |
| 5 | UI presentation | A raw number labelled *Mold Index*, with no unit, scale, polarity, or derived-versus-sourced marker. Coverage counts appear under *Biological* | `panel_v5.js` (environment card; room metrics) |
| 6 | Household behaviour | An Asset can set a maximum, and a value above it records a violation and a **high-severity** advisory: "Address mold risk conditions immediately". Production has one Asset with a maximum of **100**. The value is capped at 100 and the test is "greater than", so **it can never fire**. On HA-DEV, one of three Assets has a maximum, also 100 | `evaluation.py` `_evaluate_biological`; `advisory.py`; stored data (counts only) |
| 7 | Kind of result | A **heuristic risk indicator**, not a measured or formula-governed derived fact | Findings 1 – 4 |
| 8 | Validation against independent evidence | **None found.** There are no tests, no documentation, and no comparison with inspections or provider indices | Repository search |

### 43.2 Scale conflict (new finding)

The five Production rooms with a *configured* mold source use air-Q sensors from Home Assistant's Core
`airq` integration (`translation_key: mold`, unit `%`, no device class). air-Q describes its index as a
**mold-free index**: "A high value indicates low risk, a low value warns of elevated mold risk". It is
derived from humidity and temperature over time.

Asset Intelligence's own formula runs **the other way**: 100 is the highest risk. Both are stored in
the same `mold_index` field, and Asset Intelligence's advisory treats a high value as danger.

On Production, the piano's room history holds 199 recorded values, every one **100** (air-Q: low risk),
while recorded humidity ranged from 46% to 50%, where Asset Intelligence's own formula would give 0.
The only thing stopping a false high-severity advisory is the unreachable maximum of 100.

### 43.3 Recommendation (Owner decision)

1. **Rooms with a provider index** (air-Q): adopt it as a DL-62 **Provider-Derived Environmental
   Indicator** with its native meaning, *mold-free index, higher is better*. Never relabel it as a
   risk score.
2. **Rooms using the Asset Intelligence formula** (13 Production rooms): **retain it, but mark it
   unsupported pending review.** It would be shown as a *humidity-based mold risk heuristic
   (unvalidated)* and kept visibly separate from provider indices. It would never drive a high-severity
   advisory or a Stewardship obligation until a verified model is governed. This preserves the outcome
   without promoting it to authority.
3. **Never combine the two scales** in one field, comparison, or threshold.
4. Governing a verified formula, or replacing it with a better-supported model, is a separate future
   decision that needs a cited model and validation evidence. None is proposed now.

No change is implemented, and the Asset Intelligence code is untouched.

---

## 44. Solar-helper geometry findings and a falsifiable model (P-06)

### 44.1 Window groups, Floors, and outcomes (Production, read-only)

Floors come from the native Floor registry: *First Floor* has level 0 and *Second Floor* level 2.

| Helper | Floor and Place it serves | Covers or scenes | Light confirmation (close / open) |
|---|---|---|---|
| SE (*SE Upper Windows*): elevation ≥ 6°, azimuth 70° – 209° | Second Floor living and dining rooms | PowerView scenes `seuc` / `seuo` | `sensor.se_window_brightness` > 900 (and > 150 when partly cloudy) / < 350 |
| SE Lower: ≥ 30°, 147° – 209° | First Floor Den, shade 1 (closing also accepts SE Upper) | `cover.den_shade_1` | Den > 700 / < 180 |
| NE: > 10°, 40° – 125° | Second Floor landing and primary hallway; **and** the First Floor hallway and stairway | Scenes `neuc`/`neuo` and `nedc`/`nedo` | Living room > 1200 / < 350; Den > 700 / < 180 |
| SW High: > 3°, 152° – 290° | Second Floor kitchen and guest room | Scenes `swuc` / `swuo` | Kitchen > 800 / < 350 |
| SW Low: > 4.19° and < 24°, 220° – 290° | First Floor piano shade | `cover.piano_shade` | Piano room > 280 / weather only |
| SW Low – Den Corner: as SW Low | First Floor Den corner, shade 2, which closes on **SE Lower or SW Low** | `cover.den_shade_2` | Den > 300 when partly cloudy / weather |

Every automation also requires the sun to be up, gates on the weather, and waits at least **1,200 s
between runs** (a minimum movement interval).

### 44.2 Proposed model (falsifiable; not accepted)

A **window group** *g* has:

- a facade normal θ_g;
- an unobstructed azimuth sector [a1, a2], within θ_g ± 90°;
- a minimum elevation e_min, the horizon or obstruction cut-off;
- optionally, an overhang cut-off profile angle α.

The sun is on the glass when the azimuth is within the sector, the elevation exceeds e_min, and either
there is no overhang or the profile angle atan(tan(el) / cos(az − θ_g)) is below α.

How the evidence maps onto the model:

- **Azimuth boundaries** are the edges of each sector.
- **Elevation boundaries** are e_min: 3° – 10° on the Second Floor, but 30° for SE Lower on the First
  Floor, consistent with a lower-floor obstruction.
- **Overhang effect.** The SW Low upper limit of 24° is the only overhang cut-off, matching the
  automation text "dropped below the 30' overhang". Whether "30'" means feet, inches, or degrees is
  **unknown**.
- **Floor differences.** First Floor groups have narrower sectors and higher or capped elevations.
- **Group relationships.** The Den corner shade is served by two groups (SE Lower and SW Low), which
  suggests corner glazing across two facades. The First Floor NE shades reuse the Second Floor NE
  geometry: there is no First Floor NE group.

**Falsification tests.** The model is wrong if any of these fails:

| # | Prediction | How to test |
|---|---|---|
| F1 | If the facades are orthogonal and each sector lies within its facade's half-plane, the **SE facade normal is between 125° and 152°**, so SW is 215° – 242° and NE is 35° – 62°. The Asset Intelligence window directions (southeast, southwest, northeast) agree | Measure one facade normal by map or with a verified compass (§46) |
| F2 | A plain elevation limit misstates overhang shading away from the normal. With θ_SW about 229.5° and α = 24°, the overhang already shades the glass above about 21° at an azimuth of 260° and about 12° at 290°, so SW Low turns on while the glass is shaded | Recorder history: piano room light should stay low when SW Low is on late in the day at an azimuth above ~270° |
| F3 | SE Lower's 30° minimum is an obstruction. On clear days, Den light rises only after the elevation passes about 30° within 147° – 209° | Recorder history, Den light sensor against sun elevation |
| F4 | The First Floor NE shades receive sun later than the Second Floor NE geometry predicts | Den light against the NE helper's on time |

The tests use recorder history, and **none has been run**. The θ values above are constraints, not
measurements.

### 44.3 The eight thresholds

There are 20 limits across six helpers, with 3 or 4 each; no helper has eight. Two candidate readings
are recorded, and **neither is adopted**:

- (a) four limits (azimuth start and end, minimum and maximum elevation) for each of two floors per
  facade, which is the model's per-group parameter set;
- (b) four limits, each with separate on and off values for hysteresis. **No template has
  hysteresis**, so the evidence does not support (b).

**The Owner is asked which, if either, is meant.**

---

## 45. Environmental lighting baseline (P-07) — design for evidence gathering

**Candidate calibration conditions** (Owner-proposed, not accepted):

- C1: lights off, shade closed;
- C2: lights on, shade closed;
- C3: lights off, shade open, sun in the exposure region;
- C4: lights off, shade open, cloudy.

| Item | Requirement |
|---|---|
| Required sensors | The Place's illuminance Primary Authority; cover position; the lighting state of the Place's Lighting group; an outdoor reference where available (irradiance or lux) |
| Measurement context | Window group; cover position; lighting state; the sensor's position relative to the window |
| Solar conditions | Sun azimuth and elevation; whether the window group's model (§44) predicts sun on the glass |
| Weather evidence | The weather entity's condition and outdoor irradiance at the observation time. A forecast is context only |
| Cover state | The reported position, and whether it was confirmed by movement or only assumed |
| Lighting state | The on/off state and brightness of every light affecting the sensor |
| Observation timestamps | The start and end of each condition, with at least a short settled period before the reading |
| Evidence quality | Sensor freshness and availability (DL-59), repeatability across days, and the number of observations per condition |
| Calibration limitations | Placement, saturation, reflections, season, people moving covers |

**Qualification rule.** One illuminance sensor measures light at one point. Whole-room glare or
brightness is never inferred from it without qualification naming that sensor and its position.

---

## 46. Window commissioning status (P-05)

**Fields (approved in principle):**

- name;
- Place;
- Floor;
- facing azimuth (authoritative), with its method and reference;
- derived compass direction;
- optional associated cover or covers;
- exposure characteristics (the window group of §44);
- calibration status (*uncalibrated*, *calculated*, *observed*, *household-validated*, kept distinct
  under DL-166 §6).

**Reconciliation with DL-125.** Floor is read from the Place's native Area Floor and is not stored on
the window, because DL-125 makes Floor a native construct that HTBW references. A window whose Floor
differs from its Place's is an open question.

**Other rules:**

- windows without covers are supported;
- Home Assistant's configured location is used, with no per-window coordinates;
- a window belongs to a member Room, and Merged Places inherit it (DL-159);
- **compass:** the phone-compass method is unverified, and no phone heading is treated as true north.
  The provisional method is manual azimuth entry (§30.3), with its reference recorded. Commissioning
  instructions stay provisional until the method is validated;
- the persistence structure is subject to contract review, and nothing is implemented.

---

## 47. Merged Place deletion recovery proposal (P-09)

**The requirement stands: lossless unmerge.** A Repairs issue alone is not enough, because it cannot
preserve data that is gone (Owner direction, 2026-12-09).

**The durable recovery record** is a copy of each Merged Place written on **every governed change**, so
it already exists before any unsupported deletion. It holds:

- the subentry ID, unique ID, and title;
- membership (member Room subentry IDs and Area IDs);
- the Merged Place's configuration (vocabulary, Room Interaction, environmental relationships, and
  window references);
- a schema version;
- a write time;
- a reference to the governed change that produced it.

It is a **recovery copy, never the authority**: the subentry remains authoritative (DL-162), and the
record is never read for ordinary behaviour.

| Capability | Mechanism |
|---|---|
| **Detection** | At setup and in the update listener, a record whose subentry no longer exists, with no governed unmerge, is an unsupported deletion. This covers deletions made while the entry was disabled or not loaded |
| **Preservation** | The record survives subentry deletion |
| **Explanation** | A Repairs issue names the Place and its members and says how it was removed |
| **Guided recovery** | The Repairs fix flow offers **Restore**, which re-adds the subentry through the public `async_add_subentry` from the record, or **Complete removal**, which runs the governed unmerge distribution to the member Rooms. **Nothing is recreated without the household's choice** |
| **Verification** | After restoring, the subentry's data is compared with the record. The issue clears only on a match. Device and entity links are re-checked |
| **Auditability** | A Change Record each for detection, the household's choice, and the outcome |

**Placement options (Owner decision; persistence change):**

- (a) Config Entry options, which survive subentry deletion and add no new file;
- (b) a Storage helper (`.storage`), following the DL-151 pattern.

Option (b) keeps entry options for policy, as DL-151 intends, and is recommended.

**To verify before implementation:** whether a restored subentry can reuse its original subentry ID.
`ConfigSubentry` accepts one, but reuse after deletion is not documented as supported.

**Acceptance tests:**

- deleted while loaded;
- deleted, then restarted before repair;
- deleted while the entry is disabled, then enabled;
- a member Room's subentry deleted;
- a governed unmerge raises no issue;
- Restore is lossless (field by field);
- Complete removal distributes as an unmerge would;
- no restore happens without a household choice.

---

## 48. Searchable selector requirements (P-10)

The approved requirements:

- one bounded, accessible, Home Assistant-styled searchable control, reused for devices, entities, and
  Labels, where native frontend pickers are not supported for custom panels;
- search;
- keyboard navigation (WAI-ARIA combobox);
- touch;
- light and dark themes through Home Assistant theme variables;
- exclusion of already-selected resources;
- Area filtering;
- optional Label filtering;
- a *Show all* scoped to its own selector;
- explicit assignments that persist across filtering;
- no new frontend framework, and no npm introduced for selectors;
- existing eligibility (DL-163, DL-165) and assignment persistence preserved;
- not implemented in this assignment.

---

## 49. GitHub issue impact review

| Issue | Impact | Action |
|---|---|---|
| **#226** | P-01, P-09, P-10, and the Slice 2 remediation stay here. No closure: Slice 2 is not accepted | Progress checkpoint |
| **#222** Asset absorption | Its body lists `aggregation` as *Active* (three rows). The correction: an implemented, unconfigured capability. Mold-index scale conflict (§43). Window `exposure` is unused (§25.6). Acceptance criteria need refining: the mold outcome is preserved as a labelled heuristic or provider indicator, and averaging is not a parity item | Comment; criteria refinement recommended to the Owner |
| **#225** Person setup and consent | Depends on §40 for any Steward-related setup. Native Person and User operations stay administrator-only | Comment |
| **#220** OD-98 | Evidence: automation hysteresis, the 1,200 s minimum interval, and weather gating (§44.1). The mold scale conflict affects risk evaluation | Comment |
| **#158** refinement register | No change | None |
| **#223**, **#221**, **#219** | Unaffected | None |

**Genuine new work, identified and not created** (the Owner decides whether and when):

- Windows, solar exposure, and window Stewardship (P-05 – P-08), after the window contract review and
  the §44 acceptance;
- the BehavesWell authorization model implementation (P-03, P-04), after §40 is accepted.

No duplicates exist: an issue search for window, solar, shade, Steward, and mold found none open.

**Contradictions:** #222's averaging rows (above). **Closure candidates:** none.

---

## 50. Bounded implementation sequence (each step needs its own authorization)

1. **Owner acceptance** of DL-168's wording, the §40 amendment, the §41 schema, the §43 mold
   recommendation, and the §47 placement.
2. **#226 Slice 2 remediation, within accepted canon:**
   - wording and border (DL-166 §2);
   - the default marker (§41) and unified Room Interaction derivation (DL-167 §1), with the Den
     regression;
   - the searchable selector (§48);
   - the recovery record (§47).

   Writes stay administrator-only.
3. **Authorization model**, after §40: Steward grant record; per-operation declarations and backend
   checks (§19); refusal tests.
4. **Environmental Primary Authority step** in Devices & Capabilities (§42); #222 adoption, including
   the mold treatment (§43).
5. **Window record** after contract review (§46); then **solar geometry** after the §44 acceptance and
   tests; then the **lighting baseline** (§45); then **window Stewardship** in Observe (P-08, after
   OD-98).

No Slice 3 work is implied, and nothing is deployed by this record.

---

## 51. Part III validation record

The repository's established process was followed; no automated documentation gate exists, and none
was invented. The checks:

- banners present;
- register entries updated;
- DL-168 consistent across its row, annotation, and Notes;
- the prepared DL-109 amendment is **not** recorded as accepted;
- no new Open Decision identifier;
- cross-references and relative links resolve (an ad-hoc local check);
- issue numbers verified against GitHub;
- terminology: *BehavesWell Steward* written in full.

---

## Part IV — Owner approvals and the Slice 2 implementation record (2026-12-09)

The Owner approved the DL-109 amendment, operation authorization, Room Interaction defaults,
`is_default`, the Voice Assistant, Remote, and Interface capability families, searchable selectors,
environmental Primary Authority, and mold semantics in principle, and authorized bounded Slice 2
implementation (Owner direction of 2026-12-09, *Owner Approval and Bounded Implementation
Resumption*). The ledger records the approvals as **DL-169**. Part IV records how the implementation
meets them, the security declarations for the operations it changed, and the P-09 design checkpoint.
**Automated verification is not Owner acceptance;** Slice 2 stays **OWNER ACCEPTANCE PENDING**.

---

## 52. Slice 2 implementation against DL-169

| DL-169 | Implementation |
|---|---|
| §3 Devices & Capabilities is the single commissioning interface | `websocket.py` refuses a Room Interaction reference that is new to the Place unless it is a commissioned, role-eligible member of the submitted Devices & Capabilities groups (`interaction.validate_interaction`, error `interaction_not_commissioned`). References already stored are always kept. |
| §3 Four roles at the top; zero / one / several | The Place form opens with *Room Interaction*: one card per role, with its household name, its status (*Not configured*, *Proposed default … Saving confirms it*, *Needs attention: choose the default*, *Default: …*), and its candidates as radio choices (`places.js` `roleState`, `roleCandidates`). |
| §3 Confirmed default preserved; adding never changes it | A marked or legacy-single default is shown as confirmed whatever new candidates appear. A save sends a default only for a choice, a removal, a proposal, or a legacy single default (`interactionPayload`). |
| §3, §5 The Den without re-enrollment | The Den's three stored records are candidates and resolve as confirmed defaults through the legacy single-record rule. No record is copied into a vocabulary group, and nothing is migrated. |
| §4 `is_default` | An optional boolean on the record (`models.py`), written only when true and type-checked on read. Resolution: one marked reference; else exactly one participating reference; else none (`interaction.resolve_default`). Removal makes the previous default's records `not_selected` (kept), and the role then reads as declined, never re-proposed (`apply_defaults`, `declined`). Re-choosing it reactivates the same record. |
| §5 Capability families | `vocabulary.py`: `voice_assistant` (`assist_satellite`), `remote` (`remote`), `interface` (a device family: enabled devices with a `mobile_app` or `fully_kiosk` config entry). Device groups store `device_ids` only, and existing entity groups keep their exact stored shape. Role eligibility stays separate (`interaction.ROLE_SOURCES`). |
| §6 Searchable selectors | `combobox.js`: one WAI-ARIA combobox and listbox for adding devices, entities, and Labels, with MDI domain icons (Apache-2.0, NOTICE). It filters in place by every word, ignoring case and accents. It supports the arrow keys, Home, End, Enter, and Escape, keeps focus while an option is tapped, and uses theme variables only. Selected resources and chosen Labels are excluded. Label chips match by OR. Area-first scope comes from the backend, and *Show all* stays per selector. Assigned resources are static rows with *Remove*. |
| §6 Cosmetics | *Capability*, *Filter by Labels*; 2 px solid `--divider-color` borders on role and vocabulary cards with `--ha-card-border-radius`; a lighter nested Label filter panel; more spacing. |
| §7, §8, §9 | No environmental source, Mold Index, or recovery change (§53). |

**Known limitations.**

- The integration's *Reconfigure Room* flow is still a second assignment path that does not require
  commissioning. Narrowing it needs its own authorization.
- A device family with an entity-domain rule has no members yet, so a device field is offered only for
  Interface.
- Device availability is reported as *exists*. Home Assistant has no device-level availability.

---

## 53. Operation Security Declarations for the operations Slice 2 changed (§19)

No permission is granted and no write is relaxed (DL-169 §2). The DL-169 §1 Steward value is not
implemented: every write below stays **Administrator**.

| Field | `htbw/places/get` | `htbw/rooms/create` · `htbw/rooms/update` · `htbw/merged_places/update` (`#defaults`, `#vocabulary` device groups) |
|---|---|---|
| Resource type | Place configuration (read) | Place configuration: Room Interaction defaults, Devices & Capabilities groups |
| Read or write | Read | Write |
| Required effective role | Household user. Room Interaction detail (`interaction`, `capability_kinds`, `capabilities`, `current`) only for an Administrator (O3 minimization) | Administrator |
| Required native permission | `ws_require_user(allow_system_user=False)` | `ws_require_user(allow_system_user=False)` and `require_admin` |
| Person/Place scope | The requested Place | The requested Place's own subentries (a Merged Place's member Rooms and overlay) |
| Operational Trust requirements | None (read) | Convenience class, Band None, Confirmation None (provisional; P-04) |
| Backend enforcement location | `websocket.py` `ws_places_get`, `subjects.get_place(is_admin=…)` | `websocket.py` `ws_rooms_create`, `ws_rooms_update`, `ws_merged_update`; `interaction.validate_interaction`; `vocabulary.validate_groups` |
| Audit requirement | None | Subentry change. No Change Record: DL-104 records are not implemented |
| Automated authorization tests | `test_household_users_read_without_detail_and_cannot_set_defaults`, `test_non_admin_reads_merged_places_minimized_and_cannot_write` | The same two tests, plus `test_uncommissioned_references_are_refused_and_change_nothing` and `test_interface_family_rejects_arbitrary_devices_and_entities` |

---

## 54. P-09 design checkpoint (no recovery persistence implemented)

The eight questions the Owner set, answered against Home Assistant 2026.11.0 Core and this repository.
The Owner directed that this portion stop wherever a question cannot be resolved through supported APIs.
One cannot (question 8), so the design stops here.

| # | Question | Finding |
|---|---|---|
| 1 | Can the original subentry ID be restored? | Mechanically yes: `ConfigSubentry(subentry_id=…)` accepts it, and HTBW's undo path already re-adds the original object. It is a public constructor argument, not a documented restoration contract. |
| 2 | Area relationships | Native, and held in the Merged Place subentry's `area_ids`; a recovery copy would hold them. Member Room subentries are separate and unaffected. |
| 3 | Duplicate prevention | `async_add_subentry` refuses a duplicate `unique_id` (`already_configured`). |
| 4 | Disabled-state deletion detection | The delete handler runs whatever the entry's state, and no pre-delete hook exists. Detection is possible only at the next setup, by comparing against a persisted copy. |
| 5 | Repeated delete and recovery | Idempotent if keyed by `merged_id`. |
| 6 | Full preservation | HTBW creates no entities for a Merged Place, so no registry links are lost. Its overlay data is complete in the subentry. |
| 7 | Staleness | A copy goes stale through changes made while HTBW is not loaded, or outside HTBW. Mitigation: refresh on the update listener and stamp a version and time. |
| 8 | Audit | **Unresolved.** No Change Record (DL-104) implementation exists to record recovery. |

**Status:** the design checkpoint is complete, and recovery persistence is **not implemented**. It needs
the audit question resolved and its own Owner authorization (DL-169 §9).

---

## 55. Part IV validation record

- DL-169 is consistent across its row, annotation, and Part 3 supersession row; the historical DL-109
  text is unchanged;
- the room configuration contract, model, roles specification, Operational Trust model, UI patterns,
  glossary, and register are updated;
- automated gates are recorded in the #226 progress checkpoint, never as Owner acceptance.

---

## Part V — Room Setup remediation and Room Environment (2026-12-09)

The Owner directed a Room Setup UI remediation and a governed Room Environment implementation (Owner
direction of 2026-12-09, *Room Setup UI Remediation and Room Environment Implementation*, Issue #226).
Part V records how the implementation meets that direction, the security declaration for the changed
operation, and the decisions this work could not make. It creates no authority, records no Owner
decision, and changes no contract or stored schema. Where it describes the Room Interaction screen, it
replaces the screen description in §52 rows "§3 Four roles" and "§6 Cosmetics"; the rest of §52 stands.
**Automated verification is not Owner acceptance;** Slice 2 stays **OWNER ACCEPTANCE PENDING**.

---

## 56. Room Setup and Room Interaction

| Direction | Implementation |
|---|---|
| Page heading | The Place's Foundation perspective opens with **Room Setup** and its description, then three cards in order: Room Interaction, Room Environment, Devices & Capabilities. "Room Interaction" appears only as its card's heading. The Place, breadcrumbs, and perspective tabs are unchanged. |
| Room Interaction card | Four rows: Voice Input, Spoken Response Output, Interface, Physical Remote. The role is on the left and the commissioned resource on the right; the rows stack on narrow screens. The card has no household-name fields, no "Default" prefix, no radio choices, and no Remove control. |
| Zero, one, several | None: *Not configured*. One: its name. Several: the single-value searchable selector (`combobox.js`, `selected`). A confirmed default stays selected. A single discovered candidate that is not yet a default is marked *proposed, not saved*, with *Use this device*. Nothing is saved until the household acts (DL-167, DL-169). |
| Save selections | Shown only when a role changed; choosing the saved default is no change. The write (`htbw/rooms/update` or `htbw/merged_places/update`) sends every stored reference unchanged, and `defaults` only for the changed roles. Omitted roles keep their stored marks, and vocabulary and function names are omitted, so they are unchanged (`places.interactionChanges`). |
| Den | The three bindings read as confirmed through the legacy single-record rule. No write is sent for them, and no ID or record changes. |
| Household function names | Still stored and preserved, because every Room Setup write omits `function_names`. They are no longer editable on this page (§59, decision 4). |

### 56.1 Save Vocabulary defect: cause and fix

**Cause.** *Save Vocabulary* was a submit button inside the single Room form, so it saved the whole
form. On success the panel discarded the workspace (`this._form = null`) and re-read the Place. While
re-reading, the Foundation view replaced the whole page with a loading indicator, because it showed
only `status === "ready"` data. It then showed a different read-only summary of the Place, with its
vocabulary listed as cards and an *Edit* button. The household lost its place and editing context and
was returned to a different view.

The Room save reloads the integration entry (`_async_update_listener`), but that does not withdraw
the panel: it stays registered across reloads, which `test_room_change_reload_keeps_the_panel_registered`
verifies. The panel code issues no navigation on save. A runtime trace on HA-DEV was not available to
this review.

**Fix.**

- Room Setup is a persistent workspace for an Administrator. It opens on arrival, with no *Edit* step.
- Each card saves only its own part (`_saveCard`) and the household stays on the same Place.
- The other cards' unsaved input is kept.
- After a save, the Place is re-read while its last loaded data stays on screen.
- A failed re-read during the reload keeps the workspace and offers *Retry*.
- A failed save keeps the household's input and reports an actionable error.
- *Save Vocabulary* now sends only the stored selections and the vocabulary.

No second router is introduced, and the integration reload is unchanged.

## 57. Room Environment

| Direction | Implementation |
|---|---|
| Native exception (DL-157) | Temperature and Humidity of a Physical Place are the native Area's `temperature_entity_id` and `humidity_entity_id`, read live (`environment.area_environment`). BehavesWell stores no copy and never writes them. |
| Candidates | Members of the Place's commissioned Temperature or Humidity vocabulary groups that Home Assistant would accept for the setting: an available `sensor` with the matching device class (Core `area_registry._validate_temperature_entity` and `_validate_humidity_entity`). The current authority is always shown, with its reading, and marked if unavailable. |
| Change | Only an Administrator, only through Home Assistant's own `config/area_registry/update`, which is `require_admin` in Core. The panel calls it with the household's connection and sends only the changed field. No BehavesWell command writes it, and no privileged path exists. Household users see the authority read-only, with the native path explained. |
| Merged Place | Each constituent Area's native source is listed with its Area. None is chosen for the Merged Place and nothing is averaged. A decision is needed (§59, decision 2). |
| No averaging | One source per purpose. Nothing is selected automatically, and adding a sensor never replaces the authority. |
| Other categories | Dew Point, Illuminance, UV, VOC, Formaldehyde, Ozone, Nitrogen Dioxide, CO₂, PM2.5, PM10, Mold, Leak, Pressure, Vibration, and Noise are listed as *awaiting a decision*, never silently dropped. They have no Devices & Capabilities family and no Primary Authority record (§59, decision 1). |
| Mold (§43) | Not selectable. The card states that a provider mold-free index (higher is better) and Asset Intelligence's calculated risk (higher is worse) are different scales that are never combined. No calculation, alert, or decision is added. |

The Asset Intelligence outdoor signals (sun, UV index, forecast) are not Place categories. They are
outside this scope, and windows and solar exposure are not authorized.

## 58. Operation Security Declaration for the operations Part V changed

No permission is granted and no write is relaxed. No new BehavesWell command is introduced.

**`htbw/places/get`, with the new `environment` member**

| Field | Value |
|---|---|
| Resource type | Place configuration and native Area environmental settings (read) |
| Read or write | Read |
| Required effective role | Household user. `candidates` only for an Administrator (O3 minimization) |
| Required native permission | `ws_require_user(allow_system_user=False)` |
| Person/Place scope | The requested Place; for a Merged Place, its member Areas |
| Operational Trust requirements | None (read) |
| Backend enforcement location | `websocket.ws_places_get`; `subjects.get_place`; `environment.area_environment(is_admin=…)` |
| Audit requirement | None |
| Automated authorization tests | `test_non_admin_reads_the_authority_only` |

**Home Assistant Core `config/area_registry/update`, as the panel uses it**

| Field | Value |
|---|---|
| Resource type | Native Area `temperature_entity_id` or `humidity_entity_id` |
| Read or write | Write |
| Required effective role | Administrator |
| Required native permission | Core's `require_admin` |
| Person/Place scope | The requested Area |
| Operational Trust requirements | Convenience class, Band None, Confirmation None (provisional; P-04) |
| Backend enforcement location | Home Assistant Core (`config/area_registry.py`; source validation in `helpers/area_registry.py`) |
| Audit requirement | Core's Area registry change. No Change Record: DL-104 records are not implemented |
| Automated authorization tests | `test_native_change_needs_an_administrator_through_home_assistant`, `test_backend_never_writes_the_native_setting` |

The Room Interaction and Devices & Capabilities writes are unchanged from §53.

## 59. Decisions this work could not make (Owner)

1. **Primary Authority for the other Environmental Purposes.** Choosing one needs:
   - a Devices & Capabilities family per purpose;
   - a stored Primary Authority record.

   DL-62 assigns that record to Room Configuration, but no schema exists, and the room configuration
   contract defines none. Asset Intelligence single sources would then be *proposed* authorities
   (DL-167 §2).
2. **A Merged Place's Temperature and Humidity.** DL-157 leaves them as BehavesWell configuration,
   which needs the same record as decision 1. The decision is whether the Merged Place selects one
   constituent source as its own Primary Authority (the model's *Merged Room environmental candidates*)
   and how that is stored.
3. **Mold.** §43's recommendation is still undecided:
   - provider index as a Provider-Derived Environmental Indicator;
   - Asset Intelligence heuristic retained but marked unsupported.

   The selection stays blocked until it is decided.
4. **Household function names and default removal.** The Room Interaction card no longer offers
   *What do you call it?* or *Remove default*, as the direction requires. The stored names and the
   backend removal path are kept. Where, if anywhere, the household edits them is undecided.
5. **Reconfigure Room** remains a second assignment path (§52, known limitations).

## 60. Part V validation record

- No contract, ADR, stored schema, or ledger row changed. The room configuration model and the UI
  patterns gain dated Part V notes, and the register records them.
- Automated gates are recorded in the #226 progress checkpoint, never as Owner acceptance.

---

## Part VI — Capability discovery, uniform filtering, and commissioning completeness (2026-12-09)

The Owner directed comprehensive capability discovery, uniform resource filtering, and commissioning
completeness, and directed that decisions A – K be recorded (Owner direction of 2026-12-09,
*Comprehensive Home Assistant Capability Discovery, Uniform Resource Filtering, and Commissioning
Completeness Remediation*, Issue #226). They are recorded as **DL-170**. Part VI records:

- the HA-DEV inventory evidence;
- the classification;
- the implementation;
- the security declarations;
- the gaps;
- the decisions this work could not make.

It creates no authority beyond DL-170 and changes no stored schema. **Automated verification is not
Owner acceptance;** Slice 2 stays **OWNER ACCEPTANCE PENDING**.

---

## 61. HA-DEV configured-integration evidence

A read-only inspection of HA-DEV's registries, done once by the engineering agent. It printed
configuration entries as domain, title, and state only, never data or options. The runtime inventory
never reads `.storage`: it uses Home Assistant's registries, state machine, and action registry
(`htbw/capabilities/inventory`, administrators only).

HA-DEV has about 35 configuration entries. The representative integrations:

| Integration (domain) | Exposes | Classification | Place relationship |
|---|---|---|---|
| air-Q (`airq`), three devices | One device per room. Measurement sensors by device class: temperature, humidity, absolute humidity, CO₂, NO₂, ozone, PM1, PM2.5, PM10, pressure, sound pressure, VOC. By translation key only: dew point (temperature device class), carbon monoxide, formaldehyde, mold, health index, performance index, virus index. A LED brightness `number` | Each sensor its own capability through its own entity: dew point → Dew Point (never Temperature); `sound_pressure` → Noise; carbon monoxide, formaldehyde, and mold → air-Q-specific translation-key rules. Health, performance, and virus indexes and the LED setting stay unclassified | Native device Area (Den, Kitchen, Primary Bedroom) |
| OpenAI (`openai_conversation`) | `conversation`, two `ai_task`, `stt`, `tts` | Conversation and AI task: requires governance (General Reasoning, DL-93/OD-100). STT and TTS: requires governance (speech provider). Discovered, never commissionable | Data Closet devices; one AI task has no Area |
| Shopping List (`shopping_list`) | `todo.shopping_list` | To-do lists, commissionable | No Area: Show all only |
| Asset Intelligence (`asset_intelligence`) | One Asset sensor per Asset, primary on its own Asset device. Diagnostic at-risk, count, list, and per-room environment sensors. Actions (add, update, delete, link, set room environment, history, export) | Asset sensors with a device: Assets, commissionable. Diagnostic entities: excluded (DL-165). Actions: inventoried only | The Asset device's native Area |
| Sonos (`sonos`) | 16 speakers; many configuration and diagnostic entities | Speakers: Media. Settings and diagnostics: excluded | Native device Area |
| Home Assistant Voice (`esphome`) | Assist satellite, speaker, button-press `event`, timers, configuration entities | Satellite: Voice Assistant. Speaker: Media. The button event is not a Remote: unclassified | Den |
| Others | Cast and Music Assistant players; Hunter Douglas covers and scenes; Microsoft 365 calendars; Feedreader event; Wyoming and Google Translate speech; Companion App; AccuWeather and NWS weather; automations, scripts, people | Players: Media. Covers: Shades and covers. Calendars: Calendar. Feedreader event: News. Weather: Weather. Companion App device: Interface. Scenes: requires governance. Speech: requires governance. Automations, scripts, and people: not household resources | Native Area, or none |

**Multifunction devices.** One air-Q device contributes about 20 capabilities. Each capability names
its own entity, and the device is never duplicated (§12 of the direction). The Voice device's
satellite and speaker are each classified separately in the same way.

## 62. Classification and filtering against DL-170

| Direction | Implementation |
|---|---|
| Inventory (A, §3) | `inventory.py`. Each configuration entry carries its domain, title, state, actions, and resources. Each resource carries a status: `commissionable`, `requires_governance`, `excluded_category`, `not_household`, `unclassified`, `hidden`, or `disabled`, with its availability, Area, and device. No data, options, or credentials are returned |
| Classification (§4) | Extends the single `CAPABILITIES` registry. Rules match domain, device class, platform, translation key, an exclusion of translation keys, and a device requirement. Integration-specific rules exist only for air-Q's carbon monoxide, formaldehyde, and mold, which have no device class. No friendly name is used |
| Global dropdown (B, C) | `capabilityChoices` lists every capability with an available resource anywhere, plus the group's own. The Show all beside it is removed |
| Place-scoped selector (D, E) | `in_scope` means the resource's Area (the entity's, else its device's) is one of the Place's Areas. Each selector's Show all adds the rest |
| Uniform filtering (F) | The household-wide exception for Weather and News is removed. No integration has its own rule |
| Asset Intelligence (G, H) | Category A (Home Assistant entities and devices): commissionable through native Areas. B (Asset records), C (environmental source relationships), and D (windows and structured configuration): not read, copied, or migrated (§65) |
| Derived summaries (I) | Room Interaction candidates come only from commissioned members and stored records. Room Environment candidates come only from commissioned Temperature or Humidity members that meet the purpose's rule, so dew point is excluded |
| Adoption (J, §17) | `completeness.py`. Each established default and native Area source not commissioned is proposed with its capability, eligibility, and same-capability groups. Devices & Capabilities shows *Needs commissioning*, with *Add to* and *Add as new vocabulary*. Room Interaction and Room Environment mark it |
| Completeness (§18) | A proposal is never counted as saved. Counts stay those of saved records |
| Removal safety (K, §19) | `removal_conflicts` makes the backend refuse `vocabulary_in_use`, writing nothing. The card checks the same rule before sending |

**The Den (§17).** *Voice Assistant - DEV*, *Tom's Office Sonos*, *Tom's iPad Air*, and the native
Area temperature and humidity sources stay exactly as stored. Until the household adopts each one
under a name it chooses, each is proposed for adoption. Adoption writes the vocabulary group only.
The role record and the Area setting are unchanged, and nothing is duplicated.

## 63. Environmental capabilities (§11)

| Purpose | Verified on HA-DEV | Rule |
|---|---|---|
| Temperature, Humidity | air-Q | Device class; dew point excluded from Temperature |
| Dew Point | air-Q | Translation key `dew_point` |
| CO₂, NO₂, Ozone, PM1, PM2.5, PM10, VOC, Pressure | air-Q | Device class (`volatile_organic_compounds_parts` too; pressure includes `atmospheric_pressure`) |
| Noise | air-Q | Device class `sound_pressure` |
| Carbon Monoxide, Formaldehyde | air-Q | Device class where an integration reports one; air-Q translation key |
| air-Q Mold-Free Index | air-Q | air-Q translation key `mold`, kept apart from Asset Intelligence's mold risk (DL-169 §8) |
| Illuminance, Leak, Vibration, Occupancy | No resource on HA-DEV | Device class rules (`illuminance`; binary `moisture`; `vibration`; `occupancy` or `presence`). Offered only when a resource exists |
| UV | None | Home Assistant has no UV device class, and no resource exists. Not added |

Discovery and commissioning do not wait for a Primary Authority record. Choosing an authority for these
purposes still does (§59, decision 1).

## 64. Operation Security Declarations

| Field | `htbw/capabilities/inventory` | `htbw/rooms/update` and Merged Place update (vocabulary removal check) |
|---|---|---|
| Operation | Read the configured-integration inventory | Refuse a save that drops a member an established relationship needs |
| Required role | Administrator | Administrator (unchanged; DL-167 §3) |
| Native permission | `require_admin` | `require_admin` (unchanged) |
| Person/Place scope | Whole instance | The requested Place |
| Operational Trust | None: a read with no configuration data, options, or credentials | Unchanged from §53 |
| Backend enforcement | `websocket.py`, `ws_capability_inventory` | `websocket.py`, `_vocabulary_input` with `completeness.removal_conflicts` |
| Audit | None needed for a read. No Change Record exists (DL-104 not implemented) | The refusal writes nothing |
| Authorization tests | `test_inventory_is_administrator_only` | `test_a_member_an_established_relationship_needs_is_never_removed_silently` |

## 65. Gaps

1. **Asset Intelligence B – D.** No supported read interface exposes Asset records' configuration,
   environmental source relationships, or windows. `set_room_environment` writes. Its per-room
   environment sensors are diagnostic and have no Area. These are not read, copied, or inferred.
   They depend on absorption (DL-158).
2. **Speech providers, notification targets, and scenes** are inventoried as *requires governance*.
   Commissioning them needs a decision.
3. **Unclassified resources** are reported, not forced into a family: air-Q health, performance, and
   virus indexes; device settings; button events.
4. **Event-backed capabilities** are limited to News (Feedreader). No other event type is classified.
5. **Merged Place Primary Authority** and the other purposes' authority remain as §59 records.

## 66. Decisions this work could not make (Owner)

1. The §59 decisions stand: a Primary Authority record, a Merged Place's environment, mold, and
   function names.
2. Whether speech providers (STT, TTS, wake word), notification targets, and scenes become
   commissionable families, and under which governance.
3. Whether the air-Q health, performance, and virus indexes become provider-derived indicators.

## 67. Part VI validation record

- DL-170 is recorded with an annotation and three Part 3 supersession rows for DL-164 sentences. The
  room configuration contract gains *Commissioning completeness (DL-170)*. The model, the roles
  specification, Operational Trust, and the UI patterns gain dated notes. The register records them.
- The Capability Projection contract and model are Historical; no change.
- Automated gates are recorded in the #226 progress checkpoint, never as Owner acceptance.

---

## Part VII — Commissioning model simplification and vocabulary deletion (2026-12-09)

After HA-DEV runtime testing in the Den and Tom's Office, the Owner directed a simplification and a
deletion fix (Owner direction of 2026-12-09, *Slice 2 Commissioning Model Simplification and Vocabulary
Deletion Remediation*, Issue #226). The Owner directed that decisions A – J be recorded; they are
recorded as **DL-171**.

Part VII records:

- the verified deletion root cause;
- the implementation;
- the security declaration;
- the one runtime-contract question this work could not decide;
- the remaining limitations.

**Automated verification is not Owner acceptance;** Slice 2 stays **REMEDIATION REQUIRED, OWNER
ACCEPTANCE PENDING**.

---

## 68. Vocabulary deletion: verified root cause

The direction's questions A – J, answered from the code at `c24937e`:

| Question | Finding |
|---|---|
| A. Does Remove Vocabulary send a backend request? | **No.** `remove-group` only edited the local draft (`_editForm` with `removeGroup`). Nothing was written until *Save Vocabulary*. |
| D. Does the frontend remove only local state? | **Yes, and the save could become unreachable.** The only *Save Vocabulary* button was inside each group's own fieldset. Removing the last group, or all of them, removed every Save button, so the deletion could not be sent. |
| C. Does a dependency check reject deletion? | **Yes, where one applied.** DL-170 §9 refused a save that dropped a member a Room Interaction default or native Area source used (`vocabulary_in_use`). The card ran the same check first. In a Den or Office with adopted defaults, removing those groups was refused. |
| E. Does a reload reconstruct the group? | Only because nothing was deleted. The card rebuilds its draft from the stored vocabulary, which was never changed, never from historical Room records. |
| B, G. Backend rejection; false success? | Not the cause. With no request sent, there was no response. When a save was sent, its success came only after Home Assistant's subentry update. |
| F, H. Stale response; wrong identifier? | Not found. The write names the Place's `area_id`, and the groups are replaced as a whole list. |
| I, J. Reload and restart | An empty vocabulary list is written and persists; the backend's `holder_data` keeps the key. Now covered by tests (§72). |

**Fix.** *Remove Vocabulary* on a saved group sends the write at once: the saved vocabulary without
that group, through the same administrator-only `htbw/rooms/update` or `htbw/merged_places/update`
command. Each draft group carries its saved identity (capability and stored name), so the right group
is removed even after a rename. Unsaved edits elsewhere are not written. The group leaves the card only
after the write succeeds; a refusal keeps it and shows why. The DL-170 refusal and the card's pre-check
are removed (DL-171 §7).

## 69. Derived projection and Operation Security Declaration

| DL-171 | Implementation |
|---|---|
| §1 – §3 Sole authority, derived, no legacy display | `interaction.role_candidates` and `project_role`; `environment.commissioned_sources`. Candidates come only from saved group members that meet the role's or category's rule. Stored records and native settings add nothing. |
| §4 No adoption | `completeness.py` is deleted, along with the `adoption`, `dependencies`, and `commissioned` payloads and every adoption control. |
| §5 – §6 Zero / one / several | One candidate is `selected`, with no record written. Several: the role's `is_default` marker, if still a candidate. Temperature and Humidity: the native setting, if it is a candidate. Otherwise none, and the household chooses. A selection is refused (`interaction_not_commissioned`) unless the reference is a commissioned candidate. |
| §7 Removal | `commissioning.plan_place_save` clears markers on references no longer commissioned (`clear_stale_defaults`). Records and participation are kept. |
| §8 Native records | Native settings are read and reported (`native`) and never written by BehavesWell. A differing source carries a note. |
| §9 Historical records | Stored records are kept and still returned by the Foundation seam. They are not counted: `commissioning_counts` counts saved groups and members only. |

| Field | `htbw/rooms/update` and `htbw/merged_places/update` (vocabulary removal) |
|---|---|
| Operation | Remove a vocabulary group or member |
| Required role | Administrator (unchanged; DL-167 §3) |
| Native permission | `require_admin` |
| Person/Place scope | The requested Place |
| Operational Trust | Unchanged from §53. No refusal derived from a summary |
| Backend enforcement | `websocket.py` (`require_admin`), `commissioning.save_place` |
| Audit | Core's configuration subentry update. No Change Record: DL-104 is not implemented |
| Authorization tests | `test_vocabulary_deletion_needs_an_administrator`, `test_non_admin_writes_are_rejected_and_change_nothing` |

## 70. Runtime-contract question (Owner): the Foundation retrieval seam

`foundation.get_room_interaction_assignments` is the specification's §4 retrieval seam for a future
Concierge consumer. It returns a Room's participating stored records. No code in this repository or in
Concierge calls it today: the only Concierge match is a provenance string. It is unchanged, so after
DL-171 the seam and the Room Interaction card can differ:

- A resource commissioned in Devices & Capabilities, with one candidate, is shown by the card. The
  seam does not return it, because no record is written.
- A historical record no group commissions is returned by the seam. The card does not show it.

**Proposed amendment (not implemented; needs Owner approval).** Amend the roles specification §4 and
the contract so that the seam answers from the DL-171 projection: the role's commissioned candidates
and its selection. Historical records would become recovery evidence only. That changes a runtime
contract, so this work stopped at reporting it.

## 71. Remaining limitations

1. **The seam divergence in §70** persists until the Owner decides.
2. **No selection record for other categories or a Merged Place.** With several sources, they show
   the list and choose none (review §59).
3. **Room Interaction "removal" write.** `defaults: {fn: null}` (DL-169) remains in the backend for
   compatibility. The card no longer sends it.
4. **Function names.** Household function names stay stored but are no longer counted or edited in
   Room Setup (§59, decision 4).
5. **The DL-169 legacy rule** still lives in `resolve_default`, used by the DL-169 removal write. It
   selects nothing in Room Setup.

## 72. Part VII validation record

- DL-171 is recorded with an annotation and five Part 3 supersession rows (DL-169 §3 – §5, DL-170 §8 –
  §9). The contract's *Commissioning completeness (DL-170)* is replaced by *Derived projection
  (DL-171)*, with a provenance line, and the DL-169 table row is annotated. The model, the roles
  specification, Operational Trust, and the UI patterns gain dated notes. The register records them.
- Tests cover the Owner's acceptance sequence A – J (`test_recommissioning_acceptance_sequence`) and
  the clean-slate Den. Deletion is covered through navigation, Integration reload, and the stored
  `core.config_entries` a restart reads (`test_removed_vocabulary_stays_removed_across_navigation_reload_and_restart`).
  The panel's Remove Vocabulary is covered on success, refusal, the last group, and a draft group
  (`room-setup-panel.test.mjs`).
- The Capability Projection contract and model are Historical; no change.
- Automated gates are recorded in the #226 progress checkpoint, never as Owner acceptance.

---

## Part VIII — Home Assistant native UI conformity and Gold/Platinum governance (2026-12-09)

The Owner directed that Home Assistant's Design System be the UI authority and that Gold and Platinum
be permanent engineering standards. The direction also covered bringing the existing Places controls
into conformity with Home Assistant (Owner direction of 2026-12-09, *Home Assistant Native UI
Conformity, Existing Places UI Remediation, and Gold/Platinum Engineering Governance*, Issue #226). The
decision is recorded as **DL-172**.

**Automated verification is not Owner acceptance;** Slice 2 stays **PARTIAL OWNER RUNTIME PASS,
OVERALL ACCEPTANCE PENDING**.

---

## 73. Sources and version differences

Read on 2026-12-09:

- the Design System components index, and its Button page;
- Custom UI;
- Custom panels;
- the hass object reference;
- Theming;
- the Integration Quality Scale and its rules (all at `contributors.home-assistant.io`, to which
  `developers.home-assistant.io` and `design.home-assistant.io` now redirect).

**Versions:**

- HA-DEV runs **2026.12.1** (`.HA_VERSION`).
- The WSL test harness has **2026.11.0**.
- The documentation is current upstream.

**What both versions share:** the subscription allowlist used here includes `area_registry_updated`
and `floor_registry_updated` (2026.11.0 source, `auth/permissions/events.py`). The native pages
`/config/areas/dashboard` and `/config/areas/area/<id>` are those the panel already opened under
DL-157.

**No material difference was found** that affects this change.

**Findings that shaped the design:**

- **No supported way to open native dialogs.** The panel documentation describes no API for opening
  Home Assistant's dialogs or navigating from a panel.
- **`ha-*` elements are not a public API.** Custom UI states that "nothing in the frontend repository
  lists `ha-*` elements as supported", and that they "can break without warning".

## 74. Places UI conformity review

| Control | Before | Home Assistant reference | Reuse mechanism | Correction | Accessibility |
|---|---|---|---|---|---|
| Add Place | Square button opening a name-only BehavesWell form (`config/area_registry/create`) | Button, accent; Floors & areas *Create area* dialog | Navigation to `/config/areas/dashboard` (My Home Assistant `areas`, DL-149 §9) | Accent pill with a white plus; the BehavesWell form and `createArea` are removed | Link with an accessible name that includes its text; focus ring |
| Edit Place | None | Area page pencil (`mdi:pencil`) and Area editor | Navigation to `/config/areas/area/<id>` | 40px pencil beside the name on Area cards and in the Place header; never on Merged Places; admin only | `aria-label` *Edit <Place> in Home Assistant Areas settings*; outside the card link |
| Place cards | Whole-card link | Card | Unchanged | Pencil added; refresh on native Area and Floor changes | No nested interactive elements |
| Vocabulary cards | One form; *Save Vocabulary* and *Remove vocabulary* inside each fieldset | Card; `ha-dialog-footer` | Plain markup to spec | Each card is its own form with red *Delete* then *Save* at the bottom right | Card titled by `h4` via `aria-labelledby`; hint linked to Save by `aria-describedby` |
| Save | Always enabled; validated on submit | Button, accent; disabled state | Native disabled `<button>` | Gray and disabled until a valid unsaved change; *Saving…* with `aria-busy` | A disabled Save is skipped by Tab |
| Delete | Secondary button | Button, danger variant | Plain button, danger color | Red text; behaviour unchanged (DL-171 §7) | `aria-label` *Delete vocabulary <name>* |
| Assigned resources | Row with text and a *Remove* button | Entity picker (Related Sensors) | The existing WAI-ARIA combobox | Icon, name, Device · Area, gray X (clear), drop-down arrow (replace); pending until Save | Arrow keys, Enter and Escape in the field; X reachable by Tab; 40px targets |
| Add vocabulary | Rectangular secondary button | Button, filled (Add Alias) | Plain markup to spec | Light-blue pill with a blue plus | Focus ring |
| Room Interaction / Environment selectors | Combobox | Entity picker | Unchanged | None (layout preserved) | Unchanged |

## 75. Operation Security Declarations

**No backend write changes.** Save and Delete keep their declarations from §53 and §69. Native Area
creation and editing are Home Assistant's own operations, under Home Assistant's own administrator
authority; the pencil and *Add Place* are shown only to administrators. Hiding them is presentation
only; Home Assistant enforces the authority.

| Field | `htbw/places/get` (Device and Area names added) |
|---|---|
| Operation | Read a Place's configuration detail |
| Classification | Read |
| Required role | Administrator for candidates and vocabulary detail; others receive counts only (unchanged) |
| Native permission | Home Assistant's websocket authentication; `is_admin` decides the detail |
| Scope | The requested Place |
| Data added | The native Device and Area *names* of resources already listed. They are display only and already visible in Home Assistant |
| Backend enforcement | `subjects._configuration` (`is_admin`) |
| Audit | None (read) |
| Tests | `test_resources_carry_device_and_area_names_for_display_only`, and the existing non-administrator tests in `test_places.py` |

| Field | Registry subscription (`area_registry_updated`, `floor_registry_updated`) |
|---|---|
| Operation | Refresh the current view when Home Assistant reports a change |
| Classification | Read, event subscription |
| Required role | Any panel user (both events are on Core's subscription allowlist; they carry no data) |
| Backend enforcement | Home Assistant Core |
| Effect | Re-reads through the existing `htbw/places/*` commands; nothing is written |

## 76. Change-specific Quality Scale assessment

| Rule | Status for this change | Evidence |
|---|---|---|
| Gold `docs-supported-functions`, `docs-known-limitations` | Satisfied | The user guide's Places section and Known limitations are updated in this change |
| Gold `exception-translations` | Not applicable | No new backend error; panel strings stay in `strings.js`, as before |
| Gold `devices`, `entity-*`, `dynamic-devices`, `stale-devices`, `icon-translations` | Not applicable | No entity or device added (`PLATFORMS = []`) |
| Gold `repair-issues`, `diagnostics`, `reconfiguration-flow` | Unchanged | No new failure the household can fix; diagnostics unchanged; the Reconfigure flow is unchanged |
| Silver `test-coverage` | Satisfied for changed behaviour | 13 new Node tests and 1 pytest; existing tests updated without removing what they check |
| Bronze `config-flow`, `runtime-data`; Silver `config-entry-unloading` | Unchanged | No lifecycle change; the subscription is released on `disconnectedCallback` |
| Platinum `strict-typing` | Satisfied | New typed helpers; strict mypy passes |
| Platinum `async-dependency`, `inject-websession` | Not applicable | No library or web session involved |

**Overall:** no regression is introduced. This change claims no new tier. The repository's
self-assessment stands as recorded in
[home-assistant-quality.md](home-assistant-quality.md).

**Platinum-aligned choices:**

- The panel follows native pages instead of copying Area fields.
- Theme tokens are used, with fallbacks.
- No dependency is added.

**Gap found:** Platinum has no rule for panel UI. Native-UI conformity is governed by DL-172 instead,
not by the Quality Scale.

## 77. People parity, limitations, and validation record

**People (Slice 3; not implemented).** Add Person and Edit Person follow the same pattern (DL-172 §7):

- Home Assistant's native Person management, reached through `config/person` or My Home Assistant
  `people`;
- the native pencil for editing;
- no duplicated Person field.

**Limitations:**

1. **The native Area dialog opens one step later.** *Add Place* and the pencil land on Home Assistant's
   Area pages. The household then selects *Create area*, or the page's pencil. No documented API opens
   the dialog directly.
2. **Returning is manual.** After native creation or editing, the household comes back through the
   sidebar. Places refreshes from registry events and on re-attach. Unlike the removed Tier 1 form, a
   new Area does not open Room Setup on its own.
3. **Some visuals are not machine-verified.** Light and dark themes, narrow width, focus indicators,
   and horizontal overflow are covered by the CSS rules and tests above. Screen rendering is for the
   Owner's HA-DEV validation.
4. **Delete persists at once, without a confirmation dialog.** This preserves the validated DL-171
   behaviour, and is recorded as a deviation in the UI patterns.
5. **Not in scope here:** the Kitchen Sonos in Merged Place discovery, and HA-DEV Sonos availability.
   Both are separate investigations.

**Validation record.** Gates are recorded in the #226 progress checkpoint.

---

## Part IX — Native Area and Person dialog feasibility (2026-12-09)

The Owner directed a read-only investigation (*Native Home Assistant Dialog Feasibility and Supported
API Investigation*, Issue #226, 2026-12-09). It asks whether Add Place and Edit Place can open Home
Assistant's native Area dialog and return to BehavesWell (Option A), or whether one Home
Assistant-styled modal inside BehavesWell should be used (Option B), compared with the current
navigation (Option C). It asks the same for People. **Nothing here is implemented or decided;** the
recommendations are *Proposed* and await the Owner. Slice 2 stays **PARTIAL OWNER RUNTIME PASS,
OVERALL ACCEPTANCE PENDING**.

**Owner-approved clarification, recorded for a later bounded change (not implemented):** remove the
pencil from the Places listing cards, each card opening its BehavesWell Place setup; keep the pencil
beside the Place name inside the selected Place, where it edits the native Area properties.

---

## 78. Sources

- **Versions.** HA-DEV runs 2026.12.1, whose `frontend` manifest pins `home-assistant-frontend==20261125.5`.
  Frontend findings were read at tag `20261125.5`; Core findings at tag `2026.12.1`.
- **Documentation.**
  - *Custom panels* documents only the `hass`, `narrow`, `route` and `panel` properties, and the
    `embed_iframe` and `require_admin` options. It documents no dialog, event or navigation API.
  - *Custom UI* states that Home Assistant's internal elements are unsupported and can change.
  - The Design System component pages describe components for Home Assistant's own frontend.
- **Core source.**
  - `components/config/area_registry.py` and `helpers/area_registry.py`.
  - `components/person/__init__.py` and `helpers/collection.py`.
  - `components/image_upload/__init__.py` and `image_upload/media_source.py`.
- **Frontend source.**
  - `dialogs/make-dialog-manager.ts` and `panels/custom/ha-panel-custom.ts`.
  - Areas: `show-dialog-area-registry-detail.ts`, `dialog-area-registry-detail.ts`,
    `ha-config-areas.ts`, `ha-config-areas-dashboard.ts` and `ha-config-area-page.ts`.
  - People: `ha-config-person.ts` and `dialog-person-detail.ts`.
  - Pictures: `components/ha-picture-upload.ts` and `data/image_upload.ts`.
  - Layout and types: `layouts/hass-tabs-subpage.ts` and `types.ts`.
- **Governing decisions.**
  - **DL-149** (`../architecture/adr-htbw-first-provisioning-through-supported-native-hand-off.md`):
    a custom panel may create Areas and Persons directly through the admin-gated WebSocket commands
    (Tier 1), and BehavesWell never requests or manages Home Assistant users or credentials (§6, §13).
  - **DL-172**, the Design System authority.

## 79. Option A — direct native dialog invocation

| Question | Finding | Classification |
|---|---|---|
| Documented API to open a native dialog from a custom panel | None. The custom-panel documentation names no dialog or event API. | Not documented |
| Mechanism in source | The app root listens for a `show-dialog` DOM event with `dialogTag`, `dialogImport` and `dialogParams`. A light-DOM custom panel (`embed_iframe: false`, as BehavesWell uses) could fire it. | Internal only |
| Loading the dialog | `dialogImport` is required unless the dialog is already cached in that browser session. The import function is a hashed, internal frontend chunk that a custom panel cannot reference. The dialog therefore opens only if the household has already opened it in this session. | Not reliably usable |
| Parameters | `entry`, `suggestedName`, `createEntry` and `updateEntry`. Unversioned and internal; the development branch already adds an occupancy sensor absent from 2026.12.1. | Internal only |
| Create Area / Update Area for an ID | Possible only through the internal event above. The Areas router has no route or query that opens either dialog (`dashboard`, `area/<id>` only). | Unsupported |
| Create Person | No route; opened only by the page's button. | Unsupported |
| Update Person for an ID | Route `/config/person/edit/<person_id>` opens the native Person dialog when the People page loads. Used by Home Assistant's own links, but undocumented. | Internal route, stable in practice |
| Return to BehavesWell | Via `show-dialog`: the dialog stacks on the BehavesWell route and closing returns to it. Via the person route: the household stays on the People page. | — |
| Authorization | Unchanged: Home Assistant's own commands enforce `require_admin`. | — |

**Finding:** Option A is not a supported contract. Its only path that returns to BehavesWell depends
on an internal event, an internal dialog tag and an internal lazy-load function, and fails silently when
the dialog has not been loaded. It is excluded under DL-30 and DL-172 ("do not invent an unsupported
dialog API").

## 80. Option B — supported registry APIs and field matrix

**Area registry** (all WebSocket commands, called with the household's own `hass.callWS`):

| Command | Authorization | Notes |
|---|---|---|
| `config/area_registry/list` | Any authenticated user | The `hass.areas` and `hass.floors` registries are also on the `hass` object |
| `config/area_registry/create` | `require_admin` | `name` required; returns the entry, including `area_id`. Duplicate name → `invalid_info` |
| `config/area_registry/update` | `require_admin` | Only keys sent are passed on. `async_update` defaults every field to `Undefined`, so **omitted fields are left unchanged** |
| `config/area_registry/delete` | `require_admin` | Out of scope for the modal unless the Owner asks |
| `area_registry_updated` event | Already subscribed (DL-172) | Actions `create`, `update`, `remove`, `reorder` |

| Field | Read | Write | Native component | Smallest supported equivalent | Validation |
|---|---|---|---|---|---|
| Name | `hass.areas` | `name` | `ha-input` | Native `<input>`, Design System styling | Required, trimmed; duplicate → `invalid_info` |
| Icon | `icon` | `icon` (null clears) | `ha-icon-picker` (searchable) | See §82 | `mdi:` string |
| Floor | `floor_id`, `hass.floors` | `floor_id` (null clears) | `ha-floor-picker` | The existing BehavesWell combobox (DL-172 picker) | Existing floor ID |
| Labels | `labels`; `config/label_registry/list` | `labels` (unknown IDs dropped by Core) | `ha-labels-picker` | The combobox with removable chips | Existing label IDs |
| Aliases | `aliases` | `aliases` (Core strips blanks) | `ha-aliases-editor` | A list of text inputs with remove buttons | Strings |
| Picture | `picture` | `picture` (null clears) | `ha-picture-upload` | See §81 | URL string |
| Temperature and humidity sensors (an occupancy sensor exists only on the development branch) | — | — | `ha-entity-picker` (edit only) | **Omitted.** Not sent, so they are preserved | — |

**Person** (`helpers/collection.py`, prefix `person/`):

| Command | Authorization | Fields |
|---|---|---|
| `person/list` | Any authenticated user | Storage persons; YAML persons returned separately as read-only |
| `person/create` | `require_admin` | `name` required; `user_id`; `device_trackers`; `picture` |
| `person/update` | `require_admin` | The same fields; only the keys sent are passed on |
| `person/delete` | `require_admin` | Native dialog also deletes the linked user |

The native Person dialog does more than these four fields:

- **Allow login:** it creates a new Home Assistant user, or links an existing one.
- **User settings:** username, password (owner only), *local access only* and *administrator*.
- **Deletion:** deleting a person also deletes the linked user.

All of these are auth-component operations. **DL-149 §6 and §13 forbid BehavesWell from requesting,
triggering or managing Home Assistant users or credentials, and limit BehavesWell creation to
person-only (`user_id` omitted).** A BehavesWell Person modal therefore could not reach field parity
without changing an accepted ADR.

## 81. Picture and media lifecycle

| Step | Supported mechanism | Status |
|---|---|---|
| Upload a new image | `POST /api/image/upload` (multipart field `file`; PNG, JPEG or GIF; 10 MB). Requires an authenticated session but not an administrator. Reached through `hass.fetchWithAuth`, which the *hass object* reference documents (see §85). Returns `{id, name, content_type, filesize, uploaded_at}`. | Core view, used by the frontend; the upload path itself is not on a documentation page |
| Store on the Area | Write `picture` = `/api/image/serve/<id>/512x512`, the value the native dialog stores | Same value as native |
| Preview | `<img>` of that URL; the serve view is public (`requires_auth = False`) | Supported |
| Select an existing image | Media-source browse of `media-source://image_upload`. Children carry the image `id` and a `/api/image/serve/<id>/256x256` thumbnail. | Core media source; the browse command's authorization is **not verified** |
| Replace | Upload or select again, then write the new URL | Supported |
| Clear | Write `picture: null` | Supported |
| Persist across restart | Area registry storage holds the URL; `image_upload` storage holds the file under `config/image/<id>/` | Core-managed; BehavesWell touches no storage file |
| Crop | Native uses Home Assistant's internal image-cropper dialog | **No supported equivalent.** Would need a cropping library (a new dependency) or upload without cropping |

**Finding:** upload, store, preview, replace, clear and restart persistence are achievable with
supported Core endpoints. *Select an existing image* needs the browse command's authorization verified
before it is claimed. Cropping is not available without a new dependency. The full lifecycle has not
been exercised on HA-DEV, so **no picture support is claimed**.

## 82. Label, Floor, Icon and Alias controls

- **Floor and Labels.** These reuse the DL-172 combobox (search, keyboard, touch, theme tokens), single
  for Floor and multiple with removable chips for Labels.
  - Creating a new Floor or Label inline is native behaviour (`config/floor_registry/create`,
    `config/label_registry/create`, both admin). It is excluded unless the Owner asks.
- **Aliases.** A repeated text input with a remove button and an *Add alias* action.
- **Icon.** The native searchable picker relies on Home Assistant's internal icon index and element.
  - The smallest supported option is a text field taking `mdi:` names, with a live preview.
  - Searchable selection needs either the internal `ha-icon-picker` (unsupported) or a shipped MDI
    name index, a large static asset to keep in step with MDI releases.
  - This is an Owner decision (§84).

## 83. Comparison and recommendation

| Criterion | A — native dialog | B — BehavesWell modal | C — native page navigation |
|---|---|---|---|
| Experience | Best when it works | Matches the intended flow; stays in BehavesWell | Two extra steps; household stranded |
| Supported APIs | No (internal event and tag) | Yes (admin WebSocket commands, DL-149 Tier 1) | Yes |
| Field completeness, Area | Full | Name, icon, Floor, Labels, aliases, picture; sensors preserved but not editable | Full |
| Picture | Full | Upload, preview, replace, clear; no crop; media selection pending verification | Full |
| Native identity | Preserved | Preserved; `area_id` returned directly | Preserved |
| Authorization | HA-enforced | HA-enforced; no BehavesWell proxy | HA-enforced |
| Return navigation | Only when the dialog was already loaded | Inherent | None |
| Accessibility | Native | BehavesWell must provide it: focus trap, Escape, labelled dialog | Native |
| Maintenance risk | High; can break silently in any release | Moderate; only versioned Core commands | Low |
| Version compatibility | Unversioned | Core WebSocket commands, stable since Areas gained these fields | Stable |
| Gold / Platinum | Unsupported dependency | Consistent; adds UI the guide must document | Consistent |
| Complexity | Low code, high fragility | Moderate: one modal, picture upload, three pickers | None |

**Places — recommend Option B, with Option C kept as the fallback.**

- **Fit with existing decisions.** It is DL-149's accepted Tier 1 mechanism, applied to update as well
  as create. It keeps Home Assistant as the only Area registry and preserves the sensor preferences by
  omission.
- **Return to Places.** Returning is inherent, which is the Owner's stated experience.
- **Fallback.** An *Open in Home Assistant* link inside the modal keeps everything the modal omits
  reachable: sensors, cropping and inline Floor or Label creation.

**People — recommend Option C, improved, not Option B.**

- **Why not a modal.** Native Person editing includes login and user management, which DL-149 forbids
  BehavesWell from performing. A partial modal would split one native experience in two.
- **Edit Person.** The pencil can open `/config/person/edit/<person_id>`, which opens the native
  dialog directly. This is an undocumented internal route, so it falls back to the People page.
- **Add Person.** Uses the People page.
- **Returning.** It stays manual.
- **Timing.** This is for Slice 3; nothing is implemented now.

## 84. Owner decisions

1. **Places approach:** Option B (recommended), A (not recommended, unsupported) or C (current).
2. **Edit route scope:** may Option B *update* existing Areas? DL-149 traces *create*. Update uses the
   same command family and authorization, but the Owner should confirm it as within DL-149 or record it.
3. **Icon control:** text and preview (smallest), a shipped searchable MDI index, or keep icon editing
   native through *Open in Home Assistant*.
4. **Picture:** accept upload without cropping, add a cropping dependency, or keep pictures native-only.
   If media selection is wanted, it is gated on verifying the browse command's authorization.
5. **Inline Floor and Label creation:** in or out of the modal.
6. **Area deletion:** in the modal, or native only.
7. **People:** Option C improved (recommended), or a person-only modal of name, picture and device
   trackers with login left native (needs no ADR change), or a full modal (needs a DL-149 amendment;
   not recommended).
8. **Listing pencil removal** (recorded above): confirm it ships with the Places change.

## 85. Addendum (2026-12-10): native Area dialog trace and loading

The Owner asked for a trace of the four native Area files through dialog creation, display, saving and
closing. The question was whether BehavesWell can open the same dialog reliably, including when it has
not been loaded, and whether a supported mechanism can load it. Source was read at frontend tag
`20261125.5`, and compared against the bundle HA-DEV actually serves. **Nothing was implemented.**

**Trace.**

| Step | Add Area | Edit Area |
|---|---|---|
| Trigger | `ha-config-areas-dashboard.ts`: the *Add* drop-down (`ha-dropdown` `@wa-select`) → `_handleCreateAction` → `_createArea()` → `_openAreaDialog()` | Dashboard card pencil → `_openAreaDetails(ev)`; `ha-config-area-page.ts`: pencil or menu → `_showSettings` → `_openDialog(entry)` |
| Parameters | `showAreaRegistryDetailDialog(this, {entry: undefined, createEntry: v => createAreaRegistryEntry(hass, v)})` | `{entry, updateEntry: v => updateAreaRegistryEntry(hass.callWS, area_id, v)}` |
| Dispatch | `show-dialog-area-registry-detail.ts`: `fireEvent(element, "show-dialog", {dialogTag: "dialog-area-registry-detail", dialogImport: loadAreaRegistryDetailDialog, dialogParams})`, where `loadAreaRegistryDetailDialog = () => import("./dialog-area-registry-detail")` | Same |
| Creation | `make-dialog-manager.ts` `showDialog()`: the dialog is imported only when `!(dialogTag in LOADED)`. `LOADED` is private to that module and filled only by `showDialog()` itself. The element is then created with `document.createElement`, given `hass` with `provideHass`, and appended to the app root's shadow root. By default the manager also pushes a history entry, so Back closes the dialog | Same |
| Display | `dialog-area-registry-detail.ts` `showDialog(params)` copies the entry into its own state and sets `_open`; it renders `ha-dialog` with *Create area* or *Update area* | Same; the sensor pickers and *Delete* appear only when editing |
| Saving | `_updateEntry()` calls `params.createEntry(values)` with name, picture, icon, Floor, labels, aliases and sensors, then `closeDialog()`. Errors stay in the dialog (`ha-alert`) | `params.updateEntry(values)`. *Delete* calls `deleteAreaRegistryEntry` **directly**, not through a parameter |
| Closing | `ha-dialog` `@closed` → `_dialogClosed()` → `fireEvent(this, "dialog-closed")`. The manager then removes its history entry and restores focus | Same |
| Preloading | Both pages call `loadAreaRegistryDetailDialog()` in `firstUpdated`. This **defines** the element but does **not** fill `LOADED` | Same |

**HA-DEV (2026.12.1) check.** HA-DEV serves `home-assistant-frontend` `20261125.5`, found in its
`app` and `core` bundles. The dialog is defined in one lazy chunk, `9484.<hash>.js`, which matches the
source: no occupancy field. Ten other chunks each contain a copy of the `show-dialog` helper. Their
`dialogImport` loads **24 build-specific chunks** through the bundler's internal runtime (`a.e(...)`),
then module `96181`. Chunk numbers, hashes and module numbers change with every frontend build, and
the modern and legacy builds differ.

**Can BehavesWell open it?**

- **Supported:** no.
  - The custom panel, Custom UI and *hass object* documentation name no `show-dialog` event, dialog
    registry or loader.
  - The Custom UI page says `ha-*` elements are not supported and "can change in any release".
  - The documented card helpers (`window.loadCardHelpers()`) open only the generic alert,
    confirmation, prompt and code dialogs. The documentation says they are available once the
    *dashboard* panel is loaded, so they are not guaranteed in a custom panel.
- **Technically possible, only conditionally.**
  - **How:** a light-DOM custom panel can fire `show-dialog` itself, but it cannot reference
    Home Assistant's import function. It would have to supply its own, which works only when
    `customElements.get("dialog-area-registry-detail")` is already defined. That is the case only after
    the household has opened the Floors & areas page or an Area page in the same tab since loading.
  - **On a fresh load it cannot work, and attempting it is unsafe:**
    - An import function that waits for the element stays pending. It then opens the dialog,
      with BehavesWell's parameters, when the household later visits the Areas page.
    - A rejecting one leaves a pushed history entry and an open-dialog record behind. Its rejection
      reaches the frontend's stale-build handler, whose behaviour here is not verified.
  - **Forced loading:** briefly navigating to the Areas page would force the load, but that is a
    workaround, not a mechanism.
- **Hard-coding the HA-DEV chunk path** would tie BehavesWell to one frontend build. It is rejected.

**Compatibility risks of any reuse.** All of these are internal and can change without notice:

- the tag name;
- the parameter shape (`createEntry`, `updateEntry`, `suggestedName`);
- the `LOADED` and history semantics;
- the dialog's own fields (the development branch already adds an occupancy sensor);
- the ongoing move of dialogs to the newer `params` model;
- chunk layout.

*Delete* inside the dialog also bypasses any BehavesWell callback.

**Documentation correction.** The *hass object* reference documents `callWS`, `fetchWithAuth`, the
`areas` and `floors` registries, and `user.is_admin`. This strengthens §80 – §81: Option B uses only
documented `hass` members plus Core's admin-gated commands.

**Recommendation unchanged (§83).** Reusing the native Area dialog is technically possible only when the
dialog happens to be loaded already, and it is not supported. It is not recommended, consistent with
DL-30 and DL-172. If the Owner nonetheless wants it, the only defensible form is a guarded fast path:
open the dialog only when the element is already defined, never supply a waiting or rejecting import,
and otherwise fall back to Option C. It would have to be recorded as an unsupported dependency with a
per-release check. **Option B remains the recommendation for Places.**

---

## Part X — Create/Update Area modal (2026-12-10)

The Owner approved Option B (§80, §83): one BehavesWell Create/Update Area modal for *Add Place* and the
Place-header pencil (Owner direction of 2026-12-10, *Create/Update Area Modal Implementation*, Issue
#226). The decision is recorded as **DL-173**. **Automated and headless-browser verification is not
Owner acceptance;** Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 86. Sources

Verified against Home Assistant Core 2026.12.1 and frontend 20261125.5 (HA-DEV), as in §78 and §85:

- **Area registry** (`homeassistant/components/config/area_registry.py`): `list` is open to any
  authenticated user; `create`, `update` and `delete` are `require_admin`. `update` passes only the keys
  sent, and `AreaRegistry.async_update` leaves every omitted field unchanged. A duplicate name is
  refused (`invalid_info`).
- **Floor registry** `list`; **Label registry** `list` and `create` (admin; name, icon, color as a theme
  name or hex, description), which returns the new `label_id`.
- **Image upload** (`homeassistant/components/image_upload`): `POST /api/image/upload`, authenticated,
  PNG, JPEG or GIF up to 10 MB; Home Assistant's own dialog stores `/api/image/serve/<id>/512x512`.
- **Developer documentation, *hass object*:** `callWS`, `fetchWithAuth`, `areas`, `floors`,
  `user.is_admin`.
- **Icons:** Material Design Icons 7.4.47 (Apache-2.0), pinned commit
  `9e04201d4557e729822fb57f62a316c3dea1d4a8`; Area suggestions from the frontend's
  `area_icon_suggestions.ts`.

## 87. Implementation

- `frontend/area-dialog.js`: the `htbw-area-dialog` element, a native `<dialog>` shown with
  `showModal()` in its own shadow root, appended once beside the panel's content so panel re-renders
  never remove it. Defined lazily by `defineAreaDialog()`.
- `frontend/area-form.js`: pure form logic: changed-fields-only updates, create payloads, validation
  (name required and unique, Floor and Labels still present), Label payloads, picture checks, and error
  classification.
- `frontend/area-dialog-view.js`: markup and styles for the Area and Label views.
- `frontend/api.js`: registry list, create and update calls, Label creation, and picture upload through
  `hass.fetchWithAuth`.
- `frontend/places.js` and `htbw-panel.js`: *Add Place* and the header pencil open the modal; listing
  cards lose the pencil; on save the panel re-reads the current view without navigating, so the selected
  Place, Room Setup edits, and vocabulary are kept. No router is added.
- `frontend/area-icons.js`: 151 icons generated by `scripts/mdi_icons/build_area_icons.py` from
  `scripts/mdi_icons/area-icons.json`; `NOTICE` credits it.

No backend Python changes; nothing is stored by BehavesWell.

## 88. Operation Security Declarations

Every write is Home Assistant's own operation under Home Assistant's own authority. The panel opens the
modal only for administrators; that is presentation only.

| Operation | Classification | Required authority | Enforcement | Audit |
|---|---|---|---|---|
| `config/area_registry/create` | Write (native Area) | Administrator | Core `require_admin` | Home Assistant's registry events |
| `config/area_registry/update` (changed fields only) | Write (native Area) | Administrator | Core `require_admin` | Home Assistant's registry events |
| `config/label_registry/create` | Write (native Label) | Administrator | Core `require_admin` | Home Assistant's registry events |
| `POST /api/image/upload` | Write (image store) | Authenticated user | Core `image_upload` | None in Core |
| Area, Floor, Label `list` | Read | Authenticated user | Core | None (read) |

No elevated identity, Steward grant, or BehavesWell permission is involved. Tests prove refusal handling
(`unauthorized`, `invalid_info`) keeps the modal open with every value.

## 89. Change-specific Quality Scale assessment

| Rule | Status for this change | Evidence |
|---|---|---|
| Gold `docs-supported-functions`, `docs-known-limitations` | Satisfied | User guide Places and Known limitations updated |
| Gold `exception-translations` | Not applicable | No backend error; panel strings in `strings.js` |
| Gold `devices`, `entity-*`, `icon-translations` | Not applicable | No entity or device (`PLATFORMS = []`) |
| Gold `repair-issues`, `diagnostics`, `reconfiguration-flow` | Unchanged | No new household-fixable failure |
| Silver `test-coverage` | Satisfied for changed behaviour | 24 Node tests for the modal, updated Places and panel tests, and `tests/test_area_icons.py` |
| Platinum `strict-typing` | Unchanged | No Python in the integration changed; strict mypy passes |
| Platinum `async-dependency`, `inject-websession` | Not applicable | No library; the panel uses the household's own session |

**Overall:** no regression, no tier claimed. **Platinum-aligned choices:** native registries as the only
store; changed-fields-only writes; theme tokens with fallbacks; no dependency, framework, or `ha-*`
element. **Gap:** the Quality Scale has no panel-UI rule; DL-172 and DL-173 govern it.

## 90. Limitations and validation record

1. **Bounded icon catalog** (151 icons). An existing icon outside it is kept and shown by name; a Label
   or Floor icon outside it is drawn with a generic icon.
2. **No cropping and no media-library selection** (DL-173 §7).
3. **Orphaned uploads.** A picture uploaded and then cancelled stays in Home Assistant's image store, as
   with Home Assistant's own dialog.
4. **Navigation.** Leaving through Home Assistant's sidebar with the modal open discards it without
   asking; browser Back leaves it open.
5. **Not in the modal:** Delete, related sensors, inline Floor creation (still on Home Assistant's page).
6. **Not runtime-verified.** Flows, light and dark themes, and a 360 px layout were exercised in a
   headless browser against a scripted `hass`; HA-DEV runtime validation is the Owner's.
7. **People parity** is future Slice 3 work under DL-149 (DL-173 §11).

**Validation record.** Gates are recorded in the #226 progress checkpoint.

---

## Part XI — Native Area icons and Places button consistency (2026-12-10)

After validating the Create/Update Area modal on HA-DEV (Owner runtime pass for Create area and Update
area), the Owner reported two visual discrepancies and clarified the rule (Owner direction of
2026-12-10, *Places Action Button Consistency and Native Home Assistant Area Icon Fidelity*, Issue
#226), recorded as **DL-174**. Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 91. Root causes

- **Buttons.** *Unmerge Place* and *Merge Places* used the legacy `.secondary` class (4 px radius,
  8 px × 16 px padding, `opacity` disabled state), while *Add Place* used `.button.accent` (pill radius,
  40 px height, Design System tokens). Two button systems were mixed in one toolbar.
- **Area icons.** The backend already returns each Area's native `icon` (`subjects._place`, in
  `htbw/places/list` cards and `htbw/places/get` `area`). The frontend ignored it: `placeCard` fell back
  to `subjectIcon("places")` whenever there was no picture, and `renderSubject` always drew
  `subjectIcon(route.destination)`. No backend change was needed.

## 92. Changes

- `frontend/area-icon.js` (new): `iconPath` and `areaIcon`, drawing an Area's `mdi:` identifier from the
  bounded Area catalog or the panel's own icons. Moved from `area-dialog-view.js`, which now imports
  it. A non-`mdi:` value, a malformed value, or an inherited object key draws nothing.
- `places.js`: `placeMedia` (picture, else native icon, else generic; Merged Places always generic)
  and `placeHeaderIcon`; the toolbar's *Unmerge Place* and *Merge Places* use `.button outlined`.
- `views.js`: `renderSubject` accepts a `subjectIcon` override, used by the Place header.
- `htbw-panel.js`: `.button.outlined` (color, transparent fill, neutral border; geometry inherited from
  `.button`), its disabled state, the native icon color, and `flex-wrap` on the title row below 600 px
  so the toolbar takes its own line (the existing rule's `width: 100%` had no effect without it).
- `scripts/mdi_icons/area-icons.json`: `car-2-plus`, `doorbell-video` and `food` added (154 icons), so
  every icon on HA-DEV's Areas is drawable.

Refresh needs no change: saving in the modal and Home Assistant's `area_registry_updated` event already
re-read `htbw/places/*`, which returns the live icon and picture. Nothing is cached.

## 93. Operation Security Declarations and Quality

No operation is added or changed; §75 and §88 stand. The change is presentation only, over data
already returned to every panel user (household users already received `icon` and `picture`). Quality:
no rule changes status (see `home-assistant-quality.md`, change assessment of 2026-12-10, DL-174).

## 94. Limitations and validation record

1. **Icons outside what the panel ships** show the generic Places icon. The native identifier is
   kept and never rewritten. Drawing any icon would need either Home Assistant's `ha-icon` (an
   undocumented `ha-*` element, excluded by DL-172 §1 without Owner approval) or an unbounded icon copy
   (excluded by DL-173 §6). All 19 icons in use on HA-DEV's Areas are drawable.
2. **The app's primary navigation bar** overflows horizontally at 360 px. This predates this change
   and is not Places content; the Places toolbar and cards do not overflow.
3. **Not runtime-verified.** Light, dark and 360 px layouts were checked in a headless browser against a
   scripted `hass`; HA-DEV runtime validation is the Owner's.

**Validation record.** Gates are recorded in the #226 progress checkpoint.

---

## Part XII — Native icon architecture and the Native-First Deviation Approval Gate (2026-12-10)

The Owner directed that native Home Assistant development standards are the default and that every
material deviation needs explicit Owner approval for its individual use case (Owner directive of
2026-12-10, *Native Home Assistant Icon Architecture Review, Bounded Remediation, and Permanent
Native-First Deviation Governance*, Issue #226), recorded as **DL-175** with the procedure in
`home-assistant-distribution-and-quality-standard.md` §6.2. The Owner also identified that BehavesWell
displays only its own curated icons. **No icon implementation was changed:** every complete rendering
option is a deviation (§97), so this Part is the decision package (§99). Slice 2 stays **PARTIAL OWNER
RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 95. Root cause and current icon inventory

Verified at `a8d5b81` (HA-DEV Core 2026.12.1, frontend `20261125.5`, MDI 7.4.47 on both sides).

| Module | Contents | Used for | Classification |
|---|---|---|---|
| `frontend/area-icons.js` (60 KB) | 154 MDI paths with keywords, generated by `scripts/mdi_icons/build_area_icons.py` from `area-icons.json` at a pinned MDI commit | The Area modal's icon picker (`area-dialog-view.js` `iconOptions` → `area-form.js` `filterIcons`) **and** all native icon display | BehavesWell-specific copy of MDI (Apache-2.0, `NOTICE`) |
| `frontend/mdi.js` (5 KB) | 21 MDI paths | Panel controls, domain icons in resource pickers, fallback | BehavesWell-specific copy |
| `frontend/area-icon.js` | `iconPath(icon)`: `mdi:` name → path from the two modules above, else `null`; `areaIcon()` | Place cards, Place header (`places.js` `placeMedia`, `placeHeaderIcon`); the modal's current icon, Labels, Floors (`area-dialog-view.js`) | BehavesWell-specific renderer |
| `frontend/icons.js` + `glyphs.js` | Visual Canon glyphs (Places, People, Assets, …) | BehavesWell subjects and the generic Places fallback | BehavesWell icons: additive, not native vocabulary |
| `frontend/combobox.js` `iconName` | Domain → icon table (`light` → `lightbulb`, …) | Resource-picker option icons | BehavesWell inference instead of the entity's own icon (finding, §98) |

**Root cause.** Display and selection share one bounded data set. `iconPath` resolves an identifier only
from `area-icons.js` or `mdi.js`; any other identifier, valid in Home Assistant, returns `null`, and
`placeMedia` / `placeHeaderIcon` then show the generic Places glyph (`subjectIcon("places")`). The curated
list is needed only for *suggestions* in the picker; nothing in display requires it. The coupling was a
BehavesWell implementation choice made under DL-173 §6 (which approved a bounded **picker**) and DL-174;
it was never an Owner-approved limit on **display**. It adds maintenance (catalog regeneration, licence
notice), and duplicates data Home Assistant already serves (§96).

## 96. How Home Assistant renders icons

Source read at frontend tag `20261125.5`; behaviour confirmed against HA-DEV.

- **`ha-icon`** (`src/components/ha-icon.ts`) takes `icon="prefix:name"`. For `mdi`, `hass`, `hassio`,
  `hademo` it reads the path from an IndexedDB cache (`hass-icon-db`, `src/data/iconsets.ts`), else finds
  the chunk from `iconMetadata` and fetches `${__STATIC_PATH__}mdi/<chunk>.json`; other prefixes resolve
  through `window.customIcons[prefix].getIcon` (custom icon sets, for example HACS ones); unknown prefixes
  fall back to legacy `iron-icon`. It renders `ha-svg-icon`.
- **Definition timing.** `ha-sidebar` imports `ha-icon`; `home-assistant-main` imports the sidebar
  asynchronously in `firstUpdated` (`webpackPreload`) without awaiting it before panels render. On
  HA-DEV the icon code is in 17 lazy chunks and in none of the start-up bundles (`app`, `core`,
  `custom-panel`). A custom panel may therefore render before `ha-icon` is defined; an element written
  earlier upgrades when it is.
- **Icon data.** Built by `build-scripts/gulp/gen-icons-json.js` (shape unchanged since May 2020) from
  `@mdi/svg`. HA-DEV serves, without authentication and with `Cache-Control: public, max-age=2678400`:
  `/static/mdi/iconMetadata.json` (3,752 bytes: version 7.4.47, 52 parts), 52 chunks of about 50 KB, and
  `/static/mdi/iconList.json` (520,223 bytes; 7,447 icons with keywords). Home Assistant's own icon picker
  (`ha-icon-picker.ts`) imports the same list into its bundle.
- **Documentation.** *Custom UI*: "The frontend has no public component library for custom cards";
  "Nothing in the frontend repository lists `ha-*` elements as supported, or promises that they stay the
  same"; "they can change in any release"; "For anything else, like a picker or a form field, build or
  bundle your own." *Custom panel*: icons appear only as `sidebar_icon`. *Component architecture*: no
  third-party statement. The *hass object*, panel properties and card helpers offer no icon rendering.

| Interface | Classification |
|---|---|
| Area registry `icon` field (`config/area_registry/list`, `htbw/places/*`) | Supported public interface |
| `ha-icon`, `ha-svg-icon`, `ha-icon-picker` | Undocumented internal implementation |
| `/static/mdi/iconMetadata.json`, chunks, `iconList.json` | Undocumented internal implementation (build output served by Core's frontend) |
| `window.customIcons` | Undocumented internal extension point |
| `@mdi/js`, `@mdi/svg` (MDI, Apache-2.0) | Supported third-party dependency (not yet approved for a full copy) |
| `area-icons.js`, `mdi.js`, `area-icon.js`, `icons.js` | BehavesWell-specific implementation |

## 97. Options

| | A. Supported HA rendering interface | B1. Adapter: guarded `ha-icon` | B2. Adapter: HA-served icon data | C. Complete MDI bundled | D. Curated list for selection only |
|---|---|---|---|---|---|
| Supported status | **None exists** (§96) | Undocumented element; deviation | Undocumented static files; deviation; reimplements `ha-icon` lookup | Supported third-party library; competing renderer; material dependency | Structure, not a renderer: needs B1, B2 or C for display |
| HA compatibility | — | `ha-icon.ts` exists since February 2019 (52 commits since), no promise; per-release check | File layout unchanged since 2020, no promise; per-release check | Independent of HA; MDI version can lag HA's | — |
| Fresh browser load | — | May be undefined at first paint; upgrades when the sidebar chunk loads; needs a timeout fallback | Deterministic (plain GET) | Deterministic | — |
| Coverage | — | Exactly HA's: all MDI, removed-icon aliases, custom icon sets | All MDI in HA's version; no custom sets | All MDI in the bundled version; no custom sets | — |
| Picker / search | — | Display only | `iconList.json` could feed complete search (520 KB) | Bundled list (~0.5 MB) | Curated suggestions (DL-173 §6) |
| Size / performance | 0 | ~1 KB code; reuses HA's IndexedDB and HTTP cache | ~2 KB code; 3.7 KB + ~50 KB per chunk, browser-cached | ~2.6 MB added to the integration (now 1.6 MB), or a copy of HA's chunking | — |
| Licensing | — | None new | None new | Apache-2.0 (already credited) | Unchanged |
| Maintenance | — | Per-release check of one tag | Per-release check of one file layout | Periodic regeneration and version tracking | Catalog regeneration (unchanged) |
| Failure | — | Element absent → reported fallback | 404 / parse error → reported fallback | Missing identifier → reported fallback | — |
| Accessibility | — | Decorative, `aria-hidden` wrapper | Same as today | Same as today | Unchanged |
| Gold / Platinum | — | No Quality Scale rule; dependency on internals weighs against Platinum maintainability | Same, plus duplicated logic | Duplicates native data; heavier package | Neutral |

## 98. Recommendation

**D with B1**, as one isolated module:

1. Display: render a native identifier with `ha-icon` when it is defined (waiting briefly with
   `customElements.whenDefined`), else with the bundled path if there is one, else the generic Places icon
   **with the failure reported** (a console warning and a visually hidden note naming the identifier).
   Scope: Place cards, the Place header, and the modal's display of the current Area, Label and Floor
   icons. No other `ha-*` element.
2. Selection: the curated catalog stays the picker's **suggestions** (DL-173 §6); an Area's existing icon
   is always kept and displayed, never invalidated.
3. BehavesWell glyphs stay additive (`icons.js`).

B1 reuses Home Assistant's own renderer (exact fidelity, including custom icon sets and deprecation
aliases) with no duplicated logic; its risks are a fresh-load delay and an undocumented element. B2 is the
alternative if the Owner prefers deterministic loading over exact fidelity. C is not recommended:
largest, duplicates data Home Assistant serves, and can still lag Home Assistant's icon version.

**Separate finding (no action taken).** Resource-picker icons are inferred from the entity's domain
(`combobox.js` `iconName`) rather than taken from the entity's own icon (registry `icon`, device class,
icon translations). Showing native entity icons faces the same boundary (`ha-state-icon` is internal).
It needs its own deviation record and Owner decision if pursued.

## 99. Owner decision package

Deviation record for the recommended option (§6.2, A – P):

| | |
|---|---|
| A. Requirement | Display any native Area (and Label, Floor) icon identifier exactly as Home Assistant does; picker limits never limit display (DL-175 §5) |
| B. Native mechanism | `ha-icon` and Home Assistant's served MDI data (§96) |
| C. Evidence | Custom UI and panel documentation; `ha-icon.ts`, `iconsets.ts`, `gen-icons-json.js`, `home-assistant-main.ts`, `ha-sidebar.ts` at `20261125.5`; HA-DEV responses (§96) |
| D. Why native cannot be used as supported | No supported interface renders icons for a custom panel; `ha-*` elements are explicitly unsupported |
| E. Alternatives investigated | A (none), B1, B2, C, D (§97) |
| F. Proposed deviation | B1 within D, as in §98, in one module |
| G. Functional differences | Possible blank-then-icon on a fresh load; reported fallback if `ha-icon` is absent |
| H. Security | None: display only, no data written, no new network origin |
| I. Compatibility | Depends on the `ha-icon` tag and `icon` property; would break with scoped element registries |
| J. Maintenance | Check at each Home Assistant release (boundary re-verification); a test asserting the fallback path |
| K. Performance | No added payload; uses Home Assistant's caches |
| L. Gold/Platinum | No Quality Scale rule affected; recorded as a known dependency on internals |
| M. Required tests | Icon in and outside the catalog; picture precedence; fallback with report; icon change; fresh load (element defined late, never defined); light, dark, narrow; keyboard; no Area metadata mutation; the only `ha-*` element used is `ha-icon` |
| N. Owner approval | **Pending** |
| O. Scope of approval sought | Rendering native icon identifiers with `ha-icon` in the four displays above only |
| P. Renewed approval when | Home Assistant changes or removes `ha-icon`; any further display or `ha-*` element; a picker change |

**Decisions requested from the Owner:**

1. **Native icon display:** approve B1 within D as scoped in O; or choose B2; or C; or keep the current
   bundled-only display (recording the limitation as accepted).
2. **Icon selection:** confirm that the curated catalog remains suggestions only (DL-173 §6), or direct a
   separate decision on complete icon search.
3. **Resource-picker entity icons:** whether to open a separate deviation record (§98 finding).

## 100. Limitations and validation record

- `ha-icon`'s definition timing and fresh-load behaviour come from source and bundle inspection; they were
  not exercised in a logged-in browser against HA-DEV.
- The known defect (an icon outside the bundled set shows the generic Places icon) remains until the
  Owner decides; all 19 icons currently used on HA-DEV's Areas are bundled.

**Validation record.** Documentation only; no deployment. Gates are recorded in the #226 checkpoint.

---

## Part XIII — Native icon display through `ha-icon` (2026-12-10)

The Owner approved review Part XII §97 – §99, **Option D + Option B1**, as an explicit, narrowly scoped
DL-175 deviation (Owner direction of 2026-12-10, *Native Home Assistant Icon Rendering Remediation and
Explicit DL-175 Deviation Approval*, Issue #226), recorded as **DL-176**; its scope is in the UI patterns
("Approved deviation: native icon display through `ha-icon`"). Slice 2 stays **PARTIAL OWNER RUNTIME
PASS, OVERALL ACCEPTANCE PENDING**.

## 101. Implementation

- **Adapter** (`frontend/area-icon.js`, the only code that writes `ha-icon`):
  - `iconIdentifier()` accepts Home Assistant's `prefix:name` identifiers only.
  - `nativeIcon(icon, size, fallback)` returns, for a valid identifier, a decorative `span.native-icon`
    (`aria-hidden`, `--mdc-icon-size`) holding `<ha-icon icon="…">` and an interim icon: the bundled path
    when the panel ships it (`iconPath`), else the caller's fallback. Invalid values return the fallback
    and are reported to the console once per value; an absent icon is not reported.
  - `NATIVE_ICON_STYLE`: `ha-icon:not(:defined)` is hidden; once defined, the interim is hidden.
  - `watchNativeRenderer()`: once per page, `customElements.whenDefined("ha-icon")` and one
    `NATIVE_RENDERER_GRACE_MS` (15 s) timer, cleared on registration; if it fires, one console report.
    Called from the panel's `connectedCallback`.
- **Surfaces:** `places.js` `placeMedia` (cards) and `placeHeaderIcon` (header); `area-dialog-view.js` the
  Area icon field, Label options and chips (`iconOrFallback`), Floor field and options (`floorIcon` now
  keeps any valid Floor icon). The icon suggestions (`iconOptions`) and a new Label's icon field stay
  catalog-drawn. Both shadow roots include `NATIVE_ICON_STYLE`.
- **Unchanged:** the catalog and its generator (suggestions only), Area writes, the modal's fields and
  flows, Merged Place presentation, every other icon consumer. No backend change; nothing is cached.

## 102. Fresh-load and fallback evidence

Headless Edge with this change's frontend files and a scripted `hass`; a stand-in `ha-icon` (drawing a
distinct red ring) registered one second after first render:

| Case | Before registration | After registration | Console |
|---|---|---|---|
| Card, `mdi:sofa-single` (bundled) | bundled sofa shown, `ha-icon` hidden | `ha-icon` shown, interim hidden | none |
| Card, `mdi:unicorn-variant` (not bundled) | generic interim shown | `ha-icon` shown, interim hidden | none |
| Header, `mdi:unicorn-variant` | generic interim | `ha-icon` | none |
| Never registered | interim icons remain (bundled sofa; generic) | unchanged | one report after 15 s (unit-tested) |

Light, dark and 360 px layouts and the modal (Area field, Floor field, Label chip) were checked in
screenshots; focus order is unchanged and the icons are `aria-hidden`. The custom-element upgrade is the
browser's own mechanism, so no BehavesWell timer, listener, or retry drives recovery.

## 103. Resource-picker icons (read-only review; nothing changed)

- **A. What Home Assistant exposes.** An explicit entity icon through supported data: the entity
  registry's `icon` (household) and `original_icon` (integration), and the `icon` state attribute. Most
  entities set neither: their icon comes from icon translations (`icons.json`) by domain, device class,
  translation key and state, resolved by the frontend (`entityIcon` in `src/data/icons.ts` via
  `frontend/get_icons`; `homeassistant.helpers.icon.async_get_icons` in Core), both internal. Devices
  have no icon field.
- **B. Current behaviour.** `htbw/places/get` candidates carry `domain` and `label` only;
  `combobox.js` `iconName` maps domain, then capability, to a bundled icon. Explicit and translated
  entity icons are ignored.
- **C. Fallback.** A generic device icon is justified for devices; for entities the domain table only
  approximates Home Assistant's icon.
- **D. Deviation.** Yes, material: it re-implements native entity icon selection (DL-175 examples
  "replacing native selectors" and "reimplementing native icon rendering"). DL-172 §5 asked for each
  resource's icon "as Home Assistant's Related Sensors picker does", which uses the entity's own icon.
  It predates DL-175 and was never approved as a deviation.
- **E. Owner approval required.** Showing native entity icons needs either `ha-state-icon` or
  `ha-icon` on resource pickers (outside DL-176) plus, for translated defaults, Home Assistant's internal
  icon-translation lookup. Deviation record:

| | |
|---|---|
| A. Requirement | Resource-picker options and assigned resources show each entity's own Home Assistant icon |
| B. Native mechanism | `ha-state-icon` (entity icon resolution) and `ha-icon` |
| C. Evidence | `ha-state-icon.ts`, `src/data/icons.ts`, Core `helpers/icon.py`, `entity_registry.py` (`icon`, `original_icon`) at `20261125.5` / 2026.12.1 |
| D. Why native cannot be used as supported | No supported interface resolves or renders entity icons for a custom panel |
| E. Alternatives | (1) `ha-state-icon` with a state object; (2) backend sends `icon`/`original_icon`/state `icon` and `ha-icon` draws them, domain icons otherwise; (3) keep the domain table |
| F. Proposed deviation | Not proposed by the agent; for Owner choice among E(1) – E(3) |
| G. Functional differences | E(1) exact; E(2) exact for explicit icons, approximate otherwise; E(3) approximate |
| H. Security | Display only; registry icon fields are already visible to administrators |
| I. Compatibility | E(1) depends on `ha-state-icon`, its context consumers and `frontend/get_icons`; E(2) on `ha-icon` |
| J. Maintenance | Per-release verification as DL-176 |
| K. Performance | E(1) one icon-translation fetch per domain (Home Assistant's cache); E(2) none |
| L. Gold/Platinum | No Quality Scale rule; a further dependency on internals |
| M. Required tests | Explicit, translated and absent icons; fallback; no metadata mutation; scope of `ha-*` use |
| N. Owner approval | **Pending**; superseded by the §109 decision package |
| O. Scope | Resource pickers only |
| P. Renewed approval | Any change to the relied-on element or lookup |

## 104. Compatibility, quality and limitations

- **Risks:** `ha-icon`'s tag and `icon` property, its registration through Home Assistant's sidebar, and
  the global custom-element registry are internal; a scoped registry would leave the interim icons in
  place (safe, but not native). Checked at every frontend release (boundary standing obligation).
- **Quality Scale:** no rule covers custom panel UI, so no rule changes status; the dependency is
  recorded against Platinum maintainability (`home-assistant-quality.md`, DL-176 assessment).
- **Limitations:** the fresh-load sequence was exercised with a stand-in `ha-icon`; Home Assistant's
  real element on HA-DEV is the Owner's runtime validation. A well-formed identifier Home Assistant
  cannot draw is blank, as on Home Assistant's own pages.

**Validation record.** Gates and deployment are recorded in the #226 checkpoint. The Owner's runtime
acceptance of this implementation is recorded in §105.

---

## Part XIV — DL-176 Owner runtime acceptance and the resource-picker icon decision package (2026-12-10)

Owner direction of 2026-12-10, *Record Owner Acceptance of Native Icon Rendering and Advance to
Resource-Picker Icon Fidelity* (Issue #226). Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL
ACCEPTANCE PENDING**. Nothing in this Part changes code; the resource-picker remediation stops at the
DL-175 gate.

## 105. Owner runtime acceptance of DL-176 (commit `69124d7`)

The Owner's statement, quoted from that direction (§1, *Owner Runtime Acceptance*):

> "I have personally tested the native icon implementation in HA-DEV.
> OWNER RUNTIME ACCEPTANCE: PASS.
> The implementation meets the intended native icon behavior.
> Validated:
> 1. Native Home Assistant Area icons render correctly in Place cards.
> 2. Native Area icons render correctly in selected Place headers.
> 3. Native icons outside the curated BehavesWell suggestions display correctly.
> 4. The Create/Update Area modal displays the appropriate native icons.
> 5. Fresh browser loading works.
> 6. Merged Places retain their governed BehavesWell Places icon.
> 7. No icon-rendering problems were observed during the Owner's testing.
> This is Owner-observed runtime evidence, not merely automated test evidence."

Recorded against commit `69124d7f6aa2e8cf6275d58bc2e4dad9ec9a0c66`, **DL-176** and Issue #226. The Owner
directed: "Do not reopen the accepted implementation without a verified defect or compatibility issue."
This closes the §104 limitation that Home Assistant's real `ha-icon` on HA-DEV awaited the Owner's
validation. DL-176's scope is unchanged: the five surfaces, the one adapter, fresh-load recovery, the
fallback, curated suggestions, additive BehavesWell icons, and the per-release obligation
(`../architecture/home-assistant-boundary.md`). This acceptance is not acceptance of Slice 2 and does not
widen DL-176.

## 106. Resource-picker icons: root cause

- **Backend.** `custom_components/htbw/subjects.py` `_capability_candidates` sends each entity candidate
  as `domain` (the `entity_id` prefix) and `label`; `_device_candidates` sends `domain: None`. No icon
  metadata leaves the backend.
- **Frontend.** `frontend/combobox.js` `iconName(option, capability)` returns `DOMAIN_ICONS[domain]`,
  else `CAPABILITY_ICONS[capability]`, else `devices`; `mdiIcon()` draws it from the bundled `mdi.js`
  paths. Used for picker options (`combobox.js`) and assigned resources (`vocabulary.js`
  `icon: iconName(info, group.capability)`).
- **Effect.** An explicit household icon, an integration's icon, and Home Assistant's translated
  defaults (by translation key, device class and state) are all ignored; every switch is a light bulb.
  Friendly names are not used for icons, and that stays so.
- **HA-DEV impact** (read-only count of `core.entity_registry` on HA-DEV, 2026-12-10; light, switch,
  cover, climate, media_player, weather, calendar, assist_satellite, event, sensor, todo): 546 entries;
  0 with a household `icon`; 85 with an integration `original_icon` (18 distinct identifiers, for example
  `mdi:speaker`, `mdi:counter`, `mdi:home-thermometer-outline`); 400 with a `translation_key`; 212 with a
  device class. Most native icons on this home therefore come from icon translations, not from an
  explicit identifier.

## 107. Home Assistant's precedence

Home Assistant frontend `20261125.5`, `src/data/icons.ts` and `src/components/ha-state-icon.ts`, with
Core 2026.12.1 `helpers/entity_registry.py` and `helpers/icon.py`:

| Tier | Source | Where Home Assistant resolves it |
|---|---|---|
| 1. Explicit entity icon | Entity registry `icon` (set by the household) | `ha-state-icon` override, then `entityIcon` |
| 2. Integration-provided icon | The entity's `icon` state attribute (an integration's `_attr_icon`, stored as registry `original_icon`); otherwise the integration's `icons.json` entry for the entity's `translation_key` and state | `ha-state-icon` override; `getEntityIcon` via `frontend/get_icons` (platform) |
| 3. Device-class default | Home Assistant's built-in state rules (`stateIcon`), then the domain's `icons.json` entry for the device class and state | `getEntityIcon` via `frontend/get_icons` (component) |
| 4. Generic domain fallback | The domain's `icons.json` default (`_`), then `domainIcon` | `getEntityIcon`, `domainIcon` |

A higher tier always wins; a type-based icon never replaces an explicit one. Devices have no icon field
(Home Assistant's device picker shows the integration's brand image, not a Material Design icon), so
the generic device icon for device candidates, multifunction devices included, stays as it is.

## 108. Supported and unsupported mechanisms

| Mechanism | Status | Use |
|---|---|---|
| Entity registry `icon`, `original_icon`, `translation_key`, device class (`er.async_get`) | Supported Core data | Tier 1 – 2 identifiers, and the keys tiers 2 – 4 need |
| `icon` state attribute (`hass.states`) | Supported Core data | Tier 2 identifier |
| `homeassistant.helpers.icon.async_get_icons` | Internal: not in Home Assistant's developer documentation for consumers; serves the frontend's `frontend/get_icons` | Would give tiers 2 – 4 from icon translations |
| `frontend/get_icons` WebSocket command | Internal to the frontend | Same |
| Built-in state rules (`stateIcon`) | Frontend code, no interface | Part of tier 3 |
| `ha-state-icon` | Internal element; consumes four frontend contexts (formatters, config, connection, entities) | Resolves and draws all four tiers exactly |
| `ha-icon` | Internal element, approved only for the five DL-176 surfaces | Draws any identifier |
| Bundled paths (`mdi.js`, `area-icons.js`) | Supported (BehavesWell's own) | Draws only icons the panel ships; extending them for this would be a new icon catalog, which the direction excludes |

**Conclusion.** Supported data can name tier 1 – 2 icons, but nothing supported can draw an arbitrary
identifier in a picker (that needs `ha-icon` beyond DL-176, or `ha-state-icon`), and tiers 2 – 4 from
icon translations need Home Assistant's internal lookup. No fully supported approach exists, so under
DL-175 the implementation stops here; DL-176 is not approval for it.

## 109. Decision package (supersedes the §103 record)

| | |
|---|---|
| A. Requirement | Resource-picker options and assigned resources show each entity's own Home Assistant icon, in Home Assistant's precedence (§107); the picker is otherwise unchanged |
| B. Native mechanism | `ha-state-icon` (Home Assistant's entity icon resolver and renderer) |
| C. Evidence | §106 – §108; sources at frontend `20261125.5` and Core 2026.12.1 |
| D. Why native cannot be used as supported | No supported interface resolves or draws entity icons in a custom panel; `ha-*` elements are unsupported (Custom UI documentation, review §96) |
| E. Alternatives | **(1)** `ha-state-icon` given the entity's state object, behind the DL-176 pattern (one adapter; the current domain icon as interim while unregistered). **(2)** Extend DL-176's `ha-icon` adapter to resource pickers; the backend adds `icon`, then `original_icon` / state `icon`, to each candidate; the domain table stays for entities without one. **(3)** As (2), plus the backend resolves tiers 2 – 4 through `helpers.icon.async_get_icons`. **(4)** Keep the domain table and approve it as the deviation |
| F. Recommendation | **E(1)**: the only option that matches Home Assistant on every tier (state-dependent icons included) without copying its rules or data; it is the same kind of dependency DL-176 accepted. E(2) is the fallback choice if the Owner prefers not to add a second element: exact for 85 of 546 entities on HA-DEV, approximate for the rest. E(3) re-implements frontend resolution (the `stateIcon` rules stay missing) on an internal helper, so it is not recommended |
| G. Functional differences | E(1) exact; E(2) exact for tiers 1 – 2 only; E(3) close, minus state rules; E(4) approximate |
| H. Security | Display only; no write; registry icon fields and state objects are already available to the panel's administrators and users through `hass` |
| I. Compatibility | E(1): the `ha-state-icon` tag and `stateObj` property, its four Lit contexts reaching the panel's shadow root, its registration (not yet verified as loaded before the panel; the interim icon covers that), and `frontend/get_icons`. E(2): DL-176's `ha-icon` risks on two more surfaces. E(3): E(2) plus an internal Core helper |
| J. Maintenance | DL-176's per-release obligation extended to the new surface (and, for E(1), to `ha-state-icon`) |
| K. Performance | E(1): Home Assistant's own cached icon-translation fetch per domain; E(2): none; E(3): one backend lookup per candidate list |
| L. Gold/Platinum | No Quality Scale rule covers panel UI; recorded against Platinum maintainability as for DL-176 |
| M. Required tests | Explicit icon; integration icon; device-class icon; domain fallback; no metadata; unavailable state; multifunction device; identifier preserved; light and dark; narrow; renderer unregistered, late, never; existing selection behaviour (eligibility, Area filtering, Show All, Label filtering, selected-resource exclusion, gray X, dropdown arrow, keyboard, touch) unchanged; no vocabulary persistence change; `ha-*` scope scan |
| N. Owner approval | **Approved: E(1)** (Owner, 2026-12-10; DL-177, Part XV). Before that approval nothing was implemented |
| O. Scope | Resource-picker options and assigned-resource rows only; no picker redesign, eligibility, persistence or other icon consumer |
| P. Renewed approval | Any other surface, element or lookup; a material change to the relied-on element |

## 110. Limitations and validation record

- E(1)'s context and registration behaviour inside the panel is read from source, not exercised; an
  approved implementation verifies it first and keeps the domain icon as the interim.
- The HA-DEV counts are one home's registry and are evidence of impact, not of correctness.
- No code changed, so nothing was deployed. Gates and CI for this documentation commit are recorded in the
  #226 checkpoint.

---

## Part XV — Native entity icons in the Devices & Capabilities selectors (2026-12-10)

The Owner approved §109 **Option E(1)** as a new, individually approved DL-175 deviation (Owner direction
of 2026-12-10, *Native Resource-Picker Icon Fidelity and Explicit DL-175 Deviation Approval*, Issue
#226), recorded as **DL-177**; its scope is in the UI patterns ("Approved deviation: native entity icons
through `ha-state-icon`"). DL-176 is unchanged and does not cover this use case. Slice 2 stays **PARTIAL
OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 111. `ha-state-icon` data contract (frontend `20261125.5`, HA-DEV)

HA-DEV runs Core 2026.12.1 with frontend `20261125.5`; the element was read at that tag
(`src/components/ha-state-icon.ts`, `src/common/decorators/consume.ts`, `src/state/context-mixin.ts`,
`src/data/context/index.ts`, `src/data/icons.ts`) and in HA-DEV's served chunks.

- **Required:** `stateObj`, the entity's Home Assistant state object. Without it the element draws
  nothing (unless `icon` is given, which BehavesWell never sets). An entity ID alone is not enough.
- **Read by the element itself:** four Lit contexts (`formattersContext`, `configContext`,
  `connectionContext`, `entitiesContext`), requested with bubbling, composed `context-request` events
  and provided by Home Assistant's root element (`contextMixin`). The panel is registered with
  `embed_iframe=False`, so its shadow root is inside that tree.
- **Not required:** `hass`, domain, device class or integration metadata as separate inputs; the element
  takes them from the state object and the entity-registry context.
- **Resolution:** `icon` property, else the entity registry's `icon` (`entitiesContext`), else the state
  object's `icon` attribute; otherwise `entityIcon()` (translation key with the integration's icons,
  built-in state rules, device-class and domain icons, through `frontend/get_icons` and Home Assistant's
  own cache). Without the contexts it draws Home Assistant's domain fallback.
- **Registration:** not in Home Assistant's core or app bundles; a lazy chunk loaded by some Home
  Assistant pages (in HA-DEV's app bundle, the Map panel; other chunks that show entity icons also load
  it), not by the sidebar or a custom panel.

## 112. Implementation

- **Adapter** (`frontend/entity-icon.js`, the only code that writes `ha-state-icon`):
  - `entityIdOf()` accepts Home Assistant entity IDs (`domain.object_id`) only; devices and Labels never
    reach the element.
  - `entityIcon(option, size, fallback)` returns a decorative `span.entity-icon` (`aria-hidden`,
    `--mdc-icon-size`) holding `<ha-state-icon data-entity-id="…">` and the fallback; no icon, state or
    domain is written.
  - `hydrateEntityIcons(root, states)` gives each element the very object in `hass.states` (set only
    when changed), marks the wrapper `data-native`, and takes the object away when Home Assistant no
    longer has one. A value set before registration is handed over again through the element's setter.
  - `ENTITY_ICON_STYLE`: `ha-state-icon` is shown only with `data-native` and once `:defined`; the
    fallback is hidden only then. Both share one grid cell, so the row never shifts.
  - `watchEntityIconRenderer()` (once per page, one `whenDefined` and one cleared 15 s timer; one
    `console.info` if Home Assistant has not registered it) and `whenEntityIconRenderer()` (one promise
    per panel; re-hydrates once on registration).
- **Surfaces:** `combobox.js` gains `resourceIcons` / `iconOption` and `resourceIcon()` (the adapter with
  today's bundled icon as fallback); only `vocabulary.js` opts in, for the assigned-resource rows and
  the add selector. Room Interaction, Room Environment and Label selectors keep bundled icons.
- **Panel:** includes `ENTITY_ICON_STYLE`; hydrates after every render and every `hass` update.
- **Unchanged:** the backend and its candidate projection, eligibility, classification, Area filtering,
  Show all, Label filtering, selected-resource exclusion, availability filtering, search, keyboard,
  touch, gray X, drop-down arrow, Save, deletion, persistence, the DL-176 adapter and surfaces.

## 113. Evidence

Headless Edge with this change's frontend files, a scripted `hass` (synthetic entities: a light, a
switch with an explicit icon, an unavailable light, two sensors of one multifunction device by device
class, and a removed light), and a stand-in `ha-state-icon` that draws what it received, registered
one second after first render:

| Case | Before registration | After registration |
|---|---|---|
| Assigned light, switch with explicit icon, sensors | bundled icon shown, `ha-state-icon` hidden | `ha-state-icon` shown with Home Assistant's own state object (identity checked), fallback hidden |
| Unavailable light | bundled icon | `ha-state-icon` with the real `unavailable` state object |
| Removed light (no state object) | bundled bulb | bundled bulb (no `data-native`) |
| State change (switch turned on) | — | the new object is handed over; unchanged objects are not re-set |
| Never registered | bundled icons remain | unchanged |

Light, dark and narrow layouts were checked in screenshots: the icon cell is 24 px in both states; the
page's horizontal overflow at narrow width is the same with and without native icons (the primary
navigation, already known). Icon precedence, translation-key and device-class icons are Home Assistant's
own (§111) and are exercised by passing its state object unchanged; Home Assistant's real element on
HA-DEV is the Owner's runtime validation.

## 114. Compatibility, quality and limitations

- **Fresh load:** on a load straight into BehavesWell, Home Assistant has not loaded `ha-state-icon`,
  so the bundled icons remain until a Home Assistant page that loads it (the Map panel is verified from
  source; which other pages do is for the Owner's runtime check) has been opened in that browser
  session; the panel then upgrades in place. Loading it
  ourselves would need Home Assistant's private loaders or bundle names, which DL-177 excludes.
- **Risks:** the tag, `stateObj`, the four contexts, the lazy registration and the icon-translation
  service are internal; a change leaves the bundled fallback. Checked at every frontend release
  (boundary standing obligation).
- **Performance:** one element per rendered option (each selector lists its eligible resources, as
  before); state updates set only changed objects; Home Assistant caches icon translations.
- **Quality Scale:** no rule covers custom panel UI; recorded against Platinum maintainability
  (`home-assistant-quality.md`, DL-177 assessment). No tier is claimed.

**Validation record.** Gates, CI and deployment are recorded in the #226 checkpoint.

---

## Part XVI — Owner runtime result, Room Environment source icons, and Asset icon fidelity (2026-12-10)

Owner direction of 2026-12-10, *Record Owner Runtime Acceptance, Implement Native Room Environment Icons,
and Investigate Asset Intelligence Icon Fidelity* (Issue #226). Recorded as the ledger note *DL-177 Owner
runtime result* and **DL-178**. Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 115. Owner runtime result

After HA-DEV testing of the Devices & Capabilities resource-picker implementation (commit `f791959`) and
related commissioning UI, the Owner reported: "Everything else tests correctly." Recorded as **PASS FOR
TESTED FUNCTIONALITY**: the previously validated Places functionality and resource-picker interaction
(search, selection, gray X, drop-down replacement, Area filtering, Show All, Label filtering, Save,
Delete, persistence) are preserved and not reopened without a verified defect. It is not acceptance of
untested functionality or of Slice 2.

## 116. Room Environment source icons (DL-178)

**Gap.** Home Assistant's Sensors view shows each measurement entity's own icon (temperature, humidity,
dew point, CO₂, CO, formaldehyde, noise, pressure, ozone, particulates, mold indicators); each Room
Environment row showed a bundled category icon (thermometer, water-percent, else a generic icon).

**Implementation** (`frontend/places.js`, no backend change):

- `sourceIcon(purpose, source)` returns the DL-177 adapter's `entityIcon({ id }, 20, fallback)` for the
  source in use, with the row's existing bundled icon as the fallback; no source means the bundled icon.
- The source in use is the one the card already shows: a Physical Place's Temperature or Humidity row
  uses the pending choice, else the backend's `selected` (one commissioned source, or the native Area
  setting among several); other categories and a Merged Place use the single commissioned source. Several
  with none chosen, and *Not configured*, keep the bundled icon.
- The panel's existing hydration (after every render and `hass` update, once on registration) hands
  the element the entity's own state object; nothing new listens, waits or retries. The panel CSS gives
  the icon the row's existing icon colour.
- Unchanged: the source selector (its options keep bundled icons), source selection, values, units,
  native-setting notes, the backend projection, formulas, persistence and layout.

**Evidence.**

| Case | Result |
|---|---|
| Temperature, humidity, CO₂, noise (explicit icon), PM2.5 sources | each row carries `ha-state-icon` for its own source; Home Assistant's state object is passed unchanged (identity) |
| Pending choice among several Temperature sources | the row icon follows the chosen source before it is saved |
| Several sources, none chosen; *Not configured*; Merged Place with several | bundled category icon only |
| Unavailable source | real `unavailable` state object; Home Assistant draws it |
| Removed source (no state object) | bundled icon |
| Fresh load, late and never registration | the DL-177 adapter's behaviour (bundled icon until registration; upgrade in place) |
| Duplicates and listeners | one native icon and one fallback per row, sharing one cell; `places.js` adds no listener, timer or registry access |

Headless Edge with a stand-in `ha-state-icon` registered one second after first render confirmed the
switch from bundled to native icon on every row with a state object, the bundled icon on a removed
source, identity of the state object, and no console messages. Light, dark and narrow layouts were
checked: the icon cell keeps the row's 20 px icon geometry, and the narrow-width horizontal overflow is
the primary navigation's, unchanged (§113). Home Assistant's real element is the Owner's runtime check.

## 117. Asset Intelligence icon investigation

Read in the `asset_intelligence` repository (commit `07ddb86`), read-only:

| Question | Finding |
|---|---|
| A. Where the Asset icon is stored | Nowhere. Asset records hold no icon field; the icon is computed in Asset Intelligence's panel script (`frontend/panel_v5.js`, `_getAssetIcon(assetType, labels)`) each time a card is drawn |
| B. Explicit Asset property | No |
| C. Derived from Asset Type | Yes: substring rules on the free-text Asset Type (painting or the `artwork` device label → `mdi:image`; piano or instrument → `mdi:piano`; drawing → `mdi:draw`; sculpture → `mdi:shape`; otherwise `mdi:package-variant`) |
| D. Associated with a native entity | No. The Asset's own entity (`AssetRecordEntity`, a sensor on the Asset's device) has a fixed `_attr_icon = "mdi:archive"` for every Asset |
| E. Exposed through a supported Home Assistant interface | No. The Asset Type is exposed (the record entity's `asset_type` attribute and the device registry `model`), but the icon rule exists only in the panel script |
| F. Obtainable through BehavesWell's Asset capability | Only the entity's own icon: the Assets capability lists Asset Intelligence sensors on Asset devices (DL-170 G), and DL-177 shows the icon Home Assistant resolves for them, `mdi:archive` (or an icon the household set on that entity) |
| G. Stable Asset identifier | Preserved: entity unique ID `asset_intelligence_<asset_id>`, device identifier `(asset_intelligence, asset_id)`, `asset_id` attribute |
| H. Requires private storage | Reproducing the icon would need either Asset Intelligence's panel rule (private code) or a copy of it; no storage read helps, because no icon is stored |
| I. Authority boundary | The owning integration's entity icon (DL-178 §7). HTBW never requires Asset Intelligence (product disposition ADR); the future HTBW Asset Device (DL-158 Model B) owns its own Asset-derived entities and their icon translations |
| J. Display without duplicate metadata | Only if the owner exposes the icon on its entity; a BehavesWell copy of the rule would be an invented type-to-icon table and duplicate metadata, which the direction forbids |

## 118. Asset icon decision package (deferred by the Owner to Asset absorption, §123; nothing implemented)

No fully supported interface exposes the Asset icon today, so remediation is **not authorized** under
the current direction. Options:

1. **Asset Intelligence exposes the icon on its Asset entity** through Home Assistant's supported entity
   icon (an `icon` property from an explicit Asset icon, or icon translations keyed on the Asset Type).
   BehavesWell needs no change: DL-177 already displays the entity's resolved icon on the Devices &
   Capabilities surfaces. Requires work and a product decision in the Asset Intelligence repository
   (it changes that product's own entity icons). **Recommended** as the smallest native path.
2. **Wait for HTBW Asset absorption** (DL-158 Model B), where HTBW's own Asset Device entities carry
   governed icon translations. No interim change.
3. **Household sets an icon on each Asset entity in Home Assistant** (native, no code). DL-177 already
   shows it. An interim household workaround, not the owning integration's authority.

Rejected: a BehavesWell Asset Type-to-icon table; reading Asset Intelligence storage or panel code at
runtime; a duplicate Asset registry or migrated records.

## 119. Compatibility, quality and limitations

- The internal dependency is DL-177's, now on one more surface; its per-release obligation covers Room
  Environment (boundary contract). The fresh-load limitation of §114 applies unchanged.
- The Room Environment source selector's options keep bundled icons (not in DL-178's scope).
- Quality Scale: no rule changes status (`home-assistant-quality.md`, DL-178 assessment). No tier is
  claimed.

**Validation record.** Gates, CI and deployment are recorded in the #226 checkpoint.

---

## Part XVII — Room Environment acceptance, Merged Place resource discovery, and the Slice 2 acceptance inventory (2026-12-10)

Owner direction of 2026-12-10, *Record Room Environment Owner Acceptance, Resolve Merged Place Resource
Discovery, and Reconcile Remaining Slice 2 Acceptance* (Issue #226). Slice 2 stays **PARTIAL OWNER
RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 120. DL-178 Owner runtime acceptance

The Owner tested the Room Environment native icons in HA-DEV: "OWNER RUNTIME ACCEPTANCE: PASS. The
implementation meets the intended native Home Assistant icon behavior." Verified: Temperature,
Humidity, Dew Point, Carbon Dioxide, Carbon Monoxide, VOC, Formaldehyde, Ozone, Nitrogen Dioxide, PM1,
PM2.5, PM10, Noise, Pressure, and the air-Q Mold-Free Index each show their source's own icon. The
two-column presentation stays satisfactory. Recorded against commit `f730c1f` and DL-178 (ledger note).
It is not acceptance of untested functionality.

## 121. Merged Place resource discovery: the Kitchen speaker

**Observation (Owner).** In a Second-Floor Merged Place of Living Room, Dining Room and Kitchen, Media
vocabulary *Speakers*, Show All unchecked, the selector offered *Living Room Sonos* and *Living Room
Sonos Beam*; the Kitchen Sonos was missing. The Merged Place was since unmerged, so its stored
`area_ids` and vocabulary could not be inspected afterwards.

**Evidence.** HA-DEV registries were read without changes (`core.area_registry`, `core.floor_registry`,
`core.device_registry`, `core.entity_registry`; `core.config_entries` by domain, title and state only).
Live state is not persisted to storage, and no authenticated HA-DEV API session is available to this
agent.

| Question | Finding |
|---|---|
| A. Kitchen Sonos exists | Yes: `media_player.kitchen_sonos` (platform `sonos`), device *Kitchen Sonos*. A second entity, `media_player.kitchen_sonos_2` (platform `music_assistant`), has a device with no Area |
| B. Enabled | Yes: entity and device enabled, not hidden, no entity category; the Sonos entry is not disabled |
| C. Available | **Unverified.** Live state is not readable from storage |
| D. Qualifies for Media | Yes: a primary `media_player` entity in the entity registry (the Media rule has no other condition) |
| E. Effective Area | Kitchen, from its device; the entity has no Area of its own |
| F. Entity Area overrides device Area | No override. In Core 2026.12 an entity may hold its own Area only when it has its own name; this main entity has none |
| G. Merged Place holds all three Area IDs | Unverifiable after unmerge. All three Areas exist (`living_room`, `dining_room`, `kitchen`) on `second_floor`, and the backend takes the scope from the stored members that exist |
| H. Backend union | Yes: `_merged_place` passes every existing member Area to `_capability_candidates`, which marks `in_scope` by the entity's Area, else its device's (`_registry_pools`) |
| I. Frontend narrowing | Only by Show all, availability, selected Labels and the group's own members (`groupOptions` in `vocabulary.js`); never by Area name or integration |
| J. Selected-resource exclusion | Removes it from new choices only if it was already in the group; it then shows as an assigned row, not missing |
| K. Other filters | A Label filter cannot explain it: the *speaker* device Label tags all three Sonos devices alike. Availability can: an unavailable resource is never offered as a new choice (Owner decision, #226), with or without Show all |
| L. Show all reveals it | If unavailable, no (by design); if the scope were wrong, yes. That is the discriminating runtime check |
| M. Other capability families | Not reproduced in tests: Lighting and Carbon Dioxide follow the same union |

The two speakers offered match exactly the Living Room devices tagged *speaker*. *AppleTV-Living Room*
and the Music Assistant copies, also in Living Room and with no Label, were not offered. That pattern
fits either the *Speaker* Label filter being selected, or those entities being unavailable at the time.
Neither excludes the Kitchen Sonos unless it was itself unavailable or already in the group.

**Root cause: UNKNOWN, with no BehavesWell defect found.** The code path is verified correct against
HA-DEV's exact configuration: a main entity with no own Area, on a device in a member Area. The most
likely cause is that `media_player.kitchen_sonos` was unavailable when observed. Next read-only check
(Owner, HA-DEV): open Developer Tools › States for `media_player.kitchen_sonos` and note its state. Then
recreate the Merged Place and the Media selector, with and without Show All. If Show All does not offer
it either, availability is confirmed; if Show All offers it, scope is wrong, which would be a defect.
If it is unavailable, the household correction is the speaker's own connectivity (Sonos app or network);
no Area change is needed.

**Regression tests added** (no code change):

- `tests/components/htbw/test_merged_discovery.py`, against the Home Assistant harness:
  - the three-Area union for Media, Lighting and Carbon Dioxide;
  - device-Area fallback and entity-Area precedence (named entities);
  - available and unavailable members;
  - no-Area copies offered only under Show all;
  - no duplicates, stable identifiers and Labels;
  - persisted selection, then unmerge;
  - individual Place scope;
  - the same-Floor refusal;
  - non-administrator refusal and minimized reads.
- `tests/frontend/merged-discovery.test.mjs`: the panel's union offer without Show all, Show all
  widening, an unavailable member never offered, Label filtering, and selected-member exclusion.

## 122. Remaining Slice 2 acceptance inventory

An inventory only; it authorizes nothing. "Owner runtime" lists what the Owner has recorded; automated
results are not acceptance.

| Item | Requirement | Governing source | Current implementation | Automated verification | Owner runtime evidence | Remaining gap | Recommended next action |
|---|---|---|---|---|---|---|---|
| A | Merged Place configuration preserved through Merge and Unmerge | DL-125, DL-159, DL-162; #226 criterion "Room create and edit … preserved" | Merge distributes Area-bound items to member Rooms and holds the rest in the overlay; Unmerge distributes by destination | `test_merged_places.py` (distribution, unmerge preservation, ambiguous destinations); `test_merged_discovery.py` | Merge creation, Unmerge and same-Floor restrictions passed | Unmerge of a *commissioned* Merged Place (vocabulary, environment) not recorded as Owner-tested | Owner: commission a Merged Place, unmerge, check each member's Devices & Capabilities |
| B | Merged Place deletion and recovery safety | DL-162 residual; DL-166 §4; review §16, §34, §47, §54 (P-09) | Governed Unmerge is lossless; deleting the subentry from the integration page bypasses it (R-37) | Unmerge tests only | None | **Open Owner decision P-09** (recovery record is a persistence change; not authorized) | Owner decision on P-09 |
| C | Environmental Primary Authority for multiple sources and Merged Places | DL-62, DL-157, DL-171; review §59 | Physical Place Temperature/Humidity: native Area setting. Other categories and Merged Places: one source used, several listed, none chosen | `test_room_environment.py`; Room Environment frontend tests | Derived Room Environment and native icons passed | **Open Owner decisions** (review §59.1, §59.2): stored Primary Authority record; Merged Place authority | Owner decision; persistence change not authorized |
| D | Native Area creation/edit lifecycle | DL-149, DL-173, DL-174, DL-176 | Create/Update Area modal through native commands | Modal and native icon tests | Modal and native Area icons accepted | Duplicate-name rejection and failed-creation recovery not recorded as Owner-tested (#226 criteria) | Owner: create a duplicate Area name; check the native rejection is shown |
| E | Non-admin read and write authorization | #226 criterion; DL-109, DL-169; boundary | Writes admin-only in the backend; reads minimized | Authorization tests (vocabulary, merge, inventory, environment) | None recorded with a non-admin user | Owner runtime with a non-admin account | Owner: log in as a household user; read Places; confirm no write controls or candidates |
| F | Responsive layout and accessibility | ui-patterns §29 – §38, §40; DL-172 | Responsive cards; WAI-ARIA combobox | Markup tests; harness screenshots (light, dark, narrow) | Light/dark/narrow seen in icon checks | Known narrow-width horizontal overflow from the primary navigation (§113); no keyboard-only or screen-reader pass recorded; §40 gate not signed off | Bounded remediation of the navigation overflow, then a §40 gate review |
| G | Persistence after navigation, reload and restart | DL-171 §9 – §10; #226 criterion | Subentry storage through Core | `test_removed_vocabulary_stays_removed_across_navigation_reload_and_restart` and others | Vocabulary persistence and deletion passed | Restart not recorded as Owner-observed | Owner: after the next planned HA-DEV restart, recheck one Place |
| H | Remaining governance decisions | Review §27 (P-01 – P-10), §59, §118 | — | — | — | Open: P-06 geometry; P-07; P-09; §59 environmental authority; mold (§59.3). Asset icons deferred (§123) | Owner decisions, one at a time |
| I | #226 Slice 2 criterion: every Area discovered; Den's existing Room settings exposed without migration | #226 acceptance criteria | Places lists every Area and Merged Place; Den read in place | Places tests | Application shell, discovery and Den commissioning passed | Formal Slice 2 sign-off; §40 gate; Gold-gate items | After A – G, an Owner Slice 2 acceptance review |

## 123. Asset icon fidelity: deferred (Owner direction)

The Owner directed: "Defer Asset icon fidelity to the governed Asset absorption work." Recorded future
requirement: BehavesWell Assets must support an explicit, native-compatible icon identifier through
their governed Asset representation, preserving stable Asset identity and creating no duplicate Asset
registry. No temporary Asset Type icon mapping is implemented in BehavesWell Core; Asset Intelligence is
not modified; this is not a Slice 2 implementation requirement. §118's options 1 and 3 are not pursued.

**Validation record.** Gates and CI are recorded in the #226 checkpoint. No runtime file changed, so
there was no deployment.

---

## Part XVIII — Consolidated Owner runtime evidence and two commissioning UI corrections (2026-12-10)

Owner direction of 2026-12-10, *Consolidate Owner Runtime Acceptance Evidence and Correct Two
Commissioning UI Defects* (Issue #226). Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE
PENDING**.

## 124. Consolidated Owner runtime evidence

The full record, with each item's status (Owner accepted, automated verified, remediation required,
governance pending), is Issue #226 comment 7610163925. In summary, the Owner reported runtime PASS for:

- **Accepted:** the application shell (Slice 1, formal); global capability discovery; the Create/Update
  Area modal; the Merged Place Merge → Commission → Unmerge → Re-merge lifecycle, excluding the native
  Integration deletion/recovery path.
- **Accepted for tested behaviour:** Devices & Capabilities; Room Interaction; Room Environment; the
  native icons under DL-176, DL-177 and DL-178; Places UI conformity.

The Owner decided that native Area deletion stays in Home Assistant's own Area management (ledger note).
The Kitchen Sonos discrepancy (§121) was resolved through Home Assistant / Music Assistant Area
configuration. After the Owner's correction, the Media selector offered Kitchen Sonos, Living Room Sonos
and Living Room Sonos Beam without Show All; no BehavesWell change was needed.

## 125. Defect A: a Merged Place Save stayed blue after adding a resource

**Observed (Owner).** After removing two Shades and saving, Save went gray. After adding one Shade and
saving, *Saved.* showed but Save stayed blue. The save itself succeeded.

**Root cause (verified).** `groupDirty()` compared a card's assigned resources with the stored ones
position by position. A Merged Place's vocabulary is read back as the backend's union of its members'
groups (`commissioning.union_groups`): resources come back grouped by member Area, in member order, not
in the order the household added them. An added resource belonging to an earlier member Area is stored
earlier than it sits in the draft, so the comparison still saw a change. A removal keeps the relative
order, which is why Remove passed. The backend stored exactly what was sent. The backend test now pins
the stored member order (`test_merged_discovery.py`: saved Living, Kitchen, Dining → read Living,
Dining, Kitchen).

**Correction** (`frontend/vocabulary.js`, frontend only; no persistence change):

- `groupDirty()` compares assigned resources as a set (same members, same count). The household cannot
  order them, so order is never a change.
- `afterGroupSaved()` gives the saved card Home Assistant's stored order once it matches. A change made
  to that card while saving stays unsaved, and other cards keep their edits as before.
- Dirty state is still cleared only after the backend confirms the write and the Place is read again.

## 126. Defect B: the next resource selector needed a second click

**Observed (Owner).** After choosing a resource, the next search field had focus, but clicking it did
not open the list until focus left and returned.

**Root cause (verified).** The list opened only on `focusin` and on typing. After a choice
(`_chooseOption`, kind `gt`), the panel focuses the card's search field and closes its list. A click
on an already-focused field fires no `focusin`, so nothing opened. The picker's drop-down arrow and a
click elsewhere in a picker field only focused the input, with the same gap when it already had focus.
Reproduced in headless Edge with the real panel: before the fix, `openAfterOneClick=false` at every
step; after it, `true`, with keyboard selection unchanged and no console messages.

**Correction** (`frontend/htbw-panel.js`): `_openComboField()` opens a focused field's closed list,
filtered by what the field shows. A click on a search field, a click in a picker field and the
drop-down arrow call it. An open list is left open; a disabled or unfocused field is not opened (focus
does that). No timers, polling or new component; search, keyboard, touch, eligibility, scope, Show
All, Labels and selected-resource exclusion are unchanged.

## 127. Regression evidence and remaining Slice 2 gaps

- **Frontend** (`tests/frontend/room-setup-panel.test.mjs`):
  - Merged Place Remove, Add (earlier member), Replace and several Adds each return Save to gray, and
    a fresh read stays gray.
  - Individual Place Add, multiple Adds and Remove return Save to gray.
  - A failed save keeps the pending Add with a blue Save.
  - An edit made while saving stays unsaved.
  - Three resources in a row, each opened with one click on the focused field.
  - The drop-down arrow opens an already-focused picker; disabled and unfocused fields do not open.
  - The defect tests fail against the previous frontend files and pass with the corrections.
- **Backend** (`tests/components/htbw/test_merged_discovery.py`): a three-Area save, unmerge, and
  re-merge with the combined vocabulary, each resource once.
- **Remaining, not accepted by these tests:**
  - Merged Place deletion and recovery through native Integration configuration (P-09).
  - Environmental Primary Authority for several sources and Merged Places (§59).
  - Non-admin authorization runtime review.
  - A full keyboard and screen-reader review.
  - The narrow-width primary-navigation overflow.
  - Persistence after an actual HA-DEV restart.
  - Duplicate Area name and failure recovery checks.
  - The remaining governance decisions.
  - The formal Slice 2 acceptance review (§122).

**Validation record.** Gates, CI and deployment are recorded in the #226 checkpoint.

---

## Part XIX — Owner runtime PASS for the a337fb4 corrections; P-09 recovery decision package; Slice 2 gate reconciliation (2026-12-11)

Owner direction of 2026-12-11, *Record Owner Runtime Acceptance, Complete P-09 Merged Place Recovery
Decision Package, and Reconcile Remaining Slice 2 Acceptance Gates* (Issue #226). This is a governance and
architecture review only. No application code, storage, Repairs flow, HA-DEV configuration or deployment
changed.

- §128 records the Owner's statement.
- §129 – §137 are **Proposed**: they record no Owner decision and authorize no implementation.

Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**. Slice 3 has not started.

## 128. Owner runtime PASS: Merged Place Save and sequential selection

The Owner tested both corrections from commit `a337fb41abffa2970f395851694dd18fe22fa9bd` (§125, §126) in
HA-DEV and stated: "OWNER RUNTIME ACCEPTANCE: PASS."

- **Defect A (Merged Place Save).** The Owner verified that:
  - adding a resource succeeds;
  - the green *Saved* confirmation appears;
  - Save returns to gray and disabled;
  - removing resources and saving also returns Save to gray.

  "The prior dirty-state defect is resolved for the tested workflow."
- **Defect B (sequential selection).** The Owner verified that:
  - after selecting a resource, the next selector opens with one click;
  - no manual blur is required;
  - the household no longer needs to click elsewhere and return.

  "The prior sequential-selection defect is resolved for the tested workflow."

These are Owner-observed HA-DEV runtime results, recorded against commit `a337fb4`, Issue #226 and the
ledger note of 2026-12-11. They accept the tested workflows only.

The Owner's statement does not cover:
- Replace through the drop-down arrow;
- several Adds saved at once;
- a reload after saving;
- touch selection;
- keyboard-only selection.

Those parts of the §127 checklist stay automated evidence only. Every result consolidated in §124
stands.

## 129. P-09: what native Merged Place deletion does

**Evidence basis:**
- Repository `a337fb4`.
- Home Assistant Core 2026.11.0: the official test-harness source, read only.
- Core tag 2026.12.2, the HA-DEV version: `homeassistant/config_entries.py`,
  `homeassistant/components/config/config_entries.py` and `homeassistant/helpers/issue_registry.py`.

**What changed since §34 and §54:**
- Core 2026.12 also deletes issue-registry issues linked to a removed subentry
  (`issue_reg.async_clear_config_subentry`).
- `async_create_issue` accepts `config_subentry_id`.

No pre-delete or veto hook was added. Nothing in the source reviewed suggests one is planned.

| # | Question | Finding |
|---|---|---|
| A | What is observable after native deletion? | **The call chain:**<br>• `config_entries/subentries/delete` (`require_admin`) calls `ConfigEntries.async_remove_subentry` without asking the integration.<br>• `_async_update_entry` clears the subentry's device, entity and (2026.12) issue registry links.<br>• `_async_save_and_notify` then schedules each update listener as a task and a delayed save (`SAVE_DELAY` 1 s). 2026.12 also dispatches `ConfigEntryChange.UPDATED`.<br><br>**What BehavesWell sees:** its update listener reloads the entry, so the deletion is observable **only afterwards, and only while the entry is loaded**. Update listeners are registered with `async_on_unload`, so a disabled or failed entry runs no BehavesWell code.<br><br>**What does not exist:** an integration callback for subentry removal. |
| B | What is lost? | **The whole `merged_room` subentry:**<br>• its title (the household's name);<br>• `area_ids` (membership, in order);<br>• `unique_id` (the Merged Place identity, `merged~<hex>`);<br>• the overlay-held `assignments` (Room Interaction records and their default marks);<br>• `vocabulary` groups;<br>• `function_names`.<br><br>**What goes to the overlay:** `plan_place_save` stores a new item in the member Room of its native Area and uses the overlay only when no member Area owns it, for example a no-Area resource or one chosen under *Show all* from another Area. The overlay holds every household function name of the Merged Place.<br><br>**No registry links are lost:** BehavesWell creates no devices or entities for a Merged Place. |
| C | What survives independently? | Everything in the member Rooms' own `room` subentries:<br>• Area-bound vocabulary groups;<br>• Room Interaction records and default marks;<br>• each member's function names.<br><br>Native Areas, Floors, devices, entities and Labels are untouched. |
| D | Room Interaction and Room Environment effects | **Room Interaction:** overlay-held records and default marks are lost. The member Areas become individual Places at once (`merged_by_area` no longer lists them) and show their own records.<br><br>**Room Environment:** a Merged Place's environment is derived from its groups (`merged_environment`). No environmental authority is stored for a Merged Place (§59.2 is open), so only overlay-held sources are lost. A Physical Place's Temperature and Humidity authority is the native Area setting, which is unaffected. No window record exists. |
| E | Constituent relationships to reconstruct | Membership (`area_ids`, whose order sets the union order), the identity, and the name. The member Areas are free immediately, so before any recovery they can join another Merged Place, which a restore must detect. |
| F | Can the original subentry ID be restored? | **Mechanically:** `ConfigSubentry.subentry_id` is a dataclass field defaulting to `ulid_now`, and HTBW's undo path re-adds the original object.<br><br>**But:** re-adding after deletion is **not a documented restoration contract**. Not needed (G); not proposed. |
| G | Which references need remapping? | **None.** Identity is `unique_id`:<br>• `parse_merged`, the holders, the WebSocket commands and the panel all use the merged ID;<br>• no stored data references a Merged Place's subentry ID. At `a337fb4` it appears only in `commissioning._apply` (transient undo) and in diagnostics, which redact it.<br><br>A restore re-adds the original `unique_id` with a new Core-generated subentry ID, and `async_add_subentry` refuses a duplicate `unique_id`. |
| H | Can a recovery record exist before deletion? | **Yes.** It is refreshed from the live subentries at every setup, and every governed change reloads the entry (`_async_update_listener`), so the record exists before any deletion can happen. |
| I | Where should it live? | **Recommended:** a Storage helper (`homeassistant.helpers.storage.Store`, DL-151 decision tree: a growing structured governed record). **Alternative:** entry options, which DL-151 reserves for policy. See §130. |
| J | Its supported storage lifecycle | `Store` provides:<br>• versioned JSON (`version`, `minor_version`, a migrate function);<br>• `atomic_writes=True`;<br>• delayed saves flushed at shutdown;<br>• `async_remove`.<br><br>It survives restart. Core precedents: `person` and `zone`. |
| K | How is stale evidence detected? | Each record stores a fingerprint (SHA-256 of the subentry's canonical title, type, `unique_id` and data). At setup:<br>• a matching live subentry means the record is current;<br>• a differing one means the record is refreshed, because the live subentry is authoritative;<br>• an absent one means a suspected deletion.<br><br>**Changes made outside BehavesWell:** nothing can change a `merged_room` subentry, because it has no subentry flow and reconfigure is unsupported. Core deletion is the only external change. |
| L | How are duplicate recoveries prevented? | Four safeguards:<br>• one record and one Repairs issue per merged ID;<br>• Core's duplicate-`unique_id` refusal;<br>• a pre-restore check of exclusive membership;<br>• an idempotent fix flow: if the `unique_id` is already live, the flow ends as already restored. |
| M | Deletion while the Integration is disabled | **What happens:** the delete handler checks no entry state, so the deletion succeeds and no BehavesWell code runs.<br><br>**With the record:** it stays on disk and the deletion is detected at the next setup, after enabling.<br><br>**Without the record:** the configuration is unrecoverable (§34 D).<br><br>**Not covered:** deleting the whole HTBW entry, a deliberate integration removal (§130, rule 7). |
| N | After a restart | **With a record:** the record is on disk. The Repairs issue is non-persistent and is raised again from the record at every setup (DL-65: Repairs projects HTBW's state).<br><br>**If the restart comes before Core's delayed save:** the deletion was never persisted, the subentry is still present, and no issue is raised. That is correct. |
| O | How is recovery audited? | **Unresolved by architecture** (§54 question 8 unchanged): no DL-104 Change Record implementation exists. Interim proposal in §130 (bounded record-local events plus logging); Owner decision M-3. |
| P | Household authorization | **How:** a Repairs fix flow, which is administrator-only in Core (`require_admin(permission=POLICY_EDIT)`) like the native delete. An explicit menu choice is followed by a confirmation step.<br><br>**To verify before implementation:** whether the fix flow can identify the acting user for the audit event. |
| Q | How is recovery verified? | After the restore and reload, the live subentry's title, type, `unique_id` and data are compared with the record's fingerprint, and the DL-162 membership rules are re-checked. The issue clears only on a match. |
| R | If recovery fails partway | **Failure before anything is added:** a restore is one `async_add_subentry` call. If it raises, nothing is added, the record stays *missing*, the issue stays, and a `restore_failed` event is kept.<br><br>**Verification fails after the add:** the issue stays and reports it, and the record is never deleted.<br><br>**A Store write fails:** it is logged, and the live subentry still governs. |

**Native Room subentry deletion (new finding).** A `room` subentry can be deleted from the same
Integration page (`RoomSubentryFlow` is a supported subentry type), and that discards the Place's
vocabulary and Room Interaction records the same way. DL-166 §4 ("no supported removal path may silently
discard commissioning configuration") covers it. Whether P-09 also covers Room subentries is Owner
decision M-5. It is not assumed here.

## 130. Proposed durable recovery record and storage contract (not approved; not implemented)

**Authority.** Recovery authority is separated from normal authority:

| State | Authority |
|---|---|
| Normal operation | The active `merged_room` subentry (DL-162) |
| Recovery | The record: evidence for a *proposed* restoration only |
| Restored | The new active subentry again |

The record is **never read for ordinary behaviour**: no Place listing, panel query, discovery or Room
Interaction read uses it. It is not a configuration registry.

**Proposed contract** (a new persistence contract under DL-168 §9 and DL-169 §9; needs Owner approval,
decision M-2):

- **Storage and ownership.** A `Store` with key `htbw.merged_place_recovery` (file
  `.storage/htbw.merged_place_recovery`), `version` 1, `minor_version` 1, `atomic_writes=True`. It is
  owned by the household HTBW entry; the file names its `entry_id`.
- **Identity.** One record per merged ID (the subentry `unique_id`), never per subentry ID.
- **Schema:**

  ```json
  {
    "entry_id": "<household config entry id>",
    "places": {
      "merged~<hex>": {
        "state": "tracking",
        "subentry": {
          "subentry_type": "merged_room",
          "unique_id": "merged~<hex>",
          "title": "<household name>",
          "data": { "area_ids": ["<area>", "<area>"], "assignments": [], "vocabulary": [], "function_names": {} }
        },
        "last_subentry_id": "<ulid>",
        "fingerprint": "sha256:<hex>",
        "recorded_at": "<ISO-8601 UTC>",
        "missing_since": null,
        "events": [{ "at": "<ISO-8601 UTC>", "kind": "detected", "detail": "<code>" }]
      }
    }
  }
  ```

  - `state` is `tracking` or `missing`.
  - `data` is an exact copy of the subentry's data.
  - `events` is bounded to the most recent 20, of the kinds `detected`, `restored`, `restore_failed`,
    `verification_failed` and `discarded`.
- **Atomicity.** Each file write is atomic. The config entries file and the Store cannot be written
  together, so correctness comes from reconciliation at setup (§129 K), not from a joint write.
- **Update triggers.** At every setup, each live Merged Place is refreshed. A governed Unmerge
  **removes its record before** applying the unmerge:
  - if the unmerge then fails and rolls back, the next setup recreates the record from the live
    subentry;
  - a governed unmerge therefore never looks like a deletion.
- **Recovery trigger.** A record exists while its merged ID has no live subentry. The record becomes
  `missing` (with `missing_since` and a `detected` event), and the Repairs issue is raised.
- **Retention.**
  - A `tracking` record lives as long as its subentry.
  - A `missing` record lives until the household decides; it never expires, because recovery must be
    lossless.
  - Ignoring the issue in Repairs keeps the record.
- **Cleanup.**
  - **Restore:** returns the record to `tracking`.
  - **Remove permanently:** deletes the record. The audit trail is subject to M-3.
  - **Deleting the HTBW entry:** `async_remove_entry` removes the Store (M-6).
- **Migration.** A new store, with no change to subentry data. The first setup after the upgrade builds
  the records from the existing subentries. **A Merged Place deleted before the upgrade is not
  recoverable** (M-7).
- **Audit (interim, M-3).** The bounded `events` list, plus a log line for detection, decision and
  outcome. The record would serve as the DL-104 Change Record source once one exists. It is not a
  substitute for one.
- **Diagnostics.** Record count and states only; IDs redacted.
- **Failure handling.** If the Store cannot load, BehavesWell still sets up (the subentries govern). It
  logs the failure and raises no deletion issue, because it cannot prove a deletion. It never guesses.

## 131. Proposed Repairs workflow

- **The issue.**
  - Domain `htbw`, issue ID `merged_place_deleted_<hash of merged ID>`.
  - Linked to the household `config_entry_id` only. The deleted subentry cannot be linked, and Core
    2026.12 deletes subentry-linked issues.
  - `is_fixable=True`, `is_persistent=False` (raised again from the record), severity `warning`.
  - Placeholders: the Place name, its member Area names, and the number of recoverable items.
- **Fix flow.** A `repairs.py` platform (`async_create_fix_flow`) returns a `RepairsFlow` whose first
  step is a menu (Core precedent: `esphome/repairs.py`, `async_show_menu`).
  1. **Explanation**, for example: "*Great Room* was removed from the BehavesWell integration settings.
     Its Areas (Living Room, Dining Room, Kitchen) are unchanged and now appear as separate Places.
     Settings stored in each Area's own Place were not affected. A recovery copy holds the Merged
     Place's name, its Areas, and 3 resource assignments and household names that belonged only to the
     Merged Place." Choices: **Restore Merged Place** or **Remove permanently**.
  2. **Restore.**
     - It first re-checks the DL-162 rules: every Area still exists, they share one Floor, none belongs
       to another Merged Place, and the name is free.
     - If they pass, a confirmation states the consequences: the Areas become one Place again, and the
       recovered items return.
     - It then calls `async_add_subentry` with the original `unique_id` and verifies the result (§129 Q).
     - If a rule fails, the flow ends with the reason. Evidence and issue stay, so the household can fix
       the cause and retry.
  3. **Remove permanently.** A confirmation lists exactly what is lost (the overlay-held items, and the
     name and membership), then deletes the record. The Areas' own settings are kept. To keep the
     overlay items in member Places, the flow advises **Restore** and then the governed **Unmerge**.
- **Recommended boundary.** Repairs restores or finally removes. **Distribution stays in the accepted
  BehavesWell Unmerge** (DL-162 destinations, never guessed), so no second unmerge interface is built
  (M-4).
- **Nothing happens without a choice.** No path restores, discards or distributes automatically.
  Ignoring the issue in Repairs is not removal.

## 132. Proposed P-09 acceptance criteria (none passes; nothing is implemented)

| # | Criterion | Proposed verification |
|---|---|---|
| 1 | Normal Merge and Unmerge unchanged | Existing `test_merged_places.py` and `test_merged_discovery.py` pass unchanged; a governed unmerge leaves no record and raises no issue |
| 2 | Evidence exists before deletion | After create and after each save, the record matches the live subentry (fingerprint) |
| 3 | Deletion detected | `async_remove_subentry` while loaded: after the reload, the record is `missing` and one fixable issue exists |
| 4 | Commissioned vocabulary survives | Member Room subentries are byte-identical before and after deletion; overlay groups are in the record |
| 5 | Area relationships survive | The record's `area_ids` equal the deleted subentry's, in order |
| 6 | Native Area records unchanged | The Area, Floor, device and entity registries are equal before and after deletion and recovery |
| 7 | Explicit authorization | No restore or removal without a completed fix-flow choice; the issue persists across reloads until then |
| 8 | Restoration recreates the logical Place | Restored title, type, `unique_id` and data equal the record; the Place lists with its union vocabulary as before |
| 9 | No duplicate Merged Places | A second restore, or a restore while the ID is live, adds nothing |
| 10 | No duplicate vocabulary | After restoring, each resource appears once per group (the union check) |
| 11 | Survives restart | Delete, restart the harness entry from stored state, and the issue reappears from the record |
| 12 | Survives reload | Delete, reload, and the record and issue remain |
| 13 | Disabled-Integration deletion | Disable, delete the subentry, enable, and it is detected at setup. Owner HA-DEV check |
| 14 | Failed recovery keeps evidence | A refused restore (Area now merged elsewhere, or Floor changed) keeps the record and issue, with a `restore_failed` event |
| 15 | Recovery is verifiable | A mismatch after restoring keeps the issue with `verification_failed` |
| 16 | Final removal is deliberate and audited | Removal requires the confirmation step and leaves the M-3 audit trail |
| 17 | No Production change | HA-DEV only; Production unchanged (#224) |

Each needs an automated test in the official harness and, where marked, Owner runtime acceptance in
HA-DEV. The M-5 scope, if approved, adds the same criteria for Room subentries.

## 133. Native-First deviation assessment (DL-175 §6.2)

| Need | Mechanism | Interface class | Deviation |
|---|---|---|---|
| Merged Place representation | Config subentry (unchanged, DL-162) | Supported public | None |
| Recovery evidence | `homeassistant.helpers.storage.Store` | Supported public helper (Core `person`, `zone`) | None against Home Assistant. A **repository persistence change** needing Owner approval (DL-168 §9) |
| Household explanation and choice | Issue registry and a Repairs fix flow | Supported public (Core `esphome`, `hassio`) | None |
| Restore | `ConfigEntries.async_add_subentry` with the original `unique_id` | Supported public | None |
| Original subentry ID reuse | `ConfigSubentry(subentry_id=…)` | Undocumented as a restoration contract | **Not proposed** |
| Pre-delete veto or interception | None exists | — | **Not attempted.** Detection after deletion is the supported boundary |

No unsupported lifecycle hook, private storage access, unsupported frontend API, competing configuration
registry, or alternative to Repairs is proposed. The design judgement the Owner must still make is
whether a non-authoritative copy of configuration in a Store meets "no competing live configuration
registry" (M-1). The rules in §130 that keep it a copy:

- never read for behaviour;
- refreshed only from the live subentry;
- never restored without a choice.

## 134. Gold/Platinum implications (no compliance claimed)

| Rule (tier) | Effect if P-09 is implemented | Evidence needed |
|---|---|---|
| repair-issues (Gold) | Adds an actionable, fixable issue for a standing loss; nothing transient | Harness tests for raise, re-raise and clear |
| diagnostics (Gold) | Adds a recovery-record summary, redacted | Diagnostics test |
| config-entry-unloading (Silver) | Unchanged; no new listener outside `async_on_unload` | Existing tests |
| docs-removal-instructions (Bronze) | The user guide must say removing HTBW removes the recovery store (M-6) | Doc update |
| stale-devices (Gold) | Still exempt; no devices | — |
| test-coverage (Silver; 100 % as Platinum north star) | The new Store and Repairs modules need full branch coverage | Harness coverage (not re-measurable in WSL today: pytest-cov absent) |
| strict-typing (Platinum) | A typed `Store[RecoveryData]`; strict mypy | mypy gate |
| runtime-data (Bronze) | The record cache in `entry.runtime_data` | Tests |

Configuration lifecycle, reload, removal, recovery, error handling and security are covered by §129 –
§132: admin-only flows, no new WebSocket write, and Production untouched.

## 135. Remaining Slice 2 acceptance matrix

Supersedes §122 and §127's status lists; their history stands.

| # | Gate | Governing requirement | Current implementation | Automated evidence | Owner runtime evidence | Remaining gap | Implementation required | Owner approval required | Recommended next action |
|---|---|---|---|---|---|---|---|---|---|
| P-09 | Merged Place deletion and recovery | DL-162; DL-166 §4; DL-168 §9 | Unmerge lossless; native delete bypasses it | Unmerge and rollback tests only | Lifecycle excluding native delete (§124) | No recovery record or Repairs flow | Yes (§130, §131) | Yes: M-1 – M-7 | Owner decisions on this package |
| A | Environmental Primary Authority, several sources | DL-62, DL-157, DL-171; §59.1 | Native Area setting for Temperature and Humidity; other categories show one source or list several | `test_room_environment.py`; frontend | Derived Room Environment and native icons PASS | No stored Primary Authority record or schema | Yes | Yes (§59.1; persistence change) | Owner decision on §59.1 |
| B | Environmental authority, Merged Places | DL-157; §59.2 | Derived; one used, several listed, none chosen; `can_change` false | Room Environment tests | As A | No Merged Place authority or storage | Yes | Yes (§59.2) | Owner decision on §59.2 (could share the §130 decisions) |
| C | Non-admin authorization at runtime | #226; DL-109, DL-169 | Writes admin-only in the backend; reads minimized | Authorization tests | None | A household-user runtime pass | No (verification) | No | Owner: sign in as a non-admin; read Places; confirm no write controls |
| D | Keyboard and screen reader | ui-patterns §40; DL-172 | WAI-ARIA combobox; native-style controls | Markup and keyboard tests; headless Edge | Mouse workflows PASS | No keyboard-only or screen-reader pass; §40 not signed off | Possibly, after the review | No, unless a deviation is found | Owner or agent-assisted §40 review |
| E | Narrow-width primary navigation | ui-patterns; §113 | Known horizontal overflow | Narrow screenshots show it | None | Overflow defect | Yes (bounded UI fix) | Authorization to implement | Authorize a bounded remediation |
| F | Persistence after a real HA-DEV restart | DL-171 §9 – §10; #226 | Subentry storage through Core | Harness restart tests | Navigation and reload PASS | No observed restart | No | No | Owner: after the next planned restart, recheck one Place and one Merged Place |
| G | Duplicate Area-name rejection | #226; DL-173 | Native command refusal shown in the modal | Modal refusal tests | None | Owner check | No | No | Owner: create an Area with an existing name |
| H | Area create/update failure recovery | #226; DL-173 | Modal stays open with pending values | Modal tests | Create and update PASS | Failure path not Owner-observed | No | No | Owner: force a refusal (duplicate name) and confirm values are kept |
| I | Remaining governance decisions | §27, §59, §118 | — | — | — | P-06 geometry; P-07 lighting baseline; P-09; §59.1 – §59.3; §59.4 function names; §59.5 Reconfigure Room | Depends | Yes, one at a time | Owner decisions |
| J | Formal Slice 2 Owner acceptance review | #226 | — | — | Partial PASS (§124, §128) | All of the above | — | Yes (the Owner's acceptance) | After P-09 and A – I are resolved or deferred by the Owner |

Issue #226 keeps its full scope (Slices 1 – 3). It is not closed when Slice 2 is eventually accepted.
The approved People commissioning direction stays for Slice 3.

## 136. Owner decisions required

| # | Decision | Recommendation |
|---|---|---|
| M-1 | Adopt a durable recovery record for P-09, or accept native deletion as a documented limitation | Adopt it. A Repairs issue alone cannot recover deleted data (DL-168 §9) |
| M-2 | Approve the §130 storage contract: a Store `htbw.merged_place_recovery`, its schema, triggers and retention. The alternative is entry options | Store (DL-151 tree; options stay policy) |
| M-3 | Audit before a DL-104 Change Record exists: bounded record-local events plus logs (interim), or implement the minimal Change Record first | Interim events, recorded as a known gap against the contract's *Configuration history* |
| M-4 | Repairs offers Restore and Remove permanently; distribution stays in the governed Unmerge after a restore | Approve |
| M-5 | Scope: also protect native deletion of individual Place `room` subentries (same DL-166 §4 gap), or limit P-09 to Merged Places and record the Room case separately | Include Room subentries in the same record and flow. The Owner decides |
| M-6 | Remove the recovery store when the HTBW entry itself is deleted | Approve (Home Assistant removal convention) |
| M-7 | Acknowledge that Merged Places deleted before implementation are not recoverable | Acknowledge |
| M-8 | Authorize P-09 implementation as a separate bounded assignment after M-1 – M-7 | Owner's call |

## 137. Part XIX validation record

- The Owner runtime PASS is recorded here, in the ledger note of 2026-12-11, and in Issue #226.
- No ADR, contract, ledger row, stored schema or runtime file changed.
- The room configuration model and the implementation checklist gain dated pointers to this proposal,
  marked not accepted.
- Documentation checks and CI are recorded in the #226 checkpoint. No runtime verification is claimed.

---

## Part XX — Configuration Recovery Foundation and Merged Place recovery (2026-12-11)

Owner direction of 2026-12-11, *Approve P-09 Recovery Architecture, Establish the Configuration Recovery
Foundation, and Implement Merged Place Recovery* (Issue #226). The Owner's decisions M-1 – M-8 are
recorded as **DL-179**.

This part records how the implementation meets them and what remains. Automated verification is not
Owner acceptance. Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 138. Owner decisions recorded

| # | Owner decision | Where it is met |
|---|---|---|
| M-1 | Approved: a durable, recovery-only record for Merged Places; the active subentry stays authoritative; no automatic restoration; no competing live registry | §139 |
| M-2 | Approved with conditions: Home Assistant's `Store`, key `htbw.merged_place_recovery`, versioned, atomic, stable identity, exact snapshot, fingerprint, tracking/missing state, timestamps, bounded events, explicit failure handling. No direct `.storage` access, no database, and no record inside the subentry it protects | §140 |
| M-3 | Approved as interim: the latest 20 recovery events and Home Assistant logging. Not the Change Record capability; recorded as technical debt | §140, §146 |
| M-4 | Approved: a fixable Repairs issue on the Integration, with **Restore** and **Remove permanently**; dismissal never destroys evidence | §142 |
| M-5 | Direction: the foundation must be reusable for individual Places, but individual Place recovery is not implemented here | §146 |
| M-6 | Conditional: review the Integration removal lifecycle first | §145 |
| M-7 | Accepted: Merged Places deleted before protection was installed cannot be reconstructed | §149 |
| M-8 | Bounded implementation approved; Person, individual Place and Asset recovery, and general configuration history, are not | §139 |

## 139. Recovery architecture implemented

| Part | Implementation |
|---|---|
| Shared primitive | `recovery.RecoveryStore`: one household entry's section of a `Store`. It holds records and bounded events, confirms each write by reading it back, keeps other entries' sections untouched, and removes its own section. It contains no Merged Place semantics. |
| Merged Place consumer | `recovery.MergedPlaceRecovery`: snapshots, reconcile, the Repairs issues, the restore checks, restore with verification, removal, and diagnostics. It is the only consumer. |
| Repairs platform | `repairs.py`, `MergedPlaceRecoveryFlow`: a menu step, a Restore confirmation, and a Remove permanently confirmation. |
| Lifecycle points | `async_setup_entry` reconciles at every start, reload and enable. The `htbw/merged_places/create`, `update` and `unmerge` handlers update the evidence right after the commit. `async_remove_entry` handles Integration removal (§145). |

**Authority:**

| State | Authority |
|---|---|
| Normal | The `merged_room` subentry |
| Recovery | The record, as evidence for a proposed restore |
| Restored | The new active subentry |

No Places, discovery, Room Interaction or Room Environment read uses the record.

**Not changed:** commissioning, Merge, Unmerge distribution, Area relationships, the Places UI, and Room
subentries. The results of `htbw/merged_places/create` and `htbw/merged_places/update` gain
`recovery_protected`; the panel ignores it.

## 140. Storage schema, lifecycle and write ordering

**Store.** Key `htbw.merged_place_recovery`, `version` 1, `minor_version` 1, `atomic_writes=True`, through
`homeassistant.helpers.storage.Store` only.

```json
{
  "entries": {
    "<household entry_id>": {
      "records": {
        "merged~<hex>": {
          "state": "tracking",
          "snapshot": {"subentry_type": "merged_room", "unique_id": "merged~<hex>", "title": "<name>", "data": {"area_ids": ["…"], "assignments": [], "vocabulary": [], "function_names": {}}},
          "fingerprint": "sha256:<hex of canonical JSON of snapshot>",
          "last_subentry_id": "<ulid>",
          "recorded_at": "<ISO-8601 UTC>",
          "missing_since": null
        }
      },
      "events": [{"at": "<ISO-8601 UTC>", "kind": "snapshot_created", "subject": "merged~<hex>", "detail": "<code>"}]
    }
  }
}
```

**Schema rules:**
- `state` is `tracking` or `missing`.
- `data` is an exact copy of the subentry's data. Nothing else from the entry (data, options, secrets) is
  copied.
- Events are kept at the latest 20, of the kinds:
  - `snapshot_created`, `snapshot_updated`, `snapshot_released`;
  - `missing_detected`, `repairs_issue_created`;
  - `restore_requested`, `restore_rejected`, `restore_succeeded`;
  - `removal_requested`, `removal_confirmed`;
  - `recovery_failed`.

**Update points:**

| When | What happens |
|---|---|
| Create, save, rename (WebSocket) | After the commit, in the same callback, the record is updated and saved |
| Every setup (start, reload, enable) | Reconcile. A live Merged Place refreshes its record. A record with no live subentry and no governed change becomes `missing` |
| Governed Unmerge | The record is released, inside a governed-change window, before the subentry is removed. If the Unmerge is refused, it is put back |
| Restore / Remove permanently | Only from the household's Repairs choice |

**Write ordering:**
1. Core commits the subentry change in memory and saves its own file after a short delay (`SAVE_DELAY`
   1 s).
2. BehavesWell updates the record in memory, then awaits `Store.async_save` and reads the data back.

| Crash or failure | Outcome at the next setup |
|---|---|
| After the record write, before Core's save | The live subentry wins: the record is refreshed from it. A record is never written from anything but a live subentry |
| After an Unmerge released its record, before Core's save | The subentry is still live, so a new record is created. No false deletion |
| Record write fails | Core's `Store` logs a failed write without raising, so BehavesWell reads it back. A mismatch means not protected: the change reports `recovery_protected: false`, a Repairs warning (`merged_place_recovery_unavailable`) is raised, and the next setup retries the save |
| Store file undecodable | Core moves it aside and raises its own storage-corruption Repairs issue. BehavesWell then starts clean from the live subentries |
| Store readable but not ours, or a newer version | Left untouched, never overwritten. Protection is off and reported in Repairs |
| One record invalid | A live Merged Place replaces it. A non-live one is shown in Repairs and can be removed, but is never restored |

**Verified finding:** Core starts update-listener tasks eagerly, so an entry reload, with its reconcile,
can run in the middle of a governed change. A governed change therefore marks its Merged Place for that
window (`MergedPlaceRecovery.governed`), and the reconcile leaves that Place alone until the change has
settled. Without it, an Unmerge was misread as a deletion (caught by
`test_governed_unmerge_raises_no_recovery_issue`).

**No transactional API is invented:** consistency comes from this ordering and from reconciliation.

## 141. Native deletion detection

- The delete runs through Core's admin-only `config_entries/subentries/delete` and
  `async_remove_subentry`; there is still no veto or pre-delete hook.
- BehavesWell detects the loss afterwards: through the update listener's reload while loaded, or at the
  next setup if the entry was disabled, failed or Home Assistant restarted.
- The record turns `missing` with `missing_since`, two events are recorded, and a log warning says the
  evidence was kept.

## 142. Repairs implementation and the two choices

**The issue:**
- `merged_place_deleted_<sha256(merged ID)[:24]>`.
- Fixable, severity `warning`, non-persistent; raised again from the record at every setup, following
  DL-65.
- Linked to the household `config_entry_id` only, never to the deleted subentry, because Core 2026.12
  deletes subentry-linked issues.
- Its data is `entry_id` and `merged_id`.
- Its text gives the name, the member Areas, and the counts of vocabulary groups, resources, Room
  Interaction assignments and household names to be restored.

**Fix flow** (Core's Repairs flow views are administrator-only):

| Step | Behaviour |
|---|---|
| Menu | **Restore** or **Remove permanently**, with the explanation |
| Restore | The checks run first:<br>• the record is valid: shape, Merged Place type, identity, and a fingerprint matching its content;<br>• every Area exists and all share one Floor (`validate_merge`);<br>• no Area is in another Merged Place;<br>• the name is free and unchanged (`validate_name`);<br>• the identity is not already active.<br><br>**If a check fails:** the flow stops with that reason; the evidence, issue and a `restore_rejected` event are kept.<br>**Otherwise:** a confirmation explains the result, and only its submission restores. |
| Restore result | The subentry is re-added with the original `unique_id`, title, type and data through `async_add_subentry`. It is then compared with the record's fingerprint. A mismatch is taken out again (`verification_failed`). Only a verified result clears the issue |
| Remove permanently | It lists what will be deleted and requires a ticked confirmation. Only that record is deleted (`removal_confirmed`), and the issue clears. Areas, subentries and other records are untouched. If the save fails, the record is put back and the flow stops |
| Ignore or close | Nothing changes; the evidence stays |

## 143. Normal Unmerge

The accepted Unmerge is unchanged: same distribution, destinations, refusal and rollback. Its record is
released inside the governed-change window, so it never raises a recovery issue, including across a
restart. A refused Unmerge keeps the record exactly. Repairs has no second Unmerge.

## 144. Stable identity

- Identity is the subentry `unique_id` (`merged~<hex>`), restored unchanged.
- Core assigns a new subentry ID, which nothing references (§129 G).
- `async_add_subentry` refuses a duplicate `unique_id`. The restore check refuses an active identity
  first.
- A second restore adds nothing (test).

## 145. Integration removal (M-6 lifecycle review)

| Question | Finding |
|---|---|
| Detect removal before storage is deleted? | No supported pre-removal hook. Core calls `async_remove_entry` once, after unloading, while removing the entry. BehavesWell code runs there |
| Household-facing confirmation? | Yes, Home Assistant's own: "Delete {title}? Its devices and entities will be permanently deleted." (frontend `20261125.5`, the HA-DEV version). It does not mention BehavesWell configuration. The user guide's *Remove HTBW* section now does |
| Privacy or retention concern if kept? | Yes. Removing the entry deletes every Room and Merged Place subentry, so the record would be household configuration with nothing to restore into, kept indefinitely |
| Does the standard flow communicate the consequences? | Partly (above). No custom interception is possible or attempted |

**Implemented:** on deliberate removal of the household entry, `async_remove_entry` deletes that entry's
section of the recovery store, and the file when no other section remains. That is Home Assistant's
documented removal cleanup point.

This is recorded as the result of the M-6 lifecycle review, not as a separate Owner decision. If the Owner
prefers keeping the evidence after removal, the change is confined to `async_remove_recovery`.

## 146. Future requirements (recorded, not implemented)

- **Individual Place recovery (M-5).** A separate, bounded implementation. It reuses `RecoveryStore`
  under its own record kind, with **its own schema**, not the Merged Place schema. It must preserve:
  - native Area identity: the record references the `area_id` and never recreates or duplicates the
    Area;
  - BehavesWell vocabulary;
  - resource assignments;
  - Room Interaction configuration;
  - other governed Place extensions.

  A Room subentry restore must re-check that its Area still exists, and must not overwrite a newer Room
  subentry for the same Area.
- **Person extension recovery (Slice 3 direction).** It may reuse the foundation, but **configuration
  recovery is not authorization recovery**. Restoring a Person extension never silently restores:
  - revoked provider permissions;
  - expired credentials;
  - email or calendar access;
  - General Questions authorization;
  - voice identity authorization;
  - native Home Assistant User privileges.

  Native Person and User records stay authoritative. It needs its own privacy, identity and
  authorization review before implementation.
- **Authorization-safe restoration** (general rule): a restore re-establishes configuration only. Any
  permission, credential or consent is re-obtained through its own governed path.
- **Audit technical debt (M-3).** The bounded history is interim evidence. The Room Configuration
  contract's *Configuration history* guarantee (a Change Record for every governed change, DL-104) is
  still unimplemented.

## 147. Security, privacy, Native-First and Gold/Platinum

**Security and privacy:**
- Every write path is administrator-only: the WebSocket `require_admin` and the Repairs views'
  `require_admin`. No elevated Integration identity bypasses a native permission.
- Records copy only the Merged Place subentry; a test confirms a synthetic secret in the entry's data
  is never copied.
- Log lines name only the event kind and a code. Diagnostics give counts and event kinds, with no
  identifiers or names.
- No Steward grant is used, and Operational Trust is unchanged.

**Native-First (DL-175):** `Store`, the config subentry API, the issue registry, Repairs fix flows, and
the Area and Floor registries (read only). All are supported public interfaces; Core precedents:
`person`, `zone`, `esphome`. No private hook, no direct `.storage` access, no subentry ID reuse, and no
new deviation.

**Quality Scale (no compliance claimed):**

| Rule | Status | Evidence |
|---|---|---|
| repair-issues (Gold) | Extended | Two actionable issues; tests |
| diagnostics (Gold) | Extended | Counts only; test |
| config-entry-unloading (Silver) | Unchanged | No new listener |
| docs-removal-instructions (Bronze) | Updated | User guide |
| test-coverage (Silver; Platinum north star) | **Not measured** | 22 new harness tests; pytest-cov is absent in WSL |
| strict-typing (Platinum) | Passes | Strict mypy over 24 modules |

## 148. Verification

The 22 required tests, in `tests/components/htbw/test_merged_recovery.py`:

| # | Requirement | Test |
|---|---|---|
| 1 | Snapshot created | `test_snapshot_created_with_the_merged_place` |
| 2 | Updated after governed changes | `test_snapshot_updated_after_governed_changes` |
| 3, 4 | Restart and reload | `test_snapshot_survives_restart_and_reload` |
| 5, 6, 7, 20 | Detected; issue; on the Integration; Areas unchanged | `test_native_deletion_is_detected_and_raises_an_integration_issue` |
| 8 | Restore requires authorization | `test_restore_requires_an_administrator_and_an_explicit_confirmation` |
| 9, 10, 14 | Areas, Floor, membership and name checks; evidence kept | `test_restore_is_refused_when_the_household_relationships_changed` (4 cases) |
| 11 – 13, 15, 20 | Identity, vocabulary, no duplicates, verification | `test_restore_recreates_the_place_with_its_identity_and_configuration` |
| 14 | Failed restore | `test_a_failed_restore_keeps_the_evidence_and_claims_nothing` |
| 16, 20 | Remove permanently | `test_remove_permanently_needs_confirmation_and_touches_nothing_else` |
| 17, 22 | Normal Unmerge | `test_governed_unmerge_raises_no_recovery_issue`, `test_a_refused_unmerge_keeps_the_evidence` |
| 18 | Disabled-Integration deletion | `test_deletion_while_disabled_is_detected_after_enabling` |
| 19 | Stale, invalid, unreadable and failed-write evidence | `test_stale_and_invalid_records_are_handled_safely`, `test_an_unreadable_store_is_never_overwritten_and_protection_is_reported`, `test_a_failed_write_is_detected_and_reported` |
| 21 | No secrets | `test_no_credentials_are_copied_and_diagnostics_are_minimal` |
| — | Ignoring is not removal | `test_evidence_and_issue_survive_restart_and_ignoring` |
| — | Integration removal (M-6) | `test_deleting_the_integration_deletes_its_recovery_evidence` |
| — | Fix flow guards | `test_fix_flow_refuses_unknown_issues_and_unloaded_entries` |
| 22 | Existing Merge/Unmerge regression | `test_merged_places.py` and `test_merged_discovery.py` unchanged and passing |

**How native deletion is simulated:** the tests call `ConfigEntries.async_remove_subentry`, the call the
Integration page's delete makes. Restart is simulated by unloading, dropping in-memory state and
non-persistent issues, and setting up again from the stored data.

## 149. Remaining limitations and decisions

- **Protection start boundary (M-7).** A Merged Place is protected from the first setup of this
  version on HA-DEV, when existing Merged Places are recorded. One deleted before then cannot be
  recovered, and none is invented.
- **Individual Places** are still unprotected against native Room subentry deletion (§146).
- **Audit** is interim (§146).
- **Unprotected changes.** The panel does not show `recovery_protected: false`. The Repairs warning is
  the household-facing signal; showing it in the panel would be a separate UI change.
- **M-6 outcome** (§145) awaits the Owner's review.
- **Coverage** percentage not measured.
- **Owner HA-DEV runtime acceptance** is pending.

---

## Part XXI — Merge/Unmerge form buttons and frontend delivery (2026-12-11)

A Slice 2 UI defect. It needs no new decision: DL-172 and DL-173 already govern the buttons. The Owner
reported normal Unmerge as a runtime PASS: *"Public Space successfully unmerged into Living Room,
Dining Room, and Kitchen, with the expected resource assignments preserved."* That PASS is separate
from unexpected-deletion recovery (Part XX), which is still pending. Slice 2 stays **PARTIAL OWNER
RUNTIME PASS, OVERALL ACCEPTANCE PENDING**.

## 150. Owner-observed failure

After `41d2141` was deployed and HA-DEV was restarted, the Owner's four screenshots showed rectangular
buttons in four places:

- the Merge Places form's *Cancel*, initially;
- *Create Merged Place* and *Cancel*, when ready;
- the Unmerge Place form's *Cancel*, initially;
- *Unmerge* and *Cancel*, at confirmation.

## 151. Verified root cause

There were two independent causes.

1. **Merge form not corrected.** `41d2141` changed only the Unmerge form. The Merge form still used
   the legacy `.action` and `.secondary` classes (4px radius).
2. **The browser kept stale modules.**
   - HA-DEV served exactly the validated `places.js` (SHA-256 match).
   - Rendered in a real browser (headless Edge), `41d2141` draws the Unmerge buttons as 9999px pills.
   - The Owner's rectangular Unmerge buttons match how `675a8a1` renders. The browser therefore ran
     an older, cached `places.js`.
   - The static path was registered with `cache_headers=False`, so responses carry no Cache-Control
     header. A browser may then reuse a cached module without asking the server (heuristic freshness).
   - Only the panel's entry module carried `?v=<manifest version>`, and that version does not change
     between commits. The modules it imports keep fixed URLs.
   - Restarting Home Assistant does not clear a browser cache.

   No CSS rule, selector specificity, theme variable or re-render overrode the classes.

## 152. Correction

- **Merge form (`places.js`).** *Create Merged Place* is now `button accent` and *Cancel* is
  `button plain`. This is the pair the Unmerge form and the Create/Update Area modal use. Labels,
  order, types, disabled states and `data-action` are unchanged.
- **Plain-button hover (`htbw-panel.js`).** The panel adds the modal's own
  `.button.plain:hover:not(:disabled)` rule. Until now, plain buttons in the panel had no hover fill.
- **Fingerprinted delivery (`panel.py`).** Modules are served under
  `/htbw_static/<fingerprint>/`. The fingerprint is a digest of every frontend file's path and content.
  The panel's `module_url` is `/htbw_static/<fingerprint>/htbw-panel.js`, and imported modules resolve
  under the same fingerprint. A changed frontend therefore has new URLs from the next Home Assistant
  start. This is the fingerprinted-asset pattern of Home Assistant's own frontend. It uses only the
  supported `StaticPathConfig` and `panel_custom` APIs; it is not a deviation (DL-175).
- **Unchanged:** Merge and Unmerge behaviour, validation, authorization, persistence, recovery and
  Repairs.

**Limit.** The fingerprint is computed once per Home Assistant run. A frontend deployed without a
restart keeps the previous URLs until the next start.

## 153. Verification

- **Simulated browser.** The real panel ran in headless Edge with a scripted `hass` and synthetic data.
  It covered every form state:
  - Merge: initial, one Area, too few, valid, name missing, creating, failure, cancelled;
  - Unmerge: initial, plan loading, plan failed, destinations unresolved, ready, unmerging, failure,
    focus.

  Every form button computed a 9999px radius, 40px height, 16px horizontal padding and 14px / 500
  type, in light and dark. These are the same values as the Area modal's *Cancel* and *Create*. While
  pending, buttons are disabled with disabled colours; focus draws a solid outline. Screenshots were
  inspected: light, dark, 390px narrow, before and after. In the same harness, `41d2141` and `675a8a1`
  reproduce the Owner's rectangular buttons. This is simulated verification, not HA-DEV runtime
  acceptance.
- **Automated.** One Node test covers every state of both forms. It checks the variant, label, type and
  disabled state of each button. It also checks the CSS cascade: no form-scoped button rule, only the
  legacy classes use a 4px radius, geometry and hover match the modal, and colours come from theme
  variables. A mutation that restores `.secondary` fails it. Panel tests cover the fingerprinted URL,
  module serving, the unfingerprinted path returning 404, and fingerprint sensitivity.
- **Remaining.** Owner HA-DEV visual acceptance, after the next Home Assistant start. Other legacy
  `.action`/`.secondary` uses are outside this assignment and unchanged: *Save selections*, *Rename*,
  and the refresh *Retry*.

---

## Part XXII — Button conformity acceptance, P-09 runtime validation plan, M-6, Slice 2 gates (2026-12-11)

This part records the Owner's acceptance and prepares the next validation. Nothing in it is
implemented, deployed or decided by the agent. Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL
ACCEPTANCE PENDING**. Issue #226 stays open.

## 154. Owner runtime PASS: Merge/Unmerge button conformity (`6c42926`)

The Owner direction *Record Owner Acceptance of Merge/Unmerge Button Conformity and Advance Slice 2
Recovery and Acceptance Validation* (2026-12-11) records the result. After restarting HA-DEV and
inspecting the controls, the Owner stated: "All of the buttons are the correct shape now." That
direction records **OWNER RUNTIME ACCEPTANCE: PASS** for commit
`6c429267c8b70a49fce393cae13e297b81c78fce` (Part XXI).

| Control | Status |
|---|---|
| Merge Places: initial *Cancel*; *Create Merged Place*; *Cancel* after selecting Areas | **Owner accepted** (rounded, DL-172) |
| Unmerge Place: initial *Cancel*; *Unmerge*; *Cancel* in the confirmation | **Owner accepted** (rounded, DL-172) |
| Pending, failure, loading and focus states of both forms; light/dark/narrow | **Automated verified** (§153: Node state test, headless Edge computed styles); not separately Owner-observed |
| Content-fingerprinted panel modules (`panel.py`) | **Automated verified** (panel tests). The Owner's restart and the correct shapes are consistent with it, but it was not observed separately |
| Merge and Unmerge behaviour, authorization and persistence | Unchanged by `6c42926`. Earlier Owner PASS results stand (§124, §128, and the Unmerge PASS in Part XXI) |

Preserved and not to be reopened without a verified defect:

- `.button.accent` confirm and `.button.plain` *Cancel*;
- the labels, the order, and the actions.

**Not accepted by this PASS:** any untested state, unexpected-deletion recovery (P-09), and Slice 2 as
a whole.

## 155. Frontend fingerprint lifecycle (accurate statement)

- **When it is computed.** The fingerprint is a digest of every frontend file. It is computed once per
  Home Assistant run, when the Integration first sets up, and the static path is registered under it.
- **What does not change it.** Reloading the entry, or copying new frontend files with
  `deploy-to-ha.ps1`, leaves the fingerprint and the URLs unchanged until Home Assistant next starts.
- **So, for a frontend-only deployment:** the household sees it reliably only after a Home Assistant
  restart. A browser may still reuse modules it already holds before then.
- **What stays.** The mechanism stays: supported `StaticPathConfig` and `panel_custom` only, no other
  caching system, and no return to unversioned URLs.

Part XXI §152, `panel.py` and the implementation checklist state this correctly.

## 156. P-09 Owner runtime checklist (prepared; not run by the agent)

Use one **disposable** Merged Place built from two non-critical Areas on the same Floor (for example,
two test Areas), with one small vocabulary group. Run each checkpoint separately, and stop after each
one to record the result. The agent performs no deletion, restore or removal.

- **Native deletion** means: **Settings** > **Devices & services** > **BehavesWell Core**, then delete
  the Merged Place's entry under the household entry.
- **Repairs** is **Settings** > **System** > **Repairs**.

| Checkpoint | Steps | Expected result |
|---|---|---|
| **A. Normal operation** | Merge the two Areas; add one vocabulary group (one resource); **Save**. **Unmerge**, choosing a destination for each item | Each Area keeps its own assignments; the chosen items go where chosen; **no** *Merged Place … was deleted* repair appears |
| **B. Unexpected native deletion** | Merge the same Areas again and save one group. Delete the Merged Place natively (above), **not** with Unmerge | The two Areas appear as individual Places. Repairs shows *Merged Place … was deleted*, naming the Merged Place, its Areas and the counts to be restored. No Area changes in Home Assistant |
| **C. Restoration** | Open the repair. Check the name and Areas. Choose **Restore**, then confirm | The Merged Place returns with its name, its Areas and the saved group. Each resource appears once (no duplicates). The repair clears. Rerun only if the name or Areas were changed: the restore is then refused with a reason, and the repair stays |
| **D. Restart persistence** | Repeat B (new deletion). **Do not** restore. Restart HA-DEV | After the restart, the same repair is shown again with the same details. The copy is intact: opening the repair shows the same counts |
| **E. Remove permanently** | Open the repair from D. Choose **Remove permanently**. Try to submit without ticking the confirmation, then tick it | Without the tick, nothing is removed. With it, the repair clears. Other Places and Merged Places are unchanged, and the Areas are unchanged in Home Assistant |
| **F. Disabled Integration** (only when the Owner is ready) | Merge again and save. Disable BehavesWell Core. Delete the Merged Place natively if Home Assistant still offers the deletion while the entry is disabled, then re-enable | After re-enabling, the repair appears as in B. If Home Assistant does not offer the deletion while disabled, record F as *not applicable on HA-DEV* |

After E or F, either Unmerge the disposable Merged Place or leave the Areas individual. Do not test
complete Integration removal (§157).

**Automated evidence already present:** the 22 tests of §148, including disabled-Integration deletion,
restart, Restore checks and Remove permanently. They are not runtime acceptance.

## 157. M-6: Integration removal, decision summary (Owner decision required)

**Current behaviour** (`675a8a1`, §145): deleting the household entry runs `async_remove_entry`, which
deletes that entry's recovery evidence. The M-6 direction was conditional ("review the Integration
removal lifecycle first"). This behaviour has **not** been accepted by the Owner.

The `async_remove_entry` docstring in `__init__.py` cites "(Owner M-6)". That wording overstates the
status. It should be corrected the next time that file is changed, or recorded once the Owner decides.
This part does not change code.

| | **Option A: removal deletes the evidence** (current) | **Option B: keep the evidence after removal** |
|---|---|---|
| Supported lifecycle | `async_remove_entry` is Home Assistant's documented cleanup point for data an entry owns. Core calls it once, after unloading, while it deletes the entry and **all its subentries**. There is no supported pre-removal veto or hook | The evidence would outlive its entry in a Store file that no entry owns. A new household entry gets a new `entry_id`, and no subentry can be restored into the deleted entry. Restoring would need a new, governed *import into a new entry* path |
| Household consequence | Deleting BehavesWell Core removes every Room and Merged Place and their recovery copies; Areas, devices and entities stay. HA's own confirmation dialog warns about devices and entities; the user guide's *Remove HTBW* states the rest | A reinstalled Integration could, after a separate restore feature, bring Merged Places back. Without that feature, the kept data is inert |
| Privacy | No household configuration is left behind after a deliberate removal | Household configuration (names, Areas, resource assignments) is kept indefinitely on disk after the household removed the Integration. This needs a retention period, a disclosure, and a way to purge it |
| Recovery | Accidental deletion of the **whole Integration** is not recoverable by BehavesWell. Home Assistant backups remain the recovery path | It protects against accidental Integration deletion, but only after the restore path and retention policy are built |
| Maintenance | None beyond the current code | A retention policy, a purge, an import flow and their tests, and a new lifecycle exception to justify under DL-175 |

**Recommendation: Option A.**

- A deliberate, Home Assistant-confirmed removal of the whole Integration is the household's choice.
- Keeping configuration after it conflicts with data minimization and needs a new governed feature.
- Home Assistant backups already cover whole-Integration loss.
- If accepted, record it as the M-6 Owner decision and correct the docstring wording; no behaviour
  change is needed.
- If the Owner chooses B, it is a separate bounded assignment. Until a retention policy exists, it
  should not be implemented.

## 158. Remaining legacy button styles (read-only review; nothing changed)

The Merge/Unmerge correction left five controls on the legacy `.retry`/`.action`/`.secondary` rule. That
rule gives a 4px radius and differs from DL-172.

| Control | Where | Current | Recommended variant | Why |
|---|---|---|---|---|
| *Save selections* (Room Interaction, Room Environment) | `places.js` `saveSelections` | `.action` | `.button.accent` | The card's primary save. It matches the vocabulary card's Save and the modal's confirm |
| *Rename* (Merged Place name) | `places.js` `mergedNameForm` | `.secondary` (submit) | `.button.outlined` | Always shown, not tied to unsaved changes. Outlined keeps today's weight with Home Assistant's shape, as the toolbar's outlined buttons do |
| Refresh *Retry* ("Saved, but this page could not be refreshed") | `places.js` Place view | `.secondary` | `.button.plain` | A text action inside an alert, like the dismiss/plain role |
| Places load-error *Retry* | `places.js` `retryBlock` | `.retry` | `.button.accent` | The only, primary recovery action on an error page |
| Application error *Retry* | `views.js` `renderError` | `.retry` | `.button.accent` | As above |

**Smallest correction:**

- Change those five class attributes.
- Delete the then-unused `.retry, .action, .secondary` CSS rules.
- Make no label, order or behaviour change.

**Tests:**

- Update the two assertions that pin the old classes (`places.test.mjs`: *Save selections* and the
  refresh *Retry*).
- Add one test that renders the Place view (Interaction/Environment changed, rename, refresh failure),
  the Places load error and the application error, and finds no `class="(action|secondary|retry)"`.
- Assert the legacy CSS rule is gone.
- Run one headless Edge computed-style check, as in §153.

Implementing this needs a separate Owner authorization.

## 159. Remaining Slice 2 acceptance matrix

Supersedes §135; its history stands. Status terms: **Owner accepted**, **Automated verified**,
**Implemented but untested** (by the Owner), **Remediation required**, **Governance pending**.

| # | Gate | Governing requirement | Current implementation | Automated evidence | Owner runtime evidence | Status and remaining gap | Implementation required | Owner approval required | Recommended next action |
|---|---|---|---|---|---|---|---|---|---|
| A | P-09 recovery runtime | DL-179 (M-1 – M-8); review Part XX | Store-backed recovery record; Repairs Restore / Remove permanently (`675a8a1`) | 22 recovery tests (§148) | Normal Unmerge PASS ("Public Space"), which is regression evidence only | **Implemented but untested** (native deletion, restore, restart, removal, disabled) | No | Owner runs §156 | Owner: §156 checkpoints A → E, one at a time; F when ready |
| B | M-6 Integration removal | DL-179 M-6 (conditional) | Evidence deleted with the entry (§145) | `test_deleting_the_integration_deletes_its_recovery_evidence` | None (not to be tested now) | **Governance pending** | Only under Option B | Yes (§157) | Owner decision: Option A (recommended) or B |
| C | Environmental Primary Authority, several sources | DL-62, DL-157, DL-171; §59.1 | Native Area setting for Temperature/Humidity; others show one source or list several | `test_room_environment.py`; frontend | Derived Room Environment PASS | **Governance pending**: no stored Primary Authority record | Yes, after the decision | Yes (§59.1) | Owner decision on §59.1 |
| D | Environmental authority, Merged Places | DL-157; §59.2 | Derived; none chosen; `can_change` false | Room Environment tests | As C | **Governance pending** | Yes, after the decision | Yes (§59.2) | Owner decision on §59.2 |
| E | Non-admin authorization at runtime | #226; DL-109, DL-169 | Writes admin-only in the backend; reads minimized | Authorization tests | None | **Automated verified**; Owner pass missing | No | No | Owner: sign in as a household user; open Places and a Place; confirm no write controls |
| F | Keyboard and screen reader | ui-patterns §40; DL-172 | WAI-ARIA combobox; native-style buttons with focus rings | Markup/keyboard tests; headless focus check (§153) | Mouse workflows PASS | **Automated verified** in part; no keyboard-only or screen-reader pass; §40 not signed off | Possibly, after the review | No, unless a deviation is found | Owner or agent-assisted §40 review |
| G | Narrow-width navigation overflow | ui-patterns; §113 | Known horizontal overflow of the primary navigation | Narrow screenshots show it | None | **Remediation required** | Yes (bounded) | Authorization to implement | Authorize a bounded remediation |
| H | Persistence after a real HA-DEV restart | DL-171 §9 – §10; #226 | Subentry storage through Core | Harness restart tests | HA-DEV was restarted for §154, but persistence after it was not reported | **Automated verified**; Owner observation missing | No | No | Owner: recheck one Place and one Merged Place after the restart (can join §156 D) |
| I | Duplicate Area-name rejection | #226; DL-173 | The native refusal is shown in the modal | Modal refusal tests | None | **Automated verified** | No | No | Owner: create an Area with an existing name |
| J | Area create/update failure recovery | #226; DL-173 | The modal stays open with pending values | Modal tests | Create and update PASS | **Automated verified**; failure path not Owner-observed | No | No | Owner: with I, confirm the entered values are kept |
| K | Remaining governance decisions | §27, §59, §118 | — | — | — | **Governance pending**: P-06 geometry; P-07 lighting baseline; §59.1 – §59.5; M-6. P-09 decided (DL-179). Asset icons deferred (§123) | Depends | Yes, one at a time | Owner decisions |
| L | Formal Slice 2 Owner acceptance review | #226 | — | — | Partial PASS (§124, §128, §154, Part XXI Unmerge) | **Governance pending** | — | Yes (the Owner's acceptance) | After A – K are resolved or deferred by the Owner |
| — | Legacy button styles (§158) | DL-172 | Five legacy controls | — | — | **Remediation required** (small) | Yes | Authorization to implement | Optional bounded assignment |

## 160. Part XXII validation record

- The Owner PASS is recorded here, in a ledger note (2026-12-11), and in Issue #226.
- No runtime code, ADR, contract, ledger row or stored schema changed. Nothing was deployed.
- No runtime verification is claimed by the agent. Documentation checks and CI are in the #226
  checkpoint.

---

## Part XXIII — M-6 decided; the last legacy buttons (2026-12-11)

The Owner approved M-6 Option A. This part records the review of the existing removal code and
corrects the one gap it found. It also completes the §158 button corrections. Slice 2 stays **PARTIAL
OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**. Issue #226 stays open, and Slice 3 has not started.

## 161. M-6 Option A: decision and implementation review

**Decision.** In the Owner direction *Approve M-6 Integration Removal Policy, Complete Remaining Places
Button Conformity, and Advance Slice 2 Acceptance* (2026-12-11), the Owner stated: "I approve M-6
Option A. When the household intentionally removes the entire BehavesWell Core Integration, its
Integration-owned recovery records must also be removed." It is recorded in a dated ledger note and in
DL-179 §6.

| Case | Recovery evidence |
|---|---|
| Unexpected Merged Place deletion | Preserved for Repairs (unchanged) |
| Normal Unmerge | Retired (unchanged) |
| Complete Integration removal | Removed through `async_remove_entry` (supported lifecycle; no interception) |

**Review of `675a8a1`:**

- **What already met the policy.** `async_remove_entry` runs only for the household entry. It
  removes the panel and calls `async_remove_recovery`. Core then clears every issue linked to the
  removed entry (`IssueRegistry.async_clear_config_entry`, Core 2026.11.0). The existing test
  `test_deleting_the_integration_deletes_its_recovery_evidence` passes.
- **Verified defect.** The old `async_remove_section` deleted only this entry's section, and only after
  a successful read:
  - if the store could not be read (unexpected shape, or a newer schema after a downgrade), it
    returned at once and left the whole file on disk;
  - a section left by an earlier household entry was kept.

  Either way, household recovery data outlived an intentional removal, which Option A rules out.
  The new test `test_integration_removal_leaves_no_recovery_evidence_of_any_kind` failed in both cases
  against the old code.
- **Correction (bounded).** `RecoveryStore.async_remove_all` deletes the whole store through
  `Store.async_remove`, readable or not. This is safe because only one household entry can exist
  (fixed `unique_id`), so everything in the store belongs to the Integration being removed.
  Unchanged:
  - normal operation still never overwrites an unreadable store;
  - the schema, snapshots, detection, Repairs, Restore, Remove permanently and Unmerge.
- **Comment correction.** The `async_remove_entry` docstring no longer says "(Owner M-6)" for
  behaviour that predated the decision. It now cites DL-179 M-6 Option A (Owner, 2026-12-11) and
  notes the earlier status.
- **Limit.** If Core's own `Store` finds a file it cannot decode, Core moves it aside as
  `.corrupt.<timestamp>`. That file is Core's, outside the supported `Store` interface, and is not
  touched. No direct `.storage` access is added.

## 162. Remaining legacy buttons corrected (DL-172)

| Control | Before | After | States verified |
|---|---|---|---|
| *Save selections* (Room Interaction, Room Environment) | `.action` | `.button.accent` | hidden when clean; enabled; disabled while any card saves; *Saving…*; after failure; focus |
| *Rename* (Merged Place) | `.secondary` | `.button.outlined` | initial; *Saving…* disabled; after the `name_taken` refusal; focus |
| *Try again* in "Saved, but this page could not be refreshed" | `.secondary` | `.button.plain` | after a save whose refresh failed; focus |
| *Try again*, Places load error | `.retry` | `.button.accent` | error; focus; none while loading |
| *Try again*, application error | `.retry` | `.button.accent` | error; focus |

- **Unchanged:** labels, actions (`save-interaction`, `save-environment`, `merged-name` submit,
  `reload-data`, `retry`), dirty-state logic, authorization and persistence.
- **CSS:** the legacy `.retry, .action, .secondary` rule is deleted. No class in the frontend uses it.
- **Simulated browser (headless Edge, not HA-DEV acceptance).** The real panel ran with a scripted
  `hass` and the unit-test fixtures. It drove the real flows: save, failure, re-save, failed refresh,
  rename, rename refusal, and both error views.
  - Every control computed a 9999px radius, 40px height, 16px padding and 14px / 500 type, in light
    and dark. These are the Area modal's values.
  - Disabled controls used the disabled colours; focus drew a solid outline.
  - Screenshots were inspected: light, dark and 390px narrow.
  - Hover is covered by the CSS parity test (§153), not by a screenshot.
- **Tests:**
  - a new Node test checks the variant, label, action and disabled state of each control in every
    state;
  - no rendering branch or source file keeps a legacy class, and no legacy CSS rule remains;
  - the two assertions that pinned the old classes, and §153's cascade check, were updated to the new
    variants.

**Frontend lifecycle.** Unchanged (§155). These changes reach the browser only after HA-DEV restarts.
The README deployment section now says so.

## 163. Remaining Slice 2 acceptance matrix

The §159 matrix stands with these changes:

- **B (M-6):** Owner decided, Option A; the defect is corrected. Status: **Automated verified**.
  Complete Integration removal is not to be tested on HA-DEV.
- **Legacy button row:** **Implemented** (§162). Owner HA-DEV visual check pending.
- **A (P-09 runtime):** still **Implemented but untested**. The §156 checklist is unchanged.

Every other gate is unchanged: environmental authority (§59.1, §59.2), non-admin, keyboard and screen
reader, narrow navigation overflow, restart persistence, duplicate Area name, failure recovery,
governance decisions, and the formal review.

---

## Part XXIV — P-09 Owner runtime PASS; native Room configuration; product branding (2026-12-11)

This part records the Owner's P-09 results and three bounded read-only investigations. Nothing in it
is implemented, decided or deployed:
- the native Room configuration on the Integration page (§166);
- BehavesWell Core branding (§167);
- Voice Evidence App branding (§168).

Slice 2 stays **PARTIAL OWNER RUNTIME PASS, OVERALL ACCEPTANCE PENDING**. Issue #226 stays open, and
Slice 3 has not started.

**Grounding (verified 2026-12-11).**
- **Repository:** HEAD `cf983d309de514c7f527706f8b93fe82590116b3` on `main`, with a clean working tree.
- **HA-DEV:** `.HA_VERSION` 2026.12.2. The deployed `places.js` and `htbw-panel.js` hashes match
  HEAD.
- **Local reference:** the Home Assistant package in the local test environment is 2026.11.0. Frontend
  behaviour was read from `home-assistant/frontend` `dev`.

## 164. P-09 Owner runtime evidence (Owner-observed, HA-DEV)

The Owner ran review §156 on HA-DEV, using the real Merged Place **Bathrooms** (Powder Room and Guest
Bathroom). The agent performed no deletion, restore or removal.

| Checkpoint | Owner-observed result | Status |
|---|---|---|
| **A. Normal Merge/Unmerge** | Commissioned resources stayed with their native Areas. Repairs showed nothing, so a normal Unmerge produced no false recovery warning | **Owner runtime PASS** |
| **B. Unexpected native deletion** | Bathrooms was deleted from the Integration page and disappeared. Repairs showed *Merged Place Bathrooms was deleted*, naming Bathrooms, Powder Room and Guest Bathroom: one vocabulary group, three assigned resources, zero Room Interaction assignments, zero household names. The two choices were **Restore Bathrooms** and **Remove permanently**. Nothing was restored automatically | **Owner runtime PASS** |
| **C. Restoration** | **Restore** brought Bathrooms back as a Merged Place of both Areas, with one group and three resources. The Temperature vocabulary returned with its three original assignments (airQ-Den, airQ-Kitchen and airQ-PrimeBed Temperature), which are cross-Area resources commissioned with *Show all*. *Save* was gray and disabled, there were no duplicates, and the issue disappeared | **Owner runtime PASS** |
| **C, after a restart** | After an HA-DEV restart, the restored Bathrooms was still available | **Owner runtime PASS** |
| **D. Unresolved recovery after a restart** | Bathrooms was deleted again and HA-DEV restarted without restoring. The same Repairs issue was still shown | **Owner runtime PASS** |
| **E. Remove permanently** | The issue disappeared and did not return during the Owner's observation. Powder Room and Guest Bathroom stayed separate native Areas, and nothing was restored | **Owner runtime PASS** for the tested behaviour |
| **E. Refusal without the confirmation tick** | Not separately reported | **Automated evidence only** |
| **F. Disabled Integration** | The Owner chose not to run it. This is not a failure | **Automated evidence only** |

**Deployed baseline under test:** `cf983d3`, which includes the P-09 foundation `675a8a1` and the M-6
correction (§161). Recorded in a dated ledger note.

## 165. Formal P-09 acceptance review (agent recommendation)

**Governing criteria.** DL-179 (M-1 – M-8) states the *implementation* requirements. §156 is the
Owner runtime plan the agent prepared. It is not a decision, and no record makes every §156 row a
mandatory Owner gate. Each DL-179 requirement against its evidence:

| DL-179 requirement | Evidence | Kind |
|---|---|---|
| M-1 / M-2: durable, recovery-only record; established at creation; preserved through restart | §164 B, C-after-restart, D | Owner runtime |
| M-4: Repairs issue names the Place, its Areas and the restorable configuration; two explicit choices; nothing automatic | §164 B | Owner runtime |
| M-4 Restore: valid record, same Floor, verified result, no duplicates, issue cleared only after verification | §164 C, including cross-Area resources | Owner runtime |
| M-4 Remove permanently: removes only that record; preserves Areas; resolves the issue | §164 E | Owner runtime |
| M-4 Remove permanently: requires explicit confirmation | Fix-flow tests (§148) | Automated only |
| M-4: governed Unmerge raises no issue | §164 A | Owner runtime |
| M-2 / M-4: disabled-Integration detection, failed writes, failed or partial restore, unreadable store | 22 recovery tests (§148), §161 | Automated only |
| M-6 Option A: complete Integration removal | §161 tests; not to be tested on HA-DEV | Automated only |
| M-7: no historical coverage claimed | Documentation | Not runtime-testable |

**Recommendation: PASS.** Every behaviour a household meets in ordinary recovery has Owner runtime
evidence. The remaining items are failure-path and destructive cases, and the Owner has directed that
they stay automated evidence. No mandatory Owner gate remains open, so the agent recommends that the
Owner formally accept P-09. Only the Owner can record that acceptance. Until then the status is
**Owner runtime PASS (core lifecycle); formal acceptance recommended**. This changes Slice 2 gate A;
it does not accept Slice 2.

## 166. Package A — Native Room configuration on the Integration page

**What the Owner sees.** **Settings › Devices & services › BehavesWell Core** shows:
- the household entry **HTBW**;
- one row per Room subentry (Den, Dining Room, Kitchen, Living Room, Tom's Office), each with a
  configure cog and a delete menu;
- one row per Merged Place subentry, with only a delete menu;
- the actions **Add hub** and **Add Room**.

**Findings:**

| Question | Finding (source) |
|---|---|
| A. Why do Room subentries exist? | They *are* the Room Configuration persistence. Issue #162 Owner decision B and DL-151 chose them ("One native config subentry per HTBW Room: the Room Configuration authority", `config_flow.py` docstring; `storage.py`). the ledger note on the application experience mechanism (2026-12-08, point 3) kept them: "Places writes the same subentries" |
| B. What does each subentry own? | `room_id` (the native Area ID, which is also `unique_id`) and the atomic Room Interaction Function Assignment records. It also holds the household vocabulary groups, resource assignments and function names (DL-163; `storage.room_subentry_data` keeps every other key) |
| C. Does Room Setup read or write them? | Yes, both. `websocket.ws_rooms_create` calls `async_add_subentry(… subentry_type=SUBENTRY_TYPE_ROOM …)`. Updates go through `commissioning.apply_atomically` (`async_update_subentry`, and add or remove only within Merge/Unmerge). Reads use `room_subentries` / `room_subentry_for` (`commissioning.py`, `subjects.py`) |
| D. Are they authoritative? | Yes, and they are the only authority for Room configuration. There is no other Room registry |
| E. Do runtime consumers depend on them? | Yes. `async_setup_entry` loads every Room subentry into `runtime_data.assignments` / `rooms`. Assignment health, the entity and device registry listeners, Room Interaction, Room Environment, discovery and diagnostics read them. The update listener reloads the entry on every subentry change |
| F. Merged Places | These are subentries of the same entry (`merged_room`), but **not** a supported subentry type. They have no Add or cog, only the delete menu, which is how §164 B deleted Bathrooms |
| G. Does P-09 depend on them? | P-09 protects `merged_room` subentries only and watches their disappearance. Room subentries have **no** recovery: a native delete of a Room row discards its vocabulary and Room Interaction records (§129 finding; DL-179 §5 M-5, open) |
| H. Does Add Room duplicate Places? | Yes, for the household. Both write the *same* record, so this is duplicate **UI** over one persistence, not competing persistence. The native flow is narrower: Add collects the Area, voice input and spoken response output; the cog edits the four Interaction Function Assignments and keeps vocabulary (`base`). The Owner already called it a transitional secondary path: "The integration page's Add Room may remain temporarily as a secondary path" (ledger note, 2026-12-08, point 3) |
| I. Can the native flow stop offering Add Room? | Technically yes, with supported means: remove `room` from `async_get_supported_subentry_types`. Consequences: Home Assistant's frontend builds **both** *Add Room* and the row cog from `supported_subentry_types` (`ha-config-entry-row.ts`, `ha-config-sub-entry-row.ts`, frontend `dev`), so the cog goes too. Existing Room rows stay, exactly as Merged Place rows do today (Core keeps and loads subentries of any type; `merged_room` has never been a supported type) |
| J. Can the subentries stay without a competing workflow? | Yes. With the flow unregistered, the rows remain as read-only records labelled by their `config_subentries.room.entry_type` translation. Places → Room Setup is the only editor |
| K. Must subentries stay visible? | Yes, there is no supported way to hide them. The frontend lists every subentry without a type filter, and the **delete** item is unconditional (`ha-config-sub-entry-row.ts`). Core's `config_entries/subentries/delete` checks no type (`components/config/config_entries.py`) |
| L. Would removing the workflow affect delete, reload, Repairs or recovery? | No. Native delete stays (unconditional), reload stays (update listener), and Merged Place Repairs and recovery are unchanged. The open risk is unchanged too: native **Room** deletion stays possible and unprotected (M-5) |
| M. Can it be simplified without a competing persistence model? | Yes, if only the flow registration changes. Persistence, records, Areas, Merged Places, P-09 and Concierge contracts are untouched |

**"Add hub".** This button is Home Assistant's own add-entry action for `integration_type: hub`. Its
flow already aborts, because the household `unique_id` is fixed. The supported way to hide it is
`"single_config_entry": true` in the manifest. **Not recommended:** Core then aborts every new flow
except ignore, reauth and reconfigure, with `single_instance_allowed`, once an entry exists
(`ConfigEntriesFlowManager.async_init`). That would abort the Voice Evidence App's **hassio
rediscovery**, which `async_step_hassio` uses to reconcile a rotated secret. The button's label can
be changed through `config.initiate_flow.user`, but it cannot be hidden safely.

**Gold impact.** `home-assistant-quality.md` cites the Room subentry `async_step_reconfigure` as the
evidence for **reconfiguration-flow** (Gold). Without it, that rule needs a new assessment. The
official exemptions are: no settings in the config flow; credentials only; every change needs a new
entry. The household config flow collects *Retain Enrollment Recordings*, which the Options flow
changes, so an exemption is not self-evident. A household-entry `async_step_reconfigure` for that
setting would be the conforming answer. **Gold must not be claimed until this is resolved.**

**Options:**

| Option | What changes | Effect |
|---|---|---|
| **A1 — Keep both (status quo)** | Nothing | Two editors over one record; the Integration page offers a narrower, older Room workflow |
| **A2 — Retire the native Room workflow (recommended)** | Remove `room` from the supported subentry types; strings and user guide | No Add Room and no cog; rows stay as records; Places is the one household workflow. Needs the Gold re-assessment above, possibly a household `async_step_reconfigure` |
| **A3 — A2 plus Room recovery** | A2, and M-5 individual Place recovery | Closes the native-delete gap for Rooms. Needs its own Owner approval under DL-179 §5 / §8; larger |
| Not viable | Hiding rows, blocking native delete, or moving Rooms out of subentries | No supported mechanism exists, or the change is a persistence migration (forbidden; DL-151) |

**Native-First assessment.** A2 uses only the supported subentry-type registration (Core
`ConfigFlow.async_get_supported_subentry_types`; the same pattern as Core integrations that register
only the subentry types they let users add). It introduces no deviation, so DL-175 is not triggered.

**Owner decision required (A).** Approve **A2**: retire the native *Add Room* and Room cog by
unregistering the `room` subentry flow. This includes:
- a bounded implementation;
- tests that existing Room subentries still load, display and delete;
- the reconfiguration-flow Gold re-assessment, adding a household `async_step_reconfigure` if
  needed;
- documentation.

Or keep **A1**. Separately, decide whether **M-5** (Room recovery against native deletion) is
scheduled now (A3) or stays deferred.

## 167. Package B — BehavesWell Core branding on the Integration page

| Item | Finding |
|---|---|
| A. Displayed asset | The Integration page header shows the **icon** (`brandsUrl(type: "icon@2x")`, `ha-config-integration-page.ts`), not the logo. The house-and-heart is `custom_components/htbw/brand/icon@2x.png` (or `dark_icon@2x.png`) |
| B / C / D. Origin | It is bundled locally and served by Home Assistant's brands proxy, `/api/brands/integration/htbw/…` (HA 2026.3 and later). Local images take priority over the brands CDN. `htbw` is not in `home-assistant/brands` |
| E. Cache | The proxy caches on disk, stale-while-revalidate; browsers also cache. That is **not** the cause here: the house-and-heart is the file actually shipped, and HA-DEV's brand files match HEAD byte-for-byte |
| F. Approved Core asset | Only the **wordmark** "BehavesWell Core" (`docs/visual-canon/wordmark/behaveswell-core.svg`). It ships as `logo.png` / `dark_logo.png` with `@2x` variants, which Home Assistant uses where it shows logos. **No square Core icon is approved.** Identity spec §15.9: "A wordmark is not legible as a square app icon… none is invented here. The integration's `icon.png` and `dark_icon.png` therefore stay the transitional house-and-heart icon… Requirement recorded: a square BehavesWell Core icon … to be designed and accepted before the transitional icon is replaced." |
| G. Registered? | The wordmark is registered as the logo (`76f0071`, #202). The icon was deliberately left transitional |
| H. Submission or release? | None is needed for a custom integration. The local `brand/` folder is the mechanism, and deployment copies it. A Core-catalog listing would use `home-assistant/brands`, and that is a separate, Owner-gated release step (#210) |
| I. Version | It does not affect the image. A restart may be needed for the brands proxy to rescan, and the browser cache can hold the old image for a time |
| J. Format | Brands rules: icon square, 256 px (512 px `@2x`), PNG, ideally transparent and trimmed. The current transitional icon is 256² / 512² RGB |

**Recommended correction.** None can be made with approved assets: substituting the wordmark, the
Places floor plan, the Interlock or the Homes That Behave Well house mark is forbidden (§15.1, §15.5,
§15.9; D3). The correction is to **design and accept a square BehavesWell Core icon** under a
separate design issue. Then replace the four icon files through the same `brand/` mechanism, which
needs no code change.

**Owner decision required (B).** Authorize a bounded BehavesWell Core **icon** design issue (the
§15.9 requirement). Or accept that the transitional house-and-heart icon stays until then. #226 cannot
correct it without newly generated artwork, which is not authorized.

## 168. Package C — Voice Evidence App branding

| Item | Finding |
|---|---|
| Deployment type | A **Home Assistant App** (Supervisor add-on) in this repository's App repository (`repository.yaml`; `apps/htbw_voice_evidence/config.yaml`, `slug: htbw_voice_evidence`, `stage: experimental`, version 0.1.5). It is built locally by Supervisor from the `Dockerfile` (no `image:` key). It is **not** an integration, so the brands proxy does not apply |
| Displayed icon | Supervisor's generic puzzle piece. **Cause: missing asset.** The App folder has no `icon.png` and no `logo.png`, so no metadata or cache is involved. `home-assistant-quality.md` already records this as an optional gap |
| *Experimental* | Shown from `stage: experimental` in `config.yaml`. It is correct and unrelated to the icon |
| Branding rule | The App presentation guide (contributors.home-assistant.io/apps/guides/presentation): `icon.png` square PNG, **128 × 128 recommended**, shown in the store and the installed list. `logo.png` PNG, about 250 × 100, shown on the App page. Both must look good on light **and** dark backgrounds; there is no dark variant |
| Approved asset | **Voice Evidence A** (§15.5): master `docs/visual-canon/products/voice-evidence.svg`; exports `png/products/voice-evidence-{light,dark}-128.png` (128², transparent, single ink). §15.10 says adoption needs "a separately authorized App issue" with the App's own tests and release |
| Gap | A single-ink transparent export suits only one theme: the light export's #1A1A1A ink nearly disappears on a dark theme. A both-theme `icon.png` needs a background treatment or a mid-tone ink, and that is a **derived** asset needing Owner approval. No approved **logo** lockup (mark plus "BehavesWell Voice Evidence") exists |
| Release | The App files come from the repository. Supervisor shows a new icon after a store refresh. By convention, an App change is a version bump with a CHANGELOG entry and the App's own gates (README). No catalog submission is involved |

**Recommended correction.** Under a **separate App issue, not #226**:
1. add `apps/htbw_voice_evidence/icon.png`, derived from the approved Voice Evidence A master, in a
   both-theme treatment the Owner approves;
2. optionally add `logo.png` once a lockup is approved;
3. bump the version and add a CHANGELOG entry.

It needs no runtime change, which stays out of scope.

**Issue ownership.** Voice Evidence branding belongs to the App, not to #226 (Places/People). No
existing issue covers it: #216 (closed) renamed the product, and #202 (closed) produced the master.
The agent recommends opening one; it has not opened one.

**Owner decision required (C):**
1. Approve opening a separate Voice Evidence App branding issue.
2. Choose the `icon.png` treatment: the dark-ink export on a light plate; a theme-neutral mid-tone
   ink; or another treatment of mark A.
3. Decide whether a `logo.png` lockup is wanted now.

## 169. Remaining Slice 2 acceptance matrix

Supersedes §159 / §163; their history stands.

| # | Gate | Status | Next action |
|---|---|---|---|
| A | P-09 recovery | **Owner runtime PASS (core lifecycle)**; failure and destructive paths automated only; **formal acceptance recommended** (§165) | Owner: record formal P-09 acceptance, or name a further check |
| B | Environmental Primary Authority, several sources | **Governance pending** (§59.1) | Owner decision |
| C | Environmental authority, Merged Places | **Governance pending** (§59.2) | Owner decision |
| D | Non-admin authorization | **Automated verified**; Owner pass missing | Owner: sign in as a household user |
| E | Keyboard and screen reader | **Automated verified** in part; §40 not signed off | Owner or agent-assisted §40 review |
| F | Narrow-width navigation overflow | **Remediation required** | Authorize a bounded fix |
| G | Persistence after a real HA-DEV restart | **Partly Owner-observed**: the restored Merged Place survived a restart (§164). An individual Place was not separately reported | Owner: confirm one individual Place after a restart |
| H | Duplicate Area-name rejection | **Automated verified** | Owner check |
| I | Area create/update failure recovery | **Automated verified**; failure path not Owner-observed | Owner check with H |
| J | Native Integration Room configuration | **Governance pending** (§166) | Owner decision A |
| K | Core Integration branding | **Governance pending**: blocked on an approved square Core icon (§167) | Owner decision B |
| L | Remaining governance decisions | **Governance pending**: P-06; P-07; §59.1 – §59.5; M-5 scheduling; Asset icons deferred (§123). M-6 decided | Owner decisions |
| M | Formal Slice 2 Owner acceptance | **Governance pending** | After A – L are resolved or deferred |
| — | Five buttons (§162) | **Implemented**; Owner HA-DEV visual check not reported | Owner check |
| — | Voice Evidence App branding | Outside #226 (§168) | Owner decision C |

## 170. Part XXIV validation record

- Owner evidence is recorded as reported, in §164 and a dated ledger note. Untested scenarios are
  labelled as automated evidence only.
- The three investigations are read-only. No application code, config flow, subentry, recovery code,
  brand asset, App file or HA-DEV configuration changed, and nothing was deployed.
- No new decision is made. The Packages A – C options await the Owner.
- Documentation checks and CI are in the #226 checkpoint.

---

## Part XXV — One household Integration: Room persistence boundary and migration decision package (2026-12-15)

**Owner direction (2026-12-15), recorded in a dated ledger note.** *Consolidate Native Integration
Configuration, Retire Visible Room Subentries, and Establish the Governed Persistence Boundary.*
The target experience is:
- one visible household Integration and one household configuration gear;
- no individual Room rows, *Add Room*, Room cog, or Room Rename/Delete;
- Places → Room Setup owns all household Room commissioning;
- native Home Assistant owns the Integration lifecycle.

The direction expressly does **not** authorize deleting, migrating or changing Room storage. This part
is the investigation and decision package; nothing in it is approved or implemented.

It supersedes §166's recommendation (A2), which retired only *Add Room* and the cog. A2 cannot meet
this target, because the rows and their Rename/Delete stay (§172).

**Grounding (2026-12-15).**
- **Repository:** HEAD and origin/main `0d5828d548eff17f0413dd2d62a94cea6efbeeed` on `main`, with a
  clean working tree.
- **Home Assistant:** HA-DEV `.HA_VERSION` 2026.12.2. Core source read from the local 2026.11.0
  package. Frontend read from `home-assistant/frontend` `dev`.
- **Official documentation:** contributors.home-assistant.io, *Config entries*, *Config subentries*,
  *Config flow*, and the Quality Scale rule *reconfiguration-flow*.

## 171. Current Room persistence (re-verified)

| Aspect | Room (`subentry_type: room`) | Merged Place (`merged_room`) |
|---|---|---|
| Native identity | `ConfigSubentry.subentry_id` (a ULID Core generates; changes if a subentry is recreated) | Same |
| Stable BehavesWell identity | `unique_id` = the native **Area ID** | `unique_id` = `merged~…` |
| Native Area relationship | `data.room_id` = the Area ID (DL-31: the Area stays authoritative) | `data.area_ids` (constituents; same Floor, DL-162) |
| Vocabulary groups, household names | `data.vocabulary` (DL-163, with resource IDs) and `data.function_names` | Same keys, for the overlay |
| Resources and Room Interaction | `data.assignments`: atomic records with native `entity_id` / `device_id` only (#201) | Same |
| Room Environment | **Not stored.** It is derived from native Area settings and discovery; no Primary Authority record exists yet (§59.1, §59.2) | Same |
| Merged membership | Implicit: an Area named in a Merged Place's `area_ids` | Explicit |
| Reload | Any subentry add, update or remove runs the update listener and reloads the entry (`__init__._async_update_listener`) | Same |
| Native deletion | A row's **Delete**, unconditional | Same; this is P-09's trigger |

**Every code path** (`custom_components/htbw`, at `0d5828d`):

| Module | Reads | Writes |
|---|---|---|
| `storage.py` | `room_subentries`, `merged_subentries`, `load_assignments` | Serialises `room_subentry_data` |
| `config_flow.py` | Duplicate check | `RoomSubentryFlow`: native *Add Room* (create) and the cog (update) |
| `__init__.py` | `async_setup_entry` loads every Room into `runtime_data.rooms`, keyed by `subentry_id`; `_async_retire_migrated_entry` | `async_migrate_entry`: the #201 → subentry migration (adds) |
| `commissioning.py` | `load_holder`, `merged_subentry`, `room_subentry_for`, Merged Place parsing | `apply_atomically` (add, update, remove, with undo) for Room Setup saves, Merge, Unmerge and rename |
| `websocket.py` | Place reads; `ws_rooms_create` / `ws_rooms_update` | `ws_rooms_create` adds a Room subentry. Updates go through `commissioning` |
| `subjects.py` | Places listing, Place detail, discovery, Merged Place detail | — |
| `recovery.py` | Merged Place snapshots (subentry shape, with `last_subentry_id`) and disappearance detection | Restore runs `async_add_subentry`. A governed change is bracketed so a reload is not taken for a deletion |
| `repairs_support.py` | Assignment health, using `runtime_data.rooms` by `subentry_id` for the Room title | Issues are keyed by entry, Area, function and reference, **not** by `subentry_id` |
| `diagnostics.py` | Room records, exposing `subentry_id`, `title` and `room_id` | — |

Other consumers:
- `vocabulary.py`, `interaction.py` and `environment.py` read through `Holder`, not subentries
  directly.
- The panel (`api.js`, `places.js`) addresses Places by Area ID or `merged~` ID, never by
  `subentry_id`.
- No device or entity is linked to a subentry; HTBW has none.
- 16 test modules build subentries directly.

**Conclusion.** The Room and Merged Place subentries are the **only** live Room configuration. They
are not duplicates. The `subentry_id` is persisted only in P-09 recovery records
(`last_subentry_id`) and exposed in diagnostics. Stable identity is the Area ID or the `merged~` ID.

## 172. Why Room rows appear, and whether they can be hidden (Option A)

**Why they appear.** Home Assistant's frontend lists **every** subentry of an entry
(`ha-config-entry-row.ts` → `ha-config-sub-entry-row.ts`). `render()` has no condition that hides a
row. For each row:

| Control | Condition (frontend `dev`) | Backend (Core) |
|---|---|---|
| Row | Always rendered | `config_entries/subentries/list` returns every subentry, unfiltered |
| Cog (reconfigure) | `supported_subentry_types[type]?.supports_reconfigure` | — |
| *Add Room* | One add action per key of `supported_subentry_types` | — |
| **Rename** | **Always** | `config_entries/subentries/update` (title); no type check |
| **Delete** | **Always** | `config_entries/subentries/delete` → `async_remove_subentry`; no type check |
| Devices, services, entities | Only when present | — |

**Supported hidden subentries: none.**
- `ConfigSubentry` has exactly `data`, `subentry_id`, `subentry_type`, `title` and `unique_id`. There
  is no visibility, hidden or system flag.
- The official *Config subentries* page defines a subentry as "a part of a config entry that users
  add, change, and remove on its own". It documents no hidden option.

**Option A is therefore unsupported.** Hiding rows, Rename or Delete would need a frontend workaround
or an undocumented internal mechanism, and the direction forbids both. Unregistering the `room` flow
(Option C) removes only *Add Room* and the cog; today's Merged Place rows show exactly that state.

## 173. Asset Intelligence comparison (`asset_intelligence` `07ddb86`, read-only)

| Question | Implementation evidence |
|---|---|
| A. Installation | One config entry: `unique_id = DOMAIN`, with a `single_instance_allowed` abort. It has `async_step_reconfigure` and an options flow, and no subentries |
| B. Persistence | One `homeassistant.helpers.storage.Store`, `asset_intelligence.storage`, version 1. It holds Assets, Rooms (keyed by Area ID), document-storage configuration, label profiles and system defaults |
| C. Panel reads and writes | A sidebar panel (`require_admin=False` for viewing). Writes go through registered integration services (`add_asset`, `update_asset`, `delete_asset`, …) that change the `AssetStore` and call `async_save` |
| D. Supported mechanisms | `Store` (public helper); config entry options; services; entity and device registries |
| E. Restart | The `Store` file is loaded in `async_setup_entry` |
| F. Deletion | Per-Asset `delete_asset` cascades documents and removes its registry entities. No `async_remove_entry`: the store outlives Integration removal |
| G. Migration and versioning | No `Store` migrate function. Normalisation is forward-only on load (`_ensure_*_structure`), then saved. An unreadable or non-dict store loads as **empty**, and the next save can overwrite it |
| H. Entities and devices | Each Asset is a **native device** (`identifiers {(DOMAIN, asset_id)}`) with sensor and binary-sensor entities. Assets are never config entries or subentries |

**What carries over:**
- one household entry;
- governed records in an integration-owned `Store` keyed by stable IDs, written only through the
  integration's own authorized operations;
- native identity (Areas, devices) referenced, never copied.

**What must not be copied:**
- silent empty-on-unreadable loading (it conflicts with "no silent data loss" and DL-179 M-2);
- the absence of versioned migration;
- the absence of a removal policy (DL-179 M-6 Option A sets one for HTBW).

Asset Intelligence is implementation evidence, not authority (direction §10).

## 174. Supported integration-owned storage (Option B)

**Mechanism.** The public Storage helper (`homeassistant.helpers.storage.Store`). It provides:
- `version` and `minor_version`, with a migrate function called as `migrate_func(version,
  minor_version, data)`;
- `atomic_writes=True` (`write_utf8_file_atomic`);
- a newer stored *major* version makes the store read-only, never overwritten;
- an undecodable file is moved aside as `.corrupt.<timestamp>` by Core;
- `async_remove()` for the owning integration.

HTBW already uses it for `htbw.merged_place_recovery` (DL-179 M-2).

**Consistency with the governing architecture:**
- **Not a competing registry.** Areas, Floors, devices, entities and People stay native and are only
  referenced (boundary Category 1). The store would hold **only** the Room/Merged Place records the
  subentries hold today. It replaces the carrier and adds no copy.
- **Supported Home Assistant architecture.** Integration-owned records in `Store`, presented through
  the integration's own UI, are a documented pattern. The persistence ADR records the property the
  Owner wants: "No native, resident-facing action independently removes a Store-backed file", unlike a
  config entry or subentry (`adr-governed-record-persistence-mechanism.md`).
- **Recovery stays distinct.** The live configuration store is a **separate key** (proposed
  `htbw.place_configuration`). The recovery store is never the live store, and live behaviour never
  reads recovery evidence (DL-179 M-1).
- **Governance change required.** The DL-151 placement table
  (`adr-htbw-persistence-placement-and-external-storage-lifecycle.md`, row *Room / Merged-Room
  configuration → Config Subentry*) and the `config_flow.py` / `storage.py` design (#162 Owner
  decision B) name subentries. Option B therefore needs an Owner-approved amendment of that accepted
  placement. AGENTS.md: changing an accepted ADR needs separate Owner authorization.

**Native-First (DL-175).** `Store` is a supported public mechanism, so Option B is not a native-first
*deviation*. It is a change to an accepted HTBW architecture decision and needs explicit approval on
that ground.

## 175. Decision matrix

| Criterion | **A** Keep subentries, hide them | **B** Integration-owned `Store` | **C** Keep subentries, retire *Add Room* and the cog |
|---|---|---|---|
| Native support | **Unsupported**: no hidden flag (§172) | Supported (`Store`, config-entry migration) | Supported (subentry-type registration) |
| Remove visible Room rows | No | **Yes** | No |
| Remove Room cog / *Add Room* | Only by C's means | Yes | Yes |
| Remove Room Rename / Delete | No | **Yes** | No (unconditional) |
| Persistence model | Unchanged | One versioned store of Room and Merged Place records | Unchanged |
| Migration complexity | — | **High**: one-time, two-file (config entries plus store) | None |
| Data-loss risk | — | Present during migration, mitigated by §177. Afterwards **lower**: no UI delete path | Unchanged: native Delete still discards a Room (M-5 gap) |
| Identity preservation | — | Area ID and `merged~` ID kept; `subentry_id` retired | Unchanged |
| Merge/Unmerge | — | Same rules; multi-subentry `apply_atomically` becomes one atomic store write | Unchanged |
| P-09 | — | Trigger changes (§178). Separately approved rework | Unchanged |
| Individual Place recovery | — | Native-delete path removed; corruption and restore paths remain (§179) | Native-delete gap remains |
| Reload and restart | — | No reload per save. In-memory runtime updated after a verified write; reload on options only | Unchanged |
| Gold | — | reconfiguration-flow re-assessed (§180) | Same re-assessment needed |
| Platinum maintainability | — | Typed store schema, strict-typed module, explicit migrations | Leaves the storage structure on the native UI |
| Future People | — | **Directly reusable**: Person extensions in a governed store, never subentries | Repeats the visible-subentry pattern |
| Long-term cost | — | One store module and migrations to maintain; less subentry bookkeeping | Lowest now; the target experience is unmet |
| **Meets the Owner target** | **No** | **Yes** | **No** |

**Recommendation: Option B,** the smallest *supported* architecture that meets the target. C is
smaller but cannot remove rows, Rename or Delete. A has no supported mechanism. Do not implement any
of it before the Owner approves the §176 – §181 contract.

## 176. Proposed target architecture (for approval; not approved)

1. **One household config entry**, unchanged: `unique_id` `htbw_household`. Its **options flow is the
   one household gear**: retention, External Storage, Voice Identity enablement, and future
   Integration-wide settings and providers. Connection data from hassio discovery stays in entry data.
   External Storage authorization and paths are unchanged.
2. **No supported subentry types.** `async_get_supported_subentry_types` returns `{}`, and
   `RoomSubentryFlow` is retired.
3. **Place configuration store:** `Store(hass, 1, "htbw.place_configuration", minor_version=1,
   atomic_writes=True)`.

   ```text
   { "entry_id": <household entry_id>,
     "places": { "<area_id>": { "room_id", "assignments", "vocabulary"?, "function_names"?, "title" } },
     "merged":  { "merged~…": { "title", "area_ids", "assignments", "vocabulary"?, "function_names"? } },
     "migrated_from": { "config_entry_version": "2.1", "at": <ISO>, "inventory_sha256": … } }
   ```

   Records keep today's data dictionaries **byte-for-byte**: the same keys, the same assignment
   dictionaries (timestamps, participation), the same vocabulary. `title` carries the subentry title
   for display parity only; Areas remain the source of names.
4. **One write path.** `commissioning` writes the whole store once per governed change, reads it back
   to confirm (as `RecoveryStore` does), then updates `runtime_data`. A failed or unconfirmed write
   leaves memory untouched and reports failure (no fabricated success).
5. **Fail closed on unreadable configuration.** If the store is unreadable, or a newer major version,
   setup raises `ConfigEntryError` with a translated reason and a Repairs issue, and **never** starts
   empty. This deliberately differs from Asset Intelligence (§173).
6. **Integration removal.** `async_remove_entry` also removes the place store. This extends M-6
   Option A ("Integration-owned … records … removed") to active configuration, and needs explicit
   Owner confirmation.
7. **Admin-only writes** stay where they are today (websocket `require_admin`, Repairs fix flows). No
   elevated path is added and non-admin access is not expanded.
8. **Diagnostics** list Places by Area ID or `merged~` ID, with the same redaction.

## 177. Lossless migration design (proposal)

**Mechanism:** Core's config-entry migration. The `ConfigFlow` major `VERSION` goes 2 → 3, and
`async_migrate_entry` runs before setup.
- A **major** bump is chosen deliberately. Core refuses to set up an entry whose stored major version
  is higher than the code's (`config_entries.py`, "version … higher than the current version"). An
  older HTBW reinstalled after migration therefore **fails visibly** instead of starting with no
  Rooms.
- A minor bump would let the old code run against an empty subentry set.

**Pre-conditions (stop if any fails; nothing changes):**
1. The entry is the household entry: version 2, `unique_id` `htbw_household`.
2. Every `room` / `merged_room` subentry parses (`load_holder`, `parse_merged`). On a parse failure,
   stop, log, and raise a Repairs issue that names the Place. Nothing is invented or skipped.
3. No two subentries share a stable ID, and no Area is in two Merged Places.
4. **No unresolved P-09 record** (`missing`) and the recovery store is readable. Otherwise stop and
   ask the household to Restore or Remove permanently first, so that recovery evidence is never
   silently re-based.
5. The place store is either absent, or present with `migrated_from.inventory_sha256` equal to the
   current inventory (a re-run).

**Sequence** (synchronous between awaits only where Core requires it; each step idempotent):

| Step | Action | Crash or restart here |
|---|---|---|
| 1 | **Inventory:** canonical JSON of every Room and Merged Place subentry (type, `unique_id`, title, data), its SHA-256, and counts (Places, Merged Places, assignments, groups) | Nothing has changed; a re-run starts over |
| 2 | **Backup:** write the inventory to a one-time `Store` `htbw.place_configuration.premigration` (atomic) and read it back | The backup exists and the subentries are intact; a re-run overwrites the identical backup |
| 3 | **Write the place store** from the inventory (atomic) and **read it back**. Verify every record equals its subentry data, then the counts, then the SHA-256 | Store written, subentries intact: a re-run verifies and continues. A mismatch stops (below) |
| 4 | **Re-base P-09:** under `MergedPlaceRecovery.governed`, convert each tracking record's snapshot from subentry shape to store shape. Drop `last_subentry_id`; bump the recovery schema minor version; record a `migrated` event. Read back | Old-shape records remain until written; the step is idempotent per record |
| 5 | **Remove legacy subentries**, one at a time, under `governed` so P-09 records no deletion. Before each removal, re-verify that the store holds an identical record | Partial removal: the store already holds everything; a re-run removes the rest |
| 6 | Set the entry to `version=3, minor_version=1`. Only now does migration report success | A crash before this step re-runs from 5 |
| 7 | Setup loads from the store and verifies the counts against `migrated_from` | A mismatch raises `ConfigEntryError`; nothing is changed |

**Mapping:**

| From | To |
|---|---|
| `room` subentry `unique_id` (Area ID) | `places[<area_id>]` |
| its `data` | Same dictionary verbatim |
| its `title` | `title` |
| `merged_room` `unique_id` | `merged["merged~…"]` |
| `subentry_id` | **Retired**. It was never stable identity, and it is recorded only in the premigration backup |

**Preservation guarantees.** Every individual Place and Merged Place, Area ID, `merged~` ID,
constituent `area_ids`, vocabulary group, household name, assigned `entity_id` / `device_id`, Room
Interaction record (including participation and timestamps) and explicit selection is copied
verbatim, then verified.

Not touched:
- native Areas, Floors, devices and entities;
- entry options (retention, External Storage, Voice Identity) and entry data (App connection);
- assignment Repairs issues, whose IDs never used `subentry_id`.

Room Environment holds no stored records today, so none can be lost. Nothing is recreated, renamed,
invented or reassigned.

**Stop and rollback conditions:**
- *Any failure before step 5:* the subentries are untouched and authoritative. Migration returns
  `False`, so the entry shows a migration error and does not run on partial state. The place store and
  backup are left in place as evidence (no deletion), and the next start re-runs.
- *Any failure during step 5:* the store is complete and verified, and the subentries are partly
  removed. The next start resumes step 5. Data exists in full in the store and the backup at every
  point.
- *Owner rollback after success:* re-install the previous release **and** restore the Home Assistant
  backup taken before upgrading. A Home Assistant backup is a mandatory release-note precondition,
  covering `core.config_entries` and `.storage`. An HTBW-provided reverse migration is **not**
  proposed: Core has no supported downgrade path, and the major-version guard makes a mismatch fail
  safely.
- **Corrupt or unavailable source:** stop at the pre-conditions. **Unavailable resources** (a missing
  entity or device) are copied unchanged. They are not a migration failure; assignment health keeps
  reporting them.
- **Failed storage writes:** `Store` logs and does not raise, so every write is confirmed by read-back
  before the next step.

**Verification before reporting success:** per-record equality, counts and the inventory hash (steps
3 and 7). Then the post-migration acceptance tests (§181) on HA-DEV, run by the Owner.

## 178. P-09 recovery impact

| P-09 element | After Option B |
|---|---|
| Unexpected native Merged Place deletion | **Disappears**: there is no row and no native Delete. The DL-179 §164 Owner evidence remains valid for releases up to migration |
| Snapshots and fingerprints | Re-based to the store shape (step 4). The fingerprint covers the record's canonical content, with no `subentry_id` |
| Detection trigger | Changes from "subentry missing" to "record missing from the live store, or the live store unreadable or reset" (for example a `.corrupt` move or an older backup restored). This needs a separately governed design |
| Repairs, Restore, Remove permanently | Remain as the household path. Restore writes the record into the live store, not a subentry |
| Normal Unmerge | Retires evidence (unchanged); one atomic store write |
| Restart recovery, bounded events, stable `merged~` identity | Unchanged in principle |
| M-6 Option A | Unchanged for recovery evidence; extended to the place store by §176.6, which needs confirmation |

Removing the Recovery Foundation is **not** proposed. Any trigger or schema change needs a separate
DL-179 amendment.

## 179. Individual Place recovery (M-5)

- **Option B removes** the main native destructive path: deleting a Room row.
- **Remaining loss modes:** an undecodable store moved aside by Core; restoring an older Home
  Assistant backup; disk faults; a software defect.
- **Option B makes M-5 more tractable.** The live store and the recovery store can protect individual
  Places with the same foundation, keyed by Area ID. Native Areas are never recreated or duplicated.
- M-5 stays **deferred** and is not implemented here. The Owner decides its schedule (§182 D5).

## 180. Gold and Platinum

- **Rule: `reconfiguration-flow` (Gold).** "It lets users change what they entered during setup …
  from the menu of the integration entry, without removing it and setting it up again." The current
  evidence is the Room subentry cog, which both B and C remove.
  - **The Places UI does not satisfy the rule.** It is not the entry's menu.
  - **The options flow covers** the only value entered in the household setup flow: *Retain Enrollment
    Recordings*, stored in options, plus hassio-discovered connection data that discovery reconciles.
    This supports an **exemption** ("Integrations without settings in their config flow …"). Because
    retention *is* asked during setup, the exemption is an interpretation, not self-evident.
  - **Conservative alternative:** a household `async_step_reconfigure` for retention. It duplicates
    the options flow.
  - **Agent recommendation:** record `reconfiguration-flow: exempt` with that justification. Re-check
    it against the official rule wording at implementation, and **do not claim Gold** until the
    assessment is recorded.
- **Other Gold and Platinum rules affected:**
  - `diagnostics`: update, same redaction.
  - `repair-issues`: new store-unreadable issue.
  - `config-entry-unloading`: unchanged.
  - `test-coverage`: migration, every stop condition and resume.
  - Platinum `strict-typing`: the new module stays in strict mypy.
  - No claim is made now.
- **"Add hub"** remains (§166): hiding it with `single_config_entry` would abort hassio rediscovery.
  It aborts as already configured and creates no second entry. Its effect on target criterion 1 is
  for the Owner to judge (§182 D6).

## 181. Future People, and proposed acceptance tests

**People (Slice 3; not started).**
- Person extensions follow Option B's pattern: native Person and User records stay authoritative
  (DL-149).
- BehavesWell Person configuration goes in a governed, versioned, integration-owned store, **never**
  in config subentries.
- It is written only through Person Setup's authorized operations, with DL-179 §9 ("configuration
  recovery is not authorization recovery") and privacy review first.
- No Person store is introduced until its contract is approved.

**Proposed acceptance criteria (future work; not claims).** Each maps to the direction's list:

| # | Test | Evidence |
|---|---|---|
| 1 – 2 | The Integration page shows one household entry with one gear (options flow) | Owner HA-DEV observation; config flow test (no supported subentry types) |
| 3 – 6 | No Room or Merged Place rows, *Add Room*, cog, Rename or Delete | Owner observation; test that the entry has zero subentries after migration |
| 7, 13 | Every Place and Merged Place, with its records, matches the pre-migration inventory exactly; Areas unchanged | Migration tests over synthetic multi-Place fixtures; an Owner spot-check of named Places (for example Bathrooms, Den) against a pre-upgrade screenshot |
| 7 | Stop conditions: unparsable subentry, duplicate ID, unresolved P-09 record, unreadable stores, write-verify failure, crash after each step 2 – 6, downgrade refused | Automated, one test each |
| 8 | Places is the only commissioning surface | Config flow and Places tests |
| 9 | Merge → commission → Unmerge → re-merge, cross-Area resources, no duplicates, same-Floor rule | Existing Merge/Unmerge suite against the store; Owner re-run |
| 10 | P-09 Repairs, Restore and Remove permanently on the new trigger | Per the separately approved DL-179 amendment |
| 11 | Configuration survives reload and restart | Automated; Owner restart |
| 12 | Retention, External Storage and Voice Identity settings unchanged | Automated option equality; Owner check |
| 14 | Gold rules reassessed and recorded | `home-assistant-quality.md` |
| 15 | No second registry: Areas and devices only referenced; the recovery store is never read for live behaviour | Tests and code review |
| 16 | No Production change | Deploy only to HA-DEV (#224) |

## 182. Owner decisions required

| # | Decision | Options |
|---|---|---|
| **D1** | Target persistence architecture | **Approve Option B** (§176), amending the DL-151 placement row *Room / Merged-Room configuration → Config Subentry* to an integration-owned store; or keep C, which leaves the rows; A is unsupported |
| **D2** | Migration contract | Approve §177: major version 3, pre-conditions, sequence, backup store, stop and rollback rules, and a mandatory pre-upgrade Home Assistant backup |
| **D3** | P-09 re-basing | Approve a DL-179 amendment: store-shaped snapshots, the new detection trigger, and migration refused while a recovery record is unresolved (§178) |
| **D4** | Integration removal | Confirm that M-6 Option A also removes the active place store (§176.6) |
| **D5** | M-5 individual Place recovery | Schedule it with D1 or keep it deferred (§179) |
| **D6** | "Add hub" | Accept it as Home Assistant's add-entry action (it aborts), or ask for a separately investigated discovery redesign |
| **D7** | Gold `reconfiguration-flow` | Accept an evidence-recorded exemption, or require a household reconfigure step (§180) |
| **D8** | Future People | Confirm that Person extensions use a governed store, never subentries (contract first) |

Until D1 – D3 are approved, **nothing changes**:
- Room subentries remain the authority;
- *Add Room* and the cog remain;
- P-09 is unchanged.

## 183. Part XXV validation record

- Read-only investigation. No application code, subentry, storage, recovery, Merge/Unmerge, HA-DEV or
  Production change. Nothing deployed. Asset Intelligence not modified.
- The Owner's target direction is recorded in a dated ledger note. **No migration architecture is
  recorded as approved.** The DL-151 placement, DL-179 and #162 decision B are unchanged.
- Documentation checks and CI are in the #226 checkpoint.

---

## Part XXVI — Formal P-09 acceptance; Integration reconciliation; branding issues; Slice 2 procedures (2026-12-15)

Owner direction *Consolidate Outstanding Owner Decisions, Record P-09 Formal Acceptance, Prepare
Product Branding Issues, and Reconcile Remaining Slice 2 Requirements* (2026-12-15).
- **Grounding:** HEAD `a910a05` on `main`, with a clean working tree. The preceding investigation is
  Part XXV, checkpoint 7753543104.
- **Contradiction check:** none found that blocks the dependent records.
  - Part XXV recommends a persistence change (Option B), but that is a proposal awaiting D1 – D3.
    Nothing here depends on it.
  - The Owner's P-09 decision names `675a8a1`. The runtime tests ran on the HA-DEV deployment of
    `cf983d3`, which contains `675a8a1` plus the M-6 Option A removal fix (§161), which does not
    touch the tested paths. This is a precision note, not a conflict.

## 184. Formal P-09 Owner acceptance

**Owner decision (2026-12-15):** "Formally accept the tested P-09 Merged Place recovery lifecycle.
OWNER ACCEPTANCE: PASS FOR THE GOVERNED TESTED LIFECYCLE." The implementation is `675a8a1`, governed
by DL-179.

| Checkpoint | Owner-verified (HA-DEV) |
|---|---|
| A. Normal Unmerge | PASS: Merge and Unmerge completed; resources stayed with their Areas; no false Repairs issue |
| B. Unexpected deletion | PASS: Bathrooms deleted natively and disappeared; Repairs detected it and named Bathrooms and its Areas; recovery evidence available |
| C. Restoration | PASS: Restore succeeded; Powder Room and Guest Bathroom membership, the Temperature vocabulary and all three resources returned; cross-Area assignments preserved; no duplicates; the issue cleared |
| D. Restart persistence | PASS: the restored Bathrooms survived a restart, and an unresolved issue survived a separate restart |
| E. Permanent removal | PASS: the issue cleared and did not reappear; the Areas stayed separate; nothing was restored automatically |

**Evidence boundaries (automated only; no Owner runtime acceptance is claimed):**
- confirmation-checkbox refusal;
- disabled-Integration deletion (the Owner chose not to run it, which is not a failure);
- corrupt recovery-file handling;
- failed recovery writes;
- complete Integration removal.

The 22 recovery tests (§148) and the M-6 tests (§161) remain their evidence.

**M-6 Option A** stands as decided on 2026-12-11 (§161), and no removal test is repeated. The
recovery foundation is unchanged. Recorded in a dated ledger note and appended to DL-179. Slice 2 is
**not** accepted by this.

## 185. Reconciliation of the Integration configuration investigation (Part XXV)

| | Status |
|---|---|
| **A. Approved target experience** | Owner direction (2026-12-15 ledger note): one household entry and gear; no Room rows, *Add Room*, cog, Rename or Delete; Places owns commissioning; native Home Assistant owns the lifecycle |
| **B. Verified supported architecture** | Hiding subentries is **unsupported** (§172). Unregistering the `room` flow is supported but insufficient. An integration-owned `Store` is supported and meets the target (§174, §175) |
| **C. Proposed persistence migration** | Option B, §176 – §177. **Not approved** |
| **D. Migration risks** | Two-file non-atomicity (config entries plus store), handled by verify-before-remove and resume. Downgrade, handled by a major version bump. Unresolved P-09 records, handled by refusing to migrate. A store that fails to load, handled by failing closed and never starting empty (§177) |
| **E. Owner decisions** | §182 D1 – D8 (restated in §191) |

**Native dependency safeguards (Option B as proposed):**
- **Household entry.** It stays the authority: unique ID, options and the hassio connection data are
  unchanged. Only the Room carrier moves.
- **External Storage.** Its options (`external_storage_path`, Voice Identity enablement), the
  authorization flow (DL-152) and root markers are untouched. Migration step 7 verifies option
  equality.
- **Voice Evidence connection.** A correction to the direction's wording: the App does not use the
  *Add hub* button. The dependency is that the only supported way to *hide* Add hub is the manifest
  `single_config_entry`. Core's `async_init` would then abort the App's hassio rediscovery with
  `single_instance_allowed`, so a rotated secret would never be reconciled through
  `async_step_hassio`. Option B keeps `async_step_hassio` and does **not** set `single_config_entry`,
  so **Add hub stays** (it aborts as already configured). The connection lifecycle is preserved.

## 186. Gold `reconfiguration-flow`: replacement evidence

- **Rule:** `reconfiguration-flow`, Gold (contributors.home-assistant.io/core/quality-scale/reconfiguration-flow/):
  "users can change the setup of an entry without removing it". The rule's exemptions include
  "Integrations without settings in their config flow".
- **Current evidence (unchanged while the cog exists):** the Room subentry `async_step_reconfigure`.
- **What setup collects:**
  - `async_step_user` collects only *Retain Enrollment Recordings*, written to **options**
    (`data={}`);
  - `async_step_hassio_confirm` adds the discovered App connection, which discovery itself reconciles;
  - the Options flow (`HTBWOptionsFlow.async_step_init`) changes retention, External Storage and Voice
    Identity.
- **Proposed replacement evidence** (to take effect only when the cog is retired, D7):
  - **(a) Exempt.** Every user-entered setup value is an option, changeable through the Options flow
    without removing the entry; connection data is reconciled by discovery.
  - **(b) Conservative.** A household `async_step_reconfigure` for retention, which duplicates the
    Options flow.

  The agent recommends (a), with the evidence above. The wording "without settings in their config
  flow" is not an exact fit, so the Owner decides (D7).
- **No Gold regression is permitted.** The cog is not retired, and `home-assistant-quality.md` is not
  changed to the new evidence, until D7 is decided. Gold is not claimed.

## 187. Branding issues

| Item | Ownership | Issue |
|---|---|---|
| BehavesWell Core square Integration icon | This repository (`custom_components/htbw/brand/`) | **#227**: design, Owner approval, brand-image adoption, light and dark, runtime check |
| Voice Evidence App icon | This repository (`apps/htbw_voice_evidence/`) | **#228**: mark A, theme-safe treatment, App packaging, version and CHANGELOG, light and dark, runtime check |

- Open issues were searched first and no duplicate existed.
- Both are outside #226's scope. Neither is implemented, and no artwork was generated.

## 188. Remaining Slice 2 acceptance matrix

Supersedes §169; its history stands. **Code?** means whether code is required; **Owner?** means
whether Owner approval is required.

| # | Gate | Governing requirement | Current implementation | Automated evidence | Owner runtime evidence | Remaining gap | Code? | Owner? | Next step |
|---|---|---|---|---|---|---|---|---|---|
| A | Integration configuration consolidation | Owner target 2026-12-15; DL-151; DL-175 | Room subentries, *Add Room* and cog visible | — | The Owner observed the current page | Persistence decision; the target is not met | Yes (migration) | **Yes** (D1 – D8) | Owner decides §182 |
| B | Environmental Primary Authority, several sources | DL-62, DL-157, DL-171; §59.1 | Native Area setting for temperature and humidity; others show one source or list several | `test_room_environment.py` | Derived Room Environment PASS | No stored Primary Authority record | Yes, after the decision | **Yes** | Owner decides §59.1 |
| C | Environmental authority, Merged Places | DL-157; §59.2 | Derived; `can_change` false | Room Environment tests | As B | Decision | Yes, after the decision | **Yes** | Owner decides §59.2 |
| D | Non-admin authorization | #226; DL-109, DL-169 | Backend admin-only writes; minimized reads | Authorization tests | None | Owner pass | No | No | §189.1 |
| E | Keyboard and screen reader | ui-patterns §40; DL-172 | Combobox, focus rings, modal focus | Markup and keyboard tests; headless focus check (§153) | Mouse workflows only | Owner pass; §40 sign-off | Possibly | No, unless a deviation is found | §189.2 |
| F | Narrow-width primary navigation | ui-patterns §29 – §38; DL-172; §94.2 | Compact menu when Home Assistant reports `narrow`; scrolling tabs otherwise | Narrow screenshots show overflow | None | Defect | Yes (bounded) | **Authorization** | §190 |
| G | Individual Place after a real restart | DL-171 §9 – §10 | Subentries through Core | Harness restart tests | Merged Place survived restarts (§164) | One individual Place | No | No | §189.3 |
| H | Duplicate Area name rejected | DL-173 | Native refusal shown in the modal | Modal refusal tests | None | Owner check | No | No | §189.3 |
| I | Area create/update failure recovery | DL-173 | The modal keeps its values | Modal tests | Create and update success PASS | Failure path | No | No | §189.3 |
| J | Environmental governance | §59.1 – §59.5 | — | — | — | Decisions | Depends | **Yes** | Owner decisions |
| K | P-06 and P-07 | §27, §118 | — | — | — | P-06 geometry; P-07 lighting baseline | Depends | **Yes** | Owner decisions |
| L | Individual Place deletion and recovery | DL-179 §5 (M-5); §179 | Native Room Delete discards configuration; no recovery | — | — | Unprotected path until A is decided | Yes, if scheduled | **Yes** (D5) | Decide with A |
| M | Formal Slice 2 review | #226 | — | — | Partial PASS; P-09 formally accepted (§184) | All of the above | — | **Yes** | After A – L are resolved or deferred |
| — | Five buttons (§162) | DL-172 | Implemented | Node tests | Not reported | Owner look | No | No | During §189.3 |

P-09 is **formally accepted** (§184) and leaves the open list. Voice Evidence branding is outside
#226 (#228).

## 189. Owner acceptance procedures (not run by the agent)

Use **non-critical test Areas only**. Each check is separate, and the agent performs none of them.

### 189.1 Non-admin

Sign in as a household user who is **not** a Home Assistant administrator.

| # | Step | Expected |
|---|---|---|
| 1 | Open BehavesWell Core → Places, then one Place | The Places list, counts and Place pages are visible. No names, entities or devices are shown beyond counts |
| 2 | Look for Room Setup save, Area create/update, Merge, Unmerge and Rename | None offered; nothing editable |
| 3 | Open Settings → Areas | Home Assistant refuses or hides editing (native permission) |
| 4 | Open Settings → Repairs (if any issue exists) | Fix flows are administrator-only. No Restore or Remove permanently |

**Automated evidence:** backend `require_admin` tests and minimized-read tests.

### 189.2 Accessibility (keyboard and screen reader)

| # | Step | Expected |
|---|---|---|
| 1 | Keyboard only: Tab through the header, navigation and a Place | Logical order; a visible focus ring on every control |
| 2 | Open a resource selector; type to search; arrow keys; Enter; Escape | Filtering works; the option is chosen with Enter; Escape closes without choosing |
| 3 | Open Create Area; Tab inside; Escape; Cancel | Focus stays in the modal, Escape and Cancel close it, and focus returns to the opener |
| 4 | Screen reader (NVDA or Narrator) on a Place and the selector | Controls, buttons and the combobox are announced with labels; state changes are announced |
| 5 | Narrow window (phone width) | Usable without horizontal scrolling of the content (navigation: §190) |

**Automated evidence:** markup and keyboard tests and the headless focus check. No Owner pass
exists, and §40 is not signed off.

### 189.3 Restart and Area failure

| # | Step | Expected |
|---|---|---|
| A | Note one individual Place's groups and resources; restart HA-DEV | Identical after the restart |
| B | Create an Area with an existing Area's name | The native refusal is shown; nothing is created |
| C | Create an Area with a duplicate name (the reliable failure), then correct it | The typed values stay after the refusal |
| D | Update a test Area to an existing name | Refused; the pending values stay; the Area is unchanged |
| E | During B – D | No success message appears for a refused write |
| F | Settings → Areas after B – D | Native Area records are unchanged |
| — | Five buttons (§162) | Rounded Home Assistant buttons |

## 190. Narrow-screen navigation: bounded remediation requirement (not implemented)

**Requirement.** At widths down to 320 px, in light and dark, the primary navigation must not cause
horizontal page scrolling or clipped destinations.
- Every destination (Home, People, Places, Assets, Review & Readiness, Settings, Help, About) stays
  reachable by pointer and keyboard, with the current destination indicated.
- Use the Home Assistant Design System: the existing compact menu (`nav.primary.compact`), Home
  Assistant tokens, 48 px targets and focus rings. No new navigation model; the accepted shell
  (the 2026-12-08 application experience ledger note; UX/IA §18 – §26) is preserved.

**Bounded steps:**
1. Reproduce on HA-DEV and in the harness at 320, 360 and 600 px, with Home Assistant's `narrow` both
   true and false.
2. Identify the overflowing element: the primary tab list, `nav.perspectives`, or the header. The
   §94.2 observation was made in a harness with a scripted `narrow`.
3. Correct only that element. For example, switch to the compact menu by available width as well as
   by Home Assistant's `narrow`, or contain the tab scroller within the header.
4. Add narrow-width tests.
5. The Owner verifies on a phone-width window.

**Authorization required before any code.**

## 191. Future People, and Owner decisions still required

**People (Slice 3, not started).** People keep:
- native Person identity and native Person/User relationships;
- BehavesWell Person Setup, global Capability discovery and Person-scoped commissioning;
- Person services and preferences under governed privacy and authorization;
- no duplicate Person registry.

Person configuration is **never** a set of visible Integration subentries. It goes in a governed
store once its contract is approved (§181; D8). Configuration recovery is not authorization recovery
(DL-179 §9).

**Owner decisions still required:**

| # | Decision |
|---|---|
| D1 – D3 | Room persistence architecture, migration contract and P-09 re-basing (§182) |
| D4 | M-6 Option A extended to the active place store |
| D5 | M-5 individual Place recovery: schedule or defer |
| D6 | Add hub stays (recommended) |
| D7 | Gold `reconfiguration-flow` replacement: exemption (a) or reconfigure step (b) (§186) |
| D8 | People use a governed store, never subentries |
| E1 | §59.1 and §59.2 environmental authority; §59.3 – §59.5 |
| E2 | P-06 geometry and P-07 lighting baseline |
| E3 | Authorize the §190 narrow-navigation remediation |
| E4 | #227 and #228: schedule and approve design candidates when presented |

## 192. Part XXVI validation record

- Formal P-09 acceptance is recorded in a dated ledger note and appended to DL-179, with its
  evidence boundaries.
- Branding issues #227 and #228 were created after a duplicate search; neither is implemented.
- Documentation only. No code, configuration flow, P-09, branding asset, App, HA-DEV or Production
  change. Nothing deployed.

---

## Related documents

- [decision-ledger.md](decision-ledger.md) (DL-166, DL-167, DL-168, DL-169, DL-170, DL-171, DL-172, DL-173, DL-174, DL-175, DL-176, DL-177, DL-178, DL-179, and their Notes)
- [open-decision-issue-index.md](open-decision-issue-index.md)
- [../models/room-configuration.md](../models/room-configuration.md)
- [../models/operational-trust.md](../models/operational-trust.md)
- [../architecture/foundation-room-interaction-roles-specification.md](../architecture/foundation-room-interaction-roles-specification.md)
- [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md)
- [../patterns/ui-patterns.md](../patterns/ui-patterns.md)
- [../development/implementation-checklist.md](../development/implementation-checklist.md)
