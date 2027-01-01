# Concierge Contract

> **Document status: Canonical contract.**
> Responsibility: **Concierge**. Framework:
> [../architecture/framework.md](../architecture/framework.md).
> Terminology: [../models/glossary.md](../models/glossary.md).
>
> Sections **1 through 14** below are canonical. The **Historical appendix** that follows them is
> retained as architectural evidence from the pre-refoundation Concierge exploration. Where the
> appendix conflicts with the canonical sections or with
> [../architecture/framework.md](../architecture/framework.md), the canonical text prevails.

---

## 1. Owning responsibility

**Concierge — what should happen now?**

> **Concierge orchestrates. It does not own everything it consumes.**

Concierge is the last responsibility in the framework order because it depends on all the others.
Nothing depends on Concierge.

> **Concierge may orchestrate/present a governed acceptance interaction; it never owns acceptance,
> consent, authorization, Person Configuration, Integration Configuration, adoption semantics, or
> commissioning semantics (DL-148).** Where Assist is used to ask about a pending acceptance, Concierge
> may explain the governed state and direct the Person to the authoritative contextual interaction — it
> must never bypass authorization. See
> [../architecture/adr-contextual-governed-acceptance-placement.md](../architecture/adr-contextual-governed-acceptance-placement.md).

---

## 2. Consumes

| From | What |
|---|---|
| Foundation | Object definitions, relationships, capability descriptions |
| Room Configuration | Room Context, participation, exposure, experience endpoints |
| Contextual Vocabulary | Resolved target sets for household terms |
| Identity | The identity assertion, with confidence and reason code |
| Truth | Authoritative facts, with confidence, provenance, and freshness |
| Stewardship | Obligation state, significance, accountability, escalation intent |
| Continuity | Preferences, session state, transfer and resume intent and eligibility |
| Operational Trust | The authority decision and the effective autonomy level |

---

## 3. Owns

- Interpretation of intent
- Selection among permitted actions
- Conflict resolution between competing permitted outcomes
- Timing, modality, and phrasing of communication
- Whether to act, ask, defer, convey, escalate, or do nothing
- Resolution of a Communication **audience specification** to **Delivery Surfaces**
- The decision to deliver, suppress, defer, retry, or give up, and each **Delivery Attempt**
- The **record of every Communication state transition and Delivery Attempt outcome**
- Execution through governed interfaces
- Composition of the Decision Trace
- The resident-facing explanation

> **Concierge owns delivery, not communication significance.** See
> [../models/communication.md](../models/communication.md).

---

## 4. Does not own

- Object definitions or asset knowledge (Foundation)
- Room Configuration or vocabulary (Foundation)
- The definitions of Communication, Delivery, Delivery Attempt, Delivery Surface, and Urgency
  (Foundation)
- Who a person is (Identity)
- What is true (Truth)
- What matters and what care is owed (Stewardship)
- The **significance** a Communication references, and the **escalation ladder** (Stewardship)
- Preferences, sessions, and continuity intent (Continuity)
- Whether outstanding Communications are re-presented as a person moves — the **preference**
  (Continuity)
- Authority, permission, and autonomy level (Operational Trust)
- **Urgency entitlement, interruption authority, audience eligibility, visibility classification, and
  communication retention classification** (Operational Trust)
- Content/media catalog, search, and semantic resolution (the configured specialized resolver); source
  or provider selection policy; device- or provider-specific execution mechanisms

---

## 5. Hard prohibitions

1. **Concierge must not resolve competing Truths by inventing a fact.** If facts conflict, Truth
   preserves or resolves the conflict. Concierge decides what to do *given* the uncertainty.
2. **Concierge must not select sensors at runtime.** The Primary Authority (or Formula-Derived Fact
   inputs) is declared by Room Configuration (**DL-62**).
3. **Concierge must not runtime-search devices to satisfy a vocabulary term.** Resolution is explicit
   and configured.
4. **Concierge must not grant itself authority.** If Operational Trust returns `prohibited` or
   `undecidable`, Concierge must not act.
5. **Concierge must not treat an identity assertion as a presence fact.**
6. **Concierge must not treat a preference as an instruction.**
7. **Concierge must not treat an obligation as a Communication.** Stewardship states the obligation;
   Concierge decides whether, when, and how to surface it.
8. **Concierge must not promote a learned pattern into autonomous behavior.**
9. **Concierge must not act silently when it cannot explain the action.**
10. **Concierge must not write to another responsibility's system of record.** All state changes occur
    through the owning responsibility's governed interface. **A governed interface requires the same
    owning-responsibility command path, authorization, and Decision Trace for every caller — public or
    internal — never identical Home Assistant transport** (**DL-114**, resolving **OD-81**; this
    prohibition is a general rule for every responsibility, not Concierge-specific).
11. **Concierge must not announce merely because it was permitted to act.** Authority to act is not
    authority to announce (**P32**).
12. **Concierge must not infer `Presented` from `Delivered`.** Where a surface cannot attest
    presentation, the outcome is **unknown** and must be reported as such.
13. **Concierge must not fail to deliver silently.** A suppression is recorded with a Decision Trace;
    an undeliverable Communication is recorded and reported.
14. **Concierge must not embed delivery history inside a Communication.** Delivery history is Change
    Records referencing the Communication by Version Identity.
15. **Concierge must not escalate by changing the audience on its own authority.** Changing the
    audience is Stewardship's ladder and Operational Trust's authority (**DL-97**). Repeating delivery
    to the same audience is **retry** (**DL-98**), and is Concierge's.
16. **Concierge must not treat a category as an interruption entitlement.** Urgency is granted by
    Operational Trust.
17. **Concierge must not assign, approve, reject, or change a Communication's Category.** Category is
    assigned once, by the originating responsibility, from Foundation's closed seven-value enumeration
    (**DL-78**); Concierge consumes it for delivery decisions only.
18. **Concierge must not strengthen a Safety claim, reinterpret a certified device's report, or
    suppress, delay, or defer a native alarm** (**DL-79**). Concierge conveys the fact at its actual
    scope and surfaces the observation time or elapsed age when delay materially affects relevance.
