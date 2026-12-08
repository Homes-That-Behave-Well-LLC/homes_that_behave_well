# BehavesWell Visual Identity and Iconography — Design Specification (#202)

> **Document status: Active — subordinate to the HTBW canonical architecture.**
> The working design specification for Issue **#202**, the owner of the governed Visual Canon
> ([../governance/document-lifecycle.md](../governance/document-lifecycle.md), *Visual artifacts*).
> Canonical authority: [north-star.md](north-star.md), [framework.md](framework.md),
> [adr-behaveswell-framework-foundation-core-edition-and-context-identity.md](adr-behaveswell-framework-foundation-core-edition-and-context-identity.md)
> (**DL-153**), and [../models/glossary.md](../models/glossary.md). Where this document conflicts with
> canonical authority, canonical authority prevails. **No visual asset is accepted by this document.**
> A design element becomes canonical only by explicit Owner acceptance recorded on #202.

## 1. Purpose, provenance, and decision states

This document recovers into repository governance the design decisions reached during the #202 design
work conducted with Microsoft Copilot, which the Owner could not complete in the issue before the
Copilot session ended. The source is the Owner-supplied handoff *"BehavesWell Visual Identity &
Iconography: Design Decisions and Handoff Summary"* and the Owner's execution direction, both supplied
to Claude Code on 2026-12-08. It also consolidates the requirements already recorded in #202's body
and comments. It replaces neither: #202 remains the issue of record, and its existing requirements
continue to apply.

This document is the durable specification so that either engineering agent can resume #202 from the
repository. It defines no new architecture. The Framework, Foundation, Core, Edition, and product
vocabulary are consumed from **DL-153** and **DL-154** unchanged.

**Decision states.** Every design element carries exactly one state. An element is never promoted
without recorded evidence.

| State | Meaning |
|---|---|
| **Governed** | Architecture or terminology formally established in repository governance |
| **Selected** | A concept direction chosen by the Owner |
| **Concept approved** | A visual concept explicitly accepted by the Owner (a reference image, not a canonical asset) |
| **Prototype** | Constructed as a precise asset, not yet accepted |
| **Validated** | Tested against the requirements in this document |
| **Owner accepted** | Explicitly approved by the Owner for canonical use |

Generated concept images are **design references only**, never canonical vector assets.

## 2. Settled architecture (Governed)

Not open for redesign in #202:

- **Six Framework stages**, presented top to bottom: 6 Concierge · 5 Continuity · 4 Stewardship ·
  3 Operational Trust · 2 Identity · 1 Truth (**DL-153**).
- **Layer 0 Foundation** is the implementation substrate, **not a seventh stage**. The current
  Foundation is Home Assistant. Other Foundations are possible only through separately governed,
  validated editions; none is implemented or approved.
- **BehavesWell Core** is the software product. Its current and only edition is **BehavesWell Core,
  Home Assistant Edition**. The Core product mark is the same across editions.
- **BehavesWell Voice Evidence** (**DL-154**, #216) and **BehavesWell Extended Intelligence** (formerly
  Home Steward; home_steward#6, commit `0bec5b8` in that repository) are **independent products**.
- **Context identities:** Homes That Behave Well (HTBW), Buildings That Behave Well (BTBW), Spaces That
  Behave Well (STBW) — founding contextual research programs (DL-153 ADR, Context).
- **Subject-first UI architecture** (UX/IA document §18), unchanged by #202. #202 supplies visual
  assets, never navigation or commissioning architecture.
- **Explainability and Governance are cross-cutting concerns**, never additional Framework stages.

Rename references: BehavesWell Core `079df5a`, BehavesWell Voice Evidence `dbd5b61` (both in this
repository); BehavesWell Extended Intelligence `0bec5b8` (home_steward repository).

## 3. Visual ontology — four shape languages (Selected)

The geometry helps people distinguish architectural roles. Not every BehavesWell icon sits in the same
container.

| Visual form | Meaning | Members |
|---|---|---|
| **Coloured circle**, Home Assistant-derived | Subject navigation: *what we are working with* | People, Places, Assets |
| **BehavesWell Interlock block** | Foundation and the six Framework stages: *the responsibilities applied to it* | Foundation, Truth, Identity, Operational Trust, Stewardship, Continuity, Concierge |
| **Independent abstract product mark** | A BehavesWell software product: *the software in use* | BehavesWell Core, BehavesWell Voice Evidence, BehavesWell Extended Intelligence |
| **Architectural house mark** | Residential ecosystem identity | Homes That Behave Well (BTBW and STBW identities: future, not designed here) |

The families look related without suggesting identical architectural responsibilities. This reconciles
with the six distinctions DL-153 and UX/IA §24 require: subject navigation; Layer 0 Foundation; the six
stages; the Core product identity; the HTBW context identity; and the independent products. Foundation
and the six stages share the Interlock family, but Foundation's role must remain distinguishable (§6.4;
decided by **D1**: glyph, Layer 0 labelling and placement, with identical geometry). The Core mark and the independent products share the product-mark family, but
each is a distinct mark.

