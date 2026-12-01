# Document Lifecycle

> **Document status: Canonical governance.**
> Authority: [authority-order.md](authority-order.md).

---

## Purpose

Every Markdown file in this repository has a status. **No HTBW Markdown file may be unclassified.**

---

## Statuses

| Status | Meaning | Authority |
|---|---|---|
| **Canonical (constitutional)** | Defines the framework itself | Subordinate only to [../architecture/north-star.md](../architecture/north-star.md) |
| **Canonical** | Defines a responsibility, model, contract, or governance rule | Rank 3 in the authority order |
| **Active — subordinate** | Currently useful and consistent with canon, but not itself authoritative | Rank 4; canon prevails on conflict |
| **Historical — superseded** | Predates the refoundation and conflicts with canon | Rank 4/5; retained as evidence only |
| **Historical illustration** | A worked example retained for context, replaced by a canonical scenario | Evidence only |
| **Operational** | Checklists, development guides, and process documents | Non-architectural |

---

## Banner templates

Every file carries its banner immediately after the H1 title.

> The link paths in the templates below are **illustrative**. `<Responsibility>`, `<name>`, and
> `<path>` are placeholders, and every relative path must be rewritten relative to the directory of
> the file the banner is placed in. These template blocks are fenced examples and are deliberately
> excluded from link validation.

### Canonical (constitutional)

```markdown
> **Document status: Canonical (constitutional).**
> Subordinate only to [north-star.md](north-star.md).
> Terminology: [docs/models/glossary.md](../models/glossary.md).
```

### Canonical

```markdown
> **Document status: Canonical model.**
> Terminology: [glossary.md](glossary.md). Owning responsibility: **<Responsibility>**.
> Contract: [../contracts/<name>-contract.md](../contracts/<name>-contract.md)
```

### Active — subordinate

```markdown
> **Document status: Active — subordinate to the HTBW canonical architecture.**
> Canonical authority: [docs/architecture/framework.md](framework.md) and
> [docs/models/glossary.md](../models/glossary.md).
> Where this document conflicts with canonical authority, canonical authority prevails.
```

### Historical — superseded

```markdown
> **Document status: Historical — superseded by the HTBW constitutional refoundation.**
> This document predates the refoundation recorded in
> [docs/governance/decision-ledger.md](../governance/decision-ledger.md).
> It is retained as architectural evidence. It is **not** current authority.
> Canonical replacement: [<name>](<path>).
> Canonical terminology: [docs/models/glossary.md](../models/glossary.md).
```

### Historical illustration

```markdown
> **Document status: Historical illustration.**
> Retained as a worked example from the pre-refoundation exploration.
> Canonical scenarios: [docs/scenarios/README.md](../../docs/scenarios/README.md).
> Terminology in this document may be superseded; see
> [docs/models/glossary.md](../../docs/models/glossary.md).
```

---

## Supersession procedure

1. Create or identify the canonical replacement.
2. Add the Historical banner to the superseded document, naming the replacement explicitly.
3. Record the supersession in [decision-ledger.md](decision-ledger.md).
4. Update the disposition in [document-register.md](document-register.md).
5. **Do not delete the superseded document.** Evidence is preserved.

---

## Rules

1. A document may not claim authority it does not have. A banner is required, not optional.
2. Superseded terminology inside a historical document is **not** rewritten. The banner directs the
   reader to [../models/glossary.md](../models/glossary.md).
3. A canonical document must not link to a historical document as its authority.
4. A historical document may be cited as evidence, provenance, or origin of a preserved discovery.
5. Partial supersession is expressed inside the document — see the Historical appendix pattern in
   [../contracts/concierge-contract.md](../contracts/concierge-contract.md).
6. Every new Markdown file must be added to [document-register.md](document-register.md).

---

## Dispositions used in the register

| Disposition | Meaning |
|---|---|
| **Keep** | Unchanged and consistent with canon |
| **Revise** | Retained with a status banner applied |
| **Supersede** | Replaced by a canonical document; banner names the replacement |
| **Merge** | Content absorbed into a canonical document; original retained as evidence |
| **Archive** | Retained for history only; no ongoing role |
| **New** | Created by the refoundation |

**No file is deleted by the refoundation.**

---

## Visual artifacts (Issue #150, Owner decision 2026-12-01)

This section sets the **governance, authority, and storage boundary** for visual artifacts. It does
**not** define the visual language. **The governed Visual Canon, meaning the BehavesWell visual
language, Framework iconography, semantic colour, shape and relationship semantics, accessibility
characteristics, and prohibited representations, is owned by Issue #202**, which operates within this
boundary. This section creates no icon, diagram, or colour system.