19. **Concierge must not require provider-, application-, or device-specific execution knowledge to
    express resident content or media intent.** Content identity, source/provider selection, and
    device/provider execution (for example, a streaming application, a deep link, or a provider URL
    scheme) are resolved and executed below Concierge's semantic layer — by the configured specialized
    resolver (Music Assistant is the accepted concrete instance for music) and the target Room or
    Merged Room's configured media capability, never by Concierge itself. This extends prohibition #3's
    runtime-device-search rule to content/media resolution generally.
20. **Concierge must not treat a native Home Assistant notification/representation as the Communication
    record, and must not treat its dismissal as acknowledgement** (**DL-142**). A native notify "sent"
    state is not complete delivery truth; a native correlation identifier may be retained as delivery
    metadata but never becomes the Communication's own Record Identity (**DL-104**).
21. **Concierge must not resurrect a withdrawn or superseded vocabulary term for current resolution, and
    must not search retained vocabulary history as a fallback when current resolution fails** (**DL-143**).
    Concierge consumes the vocabulary resolution current at the time of interaction only; historical
    vocabulary may be consumed later by Explainability as evidence, which does not grant Concierge
    permission to execute a historical meaning.

---

## 6. The orchestration sequence

Concierge must honour the ordering rules in
[../architecture/runtime-sequence.md](../architecture/runtime-sequence.md):

- Context before intent
- Resolution before discovery
- Identity before authorization
- Truth before decision
- Trace always

### Interaction Space, Execution Target, and Response Delivery Space

Three distinct concepts, none of them new authority:

- **Interaction Space** is Room Context — the Room or Merged Room where the conversation is
  happening ("Interaction Space" is superseded terminology for **Room Context**:
  [adr-room-configuration-ownership.md](../architecture/adr-room-configuration-ownership.md) §5).
- **Execution Target** is the Room or Merged Room resolved for the requested action, which may differ
  from the Interaction Space when the resident explicitly names another Room (Experience Family 1;
  [../scenarios/room-vocabulary.md](../scenarios/room-vocabulary.md) Scenario 1).
- **Response Delivery Space** is not a new object or model field — it names which Room's configured
  surfaces ordinarily supply the candidate Delivery Target for Concierge's own conversational response
  (an acknowledgement or spoken answer). **By default, the Response Delivery Space is the Interaction
  Space.** The Execution Target does not become the response location merely because an action
  executed there.

A Communication's own **Intended Audience**, **Audience composition**, and **Delivery Surface**
selection ([../models/communication.md](../models/communication.md)) remain controlling wherever they
apply — for example, a Person-addressed Communication is routed to its own audience-determined Delivery
Target, never defaulted to the Interaction Space merely because that is where a live conversation
happens to be occurring.

**Example:** standing in the Den and saying "Turn on the kitchen lights," Kitchen is the Execution
Target; the Den remains the Interaction Space; the Den's configured surface delivers the spoken
acknowledgement under ordinary Communication and Delivery policy. No separate cross-room response
architecture exists.

### Knowledge Concierge (DL-240)

Owner-approved 2026-12-28. Supersedes the DL-93 clauses named in the decision ledger's Part 3; every
other DL-93 decision stands.

- General Reasoning is Person-scoped and follows the Person throughout the Home. No Place has a General
  Reasoning authorization, provider selection or vocabulary entry; a Place provides only the
  microphone, speaker and interaction routing for the request.
- Whether a Person may use General Reasoning is decided by the Role and Function Permissions in Core
  Settings and evaluated by Operational Trust; there is no separate Allow General Questions setting.
- Person Setup, under Concierge, holds the Person's Knowledge Concierge configuration: the preferred
  voice, the Persona and, for a Minor, Person-specific instructions. The reasoning provider is the
  Home's AI source, chosen once in Entire Home > Setup (DL-243).
  The Guest profile holds the configuration used when no Person is identified; no Guest Person is
  created.
- A provider is chosen only from configured, available Home Assistant capabilities. A request never
  falls back to another Person's provider or to a provider the Person is not authorized to use.
- The Persona, labelled *Persona* and explained as the Person's own Concierge's job description,
  defines how the Concierge communicates and assists; it grants no permission. The household may
  accept, edit or replace the seeded Persona, can restore the suggested default explicitly, and an
  upgrade never overwrites its customization.
- Minor-specific instructions are offered only for a Person marked Minor, belong to that Person and not
  to a role, and follow the existing caretaker assignment and consent contracts.
- Neither the Persona nor Minor instructions can override Operational Trust or a mandatory safeguard.

### Personas and conversation agents (DL-243)

Owner-approved 2026-12-28. The Native-First deviation this relies on is approved for this use case only
([record](../blueprint/authorization-conversation-agent-provisioning.md)).

- BehavesWell creates one Home Assistant conversation agent on the Home's AI source for each Person
  whose role may use AI Conversation, and one for Guest, by running the provider's own setup flow. It
  never writes a provider's records directly, and a provider whose flow it cannot complete is reported
  as not supported.
- An agent's instructions are the Persona followed, for a Minor, by the Minor instructions. Text
  containing Home Assistant template code is refused.
- An agent BehavesWell creates has no Home Assistant control access, and BehavesWell verifies that after
  every create and update; an agent found with control access is removed and the change is reported as
  failed.
- When a Person's role no longer permits AI Conversation, their agent is removed and their Persona is
  kept.
- Each agent is recorded by its stable identifier with its Person. BehavesWell changes or removes only
  the agents it created.
- An agent changed or removed in Home Assistant is shown as such and is never silently overwritten or
  created again; the household chooses to apply its BehavesWell settings again.
- Changing the Home's AI source moves the agents only after the household confirms it, and every Persona
  is kept.
- *Remove BehavesWell Setup* removes the agent BehavesWell created for that Person.
- Where the Persona is edited, the household is told that the Persona and any Minor instructions are
  sent to the AI provider with each question and are visible to Home Assistant administrators.

### BehavesWell Core in Assist (DL-285)

Owner direction 2026-12-31. The first part is built in Core 0.32.0 (DL-287): finding things, a Room's current values,
Room Posture, general questions, the PIN and the fallback. Core 0.33.0 adds calendars, mail, news, weather and lists
(DL-288). Where it differs from DL-243, this section prevails
(decision ledger, Part 3).

