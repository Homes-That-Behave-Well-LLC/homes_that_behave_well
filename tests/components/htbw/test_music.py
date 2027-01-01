"""Music by request, a Merged Place's speakers as one, and My playlist (DL-301; #254, #256, #257).

A synthetic Music Assistant that does what its Home Assistant actions say: nothing here is real.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, State, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, MockModule, mock_integration

from custom_components.htbw import (
    conversation,
    music_picks,
    music_requests,
    music_source,
    room_audio,
    room_volumes,
    speaker_groups,
)
from custom_components.htbw.assist_requests import Asker, Reply, Result
from custom_components.htbw.assist_tools import HANDLING, BehavesWellAPI, Handling
from custom_components.htbw.const import STORE_TRUTH
from custom_components.htbw.music_words import (
    Act,
    MusicAsked,
    Pick,
    accepts,
    asks_another,
    read_music,
    read_pick,
)
from custom_components.htbw.policy_evaluation import CurrentIdentity, IdentityState
from custom_components.htbw.room_volumes import Volumes
from custom_components.htbw.websocket import (
    COMMAND_CONCIERGE_SAVE,
    COMMAND_HOME_PLAYING,
    COMMAND_OVERVIEW_GET,
    COMMAND_PLACE_PRESENCE,
    COMMAND_PLACES_GET,
    COMMAND_PLAYLIST_GET,
    COMMAND_PLAYLIST_SAVE,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
)

from .test_assist import ALEX, House, _call, _ok, _permit, _tool, house  # noqa: F401
from .test_room_volumes import SPEAKER, Sound, _add, _said, sound  # noqa: F401

DEN, STUDY = "media_player.den_music", "media_player.study_music"
STUDY_SPEAKER = "media_player.study_speaker"
ROOMS = {"den": "den", "kitchen": "kitchen", "dining room": "dining"}


# The words ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Play jazz", MusicAsked(Act.PLAY, "jazz", "jazz")),
        ("Play some jazz in the Den", MusicAsked(Act.PLAY, "jazz", "jazz", room="den")),
        ("play jazz music", MusicAsked(Act.PLAY, "jazz", "jazz music")),
        (
            "Play Stand By Me by Ben E. King next",
            MusicAsked(
                Act.PLAY,
                "Stand By Me",
                "Stand By Me by Ben E. King",
                artist="Ben E. King",
                enqueue="next",
            ),
        ),
        (
            "Play the album Kind of Blue by Miles Davis in the kitchen, please",
            None,
        ),
        (
            "Shuffle my dinner playlist",
            MusicAsked(
                Act.PLAY, "dinner", "my dinner playlist", "playlist", shuffle=True, named=True
            ),
        ),
        (
            "Play something by Adele",
            MusicAsked(Act.PLAY, "Adele", "something by Adele", "artist", named=True),
        ),
        ("Play my playlist here", MusicAsked(Act.MY_PLAYLIST, named=True)),
        ("Play my favorites", MusicAsked(Act.FAVORITES, named=True)),
        (
            "Play my playlist and shuffle it",
            MusicAsked(Act.MY_PLAYLIST, shuffle=True, named=True),
        ),
        ("Shuffle my playlist", MusicAsked(Act.MY_PLAYLIST, shuffle=True, named=True)),
        ("Play my playlist on shuffle", MusicAsked(Act.MY_PLAYLIST, shuffle=True, named=True)),
        (
            "Play my playlist in the dining room, and shuffle it",
            MusicAsked(Act.MY_PLAYLIST, room="dining", shuffle=True, named=True),
        ),
        (
            "Play my playlist shuffled in the dining room",
            MusicAsked(Act.MY_PLAYLIST, room="dining", shuffle=True, named=True),
        ),
        ("Shuffle my favorites", MusicAsked(Act.FAVORITES, shuffle=True, named=True)),
        ("Play jazz and shuffle it", MusicAsked(Act.PLAY, "jazz", "jazz", shuffle=True)),
        ("Shuffle this playlist", MusicAsked(Act.SHUFFLE_ON, named=True)),
        ("Shuffle it", MusicAsked(Act.SHUFFLE_ON)),
        ("Play more like this", MusicAsked(Act.MORE_LIKE_THIS, named=True)),
        ("Stop", MusicAsked(Act.STOP)),
        ("Pause the music in the dining room", MusicAsked(Act.PAUSE, room="dining", named=True)),
        ("Turn it up", MusicAsked(Act.LOUDER)),
        ("Set the volume to 35 percent", MusicAsked(Act.VOLUME, level=35, named=True)),
        ("Set the volume to 350", None),
        ("What's playing?", MusicAsked(Act.PLAYING, named=True)),
        (
            "Move this music from the den to the kitchen",
            MusicAsked(Act.MOVE, room="kitchen", origin="den", named=True),
        ),
        ("Move the music to the moon", None),
        ("Move the music from the moon to the den", None),
        ("Start movie night", None),
        ("What's the temperature?", None),
        (
            "What was the last song played in the den?",
            MusicAsked(Act.LAST_PLAYED, room="den", named=True),
        ),
        ("What was the last song?", MusicAsked(Act.LAST_PLAYED, named=True)),
        (
            "What played last in the kitchen?",
            MusicAsked(Act.LAST_PLAYED, "", room="kitchen", named=True),
        ),
        *(
            (said, MusicAsked(Act.PLAYED_BEFORE, named=True))
            for said in (
                "What song was playing before this?",
                "What was the song that played before this one?",
                "What was the last song before this one?",
                "What played just before this song?",
                "What did we listen to before this?",
                "What was the previous song?",
            )
        ),
        (
            "What was the song before this one in the den?",
            MusicAsked(Act.PLAYED_BEFORE, room="den", named=True),
        ),
        ("What did we last listen to in here?", MusicAsked(Act.LAST_PLAYED, named=True)),
        ("What was the last thing?", None),
        ("What playing", None),
        ("What was the last thing we played?", MusicAsked(Act.LAST_PLAYED, named=True)),
        ("Play the last song", MusicAsked(Act.PREVIOUS, named=True)),
        ("Play", MusicAsked(Act.MUSIC, named=True)),
        ("Move the music here", MusicAsked(Act.MOVE, named=True)),
        ("Bring this music back here", MusicAsked(Act.MOVE, named=True)),
        (
            "Move the music from the den to this room",
            MusicAsked(Act.MOVE, origin="den", named=True),
        ),
        ("Move the music back to the den", MusicAsked(Act.MOVE, room="den", named=True)),
        ("Move the music to my shed", None),
        ("Play some music in the den", MusicAsked(Act.MUSIC, room="den", named=True)),
        ("Put on something", MusicAsked(Act.MUSIC, named=True)),
        ("Play music shuffled", MusicAsked(Act.MUSIC, shuffle=True, named=True)),
        ("Play the house playlist", MusicAsked(Act.HOUSE_PLAYLIST, named=True)),
        (
            "Shuffle the home playlist",
            MusicAsked(Act.HOUSE_PLAYLIST, shuffle=True, named=True),
        ),
        ("Have the music follow me", MusicAsked(Act.FOLLOW, named=True)),
        ("Follow me with the music", MusicAsked(Act.FOLLOW, named=True)),
        ("Take this music with me", MusicAsked(Act.FOLLOW, named=True)),
        (
            "Follow me with the music to the den",
            MusicAsked(Act.MOVE, room="den", named=True),
        ),
        ("Follow me with the music to the moon", None),
        ("Stop following me", MusicAsked(Act.UNFOLLOW, named=True)),
        ("Leave it here", MusicAsked(Act.UNFOLLOW)),
        ("Stay here", MusicAsked(Act.UNFOLLOW)),
        ("Let it stay here", MusicAsked(Act.UNFOLLOW)),
        ("Leave the music here", MusicAsked(Act.UNFOLLOW)),
        ("play some songs later", MusicAsked(Act.PLAY, "songs", "songs", enqueue="add")),
    ],
)
def test_what_is_asked_of_the_music(text: str, expected: MusicAsked | None) -> None:
    """DL-301: titles keep their own words, and only whole sentences are understood."""
    if text.startswith("Play the album"):
        asked = read_music(text, ROOMS)
        assert asked is not None and (asked.what, asked.kind, asked.artist, asked.room) == (
            "Kind of Blue",
            "album",
            "Miles Davis",
            "kitchen",
        )
        return
    assert read_music(text, ROOMS) == expected


@pytest.mark.parametrize("words", ["my playlist", "my play list", "my list"])
def test_their_playlist_by_its_short_names(words: str) -> None:
    """BW-REQ-2633: also as speech-to-text writes it; with an artist it is a song."""
    asked = read_music(f"Play {words}", {})
    assert asked is not None and (asked.act, asked.shuffle) == (Act.MY_PLAYLIST, False)
    mixed = read_music(f"Shuffle {words}", {})
    assert mixed is not None and (mixed.act, mixed.shuffle) == (Act.MY_PLAYLIST, True)
    song = read_music("Play my list by Adele", {})
    assert song is not None and (song.act, song.artist) == (Act.PLAY, "Adele")


# A synthetic Music Assistant ----------------------------------------------------------------


def _raw(kind: str, name: str, *artists: str, favorite: bool = False) -> dict[str, Any]:
    return {
        "media_type": kind,
        "uri": f"library://{kind}/{name}",
        "name": name,
        "favorite": favorite,
        "artists": [{"name": a} for a in artists],
    }


@dataclass
class Music:
    """What Music Assistant has, and what it was asked."""

    sound: Sound
    entry: MockConfigEntry
    found: list[dict[str, Any]] = field(default_factory=list)
    library: list[dict[str, Any]] = field(default_factory=list)
    genres: list[str] = field(default_factory=list)
    did: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    users: list[str | None] = field(default_factory=list)
    fails: set[str] = field(default_factory=set)
    players: dict[str, str] = field(default_factory=dict)
    removed: list[str] = field(default_factory=list)
    apart: set[str] = field(default_factory=set)
    busy: set[str] = field(default_factory=set)

    @property
    def hass(self) -> HomeAssistant:
        return self.sound.hass

    def state(self, player: str, state: str, level: float = 0.4, **more: Any) -> None:
        self.sound.set(state, level, player, **more)

    def queue(self, player: str, state: str = "playing", **more: Any) -> None:
        """It plays Music Assistant's own queue."""
        self.state(player, state, active_queue="queue", **more)

    def last(self, action: str) -> dict[str, Any]:
        return next(data for name, data in reversed(self.did) if name == action)

    async def say(self, text: str) -> str:
        return (await self.sound.house.say(text)).text

    async def den(self, text: str, act: Act | None = None, **more: Any) -> Any:
        """As somebody signed in, standing in the Den."""
        house = self.sound.house  # noqa: F811
        asker = Asker(ALEX, house.users["alex"], area_id=house.den)
        if act is not None:
            asked = MusicAsked(act, named=True, **more)
            return await music_requests.async_music(self.hass, house.entry, asker, asked)
        return await music_requests.async_music_by_words(self.hass, house.entry, asker, text)


