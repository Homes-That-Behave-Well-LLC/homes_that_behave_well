# BehavesWell Requirements Baseline and Release Delivery Inventory

> **Document status: Operational — generated.** Written by `python scripts/blueprint/blueprint.py inventory` from the blueprint registers; do not edit by hand. The authoritative requirement IDs are in [registers/requirements.json](registers/requirements.json) (DL-182); the decision ledger, contracts and accepted ADRs prevail over this summary ([authority order](../governance/authority-order.md)). Release values apply the Owner's Release 1.0 planning baseline (DL-181). The architecture stays PROPOSED and the blueprint INCOMPLETE ([README.md](README.md)). Filterable view: [requirements-inventory.html](requirements-inventory.html). Baseline commit `7c43fd3`.

## 1. How to read it

**Product → Function → Feature → Requirement.** Functions (`BW-FN-NN`, [registers/functions.json](registers/functions.json)) group features. Features keep their existing capability IDs (`CAP-NNN`, [registers/capabilities.json](registers/capabilities.json)). Each requirement has a permanent ID `BW-REQ-NNNN` that is never reused. Issue numbers, ledger IDs, components, test names and phases are related references, not requirement IDs.

Requirements were extracted mechanically from governed sources, so none is invented:

- **Contract units:** every bullet, table row and normative paragraph of the canonical contracts (the Concierge historical appendix is excluded).
- **Decision clauses:** for features or decisions no contract carries, the accepted decision-ledger rows split into numbered clauses, otherwise into normative sentences.
- **Quality rules:** every Integration Quality Scale rule assessed in [home-assistant-quality.md](../governance/home-assistant-quality.md).
- **Placeholders:** a feature with no source obligations gets one requirement marked DEFINITION GAP.

Each requirement records its extraction confidence. Contract units and rules are HIGH; decision clauses are MEDIUM; decision sentences are LOW, meaning check that the wording states an obligation. Long compound units are marked for decomposition.

## 2. Totals

| Measure | Count |
|---|---|
| Functions | 25 |
| Features | 70 |
| Numbered requirements (active) | 2735 |
| Release 1.0 | 2698 |
| Release 2.0 | 6 |
| Release 3.0 | 4 |
| Exploratory | 1 |
| Unassigned (open release, see section 9) | 26 |
| Product requirements | 2681 |
| Home Assistant quality requirements | 54 |
| Definition gaps | 104 |
| Compound (decompose) | 79 |
| Extraction confidence HIGH / MEDIUM / LOW | 1883 / 273 / 572 |
| Decision units carried by contracts (not duplicated) | 79 |

## 3. Functions and features (view A)

