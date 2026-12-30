# BehavesWell Core in Home Assistant: install, set up, use, and remove

> **Document status: Operational — household administrator documentation.**
> Describes the shipped BehavesWell Core integration (Home Assistant Edition, domain `htbw`; formerly
> HTBW Core) and the BehavesWell Voice Evidence App (formerly HTBW Voice Evidence). Creates no architecture
> authority; where it differs from canon, [../governance/authority-order.md](../governance/authority-order.md)
> decides. Distribution and quality tracking:
> [../governance/home-assistant-quality.md](../governance/home-assistant-quality.md).

This guide is for the person who administers Home Assistant for a household.

> **Development status.** BehavesWell Core has not entered public preview. The builds described in this guide are
> for controlled development and acceptance testing in the HTBW Reference Home only. Do not install
> BehavesWell Core in a production Home Assistant environment yet.

## What BehavesWell Core is

Homes That Behave Well (HTBW) is a framework for a home that is calm, predictable, and able to explain
itself. Its software product is **BehavesWell Core, Home Assistant Edition** — the governed
implementation of the six-stage BehavesWell Framework that extends Home Assistant. It was formerly
presented as *HTBW Core*. In Home Assistant it ships as two separate components:

| Component | What it does | How you install it |
|---|---|---|
| **BehavesWell Core** (the Home Assistant integration, domain `htbw`; formerly shown as **HTBW Core**) | Holds your home's BehavesWell Core configuration and its **Rooms**. Each Room records which Home Assistant entities and devices act as its voice input, spoken response output, interface, and physical remote. | **Home Assistant Marketplace** |
| **BehavesWell Voice Evidence App** (formerly **HTBW Voice Evidence**) | Optional. An independent, local voice-evidence runtime that will create and compare Voiceprints; it never decides who is speaking. Versions 0.1.0 and 0.1.1 (name change only) are a foundation: it installs, secures itself, connects to the Integration, and verifies its speaker model. Enrollment and voice comparison are not available yet. | **Settings > Apps**, as an app repository |

The Integration works without the App. The two are versioned and updated independently. Installing
one never installs the other.

## Prerequisites

- **Home Assistant 2026.11.0 or newer.** BehavesWell Core uses configuration-form features introduced in
  2026.11 and does not load on earlier versions.
- For the App only: a Home Assistant installation with the Supervisor (Home Assistant OS or
  Supervised), on an **amd64** or **aarch64** system, and internet access once to download the pinned
  speaker model (about 25 MB).
