# Agent Instructions

> **Document status: Operational.**
> Process document for AI engineering agents (GitHub Copilot, Claude Code, and others). Creates no
> architecture authority; see [docs/governance/authority-order.md](docs/governance/authority-order.md).
> Where this document and the governance documents it references differ, those documents prevail.

The repository and its GitHub issue history are the shared source of truth. Reconstruct the context
for every issue from them; never rely on another agent's conversational memory or summaries.

## Before any work

- **Authority.** [docs/governance/authority-order.md](docs/governance/authority-order.md) governs.
  Ground implementation work as
  [docs/governance/htbw-architecture-execution-grounding-standard.md](docs/governance/htbw-architecture-execution-grounding-standard.md)
  and [docs/governance/standard-implementation-prompt-header.md](docs/governance/standard-implementation-prompt-header.md)
  require: read the ADRs, then contracts, then models, then existing implementation, then the issue. If
  the issue conflicts with higher authority: **stop**, document the conflict, recommend a correction.
- **Home Assistant First** (P21, DL-30, DL-155 in [docs/architecture/principles.md](docs/architecture/principles.md)):
  record the native-first evaluation with the official documentation consulted and a Core integration
  that uses the pattern.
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
