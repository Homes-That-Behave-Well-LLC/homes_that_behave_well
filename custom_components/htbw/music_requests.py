"""Music by request, in Assist or by voice (WP-60, WP-62; DL-301).

What to play comes from Music Assistant, with every source set up there. BehavesWell adds what
it can't know: which Place is meant, who asks and what they may do, and how loud to start.

- **Two permissions.** *Music & Audio* decides who may choose music, and *Media* who may use
  that Place's speaker. Pausing, skipping and the volume need only the speaker's.
- **Where.** The Place's *Play Media* speaker, else its *Spoken response output* one (DL-314),
  or a Merged Place's all together.
- **How loud.** Music that starts where none was playing starts at the Resume Volume. Where some
  was playing, the volume stays as somebody had it.
- **Never a guess.** Only something that carries the words asked for is played.
- **What is said.** A known Person who asks by voice hears as much about it as they chose, and
  before the music if they chose that (DL-302). A problem or a question is always said.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from homeassistant.auth.models import User
from homeassistant.components.media_player import (
    ATTR_INPUT_SOURCE,
    ATTR_MEDIA_ARTIST,
    ATTR_MEDIA_CONTENT_ID,
    ATTR_MEDIA_TITLE,
    ATTR_MEDIA_VOLUME_LEVEL,
)
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_IDLE, STATE_PAUSED, STATE_PLAYING
from homeassistant.core import Context, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .assist_requests import (
    UNKNOWN,
    UNSURE,
    Asker,
    Reply,
    Result,
    Room,
    allowed,
    refused,
    room_of,
    rooms,
    signed_in,
    when_was,
)
from .assist_words import plain, sentence, stems, the
from .authorization import linked_person_id
from .concierge_profiles import (
    KEY_GUEST,
    NO_PROFILE,
    ConciergeProfile,
    MusicTalk,
    person_key,
    profiles,
)
from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW
from .models import HTBWConfigEntry
from .music_follow import Following, async_follow, async_unfollow, followed_in
from .music_history import async_last_song, keeps_history, song
from .music_source import (
    Item,
    async_act,
    async_any_genre,
    async_genre,
    async_library,
    async_move,
    async_play,
    async_search,
    has_queue,
    player_for,
    source,
)
from .music_words import (
    ALBUM,
    ARTIST,
    AUDIOBOOK,
    GENRE,
    PAST,
    PLAYLIST,
    PODCAST,
    RADIO,
    SEARCHED,
    TRACK,
    Act,
    MusicAsked,
    Pick,
    accepts,
    read_music,
    read_pick,
)
from .person_setup import household_content
from .posture_control import household_catalog
from .request_history import FOLLOW, MOVED, PAUSED, RESUMED, STARTED, STAY, STOPPED, async_note
from .room_audio import (
    async_change_volume,
    async_say_first,
    async_start_at_resume,
    speakers_now,
)
from .room_presence import best_readings
from .room_volumes import CAPABILITY as MEDIA
from .room_volumes import other_speakers, place_speakers, speaker_group
from .security_levels import BAND_MODERATE, BANDS, OWNER_HOME, OWNER_PLACE, own_resource
from .speaker_groups import async_new_music

FUNCTION_MUSIC = "music"
STEP = 10
_FAVORITES = 100
_RANKED = (ARTIST, PLAYLIST, ALBUM, TRACK, RADIO, PODCAST, AUDIOBOOK)
_SERVICES = {
    Act.PAUSE: ("media_pause", "Paused"),
    Act.STOP: ("media_stop", "Stopped"),
    Act.RESUME: ("media_play", "Playing again"),
    Act.NEXT: ("media_next_track", "Next one"),
    Act.PREVIOUS: ("media_previous_track", "The one before"),
}
# What is recorded (DL-307, DL-313): that it started, stopped, moved, follows or stays.
_RECORDED = {Act.PAUSE: PAUSED, Act.STOP: STOPPED, Act.RESUME: RESUMED}
_STARTING = {
    Act.PLAY,
    Act.MY_PLAYLIST,
    Act.HOUSE_PLAYLIST,
    Act.FAVORITES,
    Act.MORE_LIKE_THIS,
    Act.SURPRISE,
}
_CHOOSING = {*_STARTING, Act.SHUFFLE_ON, Act.SHUFFLE_OFF, Act.MOVE, Act.FOLLOW}
_ASKING = {Act.PLAYING, *PAST}
_WHICH_ROOM = Reply(Result.ANSWERED, "Which room do you mean?", which_room=True)
_NOT_NOW = "Music Assistant isn't answering right now. Please try again in a moment."


def offered(hass: HomeAssistant, entry: HTBWConfigEntry) -> bool:
    """Whether the home uses music at all: Music Assistant runs, and it isn't New or ignored."""
    return source(hass) is not None and FUNCTION_MUSIC in household_catalog(entry)


# --- Permission -----------------------------------------------------------------------------


def _may_choose(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, operation: str) -> bool:
    return allowed(
        hass,
        entry,
        asker,
        owner=OWNER_HOME,
        capability=FUNCTION_MUSIC,
        resource=own_resource(FUNCTION_MUSIC, OWNER_HOME),
        operation=operation,
    )


def _may_use(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room, operation: str
) -> bool:
    """Every speaker there, since any of them may be playing."""
    registry = er.async_get(hass)
    return all(
        allowed(
            hass,
            entry,
            asker,
            owner=OWNER_PLACE,
            capability=MEDIA,
            resource=found.id if (found := registry.async_get(speaker)) is not None else speaker,
            operation=operation,
        )
        for speaker in [
            *place_speakers(hass, entry, room.place_id),
            *other_speakers(hass, entry, room.place_id),
        ]
    )


