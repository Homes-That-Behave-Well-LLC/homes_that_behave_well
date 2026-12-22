# Concierge Helper Inventory for the Place Overview and Setup

> **Document status: Operational — discovery/evidence artifact.** Not architecture-of-record. Creates no
> authority and maps nothing into Foundation. It is the bounded inventory the Owner directive of
> 2026-12-22 requires (WP-19, Issue #265, DL-215, section 14), following the method in
> [../../patterns/core-object-experience-standard.md](../../patterns/core-object-experience-standard.md)
> section 9 (DL-214). **No helper is migrated, replaced or renamed**, and no mapping here is decided:
> each *future* entry is a placement under that standard, still subject to a contract and an Owner
> decision. Version 0.1.0, 2026-12-22.

## 1. Evidence and method

- **Source:** the committed Production discovery records in this folder, observed **2026-10-13**:
  - [production-helper-inventory.csv](production-helper-inventory.csv) (116 helpers);
  - [production-script-inventory.csv](production-script-inventory.csv) (44 scripts);
  - [production-automation-inventory.csv](production-automation-inventory.csv);
  - [production-experience-regression-catalog.md](production-experience-regression-catalog.md), whose
    numbered sections are the acceptance tests cited below (*RC-n* means its section *n*).
- **No new Production observation** was made for this inventory. Production stays read-only (#224).
- **Current values are not recorded.** A UI-created helper keeps its value in Home Assistant's internal
  storage. That storage is never read under the Production rules, so each current value is **not
  observed**. The Owner can read it in Home Assistant.
- **Families, not instances.** Helpers that repeat per Room, zone or light are one row, written with a
  placeholder such as `<room>`. This keeps household names out of the record; the CSV holds the
  individual entity IDs.
- **UNKNOWN stays UNKNOWN.** Where the evidence does not establish a purpose, owner or placement, the
  row says so for Owner review. The existing "UNKNOWN PURPOSE - DO NOT REMOVE" markings are kept.
- **Natural scope** follows the standard's section 11: Room, Device, Person, Asset or Household. A Room
  value is never assumed for a device or a Person.

## 2. Inventory

| # | Helper or source (count) | Purpose | Natural scope | Current value or default | Authoritative source today | Future Core UI location (standard placement) | Dependency | Migration or compatibility need | Acceptance test |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `input_text.<room>_speaker_profile` (12) | JSON volume profile per Room or zone: `chat`, `music`, `duck`, plus `last_source` and `last_media_type` | Room. Some keys are zones, not one Area: a combined living area and an outdoor zone | Not observed. When missing or malformed, scripts seed hardcoded fallback defaults (`resolve_speaker_profile`, `room_audio_resolver_keystone`) | The helper. Written by `script.learn_music_volume_room` (learned music volume) and the keystone script (seed and self-heal) | Overview: Audio & Media (current volume). Setup: Room defaults for normal, duck and speech volume | Room defaults contract (standard L-5); Continuity and restoration (WP-62); DEC-03 placement | Learned values are not configured defaults; which a Core default would be is undecided. Zone keys do not map one-to-one to Places. Concierge scripts read these helpers, so any Core authority needs a governed Concierge change (WP-60) | RC-4, RC-6, RC-7, RC-9 |
| 2 | TTS (speech) volume: no helper of its own | Volume for spoken responses | Room, with a per-player trim (Device) | Not observed. The `chat` key of row 1, then a hardcoded per-zone trim map in `script.sonos_speak_with_ducking_room`; the fallback path (`script.voice_assistant_speak_fallback`) sets its own volume | Script logic | Setup: Room default (speech volume). A per-player trim is a device-scoped setting (standard L-7) | L-5; L-7; WP-62 | Values written into a script are not configuration; locating them needs the script source, read only | RC-6 |
| 3 | `input_text.<room>_speaker_profile_last_media` (12) | Structured audit line of the last media played (title, artist, album, source, app, type, id, player, started by, genre) | Room | Not observed | The helper. Written by `script.update_last_media_room` and `script.determine_music_genre_audit` | Overview: Audio & Media (last media played, current state); Activity & Evidence (media activity). It is evidence, not a setting | Core Explainability (WP-30B, WP-31); Activity & Evidence rules (standard section 5, DL-130) | Must not become a Foundation configuration authority. "Started by" may identify a Person: disclosure and retention rules apply before any display | RC-10 |
| 4 | `input_datetime.speaker_profile_last_updated` (1) | Time of the last volume-profile write (household-wide) | Household | Not observed | Helper; same writers as row 1 | None (an audit timestamp, not a setting) | None | None; it describes row 1's writes | None found |
| 5 | `input_datetime.speaker_profile_last_media_last_updated` (1) | UNKNOWN PURPOSE. No in-scope writer found | UNKNOWN | Not observed | UNKNOWN | UNKNOWN (Owner review) | None | DO NOT REMOVE (existing marking) | None found |
| 6 | Resume behaviour: no helper | Restoring volume and resuming playback after speech, and "continue playing" | Room (policy) | Script logic: `sonos_speak_with_ducking_room` restores each player's volume and resumes playback; `duck_sonos_while_assist_is_listening_room` restores pre-duck volume; `continue_playing_room` and `start_music_usual_room` resume the last media | Script logic | Setup: Room default (resume policy). Overview: Audio & Media (what would resume) | Continuity and experience restoration (WP-62, CAP-070); L-5 | Recorded defects: `continue_playing_room`'s fallback calls a script that does not exist | RC-7 |
| 7 | `input_select.room_posture_<room>` (2) | Authoritative sleep and wake posture: awake, night or disrupted | Room | Not observed | The helper, single writer `script.set_room_posture` (accepts two bedrooms only); called by `concierge_goodnight` and `concierge_good_morning` | Overview: Room Status (current posture, a quick adjustment). Setup: default posture | Room-awareness contract (Room Posture); Phase 2 (DL-215); L-5 | Only two Rooms have it. The script inventory also records `input_select.<room>_posture` writes by the goodnight and good-morning scripts, a different name pattern from the single writer: UNKNOWN which is current (Owner review) | RC-8, RC-11 |
| 8 | `input_select.<room>_music_posture`: **not in the helper inventory** | Read and written by the music scripts (`start_music_usual_room`, `play_genre_room`, `play_artist_room`, `play_album_room_ma`); apparently the Room's current music mode | Room | Not located | Helper (by script reference only) | UNKNOWN (Owner review): possibly Audio & Media current state | WP-62 | Inventory gap: a helper that scripts depend on is not in the 2026-10-13 helper list | RC-7, RC-12 |
| 9 | `input_text.<room>_music_uri_<…>`: **not in the helper inventory** | Preset media URI per Room and music mode, read by `start_music_usual_room` | Room | Not located | Helper (by script reference only) | UNKNOWN (Owner review) | WP-62 | Inventory gap, as row 8 | RC-7 |
| 10 | `input_text.music_genre_uri_map` (1) | Static map from genre codes to media favourites | Household | Declared with its value in YAML configuration (static) | YAML configuration | None (Concierge media configuration, not a Core setting) | WP-60 | Kept in Concierge | RC-12 |
| 11 | `counter.music_genre_<genre>` (19) | Lifetime play counts per genre across all Rooms and sources | Household (not per Person) | Not observed | Counters, incremented by `automation.music_genre_observe_playback_all_sources` | None as a setting. Not a Person preference: no Person-scoped music helper exists | Person preferences (CAP-023, WP-62) would need their own contract | Must not be read as a Person's preference | RC-12 |
| 12 | `input_text.music_genre_determination` (1) | UNKNOWN PURPOSE (scratch or legacy) | UNKNOWN | Not observed | UNKNOWN | UNKNOWN (Owner review) | None | DO NOT REMOVE | None found |
| 13 | Person music preferences: no helper | Personal music preferences | Person | None exists | None | People Setup (preferences), once contracted | CAP-023, WP-62; People packages WP-20 to WP-25 | Nothing to migrate | RC-12 |
| 14 | `input_number.<light>_learned_brightness` (53, some spelled `brighness`, `learned_behavior` or with a numeric suffix) | Learned brightness per light (0 to 100 percent), set by an explicit adjustment or opt-in learning | Device (one light) | Not observed | Helpers. Written by `automation.lamp_profile_learn_on_use` and `script.learn_lighting_usual_room`; read by the Room lighting scripts | Device-scoped setting, reached from the Place that commissions the light (standard section 11, L-7). Never a Room setting | L-7; a Native-First assessment (Home Assistant's own light profiles are a candidate, not assessed) | Keyed by entity name, so a rename breaks the link. One possible duplicate is already flagged for Owner review | RC-2, RC-9 |
| 15 | `input_datetime.lamp_brightness_profile_last_updated` (1) | Time of the last brightness-learning write | Household | Not observed | Helper; same writers as row 14 | None (an audit timestamp) | None | None | None found |
| 16 | `input_number.<room>_lights` (1) | UNKNOWN PURPOSE; looks like a precursor of row 14 | UNKNOWN | Not observed | UNKNOWN | UNKNOWN (Owner review) | None | DO NOT REMOVE | None found |
| 17 | Lighting restore behaviour and colour temperature: no helper | Restore state and colour temperature defaults | Device | Not located | None found | Device-scoped setting (L-7) | L-7 | Nothing to migrate | RC-2 |
| 18 | Speaker routing: no helper | Which speaker answers in a Room | Room | Script logic: discovery by the Room's media players, a brand-name text match, a bathroom-like heuristic, and a hardcoded combined-living-area list | Script logic | Setup: Room Interaction, Spoken Response Output. **Core already holds this assignment** (WP-19 shows it on the Overview) | Concierge consuming Core's assignment (WP-60) | Concierge does not read Core's assignment yet: two sources until WP-60 | RC-3, RC-6 |
| 19 | Microphone routing: no helper | Which microphone listens in a Room | Room | Script logic: discovery of the Room's voice satellites | Script logic; each satellite's wake word is a native device entity (`select.<satellite>_wake_word`) | Setup: Room Interaction, Voice Input. **Core already holds this assignment.** The wake word stays a native device setting (Home Assistant First) | WP-60 | As row 18 | RC-1, RC-5 |
| 20 | Occupancy evidence: no helper | Whether a Room is occupied | Room (current state) | Script logic: the keystone script infers presence from the Room's entities | Script logic | Overview: Room Status (occupancy) and Activity & Evidence; Phase 2 (DL-215) | Occupancy-and-presence contract; Identity (WP-23) | Not a setting; nothing to migrate | RC-1 |
| 21 | `input_boolean.<room>_alarm_enabled` (4) | Per-Room alarm-clock enablement | Room | Not observed | Helpers; writer not observed (dashboard or manual) | UNKNOWN: no BehavesWell alarm contract (Owner review) | None governed | None decided | RC-11 |
| 22 | `input_boolean.alarm_<room>_ringing` (4) | Whether a Room's alarm is ringing now | Room (current state) | Not observed | Helpers; writers mostly not observed | UNKNOWN (Owner review) | None governed | None decided. A recorded defect: the alarm chime script never plays its chime | RC-11 |
| 23 | Four legacy `input_boolean` toggles (daily lights, bedtime, good morning, good night) | UNKNOWN PURPOSE; no in-scope reader or writer | UNKNOWN | Not observed | UNKNOWN | UNKNOWN (Owner review) | None | DO NOT REMOVE | None found |

**Totals:** rows 1, 3 to 5, 7, 10 to 12, 14 to 16 and 21 to 23 account for all 116 helpers of the
2026-10-13 inventory (12 + 12 + 1 + 1 + 2 + 1 + 19 + 1 + 53 + 1 + 1 + 4 + 4 + 4 = 116). Rows 8 and 9 are
helpers that scripts reference but the inventory does not list. Rows 2, 6, 13 and 17 to 20 are settings
the standard names that have no helper at all.

## 3. Findings for the Owner

1. **Inventory gap.** Three helper families that scripts read or write are missing from the
   2026-10-13 helper inventory: `<room>_music_posture`, `<room>_music_uri_<…>` and
   `<room>_shade_mode`. The last is existence-checked by `concierge_bedtime`. Refreshing the helper
   inventory by read-only observation would close this gap; it needs its own authorization.
2. **Two posture name patterns** (row 7). The single-writer `room_posture_<room>` and a
   `<room>_posture` written by the goodnight and good-morning scripts. Which is current is UNKNOWN.
3. **Learned versus default.** Rows 1 and 14 hold learned values, not configured defaults. A Core
   default must not silently replace a learned value, and vice versa. The Room defaults contract (L-5)
   has to decide the relationship.
4. **Settings with no helper.** Speech volume, resume behaviour, speaker and microphone routing, and
   occupancy live in script logic (rows 2, 6, 18 to 20). For speaker and microphone routing, Core
   already holds the governed assignment (Room Interaction). Concierge still discovers its own, so
   there are two sources until Concierge consumes Core's (WP-60).
5. **Nothing here is a Person preference** (rows 11 and 13). The genre counters are household-wide.

## 4. Use in WP-19

Phase 1 of WP-19 shows **none** of these helpers. The Place Overview presents only Core's own Room
configuration and Home Assistant's reported state. This inventory is the input for the deferred Phase 2
sections: Room Posture, Audio & Media, Room health and device defaults (DL-215). Each will use its
authoritative source under an approved contract. No helper becomes a Foundation authority.
