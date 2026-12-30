# Operational Trust Contract

> **Document status: Canonical contract.**
> Responsibility: **Operational Trust**. Model:
> [../models/operational-trust.md](../models/operational-trust.md).
> Revised 2026-12-19 (DL-190, Issue #226): adds *Authorization restore integrity*, incorporating the
> Owner-approved DEC-05 contract.

---

## Owning responsibility

**Operational Trust — what is allowed?**

Operational Trust is distinct from **Human Trust**, which is an outcome the household experiences, not
a layer that can be implemented. See
[../architecture/explainability.md](../architecture/explainability.md).

> **Operational Trust determines what is appropriate for this request, in this context.**

**The qualifier is required.** *For this request, in this context* is what makes the sentence true.
**The household defines what *appropriate* means; Operational Trust determines what is appropriate for
a specific request in a specific context and produces a governed decision; Concierge decides what
should happen now; an executor performs it.**

**"Operational Trust enforces what is appropriate" is rejected** — enforcement is execution, and
Operational Trust holds no execution authority. The unqualified form *"determines what is
appropriate"* is likewise rejected, because read alone it suggests Operational Trust authors household
values. See [../models/operational-trust.md](../models/operational-trust.md).

Eight inputs are evaluated before an outcome is produced, and **no single one decides it**: **Identity
confidence**, **audience awareness**, **context**, **consent**, **privacy markings**, **disclosure
requirements**, **household policy**, and **capability requirements**.

### Sufficiency, not trustworthiness

> **Operational Trust does not evaluate whether a person is trustworthy.**

It evaluates whether the **available confidence is sufficient** for the **requested capability**, the
**requested action**, and the **current context**. **The subject of the judgement is the request,
never the person.** The same person, at the same band, may be sufficient for one request and
insufficient for the next — because the requirement belongs to **what is being protected** (**DL-36**).

### Household values are applied, not authored

> **The framework provides governance. The household provides the values.**

The household defines **participation expectations**, **disclosure expectations**, **privacy
expectations**, **confidence requirements**, and **operational preferences**. Operational Trust
guarantees they are applied **consistently**, **respectfully**, and **explainably** — in every Room, on
every surface, for every requester.

**Operational Trust does not decide what the household ought to value**, and it never substitutes its
own judgement for a household decision it finds inconvenient. **A requirement is never lowered to
reach a result.**

---

## What Operational Trust guarantees

- An authority decision for every action considered: `permitted`, `prohibited`,
  `permitted_with_confirmation`, or `permitted_with_escalation`
- The effective autonomy level for the action in its context
- Confirmation and consent requirements
- **The confidence a given presentation, capability, protected resource, or protected operation requires** — Identity never judges the sufficiency of its own result
- **The confirmation strength required**, and the **scope and lifetime** of a successful confirmation
- Suppression and interruption rules
- Visibility rules for privacy-governed content
- The **Urgency entitlement** of a Communication — what it is entitled to interrupt
- **Audience eligibility** — who may receive a Communication, and who may hear it
- The **visibility classification** applied to a Communication, re-evaluated at each Delivery Attempt
- The **retention classification** of a Communication, with content and metadata classified separately
- The reason and the policy reference behind every decision

Ownership includes: authority, permission, restrictions, guest access, child safety, quiet hours,
nighttime restrictions, room-level authority, person-level authority, autonomy level, confirmation
requirements, consent boundaries, safety-critical restrictions, escalation permissions, suppression
policy, interruption policy, privacy visibility policy, policy provenance and precedence, and
communication urgency, audience eligibility, visibility, and retention classification.

---

## The autonomy model and the ceiling rule

| Level | Meaning |
|---|---|
| Explicit | Act only on direct instruction |
| Assisted | Propose, then act on confirmation |
| Autonomous | Act without asking, within policy |

> **The most restrictive applicable policy sets the ceiling.**

Home Autonomous + Room Assisted + Person Autonomous ⇒ effective level **Assisted**. Restriction always
wins over permission, across Home, Room, Person, Asset, Relationship, Experience class, and
Action-risk class.

---

## Identity confidence and action risk

| Action risk | Example | Identity requirement |
|---|---|---|
| Benign | A lamp in an occupied room | May proceed with unknown identity, per policy |
| Personal | "Play my playlist" | Requires a resolved identity |
| Sensitive | Read a calendar or message | Requires a resolved identity above threshold |
| Safety-critical | Unlock a door, open a garage | Requires high confidence and may require confirmation regardless |

Per-class defaults are configuration, resolved as **DL-76** — see **Action-Risk Classes**, below.

**Operational Trust owns the Required Identity Band.** Every protected capability and protected
operation carries one of five requirement values — **`None`, Low, Moderate, High, Very High**.
**`None` is a Trust requirement, not an Identity output**, and means *no known-Person identity is
required for this operation*. Identity produces four bands and never produces `None`. A requirement of
`None` is satisfied without consulting identity at all, and the outcome is recorded as *known-Person
identity was not required* — **never** as a band "exceeding" `None`.

**Operational Trust owns every threshold**, including **Address by Name**, the Identity Presentation

---

## Action-Risk Classes (DL-76)

Six constitutional, consequence-based classes — **Convenience**, **Disclosure**, **Financial**,
**Safety**, **Security**, **Governance** — structurally separate from **Operation Type** (Read, Write,
Delete, Govern; **DL-36** unchanged). Risk Classification answers *"what happens if this is wrong?"*;
Operation Type answers *"what kind of action is occurring?"*. No matrix is required.

| Risk Class | Required Identity Band | Required Confirmation Strength | Address by Name | Presentation Threshold |
|---|---|---|---|---|
| Convenience | `None` | `None` | Low | `None` |
| Disclosure | Moderate | Verbal | Moderate | Moderate |
| Financial | High | Authenticated | High | High |
| Safety | High | Authenticated | High | High |
| Security | High | Authenticated | High | High |
| Governance | Very High | Strong | Very High | Very High |

**These are HTBW Default Configuration, never Fixed Configuration**, and are not a claim that a
verified confirmation mechanism exists — Issue #146 item 10 remains `VERIFIED_NOT_SUPPORTED` for every
mechanism above Verbal, and **DL-40**'s `Unavailable` outcome governs unchanged.

**Confirming who asks by voice** (**DL-257** to **DL-261**). For voice requests this replaces the
table's confirmation column: evidence is enough or the person approves on their own device, and no class
asks for a spoken confirmation. A capability's Confirm who is asking choice decides whether the question is asked;
the level belongs to each thing protected. All of it applies to voice requests only:

- Each operation on a capability must have a Confirm who is asking choice, on or off, starting where BehavesWell suggests, and an administrator must be able to change it.
- Where Confirm who is asking is on, everything of that capability set up for the Home, a Room, a Person or Guest must show in Operational Trust how sure to be who asks (None, Low, Moderate, High or Very High) and whether a 2nd approval is needed.
- Where Confirm who is asking is off, a voice request must need only the role permission.
- Evidence that reaches the level must be enough by itself, with nothing more asked.
- When the evidence falls short of the level, or a 2nd approval is needed, the requesting Person must approve on their own device, and one approval must cover both.
- With nobody known, a request for a Person's own item must ask that Person to approve, and a request for a shared one must be refused without guessing who asked.
- A Person signed in to Home Assistant must not be asked for a further confirmation to view or operate what their role permits.
- Confirm who is asking and the levels must be offered only while Home Assistant has a voice assistant, and choosing a less strict one than suggested must say so.
- No security level may open one Person's private items to another Person, or lower what permission changes, voice consent and enrollment need.
- The To view choice must decide what can be seen or heard, on screen and by voice: with None, or where it is not
  confirmed, anyone whose role may view it (DL-273).
- At any other To view level, a Person's own item must show its details only to that Person signed in or their
  caretaker, and to nobody else, administrators included; its name may be shown, marked private (DL-273).
- At any other To view level, an item of the Home or a Place must show its details only to somebody signed in as
  a Person whose role may view it; a shared device's account must not qualify (DL-273).
- A role that may control a capability must also be able to view it: allowing control must allow view, removing view
  must remove control, and a saved permission without view must be read as having it (DL-276).
- Voice policy must be its own section, apart from security levels: who can hear an answer, messages the home starts, interruptions and when a name is spoken aloud.

- Controlling a lock, an alarm system or door access by voice must start at a Very High identity level with a 2nd approval on, on a phone or tablet registered to the requesting Person, in addition to the role permission.
- An approval request must name what will happen and the Room it was asked in, must apply to one operation only, and must expire after a short time.
- After a denial or repeated requests, further approval requests must pause for a time.
- Each Person must be able to choose which of their registered devices may approve, so that a shared device does not count.
- Approval on a device must never raise the Identity band, and must not count as a verified mechanism until it has passed a test on real devices.
- Asking by voice who is home or in a Room must need the same identity level and approval on a device as a security operation; whether somebody is there must need only the role permission.
- Temperature, humidity, air quality, air pressure, light level, noise and battery readings must start with Confirm who is asking off.
- Operating a water or gas valve or a water heater must start at a Moderate identity level, without a 2nd approval.
- Viewing or changing a Room Posture must start with Confirm who is asking off.
- Controlling a siren or a lawn mower by voice must start at a Very High identity level with a 2nd approval on.

**Override model:** Capability Default (the capability declares its Risk Class) → HTBW Default (the
table above) → Household Override (governed configuration). **Object-specific overrides** are
explicitly supported, restating **DL-36**: a Safe Lock and a Closet Lock may carry different
requirements despite sharing one capability.
Threshold, Capability Access Thresholds, personalization requirements, confirmation requirements and
acceptable method strength, disclosure appropriateness, Unknown Person eligibility, and the required
behaviour when identity is insufficient. **The configuration surface never changes ownership** — a
setting shown in Room, Person, capability, or Concierge configuration remains Operational Trust's if
it determines permission or identity sufficiency.

**There is no universal threshold.** One purpose-specific Identity Assertion is consumed by four
distinct evaluations — the **Identity Presentation Threshold**, the **Capability Access Threshold**,
**disclosure evaluation**, and **confirmation** — and satisfying one never satisfies another. The
requirement belongs to what is being protected, never to the person, the evidence source, or
Identity. Requirements may be stated per capability, per protected resource, and **per protected
operation**: read, write, delete, and governance operations are never collapsed into one threshold.
*No identity required* is a legitimate requirement and is **not** an absence of governance.

**Confirmation is bounded.** A confirmation is scoped by purpose, capability and operation,
interaction, channel, Room, Person, and time — and **never by audience**. It produces a separate
record and **never rewrites the original Identity Assertion or its confidence**. `Confirmed` is a
scoped interaction state, not the top of the confidence scale, and a spoken "yes" is not adequate for
every operation. **A confirmation is consumed by the operation that required it**: it does not persist
because presence continues, has **no occupancy grace period**, establishes no authenticated session,
does not carry into the next protected operation by default, and **never changes the Identity band**.
A bounded multi-step task must state its bound explicitly. See
[../models/operational-trust.md](../models/operational-trust.md).

**Required Confirmation Strength is an ordered class set** — **`None` < Verbal < Authenticated <
Strong** (**DL-40**) — configured per protected operation, alongside and independent of the Required
Identity Band. The classes are separated by **independence from the evidence and the channel that
produced the assertion**, never by friction. **A strength class is a classification, not a
mechanism**: it is satisfied only by a mechanism the deployment has **verified** as meeting it, no
mechanism is prescribed or assumed, and where no verified mechanism is available the confirmation
outcome is `Unavailable`. **A required strength is never silently downgraded.**

**Every evaluation uses the current assertion.** A requirement is applied against a current,
purpose-appropriate Identity Assertion. Continuous Room occupancy is **not** continuous
authentication, and a prior assertion, band, access grant, or confirmation is never revived because
presence remained active or because an **OD-15** validity window has not elapsed. **Validity is not
current-interaction applicability.** Sensor debouncing belongs to evidence freshness under **DL-38**
and never becomes an authorisation lifetime.

**Access and presentation are evaluated independently**, from the same assertion, and may reach
different outcomes. A presentation threshold that is not met produces neutral wording; **it never
denies the action**.

**Interrupting is a governed action, on its own axis.** Interruption is **not** a Risk Class;
Risk and Interruption are formally separate, independent axes (**DL-76**). **DL-76 owns Action
Risk; DL-77 owns Interruption Classification (Urgency).** A safety or critical classification is a granted,
revocable, explainable entitlement and **never a bypass**.

## Urgency Entitlement (DL-77)

Urgency is the **maximum interruption entitlement** Operational Trust grants to a Communication, on a
fixed, cumulative four-level ladder:

| Level | Entitlement adds |
|---|---|
| **No Interruption** | Retained; may not interrupt a current activity, active Mode, protected time, or a sleeping person |
| **Interrupt Current Activity** | May interrupt a current activity or active Mode; may not override protected time or wake/disturb |
| **Override Protected Time** | May override quiet hours or another protected-time condition; may not wake/disturb |
| **Wake or Disturb** | May wake or deliberately disturb the intended audience when all other governance permits |

An originator may **propose**; Operational Trust **determines and grants**. Urgency is **risk-informed
but formally independent of DL-76** — no required mapping between the two. Six values are kept
distinct: Originator Proposal, Canonical HTBW Recommendation, Learned Household Recommendation,
Configured Value, Household Override State, and Granted Runtime Entitlement. Learned Household
Recommendations and baseline reset reuse the existing **P26**/**DL-21** learning ladder (**resolved —
OD-28/DL-123**) and **DL-76**'s override model — no new mechanism is created.

**Urgency may be reevaluated** when material facts change — a new Operational Trust determination,
never automatically retry or escalation; a decrease immediately governs pending delivery without
rewriting completed history. **Resolved as DL-126 (OD-04)**: Urgency is the primary discriminator
among simultaneously eligible Communications; where Urgency ties, Significance (**DL-75**) is the
secondary discriminator; where both tie, a household-configured Equal-priority policy applies, with no
HTBW-wide default order invented. Urgency never overrides audience, privacy, consent,
disclosure, identity, or authority; Concierge selects surface, moment, and form only within the
granted entitlement and verified surface capability (**DL-53**). Identity-and-authority-governed
deferral is distinct from Urgency and remains **OD-45**/**OD-54**'s own mechanics. Urgency is
orthogonal to Category and the two axes must never be merged. See
[../models/communication.md](../models/communication.md).

## Communication Category (DL-78)

Category is a closed, seven-value, content-domain enumeration — **Stewardship**, **Security**,
**Care**, **Environment**, **Experience**, **System**, **Safety** — identifying what a Communication is
about. Foundation owns the enumeration and definitions; the originating responsibility selects exactly
one Category at creation. **Operational Trust Category admissibility is rejected**: Operational Trust
never approves, rejects, reinterprets, replaces, repairs, or reclassifies a Category, and never
determines what a Communication is about — it **consumes** Category as one input to disclosure,
audience, privacy, consent, Urgency, and other appropriateness decisions. **Operational Trust owns
appropriateness, never semantic classification.** Category is stable for the Communication's life
except a controlled, originator-only correction, and is never itself Urgency, severity, priority,
interruption entitlement, or a household-configurable taxonomy.

---

## Consent, participation, and available evidence

**Participation is optional, and participation requires consent.** Voice identity evidence, wearable
evidence, device evidence, and person-scoped preference participation are each **opt-in**. **Voice
identity evidence is available only for a consenting, enrolled participant.**

Operational Trust guarantees:

| Guarantee | Statement |
|---|---|
| Declining is neutral | Fewer eligible families produce a **lower ceiling, never a penalty**. *Missing evidence is not contradicting evidence* |
| Declining is not exclusion | A person who has not consented must still be able to use the home in a **guest-safe** way |
| Consent is scoped | Consenting to voice identity is **not** consent to calendar access |
| Consent gates eligibility, not weight | Evidence lacking valid consent is **excluded before weighting, never down-weighted** |
| Consistency runs both ways | A permitted source is used; **a declined source is never used "just this once"** because the outcome would be convenient |
| Missing consent is never implied consent | Refusal is the governed response |

The governing chain, with each link owned by a different responsibility:

```text
CONSENT  →  AVAILABLE EVIDENCE  →  IDENTITY  →  OPERATIONAL TRUST
```

> **Consent determines what evidence may be used. Operational Trust ensures those choices are applied
> consistently and respectfully.**

Ownership is unchanged: **Foundation** holds the consent record, **Identity** owns the consent
lifecycle, **Operational Trust** owns consent policy and enforcement. Consent user experience is
**OD-06**.

---

## Knowledge, disclosure, and audience

### Disclosure is separate from knowledge

> **The question is not *"can the home know?"* It is *"should the home share?"***

Knowledge acquisition and disclosure are **separate responsibilities evaluated at separate points**.
**The home may legitimately know something it will not say** — that is the privacy model working. The
inverse also binds: **a disclosure requirement never reaches back to authorise collection.**

### Audience awareness is a first-class input

> **Operational Trust evaluates who is asking *and* who is listening.**

**Identity confidence may remain entirely unchanged while the outcome varies** — alone, with a known
participant present, with a guest present, or with an unidentified person present. **The room changed,
not the person.**

Audience composition **identifies nobody**, is **never a second identity fusion**, and **retains its
uncertainty** (**DL-34**). **Absence of evidence is never proof of solitude.** Where composition cannot
be established, **OD-71** governs and **the delivery degrades — the governance does not**.

### Explicit metadata is preferred over inferred sensitivity

> **Where content carries an explicit classification, Operational Trust uses it rather than
> interpreting the content.**

An explicit privacy marking, a household-configured classification, or a declared classification from
the originating source is preferred over content interpretation, sensitivity inference, or semantic
classification at decision time — for **explainability**, **predictability**, **auditability**, and
**implementation simplicity**.

**An absent marking is not a permissive marking**; the governing policy for unclassified content
applies. **A reasoning provider is never the sensitivity classifier** (**DL-34**, **OD-67**). **Which
native fields carry an explicit marking is a platform question under DL-30, and none is claimed here.**

---

## "Not now" is a valid outcome

> **Knowing the answer does not always mean the home should provide it.**

Six outcome shapes describe what the household experiences. **They introduce no new enumeration and
move no ownership** — each is produced by existing constructs.

| Shape | Produced by |
|---|---|
| **Allow** | `permitted` |
| **Require Confirmation** | `permitted_with_confirmation` |
| **Defer** | Operational Trust supplies the suppression or interruption constraint; **Concierge** expresses the deferral |
| **Redirect** | Disclosure outcome *access allowed, private delivery available*; **Concierge** selects the surface |
| **Abstain** | `undecidable`, or *identity or audience insufficient*, degrading under **OD-71** |
| **Deny** | `prohibited` |

**Operational Trust owns the constraint; Concierge owns the expression.** Every shape produces a
Decision Trace: *Defer*, *Redirect*, and *Abstain* are **Intentional Non-Actions** under **P16** and
**DL-15**. **A degraded outcome is correct behaviour, not a failure**, and **no shape is a silent one**.

---

## What Operational Trust will never do

- Determine who a person is (Identity)
- Determine what is true (Truth)
- Determine what matters (Stewardship)
- Store preferences or sessions (Continuity)
- Decide what should happen (Concierge)
- Perform actions
- Originate, deliver, suppress, retry, or record a Communication (originators and Concierge)
- Own the escalation **ladder**, which is Stewardship's (**OD-22**)

**Operational Trust does not determine who a person is.** It consumes an identity assertion, applies a
threshold appropriate to the action class, and decides what that assertion is sufficient to authorize.

---

## What consumers may rely upon

| Consumer | May rely upon |
|---|---|
| Concierge | The authority decision, the effective autonomy level, and the reason |
| Concierge | The Urgency entitlement, audience eligibility, visibility classification, and retention classification of a Communication |
| Continuity | Whether a transfer, resume, or displacement is permitted |
| Stewardship | Whether an escalation is permitted, and to whom |
| Every responsibility | Visibility rules for privacy-governed content |

## What consumers must never assume

- That absence of a prohibition is permission
- That a previously granted authority remains valid for a new context or a later moment
- That an autonomous ceiling at one scope overrides a restriction at another
- That confirmation may be skipped because the action is convenient
- That a successful confirmation raised the original identity confidence, or made it certain
- That a confirmation granted for one capability, operation, channel, Room, or moment covers another
- That confirming identity or access also authorised disclosure to the current audience (**DL-34**)
- That a verbal confirmation is sufficient for every operation
- That meeting a presentation threshold granted access, or that access granted personalization
- **That `None` is an Identity band, or that a band "exceeds" `None`**
- **That continuous Room occupancy preserves a prior speaker's identity, band, access, or confirmation**
- That a presentation threshold not being met is a reason to refuse an action
- That an Unknown Person satisfies `Low`, or is assigned any band
- That a confirmation **strength class** implies that a mechanism meeting it exists in this deployment
- **That an unavailable capability was denied, refused, or blocked by a permission or identity outcome**
- **That satisfying a requirement makes a missing dependency available**
- That a learned pattern has become policy
- That permission to act implies permission to announce (**P32**)
- That a visibility classification resolved for one Delivery Attempt remains valid for the next
- **That Operational Trust judged the requester's trustworthiness** — it judged the sufficiency of a confidence for a request
- **That Operational Trust authored a household value** — it applied one
- **That a person who declined a participation class is penalised, excluded, or degraded**
- **That a requirement may be lowered because confidence fell short**
- **That being able to establish something authorises conveying it**
- **That an unmarked or unclassified item is a public item**
- **That refusal is the only alternative to compliance** — *Defer*, *Redirect*, and *Abstain* are governed outcomes

---

## Learned suggestion versus autonomous policy

> **A learned suggestion is not an autonomous policy.**

Observed patterns may be proposed to the household. They become policy only through explicit household
acceptance, recorded with provenance. Silent promotion is prohibited.

---

## Uncertainty and unknown representation

| Outcome | Meaning |
|---|---|
| `permitted` | The action may proceed at the stated autonomy level |
| `prohibited` | The action must not proceed |
| `permitted_with_confirmation` | The action requires explicit human confirmation |
| `permitted_with_escalation` | The action requires escalation to an authorised person |
| `undecidable` | A required input is unknown; the action must not proceed |

`undecidable` is never rendered as `permitted`.

**Combination across applicable scopes is precise (resolved — DL-126, OD-04).** Where more than one
scope's outcome applies to the same evaluation: any applicable `prohibited` makes the final outcome
`prohibited`; absent that, any applicable `undecidable` makes the final outcome `undecidable`; absent
both, every applicable `permitted_with_confirmation` and `permitted_with_escalation` requirement
combines cumulatively — each is independently discharged, and satisfying one never substitutes for
another; only if every applicable scope yields `permitted` does the final outcome become `permitted`.

A confirmation outcome is one of `Confirmed`, `Denied`, `Unclear`, `Cancelled`, `Unavailable`, or
`Expired`. **`Unclear`, `Unavailable`, and `Expired` are never rendered as `Confirmed`**, and
`Confirmed` applies only within its governed scope.

---

## Failure and degradation behavior

Operational Trust **fails closed**.

| Condition | Behavior |
|---|---|
| Identity unresolved | Apply the least-privileged applicable policy (guest-safe). Never assume the most likely resident for an authority-bearing action. |
| Identity ambiguous | Require disambiguation or refuse; never silently select a candidate |
| A required fact is unknown | Unknown is never permission. Refuse, ask, or choose the benign action. |
| A policy source is unavailable | Apply the most restrictive known policy and report the degradation |
| Policies conflict irreconcilably | Refuse, explain the conflict, and surface it for household resolution |
| Consent missing or expired | Refuse. Missing consent is never implied consent. |

---

## Privacy constraints

Operational Trust owns the visibility policy for personal preferences, presence history, session
history, Stewardship content, and Decision Traces. Guest and child-safe treatments are policy positions
here, never ad-hoc filtering elsewhere.

**Consent ownership.** Operational Trust owns consent **policy and enforcement**: which actions require
consent, what consent is sufficient, and refusal when consent is missing or expired. It does not hold
the consent record (Foundation) and does not run the consent lifecycle (Identity). See
[../models/operational-trust.md](../models/operational-trust.md).

**Historical visibility.** Visibility policy applies to historical records exactly as it applies to
current ones. *Withheld by policy* must remain distinguishable from *no longer retained* and from
*nothing happened*.

---

## Retention and preservation authority

Operational Trust owns retention classification, privacy classification policy, and Preservation Hold
authority.

| Guarantee | Statement |
|---|---|
| Retention is bounded from both directions | **P27** and **P28** set the floor; [../architecture/privacy.md](../architecture/privacy.md) sets the ceiling. Both bind |
| Privacy governs conflicts | Where a floor and a ceiling conflict, privacy governs, and the resulting limitation on explainability is itself recorded |
| Policy history is retained | A past decision can cite the policy version that applied at the time. Changing a policy never rewrites a past explanation |
| Holds are authorised centrally, enforced locally | Operational Trust authorises a Preservation Hold; **each responsibility enforces it over its own records**. There is no central preservation-hold enforcer |
| Holds are governed | Discoverable, attributable, bounded or periodically reviewed, independent of visibility, explainable |
| Holds never widen disclosure | **A hold does not automatically increase visibility.** Preserving a record is not disclosing it |
| Holds cannot resurrect prohibited data | A hold cannot preserve raw biometric internals or raw voice samples, because those were never stored |

**Consumers must never assume** that a record's existence implies permission to see it, or that a
record's absence implies that nothing happened.

**Preservation Hold and Evidence Package are HTBW architectural terms, not claims of legal effect.**

---

## Explainability contributions

Every authority decision records: the action and its risk class; the identity assertion relied upon and
its confidence; the facts relied upon; the policies evaluated, including which were restrictive; the
effective autonomy level and the policy that set the ceiling; the outcome; and the human-readable
reason.

A refusal must be explainable to the resident in household language, and — where safe — must state what
would change the outcome.

---

## Authorization restore integrity (DL-188, DL-189, DL-190)

> Owner-approved 2026-12-19 as part of DEC-05 (**DL-190**), incorporated from the approved
> [authorization-restore integrity contract v0.2.0](../blueprint/authorization-restore-integrity.md), which keeps
> the verified Home Assistant evidence, rationale, notices, scenarios and rejected alternatives. Implemented
> 2026-12-29 (WP-24, #251), automated tests only: not deployed and not Owner accepted. What is built, and
> the implementation obligation still open (G-3), are listed there.

### Restore model

- Home Assistant owns backup scheduling, orchestration and the restoration of Core configuration and
  authorization records; BehavesWell never provides a competing backup scheduler, backup destination
  selector or recovery-only App.
- Connected Storage is outside the Home Assistant backup and restore boundary; restoring an older Home
  Assistant backup never overwrites the data retained there.
- Voice Evidence owns Voiceprints and their lifecycle, Core owns Person association, authorization and
  identity resolution, and the optional Explainability App owns historical evidence; these
  responsibilities never merge.
- Restoring authorization never depends on the optional Explainability App, and historical evidence is
  only corroboration: it never restores, grants or revokes an authorization by itself.

### Knowledge-aware restoration

- A restored backup must never knowingly reactivate an authorization that was revoked after the backup
  was taken.
- A restore must never invent a revocation that cannot be established, and the absence of revocation
  evidence is never presented as proof that no revocation occurred.
- **No surviving later revocation evidence (Scenario A):** the last recoverable authorization state is
  restored, the household is notified that permissions may reflect the backup date rather than later
  changes, and household review is required.
- **Verified later revocation (Scenario B):** the revocation overrides the restored grant and the grant
  never becomes active; the household is notified, and no acknowledgement is required before the
  permission is disabled; the existing governed revocation and deletion lifecycle runs, its result is
  verified and the reconciliation is recorded.
- **Contradictory or untrustworthy evidence (Scenario C):** the affected sensitive permissions remain
  inactive until resolved, and authority is never silently granted.
- Restored records are compared with later evidence by stable authorization identity, the opaque
  version chain (DL-104) and the revocation reference's append order, never by timestamps alone.

### Restore detection and the revocation reference

- Core detects a restore only through a marker written by the documented integration backup hooks;
  undocumented Home Assistant restore signals are never relied on.
- Where the household has Connected Storage, Core keeps a revocation reference: an append-only,
  integrity-chained log in the governed HTBW namespace that records only trust heads, Core
  authorization revocations, household-policy narrowings, erasures and backup markers.
- The revocation reference may invalidate a restored grant but never grants authority, and it never
  becomes a second authorization store.
- The revocation reference never contains grants, consent text, Voiceprints, recordings, BLE or
  presence history, credentials, Person configuration, display names, historical evidence records or
  Voice Evidence-specific records.
- A revocation takes effect in `htbw.trust` at once and is never blocked or delayed because Connected
  Storage is unavailable; its reference entry is appended afterwards with retries, and a failed append
  is reported through Repairs.
- An integrity failure, a chain break or a foreign lineage makes the reference's evidence untrustworthy,
  never verified.
- Without Connected Storage, every restore is treated as having no surviving later revocation evidence
  (Scenario A).
- The revocation reference also notes that a revocation it names was later reversed, and that a Person's
  Role or Minor changed, as a keyed digest and never the value (**DL-254**); neither grants anything.
- The revocation reference is removed with the integration, and with the household's Connected Storage
  selection after confirmation (removal matrix RM-9).

### Reconciliation gate

- After a detected restore, reconciliation runs during setup before any sensitive purpose is served and
  before any capability storage branch is provisioned again.
- Until a restored authorization is reconciled, its sensitive purposes fail closed with a named reason,
  and ordinary home control continues.
- Each reconciliation outcome is committed as a governed change in `htbw.trust` history, and each
  household review decision is a new event made by the subject for their own records (DL-56, DL-57).
- After a complete comparison, administrators are told in Repairs only what the restore changed: removals
  applied again, household settings turned down again, and each Role or Minor that returned to an earlier
  value; with nothing changed no list is shown (**DL-254**).
- A Person is told on their own page that their withdrawal still stands or that their consent waits for
  confirmation, and the administrators' list never names a Person's consent (**DL-254**).
- An administrator decides each paused household permission on its own, and one not chosen is turned off
  (**DL-254**).

| Reconciliation state | Authorization active | Required behaviour |
|---|---|---|
| No later revocation evidence | Yes, as restored | Household notice and review |
| Verified later revocation | No | Ordinary revocation lifecycle runs at once, then verification and a reconciliation record |
| Revoked after the backup, then given again (DL-254) | No, until confirmed | Paused; the Person or their caretaker confirms consent, an administrator decides each other permission; a Voiceprint is kept |
| Contradictory evidence | No, for the authorization concerned | Paused for household review; nothing is deleted |
| Untrustworthy evidence | No, for the authorizations the evidence names | Paused for household review; nothing is deleted |
| Cleanup in progress | No | Automatic retry until the cleanup is verified or fails |
| Cleanup failed | No; the revocation stands | Repairs until verified; never shown as complete |
| Reference unreachable after a detected restore | Not usable for sensitive purposes | Retried while storage returns; the household may explicitly continue without the reference, which is then treated as no later revocation evidence |
| Reconciled | As decided | Repairs closed and a final reconciliation record |

### Revocation lifecycle reuse

- A known later revocation is re-applied through the same governed operation as an ordinary withdrawal
  or revocation; restoration has no deletion logic of its own.
- Withdrawing a device's identity-evidence purpose stops that evidence from being used for the withdrawn
  purpose and never deletes the device association while other authorized purposes remain.
- Voice Evidence deletion follows its own biometric lifecycle (identity contract, Contract D confirmed
  through Contract A); historical evidence follows its own retention and individual-rights governance.
- Revocation cleanup is idempotent, resumes after an interruption, is retried with Repairs on failure,
  and is never reported complete until verified.

### Voice Evidence after a restore

- Restoring Core authorization never recreates a Voiceprint, and a deleted Voiceprint is never recreated
  from restored Core configuration; Voice Evidence uses only the Voiceprints actually present.
- Core uses Voice Evidence for a Person only when both a valid, reconciled authorization and an existing
  eligible Voiceprint, reported current by the App through Contract A, exist; restored consent is never
  treated as proof that a Voiceprint exists, and unknown existence is never eligible.
- A restored consent record may support continued use of an existing eligible Voiceprint, subject to
  valid authorization.
- Creating a new Voiceprint requires renewed, Person-bound authorization confirmation; a restored
  consent record alone never satisfies the enrollment prerequisite.
- A Voiceprint present without a restored authorization is never used and never deleted automatically;
  the Person either confirms consent anew or has the Voiceprint removed through Contract D.

---

## Open decisions

| ID | Question |
|---|---|
| OD-04 | **Closed — DL-126.** Policy precedence is four operations; most-restrictive combination across scopes is precise (`prohibited` > `undecidable` > cumulative confirmation/escalation > `permitted`); Mode, capability, and operation are applicability/condition dimensions, never scopes |
| OD-06 | Consent user experience |
| OD-08 | **Resolved** as **DL-39** and **DL-40** |
| OD-28 | **Closed — DL-123.** Learned-Policy Promotion Lifecycle — Concierge formulates and presents the Suggestion as an ordinary Communication; acceptance requires at minimum Authenticated Confirmation Strength; pause suspends and revocation terminates the autonomy permission alone; "forgotten" is replaced by Revocation/Preference deletion/source-evidence expiration |
| OD-33 | **Closed — DL-43, DL-46, DL-47.** Retention is declared inside every governed record and artifact lifecycle; the remaining values are **DL-137** (OD-05, closed), **OD-26**, **DL-138** (OD-49, closed) |
| OD-35 | **Closed — DL-130.** Governed Historical Retrieval and Access — one surface, classified before assembly; nine existing Explainability scopes remain the complete query model; `caretaker-of`/**DL-71** reused unchanged for Subject Authorization |
| OD-36 | Reconciliation of deletion and export obligations with retention floors and Preservation Holds |
| OD-39 | Preservation Hold authority, duration, review, release, and conflict with deletion |
| OD-40 | Evidence Package assembly, transport, integrity representation, and audience |
| OD-45 | **Resolved as DL-96.** Acknowledgement is an explicit, Communication-specific responsive act by an identified, in-audience Person; unacknowledged delivery remains `unknown`, never failure |
| OD-46 | **Resolved as DL-77.** Urgency is a fixed, cumulative four-level entitlement ladder, formally independent of Action-Risk Classification (**DL-76**) |
| OD-49 | **Closed — DL-138.** Communication Content and Metadata classified separately; two independent household-configured retention policies; no independent architectural floor/ceiling |
| OD-51 | **Resolved as DL-76.** Action-Risk Class enumeration and per-class defaults; household and object-specific override model; interruption confirmed as a separate axis (**DL-77**) |
| OD-52 | Audience specification model |
| OD-53 | **Resolved as DL-78.** Communication Category is a closed, seven-value, content-domain enumeration, structurally separate from Urgency, Operation Type, and Action-Risk Classification; Operational Trust Category admissibility rejected |
| OD-56 | **Resolved as DL-79.** Non-life-safety acknowledgement, certified-device deference, evidence-quality-proportionate conclusions, Investigation Needed; no Safety-specific audience, Urgency, or caretaker model |
| OD-57 | Indication versus content separation |

## Related documents

- [../models/operational-trust.md](../models/operational-trust.md)
- [../models/temporal-record.md](../models/temporal-record.md)
- [../models/communication.md](../models/communication.md)
- [../architecture/behavioral-governance.md](../architecture/behavioral-governance.md)
- [../architecture/privacy.md](../architecture/privacy.md)
- [identity-contract.md](identity-contract.md)
- [../architecture/adr-decoupled-voice-interaction-capability-architecture.md](../architecture/adr-decoupled-voice-interaction-capability-architecture.md) — voice interaction creates no alternate execution path around Operational Trust (**DL-91**, accepted)
- [concierge-contract.md](concierge-contract.md)