class _Players:
    """Music Assistant's own player commands, past Home Assistant's."""

    def __init__(self, music: Music) -> None:
        self.music = music

    def get(self, player_id: str) -> Any:
        if player_id not in self.music.players:
            return None
        silent = self.music.apart | self.music.busy
        return SimpleNamespace(
            can_group_with=set() if player_id in silent else set(self.music.players) - silent,
            available=True,
            synced_to="another" if player_id in self.music.busy else None,
            group_members=[],
        )

    async def create_group_player(
        self, provider: str, name: str, members: list[str], dynamic: bool
    ) -> Any:
        if "create" in self.music.fails:
            raise RuntimeError("no")
        assert provider == "sync_group" and dynamic
        group_id = f"syncgroup_{len(self.music.removed) + len(self.music.players)}"
        self.music.did.append(("create", {"name": name, "members": members}))
        self.music.players[group_id] = name
        if "appear" not in self.music.fails:
            registry = er.async_get(self.music.hass)
            entity = registry.async_get_or_create(
                "media_player", "music_assistant", group_id, suggested_object_id=group_id
            )
            self.music.state(entity.entity_id, "off")
        return SimpleNamespace(player_id=group_id)

    async def remove_group_player(self, group_id: str) -> None:
        if "remove" in self.music.fails:
            raise RuntimeError("no")
        self.music.removed.append(group_id)
        del self.music.players[group_id]
        entity = er.async_get(self.music.hass).async_get_entity_id(
            "media_player", "music_assistant", group_id
        )
        if entity is not None:
            self.music.hass.states.async_remove(entity)
            er.async_get(self.music.hass).async_remove(entity)


@pytest.fixture
async def music(sound: Sound, monkeypatch: pytest.MonkeyPatch) -> Music:  # noqa: F811
    """The Den's speaker is Music Assistant's too, and the household may use the music."""
    hass, sam = sound.hass, sound.house.sam
    mock_integration(hass, MockModule("music_assistant"))
    entry = MockConfigEntry(domain="music_assistant", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    made = Music(sound, entry)

    async def _genres(**wanted: Any) -> list[Any]:
        if "genres" in made.fails:
            raise RuntimeError("no")
        return [SimpleNamespace(name=g, uri=f"library://genre/{g}") for g in made.genres]

    entry.runtime_data = SimpleNamespace(
        mass=SimpleNamespace(
            players=_Players(made), music=SimpleNamespace(get_library_genres=_genres)
        )
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "media_player", "music_assistant", "den_speaker", suggested_object_id="den_music"
    )
    made.players["den_speaker"] = "Den"
    made.state(DEN, "idle")

    def _plural(kind: str) -> str:
        return kind if kind == "radio" else f"{kind}s"

    def _action(name: str, answer: Callable[[ServiceCall], Any] | None = None) -> None:
        async def _do(call: ServiceCall) -> Any:
            made.did.append((name, dict(call.data)))
            made.users.append(call.context.user_id)
            if name in made.fails:
                raise HomeAssistantError("no")
            return answer(call) if answer is not None else None

        domain = (
            "media_player" if name.startswith(("media_", "join", "shuffle")) else "music_assistant"
        )
        hass.services.async_register(
            domain,
            name,
            _do,
            supports_response=SupportsResponse.ONLY if answer else SupportsResponse.NONE,
        )

    def _search(call: ServiceCall) -> dict[str, Any]:
        return {
            _plural(k): [i for i in made.found if i["media_type"] == k]
            for k in call.data["media_type"]
        }

    def _library(call: ServiceCall) -> dict[str, Any]:
        wanted = [i for i in made.library if i["media_type"] == call.data["media_type"]]
        if call.data.get("favorite"):
            wanted = [i for i in wanted if i["favorite"]]
        start = call.data.get("offset", 0)
        return {"items": wanted[start : start + call.data["limit"]]}

    _action("search", _search)
    _action("get_library", _library)
    for name in (
        "play_media",
        "transfer_queue",
        "join",
        "shuffle_set",
        "media_pause",
        "media_stop",
        "media_play",
        "media_next_track",
        "media_previous_track",
    ):
        _action(name)
    monkeypatch.setattr(speaker_groups, "_LOOK", 0.01)
    monkeypatch.setattr(speaker_groups, "_APPEARS", 0.03)
    await _ok(sam, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    await _permit(sam, "music", ["household"], ["household"], placements={"music": "home"})
    await hass.async_block_till_done()
    sound.did.clear()
    return made


# Playing --------------------------------------------------------------------------------------


async def test_music_starts_at_the_resume_volume_in_the_room_asked_from(music: Music) -> None:
    """BW-REQ-2631: what was asked for, on the Room's speaker, at the volume kept for it."""
    await music.sound.change("resume", 25)
    music.genres = ["Jazz"]
    reply = await music.den("Play jazz")
    assert reply.text == "Playing Jazz in the Den."
    assert music.sound.did == [("volume", SPEAKER, 0.25)]
    played = music.last("play_media")
    assert played["media_id"] == ["library://genre/Jazz"] and played["enqueue"] == "replace"
    assert played["entity_id"] in (DEN, [DEN])
    assert music.users[-1] == music.sound.house.users["alex"].id
    # Where music was playing already, the volume stays as it was.
    music.queue(DEN)
    music.sound.did.clear()
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Den."
    assert music.sound.did == []


async def test_an_unknown_resume_volume_changes_nothing(music: Music) -> None:
    """DL-301: nobody has set one and none was learned."""
    music.genres = ["Jazz"]
    await music.den("Play jazz in the den")
    assert music.sound.did == []


async def test_only_what_carries_the_words_is_played(music: Music) -> None:
    """BW-REQ-2632: a title before its parts, the very name before others, and never a guess."""
    music.found = [
        _raw("track", "Stand By Me", "Ben E. King"),
        _raw("album", "Blue", "Joni Mitchell"),
        _raw("album", "Kind Of Blue (Legacy)", "Miles Davis"),
        _raw("track", "Hello", "Adele"),
        {"media_type": "track", "uri": "", "name": "Broken"},
    ]
    assert (await music.den("Play Stand By Me")).text == (
        "Playing Stand By Me by Ben E. King in the Den."
    )
    assert "Kind Of Blue" in (await music.den("Play the album kind of blue by Miles Davis")).text
    assert music.last("search")["artist"] == "Miles Davis"
    assert (await music.den("Play hello")).text == "Playing Hello by Adele in the Den."
    missing = await music.den("Play Netflix by Nobody")
    assert missing.text == "I couldn't find Netflix by Nobody in your music."
    music.library = [_raw("playlist", "Dinner")]
    assert (await music.den("Shuffle my dinner playlist")).text == "Playing Dinner in the Den."
    assert music.last("play_media")["shuffle"] is True
    # Without the genre list its name is searched for.
    music.genres, music.fails = ["Blues"], {"genres"}
    music.found = [_raw("playlist", "Best of Blues", favorite=True)]
    assert (await music.den("Play blues")).text == "Playing Best of Blues in the Den."
    music.fails = {"search", "get_library", "genres"}
    assert "isn't answering" in (await music.den("Play blues")).text
    music.fails = {"play_media", "genres"}
    assert (await music.den("Play blues")).text == "I couldn't play that in the Den."


async def test_something_goes_behind_what_is_playing(music: Music) -> None:
    """DL-301: next or later, and at once where there is nothing to follow."""
    music.found = [_raw("track", "Hello", "Adele")]
    assert (await music.den("Play Hello next")).text == "Playing Hello by Adele in the Den."
    music.queue(DEN)
    assert (await music.den("Play Hello next")).text == "Hello by Adele plays next in the Den."
    assert music.last("play_media")["enqueue"] == "next"
    assert (await music.den("Play Hello later")).text == "Hello by Adele plays later in the Den."


async def test_their_own_music_needs_a_known_person(music: Music) -> None:
    """BW-REQ-2633, BW-REQ-0330, BW-REQ-0496: My playlist and favorites, as their own account."""
    house = music.sound.house  # noqa: F811
    hass, entry = music.hass, house.entry
    nobody = Asker(area_id=house.den)
    asked = MusicAsked(Act.MY_PLAYLIST, named=True)
    await _permit(house.sam, "music", ["household", "guest"], ["household", "guest"])
    await _permit(house.sam, "media", ["household", "guest"], ["household", "guest"])
    reply = await music_requests.async_music(hass, entry, nobody, asked)
    assert reply.result is Result.REFUSED and reply.identify
    unsure = Asker(ALEX, voice=True, area_id=house.den, band="low")
    assert music_requests._own(unsure) is not None  # noqa: SLF001
    assert "haven't chosen" in (await music.den("Play my playlist")).text
    music.library = [
        _raw("playlist", "Evening"),
        _raw("playlist", "calm"),
        _raw("track", "Hello", "Adele", favorite=True),
    ]
    get = {"type": COMMAND_PLAYLIST_GET, "person_id": ALEX}
    view = await _ok(house.alex, get)
    assert view["offered"] and view["playlist"] is None
    assert [c["name"] for c in view["choices"]] == ["calm", "Evening"]
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX}
    wrong = await _call(house.alex, {**save, "uri": "library://playlist/other"})
    assert wrong["error"]["code"] == "playlist_not_offered"
    view = await _ok(house.alex, {**save, "uri": "library://playlist/Evening"})
    assert view["playlist"] == {"uri": "library://playlist/Evening", "name": "Evening"}
    assert (
        await music.den("Play my playlist")
    ).text == "Playing your playlist, Evening, in the Den."
    assert "shuffle" not in music.last("play_media")
    await music.den("Play my playlist and shuffle it")
    assert music.last("play_media")["media_id"] == ["library://playlist/Evening"]
    assert music.last("play_media")["shuffle"] is True
    assert (await music.den("Play my favorites")).text == "Playing your favorites in the Den."
    assert music.last("play_media")["media_id"] == ["library://track/Hello"]
    assert music.users[-1] == house.users["alex"].id
    music.library = []
    assert "no favorite songs" in (await music.den("Play my favorites")).text
    music.fails = {"get_library"}
    assert "isn't answering" in (await music.den("Play my favorites")).text
    assert (await _ok(house.alex, get))["choices"] is None
    music.fails = set()
    assert (await _ok(house.alex, {**save, "uri": None}))["playlist"] is None
    # Somebody else's page is not theirs to read or change.
    for command in (get, {**save, "uri": None}):
        refused = await _call(house.alex, {**command, "person_id": "person.sam"})
        assert not refused["success"]


def test_who_picks_the_music() -> None:
    """DL-318: a pick is for the AI source; a surprise is BehavesWell's own."""
    rooms = {"den": "den"}
    for text in (
        "Pick something for me to listen to",
        "Please pick some music in the den",
        "Play something I like",
        "Find me something else to listen to",
        "Play something else",
    ):
        assert read_pick(text, rooms) is Pick.PLAY, text
        assert read_music(text, rooms) is None, text
    for text in ("What should I listen to?", "Recommend some music", "Suggest an album for me"):
        assert read_pick(text, rooms) is Pick.SUGGEST, text
    for text in ("Play something", "Play Something by the Beatles", "Play jazz", "Play music"):
        assert read_pick(text, rooms) is None, text
        assert read_music(text, rooms) is not None, text
    for text in ("Something else", "No, something else please", "Play another one"):
        assert asks_another(text) and read_music(text, rooms) is None, text
    assert not asks_another("Play something")
    for text in ("Yes", "Yes please", "OK", "Play it", "Yes, play that one", "Sure"):
        assert accepts(text, rooms) == (True, None), text
    assert accepts("Yes, in the den", rooms) == (True, "den")
    for text in ("No", "Play jazz", "Yes is a band", ""):
        assert not accepts(text, rooms)[0], text
    asked = read_music("Surprise me in the den", rooms)
    assert asked is not None and asked.act is Act.SURPRISE and asked.room == "den" and asked.named


async def test_a_surprise_is_a_genre_by_chance(music: Music) -> None:
    """DL-318: as the household's own "Surprise me" always did."""
    assert (await music.den("Surprise me")).text == "I couldn't find any genres in your music."
    music.genres = ["Jazz"]
    assert (await music.den("Surprise me")).text == "Playing Jazz in the Den."
    assert music.last("play_media")["media_id"] == ["library://genre/Jazz"]
    assert music.last("play_media")["shuffle"] is True
    music.fails = {"genres"}
    assert "isn't answering" in (await music.den("Surprise me")).text


async def test_what_they_like_is_shared_only_when_they_chose_it(music: Music) -> None:
    """DL-318: their own favorites and requests, for a known Person who chose it."""
    house = music.sound.house  # noqa: F811
    hass, entry = music.hass, house.entry
    alex = Asker(ALEX, house.users["alex"], area_id=house.den)
    music.library = [_raw("track", "Hello", "Adele", favorite=True), _raw("track", "Other", "X")]
    music.found = [_raw("track", "Skyfall", "Adele")]

    async def _about(asker: Asker, pick: Pick = Pick.PLAY) -> str:
        return await music_picks.async_about(hass, entry, asker, pick) or ""

    plain = await _about(alex)
    assert "music tool" in plain and "Hello" not in plain
    only_named = await _about(alex, Pick.SUGGEST)
    assert "suggest_music tool" in only_named and "Don't play it" in only_named
    get = {"type": COMMAND_PLAYLIST_GET, "person_id": ALEX}
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX, "share_taste": True}
    assert (await _ok(house.alex, get))["share_taste"] is False
    # Not an administrator's to see or choose for somebody else.
    assert "share_taste" not in await _ok(house.sam, get)
    assert not (await _call(house.sam, save))["success"]
    assert (await _ok(house.alex, save))["share_taste"] is True
    empty, music.library = music.library, []
    assert await _about(alex) == plain
    music.library = empty
    await music.den("Play Skyfall")
    await hass.async_block_till_done()
    told = await _about(alex)
    assert "Hello by Adele" in told and "Skyfall by Adele" in told and "Other" not in told
    assert music.users[-1] == house.users["alex"].id
    for other in (
        Asker(area_id=house.den, voice=True),
        Asker(ALEX, voice=True, area_id=house.den, band="low"),
        Asker("person.sam", house.users["sam"], area_id=house.den),
    ):
        assert await _about(other) == plain
    with pytest.MonkeyPatch.context() as broken:
        broken.setattr(music_picks, "requests_made", Mock(side_effect=ValueError))
        told = await _about(alex)
    assert "Hello by Adele" in told and "Skyfall" not in told
    with pytest.MonkeyPatch.context() as broken:
        broken.setattr(music_requests, "household_content", Mock(return_value={"concierge": 1}))
        assert music_requests.chosen_by(entry, alex) is None


