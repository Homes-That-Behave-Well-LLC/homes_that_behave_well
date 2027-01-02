# BehavesWell Core Object Experience Standard: Places, People and Assets

> **Document status: Active — subordinate to the HTBW canonical architecture.**
> Records the Owner-approved UI design direction for Places, People and Assets (**DL-214**,
> 2026-12-22) as a reusable standard. Canonical authority: [../architecture/framework.md](../architecture/framework.md),
> the [decision ledger](../governance/decision-ledger.md) and accepted contracts; where they conflict
> with this document, they prevail ([authority order](../governance/authority-order.md)). It extends
> [ui-patterns.md](ui-patterns.md) (Home Assistant Design System authority, DL-172) and
> [../architecture/htbw-framework-aligned-ux-and-information-architecture.md](../architecture/htbw-framework-aligned-ux-and-information-architecture.md)
> (subject-first navigation, §18 to §20). **It authorizes no implementation**: the Owner direction is
> "approved for inclusion in UI standards" and "is not authorization to implement the complete UI".
> Nothing described here is built unless section 12 says so. Version 0.15.0, 2027-01-01 (section 10: Assets use Overview and Setup, Core 0.59.0, DL-322); 0.14.0, 2026-12-30 (section 14.13: the shared details popup, Core 0.26.0, DL-279; L-3 resolved for Activity & Evidence); 0.13.0, 2026-12-30 (section 14.12: the Activity & Evidence column, Core 0.25.0, DL-278); 0.12.0, 2026-12-30 (section 14.11: what each Overview shows and how, Core 0.24.0, DL-276); 0.11.0, 2026-12-30 (section 14.10: Entire Home, built in Core 0.23.0, DL-273); 0.10.0, 2026-12-30 (section 14: everything set up appears on Overview, and the pages as built in Core 0.22.0, DL-273); 0.9.0, 2026-12-29 (section 14: a device or service chosen once appears in every section that applies, rules in Setup and current values in Overview, volumes per Room, DL-248; nothing built); 0.8.0, 2026-12-28 (section 14 Owner accepted on HA-DEV for Places and People, Core 0.18.0 (DL-241); its obligations are BW-REQ-2371 to BW-REQ-2378 in the Foundation contract; Room Status shows the current Room Posture once, as the selected value of *Change Room Posture* (Core 0.19.0, not accepted)); 0.7.0, 2026-12-28 (section 14 implemented for Places and People Overview and Setup in Core 0.18.0, with the placements in 14.9; not accepted); 0.6.0, 2026-12-28 (section 14: Framework-aligned section organization of Places and People, collapsible Framework sections, Core Settings ownership, DL-239; L-1 resolved; nothing implemented); 0.5.0, 2026-12-23 (People lifecycle and Guest alignment: no native Person deletion from Core, approved Guest wording, the Remove BehavesWell Setup reset standard, DL-228, WP-20); 0.4.0, 2026-12-23 (People cards, Guest, Person Overview and Setup and native Person administration implemented, DL-227, WP-20); 0.3.2, 2026-12-22 (Places Phase 1 Owner accepted, DL-220); 0.3.1, 2026-12-22 (Room Environment Primary Authority Owner accepted, DL-219); 0.3.0, 2026-12-22 (section 12:
> WP-19 Phase 1 for Places, DL-215; Room Environment Primary Authority, DEC-13 approved, DL-217,
> implemented by WP-12 in Core 0.6.0, not accepted).

## 1. Scope and principle

BehavesWell Core organizes its operational experience around **Places**, **People** and **Assets**. It
presents information "according to the household object it describes, rather than the integration,
helper or technical subsystem that currently stores it" (DL-214).

- **Places and People share one Overview/Setup experience** (sections 2 to 9).
- **Assets follow the same pages**, carrying Asset Intelligence's features forward (section 10).
- **The Core UI applies the BehavesWell Framework** (PE-03, DL-203). It assembles information from its
  authoritative sources and "does not assume ownership of every underlying capability".
- **Information appears with the object it describes**, and settings live at their natural object
  scope (section 11).
- **Activity & Evidence provides the context behind behaviour** (section 5).

**Preserved without change:**
- Home Assistant First (P21, DL-30, DL-155) and the Design System authority with its deviation gate
  (DL-172, DL-175).
- Subject-first navigation (UX/IA §18).
- Devices & Capabilities as the sole commissioning authority (DL-171).
- Native Area environmental settings (DL-157).
- Vocabulary groups (DL-163).
- The Integration Settings structure (DL-211, DL-213).
- Configuration placement (DEC-03, DL-191) and the People boundary (DEC-08).
- Historical Retrieval and Access (DL-130).

## 2. Shared Overview/Setup standard (A)

A selected Place or Person has exactly **two primary tabs: Overview, then Setup**.

| | Overview (default tab) | Setup |
|---|---|---|
| Purpose | Current operational state, health, relevant configuration summaries, available controls, supporting evidence | Governed configuration of relationships, devices, capabilities, defaults, permissions and other settings |
| Edits | Only *quick operational adjustments* that change current state (for example, setting Room Posture now) | Every assignment, commissioning and default |
| Authority | None of its own: a view over the authoritative configuration | None of its own: the same authoritative configuration, edited through its governed write path |

