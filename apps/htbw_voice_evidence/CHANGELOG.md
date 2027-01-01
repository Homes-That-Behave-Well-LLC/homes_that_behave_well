# Changelog

## 0.7.0

- **Learning from everyday requests** (issue #163, DL-269, DL-297), with BehavesWell Core 0.39.0. It is off until a person
  turns it on.
  - `POST /v1/voiceprints/learn` adds a request that was just compared to its person's Voiceprint. BehavesWell Core names
    the request; no sound is sent again.
  - The App checks for itself that the voice matched that person High or better, and nobody else as well. It must also
    still match the ten enrollment phrases, so a Voiceprint can't drift away from them.
  - The ten enrollment phrases always stay, with the latest 30 added. `POST /v1/voiceprints/reset` takes them out.
  - The voice numbers of the last 8 compared requests are held in memory for a minute, then forgotten. The sound is never
    stored.

## 0.6.0

- **Train your voiceprint** (issue #164, DL-292), with BehavesWell Core 0.36.0:
  - Each command a person reads gets two Match Levels: with the enrollment phrases alone, and with the commands read
    before it. It is matched first and added afterwards.
  - `POST /v1/accuracy/keep` adds the commands to the Voiceprint: the ten enrollment phrases always stay, with the
    latest 30 commands. `POST /v1/voiceprints/reset` takes them out again.
  - The voice numbers of each command are kept with the results and deleted with them. The sound is never stored.
  - Results from an earlier version have no voice numbers, so those commands have to be read again.
- **Match Levels are calibrated** for the pinned encoder (DL-292), by language and length of speech, from public
  recordings with simulated room sound. A language that wasn't measured gets the strictest limits. Comparisons now
  answer with levels; BehavesWell Core doesn't use them for everyday requests yet.

## 0.5.2

- **App icon** (issue #228, DL-275): Home Assistant shows the approved BehavesWell Voice Evidence mark
  instead of the generic puzzle piece. It has a solid background so it can be seen on light and dark
  themes. A dark version, `dark_icon.png`, is included; Home Assistant doesn't use one for Apps today.
- The notes on this App's Configuration page use BehavesWell Core's own names and say what each setting
  covers (DL-273).
- The documentation and README describe what the App does today: enrollment and the accuracy test work, and
  voices are not recognized yet. How the App works didn't change.

## 0.5.1

- **Fixed: nothing could be saved after Voice Identity was turned off and quickly on again**
  (issue #163). The App now recognizes the new Voice Identity folder even when it never saw the old
  one missing. An App already stuck this way recovers when it starts.
- When a phrase or Voiceprint can't be saved for that reason, the answer is `voice_data_deleted`
  instead of `storage_error`, and the log says a phrase wasn't saved and why.

## 0.5.0

- **Household accuracy test** (issue #164, DL-270), for people who have a Voiceprint and agreed to
  take part in BehavesWell Core:
  - `POST /v1/accuracy/samples` scores one command a known person read against every current
    Voiceprint. The sound is never stored.
  - `GET /v1/accuracy` reports counts only, separately for near and far and for short and longer
    commands. No score leaves the App.
  - Results are kept beside the person's Voiceprint and deleted with it, or on their own with
    `POST /v1/accuracy/delete`.
  - Contract A status lists `accuracy_test` in `optional_capabilities`.

## 0.4.0

- **Voice comparison** (issue #164, Contract C, DL-268): `POST /v1/comparisons` takes one voice sample
  and compares it with every current Voiceprint. The answer is one Match Level for each of them, or
  one technical outcome. It never picks a winner, never includes a score, and the sample is never
  stored.
- **Not in use yet.** Match Levels have no calibration until accuracy is tested with real voices, so
  every comparison answers `unavailable` with the reason `uncalibrated`, and Contract A status
  doesn't list `comparison` in `optional_capabilities`.

## 0.3.0

- **Finish an enrollment later** (issue #163, DL-264), only while the household keeps recordings:
  - `POST /v1/enrollments/recordings` saves one phrase in the Voice Identity folder on the
    household's external storage. `POST /v1/enrollments` with `"saved": true` creates the
    Voiceprint from the ten saved phrases.
  - An unfinished enrollment and everything it saved is deleted 30 days after its first phrase, when
    BehavesWell Core asks for that person's voice data to be deleted, when Voice Identity is turned
    off, and when the household chooses not to keep recordings.
  - Contract A status lists `enrollment_resume` in `optional_capabilities`, and
    `unfinished_enrollments` with how many phrases are saved and when they are deleted.

## 0.2.0

- **Enrollment** (issue #163, Contract B): `POST /v1/enrollments` takes a person identifier and exactly
  ten recordings, creates that person's one Voiceprint, and answers `created` or `enrollment_failed`
  with a reason. BehavesWell Core sends it only after consent.
  - The household's setting decides whether the ten recordings are kept with the Voiceprint or
    deleted once it is created. When enrollment fails they are always deleted.
  - Contract A status lists `enrollment` in `optional_capabilities`, so BehavesWell Core offers
    enrollment only with an App that supports it.

## 0.1.5

- **Storage root selection** (issue #212 HA-DEV remediation; Owner-approved Contract A amendment):
  - A new option, `voice_identity_root_id`, is managed by HTBW. It carries the opaque identifier of
    the household-selected HTBW storage root, never a path.
  - The App attaches only the Voice Identity folder of the root whose marker carries that
    identifier. Other HTBW roots, such as one from an earlier storage selection, are never used or
    touched. This fixes `external_storage_ambiguous` when an old Voice Identity folder remains on
    another share.
  - With no matching root the App reports `external_storage_unavailable` and never substitutes
    another. Several paths carrying the identifier count as one root only when a transient probe
    file proves they are the same storage; otherwise the result is `external_storage_ambiguous`.
  - Contract A status reports the identifier being applied (`storage_selection`).
  - Household-scope deletion acts only on the selected root (plus legacy private storage).

## 0.1.4

- **Contract D, household scope** (issue #212, Owner-approved amendment): `POST
  /v1/enrollments/delete` with `{"scope": "household"}`. HTBW sends it only after the household has
  confirmed turning off Voice Identity.
  - The App deletes **all** biometric evidence it owns: every Voiceprint (current, incompatible,
    filed under the wrong person, or unreadable), every kept or in-progress recording, and Phase 2
    leftovers in its private storage.
  - It keeps the speaker model, its own settings and state, and its HTBW credential.
  - It answers `deleted` only after checking that nothing biometric remains, otherwise
    `delete_failed` with a reason (`external_storage_*`, `storage_error`,
    `biometric_location_unsafe`, `delete_incomplete`). Repeating the request is safe.
  - From the request onward, no enrollment or other biometric write can happen until a Voice
    Identity folder is attached again (Voice Identity turned back on).
- The person-scope request (`{"person_id": ...}`) is unchanged. A body mixing both forms is
  rejected.

## 0.1.3

- **Contract D (delete and enrollment cleanup)**, issue #212:
  `POST /v1/enrollments/delete` with `{"person_id": ...}` in the body (never in the URL).
  - The App deletes that Person's Voiceprint, retained recordings and any handed-off recordings,
    then checks that none remain. It answers `deleted` only when nothing remains, otherwise
    `delete_failed` with a reason (`external_storage_unavailable`, `storage_error`,
    `delete_incomplete`).
  - Deleting an absent enrollment succeeds. Deletion does not need the model or encoder.
- Retention **Yes → No** is now verified: the App reports the new setting as applied only once
  no retained or handed-off recording remains. A failed deletion keeps reporting the previous
  value and is retried, instead of being shown as done.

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
