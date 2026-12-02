# HA-PROD Partial Host/Service Stall — 2026-12-02

> **Document status: Operational — Reference Home incident evidence record.** Not architecture-of-record.
> Creates no authority, decides nothing, and amends no ADR, contract, model, or decision-ledger entry.

| Field | Value |
|---|---|
| Incident identity | `RH-INC-2026-12-02-HA-PROD` (first controlled Reference Home incident record; no prior identity convention existed) |
| Subject | HA-PROD Partial Host/Service Stall |
| Date | 2026-12-02 (all times America/Chicago, UTC−06:00) |
| Environment | Reference Home Production Home Assistant (HA-PROD), Home Assistant OS on a dedicated x86-64 host with NVMe storage |
| Software baseline at failure | Home Assistant Core **2026.11.3**; Supervisor 2026.11.0 |
| Failure domain | **HOST PARTIALLY RESPONSIVE; HIGHER-LEVEL SERVICES IMPAIRED** |
| Root cause | **UNKNOWN** |
| Restart signature | **FORCED RESET / UNCLEAN BOOT** (VERIFIED) |
| Prior occurrence | 2026-11-26 → 2026-11-27 Recorder-evidenced unclean stop — see [§7](#7-prior-occurrence-cross-reference). **Not merged; no common root cause inferred.** |
| Record status | Open — root cause UNKNOWN; follow-up evidence priorities in [§9](#9-follow-up-evidence-priorities) |

Evidence labels: VERIFIED (read directly from retained evidence), OWNER PROVIDED, INFERRED, UNKNOWN.
Network addresses, hostnames, entity identifiers and signed URLs are deliberately omitted per the
**DL-89** placeholder convention and the **#197** rule; they remain only in the local raw evidence
package ([§8](#8-evidence-package-and-custody)).

---

## 1. Summary

At approximately 14:28 every persistent writer on HA-PROD — Home Assistant Core, the Supervisor, and
the host journal — stopped writing at the same time, with no shutdown, crash, traceback, OOM, or
watchdog record persisted. The kernel network stack remained responsive (ICMP, TCP 445 accept) while
Home Assistant (TCP 8123), SMB file I/O, and Production MCP were unavailable. The Owner restored
service by physically restarting the server; boot evidence verifies an unclean prior shutdown.

## 2. Verified timeline

| Time | Event | Classification | Label |
|---|---|---|---|
| 04:45:00–04:47:02 | Daily automatic backup completed normally | — | VERIFIED |
| 13:50:10 | UniFi Access: WebSocket disconnected | — | VERIFIED (Core log) |
| 13:53:49 | UniFi Access setup SSL certificate-verification error (config flow) | — | VERIFIED (Core log) |
| 14:01:53 | UniFi Access reconfigured/reloaded (config entry modified; WebSocket disconnect logged) | — | VERIFIED |
| 14:02:56–14:15:13 | 41 UniFi Access entities removed | — | VERIFIED (entity registry; Recorder `entity_registry_updated`) |
| 14:18:35–14:26:30 | Dashboard saves | — | VERIFIED (Recorder `lovelace_updated`) |
| 14:26:30.668 | Last recorded Owner HA activity (final pre-failure Recorder event) | — | VERIFIED |
| 14:27:51.300 | Last persisted journal record (any source) | — | VERIFIED |
| 14:27:58.910 | Last Recorder state activity | **LAST KNOWN GOOD** | VERIFIED |
| 14:27:58–14:32:51 | Failure start bounded to this interval (expected 14:32:51 Supervisor proxy record and 14:34:08 hourly Supervisor check are absent); exact time UNKNOWN | **ACTUAL FAILURE START — UNKNOWN** | INFERRED bound |
| ~14:35 | Owner observes Home Assistant unreachable; UniFi shows link active | **FIRST OBSERVED FAILURE** | OWNER PROVIDED |
| Before 14:52:08 | Owner physical restart of the server | **RESTORATION INTERVENTION** | OWNER PROVIDED |
| 14:52:08 | HAOS kernel boot; filesystem journal recovery; journald reports unclean shutdown | — | VERIFIED |
| 14:52:23.9 | Supervisor setup starts | — | VERIFIED |
| 14:53:07 | Core startup begins; Recorder resumes (new run) | — | VERIFIED |
| 14:53:30.140 | `homeassistant_start` | — | VERIFIED |
| 14:53:31 | TCP 8123 open, HTTP 200 | **SERVICE RESTORED** | VERIFIED (probe) |
| 14:53:52.884 | `homeassistant_started` | — | VERIFIED |
| After 14:53:52 | Production MCP restored; exact time UNKNOWN | — | VERIFIED (time UNKNOWN) |
| Not captured | Ethernet link down/up during restart | — | UNKNOWN |

## 3. Pre-restart signature

Observed between approximately 14:35 and the restart.

| Probe | Result | Label |
|---|---|---|
| Physical Ethernet link | Active, GbE, full duplex; client still associated | OWNER PROVIDED (UniFi) |
| ICMP | 4/4 replies, 0% loss, < 1 ms | VERIFIED |
| TCP 8123 | Failed | VERIFIED |
| TCP 445 | Accepted | VERIFIED |
| SMB filesystem request | Hung indefinitely; client did not promptly return on Ctrl+C | VERIFIED |
| Production MCP | Unavailable | VERIFIED |
| Local video output | No signal | OWNER PROVIDED |

## 4. Evidence findings

**Core.** Last Core log entry 14:25:09 (benign media-relay warning coincident with a dashboard save).
No shutdown, crash, fatal exception, traceback, event-loop-blocking, watchdog, OOM, Recorder/SQLite, or
filesystem error in the retained Core log before the cutoff.

**Recorder.** Abrupt cutoff after 14:27:58.910; no state rows 14:28–14:52; no `homeassistant_stop` or
final-write event; the affected Recorder run (started 2026-11-30) is marked `closed_incorrect = 1`,
ended by the new run at 14:53:07.

**Host.** Boot at 14:52:08 shows filesystem journal recovery on both the overlay and data partitions
and journald reporting the system journal "corrupted or uncleanly shut down" — **FORCED RESET /
UNCLEAN BOOT**. No NVMe, filesystem, kernel panic, OOM-killer, hung-task, thermal, or network-interface
reset record was persisted before the cutoff; boot shows no NVMe or filesystem error. Because the
journal itself stopped persisting at the cutoff, absence of a kernel record is **not** evidence of
absence.

**SMB/Samba.** No Samba App log records were retained for 13:30–restart. TCP 445 accepting while file
I/O hung is consistent with a responsive kernel and stalled user space/storage path; it does not by
itself establish storage failure.

## 5. Causal boundaries

**UNIFI ACCESS / ENTITY / DASHBOARD WORK: TEMPORALLY ADJACENT ONLY. No causal evidence found.**
Classification: **LOCAL INTEGRATION ACTIVITY** — no UniFi Access error, retry storm, or exception
after 14:01:53, 26 minutes before the cutoff.

No cause is assigned to UniFi Access, entity deletion, dashboard editing, backup, network, storage, or
Home Assistant Core.

**Home Assistant Core 2026.12.0** was first offered at 14:53:07, after recovery. The incident occurred
on 2026.11.3; **2026.12.0 did not cause this incident.** This is recorded as release availability only;
the update was not installed during evidence preservation.

## 6. Hypotheses

| | Hypothesis | Status |
|---|---|---|
| **H1** | HOME ASSISTANT CORE / CONTAINER FAILURE | **WEAK** — Supervisor and journal stopped simultaneously; SMB hung; forced reset required |
| **H2** | BROADER HAOS / HOST SERVICE OR RESOURCE STALL | **SUPPORTED** — all persistent writers stopped together while kernel networking answered; only a power cycle recovered |
| **H3** | STORAGE / I/O DEGRADATION | **UNKNOWN** |

**H3 evidence for:** persistent writers stopped together; SMB TCP accepted while filesystem I/O hung;
the prior occurrence coincided with a scheduled backup start.
**H3 evidence against:** no persisted NVMe error; no persisted filesystem error; no boot-time storage
failure.
**H3 would be falsified by:** clean NVMe SMART/error-log evidence, or live console/kernel evidence of a
recurrence showing a non-storage mechanism.

**ROOT CAUSE: UNKNOWN.**

## 7. Prior occurrence cross-reference

| | Prior occurrence (2026-11-26 → 11-27) | This incident (2026-12-02) |
|---|---|---|
| Recorder cutoff | Abrupt; last state 2026-11-26 04:45:10 | Abrupt; last state 14:27:58.910 |
| Recorder run | `closed_incorrect = 1` | `closed_incorrect = 1` |
| Recovery | Restart required (new run 2026-11-27 08:34) | Physical restart required |
| Context at cutoff | Scheduled automatic backup start (04:45) | Shortly after Owner configuration/dashboard activity (temporally adjacent only) |
| Link / ICMP / TCP / SMB signature | Not captured | Captured ([§3](#3-pre-restart-signature)) |
| Host journal | No longer retained | Retained; unclean boot verified |

**PRIOR INCIDENT COMPARISON: PARTIAL MATCH.** Common: abrupt Recorder cutoff, unclean Recorder run,
restart required. The incidents are **not merged** and **no common root cause is inferred**; a matching
signature does not establish the same root cause. The prior occurrence has no separate controlled record.

## 8. Evidence package and custody

Raw evidence was captured read-only and is held **temporarily** in a local engineering-workstation
folder outside any repository (`_local-incident-evidence/HA-PROD-2026-12-02/`), because it contains
private addresses and hostnames that must not be committed:

| Item | Content | Coverage |
|---|---|---|
| `raw-logs/mcp-get_logs-01…16.json` | Verbatim Production MCP `hassio__get_logs` responses with request arguments and retrieval time | Host journal 10:00–restart (complete); Core and Supervisor 10:00–11:15 and 13:05–restart (complete for the required 13:30–restart minimum); Samba App 13:30–restart (no records retained); post-boot unclean-shutdown and storage records |
| `recorder-evidence.json` | Recorder runs, final pre-failure events/states, per-minute state counts 14:00–15:00, first post-restart events/states, prior-occurrence cutoff | Read-only `immutable` open; no database copied |
| `config-change-chronology.json` | UniFi Access config-entry timestamps, 41 deleted-entity timestamps, dashboard/registry storage-file mtimes | Selected non-secret fields only |
| `MANIFEST.sha256` | SHA-256 of every item | — |

The complete previous boot (from 2026-11-30) was not exported: the supported read-only retrieval path
returns at most 500 records per request. Previous-boot records outside the captured windows remain
subject to journal rotation.

**Durable custody destination for the raw package: OWNER DECISION REQUIRED.** No repository governance
defines one.

## 9. Follow-up evidence priorities

1. NVMe SMART / error-log evidence.
2. Host storage/I/O evidence.
3. On recurrence, preserve live console/kernel evidence before reboot where possible.
4. Monitor correlation with backups, sustained storage activity, memory/resource pressure, or other
   repeatable workload.

No intrusive tests were executed.

## 10. Changes made during investigation and preservation

None to Production runtime, Home Assistant configuration, HA-DEV, MCP, or network. Home Assistant Core
2026.12.0 not installed.

---

## Related documents

- [production-evidence-register.md](../production-behavior-preservation/production-evidence-register.md)
- [document-register.md](../../governance/document-register.md) §14
- [decision-ledger.md](../../governance/decision-ledger.md) — **DL-89** (sensitive-information and placeholder convention)