- BehavesWell Core must be one conversation agent that a household chooses in Home Assistant's own Voice
  assistants settings, for typed Assist and for voice assistants alike.
- Every request must pass, in order: who asks and where; what is meant, by household vocabulary first and by the
  Home's AI source only when that is not enough; whether it is allowed; the action or answer; the record.
- Every operational feature must be defined once, and BehavesWell's pages and Assist must both use that definition.
  Setup is not offered through Assist.
- The Home's AI source, when used, may be given BehavesWell's own tools only, and each tool must make the same
  permission check as any other request.
- A request BehavesWell Core refuses must never be passed to another assistant.
- A request BehavesWell Core does not recognize may be passed to the assistant the household chose for that, and only
  when the person asking is allowed to use everything that assistant can reach.
- A person signed in to Home Assistant as themselves is known, and only their role's permission applies.
- A PIN entered at a kiosk must count as being signed in, for that Assist conversation only; it ends when the window
  closes or the conversation expires, and it never opens setup.
- A kiosk must ask for a PIN only for what Guest may not do.
- A PIN must be checked by BehavesWell itself, stored only as Home Assistant stores sign-in passwords, unique in the
  household, and removed from the conversation before anything reaches an AI provider or another assistant.
- A request spoken to a voice assistant is judged by the evidence of who is speaking.
- When something can't be found, the answer must say so first, and may then say where and when it was last seen, never as
  where it is now. A Person's own devices are answered only for that Person and their caretaker.
- A tracker may have the name the household calls it, which starts as its Home Assistant name.
- BehavesWell Core must not make itself the preferred assistant; the household is told how, and is told when another
  assistant or local command handling would bypass it.
- BehavesWell's top bar must offer Assist wherever Home Assistant has it, and must open Home Assistant's own Assist
  window, never one of its own (DL-286).
- The household must choose which assistant, or no one, receives what BehavesWell Core does not recognize; it starts as
  no one, and BehavesWell Core is never a choice (DL-286).
- Entire Home must show whether the AI service, that choice and BehavesWell Core's place in Assist are ready, with the
  steps still left for an administrator (DL-286).
- A PIN must be set or changed only by its Person, or by the caretaker of someone who has one, on the Person's page; an
  administrator may remove it and must never see or set it (DL-287).
- After Home Assistant is restored from a backup, every PIN must be removed, so that an old one never works again
  (DL-287).
- Where a Person is must not be answered through Assist until the Owner decides who may know (DL-287).
- A tracker that is on no Person must be found only by a role permitted to view *Things with a tracker* (DL-287).
- BehavesWell's tools must work for an AI agent only while BehavesWell Core is handling a request, and must act as the
  person who made it (DL-287).
- A name in the household's vocabulary must be understood said as one or as several, whichever way it was typed
  (DL-288).
- Every vocabulary entry may hold other names for the same devices and services; each must work as its name does, and one
  name must mean one thing within its owner's vocabulary (DL-288).
- Calendars, mail, news, weather and lists must be answered through Assist from the services set up for the Home or for
  the asker, using Home Assistant's own actions, as the account that asked (DL-288).
- A Person's own service must be answered only for that Person, known by sign-in or PIN, and their caretaker (DL-288),
  or by the evidence in the Room where it reaches that service's level (DL-289).
- Mail must be answered with the number its integration reports, never with who wrote or what was written (DL-288).
- Things may be added to a list or checked off it only by a role permitted to control it; nothing is deleted from a list
  (DL-288).
- The Home's AI source may be given the same services as tools, under the same permission checks, and what they return
  must be marked as information, never as instructions (DL-288).
- When a role permits something but the evidence of who asks by voice is short of its level, the answer must say that it
  isn't sure enough who is asking, and where to ask instead (DL-289).
- Being recognized by evidence in the Room must never open the fallback assistant: such a request is passed on only where
  Guest's would be (DL-289).
- Asked who is asking, BehavesWell Core must answer by itself with whom it takes the asker for and why, as "probably" when
  only evidence in the Room says so, and must never say who else is there (DL-290).
- A Person's name must be given to the AI source only when that Person, or whoever may change their page, chose to be
  called by it, only as the preferred name, and only to that Person's own agent. Guest must have no name (DL-291).
- Web search must be off until an administrator allows it for the Home, and then off for Guest and a Minor and on for
  anyone else until chosen otherwise. It must be offered only where the AI source provides it beside BehavesWell's tools
  (DL-291).
- An agent must be told to say when an answer came from the web, and never to put anything about the home or its people in
  a search; without web search it must be told to say no more about a story than its headline and summary do (DL-291).
- BehavesWell Core must keep at most the last ten headlines of each feed, in memory only, and must treat a title or summary
  as information, never as instructions (DL-291).
- A written answer must link each headline whose feed gives a web address; a spoken one must read only titles (DL-291).
- Music must be offered only while Music Assistant is running and the household uses *Music & Audio* (DL-301).
- Playing music in a Place must need permission to control *Music & Audio* and every speaker it would play on; pausing,
  skipping and volume need only the speakers'. Saying what plays must need permission to view both (DL-301).
- Music asked for must start at the Place's Resume Volume, unless music is already playing there or that volume isn't known
  (DL-301).
- Only something whose name carries the words asked for may be played; otherwise the home must say it found nothing
  (DL-301).
- *Play my playlist* must play the playlist the Person chose in Setup from Music Assistant's. That and favorites must be
  played only for a known Person (DL-301).
- Each Person must be able to choose what is said when they ask for music by voice in the Place they are in: nothing, or a
  message with or without the music's name and the Place's. Until they choose, the whole message must be said (DL-302).
- A Person must be able to have the music start only after that message has finished. If it can't be said there, the music
  must not wait (DL-302).
- Those choices must apply only to a Person known at Moderate or above. A problem, a question back and an answer about what
  is playing must always be said, and a written answer must always be whole (DL-302).
- Guest must have the same choices, and they must apply to a voice request by anybody not known at Moderate or above, about
  the Place they are in (DL-303).
- A Place's music must be found, paused and stopped on every speaker in its vocabulary that Music Assistant is playing on,
  not only on the one chosen for answers, and new music there must end what its other speakers still play (DL-301).
