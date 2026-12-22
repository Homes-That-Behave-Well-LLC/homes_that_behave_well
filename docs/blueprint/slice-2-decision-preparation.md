# Slice 2 Decision Preparation: DEC-07, DEC-13, DEC-15

> **Document status: Operational — PROPOSED, not Owner-approved.** Decision-ready packages for the
> Release 1.0 critical-path decisions DEC-07, DEC-13 and DEC-15. This version was prepared under the
> Owner directive of 2026-12-22, "ENGINEERING - BOUNDED ARCHITECTURE AND COMPLIANCE DECISION
> PREPARATION": "Resolve the exact remaining evidence and Owner-choice questions for DEC-07, DEC-13 and
> DEC-15." "Prepare final decision-ready approval statements." "Do not present a recommendation as an
> approved decision." It approves nothing, records no Owner decision and creates no architecture
> authority. The registered packages are in [owner-decision-package.md](owner-decision-package.md) and
> [registers/owner-decisions.json](registers/owner-decisions.json); the
> [decision ledger](../governance/decision-ledger.md) prevails. Index: [README.md](README.md).
> Version history:
> - 0.3.0, 2026-12-22:
>   - DEC-07 is verified against the official rule text.
>   - DEC-13's options are detailed one by one, and the 59.3 framing is corrected: review §43.3 items 1
>     and 2 are complementary, not alternatives.
>   - 59.5 is traced to DL-191 rather than DL-201.
>   - DEC-15 gains a static analysis of the overflow and its bounded correction.
> - 0.2.0, 2026-12-22 (DL-213): items A to I per decision.
> - 0.1.0, 2026-12-22 (DL-210): the first preparation.

---

## 1. Summary

| Decision | Owner direction already given (2026-12-22) | Remaining Owner choice | Recommendation |
|---|---|---|---|
| DEC-07 | "Follow the official Home Assistant Gold reconfiguration requirement. Do not assume an exemption exists." | Record `reconfiguration-flow` as exempt with a stated reason, or build a reconfigure step | Exempt with reason (outcome C); NF-5 kept for future user-entered connection data |
| DEC-13 | "Preserve the approved principle of one Primary Authority per environmental signal." | 59.1 to 59.4: storage, surface and representation; confirm 59.5 | 59.1(a), 59.2(a), 59.3(a), 59.4(b); 59.5 closed by DL-191 with a text correction |
| DEC-15 | "Prefer a bounded narrow-screen fix over accepting known UI overflow." | Authorize the bounded correction | Authorize it, with its five steps and the acceptance criteria in §4 |

None of the three is approved. Each work package still needs its own implementation authorization,
which may be given in the same statement.

---

## 2. DEC-07: Home Assistant `reconfiguration-flow` (WP-14)

### 2.1 Official rule (read 2026-12-22)

Sources: the Home Assistant contributor documentation pages *reconfiguration-flow*, *Reauthentication
and reconfiguration* and *Integration quality scale*. The developers.home-assistant.io addresses now
redirect to contributors.home-assistant.io.

- **Tier:** "This is a Gold rule. In `quality_scale.yaml`, it is called `reconfiguration-flow`."
- **Requirement:**
  - "The [config flow] has a [reconfigure step]: `async_step_reconfigure`."
  - "It lets users change the settings the integration needs to work, like the host of a device", "from
    the menu of the integration entry, without removing it and setting it up again."
  - "Optional settings belong in an [options flow]."
- **Reconfigure versus options:**
  - "Add an [`async_step_reconfigure`] to let users change setup data of an entry, like the host."
  - "Neither is for options."
  - "Optional settings that adjust how the integration behaves belong in an [options flow]."
  - "Because the integration cannot do without these settings, they cannot move to an [options flow]."
- **Exceptions, verbatim:**
  1. "Integrations without settings in their config flow are exempt from this rule."
  2. "Integrations where the only settings are credentials, which the reauthentication flow handles, are
     exempt from this rule."
  3. "Integrations where every change would need a new [config entry] are exempt from this rule."
