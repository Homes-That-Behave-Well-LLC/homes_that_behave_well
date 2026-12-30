# BehavesWell Voice Evidence (Home Assistant App)

> **Development runtime only.** Not ready for household enrollment or production biometric use. See
> [DOCS.md](DOCS.md).

**BehavesWell Voice Evidence** (formerly HTBW Voice Evidence; DL-154) is an independent,
environment-neutral, local voice-evidence runtime. It creates and manages Voiceprints and compares a
voice sample against every eligible Voiceprint, returning ordinal Match Levels. It never resolves who
is speaking; BehavesWell Core Identity does that. Packaged as the **BehavesWell Voice Evidence App**, it
runs as a Home Assistant App (formerly add-on) and currently serves one consumer: BehavesWell Core, Home
Assistant Edition (integration domain `htbw`). Technical identifiers are unchanged: slug, directory and
package `htbw_voice_evidence`, distribution `htbw-voice-evidence`, `HTBW_VE_*`, and the key-derivation
domain.

Version 0.1.0 is the Phase 2 runtime foundation (issue #162), 0.1.1 changes only the displayed
name, and 0.1.2 moves Voiceprints and retained recordings to the Voice Identity branch of HTBW
Connected Storage, with restore re-validation (issue #212). The foundation covers: packaging, bearer authentication, Supervisor discovery provisioning,
Contract A status/health, pinned model acquisition and verification, the ONNX speaker encoder,
App-owned storage, and the Voiceprint lifecycle mechanics (retention, deletion, and encoder migration
gated on an HTBW-issued household migration authorization). Version 0.2.0 adds enrollment (Contract B, issue #163), and 0.3.0 lets it be finished later (DL-264).
Version 0.4.0 adds comparison (Contract C, issue #164). It answers `unavailable` (`uncalibrated`) until
Match Levels are calibrated from an accuracy test with real voices (DL-268). Version 0.5.0 adds the
App's half of that test (DL-270): it scores commands a known person read and reports counts only.

Household documentation: [DOCS.md](DOCS.md). Model licence: [MODEL_LICENSE.md](MODEL_LICENSE.md).

## Layout

| Path | Purpose |
| --- | --- |
| `config.yaml`, `Dockerfile`, `rootfs/`, `translations/` | Home Assistant App packaging |
| `htbw_voice_evidence/` | Python runtime package |
| `tests/` | App test suite (synthetic audio only) |
| `requirements.txt` | Pinned runtime dependencies (Debian trixie, Python 3.13) |
| `requirements-test.txt` | Test and lint tooling |

## API (Contract A v1.0, Contracts B and D)

`GET /v1/status` and `GET /v1/health` on port 8099, internal network only. Contract B:
`POST /v1/enrollments` with body `{"person_id": "...", "recordings": [ten base64 strings]}`, each raw
16 kHz 16-bit mono PCM, answering `{"person_id", "outcome": "created" | "enrollment_failed",
"reason_code"}`. Contract D:
`POST /v1/enrollments/recordings` with body `{"person_id": "...", "index": 0-9, "recording": "base64"}`
saves one phrase, only while the household keeps recordings; `POST /v1/enrollments` with
`{"person_id": "...", "saved": true}` then creates the Voiceprint from the ten saved phrases.
`POST /v1/enrollments/delete` with body `{"person_id": "..."}`, answering
`{"person_id", "outcome": "deleted" | "delete_failed", "reason_code"}`; or, household scope,
with body `{"scope": "household"}`, answering `{"scope", "outcome", "reason_code"}`. Status
reports `storage_selection.root_id`, the HTBW-mirrored storage root identifier being applied (option
`voice_identity_root_id`; never a path). Every route
requires `Authorization: Bearer <api_secret>`; anything else is `401`.

## Development

Run from this folder, with a virtual environment outside the repository using the same
Python minor version as the image (3.13):

```bash
python3.13 -m venv ~/.venvs/htbw-voice-evidence-tests
~/.venvs/htbw-voice-evidence-tests/bin/pip install -r requirements-test.txt
PYTHONDONTWRITEBYTECODE=1 ~/.venvs/htbw-voice-evidence-tests/bin/python -m pytest
~/.venvs/htbw-voice-evidence-tests/bin/ruff check --no-cache .
~/.venvs/htbw-voice-evidence-tests/bin/ruff format --no-cache --check .
```

The real-model smoke test downloads the pinned model into a cache outside the repository:

```bash
HTBW_VE_MODEL_CACHE=~/.cache/htbw-voice-evidence \
  ~/.venvs/htbw-voice-evidence-tests/bin/python -m pytest -m real_model
```

Running the App locally outside the Supervisor:

```bash
HTBW_VE_DATA_DIR=~/.cache/htbw-voice-evidence/data python -m htbw_voice_evidence
```

Environment variables: `HTBW_VE_DATA_DIR` (default `/data`), `HTBW_VE_SHARE_DIR` (default `/share`;
the App looks for `<share>/<connection>/HTBW/voice_identity` beneath a valid `.htbw-root.json`),
`HTBW_VE_EXTERNAL_STORAGE_REFRESH_INTERVAL_S` (30), `HTBW_VE_PORT` (8099),
`HTBW_VE_ADVERTISED_HOST` (container host name), `HTBW_VE_OPTIONS_POLL_INTERVAL_S` (30),
`HTBW_VE_MODEL_RETRY_INTERVAL_S` (600), and `SUPERVISOR_TOKEN` (set by the Supervisor).
