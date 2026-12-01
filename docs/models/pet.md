# Pet Model

> **Document status: Canonical model.** Consolidated Pet model, created 2026-12-01 under **Issue #144**
> (Documentation Remediation — not an architecture decision) as Active — subordinate pending Owner
> acceptance; **accepted 2026-12-01 (Issue #144, Owner Acceptance PASS on commit `bfe06fb`)**.
> Terminology: [glossary.md](glossary.md). Owning responsibility: **Foundation** (the Pet object and its
> relationships). Care belongs to **Stewardship**, location and activity Facts to **Truth**, disclosure to
> **Operational Trust**. **Identity owns nothing about a Pet.**
>
> **This document creates no architecture and is not a second authority.** It is the one place to find
> the Pet model. Each statement summarizes the accepted source cited beside it. **Where wording differs,
> the cited source governs.** A change to Pet semantics is made in the owning source first, then
> reflected here.

---

## Purpose

Every other first-class household object has a model document: [home.md](home.md), [room.md](room.md),
[asset.md](asset.md), [person-and-identity.md](person-and-identity.md). Before this document, the
accepted Pet model was spread across the glossary, the asset, stewardship and truth models, the
contracts, privacy and Operational Trust, and four scenarios. This document puts it in one place.
It changes no boundary.

---

## 1. Definition

> **Pet** — a non-human household member that may carry Stewardship obligations (medication, food,
> walks, veterinary appointments) and may be relevant to Truth and safety. **A Pet is not a Person and is
> not an Asset**, and must never be reduced to an equipment record. A Pet is a Truth Fact **Subject** and
> is never routed through Identity.
>
> — [glossary.md](glossary.md), **Pet** (constitutional; quoted, not restated)

- A Pet is a Foundation **object type**. The authority is
  [../contracts/foundation-contract.md](../contracts/foundation-contract.md), *What Foundation
  guarantees*.
- The Home contains *the set of Pets*. The authority is [home.md](home.md).
- Like every Foundation object, a Pet has a stable, canonical, governed identifier. The authority is
  [glossary.md](glossary.md), **Identity Subject** (**DL-84**).

---

## 2. What a Pet is not

| A Pet is not… | Consequence | Authority |
|---|---|---|
| **a Person** | No Person record and no Person Setup. Not an Identity Participant | [glossary.md](glossary.md) **Pet**; [person-and-identity.md](person-and-identity.md) *Person*; [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md) Scenario 5 |
| **an Asset** | Never an inventory item or equipment record. *"People are not Assets. Pets are not Assets."* | [asset.md](asset.md) object distinctions; [stewardship.md](stewardship.md); [../contracts/stewardship-contract.md](../contracts/stewardship-contract.md) |
| **an Identity subject** | Not part of Identity's candidate set, which contains **known Persons only**. No Identity Assertion, no fusion, no **DL-39** band | [truth.md](truth.md) *The Person asymmetry*; [../contracts/truth-contract.md](../contracts/truth-contract.md); [person-and-identity.md](person-and-identity.md) non-person tracker row |
| **a native Home Assistant object** | Home Assistant has **no native Pet primitive** | [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md) object distinctions and rows **L1**/**L2** |

---

## 3. Responsibility boundaries

| Responsibility | Owns | Does not own | Authority |
|---|---|---|---|
| **Foundation** | The Pet object, its identifier, and its relationships: `caretaker-of`, `owner-of`, declared `located-in`, and a veterinarian as a **Service** relationship | Care or current location | [../contracts/foundation-contract.md](../contracts/foundation-contract.md); [room-configuration.md](room-configuration.md) (`located-in` is scoped to Pet, Asset and Device subjects); [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) Use Case 2 |
| **Stewardship** | Pet care obligations, accountability, caretaker assignment, Delegated Access Grants over a Pet's care (**DL-57**), and care history | The Pet record | [stewardship.md](stewardship.md); [../contracts/stewardship-contract.md](../contracts/stewardship-contract.md) |
| **Truth** | Pet location and activity **Facts**, with the Pet as Fact Subject | The Pet record | [truth.md](truth.md); [../contracts/truth-contract.md](../contracts/truth-contract.md) |
| **Operational Trust** | Consent and disclosure evaluation for pet-derived information | The Pet | [operational-trust.md](operational-trust.md) *Pet location may disclose human movement* |
| **Concierge** | Delivers reminders and performs escalation. **Stewardship supplies intent and does not send notifications** | Care obligations | [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md) Scenario 5 |
| **Identity** | **Nothing.** A Pet is never routed through Identity | — | [truth.md](truth.md); [../contracts/truth-contract.md](../contracts/truth-contract.md) |

---

## 4. Care — Stewardship

- A Pet may carry care obligations: medication, food, walks, and veterinary appointments. Each has its
  own accountability and significance. Authority: [stewardship.md](stewardship.md) *Scope of care* and
  representative obligations; [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md)
  Scenario 5.
- **Evidence that care occurred** uses the **Care Evidence Record** (**DL-48**, resolving **OD-75**).
- **Authority to act** over a Pet's care is an explicit, scoped **Delegated Access Grant** (**DL-57**,
  resolving **OD-76**). It is never inferred from a relationship. Authority: [stewardship.md](stewardship.md).
- **Care history is Stewardship history**, not Continuity. Authority:
  [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) Use Case 2, row 11.
- **No consent object attaches to a Pet.** The household declares the care, and consent attaches to the
  humans whose data or surfaces are involved. Authority:
  [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) Use Case 2, row 3.

### No diagnosis and no health inference

**No medical diagnosis or health inference is produced for an animal.** A wearable or activity Fact is
evaluated **only** against an explicitly configured care requirement. Where no such requirement exists,
**nothing is produced**. Authority: [stewardship.md](stewardship.md) (*Preference, Requirement, and medical
threshold are three distinct kinds*: *"A Requirement is never a diagnosis"*); [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md)
Use Case 2, row 16, reference scenario C, and acceptance scenario 2.3.

---

## 5. Location — Truth only

> ***"Where is Maisey?"* is a Truth-only question.** — [truth.md](truth.md);
> [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md)

| Rule | Authority |
|---|---|
| Pet location is a **Location Fact** with Subject = Pet. It is one Fact class of the existing Truth model. **No `PetLocationAssertion` exists or may be created** | [../governance/decision-ledger.md](../governance/decision-ledger.md) *Notes on the location and engagement-context open decisions*; [../scenarios/README.md](../scenarios/README.md) |
| Pet location requires **no** Identity Assertion and **must not be routed through Identity** | [../contracts/truth-contract.md](../contracts/truth-contract.md) |
| A Pet Fact carries **Truth Fact Confidence** (**DL-58**). It is **structurally unable** to carry a **DL-39** Identity Confidence Band | [../contracts/truth-contract.md](../contracts/truth-contract.md) *Truth Confidence Band guarantee (DL-58)* |
| **A tag is not its wearer.** A tag establishes where the **tag** is. That the tag is on the Pet is a **declared association**, and it can be wrong. A tag-location Fact never establishes any human identity | [../contracts/truth-contract.md](../contracts/truth-contract.md); [truth.md](truth.md) *What each source may establish about a non-Person Subject*; [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) Use Case 2, row 17 |
| A tag carried by a person is **never** identity evidence | [person-and-identity.md](person-and-identity.md); [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) section 4 |
| A removed or shed tag leaves the Pet-location Fact reduced, `unresolved`, or `unknown`. The conflict is preserved (**DL-63**) | [truth.md](truth.md); [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) section 4 |
| **`unknown` is never the last known Room.** A stale tag gives `unknown` | [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md); [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) acceptance scenario 2.2 |
| Room granularity must be **grounded**. Deriving a Pet's Room from a tag is **not verified** (**L2**). The default honest answer is about the tag | [../architecture/home-assistant-boundary.md](../architecture/home-assistant-boundary.md); [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) section 3 |
| A **declared** `located-in` is not current location. Current location is a Truth Fact | [../contracts/foundation-contract.md](../contracts/foundation-contract.md) |

---

## 6. Privacy, consent, and disclosure

**A pet-location answer can disclose a person's movements.** It is audience-evaluated like any other
disclosure (**DL-34**). Authority: [operational-trust.md](operational-trust.md) *Pet location may disclose
human movement*; [../architecture/privacy.md](../architecture/privacy.md).

- Consent to track a Pet is **not** consent to derive household movement or occupancy patterns.
- *"Maisey is in the Primary Bedroom"* is a room-occupancy disclosure. Naming a Pet does not exempt a
  sensitive Room.
- Pet-location evidence never nominates a candidate Person, never enters identity fusion, and never
  creates person-scoped learning.
- Historical Pet questions go through **Subject Authorization** (**DL-130**). The `caretaker-of`
  relationship supplies a **candidate**, never authorization. Authority:
  [operational-trust.md](operational-trust.md);
  [../scenarios/historical-retrieval-and-access.md](../scenarios/historical-retrieval-and-access.md).

---

## 7. Lifecycle and retention

| Concern | Rule | Authority |
|---|---|---|
| Governing parent | The **Pet** (**DL-45**) | [truth.md](truth.md) *Governing parent, cleanup, and retention by Subject* |
| Parent removal | Pet removal cleans up Pet-subject Facts and their history on the same terms as a Person. Preservation Holds and retention floors apply | [truth.md](truth.md); [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) section 6 |
| Tag removal | The tag is **evidence, not the parent**. Removing it withdraws current Facts and deletes no history | Same |
| Retention | Truth-owned governed history (**DL-47**) | Same |
| Evidence Package anchor | A Pet may be the declared primary Subject anchor (**DL-135**, reusing **DL-105**) | [../architecture/connected-storage.md](../architecture/connected-storage.md) |
| No second store | Native evidence is referenced. There is no parallel location history (**DL-42**, **DL-46**) | [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) section 6 |

---

## 8. Implementation status

**None.** The Integration implements no Pet object, Pet surface, or Pet Fact. HTBW Core is greenfield
(**DL-19**). This document does not decide how a Pet is realized in the Integration.

---

## Scenarios

- [../scenarios/where-is-maisey.md](../scenarios/where-is-maisey.md) — the Truth-only location path
- [../scenarios/stewardship-use-cases.md](../scenarios/stewardship-use-cases.md) — Use Case 2, Pet
  Stewardship
- [../scenarios/stewardship-obligations.md](../scenarios/stewardship-obligations.md) — Scenario 5, pet
  medication
- [../scenarios/historical-retrieval-and-access.md](../scenarios/historical-retrieval-and-access.md) —
  Maisey as a historical-query Subject

---

## Related documents

- [glossary.md](glossary.md)
- [asset.md](asset.md)
- [stewardship.md](stewardship.md)
- [truth.md](truth.md)
- [person-and-identity.md](person-and-identity.md)
- [operational-trust.md](operational-trust.md)
- [../contracts/foundation-contract.md](../contracts/foundation-contract.md)
- [../governance/decision-ledger.md](../governance/decision-ledger.md)
