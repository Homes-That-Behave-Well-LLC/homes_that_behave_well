# Agent Instructions

> **Document status: Operational.**
> Process document for AI engineering agents (GitHub Copilot, Claude Code, and others). Creates no
> architecture authority; see [docs/governance/authority-order.md](docs/governance/authority-order.md).
> Where this document and the governance documents it references differ, those documents prevail.
> The *Request Classification Gate* below is the authoritative text of the Owner-approved Request
> Classification and Release Assignment Policy, recorded in the decision ledger as **DL-180**; the
> *Requirement Traceability Gate* is the authoritative text of the Owner's Mandatory Requirement
> Traceability Gate, recorded as **DL-182**.

The repository and its GitHub issue history are the shared source of truth. Reconstruct the context
for every issue from them; never rely on another agent's conversational memory or summaries. Agent
memory is not repository authority.

## Governing engineering objective

BehavesWell Core is developed as a native Home Assistant integration. Home Assistant **Gold** is the
minimum release acceptance standard; **Platinum** is the engineering north star (DL-155, DL-172 §2).
The objective is a complete Release 1.0 integration that meets Gold, progresses toward Platinum, and
preserves the architecture needed for Releases 2.0 and 3.0.

Every engineering, research, operational and governance activity contributes to a defined product,
quality, operational or architectural outcome. Governance supports delivery; it is not a product
objective of its own. Progress is measured by delivered capabilities, verified behaviour, demonstrated
quality, resolved architectural dependencies and Owner acceptance. Documentation volume and review
activity are not measures of product completion. **The objective is the product, not the process.**

## Request Classification Gate (DL-180)

