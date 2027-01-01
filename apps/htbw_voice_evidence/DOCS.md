# BehavesWell Voice Evidence

> **Development and acceptance testing only.** Enrollment works and is being tested. Voices are not
> recognized yet, and the App is not ready for production use.

**BehavesWell Voice Evidence** (formerly HTBW Voice Evidence) is a local, independent voice-evidence
runtime. It produces governed Voiceprint comparison evidence and never decides who is speaking. In Home
Assistant it is installed as the **BehavesWell Voice Evidence App**, runs next to Home Assistant under
the Supervisor, and is used only by its one current consumer: the **BehavesWell Core, Home Assistant
Edition** integration (domain `htbw`).

The App's technical identifiers keep the former name (slug `htbw_voice_evidence`), so existing
installations, settings and stored Voiceprints are unaffected by the rename.

## What it does

- **Enrollment.** It creates one **Voiceprint** from the ten phrases a person records in BehavesWell Core, then
  keeps or deletes the recordings as the household chose.
- **Training.** It says how closely each command a person reads matches their Voiceprint, and adds those commands to it
  when the person chooses. It keeps the results and a voiceprint of each command, never the sound, and deletes them with
  the Voiceprint.
- **Comparison.** When voice recognition is set up in BehavesWell Core 0.37.0 or later, it compares the voice of each
  request, and then forgets the sound. It compares a voice with every enrolled Voiceprint and gives
  each a Match Level. How close a voice must be depends on the household's language; a language that hasn't been measured
  gets the strictest limits. English, Spanish, Catalan, Gujarati and Tamil have been measured.

- **Learning.** If a person turns it on in BehavesWell Core 0.39.0 or later, a request that clearly matched them can be
  added to their Voiceprint. For that, the voice numbers of the latest requests stay in memory for a minute. The ten
  enrollment phrases always stay, with the latest 30 added.

People enroll, train and delete their voice in BehavesWell Core, on their own page under **People**. This App has
no page of its own for that.

The App does not resolve who a person is, does not compute identity confidence, and does
not make trust decisions. Those stay in BehavesWell Core.

## Installation

1. Add this repository to Home Assistant: **Settings** > **Apps** > **Install app** >
   menu > **Repositories**, then enter the repository URL.
2. Install **BehavesWell Voice Evidence** and start it.
3. Home Assistant discovers the App for the BehavesWell Core integration. Confirm it under
   **Settings** > **Devices & services**.

On first start the App downloads its model (about 25 MB) once. Until the download has
been verified, BehavesWell Core shows the App as unavailable.

## Where Voiceprints are stored

Voiceprints, and kept enrollment recordings, are stored in the **Voice Identity** folder of the
home's Connected Storage. That is the external storage you connect once in Home
Assistant (**Settings** > **System** > **Storage**, with the **Share** usage) and select in BehavesWell Core.
They are never stored in the App's own private storage.

- BehavesWell Core creates the Voice Identity folder when you enable Voice Identity. BehavesWell Core also tells the App
  which storage you selected, using an identifier rather than a folder path. The App uses only the
  Voice Identity folder on that storage. Other BehavesWell Core folders on other storage, such as one from an
  earlier selection, are ignored and left untouched. Until then the App shows
  `external_storage_not_provisioned` and stores nothing.
- If the same storage is reachable under two names, the App first checks that they really are the
  same storage. If two different storage locations carry the same identifier, it uses neither
  (`external_storage_ambiguous`).
- The App needs Home Assistant's **share** folder, which it maps with write access. It maps
  nothing else.
- If the storage is disconnected, the App becomes unavailable. It never falls back to its
  private storage. When the storage returns, the App checks every Voiceprint again before using
  it.
- After a restore or reinstall, a Voiceprint is used only if its Person binding, its speaker-model
  compatibility and its file integrity all still check out. Otherwise it is kept, reported as
  incompatible, and never used.

## Settings are managed by BehavesWell Core

The App has two options, both **managed by BehavesWell Core**: set them in BehavesWell Core's Integration Settings.
BehavesWell Core copies them into the App, and any change made directly on the App's Configuration tab is
overwritten.

**Voice Identity storage** identifies the External Storage selected in BehavesWell Core. It is an identifier,
not a folder path, and it is not a password. It is empty while Voice Identity is off.

**Retain enrollment recordings**:

- **No** (default): after a Voiceprint is created, the ten enrollment recordings are
  deleted. The Voiceprint is kept.
- **Yes**: the ten recordings are kept with the Voiceprint, so the Voiceprint can be
  rebuilt when the speaker model is upgraded and the household has authorized the
  migration.
- With **Yes**, an enrollment can be stopped and finished later. The phrases already recorded are
  deleted 30 days after the first one if it isn't finished. With **No**, all ten are recorded in
  one sitting and nothing is saved until the Voiceprint is created.
- Changing **Yes** to **No** deletes all kept recordings, including those of an unfinished enrollment. Voiceprints are kept. The App
  reports the change as applied only after it has checked that no recording remains.

