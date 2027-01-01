"""Music that follows a Person from Room to Room (WP-62; DL-312, #257).

Synthetic Rooms, devices and Music Assistant only.
"""

# The fixtures are imported by name and used as arguments.
# ruff: noqa: F811

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.helpers import area_registry as ar
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.htbw import conversation, music_requests, room_presence
from custom_components.htbw.assist_requests import Asker, Result
from custom_components.htbw.concierge_profiles import FollowAfter, person_key, profiles
from custom_components.htbw.music_follow import where_they_went
from custom_components.htbw.music_requests import following_view
from custom_components.htbw.request_history import requests_made
from custom_components.htbw.room_presence import DETECTED_NOBODY, Reading
from custom_components.htbw.websocket import (
    COMMAND_FOLLOW_STOP,
    COMMAND_OVERVIEW_GET,
    COMMAND_PLAYLIST_GET,
    COMMAND_PLAYLIST_SAVE,
)

from .test_assist import ALEX, SAM, _call, _ok, _permit, house  # noqa: F401
from .test_music import DEN, STUDY, Music, _merge, _study, music  # noqa: F401
from .test_room_volumes import sound  # noqa: F401
from .test_tracker_evidence import AREA_SENSOR, WATCH, _tracked
from .test_tracker_evidence import _choose as _allow
from .test_voice_recognition import BAG, BAG_ROOM, _move, _second

FOLLOWING = 'The music will follow you. Say "Leave it here" when it should stay.'