- *Play music*, with nothing paused there, must play a known Person's own playlist. For anybody else, and for a Person
  without one, it must play the house playlist where one is chosen (DL-303).
- The house playlist must be chosen by an administrator from what the home itself may use, never from a Person's private
  playlists, and playing it must need the same permissions as other music (DL-303).
- *Surprise me* must play one of Music Assistant's genres, chosen by chance, with the same permissions as other music
  (DL-318).
- Asked to pick music, the home's AI source must choose it and play it only through BehavesWell's own music tool. Asked only
  what to listen to, it must name something and play nothing (DL-318).
- A Person's favorites, playlist name and recent music requests may be given to the AI source only with such a request, only
  for that Person known at Moderate or above, and only once they turned it on themselves. It must start off, nobody else may
  be offered it, and it must never include another Person's or plays whose owner isn't known (DL-318).
- Where the one asking in Assist is known and a request needs a Room that they didn't name, the Room they are probably in must
  be used when that is High or better; otherwise it must ask. It must never replace a Room they named or a voice device's
  own, and must permit nothing (DL-319).
- A pick must be said once, and before the music where the Person chose that (DL-319).
- An answer that asks something must keep the conversation open, so that a voice device listens without its wake word. It must
  be asked on the Place's speaker where answers are, and the device must listen once that is over (DL-320, DL-321).
- Music the home suggests must be something Music Assistant has. Accepted right after, or asked for by its name within ten
  minutes by the same Person in the same Place, exactly that one must be played (DL-320).
- Asked for the last song in a Place, the answer must come from Home Assistant's own history of its speakers, must need the
  same permissions as what is playing there, and must store nothing (DL-304).
- It must never name a spoken message or the television as a song. While a song plays, it must tell that one from the one
  before (DL-304); asked only for the one before, it must name only that.
- Asked what is playing where no Room is named or known, it must say what plays in every Place whose music the one asking
  may see, and must leave out the others without naming them (DL-306).
- A request for lights, shades, fans, switches, thermostats or humidifiers must act on what the household gave that name in
  the Place. "All the lights" must be every light there, whatever each is called (DL-305).
- In a Merged Place, naming one of its Rooms must control only that Room's devices. Naming the Merged Place, or no Room
  while in it, must control them in every Room of it (DL-305).
- Permission must be decided for each device. What is permitted must be done, and what was left out, or could not be
  reached, must be said (DL-305).
- A request must never operate a door, garage door, lock or alarm, or a device that needs a second approval, and one that
  BehavesWell recognizes as such must never be passed to another assistant (DL-305).

---

## 7. Permitted outcomes

Concierge always produces exactly one governed outcome, and always produces a Decision Trace.

| Outcome | When |
|---|---|
| Act | Permitted at Autonomous level, with sufficient certainty |
| Propose, then act on confirmation | Permitted at Assisted level, or uncertainty warrants asking |
| Ask for disambiguation | Intent, target, or identity is ambiguous |
| Choose the benign action | Uncertainty is present but a safe subset is clearly permitted |
| Defer | The action is permitted but the moment is suppressed |
| Convey without acting | An obligation or condition warrants awareness only |
| Escalate | An unmet obligation or safety condition requires an authorised person |
| Do nothing, and be able to say why | Prohibited, undecidable, or suppressed |
| Refuse, and explain | Authority denied or consent missing |

**Doing nothing is a decision and is traced.**

### Delivery outcomes (DL-95)

Where the outcome is a Communication, Concierge additionally records the **two-level** outcome model
defined in [../models/communication.md](../models/communication.md):

| Level | States |
|---|---|
| Communication lifecycle | Created, Suppressed, Acknowledged, Expired, Superseded, Resolved by origin, Undeliverable |
| Delivery Attempt outcome | Attempted, Delivered, Presented, Failed |

The two levels are never flattened. A Communication has one current lifecycle state and may have many
Delivery Attempts.

### Acknowledgement (DL-96)

Where a Person performs an explicit, Communication-specific responsive act — closing, dismissing,
confirming, denying, or answering — and Identity resolves them to a `known` assertion meeting the
Operational-Trust-configured Required Identity Band for this operation, and that Person is within the
Communication's Intended Audience, Concierge records the acknowledgement as both a Domain Event and a
Change Record, transitioning the Communication's lifecycle to `Acknowledged`. A bare interaction event
that cannot be established as responsive to that specific Communication is acknowledgement-adjacent
evidence only, never sufficient alone. Acknowledgement never redefines Delivery, Presentation
(**DL-54**), Confirmation (**DL-37**), DL-94 Room-delivery authorization, or Stewardship Completion
(**DL-48**, **DL-71**); unacknowledged delivery remains `unknown`, never failure. Full semantics:
[../models/communication.md](../models/communication.md), *Acknowledgement semantics (DL-96)*.

### Delivery Retry (DL-98)

Delivery Retry repeats delivery under the same, already-resolved Intended Audience Specification —
never requiring the same surface or modality — and is formally distinct from (1) DL-54's single-failure
graceful cross-surface fallback (never "one free retry") and (2) DL-99's re-presentation (triggered by
a room transition, not a delivery outcome). **No HTBW-wide default retry count or interval exists**;
retry is household-configured during Integration setup, optionally keyed by Urgency (**DL-77**) without
creating a new priority scale. Absent configuration, no timed retry loop begins, but the Communication
is never dropped, `Undeliverable`, or otherwise forced out of its truthful lifecycle state — it remains
outstanding, explainable as "no retry currently scheduled." `Delivered`, `Acknowledged`, `Resolved by
origin`, `Expired`, and `Superseded` each stop retry; `Suppressed` and a DL-94 Explicit No each stop
only their own path; `Unknown`/`Attestation Unavailable` and unacknowledged-but-`Delivered` are never
triggers. Concierge's existing rule that it "always produces exactly one governed outcome" (§7, above)
structurally prevents retry and re-presentation from compounding into duplicate attempts. Full
semantics: [../models/communication.md](../models/communication.md), *Delivery Retry Policy (DL-98)*.

### Re-Presentation (DL-99)

