# BehavesWell Behavioral Scenario Catalog (Deliverable 6)

> **Document status: Operational — PROPOSED end-to-end scenarios, not Owner-approved.**
> Canonical household scenarios remain in [../scenarios/](../scenarios/README.md); these sequences show
> how the proposed architecture carries them. Each scenario's status marker says whether the path is
> built. Index: [README.md](README.md). Version 0.1.0-proposed, 2026-12-15.

Status per scenario: **IMPLEMENTED** · **OWNER ACCEPTED** · **APPROVED BUT NOT BUILT** · **PROPOSED**.
Register: [registers/scenarios.json](registers/scenarios.json).

---

## SCN-01 Commission a Place — IMPLEMENTED (subentry persistence); Store path PROPOSED

**Trigger:** administrator chooses Add Place. **Actors:** CMP-APP, CMP-HA, CMP-FND, CMP-OPT.
**Authorization:** admin (native and Core). **Persistence:** native Area; Room configuration (DAT-02).
**Evidence:** none. **Requirements:** DL-31, DL-149, DL-171, CAP-002, CAP-003.
**Acceptance tests:** `test_places.py`, `places.test.mjs`; Owner Slice 2 runtime.

```mermaid
sequenceDiagram
    actor Admin
    participant APP as Places panel
    participant HA as Home Assistant
    participant CORE as Core Foundation
    Admin->>APP: Add Place with name
    APP->>HA: config/area_registry/create
    alt duplicate name
        HA-->>APP: native rejection
        APP-->>Admin: show rejection, keep typed values
    else created
        HA-->>APP: area_id
        APP->>CORE: htbw/rooms/create with area_id
        CORE->>CORE: authorize admin and validate
        alt extension write fails
            CORE-->>APP: error, native Area kept
            APP-->>Admin: Continue setup offered
        else saved
            CORE-->>APP: Room configuration saved
        end
    end
```

**Outcome:** a native Area plus its Room configuration; no duplicate, no false success.

## SCN-02 Commission a Person — APPROVED BUT NOT BUILT (Slice 3, #225)

**Trigger:** administrator chooses Add Person. **Actors:** CMP-APP, CMP-HA, CMP-FND, CMP-OPT.
**Authorization:** admin; same-name confirmation; consent by self or admin, proxy only by grant.
**Persistence:** native Person; Person extensions in governed storage (DEC-08). **Evidence:** consent
record (DL-56). **Requirements:** DL-56, DL-57, DL-149, CAP-020, CAP-021. **Acceptance:** Slice 3
criteria in #226; #225.

```mermaid
sequenceDiagram
    actor Admin
    participant APP as People panel
    participant HA as Home Assistant
    participant CORE as Core
    Admin->>APP: Add Person
    APP->>HA: person/create
    HA-->>APP: person_id
    APP->>CORE: open Person page by person_id
    Admin->>CORE: record consent scopes
    CORE->>CORE: verify self or admin, proxy fails closed
    alt consent write fails
        CORE-->>APP: native Person kept, Continue setup
    else saved
        CORE-->>APP: Person extensions saved
    end
```

## SCN-03 Resolve voice identity — APPROVED BUT NOT BUILT (App connection IMPLEMENTED)

**Trigger:** an utterance at an Assist satellite. **Actors:** CMP-SURF, CMP-HA, CMP-VE, CMP-IDN,
CMP-OPT, CMP-EXP. **Authorization:** identity never implies authorization (DL-36). **Persistence:**
Identity Assertion (DAT-04); Voiceprints stay in the App. **Requirements:** DL-32, DL-38, DL-39,
DL-120, CAP-030. **Acceptance:** fusion table tests; Owner voice runs.

```mermaid
sequenceDiagram
    participant SAT as Assist satellite
    participant HA as Assist pipeline
    participant CORE as Core Identity
    participant VE as Voice Evidence App
    participant EXP as Explainability
    SAT->>HA: audio
    HA->>CORE: request with audio reference
    CORE->>VE: compare against consented Voiceprints
    alt App unavailable
        VE-->>CORE: no result
        CORE->>CORE: voice family unavailable
    else results
        VE-->>CORE: ordinal match results
    end
    CORE->>CORE: fuse with other evidence, four bands
    alt competing or weak evidence
        CORE->>CORE: ambiguous or unknown, never a guess
    end
    CORE->>EXP: Identity outcome by reference
```

## SCN-04 Deliver a Communication across surfaces — APPROVED BUT NOT BUILT