**Rules:**
1. Overview and Setup are views over the **same** authoritative Foundation configuration and current
   state. They never create a competing configuration authority, cache or copy.
2. **Current state versus default:**
   - Overview always distinguishes a *current* value (what is true now, from its runtime source) from a
     *configured default* (what Setup holds).
   - A quick adjustment changes current state only. It never silently rewrites a default.
   - A control that changes a default is a Setup control.
3. **Operational state versus health:**
   - *Operational state* is what the object is doing.
   - *Health* is whether its dependencies and evidence are sound (readiness and dependency states, UX/IA
     §26).
   - They are presented separately.
4. From an Overview summary, *Edit in Setup* links go to the governing Setup section, preserving the
   subject (UX/IA §19). Settings are never duplicated for convenience.
5. **The Framework stays within the subject** (UX/IA §18). Setup's sections are grouped by the Framework
   responsibility that owns them, for example Foundation: Room Interaction, Devices & Capabilities and
   Vocabulary. A responsibility with no established configuration for that subject is absent, never
   invented for symmetry. Overview and Setup replace the per-subject Framework "perspective" tabs as the
   primary tabs; inside them, responsibility is shown as collapsible Framework sections (section 14,
   DL-239).
6. Unauthorized content is omitted, not hidden behind a disabled control. An administrator may see
   candidates and native settings that others do not (the Owner decision O3 behaviour on Places today).

## 3. Two-column layout standard (B)

- **Wide layout:** a **left column of about two-thirds** and a **right column of about one-third**.
  - **Left:** current state, operational controls, health and relevant configuration summaries.
  - **Right:** **Activity & Evidence** (section 5).
- **Visual reference:** the Asset Intelligence Room view, `.ai-room-layout` in its `panel_v5.js`:
  `grid-template-columns: minmax(0, 1.7fr) minmax(300px, 1fr)`, stacking to one column at 1280 px and
  below. Core reuses this pattern; it does not copy Asset Intelligence code or styles. Core components
  stay Home Assistant Design System components and tokens (DL-172).
- **Narrow layout:**
  - stack the columns, operational content first and Activity & Evidence below;
  - keep event-detail access;
  - no horizontal overflow (the DEC-15 obligation applies to every page).
- **Breakpoint:** the switch is decided by the **panel's available width**, not the window width,
  because Home Assistant's sidebar consumes width. The exact value is an implementation detail (L-2),
  verified at phone, tablet and desktop widths.
- **Setup** may use the single column where a form needs the full width. The two-column standard is
  for Overview.

## 4. Responsive and accessibility rules (K)

1. Home Assistant theme variables and semantic tokens; light, dark and custom themes; 48 px targets;
   visible focus rings (DL-172).
2. Tabs and section navigation use the existing panel pattern: links with `aria-current`, reachable by
   keyboard in visual order.
3. **Every Activity & Evidence item is a keyboard-operable control** (a button or link with an
   accessible name). It is never a clickable `div`. The Asset Intelligence timeline items are clickable
   `div`s, so Core reuses their look, not that markup.
4. **The detail dialog:**
   - is modal;
   - moves focus into the dialog and returns it to the activating item on close;
   - closes with Escape;
   - has a labelled title.

   Core already uses a native `<dialog>` for the Create/Update Area modal under DL-173. That approval
   covers only that use case. The Owner approved the shared details popup for Activity & Evidence as its
   own deviation (DL-279, section 14.13), since `ha-dialog` is not supported for custom UI.
5. Stacking order equals reading order. No content is reachable only by hover, colour or position.
6. Reduced motion is respected. Time is shown in the household's time zone and locale, with an
   accessible absolute time beside any relative time.

## 5. Activity & Evidence pattern (C)

The right column presents **contextual events for the object being viewed**, newest first.

- **Each item may show:** timestamp, event description, relevant source, outcome, and evidence
  availability.
- **Filters** follow the Asset Intelligence Activity chips: an *All* chip plus categories that apply to
  the object.
- **Selecting an item** opens a detail dialog that explains, where known:
  - what happened;
  - why it happened;
  - which evidence supports it;
  - the relevant People, Places and Assets (as links);
  - the resulting actions and outcomes;
  - provenance and uncertainty.

**Source and authority rules:**
1. **Core Explainability** supplies the record when the optional App is absent. **Authorized extended
   history** from the Extended Explainability App is used only when the App is installed, available and
   enabled for Core (DL-185, DEC-09, the extension lifecycle checklist).
2. **Never invent evidence.** A missing record, cause, source or outcome is shown as *not recorded* or
   *unknown*, never inferred for display. Confidence and uncertainty are shown as recorded (DL-58).
3. **The panel is a presentation surface only** (DL-130). It carries the identical authority as
   Assist and is never a second interaction path.
   - Every item is filtered **before assembly** for the viewer, applying Operational Trust disclosure
     and audience rules.
   - A **Person movement reconstruction** (for example, a Person's Room transitions over time) is
     shown only through the governed Historical Reconstruction path (DL-35, DL-130), never assembled
     by the panel.
4. **Retention:** an item beyond its record's retention is not shown, and the dialog never reveals that
   a removed record existed unless its governing contract allows it.
5. **Person-specific access:** evidence about a Person follows the viewer's authorization (DEC-08:
   authority in `htbw.trust`), so the same Place can show different items to different viewers. This
   rule does not depend on whether Extended Explainability is installed.
