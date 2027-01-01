# Room Configuration Contract

> **Document status: Canonical contract.**
> Responsibility: **Foundation**. Model:
> [../models/room-configuration.md](../models/room-configuration.md).
> Revised 2026-12-19 (DL-191, Issue #226): the *Not guaranteed* paragraph of *Merged Place recovery after
> unexpected deletion* is amended as the Owner approved with DEC-03.
> Revised 2026-12-22 (DL-217, DEC-13, Issue #226): *Primary Authority record* added (59.1(a),
> 59.2(a), 59.3(a)); the *Derived projection* selection sentence amended accordingly; the stale
> Reconfigure Room explanation in *Room Interaction defaults* corrected without changing its meaning
> (59.5; the flow was removed under DL-191).
> Revised 2026-12-28 (DL-236): *Room Postures* added; no other change.
> Revised 2026-12-28 (DL-238, the Owner's GAP-52 and GAP-53 resolutions): *Room Postures* now keeps
> the current Posture across a restart and has Merged Places share one Posture; no other change.

---

## Owning responsibility

**Foundation.** Room Configuration is **not** owned by Concierge. Any document placing Room
Configuration inside Concierge is superseded.

Room Configuration is an **interaction-definition model**. It is not an inventory screen and not
merely a location model.

---

## What Room Configuration guarantees

For each Room, an explicit and persisted definition of:

- The Room's household-facing name
- Which Physical Rooms constitute the Room, where it is a Merged Room
- Which assets and capabilities **participate**
- Which assets are **intentionally excluded**
- The **participation state** of each asset: `participating`, `not_selected`, or
  `deliberately_excluded`
- **Exclusion metadata (DL-103)** for every `deliberately_excluded` asset — a required structured
  reason (`privacy`, `designated_use`, or `other` with a mandatory note), scope inherited from the
  Participation record itself, and temporality following the same "in effect until changed" pattern as
  Consent (**DL-56**). See [../models/room-configuration.md](../models/room-configuration.md),
  *Exclusion Metadata (DL-103)*
- Which capabilities are **exposed** to residents
- Which vocabulary terms are available, and what they resolve to
- Which sensors are **eligible contributors** to Room-scoped Composite Facts
- Which Environmental Purpose (temperature, humidity, dew point, illuminance, UV, VOC, particulates,
  CO2, mold index, leak, pressure, vibration, noise, and other extensible purposes) each environmental
  source represents, and its disambiguation state — **Primary Authority** (required for the ordinary
  path), **Secondary/Corroborating**, or **Explicit Exclusion** (**DL-60**, narrowed to three states by
  **DL-62**)
- Which experience endpoints exist (music, video, announcement, conversation) — **this category set
  is extensible household vocabulary, never a closed enumeration** (**DL-55**); `voice_input` and
  `spoken_response_output` are further extensible members of this same set (**DL-90**, accepted)
- Which voice assistants are assigned to the Room
- **The Room's decorative presentation character (DL-100)** — persona (title/description) and
  configured TTS voice — a durable interaction-definition value distinct from, and never changed
  merely by, which device fulfils the Room's `voice_input`/`spoken_response_output` assignment above.
  See [../models/room-configuration.md](../models/room-configuration.md), *Room decorative
  presentation character (DL-100)*, and [../models/continuity.md](../models/continuity.md) for the
  full precedence rule against Continuity's Person-scoped preferences and requirements
- Room-scoped authority scoping inputs
- The exposed-term list used by Room Help

---

## The four states

Consumers must treat these as distinct.

| State | Meaning | Consequence |
|---|---|---|
| **Existence** | The thing is known to the Home | Nothing follows |
| **Participation** | It takes part in this Room's interaction model | It may be acted upon or contribute evidence |
| **Exposure** | Residents may address it here | It is discoverable and speakable |
| **Authority** | Someone may act upon it here, now | It may actually be operated |

Worked example — a Sonos Beam in the Living Space:

```
Exists:        yes (Foundation asset)
Participates:  yes, as a TV audio endpoint
Excluded from: the "Speakers" music vocabulary term
Exposed as:    not addressable as "Speakers"
Authority:     governed by Operational Trust
```

Saying "play music on the speakers" must not reach the Beam. It is excluded **deliberately**, and the
exclusion is configuration, not an error.

---

## The three participation states

Participation is not a boolean. Consumers must be able to distinguish these three states.

| State | Meaning | Consequence |
|---|---|---|
| `participating` | The asset or capability takes part in this Room's interaction model | It may be acted upon or contribute evidence |
| `not_selected` | The asset is known to the Home but was never considered for this Room | Nothing was intended; silence carries no meaning |
| `deliberately_excluded` | The asset was considered and intentionally kept out of this Room, or out of a specific vocabulary term | The exclusion is an intention and must be explainable |

**`not_selected` and `deliberately_excluded` must never be collapsed into a single "absent" state.**
Only `deliberately_excluded` supports the explanation *"the Beam is deliberately not part of Speakers
in this room."* A deliberate exclusion survives later re-configuration.

Whether a deliberate exclusion carries a structured reason, and whether that reason is
resident-visible, is **resolved as DL-103** — see [../models/room-configuration.md](../models/room-configuration.md), *Exclusion Metadata (DL-103)*: a required structured reason (`privacy` / `designated_use` / `other` with a mandatory note), rendered into household language, never surfaced to residents as a raw code or entity ID.

### Room Interaction defaults (DL-169)

Each Room Interaction function may have one **default**: the reference the household confirmed or chose
among its participating records. It is carried by an optional boolean `is_default` on the existing
atomic `RoomInteractionFunctionAssignment` record. There is no separate registry and no list-valued
field, and native identifiers are unchanged.

| Situation | The function's default |
|---|---|
| One participating reference is marked `is_default` | That reference |
| No mark, exactly one participating reference (every record saved before DL-169) | That reference: a confirmed legacy default, read without migration. *Superseded for Room Setup by DL-171: an unmarked record selects nothing; see* Derived projection |
| No mark, several participating references | None. The function needs the household's selection; nothing is guessed |
| No participating reference, and a `not_selected` record (the default was removed) | None. The function needs attention and is never re-proposed automatically |

Consumers may rely on these guarantees:

- A default is written only by the household's explicit save, which confirms a sole proposed
  candidate or records a choice.
- Adding a participating record never moves the mark.
- Removing the default keeps its record as `not_selected`, the state a cleared assignment already
  has.
- A default whose native object is missing keeps its mark and is reported, never cleaned up.
- An older reader ignores the key. A record without the key reads as `is_default: false`.

Room Interaction **never commissions a resource itself**. A reference new to a Place must be a
commissioned member of a Devices & Capabilities group whose capability family serves the function.
Membership is not role eligibility, and each function keeps its own rule (DL-169 §5). A Devices &
Capabilities group stores `entity_ids`. A device family's group (Interface) stores `device_ids`
instead.

### Derived projection (DL-171)

*This section replaces* Commissioning completeness (DL-170)*, whose adoption and removal-refusal
guarantees DL-171 supersedes.* No stored schema changes.

- **Sole authority.** A Place's commissioned resources are the members of its saved Devices &
  Capabilities groups. Room Interaction and Room Environment are derived from them only: a stored
  `RoomInteractionFunctionAssignment` or a native Area setting never adds a candidate.
- **Zero, one, several.** Per role or environmental category: no candidate is not configured; one
  candidate is in use, with no role record written (an environmental category's sole candidate is
  recorded as below); several need the household's selection. For a role,
  the selection is the `is_default` marker on that reference's existing record, honoured only while
  the reference is still a candidate. For Temperature and Humidity of a Physical Place, it is the
  native Area setting (DL-157). Every other category of a Physical Place, and every category of a
  Merged Place, uses the Primary Authority record below (DL-217).
- **Removal.** A vocabulary save may remove any group or member. It is never refused because a
  summary uses the resource. The save clears every `is_default` marker whose reference is no longer a
  commissioned candidate for its role. The record itself, its participation state, and every native
  setting are kept exactly as stored.
- **Historical records.** Stored Room Interaction records stay as they are. The Foundation retrieval
  seam (`get_room_interaction_assignments`) still returns them, separately from the projection
  (review §70). They are not counted as commissioning.

### Primary Authority record (DEC-13, DL-217)

One Primary Authority per Environmental Purpose (DL-62). The record is Room Configuration held as
household configuration (DEC-03); it creates no Store, config entry or authority of its own.

- **Record.** A Place records its Primary Authority per Environmental Purpose in its own record in
  `htbw.household`, as `environment_authority: {purpose: entity_id}`. A Physical Place records every
  purpose except Temperature and Humidity, which stay the native Area settings (DL-157). A Merged Place
  records every purpose, Temperature and Humidity included, choosing one of its constituents'
  commissioned sources.
- **Surface.** Only an administrator records a choice, in Places Setup. The Place Overview presents the
  source in use, its reading and its availability, and offers no control. Integration Settings never
  holds it.
- **Sole candidate.** When a Place is saved and a purpose has no recorded source, its one eligible
  source is recorded: the source in use before the save if it was the only one and is still
  commissioned, otherwise the only one after the save. With several, none is recorded until an
  administrator chooses.
- **No silent replacement.** A recorded source stays recorded when another source is commissioned,
  while it is unavailable, after a restart, and when it stops being commissioned other than by the
  household's own save (for example a member Place removed permanently through Repairs). It is
  reported as unavailable or as no longer commissioned, the purpose's fact is unavailable, and nothing
  is substituted. An administrator may choose a replacement.
- **Eligible choice.** A new choice is a commissioned, eligible source of that purpose that Home
  Assistant reports now. Anything else is refused and nothing changes.
- **Decommissioning.** A save in which the household removes the recorded source from every Devices &
  Capabilities group of its capability clears the record, as every selection is cleared with its
  commissioning (DL-171); the sole-candidate rule then applies.
- **Merge and Unmerge.** A Merged Place's record is its own: member Places' records are never read for
  it or changed by it. Unmerge removes the Merged Place with its record and copies no selection into
  the member Places.
- **Recovery.** The record is part of the Place record, so it is restored and tracked with it (DEC-03,
  P-09).
- **Provider indicator.** The air-Q Mold-Free Index is recorded like any purpose, as a
  Provider-Derived Environmental Indicator whose value is shown as the provider reports it (higher is
  better). Asset Intelligence's mold heuristic is not a Core capability (DL-169 §8).

Secondary/Corroborating and Explicit Exclusion are not recorded by this record; they remain open
Release 1.0 obligations (BW-REQ-0058, BW-REQ-1230).

### Room Postures (DL-236)

Revised by DL-238 (GAP-52, GAP-53): the current Posture is kept across a restart, and a Merged
Place and its members share one Posture.

A Room Posture is the household's name for how a Room is currently being used, such as awake or night
(room-awareness-contract, *Room Posture Rules*). Room Configuration holds whether a Place takes part;
the current Posture is operational state, not configuration.

- **Vocabulary.** The household's Room Postures are household configuration in `htbw.household`,
  managed by an administrator in Entire Home > Setup, each with a stable identifier that a rename never
  changes. They are seeded awake, night and disrupted. Adding one creates no behaviour and grants no
  permission. Retiring one keeps its record and is refused while it is any Place's current Posture.
- **Participation.** A Place records `room_postures` (true or false) in its own record, set only by an
  administrator in Places Setup through the governed Place save. It defaults to false. A Place that
  does not take part has no current Posture and no Posture control, and turning it off ends the
  current Posture.
- **Current Posture.** A participating Place's Overview shows its current Posture, or *Not
  established*; no default Posture is assumed. A change applies at once and changes neither the
  Place's configuration nor the vocabulary. It is kept in Truth's operational state (`htbw.truth`),
  so after a restart it is restored, never replayed (GAP-52, DL-238).
- **Restoration.** Each read checks the stored Posture: the Place exists and takes part, and the
  Posture is still active. Otherwise the Place shows *Not established*, no other Posture is
  substituted, and the stored record stays as evidence. If the operational records cannot be read or
  written, the Posture is unavailable and every change is refused; the rest of Core continues.
- **Authorization.** A change is permitted only to a signed-in user whose linked Person's role may
  control the Room Posture function (DL-235 function permissions), evaluated on the server at the
  write. Administrator status alone permits nothing. Showing the current Posture needs that
  function's view or control permission.
- **Merged Places.** A Merged Place and its member Places take part in Room Postures as one, as its
  own Setup says (GAP-53, DL-238). A member's stored choice is kept, and a change propagates to every
  member.
- **Shared Posture.** Turning Room Postures on for a Merged Place turns them on for every member in
  the same change. Members that hold the same Posture keep it; where they differ the household
  chooses the shared Posture then, and none is picked for it; choosing it needs the Room Posture
  control permission. A member is changed only through its Merged Place, and a device evaluates the
  Posture of its own Physical Place.
- **Unmerge.** At Unmerge each member keeps its current Posture, with no rollback, and changes on its
  own afterwards. Turning a Merged Place's Room Postures off ends the Posture of every member.
- **Behaviour.** No Concierge, lighting, music or announcement behaviour depends on the Posture yet;
  that stays with the Concierge posture behaviour (WP-60).

---

### Room volumes and answers on the room's speaker (DL-300)

- A Room has three volumes, each a whole number from 0 to 100: Resume Volume, Duck % and Announce Volume. They are shown on
  the Place's Overview beside *Spoken response output*, and only who may control that speaker can change them.
- A volume somebody sets while the speaker plays becomes the Resume Volume only once it has held for the household's
  learning time. Lowering the music for a request, or playing an answer, is never learned, and nothing is learned while
  learned behavior is off.
- A Merged Place has three volumes of its own. They start as the average of its Rooms', leaving out a Room without a
  Resume Volume, and a volume set or learned while merged is the Merged Place's only (DL-301).
- While a voice assistant in the Place listens and answers, playing music there must drop by Duck % of its current volume
  and then return to it, unless somebody changed the volume meanwhile.
- A spoken request's answer must play on the Place's chosen speaker at Announce Volume, with the voice assistant silent, except
  for the few words it needs to listen again after a question (DL-321). If that speaker is unavailable or fails, the voice
  assistant must answer itself. An answer on a screen never moves to a speaker.

### A Merged Place's speakers as one (DL-301)

- While Music Assistant is running, a Merged Place with a speaker from more than one Room must have one speaker group,
  which BehavesWell makes and names after the Merged Place.
- BehavesWell must remove that group at Unmerge, and must never change or remove a group it did not make. What can't be
  removed then must be tried again.
- Music playing in one Room when Rooms are merged must continue on all their speakers, and after Unmerge in the Room it came
  from. Music asked for while merged must stop at Unmerge. Different music in two Rooms must be left as it is.
- Answers must play on every speaker of the Merged Place. Without a group, its speakers must be linked when music is asked
  for, and each must play the answer.
- A Merged Place's page must say when its group isn't ready, and which speakers can't play along.

### A Room's speakers together (DL-308)

- A household must be able to use all of a Room's speakers together for answers and music, and that must be offered and
  saved only while Music Assistant says all of them can play in sync, whatever their make. Otherwise Setup must say why not.
- A Room whose speakers are used together must have one speaker group, which BehavesWell makes and names after the Area.
  Music playing on one of them must continue on all.
- Until that group works, only one of the Room's speakers must be used, and the page must say so.
- When a Room's speakers are used apart again, music must go on on the speaker used then and the group must be removed.
  While the Room is merged, its speakers must be in the Merged Place's group instead.
- While a Room's speakers are chosen together, Setup must say to choose one of them if there is an echo (DL-310).

### Where music plays, and what is lowered (DL-314)

- The household must be able to choose where a Place plays music (*Play Media*) apart from where it speaks
  (*Spoken response output*), from the same speakers. Until it does, music must play on the speaker for spoken answers, and
  the page must say so.
- Music that is asked for, moved or follows a Person, the Resume Volume and its learning must use the *Play Media* speaker
  only. Spoken answers and the Announce Volume must use the *Spoken response output* speaker only.
- While a voice assistant in the Place listens and answers, every speaker in the Place's vocabulary that is playing must drop
  by Duck % and then return, whether or not it is chosen for anything. A speaker known to Home Assistant twice must drop once.
- Music playing on one speaker must not be taken to a speaker group that is used only for answers.

## The six questions Room Configuration answers

1. What do you call this?
2. What can I do here?
3. Which devices participate?
4. Which devices are intentionally excluded?
5. Which sensors contribute to composite room truth?
6. Which vocabulary terms are available in this room?

**These questions must be preserved. This discovery must not be lost.**

> Question 5 is preserved verbatim. In canonical terminology, "composite room truth" means a
> **Composite Fact** scoped to the Room — a fact Truth derives from more than one eligible contributing
> sensor. It is unrelated to the superseded term "Composite Room". See
> [../models/glossary.md](../models/glossary.md).

---

## What Room Configuration will never guarantee

- That a participating capability is currently available
- That a composite fact is currently true
- That a resident is permitted to use an exposed capability
- That an exposed term is currently actionable
- That decorative presentation character (**DL-100**) grants disclosure authority, selects a
  Reasoning Provider, or overrides a Person-borne accessibility/accommodation or
  required-comprehension-language requirement — those remain Operational Trust's and Continuity's
- That a deliberately-excluded asset is unavailable, broken, or native-hidden/disabled, or that a
  native `hidden`/`disabled`/absent-Assist-exposure flag alone proves household exclusion intent —
  exclusion and availability are never conflated (**DL-103**)

---

## What consumers may rely upon

| Consumer | May rely upon |
|---|---|
| Truth | The eligible-contributor set for each Room-scoped Composite Fact |
| Continuity | The configured experience endpoints for the Room |
| Operational Trust | Room-scoped definitions used in policy evaluation |
| Concierge | Room Context, the exposed capability set, the exposed-term list, resolved targets |

---

## What consumers must never assume

- That every device in a Home Assistant Area participates in the Room
- That participation implies exposure
- That exposure implies authority
- That a non-participating device is an oversight — read the participation state; `not_selected` and
  `deliberately_excluded` are different answers
- That Room Help may be generated from device inventory

> **Room Help must be derived from the configured exposed capability set and vocabulary, never
> generated from raw device inventory.**

One configuration, many surfaces: voice, panel, and Room Help all present the **same** exposed set.

---

## Voice assistant context

A voice assistant is a **participating capability assigned to a Room**. The Room is the context. The
device is not the context. **"Voice assistant" denotes any participating capability assigned a
`voice_input` Interaction Function Assignment, whether an integrated device or a dedicated
microphone/array; the device that captures an utterance is never assumed to be the device that
delivers the spoken response** — see
[../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md)
(**DL-90**, accepted).

Resolution order:

1. The voice assistant device that received the utterance
2. Its assigned Room
3. The Room's configuration
4. The Room's vocabulary
5. The Room's exposed capabilities
6. The Room's authority scope

Prohibited:

- Resolving context from the device name
- Resolving context from the Home Assistant Area alone when a Room definition exists
- Searching all devices in the home for a matching name
- Treating two voice assistants in the same Room as two different contexts

Two voice assistants assigned to the same Room resolve **identically**.

---

## Sensors and Composite Facts

| Step | Owner |
|---|---|
| Declare each Environmental Purpose's **Primary Authority** (**DL-62**) | **Room Configuration** |
| Calculate the Authority-Derived Fact, or a Formula-Derived Fact where the purpose is derived | **Truth** |
| Choose sensors at runtime | **Nobody — this is prohibited** |

Concierge must not select sensors at runtime. Truth must not invent the inventory. Room Configuration
must not calculate the fact. **Same-purpose sensor aggregation is not the ordinary path** — see
[../models/room-configuration.md](../models/room-configuration.md), *Primary Authority is required for
the ordinary path (DL-62)*.

---

## Uncertainty and unknown representation

| State | Meaning |
|---|---|
| `configured` | The Room is fully defined |
| `partially_configured` | The Room exists but a required element is missing |
| `unconfigured` | No Room definition exists for this context |
| `unresolved_context` | The originating device is not assigned to any Room |

---

## Failure and degradation behavior

| Condition | Behavior |
|---|---|
| Room Context cannot be resolved | Do not guess a Room. State that the context is unknown and ask. |
| **The originating interaction surface is not bound to a Room** | Report `unresolved_context`. **Never infer a Room from the surface, its name, or its owner.** Record the reason in the Decision Trace. Resolution is open decision **OD-73** |
| A participating asset is unavailable | Report the capability as unavailable; do not remove it from configuration |
| A vocabulary target no longer exists | Report a broken mapping as a configuration problem; do not substitute |
| A Merged Room's constituent is unavailable | The Room remains the Room; report reduced capability and coverage |
| Configuration is unreadable | Fail closed. Consumers treat the Room as `unconfigured`, not as unrestricted. |

### Merged Place recovery after unexpected deletion (DL-179)

> Owner-approved DEC-03 (DL-191, 2026-12-19): configuration moves from config subentries to
> `htbw.household`, the recovery snapshot source becomes `htbw.household`, and the subentry-deletion
> trigger is replaced by member-Area deletion and Store loss. The guarantees below describe the current
> implementation, for which P-09 acceptance continues; the adapted trigger requires separate Owner
> runtime acceptance after implementation.

A Merged Place's configuration subentry remains its only authority. Home Assistant allows an
administrator to delete it from the Integration page with no veto, so Room Configuration guarantees:

| Guarantee | Statement |
|---|---|
| Evidence exists before loss | A recovery-only copy of each Merged Place is kept from its creation and updated after every governed change. It is never read for ordinary behaviour |
| Loss is reported, never hidden | A Merged Place removed without a governed Unmerge is reported through Home Assistant Repairs, on the Integration |
| No silent restoration or removal | Restoring it, or permanently removing its evidence, happens only after an administrator's explicit choice. Ignoring the report changes nothing |
| Restoration is exact or nothing | The same identity, name, Areas and configuration, verified against the copy. Different Areas or names are never substituted; a mismatch or refusal keeps the evidence |
| Unmerge is not deletion | A governed Unmerge distributes configuration as before and raises no recovery report |

**Not guaranteed:** recovery of a Place or Merged Place whose configuration was lost before protection began, and a complete Change Record of recovery (*Configuration history* below; the recovery event history is interim). Recovery of an individual Place's configuration is provided by the Configuration Recovery Foundation (DEC-05).

---

## Privacy constraints

Exposure is a privacy decision. A capability exposed in a Room is addressable by anyone who can speak
in that Room, including guests and children. Sensitive capabilities must be protected by Operational
Trust authority, never by obscurity.

---

## Explainability contributions

Room Configuration supplies: the resolved Room Context and how it was resolved; the vocabulary
resolution and its mapping source; whether a target was excluded deliberately; the configured Primary
Authority (or Formula-Derived Fact inputs) behind any Truth Fact used.

A resident asking why something did not respond must be able to hear "the Beam is deliberately not
part of *Speakers* in this room."

---

## Configuration history

Room Configuration owns the history of its own records and guarantees the following.

| Guarantee | Statement |
|---|---|
| Every governed change is recorded | A Change Record names the subject, change type, prior state, new state, Effective Time, Recorded Time, actor or initiating process, reason where supplied, and prior and new version references |
| The three participation states survive in history | **participating**, **not selected**, and **deliberately excluded** are never collapsed in a historical record, exactly as they are never collapsed in the present |
| Past decisions reference past configuration | A decision references the exact configuration version applied at the time, so changing configuration today never rewrites yesterday's explanation |
| Runtime reads the present | Resolution uses the Current Projection. Historical records are never the runtime query path |
| Gaps are reported | Where a historical configuration version cannot be resolved, the limitation is reported; today's configuration is never presented as though it applied then |

**Consumers must never assume** that the configuration they read now is the configuration that applied
to a past decision.

See [../models/temporal-record.md](../models/temporal-record.md).

---

## Open decisions

| ID | Question |
|---|---|
| OD-01 | Home Assistant representation strategy for Room Configuration, including the persistence shape of Change Records, Snapshots, and Current Projections. Persistence carrier: config subentries (DL-151). A move to integration-owned `Store` storage, required by the Owner's 2026-12-15 target of no visible Room subentries, is proposed in [the consolidation review](../governance/behaveswell-core-architecture-consolidation-review.md) Part XXV and **not approved** |
| OD-02 | **Closed — DL-43, DL-44, DL-45.** Participation and vocabulary definitions are located through a governed artifact reference; encoding remains capability-specific |
| OD-10 | Whether Floors are a first-class scope |
| OD-11 | **Closed — DL-67.** A Merged Room is a curated conversational interaction context; a Physical Room participates in at most one Merged Room at a time |
| OD-37 | Snapshot triggers, cadence, and scope per responsibility |
| OD-38 | Version identity, correlation, and causation identifier strategy |
| OD-73 | **Interaction-Surface Room Context Resolution** — Room Context for a surface not bound to a Room, and the `room_context.resolved_from` enumeration |
| OD-61 | **Closed — DL-60.** Room Environment Standard, native Area environmental slot proposal behaviour (mirroring OD-14), Primary Authority/Secondary/Composite/Excluded disambiguation (later narrowed to three states by **DL-62**), Merged Room environmental candidates, and derived purposes accepted. *Amended 2026-12-01 by **DL-157**: Area temperature/humidity slots are the Primary Authority where their semantics fit* |
| OD-17 | **Closed — DL-62.** Primary Authority is required and deterministic for every directly measured Environmental Purpose, identically for a Physical Room and a Merged Room; Composite Contributor is removed from the ordinary path; Formula-Derived Fact governance is accepted. Conflict resolution remains **OD-19** |
| OD-70 | **Closed — DL-68.** Merged Room native representation: **accepted, no native representation.** No proven consumer requires a projection; Area/Floor/Group/Scene are rejected as representations; Label is not adopted; Assist/Conversation must never receive one |
| OD-79 | **Closed — DL-100** (Issue #152). Room decorative presentation character (persona, configured TTS voice) is Room Configuration's, distinct from equipment/interaction-function relationships; precedence against Continuity's Person-scoped preferences and requirements is [../models/continuity.md](../models/continuity.md)'s own |
| OD-12 | **Closed — DL-103** (Issue #137). Deliberate exclusion is metadata explaining the Deliberately Excluded Participation value, never a fifth **DL-11** state; closed reason taxonomy `privacy` / `designated_use` / `other` (mandatory note); scope already inherent in the Participation record; temporality reuses **DL-56**'s "in effect until changed"; native Home Assistant flags never copied or treated as proof of household rationale |

## Related documents

- [../models/room-configuration.md](../models/room-configuration.md)
- [../models/room.md](../models/room.md)
- [../models/temporal-record.md](../models/temporal-record.md)
- [contextual-vocabulary-contract.md](contextual-vocabulary-contract.md)
- [truth-contract.md](truth-contract.md)
- [../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md](../architecture/adr-stable-endpoint-identity-and-network-boundary-independence.md) — stable endpoint identity and network-boundary independence (**DL-87**–**DL-89**, accepted at **#195**)
- [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md) — decoupled `voice_input`/`spoken_response_output` Interaction Function Assignments (**DL-90**/**DL-91**, accepted)