## 4. Governing design principles

- **Native First. Native Extended.** **Brand the concepts. Keep platform interactions native.**
- Sophisticated, architectural, calm, intentional, restrained, understandable, premium without
  ornament, consistent with Home Assistant. Not a competing Home Assistant icon library.
- #202's existing exclusions continue to apply: no playful, gamified, heavily illustrative, rainbow,
  generic smart-home, or generic AI aesthetic; no HTBW replacement for Home Assistant interaction
  concepts (Edit, Delete, Settings, Device, Entity, Area, Floor, Label, standard selectors, and so on).

## 5. Subject navigation (Selected; Places concept approved)

These are the only permanently coloured circular category icons in the Core navigation. Each is a
white pictograph on a solid circular field, like Home Assistant's own Settings navigation. They must not
compete with the Framework iconography.

**Verified Home Assistant source values.** From `home-assistant/frontend`,
`src/panels/config/config-sections.ts`, commit `119e077a544c33789d62a154478400560f5c299e` (`dev`,
fetched 2026-12-08). Re-verify against the Home Assistant release in use before production.

| Home Assistant section | Icon | `iconColor` |
|---|---|---|
| People (`/config/person`) | `mdiAccount` | `#5A87FA` |
| Areas (`/config/areas`) | `mdiSofa` | `#E48629` |
| Devices & services (`/config/integrations`) | `mdiDevices` | `#0D47A1` |

### 5.1 People — Selected

- Retain the Home Assistant People symbol (`mdiAccount`): white person silhouette on a `#5A87FA`
  circle. No new BehavesWell person icon.
- Represents the Person as a subject, never identity resolution or access authorization.

### 5.2 Places — Concept approved

Owner approval of the generated concept: *"That is perfect."* The image is a concept reference, not a
canonical SVG master; it is not held in this repository. Inspired by a simple UniFi room icon, as an
original interpretation, not a copy.

- `#E48629` (Areas) circular field; white architectural floor-plan geometry.
- Near-square exterior perimeter; two interior partition stubs that do not meet (D5, below).
- One exterior door that opens **inward**: the door leaf and swing arc lie **entirely inside** the
  perimeter.
- No furniture, no drafting annotations, no unnecessary detail.

**Updated concept reference (Owner-supplied 2026-12-08).** The Owner supplied an updated Places concept
image, described as *"the updated icon for Areas in the BehavesWell UI"*. It shows:
- an orange circle and a white, near-square perimeter with rounded outer corners;
- **two interior partition stubs** that do not meet: one dropping from the top wall, left of centre,
  and one projecting from the left wall at mid-height;
- one door on the right exterior wall, opening inward. Its leaf and quarter-circle swing arc lie inside
  the perimeter.

The image's orange is approximate; the prototype uses the verified `#E48629`. The image is not stored in
this repository; the Owner is asked to attach it to #202 as the concept record.

**Decided (D5, Owner direction 2026-12-08):** *"Use the Owner-approved Places image with two interior
partition stubs as the preferred concept. Reconcile the written specification accordingly. Do not treat
the generated image as a canonical SVG."* The two-stub concept governs; the earlier one-partition
wording is superseded. The canonical master will be a constructed SVG, not the generated image.

### 5.3 Assets — Concept approved; canonical SVG pending

- `#0D47A1` (Devices & services) circular field.
- Simplified white pictographs of **a device**, **a sofa**, and **a framed object or picture**: Assets
  include technology and ordinary or meaningful possessions.