def _refusal(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, act: Act, places: list[Room]
) -> Reply | None:
    """Why not, in the order it is asked; None when they may."""
    operation = OPERATION_VIEW if act in _ASKING else OPERATION_CONTROL
    chooses = act in _CHOOSING | _ASKING

    def _may(who: Asker) -> bool:
        return (not chooses or _may_choose(hass, entry, who, operation)) and all(
            _may_use(hass, entry, who, room, operation) for room in places
        )

    if _may(asker):
        return None
    if asker.band is not None and _may(signed_in(asker)):
        return refused(UNSURE, asker)
    if act is Act.PLAYING:
        return refused("I can't tell you what's playing there.", asker)
    if act in PAST:
        return refused("I can't tell you what was played there.", asker)
    return refused("You can't change the music there.", asker)


def may_ask_what_plays(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str
) -> bool:
    """Whether this signed-in user may be told what plays there: the question's own rule."""
    place = [r for r in rooms(hass, entry) if r.place_id == place_id]
    asker = Asker(linked_person_id(hass, user), user)
    return bool(place) and _refusal(hass, entry, asker, Act.PLAYING, place) is None


# --- What is going on there -----------------------------------------------------------------


def _state(hass: HomeAssistant, player: str) -> str | None:
    state = hass.states.get(player)
    return state.state if state is not None else None


def _others(
    hass: HomeAssistant, entry: HTBWConfigEntry, room: Room, wanted: str
) -> list[tuple[str, str]]:
    """Other speakers in the Room's vocabulary with Music Assistant's music.

    Where the household chose another speaker, or none, while one played, it still plays. Only
    Music Assistant's music counts, so a television there is never taken for it.
    """
    return [
        (twin, speaker)
        for speaker in other_speakers(hass, entry, room.place_id)
        if (twin := player_for(hass, speaker)) is not None
        and _state(hass, twin) == wanted
        and has_queue(hass, twin)
    ]


def _active(hass: HomeAssistant, entry: HTBWConfigEntry, room: Room) -> tuple[str, str] | None:
    """The player with music there, playing before paused: as Music Assistant's where it can be.

    The speakers it uses go before its others. The second is the speaker itself.
    """
    speakers = list(place_speakers(hass, entry, room.place_id))
    # Also while it still plays after the household chose one speaker for music.
    if (group := speaker_group(hass, entry, room.place_id)) is not None:
        speakers.insert(0, group[1])
    for wanted in (STATE_PLAYING, STATE_PAUSED):
        for speaker in speakers:
            twin = player_for(hass, speaker)
            if twin is not None and _state(hass, twin) == wanted and has_queue(hass, twin):
                return twin, speaker
            if _state(hass, speaker) == wanted:
                return speaker, speaker
        if others := _others(hass, entry, room, wanted):
            return others[0]
    return None


def _stopped(hass: HomeAssistant, entry: HTBWConfigEntry, room: Room) -> tuple[str, str] | None:
    """As ``_active``, for music that was stopped and that Music Assistant can still go on with."""
    for speaker in place_speakers(hass, entry, room.place_id):
        twin = player_for(hass, speaker)
        state = hass.states.get(twin) if twin is not None else None
        if (
            twin is not None
            and state is not None
            and state.state == STATE_IDLE
            and has_queue(hass, twin)
            and state.attributes.get(ATTR_MEDIA_CONTENT_ID)
        ):
            return twin, speaker
    return None


def _is_playing(hass: HomeAssistant, entry: HTBWConfigEntry, room: Room) -> bool:
    found = _active(hass, entry, room)
    return found is not None and _state(hass, found[0]) == STATE_PLAYING


def _with_music(hass: HomeAssistant, entry: HTBWConfigEntry) -> list[Room]:
    return [r for r in rooms(hass, entry) if _active(hass, entry, r) is not None]


def _context(hass: HomeAssistant, asker: Asker) -> Context:
    """Their own account where one asks; a voice has none."""
    return Context(user_id=asker.user.id if asker.user is not None else None)


def own_context(hass: HomeAssistant, asker: Asker) -> Context:
    """The known Person's own account, which has their favorites and private playlists."""
    person = hass.states.get(asker.person_id or "")
    account = person.attributes.get("user_id") if person is not None else None
    return Context(user_id=account) if isinstance(account, str) else _context(hass, asker)


# --- What they chose ------------------------------------------------------------------------


def _own(asker: Asker) -> Reply | None:
    """Why something of their own can't be played: it must be known whose."""
    if asker.person_id is None:
        return refused("I need to know who you are for that.", asker)
    if asker.band is not None and BANDS.index(asker.band) < BANDS.index(BAND_MODERATE):
        return refused(UNSURE, asker)
    return None


def _chosen(entry: HTBWConfigEntry, asker: Asker | None) -> ConciergeProfile:
    """What a known Person chose, or Guest's for anybody else; ``ValueError`` if unreadable."""
    known = asker is not None and _own(asker) is None
    key = person_key(asker.person_id or "") if asker is not None and known else KEY_GUEST
    return profiles(household_content(entry) or {}).get(key, NO_PROFILE)


def chosen_by(entry: HTBWConfigEntry, asker: Asker) -> ConciergeProfile | None:
    """What this Person chose; None unless it is known well enough who asks."""
    try:
        return _chosen(entry, asker) if _own(asker) is None else None
    except ValueError:
        return None