- **Exemption recording:** "It lists every rule and its status: `done`, `todo`, or `exempt` with a
  reason."
- **Native pattern:** an `async_step_reconfigure` form whose step identifier is `reconfigure`.
  - `_get_reconfigure_entry()` returns the entry.
  - `async_set_unique_id()` followed by `_abort_if_unique_id_mismatch()` keeps the change on the same
    device or account.
  - `async_update_reload_and_abort(entry, data_updates=...)` updates the entry's **data**, reloads the
    entry and ends the flow with `reconfigure_successful`.
  - hassfest requires `async_step_reconfigure` when the rule is marked `done`.
  - Home Assistant shows **Reconfigure** in the entry's menu as soon as the step exists.

### 2.2 Verified facts (main at `d054b75`)

- **Setup:** `async_step_user` and `async_step_hassio_confirm` ask exactly one question, the DL-145
  retention choice ("Retain Enrollment Recordings").
  - DL-145 makes it an explicit household policy chosen "during initial Integration configuration,
    before any enrollment".
  - The flow writes it to the entry's options, and setup moves it into `htbw.household` (PE-03,
    DL-203/DL-204).
  - Integration Settings → Voice Evidence changes it (DL-211, DL-213).
  - Evidence: `test_user_flow_creates_household_with_explicit_retention_choice` and
    `test_household_options_change_retention_only`.
- **Entry data:** it holds no value the household typed.
  - Its content is the Voice Evidence connection from Supervisor Discovery (host, port and secret),
    which repeated discovery reconciles without a flow
    (`test_repeated_discovery_reconciles_the_one_household_entry`).
  - It also holds the Store initialization markers, which are internal.
- **Integration Settings options:** the Connected Storage path, which is optional (Core runs without
  it).
- **No reconfigure step exists.** The Room subentry `async_step_reconfigure`, which
  [home-assistant-quality.md](../governance/home-assistant-quality.md) still cites as PASS evidence, was
  removed by WP-13. That row is stale, and no Gold claim is made.
- **No `quality_scale.yaml`:** HTBW is not a Home Assistant Core integration. Its Gold record is
  home-assistant-quality.md, which marks each rule PASS or EXEMPT (with a reason), among other statuses.
- **What NF-5 planned:** [foundation-architecture.md](foundation-architecture.md) (the household config
  entry row and the Quality Scale table, DEC-24) plans a household reconfigure step for
  *provider-connection settings* in entry data, naming "later IF-11 pairing". IF-11 is the Release 2.0
  Extended Intelligence appliance interface, so NF-5 has a real future target: an appliance address the
  household enters.

### 2.3 Assessment

| Question | Finding |
|---|---|
| Does the rule require a reconfigure step for this integration now? | Not on its own terms. A reconfigure step changes "setup data of an entry" that "the integration cannot do without". BehavesWell Core's entry data holds no household-entered setting; its connection data comes from discovery and is reconciled by discovery |
| Do Integration Settings satisfy the rule (outcome A)? | **No.** The rule is a reconfigure step, and "Neither is for options". hassfest checks for `async_step_reconfigure` when the rule is `done`. An options flow is never evidence for `done` |
| Is an exemption formally supported (outcome C)? | Yes, the mechanism exists ("`exempt` with a reason"), and exception 1 is the applicable one. **Its fit depends on one reading:** the single setup question, the DL-145 retention choice, is an optional behaviour setting that Home Assistant itself says "belong[s] in an [options flow]", and it is held in the options flow and `htbw.household`, not a setting "in the config flow" that the integration needs to work. A reviewer reading exception 1 literally could count the setup-time question as a setting. This residual interpretation is stated, not hidden |
| Would a reconfigure step be correct here (outcome B)? | Only if it had setup data to change. The only household-entered value is the retention choice, so a step changing it would use reconfigure for an option ("Neither is for options"). It would also give a Household Setting a second editing surface, against PE-03 (DL-203: the options flow stays their surface) and DL-213 ("Preserve the approved Integration Settings structure") |
| Genuine Native-First deviation? | None. Asking the policy at setup and storing it in options and then a Store are supported mechanisms (DEC-03 recorded Store placement as a Native-First assessment, not a DL-175 deviation) |
| Does NF-5 need amendment? | Its Quality Scale line ("reconfiguration-flow by a household reconfigure step (NF-5)") does not match outcome C and needs a narrow amendment: the rule is exempt while the entry holds no household-entered setup data, and the NF-5 step is added when such data first exists (at the latest with IF-11). The household config entry row stays as written. Nothing is superseded for convenience; the change follows the official rule's own scope |