- Simple and readable at navigation sizes.
- **Design-review note (not a decision):** Home Assistant's Areas icon is `mdiSofa`. The Assets sofa
  must be checked so it does not read as Areas or Places (Stage 3 validation item).

## 6. BehavesWell Interlock (Selected structural concept)

### 6.1 Origin and name

The connection geometry derives from a horizontal cross-section through the tops of the letters
**HTBW**. The profile has four characteristic connectors: a short left connector; a long central
connector; a short angled connector; and a further short connector carrying the distinctive
**W-derived diagonal** geometry. The W diagonals must be preserved. The working name evolved from *HTBW
Interlock* to **BehavesWell Interlock**; the HTBW typography remains its historical geometric
inspiration.

### 6.2 Construction requirements (binding)

- A tall central body carrying the semantic glyph.
- **Four male connectors projecting upward** from the top edge.
- **Four complementary female recesses** cut into the bottom edge.
- Straight vertical sides.
- **Identical mating geometry across every block.**
- A lower block's male connectors enter the upper block's female recesses: the stack must be
  physically capable of interlocking. Concept images that placed male connectors on both edges were
  wrong and are rejected.
- **Exact complementarity is required**, not resemblance: the female recess profile is the male
  connector profile, so any two blocks mate without gaps or overlaps.

### 6.3 Meaning

- **Every block is interchangeable.** Foundation + Identity + Concierge interlock as cleanly as the
  full seven-layer stack.
- Connectors represent **membership and composability**. They never represent dependencies, readiness,
  configuration completeness, required neighbouring stages, stage order, or operational state.
- Only architecturally applicable responsibilities appear for a subject. **Partial stacks are
  legitimate**; a missing block never implies an incomplete or broken system.

### 6.4 Foundation within the Interlock — decided (D1)

DL-153 ADR §11 requires *"a distinguishable Layer 0 Foundation treatment"*; UX/IA §24 says Foundation
*"may be visually compatible with the Interlock system; its semantic role must stay distinguishable from
the six stages"*; #202's first acceptance criterion requires a Foundation treatment *"distinguishable
from the six stages."* The handoff gives Foundation the same block and identical mating geometry,
distinguished by its glyph. A distinct glyph alone distinguishes Foundation only as each stage is
distinguished from the others.

**Decided (D1, Owner direction 2026-12-08):** *"Preserve identical BehavesWell Interlock mating geometry
for Foundation and all six Framework stages. Distinguish Foundation through its structural glyph, Layer 0
labeling in educational views, and architectural placement. Do not introduce a special connector
profile."* Foundation therefore uses the same block, with no special connector profile. Its Layer 0
role is carried by three things together: the structural glyph (datum, beams and piers), Layer 0
labelling in educational views, and its placement at the base of every stack.

### 6.5 Colour and theme treatment (requirements established; not validated)

- **Light theme:** white or theme-compatible light block; black or near-black outline and glyph; clear
  connector geometry; no decorative shadow.
- **Dark theme:** dark or theme-compatible block; white or warm-white outline and glyph; clear
  negative-space recesses. **Optically validated**, never assumed from a simple inversion.
- **Operational UI is monochrome-first.** No seven-colour rainbow. Colour is never required to identify
  a responsibility.
- **Educational colour** (large stack, website, workbooks, presentations, video) may use a controlled
  progression.
- **Colour heritage** to consider, exact values to be verified from original assets: navy + cyan/blue
  (HTBW logo and Voice Evidence heritage); navy + warm gold (Framework educational poster).

## 7. Framework semantic glyphs (Selected directions; not final vector assets)

| Layer | Selected metaphor | Status |
|---|---|---|
| 0 Foundation | Structural datum + piers | Selected metaphor; clean prototype needed |
| 1 Truth | Geometric eye | Selected; refinement pending |
| 2 Identity | Encircled or targeted Person | Selected; refinement pending |
| 3 Operational Trust | Shield containing a closed padlock | Selected |
| 4 Stewardship | Leaf with supporting structure | Leaf selected; support geometry to refine |
| 5 Continuity | Infinity-derived persistent thread | Selected; refinement pending |
| 6 Concierge | Direction A compositional/orchestration symbol | Selected; refinement pending |

