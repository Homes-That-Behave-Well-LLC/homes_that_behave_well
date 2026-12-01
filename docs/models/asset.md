# Asset Model

> **Document status: Canonical model.**
> Terminology: [glossary.md](glossary.md). Owning responsibility: **Foundation** (descriptive
> knowledge). Significance and care belong to **Stewardship**: [stewardship.md](stewardship.md).

---

## Purpose

The HTBW asset model provides the **descriptive knowledge** the framework requires: what exists, what
it is, where it is, what it relates to, and what is known about it.

## Question answered

*What exists, and what do we authoritatively know about it?*

---

## Relationship to the standalone product

The standalone **Asset Intelligence** integration remains a separate released product with its own
lifecycle, and **it is not retired**. This refoundation does not merge, modify, deprecate, or create
compatibility requirements for it.

HTBW Core may learn from its concepts, contracts, and household outcomes. HTBW Core is **not** required
to depend on it or copy its implementation. **HTBW Core does not consume it as an ongoing runtime
evidence source, enhancement dependency, or capability dependency — mandatory or optional (DL-121)**;
Asset Intelligence is solely an **optional predecessor-product migration source**. See
[../architecture/greenfield-mandate.md](../architecture/greenfield-mandate.md).

> **HTBW must never require Asset Intelligence to be installed** (**DL-51**). It is never a
> prerequisite, never a mandatory **DL-41** dependency, and never a condition of any resident-facing
> outcome. **HTBW absorbs equivalent functionality directly.**

**A resident's investment survives the transition.** Where a household already holds asset knowledge
in the standalone product, HTBW offers a **one-time, authoritative, terminating adoption** of it
(**DL-52**) — never a runtime dependency, never continuous synchronisation, and never shared
authority. **Relationships and limits are adopted as declarations; service history is adopted as
Stewardship Care Evidence of kind `attested`; and observational history is never adopted as a Truth
Fact.** **Scope, artifact custody, and coexistence are settled by DL-110**: an adopted document
becomes a new, independently HTBW-governed artifact anchored to its HTBW Asset, surviving the source
product's own uninstall; coexistence resolves directly from DL-52's own authority-transfer language.
The generic acceptance-capture **surface** remains **OD-93**. See
[../architecture/adr-product-disposition-and-legacy-adoption.md](../architecture/adr-product-disposition-and-legacy-adoption.md).

---

## What an Asset is

A **thing** the household has declared matters, whether or not it is device-backed:

- Device-backed: televisions, speakers, networking equipment, appliances, HVAC equipment
- Non-device: artwork, instruments, furniture, collections, documents, vehicles, structures

An Asset is **not** a Home Assistant Device. One Asset may map to zero, one, or several Devices.