# --- What is said (DL-302) ------------------------------------------------------------------

# The words with the music named or not, and with the Room named or not.
type _Words = Callable[[bool, bool], str]


def _talk(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room
) -> MusicTalk | None:
    """What they chose to hear, or Guest's choices (DL-303); None for another Room's music."""
    here = room_of(hass, entry, asker.area_id)
    if not asker.voice or here is None or here.place_id != room.place_id:
        return None
    try:
        return _chosen(entry, asker).talk
    except ValueError:
        return None


async def _async_tell_first(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    talk: MusicTalk | None,
    words: _Words,
) -> bool:
    """Say it before the music starts, where they chose that; whether it was said."""
    return (
        talk is not None
        and talk.say
        and talk.first
        and await async_say_first(
            hass,
            entry,
            area_id=asker.area_id,
            satellite_id=asker.satellite_id,
            text=words(talk.music, talk.room),
        )
    )


def _done(talk: MusicTalk | None, words: _Words, *, told: bool = False) -> Reply:
    aloud = None
    if told or (talk is not None and not talk.say):
        aloud = ""
    elif talk is not None and not (talk.music and talk.room):
        aloud = words(talk.music, talk.room)
    return Reply(Result.ANSWERED, words(True, True), aloud=aloud)


# --- Choosing -------------------------------------------------------------------------------


def _pick(found: dict[str, list[Item]], what: str, artist: str | None) -> Item | None:
    """The best that carries the words: of that very name first, and favorites before others."""
    wanted, by = stems(what), set(stems(artist or ""))
    items = [i for kind in _RANKED for i in found.get(kind, [])]
    if by:
        items = [i for i in items if by <= {w for a in i.artists for w in stems(a)}]
    exact = [i for i in items if stems(i.name) == wanted]
    if exact:
        return next((i for i in exact if i.favorite and i.kind == exact[0].kind), exact[0])
    return next(
        (
            i
            for i in items
            if wanted and set(wanted) <= {w for n in (i.name, *i.artists) for w in stems(n)}
        ),
        None,
    )


async def _async_choose(
    hass: HomeAssistant, context: Context, asked: MusicAsked
) -> tuple[Item | None, bool]:
    """What to play, and whether Music Assistant could be asked at all."""
    kinds = SEARCHED if asked.kind in (None, GENRE) else (asked.kind,)
    answered = False
    if asked.artist is None and asked.kind in (None, PLAYLIST):
        mine = await async_library(hass, context, PLAYLIST, search=asked.what)
        answered = mine is not None
        for playlist in mine or []:
            if stems(playlist.name) in (stems(asked.what), stems(asked.whole)):
                return playlist, True
    if asked.artist is None and asked.kind in (None, GENRE):
        if (genre := await async_genre(hass, asked.what)) is not None:
            return genre, True
    # "Stand By Me" is a title; only then is it "Stand", by "Me".
    if asked.whole and asked.whole != asked.what:
        found = await async_search(hass, context, asked.whole, SEARCHED)
        answered = answered or found is not None
        named = [i for items in (found or {}).values() for i in items]
        for item in sorted(named, key=lambda i: _RANKED.index(i.kind)):
            if stems(item.name) == stems(asked.whole):
                return item, True
    found = await async_search(hass, context, asked.what, kinds, asked.artist)
    if found is None:
        return None, answered
    return _pick(found, asked.what, asked.artist), True


def _called(item: Item) -> str:
    return (
        f"{item.name} by {item.artists[0]}" if item.artists and item.kind != ARTIST else item.name
    )


async def _async_target(hass: HomeAssistant, entry: HTBWConfigEntry, room: Room) -> str | None:
    """Music Assistant's player to play on there; a Merged Place's without a group are linked."""
    speakers = place_speakers(hass, entry, room.place_id)
    if len(speakers) > 1 and (group := speaker_group(hass, entry, room.place_id)) is not None:
        return group[1]
    players = [p for s in speakers if (p := player_for(hass, s)) is not None]
    if len(players) > 1:
        data = {ATTR_ENTITY_ID: players[0], "group_members": players[1:]}
        await async_act(hass, Context(), MEDIA_PLAYER_DOMAIN, "join", data)
    return players[0] if players else None


async def _async_start(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    context: Context,
    room: Room,
    uris: list[str],
    said: str,
    *,
    title: str,
    shuffle: bool = False,
    enqueue: str | None = None,
    similar: bool = False,
    found_for: str | None = None,
) -> Reply:
    place = the(room.names[0])
    if enqueue is not None:
        active = _active(hass, entry, room)
        if active is None or not has_queue(hass, active[0]):
            enqueue = None  # There is nothing to put it behind.
    if enqueue is not None and active is not None:
        target: str | None = active[0]
    else:
        target = await _async_target(hass, entry, room)
    if target is None:
        return Reply(
            Result.ANSWERED, f"Music Assistant can't play on the speaker in {place} right now."
        )
    talk = _talk(hass, entry, asker, room)

    def _words(music: bool, where: bool) -> str:
        there = f" in {place}" if where else ""
        if enqueue is not None:
            when = "next" if enqueue == "next" else "later"
            return f"{sentence(said) if music else 'That'} plays {when}{there}."
        if found_for is not None:
            # A pick is always named: nobody knows yet what it is.
            return (
                f"{f'{found_for}, ' if found_for else ''}I found {said}. I think you may like it."
            )
        named = f" {said if where else said.rstrip(',')}" if music else ""
        return f"Playing{named}{there}."

    told = enqueue is None and await _async_tell_first(hass, entry, asker, talk, _words)
    if enqueue is None and (others := _others(hass, entry, room, STATE_PLAYING)):
        # One Room has one music: what its other speakers still play ends.
        data = {ATTR_ENTITY_ID: [player for player, _ in others]}
        await async_act(hass, context, MEDIA_PLAYER_DOMAIN, "media_stop", data)
        await async_start_at_resume(hass, entry, room.place_id)
    elif not _is_playing(hass, entry, room):
        await async_start_at_resume(hass, entry, room.place_id)
    if not await async_play(
        hass, context, target, uris, shuffle=shuffle, enqueue=enqueue, similar=similar
    ):
        return Reply(Result.ANSWERED, f"I couldn't play that in {place}.")
    if enqueue is None:
        # Other music doesn't follow anybody until they ask for it.
        async_unfollow(entry, followed_in(entry, room.place_id))
        await async_new_music(hass, entry, room.place_id)
        async_note(hass, entry, asker, STARTED, room, what=title)
    return _done(talk, _words, told=told)