### 2.4 Outcomes

| | A. Integration Settings satisfy the rule | B. Bounded native reconfigure step | C. Documented exemption (exception 1) |
|---|---|---|---|
| Authoritative evidence | Contradicted: "Neither is for options"; hassfest requires the step for `done` | Rule example pattern (§2.1) | Exception 1 verbatim; "`exempt` with a reason"; facts in §2.2 |
| Contract consequence | — | None to contracts; foundation-architecture NF-5 as written | Amend the `reconfiguration-flow` row and the NF-5 Quality Scale note of foundation-architecture.md, and line L of foundation-decision-package.md, to "exempt while the entry holds no household-entered setup data; NF-5 when it does" |
| Runtime consequence | — | New `async_step_reconfigure` changing the retention choice; second surface for a Household Setting | None |
| Test consequence | — | Reconfigure flow tests; `strings.json` | None new; the record cites the four existing tests in §2.2 |
| Gold consequence | Not Gold-compliant | Mechanically passes hassfest, but misuses reconfigure for an option | `reconfiguration-flow`: EXEMPT, with the reason recorded in home-assistant-quality.md; re-assessed whenever entry data gains a household-entered value |
| Recommendation | Not available | Not recommended | **Recommended** (the smallest supported disposition; no runtime change) |

Optionally, you may yourself confirm the reading with Home Assistant developers. The quality scale page
suggests a thread in #coding-support for exemption questions. An agent may not post there.

### 2.5 Requirement and work-package impact

- **BW-REQ-1970** ("satisfied or validly exempt, with evidence against the official rule", CAP-140) is
  met by the exemption record. No requirement is created or changed.
- **WP-14** becomes governance only: the quality row, the architecture line, and the cited tests. There
  is no deployment.

### 2.6 Exact Owner statements

- **Outcome C (recommended):** "I approve DEC-07 outcome C: BehavesWell Core records the Gold rule
  `reconfiguration-flow` as exempt under the official exception 'Integrations without settings in their
  config flow are exempt from this rule.' The reason is that the config entry holds no household-entered
  setup data. The only setup question, the DL-145 retention choice, is an optional household setting
  changed in Integration Settings, and connection data is reconciled by discovery. The NF-5 household
  reconfigure step remains the required mechanism as soon as the entry holds household-entered setup
  data, at the latest with IF-11; the Quality Scale line of the Foundation architecture is amended
  accordingly. I authorize WP-14 to record this exemption with its evidence. No runtime change is
  authorized."
- **Outcome B:** "I decide DEC-07 outcome B: add a household `async_step_reconfigure` (NF-5) that
  changes the retention choice. I authorize WP-14 implementation and HA-DEV deployment within this
  scope."

---

## 3. DEC-13: Environmental Primary Authority (WP-12)

### 3.1 Owner decisions already made (preserved)

- **DL-62:** "Room Configuration selects one Primary Authority as the required, deterministic ordinary
  Room-level source — identically for a Physical Room and a Merged Room". "An unconfigured purpose is
  unavailable, never an implicit composite fallback." "Mold Index and Condensation Risk remain
  unresolved — no HTBW-endorsed formula exists".
- **DL-157:** a fitting native Area `temperature_entity_id` or `humidity_entity_id` is a Physical Room's
  Primary Authority; "HTBW keeps no competing preferred-source configuration".
