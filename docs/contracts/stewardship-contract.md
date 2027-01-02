# Stewardship Contract

> **Document status: Canonical contract.**
> Responsibility: **Stewardship**. Model: [../models/stewardship.md](../models/stewardship.md).

---

## Owning responsibility

**Stewardship — what matters, and what must be cared for?**

**Stewardship must not be reduced to a synonym for inventory.** It is the responsibility for
significance, care, obligations, lifecycle accountability, and ongoing responsibility.

Asset Intelligence as a platform layer answering *what matters* is superseded: the descriptive asset
record belongs to Foundation, and significance and care belong here.

---

## Household authority

> **The household declares what matters. Stewardship represents that declaration as care
> expectations, evaluates authoritative observations against them, and creates governed care
> obligations when attention is required.**

Stewardship answers *what matters* **for** the household, from what the household has declared. It
does not answer it **about** the household. This is the same boundary already accepted for Operational
Trust — *the framework provides governance; the household provides the values* (**DL-36**, **P26**).

A declaration may be expressed through explicit registration, configuration, caretaker assignment,
consent, household policy, an ownership or relationship record, a care profile, a maintenance or
preservation schedule, a declared environmental requirement, or a default the household **explicitly
chose**.

**No universal HTBW hierarchy of importance exists.** Price, appraisal, sensor count, Identity
participation, residency, and registration confer no significance. Significance that was not declared
is a **Learned Suggestion**, never an autonomous policy (**P26**, **DL-21**).

**People are not Assets. Pets are not Assets.** A Person may carry a care obligation without being
modelled as property. **Stewardship assigns no human worth and ranks no household member.**

**Stewardship does not begin with an alert.** It begins with a declaration and a care definition; a
reminder, advisory, maintenance task, corrective action, or escalation is a later consequence.

---

## What Stewardship guarantees

- Obligations with subject, statement, significance, schedule or condition, state, accountability,
  escalation intent, and provenance
- Obligation **condition** states: `met`, `due`, `unmet`, `overdue`, `waived`, `unknown`
- Obligation **lifecycle** states: `raised`, `active`, `deferred`, `closed`, `reopened` (**DL-48**)
- **Condition and lifecycle are orthogonal.** Deferral and closure are lifecycle transitions and are
  **never** condition states
- A **Care Evidence Record** is what closes an obligation, carrying exactly one evidence kind —
  `observed`, `attested`, `performed`, or `waived` — and declaring its own Retention Classification
  (**DL-47**)