async def test_what_is_playing_and_its_controls(music: Music) -> None:
    """DL-301: short words are about the music only while there is some."""
    assert (await music.den("stop")).result is Result.UNKNOWN
    assert (await music.den("What's playing?")).text == "I don't see any music playing in the Den."
    assert "Nothing is paused" in (await music.den("Play some music")).text
    music.queue(DEN, media_title="Hello", media_artist="Adele", media_content_id="spotify://1")
    assert (await music.den("What's playing?")).text == "Hello by Adele is playing in the Den."
    for text, action, said in (
        ("pause", "media_pause", "Paused in the Den."),
        ("next", "media_next_track", "Next one in the Den."),
        ("go back", "media_previous_track", "The one before in the Den."),
        ("stop the music", "media_stop", "Stopped in the Den."),
        ("shuffle on", "shuffle_set", "Shuffle is on in the Den."),
        ("stop shuffling", "shuffle_set", "Shuffle is off in the Den."),
    ):
        assert (await music.den(text)).text == said
        assert music.last(action)["entity_id"] in (DEN, [DEN])
    assert (await music.den("Play more like this")).text == "Playing more like this in the Den."
    assert music.last("play_media")["radio_mode"] is True
    music.fails = {"media_pause"}
    assert "couldn't do that" in (await music.den("pause")).text
    music.queue(DEN, "paused", media_title=None, media_artist=None)
    assert "doesn't say what" in (await music.den("What's playing?")).text
    # The speaker's own music, from a phone or another app.
    music.state(DEN, "playing", active_queue=None)
    music.sound.set("playing", 0.4)
    assert "can't tell" in (await music.den("Play more like this")).text
    # With one Place playing, nobody has to name it; with none, the home asks.
    asker = Asker(ALEX, music.sound.house.users["alex"])
    words, entry = music_requests.async_music_by_words, music.sound.house.entry
    assert (await words(music.hass, entry, asker, "pause")).text.endswith("couldn't do that.")
    music.state(DEN, "idle")
    music.sound.set("idle", 0.4)
    assert (await words(music.hass, entry, asker, "pause")).result is Result.UNKNOWN
    assert (await words(music.hass, entry, asker, "pause the music")).which_room
    assert (await words(music.hass, entry, asker, "play jazz")).which_room


async def test_stopped_music_goes_on_when_asked(music: Music) -> None:
    """DL-301: as paused music does, at the Resume Volume, while Music Assistant still has it."""
    await music.sound.change("resume", 25)
    music.queue(DEN, "idle", media_content_id="spotify://1")
    for text in ("Resume", "Play some music"):
        music.did.clear()
        music.sound.set("idle", 0.6)
        assert (await music.den(text)).text == "Playing again in the Den."
        assert music.last("media_play")["entity_id"] in (DEN, [DEN])
        assert music.sound.level() == 0.25
    # Other short words are still not about music that was stopped.
    assert (await music.den("pause")).result is Result.UNKNOWN
    # Nothing is left to go on with.
    music.queue(DEN, "idle", media_content_id=None)
    assert (await music.den("Resume")).result is Result.UNKNOWN
    assert "Nothing is paused" in (await music.den("Play some music")).text


async def test_another_speaker_in_the_room_is_stopped_too(music: Music) -> None:
    """DL-301: the household chose another speaker while this one played; it is still heard."""
    house = music.sound.house  # noqa: F811
    other = twin = "media_player.synthetic_amp"
    _add(music.hass, other, house.den, "music_assistant")
    music.players["synthetic_amp"] = "Synthetic Amp"
    music.state(other, "idle")
    speakers = [{"name": "Speakers", "capability": "media", "entity_ids": [SPEAKER, other]}]
    await _ok(
        house.sam, {"type": "htbw/rooms/update", "area_id": house.den, "vocabulary": speakers}
    )
    # Two speakers and none chosen: the one with music is found.
    music.queue(DEN, media_title="Hello")
    music.queue(twin, "idle")
    assert (await music.den("What's playing?")).text == "Hello is playing in the Den."
    assert (await music.den("Stop the music")).text == "Stopped in the Den."
    assert music.last("media_stop")["entity_id"] in (DEN, [DEN])
    # Both play: both are stopped.
    music.queue(twin)
    await music.den("Stop the music")
    assert set(music.last("media_stop")["entity_id"]) == {DEN, twin}
    # A television there has no music of Music Assistant's, so it isn't touched.
    music.state(DEN, "idle")
    music.state(twin, "playing", active_queue=None)
    music.did.clear()
    assert "no speaker to use in the Den" in (await music.den("Pause the music")).text
    assert music.did == []
    # With one of them chosen, new music there ends what the other still played.
    chosen = {"field": "spoken_response_output", "id": other}
    await _ok(
        house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": house.den,
            "selections": {"spoken_response_output": [SPEAKER, other]},
            "defaults": {"spoken_response_output": chosen},
        },
    )
    music.genres = ["Jazz"]
    music.queue(DEN)
    music.state(twin, "idle")
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Den."
    assert music.last("media_stop")["entity_id"] in (DEN, [DEN])
    assert music.last("play_media")["entity_id"] in (twin, [twin])


async def test_louder_and_quieter_are_kept_and_learned(music: Music) -> None:
    """DL-301: from what it was before it was lowered, and learned once it has held."""
    sound = music.sound  # noqa: F811
    entry = sound.house.entry
    sound.set("playing", 0.4)
    await sound.satellite("listening")
    assert sound.level() == 0.2
    assert (await music.den("turn it up")).text == "The volume in the Den is 50."
    await sound.satellite("idle")
    assert sound.level() == 0.5
    await sound.later(121)
    assert room_volumes.room_volumes(entry, sound.house.den).resume == 50
    await sound.later(10)
    assert (await music.den("quieter")).text == "The volume in the Den is 40."
    assert sound.level() == 0.4
    assert (await music.den("Set the volume to 5")).text == "The volume in the Den is 5."
    assert (await music.den("turn it down")).text == "The volume in the Den is 0."
    sound.set("playing", None)
    assert "can't change the volume" in (await music.den("turn it down")).text


async def test_both_permissions_are_needed(music: Music) -> None:
    """BW-REQ-2630: Music & Audio chooses the music, Media uses the speaker."""
    sam = music.sound.house.sam
    music.genres = ["Jazz"]
    await _permit(sam, "music", [], [])
    assert (await music.den("Play jazz")).result is Result.REFUSED
    music.queue(DEN, media_title="Hello")
    assert (await music.den("What's playing?")).result is Result.REFUSED
    assert (await music.den("pause")).text == "Paused in the Den."
    await _permit(sam, "music", ["household"], ["household"])
    await _permit(sam, "media", ["household"], [])
    assert (await music.den("Play jazz")).result is Result.REFUSED
    assert (await music.den("pause")).result is Result.REFUSED
    assert (await music.den("What's playing?")).text == "Hello is playing in the Den."


async def test_a_home_that_ignores_music_is_offered_none(music: Music) -> None:
    """BW-REQ-2629: not the words, the tool or the playlist card."""
    house = music.sound.house  # noqa: F811
    assert music_requests.offered(music.hass, house.entry)
    music.entry.mock_state(music.hass, ConfigEntryState.NOT_LOADED)
    assert not music_requests.offered(music.hass, house.entry)
    assert (await music.den("Play jazz")).result is Result.UNKNOWN
    assert (await music.den("", Act.PLAY, what="jazz")).result is Result.UNKNOWN
    view = await _ok(house.alex, {"type": COMMAND_PLAYLIST_GET, "person_id": ALEX})
    assert view == {"offered": False}
    for found in (
        music_source.async_search(music.hass, None, "x", ("track",)),  # type: ignore[arg-type]
        music_source.async_library(music.hass, None, "track"),  # type: ignore[arg-type]
    ):
        assert await found is None
    assert music_source.player_id(music.hass, "media_player.nowhere") is None