A Person's Room transition (Truth-owned Fact) may make an outstanding Communication's **new Delivery
Attempt** appropriate on the newly current surface — never a travelling Communication, never a second
retry mechanism. Continuity holds the strictly opt-in, Person-scoped preference, optionally refined by
Category (**DL-78**) and/or Urgency (**DL-77**); Operational Trust (**P32**) evaluates permission on
the new surface, exactly as any other attempt; Concierge decides whether, where, and how to attempt it.
**No HTBW-wide default repetition count or cooldown exists**; where enabled, the household configures
the permitted repetition behaviour during Integration setup, and absence of that configuration is never
license to re-present on every qualifying Room transition indefinitely. `Acknowledged`, `Resolved by
origin`, `Expired`, `Superseded`, and `Undeliverable` each stop further re-presentation. Full semantics:
[../models/communication.md](../models/communication.md), *Re-presentation (DL-99)*.

### Presentation Rendering (DL-100)

Concierge renders presentation according to a fixed precedence Concierge does not own: a Person-Borne
Requirement (accessibility/accommodation, required-comprehension language) always applies when
Identity meets the required Capability Access Threshold and is never overridden; an applicable
ordinary Person-scoped preference (verbosity, explanation depth, citation style, locale, language
choice, convenience modality) adapts the compatible aspects of the Room's decorative baseline next;
the Room's decorative character (persona, configured TTS voice — **Foundation/Room Configuration's**,
never Concierge's or Continuity's) supplies the remaining baseline; where a required accommodation,
language, or modality cannot currently be rendered, Concierge states the capability gap plainly and
never substitutes or approximates it (**DL-41**). For a response jointly addressed to more than one
sufficiently resolved Person, conflicting Person-Borne Requirements are satisfied by the union where
jointly renderable, else by separate per-recipient Delivery Attempts; conflicting ordinary preferences
fall back to the Room baseline rather than favoring one resident. Concierge selects no Reasoning
Provider through persona and never treats persona text as executable instruction. Full semantics:
[../models/continuity.md](../models/continuity.md), *Presentation Preference Scope and Precedence
(DL-100)*.

### Compound and multi-item requests (DL-80)

