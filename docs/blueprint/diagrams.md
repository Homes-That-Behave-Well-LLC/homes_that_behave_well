# BehavesWell Architecture Diagram Set (Deliverable 2)

> **Document status: Operational — PROPOSED architecture views, not Owner-approved.**
> Editable Mermaid source (the repository's established diagram format, as in
> [north-star.md](../architecture/north-star.md) and [dependency-view.md](../architecture/dependency-view.md)).
> Diagrams are evidence of the proposed blueprint; canon prevails
> ([document-lifecycle.md](../governance/document-lifecycle.md) *Visual artifacts*). Index:
> [README.md](README.md). Version 0.3.0-proposed, 2026-12-16 (VIEW-C, VIEW-E, VIEW-F, VIEW-M and VIEW-P
> revised for the Foundation architecture on `2bbf82c`; VIEW-K, VIEW-O and VIEW-P revised for the release
> reconciliation on `1833813`; other views unchanged from `4b82dfb`). The directive's diagrams A to M map
> to views as listed in [foundation-architecture.md](foundation-architecture.md) section 24.

## Legend (applies to every view)

| Style | Status |
|---|---|
| Green fill, solid border (`impl`) | **IMPLEMENTED** |
| Blue fill, thick border (`accepted`) | **OWNER ACCEPTED** |
| White fill, blue dashed border (`approved`) | **APPROVED BUT NOT BUILT** |
| Amber fill, orange dashed border (`proposed`) | **PROPOSED** |
| Red fill, dotted border (`unresolved`) | **UNRESOLVED** |
| Grey fill (`native`) | Home Assistant native / separately owned |

Identifiers refer to [registers/](registers/). Phases refer to
[development-plan.md](development-plan.md). Unresolved architecture is never drawn as approved.

---

## VIEW-A Product and system context

Scope: BehavesWell and the people and systems around it. Sources: DL-131, DL-153, DL-154, DL-121.
Phases: all.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    Residents["Household members and guests"]:::native
    Admin["Household administrator"]:::native
    HA["CMP-HA Home Assistant"]:::native
    CORE["CMP-CORE BehavesWell Core"]:::impl
    VE["CMP-VE Voice Evidence App"]:::impl
    XST["CMP-XST External Storage on NAS"]:::impl
    EI["CMP-EI Extended Intelligence appliance, Release 2.0"]:::proposed
    AI["CMP-AI Asset Intelligence predecessor"]:::native
    CODE["CMP-CODEAI coding AI appliance"]:::unresolved
    SURF["CMP-SURF surfaces: voice, Sonos, kiosks, phones, remotes"]:::native
    Residents -->|"speak, tap, read"| SURF
    Admin -->|"commissions in Places"| CORE
    SURF --> HA
    HA <--> CORE
    CORE -->|"IF-07 ordinal results"| VE
    CORE -->|"IF-08"| XST
    VE --> XST
    CORE -.->|"IF-11 proposed"| EI
    AI -.->|"IF-13 one-time adoption"| CORE
    EI -.-|"no exchange unless governed"| CODE
```

## VIEW-B Container architecture

Scope: runtime units and their boundaries. Sources: DL-119, DL-151, apps/htbw_voice_evidence/config.yaml.
Phases: PH-1, PH-3, PH-8.

```mermaid
flowchart TB
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    subgraph HAHOST["Home Assistant host"]
        HAP["HA process: registries, Recorder, Repairs, Assist"]:::native
        CORE["htbw integration and panel"]:::impl
        STORE["Store files in .storage"]:::impl
        APP["Supervisor App htbw_voice_evidence"]:::impl
    end
    subgraph NAS["Network storage"]
        NS["Connected Storage namespace"]:::impl
        VB["Voice Identity branch: Voiceprints"]:::impl
        DOCS["Asset documents"]:::approved
        EXDB["Explainability SQLite"]:::approved
    end
    APPL["Extended Intelligence appliance"]:::proposed
    CORE --- HAP
    CORE --> STORE
    CORE -->|"Supervisor internal network"| APP
    CORE --> NS
    APP --> VB
    NS --- DOCS
    NS --- EXDB
    CORE -.->|"private network, IF-11"| APPL