| Function | Feature | Release | Requirements | Gaps | Implemented | Acceptance | Open issues |
|---|---|---|---|---|---|---|---|
| BW-FN-01 Foundation and Integration setup | CAP-013 Foundation object model and stable identity | 1.0 | 45 | 0 | partial | Not accepted | — |
| BW-FN-01 Foundation and Integration setup | CAP-112 Native Integration configuration consolidation (one household gear; no Room rows) | 1.0 | 60 | 0 | partial | Not accepted | #226 |
| BW-FN-01 Foundation and Integration setup | CAP-110 Application shell and subject-first navigation (Slice 1) | 1.0 | 4 | 0 | yes | Owner accepted | #226 |
| BW-FN-01 Foundation and Integration setup | CAP-115 Unsaved Changes Protection (Core-wide configuration editing standard) | 1.0 | 9 | 0 | yes | Not accepted | #226 |
| BW-FN-01 Foundation and Integration setup | CAP-113 Review & Readiness (DL-41 states only) | 1.0 | 5 | 0 | partial | Not accepted | #226 |
| BW-FN-01 Foundation and Integration setup | CAP-011 Floors as native targeting scope | 1.0 | 12 | 0 | partial | Not accepted | — |
| BW-FN-01 Foundation and Integration setup | CAP-012 Home identity and Home-owned resource associations (Home mailbox and calendar) | 1.0 | 31 | 0 | yes | Owner accepted | — |
| BW-FN-02 External Storage | CAP-100 External Storage foundation (connect once, canonical root, guided authorization) | 1.0 | 18 | 0 | yes | Not accepted | #213 |
| BW-FN-03 Places | CAP-001 Places: native Area discovery and subject page | 1.0 | 9 | 0 | yes | Not accepted | #226 |
| BW-FN-03 Places | CAP-002 Add Place and Create/Update Area through native Area registry | 1.0 | 17 | 0 | yes | Not accepted | #226 |
| BW-FN-03 Places | CAP-003 Room Configuration (Physical Place commissioning) | 1.0 | 105 | 0 | yes | Not accepted | #226 |
| BW-FN-03 Places | CAP-004 Merged Places | 1.0 | 21 | 0 | yes | Not accepted | #226 |
| BW-FN-04 People | CAP-020 People: native Person discovery and Add Person (Slice 3) | 1.0 | 21 | 1 | partial | Not accepted | #226 #267 |
| BW-FN-04 People | CAP-021 Person Setup and consent records (DL-56) | 1.0 | 140 | 1 | partial | Not accepted | #225 |
| BW-FN-04 People | CAP-022 Person-to-external-resource associations (email, calendar, personal sources, General Questions) | 1.0 | 4 | 0 | partial | Not accepted | — |
| BW-FN-04 People | CAP-023 Person interaction preferences (Continuity) | 1.0 | 58 | 0 | no | Not accepted | — |
| BW-FN-04 People | CAP-024 Person Environmental Requirements (governed replacement for 'People Health') | 1.0 | 7 | 0 | no | Not accepted | — |
| BW-FN-04 People | CAP-025 Delegated Access Grants (proxy) | 1.0 | 11 | 0 | partial | Not accepted | — |
| BW-FN-05 Devices & Capabilities | CAP-005 Devices & Capabilities commissioning and capability inventory | 1.0 | 42 | 1 | yes | Not accepted | #226 |
| BW-FN-06 Vocabulary | CAP-006 Household vocabulary (contextual vocabulary groups) | 1.0 | 63 | 0 | partial | Not accepted | #226 |
| BW-FN-07 Room Interaction | CAP-007 Room Interaction functions and defaults | 1.0 | 31 | 0 | yes | Not accepted | #226 |
| BW-FN-08 Room Environment and environmental authority | CAP-008 Room Environment (projection of commissioned environmental sources; environmental authority) | 1.0 | 38 | 0 | yes | Not accepted | #226 |
| BW-FN-09 Truth: Room and People evidence | CAP-050 Truth current-state Facts (including Room Environment Facts) | 1.0 | 81 | 0 | no | Not accepted | — |
| BW-FN-09 Truth: Room and People evidence | CAP-051 Historical Truth and temporal records | 1.0 | 78 | 0 | no | Not accepted | — |
| BW-FN-09 Truth: Room and People evidence | CAP-052 Occupancy and presence | 1.0 | 29 | 0 | no | Not accepted | — |
| BW-FN-09 Truth: Room and People evidence | CAP-114 Assessment-to-Platform: materialized assessment artifact and reassessment cadence | 1.0 | 17 | 0 | no | Not accepted | — |
| BW-FN-10 Identity and Voice | CAP-030 Identity Assertion and fusion (purpose-scoped, four bands, unknown/ambiguous) | 1.0 | 121 | 0 | no | Not accepted | #219 |
| BW-FN-10 Identity and Voice | CAP-031 Voice enrollment | 1.0 | 36 | 0 | partial | Not accepted | #163 #225 |
| BW-FN-10 Identity and Voice | CAP-032 Voice Evidence App runtime and Core connection | 1.0 | 216 | 0 | yes | Not accepted | — |
| BW-FN-10 Identity and Voice | CAP-033 Runtime voice matching, channel-aware enrollment, multi-speaker evidence | 1.0 | 17 | 0 | no | Not accepted | #163 #164 #165 #166 #167 |
| BW-FN-10 Identity and Voice | CAP-034 Passive conversation-state evidence | Unassigned | 9 | 0 | no | Not accepted | — |
| BW-FN-11 Communication and multi-surface delivery | CAP-081 Communication and delivery lifecycle (the directive's 'messaging') | 1.0 | 85 | 0 | no | Not accepted | — |
| BW-FN-11 Communication and multi-surface delivery | CAP-082 Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes) | 1.0 | 10 | 0 | no | Not accepted | — |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-080 Concierge request routing and command resolution (Room Capability Model) | 1.0 | 159 | 0 | no | Not accepted | — |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-083 Compound intent and compound parameter handling | Unassigned | 9 | 0 | no | Not accepted | — |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-042 General Reasoning authorization and provider fallback | 1.0 | 27 | 0 | partial | Not accepted | #223 |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-150 Home Intelligence hosting boundary | Unassigned (unverified) | 1 | 0 | no | Not accepted | #190 |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-151 Household Knowledge Provider pipeline | Unassigned | 1 | 0 | no | Not accepted | #186 |
| BW-FN-12 Concierge requests, General Questions and Home Intelligence | CAP-152 Generated behavior authoring | Unassigned | 4 | 0 | no | Not accepted | — |
| BW-FN-13 Explainability and Decision Trace | CAP-090 Decision Trace capture (write-time assembly, correlation, Room normalization) | 1.0 | 49 | 0 | no | Not accepted | — |
| BW-FN-13 Explainability and Decision Trace | CAP-091 Explainability Record repository (SQLite in the optional Explainability App) | 1.0 | 68 | 0 | no | Not accepted | — |
| BW-FN-13 Explainability and Decision Trace | CAP-092 Explanation presentation through Assist and governed historical retrieval | 1.0 | 42 | 0 | no | Not accepted | — |
| BW-FN-13 Explainability and Decision Trace | CAP-093 Evidence Packages | 1.0 | 14 | 0 | no | Not accepted | — |
| BW-FN-14 Automation interfaces | CAP-122 Home Assistant automation interfaces (entities, events, actions) | 1.0 | 32 | 0 | no | Not accepted | — |
| BW-FN-15 Operational Trust, security and authorization | CAP-040 Command authorization (authenticated, admin writes, self; proxy fails closed) | 1.0 | 1 | 1 | yes | Not accepted | #226 |
| BW-FN-15 Operational Trust, security and authorization | CAP-041 Policy, disclosure and autonomy evaluation | 1.0 | 254 | 0 | partial | Not accepted | — |
| BW-FN-15 Operational Trust, security and authorization | CAP-125 Learning evidence eligibility and delegation boundary for external adaptive behaviour | 1.0 | 26 | 0 | no | Not accepted | — |
| BW-FN-16 Recovery and Repairs | CAP-009 Configuration Recovery: Merged Places (P-09) | 1.0 | 20 | 0 | yes | Owner accepted | #226 |
| BW-FN-16 Recovery and Repairs | CAP-010 Configuration Recovery: individual Places | 1.0 | 1 | 0 | yes | Not accepted | #226 |
| BW-FN-16 Recovery and Repairs | CAP-121 Repairs projection | 1.0 | 8 | 0 | yes | Not accepted | #226 |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-060 Asset Records and Asset Device (Model B) | 1.0 | 81 | 0 | no | Not accepted | #222 |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-061 Asset environmental risk evaluation (At Risk; governed replacement for 'Asset Health') | 1.0 | 19 | 0 | no | Not accepted | #220 #222 |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-062 Asset documents (digital and physical-only) | 1.0 | 11 | 0 | no | Not accepted | #221 #222 |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-063 Custody, loans and care evidence | 1.0 | 9 | 0 | no | Not accepted | #222 |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-064 Stewardship obligations | 1.0 | 74 | 0 | no | Not accepted | — |
| BW-FN-17 Stewardship and Asset Intelligence absorption | CAP-065 Asset Intelligence adoption (one-time, authoritative, terminating) | 1.0 | 12 | 0 | no | Not accepted | #222 |
| BW-FN-18 Continuity and Follow-Me | CAP-070 Experience restoration and Follow-Me | 1.0 | 80 | 0 | no | Not accepted | — |
| BW-FN-19 Diagnostics | CAP-120 Diagnostics with redaction | 1.0 | 1 | 1 | yes | Not accepted | — |
| BW-FN-20 Installation, removal and data rights | CAP-131 Integration removal contract | 1.0 | 25 | 0 | partial | Not accepted | #226 |
| BW-FN-20 Installation, removal and data rights | CAP-130 Data portability and erasure | 1.0 | 43 | 0 | no | Not accepted | — |
| BW-FN-21 Home Assistant quality and performance | CAP-140 Gold quality gate evidence (Platinum north star) | 1.0 | 61 | 0 | partial | Not accepted | #226 |
| BW-FN-21 Home Assistant quality and performance | CAP-190 Performance targets and measurement | 1.0 | 94 | 94 | no | Not accepted | — |
| BW-FN-22 Product identity and distribution | CAP-170 Product iconography: Core square icon and Voice Evidence App icon | 1.0 | 1 | 1 | yes | Owner accepted | #227 #228 |
| BW-FN-22 Product identity and distribution | CAP-180 Distribution repository split (Marketplace Integration plus App) | Unassigned (unverified) | 1 | 1 | no | Not accepted | #210 |
| BW-FN-23 Release 2.0 Extended Intelligence | CAP-160 Extended Intelligence request/answer through a versioned interface | 2.0 | 5 | 0 | no | Not accepted | #186 |
| BW-FN-23 Release 2.0 Extended Intelligence | CAP-162 Core-side Extended Intelligence boundary: versioned IF-11 contract, authorization, governed context, correlation, unavailable handling | 1.0 | 45 | 0 | no | Not accepted | — |
| BW-FN-23 Release 2.0 Extended Intelligence | CAP-163 Extended Intelligence directional capability families | Exploratory | 1 | 1 | no | Not accepted | — |
| BW-FN-23 Release 2.0 Extended Intelligence | CAP-161 Private coding AI appliance boundary | Unassigned | 1 | 1 | no | Not accepted | — |
| BW-FN-24 Release 2.0 Advanced Analytics | CAP-165 Advanced Analytics | 2.0 | 1 | 1 | no | Not accepted | — |
| BW-FN-25 Release 3.0 extension points | CAP-153 Additional Editions: Layer 0 Foundation portability | 3.0 | 4 | 0 | no | Not accepted | — |