def _some_music(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room) -> Act:
    """What "Play music" means there (DL-303): go on, their own playlist, or the house's."""
    if _active(hass, entry, room) is not None:
        return Act.RESUME
    try:
        if _own(asker) is None and _chosen(entry, asker).playlist is not None:
            return Act.MY_PLAYLIST
        if _chosen(entry, None).playlist is not None:
            return Act.HOUSE_PLAYLIST
    except ValueError:
        pass
    return Act.RESUME


async def _async_play(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asked: MusicAsked, room: Room
) -> Reply:
    place = the(room.names[0])
    if asked.act in (Act.MY_PLAYLIST, Act.FAVORITES, Act.HOUSE_PLAYLIST):
        house = asked.act is Act.HOUSE_PLAYLIST
        if not house and (unknown := _own(asker)) is not None:
            return unknown
        # The house playlist was chosen from what the home itself may use.
        context = Context() if house else own_context(hass, asker)
        if asked.act is Act.FAVORITES:
            liked = await async_library(
                hass, context, TRACK, favorite=True, limit=_FAVORITES, order_by="random"
            )
            if liked is None:
                return Reply(Result.ANSWERED, _NOT_NOW)
            if not liked:
                return Reply(Result.ANSWERED, "You have no favorite songs in Music Assistant yet.")
            uris = [i.uri for i in liked]
            return await _async_start(
                hass,
                entry,
                asker,
                context,
                room,
                uris,
                "your favorites",
                title="Favorite songs",
                shuffle=asked.shuffle,
            )
        try:
            mine = _chosen(entry, None if house else asker).playlist
        except ValueError:
            return Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")
        if mine is None:
            return Reply(
                Result.ANSWERED,
                "No house playlist has been chosen yet. It's on Guest's page, under Setup."
                if house
                else "You haven't chosen your playlist yet. It's on your own page, under Setup.",
            )
        return await _async_start(
            hass,
            entry,
            asker,
            context,
            room,
            [mine["uri"]],
            f"{'the house' if house else 'your'} playlist, {mine['name']},",
            title=mine["name"],
            shuffle=asked.shuffle,
        )
    context = _context(hass, asker)
    if asked.act is Act.MORE_LIKE_THIS:
        active = _active(hass, entry, room)
        state = hass.states.get(active[0]) if active is not None else None
        now = state.attributes.get(ATTR_MEDIA_CONTENT_ID) if state is not None else None
        if active is None or not has_queue(hass, active[0]) or not isinstance(now, str):
            return Reply(Result.ANSWERED, f"I can't tell what's playing in {place}.")
        return await _async_start(
            hass,
            entry,
            asker,
            context,
            room,
            [now],
            "more like this",
            title=f"Music like {_title(state) or 'what was playing'}",
            similar=True,
        )
    if asked.act is Act.SURPRISE:
        # As the household's "Surprise me" always did: a genre by chance.
        item, answered = await async_any_genre(hass)
        asked = replace(asked, what="any genres", shuffle=True)
    elif asked.uri is not None:
        artists = (asked.artist,) if asked.artist else ()
        item, answered = Item(asked.kind or TRACK, asked.uri, asked.what, artists), True
    else:
        item, answered = await _async_choose(hass, context, asked)
    if not answered:
        return Reply(Result.ANSWERED, _NOT_NOW)
    if item is None:
        by = f" by {asked.artist}" if asked.artist else ""
        return Reply(Result.ANSWERED, f"I couldn't find {asked.what}{by} in your music.")
    return await _async_start(
        hass,
        entry,
        asker,
        context,
        room,
        [item.uri],
        _called(item),
        title=_called(item),
        shuffle=asked.shuffle,
        enqueue=asked.enqueue,
        found_for=asked.found_for,
    )


# --- Everything else ------------------------------------------------------------------------


def _title(state: State | None) -> str | None:
    """What a player says it plays."""
    if state is None or not (title := state.attributes.get(ATTR_MEDIA_TITLE)):
        return None
    artist = state.attributes.get(ATTR_MEDIA_ARTIST)
    return f"{title} by {artist}" if artist else str(title)


def _playing(state: State, place: str) -> Reply:
    if (title := _title(state)) is None:
        return Reply(Result.ANSWERED, f"Something is playing in {place}, but it doesn't say what.")
    paused = " It's paused." if state.state == STATE_PAUSED else ""
    return Reply(Result.ANSWERED, f"{title} is playing in {place}.{paused}")


