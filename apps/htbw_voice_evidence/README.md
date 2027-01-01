# BehavesWell Voice Evidence (Home Assistant App)

> **Development and acceptance testing only.** Enrollment works and is being tested in the Reference Home.
> Voices are not recognized yet. Not ready for production use. See [DOCS.md](DOCS.md).

**BehavesWell Voice Evidence** (formerly HTBW Voice Evidence; DL-154) is an independent,
environment-neutral, local voice-evidence runtime. It creates and manages Voiceprints and compares a
voice sample against every eligible Voiceprint, returning ordinal Match Levels once those are calibrated. It never resolves who
is speaking; BehavesWell Core Identity does that. Packaged as the **BehavesWell Voice Evidence App**, it
runs as a Home Assistant App (formerly add-on) and currently serves one consumer: BehavesWell Core, Home
Assistant Edition (integration domain `htbw`). Technical identifiers are unchanged: slug, directory and
package `htbw_voice_evidence`, distribution `htbw-voice-evidence`, `HTBW_VE_*`, and the key-derivation
domain.

What it does today:

- **Foundation** (issue #162): packaging, bearer authentication, Supervisor discovery, status and health,
  pinned model acquisition and verification, the ONNX speaker encoder, and Voiceprint retention, deletion and
  encoder migration. Migration needs an authorization from BehavesWell Core that cannot be sent yet.
- **Storage** (issue #212): Voiceprints and kept recordings live only in the Voice Identity folder of
  BehavesWell Core's Connected Storage, and are checked again after a restore.
- **Enrollment** (issue #163): ten phrases become one Voiceprint. An enrollment can be finished later while
  the household keeps recordings (DL-264).
- **Comparison** (issue #164): Match Levels are calibrated for the pinned encoder, by the household's language and the
  length of the speech (DL-292). With any other encoder it answers `unavailable` (`uncalibrated`). From
  Core 0.37.0, BehavesWell Core asks for it with each voice request, when the household sets that up (DL-293).
- **Training and accuracy test** (DL-270, DL-292): scores commands a known person read, reports counts and Match
  Levels, and adds the commands to the Voiceprint when asked.

What changed in each version: [CHANGELOG.md](CHANGELOG.md).
Household documentation: [DOCS.md](DOCS.md). Model licence: [MODEL_LICENSE.md](MODEL_LICENSE.md).

## Layout

| Path | Purpose |
| --- | --- |
| `config.yaml`, `Dockerfile`, `rootfs/`, `translations/` | Home Assistant App packaging |
| `htbw_voice_evidence/` | Python runtime package |
| `tests/` | App test suite (synthetic audio only) |
| `requirements.txt` | Pinned runtime dependencies (Debian trixie, Python 3.13) |
| `requirements-test.txt` | Test and lint tooling |

## API

Port 8099, internal network only. Every route requires `Authorization: Bearer <api_secret>`; anything else is
`401`.

| Route | Contract | Purpose |
| --- | --- | --- |
| `GET /v1/status`, `GET /v1/health` | A | Status, reasons and `optional_capabilities` |
| `POST /v1/enrollments` | B | Create a Voiceprint |
| `POST /v1/enrollments/recordings` | B | Save one phrase, only while the household keeps recordings |
| `POST /v1/comparisons` | C | Compare one sample with every current Voiceprint |
| `POST /v1/enrollments/delete` | D | Delete one person's data, or the whole household's |
| `POST /v1/accuracy/samples`, `GET /v1/accuracy`, `POST /v1/accuracy/delete` | Accuracy test | Score a command, report counts and Match Levels, delete results |
| `POST /v1/accuracy/keep`, `POST /v1/voiceprints/reset` | Training | Add the commands read to the Voiceprint; go back to the enrollment phrases |
| `POST /v1/voiceprints/learn` | Learning | Add a request compared within the last minute to its person's Voiceprint: `{"person_id", "request_id"}` |

`POST /v1/enrollments` takes `{"person_id": "...", "recordings": [ten base64 strings]}`, each raw 16 kHz
16-bit mono PCM, or `{"person_id": "...", "saved": true}` to use the ten saved phrases. It answers
`{"person_id", "outcome": "created" | "enrollment_failed", "reason_code"}`. Saving one phrase takes
`{"person_id": "...", "index": 0-9, "recording": "base64"}`.

Deletion takes `{"person_id": "..."}`, answering `{"person_id", "outcome": "deleted" | "delete_failed",
"reason_code"}`, or `{"scope": "household"}`, answering `{"scope", "outcome", "reason_code"}`.

Status reports `storage_selection.root_id`, the storage identifier BehavesWell Core sent (option
`voice_identity_root_id`; never a path).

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
