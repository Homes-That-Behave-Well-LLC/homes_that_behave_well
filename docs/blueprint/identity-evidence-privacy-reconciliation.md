# Identity-Evidence Privacy, Consent and Authorization Reconciliation

> **Document status: Operational — PROPOSED, not Owner-approved.** Reconciles the Owner direction
> recorded as DL-187 (2026-12-19, Issue #226) with the accepted architecture. Creates no architecture
> authority: the [decision ledger](../governance/decision-ledger.md), accepted contracts and
> [authority order](../governance/authority-order.md) prevail. Every contract amendment here is proposed
> and not applied. Open questions stay open (GAP-41 to GAP-50). The legal summary is research, not
> legal advice, and makes no compliance claim. Version 0.2.0-proposed, 2026-12-19, on `1601e8b`: CA-2
> (TR-1 to TR-7) is superseded by the authorization-restore integrity contract in
> [authorization-restore-integrity.md](authorization-restore-integrity.md) (Owner direction DL-188). Version 0.1.0-proposed on `c222994`.
> Index: [README.md](README.md).

**Request classification (DL-180).** Primary: GOVERNANCE. Secondary: privacy and security requirements;
Person configuration; cross-capability contract reconciliation. Release 1.0 Foundation, with Release
2.0 Extended Intelligence relationships. Runtime implementation: not authorized.

**Status labels.** Each finding carries one of: ALREADY APPROVED (an accepted ledger entry or contract
states it), ALREADY IMPLEMENTED (code and tests exist; file named), PARTIALLY COVERED, NEW OWNER
DIRECTION (DL-187 states it and nothing accepted did), PROPOSED (this document recommends it), LEGALLY
UNVERIFIED, or STILL OPEN.

---

## 1. Executive summary

1. **Most of the direction is already governed.** DL-56, DL-57, DL-108, DL-120, DL-145 to DL-147,
   DL-166, DL-73, DL-34 and DL-130 already state that consent is required per association and purpose,
   that an administrator flag is never proxy or care authority, that observation is not association,
   that no unassociated observation is ever attributed retrospectively, that biometric processing stays
   local, and that historical access is classified before assembly. Section 3 maps each clause to its
   permanent `BW-REQ` identifiers. No new privacy subsystem is needed.
2. **The code already fails closed.** `custom_components/htbw/authorization.py` matches a User to a
   Person only through the native `person.user_id` (`subject_relationship`, `linked_person_id`
   returning nothing when the match is not unique). It returns `PROXY_NOT_ESTABLISHED` for every proxy
   request. `custom_components/htbw/voice_enrollment.py` returns `NOT_GIVEN` consent for every Person,
   so Enroll Voice is never available. No enrollment capture exists (#163, #225 open). Tests:
   `tests/components/htbw/test_voice_identity.py`, `tests/components/htbw/test_panel.py`.
3. **Three Foundation findings**, each inside a decision DEC-24 already depends on, so DEC-24's blocking
   set does not grow:
   - **GAP-39 (DEC-05).** A native Home Assistant restore can return `htbw.trust` to an earlier state. A
     withdrawal or revocation made after the backup would then be silently reactivated. DEC-05's "never
     restores trust" covers only Core's own configuration recovery. Proposed: the trust-restore
     contract TR-1 to TR-7 (section 20, CA-2).
   - **GAP-40 (DEC-08).** The People boundary has no row for personal-device association, and none for
     the purpose-scoped identity-evidence authorization that DL-56 requires. Proposed: two rows (CA-1).
   - **GAP-38 (LA-2, DEC-09).** The Foundation part is a common minimum evidence envelope (ME-1 to
     ME-10) and the rule placing each field in its owner's Store. The per-action enumerations belong to
     feature contracts written before each feature is built (CA-3).
4. **Ten open questions** become GAP-41 to GAP-50 (section 14). Each carries a recommendation and the
   approval it needs. None blocks DEC-24.
5. **Legal research** (section 15) changes no Foundation contract. It supports the local-first,
   per-purpose and never-bundled design and identifies where qualified legal review is needed. One
   example is any distribution in which HTBW LLC could control biometric data. G.T. v. Samsung (7th
   Cir., August 7, 2026) is confirmed and summarized with its limits.

## 2. Current architecture assessment

| Area | Accepted architecture | Implementation | Status |
|---|---|---|---|
| User to Person | Home Assistant owns People, Users and their association; Core keeps no competing registry; recognition never grants commissioning authority (DL-166, BW-REQ-1857, BW-REQ-1858) | `authorization.py`: `linked_person_id`, `subject_relationship` (SELF only on an exact `user_id` match) | ALREADY APPROVED; ALREADY IMPLEMENTED (resolution only) |
| Administrator authority | Necessary for admin writes, never sufficient for governed authority; never proxy, care or biometric consent (DL-57, DL-109, DL-145, DL-148; BW-REQ-1221, BW-REQ-1224, BW-REQ-1733) | `proxy_authority` returns `PROXY_NOT_ESTABLISHED` for everyone | ALREADY APPROVED; ALREADY IMPLEMENTED (fails closed) |
| Consent record | One canonical record: Person, evidence source, capability, data class, state, scope, granted/effective/withdrawal times, self-or-proxy actor, surface, deletion and retention-floor effects (DL-56, BW-REQ-1211 to BW-REQ-1220, BW-REQ-0629); held in `htbw.trust` (DEC-08, PROPOSED) | Not built; consent fails closed (`voice_identity_consent`) | ALREADY APPROVED (record); PROPOSED (placement); NOT BUILT (#225) |
| Evidence eligibility | Consent gates eligibility before weighting; withdrawn evidence is excluded, never down-weighted (BW-REQ-0526 to BW-REQ-0528, BW-REQ-0626); every evidence class opt-in (BW-REQ-0621) | Fusion not built | ALREADY APPROVED |
| Enrollment | Explicit (BW-REQ-0624); consent first, no capture without it (I3, BW-REQ-0680); ten recordings handed off with `person_id` (BW-REQ-0661, BW-REQ-0665); one Voiceprint (BW-REQ-0678) | Readiness gate only (`voice_enrollment.py`, #212) | PARTIALLY COVERED: the User = Person = enrollee match and session binding are NEW OWNER DIRECTION (DL-187 clause 3) |
| Locality | Speaker-biometric processing HA-Prod-local; no cloud fallback (DL-120, BW-REQ-1549 to BW-REQ-1554, BW-REQ-0653, BW-REQ-0683) | App on the Supervisor; Voiceprints on Connected Storage | ALREADY APPROVED; ALREADY IMPLEMENTED (App) |
| Retrospective association | Prohibited for every evidence class (DL-108, BW-REQ-1445 to BW-REQ-1454) | n/a | ALREADY APPROVED |
| Attribution | Behaviour attribution separate from identity attribution; Known, Probable, Unknown Source; Known Person, Unknown Person, No Person (DL-73, BW-REQ-1278 to BW-REQ-1288); Unknown Actor correlation identifies nobody (DL-74) | Not built | ALREADY APPROVED |
| Historical access | One surface, classified before assembly, subject authorization reusing caretaker-of and Person Setup (DL-130, BW-REQ-1604 to BW-REQ-1613); audience composition, not requestor identity (DL-34); an endpoint contributes context, never authority (DL-140, BW-REQ-1708) | Not built | ALREADY APPROVED |
| Restore | Voiceprints revalidated after restore and never resurrected (identity contract, BW-REQ-0769, BW-REQ-0770); configuration recovery never restores trust (DEC-05, PROPOSED); "revoked authorization is never restored" (DL-186 C) | App restore revalidation implemented (`apps/htbw_voice_evidence/DOCS.md`) | PARTIALLY COVERED: native restore of `htbw.trust` not addressed (GAP-39) |

## 3. Requirements gap analysis (traceability)

Discussion labels from the directive (VE-IDENTITY-01 and similar) are not promoted to identifiers.
Traceability marks: ALREADY COVERED, IMPLEMENTED AND VERIFIED, PARTIALLY COVERED, NEW REQUIREMENT,
CONTRACT CLARIFICATION, CONTRADICTION, OWNER DECISION, LEGAL RESEARCH ITEM.

| DL-187 clause | Governing requirements | Mark | Action |
|---|---|---|---|
| 1 Household data control | BW-REQ-1549 to BW-REQ-1554 (DL-120); DL-185/DL-186 App ownership | ALREADY COVERED | None. External backup stays a household choice through native backup (section 10) |
| 2 Authentication is not identity | BW-REQ-1857, BW-REQ-1858; BW-REQ-1221, BW-REQ-1224; BW-REQ-1977 (command authorization, proxy fails closed) | IMPLEMENTED AND VERIFIED (resolution and proxy) | None |
| 3 Enrollment authorization | BW-REQ-0624, BW-REQ-0680, BW-REQ-0661, BW-REQ-0665, BW-REQ-1215 | PARTIALLY COVERED; CONTRACT CLARIFICATION | CA-4: enrollment authorization sequence E-1 to E-9 in the identity contract, before #163 |
| 3 "An administrator cannot enroll another adult" | BW-REQ-1224 (admin flag never proxy); BW-REQ-1215 allows proxy consent through DL-57 grants | PARTIALLY COVERED | The direction narrows enrollment to self-enrollment; proxy enrollment for minors and representatives stays open (GAP-43) |
| 4 Voice Evidence ownership | BW-REQ-0665, BW-REQ-0678, BW-REQ-0679, BW-REQ-1998, BW-REQ-0642 | ALREADY COVERED | None |
| 5 Voice Identity placement | DL-148 §32; #225 scope item 2 | ALREADY COVERED (path) | Section 11 adds the state distinctions |
| 6 Device association is not authorization | BW-REQ-1212, BW-REQ-1213 (DL-56); BW-REQ-0621; BW-REQ-1225 | ALREADY COVERED (rule); CONTRACT CLARIFICATION (placement) | CA-1 (DEC-08 rows), CA-5 (Identity filter wording) |
| 6 Evidence authorization fields | BW-REQ-0629 (record shape: source, capability, scope, times, actor, surface) | ALREADY COVERED | Purpose = DL-56 "capability"; provenance = actor and surface |
| 7 Unauthenticated attribution | BW-REQ-1278 to BW-REQ-1288 (DL-73); DL-74; BW-REQ-0896 | ALREADY COVERED | None |
| 7 Explainability attribution fields | DL-73; DL-108 (later statement as its own event); DL-129; OD-97 (#219, open) | PARTIALLY COVERED | CA-6 into Contract E (WP-30B); correction mechanics stay #219 |
| 8 No duplicate biometric repository | BW-REQ-1549 (no biometric payload in the assertion, DL-120); DL-108 (biometric internals never persisted in the record model) | ALREADY COVERED | Protection of comparison results: GAP-46 |
| 9 Explainability access | BW-REQ-1604 to BW-REQ-1613 (DL-130); DL-34; BW-REQ-1708 | PARTIALLY COVERED | Classification A to E: GAP-44 |
| 10 One authority per setting | UX/IA §19 and §22 | ALREADY COVERED | Section 11 |
| 11 Separate authorizations | BW-REQ-0527 (consent is scoped); DL-120 ("one flow's authorization is never consent for another"); DL-145 (policy and consent separate) | ALREADY COVERED (principle); CONTRACT CLARIFICATION (five purposes named) | CA-1 row text; section 9 |
| 12 Deletion | DL-56 (deletion versus the DL-47 structural floor); DL-136 (erasure); DL-145 | ALREADY COVERED | Section 9 |
| 12 Restore never reactivates withdrawal | DL-186 C; DEC-05 (PROPOSED) | CONTRADICTION (native restore) | GAP-39, CA-2 |
| GAP-38 minimum evidence | DL-186 RD-5; LA-2 | CONTRACT CLARIFICATION | CA-3 |
| Jurisdiction, minors, employees | none | LEGAL RESEARCH ITEM; OWNER DECISION | GAP-43, GAP-47, GAP-48 |

**New requirements.** None is created here. The register is regenerated from accepted sources only. DL-187
is an Owner direction that no capability lists as governing, so it generates no requirement until the
Owner accepts the contract amendments. Those amendments would then generate requirements through their
contracts.

## 4. Identity-evidence authorization model

Seven concepts, never collapsed (DL-56, DL-108, DL-166; DL-187 clauses 2, 6, 7):

| Concept | Meaning | Record and owner | Confers |
|---|---|---|---|
| Authentication | Home Assistant established a User session | Native auth | That a User is present; nothing about a Person |
| User-to-Person association | `person.user_id` links a User to a Person | Native Person (DL-166) | Candidate self-relationship only |
| Identity association | A device, voice subject or session is said to belong to a Person | Person partition of `htbw.household` (DEC-08; CA-1) | Nothing by itself |
| Identity evidence | An observation from an associated source | Evidence; Identity Assertions in `htbw.identity` | Nothing unless eligible |
| Consent / evidence authorization | The Person (or a DL-57 proxy) allows a source to be used for a purpose | DL-56 record in `htbw.trust` | Eligibility for that purpose only |
| Person resolution | Identity fuses eligible current evidence into a purpose-scoped assertion with a band, `unknown` or `ambiguous` | `htbw.identity` | An input to authorization |
| Authorization | Operational Trust decides whether this action may proceed | Outcome in `htbw.trust` history | The action, for this request |
| Historical attribution | A record names the Person resolved at the time | Owner record (DL-122, DL-73) | Nothing now |
| Historical access | Who may see that record now | DL-130 classification at the query boundary | Disclosure, per request |

**Eligibility rule (ALREADY APPROVED, BW-REQ-0626).** Identity considers an observation only if its
source has an identity association and a current authorization for this purpose. Withdrawn, declined,
not-given or restore-unconfirmed authorizations exclude the evidence before weighting. An available
observation is never eligible merely because it is available.

## 5. Enrollment authorization (CA-4, feature-level, before #163)

| Step | Check (Integration backend, every step) | Fail-closed outcome |
|---|---|---|
| E-1 | Authenticate: an active, non-system household User (`is_household_user`) | Unavailable; no session |
| E-2 | Resolve the User-to-Person association: exactly one Person has this `user_id` | `association_missing` or `association_ambiguous` |
| E-3 | Identify the enrollment Person by stable `person_id` from the request, never by name | `person_unknown` |
| E-4 | Verify E-2 = E-3 by `person_id` | `person_mismatch`. An administrator acting for another adult ends here |
| E-5 | Verify authorization: DL-56 enrollment consent `granted` for this Person; household readiness gate (#212) passes; no Voiceprint exists (I1) | The named blocker (DL-41) |
| E-6 | Open a server-side session bound to (`user_id`, `person_id`, consent record version, policy version); only then accept recordings | Nothing is recorded before this step |
| E-7 | Bind each recording to the session; a recording outside a valid session is discarded, never stored | Recording rejected |
| E-8 | Revalidate E-1 to E-5 before each recording and before handoff. Abort on user deactivation, a changed `person.user_id`, Person deletion, consent withdrawal, Voice Identity disabled, or session expiry | Session aborted; partial recordings deleted (DL-43 temporary samples); outcome recorded |
| E-9 | Hand off the ten recordings with `person_id` (Contract B) only if E-8 passes at handoff | No handoff |

The frontend shows availability, but enforcement is entirely in the backend (DL-187 clause 3). Evidence
committed: the session start, abort or handoff outcome under the envelope in CA-3. Proxy enrollment
remains `PROXY_NOT_ESTABLISHED` until GAP-42 and GAP-43 are decided.

## 6. Personal-device consent model

| Use | What it means | Authorization needed | Status |
|---|---|---|---|
| Device association | This phone, watch, tablet or BLE tag belongs to this Person | DL-56 association consent (BW-REQ-1213) | ALREADY APPROVED |
| Presence use | The device's presence may update the Person's presence | A purpose-scoped authorization (`presence`) | PROPOSED purpose name (CA-1) |
| Room context | The device places the Person in a Room for personalization | A purpose-scoped authorization (`room_context`) | PROPOSED |
| Identity evidence | The device may support resolving who is speaking or acting | A purpose-scoped authorization (`identity_evidence`) | PROPOSED |
| Historical attribution | Records may name the Person on the strength of this device | Subject to GAP-41 | STILL OPEN |

A device observation without authorization remains an unidentified-device observation (DL-56). Removing
the association ends every purpose. Withdrawing one purpose leaves the others (DL-187 clause 11). A
caretaker's device is never evidence for the cared-for Person (DL-57, BW-REQ-1225). Raw BLE primitives
remain excluded as Room evidence (DL-113, BW-REQ-1498).

## 7. Explainability attribution model (CA-6, for Contract E in WP-30B)

Every attributed Explainability record carries:
- the observed event and its time;
- the initiating mechanism: authenticated command, automation, manual or physical control, voice, or
  unknown;
- the Behaviour Source tier (DL-73);
- the Person Attribution state and, where Known, the Identity Assertion reference and band;
- the evidence categories used (category names only, such as "voice", "device", "authenticated
  session"; never biometric payload or Match Levels; see GAP-46);
- the policy and contract versions;
- the stated uncertainty;
- links to later correction events.

**Never promoted.** An inferred Person stays inferred. A verified authenticated Person is only the User's
resolved Person for an authenticated command. Proximity or adjacency stays supporting evidence. A later
statement is its own dated event (DL-108). A correction is a new linked record (DL-26, DL-27; mechanics
#219). History is never recomputed from current identity state.

## 8. Explainability access model

The question is OPEN (GAP-44). The recommendation reuses DL-130's classification-before-assembly:

| Class | Content | Proposed audience | Enforcement point |
|---|---|---|---|
| A Shared | Household-scope events (a light turned on; a door locked) without a Person's restricted detail | Household members; audience composition governs the surface (DL-34) | Query and response boundary in Core |
| B Own | A Person's own attributed history | The Person, authenticated and resolved | Same |
| C Another's restricted | Another Person's personal history | Only through a DL-57 grant or the DL-130 caretaker path | Same |
| D Administrator | Configuration, system and shared evidence | Administrators; never class C by the administrator flag alone (DL-57) | Same |
| E Safety | DL-79 Safety-category evidence | Minimum necessary disclosure under DL-79 | Same |

A kiosk or shared-dashboard login authenticates the device's account, not the viewer or speaker (DL-140,
DL-187 clause 9). Voice and kiosk requests therefore see class A only, unless the speaker is resolved
with sufficient band for class B. The optional App returns records only for an authorization Core
supplies; it never decides access (section 26.1 of the
[Foundation architecture](foundation-architecture.md)). Access is never solved by deleting attribution.

## 9. Consent and withdrawal lifecycle

Five separate authorizations (DL-187 clause 11), each a DL-56 record with its own history. None implies
another, and the user interface never sets two with one control.

| Purpose | Grant | Withdrawal effect | Survives withdrawal (DL-47 floor) | Store |
|---|---|---|---|---|
| Voice enrollment and use | The Person, self (CA-4) | Evidence ineligible immediately; Contract D deletes the Voiceprint and retained recordings (BW-REQ-0743) | That consent existed, scope, who, when, deletion triggered | `htbw.trust` |
| Recording retention | Household policy (DL-145 Option A) and the Person's consent | Recordings deleted; Voiceprint kept | Same | Policy in the entry; consent in `htbw.trust` |
| Device identity evidence | The Person, per device and purpose | That purpose stops; association and other purposes continue | Same | `htbw.trust` |
| Historical attribution | GAP-41 | Future records stop naming the Person through that source; past records are not rewritten | Same | `htbw.trust` |
| External backup | Household (native backup settings) | Future backups only; existing copies age out by the household's rotation (no erasure claim) | n/a | Native |

**Deletion.** Voiceprint deletion is not history deletion. Attributed history follows its own retention
(DL-122) and DL-136 erasure. An individual erasure request is honoured even within a retention period;
retention never overrides it. Preservation Holds remain OD-39 and OD-36 and are not decided here (GAP-50).
No universal deletion rule is set; jurisdiction questions are in GAP-47.

## 10. Backup and restore analysis

| Artifact | Where | In native backups? | Restore behaviour today | Gap |
|---|---|---|---|---|
| `htbw.trust` | `.storage` (Store) | Yes, with Home Assistant configuration | Loads as the backup's state | **GAP-39**: withdrawals and revocations after the backup reactivate |
| `htbw.household` (identity associations) | `.storage` | Yes | Loads | Inert without authorization; covered by TR-4 |
| Voiceprints, retained recordings | Connected Storage, Voice Identity folder | UNKNOWN whether a network-storage share is in a Home Assistant backup (verify in WP-30A) | App revalidates every Voiceprint and never resurrects one (BW-REQ-0769) | GAP-45 (household choice) |
| Explainability App repository | App `/data` | Expected with the App (UNKNOWN, WP-30A) | Snapshot promoted, integrity checked (section 25.8 of the architecture) | Must not reactivate authorization (DL-186) |
| Identity Assertions | `htbw.identity` (short retention) | Yes | Historical only | None |

**Superseded (DL-188).** The trust-restore proposal below is replaced by the authorization-restore
integrity contract in [authorization-restore-integrity.md](authorization-restore-integrity.md). That contract keeps restored authorizations active with a review notice where no
later revocation is known, and blocks known later revocations. Home Assistant has no integration restore
hook, and network-storage mounts are not in backups; both are verified there. The text below is kept as
history.

**Trust restore contract (CA-2, proposed).** TR-1 to TR-7 in section 20. The recommendation is restore
detection plus revalidation of sensitive purposes. Detection is UNKNOWN: whether Home Assistant exposes a
supported restore signal to an integration must be verified (added to the Foundation unknowns). The
Voice Evidence App and, when installed, the Explainability App serve as independent witnesses for
detection.

## 11. UI permission-placement map

Placement follows the subject-first model (UX/IA §18 and §19: "one configuration element has one
architectural owner, but may have multiple contextual paths") and Settings §22. Every entry point reads
and writes the single DL-56 record or policy. None holds a copy.

| Path | Shows | Writes | Authoritative record | Status |
|---|---|---|---|---|
| People › Person › Identity › Voice Identity | Availability (household readiness), eligibility (E-1 to E-5 result), consent state (six DL-56 states), recording retention (household policy plus the Person's consent), Voiceprint status (App-synchronized), withdraw, Remove my Voiceprint, re-enrollment eligibility | Voice consent (self); enrollment start; withdrawal; deletion | DL-56 record in `htbw.trust`; Voiceprint in the App | ALREADY APPROVED path (#225); content PROPOSED |
| People › Person › Identity › Associated Devices | Each associated device and which purposes are authorized | Association (self; admin only with the Person's consent) | Identity association in the Person partition | PROPOSED (CA-1) |
| People › Person › Identity › Evidence Permissions | Per source and purpose authorizations, with history | Grant or withdraw per purpose (self) | DL-56 records in `htbw.trust` | PROPOSED. It is the per-Person view of the same records as the two pages above, not a third store |
| People › Person › Operational Trust | Voice authorization (may act or receive private content by voice); delegated access | Admin; the Person | `htbw.trust` | ALREADY APPROVED (DEC-08 rows) |
| Settings › Privacy & Data | Household summary: Voice Evidence and Explainability availability, retention policy, which purposes are in use (counts, not other Persons' details), historical access policy, backup status, links to each owner page | Nothing Person-scoped; household policies only where they already live | Links to the authoritative pages | UX/IA §22 names "Privacy & Data". The Owner's proposed name "Privacy & Permissions" is a rename for Owner choice |
| Settings › Explainability | Extended Explainability enablement, App availability and readiness, retention choice (existing options only), access policy, household-directed erasure | Core household policy (section 26.1) | Config entry options; mirrored to the App | PROPOSED; no raw database settings; no new retention periods |
| Settings › Identity Services | Household Voice Identity enablement, recording-retention policy (DL-145), Voice Evidence App readiness | Household policy | Config entry (DL-151) | ALREADY APPROVED placement (DL-148) |

An administrator never sees another adult's consent controls as editable. Withdrawal by another Person is
limited to the suspend action proposed in GAP-49.

## 12. Household consent language (proposed)

Plain household language only. It is **not legal consent wording**, makes no claim that a checkbox
satisfies any law, and is not jurisdiction-specific (GAP-47).

- Voice Identity: "Let BehavesWell recognize your voice in this home. Your voice is processed only on
  this home's equipment. You can turn this off at any time; turning it off deletes your voice profile."
- Recording retention: "Keep your ten enrollment recordings so your voice profile can be rebuilt after
  an update, without asking you to record again. You can delete them at any time."
- Device evidence: "Use your [device] to help tell who is here. This is separate from letting it show
  where you are."
- Historical attribution: "Keep a history that names you when BehavesWell recognized you."
- Withdrawal confirmation: "From now on, BehavesWell will not use [source] for [purpose]. What happened
  before stays as it was recorded. To remove your history, use Remove my history."

## 13. Backend authorization contracts

| Contract | Enforced by | Inputs | Fails closed when |
|---|---|---|---|
| Self relationship | Core (`authorization.py`) | User, `person_id` | No unique `person.user_id` match |
| Enrollment authorization | Core (E-1 to E-9) | User, `person_id`, consent, readiness, session | Any step fails |
| Evidence eligibility | Identity | Source, purpose, current DL-56 record | Record absent, not granted, or restore-unconfirmed |
| Historical access | Operational Trust at the query boundary (DL-130) | Requester resolution, class, grants, audience | Class undetermined, insufficient band, or no grant |
| App requests | The App, verifying Core's bearer authentication | Core-issued request carrying an authorization reference | Missing or invalid reference; the App never authorizes |
| Trust restore | Core (authorization-restore integrity contract; supersedes TR-1 to TR-7) | Restore marker, revocation reference | Known later revocation, contradictory, untrustworthy or unavailable evidence for the authorization concerned |

## 14. Open decision register (GAP-41 to GAP-50)

None is approved. Each needs an explicit Owner statement. None blocks DEC-24 (section 17).

| ID | Question | Evidence | Alternatives | Recommendation | Legal | Owner approval |
|---|---|---|---|---|---|---|
| GAP-41 | Real-time resolution versus historical attribution | DL-56 (capability-specific consent), BW-REQ-0527, DL-120 (no cross-flow consent), DL-122 | 1 combined; 2 separate; 3 historical inherits real-time with an independent opt-out | **2 Separate.** It is the clearest and most private, and withdrawal is independent. It needs no schema change: purpose-scoped records already allow it. The user interface may present the two together but records them apart | GDPR and UK GDPR purpose limitation; CPA purpose specification | "I decide GAP-41: option N" |
| GAP-42 | Adults without a Home Assistant account | DL-166 (a Person may exist without a User); DL-187 clause 3 | a no enrollment until the adult has their own non-admin User; b subject-present facilitated session; c DL-57 proxy | **a.** It uses the native mechanism (create a non-admin User), keeps E-4 intact and needs no new construct | Representative consent varies by jurisdiction | "I decide GAP-42: option x" |
| GAP-43 | Minors and legally authorized representatives | DL-57 (proxy for a minor through a grant; HTBW asserts no legal sufficiency); BW-REQ-1215 | a no biometric enrollment of minors or represented persons in Release 1.0; b DL-57 proxy with a recorded grant basis; c age-banded rules | **a for Release 1.0**, with b prepared for a later decision after qualified legal review | BIPA 15(b) "legally authorized representative"; GDPR Art. 8; PIPL Art. 31 (under 14) as recalled, unverified; Quebec express consent | "I decide GAP-43: option x" |
| GAP-44 | Explainability access classes | DL-130, DL-34, DL-57, DL-79 | the table in section 8, or a narrower administrator class | **Section 8 as proposed**: the administrator never sees class C by the flag alone | Access rights (GDPR Art. 15; CCPA) are subject rights, not household rights | "I approve the access classes A to E" |
| GAP-45 | Biometric material in backups | DL-120, DL-145, identity-contract restore revalidation | a include through native backup, revalidated on restore; b exclude, re-enroll after host loss; c household choice | **c**, default following Home Assistant's own inclusion of the share. Recordings retained under Option A go to off-host backups only with explicit household choice. Revalidation always | Cross-border backup destinations (GDPR Chapter V, PIPL Art. 38) where a household is not exempt | "I decide GAP-45: option x" |
| GAP-46 | Minimum retained identity evidence in Explainability | DL-120 (no biometric payload), DL-108 | a outcome, band and evidence categories only; b plus per-candidate Match Levels; c plus the top Match Level only | **a.** Match Levels against other Persons' Voiceprints reveal comparisons with people who were not the subject | Biometric-derived data definitions (CCPA "biometric information"; MHMDA) | "I decide GAP-46: option x" |
| GAP-47 | Jurisdiction | Section 15 | a no jurisdiction engine; product documentation and household-facing honesty; b per-jurisdiction profiles | **a for Release 1.0**, with qualified legal review before commercial distribution | Every row of section 15 | "I decide GAP-47: option x" |
| GAP-48 | Domestic employees and visitors | DL-57 (minimal Person record for non-residents); DL-33, DL-56 (guests are Unknown, never synthetic Persons) | a no biometric enrollment for non-residents in Release 1.0; b allow with self-enrollment | **a.** Employer biometric duties and power imbalance (ICO; Colorado employer rules) | BIPA; CPA employer provisions; ICO imbalance-of-power guidance | "I decide GAP-48: option x" |
| GAP-49 | Emergency access revocation | DL-57 (revocation immediate and prospective); DL-151 destructive disable | a only the subject withdraws; b an administrator may suspend (fail closed) but never grant; c b plus household-wide Voice Identity disable | **c.** Suspension only removes access, and the subject alone restores their own consent | None specific | "I decide GAP-49: option x" |
| GAP-50 | Legal holds and identity evidence | OD-36, OD-39 open; DL-108 (a hold never resurrects or authorizes association) | a holds never suspend Voiceprint or recording deletion; b holds may suspend deletion of attributed records only | **a**, pending qualified legal review; decided with OD-36 | Litigation-hold duties are jurisdiction-specific | Decided with OD-36 |

## 15. Legal research summary

Research, not legal advice. Categories: STATUTORY REQUIREMENT, REGULATORY GUIDANCE, COURT HOLDING, LEGAL
INTERPRETATION, PRODUCT RECOMMENDATION, OWNER DECISION, UNRESOLVED LEGAL QUESTION. "Verified" means read
in an official or primary-adjacent source during this work. "Unverified" means taken from secondary
sources or recalled; it needs qualified review.

| Jurisdiction | Finding | Category | Verification |
|---|---|---|---|
| Illinois BIPA (740 ILCS 14) | Written release before collection; public retention schedule; 2024 amendment (SB 2979): one recovery per person for 15(b) and 15(d) violations, and an electronic signature counts | STATUTORY REQUIREMENT | Secondary sources (law-firm analyses); statute text not read |
| Seventh Circuit, G.T. v. Samsung Electronics America, Inc., No. 25-1120 | Decided August 7, 2026 (argued October 28, 2025), affirming dismissal (N.D. Ill.). As reported: "possession", "collect", "capture" and "obtain" require the private entity's **control** over the biometric data; face templates that "remain parked within the confines of the user's own personal device", with no plausible allegation that Samsung could access, modify or use them, did not trigger 15(a) or 15(b); a "may collect" privacy-policy statement was too speculative | COURT HOLDING (federal; binds courts in the Seventh Circuit; Illinois state courts are not bound) | Caption, number and date confirmed from the court-opinion listing (Justia) and two analyses (Mayer Brown, August 20, 2026; WLF, September 1, 2026); **the opinion text was not read**: confirm before reliance. No information on rehearing or certiorari |
| Applicability of Samsung | Supports, but does not establish, that a vendor which never controls household biometric data is outside BIPA's collection duties. The commentary expects a different result where data reaches company servers or the vendor retains access. HTBW LLC's position depends on the no-routine-transmission rule (DL-187 clause 1) holding for support, diagnostics and backups | LEGAL INTERPRETATION; PRODUCT RECOMMENDATION | Qualified legal review needed |
| Texas Bus. & Com. Code §503.001 | Voiceprint is a biometric identifier; capture for a commercial purpose needs prior notice and consent; destruction deadline; Attorney General enforcement up to $25,000 per violation; 2025 amendments effective January 1, 2026 not confirmed | STATUTORY REQUIREMENT | Official statute page located; current text not fully read |
| Washington RCW 19.375 | Notice and consent before enrolling a biometric identifier in a database for a commercial purpose; excludes audio recordings and data generated from them; Attorney General enforcement | STATUTORY REQUIREMENT | Official RCW pages located |
| Washington My Health My Data Act (RCW 19.373) | Biometric data is consumer health data; broader definition; private right of action through the Consumer Protection Act | STATUTORY REQUIREMENT | Secondary |
| Colorado HB24-1130 (C.R.S. 6-1-1314) | Effective July 1, 2025; applies to controllers of any Colorado resident's biometric data regardless of thresholds; written policy; deletion within set periods; employer limits; no private right of action | STATUTORY REQUIREMENT | Official bill page located; secondary summaries |
| California CCPA/CPRA | Biometric information processed to identify a consumer is sensitive personal information; right to limit; the definition lists voice recordings | STATUTORY REQUIREMENT; REGULATORY GUIDANCE | Attorney General page; household-use applicability unverified |
| EU GDPR | Biometric data for unique identification is special-category (Art. 9); explicit consent is the usual condition; the household exemption (Art. 2(2)(c)) is construed narrowly and does not cover providers that supply the means | STATUTORY REQUIREMENT; REGULATORY GUIDANCE (EDPB voice-assistant guidelines 02/2021: explicit consent and a non-biometric alternative; EDPB Statement 1/2026 on the exemption) | EDPB sources located; full text not read |
| EU AI Act | Verification or authentication and non-remote identification are outside "remote biometric identification"; Article 5 bans biometric categorisation inferring sensitive traits; the purely personal non-professional activity exclusion for deployers (Art. 2(10)) is recalled | REGULATORY GUIDANCE (Commission service desk) | Art. 2(10) unverified |
| UK GDPR (ICO biometric recognition guidance) | Explicit consent usually the appropriate condition; it cannot be inferred from conduct; caution under power imbalance; offer alternatives; DPIA before use | REGULATORY GUIDANCE | ICO guidance located; domestic-purposes exemption unverified |
| Canada / Quebec | Quebec IT Act ss. 44 and 45: express consent for biometric verification, Commission d'accès à l'information declaration, a database declared 60 days ahead, a non-biometric alternative; PIPEDA commercial activity; Office of the Privacy Commissioner biometrics guidance (2025) not read | STATUTORY REQUIREMENT (Quebec); UNRESOLVED (federal guidance) | Secondary |
| Australia | Privacy Act: biometric templates are sensitive information (consent, APP 3); exemptions for individuals' personal affairs and small businesses; reform status unverified | STATUTORY REQUIREMENT | Recalled; unverified |
| Brazil LGPD | Biometric data is sensitive (Art. 11, specific and highlighted consent); exclusion for natural persons' private, non-economic processing (Art. 4) | STATUTORY REQUIREMENT | Recalled; unverified |
| China PIPL | Biometrics are sensitive (Art. 28); separate consent (Art. 29); parental consent under 14 (Art. 31); personal or family affairs exclusion (Art. 72) | STATUTORY REQUIREMENT | Recalled; unverified |
| India DPDP Act 2023 | Personal or domestic purpose exclusion (s. 3(c)); 2025 Rules not reviewed | STATUTORY REQUIREMENT | Recalled; unverified |

**Applicability themes (UNRESOLVED LEGAL QUESTIONS for qualified review):**
- whether a household running BehavesWell is within household exemptions while HTBW LLC, as a software
  vendor, is not;
- whether HTBW LLC ever controls, possesses or processes biometric data (support, diagnostics, crash
  reports, cloud backup);
- domestic employees as data subjects under employer rules;
- guests and visitors (never enrolled; recognition never attempted);
- minors and representatives;
- remote identification versus verification for one-to-many speaker matching inside a home;
- cross-border backup destinations;
- retention and destruction deadlines;
- individual rights against a household.

**What this changes in the architecture:** nothing at Foundation level. The local-first, per-purpose,
unbundled, withdrawable, fail-closed design is consistent with the common elements: explicit consent,
purpose limitation, a non-biometric alternative, destruction on withdrawal, and no inference from
conduct. **Product recommendations:**
- keep an authenticated session (for example the Companion App) as the non-biometric alternative to
  Voice Identity (DL-146);
- keep household-facing language free of legal claims (section 12);
- do not distribute commercially without qualified legal review (GAP-47).

## 16. Cross-capability impact

| Capability | Impact | Responsibility moved? |
|---|---|---|
| Foundation (FR-02, FR-04, FR-08) | CA-1 rows; CA-2 trust restore; CA-3 envelope | No |
| Person Configuration (CAP-020 to CAP-025) | Identity page sections (section 11) | No |
| Device associations and BLE | Purpose-scoped authorizations; DL-113 unchanged | No |
| Identity (CAP-030 to CAP-032) | Eligibility filter wording (CA-5); enrollment sequence (CA-4) | No |
| Voice Evidence App | None at runtime; restore revalidation unchanged; GAP-45 | No |
| Explainability (CAP-090 to CAP-093) | Attribution fields and access classes into Contract E (CA-6, GAP-44, GAP-46) | No |
| Concierge | Presents consent interactions; no new authority | No |
| Operational Trust (CAP-040, CAP-041) | Historical access enforcement point; trust restore | No |
| Extended Intelligence (IF-11) | Core authorizes the Person and purpose before any request (section 8 of the architecture); access classes bind it | No |
| Backup and recovery | CA-2 | No |

## 17. DEC-24 impact

| Item | Class | Why |
|---|---|---|
| GAP-39 trust restore (CA-2) | FOUNDATIONAL CONTRACT REQUIRED NOW | It defines `htbw.trust` semantics (a generation marker and a revalidation state) that WP-13A builds. It sits inside DEC-05, which DEC-24 already requires |
| GAP-40 People boundary rows (CA-1) | FOUNDATIONAL CONTRACT REQUIRED NOW | Store placement of two People items; inside DEC-08 |
| GAP-38 Foundation envelope (CA-3) | FOUNDATIONAL CONTRACT REQUIRED NOW | Completes LA-2's obligation; inside DEC-09/LA-2. The per-action enumerations stay feature-level |
| Enrollment sequence (CA-4); eligibility wording (CA-5); Contract E fields (CA-6) | FEATURE-LEVEL DECISION BEFORE IMPLEMENTATION | #163, the Identity fusion work, WP-30B |
| GAP-41 to GAP-46, GAP-48 to GAP-50 | FEATURE-LEVEL DECISION BEFORE IMPLEMENTATION | Purpose-scoped records accommodate every alternative without a Store change |
| GAP-47 and section 15 | JURISDICTION-SPECIFIC LEGAL REVIEW | Never a DEC-24 blocker |
| Release 2.0 access by Extended Intelligence | FUTURE RELEASE RESEARCH | IF-11 already requires Core authorization |

**Smallest blocking set:** none added. The three Foundation items refine DEC-05, DEC-08 and LA-2, which
DEC-24 already depends on. CA-1 is already in the PROPOSED People boundary table, so the DEC-08
statement covers it. CA-2 and CA-3 can be approved with DEC-05 and DEC-09, or decided separately
before WP-13A and WP-30B.

## 18. Work-item mapping

| Item | Existing issue or work package | Action |
|---|---|---|
| DL-56 voice consent record; Person Setup page; five purposes; self-only enrollment consent | #225 | Comment: scope reconciliation (no scope change without Owner approval) |
| Enrollment sequence E-1 to E-9 | #163 | Comment: dependency on CA-4 |
| Attribution correction | #219 (OD-97) | Comment: section 7 constraints |
| People pages and Settings placement | #226 | Checkpoint |
| Store layer: trust generation and revalidation state | WP-13A | After CA-2 decision |
| People persistence | WP-20, WP-21 | After DEC-08 and CA-1 |
| Explainability Contract E | WP-30 (WP-30B) | CA-6, GAP-44, GAP-46 |
| Device identity-evidence authorizations (BLE, phone, watch) | None. #225 excludes them | **Proposed new issue**, created only on Owner direction: "Personal-device identity-evidence authorization (DL-56 purposes)" |

## 19. UI acceptance scenarios

Verification for every scenario: automated backend tests on the authorization path, then Owner runtime
validation on HA-DEV. None has run.

| # | Scenario | Entry point | Actor | Authorization | Backend enforcement | Outcome | Evidence | Failure |
|---|---|---|---|---|---|---|---|---|
| 1 | Self enrollment | People › Person › Identity › Voice Identity | The Person's own User | Consent granted; readiness | E-1 to E-9 | Ten recordings handed off; Voiceprint created by the App | Session and handoff records (CA-3) | Named blocker |
| 2 | Administrator enrolls another adult | Same page, other Person | Administrator | None for this Person | E-4 `person_mismatch` | Refused; control not offered | Refusal recorded | n/a |
| 3 | Missing association | Same | User without a Person | n/a | E-2 | Refused, "your account is not linked to a person" | Recorded | n/a |
| 4 | Ambiguous association | Same | User linked to two Persons (if Home Assistant allows it) | n/a | E-2 `association_ambiguous` | Refused | Recorded | n/a |
| 5 | Consent withdrawal | Voice Identity | The Person | Self | DL-56 withdrawal; Contract D | Evidence ineligible immediately; Voiceprint deleted, verified | Withdrawal event; Contract D result | `delete_failed`: stays ineligible, Repairs |
| 6 | Device without evidence authorization | Associated Devices | The Person | Association only | Eligibility filter | Device seen, never used for identity | None beyond the observation | n/a |
| 7 | Authorized BLE | Evidence Permissions | The Person | `identity_evidence` granted | Eligibility filter | BLE contributes to resolution | Assertion lists the category | n/a |
| 8 | Revoked BLE | Evidence Permissions | The Person | Withdrawn | Filter excludes before weighting | Resolution without BLE; history unchanged | Withdrawal event | n/a |
| 9 | Shared explanation | "Why did this happen?" on a dashboard | Any household member | Class A | Query boundary | Event explained without restricted detail | Disclosure record | n/a |
| 10 | Restricted personal history | Explainability history | Another member | Class C without a grant | Query boundary | Refused; existence not disclosed | Refusal recorded | n/a |
| 11 | Kiosk voice request | Shared kiosk with voice | Unresolved speaker | Class A only | Audience composition (DL-34) | Shared answer only | Recorded | Ambiguous speaker: class A |
| 12 | Restore after revocation | Native restore | Household | Restored record predates the withdrawal | Restore reconciliation (DL-188) | Known later revocation: inactive, re-applied through the ordinary lifecycle; unknown: restored with a review notice | Reconciliation record | Reference unavailable: paused for review (state H) |
| 13 | App unavailable | Voice Identity | The Person | Granted | Readiness gate | "Voice Evidence is unavailable" (named); no recording | None | n/a |
| 14 | Person deletion | Native Person deleted | Administrator | n/a | Contract D; erasure (OP-06) | Voiceprint deleted; trust records removed; floor retained | Deletion facts | `delete_failed`: Repairs |
| 15 | Attribution correction | Explainability record | The Person | Class B | #219 mechanics | A new correction event, linked; the original is unchanged | Correction record | n/a |

## 20. Exact contract amendments (proposed, not applied)

**CA-1 (DEC-08 People boundary; applied to the PROPOSED table in `foundation.json` as two rows):**

- *Personal device association (identity association)*: Household (Person partition); FR-04; writer:
  the Person, or an administrator with the Person's recorded consent. Says which Person a phone, watch,
  tablet or BLE tag belongs to. Confers no authority and contributes no identity evidence without a
  current authorization in `htbw.trust`. Recovered only with explicit household confirmation.
- *Identity-evidence authorization*: Trust; FR-08 (DL-56); writer: the Person (self). A proxy only
  through a DL-57 grant, which fails closed until grants exist. One record per Person, evidence source
  and purpose (enrollment, recording retention, presence, room context, identity evidence, historical
  attribution), each with its own history. Never bundled. Never recovered. Revalidated after a restore
  (CA-2).

**CA-2 (DEC-05; trust-restore contract): superseded by [authorization-restore-integrity.md](authorization-restore-integrity.md) (DL-188); kept as history.**

- TR-1. A native Home Assistant restore is not configuration recovery. It may return `htbw.trust` to an
  earlier state.
- TR-2. `htbw.trust` carries an opaque generation identifier per committed change (DL-104 version
  identity).
- TR-3. Core treats any of the following as a detected restore:
  - a supported Home Assistant restore signal (to be verified);
  - a Voice Evidence App report that a Voiceprint is absent or was deleted after the restored
    generation;
  - an Explainability App history that holds trust change events newer than the restored generation.
- TR-4. On a detected restore, every record for a sensitive purpose enters **restore-unconfirmed**. The
  sensitive purposes are the identity-evidence purposes, voice authorization, delegated access, General
  Questions authorization and historical access grants. The state fails closed for that purpose. It is
  a seventh household-facing state, distinct from withdrawn and from not given, and is never shown as
  either.
- TR-5. The subject reconfirms their own records; an administrator reconfirms household-level records.
  Declining is recorded as a withdrawal event. Revocations are never reconfirmed into grants by anyone
  other than the subject.
- TR-6. Non-sensitive configuration continues normally. A Voiceprint is never resurrected (identity
  contract restore sequence).
- TR-7. Where no signal and no witness exists, the restore cannot be detected. The Owner decides between
  accepting and disclosing that residual risk, and requiring re-confirmation of sensitive purposes after
  every Home Assistant restore that Core observes.

TR-4 touches DL-56's "consent never silently expires". It is a named, recorded integrity state, not an
expiry, but it needs explicit Owner approval.

**CA-3 (LA-2/RD-5; GAP-38 Foundation part):** before a sensitive action proceeds without the App, the
owner Store durably commits:

- ME-1: the action class and governing contract version;
- ME-2: the effective and recorded times;
- ME-3: the initiating mechanism and surface;
- ME-4: the authenticated User reference, or none;
- ME-5: the resolution outcome (an Identity Assertion reference with its band, or `unknown`,
  `ambiguous`, not required);
- ME-6: the subject Persons;
- ME-7: the purpose;
- ME-8: the authorization outcome, with its policy version and the consent or grant record version it
  relied on;
- ME-9: the result (proceeded, stopped or denied) and its reason;
- ME-10: a correlation identifier.

Fields live in their owner's Store:
- the assertion in `htbw.identity`;
- the authorization outcome and the consent or grant events in `htbw.trust` history;
- a disclosure in `htbw.communication`.

No biometric payload is ever included. The feature contracts enumerate which actions are sensitive and
any additional fields: enrollment (#163), evidence authorization (#225 and the proposed device issue),
historical access (WP-30B), IF-11 requests (DEC-10) and Contract D deletion.

**CA-4 (identity contract, Voice Evidence boundary, after I3):** enrollment authorization E-1 to E-9
(section 5). The User, the associated Person and the enrollment Person match by `person_id`. The session
is backend-bound and revalidated before every recording and at handoff.

**CA-5 (identity contract, evidence eligibility):** add "An identity association without a current
authorization for the assertion's purpose contributes no evidence; an available observation is never
eligible because it is available."

**CA-6 (Contract E, to be written in WP-30B):** the attribution fields of section 7 and the access class
of section 8 on every record. Comparison results are retained only as GAP-46 decides.

## 21. Remaining unknowns

- Restore signal: resolved (DL-188). No supported integration restore hook exists; detection uses the
  documented backup hooks.
- Connected Storage in backups: resolved (DL-188). The Supervisor excludes network-storage mounts from
  backups (GAP-45).
- Whether Home Assistant allows one User to be linked to two Persons (scenario 4; `linked_person_id`
  already refuses it).
- The full text of G.T. v. Samsung and of each statute marked unverified in section 15.
- Whether any HTBW LLC support or diagnostic path could transmit biometric-derived data (GAP-47).
