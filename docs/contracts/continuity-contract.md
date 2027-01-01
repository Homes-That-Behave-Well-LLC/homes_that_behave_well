# Continuity Contract

> **Document status: Canonical contract.**
> Responsibility: **Continuity**. Models: [../models/continuity.md](../models/continuity.md),
> [../models/experience-and-session.md](../models/experience-and-session.md).

---

## Owning responsibility

**Continuity — what should be remembered, resumed, or transferred?**

**Continuity is more than storage and more than a preference list.** Any document treating Continuity
as persisted state alone is superseded.

**Continuity is not a child of Stewardship.** Stewardship owns the history of its own records \u2014
obligations, significance, maintenance, service, and caretaker assignment \u2014 under the shared temporal
model. Continuity may consume that history; it never becomes its owner. Conversely, **no general
preference, Follow-Me behaviour, resume behaviour, transfer behaviour, or experience restoration moves
into Stewardship**. See [../models/continuity.md](../models/continuity.md).

---

## What Continuity guarantees

- Person-scoped preferences and room-scoped experience settings, explicitly distinguished
- **Preferred delivery and preferred presentation**, and the re-presentation preference (**DL-99**,
  resolving **OD-48**) — opt-in, Person-scoped, optionally refined by Category/Urgency; no HTBW-wide
  default repetition count or cooldown exists. **The ordinary presentation-preference dimensions**
  (verbosity, explanation depth, citation, convenience modality, locale, choice among supported
  languages) **and the Person-borne requirement class** (accessibility/accommodation,
  required-comprehension language — never overridable by any Room setting) **are enumerated and their
  precedence against Room decorative character settled by DL-100, resolving OD-79.** Room decorative
  character (persona, configured TTS voice) is **not** Continuity's — it belongs to Foundation/Room
  Configuration
- Active session state: identity, experience class, owner, participants, origin Room, current Room,
  state, and lifecycle
- Transfer intent: Follow-Me enabled or disabled, ask-before-transfer, never-transfer. **Mutable
  within the same Session via a Change Record (resolved — DL-127)**: "leave it here" sets it to
  never-transfer; "take it with me" sets it to Follow-Me, requiring no known destination at that
  moment. Neither transition creates a successor Session or rewrites prior history.
- Transfer and resume **eligibility**, with blocking attribution
- Experience history and resume candidates

---

## Scope rules

| Person-scoped | Room-scoped |
|---|---|
| Preferred artist | Last song played in the room |
| Preferred genre | Last genre played in the room |
| Preferred album | Music volume |
| Preferred playlist | Duck volume |
| Personal media defaults | TTS volume |
| Personal Follow-Me setting | Current room experience |
| Current personal media session | Room-specific resume state |

> **Preferred artist, genre, album, and playlist are person-scoped rather than person-plus-room
> scoped, so preferences may follow a person across rooms.**

This rule is preserved deliberately.

**Room-scoped granularity follows Room Configuration's participating capabilities.** Where a Room's
vocabulary term resolves to several configured fixtures, "Room-specific resume state" is recorded and
restored per participating fixture, not collapsed into one room-wide value — mirroring the Primary
Authority granularity Room Configuration already uses per Environmental Purpose (**DL-60**, **DL-62**).

