# Slice 2 Decision Preparation: DEC-07, DEC-13, DEC-15

> **Document status: Operational — PROPOSED, not Owner-approved.** Owner decision packages for the
> Release 1.0 critical-path decisions DEC-07, DEC-13 and DEC-15, prepared as the Owner directed on
> 2026-12-22 ("Prepare a concise Owner decision package for DEC-07, DEC-13 and DEC-15." "Keep P-06
> and P-07 separate unless an authoritative dependency requires otherwise." "Do not approve these
> decisions on the Owner's behalf."). It approves nothing, records no Owner decision and creates no
> architecture authority. The registered packages are in [owner-decision-package.md](owner-decision-package.md)
> and [registers/owner-decisions.json](registers/owner-decisions.json); the
> [decision ledger](../governance/decision-ledger.md) prevails. Index: [README.md](README.md).
> Version 0.2.0, 2026-12-22 (restructured into items A to I per decision after WP-18 was accepted, DL-213;
> DEC-07 facts updated for the Integration Settings menu; DEC-13 grounded in DL-169 §7 and §8; the
> P-07 dependency on 59.1 identified); 0.1.0, 2026-12-22 (first preparation, DL-210).

---

## 1. Where the three decisions sit

WP-15 (formal Slice 2 review and Owner Slice 2 acceptance) needs WP-10, WP-11, WP-12, WP-13 and WP-14.
WP-13 is complete (DL-209). WP-10 (Owner runtime procedures) is in progress. The other three are each
blocked by one open decision:

| Package | Blocked by | Prerequisites | Deliverables (register) | Definition of done |
|---|---|---|---|---|
| WP-11 Narrow-screen navigation fix | DEC-15 | none | Frontend fix; Node tests at 320, 360 and 600 px | Owner confirms on HA-DEV |
| WP-12 Environmental authority decisions and implementation | DEC-13 | WP-13 (complete) | `environment.py` and commissioning changes per DEC-13; `test_room_environment.py` extension | Owner runtime acceptance |
| WP-14 Gold reconfiguration-flow evidence | DEC-07 | WP-13 (complete) | Exemption record or reconfigure step per DEC-07; config flow tests | Quality assessment row updated |

The critical chain recorded in the baseline is WP-12 → WP-15 → WP-20 (People) → WP-21 → WP-23 → WP-24 →
WP-83 → WP-80.

Deciding a DEC unblocks the decision for its package, not the implementation. Each package still
needs its own Owner implementation authorization, as WP-13A, WP-13, WP-17 and WP-18 did. That
authorization may be given in the same statement as the decision.

---

## 2. DEC-15: narrow-screen navigation (WP-11)

**A. Decision statement.** Authorize the bounded narrow-screen navigation fix of consolidation review
§190, or accept the overflow as a known limitation.

**B. Existing Owner directions.**
- DL-172 §1: Home Assistant's official Design System is the UI authority.
- The accepted application shell (application experience ledger note, 2026-12-08; UX/IA §18–§26) is
  preserved.
- GAP-21 classifies the overflow as a defect against Slice 2 gate F (CAP-110).
- No Owner direction has yet chosen between the two options.

**C. Current implementation.**
- `htbw-panel.js` renders the primary navigation: Home, People, Places, Assets, Review &
  Readiness, Settings, Help and About.
- A compact menu (`nav.primary.compact`) is chosen by Home Assistant's `narrow` flag only.
- The overflow was observed in a harness with a scripted `narrow` (review §94.2). Whether it still
  reproduces on HA-DEV is not known; establishing that is step 1 of the fix.
- WP-18 changed no frontend file.

**D. Options.**
1. **Authorize the bounded fix**, in five steps:
   1. reproduce at 320, 360 and 600 px, with `narrow` both true and false;
   2. identify the overflowing element (the tab list, `nav.perspectives` or the header);
   3. correct only that element;
   4. add narrow-width tests;
   5. the Owner verifies in a phone-width window.

   There is no new navigation model.
2. **Accept the overflow as a known limitation.** Nothing is built, and WP-11 needs a recorded
   disposition before WP-15 can treat it as done.

**E. Recommendation.** Option 1. It is the registered recommendation, is the smallest of the three
decisions, and WP-11 has no prerequisites, so it can start as soon as it is authorized.

**F. Requirement and contract impact.**
- No requirement ID states the 320 px obligation today. It lives in review §190 and GAP-21, under
  BW-REQ-1895 (Standard A: the Home Assistant native UI; feature-level Owner accepted).
- Option 1 adds one requirement for the obligation, through a dated note in
  [../patterns/ui-patterns.md](../patterns/ui-patterns.md) or the application shell contract text,
  minted by `inventory`. No contract changes meaning.
- Option 2 records the limitation against GAP-21 and adds no requirement.

**G. Work-package dependencies.** WP-11 (track T1, no prerequisites) → WP-15. It is independent of DEC-07
and DEC-13.

**H. Implementation consequences.**
- **Option 1:** a frontend-only change in `htbw-panel.js` and/or `views.js`, with Node tests (which run in
  CI; Node is not installed on the Windows host). Deployment to HA-DEV goes through `deploy-to-ha.ps1`,
  followed by your phone-width check. There is no Store, backend or Production impact.
- **Option 2:** nothing is built, and GAP-21 stays open as an accepted limitation.

**I. Exact approval wording.**
- Option 1: "I approve DEC-15 option 1: the bounded narrow-screen navigation fix of review §190. I
  authorize WP-11 implementation and HA-DEV deployment within that scope."
- Option 2: "I decide DEC-15 option 2: the narrow-screen overflow is accepted as a known limitation for
  Release 1.0. WP-11 closes with no implementation."

---

## 3. DEC-13: environmental authority (WP-12)

**A. Decision statement.** "Decide each review item 59.1–59.5" (owner-decisions.json). The scope
question is whether P-06 and P-07 belong to DEC-13.

**B. Existing Owner directions.**
- **DL-62:** one Primary Authority per directly measured Environmental Purpose. It is never averaged.
  Room Configuration selects it, identically for a Physical Room and a Merged Room.
- **DL-157:** where a native Area `temperature_entity_id` or `humidity_entity_id` fits, it is the
  Physical Room's Primary Authority, with no competing preferred-source setting.
- **DL-169 §7:** "Environmental Primary Authority approved." One Primary Authority per signal.
  Asset Intelligence's single source per signal is the *proposed* Primary Authority, "subject to the
  household's adoption". Nothing is averaged.
- **DL-169 §8:** "Mold semantics approved in principle." The air-Q Mold-Free Index (higher means lower
  risk) and Asset Intelligence's mold risk (an unvalidated heuristic) are distinct measurements.
  No high-severity alert or autonomous decision derives from the heuristic. It "is not silently
  removed" and "needs replacement or validation".
- **DL-168 and DL-171:** context for the review sections.

The principle of 59.1 and 59.2 is therefore already approved. What remains is how the choice is stored
and where the household makes it.

**C. Current implementation (main).**
- `environment.py` projects Room Environment. Where several sources are commissioned for a purpose,
  one is used and several are listed, and none is chosen.
- A Physical Place's Temperature and Humidity use the native Area settings.
- A Merged Place's environment is derived (`merged_environment`), with `can_change` false.
- No Primary Authority record or schema exists in `htbw.household`, and the room configuration
  contract defines none.
- `vocabulary.py` makes the air-Q mold index commissionable as a provider-qualified Provider-Derived
  Environmental Indicator. It is never relabelled as a risk score.
- The Room Interaction card offers neither function-name editing nor *Remove default*. The stored
  names and the backend removal path are kept.
- The Room subentry flows, including Reconfigure Room, were removed by WP-13 (DEC-16, DL-201).

**D. Options, per item.**

| Item | Unresolved choice | Options |
|---|---|---|
| 59.1 Primary Authority for the other Environmental Purposes | Whether the household's choice is stored, and so needs a Primary Authority record | (a) **Stored record**: a Primary Authority record per Place and purpose in `htbw.household`, chosen in Places; Asset Intelligence's single source offered only as a proposal (DL-169 §7). This needs a room configuration contract amendment for the schema. (b) **No record in Release 1.0**: keep "one used, several listed, none chosen"; DL-62 stays unimplemented for those purposes |
| 59.2 A Merged Place's Temperature and Humidity | Whether a Merged Place selects one constituent source, and how that is stored | (a) The Merged Place selects one constituent source (the model's *Merged Room environmental candidates*), stored in the same record as 59.1(a). (b) No choice is recorded (the current behaviour). 59.2(a) depends on 59.1(a) |
| 59.3 Mold | Which mold representation is selectable | (a) Only the provider index, as a Provider-Derived Environmental Indicator (the current behaviour). (b) Also the Asset Intelligence heuristic, selectable but marked unsupported. Under DL-169 §8, either way the heuristic is never silently removed and never drives an alert |
| 59.4 Function names and default removal | Where, if anywhere, the household edits function names and removes a default | (a) A named surface: the Room Interaction card or the Place edit dialog. (b) No surface in Release 1.0: the stored names and backend path stay, unused |
| 59.5 Reconfigure Room as a second assignment path | Whether the item is closed | Confirm it is closed: WP-13 removed the path (DL-201). This is an observation, with no live alternative |