- At least one Home Assistant **Area** for each Room you want to configure.
- **Optional, for External Storage:** if you plan to connect network storage for BehavesWell Core to use (no
  current BehavesWell Core capability requires this yet), compatible storage already attached to Home Assistant
  will be selectable from a dropdown during setup. The first time you select it, Home Assistant may
  require a one-time security permission before BehavesWell Core can use it — this can mean editing
  `configuration.yaml` and restarting Home Assistant once. BehavesWell Core walks you through this step by step
  (see [Authorizing External Storage for HTBW](#authorizing-external-storage-for-htbw)); no prior
  experience with Home Assistant's configuration files is required.

## Install the Integration

**Developer/Reference Home testing only. BehavesWell Core has not entered public preview. Do not install this
release in a production Home Assistant environment.**

BehavesWell Core is not in the Marketplace catalog yet, so add the repository from its link:

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Homes-That-Behave-Well-LLC&repository=homes_that_behave_well&category=integration)
<!-- ha-marketplace:exclude-end -->

1. Open the link above. Home Assistant offers to add the repository to the Marketplace as a custom
   repository of category **Integration**. Accept.
2. Select **Download** to install **BehavesWell Core**. (Installations made before the rename show the
   same integration; only its displayed name changed, from HTBW Core. Nothing needs to be reinstalled.)
3. Continue with [Set up BehavesWell Core](#set-up-behaveswell-core). No restart is needed for the first install.

Do not install BehavesWell Core through the HACS custom integration on Home Assistant 2026.10 or earlier: this
version needs 2026.11.0.

## Install the Voice Evidence App (optional)

**Developer/Reference Home testing only. BehavesWell Core has not entered public preview. Do not install this
release in a production Home Assistant environment.**

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and show the add app repository dialog with this repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FHomes-That-Behave-Well-LLC%2Fhomes_that_behave_well)
<!-- ha-marketplace:exclude-end -->

1. Go to **Settings** > **Apps** > **Install app**, open the top-right menu, select
   **Repositories**, and add `https://github.com/Homes-That-Behave-Well-LLC/homes_that_behave_well`.
2. Install **BehavesWell Voice Evidence** and start it. (An existing installation shows its new name after the 0.1.1 update; nothing needs to be reinstalled.)
3. Home Assistant discovers the App for BehavesWell Core. Confirm it under **Settings** > **Devices & services**.

The App is built on your device the first time, which can take several minutes. It is marked
**experimental**. See the App's own **Documentation** tab for its security and privacy details.

## Set up BehavesWell Core

### The BehavesWell Core entry

Add the **BehavesWell Core** integration under **Settings** > **Devices & services** > **Add integration**,
or confirm the discovered App. Either way creates the single BehavesWell Core entry. A second household
entry cannot be created.

| Setup field | Meaning |
|---|---|
| **Retain Enrollment Recordings** | Required. **Retain** keeps the ten recordings captured when someone enrolls their voice, so a future speaker-model update may rebuild their Voiceprint automatically (never guaranteed). **Delete** removes them once the Voiceprint is created; a future incompatible model then needs that person to enroll again. This setting never deletes a working Voiceprint. |

You can change **Retain Enrollment Recordings** later with **Configure** > **Voice Evidence** on the BehavesWell Core entry. BehavesWell Core
copies the value into the App; changes made on the App's own Configuration tab are overwritten.

### External Storage (optional)

BehavesWell Core capabilities that need durable storage of their own use a single, optional **External Storage**
connection, rather than each asking you to connect storage separately. Today that is Voice Identity
(below).

1. Connect your network storage through Home Assistant itself first, as a **Share-usage** storage
   connection (**Settings** > **System** > **Storage**, or your current Home Assistant version's
   equivalent). BehavesWell Core never asks for a NAS hostname, address, username, password, or mount options —
   that configuration belongs to Home Assistant alone.
2. Open **Configure** on the BehavesWell Core entry and choose **Connected Storage** (the first section,
   because extensions depend on it). **Storage location** offers a dropdown of storage Home Assistant
   already shows as attached; pick yours, or type a path (for example `/share/htbw-storage`) if yours
   is not listed.
3. Select **Submit**. Your choice is always saved, even if Home Assistant has not yet given BehavesWell Core
   permission to use it — you will never need to select it again. If a one-time permission step is
   needed, **Settings** > **System** > **Repairs** will explain it in plain language; see
   [Authorizing External Storage for HTBW](#authorizing-external-storage-for-htbw) below.
4. Leave the field blank if you have not connected External Storage yet, or do not want BehavesWell Core
   capabilities that use it. Nothing is required until a capability that needs it is enabled.

**Locked while an extension depends on it.** While an extension that keeps files there is on (today,
Voice Identity), **Connected Storage** shows **Storage location locked**: the current location, each
extension that must be turned off first and its state, and a link to that extension's own section.
Nothing is turned off automatically. Once every such extension has finished turning off, the location
can be changed or cleared; clearing it stops BehavesWell Core using External Storage and deletes nothing there.

You never create BehavesWell Core's own folder by hand: BehavesWell Core creates it, and each capability's own structure
inside it, only once that capability actually needs it. **Media-usage** storage (for example the
folder behind Asset Intelligence's own Asset Documents) is a different Home Assistant storage
relationship and is never an acceptable substitute — BehavesWell Core refuses a Media-usage path rather than
silently mixing its content with Media.

### Voice Identity (optional)

Voice Identity lets household members enroll their voice. Turn it on with **Configure** > **Voice
Evidence** on the BehavesWell Core entry, using the **Enable Core access (Voice Identity)** switch. The section
shows separately whether the App is installed, available, enabled for Core and ready for use; the switch
is offered only while the App is installed and available. It lets BehavesWell Core use the App; it does
not install or start the App and gives no one access by itself.

- **External Storage must be set up and healthy first.** Turning Voice Identity on creates BehavesWell Core's Voice
  Identity folder inside its External Storage folder; nothing is created before that. Select the
  storage first in **Configure** > **Connected Storage**, then return to **Configure** > **Voice
  Evidence** to turn on Voice Identity. The Voice Evidence section shows the storage location and its
  health but never changes them.
- **Voiceprints are stored only in that folder**, by the BehavesWell Voice Evidence App, never in the
  App's own storage and never by the Integration. BehavesWell Core tells the App which storage you selected,
  using an identifier rather than a folder path, and the App uses no other storage. BehavesWell Core folders
  left on other storage, for example from an earlier selection, are ignored and never deleted
  automatically.
- **While Voice Identity is on, External Storage cannot be changed or cleared**, so Voiceprints are
  never silently moved. To change storage:
  1. In **Configure** > **Voice Evidence** (or from the link in the locked **Connected Storage**
     section), turn off Voice Identity. The App deletes all its biometric evidence.
  2. Wait for that to complete. Storage stays as it is.
  3. Change External Storage in **Configure** > **Connected Storage**.
  4. Turn Voice Identity back on.
- **Turning it on does not enroll anyone.** Enrollment also needs the App to be installed and ready,
  each person's own consent, and no existing Voiceprint for that person. If the App is missing,
  **Settings** > **System** > **Repairs** offers a link to install it.
- **Turning it off permanently deletes all biometric evidence the App holds.** That is every
  Voiceprint and every kept or in-progress enrollment recording, including any the App cannot read or
  match to a person, and leftovers from earlier App versions in its private storage. After you
  confirm, the App deletes them and checks that none remain, and BehavesWell Core checks the App's answer. Only
  then does BehavesWell Core remove the Voice Identity folder. BehavesWell Core never deletes those files itself. The App's
  speaker model and settings are kept.
  - The App must be running (it does not need to be fully ready). If it cannot be reached, cannot
    delete everything, or other files remain in the folder, Voice Identity stays on, the folder is
    kept, and **Settings** > **System** > **Repairs** explains why. Nothing is reported as deleted
    that was not.
  - Turning it back on starts with an empty folder. Everyone must consent and enroll again, and nothing
    is restored from earlier backups. Copies already in your own backups of that storage are removed
    only by your backup rotation.

**Voice enrollment is not available yet.** The per-person consent record that enrollment requires
is not built yet (Issue #225), so BehavesWell Core treats consent as not given and keeps Enroll Voice unavailable
for everyone.

### Authorizing External Storage for HTBW

Home Assistant requires a one-time security permission before **any** integration — including BehavesWell Core —
may read or write a storage location you select, even though Home Assistant itself already shows that
storage as attached. This is normal, expected, and not a sign that anything is wrong. You will only
ever need to do this once per storage location, and BehavesWell Core remembers your selection throughout —
nothing needs to be chosen again.

If this step is needed, **Settings** > **System** > **Repairs** shows a notice titled **"One more
step: allow HTBW to use your selected storage,"** naming the exact path you selected (for example
`/share/Share`). Follow these steps:

**1. Open an editor for `configuration.yaml`.**

If you have not edited Home Assistant's configuration file before, install the **File editor** app
first: go to **Settings** > **Apps** > **File editor**, select **Install**, then **Start**, then
**Open Web UI**. This gives you a simple, web-based editor with automatic YAML error-checking built
in — no separate software to install.

In the File editor, open `configuration.yaml` from the file list on the left.

**2. Add the permission, matching your current file.**

Look for a line that starts with `homeassistant:` in your file, then follow whichever case matches:

- **Case 1 — you have no `homeassistant:` line at all.** Add this to the end of the file, exactly as
  shown (the path must be indented with spaces, not tabs):

  ```yaml
  homeassistant:
    allowlist_external_dirs:
      - "/share/Share"
  ```

- **Case 2 — you already have a `homeassistant:` line, but no `allowlist_external_dirs` beneath it.**
  Do **not** add a second `homeassistant:` line. Instead, add `allowlist_external_dirs` as a new entry
  underneath your existing one, matching its indentation:

  ```yaml
  homeassistant:
    name: Home                      # <- your existing settings stay as they are
    allowlist_external_dirs:
      - "/share/Share"
  ```

- **Case 3 — you already have `allowlist_external_dirs` with one or more paths listed.** Add your new
  path as another list entry underneath the existing ones. Do not remove or replace what is already
  there:

  ```yaml
  homeassistant:
    allowlist_external_dirs:
      - "/tmp/existing-path"        # <- your existing entries stay as they are
      - "/share/Share"
  ```

Replace `/share/Share` in every example with the exact path shown in your own Repairs notice.

**3. Check your configuration before restarting.**

Go to **Settings** > **Tools** > **YAML**, and in the **Check and restart** section, select **Check
configuration**. If it reports a problem, undo your change and try again carefully — comparing against
the examples above — rather than restarting with a configuration Home Assistant has flagged as
invalid.

**4. Restart Home Assistant.**

Go to **Settings** > **System**, select the power icon in the top-right corner, then select **Restart
Home Assistant**, then **Restart**. (Restarting itself also checks your configuration first and will
refuse to restart, with an on-screen notice, if something is still wrong — so this step is safe even
if you skipped step 3.)

**After the restart:** BehavesWell Core automatically recognizes that the storage is now authorized. You do not
need to open BehavesWell Core's settings or select the storage again, and the Repairs notice clears on its own.


### Rooms

Select **Add Room** on the BehavesWell Core entry.

| Field | Meaning |
|---|---|
| **Room (Area)** | Required. The Home Assistant Area this BehavesWell Core Room represents. Each Area can be added once. |
| **Voice input** | Optional. Entities that hear spoken requests in this Room, such as an Assist satellite. |
| **Spoken response output** | Optional. Media players that speak responses in this Room. |

To change a Room, select **Reconfigure** on it. The form has four sections — **Voice input**,
**Spoken response output**, **Interface**, and **Physical remote** — each with **Entities** and/or
**Devices** selectors. Multiple selections are independent assignments, never a priority or fallback
order. Clearing a field removes those assignments.

#### Places in the BehavesWell Core app

You can also manage Rooms from **BehavesWell Core** in the Home Assistant sidebar. Open **Places**.

- **Places** shows every Home Assistant Area as a card, grouped by its Home Assistant Floor in the order
  you set in Home Assistant. Areas with no Floor are grouped under **Unassigned**. A card shows the
  Area's own picture when it has one. If the Place has not been set up yet, the card says **No
  BehavesWell Setup Yet**. Otherwise it shows **Vocabulary** and **Devices/Entities**: how many names you
  have saved, and how many different devices and entities you have assigned. These are counts of what you
  set up, not of everything Home Assistant has in the Area. A Place *is* the Area: BehavesWell Core keeps no list of
  Areas or Floors of its own, so renaming an Area or moving it to another Floor in Home Assistant shows
  up here with nothing to update.
- **Select a Place** to see its **Room interaction** and **Devices & Capabilities** under
  **Foundation**. An existing Room, such as one added with **Add Room**, appears as it is, with nothing
  to migrate.
- **Administrators** can select **Set up Room** or **Edit**. For each interaction function you can
  type **What do you call it?** (for example, "Speakers"). Each function has one selector per assigned
  entity or device, and an **Add another** selector for the next. Each list offers only items with the
  right capability, such as Assist satellites for voice input or media players for spoken response
  output, from that Area. **Show all** sits beside each **Add another** selector and widens only that
  selector to every Area. It still lists only items with the right capability, and it never changes what
  is already assigned. Home Assistant reports no capability for interface hardware, so every device is
  offered for **Interface**. Existing assignments are always kept, including ones from another Area.
  Saving an unchanged form changes nothing.
- **Devices & Capabilities**: select **Add vocabulary**, choose a **Capability**, type **What do you
  call this?** (for example, "Lamps" or "HVAC"), then choose the devices and entities and select
  **Save** at the bottom right of that card. Each card saves on its own: **Save** stays gray until the
  card has a complete change, and saving one card keeps your unsaved edits in the others. **Delete**
  (in red, beside Save) removes the whole entry at once. Each assigned item shows its Device and Area;
  its gray **X** clears it from the card and its drop-down arrow replaces it, and neither is kept until
  you select **Save**. The capability list, in alphabetical order, shows every capability Home Assistant
  offers anywhere; each item list starts with this Place's items, and its **Show all** adds the rest.
  Only items that Home Assistant reports with that capability are offered, never items matched by name.
  Lighting offers Home Assistant lights only. Device settings, such as a speaker's Loudness or a voice
  assistant's Mute, are never offered. To use a smart plug that powers a lamp, open the plug's entity
  settings in Home Assistant and set **Show as** to **Light**. It then appears as an **on/off only**
  light. In a group that mixes them, a level such as 50% dims the dimmable lights and turns the on/off ones
  on, and 0% turns everything off. Unavailable items are not offered for new choices. Items already
  assigned are kept and marked **unavailable** or **needs attention**. **Filter by Labels**
  (optional) narrows the list to items with any of the Labels you tick. Labels are managed in Home
  Assistant. The filter is not saved and never changes what is already assigned. An entry needs a name, a
  capability, and at least one item. An item from another Area, such as a hallway thermostat serving the
  Den, stays in its own Area in Home Assistant. If an item later disappears from Home Assistant, it stays
  assigned and is marked **missing**; if it is unavailable, it is marked **unavailable**. General Reasoning
  providers cannot be chosen yet.
- **Merge Places** (administrators) combines Areas on the same Floor into one **Merged Place**, such as
  a kitchen and dining room you treat as one room. Select **Merge Places**, then tick the Places. The
  first one you tick sets the Floor. Places on other Floors, Places without a Floor, and Places already
  merged cannot be ticked. Name the Merged Place and select **Create Merged Place**. Its card replaces
  the separate cards. Home Assistant's Areas are not changed. Set the Merged Place up like any Place:
  anything in one of its Areas is saved with that Area.
- **Unmerge Place** appears once a Merged Place exists. Tick the Merged Place to see its Places and what
  happens to its configuration. Everything saved with each Place stays with it. A name you gave a
  function is copied to each Place that has no name of its own. You choose where each remaining item
  goes: one Place, or every Place. Nothing changes until you confirm, and nothing changes if the unmerge
  cannot be completed.
- **If a Merged Place is deleted** from **Settings** > **Devices & services** > **BehavesWell Core**
  instead of being unmerged, BehavesWell keeps a recovery copy, and **Settings** > **System** >
  **Repairs** shows *Merged Place … was deleted*. Open it to see its Areas and what can be restored, then
  choose **Restore** (the same Merged Place, checked against the copy) or **Remove permanently** (after
  you tick a confirmation). Nothing happens until you choose, and ignoring the repair keeps the copy. A
  restore is refused, with the reason, if an Area was deleted, moved to another Floor, or is now in
  another Merged Place, or if another Merged Place took the name. Merged Places deleted before this
  protection was installed cannot be restored.
- **Add Place** (administrators) opens **Create area** without leaving Places: a name, an icon, a
  Floor (or none), Labels, a picture, and aliases. **Create** saves it as a Home Assistant Area, and it
  appears under its Floor. In the Labels field, **Add new label…** creates a Label in Home Assistant
  and selects it, keeping what you already entered.
- Each Place shows its Home Assistant picture, or else its Area icon; a Place with neither, and every
  Merged Place, shows the Places icon. The Area icon also appears beside the Place's name at the top of
  its page, and changes there as soon as you save it.
- The **pencil** beside a Place's name at the top of its page opens **Update area**, with its Area ID
  and current settings. **Save** changes only what you changed; the Area's Temperature and Humidity
  sources are kept. Your place in Room Setup, and any unsaved Room Setup changes, are kept. Cards in the
  list have no pencil, and Merged Places have none: rename them in Room Setup. If Home Assistant refuses
  a change, the reason is shown and nothing you entered is lost.
- **Other household members** can view each Place and its counts, but not the names, entities, or
  devices themselves, and they cannot make changes.

**Add Room** and **Reconfigure** on the integration page change the same Room data, so you can use
either; Reconfigure keeps the names and vocabulary it does not show. BehavesWell Core never deletes an Area or a
Room. A Merged Place also appears on the integration page: remove it with **Unmerge Place**, not by
deleting it there, because deleting it there skips the step that moves its own items to its Places. If an Area is deleted in Home Assistant, its Room is
kept, and Places lists it under **Rooms whose Area was removed**.

## What BehavesWell Core provides

- **Room interaction configuration**: the four interaction functions per Room, stored as native Home
  Assistant configuration subentries and read by BehavesWell Core's Foundation responsibility.
- **Repairs** for problems you can fix (see [Troubleshooting](#troubleshooting)).
- **Diagnostics** you can download from the BehavesWell Core entry. Room, entry, reference, and person
  identifiers are redacted; secrets and biometric material are never included.
- **Voice Evidence App status**, when the App is installed: whether it is available, unreachable,
  rejecting BehavesWell Core's credential, incompatible, or not ready, and whether your retention setting has
  reached it.
- **External Storage health**, when a path is configured: whether it is reachable and writable. No
  BehavesWell Core capability uses it yet (see "Known limitations").

BehavesWell Core creates **no entities, devices, actions, triggers, or conditions**, so there is nothing to put on a
dashboard or into an automation yet.

## How data is updated

- **Room assignments** change only when you add or reconfigure a Room. BehavesWell Core listens for entity and
  device registry changes and for entities appearing or disappearing, and re-checks the affected
  assignments immediately.
- **Voice Evidence App status** is checked when BehavesWell Core starts and then every **5 minutes**. Each check is
  limited to **10 seconds**, and Home Assistant never waits for the App during startup.
- **App connection details** arrive through Supervisor Discovery. When the App's address or secret
  changes, BehavesWell Core updates its stored connection automatically.

## Use cases

- **Declare how each room is spoken to and answered.** A household with an Assist satellite in the
  kitchen and a speaker in the den records exactly which device listens and which answers in each
  Room, instead of BehavesWell Core guessing from names or areas.
- **Notice when a configured device is gone.** If you replace the den speaker and the old entity is
  deleted, BehavesWell Core raises a Repair naming the Room and function, and does not quietly substitute another
  device.
- **Prepare for voice identity locally.** Installing the App sets up a local, authenticated
  voice-evidence runtime with your retention choice applied, ready for later enrollment features,
  with no cloud service involved.

## Supported devices

BehavesWell Core does not talk to devices directly. Any entity or device already in Home Assistant can be assigned:

- **Voice input**: any entity, or any device.
- **Spoken response output**: `media_player` entities, or any device.
- **Interface**: any device.
- **Physical remote**: `remote`, `event`, or `button` entities, or any device.

The App supports **amd64** and **aarch64** systems only.

## Known limitations

- BehavesWell Core creates no entities, actions, or automations yet; it is a configuration and governance
  foundation that later BehavesWell Core capabilities build on.
- **External Storage** is used only by Voice Identity today, which creates an empty folder there until
  enrollment exists.
- Nobody can enroll yet: the per-person consent record enrollment requires is not built, so consent
  is treated as not given. The App cannot identify voices yet (version 0.1.5).
- There is no per-person **Remove my Voiceprint** or consent-withdrawal control yet. They arrive with
  Person Setup (Issue #225), which uses the App's per-person deletion. That deletion only ever removes
  that person's Voiceprint and recordings.
- The App is built on your device; prebuilt images are not published yet.
- A stored assignment with a reference type the form cannot edit blocks that Room's reconfigure
  form with an explanation instead of silently dropping it.
- **Create area** and **Update area** are BehavesWell's own dialog, because Home Assistant offers no
  supported way for an integration's panel to open its own. It offers about 150 common icons rather
  than every icon (an Area's existing icon is always kept), pictures cannot be cropped or chosen from
  the media library, and Area deletion, related sensors, and new Floors stay on Home Assistant's
  **Floors & areas** page. A picture uploaded and then cancelled stays in Home Assistant's image store,
  as it does in Home Assistant's own dialog. The icon list offers common icons as suggestions; an Area
  already using any other Home Assistant icon keeps it, and Places shows it. Just after Home Assistant
  starts in your browser, an icon can briefly show a stand-in before Home Assistant's own icon appears.
- In **Devices & Capabilities**, each device or entity choice shows the entity's own Home Assistant icon.
  If you open BehavesWell directly (for example by reloading its page), Home Assistant may not have
  loaded its entity icons yet, so a simpler stand-in icon shows until you have visited another Home
  Assistant page that shows entity icons, such as the **Map**. Devices always show a general device
  icon.
- The Integration is not in the Marketplace catalog yet; add it from its link.
- There are no GitHub releases yet, so the Marketplace shows a commit instead of a version number,
  and it cannot hold the Integration back from an older Home Assistant.

## Troubleshooting

Problems you can fix appear under **Settings** > **System** > **Repairs**:

| Repair | What to do |
|---|---|
| **A configured BehavesWell Core reference no longer exists** | Reconfigure the named Room and choose a new entity or device, or clear the assignment. An entity that is merely unavailable does not raise this. |
| **A BehavesWell Core room could not be moved into the BehavesWell Core configuration** | After an upgrade from 0.1.x, two copies of a Room differ. Compare the earlier Room entry with the Room under the BehavesWell Core entry, keep the correct one, and delete the other. Nothing was deleted automatically. |
| **Voice evidence is unavailable: the App cannot be reached** | Raised only after three failed checks in a row. Check that the App is installed and running under **Settings** > **Apps**. |
| **… the App rejected BehavesWell Core's credential** | Restart the App; it provisions BehavesWell Core again through discovery. |
| **… the App version is incompatible** | Update the Integration and the App to versions that match. |
| **Voice Identity needs the BehavesWell Voice Evidence App** | Shown only while Voice Identity is on. Use **Learn more** to add the App's repository, then install and start the App. |
| **… the App is still starting** | Raised only if it persists. Restart the App and check its **Log** tab. |
| **… the voice model is not ready** | Raised only if it persists. The App downloads its pinned model once and never uses one that fails verification; check the host's internet access and the App's **Log** tab. |
| **… the voice encoder could not start** | Restart, update, or reinstall the App. |
| **… the App cannot use Voice Identity storage** | Shown only while Voice Identity is on. Check External Storage in BehavesWell Core and under **Settings** > **System** > **Storage**, then restart the App. `external_storage_unavailable` means the App cannot find or use the storage selected in BehavesWell Core; it never uses other storage instead. `external_storage_ambiguous` means two different storage locations both claim to be the selected storage, for example a copied BehavesWell Core folder. Remove the copy, then wait about a minute. |
| **… the App is not ready** | Open the App's **Log** tab. The reason is explained on the App's **Documentation** tab. |
| **The Retain Enrollment Recordings setting has not been applied by the Voice Evidence App** | The setting did not reach the App, or, after a change to **Delete**, the App could not confirm that every kept recording was deleted. Check that the App is running and read its **Log** tab. BehavesWell Core keeps retrying. |
| **Turning off Voice Identity did not complete** | Voice Identity is still on and its folder was kept. Make sure the App is installed and running and External Storage is connected, then turn off Voice Identity again. The reason code tells you which step failed: `connection_failed` or `timeout` (App not reachable), `storage_error` or `delete_incomplete` (the App could not delete everything), `external_storage_*` (the App cannot reach the folder), `unexpected_files_remain` (files that are not the App's are in the folder; BehavesWell Core never deletes them), `app_not_configured` (files remain but the App is not installed). |
| **One more step: allow HTBW to use your selected storage** | Expected, not an error. Shows the exact path you selected and the one-time permission step; see [Authorizing External Storage for HTBW](#authorizing-external-storage-for-htbw). Clears automatically after you restart with the permission added. |
| **External Storage is unavailable: this path is Media-usage, not Share-usage** | Open **Configure** > **Connected Storage** on the BehavesWell Core entry and set **Storage location** to your Share-usage connection instead; Media storage is never an acceptable substitute. |
| **External Storage is unavailable** | Check that the storage is connected and powered on under **Settings** > **System** > **Storage**. |
| **External Storage is read-only** | Check the storage's own permissions. |
| **External Storage write failed** | Check free space and connectivity on the storage. |
| **External Storage's BehavesWell Core folder could not be verified** | This can happen after restoring an old backup onto newer storage; open a bug report if it does not clear on its own. |

If BehavesWell Core fails to start with **"BehavesWell Core could not start because its stored Room configuration is
invalid"**, nothing has been changed or deleted. Restore a backup taken before the problem, or open a
bug report.

When you report a bug, attach the BehavesWell Core diagnostics file after reviewing it. Never attach recordings,
secrets, or unredacted household identifiers.

## Privacy and security

- Everything runs locally. The Integration uses no cloud service. The App downloads only its pinned,
  SHA-256-verified model file and uploads nothing.
- The App's API is reachable only on Home Assistant's internal network and requires a secret that the
  App generates and hands to BehavesWell Core through discovery.
- The Integration stores no Voiceprints, embeddings, or recordings. The App stores them only in the
  Voice Identity folder of your External Storage, never in its own data folder, so Home Assistant App
  backups do not contain them; your own backups of that storage do. The App's backups also leave out
  its re-downloadable model.

## Remove BehavesWell Core

**Integration**

1. Under **Settings** > **Devices & services**, open **BehavesWell Core** and delete the BehavesWell Core entry. This
   removes its Rooms, Merged Places, and their configuration, including the Merged Place recovery copies.
   Your entities, devices, and Areas are untouched. This is different from deleting one Merged Place.
   When you delete one Merged Place, BehavesWell keeps its recovery copy and offers to restore it in
   **Repairs**. When you remove the whole Integration, nothing is kept to restore.
2. In the Marketplace, open **BehavesWell Core** and select **Remove**. Restart Home Assistant when the
   Marketplace asks.

**App**

1. Under **Settings** > **Apps**, open **BehavesWell Voice Evidence** and select **Uninstall**.
2. Optionally remove the repository under **Settings** > **Apps** > **Install app** > menu >
   **Repositories**.
3. Uninstalling the App does not touch BehavesWell Core's Voice Identity folder in External Storage. Turn off
   Voice Identity on the BehavesWell Core entry first, while the App is still installed: the App then deletes
   all biometric evidence and BehavesWell Core removes the folder.
4. Home Assistant backups made by App version 0.1.1 or earlier contain its private data. That
   includes any test Voiceprints from that time. Delete those backups if you need that data gone.