6. **Native first:** Home Assistant's own history and logbook are candidate sources for device and
   entity events. Each needs a Native-First assessment of a supported interface at implementation
   (L-4).

7. **Setup changes (DL-273).** Enrolling a voice, connecting a service and other setup changes are events here
   too, once event recording is built (WP-30B, WP-31, WP-32). Who may see whose activity is not decided.

## 6. Room Overview specification (D)

The Room Overview gives a unified operational picture of a Place (a Physical Place or a Merged Place).
A member Area of a Merged Place keeps today's behaviour: it points to its Merged Place, the one subject
for the household.

**Left column, planned sections** (grouped by Framework responsibility as section 14 sets out, DL-239):

| Section | Content | Authoritative source | Current versus default |
|---|---|---|---|
| **Room Status** | Room Posture; occupancy; resolved People, where authorized; Room health from Asset Intelligence | Room Posture: room-awareness contract ("room-scoped and authoritative for local interaction suppression"). Occupancy: occupancy-and-presence contract. Resolved People: Identity (WP-23) under Operational Trust (WP-24). Room health: Asset Intelligence (absorption WP-50, WP-51) | Current posture versus default posture; occupancy is current state only |
| **Room Interaction** | Voice input, spoken response output, interface, physical remote | Room Interaction assignments and defaults (room-interaction contract; DL-169 `is_default`; foundation-room-interaction-roles-specification.md) | The current device in use versus the configured default |
| **Room Environment** | Temperature, humidity, illuminance and other governed environmental signals, with each one's authoritative source and reading | `environment.py` projection; Primary Authority (DL-62, DL-157, DL-169 §7; DEC-13 approved, DL-217; WP-12) | Readings are current; the source choice is configuration (Setup) |
| **Audio & Media** | Current media; last media played; resume behaviour; normal, duck and TTS volume | Native media players (current); Continuity and experience restoration (CAP-070, WP-62); Concierge settings (section 9) | Current media and volume versus configured volume defaults and resume policy |
| **Vocabulary** | Each household term with the devices and entities it resolves to, and links to its configuration | Vocabulary groups (DL-163) | Configuration summary; edited in Setup |

**Right column: Activity & Evidence.** Occupancy transitions, identity evidence (where authorized),
posture changes, media activity, device events, health warnings and automation outcomes. Section 5's
rules apply.

**Quick operational adjustments the Overview may offer:** setting Room Posture now, and adjusting
current volume. Each changes current state through its authoritative interface. Assignments,
commissioning and defaults stay in Setup.

## 7. Room Setup specification (E)

Room Setup governs:

| Area | Owner and mechanism | Built today |
|---|---|---|
| Device and entity associations; capability classifications | Devices & Capabilities, the sole commissioning authority (DL-170, DL-171) | Yes (*Room Setup*, Places) |
| Room Interaction assignments and defaults | Room Configuration (DL-169) | Yes |
| Environmental authority selection | Room Configuration (DL-62); native Area settings for Physical Place Temperature and Humidity (DL-157) | Yes: native settings for Physical Place Temperature and Humidity; the Place's Primary Authority record for every other purpose and every Merged Place purpose (DL-217, WP-12; Owner accepted, DL-219) |
| Vocabulary configuration | Vocabulary groups (DL-163) | Yes |
| Room-specific defaults (Room Posture default, music continuity, normal, duck and TTS volume) | Room Configuration in `htbw.household`, once a contract defines them (L-5) | No |
| Device-specific configuration, where applicable | Section 11 (device scope) | No |

Today's Place page **is** Room Setup ("Room Setup" title, Foundation perspective, Issue #226). The
Room Overview does not exist yet.

## 8. People Overview and People Setup (F, G)

People are not implemented beyond the accepted shell (People Slice 3, WP-20, waits on WP-15). This
section is the standard those packages implement.

*Implemented in part (DL-227, WP-20, Core 0.8.0; see section 12).* A Person has the Overview and Setup
tabs. Overview shows Person Status and Identity & Evidence (Voice Identity) beside the Activity &
Evidence column, which says there is no activity yet. Setup shows the Home Assistant Person (name,
picture, device trackers, and sign-in for administrators), then Person Setup, Voice Identity and
Permissions, each saying what arrives later. The household's Guest has its own card and pages, as a
household setting with readiness only (DL-33, DL-227 clause 2).

*People lifecycle (DL-228, WP-20, Core 0.8.1).* Guest is the governed default when Person identity has
not been sufficiently established; its Overview uses the Owner-approved Guest Status wording, and its
Activity & Evidence note says activity handled under the Guest profile isn't attributed to a named
Person unless sufficient identity evidence establishes that association. Home Assistant owns the native
Person record: BehavesWell creates and edits it through Home Assistant's own commands but never deletes
it; the Person dialog names Home Assistant's Settings > People as where a Person is deleted. The
Person-level destructive action is **Remove BehavesWell Setup**, a reset of the Person's BehavesWell-owned
configuration to its initial, unconfigured state that leaves the native Person, its card, its picture,
its device trackers and its User unchanged and returns the card to Not Set Up. Its confirmation is
titled "Reset BehavesWell Setup for {person_name}?" with *Keep Setup* and *Reset Setup*, uses the
destructive-action confirmation and Unsaved Changes patterns, and is shown only once the Person has
removable configuration and the governed reset is built (WP-21 onward; DL-228 clauses 4 to 10). No
placeholder destructive action is shown before then.

