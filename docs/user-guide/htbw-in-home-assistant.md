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
| **BehavesWell Core** (the Home Assistant integration, domain `htbw`; formerly shown as **HTBW Core**) | Adds **BehavesWell Core** to the sidebar. There you set up your People, Places and Entire Home: what each thing is called, who may view or control it, and how sure the home must be of who is asking. | **Home Assistant Marketplace** |
| **BehavesWell Voice Evidence App** (formerly **HTBW Voice Evidence**) | Optional. Runs locally. It turns a person's ten recorded phrases into a Voiceprint and stores it. It never decides who is speaking. | **Settings > Apps**, as an app repository |

The Integration works without the App. The two are versioned and updated independently. Installing
one never installs the other.

## Prerequisites

- **Home Assistant 2026.11.0 or newer.** BehavesWell Core uses configuration-form features introduced in
  2026.11 and does not load on earlier versions.
- For the App only: a Home Assistant installation with the Supervisor (Home Assistant OS or
  Supervised), on an **amd64** or **aarch64** system, and internet access once to download the pinned
  speaker model (about 25 MB).
- At least one Home Assistant **Area** for each Place you want to set up.
- **For Voice Enrollment and the files of [asset](#assets) documents only:** network storage connected to Home
  Assistant, because Voiceprints and those files are kept there. BehavesWell Core calls it **Connected Storage** (some messages say External Storage). Nothing else
  in BehavesWell Core requires it. Compatible storage already attached to Home Assistant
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
| **Retain Enrollment Recordings** | Required. **Retain** keeps the ten recordings captured when someone enrolls their voice, and lets them finish an enrollment later, so a future speaker-model update may rebuild their Voiceprint automatically (never guaranteed). **Delete** removes them once the Voiceprint is created; a future incompatible model then needs that person to enroll again. This setting never deletes a working Voiceprint. |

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
4. Leave the field blank if you have not connected External Storage yet, or do not want Voice Identity.

BehavesWell Core also keeps a small record there of permissions that were removed, so that restoring an
older Home Assistant backup cannot bring them back. The record is deleted when you confirm a move to
another location.

**Locked while an extension depends on it.** While an extension that keeps files there is on (today,
Voice Identity), **Connected Storage** shows **Storage location locked**: the current location, each
extension that must be turned off first and its state, and a link to that extension's own section.
Nothing is turned off automatically. Once every such extension has finished turning off, the location
can be changed or cleared. Leaving a location deletes only the small record described above.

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

Once Voice Identity is on, each person enrolls from their own page. See [Voice Enrollment](#voice-enrollment).

### Authorizing External Storage for HTBW

Home Assistant requires a one-time security permission before **any** integration — including BehavesWell Core —
may read or write a storage location you select, even though Home Assistant itself already shows that
storage as attached. This is normal, expected, and not a sign that anything is wrong. You will only
ever need to do this once per storage location, and BehavesWell Core remembers your selection throughout —
nothing needs to be chosen again.

If this step is needed, **Settings** > **System** > **Repairs** shows a notice titled **"One more
step: allow BehavesWell Core to use your selected storage,"** naming the exact path you selected (for example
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


## Use BehavesWell Core

Open **BehavesWell Core** in the Home Assistant sidebar. Everything about your home is set up here, not on
the integration's page.

| Page | What it is for |
|---|---|
| **Framework** | Opens first. Explains the layers that BehavesWell is organized by. |
| **People** | Everyone Home Assistant knows as a Person, and Guest. |
| **Places** | Your Home Assistant Areas. |
| **Assets** | What matters in your home: what each thing is, where it belongs and who looks after it. |
| **Entire Home** | What belongs to the home rather than to one Person or Place. |
| **Review & Readiness** | Arrives in a later update. |
| **Help/About** | Version and help. |

People, Places, Assets and Entire Home each have two tabs. **Overview** shows what is set up and its current
details: its category, what you call it, the device or entity, and its current value. **Setup** is where you
change it. Both are arranged by the layers of the Framework, in the same order, and each layer opens and closes
with its **+** or **−**.

The **Assist** icon at the end of the top bar opens Home Assistant's own Assist, with the assistant you last used on that
screen, or your preferred one. To have BehavesWell Core answer there, see [Ask BehavesWell in Assist](#ask-behaveswell-in-assist).

**Who can see and change what**

- If your role does not allow something, it is not available to you.
- Administrators set up Entire Home and Places. People set up their own page, and a caretaker sets up the
  page of someone they look after. While a person has a caretaker, the caretaker or an administrator changes
  that page for them. Only an administrator changes a role or **Minor**.
- On an Overview, **To view** decides who sees details (see
  [Confirm who is asking](#confirm-who-is-asking)). What belongs to one Person is shown in detail only to
  that Person and their caretaker, not to other administrators.

**A good order to start in:** review your capabilities and roles in Entire Home, then set up Places, then
People.

### Entire Home

**Overview** shows the home's shared devices and services, today's energy, water and gas use, the AI source
and the Room Postures. The page's title includes your home's name from Home Assistant (**Settings** > **System** >
**General**), unless it is still "Home". **Setup** (administrators) has these cards:

- **Shared devices and services**: name what belongs to everyone, such as the weather, a shared calendar, a
  shopping list or the home's mailbox. It works like **Devices & Capabilities** in [Places](#places).
- **Energy, water and gas**: the meters you chose for Home Assistant's Energy dashboard. BehavesWell only
  reads them. Add or change meters in Home Assistant. If the card says Energy isn't turned on, add `energy:` to
  Home Assistant's `configuration.yaml` and restart it.
- **AI source**: the AI service that answers general questions for everyone. BehavesWell Core creates a
  conversation agent in that service for each person whose role allows it, and for Guest.
  - **Let it search the web** is for current events and more about a news story. It starts off, and is offered only for
    OpenAI and Anthropic. The AI service does the searching and may charge extra for it. Each person has a box of their own,
    which starts on for adults and off for minors and Guest.
  - While web search is on for someone, their agent uses the AI model that was recommended when it was last saved. To move
    to a newer one after a Home Assistant update, turn web search off, save, and turn it on again.
- **Assist**: which of your other assistants receives a request BehavesWell doesn't recognize, or no one. See
  [Ask BehavesWell in Assist](#ask-behaveswell-in-assist).
- **Voice recognition**: shown when the App is installed. The speech-to-text service that turns speech into words while
  BehavesWell compares the voice. See [Recognize voices](#recognize-voices).
- **Roles**: the home starts with **Household** and **Guest**. Rename them or add your own, and tick which
  roles can be chosen as a caretaker. Anyone without another role uses the Guest role.
- **Capability settings and permissions**: see below.
- **Confirm who is asking**: see below.
- **Room Postures**: the postures a Place can be in, such as Awake or Night. A posture does not make
  anything happen by itself yet.
- **Asset types**: what an asset can be, such as Artwork or Appliance. Rename them, add your own or remove those you don't use. A
  new name shows on every asset of that type. A type can't be removed while an asset has it, and **Something else** always stays.
- **Asset status**: how many minutes a reading must be outside before it counts, how long it must be good before red can end, and
  for each reading how much it affects assets and for how many hours they can take it at a limit. Every asset follows these
  unless its own Setup says otherwise.
- **Labels for new assets**: the Home Assistant labels every new asset starts with. See [Assets](#assets).

#### Capability settings and permissions

There is one card for each capability that the integrations installed in Home Assistant provide. Select **Show
capabilities** to open the list; it opens by itself when something is new. Select the capability's name to read
what each setting means.

| Setting | Meaning |
|---|---|
| **Belongs to** | Where it can be set up: **Entire Home**, **Place** or **Person**. **Ignore** means the integration is installed but you do not want BehavesWell to use it. |
| **Learned behavior** | Shown for **Media** and **Lighting**. While it is on, a volume you keep becomes the room's **Resume volume** after the time you choose, from 1 to 60 minutes, and a level or color you keep becomes that light's own. It starts on, at 2 minutes. |
| **Confirm who is asking** | Ask how sure BehavesWell must be of who is asking, for viewing, controlling or both. When it is off, the role's permission is enough. |
| **Can view** / **Can control** | The roles allowed to do each. A role that can control can always view. A capability with no role chosen cannot be used. |

A capability from a newly added integration is marked **New** until you choose where it belongs. BehavesWell
suggests a place for each one, and you can accept every suggestion at once. The color of a card's heading
shows whether it is new (green), in use (blue) or ignored (gray). Only capabilities that belong to a page can
be set up on that page.

**Moving a capability that is already set up.** If you change **Belongs to** while someone or somewhere has the
capability set up, BehavesWell names where and asks first. **Remove and change** removes those entries and their
**Confirm who is asking** levels, then makes the change. You then add it where it now belongs; nothing is moved or
shared by itself, and nothing is deleted from Home Assistant. **Cancel** changes nothing. **Ignore** keeps what is
set up in case you change your mind; Setup shows it as *Not used*, with **Delete**.

#### Confirm who is asking

Where a capability confirms who is asking, each thing you set up with it gets its own choice, separately for
viewing and controlling: **None**, **Low**, **Moderate**, **High** or **Very High**, with an optional **2nd
approval**. The choice appears under **Operational Trust** on the Setup page where you set the thing up.

- **None** means anyone whose role allows it can see or hear it.
- **Signed in to the app, or with a PIN on a shared tablet or kiosk,** it is certain who is asking. That is enough for
  every level.
- **On a voice assistant** BehavesWell goes by the devices people allowed under **Device Trackers** and by their
  [voice](#recognize-voices). Devices alone, or a voice alone, reach **Moderate** at most. **High** and **Very High** take
  both: see [how sure it is](#recognize-voices). Something with a 2nd approval can't be asked by voice yet. When nobody is recognized, the request counts as Guest, who is never given something that confirms who
  is asking.

On your own page in **People**, or that of someone you are the caretaker of, **Setup** shows this for you: the most a voice
assistant can reach with what you have set up now, what would raise it, and what each level takes, with your own devices by
name. A choice that is higher than your voice requests can reach says so. You can still choose it: it then opens only when
you are signed in or use your PIN. Administrators don't see this on other people's pages, because it shows which devices
they allowed.

### Activity & Evidence

Each Overview has an **Activity & Evidence** column when there is something for you to see: what was changed, when
and by whom, newest first. It comes from BehavesWell's own records, so changes made before this column existed are
there too. Nothing is added to Home Assistant's Activity page, which everybody can read.

**Select an entry for its details:** what started it, who did it, and what was different before and after. Each time
somebody chooses **Save** is one entry, with only what changed. The latest 200 are kept for each person, each Place and
Entire Home.

**Music you ask for** is listed too: who started, stopped, paused, resumed or moved it, and in which room. Questions,
volumes and the next song aren't. The details say where the request came
from, such as which voice assistant, a browser or the Home Assistant app, and how the home knew who asked. A request from a
widget or a watch may not say. These entries are kept for 10 days. Where a
page has both, **Requests** and **Setup and settings** show one kind at a time.

- **Who:** somebody signed in as themselves is named, on any phone, tablet or computer. A shared account, such as a
  kiosk's, isn't linked to a person in Home Assistant, so the entry says "someone using" that account.
- **Where:** whether it was a web browser or the Home Assistant app, when Home Assistant knows. No addresses are kept.

| Page | What it lists | Who sees it |
|---|---|---|
| A person | Voice consent, connected services, trackers, caretakers, music they asked for, how sure to be who is asking, Role and Minor, and Personal Concierge (that a Persona changed, never its words) | That person and their caretaker |
| Entire Home | Permissions, Confirm who is asking, where a capability belongs, roles, Room Postures, the home's vocabulary and AI source | Administrators |
| A Place | Room Posture changes; for administrators also its vocabulary, interaction devices, environment readings, merging, and how sure to be who is asking | Anyone who may view its Room Posture |
| A Place's music | What was started, stopped or moved there by asking BehavesWell, and when music was asked to follow or stay, and followed | Anyone who may see its music. Guests and shared screens don't see who asked |
| An asset | What was changed about it. Changes of its labels aren't listed | Anyone who can change assets |
| Guest | Requests from a guest or anybody the home didn't identify, with why it didn't know, and how many there were; what was chosen for Guest | Administrators |

In a Place, only you see your own name on a Room Posture change. Others see that somebody else made it, because a
name would tell where you were.

### Places

- **Places** shows every Home Assistant Area as a card, grouped by its Home Assistant Floor in the order
  you set in Home Assistant. Areas with no Floor are grouped under **Unassigned**. A card shows the
  Area's own picture when it has one. If the Place has not been set up yet, the card says **No
  BehavesWell Setup Yet**. Otherwise it shows **Vocabulary** and **Devices/Entities**: how many names you
  have saved, and how many different devices and entities you have assigned. These are counts of what you
  set up, not of everything Home Assistant has in the Area. A Place *is* the Area: BehavesWell Core keeps no list of
  Areas or Floors of its own, so renaming an Area or moving it to another Floor in Home Assistant shows
  up here with nothing to update.
- **Select a Place** to open its **Overview**: its status, its Room Posture if it uses them, its environment
  readings by the names you gave them, and what you have set up there with current values, such as a lamp's brightness. **Setup** is for
  administrators.
- **Room interaction** (in Setup) records what this Place listens with, answers through, shows things on and
  is controlled with. For each interaction function you can type **What do you call it?** (for example, "Speakers"). Each function has one selector per assigned
  entity or device, and an **Add another** selector for the next. Each list offers only items with the
  right capability, such as Assist satellites for voice input or media players for spoken response
  output, from that Area. **Show all** sits beside each **Add another** selector and widens only that
  selector to every Area. It still lists only items with the right capability, and it never changes what
  is already assigned. Home Assistant reports no capability for interface hardware, so every device is
  offered for **Interface**. Existing assignments are always kept, including ones from another Area.
  Saving an unchanged form changes nothing.
- **Spoken response output** and **Play Media** (in Setup, under **Room Interaction**) are where the room answers you, and where
  the music you ask for plays. They offer the same speakers: the ones in the room's vocabulary. For example, in a bedroom with
  a pair of speakers and a television's soundbar, add all of them to the vocabulary and choose the pair for both. Until you
  choose a speaker for **Play Media**, music plays on the **Spoken response output** speaker.
- **All speakers together** (in Setup, under either of them) uses every speaker in the room as one. It needs Music Assistant, and is offered only when Music Assistant says the room's speakers can play in sync.
  That depends on how each speaker streams music, not on its make: two speakers of the same make may not fit, and two of
  different makes may. If they can't, Setup says why, and you choose one.
  - If you hear an echo, choose one of the speakers instead; Setup reminds you of this. Some speakers, often ones of different
    makes, are never quite in step. For some, such as ones it plays to through AirPlay, Music Assistant has a setting that can
    help: **Audio synchronization delay correction**, in the speaker's own settings.
  - BehavesWell makes the speaker group in Music Assistant, names it after the room, and removes it when you choose one speaker
    again. Until the group is ready, one of the speakers is used.
  - On the **Overview**, each speaker then has its own **Resume volume**, so you can make them sound equally loud.
  - A speaker you add to the room later isn't included until you choose **All speakers together** again.
- **Volume**, as **Resume**, **Duck** and **Announce**, is on the **Overview**, under **Spoken response output**, once a speaker is chosen. Anyone whose role can control
  that speaker can change them, and each change applies at once. All are from 0 to 100.
  - **Resume**: the volume the **Play Media** speaker starts at when you [ask for it](#music) in this room. Set it, or let BehavesWell
    learn it: a volume somebody sets while music plays is remembered once it has stayed for the learning time. Until there
    is one, the speaker keeps the volume it has. Music started any other way, such as from a phone, isn't changed.
  - **Duck**: how far every speaker in this room's vocabulary that is playing drops, while you speak to a voice assistant here
    and while it answers. It starts at 50, so music at 40 drops to 20, and returns afterwards. A television is lowered too if
    its speaker is in the vocabulary and Home Assistant shows it as playing.
  - **Announce**: how loud spoken answers are on the speaker. It starts at 40.
- **Light levels** are on the **Overview** too, for each light in the vocabulary that can dim: the **Resume level**, and for a
  colored light the **Resume color**, that it comes back to when you ask BehavesWell to turn it on. Anyone whose role can control
  **Lighting** can change them, and they save at once. BehavesWell can also [learn them](#lights-shades-and-other-devices).
  Changing one doesn't change the light itself.
  - A **Merged Place** has three volumes of its own. They start as the average of its rooms', and end when you unmerge. Each
    room keeps its own.
- **Devices & Capabilities**: select **Add vocabulary**, choose a **Capability**, type **What do you
  call this?** (for example, "Lamps" or "HVAC"), then choose the devices and entities and select
  **Save** at the bottom right of that card. Each card saves on its own: **Save** stays gray until the
  card has a complete change, and saving one card keeps your unsaved edits in the others. **Delete**
  (in red, beside Save) removes the whole entry at once. Each assigned item shows its Device and Area;
  its gray **X** clears it from the card and its drop-down arrow replaces it, and neither is kept until
  you select **Save**. **One or several:** type the name either way; *shade* and *shades* both work. **Also
  called** (optional) holds other names for the same thing, up to ten with commas between them, such as *blinds, curtains*.
  One name can mean only one thing in a Place. The capability list, in alphabetical order, shows the capabilities that belong to
  Place in Entire Home > Setup; each item list starts with this Place's items, and its **Show all** adds the rest.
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
  assigned and is marked **missing**; if it is unavailable, it is marked **unavailable**. General
  questions to AI follow the Person, so AI is not chosen here.
- **Room Environment** on the Overview also lists the Place's presence and motion sensors, and the **Device
  Detectors** in that Area, which notice watches and phones nearby (Home Assistant calls them Bluetooth proxies): *Working*, *Not connected* or *Turned off in Home Assistant*. The
  Area is the one on the detector's page under Home Assistant's Bluetooth integration, else the one on its own
  integration's page. Receivers that don't use Home Assistant's Bluetooth integration can't be listed.
  **Who is probably here** names you and anyone you are the caretaker of, with a level, the room each allowed
  device reports and which integration says so. If only a device seems to be here, it says where that person
  probably is instead. Anyone else is only "Somebody else may be here". It is a
  likelihood, not proof.
- **Room Environment** chooses the temperature and humidity sources for the Place. They are saved as the
  Area's own Home Assistant settings.
- **Room Posture**: each Place chooses in Setup whether it uses Room Postures. People whose role allows it
  can change the current posture on the Overview. It is kept through a restart, and the Areas of a Merged
  Place always share one.
- **Merge Places** (administrators) combines Areas on the same Floor into one **Merged Place**, such as
  a kitchen and dining room you treat as one room. Select **Merge Places**, then tick the Places. The
  first one you tick sets the Floor. Places on other Floors, Places without a Floor, and Places already
  merged cannot be ticked. Name the Merged Place and select **Create Merged Place**. Its card replaces
  the separate cards. Home Assistant's Areas are not changed. Set the Merged Place up like any Place:
  anything in one of its Areas is saved with that Area.
  - **Its speakers play as one.** With Music Assistant, BehavesWell makes a speaker group from each room's **Spoken response
    output** speaker, or all of them where a room uses its speakers together, and names it after the Merged Place. There is nothing to set up. Music playing in one of the rooms
    continues on all of them. If two rooms play different things, both carry on until you ask for music. The Overview says
    when a speaker can't play along.
  - When you unmerge, BehavesWell removes the group. Music that was playing before the merge goes on in its own room, and
    music started since stops. BehavesWell never changes a group you made yourself.
- **Unmerge Place** appears once a Merged Place exists. Tick the Merged Place to see its Places and what
  happens to its configuration. Everything saved with each Place stays with it. A name you gave a
  function is copied to each Place that has no name of its own. You choose where each remaining item
  goes: one Place, or every Place. Nothing changes until you confirm, and nothing changes if the unmerge
  cannot be completed.
- **If a Place or Merged Place goes missing** without being removed by you, for example because an older copy
  of the configuration was restored, BehavesWell keeps a recovery copy, and **Settings** > **System** >
  **Repairs** shows *Place … is missing* or *Merged Place … is missing*. Open it to see what can be restored,
  then choose **Restore** (checked against the copy) or **Remove permanently** (after
  you tick a confirmation). Nothing happens until you choose, and ignoring the repair keeps the copy. A
  restore of a Merged Place is refused, with the reason, if an Area was deleted, moved to another Floor, or is now in
  another Merged Place, or if another Merged Place took the name.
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
- **Other household members** can open each Place's Overview. They see what their role and **To view** allow,
  and cannot open Setup.

BehavesWell Core never deletes an Area. If an Area is deleted in Home Assistant, its Place's configuration is
kept, **Places** lists it under **Rooms whose Area was removed**, and **Repairs** offers what you can do.

### People

**People** lists every Home Assistant Person, and Guest. Names, pictures, device trackers and sign-ins stay
in Home Assistant. Administrators can add or edit a Person here, and it is saved in Home Assistant. Deleting
a Person is done only in Home Assistant.

**Overview** is that person's dashboard: whether they are home, their role, who they look after and who looks
after them, whether they are enrolled, the trackers they allowed (or which could be turned on), and their own devices and services with
current details, such as upcoming events. A mail count is whatever the mail integration reports, which may
not be every unread message.

**Where you probably are** is on the Overview once a tracker is allowed in Setup. Only that person and their
caretaker see it, and it changes by itself while the page is open. It shows a room, how likely that is, and why:

| What the home has | What it does |
|---|---|
| One watch or phone | At most Moderate: it may have been left behind, or be placed in the next room by mistake |
| Two devices that agree | Up to High |
| Devices in different rooms | Lowers it. The device set as more reliable decides the room; if none is, no room is picked |
| A device that keeps switching rooms, or a room whose presence sensor detects nobody | Lowers it |
| A sensor the home doesn't have, or a device that reports no room | Changes nothing |

It also says who it probably was if something happened in that room now. When more than one person may be there,
it doesn't pick one. People without an allowed tracker can't be counted. It is a likelihood, not proof. It also tells
whose voice request it is; see [Ask BehavesWell in Assist](#ask-behaveswell-in-assist). Where devices were is kept in memory for five minutes and never saved.
Presence sensors count when they are in the Place's vocabulary.
A Place's Overview shows its presence sensors and Device Detectors under **Room Environment**.

**Setup** has these cards:

- **Care and responsibility**: the person's **role**, whether they are a **minor**, and their
  **caretakers**. Only an administrator changes the role and minor. A minor never chooses their own
  caretaker. A caretaker needs a role that is eligible and cannot be a minor.
  Removing a caretaker changes nothing else, including a consent already given.
- **Devices and services** of their own, such as a mailbox, calendar or news source. These work anywhere in
  the home, not in one room.
- **Personal Concierge**: how the home's AI talks with this person. The text is sent to your AI provider with
  each question, and Home Assistant administrators can read it. **Preferred voice** can be chosen but is not
  used yet.
  - **Refer to me by name** starts off. Tick it and check **My preferred name**, which starts as the first word of the
    person's name. The home's AI then uses it now and then, when BehavesWell is sure enough who is asking. The name is sent
    to your AI provider with each question. Guest is never called by a name.
  - **Search the web for my questions** appears once the home allows web search. A minor on their own can't change it; an
    administrator or a caretaker can.
- **My Music**: appears once the home uses **Music & Audio**.
  - **My playlist**: choose one of Music Assistant's playlists, and "Play my playlist" plays it. The Overview shows your
    choice.
  - **Say what it's doing when I ask for music**: turn it off to hear only the music. While it is on, **Name the music** and
    **Name the room** decide how much is said.
  - **Don't start the music until the announcement has finished**: the music then starts a few seconds later, with nothing
    said over it.
  - **Use what I like when the home picks music for me** starts off, and only you see it, on your own page. With it, your favorite songs, your
    playlist's name and what you asked for in the last 10 days go to your AI provider when you ask the home to pick music,
    and with no other question.
  - **Follow Timing**: how long you must be in another room before [music that follows you](#music) comes along, from
    10 seconds to 5 minutes. There is one time for each level of how sure the home is that you're there: **High**,
    **Moderate** and **Low**. The Overview shows all three. Guest has no Follow Timing, because music can only follow someone the home knows.
- **Device Trackers**: the watches and phones that show where the person is. An administrator can select
  **Add or remove devices** to change which ones are on the Home Assistant Person. That list starts with
  trackers for personal devices, from Private BLE Device and the Home Assistant app, and says which integration
  each comes from; **Show all** lists every other one. See [Set up room tracking](room-tracking.md). For each, tick **Use this to
  help recognize me and explain what happened**, then say how reliably it shows where you are, from *Low: often
  left somewhere else* to *Very High: always worn or carried*. Keep Very High for something that is never lent or left
  behind: with a Very High voice match, it lets a voice request reach Very High. The box is available only for a tracker that
  reports which room it is in, for example through Bermuda BLE Trilateration; Home or Away is not enough. **What do you
  call it?** is the name you use to ask Assist where it is. Select **Save Device Trackers** when you are done; it is
  available once something has changed. Only
  the person or their caretaker can see and choose this. The box is used for **Where you probably are**,
  **Who is probably here** and knowing who asks a voice assistant; asking Assist where your own device is works without it.
  On a voice assistant, "Where is my phone?" is answered once the home is Moderately sure it's you. **Things with a
  tracker** in Entire Home doesn't change that: it is for things that are on no person, such as a bag or a pet's collar.
- **PIN for shared screens**: 4 to 8 digits that tell Assist who you are on a shared tablet. Only the person can set it,
  or their caretaker if they have one. An administrator can remove it but never sees it. See
  [Ask BehavesWell in Assist](#ask-behaveswell-in-assist).
- **Voice Identity**: see [Voice Enrollment](#voice-enrollment).
- **Remove BehavesWell Setup**: returns the person's BehavesWell setup to its starting state and deletes their
  voice data. The Home Assistant Person stays as it is. It cannot be undone.

**Guest** is how the home treats someone it has not identified. It uses the Guest role and has its own
Personal Concierge text. Guest is a setting, not a Home Assistant Person.

Once the home uses **Music & Audio**, an administrator also finds **Music** under Guest's **Setup**:

- **House playlist**: what "Play music" plays for a guest, and for anyone who hasn't chosen a playlist of their own.
- The same choices as on a person's **My Music** card about what is said. They count for guests and whenever the home isn't
  sure who is asking, which can happen to anyone with a short word such as "Resume".

### Assets

An asset is something in your home that matters, such as a piano, a painting or the furnace.

**Assets** lists them all. Type part of a name, or choose a floor, a place, an asset type or whether environment limits are set, to
narrow the list, or choose a status to see, for example, only what is red. Select a column's heading to sort by it, and again to
turn the order around. On a phone, use **Sort by**. An asset's name opens its **Overview**.

1. An administrator decides who may use them in **Entire Home** > **Setup** > **Capability settings and permissions** >
   **Assets**. **Can view** sees assets; **Can control** also adds, changes and removes them. Administrators always can on
   this page, but Assist and voice go by the role alone.
2. In **Assets**, select **Add Asset**, give it a name and choose its **Place**, or **Entire Home** for something
   that serves the whole home. Then fill in the rest on its **Setup** tab. Everything except the name can stay empty.
   - **From a photo:** on the same page, add photos or write what you know, then select **Research this**. Your home's AI
     source suggests a name, the type, the maker and more. Select **Use** or **Discard** for each one and change what isn't right.
     Choose the **Place** yourself, then select **Add and continue**. The photos are saved with the asset.
3. In **Places**, add it to the room's vocabulary under the category **Assets** and say what you call it. A word such as "Art"
   can stand for several. Only the assets that belong to that room are offered there; those of the whole home are offered in
   **Entire Home**.

- **Descriptions:** there are three. They are the same for every asset and don't follow your roles.
  - *Guest* is what the home tells anybody who may see assets.
  - *Owner* is for the Household role and anyone who can change assets. Left empty, they hear Guest's.
  - *Insurance* is shown only on the asset's page, to people who can change assets. It is never said aloud or in Assist.
  - **Picture:** if the asset has a picture under **Documents**, it's shown above the descriptions on its **Overview**. With several,
    the one with the newest date is shown, or the first by title when none has a date. People who can't change assets see it only if
    you share that document. JPG, PNG and WebP pictures work; HEIC pictures from an iPhone aren't shown.
- **Serial number:** shown only to people who can change assets.
- **Placement** says where it stands: its room under **Place**, where in the room, whether it's near a window, which way it
  faces, the light it gets, and whether it's kept in a case or cabinet and if that is sealed. Nothing is decided from these yet.
- **Environment limits** are the temperature, humidity, light and other readings it should be kept in. Give a low value, a
  high value or both. Choose **N/A** for a reading that doesn't matter for it, and leave empty what you don't know.
  - The **Overview** shows each on one line: a bar with a mark for the low and the high, a dot for the reading in its room now,
    and what that means. The dot is green within the range, yellow within a tenth of the range from a limit, and red outside.
    It's about this moment only. The reading comes from the sensor its room's vocabulary uses, so an asset of the entire home
    has none.
  - If a room's sensor uses another unit, such as ppb instead of µg/m³, the reading can't be compared. Choose the sensor's unit
    next to the limit in **Setup** and check that the numbers are right for it.
  - For something in a sealed case, the page reminds you that the air inside can differ from the room's.
  - **Danger and timing**, under each limit in **Setup**, is for an asset that needs more care than the rest: a value past which
    it turns red within minutes, how much the reading affects it, and how many hours it can take at a limit. What you leave
    empty follows **Entire Home** > **Setup** > **Asset status**.
- **Status** is the asset's own color, from how its room has been, not only how it is now:
  - **Green:** every limit has a reading and all are good.
  - **Yellow:** a reading has been outside its limits for a few minutes, or is good again and the asset is recovering.
  - **Red:** it has been outside for too long, went past a danger value, or water was detected in its room.
  - **Not known:** it has no limits, or a reading is missing. Choose **N/A** for a reading that its room doesn't measure.
  - **Strain** shows how far along it is. It builds while a reading is outside, faster the further out, and drains slowly
    afterwards. At 100 % the asset is red. The worst reading decides.
  - After water, it stays red until someone who can change assets has looked and selected **I've checked it**. Choose **N/A** for
    water if it doesn't matter for this asset.
  - Carbon dioxide, pressure and noise never turn it red.
  - The times BehavesWell starts with are a starting point, not a conservator's advice. Change them if you know better.
  - BehavesWell doesn't send a message yet. You can, with an automation on **At risk**; see **In Home Assistant** below.
- **Care profile** says what doing well means for this asset, what can harm it, and why. A piano and a shelf of books need
  different things.
  - In **Setup**, select **Suggest a care profile** to have your home's AI source propose it. It takes a minute or two. For each
    condition it gives a range, when it becomes dangerous, how long the asset can take it, the reason, and a source if it has
    one. It asks about every measure in **Environment limits**, and about water.
  - Measures that don't matter for this asset, and those it recommended nothing for, are marked **N/A** under
    **Environment limits** for you. Check them and select **Save** there. Limits you set yourself stay. If you use a range later,
    **N/A** is turned off.
  - If it says that something matters but gives no usable limit, the page names it, so you can set it yourself. Water is never
    marked **N/A** for you.
  - Select **Use** for a line you agree with. It fills in the card it belongs to, where you can change it. Then select **Save**
    there. Nothing else is kept.
  - If nothing in the asset's place measures something it recommends, you get **Keep under advisement** instead of **Use**. See
    **Under advisement** below.
  - Select **Challenge** for a line you doubt, and write why, such as what a conservator or tuner told you. The AI then
    proposes that line again.
  - You can also write all of it yourself: what doing well means on this card, and **Why it matters** under each limit.
  - The AI only proposes. BehavesWell watches the limits you saved, with the same rules as for every asset.
  - Once the asset moves or its details change, the page asks you to look again. Select **It still fits** if it does. What you
    approved stays in force until you change it.
  - It needs the same as **Research this** below.
- **Under advisement** keeps what research recommends measuring where nothing measures it yet, with the range, the reason and
  the source.
  - It isn't a limit, so it doesn't change the asset's status. The status card names what is recommended but not measured.
  - To act on it, add a sensor and its integration in Home Assistant, then add the sensor to that place's Vocabulary. The card
    then offers **Use these limits**. Check them and select **Save**.
  - Some things, such as vibration or soil moisture, can only be kept as advice for now.
  - **Recommended sensors** at the top of the **Assets** list shows this for the whole home: each measure, how many assets it would
    help and where, with the one that helps the most first. Select **Not for us** for a sensor you don't want. The advice stays with
    each asset. Only people who can change assets see this.
- **Care and maintenance** lists the care the asset needs regularly, such as an annual tuning, and each time it was done.
  - Write what is done, how often, when it's first due and who does it. Leave **Repeat every** empty for something done once.
  - The next date counts from the day it was last done, so late care moves it. If it was done before, record that time and leave
    the first date empty. Without either, the page says **No date yet**.
  - Select **Done today** when that's all there is to say. The next date follows by itself.
  - Use **Record care that was done** for another day, or to keep who did it, the condition found, the cost and notes.
    - For care that isn't in the list yet, choose **Something else** and write what was done. Fill in **Repeat every** and it's added
      as regular care too, so you don't set it up again. Leave that empty if it was done once.
    - Under **Papers from this visit**, choose its invoice, service report or other files and say what each one is. They're kept with
      the visit and listed under **Documents**. This needs your home's Connected Storage.
  - **Skip this time** moves to the next date and records that it was skipped, not that it was done.
  - It shows as due from two weeks before, or less when it repeats often. The Assets list shows and filters the next care.
  - **Suggest care duties** asks your home's AI source. Select **Use** to put one in the form, check it, then **Add care**.
  - Only people who can change assets can record care, and only they see who did it, the cost and notes.
- **Research this** asks your home's AI source for what is still empty: maker,
  something about the maker, model, year, materials, expected life, the Guest description and what it may be worth now. Add a
  photo, write what you know about it, or save its maker, model or materials first. A serial number often helps to find the year.
  - **Questions:** it may ask up to three, such as whether it's an original or where you got it. Answer what you can, then select
    **Research with my answers**. Your answers aren't kept, but a suggestion made from them is if you use and save it.
  - For a maker or artist it looks for who they were, when and where they worked and what they're known for.
  - When you tell it something new, it may suggest a change to what's already filled in. That shows **Use instead**, and nothing
    changes until you select it and save.
  - **Photos:** add up to four. A label or signature helps most. This is offered when your AI source can see pictures. The ones you
    choose are shown in the list, except HEIC pictures, which are listed by name. Save the
    photos to keep the originals under **Documents**, where only people who can change assets see them.
  - **Estimated value** is a guess from what similar things sell for, not an appraisal. If you use it, it's recorded as an
    **AI estimate**.
  - Select **Discard** for the ones you don't want.
  - An AI can be wrong, so check each suggestion. Each shows the source the AI gave, if any.
  - Select **Use** for the ones you want, then **Save** on the card they filled in. Nothing else is kept.
  - It is offered to people who can change assets and whose role uses AI Conversation, when the AI source has an **AI task**
    in Home Assistant. Your AI service looks things up on the web only if that AI task is set to do so there.
- **Check-out and check-in** records who has the asset while it's away, such as a borrower, a museum or a repair shop.
  - Write who has it and since when, then select **Check out**. The day it's due back, the reason, who insures it and its condition
    are optional.
  - Under **Add the agreement**, choose the signed agreement and papers such as an insurance certificate, and say what each one is.
    One that comes later can be added with **Edit** on that check-out. This needs your home's Connected Storage.
  - When it's back, fill in the day and select **Check in**. You can add a condition report or pictures there too. You can also say that it was lost, stolen or isn't coming back.
  - Only you can end it. A tracker that sees the asset at home doesn't, and neither does the day it was due back.
  - **Not checked out** means that nobody has it on a check-out. It doesn't mean that the asset is at home.
  - Everyone who can see the asset sees that it's checked out and when it's due back. Only people who can change assets see who has it.
  - Home Assistant gets **Checked out** and **Expected back**, so you can make your own reminder when something is late.
  - Ask *"What is checked out?"*, *"When is the piano coming back?"* or *"Who has the piano?"*
- **Documents** keeps papers that belong to the asset, such as its manual, receipt, warranty, appraisal or certificate.
  - Choose a **File** of up to 25 MB, or write a **link**, and say what it is. A PDF, picture, text or office file works.
  - Files are kept on your home's [Connected Storage](#external-storage-optional). Without it, you can only add links.
  - **Belongs to** puts a paper, such as a tuner's receipt or a loan agreement, with one care visit or check-out. Use it for a paper
    that comes later; you can also add papers while you record the care or the check-out.
  - Only people who can change assets see a document, unless you select **Show it to everyone who can see this asset**.
  - Select a title to open it. Pictures and PDFs open in the browser; other files are downloaded.
  - Removing a document, or the asset, deletes the files. That needs their storage to be connected, so nothing is left behind.
  - Home Assistant's backup doesn't include these files. Back up your storage yourself. If you connect another storage, the files
    stay on the earlier one and can't be opened until it's connected again.
  - Assist, voice and your home's AI don't read documents.
- **Purchase and value** holds what you paid, when and from whom, the insurance policy, and its values over time. Each value has a
  date, an amount, how it was decided and by whom. Add a new one after each appraisal; the earlier ones stay. Amounts are in Home
  Assistant's currency at the time you write them. Only people who can change assets see this card. It's never said aloud or in
  Assist.
- **Insurance list**, above the table in **Assets**, downloads a file for Excel with the assets shown, so narrow the list first if
  you need only some. It holds serial numbers, prices and values, so keep the file somewhere safe. BehavesWell keeps no copy.
  Use a web browser if nothing is downloaded in the Home Assistant app.
- **Looked after by** records who is responsible. It gives no permissions.
- **Attached device:** choose one only when the asset is also a device in Home Assistant, such as a washing machine. That device
  isn't changed.
- **Attached tracker:** the tag on this asset, if it has one. Its **Overview** then shows **Where it is now**, and "Where is the
  piano?" answers with the room it's in. Each asset has its own. A tracker isn't listed while it is on a person or on another
  asset, or when nothing can tell which room it's in; see [room tracking](room-tracking.md). Anyone who may see assets can see
  and ask where it is.
- **Labels** are Home Assistant's own. New assets get the ones chosen in **Entire Home** > **Setup** > **Labels for new
  assets**, which starts with **Asset**. Add others, such as Art, to find assets when you set up a vocabulary.
- **In Home Assistant**, each asset is a device of BehavesWell Core in its room. Change its name and room in BehavesWell. Use
  its labels to leave assets out of a device list. It has four entities for your dashboards and automations:
  - **Status** (green, yellow or red) and **At risk**, which is on while the status is red. Both say which readings are the cause.
  - **Care due**, which is on while any care is due or overdue, and **Next care date**.
  - For the whole home, the to-do list **Asset care** holds what is due. Tick an item to record that it was done today. That works
    for people who can change assets. Nothing can be added there.
  - Everyone who uses your Home Assistant can see these, so they hold only the asset, the care and its date.
- **Removing** an asset removes everything BehavesWell keeps about it, and its own device.

### Ask BehavesWell in Assist

BehavesWell Core can be the assistant that answers in Home Assistant's Assist and on your voice devices. It then checks who
is asking and what their role allows before anything else happens.

**Set it up (administrators)**

1. In **Entire Home** > **Overview**, find the **Assist** card and select **Add BehavesWell to Assist**. It copies the
   speech settings of your preferred assistant and changes no other assistant.
2. In Home Assistant, open **Settings** > **Voice assistants**. Open the menu beside **BehavesWell Core** and choose **Set as
   preferred**.
3. Leave **Prefer handling commands locally** off for BehavesWell Core. While it is on, Home Assistant answers first,
   without your BehavesWell permissions.
4. On each voice device's page, set **Assistant** to **Preferred**.
5. A browser or tablet remembers the assistant it used last. If Assist opens with another one, choose **BehavesWell Core**
   at the top of its window once.
6. Optional: in **Entire Home** > **Setup** > **Assist**, choose which assistant receives what BehavesWell doesn't recognize.

7. Optional: [recognize voices](#recognize-voices).

The **Assist** card then shows *Your preferred assistant*, or what is left to do. To go back, set another assistant as
preferred.

**What you can ask**

| Ask | For example |
|---|---|
| Where something with a tracker is | "Where is my watch?" "Where is the camera bag?" |
| Your [assets](#assets) | "Tell me about the piano" "Where is the piano?" "What art is in the den?" "How is the piano?" "Why is the piano red?" "How do I look after the piano?" "When was the piano last tuned?" "When is the piano due for tuning?" "What care is due?" |
| What a Place's devices say now | "What's the temperature in the den?" "How is the den?" "How many shades are in the den?" |
| Its lights, shades and other devices | "Turn on the lights" "Dim the lamps in the den to 30%" "Close the shades" "Set the thermostat to 70" |
| A Place's Room Posture | "What posture is the den in?" "Set the den to Night" |
| A calendar | "What's on my calendar?" "Do we have anything on Friday?" "When is my next appointment?" |
| Mail | "How many emails do I have?" |
| News | "What's the latest news?" |
| The weather | "What's the weather tomorrow?" "Will it rain this weekend?" |
| A shopping or to-do list | "What's on the shopping list?" "Add milk, eggs to the shopping list" "Check milk off the shopping list" |
| Music, with [Music Assistant](#music) | "Play jazz" "Play my playlist in the den" "Move this music to the kitchen" "Have the music follow me" "What's playing?" "What was the last song played in the den?" |
| Who it takes you for | "Who am I?" "What's my name?" |
| General questions, when your role allows AI | "Why is the sky blue?" |

- It uses the names in your vocabulary. With an AI source, you can also say it in your own words.
- **Finding things.** It answers with the room now. If it can't tell, it says so, and then where and when it was last seen.
  "My watch" finds *Tom's Watch BLE* as long as only one of your devices fits; otherwise it asks which one.
  Your own devices are found only for you and your caretaker. Something that is on no person, such as a bag or a pet's
  collar, uses the capability **Things with a tracker** in Entire Home. An asset with a tracker uses the capability **Assets** instead. For one without,
  you hear where it belongs, not where it is. It never says where a person is.
- **Calendars, mail, news, weather and lists** are the ones set up in **Entire Home** and in your own **Devices and
  services**. "My" means yours if you have one, otherwise the home's. Yours are answered only for you, once you are signed
  in or have typed your PIN, and for your caretaker.
  - *Calendar:* with no day named, it says what is left today and what comes next. It can't add or change events yet.
  - *Mail:* only the number your mail integration reports. It never reads who wrote or what they wrote.
  - *News:* the latest headlines of each source: five, or three each when you have several. In the Assist window, select a
    headline to open the story. A voice assistant reads only the titles. BehavesWell keeps the last ten of each feed from
    Home Assistant's Feedreader. After a restart there is only the newest, and the rest build up again.
  - *More about a story:* ask, for example, "Tell me more about the second story". With an AI source, it answers from the
    summary the feed gives. With web search on, it can also look the story up, and says when it did.
  - *Lists:* only commas separate things, so "macaroni and cheese" is one. Checking off marks a thing as done; nothing is
    deleted. Changing a list needs **Can Control**.
- **"Where did that come from?"** With an AI source, it can name the integration that a calendar, mail count, headline,
  forecast, list or room reading came from, and for a room reading the device or entity too.
- **"Who am I?"** says who it takes you for and why: signed in, your PIN, or your devices in the room. It never says who
  else is there. It is a quick way to check what a voice assistant recognizes. BehavesWell answers it itself, so your name
  isn't sent to an AI service for it.
- **Choose BehavesWell Core, not a "BehavesWell Concierge".** In Home Assistant's list of conversation agents you also see
  *BehavesWell Concierge* with each person's name. BehavesWell uses those itself, for whoever is asking. Don't choose one
  for an assistant. The name at the top of the Assist window is the assistant that answers; select it to change it.
- **Talking to the Assist window** on a phone or computer: Home Assistant reads the written answer aloud, web addresses
  included. For news, reading or a voice assistant works better.
- **Answers on the room's speaker.** When a Place has a speaker for **Spoken response output**, answers to a voice assistant there
  play on that speaker, and the voice assistant stays silent. After a question, such as "Which room?", it says only "Go ahead."
  and listens. When the speaker is off or unavailable, the voice assistant says everything itself. An older speaker that
  can't play announcements is not used.
  - If an automation of yours already lowers the music or repeats answers on a speaker, turn it off, or both will act.
- **An automation that listens for a sentence always goes first.** Home Assistant runs it before any assistant, so
  BehavesWell never hears that sentence. If a question is answered only with "Done", look for such an automation.

#### Lights, shades and other devices

It controls what you added to a Place's vocabulary, for anyone with **Can control** for it: lights, shades, fans, switches,
thermostats and humidifiers.

| Say | What changes |
|---|---|
| "Turn off the lights" | What you named *Lights* |
| "Turn off the lamps" | What you named *Lamps* |
| "Turn off all the lights" | Every light in the Place, whatever it is called |
| "Turn off the kitchen lights", while the kitchen is merged | Only the kitchen's |
| "Turn off the lights", in a Merged Place | Those of every room in it |

- **Levels and colors:** "Dim the lamps", "Brighten the lights", "Set the lamps to 40%", "Open the shades halfway", "Make the
  lamps blue". Dimmer and brighter are steps of 20%.
- **Each light comes back to its own level.** Once you keep a level, or a color, for the learning time, BehavesWell turns that
  light on that way next time. You can see and change it under **Light levels** on the Place's Overview. A light that is already on stays as it is. What an automation sets is not remembered, and a
  wall switch or another app turns the light on as it always did.
- Without a room, it means the one you are in. In the Assist window, that is the room your page says you're [probably in](#assist-room),
  or it asks, unless only one has that name.
- If some of the devices can't be reached, can't do it or aren't yours to control, it says so and does the rest.
- It doesn't open doors or garage doors, or work locks and alarms, and doesn't pass such a request to your fallback
  assistant. It also leaves out any device set to need a
  **2nd approval**, because approving on a phone isn't available yet.

#### Music

Needs Home Assistant's **Music Assistant** integration. After adding it, select **Refresh Capabilities** in **Entire Home** >
**Setup** and accept **Music & Audio** for the Entire Home. Your speakers stay under **Media**. To play in a room, a role needs
**Can control** for both. Each room plays on its **Play Media** speaker (the **Spoken response output** one until you choose), or on all of them together if you chose that, which Music Assistant must have too. If you choose another speaker while music plays, "Stop the music" still
stops the first one.

| Ask | For example |
|---|---|
| Something by name | "Play Kind of Blue by Miles Davis" "Play the album Blue" "Play some Adele" |
| A genre, station, podcast or audiobook | "Play jazz" "Play my jazz station" "Play the news podcast" |
| Just some music | "Play music" "Play the house playlist" |
| Your own | "Play my playlist" or "Play my list" "Play my playlist and shuffle it" "Play my favorites" |
| Let the home choose | "Surprise me" "Pick something for me to listen to" "Play something I like" "What should I listen to?" |
| More | "Play more like this" "Play Hello next" "Shuffle the dinner playlist" |
| Control | "Pause" "Resume" "Next" "Stop the music" "Louder" "Quieter" "Set the volume to 30" "Shuffle off" |
| Another room | "Play jazz in the kitchen" "Move this music to the kitchen" |

- <a id="assist-room"></a>Without a room, it means the one you are in. The Assist window on a phone or computer doesn't know where
  you are, so it uses **Where you probably are** from your page when that says **High**, which takes two of your devices in that
  room. Otherwise it asks, unless only one room is playing. A room you name always counts first.
  "What's playing?" there tells you about every room whose music you may see.
- Music starts at the room's **Resume volume**. If music is already playing there, the volume stays as it is.
- "Louder" is safer than "Turn it up", which a voice assistant can hear as "turn it off". If the music stops by mistake, say
  "Resume".
- A genre plays a mix from your own Music Assistant library, so a genre with little in it gives a short mix.
- "Play music" continues paused music. Otherwise it plays your own playlist if the home knows who you are and you chose one,
  or else the **House playlist** from Guest's page. After "Stop", say "Resume" to go on where it stopped.
- "My playlist" and "my favorites" need BehavesWell to know who you are. Favorites are your own only if your Home Assistant
  user is linked to a user of your own in Music Assistant. [Here is how](#music-users).
- **Letting the home choose**: "Surprise me" plays one of your library's genres by chance. "Pick something for me to listen to"
  has the home's AI choose, play it and say what it found, with your name if you chose **Refer to me by name**. "What should
  I listen to?" suggests something and asks whether to play it: just say "Yes", with no wake word. Asking for it by name within
  ten minutes plays that same recording. Say "Something else" within ten minutes for another one. The AI knows what you like only if you tick **Use what I like when the home picks
  music for me** on your own page. These two need an AI source under Entire Home; "Surprise me" doesn't.
- **When the home asks you something**, answer without the wake word. The question plays on the room's speaker. Then the voice
  assistant says "Go ahead." and its lights show that it is listening. You can turn the voice assistant's own volume down; it
  still listens.
- <a id="music-users"></a>**A Music Assistant user for each person**: each person signs in to Home Assistant with their own login
  and opens **Music Assistant** from the sidebar once. That creates their user there and links it. They needn't be an
  administrator. If nothing appears under **Settings → Users** in Music Assistant, check that **Allow user self-registration**
  is on there. What each person marks as a favorite while signed in as themselves is then their own.
- Each person chooses on their own page, under **My Music**, how much is said when they ask for music by voice, and whether
  the music waits for it. This counts once BehavesWell knows who is asking, for music in the room they are in. Otherwise the
  choices on Guest's page count. Problems and questions are always said, and Assist always shows the whole message.
- **The last song**: "What was the last song played in the den?" It names the song, when it ended and, if one is playing now,
  that one too. "What was the song before this one?" names only the earlier one. It looks in Home Assistant's own history, for up to 10 days; BehavesWell keeps no list of what you play. If it says that Home Assistant isn't keeping a history,
  see [Troubleshooting](#history).
- **Moving music** takes the whole queue along. In the room you want it in, say "Move the music here". If music is playing in
  more than one other room, name the room it comes from: "Move the music from the den to the kitchen". If music is already playing in the other room, nothing moves and it says so.
  Music started with AirPlay or a speaker's own app can't be moved, because Music Assistant doesn't have it. Ask for it by name
  in the other room instead. Pausing and volume still work for it.
- **Seeing what plays**: while there is music, a room's **Overview** has **Now playing** under **Truth**: the song, the speaker
  and its volume. **Entire Home** has **Music in the home**, with a line for each room with music. You see the rooms where you
  may ask "What's playing?", and neither is there without music.
- **AirPlay and other apps**: BehavesWell knows only what a speaker reports to Home Assistant. Sonos speakers report AirPlay, so it is
  shown and lowered while you speak, but it can't be moved. Some other speakers look idle while a phone plays to them. Then
  the home says it doesn't see any music, can't lower it, and may start other music over it. Asking for music by voice
  avoids this.
- **Music that follows you**: while music plays, say "Have the music follow me", and "Leave it here" or "Stay here" when it should stay. It goes
  where your watch or phone is, so turn one on under **Device Trackers** on your page first; each room also needs something
  that detects it ([Room tracking](room-tracking.md)) and a speaker.
  - It waits until you have settled. How long depends on how sure the home is that you're there, which is the level under
    **Where you probably are** on your page:
    - **High**, two or more of your devices are in the new room: 10 seconds.
    - **Moderate**, only one is: 45 seconds.
    - **Low**, your devices are in different rooms, or one keeps switching: 2 minutes. Then the more reliable device counts. If
      you call them equally reliable, the music stays.
  - Change these under **Follow Timing**, on your **My Music** card. It looks every 5 seconds, so a move can come a few
    seconds later. A shorter time moves the music sooner, but it may follow a device that is placed in the wrong room for a
    moment.
  - It starts at the new room's Resume Volume, and nothing is announced. If music is already playing there, yours stays where
    it was and the home says so once.
  - While it is on, your own page's **Overview** has **Follow me** under **Continuity**. It says where your music is playing and,
    when you've gone to another room, that a move there is pending or why the music stays. **Stop following** ends it. Only
    you see it, and it's gone when nothing follows you.
  - It keeps following until you end it, somebody stops the music, asks for other music or moves it, or Home
    Assistant restarts. Paused music doesn't move. Nobody is followed without asking for it.

#### Who is asking

- **On your own phone or computer** you are signed in, so nothing is asked.
- **On a shared tablet** signed in with its own account, you are treated as Guest. If you ask for something Guest may not do,
  and somebody has a PIN, Assist asks for it. Your PIN alone says who you are. It counts until you close the Assist window, or
  for five minutes without a request. It never opens Setup. After five wrong tries there is a one-minute wait.
- **Type the PIN; don't say it.** Its digits show while you type, because the window is Home Assistant's own. Afterwards the
  conversation keeps only dots, and no AI service or other assistant receives it.
- **On a voice assistant** BehavesWell looks at which allowed devices are in that room and, once
  [set up](#recognize-voices), at whose voice it is. The request is then that person's, with their role, their own
  calendar and mail, and their devices. Devices alone count as Moderate at most.
  - If devices of two people are there, or the person's most reliable device is in another room, nobody is picked and the
    request is Guest's, unless a voice tells who it is.
  - **A visitor without a device can't be noticed.** If you are in the room, a visitor's request can be taken for yours.
    Set anything you don't want said aloud then, such as your calendar, to **High**.
  - The voice assistant must be assigned to an Area in Home Assistant.
  - A request passed to the fallback always counts as Guest's.

#### Recognize voices

Needs the App, and at least one person with a [Voiceprint](#voice-enrollment). An administrator sets it up once:

1. In **Entire Home** > **Setup** > **Voice recognition**, choose the speech-to-text service and save. The one marked
   *(suggested)* is what you use today.
2. In Home Assistant, open **Settings** > **Voice assistants** > **BehavesWell Core** and set **Speech-to-text** to
   **BehavesWell Core**. Check that the language is still the one you speak.

What you say still goes to the service you chose, which turns it into words. BehavesWell passes a copy to the App on your
own system, which compares it with every Voiceprint. The sound is then forgotten.

**How sure it is** comes from two things: how well your voice matched, and how reliable you said your best device in the
room is. Each counts Low 20, Moderate 30, High 40 or Very High 50. The average decides the level:

| Your voice matched | Your best device in the room | How sure it is |
|---|---|---|
| Very High (50) | Very High (50) | Very High |
| Very High (50) | High (40) | High, because 45 is less than 50 |
| High (40) | High or Very High | High |
| High (40) | Moderate (30) | Moderate |
| Moderate (30) | Any | Moderate |
| Low (20) | Any | Low |
| Any above Low | None | Moderate at most |
| Not compared, because you aren't enrolled or the App is off | Any above Low | Moderate at most |

- It is never surer than your voice match, because somebody else could be wearing your watch.
- More devices in the room never lower it. Only the best one counts.
- A device in **another room** lowers it by one level, but only when you rated it above Low and at least as reliable as
  your best one in the room. With your watch on, a phone you left elsewhere doesn't matter.
- If that other room's presence sensor detects nobody, the device there is ignored. So is one in the room you ask from.
- When it clearly isn't your voice, although only your devices are there, or when two people fit equally well, nobody is
  recognized and the request is Guest's.

Ask **"Who am I?"** on a voice assistant to hear who it thinks you are and how well your voice matched. Short requests are
harder to recognize. If the App is off or slow, requests still work, only without the voice. To stop, set
**Speech-to-text** back to your service.

**Learn from everyday requests.** Your Voiceprint changes from what you ask only if you turn this on, under **Voice
Identity** on your own Setup page. It needs Voice Evidence App 0.7.0. A request is added only when your voice matched High
or better, a device of yours is in the room and nobody else's is. Your ten enrollment phrases always stay, with the latest
30 added phrases. No sound is kept. To undo it, open **Train your voiceprint** and select **Take out added phrases**. If you
train again and select **Keep these phrases**, they replace what was learned. It ends when your voice consent ends, and after
a restored backup it waits until you confirm that consent.

**The fallback.** A request BehavesWell refuses is never passed on. One it doesn't recognize is passed on only if the person
asking may use everything that assistant can reach, because BehavesWell can't check what it does. If not, BehavesWell says
what stands in the way. You choose what assistants can reach in **Settings** > **Voice assistants** > **Expose**. Answers from
the fallback start with its name on a screen.

### Voice Enrollment

Enrolling creates a **Voiceprint**, one piece of evidence that the home can use to recognize a voice. It needs
the App, Connected Storage and Voice Identity to be on (see [Voice Identity](#voice-identity-optional)).

1. Sign in as yourself, open your page in **People**, choose **Setup** and select **Voice Enrollment**.
2. Read what is recorded and kept. **Selecting Continue gives your consent.** An administrator cannot give it
   for you.
3. Choose what to record with:
   - **This device**: your browser or phone must open Home Assistant at an `https` address, or it will not
     allow the microphone.
   - **A voice assistant**: it asks for each phrase and records it. Home Assistant also sends the phrase to
     that assistant's speech-to-text service, which may be outside your home. It is never treated as a
     command. Use one that has its own speaker, turned up enough to hear: it doesn't use the room's speakers.
   - Either way, choose a quiet room and stop any music, so that only the person's voice is recorded.
4. Read ten short phrases, one card at a time: **Record phrase**, then **Next**. The App then creates the
   Voiceprint.

- **Stopping partway:** if the home retains recordings, **Finish later** keeps your place. An enrollment not
  finished within 30 days of its first phrase is deleted, and its consent ends. If the home deletes
  recordings, record all ten in one sitting. **Cancel** deletes what was recorded.
- **Minors and people with a caretaker:** the caretaker signs in as themselves and does this with the person.
  A minor needs a caretaker to enroll, and stays enrolled if that caretaker is later removed.
- **Delete** asks you to confirm, then deletes the Voiceprint and every recording and revokes the consent.
  To enroll again, start over.
- **Train your voiceprint** has you read 20 everyday commands to a voice assistant, first close by and then from across
  the room. The commands are never carried out.
  - After each one you see two match levels, from *No match* to *Very high*: how it matched your original voiceprint,
    and how it matched with the phrases added so far. The levels usually rise only a little at a time.
  - At the end, select **Keep these phrases** if they helped. Your voiceprint doesn't change until you do. Your ten
    enrollment phrases always stay, and up to 30 of the latest commands join them. **Take out added phrases** goes back
    to the ten.
  - The App keeps the results and a voiceprint of each command, never the sound. Only you or your caretaker see the
    levels. If you read the commands before Core 0.36.0, read them again.
  - When someone else is enrolled too, the results also show how often your voice was told apart from theirs.

To use your Voiceprint in everyday requests, see [Recognize voices](#recognize-voices).

## What BehavesWell Core provides

- **The BehavesWell Core pages** described above.
- **Conversation agents** in the AI service you choose, one for each person whose role allows general
  questions, and one for Guest. BehavesWell Core creates, updates and removes only its own.
- **One assistant**, `conversation.behaveswell_core`, that you can choose in Assist.
- **One speech-to-text choice**, `stt.behaveswell_core`, for [recognizing voices](#recognize-voices).
- **One device for each [asset](#assets)**, with a **Status** and a **Next care date** sensor, and **At risk** and **Care due** binary
  sensors.
- **One to-do list**, **Asset care**, with the care that is due.
- **Repairs** for problems you can fix (see [Troubleshooting](#troubleshooting)).
- **Diagnostics** you can download from the BehavesWell Core entry. Room, entry, reference, and person
  identifiers are redacted; secrets and biometric material are never included.
- **Voice Evidence App status**, when the App is installed: whether it is available, unreachable,
  rejecting BehavesWell Core's credential, incompatible, or not ready, and whether your retention setting has
  reached it.
- **External Storage health**, when a location is chosen: whether it is reachable and writable.

Apart from these, BehavesWell Core creates **no entities, devices, actions, triggers or conditions of its own**, so an asset's two entities are what you can put on a dashboard or into an automation.

## How data is updated

- **What you set up** changes only when someone saves it. BehavesWell Core listens for entity and device
  changes in Home Assistant and re-checks the affected assignments immediately.
- **The capability list** follows the integrations installed in Home Assistant. **Refresh Capabilities**
  updates it at once.
- **Current details on an Overview** are read from Home Assistant while the page is open. Energy, water and
  gas come from Home Assistant's statistics, which it updates every hour.
- **Voice Evidence App status** is checked when BehavesWell Core starts and then every **5 minutes**. Each check is
  limited to **10 seconds**, and Home Assistant never waits for the App during startup.
- **App connection details** arrive through Supervisor Discovery. When the App's address or secret
  changes, BehavesWell Core updates its stored connection automatically.

## Use cases

- **Declare how each room is spoken to and answered.** A household with an Assist satellite in the
  kitchen and a speaker in the den records exactly which device listens and which answers in each
  Room, instead of BehavesWell Core guessing from names or areas.
- **Notice when a configured device is gone.** If you replace the den speaker and the old entity is
  deleted, BehavesWell Core raises a Repair naming the Place and function, and does not quietly substitute another
  device.
- **Give each person their own services.** Each person's calendar and mailbox stay theirs, while the home's
  shared calendar and mailbox are available to everyone you allow.
- **Decide who may do what.** Let everyone see the locks but only some roles control them.
- **Prepare for voice recognition locally.** People enroll their voice with a local App, with your retention
  choice applied. The App uses no cloud service.

## Supported devices

BehavesWell Core does not talk to devices directly. It works with what the integrations installed in Home
Assistant provide. For **Room interaction** you can assign:

- **Voice input**: any entity, or any device.
- **Spoken response output**: `media_player` entities, or any device.
- **Play Media**: `media_player` entities, or any device.
- **Interface**: any device.
- **Physical remote**: `remote`, `event`, or `button` entities, or any device.

The App supports **amd64** and **aarch64** systems only.

## Known limitations

- BehavesWell Core does not act on its own yet: it runs no automations. In Assist it does what is listed in
  [Ask BehavesWell in Assist](#ask-behaveswell-in-assist). In a room with a speaker, it also lowers what is playing while
  you talk to a voice assistant, and plays the answer.
- Devices are controlled one Place at a time; "all the lights in the house" isn't available yet.
- Spoken requests that BehavesWell doesn't
  understand go to your AI source, which can play music by the same rules.
- A recording of someone's voice could match it. That is why a voice alone never counts as more than Moderate. **2nd approval**
  and **Preferred voice** are not used for voice requests.
- BehavesWell Core reads requests by itself in English only. In other languages it needs the AI source.
- Another assistant chosen in Assist, and voice services outside Home Assistant such as Alexa or Google Home, do not go
  through BehavesWell Core and do not follow its permissions.
- **Activity & Evidence** shows changes made in BehavesWell and music it was asked for, not yet what other devices did or why, or music started in another app. Changes made before
  Core 0.26.0 to a Room's vocabulary, a Personal Concierge, or where a capability belongs were not recorded, and some
  other older entries can't say what the value was before. Changes made in Home Assistant itself, including the voice
  settings on the integration's page, are not listed.
- **Assets** shows when a reading leaves its range and when care is due, but doesn't send a message about it yet. It has no
  pets yet, and can't take over what you keep in Asset Intelligence. Keep Asset Intelligence until it can.
- **Review & Readiness** arrives in a later update.
- The App is built on your device; prebuilt images are not published yet.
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
| **A configured BehavesWell Core reference no longer exists** | Open the Place in **Places** > **Setup** and choose a new entity or device, or clear the assignment. An entity that is merely unavailable does not raise this. |
| **Place … is missing**, **Merged Place … is missing** | Open it to restore the recovery copy or remove it permanently. |
| **… needs attention** | An Area this Place uses was removed from Home Assistant. Open it to see what was kept and your choices. |
| **Merged Place recovery is not protected** | Check the Home Assistant log for a storage error. Your Places are not affected. |
| **The Home's AI source was removed**, **is turned off** or **isn't working** | Fix the AI integration under **Settings** > **Devices & services**, or choose another AI source in **Entire Home** > **Setup**. |
| **BehavesWell was restored from a backup** and other notices about a restore | See [After restoring a backup](#after-restoring-a-backup). |
| **… missing or damaged**, **… from an earlier installation** | A file BehavesWell Core saved is missing, damaged or not from this installation. Nothing is replaced until you choose. Open it to see your choices, or restore a Home Assistant backup. |
| **… from a newer version**, **… could not be updated**, **… not in the expected form** | The saved file was left as it was. Install the version of BehavesWell Core the notice asks for, restore a backup, or report the problem. |
| **BehavesWell Core could not save its …**, **cannot read its …**, **has unfinished follow-up work** | Check the Home Assistant log for a storage error, such as a full disk. BehavesWell Core tries again when it starts. |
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
| **One more step: allow BehavesWell Core to use your selected storage** | Expected, not an error. Shows the exact path you selected and the one-time permission step; see [Authorizing External Storage for HTBW](#authorizing-external-storage-for-htbw). Clears automatically after you restart with the permission added. |
| **External Storage is unavailable: this path is Media-usage, not Share-usage** | Open **Configure** > **Connected Storage** on the BehavesWell Core entry and set **Storage location** to your Share-usage connection instead; Media storage is never an acceptable substitute. |
| **External Storage is unavailable** | Check that the storage is connected and powered on under **Settings** > **System** > **Storage**. |
| **External Storage is read-only** | Check the storage's own permissions. |
| **External Storage write failed** | Check free space and connectivity on the storage. |
| **External Storage's BehavesWell Core folder could not be verified** | This can happen after restoring an old backup onto newer storage; open a bug report if it does not clear on its own. |

### History

"What was the last song played in the den?" and where a lost thing was last seen come from Home Assistant's own history.
Most homes have it, because `default_config:` in `configuration.yaml` turns it on. If yours has neither that nor
`history:`, add this line, with no spaces in front of it, and restart Home Assistant:

```yaml
history:
```

The history starts empty, so give it a few songs first.

### After restoring a backup

A backup brings back permissions and consent as they were when it was made, including some that were removed
since. When BehavesWell Core notices a restore, **Repairs** tells you what needs attention:

- **What changed:** only the role, Minor, Operational Trust and permission settings that differ, not a full
  list.
- **Paused permissions:** permissions that may have been removed after the backup. An administrator chooses
  which to turn on again.
- **Consent and trackers:** these can be confirmed only by the person, or their caretaker, signed in as
  themselves. Until then they are not used.
- **PINs:** every PIN is removed, so that an old one can't be used. Each person sets theirs again.

When you report a bug, attach the BehavesWell Core diagnostics file after reviewing it. Never attach recordings,
secrets, or unredacted household identifiers.

## Privacy and security

- **Research this** on an asset sends its asset type, maker, model, serial number, year and materials to the AI source, and only when
  someone selects it. What you write under **What you know about it**, your answers and details you typed but haven't
  saved are sent too. The asset's name, room and descriptions are not sent, nor what you paid for it. While you add an asset, the
  name you typed, what you wrote about it and the names of your asset types are sent instead.
- **Photos** you add to **Research this** are sent as a smaller copy without the details a camera adds, such as where they were taken.
  Everything else in the picture is sent. Home Assistant's Media page shows an empty **BehavesWell Core** entry; photos never appear there.
- **Suggest a care profile** sends the same without the serial number, and what you write when you challenge a line. **Suggest care
  duties** also leaves out the serial number.
- Anyone who may see an asset can ask how it is and what doing well means for it. Its ranges and the reasons are told only to the
  people who look after it, the Household role and people who can change assets.
- The Integration sends nothing to a cloud service itself. If you choose a cloud AI service as the AI source,
  questions and Personal Concierge text go to that service. So do the answers BehavesWell gives it about your home, such
  as a temperature, a calendar entry, a headline or what is on a list, when it is asked in your own words. So does your preferred name, if you
  asked to be called by it. With web search on, the AI service also searches the web; BehavesWell tells it never to put
  anything about your home or its people in a search, but can't check that it doesn't. If you enroll with a voice assistant, the phrases
  also go to its speech-to-text service. Voice recognition sends that service nothing it doesn't already receive. The App runs locally. It downloads only its pinned,
  SHA-256-verified model file and uploads nothing.
- The App's API is reachable only on Home Assistant's internal network and requires a secret that the
  App generates and hands to BehavesWell Core through discovery.
- A PIN is stored only in the scrambled form Home Assistant uses for sign-in passwords. Nobody can read it back.
- The Integration stores no Voiceprints, embeddings, or recordings. The App stores them only in the
  Voice Identity folder of your External Storage, never in its own data folder, so Home Assistant App
  backups do not contain them; your own backups of that storage do. The App's backups also leave out
  its re-downloadable model.

## Remove BehavesWell Core

**Integration**

1. Under **Settings** > **Devices & services**, open **BehavesWell Core** and delete the BehavesWell Core entry. This
   removes its People, Places and Entire Home configuration, including the Merged Place recovery copies.
   Your entities, devices, Areas and Persons are untouched, and nothing is kept to restore.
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