```

## VIEW-C Core component architecture

Scope: the recommended Foundation responsibilities FR-01 to FR-21 inside Core (foundation-architecture.md
section 2) over the Framework components, and their dependency direction. Sources: framework.md,
dependency-view.md, [foundation.json](registers/foundation.json). Phases: PH-1 to PH-9. Revised
2026-12-16 (Foundation architecture, PROPOSED).

```mermaid
flowchart TB
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    HA["CMP-HA Home Assistant registries, state, Recorder, Assist"]:::native
    subgraph CFG["Configuration and commissioning"]
        FR01["FR-01 native subject reference"]:::impl
        FR02["FR-02 configuration persistence"]:::proposed
        FR03["FR-03 Places commissioning"]:::impl
        FR04["FR-04 People extensions"]:::approved
        FR14["FR-14 Configuration Recovery"]:::accepted
        FR18["FR-18 household application"]:::accepted
    end
    subgraph DEC["Evidence, identity and decisions"]
        FR05["FR-05 Truth and evidence"]:::approved
        FR07["FR-07 Identity and Voice Evidence"]:::impl
        FR08["FR-08 Operational Trust"]:::impl
        FR06["FR-06 Stewardship evaluations"]:::approved
        FR10["FR-10 Concierge and Continuity"]:::approved
        FR11["FR-11 Explainability"]:::approved
    end
    subgraph OUT["Outputs and domains"]
        FR09["FR-09 Communication and delivery"]:::approved
        FR12["FR-12 native projection"]:::proposed
        FR13["FR-13 Asset domain"]:::approved
        FR15["FR-15 External Storage"]:::impl
        FR16["FR-16 diagnostics and Repairs"]:::impl
    end
    subgraph EDGE["Lifecycle and boundaries"]
        FR17["FR-17 install, upgrade, removal"]:::impl
        FR19["FR-19 Release 2.0 boundary IF-11"]:::proposed
        FR20["FR-20 Release 3.0 extension rules"]:::proposed
        FR21["FR-21 quality and performance"]:::impl
    end
    HA --> FR01
    FR01 --> FR03
    FR01 --> FR04
    FR02 --> FR03
    FR02 --> FR04
    FR02 --> FR08
    FR14 --> FR02
    FR18 --> FR03
    FR03 --> FR05
    FR05 --> FR06
    FR07 --> FR08
    FR05 --> FR10
    FR06 --> FR10
    FR08 --> FR10
    FR10 --> FR09
    FR10 --> FR11
    FR09 --> FR11
    FR06 --> FR12
    FR13 --> FR12
    FR11 --> FR15
    FR10 --> FR19
```

## VIEW-D Native Home Assistant ownership boundary

Scope: what Home Assistant owns versus Core extensions. Sources: DL-31, DL-68, DL-149, DL-150, DL-158.
Phases: PH-1, PH-2, PH-5.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    subgraph NATIVE["Home Assistant owns"]
        AREA["Areas"]:::native
        FLOOR["Floors"]:::native
        LABEL["Resident labels"]:::native
        PERSON["People and Users"]:::native
        DEV["Other integrations' devices and entities"]:::native
    end
    subgraph EXT["BehavesWell Core owns, by reference"]
        RC["Room Configuration keyed by area_id"]:::impl
        MP["Merged Place overlay, no native object"]:::impl
        PX["Person extensions keyed by person_id"]:::approved
        AD["Asset Device and managed label"]:::approved
        DS["Delivery Surface declarations keyed by entity_id"]:::approved
    end
    RC -->|"references"| AREA
    MP -->|"members"| AREA
    PX -->|"references"| PERSON
    DS -->|"references"| DEV
    AD -->|"assigned to"| AREA
```

## VIEW-E Configuration and persistence

Scope: where each data category lives today and under the DEC-03 and DEC-09 recommendations
(foundation-architecture.md sections 4 to 6). Sources: DL-92, DL-129, DL-137, DL-151. Phases: PH-1,
PH-3. Revised 2026-12-16.

```mermaid
flowchart TB
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    ENTRY["Household config entry: settings, provider connections, Store initialization markers"]:::impl
    SUB["DAT-02 Room and Merged Room subentries, today"]:::impl
    HH["Store htbw.household: Home, Places, Merged Places, vocabulary, commissioning, environmental authority, surface declarations"]:::proposed
    PPL["Store htbw.people, private: Person extensions and associations"]:::proposed
    TRU["Store htbw.trust, private: consent, grants, policy, holds"]:::proposed
    RSTORE["DAT-11 recovery Store"]:::accepted
    GSTORE["DAT-03, DAT-04, DAT-07, DAT-08, DAT-15 Store per owning responsibility"]:::approved
    WORK["DAT-06 local Explainability working store"]:::proposed
    ARCH["DAT-06 sealed archive segments in Connected Storage"]:::proposed
    RISK["GAP-03 evaluation: write rate, power loss, offline"]:::unresolved
    VP["DAT-12 Voiceprints, App-owned"]:::native
    SUB -.->|"clean baseline, DEC-16"| HH
    ENTRY -->|"markers"| HH
    ENTRY -->|"markers"| PPL
    ENTRY -->|"markers"| TRU
    RSTORE -->|"snapshots, DEC-05"| HH
    RSTORE -->|"snapshots, DEC-05"| PPL
    WORK -->|"seal and export"| ARCH
    WORK --- RISK
```