**People Overview: left column** (grouped by Framework responsibility as section 14 sets out, DL-239).

| Section | Content | Authoritative source |
|---|---|---|
| **Person Status** | Current or last-known location; presence; identity resolution state | Native Person and presence (occupancy-and-presence contract); Identity (WP-23) |
| **Identity & Evidence** | Authorized evidence sources; Voice Evidence readiness; BLE associations; identity uncertainty | Identity contract; Voice Evidence extension state (DL-211); Person partition of `htbw.household` (DEC-08) |
| **Permissions** | Capability-class access; resource-specific permissions; permitted actions | Operational Trust; authority in `htbw.trust` (DEC-08); policy evaluation (WP-24) |
| **Preferences** | Music preferences; personal experience settings | Continuity and personalization (CAP-023, WP-62); Person partition |
| **Relationships** | Associated devices; Places; household relationships | Foundation relationships (CAP-013); Person external-resource associations (WP-25) |
| **Experience Continuity** | Relevant current and previous experiences | Continuity (WP-62) |

**People Overview: right column, Activity & Evidence.** Presence observations, identity resolution, Room
transitions (only through the governed Historical Reconstruction path, section 5 rule 3), voice
interactions, permission changes and relevant personal activity.

**People Setup governs:**
- Person configuration and identity associations;
- evidence enrollment (WP-22);
- consent (DL-56, WP-21);
- capability permissions and resource access;
- preferences and governed privacy settings.

**Consequential authorization changes** (granting or revoking access, consent, enrollment, deletion)
use their approved lifecycle workflows. A Person's Voiceprint deletion, for example, follows WP-22 and
DL-206.

**Authorization of the view itself.** "All information must respect the viewer's authorization."
Overview never exposes restricted information "merely because it exists in historical evidence".
Until policy and disclosure evaluation exists (WP-24), which viewers may open a Person's Overview, and
which sections they see, is unresolved (L-6). It is not inferred from administrator status alone.

## 9. Concierge helper inventory: requirement and method (J)

**Requirement (DL-214).** The Room experience is not complete until the existing Concierge helpers,
scripts and automations are inventoried and each meaningful setting is mapped. **No helper is migrated
or replaced, and no mapping is invented.** The inventory is a gate for the Room Overview's Audio &
Media and Room Status acceptance, not part of this standard's work.

**Settings to include, at minimum:** Room Posture; normal volume; duck volume; TTS volume; speaker
routing; microphone routing; last media played; resume behaviour; lighting restore defaults; occupancy
evidence; Person music preferences.

**Fields per setting:**
1. current helper or source;
2. purpose;
3. natural scope (section 11);
4. current state or configured default;
5. authoritative owner;
6. future Foundation configuration;
7. Core UI presentation (Overview or Setup section);
8. edit location;
9. dependent behaviour;
10. relevant acceptance tests;
11. evidence reference and observation date.

**Method:**
1. **Start from the existing record**, not from scratch:
   - `../reference-home/production-behavior-preservation/production-helper-inventory.csv` (observed
     2026-10-13; helper, type, purpose, readers, writers, persistence role);
   - the script and automation inventories, the dependency graph, the reconciliation matrix and the
     experience regression catalog in the same folder.
2. **Refresh by read-only observation** of Production under #224: no `.storage` reading, no secrets, no
   change. Record the observation date. Rows are added; nothing is silently overwritten.
3. **Cover more than helpers.** Some required settings have no helper row in the existing inventory:
   TTS volume, resume behaviour, microphone routing and occupancy evidence. They may be literal values
   in scripts and automations, or held by an integration's configuration. Each is located from its
   source, or recorded as *not located*.
4. **Unknowns stay UNKNOWN.** A purpose, owner or mapping that the evidence does not establish is
   marked UNKNOWN for Owner review, following the existing inventory's "UNKNOWN PURPOSE - DO NOT
   REMOVE" discipline.
5. **Map to this standard:** natural scope (section 11), Overview or Setup placement, and the future
   Foundation home (a contract to be written, never assumed).
6. **Link acceptance tests** to the existing regression catalog entries, or record that none exists.

**Scope indicators (counts only; 2026-12-22, read-only).**
- The existing inventory has 116 helper rows. They include:
  - per-Room *last media* text helpers;
  - music-genre counters;
  - speaker, duck, volume and brightness-related helpers;
  - two posture-related rows.
- Production's automations and scripts reference 25 distinct helper entities of five helper types.
  Ducking, posture and last-media logic appear mainly in scripts.

## 10. Asset Intelligence preservation rule (H)

1. **Assets have Overview and Setup tabs in the Framework's layers**, as People and Places do, with the shared details popup
   (Owner, DL-322; supersedes the three-column baseline of DL-214).
   - **Carried forward from Asset Intelligence:** what it does, not how it was laid out: health, activity and history,
     maintenance, documents, custody and limits, each in the layer it belongs to.
   - **The list** shows Assets by room. Select a room to see only its Assets.