- **DL-169 §7:** "Environmental Primary Authority approved". One per signal. Asset Intelligence's single
  source is the *proposed* Primary Authority, "subject to the household's adoption". Nothing is
  averaged.
- **DL-169 §8:** "Mold semantics approved in principle". The air-Q Mold-Free Index and Asset
  Intelligence's heuristic are distinct. The heuristic drives no high-severity alert, "is not silently
  removed" and "needs replacement or validation".
- **DL-163 and DL-171:** household naming is done through vocabulary groups, and Devices & Capabilities
  is the sole commissioning authority.
- **DEC-03 (DL-191):** "One household config entry without subentries", with configuration in
  `htbw.household`.

### 3.2 Review §59, verbatim

> 1. **Primary Authority for the other Environmental Purposes.** Choosing one needs: a Devices &
>    Capabilities family per purpose; a stored Primary Authority record. DL-62 assigns that record to
>    Room Configuration, but no schema exists, and the room configuration contract defines none. Asset
>    Intelligence single sources would then be *proposed* authorities (DL-167 §2).
> 2. **A Merged Place's Temperature and Humidity.** DL-157 leaves them as BehavesWell configuration,
>    which needs the same record as decision 1. The decision is whether the Merged Place selects one
>    constituent source as its own Primary Authority (the model's *Merged Room environmental
>    candidates*) and how that is stored.
> 3. **Mold.** §43's recommendation is still undecided: provider index as a Provider-Derived
>    Environmental Indicator; Asset Intelligence heuristic retained but marked unsupported. The
>    selection stays blocked until it is decided.
> 4. **Household function names and default removal.** The Room Interaction card no longer offers
>    *What do you call it?* or *Remove default*, as the direction requires. The stored names and the
>    backend removal path are kept. Where, if anywhere, the household edits them is undecided.
> 5. **Reconfigure Room** remains a second assignment path (§52, known limitations).

**Correction to version 0.2.0.** Version 0.2.0 presented 59.3's two points as alternatives. In review
§43.3 they are two complementary parts of one recommendation:
- item 1 adopts the provider index;
- item 2 retains the Asset Intelligence heuristic, marked unsupported and kept separate;
- items 3 and 4 never combine the scales and defer a verified formula.

The open question for Core is therefore where item 2 applies, not which item to choose (§3.3).

### 3.3 Verified implementation facts (main)

- **`environment.py`:**
  - each category's candidates are the Place's saved Devices & Capabilities members;
  - zero candidates shows *Not configured*, one is used without confirmation, and several are listed
    with none chosen;
  - a Physical Place's Temperature and Humidity use the native Area settings, which only Home
    Assistant's own `config/area_registry/update` changes (Administrator);
  - `OTHER_PURPOSES` has 17 categories with no record, including `illuminance` and `airq_mold_index`;
  - `merged_environment` has `can_change` false.
- **The first 59.1 prerequisite is already met:** every purpose in `OTHER_PURPOSES` is a Devices &
  Capabilities family (DL-170). The missing piece is the stored record.
- **Mold in Core:** `vocabulary.py` commissions only the air-Q index (`airq_mold_index`, platform `airq`,
  translation key `mold`), never relabelled as risk. Core has no capability for Asset Intelligence's
  heuristic, which lives in Asset Intelligence.
- **Function names and default removal:**
  - Household function names are stored on Place records (`commissioning.py`, `function_names`). Room
    Setup never sends them, so they are preserved but are no longer counted or edited (review §71
    item 4). Household naming is done through vocabulary groups (DL-163).
  - Default removal: the backend `defaults: {fn: null}` write remains for compatibility, and the card
    no longer sends it. Making a default non-participating clears its marker with no automatic
    promotion (review §41 invariants, DL-169 §4).
- **The model already requires three states:** the room configuration model and contract keep
  *Primary Authority*, *Secondary/Corroborating* and *Explicit Exclusion* (DL-60, narrowed by DL-62).
  Review item 59.1 asks only for a **Primary Authority** record. The other two states are a separate,
  material distinction (§3.4, row C).