**Foundation.** Explored and set aside: modular Home Assistant-like house, relational frame, bedrock,
tree roots, open book with roots, structural corner with roots. Piers are preferred over roots
because the language is architectural, not organic. Construction: three vertical beams rising upward
(front corner beam tallest; shorter rear-left and rear-right beams); no crossbeams, no roof, no
completed building silhouette; a strong structural datum or footing; three geometric piers descending
beneath it; no soil texture, no roots. The upward structure stays undefined (it could support a home, a
building, a specialized space, or another environment). Meaning: the platform and durable model on
which the six stages operate — for this edition, Home Assistant and BehavesWell Core's governed
extensions to its native model.

**Truth.** From the original Framework poster and the Direction C board: *what can the environment see
to be true in this moment?* Simple, geometric, line-based, not anatomical; readable at 20–24 px; an
optional subtle internal focal element for present-state interpretation. Sensors provide evidence;
Truth interprets it in context. Never a generic visibility control or status indicator.

**Identity.** Direction B: a person-like form within a surrounding circle, suggesting resolution of a
particular Person. Distinct from the People subject circle (a Person exists in the model) because
Identity is the system determining whom it believes the Person to be. Never implies that Voice Evidence
alone resolves identity.

**Operational Trust.** Shield: the environment protects the boundary. Closed padlock: authority is
checked before access or action. Explored: shield, unlocked padlock, controlled passage, locked
padlock. *Authority is not presumed.* The locked padlock is a stable semantic symbol, never a statement
that an action is currently denied. Simple shield outline; closed padlock inside; minimal detail; no
checkmark; no locked/unlocked or green/red variants. #202's caution applies to refinement: Operational
Trust is broader than cybersecurity, so the glyph must not read as generic security iconography.

**Stewardship.** The green leaf from Direction A and the original Framework language: care,
preservation, sustaining what matters, continuing attention. A subtle supporting form adds obligation
and accountability so the leaf does not read as ecology or plant care. Stewardship is a Framework stage,
**not** BehavesWell Extended Intelligence, which must never use the leaf.

**Continuity.** The Direction A infinity symbol: persistence, memory, resumption, experience following a
Person across Places and time. It may indicate a persistent thread moving between two contexts. Never a
generic refresh, sync, cloud backup, or endless-automation loop.

**Concierge.** The Direction A compositional symbol: orchestration, contextual interaction, multiple
governed contributions, an appropriate outcome. Composition, not magic. Avoid microphone-only,
chatbot, robot, bellhop bell, AI sparkle, and generic assistant imagery.

**Education copy.** #202's per-icon phrases must be validated against canonical Framework text before
use. In particular, #202's Foundation phrase (*"What is this and how does it belong to the Home?"*)
predates DL-153's Layer 0 framing (north-star.md: *"What platform model and native capabilities provide
the substrate?"*).

## 8. Product marks (Selected territories; no mark selected)

Product marks are independent of the Interlock blocks and the subject circles. They answer *which
product is this?*, never *which responsibility is this?* (Identity ≠ Voice Evidence; Foundation ≠ Core;
Concierge ≠ any product).

### 8.1 BehavesWell Core

The governed software implementation of the six stages over an eligible Foundation. Territory:
**Interlocked BW**. Explored: **Structural BW** (leading), **Negative-Space BW** (worth exploring),
Joined-Core Geometry (less successful: the joint read as broken or repaired). Requirements:
environment-neutral; no house; no CPU/chip; no generic hub; no Interlock block container; no single
Framework symbol; the same mark across editions; monochrome recognition first. It may share visual DNA
with the Interlock without looking like another Framework layer (**DL-153**: *not an Interlock stage
block*).

### 8.2 BehavesWell Voice Evidence

Independent, bounded voice-evidence comparison; it does not resolve Person identity (**DL-154**).
Earlier Voice Identity artwork (fingerprint-like voice geometry, central voice signature, waveform,
concentric comparison fields) is design evidence; the more abstract, less fingerprint-like concept was
preferred. Candidate directions: Voice + Comparison Field; Encoded Sample + Reference Field;
Matched-Pattern Field. Leading idea: a central voice/sample signature within restrained comparison
geometry. Avoid: house container, fingerprint as the whole mark, microphone-only, Person/profile, the
Identity symbol, cybersecurity imagery, AI clichés. #202's DL-154 constraints continue to apply in full.