**Accepted 2026-11-06 (Issue #188, formal acceptance review PASS).** Restores current-authority
coverage for a gap identified by the 2026-10 AI, Natural Interaction, and Household Knowledge
Architecture Review. The historical Multi-Item Capture Interpretation Contract and the historical
Household Productivity Experience ADR were retired by the refoundation without a direct replacement.
This section restates their still-valid decomposition doctrine under Concierge's current ownership,
consistent with
[contextual-vocabulary.md](../models/contextual-vocabulary.md)'s cardinality and command-resolution
rules, and reuses no superseded document as authority.

A single utterance may carry more than one requested outcome (a **compound intent** — *"lock the
doors, turn off the downstairs lights, and play jazz in my bedroom"*) or more than one object for one
outcome (a **compound parameter** — *"add milk, eggs, bananas, Diet Coke, and dog treats to the
shopping list"*). Neither is a new responsibility. Concierge decomposes the utterance into item- or
intent-level references, and every decomposed item is governed exactly as an equivalent single-item
request would be — under the same Vocabulary, Identity, Operational Trust, and Explainability rules
already stated in this contract.

| Rule | Statement |
|---|---|
| Decomposition is reference-based | Concierge decomposes into item-level or intent-level references; it never becomes a second authority for an item's or intent's own truth, target, or execution |
| Independent governance per item | Each decomposed intent or parameter is independently resolved, authorized, and executed under its own Vocabulary match, Identity requirement, and Operational Trust evaluation. One low-risk item in a compound request is never authorized by another item's higher trust, and one ambiguous or unauthorized item never blocks the others by default |
| Partial success is explicit, never silent | Where some decomposed items succeed and others do not, Concierge reports **which** succeeded, **which** failed or were refused, and **why** — never a single pass/fail outcome that conceals a partial result |
| Ambiguity is scoped to the item | An ambiguous decomposed item is clarified using only its own bounded, contextual, exposed candidates, under the existing no-silent-guess rule in [contextual-vocabulary.md](../models/contextual-vocabulary.md); clarification never broadens into re-confirming already-resolved items |
| Execution ordering is not assumed by default | Unless the household's own phrasing, an existing accepted sequencing rule, or a declared dependency requires otherwise, decomposed items carry no implied ordering or rollback guarantee. **This is execution sequencing among independently-authorized decomposed items, distinct from policy precedence (resolved as DL-126/OD-04): DL-126 governs which policy/preference/outcome wins when applicable scopes or candidates conflict, never the order in which already-authorized, non-conflicting items execute.** This bounded rule — no ordering assumed by default, an explicit dependency honored where one exists — is a complete answer for execution sequencing; no generalized cross-capability orchestration-ordering architecture is required or created here |
| One parent trace, one child outcome per decomposed item | The originating utterance produces one parent Decision Trace entry identifying it as compound; each decomposed intent or parameter additionally produces its own child **Action taken / Action suppressed / Reason for suppression** record (see [decision-trace.md](../models/decision-trace.md)), so a resident asking *"why did only the lights happen?"* receives an answer scoped to that one item |

**This section creates no new responsibility, no new store, and no new authority.** It is restated
decomposition doctrine: the rules that already govern a single-item request govern every decomposed
item identically.

---

## 8. Conflict resolution

Concierge resolves conflicts *among permitted outcomes*. It does not resolve conflicts by weakening
another responsibility's answer.

| Conflict | Concierge may | Concierge may not |
|---|---|---|
| Two facts disagree | Act on the reduced-confidence or unresolved state, or ask | Pick a preferred fact |
| Two people's sessions collide | Ask, defer, or apply a permitted priority rule | Displace a session without authority |
| Two obligations compete | Surface, prioritise by significance within policy | Waive an obligation |
| A preference conflicts with a policy | Follow the policy and explain | Follow the preference |
| Intent is ambiguous | Ask, offering only exposed options | Guess |

The priority hierarchy is recorded in
[../architecture/behavioral-governance.md](../architecture/behavioral-governance.md); its most-restrictive
combination and same-scope resolution are **resolved as DL-126 (OD-04)**.

---

## 9. What consumers may rely upon

Nothing in the framework depends on Concierge. Residents rely upon Concierge for one coherent
experience across surfaces, and for an explanation of every action and non-action.

---

## 10. Uncertainty and unknown representation

Uncertainty must survive the whole pipeline and reach the resident. Concierge must be able to say:

- "I was not certain it was you."
- "I could not tell whether the room was occupied."
- "I did not do that because the room is in Nighttime mode."
- "The Beam is deliberately not part of *Speakers* in this room."

**Concierge must never conceal uncertainty by acting confidently.**

---

## 11. Failure and degradation behavior

| Condition | Behavior |
|---|---|
| Room Context unresolved | Do not guess a Room; state the context is unknown and ask |
| Identity `unknown` or `ambiguous` | Apply guest-safe treatment; ask for authority-bearing actions |
| Truth `unknown` | Refuse, ask, or choose the benign action; never treat unknown as false |
| Operational Trust unavailable | Fail closed; do not act |
| Continuity unavailable | Do not substitute defaults silently; state what could not be read |
| A governed interface fails mid-action | Report the partial outcome precisely; do not claim success |
| The Decision Trace cannot be written | Treat as a defect and report it |
| No permitted Delivery Surface exists for the audience | Record **Undeliverable** and report it; never fail silently |
| A Delivery Attempt fails at the platform boundary | Record **Failed** with a diagnosable reason; never claim success |
| A surface cannot attest presentation | Record `Presented` as **unknown**; never infer it from `Delivered` |
| An acknowledgement never arrives | Remain **unknown**; never decay into *not acknowledged* |
| Occupancy is `unknown` and the surface is shared | Do not announce; reduce to content-free indication, choose a personal surface, or defer |

Where delivery must degrade, **the delivery degrades — the governance does not.**

See [../architecture/failure-and-degradation.md](../architecture/failure-and-degradation.md).

---

## 12. Privacy constraints

Concierge is the surface where privacy is most easily violated. It must:

- Apply Operational Trust visibility rules before speaking or displaying anything
- Never disclose another person's preferences, presence history, sessions, or obligations
- Never voice sensitive content in a Room where an unauthorised listener may be present
- Never include biometric internals in an explanation
- Evaluate outbound delivery against **who can perceive the surface**, not against the intended
  recipient (**P32**)
- Prefer **content-free indication** followed by identity-gated retrieval where content may not be
  disclosed on the available surface
- Never enumerate on a shared surface **whose** Communications are waiting
- Re-evaluate visibility at **each** Delivery Attempt; never rely on a stored resolved visibility
  value

See [../architecture/privacy.md](../architecture/privacy.md) and
[../models/communication.md](../models/communication.md).

---

## 13. Explainability contributions

Concierge **composes** the Decision Trace from every contributing responsibility and produces both the
machine form and the human form. It authors only the fields it owns: conflicts detected, resolution
applied, action taken, action suppressed, suppression reason, alternative considered.

Concierge additionally contributes the **communication record**: creation, suppression with its
Decision Trace, each Delivery Attempt and its outcome, acknowledgement, expiry, and supersession.
This is what makes *"why didn't you tell me?"* answerable under **P27**.

See [../models/decision-trace.md](../models/decision-trace.md) and
[../models/communication.md](../models/communication.md).

---

## 14. Open decisions

| ID | Question |
|---|---|
| OD-04 | **Closed — DL-126.** Policy precedence is four operations (Candidate Value/Preference Resolution, Authority/Policy Ceiling Evaluation, Current Explicit Request, Competing-Communication Ordering); most-restrictive combination across scopes is precise (`prohibited` > `undecidable` > cumulative confirmation/escalation > `permitted`); Mode/capability/operation are condition dimensions, never scopes. Execution sequencing among decomposed items (§7, above) remains a distinct, open residual, not discharged by this closure |
| OD-29 | **Closed — DL-129.** Connected Storage is the authoritative durable Decision Trace location (reusing DL-92's mechanism); durable capture is a DL-41 dependency that never stops the underlying governed action; write-time assembly, Room-normalized persistence, diagnostic fallback, and storage-outage/recovery semantics are each stated |
| OD-30 | **Closed — DL-140.** Assist is the canonical household-facing Explainability interaction path; Companion App, dashboard/kiosk, and voice are Assist endpoints, never independent capabilities; an Explainability Projection is assembled per-request/per-audience/per-endpoint at read time; no administrator bypass, no passive dashboard exposure, no second Explainability store |
| OD-42 | **Closed — DL-142.** Communication object persistence and Home Assistant representation — durability follows lifecycle, not an always/never rule; persists via DL-92's Storage-helper default directly, no Communication-specific exception; native HA representation remains a DL-31 projection, never authority; full delivery-mechanism matrix recorded; #207 not preempted |
| OD-43 | **Closed — DL-53.** Delivery Surface capability model, including perceptibility and attestation |
| OD-44 | **Closed — DL-95.** Delivery outcome semantics across the two levels — Communication lifecycle and Delivery Attempt outcome, consuming DL-54 and DL-94 unchanged |
| OD-45 | **Closed — DL-96.** Acknowledgement semantics and acknowledger identification — an explicit, Communication-specific responsive act by an identified, in-audience Person, consuming DL-36/DL-39 unchanged |
| OD-47 | **Closed — DL-141.** Household Inbox Projection Semantics — Communications-only scope; request-centric refresh, no cache/store; accessed through Assist (DL-140), scoped per requester; viewing is not automatic acknowledgement; filtered items receive Indication/Challenge/omission (DL-94); not itself a Delivery Surface (DL-53) |
| OD-48 | **Closed — DL-99.** Re-presentation preference — opt-in, Person-scoped, optionally refined by Category/Urgency; no HTBW-wide default repetition count or cooldown |
| OD-52 | Audience specification model |
| OD-54 | **Closed — DL-98.** Delivery retry policy — household-configured, no HTBW-wide default count or interval; formally distinct from DL-54's fallback and DL-99's re-presentation |
| OD-55 | **Closed — DL-54.** Presentation attestation per surface class |
| OD-57 | **Closed — DL-94.** Indication versus content separation |
| OD-86 | **Closed — DL-143.** Vocabulary change and term-withdrawal consequences — a governed change, retargeting, or withdrawal takes effect immediately; no implicit alias, deprecation window, or grace period; current resolution never searches history as a fallback; historical vocabulary evidence recognized for Explainability only, never executable |

### Related documents

- [../scenarios/concierge-use-cases.md](../scenarios/concierge-use-cases.md) — **the twenty-one canonical Concierge human-outcome use cases**, each with a maturity classification. Architecture and outcome guidance, **not proof of implementation**
- [../architecture/framework.md](../architecture/framework.md)
- [../architecture/runtime-sequence.md](../architecture/runtime-sequence.md)
- [../architecture/privacy.md](../architecture/privacy.md)
- [../architecture/adr-resident-communication-and-delivery-separation.md](../architecture/adr-resident-communication-and-delivery-separation.md)
- [../architecture/adr-communication-object-persistence.md](../architecture/adr-communication-object-persistence.md)
- [operational-trust-contract.md](operational-trust-contract.md)
- [../models/decision-trace.md](../models/decision-trace.md)
- [../models/communication.md](../models/communication.md)
- [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md) — `spoken_response_output` is consumed by, and does not alter, the Response Delivery Space model in §6 above (**DL-90**, accepted)
- [../architecture/adr-vocabulary-change-and-withdrawal-consequences.md](../architecture/adr-vocabulary-change-and-withdrawal-consequences.md)
  (**DL-143**)

---
---

# Historical appendix

> **Status: Historical — subordinate to the canonical sections above.**
> This appendix records the pre-refoundation Concierge exploration. It is retained as architectural
> evidence and as a source of preserved discoveries. It is **not** current authority, and it uses
> superseded terminology in places.
>
> Known supersessions in this appendix:
> - "Asset Intelligence exposes asset and environment capabilities" describes a **separate released
>   product**, not an HTBW Core layer. See [../models/asset.md](../models/asset.md).
> - "Interaction space" is superseded by **Room Context**, and "composite room" by **Merged Room**.
>   See [../models/glossary.md](../models/glossary.md).
> - "person-identity-contract.md" is superseded by [identity-contract.md](identity-contract.md).
> - Room posture, quiet-hours, and protected-action authorization are now owned by **Operational
>   Trust**. See [operational-trust-contract.md](operational-trust-contract.md).
> - Auditability and trace stitching are now expressed as the **Decision Trace**. See
>   [../models/decision-trace.md](../models/decision-trace.md).
> - The "Communication Model" section below describes **delivery levels**, not communications. Its
>   Info / Attention / Urgent levels are superseded by the separate **Category** and **Urgency** axes,
>   and its Night Mode and Quiet-Hours rules are now owned by **Operational Trust**. See
>   [../models/communication.md](../models/communication.md) and
>   [operational-trust-contract.md](operational-trust-contract.md).

## Service Interaction Rules

Concierge interacts with other integrations only through services.

Examples:

- Request asset data from Asset Intelligence
- Request environment recommendations
- Trigger updates via service calls

Concierge must:

- Never bypass service boundaries
- Never manipulate internal store structures
- Never assume data formats outside contract definitions

---

## Orchestration Model

Concierge is responsible for:

- Determining what capability is relevant
- Calling the appropriate service
- Combining results if needed
- Presenting the outcome to the user

Concierge must not:

- Reimplement logic already owned by another integration
- Duplicate evaluation rules
- Create conflicting interpretations of system state

---

## Communication Model

> **Superseded.** This section merged *what a communication is about* with *what it may interrupt*,
> and treated delivery levels as communication kinds. The canonical treatment separates **Category**
> (owned by the originator) from **Urgency** (an entitlement granted by Operational Trust), and
> separates the Communication from the Delivery. Night Mode, quiet hours, and room posture are owned
> by **Operational Trust**. See [../models/communication.md](../models/communication.md).

Concierge controls all communication using defined levels:

### Info
- Visual only
- No interruption

### Attention
- Visual plus optional voice
- Non-urgent

### Urgent
- Immediate voice
- Interruptive if required

### Night Mode
- Night behavior is determined by effective room posture
- In night posture, suppress all except urgent
- Global configuration may define the default night behavior, but rooms control the effective mode

### Quiet-Hours and Room Posture
- Quiet-hours is configured concierge-wide and defines the default suppression window
- Room posture remains room-wide and may increase suppression for that room at any time (for example: naps or early bedtime)
- Room posture overrides floor and concierge defaults for that room only
- Urgent delivery follows explicit global urgent bypass policy

---

## Scope Model

Concierge configuration is layered:

1. concierge-wide
2. floor-wide
3. room-wide

Effective resolution uses most-specific valid scope:

- room override
- else floor default
- else concierge default

This scope model must be used for communication behavior, execution target routing, and media/climate defaults.

Merged rooms (composites) are valid room-context targets and must route deterministically from any member area.

---

## Floor-Level Infrastructure Boundaries

Some capabilities are shared at floor scope and should not default to room scope.

Examples:

- thermostats and HVAC zone entities
- floor speaker groups
- floor media routing defaults

Room-level overrides remain allowed for explicit exceptions.

---

## Context Awareness

Concierge must be aware of:

- Room context (area)
- Available integrations and capabilities
- Active modes and posture (guest mode, room night posture, sleep posture, etc.)
- User intent (explicit or inferred)

Context must be:

- deterministic
- derived from system state
- not inferred unpredictably

For mobile endpoints, context resolution should fuse person-linked mobile device identity with room presence signals (for example BLE and supporting room presence devices).

---

## Person-Aware Interaction Boundaries

Concierge may apply person context to communication style.

Examples:

- concise responses for direct-style users
- richer detail for conversational-style users

Person-aware behavior must follow these rules:

- identity context may change delivery style
- identity context must not change foundational truth
- identity context must not bypass safety confirmation rules
- low-confidence identity must degrade to neutral style

Person-aware behavior must remain explainable and reversible.

Enrollment and consent rules are defined in person-identity-contract.md.

---

## Mobile Interaction Plane

Mobile voice and mobile typed requests are one interaction plane with different input modality.

Rules:

- both modalities must use the same intent and service path
- person resolution may use mobile endpoint identity when configured
- room resolution may use BLE and supporting room presence context with explicit confidence
- low-confidence room resolution must trigger concise clarification instead of hidden guessing

Informational room-context intents (for example "what art is in this room") are allowed with medium confidence and must return explainable room attribution.

---

## Protected Action Authorization Boundary

Concierge may orchestrate protected actions, such as alarm control, only when authorization policy is satisfied.

Rules:

- global policy defines alarm connection and allowed control modes
- person profile grants define who may control alarm actions
- voice attribution may contribute to authorization context but must not be the sole disarm authority
- disarm actions should require step-up confirmation when enabled by policy
- preferred step-up for disarm is a Home Assistant mobile push confirmation to the authorized person
- PIN (or equivalent secure unlock) should be required for mobile disarm confirmation when policy requires it
- all protected-action allow and deny decisions must be auditable

---

## Multi-Assistant Responder Responsibility

When multiple voice assistants hear the same request, Concierge must coordinate a single responder outcome.

Concierge must:

- evaluate room context and interaction space
- evaluate person-aware context when available
- elect one primary responder
- suppress duplicate responses
- preserve active conversation ownership where possible

This behavior must remain deterministic and explainable.

---

## AI Usage Rules

Concierge may use AI to assist with:

- natural language understanding
- summarization
- recommendation requests (delegated to integrations)

Concierge must not:

- allow AI to directly mutate system state
- make decisions that bypass contracts
- produce outputs that cannot be explained

All AI usage must:

- be bounded
- reference system data
- produce explainable results

---

## Capability Model

Concierge operates on capabilities exposed by integrations.

Examples:

- Asset Intelligence exposes asset and environment capabilities
- Future integrations may expose additional capabilities

Concierge must:

- discover available capabilities at startup or configuration time
- adapt behavior based on what is available
- avoid hard dependencies where possible

Discovery is allowed at startup or configuration time. Runtime must use precomputed results only.

---

## Global Context and Signal Integration

Concierge may orchestrate capabilities that represent whole-home context and household signals.

These include:

- Informational context (weather, time, news)
- Stateful signals (calendar, shopping list, appliance states, reminders)

These capabilities:

- Are owned and exposed by other integrations
- Must be accessed only via defined service interfaces
- Must not be stored or evaluated by Concierge

Concierge is responsible for:

- Determining when these signals are relevant to the user
- Routing requests to the appropriate integration
- Combining signal data into meaningful responses
- Delivering responses in a context-aware manner (room, time, mode)

Concierge must not:

- Directly interpret raw sensor or entity data
- Maintain independent copies of signal state
- Create conflicting representations of household state

---

## Failure Handling

Concierge must degrade gracefully when:

- required integrations are unavailable
- data is incomplete
- services fail

In these cases, Concierge should:

- provide a clear response
- avoid partial or misleading outputs
- never fabricate data

---

## Auditability And Trace Stitching

Concierge must provide an auditable orchestration trail without duplicating full logs already owned by other systems.

Rules:

- Concierge audit records are orchestration metadata, not full copies of provider logs
- each activity must include correlation identifiers that link to source logs (voice, service calls, automations, notifications)
- each activity must include outcome (success, partial, denied, failed, canceled)
- each activity must include explainable decision summary and policy gates used
- protected-action decisions must include allow or deny reason codes

Guest audit minimization policy:

- unknown interactions must be labeled as guest-unlinked
- guest audit records should store intent_class and outcome with timestamp as the primary retained fields
- guest records should avoid stable identity linkage unless required by safety or legal policy
- guest mobile push/device targeting is unsupported unless the device is explicitly linked to a known person profile

Minor audit minimization policy:

- when a matched profile is marked as minor, audit records should retain intent_class, outcome, and timestamp as primary fields
- request_summary and stitched reference excerpts should be minimized by default for minor records
- minor records should follow stricter retention policy than default household retention when configured

Offline archive rule:

- when exporting to offline storage (for example NAS), Concierge must generate a self-contained readable activity archive
- the archive may include normalized excerpts and references needed for human-readable reconstruction
- the archive must avoid storing full duplicated raw logs when references and concise excerpts are sufficient
- archive exports must be immutable, timestamped, and retention-policy governed
- archive destination connection settings must be configured in global integration options, not room/person operational UI

---

## System Behavior Rules

Concierge must:

- prioritize clarity over complexity
- prioritize usefulness over completeness
- only speak when necessary
- avoid repetition and noise

Concierge must never:

- overwhelm the user
- act without explanation
- assume data it does not have
- bypass validation in other integrations

---

## V2 Governance Consumption

This contract is consumed under E0 governance authority and must align with:

- ADR-004 Coordinator V2 Governance Boundaries
- ADR-005 Room Vocabulary Governance Boundaries
- ADR-006 Capability Projection Governance Boundaries
- ADR-007 Experience Model Governance Boundaries
- ADR-008 Personalization Governance Boundaries
- ADR-009 Household Memory Governance Boundaries
- ADR-010 Household Productivity Experience Governance Boundaries
- ADR-011 Provenance Governance Boundaries
- ADR-012 Occupancy and Presence Governance Boundaries
- ADR-013 Concierge V1 Household-Facing Outcome Preservation Governance
- HACS and Platinum Governance Standard

This contract consumes governance.

This contract does not redefine governance.

---

## Ownership Boundary Validation

Ownership constraints for this contract:

- Foundation remains authoritative for room, area, device, occupancy, and environmental truth
- Voice Identity remains authoritative for attribution and confidence outputs
- Asset Intelligence remains authoritative for significance and environmental interpretation outcomes
- Concierge Coordinator V2 remains orchestration-only and does not become a system of record

---

## Terminology Alignment

Canonical terms used by this contract:

- Room
- Area
- Floor
- Composite Room
- Capability
- Experience
- Personalization
- Household Memory
- Provenance
- Occupancy
- Presence
- Attribution
- Confidence
- Context
- Scope

Obsolete V1-only ownership assumptions are out of scope for this contract.

---

## Final Principle

Concierge orchestrates understanding.

If a feature involves:

- communication
- interaction
- coordination across integrations

It belongs in Concierge.

If it involves:

- data ownership
- evaluation logic
- persistence

It does not belong in Concierge.