### 3.4 Options in detail

| | 59.1(a) Stored Primary Authority record | 59.2(a) Merged Place selects a constituent source | 59.3(a) Provider index in Core; heuristic stays in Asset Intelligence | 59.4(b) No editing surface in Release 1.0 |
|---|---|---|---|---|
| **A. Option wording** | "A Primary Authority record per Place and Environmental Purpose in `htbw.household`, chosen in Places" | "The Merged Place selects one constituent source as its own Primary Authority, stored in the same record as 59.1(a)" | "Review §43.3 item 1 applies in Core: the air-Q index is a Provider-Derived Environmental Indicator with its native meaning. Item 2 (the heuristic, retained and marked unsupported) stays in Asset Intelligence, untouched (DL-169 §8), and reaches Core only through the Asset Intelligence absorption decision" | "No household editing surface for function names or default removal in Release 1.0; the stored names and the backend removal write are kept" |
| **B. Authorizes** | Storing the household's choice where a Physical Place has several candidates for a purpose in `OTHER_PURPOSES`; choosing it in Places | The same record for a Merged Place, covering every purpose including Temperature and Humidity (DL-157: BehavesWell configuration) | Selecting the air-Q index as the mold purpose's Primary Authority, labelled *Mold-free index (air-Q), higher is better* | Leaving the Room Interaction card as accepted |
| **C. Excludes** | Physical Place Temperature and Humidity (they stay native, DL-157). Asset Intelligence proposals (no absorption in WP-12). Averaging. **Secondary/Corroborating and Explicit Exclusion** stay unrecorded: BW-REQ-0058 and BW-REQ-1230 stay open Release 1.0 obligations, not silently dropped | Copying constituent entities; averaging across members; changing a member Place's own selection | Any Core capability, label or alert for the heuristic; combining or comparing the two scales; any HTBW mold formula (DL-62) | Deleting stored names; removing the backend write; reintroducing *What do you call it?* outside vocabulary groups |
| **D. Ownership** | Room Configuration (DL-62), as household configuration (DEC-03) | Room Configuration | Room Configuration (selection); Home Assistant `airq` (the value) | Unchanged |
| **E. Storage** | The Place record in `htbw.household`, written by the existing verified commit with optimistic concurrency; a versioned field, for example `environment_authority: {purpose: entity_id}` | The Merged Place record in `htbw.household`, same field | Same as 59.1(a) | Unchanged (Place records) |
| **F. Surface** | **Core UI**: the Room Environment card in Places, for administrators (as `can_change` today). Not Integration Settings (PE-03) | Core UI: the Merged Place's Room Environment card; each candidate shows its member Place (the model's *Merged Room environmental candidates*) | Core UI: the mold row in Room Environment | None |
| **G. Runtime** | The chosen source is used. A sole candidate is written when the Place is saved, so a second candidate never silently unsets it (the §41 `is_default` rule, DL-169 §4) | As 59.1(a). Questions about a member Place keep using that Place's own definition | The provider value and unit are shown as reported | Unchanged |
| **H. Failure and recovery** | Unavailable source: the fact is unavailable and never switched (DL-59, BW-REQ-0311). A missing Primary Authority is unavailability, not a Repairs issue (model). A save that would remove a commissioned source a selection depends on is refused (BW-REQ-1892, DL-170 clause 9). The record is restored with `htbw.household` (C2) and tracked by recovery evidence (P-09, DEC-03) | Unmerge deletes the Merged Place and its selection; member records are untouched. A selection whose member Area is removed permanently through Repairs is cleared and reported, never silently (needs one contract bullet) | As 59.1(a) | — |
| **I. Requirements** | Implements BW-REQ-0124, 0296, 0299, 1243 and 1245, and exercises 0311 and 0300 for the other purposes | Implements DL-62's "identically for a Merged Room" for Merged Places (BW-REQ-1243) | Meets BW-REQ-1882 in Core; uses BW-REQ-0300 | BW-REQ-0080 stays reachable through non-participation; BW-REQ-0083 needs a text correction (see 59.5) |
| **J. Contract amendments** | Room configuration contract: record schema, sole-candidate rule, surface. New BW-REQ IDs | The same section: Merged Place selection, Unmerge and Repairs removal rules | None (a model note on labelling) | None |
| **K. Implementation** | `household.py` field and validation; `environment.py` reads the record; a WebSocket save; a Places selector; diagnostics; recovery coverage | Shares 59.1(a)'s code; `merged_environment` gains a selection | Labelling only | None |
| **L. Acceptance tests** | Several candidates, then choose one, then restart: the choice persists. A sole candidate stays chosen when a second appears. An unavailable source shows unavailable with no switch. A refused decommission. Restore from recovery copies | A Merged Place with two members' sources: choose, restart, Unmerge, Reattach and remove | The mold row shows the air-Q label and meaning; no heuristic appears | Card unchanged; stored names survive save and restart |
| **M. Strongest alternative** | 59.1(b): no record; DL-62 stays unimplemented for 17 purposes in Release 1.0 (needs a stated deviation) | 59.2(b): no Merged Place selection; several sources stay unchosen | 59.3(b): carry §43.3 item 2 into Core as a separate *humidity-based mold risk heuristic (unvalidated)* capability, never a Primary Authority, with no alerts | 59.4(a): restore *Remove default* on the Room Interaction card (function names stay with vocabulary groups) |
| **N. Recommendation** | **(a)** | **(a)** | **(a)** | **(b)** |