**Trigger:** a governed responsibility originates a Communication. **Actors:** CMP-CON, CMP-OPT,
CMP-SURF, CMP-EXP. **Authorization:** audience composition (DL-34); act is not announce (DL-29).
**Persistence:** DAT-07, DAT-08. **Requirements:** DL-28, DL-53, DL-54, DL-71, DL-97, CAP-081.
**Acceptance:** delivery tests; Owner multi-surface run.

```mermaid
sequenceDiagram
    participant ORIG as Originating responsibility
    participant CON as Concierge
    participant OT as Operational Trust
    participant S1 as Kiosk or Sonos
    participant S2 as Phone
    participant EXP as Explainability
    ORIG->>CON: Communication intent and audience
    CON->>OT: may this audience perceive it here
    OT-->>CON: eligible surfaces
    CON->>S1: Delivery Attempt 1
    alt surface unavailable or not perceived
        S1-->>CON: failed outcome
        CON->>S2: escalation rung, Delivery Attempt 2
        S2-->>CON: acknowledged where supported
    else delivered
        S1-->>CON: presented
    end
    CON->>EXP: Communication, attempts, outcome
```

## SCN-05 Evaluate a Room environment (the directive's Room Health) — APPROVED BUT NOT BUILT

**Trigger:** an environmental source changes state. **Actors:** CMP-HA, CMP-TRU, CMP-STW, CMP-PRJ,
CMP-EXP. **Persistence:** Facts (DAT-03); projection (DAT-09). **Requirements:** DL-58, DL-61, DL-62,
DL-157, CAP-050. **Acceptance:** Fact tests; Owner observes status entity.

```mermaid
sequenceDiagram
    participant HA as Home Assistant state
    participant TRU as Truth
    participant STW as Stewardship
    participant PRJ as Projection
    participant EXP as Explainability
    HA->>TRU: state change of Primary Authority source
    TRU->>TRU: Fact with provenance and freshness
    alt source unavailable or stale
        TRU->>TRU: Fact unknown
    end
    TRU->>STW: evaluate against Room declarations
    STW->>PRJ: Room Environmental Status
    STW->>EXP: evaluation record
```

## SCN-06 Evaluate Person Environmental Requirements (the directive's People Health) — APPROVED BUT NOT BUILT

**Trigger:** a Person's location Fact or a Room Fact changes. **Authorization:** self or explicit grant
(DL-57); no inference of sensitive conditions. **Persistence:** evaluation record only; no entity by
default (GAP-20). **Requirements:** DL-61, CAP-024. **Acceptance:** privacy tests; Owner review.

```mermaid
sequenceDiagram
    participant TRU as Truth
    participant STW as Stewardship
    participant OT as Operational Trust
    participant EXP as Explainability
    TRU->>STW: Person in Room, Room Facts
    alt location unknown
        STW->>STW: no evaluation, prior Room never assumed
    else known
        STW->>STW: per-requirement evaluation
        STW->>OT: may this outcome be disclosed and to whom
        OT-->>STW: audience
        STW->>EXP: evaluation, no diagnosis or score
    end
```

## SCN-07 Evaluate an Asset (the directive's Asset Health) — APPROVED BUT NOT BUILT; OD-98 open

**Trigger:** Room Fact change for an Asset's Room. **Requirements:** DL-61, DL-75, DL-158, OD-98,
CAP-061. **Acceptance:** #222 criteria.

```mermaid
sequenceDiagram
    participant TRU as Truth
    participant STW as Stewardship
    participant PRJ as At Risk entity
    participant EXP as Explainability
    TRU->>STW: Room Facts for the Asset's Room
    STW->>STW: compare with accepted Asset limits
    alt stability rule not yet met, OD-98
        STW->>STW: candidate state only
    else committed
        STW->>PRJ: At Risk on or off with reasons
        STW->>EXP: evaluation record
    end
```

## SCN-08 Trigger a native automation from governed evidence — PROPOSED

**Trigger:** a projected entity changes. **Requirements:** DL-46, DL-61, DL-114, CAP-122.
**Acceptance:** Owner builds an automation on HA-DEV.

```mermaid
sequenceDiagram
    participant STW as Stewardship
    participant PRJ as binary_sensor At Risk
    participant AUTO as Native automation
    participant EXP as Explainability
    STW->>PRJ: state on, record reference attribute
    PRJ->>AUTO: state trigger
    AUTO->>AUTO: household-authored action
    alt source becomes unavailable
        PRJ->>AUTO: state unavailable, no false trigger
    end
    AUTO-->>EXP: native trace stays native, linked by reference only
```

## SCN-09 Explain a decision — APPROVED BUT NOT BUILT

**Trigger:** a resident asks "why did that happen?" through Assist. **Authorization:** disclosure by
audience composition. **Requirements:** DL-130, DL-140, CAP-092; canonical scenario
[why-did-this-happen.md](../scenarios/why-did-this-happen.md).