@dataclass
class Walk:
    """Alex, with a watch and a bag in the Den, where music plays."""

    music: Music
    study: str
    freezer: FrozenDateTimeFactory

    @property
    def followed(self) -> Any:
        return self.music.sound.house.entry.runtime_data.followed

    def carry(self, room: str | None, *sensors: str) -> None:
        """Take both devices there, or only these; None: they lose their Room."""
        for sensor in sensors or (AREA_SENSOR, BAG_ROOM):
            if room is None:
                self.music.hass.states.async_set(sensor, "unknown")
            else:
                _move(self.music.sound.house, sensor, room)

    async def wait(self, seconds: float) -> None:
        for _ in range(int(seconds // 5)):
            self.freezer.tick(5)
            async_fire_time_changed(self.music.hass)
            await self.music.hass.async_block_till_done()

    @property
    def moves(self) -> int:
        return sum(name == "transfer_queue" for name, _ in self.music.did)

    def arrived(self, left: str = DEN, now: str = STUDY) -> None:
        """Music Assistant reports the move."""
        self.music.state(left, "idle", active_queue=None)
        self.music.queue(now)


@pytest.fixture
async def walk(music: Music, freezer: FrozenDateTimeFactory) -> Walk:
    study = await _study(music)
    home = music.sound.house
    _tracked(home.hass, ALEX)
    _second(home, ALEX, WATCH)
    made = Walk(music, study, freezer)
    made.carry("Den")
    assert (await _allow(home.alex, "very_high", ALEX))["success"]
    assert (await _allow(home.alex, "high", ALEX, BAG))["success"]
    music.queue(DEN, media_title="Song")
    return made


async def test_it_follows_there_and_back(walk: Walk) -> None:
    """BW-REQ-2661: once their devices agree for a while, and until it is told to stay."""
    assert (await walk.music.den("Have the music follow me")).text == FOLLOWING
    await walk.wait(60)
    assert walk.moves == 0
    walk.carry("Study")
    await walk.wait(10)
    assert walk.moves == 0
    await walk.wait(5)
    assert walk.moves == 1
    moved = walk.music.last("transfer_queue")
    assert moved["source_player"] == DEN and moved["entity_id"] in (STUDY, [STUDY])
    walk.arrived()
    walk.carry("Den")
    await walk.wait(20)
    assert walk.moves == 2
    walk.arrived(STUDY, DEN)
    assert (await walk.music.den("Leave it here")).text == "The music stays in the Den."
    await walk.music.hass.async_block_till_done()
    made = requests_made(walk.music.sound.house.entry)
    assert [(m["act"], m["followed"]) for m in made] == [
        ("follow", False),
        ("moved", True),
        ("moved", True),
        ("stay", False),
    ]
    assert {m["person"] for m in made} == {ALEX} and made[0]["what"] == "Song"
    assert walk.followed.clock is None
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == 2


async def test_it_waits_out_what_devices_lose_or_mistake(walk: Walk) -> None:
    """BW-REQ-2662: a moment without a Room, one stray Room, and devices that disagree."""
    await walk.music.den("Follow me with the music")
    walk.carry("Study")
    await walk.wait(5)
    walk.carry("Den")
    await walk.wait(30)
    walk.carry(None)
    await walk.wait(120)
    assert walk.moves == 0
    walk.carry("Study", BAG_ROOM)  # Only the bag says so.
    await walk.wait(40)
    assert walk.moves == 0
    walk.carry("Den", AREA_SENSOR)  # The watch is more reliable, and is still here.
    await walk.wait(200)
    assert walk.moves == 0
    walk.carry("Study", AREA_SENSOR)
    walk.carry("Den", BAG_ROOM)  # The bag was left behind.
    await walk.wait(115)
    assert walk.moves == 0
    await walk.wait(15)
    assert walk.moves == 1


def _reading(name: str, room: str | None, reliability: str, group: str | None = None) -> Reading:
    return Reading(ALEX, name, room, None, False, reliability, group or name)


def test_how_long_it_waits() -> None:
    """BW-REQ-2662, BW-REQ-2674: by the level their page says for where they probably are."""
    chosen = FollowAfter(20, 30, 180)

    def _went(*devices: Reading) -> tuple[str, float] | None:
        return where_they_went(
            ALEX,
            devices,
            lambda room: "both" if room in {"a", "b"} else room,
            chosen,
            dt_util.utcnow(),
        )

    assert _went() is None
    assert _went(_reading("x", None, "high")) is None
    assert _went(_reading("x", "c", "very_high")) == ("c", 30), "one alone is Moderate at most"
    same = (_reading("x", "c", "high", "one"), _reading("y", "c", "low", "one"))
    assert _went(*same) == ("c", 30), "two trackers of one device are one"
    assert _went(_reading("x", "c", "high"), _reading("y", "c", "very_high")) == ("c", 20)
    unknown = [replace(_reading(n, "c", "high"), group=None) for n in ("x", "y")]
    assert _went(*unknown) == ("c", 30), "not known to be two devices"
    assert _went(_reading("x", "a", "high"), _reading("y", "b", "high")) == ("both", 20)
    assert _went(_reading("x", "a", "very_high"), _reading("y", "c", "high")) == ("both", 180)
    assert _went(_reading("x", "a", "high"), _reading("y", "c", "high")) is None
    assert _went(_reading("x", "c", "low")) == ("c", 180)
    assert _went(replace(_reading("x", "c", "high"), switching=True)) == ("c", 180)


def test_times_chosen_by_number_of_devices_are_kept() -> None:
    """BW-REQ-2674: what was saved before the levels is High and Moderate."""
    old = {
        "persona": None,
        "minor_instructions": None,
        "voice": None,
        "changed": {"at": "2026-01-01T00:00:00+00:00", "actor": "user"},
        "follow_after": {"several": 20, "one": 60},
    }
    held = profiles({"concierge": {"people": {ALEX: old}}})[person_key(ALEX)]
    assert held.follow == FollowAfter(20, 60, 120)
    with pytest.raises(ValueError):
        profiles({"concierge": {"people": {ALEX: {**old, "follow_after": {"one": 60}}}}})


async def test_each_person_chooses_how_soon(walk: Walk) -> None:
    """BW-REQ-2674: on their own page, kept through a restart, and never for Guest."""
    house = walk.music.sound.house
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX}
    view = await _ok(house.alex, {"type": COMMAND_PLAYLIST_GET, "person_id": ALEX})
    assert view["follow_after"] == {"high": 10, "moderate": 45, "low": 120}
    assert 20 in view["follow_choices"]
    sooner = {"high": 10, "moderate": 20, "low": 120}
    assert (await _ok(house.alex, {**save, "follow_after": sooner}))["follow_after"] == sooner
    for wrong in (
        {**save, "follow_after": {**sooner, "moderate": 7}},
        {**save, "follow_after": None},
    ):
        assert not (await _call(house.alex, wrong))["success"]
    guest = {"type": COMMAND_PLAYLIST_SAVE, "person_id": None}
    assert not (await _call(house.sam, {**guest, "follow_after": sooner}))["success"]
    assert "follow_after" not in await _ok(
        house.sam, {"type": COMMAND_PLAYLIST_GET, "person_id": None}
    )
    seen = await _ok(house.alex, {"type": COMMAND_OVERVIEW_GET, "subject": f"person:{ALEX}"})
    made = [c for i in seen["activity"]["items"] for c in i["changes"]]
    waits = [(c["field"], c["before"], c["after"]) for c in made if "follow_" in c["field"]]
    assert waits == [("follow_moderate", 45, 20)]
    # Only the watch names a Room: 20 seconds instead of 45.
    await walk.music.den("Have the music follow me")
    walk.carry(None, BAG_ROOM)
    walk.carry("Study", AREA_SENSOR)
    await walk.wait(20)
    assert walk.moves == 0
    await walk.wait(5)
    assert walk.moves == 1
    assert await house.hass.config_entries.async_reload(house.entry.entry_id)
    await house.hass.async_block_till_done()
    view = await _ok(house.alex, {**save, "uri": None})
    assert view["follow_after"] == sooner
    first = {"high": 10, "moderate": 45, "low": 120}
    assert (await _ok(house.alex, {**save, "follow_after": first}))["follow_after"] == first


async def test_it_does_not_come_where_music_plays(
    walk: Walk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2663: it says so there once, and comes when that music ends."""
    said: list[tuple[Any, ...]] = []

    async def _say(*_: Any, area_id: str, satellite_id: str, text: str) -> bool:
        said.append((area_id, text))
        return True

    monkeypatch.setattr(music_requests, "async_say_first", _say)
    await walk.music.den("Have the music follow me")
    walk.music.queue(STUDY)
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == 0
    assert said == [(walk.study, "Music is already playing here, so I left yours where it was.")]
    walk.music.state(STUDY, "idle", active_queue=None)
    await walk.wait(5)
    assert walk.moves == 1


async def test_what_ends_it(walk: Walk) -> None:
    """BW-REQ-2664: stopping, other music, moving it, silence, and no device any more."""
    den = walk.music.den

    async def _again() -> None:
        walk.music.queue(DEN)
        assert (await den("Have the music follow me")).text == FOLLOWING
        assert walk.followed.clock is not None

    await _again()
    await den("Stop the music")
    assert not walk.followed.people
    await _again()
    walk.music.genres = ["Jazz"]
    await den("Play jazz")
    assert not walk.followed.people
    await _again()
    await den("Move this music to the study")
    assert not walk.followed.people
    await _again()
    walk.music.state(DEN, "paused", active_queue="queue")
    walk.carry("Study")
    await walk.wait(300)
    assert walk.followed.people and walk.moves == 1, "paused music waits, and stays"
    walk.carry("Den")
    walk.music.state(DEN, "idle", active_queue=None)
    await walk.wait(50)
    assert walk.followed.people
    await walk.wait(20)
    assert not walk.followed.people


async def test_devices_no_longer_allowed_end_it(walk: Walk) -> None:
    """BW-REQ-2664, BW-REQ-2665."""
    den, house = walk.music.den, walk.music.sound.house
    await den("Have the music follow me")
    for tracker in (WATCH, BAG):
        assert (await _allow(house.alex, None, ALEX, tracker))["success"]
    await walk.wait(5)
    assert not walk.followed.people
    assert "I need a watch or phone" in (await den("Have the music follow me")).text


async def test_when_it_cannot_follow(walk: Walk) -> None:
    """BW-REQ-2661, BW-REQ-2665: it says why, and takes music only where they may play it."""
    den, house = walk.music.den, walk.music.sound.house
    ask = "Have the music follow me"

    async def _as(asker: Asker, text: str = ask) -> Any:
        return await music_requests.async_music_by_words(house.hass, house.entry, asker, text)

    assert "know who you are" in (await _as(Asker(area_id=house.den))).text
    assert "not sure enough" in (await _as(Asker(ALEX, voice=True, band="low"))).text
    assert (await den("Leave it here")).result is Result.UNKNOWN
    assert "isn't following anybody" in (await den("Stop following me")).text
    walk.music.state(DEN, "idle", active_queue=None)
    assert (await den(ask)).text == "I don't see any music playing that could follow you."
    walk.music.state(DEN, "playing", active_queue=None)
    walk.music.sound.set("playing", 0.4)
    assert "started from a phone" in (await den(ask)).text
    walk.music.sound.set("idle", 0.4)
    walk.music.queue(DEN)
    walk.music.queue(STUDY)
    assert "more than one room" in (await _as(Asker(ALEX, house.users["alex"]))).text
    walk.music.state(STUDY, "idle", active_queue=None)
    assert (await _as(Asker(ALEX, house.users["alex"]))).text == FOLLOWING
    # Somebody else in the Den may let it stay, and can't have it follow them too.
    walk.followed.people[SAM] = walk.followed.people.pop(ALEX)
    walk.followed.people[SAM].person_id = SAM
    assert "already following somebody else" in (await den(ask)).text
    assert (await den("Leave it here")).text == "The music stays in the Den."
    await den(ask)
    walk.music.fails = {"transfer_queue"}
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == 1, "a move that failed isn't tried over and over"
    walk.music.fails = set()
    walk.carry("Den")
    await walk.wait(20)
    await _permit(house.sam, "music", ["household"], [], placements={"music": "home"})
    assert "can't change the music" in (await den(ask)).text
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == 1, "they may no longer choose the music"


async def test_a_device_left_behind_and_a_place_without_a_speaker(
    walk: Walk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2662, BW-REQ-2663: an empty Room doesn't call the music."""
    await walk.music.den("Have the music follow me")
    monkeypatch.setattr(
        room_presence,
        "_detected",
        lambda _h, _e, _u, _t, room: DETECTED_NOBODY if room == walk.study else None,
    )
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == 0
    walk.carry("Kitchen")
    await walk.wait(60)
    assert walk.moves == 0 and walk.followed.people


async def test_rooms_merged_are_one_place(walk: Walk) -> None:
    """BW-REQ-2661: walking on inside a Merged Place moves nothing."""
    await walk.music.den("Have the music follow me")
    assert ar.async_get(walk.music.hass).async_get_area(walk.study) is not None
    merged = await _merge(walk.music, walk.study)
    await walk.music.hass.async_block_till_done()
    did = walk.moves
    walk.music.queue(DEN)
    walk.carry("Study")
    await walk.wait(60)
    assert walk.moves == did
    assert walk.followed.people[ALEX].place_id == merged


async def test_a_look_that_fails_is_tried_again(
    walk: Walk, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """BW-REQ-2664: nothing ends because one look failed; unloading ends it."""
    await walk.music.den("Have the music follow me")
    with monkeypatch.context() as broken:
        broken.setattr("custom_components.htbw.music_follow.person_devices", lambda *_: 1 / 0)
        await walk.wait(5)
    assert "couldn't follow somebody" in caplog.text
    walk.carry("Study")
    await walk.wait(20)
    assert walk.moves == 1
    walk.followed.stop()
    assert walk.followed.clock is None and not walk.followed.people


async def test_their_own_page_says_it_and_stops_it(walk: Walk) -> None:
    """BW-REQ-2671 to BW-REQ-2673: what follows, a pending move, and Stop; only for them."""
    house = walk.music.sound.house
    alex, sam = house.users["alex"], house.users["sam"]

    def _page(user: Any = alex) -> Any:
        return following_view(house.hass, house.entry, user, ALEX)

    assert _page() is None
    assert await _ok(house.alex, {"type": COMMAND_FOLLOW_STOP}) == {"stays_in": None}
    await walk.music.den("Have the music follow me")
    await walk.wait(5)
    assert _page() == {"state": "here", "in": "the Den", "to": None}
    assert _page(sam) is None, "nobody else is told, an administrator neither"
    walk.carry("Study")
    await walk.wait(5)
    assert _page() == {"state": "pending", "in": "the Den", "to": "the Study"}
    walk.music.state(DEN, "paused", active_queue="queue")
    await walk.wait(5)
    assert _page()["state"] == "paused"
    walk.music.queue(DEN)
    walk.music.queue(STUDY)
    await walk.wait(20)
    assert _page() == {"state": "busy", "in": "the Den", "to": "the Study"}
    assert await _ok(house.sam, {"type": COMMAND_FOLLOW_STOP}) == {"stays_in": None}
    assert walk.followed.people, "nobody else's music is stopped"
    assert await _ok(house.alex, {"type": COMMAND_FOLLOW_STOP}) == {"stays_in": "the Den"}
    assert not walk.followed.people and _page() is None
    await house.hass.async_block_till_done()
    last = requests_made(house.entry)[-1]
    assert (last["act"], last["person"], last["voice"]) == ("stay", ALEX, False)


async def test_their_page_says_when_it_cannot_come(walk: Walk) -> None:
    """BW-REQ-2672: a move that fails isn't called pending, until they go somewhere else."""
    house = walk.music.sound.house
    await walk.music.den("Have the music follow me")
    with pytest.MonkeyPatch.context() as patch:

        async def _no(*_args: Any, **_more: Any) -> bool:
            return False

        patch.setattr(music_requests, "async_move", _no)
        walk.carry("Study")
        await walk.wait(20)
    view = following_view(house.hass, house.entry, house.users["alex"], ALEX)
    assert view == {"state": "stays", "in": "the Den", "to": "the Study"}
    walk.carry("Den")
    await walk.wait(5)
    view = following_view(house.hass, house.entry, house.users["alex"], ALEX)
    assert view == {"state": "here", "in": "the Den", "to": None}


async def test_assist_uses_the_room_they_are_probably_in(
    walk: Walk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-319: instead of asking which, when it is High; otherwise it still asks."""
    home = walk.music.sound.house
    walk.music.genres = ["Jazz"]
    walk.carry("Study")
    assert (await home.say("Play jazz", "alex")).text == "Playing Jazz in the Study."
    assert (await home.say("Play jazz in the den", "alex")).text == "Playing Jazz in the Den."
    # What plays is still told for every Place.
    walk.music.queue(DEN, media_title="Song")
    walk.music.queue(STUDY, media_title="Other")
    told = (await home.say("What's playing?", "alex")).text
    assert "Den" in told and "Study" in told
    # Only their own devices, and only while they agree.
    for who in ("sam", "tablet"):
        assert (await home.say("Play jazz", who)).text != "Playing Jazz in the Study."
    walk.carry("Den", BAG_ROOM)
    assert (await home.say("Play jazz", "alex")).text == "Which room do you mean?"
    walk.carry(None)
    assert (await home.say("Play jazz", "alex")).text == "Which room do you mean?"
    # The AI source is told too, so it needn't ask.
    walk.carry("Study")
    monkeypatch.setattr(
        conversation.BehavesWellAssistant, "_agent", lambda *_: "conversation.synthetic"
    )
    await home.say("Tell me a joke", "alex")
    assert home.told is not None and "probably in the Study" in home.told
