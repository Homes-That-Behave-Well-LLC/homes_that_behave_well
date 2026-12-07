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