def _playing_anywhere(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> Reply:
    """What plays in each Place they may see, when nothing says which one they mean (DL-306)."""
    if (no := _refusal(hass, entry, asker, Act.PLAYING, [])) is not None:
        return no
    found = _with_music(hass, entry)
    found = [r for r in found if _is_playing(hass, entry, r)] or found
    said = []
    for room in found:
        active = _active(hass, entry, room)
        state = hass.states.get(active[0]) if active is not None else None
        if state is not None and _refusal(hass, entry, asker, Act.PLAYING, [room]) is None:
            said.append(_playing(state, the(room.names[0])).text)
    if found and not said:
        return refused("I can't tell you what's playing.", asker)
    return Reply(Result.ANSWERED, " ".join(said) or "I don't see any music playing.")


def _speakers_of(
    hass: HomeAssistant, entry: HTBWConfigEntry, room: Room, speaker: str
) -> list[str]:
    """The names of what plays there: of each speaker, where they play as one."""
    group = speaker_group(hass, entry, room.place_id)
    used = [speaker]
    if group is not None and speaker == group[1]:
        used = [s for s in place_speakers(hass, entry, room.place_id) if s != speaker] or used
    return [s.name for entity_id in used if (s := hass.states.get(entity_id)) is not None]


def playing_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str | None = None
) -> list[dict[str, Any]]:
    """What plays in this Place, or in every one, as "What's playing?" tells them (DL-317).

    Only Places with music, and only those this signed-in user may ask about.
    """
    if not offered(hass, entry):
        return []
    asker = Asker(linked_person_id(hass, user), user)
    view = []
    for room in rooms(hass, entry):
        if place_id is not None and room.place_id != place_id:
            continue
        active = _active(hass, entry, room)
        state = hass.states.get(active[0]) if active is not None else None
        if active is None or state is None:
            continue
        if _refusal(hass, entry, asker, Act.PLAYING, [room]) is not None:
            continue
        a = state.attributes
        level = a.get(ATTR_MEDIA_VOLUME_LEVEL)
        view.append(
            {
                "place_id": room.place_id,
                "name": room.names[0],
                "title": a.get(ATTR_MEDIA_TITLE) or None,
                "artist": a.get(ATTR_MEDIA_ARTIST) or None,
                "paused": state.state == STATE_PAUSED,
                # Music Assistant's own needs no mention; anything else says where it comes from.
                "source": None if has_queue(hass, active[0]) else a.get(ATTR_INPUT_SOURCE) or None,
                "volume": round(level * 100) if isinstance(level, int | float) else None,
                "speakers": _speakers_of(hass, entry, room, active[1]),
            }
        )
    return sorted(view, key=lambda row: str(row["name"]).casefold())


async def _async_last_played(
    hass: HomeAssistant, entry: HTBWConfigEntry, room: Room, *, only_before: bool = False
) -> Reply:
    """From Home Assistant's own history, with what plays now told apart.

    ``only_before``: they asked for the one before it, so what plays now isn't named.
    """
    place = the(room.names[0])
    if not keeps_history(hass):
        return Reply(Result.ANSWERED, "Home Assistant isn't keeping a history, so I can't tell.")
    speakers = list(place_speakers(hass, entry, room.place_id))
    if (group := speaker_group(hass, entry, room.place_id)) is not None:
        speakers.insert(0, group[1])
    # Music Assistant's word goes before the speaker's own.
    players = list(dict.fromkeys([*(t for s in speakers if (t := player_for(hass, s))), *speakers]))
    now = [found for p in players if (found := song(hass.states.get(p))) is not None]
    last = await async_last_song(hass, players, now)
    current = f"{now[0].called} is playing in {place} now. " if now and not only_before else ""
    if last is None:
        before = f" before {'this one' if only_before else 'that'}" if now else ""
        return Reply(
            Result.ANSWERED,
            f"{current}I don't see any music in {place}{before} in the last few days.",
        )
    played, at = last
    when = when_was(at, dt_util.utcnow())
    if now and only_before:
        return Reply(Result.ANSWERED, f"Before this one it was {played.called}, {when}.")
    if now:
        return Reply(Result.ANSWERED, f"{current}Before that it was {played.called}, {when}.")
    return Reply(Result.ANSWERED, f"The last song in {place} was {played.called}, {when}.")