**P-06 and P-07, checked against the authoritative texts.**
- **P-06** (solar geometry, thresholds and native exposure entities; review §31 and §44) does not use
  environmental authority.
- **P-07** (environmental lighting baseline; review §32 and §45) lists "The Place's illuminance
  Primary Authority" as a required sensor. It therefore depends on the outcome of 59.1 for
  illuminance. The dependency runs one way: DEC-13 does not need P-07 decided.
- Neither requires the two to be merged, so both stay separate, as directed. P-07's own decision
  would then follow 59.1.

**E. Recommendation.** One choice per item, so each can be stated on its own:
- **59.1(a):** it implements the already-approved DL-62 and DL-169 §7.
- **59.2(a):** DL-62 requires the same rule for Merged Rooms. It shares 59.1's record at no extra
  schema cost.
- **59.3(a)**, keeping the heuristic visible but not selectable until it is validated (DL-169 §8).
- **59.4(b):** defer to Release 2.0 or a later decision. There is no requirement driving it, and it
  keeps WP-12 small.
- **59.5:** confirm it is closed.
- **P-06 and P-07:** keep them separate, with P-07 sequenced after WP-12.

If you prefer the smallest WP-12, 59.1(b) and 59.2(b) leave WP-12 as 59.3 and 59.4 plus recording.
That would leave DL-62 unimplemented for the other purposes in Release 1.0, which is a governed
deviation you would have to state.

