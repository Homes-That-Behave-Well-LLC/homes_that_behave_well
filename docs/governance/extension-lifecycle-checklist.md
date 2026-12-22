# Extension Lifecycle Checklist

> **Document status: Operational.**
> Owner-mandated checklist (DL-211, 2026-12-22; WP-18), accepted with WP-18 and mandatory for every
> future extension (DL-213: "The extension lifecycle checklist is mandatory for future extensions.";
> "Each extension's cleanup behavior must be decided individually."; "Do not generalize Voice Evidence
> biometric deletion to other Apps."). It creates no architecture authority:
> contracts and the decision ledger prevail. The rules it applies are in
> [../contracts/foundation-contract.md](../contracts/foundation-contract.md), *Integration Settings
> and the Connected Storage Dependency Lock*, and in the Specialized App Standard
> ([../blueprint/foundation-architecture.md](../blueprint/foundation-architecture.md), section 26).
> Terminology: [../models/glossary.md](../models/glossary.md).

## 1. Purpose

A BehavesWell platform extension gets its own section in Integration Settings (the household
config entry's native options flow). No extension section is implementation-ready until the
decisions in this checklist that apply to it are resolved and approved. An answer must be recorded
before it can be implemented, and each answer cites its authority (contract, decision or issue).
"Open" means the decision is missing and blocks the section.

The checklist complements the Specialized App Standard and WP-76 (GAP-37, unresolved); it does not
replace either. Every extension has its own disablement and cleanup lifecycle: Voice Evidence's
biometric deletion is never generalized to another App (DL-211).

## 2. The checklist

| Area | Decisions |
|---|---|
| **A. Capability definition** | What the extension provides; what Core already provides without it; what additional capability it introduces. |
| **B. Installation and dependencies** | Required App or integration; supported versions; installation detection; compatibility; connection; readiness; failure behaviour. |
| **C. Enablement** | What the Core access control authorizes and what it does not; prerequisites; household enablement; Person authorization boundaries. |
| **D. Data ownership** | Authoritative configuration and where it is held (`htbw.household`, `htbw.trust`, the config entry, or the App); App-owned technical configuration; data storage; Connected Storage dependency (and its entry in the governed inventory, `custom_components/htbw/extensions.py`); backup coverage; recovery. |
| **E. Retention** | Data retained; retention choices; default; changing retention; individual-rights obligations. |
| **F. Disablement** | What Core access stops; which dependent capabilities become unavailable; what continues independently in the App; required warnings. |
| **G. Cleanup** | What is retained, deleted, archived or disconnected; what remains available; what must be verified; what is explicitly preserved. |
| **H. Failure recovery** | Partial failure; retry; idempotency; Repairs; authorization during cleanup; recovery after restart. |
| **I. User experience** | Section title; purpose; switch wording; prerequisite explanation; dependency warning; destructive acknowledgment (a checkbox for destructive or materially consequential cleanup); completion message; failure message. |
| **J. Verification** | Automated tests; HA-DEV runtime tests; requirement traceability; lifecycle acceptance; Owner acceptance. |

## 3. Voice Evidence (implemented section)

The first extension section, Core 0.4.0. Its decisions are resolved for the household-scope lifecycle.

| Area | Resolution |
|---|---|
| A | Adds Voice Identity: household members' Voiceprints, enabling Core to recognize who is speaking (identity-contract.md, Contract A to D; CAP-032). Core alone provides no speaker biometrics. |
| B | BehavesWell Voice Evidence App, bound by Supervisor Discovery to the household entry (config entry `voice_evidence` connection). Compatibility and readiness come from the Contract A handshake (`VoiceEvidenceOutcome`). The section shows installed, available, enabled for Core and ready for use separately. |
| C | "Enable Core access (Voice Identity)" sets household Voice Identity enablement (`htbw.household`, DL-203). It does not install, start or configure the App and grants no Person access: each Person gives consent (DL-56, `htbw.trust`) and enrolls (WP-22, #163; Person Setup #225). Offered only while the App is installed and available, or while Voice Identity is on. Turning it on needs configured, available Connected Storage and creates the Voice Identity folder (DL-151 SS2.3). The section shows the storage location and its health read-only and never offers a storage field; storage is selected first in Connected Storage (DL-212). |
| D | Voiceprints and retained enrollment recordings are App-owned, in the Voice Identity folder under the Connected Storage root (DL-151, BW-REQ-1794). Governed inventory entry `voice_evidence`. Backup and recovery: connected-storage.md. |
| E | "Retain Enrollment Recordings" (DL-145), an explicit choice when the Integration is added; Delete removes kept recordings and never a working Voiceprint. Person-scope deletion with enrolled Voiceprints: WP-22 (DL-206). |
| F | Turning Voice Identity off withdraws Core's use of the App; enrollment and recognition stop. The App's speaker model and settings are kept. |
| G | Contract D household scope: the App deletes all biometric evidence it holds and verifies none remains; Core checks that and Contract A, then removes only the empty Voice Identity folder (DL-151 SS2.4, #209). Unrelated files are never deleted. Connected Storage is not changed; it unlocks once this is verified (DL-211). |
| H | On any failure Voice Identity stays on, nothing is claimed, the Repairs issue `voice_identity_disable_failed` explains it, and the same turn-off is retried (idempotent). One turn-off at a time (`removal_in_progress`). Connected Storage stays locked until the retry succeeds. |
| I | Section "Voice Evidence"; switch "Enable Core access (Voice Identity)"; the existing biometric deletion warning and unchecked acknowledgment checkbox, "Turn off Voice Identity" (strings.json). |
| J | `test_connected_storage_lock.py`, `test_voice_identity.py`, `test_contract_d.py`, `test_voice_identity_provisioning_paths.py`, `test_household_settings.py`; HA-DEV retest PASS and Owner accepted on Core 0.4.1 (DL-213, WP-18, #264). Automated-only limits: the turning-off, cleanup-incomplete and unknown-state lock blockers and the submit-time rejection (WP-18 O-3, O-4). |

## 4. Extended Explainability (planned section, not implemented)

Owner direction (DL-211): Core Explainability needs no setting. Extended Explainability is the
optional BehavesWell Explainability App: durable historical evidence in App-local SQLite on the
Home Assistant server (DL-137, DL-185, DEC-09), needing additional server storage and backup
capacity, and not Connected Storage. Its approved switch meaning is "Allow BehavesWell Core to use
Extended Explainability": Core access to the installed App, never installation or configuration,
inactive unless the App is installed, compatible and available. Core Explainability stays available
when the extension is off.

No control is offered (DL-211 implementation gate): the App does not exist yet (WP-30C, #235), and
Core Explainability is not built either (WP-30B, WP-32). The Integration Settings menu states that
both are planned and not available.

| Area | State | Missing decision |
|---|---|---|
| A | Resolved in principle (DL-185, DEC-09) | Not needed |
| B | Open | App identity, discovery and compatibility handshake (WP-30C, WP-76 / GAP-37) |
| C | Partly resolved (switch meaning above) | Prerequisites; how Core enablement interacts with the Mode B outbox |
| D | Partly resolved (App-local SQLite; Core outbox, foundation-contract.md) | Backup consistency (WP-30D, #236) |
| E | Open | Record retention and erasure (WP-30D; DL-136) |
| F | Open | What turning Core access off stops; outbox behaviour while off |
| G | Open | Whether App records are retained, deleted, archived or disconnected when Core access is turned off |
| H | Open | Partial failure, retry and Repairs for the outbox and the App |
| I | Open | Section text, warnings and acknowledgments |
| J | Open | Tests, HA-DEV runtime tests and acceptance |

Extended Explainability does not use Connected Storage, so it is not a storage dependency and never
enters the governed inventory unless a future approved contract changes that.

## 5. Other extensions and storage uses

- **Asset Intelligence documents** (approved, not built: CAP-062, WP-50; connected-storage.md). A
  Connected Storage use, listed in the Connected Storage text as "approved, not available yet". Open:
  whether it is an extension section or a Core capability, its enablement state, its lock state and
  its storage-change behaviour (retained, disconnected or moved), its cleanup and recovery. It enters
  the governed inventory only with those decisions.
- **Extended Intelligence, Advanced Intelligence, Advanced Analytics and other approved BehavesWell
  Apps.** The menu accommodates further extension sections; none is implemented, no lifecycle rule
  is assumed for them, and no switch appears before their contracts are approved (DL-211).