### 8.3 BehavesWell Extended Intelligence

Independent, private, local-first intelligence reasoning across explicitly authorized sources.
*Extended* means broader authorized reasoning context, **never** broader operational authority.
Candidate directions: Governed Expansion; Bounded Knowledge Field; Authorized Extension. Leading idea:
a stable reasoning centre with controlled access to additional knowledge fields (nested or overlapping
fields, controlled openings, bounded or asymmetric extension, selected relationships). Avoid: the
Stewardship leaf, an Interlock block, the HTBW house, the Core BW mark, robot, brain, chatbot, AI
sparkle, unrestricted network or hub imagery. **Decided (D2, Owner direction 2026-12-08):** *"Include
Extended Intelligence in the nine-mark product exploration board. Its final product-specific acceptance
remains governed in its own repository."*

## 9. Existing brand assets

**Homes That Behave Well logo — Governed disposition (DL-153 §11).** A thin architectural house
outline, asymmetric roof, internal structural lines, cyan/blue line treatment, deep navy background,
restrained wordmark. Preserved as the residential ecosystem identity unless a later explicit rebranding
decision replaces it. Not used for BehavesWell Core, Voice Evidence, Extended Intelligence, or any
Framework responsibility. On 2026-12-08 the Owner supplied this mark as the official Homes That Behave
Well favicon. **Decided (D3, Owner direction 2026-12-08):** *"Preserve the existing Homes That Behave
Well house mark as the residential ecosystem identity. It may be registered in the root brand directory.
Do not replace the BehavesWell Core or integration icon."* It is registered as
`brand/homes-that-behave-well-house-mark-lockup-navy.jpg` (a raster lockup, added alongside the existing
files; nothing replaced). `custom_components/htbw/brand/` is unchanged.

**Repository brand assets.** `brand/` (root) holds public-identity convenience copies, including an
earlier heart-and-house HTBW graphic and banners. `custom_components/htbw/brand/` holds the
integration's distribution icons, which DL-153 §11 records as **legacy/transitional** until #202
delivers the Owner-accepted Core mark (*document-lifecycle.md*: distribution assets must conform to
the Visual Canon once it is established).

**Framework poster — design evidence.** A sophisticated residence, stacked architectural planes,
navy/gold treatment, six stages, Explainability and Governance as cross-cutting concerns. Keep the
stacked architectural teaching concept; modernize it with Layer 0 Foundation, six stages, correct stage
numbering, Interlock geometry, approved glyphs, and the current brand system. Explainability and
Governance never become stages.

## 10. Home Assistant UI boundary

#202 does not redesign the governed UI. The UX/IA navigation (Home, People, Places, Assets, Review &
Readiness, Settings, Help / About, return to Home Assistant) is implemented by **#226**. Within a
selected subject the workspace exposes applicable Framework perspectives only (for example `Assets >
A.B. Chase Piano`: Foundation, Truth, Stewardship). *The subject remains stable while the Framework
changes around it.* The stacked visualization is educational; the working UI may use tabs or another
native secondary-navigation pattern. #202 supplies the semantic icons, never the navigation
implementation. Until #202 delivers, #226 uses transitional branding (UX/IA §24).

## 11. Accessibility and production requirements

- Contexts: light, dark, monochrome, high contrast, documentation, websites, presentations, video,
  Home Assistant UI.
- **Test sizes:** 16, 20, 24, 32, 48, 64, 128 px, plus high-resolution presentation. Framework glyphs
  stay distinguishable at **20–24 px**.
- Labels accompany icons in normal initial use; icon-only use requires an accessible name; meaning
  never depends on colour or hover.
- **State is never encoded by altering a semantic glyph** (selected, disabled, unavailable, needs
  attention, warning, error, readiness, health). Use Home Assistant-native state conventions.
- **Canonical masters are SVG.** PNG exports are derived. Generated concept images are not masters.
- Variants per icon: light-theme, dark-theme, black-on-white, white-on-black, and a branded educational
  treatment where appropriate.