**F. Requirement and contract impact.**
- **Governing requirements:**
  - Room Configuration declares each purpose's Primary Authority: BW-REQ-0124, BW-REQ-0296.
  - Primary Authority is the deterministic ordinary path: BW-REQ-0299, BW-REQ-1243.
  - The four non-collapsible candidate states: BW-REQ-1230.
  - Only the selected Primary Authority is passed on: BW-REQ-1245.
  - Unavailability is never silently switched: BW-REQ-0311.
  - Indicators may be Primary Authorities: BW-REQ-0300.
  - Native Area seeding: BW-REQ-1231.
  - Mold semantics: BW-REQ-1882.
  - The purpose set: BW-REQ-1229.
  - Removing a default: BW-REQ-0083.

  All are in CAP-008, CAP-050, CAP-005 or CAP-007, and none is accepted.
- **59.1(a) and 59.2(a):**
  - the room configuration contract gains the record's schema (new BW-REQ IDs);
  - the foundation contract's configuration placement and recovery evidence rules (CR, P-09) cover
    the new record.
- **59.3(a), 59.4(b) and 59.5:** no contract change; BW-REQ-0083's surface is recorded as deferred under
  59.4(b).

**G. Work-package dependencies.**
- WP-12 needs DEC-13 and WP-13 (complete).
- WP-12 → WP-15 → WP-20 People and the rest of the critical chain.
- The P-07 work (unscheduled) would follow WP-12.

**H. Implementation consequences.**
- **With 59.1(a) and 59.2(a):**
  - `household.py` gains a versioned record;
  - `environment.py` uses the chosen source, which is unknown when unavailable and never switched
    (DL-59);
  - Places gains a selector;
  - recovery evidence, diagnostics and tests are extended.

  This is the largest of the three packages and changes persistence, so the HA-DEV runtime retest
  includes restart and recovery.
- **With (b) for both:** WP-12 is small, but DL-62 stays unmet for the other purposes.

**I. Exact approval wording** (choose per item; the text in angle brackets is your choice):
"I decide DEC-13 as follows. 59.1: <(a) a stored Primary Authority record per Place and Environmental
Purpose | (b) no record in Release 1.0>. 59.2: <(a) a Merged Place selects one constituent source,
stored in the same record | (b) no choice recorded>. 59.3: <(a) provider index only; the Asset
Intelligence heuristic stays visible and is not selectable | (b) both selectable, the heuristic marked
unsupported>. 59.4: <(a) editable in [surface] | (b) no surface in Release 1.0>. 59.5: closed by DL-201.
P-06 and P-07 stay separate from DEC-13. I authorize WP-12 implementation and HA-DEV deployment within
this scope." (Leave out the last sentence to decide without authorizing implementation.)

---

## 4. DEC-07: Gold `reconfiguration-flow` evidence (WP-14)

**A. Decision statement.** "Approve the exemption or require the flow" (owner-decisions.json) for the
Gold Quality Scale rule `reconfiguration-flow`. Its dependency, DEC-03, is approved (DL-191).