async def test_the_ai_source_uses_the_same_rules(music: Music) -> None:
    """DL-301: one tool, with Rooms by name."""
    house = music.sound.house  # noqa: F811
    hass = music.hass
    music.genres = ["Jazz"]
    handling = Handling(house.entry, Asker(ALEX, house.users["alex"], area_id=house.den))
    token = HANDLING.set(handling)
    try:
        api = await BehavesWellAPI(hass=hass, id="x", name="x").async_get_api_instance(None)  # type: ignore[arg-type]
        tool = next(t for t in api.tools if t.name == "htbw__music")
        ask = tool._async_reply  # type: ignore[attr-defined]  # noqa: SLF001
        assert (
            await ask(hass, {"action": "play", "what": "jazz"})
        ).text == "Playing Jazz in the Den."
        assert (await ask(hass, {"action": "play"})).text == "What should it play?"
        assert "How loud" in (await ask(hass, {"action": "volume"})).text
        loud = await ask(hass, {"action": "volume", "volume": 30, "room": "the Den"})
        assert loud.text == "The volume in the Den is 30."
        assert "no room called" in (await ask(hass, {"action": "pause", "room": "Moon"})).text
        assert "Which room" in (await ask(hass, {"action": "move"})).text
    finally:
        HANDLING.reset(token)


# What is said (DL-302) ------------------------------------------------------------------------

TALK = {"say": True, "music": True, "room": True, "first": False}


@dataclass
class Talk:
    """Alex, known by voice in the Den, and what the Den's speaker was given to say."""

    music: Music
    waited: list[float] = field(default_factory=list)
    band: str = "high"

    async def choose(self, **more: bool) -> None:
        view = await _ok(
            self.music.sound.house.alex,
            {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX, "talk": {**TALK, **more}},
        )
        assert view["talk"] == {**TALK, **more}

    async def hear(self, text: str) -> str:
        """Everything spoken, in order; the voice assistant itself must stay quiet."""
        self.music.sound.did.clear()
        assert _said(await self.music.sound.ask(text)) == ""
        return " ".join(
            d[2]["media_content_id"].rsplit("|", 1)[1]
            for d in self.music.sound.did
            if d[0] == "play"
        )


@pytest.fixture
async def talk(music: Music, monkeypatch: pytest.MonkeyPatch) -> Talk:
    made = Talk(music)

    def _recognize(*_: Any) -> Any:
        identity = CurrentIdentity(IdentityState.KNOWN, ALEX, made.band)
        return SimpleNamespace(clear=False, identity=identity, match="high", devices=True, why=None)

    async def _wait(seconds: float) -> None:
        # Nothing plays until it has been said.
        assert all(name != "play_media" for name, _ in music.did)
        made.waited.append(seconds)

    monkeypatch.setattr(conversation, "recognize_speaker", _recognize)
    monkeypatch.setattr(room_audio, "_async_wait", _wait)
    music.genres = ["Jazz"]
    return made


@pytest.mark.parametrize(
    ("chosen", "play", "after", "volume", "pause"),
    [
        (
            {},
            "Playing Jazz in the Den.",
            "Jazz plays next in the Den.",
            "The volume in the Den is 30.",
            "Paused in the Den.",
        ),
        (
            {"room": False},
            "Playing Jazz.",
            "Jazz plays next.",
            "The volume is 30.",
            "Paused.",
        ),
        (
            {"music": False},
            "Playing in the Den.",
            "That plays next in the Den.",
            "The volume in the Den is 30.",
            "Paused in the Den.",
        ),
        (
            {"music": False, "room": False},
            "Playing.",
            "That plays next.",
            "The volume is 30.",
            "Paused.",
        ),
        ({"say": False}, "", "", "", ""),
    ],
)
async def test_as_much_is_said_as_they_chose(  # noqa: PLR0913
    talk: Talk, chosen: dict[str, bool], play: str, after: str, volume: str, pause: str
) -> None:
    """DL-302: about the music, and never about a problem or a question."""
    await talk.choose(**chosen)
    assert await talk.hear("Play jazz") == play
    talk.music.queue(DEN)
    assert await talk.hear("Play jazz next") == after
    assert await talk.hear("Set the volume to 30") == volume
    assert await talk.hear("Pause the music") == pause
    assert talk.waited == []
    assert "couldn't find" in await talk.hear("Play Nothing Like It")
    talk.music.queue(DEN, media_title="Hello")
    assert await talk.hear("What's playing?") == "Hello is playing in the Den."


async def test_their_playlist_is_named_without_the_room(talk: Talk) -> None:
    """DL-302: the words still make a sentence."""
    talk.music.library = [_raw("playlist", "Evening")]
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX, "uri": "library://playlist/Evening"}
    await _ok(talk.music.sound.house.alex, save)
    await talk.choose(room=False)
    assert await talk.hear("Play my playlist") == "Playing your playlist, Evening."
    await talk.choose()
    assert await talk.hear("Play my playlist") == "Playing your playlist, Evening, in the Den."


async def test_the_music_waits_for_the_announcement(talk: Talk) -> None:
    """DL-302: said once, then the music at its own volume, and nothing over it."""
    sound = talk.music.sound  # noqa: F811
    await sound.change("resume", 25)
    await talk.choose(first=True)
    assert await talk.hear("Play jazz") == "Playing Jazz in the Den."
    assert len(talk.waited) == 1 and 3 < talk.waited[0] < 6
    assert talk.music.last("play_media")["media_id"] == ["library://genre/Jazz"]
    assert sound.level() == 0.25
    await sound.later(60)
    assert sound.level() == 0.25
    # Stopped music goes on the same way.
    talk.music.did.clear()
    talk.music.queue(DEN, "idle", media_content_id="library://track/Hello")
    assert await talk.hear("Resume the music") == "Playing again in the Den."
    assert len(talk.waited) == 2
    # What goes wrong afterwards is still said.
    talk.music.did.clear()
    talk.music.state(DEN, "idle", active_queue=None, media_content_id=None)
    talk.music.fails = {"play_media"}
    assert "couldn't play that" in await talk.hear("Play jazz")
    # Where nothing is said there is nothing to wait for.
    talk.music.fails = set()
    talk.music.did.clear()
    await talk.choose(first=True, say=False)
    assert await talk.hear("Play jazz") == ""
    assert len(talk.waited) == 3