- No new external icon or runtime dependency unless formally justified (#202).

## 12. Status matrix

| Area | State |
|---|---|
| Six stages + Layer 0 Foundation | Governed (DL-153) |
| Core and edition model | Governed (DL-153) |
| Voice Evidence product name | Governed; implemented and accepted (DL-154, #216) |
| Extended Intelligence product name | Governed in home_steward (`0bec5b8`); that repository's documentation review is outside this repository |
| Four shape languages | Selected |
| People icon | Selected |
| Places icon | **Concept approved** (two partition stubs, D5); SVG prototype for Owner review |
| Assets icon | Concept approved; two SVG prototypes for Owner review; canonical SVG pending |
| Home Assistant subject colours | Verified at frontend commit `119e077` (§5) |
| Interlock structural concept | Selected |
| Exact male/female geometry | Prototyped; mating validated numerically (Stage 3); not accepted |
| Foundation distinguishing treatment | Decided (D1): identical geometry; glyph, Layer 0 labelling, placement |
| Foundation beams/piers metaphor | Selected |
| Six stage glyph directions | Selected |
| Core mark | Three concepts explored; none selected |
| Voice Evidence mark | Three territories defined; none selected |
| Extended Intelligence mark | Three territories defined; none selected; on #202's nine-mark board, accepted in its own repository (D2) |
| Light/dark construction | Prototyped in light, dark and monochrome; not accepted |
| Normative visual location | Decided (D4): `docs/visual-canon/`, accepted SVG masters only |
| Canonical SVG masters, design-system package | Not created |
| #202 Owner acceptance | Pending |

## 13. Owner decisions D1–D5 (decided 2026-12-08)

The Owner decided D1–D5 in direction given to Claude Code on 2026-12-08, recorded on #202 at the Owner's
request (quoted verbatim in the Stage 3 progress comment). These decisions set design direction; they
accept no visual asset.

- **D1 — Foundation:** identical Interlock mating geometry for Foundation and all six stages, with no
  special connector profile. Foundation is distinguished by its structural glyph, Layer 0 labelling in
  educational views, and architectural placement (§6.4).
- **D2 — Extended Intelligence:** included on the nine-mark product exploration board. Its final
  product-specific acceptance remains governed in its own repository (§8.3).
- **D3 — Homes That Behave Well house mark:** preserved as the residential ecosystem identity and
  registered in root `brand/`. The BehavesWell Core and integration icons are not replaced (§9). Using
  the house mark for Core or the #226 application would still require amending **DL-153** §11.
- **D4 — Visual canon location:** [`docs/visual-canon/`](../visual-canon/README.md) holds accepted SVG
  masters only. Experimental prototypes are kept separate and clearly identified, in
  [`design/prototypes/`](../../design/prototypes/issue-202/README.md).
- **D5 — Places:** the two-partition-stub image is the preferred concept, and the written specification
  is reconciled to it (§5.2). The generated image is not a canonical SVG.

## 14. Stage 3 plan (Visual Concept Development)

1. **Places SVG prototype:** door geometry, partition placement, proportions, `#E48629` fidelity,
   16–128 px readability, light and dark. Compared by the Owner against the approved concept image.
2. **Interlock geometry prototype:** a parametric construction in which the female profile *is* the
   male profile, validated as one block, two connected blocks, three nonconsecutive layers
   (for example Foundation, Identity, Concierge), and the full stack, in light, dark, and monochrome.
3. **Glyph refinement** within the validated container, checked at 20–24 px.
4. **Nine-mark product board** (three each for Core, Voice Evidence, Extended Intelligence; EI
   acceptance stays in its own repository, D2), compared in monochrome and at realistic App and integration sizes.
5. **Owner selection**, then canonical SVG production, PNG exports, variants, boards, Home Assistant UI
   mock-ups, asset inventory, promotion to `docs/visual-canon/` (D4), and the acceptance matrix.

**Stage 3 progress.** The first prototypes (Places, the Interlock and stacks, the Assets differentiation
check, and the Operational Trust differentiation check) are in
[`design/prototypes/issue-202/`](../../design/prototypes/issue-202/README.md) for Owner visual review.

Prototypes are working artifacts, not canonical assets, until the Owner selects them. No visual asset
is deployed or released, and no existing brand asset is replaced, without Owner direction.