2. **Proven patterns stay shared:** Activity chips, and timeline items that open a details dialog.
3. **No competing Asset model.** Core never creates a second Asset health, risk, condition or lifecycle
   model. Asset health shown in a Room's status comes from Asset Intelligence.
   - The Asset Intelligence mold heuristic stays in Asset Intelligence, unsupported and never combined
     with provider indices (DL-169 §8, DEC-13).
   - Absorption into Core (WP-50, WP-51, #222) carries the experience forward under its own governed
     migration, verification and rollback (AGENTS.md DL-180 §5).
4. Where Asset Intelligence markup conflicts with Core's Design System or accessibility rules (for
   example the clickable `div` timeline items, or `ha-dialog`), **Core changes how it renders the
   pattern, not the pattern itself**. Asset Intelligence's own code is not changed by this standard.

## 11. Object-scoped setting ownership (I)

A setting appears and is edited at its **natural object scope**. Other objects may summarize it and
link to it, but never hold a second copy.

| Scope | Examples (DL-214) | Edited in | Authoritative home |
|---|---|---|---|
| **Room (Place)** | Room Posture; music continuity; normal volume; duck volume; TTS volume | Room Setup (defaults); Room Overview (current posture or volume now) | Room Configuration in `htbw.household` once contracted (L-5); current state from its runtime source |
| **Device** | Light restore brightness; restore state; colour temperature; device-specific defaults | Device-scoped Setup reached from the Place that commissions the device (L-7) | Native Home Assistant settings where they exist (Home Assistant First); otherwise a BehavesWell device-scoped record yet to be contracted. A Room never becomes a second device configuration authority |
| **Person** | Music preferences; personal permissions; identity evidence; Person-specific experience settings | People Setup | Person partition of `htbw.household`; authority in `htbw.trust` (DEC-08) |
| **Asset** | Health; condition; location; maintenance; documents; lifecycle | The Assets experience (section 10) | Asset Intelligence, absorbed under WP-50 and WP-51 |
| **Household** | Shared policies; foundational configuration; Household Roles, Function Permissions and the Room Posture vocabulary (DL-235 to DL-237); general household behaviour defaults that belong to no one Place or Person; Explainability retention duration, evidence collection scope and presentation preferences (DL-239) | Entire Home > Setup for BehavesWell Framework policies; Integration Settings only for foundational dependencies and platform extensions (PE-03, DL-211); native Home Assistant configuration stays in Home Assistant | `htbw.household` Household Settings; config entry |

**Placement boundaries:**
- No operational BehavesWell Framework configuration moves into Integration Settings.
- No platform-extension provisioning moves into the Core UI.

## 12. Implementation status

