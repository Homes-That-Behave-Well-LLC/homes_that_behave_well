# Set up room tracking: which room is somebody probably in?

> **Document status: Operational — household administrator documentation.**
> How to set up Bluetooth room tracking in Home Assistant so that BehavesWell Core can use it. Describes BehavesWell
> Core 0.31.0. Creates no architecture authority; where it differs from canon,
> [../governance/authority-order.md](../governance/authority-order.md) decides. The steps for other products follow
> their own instructions, last read on 2026-12-31; when they differ, theirs are right.

This guide is for the person who administers Home Assistant for a household. The rest of BehavesWell Core is in
[htbw-in-home-assistant.md](htbw-in-home-assistant.md).

Room tracking is optional. Without it BehavesWell Core works, but can't tell which room somebody is probably in.

## How the pieces fit

| Piece | What it does |
|---|---|
| **Device Detector** (Home Assistant calls it a **Bluetooth proxy**) | A small board in a room that notices watches and phones nearby and tells Home Assistant. It picks up Bluetooth signals, not sound |
| **Private BLE Device** (part of Home Assistant) | Recognizes your phone or watch, although its Bluetooth address keeps changing |
| **Bermuda BLE Trilateration** (added through HACS) | Compares what the Device Detectors pick up and names the nearest one's area |
| **BehavesWell Core** | Reads that room, weighs it with other evidence, and only for people who allow it |

Bermuda is what this guide uses, not a requirement. BehavesWell Core can use any integration that gives a tracker's
device a sensor whose value is the name of a Home Assistant area.

## 1. What you need

