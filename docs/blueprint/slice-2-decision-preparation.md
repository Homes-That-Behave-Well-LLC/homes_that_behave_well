# Slice 2 Decision Preparation: DEC-13, DEC-15, DEC-07

> **Document status: Operational — PROPOSED, not Owner-approved.** Preparation of the existing Owner
> decision packages DEC-13, DEC-15 and DEC-07, as the Owner directed on 2026-12-22 ("prepare the existing
> decision packages for DEC-13, DEC-07, and DEC-15, identifying the exact unresolved Owner choices and
> their effect on WP-11, WP-12, WP-14, and WP-15." "Do not approve those decisions on my behalf.").
> It approves nothing, records no Owner decision and creates no architecture authority. The packages
> themselves are in [owner-decision-package.md](owner-decision-package.md) and
> [registers/owner-decisions.json](registers/owner-decisions.json); the
> [decision ledger](../governance/decision-ledger.md) prevails. Recommendations are the existing
> packages' recommendations unless marked otherwise. Index: [README.md](README.md). Version 0.1.0,
> 2026-12-22.

---

## 1. Where the three decisions sit

WP-15 (Formal Slice 2 review, Owner Slice 2 acceptance) needs WP-10, WP-11, WP-12, WP-13 and WP-14.
WP-13 is COMPLETED (DL-209), and WP-10 (Owner runtime procedures) is IN PROGRESS. The other three are
each blocked by one open decision:

| Package | Blocked by | Prerequisites | Deliverables (register) | Definition of done |
|---|---|---|---|---|
| WP-11 Narrow-screen navigation fix | DEC-15 | none | Frontend fix; Node tests at 320, 360, 600 px | Owner confirms on HA-DEV |
| WP-12 Environmental authority decisions and implementation | DEC-13 | WP-13 (complete) | `environment.py` and commissioning changes per DEC-13; `test_room_environment.py` extension | Owner runtime acceptance |
| WP-14 Gold reconfiguration-flow evidence | DEC-07 | WP-13 (complete) | Exemption record or reconfigure step per DEC-07; config flow tests | Quality assessment row updated |

Deciding a DEC unblocks its package's *decision*. It does not authorize implementation: each package
still needs its own Owner authorization, as WP-13A, WP-13 and WP-17 did.

## 2. DEC-15 — narrow-screen navigation (WP-11)

- **Source:** consolidation review section 190; GAP-21 (defect, Slice 2 gate F); CAP-110.
- **Requirement in the review:**
  - At 320 px, in light and dark, the primary navigation causes no horizontal page scrolling and
    no clipped destinations.
  - Every destination stays reachable by pointer and keyboard.
  - Uses the Home Assistant Design System (DL-172) and the existing compact menu.
  - No new navigation model.
- **Exact Owner choice (one of):**
  1. *Authorize the bounded fix described in review section 190*, which has five steps: reproduce
     at 320, 360 and 600 px; find the overflowing element; correct only that element; add
     narrow-width tests; you verify it on a phone-width window. This is the package's
     recommendation.
  2. *Accept the overflow as a known limitation.*
- **Effect on WP-11:**
  - **Choice 1:** the decision is made, and WP-11 still needs its own implementation authorization
    (it may be given in the same statement). WP-11 is track T1 with no prerequisites, so it would be
    immediately dependency-ready.
  - **Choice 2:** WP-11 has nothing to build. It needs a recorded disposition, such as closure as an
    accepted limitation, before WP-15 can treat it as done.
- **Effect on WP-15:** WP-15 still waits on the other three packages either way.
- **Not known today:** whether the overflow still reproduces on the current panel. That is step 1 of
  the fix, and the review observed it in a harness with a scripted `narrow`.

## 3. DEC-13 — environmental authority (WP-12)

- **Source:** consolidation review section 59 (items 59.1 to 59.5); GAP-26; CAP-008. Governing:
  DL-62, DL-157, DL-168, DL-171.
- **Approval the package asks for:** "Decide each review item 59.1-59.5". The review records what
  each item needs; for most items it does not list formal alternatives. The choices below are taken
  from the review text, and where the review gives none, that is stated.

| Item | Unresolved Owner choice | Current implementation (main) | Options identified in the review |
|---|---|---|---|
| 59.1 Primary Authority for the other Environmental Purposes | Whether Room Configuration stores a household-chosen Primary Authority for purposes other than Temperature and Humidity, and so needs a stored record | One commissioned source is used; several are listed and none chosen (`environment.py`). Temperature and Humidity of a Physical Place use the native Area settings (DL-157). No Primary Authority record or schema exists | The review names the prerequisites: a Devices & Capabilities family per purpose, and a stored Primary Authority record (DL-62 assigns it to Room Configuration; no schema in the room configuration contract). Any Asset Intelligence single source would then be *proposed* (DL-167 §2). No alternative is listed; keeping the current behaviour is the implicit alternative |
| 59.2 A Merged Place's Temperature and Humidity | Whether a Merged Place selects one constituent source as its own Primary Authority, and how that is stored | Derived; one source used, several listed, none chosen; `can_change` false | (a) the Merged Place selects one constituent source (the model's *Merged Room environmental candidates*), stored with the same record as 59.1; (b) no choice is recorded, which is the current behaviour |
| 59.3 Mold | Which mold representation is selectable | The air-Q mold index is commissionable as a provider-qualified Provider-Derived Environmental Indicator and never relabelled as a risk score (`vocabulary.py`) | (a) the provider index as a Provider-Derived Environmental Indicator; (b) the Asset Intelligence heuristic, retained but marked unsupported. The review says selection stays blocked until this is decided |
| 59.4 Household function names and default removal | Where, if anywhere, the household edits function names and removes a default | The Room Interaction card no longer offers either; the stored names and the backend removal path are kept | None listed: the choices are a named surface, or none |
| 59.5 Reconfigure Room as a second assignment path | Whether this item is closed | Overtaken: WP-13 removed the Room subentry flows (DEC-16, DL-201); the code has no reconfigure path | Confirm the item is closed by DL-201 (this is an observation, not a decision) |