**Why the combination is coherent:**
- 59.1(a) and 59.2(a) are one record in one Store, on the surface where the household already
  commissions sources. They implement decisions already made rather than new ones.
- 59.3(a) makes the mold row selectable through that same record and leaves Asset Intelligence's data
  where DL-169 §8 put it.
- 59.4(b) touches nothing.
- **DEC-03:** the record is household configuration in `htbw.household`, under CR and P-09.
- **DEC-08:** the record is Place-scoped, holds no Person data, and creates no authority.
- **PE-03:** the surface is the Core UI applying the framework, not Integration Settings.
- **DL-157:** native Temperature and Humidity are untouched.
- No new configuration authority and no new Store.

### 3.5 59.5: closure status

- **The condition no longer exists.** WP-13 removed the Room subentry flows. Main has no
  `async_step_reconfigure` and no subentry type (`config_flow.py`).
- **Closure is not by DL-201.** DL-201 records DEC-16 (no migration, a disposable HA-DEV configuration)
  and does not mention Reconfigure Room or §59.5.
- **The governing decision is DL-191** (DEC-03, Owner approved): "One household config entry without
  subentries." It was implemented in WP-13 and accepted with qualification in DL-209.
- **Residue:** two texts still cite the removed flow as an explanation:
  - [room-configuration-contract.md](../contracts/room-configuration-contract.md), BW-REQ-0083: "Removing
    the default keeps its record as `not_selected`, the state the Reconfigure Room flow already gives a
    cleared assignment.";
  - the room configuration model (*Reconfigure Room*).

  The obligation, `not_selected`, is unchanged. Only the explanatory clause is stale, and correcting it
  keeps the ID and the meaning. A contract wording change still needs your authorization.

### 3.6 P-06 and P-07 (verified, not decided)

- **P-06** (solar geometry, thresholds and exposure entities; review §31 and §44) uses window, compass
  and sun data and no Primary Authority. It is independent of DEC-13.
- **P-07** (environmental lighting baseline; review §32 and §45) lists "The Place's illuminance Primary
  Authority" as a required sensor. It depends on 59.1 for illuminance. The dependency is one way:
  DEC-13 does not need P-07.

Both stay separate from DEC-13, as directed.

### 3.7 Exact Owner statement (recommended combination)

