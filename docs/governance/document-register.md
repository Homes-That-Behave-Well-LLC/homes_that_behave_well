# Document Register

> **Document status: Canonical governance.**
> Lifecycle rules: [document-lifecycle.md](document-lifecycle.md).
> Authority: [authority-order.md](authority-order.md).

---

## Purpose

**Every Markdown file in the HTBW repository is classified here. No file is unclassified.**

Dispositions: **New** · **Keep** · **Revise** · **Supersede** · **Merge** · **Archive**.
**No file is deleted by the refoundation.**

---

## 1. Root

| File | Status | Disposition | Canonical replacement |
|---|---|---|---|
| `README.md` | Canonical | **Revise** — rewritten on the seven-responsibility framework | — |
| `SECURITY.md` | Operational | **New** (2026-11-08) — vulnerability reporting and sensitive-data rules for the shipped Integration and App. **Creates no authority** | — |
| `CONTRIBUTING.md` | Operational | **New** (2026-11-08) — contribution and validation process. **Creates no authority** | — |
| `AGENTS.md` | Operational | **New** (2026-12-07) — shared instructions for AI engineering agents; references the governance documents rather than restating them. **Creates no architecture authority.** **Revised 2026-12-16** (DL-180): holds the authoritative text of the Owner-approved Request Classification and Release Assignment Policy (*Governing engineering objective*, *Request Classification Gate*) and a Classification line in the checkpoint format. **Revised 2026-12-16** (DL-182): holds the *Requirement Traceability Gate*; the intake record and checkpoint format gain requirement IDs | — |
| `CLAUDE.md` | Operational | **New** (2026-12-07) — Claude Code entry point; imports `AGENTS.md` and adds nothing of its own. **Creates no authority** | — |
| `.github/copilot-instructions.md` | Operational | **New** (2026-12-07) — GitHub Copilot entry point for surfaces that do not read `AGENTS.md`; points to `AGENTS.md` and adds nothing of its own. **Creates no authority.** **Revised 2026-12-16** (DL-180): points to the Request Classification Gate in `AGENTS.md` | — |

---

## 2. `docs/architecture/` — canonical

