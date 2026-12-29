# Home Assistant Boundary

> **Document status: Canonical.**
> Governed by the Home Assistant First principle (P21) in [principles.md](principles.md).

---

## Position

**HTBW extends Home Assistant. HTBW does not compete with Home Assistant.**

Home Assistant is the initial reference platform. The HTBW framework itself remains vendor-agnostic
and must be able to assess and describe homes built on other platforms.

> **DL-153 (2026-11-10).** In current terms: **Home Assistant supplies Layer 0 Foundation** for
> **BehavesWell Core, Home Assistant Edition**, the current and only edition. BehavesWell Core extends
> Home Assistant and does not replace it; Home Assistant remains authoritative for its native concepts,
> registries, interaction patterns, and platform mechanics. The **BehavesWell Framework** (six stages)
> is platform-neutral. Another platform could supply Layer 0 only through a separately governed edition;
> none is authorized, and none is claimed to satisfy the Foundation contract. See
> [adr-behaveswell-framework-foundation-core-edition-and-context-identity.md](adr-behaveswell-framework-foundation-core-edition-and-context-identity.md).

---

## Home Assistant First

Before introducing any new model, storage mechanism, workflow, configuration system, UI concept,
registry, or architectural construct:

1. Review official Home Assistant documentation.
2. Review official Home Assistant developer documentation.
3. Review official Assist and Voice Assistant documentation.
4. Determine whether Home Assistant already provides a documented pattern.

Prefer Home Assistant primitives whenever they appropriately represent the requirement.

An HTBW extension is justified **only** when Home Assistant cannot practically represent the required
information. The justification belongs in an ADR or in
[../governance/decision-ledger.md](../governance/decision-ledger.md).

> **DL-175 (2026-12-10, Owner directive).** Every material deviation from native Home Assistant
> development standards (architecture, supported APIs, registries, components, interaction patterns)
> needs explicit Owner approval for the individual use case before implementation. The procedure is the
> Native-First Deviation Approval Gate in
> [../governance/home-assistant-distribution-and-quality-standard.md](../governance/home-assistant-distribution-and-quality-standard.md)
> §6.2.

### Current-state acquisition and refresh (DL-59)

Verified against official Home Assistant developer documentation:

| Claim | Finding | Proves | Does not prove |
|---|---|---|---|
| Entity update model | An entity either **polls** (`should_poll` true; Home Assistant asks for a value on an interval) or **pushes** (`should_poll` false; the integration calls `schedule_update_ha_state()` when its own event occurs) | Two distinct, integration-declared update mechanisms exist | That any given entity supports a forced new physical reading |
| `available` property | `bool`, default `True`, "indicate if Home Assistant is able to read the state or control the underlying device" | `available`/`unavailable` is an authoritative platform signal | That an *available* entity's value is freshly measured |
| `homeassistant.update_entity` action | "Forces one or more entities to refresh their data right away" | A native, documented refresh request mechanism exists | That the request produces a new physical observation, or that every integration honours it identically |
| `last_changed` / `last_updated` | Standard state-object timestamps (last value change; last time the state was written, even unchanged) | HA already timestamps state transitions | A universal "current vs. historical" field — no such generic distinction exists platform-wide |

**Burden of proof discharged**: no universal forced-refresh capability is claimed. Per-integration
refresh support must be individually verified before Truth relies on it; push-only, event-driven, and
advertisement-based integrations (BLE proximity, PIR motion, doorbell events) are not assumed to support
one. See `truth.md`, *Fact Validity and Current-State Evaluation (DL-59)*.

### Same-purpose environmental aggregation (DL-62)

Verified against official Home Assistant integration documentation, evaluated for **OD-17**:

| Helper | What it computes | Combines multiple entities? | Preserves per-source provenance? | Satisfies the Truth Fact contract? |
|---|---|---|---|---|
| **Statistics** | A statistical characteristic (`mean`, `median`, `change`, `count`, and others) of **one source sensor's own history** over a sampling window | **No** — one entity only | Not applicable — single source | An executor/provider for a single-source time-window derivation, never a same-purpose multi-sensor combination |
| **Filter** | A signal-processing algorithm (`lowpass`, `outlier`, `range`, moving average) smoothing **one source sensor's own** noisy readings | **No** — one entity only | Not applicable — single source | An executor/provider for single-source noise reduction, never same-purpose aggregation |
| **Min/Max** | `min`, `max`, `last`, `mean`, `median`, `range`, or `sum` **across at least two configured entities of the same unit** | **Yes** | No — reports only the computed value, not which entity produced it | **Discharges DL-30 directly if a genuinely narrow same-purpose aggregation use case is ever accepted** — HTBW invents no bespoke aggregation engine in advance of one |

**Finding**: no native helper combines multiple equivalent sensors *and* preserves the per-source
provenance, coverage, and Truth Confidence a Composite Fact would require — but **DL-62** establishes
that the ordinary Room Environment path never needs one, since Room Configuration selects a single
**Primary Authority** per purpose. Min/Max remains available, unused today, as the burden-of-proof
discharge for any narrow future same-purpose aggregation need, without inventing an HTBW aggregation
algorithm speculatively. See `room-configuration.md`, *Primary Authority is required for the ordinary
path (DL-62)*.

### Provider-derived environmental indicator evidence (DL-62 clarification)

Reviewed against architecture-owner-supplied air-Q product documentation and its Home Assistant entity
exposure — no local implementation of an air-Q integration exists in this portfolio's repositories at
the time of this review; this is external product evidence, not code inspected in-repo.

| air-Q entity family | Classification | Basis |
|---|---|---|
| Temperature, Humidity, CO2, CO, NO2, O3, PM1/PM2.5/PM10, Pressure, Noise/Max Noise, VOC, Formaldehyde | **Direct Environmental Measurement** | Reported as the device's own observation of an environmental property |
| Absolute Humidity, Dew Point | **Provider-Derived Environmental Indicator** | Calculated by the device from other measurements; documented as device-calculated, not HTBW-calculated |
| Mold-Free Index | **Provider-Derived Environmental Indicator, trend-based** | air-Q's own documentation states it uses humidity and temperature **trends over a period**, not current values alone — never recreated by HTBW (**DL-30**) |
| Health Index | **Provider-Derived Environmental Indicator** | air-Q's own documentation states it is calculated from provider-selected limit sources and the worst measured variable at a point in time; HTBW does not validate the provider's cited limits |
| Performance Index | **Provider-Derived Environmental Indicator** | air-Q's own documentation states it is a cumulative calculation of provider-attributed performance reductions from environmental loads (e.g. CO2, temperature); never a measurement of a Person |
| Virus Index | **Provider-derived but insufficiently documented** | No sufficient provider documentation was reviewed to state its exact basis; HTBW invents no meaning for it and does not use it for a health, safety, or diagnostic claim |

**Home Assistant First conclusion**: where a provider (air-Q or otherwise) already exposes a
Dew Point, Mold-Free Index, Health Index, Performance Index, or comparable indicator as a native
entity, that entity is preferred over an HTBW-invented equivalent (**DL-30**) — HTBW selects it as a
Primary Authority candidate and reads its current published value; it does not reverse-engineer the
provider's algorithm, and it does not treat the provider's internal inputs as separate HTBW
contributors. See `truth.md`, *Direct measurements and provider-derived indicators are both
Authority-Derived (DL-62 clarification)*.

### Governed conflict resolution (DL-63)

**No native Home Assistant capability performs governed cross-source conflict resolution.** Each
entity publishes its own state independently; Home Assistant does not reconcile disagreeing entities
into one arbitrated value. This burden of proof is straightforward: the absence of a native
reconciliation capability is the residual HTBW owns as **DL-63**. **Native state remains independently
authoritative for each entity** — HTBW never rewrites a native entity's state to reflect a conflict
outcome, and a genuine Truth conflict's published outcome (reduced confidence, unresolved, or
`unknown`) exists only as a Truth Fact, never as a second copy of, or edit to, native state. See
`truth.md`, *Genuine Truth Conflict (DL-63)*.

### Issue #146 verification pass (2026-10-06)