## VIEW-F Evidence and Explainability

Scope: one Explainability record for every capability, and the DEC-09 storage split. Sources: DL-15,
DL-104, DL-129, DL-137, DL-140. Phases: PH-3. Revised 2026-12-16.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    OBS["Truth Facts with provenance and freshness"]:::approved
    IDA["Identity Assertion"]:::approved
    AUTH["Authorization outcome"]:::approved
    ACT["Selected action"]:::approved
    DEL["Delivery Attempts and outcomes"]:::approved
    EIK["Extended Intelligence result, Release 2.0"]:::proposed
    REC["Explainability Record: Governed References, unknowns"]:::approved
    WORK["Local working store, single writer, bounded"]:::proposed
    ARCH["Sealed archive in Connected Storage"]:::proposed
    ASSIST["Explanation through Assist, governed retrieval"]:::approved
    OBS --> REC
    IDA --> REC
    AUTH --> REC
    ACT --> REC
    DEL --> REC
    EIK -.-> REC
    REC --> WORK
    WORK -->|"export when storage is available"| ARCH
    WORK --> ASSIST
    ARCH --> ASSIST
```

## VIEW-G Identity and authorization

Scope: Voice Evidence versus Core identity resolution and authorization. Sources: DL-36, DL-38, DL-39,
DL-56, DL-57, DL-120. Phases: PH-2.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    VE["Voice Evidence App: ordinal match results"]:::impl
    CTX["Other evidence families, consent-gated"]:::approved
    FUS["Identity fusion: four bands, unknown, ambiguous"]:::approved
    OT["Operational Trust: roles, grants, disclosure"]:::approved
    CMD["Command authorization: admin writes, self, proxy fails closed"]:::impl
    OUT["Allow, refuse, ask for confirmation"]:::approved
    VE --> FUS
    CTX --> FUS
    FUS -->|"identity never implies authorization"| OT
    CMD --> OT
    OT --> OUT
```

## VIEW-H Communication and delivery surfaces

Scope: the directive's messaging lifecycle in governed terms. Sources: DL-28, DL-29, DL-53, DL-54,
DL-71, DL-97, DL-138. Phases: PH-6.

```mermaid
flowchart LR
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    INT["Communication intent"]:::approved
    AUD["Audience: private Person or shared Room"]:::approved
    OTC["Authorization and disclosure"]:::approved
    POL["Delivery policy and surface eligibility"]:::approved
    DECL["Surface declarations, GAP-24"]:::proposed
    ATT["Delivery Attempt"]:::approved
    SURF["Assist satellites, Sonos, kiosks, phones"]:::native
    ESC["Retry and escalation"]:::approved
    OUTC["Outcome and Explainability Record"]:::approved
    INT --> AUD --> OTC --> POL --> ATT --> SURF
    DECL --> POL
    ATT --> ESC --> ATT
    ATT --> OUTC
```

## VIEW-I Environmental evaluation for Rooms, People and Assets

Scope: the directive's "health" capabilities in governed terms (DL-61). Sources: DL-61, DL-62, DL-157,
DL-158, OD-98. Phases: PH-4, PH-5.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    SRC["Commissioned environmental sources"]:::impl
    FACT["Room Environment Facts: provenance, freshness, unknown"]:::approved
    RDEC["Room declarations"]:::approved
    PDEC["Person Environmental Requirements"]:::approved
    ADEC["Asset limits"]:::approved
    RST["Room Environmental Status"]:::approved
    PST["Per-requirement evaluation, private"]:::approved
    AST["At Risk, OD-98 semantics"]:::unresolved
    SRC --> FACT
    FACT --> RST
    FACT --> PST
    FACT --> AST
    RDEC --> RST
    PDEC --> PST
    ADEC --> AST