"I decide DEC-13 as follows, preserving DL-62, DL-157 and DL-169 §7 and §8.
- 59.1: (a) a stored Primary Authority record per Place and Environmental Purpose in `htbw.household`,
  chosen by an administrator in the Places Room Environment card. It excludes a Physical Place's
  Temperature and Humidity, which stay native (DL-157), and Asset Intelligence proposals. A sole
  candidate is written when the Place is saved. Secondary/Corroborating and Explicit Exclusion are not
  recorded in WP-12 and remain open Release 1.0 obligations.
- 59.2: (a) a Merged Place selects one constituent source per purpose, including Temperature and
  Humidity, in the same record; Unmerge removes the selection with the Merged Place.
- 59.3: (a) in Core, the air-Q index is a Provider-Derived Environmental Indicator with its native
  meaning; the Asset Intelligence heuristic stays in Asset Intelligence, untouched, until the Asset
  Intelligence absorption decision.
- 59.4: (b) no household editing surface for function names or default removal in Release 1.0; stored
  names and the backend write are kept.
- 59.5: closed by DL-191 as implemented in WP-13; I authorize correcting the stale Reconfigure Room
  wording without changing its meaning.

P-06 and P-07 stay separate from DEC-13. I authorize the room configuration contract amendment for this
record and WP-12 implementation and HA-DEV deployment within this scope."

To decide without authorizing implementation, leave out the final sentence. Any item may be decided
differently using the alternatives in row M.

---

## 4. DEC-15: narrow-screen navigation (WP-11)

### 4.1 Findings

These come from static analysis of `htbw-panel.js` and `views.js` on main. They are not yet reproduced
on HA-DEV; reproduction is step 1 of the fix.

- **A. Overflow condition (probable mechanism).**
  - When Home Assistant reports `narrow` false, the header is a wrapping flex row of the wordmark and
    `nav.primary`, whose list scrolls horizontally (`overflow-x: auto`) with eight links that do not
    wrap (icon, label, 48 px target).
  - `nav.primary` is a flex item with the default `min-width: auto`. It therefore cannot shrink below
    the full width of its tab row, so the list's own scrolling never engages, and the **page** scrolls
    horizontally instead.
  - When `narrow` is true, the compact menu (`nav.primary.compact`, a full-width button and an overlay
    list) is used, and no overflow mechanism is evident.
- **B. Affected widths.**
  - Any panel width narrower than the tab row while `narrow` is false. The tab row is estimated from
    the CSS at about 880 px; the exact width is to be measured.
  - On Home Assistant this means larger tablets and small laptop windows, especially with the sidebar
    expanded. Phone widths normally get the compact menu.
  - The review observed the overflow at 360 px in a harness with a scripted `narrow` (§94.2).
- **C. Affected elements.** `nav.primary` in the non-compact header only. `nav.perspectives` sits in
  the block-level `main` and is width-constrained, and the Places content does not overflow (§94.2).

### 4.2 Bounded correction

- **D. Smallest supported correction.** Let `nav.primary` shrink, for example with `min-width: 0` and a
  full-width basis when it wraps. Its existing tab scroller then scrolls inside the header. This is
  review §190's own example, "contain the tab scroller within the header". The width threshold for the
  compact menu is not changed unless step 1 shows a remaining overflow when `narrow` is true. There is
  no new navigation model.
- **E. Desktop and tablet.**
  - When the tab row fits, the layout is identical.
  - When it does not fit, the tabs scroll inside the header instead of the page scrolling.
  - Phones (compact menu) are unchanged.
- **F. Accessibility and keyboard.**
  - Nothing changes in order, roles, labels, targets or focus rings.
  - The browser scrolls a focused tab into view inside the scroller, and every destination stays
    reachable by pointer and keyboard, with `aria-current` on the active one.
- **G. Regression tests.**
  - The Node tests render markup and have no layout engine. They pin the rule (the stylesheet lets
    `nav.primary` shrink and keeps `overflow-x: auto`) and the unchanged markup for `narrow` true and
    false.
  - Layout is checked by screenshots at 320, 360, 600, 900 and 1024 px, in light and dark, with
    `narrow` true and false, plus your runtime check.
  - Node runs in CI (it is not installed on the Windows host).