async def test_a_pick_is_said_once_and_before_the_music(
    talk: Talk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-319: however many tries the AI source needs; and "something else" is another pick."""
    home = talk.music.sound.house
    monkeypatch.setattr(
        conversation.BehavesWellAssistant, "_agent", lambda *_: "conversation.synthetic"
    )
    tries = ["Nothing Like It", "jazz"]

    async def _act(_agent: str, _text: str) -> str:
        for what in tries:
            await _tool(home, "music", action="play", what=what)
        return "I found Jazz, said by the AI."

    home.act = _act
    await talk.hear("Something else")
    assert "pick music for them" not in (home.told or ""), "nothing was picked before"
    talk.music.did.clear()
    await talk.choose(first=True, room=False)
    heard = "I found Jazz. I think you may like it."
    assert await talk.hear("Pick something for me to listen to") == heard
    await _ok(
        home.alex,
        {
            "type": COMMAND_CONCIERGE_SAVE,
            "person_id": ALEX,
            "changes": {"by_name": True, "preferred_name": "Lex"},
        },
    )
    talk.music.did.clear()
    assert await talk.hear("Something else") == f"Lex, {heard}"
    assert home.told is not None and "pick music for them" in home.told
    talk.music.did.clear()
    await talk.choose(say=False)
    assert await talk.hear("Something else") == ""


async def test_a_suggestion_is_asked_about_and_remembered(
    talk: Talk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-320: the voice device listens again, and exactly what was suggested is played."""
    home, sound = talk.music.sound.house, talk.music.sound  # noqa: F811
    assistant = conversation.BehavesWellAssistant
    monkeypatch.setattr(assistant, "_agent", lambda *_: "conversation.synthetic")
    clock = [1000.0]
    monkeypatch.setattr(home.hass.loop, "time", lambda: clock[0], raising=False)
    other = {**_raw("track", "Cheek to Cheek", "Ella"), "uri": "library://track/ella"}
    meant = {**_raw("track", "Cheek to Cheek", "Fred Astaire"), "uri": "library://track/fred"}
    talk.music.found = [other, meant]

    async def _act(_agent: str, text: str) -> str:
        if "joke" in text:
            return "Here is one."
        missing = await _tool(home, "suggest_music", what="Nothing Like It")
        assert "There's no Nothing Like It" in missing["say"]
        given = {"what": "Cheek to Cheek", "artist": "Fred Astaire", "why": "You like swing."}
        return str((await _tool(home, "suggest_music", **given))["say"])

    home.act = _act

    async def _ask() -> None:
        talk.music.did.clear()
        said = await sound.ask("What should I listen to?")
        assert said.continue_conversation and _said(said) == "Go ahead."
        assert sound.did[-1][2]["media_content_id"].endswith(
            "|You may like Cheek to Cheek by Fred Astaire. You like swing. Shall I play it?"
        )
        assert all(name != "play_media" for name, _ in talk.music.did)

    for answer in ("Yes", "Play it", "Play Cheek to Cheek", "Play Cheek to Cheek by Fred Astaire"):
        await _ask()
        await talk.hear(answer)
        assert talk.music.last("play_media")["media_id"] == ["library://track/fred"], answer
    # Another artist's, or anything else, is what it says.
    await talk.hear("Play Cheek to Cheek by Ella")
    assert talk.music.last("play_media")["media_id"] == ["library://track/ella"]
    # "Yes" is an answer only to what was said last; the name counts for a while.
    await _ask()
    await talk.hear("Tell me a joke")
    talk.music.did.clear()
    await talk.hear("Yes")
    assert all(name != "play_media" for name, _ in talk.music.did)
    await talk.hear("Play Cheek to Cheek")
    assert talk.music.last("play_media")["media_id"] == ["library://track/fred"]
    clock[0] += 601
    await talk.hear("Play Cheek to Cheek")
    assert talk.music.last("play_media")["media_id"] == ["library://track/ella"]
    # Where the home no longer uses music there is nothing to play.
    await _ask()
    item = music_source.Item("track", "library://track/fred", "Cheek to Cheek")
    with pytest.MonkeyPatch.context() as off:
        off.setattr(music_requests, "offered", lambda *_: False)
        entry = home.entry
        assert music_requests.suggested(home.hass, entry, "Yes", item, just_now=True) is None


async def test_an_announcement_that_cannot_be_played_holds_nothing_up(talk: Talk) -> None:
    """DL-302: the music starts, and the voice assistant says it itself."""
    await talk.choose(first=True)
    talk.music.sound.fails = True
    said = _said(await talk.music.sound.ask("Play jazz"))
    assert said == "Playing Jazz in the Den." and talk.waited == []
    assert talk.music.last("play_media")


async def test_everybody_else_hears_and_reads_all_of_it(
    talk: Talk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-302: signed in, not known well enough, or about another Room."""
    await talk.choose(say=False)
    assert (await talk.music.den("Play jazz")).aloud is None
    assert await talk.music.sound.house.say("Play jazz in the den", "alex")
    house = talk.music.sound.house  # noqa: F811
    reading = await house.say("Play jazz in the den", "alex")
    assert reading.text == "Playing Jazz in the Den."
    await _study(talk.music)
    assert await talk.hear("Play jazz in the study") == "Playing Jazz in the Study."
    await _permit(house.sam, "music", ["household", "guest"], ["household", "guest"])
    await _permit(house.sam, "media", ["household", "guest"], ["household", "guest"])
    talk.band = "low"
    assert await talk.hear("Play jazz") == "Playing Jazz in the Den."
    talk.band = "high"

    def _broken(_content: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(music_requests, "profiles", _broken)
    assert await talk.hear("Play jazz") == "Playing Jazz in the Den."


async def _as_guest(heard: Talk, **chosen: Any) -> dict[str, Any]:
    """Guest may use the music, with these choices, and the voice isn't known well enough."""
    sam = heard.music.sound.house.sam
    await _permit(sam, "music", ["household", "guest"], ["household", "guest"])
    await _permit(sam, "media", ["household", "guest"], ["household", "guest"])
    heard.band = "low"
    view: dict[str, Any] = await _ok(
        sam, {"type": COMMAND_PLAYLIST_SAVE, "person_id": None, **chosen}
    )
    return view


async def test_guests_choices_are_for_anybody_not_known(talk: Talk) -> None:
    """DL-303: what is said, as Guest chose; a known Person's own choices stay theirs."""
    await talk.choose(music=False)
    await _as_guest(talk, talk={**TALK, "room": False})
    assert await talk.hear("Play jazz") == "Playing Jazz."
    # The short word that isn't recognized.
    talk.music.queue(DEN, "idle", media_content_id="library://track/Hello")
    assert await talk.hear("Resume") == "Playing again."
    talk.music.queue(DEN, "idle", media_content_id=None)
    await _as_guest(talk, talk={**TALK, "say": False})
    assert await talk.hear("Play jazz") == ""
    assert "couldn't find" in await talk.hear("Play Nothing Like It")
    talk.band = "high"
    assert await talk.hear("Play jazz") == "Playing in the Den."


async def test_play_music_plays_the_house_playlist_or_their_own(talk: Talk) -> None:
    """DL-303: Guest's for anybody not known or without one, and paused music goes on."""
    music = talk.music
    alex = music.sound.house.alex
    await music.sound.change("resume", 25)
    assert "Nothing is paused" in (await music.den("Play music")).text
    assert "No house playlist" in (await music.den("Play the house playlist")).text
    music.library = [_raw("playlist", "Evening"), _raw("playlist", "House")]
    view = await _as_guest(talk, uri="library://playlist/House")
    assert view["playlist"] == {"uri": "library://playlist/House", "name": "House"}
    # Chosen from what the home itself may use, not from what the administrator has.
    assert music.users[-1] is None
    said = "Playing the house playlist, House, in the Den."
    for text in ("Play music", "Play something", "Play the house playlist"):
        music.did.clear()
        assert await talk.hear(text) == said
        # Once it has been said, at the Announce Volume, the music has its own again.
        await music.sound.later(60)
        assert music.sound.level() == 0.25
        assert music.last("play_media")["media_id"] == ["library://playlist/House"]
    await talk.hear("Shuffle the house playlist")
    assert music.last("play_media")["shuffle"] is True
    # Nobody's own is ever played for somebody who isn't known.
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": ALEX}
    await _ok(alex, {**save, "uri": "library://playlist/Evening"})
    assert await talk.hear("Play music") == said
    assert "Evening" not in await talk.hear("Play my playlist")
    talk.band = "high"
    assert await talk.hear("Play music") == "Playing your playlist, Evening, in the Den."
    await _ok(alex, {**save, "uri": None})
    assert await talk.hear("Play music") == said
    # After Stop, "Play music" starts afresh and "Resume" goes on; paused music just goes on.
    music.queue(DEN, "idle", media_content_id="library://track/Hello")
    assert await talk.hear("Play music") == said
    assert await talk.hear("Resume") == "Playing again in the Den."
    music.queue(DEN, "paused", media_content_id="library://track/Hello")
    assert await talk.hear("Play music") == "Playing again in the Den."


async def test_guests_music_is_an_administrators_and_is_kept(
    talk: Talk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-303: nobody else reads or changes it; a malformed record plays nothing."""
    house = talk.music.sound.house  # noqa: F811
    talk.music.library = [_raw("playlist", "House")]
    await _as_guest(talk, uri="library://playlist/House", talk={**TALK, "first": True})
    # Guest's page names what was changed, not "Guest" again (DL-307).
    seen = await _ok(house.sam, {"type": COMMAND_OVERVIEW_GET, "subject": "guest"})
    made = [c for i in seen["activity"]["items"] for c in i["changes"]]
    assert {c["field"] for c in made} >= {"house_playlist", "music_first"}
    assert {c["name"] for c in made} == {None}
    for command in (
        {"type": COMMAND_PLAYLIST_GET, "person_id": None},
        {"type": COMMAND_PLAYLIST_SAVE, "person_id": None, "uri": None},
    ):
        assert not (await _call(house.alex, command))["success"]
    assert await talk.music.hass.config_entries.async_reload(house.entry.entry_id)
    await talk.music.hass.async_block_till_done()
    view = await _ok(house.sam, {"type": COMMAND_PLAYLIST_GET, "person_id": None})
    assert view["playlist"]["name"] == "House" and view["talk"]["first"] is True

    def _broken(*_: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(music_requests, "_chosen", _broken)
    talk.music.did.clear()
    assert "Nothing is paused" in (await talk.music.den("Play music")).text
    assert all(name != "play_media" for name, _ in talk.music.did)


async def test_music_moved_here_is_said_as_they_chose(talk: Talk) -> None:
    """DL-302: only for the Place they are in."""
    await _study(talk.music)
    talk.music.queue(STUDY)
    await talk.choose(room=False, first=True)
    assert await talk.hear("Move the music from the study to the den") == "The music is now here."
    assert len(talk.waited) == 1
    talk.music.state(DEN, "idle")
    talk.music.queue(DEN)
    talk.music.state(STUDY, "idle", active_queue=None)
    moved = await talk.hear("Move the music from the den to the study")
    assert moved == "The music is now in the Study."


async def test_the_ai_source_is_as_quiet_about_music(
    talk: Talk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-302: where the music was all there was to it."""
    house = talk.music.sound.house  # noqa: F811
    monkeypatch.setattr(
        conversation.BehavesWellAssistant, "_agent", lambda *_: "conversation.synthetic"
    )
    await talk.choose(say=False)
    more = False

    async def _act(_agent: str, _text: str) -> str:
        await _tool(house, "music", action="play", what="jazz")
        if more:
            await _tool(house, "get_room_values")
        return "Here is some jazz, and more."

    house.act = _act
    assert await talk.hear("Something smooth would be lovely") == ""
    more = True
    assert await talk.hear("Something smooth would be lovely") == "Here is some jazz, and more."


async def test_what_is_said_is_kept_through_a_restart(talk: Talk) -> None:
    """DL-302: with the playlist or without, and only for whoever may change the page."""
    house = talk.music.sound.house  # noqa: F811
    await talk.choose(music=False, first=True)
    assert await talk.music.hass.config_entries.async_reload(house.entry.entry_id)
    await talk.music.hass.async_block_till_done()
    get = {"type": COMMAND_PLAYLIST_GET, "person_id": ALEX}
    assert (await _ok(house.alex, get))["talk"] == {**TALK, "music": False, "first": True}
    await talk.choose()
    save = {"type": COMMAND_PLAYLIST_SAVE, "person_id": "person.sam", "talk": TALK}
    assert not (await _call(house.alex, save))["success"]
    partial = {**save, "person_id": ALEX, "talk": {"say": False}}
    assert not (await _call(house.alex, partial))["success"]


# Two Rooms ------------------------------------------------------------------------------------


async def _study(music: Music, *, speaker: bool = True) -> str:
    """A second Room beside the Den, with a speaker of its own."""
    hass, house = music.hass, music.sound.house  # noqa: F811
    areas = ar.async_get(hass)
    floor = fr.async_get(hass).async_create("Synthetic Floor").floor_id
    study = areas.async_create("Study", floor_id=floor).id
    areas.async_update(house.den, floor_id=floor)
    vocabulary = []
    if speaker:
        _add(hass, STUDY_SPEAKER, study, "synthetic")
        er.async_get(hass).async_get_or_create(
            "media_player", "music_assistant", "study_speaker", suggested_object_id="study_music"
        )
        music.players["study_speaker"] = "Study"
        music.state(STUDY_SPEAKER, "idle")
        music.state(STUDY, "idle")
        vocabulary = [
            {"name": "Study Speaker", "capability": "media", "entity_ids": [STUDY_SPEAKER]}
        ]
    await _ok(house.sam, {"type": "htbw/rooms/create", "area_id": study, "vocabulary": vocabulary})
    return study


async def test_music_moves_unless_some_is_playing_there(music: Music) -> None:
    """BW-REQ-2626, BW-REQ-2627, BW-REQ-2628: with its queue, or it says why not."""
    study = await _study(music)
    sam = music.sound.house.sam
    move = "Move this music to the study"
    assert (
        "Which room is the music in"
        in (
            await music_requests.async_music_by_words(
                music.hass,
                music.sound.house.entry,
                Asker(ALEX, music.sound.house.users["alex"]),
                move,
            )
        ).text
    )
    unseen = (await music.den(move)).text
    assert unseen == (
        "I don't see any music playing in the Den. If it was started from a phone, I can't see or "
        "move it."
    )
    await _ok(
        sam,
        {"type": "htbw/places/volumes/set", "area_id": study, "volume": "resume", "value": 15},
    )
    music.state(DEN, "playing", active_queue=None)
    music.sound.set("playing", 0.4)
    assert "started from a phone" in (await music.den(move)).text
    music.queue(DEN)
    music.sound.did.clear()
    assert (await music.den(move)).text == "The music is now in the Study."
    moved = music.last("transfer_queue")
    assert moved["source_player"] == DEN and moved["entity_id"] in (STUDY, [STUDY])
    assert music.sound.did == [("volume", STUDY_SPEAKER, 0.15)]
    music.fails = {"transfer_queue"}
    assert "couldn't move" in (await music.den(move)).text
    music.queue(STUDY)
    assert (await music.den(move)).text == (
        "Music is already playing in the Study, so I can't move it there."
    )
    assert "already in the Den" in (await music.den("Move the music from the den to the den")).text
    music.state(STUDY, "unavailable")
    music.state(STUDY_SPEAKER, "idle")
    assert "can't play on the speaker in the Study" in (await music.den(move)).text


async def test_what_plays_is_told_for_each_room_when_none_is_known(music: Music) -> None:
    """DL-306: typed without a Room, every Place they may see; what played before asks which."""
    await _study(music)
    house, hass = music.sound.house, music.hass  # noqa: F811
    asker = Asker(ALEX, house.users["alex"])

    async def _ask(text: str) -> Any:
        return await music_requests.async_music_by_words(hass, house.entry, asker, text)

    assert (await _ask("What's playing?")).text == "I don't see any music playing."
    assert (await _ask("What is this?")).result is Result.UNKNOWN
    music.queue(DEN, "paused", media_title="Hello", media_artist="Adele")
    music.queue(STUDY, media_title="Satisfied", media_artist=None)
    study = "Satisfied is playing in the Study."
    assert (await _ask("What's playing?")).text == study
    music.queue(DEN, media_title="Hello", media_artist="Adele")
    both = (await _ask("What's playing?")).text
    assert "Hello by Adele is playing in the Den." in both and study in both
    assert (await _ask("What played before this?")).which_room
    # In a Room, it is that Room's.
    assert (await music.den("What's playing?")).text == "Hello by Adele is playing in the Den."
    # A Place whose music they may not see is left out.
    real = music_requests._may_use  # noqa: SLF001

    def _only(*names: str) -> Any:
        return lambda h, e, a, room, o: room.names[0] in names and real(h, e, a, room, o)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(music_requests, "_may_use", _only("Study"))
        assert (await _ask("What's playing?")).text == study
        patch.setattr(music_requests, "_may_use", _only())
        assert (await _ask("What's playing?")).result is Result.REFUSED
    await _permit(house.sam, "music", [], [])
    assert (await _ask("What's playing?")).result is Result.REFUSED


async def test_paused_music_elsewhere_is_not_what_is_moved(music: Music) -> None:
    """DL-301: the only music playing is meant, whatever is paused in other Rooms."""
    study = await _study(music)
    hass, registry = music.hass, ar.async_get(music.hass)
    attic = registry.async_create("Attic")
    assert attic.id and study
    real = music_requests._active  # noqa: SLF001
    rooms = {r.place_id: r for r in music_requests.rooms(hass, music.sound.house.entry)}
    extra = replace(rooms[study], place_id=attic.id, names=("Attic",), areas=(attic.id,))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(music_requests, "rooms", lambda *_: [*rooms.values(), extra])
        patch.setattr(
            music_requests,
            "_active",
            lambda h, e, r: (
                ("media_player.attic", "media_player.attic")
                if r.place_id == attic.id
                else real(h, e, r)
            ),
        )
        music.state("media_player.attic", "paused", active_queue="attic")
        music.queue(STUDY)
        said = (await music.den("Move this music to the den")).text
        assert said == "The music is now in the Den."
        assert music.last("transfer_queue")["source_player"] == STUDY
        music.state(DEN, "idle")
        said = (await music.den("Bring the music back here")).text
        assert said == "The music is now in the Den."
        typed = Asker(ALEX, music.sound.house.users["alex"])
        asked = MusicAsked(Act.MOVE, named=True)
        entry = music.sound.house.entry
        reply = await music_requests.async_music(hass, entry, typed, asked)
        assert "Which room should it move to" in reply.text
        # With music playing in both, only they can tell.
        music.state("media_player.attic", "playing", active_queue="attic")
        music.state(DEN, "idle")
        assert "Which room" in (await music.den("Move this music to the den")).text


async def test_a_room_without_a_speaker_says_where_to_choose_one(music: Music) -> None:
    """DL-301: nothing is played anywhere else instead."""
    await _study(music, speaker=False)
    assert "Spoken response output" in (await music.den("Play jazz in the study")).text


async def _merge(music: Music, study: str) -> str:
    made = await _ok(
        music.sound.house.sam,
        {
            "type": "htbw/merged_places/create",
            "area_ids": [music.sound.house.den, study],
            "name": "Great Room",
        },
    )
    await music.hass.async_block_till_done(wait_background_tasks=True)
    merged: str = made["merged_id"]
    return merged


async def _unmerge(music: Music, merged: str) -> None:
    await _ok(music.sound.house.sam, {"type": "htbw/merged_places/unmerge", "merged_id": merged})
    await music.hass.async_block_till_done(wait_background_tasks=True)


async def test_a_merged_place_has_its_own_group_and_volumes(music: Music) -> None:
    """BW-REQ-2619, BW-REQ-2620, BW-REQ-2625: from each Room's speaker, averaged, and removed."""
    sound, house = music.sound, music.sound.house  # noqa: F811
    hass, entry, sam = music.hass, house.entry, house.sam
    study = await _study(music)
    change = {"type": "htbw/places/volumes/set", "volume": "resume"}
    await _ok(sam, {**change, "area_id": house.den, "value": 20})
    await _ok(sam, {**change, "area_id": study, "value": 40})
    merged = await _merge(music, study)
    assert music.last("create") == {
        "name": "Great Room",
        "members": ["den_speaker", "study_speaker"],
    }
    (group_id,) = speaker_groups.groups(entry)
    group = f"media_player.{group_id}"
    assert room_volumes.place_speaker(hass, entry, merged) == group
    assert room_volumes.room_volumes(entry, merged) == Volumes(30, 50, 40)
    place = await _ok(sam, {"type": COMMAND_PLACES_GET, "area_id": merged})
    assert place["volumes"]["resume"] == 30
    for view in place["together"].values():
        assert view["grouped"] and view["left_out"] == []
    # Its own from now on; the Rooms keep theirs.
    await _ok(sam, {**change, "area_id": merged, "value": 40})
    assert room_volumes.room_volumes(entry, merged).resume == 40
    assert room_volumes.room_volumes(entry, house.den).resume == 20
    sound.did.clear()
    music.genres = ["Jazz"]
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Great Room."
    assert sorted(sound.did) == [("volume", SPEAKER, 0.3), ("volume", STUDY_SPEAKER, 0.5)]
    assert music.last("play_media")["entity_id"] in (group, [group])
    # It is lowered, answered on and learned from as one speaker.
    music.queue(group, group_members=[DEN])
    sound.set("playing", 0.3)
    sound.did.clear()
    await sound.satellite("listening")
    assert sound.did == [("volume", group, 0.2)]
    assert _said(await sound.ask()) == ""
    assert [d[1] for d in sound.did if d[0] == "play"] == [group]
    view = speaker_groups.together_view(hass, entry, merged)
    assert view is not None and view["left_out"] == ["study speaker"], "BW-REQ-2624"
    # Unmerged while it is still lowered: the volume is put back before the group goes.
    sound.did.clear()
    await _unmerge(music, merged)
    assert ("volume", group, 0.4) in sound.did
    assert music.removed == [group_id] and speaker_groups.groups(entry) == {}
    assert music.last("media_stop")["entity_id"] in (group, [group])
    section = room_volumes.truth_section(entry, room_volumes.SECTION_ROOM_VOLUMES)
    assert section is not None and set(section) == {house.den, study}
    assert room_volumes.place_speaker(hass, entry, house.den) == SPEAKER


async def test_one_rooms_music_spreads_and_goes_back(music: Music) -> None:
    """BW-REQ-2622: what played before ends where it began; new music ends with the group."""
    study = await _study(music)
    music.sound.set("playing", 0.4)
    music.queue(DEN)
    merged = await _merge(music, study)
    entry = music.sound.house.entry
    (group_id,) = speaker_groups.groups(entry)
    group = f"media_player.{group_id}"
    assert music.last("transfer_queue")["source_player"] == DEN
    assert speaker_groups.groups(entry)[group_id].origin == "den_speaker"
    music.queue(group)
    await _unmerge(music, merged)
    assert music.last("transfer_queue")["source_player"] == group
    music.sound.set("idle", 0.4)
    music.state(DEN, "idle")
    # Again, and this time somebody asks for something new.
    music.sound.set("playing", 0.4)
    music.queue(DEN)
    merged = await _merge(music, study)
    (group_id,) = speaker_groups.groups(entry)
    music.genres = ["Jazz"]
    await music.den("Play jazz")
    assert speaker_groups.groups(entry)[group_id].origin is None
    # Two Rooms with music of their own: both carry on.
    await _unmerge(music, merged)
    music.sound.set("playing", 0.4, STUDY_SPEAKER)
    music.did.clear()
    await _merge(music, study)
    assert not [d for d in music.did if d[0] == "transfer_queue"]


async def test_without_a_group_the_speakers_are_linked_and_each_answers(music: Music) -> None:
    """BW-REQ-2623, BW-REQ-2621: when Music Assistant can't make one, and it is tried again."""
    study = await _study(music)
    hass, sound, entry = music.hass, music.sound, music.sound.house.entry  # noqa: F811
    music.fails = {"create"}
    merged = await _merge(music, study)
    assert speaker_groups.groups(entry) == {}
    view = speaker_groups.together_view(hass, entry, merged)
    assert view is not None and not view["grouped"] and view["music_assistant"]
    music.genres = ["Jazz"]
    await music.den("Play jazz")
    joined = music.last("join")
    assert joined["group_members"] == [STUDY] and joined["entity_id"] in (DEN, [DEN])
    sound.did.clear()
    assert _said(await sound.ask()) == ""
    assert sorted(d[1] for d in sound.did if d[0] == "play") == [SPEAKER, STUDY_SPEAKER]
    # Made later, without the household doing anything.
    music.fails = set()
    await speaker_groups.async_align(hass, entry)
    (group_id,) = speaker_groups.groups(entry)
    music.fails = {"remove"}
    await _unmerge(music, merged)
    assert set(speaker_groups.groups(entry)) == {group_id}, "still to be removed"
    music.fails = set()
    await sound.later(301)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert speaker_groups.groups(entry) == {} and music.removed == [group_id]


async def test_only_its_own_groups_are_ever_touched(
    music: Music, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2621: renamed when quiet, made again if removed by hand, gone with BehavesWell."""
    study = await _study(music)
    hass, entry, _sam = music.hass, music.sound.house.entry, music.sound.house.sam
    merged = await _merge(music, study)
    (first,) = speaker_groups.groups(entry)
    music.queue(f"media_player.{first}")
    groups = speaker_groups.groups(entry)
    await speaker_groups._async_record(  # noqa: SLF001
        entry, first, speaker_groups.Group(merged, "Old name", groups[first].members)
    )
    await speaker_groups.async_align(hass, entry)
    assert set(speaker_groups.groups(entry)) == {first}, "somebody is listening"
    music.state(f"media_player.{first}", "idle")
    await speaker_groups.async_align(hass, entry)
    (second,) = speaker_groups.groups(entry)
    assert music.removed == [first] and second != first
    # Removed by hand in Music Assistant.
    del music.players[second]
    hass.states.async_remove(f"media_player.{second}")
    er.async_get(hass).async_remove(f"media_player.{second}")
    await speaker_groups.async_align(hass, entry)
    (third,) = speaker_groups.groups(entry)
    assert music.removed == [first]
    # What can't be remembered isn't kept, and a group that never appears isn't used.
    music.fails = {"appear"}
    stores = entry.runtime_data.stores
    with monkeypatch.context() as patch:

        async def _not(*_args: Any) -> bool:
            return False

        patch.setattr(speaker_groups, "_async_record", _not)
        made = speaker_groups.Group(merged, "X", ("den_speaker",))
        await speaker_groups._async_make(hass, entry, made)  # noqa: SLF001
    assert len(music.removed) == 2
    await speaker_groups._async_make(hass, entry, made)  # noqa: SLF001
    assert len(speaker_groups.groups(entry)) == 2
    await speaker_groups.async_remove_all(hass)
    assert third in music.removed
    await speaker_groups.async_new_music(hass, entry, "nowhere")

    def _break(content: dict[str, Any]) -> None:
        content[room_volumes.SECTION_SPEAKER_GROUPS] = {"x": {"place": merged}}

    await stores.async_commit(STORE_TRUTH, _break)
    with pytest.raises(ValueError, match="Malformed"):
        speaker_groups.groups(entry)
    await speaker_groups.async_align(hass, entry)
    await speaker_groups.async_new_music(hass, entry, merged)


# One Room's speakers together ----------------------------------------------------------------

AMP, AMP_MUSIC = "media_player.den_amp", "media_player.den_amp_music"
_BOTH = {"spoken_response_output": [SPEAKER, AMP], "music": [SPEAKER, AMP]}


async def _amp(music: Music) -> None:
    """A second speaker in the Den."""
    hass, house = music.hass, music.sound.house  # noqa: F811
    _add(hass, AMP, house.den, "synthetic")
    er.async_get(hass).async_get_or_create(
        "media_player", "music_assistant", "den_amp", suggested_object_id="den_amp_music"
    )
    music.players["den_amp"] = "Amp"
    music.state(AMP, "idle")
    music.state(AMP_MUSIC, "idle")
    await _ok(
        house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": house.den,
            "vocabulary": [
                {"name": "Speaker", "capability": "media", "entity_ids": [SPEAKER, AMP]}
            ],
        },
    )


async def _use(music: Music, choice: dict[str, Any], play: dict[str, Any] | None = None) -> Any:
    answer = await _call(
        music.sound.house.sam,
        {
            "type": "htbw/rooms/update",
            "area_id": music.sound.house.den,
            "selections": _BOTH,
            "defaults": {"spoken_response_output": choice} | ({"music": play} if play else {}),
        },
    )
    await music.hass.async_block_till_done(wait_background_tasks=True)
    return answer


_TOGETHER = {"together": True}
_ONLY_AMP = {"field": "spoken_response_output", "id": AMP}


async def _offer(music: Music) -> dict[str, Any]:
    sent = {"type": COMMAND_PLACES_GET, "area_id": music.sound.house.den}
    place = await _ok(music.sound.house.sam, sent)
    offer: dict[str, Any] = place["interaction"]["spoken_response_output"]["together"]
    return offer


async def test_a_rooms_speakers_play_together_and_apart_again(music: Music) -> None:
    """BW-REQ-2655, BW-REQ-2657, BW-REQ-2658: one group for one Room.

    Each speaker is at its own Resume Volume, and the group is removed after.
    """
    sound, house = music.sound, music.sound.house  # noqa: F811
    hass, entry, sam = music.hass, house.entry, house.sam
    await _amp(music)
    assert await _offer(music) == {
        "chosen": [],
        "all": False,
        "offered": True,
        "reason": None,
        "about": [],
    }
    assert (await _use(music, _TOGETHER))["success"]
    assert music.last("create") == {"name": "Den", "members": ["den_speaker", "den_amp"]}
    (group_id,) = speaker_groups.groups(entry)
    group = f"media_player.{group_id}"
    assert room_volumes.place_speaker(hass, entry, house.den) == group
    offer = await _offer(music)
    assert offer["all"] and offer["offered"] and len(offer["chosen"]) == 2
    place = await _ok(sam, {"type": COMMAND_PLACES_GET, "area_id": house.den})
    both = place["together"]
    assert both["spoken_response_output"]["grouped"] and both["music"]["grouped"]
    assert place["room"]["functions"]["spoken_response_output"] == {
        "count": 1,
        "missing": 0,
        "choose": False,
    }
    # Each has its own Resume Volume; the Room's is their average.
    change = {"type": "htbw/places/volumes/set", "area_id": house.den, "volume": "resume"}
    await _ok(sam, {**change, "value": 20, "speaker": SPEAKER})
    view = await _ok(sam, {**change, "value": 50, "speaker": AMP})
    assert view["resume"] == 35 and [s["resume"] for s in view["speakers"]] == [20, 50]
    for wrong in ({"speaker": STUDY_SPEAKER}, {"speaker": AMP, "volume": "duck"}):
        assert not (await _call(sam, {**change, "value": 10, **wrong}))["success"]
    sound.did.clear()
    music.genres = ["Jazz"]
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Den."
    assert sorted(sound.did) == [("volume", AMP, 0.5), ("volume", SPEAKER, 0.2)]
    assert music.last("play_media")["entity_id"] in (group, [group])
    # Lowered and answered on as one.
    music.queue(group)
    sound.set("playing", 0.2)
    sound.set("playing", 0.5, AMP)
    sound.did.clear()
    await sound.satellite("listening")
    assert [d[1] for d in sound.did] == [group]
    assert _said(await sound.ask()) == ""
    assert [d[1] for d in sound.did if d[0] == "play"] == [group]
    # Used apart: the music goes on where it is used now, and the group goes.
    assert (await _use(music, _ONLY_AMP))["success"]
    assert music.last("transfer_queue")["source_player"] == group
    assert music.last("transfer_queue")["entity_id"] in (AMP_MUSIC, [AMP_MUSIC])
    assert music.removed == [group_id] and speaker_groups.groups(entry) == {}
    assert room_volumes.place_speakers(hass, entry, house.den) == {AMP: house.den}
    view = await sound.volumes()
    assert view["resume"] == 35 and "speakers" not in view
    lines = [e for e in room_volumes.volume_history(entry, house.den) if "speaker" in e]
    assert [(e["speaker"], e["now"]) for e in lines] == [(SPEAKER, 20), (AMP, 50)]
    seen = await _ok(sam, {"type": COMMAND_OVERVIEW_GET, "subject": f"place:{house.den}"})
    assert "den amp" in str(seen)


async def test_the_balance_somebody_sets_is_learned(music: Music) -> None:
    """BW-REQ-2658: a level that held for the group is each speaker's own, as they are now."""
    sound, house = music.sound, music.sound.house  # noqa: F811
    await _amp(music)
    await _use(music, _TOGETHER)
    (group_id,) = speaker_groups.groups(house.entry)
    group = f"media_player.{group_id}"
    sound.set("playing", 0.3)
    sound.set("playing", 0.6, AMP)
    music.queue(group)
    music.state(group, "playing", 0.45)
    await music.hass.async_block_till_done()
    await sound.later(3601)
    held = room_volumes.room_volumes(house.entry, house.den)
    assert held.speakers == {SPEAKER: 30, AMP: 60} and held.resume == 45


async def test_speakers_that_cant_sync_are_never_used_together(music: Music) -> None:
    """BW-REQ-2654, BW-REQ-2656: Music Assistant says which, not their make, and why not is said."""
    hass, entry = music.hass, music.sound.house.entry
    await _amp(music)
    music.apart = {"den_amp"}
    offer = await _offer(music)
    assert not offer["offered"] and offer["reason"] == "apart" and len(offer["about"]) == 2
    assert (await _use(music, _TOGETHER))["error"]["code"] == "interaction_not_in_sync"
    music.apart, music.busy = set(), {"den_amp"}
    offer = await _offer(music)
    assert offer["reason"] == "unknown" and len(offer["about"]) == 1
    # A third that fits only one way is the one named.
    study = await _study(music)
    assert study
    music.busy, music.apart = set(), {"study_speaker"}
    assert speaker_groups.sync_problem(hass, [SPEAKER, STUDY_SPEAKER, AMP]) == (
        "apart",
        [STUDY_SPEAKER],
    )
    assert speaker_groups.sync_problem(hass, [SPEAKER, "media_player.unknown"]) == (
        "missing",
        ["media_player.unknown"],
    )
    del music.players["den_amp"]
    problem = speaker_groups.sync_problem(hass, [SPEAKER, AMP])
    assert problem is not None and problem[0] == "unknown"
    music.players["den_amp"] = "Amp"
    # Chosen while they could; a group that can't be made leaves one speaker in use, no echo.
    music.fails = {"create"}
    assert (await _use(music, _TOGETHER))["success"]
    assert list(room_volumes.place_speakers(hass, entry, music.sound.house.den)) == [SPEAKER]
    view = speaker_groups.together_view(hass, entry, music.sound.house.den)
    assert (
        view is not None and not view["grouped"] and view["until"] == hass.states.get(SPEAKER).name
    )  # type: ignore[union-attr]
    music.fails, music.apart = set(), {"den_amp"}
    await speaker_groups.async_align(hass, entry)
    assert speaker_groups.groups(entry) == {}
    music.apart = set()
    await speaker_groups.async_align(hass, entry)
    assert len(speaker_groups.groups(entry)) == 1
    hass.config_entries.async_update_entry(music.entry)
    music.entry.mock_state(hass, ConfigEntryState.NOT_LOADED)
    assert speaker_groups.sync_problem(hass, [SPEAKER, AMP]) == (
        "music_assistant",
        [SPEAKER, AMP],
    )


async def test_answers_and_music_choose_their_speakers_apart(music: Music) -> None:
    """BW-REQ-2670, BW-REQ-2668: a group for answers leaves music alone."""
    sound, house = music.sound, music.sound.house  # noqa: F811
    hass, entry, den = music.hass, house.entry, house.den
    await _amp(music)
    sound.set("playing", 0.4, AMP)
    music.queue(AMP_MUSIC)
    amp = {"field": "music", "id": AMP}
    assert (await _use(music, _TOGETHER, play=amp))["success"]
    (group_id,) = speaker_groups.groups(entry)
    group = f"media_player.{group_id}"
    # Made for answers: the music isn't taken to both.
    assert not [c for c in music.did if c[0] == "transfer_queue"]
    assert room_volumes.place_speaker(hass, entry, den) == AMP
    assert room_volumes.answer_speakers(hass, entry, den)[1] == group
    place = await _ok(house.sam, {"type": COMMAND_PLACES_GET, "area_id": den})
    assert list(place["together"]) == ["spoken_response_output"]
    offers = {fn: place["interaction"][fn]["together"] for fn in _BOTH}
    assert [o["all"] for o in offers.values()] == [True, False]
    assert all(o["offered"] for o in offers.values())
    # The other way round: music on both, answers on one.
    one = {"field": "spoken_response_output", "id": SPEAKER}
    assert (await _use(music, one, play=_TOGETHER))["success"]
    assert list(speaker_groups.groups(entry)) == [group_id]
    assert room_volumes.place_speaker(hass, entry, den) == group
    assert room_volumes.answer_speakers(hass, entry, den) == ([SPEAKER], None)
    music.genres = ["Jazz"]
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Den."
    assert music.last("play_media")["entity_id"] in (group, [group])


async def test_a_merged_place_plays_and_answers_on_each_rooms_own(music: Music) -> None:
    """BW-REQ-2668: each Room's choice for each; the group is for the music."""
    entry, den = music.sound.house.entry, music.sound.house.den
    await _amp(music)
    amp = {"field": "music", "id": AMP}
    one = {"field": "spoken_response_output", "id": SPEAKER}
    await _use(music, one, play=amp)
    merged = await _merge(music, await _study(music))
    ((_, group),) = speaker_groups.groups(entry).items()
    assert set(group.members) == {"den_amp", "study_speaker"}
    assert room_volumes.answer_speakers(music.hass, entry, merged) == (
        [SPEAKER, STUDY_SPEAKER],
        None,
    )
    place = await _ok(music.sound.house.sam, {"type": COMMAND_PLACES_GET, "area_id": merged})
    views = place["together"]
    assert views["music"]["grouped"] and not views["spoken_response_output"]["grouped"]
    await _unmerge(music, merged)
    assert room_volumes.place_speakers(music.hass, entry, den) == {AMP: den}


async def test_a_rooms_group_gives_way_to_a_merged_one(music: Music) -> None:
    """BW-REQ-2657: merged, both Rooms' speakers are one; then the Room's own returns."""
    entry = music.sound.house.entry
    await _amp(music)
    await _use(music, _TOGETHER)
    study = await _study(music)
    merged = await _merge(music, study)
    ((_, group),) = speaker_groups.groups(entry).items()
    assert group.place_id == merged
    assert set(group.members) == {"den_speaker", "den_amp", "study_speaker"}
    assert await _merged_offer(music, merged) is None
    await _unmerge(music, merged)
    ((_, group),) = speaker_groups.groups(entry).items()
    assert group.place_id == music.sound.house.den


async def _merged_offer(music: Music, merged: str) -> Any:
    place = await _ok(music.sound.house.sam, {"type": COMMAND_PLACES_GET, "area_id": merged})
    return place["interaction"]["spoken_response_output"].get("together")


# The last song ------------------------------------------------------------------------------


class _History:
    """Home Assistant's own history of the speakers, asked as the recorder is."""

    def __init__(self) -> None:
        self.kept: dict[str, list[State]] = {}
        self.asked = 0

    def add(self, player: str, at: str, state: str, title: str | None = None, **more: Any) -> None:
        when = dt_util.parse_datetime(f"2026-03-{at}:00+00:00")
        attributes = {"media_title": title, **more}
        self.kept.setdefault(player, []).append(
            State(player, state, attributes, last_changed=when, last_updated=when)
        )

    def get_significant_states(
        self, _h: Any, start: Any, end: Any, players: list[str], **how: Any
    ) -> dict[str, list[State]]:
        # Songs follow each other without the speaker's state changing.
        assert how == {"include_start_time_state": False, "significant_changes_only": False}
        self.asked += 1
        return {
            p: [s for s in self.kept.get(p, []) if start < s.last_updated < end] for p in players
        }


@pytest.fixture
async def past(music: Music, monkeypatch: pytest.MonkeyPatch, freezer: Any) -> _History:
    await music.hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-03-10T15:00:00+00:00")
    made = _History()

    async def _job(job: Callable[[], Any]) -> Any:
        return job()

    fake = ModuleType("homeassistant.components.recorder")
    fake.get_instance = lambda _h: SimpleNamespace(  # type: ignore[attr-defined]
        async_add_executor_job=_job
    )
    fake.history = made  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    music.hass.config.components.add("recorder")
    return made


LAST = "What was the last song played in the Den?"


async def test_the_last_song_comes_from_home_assistants_history(
    music: Music, past: _History
) -> None:
    """DL-304: what was played and when it ended; not what was said, nor the television."""
    assert (await music.den(LAST)).text == (
        "I don't see any music in the Den in the last few days."
    )
    assert past.asked == 10
    past.add(DEN, "06T20:00", "playing", "Older", media_artist="Adele")
    past.add(DEN, "06T20:04", "playing", "Hello", media_artist="Adele")
    past.add(DEN, "06T20:09", "idle")
    assert (await music.den(LAST)).text == (
        "The last song in the Den was Hello by Adele, Friday, March 6 at 8:09 PM."
    )
    # It went on past midnight of the days looked through, and nothing else counts as a song.
    past.add(DEN, "09T14:58", "playing", "Long One")
    past.add(DEN, "09T15:10", "playing", "Announcement")
    past.add(DEN, "09T15:11", "playing", "Dinner", media_content_id="media-source://tts/x")
    past.add(DEN, "09T15:12", "playing", "TV")
    past.add(DEN, "09T15:13", "playing")
    past.add(DEN, "09T15:14", "paused", "Never started")
    assert (await music.den("What was the last song?")).text == (
        "The last song in the Den was Long One, yesterday at 3:10 PM."
    )
    # The speaker's own name for the same song gives way to Music Assistant's.
    past.add(SPEAKER, "10T09:00", "playing", "Stream")
    past.add(SPEAKER, "10T09:05", "idle")
    past.add(DEN, "10T09:00", "playing", "Skyfall", media_artist="Adele")
    past.add(DEN, "10T09:04", "idle")
    assert "Skyfall by Adele, at 9:04 AM." in (await music.den(LAST)).text
    # Something from a phone, later on, is only on the speaker itself.
    past.add(SPEAKER, "10T11:00", "playing", "From a phone")
    past.add(SPEAKER, "10T11:05", "idle")
    assert "From a phone, at 11:05 AM." in (await music.den(LAST)).text


async def test_what_plays_now_is_told_apart_from_the_last_song(
    music: Music, past: _History
) -> None:
    """DL-304: "the last song" while one plays is the one before it."""
    music.queue(DEN, media_title="Hello", media_artist="Adele")
    past.add(DEN, "10T14:58", "playing", "Hello", media_artist="Adele")
    assert (await music.den(LAST)).text == (
        "Hello by Adele is playing in the Den now. "
        "I don't see any music in the Den before that in the last few days."
    )
    past.kept[DEN].clear()
    past.add(DEN, "10T14:50", "playing", "Skyfall", media_artist="Adele")
    past.add(DEN, "10T14:58", "playing", "Hello", media_artist="Adele")
    assert (await music.den(LAST)).text == (
        "Hello by Adele is playing in the Den now. Before that it was Skyfall by Adele, at 2:58 PM."
    )


async def test_only_the_song_before_this_one_when_that_was_asked(
    music: Music, past: _History
) -> None:
    """BW-REQ-2641: what plays now isn't named again; with nothing playing it is the last song."""
    before = "What was the song that played before this one?"
    past.add(DEN, "10T14:50", "playing", "Skyfall", media_artist="Adele")
    past.add(DEN, "10T14:58", "idle")
    assert (await music.den(before)).text == (
        "The last song in the Den was Skyfall by Adele, at 2:58 PM."
    )
    music.queue(DEN, media_title="Hello", media_artist="Adele")
    past.add(DEN, "10T14:58", "playing", "Hello", media_artist="Adele")
    only = "Before this one it was Skyfall by Adele, at 2:58 PM."
    assert (await music.den(before)).text == only
    # Typed, without a room: "this one" is what plays in the only Place with music.
    nowhere = Asker(ALEX, music.sound.house.users["alex"])
    asked = MusicAsked(Act.PLAYED_BEFORE, named=True)
    entry = music.sound.house.entry
    reply = await music_requests.async_music(music.hass, entry, nowhere, asked)
    assert reply.text == only
    past.kept[DEN].clear()
    assert (await music.den(before)).text == (
        "I don't see any music in the Den before this one in the last few days."
    )


async def test_the_last_song_needs_a_history_a_room_and_permission(
    music: Music, past: _History
) -> None:
    """DL-304: seeing the music there is enough, and it is needed; the speaker may be away."""
    past.add(DEN, "10T09:00", "playing", "Hello")
    past.add(DEN, "10T09:04", "idle")
    house = music.sound.house  # noqa: F811
    nowhere = Asker(ALEX, house.users["alex"])
    asked = MusicAsked(Act.LAST_PLAYED, named=True)
    reply = await music_requests.async_music(music.hass, house.entry, nowhere, asked)
    assert reply.which_room
    music.hass.states.async_set(SPEAKER, "unavailable")
    assert "Hello" in (await music.den(LAST)).text
    await _permit(house.sam, "music", ["household"], [])
    await _permit(house.sam, "media", ["household"], [])
    assert "Hello" in (await music.den(LAST)).text
    await _permit(house.sam, "media", [], [])
    refused = await music.den(LAST)
    assert (refused.result, refused.text) == (
        Result.REFUSED,
        "I can't tell you what was played there.",
    )
    await _permit(house.sam, "media", ["household"], [])
    music.hass.config.components.remove("recorder")
    assert "isn't keeping a history" in (await music.den(LAST)).text


async def test_the_pages_say_what_plays(music: Music) -> None:
    """BW-REQ-2675, BW-REQ-2676: only with music, as the spoken question would tell them."""
    study = await _study(music)
    house, hass = music.sound.house, music.hass  # noqa: F811
    alex = house.users["alex"]

    def _view(place: str | None = None, user: Any = alex) -> Any:
        return music_requests.playing_view(hass, house.entry, user, place)

    assert _view() == []
    music.queue(DEN, media_title="Hello", media_artist="Adele")
    row = {
        "place_id": house.den,
        "name": "Den",
        "title": "Hello",
        "artist": "Adele",
        "paused": False,
        "source": None,
        "volume": 40,
        "speakers": [hass.states.get(SPEAKER).name],
    }
    assert _view() == _view(house.den) == [row]
    assert _view(study) == []
    music.state(STUDY_SPEAKER, "paused", source="AirPlay", media_title="Overture")
    found = _view()
    assert [r["name"] for r in found] == ["Den", "Study"]
    assert (found[1]["paused"], found[1]["source"], found[1]["title"]) == (
        True,
        "AirPlay",
        "Overture",
    )
    # Where they may not ask what plays, nothing is shown.
    with pytest.MonkeyPatch.context() as patch:
        real = music_requests._refusal  # noqa: SLF001

        def _not_the_den(h: Any, e: Any, a: Any, act: Any, places: Any) -> Any:
            if any(p.place_id == house.den for p in places):
                return Reply(Result.REFUSED, "No.")
            return real(h, e, a, act, places)

        patch.setattr(music_requests, "_refusal", _not_the_den)
        assert [r["name"] for r in _view()] == ["Study"]
        patch.setattr(music_requests, "offered", lambda *_: False)
        assert _view() == []
    for command in (
        {"type": COMMAND_HOME_PLAYING},
        {"type": COMMAND_PLACE_PRESENCE, "area_id": house.den},
    ):
        await house.alex.send_json_auto_id(command)
        assert (await house.alex.receive_json())["success"]
        sent = (await house.alex.receive_json())["event"]["playing"]
        assert sent[0] == row


async def test_speakers_playing_as_one_are_each_named(music: Music) -> None:
    """BW-REQ-2675."""
    house, hass = music.sound.house, music.hass  # noqa: F811
    await _amp(music)
    assert (await _use(music, _TOGETHER))["success"]
    (group_id,) = speaker_groups.groups(house.entry)
    music.queue(f"media_player.{group_id}", media_title="Hello")
    (row,) = music_requests.playing_view(hass, house.entry, house.users["alex"])
    assert len(row["speakers"]) == 2 and row["title"] == "Hello"
