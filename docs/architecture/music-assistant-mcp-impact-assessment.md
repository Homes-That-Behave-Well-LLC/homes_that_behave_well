# Music Assistant MCP — Architectural Impact Assessment

> **Document status: Active — subordinate to the HTBW canonical architecture.**
> Canonical authority: [docs/architecture/framework.md](framework.md) and
> [docs/models/glossary.md](../models/glossary.md).
> Where this document conflicts with canonical authority, canonical authority prevails.
> **RESEARCH output (Owner directive of 2026-12-19, "Music Assistant MCP Architectural Impact
> Assessment"). Research outcome: ANSWERED.** The Owner's decision on it is recorded once, as **DL-183**
> in [../governance/decision-ledger.md](../governance/decision-ledger.md); this document is its evidence
> and creates no authority of its own. Sections 1–20 are the assessment as reported. Where they say
> PROPOSED, section 0 states what the Owner decided. Implementation is not authorized.

Version 0.2.0 · 2026-12-19 · Engineering Agent: Claude Code

---

## 0. Research closure (DL-183)

**Research scope.** Whether Music Assistant's MCP capabilities change the preferred BehavesWell music
architecture. Investigated:
- the official Music Assistant and Home Assistant documentation;
- the tagged Music Assistant 2.11.1 and Home Assistant 2026.12.2 source;
- the repository's accepted requirements, contracts and decisions.

No Production system, endpoint or credential was accessed. Stop condition: the impact assessment.

**Outcome: ANSWERED** (DL-180 §2). The Release 1.0 architectural impact question is answered:

- Music Assistant MCP requires no change to the Release 1.0 music architecture.
- Core uses the native Home Assistant Music Assistant integration.
- Core adds no Music Assistant MCP client.

**ANSWERED does not mean** any of the following:
- runtime behaviour is verified;
- the Production MCP security question is resolved (#224);
- Release 2.0 MCP is approved;
- an HA-DEV proof of concept passed;
- DEC-24 is approved.

| Assessment proposal | Disposition (DL-183 unless stated) |
|---|---|
| OWN-1: accept ANSWERED, no Release 1.0 change, no Core MCP | **Decided** (clauses 1–3, 8) |
| OWN-2: Production Music Assistant MCP entry | **Routed** to a bounded security investigation under #224 (clause 6); no Production change |
| OWN-3: natural-language playlist creation | Part of the Release 2.0 research opportunity (clause 5); **no release commitment** |
| OWN-4: Release 2.0 music discovery | **Deferred** to Release 2.0 Extended Intelligence as research (clause 5); transport not selected |
| OWN-5: HA-DEV proof of concept | **Not authorized.** Its tests are kept as acceptance evidence for the Concierge and Continuity work packages ([development-plan.md](../blueprint/development-plan.md), section 7) |
| AM-1: boundary re-verification note | **Done**: [home-assistant-boundary.md](home-assistant-boundary.md), *Music Assistant capability review* |
| AM-2: extraction defect | **Done** (clause 7). Corrected for BW-REQ-0327 … 0332 and the same-table BW-REQ-0333 without identity or cardinality change; see the DL-183 notes in the decision ledger |
| AM-3: IF-11 music purpose | **No IF-11 change required** (below) |

**Extended Intelligence IF-11 compatibility: NO CHANGE REQUIRED.** A future Core-mediated music
discovery request is carried by the existing IF-11 topics:
- identity band and resolution status;
- authorization reference and scopes;
- the versioned minimal-context allowlist;
- provenance;
- knowledge-source classification;
- timeout, cancellation and revocation.

The result returns to Core, and Concierge decides any playback. Two questions are recorded as
**Release 2.0 research items**, not gaps (GAP-23):
- whether IF-11 needs an iterative discovery pattern, in which the appliance asks Core for further
  catalog lookups within one request;
- which knowledge-source class a Music Assistant catalog result belongs to.

**Future research opportunity (Release 2.0; not a dependency, not a commitment, not a Release 1.0
blocker).** Topics:
- natural-language music discovery;
- personalized recommendations;
- library exploration;
- playlist discovery;
- context-aware selection;
- music-related conversational reasoning;
- read-only MCP tool access;
- provider-specific discovery tools.

When Release 2.0 begins, compare:

| Option | Path |
|---|---|
| A | Native Home Assistant capabilities |
| B | Direct Music Assistant API |
| C | Built-in Music Assistant MCP |
| D | Supported community extensions |
| E | A governed hybrid |

The transport is not selected now. The governing boundary:
- Extended Intelligence requests a bounded capability.
- BehavesWell enforces household context and authorization.
- Concierge retains playback authority.
- No unrestricted Music Assistant MCP access is granted to the appliance.
- The private coding AI appliance stays outside.

**Security observations** are in section 11 and section 3 (question 4). The investigation they need is
bounded under #224.

---

## 1. Executive summary

**Classification:** RESEARCH (secondary ARCHITECTURE IMPACT ASSESSMENT). **Release relationship:**
Release 1.0 Foundation and Concierge/Continuity (no change proposed); Release 2.0 Extended Intelligence
(one bounded, mediated use proposed). **Research outcome proposed:** ANSWERED.

**What was observed.** The MCP configuration screen the Owner saw belongs to **Home Assistant's own MCP
Server integration** (`mcp_server`), not to Music Assistant. The entry
`/api/mcp/mcp-d5369777_music_assistant` is a Home Assistant **LLM API** created by Home Assistant's
**MCP Client integration** (`mcp`). That client imported the **built-in MCP server of Music
Assistant** after the Music Assistant App announced it through Supervisor discovery. Home Assistant
then serves the imported tools again on its own MCP server. The ESPHome Device Builder entry follows
the same pattern. (Section 3; verified from source.)

**What Music Assistant MCP is.** Music Assistant 2.11.1 (released 2026-12-18) ships a **built-in,
stable, on-by-default** MCP server: 15 fixed tools, plus up to 10 tools per provider. It handles
`initialize`, `tools/list` and `tools/call` only, with no resources, prompts or notifications. Tool
access is filtered by Music Assistant user **scopes**. A separate **community, experimental** plugin
("MCP Server (Community)", FastMCP) has a larger permission model. Its features must not be credited
to the built-in server.

**Finding.** MCP does **not** change the preferred Release 1.0 music architecture. It is evidence
**for** the accepted architecture, not against it:

- The accepted boundary (Music Assistant is the preferred semantic music-resolution capability,
  reached through the official Home Assistant integration;
  [home-assistant-boundary.md](home-assistant-boundary.md), *Music Assistant capability review*;
  [continuity-use-cases.md](../scenarios/continuity-use-cases.md), Use Case 16) already reaches
  every capability Core needs through native Home Assistant actions.
- The native actions cover **more** of what Core needs than MCP does. MCP has no queue transfer, no
  announcement and no playlist creation. Native has `music_assistant.transfer_queue`,
  `music_assistant.play_announcement` and `media_player` announce.
- MCP tool availability carries Music Assistant **user scopes**, not household **identity,
  authorization, consent or explanation**. The Owner-accepted #185 outcome stands: *HTBW builds no
  MCP server or client; MCP is transport, not authority.*

**Recommendation (Option E, governed hybrid; PROPOSED):**

1. **Release 1.0 Core: no architectural change.** Concierge keeps using the native Music Assistant
   integration actions and `media_player` actions. Core does not consume MCP.
2. **Release 2.0 Extended Intelligence: Core-mediated only.** Any music capability offered to the
   appliance is a **read-only discovery** purpose over IF-11, answered by Core using the same native
   actions. Every playback request returns to Concierge. Direct appliance-to-Music-Assistant MCP
   access is **not** recommended.
3. **Native Home Assistant conversation agents (outside HTBW).** A household may still attach the
   imported Music Assistant tool set to a Home Assistant conversation agent. That path is an external,
   unmediated action relative to HTBW (DL-118). It is out of Concierge's authority and explanation,
   and it belongs to the Production MCP exposure review under **#224**.

The assessment found **no verified material dependency on DEC-24** and proposes **no amendment** to
any accepted requirement.

---

## 2. Verified Music Assistant MCP capability inventory

### 2.1 Versions and evidence classes

| Item | Version / date | Evidence |
|---|---|---|
| Music Assistant server | **2.11.1**, GitHub release published 2026-12-18; documentation header 2.11.1; home page still shows v2.11.0 | `gh api repos/music-assistant/server/releases/latest`; music-assistant.io headers |
| Built-in MCP server source | tag `2.11.1`, `music_assistant/providers/mcp_server/` | Source read 2026-12-19 |
| Home Assistant documentation | 2026.12.2 | home-assistant.io page footers |
| Home Assistant `mcp` client source | tag `2026.12.2` (also identical on `dev`, 2026-12-19); `mcp==2.3.0`, Silver | Source read 2026-12-19 |
| Home Assistant `mcp_server` | introduced 2025.2; Silver | Documentation |
| Home Assistant `music_assistant` integration | introduced 2024.12; **Bronze**; needs MA server ≥ 2.4; some features need MA 2.10 / 2.11 | Documentation |

Evidence classes used in this document: **VERIFIED CURRENT** (official documentation or tagged source),
**EXPERIMENTAL** (marked so by its maintainers), **COMMUNITY EXTENSION**, **DOCUMENTED FUTURE**, and
**UNVERIFIED / UNKNOWN**. No documented-future MCP capability was found.

### 2.2 Built-in server versus community plugin

| Property | Built-in `mcp_server` provider (VERIFIED CURRENT) | "MCP Server (Community)", FastMCP (COMMUNITY EXTENSION, EXPERIMENTAL) |
|---|---|---|
| Manifest | `"stage": "stable"`, `"builtin": true`, `"allow_disable": true`, codeowners `@music-assistant` | Maintained in the community catalog by a third party (`trudenboy/ma-provider-mcp`) "from Music Assistant 2.11" |
| Default | On (Settings → AI: "Enable the built-in MCP server … It is on by default") | Installed separately |
| Endpoint | `/mcp` on the Music Assistant webserver (`MCP_PATH`) | Configurable mount, default `/mcp/v1` |
| Protocol | JSON over HTTP POST; MCP protocol versions `2025-03-26`, `2025-06-18`, `2025-11-25`; capabilities `{"tools": {}}` only | Not stated |
| Authentication | Music Assistant user token (Bearer); a request without a user gets 401; Origin check (403) | Per-client long-lived tokens from a Connect Wizard; optional audience enforcement (RFC 8707) |
| Authorization | Per-tool Music Assistant **scopes**; tools the user lacks are hidden from `tools/list` and refused on `tools/call` | 29 toggles (query/control/edit/delete, resources, debug, config); write off by default; optional destructive confirmation |
| Home Assistant | Announced to Home Assistant through Supervisor discovery when running as an App | Not announced |

The destructive-confirmation option, the 29 permission toggles, resources, and debug/config tools belong
**only** to the community plugin. None of them is attributed to the built-in server here.

### 2.3 Built-in tools (Music Assistant 2.11.1, `providers/mcp_server/tools.py`)

Every tool returns compact JSON; lists are capped at 50 rows (`MAX_LIMIT`). `readOnlyHint` is `true`
exactly when every required scope ends in `.read`. The server resolves "player" and "media" by **name
or id**, so a model can address a player by its display name.

| # | Tool | Scope(s) | Inputs | Output | R/W |
|---|---|---|---|---|---|
| T1 | `search_music` | `library.read` | `query`; `media_type` (track, album, artist, playlist, radio, podcast, audiobook, any; default any); `limit` (default 10) | `items[]` of uri, name, media_type, artists, album, duration | Read |
| T2 | `get_players` | `players.read` | none | `players[]`: player_id, name, state, available, powered, volume, muted, is_group, group_members, now_playing | Read |
| T3 | `play` | `queues.control` | `player`, `media`, `media_type`, `mode` (replace, next, add, replace_next), `radio_mode` | player name, item playing | Write |
| T4 | `control_player` | `players.control` + `queues.control` | `player`, `command` (play, pause, play_pause, stop, next, previous, power_on, power_off, clear_queue, seek), `value` (seek seconds) | player state | Write (clear_queue destructive) |
| T5 | `set_volume` | `players.control` | `player`, `level` 0–100, `muted` | player state | Write |
| T6 | `set_playback_options` | `players.control` + `queues.control` | `player`, `shuffle`, `repeat` (off, one, all) | player, shuffle, repeat | Write |
| T7 | `get_queue` | `queues.read` | `player`, `limit` (default 20) | queue name, state, shuffle, repeat, current_item, next_items | Read |
| T8 | `get_recently_played` | `library.read` | `limit` | `items[]` | Read |
| T9 | `get_favorites` | `library.read` | `media_type`, `limit` | `items[]` | Read |
| T10 | `add_favorite` | `library.write` | `uri` | favorite flag | Write |
| T11 | `remove_favorite` | `library.write` | `uri` | favorite flag | Write (destructive) |
| T12 | `get_playlists` | `library.read` | none | `playlists[]`: uri, name, editable | Read |
| T13 | `add_to_playlist` | `library.write` | `playlist` (uri or name), `uris[]` | requested count, "adding in the background" | Write, asynchronous |
| T14 | `group_players` | `players.control` | `player` (leader), `members[]` | player state | Write |
| T15 | `ungroup_player` | `players.control` | `player` | player state | Write |
| P* | `<provider>__<id>` provider tools | declared per tool (for example `queues.control`) | ≤ 10 properties; server adds `player` and `instance` arguments | dict | Per scope |

Provider tools are declared in a provider manifest (`mcp_tools`), at most 10 per provider, and "come and
go with your provider" (contributors documentation, *MCP tools*). The available tool set is therefore
**dynamic**. It depends on loaded providers and on the calling user's scopes.

### 2.4 Capability inventory A–V

"Native HA" means the official Home Assistant `music_assistant` integration and `media_player` platform.
"MA API" means the Music Assistant WebSocket `/ws` / `POST /api` command API. Unless noted, MCP rows are
VERIFIED CURRENT (2.11.1 source).

| Cap. | MCP mechanism | Native HA equivalent | MA API equivalent | Limitations / notes |
|---|---|---|---|---|
| A Library search | T1 | `music_assistant.search` (name, media_type, artist, album, limit, library_only, **username**) | `music/search` (exists; exact args UNVERIFIED) | MCP has no artist/album filter and no `library_only` |
| B Artist discovery | T1 `media_type=artist` | `search` / `get_library media_type=artist` | yes | — |
| C Album discovery | T1 `album` | `search` / `get_library` (album_type, album_artists_only) | `music/albums/...` | — |
| D Genre discovery | **None** (no genre tool or filter) | **None** as a dedicated action (genre is item metadata) | UNKNOWN | Genre resolution remains free-text search; see BW-REQ-1491 on source vs reasoning-derived genre |
| E Playlist discovery | T12 | `get_library media_type=playlist` | `music/playlists/...` | — |
| F Playlist creation / modification | T13 add only; **no create, no remove** | **None** | UNKNOWN for create (not verified) | Scenario 8 cannot be completed with the built-in MCP tools |
| G Favorites | T9, T10, T11 | `get_library favorite=true`; favorite button entity | `music/favorites/add_item` | MCP can remove a favorite (destructive, no confirmation in the built-in server) |
| H Queue creation | T3 `mode` | `play_media enqueue` | `player_queues/play_media` | — |
| I Queue inspection | T7 | `music_assistant.get_queue` (limit, offset, username ≥ MA 2.11) | `player_queues/items` | — |
| J Queue modification | T3 modes, T4 clear_queue, T6 | `play_media enqueue`, `media_player.clear_playlist`, shuffle/repeat | yes | No item-level removal or reorder in MCP |
| K Playback initiation | T3 | `music_assistant.play_media` / `media_player.play_media` | `player_queues/play_media` | — |
| L Playback control | T4, T5 | `media_player.*` | yes | — |
| M Player discovery | T2 | Entity registry, `media_player` entities | `players/...` | MCP exposes Music Assistant player names, **not** Home Assistant areas or HTBW Rooms |
| N Player grouping | T14, T15 | `media_player.join` / `unjoin` | yes | — |
| O Queue transfer | **None** | `music_assistant.transfer_queue` (source_player, auto_play) | `player_queues/transfer` | Native transfer "takes over the items, position and play settings of the source, which is stopped and cleared" (source docstring, 2.11.1) |
| P Playback state | T2, T7 | `media_player` state and attributes | yes | MCP is poll-only |
| Q Provider identification | Partly (item `uri` scheme, for example `spotify://…`) | Item uri / attributes | `providers/...` | No explicit provider field in MCP output |
| R User-specific library | Implicit: the tool runs as the authenticated or impersonated MA user | `username` parameter on search, get_library, get_queue, play_media | Per-user token | See section 9 |
| S Provider-specific tools | P* | None | Provider commands | Dynamic; per-provider declaration |
| T Error / availability | JSON-RPC error; `ToolError` text; HTTP 401/403/406/415/503 | `media_player` `unavailable`; config entry state; HomeAssistantError | ErrorResultMessage | MCP has no health signal |
| U Recommendations | **None** as a tool; `radio_mode` on T3 starts provider-driven continuation | `radio_mode` on play_media | UNKNOWN | No recommendation API verified |
| V Event subscriptions | **None** (`capabilities` is `{"tools": {}}`; HA MCP client also supports no notifications) | Native state-change events on entities | WebSocket events, filtered per user | MCP cannot drive Continuity triggers |

---

## 3. Identification of the observed MCP endpoints

| Observed label | Host product | What it is | Evidence |
|---|---|---|---|
| Main URL `/api/mcp` | **Home Assistant** `mcp_server` | The user-configured set of LLM APIs (options "Expose all AI tools", "AI tools", "Require an administrator account", "Read-only") | home-assistant.io/integrations/mcp_server |
| `/api/mcp/assist` "Device control" | Home Assistant | Built-in `assist` LLM API (exposed entities only) | LLM API developer docs |
| `/api/mcp/homeassistant` | Home Assistant | Built-in administrator-only `homeassistant` LLM API | LLM API developer docs; [home-assistant-boundary.md](home-assistant-boundary.md), 2026.11 re-verification |
| `/api/mcp/mcp-5c53de3b_esphome` | Home Assistant, re-serving | LLM API `mcp-<slug>` registered by the HA **MCP client** for the ESPHome Device Builder App's MCP server | `homeassistant/components/mcp/__init__.py`: `api_id = f"{DOMAIN}-{entry.data.get(CONF_SLUG, entry.entry_id)}"`; slug from the App discovery |
| `/api/mcp/mcp-d5369777_music_assistant` | Home Assistant, re-serving | LLM API for the **built-in** Music Assistant MCP server, imported by the HA MCP client from Supervisor discovery | MA `discovery/controller.py` `_announce_mcp_server` posts `{"service": "mcp", "config": {"url": "http://<App hostname>:<ingress port>/mcp", "token": <HA system user token>}}`; HA `config_flow.async_step_hassio` stores the slug and token |

Answers to the seven questions:

1. **Host:** Home Assistant (`mcp_server`). Music Assistant's own endpoint is `/mcp` on the Music
   Assistant webserver, not `/api/mcp/...`.
2. **Aggregation:** Yes. Music Assistant MCP is reached through **two** Home Assistant layers: the
   `mcp` client imports it as an LLM API, and `mcp_server` re-serves that API.
3. **Implementation:** The **built-in** Music Assistant server. The community plugin mounts at
   `/mcp/v1` and is not announced to Home Assistant.
4. **Intermediary effect on authentication and permissions (VERIFIED, with one gap):**
   - The external client authenticates to **Home Assistant**. Per-API URLs other than `assist` need an
     **administrator** token. Per #224's verified record, per-API URLs **ignore the Read-only option**
     for an administrator credential.
   - Home Assistant calls Music Assistant with the **Home Assistant system user token** (Music
     Assistant role `service`) that the App announced.
   - For App-discovered entries only, Home Assistant adds `_meta["io.home-assistant/user_id"]`.
     Music Assistant then **impersonates the linked Music Assistant user**, if one is linked. An
     unlinked Home Assistant user runs as the system user.
   - **Gap:** the exact scope set of the Music Assistant `service` role was not verified. Assume it
     holds every scope the 15 tools need until the proof of concept shows otherwise.
5. **Exposed capabilities:** the 15 built-in tools in section 2.3 that the effective user holds scopes
   for, plus provider tools, prefixed with a namespace derived from the server name
   (`music-assistant__…`, shortened with a hash when longer than the limit).
6. **Dynamic availability:** yes. Home Assistant refreshes the remote tool list every **30 minutes**.
   Music Assistant's list varies with loaded providers and user scopes.
7. **Version compatibility:** MCP protocol version negotiation only. Music Assistant accepts three
   protocol versions. Tool schemas carry **no version**. A changed tool name or parameter reaches Home
   Assistant at the next refresh with no compatibility signal. By contrast, the native integration
   gates on Music Assistant's `schema_version` / `min_supported_schema_version`.

**Not established:** that the observed endpoints are reachable or functional. No connection was made,
no token was requested, and Production was not touched.

---

## 4. Repository grounding

| Topic | Authoritative record | Status |
|---|---|---|
| Music boundary | [home-assistant-boundary.md](home-assistant-boundary.md), *Music Assistant capability review*: Music Assistant is the preferred semantic music-resolution boundary; HTBW does not recreate catalog, search or provider resolution | Canonical |
| Music scenario | [continuity-use-cases.md](../scenarios/continuity-use-cases.md), Use Case 16 (16.8–16.10: Music Assistant resolves; no silent substitution; native MA player provider preferred, HA media player fallback) | Canonical |
| Provider-neutral intent | BW-REQ-0963 (Concierge contract, prohibition 19) | ACTIVE |
| Preference scope | BW-REQ-1487 (DL-112 clause 7), [continuity-contract.md](../contracts/continuity-contract.md) *Scope rules* (BW-REQ-0327 … 0333), DL-100 | Canonical |
| Session / provider state | BW-REQ-0345: resuming is "a Session with a resume candidate and a Governed Reference to provider-owned state" | ACTIVE |
| Follow-Me | BW-REQ-0324, 0347, 0354, 0356, 0360, 0368 (Continuity contract) | ACTIVE |
| Identity for personal media | BW-REQ-0496: "Play my playlist" requires a resolved identity (Operational Trust) | ACTIVE |
| Announcing | BW-REQ-0955 / BW-REQ-0575 (P32: authority to act is not authority to announce); BW-REQ-1024 (shared surface, unknown occupancy) | ACTIVE |
| Competing residents | BW-REQ-1488 (DL-112 clause 8: no averaging) | ACTIVE |
| Source vs reasoning genre | BW-REQ-1491 (DL-112 clause 11) | ACTIVE |
| Room endpoints | BW-REQ-0059 (music, announcement endpoints are Room Configuration vocabulary) | ACTIVE |
| MCP posture | #185 (closed, Owner Acceptance PASS 2026-12-02): "HTBW builds no MCP server or client; … MCP is transport, not authority; the Stage 1 MCP pilot is declined" ([open-decision-issue-index.md](../governance/open-decision-issue-index.md)) | Owner-accepted |
| Production MCP exposure | #224 (open, Owner review required): Production MCP Read-only enabled; per-API URLs ignore Read-only for an administrator credential | Open |
| General Reasoning | OD-100 / #223 (open) | Open |
| Home Intelligence mechanics | #190 (open, research required) | Open |
| Extended Intelligence IF-11 | [foundation-decision-package.md](../blueprint/foundation-decision-package.md), IF-11 review (PROPOSED, DEC-09/10/12) | Proposed |
| Production behaviour | [production-behavior-catalog.csv](../reference-home/production-behavior-preservation/production-behavior-catalog.csv) BHV-05, 07–10, 16, 24, 27 | Evidence |

**Current implementation versus approved architecture.** The HTBW integration (`custom_components/htbw`)
contains **no music, queue or announcement execution**. Its only media relationship is the Room's
spoken-response output (`media_player` selection in `room_config.py` and `interaction.py`). Pause, duck,
TTS and resume orchestration exists **only in Production Home Assistant scripts** (for example
`script.sonos_speak_with_ducking_room`, BHV-16 ducking while a satellite listens, BHV-10 album playback
through `music_assistant.get_library`/`search` and a `*_sonos_ma` proxy entity). Those scripts are
preserved behaviour evidence, not HTBW architecture. The pre-refoundation contracts that described
deterministic duck/pause/resume (`service-contracts.md`, `room-model.md`) are **Historical — superseded**.

### Discrepancies against the directive's stated model

| # | Directive statement | Repository record | Consequence |
|---|---|---|---|
| D-1 | "Concierge selects the appropriate Sonos or other configured output" | Execution is "the target Room's configured media capability — a native Music Assistant player provider, or a supported Home Assistant Media Player fallback" (UC16 row 7) | Concierge selects the **Room**; Room Configuration names the endpoint; Music Assistant's player provider executes. Consistent in intent, more precise in the record |
| D-2 | "Existing orchestration manages playback, pause, ducking, TTS, resume" | Exists in Production scripts only; no HTBW implementation; superseded contracts | "Accepted behaviour" to preserve is the Production behaviour and the Continuity room-scoped values (duck volume, TTS volume), not an HTBW engine |
| D-3 | Room state "last song, last genre, music volume, duck volume, TTS volume" | Matches DL-100 / DL-112 clause 7 / continuity model | None |
| D-4 | Person preferences artist / genre / album / playlist | Matches | None |
| D-5 | (Register) | BW-REQ-0327 … 0333 were extracted from a two-column table as single statements ("Preferred artist — Room-scoped: Last song played in the room"). Read literally they pair a Person-scoped and a Room-scoped value | **Traceability extraction defect**, not an architectural conflict; the source contract is correct. Corrected 2026-12-19 under DL-183 clause 7 (section 0), with no identity or cardinality change |

---

## 5. Native Home Assistant versus Music Assistant API versus MCP

| Criterion | A — Native HA integration + `media_player` | B — Direct Music Assistant API | C — Music Assistant MCP |
|---|---|---|---|
| Native-First (P21, DL-30, DL-175) | **Native** (official Core integration) | Deviation: bypasses HA entities and actions | Deviation inside Core; native only as HA's own `mcp` client for conversation agents |
| Coverage for Core needs | Search, library, queue, play, enqueue, transfer, announce, group, volume, state | Superset | Subset: no transfer, no announce, no create playlist, no genre |
| Discovery quality | Filters artist, album, library_only, media_type, limit | Full | Free-text query + media_type |
| Queue management | enqueue modes, get_queue, transfer_queue | Full | play modes, clear, get_queue |
| Player control | Full `media_player` | Full | Name-addressed tools |
| Person preferences | `username` attribution | Per-user token | Impersonated MA user via HA user link (App only) |
| Authorization | HA user + HTBW enforcement | MA token | MA scopes; HA admin for per-API URL |
| Identity context | HTBW supplies; HA Context | None | None (MA user only) |
| State sync / events | Native entity state + events | WebSocket events | None (poll) |
| Latency (structural, unmeasured) | One HA action → integration's persistent WebSocket | One call | HA `mcp` client opens a **new HTTP session per tool call** (`async with mcp_client(...)` in `async_call`) plus LLM turn(s) |
| Offline | Local | Local | Local (HA path) |
| Error recovery | Config-entry states, Repairs, reauth | Own code | 30 s timeout → HomeAssistantError; 401 → reauth |
| API stability | HA action schema + MA schema version gate | Schema-version gated; HTBW would own compatibility | Unversioned tool schemas; maintainers say MCP "is still evolving" (community page) |
| Maintenance for HTBW | Lowest | Highest | Medium, plus LLM-dependency |
| Explainability | HTBW Decision Trace around a deterministic action | Same, own code | Tool call is a model choice; needs separate capture |
| Release 2.0 extensibility | Core can answer IF-11 discovery with native actions | — | Useful for external AI clients only |

**Smallest justified departure from native mechanisms: none.** No verified Core gap requires B or C.

---

## 6. Current BehavesWell music responsibility map

| Responsibility | Owner today (record) |
|---|---|
| Household context, Room resolution, identity, preferences, authorization, explanation | BehavesWell (Concierge, Continuity, Operational Trust, Decision Trace) |
| Room output endpoint | Room Configuration (BW-REQ-0059) |
| Catalog, search, semantic resolution, library, queues, playback, provider selection | Music Assistant (boundary review; UC16) |
| Entities, actions, device relationships, areas, users | Home Assistant |
| Player hardware, audio-clip mechanisms | Sonos / player providers |
| AI tool use by native conversation agents | Home Assistant (outside HTBW; DL-118 unmediated) |
| Home Intelligence / Extended Intelligence | No music responsibility assigned |

## 7. Proposed responsibility map

The directive's hypothesis is **confirmed with three corrections**:

| Party | Responsibility (PROPOSED) | Correction to the hypothesis |
|---|---|---|
| BehavesWell | Household context, identity, preferences, authorization, desired experience, Session and Continuity, explanation, **and the decision to act** | — |
| Music Assistant | Discovery, library, queues, queue transfer, playback, announcements on its players | Owns **queue state**; HTBW keeps only a Governed Reference (BW-REQ-0345) |
| Home Assistant | Entities, actions, device and area relationships, users, conversation agents | It is also the **MCP host and aggregator**, so a second, non-HTBW control path exists |
| MCP | Transport for **external or native AI clients** to Music Assistant tools | Not "bounded" by itself: built-in scopes are per Music Assistant user, not per household purpose. **Not used by Core.** |
| Extended Intelligence (R2.0) | Reasoning over Core-provided, read-only music discovery results | Never a direct Music Assistant client by default |

**Duplicated responsibility identified:** two parallel control paths to the same players:
- HTBW → native action;
- HA conversation agent → MCP → Music Assistant.

They are independent and can conflict. This is not created by HTBW and is not solved by HTBW. Section 15
records it as an Owner decision under #224.

**Placement of MCP:** not inside Core; not behind a Core adapter in Release 1.0; at most a Release 2.0
consideration, and even there **Core-mediated** (section 11).

---

## 8. Eight household scenarios

Person A and Person B are synthetic Persons. "Native" means the HA Music Assistant actions.

| # | Identity confidence | Preference authority | Room / output | Discovery | Queue owner | Execution | Persistence | Conflict | Explanation | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 Person A: "my favorite jazz" in the Den | **Resolved identity** (BW-REQ-0496 Personal class) | Person A's preferred genre (Person-scoped) | Den → Room Configuration music endpoint | Native `search`/`get_library` with Person A's MA `username` | Music Assistant | `music_assistant.play_media` | Room last song/genre (Continuity); Session reference | Existing Den session: Continuity rules | Decision Trace: Person, preference used, resolved items, player | Unresolved identity → household default or ask; MA down → "Unavailable", no static substitute (UC16.9) |
| 2 Person B: preferred playlist, Primary Bedroom | Resolved identity | Person B's preferred playlist | Primary Bedroom endpoint | `get_library media_type=playlist username=B` | MA | play_media | as 1 | Bedroom occupancy and quiet hours via Operational Trust | as 1 | Playlist missing → Clarification required |
| 3 Unidentified speaker | Unresolved | **None**; no personal preference applied | Device's Room | Generic request only | MA | play_media (household/guest default, DL-71) | Room state only | — | Records "identity unresolved" | Personal request ("my playlist") refused or reduced |
| 4 Continue in another room | Resolved, and Follow-Me eligibility (BW-REQ-0354/0356) | Person's Follow-Me setting | Origin and destination Rooms both known | Not needed | MA | **`music_assistant.transfer_queue`** (position preserved by MA) | Session moves; Governed Reference updated | Destination busy → Continuity blocking attribution (BW-REQ-0352) | Transfer reason, blockers | Transfer fails → origin keeps playing; honest failure |
| 5 Two People, different preferences | Both resolved | Neither overrides; **no averaging** (BW-REQ-1488) | Shared Room | — | MA | Explicit requester's intent wins; otherwise Room state | — | Concierge asks or uses the explicit request | Records whose preference applied | — |
| 6 Person leaves while playing | Presence evidence, not identity assertion (DL-06) | Follow-Me / never-transfer | Origin Room | — | MA | Pending Follow-Me (BW-REQ-0368) or nothing | Session stays | Ambiguous destination → no transfer | Pending intent recorded | No hidden transfer |
| 7 Person returns and resumes | Resolved | Person's resume eligibility | Room | Not needed | MA (if queue still exists) | Resume via queue / last media | Experience History (DL-122) | Another active experience blocks | Resume candidate used | Queue gone → offer re-start, never claim resume |
| 8 Natural-language playlist | Resolved; **Personal + library write** | Person's library | — | LLM interpretation + native search | MA | **No supported create path verified** (MCP T13 only adds to an existing playlist; native has none) | MA library | — | Would need reasoning-derived record (BW-REQ-1491) | **Not deliverable** in Release 1.0; new feature without release assignment |

Notes: a recognized Person never authorizes every action automatically (Operational Trust action risk);
Music Assistant supplies no household identity fusion. Its "user" is an account, not a Person.

---

## 9. Experience Continuity assessment

| Concept | Authority | Lifecycle |
|---|---|---|
| **Music Assistant queue state** (items, position, shuffle, repeat) | Music Assistant | Lives with the MA player queue; cleared on transfer source |
| **BehavesWell experience context** (Session, Follow-Me intent, resume candidate, blocking attribution) | Continuity | Session lifecycle; Governed Reference to the MA queue (BW-REQ-0345) |
| **Home Assistant player state** | Home Assistant `media_player` entity | Runtime state |
| **Person preferences** | Continuity (Person-scoped) | Person lifecycle; DEC-03 places Person configuration in `htbw.household` (PROPOSED) |

Findings:

- Music Assistant already provides **queue transfer with position** (`transfer_queue`, VERIFIED in
  source) and **grouping** (`join`/`unjoin`). Continuity should reuse them. **No competing queue
  engine is justified.**
- **MCP adds nothing to continuity:** it has no transfer tool and no events. It cannot detect a Room
  change or a player disappearing.
- **Simultaneous sessions and competing requests** remain a Continuity concern. Music Assistant
  arbitrates nothing between People.
- **Unverified:** whether transfer between a Sonos group and a single Sonos keeps position exactly;
  whether `transfer_queue` preserves radio-mode continuation. See the proof of concept.

## 10. Announcement orchestration impact

- **MCP: no impact.** The built-in server has no announcement tool.
- **Native alternative exists (VERIFIED):**
  - `music_assistant.play_announcement` accepts message plus TTS entity, or a url, with pre-announce
    chime and `announce_volume`.
  - `media_player.play_media` with `announce: true` means "pause what is playing, play the
    announcement, and resume" (developer documentation).
  - Music Assistant source (`controllers/players/announcements.py`, 2.11.1) uses the player's
    **native** announcement where available. Otherwise its fallback records a restore point, sets a
    temporary volume, plays the clip and **resumes playback**.
- **Difference from accepted Production behaviour:**
  - Production **ducks** to a learned, Room-scoped duck volume (BHV-16, `sonos_speak_with_ducking_room`).
  - Music Assistant's fallback **interrupts and resumes**. Whether its Sonos path overlays (ducks)
    instead is **UNVERIFIED**.
- **Recommendation:** no change now. A native-announcement migration could remove custom
  orchestration, but it needs:
  - measured parity (duck level, gap, resume accuracy, concurrent rooms);
  - the Room-scoped duck and TTS volumes honoured;
  - an explicit migration decision.

  Record it as a separate future ENGINEERING candidate. It is not part of this assessment.

## 11. Authorization and privacy assessment

| Control | Built-in MA MCP (via HA) | BehavesWell enforcement boundary |
|---|---|---|
| Authentication | HA admin token for per-API URL; HA system user token to MA | Core never holds an MA MCP credential |
| Tool-level permissions | MA scopes per MA user; `readOnlyHint` | Purpose-level allowlist decided by Concierge / Operational Trust |
| Player-level permissions | MA `check_player_access` per MA user (players visible to that user) | Room endpoint from Room Configuration; Concierge never targets a player outside the resolved Room |
| Library visibility | Per MA user (impersonation if HA user linked) | Person ↔ MA `username` link held as an access-granting link (PROPOSED DEC-03 places such links in `htbw.trust`) |
| Provider access | Per MA user | — |
| Playlist modification / destructive | `remove_favorite`, `clear_queue`, `add_to_playlist` callable with `library.write` / control scopes; **no confirmation in the built-in server** | Library write is Personal action class; confirm per Operational Trust |
| Identity-sensitive | MA has no identity confidence | Operational Trust (BW-REQ-0496) |
| Guest / child / restricted | MA roles (admin, user, guest, service, custom) are account roles, not household roles | Household policy in HTBW |
| Consent | None | HTBW consent records |
| Credential storage | Long-lived HA admin token at the client; MA system token in HA config entry | Not applicable to Core (no MCP use) |
| Revocation | Revoke HA token; MA token revocable | — |
| Audit | No household audit; HA has no Decision Trace for agent tool calls | Decision Trace only for HTBW-mediated actions |

**Conclusions:**

- A successful MCP tool call is not household authorization (#185).
- The built-in server's scopes are **necessary but not sufficient** controls.
- **Unrestricted MCP tools must not be exposed to an LLM acting for HTBW.**
- On Production, the observed per-API URL presents an administrator-credential path that ignores
  Read-only and can call Music Assistant write tools. This belongs to **#224** (OPERATIONS/security),
  not to product architecture.

## 12. Home Intelligence implications

- **Deterministic requests need no LLM:**
  - Home Assistant 2025.6+ has a built-in *Search and Play* intent (Music Assistant voice
    documentation: "no blueprints, no custom sentences and no LLM").
  - Concierge vocabulary resolution handles Room-local transport commands.
- **Ambiguous requests** ("something calm for dinner") may benefit from reasoning. The safe order is:
  1. **read-only discovery**;
  2. **candidate selection**;
  3. **validation** (the item uri exists through native `get_library`/`search`; the request matches
     the Person's authority);
  4. **Concierge authorization**;
  5. native execution.

  Discovery before authorization is acceptable only because discovery is read-only and returns
  catalog data, not private data of another Person.
- **AI-selected tools must not bypass Concierge.** No write tool is attached to a resident-facing
  assistant that acts for HTBW. This is consistent with the 2026.11 record that the administrator tool
  set is never attached to Concierge, General Reasoning, Home Intelligence or Extended Intelligence.
- **Failures** use the honest-response vocabulary (Unavailable, Clarification required).
- **Performance (no measurement made; none claimed).** Proposed measurements, on HA-DEV:
  - intent → selection;
  - selection → playback start;
  - end-to-end voice;
  - per-tool MCP overhead (the HA client opens a session per call);
  - cold versus warm calls;
  - timeout and retry behaviour (HA client timeout 30 s, no retry).

## 13. Extended Intelligence implications (Release 2.0)

| Access | Recommendation | Reason |
|---|---|---|
| Read-only library access | **Core-mediated**, purpose-scoped, over IF-11 | Identity band, authorization reference, minimal context and provenance already defined by IF-11 topics |
| Music discovery | **Core-mediated** (Core calls native `search`/`get_library` with the Person's MA username) | Same |
| Playlist creation | Not offered; no verified create path; Owner release assignment needed | Library write |
| Queue control / playback | **Never direct.** The appliance returns a *proposed* selection; Concierge decides and executes | Preserves authorization, correlation, explanation |
| Direct appliance → MA MCP | **Not recommended** | Bypasses identity, purpose and request correlation, Core revocation and the Decision Trace; MA scopes are account-level; tokens long-lived; network location grants nothing |

The private coding AI appliance stays outside this boundary.

## 14. Failure and degradation matrix

| Case | Detectable condition | Safe response | Retry | Duplicate prevention | Household sees | Recovery | Evidence |
|---|---|---|---|---|---|---|---|
| A MCP unavailable | HA MCP client entry not loaded / HomeAssistantError | No effect on Core (not used); native agents lose music tools | HA client retries setup | — | Native agent says it cannot | Entry recovers | HA logs |
| B MA unavailable | MA config entry not loaded; players `unavailable` | Semantic requests "Unavailable"; basic control via fallback player where configured | None for semantic | — | Honest message | Entry reconnect | Decision Trace: MA availability |
| C HA up, MA disconnected | as B | as B | — | — | as B | as B | as B |
| D MA up, HA integration down | Config entry `setup_retry`/error | as B; never call MA directly | Native retry/backoff | — | as B | Repairs / reauth | as B |
| E MCP tool schema change | Not detectable by Core | Core unaffected (native actions) | — | — | — | — | — |
| F Provider auth expires | Search returns no provider results; MA provider error | Library-only results labelled; no substitution | No | — | "That service needs sign-in" if reported, else "not found" | Owner re-auth in MA | Trace: provider unavailable |
| G Player disappears mid-play | Entity `unavailable` | Stop orchestration; no fallback to another Room | No automatic | — | Notice if requester present | Player returns | Trace |
| H Queue transfer fails | Action error; source still playing | Keep origin; report failure | One retry only if source unchanged | Check source state before retry | "Couldn't move the music" | Manual retry | Trace: blocking attribution |
| I Identity confidence drops | Operational Trust band | Downgrade to non-personal handling | — | — | Personal content not applied | Re-identify | Trace |
| J Authorization revoked | HTBW trust record | Refuse | — | — | Refusal | — | Trace |
| K LLM chooses wrong track | Not detectable; user correction | Correction path; never auto-repeat | — | — | Ask / correct | — | Reasoning-derived selection recorded |
| L Timeout after partial execution | HA 30 s timeout, outcome unknown | Treat outcome **Unknown**; re-read player state before any retry | Only after state read | State read + request id | "I'm not sure it started" | — | Trace: Unknown outcome |

No case falls back to a different player, Room or provider without authority.

## 15. Foundation decision impact

| Foundation element | Impact |
|---|---|
| DEC-03 / DEC-04 / DEC-05 / DEC-08 (stores, consistency, removal, recovery) | **None.** One clarification-level observation: a Person ↔ Music Assistant `username` link grants library access. It falls under the PROPOSED rule that access-granting links live in `htbw.trust`. No amendment needed |
| DEC-09 / DEC-10 / DEC-12 (explainability, failure policy, IF-11) | **None for Release 1.0.** A future music-discovery purpose would be one more IF-11 purpose using existing topics (identity band, authorization reference, minimal-context allowlist, provenance) |
| Automation catalog AC-01 … AC-10 | None |
| Provider configuration | None; MA remains configured in MA and HA |
| Room output relationships | None (BW-REQ-0059) |
| Messaging / announcement | None (P32 unchanged) |
| Release 1.0 requirements | None amended |
| **DEC-24** | **No verified material dependency; not blocked** |

## 16. Requirement and contract amendment proposals

**No amendment to an accepted requirement is proposed.** Three bounded, non-binding drafts are offered
for Owner consideration:

| # | Target | Proposed text (draft) | Kind |
|---|---|---|---|
| AM-1 | [home-assistant-boundary.md](home-assistant-boundary.md), *Music Assistant capability review* (dated re-verification note) | "Re-verified 2026-12-19 against Music Assistant 2.11.1: the built-in Music Assistant MCP server (15 tools, scope-filtered, tools only) and its import into Home Assistant through the MCP client change no row. Concierge uses the native integration actions; HTBW consumes no MCP (#185)." | Evidence note (governance) |
| AM-2 | `requirements.json` extraction of [continuity-contract.md](../contracts/continuity-contract.md) *Scope rules* (BW-REQ-0327 … 0333) | Split each paired statement into its Person-scoped and Room-scoped halves, under the Traceability Gate rule 6 (stable IDs kept) | Traceability correction |
| AM-3 | Future IF-11 purpose "music discovery" (Release 2.0) | Only if the Owner assigns it: read-only, Core-mediated, Person-scoped, uri-validated, no write | New candidate requirement, **not created** |

## 17. Recommended architecture

**Option E — governed hybrid: A for Core, D-restricted for Release 2.0.**

- **Why preferred:**
  - Native covers every Core need.
  - MCP covers less and carries no household authority.
  - #185 already decided the transport posture.
  - Native-First requires no deviation.
- **What it replaces:** nothing in the accepted architecture. It replaces the *hypothesis* that MCP
  should become a Core music adapter.
- **What it preserves:**
  - the Music Assistant semantic boundary;
  - provider-neutral Concierge (BW-REQ-0963);
  - Person/Room scope rules;
  - Continuity transfer semantics;
  - P32;
  - #185.
- **What it enables:**
  - Continuity reuse of `transfer_queue`;
  - a future native-announcement evaluation;
  - a mediated Release 2.0 discovery purpose.
- **What it does not enable:**
  - LLM playback outside Concierge;
  - playlist creation;
  - direct appliance access;
  - genre browsing beyond search.
- **What remains unknown:** section 20.

Current-state findings are sections 2–4. Sections 7, 11–13 and 17 are proposed future architecture.

## 18. Owner decisions required

| # | Decision | Recommendation |
|---|---|---|
| OWN-1 | Accept the research outcome **ANSWERED**: no Release 1.0 architecture change; Core consumes no MCP | Accept |
| OWN-2 | Production: whether the HA MCP client entry for Music Assistant (re-served at `/api/mcp/mcp-d5369777_music_assistant`, administrator-only, ignores Read-only) should remain enabled | Decide under **#224** (OPERATIONS); no change made here |
| OWN-3 | Scenario 8 (natural-language playlist creation): release assignment | Exploratory; reconsider for Release 2.0 only with a verified create path |
| OWN-4 | Whether a Release 2.0 Core-mediated music-discovery IF-11 purpose should be recorded as a candidate | Defer until Extended Intelligence planning |
| OWN-5 | Authorize the bounded HA-DEV proof of concept (section 19) | Optional; only to close the unknowns |
| OWN-6 | Accept AM-1 / AM-2 as governance updates | Accept AM-2; AM-1 optional |

## 19. Bounded proof-of-concept plan (HA-DEV only; not authorized)

Preconditions: Owner authorization; the Owner creates any token; synthetic data; no Production; no change
to Concierge scripts, Sonos routing or player configuration beyond the test.

| Step | Test | Pass criterion |
|---|---|---|
| P1 | Record HA-DEV Music Assistant and HA versions; list `llm/api/list` | Versions recorded |
| P2 | Native latency: `search` → `play_media` on one Sonos, 20 cold and 20 warm runs | Median and p95 reported |
| P3 | Same selection through the HA MCP client tools (`search_music`, `play`) | Median and p95; per-call session overhead isolated |
| P4 | `transfer_queue` between two Sonos players and to and from a group | Position delta ≤ 2 s; source stopped; radio-mode behaviour recorded |
| P5 | `play_announcement` and `announce: true` on a playing Sonos | Records duck vs pause, gap, resume accuracy, volume restore, two concurrent Rooms |
| P6 | Scopes: an MA user without `library.write`; an HA user linked vs unlinked | Hidden/refused tools as documented; impersonation observed |
| P7 | MA `service` role scope set | Recorded |
| Stop | After P7 | Report only |

## 20. Verification and acceptance criteria for this assessment

- Every tool name and parameter in section 2.3 traces to `music_assistant/providers/mcp_server/tools.py`
  at tag `2.11.1`.
- Endpoint attribution traces to HA `homeassistant/components/mcp/__init__.py` and `config_flow.py`
  (tag `2026.12.2`) and MA `controllers/discovery/controller.py` (tag `2.11.1`).
- No Production system or token was accessed.
- Acceptance is the Owner's decision on OWN-1. Automated checks do not constitute acceptance.

### Source references

| Source | Version / date read |
|---|---|
| https://www.music-assistant.io/settings/ai/ | header 2.11.1; 2026-12-19 |
| https://www.music-assistant.io/plugins/fastmcp-server/ | 2.11.1 |
| https://contributors.music-assistant.io/providers/mcp-tools/ | "Last updated Nov 28, 2026" |
| https://www.music-assistant.io/integration/installation/ , /integration/voice/ , /api/ | 2.11.1 |
| https://contributors.music-assistant.io/architecture/api-and-events/ | "Last updated Dec 4, 2026" |
| https://github.com/music-assistant/server tag 2.11.1: `providers/mcp_server/*`, `controllers/discovery/controller.py`, `controllers/webserver/auth.py`, `controllers/player_queues/controller.py`, `controllers/players/announcements.py` | 2026-12-19 |
| https://github.com/music-assistant/models `music_assistant_models/auth.py` (Scope, UserRole) | default branch, 2026-12-19 |
| https://www.home-assistant.io/integrations/mcp_server/ , /integrations/mcp/ , /integrations/music_assistant/ , /integrations/media_player/ | 2026.12.2 |
| https://contributors.home-assistant.io/core/entities/media-player/ ; /core/internals/llm-api/ (redirected from developers.home-assistant.io) | 2026-12-19 |
| https://github.com/home-assistant/core tag 2026.12.2: `components/mcp/__init__.py`, `coordinator.py`, `config_flow.py`, `manifest.json` | 2026-12-19 |

### Remaining unknowns

| # | Unknown | Closes by |
|---|---|---|
| U-1 | Scope set of the Music Assistant `service` role used by Home Assistant | P7 / source |
| U-2 | Sonos announcement path in Music Assistant: overlay (duck) or interrupt-and-resume | P5 |
| U-3 | `transfer_queue` position accuracy across groups; radio-mode continuation | P4 |
| U-4 | Measured latency of native versus MCP paths | P2, P3 |
| U-5 | Whether Music Assistant's command API offers playlist creation | Source / API docs |
| U-6 | Reachability of the observed Production endpoints | Not to be tested (Production) |
| U-7 | Whether HA conversation agents can restrict an imported MCP tool set below set granularity | HA documentation / source |
| U-8 | Exact Music Assistant `music/search` arguments over the command API | `/api-docs` on HA-DEV |
