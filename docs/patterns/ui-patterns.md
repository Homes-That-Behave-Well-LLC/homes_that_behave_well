# UI Patterns

> **Document status: Active — subordinate to the HTBW canonical architecture.**
> Canonical authority: [../architecture/framework.md](../architecture/framework.md) and
> [../models/glossary.md](../models/glossary.md).
> Where this document conflicts with canonical authority, canonical authority prevails.
> **Known stale terminology, not yet fully reconciled (tracked, not silently fixed):** this document
> predates several since-accepted decisions. "Composite Room"/"composite tile" (§23) is superseded
> terminology — the accepted term is **Merged Room** (**DL-67**, **DL-68**); "Global Context" (§18) and
> "Alerts" predate the current Framework vocabulary (six stages over Layer 0 Foundation, **DL-153**) and should be read against
> [../architecture/htbw-framework-aligned-ux-and-information-architecture.md](../architecture/htbw-framework-aligned-ux-and-information-architecture.md)'s
> Subject/Perspective/Scope/Filter/Surface vocabulary (§9 there) rather than taken as a competing model.
> A full terminology pass is follow-on work (see that document's final report, item H), not performed
> in this edit.

## Purpose

UI Patterns define how the system presents information and interacts with the user.

They ensure all interfaces are:

- consistent
- predictable
- explainable
- aligned with Home Assistant standards
- derived from system configuration and runtime models

---

## Core Principle

The user interface must feel native to Home Assistant while delivering a more disciplined and predictable experience.

## Home Assistant Design System authority (DL-172)

> *Added 2026-12-09 (Owner direction, Issue #226; DL-172 §1 – §2). Permanent; applies to every
> BehavesWell Core change.*

**Standard A: Home Assistant's official Design System is the primary visual and interaction
authority.** **Standard B: Gold is the minimum release gate; Platinum is the engineering north star**
([../governance/home-assistant-distribution-and-quality-standard.md](../governance/home-assistant-distribution-and-quality-standard.md)
§6 – §6.1). Every UI change considers both. For each control changed:

1. Find the corresponding component at `contributors.home-assistant.io/design/components/` and read its
   intended use, specifications, interaction, and accessibility notes.
2. Prefer a supported native mechanism: Home Assistant's own pages and dialogs, reached by its
   frontend navigation, rather than a BehavesWell copy of native fields.
3. Home Assistant states that `ha-*` elements are not a supported public API for custom UI
   (`contributors.home-assistant.io/frontend/custom-ui/`). Where reuse is unsupported, stop: a
   BehavesWell equivalent is a material deviation needing the Owner's explicit approval for that use case
   (Native-First Deviation Approval Gate, DL-175,
   [../governance/home-assistant-distribution-and-quality-standard.md](../governance/home-assistant-distribution-and-quality-standard.md)
   §6.2). An approved equivalent follows the documented specification, with Home Assistant theme
   variables and semantic tokens (fallbacks to the long-standing variables), so light, dark, and custom
   themes apply.
4. Introduce no frontend framework, npm toolchain, or undocumented dependency without Owner approval.
5. Record each approved deviation, with its approval and scope, in this document.

**Conventions in use (Places, #226):**

| Need | Home Assistant reference | BehavesWell Core |
|---|---|---|
| Primary action | Button, `accent` appearance (pill, loud fill) | `.button.accent`: Save; *Add Place* with a white plus |
| Secondary action | Button, `outlined` appearance | `.button.outlined`: *Unmerge Place*, *Merge Places* (same geometry as *Add Place*, DL-174) |
| Form actions | Dialog footer pair: `accent` confirm, `plain` dismiss | Merge and Unmerge forms: *Create Merged Place* / *Unmerge* `.button.accent`, *Cancel* `.button.plain`, in every state (review Part XXI; Owner runtime PASS, §154) |
| Remaining actions | Same variants by role | *Save selections* `.button.accent`; *Rename* `.button.outlined` when clean and `.button.accent` while the name is unsaved (DL-223 clause 7); *Try again* in the "could not be refreshed" alert `.button.plain`; *Try again* on the Places and application error views `.button.accent`. The legacy rectangular `.action`/`.secondary`/`.retry` rule is removed (review §162) |
| Soft add action | Button, `filled` appearance | `.button.filled.pill-add`: *Add vocabulary* with a blue plus |
| Destructive action | Button, `danger` variant, never brand color | `.button.plain.danger`: red *Delete* |
| Card footer | `ha-dialog-footer`: secondary then primary | Delete then Save, bottom right |
| Disabled | Disabled colors; skipped by Tab | Native disabled `<button>`, disabled tokens, gray |
| Icon action | 40px icon button with an accessible name | `.icon-button`: pencil, clear (X), drop-down |
| Resource picker | Entity picker | Icon, name, Device · Area, gray X, drop-down arrow; WAI-ARIA combobox. In Devices & Capabilities the icon is the entity's own Home Assistant icon through `ha-state-icon` (DL-177), with the bundled domain icon as fallback; other selectors keep bundled icons |
| Area create/edit | *Create area* / *Update area* dialogs | BehavesWell's Create/Update Area modal (DL-173), writing Home Assistant's Area registry |
| Label selection | Labels picker with *Add new label…* | Searchable chips with icons and colors; *Add new label…* creates a native Label in the modal |
| Icon selection | Icon picker | Searchable picker over a bounded icon catalog; saves `mdi:` identifiers |
| Place image | Area card: picture, else Area icon | Native picture, else native Area icon, else the generic Places icon; header shows the native icon (DL-174) |

**Documented deviations.** Plain buttons styled to the Button specification, not `ha-button`
(unsupported for custom UI). A destructive *Delete* on a vocabulary card persists at once without a
confirmation dialog, preserving the Owner-validated DL-171 behaviour. The Create/Update Area modal's
deviations are listed in its own section below.

### Create/Update Area modal (DL-173)

> *Added 2026-12-10 (Owner approval of Option B, Issue #226; DL-173). Supersedes the DL-172 navigation to
> Home Assistant's Area pages.*

Home Assistant's own Area dialogs cannot be opened reliably from a custom panel through supported APIs
(review Part IX, §85), so *Add Place* and the pencil beside a selected Place's name open one BehavesWell
modal (`frontend/area-dialog.js`, logic in `area-form.js`, markup in `area-dialog-view.js`).

- **Authority.** Reads `config/area_registry/list`, `config/floor_registry/list` and
  `config/label_registry/list`; writes only `config/area_registry/create` and `/update`,
  `config/label_registry/create`, and `POST /api/image/upload`, all with the household's own session.
  Home Assistant enforces the administrator requirement. Nothing is stored by BehavesWell.
- **Update sends only changed fields.** Omitted fields, including the Temperature and Humidity sources
  (DL-157), are never sent and so never change.
- **Layout.** Title and close button; picture; Name, Icon, Floor, Labels; Aliases; footer *Cancel*
  then *Create* or *Save*. *Update area* shows the read-only Area ID. Full screen below 450 px.
- **Behaviour.** A native `<dialog>` shown modally: the page behind is inert, focus starts on Name and
  stays inside, Escape closes an open list first, and closing with unsaved input asks first. Create
  needs a valid name (not empty, not another Area's); Save needs a valid change. A refusal keeps the
  modal open with every value and Home Assistant's reason. Closing returns focus to the control that
  opened it.
- **Labels.** Search, multiple selection, icon and color chips with remove buttons, and *Add new label…*
  at the bottom, which opens the Label fields (name, icon, color, description) inside the modal,
  creates the Label in Home Assistant, selects it, and returns to the same Area edits.
- **Picture.** Upload (PNG, JPEG, GIF, up to 10 MB), preview, replace and clear; stored as Home
  Assistant's own `/api/image/serve/<id>/512x512` reference.

**Native Place representation (DL-174, 2026-12-10).** A Place card shows the Area's native picture,
else its native icon, else the generic Places icon; the selected Place header shows the native icon,
else the generic icon (`placeMedia`, `placeHeaderIcon` in `places.js`; `frontend/area-icon.js`). The
icon is decorative beside the visible name. Merged Places keep the generic icon and never borrow a
member's picture or icon. Native icons are drawn by Home Assistant's own renderer under the approved
exception below, so every native identifier displays; the curated catalog only suggests icons. The
Places toolbar buttons share `.button` geometry: *Unmerge Place* and *Merge Places* outlined, *Add
Place* accent.

#### Approved deviation: native icon display through `ha-icon` (DL-176)

> *Owner approval 2026-12-10 of review Part XII §97 – §99, Option D + Option B1, under the Native-First
> Deviation Approval Gate (DL-175). This record is the deviation's scope; nothing beyond it is
> approved.*

- **Surfaces (only these):** native Area icons on Place cards and in the selected Place header; in the
  Create/Update Area modal, the Area's icon field, existing native Label icons (options and chips) and
  existing native Floor icons (field and options). A new Label's icon field and the icon suggestions are
  selection, drawn from the curated catalog.
- **One adapter:** `nativeIcon()` in `frontend/area-icon.js` is the only code that writes `ha-icon`.
  It validates the identifier (`prefix:name`), writes `<ha-icon icon="…">` beside an interim icon
  (bundled where the panel ships it, else the caller's fallback), and `NATIVE_ICON_STYLE` shows the
  interim only while `ha-icon` is not `:defined`. The browser upgrades `ha-icon` when Home Assistant
  registers it, so fresh loads recover with no polling, retry, listener or reload.
  `watchNativeRenderer()` waits once (`customElements.whenDefined`, one cleared timer) and reports a
  renderer that never arrives in the browser console, once.
- **Fallback:** picture; native icon; interim bundled icon while unregistered; the generic Places icon
  when no icon is configured, the identifier is invalid (reported once), or the renderer never
  registers. A well-formed identifier Home Assistant itself cannot draw is left blank by `ha-icon`, as on
  Home Assistant's own pages.
- **Per-release obligation:** for every supported Home Assistant frontend release, verify `ha-icon`
  registration, native `mdi:` rendering, fresh-load behaviour, the adapter, the fallback, and no new
  frontend errors; record it with the boundary re-verification.
- **Renewed approval** for any other surface or consumer (resource pickers included), any other `ha-*`
  element, private loaders, caches or icon files, a general compatibility framework, a change to the
  catalog's role, or a material change to `ha-icon` or the adapter.
- **Owner runtime acceptance:** PASS on HA-DEV for commit `69124d7` (2026-12-10; ledger note after the
  DL-175 annotation, review §105). The scope above is unchanged; resource-picker icons remain outside it
  (they are DL-177, below).

#### Approved deviation: native entity icons through `ha-state-icon` (DL-177)

> *Owner approval 2026-12-10 of review §109, Option E(1), under the Native-First Deviation Approval Gate
> (DL-175). A separate approval from DL-176. This record is the deviation's scope; nothing beyond it is
> approved.*

- **Surfaces (only these):** in Devices & Capabilities, the searchable device/entity candidate dropdowns
  and the assigned-resource rows of each vocabulary card; and, by the separate extension **DL-178**, the
  row icon of each Room Environment category, which is the icon of its selected commissioned source
  (none, or several with none chosen: the category's bundled icon). Room Interaction, the Room
  Environment source selector's options, and Label selectors keep bundled icons.
- **One adapter:** `frontend/entity-icon.js` is the only code that writes `ha-state-icon`. It writes the
  element with the entity ID beside the selector's existing bundled icon; the panel hands it the
  entity's own state object from `hass.states` after each redraw and `hass` update. Home Assistant
  resolves the icon (explicit, integration, translation-key, device-class, then domain icon); BehavesWell
  sets no icon and infers nothing from names or capabilities.
- **Fallback:** the bundled icon while `ha-state-icon` is not registered, and whenever Home Assistant has
  no state object (removed, disabled or not yet loaded entities); devices keep the generic device icon.
  Selection is never blocked or changed.
- **Fresh load:** the browser upgrades the element when Home Assistant registers it. Home Assistant loads
  it with some of its own pages only, so a load straight into BehavesWell keeps the bundled icons until
  such a page has been opened; one information message is logged.
- **Per-release obligation:** registration, required properties, precedence, state-object handling,
  fresh load, fallback, no frontend errors, no commissioning regression; recorded with the boundary
  re-verification.
- **Renewed approval** for any other surface or consumer, any other `ha-*` element, private
  icon-translation APIs, icon bundles or loaders, a new icon catalog, a general compatibility
  framework, any change to resource classification, selection or persistence, or a material change to
  `ha-state-icon` or the adapter.
- **Owner runtime result:** PASS FOR TESTED FUNCTIONALITY on HA-DEV for commit `f791959` (2026-12-10;
  ledger note after the DL-176 acceptance note). Not acceptance of untested functionality or of Slice 2.
- **Icon authority (DL-178 §7):** a resource's icon is owned by its authoritative source: Home
  Assistant's resolved entity icon, the native Area icon, or an owning integration's explicit Asset icon
  exposed through a governed supported interface; otherwise a governed fallback. BehavesWell icons are
  additive and never compete. Asset Intelligence Asset icons are not yet exposed that way (review §117 –
  §118), so Assets show the icon Home Assistant resolves for the Asset entity. The Owner deferred Asset
  icon fidelity to the governed Asset absorption work (2026-12-10; review §123): BehavesWell Assets must
  then carry an explicit, native-compatible icon identifier; no interim Asset Type icon mapping.
- **Room Environment Owner runtime acceptance (DL-178):** PASS on HA-DEV for commit `f730c1f`
  (2026-12-10; ledger note after the DL-178 annotation).

**Deviations from Home Assistant's dialog.**

| Home Assistant dialog | Modal | Reason |
|---|---|---|
| Icon picker over every Material Design icon | A searchable, bounded catalog of 154 suggested icons (Home Assistant's Area icon suggestions plus common icons); an existing icon outside it is kept and drawn by Home Assistant's renderer (DL-176) | The full picker is internal frontend code; an unbounded copy is excluded. Maintained by `scripts/mdi_icons/build_area_icons.py` from a pinned Material Design Icons release, guarded by `tests/test_area_icons.py` |
| Picture cropping; choosing an existing image | Upload without cropping; no media-library selection | DL-173 §7 |
| Related sensors; Delete; inline Floor creation; AI suggestions | Not shown | DL-173 §8; the native page still offers them |
| Label color picker with swatches | A list of Home Assistant's named colors with a swatch | Smallest equivalent; custom hex colors already on a Label are kept and shown |

## Places, People and Assets object experience (DL-214)

> *Added 2026-12-22 (Owner UI design direction, DL-214). Standard only; nothing is implemented.*

The Owner-approved direction for Places, People and Assets is recorded in
[core-object-experience-standard.md](core-object-experience-standard.md):

- Overview and Setup tabs for Places and People, with Overview as the default.
- A two-column Overview: operational content on the left (about two-thirds) and Activity & Evidence
  on the right (about one-third), stacking on narrow screens.
- The Activity & Evidence pattern, with a detail dialog.
- Object-scoped setting ownership.
- The Asset Intelligence preservation rule.
- The Concierge helper inventory method.

Every control it describes still follows the Design System authority above, and each deviation
needs its own approval (DL-175).

### Place Overview and Setup, Phase 1 (WP-19, DL-215)

> *Added 2026-12-22 (Core 0.5.0, Issue #265). Implemented; Owner runtime acceptance PASS on Core 0.6.0 at `f5d5d6d` (DL-220); WP-19 COMPLETED.*

- **Tabs.** A selected Place or Merged Place has *Overview* (default) and *Setup* tabs. They are the
  existing perspective links (`nav.perspectives`, `aria-current`) with text labels only; no new
  control. `/places/<id>/foundation` opens Setup.
- **Setup** is Room Setup unchanged, under one *Foundation · Layer 0* tag (standard L-1).
- **Overview** is read-only:
  - Room Status;
  - Room Interaction, Room Environment and Vocabulary summaries, each with a *Change in Setup* link
    for an administrator who can change it;
  - Activity & Evidence as an empty state.
- **Layout.** CSS grid with a container query on the Overview's own width: one column below 880 px;
  `minmax(0, 2fr) minmax(280px, 1fr)` above it.
- **Deviations: none new.**
  - The Overview uses bundled icons only. Native entity icons (`ha-state-icon`, DL-177 and DL-178)
    stay on their approved Room Setup surfaces. The bundled icon of a reading is the one Home Assistant
    gives that kind of sensor (DL-277), from the one table in `combobox.js`.
  - No dialog is built. The event detail dialog needs its own DL-175 approval (standard L-3).

### Narrow-screen navigation (WP-11, DEC-15, DL-218)

> *Added 2026-12-22 (Core 0.6.0, Issue #226). Implemented; Owner runtime acceptance PASS on Core 0.6.0 at `f5d5d6d` (DL-219); WP-11 and WP-12 COMPLETED.*

- **Obligation (DL-218).** The primary navigation causes no horizontal page scrolling and clips no
  destination at any width down to 320 px, in light and dark themes. Every destination is reachable
  by pointer and keyboard, and the current one is indicated (`aria-current`).
- **Cause, verified by rendering.** In the wide header (Home Assistant `narrow` false), `nav.primary`
  kept its flex default `min-width: auto`, so it could not shrink below its tab row. Its own tab
  scroller therefore never scrolled, and the whole panel scrolled horizontally at every panel width
  below the tab row, for example a tablet window with the sidebar expanded. The compact header (phone
  widths) never overflowed.
- **Correction.**
  - `.app-header:not(.narrow) nav.primary { flex: 1 1 auto; min-width: 0; }`: the navigation shrinks,
    wraps to its own full-width line when it does not fit beside the wordmark, and its existing tab
    scroller scrolls inside the header.
  - A focused tab is brought fully into view inside that scroller (`scrollIntoView`, nearest). The
    browser alone left a partly visible tab partly clipped.
  - Unchanged: tab order, labels, 48 px targets, focus outlines, the current-tab mark, the compact
    menu, and the layout wherever the tabs fit.
- **Deviations: none.** No new control, element or dependency.

### Room Environment Primary Authority (WP-12, DEC-13, DL-217)

> *Added 2026-12-22 (Core 0.6.0, Issue #226). Implemented; Owner runtime acceptance PASS on Core 0.6.0 at `f5d5d6d` (DL-219); WP-11 and WP-12 COMPLETED.*

- **Setup** chooses. Each purpose recorded as the Place's Primary Authority (every purpose but a
  Physical Place's Temperature and Humidity; every purpose of a Merged Place) uses the existing Room
  Environment source selector (`combobox`, `env:<purpose>`) when it has several sources, and the
  card's existing *Save selections*. Temperature and Humidity of a Physical Place keep the native Area
  setting path (DL-157).
- A recorded source that is unavailable keeps its row and shows *Unavailable*. One that is no longer
  commissioned shows *No longer in Devices & Capabilities* and keeps its selector for a replacement.
  Nothing is substituted.
- The air-Q Mold-Free Index row says *higher is better* and shows the value as reported. The *awaiting
  a decision* list is replaced by a statement of what is not recorded yet (Secondary/Corroborating and
  Explicit Exclusion).
- **Overview** presents each source, its reading and its availability, read-only, with no selector
  (WP-19 rule).
- **Deviations: none new.** The DL-177/DL-178 native icon stays on Room Setup's Room Environment rows
  only.

### Voice recognition (DL-293)

- **Entire Home > Setup > Voice recognition** has one list, *Speech-to-text service*, and one Save. It starts at *Not
  chosen*, marks what the home's assistants use today *(suggested)*, and appears only with the Voice Evidence App.
- **Entire Home > Overview > Assist** says in words whether voice recognition is *Off*, *Not connected yet* or *On*. Only
  an administrator sees what is left to do.
- **Deviations: none** (DL-294).

### Learn from everyday requests (DL-297)

- **People > Setup > Identity > Voice Identity** has one checkbox below its buttons, with its own Save and Cancel, and the
  same warning before leaving as every card. It appears only for somebody enrolled, with an App that can do it.
- When a caretaker decides and the reader can't change it, the checkbox is disabled and says so. **Deviations: none.**

### What each level takes (DL-295)

- **People > Setup > Operational Trust > Confirm who is asking** first lists where a person can ask: signed in (*Every
  level*), with a PIN on a shared tablet or kiosk (*Every level*), and on a voice assistant (*Up to* the most that is
  possible with what is set up now, and why).
- Below it, *On a voice assistant: what each level takes* lists, for each level, the least that is enough, in the person's
  own device names. Any one bullet is enough.
- A level no allowed device is rated high enough for says which rating it needs. A missing voiceprint and voice recognition
  that is off are said apart (DL-296).
- A level above what voice can reach says so beside its list, tied to it with `aria-describedby`. It never changes or
  blocks the choice.
- Shown only to that person and their caretaker. **Deviations: none**; plain tables and theme colors.

### Capability list, permissions and Room Posture (DL-276)

> *Added 2026-12-30 (Core 0.24.0). Not Owner accepted.*

- The capability list folds to one line, a native button with `aria-expanded` beside its counts. It opens by itself
  when something is new. Save, Cancel and any message stay in view while something is unsaved.
- Ticking Can control also ticks Can view; unticking Can view also unticks Can control.
- In the vocabulary's Capability list, a name used more than once is followed by its integration in parentheses.
- Room Posture is one row: its name, the list, then its label *Change Room Posture*, which wraps when narrow.

### Words for the home and the household (DL-273)

| Word | Means |
|---|---|
| **household / Household** | The people who live in the home, and the role they start with |
| **the home** | The place, its settings, devices and data |
| **Entire Home** | The page, and the "Belongs to" choice |
| **Home / Away** | Presence only, in Home Assistant's own words |
| **Settings** | Home Assistant's own Settings only |

A page is named with its tab: *Entire Home > Setup*, *Entire Home > Overview*. A message that means a role uses the
name the home gave it and never assumes *Household*. The product is *BehavesWell Core* in anything people read, not
HTBW. File and code names keep the earlier words. `tests/frontend/entire-home.test.mjs` fails when text people read
uses a former name.

### A list with filters and sorting (DL-328)

> *Added 2027-01-01 (Issue #222). Used by the Assets page.*

- A native table: each item is a row, its name is the row's heading and the link to open it.
- Filters stand above it, each with a visible label. Only values that occur in the list are offered.
- A column's heading is a button; the sorted one has `aria-sort` and a mark. Empty values come last in both orders.
- How many are shown, of how many, is a status message. *Clear filters* appears while something narrows the list.
- Typing changes only the results. What was chosen stays until the page is loaded again.
- On a narrow page the rows stack with each value named, and *Sort by* replaces the headings.
- **Deviations: none.**

### Unsaved Changes Protection (CAP-115, DL-223, DL-224)

> *Added 2026-12-22 (Issue #226); revised 2026-12-23 (WP-19A, Issue #266). Owner-approved standard
> (DL-223), made permanent and integration-wide with a completion gate for configuration work (DL-224).
> **Implemented and Owner accepted on HA-DEV (WP-19A, Core 0.6.1, DL-225), with the sidebar exception
> below.** Requirements BW-REQ-2274 to BW-REQ-2281 (BW-REQ-2281 is the standing completion gate for
> every later configuration package). MA-1 found the need (DL-222, Test 6).*

**Scope (DL-224).** A mandatory interaction standard for the whole BehavesWell Core integration, not a
Places feature: Foundation configuration, Places, People, Assets, Identity, Operational Trust,
Stewardship, Continuity, Concierge, Explainability, Integration Settings, Household Settings and every
future capability configuration screen that needs an explicit save. No BehavesWell-owned explicit-save
surface is exempt because it is hosted inside Home Assistant. Configuration presented through a native
Home Assistant flow keeps Home Assistant's own mechanisms.

- **Principle (BW-REQ-2274).** "BehavesWell Core must not silently discard unsaved household
  configuration changes." Never applied to a control whose change is already committed: an immediate
  commit raises no warning once persisted.
- **States (BW-REQ-2275).** CLEAN, DIRTY, SAVING, SAVE FAILED, SAVED, against the last successfully
  persisted values (`saveState()`).
- **Save action (BW-REQ-2276).** While input is unsaved (DIRTY, SAVING, SAVE FAILED) the Save or
  equivalent action is `.button.accent`; otherwise the surface's own clean appearance
  (`saveActionClass()`). Reverting returns to CLEAN. *Saving…* holds a second submission. A failure
  keeps the values, shows the reason and is never shown as Saved. No new button style.
- **Leaving (BW-REQ-2277, BW-REQ-2278).** *Unsaved changes*: "You have changes that haven't been saved.
  Would you like to save them before leaving?" with *Keep editing*, *Discard changes* and *Save and
  leave* (Home Assistant's sentence case and order, primary action last). Save and leave runs each
  unsaved surface's own save in turn and moves only after all succeed; a failure or an invalid value
  stays, keeps the input and brings the surface's own error into focus. Discard changes drops only
  uncommitted input. Keep editing cancels the move and returns focus. The dialog is a native `<dialog>`
  shown with `showModal()` (page inert, focus kept inside), `role="alertdialog"`, labelled by its
  title and described by its message; *Keep editing* has focus first, so Enter never discards; Escape
  keeps editing; the backdrop does not dismiss it; while saving, every action is held and a status line
  says *Saving…*.
- **One shared mechanism (BW-REQ-2279, BW-REQ-2281).** `custom_components/htbw/frontend/unsaved-changes.js`.
  A surface registers a source with the guard: `isDirty()`, its own governed `save()` (true only after
  verified success, validation included), `discard()` and optionally `afterFailure()`. A departure calls
  `guard.leave(proceed, { sources })` with the surfaces it would leave. Future screens use it; they never
  implement their own dirty-state or navigation-guard logic, and automated UI tests verify each surface
  before its package is complete (DL-224 clause 1; release gate G-L).
- **Merged Place Rename (BW-REQ-2280).** Outlined when the name matches the saved name; blue while it
  differs, while saving and after a failed save (the entered name is kept). The label stays *Rename*
  and the rename operation is unchanged. This amends the Rename entry of the conventions table above for
  the unsaved states only.

**Navigation routes.**

| Route | Protection |
|---|---|
| Panel links: Core section tabs, a Place's Overview and Setup tabs, breadcrumbs, Place cards, links to Home Assistant pages | Three-action dialog |
| Switching Places | Three-action dialog |
| Closing an editing dialog (Create/Update Area: Cancel, close button, Escape) | Three-action dialog |
| Browser Back and Forward within the panel | The move is held, the previous address restored, then the three-action dialog; the move is made after Save and leave or Discard changes |
| Refresh, closing the tab, leaving the site | The browser's own `beforeunload` warning, present only while something is unsaved |
| Home Assistant's sidebar to another Home Assistant page | **Platform limitation**: not held (see Native-First) |

Moving to the same Place's Setup tab (including its old `foundation` address) is no departure.
Leaving Setup for the Overview tab asks (DL-223 clause 5); the Overview's "Setup has changes that are
not saved yet" notice remains only as a fallback.

**Several surfaces on one page (DL-236).** Each independently editable card has its own Save, unsaved
state, error and discard, and registers its own source with the guard; saving one card never commits
or discards another. Entire Home > Setup's Roles, Capability settings and permissions (Function permissions before DL-242, Capability permissions before DL-250) and Room Postures cards follow this.
*Save and leave* runs each unsaved card's own save, with that card's own confirmation (for example a
role, Posture or caretaker removal), and moves only after all succeed.

**One card for each capability (DL-249).** Entire Home > Setup's Capability settings and permissions card holds one card for each
capability, in one alphabetical list by name with no category groups (DL-242), as many across as fit. Each
card gives, from the top (DL-272), the capability's bannered name with its information, the integration that
provides it, and where it belongs (DL-247); then, where it has a level to learn, the learned behavior checkbox and learning
time (DL-248, DL-300); then *Confirm who is asking*, to view and to control, apart from the roles; and always last the
permissions, **Can view** beside **Can control**, each bannered, with the roles for each. The information
follows the same order. Where an
operation does not apply the card says *Not applicable* instead of a checkbox. Every checkbox's accessible
name gives the capability, the role and the operation. The outer card owns the one Save and Cancel; the
capability cards have none.
*Refresh Capabilities*, for administrators only, sits on the same card and reports what it found; it never
changes a saved choice. New capabilities are counted at the top with *Accept all suggestions* and *Review first*,
and on the main page for administrators. Filters show all, new, in use or ignored (DL-272).

**Banners (DL-272).** A card's title has a tinted band (`.card-head`, `.banner`); a heading inside a card has a
lighter one (`.banner.light`). The tint is the theme's own primary colour, so text keeps the theme's text
colour. A capability's band is green when new and grey when ignored; *Belongs to* says the same in words, so
colour is never the only signal. Framework section headings have none. Rooms, the Home, People and Guest use the
same bands.

**Only what is available (DL-272).** Places and People show only what Entire Home > Setup makes available there. What
isn't available is neither shown nor explained; a device that is only offline is still shown, as unavailable. An
inactive button keeps readable text.

**One vocabulary editor (DL-247).** What belongs to a Room, to the Home and to a Person are set up with the
same editor (`vocabulary.js`): one card for each entry with its capability, *What do you call this?*, the
optional Label filter and the devices or services, each entry with its own Save and Delete. The Home's is
under Foundation in Entire Home > Setup, whose cards follow the Framework (DL-272). It has no *Show all*, because everything it offers belongs to the Home. The
Home's AI source is a separate card with one choice. A Person's is under Foundation in Person Setup, for that
Person, their caretakers and administrators only (DL-262); it has no *Show all* either. Somebody with a caretaker sees
their own as a plain list, with nothing to change (DL-264).

**Voice Enrollment (DL-263).** The Voice Identity card has one action for each state: *Voice Enrollment*, or
*Delete* once enrolled. Someone who may not enroll this Person sees the button disabled with the reason.
*Voice Enrollment* opens a dialog (`voice-enrollment-dialog.js`): the consent screen with *Continue*, one card
for each phrase with *Record phrase* and *Next*, then the result. *Next* waits for a recording. *Cancel* after a
phrase is recorded asks first, then deletes the recordings and revokes the consent. The microphone is on only
while a phrase is recorded. Where the household keeps recordings (DL-264), *Next* saves the phrase and
*Finish later* closes the dialog; the card then says how many are recorded and when they are deleted, and its
button is *Continue Voice Enrollment*. Escape does the same as *Finish later* once a phrase is saved.
*Record with* appears where the household has a voice assistant that can record (DL-267): *This device*, or one of
them by name and Room, with what that means for the recording under it. Where the browser's microphone can't be
used, nothing is chosen until the person chooses. An assistant prompts and stops by itself, so there is no
*Stop recording*.
*Recorded with* names the microphone or voice assistant, and the caretaker if one did it, for a voice profile or an unfinished
enrollment (DL-266). Once nothing is left of an enrollment, the consent row says it ended and why, and the button is *Voice
Enrollment* again (DL-265).

**Train your voiceprint (DL-270, DL-292).** Once someone is enrolled, the Voice Identity card also has *Train your
voiceprint*, for the Person or the caretaker who may enroll them, disabled with the reason when it can't be
used. It opens a dialog (`voice-accuracy-dialog.js`): what training involves with *Agree and start*, one card for
each command, first close to a voice assistant and then from across the Room, then the results. The next command
follows by itself until *Pause*, and it waits before the move across the Room. After each command, two Match Levels
show how it matched the original voiceprint and the one with the phrases added so far. The results count the commands
at each level, both ways, and never show a score; the *told apart* counts appear only when someone else is enrolled.
*Keep these phrases* is the only thing that changes the voiceprint, and *Take out added phrases* undoes it. Closing
keeps what was read; *Delete results* asks first.

**Shown, not set here (DL-252).** What the household chose in Home Assistant and BehavesWell only reads, such
as the Energy dashboard's meters in Entire Home > Setup, is a plain list with a link to where Home Assistant sets
it. It has no control and no Save, and it says when nothing is set up or it can't be read.

**Operational state is not configuration (DL-236).** A control that changes current operational
state, such as a Place's current Room Posture in its Overview, applies the change at once, like a Home
Assistant select entity, with status and refusal shown beside it; it has no Save and raises no
unsaved-changes warning (BW-REQ-2274).

**Collapsible Framework sections (DL-239).** Inside a Place's or Person's Overview and Setup, content is
grouped into Framework sections, Concierge (Stage 6) at the top down to Foundation (Layer 0) at the
bottom, each headed by its visual-canon icon, stage name and number with a +/- control beside the heading
(a button with an accessible name and `aria-expanded`). Expanding or collapsing changes neither
configuration nor unsaved state, so it never raises the unsaved-changes dialog and never discards an edit.
A section with nothing built is absent. The placement of each section's content is set by
[core-object-experience-standard.md](core-object-experience-standard.md) section 14. Implemented for
Places and People Overview and Setup in Core 0.18.0 (section 14.9 there); not Owner accepted.

**Native-First (DL-175), WP-19A assessment.** Home Assistant's editors use `PreventUnsavedMixin`
(`src/mixins/prevent-unsaved-mixin.ts`: a `beforeunload` listener calling `preventDefault()`, added
only while dirty and connected) and an unsaved-changes guard consulted by `navigate()` and
`handleHistoryPop()` (`src/common/navigate.ts`: `registerUnsavedChangesGuard` adds to a module-level
set). The documented custom panel interface gives a panel only `hass`, `narrow`, `route` and `panel`
(developer documentation, *Custom panels*) and documents no navigation guard; the guard registry lives in
Home Assistant's frontend bundle and is not exposed to a separately loaded panel, so it is not used and
no undocumented internal is hooked. Used instead: the same `beforeunload` warning; for in-panel moves
the panel's own `route` property, the History API and `location-changed` (Home Assistant's navigation
convention, already used by the panel); a native `<dialog>` as in the DL-173 Area modal. Home
Assistant removes the panel on sidebar navigation without consulting it, so that one route cannot be
held through a supported interface. The Owner recorded it as a documented platform limitation and an
explicit exception to the integration-wide standard (DL-225): sidebar navigation is not protected, and
no unsupported frontend hook may be added to protect it. Every other route above stays mandatory.

**Surface inventory (WP-19A).**

| Surface | Commit | Protection |
|---|---|---|
| Room Interaction, Room Environment cards | Explicit *Save selections* (shown, blue, only for a change) | Room Setup source |
| Vocabulary cards | Explicit *Save* (gray until a valid change, then blue; BW-REQ-1898) | Room Setup source; a typed name counts at once |
| Vocabulary *Delete* | Immediate (DL-171) | None needed: no false warning |
| Merged Place name | Explicit *Rename* | Room Setup source; blue while changed |
| Device Trackers card (WP-21, DL-271, DL-287) | Explicit *Save Device Trackers* (gray until a change, then blue) | Device Trackers source |
| Merge and Unmerge forms | Explicit *Create Merged Place* / *Unmerge* | Merge source |
| Create/Update Area dialog | Explicit *Create* / *Save* | Area dialog source; replaces the browser `confirm` |
| Integration and Household Settings | Home Assistant options flow | Home Assistant's own; preserved |
| Add Person and Edit Person dialog (WP-20, DL-227, DL-228, Issue #267) | Explicit *Create* / *Save*; Home Assistant's own `person/create`, `person/update`, `person/update_own_profile` (never `person/delete`, DL-228), `config/auth/create` and `config/auth_provider/homeassistant/create` | Person dialog source, as the Area dialog; replaces the inline Add Person form |
| Later People, Assets and configuration screens | Not built | Adopt the shared mechanism when built (WP-21, WP-24, WP-25, WP-26, WP-50, WP-52, WP-62; gate G-L) |

---

## Foundational Rule

The UI is a projection of configuration and runtime state.

The UI must not:

- execute system logic directly
- act as a source of truth
- store independent state

---

## System Boundary (Critical)

The system is divided into:

### Global Configuration

- AI providers
- external integrations (M365, etc.)
- authentication and system settings
- archive storage destination wiring (for example NAS URI)

Not exposed in main UI.

Operational exception for archive visibility:

- Concierge main UI may show archive health/status and offer export actions
- Concierge main UI must not edit archive destination connection settings
- archive destination edits must remain in integration options (gear/cog)
- archive policy toggles and export controls in main UI must be disabled or hidden until a valid archive destination is configured

---

### Operational UI

- rooms
- interactions
- signals
- global context usage
- scene exposure and configuration

These are Home Assistant-native sections and flows, not a separate UI shell.
They should be implemented with native panels, cards, dialogs, and selectors so the experience remains indistinguishable from Home Assistant.

---

## Foundations

The UI must always:

- reflect system state clearly
- preserve user context
- avoid unnecessary complexity
- prioritize understanding over control

---

# 1. Navigation Patterns

## Breadcrumb Navigation

Breadcrumbs must:

- always be visible
- reflect the user's entry path
- be fully clickable
- not force hierarchy

Example:

Home > Living Room > Painting  
Alerts > Painting  
Documents > Appraisal  

---

## Back Navigation

Back navigation must restore:

- selected tab
- filters
- scroll position (best effort)

---

## Cross-Domain Navigation

Cross-cutting views must remain independent.

Examples:

- Alerts
- Documents
- History
- Interactions

Rules:

- do not force hierarchy
- preserve original context

---

# 2. Information Hierarchy

Every screen must follow:

1. Status
2. Context
3. Explanation
4. Actions
5. History

---

## Example: Room Dashboard

Status:
- room state
- confidence

Context:
- environment summary
- global context availability

Explanation:
- primary issue or insight

Actions:
- available interactions

History:
- optional drill-down

---

# 3. Progressive Disclosure

The UI must reveal information progressively.

Rules:

- show high-level state first
- allow drill-down for detail
- never overwhelm the user

---

# 4. State Visibility and Explainability

The UI must always show:

- what is happening
- why it is happening
- confidence in the result

---

# 5. Empty State Handling

The UI must never show unexplained gaps.

When data is missing:

- explain why
- guide resolution

---

# 6. Action Patterns

## Core Rule

UI actions do NOT execute system behavior directly.

UI must:

- call services
- reflect results

---

## Buttons

Buttons must:

- follow HA standards
- provide immediate feedback
- reflect loading/disabled state

---

## Confirmation

Required for:

- destructive actions
- major configuration changes

---

# 7. Dialog (Popup) Patterns

Dialogs must:

- use HA native components
- be consistent in layout

---

# 8. Iconography

### Layer 1: Native

- entities
- sensors

### Layer 2: System

- signals
- context
- interactions

---

# 9. Color Semantics

- Blue → context  
- Green → normal  
- Amber → warning  
- Red → critical  
- Gray → unknown  

---

# 10. Layout Patterns

Structure:

- top → summary
- middle → context and explanation
- bottom → detail and history

---

# 11. Consistency Rules

The same concept must appear identically everywhere.

---

# 12. State Synchronization

UI must:

- read from runtime models (coordinator/store)
- not compute state
- not simulate final state

---

# 13. Voice and UI Alignment

Voice and UI must match:

- terminology
- explanation
- behavior

---

# 14. Performance and Responsiveness

UI must:

- feel immediate
- not perform heavy logic
- rely on precomputed data

---

# 15. Interaction Feedback and Perceived Performance

## Rule

Every user action must produce immediate visible feedback.

### Immediate Feedback

- highlight selection
- update state instantly

### In-Progress Feedback

- spinner
- disabled state

### Completion Feedback

- state update
- confirmation

---

# 16. Interaction Panel Pattern (NEW)

## Purpose

Provides a unified surface for:

- signals
- context
- actions
- workflows

---

## Structure

Room Interaction Panel:

- Context (weather, news, email)
- Signals (laundry, calendar)
- Actions (available controls)
- Workflows (setup, guided flows)

---

## Rules

- must display only active interactions
- must not store independent state
- must reflect interaction model

---

# 17. Scene and Alias Visibility (NEW)

Scenes must be visible and configurable.

UI must show:

- scene name
- aliases (from Home Assistant)
- enable/disable for room
- composite inclusion

---

## Rules

- aliases are source-of-truth (HA)
- UI may allow editing aliases
- UI must not duplicate phrase systems

---

# 18. Global Context UI Pattern (NEW)

Global context must be configurable in UI.

Examples:

- weather
- news
- calendar
- email

---

## Rules

- enable/disable per context
- configure summarization behavior
- support per-room projection
- when a room dashboard target exists, support projection of global context digest cards (including news)
- when a room or person phone target exists, support projection of global context digest payloads to mobile app
- keep visual payload aligned with voice digest selection for consistency across channels

---

# 19. Configuration Projection Rule (CRITICAL)

UI must always reflect:

- configuration (store)
- runtime state (models)

UI must never:

- be the source of configuration truth
- modify behavior outside services

---

## Flow

UI → service call → validation → store update → runtime update → UI refresh

---

# 20. Optimistic vs Confirmed Updates

Optimistic:

- safe UI-only updates

Confirmed:

- required for state changes and execution

---

# 21. Relationship to Runtime

UI must:

- call Concierge services
- render interaction model
- reflect execution results

UI must not:

- directly manipulate entities
- bypass execution patterns
- perform orchestration

---

# 22. User Experience Principles

The UI must always:

- prioritize clarity
- minimize effort
- build trust
- avoid noise

---

# 23. Merged Room UI Pattern (NEW)

> *Implemented in part 2026-12-08 under **DL-162** (Owner decision; #226).* In BehavesWell Core, Merge
> Places and Unmerge Place are actions on the Places toolbar, not a Concierge screen. The same-Floor rule
> below is now binding and enforced by the backend. A Merged Place card replaces its members' cards. The
> household confirms every unmerge, and ambiguous items need an explicit destination. *Composite Edit*
> (changing membership of an existing Merged Place) is not implemented; renaming is.

Merged room (composite) creation must be managed from the main Concierge UI.

Required UI flow:

1. user enters merge mode from main screen
2. user provides merged room name
3. user selects member rooms using room-card checkboxes
4. user confirms merge

Rules:

- merge mode must only allow selecting rooms on the same floor
- cross-floor selection must be rejected with clear inline feedback
- merge confirmation must show selected rooms and floor before save

---

## Main Screen Projection Rules

After merge succeeds:

- member room tiles must be replaced by one composite tile
- composite tile title must use the merged room name
- composite tile must list member room names for quick reference
- member room tiles must not remain visible as primary cards in that view

If merge is removed:

- composite tile must be removed
- member room tiles must return

---

## Composite Edit and Unmerge Pattern

Composite tiles must expose an Edit action from the main Concierge UI.

Edit UI must include:

- editable composite name
- checklist of current member rooms
- save action with validation feedback

Rules:

- unchecking one room removes that room from the composite
- if one room is removed, that room tile must reappear in the main screen while remaining members stay as a composite tile
- if all rooms are removed, the composite must be dismantled and removed from the main screen
- when dismantled, all individual room tiles must return

---

Composite rename rules:

- rename must happen in the same Edit flow
- updated name must appear on the composite tile immediately after confirmed save

---

## Composite Detail Configuration Rules

Selecting a composite tile must open composite detail configuration.

Composite device selectors must be built from the union of devices across all member rooms.

Rules:

- no duplicate entities in selector lists
- ordering must be deterministic
- unavailable entities must be visibly marked

---

# 24. Setup Mode: Rooms And People (NEW)

The main setup experience must allow choosing setup intent first.

Required setup entry choices:

- Rooms And Areas
- People

Rules:

- selection must be explicit before entering definitions
- each setup path must keep its own forms, validation, and guidance
- switching paths must preserve unsaved work warning behavior

---

## Rooms And Areas Setup Path

The rooms path configures:

- rooms
- merged spaces
- controllable device scope per room and space

This path remains the foundation for deterministic local-first resolution.

**Owner target (2026-12-15, #226).** BehavesWell Core → Places → Room Setup is the only household
Room commissioning surface. The native Integration page shows one household entry with one gear, and
no Room rows, *Add Room*, Room cog, or Room Rename or Delete. Until the Owner approves the persistence
change (consolidation review Part XXV), the native Room rows remain. No frontend workaround may hide
them.

**Narrow-width primary navigation (open defect, #226).** The bounded remediation requirement is
review §190: no horizontal page scrolling down to 320 px, using the existing compact menu and Home
Assistant tokens. It is not authorized yet.

---

## People Setup Path

The people path must use Home Assistant person entities as the starting point.

> *Slice 3 requirement (DL-172 §7, 2026-12-09; not implemented).* Add Person and Edit Person follow Home
> Assistant's native Person management: the native Add Person experience, the native pencil for
> editing, and supported navigation where direct invocation is unsupported. No Person field is
> duplicated.
>
> *DL-173 §11 (2026-12-10; future, not implemented).* People should receive the same seamless
> commissioning as Places where supported. Person and User management have different native
> authorization boundaries: DL-149 is preserved, and no BehavesWell Person modal creates or manages Home
> Assistant users without a separately approved governance amendment.
>
> *DL-227 (2026-12-23; implemented in WP-20, Issue #267).* That amendment is DL-227. Add Person is a
> dialog like Add Area (Name, Picture, device trackers, optional Allow login); the pencil opens Edit
> person, with Delete. Every write is Home Assistant's own command with the household's own session,
> and Home Assistant's own administrator authorization decides who may use it (DL-227 clause 6): the
> controls are shown only to those it authorizes, and hiding them is never the protection. A password
> goes only to Home Assistant's sign-in command and is never kept by BehavesWell. Changing an existing
> sign-in stays on Home Assistant's own Users page, a named hand-off. Guest is a household setting
> with its own card, never a Person or a user.
>
> *DL-228 (2026-12-23; implemented in WP-20, Issue #267).* Home Assistant owns the native Person
> record, so Edit person has no Delete: the dialog names Settings > People in Home Assistant as where a
> Person is deleted, and BehavesWell never sends `person/delete`. The Person-level destructive action is
> *Remove BehavesWell Setup*, which resets only BehavesWell's own configuration for the Person, with the
> confirmation "Reset BehavesWell Setup for {person_name}?" and the actions *Keep Setup* and *Reset
> Setup*; it is not shown until the governed reset is built (WP-21 onward). The Guest Overview uses the
> Owner-approved Guest Status wording.

People setup configures:

- BLE proximity device links such as iPhone and watch sources
- Aqara room presence device links used as supporting context
- optional voice enrollment status
- mobile app interaction targets (for example phone and iPad)
- household classification (minor/adult)

People setup must not duplicate person identity records outside Home Assistant references.

People setup must treat device links as editable parts of the person definition.
People setup must allow enabling or disabling each mobile target per person.
People setup must allow explicitly marking a person as a minor.

Minor setup guidance:

- when person is marked as minor, default to child-safe data handling and reduced audit detail
- display plain-language guardian notice for consent-sensitive features (for example voice enrollment)
- minor/adult classification must be explicitly selected and never inferred from behavior
- provide a standard minor AI setting with explicit choices:
	- block general Q&A
	- allow restricted intent classes only
	- allow general Q&A (only when policy permits)

Interaction option filtering rule:

- when a person is identified or explicitly selected, UI delivery options must only show that person's enabled mobile app targets
- device class labels should be visible (for example phone, tablet)


---

# 25. People Tiles Pattern (NEW)

People should be represented in tiles, similar to room tiles.

People tiles should show:

- linked BLE proximity devices
- linked room presence devices

Tile actions should include:

- link or unlink devices

Rules:

- people tiles are projections of model state
- tile actions must call services
- no direct state mutation in UI

---

# 26. Mid-Conversation Style Adjustment Surface (NEW)

The UI should expose recent style adjustments captured during conversation.

Examples:

- switched to brief responses
- reduced follow-up prompts
- enabled more detail

Rules:

- each adjustment must be explainable in plain language
- users must be able to keep, undo, or reset adjustments
- saved adjustments must update person profile deterministically
- selections must persist through services, not direct UI mutation

---

# 27. Person Enrollment Detail Pattern (NEW)

The person detail screen must show enrollment and device-binding state.

Required detail sections:

- identity overview
- linked BLE proximity devices
- linked room presence devices
- voice enrollment status
- interaction style summary
- recent corrections and adjustments

Rules:

- device links must be editable from the detail screen
- voice enrollment may be enabled or deferred independently
- details must remain human understandable and plain language
- selections must persist through services, not direct UI mutation

---

# 28. Native HA Component Conformance Order

**"Native First. Native Extended."** HTBW is a Home Assistant integration; it uses current official
Home Assistant developer documentation, object models, frontend components, selectors, forms,
registries, and interaction conventions wherever they satisfy a requirement. Before any new HTBW UI
element is created, apply this order:

1. Use a native Home Assistant component directly (entity/device/area/floor/label/tag selectors,
   native form controls, dialogs, conditional form behavior).
2. Configure or constrain the native component.
3. Compose native components into an HTBW experience.
4. Extend an established Home Assistant pattern, documenting the HTBW-specific requirement driving
   the extension.
5. Create a custom HTBW component **only** when none of the above satisfies the requirement, and
   document explicitly why no native pattern applies.

A custom HTBW component, where genuinely necessary, still uses Home Assistant design conventions,
reuses Home Assistant components where technically appropriate, and honors Home Assistant theming,
accessibility conventions, responsive behavior, interaction patterns, and platform terminology. **Do
not substitute a generic web control, and do not create a control that merely looks similar to a Home
Assistant control** — the objective is a luxury Home Assistant experience, not a luxury application
embedded inside one.

# 29. Accessibility

Follow Home Assistant frontend conventions and current applicable accessibility guidance for:
keyboard navigation, focus visibility, screen-reader labeling, semantic controls (never a `<div>`
masquerading as a control), contrast, touch targets, reduced motion where applicable, and
communicating meaning without color alone — directly extending §9's existing color-semantics table,
which must never be the sole channel for a status distinction.

# 30. Responsive Design

The commissioning experience accounts for desktop, tablet, phone, and the Home Assistant Companion
App/WebView and other supported presentation contexts. Composition adapts by form factor; a desktop
layout is never preserved where doing so makes the interface unusable on a smaller surface. This
extends, and does not replace, §13's existing "Performance and Responsiveness" rule.

# 31. Motion

Use animation purposefully — expansion, drill-in, help panels, and meaningful state transitions —
never decoratively merely to appear premium. This extends §15's existing Interaction Feedback
patterns; motion communicates state change, not brand polish.

# 32. Configuration Requirement Types

Do not reduce every configuration item to a flat Required/Optional binary. Where accepted architecture
supports the distinction (reusing **DL-41**'s own mandatory/optional dependency model, never a new
one), present:

| Type | Meaning |
|---|---|
| **Required** | HTBW cannot operate without it |
| **Capability Requirement** | HTBW operates; a specific capability depends on it (**DL-41** mandatory dependency for that capability) |
| **Enhancement** | The capability remains available; configuring this improves the experience (**DL-41** optional dependency) |

# 33. Dependency States, Readiness, and Health

Reusing **DL-41**'s already-distinguishable dependency states (not configured; configured but invalid;
configured but currently unavailable; healthy; degraded but usable; removed), the UI distinguishes
**Readiness** ("is this correctly commissioned?") from **Health** ("is this currently operating
correctly?") — a correctly commissioned capability may be temporarily unavailable without implying
improper commissioning. **No arbitrary completion percentage is shown** absent a future governed
mathematical definition for one; use meaningful states (Ready, Needs Attention, Unavailable
Dependency, Not Configured, Degraded) instead. Not every incomplete condition is an error — a Home can
be intentionally and correctly commissioned without every optional capability enabled.

# 34. Validation and Defaults

Prefer preventing invalid configuration over accepting it and surfacing an error afterward; use
Home Assistant-native selector filtering/validation where supported. Distinguish **invalid**,
**incomplete**, **unusual but permitted**, **unavailable**, and **degraded** — these are never
equivalent and never presented identically.

> *Applied 2026-12-08 under **DL-164** (Owner decision; #226).* "Where supported" was checked for the
> BehavesWell Core custom panel. Home Assistant's frontend guidance states that no `ha-*` element is a
> supported API for custom UI, and that a picker or form field should be built or bundled by the custom UI.
> The panel therefore uses plain HTML selectors and checkboxes styled with Home Assistant theme variables.
> Native filtering and validation run on the backend: the registries, Core's Label target expansion, and
> Core's light brightness support. No frontend framework and no npm dependency is introduced.
>
> *Recorded 2026-12-09 under **DL-166** (Owner direction; #226).* The card's fields are labelled
> *Capability* and *Filter by Labels*. Vocabulary cards carry a solid, approximately 2 px border that
> follows the theme and keeps the existing card hierarchy. The Owner wants searchable, Home
> Assistant-consistent selectors for devices, entities, and Labels. The feasibility analysis covers
> unsupported `ha-*` pickers, native flow selectors, and one in-house accessible combobox. It is in
> [../governance/behaveswell-core-architecture-consolidation-review.md](../governance/behaveswell-core-architecture-consolidation-review.md)
> §5, with the accessibility and light/dark theme requirements. The approach is an Owner decision
> (P-10), and nothing is implemented yet.
>
> *Recorded 2026-12-09 under **DL-167** (Owner direction; #226).* Native selectors are used wherever
> they meet the requirement. Otherwise one small, accessible, HA-styled in-house combobox is used,
> with no framework. It must provide:
>
> - search across devices, entities, and Labels;
> - keyboard and touch operation;
> - light and dark themes;
> - exclusion of already-selected resources;
> - Area filtering, with optional Label filtering;
> - a *Show all* scoped to its own selector;
> - explicit assignments that persist when filters change.
>
> See §35 of the review. Implementation needs its own authorization.
>
> *Recorded 2026-12-09 under **DL-168**.* The same control is reused for devices, entities, and Labels.
> It introduces no npm dependency, and it preserves existing eligibility (DL-163, DL-165) and
> assignment persistence.
>
> *Implemented 2026-12-09 under **DL-169**.* The panel's `combobox.js` follows the WAI-ARIA combobox
> pattern with a listbox popup:
>
> - typing filters in place, by every word, ignoring case and accents;
> - arrow keys, Home, End, Enter, and Escape operate it, and an option can be chosen by tap;
> - options show Home Assistant names, Material Design domain icons, and the entity ID as a secondary
>   line;
> - selected resources and chosen Labels are excluded;
> - chosen Labels appear as removable chips and match by OR;
> - the default scope is the Place's Area(s), with *Show all* per selector;
> - assigned resources are static rows with *Remove*, unaffected by filters.
>
> *Corrected 2026-12-10 (#226, Owner-observed defects; review Part XVIII).* One click on a search field,
> its picker field or its drop-down arrow opens the list even when the field already has focus, so
> several resources can be chosen in a row. A card's Save compares assigned resources as a set: order
> is not a change, because the household cannot order them and a Merged Place reads them back grouped
> by member Area.
>
> Cards use 2 px solid theme-divider borders and Home Assistant's card radius, and the nested Label
> filter is a lighter panel. Room Interaction appears first: one card per role, with its status and
> its candidates as radio choices.
>
> *Revised 2026-12-09 (Room Setup remediation, #226; review Part V §56).* The Place's Foundation
> perspective is **Room Setup**: a page heading and description, then one card per part (Room
> Interaction, Room Environment, Devices & Capabilities).
>
> - Each card has its own heading and description, 2 px solid theme borders, and Home Assistant's
>   card radius.
> - Rows have two columns that stack below 600 px: the role or category on the left, the selected
>   resource on the right.
> - A row with none shows *Not configured*; with one, its name; with several, the combobox in
>   single-value mode (`selected`), which shows the chosen name and lists every option on focus.
> - A card's *Save selections* appears only when that card changed, and saving stays on the page.
> - Radio choices are no longer used for Room Interaction.
>
> *Revised 2026-12-09 (DL-170, #226; review Part VI).* In Devices & Capabilities, the **Capability**
> dropdown is global and has no Show all beside it. Each *Add another* selector defaults to the Place
> and keeps its own Show all.
>
> - A **Needs commissioning** list leads the card. It shows each resource that an established Room
>   Interaction default or native Area source uses but no vocabulary holds.
> - Each resource offers *Add to* an existing group of its capability, or *Add as new vocabulary*, which
>   creates an unnamed group the household must name.
> - An ineligible resource shows *needs attention* instead.
> - Room Interaction and Room Environment rows mark such a resource *needs commissioning* and keep it.
> - Saving a removal that a default or source depends on stops with a message before anything is sent.
>
> *Revised 2026-12-09 (DL-171, #226; review Part VII). Supersedes the DL-170 list above.* The
> **Needs commissioning** list, the adoption buttons, the *needs commissioning* marks, *proposed, not
> saved*, *Use this device*, *Use this source*, and the removal pre-check are removed.
>
> - **Room Interaction and Room Environment rows.** None shows *Not configured*. One shows its name,
>   with no button. Several show the single-value combobox, and *Save selections* appears only for a
>   change.
> - **A source that differs from the Area's native setting** carries a one-line note that the native
>   setting is not changed.
> - **Remove Vocabulary** on a saved group writes the removal at once. The group leaves the card only
>   after Home Assistant confirms the write, with "*Name* was removed." A refusal keeps the group and
>   shows the reason. Removing a draft group that was never saved just drops it.
> - **Native conventions (DL-172).** Each vocabulary card is its own form with Home Assistant's footer:
>   red *Delete*, then a rounded *Save*, bottom right. Save stays visible: gray and disabled until a
>   valid unsaved change, blue then, disabled while saving. Assigned resources use the native picker
>   (icon, name, Device · Area, gray X, drop-down). *Add vocabulary* is a light-blue pill. *Add Place*
>   and the pencil beside a selected Place's name open the Create/Update Area modal (DL-173); listing
>   cards have no pencil. See "Home Assistant Design System authority".
> - **Capability list order** (Owner direction, 2026-12-09, #226). *Choose…* comes first, then
>   capabilities alphabetically by their shown name: locale-aware, case-insensitive, with numbers in
>   numeric order (PM1, PM2.5, PM10). The same order applies in every Place. Identifiers, the current
>   selection, and what is saved are unchanged.

Every default is a product decision, never invented for UI convenience. Where useful, classify a
default's provenance as: Home Assistant/platform default; HTBW architectural default; discovered
household value; or intentionally unset. **Privacy, authorization, autonomy, identity, communication,
and trust-related defaults require explicit architectural grounding** — reusing, never bypassing, the
owning responsibility's own accepted rule (for example **DL-97**'s "no HTBW-wide default grace-period
value exists" pattern for escalation timing).

# 35. Destructive or Consequential Actions

Extends §6's existing Confirmation rule. Reserve explicit confirmation for genuinely consequential
actions — deletion, removing a relationship with downstream effects, reset, disabling a capability,
changing privacy/authority behavior, or an action that makes another capability unavailable — and
**explain the specific consequence**, never a generic "Are you sure?" Trivial actions never show a
confirmation dialog.

**Permission Change Impact Review (DL-239).** Before a change that removes authorization for an already
configured capability is committed (a Person's role change in Person Setup, or a Function Permissions
change in Entire Home > Setup), the confirmation names the People affected and the configured capabilities
that lose access, explains the consequences, and requires the administrator's explicit confirmation. The
change then follows the approved deactivation lifecycle, keeps historical evidence and never silently
deletes a Person-private resource. It appears only where the capability is set up or in use, and says where
(DL-273). Built by WP-24 (`access-review.js`; the backend answers with the
review and changes nothing until that review is confirmed), not Owner accepted.

**Moving a capability (DL-276).** The same question names where a capability is set up when it is given to another
part of the home, with **Cancel** and **Remove and change**. Built in Core 0.24.0 (`capability_moves.py`).

**No right, no option (DL-245).** An action somebody has no right to is hidden, or shown as unavailable
with the reason, so the task cannot be begun. The backend refuses the same request.

# 36. Search, Filtering, and Scale

Design People/Places/Assets collections so the architecture can support larger professional
installations — search, filtering, sorting, and grouping, using Home Assistant-native interaction
patterns, added when the collection genuinely needs them. Do not prematurely convert HTBW into an
enterprise data-grid application.

# 37. Empty States

Extends §5's existing Empty State Handling rule. An empty state teaches: what belongs here, why it
matters, and the next appropriate action — never a bare "No assets found." If the missing content must
first be configured elsewhere, say where it comes from and what remains unavailable until it exists.

**Seed, Explain, Customize, Preserve (DL-240).** Where a value is the household's to define (Household
Roles, Room Posture vocabulary, Room Vocabulary, the Concierge Persona, Minor guidance), the form starts
from a repository-approved seed instead of an empty form, explains what it is for, lets the household
change it, and keeps its changes: an upgrade never overwrites them, and a stable identifier survives a
renamed label. A seeded Posture vocabulary never sets a current Posture. Editable household values are
shown apart from read-only architectural and security rules. Where a seed can be brought back, the action
is named *Restore Suggested Default*.

**Function information popover (DL-240).** Each function in the Role/Function matrix carries an
accessible information popover: a native `<details>` disclosure, operable by keyboard and screen reader,
never a hover-only tooltip. It says what the function does, when it becomes available, what each setting in
the card does (Belongs to now, learned behavior where there is any), what Can view and Can control permit and what they do not authorize, the current configuration, and where to change it,
with navigation there when the viewer is authorized. The capability's title opens it, marked by an i in a
circle (Owner direction, 2026-12-29). It shows actual configuration, never illustrative
values, and never exposes restricted information. Built in Core 0.17.0 (WP-24).

# 38. Errors

Extends §4's existing State Visibility and Explainability rule. An error explains what happened, why,
what is affected, what the resident can do, and where to go — never a stack trace or low-level
implementation text in the normal experience. Deeper diagnostic detail remains reachable for
integrators through the same progressively-disclosed path (§3; the UX document's §25).

# 39. Iconography — Framework Layer Added

Extends §8's existing two-layer model (Layer 1: Native entity/sensor icons; Layer 2: System
signal/context/interaction icons) with a third, explicitly separate layer:

- **Layer 3: Framework** — the six canonical BehavesWell Framework stage icons (Truth, Identity,
  Operational Trust, Stewardship, Continuity, Concierge), a distinguishable **Layer 0 Foundation**
  treatment (the platform substrate, not a seventh stage — **DL-153**), and genuinely HTBW-specific
  semantic icons. Product marks (BehavesWell Core, Voice Evidence, BehavesWell Extended Intelligence)
  and the Homes That Behave Well house mark are **not** Layer 3 icons.
  See [../architecture/htbw-framework-aligned-ux-and-information-architecture.md](../architecture/htbw-framework-aligned-ux-and-information-architecture.md)
  §24 and Issue **#202** — **this iconography does not yet exist and is tracked as follow-on design
  work, not produced by this edit.**

> *Icon-layer numbering here (Layers 1–3) is the iconography model, unrelated to the Layer 0–6
> BehavesWell Core architectural stack.*

Layers 1 and 2 are never redesigned for Framework branding; Layer 3 never redesigns a standard Home
Assistant interaction icon merely for visual consistency.

**Update (2026-12-08, Issue #202).** The Layer 3 icons now exist as Owner-accepted SVG masters in
[../visual-canon/README.md](../visual-canon/README.md): the Foundation and six stage glyphs
(`framework/glyphs/`), the Interlock blocks and stacks, and the People, Places and Assets subject icons.
Usage, optical-size and theme rules are in
[../architecture/behaveswell-visual-identity-and-iconography.md](../architecture/behaveswell-visual-identity-and-iconography.md)
§15. Consuming them in the UI is the work of the UI implementation issue, not of #202.

# 40. UI Architecture Acceptance Gate

Every future HTBW UI experience, before it is considered architecturally conformant, demonstrates:

| Dimension | Required demonstration |
|---|---|
| **Architecture** | Correct Framework responsibility and subject scope; no duplicate ownership; no competing Home Assistant registry/model; correct **DL-41** dependency semantics; correct configuration authority |
| **Home Assistant conformance** | Native pattern investigated first (§28); native component used where appropriate; extension justified where used; no generic web control substituted for an appropriate native one; HA interaction conventions and theming followed |
| **Experience** | Screen purpose is understandable; household vocabulary used appropriately (never altering architectural meaning, per the UX document §25); help available where judgment is required; provenance understandable; consequences explained (§35); progressive disclosure manages complexity; context preserved; breadcrumbs/orientation correct (UX document §19); cross-Framework discovery reaches the authoritative owner |
| **Quality** | Responsive (§30); accessible (§29); theme-aware; empty (§37), loading, unavailable, and degraded states designed; errors actionable (§38); validation appropriate (§34) |
| **Outcome** | A knowledgeable homeowner can make the decision without external documentation ("Luxury" acceptance test); a professional integrator can still reach needed technical detail; the experience feels HTBW-branded; controls feel natively Home Assistant |

**"Luxury" acceptance test**: could an intelligent homeowner who understands their own household make
this configuration decision correctly without consulting external documentation? If not, determine
whether wording, discovery, contextual information, help, consequence clarity, provenance clarity, or
unnecessary low-level exposure is the gap — then verify an experienced integrator can still reach the
technical detail needed to commission and diagnose the system.

---

## Assist in the top bar (DL-286)

- One button at the end of the top bar, on wide and narrow screens, with Home Assistant's own Assist icon. It is absent
  where Home Assistant has no Assist.
- It opens Home Assistant's own Assist window. BehavesWell never builds one.
- **Native-First exception, approved for this use only (DL-175).** `frontend/assist.js` fires the event Home
  Assistant's dashboard buttons use for their documented `assist` action. The event itself is not documented for custom
  pages. Check it at each Home Assistant release: if it stops working, only this button is affected.

## Other names in vocabulary (DL-288)

- **Also called** is one optional text field below the name on every vocabulary card: Place, Person and Entire Home. Names
  are parted by commas. It waits for the card's **Save**, like the name.
- The name's help says that one or several both work. A name already used in the same vocabulary, in either field, keeps
  **Save** gray and says so.

## Room volumes (DL-300)

- Three number fields from 0 to 100 stand in the *Spoken response output* row of a Place's Overview: Resume volume, Duck and
  Announce volume. Like the Room Posture, each applies when it is changed, and says so or why not.
- Who may only view the speaker sees them as text. They wrap below the device on a narrow screen.

## PIN and Assist settings (DL-287)

- **PIN for shared screens** is a card under Identity in a Person's Setup. The PIN is typed twice in masked fields, is
  cleared when it is saved, and is never shown again. **Save PIN** is available only when both match. Whoever may not set
  it sees who may, not the fields.
- **What do you call it?** is a field on each of a Person's Device Trackers. It, the
  choice to use the device and how reliable it is wait for the card's one **Save Device Trackers** button, gray until
  something changed, and are saved together or not at all. Leaving with unsaved changes asks first. **Confirm**, after a
  restored backup, is an action of its own and saves only that device.
- **Assist** in Entire Home's Setup is one choice with its own **Save**, below AI source. On the Overview it shows the AI
  service, the fallback, and BehavesWell Core's place in Assist in words, not by color alone. Only an administrator sees
  what is left to do.

---

# Final Principle

The UI is not a control surface.

It is a window into a system that already knows what to do.

The user should feel:

- confident
- informed
- in control—without needing to manage complexity