async def _async_control(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asked: MusicAsked, room: Room
) -> Reply:
    place = the(room.names[0])
    context = _context(hass, asker)
    talk = _talk(hass, entry, asker, room)
    user = asker.user.id if asker.user is not None else None
    if asked.act in (Act.VOLUME, Act.LOUDER, Act.QUIETER):
        step = STEP if asked.act is Act.LOUDER else -STEP
        level = await async_change_volume(
            hass,
            entry,
            room.place_id,
            lambda now: asked.level if asked.level is not None else now + step,
            user,
        )
        if level is None:
            return Reply(Result.ANSWERED, f"I can't change the volume in {place} right now.")
        return _done(
            talk, lambda _music, where: f"The volume{f' in {place}' if where else ''} is {level}."
        )
    active = _active(hass, entry, room)
    stopped = None
    if active is None and asked.act is Act.RESUME:
        active = stopped = _stopped(hass, entry, room)
    state = hass.states.get(active[0]) if active is not None else None
    if active is None or state is None:
        if asked.act is Act.RESUME:
            return Reply(
                Result.ANSWERED,
                f"Nothing is paused in {place}. Tell me what to play, such as an artist, a "
                "playlist or a genre.",
            )
        return Reply(Result.ANSWERED, f"I don't see any music playing in {place}.")
    if asked.act is Act.PLAYING:
        return _playing(state, place)
    data: dict[str, object] = {ATTR_ENTITY_ID: active[0]}
    if asked.act in (Act.SHUFFLE_ON, Act.SHUFFLE_OFF):
        on = asked.act is Act.SHUFFLE_ON
        data["shuffle"] = on
        action, said = "shuffle_set", f"Shuffle is {'on' if on else 'off'}"
    else:
        action, said = _SERVICES[asked.act]
    if asked.act in (Act.PAUSE, Act.STOP):
        # All of it: another speaker there may be playing too.
        more = [player for player, _ in _others(hass, entry, room, STATE_PLAYING)]
        if extra := [player for player in more if player != active[0]]:
            data[ATTR_ENTITY_ID] = [active[0], *extra]

    def _words(_music: bool, where: bool) -> str:
        return f"{said}{f' in {place}' if where else ''}."

    told = asked.act is Act.RESUME and await _async_tell_first(hass, entry, asker, talk, _words)
    if stopped is not None:
        await async_start_at_resume(hass, entry, room.place_id)
    if await async_act(hass, context, MEDIA_PLAYER_DOMAIN, action, data) is None:
        return Reply(Result.ANSWERED, f"The speaker in {place} couldn't do that.")
    if asked.act is Act.STOP:
        async_unfollow(entry, followed_in(entry, room.place_id))
    if (act := _RECORDED.get(asked.act)) is not None:
        async_note(hass, entry, asker, act, room, what=_title(state))
    return _done(talk, _words, told=told)


async def _async_move(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, origin: Room, target: Room
) -> Reply:
    here, there = the(origin.names[0]), the(target.names[0])
    if origin.place_id == target.place_id:
        return Reply(Result.ANSWERED, f"That's already in {there}.")
    active = _active(hass, entry, origin)
    if active is None:
        return Reply(
            Result.ANSWERED,
            f"I don't see any music playing in {here}. If it was started from a phone, I can't see "
            "or move it.",
        )
    if _is_playing(hass, entry, target):
        return Reply(
            Result.ANSWERED, f"Music is already playing in {there}, so I can't move it there."
        )
    if not has_queue(hass, active[0]):
        return Reply(
            Result.ANSWERED,
            "That music was started from a phone or another app, so I can't move it.",
        )
    player = await _async_target(hass, entry, target)
    if player is None:
        return Reply(
            Result.ANSWERED, f"Music Assistant can't play on the speaker in {there} right now."
        )
    talk = _talk(hass, entry, asker, target)

    def _words(_music: bool, where: bool) -> str:
        return f"The music is now {f'in {there}' if where else 'here'}."

    told = await _async_tell_first(hass, entry, asker, talk, _words)
    if not await _async_carry(hass, entry, asker, (origin, active[0]), (target, player)):
        return Reply(Result.ANSWERED, f"I couldn't move the music to {there}.")
    # Where somebody put it is where it stays.
    async_unfollow(entry, followed_in(entry, origin.place_id))
    return _done(talk, _words, told=told)


async def _async_carry(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    origin: tuple[Room, str],
    target: tuple[Room, str],
    *,
    followed: bool = False,
) -> bool:
    """Move the music with its queue, from one Room's player to another's."""
    what = _title(hass.states.get(origin[1]))
    await async_start_at_resume(hass, entry, target[0].place_id)
    if not await async_move(hass, _context(hass, asker), origin[1], target[1]):
        return False
    await async_new_music(hass, entry, target[0].place_id)
    async_note(hass, entry, asker, MOVED, origin[0], what=what, to=target[0], followed=followed)
    return True


# --- Music that follows somebody (DL-312) ---------------------------------------------------


def _follow(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room | None) -> Reply:
    """Have the music follow them from now on: theirs here, or the only one that plays."""
    if (no := _own(asker)) is not None:
        return no
    if not best_readings(hass, entry, asker.person_id or ""):
        return Reply(
            Result.ANSWERED,
            "I need a watch or phone of yours that tells me which room you're in. You can turn one "
            "on under Device Trackers, on your page in BehavesWell.",
        )
    by_id = {r.place_id: r for r in rooms(hass, entry)}
    playing = [r for r in by_id.values() if _is_playing(hass, entry, r)]
    if room is not None:
        playing = [r for r in playing if r.place_id == room.place_id] or playing
    if len(playing) != 1:
        return Reply(
            Result.ANSWERED,
            "Music is playing in more than one room. Ask me again in the room with the music you "
            "want."
            if playing
            else "I don't see any music playing that could follow you.",
        )
    origin = playing[0]
    here = the(origin.names[0])
    if (no := _refusal(hass, entry, asker, Act.FOLLOW, [origin])) is not None:
        return no
    active = _active(hass, entry, origin)
    if active is None or not has_queue(hass, active[0]):
        return Reply(
            Result.ANSWERED,
            "That music was started from a phone or another app, so it can't follow you.",
        )
    before = followed_in(entry, origin.place_id)
    if before is not None and before.person_id != asker.person_id:
        return Reply(Result.ANSWERED, f"The music in {here} is already following somebody else.")

    def _music(place_id: str) -> tuple[bool, bool]:
        found = {r.place_id: r for r in rooms(hass, entry)}.get(place_id)
        if found is None:
            return False, False
        return _active(hass, entry, found) is not None, _is_playing(hass, entry, found)

    async def _carry(following: Following, place_id: str) -> bool:
        return await _async_take_along(hass, entry, following, place_id)

    async_follow(hass, entry, asker, origin.place_id, _music, _carry)
    async_note(hass, entry, asker, FOLLOW, origin, what=_title(hass.states.get(active[0])))
    return Reply(
        Result.ANSWERED, 'The music will follow you. Say "Leave it here" when it should stay.'
    )