**The rule:**

- **The Visual Canon and its normative reference visuals are governed.**
- **Visuals that apply the canon are not automatically architectural authority.**
- **Binary storage location alone does not determine authority.**

| Class | Examples | Authority | Where the file lives | Governed how |
|---|---|---|---|---|
| **Governed canon (text)** | North Star, Framework definitions, decisions, contracts, models; the Visual Canon's **semantic** definitions (#202) | **Authoritative** | This repository, or another governed BehavesWell repository named by #202 | Normal document governance (this document, the register, the ledger) |
| **Diagrams inside canonical documents** | Mermaid diagrams in `north-star.md`, `framework.md`, and other canonical documents | Part of the document that contains them | In that document | Versioned with the text that gives them meaning. **No separate visual register.** A conflict with the governing text is reconciled through normal repository governance |
| **Normative reference visuals** | A visual that **#202** determines is necessary to define the Visual Canon, such as a canonical Framework diagram, reference iconography, or permitted/prohibited examples | **Governed** — subordinate to the canon text it demonstrates | **One authoritative governed source**, named by #202 (not necessarily this source tree) | Version-controlled, reviewable, traceable to its semantic definition, registered, and changed only through governance |
| **Publication visuals** | YouTube graphics, video frames, article and Substack imagery, website illustrations, HTBW/BTBW/STBW educational graphics, Workbook graphics, social media, slides, marketing | **Publication evidence. Never architectural authority merely because published** | The publishing or content system; **not copied here** | **Must conform to the Visual Canon** where they represent governed concepts. A contradiction is handled through [public-claim-register.md](public-claim-register.md) and [external-publication-remediation-package.md](external-publication-remediation-package.md): the contradiction is identified, publication is remediated, the future publication is corrected, and historical provenance is preserved |
| **Acceptance / implementation evidence** | HA-DEV and UI screenshots, configuration captures, regression evidence | **Evidence** for the requirement or acceptance test it supports; never defines architecture | GitHub issue or acceptance evidence, a controlled user guide, or another governed evidence location | Traceability to the requirement and acceptance record; the binary is not duplicated |
| **Distribution assets** | `custom_components/htbw/brand/` (integration icons) and other files Home Assistant or the Marketplace require | Distribution requirement, not Visual Canon | **This repository**, where the platform requires them | Distribution standard. They must conform to the Visual Canon once #202 establishes it, where they depict BehavesWell concepts |
| **Brand / public-identity assets** | Logos, banners (e.g. `../../brand/`) | Not architecture; a convenience copy here is not authority | Wherever the brand workflow requires | If #202 designates one as normative, the Visual Canon names its authoritative source |
| **Historical visuals** | Predecessor Framework and video diagrams, e.g. references such as *HTBW-CORE-08* | **Historical / publication evidence** unless explicitly promoted into the Visual Canon. **Publication alone does not promote a visual** | Their original location | **Never silently rewritten.** Where historically important, the original is preserved with its provenance, date, and version, and is marked historical or superseded so it cannot compete with current canon |

**Authority, top to bottom:**

1. Governed BehavesWell/HTBW canon, including the accepted North Star, Framework definitions,
   decisions, contracts, models, and the governed Visual Canon semantics;
2. **informs** normative reference visuals, where explicitly governed as part of the Visual Canon;
3. **informs** publication visuals, which must conform and create no authority.

Acceptance and implementation evidence sits **separately**: it proves implementation or acceptance
state and does not define architecture.

**A public visual never outranks canon.** It may illustrate or teach the canon, evidence how the
Framework was communicated, or reveal a contradiction or an architecture question. It cannot create,
modify, or supersede architecture. **Where a public visual conflicts with current canon, current canon
governs**, and the visual becomes publication-remediation evidence.

**Boundary with #202.**

- **#150** (this section) answers: which visual artifacts are governed here, what makes a visual
  authoritative, where visual binaries may live, and how visuals relate to canonical architecture.
- **#202** answers: what the governed visual language and iconography are, what each element means,
  and which normative reference visuals define that language.

Neither absorbs the other.

**Unclassified file, recorded only.** The root `image.png` (added in commit `f8c4b75`, referenced
nowhere) is **unclassified** under this section. Its disposition is ordinary repository hygiene and is
not decided here.

---

## Related documents

- [authority-order.md](authority-order.md)
- [document-register.md](document-register.md)
- [decision-ledger.md](decision-ledger.md)
