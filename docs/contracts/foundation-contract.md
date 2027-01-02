# Foundation Contract

> **Document status: Canonical contract.**
> Responsibility: **Foundation**. Models: [../models/home.md](../models/home.md),
> [../models/room.md](../models/room.md), [../models/asset.md](../models/asset.md),
> [../models/person-and-identity.md](../models/person-and-identity.md),
> [../models/pet.md](../models/pet.md) (consolidated Pet model, Issue #144).
> Revised 2026-12-28 (DL-242): adds *Capability catalog from Home Assistant* and *Home and Person
> resources*.
> Revised 2026-12-19 (DL-191 to DL-196, Issue #226): adds *Foundation platform contracts*,
> incorporating the Owner-approved DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12.
> Revised 2026-12-20 (DL-195, Issue #226): *IF-11 base contract* adds the base IF-11 clauses DEC-10
> approved with the additions, which the 2026-12-19 revision had not carried; no other change.
> Revised 2026-12-21 (DL-203, PE-03): *Configuration placement* names where the household Voice
> Identity settings are held, and *Configuration surfaces (PE-03)* records the Owner-approved split
> between Home Assistant, the Core Integration UI and the Core UI; no other change.
> Revised 2026-12-22 (DL-211, WP-18): adds *Integration Settings and the Connected Storage Dependency
> Lock*; no other change.
> Revised 2026-12-22 (DL-212, WP-18 remediation, #264): that section adds that Connected Storage is
> configured only in its own section; no other change.
> Revised 2026-12-28 (DL-236): the htbw.household row names the Room Posture vocabulary and each
> Place's Room Posture participation; no other change.
> Revised 2026-12-28 (DL-237): the Person Setup, Caretaker relationships, Household roles and Function
> permissions rows, and a new Capability catalog row: one catalog, Refresh Capabilities, Guest as the
> default role, role-level caretaker eligibility; no other change.
> Revised 2026-12-28 (DL-238): the htbw.truth row notes the minimum portion built, Room Posture
> current state; no other change.
> Revised 2026-12-28 (DL-239): adds *Household settings, capability eligibility and permission
> changes*; no other change. Nothing in it is implemented.
> Revised 2026-12-28 (DL-240): adds *Capability availability, integration recovery and household
> guidance* and *Basic and Advanced Explainability, research and capacity*; no other change.
> Revised 2026-12-28 (DL-241): adds *Framework-aligned object presentation* and *Framework-aligned
> People presentation*, the testable obligations of the Core Object Experience Standard section 14;
> no other change.

---

## Owning responsibility

**Foundation — what exists, and how do we describe it?**

Foundation is the descriptive substrate of the framework. Every other responsibility depends on it.
Foundation depends on no other responsibility.

---

## What Foundation guarantees

- A stable, authoritative definition of Homes, Physical Rooms, Rooms, Merged Rooms, Assets, People,
  Pets, Services, Relationships, Capabilities, Experiences, and Facts as *object types*
- Stable identity for every object, surviving restart, reconfiguration, and platform upgrade
- Explicit participation, exposure, and authority scoping via
  [room-configuration-contract.md](room-configuration-contract.md)
- Deterministic vocabulary resolution via
  [contextual-vocabulary-contract.md](contextual-vocabulary-contract.md)
- Descriptive asset knowledge with provenance
- Relationships between objects, including caretaker-of, owner-of, serves-room, located-in, and
  External-Resource Association (subject: Home or Person, **DL-85**) — **Foundation holds the
  assignment directly** for both subjects, by the same pattern as `located-in`/`owner-of`: the
  **Home-scoped** assignment (**DL-115**) and the **Person-scoped** assignment (**DL-139**, resolving
  **OD-77**)
- The Communication **Category** axis: the closed, seven-value, content-domain enumeration
  (Stewardship, Security, Care, Environment, Experience, System, Safety), its canonical definitions,
  and assignment guidance (**DL-78**) — never the Category selected for an individual Communication,
  which the originating responsibility assigns. See [../models/communication.md](../models/communication.md).
- The canonical **non-life-safety acknowledgement record** — reusing **DL-56**'s consent-record shape
  for a Home-level governance-boundary acceptance (**DL-79**). Foundation holds the record; Identity
  owns the accepting actor's authentication; Operational Trust decides whether that actor holds
  Administrator authority. Foundation does not own the onboarding/commissioning surface that captures
  it, which remains **OD-85**'s own residual.

---

## What Foundation will never guarantee

- That a described object currently exists in the physical world
- That a described capability is currently available
- That a described condition is currently met
- That a person described is currently present
- That an obligation is currently satisfied

> **Foundation defines what a Fact *is*. Foundation does not decide what is factual now.**
> That is [truth-contract.md](truth-contract.md).

Any document asserting that Foundation owns truth is superseded by this contract.

### Declared location is not current location

Foundation owns the **`located-in` relationship** — the configured, durable statement of where
something belongs or is kept. **It is a definition, not an observation.**

| | Declared Location | Current Location |
|---|---|---|
| Owner | **Foundation**, as `located-in` | **Truth**, as a Location Fact |
| Carries confidence, provenance, freshness | No | **Yes** |
| Answers | *Where does this belong?* | *Where is it now?* |
| When unrecorded | `unknown` — *"an asset with no known location"* | Truth publishes `unknown`; **never defaults to a Room** |

A declared location may be **evidence** toward a Location Fact where a household governs it that way.
**It is never itself the Fact**, and a contradicting observation never rewrites it. See
[truth-contract.md](truth-contract.md).

---

## What consumers may rely upon

| Consumer | May rely upon |
|---|---|
| Stewardship | Asset identity, environmental limits as declared properties, relationships, caretaker relationship definitions |
| Identity | Person definitions, roles, relationships, consent records |
| Truth | Object identity, the eligible-evidence set declared by Room Configuration, capability descriptions |
| Continuity | Person, Room, and Experience definitions; configured experience endpoints |
| Operational Trust | Person roles, Room definitions, relationships, asset risk classification inputs |
| Concierge | Room Context, resolved vocabulary, exposed capability sets |

Foundation holds the **consent record** as a Person attribute. It does not own the consent lifecycle
(Identity) or consent policy and enforcement (Operational Trust). Foundation defines the
**caretaker-of relationship**; the **caretaker assignment** itself is owned by Stewardship.

---

## What consumers must never assume

- That existence implies participation
- That participation implies exposure
- That exposure implies authority
- That a Home Assistant Device, Entity, Area, or `person` is the same object as an HTBW Asset, Room,
  or Person
- That a vocabulary term renames or replaces an authoritative asset name
- That an absent relationship means no relationship exists
- That Foundation can confirm current state

---

## Uncertainty and unknown representation

Foundation represents:

| State | Meaning |
|---|---|
| `defined` | The object exists in the household model |
| `undefined` | No such object is defined |
| `unknown` | A property is not recorded — for example, an asset with no known location |
| `unresolved_anchor` | A backing platform object referenced by this definition no longer resolves |

`unknown` is never rendered as a default value.

---

## Failure and degradation behavior

| Condition | Behavior |
|---|---|
| A backing Home Assistant object disappears | Report `unresolved_anchor`; retain the HTBW object and its knowledge |
| Connected storage is unreachable | Report documentation as unavailable; never report it as absent |
| Configuration is incomplete | Report the gap explicitly; never infer the missing configuration |
| Two definitions collide | Surface for household resolution; never auto-merge |
| Definitions cannot be loaded | Fail closed — downstream responsibilities must treat scope as unknown, not as unrestricted |

---

## Privacy constraints

Foundation holds identity-adjacent and value-revealing data: people, relationships, consent records,
asset value, and documentation. Visibility is governed by
[operational-trust-contract.md](operational-trust-contract.md), not by Foundation.

Foundation must never expose biometric internals. Identity evidence associations are references, not
payloads.

---

## Explainability contributions

Foundation supplies to every Decision Trace:

- Room Context and how it was resolved
- Vocabulary resolution and its mapping source
- Authoritative object names used in the human-readable explanation
- Configuration provenance for participation, exposure, and authority scoping

---

## Foundation platform contracts (Owner-approved 2026-12-19)

The sections below incorporate the Owner-approved Foundation decisions DEC-03, DEC-04, DEC-08, DEC-09,
DEC-10 and DEC-12 (**DL-191** to **DL-196**, Issue #226) and the approved Configuration Recovery
Foundation (DEC-05, **DL-190**). They govern how BehavesWell Core persists, keeps consistent, recovers,
removes and explains what Foundation describes, and the interfaces it offers. Design detail and
rationale: [foundation-decision-package.md](../blueprint/foundation-decision-package.md) and
[foundation-architecture.md](../blueprint/foundation-architecture.md). **Architectural approval is not
runtime acceptance:** nothing here is implemented until its work package is authorized, verified and
accepted by the Owner.

---

## Configuration persistence and consistency (DEC-03, DL-191)

### Configuration placement

- BehavesWell Core has **one household config entry without subentries**; it holds only installation
  and provider-connection settings and one initialization marker per Store.
- Household configuration is held in the `htbw.household` Store, with a **private Person partition**.
- Authority is held in the `htbw.trust` Store.
- Recovery evidence is held in `htbw.merged_place_recovery`, whose key is kept and whose schema is
  versioned forward.
- Store placement is a Native-First assessment using Home Assistant's supported Store helper; it is not
  a DL-175 deviation.
- Every Store uses atomic writes, a schema version with a migrate function and a generation counter, and
  has an initialization marker in the config entry.

| Store | Owner | Holds | Boundary | Privacy | Recovery | Removal |
|---|---|---|---|---|---|---|
| Household config entry | FR-02 | Installation settings, provider-connection settings (Connected Storage root, Voice Evidence App connection, IF-11 pairing in Release 2.0) and one initialization marker per Store. Household settings chosen at installation pass through it only until htbw.household first holds them (DL-203). | Native lifecycle object; every update rewrites core.config_entries and fires the update listener, so it holds only rarely changed settings. | Home Assistant core file | Not by Core (Home Assistant backup) | Deleted by Home Assistant |
| htbw.household | FR-02 (partitions FR-03, FR-04) | Household settings (Voice Identity household enablement, the enrollment-recording retention policy, and the household enablement of other Specialized App capabilities; DL-203), Home identity, Places, Merged Places, vocabulary, commissioning state, Room Interaction, environmental authority, Delivery Surface declarations, the household Room Posture vocabulary and each Place's Room Posture participation (DL-236; the current Posture is operational state, never stored here), and the Person partition: Person Setup, preferences, messaging preferences, Person Environmental Requirements and the voice subject association (identity association, not authorization). A generation counter and the pending-operations list. | All configuration the household commissions and recovery may restore. One file means one commit for any configuration change, including the Person-to-Place and Person-to-surface references. | private=True (contains Person data) | Yes: every record kind (DEC-05) | Deleted (RM-1) |
| htbw.trust | FR-08 | Consent, grants and roles beyond native admin, General Questions authorization, external-resource authorizations, voice authorization, delegated access, private-delivery and escalation policy, Preservation Holds. Governed record with history (DL-92). | Authority that recovery must never restore, that must be audited with history, and whose failure must fail closed without stopping home control. | private=True | Never | Deleted at Core removal (RM-4, Owner direction) |
| htbw.merged_place_recovery (key unchanged) | FR-14 | Recovery evidence for every recoverable configuration record, the household generation it reflects, open recovery cases and the bounded event history (M-3). | DL-179 M-2 forbids evidence inside what it protects; the evidence must survive loss of htbw.household. The OWNER ACCEPTED key is kept and its schema is versioned forward rather than replaced. | private=True (now holds Person snapshots) | Is the recovery source | Deleted (RM-2) |
| htbw.truth, htbw.identity, htbw.stewardship, htbw.communication | FR-05, FR-07, FR-06/FR-13, FR-09 | Governed operational records with history (DL-92), unchanged by this resolution. htbw.truth is built in its minimum portion only: each Physical Place's current Room Posture with its history (DL-238). | Operational state, not configuration; one Store per owning responsibility. | private=True where Person data is held | Never (records, not configuration) | Deleted at Core removal; explanatory content already in Explainability (RM-5) |
| Explainability repository (optional App) and Core outbox (Mode B) | FR-11, FR-15 | Explainability Records in the optional App's SQLite repository on its local storage; undelivered records in Core's bounded outbox while the App is enabled; protected by native Home Assistant backup (DEC-09). Without the App no Explainability repository exists. | Evidence memory, not configuration: different engine, write pattern, process, backup lifecycle and failure domain. | App storage (/data); outbox file in the configuration directory | Never restored as configuration or authorization; gaps recorded (DL-129 cl. 11) | Outbox: RM-5; repository: the App's lifecycle (RM-5); backups: Home Assistant (RM-6) |
| Native registries | Home Assistant | Areas, Floors, Persons, Users, devices, entities, labels. | Core references native objects by identifier and never copies them. | Home Assistant | Never by Core | Never removed by Core except Core's own devices, entities and labels |

### Configuration surfaces (PE-03, DL-203)

Owner-approved 2026-12-21. Home Assistant makes native capabilities available; the BehavesWell Core
Integration UI provisions BehavesWell platform extensions and foundational dependencies; the
BehavesWell Core UI applies the BehavesWell Framework. These are distinct responsibilities.

- Home Assistant discovers, connects, configures and manages native integrations, devices, entities and
  services. BehavesWell consumes eligible native capabilities through supported interfaces and never
  duplicates an integration or device-management system.
- Availability through Home Assistant does not authorize a Person to use a capability through
  BehavesWell.
- The Core Integration UI (the household config entry and its native options flow) is the
  commissioning and lifecycle surface for platform extensions and foundational dependencies:
  installation, compatibility, household enablement, foundational configuration, connection and
  provisioning, dependencies, health and readiness, governed enablement and disablement, removal and
  recovery. It is never a catalog of every installed Home Assistant integration.
- An installed extension is not automatically enabled, and an enabled extension is not automatically
  operationally ready.
- An extension is eligible only through a governed contract (the Specialized App Standard) that defines
  its identity, purpose, dependencies, installation and discovery, enablement, configuration, readiness
  and health, authorization boundaries, data ownership, removal and recovery, and the interfaces it
  exposes to Core. Arbitrary installed software is never trusted dynamically.
- The Core UI applies the BehavesWell Framework: Places and Rooms, equipment relationships, People and
  their associations, capability use, Person preferences, Person-specific permissions, operational
  configuration, behaviours, evidence use, intended outcomes and the presentation of results. It never
  installs or provisions an external App and never bypasses Foundation configuration or authorization.
- Person-specific authorization is expressed by Person, capability class, specific resource, permitted
  action and relevant context where applicable. Grants are held in `htbw.trust` and enforced at the
  data and action boundaries, never only by hiding interface elements. They govern BehavesWell-mediated
  access and never override Home Assistant or vendor-native authorization.
- The configuration surface does not determine where a setting is held. The Household Settings
  (External Storage Path, Voice Identity household enablement, enrollment-recording retention, Voice
  Evidence App provisioning, and Specialized App enablement and configuration) are managed through the
  native options flow. The External Storage Path and the Voice Evidence App connection are held in the
  household config entry; Voice Identity household enablement and the enrollment-recording retention
  policy are held in `htbw.household`. Person-level consent to retain recordings remains an
  identity-evidence authorization in `htbw.trust`.
- A save that changes settings held in both places commits `htbw.household` first, with one verified
  write, and then the entry (CR-2, CR-8). A refused or unverified household write changes neither.
  Disabling a capability completes its governed removal before either is written.

### Household settings, capability eligibility and permission changes (DL-239)

Owner-approved 2026-12-28. It records direction for the packages that implement it; nothing here is
implemented yet, and it changes no Store.

- Entire Home > Setup holds the household-wide BehavesWell choices: Household Roles, Function Permissions,
  the Room Posture vocabulary, general household behaviour defaults that belong to no one Place or
  Person, and the household's Explainability retention duration, evidence collection scope and
  presentation preferences. Room vocabulary stays in Place Setup, Person configuration in Person Setup,
  Asset configuration in Asset Setup, technical provisioning in Integration Settings, and native Home
  Assistant configuration in Home Assistant.
- The household-facing Explainability settings cover retention days, included event categories,
  evidence collection scope, manual interaction events, whether Person attribution is attempted for a
  physical interaction where evidence supports it, and presentation preferences. Permitting attribution
  never establishes that a Person was identified, and Unknown stays a valid result. The retention model
  of DL-137 (household default with Room override) is unchanged.
- Capability availability and authorization stay separate: Home Assistant exposes configured
  capabilities, the shared catalog lists them with the approved BehavesWell extensions, Place Setup
  associates actual resources with a Place, Core Settings assigns the roles that may View or Take Action,
  Person Setup assigns a Person's role, and Trust evaluates the whole request. A role permission never
  makes a capability available in a Place, a configured capability never authorizes a Person, and no
  role assignment is Place-specific.
- Person Setup offers Person-specific configuration of a capability only when the Person's role
  permits that capability. That eligibility never authorizes access to a specific Person-private
  resource, which keeps its own consent and Trust checks.
- A change that removes authorization for an already configured capability, whether a Person's role
  change or a Function Permissions change, is committed only after BehavesWell has identified the
  People and configured capabilities affected, explained the consequences and received the
  administrator's explicit confirmation. It then follows the approved deactivation lifecycle, keeps
  historical evidence and never silently deletes a Person-private resource.
- AI Tasks, AI Conversation and AI Evaluation are provider-independent capability identities, available
  only when Home Assistant exposes the corresponding configured capability; a provider is never a
  capability identity. The General Reasoning authorization hierarchy (DL-93) is unchanged and is never
  bypassed by a role permission.

### Capability availability, integration recovery and household guidance (DL-240)

Owner-approved 2026-12-28. It uses the shared capability catalog (DL-237), the approved Stores, Repairs
and the recovery contracts, and adds no monitoring subsystem and no Store. DL-240 makes General
Reasoning Person-scoped; see the Concierge contract, *Knowledge Concierge (DL-240)*.

- A function is shown as available only while Home Assistant exposes a configured, usable capability
  for it. The order is fixed: Home Assistant exposes the capability; Foundation recognizes it in the
  shared catalog; Place or Person Setup establishes participation; Core Settings establishes the roles
  permitted; Operational Trust evaluates each command; the Framework responsibilities govern behaviour.
  An installed integration is never proof that every function it could offer is configured, and no
  capability identity names a vendor.
- A function that becomes available is permitted to no role until the household chooses one.
- Household configuration is durable intent; integration availability is current operational state.
  When an integration is removed or becomes unavailable, its functions stop executing while household
  configuration, role permissions, Person and Place bindings and Concierge Persona settings are kept
  unchanged, and Repairs explains the missing dependency.
- When the integration returns, BehavesWell recognizes the restored capabilities and reconciles them
  against the kept configuration: a binding is restored only where the resource's identity is
  verified, a different resource is never silently substituted, the household confirms where no
  reliable match exists, and the Repairs issue clears only after recovery is verified.
- Every Repairs issue says what is not working, why, which household functions are affected, what
  action restores them, and how recovery is established, with technical detail available on request;
  an unverified recovery is never presented as successful.
- Someone who may see a state but not change it is told why no change is offered (for example, their
  role is not permitted to control the function, or its records cannot be saved now); the explanation
  grants nothing.
- Every function in the Function Permissions matrix has accessible contextual help, opened by keyboard
  or pointer and never by hover alone, saying what the function does, when it is available, what Can
  View and Can Control permit and do not authorize, its current configuration and where it is changed.
  Help shows only actual configuration, never illustrative values, and never restricted information.
- Household-defined configuration is seeded, explained, customizable and preserved: repository-approved
  seed values are offered instead of empty forms, labels change without changing stable identifiers,
  an upgrade never overwrites a household customization, and editable household values are shown apart
  from read-only architectural and security rules. A seeded Room Posture vocabulary never establishes
  an operational posture.
- A saved Role or Function Permissions change applies to every authorization evaluated after it is
  saved; there is no separate emergency revocation, and no session or cached authorization outlives a
  saved change. Identity continuity is separate and follows the Identity expiration contract.

### Capability catalog from Home Assistant (DL-242)

Owner-approved 2026-12-28 (DL-242). It narrows DL-237 clause 1 (the catalog was a fixed list) and keeps
every other DL-237 and DL-240 rule: a saved choice is changed only by an administrator, an
unavailable one is kept but ineffective, and Operational Trust evaluates every request.

- The capability catalog lists every household capability the installed Home Assistant integrations
  provide, with no category limit. The capabilities BehavesWell describes (lighting, temperature, mail,
  AI Conversation and others) keep their names and rules; every other enabled, visible, primary entity
  is a derived capability named by Home Assistant's own classification: its entity domain, and for a
  sensor or binary sensor its device class, or the domain alone when it has none. A derived capability
  is shown under Home Assistant's own name for it.
- Only Home Assistant's own machinery is left out: automations, scripts, People, zones, updates, device
  trackers, and the entities of the Backup and Supervisor integrations and of BehavesWell itself. A
  button, number, select or text entity on a device that already provides a capability is part of that
  device's capability, not a capability of its own.
- Whether a capability can be viewed and operated comes from Home Assistant: a derived capability can
  be viewed, and operated only where its domain offers an action that is not only a query. No vendor
  names a capability: AI Conversation, AI Tasks, Speech-to-text and Text-to-speech are the same whatever
  provider Home Assistant has, and a second AI Task entity (such as an evaluation task) is part of AI
  Tasks.
- Each capability has a scope. A Person capability follows the Person and is set up for a Person: mail,
  calendars, to-do lists, news, AI Conversation, AI Tasks and phone notifications. A Home capability
  (weather, DL-243) serves the whole household and is set up in Entire Home > Setup. A Place
  capability lives in a Room and is offered by Room Vocabulary: devices, sensors, scenes, speech and
  Asset readings. A derived capability belongs wherever the entities providing it do, which may be more
  than one of these, by the placement rules below (DL-246).
- A Room's saved vocabulary group whose capability is no longer a Room capability is kept, shown as no
  longer used by the Room, and removed only by the household.
- Entire Home > Setup presents these as *Capability settings and permissions*, one alphabetical list by shown name,
  a card for each capability with its Can view and Can control roles.
- A device the household has put in a Home Assistant Area belongs to that Room, whatever its category: a
  printer in an Office or a rack in a Data Closet stays there.
- For anything not in an Area, BehavesWell suggests a Room, a Person or the Home from the category Home
  Assistant gives the integration, as DL-246 maps them.
- An administrator can change where an integration's capabilities belong. Changing it grants nothing and
  removes no permission.
- The change is made in Capability settings and permissions, beside the capability's name: Home, Person, Room or
  Ignore, starting from the place BehavesWell suggests, which can be chosen again. It applies to the
  capability as a whole, devices in an Area included (DL-247).
- A capability with no saved permission starts, when an administrator accepts it (DL-272), with the Household role
  permitted to view and control it, except that locks, alarm control panels and door access start with view only. No
  other role, Guest included, starts with anything (DL-251).
- A starting permission is saved with its evidence, is shown to the administrator before it is saved, and is
  changed like any other. A saved permission, one with no role included, is never replaced by a start
  (DL-251).
- The places a capability can belong to must be named Entire Home, Place, Person and Ignore (DL-273).
- A change that takes access away must be reported only where the capability is set up or in use for the Home, a
  Place or a Person, and must name where (DL-273).
- Giving a capability to another part of the home while it is set up elsewhere must name every such place and
  change nothing until that is confirmed; confirmed, those entries and their Confirm who is asking levels must be
  removed, and nothing may be added to or shared with its new owner (DL-276).
- A capability not offered to the Home because every source is a Person's own must say whose, to administrators
  only (DL-276).
- An entry whose capability is ignored or no longer belongs there must be shown in Setup as not used, with
  Delete, and must not be usable (DL-276).
- An ignored capability is offered to no Room, Person or Home and permits nothing. Its permissions are kept
  and count again when it is no longer ignored, and ignoring one that takes access from somebody is
  confirmed first (DL-247, DL-239).
- The catalog must be kept current with Home Assistant automatically, without anyone choosing Refresh
  Capabilities (DL-272).
- A capability BehavesWell adds must be marked New, offered to no Room, Person or Home and permit nothing,
  until an administrator chooses where it belongs or accepts BehavesWell's suggestion (DL-272).
- An administrator must be able to accept every new capability's suggestion at once, which must save only the
  capabilities they were shown (DL-272).
- While authorization is under restore review, no starting permission may be saved (DL-272).
- Something set up where its capability no longer belongs must be kept, must not be shown there, and must be
  named on that capability's card in Entire Home > Setup (DL-272).
- Each capability's card must name the integration that provides it (DL-272).
- A Person's preferred voice must be chosen only from the voices of the Home's AI source (DL-272).
- An integration with no Home Assistant category is placed by the type of device or service it provides,
  and an online service BehavesWell does not recognize starts under the Home.

### Home and Person resources (DL-242)

Owner-approved 2026-12-28 (DL-242), building on DL-84, DL-85, DL-115 and DL-139. No Store is added: Home
bindings are household configuration in `htbw.household`; a Person's connections are access-granting
records in `htbw.trust`, as the People boundary (DEC-08, DL-193) requires. (Corrected 2026-12-28: this
paragraph first placed them in the Person partition, against that boundary; nothing was built that way.)

- Entire Home > Setup defines the Home's own mailbox and calendar, independent of any Room and of any Person.
  The Guest profile is not their owner and no Guest Person is created (DL-228).
- Who may view or act on the Home's mailbox and calendar is decided by Capability permissions for Mail
  and Calendar, role by role; nothing is granted by defining them.
- A Person's own mailbox and calendar are connected in that Person's Setup, offered only where the
  Person's role may use the capability, and stay private to that Person, their caretakers and administrators
  unless shared through a delegated grant (DL-244, DL-262).
- Only the Person, signed in to their own Home Assistant account, their caretaker (DL-262) or an
  administrator (DL-244) connects, disconnects or sees their own calendars, lists and mailboxes; anyone else is not told whether any is
  connected (DL-139).
- Only what the Home Assistant account making the choice may already read is offered to connect. A Person
  with a caretaker connects and disconnects nothing alone (DL-264); their
  caretaker (DL-262) or an administrator may connect for them, and for a Person without a Home Assistant account (DL-244).
- A Person's own devices and services of every Person capability are set up in one pattern, the one Room
  vocabulary uses: the category, what it is called, then the entities that belong, with Labels as a filter
  (DL-247).
- Only an administrator must be able to change a Person's Role or Minor designation, or remove their
  BehavesWell Setup (DL-262).
- A Person signed in as themselves must be able to change everything else on their own page: their caretakers,
  Personal Concierge, own devices and services their role permits, and how sure to be who asks for each (DL-262).
- A caretaker with standing and a current grant must be able to see and change the same for the Person they
  care for, and never add to their own permissions (DL-262).
- While a Person has a caretaker, their page must be changed only by the caretaker or an
  administrator (DL-262, DL-264).
- A Minor without a caretaker must be able to change their own page, except their Role, Minor, caretakers and
  the instructions their Personal Concierge is given because they are a Minor (DL-264).
- Disconnecting, or deleting the Person in Home Assistant, ends the connection and keeps its history; it
  changes nothing at the provider and never claims to.
- A binding names Home Assistant's own entity by its stable identifier; when the entity is missing it is
  kept and shown unavailable, never replaced by another (DL-240 clause 2).

### Home resources and the Home's AI source (DL-243)

Owner-approved 2026-12-28 (DL-243), extending *Home and Person resources*. No Store is added: the
bindings are household configuration in `htbw.household`.

- Core Settings holds the Home's resources, each optional: its weather; outdoor conditions from
  internet services (air quality, pollen, daylight); household calendars; shared to-do and shopping
  lists; its mailbox; and its AI source. Calendars, lists and outdoor conditions may name more than
  one.
- Whatever belongs to the Home is set up in Entire Home > Setup in the pattern Room vocabulary uses: the
  category, what the household calls it, then the entities that belong, with Labels as a filter; the AI
  source stays a single choice of provider (DL-247).
- Only what Home Assistant has is offered. An outdoor sensor on a physical device is not offered as a
  Home resource: it stays a device of its Place, unless it is in no Area and Home Assistant's category for
  it belongs to the Home (DL-246), or the household gave its capability to the Home (DL-247).
- A calendar, list or mailbox belongs to the Home or to one Person, never to both, so a private one is
  never opened to a role by being named twice.
- Choosing a Home resource grants nothing: Capability permissions decide, role by role and the Guest
  role included, who may view or act on it.
- The home's location, time zone, units and whether anyone is home are read from Home Assistant and
  never stored a second time.
- The AI source is one configured Home Assistant provider that supports conversation agents. When it is
  unavailable it is kept and shown unavailable, and no other provider is used in its place.
- Household energy, water and gas use is a Home capability that can only be viewed. It uses the meters
  the household chose for Home Assistant's Energy dashboard and never asks for them a second time; when
  the dashboard is not set up, BehavesWell says so.
- Meters of every kind, whether electricity, solar, battery, gas, water or a kind Home Assistant adds
  later, are only ever read: BehavesWell never operates, changes or copies them, and if the dashboard's
  choices cannot be read, household energy is unavailable and nothing else is affected (DL-252).

### Framework-aligned object presentation (DL-239, DL-241)

Owner-approved 2026-12-28 (DL-239); built in Core 0.18.0 and Owner accepted on HA-DEV (DL-241). The
detailed layout is the Core Object Experience Standard, section 14; these are its testable
obligations. Presentation only: no Store, no configuration authority and no navigation tab.

- A Place's or Person's Overview and Setup organize their content into Framework sections, ordered top
  to bottom Concierge (Stage 6), Continuity (Stage 5), Stewardship (Stage 4), Operational Trust (Stage
  3), Identity (Stage 2), Truth (Stage 1) and Foundation (Layer 0). Overview and Setup stay the two
  tabs, and no Framework section is a tab.
- Each section's heading shows the Framework icon, stage name, stage number or Layer 0, governing
  question and description taken from the same definitions as the Core Home page, word for word, with
  no second set of Framework definitions.
- On a Place, Room Status with the current Room Posture and the Room Postures setting are in Concierge;
  Room Environment and its sources are in Truth; Room Interaction, vocabulary, Devices & Capabilities
  and a Merged Place's name are in Foundation. Each setting appears in one section only, and its Store
  and configuration owner are unchanged.
- Foundation's question in Core must be "What Devices and Native Capabilities Are Provided by Home Assistant?" on
  every page (DL-273).
- A section whose responsibility has nothing built is not shown, and no placeholder stands in for it.
- Each section has a +/- control that a keyboard, a pointer, touch and a screen reader operate; it
  states whether the section is expanded, names the content it controls, and keeps the heading visible
  while collapsed. Collapsing or expanding changes no configuration, saves and cancels nothing,
  navigates nowhere and keeps unsaved edits.
- Activity & Evidence stays the supporting column beside the sections, never inside one.
- An Overview must show only what exists: a row or column for something not built, Activity & Evidence included,
  must stay out until it has something to show (DL-276).

### Framework-aligned People presentation (DL-239, DL-241)

Owner-approved 2026-12-28 (DL-239); built in Core 0.18.0 and Owner accepted on HA-DEV (DL-241).

- On a Person, Person Status is in Concierge; care and responsibility (Role, Minor and Caretaker) is in
  Stewardship; Identity & Evidence and Voice Identity with its consent are in Identity; the native Home
  Assistant Person and its device trackers are in Foundation. On the Guest profile, its treatment and
  configuration are in Operational Trust and Guest Status in Identity. Existing People configuration,
  its Save and Cancel, and native Person ownership are unchanged.

### Rules in Setup, current values in Overview

Owner-approved 2026-12-29 (DL-248). Built: how sure to be who asks (WP-24, DL-259). Not built: the rest
arrives with the capability that owns it.

- A device or service is chosen once, in Foundation, for a Place, a Person or the Home. Every other
  Framework section that applies to it refers to that choice, shows its own settings and values for it,
  and never asks for the device or service again; renaming it loses none of them.
- Setup holds the rules and Overview shows the current values, which an authorized Person can change
  there. A change made by voice or in Home Assistant shows as the same value.
- Everything set up on a Setup page must also appear on that page's Overview, with its current value or details
  where there is one, and nothing that is not set up may appear there (DL-273).
- Core's primary navigation must be Framework, People, Places, Assets, Entire Home, Review & Readiness and Help / About,
  in that order, opening on Framework, and a link to the former Settings must open Entire Home > Setup, which is
  what *Core Settings* means where this contract still says it (DL-273).
- Entire Home must have an Overview for everybody and a Setup for administrators only (DL-273).
- Entire Home's Overview must show the home's devices and services, its energy, water and gas use so far today, its
  AI source and its Room Postures, each only when set up; use must come from Home Assistant's own statistics (DL-273).
- Text people read must use "household" only for the people who live in the home and the role they start with, and
  "the home" for the place, its settings, devices and data (DL-273).
- Details shown on an Overview must be read from Home Assistant as the signed-in user and never stored; a mail
  count must be labelled as what the integration reports (DL-273).
- A Person's Overview must name the People they are a caretaker of and their own caretakers (DL-273).
- An Overview must show its cards in the order its Setup has them (DL-276).
- What a Place, a Person or the Home has set up must be shown with its category, what the household calls it, each
  device or entity, and that one's current value (DL-276).
- Room Environment on a Place's Overview must show each reading by what the household calls it and its value, and
  the category's own name where the household gave none or it can't be told which (DL-276).
- Room Environment on a Place's Overview must show the presence and motion sensors in the Place's vocabulary, with the
  viewer's own permission to see them (DL-281).
- Room Environment on a Place's Overview must show the Bluetooth proxies Home Assistant has in the Place and whether
  each is listening, for people to see only (DL-281).
- Room Environment on a Place's Overview must show who is probably there now, with the level, each allowed device's
  reported Room and the integration that reports it, and must name a Person only to whoever may see their trackers (DL-281).
- A reading must be shown with Home Assistant's own rounding and unit wherever BehavesWell shows it (DL-277).
- Energy that isn't turned on in Home Assistant must be said so, apart from having no meters and from a failure
  to read them (DL-277).
- A device tracker that can't be used to help recognize a Person must never be called available (DL-277).
- Each protected service a Person, Guest, a Room or the Home has set up, such as a mailbox or calendar, shows
  in Operational Trust the security level it requires, starting where BehavesWell suggests, and an administrator
  can change it; a Person's own also by whoever may change their page (DL-262).

### Integration Settings and the Connected Storage Dependency Lock (DL-211)

Owner-approved 2026-12-22 (DL-211). This extends *Configuration surfaces* for the Core Integration UI.
It supersedes the guided combined clear accepted at WP-13 IC-2 (DL-202), in which clearing External
Storage while Voice Identity was on started Voice Identity's removal; the Voice Identity deletion
lifecycle itself (identity-contract.md, Contract D, household scope) is unchanged.

- Integration Settings are a native options-flow menu of focused sections, in this order:
  foundational dependencies (Connected Storage), then BehavesWell platform extensions, each with its
  own section. They use no custom frontend and no private Home Assistant interface, present no other
  installed integration, and expose no control for an extension whose contract is not approved.
- Connected Storage is presented as a foundational dependency, not an App. Its section explains what
  it provides, how the household selects it, the Share-usage storage and Home Assistant authorization
  it needs, its availability and health, which extensions use it (distinguishing available from
  approved but not built, and never presenting future functionality as available), what changing or
  clearing it does and which extensions that affects, and why it may be locked.
- A newly selected Connected Storage path is saved even before Home Assistant authorizes it; Repairs
  guides the one-time authorization, and no other path is substituted (#211).
- Connected Storage is configured only in its own section (DL-212): selecting, changing and clearing
  the location happen nowhere else. An extension section consumes the configured location: it shows
  the location and its health read-only, never offers a storage field in any state, and, when the
  extension needs storage that is not configured or not available, explains that and directs the
  household to Connected Storage. Storage is selected first and the extension is enabled afterwards;
  no save selects storage and enables an extension together.
- Connected Storage Dependency Lock: the selected location cannot be changed, replaced or cleared
  while any governed extension that depends on it is enabled, is being turned off, has incomplete
  cleanup, or has a state Core cannot establish. An installed extension that is not enabled does not
  block.
- While the location is locked, its section keeps the location visible, offers no edit, names every
  blocking extension with its actual state, and routes to each blocking extension's own section. The
  location becomes editable only when every blocker has cleared.
- Core re-evaluates the lock whenever a storage change is submitted. A blocked change is rejected
  with a specific explanation, nothing is reported as saved, the saved location is kept, and no other
  location is substituted.
- No automatic cascade: each dependent extension is turned off individually through its own approved
  disablement lifecycle, and changing or clearing Connected Storage never turns off an extension or
  deletes its data. Changing the location never deletes unrelated household files.
- The storage dependencies form a governed inventory in Core. Each entry declares the extension's
  identifier, its storage use, its enablement and cleanup state, whether it currently blocks, its
  disablement lifecycle and its recovery. Only extensions with an approved contract are declared;
  installed integrations are never trusted dynamically, and the inventory is no new storage authority.
- When a storage dependency is added or changed, its contract, the inventory, the Connected Storage
  household text, dependency validation, cleanup, tests, documentation and requirement traceability
  change together, and the change is verified on HA-DEV.
- Each platform extension section presents the extension's purpose, what it adds to Core, the
  required App, its installation, compatibility, availability and health, its Core access control,
  dependencies, storage implications, retention, disablement consequences, and repairs and recovery,
  and distinguishes installed, available, enabled for Core and ready for use.
- The Core access control authorizes Core to use an installed extension only. It does not install,
  start or configure the App, override the App's own policies, or grant any Person access. It is
  offered only while the App is installed, compatible and available, or while the extension is
  already enabled so that it can be turned off.
- No extension section offers an operational control before the extension's lifecycle checklist
  decisions ([../governance/extension-lifecycle-checklist.md](../governance/extension-lifecycle-checklist.md))
  are resolved and approved.

### Cross-store consistency (CR-1 to CR-9)

| Rule | Name | Contract |
|---|---|---|
| CR-1 | One owner per fact | Each fact lives in exactly one Store; others hold stable identifiers, never copies. Recovery evidence is a copy marked as evidence and is never read as authority. |
| CR-2 | One commit point | A household operation commits with one verified write to its owning Store. Nothing is reported done before that write. |
| CR-3 | Evidence, authority, cleanup | Evidence protecting a destructive change exists before the commit (P-09 M-2 keeps it current after every commit); writes to other Stores follow the commit and are idempotent. |
| CR-4 | Pending follow-ups travel with the commit | A commit that needs follow-up writes lists them in pending_operations inside the same write; each follow-up removes its entry once verified; startup and reload resume the list. |
| CR-5 | References are checked when read | A reference to a missing record or native object is treated as absent, fails closed for authorization, grants nothing, and is reported by reconciliation. |
| CR-6 | Identity before the first attempt | Operation and record identifiers are minted before the first write; native objects are found by their native key (area_id, person_id, device identifiers), so a retry finds rather than duplicates. |
| CR-7 | Reconciliation never creates authority | It completes pending follow-ups, refreshes recovery evidence, removes derived data whose owner is gone and raises Repairs; it never restores configuration or trust on its own. |
| CR-8 | No cross-store transaction | The Store helper replaces one file atomically (NF-1, NF-13). No transactional Home Assistant API is assumed or built. |
| CR-9 | Native objects are never rolled back by deletion | A native object Core created before a failed commit stays, and is shown as available for setup. |

### Corruption and failure response (C1 to C10)

A Store whose initialization marker is set but which loads as missing or corrupt is never treated as a
fresh install. Home Assistant's `.corrupt` copy is never read or modified by Core.

| Case | Condition | Response | Writes | Repairs | Recovery |
|---|---|---|---|---|---|
| C1 | No marker; load returns None | First run: initialize, verified write, then set the marker. | Initial file only | None | n/a |
| C2 | htbw.household has a marker; load returns None (missing or corrupt) | ConfigEntryError with a translated reason (NF-16); nothing written; never treated as a fresh install; native objects untouched. | None | Fixable issue: Restore configuration from recovery evidence; or, explicitly, start with empty configuration and keep Home Assistant's .corrupt copy. | OP-09 for every record, then reload the entry. |
| C3 | htbw.trust has a marker; load returns None | Entry loads; every trust-dependent function fails closed; home control continues. | None to htbw.trust | Fixable issue: re-establish trust records. Nothing is restored; the household grants again. | Never from evidence (configuration recovery is not authorization recovery). |
| C4 | Recovery Store has a marker; load returns None | Configuration continues; destructive governed changes are blocked because they would be unprotected. | None | Fixable issue: acknowledge the loss of open recovery cases, then rebuild evidence from current configuration. | Rebuild after acknowledgement. |
| C5 | A governed-record Store has a marker; load returns None | That responsibility fails closed; others continue; an Explainability gap is recorded. | None | Fixable issue: start that record set afresh after acknowledgement. | Never fabricated. |
| C6 | Read error that is not corruption | htbw.household: ConfigEntryNotReady (retried). Other Stores: that function unavailable until reload. | None | After repeated failure | Automatic retry |
| C7 | Stored version newer than the code (UnsupportedStorageVersionError) | ConfigEntryError; never overwritten. | None | Issue: install a compatible BehavesWell version | Upgrade |
| C8 | Migration fails | ConfigEntryError; the stored file is left as it was. | None | Issue with the failing version | Fixed release |
| C9 | Write fails or read-back differs | Change not acknowledged; memory returns to the last verified state; no further writes to that Store until a verified write succeeds. | Blocked | Issue explaining the unsaved change | Next verified write |
| C10 | Explainability outbox unreadable or corrupt | Evidence cannot be durably committed; the failure policy applies (sensitive actions STOP SAFELY); Core's file is quarantined unchanged. | None to the old file | Fixable issue: start a new outbox after acknowledgement; a gap record follows (DL-129 clause 11). | New outbox; undelivered records in the quarantined file are reported |

### Recovery adaptation (P-09 preserved)

**Configuration recovery is not authorization recovery.** P-09 acceptance continues for the current
implementation; the adapted recovery trigger requires separate Owner runtime acceptance after
implementation.

| Subject | P-09 | Behaviour |
|---|---|---|
| Individual Places | EXTENDED | Trigger: the Place's native Area is deleted (OP-04) or htbw.household is lost (C2). The configuration is kept; Repairs offers Reattach to an existing Area or Remove permanently. |
| Merged Places | PRESERVED, TRIGGER ADAPTED | Snapshot, fingerprint, Repairs, Restore validation (one Floor, no other Merged Place, name available, identity free), verification and Remove permanently unchanged (M-1 to M-4). The subentry-deletion trigger disappears with subentries; triggers become member-Area deletion and Store loss. |
| People | EXTENDED | Trigger: the native Person is deleted. Core cannot recreate a native Person through a supported Core API (to verify); Repairs offers Attach to an existing Person (admin, explicit) or Remove permanently (erasure, OP-06). Trust is never carried across. |
| Snapshots | PRESERVED | Per record, refreshed after every verified commit (M-2), with the household generation; never include trust, credentials or secrets. |
| Recovery identity | PRESERVED | Stable logical identifiers minted by Core, independent of area_id and person_id. |
| Repairs | PRESERVED | Fixable issues on the Integration; ignoring or dismissing never destroys evidence; nothing happens automatically. |
| Restart | PRESERVED | Reconciliation at startup and reload (CR-7). |
| Corruption | NEW | C2 to C4: whole-configuration restore from evidence, record by record, with conflicts reported, never partial. |
| Failed writes | PRESERVED | Not acknowledged; evidence untouched; never reported as protected while stale. |
| Incomplete operations | NEW | pending_operations resumed (CR-4); unresolvable entries raise Repairs. |
| Restore | PRESERVED | Validate, explain, require household authorization, restore configuration only, verify against the snapshot, then close the case; re-evaluate authorization from current trust. |
| Permanent removal | PRESERVED | Discards the record's evidence; Person evidence is erased. |

Never restored from configuration snapshots: revoked permissions, grants and roles; consent records; credentials, tokens and provider access (they live in native provider entries); voice authorization and Voiceprint associations; native Home Assistant User privileges (Core never writes them); delegated access; General Questions authorization.

---

## Removal (DEC-04, DL-192)

### Removal matrix (RM-1 to RM-9)

| Row | Category | Owner | Storage | Removal | Retention authority | Household notice | Cleanup | Verification | Residual |
|---|---|---|---|---|---|---|---|---|---|
| RM-1 | Active configuration | Core (FR-02) | Household config entry; htbw.household | Deleted at removal | None: configuration has no retention | Prepare-to-remove summary in the panel; docs-removal-instructions | Home Assistant deletes the entry; async_remove_entry calls Store.async_remove | Removal test: files gone, native objects intact; reinstall test: nothing resurrected | Home Assistant backups (NF-14) |
| RM-2 | Recovery evidence | Core (FR-14) | htbw.merged_place_recovery | Deleted at removal | None: its purpose ends with the configuration, and it holds Person snapshots | As RM-1 | Store.async_remove in async_remove_entry | As RM-1 | Home Assistant backups |
| RM-3 | Operational entities | Core (FR-12, FR-16) | Device and entity registries; Repairs; labels Core created | Home Assistant removes the entry's devices and entities; Core deletes its Repairs issues and the labels it created that nothing else uses | Recorder keeps past states under its own purge settings | Summary states that entity history stays unless purged | Optional household choice before removal: recorder.purge_entities for Core entities (NF-15) | Registry assertions; purge called with Core entity_ids only | Recorder history if not purged; long-term statistics (to verify) |
| RM-4 | Trust records | Core (FR-08) | htbw.trust | Deleted at Core removal (Owner direction) | None after removal: authorization ends with Core; its history is Explainability evidence (category C) | Prepare-to-remove summary names what is deleted; persistent notification after removal (NF-17) | Store.async_remove in async_remove_entry | Removal test: file gone; reinstall test: no grant, consent, voice authorization or association is re-applied | Home Assistant backups |
| RM-5 | Explainability history and governed records | Core (FR-05, FR-06, FR-07, FR-09, FR-11); optional Explainability App | htbw.truth, htbw.identity, htbw.stewardship, htbw.communication; Core outbox (Mode B); App repository | Core's governed operational records and the outbox end with Core and are deleted (the outbox is drained first when the App is reachable). Historical Explainability evidence stays in the App under the retention Core last mirrored, with household-directed erasure through the App. Uninstalling the App is expected to remove its repository (to verify, WP-30A); its documentation warns first | DL-137 household-configured retention for Explainability; Preservation Holds (OD-36) | Summary states that Explainability history remains under its retention and how to erase it; undelivered outbox records are reported | Store.async_remove for the four Stores; outbox drain then delete; erasure request to the App only when the household asks | Files gone; outbox drained or its loss recorded; App still enforces retention; reinstall adopts nothing as configuration or authorization | Home Assistant backups; the App repository until retention, erasure or App uninstall |
| RM-6 | Connected Storage archives | None in Release 1.0 (no BehavesWell archive); Home Assistant for backups the household stores there | Home Assistant backup locations the household chose, possibly on Connected Storage | BehavesWell writes no archive to Connected Storage in Release 1.0 (DL-185: native backup); Home Assistant backups the household stores there are never deleted by BehavesWell | Home Assistant backup retention, set by the household; DL-137 for the live repository | Erasure confirmation states that copies in existing backups age out by the household's backup rotation | None by BehavesWell; the household's backup rotation | No BehavesWell files in Connected Storage outside the Voice Evidence branch | Home Assistant backups, NAS snapshots and the household's NAS backups |
| RM-7 | Separately owned App data | Voice Evidence App | App storage and the App's branch of Connected Storage | Core removal never deletes it | The App's own lifecycle | Summary says Voiceprints stay with the App | Optional household choice: Core sends an IF-07 deletion request for Core-associated Voiceprints; the App confirms | App confirmation recorded before removal | Everything not requested; App backups |
| RM-8 | Separately owned appliance data | Extended Intelligence appliance (Release 2.0) | Appliance-local | Core removal deletes the pairing, which ends access; appliance data stays | The appliance's own lifecycle | Summary says the appliance keeps its knowledge | Optional IF-11 deletion request | Pairing absent; appliance acknowledgement if requested | Appliance knowledge store |
| RM-9 | Authorization revocation reference | Core (FR-08) | Connected Storage, HTBW namespace branch (DEC-05, DL-190; GAP-39) | Deleted at integration removal, and when the household removes HTBW's Connected Storage selection after confirmation | None: lives for the trust lineage; holds identifiers only | Included in the prepare-to-remove summary | async_remove_entry deletes the branch when the storage is reachable; otherwise Repairs names the residual file | Removal test: branch gone; reinstall creates a new lineage and ignores any residual reference | Household-made copies of its own storage |

### Removal rules

- Native Areas, Floors, Persons, Users, labels Core did not create and other integrations' devices are never removed.
- Core removal deletes active configuration (RM-1), recovery evidence (RM-2) and authorization records (RM-4), and ends Core's governed operational records with their lifecycle (RM-5) (Owner direction, DL-184).
- Historical Explainability evidence follows its own retention and household-directed erasure, independently of Core removal; retention never silently overrides a household erasure request.
- Historical evidence never restores active authorization; reinstall never re-applies configuration or trust and never adopts history as configuration.
- Removing Core never authorizes deleting Voice Evidence, Explainability service or appliance data; only an explicit household request does.
- Distinct operations: Core removal, historical evidence retention, household-directed erasure, reinstallation, configuration recovery (DEC-05), authorization recovery (never automatic) and App and appliance lifecycles (RM-7, RM-8).
- Removal never deletes unrelated household data, and nothing is retained contrary to an approved
  deletion lifecycle.
- Preservation Holds (OD-36, X-4) are an explicit deferred decision: erasure and retention of evidence
  under a hold are not decided by this contract.

---

## People boundary (DEC-08, DL-193)

- Core owns Person configuration, Person relationships, authorization, identity resolution, evidence
  eligibility and household policy.
- Person configuration is held in the private Person partition of `htbw.household`.
- Every access-granting record is held in `htbw.trust`.
- Access-granting records are never recovered from configuration snapshots contrary to the approved
  trust contract.
- Specialized Apps keep their distinct data-processing and lifecycle responsibilities; the Voice
  Evidence and Core boundary and the DEC-05 restoration and authorization reconciliation behaviour
  ([operational-trust-contract.md](operational-trust-contract.md)) are preserved.

| Item | Home | Authority | Writer | Note |
|---|---|---|---|---|
| Native Person | Native | Home Assistant person registry | Household through Home Assistant's own person API | Core stores person_id only and reads the name live. |
| Native User | Native | Home Assistant auth | Household through Home Assistant | Core reads is_admin; never writes users or privileges. |
| Person Setup | Household (Person partition) | FR-04 | Admin; the Person for self-service fields | Setup status, household role (Role: one of the household's roles, DL-234, DL-235; a Person with none has the Guest role, DL-237), display choices; the explicit Minor designation (DL-231, DL-234), set by an administrator and never inferred; caretaker-managed consent is derived, never a Requires Caretaker step (DL-234). |
| Caretaker relationships | Household (Person partition) | FR-04 (DL-231, DL-232, DL-234) | Admin; the Person or their caretaker (DL-262) | One `caretaker_of` record per subject and caretaker, by stable identifier (a native person_id for a Person; an animal or asset subject is recorded by Stewardship): the caretaker's role and capability scope for a Person subject, whose caretaker holds a role marked eligible as caretaker (DL-237) and is never a Minor (DL-234), active status, assignment and revocation evidence and actor. A Person is a caretaker exactly while they hold an active assignment, never by a flag, and may also receive care (DL-232). Accountability and scope only, never authority: acting for the Person needs a Delegated access grant (DL-57, DL-233). Not carried by Place recovery copies. |
| Consent | Trust | FR-08 (DL-56, DL-232) | The Person, or their currently authorized caretaker | Governed record with history, one per Person; never recovered. |
| Preferences | Household (Person partition) | FR-04 | The Person; admin | Interaction and Continuity preferences; learned Continuity records stay in htbw.truth. |
| External-resource associations | Trust | FR-08 | The Person, their caretaker (DL-262), or a Home Assistant administrator (DL-244) | Moved from htbw.people: an association authorizes Core to read a Person's resource, so revocation must be immediate and never recovered. Credentials stay in the provider's native entry. |
| General Questions authorization | Trust | FR-08 (DL-93, DL-240, CAP-042) | Admin | Person-only scope; no Room scope (DL-240 resolved OD-100). Held as the role's AI Conversation permission. |
| Identity evidence | Explainability | FR-07 (Identity Assertions in htbw.identity, short retention) | Core | Identity Assertions in htbw.identity (short retention); captured into Explainability as evidence, never configuration or authorization. |
| Voiceprint associations (identity association) | Household (Person partition) | FR-04; Voiceprints in App storage (FR-07) | Enrollment flow (OP-08) | Core-minted voice subject identifier to Person: says whose voice it is, confers no authority. Recovered only with explicit household confirmation; the App holds the Voiceprint. |
| Voice authorization | Trust | FR-08 | Admin; the Person with consent | Whether a voice-identified Person may act or receive private content by voice. Never recovered (DEC-05). |
| Delegated access | Trust | FR-08 (DL-233, DL-235) | Admin; the delegating Person | Never recovered. A caretaker's grant names its relationship and operations. |
| Household roles | Household | FR-04 (DL-31, DL-71, DL-235, DL-237) | Admin, in Entire Home > Setup | The household's own roles by stable identifier: name, status, whether the role is eligible as caretaker (Household yes, Guest and added roles no until chosen; DL-237) and history; Household and Guest seeded, renamable, never removed; a role is retired, never deleted, and not while assigned. |
| Function permissions | Trust | FR-08 (DL-36, DL-235, DL-237) | Admin, in Entire Home > Setup | Per catalog function (DL-237), the roles that may view it and those that may control it, with history; default none until a Refresh starts it with the Household role (DL-251); ineffective while the function is unavailable or not in the stored catalog; never recovered. |
| Capability catalog | Household | FR-04 (DL-237) | Admin, by Refresh Capabilities | The capabilities Home Assistant offered at the last Refresh, by catalog identifier, with View and Take Action applicability and contributing integrations; written only by Refresh, which BehavesWell also runs automatically (DL-272) and which changes no saved permission (DL-251); a returning capability is effective only after a Refresh. |
| Messaging preferences | Household (Person partition) | FR-04 | The Person | Channels, quiet hours, preferred surfaces; private-content eligibility is trust policy. |
| Person Environmental Requirements | Household (Person partition) | FR-04 | The Person; admin with consent | Sensitive: redacted in diagnostics; no entity without DEC-20. |
| Personal device associations (identity association) | Household (Person partition) | FR-04 (DL-56) | The Person; admin with the Person's recorded consent | Which Person a phone, watch, tablet or BLE tag belongs to. Confers no authority and contributes no identity evidence without a current authorization in htbw.trust. Recovered only with explicit household confirmation (approved with the table, DL-193; GAP-40, DL-187). |
| Identity-evidence authorization | Trust | FR-08 (DL-56) | The Person (self); proxy only through a DL-57 grant (fails closed) | One record per Person, evidence source and purpose (enrollment, recording retention, presence, room context, identity evidence, historical attribution), each with history; never bundled; never recovered; reconciled against the revocation reference after a native restore (DEC-05 approved, DL-190; row approved with the table, DL-193; GAP-40, DL-187). |

---

## Explainability evidence memory (DEC-09, DL-194)

### Two modes

- Explainability is the Home's governed evidence memory, in two modes.
- **Core Explainability** is always present: it reconstructs explanations on demand from available Home
  Assistant evidence and Core's governed records, labels every statement with its provenance
  (`repository`, `core_record`, `reconstructed` or `unknown`) and preserves uncertainty. It never claims
  the historical completeness of repository-backed Explainability, and never presents reconstructed
  evidence as repository-backed.
- **Extended Explainability** is the optional BehavesWell Explainability App: a Home Assistant App with
  a SQLite repository on its local storage (option B), fed by Core's durable outbox with acknowledged,
  idempotent delivery only while the App is enabled (option E), and protected by native Home Assistant
  backup with a consistent snapshot.
- A live Explainability database must never reside on Connected Storage.
- The App is never a mandatory prerequisite: an absent App never stops an ordinary household function.
- The App is never the authority for current state, Person configuration, authorization, device
  configuration or automation execution.

### Basic and Advanced Explainability, research and capacity (DL-240)

Owner-approved 2026-12-28. *Basic Explainability* is the household-facing name of Core Explainability
and *Advanced Explainability* of Extended Explainability; the two modes above are unchanged.

- Basic Explainability and Advanced Explainability are separate functions in the Function Permissions
  matrix and may operate at the same time. Basic Explainability has Can View only; Advanced
  Explainability has Can View and Can Control. Operational Trust evaluates each request, and
  viewer-specific privacy filtering always applies; there is no separate Explainability permission
  system.
- Advanced Explainability Can View permits authorized explanation requests. Can Control permits the
  research experience, under Review & Readiness (no other primary tab): filtering by date and time,
  Place, Person where authorized, activity and capability, device and Asset, decision, action and
  outcome; examining the available evidence; selecting one or several records; and preserving and
  releasing them.
- A preservation hold records the selected record identifiers, the responsible Person, the time, a
  required reason and the hold status. A hold never overrides a separately governed mandatory deletion,
  such as Voice Identity deletion on consent withdrawal.
- The App owns durable storage, retention and purge enforcement; Core owns the household experience.
- Where the App is configured, Entire Home > Setup shows its operational statistics beside the retention
  setting: current record count, average daily and hourly transactions, current storage use, average
  stored bytes per record, records within the retention window, and the storage the configured
  retention needs. Measured values are preferred and are shown apart from estimates; nothing is
  fabricated.

### App availability states

Core derives the state from Supervisor discovery, its own enablement setting and the App's versioned
status endpoint.

| State | Core explains with | Outbox | Household status | Repairs |
|---|---|---|---|---|
| APP NOT INSTALLED | Core Explainability | None | Core Explainability; Extended Explainability offered as optional | None |
| APP NOT CONFIGURED | Core Explainability | None | Extended Explainability available, not enabled | None |
| APP CONFIGURED AND HEALTHY | The App's repository | Delivering | Extended Explainability active, with retention and last backup | None |
| APP TEMPORARILY UNAVAILABLE | Core Explainability, labelled | Buffering | Extended history temporarily unavailable | After the condition persists |
| APP RECOVERING | The repository where it answers, otherwise Core Explainability, labelled | Delivering as the App accepts | Extended history recovering | None unless it persists |
| APP INCOMPATIBLE | Core Explainability, labelled | Buffering until its bound, then gap records | Extended Explainability needs an update | Yes |

Whenever extended history is unavailable the household is told.

### Core reconstruction fallback

- Inputs are the Home Assistant state machine, Recorder, History and Logbook within their retention,
  automation traces and context identifiers, and Core's governed records under their own retention;
  current configuration is used only as current and is labelled "configuration now; it may have
  differed then" when it is used to read an old event.
- Attribution follows DL-73 at the deepest truthful level; causality is never inferred from timing
  alone.
- Events older than the evidence available cannot be explained, and the answer says so.
- Without the App no Explainability repository exists: on-demand explanations are not retained as
  Explainability Records, and records an owning responsibility must keep stay in that owner's Store.
- Reconstruction never satisfies a durable-evidence requirement.

### Activity & Evidence from Core's records (DL-278)

The first part of Core Explainability: each Overview's Activity & Evidence column, read from the dated
evidence Core's governed records already keep. The visibility rules are the strictest reading of DL-273 and
stand until the Owner decides who else may see whose activity.

- Activity & Evidence must be read from the records that own each change, with no new Store and nothing added to
  Home Assistant's logbook, and each item must say what was changed, when and by whom (DL-278).
- A Person's activity must be shown only to that Person, signed in as themselves, and to the caretaker looking
  after their page (DL-278).
- The Home's activity, and changes to a Place's settings, must be shown only to administrators (DL-278).
- A Place's Room Posture changes must be shown only to those who may view its Room Posture, and must name who made
  one only to that person (DL-278).
- Activity that can't be read must be said to be unreadable, never shown as less activity or none (DL-278).
- Each Save of household configuration must be recorded once, in the same verified write as the change, and a Save
  that failed must never be recorded (DL-279).
- A recorded Save must hold only what is different, each with its value before and after, and with names as they
  were at that time (DL-279).
- A Persona's or a minor's instructions' own words must never be copied into the record of a Save, only that they
  changed (DL-279).
- The latest 200 Saves must be kept for the Home, for each Place and for each Person (DL-279).
- Selecting an activity item must open the shared details popup, which says what started it, who, why where that is
  recorded, and what changed, and says when an earlier value wasn't recorded (DL-279).
- A change made through a Person's own sign-in must name that Person, and one made through an account that is not
  linked to a Person must name only the account and say that who used it isn't known (DL-279).
- Whether a Save was made in a browser, Home Assistant's app or with an access token must be kept with it where Home
  Assistant knows, without any address, and must never permit or refuse anything (DL-279).
- Music that BehavesWell started, stopped, paused, resumed or moved because it was asked to must be recorded once it
  was done, and a question, any other control or a request that failed must not be (DL-307).
- Such a request must be shown in each Place it concerns to whoever may view its music, naming who asked only to
  members of the household and administrators, and on that Person's own activity (DL-307).
- Such a request must be kept for 10 days and then removed (DL-307).
- Such a request must be kept with the voice assistant that heard it, or the browser or app it was typed in and a shared
  screen's account, where Home Assistant knows, and must show that only to whoever may see who asked (DL-309).
- A request from nobody identified with at least Moderate must be Guest's, shown to administrators on Guest's page with
  why nobody was known and how many there were, and must never say who it might have been (DL-307).

The shape and rules of every explanation are in [../architecture/explainability.md](../architecture/explainability.md)
(*The explanation standard*).

### Change-audit contract and retention-bound baseline

- Extended Explainability records what changed, one record per originating operation, never a snapshot
  of the whole object for every change. A record carries: record identifier, occurrence and recording
  times, event type, change kind, epistemic class, object reference with the label captured at the time,
  summary, changed fields with before and after values, actor only when established, source, correlation
  identifier, outcome, evaluation and schema version.
- A failed write is never recorded as committed; credentials, biometric templates and secrets are never
  recorded.
- The Asset Intelligence change-audit model is preserved without redesign.
- Explanations use the configuration effective at the time. Where a retained record cannot be
  interpreted without earlier state, the App keeps a **retention-bound baseline**: only the governed
  properties retained records need, as of the oldest retained record. It advances as records expire,
  holds no expired history, is never a full snapshot per change, is deleted when no retained record
  needs it and is removed with the records by household-directed erasure (RD-4, DL-186).

### Evidence lifecycle and durable outbox

- Evidence moves through CONSTRUCTED, DURABLY COMMITTED (outbox), INGESTED (App acknowledged), ARCHIVED
  (contained in a consistent snapshot for a native Home Assistant backup), RETAINED, then EXPIRED (with a
  Tombstone) or ERASED.
- The outbox exists only while the App is enabled. It is a bounded SQLite file in Core's configuration
  directory, written off the event loop. It is not a second repository: it answers no historical query
  and performs no analysis.
- A durable commit is a transaction committed with full synchronous writes on the host's local disk.
- The App commits a batch, then acknowledges the highest contiguous producer sequence; Core then deletes
  the acknowledged records. The record identifier is the idempotency key.
- Delivery retries run in the background, in commit order, never in the action path.
- The outbox is bounded by an Owner-set limit, set after measurement; a full outbox cannot durably
  commit.
- A corrupt outbox is quarantined unchanged, a new outbox starts and a gap record and a Repairs issue
  follow (C10). Undelivered records survive a crash and delivery resumes from the oldest unacknowledged
  record.
- A missing sequence range Core no longer holds, or an interval with no durable commit, becomes a gap
  record.
- Disabling the App or removing Core drains the outbox when the App is reachable, then deletes it;
  undelivered records are reported.

### Failure policy

| Action class | Evidence cannot be durably committed | App, Connected Storage or backup unavailable | Outbox full | Recovery | Basis |
|---|---|---|---|---|---|
| Ordinary home control | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER: gap record; outbox catch-up (Mode B) | DL-129 clause 2; Owner direction DL-184; an absent App never stops it (DL-185) |
| Identity-sensitive actions | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | Owner direction, DL-184 (X-2); amends DL-129 clause 2; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |
| Private information access | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | Owner direction, DL-184 (X-2); amends DL-129 clause 2; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |
| Messaging | CONTINUE + EXPLAIN | CONTINUE | CONTINUE + EXPLAIN | RECOVER | DL-129 clause 2; the Communication record itself is committed before deferred delivery (DL-142), and its failure STOPS deferred delivery SAFELY; an absent App never stops it (DL-185) |
| Automation-facing evaluations | CONTINUE | CONTINUE | DEGRADE: evaluation references omitted | RECOVER | Entity state is the output; the trace is supplementary; an absent App never stops it (DL-185) |
| Extended Intelligence requests | STOP SAFELY (Mode A: the responsible component cannot durably commit the complete minimum evidence its contract requires; Mode B: the outbox cannot commit) | CONTINUE (evidence already durably committed) | STOP SAFELY | RECOVER | New rule in IF-11 (DEC-10): household data never leaves Core without a captured record; reconstruction never satisfies it, and an absent App does not stop it (RD-5, DL-185, DL-186; minimum evidence per GAP-38) |

- Identity-sensitive actions, private information access and Extended Intelligence requests proceed
  only after their complete minimum evidence is durably committed: by the responsible Core component in
  its owner Store when the App is absent or not enabled, or by the outbox when it is enabled (RD-5,
  DL-186). If that commit fails, the action stops safely.
- Ordinary authorized home control, messaging and automation-facing evaluations continue, with a gap
  record where evidence cannot be committed.
- App, Connected Storage or backup unavailability never stops a sensitive action whose evidence is
  already durably committed.

### Minimum durable evidence envelope (ME-1 to ME-10)

Before a sensitive action proceeds without the App, the owner Store durably commits:

- ME-1: the action class and governing contract version;
- ME-2: the effective and recorded times;
- ME-3: the initiating mechanism and surface;
- ME-4: the authenticated User reference, or none;
- ME-5: the resolution outcome (an Identity Assertion reference with its band, or `unknown`,
  `ambiguous`, not required);
- ME-6: the subject Persons;
- ME-7: the purpose;
- ME-8: the authorization outcome, with its policy version and the consent or grant record version it
  relied on;
- ME-9: the result (proceeded, stopped or denied) and its reason;
- ME-10: a correlation identifier.

Each field is held in its owner's Store: the Identity Assertion in `htbw.identity`, the authorization
outcome and the consent or grant events in `htbw.trust` history, and a disclosure in
`htbw.communication`. No biometric payload is ever included. Feature contracts enumerate which actions
are sensitive and any additional fields.

### Backup and App data lifecycle

- Home Assistant owns backup scheduling, orchestration, destination selection, App inclusion and
  restore; BehavesWell adds no backup scheduler and manages no backup location.
- The App's backup uses a consistent SQLite snapshot prepared before the backup (the Online Backup API
  or `VACUUM INTO`), never a copy of the live database file; the live database and its write-ahead files
  are excluded from the backup.
- After a restore the App checks integrity and schema compatibility, reports APP RECOVERING and accepts
  redelivery; Core resends what its outbox still holds and records a gap for anything older.
- Core shows the household whether the App is in recent backups, the last snapshot time, the
  repository size and errors, so repository growth is never a silent backup-size driver.
- Removing Core never deletes the App's history; household-directed erasure is applied to every copy
  the App controls and verified before success is reported; copies in existing backups age out by the
  household's backup rotation, which the household is told.
- Whether App data is included in and restored from backups, persists across App updates and is
  removed on uninstall is verified on HA-DEV before implementation (WP-30A).

### Retention

- All household-facing retention settings live in Core under DL-137; Core mirrors the policy to the
  App, which enforces it and never redefines it. No new retention timeframe is created.

### Native-First deviations

- Packaging Explainability as an App and the durable outbox file are the Native-First deviations
  approved with DEC-09, both for Extended Explainability only.

### Performance acceptance plan

- Performance is an acceptance criterion: capture-to-commit latency, the latency a durable commit adds
  to a gated sensitive action, recent, long-range and analytical retrieval, explanation assembly,
  configuration audit, burst ingestion, expiry, backlog drain and Core reconstruction (PT-1 to PT-11)
  are measured on the Reference Home host with workloads calibrated from an HA-DEV event-rate
  measurement (WP-30A).
- Numeric thresholds are set by the Owner after measurement; none is set by this contract.

---

## Extended Intelligence interface (DEC-10, DL-195)

### Release 1.0 scope

- Release 1.0 delivers the Core-side IF-11 interface contracts and a stub-tested Core implementation.
  The Extended Intelligence appliance is a Release 2.0 deliverable and is not implemented in Release 1.0.
- The Release 1.0 Core interface stays dormant unless a compatible appliance is explicitly configured
  and authorized.
- Release 1.0 functions fully without Extended Intelligence; no Extended Intelligence dependency is
  mandatory.
- General Reasoning, Home Intelligence and Extended Intelligence stay separate.
- The appliance never reads Core storage or the Explainability repository; it asks for evidence through
  an authorized request.

### IF-11 base contract

The approved IF-11 is the IF-11 of master-architecture.md section 18 with the additions in the next
table. Its base clauses that no addition restates (Minimal data and Correlation are carried by the
Minimal context and Correlation additions):

| Concern | Contract |
|---|---|
| Versioning | Explicit contract version in every request and result; Core refuses unknown major versions. |
| Identity and authorization | Core resolves the effective Person and purpose and authorizes before any request; the appliance authorizes source access itself; both recorded. |
| Provenance | Every answer carries source references and derivation. |
| Timeout and failure | Owner-set timeout (DEC-02); typed failures: `unavailable`, `refused`, `insufficient_knowledge`, `timeout`. |
| Revocation | Revoking a source or a Person's authorization stops use immediately; appliance purges derived knowledge per its lifecycle. |
| Auditability | Core's Explainability Record references the request and result; the appliance keeps its own audit. |
| Storage ownership | Appliance-local knowledge store; never Core storage; Core never reads it directly. |

### IF-11 contract

| Topic | Contract |
|---|---|
| Version negotiation | Capability handshake at pairing and reconnect: supported versions and features; additive minor versions; result echoes the version used. |
| Correlation | Core-minted request identifier besides the correlation identifier; both echoed; retries are idempotent by request identifier. |
| Identity context | Send the identity band and resolution status, never raw evidence; unknown or ambiguous identity limits the request to household-scope purposes. |
| Authorization | Request carries an authorization reference and scopes; the appliance refuses outside them; Core re-checks the result before disclosure. |
| Minimal context | Versioned field allowlist per purpose; never raw audio, credentials or another Person's private data. |
| Provenance | Every answer element cites its source; Core shows it in the explanation. |
| Knowledge-source classification | Classes: Core-governed household source, appliance-ingested household source, general model knowledge, public external source. Each answer element is labelled; Core may restrict classes per purpose. |
| Timeout | Cancellation message; a late result is discarded and recorded. |
| Unavailability | Health probe; a diagnostic readiness entity for pairing and health. |
| Revocation | Revocation message with acknowledgement; Core stops sending at once and raises Repairs if no acknowledgement arrives. |
| Explainability | Captured before any disclosure; STOP SAFELY when local capture is unavailable (failure policy). |
| Independent lifecycle | Pairing through zeroconf discovery and a config flow (native), credentials in the entry, reauthentication flow; Core removal revokes pairing; appliance removal leaves Core reporting unavailable. |

### Release 1.0 contracts

1. IF-11 message schema version 1: handshake, request, result, typed failure, cancellation, revocation and acknowledgement
2. Identity context and authorization-reference schema (CAP-030, CAP-041, CAP-042)
3. Knowledge-source classification vocabulary
4. Evidence request contract for authorized Explainability retrieval
5. Pairing contract: discovery, config flow, credential storage, reauthentication
6. Explainability Record fields for Extended Intelligence (DL-104 correlation, request identifier, source classes)
7. Source-scope association records in htbw.trust (CAP-022)
8. Contract tests against a stub appliance

### Stub-based acceptance

Contract testing against a stub appliance covers:

- contract compatibility;
- pairing and setup boundaries;
- credential handling;
- explicit authorization;
- unauthorized access rejection;
- unavailable appliance behaviour;
- failure isolation;
- no unintended fallback;
- no implied access to unrelated household data or capabilities.

### Coding AI appliance boundary

- Separate appliance with no repository record (GAP-05, GAP-25). It receives no IF-11 pairing by default and no household data; any exchange needs an Owner decision for a specific governed source, and then the same contract applies.

---

## Automation interface (DEC-12, DL-196)

- Automation outputs are native Home Assistant entities, events, actions and Repairs, anchored on the
  devices named below. No unsupported custom interface is introduced without explicit Owner approval.
- The governed names established through DEC-21, including Room Environmental Status and
  Communication, are preserved.
- Existing Concierge and automation behaviour does not change solely because Foundation now governs the
  configuration.
- **Withheld outputs:** AC-03 (Person environmental evidence) until DEC-20; AC-05 (identity resolution
  status), because Home Assistant cannot limit an entity's visibility to authorized users.

| Output | Name | Home Assistant surface | Native mechanism | Authority | Meaning | Unknown and unavailable | Visibility | Lifecycle | Status |
|---|---|---|---|---|---|---|---|---|---|
| AC-01 | Room Environmental Status | sensor (enum) on a Place service device | sensor entity; DeviceEntryType.SERVICE device placed in the Place's Area | FR-05 evaluation of Room declarations | Whether the Room is within its declared environment | unknown when inputs are stale or missing; unavailable when Core is not loaded | Room scope; visible to every Home Assistant user | Created when a Place declares environmental authority; removed with the Place or the integration | APPROVED (DL-196); not built |
| AC-02 | Room environmental completeness | diagnostic sensor on the Place service device | sensor with entity_category diagnostic | FR-05 | Share of declared sources currently reporting | unavailable when Core is not loaded | Room scope | As AC-01 | APPROVED (DL-196); not built |
| AC-03 | Person environmental evidence | Not exposed | No per-user entity visibility exists in Home Assistant | FR-04, FR-05 | n/a | n/a | An entity would reveal a Person's requirements to every user | n/a | WITHHELD PENDING DEC-20 (DL-196) |
| AC-04 | Asset At Risk | binary_sensor (device class problem) on the Asset Device | binary_sensor | FR-06 | On only while the Asset's status is red (DL-331) | unknown when inputs are stale and nothing else is red | Household scope | With the Asset Device | APPROVED (DL-196, DL-331) |
| AC-05 | Identity resolution status | Not exposed | Native person entities remain the presence surface | FR-07 | n/a | n/a | Entities cannot be limited to authorized users, so an identity entity would disclose to all | n/a | WITHHELD (DL-196) |
| AC-06 | Communication outcome | event entity on the household service device | event entity (NF-7); notify has no acknowledgement (NF-6) | FR-09 | Event types: delivered to surface, failed, escalated, expired | unavailable when Core is not loaded | Audience class only, never content or Person identity | With the integration | APPROVED (DL-196); not built |
| AC-07 | Operational readiness | diagnostic sensors and binary_sensors on the household service device | Diagnostic entities plus Repairs | FR-16 | Connected Storage state, archive backlog count and age, App connection, recovery protection | unavailable when Core is not loaded | Household scope | With the integration | APPROVED (DL-196); not built |
| AC-08 | Send a Communication | action htbw.send_communication | Action registered in async_setup with SupportsResponse; ServiceValidationError and HomeAssistantError (NF-8) | FR-09 with FR-08 policy | Returns the Communication identifier | Typed errors | Person audiences governed by trust policy | With the integration | APPROVED (DL-196); not built |
| AC-09 | Repairs issues | Native issue registry | Repairs | FR-16 | Conditions that need the household | n/a | Admin | Deleted on removal | IMPLEMENTED (P-09) |
| AC-10 | Asset measurements and maintenance | sensors on Asset Devices adopted from Asset Intelligence | sensor entities | FR-13 | As the migrated entities | unknown when stale | Household scope | Governed migration (VIEW-L) | APPROVED (DL-196); not built |
| AC-11 | Asset status | sensor (enum: green, yellow, red) on the Asset Device | sensor | FR-06 | The worst of the Asset's readings, by strain, danger and water (DL-331) | unknown without limits, or with a missing reading and nothing yellow or red | As AC-04 | With the Asset Device | APPROVED (DL-331); built in Core 0.66.0 |

---

## Open decisions

| ID | Question |
|---|---|
| OD-01 | Home Assistant representation strategy for HTBW objects |
| OD-02 | **Closed — DL-43, DL-44, DL-45.** Configuration and documentation are located through a governed artifact reference; encoding remains capability-specific |
| OD-10 | **Closed — DL-125.** Floor is a native physical-hierarchy construct referenced for targeting only, never a first-class HTBW scope |
| OD-11 | Whether one Physical Room may participate in more than one Room |
| OD-20 | **Resolved as DL-121.** No runtime consumption, mandatory or optional; Asset Intelligence is solely an optional predecessor-product migration source |
| OD-91 | **Closed — DL-149 (amended 2026-11-06).** HTBW-First Provisioning Through Supported Native Hand-off — Area/Floor/Person creation **directly in backend Python remains unsupported**; the same creation is reachable as **Tier 1** through Home Assistant's own documented, admin-gated WebSocket commands (`config/area_registry/create`, `config/floor_registry/create`, `person/create`) invoked from a **custom panel**; **Tier 2** hand-off to Home Assistant's own native setup surfaces remains correct wherever HTBW's provisioning step is instead a Config Flow/Options Flow; a bounded Pending Area/Person Link exists only during an active creation/hand-off, never a freestanding unassigned-Room feature or a second native-object store |

## Related documents

- [../architecture/framework.md](../architecture/framework.md)
- [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md)
- [../models/glossary.md](../models/glossary.md)
- [../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md](../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md) — endpoint-identity resolution order and room-interaction-capability relationships (**DL-87**/**DL-88**, accepted at **#195**)
- [../architecture/adr-htbw-first-provisioning-through-supported-native-hand-off.md](../architecture/adr-htbw-first-provisioning-through-supported-native-hand-off.md)
  (**DL-149**)