- A Device Detector for each room you want to tell apart, at least two. With one, everything appears to be in its room.
- For each Device Detector: a supported board, a USB charger, and a USB cable that carries data for the first installation.
- The name and password of your 2.4 GHz Wi-Fi. These boards can't use 5 GHz, except models made for it.
- [HACS](https://www.hacs.xyz/) in Home Assistant, to install Bermuda.
- The phones and watches to track, with Bluetooth on.

ESPHome publishes ready-made proxy firmware for boards with the plain ESP32, ESP32-C3, ESP32-C6 and ESP32-S3 chips, and
for some boards with wired Ethernet. Shelly devices that support Bluetooth proxying work too. When you
buy or install one, look for *Bluetooth proxy*.

## 2. Build a Device Detector (Bluetooth proxy)

Do one board at a time, so that you don't mix them up.

1. Connect the board to your computer by USB.
2. In a desktop browser such as Chrome or Edge, open
   [ESPHome's ready-made projects](https://esphome.io/projects/?type=bluetooth) and choose the option that matches your
   board's chip.
3. Connect, choose the board's port, and install the Bluetooth proxy. Leave it connected until it finishes.
4. Enter your Wi-Fi name and password when asked.
5. In Home Assistant, open **Settings > Devices & services**. Add the board from **Discovered**, and give it a plain
   name that says where it will be, such as *Den Detector*.
6. **Set its area to the room it will be in.** This is how the room gets its name. The area must be the same one you use
   for the room in BehavesWell Core.
7. Move it to its room and plug it into a charger. Near the middle of the room, away from the next detector, works best.

**If you move a Device Detector later**, change its area in both places: on its ESPHome device and on its device under the
**Bluetooth** integration. Bermuda uses the Bluetooth one first when it has an area.

**If you have two Home Assistant systems**, add each detector to one of them only and choose **Ignore** on the other. It
serves one at a time, and the second would take it from the first.

## 3. Install Bermuda

1. In HACS, find **Bermuda** and download it.
2. Restart Home Assistant.
3. In **Settings > Devices & services**, choose **Add integration** and add **Bermuda BLE Trilateration**.

You don't need to choose your phones and watches in Bermuda. It adds a room sensor by itself for each one that you set up
in Private BLE Device. Choose devices there only for simple tags.

## 4. Get the key for each phone and watch

Apple devices, and most Android ones, change their Bluetooth address often for privacy. Home Assistant recognizes them by a
key that stays the same, called the **Identity Resolving Key (IRK)**.

> **Treat the key like a password.** Anybody who has it can recognize that device nearby. Don't post it, share it, or
> show it in a screenshot. Set up only devices whose owner agrees.

Choose one way:

- **A Mac signed in with the same Apple account.** Home Assistant's instructions show where to find it in Keychain Access:
  [Private BLE Device](https://www.home-assistant.io/integrations/private_ble_device/).
- **A spare ESP32 board**, for Apple and many Android devices. The community project
  [IRK Capture for ESPHome](https://github.com/DerekSeaman/irk-capture) turns the board into something your phone or watch
  can pair with, and then shows the key in Home Assistant. In short:
  1. Install it on the board, as the project describes. It can't be a Device Detector at the same time; you can turn it back
     into one afterwards.
  2. On the board's page in Home Assistant, choose the **Heart Sensor** profile for Apple devices and Android watches, or
     **Keyboard** for Android phones.
  3. Pair the phone or watch with the name the page shows.
  4. Copy the 32-character key. **IRK Check** should say *verified*.
  5. Forget the pairing on the phone or watch.
- **Other ways**, such as from a Windows computer, are in Home Assistant's instructions above.

**An Android phone can do without the key** if the Home Assistant app on it sends an iBeacon signal. Bermuda then
follows that signal, and you choose the phone in Bermuda's settings.

## 5. Add each device to Private BLE Device

1. Keep the phone or watch near a Device Detector, awake, with Bluetooth on.
2. In **Settings > Devices & services**, choose **Add integration**, then **Private BLE Device**.
3. Paste the key.
4. Give the device the name your household would use, such as *Alex's Watch* or *Alex's iPhone*. BehavesWell Core shows
   this name, so leave out technical words such as *BLE*. If the Home Assistant app already uses the same name for the phone,
   that is fine: BehavesWell Core's list says which integration each one comes from.

Bermuda should then show an **Area** sensor for it with the name of a room.

## 6. Add it to the person in BehavesWell Core

1. Open **People**, the person, then **Setup > Device Trackers**, and choose **Add or remove devices**. Only an
   administrator can do this.
2. Tick the tracker that says **From Private BLE Device**, and save. The list starts with trackers from Private BLE Device
   and the Home Assistant app. **Show all** lists the others, such as simple tags and Bermuda's own trackers.
3. The person, or their caretaker, ticks **Use this to help recognize me and explain what happened** for each device.
4. Under **What do you call it?**, type a simple name for it, such as *Watch*. You can then ask
   "Where is my watch?" *My Watch* and *Alex's Watch* work too.
5. Say how reliably it shows where the person is: *Very High* for a watch that is always worn, *High* for a phone that is
   nearly always carried. Don't choose *Very High* for something that is sometimes lent or left behind.
6. Select **Save Device Trackers**.

You don't need to add Bermuda's tracker for the same device. BehavesWell Core finds the room either way, and counts both as
one device.

## 7. Check that it works

- **The person's Overview** shows **Where you probably are**, with a level and the reasons.
- **The room's Overview**, under **Room Environment**, shows the Device Detector as *Working* and who is probably there.
- **Walk to another room** with the devices. Both should follow within a minute or two.

- **Ask Assist** "Where is my watch?", if BehavesWell Core is your assistant there. See
  [Ask BehavesWell in Assist](htbw-in-home-assistant.md#ask-behaveswell-in-assist).

The levels are a likelihood, not proof. The devices also help a voice assistant
in that room tell who is asking: up to Moderate alone, and higher together with a
[recognized voice](htbw-in-home-assistant.md#recognize-voices).

## If something isn't right

| What you see | What to try |
|---|---|
| The computer shows no port for the board | Try another USB cable first; some only charge. Then look for the board maker's USB driver |
| Installing stops at *Connecting* | Hold the board's **BOOT** button until it starts |
| Home Assistant doesn't discover the Device Detector | Check that it is on the same network, or add the **ESPHome** integration with the board's address |
| Private BLE Device can't find the key | The device wasn't noticed. Wake it, bring it closer to a Device Detector, and try again |
| The device has no **Area** sensor | Check that Bermuda is running and that at least one Device Detector notices the device |
| *Not available: Home Assistant has no sensor saying which room this device is in* | This tracker only knows home or away. Use the one from Private BLE Device |
| The wrong room | Compare with Bermuda's **Area** sensor. If that is wrong too, check each Device Detector's area, then move them farther apart or adjust Bermuda |
| *Phone is here, but you're probably in* another room | Your devices are in different rooms, and the one you set as more reliable decides. Change how reliable each one is if that is wrong |
| The right devices, but a low level | The devices disagree, one keeps switching rooms, or a presence sensor in the room detects nobody |
