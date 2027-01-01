"""A Room's Resume, Duck and Announce volumes, and answers on its speaker (DL-300; #256, #257).

Synthetic speakers that do what Home Assistant's media_player actions say, and nothing else.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import homeassistant.components
import pytest
from homeassistant.components import conversation
from homeassistant.components.media_player import MediaPlayerEntityFeature
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.htbw import conversation as conversation_module
from custom_components.htbw import room_audio, room_volumes
from custom_components.htbw.const import STORE_TRUTH
from custom_components.htbw.learned_behavior import (
    Learning,
    apply_learning,
    learned_behavior,
    learning_for,
)
from custom_components.htbw.room_volumes import RoomVolumeError, Volumes
from custom_components.htbw.websocket import (
    COMMAND_OVERVIEW_GET,
    COMMAND_PLACE_PRESENCE,
    COMMAND_PLACE_VOLUME_SET,
    COMMAND_PLACES_GET,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .test_assist import (  # noqa: F401
    AGENT,
    House,
    Pipeline,
    _call,
    _ok,
    _permit,
    assistants,
    house,
)

SPEAKER, SECOND, SATELLITE = (
    "media_player.den_speaker",
    "media_player.den_second",
    "assist_satellite.den",
)
ANNOUNCES = int(MediaPlayerEntityFeature.MEDIA_ANNOUNCE | MediaPlayerEntityFeature.VOLUME_SET)
_SPEAKER_ROLES = ("spoken_response_output", "music")
STARTS = {"resume": None, "duck": 50, "announce": 40}


@dataclass
class Sound:
    """The Den's speakers, and every action they were asked for."""

    house: House
    did: list[tuple[str, str, Any]] = field(default_factory=list)
    fails: bool = False

    @property
    def hass(self) -> HomeAssistant:
        return self.house.hass

    def set(self, state: str, level: float | None, speaker: str = SPEAKER, **more: Any) -> None:
        """What the speaker reports, as when somebody uses it."""
        held = self.hass.states.get(speaker)
        attributes = dict(held.attributes) if held is not None else {}
        self.hass.states.async_set(
            speaker,
            state,
            {**attributes, "supported_features": ANNOUNCES, "volume_level": level, **more},
            context=Context(user_id=self.house.users["alex"].id),
        )

    def level(self, speaker: str = SPEAKER) -> float:
        state = self.hass.states.get(speaker)
        assert state is not None
        value: float = state.attributes["volume_level"]
        return value

    async def satellite(self, state: str) -> None:
        self.hass.states.async_set(SATELLITE, state)
        await self.hass.async_block_till_done()

    async def later(self, seconds: float) -> None:
        async_fire_time_changed(self.hass, dt_util.utcnow() + timedelta(seconds=seconds))
        await self.hass.async_block_till_done()

    async def ask(self, text: str = "What's the temperature?") -> Any:
        """Say it to the Den's voice assistant; what it is given to say."""
        result = await conversation.async_converse(
            self.hass, text, None, Context(), "en", AGENT, None, SATELLITE
        )
        return result

    async def volumes(self, client: Any = None) -> Any:
        place = {"type": COMMAND_PLACES_GET, "area_id": self.house.den}
        return (await _ok(client or self.house.sam, place))["volumes"]

    async def change(self, volume: str, value: int, client: Any = None) -> dict[str, Any]:
        return await _call(
            client or self.house.sam,
            {
                "type": COMMAND_PLACE_VOLUME_SET,
                "area_id": self.house.den,
                "volume": volume,
                "value": value,
            },
        )


def _add(hass: HomeAssistant, entity_id: str, area_id: str | None, platform: str) -> None:
    domain, name = entity_id.split(".")
    registry = er.async_get(hass)
    registry.async_get_or_create(domain, platform, name, suggested_object_id=name)
    registry.async_update_entity(entity_id, area_id=area_id)