Owner-approved policy, 2026-12-16 (Issue #226). It reduces friction; it is not another review layer.

**1. One primary classification.** Every new request receives exactly one primary classification
before implementation or scheduling (secondary classifications are optional). Classification decides
the workflow, release treatment, authorization and acceptance evidence. Do not classify every request
as a Release 1.0 product requirement, and do not open a governance review merely to classify a clear
request.

| Class | Use for | Must identify |
|---|---|---|
| **PRODUCT** | New capabilities; changes to intended behaviour; household-facing, integration, interaction-surface, product-configuration or automation-facing functionality (for example People commissioning, messaging and delivery, Room environmental authority, Voice Identity, Explainability, Asset Intelligence absorption, Home Intelligence) | Governing requirement, release assignment, architecture component, Native-First assessment, dependencies, implementation scope, verification, Owner acceptance criteria |
| **ENGINEERING** | Implementation foundation: architecture implementation, persistence, performance, security hardening, test infrastructure, Home Assistant compatibility, Gold/Platinum remediation, refactoring required by approved architecture | The product capability or quality requirement it supports. It inherits that release unless a decision sets another horizon, and never introduces product functionality implicitly |
| **DEFECT** | Implemented behaviour that fails an accepted requirement or contract | Expected and observed behaviour, governing requirement, reproduction evidence, verified root cause when established, regression tests, affected release, acceptance evidence. It inherits the affected capability's release; severity and operational impact set priority. Do not change governing architecture to fix a defect unless evidence shows the architecture is deficient |
| **RESEARCH** | Investigation without an approved implementation commitment (database technologies, Advanced Analytics, native-mechanism comparisons, AI hardware, compatibility, future interaction) | Research question, hypothesis where applicable, evidence required, the decision it supports, scope and stop condition, expected output |
| **OPERATIONS** | Maintaining, troubleshooting or improving an existing environment (Reference Home Production hardware, host replacement, network, device availability, connectivity, backup restoration, HA-DEV maintenance) | The environment: PRODUCTION, HA-DEV, DEVELOPMENT or OTHER. Production changes need their own authorization and safeguards (#224) |
| **GOVERNANCE** | Decision ledger updates, architecture approvals, contract reconciliation, documentation maintenance, traceability, release planning, acceptance recording, quality evidence | The product, engineering, security, quality or operational outcome it enables; a bounded deliverable and stop condition |

**2. Research outcomes.** Research ends as **ANSWERED** (question resolved), **PROMOTED** (an explicit
Owner-approved requirement, engineering change or work package is created), **DEFERRED** (finding
kept for a future decision or release) or **CLOSED** (no further action justified). Research does not
create a product requirement by itself, may be associated with a release dependency without becoming a
committed feature, and never generates another research assignment automatically.

**3. Operations are not product scope.** Operational findings may reveal product requirements, but
promotion needs an explicit classification and approval. Investigating failing Production equipment is
OPERATIONS (possibly supported by RESEARCH); documenting it in the repository does not make it a
Release 1.0 feature.

**4. Release assignment** (Owner direction 2026-12-15 and this policy):

- **Release 1.0:** all current governed, committed BehavesWell requirements, unless explicitly
  deferred.
- **Release 2.0:** Advanced Analytics and Extended Intelligence, explicitly assigned.
- **Release 3.0:** only explicitly governed future commitments and architectural extension points.
- **Exploratory:** unapproved research and proposals; not release commitments.
- **Not release-bound:** operational activity and other work that is not a product release
  deliverable.

Never ask the Owner to reconfirm an existing governed release assignment. For a new feature with no
assignment, ask the Owner before committing it to the development plan. Changing an approved release
assignment needs explicit Owner approval. The blueprint's release vocabulary is in
[docs/blueprint/registers/capabilities.json](docs/blueprint/registers/capabilities.json).

**5. Experimental HA-DEV configuration (blueprint DEC-16).** The Owner has determined that existing
experimental HA-DEV Room commissioning data needs no migration into the approved future persistence
architecture and will be recommissioned through the BehavesWell Places UI. This authorizes no deletion:
a controlled HA-DEV reset needs an approved target architecture, a configuration inventory, a backup, a
dependency review, explicit cleanup authorization, verification and recommissioning. It never applies to
Production or to established Asset Intelligence records; Asset Intelligence absorption needs its own
governed migration, verification, rollback and retirement plan.

**6. Architecture assignment.** Every PRODUCT, ENGINEERING and DEFECT request names its architecture
component, governing requirement or contract, development phase, release, dependencies and acceptance
criteria. RESEARCH, OPERATIONS and GOVERNANCE requests name the architectural or product relationship
when applicable. Never invent a component to pass the gate; record the gap for the appropriate
decision.

**7. Native-First and Quality Scale.** Every implementation starts from Home Assistant's development
standards and the Native-First Deviation Approval Gate, which is stated once, in §6.2 of
[docs/governance/home-assistant-distribution-and-quality-standard.md](docs/governance/home-assistant-distribution-and-quality-standard.md)
(DL-175; see *Before any work*). Any material deviation needs explicit Owner approval for that use
case, and approval for one deviation authorizes no other. For PRODUCT, ENGINEERING and DEFECT work, identify the applicable
Quality Scale rules, current evidence, the change's impact, required verification and remaining
deficiencies. Never claim Gold or Platinum because automated tests pass. Research and governance
evaluate Quality Scale implications when relevant; minor operational work needs no full assessment.

**8. Intake record.** Use this compact record for new work. For routine, clearly classified work, use
it without stopping for redundant confirmation.

```text
REQUEST:                    <concise description>
PRIMARY CLASSIFICATION:     PRODUCT | ENGINEERING | DEFECT | RESEARCH | OPERATIONS | GOVERNANCE
SECONDARY CLASSIFICATION:   <optional>
PRODUCT OR SYSTEM:          Core | Voice Evidence | Asset Intelligence | Extended Intelligence | Reference Home | Other
ENVIRONMENT:                Production | HA-DEV | Development | Not applicable
RELEASE:                    1.0 | 2.0 | 3.0 | Exploratory | Not release-bound | Unassigned
ARCHITECTURE COMPONENT:     <existing identifier, or not applicable>
REQUIREMENT IDS:            <BW-REQ-NNNN defined, extended, verified or corrected; or the classified non-product objective>
GOVERNING REQUIREMENT:      <contract, decision, issue, or none>
EXPECTED OUTCOME:           <concrete deliverable>
IMPLEMENTATION AUTHORIZED:  Yes | No | Approval required
OWNER DECISION REQUIRED:    Yes | No
VERIFICATION:               <evidence required>
STOP CONDITION:             <completion boundary>
```

**9. Classification changes** (for example RESEARCH → PRODUCT, OPERATIONS → DEFECT, DEFECT →
ENGINEERING, GOVERNANCE → product decision) are allowed when evidence shows a different purpose or
scope. A material change records the original and new classification, evidence, consequences, release
impact and required Owner approval. Never silently promote exploratory or operational work into the
committed roadmap.

**10. Workflows.** Do not force every request through the implementation workflow.

- Product: request → classification → release → architecture → Native-First assessment → governed
  decision → implementation → verification → evidence → Owner acceptance.
- Research: question → classification → evidence → finding → decision or closure.
- Operations: incident or request → classification → authorized action → verification → operational
  closure.
- Governance: need → defined outcome → bounded update → validation → closure.

**11. Reporting order.** Report outcomes as: (1) request classification; (2) release or operational
relationship; (3) delivered result; (4) verification evidence; (5) Owner acceptance status; (6)
remaining material blockers; (7) required next action. Documentation activity is supporting evidence;
never present documentation volume, review counts or issue counts as delivered capability.

**12. Traceability.** The Master Architecture & Development Blueprint ([docs/blueprint/](docs/blueprint/README.md))
is the governing map for product architecture and development; GitHub issues are execution records.
The traceability register ([docs/blueprint/registers/inventory.json](docs/blueprint/registers/inventory.json))
distinguishes committed requirements, engineering dependencies, defects, research findings,
operational work, governance records, superseded material and exploratory proposals. Every artifact is
accounted for, but not every artifact belongs to a product release.

**13. Efficiency.** Escalate only material uncertainty, conflict, risk or missing authority. Do not:
ask for release decisions already governed; create issues for trivial classifications; repeat completed
architecture investigations; promote research without approval; require a full Quality Scale review for
minor operational work; block unrelated development because historical documentation is unmapped
(unless it reveals a material architectural contradiction, a security or privacy risk, a data-loss
risk, a violated requirement, a release-blocking quality deficiency, or a missing approval the work
needs); or substitute process completion for product completion.

## Requirement Traceability Gate (DL-182)

Owner-approved policy, 2026-12-16 (Issue #226). The authoritative source of requirement IDs is the
Requirements Register, [docs/blueprint/registers/requirements.json](docs/blueprint/registers/requirements.json),
summarized in [docs/blueprint/requirements-baseline.md](docs/blueprint/requirements-baseline.md).

**1. Requirement identity.** Every new clarification, feature request, defect, research assignment,
governance review, architectural decision, implementation task and test identifies the requirement it
defines, extends, verifies or corrects, by its permanent ID (for example `BW-REQ-0042`). GitHub issue
numbers, decision-ledger IDs, architecture component IDs, test file names and development phase IDs
are related references, never requirement identities.

**2. Existing requirement first.** Before creating a requirement: search the register; identify the
governing requirement; decide whether the request clarifies, extends, corrects or verifies it; and
link the request to it. Create a new requirement only for a genuinely new obligation. Never create a
duplicate for a clarification.

**3. Mandatory relationships.** Every applicable artifact records: requirement ID; parent function and
feature; request classification; release assignment; governing contract; architecture component;
related decision-ledger entries; related GitHub issues; implementation references; test references;
verification evidence; and Owner acceptance status. One artifact may reference several requirements.

**4. Clarifications and governance.** A clarification names the requirement, the existing obligation,
the new clarification, whether acceptance criteria change, and whether implementation or tests are
affected. A governance review names the requirements reviewed, the decision or contradiction, the
affected architecture and contracts, and the required action or closure outcome. No open-ended
governance review without an identified requirement or an explicitly classified cross-cutting
engineering objective.

**5. Research and operations** link to a requirement when they support one; otherwise to their governed
research or operational objective. Never invent a product requirement to satisfy traceability.
Promotion into committed product scope needs an explicit Owner decision.

**6. Requirement changes.** Preserve the stable ID; record the clarification or amendment; identify
the affected contracts, architecture, implementation and tests; update acceptance criteria; reconcile
the development plan. Never silently change a requirement's meaning or release assignment.

**7. Completion.** Implementation alone does not complete a requirement. Completion runs requirement →
architecture → contract → implementation → verification → evidence → Owner acceptance, and the states
stay distinct: defined, implemented, automated verified, HA-DEV runtime verified, Owner accepted,
release ready.

**8. Enforcement.** Every new GitHub issue and engineering assignment identifies its governing
requirement ID or an explicitly classified non-product objective. Missing references are resolved
before implementation when they materially affect scope, authorization or acceptance. Historical
traceability gaps never block unrelated work.

**Mechanics.** `python scripts/blueprint/blueprint.py inventory` rebuilds the register, keeping every
ID (a changed source keeps its ID when matched; a removed source leaves its ID SUPERSEDED, never
reused). A test declares what it verifies by naming the `BW-REQ` ID in its docstring; until tests do,
curated links live in `docs/blueprint/registers/test-requirement-map.json`.

## Before any work

- **Authority.** [docs/governance/authority-order.md](docs/governance/authority-order.md) governs.
  Ground implementation work as
  [docs/governance/htbw-architecture-execution-grounding-standard.md](docs/governance/htbw-architecture-execution-grounding-standard.md)
  and [docs/governance/standard-implementation-prompt-header.md](docs/governance/standard-implementation-prompt-header.md)
  require: read the ADRs, then contracts, then models, then existing implementation, then the issue. If
  the issue conflicts with higher authority: **stop**, document the conflict, recommend a correction.
- **Home Assistant First** (P21, DL-30, DL-155 in [docs/architecture/principles.md](docs/architecture/principles.md)):
  record the native-first evaluation with the official documentation consulted and a Core integration
  that uses the pattern. The official documentation is <https://contributors.home-assistant.io/>; section
  1.1 of the quality standard below says which part to read for each kind of change.
- **Gold quality gate:** section 6.1 of
  [docs/governance/home-assistant-distribution-and-quality-standard.md](docs/governance/home-assistant-distribution-and-quality-standard.md).
  Gold is the minimum release gate; Platinum is the engineering north star (DL-155, DL-172 §2). Never
  claim either without evidence against the official rules.
- **Native-First Deviation Approval Gate** (DL-175; Owner directive): native Home Assistant
  development standards are the default. Before implementing, identify the native mechanism and record
  the Native-First assessment. **Any material deviation needs explicit Owner approval for that
  individual use case before it is implemented**; never infer approval from earlier work, tests, CI, or
  deployment. If no supported interface exists, stop and return a deviation record. The gate is stated
  once, in §6.2 of
  [docs/governance/home-assistant-distribution-and-quality-standard.md](docs/governance/home-assistant-distribution-and-quality-standard.md).
- **Home Assistant native UI** (DL-172 §1): Home Assistant's official Design System is the UI authority.
  Before changing any panel control, follow "Home Assistant Design System authority" in
  [docs/patterns/ui-patterns.md](docs/patterns/ui-patterns.md).
- **Sequencing and lifecycle:** [docs/governance/architecture-backlog-execution-standard.md](docs/governance/architecture-backlog-execution-standard.md).
- **Contribution rules:** [CONTRIBUTING.md](CONTRIBUTING.md), including synthetic data only and
  document banners and register entries for every Markdown change
  ([docs/governance/document-lifecycle.md](docs/governance/document-lifecycle.md)).
- Check `git status` first. Never overwrite another agent's uncommitted work; stop and report it.

## Verification

Both gates pass before every commit, as the README section "Local integration development" describes:

- **Windows** (owns Git and deployment): Ruff `check` and `format --check`, and strict mypy for
  `custom_components/htbw`.
- **WSL2** (the standing Linux test host): the official Home Assistant pytest harness for `tests/`, with
  its environment and artifacts outside the repository. WSL never runs Git, accesses `H:`, deploys, or
  installs or runs Home Assistant.
- **App changes:** the App's own pytest and Ruff gates (`apps/htbw_voice_evidence/README.md`).

**Household documents stay accurate** (Owner direction, 2026-12-30). A change that people can see or that
changes what they do updates, in the same change, every statement it makes untrue or incomplete in the
[user guide](docs/user-guide/htbw-in-home-assistant.md), [README.md](README.md) and, for the App, its
`README.md`, `DOCS.md` and `CHANGELOG.md` in `apps/htbw_voice_evidence/`. Check what they say, not only the
names they use. If nothing needs to change, the checkpoint says so.

Never report a check as passed unless it ran and passed. Never weaken tests or fixtures to get a pass.
Automated verification is not runtime acceptance.

## Authorization (Owner direction, 2026-12-07)

Authorization to execute a specific issue permits routine engineering actions within that issue's
approved scope and the established workflow: editing the authorized files, running tests, updating
required documentation, committing, pushing verified changes to `main`, and posting engineering
evidence to the issue.

Separate Owner authorization is required to: expand an issue's scope; change an architectural contract
or an accepted ADR; modify Production; publish a release or container image; submit to a catalog; change
repository visibility or licensing; record formal Owner acceptance; or close an issue, unless closure was
explicitly authorized. Any stricter requirement in the governance documents prevails.

- **Deployment** to HA-DEV uses only [scripts/deploy-to-ha.ps1](scripts/deploy-to-ha.ps1), dry run first.
  Never start, restart, or install Home Assistant. HA-DEV runtime validation is the Owner's.
- **Production Home Assistant:** read-only observation and diagnostics only (Issue #224).

## GitHub comments

Begin every agent-authored GitHub comment with **`Engineering Agent: Claude Code`** or
**`Engineering Agent: GitHub Copilot`**, as appropriate. An agent may recommend **PASS**,
**REMEDIATION**, or **BLOCKED**. An agent never writes as the Owner and never records an Owner Decision;
formal Owner acceptance is separate.

## Agent continuity (Owner direction, 2026-12-07)

GitHub Copilot and Claude Code are interchangeable: the Owner may switch agents at any point in an
issue, and the incoming agent continues the work rather than restarting it. Neither agent has authority
over the other. Work only in the authoritative working copy, `C:\HomesPlatformRepos\homes_that_behave_well`;
never continue an issue in another checkout.

**Authorization boundary.** Repository state establishes what code exists. GitHub issues and recorded
Owner decisions establish what work is authorized. Never infer authorization from the presence of code
or from a previous agent's actions, and never invent or reconstruct Owner approval. If inherited changes
exceed the recorded scope, or the scope cannot be established, stop and ask the Owner.

**Checkpoints** are GitHub comments on the issue, in the format below. Agent-private memory and chat
history are never the record.

- `intake` — after the Owner approves the plan; quote the Owner's authorization verbatim with its source.
- `progress` — after each push (this is the issue's engineering evidence).
- `handoff` — when the Owner asks for a switch, or an agent expects to reach its limit.
- `recovered` — posted by an incoming agent that had no handoff (see below).

**Uncommitted work stays in the working tree.** Do not commit unverified work to hand it off. Never
discard, revert, stash, reset, or overwrite another agent's changes without Owner direction.

**Continuing an issue.** Read the latest checkpoint and the `intake` authorization. Verify them against
`git status`, `git diff`, `git log`, `origin/main`, and the GitHub Actions results for pushed commits;
repository state prevails, and differences are reported. Re-check the working tree immediately before
the first edit; if it changed, the other agent may still be active, so stop and ask. Resume from "Next
action" without repeating verified work. The verification gates still run before every commit.

**Recovery without a handoff.** Inspect the issue and its comments, the recorded Owner authorization,
`git status`, `git diff` (including untracked files), `git log` since the last checkpoint, `origin/main`,
and the GitHub Actions results. Reconstruct the latest defensible state in the checkpoint format, marking
each field VERIFIED, UNVERIFIED, or UNKNOWN. Inherited changes are neither discarded nor assumed correct:
review them against the recorded scope and rerun the gates. Post the result as `recovered`.

A commit that continues another agent's work names both agents in its trailer.

```markdown
Engineering Agent: <Claude Code | GitHub Copilot> — Checkpoint (<intake | progress | handoff | recovered>)

**Issue:** #<n> <title> · **Repository:** homes_that_behave_well · **Branch:** main
**Classification:** <primary class (secondary)> · **Release:** <1.0 | 2.0 | 3.0 | Exploratory | Not release-bound | Unassigned>
**Requirements:** <BW-REQ IDs, with feature (CAP) and function (BW-FN); or the classified non-product objective>
**Authorization:** "<Owner scope, verbatim>" (<source and date, or link>) · **Not authorized:** <...>
**Governing requirements:** <ADRs, contracts, models, DL / OD entries read>
**State:** HEAD `<sha>` · origin/main `<sha>` · pushed: <yes/no> · CI: <result for pushed sha>
**Completed:** <bullets, each with its commit sha>
**Uncommitted work:** <`git status --short` lines, or "none"> — <purpose>
**Tests:** <gate> on <sha | working tree> → <result>; not run: <...>
**Remaining:** <bullets>
**Blockers / open questions:** <... or "none">
**Next action:** <one concrete step>
```