- **Scope question about the title.** The DEC-13 title also names P-06 (solar geometry, thresholds,
  native exposure entities) and P-07 (environmental lighting baseline), but its required approval
  covers only 59.1 to 59.5, and WP-12's deliverables are `environment.py` and commissioning. You
  would confirm whether P-06 and P-07 belong to DEC-13 or stay separate. Keeping them separate is
  the engineering agent's recommendation: they concern windows and solar exposure, not Room
  Environment authority.
- **Effect on WP-12:**
  - If 59.1 or 59.2 chooses a stored record, WP-12 adds a Primary Authority record to the Place
    and Merged Place data in `htbw.household`. That needs a room configuration contract amendment,
    because no schema exists, plus recovery evidence coverage under the existing CR and P-09 rules.
  - If both keep the current behaviour, WP-12 reduces to 59.3 and 59.4 and to recording the
    decisions.
  - Either way, WP-12 then needs its own implementation authorization.
- **Effect on WP-15:** DEC-13 is on the critical chain recorded in the baseline (WP-12 → WP-15 → WP-20
  People → WP-21 → WP-23 → WP-24 → WP-83 → WP-80). It is the decision that most delays People and
  Trust.

## 4. DEC-07 — Gold `reconfiguration-flow` evidence (WP-14)

- **Source:** consolidation review section 186 (D7); GAP-22; CAP-140. Governing: DL-155; distribution
  and quality standard section 6.1.
- **Dependency:** DEC-03, which is approved (DL-191). DEC-07 can be decided now.
- **What has changed since the package was written (facts from the repository):**
  1. WP-13 removed the Room subentry flows (DEC-16, DL-201). The evidence the quality record still
     cites, the Room subentry `async_step_reconfigure`, no longer exists.
     [home-assistant-quality.md](../governance/home-assistant-quality.md) still shows
     `reconfiguration-flow` as PASS on that evidence, with its own warning to re-assess before
     claiming Gold. No Gold claim is made. This is observation C-2 in the
     [conformance evidence](foundation-conformance-evidence.md).
  2. Since IC-3 (DL-203, DL-204), the installation retention choice moves at setup into
     `htbw.household` as a Household Setting. The Options flow changes Household Settings, External
     Storage and Voice Identity. The entry's data holds Store markers and discovery-reconciled
     provider connections.
  3. The approved Foundation architecture (DEC-24; foundation-architecture.md) names "Household
     `async_step_reconfigure` (NF-5)" as the planned evidence, with the rule marked "PASS, AT RISK".
- **Exact Owner choice (one of):**
  1. *Exemption* (review option (a), the package's recommendation): every user-entered setup value
     is changeable through the Options flow without removing the entry, and connection data is
     reconciled by discovery. The review notes that the rule's exemption wording ("Integrations
     without settings in their config flow") is not an exact fit. Choosing this also means the
     architecture's NF-5 reconfigure-step line is superseded for this rule. That is a narrow
     amendment you would state, not something an agent would infer.
  2. *Household `async_step_reconfigure`* (review option (b), conservative, and consistent with the
     architecture's NF-5 line). It duplicates the Options flow.
- **Effect on WP-14:**
  - **Choice 1:** WP-14 records the exemption against the official rule text, re-checked at
    implementation, and updates the quality row. It adds no code beyond any tests the record cites.
  - **Choice 2:** WP-14 adds the step and its config flow tests.
  - Either way it needs its own implementation authorization.
  - Until it is decided, the quality row stays as it is, and Gold is not claimed.
- **Effect on WP-15:** WP-14 is a prerequisite; nothing else in WP-15 depends on which option is
  chosen.

## 5. Order and size

- **Smallest:** DEC-15, a yes or no on an already-scoped fix.
- **Next:** DEC-07, a choice between two recorded options, now decidable because DEC-03 is approved.
- **Largest:** DEC-13, five items plus the P-06/P-07 scope question. It is on the critical chain.

Deciding all three would leave WP-15 waiting only on WP-10 and on the implementation and acceptance of
WP-11, WP-12 and WP-14.