| File | Status | Disposition |
|---|---|---|
| `north-star.md` | Canonical (constitutional) | New |
| `principles.md` | Canonical (constitutional) | New |
| `framework.md` | Canonical (constitutional) | New |
| `dependency-view.md` | Canonical | New |
| `runtime-sequence.md` | Canonical | New |
| `greenfield-mandate.md` | Canonical | New |
| `home-assistant-boundary.md` | Canonical | New |
| `connected-storage.md` | Canonical | New. **Extended** (this review) with an explicit statement that this document *is* the canonical External Storage Contract, and an Asset Intelligence/Adoption reconciliation verified directly against the standalone product's own `document_storage.py` source (stable-`asset_id`-keyed folders, opaque per-document identifiers — already matching this document's governed-namespace rule, independently) |
| `behavioral-governance.md` | Canonical | New |
| `explainability.md` | Canonical | New |
| `failure-and-degradation.md` | Canonical | New |
| `privacy.md` | Canonical | New |
| `adr-htbw-core-refoundation.md` | Canonical ADR | New |
| `adr-identity-replaces-voice-identity-boundary.md` | Canonical ADR | New |
| `adr-truth-as-fact-engine.md` | Canonical ADR | New |
| `adr-room-configuration-ownership.md` | Canonical ADR | New |
| `adr-home-assistant-first-and-connected-storage.md` | Canonical ADR | New |
| `adr-historical-explainability-and-historical-truth.md` | Canonical ADR | New |
| `adr-temporal-record-model.md` | Canonical ADR | New |
| `adr-resident-communication-and-delivery-separation.md` | Canonical ADR | New |
| `adr-wyoming-compatible-voice-evidence-runtime.md` | Canonical ADR | **New** — Accepted 2026-08-25 as **DL-50** |
| `adr-governed-historical-retrieval-and-access.md` | Canonical ADR | **New** — Accepted 2026-11-04 as **DL-130** (Issue #81, OD-35) |
| `adr-product-disposition-and-legacy-adoption.md` | Canonical ADR | **New** — Accepted 2026-08-26 as **DL-51** and **DL-52**. Closes **OD-82**, opens **OD-85**, and amends the non-negotiable constraint in `authority-order.md` |
| `adr-household-knowledge-provider-governance.md` | Canonical ADR | **Accepted 2026-11-05** as **DL-81** (Issue #188, formal acceptance review PASS). Architecture-only; no V1 implementation authorized. Raised by the 2026-10 AI, Natural Interaction, and Household Knowledge Architecture Review (#188); acceptance completed alongside the Home Steward Product/Domain Definition review (#206) |
| `adr-generated-behavior-authoring-governance.md` | Canonical ADR | **Accepted 2026-11-06** as **DL-83** (Issue #188, formal acceptance review PASS). Governance lifecycle boundary only; no implementation authorized. Raised by the 2026-10 AI, Natural Interaction, and Household Knowledge Architecture Review (#188) |
| `adr-home-identity-and-home-intelligence-governance.md` | Canonical ADR | **Accepted 2026-10-14** as **DL-84**, **DL-85**, and **DL-86** (Issue #191, formal acceptance review PASS). Acceptance propagated to this register 2026-10-27 during the OD-67/#132 remediation (bookkeeping gap only, no re-review). Governance-only; no implementation, discovery mechanism, or technology stack authorized. Opened **OD-90**; **OD-90 and OD-77 are both now closed** (DL-115, 2026-11-02; DL-139, 2026-11-05), each independently selecting Foundation. Raised by the 2026-10 Home Identity and Home Intelligence Architecture Review (#191, closed) |
| `adr-stable-endpoint-identity-and-network-boundary-independence.md` | Canonical ADR | **Accepted 2026-10-27** as **DL-87**, **DL-88**, and **DL-89** (Issue #195, formal acceptance review PASS). Governance-only; no VLAN/firewall/DHCP/DNS/mDNS/wireless/switch/UniFi management or runtime endpoint-resolution implementation authorized even if later accepted. No OD identifier allocated. Raised by the 2026-10 Reference Home Network Segmentation and Stable Endpoint Identity Architecture Review (#195, closed) |
| `adr-decoupled-voice-interaction-capability-architecture.md` | Canonical ADR | **Accepted 2026-10-26** as **DL-90** and **DL-91** (Issue #198, formal acceptance review PASS). Governance-only; authorizes no implementation, vendor, STT/TTS engine, or technology stack. No OD identifier allocated. Refines (does not reopen) the still-pending **DL-88**'s `audio_output` term to `spoken_response_output`. Raised by the 2026-10 Decoupled Voice Interaction Capability Architecture Review (#198, closed) |
| `foundation-room-interaction-roles-specification.md` | Active — subordinate | **Owner-Accepted** (original material) — Implementation-readiness schema/contract specification operationalizing **DL-90**/**DL-91** for the Foundation Room Interaction Roles workstream. Owner Acceptance Review PASS (2026-10-26, Issue #199, closed) after remediating one data-model cardinality issue (commit `7096a38`). **Extended 2026-10-27 by Issue #196** to generalize the model to DL-88's `interface`/`physical_remote` roles and to resolve DL-87's implementation mechanics for this workstream (§18); **the #196 extension's own Owner Acceptance Review PASS (2026-10-27, Issue #196, closed), no remediation required.** Neither acceptance reopens the other, nor DL-87, DL-88, DL-90, or DL-91. Specification only; authorizes no executable implementation, pending an authorized HTBW Core implementation surface per the greenfield mandate |
| `performance-aware-voice-processing-specification.md` | Active — subordinate | **New** — Implementation-readiness specification operationalizing **DL-91** for the Performance-Aware Voice Processing workstream (processing stages, processing classes, routing/escalation evidence contract, provider independence, Voice Identity/Continuity/Operational Trust/Truth/Concierge boundaries, privacy, degradation, performance metrics, observability, Home Intelligence escalation). **Owner Acceptance Review PASS (2026-10-26, Issue #200); closed as accepted 2026-12-01.** *(Originally "Pending owner acceptance review (Issue #200, open — AWAITING OWNER ACCEPTANCE REVIEW)".)* Specification only; authorizes no executable implementation, pending an authorized HTBW Core implementation surface per the greenfield mandate |
| `htbw-framework-aligned-ux-and-information-architecture.md` | Active — subordinate | **New** — Documentation/UI-architecture direction only. Reconciles with the already-accepted Foundation/Truth/Stewardship/Continuity asset-responsibility split (`../models/asset.md`) and with **DL-51**/**DL-52**; corrects "migration"/"retirement" terminology to **Adoption**. Explicitly does not resolve **OD-85** (#172), **OD-81** (#159), or **OD-20** (#110); allocates no Decision Ledger entry. **Extended** (this review, "HTBW Experience & UI Architecture Standard" pass) with: subject-first primary navigation (People/Places/Assets) clarifying, not reopening, the existing BWF-navigation-model section; breadcrumbs/cross-Framework discoverability; Framework-as-education with an ownership/location/custody worked example; confirmation that `connected-storage.md` is the canonical External Storage Contract; HTBW Settings; Native First governing principle; Framework iconography requirement (flagged as not yet satisfied — follow-on design work); household-aware language/progressive disclosure; readiness/health/dependency-state model. No new Decision Ledger entry; no topic required category D (new architecture decision) |
| `behaveswell-visual-identity-and-iconography.md` | Active — subordinate | **New 2026-12-08** (Issue #202 governance recovery; Owner direction). The working design specification for #202, which owns the governed Visual Canon (`../governance/document-lifecycle.md`, *Visual artifacts*). It records the Owner-supplied design handoff from the earlier Copilot design work, with an explicit decision state for each element (Governed / Selected / Concept approved / Prototype / Validated / Owner accepted). It consumes DL-153 and DL-154 unchanged and accepts no visual asset |
| `adr-governed-record-persistence-mechanism.md` | Canonical ADR | **Accepted 2026-10-27** as **DL-92** (Issue #76, formal acceptance review PASS, following bounded reference/terminology corrections). Resolves **OD-01**'s persistence-mechanism residual, closing **OD-01** (DL-31, DL-92): Storage helper is the default mechanism for Current Projection, Change Record, and Snapshot; Connected Storage participates only as the already-accepted **DL-42** External History Retention extension (Change Records only, never Current Projections); distinguishes config-entry removal from governed-record deletion authority; restates no-second-Recorder (**DL-46**); defers **OD-05**, **OD-26**, **OD-29**, **OD-36**, **OD-37**, **OD-38**, **OD-39**, **OD-42**, **OD-49**, **OD-64**. Raised by the Issue #76 governed-record persistence review (#76, closed) |
| `adr-reasoning-provider-strategy.md` | Canonical ADR | **Accepted 2026-10-27** as **DL-93** (Issue #132, formal acceptance review PASS, following bounded stale-reference corrections). Resolves **OD-67**: permits local/self-hosted, household-approved cloud, or no Reasoning provider (none selected); distinguishes Reasoning, Home Intelligence (accepted **DL-86**, #191, an optional deployment/hosting boundary), and Home Steward (**accepted DL-131**, Issue #206); every evaluation resolves to an **effective Person** (resolved household Person, otherwise the designated Guest fallback Person Extension — **DL-71** — otherwise the **DL-33** unidentified-person policy; no Room involvement); defines Integration/Person configuration scopes only, with no runtime discovery; two independent Person capability gates (Allow General Questions, Allow Home Steward); configured provider fallback (Person → Integration-default → unavailable); permitted/prohibited purposes ("Reasoning may reason, never govern"); a factual-integrity response-quality profile; data minimization under Operational Trust; Explainability reusing the existing Decision Trace structure. Defers **OD-77**, **OD-07**, **OD-65**, **OD-66**, **OD-04**. Raised by the Issue #132 Reasoning Provider Strategy review (#132, closed) |
| `adr-home-steward-product-boundary.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-131** (Issue #206, Governance Review, formal acceptance review PASS). Defines Home Steward as HTBW's locally governed AI knowledge-assistant product/domain, consuming **DL-81**, optionally hostable within **DL-86**, optionally configurable as a **DL-93** Reasoning Provider without altering DL-93's Person-only resolution order. Raised by the Home Steward Product/Domain Definition and Boundary review (#206, closed) |
| `adr-preservation-hold-governance.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-132** (Issue #85, formal acceptance review PASS). Resolves **OD-39** in full except deletion-versus-preservation precedence, explicitly deferred to **OD-36**: placement/review/release authority (**DL-71**, **DL-109**), Governance-class identity/confirmation (**DL-76**), scope, no invented numeric duration default (restating **DL-97**), missed-review fail-safe behaviour, release-does-not-erase-history, hold-existence-as-governed-information, storage-boundary enforcement, and the honest native-HA-Recorder limitation. Raised by the Preservation Hold Governance review (#85, closed) |
| `adr-deletion-versus-preservation-reconciliation.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-133** (Issue #82, formal acceptance review PASS). Resolves **OD-36** in full: a deletion/preservation collision becomes a governed conflict (no blind universal winner); a fourth, independently configured Conflict-Resolution Authority (**DL-71**, **DL-109**, **DL-76**); lowest-practical-granularity resolution; a required minimization sequence (generalising **DL-56**); restricted use of conflict-preserved payload (restating **DL-93**); pending-deletion reuse of **DL-45**; a late-Hold anti-abuse rule; honest Tombstone and native-HA-Recorder-limitation behaviour; **DL-110**'s adoption governing-parent resolution consumed unchanged. Raised by the Deletion Versus Preservation Reconciliation review (#82, closed) |
| `adr-incident-and-case-object-model.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-134** (Issue #87, formal acceptance review PASS). Resolves **OD-41** in full: an Incident is a bounded, governed event scope, never a persisted object, Case, artifact, **DL-45** Governing Parent, durable actor profile, or store; no owning responsibility; constructed, never created, when a governed operation requires a bounded event context; no lifecycle; no **DL-47** retention of its own; shared scope reused across Historical Reconstruction/Preservation Hold/Evidence Package without a shared container; **DL-35** Unknown Actor Reference boundary fully preserved; Episode 9's next-evidence guidance resolved without a new Evidence responsibility. Raised by the Incident and Case Object Model review (#87, closed) |
| `adr-evidence-package-governance.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-135** (Issue #86, formal acceptance review PASS). Resolves **OD-40** in full: projection-by-default, materialization requires an explicit separately-authorized request (never automatic); Evidence Package distinguished from **OD-09** comprehensive export; curated/bounded content with honest gap/withheld/redaction markers (reusing **DL-134**'s next-evidence states); Governing Parent via **DL-105**'s anchor-ownership rule (Home fallback), never the Incident (**DL-134**); restricted-use survival from **DL-133**; Integrity Manifest explicitly not forensic/legal/chain-of-custody sufficient; authority mapped onto existing **DL-76** Action-Risk Classes (Assembly=Disclosure, Materialization=Disclosure/Authenticated-override, External export=Governance) via the already-accepted Capability-Default → HTBW-Default → Household-Override tiering; Connected Storage/native-HA-Recorder limits restated unchanged. Raised by the Evidence Package Governance review (#86, closed) |
| `adr-data-portability-and-erasure-mechanics.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-136** (Issue #78, formal acceptance review PASS). Resolves **OD-09** in full: Portability Export distinguished from Evidence Package (**DL-135**); on-demand governed projection, no permanent Portability Store; **Transient Export Artifact** materialized only by explicit separate authorization, household-configured short lifetime reusing **DL-122**'s preset/override shape, Governing Parent via **DL-105**'s anchor-ownership rule; mandatory Completeness Manifest; machine-readable representation required; **Temporal Portability Contract** extends **DL-30**'s verified native UTC/IANA-timezone evidence to the export surface (canonical UTC instant, event-time-rule local representation, IANA identifier, DST-safe, precision reusing **DL-129**'s observed/derived/inferred/estimated/unknown vocabulary); Portability authority reuses **DL-34**/**DL-71**/**DL-76**/**DL-135** (Assembly=Disclosure, Materialization=Disclosure/Authenticated-override, External transport=Governance); Erasure remains fully distributed, orchestrated-request authority Governance-class by analogy to **DL-132**/**DL-133**; **DL-133** governs every retention-floor/Hold collision unchanged; **DL-56**/**DL-45** consumed unchanged; **OD-05**/**OD-49** remain open for numeric values only, reusing **DL-47**'s mechanics-versus-values precedent. Raised by the Data Portability and Erasure Mechanics review (#78, closed) |
| `adr-explainability-persistence-and-retention.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-137** (Issue #77, formal acceptance review PASS; amended 2026-11-05, same day, by targeted Owner clarification). Resolves **OD-05** in full: Decision Trace (process) distinguished from **Explainability Record** (persisted result) by persistence ownership only, never a global rename, not reopening **DL-15**/**DL-24**/**DL-27**/**DL-46**/**DL-129**; two canonical origins `outcome_generated`/`on_demand_decision_trace`, every on-demand invocation producing a new record, never deduplicated/backdated, formalizing **DL-129**'s own diagnostic-explanation clause as first-class under **DL-15**; **SQLite established as the default Explainability persistence technology** (Home Assistant Recorder precedent), a distinct database never written into the HA Recorder, narrowly reconciling **DL-129**'s "JSON-backed" descriptive detail via **DL-92**'s own encoding-is-implementation-mapping non-goal without reopening DL-129's authoritative-location/write-time-assembly/Room-normalization/storage-outage holdings; Connected Storage/Backup-growth boundary stated explicitly; **retention is governed entirely by the household-configured Explainability retention policy** (**DL-122** pattern) **— HTBW imposes no independent numeric architectural floor or ceiling, and DL-76's Action-Risk Classes classify action consequence only, never Explainability retention duration**; consent-lifecycle interaction restated from **DL-47**'s structural-floor separation; expiry requires a Tombstone, no indefinite shadow summary; one new follow-on governed issue created (HTBW Structured Data Persistence Placement Review), not executed. Raised by the Decision Trace Retention Floor and Ceiling review (#77, closed) |
| `adr-communication-retention-governance.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-138** (Issue #118, formal acceptance review PASS). Resolves **OD-49** in full: Communication Content (substance conveyed, Minimal rendering projection anchor) and Communication Metadata (every other already-required field) classified separately; referenced source material never automatically Content; two independent, household-configured retention policies (**DL-122** preset/override shape) with **no independent architectural floor or ceiling**, applying the corrected **DL-137** philosophy; **DL-78** Category and **DL-77** Urgency never automatically dictate retention duration, optional per-Category override supported, never required; ordinary/on-demand Explainability reference never extends or resets Communication retention (**DL-47** holding rule minimizes first, **DL-132**/amended **DL-137** consumed unchanged); consent/erasure/Tombstone consume **DL-56**/**DL-133**/**DL-136** unchanged, Metadata not automatically exempt; persistence-technology placement routed to **#207** (unexecuted); **DL-136** Completeness Manifest reports Content/Metadata independently; also corrects stale pre-amendment-DL-137 dependency evidence previously posted on #118. Raised by the Communication Retention review (#118, closed) |
| `adr-person-to-external-resource-association-ownership.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-139** (Issue #148, formal acceptance review PASS, following one bounded grounding correction resolved during this review itself). Resolves **OD-77** in full: Foundation owns the Person-scoped **External-Resource Association** assignment (**DL-85**), mirroring **DL-115**'s Home-scoped assignment; Options B–E (Identity, Continuity, Operational Trust, Concierge) rejected; internal Person-device associations (BLE, phone, watch) confirmed as Identity's (**DL-32**) and Continuity's, not Foundation precedent — the grounding correction identified and resolved in this review; requester-governed "my" resolution, never Room occupancy; Unknown Person/Guest inherit nothing (**DL-33**); shared resources are not automatic conflicts; reasoning-provider profile associations Foundation-owned where **DL-93**/**DL-131** support a Person-specific reference, DL-93's resolution order unchanged; no independent retention floor/ceiling (corrected **DL-137** philosophy); erasure (**DL-136**) distinguishes the association from the referenced resource; `continuity-use-cases.md` Use Case 6 changes U → A. Raised by the Person-to-External-Resource Association Ownership review (#148, closed) |
| `adr-explainability-presentation-and-assist-interaction-path.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-140** (Issue #80, formal acceptance review PASS). Resolves **OD-30** in full: Terminology corrected (Decision Trace / Explainability Record / **Explainability Projection**, consuming **DL-137** unchanged); **Assist named the canonical household-facing Explainability interaction path**, extending **DL-130** without reopening it; Companion App (**DL-113**), dashboard/kiosk (**DL-88**), and voice (**DL-90**) named as Assist endpoints, never independent capabilities; endpoint contributes context, never authority (five explicit non-equations); Access/Disclosure/Presentation reused as three separable considerations via existing recorded-outcome fields, no new field created; per-request/per-audience/per-endpoint projection at read time (Option A + Option C's gating discipline); Option B (two persisted renderings) and any administrator bypass rejected outright; partial-authority honesty, affected-guest, and Unknown Person (**DL-33**) presentation behavior defined; actor reconstruction remains excluded (**DL-35**/**DL-130** unchanged); passive dashboard cards and direct database access not authorized. Raised by the Explainability Presentation review (#80, closed) |
| `adr-household-inbox-projection-semantics.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-141** (Issue #116, formal acceptance review PASS, closed as part of the **Assist Interaction Governance Sweep** under Epic #147). Resolves **OD-47** in full: Communications-only scope (Option A, obligations remain **DL-117**'s own projection); request-centric refresh, no cache/store (Option C rejected); **accessed through Assist** (**DL-140**), scoped per requester, never per-Room/per-household; viewing not automatic acknowledgement but may constitute a Presentation event (**DL-95**/**DL-96**); filtered items receive Indication/Challenge/omission reusing **DL-94**'s three forms unchanged; the Inbox is not itself a Delivery Surface (**DL-53** not reopened); a broad Assist question may compose the Inbox and obligation projections without merging models. Raised by the Household Inbox Projection Semantics review (#116, closed) |
| `adr-communication-object-persistence.md` | Canonical ADR | **New, Accepted 2026-11-05** as **DL-142** (Issue #112, formal acceptance review PASS). Resolves **OD-42** in full: Communication is the authoritative governed record (**DL-28** unchanged); durability follows lifecycle — a Communication whose lifecycle extends beyond the creating transaction must be durably committed first, neither an always-persist-immediately nor a never-persist-until-resolved rule; persisted Content/Metadata consume **DL-138**'s classification unchanged, no duplicate field invented; source material referenced, never copied (**P30**); persistence mechanism consumes **DL-92** directly, no Communication-specific exception, Connected Storage available only as the already-accepted **DL-42** extension; **#207 not preempted**, exactly as **DL-137** independently settled Explainability's placement; native Home Assistant representation remains a **DL-31** projection, never authority; Home Assistant Notifications are the default HA-native delivery mechanism (**P21**); full delivery-mechanism matrix recorded (Companion App/mobile push, HA frontend/web, dashboard/kiosk, spoken Room announcement, email, SMS, other Notify targets, Assist/**DL-141** Household Inbox retrieval); dismissal ≠ acknowledgement, native notify "sent" ≠ delivery truth, native correlation identifiers never become Record Identity (**DL-104**); Recorder and `todo` restated as not Communication persistence (**DL-114**); Household Inbox restart behavior restated (no Inbox-specific state to lose, **DL-141** unchanged); external-copy boundary restated (**DL-136**). Raised by the Communication Persistence review (#112, closed) |
| `adr-vocabulary-change-and-withdrawal-consequences.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-143** (Issue #174, formal acceptance review PASS). Resolves **OD-86** in full: a governed vocabulary change, retargeting, or withdrawal takes effect immediately, with term change/replacement, retargeting, and withdrawal defined as three distinct outcomes; no implicit alias, compatibility alias, deprecation window, transition window, or grace period exists unless the household explicitly configures both terms as current vocabulary; current resolution never searches history as a fallback, reusing the already-accepted `not_configured_here`/**Not understood** response unchanged, with `broken_mapping` kept distinct from withdrawal; historical vocabulary evidence is recognized for Explainability, provenance, and historical reconstruction only (consuming amended **DL-137**'s on-demand origin and Historical/Effective Scope, and **P30** Version Identity), never reactivating a term for current execution; household-authored automations, scripts, and scenes are never automatically rewritten, wrapped, renamed, or migrated (restating `why-did-this-happen.md` Scenario 17); retained governed references remain version-accurate and never become a current-execution fallback (**DL-27**/**DL-45**); no new Continuity scope is created, distinguishing a semantic-target-preserved value from a broken-vocabulary-dependency value; the wake-word sub-question is closed conservatively, preserving Issue #146 item 11's "HTBW builds nothing" conclusion unchanged; no write-back to native Home Assistant aliases is reopened and the seed-once lifecycle is unchanged; **OD-13**/**OD-59**/**OD-63**/**OD-64** are not reopened or absorbed. Raised by the Vocabulary Change and Term-Withdrawal Consequences review (#174, closed) |
| `adr-voiceprint-gallery-structure-under-channel-diversity.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-144** (Issue #168, formal acceptance review PASS). Resolves **OD-83** in full: Alternative D selected at the governance level — each Person has exactly one governed Voiceprint Identity Profile, never per Room/microphone/satellite/phone; channel diversity is evidence provenance/quality context (**DL-38 F3**), never Person identity or authorization; voice contributes at most one evidence contribution per correlation family regardless of channel diversity (**DL-38 F2**); one governed voiceprint does not mandate one physical embedding or a specific aggregation algorithm, remaining implementation mapping beneath the governed artifact; runtime comparison never selects a channel-specific profile, known or unknown channel alike; **DL-32**/**DL-43** apply to the single governed Voiceprint unchanged; Identity identifies the Person, Operational Trust authorizes (restated); voiceprint comparison is scoped to voice-assistant-endpoint interactions requiring speaker identity from voice evidence, never a redundant check atop an already-sufficiently-authenticated interaction; **DL-120**'s HA-Prod-local-only locality ceiling consumed unchanged; Explainability must not imply multiple confirmations; **OD-16** not reopened; Issue #163 (Phase 3) updated to consume this decision, not executed. Raised by the Voiceprint Gallery Structure Under Channel Diversity review (#168, closed) |
| `adr-voice-identity-enrollment-evidence-retention-and-regeneration.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-145** (Issue #208, formal acceptance review PASS). Resolves **OD-96** in full: Voice Identity enrollment recordings retained only under explicit household Integration policy (Option A — retain for regeneration, or Option B — delete after Voiceprint creation, chosen before enrollment and persisting across updates) and applicable Person consent (**DL-56**, a fully separate axis), for Voiceprint generation/regeneration only, excluding Home Steward/RAG/training/every other reuse; a **Voiceprint Compatibility Contract** (not a bare encoder-version string) determines validity before comparison; any Voiceprint-invalidating release is a **Breaking Identity Update** requiring a documented **compelling reason** under an architectural-stability preference; pre-migration per-Person classification (auto-regeneration-possible / manual-re-enrollment-required / unaffected); safe migration ordering preserves **DL-144** throughout (no dual-authority window, no premature destruction of still-valid Voiceprints); administrator acknowledgement explicitly distinct from Person biometric consent; governed Communications (**DL-142**) only where manual re-enrollment is actually required; backup/erasure addressed honestly (**DL-136**); the new retained-recording artifact class satisfies `connected-storage.md`'s existing 19-point artifact-declaration checklist; **#207**'s physical placement and **OD-93**'s surface placement are identified as related, neither decided here. Raised by the Voice Identity Enrollment Evidence Retention review (#208, closed) |
| `adr-identity-artifact-invalidation-as-a-governed-household-event.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-146** (Issue #175, formal acceptance review PASS). Resolves **OD-87** in full: applies only to Persons **DL-145** classifies manual-re-enrollment-required, correcting the issue's own superseded "every enrolled Person must enrol again" premise; Voiceprint unavailability is a **DL-41** capability outcome only, never identity/trust/permission failure; other Identity evidence and an authenticated Companion App session remain independently usable, requiring no redundant Voiceprint verification; transcription stays ungated (**DL-50**); Person-varying outcomes still require sufficient current Identity, with generic behaviour continuing per existing capability authorization; the household-facing cause remains distinguishable from ordinary `unknown` (**P15**) while an unidentified speaker is never told another Person's migration status; a governed Communication (**DL-142**, Category System) is required, originated by Identity and delivered by Concierge, with bounded reminder behaviour and no second messaging system; existing Voice Identity consent survives into re-enrollment where scope/purpose are unchanged (**DL-56**), reconfirmed only where genuinely required; manual re-enrollment reuses the existing enrollment process with **DL-144**'s one-Voiceprint invariant preserved throughout, never restoring the old incompatible Voiceprint; per-Person completion requires a validated replacement Voiceprint or another accepted terminal disposition, never Communication acknowledgement alone; partial household completion is normal; household completion requires every affected Person to reach a terminal disposition, reusing **DL-52**'s household-scale act pattern; responsibility boundaries are named (Identity, Concierge, Operational Trust, the Voice Identity runtime); remains separate from adoption (**OD-85**/**DL-110**), with **OD-93** retaining interaction-surface placement, not decided here. Raised by the Identity Artifact Invalidation review (#175, closed) |
| `adr-multi-speaker-evidence-and-speaker-plurality.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-147** (Issue #169, formal acceptance review PASS). Resolves **OD-84** in full: Alternative B accepted — a voice capture may yield zero, one, or multiple Voice Identity evidence records, one per supportably distinguished **speech region** (the existing **DL-50**/§13 term, reused unchanged, no new governed record class created); capture, speech region, and evidence record kept as three distinct concepts; `ambiguous` unchanged and retains its exact **DL-38 F8** one-speech-region meaning, never plurality; an unresolved second speaker uses existing **DL-33** semantics, never a synthetic Person; multiple resolved speakers represented as independently qualified records, never merged or treated as mutual corroboration; **DL-38 F2** restated explicitly — multiple regions never multiply confirmation for the same Person within one correlation family; multiple microphones/channels never imply plurality (**DL-144** unchanged); common-capture correlation/provenance retained across sibling records; supportably separable overlap yields multiple records, unsupportable overlap is never fabricated into plurality or misreported as `ambiguous`; no numeric threshold, margin, or speaker-count cap decided (**OD-16** not reopened); Alternatives A/C/D rejected as the canonical model with reasoning stated; speaker plurality never establishes audience composition (**DL-34** unchanged); Explainability distinctions defined; **#164**/Phase 4 and **#166**/Phase 6 receive dependency evidence, neither executed; confidently-wrong-attribution correction (Episode 10) excluded from scope, **#173** classified as evidence only. Raised by the Multi-Speaker Evidence and Speaker Plurality review (#169, closed) |
| `adr-contextual-governed-acceptance-placement.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-148** (Issue #203, formal acceptance review PASS). Resolves **OD-93** in full: a governed acceptance is presented at the authoritative surface for the object/Person/capability/Integration/lifecycle event being accepted; shared **DL-109** acceptance-record shape (actor, scope, authority, granted/effective time, version) never implies a shared user-interface destination; no centralized Household Acceptances page, inbox, approval center, consent dashboard, pending-acceptance queue, or Acceptance/Consent/Approval responsibility is created; Person-specific acceptance (Voice Identity participation/enrollment, Person-scoped Operational Trust capability settings) placed with Person/capability configuration; household/Integration-scoped policy (**DL-145** Voice Identity Encoder Migration Policy Option A/B) placed with HTBW Integration configuration/options; **DL-145** Breaking Identity Update administrator acknowledgement placed at the update/migration lifecycle event; **DL-146** manual-re-enrollment action reached via its own governed Communication (**DL-142**, Category System) leading to Person/Voice Identity configuration, Communication delivery never itself acceptance authority; **DL-110** legacy-adoption offer/review placed in the adoptable artifact's own management context, Skip first-class and reofferable there; **DL-109** commissioning acceptance placed in the capability's own commissioning/configuration context; Room-owned choices remain in Room Configuration; the owning capability/lifecycle detects when acceptance is required, exact trigger mechanics left as implementation mapping; skipped/deferred choices revisited from the same contextual surface without nagging; ordinary HTBW startup/operation never gated merely because a contextual acceptance remains pending, extending **DL-51**'s "must never require Asset Intelligence" to every acceptance placed here; a specific protected action/capability may still require its own **DL-76** authorization unchanged; minimum generic review content defined without prescribing wording or layout, content itself always supplied by the owning decision; Concierge may orchestrate/present but owns none of the underlying acceptance, consent, or authorization; Operational Trust remains the sole authorization authority, no new confirmation tier; a future aggregated-attention UX remains possible only as a projection over existing authoritative state, not decided or implemented here; an eight-row acceptance-placement matrix completed; Home Assistant First preserved (Options Flow, Person/capability management surfaces, update/reconfigure interactions, and Repairs reserved for defects, never acceptance) with the right native pattern matched to the right responsibility. Raised by the HTBW Onboarding and Household Acceptance Interaction Surface review (#203, closed) |
| `adr-htbw-first-provisioning-through-supported-native-hand-off.md` | Canonical ADR | **New, Accepted 2026-11-06, amended 2026-11-06 same day** as **DL-149** (Issue #192, formal acceptance review PASS; amended following Owner-directed remediation, see below). Resolves **OD-91** in full: a complete frontend-to-backend trace, directly against current `home-assistant/frontend` and `home-assistant/core` source, establishes that `config/area_registry/create`, `config/floor_registry/create`, and `person/create` are each registered on Home Assistant's general-purpose, admin-gated WebSocket API with no origin restriction — documented as "the main API...used for nearly everything" — and are reachable directly from a **custom panel** (which receives the same `hass`/`hass.callWS` access as Home Assistant's own frontend), reaching **Tier 1**; calling the underlying registry/storage-collection methods directly from backend Python (Config Flow/Options Flow) remains `VERIFIED_UNSUPPORTED`/`VERIFIED_UNSUPPORTED FOR THIRD-PARTY USE` and forbidden, unchanged from the original finding; **Tier 2 — supported hand-off via Home Assistant's own "My Home Assistant" deep-linking service** (`areas`/`people` redirects) remains correct wherever HTBW's provisioning step is instead a Config Flow/Options Flow; `person/create`'s `user_id` field is optional, so HTBW creates Person-only, never requesting or managing login credentials, regardless of tier; a bounded **Pending Area Link**/**Pending Person Link**, reassessed to a narrower failure-recovery-only scope for Tier 1 and unchanged full scope for Tier 2, accepted only as part of an active creation/hand-off — never a freestanding unassigned-Room feature or second native-object store; `suggested_area`'s scope confirmed bounded to device-registration-time hints only, no equivalent Person/Floor mechanism exists; resume/disambiguation defined reusing existing Record Identity/stable-identifier and broken-reference/reconciliation rules, never silent guessing or silent recreation; no private/unsupported Home Assistant API ever invoked under either tier (**DL-30**); Person extension ownership unchanged; Home Assistant Area, Physical Room, Room Configuration, and Merged Room preserved as four distinct, never-collapsed concepts. Raised by the HTBW-First Area, Floor, and Person Provisioning review (#192, closed) |
| `adr-managed-label-projection-mechanism.md` | Canonical ADR | **New, Accepted 2026-11-06** as **DL-150** (Issue #141, formal acceptance review PASS). Resolves **OD-68** in full: Option A accepted — namespaced reserved labels (`HTBW · Asset Type · <Display Name>`) identified by a stable internal HTBW taxonomy key plus a stable Home Assistant `label_id`, direction of authority Foundation Asset Type → HTBW managed projection logic → Home Assistant Label, never the reverse; a label-name match alone never proves HTBW ownership; idempotent four-case seeding/reconciliation (resolve-and-reconcile, drift-recreate-safely, create-and-capture, collision-never-adopt); Asset Type reconciliation never clears/rebuilds the full label set, operating only on the proven HTBW-managed Asset Type subset; rename uses the verified `async_update` API, never delete-and-recreate; explicit taxonomy versioning distinct from Asset Type's own identity, with conservative retirement (no auto-delete, no silent reclamation); **a projected Label is never read back as Asset Type, Significance, Trust, or behavioral policy** — formally rejecting the **#155** legacy Asset Intelligence finding that label strings drove debounce/alerting policy directly, with class-level defaults re-homed to the authoritative Asset Type and `sensitivity:high`-shaped keys confirmed routed to the already-closed **OD-21/DL-75**; transient drift self-heals silently, standing administrator-correctable defects use **DL-65** Repairs, applying its own already-stated label/Asset-Type-divergence example rather than inventing a new eligibility rule; platform capability (**DL-30**) discharged by Issue #146 for Label-registry CRUD/read/update/events and Device-registry assignment — the only assignable target this mechanism requires, since an Asset's native backing is a Device; **OD-69/DL-61** and **DL-114** each consumed unchanged, neither reopened nor absorbed. Raised by OD-68 (#141, closed) |
| `adr-htbw-persistence-placement-and-external-storage-lifecycle.md` | Canonical ADR | **New, Accepted 2026-11-09** as **DL-151** (Issue #207, formal acceptance review PASS). Completes the repository-wide persistence classification **DL-137 §17** identified as a necessary follow-on: an eight-step persistence decision tree; a full data-class classification matrix; a formally accepted External Storage Capability Lifecycle (single household connection, just-in-time capability-driven provisioning, newly accepted capability-level deprovisioning with destructive-consequence disclosure and confirmation, legacy-sibling coexistence, household-owned backup/recovery authority, Share-usage-by-default placement); Voice Identity's exact physical-placement resolution (canonical Connected Storage root, never App `/data`, closing **#209**'s own remaining item); Asset Intelligence coexistence/migration-destination compatibility with **#155**'s own algorithm; Explainability (**DL-137**) confirmed and reconciled with the new lifecycle model; Home Steward's own future indexes/embeddings explicitly left undecided. Reopens no prior DL; implements no runtime code. Raised by the HTBW Structured Data Persistence Placement review (#207, closed) |
| `adr-behaveswell-framework-foundation-core-edition-and-context-identity.md` | Canonical ADR (constitutional) | **New, Accepted 2026-11-10** as **DL-153** (Issue #214, Owner decisions). The BehavesWell Framework is six stages (Truth, Identity, Operational Trust, Stewardship, Continuity, Concierge) over Layer 0 Foundation, forming a seven-layer BehavesWell Core stack; BehavesWell Core is the product and its current and only edition is BehavesWell Core, Home Assistant Edition; Homes That Behave Well is the residential context ecosystem; BehavesWell Extended Intelligence is the successor name of the DL-131 Home Steward product; backward-compatible public rename with every `htbw` technical identifier protected. No responsibility created, removed, or reassigned. Public stage wording routed to #215 |
| `adr-behaveswell-voice-evidence-product-identity.md` | Canonical ADR | **New, Accepted 2026-11-10** as **DL-154** (Issue #216, Owner decision). The public identity of the existing HTBW Voice Evidence product becomes BehavesWell Voice Evidence (the BehavesWell Voice Evidence App): one product renamed, environment-neutral, independent of BehavesWell Core, never Identity or Person resolution. Every technical and cryptographic identifier is unchanged; App 0.1.1 is metadata-only. Annotates DL-153's "App keeps the name" statement |
| `music-assistant-mcp-impact-assessment.md` | Active — subordinate | **New 2026-12-19** — RESEARCH output of the Owner directive "Music Assistant MCP Architectural Impact Assessment" (Music Assistant 2.11.1, Home Assistant 2026.12.2). Research outcome **ANSWERED**; the Owner's decision on it is **DL-183** (2026-12-19), recorded in the decision ledger, which this document evidences. **Creates no authority** of its own |

---

## 3. `docs/architecture/` — pre-refoundation

| File | Status | Disposition | Canonical replacement |
|---|---|---|---|
| `canonical-architecture.md` | Historical | **Supersede** | `north-star.md`, `framework.md`, `dependency-view.md`, `../governance/authority-order.md` |
| `system-flow.md` | Historical | Supersede | `runtime-sequence.md`, `dependency-view.md` |
| `concierge-runtime-architecture.md` | Historical | Supersede | `framework.md`, `../contracts/concierge-contract.md` |
| `context-before-intent.md` | Active — subordinate | Revise | Principle preserved in `runtime-sequence.md` |
| `identity-governance-reference.md` | Historical | Supersede | `../contracts/identity-contract.md` |
| `person-identity-and-enrollment-architecture.md` | Historical | Supersede | `../models/person-and-identity.md` |
| `voice-recognition-and-enrollment-architecture.md` | Historical | Supersede | `../models/person-and-identity.md` |
| `voice-profile-enrollment-architecture.md` | Historical | Supersede | `../models/person-and-identity.md` |
| `voice-profile-lifecycle-management.md` | Historical | Supersede | `../models/person-and-identity.md` |
| `voice-enrollment-lifecycle-and-state-machine.md` | Historical | Archive — enrollment-lifecycle evidence | `../models/person-and-identity.md` |
| `voice-enrollment-privacy-and-data-handling-policy.md` | Historical | Archive — privacy evidence | `privacy.md` |
| `voice-enrollment-storage-cleanup-and-retention-architecture.md` | Historical | Archive — retention evidence | `privacy.md`, `connected-storage.md` |
| `voice-identity-trust-and-data-residency-policy.md` | Historical | Archive — residency evidence | `privacy.md` |
| `voice-enrollment-modernization-roadmap.md` | Historical | Archive — planning record | — |
| `voice-enrollment-pr-boundary-plan.md` | Historical | Archive — planning record | — |
| `voice-enrollment-phase0-execution-package.md` | Historical | Archive — planning record | — |
| `voice-enrollment-phase0-issues-tracker.md` | Historical | Archive — planning record | — |
| `voice-identity-gold-gap-checklist.md` | Historical | Archive — quality record | — |
| `news-context-and-briefing-architecture.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `adr-voice-identity-platform-service.md` | Historical | **Supersede** | `adr-identity-replaces-voice-identity-boundary.md` |
| `adr-voice-profile-enrollment-architecture.md` | Historical | Supersede | `adr-identity-replaces-voice-identity-boundary.md` |
| `adr-voice-enrollment-phase0-complete.md` | Historical | Archive — completion record | — |
| `adr-room-vocabulary-governance.md` | Historical | Supersede | `adr-room-configuration-ownership.md` |
| `adr-occupancy-and-presence-governance.md` | Historical | Supersede | `adr-truth-as-fact-engine.md` |
| `adr-capability-projection-governance.md` | Historical | Supersede | `adr-room-configuration-ownership.md` |
| `adr-experience-model-governance.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `adr-personalization-governance.md` | Historical | Supersede | `../models/continuity.md` |
| `adr-household-memory-governance.md` | Historical | Supersede | `../models/continuity.md` |
| `adr-household-productivity-experience-governance.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `adr-provenance-governance.md` | Historical | Supersede | `adr-truth-as-fact-engine.md`, `../models/decision-trace.md` |
| `adr-coordinator-v2-governance.md` | Historical | Supersede | `../contracts/concierge-contract.md` |
| `adr-concierge-v1-capability-preservation-governance.md` | Historical | Archive — capability-preservation evidence | `greenfield-mandate.md` |
| `hacs-and-platinum-governance-standard.md` | Operational | Keep | — |
| `hacs-platinum-contract-compliance-checklist.md` | Operational | Keep | — |
| `platinum-target-checklist.md` | Operational | Keep | — |
| `implementation-verification-checklist.md` | Operational | Keep | — |

---

## 4. `docs/models/` — canonical

| File | Status | Disposition |
|---|---|---|
| `glossary.md` | Canonical (constitutional) | New |
| `home.md` | Canonical | New |
| `room.md` | Canonical | New |
| `room-configuration.md` | Canonical | New |
| `contextual-vocabulary.md` | Canonical | New |
| `asset.md` | Canonical | New |
| `person-and-identity.md` | Canonical | New |
| `truth.md` | Canonical | New |
| `stewardship.md` | Canonical | New |
| `continuity.md` | Canonical | New |
| `experience-and-session.md` | Canonical | New |
| `operational-trust.md` | Canonical | New |
| `decision-trace.md` | Canonical | New — §"Source-class provenance..." (**DL-82**) added 2026-10-13, **accepted 2026-11-05** (Issue #188, formal acceptance review PASS); remainder of document unaffected and remains canonical |
| `temporal-record.md` | Canonical | New |
| `communication.md` | Canonical | New |
| `pet.md` | Canonical | **New** 2026-12-01 (Issue #144, Documentation Remediation). Consolidated Pet model. Creates no architecture; every statement defers to its cited owning source. Registered Active — subordinate pending Owner acceptance; **accepted 2026-12-01 (Owner Acceptance PASS on `bfe06fb`)** and reclassified Canonical |

---

## 5. `docs/models/` — pre-refoundation

| File | Status | Disposition | Canonical replacement |
|---|---|---|---|
| `room-model.md` | Historical | **Supersede** | `room.md`, `room-configuration.md` |
| `room-vocabulary-registry-model.md` | Historical | **Supersede** | `contextual-vocabulary.md` |
| `asset-model.md` | Historical | Supersede | `asset.md` |
| `person-profile-model.md` | Historical | Supersede | `person-and-identity.md` |
| `voice-profile-model.md` | Historical | Supersede | `person-and-identity.md` |
| `voice-enrollment-domain-model.md` | Historical | Archive — enrollment evidence | `person-and-identity.md` |
| `occupancy-presence-model.md` | Historical | Supersede | `truth.md` |
| `environment-model.md` | Historical | Supersede | `truth.md` |
| `event-model.md` | Historical | Supersede | `truth.md` |
| `signal-model.md` | Historical | Supersede | `truth.md` |
| `provenance-model.md` | Historical | Merge | `truth.md`, `decision-trace.md` |
| `exposure-model.md` | Historical | Merge | `room-configuration.md` |
| `capability-projection-model.md` | Historical | Supersede | `room-configuration.md` |
| `interaction-model.md` | Historical | Supersede | `room-configuration.md`, `../contracts/concierge-contract.md` |
| `experience-model.md` | Historical | Supersede | `experience-and-session.md` |
| `experience-restoration-context-model.md` | Historical | Supersede | `continuity.md` |
| `person-continuity-model.md` | Historical | Supersede | `continuity.md` |
| `person-room-affinity-model.md` | Historical | Supersede | `continuity.md` |
| `household-memory-model.md` | Historical | Supersede | `continuity.md` |
| `household-coordination-snapshot-model.md` | Historical | Supersede | `continuity.md` |
| `briefing-composition-model.md` | Historical | Supersede | `experience-and-session.md` |
| `calendar-experience-model.md` | Historical | Supersede | `experience-and-session.md` |
| `email-experience-model.md` | Historical | Supersede | `experience-and-session.md` |
| `task-experience-model.md` | Historical | Supersede | `experience-and-session.md` |
| `shopping-experience-model.md` | Historical | Supersede | `experience-and-session.md` |
| `knowledge-query-experience-model.md` | Historical | Supersede | `experience-and-session.md`, `contextual-vocabulary.md` |
| `multi-item-capture-result-model.md` | Historical | Archive — interpretation evidence | `../contracts/concierge-contract.md` |

---

## 6. `docs/contracts/` — canonical

| File | Status | Disposition |
|---|---|---|
| `README.md` | Canonical | New |
| `foundation-contract.md` | Canonical | New. **Revised 2026-12-19 (DL-191 to DL-196, Issue #226):** adds *Foundation platform contracts* from the Owner-approved DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12 (BW-REQ-2043 to BW-REQ-2232). **Revised 2026-12-20 (DL-195):** adds *IF-11 base contract* (BW-REQ-2234 to BW-REQ-2240) |
| `room-configuration-contract.md` | Canonical | New. **Revised 2026-12-19 (DL-191, Issue #226):** the *Not guaranteed* paragraph of Merged Place recovery amended as approved with DEC-03 (BW-REQ-0143) |
| `contextual-vocabulary-contract.md` | Canonical | New |
| `identity-contract.md` | Canonical | New |
| `truth-contract.md` | Canonical | New |
| `stewardship-contract.md` | Canonical | New |
| `continuity-contract.md` | Canonical | New |
| `operational-trust-contract.md` | Canonical | New. **Revised 2026-12-19 (DL-190, Issue #226):** adds *Authorization restore integrity* from the Owner-approved DEC-05 contract (BW-REQ-2005 to BW-REQ-2042) |
| `concierge-contract.md` | Canonical + historical appendix | **Revise** — canonical sections 1–14 prepended; prior content retained as a marked appendix; §7 subsection *Compound and multi-item requests* (**DL-80**) added 2026-10-13, **accepted 2026-11-06** (Issue #188, formal acceptance review PASS); §1–§14 otherwise unaffected and remain canonical |

---

## 7. `docs/contracts/` — pre-refoundation

| File | Status | Disposition | Canonical replacement |
|---|---|---|---|
| `composite-room-contract.md` | Historical | **Supersede** | `room-configuration-contract.md` |
| `room-interaction-contract.md` | Historical | Supersede | `room-configuration-contract.md` |
| `room-awareness-contract.md` | Historical | Supersede | `truth-contract.md`, `room-configuration-contract.md` |
| `room-vocabulary-registry-contract.md` | Historical | **Supersede** | `contextual-vocabulary-contract.md` |
| `capability-projection-contract.md` | Historical | Supersede | `room-configuration-contract.md` |
| `person-identity-contract.md` | Historical | **Supersede** | `identity-contract.md` |
| `voice-recognition-contract.md` | Historical | **Supersede** | `identity-contract.md` |
| `occupancy-and-presence-contract.md` | Historical | Supersede | `truth-contract.md` |
| `provenance-contract.md` | Historical | Merge | `truth-contract.md`, `../models/decision-trace.md` |
| `asset-intelligence-contract.md` | Historical | Supersede | `foundation-contract.md`, `stewardship-contract.md` |
| `experience-projection-contract.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `experience-restoration-contract.md` | Historical | Supersede | `continuity-contract.md` |
| `person-continuity-affinity-contract.md` | Historical | Supersede | `continuity-contract.md` |
| `household-memory-contract.md` | Historical | Supersede | `continuity-contract.md` |
| `household-coordination-contract.md` | Historical | Supersede | `continuity-contract.md` |
| `calendar-email-experience-contract.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `task-shopping-experience-contract.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `knowledge-briefing-status-synthesis-contract.md` | Historical | Supersede | `../models/experience-and-session.md` |
| `multi-item-capture-interpretation-contract.md` | Historical | Archive — interpretation evidence | `concierge-contract.md` |
| `concierge-scope-contract.md` | Historical | Supersede | `concierge-contract.md`, `operational-trust-contract.md` |
| `concierge-signal-contract.md` | Historical | Supersede | `truth-contract.md` |
| `concierge-global-config-contract.md` | Historical | Supersede | `operational-trust-contract.md` |
| `concierge-global-context-contract.md` | Historical | Supersede | `truth-contract.md`, `room-configuration-contract.md` |
| `service-contracts.md` | Historical | Supersede | `README.md` |
| `performance-contract.md` | Active — subordinate | Revise | — |
| `v2-c1-contract-refactor-baseline.md` | Historical | Archive — refactor record | — |

---

## 8. `docs/scenarios/` — canonical

| File | Status | Disposition |
|---|---|---|
| `README.md` | Canonical | New |
| `room-vocabulary.md` | Canonical | New |
| `follow-me-media.md` | Canonical | New |
| `multi-person-conflict.md` | Canonical | New |
| `nighttime-suppression.md` | Canonical | New |
| `stewardship-obligations.md` | Canonical | New |
| `stewardship-use-cases.md` | Canonical | New — the eight canonical Stewardship use cases, added by the Episode 6 narrative-validation review |
| `continuity-use-cases.md` | Canonical | New — the fifteen canonical Continuity use cases, added by the Episode 7 narrative-validation review |
| `concierge-use-cases.md` | Canonical | New — the twenty-one canonical Concierge human-outcome use cases (twenty at the Episode 8 review; C21 added later), added by the Episode 8 narrative-validation review. **Carries a maturity classification per use case and is explicitly not proof of implementation**. Re-validated 2026-12-01 (Issue #170) |
| `why-did-this-happen.md` | Canonical | New |
| `where-is-tom.md` | Canonical | New |
| `where-is-maisey.md` | Canonical | New |
| `where-is-my-phone.md` | Canonical | New |
| `historical-retrieval-and-access.md` | Canonical | New — added by **DL-130** (Issue #81, OD-35) |

---

## 9. `docs/assessment/`

| File | Status | Disposition |
|---|---|---|
| `assessment-to-platform.md` | Canonical | New |

---

## 10. `docs/governance/`

| File | Status | Disposition |
|---|---|---|
| `authority-order.md` | Canonical | New |
| `document-lifecycle.md` | Canonical | New |
| `decision-ledger.md` | Canonical | New |
| `open-decision-issue-index.md` | Canonical | New — identifier-to-issue mapping for every open decision |
| `document-register.md` | Canonical | New (this document) |
| `architecture-backlog-execution-standard.md` | Operational | **New** — the repeatable backlog work-selection method (Priority → Dependency → Readiness → Dependency leverage) and greenfield-readiness assessment states, compiled 2026-10-27. **Creates no authority**, decides nothing, reprioritizes nothing, and closes nothing; no specific issue order or Priority label is encoded as permanent |
| `season-1-architectural-baseline.md` | Operational | **New** — point-in-time Season 1 baseline snapshot, 2026-08-25. **Creates no authority**; the decision ledger and the open-decision issue index prevail on any conflict |
| `home-assistant-release-review-standard.md` | Operational | **New** — the repeatable monthly Home Assistant release review process. **Creates no authority** and decides nothing; it makes the **P21** / **DL-30** verification obligation recurring rather than proposal-triggered |
| `public-claim-register.md` | Operational | **New** — traceability from material public claims to repository authority, compiled 2026-09-08. **Creates no authority**, accepts no public claim as architecture, and amends no public material |
| `season-1-traceability-matrix.md` | Operational | **New** — Season 1 narrative-to-architecture traceability, compiled 2026-09-08. **Creates no authority**; records coverage and gaps, and states its evidence limits |
| `external-publication-remediation-package.md` | Operational | **New** — exact publication-ready replacement content for external artifacts that could not be edited directly, compiled 2026-09-08. **Creates no authority**; nothing in it has been applied |
| `htbw-architecture-execution-grounding-standard.md` | Active — subordinate | Revise |
| `standard-implementation-prompt-header.md` | Active — subordinate | Revise |
| `issue-execution-review-checklist.md` | Operational | Keep |
| `extension-lifecycle-checklist.md` | Operational | **New** (2026-12-22, DL-211, WP-18) — the Owner-mandated extension lifecycle checklist (A to J) that every Integration Settings extension section must resolve before implementation; records the Voice Evidence resolutions and the open Extended Explainability and Asset Intelligence documents decisions. **Creates no authority**; contracts and the decision ledger prevail |
| `cross-repo-ownership-drift-checklist.md` | Active — subordinate | Revise |
| `hacs-and-platinum-governance-gate.md` | Operational | Keep |
| `home-assistant-distribution-and-quality-standard.md` | Operational | **New** (2026-11-08) — organization-wide Home Assistant Marketplace, App, Quality Scale (Gold mandatory gate, Platinum engineering north star — **DL-155**, 2026-12-01; originally recorded as "Gold target, Platinum not an objective"), CI, documentation, and release standard. **Creates no architecture authority**; referenced by other repositories rather than copied |
| `home-assistant-quality.md` | Operational | **New** (2026-11-08) — this repository's Marketplace, app-store, dual-distribution, and rule-by-rule Quality Scale evidence. **Creates no authority**; "Gold" there is HTBW self-assessment, not an official Home Assistant rating |
| `concierge-v2-roadmap-coverage-review.md` | Historical | Archive — roadmap record |
| `final-roadmap-closure-review.md` | Historical | Archive — closure record |
| `behaveswell-core-architecture-consolidation-review.md` | Operational | **New** (2026-12-09, Issue #226) — BehavesWell Core architecture consolidation and security governance review: requirement classification, Asset Intelligence parity matrix, authorization audit, Operation Security Declaration standard, traceability, issue impact, and Owner decision packages P-01 – P-10. **Creates no authority**; the Owner clarifications it identified are **DL-166**, and nothing else in it is accepted. **Updated** (2026-12-09) with Part II, the Owner decision reconciliation: the Asset Intelligence averaging investigation (correcting Part I), the P-01 – P-10 reconciliation, a proposed DL-109 amendment, compass, solar-helper, and Merged Place removal evidence; its explicit, nonconflicting Owner direction is **DL-167**. **Updated** again (2026-12-09) with Part III, the final reconciliation: the four-way averaging classification, the P-01 – P-10 ledger reconciliation, the exact DL-109 amendment (prepared, not accepted), the `is_default` proposal, the mold index investigation, the solar geometry model, and window, recovery-record, selector, and issue-impact material; its settled direction is **DL-168** |

---

## 11. `docs/philosophy/`

| File | Status | Disposition |
|---|---|---|
| `homes-that-behave-well.md` | Active — subordinate | Revise — philosophy remains valid; framework references defer to canon |
| `concierge-philosophy.md` | Active — subordinate | Revise |

---

## 12. `docs/patterns/`

All pattern documents are **Active — subordinate**. They describe implementation technique, not
architecture ownership. Where they assert ownership, canonical authority prevails.

| File | Disposition |
|---|---|
| `advisory-patterns.md` | Revise |
| `ai-assisted-actions.md` | Revise |
| `configuration-patterns.md` | Revise |
| `execution-patterns.md` | Revise |
| `interaction-patterns.md` | Revise |
| `messaging-patterns.md` | Revise |
| `signal-patterns.md` | Revise |
| `temporary-artifact-lifecycle-pattern.md` | Revise |
| `ui-patterns.md` | Revise | **Partially revised** (this review): added native-HA-component conformance order, accessibility, responsive design, motion, configuration requirement types (Required/Capability Requirement/Enhancement), dependency states and Readiness-vs-Health, no-arbitrary-percentage rule, validation/defaults classification, destructive-action confirmation, search/filtering/scale, a third (Framework) iconography layer, and the formal UI Architecture Acceptance Gate. **Still carries known stale terminology** (flagged in-document, not corrected here): "Composite Room" should read **Merged Room** (**DL-67**/**DL-68**); "Global Context"/"Alerts" predate current BWF vocabulary. A full terminology pass remains follow-on work |
| `core-object-experience-standard.md` | Active — subordinate | **New** 2026-12-22 (DL-214, Owner UI design direction): Places, People and Assets object experience standard — Overview/Setup, two-column layout, Activity & Evidence, Room and People specifications, Asset Intelligence preservation, object-scoped settings, Concierge helper inventory method. Standard only; nothing implemented. Revised 2026-12-28 (DL-239, 0.6.0): section 14, Framework-aligned collapsible sections for Places and People, L-1 resolved; future standard, nothing implemented |
| `person-identity-patterns.md` | Revise — terminology superseded; see `../contracts/identity-contract.md` |
| `voice-integration-patterns.md` | Revise — terminology superseded; see `../contracts/identity-contract.md` |
| `voice-recognition-patterns.md` | Revise — terminology superseded; see `../contracts/identity-contract.md` |

---

## 13. `docs/development/`

| File | Status | Disposition |
|---|---|---|
| `architecture-guardrails.md` | Active — subordinate | Revise |
| `implementation-checklist.md` | Operational | Keep |

---

## 14. `docs/reference-home/`

All files in this directory are **Operational — discovery/evidence artifacts**. They create no
authority, are not architecture-of-record, and do not amend `decision-ledger.md`, `authority-order.md`,
or any canonical model/contract.

| File | Status | Disposition |
|---|---|---|
| `discovery/00-discovery-status.md` through `discovery/12-evidence-register.md` (13 files) + `discovery/*.csv` (5 files) + `discovery/reference-home-architecture.json` | Operational | New — 2026-10-07 full-environment Reference Home discovery pass (article-series/narrative-oriented) |
| `production-behavior-preservation/production-behavior-inventory.md` | Operational | New — 2026-10-13 production behavior preservation inventory (Concierge-scoped) |
| `production-behavior-preservation/production-automation-inventory.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-script-inventory.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-helper-inventory.csv` | Operational | New — same pass |
| `production-behavior-preservation/concierge-helper-inventory.md` | Operational | **New** 2026-12-22 (WP-19, DL-215, Issue #265): bounded Concierge helper inventory for the Place Overview and Setup, by helper family, from the 2026-10-13 records (no new Production observation); natural scope, placement under the DL-214 standard, dependencies, Owner-review findings; nothing migrated |
| `production-behavior-preservation/production-scene-inventory.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-template-and-group-inventory.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-behavior-catalog.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-dependency-graph.md` | Operational | New — same pass |
| `production-behavior-preservation/production-dynamic-room-assembly-analysis.md` | Operational | New — same pass |
| `production-behavior-preservation/production-to-htbw-reconciliation-matrix.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-migration-protection-matrix.csv` | Operational | New — same pass |
| `production-behavior-preservation/production-experience-regression-catalog.md` | Operational | New — same pass |
| `production-behavior-preservation/production-gaps-and-owner-review.md` | Operational | New — same pass |
| `production-behavior-preservation/production-evidence-register.md` | Operational | New — same pass |
| `incidents/2026-12-02-ha-prod-partial-host-service-stall.md` | Operational | New (2026-12-02) — sanitized Reference Home incident evidence record `RH-INC-2026-12-02-HA-PROD`; root cause UNKNOWN. **Creates no authority** |

**Scope note:** the 2026-10-13 pass is narrower than the 2026-10-07 pass in automation/script coverage
(26 of 84 automations; 44 of 50 scripts — scoped to the production "Concierge" and "Concierge Automation
Helpers" categories plus ungrouped automations) but substantially deeper for the items it covers (full
trigger/condition/action/dependency detail per item, a reconciliation matrix against accepted ADRs/
contracts, and a migration protection matrix). Neither pass supersedes the other; both are retained as
independent evidence per `document-lifecycle.md`'s "no file is deleted" rule.

---

## 15. `examples/`

All example documents are **Historical illustrations**, retained as evidence and as household framing.
Canonical scenarios: [../scenarios/README.md](../scenarios/README.md).

| File | Canonical successor |
|---|---|
| `examples/interaction-flows/concierge-to-asset-update.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/artwork-risk.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/calm-operation.md` | `../scenarios/nighttime-suppression.md` |
| `examples/scenarios/concierge-artwork-history.md` | `../scenarios/room-vocabulary.md` |
| `examples/scenarios/concierge-capability-discovery.md` | `../scenarios/room-vocabulary.md` |
| `examples/scenarios/concierge-personalization.md` | `../scenarios/follow-me-media.md` |
| `examples/scenarios/conflicting-asset-requirements.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/data-closet-equipment.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/event-explanation.md` | `../scenarios/why-did-this-happen.md` |
| `examples/scenarios/gradual-degradation.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/missing-capability.md` | `../scenarios/room-vocabulary.md` |
| `examples/scenarios/multi-room-prioritization.md` | `../scenarios/multi-person-conflict.md` |
| `examples/scenarios/piano-preservation.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/rare-book-placement.md` | `../scenarios/stewardship-obligations.md` |
| `examples/scenarios/room-change-summary.md` | `../scenarios/why-did-this-happen.md` |
| `examples/scenarios/room-dashboard-response.md` | `../scenarios/room-vocabulary.md` |

---

## 16. `docs/user-guide/`

| File | Status | Disposition |
|---|---|---|
| `htbw-in-home-assistant.md` | Operational — household administrator documentation | **New** (2026-11-08) — installation, setup, functionality, data updates, use cases, limitations, troubleshooting, privacy, and removal for the shipped Integration and App. **Creates no authority**; canon prevails on any difference |
| `room-tracking.md` | Operational — household administrator documentation | **New** (2026-12-31, DL-283) — setting up Bluetooth proxies, Bermuda, Private BLE Device and a Person's trackers for room tracking. Draft for the Owner's review. **Creates no authority** |

## 17. `docs/visual-canon/` and `design/prototypes/`

| File | Status | Disposition |
|---|---|---|
| `docs/visual-canon/README.md` | Operational | **New 2026-12-08** (Issue #202, decision D4; Owner direction). The governed location for accepted BehavesWell SVG masters, with the rules for adding one and an inventory. **Revised 2026-12-08 (#202 production integration):** the inventory lists the Owner-accepted masters, derived exports and runtime brand logos, cites the Owner's direction, and documents the build. **Revised 2026-12-19 (Issue #226, DL-186):** records the Owner's selection of Explainability A and adds `products/explainability.svg` and its 14 exports to the inventory (canon only, not a runtime asset). **Creates no authority** and accepts no asset itself |
| `design/prototypes/issue-202/README.md` | Operational — experimental prototypes | **New 2026-12-08** (Issue #202 Stage 3). Describes the Stage 3 prototypes, their generator, and the validation method. **Nothing in the folder is canonical. Creates no authority** |
| `design/prototypes/issue-226-explainability/README.md` | Operational — experimental prototypes | **New 2026-12-19** (Issue #226; Owner direction DL-185). Three proposed Explainability App icon concepts (A Evidence and Causality, B History and Understanding, C Change and Traceability) with light and dark variants, small-size previews, a comparison board against Voice Evidence and Extended Intelligence, and a recommendation (Concept C) for Owner review. **Revised 2026-12-19 (DL-186):** the Owner selected Concept A; the folder is now design history (B and C rejected) with a Concept A finalization board; the final master is in `docs/visual-canon/`. **Nothing in the folder is canonical. Creates no authority** |

## 18. `docs/blueprint/` — BehavesWell Master Architecture & Development Blueprint (PROPOSED)

New 2026-12-15 (Issue #226; Owner directive *Create the BehavesWell Master Architecture & Development
Blueprint*). Every file is **Operational — PROPOSED, not Owner-approved** and **creates no
authority**; the decision ledger, accepted ADRs, contracts and models prevail. The JSON files under
`docs/blueprint/registers/` are the machine-readable registers (not Markdown) and are validated by
`scripts/blueprint/blueprint.py` (report-only, not in CI).

**Revised 2026-12-15 (release reconciliation)** under the Owner directive *Correct Release
Classification, Reconcile Existing Release Commitments, and Advance Master Architecture Traceability
and Completeness* (Issue #226). It added two files and the generated `test-cases.json` and
`cross-repository.json` registers, and it revised the existing files. Everything is still PROPOSED;
no roadmap is recorded as accepted.

**Revised 2026-12-19 (readiness review of six component decisions; Issue #226).** `foundation-decision-package.md` (0.9.0: section 28) reviews DEC-03, DEC-04, DEC-08, DEC-09, DEC-10 and DEC-12. None is approved: DL-184 and DL-186 require the Owner's own statements. DEC-10 and DEC-12 each need one Owner answer. `foundation.json` and `owner-decisions.json`: the DEC-04 statement names RM-9 as approved with DEC-05; the duplicate contradiction X-6 is corrected (the restore contradiction is now X-9); the DEC-08 identity-evidence row cites DL-190. No ledger entry, contract or requirement changed.

**Revised 2026-12-20 (DEC-10 and IF-11 reconciliation; DEC-24 decision preparation; Issue #226).** No new file. `foundation-decision-package.md` (0.10.1: section 30) records the reconciliation and the DEC-24 review; DEC-24 stays PROPOSED. `../contracts/foundation-contract.md` gains *IF-11 base contract*: the base IF-11 clauses DEC-10 approved with the additions (DL-195), which generates BW-REQ-2234 to BW-REQ-2240. `scripts/blueprint/requirements.py` traces two approved units the fragment guard dropped (BW-REQ-2241 "failure isolation", DL-195; BW-REQ-2233 "ME-7: the purpose", DL-194). `master-architecture.md` (sections 3 and 18), `README.md` (criterion 2), `foundation-architecture.md` (section 23) and `diagrams.md` (context view) now state that IF-11 is approved. No ledger entry, runtime code or existing requirement changed.

**Revised 2026-12-20 (DEC-24 approved, DL-198; Release 1.0 Implementation Baseline; Issue #226).** Adds `release-1-implementation-baseline.md` (0.1.0, Operational; awaiting Owner acceptance): the Release 1.0 execution plan beneath the Owner-approved design basis, with tables generated by `scripts/blueprint/baseline.py` into `registers/release-1-baseline.json` (requirement-to-delivery matrix, 20 completeness metrics, work-package plan, legacy architecture reconciliation, gates, planning exceptions). Revised in place: `foundation-architecture.md` and `foundation-decision-package.md` (0.11.0: section 31) record the approval; `development-plan.md` (0.3.0) points to the baseline; `registers/work-packages.json` gains WP-13A and WP-30A to WP-30D, tracks, definitions of done, blocking decisions, release gates and planning exceptions; `registers/code-map.json` gains a `reconciliation` for every source module; `foundation.json` and `owner-decisions.json` record DEC-24 approved. No contract, runtime code or requirement ID changed; no work package is authorized for implementation.

**Revised 2026-12-20 (baseline accepted, DL-199; WP-13A Store persistence layer; Issues #226 and #231).** No new Markdown file. `release-1-implementation-baseline.md` (0.2.0) records the Owner's acceptance at `4514adc` and the nonblocking metric-reporting correction (the delivery table now shows how metric 3 overlaps the delivery statuses, and `blueprint.py validate` checks both totals); `README.md` (index row 20) and `development-plan.md` (banner) state the acceptance; `registers/work-packages.json` marks WP-13A IN_PROGRESS with its authorization; `registers/code-map.json` adds `custom_components/htbw/stores.py` and WP-13A progress notes. No accepted scope, requirement ID, dependency or issue mapping changed.

**Revised 2026-12-20 (WP-13A Owner accepted, DL-200; Issue #231).** No new Markdown file. `release-1-implementation-baseline.md` (0.3.0) records WP-13A as complete and adds the delivery status OWNER ACCEPTED (REQUIREMENT LEVEL); `registers/work-packages.json` marks WP-13A COMPLETED with its acceptance record and accepted requirements; `scripts/blueprint/requirements.py` applies requirement-level acceptance from a completed package; `registers/code-map.json` notes the acceptance. No requirement ID, scope or dependency changed.

**Revised 2026-12-20 (DEC-16 decided, DL-201; WP-13 implementation; Issue #232).** No new Markdown file. `decision-ledger.md` adds DL-201; `ha-dev-clean-baseline.md` (0.5.0, Operational) records that the reset is not performed and how a new entry, a refused version 1 or 2 entry and a residual Store behave; `release-1-implementation-baseline.md` (0.4.0) records WP-13 as authorized and IN PROGRESS; `registers/owner-decisions.json` marks DEC-16 OWNER APPROVED; `registers/work-packages.json` marks WP-13 IN_PROGRESS, resolves PE-02 and records the PE-03 Native-First assessment; `registers/code-map.json` adds `household.py` and `test_household.py` and notes the WP-13 changes; `registers/test-requirement-map.json` follows the renamed recovery test. No requirement ID, scope or release assignment changed.

**Revised 2026-12-21 (WP-13 IC-2 Owner accepted, DL-202; Issue #232 closed).** No new Markdown file. `decision-ledger.md` adds DL-202; `release-1-implementation-baseline.md` (0.5.0) records the IC-2 acceptance with WP-13 still IN PROGRESS; `registers/work-packages.json` gives WP-13 an `interim_acceptances` record (BW-REQ-0691, BW-REQ-2078, BW-REQ-2079 accepted at requirement level); `scripts/blueprint/requirements.py` applies an interim acceptance without completing its work package; code-map notes and the regenerated inventory and requirement views follow. No runtime code changed.

**Revised 2026-12-21 (PE-03 Owner approved, DL-203; WP-13 IC-3, Issue #262).** No new Markdown file. `decision-ledger.md` adds DL-203; `foundation-contract.md` adds *Configuration surfaces (PE-03)* and names the household Voice Identity settings in the *Configuration placement* table (generating BW-REQ-2242 to BW-REQ-2250 and amending BW-REQ-2050 and BW-REQ-2051); `foundation-architecture.md` section 4 holders follow the contract; `release-1-implementation-baseline.md` (0.6.0) and `registers/work-packages.json` record PE-03 as resolved, the PE-04 reconciliation (still open) and Issue #262. The IC-3 implementation (Core 0.3.3) follows: `release-1-implementation-baseline.md` 0.6.1, code-map notes and the test-requirement map; no other Markdown file changes.

**Revised 2026-12-21 (WP-13 IC-3 Owner accepted, DL-204; Issue #262 closed; next checkpoint Issue #263).** No new Markdown file. `decision-ledger.md` adds DL-204; `release-1-implementation-baseline.md` (0.7.0), `registers/work-packages.json` (the WP-13 IC-3 interim acceptance and its open obligations) and the code-map notes record the acceptance and its limits. WP-13 stays IN PROGRESS; DEC-24 is unchanged.

**Revised 2026-12-21 (DL-205, DL-206; PE-04 prepared; Issue #263 prepared).** No new Markdown file. `decision-ledger.md` adds DL-205 (DEC-24 is OWNER APPROVED by DL-198; the DL-203 reference is inaccurate; additive correction) and DL-206 (Owner direction: the enrolled-Voiceprint deletion verification is associated with WP-22). Annotated in place for DL-205: `ha-dev-clean-baseline.md` (DEC-24 precondition), `foundation-decision-package.md` (classification line) and `README.md` (index rows 16 and 17), each with a revision note. `release-1-implementation-baseline.md` 0.7.1 and `registers/work-packages.json` (WP-13 obligations, WP-22 inherited obligation, PE-04 prepared decision) follow. PE-04 stays open; WP-13 stays IN PROGRESS.

**Revised 2026-12-21 (PE-04 Owner approved, DL-207; Issue #263).** No new Markdown file. `decision-ledger.md` adds DL-207; `registers/capabilities.json` assigns CAP-010 to Release 1.0, carried by CAP-009 (BW-REQ-2078); `registers/work-packages.json` marks PE-04 OWNER APPROVED; `scripts/blueprint/requirements.py` reports a carried requirement's acceptance through the requirement that carries it; `release-1-implementation-baseline.md` 0.8.0 and the generated registers follow. Not runtime acceptance.

**Revised 2026-12-21 (#263 G1 evidence; finding F-1).** No new Markdown file. `registers/work-packages.json` records the WP-13 G1 runtime evidence assessment (PASS, UNKNOWN, missing evidence; not Owner acceptance) and finding F-1 (replacement Area selector eligibility); `release-1-implementation-baseline.md` 0.8.1 follows.

**Revised 2026-12-21 (X-1 successful path Owner accepted, DL-208; Issue #263).** No new Markdown file. `decision-ledger.md` adds DL-208; `registers/work-packages.json` records the WP-13 X-1 interim acceptance (BW-REQ-2047 and BW-REQ-2081 accepted; partial and not-covered scope listed), the X-1 runtime evidence and the reconciled obligations A, B, F and H; `registers/capabilities.json` updates the CAP-010 readiness note; `release-1-implementation-baseline.md` 0.9.0 and the generated registers follow. WP-13 stays IN PROGRESS.

**Revised 2026-12-21 (Foundation Progression Gate, DL-209; WP-13 qualified closure; Issue #263).** No new Markdown file. `decision-ledger.md` adds DL-209; `registers/work-packages.json` marks WP-13 COMPLETED with its qualified acceptance, `completion_qualification` and deferred obligations D-1 to D-11, updates obligations A to H and finding F-1, and records the deferred obligations on release gates G-A, G-C, G-E, G-F and G-H; `release-1-implementation-baseline.md` 0.10.0 and the generated registers follow. No requirement acceptance changes; Release 1.0 is not accepted.

**Revised 2026-12-22 (WP-17 authorized, DL-210; Issue #238).** Adds `foundation-conformance-evidence.md` (0.1.0, Operational; evidence awaiting Owner acceptance) and `slice-2-decision-preparation.md` (0.1.0, Operational — PROPOSED). `decision-ledger.md` adds DL-210; `README.md` gains index rows 21 and 22; `registers/work-packages.json` marks WP-17 IN_PROGRESS with its authorization and conformance summary; `registers/test-requirement-map.json` links 28 existing tests to CAP-013 requirements; `tests/components/htbw/test_foundation_conformance.py` adds four requirement-cited tests. No runtime code, contract or requirement ID changed.

**Revised 2026-12-22 (Integration Settings and the Connected Storage Dependency Lock, DL-211; WP-18, Issue #264).** Adds `docs/governance/extension-lifecycle-checklist.md` (Operational; Owner-mandated by DL-211, creates no authority): the A to J extension lifecycle checklist, the resolved Voice Evidence section, the planned Extended Explainability section with its open decisions, and the open Asset Intelligence documents decisions. `decision-ledger.md` adds DL-211 (DL-202 unchanged); `foundation-contract.md` adds *Integration Settings and the Connected Storage Dependency Lock* (generating BW-REQ-2251 to BW-REQ-2262); `release-1-implementation-baseline.md` (0.11.0) records WP-18; `registers/work-packages.json` adds WP-18 (IN_PROGRESS); `registers/code-map.json` adds `extensions.py` and `test_connected_storage_lock.py` and notes the `config_flow.py` change; `registers/test-requirement-map.json` replaces the links of the removed guided-clear tests with links for the lock tests; `user-guide/htbw-in-home-assistant.md` describes the menu, the lock and the Voice Evidence section. Runtime: Core 0.4.0 (options-flow menu, `extensions.py`, household text).

**Revised 2026-12-22 (WP-18 remediation, DL-212; Issue #264).** No new Markdown file. `decision-ledger.md` adds DL-212 (DL-202 and DL-211 unchanged); `foundation-contract.md` adds one bullet to *Integration Settings and the Connected Storage Dependency Lock* (generating BW-REQ-2263); `extension-lifecycle-checklist.md` and `user-guide/htbw-in-home-assistant.md` describe storage selected first in Connected Storage and shown read-only in Voice Evidence; `release-1-implementation-baseline.md` (0.11.1), `registers/work-packages.json`, `registers/code-map.json` and `registers/test-requirement-map.json` follow. Runtime: Core 0.4.1.

**Revised 2026-12-22 (WP-18 Owner accepted, DL-213; Issue #264 closed).** No new Markdown file. `decision-ledger.md` adds DL-213 (DL-202, DL-211 and DL-212 unchanged); `registers/work-packages.json` marks WP-18 COMPLETED with its acceptance, accepted requirements and open obligations O-1 to O-4; `registers/code-map.json` notes WP-18 as accepted; `release-1-implementation-baseline.md` (0.12.0) records the acceptance; `extension-lifecycle-checklist.md` records the checklist as accepted and mandatory for future extensions and the Voice Evidence verification row; `slice-2-decision-preparation.md` (0.2.0, Operational — PROPOSED) restructures the DEC-07, DEC-13 and DEC-15 packages into items A to I. The generated registers and tables are rebuilt by `inventory`.

**Revised 2026-12-22 (DEC-07, DEC-13 and DEC-15 decision preparation; Owner directive "ENGINEERING - BOUNDED ARCHITECTURE AND COMPLIANCE DECISION PREPARATION").** No new Markdown file. `slice-2-decision-preparation.md` (0.3.0, Operational — PROPOSED): DEC-07 verified against the official Home Assistant `reconfiguration-flow` rule; DEC-13 options 59.1(a), 59.2(a), 59.3(a) and 59.4(b) detailed, the 59.3 framing corrected and 59.5 traced to DL-191; DEC-15 static overflow analysis and bounded correction; exact Owner statements. Approves nothing; no decision status changes.

**Revised 2026-12-22 (Release 1.0 Capability Delivery Map; Owner directive "CREATE THE RELEASE 1.0 CAPABILITY DELIVERY MAP"; Issue #226).** Adds `release-1-capability-delivery-map.md` (0.1.0, Operational; not yet approved by the Owner): six consolidated Release 1.0 delivery and Owner acceptance milestones over the existing capabilities, requirements and work packages, with evidence-reuse classification and the WP-10/WP-15 shared session. Adds the curated `registers/delivery-milestones.json` and the generated `registers/release-1-delivery-map.json` (built by `scripts/blueprint/delivery.py` during `inventory` and checked by `validate`). No requirement, decision, acceptance, authorization or work-package record changed.

**Revised 2026-12-22 (MA-1 Owner results, DL-222; Core-wide Unsaved Changes Protection standard, DL-223; Owner directive "MA-1 Owner Test Evidence, Merged Place Save-State Correction, and Core-Wide Unsaved Changes Protection Standard"; Issue #226).** No new Markdown file. `decision-ledger.md` adds DL-222 and DL-223. `release-1-capability-delivery-map.md` (0.3.0) records the six MA-1 results, the remaining MA-1 checklist, the eleven-point delivery coverage of the standard and finding F-5. `registers/delivery-milestones.json`: MS-1 gains CAP-115, an Owner result for each evidence row and an Unsaved Changes Protection row; Floors and the duplicate Area name with its failure recovery become SATISFIED. `scripts/blueprint/delivery.py` renders the Owner result column. `registers/capabilities.json` adds CAP-115 (implemented: no; governed by DL-223), which generates BW-REQ-2274 to BW-REQ-2280; `registers/functions.json` (BW-FN-01) and `registers/foundation.json` (FR-18) list it. `registers/work-packages.json` adds WP-19A (APPROVED_NOT_BUILT, criteria A to F) and records the MA-1 observations on WP-10, WP-15 and WP-16, which stay IN_PROGRESS. `release-1-implementation-baseline.md` 0.19.0. No runtime change; nothing is accepted at requirement level.

**Revised 2026-12-23 (WP-19A Core-wide Unsaved Changes Protection built; DL-224; Owner directive "HTBW EXECUTION GROUNDING STANDARD — ACTIVE TASK WP-19A"; Issues #226, #266).** No new Markdown file. `decision-ledger.md` adds DL-224 (permanent, integration-wide scope; completion gate for configuration work). `release-1-capability-delivery-map.md` (0.4.0) records WP-19A as built, the navigation routes, the sidebar platform limitation (finding F-6) and the next step. `registers/capabilities.json`: CAP-115 implemented and automated verified, governed by DL-223 and DL-224 (BW-REQ-2281 generated). `registers/work-packages.json`: WP-19A IN_PROGRESS with its implementation record, Native-First assessment and Owner retest list; release gate G-L; WP-20, WP-21, WP-24, WP-25, WP-26, WP-50, WP-52 and WP-62 gain the standard as an acceptance criterion. `registers/delivery-milestones.json`: the MS-1 Unsaved Changes Protection row becomes PARTIAL; finding F-6. `release-1-implementation-baseline.md` 0.20.0. Runtime: panel frontend only (`unsaved-changes.js` and the surfaces on it). Nothing is accepted.

**Revised 2026-12-23 (WP-19A Owner acceptance and closure, MS-1 evidence reconciled; DL-225; Owner directive "HTBW EXECUTION GROUNDING STANDARD — ACTIVE TASK WP-19A Owner Acceptance and Closure"; Issues #266, #226).** No new Markdown file. `decision-ledger.md` adds DL-225. `release-1-capability-delivery-map.md` (0.5.0) records WP-19A accepted, the sidebar exception, the reconciled MA-1 checklist and the next step. `registers/work-packages.json`: WP-19A COMPLETED with its `acceptance` (BW-REQ-2274 to BW-REQ-2280); WP-15 gains an interim acceptance of BW-REQ-2271 and updated carried obligations. `registers/capabilities.json`: CAP-115 HA-DEV runtime verified and Owner accepted partial. `registers/delivery-milestones.json`: MS-1 Unsaved Changes Protection, five-button and BW-REQ-2271 rows SATISFIED; the sidebar exception. `registers/issues-snapshot.json`: #266 CLOSED. `release-1-implementation-baseline.md` 0.21.0. No runtime change.

**Revised 2026-12-23 (MA-1 Owner acceptance, DEC-06, WP-17 acceptance, MS-1 package closure and CAP-112 reconciliation; DL-226; Owner directive "HTBW EXECUTION GROUNDING STANDARD — ACTIVE TASK Complete MA-1 Owner Acceptance"; Issues #226, #238, #241).** No new Markdown file. `decision-ledger.md` adds DL-226. `foundation-conformance-evidence.md` is Owner accepted. `release-1-capability-delivery-map.md` (0.6.0) records MA-1 complete and the 13-row CAP-112 reconciliation. `registers/owner-decisions.json`: DEC-06 OWNER APPROVED (Keep). `registers/work-packages.json`: WP-10, WP-15, WP-16 and WP-17 COMPLETED with their acceptance records. `registers/capabilities.json`: CAP-013 readiness partial. `registers/delivery-milestones.json`: MS-1 rows reconciled, and eight CAP-112 requirements carried. `registers/issues-snapshot.json`: #238 and #241 CLOSED. `release-1-implementation-baseline.md` 0.22.0. No runtime change.

**Revised 2026-12-23 (WP-20 People Slice 3 implementation; Owner directive "HTBW EXECUTION GROUNDING STANDARD — ACTIVE TASK Complete MA-1 Owner Acceptance … Advance to MS-2 / WP-20"; Issues #267, #226).** No new Markdown file. `release-1-capability-delivery-map.md` (0.6.1) and `release-1-implementation-baseline.md` (0.23.0) record WP-20 IN PROGRESS. `registers/work-packages.json`: WP-20 IN_PROGRESS with its authorization, Native-First assessment, implementation record, two recorded deviations (no Person partition record before WP-21; the Identity perspective kept) and Owner retest list. `registers/capabilities.json`: CAP-020 implemented. `registers/issues-snapshot.json`: #267 OPEN. `../patterns/ui-patterns.md` adds the Add Person form to the Unsaved Changes surface inventory; `../patterns/core-object-experience-standard.md` records People Slice 3 in its status table. No ledger entry, contract or requirement changed.

**Revised 2026-12-23 (WP-20 People experience alignment and native Home Assistant administration; DL-227; Owner directive "WP-20 — People Experience Alignment, Native Home Assistant Administration and Core UI Consistency"; Issues #267, #226).** No new Markdown file. `decision-ledger.md` adds DL-227. `release-1-capability-delivery-map.md` (0.7.0) and `release-1-implementation-baseline.md` (0.24.0) record Core 0.8.0 with WP-20 still IN PROGRESS. `registers/capabilities.json`: CAP-020 is governed by DL-227 and its authorization follows Home Assistant's own. `registers/work-packages.json`: WP-20 scope, authorization, Native-First assessment, implementation, deviations and Owner retest list updated. `requirements.json` and `inventory.json` are regenerated.

**Revised 2026-12-23 (WP-20 People lifecycle and Guest alignment, native Person ownership and the BehavesWell Setup reset contract; DL-228; Owner directive "WP-20 — People Lifecycle and Guest Alignment, Native Person Ownership and BehavesWell Setup Reset"; Issue #267).** No new Markdown file. `decision-ledger.md` adds DL-228, which supersedes DL-227 only so far as it includes deleting a Person through Core. `release-1-capability-delivery-map.md` (0.8.0) and `release-1-implementation-baseline.md` (0.25.0) record Core 0.8.1 with WP-20 still IN PROGRESS. `registers/capabilities.json`: CAP-020 is also governed by DL-228; its authorization and removal entries say Core never deletes a native Person. `registers/work-packages.json`: WP-20 scope, objective, authorization, requirements (BW-REQ-2289 to BW-REQ-2299), Native-First assessment, implementation, deviations and Owner retest list updated; the Person Setup reset obligations are recorded as inherited obligations on WP-21, WP-22, WP-24, WP-25, WP-30D, WP-61, WP-62, WP-71, WP-72 and WP-83. `requirements.json` and `inventory.json` are regenerated.

**Revised 2026-12-28 (Owner-approved Room Posture Configuration and Interaction, DL-236; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER-APPROVED REQUIREMENTS, BOUNDED IMPLEMENTATION, GOVERNANCE INTEGRATION); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-236 and one Part 3 supersession row (DL-235's single Core Settings Save). `../contracts/room-configuration-contract.md` adds *Room Postures (DL-236)*, minting BW-REQ-2323 to BW-REQ-2328; DL-236 clause 4 mints BW-REQ-2329 (CAP-115). `../contracts/foundation-contract.md` names the Room Posture vocabulary and participation in the htbw.household row. `../patterns/ui-patterns.md` adds per-card saves and immediate operational controls to *Unsaved Changes Protection*. `release-1-capability-delivery-map.md` (0.15.0) and `release-1-implementation-baseline.md` (0.32.0) record Core 0.14.0. Registers: `capabilities.json` (CAP-003, CAP-041, CAP-115 governed by DL-236; GAP-52, GAP-53 on CAP-003), `gaps.json` (GAP-52, GAP-53), `work-packages.json` (WP-24 requirements, authorization and owner_retest; WP-60 decision), `delivery-milestones.json` (MS-1 row), `test-requirement-map.json` (new tests; three renamed Settings tests).

**Revised 2026-12-28 (Owner-approved configuration corrections, DL-237; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER-APPROVED PRODUCT IMPLEMENTATION, BOUNDED UI AND CONFIGURATION CORRECTION); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-237 and three Part 3 supersession rows (DL-235 clause 3's function list; DL-235 clause 4 for a Person with no role; the Household-role caretaker rule of DL-231, DL-233 and DL-234). `../contracts/foundation-contract.md` revises the Person Setup, Caretaker relationships, Household roles and Function permissions rows and adds a Capability catalog row (BW-REQ-2330); DL-237 clauses 1 to 5 mint BW-REQ-2331 to BW-REQ-2335. `../patterns/ui-patterns.md` adds *One card, two operations*. `release-1-capability-delivery-map.md` (0.16.0) and `release-1-implementation-baseline.md` (0.33.0) record Core 0.15.0. Registers: `capabilities.json` (CAP-006, CAP-025, CAP-041 governed by DL-237), `work-packages.json` (WP-21 and WP-24 decisions, requirements, authorization, implementation and owner_retest), `delivery-milestones.json` (MS-2 row), `test-requirement-map.json` (new tests; renamed Settings tests). `../../scripts/blueprint/requirements.py` assigns DL-235 clauses 2 and 4 and DL-237's clauses to their features by hand, so BW-REQ-2320 and BW-REQ-2321 move from CAP-025 to CAP-041 with their identifiers kept.

**Revised 2026-12-28 (Owner-approved Room Posture lifecycle, DL-238; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER DECISION APPROVAL, BOUNDED IMPLEMENTATION, GOVERNANCE INTEGRATION; GAP-52 and GAP-53); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-238 and two Part 3 supersession rows (DL-236 clause 5 (d), the current Posture held in memory; DL-236 clause 5 (e), Merged Places not offered, with the historical room-awareness rule for an active Merge). `../contracts/room-configuration-contract.md` revises *Room Postures*: *Current Posture* (BW-REQ-2325) and *Merged Places* (BW-REQ-2327) amended with their identifiers kept, and *Restoration*, *Shared Posture* and *Unmerge* added (BW-REQ-2336 to BW-REQ-2338). `../contracts/foundation-contract.md` notes on the htbw.truth row the minimum portion built. `release-1-capability-delivery-map.md` (0.17.0) and `release-1-implementation-baseline.md` (0.34.0) record Core 0.16.0. Registers: `gaps.json` (GAP-52 and GAP-53 resolved by DL-238), `capabilities.json` (CAP-003 governed by DL-238; GAP-52 and GAP-53 no longer open), `work-packages.json` (WP-24 decisions, requirements, implementation and owner_retest), `delivery-milestones.json` (MS-1 Room Posture row), `test-requirement-map.json` (new and renamed Room Posture tests).

**Revised 2026-12-28 (Home resources, the Home's AI source and per-Person conversation agents, DL-243; Owner messages of 2026-12-28; Issues #225 and #267).** New: `../blueprint/authorization-conversation-agent-provisioning.md` (Active; the DL-175 deviation record DL-243 clause 6 approves). `decision-ledger.md` adds DL-243 and two Part 3 supersession rows (DL-242 clause 2 for weather; DL-240 clause 9 for the provider in Person Setup). `../contracts/foundation-contract.md` adds *Home resources and the Home's AI source*; `../contracts/concierge-contract.md` amends *Knowledge Concierge* and adds *Personas and conversation agents*. `../../scripts/blueprint/requirements.py` assigns the new sections to CAP-012 and CAP-042. No requirement ID was removed or reused.

**Revised 2026-12-28 (what an administrator may set up and remove for a Person, DL-244; Owner message of 2026-12-28; Issues #225 and #248).** No new Markdown file. `decision-ledger.md` adds DL-244 and one Part 3 supersession row (the Person-only rule for connections). `../contracts/foundation-contract.md` amends BW-REQ-2388, BW-REQ-2406 and BW-REQ-2407 in place and the authority for external-resource associations. `../blueprint/release-1-implementation-baseline.md` is 0.42.0.

**Revised 2026-12-28 (where each integration's capabilities belong, and household energy, water and gas use, DL-246; Owner messages of 2026-12-28; Issues #251 and #242).** No new Markdown file. `decision-ledger.md` adds DL-246 and one Part 3 row. `../contracts/foundation-contract.md` adds four bullets to *Capability catalog from Home Assistant* and one to *Home resources and the Home's AI source*. `../blueprint/release-1-implementation-baseline.md` is 0.44.0.

**Revised 2026-12-29 (where a capability belongs, chosen in Capability permissions, and one vocabulary pattern for Rooms, People and the Home, DL-247; Owner message of 2026-12-29; Issues #251, #248 and #242).** No new Markdown file. `decision-ledger.md` adds DL-247. `../contracts/foundation-contract.md` adds two bullets to *Capability catalog from Home Assistant*, one to *Home and Person resources* and one to *Home resources and the Home's AI source*. `../blueprint/release-1-implementation-baseline.md` is 0.45.0.

**Revised 2026-12-29 (a device or service chosen once appears through the Framework, rules in Setup and current values in Overview, and learned behavior, DL-248; Owner messages of 2026-12-29; Issues #257, #251 and #248).** No new Markdown file. `decision-ledger.md` adds DL-248 and two Part 3 rows. `../contracts/foundation-contract.md` adds *Rules in Setup, current values in Overview*; `../contracts/continuity-contract.md` adds *Household control of learned values*. `../patterns/core-object-experience-standard.md` is 0.9.0. `../blueprint/release-1-implementation-baseline.md` is 0.46.0.

**Revised 2026-12-29 (one card for each capability in Capability permissions, DL-249; Owner message of 2026-12-29; Issue #251).** No new Markdown file. `decision-ledger.md` adds DL-249 and one Part 3 row. `../contracts/foundation-contract.md` and `../patterns/ui-patterns.md` describe the new layout. `../blueprint/release-1-implementation-baseline.md` is 0.47.0.

**Revised 2026-12-29 (the section is named Capability settings and permissions, and each capability explains its settings, DL-250; Owner messages of 2026-12-29; Issue #251).** No new Markdown file. `decision-ledger.md` adds DL-250 and one Part 3 row. `../contracts/foundation-contract.md`, `../contracts/continuity-contract.md` and `../patterns/ui-patterns.md` use the new name. `../blueprint/release-1-implementation-baseline.md` is 0.48.0.

**Revised 2026-12-29 (household energy meters read from Home Assistant, DL-252; Owner message of 2026-12-29; Issue #242).** No new Markdown file. `decision-ledger.md` adds DL-252. `../contracts/foundation-contract.md` adds one bullet to *Home resources and the Home's AI source*. `../patterns/ui-patterns.md` describes the read-only meters card. `../blueprint/release-1-implementation-baseline.md` is 0.50.0.

**Revised 2026-12-29 (the settings a capability starts with, DL-251; Owner messages of 2026-12-29; Issues #251 and #257).** No new Markdown file. `decision-ledger.md` adds DL-251 and one Part 3 row. `../contracts/foundation-contract.md` adds two bullets to *Capability catalog from Home Assistant* and amends the *Function permissions* and *Capability catalog* rows; `../contracts/continuity-contract.md` adds one bullet. `../blueprint/release-1-implementation-baseline.md` is 0.49.0.

**Revised 2026-12-29 (the Home's vocabulary, DL-247 clause 3; Issue #242).** No new Markdown file and no new decision. `../contracts/foundation-contract.md` extends the outdoor sensor bullet of *Capability catalog from Home Assistant*; `../patterns/ui-patterns.md` adds *One vocabulary editor*.

**Revised 2026-12-29 (a Person's own vocabulary, DL-247 clause 2; Issue #248).** No new Markdown file and no new decision. `../patterns/ui-patterns.md` extends *One vocabulary editor* to Person Setup.
Later the same day the contract was brought in line with the built Area and category placement rules (WP-24).
**Revised 2026-12-28 (voice consent and capture for the Person or their caretaker, and no right, no option, DL-245; the Permission Change Impact Review; Owner messages of 2026-12-28; Issues #225 and #267).** No new Markdown file. `decision-ledger.md` adds DL-245. `../contracts/identity-contract.md` adds one bullet to the consent disclosure section. `../patterns/ui-patterns.md` section 35 records the Permission Change Impact Review as built, not Owner accepted, and adds the DL-245 rule. `../blueprint/release-1-implementation-baseline.md` is 0.43.0.

**Revised 2026-12-28 (Owner-approved capability catalog and MS-2 Person Setup boundary, DL-242; Owner messages of 2026-12-28 in the stewardship continuation; Issues #225 and #267).** No new Markdown file. `decision-ledger.md` adds DL-242 and two Part 3 supersession rows (DL-237 clause 1's fixed catalog; DL-240 18 (e)'s allocation of the Person resources and WP-26 to MS-4). `../contracts/foundation-contract.md` adds *Capability catalog from Home Assistant* (BW-REQ-2379 to BW-REQ-2385) and *Home and Person resources* (BW-REQ-2386 to BW-REQ-2389). `../patterns/ui-patterns.md` renames Function permissions to Capability permissions, listed alphabetically. `release-1-capability-delivery-map.md` (0.21.0) and `release-1-implementation-baseline.md` (0.38.0) record it. Registers: `capabilities.json` (CAP-041 readiness partial), `delivery-milestones.json` (CAP-012 and the WP-83 Person Setup part to MS-2; GAP-56 in MS-3), `gaps.json` (GAP-56 allocated to WP-53), `test-requirement-map.json` (renamed settings test). `../../scripts/blueprint/requirements.py` assigns the new sections to CAP-041 and CAP-012. No requirement ID was removed or reused.

**Revised 2026-12-28 (Owner acceptance of the reviewed Core 0.18.0 functionality and the Room Status refinement, DL-241; Owner directive "BEHAVESWELL CORE — RELEASE 1.0 OWNER ACCEPTANCE, UI REFINEMENT, AND CAPABILITY DELIVERY CONTINUATION"; Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-241. `../contracts/foundation-contract.md` adds *Framework-aligned object presentation* (BW-REQ-2371 to BW-REQ-2377) and *Framework-aligned People presentation* (BW-REQ-2378). `../patterns/core-object-experience-standard.md` (0.8.0) records section 14 as Owner accepted and the Room Status refinement. `release-1-capability-delivery-map.md` (0.20.0) and `release-1-implementation-baseline.md` (0.37.0) record it. Registers: `work-packages.json` (DL-241 interim acceptances on WP-24 and WP-21; GAP-54 obligation accepted), `gaps.json` (GAP-54 Owner accepted), `delivery-milestones.json` (MS-1 Room Posture owner result and Framework Places row; MS-2 Framework People row). `../../scripts/blueprint/requirements.py` assigns the new sections to CAP-041 and CAP-021. No requirement ID was removed or reused.

**Revised 2026-12-28 (Framework-aligned object UI correction; Owner directive "BEHAVESWELL CORE — RELEASE 1.0 FRAMEWORK-ALIGNED OBJECT UI CORRECTION"; Issues #225 and #267).** No new Markdown file and no new decision. `../patterns/core-object-experience-standard.md` (0.7.0) records section 14 as implemented for Places and People Overview and Setup in Core 0.18.0 and adds 14.9, the as-built placement. `../patterns/ui-patterns.md` marks *Collapsible Framework sections* implemented. No requirement ID was added, changed or removed; section 14 has no BW-REQ ID because pattern documents are not inventoried.

**Revised 2026-12-28 (Owner-approved consolidated decision reconciliation and implementation alignment, DL-240; Owner directive "BEHAVESWELL CORE — RELEASE 1.0 CONSOLIDATED ARCHITECTURAL DECISION RECONCILIATION AND IMPLEMENTATION ALIGNMENT"; Issues #225, #267 and #223).** No new Markdown file. `decision-ledger.md` adds DL-240 and three Part 3 supersession rows (DL-93's Allow General Questions gate, DL-93's Guest fallback through a Person Extension, DL-239 clause 9's open GAP-55). `../contracts/foundation-contract.md` adds *Capability availability, integration recovery and household guidance* (BW-REQ-2345 to BW-REQ-2353) and *Basic and Advanced Explainability, research and capacity* (BW-REQ-2354 to BW-REQ-2358). `../contracts/identity-contract.md` adds *Voice Identity consent disclosure* (BW-REQ-2359 to BW-REQ-2363). `../contracts/concierge-contract.md` adds *Knowledge Concierge* (BW-REQ-2364 to BW-REQ-2370). `../models/room-configuration.md` removes General Reasoning from the Room capabilities. `../patterns/ui-patterns.md` adds *Seed, Explain, Customize, Preserve* and the *Function information popover*. `open-decision-issue-index.md` closes OD-100. `release-1-capability-delivery-map.md` (0.19.0) and `release-1-implementation-baseline.md` (0.36.0) record it. Registers: `gaps.json` (GAP-44, GAP-49, GAP-50 and GAP-55 resolved; GAP-54 corrected in Core 0.17.0; GAP-56 architecture recorded, unallocated), `capabilities.json` (OD-100 and GAP-55 no longer open), `work-packages.json` (DL-240 on WP-21, WP-22, WP-24, WP-30B, WP-30D, WP-32, WP-76 and WP-83). `../../scripts/blueprint/requirements.py` assigns the new sections to CAP-041, CAP-092 and CAP-042. No requirement ID was removed or reused.

**Revised 2026-12-28 (Owner-approved governance reconciliation, DL-239; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (GOVERNANCE / DOCUMENTATION ONLY); Issue #225).** No new Markdown file and no runtime change. `decision-ledger.md` adds DL-239; it supersedes nothing, so Part 3 is unchanged. `../patterns/core-object-experience-standard.md` (0.6.0) adds section 14 (Framework-aligned collapsible sections for Places and People, Concierge at the top to Foundation at the bottom), resolves L-1, widens the Household scope row with Core Settings ownership, and corrects the People alignment status to Owner accepted (DL-229). `../patterns/ui-patterns.md` adds *Collapsible Framework sections* and the *Permission Change Impact Review*. `../contracts/foundation-contract.md` adds *Household settings, capability eligibility and permission changes* (BW-REQ-2339 to BW-REQ-2344, not started). `release-1-capability-delivery-map.md` (0.18.0) and `release-1-implementation-baseline.md` (0.35.0) record it. Registers: `gaps.json` (GAP-54 defect: no Room Posture selection while Not established; GAP-55 and GAP-56 open decisions), `capabilities.json` (CAP-041 governed by DL-239; GAP-55 open), `work-packages.json` (DL-239 on WP-21, WP-24, WP-25, WP-30B, WP-30D, WP-32, WP-62 and WP-83, with inherited obligations). `../../scripts/blueprint/requirements.py` assigns the new Foundation contract section to CAP-041. No requirement ID was removed or reused.

**Revised 2026-12-27 (Owner-approved household Role, Function, Permission, Guest and Caretaker design, DL-235; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER-APPROVED PRODUCT DESIGN); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-235 and three Part 3 supersession rows (DL-233 clause 1 for the consent operations; DL-234 clause 1's caretaker permission step; DL-71's Guest fallback for function permissions). `../contracts/foundation-contract.md` (People boundary) amends the *Person Setup* and *Delegated access* rows (BW-REQ-2115 and BW-REQ-2123 keep their IDs) and adds *Household roles* and *Function permissions*. `release-1-capability-delivery-map.md` (0.14.0) and `release-1-implementation-baseline.md` (0.31.0) record it. Registers: CAP-025 and CAP-041 governing add DL-235; WP-21 and WP-24 (now IN PROGRESS) authorization, implementation, deviations and retest; MS-2 evidence; test-requirement-map links. The inventory adds BW-REQ-2318 to BW-REQ-2322. No requirement ID was removed or reused.

**Revised 2026-12-27 (Owner-approved Care and responsibility correction, DL-234; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER-APPROVED UI CORRECTION); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-234 and two Part 3 supersession rows (DL-231 clause 6's Requires Caretaker step; DL-232 clause 2 for Minor caretakers of a Person). `../contracts/foundation-contract.md` (People boundary) amends the *Person Setup* and *Caretaker relationships* rows (BW-REQ-2115 and BW-REQ-2300 keep their IDs). `release-1-capability-delivery-map.md` (0.13.0) and `release-1-implementation-baseline.md` (0.30.0) record it. Registers: WP-21 decisions, implementation, deviations and retest; test-requirement-map links renamed and added. No requirement ID was added, removed or reused.

**Revised 2026-12-25 (Owner caretaker authorization model, DL-233; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER DECISION APPROVAL); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-233. `../contracts/foundation-contract.md` (People boundary) amends the *Caretaker relationships* and *Delegated access* rows (BW-REQ-2300 and BW-REQ-2123 keep their IDs). `release-1-capability-delivery-map.md` (0.12.0) and `release-1-implementation-baseline.md` (0.29.0) record it. Registers: CAP-025 governing adds DL-233, readiness implemented and automated verified partial, WP-21 added; WP-21 authorization, requirements, implementation, deviations and retest; inherited obligations on WP-22, WP-24 and WP-72; MS-2 evidence; test-requirement-map links. The inventory adds BW-REQ-2314 to BW-REQ-2317. No requirement ID was removed or reused.

**Revised 2026-12-24 (Owner caretaker correction, DL-232; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE" (OWNER ARCHITECTURAL CORRECTION); Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-232 and two Part 3 rows superseding DL-231 clause 9 (e) (the GAP-51 candidate policy) and the clause 9 (f) note barring a Person who requires a caretaker from being one. `../contracts/foundation-contract.md` (People boundary) amends the *Caretaker relationships* and *Consent* rows (BW-REQ-2300 and BW-REQ-2116 keep their IDs). `release-1-capability-delivery-map.md` (0.11.0) and `release-1-implementation-baseline.md` (0.28.0) record it. Registers: CAP-021 governing adds DL-232; GAP-51 resolved; WP-21 requirements, implementation, deviations and retest; inherited obligations on WP-22, WP-24 and WP-72; MS-2 evidence; test-requirement-map links. The inventory adds BW-REQ-2309 to BW-REQ-2313. No requirement ID was removed or reused.

**Revised 2026-12-24 (Core 0.9.0 WP-21 consent check Owner accepted, DL-230; caretaker direction, DL-231; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE"; Issue #225).** No new Markdown file. `decision-ledger.md` adds DL-230 (acceptance; BW-REQ-1217 accepted at requirement level) and DL-231 (the Owner's caretaker direction, with a supersession row narrowing the DL-57 administrator-proxy sentence). `../contracts/foundation-contract.md` (People boundary) names the Minor and Requires Caretaker designations and adds the caretaker relationship row. `release-1-capability-delivery-map.md` (0.10.0) and `release-1-implementation-baseline.md` (0.27.0) record both. Registers: CAP-021 governing adds DL-231; WP-21 interim acceptance DL-230, requirements, implementation and retest; inherited caretaker obligations on WP-22, WP-24 and WP-72; MS-2 evidence; GAP-43 decided in direction; new GAP-51 (competing caretaker decisions, open); test-requirement-map links for the new tests. The inventory adds BW-REQ-2300 to BW-REQ-2308; BW-REQ-2115's statement gains the designations. No requirement ID was removed or reused.

**Revised 2026-12-24 (WP-21 Person Setup: DL-56 Voice Identity consent and the Person lifecycle coordinator; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE"; Issue #225).** No new Markdown file. `registers/work-packages.json`: WP-21 is IN PROGRESS with its authorization, requirements, Native-First assessment, implementation, deviations and Owner retest list. `registers/capabilities.json`: CAP-021 implemented and automated verified partial (its governing list is unchanged, so no requirement is added). `registers/delivery-milestones.json`: MS-2 evidence adds WP-21 (PARTIAL, E-1 Owner check) and the WP-22 to WP-24 dependencies (BLOCKED). `registers/test-requirement-map.json` links the new frontend tests. `release-1-capability-delivery-map.md` (0.9.0) and `release-1-implementation-baseline.md` (0.26.0) follow; `requirements.json` and `inventory.json` are regenerated.

**Revised 2026-12-24 (Core 0.8.1 WP-20 retest Owner accepted; DL-229; Owner directive "HTBW EXECUTION GROUNDING STANDARD — MANDATORY EXECUTION GOVERNANCE"; Issue #267).** No new Markdown file. `decision-ledger.md` adds DL-229. `release-1-capability-delivery-map.md` (0.8.1) and `release-1-implementation-baseline.md` (0.25.1) record the acceptance. `registers/work-packages.json`: WP-20 interim acceptance (eight requirements) and its remaining acceptance carried into MA-2. `registers/capabilities.json`: CAP-020 readiness partial. `registers/delivery-milestones.json`: MS-2 evidence classified and its authorization recorded. `requirements.json` and `inventory.json` are regenerated.

**Revised 2026-12-22 (Delivery Map approved and MS-1 Places and Foundation engineering delta, DL-221; Owner directive "PRODUCT DELIVERY - BOUNDED IMPLEMENTATION AND CONSOLIDATED ACCEPTANCE PREPARATION"; Issue #226).** No new Markdown file. `decision-ledger.md` adds DL-221. `release-1-capability-delivery-map.md` (0.2.0) records the Owner's approval, the WP-16 reconciliation, the requirements carried to later milestones (new generated block) and the one MA-1 Owner checklist. `registers/delivery-milestones.json` is OWNER APPROVED and gains `carried_requirements`; `scripts/blueprint/delivery.py` places and validates them. `registers/work-packages.json`: WP-16 IN_PROGRESS with its reconciliation and prerequisite WP-13 plus the condition PLACES AUTOMATED VERIFICATION PASSED; WP-15 IN_PROGRESS; WP-10 and WP-15 share the MA-1 session; WP-20 unchanged. `registers/foundation.json` amends BW-REQ-1581 to the DL-162 same-Floor rule (ID kept); `scripts/blueprint/blueprint.py` accepts a ledger decision in the amendment table. `registers/capabilities.json` corrects CAP-011 and CAP-112 readiness to the recorded evidence. `scripts/blueprint/baseline.py` counts a legacy module change as pending only while its package is open (CAP-003 and CAP-006 no longer flagged); `release-1-implementation-baseline.md` 0.18.0. `registers/test-requirement-map.json` links the existing Floor tests. Tests: two P-09 restore tests of the Environmental Primary Authority (BW-REQ-2271; the restart test no longer cites it) and a Floor rename and deletion test (BW-REQ-1575, BW-REQ-1582). No runtime code, requirement ID or acceptance changed.

**Revised 2026-12-19 (six component decisions approved, DL-191 to DL-196; greenfield direction, DL-197; Issue #226).** No new file. The following are revised in place:

- `foundation-decision-package.md` (0.10.0: section 29; section 28 marked superseded);
- `foundation-architecture.md` (section 21 greenfield note; section 25 approval note);
- `ha-dev-clean-baseline.md` (0.4.0), `development-plan.md` (0.2.4) and `asset-intelligence-migration.md` (0.2.1): the greenfield direction and its Production boundary;
- `gaps-and-decisions.md` (0.3.9), `release-reconciliation.md` (CAP-112 row) and `README.md`.

The following registers are updated:

- `foundation.json` and `owner-decisions.json` mark the six decisions OWNER APPROVED (DL-191 to DL-196) and the amendments approved.
- `capabilities.json` resolves CAP-112 to R1-FOUNDATION.
- `gaps.json` records the gaps resolved.

`../contracts/foundation-contract.md` gains *Foundation platform contracts*, which generates BW-REQ-2043 to BW-REQ-2232. `../contracts/room-configuration-contract.md` amends one paragraph. `decision-ledger.md` gains DL-191 to DL-197 and the DL-191 – DL-197 annotation. No runtime code changed, and DEC-24 is not approved.

**Revised 2026-12-19 (DEC-05 approved, DL-190; Issue #226).** No new file. The following are revised in place:

- `authorization-restore-integrity.md`: Owner-approved status, Owner ruling, section 18 traceability;
- `foundation-decision-package.md` (0.8.0: section 27);
- `foundation-architecture.md` (section 14 note);
- `gaps-and-decisions.md` (0.3.8).

`foundation.json` and `owner-decisions.json` mark DEC-05 OWNER APPROVED (DL-190), and `gaps.json` marks GAP-39 resolved at the contract level. `../contracts/operational-trust-contract.md` gains *Authorization restore integrity*, which generates BW-REQ-2005 to BW-REQ-2042. `decision-ledger.md` gains DL-190. No runtime code changed, and DEC-24 is not approved.

**Revised 2026-12-19 (Owner restore model, DL-189; Issue #226).** No new file. The following are revised in place:

- `authorization-restore-integrity.md` (0.2.0: sections 0, 4.1, 9, 13 and 16);
- `foundation-decision-package.md` (0.7.0: section 26);
- `foundation-architecture.md` (section 14 note);
- `gaps-and-decisions.md` (0.3.7).

`foundation.json` (DEC-04 and DEC-05 statements, DEC-05 tests and unknowns), `owner-decisions.json` and `gaps.json` (GAP-39) are updated, and `decision-ledger.md` gains DL-189. No ADR, contract, application code, App or test changed. No requirement was added, and DEC-24 is not approved.

**Revised 2026-12-19 (authorization restore integrity, DL-188; Issue #226).** Adds `authorization-restore-integrity.md` (0.1.0). The following are revised in place:

- `identity-evidence-privacy-reconciliation.md` (0.2.0: CA-2 and TR-1 to TR-7 superseded);
- `foundation-decision-package.md` (0.6.0: section 25);
- `foundation-architecture.md` (section 14 note);
- `gaps-and-decisions.md` (0.3.6: GAP-39).

`foundation.json` (DEC-05, X-6, RM-9), `owner-decisions.json` and `gaps.json` (GAP-39, GAP-45, GAP-49) are updated, and `decision-ledger.md` gains DL-188. No ADR, contract, application code, App or test changed. No requirement was added, and DEC-24 is not approved.

**Revised 2026-12-19 (identity-evidence privacy reconciliation, DL-187; Issue #226).** Adds `identity-evidence-privacy-reconciliation.md` (0.1.0); `foundation-decision-package.md` (0.5.0: section 24), `foundation-architecture.md` (0.9.0: sections 8 and 14 notes) and `gaps-and-decisions.md` (0.3.5: GAP-39 to GAP-50; GAP-38 reconciled) are revised in place; `foundation.json` (two proposed People boundary rows, X-6, unknowns), `owner-decisions.json` and `gaps.json` are updated. `decision-ledger.md` gains DL-187. No ADR, contract, application code, App or test changed; no requirement added; DEC-24 is not approved.

**Revised 2026-12-19 (Foundation acceptance preparation, DL-186; Issue #226).** `foundation-decision-package.md` (0.4.0: requirement split applied in section 17; sections 19 to 22 updated; section 23, the integrated DEC-24 approval package, added), `foundation-architecture.md` (0.8.0: RD-4 and RD-5 as directed; WP-76), `gaps-and-decisions.md` (0.3.4: GAP-38 added), `development-plan.md` (0.2.3: WP-76) and the generated documents are revised in place; `requirements.json` gains BW-REQ-1984 to BW-REQ-2004 (2,004 active; split pinned in `requirements.py`); `foundation.json`, `owner-decisions.json`, `work-packages.json`, `capabilities.json` and `gaps.json` are updated. `decision-ledger.md` gains DL-186. No ADR, contract, application code or App changed; DEC-24 is not approved.

**Revised 2026-12-19 (optional Explainability App, DL-185; Issue #226).** `foundation-architecture.md` (0.7.0: section 25 rewritten for Core reconstruction and the optional App; section 26, the Specialized App Standard, added), `foundation-decision-package.md` (0.3.0: DEC-09 revised again; LA-7; section 22 added; sections 15, 17, 19 to 21 updated), `diagrams.md` (0.6.0: VIEW-E, VIEW-F and VIEW-R), `gaps-and-decisions.md` (0.3.3: GAP-37 added, GAP-18 updated), `development-plan.md` (0.2.2: WP-30) and the generated documents are revised in place; `foundation.json`, `owner-decisions.json`, `work-packages.json` and `gaps.json` are updated. `decision-ledger.md` gains DL-185 and its notes. Requirement identifiers, statements and counts unchanged. No ADR, contract, code, App, icon or test changed; nothing is approved.

**Revised 2026-12-19 (Foundation directions, DL-184; Issue #226).** `foundation-decision-package.md` (0.2.0: DEC-04 and DEC-09 revised to the Owner directions; ledger amendment table LA-1 to LA-6; sections 15 to 21 added), `foundation-architecture.md` (0.6.0: section 25, Explainability evidence memory), `diagrams.md` (0.5.0: VIEW-F and VIEW-R revised), `gaps-and-decisions.md` (0.3.2), `development-plan.md` (WP-30 split proposed) and `README.md` are revised in place; `foundation.json`, `owner-decisions.json`, `work-packages.json`, `gaps.json` and the generated requirement registers are updated (16 identity-contract requirement statements relabelled; IDs and counts unchanged). `decision-ledger.md` gains DL-184 and its notes. No ADR, contract, code or test changed; nothing is approved.

**Revised 2026-12-16 (Foundation decision package; Issue #226).** Adds `foundation-decision-package.md`
(Deliverable 17, PROPOSED; generated from the new `resolution` section of `foundation.json`): Group A
(Stores, cross-store consistency, corruption, removal matrix, recovery adaptation, People boundary),
Group B (Explainability durability and failure policy, IF-11 review, automation catalog), Group C, the
eight amendments with current and proposed text, and exact approval statements. DEC-03 is revised to two
configuration Stores. `diagrams.md` (VIEW-E, VIEW-G, VIEW-J, VIEW-K, VIEW-M revised; VIEW-Q, VIEW-R new),
`foundation-architecture.md`, `ha-dev-clean-baseline.md`, `development-plan.md`, `master-architecture.md`,
`owner-decision-package.md` (generated section 5) and `README.md` are revised in place. No ledger entry,
ADR, contract, code or test changed; nothing is approved.

**Revised 2026-12-16 (Foundation architecture; Issue #226).** Adds `foundation-architecture.md`
(Deliverable 16, PROPOSED for Owner decision DEC-24; its tables are regenerated from the new register
`foundation.json` and from `requirements.json`, which gains a requirement class and architecture
coverage per requirement). `diagrams.md` (VIEW-C, VIEW-E, VIEW-F, VIEW-M, VIEW-P),
`ha-dev-clean-baseline.md`, `gaps-and-decisions.md`, `owner-decision-package.md` (section 5 is now
generated from `owner-decisions.json`; DEC-24 added), `development-plan.md`, `master-architecture.md` and
`README.md` are revised in place; `gaps.json` gains GAP-34. No ledger entry, ADR or contract changed and
nothing is approved.

**Revised 2026-12-16 (Requirements Baseline, DL-181 and DL-182; Issue #226).** Adds the generated
`requirements-baseline.md` and the generated, non-authoritative `requirements-inventory.html` (an HTML
view, not Markdown), and the registers `requirements.json` (the authoritative BW-REQ identifiers),
`functions.json`, `test-requirement-map.json` and `issue-traceability.json`. `README.md`,
`development-plan.md`, `master-architecture.md` and `owner-decision-package.md` are revised in place.

**Revised 2026-12-16 (Request Classification Gate, DL-180; Issue #226).** `README.md` and
`release-reconciliation.md` are revised in place. The registers gain the release class
NOT-RELEASE-BOUND, request classes by release class and by gap kind, research outcome states, and
traceability categories in `inventory.json`. No release assignment changed and no file was added.

| File | Status | Disposition |
|---|---|---|
| `docs/blueprint/README.md` | Operational — PROPOSED | **New** 2026-12-15. Blueprint index, executive overview (Deliverable 14), coverage report, Owner-gate assessment, continuation plan. Marks the blueprint INCOMPLETE |
| `docs/blueprint/master-architecture.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverable 1: responsibility model, native ownership, data, Explainability, External Storage database evaluation, Communication, identity, automation interfaces, removal, recovery, failure matrix, performance measures, operations, Native-First and Gold findings |
| `docs/blueprint/diagrams.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverable 2: Mermaid views VIEW-A – VIEW-P with status legend |
| `docs/blueprint/scenarios.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverable 6: SCN-01 – SCN-14 sequence diagrams. Canonical scenarios remain in `docs/scenarios/` |
| `docs/blueprint/development-plan.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverables 3, 7, 9, 13: proposed release mapping, phases, critical path, readiness model, verification plan, staged enforcement |
| `docs/blueprint/gaps-and-decisions.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverables 4 and 10: conflicts, gaps, Owner approval sequence. Records no Owner decision |
| `docs/blueprint/asset-intelligence-migration.md` | Operational — PROPOSED | **New** 2026-12-15. Deliverable 11; nothing migrated |
| `docs/blueprint/ha-dev-clean-baseline.md` | Operational | **New** 2026-12-15. Deliverable 12; 0.5.0 (2026-12-20): DEC-16 decided (DL-201), reset not performed |
| `docs/blueprint/release-reconciliation.md` | Operational — PROPOSED | **New** 2026-12-15 (release reconciliation). Corrected GAP-01; evidence-based Release 1.0 baseline; Release 2.0 deferrals (Extended Intelligence, Advanced Analytics); Release 3.0 extension boundaries; exploratory material; reconciliation of the first draft's counts and 55 warnings; revised DEC-01 package. Records no roadmap as accepted |
| `docs/blueprint/requirements-baseline.md` | Operational — generated | **New** 2026-12-16 (DL-181). Generated summary of the Requirements Baseline and Release Delivery Inventory: totals, functions and features, Release 1.0 status, Release 2.0 and its Foundation dependencies, Release 3.0, Gold release blockers, tests, definition gaps, open issues by feature, development order, Asset Intelligence absorption, coverage limits. Regenerated by `scripts/blueprint/blueprint.py inventory`; the registers prevail |
| `docs/blueprint/foundation-architecture.md` | Operational — PROPOSED | **New** 2026-12-16 (Deliverable 16). Recommended Foundation architecture for Owner decision DEC-24: responsibilities FR-01 – FR-21, Native-First assessment with current official sources, Core configuration persistence across the whole product (DEC-03), data lifecycle separation, Explainability storage split (DEC-09), identity and authorization, Communication, automation outputs, Asset absorption boundary, Release 2.0 and 3.0 boundaries, removal and failure, Gold/Platinum assessment, cross-capability impact, requirements architecture coverage, decision packages, proposed sequence, reuse/refactor/retire. Generated tables from `foundation.json`. Records no Owner decision |
| `docs/blueprint/foundation-decision-package.md` | Operational — PROPOSED | **New** 2026-12-16 (Deliverable 17). Resolutions of DEC-03, DEC-04, DEC-05, DEC-08, DEC-09, DEC-10 and DEC-12 for Owner decision, with Group C readiness for DEC-24, the eight amendments with current and proposed text, and exact approval statements. Generated tables from `foundation.json`. Records no Owner decision |
| `docs/blueprint/authorization-restore-integrity.md` | Operational — Owner-approved (DEC-05, DL-190) | **New** 2026-12-19 (Owner direction DL-188, Issue #226). Proposed GAP-39 contract. It covers:<br>• verified Home Assistant backup and restore behaviour;<br>• the restore marker, the Connected Storage revocation reference and the reconciliation gate;<br>• the comparison by stable authorization identity, reconciliation states A to H and reuse of the revocation lifecycle;<br>• Voice Evidence, Explainability and Core-only behaviour, and household notices;<br>• 15 security acceptance scenarios, rejected alternatives and Owner approval wording.<br>It supersedes TR-1 to TR-7, records no Owner decision and authorizes no implementation. **Revised 2026-12-19 (0.2.0, DL-189):** adds the Owner restore model, the Voice Evidence implementation verification and gaps G-1 to G-3, the reference necessity per authorization class, scenarios 16 to 19 and the acceptance-criteria map | — |
| `docs/blueprint/identity-evidence-privacy-reconciliation.md` | Operational — PROPOSED | **New** 2026-12-19 (Owner direction DL-187, Issue #226). Reconciles identity-evidence privacy, consent and authorization with the accepted architecture: requirement traceability, enrollment authorization, device consent, Explainability attribution and access, consent lifecycle, backup and restore, UI placement, open decisions GAP-41 to GAP-50, legal research summary with its limits, DEC-24 impact and proposed contract amendments CA-1 to CA-6. Records no Owner decision; makes no compliance claim |
| `docs/blueprint/owner-decision-package.md` | Operational — PROPOSED | **New** 2026-12-15 (release reconciliation). Analysis of every Owner decision (DEC-01 – DEC-23) and a justified sequence; GAP-02 and GAP-13 terminology findings; Explainability storage evidence for DEC-09. Records no Owner decision |
| `docs/blueprint/foundation-conformance-evidence.md` | Operational — Owner accepted (DL-226) | **New** 2026-12-22 (WP-17, Issue #238, DL-210); accepted 2026-12-23 (DL-226). Per-requirement conformance verdicts for CAP-013 (BW-REQ-0001 to BW-REQ-0044, BW-REQ-2043) against foundation-contract.md and the approved Foundation architecture, with the tests that verify each; observations C-1 (terminology) and C-2 (Gold record). Records no Owner decision; awaiting Owner acceptance | — |
| `docs/blueprint/slice-2-decision-preparation.md` | Operational — PROPOSED | **New** 2026-12-22 (Owner direction, Issue #238 context). Preparation of the existing DEC-13, DEC-15 and DEC-07 packages: exact unresolved Owner choices, current implementation facts and effect on WP-11, WP-12, WP-14 and WP-15. Approves nothing. 0.2.0 (2026-12-22, after DL-213): items A to I per decision, with exact approval wording. 0.3.0 (2026-12-22): official-rule verification for DEC-07, per-option detail for DEC-13, DEC-15 overflow analysis | — |

---

## Summary

Verified against the working tree: **186 Markdown files, 0 unclassified**, at the 2026-08 refoundation
baseline. **Updated 2026-10-13**: two new documents were added by the 2026-10 AI, Natural Interaction,
and Household Knowledge Architecture Review (#188), each banner-marked **Active — subordinate** (not
Canonical) because each is recorded pending formal acceptance review at **Issue #188** and is not yet
authoritative — see the rows above for `adr-household-knowledge-provider-governance.md` and
`adr-generated-behavior-authoring-governance.md`. No file was deleted or reclassified; the counts
below reflect that addition only and are not a full recount of the register.

**Also updated 2026-10-13**: `docs/reference-home/` (previously untracked, 18 pre-existing discovery
files plus 15 new production-behavior-preservation files, 33 total) is now registered under section 14
above, all banner-marked **Operational — discovery/evidence artifact**. None are Canonical; none amend
any accepted ADR, contract, model, or decision-ledger entry. This addition is not reflected in the
186-file/56-canonical baseline counts below, consistent with the #188 precedent immediately above.

**Updated 2026-10-14**: one new document was added by the 2026-10 Home Identity and Home Intelligence
Architecture Review (#191), banner-marked **Active — subordinate** (not Canonical) because it is
recorded pending formal acceptance review at **Issue #191** and is not yet authoritative — see the row
above for `adr-home-identity-and-home-intelligence-governance.md`. No file was deleted or reclassified;
the counts below reflect this addition only, consistent with the #188 precedent above.

**Correction recorded 2026-10-27 (during the OD-67/#132 remediation):** Issue #191 actually recorded a
PASS formal acceptance review on **2026-10-14** — the same day the document above was added — but this
was never propagated into this register, the decision ledger, or the ADR's own banner until now. **No
new review occurred; this is a bookkeeping correction only.**
`adr-home-identity-and-home-intelligence-governance.md` is reclassified **Canonical ADR**, accepted as
**DL-84**, **DL-85**, and **DL-86**. The counts below reflect one reclassification (Active —
subordinate → Canonical ADR, net zero to Total classified; −1 to Active — subordinate, +1 to new
canonical documents and Canonical total).

**Updated 2026-10**: one new document was added by the 2026-10 Reference Home Network Segmentation and
Stable Endpoint Identity Architecture Review (#195), initially banner-marked **Active — subordinate**
(not Canonical) while recorded pending formal acceptance review at **Issue #195**. **Issue #195
subsequently recorded a PASS formal acceptance review (2026-10-27)**, and
`adr-stable-endpoint-identity-and-network-boundary-independence.md` is reclassified **Canonical ADR**
accordingly — see the row above. No file was deleted; the counts below reflect one reclassification
(Active — subordinate → Canonical ADR, net zero to Total classified).

**Updated 2026-10**: one new document was added by the 2026-10 Decoupled Voice Interaction Capability
Architecture Review (#198), initially banner-marked **Active — subordinate** (not Canonical) while
recorded pending formal acceptance review at **Issue #198**. **Issue #198 subsequently recorded a PASS
formal acceptance review (2026-10-26)**, and `adr-decoupled-voice-interaction-capability-architecture.md`
is reclassified **Canonical ADR** accordingly — see the row above. **One further new document** was
added by the resulting Foundation Room Interaction Roles implementation-readiness specification work,
`foundation-room-interaction-roles-specification.md`, banner-marked **Active — subordinate** (a
specification operationalizing accepted architecture, not itself constitutional); **this document
subsequently received its own Owner Acceptance Review PASS (2026-10-26, Issue #199, closed)** after one
remediation, and remains classified **Active — subordinate** (a specification, not a constitutional
document, regardless of its own acceptance). **One further new document** was added by the Performance-
Aware Voice Processing implementation-readiness specification work, `performance-aware-voice-processing-specification.md`,
also banner-marked **Active — subordinate**, **pending its own owner acceptance review (Issue #200,
open)** — *subsequently Owner Acceptance Review PASS (2026-10-26) and closed as accepted (2026-12-01)*. No file was deleted; the counts below reflect one reclassification (Active — subordinate →
Canonical ADR, net zero to the Active — subordinate count) and two additions (the two new specification
documents, +2 to both Active — subordinate and Total classified).

**Updated 2026-10-27**: one new document, `architecture-backlog-execution-standard.md`, was added to
record the durable backlog work-selection method established by the current architecture-backlog
sequencing review (Epic #147). Banner-marked **Operational**; it creates no authority, decides nothing,
and is not itself subject to owner acceptance review. The counts below reflect this one addition
(+1 to both Operational and Total classified).

**Updated 2026-10-28**: one new document, `adr-governed-record-persistence-mechanism.md`, was added,
drafting **DL-92** pending formal acceptance review at **Issue #76** (**OD-01**'s persistence-mechanism
residual). Banner-marked **Active — subordinate** (drafted, not yet constitutional). The counts below
reflect this one addition (+1 to both Active — subordinate and Total classified).

**Updated 2026-10-27 (continued), Issue #76 formal acceptance review PASS**:
`adr-governed-record-persistence-mechanism.md` is reclassified **Canonical ADR**, accepted as **DL-92**,
closing **OD-01** (DL-31, DL-92). The counts below reflect one reclassification (Active — subordinate
→ Canonical ADR, net zero to Total classified; −1 to Active — subordinate, +1 to new canonical
documents and Canonical total).

**Updated 2026-10-27 (continued)**: one new document, `adr-reasoning-provider-strategy.md`, was added,
drafting **DL-93** pending formal acceptance review at **Issue #132** (**OD-67**'s reasoning-provider
strategy). Banner-marked **Active — subordinate** (drafted, not yet constitutional). The counts below
reflect this one addition (+1 to both Active — subordinate and Total classified).

**Updated 2026-10-27 (continued), bookkeeping correction**: `adr-home-identity-and-home-intelligence-governance.md`
is reclassified **Canonical ADR**, as recorded above (Issue #191 formal acceptance review PASS,
2026-10-14; propagation delayed, no re-review). The counts below reflect one reclassification (Active
— subordinate → Canonical ADR, net zero to Total classified; −1 to Active — subordinate, +1 to new
canonical documents and Canonical total).

**Updated 2026-10-27 (continued), Issue #132 formal acceptance review PASS**:
`adr-reasoning-provider-strategy.md` is reclassified **Canonical ADR**, accepted as **DL-93**,
closing **OD-67**. The counts below reflect one reclassification (Active — subordinate → Canonical
ADR, net zero to Total classified; −1 to Active — subordinate, +1 to new canonical documents and
Canonical total).

**Updated 2026-11-05, Issue #206 formal acceptance review PASS (Home Steward Product/Domain
Definition and Boundary, DL-131)**: one new document, `adr-home-steward-product-boundary.md`, is added
as **Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). Alongside the same review, `adr-household-knowledge-provider-governance.md` completed its
own outstanding formal acceptance review (Issue #188, DL-81, PASS) and is reclassified **Canonical
ADR** (Active — subordinate → Canonical ADR, net zero to Total classified; −1 to Active — subordinate,
+1 to new canonical documents and Canonical total). `decision-trace.md` and `glossary.md` (both
already Canonical) are revised in place, not reclassified. **DL-80** and **DL-83** (and their own
documents, `concierge-contract.md` §7 and `adr-generated-behavior-authoring-governance.md`) are
**not** part of this update and remain Active — subordinate, pending #188 alone.

**Updated 2026-11-05 (continued), Issue #85 formal acceptance review PASS (Preservation Hold
Governance, DL-132)**: one new document, `adr-preservation-hold-governance.md`, is added as
**Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). `temporal-record.md`, `operational-trust.md`, `privacy.md`, `connected-storage.md`,
`decision-trace.md`, and `stewardship.md` (all already Canonical) are revised in place, extending their
existing Preservation Hold sections and correcting one stale OD-39/OD-36 cross-reference in
`privacy.md`; none is reclassified.

**Updated 2026-11-05 (continued), Issue #82 formal acceptance review PASS (Deletion Versus
Preservation Reconciliation, DL-133)**: one new document,
`adr-deletion-versus-preservation-reconciliation.md`, is added as **Canonical ADR** from creation (+1
to new canonical documents, +1 to Canonical total, +1 to Total classified). `temporal-record.md`,
`operational-trust.md`, `privacy.md`, `connected-storage.md`, and `decision-trace.md` (all already
Canonical) are revised in place, extending their existing deletion/preservation sections and resolving
the remaining bare `**OD-36**` cross-references to `**DL-133**`; none is reclassified.

**Updated 2026-11-05 (continued), Issue #87 formal acceptance review PASS (Incident and Case Object
Model, DL-134)**: one new document, `adr-incident-and-case-object-model.md`, is added as **Canonical
ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`temporal-record.md`, `explainability.md`, and `glossary.md` (all already Canonical) are revised in
place, adding the *Incident scope* section/term and resolving the Episode 9 category-15/17 mapping;
`open-decision-issue-index.md` is updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #86 formal acceptance review PASS (Evidence Package
Governance, DL-135)**: one new document, `adr-evidence-package-governance.md`, is added as **Canonical
ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`temporal-record.md`, `operational-trust.md`, `privacy.md`, `connected-storage.md`, and
`decision-trace.md` (all already Canonical) are revised in place, replacing the Evidence Package
section/rows with the full DL-135 resolution and resolving remaining bare `**OD-40**` cross-references
to `**DL-135**`; `connected-storage.md` additionally resolves stray stale `**OD-39**`/`**OD-36**`
cross-references (already resolved as **DL-132**/**DL-133**) found in the same pass;
`open-decision-issue-index.md` is updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #78 formal acceptance review PASS (Data Portability and
Erasure Mechanics, DL-136)**: one new document, `adr-data-portability-and-erasure-mechanics.md`, is
added as **Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to
Total classified). `temporal-record.md`, `operational-trust.md`, `privacy.md`, `connected-storage.md`,
`decision-trace.md`, `home-assistant-boundary.md`, `explainability.md`, and `glossary.md` (all already
Canonical) are revised in place, adding the *Portability Export* and *Erasure* sections/terms and the
Temporal Portability Contract, and resolving stray stale `**OD-39**`/`**OD-09**` cross-references
(already resolved as **DL-132**/this decision) found in the same pass; `open-decision-issue-index.md`
is updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #77 formal acceptance review PASS (Explainability
Persistence, Origins, and Retention, DL-137)**: one new document,
`adr-explainability-persistence-and-retention.md`, is added as **Canonical ADR** from creation (+1 to
new canonical documents, +1 to Canonical total, +1 to Total classified). `temporal-record.md`,
`operational-trust.md`, `privacy.md`, `connected-storage.md`, `decision-trace.md`, and `explainability.md`
(all already Canonical) are revised in place, adding the Decision Trace/Explainability Record
distinction, the `outcome_generated`/`on_demand_decision_trace` origins, the SQLite persistence-
technology decision, the Connected Storage/Backup-growth boundary, and the household-configured
retention model; `open-decision-issue-index.md` is updated; one new governed issue (HTBW
Structured Data Persistence Placement Review) is filed separately and is not itself a canonical
document; none is reclassified.

**Updated 2026-11-05 (continued, same day), targeted Owner clarification to accepted DL-137 (Issue
#77)**: no new document is created and no count changes. `adr-explainability-persistence-and-retention.md`,
`decision-ledger.md`, `decision-trace.md`, `privacy.md`, `operational-trust.md`, `temporal-record.md`,
and `open-decision-issue-index.md` are each revised in place to correct DL-137's retention holding —
retention is fully household-configured with no independent numeric architectural floor or ceiling,
and DL-76's Action-Risk Classes classify action consequence only, never Explainability retention
duration. DL-137 remains the same accepted decision, amended in place per repository convention; none
is reclassified.

**Updated 2026-11-05 (continued), Issue #118 formal acceptance review PASS (Communication Retention
Governance, DL-138)**: one new document, `adr-communication-retention-governance.md`, is added as
**Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). `communication.md`, `privacy.md`, `operational-trust.md`, and `glossary.md` (all already
Canonical) are revised in place, adding the Communication Content/Metadata classification, the
independent household-configured retention model (applying the corrected DL-137 philosophy), the
Category/Urgency retention boundary, and the Explainability-reference non-extension rule;
`open-decision-issue-index.md` is updated; a stale pre-amendment-DL-137 dependency-evidence comment on
#118 is corrected via issue comment, not by rewriting this register; Issue #207 remains open and
unexecuted; none is reclassified.

**Updated 2026-11-05 (continued), Issue #148 formal acceptance review PASS (Person-to-External-Resource
Association Ownership, DL-139)**: one new document, `adr-person-to-external-resource-association-ownership.md`,
is added as **Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to
Total classified). `person-and-identity.md`, `foundation-contract.md`, `continuity.md`,
`continuity-contract.md`, `continuity-use-cases.md`, `glossary.md`, and
`adr-home-identity-and-home-intelligence-governance.md` (all already Canonical) are revised in place:
naming Foundation in the previously-unassigned Person-extension row, confirming the shared
External-Resource Association shape is satisfied by both the Home-scoped (DL-115) and Person-scoped
(DL-139) assignments, updating Use Case 6 from U to A and the related Use Case 2/4 rows, and resolving
stale "OD-77 remains open" cross-references found in `foundation-contract.md`,
`adr-home-identity-and-home-intelligence-governance.md`, and this register's own DL-84–86 row;
`open-decision-issue-index.md` and `decision-ledger.md` are updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #80 formal acceptance review PASS (Explainability Presentation
— Assist as the Canonical Household-Facing Interaction Path, DL-140)**: one new document,
`adr-explainability-presentation-and-assist-interaction-path.md`, is added as **Canonical ADR** from
creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`decision-trace.md`, `explainability.md`, `operational-trust.md`, `privacy.md`, `concierge-contract.md`,
and `glossary.md` (all already Canonical) are revised in place: adding the **Explainability Projection**
term, naming Assist as the canonical household-facing Explainability interaction path and Companion
App/dashboard/kiosk/voice as its endpoints, stating the endpoint-contributes-context-not-authority
non-equations, and extending the existing Presentation decision field to cover endpoint/modality
eligibility for Explainability requests specifically — no new recorded-outcome field is created;
`open-decision-issue-index.md` and `decision-ledger.md` are updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #116 formal acceptance review PASS (Household Inbox Projection
Semantics, DL-141, closed as part of the Assist Interaction Governance Sweep)**: one new document,
`adr-household-inbox-projection-semantics.md`, is added as **Canonical ADR** from creation (+1 to new
canonical documents, +1 to Canonical total, +1 to Total classified). `communication.md`,
`glossary.md`, and `concierge-contract.md` (all already Canonical) are revised in place: stating the
Communications-only scope, request-centric no-cache refresh, Assist access path, per-requester
scoping, viewing/acknowledgement distinction, filtered-item behavior, and not-itself-a-Delivery-Surface
holding; a stray `communication.md` cross-reference (a tie-break configuration-surface follow-on
loosely "tracked under OD-47") is corrected to note it is not resolved by DL-141;
`open-decision-issue-index.md` and `decision-ledger.md` are updated; none is reclassified.

**Updated 2026-11-05 (continued), Issue #112 formal acceptance review PASS (Communication Object
Persistence and Home Assistant Representation, DL-142)**: one new document,
`adr-communication-object-persistence.md`, is added as **Canonical ADR** from creation (+1 to new
canonical documents, +1 to Canonical total, +1 to Total classified). `communication.md`,
`adr-resident-communication-and-delivery-separation.md`, `home-assistant-boundary.md`, and
`connected-storage.md` (all already Canonical) are revised in place: stating the lifecycle-based
durability rule, the persisted Content/Metadata field set (consuming **DL-138** unchanged), the
source-reference-not-copy boundary, the direct **DL-92** persistence-mechanism consumption with no
Communication-specific exception, the **#207** non-preemption, the native-HA-representation-as-
projection restatement, and the full delivery-mechanism matrix; `adr-resident-communication-and-
delivery-separation.md`'s own pre-**DL-92** "Connected-storage implications" section and several stale
rows in its "Open decisions" table (OD-47, OD-49, OD-51, OD-52, OD-56, OD-58, each since independently
closed) are reconciled in the same pass; `open-decision-issue-index.md` and `decision-ledger.md` are
updated; none is reclassified.

**Updated 2026-11-06, Issue #174 formal acceptance review PASS (Vocabulary Change and Term-Withdrawal
Consequences, DL-143)**: one new document, `adr-vocabulary-change-and-withdrawal-consequences.md`, is
added as **Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to
Total classified). `contextual-vocabulary.md`, `contextual-vocabulary-contract.md`,
`adr-room-configuration-ownership.md`, `continuity.md`, `decision-trace.md`,
`failure-and-degradation.md`, `why-did-this-happen.md`, `home-assistant-boundary.md`,
`concierge-contract.md`, and `glossary.md` (all already Canonical) are revised in place: stating the
immediate-change rule for term change/replacement/retargeting/withdrawal, the current-versus-historical
vocabulary distinction, the historical-evidence-never-executes rule (consuming amended **DL-137**'s
on-demand origin and Historical/Effective Scope), the never-rewrite-household-artifacts restatement, the
Continuity semantic-target-versus-broken-reference distinction, the conservative wake-word-sub-question
closure preserving Issue #146 item 11 unchanged, and a new Scenario 64 worked example; two stale
cross-references found and corrected in the same pass (`contextual-vocabulary.md`'s Open Decisions table
and `adr-room-configuration-ownership.md`'s own Open-decisions line each still listed the already-closed
**OD-13** as open); `open-decision-issue-index.md` and `decision-ledger.md` are updated; none is
reclassified.

**Updated 2026-11-06 (continued), Issue #168 formal acceptance review PASS (Voiceprint Gallery Structure
Under Channel Diversity, DL-144)**: one new document,
`adr-voiceprint-gallery-structure-under-channel-diversity.md`, is added as **Canonical ADR** from
creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`person-and-identity.md`, `identity-contract.md`, `adr-wyoming-compatible-voice-evidence-runtime.md`,
`operational-trust.md`, and `glossary.md` (all already Canonical) are revised in place: stating that each
Person has exactly one governed Voiceprint Identity Profile (Alternative D), channel diversity as
evidence provenance/quality context only (never identity or authorization), the governed-semantics-
versus-physical-representation boundary (no mandated aggregation algorithm), the known/unknown-channel
runtime-comparison rule, the voiceprint-comparison-scope clarification (voice-assistant-endpoint
interactions requiring speaker identity from voice evidence, never a redundant check atop an
already-authenticated session), and a new **Voiceprint (DL-144)** glossary entry; three stale
cross-references found and corrected in the same pass (`adr-wyoming-compatible-voice-evidence-runtime.
md`'s §32 Open-decisions table still listed **OD-06** and **OD-07** as "Engaged, not resolved," both
independently closed as **DL-56** and **DL-120**); `open-decision-issue-index.md` and
`decision-ledger.md` are updated, including a refreshed readiness check confirming **#175**/**OD-87**
now has zero remaining blockers; none is reclassified.

**Updated 2026-11-06 (continued), Issue #208 formal acceptance review PASS (Voice Identity Enrollment
Evidence Retention, Voiceprint Regeneration, and Breaking Encoder Compatibility Governance, DL-145)**:
one new document, `adr-voice-identity-enrollment-evidence-retention-and-regeneration.md`, is added as
**Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). `person-and-identity.md`, `identity-contract.md`,
`adr-wyoming-compatible-voice-evidence-runtime.md`,
`adr-voiceprint-gallery-structure-under-channel-diversity.md`, `privacy.md`, `connected-storage.md`,
`failure-and-degradation.md`, `communication.md`, and `glossary.md` (all already Canonical) are revised
in place: stating the household Option A/B enrollment-evidence retention policy (chosen before
enrollment, persisting across updates), the household-policy-versus-Person-consent separation, strict
purpose limitation, the Voiceprint Compatibility Contract concept, the Breaking Identity Update
classification and compelling-reason release gate, pre-migration Person classification, safe migration
ordering preserving **DL-144**, administrator-acknowledgement-versus-consent distinction, required
Communications, backup/erasure honesty, and a new declared Connected Storage artifact class (satisfying
the existing 19-point checklist, extending rather than replacing the existing zero-default-retention
enrollment-sample row); three new glossary entries (**Voice Identity Encoder Migration Policy**,
**Voiceprint Compatibility Contract**, **Breaking Identity Update**); one stale/overtaken statement
found and corrected in the same pass (`privacy.md`'s Preservation Hold section's "because those were
never stored" claim, no longer universally true now that Option A retention exists);
`open-decision-issue-index.md` and `decision-ledger.md` are updated, including a refreshed readiness
check confirming **#175**/**OD-87**'s prerequisite is now resolved; none is reclassified.

**Updated 2026-11-06 (continued), Issue #175 formal acceptance review PASS (Identity Artifact
Invalidation as a Governed Household Event, DL-146)**: one new document,
`adr-identity-artifact-invalidation-as-a-governed-household-event.md`, is added as **Canonical ADR**
from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`person-and-identity.md`, `identity-contract.md`, `failure-and-degradation.md`, `communication.md`,
`operational-trust.md`, and `glossary.md` (all already Canonical) are revised in place: stating that
**OD-87** applies only to Persons **DL-145** classifies manual-re-enrollment-required (correcting the
issue's own superseded "every enrolled Person must enrol again" premise), Voiceprint unavailability as
a **DL-41** capability outcome only, Companion-App/transcription independence, the unidentified-speaker
migration-status non-disclosure rule, the governed Communication requirement (**DL-142**, Category
System), the consent-survival rule (**DL-56**), the per-Person/household completion model reusing
**DL-52**'s pattern, and responsibility-boundary naming; one stale cross-reference found and corrected
in the same pass (`person-and-identity.md`'s Identity history section repeated the same "because those
were never stored" claim already corrected once in `privacy.md` during **DL-145**); `open-decision-
issue-index.md` and `decision-ledger.md` are updated; none is reclassified.

**Updated 2026-11-06 (continued), Issue #169 formal acceptance review PASS (Multi-Speaker Evidence and
Speaker Plurality, DL-147)**: one new document,
`adr-multi-speaker-evidence-and-speaker-plurality.md`, is added as **Canonical ADR** from creation (+1
to new canonical documents, +1 to Canonical total, +1 to Total classified).
`adr-wyoming-compatible-voice-evidence-runtime.md`, `person-and-identity.md`, `identity-contract.md`,
`operational-trust.md`, `communication.md`, `failure-and-degradation.md`, `decision-trace.md`,
`concierge-use-cases.md`, and `glossary.md` (all already Canonical, or Active — subordinate guidance in
`concierge-use-cases.md`'s case) are revised in place: stating Alternative B (zero/one/multiple Voice
Identity evidence records per capture, one per supportably distinguished speech region — the existing
**DL-50**/§13 term, reused, no new governed record class), the capture-versus-speech-region-versus-
evidence-record distinction, the unchanged **DL-38 F8** `ambiguous` meaning, the **DL-38 F2** multiple-
regions-never-multiply-confirmation restatement, the **DL-33** unresolved-second-speaker reuse, the
**DL-34** speaker-plurality-is-not-audience-composition boundary, the supportable-versus-unsupportable
overlap distinction, and two new glossary entries (**Speech Region**, **Speaker Plurality**); three
stale cross-references found and corrected in the same pass (`adr-wyoming-compatible-voice-evidence-
runtime.md`'s §17/§28/§32 each still recorded **OD-84** as open; `concierge-use-cases.md`'s **C1**,
**C2**, and **C16** use cases each still cited **OD-84** as a blocker, and **C2.3**'s acceptance
scenario still read "quality metadata pending OD-84"); `open-decision-issue-index.md` and
`decision-ledger.md` are updated; **#164** and **#166** receive dependency/acceptance evidence, neither
executed; **#173** receives a confidently-wrong-attribution classification (evidence only); none is
reclassified. **This pass also completes a gap found from the prior DL-146 task**: DL-146's own new
document and revisions were previously recorded only as a document-listing-table row, without the
narrative paragraph or count-table update this register's established pattern requires — both are
added retroactively immediately above, with the count table below reflecting both DL-146 and DL-147
together.

**Updated 2026-11-06 (continued), Issue #203 formal acceptance review PASS (Contextual Governed-
Acceptance Placement, DL-148)**: one new document, `adr-contextual-governed-acceptance-placement.md`,
is added as **Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1
to Total classified). `operational-trust.md`, `communication.md`, `concierge-contract.md`,
`home-assistant-boundary.md`, `adr-product-disposition-and-legacy-adoption.md`,
`adr-voice-identity-enrollment-evidence-retention-and-regeneration.md`, and
`adr-identity-artifact-invalidation-as-a-governed-household-event.md` (all already Canonical) are
revised in place: stating contextual placement (a governed acceptance is presented at the authoritative
surface for the object/Person/capability/Integration/lifecycle event being accepted), the shared-
record-shape-never-implies-shared-surface principle, the explicit rejection of a centralized Household
Acceptances page/store/responsibility, Person-scoped versus Integration-scoped versus lifecycle-event
placement categories, the Communication-is-never-acceptance-authority restatement, the detection-
ownership and no-nagging/no-gating rules, the Concierge/Operational-Trust boundary restatements, and
the Home-Assistant-First native-pattern matrix (Options Flow, Person/capability surfaces, update/
reconfigure interactions, Repairs reserved for defects); one stale cross-reference found and corrected
in the same pass (`operational-trust.md`'s "One-time Administrator acknowledgement (DL-79)" section
still deferred the capture surface to the already-closed **OD-85**, itself already superseded by
**DL-110**'s own further deferral to this issue); `open-decision-issue-index.md` and `decision-
ledger.md` are updated, including closing `adr-product-disposition-and-legacy-adoption.md`'s own OD-93
tracking row; none is reclassified.

**Updated 2026-11-06 (continued), Issue #192 formal acceptance review PASS (HTBW-First Provisioning
Through Supported Native Hand-off, DL-149)**: one new document,
`adr-htbw-first-provisioning-through-supported-native-hand-off.md`, is added as **Canonical ADR** from
creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`home-assistant-boundary.md`, `room.md`, `person-and-identity.md`, and `foundation-contract.md` (all
already Canonical) are revised in place: strengthening Floor's creation-boundary classification from
"unverified, negative by analogy" to `VERIFIED_UNSUPPORTED` (textual architecture-overview grouping
with Area, plus exhaustive repository-wide code-search evidence of zero production callers anywhere in
home-assistant/core), reconfirming Area and Person with the same exhaustive empirical method, recording
the "My Home Assistant" deep-linking service (`areas`/`people` redirects) as the accepted Tier 2
hand-off mechanism, the bounded Pending Area Link/Pending Person Link state (scoped strictly to an
active hand-off, never a freestanding unassigned-Room feature), the confirmed bounded scope of
`suggested_area`, and resume/disambiguation rules reusing existing Record Identity and broken-reference
discipline; no stale cross-reference found requiring correction in this pass (the 2026-10-16
verification pass's own conclusions are preserved and strengthened, not contradicted);
`open-decision-issue-index.md` and `decision-ledger.md` are updated; none is reclassified.

**Amended 2026-11-06 (same day), Owner-directed remediation of DL-149's mechanism conclusion**: no new
document is created (the existing ADR from this same day is amended in place, no count change).
`adr-htbw-first-provisioning-through-supported-native-hand-off.md`, `home-assistant-boundary.md`,
`room.md`, `person-and-identity.md`, and `foundation-contract.md` (the same five files revised
immediately above) are each revised again in the same pass: the acceptance review's own mechanism
conclusion is corrected from "Tier 2 for all three objects" to "Tier 1 available for all three objects
via a custom panel, Tier 2 remaining correct for a Config Flow/Options Flow," following a complete
frontend-to-backend trace (`config/area_registry/create`, `config/floor_registry/create`,
`person/create`, each registered on Home Assistant's general-purpose, admin-gated WebSocket API with no
origin restriction, confirmed callable from a custom panel's documented equal `hass` access) that the
original pass had not performed; the Pending Area/Person Link mechanism is reassessed (narrowed to
failure-recovery scope for Tier 1, unchanged for Tier 2); a Person-specific security trace confirms
`person/create`'s `user_id` field is optional, so HTBW never requests or manages login credentials; no
stale cross-reference required correction — the original Python-level `VERIFIED_UNSUPPORTED` findings
are preserved as still-true and not reversed, only supplemented by the newly-traced, separately-
available WebSocket-command mechanism; `open-decision-issue-index.md` and `decision-ledger.md` are
updated with the amendment, following the same same-day-amendment convention already used for DL-137;
none is reclassified.

**Updated 2026-11-06 (continued), Issue #141 formal acceptance review PASS (Managed Label Projection
Mechanism, DL-150)**: one new document, `adr-managed-label-projection-mechanism.md`, is added as
**Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). `asset.md` and `home-assistant-boundary.md` (both already Canonical) are revised in place:
`asset.md`'s Asset Type section records the accepted mechanism (stable taxonomy key + `label_id`,
namespace, ownership-proof rule, idempotent seeding, one-way read-back prohibition) and closes its own
OD-68 row; `home-assistant-boundary.md`'s Label registry verification record (Issue #146) receives a
closure note confirming the Device-registry assignment capability is the only assignable-target
capability this mechanism required, since an Asset's native backing is a Device. One stale cross-
reference found and corrected in the same pass (`asset.md`'s own Open Decisions table and its
Asset-derived Entities section both still listed the already-closed **OD-69** as open, five sections
below the edit this review made). `open-decision-issue-index.md` and `decision-ledger.md` are
updated; **#155** receives a dependency/evidence update recording the legacy label-keyed-policy
contradiction as formally rejected, not executed or remediated here; **OD-69**/**DL-61** and **DL-114**
are each independently preserved, neither decided nor reopened; none is reclassified.

**Updated 2026-11-06 (continued), Issue #188 formal acceptance review PASS, final pass (Compound
Intent/Parameter Handling, DL-80; Generated Behavior Authoring Governance, DL-83)**:
`adr-generated-behavior-authoring-governance.md` completes its own outstanding formal acceptance review
and is reclassified **Canonical ADR** (Active — subordinate → Canonical ADR, net zero to Total
classified; −1 to Active — subordinate, +1 to new canonical documents and Canonical total).
`concierge-contract.md` §7 (already counted as Revised in place, no reclassification), `glossary.md`,
and `open-decision-issue-index.md` (all already Canonical/governance) are revised in place: removing
every "drafted"/"pending formal acceptance review" marker for DL-80 and DL-83 and stating acceptance;
one bounded wording correction made during this review (`concierge-contract.md` §7 and the DL-80 ledger
row both claimed the execution-ordering question was "tracked as a residual for Epic #147," but no such
tracking entry existed anywhere — corrected to state the bounded default-none/explicit-dependency rule
is sufficient on its own, no separate tracking entry required). `adr-household-knowledge-provider-
governance.md` (already Canonical) is revised in place to correct one further stale cross-reference
(its own Status section still said DL-80/DL-83 "remain separately pending at #188"). Issue #188 is
closed; Epic **#147** receives an evidence update recording its previously-identified hidden governance
blocker as discharged, explicitly not closed by this update. **OD-04**/**DL-126**, **OD-66**/**DL-118**,
**OD-67**/**DL-93**, **OD-85**/**DL-110** — each consumed unchanged, none reopened.

**Updated 2026-11-08** (Home Assistant Marketplace and Quality Scale conformance review): five
**Operational** documents were added — `SECURITY.md`, `CONTRIBUTING.md`,
`governance/home-assistant-distribution-and-quality-standard.md`, `governance/home-assistant-quality.md`,
and `user-guide/htbw-in-home-assistant.md` (+5 to both Operational and Total classified). None creates
authority; none was reclassified or deleted. **Known pre-existing gap, not resolved by this update:** the
App's packaged Markdown files under `apps/htbw_voice_evidence/` (`README.md`, `DOCS.md`, `CHANGELOG.md`,
`MODEL_LICENSE.md`) are not yet registered and carry no status banner; they are shown verbatim in the
Home Assistant app store, so a banner there needs an Owner decision.

**Updated 2026-11-09, Issue #207 formal acceptance review PASS (HTBW Repository-Wide Persistence
Placement and External Storage Capability Lifecycle, DL-151)**: one new document,
`adr-htbw-persistence-placement-and-external-storage-lifecycle.md`, is added as **Canonical ADR** from
creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
`connected-storage.md` (already Canonical) is revised in place with a top-of-document cross-reference
to the new ADR (capability-level provisioning/deprovisioning, legacy-sibling coexistence, external-
storage backup authority, and the classification matrix are recorded there, not duplicated) and one
artifact-table row update (Voice Identity retained-recording physical placement, resolved from "remains
#207's own determination" to the accepted canonical root). Issues **#207** and **#209** were updated
with this decision's evidence; **#209**'s own remaining physical-placement item is closed by it. **#155**
receives confirmation that the canonical root is a valid migration destination, not a re-decision of its
own already-recorded Asset-by-Asset algorithm. **DL-92**, **DL-110**, **DL-120**, **DL-129**, **DL-136**,
**DL-137**, **DL-144**, **DL-145**, **DL-148** are each consumed unchanged, none reopened. None is
reclassified.

**Updated 2026-11-09, Issue #209 formal governance acceptance review PASS (Voice Evidence Biometric
Artifact Storage, Backup, Recovery, and Deletion Governance)**: `../contracts/identity-contract.md`
(already Canonical) is revised in place with one new subsection, "Restore-time compatibility
re-validation" (Voice Evidence App boundary), recording the ten-point restore/compatibility
re-validation sequence #209 established as governance but which no prior canonical document stated —
extending **DL-144** and **DL-41** to the restore case specifically, reopening neither. #209 is closed;
implementation is transferred to two new issues, **#211** (HTBW External Storage Foundation) and
**#212** (Voice Evidence External Storage Adoption, Restore Governance, and Enrollment Readiness
Gating), neither of which allocates a Decision Ledger entry (implementation, not architecture). **#163**
receives a dependency update recording #212 as a prerequisite for real enrollment, not executed. None
is reclassified.

**Updated 2026-11-10, Issue #214 (BehavesWell Framework, Foundation, Core, Edition, and Context
Identity, DL-153; Owner decisions)**: one new document,
`adr-behaveswell-framework-foundation-core-edition-and-context-identity.md`, is added as **Canonical
ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total classified).
Annotated in place, without rewriting historical text: `north-star.md` (new current-authority section
for the six Framework stages over Layer 0 Foundation; the seven-responsibility sections labelled
historical presentation), `adr-htbw-core-refoundation.md`, `adr-home-steward-product-boundary.md`
(successor product name BehavesWell Extended Intelligence), `greenfield-mandate.md`, `principles.md`
(P24), `../governance/authority-order.md`, and `../governance/season-1-architectural-baseline.md`.
Reconciled in place: `framework.md` (sections reordered to Layer 0 then stage order; content
unchanged), `dependency-view.md`, `runtime-sequence.md`, `home-assistant-boundary.md`,
`htbw-framework-aligned-ux-and-information-architecture.md` (§5, §9, §16, §18, §24),
`../patterns/ui-patterns.md` (§39), `../models/glossary.md`, `../governance/decision-ledger.md`,
`../governance/public-claim-register.md`, `../governance/open-decision-issue-index.md`,
`../governance/home-assistant-distribution-and-quality-standard.md`, `../../README.md`, and
`../user-guide/htbw-in-home-assistant.md` (product display name BehavesWell Core; external-storage
heading and anchor unchanged). None is reclassified. Follow-on issue **#215** tracks public stage-wording
alignment.

**Updated 2026-11-10, Issue #216 (BehavesWell Voice Evidence Product Identity, DL-154; Owner
decision)**: one new document, `adr-behaveswell-voice-evidence-product-identity.md`, is added as
**Canonical ADR** from creation (+1 to new canonical documents, +1 to Canonical total, +1 to Total
classified). Annotated in place without rewriting: `adr-behaveswell-framework-foundation-core-edition-and-context-identity.md`
and `../contracts/identity-contract.md`. Revised in place: `../models/glossary.md`, `decision-ledger.md`,
`open-decision-issue-index.md`, `home-assistant-quality.md`, `home-assistant-distribution-and-quality-standard.md`,
`../../README.md`, `../../CONTRIBUTING.md`, `../../SECURITY.md`, and `../user-guide/htbw-in-home-assistant.md`.
The App's packaged Markdown (`README.md`, `DOCS.md`, `CHANGELOG.md`, `MODEL_LICENSE.md`) is updated but
remains outside this register, as already recorded. None is reclassified.

**Updated 2026-12-01, Issue #217 (Home Assistant 2026.12 Architecture-Impact Review; Owner decisions
DL-155 – DL-161)**: no document is added, removed, or reclassified; counts are unchanged.

- **Annotated in place, without rewriting historical text:**
  - `../architecture/principles.md` (P21 Core-native representation test)
  - `../architecture/adr-vocabulary-change-and-withdrawal-consequences.md` (§13 narrowed by DL-156)
  - `../architecture/adr-managed-label-projection-mechanism.md` (label target clarified by DL-158)
  - `../contracts/contextual-vocabulary-contract.md`
  - `../contracts/room-configuration-contract.md`
  - `../scenarios/room-vocabulary.md` (rows 8a and 12a)
  - `../models/truth.md` (DL-157)
- **Reconciled in place:**
  - `../models/contextual-vocabulary.md`
  - `../models/room-configuration.md` (new *Room Capability Model* section, DL-161; Merged Room overlay
    and spatial precedence, DL-159; Area temperature/humidity authority, DL-157)
  - `../models/asset.md` (Model B, DL-158)
  - `../models/glossary.md`
  - `../assessment/assessment-to-platform.md` (governed settings, DL-160)
  - `../architecture/home-assistant-boundary.md` (new additive *Home Assistant 2026.12
    re-verification* section)
  - `decision-ledger.md`
  - `open-decision-issue-index.md` (#217, #218; Epic #147 marked closed)
  - `home-assistant-release-review-standard.md` (#178 replaces closed Epic #147)
  - `home-assistant-distribution-and-quality-standard.md` and `home-assistant-quality.md` (DL-155;
    Model B rule re-assessment addendum)
  - this register's own row for the distribution and quality standard

New issues **#217** (2026.12 review) and **#218** (2026.11 review gap) are created under the release-review
standard. No runtime, frontend, or Home Assistant configuration file changes.

**Updated 2026-12-01, Issue #200 (closure as accepted; Owner Acceptance Review PASS 2026-10-26)**:
`performance-aware-voice-processing-specification.md` is corrected in place to reflect its own recorded
PASS, and DL-86's acceptance (2026-10-14) in its §2, §24, and §25. Each correction keeps the original
wording as a note. The stale "pending owner acceptance" references to #200 in
`foundation-room-interaction-roles-specification.md` and `open-decision-issue-index.md` are corrected
the same way. Classifications (**Active — subordinate**) and every count are unchanged.

**Updated 2026-12-01, Issue #194 (remediation of the Owner's 2026-10-17 REMEDIATION REQUIRED; not an
acceptance)**: `open-decision-issue-index.md`'s #194 row now records the Owner's verdict, the later closure
of **OD-91** (DL-149) and **OD-92** (DL-109), and where the `e1a3e9e` execution-procedure exception is
recorded (on #194; non-precedential). `../architecture/home-assistant-boundary.md`'s *Deliberately
undecided* pointer to OD-91 is annotated with its DL-149 resolution. Original wording is kept in both
places. No document is added or reclassified; counts are unchanged.

**Updated 2026-12-01, Issue #154 (Identity-confidence numeric sweep against DL-39; remediation, not an
acceptance)**: a repository-wide sweep of every non-Historical document for numeric Identity confidence.

- **Two remaining conflicts corrected in place**, original wording kept as a note:
  - `../architecture/framework.md` — the constitutional Identity example (`confidence: 0.94` →
    `identity_confidence_band: High`). Adds the DL-39 ordinal/not-a-probability statement, the DL-38
    ordering-value rule, and the DL-36 no-universal-threshold rule.
  - `../scenarios/multi-person-conflict.md` — the `ambiguous` example now carries no band and no
    per-candidate float.
- **Already corrected by `373244b`** (2026-09-15): the other eight canonical files #154 named.
- **Deliberately retained:**
  - voice **provider match values** (DL-32 permits retaining them as reported) in
    `adr-identity-replaces-voice-identity-boundary.md`, `person-and-identity.md`, and
    `multi-person-conflict.md`;
  - Truth Confidence Band examples (DL-58);
  - humidity percentages and stewardship thresholds;
  - every **Historical** document (`occupancy-presence-model.md`, `provenance-model.md`,
    `person-profile-model.md`, `voice-profile-model.md`, `experience-restoration-context-model.md`).

No classification or count changes.

**Updated 2026-12-01, Owner decision (repository license and manifest category)**: the repository is
licensed under **Apache-2.0**, copyright **Homes That Behave Well LLC**, as an explicit Owner decision.
`LICENSE` (canonical text) and `NOTICE` are added at the root; they are not Markdown and are not
classified here. The Integration manifest gains `categories: ["ai_voice.voice_assistants"]`, verified
current in Home Assistant's category taxonomy. Revised in place:

- `../../CONTRIBUTING.md` (Licensing)
- `../../README.md` (Names and notices)
- `home-assistant-quality.md` (section 4 `categories` row, section 7 LICENSE row, section 8 decisions 4
  and 5 marked decided; prior wording kept)

The HACS action's `license` check remains enabled; no validation is suppressed. No classification or
count changes.

**Updated 2026-12-01, Issue #144 (Pet model consolidation; Documentation Remediation, not an
architecture decision)**: `../models/pet.md` is added as **Active — subordinate**, pending Owner
acceptance review at #144. It consolidates the accepted Pet model in one place; each statement cites
its owning source, and that source governs. No architecture is introduced and no ownership moves.
Cross-references added in:

- `../models/glossary.md` (**Pet**)
- `../models/asset.md`
- `../models/stewardship.md`
- `../contracts/foundation-contract.md` (Models banner)
- `../scenarios/where-is-maisey.md` (Related documents)

`../scenarios/stewardship-use-cases.md` Use Case 2 changes:

- The pet-model gap row is marked remediated.
- Row 13's stale *"unresolved"* is corrected to the already-accepted **DL-48**, with the original
  wording kept.

`../scenarios/README.md` indexes scenarios only and needs no change. Counts: **+1 to Marked Active —
subordinate** and **+1 to Total classified**.

**Updated 2026-12-01 (continued), Issue #144 Owner Acceptance PASS**: `../models/pet.md` is
reclassified **Canonical model**, accepting commit `bfe06fb`; issue #144 is closed. The counts below
reflect one reclassification (Active — subordinate → Canonical, net zero to Total classified; −1 to
Active — subordinate, +1 to new canonical documents and Canonical total).

**Updated 2026-12-01, Issue #170 (Episode 8 Concierge Narrative Validation; re-validation, not an
acceptance)**: `../scenarios/concierge-use-cases.md` (Canonical scenario, unchanged classification) is
re-validated against current decisions. Every open decision it cited is now closed.

- Ten use cases move **E → B** (C2, C8, C10, C13–C18). C7 remains **E** (no travel-demand governance),
  and C5 remains **F** (#146 closed without verifying remote access).
- The facet, cross-cutting, and traceability tables are updated.
- A stale *"HTBW Core contains no implementation code"* statement is corrected: no use case is
  implemented.
- Every changed value keeps its Episode 8 wording beside it.

No architecture is introduced and no decision is reopened. No classification or count changes.

  **Updated 2026-12-01, Issue #151 (Episode 7 Continuity Narrative Validation; Owner clarification
  during formal acceptance review; annotation, not an acceptance)**: the Episode 7 qualifications are
  read against current accepted authority. The original verdicts are kept, and no narration is rewritten.

  - `decision-ledger.md`: a clarification block after the *Notes on the Episode 7 narrative-validation
    clarifications* verdict table, covering:
    - the "make dinner" inference: an Assisted offer is governed, an automatic transfer is not
      (concierge-contract §3, §7);
    - "the home learned": the DL-123 lifecycle;
    - Person-to-calendar: resolved as DL-139.
  - `../scenarios/continuity-use-cases.md`:
    - UC3: inference-to-offer row and implementation-status note;
    - UC7: "the home learned" clarification.

  No classification or count changes.

  **Updated 2026-12-01, Issue #179 (Home Assistant 2026.9 architecture-impact review; acceptance
  review, status synchronisation only)**: `../architecture/home-assistant-boundary.md` gains a dated
  update bullet in its *Home Assistant 2026.9 re-verification* section. The bullet records that:

  - R3 (actor projection) has since been classified **VERIFIED_NEGATIVE** by #146 item 13;
  - the recommended causality simplification was decided by **DL-73**, **DL-111**, and **DL-129**;
  - **DL-140** resolves the Explainability surface.

  The 2026.9 findings and their evidence state are unchanged. No classification or count changes.

  **Updated 2026-12-01, Issue #215 (public Framework stage-definition wording; Owner decision)**: Option
  A is chosen for Identity, Operational Trust, and Continuity. Truth, Stewardship, and Concierge are
  aligned with no change. Revised in place:

  - `external-publication-remediation-package.md`: new §12 records the refined public wording, with the
    v1.0 wording kept for provenance. Publication is routed to **#180** as a refinement of v1.0.
  - `../architecture/north-star.md`: the current stage table's Continuity question is harmonized to
    *"What should be remembered, restored, resumed, or transferred?"* (glossary form), with a dated note.
    The historical seven-row table is unchanged.

  Repository ownership and meaning are unchanged. No classification or count changes.

  **Updated 2026-12-01, Issue #218 (Home Assistant 2026.11 architecture-impact review, performed
  retrospectively; findings, not decisions)**:

  - `../architecture/home-assistant-boundary.md` gains an additive section, *Home Assistant 2026.11
    re-verification (retrospective)*, with rows R16–R24, the checked-immaterial scope, flagged
    backward-incompatible changes, and a chronology table. The table records that capabilities the
    2026.12 rows cite shipped earlier: ordered aliases in 2026.4, the first-alias UI in 2026.8, and the
    name migration in 2026.11.
  - `../models/contextual-vocabulary.md` gains a one-sentence chronology note on its *Verified behaviour*
    bullet.

  No accepted decision is amended. No classification or count changes.

  **Updated 2026-12-01, Issue #150 (visual-artifact governance boundary; Owner refined hybrid decision)**:

  - **Governed:** the Visual Canon and its normative reference visuals. The canon is owned by **#202**,
    and its normative visuals have one authoritative governed source named by #202.
  - **Governed with their documents:** diagrams inside canonical documents.
  - **Not architecture authority, regardless of where the binary lives:** publication visuals, brand
    assets, distribution assets, and acceptance evidence.

  Revised in place:

  - `document-lifecycle.md`: new §*Visual artifacts*, with the classification, authority, and storage
    rules and the #150/#202 boundary.
  - `../architecture/north-star.md`: banner correction note; the original subordination clause is kept
    as history.
  - `authority-order.md`: rank 1 corrected to the North Star canon as recorded in this repository
    (original label kept), plus a correction note.

  **Visual binaries are not Markdown and are not classified in this register.** The root `image.png`
  is recorded as unclassified in `document-lifecycle.md`. No classification or count changes.

  **Updated 2026-12-01, Issue #197 (hard-coded topology audit; acceptance pending)**:
  `../reference-home/production-behavior-preservation/production-gaps-and-owner-review.md` §4 is
  annotated. Question 2 is answered by Owner direction: real Reference Home topology is sensitive. The
  annotation records the kiosk-script disposition (*replace with Home Assistant identity*: the native
  Fully Kiosk integration, as separate work), and confirms that no kiosk address or credential is in this
  repository. No classification or count changes.

  **Updated 2026-12-01, Issue #181 (Episode 11 boundary; Owner Acceptance PASS)**: Season 1 Episode
  11 intentionally stepped outside the BehavesWell Framework as an external architectural stress test
  of it; an example-by-example trace on #181 found no current architectural gap.
  `../architecture/north-star.md`
  §Cross-Cutting Architecture gains one clarification: *Home Operating System* (Home Assistant's
  platform role, distinct from HAOS), *Technical Debt*, and *Technology Stewardship* are
  technology-environment and lifecycle concepts, not Framework stages, responsibilities, layers, or
  cross-cutting architecture, and none is owned by a Framework responsibility. Earlier unaccepted
  proposals are annotated *Superseded 2026-12-01 by #181 Owner clarification*, with their wording kept:
  `public-claim-register.md` (F3, F4 and the three vocabulary rows) and
  `external-publication-remediation-package.md` (§3, §4, §5, §9, W3/W4 and the §10 category rows). The
  package gains §13, which routes public alignment to #180. `season-1-traceability-matrix.md` records
  the accepted per-episode coverage for Episodes 1, 2, 3, 9 and 11. No glossary entry, ADR, ledger
  decision, or open-decision identifier is created. No classification or count changes.

  **Updated 2026-12-02, Issue #173 (Episode 9/10 narrative validation; Owner Acceptance PASS)**: No
  Episode-numbered scenario document is created. `../scenarios/why-did-this-happen.md` gains a dated
  Episode 9 traceability banner: it and the `../architecture/explainability.md` category mapping are
  the governed Episode 9 artefacts, and a scenario's existence does not claim runtime implementation.
  `decision-ledger.md` gains:
  - the **OD-97** open-decision row, committed before the issue was created. Its title is *Identity
    Attribution Error Correction, Causal Review, and Feedback* (**#219**); the scope was expanded by
    Owner clarification in `aa5c678`, and the original title, *Wrong-Person Identity-Attribution
    Correction and Consequences*, is kept as provenance;
  - a dated status update under the Episode 10 Notes (OD-86 → DL-143; OD-87 → DL-146, consuming
    DL-145).

  `open-decision-issue-index.md` adds the OD-97 row and closes the #173 row.
  `season-1-traceability-matrix.md` records the Episode 9 and 10 artefacts. No classification or count
  changes.

  **Updated 2026-12-02, Issue #177 (household-impact element routing; Owner Acceptance PASS)**:
  `../assessment/assessment-to-platform.md` gains a dated §*Household-impact elements (#177 routing)*.
  It records:
  - the eight-element routing — none is added to the 12-element record, which remains a DL-105
    projection;
  - the precedence of safety, privacy, consent, and Operational Trust over adoption preference;
  - that the elements are tests of decisions and experiences, never Person attributes.

  No open decision, model, setting, store, or runtime construct is created.
  `open-decision-issue-index.md` closes the #177 row. No classification or count changes.

  **Updated 2026-12-02, Issue #155 (Asset Intelligence harvest; readiness for Owner Acceptance)**:
  `decision-ledger.md` gains two open-decision rows, each committed before its issue was created:
  - **OD-98**, *Asset Environmental Risk Evaluation: Stability Before Commitment and Limit
    Severity* (**#220**);
  - **OD-99**, *Physical-Only Asset Document Representation* (**#221**).

  `open-decision-issue-index.md` adds both rows, updates the #155 row (implementation vehicle **#222**,
  Asset Absorption Implementation), and annotates the Home Steward row with its DL-153 rename.
  `../models/glossary.md` uses the current product name, *BehavesWell Extended Intelligence (formerly
  Home Steward)*, in the *Household Knowledge Provider* and *Home Intelligence* entries. No
  classification or count changes.

  **Updated 2026-12-02, Issue #155 closed (Owner Acceptance PASS)**: `open-decision-issue-index.md`
  closes the #155 row as *capability harvest and parity routing complete*. The rule recorded is that
  every household capability Asset Intelligence actually delivers survives in HTBW, while predecessor
  mechanisms need not. Implementation stays with **#222**, **OD-98** and **OD-99**. No classification
  or count changes.

  **Updated 2026-12-02, #185 follow-up**: `decision-ledger.md` gains the **OD-100** row, *General
  Reasoning Room-Scoped Authorization and Provider Fallback* (**#223**), committed before the issue was
  created. DL-93 and DL-131 are not reopened. `open-decision-issue-index.md` adds the OD-100 row and a
  non-decision row for **#224**, *Engineering-Agent Access to Production Home Assistant* (governance
  and security; Owner-enabled Production MCP Read-only, verified). No classification or count changes.

  **Updated 2026-12-02, Issue #187 closed (Owner Acceptance PASS)**:
  `../architecture/adr-generated-behavior-authoring-governance.md` gains a dated disposition note under
  its *Open decisions* list, with the original list kept. The note covers versioning (DL-104),
  rollback as a governed Revise, native disable versus rollback, fail-closed stale edits, structural
  conflict detection, contextual Review, and retention. `open-decision-issue-index.md` closes the #187
  row. No new architecture and no classification or count changes.

**Updated 2026-12-02**: one new document, `../reference-home/incidents/2026-12-02-ha-prod-partial-host-service-stall.md`,
is registered under section 14. It is the sanitized record of a Reference Home HA-PROD partial host/service
stall: failure domain "host partially responsive; higher-level services impaired", root cause UNKNOWN, and a
cross-reference to a prior partially matching occurrence. Banner-marked **Operational**. It creates no
authority and contains no network addresses, hostnames or entity identifiers (DL-89, #197). The raw evidence
is held outside the repository, and its durable custody destination is an Owner decision. Consistent with
the 2026-10-13 `docs/reference-home/` precedent, this addition is not reflected in the counts below.

**Updated 2026-12-02 (#185, #217)**: `../architecture/home-assistant-boundary.md` gains a dated
*Final-stable delta* subsection under *Home Assistant 2026.12 re-verification*. `open-decision-issue-index.md`
closes the #185 and #217 rows on Owner Acceptance PASS. No new document and no classification or count
changes.

**Updated 2026-12-07** (AI engineering-agent onboarding; Owner direction): two new **Operational** root
documents, `../../AGENTS.md` (shared agent instructions) and `../../CLAUDE.md` (the Claude Code entry
point, which imports `AGENTS.md`), are registered under section 1 (+2 to both Operational and Total
classified). Neither creates authority. `../../README.md` and `../../CONTRIBUTING.md` are revised in
place, with no reclassification: README records WSL2 as the standing Linux test host (Owner
confirmation 2026-12-07; previously worded as Issue #201 only), corrects the principle count to the
thirty-two defined in `../architecture/principles.md` (P1–P32), and lists the agent instruction files;
CONTRIBUTING points agents to `AGENTS.md`. `../architecture/adr-htbw-core-refoundation.md` still
records "P1–P26" as the principle set at refoundation; as an accepted ADR it is not edited.

**Updated 2026-12-07 (continued; Owner direction)**: one new **Operational** document,
`../../.github/copilot-instructions.md`, is registered under section 1 (+1 to both Operational and Total
classified). It is a pointer to `../../AGENTS.md` for GitHub Copilot surfaces that read only
repository-wide instructions (GitHub.com Chat, Visual Studio and JetBrains Chat, VS Code code review),
and creates no authority. `../../README.md` lists it with the other agent instruction files.

**Updated 2026-12-07 (continued; Owner direction)**: `../../AGENTS.md` is revised in place with an
*Agent continuity* section: GitHub issue checkpoint comments (intake, progress, handoff, recovered) in
one shared format, the authorization boundary, verification of inherited work, and recovery without a
handoff, so that GitHub Copilot and Claude Code can continue each other's issues. It remains
**Operational** and creates no authority. No new document and no classification or count changes.

**Updated 2026-12-07 (continued; Issue #212, Owner-approved Contract D amendment)**:
`../contracts/identity-contract.md` (Canonical) is revised in place. Contract D gains its household
scope (`scope = household`), which implements the already-accepted DL-151 §2.4 capability disable
(#209) and is no new architectural decision. The Person-scoped form is unchanged.
`../contracts/service-contracts.md` (Historical — superseded) keeps its original rule text and gains
an Owner-approved reconciliation note beneath it, pointing to the canonical contract. No new document
and no classification or count changes.

**Updated 2026-12-07 (continued; Issue #212 HA-DEV remediation, Owner-approved Contract A
amendment)**: `../contracts/identity-contract.md` (Canonical) is revised in place. Contract A's
App-options mirror may also carry the opaque identifier of the household-selected storage root,
never a path, so invariant I5 is preserved. HTBW refuses External Storage relocation while Voice
Identity is on. No other Contract A semantics change. No new document and no classification or count
changes.

**Updated 2026-12-08 (HTBW application experience; Owner direction; #226)**:
- `decision-ledger.md` (Canonical) gains *Notes on the HTBW application experience mechanism Owner
  direction (#226)*. It issues no identifier and amends no accepted decision.
- `../architecture/home-assistant-boundary.md` (Canonical) gains an additive, dated section, *HTBW
  application experience mechanism verification pass (2026-12-08, #226)*.

The accepted UX direction, DL-149, and every ADR are unchanged. No new document and no classification
or count changes.

**Updated 2026-12-08 (continued; Issue #202 governance recovery; Owner direction)**: one new **Active —
subordinate** document, `../architecture/behaveswell-visual-identity-and-iconography.md`, the #202
working design specification (+1 to both Active — subordinate and Total classified). No other document
changes classification, and no ADR or decision changes.

**Updated 2026-12-08 (continued; Issue #202 Stage 3; Owner decisions D1–D5)**:
- `../architecture/behaveswell-visual-identity-and-iconography.md` (Active — subordinate) is revised in
  place to record the Owner's decisions D1–D5 and Stage 3 progress.
- Two new **Operational** documents are added in new section 17: `docs/visual-canon/README.md` and
  `design/prototypes/issue-202/README.md` (+2 to both Operational and Total classified).

No ADR or decision changes.

**Updated 2026-12-08 (continued; Issue #202 production integration; Owner direction)**:
- `../architecture/behaveswell-visual-identity-and-iconography.md` (Active — subordinate) gains §15,
  *Owner-approved production identity*, and its status matrix is updated; sections 1–14 are retained.
- `docs/visual-canon/README.md` (Operational) gains the canonical inventory.
- `../architecture/htbw-framework-aligned-ux-and-information-architecture.md` (§24) and
  `../patterns/ui-patterns.md` (§39) each gain a dated pointer to the Visual Canon.

No new document, no classification or count change, and no ADR or decision change.

**Updated 2026-12-08 (continued; Issue #226 Slice 1; Owner approval of O1–O6)**: `../../README.md`
(Canonical) gains the application panel's frontend test gate (Node's built-in test runner on the WSL2
host) in "Local integration development", and its `.github/` row names the new CI job. Documentation is
checked by manual banner and register review; there is no automated documentation check. No new
document, no classification or count change, and no ADR or decision change.

**Updated 2026-12-08 (continued; Issue #226 Slice 2, Places; Owner authorization)**:
`../user-guide/htbw-in-home-assistant.md` (Operational) gains the subsection *Places in the
BehavesWell Core app* under Rooms: discovery of every Area, Room setup and editing from Places, native
Area creation, the non-admin view, and Rooms whose Area was removed. Documentation was checked by manual
banner and register review. No new document, no classification or count change, and no ADR or decision
change.

**Updated 2026-12-08 (continued; Issue #226 Slice 2 remediation, Places; Owner direction)**:
`../user-guide/htbw-in-home-assistant.md` (Operational), subsection *Places in the BehavesWell Core
app*, now describes Places cards grouped by native Floor in Home Assistant's own order, with Unassigned
for Areas without a Floor, and Room interaction editing with one selector per assignment,
capability-filtered lists, and Show all. Merge and unmerge are not described because they are not
implemented; they await the Owner decisions recorded in Issue #226. Documentation was checked by manual
banner and register review. No new document, no classification or count change, and no ADR or decision
change.

**Updated 2026-12-08 (continued; Issue #226 Slice 2 remediation, Merged Places and vocabulary; Owner
decisions)**: `decision-ledger.md` (Canonical governance) records **DL-162** (Places, Merged Places, and
same-Floor merging) and **DL-163** (household vocabulary commissioning). Both are Owner decisions of
2026-12-08 on Issue #226. Each has an annotation above Part 1, a Notes section, and, for DL-162, a
Part 3 row that narrows DL-125 §8 without rewriting it.
`../models/room-configuration.md` (Canonical model) gains a DL-162 amendment note under its DL-125 Floor
section and a new subsection, *Places, Merged Places, and household vocabulary*.
`../models/contextual-vocabulary.md` (Canonical model) gains a DL-163 note under *Groups stay in HTBW*.
`../patterns/ui-patterns.md` (Active — subordinate) gains a DL-162 implementation note under §23.
`../user-guide/htbw-in-home-assistant.md` (Operational) describes commissioning counts, household names,
selector-scoped Show all, Devices & Capabilities, Merge Places, and Unmerge Place. Documentation was
checked by manual banner and register review. No new document; no classification or count change; no
ADR change.

**Updated 2026-12-08 (continued; Issue #226 Slice 2, capability discovery and Lighting operations; Owner
decisions)**: `decision-ledger.md` (Canonical governance) records **DL-164**: dynamic capability discovery,
Label filtering, mixed-domain Lighting membership, and the Lighting operation mapping. It is an Owner
decision of 2026-12-08 on Issue #226, with an annotation above Part 1 and a Notes section. It has no Part 3
row because it replaces no accepted text; it resolves DL-163's News deferral.
`../models/room-configuration.md` (Canonical model) extends its *Places, Merged Places, and household
vocabulary* subsection with the following:
- the capability table, with discovery scope;
- dynamic discovery;
- Labels;
- supported operations;
- the Lighting operation mapping.
`../models/contextual-vocabulary.md` (Canonical model) gains a DL-164 note under *Groups stay in HTBW*.
`../patterns/ui-patterns.md` (Active — subordinate) gains a DL-164 note under §34 recording the native
selector finding. `../user-guide/htbw-in-home-assistant.md` (Operational) describes the new card order, the
dynamic capability list, Labels, and on/off members. Documentation was checked by manual banner and
register review. No new document; no classification or count change; no ADR change.

**Updated 2026-12-08 (continued; Issue #226 Slice 2, Lighting eligibility correction; Owner correction)**:
`decision-ledger.md` (Canonical governance) records **DL-165**, which corrects DL-164's Lighting
eligibility. The ledger adds an annotation above Part 1 and a Part 3 row.
`../models/room-configuration.md` (Canonical model) updates its capability table, eligibility, and
operations text. `../user-guide/htbw-in-home-assistant.md` (Operational) explains *Show as: Light* for
lamp plugs and what happens to unavailable or no-longer-eligible items. Documentation was checked by manual
banner and register review. No new document; no classification or count change; no ADR change.

**Updated 2026-12-09 (Issue #226, architecture consolidation and security governance; Owner direction)**:
`behaveswell-core-architecture-consolidation-review.md` (Operational) is **new**: the classification,
parity, authorization-audit, traceability, issue-impact, and decision-package record. `decision-ledger.md`
(Canonical governance) records **DL-166**, with an annotation above Part 1, a Part 3 row replacing DL-164's
card wording, and a Notes section. `../models/room-configuration.md` (Canonical model) and
`../models/operational-trust.md` (Canonical model) gain DL-166 notes.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-166 annotations. `../development/implementation-checklist.md` (Operational)
gains the Operation Security Declaration checklist. No Open Decision identifier was issued. Documentation
was checked by manual banner, register, and ledger review and an ad-hoc relative-link check. Operational
count +1; no other classification change; no ADR change.

**Updated 2026-12-09 (Issue #226, Owner decision reconciliation; Owner direction)**:
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part II (§25 – §37) and dated
corrections to Part I's Asset Intelligence averaging statements. `decision-ledger.md` (Canonical governance)
records **DL-167**, with an annotation above Part 1 and a Notes section. `../models/room-configuration.md`
and `../models/operational-trust.md` (Canonical model) gain DL-167 notes.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-167 annotations. The proposed DL-109 amendment is not recorded as a decision.
No new document; no Open Decision identifier issued; no classification or count change; no ADR change.

**Updated 2026-12-09 (Issue #226, final Owner decision reconciliation; Owner direction)**:
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part III (§38 – §51).
`decision-ledger.md` (Canonical governance) records **DL-168**, with an annotation above Part 1 and a Notes
section. The DL-109 amendment is prepared in the review and is not recorded as a decision.
`../models/room-configuration.md` and `../models/operational-trust.md` (Canonical model) gain DL-168 notes.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-168 annotations. No new document; no Open Decision identifier issued; no
classification or count change; no ADR change.

**Updated 2026-12-09 (Issue #226, Owner approval and bounded Slice 2 implementation; Owner direction)**:
`decision-ledger.md` (Canonical governance) records **DL-169**, with an annotation above Part 1 and a Part 3
supersession row for the DL-109 text the accepted BehavesWell Steward amendment narrows; the historical
DL-109 row is unchanged. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains
Part IV (§52 – §55): the implementation record, Operation Security Declarations, and the P-09 design
checkpoint. `../contracts/room-configuration-contract.md` (Canonical contract) gains *Room Interaction
defaults (DL-169)*, as the Owner directed. `../models/room-configuration.md`, `../models/operational-trust.md`
and `../models/glossary.md` (Canonical) gain DL-169 notes and the *BehavesWell Steward* entry.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-169 annotations. No new document; no Open Decision identifier issued; no
classification or count change; no ADR change.

**Updated 2026-12-09 (Issue #226, Room Setup remediation and Room Environment; Owner direction)**:
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part V (§56 – §60): the
Room Setup and Room Interaction record, the Save Vocabulary defect cause and fix, Room Environment
under DL-157, an Operation Security Declaration, and the decisions this work could not make.
`../models/room-configuration.md` (Canonical model) gains a dated implementation note.
`../patterns/ui-patterns.md` (Active — subordinate) gains a dated Room Setup revision note. No ledger
row, contract, ADR, or stored schema change; no new document; no Open Decision identifier issued; no
classification or count change.

**Updated 2026-12-09 (Issue #226, capability discovery and commissioning completeness; Owner direction)**:
`decision-ledger.md` (Canonical governance) records **DL-170** (Owner decisions A – K), with an
annotation above Part 1 and three Part 3 supersession rows for DL-164 sentences; the historical DL-164
row is unchanged. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part VI
(§61 – §67): the HA-DEV inventory evidence, classification, Operation Security Declarations, gaps, and
open decisions. `../contracts/room-configuration-contract.md` (Canonical contract) gains *Commissioning
completeness (DL-170)*, with no stored schema change. `../models/room-configuration.md` and
`../models/operational-trust.md` (Canonical) gain DL-170 notes.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-170 annotations. The Capability Projection contract and model are
Historical and unchanged. No new document; no Open Decision identifier issued; no classification or
count change; no ADR change.

**Updated 2026-12-09 (Issue #226, commissioning model simplification and vocabulary deletion; Owner
direction)**: `decision-ledger.md` (Canonical governance) records **DL-171** (Owner decisions A – J), with
an annotation above Part 1 and five Part 3 supersession rows for DL-169 §3 – §5 and DL-170 §8 – §9; the
historical rows are unchanged. `behaveswell-core-architecture-consolidation-review.md` (Operational)
gains Part VII (§68 – §72): the verified deletion root cause, the derived projection, an Operation
Security Declaration, the Foundation seam question, and limitations.
`../contracts/room-configuration-contract.md` (Canonical contract) replaces *Commissioning completeness
(DL-170)* with *Derived projection (DL-171)*, with a provenance line and no stored schema change.
`../models/room-configuration.md` and `../models/operational-trust.md` (Canonical) gain DL-171 notes.
`../architecture/foundation-room-interaction-roles-specification.md` and `../patterns/ui-patterns.md`
(Active — subordinate) gain DL-171 annotations. No new document; no Open Decision identifier issued; no
classification or count change; no ADR change.

**Updated 2026-12-09 (Issue #226, Home Assistant native UI conformity and Gold/Platinum governance;
Owner direction)**: `decision-ledger.md` (Canonical governance) records **DL-172** (Standard A: Home
Assistant's Design System is the UI authority; Standard B: Gold gate, Platinum north star; native Area
creation and editing; vocabulary card footer; resource pickers; Add vocabulary; People parity for Slice
3), with an annotation and no supersession (DL-149 mandates no tier). `../../AGENTS.md` (Operational)
names both standards under "Before any work". `../patterns/ui-patterns.md` (Active — subordinate) gains
"Home Assistant Design System authority", a DL-172 note, and the Slice 3 People requirement.
`home-assistant-distribution-and-quality-standard.md` §6.1 and `../development/implementation-checklist.md`
(Operational) cross-reference Standard A. `home-assistant-quality.md` (Operational) records the change
assessment. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part VIII
(§73 – §77). `../architecture/htbw-framework-aligned-ux-and-information-architecture.md` (Active —
subordinate) is annotated. `../user-guide/htbw-in-home-assistant.md` (Operational) updates the Places
section and Known limitations. No new document; no Open Decision identifier issued; no classification or
count change; no ADR change.

**Updated 2026-12-09 (Issue #226, native Area and Person dialog feasibility; Owner direction, read-only
investigation)**: `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part IX
(§78 – §84): Option A/B/C findings for native Area and Person dialogs, supported registry and picture
APIs, recommendations marked *Proposed*, the Owner decisions, and the Owner-approved Places listing pencil
clarification recorded for a later change. No ledger entry; no new document; no Open Decision identifier
issued; no classification or count change; no ADR change; no code change.

**Updated 2026-12-10 (Issue #226, native Area dialog trace; Owner direction, read-only)**: the same review gains
§85, a source and HA-DEV bundle trace of the native Area dialog, its loading, and compatibility risks, and
corrects §81 (`fetchWithAuth` is documented). No other change.

**Updated 2026-12-10 (Issue #226, Create/Update Area modal; Owner approval of Option B)**:
`decision-ledger.md` (Canonical governance) records **DL-173** (one BehavesWell Create/Update Area modal
writing Home Assistant's registries; supersedes DL-172 §3 in part for Areas; DL-149 and DL-157 unchanged;
People parity recorded for Slice 3), with an annotation. `../patterns/ui-patterns.md` (Active —
subordinate) gains "Create/Update Area modal (DL-173)" and its deviations.
`../development/implementation-checklist.md` and `home-assistant-quality.md` (Operational) gain a
checklist section and a change assessment. `behaveswell-core-architecture-consolidation-review.md`
(Operational) gains Part X (§86 – §90).
`../architecture/htbw-framework-aligned-ux-and-information-architecture.md` (Active — subordinate) is
annotated. `../user-guide/htbw-in-home-assistant.md` (Operational) updates Places and Known limitations.
No new document; no Open Decision identifier issued; no classification or count change; no ADR change.

**Updated 2026-12-10 (Issue #226, native Area icons and Places button consistency; Owner clarification)**:
`decision-ledger.md` (Canonical governance) records **DL-174** (native Area pictures and icons take
precedence over BehavesWell branding in Place cards and headers; Merged Places keep the generic icon;
one Home Assistant button geometry for the Places toolbar), with no supersession.
`../patterns/ui-patterns.md` and `../architecture/htbw-framework-aligned-ux-and-information-architecture.md`
(Active — subordinate) gain DL-174 notes. `../development/implementation-checklist.md`,
`home-assistant-quality.md`, and `../user-guide/htbw-in-home-assistant.md` (Operational) are updated.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XI (§91 – §94). No new
document; no Open Decision identifier issued; no classification or count change; no ADR change.

**Updated 2026-12-10 (Issue #226, Native-First Deviation Approval Gate and native icon architecture
review; Owner directive)**: `decision-ledger.md` (Canonical governance) records **DL-175** (every material
deviation from native Home Assistant standards needs explicit, use-case-specific Owner approval; Home
Assistant's icons are the foundation), with an annotation amending DL-172 §1 in part.
`home-assistant-distribution-and-quality-standard.md` (Operational) gains §6.2, the single authoritative
statement of the gate, its Native-First assessment and deviation record. `../../AGENTS.md`,
`../development/implementation-checklist.md`, `home-assistant-quality.md`, and
`../../.github/ISSUE_TEMPLATE/feature_or_architecture.yml` (Operational) refer to it.
`../patterns/ui-patterns.md` (Active — subordinate) and `../architecture/home-assistant-boundary.md`
(Canonical) gain DL-175 notes. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains
Part XII (§95 – §100), the icon decision package. No new document; no Open Decision identifier issued; no
classification or count change; no ADR change.

**Updated 2026-12-10 (Issue #226, native icon display through `ha-icon`; Owner approval of Part XII
Option D + B1)**: `decision-ledger.md` (Canonical governance) records **DL-176**, the scoped DL-175
exception (five Places surfaces; one adapter; fallback; testing, maintenance and renewal conditions).
`../patterns/ui-patterns.md` (Active — subordinate) records the approved deviation.
`../architecture/home-assistant-boundary.md` (Canonical) gains the standing per-release re-verification
obligation. `home-assistant-quality.md`, `../development/implementation-checklist.md`, and
`../user-guide/htbw-in-home-assistant.md` (Operational) are updated.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XIII (§101 – §104),
including the resource-picker icon review and its pending deviation record. No new document; no Open
Decision identifier issued; no classification or count change; no ADR change.

**Updated 2026-12-10 (Issue #226, DL-176 Owner runtime acceptance; resource-picker icon decision
package)**: `decision-ledger.md` (Canonical governance) records the Owner's runtime acceptance of DL-176
(commit `69124d7`) in a note after the DL-175 annotation. `behaveswell-core-architecture-consolidation-review.md`
(Operational) gains Part XIV (§105 – §110): the acceptance quotation, the resource-picker icon root
cause, Home Assistant's icon precedence, supported and unsupported mechanisms, and the DL-175 decision
package (Owner approval pending; nothing implemented). `../patterns/ui-patterns.md` (Active —
subordinate) records the acceptance and the picker icon gap. No new document; no Open Decision identifier
issued; no classification or count change; no ADR change; no code change.

**Updated 2026-12-10 (Issue #226, native entity icons in the Devices & Capabilities selectors; Owner
approval of §109 Option E(1))**: `decision-ledger.md` (Canonical governance) records **DL-177**, a
separate scoped DL-175 exception (`ha-state-icon`; two surfaces; one adapter; fallback, fresh-load,
testing, maintenance and renewal conditions). `../patterns/ui-patterns.md` (Active — subordinate)
records the approved deviation. `../architecture/home-assistant-boundary.md` (Canonical) gains the
standing per-release re-verification obligation. `home-assistant-quality.md`,
`../development/implementation-checklist.md`, and `../user-guide/htbw-in-home-assistant.md`
(Operational) are updated. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XV (§111 – §114) and
marks §109 approved. No new document; no Open Decision identifier issued; no classification or count
change; no ADR change.

**Updated 2026-12-10 (Issue #226, Owner runtime result for the resource-picker icons; Room Environment
source icons; Asset Intelligence icon investigation)**: `decision-ledger.md` (Canonical governance)
records the Owner's bounded runtime result for DL-177 (PASS FOR TESTED FUNCTIONALITY, commit `f791959`)
in a note, the DL-178 annotation, and **DL-178** (DL-177 extended to Room Environment selected-source
icons; icon authority standard). `../patterns/ui-patterns.md` (Active — subordinate) records the
extension and the icon authority standard. `../architecture/home-assistant-boundary.md` (Canonical)
extends the DL-177 per-release obligation to Room Environment. `home-assistant-quality.md` and
`../development/implementation-checklist.md` (Operational) are updated.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XVI (§115 – §119),
including the Asset icon investigation and its decision package (Owner decision pending). No new
document; no Open Decision identifier issued; no classification or count change; no ADR change.

**Updated 2026-12-10 (Issue #226, DL-178 Owner runtime acceptance; Merged Place resource discovery;
Slice 2 acceptance inventory)**: `decision-ledger.md` (Canonical governance) records the Owner's
runtime acceptance of DL-178 (commit `f730c1f`) and the Owner's deferral of Asset icon fidelity to the
governed Asset absorption work, with its future requirement, in notes after the DL-178 annotation.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XVII (§120 – §123):
the acceptance, the Kitchen speaker investigation (root cause UNKNOWN; no BehavesWell defect found), the
remaining Slice 2 acceptance inventory, and the Asset deferral; §118 is marked deferred.
`../patterns/ui-patterns.md` (Active — subordinate) records both. No new document; no Open Decision
identifier issued; no classification or count change; no ADR change; no runtime code change.

**Updated 2026-12-10 (Issue #226, consolidated Owner runtime evidence; Merged Place Save and sequential
selector corrections)**: `decision-ledger.md` (Canonical governance) records the Owner's decision that
native Area deletion stays in Home Assistant's own Area management, in a note.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XVIII (§124 – §127).
`../patterns/ui-patterns.md` (Active — subordinate) records the corrected combobox opening and Save
comparison. No new document; no Open Decision identifier issued; no classification or count change; no
ADR change.

**Updated 2026-12-11 (Issue #226, Owner runtime PASS for the Merged Place Save and sequential selector
corrections; P-09 recovery decision package; Slice 2 gate reconciliation)**: `decision-ledger.md`
(Canonical governance) records the Owner's runtime PASS for commit `a337fb4` in a note.
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XIX (§128 – §137): the
Owner statement, the P-09 lifecycle findings against Core 2026.11.0 and 2026.12.2, a proposed recovery
record, storage contract and Repairs workflow, proposed acceptance criteria, the Native-First and
Gold/Platinum assessments, the remaining Slice 2 matrix and Owner decisions M-1 – M-8, none accepted.
`../models/room-configuration.md` (Canonical) and `../development/implementation-checklist.md` gain
dated pointers marked as proposal only. No new document; no Open Decision identifier issued; no
classification or count change; no ADR, contract or runtime code change.

**Updated 2026-12-11 (Issue #226, DL-179: Configuration Recovery Foundation and Merged Place recovery)**:
`decision-ledger.md` (Canonical governance) adds **DL-179** (Owner decisions M-1 – M-8) and marks the
earlier Part XIX note as decided. `../contracts/room-configuration-contract.md` (Canonical) gains the
*Merged Place recovery after unexpected deletion* guarantees. `../models/room-configuration.md` and
`../models/operational-trust.md` (Canonical) gain dated DL-179 notes (configuration recovery is not
authorization recovery). `../architecture/home-assistant-boundary.md` (Canonical) gains the DL-179
re-verification obligation. `behaveswell-core-architecture-consolidation-review.md` (Operational) gains
Part XX (§138 – §149). `home-assistant-quality.md`, `../development/implementation-checklist.md` and
`../user-guide/htbw-in-home-assistant.md` record the implementation, its checks and the household
experience. No new document; no Open Decision identifier issued; no classification or count change; no
ADR change.

**Updated 2026-12-11 (Issue #226, Merge/Unmerge form buttons and frontend delivery)**:
`behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXI (§150 – §153). It
records the Owner-observed rectangular buttons, the verified root cause (the Merge form was not
corrected, and the browser reused unfingerprinted modules), the correction and the visual evidence.
`../patterns/ui-patterns.md` adds the form-actions row to the DL-172 conventions table.
`../development/implementation-checklist.md` adds two checks. No new document; no decision; no
classification or count change; no ADR or contract change.

**Updated 2026-12-11 (Issue #226, Owner runtime PASS for Merge/Unmerge button conformity; P-09 runtime
plan; M-6; Slice 2 gates)**:

- `decision-ledger.md` (Canonical governance) gains a dated note recording the Owner's PASS for
  `6c42926`; no decision row changes.
- `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXII (§154 – §160):
  - the acceptance record and the fingerprint lifecycle;
  - the P-09 Owner runtime checklist;
  - the M-6 decision summary (Option A recommended; not decided);
  - the read-only legacy-button review;
  - the Slice 2 acceptance matrix, which supersedes §135.
- `../patterns/ui-patterns.md` and `../development/implementation-checklist.md` gain dated pointers.

No new document; no Open Decision identifier issued; no classification or count change; no ADR,
contract or runtime code change.

**Updated 2026-12-11 (Issue #226, DL-179 M-6 Option A; remaining Places buttons)**:

- `decision-ledger.md` (Canonical governance) records the Owner's M-6 Option A decision in a dated
  note and in DL-179 §6. The earlier lifecycle-review text is kept as history.
- `../architecture/home-assistant-boundary.md` and `../models/operational-trust.md` (Canonical) gain
  the Integration-removal rule.
- `home-assistant-quality.md` (docs-removal-instructions evidence) is updated.
- `../user-guide/htbw-in-home-assistant.md` explains that removing the whole Integration differs
  from deleting one Merged Place.
- `../development/implementation-checklist.md` replaces the pending-M-6 check.
- `../patterns/ui-patterns.md` records the five corrected buttons.
- `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXIII
  (§161 – §163).
- `../../README.md` states when a Home Assistant restart is needed after deployment.

No new document; no new decision row; no classification or count change; no ADR or contract change.

**Updated 2026-12-11 (Issue #226, P-09 Owner runtime PASS; native Room configuration and product
branding investigations)**:

- `decision-ledger.md` (Canonical governance) gains a dated note recording the Owner's P-09 core
  recovery lifecycle runtime PASS and the scenarios that stay automated evidence only. No decision row
  changes.
- `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXIV
  (§164 – §170):
  - the P-09 evidence;
  - the formal P-09 acceptance recommendation;
  - Packages A (native Room configuration), B (Core branding) and C (Voice Evidence App branding);
  - the Slice 2 matrix, which supersedes §159 and §163.
- `../development/implementation-checklist.md` records the P-09 result and a Room subentry-flow
  check.
- `home-assistant-quality.md` notes that the reconfiguration-flow evidence depends on the Room
  subentry flow, and points the App icon gap to §168.

No new document; no new decision row; no classification or count change; no ADR, contract, runtime
code or asset change.

**Updated 2026-12-15 (Issue #226, native Integration configuration target and Room persistence decision
package)**:

- `decision-ledger.md` (Canonical governance) gains a dated note recording the Owner's target
  experience as direction only. No decision row changes, and DL-151, #162 decision B and DL-179 are
  unchanged.
- `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXV (§171 – §183):
  - the consumer inventory;
  - why the rows cannot be hidden;
  - the Asset Intelligence comparison;
  - Options A, B and C;
  - the migration proposal;
  - the P-09, M-5, Gold and People implications;
  - acceptance tests;
  - Owner decisions D1 – D8.
- `../architecture/home-assistant-boundary.md`, `../models/room-configuration.md`,
  `../contracts/room-configuration-contract.md` (OD-01 note) and `../patterns/ui-patterns.md` gain
  pointers.
- `../development/implementation-checklist.md` and `home-assistant-quality.md` are updated.

No new document; no new decision row; no ADR or contract decision change; no runtime code change.

**Updated 2026-12-15 (Issue #226, formal P-09 acceptance; Integration reconciliation; branding issues;
Slice 2 procedures)**:

- `decision-ledger.md` (Canonical governance) records the Owner's formal P-09 acceptance, with
  its evidence boundaries, in a dated note and a DL-179 pointer. The decision text is unchanged.
- `behaveswell-core-architecture-consolidation-review.md` (Operational) gains Part XXVI
  (§184 – §192):
  - P-09 acceptance;
  - the Part XXV reconciliation, with the External Storage and Voice Evidence safeguards;
  - the Gold replacement evidence;
  - branding issues #227 and #228;
  - the Slice 2 matrix, which supersedes §169;
  - Owner procedures;
  - the narrow-navigation requirement;
  - the open decisions.
- `../development/implementation-checklist.md` and `../patterns/ui-patterns.md` gain pointers.

No new document; no new decision row; no ADR, contract, code or asset change.

**Updated 2026-12-16 (Issue #226, Request Classification and Release Assignment Policy; Owner
authorization)**:

- `decision-ledger.md` (Canonical governance) gains **DL-180**, which records the Owner-approved
  policy and its incorporation.
- `../../AGENTS.md` (Operational) holds the policy's authoritative text, which the Owner placed there.
- `../../.github/copilot-instructions.md` (Operational) points GitHub Copilot to that text.
- `../../.github/ISSUE_TEMPLATE/feature_or_architecture.yml` gains primary classification, release,
  environment and intake-record fields.
- `../blueprint/README.md` and `../blueprint/release-reconciliation.md` (Operational — PROPOSED)
  record the vocabulary adjustment (see section 18).

No new document; one new decision row (DL-180); no ADR or contract change; no release reassignment;
no code or asset change.

**Updated 2026-12-16 (Issue #226, Foundation decision package)**: one new document,
`../blueprint/foundation-decision-package.md` (Operational, PROPOSED; see section 18). No decision row,
ADR, contract, application code or test change; nothing is approved.

**Updated 2026-12-16 (Issue #226, Foundation architecture)**: one new document,
`../blueprint/foundation-architecture.md` (Operational, PROPOSED; see section 18). No decision row, ADR,
contract, application code or test change; nothing is approved.

**Updated 2026-12-16 (Issue #226, Requirements Baseline and Requirement Traceability Gate)**:

- `decision-ledger.md` (Canonical governance) gains **DL-181**, the Owner's Release 1.0 planning
  baseline and the Requirements Baseline, and **DL-182**, the Requirement Traceability Gate.
- `../../AGENTS.md` (Operational) holds the gate's authoritative text.
- `../../.github/copilot-instructions.md` (Operational) points GitHub Copilot to it.
- `../../.github/ISSUE_TEMPLATE/feature_or_architecture.yml` gains a required Requirement IDs field.
- `../blueprint/requirements-baseline.md` is new and generated (see section 18), with the
  non-Markdown view `../blueprint/requirements-inventory.html`.

One new document (`requirements-baseline.md`, Operational); two new decision rows (DL-181, DL-182); no
ADR or contract change; no release reassignment; no application code or test change.

**Updated 2026-12-19 (Issue #226, Music Assistant assessment and optional Explainability App; DL-183, DL-185)**:
the counts are corrected for `../architecture/music-assistant-mcp-impact-assessment.md` (Active —
subordinate, added 2026-12-19 without a count update: +1 to Active — subordinate and Total classified)
and gain `../../design/prototypes/issue-226-explainability/README.md` (Operational — experimental
prototypes, section 17: +1 to Operational and Total classified). `decision-ledger.md` gains DL-185. No
ADR, contract, application code or test change; nothing is approved.

**Updated 2026-12-19 (Issue #226, Foundation acceptance preparation; DL-186)**: `decision-ledger.md`
gains DL-186; `../visual-canon/README.md`, `../architecture/behaveswell-visual-identity-and-iconography.md`
(§15.5) and `../../design/prototypes/issue-226-explainability/README.md` record the Owner's selection of
Explainability A. No new Markdown document; every classification and count is unchanged. No ADR,
contract, application code or test behaviour change; nothing is approved.

**Updated 2026-12-19 (Issue #226, identity-evidence privacy reconciliation; DL-187)**: adds
`../blueprint/identity-evidence-privacy-reconciliation.md` (Operational — PROPOSED: +1 to Operational
and Total classified); `decision-ledger.md` gains DL-187. No ADR, contract, application code or test
change; nothing is approved.

**Updated 2026-12-19 (Issue #226, authorization restore integrity; DL-188)**: adds
`../blueprint/authorization-restore-integrity.md` (Operational — PROPOSED: +1 to Operational and Total
classified); `decision-ledger.md` gains DL-188. No ADR, contract, application code or test change;
nothing is approved.

**Updated 2026-12-19 (Issue #226, readiness review)**: no new Markdown document; every classification and
count is unchanged; nothing is approved.

**Updated 2026-12-19 (Issue #226, six component decisions approved; DL-191 to DL-197)**: no new Markdown
document; every classification count is unchanged. `foundation-contract.md` and
`room-configuration-contract.md` are revised; `decision-ledger.md` gains DL-191 to DL-197. No ADR or
application code changed.

**Updated 2026-12-19 (Issue #226, DEC-05 approved; DL-190)**: no new Markdown document; every
classification count is unchanged. `authorization-restore-integrity.md` moves from PROPOSED to
Owner-approved within Operational, and `operational-trust-contract.md` is revised. `decision-ledger.md`
gains DL-190. No ADR or application code changed.

**Updated 2026-12-19 (Issue #226, Owner restore model; DL-189)**: no new Markdown document; every
classification and count is unchanged. `decision-ledger.md` gains DL-189. No ADR, contract, application
code or test change; nothing is approved.

| Category | Count |
|---|---|
| New canonical documents | 87 |
| Revised in place | 3 (`README.md`, `concierge-contract.md`, `../contracts/identity-contract.md`) |
| **Canonical total** (87 new + 3 revised) | **90** |
| Marked Active — subordinate | 24 |
| Marked Historical — superseded | 83 |
| Marked Historical illustration (`examples/`) | 16 |
| Marked Historical — planning/closure record | 2 |
| **Historical total** | **101** |
| Operational | 22 |
| **Total classified** | **236** |
| **Unclassified** | **0** |
| **Deleted** | **0** |

Every Markdown file in this repository carries a `> **Document status: ...**` banner immediately
after its H1. No file was deleted, moved, or renamed by the refoundation.

Three canonical documents were added after the original refoundation count of 181 files, under the
temporal-record governance decisions: `../models/temporal-record.md`,
`../architecture/adr-historical-explainability-and-historical-truth.md`, and
`../architecture/adr-temporal-record-model.md`. See
[decision-ledger.md](decision-ledger.md) entries **DL-24** through **DL-27**.

Two further canonical documents were added under the resident-communication governance decisions,
bringing the total to 186: `../models/communication.md` and
`../architecture/adr-resident-communication-and-delivery-separation.md`. See
[decision-ledger.md](decision-ledger.md) entries **DL-28** and **DL-29**.

---

**Updated 2026-12-22 (UI design governance; DL-214)**: adds `../patterns/core-object-experience-standard.md` (Active — subordinate; 0.1.0): the Owner-approved Places, People and Assets direction as a standard. `decision-ledger.md` (Canonical governance) gains **DL-214**. `../patterns/ui-patterns.md` (Active — subordinate) gains a dated pointer section, and `../architecture/htbw-framework-aligned-ux-and-information-architecture.md` (Active — subordinate) a dated note under §18. No contract, ADR, code or requirement change; nothing implemented.

---

**Updated 2026-12-22 (WP-19 Place Overview and Setup, Phase 1; DL-215)**: `decision-ledger.md` (Canonical governance) gains **DL-215**, the Owner authorization of WP-19. `../patterns/core-object-experience-standard.md` (Active — subordinate) becomes 0.2.0: its implementation status records Places Phase 1 in Core 0.5.0 (not accepted), and L-1 and L-2 record the choices applied. `../patterns/ui-patterns.md` (Active — subordinate) gains the *Place Overview and Setup, Phase 1* record (no new deviation). Adds `../reference-home/production-behavior-preservation/concierge-helper-inventory.md` (Operational). The work-package register gains WP-19 (Issue #265). No contract, ADR or requirement change.

---

**Updated 2026-12-22 (DEC-07, DEC-13 and DEC-15 Owner approved; WP-14, WP-11 and WP-12; DL-216 to DL-218)**: `decision-ledger.md` (Canonical governance) gains **DL-216** (DEC-07: reconfiguration-flow recorded as exempt for the current configuration model), **DL-217** (DEC-13: Room Environment Primary Authority) and **DL-218** (DEC-15: narrow-screen navigation). `../contracts/room-configuration-contract.md` (Canonical) gains *Primary Authority record*, which generates BW-REQ-2264 to BW-REQ-2272, and amends in place the *Derived projection* bullets (BW-REQ-0083, BW-REQ-0088 keep their IDs) and corrects the stale Reconfigure Room wording (59.5). `../models/room-configuration.md` (Canonical) corrects the same stale wording. `home-assistant-quality.md` (Operational) records the reconfiguration-flow rule as EXEMPT with its evidence and future obligation; no new Gold claim. `../patterns/ui-patterns.md` (Active — subordinate) gains the narrow-screen navigation and Room Environment Primary Authority records; `../patterns/core-object-experience-standard.md` (Active — subordinate) becomes 0.3.0. `../blueprint/foundation-architecture.md`, `../blueprint/foundation-decision-package.md` and `../blueprint/release-1-implementation-baseline.md` (0.15.0) and their registers record the approvals; `scripts/blueprint/requirements.py` maps the new contract section to CAP-008 and clears the coverage condition of a decision approved only in `owner-decisions.json`. Runtime: Core 0.6.0. Nothing is Owner accepted.

---

**Updated 2026-12-22 (WP-11 and WP-12 Owner accepted, WP-14 closed; DL-219)**: `decision-ledger.md` (Canonical governance) gains **DL-219**, the Owner's runtime acceptance of WP-11 and WP-12 on Core 0.6.0 at `f5d5d6d` and the directed WP-14 governance closure. `../blueprint/registers/work-packages.json` marks WP-11, WP-12 and WP-14 COMPLETED with their acceptance records; requirement-level acceptance covers BW-REQ-2273 (new, from DL-218 clause 1) and BW-REQ-2264 to BW-REQ-2270 and BW-REQ-2272. `../blueprint/registers/capabilities.json` lists the requirements each existing feature-level acceptance covered (CAP-009, CAP-110), and `scripts/blueprint/requirements.py` no longer extends a feature-level acceptance to a requirement minted later, and skips ledger clauses headed *Recording notes*. `../blueprint/release-1-implementation-baseline.md` (0.16.0), `home-assistant-quality.md` (Operational), `../patterns/ui-patterns.md` and `../patterns/core-object-experience-standard.md` (0.3.1; both Active — subordinate) record the acceptance. No runtime change; WP-19 unchanged.

---

**Updated 2026-12-22 (WP-19 Owner accepted; DL-220)**: `decision-ledger.md` (Canonical governance) gains **DL-220**, the Owner's runtime acceptance of WP-19 (Place Overview and Setup, Phase 1) on Core 0.6.0 at `f5d5d6d`. `../blueprint/registers/work-packages.json` marks WP-19 COMPLETED (no requirement of its own) and carries BW-REQ-2271 to WP-15. `../blueprint/release-1-implementation-baseline.md` (0.17.0), `../patterns/ui-patterns.md` and `../patterns/core-object-experience-standard.md` (0.3.2; both Active — subordinate) record the acceptance. No runtime change; the Phase 2 capabilities stay deferred.

---

**Updated 2026-12-22 (Release 1.0 Capability Delivery Map)**: adds `../blueprint/release-1-capability-delivery-map.md` (Operational; not yet approved by the Owner) and its registers; see the dated blueprint revision above. No other document changed.

---

**Updated 2026-12-22 (Delivery Map approved; MS-1 engineering delta; DL-221)**: `decision-ledger.md` (Canonical governance) gains **DL-221**, the Owner's approval of the Release 1.0 Capability Delivery Map and authorization to complete the Places and Foundation scope. `../blueprint/release-1-capability-delivery-map.md` (0.2.0) is approved and holds the one MA-1 Owner checklist; see the dated blueprint revision above. No other Markdown document changed beyond the generated blueprint views.

---

**Updated 2026-12-22 (MA-1 Owner results and Unsaved Changes Protection; DL-222, DL-223)**: `decision-ledger.md` (Canonical governance) gains **DL-222**, the Owner's six MA-1 test results on Core 0.6.0 (MA-1 not complete), and **DL-223**, the Owner-approved Core-Wide Unsaved Changes Protection standard. `../patterns/ui-patterns.md` (Active — subordinate) gains the *Unsaved Changes Protection* record with the surface inventory, amending the *Rename* appearance for the dirty state only. `../blueprint/release-1-capability-delivery-map.md` (0.3.0) and `../blueprint/release-1-implementation-baseline.md` (0.19.0) record them; see the dated blueprint revision above. Nothing is implemented or accepted.

**Updated 2026-12-23 (WP-19A Unsaved Changes Protection built; DL-224)**: `decision-ledger.md` (Canonical governance) gains **DL-224**, the Owner's integration-wide scope and completion gate for the Unsaved Changes Protection standard. `../patterns/ui-patterns.md` (Active — subordinate) records the standard as implemented: the shared mechanism, the navigation routes, the Native-First assessment with the Home Assistant sidebar limitation, the surface inventory, and the *Rename* convention for the unsaved states. `../blueprint/release-1-capability-delivery-map.md` (0.4.0) and `../blueprint/release-1-implementation-baseline.md` (0.20.0) record them; see the dated blueprint revision above. WP-19A awaits Owner acceptance.

**Updated 2026-12-23 (WP-19A Owner accepted; DL-225)**: `decision-ledger.md` (Canonical governance) gains **DL-225**, the Owner's acceptance of WP-19A on Core 0.6.1, the sidebar navigation exception and the MS-1 evidence reconciliation. `../patterns/ui-patterns.md` (Active — subordinate) records the standard as Owner accepted and the sidebar route as an explicit exception. `../blueprint/release-1-capability-delivery-map.md` (0.5.0) and `../blueprint/release-1-implementation-baseline.md` (0.21.0) record them; see the dated blueprint revision above.

**Updated 2026-12-23 (MA-1 accepted; DL-226)**: `decision-ledger.md` (Canonical governance) gains **DL-226**, the Owner's resource selector PASS, DEC-06 Keep and WP-17 evidence acceptance, with the MA-1 completion, MS-1 package closures and CAP-112 reconciliation. `../blueprint/foundation-conformance-evidence.md` (Operational) is Owner accepted. See the dated blueprint revision above.

**Updated 2026-12-23 (WP-20 People Slice 3)**: `../patterns/ui-patterns.md` (Active — subordinate) adds the Add Person form to the Unsaved Changes surface inventory; `../patterns/core-object-experience-standard.md` (Active — subordinate) records People Slice 3 as implemented, Owner acceptance pending. See the dated blueprint revision above.

**Updated 2026-12-23 (WP-20 People alignment; DL-227)**: `decision-ledger.md` (Canonical governance) gains **DL-227**, the Owner's People experience alignment, Guest, native Person administration and native administration authorization rule. `../patterns/ui-patterns.md` (Active — subordinate) replaces the Add Person form with the Person dialog in the Unsaved Changes surface inventory and records DL-227 under People. `../patterns/core-object-experience-standard.md` (Active — subordinate, 0.4.0) records the People cards, Guest, Person Overview and Setup and the Person dialog as implemented, Owner acceptance pending.

**Updated 2026-12-23 (WP-20 People lifecycle and Guest alignment; DL-228)**: `decision-ledger.md` (Canonical governance) gains **DL-228**, the Owner's Guest semantics, native Person ownership (no native Person deletion from Core) and the Remove BehavesWell Setup reset contract. `../patterns/ui-patterns.md` (Active — subordinate) records DL-228 under People and in the Unsaved Changes surface inventory. `../patterns/core-object-experience-standard.md` (Active — subordinate, 0.5.0) records the approved Guest wording, the native Person ownership rule and the Remove BehavesWell Setup standard, not yet built.


**Updated 2026-12-29 (Home Assistant contributors site review)**: `home-assistant-distribution-and-quality-standard.md` (Operational) gains §1.1, which part of Home Assistant's current documentation to read for each kind of change; `home-assistant-quality.md` (Operational) gains §7.1, the review findings. Old documentation addresses are replaced in `../architecture/home-assistant-boundary.md`, `../architecture/performance-aware-voice-processing-specification.md`, `../architecture/behaveswell-visual-identity-and-iconography.md` and the blueprint registers; accepted ADRs and ledger rows are unchanged.

**Revised 2026-12-29 (outcomes of the contributors site review, DL-253; Issues #259 and #225).** No new Markdown file. `decision-ledger.md` adds DL-253. `home-assistant-quality.md` records the measured test coverage and that Gold is not currently met. `../../README.md` adds the coverage command. `../blueprint/release-1-implementation-baseline.md` is 0.51.0.

**Revised 2026-12-29 (restored backups, DL-190; WP-24; Issues #251, #226 and #225).** No new Markdown file and no new decision. `../contracts/operational-trust-contract.md` and `../blueprint/authorization-restore-integrity.md` record the authorization restore integrity contract as implemented with automated tests only; the latter gains section 19, what is built and its limits. `../blueprint/foundation-architecture.md` names G-3 as the open obligation. `../blueprint/release-1-implementation-baseline.md` is 0.52.0.

**Revised 2026-12-29 (what a restore changed, DL-254; WP-24; Issues #251 and #225).** No new Markdown file. `decision-ledger.md` adds DL-254 and two supersessions. `../contracts/operational-trust-contract.md` adds the reversed revocation, the exceptions-only list and the item-by-item decision; `../blueprint/authorization-restore-integrity.md` section 19 follows. `../blueprint/release-1-implementation-baseline.md` is 0.53.0.

**Revised 2026-12-29 (English voice enrollment phrases, DL-255; Issue #163).** No new Markdown file. `decision-ledger.md` adds DL-255. `../architecture/adr-wyoming-compatible-voice-evidence-runtime.md` §33.2 lists the ten approved English enrollment phrases.

**Revised 2026-12-29 (test coverage of every module, WP-70; Issue #259).** No new Markdown file and no new decision. `home-assistant-quality.md` records that `test-coverage` now passes and that no tier is claimed until every rule is assessed again. `../../README.md` follows the coverage check. `../blueprint/release-1-implementation-baseline.md` is 0.54.0.

**Revised 2026-12-29 (identity level of each protected service, DL-248 clause 7; WP-24; Issues #251, #248 and #242).** No new Markdown file and no new decision. `../contracts/foundation-contract.md` says the identity level is built. `../blueprint/release-1-implementation-baseline.md` is version 0.55.0.

**Revised 2026-12-29 (access and disclosure evaluation, DL-34, DL-72 and DL-126; a restored identity level is told, DL-254; WP-24; Issue #251).** No new Markdown file and no new decision. `../blueprint/release-1-implementation-baseline.md` is version 0.56.0.

**Revised 2026-12-29 (thermostats and shades are comfort, door access is strict, DL-256; WP-24; Issue #251).** No new Markdown file. `decision-ledger.md` records DL-256 and what it supersedes. `../contracts/foundation-contract.md` adds door access to what starts with view only; `../contracts/operational-trust-contract.md` and `../models/operational-trust.md` no longer give a heat source as a safety example. `../blueprint/release-1-implementation-baseline.md` is version 0.57.0.

**Revised 2026-12-29 (approval on the person's own phone or tablet for security, occupancy strict, comfort readings, DL-257; WP-24; Issue #251).** No new Markdown file. `decision-ledger.md` records DL-257 and what it supersedes. `../contracts/operational-trust-contract.md` adds which confirmation the household's own things need; `../models/operational-trust.md` names the approved mechanism and that it is unverified. `../blueprint/release-1-implementation-baseline.md` is version 0.58.0.

**Revised 2026-12-29 (security levels, and voice policy apart from them, DL-258; WP-24, WP-61; Issues #251 and #256).** No new Markdown file. `decision-ledger.md` records DL-258 and what it supersedes. `../contracts/operational-trust-contract.md` adds the security levels and what each needs by voice, and corrects occupancy; `../contracts/foundation-contract.md` names the security level where it named the identity level. `../blueprint/release-1-implementation-baseline.md` is version 0.59.0.

**Revised 2026-12-29 (Confirm person, and how sure to be where each thing is set up, DL-259; WP-24, WP-61; Issues #251 and #256).** No new Markdown file. `decision-ledger.md` records DL-259 and what it supersedes. `../contracts/operational-trust-contract.md` replaces the three security levels with Confirm person, the level and a 2nd approval; `../contracts/foundation-contract.md` adds Rooms and Guest. `../blueprint/release-1-implementation-baseline.md` is version 0.60.0.

**Revised 2026-12-29 (the established identity levels for how sure to be who asks, DL-260; WP-24; Issue #251).** No new Markdown file. `decision-ledger.md` records DL-260 and what it supersedes; `../contracts/operational-trust-contract.md` names the five levels. `../blueprint/release-1-implementation-baseline.md` is version 0.61.0.

**Revised 2026-12-29 (which capabilities start with Confirm person on, DL-261; WP-24; Issue #251).** No new Markdown file. `decision-ledger.md` records DL-261 and what it supersedes; `../contracts/operational-trust-contract.md` adds the everyday readings and Room Posture. `../blueprint/release-1-implementation-baseline.md` is version 0.62.0.

**Revised 2026-12-29 (who changes a Person's page, DL-262; WP-21, WP-24, WP-25, WP-83; Issues #225, #251, #248, #261).** No new Markdown file. `decision-ledger.md` records DL-262 and what it supersedes; `../contracts/foundation-contract.md` says who changes what; `../patterns/ui-patterns.md` names who sees a Person's own devices and services. `../blueprint/release-1-implementation-baseline.md` is version 0.63.0.

**Revised 2026-12-29 (Voice Enrollment, DL-263; WP-21, WP-22; Issues #225, #163).** No new Markdown file. `decision-ledger.md` records DL-263 and what it supersedes; `../contracts/identity-contract.md` says how enrolling gives consent and what Delete does; `../patterns/ui-patterns.md` describes the card and the dialog. The App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe version 0.2.0. `../blueprint/release-1-implementation-baseline.md` is version 0.64.0.

**Revised 2026-12-29 (finishing an enrollment later, and the page of somebody with a caretaker, DL-264; WP-21, WP-22, WP-25, WP-83; Issues #225, #163, #248, #261).** No new Markdown file. `decision-ledger.md` records DL-264 and what it supersedes; `../contracts/identity-contract.md` (Contracts A and B, the consent disclosure) and `../contracts/foundation-contract.md` (who changes a Person's page) are amended; `../patterns/ui-patterns.md` describes *Finish later* and *Cancel*. The App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe version 0.3.0. `../blueprint/release-1-implementation-baseline.md` is version 0.65.0.

**Revised 2026-12-29 (consent does not stand without a voiceprint or an enrollment, DL-265; WP-21, WP-22; Issues #225, #163).** No new Markdown file. `decision-ledger.md` records DL-265 and what it supersedes; `../contracts/identity-contract.md` (the consent disclosure) gains two obligations; `../patterns/ui-patterns.md` says how the card reads. `../blueprint/release-1-implementation-baseline.md` is version 0.66.0.

**Revised 2026-12-29 (how each enrollment phrase was recorded, and recording through a voice assistant, DL-266; WP-22; Issue #163).** No new Markdown file. `decision-ledger.md` records DL-266; `../contracts/identity-contract.md` (Contract B) says where capture provenance is kept and when it goes; `../patterns/ui-patterns.md` describes *Recorded with*. `../blueprint/release-1-implementation-baseline.md` is version 0.67.0.

**Revised 2026-12-29 (recording enrollment phrases through a voice assistant, DL-267; WP-22; Issue #163).** No new Markdown file. `decision-ledger.md` records DL-267 with its Native-First deviation record; `../contracts/identity-contract.md` states the rules; `../patterns/ui-patterns.md` describes *Record with*. `../blueprint/release-1-implementation-baseline.md` is version 0.68.0.

**Revised 2026-12-29 (voice matching ahead of the fusion rules, DL-268; WP-91; Issue #164).** No new Markdown file. `decision-ledger.md` records DL-268; `../contracts/identity-contract.md` states what the App answers before Match Levels are calibrated; the Voice Evidence App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe version 0.4.0. `../blueprint/release-1-implementation-baseline.md` is version 0.69.0.

**Revised 2026-12-29 (a Voiceprint keeps improving, DL-269; WP-91; Issue #164).** No new Markdown file. `decision-ledger.md` records DL-269; `../contracts/identity-contract.md` states the rules for continued learning. `../blueprint/release-1-implementation-baseline.md` is version 0.70.0.

**Revised 2026-12-29 (the household voice accuracy test, DL-270; WP-91; Issue #164).** No new Markdown file. `decision-ledger.md` records DL-270; `../contracts/identity-contract.md` states the rules for the test. `../blueprint/release-1-implementation-baseline.md` is version 0.71.0.

**Revised 2026-12-29 (trackers that may help recognize a Person, DL-271; WP-21, WP-23; Issues #225 and #247).** No new Markdown file. `decision-ledger.md` records DL-271; `../contracts/identity-contract.md` states the rules. `../blueprint/release-1-implementation-baseline.md` is version 0.72.0.

**Revised 2026-12-30 (Core Settings decides what is available and new capabilities wait for a review, DL-272; WP-24, WP-25, WP-83; Issue #251).** No new Markdown file. `decision-ledger.md` records DL-272; `../contracts/foundation-contract.md` and `../contracts/operational-trust-contract.md` state the rules; `../patterns/ui-patterns.md` the presentation. `../blueprint/release-1-implementation-baseline.md` is version 0.73.0.

**Revised 2026-12-30 (BehavesWell Core square icon, DL-274; WP-73; Issue #227).** No new Markdown file. `decision-ledger.md` records DL-274; `../architecture/behaveswell-visual-identity-and-iconography.md` section 15.9 is resolved; `../visual-canon/README.md` and `home-assistant-quality.md` name the new icon. `../blueprint/release-1-implementation-baseline.md` is version 0.76.0.

**Revised 2026-12-30 (Voice Evidence and Explainability App icons, DL-275; WP-73; Issue #228).** No new Markdown file. `decision-ledger.md` records DL-275; `../architecture/behaveswell-visual-identity-and-iconography.md` section 15.10, `../visual-canon/README.md`, `home-assistant-quality.md` and the App's `CHANGELOG.md` say that the App has its icon. The user guide and the READMEs don't describe icons and needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.77.0.

**Revised 2026-12-30 (moving a capability asks first, control includes view, and the Overview and Entire Home refinements, DL-276; WP-13, WP-24, WP-25, WP-83, WP-73; Issues #226, #251, #248, #261).** No new Markdown file. `decision-ledger.md` records DL-276; `../contracts/foundation-contract.md` and `../contracts/operational-trust-contract.md` state the rules; `../patterns/core-object-experience-standard.md` is version 0.12.0 and `../patterns/ui-patterns.md` gives the presentation; `../visual-canon/README.md` and `../architecture/behaveswell-visual-identity-and-iconography.md` add the Entire Home icon; `../user-guide/htbw-in-home-assistant.md` describes Core 0.24.0. `README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.78.0.

**Revised 2026-12-30 (Home Assistant's rounding and icons for readings, and accurate wording, DL-277; WP-13, WP-25, WP-26; Issues #226, #242, #248).** No new Markdown file. `decision-ledger.md` records DL-277; `../contracts/foundation-contract.md` states the rules; `../patterns/ui-patterns.md` gives the presentation; `../user-guide/htbw-in-home-assistant.md` describes Core 0.24.1. `README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.79.0.

**Revised 2026-12-30 (Activity & Evidence from Core's own records, DL-278; WP-30B; Issue #234).** No new Markdown file. `decision-ledger.md` records DL-278; `../contracts/foundation-contract.md` states the rules; `../patterns/core-object-experience-standard.md` is version 0.13.0; `../user-guide/htbw-in-home-assistant.md` describes Core 0.25.0. `README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.80.0.

**Revised 2026-12-30 (the audit trail, the shared details popup and the explanation standard, DL-279; WP-30B; Issue #234).** No new Markdown file. `decision-ledger.md` records DL-279; `../architecture/explainability.md` holds the explanation standard; `../contracts/foundation-contract.md` states the rules; `../patterns/core-object-experience-standard.md` is version 0.14.0; `../user-guide/htbw-in-home-assistant.md` describes Core 0.26.0. `README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.81.0.

**Revised 2026-12-30 (which Room somebody is probably in, DL-280; WP-23; Issue #247).** No new Markdown file. `decision-ledger.md` records DL-280; `../contracts/identity-contract.md` states the rules; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` describe Core 0.27.0. The App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.82.0.

**Revised 2026-12-31 (Bluetooth proxies and presence sensors in Room Environment, DL-281; Issues #226, #247).** No new Markdown file. `decision-ledger.md` records DL-281; `../contracts/foundation-contract.md` states the rules; `../user-guide/htbw-in-home-assistant.md` describes Core 0.28.0. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.83.0.

**Revised 2026-12-31 (Device Trackers in Person Setup, DL-282; Issues #225, #247).** No new Markdown file. `decision-ledger.md` records DL-282; `../contracts/identity-contract.md` states the rules; `../user-guide/htbw-in-home-assistant.md` describes Core 0.29.0. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.84.0.

**Revised 2026-12-31 (Trackers offered for a Person and the room tracking guide, DL-283; Issues #225, #247, #267).** Adds `docs/user-guide/room-tracking.md` (Operational; household administrator documentation, creates no authority). `decision-ledger.md` records DL-283; `../contracts/identity-contract.md` states the rule; `../user-guide/htbw-in-home-assistant.md` describes Core 0.30.0. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.85.0.

**Revised 2026-12-31 (Device Detectors and which device decides the Room, DL-284; Issues #247, #226).** No new Markdown file. `decision-ledger.md` records DL-284; `../contracts/identity-contract.md` states the rule; `../user-guide/htbw-in-home-assistant.md` and `../user-guide/room-tracking.md` describe Core 0.31.0. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.86.0.

**Revised 2026-12-31 (BehavesWell Core in Assist, DL-285; Issues #254, #226, #243).** No new Markdown file and no runtime change. `decision-ledger.md` records DL-285 and two supersessions; `../contracts/concierge-contract.md` states the rules under *BehavesWell Core in Assist*. The guides, `../../README.md` and the App's documents needed no change: nothing is built. `../blueprint/release-1-implementation-baseline.md` is version 0.87.0.

**Revised 2026-12-31 (the Assist icon, DL-286; Issues #226, #254).** No new Markdown file. `decision-ledger.md` records DL-286; `../contracts/concierge-contract.md` adds three rules; `../patterns/ui-patterns.md` records the button and its Native-First exception; `../user-guide/htbw-in-home-assistant.md` describes Core 0.32.0. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.88.0.

**Revised 2026-12-31 (the first BehavesWell Core assistant, DL-287; Issues #254, #225, #226, #261).** No new Markdown file. `decision-ledger.md` records DL-287; `../contracts/concierge-contract.md` adds five rules and says what is built; `../patterns/ui-patterns.md` records the PIN and Assist settings; `../user-guide/htbw-in-home-assistant.md` (new section *Ask BehavesWell in Assist*), `../user-guide/room-tracking.md` and `../../README.md` describe Core 0.32.0. The App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.89.0.

**Revised 2026-12-31 (other names, and services in Assist, DL-288; Issues #254, #248, #242, #226).** No new Markdown file. `decision-ledger.md` records DL-288; `../contracts/concierge-contract.md` adds seven rules; `../patterns/ui-patterns.md` adds *Other names in vocabulary*; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` describe Core 0.33.0. The App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.90.0.

**Revised 2026-12-31 (voice requests recognized by devices, DL-289; Issues #247, #251, #254, #165).** No new Markdown file. `decision-ledger.md` records DL-289 and two supersessions; `../contracts/identity-contract.md` and `../contracts/concierge-contract.md` add four rules and amend two; `../user-guide/htbw-in-home-assistant.md`, `../user-guide/room-tracking.md` and `../../README.md` describe Core 0.34.0. The App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.91.0.

**Revised 2026-12-31 ("Who am I?", DL-290; Issue #254).** No new Markdown file. `decision-ledger.md` records DL-290; `../contracts/concierge-contract.md` adds one rule; `../user-guide/htbw-in-home-assistant.md` describes Core 0.34.1. `../../README.md` and the App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.92.0.

**Revised 2026-12-31 (web search, headlines and a preferred name, DL-291; Issues #254, #261).** No new Markdown file. `decision-ledger.md` records DL-291; `../contracts/concierge-contract.md` adds its rules; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` describe Core 0.35.0. The App's documents needed no change. `../blueprint/release-1-implementation-baseline.md` is version 0.93.0.

**Revised 2026-12-31 (Match Levels and *Train your voiceprint*, DL-292; Issues #164, #163, #165).** No new Markdown file. `decision-ledger.md` records DL-292; `../contracts/identity-contract.md` states the training, calibration and `language` rules; `../patterns/ui-patterns.md` gives the dialog; `../user-guide/htbw-in-home-assistant.md` and the App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe Core 0.36.0 and App 0.6.0. `../blueprint/release-1-implementation-baseline.md` is version 0.94.0.

**Revised 2026-12-31 (everyday voice requests are compared, DL-293, and matched by their words, DL-294; Issues #165, #164, #247, #254).** No new Markdown file. `decision-ledger.md` records DL-293 and DL-294; `../contracts/identity-contract.md` states the voice request rules; `../architecture/adr-wyoming-compatible-voice-evidence-runtime.md` section 14 notes who stands in front of speech-to-text; `../patterns/ui-patterns.md`, `../user-guide/htbw-in-home-assistant.md`, the repository `README.md` and the App's `README.md` and `DOCS.md` describe Core 0.37.0. `../blueprint/release-1-implementation-baseline.md` is version 0.95.0.

**Revised 2026-12-31 (Person Setup shows what each certainty level takes, DL-295; Issues #251, #247, #254).** No new Markdown file. `decision-ledger.md` records DL-295; `../contracts/identity-contract.md` states what must be shown and to whom; `../patterns/ui-patterns.md` and `../user-guide/htbw-in-home-assistant.md` describe Core 0.38.0. `../blueprint/release-1-implementation-baseline.md` is version 0.96.0.

**Revised 2026-12-31 (how sure a voice request is in points, DL-296, and learning from everyday requests, DL-297; Issues #247, #251, #254, #163, #164).** No new Markdown file. `decision-ledger.md` records DL-296 and DL-297, with what they supersede in Part 3; `../contracts/identity-contract.md` states both; `../patterns/ui-patterns.md`, `../user-guide/htbw-in-home-assistant.md` and `../user-guide/room-tracking.md` describe Core 0.39.0; the App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe App 0.7.0. `../blueprint/release-1-implementation-baseline.md` is version 0.97.0.

**Revised 2026-12-31 (six issues accepted and closed, DL-298; Issues #225, #226, #227, #228, #248, #260, #267).** No new Markdown file. `decision-ledger.md` records DL-298, with what it supersedes in Part 3; `../blueprint/registers/work-packages.json` marks WP-20, WP-21, WP-25 and WP-73 complete and moves BW-REQ-1366 to WP-80. `../blueprint/release-1-implementation-baseline.md` is version 0.98.0.

**Revised 2026-12-31 (enrollment and voice comparison accepted, room volumes and speaker answers, DL-299 and DL-300; Issues #163, #164, #165, #256, #257).** No new Markdown file. `decision-ledger.md` records both, with what DL-300 supersedes in Part 3; `../contracts/room-configuration-contract.md` gains *Room volumes and answers on the room's speaker*; `../contracts/continuity-contract.md`, `../patterns/ui-patterns.md`, `../user-guide/htbw-in-home-assistant.md` and `README.md` say what is built. `../blueprint/release-1-implementation-baseline.md` is version 0.99.0.

**Revised 2026-12-31 (music by request, My playlist, moving music and a Merged Place's speakers, DL-301; Issues #254, #256, #257, #261).** No new Markdown file. `decision-ledger.md` records DL-301, with what it supersedes in Part 3; `../contracts/concierge-contract.md`, `../contracts/room-configuration-contract.md` (*A Merged Place's speakers as one*) and `../contracts/continuity-contract.md` (*Moving music between Places*) gain the obligations; `../user-guide/htbw-in-home-assistant.md` and `README.md` say what is built. `../blueprint/release-1-implementation-baseline.md` is version 1.00.0.

**Revised 2026-12-31 (what is said when a Person asks for music, DL-302; Issues #254, #256).** No new Markdown file. `decision-ledger.md` records DL-302; `../contracts/concierge-contract.md` gains the obligations; `../user-guide/htbw-in-home-assistant.md` describes *My Music*. `../blueprint/release-1-implementation-baseline.md` is version 1.01.0.

**Revised 2027-01-01 (Guest's music choices and the house playlist, DL-303; Issues #254, #256).** No new Markdown file. `decision-ledger.md` records DL-303, with what it supersedes in Part 3; `../contracts/concierge-contract.md` gains the obligations; `../user-guide/htbw-in-home-assistant.md` describes Guest's *Music* card and "Play music". `../blueprint/release-1-implementation-baseline.md` is version 1.02.0.

**Revised 2027-01-01 (the last song played in a Place, DL-304; Issues #254, #257).** No new Markdown file. `decision-ledger.md` records DL-304, with music statistics assigned to Release 2.0; `../contracts/concierge-contract.md` gains the obligations; `../user-guide/htbw-in-home-assistant.md` describes the question and moving music to the room you are in. `../blueprint/release-1-implementation-baseline.md` is version 1.03.0.

**Revised 2027-01-01 (lights and room controls, DL-305; Issues #254, #257).** No new Markdown file. `decision-ledger.md` records DL-305; `../contracts/concierge-contract.md` and `../contracts/continuity-contract.md` gain the obligations; `../user-guide/htbw-in-home-assistant.md` and `README.md` describe the requests and what each light comes back to. `../blueprint/release-1-implementation-baseline.md` is version 1.04.0.

**Revised 2027-01-01 (light levels on a Place's Overview, DL-305; Issue #257).** No new Markdown file. `../contracts/continuity-contract.md` gains the obligation; `../user-guide/htbw-in-home-assistant.md` describes the card. `../blueprint/release-1-implementation-baseline.md` is version 1.05.0.

**Revised 2027-01-01 (what is playing in every room, DL-306; Issue #254).** No new Markdown file. `decision-ledger.md` records DL-306; `../contracts/concierge-contract.md` gains the obligation; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.06.0.

**Revised 2027-01-01 (music the home picks, DL-318; Issue #254).** No new Markdown file. `decision-ledger.md` records DL-318; `../contracts/concierge-contract.md` gains three clauses; `../user-guide/htbw-in-home-assistant.md` describes it and how each person gets a Music Assistant user. `../blueprint/release-1-implementation-baseline.md` is version 1.18.0.

**Revised 2027-01-01 (the Room in Assist, DL-319; Issues #247 and #254).** No new Markdown file. `decision-ledger.md` records DL-319; `../contracts/concierge-contract.md` gains two clauses; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.19.0.

**Revised 2027-01-01 (questions keep the conversation open, DL-320; Issue #254).** No new Markdown file. `decision-ledger.md` records DL-320; `../contracts/concierge-contract.md` gains two clauses; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.20.0.

**Revised 2027-01-01 (questions on the room's speaker, DL-321; Issue #254).** No new Markdown file. `decision-ledger.md` records DL-321 and its correction of DL-300 and DL-320; `../contracts/concierge-contract.md`, `../contracts/room-configuration-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.21.0.

**Revised 2027-01-01 (Assets, DL-322; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-322 and two supersessions; `../contracts/stewardship-contract.md` adds *Assets in BehavesWell Core*; `../patterns/core-object-experience-standard.md` is version 0.15.0; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.22.0.

**Revised 2027-01-01 (an Asset's three descriptions, DL-323; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-323 and its correction of DL-322; `../contracts/stewardship-contract.md`, `../patterns/core-object-experience-standard.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.23.0.

**Revised 2027-01-01 (research about an Asset, DL-324; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-324; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and the repository README follow. `../blueprint/release-1-implementation-baseline.md` is version 1.24.0.

**Revised 2027-01-01 (research with the serial number and about the maker, DL-325; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-325 and its supersession of DL-324 clause 3; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.25.0.

**Revised 2027-01-01 (an Asset's operating conditions, DL-326; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-326; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and the repository README follow. `../blueprint/release-1-implementation-baseline.md` is version 1.26.0.

**Revised 2027-01-01 (an Asset's tracker and placement, DL-327; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-327; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.27.0.

**Revised 2027-01-01 (the Assets page is one list, DL-328; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-328; `../user-guide/htbw-in-home-assistant.md` and `../patterns/ui-patterns.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.28.0.

**Revised 2027-01-01 (asset types and where environment limits stand, DL-329; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-329; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.29.0.

**Revised 2027-01-01 (how an environment limit is drawn, DL-330; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-330; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.30.0.

**Revised 2027-01-01 (an Asset's status and At Risk, DL-331; Issues #222 and #220).** No new Markdown file. `decision-ledger.md` records DL-331 and the decided parts of OD-98; `../contracts/stewardship-contract.md`, `../contracts/foundation-contract.md` (AC-04, AC-11), `../user-guide/htbw-in-home-assistant.md`, `../blueprint/asset-intelligence-migration.md` and `README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.31.0.

**Revised 2027-01-02 (recommended sensors for Assets, DL-342; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-342; `../contracts/stewardship-contract.md`, `../blueprint/asset-intelligence-migration.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.42.0.

**Revised 2027-01-02 (an Asset's picture with its descriptions, DL-341; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-341; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.41.0.

**Revised 2027-01-02 (questions about an Asset and a care profile for every measure, DL-340; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-340; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.40.0.

**Revised 2027-01-02 (an Asset researched from photos, also while it is added, DL-339; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-339; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.39.0.

**Revised 2027-01-02 (the papers of a check-out and its return, DL-338; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-338; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.38.0.

**Revised 2027-01-02 (a recorded visit plans its care and brings its papers, DL-337; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-337; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.37.0.

**Revised 2027-01-01 (checking an Asset out and in, DL-336; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-336; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and `README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.36.0.

**Revised 2027-01-01 (the documents of an Asset, DL-335; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-335; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and `README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.35.0.

**Revised 2027-01-01 (the regular care of an Asset, DL-334; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-334; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and `README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.34.0.

**Revised 2027-01-01 (what an Asset cost and is worth, DL-333; Issue #222).** No new Markdown file. `decision-ledger.md` records DL-333; `../contracts/stewardship-contract.md`, `../user-guide/htbw-in-home-assistant.md` and `README.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.33.0.

**Revised 2027-01-01 (an Asset's care profile, DL-332; Issues #222 and #220).** No new Markdown file. `decision-ledger.md` records DL-332; `../contracts/stewardship-contract.md` and `../user-guide/htbw-in-home-assistant.md` follow. `../blueprint/release-1-implementation-baseline.md` is version 1.32.0.

**Revised 2027-01-01 (music requests in Activity & Evidence, DL-307; Issues #234 and #254).** No new Markdown file. `decision-ledger.md` records DL-307; `../contracts/foundation-contract.md` gains four obligations; `../user-guide/htbw-in-home-assistant.md` describes them. `../blueprint/release-1-implementation-baseline.md` is version 1.07.0.

**Revised 2027-01-01 (a Room's speakers together, DL-308; Issues #254, #256 and #257).** No new Markdown file. `decision-ledger.md` records DL-308; `../contracts/room-configuration-contract.md` gains four obligations and `../contracts/continuity-contract.md` one; `../user-guide/htbw-in-home-assistant.md` describes them. `../blueprint/release-1-implementation-baseline.md` is version 1.08.0.

**Revised 2027-01-01 (where a request came from, DL-309; Issues #234 and #254).** No new Markdown file. `decision-ledger.md` records DL-309; `../contracts/foundation-contract.md` gains one obligation; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.09.0.

**Revised 2027-01-01 (what Setup says about an echo, DL-310; Issues #254, #256 and #257).** No new Markdown file. `decision-ledger.md` records DL-310 and corrects a statement in DL-308; `../contracts/room-configuration-contract.md` gains one obligation; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.10.0.

**Revised 2027-01-01 (two issues closed and directions for the Asset work, DL-311; Issues #213, #222, #239, #242, #246, #259).** No new Markdown file. `decision-ledger.md` records DL-311; `../blueprint/registers/work-packages.json` marks WP-26 complete and moves its open items. `../blueprint/release-1-implementation-baseline.md` is version 1.11.0.

**Revised 2027-01-01 (music that follows a Person, DL-312; Issues #257, #254, #247 and #234).** No new Markdown file. `decision-ledger.md` records DL-312; `../contracts/continuity-contract.md` gains *Music that follows a Person*; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` describe it. `../blueprint/release-1-implementation-baseline.md` is version 1.12.0.

**Revised 2027-01-01 (how soon music follows each Person, DL-313; Issues #257 and #254).** No new Markdown file. `decision-ledger.md` records DL-313; `../contracts/continuity-contract.md` gains one obligation; `../user-guide/htbw-in-home-assistant.md` describes the choice. `../blueprint/release-1-implementation-baseline.md` is version 1.13.0.

**Revised 2027-01-01 (where music plays and what is lowered, DL-314; Issues #254 and #257).** No new Markdown file. `decision-ledger.md` records DL-314; `../contracts/room-configuration-contract.md` gains *Where music plays, and what is lowered*; `../models/room-configuration.md` counts five roles; `../user-guide/htbw-in-home-assistant.md` and `../../README.md` describe it. `../blueprint/release-1-implementation-baseline.md` is version 1.14.0.

**Revised 2027-01-01 (Follow me under Continuity, DL-315; Issue #257).** No new Markdown file. `decision-ledger.md` records DL-315; `../contracts/continuity-contract.md` says what a Person's Overview shows while music follows them; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.15.0.

**Revised 2027-01-01 (Follow Timing by level, DL-316; Issue #257).** No new Markdown file. `decision-ledger.md` records DL-316 and what it supersedes; `../contracts/continuity-contract.md` changes one obligation; `../user-guide/htbw-in-home-assistant.md` describes it. `../blueprint/release-1-implementation-baseline.md` is version 1.16.0.

**Revised 2027-01-01 (what is playing, DL-317; Issues #254 and #257).** No new Markdown file. `decision-ledger.md` records DL-317; `../contracts/continuity-contract.md` gains *What is playing*; `../user-guide/htbw-in-home-assistant.md` describes it and what speakers report of AirPlay. `../blueprint/release-1-implementation-baseline.md` is version 1.17.0.

**Revised 2026-12-30 (household documents made accurate, and kept so; Owner direction; WP-13, WP-22; Issues #226, #163).** No new Markdown file. `../user-guide/htbw-in-home-assistant.md`, the repository `README.md`, and the App's `README.md`, `DOCS.md` and `CHANGELOG.md` describe Core 0.23.0 and App 0.5.2 as built: People, Entire Home, roles, permissions, Voice Enrollment and restore notices are added, and statements about Room subentries, Add Room and unavailable enrollment are removed. `AGENTS.md` (*Verification*) requires a change people can see to update them in the same change.

**Revised 2026-12-30 (Entire Home, Framework and the words for the home and the household, DL-273 clauses 7 and 8; WP-13, WP-24, WP-83; Issues #226, #251, #261).** No new Markdown file. `../contracts/foundation-contract.md` gains the navigation, Entire Home and wording obligations; `../patterns/core-object-experience-standard.md` is 0.11.0; `../patterns/ui-patterns.md` gains the wording rule; `../architecture/htbw-framework-aligned-ux-and-information-architecture.md` section 18 gains a dated note; `../user-guide/htbw-in-home-assistant.md` and the App's `DOCS.md` use the current names. Earlier decisions and version histories stay as written.

**Revised 2026-12-30 (Overview is the dashboard, To view decides who sees details, and Entire Home, DL-273; WP-13, WP-24, WP-25, WP-83; Issues #226, #248, #251).** No new Markdown file. `decision-ledger.md` records DL-273; `../contracts/foundation-contract.md`, `../contracts/operational-trust-contract.md` and `../contracts/identity-contract.md` state the rules; `../patterns/core-object-experience-standard.md` is version 0.10.0 and `../patterns/ui-patterns.md` gives the presentation. `../blueprint/release-1-implementation-baseline.md` is version 0.74.0.

---

## Related documents

- [document-lifecycle.md](document-lifecycle.md)
- [authority-order.md](authority-order.md)
- [decision-ledger.md](decision-ledger.md)