The setting never deletes a Voiceprint.

## Deleting Voiceprints

Only the App deletes Voiceprints and recordings, and only when BehavesWell Core asks it to.

- **For one person** (when they or their caretaker select **Delete**, or their BehavesWell setup is removed): the App deletes that person's
  Voiceprint and every kept recording, then checks that nothing remains. If anything remains, it
  reports the deletion as failed rather than done. Deleting someone who has no Voiceprint succeeds.
  Nobody else's Voiceprint is touched.
- **For everyone enrolled** (only after an administrator confirms turning off Voice Identity): the
  App deletes all biometric evidence it holds. That includes every Voiceprint and recording, any it
  cannot read or match to a person, and leftovers from earlier App versions in its private
  storage. It then checks that nothing biometric remains before reporting success. The speaker
  model, the App's settings and its BehavesWell Core credential are kept. Until Voice Identity is turned on
  again, the App accepts no new enrollment.

## Speaker model changes

When a new speaker model makes existing Voiceprints incompatible, the App does **not**
rebuild or remove anything on its own. Each affected Voiceprint is kept but reported to
BehavesWell Core as incompatible (`migration_not_authorized`) and is never used. Only after the
administrator acknowledges the change in BehavesWell Core, and BehavesWell Core authorizes the migration
for the new model, does the App rebuild Voiceprints from kept recordings. A person without
kept recordings then has their old Voiceprint removed and needs to enroll again. If a
rebuild fails, the old Voiceprint stays (marked incompatible) and the failure is reported.
This version has no way to receive that authorization yet, so incompatible Voiceprints
simply stay incompatible.

## Security

- The App's API is reachable only on Home Assistant's internal network; it publishes no
  port on the host.
- The App creates a random API secret on first start, keeps it in its private storage,
  and hands it to BehavesWell Core through Home Assistant discovery. Every request must present it.
- To rotate the secret, call the `hassio.app_stdin` action with `input: "rotate-secret"`
  for this App. The old secret stops working immediately and BehavesWell Core receives the new one
  through discovery.
- The App asks for no Home Assistant or Supervisor API permissions beyond its own
  information and discovery, no host network, and no privileged access. It maps only the
  **share** folder (for the Voice Identity folder) and does not map the Home Assistant
  configuration folder.

Outside the Supervisor (for development) discovery is skipped; BehavesWell Core must then be given the
host, port and secret manually.

## Privacy (local only, DL-120)

All voice processing happens on this Home Assistant host. Recordings, Voiceprints and
embeddings are stored only in the Voice Identity folder of your BehavesWell Core Connected Storage, are
handled only by the App, and are never sent to BehavesWell Core or anywhere else. The
App contacts the internet only to download its pinned model file from Hugging Face; it
never uploads anything. Logs never contain the API secret, audio, embeddings, or person
identifiers in file paths.

Home Assistant App backups contain the App's private data folder (its secret and state, not
the model, and not Voiceprints). Voiceprints and kept recordings are backed up only by your
own backup of the connected storage. Deleting a Voiceprint removes it from active storage
immediately; copies already in your storage backups are removed only by your own backup
rotation.

## Model licence and attribution

The App uses the speaker-embedding model `voxceleb_ECAPA512_LM.onnx` from the
[WeSpeaker](https://github.com/wenet-e2e/wespeaker) project
([`Wespeaker/wespeaker-ecapa-tdnn512-LM`](https://huggingface.co/Wespeaker/wespeaker-ecapa-tdnn512-LM),
revision `a2f3dcb1c8702caccc7a55ceb57f5e8d1842112b`), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is used unmodified and is
downloaded at runtime, not shipped with the App. Details are in `MODEL_LICENSE.md`.

## Status reasons

When BehavesWell Core shows the App as unavailable, the reason is one of:

| Reason | Meaning |
| --- | --- |
| `model_downloading` | The model is being downloaded. |
| `model_download_failed` | The download failed; the App retries periodically. |
| `model_digest_mismatch` | The model file does not match the pinned digest; it is not used. |
| `model_missing` | No model file is present. |
| `encoder_load_failed` | The verified model could not be loaded. |
| `encoder_contract_mismatch` | The model does not fit the governed feature contract (reported as incompatible). |
| `storage_unavailable` | The App's private storage cannot be used. |
| `external_storage_not_provisioned` | Voice Identity is not set up: it is off in BehavesWell Core, or its folder does not exist yet on the selected storage. |
| `external_storage_ambiguous` | Two different storage locations both claim to be the selected storage (for example, a copied BehavesWell Core folder); the App uses neither. |
| `external_storage_unavailable` | The selected storage cannot be found or used (disconnected, not writable, or not mounted). The App never uses other storage instead. |
| `starting` | The App is still starting. |

A deletion that fails reports one of: `storage_unavailable`, `external_storage_*` (the Voice
Identity folder is missing or unusable), `storage_error`, `delete_incomplete` (something
remained after deletion), or `biometric_location_unsafe` (a storage location was a link or
pointed elsewhere, so the App refused to delete through it).