- **H. Boundaries.** CSS in `htbw-panel.js`, plus `views.js` only if step 2 requires it. No route,
  string, backend, Store or Integration Settings change. No redesign.
- **I. Acceptance criteria (Owner, HA-DEV).**
  - At a phone width (about 320 to 360 px) and at a tablet or small window with the sidebar expanded,
    in light and dark: no horizontal page scrolling and no clipped destination.
  - All eight destinations are reachable by pointer and keyboard, with the current destination
    indicated.
  - Desktop layout is unchanged.

### 4.3 Requirement and work-package impact

- No requirement ID states this obligation yet. It lives in review §190 and GAP-21, under BW-REQ-1895
  (Standard A, feature-level accepted).
- The fix adds one requirement through a dated note in [../patterns/ui-patterns.md](../patterns/ui-patterns.md),
  minted by `inventory`.
- WP-11 has no prerequisites.

### 4.4 Exact Owner statement

"I approve DEC-15: authorize the bounded narrow-screen navigation correction of review §190. The primary
navigation must cause no horizontal page scrolling and no clipped destination at any width down to
320 px, in light and dark, and every destination stays reachable by pointer and keyboard, with the
current destination indicated. The correction is limited to the overflowing navigation element and
uses Home Assistant's Design System and the existing compact menu.
- It preserves existing desktop and tablet behaviour where the navigation fits, native Home Assistant
  patterns and accessibility, and makes no unrelated UI change.
- The obligation is recorded as a requirement, with narrow-width tests.
- Completion requires my runtime acceptance on HA-DEV at phone and tablet widths.

I authorize WP-11 implementation and HA-DEV deployment within this scope."

---

## 5. Cross-decision consistency and dependencies

**Consistency:**

| Check | DEC-07 (C) | DEC-13 (recommended) | DEC-15 |
|---|---|---|---|
| Configuration ownership | Unchanged | Room Configuration (DL-62) | — |
| Storage authority | Entry data stays discovery-only; Household Settings in `htbw.household` | `htbw.household` (DEC-03) | — |
| Configuration surface | Integration Settings only (PE-03, DL-213) | Core UI Places (PE-03) | Core UI shell |
| Recovery | Unchanged | Within C2 and P-09 coverage | — |
| New authority, Store or surface | None | None | None |

None of the three moves operational BehavesWell Framework configuration into Integration Settings, or
moves platform-extension provisioning into the Core UI. DEC-24 stays approved; only the NF-5 Quality
Scale line is amended, and only under DEC-07 outcome C.

**Effect on the work packages and downstream areas:**

| Package or area | Effect |
|---|---|
| WP-14 | DEC-07 C: governance-only record. B: a small runtime step |
| WP-11 | DEC-15: frontend CSS, then your runtime check |
| WP-12 | DEC-13: the largest package (a persistence field, a selector, recovery). It is on the critical chain |
| WP-10 | Run its runtime procedures (non-admin, accessibility, restart, Area failure) on the build that already contains WP-11 and WP-12. Its definition of done notes that results "do not by themselves complete any requirement" after persistence changes |
| WP-15 | Waits on WP-10, WP-11, WP-12 and WP-14 |
| People and Trust (WP-20, WP-21, WP-23) | WP-20 waits on WP-15, and the others follow it |
| Voice Evidence enrollment (WP-22, #163) | Needs WP-21, so it follows People; DL-206 keeps the Voiceprint deletion verification with it |

**Shortest path to WP-15:**
1. One Owner statement deciding all three decisions and authorizing the packages.
2. WP-14, outcome C: record only.
3. WP-11 and WP-12, implemented and deployed together to HA-DEV.
4. WP-10's procedures and your acceptance on that build.
5. WP-15.

This document authorizes none of these steps.