```

## VIEW-J Home Assistant automation interfaces

Scope: proposed governed outputs. Sources: DL-46, DL-61, DL-114. Phases: PH-4.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    GOV["Governed records"]:::proposed
    E1["binary_sensor At Risk"]:::proposed
    E2["sensor Room Environmental Status"]:::proposed
    E3["event htbw_delivery_outcome"]:::proposed
    E4["Repairs issues"]:::impl
    AUTO["Native automations"]:::native
    GOV --> E1 --> AUTO
    GOV --> E2 --> AUTO
    GOV --> E3 --> AUTO
    E4 --> AUTO
```

## VIEW-K Extended Intelligence

Scope: Release 1.0 Core-side boundary (CAP-162, R2-DEPENDENCY) and Release 2.0 appliance (CAP-160).
Sources: Owner direction 2026-12-15; DL-41, DL-81, DL-93, DL-131, DL-153; home_steward integration
contract (proposed). Phases: PH-4 (WP-80), PH-8 (WP-81).

```mermaid
flowchart LR
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    subgraph R1["Release 1.0: Core-side boundary"]
        ASSIST["Assist request"]:::approved
        CON["Concierge coordination"]:::approved
        OT["Operational Trust authorizes Person and purpose"]:::approved
        REQ["IF-11 request: version, correlation, minimal context"]:::proposed
        UNAV["DL-41 unavailable when absent"]:::approved
        EXP["Core Explainability Record"]:::approved
    end
    subgraph R2["Release 2.0: appliance, separate product"]
        EI["Extended Intelligence: inference and own knowledge store"]:::proposed
        SRC["Governed sources, authorized by the household"]:::proposed
        RES["Result with provenance or typed failure"]:::proposed
    end
    R100["OD-100 Room-scoped authorization"]:::unresolved
    AA["Advanced Analytics: Release 2.0, undefined (GAP-29)"]:::unresolved
    ASSIST --> CON --> OT --> REQ --> EI
    REQ -.->|"appliance absent"| UNAV
    SRC --> EI
    EI --> RES --> CON
    RES --> EXP
    R100 -.-> OT
```

## VIEW-L Asset Intelligence migration

Scope: one-time adoption into Core. Sources: DL-52, DL-110, DL-121, DL-158, #222.
Phases: PH-5.

```mermaid
flowchart LR
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    SRC["asset_intelligence.storage v1"]:::native
    INV["Inventory and read-only copy"]:::approved
    MAP["Field and identity mapping"]:::approved
    TGT["Core Asset Record, Asset Device, entities"]:::approved
    VER["Per-Asset verification"]:::approved
    COEX["Coexistence: predecessor keeps running"]:::approved
    RET["Retirement by household choice"]:::approved
    SRC --> INV --> MAP --> TGT --> VER --> COEX --> RET
```

## VIEW-M Recovery and removal

Scope: recovery and removal contract (foundation-architecture.md section 14; DEC-04, DEC-05). Sources:
DL-45, DL-92, DL-136, DL-179. Phases: PH-1, PH-7. Revised 2026-12-16.

```mermaid
flowchart TB
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef accepted fill:#cfe2ff,stroke:#0d47a1,stroke-width:3px,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    DEL["Unexpected Merged Place deletion"]:::accepted
    RECR["Recovery record and Repairs issue"]:::accepted
    RESTORE["Restore or permanently remove"]:::accepted
    SNAP["Snapshots of htbw.household and htbw.people; never htbw.trust"]:::proposed
    REMOVE["Integration removal"]:::proposed
    GONE["Removed: entry, htbw.household, htbw.people, recovery Store, Core devices, entities, labels, Repairs"]:::proposed
    KEPT["Retained, inert: htbw.trust, governed records, Explainability archive, until retention or DL-136 erasure"]:::proposed
    REINST["Reinstall: nothing resurrected; Owner adopts or erases retained history"]:::proposed
    NAT["Preserved: native Areas, Floors, Labels, People, other devices, App, appliance and Asset Intelligence data"]:::native
    DEL --> RECR --> RESTORE
    SNAP --> RECR
    REMOVE --> GONE
    REMOVE --> KEPT
    REMOVE --> NAT
    KEPT --> REINST
```

## VIEW-N Deployment and operations

Scope: developer path versus product path. Sources: AGENTS.md, scripts/deploy-to-ha.ps1, #224.
Phases: all.

```mermaid
flowchart LR
    classDef impl fill:#d4edda,stroke:#2e7d32,color:#000
    classDef native fill:#eeeeee,stroke:#616161,color:#000
    WIN["Windows: Git, Ruff, mypy, deploy script"]:::impl
    WSL["WSL2: HA pytest harness only"]:::impl
    CI["GitHub CI: Integration, Node, App, Validate"]:::impl
    DEV["HA-DEV: Owner runtime validation"]:::native
    PROD["HA-Prod: read-only"]:::native
    WIN --> CI
    WSL -.->|"test results"| WIN
    WIN -->|"deploy-to-ha.ps1, dry run first"| DEV
    WIN -.->|"never"| PROD
```