```mermaid
sequenceDiagram
    actor Resident
    participant HA as Assist
    participant CON as Concierge
    participant OT as Operational Trust
    participant EXP as Explainability store
    Resident->>HA: why did the lights turn off
    HA->>CON: retrieval request
    CON->>OT: who is asking and who can hear
    OT-->>CON: disclosure scope
    CON->>EXP: governed retrieval by Room and time
    alt store unavailable
        EXP-->>CON: unavailable
        CON-->>HA: honest unavailable answer
    else found
        EXP-->>CON: record within scope
        CON-->>HA: explanation, unknowns stated
    end
```

## SCN-10 Request Extended Intelligence — PROPOSED (Release 2.0)

**Requirements:** DL-81, DL-93, DL-131, IF-11, CAP-160. **Acceptance:** contract tests with stubbed
appliance; timeout and revocation tests.

```mermaid
sequenceDiagram
    actor Person
    participant HA as Assist
    participant CON as Concierge
    participant OT as Operational Trust
    participant EI as Extended Intelligence
    participant EXP as Explainability
    Person->>HA: question needing household knowledge
    HA->>CON: request
    CON->>OT: authorize Person and purpose
    alt refused
        OT-->>CON: refused
        CON-->>HA: refusal explained
    else allowed
        CON->>EI: versioned request, minimal context, correlation ID
        alt timeout or unavailable
            CON-->>HA: honest unavailable
        else answer
            EI-->>CON: answer with provenance
            CON-->>HA: answer
        end
    end
    CON->>EXP: request and outcome by reference
```

## SCN-11 Handle External Storage failure — IMPLEMENTED for storage states; trace capture APPROVED BUT NOT BUILT

**Requirements:** DL-41, DL-129, CAP-100. **Acceptance:** `test_external_storage.py`,
`test_resilience_paths.py`.

```mermaid
sequenceDiagram
    participant CORE as Core
    participant XST as External Storage
    participant RP as Repairs
    participant EXP as Explainability
    CORE->>XST: write governed record
    alt mount unavailable
        XST-->>CORE: unavailable
        CORE->>RP: storage outcome issue
        CORE->>EXP: decision continues, capture marked unavailable
    else written
        XST-->>CORE: ok
    end
```

## SCN-12 Recover deleted configuration — OWNER ACCEPTED (Merged Places, checkpoints A – E)

**Requirements:** DL-179, CAP-009. **Acceptance:** `test_merged_recovery.py`; Owner runtime A – E.

```mermaid
sequenceDiagram
    actor Admin
    participant HA as Integration page
    participant REC as Recovery Foundation
    participant RP as Repairs
    Admin->>HA: delete Merged Place subentry
    HA->>REC: removal observed
    REC->>REC: write and verify recovery record
    REC->>RP: fixable issue
    Admin->>RP: restore or remove permanently
    alt restore
        RP->>REC: restore configuration, never authorization
    else remove
        RP->>REC: discard record
    end
```

## SCN-13 Remove BehavesWell Core — PARTIAL (M-6 Option A IMPLEMENTED); full contract PROPOSED

**Requirements:** DL-45, DL-92, DL-179, CAP-131. **Acceptance:** removal tests per artifact; Owner
removal run on HA-DEV (not yet run; automated only).

```mermaid
sequenceDiagram
    actor Admin
    participant HA as Home Assistant
    participant CORE as Core
    Admin->>HA: delete Integration
    HA->>CORE: async_remove_entry
    CORE->>CORE: remove configuration, recovery records, own entities and devices
    CORE->>CORE: keep governed history under retention
    HA-->>Admin: native Areas, People, other devices preserved
```

## SCN-14 Absorb an Asset Intelligence record — APPROVED BUT NOT BUILT

**Requirements:** DL-52, DL-110, DL-121, DL-158, CAP-065. **Acceptance:** per-Asset verification in
[asset-intelligence-migration.md](asset-intelligence-migration.md).

```mermaid
sequenceDiagram
    actor Admin
    participant CORE as Core Stewardship
    participant AI as Asset Intelligence store
    participant HA as Registries
    Admin->>CORE: adopt Assets
    CORE->>AI: read-only load
    alt store unreadable
        CORE-->>Admin: abort, nothing written
    else loaded
        CORE->>CORE: map one Asset, keep asset_id
        CORE->>HA: create Core Asset Device and entities
        CORE->>CORE: verify fields and relationships
        alt verification fails
            CORE->>HA: remove this Asset's new device, predecessor untouched
        else verified
            CORE-->>Admin: adopted, entity ID changes listed
        end
    end
```