Evidence produced against the Issue #146 verification backlog. **This section records verification
outcomes only. No architecture decision is made here, no ownership boundary changes, and no open
decision is closed.** Home Assistant Core source was consulted under the Issue #146 authority order
(official documentation first, source only where documentation was insufficient), pinned to
`home-assistant/core` commit
[`c571d9d3a96e6fda0a23e754ca0f2906ae63ee84`](https://github.com/home-assistant/core/commit/c571d9d3a96e6fda0a23e754ca0f2906ae63ee84)
(`dev` branch, fetched 2026-10-06) — not a tagged release, so re-confirm against the deployed stable
release before treating any version-sensitive detail as permanent.

#### Storage helper mechanism (item 1, 2026-10-06)

| DL-30 element | Finding |
|---|---|
| Capability evaluated | `homeassistant.helpers.storage.Store` |
| Source | `homeassistant/helpers/storage.py`, class `Store` (`async_save`, `async_delay_save`, `async_load`, `_async_write_data`, `async_remove`), home-assistant/core commit `c571d9d3a96e6fda0a23e754ca0f2906ae63ee84` |
| Constitutional requirement served | OD-01 (governed-record persistence shape) |
| Verified | Persists versioned JSON under `.storage/<key>` inside the Home Assistant config directory; `async_save` writes immediately, `async_delay_save` debounces; `atomic_writes=True` uses `write_utf8_file_atomic`; schema migration via `_async_migrate_func` keyed on `version`/`minor_version`; on JSON corruption the file is renamed to `<path>.corrupt.<timestamp>`, a Repairs issue (`storage_corruption_<key>_<timestamp>`, `IssueSeverity.CRITICAL`) is raised, and load returns `None` — never a silent crash or silent data loss; `async_remove()` deletes the file outright, but is called only by the owning integration's own code, never by a documented resident-facing action |
| Remaining gap | Not established whether `.storage/` content is covered by Home Assistant's native Backup feature; not established whether a Store-backed file is ever presented to a resident as removable configuration (a **config entry** is documented as user-removable — a *different* native object, and must not be conflated with a Store file) |
| Why a lower layer cannot satisfy it | HTBW requires an explicit, documented durability and removability classification before treating any persistence mechanism as satisfying OD-01; an unverified assumption would violate this issue's own standing rule |

**Does not discharge OD-01.** Narrows it: the mechanism's durability, versioning, and failure-handling behaviour are now evidenced; backup coverage and removable-configuration framing remain open. See `connected-storage.md` for the corresponding narrowing note.

#### Floor registry (item 2, 2026-10-06) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | `homeassistant.helpers.floor_registry.FloorRegistry` |
| Source | `homeassistant/helpers/floor_registry.py` (`async_create`, `async_update`, `async_delete`, `async_reorder`, `async_get_floor`, `async_get_floor_by_name`, `async_get_floors_by_alias`, `async_list_floors`, `EVENT_FLOOR_REGISTRY_UPDATED`), commit `c571d9d3a96e6fda0a23e754ca0f2906ae63ee84`; `https://contributors.home-assistant.io/core/integrations/area-registry/` (official, current) |
| Constitutional requirement served | OD-10 (scope hierarchy; whether Floors are first-class) |
| Verified | Full read and CRUD API exists for integrations; every create/update/delete/reorder fires `EVENT_FLOOR_REGISTRY_UPDATED` with `{action, floor_id}` on the event bus, so an integration may observe Floor registry changes without polling; **a Floor does not hold a membership list** — each Area registry entry instead carries its own `floor_id`, so "which Areas belong to this Floor" is answered by querying Areas, not the Floor registry |
| Remaining gap | None for the literal item-2 question (read, membership, change-notification) |
| Why a lower layer cannot satisfy it | Not applicable — native capability fully discharges the burden |

**Discharges item 2 of Issue #146.** Does not itself decide OD-10 (#135), which retains its own governance question (whether Floors should be first-class scope) independent of this capability finding.

#### Label registry (item 4, 2026-10-06) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | `homeassistant.helpers.label_registry.LabelRegistry` |
| Source | `homeassistant/helpers/label_registry.py` (`async_create`, `async_update`, `async_delete`, `async_get_label`, `async_get_label_by_name`, `async_list_labels`, `EVENT_LABEL_REGISTRY_UPDATED`), commit `c571d9d3a96e6fda0a23e754ca0f2906ae63ee84` |
| Constitutional requirement served | OD-68 (managed label projection mechanism) |
| Verified | Full read/CRUD API mirroring the Floor registry pattern; every mutation fires `EVENT_LABEL_REGISTRY_UPDATED` with `{action, label_id}`; **assignment is held on the assignable object's own registry entry**, not on the label — confirmed for the Area registry (`labels: set[str]`, per the official Area registry page). Device and Entity registry assignment was reasoned by the same registry architecture but **not independently re-fetched this session** |
| Remaining gap | Device-registry and Entity-registry `labels` fields were not independently re-verified this session (reasoned by pattern only) |
| Why a lower layer cannot satisfy it | Not applicable for the Area case; the Device/Entity case is a small residual verification, not a burden-of-proof failure |

**Discharges item 4 of Issue #146** for create/read/update/delete and for Area assignment. Does not decide OD-68's own naming/seeding/reconciliation question.

**Addendum (2026-11-03):** Device-registry `labels` independently confirmed via current official documentation (`contributors.home-assistant.io/core/integrations/device-registry/`, Device properties table: *"`labels` — The labels of the device"*). **Discharges the Device-registry residual.** Entity-registry `labels` remains reasoned by the same registry architecture pattern but was not independently re-fetched this pass — a small, non-blocking residual, since OD-68's own naming/seeding question is unaffected either way.

**Closure update (2026-11-06).** OD-68 is closed, **accepted as DL-150** (Issue #141, formal acceptance review PASS). An Asset's native backing is a Device (`asset.md`, Native representation), so the verified Device-registry `labels` assignment above is the only assignable-target capability OD-68's mechanism required; the Entity-registry residual remains unaffected and non-blocking. The naming, stable-identification, idempotent-seeding, collision-handling, versioning, retirement, and reconciliation mechanism itself is recorded in [adr-managed-label-projection-mechanism.md](adr-managed-label-projection-mechanism.md), not in this verification record — this section records capability verification only, consistent with every other closed-OD note in this document.

#### Automation and script trace retention (item 6, 2026-10-06) — PARTIALLY_VERIFIED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Automation/script execution traces (`trace` component) |
| Source | `homeassistant/components/trace/const.py` (`DEFAULT_STORED_TRACES = 5`, `CONF_STORED_TRACES`, `DATA_TRACE_STORE: HassKey[Store[dict[str, list]]]`), commit `c571d9d3a96e6fda0a23e754ca0f2906ae63ee84`; `https://www.home-assistant.io/docs/automation/troubleshooting/` (official, current) |
| Constitutional requirement served | OD-64 (native behaviour observation), and through it OD-63, OD-65 |
| Verified | Home Assistant retains the **5 most recent traces per automation or script by default**, configurable per-automation via `stored_traces:`; traces are persisted through the **same `Store` helper mechanism as item 1** (`DATA_TRACE_STORE`), so **traces survive a restart** — this corrects the 2026-09-08 review comment's framing, which left retention-across-restart as unverified; official troubleshooting documentation confirms a trace records which condition/action step a run stopped at, the entities/devices/areas an action targeted, and that "View trace" is available only "while Home Assistant still keeps the trace of that run" |
| Remaining gap | Whether trace data is exposed through a **documented, stable integration-facing API**, as distinct from the WebSocket commands the frontend itself uses, is still not established |
| Why a lower layer cannot satisfy it | Retention count and persistence are now native-verified; the cross-integration retrieval contract question is a distinct, still-open sub-question |

**Materially advances item 6.** The non-event case (no trigger → no trace, per the 2026-08-26 Episode 9 review) is unaffected and remains a confirmed negative finding.

#### Long-term statistics as a historical-aggregate source (item 12, 2026-10-06) — PARTIALLY_VERIFIED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Recorder long-term statistics for `sensor` entities |
| Source | `https://contributors.home-assistant.io/core/entities/sensor/#long-term-statistics` (official, current) |
| Constitutional requirement served | OD-35 (historical retrieval and access), resolved as **DL-130** |
| Verified | For `state_class: MEASUREMENT`, Home Assistant compiles **hourly min/max/mean every 5 minutes**; for `TOTAL`/`TOTAL_INCREASING`, it compiles a **sum** on the same cadence. The mechanism and its hourly resolution for a "brightest today"-style query are documented and current |
| Remaining gap | Whether the statistics **retrieval** function reports an unreported interval **coverage gap** explicitly, or silently omits/interpolates it, is **not established** by this citation — this is the constitutionally load-bearing half of item 12 under `temporal-record.md`'s "a reconstruction containing an unreported gap is a defect" |
| Why a lower layer cannot satisfy it | The compilation mechanism is native-verified; the gap-reporting behaviour of the query surface requires a further, separate source check not performed this session |

**Partially discharges item 12.** The gap-reporting question remains open and must not be assumed either way.

#### Already-discharged items with stale cross-references in Issue #146

Four items in Issue #146's own "Remaining questions" list cite an **already-closed** open decision as
the thing they block, and the underlying DL-30 burden for each is **already recorded elsewhere in this
document**:

| Item | Issue #146 cites as blocked | Actual status | Where already recorded |
|---|---|---|---|
| 5 — Presentation attestation | #121 (OD-55) | **OD-55 closed as DL-54** (`decision-ledger.md`, "Notes on the presentation attestation decision") | Per-surface evidence (Sonos, Music Assistant, `assist_satellite`, Roku, Apple TV, LG webOS, UniFi Protect, Companion App, `persistent_notification`) already verified there |
| 7 — Repairs ignore lifecycle | #140 (OD-60) | **OD-60 closed as DL-65** | *Repairs adoption scope (DL-65)*, above in this document — "Ignoring an issue does not delete or resolve it... until the integration deletes it or the resident completes its repair flow" |
| 8 — Assist entity exposure | #103 (OD-59) | **OD-59 closed as DL-66** | *Exposure precedence (DL-66)*, above in this document, which explicitly states the specific read/observe mechanism "remains a per-implementation DL-30 verification... and does not block this architectural rule" |
| 9 — Conversation custom intents / pre-answer filtering | #133 (OD-62) | **OD-62 closed as DL-69** | *Governed conversational retrieval and command resolution (DL-69)*, above — the documented `async_handle_message(user_input, chat_log)` extension point means a custom Conversation agent is, by construction, the sole author of its own response and therefore the native mechanism for applying any filtering before an answer is produced |

**These four items no longer block anything.** Their continued presence in Issue #146's "Remaining
questions" and "Blocking Status" table is a stale cross-reference, not an open gap — recorded as a
finding, not corrected in the issue body by this document (that correction belongs in the issue
comment, not in canonical architecture text).

### Issue #146 remediation pass (2026-10-06, continued)

Second evidence pass against the same backlog, same authority order (official documentation first,
Core source pinned to commit
[`c571d9d3a96e6fda0a23e754ca0f2906ae63ee84`](https://github.com/home-assistant/core/commit/c571d9d3a96e6fda0a23e754ca0f2906ae63ee84)
only where documentation was insufficient). **No architecture decision is made here.**

#### Storage helper — backup coverage and removability (item 1, continued) — VERIFIED_SUPPORTED / VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether `.storage/` (the `Store` helper's directory) is covered by Home Assistant's native Backup feature, and whether a Store-backed record is ever presented to a resident as independently removable configuration |
| Source | [Common tasks — Backups](https://www.home-assistant.io/common-tasks/general/#backups) (official, current): *"A full backup includes the following directories: `config`, `share`, `addons`..., `ssl`, `media`"*; `Store.path` resolves to `hass.config.path(STORAGE_DIR, key)` i.e. `<config>/.storage/<key>` (`homeassistant/helpers/storage.py`) |
| Verified | **Backup coverage: VERIFIED_SUPPORTED.** `.storage/` lives inside the `config` directory, which a full backup always includes and a partial backup may include by resident selection. **Removability: VERIFIED_NEGATIVE.** Official documentation describes removing an *integration instance* (device + entities) but documents no resident-facing action that independently deletes a Store-backed file; source confirms deletion only happens via `Store.async_remove()`, called by the owning integration's own code — never exposed as a resident UI action |
| Remaining gap | None for either sub-question as literally asked |
| Why a lower layer cannot satisfy it | Not applicable — both sub-questions are now discharged |

**Fully discharges item 1's two named sub-questions.** OD-01 (#76) residual is now narrowed to the semantic-meaning question already recorded in the first pass (resident-vs-automation attribution, absent-value state, provenance/version identity, declared retention, policy governance) — none of which a lower layer (Store, or Backup) can supply, which is why HTBW's own governed-record layer remains justified for *that* residual specifically.

#### Native Room/Area proximity for portable surfaces (item 3) — VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a documented native capability resolves a portable interaction surface (phone, wearable, companion device) to **Area or Room granularity** |
| Source | [Private BLE Device](https://www.home-assistant.io/integrations/private_ble_device/) (official, current): *"it can also tell you an estimated distance to the nearest Bluetooth dongle or proxy and its signal strength"*; [Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) (official, current): each scanner (adapter or proxy) has its own assigned Area, visible under **Settings > Connectivity > Bluetooth > Adapters** |
| Verified | **VERIFIED_NEGATIVE.** The only documented portable-device proximity capability is *home/away* plus *distance-to-nearest-scanner*. Home Assistant documents no capability that itself resolves this to a Room/Area value. A per-scanner Area assignment exists as a separate, independent fact; Home Assistant does not combine "nearest scanner" with "that scanner's Area" into a stated, supported device-location output |
| Remaining gap | None — this is a clean documented negative, not an absence-of-documentation case |
| Why a lower layer cannot satisfy it | Not applicable to this ruling; no replacement design is proposed here (none is authorized) |

**Household-level presence, GPS zones, and home/not-home state were explicitly excluded from this finding**, per Issue #146's own instruction — they were not treated as Room-level evidence at any point in this evaluation. **Discharges item 3.** **Resolved — OD-73 / DL-113**: the negative finding conclusively discharges DL-30 for native portable Room/Area location; HTBW does not compute Room/Area granularity itself from the raw primitives (nearest-scanner distance + per-scanner Area) — that computation is permanently rejected as a Truth-owned inference Foundation may never consume (rule 6), independent of whether Home Assistant ever documents the combination natively.

#### Automation and script trace retrieval — public contract (item 6, continued) — VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether trace data has a documented, stable, **integration-facing** retrieval contract, as distinct from internal or frontend-only access |
| Source | `homeassistant/components/trace/websocket_api.py` and `homeassistant/components/trace/__init__.py`, commit above |
| Verified | **VERIFIED_NEGATIVE.** Every trace-retrieval command (`trace/get`, `trace/list`, `trace/contexts`, plus all debug/breakpoint commands) is registered exclusively via `@websocket_api.websocket_command` and `@websocket_api.require_admin` — an admin-only, frontend-facing WebSocket contract. The component's own public export list (`trace/__init__.py` `__all__`) is exactly `CONF_STORED_TRACES`, `TRACE_CONFIG_SCHEMA`, `ActionTrace`, `async_store_trace` — the retrieval functions (`async_get_trace`, `async_list_traces`, `async_list_contexts`, all in a private `.util` module) are **not** part of that export list |
| Remaining gap | None for the public-contract question |
| Why a lower layer cannot satisfy it | Not applicable — the negative finding is itself the discharge |

**Retention, continued.** Traces are saved to the `Store` helper (`DATA_TRACE_STORE`, key `trace.saved_traces`) only at `EVENT_HOMEASSISTANT_STOP` — confirming the 2026-10-06 first-pass finding that traces survive a graceful restart, via the same mechanism as item 1. **Fully discharges item 6**: retention duration (5, configurable) and persistence mechanism were established in the first pass; this pass establishes that no stable public integration-facing retrieval API exists. A custom integration reading trace data today would be depending on an explicitly internal module, which this document records as **unsupported for that purpose**.

#### Long-term statistics — missing-interval behaviour (item 12, continued) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether `statistics_during_period` (the native statistics retrieval function) explicitly reports missing intervals, returns absent buckets, silently omits intervals, interpolates, or leaves gap interpretation to the consumer |
| Source | `homeassistant/components/recorder/statistics.py`, functions `statistics_during_period`, `_statistics_during_period_with_session`, `_sorted_statistics_to_dict`, commit above |
| Verified | **VERIFIED_SUPPORTED, for the "silently omits / leaves gap interpretation to the consumer" outcome.** The result is built by querying only the rows that actually exist for the requested window; `_sorted_statistics_to_dict` pre-seeds each requested `statistic_id` with an empty list, then appends only the DB rows found — there is **no synthetic row, no null placeholder, and no interpolation** for a period with no compiled data. A caller must detect a gap itself by comparing each returned row's `start`/`end` against the expected cadence; Home Assistant performs no gap detection or reporting on the caller's behalf. Separately, `compile_missing_statistics` self-heals **compilation** gaps caused by a restart, up to the recorder's `keep_days` window — but a source entity that was itself unavailable during a period produces a genuine, permanently uncompiled gap that is never backfilled or flagged |
| Remaining gap | None for the gap-reporting question itself |
| Why a lower layer cannot satisfy it | Confirms the `temporal-record.md` concern directly: if HTBW uses native statistics as a historical-aggregate source, **HTBW must perform its own gap detection and reporting on top of the raw rows** — native statistics provides none. **Resolved by DL-130 (OD-35)**: this self-detection obligation is now an explicit structural requirement of Historical Retrieval's gap model, owned by Explainability's assembly step |

**Fully discharges item 12.** No differences among statistic types were found that change this answer — `MEASUREMENT` (min/max/mean) and `TOTAL`/`TOTAL_INCREASING` (sum) rows are built through the same row-presence-only logic.

#### Context and actor-attribution propagation (item 13, continued) — VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Which actor/origin fields on `Context`, `Event`, `State`, and `ServiceCall` are guaranteed, conditionally present, propagated, synthesized, lost, or internal-only |
| Source | `homeassistant/core.py`, classes `Context`, `Event`, `State`, `ServiceCall`, `EventBus`, `ServiceRegistry`, commit above |
| Verified | **VERIFIED_NEGATIVE for a hidden or undocumented resolved-actor field; exhaustive field classification otherwise VERIFIED_SUPPORTED.** `Context.__slots__` is exactly `(id, parent_id, user_id, origin_event)` — a complete, closed set, confirmed directly from the class definition. Every `Event`, `State`, and `ServiceCall` carries a `Context` (auto-created with a fresh id when none is supplied) |
| Classification | **Guaranteed:** `context.id` (always a valid ULID, every Event/State/ServiceCall). **Conditionally present:** `context.user_id` (only non-`None` when an authenticated Home Assistant user initiated the action chain — e.g. a logged-in person's UI action; automation- and script-originated calls routinely carry `user_id=None`); `context.parent_id` (only set where the firing code explicitly constructs a child context — chaining behaviour itself lives in `helpers/script.py`/`components/automation`, consistent with, but not re-verified against, this document's existing `OD-38` correlation note). **Synthesized:** none — nothing in `core.py` computes or guesses an actor; `user_id` is passed through verbatim or absent. **Lost / internal-only:** `Context.origin_event` — present on the Python object but explicitly excluded from `_as_dict()`/`as_dict()`, so it is never serialized to WebSocket, REST, the recorder, or any consumer outside the exact same in-process Python object reference |
| Remaining gap | Automation-side parent-context chaining was reasoned from the existing boundary note, not independently re-verified against `helpers/script.py` source this session |
| Why a lower layer cannot satisfy it | Confirms, with an exhaustive source-level field list rather than a documentation-absence inference, that **no native mechanism maps `user_id` (an authenticated Home Assistant user) to an HTBW-resolvable Person**, and no undocumented fifth field exists to carry one |

**Fully discharges item 13's core question** (whether an undocumented native actor-resolution field or extension point exists): it does not. **Still open:** whether `parent_id` chaining, independently re-verified at the automation/script layer, is sufficient evidence for OD-38's own correlation-strategy decision — that re-verification is a small residual, not a blocker to this item's own terminal status.

#### Voice pipeline native capability — Step A (item 11) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Satellite/pipeline voice activity detection (VAD), wake-word engine configuration, per-Room media-player-state availability, and documented Assist pipeline extension points |
| Source | [Assist pipelines](https://contributors.home-assistant.io/core/internals/assist-pipelines/) (official developer docs, current); [The Home Assistant approach to wake words](https://www.home-assistant.io/voice_control/about_wake_word/) (official, current) |
| Verified | **Wake word:** three engine families documented — openWakeWord (server-side default), microWakeWord (on-device, ESP32-S3 class and Android Companion App), Porcupine (29 words, alternative). Per-satellite wake word is user-selectable ("Users can pick per configured voice assistant what wake word to listen for"). **VAD:** two distinct, both documented — client-side VAD ("Clients should avoid unnecessary audio streaming by using a local voice activity detector") and Home Assistant's own internal VAD, which extends the wake-word timeout while speech continues; the pipeline additionally emits explicit `stt-vad-start`/`stt-vad-end` events with millisecond-relative timestamps marking a voice command's observed start and end. **Audio-enhancement configuration** (closest documented analogue to "sensitivity"): `noise_suppression_level` (0–4), `auto_gain_dbfs` (0–31), `volume_multiplier`, all documented `input` fields of the `wake_word` pipeline stage. **Pipeline extension points:** the four-stage sequence (`wake_word` → `stt` → `intent` → `tts`) is run via the documented `assist_pipeline/run` WebSocket command with a full documented event stream (`run-start`/`run-end`, per-stage start/end events) and a complete documented error-code taxonomy (`wake-engine-missing`, `wake-word-timeout`, `stt-no-text-recognized`, etc.) |
| Remaining gap | Per-Room `media_player` state availability was not re-fetched this session; it is already established via this document's existing Area/entity-registry evidence (an entity's Area assignment makes its state queryable per-Room) and `truth.md`'s existing acceptance of *"the television is in use"* as a Fact |
| Why a lower layer cannot satisfy it | Not applicable — Step A is a native-capability inventory, not a justification for building anything |

**Discharges Step A of item 11's A–F sub-evaluation.** Steps B–F remain outstanding; Step B specifically requires real household measurement and is addressed by the Track B protocol delivered with this pass (see Issue #146 comment).

### Issue #146 Item 11 Steps B–F — production evidence pass (2026-11-03)

Evidence produced against the attached Reference Home production workspace (`P:\`, Home Assistant
**2026.10.4**, independently confirmed from `.HA_VERSION`), conducted entirely as **Production-read,
no Production write** discipline: a local, temporary, read-only copy of the Recorder database was
made solely to avoid holding a live SQLite connection open over the SMB share, was queried for entity
**state values and timestamps only** (never transcript, audio, or biometric content), and was deleted
immediately after this analysis. No Production file, pipeline, automation, helper, wake word, or
sensitivity setting was modified. **This section records verification outcomes only. No architecture
decision is made here, no ownership boundary changes, and no open decision is closed.**

#### Governed protocol search (prerequisite to Step B)

The 2026-10-06 remediation comment on Issue #146 states that *"a complete, bounded, Tom-executable
validation protocol... has been produced and is available in the session record"* for Step B. A
repository-wide search for a durable, committed protocol document (as distinct from a chat-session
description) found **none** — `performance-aware-voice-processing-specification.md` names
*"false activation rate"* only as a future measurable metric concept, never a protocol. **The
previously referenced protocol was not durably available in the repository.** Per this issue's own
governance standard, the minimum validation procedure directly supported by Issue #146's own
already-stated requirements is reconstructed below, rather than invented: observation unit —
one `assist_satellite` entity, deduplicated state transition (`idle`/`unavailable` → `listening` →
...); window boundary — a `listening`-initiated run, bounded by the next `idle`/`unavailable`
transition; native evidence fields captured — satellite entity, Room (via Area registry), state
sequence reached, timestamp, and the same-Room `media_player`/occupancy state at run start; fields
explicitly **not** captured — audio, transcript text, or biometric content, none of which Recorder
holds for this evidence class in any case (Assist Debug, the only component holding transcript-
adjacent detail, is in-memory-only per item 14 and was not queried).

#### Step B — production false-activation baseline (item 11, Primary Bedroom / Kitchen / Den)

| DL-30 element | Finding |
|---|---|
| Capability evaluated | `assist_satellite` entity state history for the Primary Bedroom, Kitchen, and Den voice satellites (Home Assistant Voice / ESPHome), cross-referenced with same-Room `media_player` and occupancy `binary_sensor` state |
| Source | Reference Home production Recorder database (`P:\home-assistant_v2.db`), read-only, local temporary copy, deleted after analysis; `P:\.storage\core.area_registry`, `core.entity_registry`, `core.device_registry` for Room/entity resolution |
| Evidence coverage | **Exactly the Recorder's own retention window, evidenced directly, not assumed**: state rows for all three satellites span **2026-10-24 to 2026-11-03** (≈10.1 days), consistent with Recorder's documented default `purge_keep_days` (10). No evidence exists, and none is claimed, outside this window. Wake-word-only and completed-pipeline activations are directly distinguishable from the entity's own documented state values (`listening`, `processing`, `responding`, `idle`, `unavailable`) — no inference was required. Media-player state at activation is fully recoverable per Room for every event. Raw audio, transcript text, and biometric content are not present in this evidence source at all |
| Measured result | **Den**: 25 `listening`-initiated runs — 16 reached `responding` (completed), 1 reached `processing` only, 8 never progressed past `listening` (incomplete). **Kitchen**: 8 runs — 5 completed, 0 processing-only, 3 incomplete. **Primary Bedroom**: 32 runs — 19 completed, 0 processing-only, 13 incomplete. **Cross-referencing the 24 incomplete (`listening`-only) runs against same-Room media-player and occupancy state at the run's own start**: Den 6/8 coincided with active (`playing`) media and detected occupancy; Kitchen 1/3; Primary Bedroom 5/13 (plus 2 further Primary Bedroom runs with media `playing` but occupancy `off`, most plausibly a scheduled/remote playback with the occupancy sensor's own detection boundary not engaged). The remainder of the no-media incomplete runs (Den 1, Kitchen 2, Primary Bedroom 6) occurred with occupancy **detected** (a person present, no media active) — **these are not false activations by any definition in this issue's own taxonomy; they are incomplete genuine interactions** (wake word recognized, pipeline not completed — indistinguishable, from this evidence alone, among VAD timeout, the person stopping mid-utterance, or declining to continue). Exactly **3 runs** (Den 1, Primary Bedroom 2) coincided with **neither** active media **nor** detected occupancy, and remain genuinely unclassifiable from available native evidence |
| Completeness limitations | Ten-day window only (Recorder's own retention ceiling — a longer baseline would require either a longer-retained export or repeated future sampling); only `media_player` and occupancy `binary_sensor` Facts were cross-referenced — other contradicting-evidence sources (for example a concurrent spoken-conversation Fact, if one existed) were not queried this pass; wake-word-engine-internal confidence scoring, if any exists as a per-event value, was not queried (Step A already establishes the engine families only, not a per-event score) |
| Why a lower layer cannot satisfy it | Not applicable — this is a measurement, not a capability gap |

**No false-activation rate is calculated or reported as a rate.** Issue #146's own denominator is "a `listening`-initiated run" (now operationally defined above for the first time, in the absence of the originally referenced protocol); the **numerator** for "false activation" specifically (wake triggered by non-human/media audio, as distinct from a genuine but incomplete human interaction) **cannot be established from this evidence alone** for any of the 24 incomplete runs, because media presence and occupancy are each independently *consistent with*, never *proof of*, cause. What is reported instead, honestly, is the exact distribution above.

#### Step C — native-first contradiction hypothesis (item 11)

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether active media playback in the applicable Room, evaluated as Truth's already-accepted *"the television is in use"*-class Fact, correlates with incomplete (`listening`-only) activations more than with completed ones — the `media playback as contradicting evidence` hypothesis under **DL-38 F6** |
| Source | Same Recorder evidence as Step B, read-only, retrospective |
| Verified | **A measured association, not a causal claim.** Completed (full `listening→processing→responding`) runs coincided with active media playback in **3/16 (Den), 0/5 (Kitchen), 3/19 (Primary Bedroom)** cases. Incomplete (`listening`-only) runs coincided with active media playback in **6/8 (Den), 1/3 (Kitchen), 5/13 (Primary Bedroom)** cases — a markedly higher rate in every Room that had any incomplete runs at all. **This is retrospective, read-only reclassification of already-recorded native evidence, never a live native-capability intervention** — the Reference Home's existing configuration does not itself gate or suppress a voice interaction on concurrent media state, so this finding characterizes what the evidence shows, not what the deployed pipeline currently does with it |
| Remaining gap | Whether Home Assistant 2026.11 supplies any new native capability materially affecting this hypothesis or its future measurement: **none found.** The 2026.11 beta's voice-adjacent and explainability-adjacent additions (the Activity panel's **Triggered by** filter, **Action history**, and trace cross-linking — see the revalidation sweep below) are UI presentations of already-existing `Context` fields and do not add a new wake-word, VAD, or media-correlation capability |
| Why a lower layer cannot satisfy it | Not applicable — this is a measurement of an already-available, already-governed Fact (media playback), not a gap |

**The hypothesis is supported as an association for this household's 10-day window, and is not overstated as causation.** Where DL-38 F6 / OD-19 contradicting-evidence treatment is applied to a voice interaction evaluated while Room media is active, it would already explain the majority of this Room's incomplete activations without any new HTBW capability.

#### Step D — measured residual (item 11)

After applying only native capability (media-playback and occupancy Facts, both already-accepted Truth evidence, requiring no new HTBW mechanism) to the Step B evidence: of **65** total `listening`-initiated runs across the three Rooms over the ten-day window, **12** incomplete runs are already explainable as coinciding with active media (Step C), a further **9** incomplete runs coincide with detected occupancy and no media (ordinary incomplete human interactions, not a false-activation concern at all), and **3** runs remain genuinely unexplained by any native evidence queried this pass. **The residual is small (3 of 65 total interactions, ≈4.6%, over a single ten-day window at one household) and is reported exactly as measured — it is not rounded into a rate, extrapolated to a longer period, or treated as representative beyond the evidenced window.** A longer observation window, were one ever required, would need either repeated future sampling before each purge cycle or a separately accepted longer Connected-Storage retention for this specific evidence class — neither is proposed here.

#### Step E — audio-source provenance discriminator justification (item 11)

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a measured governed gap justifies an HTBW-built audio-source provenance discriminator, applying **DL-30** against both current/stable capability and the 2026.11 prerelease evidence reviewed in this pass |
| Verified | **Not justified.** The measured residual (3 of 65 runs, within one short household window) does not demonstrate a governed gap that native capability and already-accepted evidence (media-playback Facts, occupancy Facts, DL-38 F6 contradicting-evidence treatment) cannot practically satisfy for the great majority of cases. Building a discriminator for a 4.6%, single-window, unreplicated residual would be building for an unmeasured problem in substance, precisely what this item's own Step B requirement exists to prevent. Home Assistant 2026.11 (beta, stable tomorrow) introduces no new wake-word, VAD, or media-correlation capability that would change this conclusion either direction |
| Remaining gap | None that justifies new HTBW capability. If the household's own experience later indicates the residual is larger or more disruptive than this ten-day sample suggests, a fresh Step B measurement over a longer or repeated window is the correct next step — never a discriminator built ahead of that evidence |
| Why a lower layer cannot satisfy it | Not applicable — no capability is being built |

#### Step F — result (item 11)

**PASS — HTBW builds nothing.** This is recorded as a successful, complete outcome under **P21**, not an incomplete result. Item 11's non-relaxable constraints are confirmed unaffected: guest access, enrolment, transcription behaviour, Identity assertion states, confidence architecture, and responsibility boundaries were not touched by this measurement, which consumed only entity state metadata already native to the platform.

**Discharges Steps B through F of item 11's A–F sub-evaluation in full.** Item 11 is now completely discharged. The one admissible residual already identified (OD-86 / #174's deferred wake-word-vocabulary sub-question) may now proceed, because item 11 has reported: no HTBW audio-source discriminator is being built, so OD-86 inherits nothing further from it beyond the household-vocabulary-change aspect it was always scoped to.

**Update (2026-11-06, Issue #174 formal acceptance review PASS).** **OD-86 is resolved as DL-143.** The
wake-word sub-question is closed conservatively, preserving this item's own "HTBW builds nothing"
conclusion unchanged: no wake-word ownership, configuration, alias, or compatibility mechanism is
created. See
[adr-vocabulary-change-and-withdrawal-consequences.md](adr-vocabulary-change-and-withdrawal-consequences.md).

### Issue #146 Home Assistant 2026.11 revalidation sweep (2026-11-03)

Performed immediately before the expected Home Assistant 2026.11 stable release (official beta
published 2026-10-28, stable expected 2026-11-04 per the official `home-assistant.io` blog). HA-Prod
runs **2026.10.4** (evidenced, not assumed); 2026.11 remains **prerelease (beta)** as of this review
and is evaluated as such throughout — no finding below treats a 2026.11-only capability as currently
available in HA-Prod, and no finding ignores it merely because HA-Prod has not upgraded.

| Item previously VERIFIED_NEGATIVE / VERIFIED_UNSUPPORTED | 2026.11 prerelease effect |
|---|---|
| 6 — trace retrieval public-API contract | **NO CHANGE.** The beta's *"Follow a trace into the script it called"* feature adds a **frontend-only** `View trace of` link between related runs; the underlying retrieval commands remain the same admin-only, frontend-facing WebSocket contract already found closed. No new public, integration-facing retrieval API is documented |
| 13 — hidden resolved-actor field/extension point | **NO CHANGE.** The beta's *"See what triggered it"* **Triggered by** filter (Activity panel) and the new **Action history** tool both classify and display entries using exactly the already-verified `Context` fields (`id`, `parent_id`, `user_id`) — person, automation/script, or integration (including non-person accounts, explicitly named as "integrations"). Neither feature is described as adding a new field, API, or extension point; both are UI presentations layered on already-existing data, exactly the distinction this issue's own governing standard requires not to conflate with a new programmatic capability |
| 20b — Floor registry creation/documentation | **NO CHANGE.** No dedicated Floor-registry developer-documentation page exists in the 2026.11 prerelease material reviewed; the 2026.11 **Exclude items from a target** feature treats Floors as an existing resident-owned targeting concept, consistent with, and not expanding, the existing finding |
| 20a / 20c — Area / Person creation | **NO CHANGE.** No 2026.11 material reviewed proposes an integration-facing Area or Person creation API |
| 11 (Step A) — voice pipeline native capability | **NO CHANGE.** The official Assist pipelines developer documentation was last updated 2026-10-16, before the 2026.11 beta; no 2026.11 release-note or blog material reviewed describes a wake-word, VAD, or pipeline-extension-point change |
| 10 — confirmation mechanisms | **NO CHANGE.** No 2026.11 material reviewed introduces, documents, or verifies a new Authenticated/Strong-capable confirmation mechanism; **DL-40**'s `Unavailable` outcome continues to apply where none is verified |
| G — Media/Share storage visibility boundary | **NO CHANGE.** 2026.11 adds a new **local-disk** storage *location* (Settings → System → Storage) for backups, media, or shared files; it does not alter the documented Media-versus-Share visibility semantics this document already records |

**No prior VERIFIED_NEGATIVE/VERIFIED_UNSUPPORTED finding is reopened, weakened, or reclassified by this sweep.** Every 2026.11 capability reviewed that touches a previously-closed item is a **resident-facing frontend presentation** of data already classified in this document, never a new integration-facing contract — exactly the distinction this issue's governing instructions required not to conflate.

### Issue #146 voice explainability evidence pass (2026-10-06)

Evidence produced from a live Production incident investigation (October 2026 Voice Explainability
investigation), conducted entirely as Production-read, Development-change discipline — no Production
file, configuration, or data was modified to produce this evidence. Core source consulted under the
same authority order, pinned to the same commit as the passes above,
[`c571d9d3a96e6fda0a23e754ca0f2906ae63ee84`](https://github.com/home-assistant/core/commit/c571d9d3a96e6fda0a23e754ca0f2906ae63ee84).
**This section records verification outcomes only. No architecture decision is made here, no
ownership boundary changes, and no open decision is closed.**

#### Assist Debug run storage, retention, and cross-system correlation (item 14) — VERIFIED_SUPPORTED / VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | The Assist Debug run record shown under Settings → Voice assistants → Assistant → Debug, and the two WebSocket commands (`assist_pipeline/pipeline_debug/list`, `assist_pipeline/pipeline_debug/get`) that supply it |
| Source | `homeassistant/components/assist_pipeline/run.py` (`PipelineRun.__post_init__`, `STORED_PIPELINE_RUNS = 10`, `LimitedSizeDict`), `homeassistant/components/assist_pipeline/websocket_api.py` (`websocket_list_runs`, `websocket_get_run`), commit above |
| Verified | **Storage location: in-memory only, `hass.data`.** A Debug run is held in `pipeline_data.pipeline_debug[pipeline_id][run.id]`, a `LimitedSizeDict(size_limit=STORED_PIPELINE_RUNS)` keyed by a fresh ULID (`PipelineRun.id`) generated per run — **not `.storage`, not Recorder, not browser storage**. **Retention: `STORED_PIPELINE_RUNS = 10` per `pipeline_id`**, pure count-based FIFO eviction, no time-based rule. **Restart behaviour: VERIFIED_NEGATIVE for survival.** No `Store`/`.storage` write path exists anywhere in the run-debug code path (the component's only `Store` usage, `PipelineStorageCollection`/`PipelineStore`, persists Pipeline **configuration** — engines, languages, name — never run or event history), so a restart (or the process ending for any reason) destroys every held Debug run unconditionally. **Retrieval keys: only `pipeline_id` + `pipeline_run_id`.** `conversation_id` and `satellite_id` are recorded *inside* a retrieved run's own `RUN_START` event payload, never as an independent lookup key, and **no lookup by Recorder `context_id`, by timestamp, or by Home Assistant Context exists at all** |
| Remaining gap | None for the literal storage/retention/retrieval question |
| Why a lower layer cannot satisfy it | Confirms, from source rather than documentation absence, that Assist Debug is categorically **ephemeral operational evidence** — it directly evidences the problem framed by **OD-38** (no durable correlation identifier strategy) and **OD-64** (which platform-supplied execution evidence HTBW may reference, and its retention) rather than solving either |

**Discharges item 14.** Does not itself decide OD-38 or OD-64; narrows both with a verified negative (no persistence, no cross-system key) that either decision must account for rather than assume.

#### Recorder and Assist Debug use separate identity systems, with no native correlation (item 15) — VERIFIED_NEGATIVE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a documented or source-verified mechanism maps a Recorder `context_id` to an Assist Debug `pipeline_run_id`, `conversation_id`, or `satellite_id`, or the reverse |
| Source | `homeassistant/components/assist_pipeline/run.py` (`PipelineRun.context: Context`, `PipelineRun.start()`), `homeassistant/core.py` (`Context.__slots__`), commit above; a real Production incident reconstruction correlating a Recorder `context_id` burst with an Assist satellite's `listening`/`processing`/`responding`/`idle` state sequence |
| Verified | **VERIFIED_NEGATIVE for a native mapping.** `PipelineRun.context` is a real `homeassistant.core.Context`, created once per run and propagated to any service call the run's intent handling performs — this is *why* a Recorder-side `context_id` with no parent can be observed to originate from a voice interaction at all. But that `context.id` is **never written into the `RUN_START` event payload and never exposed by either Debug WebSocket command** — Recorder and Assist Debug can each independently evidence the same real-world interaction, and **the only practical bridge between them, demonstrated in the Production reconstruction, is timestamp and target-entity correlation**, not a shared identifier |
| Remaining gap | None for the literal mapping question — the negative is itself the finding |
| Why a lower layer cannot satisfy it | This is the concrete, source- and incident-verified version of **OD-38**'s own framing (*"Context does not establish semantic reasoning... does not prove causation beyond the documented relationship"*) applied specifically to the voice-evidence pair Issue #146 and OD-64 already anticipate |

**Discharges item 15.** Directly narrows **OD-38**: a durable correlation strategy, if HTBW ever adopts one, cannot assume `context_id` and `pipeline_run_id` are the same identifier or are natively joinable — any join HTBW performs would itself be an HTBW-authored correlation, not an observed native fact, and would need to be represented honestly as such.

#### UTC and household-local timestamp normalisation (item 16) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether Home Assistant's Recorder and `.storage` timestamps are UTC, and whether the configured household time zone is independently verifiable |
| Source | `P:\.storage\core.config` (`"time_zone": "America/Chicago"`, Production, read-only); every Recorder and `.storage` timestamp inspected this session carries an explicit `+00:00` offset |
| Verified | Recorder and `.storage` timestamps are **UTC**, confirmed directly from the data rather than assumed; the configured household time zone is independently stored and must be read, not inferred, before any resident-facing or investigative timestamp comparison is performed. A household-local timestamp supplied for an investigation (for example *"7:31 AM"*) requires explicit conversion against the configured time zone and its current UTC offset (which varies with Daylight Saving Time) before it can be compared against any native record |
| Remaining gap | None |
| Why a lower layer cannot satisfy it | Not applicable — this is a verified platform convention, not a gap. Recorded here because the October 2026 investigation itself was initially obscured by skipping this normalisation step, which is a recurring operational hazard worth naming rather than a new capability question |

**Discharges item 16.** Feeds **explainability.md**'s resident-facing explanation requirement directly: any explanation surfacing a timestamp to a resident must state it in household-local time, derived from the verified `time_zone` configuration, never in raw UTC. **Extended to the portability/export surface as the Temporal Portability Contract (DL-136, OD-09)**: a Portability Export preserves the canonical UTC instant, a local civil-time representation using the timezone rule applicable at the event's own time, and the IANA identifier itself — never a fixed numeric offset applied retroactively across a Daylight-Saving-Time boundary. This extends, rather than reopens, this verified finding, and remains Reference-Home evidence for the one verified deployment, not a universal guarantee about every installation's clock or NTP accuracy.

### Issue #146 OD-64 reassessment evidence pass (2026-10-06)

Evidence produced from the Tom's Office overhead light investigation (October 2026, OD-63 closure
evidence base), re-examined specifically against **OD-64**'s own anchoring and evidence-class
questions. **This section records verification outcomes only. No architecture decision is made here,
no ownership boundary changes, and no open decision is closed.**

#### `assist_satellite` entity state transitions share Context with the resulting service call (item 17) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a durable, Recorder-native bridge exists between a voice interaction and its resulting device state change, independent of the ephemeral Assist Debug store item 15 already found has no such bridge |
| Source | Direct Recorder `states`/`states_meta` query evidence from the Tom's Office investigation (October 2026): `assist_satellite.voice_assistant_voice_tom_s_office_assist_satellite` state rows (`listening` → `processing` → `responding`) and the resulting `light.tom_s_office_overhead` `call_service`/state-changed rows, for the same real interaction |
| Verified | **The `assist_satellite` entity's own ordinary state transitions carry the identical `context_id` as the resulting service call and device state change.** This is an ordinary Recorder-tracked entity — not Assist Debug, not `.storage`, not any special store — so it is retained under Recorder's own standard retention, independent of Assist Debug's 10-run in-memory cap (item 14) and independent of the automation/script Trace component's 5-run cap (item 6) |
| Remaining gap | Not independently re-verified against Home Assistant Core source this pass (the finding is empirical, from a real Production Recorder snapshot, not a source-code citation); the general mechanism (pipeline intent execution propagating its own `Context` to the service call it performs) is consistent with, and a plausible instance of, **item 15**'s already-sourced `PipelineRun.context` finding |
| Why a lower layer cannot satisfy it | Not applicable — this is a positive native-capability finding, not a gap |

**Narrows OD-38 and OD-64, does not close either.** This is a *different* bridge than item 15 examined (item 15: Recorder `context_id` ↔ Assist Debug `pipeline_run_id` — confirmed absent; this item: `assist_satellite` entity state ↔ resulting service call `context_id` — confirmed present). **Item 15's VERIFIED_NEGATIVE finding stands unchanged** and must not be read as foreclosing this separate, durable bridge.

#### Recorder `events`/`event_data` are a durable, Context-correlatable attribution source, independent of the Trace component (item 18) — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether `automation_triggered`, `call_service`, and `script_started` event rows persist in Recorder independently of, and beyond the retention of, the automation/script Trace component item 6 found has no public API and a 5-run cap |
| Source | Direct Recorder `events`/`event_data`/`event_types` query evidence from the Tom's Office investigation: repeated successful resolution of sibling and parent events sharing a `context_id`/`context_parent_id`, each carrying its own `event_data` payload (for example `{"domain": "light", "service": "turn_on", "service_data": {"entity_id": [...]}}` or `{"name": ..., "entity_id": ..., "source": ...}` for `automation_triggered`) |
| Verified | **`events`/`event_data` rows for `call_service`, `automation_triggered`, and `script_started` are stored independently of the Trace component**, under Recorder's own retention policy (`purge_keep_days`), not the Trace component's `stored_traces` cap (default 5) and not Assist Debug's 10-run cap. This is the evidence class that actually established **Known Source** (Occupancy Automation, and the Dashboard/App and Voice cases via Context-sharing) throughout the Tom's Office investigation — the Trace component's step-by-step condition/action detail was never consulted and was not needed |
| Remaining gap | Whether a **documented, public, integration-facing Python API** exists for querying these raw `events`/`event_data` rows (as distinct from the documented `history.get_significant_states`/statistics path for `states`, and distinct from the already-confirmed-closed Trace WebSocket API) was **not independently verified this session against official developer documentation or Core source** — access this session was via an offline forensic SQLite snapshot of the Production database, which demonstrates the data's existence and content but not a documented integration-facing retrieval contract |
| Why a lower layer cannot satisfy it | The remaining gap is a documentation/source verification task, not an architectural question — it must be discharged under **DL-30** before OD-64 relies on a specific retrieval mechanism |

**Narrows OD-64 materially.** The evidence OD-64 needs was never actually gated behind the Trace component's closed API (item 6) — it was available the whole time in Recorder's own `events` table. **Does not close OD-64**: the public-API-contract question above remains a genuine, narrower residual, distinct from and not resolved by item 6's finding.

#### Genuinely unresolved residual for OD-64 (item 19) — RESOLVED, OD-64 accepted as DL-111 (2026-10-29)

Scoped statement of what remained open after items 17 and 18, now resolved by OD-64's Formal Owner Acceptance Review:

1. **Whether Recorder's `events`/`event_data` tables have a documented, public, integration-facing Python retrieval API** — **VERIFIED_NEGATIVE**, independently re-confirmed against `contributors.home-assistant.io/architecture/core/history/` (current): its own "Who reads it" table names exactly three consumers — `history`, `logbook`, `energy` — and no general-purpose public API for arbitrary raw `events`/`event_data` query exists. **This does not block OD-64**: the documented, public, integration-facing contract that actually supplies the anchor is the `history` component's own REST endpoint `GET /api/history/period/<timestamp>` (and its WebSocket equivalent), independently re-verified against current official REST API documentation to return the full `State` object including its `context` — provided the query omits `minimal_response` (documented to strip everything but `state`/`last_changed`). Raw `events`/`event_data` table access is never required.
2. **Formal anchoring schema** — resolved: the anchor is the resulting state change's own `entity_id`, its Context (`context_id`, `context_parent_id` where present, `context_user_id` where present), and its Effective/Recorded Time, cited as **supporting native evidence** directly within an HTBW governed record's own fields — not packaged into a new Governed-Reference-shaped schema (**DL-104**'s `{Subject Type, Subject ID, Version Identity}` / `{Record Class, Record Identity}` shapes remain reserved for HTBW's own governed records). See **DL-111**, `temporal-record.md`.
3. **Retention-boundary wording** — resolved: Recorder's `purge_keep_days` (10 days default) is the anchor's governing retention boundary, independent of the Trace component's own 5-run/`stored_traces` cap; **DL-27** dangling-reference reporting applies unchanged — within the window, absence of a state change is a positive checkable fact; beyond it, native history is reported unavailable, never conflated with "never ran" or "condition failed."
4. **Executor registration for a Stewardship obligation** — resolved as an explicit, narrow, non-blocking deferral: observed executor is fully supplied via **DL-48**'s existing Care Evidence Record `performed` kind; a dedicated declared-executor field is deferred to Stewardship's own future model, not invented here.

See **DL-111** (`decision-ledger.md`) for the full accepted decision.

---

### Issue #146 HTBW-first provisioning verification pass (2026-10-16)

Evidence produced against the 2026-10 HTBW-first household provisioning, enrollment, and progressive
configuration architecture-readiness review, raised as **OD-91**. **This section records verification
outcomes only. No architecture decision is made here, no ownership boundary changes, and no open
decision is closed.** Current official developer documentation was consulted at
`contributors.home-assistant.io` (the resolved destination of `developers.home-assistant.io`'s
integration-authoring pages as of 2026-10), supplemented by `home-assistant/core` source (`dev`
branch) only where prose documentation does not reproduce implementation detail.

#### Area registry creation by an integration (item 20a) — VERIFIED_UNSUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a custom integration may programmatically create or change a resident's Area |
| Source | `contributors.home-assistant.io/core/integrations/area-registry/` (official, current); `contributors.home-assistant.io/core/integrations/device-registry/`, "Register a device yourself" (`suggested_area` field); `homeassistant/helpers/area_registry.py` (`async_create`, `async_get_or_create`, `async_update`, `async_delete`), home-assistant/core, dev branch |
| Verified | The official documentation states explicitly: **"Areas belong to the user. Your integration does not create or change them."** The only documented integration-facing action is `suggested_area` on `DeviceInfo` or the `async_get_or_create()` device-registry call — a one-time hint applied only if the resident has not already set an Area, never a direct creation or mutation. `area_registry.async_create`/`async_update`/`async_delete` exist as real, callable methods in platform source, but **existence of a private, callable method is not itself a supported integration mechanism** (**DL-30**); the prose guidance draws the line explicitly |
| Remaining gap | None on the policy itself. Not established whether any sanctioned carve-out exists for a setup-wizard-style integration that asks the resident to confirm an Area as part of its own config flow (no such carve-out is named anywhere in current documentation) |
| Why a lower layer cannot satisfy it | Not applicable — this is a verified restriction, not a capability gap |

**Discharges the creation half of item 20 as VERIFIED_UNSUPPORTED.** Confirms Area remains Category 1,
"Referenced and extended," in the representation-strategy table above, and that `suggested_area` is
the only native-creation-adjacent mechanism available when HTBW orchestrates a new device's addition.

#### Floor registry creation by an integration (item 20b) — VERIFIED_UNSUPPORTED (strengthened 2026-11-06)

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a custom integration may programmatically create a resident's Floor |
| Source | `contributors.home-assistant.io/architecture/core/registries/` ("Areas and floors — how the user describes their home"); `contributors.home-assistant.io/glossary/floor/` (glossary only); `homeassistant/helpers/floor_registry.py` (`async_create`, `async_update`, `async_delete`, `async_reorder`), home-assistant/core, dev branch; exhaustive `gh search code "floor_registry.async_create(" --repo home-assistant/core` (2026-11-06) |
| Verified | **No dedicated Floor-registry developer-documentation page exists** (`contributors.home-assistant.io/core/integrations/floor-registry/` 404s). The architecture overview **textually groups** Floors with Areas as one resident-owned concept governed by the same linked Area registry page — not merely an unstated analogy. **An exhaustive repository-wide code search returns zero production-code callers of `floor_registry.async_create()` anywhere in home-assistant/core** — every match is a test file; not even Home Assistant's own onboarding component calls it |
| Remaining gap | No per-object developer-documentation page exists naming Floor explicitly, the one remaining honest gap versus Area's explicit sentence |
| Why a lower layer cannot satisfy it | Not applicable — this is now a verified restriction, strengthened by direct textual grouping and whole-ecosystem empirical absence, not a capability gap |

**Discharges the creation half of item 20 for Floors as `VERIFIED_UNSUPPORTED`.** See the 2026-11-06
re-verification pass below for the full resolution and the resulting **DL-149**.

#### Person entity creation by an integration (item 20c) — VERIFIED_UNSUPPORTED FOR THIRD-PARTY USE

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a custom integration may programmatically create or update a native `person` entity |
| Source | `homeassistant/components/person/__init__.py` (`async_create_person`, `PersonStorageCollection`, `PersonStorageCollectionWebsocket`), home-assistant/core, dev branch; `homeassistant/components/onboarding/views.py` (sole caller of `async_create_person`), dev branch; `www.home-assistant.io/integrations/person/` (official, current); exhaustive `gh search code "async_create_person" --repo home-assistant/core` (2026-11-06) |
| Verified | Person objects are managed through the generic `homeassistant.helpers.collection` storage-collection/websocket pattern. `async_create_person` exists, but its **only caller in platform source is Home Assistant's own `onboarding` component**, used once to create the account owner's Person during initial setup. The person integration's own end-user documentation names **only the UI and YAML** as management paths, and its **only exposed action is `person.reload`** — no `person.create` action exists. **An exhaustive repository-wide code search confirms exactly three matches for `async_create_person` in the entire codebase**: its own definition, its sole caller (onboarding), and its own test — zero third-party integrations call it. **Person creation is additionally security-sensitive**: the native "Add person" dialog may optionally create a full Home Assistant user account and login credential, an independent reason this is not delegated to integration code |
| Remaining gap | No explicit official statement prohibits third-party Person creation the way the Area page does; the conclusion rests on the absence of a documented API, an internal-only caller confirmed empirically across the whole ecosystem, end-user documentation naming no other path, and the operation's own security sensitivity |
| Why a lower layer cannot satisfy it | Not applicable — no supported mechanism is documented or exists for general integration use |

**Discharges item 20 for Person as `VERIFIED_UNSUPPORTED FOR THIRD-PARTY USE`.** Confirms Person remains
Category 1, "Referenced and extended," and that HTBW must reference an existing native Person (per
[../models/person-and-identity.md](../models/person-and-identity.md), "Person extends the native
Person; it never replaces it") rather than attempt creation.

**Did not close OD-91 as of this 2026-10-16 pass.** The creation-mechanism question was substantially
discharged for Area and Person (unsupported), and narrowed for Floor (undocumented, treated as
unsupported for planning). **The residual, genuinely open part of OD-91 was the resident-facing
orchestration question** — how HTBW hands the resident off to Home Assistant's own Area/Floor/Person
setup surfaces and resumes without becoming a second source of truth or a second onboarding flow —
which this pass did not attempt to answer. See the following subsection for its resolution.

### Issue #192/OD-91 re-verification pass and resolution (2026-11-06)

**This pass re-examines a narrower question the 2026-10-16 pass above did not test**: not whether an
integration may *independently and silently* create or mutate a resident's Area/Floor/Person, but
whether *an authenticated resident, operating an HTBW-provided configuration experience, may cause
Home Assistant to create a native object through the same supported mechanism Home Assistant's own
frontend uses*. **The 2026-10-16 pass's own conclusions are preserved unchanged and reconfirmed below**
— they correctly answered the first question; this pass answers the second.

**New evidence obtained 2026-11-06**, supplementing each object's table above:

- Current `contributors.home-assistant.io/core/integrations/area-registry/` was re-fetched directly:
  *"Areas belong to the user. Your integration does not create or change them"* remains current,
  unchanged, and **unqualified** — it draws no distinction between silent and user-authorized
  integration-mediated creation.
- `gh search code "area_registry.async_create(" --repo home-assistant/core` returns exactly **one**
  non-test production match in the entire codebase — Home Assistant's own `onboarding` component —
  and no third-party-style integration despite hundreds of bundled integrations with device-placement
  context that could plausibly benefit from direct creation; they use `suggested_area` instead.
- `gh search code "floor_registry.async_create(" --repo home-assistant/core` returns **zero** production
  matches anywhere, strengthening Floor's classification as set out above.
- `gh search code "async_create_person" --repo home-assistant/core` returns exactly **three** matches
  total (the function's own definition, its sole caller, its own test) — zero third-party callers.
- **"My Home Assistant"** (`my.home-assistant.io`), Home Assistant's own documented deep-linking
  service (`github.com/home-assistant/my.home-assistant.io/blob/main/redirect.json`, current), supplies
  a supported navigation redirect to the combined Floors-and-Areas settings page (`redirect: "areas"`)
  and to the People settings page (`redirect: "people"`) — already used throughout official Home
  Assistant documentation, including the Person integration's own end-user page.

**Resolution: Tier 2 — supported hand-off — applies to Floor, Area, and Person alike.** None reaches
Tier 1; Home Assistant does not currently support direct, integration-orchestrated native creation for
any of the three objects even from an authenticated resident's own HTBW configuration experience, and
Tier 1 is not forced where the evidence does not support it. **The full resolution — the HTBW-first
provisioning sequence, the Pending Area/Person Link mechanism, resume/disambiguation rules, and
`suggested_area`'s confirmed, bounded scope — is recorded as DL-149.** See
[adr-htbw-first-provisioning-through-supported-native-hand-off.md](adr-htbw-first-provisioning-through-supported-native-hand-off.md).
**OD-91 is closed by this decision.**

> **Remediation notice (2026-11-06, same day).** **The "Resolution" paragraph above is superseded.**
> Owner review determined the trace above established only that ordinary integrations do not
> independently call the registry/storage-collection `async_create` methods through internal Python
> APIs — it did not trace the frontend-to-backend command path or the command's own authorization
> boundary. That complete trace is supplied in the following subsection, which **amends** (not
> withdraws) this section's conclusion. This paragraph's own conclusions about Python-level callability
> remain true and are not reversed; what changes is the discovery of a **different, additionally
> available** supported mechanism.

### Issue #192/OD-91 remediation — complete frontend-to-backend trace (2026-11-06, same day)

**Performed per direct Owner determination that the prior pass's evidence was insufficient to answer
the actual question: whether an authenticated administrator, operating an HTBW-provided *frontend*
experience, may invoke the same supported administrative WebSocket command Home Assistant's own
frontend uses — not merely whether backend Python code may call the registry method directly.**

**Complete trace, all three objects, fetched directly from `home-assistant/frontend` and
`home-assistant/core` (`dev` branch), 2026-11-06:**

| Object | Frontend call chain | Exact WS command | Backend registration | Authorization | Mutation |
|---|---|---|---|---|---|
| Floor | `ha-config-areas-dashboard.ts` → `dialog-floor-registry-detail.ts` → `createFloorRegistryEntry()` (`data/floor_registry.ts`) | `config/floor_registry/create` | `homeassistant/components/config/floor_registry.py`, `websocket_create_floor` | `@websocket_api.require_admin` | `floor_registry.async_get(hass).async_create(**data)` |
| Area | `ha-config-areas-dashboard.ts` → `dialog-area-registry-detail.ts` → `createAreaRegistryEntry()` (`data/area/area_registry.ts`) | `config/area_registry/create` | `homeassistant/components/config/area_registry.py`, `websocket_create_area` | `@websocket_api.require_admin` | `area_registry.async_get(hass).async_create(**data)` |
| Person | `ha-config-person.ts` → `dialog-person-detail.ts` → `createPerson()` (`data/person.ts`) | `person/create` | `homeassistant/components/person/__init__.py`'s `PersonStorageCollectionWebsocket`, via `homeassistant/helpers/collection.py`'s generic `StorageCollectionWebsocket` | `@websocket_api.require_admin` (applied generically by `collection.py`) | `storage_collection.async_create_item(data)` |

**Critical architectural fact, confirmed directly against current official documentation**
(`contributors.home-assistant.io/core/internals/websocket-api/`, fetched 2026-11-06): the WebSocket API
is **"the main API: the frontend and the companion apps use it for nearly everything"**; **"almost
every integration with a UI registers commands of its own"**; and for commands beyond the documented
core set, **"the frontend source is the best place to see how they are called."** **There is no
origin-restriction mechanism anywhere in the WebSocket command dispatcher, the `require_admin`
decorator, or any of the three command handlers above** — authorization is based solely on the
connected client's own authenticated admin status, never on which panel or component issued the
message.

**Custom panels receive this same access.** `contributors.home-assistant.io/frontend/custom-ui/panel/`
(fetched 2026-11-06) confirms a custom panel is *"a custom element that gets the same `hass` object as
everything else"* — including `hass.callWS`, the exact method every call above uses — and that
*"[i]ntegrations use them for their own interfaces."* **Config Flow and Options Flow do not** receive
this access; they execute entirely server-side with no browser/WebSocket connection of their own, and
could only reach the registry by calling the Python `async_create()` method directly — the path already
verified unsupported above and still forbidden.

**Revised evidence classification**: `config/area_registry/create`, `config/floor_registry/create`, and
`person/create` are each `VERIFIED_SUPPORTED_FOR_HTBW` **from a custom panel**;
`VERIFIED_SUPPORTED_HA_FRONTEND_ONLY` (effectively unreachable) **from a Config Flow or Options Flow**.
The original Python-level `async_create()`/`async_create_person()` findings are **not reversed** — those
specific functions remain unsupported for direct backend invocation, exactly as found.

**Person-specific**: `person/create`'s payload makes `user_id` optional — a Person may be created with
no linked user account, entirely independent of the separate, distinct "Add user"/credential-creation
pathway. HTBW never invokes that separate pathway.

**Resolution (amended): Tier 1 is available for all three objects, conditioned on HTBW's own
provisioning step being implemented as a custom panel; Tier 2 (hand-off via My Home Assistant) remains
the correct, necessary mechanism wherever that step is implemented as a Config Flow or Options
Flow instead.** The full amended resolution — the dual-path provisioning sequence, the narrowed
Pending-Link reassessment, and the complete support-boundary analysis — is recorded in the **amended**
**DL-149**. See
[adr-htbw-first-provisioning-through-supported-native-hand-off.md](adr-htbw-first-provisioning-through-supported-native-hand-off.md).

### HTBW application experience mechanism verification pass (2026-12-08, #226)

**Purpose.** This pass verifies the supported Home Assistant mechanisms behind the Owner-directed HTBW
application shell (#226; decision-ledger note *HTBW application experience mechanism Owner
direction*). **It records verification outcomes only.** It makes no architecture decision, changes no
ownership boundary, and closes no open decision.

**Sources:**
- `contributors.home-assistant.io/frontend/custom-ui/panel/` and
  `contributors.home-assistant.io/frontend/extending/websocket-api/`, both fetched 2026-12-08;
- `home-assistant/core`, `dev` branch, fetched 2026-12-08.

The integration's minimum version is Home Assistant 2026.11.0. Any difference in that release is to be
re-checked at implementation.

| Capability | Source | Finding |
|---|---|---|
| Sidebar panel from a custom integration | Panel page; Core `dynalite/panel.py` (precedent) | `panel_custom.async_register_panel()` with `sidebar_title`, `sidebar_icon`, `module_url`, `require_admin` (default `false`); static files via `hass.http.async_register_static_paths()`; `frontend.async_remove_panel()` on unload. The element receives `hass`, `narrow`, `route`, and `panel`. Define it with a standard class; ES5-transpiled elements are not supported. Dynalite declares `dependencies: ["http", "websocket_api"]` and `after_dependencies: ["panel_custom"]` — **VERIFIED_SUPPORTED** |
| Integration websocket commands | WebSocket page; Core `websocket_api/decorators.py` | `websocket_command`, `async_response`, and `require_admin`, registered with `async_register_command`. Handlers receive the `ActiveConnection`, whose `connection.user` is the authenticated user that `require_admin` checks (`is_admin`); `ws_require_user` also reads `is_owner`, `system_generated`, `is_active`, and `id` — **VERIFIED_SUPPORTED** |
| Requesting user inside config, options, and subentry flows | Core `helpers/data_entry_flow.py`, `components/config/config_entries.py` | Flow context carries only `source` and `entry_id`/`subentry_id`; the requesting user is never placed in it. All three flow views are `require_admin` — **VERIFIED_NEGATIVE** for capturing a user-attributed (self or proxy) consent in a flow |
| Person discovery | Core `person/__init__.py`, `helpers/collection.py`, `person/entity.py` | `person/list` is not admin-only (collection `admin_only` defaults to `False`); `create`/`update`/`delete` are always `require_admin`. The Person entity exposes its stable `id` (the collection item ID, also its `unique_id`) and the linked `user_id` as state attributes. Duplicate Person names are not prevented (only a duplicate `user_id` link is) — **VERIFIED_SUPPORTED** |
| Area discovery and creation | Core `config/area_registry.py`, `helpers/area_registry.py` | `config/area_registry/list` is not admin-only; `create` is `require_admin` and returns the created entry. A duplicate name raises `"The name … is already in use"`, sent as `invalid_info` — **VERIFIED_SUPPORTED** |
| Room subentry writes outside a flow | Core `config_entries.py` | `ConfigEntries.async_add_subentry()`, `async_update_subentry()`, `async_remove_subentry()` are public `ConfigEntries` methods — **VERIFIED_SUPPORTED** (exact lifecycle effects to be covered by #226 tests) |
| Person removal signal (for #225) | Core `helpers/collection.py`, `person/__init__.py` | Collections notify `CHANGE_REMOVED` to their listeners, but the Person collection is reached only through `hass.data`, which is not a public interface. The public alternative (entity-registry removal of the `person.*` entity) is to be verified by #225 — **NOT_VERIFIED** |

**What follows.** DL-149's Tier 1 conclusion for People and Areas is reconfirmed for a custom panel. A
custom panel with integration websocket commands can attribute an action to the authenticated user,
which a config or options flow cannot. Native People and Areas are discoverable by non-admin users,
while native creation stays administrator-only, enforced by Home Assistant itself.

---

Discharges the DL-30 burden first raised by the Episode 7 Continuity governance review (**#151**) and
recorded as item D of this issue's current task scope: *"Does Home Assistant natively represent 'the
level this room normally uses,' and if so, through which capability?"* The 2026-08-20 household-operator
report (helper entities + automations) was evidentially sound but explicitly undischarged pending
official documentation citations. Those citations are supplied here. **This section records
verification outcomes only. No architecture decision is made here, no ownership boundary changes, and
no open decision is closed.**

#### Helper entities as the durable, documented restoration mechanism — VERIFIED_SUPPORTED

| DL-30 element | Finding |
|---|---|
| Capability evaluated | `input_number`/`input_text` Helper entities as a durable, resident-independent store for a remembered operational value |
| Source | [Input number](https://www.home-assistant.io/integrations/input_number/) (official, current): `initial` configuration variable, documented default **"The value at shutdown"** |
| Verified | A Helper entity's value is **restored automatically across a restart by default** — this is documented platform behaviour, not an assumption. Combined with item 1's already-established `Store`/`.storage` durability (versioned JSON, atomic writes, Backup-covered), Helper entities are a fully native, fully documented, durable value store requiring no custom integration |
| Remaining gap | None for the storage/restore mechanism itself |
| Why a lower layer cannot satisfy it | Not applicable — native capability fully satisfies the storage/restore mechanism |

#### Scenes / `scene.create` with `snapshot_entities` — VERIFIED_SUPPORTED, but VERIFIED_NEGATIVE for durability

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether a runtime-captured Scene (`scene.create`, `snapshot_entities`) is a viable alternative durable store for the same requirement |
| Source | [Create scene](https://www.home-assistant.io/actions/scene.create/) (official, current): *"A scene created this way is temporary. It disappears when you reload the scenes or restart Home Assistant."* |
| Verified | `scene.create` with `snapshot_entities` is native, documented, and does capture current entity states at runtime — but a scene created this way is **explicitly documented as non-durable across a restart**, which disqualifies it from representing a value that must survive one. A YAML-authored Scene (`scenes.yaml`) is durable but is household-authored configuration, not a runtime-captured "value this Room normally uses" |
| Remaining gap | None — this is a clean documented negative for the durability requirement specifically, not an absence-of-documentation case |
| Why a lower layer cannot satisfy it | Not applicable to this ruling; Scenes remain the correct native mechanism for a different requirement (a named, household-authored preset), never for this one |

#### `homeassistant.turn_on` light restore-state behaviour — NOT ESTABLISHED AS A SINGLE DOCUMENTED CONTRACT

| DL-30 element | Finding |
|---|---|
| Capability evaluated | Whether calling `light.turn_on` without a brightness parameter is documented to restore the light's own last brightness, as a single cross-integration Core contract |
| Source | Official `light` integration and entity documentation reviewed; no single documented Core-wide contract found specifying this behaviour uniformly across light platforms |
| Verified | **NOT_VERIFIED as a uniform native contract.** Restore-on-turn-on behaviour is observed to vary by light platform/integration rather than being guaranteed by Home Assistant Core itself; it is not treated here as either a verified-present or verified-absent capability, only as insufficiently documented to rely upon |
| Remaining gap | Whether any specific light platform's own documentation guarantees this for that platform specifically was not exhaustively surveyed |
| Why a lower layer cannot satisfy it | This is exactly why the Reference Home's own already-used pattern (an explicit Helper value + an explicit automation applying it) is architecturally preferable to relying on an unguaranteed, per-integration restore behaviour |

#### Recorder/`history` as a restoration source — explicitly excluded, confirmed

Restated, not reopened: `execution-patterns.md` forbids reconstructing runtime state from history, and
**DL-42**/**DL-46** forbid a second Recorder. Recorder is not evaluated as a candidate restoration
source for this reason, consistent with the original 2026-08-20 finding.

#### Conclusion — DL-30 burden now discharged

**Home Assistant natively represents "the level this room normally uses," through Helper entities
(`input_number`/`input_text`), documented and durable by default, requiring no custom integration.**
Scenes are a documented but non-durable alternative, correctly excluded for this specific requirement.
The five residuals the original 2026-08-20 finding identified as **genuinely HTBW's** — resident-versus-
automation attribution, an absent-value state, provenance/version identity, declared retention, and
policy governance — are unaffected by this discharge and remain correctly scoped as what Home
Assistant does not represent, consistent with **DL-46**. The existing Reference Home helpers,
automations, and scripts are referenced as executors and value sources, never replaced, wrapped, or
migrated (`why-did-this-happen.md` Scenario 17, restated).

### Issue #146 — #149/OD-78 capture-semantics prerequisite reconciliation (2026-11-03)

#149's own body previously named **#128 (OD-63)** and **#129 (OD-64)** as blockers for its
capture-semantics half. Both are independently re-verified **CLOSED**: OD-63 accepted as **DL-73**
(2026-10-29), OD-64 accepted as **DL-111** (2026-10-29). **This blocker is discharged.** #149 may now
proceed on its capture-semantics question using DL-73's Known/Probable/Unknown Source tiers and
DL-111's evidence-eligibility rules directly, without further dependency on either issue. This does not
decide #149's own remaining substantive questions (value-class taxonomy, restoration-versus-computation
semantics), which remain #149's own open governance question.

---

## What Home Assistant may provide

- Device Registry
- Entity Registry
- Area Registry
- Floors
- Labels
- Person entities
- State changes
- Events
- Services and actions
- Calendars
- Media players
- Voice-assistant events and Assist pipelines
- Integration data
- Automation infrastructure
- Config flows and options flows
- Recorder state history, including prior-state linkage and deduplicated attributes
- Event bus and recorded events
- Context identifiers, parent context identifiers, and user context identifiers
- History panel, CSV export, and the history REST endpoint
- Activity (Logbook)
- Long-term statistics
- Recorder retention, purge actions, and include/exclude filters
- Attribute recording controls
- State restoration across restart
- Config-entry versioning and migration
- Area aliases, and Area environmental entity assignments where the household has configured them
- Repairs issues and guided repair flows
- Conversation, custom sentences, and custom intents
- To-do entities, with their triggers and conditions
- Tag scan events
- Backup, including automatic backup and its result reporting
- Native automations, scripts, scenes, and blueprints authored by the household

> **Config flows, Options flows, Repairs issues/guided repair flows, and update/reconfigure
> interactions are the native patterns this verified-facilities list already supports for governed
> household acceptance (DL-148).** A governed acceptance is placed against the native pattern matching
> its own scope (Integration-scoped policy → Options Flow; a defect-correctable condition → Repairs;
> a breaking update → the update/reconfigure interaction) — never forced into Config Flow merely for
> uniformity, and never a reason to build a bespoke HTBW acceptance surface where a native pattern
> already fits. See
> [adr-contextual-governed-acceptance-placement.md](adr-contextual-governed-acceptance-placement.md).

---

## What HTBW owns

- The canonical framework
- The household domain model
- Responsibility contracts
- Room and Merged Room configuration
- Participation and exposure
- Contextual vocabulary
- Identity assertions
- Truth facts
- Stewardship obligations
- Continuity sessions and preferences
- Operational Trust policy
- Concierge decisions
- Decision Traces
- Explainability
- Assessment traceability
- The unified HTBW resident experience

---

## Object distinctions

These object kinds are **not** interchangeable. Treating them as the same object is a defect.

| HTBW concept | Possible Home Assistant backing | Why they differ |
|---|---|---|
| Physical Room | Area, including its `aliases`, `floor_id`, `labels`, and its assigned `temperature_entity_id` and `humidity_entity_id` | An Area is a registry grouping. A Physical Room is a household place with environmental and maintenance meaning. The Area registry now carries **native environmental entity assignments**, which HTBW consumes rather than duplicates. **Each such slot seeds a default Room Environment Purpose proposal, never automatic participation, and is never written back** (**DL-60**, resolved **OD-61**). *Amended 2026-12-01 by **DL-157**: where the native `temperature_entity_id` / `humidity_entity_id` semantics fit, that native setting **is** the Physical Room's Primary Authority for the purpose, and Guided Commissioning may update it after explicit household acceptance; other slots keep DL-60's seed-only rule.* |
| Room / Merged Room | One or more Areas | A Room is an interaction context. Home Assistant has no equivalent construct. |
| Asset | Zero, one, or many Devices | Many Assets have no device at all. One Asset may span several Devices. |
| Capability | One or many Entities | A capability is expressed in household terms; entities are platform terms. |
| Vocabulary Term | None | Home Assistant aliases operate per entity; HTBW vocabulary is Room-scoped and may target a configured group. |
| Person | `person` entity | HTBW Person carries roles, identity evidence associations, preferences, and authority that the entity does not. |
| Pet | None | No native primitive exists. |
| Service (provider) | None | No native primitive exists. |
| Fact | State | A state is evidence. A Fact is governed, provenance-bearing, and confidence-bearing. **No native Fact-confidence construct exists**; the Truth Confidence Band representation is an HTBW judgement about the state, never a replacement for it (**DL-58**). **No native current-vs-historical validity construct exists either**; Fact Validity is a separate HTBW judgement layered over native state, availability, and timestamps (**DL-59**). |
| Obligation | Calendar event or `todo` item (partially), stage-sensitive per **DL-117** | An obligation has accountability, lifecycle, and escalation semantics beyond a calendar entry; `todo` projects the current actionable unit, Calendar only an actual scheduled occurrence, never a due date alone. |
| Session | None | Media player state is evidence about a session, not the session. |
| Policy | None | Automations encode behavior; they do not express governed authority. |
| Decision Trace | Logbook / Activity (partially) | Activity now presents execution causality (what triggered a change, and the automations/scripts passed through — 2026.9, **R1**); it still carries no identity assertion, evidence/provenance, governance context, Operational Trust evaluation, alternatives considered, or policy version — the governed meaning a Decision Trace records (**DL-129**). |
| Historical Fact | Recorder `states` row (partially) | A recorded state is historical **evidence**. A Historical Fact is a governed conclusion carrying confidence at the time, provenance, coverage, validity, and lifecycle. |
| Change Record | Recorder `states` row with `old_state_id` (partially) | Home Assistant links prior state per entity. A Change Record spans non-entity subjects, names an owning responsibility, carries privacy and retention classification, and survives purge policy independently. |
| Domain Event | Bus event | A bus event is a platform occurrence. A Domain Event is a governed household occurrence with an owner and provenance. |
| Snapshot | Long-term statistics (partially) | Statistics are numeric downsamples of entity measurements. A Snapshot is governed state across a bounded scope, identifying exact record versions — never a substitute for HTBW's own accelerator, whose triggers, cadence, and scope are resolved as **DL-106**. |
| Version Identity | Config-entry `version` (not equivalent) | A config-entry version is a **schema** version used for migration. It does not identify an exact state of a record and produces no change record. **HTBW's own opaque Version Identity (DL-104)** serves this role instead. |
| Correlation and causation | Context ID, Parent Context ID, User Context ID | Home Assistant context is referenced as **supporting native evidence only** (**DL-104**) — never adopted as HTBW's own correlation identity, which is instead a derived property of the Governed Reference graph. |
| Preservation Hold | None | Recorder purge is global or entity-scoped. **No per-record purge exemption exists.** |
| Tombstone | None | Purge deletes rows, leaving nothing to distinguish *"the record was removed"* from *"nothing happened"*. |
| Communication | Notification, persistent notification, or `alert` (none equivalent) | A notification is a **delivery outcome**. A Communication is a governed household interaction with identity, version, audience, category, urgency, lifecycle, and history that exists whether or not anything was ever sent. |
| Delivery Attempt | A `notify` or `assist_satellite` action call | An action call is fire-and-forget. A Delivery Attempt is a recorded, bounded act to one surface with its own governed outcome. |
| Audience | `target`, notify group, or entity list | A target is a device or entity. An Audience is a **specification of people** — a person, role, authority class, or *anyone present with authority*. Home Assistant has no equivalent. |
| Urgency | iOS `interruption-level`, Android channel `importance` | Two different, non-portable per-platform ladders, neither governed by household policy. HTBW Urgency is an Operational Trust **entitlement** (**DL-77**) mapped downward, never adopted upward. |
| Category | Home Assistant `EntityCategory` (`config`, `diagnostic`); Repairs `IssueSeverity`; a notification channel, priority, or platform-specific grouping | ⚠️ **None is equivalent.** `EntityCategory` classifies an **entity** for registry and presentation purposes (whether it is a primary, configuration, or diagnostic entity) — it never classifies a household-facing Communication's content domain. HTBW Category is a closed, seven-value, content-domain enumeration (Stewardship, Security, Care, Environment, Experience, System, Safety; **DL-78**) that a platform value must never create, rename, determine, or merge with Urgency. |
| Acknowledgement | `alert` acknowledgement, `clear_notification`, `mobile_app_notification_cleared` | Dismissal identifies nobody. HTBW Acknowledgement is **person-attributed**. `context.user_id` on `mobile_app_notification_action` is the only native attribution path, and only for actionable notifications. |
| HTBW **Alert** category | The `alert` integration | ⚠️ **Name collision.** The HTBW Alert category describes *what a Communication is about*. The `alert` integration is a **condition-driven retry mechanism** watching an entity state. They are not the same object and must never be conflated. |
| Household Inbox | The notifications panel | The panel is a stored list of persistent notifications. The Household Inbox is a **projection**, filtered by the viewer's authority at read time, and is never persisted. |
| Suppression | Nothing | A notification that was not sent leaves no native trace. HTBW records a suppression as a governed change with a Decision Trace. **"Nothing was sent" and "we decided not to send" are different facts.** |
| **Exposure** (HTBW, **P6**, **P7**, **DL-11**) | Assist entity exposure settings | ⚠️ **Name collision.** Assist exposure decides whether an **assistant may target or interact with** an entity. HTBW Exposure decides whether, and how, the **existence of or information about** something may be perceptible to a resident. They are different concepts and must never be merged. |
| HTBW configuration defect | Repairs issue in the issue registry | A Repairs issue is a **surface** for an administrator-correctable problem. It is not the defect definition, not an obligation, and not a Communication. |
| Native automation, script, scene, blueprint | Automation, script, scene, blueprint | These are **native participants** the household owns through Home Assistant. HTBW references and observes them. HTBW does not own, absorb, rewrite, or replace them. |
| Behaviour source | Context ID, Parent Context ID, User Context ID, and the originating integration where identifiable | Context supplies correlation and, where the platform supplies it, an attributable user. It does not supply the household meaning of *what caused this*, which HTBW records as behaviour attribution on the **Domain Event**. See [../models/temporal-record.md](../models/temporal-record.md). |
| Certified-device safety claim | `binary_sensor` device classes documented by Home Assistant (`smoke`, `carbon_monoxide`, `gas`, `moisture`, `safety`, `heat`, `connectivity`, `problem`, `battery`, and others), and native alarm/protective integrations | A device class is a **presentation and semantics hint** for how Home Assistant renders and interprets an entity's `on`/`off`/`unavailable` state — it is not a certification, and it does not make HTBW a life-safety system. **A native alarm or certified protective device remains authoritative for its own domain** (**DL-79**); HTBW may report that the device reported a condition, and must never reinterpret, restate as stronger, expand, certify, or replace that claim, or suppress, delay, or defer the native alarm. `unavailable` on any of these device classes is a dependency outcome (**DL-41**), never silently converted to a healthy, safe, inactive, or monitored state. |

### Exposure precedence (DL-66)

Resolves **OD-59**. Full acceptance record is **DL-66** in
[decision-ledger.md](../governance/decision-ledger.md); this section is the canonical model.

> **Home Assistant Assist exposure is a platform safety boundary. HTBW may narrow it. HTBW must never
> widen past it, and must never bypass it.**

- Assist exposure determines whether an assistant **may target or interact with** an entity, and
  Home Assistant documents its purpose as safety-driven: preventing sensitive devices, such as locks
  and garage doors, from being controlled inadvertently by voice.
- HTBW Exposure determines whether, and how, **the existence of or information about** something may
  be perceptible to a resident — through vocabulary, Room Help, UI, conversation, or another
  interaction surface (**DL-11**).
- **These are not the same concept, and neither is a proposal for the other.** Unlike a native name
  (**OD-14**, an informational seed a household may freely override) or a native environmental slot
  (**DL-60**, a proposal Room Configuration may accept, decline, or supersede), native Assist exposure
  is never treated as a default HTBW's own governed state may end up overriding upward — because the
  native setting is a deliberate safety precondition, not a suggestion. **HTBW may only ever narrow
  it, never widen past it.**
- **This rule is scoped to voice- and conversation-mediated interaction**: vocabulary resolution, Room
  Help spoken answers, and conversational discussion, retrieval, targeting, or suggestion (**OD-62**
  consumes this boundary without redefining it). **HTBW must not use voice to convey information
  about, or act upon, an entity that Home Assistant has not exposed to the applicable assistant.**
- **A non-voice surface (a UI panel, a dashboard) is independently governed by Room Configuration and
  is not bounded by native Assist exposure** — Assist exposure's own documented purpose is scoped to
  assistant targeting, not general visibility.
- **HTBW never writes back to native Assist exposure**, under any configuration (**DL-31**, **DL-65**'s
  projection model).
- **Divergence between the two is never, by itself, a defect or a Repairs issue** (**DL-65**): an
  entity Assist-exposed but HTBW-excluded is an ordinary deliberate exclusion; an entity HTBW-included
  but Assist-hidden is a **configuration condition** — reported so the household understands that
  voice cannot currently reach an otherwise-configured capability — resolved entirely by the
  precedence rule above, without administrator intervention.
- **The specific native mechanism for reading current Assist exposure state and observing changes to
  it remains a per-implementation DL-30 verification** — mirroring DL-60's own per-slot precedent —
  and does not block this architectural rule, which holds regardless of the reading mechanism
  ultimately used.

HTBW Exposure is defined in [../models/room-configuration.md](../models/room-configuration.md). **This
is the canonical explanation of the distinction; other documents cross-reference it rather than
restate it.**

Four states are involved, and **they must never be collapsed into one**:

| State | Owner | Question it answers |
|---|---|---|
| Native Assist exposure | Home Assistant | May an assistant target this entity at all? |
| HTBW participation | Room Configuration | Does this object take part in this Room's interaction model? |
| HTBW contextual exposure | Room Configuration | Is it reachable by a term, and offered in Room Help? |
| Authority | Operational Trust | May this resident act on it, or know it exists? |

**Configuring a contextual term exposes nothing to Assist and grants no authority.** Home Assistant
documents exposure as the control that prevents sensitive devices, such as locks and garage doors,
being controlled inadvertently by voice; HTBW narrows that boundary and never routes around it.

### Merged Room native representation (DL-68)

Resolves **OD-70**. Full acceptance record is **DL-68** in
[decision-ledger.md](../governance/decision-ledger.md); this section is the canonical model.

> **A Merged Room has no native Home Assistant representation, and none is invented.**

A consumer inventory was reviewed against dashboards, native automations, Assist/Conversation, native
targeting, scripts, scenes, labels, groups, administrative views, and external integrations. **None
had a canonical, implemented requirement for a native projection.**

| Native construct | Disposition |
|---|---|
| **Area** | Rejected. No native "Area composed of Areas" concept is documented (`https://contributors.home-assistant.io/core/integrations/area-registry/`); inventing one risks a second physical-topology authority competing with the constituent Areas, which **DL-31** forbids |
| **Floor** | Rejected for this purpose. Floor already exists for native physical hierarchy ("Downstairs", "Upstairs"), independently satisfying the household's broader-grouping need per **DL-67** — reusing it for a curated conversational context would blur that distinction |
| **Group** | Rejected as a representation. An entity group carries targets, never vocabulary, participation, or interaction context; Concierge's own execution may still use a native group internally as a target-set optimization (**DL-31**, **DL-55**), which represents nothing about the Merged Room itself |
| **Scene** | Rejected. A Merged Room's configured outcome may resolve to a Scene or script as its execution target (**DL-55**), but a Merged Room is never itself a Scene |
| **Label** | Not adopted. No proven consumer requires it, and the integration-facing label-management API remains unverified, matching **OD-68**'s own unresolved finding — this does not decide or preempt **OD-68** |

**Assist and Conversation must never receive a native Merged Room projection** — not only because none
is needed, but because one would be unsafe: [contextual-vocabulary.md](../models/contextual-vocabulary.md)'s
"resolution compiles down to native targets" rule means HTBW's vocabulary layer already resolves a
term to a concrete, governed entity/device target set **before** any native targeting occurs. A native
Area or Label standing in for a Merged Room would let Home Assistant's own **built-in** conversation
agent resolve it directly through native area-slot matching (`https://contributors.home-assistant.io/core/internals/assist-pipelines/`,
`https://www.home-assistant.io/voice_control/aliases/`), bypassing HTBW's curated participation,
exclusions, and the **DL-66** Exposure ceiling for exactly the interaction context **DL-67** exists to
curate.

**Constituent removal uses the existing model, with no new rule.** A deleted constituent Area produces
a broken reference under the existing deletion-is-directional model above (**DL-31**); an affected
vocabulary term becomes `broken_mapping` exactly as [contextual-vocabulary.md](../models/contextual-vocabulary.md)
already defines; historical configuration is preserved and no stale membership is implied; a Repairs
projection is created only where **DL-65**'s configuration-invariant eligibility test is independently
satisfied — never merely because a target became unavailable.

**Command-routing, no-match, and native-fallback behaviour are explicitly not decided here.** They
belong to **OD-62**, which owns the retrieval/command surface and custom sentence and intent
definition, and are recorded there as evidence — resolved as **DL-69**, immediately below.

### Governed conversational retrieval and command resolution (DL-69)

Resolves **OD-62**. Full acceptance record is **DL-69** in
[decision-ledger.md](../governance/decision-ledger.md); this section is the canonical model.

**Home Assistant retains its documented Voice pipeline and execution facilities in full. HTBW supplies
governed household meaning at the Conversation extension point and pre-resolves it before any native
targeting occurs.**

| Claim | Documentation | Proves | Does not prove |
|---|---|---|---|
| The Assist Pipeline runs wake word, Speech-to-Text, Conversation/Intent, Text-to-Speech in order | `https://contributors.home-assistant.io/core/internals/assist-pipelines/`, `https://contributors.home-assistant.io/core/internals/assist-pipelines/` | The documented stage sequence and WebSocket run API | Nothing about HTBW-specific vocabulary or command semantics |
| A Conversation entity implements `async_handle_message(user_input: ConversationInput, chat_log)` and receives `text`, `context`, `conversation_id`, `language` | `https://contributors.home-assistant.io/core/entities/conversation/` | The documented custom-agent extension point and its documented input fields | That any additional metadata (confidence, Area, device beyond an optional pipeline-level `device_id`) is available |
| An Intent carries `hass`, `platform`, `intent_type`, `slots`, `text_input`, `language` | `https://contributors.home-assistant.io/core/internals/intents/` | The documented Intent object shape | A confidence score or alternative transcript |
| The Conversation API returns `continue_conversation`, a `conversation_id`, and a `response` of type `action_done`, `query_answer`, or `error` (`no_intent_match`, `no_valid_targets`, `failed_to_handle`, `unknown`) | `https://contributors.home-assistant.io/core/internals/conversation-api/` | Home Assistant's own documented no-match/error taxonomy and multi-turn tracking | That a custom agent may see recognition confidence or a ranked alternative-candidate list |
| Custom sentences may extend or create an intent, with slots and a templated conversation response, via a sentence trigger | `https://www.home-assistant.io/voice_control/custom_sentences/` | A native, documented mechanism for household-declared phrases and responses | That native sentence matching can be intercepted, re-ranked, or confirmed by an external agent |
| `light.turn_on` accepts brightness, color, color temperature, effect, and transition as **optional** parameters | `https://www.home-assistant.io/integrations/light/` | That omitting these parameters is supported | That omission universally restores a previously set brightness — actual behaviour is device/integration-specific |

**DL-30 result**: the native Voice, Conversation, and Intent facilities fully satisfy the pipeline,
recognition, and execution requirements; **HTBW's residual, proven gap is household-specific
Vocabulary, context resolution, cardinality, and a no-match/fallback safety boundary** — see
[contextual-vocabulary.md](../models/contextual-vocabulary.md). No parallel Speech-to-Text, Assist
Pipeline, Conversation, Intent, or execution engine is built.

**The unified command-resolution sequence, the cardinality rule, the no-match/native-fallback
invariant, conversational retrieval classes, pre-answer filtering, and the honest response vocabulary
are all recorded in** [contextual-vocabulary.md](../models/contextual-vocabulary.md) **and**
[failure-and-degradation.md](failure-and-degradation.md) **rather than restated here.**

### HTBW capability exposure and self-consumption (DL-114)

Resolves **OD-81**. Full acceptance record is **DL-114** in
[decision-ledger.md](../governance/decision-ledger.md); this section is the canonical model.

> **Every decision above governs HTBW consuming Home Assistant. This section governs the inverse: HTBW
> publishing governed capability into Home Assistant for a resident's own automations, scripts,
> blueprints, and dashboards to call.** The two directions are not symmetrical merely because both
> reference the same platform.

A restricted general publishing posture is accepted — a **category** of publishing may be
constitutionally available under the restrictions below. **This does not mean every eligible-looking
value shall be published**; each child decision (**OD-23**, **OD-68**, and any future instance)
retains full responsibility to independently prove semantic fit, disclosure safety, retention
acceptability, interaction semantics, platform support, and projection lifecycle for its own specific
case.

**Authority invariant, for every surface type** (restating **DL-31** and `stewardship.md`'s "An
obligation may be projected, but never surrendered" pattern, generalized, not invented): the
determining owning responsibility retains the authoritative value or effect; the published
representation is a projection or adapter, never a second authority; native Home Assistant state never
supersedes HTBW's own constitutional state; a caller cannot acquire authority merely through access to
a published service, entity, or event; every system-of-record mutation flows through the owning
responsibility's own governed interface.

| Category | Posture |
|---|---|
| **Services** | Accepted with restrictions — owning-responsibility authority retained, identical Operational Trust evaluation and Decision Trace for every invocation, caller claims never treated as Identity Assertions, parameters as Declarations/Request-Parameters only (**DL-113**), no raw system-of-record mutation, no Identity Fusion/confidence-threshold/policy bypass, no debug-only or private-orchestration exposure. Contract states owner, semantics, **DL-76** Action-Risk-derived authorization, result status (reusing Operational Trust's existing outcome vocabulary), trace reference, side effects, idempotency/retry, and a contract version (distinct from **DL-104**'s record-version identity) |
| **Events** | Accepted with restrictions — a native bus event is a publication/transport representation of an HTBW Domain Event, never the canonical governed event itself and never an undocumented command channel. Eligible where stable, resident-useful, sourced from an already-governed Domain Event, and safely disclosure-gated. Retention: Recorder *may* retain configured event types (independently verified supported); HTBW builds no second Recorder, and the governed Domain Event follows its own **DL-47** retention independently, exactly as **DL-111** already established for the Trace component versus Recorder's `purge_keep_days` |
| **Entities** | Accepted only under stronger, disclosure-classified restrictions — forced by **DL-34**'s audience-composition requirement colliding with entity state's structural lack of audience evaluation. Operational, non-person-bearing capability state (availability, Mode, aggregate values) is eligible, matching the already-accepted **DL-61** pattern. **MUST NOT**, as broadly-readable entity state: resolved Person, Identity state, confidence band, numeric confidence, care/health information, policy-sensitive state, or internal reasoning state (already absolutely prohibited at any surface, **DL-46**). A bare `known`/`unknown`/`ambiguous` Person-resolution state is itself identity-bearing disclosure and remains excluded even without naming who — distinct from **DL-41**'s freely-publishable capability-level `unavailable`. An entity is always a projection: restoration/reload derives from HTBW's own authoritative state, and resident interaction with a controllable entity is a governed request, never a direct system-of-record mutation. Publishing an entity never grants or requires native Assist exposure (**DL-66**, unaffected) |
| **Household objects** | Accepted only as governed invocation-time Request-Parameters — a direct, narrow generalization of **DL-69**'s own "pre-resolve before native targeting" pattern, composed with **DL-113**'s Fact/Declaration/Request-Parameter distinction. A vocabulary term supplied as a named service parameter is resolved privately, at invocation time, under the current governed Room Context; it never becomes a native alias, a published catalog, or a durable target list — the only outcome consistent with [contextual-vocabulary.md](../models/contextual-vocabulary.md)'s existing no-write-back rule |

**Self-consumption — two distinct strengths, not one.** Convergence on a common
responsibility-owned governed core is **SHOULD**: both the public Home Assistant adapter and any
internal HTBW call path converge on the identical owning-responsibility governed command path (same
Operational Trust evaluation, same Decision Trace composition, same effect semantics) before reaching
the system-of-record effect, without requiring identical Home Assistant transport for internal calls —
forcing identical transport would make Home Assistant's own service registry an undeclared, universal,
load-bearing dependency of HTBW's own internal operation (**DL-41**'s own prohibition), and would
degrade caller attribution for purely-internal calls, since automation/script-originated native calls
routinely carry `user_id=None` (**DL-104**). A future non-convergent exception requires its own
documented governed gap, reusing the existing **DL-30**/**DL-42** discipline. **Never bypassing,
weakening, or diverging from the governed core's own semantics is MUST** — already directly entailed
by generalizing [concierge-contract.md](../contracts/concierge-contract.md) prohibition 10 ("state
changes occur through the owning responsibility's governed interface") from Concierge specifically to
every responsibility. This clarifies, rather than replaces, that prohibition's previously undefined
"governed interface" language and [dependency-view.md](dependency-view.md)'s "Execution through
governed interfaces" terminus.

**Capability catalog — mandatory**, by explicit Owner policy. No capability may be considered
formally published without its required catalog entry. The catalog is classified as **ordinary
canonical documentation**, reusing Foundation's already-accepted ownership of capability descriptions
([concierge-contract.md](../contracts/concierge-contract.md) §2, [dependency-view.md](dependency-view.md))
— it is not a **DL-43**/**DL-47** governed record and creates no new Storage, Artifact, or Catalog
responsibility. Catalog coverage for a governed household-object parameter documents only that a
vocabulary-term parameter type is accepted and how it is conceptually resolved — **never a per-term or
per-household catalog of actual vocabulary content**, which remains prohibited exactly as the
no-write-back rule already requires.

**Caller attribution must remain truthful.** Native `Context.user_id` retains its native meaning as an
authenticated Home Assistant user identifier, independently re-verified terminal (see "Context and
actor-attribution propagation" and **DL-104**, above) — no native resolved-HTBW-Person field or
extension slot exists. Writing an HTBW-resolved Person into `Context.user_id` is false attribution,
worse than missing attribution, and is prohibited outright. Native Activity may truthfully show HTBW as
an integration, never the resolved household Person, unless independently established native
authenticated-user evidence genuinely supports it; HTBW's own Decision Trace remains the authoritative
place for governed requester/Person attribution. A caller-supplied Person reference parameter remains
a claim, never an Identity Assertion merely because a public contract accepts it (**DL-32**/**DL-38**).

**Child decisions — none preempted.** **OD-23** is constitutionally unblocked to proceed to its own
surface-choice step, subject to its own disclosure-classification proof. **OD-68**'s label-mechanics
residual is untouched. **OD-59** (**DL-66**), **OD-62** (**DL-69**), **OD-63**/**OD-64** (**DL-73**/
**DL-111**), **OD-69** (**DL-61**), **OD-70** (**DL-68**), and **OD-73** (**DL-113**) are each
independently re-verified closed and are not reopened. **OD-05** and **OD-30** retain their own
narrower residuals (numeric trace retention values; trace visibility surfaces) and are not absorbed.
**MCP/external-agent exposure (#185) remains entirely outside this decision** — native publication
here never itself authorizes external-agent exposure of any kind.

### Repairs is a surface, not an owner

**Repairs is the preferred Home Assistant surface for HTBW integration configuration defects and
administrator-correctable platform problems** — a Room whose constituent Area was deleted, a
vocabulary term whose target no longer exists, an unreachable connected-storage anchor.

| Rule | Statement |
|---|---|
| Repairs does not own the defect | The defect definition remains with the responsibility that detected it |
| Repairs is not an obligation store | A household obligation is Stewardship-owned and never becomes a Repairs issue |
| Repairs is not a Communication | A Repairs issue is not addressed to an audience and carries no Urgency entitlement |
| Ignoring is not acknowledgement | **Ignoring a Repair identifies nobody.** It is not a person-attributed acknowledgement of a Communication |
| Severity is not Urgency | `IssueSeverity` is a developer-facing platform ladder, not resident-facing Urgency. Resident-facing `Alert`/`Warning` severity (R5, below) is a second, distinct non-Urgency platform ladder — neither is adopted as an HTBW Urgency value (**DL-77**) |

Adoption scope is resolved as **DL-65**, below.

### Repairs adoption scope (DL-65)

Resolves **OD-60**. Full acceptance record is **DL-65** in
[decision-ledger.md](../governance/decision-ledger.md); this section is the canonical model.

#### Defect State versus Repairs Projection

**HTBW Defect State is authoritative; the Repairs issue is a projection of it, never the reverse.**
Verified directly against official Home Assistant developer documentation for the Repairs platform:

| Verified platform behavior | Finding |
|---|---|
| An integration calls `async_create_issue` / `async_delete_issue` itself | Home Assistant performs **no independent defect detection** — the integration is the sole authority on whether its own defect state exists |
| `is_persistent` only controls dashboard visibility across a restart | It does not cause Home Assistant to re-detect anything; a non-persistent issue simply stops showing until the integration recreates it |
| **Ignoring an issue does not delete or resolve it** | An ignored issue remains in the registry, suppressed from the dashboard, **until the integration deletes it or the resident completes its repair flow** |
| A fixed issue is removed by walking its `RepairsFlow` | Only a successful repair flow, or the integration's own deletion call, ends an issue's existence |

**This discharges DL-30's burden of proof for the projection model**: Home Assistant's own registry has
no way to learn a defect resolved except being told so by the integration that detected it, which is
precisely the `HTBW Defect State → Repairs Projection` model this decision adopts. HTBW does not
maintain a second, parallel defect store — the owning responsibility's own existing state (a DL-41
capability outcome, a broken governed reference, a detected configuration invariant) **is** the Defect
State, and Repairs is the surface it drives.

#### The Repairs eligibility test

A condition is Repairs-eligible only where **all** of the following hold:

1. It is a **configuration or dependency defect** an administrator can correct through Home Assistant's
   own administrative surfaces (config entries, options, entity/area/label registries) — never through
   ordinary Room Setup, Stewardship's care flow, or a resident's ordinary request.
2. It is **not** a difference Truth, Identity, or Stewardship already resolves through their own
   accepted current/`unknown`/reduced-confidence/obligation vocabulary.
3. It **names or implies no household obligation, care, health, or performance**.
4. It is a **standing configuration or dependency state**, not a transient runtime outcome that
   resolves itself as evidence or availability changes.

| Category | Genuine Repairs candidate? | Owner | Governing decision |
|---|---|---|---|
| Missing or invalid capability dependency (Connected Storage unavailable, a missing integration or provider) | **Yes** | The responsibility that declared the dependency | **DL-41** |
| A broken governed reference (a Room's selected Primary Authority, an Asset relationship, a caretaker reference, a vocabulary target pointing to a deleted native object) | **Yes** | Room Configuration / Foundation | DL-31, DL-45 |
| Two configuration records simultaneously claiming exclusive Primary Authority for one Environmental Purpose | **Yes** — a configuration invariant ordinary runtime evaluation cannot resolve on its own | Room Configuration | **DL-62**, **DL-65** |
| A native Area proposal diverging from an explicit HTBW selection | **No** — a configuration condition, visible through Room Configuration's own lifecycle | Room Configuration | **DL-60** |
| A native Assist exposure setting diverging from HTBW Exposure | **No**, by the same general rule — the specific reporting mechanism remains **OD-59**'s own | Room Configuration | **DL-65**, OD-59 |
| A native Label diverging from the authoritative Asset Type | **Only the reconciliation failure**, never the Asset Type itself, which is never at risk | Foundation | **DL-65**, OD-68 |
| A persistent Truth conflict, by itself | **No** — Truth records it via Domain Event; only becomes Repairs-eligible where the owning configuration responsibility independently identifies a genuine defect behind it | Truth records; Room Configuration (or the relevant owner) raises | **DL-63**, **DL-65** |
| An Identity Assertion outcome (`unknown`, `unavailable`, `ambiguous`) or an assertion's validity/applicability state | **No** — self-resolving, re-evaluated fresh per interaction | Identity | **DL-64** |
| A Provider-Derived Environmental Indicator's reported value | **No** — the provider's own data, not an HTBW defect | Truth | **DL-62** |
| A Stewardship obligation (tuning, humidity, filter replacement) | **Never** | Stewardship | Confirmed unchanged |
| A dashboard projection differing from another projection | **No** — projections are never authoritative and never each other's defect | The owning projection's responsibility | DL-61 |

#### Fixable versus informational

A Repairs issue is **fixable through a `RepairsFlow`** only where HTBW can deterministically correct
the underlying configuration itself, non-judgmentally — for example removing a stale reference to a
deleted object. It is **informational-only** where correction requires a household judgment HTBW must
not make on its own — for example choosing which of two claimed Primary Authorities to keep. **Repairs
never becomes configuration authority**: every fixable flow performs exactly the change a resident
could otherwise make through Room Setup or the native registries.

#### Severity

`IssueSeverity` has exactly three values, per Home Assistant's own developer documentation:

| Severity | Home Assistant's definition | HTBW mapping |
|---|---|---|
| `CRITICAL` | "Considered reserved, only used for true panic" | **Essentially never claimed by HTBW** |
| `ERROR` | "Something is currently broken and needs immediate attention" | A capability currently unavailable (**DL-41**), or a reference currently broken |
| `WARNING` | "Something breaks in the future... and needs attention" | A configuration condition that has not yet blocked anything but warrants review |

**Severity is derived only from the owning responsibility's own already-accepted state** — never from
Stewardship significance, Operational Trust Urgency, or resident-facing consequence (**DL-46**,
**DL-77**) — preserving the existing boundary rather than creating a new one.

#### Ignore lifecycle and re-raise

**Ignoring an issue never changes HTBW's own Defect State.** Per the verified platform behavior above,
an ignored issue is merely suppressed from the dashboard; the owning responsibility continues to treat
its underlying condition exactly as before, and **ignoring is not evidence that the defect was
addressed** — consistent with **DL-96**'s existing rule that ignoring is not a person-attributed
acknowledgement.

**Re-raising invents no timer or second lifecycle.** Because Home Assistant persists an issue until
HTBW itself deletes it, "re-raise" is simply the owning responsibility's own **existing**
state-evaluation trigger — a Room Configuration change, a DL-41 capability re-check, a startup
reconciliation — recreating the issue if the underlying condition still or again holds. No new
schedule, timer, or event model is created; this mirrors the discipline already applied to DL-63's
persistent-conflict recording and DL-64's rejection of fixed validity windows.

---

## Representation strategy

The accepted representation rule is **DL-31** in
[../governance/decision-ledger.md](../governance/decision-ledger.md). It governs how HTBW references,
extends, and projects Home Assistant objects. The **persistence model** for governed HTBW records is
settled by **DL-46** and **DL-47**; the remaining **representation mechanism** — config entry,
subentry, or private storage — is the residual part of **OD-01**.

### The rule

> **Home Assistant remains authoritative for native registry objects and for every property those
> objects natively own.**
>
> **HTBW references native objects by their stable Home Assistant identifiers and retains only the
> additional information required to satisfy an HTBW constitutional requirement.**

| Rule | Statement |
|---|---|
| Reference, do not copy | Native data is **read from Home Assistant when needed**. It is not copied into HTBW storage for convenience |
| No duplicate maintenance | **No resident may be required to maintain the same information twice** |
| Prefer native representation | Where an HTBW concept benefits from native visibility, discovery, state, automation, targeting, dashboards, actions, Area relationships, or entity behaviour, prefer creating or using a native representation over a parallel object hierarchy |
| Extension by reference | An HTBW extension attaches meaning **to** a native object. It does not absorb it |
| Precise ownership language | Never write *"Home Assistant owns the HTBW concept."* Distinguish **semantic definition**, **native representation**, **extension data**, **runtime state**, and **registry authority** |

Once an HTBW concept has a native representation: Home Assistant is authoritative for the registry
object, its native fields, and its native relationships; HTBW holds only the governance, meaning,
stewardship, identity, continuity, policy, explainability, or historical information that is not
natively represented; and HTBW references the native object by its stable identifier.

### The three representation categories

| Category | Definition | Members |
|---|---|---|
| **1 — Referenced and extended** | The native object exists independently of HTBW | Area, Floor, Device, Entity, Label, Person, Config Entry |
| **2 — Represented natively** | The concept originates in an HTBW requirement but benefits from a native representation the integration creates and manages | Asset Device, Asset-derived Entity, managed classification Label |
| **3 — Governed HTBW records** | No sufficient native representation exists | Merged Room (confirmed, **DL-68**), Decision Trace, Communication, Temporal Record, Preservation Hold, Evidence Package, Stewardship Obligation, Continuity Preference |

Category 3 still **references** native objects where a relationship exists, still avoids copying
native definitions, and may still project into native surfaces. **A projection never becomes the
authoritative HTBW record.**

### What every extension must define

1. Native object type · 2. Native stable identifier · 3. HTBW extension type · 4. HTBW owner ·
5. Additional fields retained · 6. Native fields explicitly **not** copied · 7. Behaviour on rename ·
8. Behaviour on Area or Floor move · 9. Behaviour when unavailable · 10. Behaviour when disabled ·
11. Behaviour when removed · 12. Tombstone or historical-reference behaviour · 13. Repair behaviour
for a broken reference · 14. Projection behaviour, if any · 15. Explainability and historical
implications.

Rename, Area change, and Floor change require **no synchronisation**, because nothing was copied. A
removed native object produces a **broken reference**, which is reported through the Repairs boundary
above and never silently rewritten in history.

### Deletion is directional

| Case | Rule |
|---|---|
| Deleting an HTBW extension of a **referenced** native object | **Never deletes the native object.** The extension is removed; the Area, Device, Entity, Person, or Label remains |
| Deleting an HTBW extension of an **HTBW-created** native object | May remove the native representation **only** where HTBW created it, the relationship is explicitly governed, the user is authorised, and referential and historical consequences have been evaluated |
| Removing an association | Removes participation. It deletes nothing |
| Removing a managed Label | Removes a **projection**. It never changes the authoritative HTBW classification |
| Native object deleted outside HTBW | Produces a broken reference. **Historical references are never silently rewritten**, and HTBW does not recreate the object without governed user intent |

Home Assistant supports integration-initiated device removal through the opt-in
`async_remove_config_entry_device` pattern; where a native representation HTBW created is removed,
that supported pattern applies.

### Home Assistant First applies to storage and retention

> **Home Assistant owns Home Assistant data. HTBW consumes it.**

The representation rule above is a rule about **models**. It applies identically to **storage and
retention**: where Home Assistant already governs and retains the information, **HTBW creates no
parallel store and no second retention model**.

| Home Assistant governs and retains | HTBW does |
|---|---|
| Recorder state history and long-term statistics | Consume through the boundary. **No copy for the purpose of having a copy** |
| Entity state and attributes | Consume as evidence. Truth governs Facts; it does not restate state |
| Device state and registry data | Reference by stable identifier |
| Person state and `user_id` linkage | Reference and extend. No parallel person store |
| Area membership, floors, labels, aliases | Reference. No parallel registry |
| Recorder retention and purge | **Follow it.** HTBW does not run a second purge over native history |
| Native metadata | Reference. Never mirror for convenience |

**Duplication requires a governed gap, never a preference.** The only justification for an HTBW
record alongside a native one is a documented governance requirement that Home Assistant cannot
satisfy — recorded under the ordered burden of proof (**P21**, **DL-30**) and reviewed in the
temporal and communication capability reviews below. Convenience, query shape, performance
speculation, and *"it is easier to own it"* are not justifications. **Wanting longer retention is not
a gap**; it is a reason to extend retention through Connected Storage, not to copy native history.

**HTBW builds no second Recorder.** Native state history has one owner. An HTBW governed record
alongside it exists to carry governance that Recorder cannot express — classification, versioning,
Tombstones, Preservation Holds — and never to restate the state itself.

Where a gap **is** established, the extension governs; it does not replace. A native record remains
authoritative, and a purged native record resolves to *"no longer retained"*, never *"never
existed."* **The presence of Connected Storage changes none of this** — it does not transfer
ownership of native data, and external history is an HTBW **extension**, never a replacement for
Home Assistant history, which remains the source while it is available.

**Extending retention beyond the Home Assistant window is a Connected Storage capability**, with its
own dependency and its own configured window. Without Connected Storage, HTBW follows the available
Home Assistant storage and retention boundaries: capabilities that need no external artifact remain
available, and those that do are **unavailable** rather than degraded into a local store. See
[connected-storage.md](connected-storage.md).

**Home Assistant is also the storage provider itself.** It owns the network-storage connection —
protocol, mount, credentials, and administration — and HTBW selects none of them. HTBW's ownership
begins only after a valid storage dependency has been made available (**DL-44**). Home Assistant
First applies to the storage *connection* exactly as it applies to storage *content*: HTBW does not
build what the platform already provides.

### Object-by-object representation

Read together with the object distinctions above: that table says which concepts are **not the same
thing**; this one says **how each is referenced, extended, and projected**.

| Concept | Native HA object | Native authority | HTBW relationship | Extension owner | HTBW data retained | Native projection | Duplication prohibited | Residual question |
|---|---|---|---|---|---|---|---|---|
| Area | Area | Name, picture, `floor_id`, `aliases`, `labels`, assigned temperature and humidity entities | Reference by area ID | Foundation | None beyond the reference | Not applicable | Area name, picture, floor, aliases, labels | — |
| Floor | Floor | Native floor object | Reference | Foundation | None beyond the reference | Not applicable | Floor definitions | **OD-10** — whether Floor is a first-class HTBW scope. Developer documentation unverifiable |
| Room Configuration | Area (constituents) | The Areas themselves | Extends one or more Areas | Foundation (Room Configuration) | Participation, exposure, vocabulary, exclusions, Room Help, capability exposure, composite-fact inputs, experience endpoints | Not applicable | Anything the Area natively owns | **OD-11** |
| Merged Room | None | Not applicable | References constituent Areas or Rooms | Foundation (Room Configuration) | Merged interaction, participation, vocabulary, and experience semantics | **None (DL-68)** | Constituent Area definitions | Resolved — **DL-68** |
| Existing Device | Device | Identifiers, manufacturer, model, `model_id`, serial number, versions, `via_device`, `area_id`, config entries | Reference by device ID | The responsibility using it | Participation and governed references only | Not applicable | A competing device registry; native device metadata | — |
| Existing Entity | Entity | `unique_id`, entity ID, state, attributes, device and area assignment | Reference by entity ID; read state as evidence | The responsibility using it | Participation, evidence role, governed references | Not applicable | A competing entity registry; native state as a second current-state authority | — |
| Asset | Zero, one, or many Devices | Whatever native objects exist | Semantic definition is HTBW's | Foundation (asset model) | Identity, descriptive knowledge, documentation references, limits, relationships | See Asset Device | Native device metadata | — |
| Asset Device | Device | The registry entry, once created | **Created and managed by the integration** where the Asset has no native backing. *Amended 2026-12-01 by **DL-158** (Model B): **every** governed Asset has one HTBW-owned Asset Device; identifiers derive from the stable HTBW Asset identifier, never a name; a product integration's Device is an **Attached Device** held by reference* | Foundation (asset model) | The device ID, plus Asset extension data | The Asset made visible to dashboards, automations, targeting, and Assist | Re-creating a Device for an Asset that already has one; *(DL-158)* treating another integration's Device as HTBW's, or forking it by registering its identifiers | — |
| Asset-derived Entity | Entity | The registry entry and the published state | Created by the integration where the state is useful natively | The responsibility that determines the value | The entity ID and the determination inputs | Attention or obligation state made consumable natively | A second authority for the value it publishes | **OD-69** |
| Label | Label | The label object | Reference; and create and manage a **reserved subset** | Foundation | Which managed labels are HTBW-maintained | The projection mechanism itself | A competing general-purpose label system; deleting or overwriting resident labels | **OD-68** |
| Asset Type | Label (projection only) | The label object, not the classification | Authoritative in HTBW | **Foundation (asset model)** | The authoritative type value and its change history | Managed reserved Labels, derived | Requiring residents to maintain type and labels separately | **OD-68** |
| Person | `person` entity | Name, picture, device trackers, optional user association, access flags | Reference by the native Person | **Distributed** — each extension keeps its own owner | Consent, identity-evidence associations, roles, preferences, obligations, communication and external-service references | Not applicable | A second Person record; native name, picture, presence relationships, or user association | — |
| Person-associated tracker or evidence source | `device_tracker`, and other native evidence | The association and the tracker state | Consumes the resulting evidence | Identity | The **Identity Evidence Association** — person-specific reliability, claim applicability, freshness, family, consent — and assertion records | Not applicable | A duplicate person-to-tracker registry | **DL-32**, **DL-38**, **DL-39** |
| Unknown Person | **None — and none is created** | Not applicable | An Identity Assertion outcome carrying no Person reference | Identity | The assertion only, expiring with it | **Never projected** | Creating a Person named *Guest*, *Visitor*, *Unknown*, or similar to carry a policy | **DL-33** |
| External camera or video evidence | Owned by the providing integration | The media, its identifiers, and its retention | **Referenced**, never copied | Concierge, within a reconstruction | The reference, the times, and the stated relationship to a hypothesis | Not applicable | Copying media in order to correlate it; asserting that a clip depicts an actor | **OD-40**; **DL-35** |
| HTBW Config Entry | Config Entry | The entry and its data | HTBW's own configuration | Foundation | HTBW configuration | Not applicable | — | — |
| Referenced provider or integration configuration | Another integration's Config Entry, conversation agent, or Assist pipeline | Credentials, endpoints, model and connection configuration | **Selects or references** the already-configured capability | The responsibility governing its use | Allowed use, disclosure constraints, authority constraints, orchestration policy | Not applicable | Credentials, endpoints, model configuration, connection information | **OD-67** — closed as **DL-93** (#132, accepted); this representation mechanism confirmed |
| Communication | None equivalent | Not applicable | Governed HTBW record | Foundation defines; Concierge decides delivery | The full Communication model | Delivery surfaces; Household Inbox as a projection | Treating a notification as the Communication | **DL-142** |
| Decision Trace | Logbook / Activity (partially) | The native entry, if one is written | Governed HTBW record | Concierge | The full trace | Optional native entry as a projection | Treating a native entry as the trace | **DL-129** |
| Temporal Record | Recorder rows (partially) | The native rows | Governed HTBW record | The owning responsibility | Change Records, Domain Events, Snapshots, versions | Not applicable | Treating recorder history as governed history | **OD-01** residual |
| Stewardship Obligation | Calendar or `todo` (partially) | The projected item | Governed HTBW record | Stewardship | Significance, accountability, state, escalation intent | Calendar or `todo` item | Treating list completion as fulfilment | **OD-23** |
| Continuity Preference | None | Not applicable | Governed HTBW record | Continuity | Person-scoped and room-scoped preferences | Not applicable | Treating media-player state as the preference | — |
| Native name | Device name, Entity name | The name itself, including a registry name the resident set | **Read through the native reference** | Not applicable | Nothing | Not applicable | An independently maintained HTBW name for the same object | — |
| Native Assist alias | Alias on an **entity, Area, or Floor** | The alias | **Read.** May seed a contextual term. *Amended 2026-12-01 by **DL-156**: an **Entity**'s name (Default name = first alias) and aliases are **authoritative** for ordinary single-Entity vocabulary, and may be written after explicit household acceptance that discloses the effect on other assistants* | Not applicable | Nothing; the seed becomes an HTBW term, not a stored alias | Not applicable | An HTBW alias store; automatic write-back; automatic import over a household term; *(DL-156)* writing a contextual, group, or Merged Room term into native aliases | — |
| Contextual Vocabulary term | None | Not applicable | HTBW extension held **by reference** to the native target | Foundation (Room Configuration) | Term, target set, scope, exclusions, mapping source | **None — never projected as a native alias** | Duplicating native names as HTBW vocabulary merely to reproduce them | **OD-13** |
| Assist exposure | Per-entity, per-assistant exposure | Whether an assistant may target the entity | **Read and narrowed, never bypassed** | Operational Trust narrows use; Room Configuration narrows participation | Nothing | Not applicable | Treating a contextual term as exposure, or exposure as authority | **OD-59** |

> **HTBW must never create a native Person to represent someone it cannot identify.** A *Guest*,
> *Visitor*, or *Unknown* Person would write a fiction into a registry HTBW does not own, and would
> make an unidentified stranger indistinguishable from a household member. **Unidentified people
> require no Person object and no enrollment** (**DL-33**). A Person the household deliberately
> creates for a *specific* non-resident is a different thing entirely — that person is **known**.

### Representation scenarios

| # | Situation | Required architectural result |
|---|---|---|
| 1 | An existing Area receives a Room Configuration | Name, picture, floor, and native metadata are **read from Home Assistant**. Room Configuration stores only interaction extensions. **An Area rename requires no synchronisation** |
| 2 | Two Areas participate in a Merged Room | The Merged Room **references** both. Constituent definitions are not copied, native changes remain visible through the reference, and merged interaction semantics stay HTBW-owned |
| 3 | Stewardship initiates an Instrument Asset | The integration creates a native Device through the supported registration pattern; managed reserved Labels mark it; **Asset Type is authoritative as Instrument**; the resident maintains no matching labels by hand; HTBW retains only Instrument-specific extension data |
| 4 | An Asset's attention state becomes adverse | The determination stays with the responsibility that owns it — obligation state is **Stewardship's**, current conditions are **Truth's**. The value is **projected** through a native Entity so native automations and orchestration can consume it. **The Entity is a projection, never a competing authority**, and the determination remains explainable to its inputs and policy |
| 5 | A resident changes Asset Type from Furniture to Antique | The authoritative type changes through the governed HTBW mechanism, only HTBW-managed labels are reconciled, **resident-created labels are untouched**, the change is recorded, and **a projection failure never changes the authoritative type** |
| 6 | A resident removes an HTBW-managed Asset label | **The authoritative Asset Type is unchanged.** The missing label never reclassifies the Asset. Whether the projection is restored, reported through Repairs, or left pending reconciliation is **OD-68** |
| 7 | A native Person is extended with mailbox and calendar references | **No second Person record is created.** Native data stays native; HTBW retains only governed extension references; **each extension keeps its own owner** |
| 8 | The native Person is renamed, or its picture changes | HTBW reads the updated native values. **No synchronisation exists, because nothing was copied** |
| 9 | HTBW uses an already-configured capability | HTBW **selects** the existing configuration through a supported selection mechanism. Credentials, endpoints, and model configuration are **not copied**. HTBW stores only its own governance. **OD-67 closed as DL-93 (#132, accepted)** |
| 10 | A referenced Device is deleted outside HTBW | The reference becomes **unresolved and is reported**, historical references are **not rewritten**, and HTBW does not recreate the Device without governed user intent |

### Verified platform basis

| Claim | Documentation |
|---|---|
| Device properties, and manual device registration by an integration against a config entry | `https://contributors.home-assistant.io/core/integrations/device-registry/` |
| Integration-initiated device removal is opt-in through `async_remove_config_entry_device` | `https://contributors.home-assistant.io/core/integrations/device-registry/` |
| `entry_type` accepts only `None` or the `service` member — **there is no extensible device-level classification field** | `https://contributors.home-assistant.io/core/integrations/device-registry/` |
| Entity registration requires a stable `unique_id`, with documented acceptable and unacceptable sources | `https://contributors.home-assistant.io/core/entities/registry/` |
| Labels apply to areas, devices, entities, automations, scenes, scripts, and helpers, and can be used as targets | `https://www.home-assistant.io/docs/organizing/labels/` |
| A configuration entry can be selected, returning its entry ID, optionally filtered to one integration | `https://www.home-assistant.io/docs/blueprint/selectors/` |
| A conversation agent can be selected, returning its ID; an Assist pipeline can be selected | `https://www.home-assistant.io/docs/blueprint/selectors/` |
| Person links device trackers and may be associated with a user account | `https://www.home-assistant.io/integrations/person/` |
| A device tracker's state is a zone name, `Home`, `Not home`, `unavailable`, or `unknown` — **the granularity is the zone, never a Room or Area** | `https://www.home-assistant.io/integrations/device_tracker/` |
| `tracking_type` distinguishes **position** trackers from **connection** trackers, and a connection tracker **assumes** the device is in its associated zone while connected | `https://www.home-assistant.io/integrations/device_tracker/` |
| Legacy device trackers carry neither `tracking_type` nor `in_zones`, and are scheduled for removal in the first half of 2027 | `https://www.home-assistant.io/integrations/device_tracker/` |
| Assist uses entity, Area, and Floor names **and configured aliases**; aliases may be added to an entity, an Area, or a Floor | `https://www.home-assistant.io/voice_control/aliases/` |
| Configured aliases are **not used by Assist alone** — they may also be used by Google Assistant | `https://www.home-assistant.io/voice_control/aliases/` |
| The **same alias may be applied to entities in different Areas**, matched in conjunction with the Area name | `https://www.home-assistant.io/voice_control/aliases/` |
| Entities must be exposed per assistant, to prevent sensitive devices being controlled inadvertently by voice | `https://www.home-assistant.io/voice_control/voice_remote_expose_devices/` |

> **Device class is not extensible at the device level.** `entry_type` supports only `None` and
> `service`, and device classes are **entity** classifications drawn from per-domain enumerations.
> **HTBW must not claim a custom device class of "Asset", and must not repurpose native registry
> fields.** Labels are the native classification projection.

> **Not verified:** any API for creating or managing Label objects from an integration, and the Floor
> registry developer pages. **No links are recorded for them, and none are fabricated.** The
> architectural requirement for a managed classification projection stands; **its mechanism is
> OD-68**, and **OD-10** is unaffected.

> **No native Device-level alias is documented**, and **no integration-facing alias-writing capability
> is documented** — Home Assistant describes alias editing as a resident interface action. Neither is
> claimed here. **Do not describe native aliases as globally unique, globally conflicting,
> Area-scoped, Device-scoped, or assistant-scoped**; the documentation supports none of those
> characterisations, and explicitly describes reusing one alias across Areas.
>
> *Annotated 2026-12-01 (**DL-156**, #217).* Re-verified at Core `2026.12.0b3`: Devices still have no
> aliases; Entity aliases are an **ordered** list whose first slot may be the Entity's Default name. The
> Home Assistant UI now documents per-assistant semantics: "Assist uses all aliases equally", "Amazon
> Alexa uses only the first alias", "Google Home uses the first alias as the main name and the rest as
> alternatives". So alias **order is assistant-scoped in effect** for Alexa and Google, though not for
> Assist. Core exposes `entity_registry.async_update_entity(name=…, aliases=…)`; **an integration-facing
> developer-documentation contract for it is still not found** and remains a DL-30 residual before any
> HTBW write path ships.

> **Not verified:** any native Room-level or Area-level BLE proximity capability, and any native
> *kiosk* concept. **Device tracker granularity is documented as the zone**, and a connection tracker's
> zone is documented as an **assumption** while connected. **HTBW must not claim native Room-level
> presence detection, and must not treat a kiosk account as anything other than a Home Assistant
> user account.** Native tracker evidence therefore supports **Household Presence**; **Room Presence
> requires evidence whose Room granularity is actually grounded**, and where it is not, no Room
> Presence claim is asserted. **OD-16** is bounded accordingly.

### Names, aliases, and contextual vocabulary

The same reference-and-extension rule governs household language. **Native naming information may
seed an HTBW contextual term. A seed is not synchronisation, and nothing is ever written back.**
*(Amended 2026-12-01 by **DL-156**: for ordinary single-Entity vocabulary the native Entity name and
aliases are authoritative, and a household-accepted edit of them is written as native configuration.
The rule above continues for contextual terms.)*

| Rule | Statement |
|---|---|
| Native authority | Home Assistant owns native names, native aliases, native exposure, and native object identity |
| Extension by reference | A contextual term attaches Room-scoped household meaning **to** the native target |
| No duplicate maintenance | A resident who named an object in Home Assistant is **never asked to name it again** to make it usable |
| Native projection only where appropriate | A contextual term is **not** projected as a native alias, because it may name a group, a capability, or a Room-dependent target that no alias can carry — and because configured aliases reach assistants beyond Assist |
| No reverse synchronisation | A native rename never overwrites a household-defined term, and an HTBW term never rewrites a native alias. *(DL-156: a household-accepted single-Entity name or alias is written **as** native configuration, not synchronised from an HTBW term; contextual terms are never written)* |

> **Where a native target concept already expresses the required set safely — an Area, a Floor, a
> label, a domain, a device class, or a documented intent slot — prefer the native target and record
> which was used.** Retain HTBW resolution only where Room-specific participation, exclusions,
> grouping, or household meaning is additionally required. This is **DL-30** applied to language.

**Derived recognition forms of a configured term are HTBW-internal.** They are generated from the
household's own term, they are never written to Home Assistant, and they create no native alias, no
native object, and no additional exposure.

The full rule, the seed-once lifecycle, recognition forms, and Merged Room treatment are in
[../models/contextual-vocabulary.md](../models/contextual-vocabulary.md). **OD-14 is resolved by it.**
**OD-70** and **OD-13** are untouched.

---

## Temporal capability review

Conducted under **P21** against official Home Assistant documentation. The full review, with
documentation links and the reviewed capability list, is recorded in
[adr-temporal-record-model.md](adr-temporal-record-model.md).

### Patterns to evaluate before designing an HTBW alternative

Each of the following must be evaluated before any HTBW equivalent is designed:

- `old_state_id` or equivalent prior-state linkage
- Context ID
- Parent Context ID
- User Context ID
- Deduplicated attributes
- Recorder retention
- Long-term statistics
- Config-entry update and migration patterns
- Assist pipeline event context

### Gaps that justify extension

These, and only these, justify an HTBW temporal extension:

| Gap | Consequence |
|---|---|
| No per-record purge exemption | A Preservation Hold is unimplementable natively |
| No governed-record versioning | A Decision Trace cannot reference the policy version it applied |
| No governed non-entity subjects | Room, Merged Room, Asset, Person, obligation, session, and incident retrieval cannot be expressed |
| No governed-Fact semantics | Historical Facts cannot be represented |
| No field-level historical redaction | Attribute exclusion is permanent and class-level, and cannot redact a recorded row |
| No Tombstone distinction | Removal and absence become indistinguishable |
| No per-record retention classification | Floors and ceilings cannot coexist per record class |
| No durable structured Decision Trace | Activity records execution causality (2026.9, **R1**), not decision explainability — the governed meaning OD-29/**DL-129** assigns to the Decision Trace |
| No Preservation Hold semantics | Holds have no native representation |

### Purged native records

When a referenced native Home Assistant record has been purged, the governed HTBW reference must
resolve to **"no longer retained"** — never **"never existed."** Silently converting a purged record
into an absent one is a false statement about the household.

**The explanation survives the purge without a copy.** The accepted Fact that Truth recorded — its
Statement, confidence at the time, Provenance, and Freshness — remains available and carries what was
material to the decision. **It was never a copy of the native row, and it must not be widened into
one** (**DL-46**).

**Storage helper documentation was not verified during this review, and no link to it is recorded.**
**OD-01's residual must not be closed on assumed Storage helper behaviour.** Two facts about config
entries *are* verified and narrow it: Home Assistant documents config entries and subentries as
**configuration data created and removed by the user through the UI**, which makes them structurally
unsuitable for immutable historical records.

---

## Communication capability review

Conducted under **P21** against official Home Assistant documentation, version **2026.8.2**. The full
review, with verified documentation links, capability list, and gaps **G1**–**G11**, is recorded in
[adr-resident-communication-and-delivery-separation.md](adr-resident-communication-and-delivery-separation.md).
Communication's own persistence mechanism and Home Assistant representation (**OD-42**) are resolved as
**DL-142** — see
[adr-communication-object-persistence.md](adr-communication-object-persistence.md).

> **Home Assistant is used for delivery. It is not used for communication governance.**

### Patterns to evaluate before designing an HTBW alternative

- `notify` entities, `notify.send_message`, and notify groups
- `persistent_notification.create` / `dismiss` / `dismiss_all`, and `notification_id` replacement
- Companion `tag` replacement, `clear_notification`, and `timeout`
- `assist_satellite.announce`, `ask_question`, and `start_conversation`
- `tts.speak` and `tts.say`
- `alert` `repeat`, `can_acknowledge`, `skip_first`, and `done_message`
- `todo` incomplete-item state and its triggers
- `mobile_app_notification_action` and `mobile_app_notification_cleared`, including
  `context.id`, `context.parent_id`, and `context.user_id`
- `authenticationRequired` action step-up

`assist_satellite.start_conversation` is the natural implementation of the **retrieval
conversation**; `announce` is the natural implementation of **content-free indication**.

### Gaps that justify extension

| Gap | Consequence |
|---|---|
| No audience model | P32 has no native anchor; targets are entities, never people |
| No cross-surface communication identity | *"Was this conveyed?"* is natively unanswerable |
| Delivery is fire-and-forget | `Delivered` and `Presented` are natively unattestable for most surfaces |
| Acknowledgement is not person-attributed at the domain level | Acknowledgement requires HTBW-side identity binding |
| **No suppression record** | Directly defeats **P27** |
| Acknowledgement is not guaranteed to arrive | Unknown must be representable and must never decay into *not acknowledged* |
| No governed retention for notifications | Retention floors cannot be honoured natively |
| No tombstone for a cleared or purged notification | Removal and absence become indistinguishable |
| Urgency is per-platform and non-portable | Urgency must be an HTBW concept mapped downward |
| Escalation is retry only — `alert.repeat` never changes audience | Confirms that retry and escalation are distinct |
| `alert` is condition-driven, not communication-driven | Cannot represent a Communication whose subject is an Obligation |

### Misuse to avoid

- **`todo` is an outstanding-obligation surface, not a communication inbox.** Do not conflate them.
- **`alert` is a retry implementation, not an escalation model.** Its `repeat` list changes timing,
  never audience.
- **Do not adopt the Home Assistant notification object as the HTBW Communication object.**

### Documentation not verified

> **Dashboard visibility semantics, `media_player` delivery semantics, and voice-satellite indicator
> behaviour were not verified during this review, and no links to them are recorded.** Open decisions
> **OD-43**, **OD-55**, and **OD-57** must not be closed on assumed behaviour in those areas.

**Update (DL-53):** Dashboard view visibility and `media_player` delivery semantics were subsequently
located and verified for the Delivery Surface capability decision — see the Home Assistant First
review in [adr-resident-communication-and-delivery-separation.md](adr-resident-communication-and-delivery-separation.md#delivery-surface-capability-model-dl-53).
**Voice-satellite indicator (light/LED) behaviour remains not verified**, and no link to it is recorded
anywhere in this repository; **OD-55** and **OD-57** still must not be closed on assumed behaviour
there.

---

## Platform capability review

Conducted under **P21** and the **P21 burden of proof** in [principles.md](principles.md).
Documentation version **2026.8.2**. This is the durable architecture record of the platform alignment
review. It records what was evaluated, what remains, and which decision each finding affects.

### Documentation reviewed

| Capability | Documentation | Verified |
|---|---|---|
| Architecture overview | `https://contributors.home-assistant.io/architecture/big-picture/` | Yes |
| Entity registry | `https://contributors.home-assistant.io/core/entities/registry/` | Yes |
| Device registry | `https://contributors.home-assistant.io/core/integrations/device-registry/` | Yes |
| Area registry | `https://contributors.home-assistant.io/core/integrations/area-registry/` | Yes |
| Built-in intents | `https://contributors.home-assistant.io/core/internals/built-in-intents/` | Yes |
| Repairs platform | `https://contributors.home-assistant.io/core/integrations/repairs/` | Yes |
| Repairs | `https://www.home-assistant.io/integrations/repairs/` | Yes |
| Recorder | `https://www.home-assistant.io/integrations/recorder/` | Yes |
| Activity | `https://www.home-assistant.io/integrations/logbook/` | Yes |
| History | `https://www.home-assistant.io/integrations/history/` | Yes |
| To-do list | `https://www.home-assistant.io/integrations/todo/` | Yes |
| Person | `https://www.home-assistant.io/integrations/person/` | Yes |
| Conversation | `https://www.home-assistant.io/integrations/conversation/` | Yes |
| Backup | `https://www.home-assistant.io/integrations/backup/` | Yes |
| Tags | `https://www.home-assistant.io/integrations/tag/` | Yes |
| Areas | `https://www.home-assistant.io/docs/organizing/areas/` | Yes |
| Labels | `https://www.home-assistant.io/docs/organizing/labels/` | Yes |
| Exposing entities to Assist | `https://www.home-assistant.io/voice_control/voice_remote_expose_devices/` | Yes |
| Local Assist pipeline | `https://www.home-assistant.io/voice_control/voice_remote_local_assistant/` | Yes |
| Wyoming Protocol integration | `https://www.home-assistant.io/integrations/wyoming/` | Yes |
| Wyoming Protocol specification | `https://github.com/OHF-Voice/wyoming` | Yes |
| Wyoming app packaging reference | `https://github.com/rhasspy/wyoming-addons` | Yes |
| Media player (building-block integration) | `https://www.home-assistant.io/integrations/media_player/` | Yes |
| Music Assistant integration | `https://www.home-assistant.io/integrations/music_assistant/` | Yes |
| Music Assistant player support and provider precedence | `https://www.music-assistant.io/player-support/` | Yes |
| Music Assistant / Home Assistant integration relationship | `https://www.music-assistant.io/integration/` | Yes |
| Music Assistant `search` action | `https://www.home-assistant.io/actions/music_assistant.search/` | Yes |

> **Not verified during this review:** the Floor registry and Label registry developer pages, which
> did not resolve. **No links are recorded for them, and none are fabricated.** **OD-10** must not be
> closed on assumed Floor-registry behaviour.

### Native capability evaluated, and the outcome

| Native capability | Evidence | HTBW extension required | Remaining constitutional gap | Decision affected |
|---|---|---|---|---|
| Area registry, including `aliases`, `floor_id`, `labels`, and assigned temperature and humidity entities | Area registry attribute table | Room and Merged Room only | No interaction context; no participation or exposure state | **OD-61** |
| Entity and device registries, `unique_id`, `via_device` | Registry documentation | Asset and Capability only | Registry objects carry no household meaning | **OD-01** |
| Person entity, `user_id` linkage, administrator and local-access-only flags | Person integration | Roles, authority classes, evidence association | No household role model; administrator is binary — **never treated as care, guardianship, or proxy-consent authority** (**DL-56**, **DL-57**) | **DL-39**, **DL-40**, **DL-56**, **DL-57** |
| Device tracker states, `tracking_type`, `in_zones`, coordinates and `gps_accuracy`, and the Person-to-tracker relationship | Device tracker integration | Person-specific reliability, claim applicability, freshness, correlation | **Zone granularity only**, and a connection tracker assumes its zone. No Room-level presence, and no person-specific reliability | **OD-16** |
| Assist entity exposure | Exposing entities to Assist | HTBW Exposure, which is a different concept | Native exposure governs assistant targeting, not resident perception | **OD-59** |
| Built-in intents, including `name` / `area` / `floor` / `domain` / `device_class` slot combinations, and `HassRespond`, `HassNevermind`, `HassGetState`, `HassBroadcast` | Built-in intents | Room-scoped vocabulary, groups, exclusions, Merged Room semantics | No Room-scoped vocabulary; broadcast targets satellites, never an audience | **OD-13**, **OD-14**, **OD-52** |
| Conversation, custom sentences, `intent_script`, custom intents | Conversation integration | Governed retrieval scopes and authority filtering | Conversation owns no records and no authority | **OD-62** |
| Repairs issue registry, `severity`, `is_fixable`, `is_persistent`, `learn_more_url`, ignore semantics, `RepairsFlow` | Repairs platform documentation | Defect definition only | Ignoring identifies nobody; severity is developer-facing | **DL-65** |
| To-do entities, with `item_added`, `item_completed`, `item_removed` triggers and completion conditions | To-do list integration | Obligation, significance, accountability, escalation | Completion is a list state, not proof that care occurred | **OD-23** |
| Recorder, `purge_keep_days`, `recorder.purge_entities`, include and exclude filters | Recorder integration | Governed retention, holds, tombstones | Purge is global or entity-scoped; there is no per-record exemption | **DL-47**, **OD-01**, **OD-39** |
| Activity, and `logbook.log` custom entries | Activity integration | Decision Trace | Activity now records execution causality (2026.9, **R1**), never full decision explainability (identity, evidence, governance context, alternatives, policy version) | **DL-129** |
| History panel export and the history REST endpoint | History integration | Governed export scope | Export is entity-scoped and ungoverned | **Resolved — DL-130** (OD-35), **DL-136** (OD-09) |
| Backup, automatic backup, and backup result reporting | Backup integration | Nothing for platform-resident state | Connected storage is outside backup scope unless deliberately placed within it | **Resolved — DL-133** (OD-36), **DL-136** (OD-09) |
| Tag scan events carrying `tag_id`, `name`, and `device_id` | Tags integration | Confidence banding and evidence fusion | A tag identifies an object and a scanner, never a person | **OD-16** |
| Labels across areas, devices, entities, automations, scenes, scripts, and helpers | Labels documentation | Nothing | Labels are flat, global, and ungoverned | — |
| Assist pipelines, Wyoming, local speech-to-text and text-to-speech | Local Assist pipeline | Identity evidence governance | Speech-to-Phrase is close-ended and does not support open-ended items out of the box | **OD-07** |
| Wyoming Protocol, as the audio and voice-service boundary — JSONL plus PCM; service types `asr`, `tts`, `wake`, `handle`, `intent`, `satellite`, `mic`, `snd`; `user-event` as the user-defined extension point; `select-program`; `info.satellite.area` | Wyoming Protocol specification and integration | Voice evidence production and governance | **No speaker, identification, verification, or biometric service type exists, and no speaker-evidence event exists.** `info.satellite.area` carries an area **name**, not a stable `area_id`, so it never resolves a Room by itself under **DL-31** | **DL-50** — adopted as the preferred voice-pipeline boundary; the protocol gap is recorded, not filled |

### Maintained integration and ecosystem capability evaluated

| Area | Capability | Position |
|---|---|---|
| Presence and identity evidence | Device trackers, companion-app signals, BLE presence projects, camera-based detection | **Consume as evidence.** HTBW does not build presence detection. A detection is never an Identity Assertion (**DL-06**) |
| Media | Media players and established media-management projects | **Consume.** HTBW does not re-implement media routing or library management. A Session is not media-player state |
| Music catalog, search, discovery, and semantic resolution | Music Assistant, where configured and available | **Consume as the preferred semantic music-resolution boundary.** See *Music Assistant capability review* below |
| Video/general-content catalog, search, and semantic resolution | A configured specialized content resolver, where one exists; device/provider execution mechanisms below it | **Boundary established, no product mandated.** See *Video and general media/content resolution* below |
| Autonomous lighting and comparable policy add-ons | Third-party engines that decide and act on their own | **Permitted, under an explicit delegation boundary.** See below |
| Transport | Matter, Z-Wave, Zigbee, ESPHome | **Consume.** No governance implication |

### Music Assistant capability review

Reviewed under the same **P21** Home Assistant First burden of proof as the rest of this document,
against `https://www.home-assistant.io/integrations/music_assistant/`,
`https://www.music-assistant.io/player-support/`, `https://www.music-assistant.io/integration/`,
`https://www.home-assistant.io/actions/music_assistant.search/`, and
`https://www.home-assistant.io/integrations/media_player/`.

**Verified official capability:**

- The Music Assistant integration is an official Home Assistant integration (no custom component
  required) that connects to a Music Assistant server and exposes MA players as Home Assistant
  `media_player` entities.
- Music Assistant provides semantic catalog and resolution actions — `music_assistant.search`
  (library and all connected providers, by `media_type`: artist, album, audiobook, playlist, podcast,
  track, or radio), `music_assistant.get_library`, `music_assistant.get_queue`,
  `music_assistant.play_media`, `music_assistant.play_announcement`, and
  `music_assistant.transfer_queue`.
- `media_player.play_media` run through a Music Assistant player accepts a track/artist/album name, an
  artist-and-track combination, or a streaming-provider URI/URL as `media_content_id` — not only a raw
  provider identifier.
- User attribution is supported: `media_player.play_media` runs as the Home Assistant user issuing the
  call when that user matches a configured Music Assistant user; `music_assistant.play_media` and
  `music_assistant.search` additionally accept an explicit `username` field to attribute or scope a
  request to a specific Music Assistant user's library and provider filtering.
- Player providers: **"if Music Assistant has a provider of its own for a device, use it. The Home
  Assistant route is a fallback for devices with no native provider, not an alternative to one."**
  (`music-assistant.io/player-support/`). A native Music Assistant player provider is preferred; a
  Home Assistant Media Player is a supported fallback for a device with no native provider, through
  the Music Assistant Home Assistant Plugin.
- Basic playback control (play, pause, stop, volume, mute, and the other standard `media_player`
  actions and states) is native `media_player` functionality, available through the configured target
  Room media capability independent of Music Assistant's semantic layer.

**HTBW position, consistent with the general Media row above:**

Music Assistant, where configured and available, is the preferred specialized music catalog, search,
discovery, and semantic content-resolution capability. Concierge expresses music intent; Music
Assistant resolves supported music content; the configured target Room or Merged Room media capability
(a native Music Assistant player provider, or a supported Home Assistant Media Player fallback)
executes playback. **HTBW does not recreate Music Assistant catalog, search, or provider-resolution
behavior in Concierge**, and does not preserve a provider-specific production workaround (a static
genre-to-favorite map, direct provider-catalog search, or similar) as HTBW architecture merely because
production used it before Music Assistant was available — see the *Production provenance* section in
[continuity-use-cases.md](../scenarios/continuity-use-cases.md).

**Graceful degradation without semantic degradation.** If Music Assistant is unavailable, basic
`media_player` operations remain available through the configured target Room media capability where
the platform still supports them. A Music Assistant-dependent semantic request (search, artist/album/
playlist/genre resolution, library browse) follows
[failure-and-degradation.md](failure-and-degradation.md)'s governed fallback and honest-response
vocabulary (**Unavailable**, **Clarification required**, and the rest) — HTBW does not silently
substitute a different provider, a static mapping, or an unrelated favorite, and does not claim a
search or selection succeeded when Music Assistant could not perform it. This is a direct application
of the already-accepted rule that **"a failed HTBW Vocabulary match must never silently authorize an
unrelated or materially broader native action"** ([failure-and-degradation.md](failure-and-degradation.md),
*Honest response vocabulary for conversational retrieval and command resolution*); the same rule
governs a failed semantic music resolution.

This review found no requirement for an HTBW-owned music catalog, library, or provider-resolution
store. The finding resolves to *consume a native/ecosystem capability* under the existing Media row,
named here because Music Assistant is the specific capability the desired household music experience
depends on.

**Release 1.0 music decision and Music Assistant MCP (DL-183, Owner decision 2026-12-19).**
Re-verified against Music Assistant 2.11.1 and Home Assistant 2026.12.2
([music-assistant-mcp-impact-assessment.md](music-assistant-mcp-impact-assessment.md); research
outcome ANSWERED). Music Assistant now has a built-in MCP server. Home Assistant's MCP Client imports
it and Home Assistant's MCP Server serves it again. **That changes no row of this review.**

- **Home Assistant** provides the native control boundary: media player entities and actions, Music
  Assistant actions, player availability and state.
- **Music Assistant** owns the music experience engine: library, discovery, providers, queues,
  playback, grouping and queue transfer.
- **Concierge** owns the household experience: intent, Person and Room context, Person preferences,
  authorization, output selection, orchestration, Continuity, conflict resolution and explainability.
- **Room Configuration** stays the authority for input and output device relationships.
- **Continuity** reuses supported Music Assistant capabilities. `music_assistant.transfer_queue` is
  the native mechanism to evaluate for moving a listening experience. Queue transfer has **not**
  passed BehavesWell runtime acceptance.
- **MCP.** Music Assistant MCP is not a Release 1.0 Core dependency, and Core adds no MCP client
  (#185). Exploration is deferred to Release 2.0 Extended Intelligence as research only.
- **Production.** The Production MCP exposure is a separate security investigation under #224.
- **Production reference behaviour.** The pause, duck, TTS and resume scripts on Production are
  reference behaviour. They are not implemented Core functionality and have no Owner runtime
  acceptance as Core.

### Video and general media/content resolution

**No official Home Assistant or HTBW-adjacent capability review was found that establishes a
video/general-content equivalent of Music Assistant** — a specialized, provider-neutral catalog,
search, and semantic content-resolution capability for video or other non-music media. This is a
genuine, narrow gap, not a documentation omission: no accepted ADR, model, or contract names one.

**The gap is closed at the smallest necessary scope: the responsibility boundary, not a product
choice.** The pattern already accepted above for music generalizes directly, without redesigning
Experience Family 1 (target-Room resolution) or Experience Family 2 (Continuity, the Music Assistant
decision itself):

```
Resident content intent ("Play The Godfather")
        -> Concierge (provider-neutral; Concierge Contract prohibition #19)
        -> the configured specialized content resolver, where one exists
           (content identity -> candidate source(s) -> selected source)
        -> device/provider execution (below the resolution boundary)
        -> the resolved target Room or Merged Room's configured media capability
```

**Four distinct stages, not three:** requested content identity; candidate source(s) capable of
satisfying it (an owned/local source, a streaming/provider source, or another configured source — see
[asset.md](../models/asset.md)'s **Service** object for an external provider relationship as a
Foundation-governed candidate); the selected source, where more than one candidate exists; and the
device/provider execution mechanism. **This review does not decide source-selection policy** (whether
owned media, a particular provider, or any other preference is preferred) — that remains open, to be
governed later, and is not invented here merely because the boundary now exists to hold it.

**Device/provider execution reuses the existing decision-authority discipline, not a new construct.**
A future Apple TV/tvOS deep-link, Universal Link, URL scheme, or other provider-specific execution
mechanism sits **below** the resolution boundary, at the same place in the architecture as an
**execution host** (**DL-50**, above): *"it decides nothing — it runs HTBW's own capability because
the integration process cannot, and every decision remains with the responsibility that owns it."*
Applied here: a device/provider execution mechanism carries out a resolution the content resolver (or
Concierge, where no specialized resolver is configured) already made; it is never where content
identity or source selection happens, and its syntax is never Concierge vocabulary. This review
establishes the extension point and makes no implementation decision about any specific mechanism.

**Basic transport remains provider-neutral today**, independent of this gap: `media_player`'s standard
actions (`play`, `pause`, `stop`, volume, and current state —
[integrations/media_player/](https://www.home-assistant.io/integrations/media_player/)) already
operate against the active media experience on the target Room's configured capability without a
resident needing to name the application or device, exactly as Experience Family 2 already established
for music.

**Ambiguity uses existing authority, not a new confidence model.** Where requested content has more
than one materially plausible match (for example, a title matching several films or several versions),
the already-accepted rule applies without modification: *"Clarification required | More than one
authorized, contextual interpretation remains"* ([failure-and-degradation.md](failure-and-degradation.md));
context may narrow the match where governed context is sufficient, and HTBW does not silently select a
materially different title merely because some candidate is executable.

**Acceptance pattern** (reusing Experience Family 1 target-Room resolution and Family 2 Continuity
without modification):

| Given | Then |
|---|---|
| Resident in the target Room says "Play The Godfather" | Target Room resolved per Family 1; content resolved; execution occurs through that Room's configured media capability — the resident never names the application, provider, or device |
| Resident elsewhere names the target Room explicitly ("…in the Living Room") | Same resolution and execution path as above; the interaction-origin Room supplies no Living Room state (Family 1) |
| Requested content exists only as owned/local media, only through a configured streaming source, or through both | Content identity is unchanged; candidate source(s) are represented without this review preferring one; source selection, where governed, happens below Concierge |
| A future Apple TV/tvOS deep-link (or other provider mechanism) becomes the configured execution path | It executes below the resolution boundary under the DL-50 decision-authority discipline; Concierge vocabulary, Room Configuration, and Continuity are unaffected |
| Requested content cannot be resolved by any configured resolver | Governed failure/degradation applies (**DL-41**-style capability-unavailable reporting); HTBW does not fabricate a match or claim playback succeeded |
| Content resolves but device/provider execution fails | Resolution success and execution failure stay distinguishable in the Decision Trace (see [decision-trace.md](../models/decision-trace.md)) |

### New HTBW capability avoided

The review found **no requirement for a new HTBW responsibility, store, history mechanism, escalation
ladder, or source of truth.** Every finding resolved to *consume a native capability*, *record a
distinction*, or *govern an existing capability more precisely*.

### Execution host for an HTBW capability

**This document previously addressed apps — formerly add-ons — only as third-party engines that decide
and act, governed as a delegation boundary under OD-66.** An app, container, or host application used
as the **execution host for HTBW's own capability** is a different thing, and it was nowhere addressed.
That omission was **OD-80**, **resolved 2026-08-25 as DL-50** and recorded in
[adr-wyoming-compatible-voice-evidence-runtime.md](adr-wyoming-compatible-voice-evidence-runtime.md).

**The distinction is not cosmetic.** A third-party engine under **OD-66** *decides and acts on its own*
and is governed as a delegation. An execution host **decides nothing** — it runs HTBW's own capability
because the integration process cannot, and every decision remains with the responsibility that owns
it. Governing one as the other would either grant a runtime authority it does not have, or refuse a
run-time arrangement that carries no authority at all.

**Two things are already settled and are not held open by OD-80.**

| Settled | Statement |
|---|---|
| **Availability** | Where an execution host is declared and is missing, unreachable, or incompatible, the capability is **unavailable and names why** under **DL-41**. **HTBW does not emulate it**, does not substitute an approximation, and does not silently reduce the capability to something weaker sharing its name |
| **Manifest requirements** | A hard `manifest.json` `requirements` entry is an **all-or-nothing gate for the entire integration**. A dependency that is optional to a capability **must not be declared there**, or a degraded capability becomes a total setup failure. This is verified behaviour, not a precaution |

**What DL-50 decided.** A capability that cannot execute inside the integration process **may declare
an execution host**, named in its dependency declaration and in the Decision Trace. **The rule is a
per-capability declared host; a Home Assistant app is the reference deployment and not the
architecture**, because **P25** keeps Home Assistant the first implementation environment and not a
constraint, and apps exist only on some installation types. **The Wyoming protocol is the preferred
voice-pipeline interoperability boundary** wherever HTBW requires runtime audio, discharging the
**DL-30** burden at step 2 — and Wyoming is a protocol, never an HTBW component, with no third-party
voice project becoming a mandatory dependency.

**Three boundaries are unaffected by it.** Data residency is now **DL-120** (speaker-biometric
Identity processing, Home Production-local only) and **DL-119**'s general trust-boundary test,
consuming this section's execution-host concept without altering it. Third-party
engines that decide and act remain **OD-66**. **HTBW acquires no host operating-system
administration**, consistent with the storage boundary — HTBW's ownership begins only once a valid
host has been made available, and covers what HTBW runs there and how it governs it.

### Home Production (HA-Prod) trust boundary (DL-119)

**Data residency, deferred above, is answered here.** A **Home Production (HA-Prod) member** is an
explicitly governed resource — a service, App instance, execution host, or storage connection/
namespace, **never a whole physical machine by default** — currently named by a valid,
**Operational-Trust-owned admission record**, which cites a stable **Foundation-typed resource
reference** (`{Subject Type, Subject ID, Version Identity}`, the existing **DL-104** Governed
Reference shape) and carries its own Effective/Recorded Time. **Absent such a record, a resource is
not a member** — regardless of network reachability or address, VLAN or subnet, physical household
co-location, or whether it is configured in, invoked by, or discovered through Home Assistant.

**Ownership is split, not unified.** Foundation types and holds the stable resource reference
(identity only — *what is this thing* — no trust judgment, reusing **DL-104** unchanged).
**Operational Trust** owns a separate, versioned **admission record** (the trust/policy decision —
*is this referenced resource trusted as HA-Prod, as of when, within what scope*) that **cites**,
never embeds inside, Foundation's reference — the identical "consumes rather than owns" pattern
Operational Trust already applies to Stewardship's Significance Declaration
([operational-trust.md](../models/operational-trust.md) §Consumes). This preserves **"Foundation
feeds everything and consumes nothing"** precisely: Foundation never authors or consumes an
admission judgment.

**Four classes, never collapsed:**

| Class | Meaning | Example |
|---|---|---|
| **HA-Prod member** | Admitted under the test above | A governed App explicitly commissioned as production infrastructure; one declared NAS storage connection |
| **Governed external dependency** | Configured/authorized/invoked by HA-Prod, but its own compute/storage occurs outside the boundary | OpenAI STT/TTS, Nabu Casa cloud — "configured by Prod" never means "inside Prod" |
| **HA-Dev / non-production** | Explicitly classified outside HA-Prod | Outside regardless of co-location, private addressing, or running Home Assistant itself |
| **Unclassified / unadmitted resource** | Reachable or discoverable, but no admission record exists | An unknown local server is treated exactly as an external provider for a capability requiring HA-Prod locality — absence of admission, not absence of reachability, controls |

**HA-Dev.** A transfer from an HA-Prod member to HA-Dev is a boundary crossing for any capability
whose policy requires HA-Prod locality (**OD-07**'s rule, specifically) — a narrow, Owner-stated
exclusion, never widened into a general production/development data-transfer policy, which remains
deliberately undecided.

**Connected Storage is not overstated.** Home Assistant's storage-connection abstraction and the
declared share/namespace HTBW's own governed namespace lives within are the membership subject.
**The backing NAS host is never itself assessed or admitted** (**DL-42**, **DL-44**, reused, not
reopened), and an unrelated share or service the same physical NAS happens to run is not a member
merely by co-location.

**Granularity** is the narrowest unit Home Assistant or HTBW already naturally configures — never an
invented finer atom, never an entire host by default. A single logical member may be implemented
across multiple physical hosts without multiplying membership records, extending **DL-87**'s
"network location is not identity" to hardware-implementation independence.

**Execution Host (DL-50) and HA-Prod membership remain orthogonal, not reopened.** A declared
execution host may independently be a member, a non-member, missing, HA-Dev, or external — DL-50's
own deferral ("data residency remains OD-07") is what this decision supplies.

**DL-87 is extended by analogy, not reopened.** A renumbered, re-VLANed, or re-subnetted admitted
resource retains membership automatically provided its admission record remains current, because
membership is keyed to the stable reference, never to a network coordinate. Transit infrastructure
(switches, routers, VLAN fabric) carrying traffic between two already-admitted endpoints is never
itself a membership subject.

**Membership is not universal disclosure and not a security certification.** An admitted resource
gains no access beyond its own authorized scope merely by being admitted — existing disclosure
architecture ([privacy.md](privacy.md), **DL-34**) is unweakened and unchanged. The accepted meaning
is precisely: *an explicitly governed participant approved to satisfy HA-Prod locality/residency
requirements within its authorized scope* — never zero-compromise-risk, verified-secure software, or
blanket access.

**No new lifecycle, no new Decision Trace field.** Admission, suspension, removal, and Prod/Dev
reclassification are ordinary versioned revisions to the Operational Trust admission record, reusing
**DL-104**'s identity/versioning and [temporal-record.md](../models/temporal-record.md)'s Effective/
Recorded Time unchanged; a reclassification is a new, dated record version, never a rewrite of prior
history, and capability eligibility changes prospectively only. A Decision Trace cites the existing
Governed Reference and the admission record's effective version/time (**DL-46**, **P30**) — no
packet-capture or network-telemetry subsystem is created or implied. Architecture may truthfully
record that a configured destination held a current admission record at the time; it may never claim
packet-level proof that no data could possibly have reached elsewhere.

**Operational Trust enforcement is precisely bounded.** For a mediated capability request, current
admission validity is checked before a resource is treated as HA-Prod-local; invalid or absent
resolves to **DL-41** unchanged. For unmediated external traffic, HTBW claims no routing control.

**No generic, extensible Environment Classification taxonomy is created.** Exactly three classes
exist because exactly three are decided — HA-Prod member, governed external dependency,
non-production — and a fourth remains its own future decision if one is ever needed.

---

## Native automations, scripts, and scenes

**HTBW must coexist with behaviour the household authored in Home Assistant.** Automations, scripts,
scenes, blueprints, and integration-generated behaviour are native participants. HTBW observes them.

| Rule | Statement |
|---|---|
| No ownership | HTBW does not own, absorb, replace, or require the rewriting of any native automation, script, scene, or blueprint |
| Reference, do not copy | HTBW references native objects by their platform identifiers rather than copying their definitions, unless a documented gap requires otherwise (**P30**) |
| Observation is evidence | What HTBW observes is recorded as a **Domain Event**, owned by the responsibility that observed it. It is not a Decision Trace |
| No fabricated trace | **HTBW never produces a Decision Trace for a decision HTBW did not make** |

Where the platform supplies the evidence, an observation may reference the automation, script, or
scene involved; the invoked action; the resulting state transition; the triggering event; the Context,
Parent Context, and User Context identifiers; the related entity, device, Area, Room, or person; the
initiating resident where attributable; the observable result; and the source integration where
identifiable. **Where the platform does not supply it, it is not inferred.** The evidence model is
**OD-64**.

---

## What Home Assistant context can and cannot establish

Recorded under **OD-38**, **resolved as DL-104** (accepted 2026-10-28, Issue #84, formal acceptance
review PASS).

| Context may support | Context does not establish |
|---|---|
| Correlation of related events into one reconstructable sequence | Semantic reasoning about why anything happened |
| A relationship between an initiating operation and a resulting operation, **where Home Assistant supplies that relationship** through a parent context | Causation beyond what that documented relationship supports |
| Resident attribution, **only where the platform actually supplies an attributable user** | A resident's identity where the platform supplies no user |

Context is **not** HTBW Version Identity, Object Identity, Record Identity, Correlation Identity, or a
Decision Trace: it correlates occurrences, as supporting native evidence only, and never identifies an
exact state of a governed record or records why a decision was reached. **DL-104** adopts an HTBW-owned
identity/reference model (opaque Version Identity for a revised Subject's exact state; a single
immutable Record Identity for a one-shot occurrence such as a Domain Event or Decision Trace;
correlation and causation expressed as references between these, never a separately-threaded token),
with Home Assistant Context referenced as supporting evidence only — formalizing, not redefining,
**DL-73**'s existing "same-context sibling execution event" / "`context_user_id` match" evidence tier.
**Not every governed trigger has a usable native Context** (confirmed against official Home Assistant
documentation), so Context was never adopted as the sole correlation mechanism. See
[../models/temporal-record.md](../models/temporal-record.md), "Identifier, Version Identity,
Correlation, and Causation (DL-104)" for the full model.

### Native evidence entering identity fusion

Native objects enter the Identity Fusion Function **by reference only** (**DL-31**), and each carries
the ceiling of what the platform genuinely supplies (**DL-30**, **DL-38**).

| Native source | May support | Must not be promoted into |
|---|---|---|
| Native Person state | Household Presence, at the granularity the platform supplies | Room Presence, or speaker attribution |
| Device Tracker, and its **source tracker** | Household Presence; zone membership as the platform reports it | A Room-level claim the tracker does not supply |
| Native zone information | The zone the platform reports | An HTBW Room, unless the deployment genuinely grounds the mapping |
| Authenticated user, and context user identifier | Authenticated Session Identity; Interaction Initiator **where the platform actually supplies a user** | The physical holder, the current speaker, or presence |
| Device and Entity identifiers | Stable reference for an Identity Evidence Association | A copied registry, or an identity of their own |
| Voice-assistant capture context | Endpoint Context, and the bound in which a voice match is meaningful | Any human identity |

**A native Person is derived from its trackers, and shares their evidence family.** Consuming the
native Person state and the trackers that produce it is **one contribution, not several** — a separate
entity identifier is not proof of independence, and neither is a separate integration.

**Room-level proximity detection and managed-endpoint human identity remain unverified.** No
integration-level documentation establishing native Room-level BLE detection, or a native kiosk
identity concept, has been verified. **A Room-Presence ceiling may therefore be claimed only where the
specific deployment's source genuinely supplies it**, and fusion must not be designed against any
particular proximity implementation or voice provider.

---

## Location and engagement capability review

Conducted under **P21** and the ordered burden of proof in **DL-30**. Each row records the capability
evaluated, the documentation status, the HTBW constitutional requirement being tested, and the
**burden-of-proof status**.

> **A burden is discharged only when the evaluation records the capability, the source documentation, the
> constitutional requirement, the remaining gap, and why the lower layer cannot practically satisfy it.**
> **An undocumented evaluation does not discharge the burden, and unverifiable documentation leaves the
> decision open.** Nothing below is asserted beyond what documentation supports, and **no capability is
> fabricated or assumed.**

| # | Capability evaluated | Documentation status | HTBW requirement tested | Burden status |
|---|---|---|---|---|
| **L1** | **Pet location** — any native primitive representing a Pet or its location | **No native primitive exists.** [Object distinctions](#object-distinctions) already records *Pet — None — No native primitive exists* | A Pet-subject Location Fact with confidence, provenance, freshness, and validity | **Step 1 fails on documented absence.** Steps 2–4 **not evaluated**; **not discharged** |
| **L2** | **Pet tag location** — deriving a Pet's Room from a worn tag, collar, or beacon | **Not verified.** Native tag scan events are documented, and they supply a tag identifier, a tag name, and the scanning device — **an interaction with a tagged object**, not a continuous location. No native worn-tag Room-location capability has been located | A Room-granularity Pet Location Fact | **Not discharged.** A tag-location claim may be published **for the tag**; a Pet-location claim at Room granularity may not be asserted from it |
| **L3** | **Device location** — native `device_tracker` and Person state as the source of *where is my phone?* | **Verified.** *"A device tracker's state is a zone name, `Home`, `Not home`, `unavailable`, or `unknown` — the granularity is the zone, never a Room or Area."* `tracking_type` distinguishes **position** from **connection** trackers, and a connection tracker **assumes** the device is in its associated zone while connected | A Device-subject Location Fact | **Discharged at zone granularity only.** Native capability satisfies *where is this device, by zone*. **HTBW adds governed meaning — subject typing, confidence, provenance, freshness, validity, preserved conflict, `unknown` — and builds no second device tracker.** A **Room-level** device claim is **not discharged** |
| **L4** | **Room-level device proximity** — any native capability placing a device in an Area or Room | **Not verified.** Explicitly recorded above: *"**Not verified:** any native Room-level or Area-level BLE proximity capability"* | Room-granularity Device and Person Location Facts; Room Presence ceilings | **Not discharged.** A Room-Presence or Room-level device ceiling may be claimed **only where a specific deployment's source genuinely grounds it**, and never by default |
| **L5** | **Room-level BLE proximity** — native Bluetooth or BLE integrations as a Room-granularity source | **Not verified.** No integration-level documentation establishing native Room-level BLE detection has been located | Room Presence and Room-level Location Facts | **Not discharged.** Fusion must not be designed against any particular proximity implementation |
| **L6** | **Companion App room attribution** — whether the Companion App supplies an Area or Room for an interaction or for the device | **Not verified.** Companion-app signals are documented as an evidence source; **no room-attribution capability has been located and none is claimed** | Room Context for a Companion App interaction; Room-granularity device location | **Not discharged, and not required.** **OD-73, resolved as DL-113**, does not rely on this capability — Room Context resolves via interaction-supplied Room or declared surface default, never device-location attribution |
| **L7** | **Mobile-surface Room Context** — resolving the Room a request is evaluated against, for a phone, wearable, Companion App, or browser session | **Not verified** as a native capability; **resolved architecturally**: Room Context is owned by Foundation, and [dependency-view.md](dependency-view.md) rule 6 is preserved by resolving via non-Fact inputs only | Room Context resolution; complete Decision Trace field 5 | **Resolved — OD-73 / DL-113.** Native device-location capability remains undischarged and is never required |
| **L8** | **Kiosk** — any native concept of a kiosk as distinct from a user account | **Not verified.** Explicitly recorded above: *"no native kiosk concept"* | Endpoint Context; probable Room context for a managed endpoint | **Not discharged.** *"HTBW must not treat a kiosk account as anything other than a Home Assistant user account"* |
| **L9** | **Recorder and history as a location-history store** | **Verified.** Recorder state history, long-term statistics, retention, and purge are documented and authoritative | Historical location explainability (**P27**) | **Discharged in Home Assistant's favour.** **HTBW builds no second Recorder and no parallel location history** (**DL-42**, **DL-46**). Durable explanation after native expiry is carried by the accepted **Fact**, not by a copied row. **Wanting longer retention is not a gap**; it is a reason to extend through Connected Storage |
| **L10** | **Areas, Floors, Devices, Entities, Person** as the referenced substrate for every Location Fact Subject | **Verified** for Area, Device, Entity, and Person. **Floor registry developer pages not verified** (**OD-10**) | Stable Subject references under **DL-31** | **Discharged.** Every Fact Subject is **referenced by stable identifier and never copied** |

### What follows from this review

- **Truth may publish a Location Fact only at the granularity its evidence actually grounds.** Zone-level
  evidence yields a zone-level Fact. *"Tom's phone is home"* is honest; *"Tom's phone is in the Den"* is
  not, unless the deployment supplies genuinely Room-grounded evidence.
- **HTBW builds no second device tracker, no second Recorder, and no parallel location history.** The
  governed meaning HTBW adds is subject typing, confidence, provenance, freshness, validity, coverage,
  preserved conflict, first-class `unknown`, and lifecycle — **never the position itself**.
- **A pet tag is evidence about a tag.** It is never independently evidence about the Pet's location, and
  it is **never** identity evidence about a person.
- **L1, L2, L4, L5, L6, L7, and L8 are open burdens.** Where the relevant documentation cannot be
  verified, the burden is not discharged and the decision remains open (**DL-30**). **No implementation may
  proceed on an undischarged row by assuming the capability exists.**

---

## Adaptive behaviour and delegation

Four classes must remain distinguishable. **Established third-party adaptive integrations are not
prohibited. What is required is an explicit delegation boundary and an honest statement of the
explainability limit.**

| Class | Who decided | Who executed | Explainability guarantee |
|---|---|---|---|
| **HTBW-governed adaptive behaviour** | HTBW | HTBW, through governed interfaces | Full. Governed, attributable, permission-checked, historically reconstructable, and carrying a Decision Trace |
| **HTBW-directed external execution** | HTBW | A native mechanism or an external integration | Full for the decision. HTBW retains the Decision Trace; the observation records the execution evidence Home Assistant supplies |
| **Delegated external adaptive behaviour** | Another policy engine | That engine | **Partial, and disclosed as partial.** HTBW may observe the resulting behaviour and must identify it as delegated where evidence supports that identification. HTBW must not claim to know the external engine's internal reasoning unless that reasoning was supplied as governed evidence |
| **Opaque or unattributed behaviour** | Unknown | Unknown | **Honest limitation.** HTBW reports what is known and does not invent the missing cause |

> **Reduced explainability must be disclosed, never concealed and never fabricated.** *"The lighting
> integration changed this, and I do not hold its reasoning"* is a valid and required answer. *"I
> decided this"* would be false.

**Execution is not decision.** An integration that carried out an HTBW decision is an **executor**,
and HTBW retains the Decision Trace. **Delegation is explicit**: it arises from a declared boundary,
not from the observation that an integration performed an action. Where no delegation was declared
and no decision-maker is evidenced, the behaviour is **opaque** — recorded with the actor that is
known and no claim about who decided.

The delegation boundary is **OD-66**.

---

## Native Experience

HTBW surfaces should feel like Home Assistant. Prefer HA navigation patterns, dialogs, selectors,
forms, configuration flows, and interaction conventions.

Residents should feel *"this is Home Assistant enhanced by HTBW,"* not *"this is a separate
application."*

UI placement never changes architectural ownership. A Room-oriented HTBW screen may present Room
Configuration, but Room Configuration remains Foundation-owned.

---

## Deliberately undecided

This refoundation does **not** decide whether each HTBW object becomes a Home Assistant config entry,
config subentry, device, entity, registry item, helper, or private storage record. **This includes
the persistence shape of Change Records, Snapshots, and Current Projections.**

That is a later technical design decision. It is recorded as an open decision:
**OD-01** in [../governance/decision-ledger.md](../governance/decision-ledger.md), which now owns
this residual alone. **OD-35** (resolved as **DL-130**), **OD-38** (resolved as **DL-104**), and
**OD-42** (resolved as **DL-142**) are each closed elsewhere and are not reopened or narrowed by this
document. The platform alignment review adds **OD-59** through **OD-67**, and none of them is
resolved here either.

Whether, and how, HTBW orchestrates a resident's hand-off to Home Assistant's own Area, Floor, and
Person creation surfaces — as distinct from the now-verified creation-mechanism restriction recorded
above — is **OD-91**. It is not resolved here either. *(Since resolved elsewhere: **OD-91** closed as
**DL-149**, amended 2026-11-06 — Tier 1 supported native creation through Home Assistant's documented,
admin-gated WebSocket commands from a custom panel, otherwise Tier 2 hand-off and resume. See the
Issue #192/OD-91 sections above. Note added 2026-12-01, #194 remediation.)*

Do not resolve them inside a contract, model, or scenario document.

---

## Home Assistant 2026.9 re-verification

> **This section is additive. It does not replace, amend, or invalidate the four capability reviews
> above, and it does not change their recorded documentation version.** Those reviews were conducted
> against documentation version **2026.8.2** and that evidence date stands as recorded. This section
> records a **separate, later re-verification** conducted 2026-09-08 under the monthly process in
> [../governance/home-assistant-release-review-standard.md](../governance/home-assistant-release-review-standard.md),
> against **Home Assistant Core 2026.9** (released 2026-09-02) and patch **2026.9.1**.
> **Everything here is a finding or a recommendation. Nothing here is an accepted decision.**
> Full review: **#179**.

### Verification pins

| Review | Documentation version | Status |
|---|---|---|
| Temporal capability review | **2026.8.2** | Re-verified 2026-09-08 against 2026.9 — **one row narrowed**, see **R1** |
| Communication capability review | **2026.8.2** | Re-verified 2026-09-08 against 2026.9 — **one row narrowed**, see **R4** |
| Platform capability review | **2026.8.2** | Re-verified 2026-09-08 against 2026.9 — **no row invalidated**; **R5** adds a distinction |
| Location and engagement capability review | **2026.8.2** | Re-verified 2026-09-08 against 2026.9 — **no row invalidated** |

**No previously verified row was found to be false.** Two were **narrowed** by new native capability.

### Re-verification rows, in the DL-30 five-part form

| # | Capability evaluated | Source documentation | HTBW requirement tested | Remaining gap | Why a lower layer cannot satisfy it |
|---|---|---|---|---|---|
| **R1** | **Activity decision causality** — the Activity details dialog now presents what started a change (a person, a state change, a schedule, an integration, or a restart), the automations or scripts it passed through, and the entity's own change, each step clickable, with navigation into automation traces and millisecond timestamps | Release notes 2026.9, *From what changed to why it changed* | Historical explainability (**P27**, **P28**); the Decision Trace | **Narrowed, not closed.** The recorded gap *"Activity records what changed, not why"* is now **partly satisfied for execution causality**. Native Activity still carries **no** identity assertion or confidence, evidence or provenance, context or household posture, authority or policy evaluation, alternatives considered, or policy version applied | **The native layer now satisfies execution causality and HTBW must not rebuild it.** The residual is governed meaning, which no native record represents (**DL-46**) |
| **R2** | **Automation trace per-step targets** — traces now show which entities, devices, and areas each step targeted | Release notes 2026.9, *Other noteworthy changes* | Referenceable execution evidence for a Decision Trace | **Not discharged.** Whether trace data is **programmatically retrievable by an integration**, and **for how long it is retained**, remains unverified. **#146 item 6** | **Not established.** Presentation improved; the integration-facing interface is undocumented, so the burden is not discharged (**DL-30**) |
| **R3** | **Actor projection into native context** — whether HTBW may attribute an event or service call to a resolved actor | WebSocket API (`Context` shape in `state_changed`, `call_service`, `fire_event`); Events page; Integration service actions page; Conversation API page | Attribution of a voice, kiosk, ambient, or physical-control interaction to the person HTBW resolved | **NOT VERIFIED — and this is deliberately not recorded as verified absence.** The documented `Context` is `{ id, parent_id, user_id }` and `user_id` denotes an **authenticated Home Assistant user**; the documented Conversation API inputs are exactly `text`, `language`, `agent_id`, `conversation_id`. **No supported native resolved-actor projection mechanism was verified in the official interfaces reviewed. Source and development-environment validation is required before concluding that no supported extension point exists** | **Not established, in either direction.** An undocumented evaluation does not discharge the burden, and **absence of documentation is not absence of capability** (**DL-30**) |
| **R4** | **Persistent notification replacement semantics** — updating an existing notification now fires `update_type` `updated` rather than `added` | Release notes 2026.9, *Backward-incompatible changes* | Presentation attestation; re-presentation semantics | **Narrowed.** Replacement is now distinguishable from creation. `updated` is still **not** attestation that anyone saw anything, so *"`Delivered` is not `Presented`"* remains natively unsatisfied. **#146 item 5** | **Native events report dispatch, not perception.** No native mechanism attests presentation for most surfaces |
| **R5** | **Resident-facing severity** — the Security dashboard gains an *Active alerts* section in which the household chooses which entities may trigger it and whether each is an `Alert` or a `Warning` | Release notes 2026.9, *Active alerts and favorites for the Security dashboard* | Urgency and interruption entitlement | **Two distinct native severities now exist and must not be conflated.** The previously verified row *"`IssueSeverity` is a developer-facing platform ladder and is not resident-facing Urgency"* **remains true and is unchanged**. Separately, a **resident-facing, household-declared, two-valued presentation severity** now exists. It carries **no audience, no entitlement, no interruption policy, no acknowledgement, and no obligation subject** | **The native gap is unchanged**: *"No audience model — targets are entities, never people."* A per-entity colour cannot carry an entitlement |
| **R6** | **Chart accessibility** — charts become a keyboard focus stop with per-point navigation, a screen-reader live region, and an audio tone per point; line and bar charts including the Energy device breakdown, **not** timelines, sankey diagrams, or network graphs | Release notes 2026.9, *Accessibility for charts!* | *Native Experience*; **P18** | **None for native charts.** | **Fully satisfied natively.** **An HTBW surface that renders its own chart now regresses accessibility relative to native**, so the native component is preferred |
| **R7** | **Device registry — child devices** — 2026.9 introduces child devices referencing `parent_device_id`; `config/device_registry/list` returns a mix of two entry kinds, and a child carries **no** `connections`, `via_device_id`, `entry_type`, `manufacturer`, `model`, `hw_version`, `sw_version`, or `serial_number`. A child with a null `area_id` **inherits its parent's area** | Developer blog, *Device registry WebSocket API changes* and *More device registry deprecations, new helpers and validation* | **DL-31** reference-and-extend; Device-subject Facts | **None architecturally.** Two conformance rules follow for future implementation: **never assume every device-list entry carries `entry_type`, `connections`, or `via_device_id`**, and **resolve a child device's Area by falling back to the parent when `area_id` is null** | **Fully satisfied natively.** **DL-31** already forbids copying the registry. The previously verified row *"Device `entry_type` supports only `None` and `service`"* is unchanged for regular devices |
| **R8** | **Cloud speech-to-text (Labs)** — a new cloud engine targeting accents, background noise, and non-English languages, available through **Labs**, which Home Assistant states **may not be a permanent addition** | Release notes 2026.9, *Test the new voice processing* | Voice interaction quality | **Not a dependency and must not become one.** A capability whose withdrawal is announced in advance cannot satisfy a **DL-41** dependency. A stated no-retention guarantee is **evidence, not a locality property**, and does not answer **OD-07** | **Out of scope for this boundary.** HTBW consumes speech-to-text output and does not select the engine. **Transcription quality is not speaker evidence**, and **DL-50** stands: speaker evidence never gates transcription |
| **R9** | **Connected-storage capacity reporting** — the Storage page shows per-mount usage with amber past 85% and red past 95% | Release notes 2026.9, *How full is your network storage?* | Artifact lifecycle (**DL-43**), dependency availability (**DL-41**) | **None.** **HTBW must not build a connected-storage capacity monitor** | **Fully satisfied natively.** **Capacity is not retention**: a full mount is a dependency-unavailable condition, not a retention outcome |

### What follows from this re-verification

- **The largest consequence is a simplification, not a gap.** Any planned HTBW work that would
  reconstruct immediate source attribution, automation lineage, or trace navigation is now
  **duplicative** and should be removed from scope by the decision that owns it — **OD-63**, **OD-64**,
  and **OD-29**. **This section recommends that; it does not decide it.**
- **`#129` (OD-64) is partially satisfied by native capability** on the presentation and navigability
  side, and **not** on retrievability, retention, or the non-event case.
- **The non-event case is untouched by 2026.9.** If an automation never triggered there is no trace and
  no per-condition record, so *"which condition failed"* remains natively unanswerable, and reading
  automation configuration to assert that a condition *would have* failed remains prohibited.
- **No accepted decision is amended, and no open decision is closed, by this section.**
- **Update (2026-10-06, Issue #146 item 6):** **R2's retention-duration gap is now resolved.** Source
  inspection (`homeassistant/components/trace/const.py`) confirms `DEFAULT_STORED_TRACES = 5`,
  configurable per automation/script via `stored_traces:`, persisted through the `Store` helper so
  traces **survive a restart**. R2's **retrievability-by-integration** gap is unchanged and remains
  unverified. See *Issue #146 verification pass (2026-10-06)*, above.
- **Update (2026-12-01, Issue #179 acceptance review — status synchronisation only; the 2026.9
  findings above are unchanged):**
  - **R3** is now discharged by later evidence. *Context and actor-attribution propagation (item 13,
    continued)*, above, classifies the core question **VERIFIED_NEGATIVE**: `Context.__slots__` is
        exactly `(id, parent_id, user_id, origin_event)`, and no hidden resolved-actor field exists. #146 is closed.
    The four candidate actor-projection routings this section left open were disposed of by **DL-74**
    (OD-72) and **DL-114** (OD-81). R3's *"NOT VERIFIED"* wording above is retained as the 2026.9
    evidence state.
  - **The simplification recommended above was decided by its owning decisions:**
    - **DL-73** (OD-63): Behaviour Source Attribution builds on native Context evidence.
    - **DL-111** (OD-64): native history and Context are supporting evidence, never reconstructed.
    - **DL-129** (OD-29): Decision Trace persistence.
  - **DL-140** (OD-30) makes Assist the canonical household-facing Explainability path. Passive
    dashboard cards and raw Decision Trace browsing are not authorised, so **no HTBW history or
    Explainability browser** duplicates the native History/Activity surfaces.

---

## Home Assistant 2026.10 re-verification

> **This section is additive. It does not replace, amend, or invalidate the reviews above, and it
> does not change their recorded documentation version.** This section records a **separate, later
> re-verification** conducted 2026-10-07 under the monthly process in
> [../governance/home-assistant-release-review-standard.md](../governance/home-assistant-release-review-standard.md),
> against **Home Assistant Core 2026.10** (released 2026-10-07) and the **Home Assistant Cloud →
> Home Assistant Link** announcement (2026-10-02, change planned for the **2026.12** release).
> **Everything here is a finding or a recommendation. Nothing here is an accepted decision.**

### Verification pins

| Review | Documentation version | Status |
|---|---|---|
| Home Assistant Cloud → Home Assistant Link rename | Blog, 2026-10-02 | **Announced only; not yet shipped.** Nabu Casa states the rename "is planned for the December release" (2026.12). As of 2026.10 the product remains named Home Assistant Cloud in the actual release |
| Native Model Context Protocol (MCP) server/client | Release notes 2026.10, *Connect your AI in one click* | Re-verified against **OD-67** and **DL-73** — **no row invalidated**, see **R10** |

### Re-verification rows, in the DL-30 five-part form

| # | Capability evaluated | Source documentation | HTBW requirement tested | Remaining gap | Why a lower layer cannot satisfy it |
|---|---|---|---|---|---|
| **R10** | **Home Assistant as an MCP server and client** — one-click setup exposes Home Assistant to external AI apps (Claude, ChatGPT, Cursor) through the Model Context Protocol, admin-accounts-only by default, scope configurable after setup; Home Assistant also discovers and connects to other apps' own MCP servers | Release notes 2026.10, *Connect your AI in one click*; existing `mcp_server`/`mcp` integration documentation | **OD-67** classification requirements; **DL-73** Behaviour Source / Decision Authority | **None.** MCP is a concrete instance of **DL-73**'s already-accepted "external autonomous policy engine" / "reasoning-provider recommendation" Decision Authority category, and of **OD-67**'s own required classification list (a conversation mechanism, a reasoning provider, an action-execution mechanism are explicitly different things that must not be merged). Home Assistant's own admin-only authorization boundary for MCP connections is native and is not an HTBW dependency | **Fully satisfied by existing governance.** **OD-67**'s standing invariants already bind this exactly: *"a provider's output never silently becomes a Fact," "a recommendation never silently becomes an authorised action," "Concierge orchestrates... a provider is a consulted component, never a decision owner."* No new category is created or required |

### What follows from this re-verification

- **The Home Assistant Cloud → Home Assistant Link rename changes no row in any capability review.**
  It is a brand-name announcement for a future release, not an architectural event. **OD-07** and
  **OD-67** are unaffected (neither changed, narrowed, nor resolved).
- **The rename is independent corroboration, not new architecture.** Nabu Casa's own stated
  distinctions — optional, no lock-in, private-by-default, non-shareholder-first — restate doctrine
  already accepted as **DL-41**, **DL-42**, **P21**, **P25**, and the **DL-79** framework-wide
  evidence chain. See `decision-ledger.md`, *Notes on the October 2026 Home Assistant Link review*.
- **MCP strengthens, and does not narrow or close, OD-67.** It is new evidence to classify when
  OD-67 is eventually decided, not a reason to decide it now.
- **No accepted decision is amended, and no open decision is closed, by this section.**

---

## Home Assistant 2026.11 re-verification (retrospective)

> **This section is additive and retrospective.** It does not replace, amend, or invalidate the reviews
> above or below, and it changes no recorded documentation version.
>
> - **When:** performed **2026-12-01** under the monthly process
>   ([../governance/home-assistant-release-review-standard.md](../governance/home-assistant-release-review-standard.md);
>   review issue **#218**, standing process **#178**). The review was **not performed in November**, a
>   process gap already recorded on #218.
> - **What was reviewed:** Home Assistant Core **2026.11.0** (released 2026-11-04) and patches
>   **2026.11.1–2026.11.3**, read from the release notes, the 2026-11-03 naming blog post, the
>   developer blog, and tagged Core and Frontend source.
> - **Chronology:** later HTBW decisions (**DL-155 – DL-161**, accepted 2026-12-01) are cited only as
>   *later resolution*. **Nothing here implies they existed in November.**
> - **Status:** everything here is a finding. **Nothing here is an accepted decision.**

### Verification pins

| Review | Version | Status |
|---|---|---|
| Release notes and naming post | `home-assistant.io` `source/_posts/2026-11-04-release-202611.markdown`, `2026-11-03-naming-things-in-home-assistant.markdown` | Read |
| Core source | Tags `2026.11.0`, `2026.11.3` (compared with `2026.10.0`, `2026.12.0b3`, and earlier tags for chronology) | Read via the GitHub API |
| Frontend | `20261028.4` (pinned by Core `2026.11.0`; patches bump to `20261028.5`/`.6`) | Translations read |
| Developer blog | Posts dated 2026-10-06 to 2026-10-12; **no developer-blog post exists after 2026-10-12** (repository tree read 2026-12-01) | Read |
| Marketplace documentation | `source/_integrations/marketplace.markdown` (`current`) | Read |
| Runtime | HA-DEV **2026.11.2** (read-only `.HA_VERSION`, `.storage`); HTBW test harness pinned to `homeassistant==2026.11.0` | Read-only; this is **December** evidence on a 2026.11.x build, not November runtime |

### Re-verification rows, in the DL-30 five-part form

| # | Capability evaluated | Source documentation | HTBW requirement tested | Remaining gap | Why a lower layer cannot satisfy it |
|---|---|---|---|---|---|
| **R16** | **Entity naming rework and name migration** — names are composed from entity name plus context (device, area); registry minor **1.24** strips the device prefix from stored names; where a full name changes, the old name is kept in `compat_name`, and for entities with `conversation.should_expose` it becomes the **first alias** right away; `async_preserve_compat_name_as_alias` lets other integrations do the same; `friendly_name` is announced for deprecation | Release notes *Name it once…* and backward-incompatible *Entity names*; naming blog 2026-11-03; `helpers/entity_registry.py` L305, L640, L716-731, L1053-1092 at `2026.11.0` | Contextual Vocabulary (**DL-69**, **DL-143**); native names as household vocabulary | Native naming now carries device/area context and preserves voice continuity; it still cannot carry Merged Room, group, capability, exclusion, or Person-scoped terms | **Then-current impact:** strengthened native single-Entity naming as household vocabulary. **Later resolution:** **DL-156** (precursor). HTBW reads no entity or friendly name today; no compatibility impact |
| **R17** | **Conditional fields in config and options flows** — `data_entry_flow.Required/Optional(..., visible={"field": …, "value": …})`; conditions `eq`, `not_eq`, `in`, `not_in`, `exists`, `not_exists`; a hidden field is not required and its value is not saved; also on section markers and blueprint inputs | Release notes *Forms that ask only what they need*; core PR #187515 (merged 2026-10-21); `data_entry_flow.py` at `2026.11.0` (absent at `2026.10.0`) | Guided Commissioning and governed settings (**DL-148**, **DL-149**, later **DL-160**) | Conditional visibility is single-form; it does not provide cross-step guidance, contextual help, explicit *Unset*, or governed acceptance records. Subentry-flow support is **unverified** | **Native capability to adopt** in HTBW flows before any custom-panel logic (later **DL-155** Core-native test). Not yet used by HTBW |
| **R18** | **Integration manifest `categories` and `connectivity`** — new optional manifest keys validated by hassfest against Core's taxonomy; custom integrations receive warnings, not errors; categories are required only for Core integrations | `script/hassfest/manifest.py` at `2026.11.0` (absent at `2026.10.0`) | Distribution standard; `home-assistant-quality.md` | None | **Then-current impact:** a new hassfest notice. **Later resolution:** Owner decision 2026-12-01 set `categories: ["ai_voice.voice_assistants"]` (not reopened). `connectivity` is optional and unused |
| **R19** | **Marketplace replaces HACS in Core** — custom repositories must be public, carry `hacs.json`, and hold an integration; the HACS installer stops at 2026.11; HACS data and `hacs/` WebSocket commands are removed | Release notes *Welcome to the Marketplace*; Marketplace documentation *Custom repositories*, *Coming from HACS* | Distribution (**#210**), distribution standard | None for the Integration | **Adopted during November** — commit `2152276` (2026-11-08) aligned README, user guide, distribution standard, and `home-assistant-quality.md`, including the source-verified mixed Integration+App repository rule. HTBW reads no HACS data |
| **R20** | **Execution-causality presentation** — Activity **Triggered by** filter (person, automation/script, integration, *Other*); **Action history** tab (action, targets, cause, user, Context ID, data); trace links between runs | Release notes *Why did that happen?* | **DL-111**, **DL-73**, later **DL-140** | Presentation of native Context data only; no new integration-facing retrieval API; Action-history retention **unverified** | Restates the #146 2026.11 prerelease sweep (items 6 and 13: **no change**). Reuse native presentation; HTBW Explainability remains governed (**DL-140**) |
| **R21** | **Statistics time-range deletion** — a user can delete a time range of long-term statistics | Release notes *Remove bad readings from your history* | Historical truth and reference-not-copy (**DL-25**, **DL-46**, **DL-111**) | Native history may be edited by the household after an HTBW record referenced it | Already governed by *Purged native records* above; no new rule |
| **R22** | **Local-disk storage location** for backups, media, or shared files, remembered by file-system identifier, with a Repair when disconnected | Release notes *Store backups and media on local drives* | External Storage (**DL-151**, **DL-152**) | None | Restates the #146 sweep item G (**no change** to Media/Share visibility). A disconnected disk is a **DL-41** dependency outcome |
| **R23** | **Entity lifecycle and restore state** — from 2026.11 an `entity_id` change no longer removes and re-adds the entity; restore state is indexed by registry ID (`RestoreStateData.last_states` removed); climate and water-heater state gain a `temperature_unit` attribute with `native_` properties | Developer blog 2026-10-06, 2026-10-08 (×2), 2026-10-12 | Room interaction assignment references (**DL-90**); Truth unit provenance (**DL-60**, **DL-62**) | None for current code | HTBW stores the native `entity_id` and deliberately does not remap; its registry listener already handles `old_entity_id`. HTBW uses no restore state. `temperature_unit` is native unit evidence for later **DL-157** environmental sources |
| **R24** | **LLM API and MCP** — an assistant can search and call actions; the MCP server can expose **read-only tools only**; an AI conversation can be continued **only by the user who started it**; System Log access requires an administrator; bulk **Expose to voice assistant** in the entities table | Release notes *Your AI assistant can help troubleshoot*; *Other noteworthy changes* | **DL-93**, **DL-114**, **DL-66**; Operational Trust | Native admin and user gates are platform authority, not household authority | No HTBW policy is inferred. Evidence for **#185**; bulk exposure is a native convenience inside the **DL-66** ceiling |

**Checked, and found not material to HTBW:**

- Exclude-from-target, which applies to automation and script targets only and is not an Assist vocabulary mechanism.
- Dashboard, card, and energy changes.
- Matter cameras and two-way audio (Labs).
- LoRaWAN and Zigbee Green Power.
- Calendar group and upcoming events, which are compatible with **DL-139**.
- Thread and Matter maps.
- The TLS profile Repair.
- Patch releases 2026.11.1–2026.11.3, which contain frontend bumps, Marketplace fixes, and integration fixes only.
- **No Assist pipeline, intent, or wake-word change shipped in 2026.11.**
- **The Integration Quality Scale rule set is unchanged:** 54 rules with identical tiers at `2026.10.0`, `2026.11.0`, and `2026.12.0b3`.

### Backward-incompatible changes with possible household effect

These are flagged, not decided:

- **Frontend browser floor (Chrome 67, Safari 15.4, Firefox 98).** iPad Air 1, iPad mini 2/3, and older Fire OS tablets, including Fully Kiosk on WebView 59, can no longer open Home Assistant. This bears on **interface/kiosk** surfaces (**DL-88**, **DL-90**), including V1 kiosk behaviours.
- **Auth client-ID check for non-local addresses, including Tailscale `100.64.0.0/10`.** Access through such an address without a trusted proxy fails with *"Invalid client id"*.
- **Network-scanning device trackers.** These now always have a device, and new ones are added disabled. This bears on device-tracker evidence sources used by Truth and Identity.

### Chronology of capabilities cited by the 2026.12 rows

Recorded 2026-12-01 as a factual correction of attribution only. **R12, R13, and R15** cite source read at `2026.12.0b3`; that remains accurate as the evidence location. The capabilities themselves shipped earlier:

| Capability | First shipped | Evidence |
|---|---|---|
| Ordered Entity aliases (`aliases_v2`, `COMPUTED_NAME`; registry minor 1.22) | **2026.4.0** | `entity_registry.py`: absent at `2026.3.0`, present at `2026.4.0` |
| *Default name … used as the first alias* UI; Alexa first-alias and Google main-name semantics | **2026.8.0** | Frontend `20260729.5` (absent at `20260624.3`); `alexa/entities.py` alias handling from `2026.8.0` |
| Name migration preserving old names as aliases (`compat_name`; registry minor 1.24) | **2026.11.0** | **R16** |
| Area temperature/humidity source slots; `exposed_entities` should-expose and update-listener APIs | Before **2025.12.0** | Present at `2025.12.0` |
| Device belongs to a single config entry | Announced 2026-07-21; config-entry property deprecation enforced from **2026.10** | Developer blog 2026-07-21, 2026-09-15 |

**No accepted decision is amended, and no open decision is closed, by this section.** **DL-156** and **DL-157** rest on capabilities that existed before they were accepted, which is consistent with the decisions.

---

## Standing re-verification obligation: native icon display (DL-176)

> **Added 2026-12-10 (Owner-approved DL-175 exception, Issue #226).** BehavesWell Core draws native icon
> identifiers with Home Assistant's internal `ha-icon` element on five Places surfaces only
> ([../patterns/ui-patterns.md](../patterns/ui-patterns.md), "Approved deviation: native icon display
> through `ha-icon`"). Every re-verification of a supported Home Assistant frontend release must check
> and record: `ha-icon` is still registered (and through what), native `mdi:` identifiers still render,
> a fresh browser load still upgrades the interim icons, the adapter (`frontend/area-icon.js`) and its
> fallback still behave, and no new frontend errors appear. A material change needs renewed Owner review
> before the implementation is expanded or replaced. Baseline: Core 2026.12.1, frontend `20261125.5`
> (review Part XII §96, Part XIII).

## Standing re-verification obligation: native entity icons (DL-177)

> **Added 2026-12-10 (Owner-approved DL-175 exception, Issue #226; extended by DL-178 the same day).**
> BehavesWell Core shows each entity's own icon in the Devices & Capabilities resource selectors, and
> each Room Environment row's selected-source icon (DL-178), with Home Assistant's internal
> `ha-state-icon` element ([../patterns/ui-patterns.md](../patterns/ui-patterns.md), "Approved deviation:
> native entity icons through `ha-state-icon`"). Every re-verification of a supported Home Assistant
> frontend release must check and record: how and when `ha-state-icon` is registered; that `stateObj`
> is still its required property and the context dependencies are unchanged; native icon precedence
> (explicit, integration, translation-key, device-class, domain); state-object handling (unavailable,
> unknown, missing); fresh-load behaviour; the adapter (`frontend/entity-icon.js`) and its fallback; no
> new frontend errors; no commissioning regression; Room Environment rows still show the selected
> source's icon with values, units and source selection unchanged. A material change needs renewed Owner
> approval before the adapter is replaced or expanded. Baseline: Core 2026.12.1, frontend `20261125.5`
> (review §111, §116).

## Home Assistant 2026.12 re-verification

> **This section is additive.** It does not replace, amend, or invalidate the reviews above. It records
> the re-verification performed 2026-12-01 under the monthly process (**#217**, standing process
> **#178**) against Home Assistant Core **`2026.12.0b3`** (release candidate; final release notes not yet
> published) and Frontend `dev`. **The rows are findings.** The Owner decisions taken on them are
> recorded separately as **DL-155 – DL-161**; this section only records the evidence they rest on.

### Verification pins

| Review | Version | Status |
|---|---|---|
| Core source | Tag `2026.12.0b3` (2026-11-30) | Read via the GitHub API |
| Frontend source | `dev` branch | Alignment with the 2026.12 tag **unverified** |
| Developer blog | 2026-07-21, 2026-08-24, 2026-09-15 (device registry); 2025-07-18 (helper device linking) | Read |
| Production / development registries | PROD 2026.11.3, DEV 2026.11.2 | Read-only |

### Re-verification rows, in the DL-30 five-part form

| # | Capability evaluated | Source documentation | HTBW requirement tested | Remaining gap | Why a lower layer cannot satisfy it |
|---|---|---|---|---|---|
| **R11** | **A Device belongs to a single config entry**; identifiers and connections are unique per config entry; registering another integration's identifiers forks a separate Device; `add_config_entry_id`/`remove_config_entry_id` deprecated (error, 2027.8); helpers link entities to another integration's Device by setting `entity.device_entry`; device diagnostics are served only to the owning config entry; when a Device is removed, entities of other config entries are detached, not removed | Developer blog 2026-07-21 and 2025-07-18; `helpers/device_registry.py`, `entity_platform.py`, `entity_registry.py`, `components/diagnostics/__init__.py` at `2026.12.0b3` | Asset native projection (`../models/asset.md`, **DL-31**, **DL-150**) | HTBW needs a stable, owned projection point for every Asset, including Assets with no product Device | Re-using a product Device is impossible as ownership and only possible as a helper-style link that is lost when the product Device is removed or replaced → **DL-158** (Model B) |
| **R12** | **Ordered Entity aliases with a Default-name slot**; per-assistant semantics: Assist uses all aliases equally; Alexa uses only the first alias; Google uses the first alias as the main name; the alias editor is sortable | `helpers/entity_registry.py` L686-712, `conversation/default_agent.py` L1141-1156, `alexa/entities.py` L329-337, `google_assistant/helpers.py` L609-620 at `2026.12.0b3`; Frontend `entity-voice-settings.ts`, `en.json` | Contextual Vocabulary (**OD-14**, **DL-31**, **DL-69**, **DL-143**) | Native Entity naming satisfies ordinary single-Entity vocabulary; it cannot represent Merged Room, group, capability, exclusion, or Person-scoped terms | Those terms are not one Entity's property → **DL-156** |
| **R13** | **Area temperature/humidity source**: `area_registry.async_update(temperature_entity_id=…, humidity_entity_id=…)` validates the entity and follows entity-ID renames | `helpers/area_registry.py` L283-424, L573-581 at `2026.12.0b3` | **DL-60**, **DL-62** | None for Temperature and Humidity of a Physical Room; everything else and Merged Rooms remain HTBW | Native has only these two slots and no Merged Room → **DL-157** |
| **R14** | **Assist satellite Area preference** for unqualified commands | 2026.12 RC notes (core#194033) | Merged Room context (**DL-67**, **DL-68**) | Native uses the satellite's own Area; it has no Merged Room overlay | A Merged Room has no native representation (DL-68) → physical-origin evidence only; **DL-159** |
| **R15** | **Exposure APIs**: `exposed_entities.async_should_expose`, `async_listen_entity_updates`; option `conversation.should_expose` per Entity | `components/homeassistant/exposed_entities.py` at `2026.12.0b3` | **DL-66** (verification was left per-implementation) | `async_listen_entity_updates` is a component API, not a `helpers` contract — stability unverified | → **DL-156** restates Entity-level exposure; DL-66 unchanged |

### What follows from this re-verification

- R11 and R12 make earlier statements in this document **stale but preserved**. *"No integration-facing
  alias-writing capability is documented"* remains literally true for developer documentation; Core
  provides the function (annotated above). The Asset Device row is amended by **DL-158**.
- **Predecessor findings for implementation, not architecture:** the standalone Asset Intelligence
  integration resolves an attached Home Assistant `device_id` as one of its own identifiers, so that lookup
  cannot match, and it calls `async_get_device`, deprecated in 2026.8 and removed in 2027.8. Recorded on
  **#155** and **#158**.
- **No other accepted decision is amended by this section.**

### Final-stable delta (2026-12-02, Owner Acceptance PASS on #217)

Re-checked against the final release. Earlier wording above is kept as written.

- **Release:** Core tag `2026.12.0` (GitHub release 2026-12-02 18:57Z); PyPI and `stable.json` list
  2026.12.0; Frontend pinned at `20261125.4`. Final release notes are identical to the `rc` notes.
- **Source delta:** `b7 → 2026.12.0` is a version bump only. `b3 → 2026.12.0` changes only
  `helpers/intent.py` among the files reviewed above: a feature-mask bug fix with no HTBW impact.
  R11–R15 stand. The Frontend alignment left unverified above is resolved: the Integration Health
  dialog is present at `20261125.4`.
- **Administrator AI tools (VERIFIED).** The admin-only "Home Assistant" tool set can do the following:
  - run configuration, options, reconfigure and repair flows, and reload config entries;
  - create, update and delete areas, floors and labels;
  - update device and entity settings, and remove entities;
  - change core configuration and Energy preferences;
  - call any registered action.

  No tool enforces a confirmation step. **No native tool creates, edits or deletes automations, scripts or
  scenes** in the final source; automation, script, scene, blueprint and trace tools only read. On the
  Production MCP main URL, Read-only off (a temporary Owner test) raised the live catalog from 64 to 103
  tools. The unfiltered catalog still has no Home Assistant automation-write tool. ESPHome Device
  Builder's `upsert_automation`/`delete_automation` edit ESPHome device YAML, not Home Assistant
  automations. `homeassistant__call_action` can run, enable, disable, trigger or reload an automation;
  it cannot edit one.
- **Official release demonstration.** The Owner observed what appeared to be a persistent automation
  change made after conversational approval. **Mechanism: UNKNOWN / UNVERIFIED.** This does not change the
  shipped-capability finding, which rests on the final source, release documentation and the live
  catalog. The monthly review (**#178**) will detect native automation-write tools if they ship.
- **Authority boundary.** A change made through the administrator tool set is an external, unmediated
  action relative to HTBW (**DL-118**). It receives no Operational Trust evaluation and no HTBW Decision
  Trace (**DL-46**). AI tool availability is not household authority, and an administrator role is not
  household permission. The administrator tool set is never attached to Concierge, General Reasoning,
  Home Intelligence, BehavesWell Extended Intelligence, or any resident-facing assistant.
- **Generated Behavior.** Home Assistant supplies native object and configuration persistence. It does
  not supply the **DL-83** lifecycle. That lifecycle stays an HTBW concern, and the #187 dispositions
  are unaffected.
- **Integration Health (VERIFIED).** The Health dialog is computed in the frontend from native signals:
  - config-entry state;
  - availability of enabled entities;
  - non-ignored Repairs;
  - system-log errors and warnings for the domain;
  - pending reauth/reconfigure flows;
  - setup time.

  Integrations have no hook for custom checks. HTBW uses it as the presentation surface for
  **integration functional health**, feeds it only through those native mechanisms, and builds no
  bespoke health panel. Integration functional health is not household-outcome or behavioral
  acceptance, and it is distinct from the household-facing "Asset Health" view (**DL-158**).
- **MCP.** Final-stable MCP delta: none. Per **#185**, HTBW builds no MCP server or client; MCP is
  transport, not authority.

---

## Configuration recovery (DL-179)

> **Added 2026-12-11 (Issue #226).** BehavesWell Core keeps recovery evidence for Merged Places with
> supported interfaces only: `homeassistant.helpers.storage.Store` (key `htbw.merged_place_recovery`),
> `ConfigEntries.async_add_subentry`, the issue registry, and a Repairs fix flow (`repairs.py`). Core
> precedents: `person` and `zone` (Store), `esphome` (fix-flow menu). No private hook, no direct
> `.storage` access, and no subentry ID reuse. Every re-verification of a supported Home Assistant release
> must check and record: whether subentry deletion is still unvetoable with no pre-delete hook (a
> supported hook would warrant review); that issues linked to a removed subentry are still cleared (the
> recovery issue is linked to the entry only); that `Store.async_save` still logs rather than raises a
> failed write (BehavesWell confirms by reading back); that update-listener tasks still start eagerly (a
> governed change marks its Merged Place so a mid-change reload does not misread it); and that the
> Repairs fix-flow views remain administrator-only. Baseline: Core 2026.11.0 (test harness) and
> 2026.12.2 (HA-DEV) (review §129, §140).
>
> **Integration removal (DL-179 M-6, Option A, Owner decision 2026-12-11).** Deliberately removing
> the whole BehavesWell Core Integration removes its Integration-owned configuration and its recovery
> evidence. This happens in `async_remove_entry`, Home Assistant's documented cleanup point, after
> Home Assistant's own confirmation. No removal-interception mechanism is used. Deleting one Merged
> Place is different: its evidence is kept for Repairs. Re-verification must also confirm that
> `async_remove_entry` is still called once on entry removal, and that issues linked to the removed
> entry are still cleared (review §161).

## Integration configuration page: subentry presentation (verified 2026-12-15)

> **Added 2026-12-15 (Issue #226).** The Owner's target: one visible household Integration, with one
> household gear and no visible Room subentries. Places owns household commissioning, and native Home
> Assistant owns the Integration lifecycle (dated ledger note, 2026-12-15). Verified against Core
> 2026.11.0 source, frontend `dev` and the official *Config subentries* page.
>
> - Every subentry of an entry is listed. `ConfigSubentry` has no visibility flag.
> - *Rename* and *Delete* are offered on every row unconditionally, and Core's
>   `config_entries/subentries/update` and `/delete` check no subentry type.
> - Only *Add* and the reconfigure cog follow `async_get_supported_subentry_types`.
> - Hiding subentries is therefore **unsupported**. The target needs the records outside config
>   subentries (review §172, §175).
> - Setting `single_config_entry` to hide *Add hub* would abort the Voice Evidence App's hassio
>   rediscovery (`single_instance_allowed`), so it must not be used.
> - **No persistence change is approved.** Room configuration stays in config subentries (DL-151)
>   until the Owner decides review §182.

## Related documents

- [principles.md](principles.md)
- [connected-storage.md](connected-storage.md)
- [greenfield-mandate.md](greenfield-mandate.md)
- [behavioral-governance.md](behavioral-governance.md)
- [explainability.md](explainability.md)
- [failure-and-degradation.md](failure-and-degradation.md)
- [../models/temporal-record.md](../models/temporal-record.md)
- [../models/communication.md](../models/communication.md)
- [../models/room-configuration.md](../models/room-configuration.md)
- [../models/continuity.md](../models/continuity.md)
- [../scenarios/continuity-use-cases.md](../scenarios/continuity-use-cases.md)
- [adr-home-assistant-first-and-connected-storage.md](adr-home-assistant-first-and-connected-storage.md)
- [adr-temporal-record-model.md](adr-temporal-record-model.md)
- [adr-resident-communication-and-delivery-separation.md](adr-resident-communication-and-delivery-separation.md)