## VIEW-O Release 1.0 to 3.0 evolution

Scope: consolidated release mapping derived from existing governed decisions (DEC-01; PROPOSED, not
approved). Sources: [release-reconciliation.md](release-reconciliation.md); Owner release direction
2026-12-15; DL-50, DL-80, DL-81, DL-83, DL-131, DL-153. Phases: PH-0 to PH-9. Counts are capabilities.

```mermaid
flowchart LR
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    R1["Release 1.0: 20 R1-FOUNDATION + 34 R1-COMMITTED"]:::proposed
    DEP["R2-DEPENDENCY built in 1.0: CAP-162 IF-11 boundary"]:::proposed
    R2["Release 2.0: CAP-160 Extended Intelligence, CAP-165 Advanced Analytics"]:::proposed
    R3["Release 3.0: no commitment; extension point CAP-153 Editions"]:::proposed
    EXC["Excluded from V1, unplaced: CAP-034, 083, 151, 152"]:::unresolved
    OPEN["UNVERIFIED or CONFLICTING: CAP-010, 112, 150, 180; UNASSIGNED CAP-161"]:::unresolved
    EXPL["EXPLORATORY: CAP-163 directional families"]:::unresolved
    R1 --> DEP --> R2
    R1 -->|"versioned interfaces, Edition model"| R3
    EXC -.->|"DEC-22"| R2
    OPEN -.->|"DEC-03, DEC-05, DEC-22, DEC-11"| R1
    EXPL -.-> R2
```

## VIEW-P Development dependency map

Scope: work-package prerequisites and decision gates on the critical path (development-plan.md section
5). Revised 2026-12-16: DEC-24 (Foundation approval) gates WP-13; the proposed Foundation sequence is
foundation-architecture.md section 20. Sources: [work-packages.json](registers/work-packages.json). Phases: PH-0 to PH-8.

```mermaid
flowchart LR
    classDef proposed fill:#fff3cd,stroke:#e65100,stroke-dasharray:4 4,color:#000
    classDef unresolved fill:#f8d7da,stroke:#b71c1c,stroke-dasharray:2 2,color:#000
    classDef approved fill:#ffffff,stroke:#0d47a1,stroke-dasharray:5 3,color:#000
    D03["DEC-03 persistence"]:::unresolved
    WP13["WP-13 persistence move"]:::proposed
    WP15["WP-15 Slice 2 review"]:::approved
    WP20["WP-20 People Slice 3"]:::approved
    WP21["WP-21 consent"]:::approved
    WP23["WP-23 Identity fusion"]:::approved
    WP24["WP-24 policy and grants"]:::approved
    WP83["WP-83 Reasoning authorization"]:::unresolved
    WP91["WP-91 runtime matching"]:::approved
    D09["DEC-09 storage evaluation"]:::unresolved
    WP30["WP-30 Explainability store"]:::unresolved
    WP31["WP-31 Decision Trace"]:::approved
    WP40["WP-40 Truth"]:::approved
    WP41["WP-41 automation interfaces"]:::unresolved
    WP80["WP-80 IF-11 boundary, Release 1.0"]:::unresolved
    WP50["WP-50 Asset absorption"]:::approved
    WP51["WP-51 AI adoption"]:::approved
    WP60["WP-60 Concierge"]:::approved
    WP61["WP-61 Communication"]:::approved
    WP70["WP-70 Gold and WP-72 removal"]:::approved
    WP81["WP-81 Extended Intelligence, Release 2.0"]:::proposed
    D01["DEC-01 and DEC-23"]:::unresolved
    D24["DEC-24 Foundation architecture approval"]:::unresolved
    D03 --> D24
    D09 --> D24
    D24 --> WP13 --> WP15 --> WP20 --> WP21 --> WP23 --> WP24 --> WP60 --> WP61 --> WP70
    WP24 --> WP83
    WP23 --> WP91
    D09 --> WP30 --> WP31 --> WP40 --> WP41
    WP31 --> WP80
    WP31 --> WP60
    WP13 --> WP50
    WP40 --> WP50 --> WP51
    D01 -.->|"before PH-2 commitments and PH-3 design"| WP30
    WP80 --> WP81
    WP60 --> WP81
```