- **Fulfilment Step** — a governed, optional sub-record of an obligation's progression toward
  completion within its current cycle (never a new top-level Occurrence object; the simple
  single-activity case needs none); reuses the same four Care Evidence kinds; a governed human
  `attested` fallback always remains available and may never be locked out, under the unchanged
  **DL-57**/**DL-76** authorization and confirmation-strength model; recurrence anchors only to the
  **Effective Time** of actual completion, never broken by a waived or never-completed cycle
  (**DL-116**)
- **Projection** — `todo`/Calendar native interaction surfaces for the current actionable unit,
  stage-sensitive and never simultaneous peer authorities; a native surface is a projection, never a
  second authority (**DL-31**, **DL-117**); disclosure excludes Person/accountability/care/health/
  Significance content from any surface lacking per-item audience control (verified negative, no
  such control exists on `todo` or Calendar)
- **Custody Periods** — who is accountable for a subject, for a bounded time, under what agreement,
  with whose insurance responsibility (**DL-49**)
- A Custody Period lifecycle of `opened`, `updated`, `closed`, `corrected`, `adversely_resolved`
- **`met` means satisfied to date, not completed.** A condition state describes the world now, not a
  completion; `met` is never asserted from absence
- A **Significance Declaration (DL-75)** — Derivation Source, Base Significance (`Routine` < `Important`
  < `Significant` < `Critical`), Provenance, and Effective Version, each independently addressable, with
  provenance
- Accountability — who is responsible
- **Caretaker assignment**, recorded through the Foundation caretaker-of relationship type. Foundation
  defines the relationship; Stewardship owns the assignment. **The relationship records
  accountability; it is never itself access authority** — access to a Person, Asset, or Pet's
  Stewardship content requires an explicit **Delegated Access Grant** (**DL-57**)
- **`caretaker-of` is many-to-many** (**DL-71**): one Person may be caretaker of many subjects, and
  one subject may have many current caretakers. The Person view and the subject view are both
  **projections** over Stewardship's single assignment record set, never independently editable
  copies
- **Completion Mode** — One Completion Satisfies All (one obligation, multiple caretakers, any may
  close it) or Each Recipient Must Complete (multiple independent obligations, one per Person) — is
  explanatory vocabulary for an existing configuration, never a new stored state (**DL-71**)
- Caretaker-calendar projections
- Maintenance and service history

Scope of care: assets, the home, rooms and environmental conditions, people where consented, pets,
vehicles, consumables, services, and safety-related conditions. **Recognising and caring for a
safety-related condition never becomes a life-safety responsibility** — reconciled in full as
**DL-79**: Stewardship owns the obligation and significance; Operational Trust grants Urgency
(**DL-77**) and determines appropriateness; Concierge coordinates delivery; a certified device remains
authoritative for its own domain.

---

## The boundary that must not be crossed

> **Stewardship owns the obligation or care responsibility.**
> **Stewardship does not automatically own the resulting Communication or physical action.**

| Responsibility | Statement |
|---|---|
| Truth | The garage door is open, and the time is after 10 PM |
| **Stewardship** | The home's security-care obligation is unmet |
| Operational Trust | Automatic closing is permitted, prohibited, or requires confirmation |
| Concierge | Close, ask, convey, defer, or escalate — and explain |

Stewardship never closes the door.

### The corrective-action lifecycle

**An obligation does not always produce a reminder.** Where the household has authorised it, an
executor may resolve the condition before anyone is told anything — and that is still not Stewardship
acting.

| Step | Owner |
|---|---|
| Authoritative facts | **Truth** |
| Evaluation against household-declared care requirements | **Stewardship** |
| Governed obligation, advisory, or Domain Event | **Stewardship** |
| Whether the proposed response is appropriate for this request, in this context | **Operational Trust** |
| What should happen now | **Concierge** |
| The action itself | An **executor** — a Home Assistant automation, script, scene, service call, integration, or a person |
| Why it happened | **Decision Trace** and Explainability |
| Whether the condition returned to an acceptable state | **Stewardship**, from Truth |
| Met, deferred, escalated, or still open | **Stewardship** |

**Corrective action and Communication are independent paths.** Either, both, or neither may occur
(**P32**).

**Stewardship never calls a Home Assistant service.** No accepted decision assigns service execution
to Stewardship.

Stewardship may **originate** a Communication about an unmet obligation. It does not select the
surface, the moment, the wording, or whether delivery happens at all. **Significance is referenced by
the Communication, never copied into it.** See [../models/communication.md](../models/communication.md).

**Stewardship owns the single escalation ladder** — changing *who* is accountable (**OD-22**).
Repeating a delivery to the *same* audience is **retry**, is Concierge's, and is never called
escalation.

**Escalation (DL-97).** A rung is a re-resolution to a new Intended Audience Specification (reusing
the existing five accepted forms — no new rung vocabulary); re-resolving an *unchanged* dynamic
specification to its current eligible Person is not escalation. No trigger (elapsed time, Truth
evidence, delivery/presentation/acknowledgement truth, or pattern) is self-authorizing — each requires
Stewardship's own accepted escalation intent before Operational Trust authorizes and Concierge
executes. No HTBW-wide default grace period exists; timing is household-configured per obligation or
Communication class via the existing Escalation intent field. An unresolvable target, including a
configured "household authority" Role resolving to nobody, is an accountability gap, reported, never
fabricated or silently broadened. A repeated-unmet pattern is a distinct, reportable concern, never
merely a further rung. Full semantics: [../models/stewardship.md](../models/stewardship.md),
*Escalation Ladder Semantics and Defaults (DL-97)*.

---

## Cooperation with the asset model

They are not collapsed.

| Question | Owner |
|---|---|
| What is this thing, and what do we know about it? | Foundation asset model |
| What are its environmental limits, as a declared property? | Foundation asset model |
| Does it matter, and how much? | **Stewardship** |
| What care does it require, and when? | **Stewardship** |
| Is the obligation met, due, or overdue? | **Stewardship** |
| Who is the assigned caretaker? | **Stewardship** (Foundation defines the caretaker-of relationship) |
| Is its environment currently within limits? | Truth |
| Should we do something now? | Concierge |

---

## Assets in BehavesWell Core (DL-322)

- Who may see and who may change Assets must be decided by the *Assets* capability's permissions, as for any capability.
  Somebody who isn't known may see them only where viewing does not confirm who asks.
- An Asset must keep its identifier when it is renamed or moved, and must belong to one Area or to the home.
- Each Asset must have one native device of BehavesWell Core's own, brought in line with the record at every save and start.
  A device of another integration must never be changed or removed for it.
- A serial number, the Insurance description and what an Asset is worth must be given only to those who may change Assets,
  and never be put on a Home Assistant device or entity.
- A new Asset's device must be tagged once with the labels the household chose. A later change of its labels must be kept, and a
  label must never decide what is an Asset or how it is treated.
- Somebody who asks about an Asset must hear the Owner's description if they have the Household role or may change Assets, or
  Guest's otherwise and while the Owner's is empty, and no other detail of its record (DL-323). Where it belongs must not be said as where it is now.
- Being an Asset's caretaker must give no permission.
- An Asset must have at most one Attached Tracker, and a tracker must be on at most one Asset and never on one while it is on a
  Person. Where it says the Asset is must be read live and never be saved (DL-327).
- Where an Asset's tracker says it is must be told only to those who may see Assets, and apart from the Place it belongs in
  (DL-327).
- The range an Asset should be kept in must be declared by a person for each reading, with its unit, or be said not to apply.
  An undeclared one must never be filled in or judged (DL-326).
- A declared range must be compared only with the source the Asset's own Area uses for that reading. A missing reading must be
  shown as missing, never as within its range (DL-326).
- An Asset's type must be one of the household's own list, kept by identifier. A rename must be seen on every Asset of that type,
  and a type that an Asset has must not be removed (DL-329).
- A picture of a reading and its declared range must not show a reading outside the range as within it (DL-329).
- The color of one reading must say only how it stands against its limits at that moment, with the same said in words, and must
  not be given as the Asset's status (DL-330).
- A limit must keep the unit it was declared or suggested in, and its unit must change only when a person changes it (DL-330).
- An Asset's status must be that of its worst reading, never an average, and must not be given as green while a reading it has
  limits for is missing (DL-331).
- A moment outside a limit must not change the status. Time outside must count, and must be remembered over a restart; time
  nobody measured must not (DL-331).
- Water must turn an Asset red at once, and only a person who may change Assets may end it by saying they checked it (DL-331).
- At Risk must be on only while the status is red (DL-331).
- An Asset must follow the home's times and weights until it has its own (DL-331).
- An AI must never decide an Asset's status (DL-331).
- An Asset's care profile must say why each condition matters for that Asset, or that it doesn't, and only a person may save it
  (DL-332).
- A person must be able to challenge a proposed line with their own words, and the answer must again be only a proposal (DL-332).
- A care profile must keep who reviewed it and when, and must ask for another look once the Asset is moved or its details change;
  until then what was approved must stay in force (DL-332).
- A source an AI gave must not stay on words a person changed (DL-332).
- A proposal for a care profile must never send the Asset's serial number, name, Place or descriptions (DL-332).
- The ranges of a care profile and their reasons must be told only to the Asset's caretakers, the Household role and whoever may
  change Assets (DL-332).
- What an Asset cost and was worth must be kept as dated records with their currency. A later value must not replace an earlier
  one, and amounts must not be converted or added up (DL-333).
- What an Asset cost or is worth must never be said in Assist or by voice or be sent to an AI (DL-333).
- A list for an insurer must be made only for whoever may change Assets, hold only the Assets their list shows, and leave no copy
  in Home Assistant (DL-333).
- An Asset's regular care must count from the day it was last given. A skipped time must never be recorded or told as care that
  was given, and care with no known date must be shown as not known (DL-334).
- Only a person who may change Assets must be able to record that care was given, also through Home Assistant's to-do list, and
  the record must say who did (DL-334).
- Home Assistant's entities and to-do list must name only the Asset, the care and its dates, never who did it, its cost or its
  notes (DL-334).
- A document's file must be kept only on the household's Connected Storage, under identifiers that tell nothing, after checking
  what kind of file it is; without that storage no file can be added (DL-335).
- A document must be either a file or a link, and what is said about it can change while the file it holds can't (DL-335).
- A document must be shown only to those who may change Assets until somebody shares it, and who may open one must be asked each
  time it is opened (DL-335).
- BehavesWell must delete a document's file before its record, and must refuse to remove a document or an Asset while the storage
  that holds its files isn't connected (DL-335).
- An Asset must be checked out only by a recorded check-out and back only by a recorded check-in, one at a time; neither a tracker
  nor a day that passes may end it (DL-336).
- While no Custody Period is open, BehavesWell must say that an Asset isn't checked out, never that it is here (DL-336).
- Who has an Asset must be shown and told only to those who may change Assets, and never be on an entity (DL-336).
- Late must be worked out from the agreed day and never be recorded; lost and stolen must be recorded only as how a person said a
  Custody Period ended (DL-336).
- Recording that care was given must be able to plan that care in the same step when it isn't planned yet, and must never plan
  again care that already is (DL-337).
- Papers given with a visit must be saved together with it as documents that belong to it, or neither the visit nor any of the
  files may be kept (DL-337).
- Papers given with a check-out or a check-in must be saved together with it as documents that belong to that Custody Period, or
  neither it nor any of the files may be kept (DL-338).
- A photo of an Asset may be sent to the home's AI source only when somebody asks for research with it, as a copy without what the
  camera added, and may be held for that only while the AI answers; while an Asset is being added, only what was typed about it,
  its photos and the names of the asset types may be sent (DL-339).
- A photo that is kept must be a private document of its Asset, and an Asset that is added with photos must be saved together with
  them, or neither may be kept (DL-339).
- A value an AI suggests must be recorded only as an AI's estimate that a person used, and what was paid for an Asset or its
  earlier values must never be sent with the request (DL-339).
- What a person answers or writes for an AI about an Asset must be sent only when they ask for research, and must not be kept unless
  they use and save a suggestion made from it (DL-340).
- A suggestion for something that is filled in already must say that it would replace it, and must change nothing until a person uses
  and saves it (DL-340).
- A care profile must be proposed for every measure an Asset can have a limit for and for water, and a measure that came without a
  usable range must be named and not dropped in silence (DL-340).
- A measure may be marked as not applicable without a person's choice only in the unsaved input after a proposal, never over what a
  person said, and never for water (DL-340).
- A picture of an Asset may be shown with its descriptions only to somebody who may open that document (DL-341).
- What research recommends measuring for an Asset, and nothing in its place measures, may be kept on that Asset by a person with its reason and source; it must never become a limit while nothing measures it (DL-342).
- Recommended measures must be shown together for the whole home with the Assets each would help, only to people who may change Assets (DL-342).
- A measure that an Asset's place has a source for must not be listed as a recommended sensor for that Asset (DL-342).
- What an AI suggests about an Asset must never be saved unless a person who may change Assets uses and saves it, and must be
  shown with the source the AI gave or the statement that it gave none (DL-324).
- Only an Asset's kind, maker, model, serial number, year and materials, photos as above, and what a person writes or answers
  for that request, may be sent for research, and only when somebody asks for it. A suggestion that repeats the serial number must not be shown (DL-325).

## What consumers may rely upon

| Consumer | May rely upon |
|---|---|
| Operational Trust | Significance, to classify risk and set confirmation requirements. **Significance is never itself the risk classification or the confirmation requirement (DL-75)** |
| Concierge | Obligation state, significance, accountability, and escalation intent |
| Continuity | Care experiences that may be resumed or deferred |

## What consumers must never assume

- That an obligation implies permission to act
- That an obligation implies a Communication
- That originating a Communication implies it will be delivered
- That `unknown` obligation state means compliance
- That significance is a Truth fact
- That significance was assigned by the framework rather than declared by the household
- That Base Significance converts to or implies Identity Confidence, Truth Confidence, Behaviour Source
  Confidence, an Operational Trust risk class, a confirmation requirement, or an escalation rung
  (**DL-75**)
- That equal Base Significance across two obligations means equal action, equal risk, or a silently
  resolved conflict (**DL-75**)
- That Stewardship has established the current condition — Truth did
- That a completed list item, a dismissed reminder, or a requested action is evidence that care occurred

---

## What Stewardship will never do

- Decide, on the household's behalf, that something matters
- Establish current conditions
- Decide what is permitted
- Deliver a Communication, choose its surface, or decide its Urgency
- Perform physical actions
- Call a Home Assistant service
- Store personal preferences or sessions
- Own the authoritative asset record
- Rank people, animals, possessions, or households against one another

---

## Uncertainty and unknown representation

`unknown` is a first-class obligation state. **Absence of evidence is never compliance.** An
obligation whose governing fact is unknown is `unknown`, never `met`.

---

## Failure and degradation behavior

| Condition | Behavior |
|---|---|
| A required fact is unknown | Obligation state is `unknown`, not `met` |
| A supporting fact operationally expires or its source becomes unavailable (**DL-59**) | Stewardship reevaluates the dependent obligation to `unknown`; it never remains `met` by inertia |
| A schedule source is unavailable | Report the source as unavailable; never silently mark obligations met |
| A caretaker is unassigned | Report an accountability gap; escalate to household authority per policy |
| A Delegated Access Grant is revoked and no other grant covers the obligation | Report the resulting access/assignment gap exactly as an unassigned caretaker; the household may reassign (**DL-57**) |
| Conflicting obligations | Surface the conflict; never silently prefer one |
| An obligation is repeatedly unmet with accountability unchanged | Continuing notification, **not automatic escalation** — escalation requires a configured change of accountable party (**OD-22**, **DL-57**) |

---

## Privacy constraints

Obligations may reveal health conditions, medication, absence patterns, pet care, and asset value.
Visibility is policy-gated by content class, not uniformly visible within the household. Guests must
not see care obligations. See [../architecture/privacy.md](../architecture/privacy.md).

---

## Explainability contributions

Every obligation that influenced a decision appears in the Decision Trace with its state, its
significance, and the fact that made it unmet. An escalation must explain what is unmet, since when,
and who is accountable.

---

## Open decisions

| ID | Question |
|---|---|
| OD-21 | **Resolved as DL-75.** Significance is a structured Significance Declaration — Derivation Source, Base Significance, Provenance, Effective Version — structurally separate from DL-39, DL-58, DL-73, DL-74, Operational Trust risk classification, and OD-22's escalation ladder |
| OD-22 | **Closed — DL-97.** Escalation ladder semantics and defaults — rungs reuse DL-71's five Intended Audience forms; no self-authorizing triggers; no HTBW-wide default grace period (household-configured) |
| OD-23 | **Resolved as DL-117.** `todo` for the current actionable unit, Calendar only for an actual scheduled occurrence; stage-sensitive, never simultaneous peer projections; disclosure excludes Person/accountability/care/health/Significance content from broadly-shared native surfaces (verified negative) |
| OD-94 | **Resolved as DL-116.** Fulfilment Step — a governed sub-record of an obligation's current cycle, completion-evidence policy with an always-available governed human attestation fallback, step skip distinct from whole-cycle `waived`, failure/recovery, and completion-anchored recurrence never broken by waiver or non-completion |
| OD-75 | **Resolved as DL-48 and DL-49.** Condition and lifecycle are orthogonal; deferral and closure are lifecycle transitions carried by Change Records; the **Care Evidence Record** defines accepted completion evidence; custody is a Stewardship-owned **Custody Period**. Grouping remains a projection concern (**OD-23**) |
| OD-76 | **Resolved as DL-57.** Delegated Stewardship authority — one person may hold Stewardship access delegated by another, self/proxy/capacity model, the Delegated Access Grant construct, non-resident authorized participants, revocation, and the OD-22 escalation boundary are accepted |
| OD-69 | **Resolved as DL-61.** Asset-derived Entity projection reuses existing owned vocabularies, never an invented health scale; Person Environmental Requirements reuse the Asset environmental-limit pattern through Person Setup; Environmental Coverage, Configuration Completeness, and Truth Confidence remain three separate measures; Room Environmental Status is a non-authoritative projection; Room Health, Room Confidence, and People Health are formally rejected as authoritative terms |

## Related documents

- [../models/stewardship.md](../models/stewardship.md)
- [../models/asset.md](../models/asset.md)
- [truth-contract.md](truth-contract.md)
- [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md)
- [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md)