| Element | Status |
|---|---|
| Subject-first navigation (People, Places, Assets) | Implemented and Owner accepted (#226) |
| Room Setup cards (Room Interaction, Room Environment, and Devices & Capabilities with its vocabulary groups) | Implemented (#226; Slice 2 review pending, WP-15) |
| **Places Phase 1 (WP-19, DL-215, Issue #265):** Overview and Setup tabs with Overview the default; Room Status from existing data; read-only Room Interaction, Room Environment and Vocabulary summaries; Activity & Evidence column; two-column layout by panel width | Implemented in Core 0.5.0; **Owner accepted** on Core 0.6.0 at `f5d5d6d` (DL-220); WP-19 COMPLETED |
| Activity & Evidence events and their detail dialog | Setup and Room Posture changes from Core's own records are implemented in Core 0.25.0 (DL-278, WP-30B), **not accepted**. What each Save changed and the details popup are implemented in Core 0.26.0 (DL-279), **not accepted**. Device, occupancy and voice events and filters are **not implemented** |
| Room Status: Room Posture, occupancy, resolved People, Asset Intelligence health; Audio & Media; device scope | **Not implemented** (WP-19 Phase 2, deferred by DL-215). Room health shows *Not available yet*: Asset Intelligence exposes no Room-health interface to Core |
| Assets (WP-50, DL-322): the list by room, Overview and Setup, labels, three descriptions (DL-323), caretakers and their Activity & Evidence | Implemented in Core 0.59.0, **not accepted**. Limits and At Risk, care, documents, custody and migration are **not implemented** |
| Concierge helper inventory | Prepared (documentation only): [../reference-home/production-behavior-preservation/concierge-helper-inventory.md](../reference-home/production-behavior-preservation/concierge-helper-inventory.md). Nothing migrated |
| People Slice 3 (WP-20, Issue #267): the People list, Add Person through Home Assistant's own `person/create`, and a Person page in the Identity perspective with a read-only Voice Identity entry point (Person-specific steps shown only to that Person, L-6) | Implemented in Core 0.7.0; **superseded** in Core 0.8.0 by the row below |
| **People alignment (WP-20, DL-227, Issue #267):** People cards in the Places grid (picture or icon, name, setup status, device trackers; sign-in status for administrators); the Guest card and pages (readiness only); Person Overview and Setup tabs built from the Places pieces; the Add Person and Edit Person dialog with Allow login, through Home Assistant's own commands and authorization; no native Person deletion from Core and the approved Guest wording (DL-228, Core 0.8.1) | Implemented in Core 0.8.1; **Owner accepted** (DL-229) |
| **Framework-aligned section organization** (section 14, DL-239): collapsible Framework sections in Places and People Overview and Setup | **Not implemented**; a future UI standard applied as each owning capability is built |
| Room Postures (DL-236 to DL-238, WP-24): Room Posture vocabulary in Core Settings, *Use Room Postures* in Place Setup, the current posture in Room Status, restored at a restart and shared by a Merged Place | Implemented in Core 0.16.0; **not accepted**. Owner-observed defect on HA-DEV: in the Den no posture selection appears while the current posture is *Not established* (GAP-54, DL-239 clause 10), carried into the next authorized defect correction |
| People Overview and Setup, later sections: Person Setup, consent and enrollment, permissions, preferences, relationships, experience continuity, Person activity | **Not implemented**; each shows readiness only (WP-21 to WP-25, WP-62; section 13) |

## 13. Implementation dependencies and unresolved details (L)

**Dependencies:**

| Element | Depends on |
|---|---|
| Overview/Setup tabs and layout | A route and navigation change of the accepted shell (UX/IA §18; `routes.js`, `navigation.js`); DEC-15 overflow rule |
| Activity & Evidence | Core Explainability (WP-30B, WP-31, WP-32); Extended Explainability App (WP-30C, WP-30D); Operational Trust disclosure (WP-24); Native-First assessment of history sources (L-4); dialog approval (L-3) |
| Room Status | Room Posture and occupancy runtime sources; Identity (WP-23); Asset Intelligence absorption (WP-50, WP-51) |
| Room Environment | DEC-13 approved (DL-217); WP-12 COMPLETED: Owner runtime acceptance on Core 0.6.0 (DL-219); Secondary sources and Explicit Exclusion open |
| Audio & Media and Room defaults | Concierge helper inventory (section 9); Continuity and restoration (WP-62); a Room defaults contract (L-5) |
| People Overview and Setup | WP-20, WP-21, WP-22, WP-23, WP-24, WP-25, WP-62; viewer authorization (L-6) |
| Assets | WP-50, WP-51 |

**Unresolved details** (engineering recommendations only; none is decided here):

- **L-1:** *Resolved by DL-239: collapsible Framework sections, Concierge at the top and Foundation at
  the bottom (section 14).* How Framework responsibility appears inside Overview and Setup. Recommended: section grouping
  with a Framework tag, as today's *Foundation* perspective tag, rather than a second row of tabs.
  *WP-19 applies it to Places:* every Place Setup section is Foundation, so Setup carries one
  *Foundation · Layer 0* tag; the earlier `/foundation` link opens Setup.
- **L-2:** The exact two-column breakpoint in panel width. The Asset Intelligence reference stacks at
  1280 px of window width. *WP-19 uses a container query on the Overview itself: two columns from
  880 px of the Overview's own width, which excludes Home Assistant's sidebar; one column
  below.* The Owner's runtime check decides whether it stands.
- **L-3:** *Resolved for Activity & Evidence (DL-279): approved as the shared details popup.* Its use for
  Explainability is confirmed when that is built.
- **L-4:** Which native history interfaces (history, logbook) are supported for a custom panel, and how
  they are filtered by object and viewer.
- **L-5:** Where Room-specific defaults (posture default, volumes, music continuity) are stored and
  under which contract. This is a Room Configuration contract amendment within DEC-03.
- **L-6:** Who may view a Person's Overview, and which sections, before and after WP-24.
- **L-7:** Whether device-scoped BehavesWell defaults exist at all where Home Assistant has no native
  setting, and where they are edited.
- **L-8:** Requirement identifiers. This standard's obligations receive BW-REQ IDs when each
  implementing package writes its contract text. They are not minted from DL-214 through CAP-110,
  because CAP-110 carries feature-level Owner acceptance and would mark unbuilt UI as accepted.

## 14. Framework-aligned section organization (DL-239)

*Owner-approved 2026-12-28 as a future UI standard (DL-239). Implemented for Places and People Overview
and Setup in Core 0.18.0 under the Owner directive "FRAMEWORK-ALIGNED OBJECT UI CORRECTION"
(2026-12-28), as 14.9 records; not Owner accepted. Each section appears only when its owning capability
is built.*

**1. The Framework is the organizing model.** The BehavesWell Framework shown on the Core Home page
organizes Places Overview, Places Setup, People Overview and People Setup. Overview and Setup stay the
two primary tabs (section 2) and Activity & Evidence the right-hand column (section 5). No Framework
navigation tabs are added.

**2. Section order, top to bottom:**

| Order | Section | Icon and label |
|---|---|---|
| 1 | Concierge | Stage 6 |
| 2 | Continuity | Stage 5 |
| 3 | Stewardship | Stage 4 |
| 4 | Operational Trust | Stage 3 |
| 5 | Identity | Stage 2 |
| 6 | Truth | Stage 1 |
| 7 | Foundation | Layer 0 |

Each section uses the Framework icon, stage name and number already shown on the Core Home page (the
visual canon, `icons.js`); no second Framework vocabulary is created.

**3. Collapsible sections.**
- The icon and stage heading sit at the top of the section, with a +/- control beside the heading:
  plus expands, minus collapses, and the expanded or collapsed state is clear.
- The control is keyboard and screen-reader operable (a button with an accessible name and
  `aria-expanded`), uses Home Assistant Design System components and tokens, and needs no unsupported
  custom element where a native pattern exists (DL-172, DL-175).
- Expanding or collapsing never changes configuration and never discards unsaved changes (Unsaved
  Changes Protection, WP-19A).

**4. Places placement.**

| Section | Overview | Setup |
|---|---|---|
| Concierge | **Room Status**: the household's operational summary, which may summarize facts owned by other sections; a summary is never a second configuration mechanism | Concierge behaviour settings, when built (WP-60) |
| Continuity | The Room's music, announcement and duck volumes, applied to every speaker in it (DL-248), resume state and learned or retained values; each light's return-to brightness, learned stable brightness and restore state. Current, learned, configured default and historical values stay distinct (WP-62) | Their configured defaults (WP-62; L-5, L-7) |
| Stewardship | The solar-exposure state of configured covers, when built | Each cover's solar-exposure configuration: window orientation; azimuth lower and upper bounds; solar elevation lower and upper bounds; Factor in Weather and Factor in Room light level, each offered only where that capability is configured and available. Orientation may be captured with a phone compass where the device and its permissions support it, with a manual entry alternative; a phone heading is never treated as true north and the capture records its reference (DL-168). No capability, work package or release assignment yet (GAP-56) |
| Operational Trust | What the viewer may do in this Place, when built (WP-24) | Not Place-scoped: roles and permissions are set for the home (Entire Home > Setup) |
| Identity | Resolved People, where authorized (WP-23) | None |
| Truth | **Room Environment**: current readings and each signal's source and status | Environmental source selection stays as DL-62, DL-157 and DL-217 place it; Truth never holds a second selection |
| Foundation | **Room Interaction** and **Room Vocabulary** summaries | Room Interaction, Devices & Capabilities and Vocabulary: established once and referenced by every other section, which never recreates a device assignment |

The Reference Home's exposure notes are kept for the future solar-exposure work, without a model: the
southwest first-floor windows are shaded by an overhang, the southwest second-floor windows have
different exposure, and the northeast windows share exposure behaviour where the architecture permits.

**Chosen once, shown where it applies (DL-248).** A device or service chosen in Foundation appears in each
other section that applies to it once that section's capability is built. Setup is where the household
sets the rules; Overview is the operational plane, where current values are seen and an authorized Person
changes them. A furnace filter's change interval is in Setup and the countdown to the next change in
Overview, under Stewardship.

**5. People placement.** Home Assistant stays the native Person authority and BehavesWell the extended
Person configuration (DL-228).

| Section | Content |
|---|---|
| Concierge | The household-facing operational status of the Person |
| Continuity | Person preferences and experience continuity (WP-62) |
| Stewardship | Caretaker relationships and care responsibilities (DL-232 to DL-237) |
| Operational Trust | Consent, permissions, delegated access and privacy boundaries; for a configured mailbox, calendar or connected service, its required authorization, information access boundaries, delegated access, privacy scope, consent requirements and consequential-action restrictions (WP-24, WP-25). A configured resource never exposes private data by itself |
| Identity | Identity evidence and Voice Identity relationships; only implemented, authorized information, never a confidence or recognition the evidence does not hold, and never inferred from role or caretaker status (WP-22, WP-23) |
| Foundation | The Person's relationships and configured resource connections |

These are placement directions, not implementation authorization.

**6. Coverage and no premature UI.**
- Every BehavesWell-managed capability and setting has a governed Core UI path when it is built, so no
  BehavesWell setting requires the household to find and edit an undocumented helper.
- Each Production helper's purpose is represented under its Framework responsibility when its
  capability is built, never by recreating helpers one for one; native Home Assistant controls stay
  authoritative where they are (section 9).
- A section with nothing built is absent. No placeholder, inactive control or empty stage is shown to
  fill the Framework, and no capability is built early to fill one.

**7. Activity & Evidence** stays the supporting right-hand column and may present evidence from any
section. It is never a configuration path. Section 5's rules (viewer filtering, Person privacy,
retention, provenance, Unknown) are unchanged, and the event-detail dialog stays deferred (L-3).

**8. Acceptance.** The layout is implemented incrementally as each owning capability is built, and
accepted through the consolidated capability milestones; it creates no work package of its own.

**9. As built (Core 0.18.0).** One shared presentation (`frontend/framework-section.js`) draws each
section from the Home page's own definitions; nothing is restated. Content already built is placed as
follows; every card keeps its own form, Save and Cancel, and appears once.

| Page | Concierge | Stewardship | Operational Trust | Identity | Truth | Foundation |
|---|---|---|---|---|---|---|
| Place Overview | Room Status (with the current Room Posture) | | | | Room Environment | Room Interaction; Vocabulary |
| Place Setup | Room Postures participation | | | | Room Environment source selection | Merged Place name; Room Interaction; Devices & Capabilities |
| Person Overview | Person Status | Care and responsibility summary | | Identity & Evidence | | Home Assistant Person (device trackers) |
| Person Setup | | Care and responsibility (Role, Minor and Caretaker: one form with one protected Save, DL-234, so Role stays in it) | | Voice Identity and its consent | | Home Assistant Person |
| Guest Overview | | | Guest treatment (the Guest role) | Guest Status (the approved wording) | | |
| Guest Setup | | | Guest Configuration | | | |

The Person Setup and Permissions cards that only said "arrives in a later update" are removed (6). The
Place Setup tab no longer names Foundation as its one responsibility. Collapsed sections are remembered
only while the panel is open.

**10. Overview shows everything set up (DL-273, Core 0.22.0).** Each Setup card has a counterpart on Overview, or a
recorded reason it has none; `tests/frontend/overview.test.mjs` fails when a new card has neither. Overview only
shows; each card links to Setup to change it. Details follow To view (operational-trust contract): shown, or the
name marked Private. A calendar shows its events in the next seven days and the next one; other services show the
state Home Assistant gives, and mail what its integration reports.

| Page | Concierge | Stewardship | Operational Trust | Identity | Foundation |
|---|---|---|---|---|---|
| Place Overview | Room Status | | Confirm who is asking levels | | Vocabulary with current values |
| Person Overview | Person Status; Personal Concierge (that it is set up, never its text) | Role, Minor, Caretaker of, Caretaker | Confirm who is asking levels | Voice Identity; Trackers allowed; a consent note only when it needs attention | Personal devices and services with current details; Home Assistant Person |
| Guest Overview | Concierge | | Confirm who is asking levels | | |

**Entire Home Overview (Core 0.23.0):** Operational Trust, the Confirm who is asking levels (administrators);
Truth, today's energy, water and gas use from Home Assistant's own statistics; Foundation, shared devices and
services with current details, the AI source and the Room Postures. Roles, and Capability settings and permissions,
are rules with nothing current to show, so they stay in Setup; `tests/frontend/entire-home.test.mjs` fails when a
new Setup card has not been decided.

**11. Only what exists, in Setup's order, in columns (DL-276, Core 0.24.0).** An Overview's cards follow its Setup's
order. The Activity & Evidence column (section 5), Health and the Guest experience are not shown until each has
something to show, so an Overview is one column until then; the two-column layout returns with the first recorded
activity (WP-30B). What is set up is a table: Category, What you call it, Device or entity, Current value; an entry
with several devices has a line for each, and on a narrow panel each value is stacked under its entry and named.
Details somebody may not see are said across the last two columns. Room Environment shows what each reading is
called and its value; which device gives it is in Vocabulary and in Setup. Entire Home's Foundation order is AI
source, Room Postures, then the vocabulary.

**12. Activity & Evidence (DL-278, Core 0.25.0).** The column is back beside an Overview that has activity for this
viewer: two columns from 880 px of the Overview's own width, below the sections otherwise. Each item says what was
changed, when and by whom, newest first, from Core's own records; the older ones are folded. Items are text, not
controls: the detail dialog (L-3) and the filters are not built. *(Items open the details popup since 14.13.)*

**13. The shared details popup (DL-279, Core 0.26.0).** One component, `frontend/details-dialog.js`, shows the full story of
one record; no page builds its own. An Activity & Evidence item is a button that opens it. Its parts and their order are
the explanation standard in [../architecture/explainability.md](../architecture/explainability.md).

- **Look:** Home Assistant's adaptive dialog, in the theme's own colors: centered, 580 px, on a large screen; a sheet from the
  bottom, up to 90 % of the height, at 870 px wide or 500 px high and below. Before and after stack under 450 px.
- **Behavior:** a native `<dialog>` shown with `showModal()`. Focus moves to the title and returns to the item; Escape, the
  48 px close button and the page behind all close it. It changes nothing.
- **Deviation:** Home Assistant's `ha-adaptive-dialog` is for its own frontend and not supported for custom panels. Swiping
  the sheet away is not offered.
- **Not for:** short help (it stays in place, as on the capability cards), confirmations, forms, or one device's history,
  which is Home Assistant's own.

**Page names (DL-273).** The Core Home page this section refers to is the **Framework** page; Core Settings is
**Entire Home > Setup**.

## Related documents

- [ui-patterns.md](ui-patterns.md), the Home Assistant Design System authority and Places conventions
- [../architecture/htbw-framework-aligned-ux-and-information-architecture.md](../architecture/htbw-framework-aligned-ux-and-information-architecture.md)
- [../architecture/explainability.md](../architecture/explainability.md) (DL-130, DL-140)
- [../contracts/room-configuration-contract.md](../contracts/room-configuration-contract.md),
  [../contracts/room-interaction-contract.md](../contracts/room-interaction-contract.md),
  [../contracts/room-awareness-contract.md](../contracts/room-awareness-contract.md),
  [../contracts/occupancy-and-presence-contract.md](../contracts/occupancy-and-presence-contract.md),
  [../contracts/operational-trust-contract.md](../contracts/operational-trust-contract.md),
  [../contracts/person-identity-contract.md](../contracts/person-identity-contract.md),
  [../contracts/asset-intelligence-contract.md](../contracts/asset-intelligence-contract.md)
- [../governance/extension-lifecycle-checklist.md](../governance/extension-lifecycle-checklist.md)
- [../reference-home/production-behavior-preservation/production-behavior-inventory.md](../reference-home/production-behavior-preservation/production-behavior-inventory.md)