@pytest.fixture
async def sound(
    house: House,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> Sound:
    """The Den has one chosen speaker and a voice assistant that uses BehavesWell."""
    hass = house.hass
    made = Sound(house)
    _add(hass, SPEAKER, house.den, "synthetic")
    _add(hass, SATELLITE, house.den, "synthetic")
    made.set("idle", 0.4)
    hass.states.async_set(SATELLITE, "idle")

    async def _volume(call: ServiceCall) -> None:
        made.did.append(("volume", call.data["entity_id"], call.data["volume_level"]))
        state = hass.states.get(call.data["entity_id"])
        assert state is not None
        made.set(state.state, call.data["volume_level"], call.data["entity_id"])

    async def _play(call: ServiceCall) -> None:
        if made.fails:
            raise HomeAssistantError("no")
        made.did.append(("play", call.data["entity_id"], dict(call.data)))

    hass.services.async_register("media_player", "volume_set", _volume)
    hass.services.async_register("media_player", "play_media", _play)
    await _ok(house.sam, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    await _permit(house.sam, "media", ["household"], ["household"], placements={"media": "place"})
    await _permit(house.sam, "temperature", ["household", "guest"], [])
    await _ok(
        house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": house.den,
            "vocabulary": [{"name": "Speaker", "capability": "media", "entity_ids": [SPEAKER]}],
        },
    )
    assistants(hass, monkeypatch, [Pipeline("ours", "Home", AGENT, tts_voice="calm")])
    tts = ModuleType("homeassistant.components.tts")
    tts.ATTR_VOICE = "voice"  # type: ignore[attr-defined]
    tts.generate_media_source_id = (  # type: ignore[attr-defined]
        lambda _h, text, **kw: f"{kw['engine']}|{kw['language']}|{kw['options']}|{text}"
    )
    monkeypatch.setitem(__import__("sys").modules, tts.__name__, tts)
    await hass.async_block_till_done()
    made.did.clear()
    return made


# Seeing and changing them --------------------------------------------------------------------


async def test_whoever_may_control_the_speaker_changes_its_volumes(sound: Sound) -> None:
    """BW-REQ-2614: three volumes per Room, changed in place, by permission alone."""
    den = sound.house.den
    assert await sound.volumes() == {
        "available": True,
        "can_control": True,
        **STARTS,
    }
    changed = await sound.change("resume", 35, sound.house.alex)
    assert changed["result"]["resume"] == 35
    assert (await sound.change("duck", 101))["error"]["code"] == "invalid_volume"
    assert (await sound.change("loud", 10))["error"]["code"] == "invalid_format"
    assert (await sound.change("duck", 0))["success"]
    # The same value again is no change, so nothing is recorded.
    assert (await sound.change("duck", 0))["success"]
    history = room_volumes.volume_history(sound.house.entry, den)
    assert [(h["volume"], h["was"], h["now"], h["learned"]) for h in history] == [
        ("resume", None, 35, False),
        ("duck", 50, 0, False),
    ]
    # Somebody whose role may only view sees them; a shared screen is Guest and sees none.
    await _permit(sound.house.sam, "media", ["household"], [])
    assert (await sound.volumes(sound.house.alex))["can_control"] is False
    assert (await sound.change("duck", 20))["error"]["code"] == "not_authorized"
    assert await sound.volumes(sound.house.tablet) is None
    assert sound.did == [], "changing a volume here never changes the speaker"


async def test_a_place_without_a_speaker_has_no_volumes(sound: Sound) -> None:
    """BW-REQ-2614: no speaker, or speakers used elsewhere: nothing is offered or changed."""
    await _permit(
        sound.house.sam, "media", ["household"], ["household"], placements={"media": "ignore"}
    )
    assert await sound.volumes() is None
    # An ignored capability permits nothing, whatever the role.
    assert (await sound.change("duck", 20))["error"]["code"] == "not_authorized"
    await _permit(
        sound.house.sam, "media", ["household"], ["household"], placements={"media": "place"}
    )
    missing = {"type": COMMAND_PLACE_VOLUME_SET, "volume": "duck", "value": 5}
    answer = await _call(sound.house.sam, {**missing, "area_id": "nowhere"})
    assert answer["error"]["code"] == "no_speaker"


async def test_unreadable_volumes_are_said_to_be_and_never_replaced(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2614: a malformed record is neither read in part nor written over."""
    entry, den = sound.house.entry, sound.house.den
    stores = entry.runtime_data.stores
    for broken in ({den: {"duck": 5}}, []):
        await stores.async_commit(STORE_TRUTH, lambda c, b=broken: c.__setitem__("room_volumes", b))
        assert await sound.volumes() == {"available": False}
        assert (await sound.change("duck", 20))["error"]["code"] == "volumes_unavailable"
        with pytest.raises(ValueError, match="volumes"):
            room_volumes.volume_history(entry, den)
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert sound.did == []
    await stores.async_commit(STORE_TRUTH, lambda c: c.pop("room_volumes"))
    monkeypatch.setattr(
        type(entry.runtime_data.stores),
        "async_commit",
        lambda *_a: _result(False),
    )
    assert (await sound.change("duck", 20))["error"]["code"] == "not_saved"


async def _result(verified: bool) -> Any:
    from types import SimpleNamespace  # noqa: PLC0415

    return SimpleNamespace(verified=verified)


async def test_activity_says_what_changed_and_not_who_else(sound: Sound) -> None:
    """BW-REQ-2531, BW-REQ-2615: each change and each learned level, with no name for others."""
    await sound.change("announce", 30, sound.house.alex)
    sound.set("playing", 0.4)
    sound.set("playing", 0.25)
    await sound.later(121)
    page = {"type": COMMAND_OVERVIEW_GET, "subject": f"place:{sound.house.den}"}

    async def _seen(client: Any) -> list[tuple[Any, ...]]:
        items = (await _ok(client, page))["activity"]["items"]
        return [
            (i["name"], i["actor"]["who"], i["basis"], i["changes"][0]["after"])
            for i in items
            if i["kind"] == "volume"
        ]

    assert await _seen(sound.house.sam) == [
        ("resume", "automatic", "volume_held", 25),
        ("announce", "someone", None, 30),
    ]
    assert (await _seen(sound.house.alex))[1] == ("announce", "you", None, 30)
    assert (await _ok(sound.house.tablet, page)).get("activity") is None


# Learning ------------------------------------------------------------------------------------


async def test_a_volume_that_holds_while_music_plays_is_learned(sound: Sound) -> None:
    """BW-REQ-2615: two minutes at first; an earlier level, or one that changes, isn't."""
    sound.set("playing", 0.4)
    await sound.later(200)
    assert (await sound.volumes())["resume"] is None, "the level it started with is no choice"
    sound.set("playing", 0.3)
    await sound.later(60)
    sound.set("playing", 0.2)
    await sound.later(119)
    assert (await sound.volumes())["resume"] is None
    await sound.later(121)
    assert (await sound.volumes())["resume"] == 20
    # Stopped before the time is up: not learned.
    sound.set("playing", 0.6)
    sound.set("paused", 0.6)
    await sound.later(200)
    # Another speaker isn't this Room's.
    sound.set("playing", 0.1, SECOND)
    sound.set("playing", 0.9, SECOND)
    await sound.later(200)
    assert (await sound.volumes())["resume"] == 20


async def test_the_household_decides_whether_and_when(sound: Sound) -> None:
    """BW-REQ-2615: on or off and the time, saved by an administrator and kept in history."""
    sam = sound.house.sam

    async def _learning() -> Any:
        view = await _ok(sam, {"type": COMMAND_SETTINGS_ROLES_GET})
        found = {f["function"]: f["learning"] for f in view["functions"]}
        assert found["temperature"] is None, "nothing to learn: no choice is offered"
        return found["media"]

    async def _save(client: Any, **choice: Any) -> dict[str, Any]:
        save = {"type": COMMAND_SETTINGS_ROLES_SAVE, "learning": {"media": choice}}
        return await _call(client, save)

    assert await _learning() == {"on": True, "minutes": 2}
    assert (await _save(sound.house.alex, on=False, minutes=2))["error"]["code"] == "unauthorized"
    assert (await _save(sam, on=True, minutes=0))["error"]["code"] == "invalid_settings"
    assert (await _save(sam, on=True, minutes=5))["success"]
    sound.set("playing", 0.4)
    sound.set("playing", 0.3)
    await sound.later(200)
    assert (await sound.volumes())["resume"] is None
    await sound.later(301)
    assert (await sound.volumes())["resume"] == 30
    # Turned off while a level waits: that one isn't learned either.
    sound.set("playing", 0.5)
    await sound.hass.async_block_till_done()
    assert (await _save(sam, on=False, minutes=5))["success"]
    await sound.later(400)
    sound.set("playing", 0.6)
    await sound.later(400)
    assert (await sound.volumes())["resume"] == 30
    assert await _learning() == {"on": False, "minutes": 5}
    home = (await _ok(sam, {"type": COMMAND_OVERVIEW_GET, "subject": "home"}))["activity"]
    fields = [(c["field"], c["before"], c["after"]) for i in home["items"] for c in i["changes"]]
    assert ("learning", True, False) in fields
    assert ("learning_minutes", 2, 5) in fields
    # It is still there, and BehavesWell Core still starts, after a restart.
    assert await sound.hass.config_entries.async_reload(sound.house.entry.entry_id)
    assert await _learning() == {"on": False, "minutes": 5}


async def test_what_the_next_start_could_not_read_is_never_saved(sound: Sound) -> None:
    """CR-2: refused before it is written, so a restart still works."""
    stores = sound.house.entry.runtime_data.stores
    held = stores.household.document
    with pytest.raises(ValueError, match="Unknown household sections"):
        await stores.async_commit("htbw.household", lambda content: content.update(other={}))
    assert stores.household.document == held
    assert await sound.hass.config_entries.async_reload(sound.house.entry.entry_id)


def test_a_malformed_choice_learns_nothing_and_is_never_changed() -> None:
    """BW-REQ-2615: read whole or not at all."""
    assert learned_behavior({}) == {"media": Learning(True, 2), "lighting": Learning(True, 2)}
    assert learning_for(None, "media") is None and learning_for({}, "covers") is None
    for broken in ([], {"media": {"on": "yes", "minutes": 2}}, {"media": 3}):
        content = {"learned_behavior": broken}
        assert learning_for(content, "media") is None
        with pytest.raises(ValueError, match="Malformed"):
            apply_learning(content, changes={}, actor="a", at="b")
    for bad in ({"covers": {"on": True, "minutes": 2}}, {"media": {"on": True}}):
        with pytest.raises(ValueError, match="Invalid"):
            apply_learning({}, changes=bad, actor="a", at="b")


async def test_an_open_page_is_told_a_learned_volume(sound: Sound) -> None:
    """BW-REQ-2614: with who is probably there, for whoever may see the volumes."""
    client, den = sound.house.alex, sound.house.den
    await client.send_json_auto_id({"type": COMMAND_PLACE_PRESENCE, "area_id": den})
    assert (await client.receive_json())["success"]
    first = (await client.receive_json())["event"]["volumes"]
    assert first["resume"] is None
    sound.set("playing", 0.3)
    sound.set("playing", 0.45)
    await sound.later(121)
    await sound.later(6)
    assert (await client.receive_json())["event"]["volumes"] == {**first, "resume": 45}


async def test_a_level_that_cannot_be_saved_is_not_learned(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2615: the next change counts; nothing else is disturbed."""

    async def _refuse(*_a: Any, **_k: Any) -> None:
        raise RoomVolumeError("not_saved")

    with monkeypatch.context() as patched:
        patched.setattr(room_volumes, "_write", _refuse)
        sound.set("playing", 0.4)
        sound.set("playing", 0.3)
        await sound.later(121)
    assert (await sound.volumes())["resume"] is None


# A Merged Place -------------------------------------------------------------------------------


async def test_a_merged_place_has_volumes_of_its_own(sound: Sound) -> None:
    """BW-REQ-2619, BW-REQ-2625: its Rooms' average until it is changed or learned there."""
    hass, sam, den = sound.hass, sound.house.sam, sound.house.den
    areas = ar.async_get(hass)
    floor = fr.async_get(hass).async_create("Synthetic Floor").floor_id
    study = areas.async_create("Study", floor_id=floor).id
    areas.async_update(den, floor_id=floor)
    await _ok(sam, {"type": "htbw/rooms/create", "area_id": study, "vocabulary": []})
    await sound.change("resume", 20)
    await sound.change("duck", 60)
    made = await _ok(
        sam, {"type": "htbw/merged_places/create", "area_ids": [den, study], "name": "Great Room"}
    )
    merged, entry = made["merged_id"], sound.house.entry
    # Only the Den has a Resume Volume; both have the others.
    assert room_volumes.room_volumes(entry, merged) == Volumes(20, 55, 40)
    change = {"type": COMMAND_PLACE_VOLUME_SET, "volume": "duck", "value": 25}
    await _ok(sam, {**change, "area_id": merged})
    assert room_volumes.room_volumes(entry, merged) == Volumes(20, 25, 40)
    sound.set("playing", 0.4)
    sound.set("playing", 0.3)
    await sound.later(121)
    assert room_volumes.room_volumes(entry, merged).resume == 30
    assert room_volumes.room_volumes(entry, den) == Volumes(20, 60, 40)
    assert room_volumes.room_volumes(entry, study) == Volumes()
    assert room_volumes.volume_history(entry, study) == [], "nothing was ever changed there"


# Lowered while somebody speaks ------------------------------------------------------------------


async def test_playing_music_drops_while_somebody_speaks_and_comes_back(sound: Sound) -> None:
    """BW-REQ-2617: 40 at 50 % is 20; never lowered twice, never learned, always put back."""
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert sound.level() == 0.2
    await sound.satellite("processing")
    await sound.satellite("listening")
    assert sound.level() == 0.2
    await sound.satellite("responding")
    await sound.satellite("idle")
    assert sound.level() == 0.4
    await sound.later(200)
    assert (await sound.volumes())["resume"] is None
    # Each limit ends it, however the device behaves.
    for state, limit in (("listening", 12), ("processing", 45), ("responding", 120)):
        await sound.satellite("listening")
        await sound.satellite(state)
        await sound.later(limit - 1)
        assert sound.level() == 0.2, state
        await sound.later(limit + 1)
        assert sound.level() == 0.4, state
        await sound.satellite("idle")
    # Nothing playing, or Duck at 0: nothing to lower.
    sound.did.clear()
    sound.set("paused", 0.4)
    await sound.satellite("listening")
    await sound.satellite("idle")
    await sound.change("duck", 0)
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    await sound.satellite("idle")
    assert sound.did == []


async def test_a_level_chosen_just_before_is_still_learned(sound: Sound) -> None:
    """BW-REQ-2615, BW-REQ-2617: speaking to the home doesn't undo somebody's choice."""
    sound.set("playing", 0.4)
    sound.set("playing", 0.3)
    await sound.hass.async_block_till_done()
    await sound.satellite("listening")
    assert sound.level() == 0.15
    await sound.satellite("idle")
    await sound.later(121)
    assert (await sound.volumes())["resume"] == 30


async def test_music_stopped_while_somebody_speaks_teaches_nothing(sound: Sound) -> None:
    """BW-REQ-2615: a level whose music ended before its time is not learned."""
    sound.set("playing", 0.4)
    sound.set("playing", 0.3)
    await sound.hass.async_block_till_done()
    await sound.satellite("listening")
    sound.set("idle", sound.level())
    await sound.satellite("idle")
    await sound.later(200)
    assert (await sound.volumes())["resume"] is None


async def test_a_volume_somebody_changes_meanwhile_is_left(sound: Sound) -> None:
    """BW-REQ-2617: what somebody sets while it is lowered is theirs."""
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    sound.set("playing", 0.7)
    await sound.satellite("idle")
    assert sound.level() == 0.7


async def test_speakers_playing_together_in_the_place_drop_together(sound: Sound) -> None:
    """BW-REQ-2617: the ones in this Place only, each from its own level."""
    office = next(a.id for a in ar.async_get(sound.hass).async_list_areas() if a.name == "Office")
    _add(sound.hass, SECOND, sound.house.den, "synthetic")
    _add(sound.hass, "media_player.office", office, "synthetic")
    sound.set("playing", 0.6, SECOND)
    sound.set("playing", 0.5, "media_player.office")
    group = [SPEAKER, SECOND, "media_player.office", "media_player.unknown"]
    sound.set("playing", 0.4, group_members=group)
    await sound.satellite("listening")
    assert (sound.level(), sound.level(SECOND), sound.level("media_player.office")) == (
        0.2,
        0.3,
        0.5,
    )
    await sound.satellite("idle")
    assert (sound.level(), sound.level(SECOND)) == (0.4, 0.6)


async def _two(sound: Sound, **choices: str) -> Any:
    """A television beside the Den's speaker, and what each is chosen for."""
    if er.async_get(sound.hass).async_get(SECOND) is None:
        _add(sound.hass, SECOND, sound.house.den, "synthetic")
        sound.set("idle", 0.6, SECOND)
    speakers = {"name": "Speaker", "capability": "media", "entity_ids": [SPEAKER, SECOND]}
    await _ok(
        sound.house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": sound.house.den,
            "vocabulary": [speakers],
            "selections": {role: [SPEAKER, SECOND] for role in choices},
            "defaults": {role: {"field": role, "id": s} for role, s in choices.items()},
        },
    )
    await sound.hass.async_block_till_done()
    sound.did.clear()
    sent = {"type": COMMAND_PLACES_GET, "area_id": sound.house.den}
    return await _ok(sound.house.sam, sent)


async def test_every_speaker_in_the_vocabulary_drops_and_one_answers(sound: Sound) -> None:
    """BW-REQ-2669, BW-REQ-2668: the television too; one speaker answers."""
    place = await _two(sound, spoken_response_output=SPEAKER)
    assert place["interaction"]["music"]["follows"] == "spoken_response_output"
    summary = place["room"]["functions"]
    assert summary["music"] == summary["spoken_response_output"]
    sound.set("playing", 0.4)
    sound.set("playing", 0.6, SECOND)
    await sound.satellite("listening")
    assert (sound.level(), sound.level(SECOND)) == (0.2, 0.3)
    assert _said(await sound.ask()) == ""
    assert [d[1] for d in sound.did if d[0] == "play"] == [SPEAKER]
    await sound.later(60)
    assert (sound.level(), sound.level(SECOND)) == (0.4, 0.6)
    await sound.satellite("idle")
    # Only the television plays.
    sound.set("idle", 0.4)
    await sound.satellite("listening")
    assert (sound.level(), sound.level(SECOND)) == (0.4, 0.3)
    await sound.satellite("idle")
    assert sound.level(SECOND) == 0.6
    # Its own level is never learned for the Room.
    sound.set("playing", 0.7, SECOND)
    await sound.later(3601)
    assert (await sound.volumes())["resume"] is None


async def test_speakers_in_the_vocabulary_drop_with_none_chosen(sound: Sound) -> None:
    """BW-REQ-2669: nothing chosen for answers: they drop, and the voice assistant answers."""
    place = await _two(sound)
    assert place["interaction"]["spoken_response_output"]["selected"] is None
    sound.set("playing", 0.6, SECOND)
    await sound.satellite("listening")
    assert sound.level(SECOND) == 0.3
    assert _said(await sound.ask()) != ""
    await sound.satellite("idle")
    assert sound.level(SECOND) == 0.6


async def test_one_speaker_known_twice_drops_once(sound: Sound) -> None:
    """BW-REQ-2669: its brand's entity and Music Assistant's are one speaker, with one volume."""
    await _two(sound, spoken_response_output=SPEAKER)
    registry = er.async_get(sound.hass)
    twin = registry.async_get_or_create(
        "media_player", "music_assistant", "den_second", suggested_object_id="den_second_music"
    ).entity_id
    speakers = {"name": "Speaker", "capability": "media", "entity_ids": [SPEAKER, SECOND, twin]}
    sound.set("playing", 0.6, SECOND)
    sound.set("playing", 0.6, twin)
    await _ok(
        sound.house.sam,
        {"type": "htbw/rooms/update", "area_id": sound.house.den, "vocabulary": [speakers]},
    )
    sound.did.clear()
    await sound.satellite("listening")
    await sound.satellite("processing")
    await sound.satellite("listening")
    assert sound.did == [("volume", SECOND, 0.3)]


async def test_music_has_a_speaker_of_its_own(sound: Sound) -> None:
    """BW-REQ-2667, BW-REQ-2668: its Resume Volume is learned there, and answers stay on theirs."""
    hass, entry, den = sound.hass, sound.house.entry, sound.house.den
    place = await _two(sound, spoken_response_output=SPEAKER, music=SECOND)
    chosen = {fn: place["interaction"][fn]["selected"]["id"] for fn in _SPEAKER_ROLES}
    assert chosen == dict(zip(_SPEAKER_ROLES, (SPEAKER, SECOND), strict=True))
    assert "follows" not in place["interaction"]["music"]
    assert room_volumes.place_speakers(hass, entry, den) == {SECOND: den}
    assert room_volumes.answer_speakers(hass, entry, den) == ([SPEAKER], None)
    assert _said(await sound.ask()) == ""
    assert [d[1] for d in sound.did if d[0] == "play"] == [SPEAKER]
    await sound.later(60)
    for speaker, level, learned in ((SPEAKER, 0.9, None), (SECOND, 0.5, 50)):
        sound.set("playing", 0.1, speaker)
        sound.set("playing", level, speaker)
        await sound.hass.async_block_till_done()
        await sound.later(3601)
        assert (await sound.volumes())["resume"] == learned
    # Taken out of the vocabulary, music is on the speaker for answers again.
    one = {"name": "Speaker", "capability": "media", "entity_ids": [SPEAKER]}
    await _ok(sound.house.sam, {"type": "htbw/rooms/update", "area_id": den, "vocabulary": [one]})
    assert room_volumes.place_speakers(hass, entry, den) == {SPEAKER: den}


async def test_nothing_stays_low_when_core_is_unloaded(sound: Sound) -> None:
    """BW-REQ-2617: a reload in the middle puts the volume back."""
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert await sound.hass.config_entries.async_unload(sound.house.entry.entry_id)
    await sound.hass.async_block_till_done()
    assert sound.level() == 0.4


# The answer -----------------------------------------------------------------------------------


def _said(result: Any) -> str:
    text: str = result.response.speech["plain"]["speech"]
    return text


async def test_the_answer_is_on_the_speaker_and_the_device_is_quiet(sound: Sound) -> None:
    """BW-REQ-2618: at the Announce Volume, in the assistant's voice; then as it was."""
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    await sound.satellite("processing")
    sound.did.clear()
    assert _said(await sound.ask()) == ""
    (volume, play) = sound.did
    assert volume == ("volume", SPEAKER, 0.4)
    assert play[0] == "play" and play[2]["announce"] is True
    assert play[2]["media_content_id"].startswith("tts.synthetic|en|{'voice': 'calm'}|")
    assert "71.5" in play[2]["media_content_id"] or "72" in play[2]["media_content_id"]
    # The device goes idle at once; the answer is still being said.
    sound.did.clear()
    await sound.satellite("idle")
    assert sound.did == []
    await sound.later(60)
    assert sound.did == [("volume", SPEAKER, 0.4)]


@pytest.mark.parametrize(
    ("platform", "extra"),
    [
        ("sonos", {"volume": 65}),
        ("music_assistant", {"announce_volume": 65, "use_pre_announce": False}),
    ],
)
async def test_where_an_announcement_has_its_own_volume_the_music_stays_low(
    sound: Sound, platform: str, extra: dict[str, Any]
) -> None:
    """BW-REQ-2618: the speaker's own volume isn't touched for the answer."""
    registry = er.async_get(sound.hass)
    registry.async_remove(SPEAKER)
    sound.hass.states.async_remove(SPEAKER)
    _add(sound.hass, SPEAKER, sound.house.den, platform)
    sound.set("playing", 0.4)
    await sound.change("announce", 65)
    await sound.satellite("listening")
    assert _said(await sound.ask()) == ""
    assert sound.level() == 0.2
    assert sound.did[-1][2]["extra"] == extra


async def test_the_device_answers_when_the_speaker_cannot(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2618: off, unable to announce, failing, or no voice: nothing goes unsaid."""
    sound.set("off", 0.4)
    assert "Den" in _said(await sound.ask())
    sound.set("idle", 0.4, supported_features=0)
    sound.hass.states.async_set(SPEAKER, "idle", {"volume_level": 0.4, "supported_features": 0})
    assert "Den" in _said(await sound.ask())
    sound.set("playing", 0.4)
    sound.fails = True
    await sound.satellite("listening")
    assert "Den" in _said(await sound.ask())
    await sound.satellite("responding")
    await sound.satellite("idle")
    assert sound.level() == 0.4
    sound.fails = False
    assistants(sound.hass, monkeypatch, [Pipeline("ours", "Home", AGENT, tts_engine=None)])
    assert "Den" in _said(await sound.ask())
    assistants(sound.hass, monkeypatch, [Pipeline("other", "Other", "conversation.other")])
    assert "Den" in _said(await sound.ask())
    assert not [d for d in sound.did if d[0] == "play"]


async def test_typed_requests_stay_on_the_screen_and_a_device_without_a_room_asks_itself(
    sound: Sound,
) -> None:
    """BW-REQ-2618: Assist on a screen is unchanged; with no Room there is no speaker to use."""
    typed = await sound.house.say("What's the temperature in the den?")
    assert "Den" in typed.text
    er.async_get(sound.hass).async_update_entity(SATELLITE, area_id=None)
    asked = await sound.ask()
    assert asked.continue_conversation and "room" in _said(asked).lower()
    assert sound.did == []


async def test_a_question_is_on_the_speaker_and_then_the_device_listens(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2683: the speaker asks; the device says a few words, because only then it listens."""
    steps: list[str] = []

    async def _asks(*_: Any, **__: Any) -> Any:
        return conversation_module._Said("Which one do you mean?", more=True)

    async def _wait(seconds: float) -> None:
        assert seconds > 0 and sound.did[-1][0] == "play"
        steps.append("waited")
        # While the speaker asks, what the device reports changes nothing.
        await sound.satellite("responding")

    monkeypatch.setattr(conversation_module.BehavesWellAssistant, "_async_answer", _asks)
    monkeypatch.setattr(room_audio, "_async_wait", _wait)
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    lowered = sound.level()
    assert lowered < 0.4
    await sound.satellite("processing")
    asked = await sound.ask()
    played = [d[2]["media_content_id"] for d in sound.did if d[0] == "play"]
    assert len(played) == 1 and played[0].endswith("|Which one do you mean?")
    assert steps == ["waited"] and asked.continue_conversation
    assert _said(asked) == "Go ahead."
    # The music isn't back before the reply, nor as loud as the question was; afterwards it is.
    assert sound.level() == lowered
    await sound.satellite("listening")
    assert sound.level() < 0.4
    await sound.satellite("idle")
    assert sound.level() == 0.4
    # With nothing playing there is nothing to lower.
    sound.set("idle", 0.3)
    await sound.ask()
    assert sound.level() == 0.4
    await sound.satellite("responding")
    await sound.satellite("idle")
    assert sound.level() == 0.3
    sound.set("playing", 0.4)
    # A device that never listens again leaves nothing low.
    await sound.satellite("listening")
    await sound.satellite("processing")
    await sound.ask()
    await sound.later(60)
    assert sound.level() == 0.4
    # When the speaker can't, the device asks all of it itself.
    sound.fails = True
    asked = await sound.ask()
    assert asked.continue_conversation and _said(asked) == "Which one do you mean?"


async def test_the_voice_is_that_of_the_devices_own_assistant(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2618: the assistant the device uses, by its own choice in Home Assistant."""
    hass = sound.hass
    device = er.async_get(hass).async_get(SATELLITE)
    assert device is not None

    made = dr.async_get(hass).async_get_or_create(
        config_entry_id=sound.house.entry.entry_id, identifiers={("synthetic", "den")}
    )
    registry = er.async_get(hass)
    registry.async_update_entity(SATELLITE, device_id=made.id)
    select = registry.async_get_or_create(
        "select", "synthetic", "den_assistant", device_id=made.id, translation_key="pipeline"
    ).entity_id
    first = Pipeline("first", "First", AGENT, tts_engine="tts.first")
    second = Pipeline("second", "Second", AGENT, tts_engine="tts.second")
    assistants(hass, monkeypatch, [first, second])
    for chosen, engine in (("Second", "tts.second"), ("preferred", "tts.first")):
        hass.states.async_set(select, chosen)
        assert _said(await sound.ask()) == ""
        assert sound.did[-1][2]["media_content_id"].startswith(engine)


def test_home_assistant_still_stays_quiet_for_an_empty_answer() -> None:
    """DL-175, DL-300 clause 6: a Home Assistant that changes this fails here first."""
    root = Path(homeassistant.components.__path__[0])
    pipeline = (root / "assist_pipeline/default_pipeline.py").read_text(encoding="utf-8")
    assert "if all_targets_in_satellite_area or tts_input.strip():" in pipeline
    assert "# Skip TTS\n                    current_stage = PipelineStage.END" in pipeline
    satellite = (root / "assist_satellite/entity.py").read_text(encoding="utf-8")
    idle = "if not self._run_has_tts:\n                self._set_state(AssistSatelliteState.IDLE)"
    assert idle in satellite
    assert room_audio.LISTEN_LIMIT == 12


async def test_a_speaker_that_goes_while_lowered_is_left_alone(sound: Sound) -> None:
    """DL-301: a removed speaker has no volume to put back, and doesn't stay held."""
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert sound.level() == 0.2
    sound.did.clear()
    sound.hass.states.async_remove(SPEAKER)
    await sound.satellite("idle")
    assert sound.did == []
    # Back again, it is lowered and restored as before.
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    await sound.satellite("idle")
    assert sound.level() == 0.4


async def test_a_long_answer_is_not_said_twice(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2618: some speakers report back only once all of it has been said."""
    monkeypatch.setattr(room_audio, "PLAY_LIMIT", 0.05)

    async def _slow(call: ServiceCall) -> None:
        sound.did.append(("play", call.data["entity_id"], dict(call.data)))
        await asyncio.sleep(0.3)

    sound.hass.services.async_register("media_player", "play_media", _slow)
    assert _said(await sound.ask()) == ""
    assert [d[0] for d in sound.did].count("play") == 1
    # A speaker that never reports back: the voice assistant says it after all.
    monkeypatch.setattr(room_audio, "_seconds", lambda _text: 0.0)
    assert _said(await sound.ask()) != ""


async def test_music_comes_back_as_soon_as_the_answer_is_over(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2618: a speaker that reports back once it has said it isn't waited for again."""
    er.async_get(sound.hass).async_remove(SPEAKER)
    sound.hass.states.async_remove(SPEAKER)
    _add(sound.hass, SPEAKER, sound.house.den, "music_assistant")
    monkeypatch.setattr(room_audio, "_seconds", lambda _text: 20.0)
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert _said(await sound.ask()) == ""
    await sound.satellite("idle")
    assert sound.level() == 0.2
    await sound.later(1)
    assert sound.level() == 0.4


async def test_time_already_spent_saying_it_counts(
    sound: Sound, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2618: another speaker may report back at once, or only afterwards."""
    monkeypatch.setattr(room_audio, "_seconds", lambda _text: 20.0)
    clock = [100.0]
    monkeypatch.setattr(room_audio, "monotonic", lambda: clock[0])
    sound.set("playing", 0.4)
    await sound.ask()
    sound.did.clear()
    await sound.later(10)
    assert sound.did == []  # Still being said.
    await sound.later(21)
    assert sound.did == [("volume", SPEAKER, 0.4)]

    async def _slow(_call: ServiceCall) -> None:
        clock[0] += 19

    sound.hass.services.async_register("media_player", "play_media", _slow)
    await sound.ask()
    sound.did.clear()
    await sound.later(2)
    assert sound.did == [("volume", SPEAKER, 0.4)]
