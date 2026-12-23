# Foundation Contract Conformance Evidence (WP-17)

> **Document status: Operational — Owner accepted (DL-226, 2026-12-23).** WP-17 (Issue #238)
> conformance evidence for CAP-013, requirements BW-REQ-0001 to BW-REQ-0044 and BW-REQ-2043, against the
> canonical [foundation-contract.md](../contracts/foundation-contract.md) and the Owner-approved Foundation
> architecture (DEC-24, DL-198). Authorized by the Owner on 2026-12-22 (DL-210). It creates no
> architecture authority and records no Owner decision; automated verification is not Owner acceptance.
> Index: [README.md](README.md). Version 0.1.0, 2026-12-22, at Core 0.3.3 (implementation commit
> `72d62e6`; no runtime code changed by WP-17).

---

## 1. Method

1. Every requirement's statement was read from
   [registers/requirements.json](registers/requirements.json) and its source section in the contract.
2. Each was matched against the implementation on `main` and the existing automated tests.
3. Where an implemented guarantee had no test that verifies it, a requirement-cited test was added to
   `tests/components/htbw/test_foundation_conformance.py`.
4. Existing tests whose assertions verify a requirement are linked in
   [registers/test-requirement-map.json](registers/test-requirement-map.json), each checked against the
   statement.
5. No test was weakened, and no runtime code, Store, HA-DEV or Production state was changed.

Verdicts:

| Verdict | Meaning |
|---|---|
| **CONFORMS** | The whole obligation applies to Core today, and automated tests verify it |
| **CONFORMS (implemented scope)** | The obligation covers object types some of which are not built; it holds, with tests, for every type that is built |
| **PARTIAL** | Part of the obligation is built and verified; the rest is not built yet (owner named) |
| **NOT IMPLEMENTED** | The object, relationship or record is not built; nothing in Core contradicts it (owner named) |
| **NOT YET APPLICABLE** | The obligation binds a consumer or object that does not exist yet; nothing in Core contradicts it |
| **GOVERNANCE** | A statement about the contract's own authority, evidenced by governance records |

No verdict is Owner acceptance. NOT IMPLEMENTED and NOT YET APPLICABLE are not conformance claims; they
name where the obligation will be verified.

## 2. Summary

| Verdict | Count | Requirements |
|---|---|---|
| CONFORMS | 11 | BW-REQ-0009, 0010, 0027, 0031, 0033, 0034, 0035, 0037, 0039, 0040, 0043 |
| CONFORMS (implemented scope) | 7 | BW-REQ-0002, 0030, 0036, 0038, 0041, 0042, 0044 |
| PARTIAL | 4 | BW-REQ-0001, 0003, 0004, 0025 |
| NOT IMPLEMENTED | 11 | BW-REQ-0005, 0006, 0007, 0008, 0014 to 0019, 0026 |
| NOT YET APPLICABLE | 11 | BW-REQ-0011, 0012, 0013, 0020 to 0024, 0028, 0029, 0032 |
| GOVERNANCE | 1 | BW-REQ-2043 |
| **Total** | **45** | |

**Conformance defects requiring runtime remediation: none found.** One terminology observation (C-1) and
one quality-record observation (C-2) are in section 4.

## 3. Requirement-level evidence

New tests are in `test_foundation_conformance.py` (marked *new*); other tests are existing and linked.

| Requirement | Statement (short) | Verdict | Evidence | Not covered / owner |
|---|---|---|---|---|
| BW-REQ-0001 | Object types: Homes, Physical Rooms, Rooms, Merged Rooms, Assets, People, Pets, Services, Relationships, Capabilities, Experiences, Facts | PARTIAL | Built: the household (one entry, `htbw.household`), Places (Physical Rooms with Room configuration), Merged Places, capability classes (`vocabulary.CAPABILITIES`), Room Interaction assignments | Assets (WP-50), People (WP-20, WP-21), Pets and Services (no package identified in this review), Relationships (WP-50, WP-21, WP-25), Experiences (WP-62), Facts (WP-40) |
| BW-REQ-0002 | Stable identity surviving restart, reconfiguration, platform upgrade | CONFORMS (implemented scope) | *new* `test_place_identity_survives_reconfiguration_area_rename_and_reload`, *new* `test_merged_place_identity_is_its_own_and_survives_reload`; `test_existing_stores_load_unchanged_on_restart`; `test_a_deleted_area_opens_a_case_and_reattach_moves_the_place`; `test_a_lost_place_is_detected_and_restored_with_its_identity`; Owner runtime: X-1 (DL-208) and IC-2 (DL-202) | A Home Assistant version upgrade is not exercised by automated tests (Store schema migration is, `test_existing_recovery_evidence_is_migrated_and_tracks_every_place`); other object types not built |
| BW-REQ-0003 | Participation, exposure and authority scoping | PARTIAL | Three-state participation (`ParticipationState`); `test_nonparticipating_records_are_not_returned` | Exposure (WP-60, Concierge) and authority (WP-24, Operational Trust) not built |
| BW-REQ-0004 | Deterministic vocabulary resolution | PARTIAL | Commissioning is deterministic: duplicate names refused, eligibility from native metadata only; `test_duplicate_group_names_are_rejected`, `test_vocabulary_persists_and_survives_reconfigure_and_reload` | Runtime resolution of an utterance (WP-60) not built |
| BW-REQ-0005 | Descriptive asset knowledge with provenance | NOT IMPLEMENTED | — | WP-50 (CAP-060, CAP-062) |
| BW-REQ-0006 | Relationships (caretaker-of, owner-of, serves-room, located-in, External-Resource Association) | NOT IMPLEMENTED | Merged Place membership is the only relationship held | WP-50; WP-21; WP-25 (CAP-022) |
| BW-REQ-0007 | Communication Category axis (seven values) | NOT IMPLEMENTED | — | WP-61 (CAP-081) |
| BW-REQ-0008 | Canonical non-life-safety acknowledgement record | NOT IMPLEMENTED | — | OD-85 residual; no package identified in this review |
| BW-REQ-0009 | Never guarantees a described object exists physically | CONFORMS | A Place whose Area is deleted is kept and reported, not asserted present: `test_room_whose_area_was_removed_is_kept_and_reported` | — |
| BW-REQ-0010 | Never guarantees a capability is available | CONFORMS | Existence-only resolution: `test_unavailable_state_is_not_treated_as_missing`, `test_transient_offline_entity_creates_no_issue` | — |
| BW-REQ-0011 | Never guarantees a condition is met | NOT YET APPLICABLE | Core holds no conditions | WP-40 (Truth) |
| BW-REQ-0012 | Never guarantees a person is present | NOT YET APPLICABLE | No Person objects | WP-20, WP-40 |
| BW-REQ-0013 | Never guarantees an obligation is satisfied | NOT YET APPLICABLE | No obligations | WP-53 (Stewardship) |
| BW-REQ-0014 to BW-REQ-0019 | Declared location (located-in) versus current location | NOT IMPLEMENTED | No located-in relationship | WP-50; WP-40 for the Location Fact |
| BW-REQ-0020 to BW-REQ-0024 | What Stewardship, Identity, Truth, Continuity and Operational Trust may rely on | NOT YET APPLICABLE | Consumers not built; Foundation identity and Room definitions they would read are verified under BW-REQ-0002 | WP-53, WP-21 and WP-23, WP-40, WP-62, WP-24 |
| BW-REQ-0025 | Concierge may rely on Room Context, resolved vocabulary, exposed capability sets | PARTIAL | Retrieval seam `get_room_interaction_assignments` and `get_room_assignments` (`test_get_room_assignments_returns_every_configured_function`) | Resolved vocabulary and exposed sets (WP-60) |
| BW-REQ-0026 | Consent record as a Person attribute | NOT IMPLEMENTED | — | WP-21 (CAP-021) |
| BW-REQ-0027 | Existence does not imply participation | CONFORMS | An Area's entities are never selected without an assignment: `test_no_fallback_discovery_for_unrelated_entities_in_same_area`; an Area without a Room has none: `test_every_native_area_is_discovered_with_its_room_status` | — |
| BW-REQ-0028 | Participation does not imply exposure | NOT YET APPLICABLE | Exposure not built | WP-60 |
| BW-REQ-0029 | Exposure does not imply authority | NOT YET APPLICABLE | Exposure and authority not built | WP-60, WP-24 |
| BW-REQ-0030 | A native Device, Entity, Area or person is not the same object as an HTBW Asset, Room or Person | CONFORMS (implemented scope) | Place and Merged Place identities are Core's own: *new* tests (BW-REQ-0002); an Area recreated under another identity is never adopted: `test_an_area_recreated_under_another_identity_is_never_adopted` | Asset and Person (WP-50, WP-20) |
| BW-REQ-0031 | A vocabulary term never renames an authoritative name | CONFORMS | *new* `test_a_vocabulary_name_never_renames_the_native_entity` | — |
| BW-REQ-0032 | An absent relationship is not proof of none | NOT YET APPLICABLE | No relationships held | WP-50, WP-21 |
| BW-REQ-0033 | Foundation cannot confirm current state | CONFORMS | As BW-REQ-0010 | — |
| BW-REQ-0034 | `defined` | CONFORMS | `test_every_native_area_is_discovered_with_its_room_status` | — |
| BW-REQ-0035 | `undefined` | CONFORMS | `not_found` for an unknown Place or Merged Place: `test_unknown_area_is_not_found`, `test_unknown_merged_place_is_not_found` | — |
| BW-REQ-0036 | `unknown` (a property not recorded) | CONFORMS (implemented scope) | *new* `test_an_area_with_no_floor_reports_no_floor_rather_than_a_default` | An asset with no known location (WP-50) |
| BW-REQ-0037 | `unresolved_anchor` | CONFORMS | Reported as `missing` (assignment reference), `stale` (Place whose Area is gone) and `area_missing` (recovery): `test_missing_when_reference_no_longer_exists`, `test_room_whose_area_was_removed_is_kept_and_reported`. See C-1 | — |
| BW-REQ-0038 | `unknown` never rendered as a default | CONFORMS (implemented scope) | *new* `test_an_area_with_no_floor_reports_no_floor_rather_than_a_default` | Other properties as their objects are built |
| BW-REQ-0039 | A backing object disappears: report, retain the HTBW object and knowledge | CONFORMS | `test_room_whose_area_was_removed_is_kept_and_reported`, `test_a_deleted_area_opens_a_case_and_reattach_moves_the_place`, `test_missing_reference_creates_a_standing_repairs_issue`, `test_missing_when_reference_no_longer_exists`; Owner accepted at IC-2 (BW-REQ-2078, DL-202) | — |
| BW-REQ-0040 | Connected storage unreachable: unavailable, never absent | CONFORMS | `unavailable` is distinct from `not_configured`: `test_check_root_sync_reports_unavailable_when_base_missing`, `test_not_configured_is_quiet` | — |
| BW-REQ-0041 | Configuration incomplete: report the gap, never infer | CONFORMS (implemented scope) | An unassigned function is reported empty, never guessed or filled from the Area: `test_not_configured_returns_honest_result`, `test_no_fallback_discovery_for_unrelated_entities_in_same_area` | Other object types |
| BW-REQ-0042 | Definitions collide: surface, never auto-merge | CONFORMS (implemented scope) | Refused with a reason, never merged: `test_duplicate_group_names_are_rejected`, `test_room_create_refuses_an_area_that_is_already_a_room`, `test_exclusive_membership_and_no_nested_merges`, `test_a_residual_store_from_an_earlier_installation_is_never_adopted`, `test_an_area_recreated_under_another_identity_is_never_adopted` | Other object types |
| BW-REQ-0043 | Definitions cannot be loaded: fail closed | CONFORMS | `test_a_lost_household_store_is_never_a_fresh_install`, `test_unreadable_trust_leaves_the_entry_running_and_fails_closed`, `test_unloaded_entries_contribute_no_assignments`; Owner accepted at X-1 (DL-208) | — |
| BW-REQ-0044 | Never expose biometric internals; references, not payloads | CONFORMS (implemented scope) | Voiceprint existence only, no biometric stored by Core: `test_available_app_synchronizes_existence_without_storing_biometrics`; Person identifiers redacted in diagnostics: `test_diagnostics_report_contract_summary_with_person_ids_redacted` | Voice enrollment (WP-22) |
| BW-REQ-2043 | The platform contracts incorporate the approved decisions; approval is not runtime acceptance | GOVERNANCE | DL-191 to DL-196, DL-190, DL-198; every runtime acceptance is a separate record (DL-200, DL-202, DL-204, DL-208) | — |

## 4. Observations (not defects requiring remediation)

- **C-1 Terminology.** The contract names the state `unresolved_anchor`; Core reports the same
  condition as `missing` (Room Interaction reference), `stale` (a Place whose Area is gone, Places
  workspace) and `area_missing` (recovery evidence and Repairs). The behaviour conforms (BW-REQ-0037,
  BW-REQ-0039); the names differ. No change is made; whether the household-facing and diagnostic names
  should converge on the contract term is an Owner question, not a WP-17 remediation.
- **C-2 Gold record (outside CAP-013).** `docs/governance/home-assistant-quality.md` still records
  `reconfiguration-flow` as PASS on the Room subentry `async_step_reconfigure`, which WP-13 removed
  (DEC-16, DL-201). The record itself says to re-assess the rule before claiming Gold; no Gold claim is
  made. Its resolution is DEC-07 (WP-14); see
  [slice-2-decision-preparation.md](slice-2-decision-preparation.md), section 4.

## 5. Owner acceptance

WP-17's definition of done is "Owner accepts the conformance evidence". This document is that evidence;
it is not accepted until the Owner says so. Acceptance of the evidence would not make NOT IMPLEMENTED or
NOT YET APPLICABLE requirements accepted: they stay with the packages named above.

**Accepted 2026-12-23 (DL-226).** "The Owner accepts the existing WP-17 conformance evidence
deliverable." "This acceptance applies to the documented WP-17 evidence and its defined scope." Accepted
at requirement level: the eleven CONFORMS requirements and BW-REQ-2043 (GOVERNANCE). CONFORMS
(implemented scope), PARTIAL, NOT IMPLEMENTED and NOT YET APPLICABLE requirements stay with the
packages named above. WP-17 is COMPLETED and Issue #238 is closed.