## 4. Release 1.0 implementation and verification (views B, D, E)

Implementation status comes from the feature's readiness unless a requirement has its own evidence; the basis is recorded on every requirement. Green CI is never treated as acceptance.

| Release 1.0 status | Requirements |
|---|---|
| AUTOMATED VERIFIED | 147 |
| IMPLEMENTED | 485 |
| NOT STARTED | 1361 |
| OWNER ACCEPTED | 145 |
| OWNER RUNTIME VERIFIED | 30 |
| PARTIAL | 530 |

| Release 1.0 test coverage | Requirements |
|---|---|
| FEATURE-LEVEL ONLY | 617 |
| NONE | 1746 |
| REQUIREMENT-LEVEL | 335 |

| Runtime verification (all releases) | Requirements |
|---|---|
| AWAITING HA-DEV RUNTIME VERIFICATION | 1162 |
| FEATURE-LEVEL HA-DEV RUNTIME VERIFIED | 76 |
| NOT APPLICABLE (not implemented) | 1398 |
| OWNER RUNTIME VERIFIED (#263 X-1 successful path (HA-DEV, Owner runtime validation)) | 2 |
| OWNER RUNTIME VERIFIED (Core 0.18.0 Framework People review (HA-DEV, Owner runtime validation)) | 1 |
| OWNER RUNTIME VERIFIED (Core 0.18.0 Framework and Room Posture review (HA-DEV, Owner runtime validation)) | 13 |
| OWNER RUNTIME VERIFIED (Core 0.6.0 runtime checklist (HA-DEV, Owner runtime validation)) | 9 |
| OWNER RUNTIME VERIFIED (Core 0.8.1 WP-20 correction retest (HA-DEV, Owner runtime validation after an Owner restart)) | 8 |
| OWNER RUNTIME VERIFIED (Core 0.9.0 WP-21 consent check (HA-DEV, Owner runtime validation)) | 1 |
| OWNER RUNTIME VERIFIED (IC-1 (HA-DEV, Owner runtime validation)) | 28 |
| OWNER RUNTIME VERIFIED (IC-2 (HA-DEV, Owner runtime validation)) | 3 |
| OWNER RUNTIME VERIFIED (IC-3 (HA-DEV, Owner runtime validation)) | 1 |
| OWNER RUNTIME VERIFIED (MA-1 Places session (HA-DEV, Owner runtime validation; DL-222 Test 1)) | 1 |
| OWNER RUNTIME VERIFIED (MS-1 reconciliation (no runtime test run)) | 1 |
| OWNER RUNTIME VERIFIED (WP-17 conformance evidence review (no runtime test)) | 12 |
| OWNER RUNTIME VERIFIED (WP-18 targeted runtime retest (HA-DEV, Owner runtime validation)) | 11 |
| OWNER RUNTIME VERIFIED (WP-19A targeted runtime acceptance (HA-DEV, Owner runtime validation after an Owner restart)) | 7 |
| OWNER RUNTIME VERIFIED (through BW-REQ-2078, DL-207; IC-2 (HA-DEV, Owner runtime validation)) | 1 |

**Owner-accepted requirements: 145**, all through feature-level acceptance: CAP-003, CAP-008, CAP-009, CAP-010, CAP-011, CAP-012, CAP-013, CAP-020, CAP-021, CAP-032, CAP-041, CAP-110, CAP-112, CAP-115, CAP-170.

## 5. Release 2.0 and its Release 1.0 Foundation dependencies (views C, J)

| ID | Feature | Release | Requirement | Gap |
|---|---|---|---|---|
| BW-REQ-1143 | CAP-162 | 1.0 (R2-DEPENDENCY) | A capability may declare several dependencies: all mandatory dependencies must be satisfied for it to be av... | — |
| BW-REQ-1324 | CAP-160 | 2.0 (R2-COMMITTED) | Extends the existing provenance architecture to AI-assisted and document-grounded explanations. | — |
| BW-REQ-1325 | CAP-160 | 2.0 (R2-COMMITTED) | A Reasoning Provider suggestion is never presented as household fact, restating OD-67 unchanged. | — |
| BW-REQ-1326 | CAP-160 | 2.0 (R2-COMMITTED) | This source-class taxonomy is the provenance model Home Steward (DL-131) answers must use | — |
| BW-REQ-1366 | CAP-162 | 1.0 (R2-DEPENDENCY) | Person Configuration carries two independent capability gates — Allow General Questions and Allow Home Stew... | — |
| BW-REQ-1614 | CAP-162 | 1.0 (R2-DEPENDENCY) | Knowledge versus intent: Home Steward may substitute for asking a Person for already-authorized knowledge (... | — |
| BW-REQ-1615 | CAP-162 | 1.0 (R2-DEPENDENCY) | Locality and product identity: local means household-controlled processing inside the governed Home network... | — |
| BW-REQ-1801 | CAP-160 | 2.0 (R2-COMMITTED) | DL-131's boundary and non-authorities are unchanged; | — |
| BW-REQ-1802 | CAP-160 | 2.0 (R2-COMMITTED) | ©: BehavesWell © Core and BehavesWell © Extended Intelligence are formal branded notations only, never in a... | — |
| BW-REQ-1981 | CAP-165 | 2.0 (R2-COMMITTED) | Advanced Analytics: Advanced Analytics (Release 2.0; | No governed source states verifiable obligations for this feature (an Owner statement); define them before implementation; Feature CAP-165 is not fully defined (readiness.defined = no) |
| BW-REQ-2186 | CAP-162 | 1.0 (R2-DEPENDENCY) | Release 1.0 delivers the Core-side IF-11 interface contracts and a stub-tested Core implementation. | — |
| BW-REQ-2187 | CAP-162 | 1.0 (R2-DEPENDENCY) | The Release 1.0 Core interface stays dormant unless a compatible appliance is explicitly configured and aut... | — |
| BW-REQ-2188 | CAP-162 | 1.0 (R2-DEPENDENCY) | Release 1.0 functions fully without Extended Intelligence; | — |
| BW-REQ-2189 | CAP-162 | 1.0 (R2-DEPENDENCY) | General Reasoning, Home Intelligence and Extended Intelligence stay separate. | — |
| BW-REQ-2190 | CAP-162 | 1.0 (R2-DEPENDENCY) | The appliance never reads Core storage or the Explainability repository; | — |
| BW-REQ-2191 | CAP-162 | 1.0 (R2-DEPENDENCY) | Version negotiation — Contract: Capability handshake at pairing and reconnect: supported versions and featu... | — |
| BW-REQ-2192 | CAP-162 | 1.0 (R2-DEPENDENCY) | Correlation — Contract: Core-minted request identifier besides the correlation identifier; | — |
| BW-REQ-2193 | CAP-162 | 1.0 (R2-DEPENDENCY) | Identity context — Contract: Send the identity band and resolution status, never raw evidence; | — |
| BW-REQ-2194 | CAP-162 | 1.0 (R2-DEPENDENCY) | Authorization — Contract: Request carries an authorization reference and scopes; | — |
| BW-REQ-2195 | CAP-162 | 1.0 (R2-DEPENDENCY) | Minimal context — Contract: Versioned field allowlist per purpose; | — |
| BW-REQ-2196 | CAP-162 | 1.0 (R2-DEPENDENCY) | Provenance — Contract: Every answer element cites its source; | — |
| BW-REQ-2197 | CAP-162 | 1.0 (R2-DEPENDENCY) | Knowledge-source classification — Contract: Classes: Core-governed household source, appliance-ingested hou... | — |
| BW-REQ-2198 | CAP-162 | 1.0 (R2-DEPENDENCY) | Timeout — Contract: Cancellation message; | — |
| BW-REQ-2199 | CAP-162 | 1.0 (R2-DEPENDENCY) | Unavailability — Contract: Health probe; | — |
| BW-REQ-2200 | CAP-162 | 1.0 (R2-DEPENDENCY) | Revocation — Contract: Revocation message with acknowledgement; | — |
| BW-REQ-2201 | CAP-162 | 1.0 (R2-DEPENDENCY) | Explainability — Contract: Captured before any disclosure; | — |
| BW-REQ-2202 | CAP-162 | 1.0 (R2-DEPENDENCY) | Independent lifecycle — Contract: Pairing through zeroconf discovery and a config flow (native), credential... | — |
| BW-REQ-2203 | CAP-162 | 1.0 (R2-DEPENDENCY) | IF-11 message schema version 1: handshake, request, result, typed failure, cancellation, revocation and ack... | — |
| BW-REQ-2204 | CAP-162 | 1.0 (R2-DEPENDENCY) | Identity context and authorization-reference schema (CAP-030, CAP-041, CAP-042) | — |
| BW-REQ-2205 | CAP-162 | 1.0 (R2-DEPENDENCY) | Knowledge-source classification vocabulary | — |
| BW-REQ-2206 | CAP-162 | 1.0 (R2-DEPENDENCY) | Evidence request contract for authorized Explainability retrieval | — |
| BW-REQ-2207 | CAP-162 | 1.0 (R2-DEPENDENCY) | Pairing contract: discovery, config flow, credential storage, reauthentication | — |
| BW-REQ-2208 | CAP-162 | 1.0 (R2-DEPENDENCY) | Explainability Record fields for Extended Intelligence (DL-104 correlation, request identifier, source clas... | — |
| BW-REQ-2209 | CAP-162 | 1.0 (R2-DEPENDENCY) | Source-scope association records in htbw.trust (CAP-022) | — |
| BW-REQ-2210 | CAP-162 | 1.0 (R2-DEPENDENCY) | Contract tests against a stub appliance | — |
| BW-REQ-2211 | CAP-162 | 1.0 (R2-DEPENDENCY) | contract compatibility; | — |
| BW-REQ-2212 | CAP-162 | 1.0 (R2-DEPENDENCY) | pairing and setup boundaries; | — |
| BW-REQ-2213 | CAP-162 | 1.0 (R2-DEPENDENCY) | credential handling; | — |
| BW-REQ-2214 | CAP-162 | 1.0 (R2-DEPENDENCY) | explicit authorization; | — |
| BW-REQ-2215 | CAP-162 | 1.0 (R2-DEPENDENCY) | unauthorized access rejection; | — |
| BW-REQ-2216 | CAP-162 | 1.0 (R2-DEPENDENCY) | unavailable appliance behaviour; | — |
| BW-REQ-2217 | CAP-162 | 1.0 (R2-DEPENDENCY) | no unintended fallback; | — |
| BW-REQ-2218 | CAP-162 | 1.0 (R2-DEPENDENCY) | no implied access to unrelated household data or capabilities. | — |
| BW-REQ-2234 | CAP-162 | 1.0 (R2-DEPENDENCY) | Versioning — Contract: Explicit contract version in every request and result; | — |
| BW-REQ-2235 | CAP-162 | 1.0 (R2-DEPENDENCY) | Identity and authorization — Contract: Core resolves the effective Person and purpose and authorizes before... | — |
| BW-REQ-2236 | CAP-162 | 1.0 (R2-DEPENDENCY) | Provenance — Contract: Every answer carries source references and derivation. | — |
| BW-REQ-2237 | CAP-162 | 1.0 (R2-DEPENDENCY) | Timeout and failure — Contract: Owner-set timeout (DEC-02); | — |
| BW-REQ-2238 | CAP-162 | 1.0 (R2-DEPENDENCY) | Revocation — Contract: Revoking a source or a Person's authorization stops use immediately; | — |
| BW-REQ-2239 | CAP-162 | 1.0 (R2-DEPENDENCY) | Auditability — Contract: Core's Explainability Record references the request and result; | — |
| BW-REQ-2240 | CAP-162 | 1.0 (R2-DEPENDENCY) | Storage ownership — Contract: Appliance-local knowledge store; | — |
| BW-REQ-2241 | CAP-162 | 1.0 (R2-DEPENDENCY) | failure isolation; | — |

Extended Intelligence's own design lives in the separate `home_steward` repository and awaits Owner acceptance, so it is not a governed source here; only the accepted decisions are. Advanced Analytics has no governing record (GAP-29).

## 6. Release 3.0

| ID | Feature | Requirement |
|---|---|---|
| BW-REQ-1798 | CAP-153 | The six-stage order is the Framework stage order (taught, assessed, presented) and is never reordered to ma... |
| BW-REQ-1799 | CAP-153 | Foundation portability: another platform may supply Layer 0 only through a separately governed edition with... |
| BW-REQ-1800 | CAP-153 | The current and only edition is BehavesWell Core, Home Assistant Edition ("Home Assistant" spelled in full; |
| BW-REQ-1803 | CAP-153 | Historical text using *HTBW Core*, *seven responsibilities*, or *Home Steward* is annotated, never rewritten. |

## 7. Gold release blockers (view G)

15 of 51 Bronze, Silver and Gold rules are open for Release 1.0. The assessment is the existing rule-by-rule record; no rule is invented and no tier is claimed.

| ID | Tier | Rule | Assessed | Release-blocking status |
|---|---|---|---|---|
| BW-REQ-1935 | Bronze | [entity-event-setup](https://contributors.home-assistant.io/core/quality-scale/entity-event-setup/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1936 | Bronze | [entity-unique-id](https://contributors.home-assistant.io/core/quality-scale/entity-unique-id/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1937 | Bronze | [has-entity-name](https://contributors.home-assistant.io/core/quality-scale/has-entity-name/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1946 | Silver | [entity-unavailable](https://contributors.home-assistant.io/core/quality-scale/entity-unavailable/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1949 | Silver | [parallel-updates](https://contributors.home-assistant.io/core/quality-scale/parallel-updates/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1952 | Gold | [devices](https://contributors.home-assistant.io/core/quality-scale/devices/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1953 | Gold | [diagnostics](https://contributors.home-assistant.io/core/quality-scale/diagnostics/) | PASS | RE-ASSESS FOR RELEASE 1.0 (PASS today; scope grows with CAP-060 and CAP-122, DL-158 addendum) |
| BW-REQ-1963 | Gold | [dynamic-devices](https://contributors.home-assistant.io/core/quality-scale/dynamic-devices/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1964 | Gold | [entity-category](https://contributors.home-assistant.io/core/quality-scale/entity-category/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1965 | Gold | [entity-device-class](https://contributors.home-assistant.io/core/quality-scale/entity-device-class/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1966 | Gold | [entity-disabled-by-default](https://contributors.home-assistant.io/core/quality-scale/entity-disabled-by-default/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1967 | Gold | [entity-translations](https://contributors.home-assistant.io/core/quality-scale/entity-translations/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1969 | Gold | [icon-translations](https://contributors.home-assistant.io/core/quality-scale/icon-translations/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |
| BW-REQ-1971 | Gold | [repair-issues](https://contributors.home-assistant.io/core/quality-scale/repair-issues/) | PASS | RE-ASSESS FOR RELEASE 1.0 (PASS today; scope grows with CAP-060 and CAP-122, DL-158 addendum) |
| BW-REQ-1972 | Gold | [stale-devices](https://contributors.home-assistant.io/core/quality-scale/stale-devices/) | EXEMPT | OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the exemption, DL-158 addendum) |

## 8. Tests (section 10 of the directive)

| Test cases | Count |
|---|---|
| REQUIREMENT | 519 |
| UNRESOLVED | 925 |
| FEATURE-LEVEL ONLY | 647 |
| Total | 2091 |
| Unclear purpose (name does not state the behaviour) | 2 |

No test cites a requirement yet. Requirement-level links come only from explicit evidence: tests named in the Quality Scale assessment, and the curated map [registers/test-requirement-map.json](registers/test-requirement-map.json) (Merged Place recovery and diagnostics). Every other test is linked to its feature only. Annotating tests with `BW-REQ` references is work package WP-03; the builder picks them up automatically. Test files were not modified.

## 9. Definition gaps and open releases (views F, K)

| Feature | Requirements with a definition gap |
|---|---|
| CAP-005 Devices & Capabilities commissioning and capability inventory | 1 |
| CAP-020 People: native Person discovery and Add Person (Slice 3) | 1 |
| CAP-021 Person Setup and consent records (DL-56) | 1 |
| CAP-040 Command authorization (authenticated, admin writes, self; proxy fails closed) | 1 |
| CAP-120 Diagnostics with redaction | 1 |
| CAP-161 Private coding AI appliance boundary | 1 |
| CAP-163 Extended Intelligence directional capability families | 1 |
| CAP-165 Advanced Analytics | 1 |
| CAP-170 Product iconography: Core square icon and Voice Evidence App icon | 1 |
| CAP-180 Distribution repository split (Marketplace Integration plus App) | 1 |
| CAP-190 Performance targets and measurement | 94 |

| Open-release feature | Release class | Requirements |
|---|---|---|
| CAP-034 Passive conversation-state evidence | UNASSIGNED | 9 |
| CAP-083 Compound intent and compound parameter handling | UNASSIGNED | 9 |
| CAP-150 Home Intelligence hosting boundary | UNVERIFIED | 1 |
| CAP-151 Household Knowledge Provider pipeline | UNASSIGNED | 1 |
| CAP-152 Generated behavior authoring | UNASSIGNED | 4 |
| CAP-180 Distribution repository split (Marketplace Integration plus App) | UNVERIFIED | 1 |
| CAP-161 Private coding AI appliance boundary | UNASSIGNED | 1 |

Owner decisions that remain open are in [owner-decision-package.md](owner-decision-package.md).

## 10. Open issues by feature (view J of the report)

| Issue | Title | Features | Relation | Work packages |
|---|---|---|---|---|
| #158 | Portfolio Operational Refinement Register - Implementation Planning Input | — | OUTSIDE PRODUCT DELIVERY (GOVERNANCE: Portfolio refinement register: planning record) | — |
| #163 | Voice Evidence Phase 3 - Channel-Aware Enrollment | CAP-031 CAP-033 | PRODUCT DELIVERY | WP-22 WP-91 |
| #164 | Voice Evidence Phase 4 - Runtime Matching and Unbound Evidence | CAP-033 | PRODUCT DELIVERY | WP-91 |
| #165 | Voice Evidence Phase 5 - Wyoming-Compatible Pipeline Integration | CAP-033 | PRODUCT DELIVERY | WP-91 |
| #166 | Voice Evidence Phase 6 - Advanced Audio Processing (Validation Required) | CAP-033 | PRODUCT DELIVERY | WP-91 |
| #167 | Voice Evidence Phase 7 - North Star Conversation-Active Evidence | CAP-033 | PRODUCT DELIVERY | WP-91 |
| #176 | Place the Home Architecture Workbook Under Repository Governance | — | OUTSIDE PRODUCT DELIVERY (GOVERNANCE: Places the Home Architecture Workbook under repository governance) | — |
| #178 | Monthly Home Assistant Release Architecture-Governance Review - Standing Process | — | OUTSIDE PRODUCT DELIVERY (GOVERNANCE: Recurring Home Assistant release architecture-governance review (quality evidence)) | — |
| #180 | Season 1 Public-Contract Alignment - Website, Blog, Store, and Workbook | — | OUTSIDE PRODUCT DELIVERY (GOVERNANCE: Public-contract alignment of website, blog, store and workbook) | — |
| #186 | Household Knowledge Provider - ingestion, indexing, and retrieval mechanics (non-decision  | CAP-151 CAP-160 | PRODUCT DELIVERY | WP-81 WP-82 |
| #190 | Home Intelligence - discovery, trust establishment, and deployment mechanics (non-decision | CAP-150 | PRODUCT DELIVERY | WP-92 |
| #210 | Future: HTBW Distribution-Repository Split (Marketplace Integration + App) — Release-Readi | CAP-180 | PRODUCT DELIVERY | WP-74 |
| #213 | Add screenshots/visual walkthrough for External Storage authorization documentation | CAP-100 | PRODUCT DELIVERY | WP-18 WP-70 |
| #219 | OD-97 - Identity Attribution Error Correction, Causal Review, and Feedback | CAP-030 | PRODUCT DELIVERY | WP-23 |
| #220 | OD-98 - Asset Environmental Risk Evaluation: Stability Before Commitment and Limit Severit | CAP-061 | PRODUCT DELIVERY | WP-50 |
| #221 | OD-99 - Physical-Only Asset Document Representation | CAP-062 | PRODUCT DELIVERY | WP-50 |
| #222 | Asset Absorption Implementation - Asset Intelligence Outcomes into BehavesWell Core (DL-15 | CAP-060 CAP-061 CAP-062 CAP-063 CAP-065 | PRODUCT DELIVERY | WP-50 WP-51 |
| #223 | OD-100 - General Reasoning Room-Scoped Authorization and Provider Fallback | CAP-042 | PRODUCT DELIVERY | WP-83 |
| #224 | Engineering-Agent Access to Production Home Assistant: Purpose, Least Privilege, and MCP S | — | OUTSIDE PRODUCT DELIVERY (OPERATIONS: Engineering-agent access to Production Home Assistant (environment: PRODUCTION)) | — |
| #225 | Voice Identity Person Setup and DL-56 Consent Record Implementation | CAP-021 CAP-031 | PRODUCT DELIVERY | WP-21 WP-22 |
| #226 | HTBW Application Shell — Sidebar Panel, Subject-First Navigation, and Native People/Places | CAP-001 CAP-002 CAP-003 CAP-004 CAP-005 CAP-006 CAP-007 CAP-008 CAP-009 CAP-010 CAP-020 CAP-040 CAP-110 CAP-112 CAP-113 CAP-115 CAP-121 CAP-131 CAP-140 | PRODUCT DELIVERY | WP-00 WP-01 WP-03 WP-10 WP-11 WP-12 WP-13 WP-14 WP-15 WP-18 WP-19 WP-19A WP-20 WP-70 WP-72 |
| #227 | BehavesWell Core square Integration icon (design, Owner approval, brand-image adoption) | CAP-170 | PRODUCT DELIVERY | WP-73 |
| #228 | BehavesWell Voice Evidence App icon (approved mark A, theme-safe, App packaging) | CAP-170 | PRODUCT DELIVERY | WP-73 |
| #229 | WP-02 — Performance targets and measurement method | — | UNMAPPED (classification pending) | WP-02 |
| #230 | WP-03 — Requirement-level test traceability (BW-REQ references in tests) | — | UNMAPPED (classification pending) | WP-03 |
| #233 | WP-30A — Explainability evaluation and benchmark | — | UNMAPPED (classification pending) | WP-30A |
| #234 | WP-30B — Core reconstruction, outbox and capture API | — | UNMAPPED (classification pending) | WP-30B |
| #235 | WP-30C — Optional Explainability App | — | UNMAPPED (classification pending) | WP-30C |
| #236 | WP-30D — Explainability backup consistency, retention and erasure | — | UNMAPPED (classification pending) | WP-30D |
| #237 | WP-30 — Explainability evidence memory: Core reconstruction, outbox and the optional App ( | — | UNMAPPED (classification pending) | WP-30 |
| #239 | WP-31 — Decision Trace capture library and correlation identity | — | UNMAPPED (classification pending) | WP-31 |
| #240 | WP-72 — Complete removal contract | — | UNMAPPED (classification pending) | WP-72 |
| #242 | WP-26 — Home identity and Home-owned resource associations | — | UNMAPPED (classification pending) | WP-26 |
| #243 | WP-40 — Truth current-state and historical Facts | — | UNMAPPED (classification pending) | WP-40 |
| #244 | WP-71 — Data portability and erasure | — | UNMAPPED (classification pending) | WP-71 |
| #245 | WP-41 — Automation interfaces (first governed entities and events) | — | UNMAPPED (classification pending) | WP-41 |
| #246 | WP-42 — Assessment-to-Platform artifact and reassessment (DL-22, DL-105, DL-107) | — | UNMAPPED (classification pending) | WP-42 |
| #247 | WP-23 — Identity Assertion and fusion engine | — | UNMAPPED (classification pending) | WP-23 |
| #248 | WP-25 — Person external-resource associations (email, calendar, sources) | — | UNMAPPED (classification pending) | WP-25 |
| #249 | WP-52 — Person Environmental Requirements | — | UNMAPPED (classification pending) | WP-52 |
| #250 | WP-53 — Stewardship obligations | — | UNMAPPED (classification pending) | WP-53 |
| #251 | WP-24 — Policy and disclosure evaluation; Delegated Access Grants | — | UNMAPPED (classification pending) | WP-24 |
| #252 | WP-76 — Specialized App Standard conformance for Voice Evidence and Explainability (GAP-37 | — | UNMAPPED (classification pending) | WP-76 |
| #253 | WP-32 — Explanation through Assist and governed retrieval | — | UNMAPPED (classification pending) | WP-32 |
| #254 | WP-60 — Concierge command resolution and Room Capability Model | — | UNMAPPED (classification pending) | WP-60 |
| #255 | WP-33 — Evidence Packages (DL-135) | — | UNMAPPED (classification pending) | WP-33 |
| #256 | WP-61 — Communication and delivery across surfaces | — | UNMAPPED (classification pending) | WP-61 |
| #257 | WP-62 — Continuity: preferences, restoration, Follow-Me | — | UNMAPPED (classification pending) | WP-62 |
| #258 | WP-75 — Predecessor retirement criteria | — | UNMAPPED (classification pending) | WP-75 |
| #259 | WP-70 — Gold evidence completion and External Storage documentation | — | UNMAPPED (classification pending) | WP-70 |
| #260 | WP-80 — Core-side Extended Intelligence boundary and IF-11 contract acceptance (Release 1. | — | UNMAPPED (classification pending) | WP-80 |
| #261 | WP-83 — General Reasoning authorization model (DL-93; OD-100) | — | UNMAPPED (classification pending) | WP-83 |
| #265 | WP-19 — Place Overview and Setup (Phase 1) | — | UNMAPPED (classification pending) | WP-19 |
| #267 | WP-20 — People Slice 3: Person discovery and Add Person | CAP-020 | PRODUCT DELIVERY | WP-20 |

All issues: UNMAPPED 143, OUTSIDE PRODUCT DELIVERY 70, PRODUCT DELIVERY 54 ([registers/issue-traceability.json](registers/issue-traceability.json)). Closed unmapped issues are historical and block nothing.

## 11. Development order (view H)

Work packages in phase order with the requirements their features carry. The critical path and decision timing are in [development-plan.md](development-plan.md) section 5.

| Phase | WP | Title | Release | Features | Requirements | Decisions | Status |
|---|---|---|---|---|---|---|---|
| PH-0 | WP-00 | Owner review of the Master Blueprint | R1-FOUNDATION | — | 0 | DEC-19 DEC-21 | IN_PROGRESS |
| PH-0 | WP-01 | Consolidated release roadmap: Owner approval of the derived mapping (DEC-01) | R1-FOUNDATION | — | 0 | DEC-01 DEC-23 | UNRESOLVED |
| PH-0 | WP-02 | Performance targets and measurement method | R1-FOUNDATION | CAP-190 | 94 | DEC-02 | UNRESOLVED |
| PH-0 | WP-03 | Requirement-level test traceability (BW-REQ references in tests) | R1-FOUNDATION | CAP-140 | 61 | — | APPROVED_NOT_BUILT |
| PH-1 | WP-10 | Owner runtime procedures: non-admin, accessibility, restart and Area failure (review section 189) | R1-FOUNDATION | CAP-002 CAP-040 | 18 | DL-221 DL-222 DL-226 | COMPLETED |
| PH-1 | WP-11 | Narrow-screen navigation fix | R1-FOUNDATION | CAP-110 | 4 | DEC-15 | COMPLETED |
| PH-1 | WP-12 | Environmental authority decisions and implementation | R1-FOUNDATION | CAP-008 | 38 | DEC-13 | COMPLETED |
| PH-1 | WP-13 | Room configuration persistence move to integration-owned Store; P-09 adaptation; HA-DEV clean baseline | R1-FOUNDATION | CAP-003 CAP-004 CAP-009 CAP-010 CAP-112 | 207 | DEC-03 DEC-04 DEC-05 DEC-06 DEC-07 DEC-16 DL-273 DL-276 DL-277 | COMPLETED |
| PH-1 | WP-13A | Store persistence layer (no household-visible change) | R1-FOUNDATION | — | 0 | DEC-24 | COMPLETED |
| PH-1 | WP-14 | Gold reconfiguration-flow evidence | R1-FOUNDATION | CAP-140 | 61 | DEC-07 | COMPLETED |
| PH-1 | WP-15 | Formal Slice 2 review | R1-FOUNDATION | CAP-001 CAP-002 CAP-003 CAP-004 CAP-005 CAP-006 CAP-007 CAP-113 | 293 | DL-221 DL-222 DL-225 DL-226 | COMPLETED |
| PH-1 | WP-16 | Floors as native targeting scope in Places | R1-FOUNDATION | CAP-011 | 12 | DL-162 DL-221 DL-222 DL-226 | COMPLETED |
| PH-1 | WP-17 | Foundation contract conformance: object types, stable identity, relationships | R1-FOUNDATION | CAP-013 | 45 | DL-226 | COMPLETED |
| PH-1 | WP-18 | Integration Settings menu and Connected Storage Dependency Lock (DL-211) | R1-FOUNDATION | CAP-112 CAP-100 | 78 | — | COMPLETED |
| PH-1 | WP-19 | Place Overview and Setup, Phase 1 (DL-214, DL-215) | R1-FOUNDATION | CAP-001 CAP-003 CAP-004 CAP-005 CAP-007 CAP-008 | 246 | — | COMPLETED |
| PH-1 | WP-19A | Core-wide Unsaved Changes Protection: shared mechanism and the existing Places surfaces (DL-223) | R1-FOUNDATION | CAP-115 | 9 | DL-222 DL-223 DL-224 DL-225 | COMPLETED |
| PH-2 | WP-20 | People Slice 3: Person discovery and Add Person | R1-FOUNDATION | CAP-020 | 21 | DEC-08 DL-227 DL-228 DL-298 | COMPLETED |
| PH-2 | WP-21 | Person Setup and DL-56 consent records | R1-COMMITTED | CAP-021 | 140 | DEC-08 DL-56 DL-187 DL-228 DL-229 DL-230 DL-231 DL-232 DL-233 DL-234 DL-235 DL-237 DL-239 DL-240 DL-241 DL-244 DL-245 DL-254 DL-262 DL-263 DL-264 DL-265 DL-271 DL-287 DL-298 | COMPLETED |
| PH-2 | WP-22 | Voice enrollment (channel-aware) | R1-COMMITTED | CAP-031 CAP-032 | 252 | DL-231 DL-232 DL-233 DL-240 DL-244 DL-245 DL-255 DL-263 DL-264 DL-265 DL-266 DL-267 DL-292 DL-297 DL-299 | COMPLETED |
| PH-2 | WP-23 | Identity Assertion and fusion engine | R1-COMMITTED | CAP-030 | 121 | DL-38 DL-39 DL-64 DL-268 DL-271 DL-280 DL-281 DL-282 DL-283 DL-284 DL-289 DL-293 DL-294 DL-295 DL-296 DL-297 DL-312 | IN_PROGRESS |
| PH-2 | WP-24 | Policy and disclosure evaluation; Delegated Access Grants | R1-COMMITTED | CAP-025 CAP-041 CAP-125 | 291 | DL-190 DL-231 DL-232 DL-233 DL-235 DL-236 DL-237 DL-238 DL-239 DL-240 DL-241 DL-245 DL-246 DL-247 DL-248 DL-249 DL-250 DL-251 DL-254 DL-256 DL-257 DL-258 DL-259 DL-260 DL-261 DL-262 DL-272 DL-273 DL-276 DL-289 DL-295 DL-296 | IN_PROGRESS |
| PH-2 | WP-25 | Person external-resource associations (email, calendar, sources) | R1-COMMITTED | CAP-022 | 4 | DL-239 DL-242 DL-243 DL-244 DL-247 DL-248 DL-262 DL-264 DL-272 DL-273 DL-276 DL-277 DL-288 DL-298 | COMPLETED |
| PH-2 | WP-26 | Home identity and Home-owned resource associations | R1-COMMITTED | CAP-012 | 31 | DL-242 DL-243 DL-246 DL-247 DL-248 DL-252 DL-277 DL-288 DL-311 | COMPLETED |
| PH-2 | WP-83 | General Reasoning authorization model (DL-93; OD-100) | R1-COMMITTED | CAP-042 | 27 | DL-239 DL-240 DL-242 DL-243 DL-262 DL-264 DL-272 DL-273 DL-276 DL-287 DL-291 DL-301 | IN_PROGRESS |
| PH-2 | WP-91 | Runtime voice matching and speaker plurality (DL-144, DL-147) | R1-COMMITTED | CAP-033 | 17 | DEC-01 DL-268 DL-269 DL-270 DL-292 DL-293 DL-294 DL-297 DL-299 | IN_PROGRESS |
| PH-3 | WP-30 | Explainability evidence memory: Core reconstruction, outbox and the optional App (evaluation, then build) | R1-COMMITTED | CAP-091 CAP-090 | 117 | DEC-09 | APPROVED_NOT_BUILT |
| PH-3 | WP-30A | Explainability evaluation and benchmark | R1-COMMITTED | — | 0 | DEC-24 | APPROVED_NOT_BUILT |
| PH-3 | WP-30B | Core reconstruction, outbox and capture API | R1-COMMITTED | — | 0 | DEC-24 DL-239 DL-240 DL-273 DL-278 DL-279 DL-307 DL-309 | APPROVED_NOT_BUILT |
| PH-3 | WP-30C | Optional Explainability App | R1-COMMITTED | — | 0 | DEC-24 | APPROVED_NOT_BUILT |
| PH-3 | WP-30D | Explainability backup consistency, retention and erasure | R1-COMMITTED | — | 0 | DEC-24 DL-239 DL-240 | APPROVED_NOT_BUILT |
| PH-3 | WP-31 | Decision Trace capture library and correlation identity | R1-COMMITTED | CAP-090 | 49 | DL-279 DL-311 | APPROVED_NOT_BUILT |
| PH-3 | WP-32 | Explanation through Assist and governed retrieval | R1-COMMITTED | CAP-092 | 42 | DL-239 DL-240 DL-279 | APPROVED_NOT_BUILT |
| PH-3 | WP-33 | Evidence Packages (DL-135) | R1-COMMITTED | CAP-093 | 14 | — | APPROVED_NOT_BUILT |
| PH-4 | WP-40 | Truth current-state and historical Facts | R1-COMMITTED | CAP-050 CAP-051 CAP-052 | 188 | DL-246 | APPROVED_NOT_BUILT |
| PH-4 | WP-41 | Automation interfaces (first governed entities and events) | R1-COMMITTED | CAP-122 | 32 | DEC-12 | APPROVED_NOT_BUILT |
| PH-4 | WP-42 | Assessment-to-Platform artifact and reassessment (DL-22, DL-105, DL-107) | R1-COMMITTED | CAP-114 | 17 | DL-311 | APPROVED_NOT_BUILT |
| PH-4 | WP-80 | Core-side Extended Intelligence boundary and IF-11 contract acceptance (Release 1.0 deliverable) | R2-DEPENDENCY | CAP-162 | 45 | DEC-10 DL-298 | APPROVED_NOT_BUILT |
| PH-5 | WP-50 | Asset absorption in Core (#222 IMPLEMENT NOW list) | R1-COMMITTED | CAP-060 CAP-061 CAP-062 CAP-063 | 120 | DL-311 DL-322 DL-323 DL-324 DL-325 DL-326 DL-327 DL-328 DL-329 DL-330 DL-331 DL-332 DL-333 DL-334 DL-335 DL-336 DL-337 DL-338 DL-339 DL-340 DL-341 DL-342 | APPROVED_NOT_BUILT |
| PH-5 | WP-51 | Asset Intelligence adoption (migration) | R1-COMMITTED | CAP-065 | 12 | DEC-17 | APPROVED_NOT_BUILT |
| PH-5 | WP-52 | Person Environmental Requirements | R1-COMMITTED | CAP-024 | 7 | DEC-20 | APPROVED_NOT_BUILT |
| PH-5 | WP-53 | Stewardship obligations | R1-COMMITTED | CAP-064 | 74 | DL-334 DL-337 | APPROVED_NOT_BUILT |
| PH-6 | WP-60 | Concierge command resolution and Room Capability Model | R1-COMMITTED | CAP-080 | 159 | DL-236 DL-246 DL-285 DL-286 DL-287 DL-288 DL-289 DL-290 DL-291 DL-293 DL-294 DL-295 DL-296 DL-301 DL-302 DL-303 DL-304 DL-305 DL-306 DL-307 DL-308 DL-309 DL-310 DL-312 DL-313 DL-314 DL-317 DL-318 DL-319 DL-320 DL-321 | IN_PROGRESS |
| PH-6 | WP-61 | Communication and delivery across surfaces | R1-COMMITTED | CAP-081 CAP-082 | 95 | DEC-12 DL-258 DL-259 DL-300 DL-301 DL-302 DL-303 DL-308 DL-310 | IN_PROGRESS |
| PH-6 | WP-62 | Continuity: preferences, restoration, Follow-Me | R1-COMMITTED | CAP-023 CAP-070 | 138 | DL-239 DL-248 DL-251 DL-300 DL-301 DL-305 DL-308 DL-310 DL-312 DL-313 DL-314 DL-315 DL-316 DL-317 | IN_PROGRESS |
| PH-7 | WP-70 | Gold evidence completion and External Storage documentation | R1-FOUNDATION | CAP-100 CAP-120 CAP-121 CAP-140 | 88 | DL-253 DL-311 | APPROVED_NOT_BUILT |
| PH-7 | WP-71 | Data portability and erasure | R1-COMMITTED | CAP-130 | 43 | — | APPROVED_NOT_BUILT |
| PH-7 | WP-72 | Complete removal contract | R1-FOUNDATION | CAP-131 | 25 | DEC-04 DL-231 DL-232 DL-233 | APPROVED_NOT_BUILT |
| PH-7 | WP-73 | Product icons | R1-COMMITTED | CAP-170 | 1 | DL-274 DL-275 DL-276 DL-298 | COMPLETED |
| PH-7 | WP-74 | Distribution repository split | UNVERIFIED | CAP-180 | 1 | — | FUTURE_EXTENSION |
| PH-7 | WP-75 | Predecessor retirement criteria | R1-FOUNDATION | — | 0 | DEC-18 | UNRESOLVED |
| PH-7 | WP-76 | Specialized App Standard conformance for Voice Evidence and Explainability (GAP-37) | R1-COMMITTED | CAP-032 CAP-091 | 284 | DEC-09 DL-240 | UNRESOLVED |
| PH-8 | WP-81 | Extended Intelligence implementation (appliance and Core client) | R2-COMMITTED | CAP-160 | 5 | — | FUTURE_EXTENSION |
| PH-8 | WP-82 | Household Knowledge Provider ingestion | UNASSIGNED | CAP-151 | 1 | — | FUTURE_EXTENSION |
| PH-8 | WP-84 | Coding AI appliance boundary record | UNASSIGNED | CAP-161 | 1 | DEC-11 | UNRESOLVED |
| PH-8 | WP-85 | Advanced Analytics: capability definition and governing record | R2-COMMITTED | CAP-165 | 1 | DEC-23 | UNRESOLVED |
| PH-8 | WP-92 | Home Intelligence hosting | UNVERIFIED | CAP-150 | 1 | DEC-01 | FUTURE_EXTENSION |
| PH-9 | WP-90 | Additional Editions (Layer 0 platforms other than Home Assistant) | R3-EXTENSION | CAP-153 | 4 | DEC-01 | FUTURE_EXTENSION |

## 12. Asset Intelligence absorption (view I)

| Feature | Release | Requirements | Implemented |
|---|---|---|---|
| CAP-060 Asset Records and Asset Device (Model B) | 1.0 | 81 | no |
| CAP-061 Asset environmental risk evaluation (At Risk; governed replacement for 'Asset Health') | 1.0 | 19 | no |
| CAP-062 Asset documents (digital and physical-only) | 1.0 | 11 | no |
| CAP-063 Custody, loans and care evidence | 1.0 | 9 | no |
| CAP-064 Stewardship obligations | 1.0 | 74 | no |
| CAP-065 Asset Intelligence adoption (one-time, authoritative, terminating) | 1.0 | 12 | no |

Migration of Asset Intelligence records needs its own governed migration, verification, rollback and retirement plan ([asset-intelligence-migration.md](asset-intelligence-migration.md)); nothing is migrated.

## 13. Coverage limits

- Sources not decomposed into requirements: canonical models, ADR text beyond the ledger rows, the consolidation review's acceptance procedures, and proposed documents in other repositories. Their obligations reach the baseline through the contracts and decisions that govern them.
- Decision-sentence requirements (LOW confidence) may include rationale wording; each needs a check before it is used as acceptance criteria.
- A decision shared by several features is assigned by keyword match; the basis is recorded on each requirement.
- Requirement-level test coverage is minimal until WP-03.