async def _async_take_along(
    hass: HomeAssistant, entry: HTBWConfigEntry, following: Following, place_id: str
) -> bool:
    """Take the music to the Room they went to, if it may and can be there; nothing is said."""
    asker = following.asker
    by_id = {r.place_id: r for r in rooms(hass, entry)}
    origin, target = by_id.get(following.place_id), by_id.get(place_id)
    if (
        origin is None
        or target is None
        or following.failed == place_id
        or (asker.user is not None and not asker.user.is_active)
        or not speakers_now(hass, entry, place_id)
        or _refusal(hass, entry, asker, Act.MOVE, [origin, target]) is not None
    ):
        return False
    if _is_playing(hass, entry, target):
        if following.told != place_id:
            following.told = place_id
            await async_say_first(
                hass,
                entry,
                area_id=target.areas[0],
                # Without the voice assistant they asked, the home's own voice says it.
                satellite_id=asker.satellite_id or "",
                text="Music is already playing here, so I left yours where it was.",
            )
        return False
    active = _active(hass, entry, origin)
    player = await _async_target(hass, entry, target)
    if active is None or not has_queue(hass, active[0]) or player is None:
        return False
    moved = await _async_carry(
        hass, entry, asker, (origin, active[0]), (target, player), followed=True
    )
    # Not tried again until they have been somewhere else.
    following.failed = None if moved else place_id
    return moved


def _unfollow(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asked: MusicAsked, room: Room | None
) -> Reply:
    """Leave it where it is: their own, or what follows somebody from the Room they ask in."""
    own = entry.runtime_data.followed.people.get(asker.person_id or "")
    following = own or (followed_in(entry, room.place_id) if room is not None else None)
    if following is None:
        if not asked.named:
            return UNKNOWN
        return Reply(Result.ANSWERED, "The music isn't following anybody here.")
    place = {r.place_id: r for r in rooms(hass, entry)}.get(following.place_id)
    if own is None and place is not None:
        if (no := _refusal(hass, entry, asker, asked.act, [place])) is not None:
            return no
    async_unfollow(entry, following)
    if place is not None:
        async_note(hass, entry, asker, STAY, place)
    where = f" in {the(place.names[0])}" if place is not None else " where it is"
    return Reply(Result.ANSWERED, f"The music stays{where}.")


def following_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """What a Person's own page says while music follows them (DL-315); None for anybody else.

    ``to`` is the Place they seem to have gone to while the music isn't there. Where their
    devices are is said elsewhere on the page.
    """
    following = entry.runtime_data.followed.people.get(person_id)
    if following is None or linked_person_id(hass, user) != person_id:
        return None
    by_id = {r.place_id: r for r in rooms(hass, entry)}
    place, going = by_id.get(following.place_id), by_id.get(following.going or "")
    away = place is not None and going is not None and going.place_id != place.place_id
    if following.paused:
        state = "paused"
    elif not away:
        state = "here"
    elif following.told == following.going:
        state = "busy"
    else:
        state = "stays" if following.stays else "pending"
    return {
        "state": state,
        "in": the(place.names[0]) if place is not None else None,
        "to": the(going.names[0]) if away and going is not None else None,
    }