**B. Existing Owner directions.**
- DL-155: Gold is the minimum release gate and Platinum the north star.
- Distribution and quality standard §6.1: claims need evidence against the official rules.
- DEC-24 (DL-198, the approved Foundation architecture) names "Household `async_step_reconfigure`
  (NF-5)" as the planned evidence, with the rule "PASS, AT RISK".
- DL-211 and DL-213 accepted Integration Settings as a native options-flow menu.

**C. Current implementation.**
- **Setup:** the config flow (`async_step_user`, and `async_step_hassio_confirm` from Supervisor
  Discovery) asks only for the DL-145 retention choice. At setup Core moves it into `htbw.household`
  (DL-203, DL-204).
- **Entry data:** only the discovery-reconciled Voice Evidence connection.
- **Integration Settings** (Core 0.4.1, a menu):
  - Connected Storage holds the path;
  - Voice Evidence holds the retention choice and Voice Identity enablement.

  So every value entered at setup is changeable without removing the entry.
- [home-assistant-quality.md](../governance/home-assistant-quality.md) still shows
  `reconfiguration-flow` as PASS, citing the Room subentry `async_step_reconfigure`. WP-13 removed it
  (observation C-2 in [foundation-conformance-evidence.md](foundation-conformance-evidence.md)).
  The row warns that the rule must be re-assessed, and no Gold claim is made.

**D. Options.**
1. **Exemption** (review option (a)): every user-entered setup value is changeable through Integration
   Settings, and connection data is reconciled by discovery.
   - The rule's exemption wording ("Integrations without settings in their config flow", to be
     re-checked against the official rule text at implementation) is not an exact fit, because setup
     asks one question.
   - The NF-5 reconfigure-step line of the approved architecture would be superseded for this rule.
     That is a narrow amendment you would state.
2. **Household `async_step_reconfigure`** (review option (b), conservative): a reconfigure step that
   changes the retention choice. This matches NF-5, but it duplicates the Voice Evidence section.

**E. Recommendation.** Option 1, which is the registered recommendation, with the exemption evidenced
against the official rule text at implementation.

The Integration Settings structure accepted in DL-213 strengthens it: a second editing surface would
cut against "Preserve the approved Integration Settings structure". If the official text turns out not
to allow the exemption, WP-14 stops and returns to you rather than switching to option 2 on its own.

**F. Requirement and contract impact.**
- **Governing requirement:** BW-REQ-1970 ("Integration Quality Scale rule 'reconfiguration-flow'
  (Gold) is satisfied or validly exempt, with evidence against the official rule.", CAP-140; not
  accepted). Either option satisfies it.
- **Option 1:** amends the `reconfiguration-flow` row of the Quality Scale table and the NF-5
  Quality Scale note in [foundation-architecture.md](foundation-architecture.md), and the quality row. No
  contract change.
- **Option 2:** adds requirements for the reconfigure step (minted from its contract text) and leaves
  the architecture line as written.

**G. Work-package dependencies.**
- WP-14 needs DEC-07 and WP-13 (complete).
- WP-14 → WP-15, and → WP-70 (Gold evidence completion, gate G-C).
- Nothing else in WP-15 depends on which option is chosen.

**H. Implementation consequences.**
- **Option 1:** governance and evidence only: the quality row, the architecture amendment, and tests
  cited as evidence. No runtime change and no deployment.
- **Option 2:**
  - a `config_flow.py` reconfigure step with `strings.json` text and config flow tests;
  - a Core version bump;
  - HA-DEV deployment and an Owner check of the native "Reconfigure" entry action.
- Until DEC-07 is decided, the quality row stays as it is and Gold is not claimed.

**I. Exact approval wording.**
- Option 1: "I approve DEC-07 option 1: `reconfiguration-flow` is evidenced as exempt, because every
  user-entered setup value is changeable through Integration Settings and connection data is
  reconciled by discovery. The NF-5 household reconfigure-step line is superseded for this rule. I
  authorize WP-14 within this scope."
- Option 2: "I decide DEC-07 option 2: add a household reconfigure step (NF-5). I authorize WP-14
  implementation and HA-DEV deployment within this scope."

---

## 5. Order and size

| Order | Decision | Size | Why |
|---|---|---|---|
| 1 | DEC-13 | Largest: five items, with P-06 and P-07 kept separate | On the critical chain to People and Trust |
| 2 | DEC-15 | Smallest: a yes or no on an already-scoped fix | WP-11 has no prerequisites |
| 3 | DEC-07 | A choice between two recorded options | No runtime change under option 1 |

Deciding all three leaves WP-15 waiting only on WP-10 and on the implementation and acceptance of WP-11,
WP-12 and WP-14.