**Guest and default experience are not a third scope.** A guest or default experience (for example, a
default music genre when no identified Person's preference applies) is either the already-accepted
**Guest fallback Person Extension** (**DL-71**) consulted as ordinary person-scoped Continuity, or a
Room Configuration **Configured Default** — never a remembered preference and never a fabricated
Person invented to hold a Room's taste. **Which of these applies reuses the already-accepted order**:
Person-scoped Continuity applies only where Identity sufficiently identifies the Person; Room-scoped
Continuity (including a Configured Default or a Last Stable Observed Value) is the shared baseline
otherwise. **DL-124** resolves the value-class taxonomy and restoration mechanics; the general
cross-type precedence mechanism is **resolved as DL-126** (**OD-04** — Candidate Value/Preference
Resolution is Continuity's Operation A, consuming this taxonomy unchanged; the Current Explicit
Request outranks a stored preference as evidence of present intent within that same operation, but
never bypasses Operational Trust's ceiling evaluation). Consistent with DL-126: an explicit resident
request is never overridden by remembered state of any scope — see the Concierge Contract hard
prohibition that a preference is never treated as an instruction.

### What is *not* in either column

A record does not become Continuity's because it is personal, remembered, or emotionally significant.

| Not Continuity's | Owner |
|---|---|
| An observation of what someone did | The responsibility that observed it, as a **Domain Event** |
| A pattern that has not been accepted | Nothing. *Nothing behavioural* until accepted (**P26**, **DL-21**) |
| Any Fact, current or historical | **Truth** (**P28**) |
| Care obligations and their history — medication, veterinary, maintenance, inspection, irrigation | **Stewardship** |
| Rainfall, forecast, soil-moisture, and every other environmental observation | **Truth** |
| Calendar contents, mailbox contents, playback position, provider recommendations | **The source system** (**DL-46**, **P21**) |
| The Person-to-external-service association | **Foundation** — resolved as **DL-139** (OD-77) |
| A recommendation | Nobody, as truth. A Reasoning Provider *owns nothing* (**OD-67**) |

**A remembered value is not a Fact.** **Resolved as DL-124**: the canonical classes are Last Stable
Observed Value (dwell- and, where Person-scoped, attribution-gated), Configured Default, Person
Preference, and Room Preference. Restoration **reproduces** the stored value, gated by the existing
precondition set; derivation is not authorised.

**There is no Journey, checkpoint, or progress-marker construct.** Resuming a book is a Session with a
resume candidate and a **Governed Reference** to provider-owned state. **An explicit Follow-Me is a
lifecycle-bound pending intent, never a time-windowed candidate (resolved — DL-128, OD-25)**; resuming
an **ended** Session by fresh explicit request is already governed by **DL-122**'s Experience History
retention plus **DL-46**'s provider-owned availability, requiring no separate duration.

---

## Household control of learned values

Owner-approved 2026-12-29 (DL-248), within DL-124. Built for a speaker's volume in Core 0.40.0 (DL-300), where one Resume
Volume holds what was set by hand or learned, and for lights in Core 0.45.0 (DL-305).

- The household turns learned behavior on or off for each capability that has a level to learn, in
  Capability settings and permissions. Turned off, nothing new is learned and the default from Setup is used. It is
  not a permission: it gives nobody access and takes none away.
- Learned behavior starts on for lights and speakers and off for every other capability, thermostats
  included (DL-251).
- How long a level must hold before it is remembered is set by the household for each category in Core
  Settings, starts at 2 minutes, and is the same in every Room.
- A temporary change, such as music ducked for an announcement or lights dimmed by an automation, is
  never learned.
- The learned level and the default from Setup are shown as two values. The learned level is what
  resumes; the default is used until something has been learned or after a reset.
- Brightness is remembered per light. Music, duck and message volume are remembered per Room and applied
  to every speaker in the Room.
- A colored light's color must be remembered with its level. BehavesWell must turn a light that is off on at its own level
  and color, and must leave a light that is already on as it is (DL-305).
- Each light's resume level and color must be shown on its Place's Overview to whoever may view the light, must be changed
  there only by whoever may control it, and each change must be kept with who made it or that it was learned (DL-305).
- A Merged Place has a music, duck and message volume of its own. They start as the average of its Rooms',
  are changed and learned for the Merged Place only, and end at Unmerge; each Room keeps its own
  throughout (DL-301).
- Where a Room uses its speakers together, each must have a Resume Volume of its own, set by hand or learned with the
  balance they have then, and the Room's must be their average (DL-308).

### Moving music between Places (DL-301)

- Music must move with its queue, and start at the destination's Resume Volume.
- Music must not move to a Place where music is already playing; the home must say so.
- Music that isn't in Music Assistant's queue, such as AirPlay's, must be refused with that reason.

### What is playing (DL-317)

- While a Place has music, its Overview must say under Truth what plays, on which speakers, at which volume and whether it is
  paused, and where it comes from when that isn't Music Assistant. Entire Home's Overview must list each Place with music.
  Without music, neither may be shown.
- Each Place's music must be shown only to whoever may ask what plays there, by the same rule as the spoken question, and
  must never say whom it follows.
- Where no music is seen, the home must say that it sees none, not that there is none; asked to move it, it must say that
  music started from a phone may be impossible to see or move.

### Music that follows a Person (DL-312)

- Music must follow a known Person from Room to Room only after they asked for it, until it ends, and must never be
  offered or started without being asked for.
- The music must wait until the Person's allowed devices have settled in a Room: longer when only one names a Room, longest when
  they disagree, and never while none is more reliable. A moment without a Room, or a device in a Room whose sensors detect nobody,
  must not move it.
- Each Person must be able to choose, in their own settings, how long it waits in another Room when the level for where
  they probably are is High, Moderate and Low; the Overview must show each. The level must be the one their page shows, by the
  same rule (DL-313, DL-316).
- It must not go where music is already playing, and the home must say so there once; nor to a Room without a usable speaker.
- It must end when the Person says so, when the music is stopped, replaced or moved by request, and when the Person
  allows no device any more. Pausing must not end it, and paused music must not move.
- Every move must pass the same permission checks as a request to move music there, and must be recorded as made because of
  the request to follow. Its title must say that the music followed, not that it was moved,
  and the requests to follow and to stay must be recorded too (DL-313).
- While music follows a Person, their own Overview must say so under Continuity, name the Place it is in, and let them
  stop it there. While none does, nothing about it may be shown (DL-315).
- When they seem to have gone to another Place and the music isn't there, it must say which Place, and that the move is
  pending or why the music stays. It must not repeat where their devices are (DL-315).
- Only the Person themselves may see it or stop it there, signed in to their own account (DL-315).


---

## Three modes

| Mode | Example |
|---|---|
| Explicit | "Have the music follow me." |
| Assisted | A pending Follow-Me intent (destination unresolved at request time) reaches a Room; Concierge confirms before continuing it there. **Never an unprompted offer from mere historical activity (resolved — DL-128, OD-25)** |
| Autonomous | The Jazz session moves with Tom without asking, because policy permits it |

**Which mode applies is determined by Operational Trust, not by Continuity.**

---

## The decisive boundary

> **Continuity does not choose the final action.**

Continuity supplies state, intent, and eligibility. Concierge decides. Operational Trust authorizes.

---

## Transfer versus resume

| | Transfer | Resume |
|---|---|---|
| Precondition | The session is active | The session is not active |
| Effect | Moves a running session between Rooms | Re-establishes a previous session |
| Blocked by | Destination mode, existing experience, authority, availability | **DL-122** Experience History retention/availability, authority, availability |

**Movement between constituent Physical Rooms inside the same Merged Room is neither a transfer nor a
resume.** No Room Context changed.

---

## Follow-Me eligibility

Follow-Me is a **policy-governed handoff**, not motion-triggered movement. All must hold:

- Follow-Me is enabled for the person or session
- Identity is resolved with sufficient confidence
- The room transition is unambiguous — origin and destination known and different, **or the
  destination was explicitly supplied as part of the Follow-Me request itself (resolved — DL-128)**
- Manual-stop protection is not active
- Manual-stop cooldown is not active
- The destination Room has configured, valid, available playback targets

Representable blocks:

- Follow-Me disabled or never-transfer set
- Identity unresolved, ambiguous, or below threshold
- Room transition ambiguous or missed
- Origin or destination Room unavailable
- Destination Room mode prohibits incoming media
- An existing experience in the destination Room has priority
- Another person's session would be displaced without authority

Each block is a **reason** and must reach the Decision Trace.

### Pending Follow-Me intent (resolved — DL-128)

An explicit "follow me" establishes a **pending Follow-Me intent**, lifecycle-bound rather than
time-bound: **Current → Pending → Settled | Cancelled | Superseded | Blocked.** There is no "expired"
state. **One pending Follow-Me intent exists per Person**; a new Follow-Me request for a different
active experience **supersedes** the prior one (the existing Governed-Reference Supersedes/
Superseded-by pattern), which is then retained only as history, never queued or re-offered. An
unqualified "follow me" resolves without asking where exactly one current eligible experience exists;
Concierge asks rather than guesses where more than one exists; absent any eligible experience, nothing
is manufactured from Experience History or provider history. A destination may be left unresolved at
initiation or explicitly supplied ("follow me with the music to the Den") — an explicit destination is
current-intent/target-context evidence, never evidence of physical presence, and never bypasses
applicable governance; Decision Trace distinguishes this provenance from Identity-derived location.

---

## What consumers may rely upon

| Consumer | May rely upon |
|---|---|
| Operational Trust | Session ownership and participants, to evaluate displacement authority |
| Concierge | Preferences, session state, intent, eligibility, and blocking attribution |
| Concierge | The resident's **Communication re-presentation preference** (**DL-99**) — a sibling within the informal Follow-Me preference family, its own object with its own default posture |

## What consumers must never assume

- That eligibility means the transfer will happen
- That a preference is a fact
- That a preference is an instruction
- That a resumed session retains authority granted at its start
- That a missing preference may be replaced by a silent platform default
- That a re-presentation preference is permission to deliver — permission is Operational Trust's
  (**P32**)
- That Follow-Me media eligibility governs Communication re-presentation — they are separate
- That a Room's configured decorative baseline (**DL-100**) is a fabricated Person preference
  substituted for a missing one — it is an independently configured Room Configuration value,
  governed on its own terms, never a stand-in invented because a Person preference was absent
- That accessibility/accommodation or required-comprehension language is an ordinary preference
  subject to precedence — it is a **Person-borne requirement** (**DL-100**) that no Room setting may
  override

---

## What Continuity will never do

- Decide whether a transfer happens
- Establish whether music is already playing (Truth)
- Grant authority to displace another person's session (Operational Trust)
- Own obligations (Stewardship)
- Perform playback
- Own Communications, delivery decisions, delivery surfaces, or delivery history (Concierge)
- **Formulate or present a recommendation** — *Continuity feeds Concierge; Continuity does not choose*
- **Own another responsibility's history**, however personal that history is
- **Hold a second copy of source-owned content** in order to explain it later (**DL-46**)

---

## Uncertainty and unknown representation

Blocking is expressed with attribution rather than as a bare boolean:

```
transfer_eligible: false
blocked_by:        operational_trust
reason:            destination_room_mode_prohibits_incoming_media
fact_reference:    primary_bedroom.mode = nighttime
```

---

## Failure and degradation behavior

| Condition | Behavior |
|---|---|
| Platform restart during an active session | Do not fabricate a session; re-establish only what is verifiable; offer resume where eligible |
| A room transition is missed | Do not retroactively transfer; treat the newly observed Room as current and record the gap |
| A configured speaker group is partially unavailable | Apply the configured partial-availability policy; record which members were unavailable |
| Preferences unavailable | State that the preference could not be read; never substitute a platform default silently |
| Two sessions claim one endpoint class | Surface the conflict to Concierge; never merge or terminate unilaterally. A suppressed transfer and a fresh request that cannot start are distinct outcomes — see **DL-102** |

---

## Privacy constraints

Preferences, session history, and room-to-room movement patterns are personal data. Visibility is
governed by Operational Trust policy. Guests must not see residents' preferences or history.

---

## Explainability contributions

Every transfer, suppression, resume offer, and refusal records the intent, the eligibility outcome, the
blocking reason, and the responsibility that supplied it.

A suppressed transfer must be explainable as a deliberate outcome, not as a failure.

---

## Open decisions

| ID | Question |
|---|---|
| OD-24 | **Closed — DL-127.** No Session Merge construct exists; competing-session scenarios resolve via already-named mechanisms (participant join, displacement, transfer suppression, grouped playback within one Merged Room, multi-Room target expansion) |
| OD-25 | **Closed — DL-128.** Superseded/reframed: time-based per-class resume windows retired in favor of a lifecycle-bound pending Follow-Me intent model; resuming an ended Session is already governed by DL-122 + DL-46 |
| OD-26 | **Resolved as DL-122.** Experience History is one governed record class, Room context + optional Identity-exclusive Person attribution; retention follows attribution, never duplicated; duration configured in Room Setup/Person Setup, never globally, as a hybrid of enumerated presets plus a custom numeric override |
| OD-27 | **Closed — DL-102.** Concurrency governed by endpoint-class contention, not Session/Experience class; suppressed-transfer vs. conflict-reported-not-started outcomes defined; duplicate playback is a semantic-only (`Current Room`) guarantee, never a provider-render guarantee |
| OD-48 | **Closed — DL-99.** Re-presentation preference for outstanding Communications — opt-in, Person-scoped, optionally refined by Category/Urgency; no HTBW-wide default repetition count or cooldown; not coupled to Follow-Me media eligibility |
| OD-77 | **Closed — DL-139.** Foundation owns the Person-scoped External-Resource Association assignment, mirroring DL-115's Home-scoped assignment |
| OD-78 | **Closed — DL-124.** Remembered-value classes and restoration semantics |
| OD-79 | **Closed — DL-100.** Presentation preference scope and precedence — Room decorative character belongs to Foundation/Room Configuration; accessibility/accommodation and required-comprehension language are non-overridable Person-borne requirements |

## Related documents

- [../models/continuity.md](../models/continuity.md)
- [../models/experience-and-session.md](../models/experience-and-session.md)
- [operational-trust-contract.md](operational-trust-contract.md)
- [../scenarios/continuity-use-cases.md](../scenarios/continuity-use-cases.md)
- [../scenarios/follow-me-media.md](../scenarios/follow-me-media.md)
- [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md) — a context-dependent voice follow-up must not be routed to a fast path that loses required Continuity state (**DL-91**, accepted)
