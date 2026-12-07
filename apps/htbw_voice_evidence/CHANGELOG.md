# Changelog

## 0.1.2

- Voiceprints and retained enrollment recordings now live in the **Voice Identity** folder of the
  household's HTBW Connected Storage, never in the App's private storage (DL-151 Decision 7,
  issue #212). The App maps Home Assistant's `share` folder (read/write) to reach it, and finds the
  folder itself from HTBW's storage marker. No storage path is exchanged with HTBW.
- No fallback: until HTBW creates the folder (when the household enables Voice Identity), the App
  reports `external_storage_not_provisioned` and stores nothing biometric anywhere. Two candidate
  folders are reported as `external_storage_ambiguous`; an unusable folder as
  `external_storage_unavailable`.
- Restore governance: whenever the folder is attached (start, reconnect, reinstall or restore),
  every Voiceprint is re-validated before it can be current. The App checks its Person binding, its
  compatibility identity and encoder, and its artifact's integrity and shape. Anything that fails is
  marked incompatible, with the reason. A Voiceprint filed under the wrong Person is never reported
  and never deleted by startup cleanup.
- The model cache (`models/*`) is excluded from App backups (`backup_exclude`). The API secret's
  backup treatment is unchanged.
- Phase 2 test artifacts left in the App's private storage are never read, promoted, migrated or
  deleted. They are only counted in the log.

## 0.1.1

- Public product name changed to **BehavesWell Voice Evidence** (formerly HTBW Voice Evidence;
  DL-154, issue #216). The App name and description are updated.
- Metadata only. No runtime, storage, slug, key-derivation, Voiceprint, retention, comparison, or
  discovery change. Existing Voiceprints and retained recordings remain in place.

## 0.1.0

- Initial Phase 2 runtime foundation (issue #162).
- Home Assistant App packaging on the official Debian base image (glibc, for onnxruntime).
- Bearer authentication with an App-generated secret, provisioned to HTBW via Supervisor
  discovery; rotation through `hassio.app_stdin` (`rotate-secret`).
- Contract A v1.0: `GET /v1/status` and `GET /v1/health`.
- Pinned WeSpeaker ECAPA-TDNN512-LM ONNX model: revision-pinned download, SHA-256
  verification before activation and on every load, no fallback, no auto-update.
- NumPy Kaldi-compatible 80-bin log-mel filterbank with per-utterance mean normalization.
- App-owned storage, retention reconciliation, enrollment deletion and encoder migration
  mechanics (no public enrollment or comparison API).
- Encoder migration (rebuild/remove) runs only under an HTBW-issued household
  `migration_authorization` for the active `compatibility_id`; without it, mismatched
  Voiceprints are kept and marked incompatible (`migration_not_authorized`). Startup never
  migrates; the authorization transport is later-phase scope.