@callback
def async_stop_following(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> str | None:
    """Their page's Stop following, as "Stop following me" does; where the music stays.

    Only the music that follows whoever is signed in, so there is nobody else's to ask for.
    """
    asker = Asker(linked_person_id(hass, user), user)
    following = entry.runtime_data.followed.people.get(asker.person_id or "")
    if following is None:
        return None
    place = {r.place_id: r for r in rooms(hass, entry)}.get(following.place_id)
    async_unfollow(entry, following)
    if place is None:
        return None
    async_note(hass, entry, asker, STAY, place)
    return the(place.names[0])


async def async_music(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asked: MusicAsked
) -> Reply:
    """Do what was asked of the music."""
    if not offered(hass, entry):
        return UNKNOWN
    by_id = {r.place_id: r for r in rooms(hass, entry)}
    here = room_of(hass, entry, asker.area_id)
    if asked.act is Act.FOLLOW:
        return _follow(hass, entry, asker, by_id.get(asked.room or "") or here)
    if asked.act is Act.UNFOLLOW:
        return _unfollow(hass, entry, asker, asked, by_id.get(asked.room or "") or here)
    if asked.act is Act.MOVE and asked.room is None:
        if here is None:
            return Reply(Result.ANSWERED, "Which room should it move to? Please name it.")
        asked = replace(asked, room=here.place_id)
    room = by_id.get(asked.origin or "") if asked.act is Act.MOVE else by_id.get(asked.room or "")
    if room is None and asked.act is Act.MOVE and here is not None:
        # "Move this music to the Den", said in the Den, is about music somewhere else.
        room = here if here.place_id != asked.room else None
    elif room is None:
        room = here
    if room is None and asked.act is Act.PLAYING and (asked.named or _with_music(hass, entry)):
        return _playing_anywhere(hass, entry, asker)
    if room is None and asked.act not in (
        Act.PLAY,
        Act.MY_PLAYLIST,
        Act.HOUSE_PLAYLIST,
        Act.FAVORITES,
        Act.SURPRISE,
        Act.LAST_PLAYED,
    ):
        # Nobody has to name the only Place with music. What is paused elsewhere counts only
        # while nothing plays, or when they want to go on with it.
        found = [
            r
            for r in _with_music(hass, entry)
            if asked.act is not Act.MOVE or r.place_id != asked.room
        ]
        if asked.act not in (Act.RESUME, Act.MUSIC):
            found = [r for r in found if _is_playing(hass, entry, r)] or found
        room = found[0] if len(found) == 1 else None
    if room is None:
        if not asked.named:
            return UNKNOWN if asked.act is not Act.PLAY else _WHICH_ROOM
        if asked.act is Act.MOVE:
            return Reply(Result.ANSWERED, "Which room is the music in? Please say it with both.")
        return _WHICH_ROOM
    if asked.act is Act.MUSIC:
        asked = replace(asked, act=_some_music(hass, entry, asker, room))
    # A short word such as "stop" is about the music only while there is some.
    if (
        not asked.named
        and asked.act is not Act.PLAY
        and _active(hass, entry, room) is None
        and (asked.act is not Act.RESUME or _stopped(hass, entry, room) is None)
    ):
        return UNKNOWN
    target = by_id.get(asked.room or "") if asked.act is Act.MOVE else None
    places = [room, target] if target is not None else [room]
    for place in places:
        # What was played is known without the speaker being there now.
        there = place_speakers if asked.act in PAST else speakers_now
        # What already plays there can be asked about, stopped or moved with none chosen.
        going_on = (
            place is room and asked.act not in _STARTING and _active(hass, entry, room) is not None
        )
        if not there(hass, entry, place.place_id) and not going_on:
            return Reply(
                Result.ANSWERED,
                f"There's no speaker to use in {the(place.names[0])}. It's chosen in its Setup, "
                "as Play Media or Spoken response output.",
            )
    if (no := _refusal(hass, entry, asker, asked.act, places)) is not None:
        return no
    if asked.act in PAST:
        only = asked.act is Act.PLAYED_BEFORE
        return await _async_last_played(hass, entry, room, only_before=only)
    if target is not None:
        return await _async_move(hass, entry, asker, room, target)
    if asked.act in _STARTING:
        return await _async_play(hass, entry, asker, asked, room)
    return await _async_control(hass, entry, asker, asked, room)


def _room_names(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, str]:
    return {plain(n).removeprefix("the "): r.place_id for r in rooms(hass, entry) for n in r.names}


async def async_find_music(
    hass: HomeAssistant, asker: Asker, what: str, artist: str | None, kind: str | None
) -> Item | None:
    """What a suggestion names, if Music Assistant has it: only that can be played (DL-320)."""
    asked = MusicAsked(Act.PLAY, what, what, kind, artist)
    return (await _async_choose(hass, _context(hass, asker), asked))[0]


def called_in_full(item: Item) -> str:
    """Its name, with whose it is."""
    return _called(item)


def suggested(
    hass: HomeAssistant, entry: HTBWConfigEntry, text: str, item: Item, *, just_now: bool
) -> MusicAsked | None:
    """The request, when it is for what was suggested: by "Yes" just after, or by its name."""
    if not offered(hass, entry):
        return None
    names = _room_names(hass, entry)
    yes, room = accepts(text, names)
    if not (yes and just_now):
        asked = read_music(text, names)
        if asked is None or asked.act is not Act.PLAY or asked.enqueue is not None:
            return None
        by = {w for a in item.artists for w in stems(a)}
        if (
            stems(item.name) not in (stems(asked.what), stems(asked.whole))
            or not set(stems(asked.artist or "")) <= by
        ):
            return None
        room = asked.room
    return MusicAsked(
        Act.PLAY,
        item.name,
        kind=item.kind,
        artist=next(iter(item.artists), None),
        room=room,
        named=True,
        uri=item.uri,
    )


def picks(hass: HomeAssistant, entry: HTBWConfigEntry, text: str) -> Pick | None:
    """Whether the home is to pick the music itself."""
    return read_pick(text, _room_names(hass, entry)) if offered(hass, entry) else None


async def async_music_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Do what BehavesWell understands by itself; ``UNKNOWN`` for anything else."""
    asked = read_music(text, _room_names(hass, entry)) if offered(hass, entry) else None
    return await async_music(hass, entry, asker, asked) if asked is not None else UNKNOWN


async def async_music_named(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    asked: MusicAsked,
    room: str | None,
    origin: str | None,
) -> Reply:
    """As the home's AI source asks, with Rooms by their names."""
    names = _room_names(hass, entry)
    places = [names.get(plain(n).removeprefix("the ")) if n else None for n in (room, origin)]
    for name, place in zip((room, origin), places, strict=True):
        if name and place is None:
            known = ", ".join(r.names[0] for r in rooms(hass, entry))
            return Reply(Result.ANSWERED, f"There's no room called {name}. The rooms are: {known}.")
    asked = replace(asked, named=True, room=places[0], origin=places[1])
    return await async_music(hass, entry, asker, asked)


__all__ = [
    "async_find_music",
    "async_music",
    "async_music_by_words",
    "async_music_named",
    "called_in_full",
    "chosen_by",
    "offered",
    "own_context",
    "picks",
    "suggested",
]