> **People are not Assets. Pets are not Assets.**
>
> A Person and a Pet are distinct object types with their own definitions, and both may carry
> Stewardship care obligations **without being modelled as property**. No record in this repository
> represents a household member — human or animal — as an Asset, an inventory item, or an equipment
> record, and none may.
>
> The Pet model is consolidated in [pet.md](pet.md) (Issue #144). This document keeps only the
> distinction.

**That an Asset exists does not establish that it matters.** Registration is descriptive knowledge
owned here; **significance is a separate, household-declared judgement owned by Stewardship**. An
unregistered thing may matter enormously, and a registered one may matter not at all.

---

## Descriptive knowledge the asset model provides

- What exists
- Authoritative asset identity
- Asset type and capabilities
- Location
- Relationships
- Documentation
- Manuals
- Photos
- Purchase and installation records
- Manufacturer and model
- Serial number
- Warranty
- Service provider
- Environmental or operating limits
- Maintenance-relevant metadata
- Physical and logical relationships
- Rooms served
- Person, pet, room, or home relationships
- Caretaker-of and owner-of relationships, as relationship *types*; the caretaker assignment itself is
  owned by [stewardship.md](stewardship.md). **`caretaker-of` is many-to-many** — one Asset may have
  multiple current caretakers, and one Person may be caretaker of multiple Assets; the Asset's own
  "Caretakers" view is a projection over Stewardship's single assignment record set, never an
  independently editable copy (**DL-71**)

---

## Object distinctions

**Do not automatically treat a Home Assistant Device, Home Assistant Entity, HTBW Asset, Person, Pet,
Room, or Service as the same object.**

| Object | Definition | Distinguishing property |
|---|---|---|
| Home Assistant Device | A platform registry object | Exists because an integration created it |
| Home Assistant Entity | A platform state-bearing object | Carries state; is not a household concept |
| HTBW Asset | A household thing that matters | May have no device at all; carries provenance, documentation, and lifecycle |
| Person | A human household member | Carries roles, consent, identity evidence, authority |
| Pet | A non-human household member | Carries obligations; is not a Person |
| Room | An interaction context | Is a place plus an interaction definition |
| Service | An external provider relationship | Is a relationship, not a thing in the home |

A single physical object may be an Asset **and** be represented by several Devices and many Entities.
The Asset is the household-meaningful object.

---

## Asset-scoped content

| Content | Notes |
|---|---|
| Authoritative asset identity | The formal name, for example *1918 A.B. Chase 6' Grand Piano*. *Clarified 2026-12-01 (**DL-158**): the Asset's **identity** is its stable HTBW Asset identifier (**DL-104** Subject Type + Subject ID); the formal name is descriptive and may change. Native Device identifiers and Asset-derived Entity `unique_id`s derive from the identifier, never the name* |
| Documentation | Manuals, photos, receipts, appraisals, certificates |
| Service plan | Owned as an obligation by Stewardship; referenced here |
| Environmental limits | Operating and preservation limits the asset requires. **The same pattern — a declared requirement, a current Truth Fact, and a Stewardship evaluation — extends to Person Environmental Requirements without converting a Person into an Asset** (**DL-61**) |
| Warranty | Coverage window, provider, terms reference |
| Maintenance history | Record of what was done and when |
| Assigned caretaker | A reference to the Stewardship-owned caretaker assignment, expressed as a Foundation caretaker-of relationship |
| Rooms served | An asset may serve more than one Room |

An asset's **authoritative name is never replaced by a vocabulary term.** "Piano" is an interaction
alias in a Room; the asset remains *1918 A.B. Chase 6' Grand Piano*. See
[contextual-vocabulary.md](contextual-vocabulary.md).

---

## How the asset model and Stewardship cooperate

They must not be collapsed into one indistinguishable responsibility.

| Question | Owner |
|---|---|
| What is this thing, and what do we know about it? | Asset model (Foundation) |
| Where is it, and what does it relate to? — as **declared** knowledge | Asset model (Foundation), through the `located-in` relationship |
| **Where is it *now*?** | **Truth**, as a Location Fact with confidence, provenance, freshness, and validity |
| What are its environmental limits, as a property of the thing? | Asset model (Foundation) |
| Does it matter, and how much? | Stewardship |
| What care does it require, and when? | Stewardship |
| Is a care obligation currently met, due, or overdue? | Stewardship |
| Who is accountable for it? | Stewardship (owns the caretaker assignment), recorded through a Foundation caretaker-of relationship |
| Is its environment currently within limits? | **Truth** |
| Should we do something about it now? | **Concierge** |

Worked example:

```
Asset model:   The piano requires 40–60% relative humidity.
Truth:         The Music Room is at 31% relative humidity.
Stewardship:   The piano's preservation obligation is unmet.
Operational Trust: Humidifier control is permitted autonomously; notification requires no confirmation.
Concierge:     Raise humidity, notify the caretaker, and explain.
```

---

## Participation and exposure

Asset existence does **not** imply participation in any Room's interaction model, and participation
does not imply exposure. See [room-configuration.md](room-configuration.md).

An asset may be:

- known and not participating (a Sonos Beam excluded from music)
- participating and not exposed (a temperature sensor feeding a composite fact)
- exposed as an individual (the TV)
- exposed as part of a group (one of seven shades)
- exposed as a knowledge asset (the piano)

A deliberate exclusion (the Beam, above) carries its own governed metadata — a required structured
reason, scope inherited from the Participation record itself, and temporality — never a fifth
Existence/Participation/Exposure/Authority state. See
[room-configuration.md](room-configuration.md), *Exclusion Metadata (DL-103)*.

---

## Native representation

Governed by **DL-31** and
[../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md).

> **Amended 2026-12-01 by DL-158 (Owner decision; #217): Model B is the accepted target. Read the table and
> paragraphs below through this note; they are retained as historical and are not rewritten.**
>
> **Verified predecessor evidence.** The Asset Intelligence integration creates a native Device for
> **every** governed Asset. It is integration-owned, carries an `asset` label, is assigned to an Area,
> owns an **At Risk** diagnostic Entity with ordinary Recorder history, and supports diagnostics and other
> Device/Entity surfaces. That Device is the native projection point through which the Asset becomes a
> first-class Home Assistant participant.
>
> **Target structure:**
>
> | Relationship | Meaning |
> |---|---|
> | Asset Record → **HTBW-owned Asset Device** (managed Asset label) → **Asset-derived Entities** | The Asset's governed native projection. Asset-derived Entities include At Risk, governed asset/Stewardship projections (**DL-61**), and future accepted ones |
> | Asset Record → **Attached Device** | A native Device whose integration provides operational/technical representation related to the Asset, **held by reference** (`device_id`). It is never made HTBW's Device |
> | Asset Record → **Attached Tracker** | A tracking source providing evidence about the Asset's **location** — a Truth Location Fact source. **The tracker is not the Asset** |
>
> **Why.** Since Core 2026.8 a Device belongs to a single config entry, and identifiers are unique per
> config entry. HTBW therefore does not try to make a product integration's Device its own (registering
> its identifiers would fork a separate Device), does not link Asset projections onto another
> integration's Device, and does not use `via_device_id` to express attachment. The Asset Device and the
> product Device have different responsibilities.
>
> **Identity.** Asset Device identifiers and Asset-derived Entity `unique_id`s derive from the stable HTBW
> Asset identifier, never the display name. Migration from the predecessor's name-derived identifiers is
> **DL-52** adoption with lineage: the source identifier is kept as provenance, and predecessor history
> is not relabelled as HTBW history.
>
> **Durable Asset information versus changing Device information.** Ask: *does this describe the durable
> physical Asset, or the Device's current technical condition?*
>
> | Durable — the Asset record | Changing — stays Device-owned, never copied |
> |---|---|
> | Manufacturer/make, model, serial number, acquisition, warranty, documentation, installer, custody, stewardship, maintenance history, environmental limits, expected life, disposition history | Firmware, BIOS, operating-system and software versions, IP address, connectivity, update status, live technical state, integration diagnostics |
>
> **Seeding from an Attached Device.** Guided Commissioning populates durable identity fields Home
> Assistant already knows (manufacturer, model, serial number when available) and shows missing fields
> as unset/unknown. The household may supply missing values or leave them unknown, and **nothing is
> invented**. A seeded value enters the Asset record only on household acceptance (**DL-52**). Once
> accepted, durable identity is **never silently overwritten** by a later Attached Device report. A
> mismatch is **reconciliation evidence**: the wrong Device was attached, the equipment was replaced,
> integration metadata changed, or the physical Asset changed.
>
> **Attached Device lifecycle.** Removing or replacing the Attached Device is a reported broken anchor
> (Repairs only where actionable, **DL-65**). The Asset and its Asset Device are unaffected. Re-attachment
> is a household action, never automatic matching by name, model, or vendor (**DL-55**).
>
> **Area.** The Asset Device's Area projects the Asset's location. An Attached Device's Area may be offered
> as a proposal; it is never copied as authority.
>
> **Superseded in the table below, for the target architecture only:** "Do not create an additional Device,
> and do not copy manufacturer, model, serial number, versions, or Area assignment", and "may create a
> native Device" only for Assets with no native backing. Versions and Area are still never copied.

An Asset is **not** a Home Assistant Device. It may nonetheless **be represented by** one, and where a
native representation exists the household gains dashboards, automations, targeting, Area
relationships, and Assist without HTBW building a parallel hierarchy.

| Case | Required behaviour |
|---|---|
| The Asset is already backed by one or more existing Devices | **Reference them.** Do not create an additional Device, and do not copy manufacturer, model, serial number, versions, or Area assignment |
| The Asset has no native backing — artwork, an instrument, furniture, a collection | The integration **may create a native Device** for it through the supported registration pattern, so the Asset is natively visible |
| The Asset spans several Devices | The Asset remains the single household-meaningful object. It does not become several Assets |

**This is the accepted endpoint-identity anchor where more than one technical provider represents one
physical presentation endpoint** (for example a speaker visible through more than one integration) —
see **DL-55** and [room-configuration.md](room-configuration.md). No new identity construct is created
for that case; where the household has not declared the endpoint as an Asset at all, the Room
Configuration participation reference itself is a sufficient anchor.

Once a native Device exists, Home Assistant is authoritative for the registry entry and its native
fields. HTBW retains the device identifier and only the Asset knowledge Home Assistant does not hold:
identity, documentation references, provenance, appraisal and warranty references, environmental and
operating limits, relationships, and rooms served. **These need not all live in one record or one
responsibility** — significance and care remain **Stewardship's**, current conditions remain
**Truth's**, and documents remain anchored in connected storage rather than copied.

> *Clarified 2026-12-01 (**DL-158**):* Home Assistant stays authoritative for **its Device's** registry
> fields. The Asset record is authoritative for the **physical Asset's durable identity** — manufacturer,
> model, and serial number included — even where an Attached Device also reports them. A divergence is
> reconciliation evidence, not a second authority. Changing technical state is never copied.

### Asset Type

**Asset Type is authoritative in HTBW and owned by Foundation**, as descriptive knowledge of *what
this thing is*. It is not a user-interface filter, and it is not owned by a Label.

| Layer | Owner | Status |
|---|---|---|
| Asset Type | **Foundation (asset model)** | **Authoritative.** Changed only through the governed HTBW mechanism |
| Native Label | Home Assistant owns the Label object | **A derived, HTBW-managed projection** of the authoritative type |
| Device class | Home Assistant | **Not available.** Device `entry_type` supports only `None` and `service`; device classes are entity classifications. **No custom "Asset" device class may be claimed** |

Fine Art, Sculpture, Collection, Antique, Furniture, and Instrument are **examples, not a closed
taxonomy**.

Required behaviour for the managed projection:

- Residents maintain **the type only**. They must never be asked to maintain type and labels separately
- HTBW maintains its **reserved** labels; resident-created labels are **never removed or overwritten**
- **A failed or missing label projection never silently changes the Asset Type**
- Reconciliation, where reported, uses the existing Repairs boundary (**DL-65**)
- **A projected Label is never read back as Asset Type, Significance, Trust, or behavioral policy**
  (**DL-150**) — closing the legacy Asset Intelligence defect (**#155**) in which a label string drove
  debounce/alerting policy directly

**The reserved taxonomy's naming, seeding, collision handling, versioning, retirement, and
reconciliation mechanism are accepted as DL-150** (**OD-68**, closed): a stable internal HTBW taxonomy
key plus a stable Home Assistant `label_id` identify each managed Label; the reserved namespace is
`HTBW · Asset Type · <Display Name>`; a label-name match alone never proves HTBW ownership; seeding and
reconciliation are idempotent; a resident-created name collision is never adopted, overwritten, renamed,
or deleted; a retired managed Label is never automatically deleted or silently reclaimed; and
class-level behavioral defaults, where they exist, attach to the authoritative Asset Type, never to the
derived Label. See
[../architecture/adr-managed-label-projection-mechanism.md](../architecture/adr-managed-label-projection-mechanism.md).

### Asset-derived Entities

Where an Asset-related value is useful natively, it may be **published as an Entity**. The Entity is a
**projection**: it never becomes a second authority for a value another responsibility determines.
Obligation state remains **Stewardship's**, current conditions remain **Truth's**, and the projected
value stays explainable back to its inputs. Which values are projected, on which entity platform, and
with which state vocabulary is **resolved by OD-69 (closed — DL-61)** — HTBW defines no "asset health"
state model, and none is invented here.

> **Terminology clarified 2026-12-01 by DL-158.** *Asset Health* is a **household-facing view or
> capability** derived from governed asset-model and Stewardship evaluations — At Risk, environmental-limit
> evaluation, maintenance and stewardship conditions, and other accepted Asset-derived evaluations. It is
> **not** a state model, score, or state machine, and the rule above stands. Asset-derived Entities live on
> the **HTBW-owned Asset Device** (Native representation, above).

---

## Consumes

- Home Assistant Device, Entity, and Area references where applicable
- Connected-storage documents anchored to the asset

## Provides

- Authoritative asset identity and descriptive knowledge
- Capability descriptions consumed by Room Configuration and Concierge
- Environmental and operating limits consumed by Stewardship and Truth
- Relationships consumed across the framework

## Explicit non-responsibilities

The asset model does **not** decide significance, own obligations, evaluate current conditions, grant
authority, or orchestrate.

---

## Failure behavior

| Condition | Behavior |
|---|---|
| Backing Device removed | Report a broken anchor; retain the asset and its knowledge |
| Attached Device removed or replaced *(DL-158)* | Report a broken anchor; the Asset and its HTBW-owned Asset Device are unaffected; re-attachment is a household action, never automatic matching |
| Attached Device reports durable metadata differing from the accepted Asset record *(DL-158)* | Surface as reconciliation evidence; never overwrite durable Asset identity |
| Documentation unreachable in connected storage | Report unavailable; do not claim absence |
| Asset location unknown | Represent as unknown; do not default to a Room |
| Duplicate assets suspected | Surface for household resolution; do not auto-merge |

## Deletion and cleanup

**The Asset is the governing parent of its documentation** (**DL-45**). Foundation owns the Asset and
its documentation anchor; Stewardship owns significance and care, not the document artifact.

| Event | Required behavior |
|---|---|
| **A single document is deleted** | The artifact is removed, its governed reference is removed or tombstoned, empty dependent structures may be removed, and **the Asset remains** |
| **The Asset is deleted** | All associated artifact references are enumerated; every document without an overriding retention or preservation rule is deleted; Asset-specific structures are removed once empty; **cleanup failure is surfaced**; and deletion is **not reported complete while mandatory cleanup remains unresolved**, unless the accepted lifecycle supports a pending-cleanup state |
| **Storage is unavailable during cleanup** | **Deletion is not claimed.** A governed pending-cleanup state is retained, the reference is not discarded, and reconciliation follows once storage returns |
| **A hold or retention floor applies** | The artifact remains, governed and explained. **Cleanup never silently overrides a Preservation Hold or a retention floor** |

Historical governance records may remain where required, **but they must not retain the document
payload without authority**. The backing Home Assistant Device follows its own lifecycle and is
**never removed because an artifact structure was cleaned**.

Documents are reached through the Asset and its document list — **never through a storage hierarchy**
(**DL-44**).

## Privacy considerations

Asset records may reveal value, ownership, and household absence patterns. Visibility of asset value,
documentation, and location history is governed by Operational Trust policy.

## Explainability requirements

Any decision that relied on an asset's limits, warranty, service relationship, or caretaker records
that fact and its source in the Decision Trace.

---

## Representative scenarios

- [../scenarios/room-vocabulary.md](../scenarios/room-vocabulary.md) (piano knowledge)
- [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md)

## Open decisions

| ID | Question |
|---|---|
| OD-01 | Home Assistant representation strategy for HTBW Assets — the representation rule is accepted as **DL-31**; the residual is the persistence shape of governed records |
| OD-02 | **Closed — DL-43, DL-44, DL-45.** Documentation, manuals, photos, and records are located through a governed artifact reference; file formats remain capability-specific |
| OD-68 | **Closed — DL-150.** Reserved Asset Type label taxonomy and its projection mechanism |
| OD-69 | **Closed — DL-61.** Which Asset-related values are projected as Entities, on which platform, and with which state vocabulary — resolved: no asset-health scale is invented; a projected Entity resolves back to its Asset, projects `unknown` honestly, and is never externally writable (stale cross-reference corrected during the OD-68/DL-150 review) |
| OD-20 | **Resolved as DL-121.** No runtime consumption of the standalone Asset Intelligence product, mandatory or optional; it is solely an optional predecessor-product migration source (**DL-52**/**DL-110**) |

## Related documents

- [stewardship.md](stewardship.md)
- [room-configuration.md](room-configuration.md)
- [../architecture/connected-storage.md](../architecture/connected-storage.md)
- [../contracts/foundation-contract.md](../contracts/foundation-contract.md)
