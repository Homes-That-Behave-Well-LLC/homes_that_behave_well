"""Reads what is asked of the music, in the home's own words (WP-60; DL-301).

As ``assist_words``: the Rooms' names are the household's, the words around them are few and
fixed, and only whole sentences are understood. What is to be played is kept as it was said,
because titles are written in every possible way. Pure functions over text.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import StrEnum

from .assist_words import plain

ARTIST, ALBUM, TRACK, PLAYLIST = "artist", "album", "track", "playlist"
RADIO, PODCAST, AUDIOBOOK, GENRE = "radio", "podcast", "audiobook", "genre"
# What Home Assistant's search can be asked for; genres are looked up apart.
SEARCHED = (ARTIST, ALBUM, TRACK, PLAYLIST, RADIO, PODCAST, AUDIOBOOK)


class Act(StrEnum):
    """What is wanted of the music."""

    PLAY = "play"
    MUSIC = "music"  # Some music, and no more said than that (DL-303).
    HOUSE_PLAYLIST = "house_playlist"
    MY_PLAYLIST = "my_playlist"
    FAVORITES = "favorites"
    SURPRISE = "surprise"  # A genre by chance (DL-318).
    MORE_LIKE_THIS = "more_like_this"
    RESUME = "resume"
    PAUSE = "pause"
    STOP = "stop"
    NEXT = "next"
    PREVIOUS = "previous"
    LOUDER = "louder"
    QUIETER = "quieter"
    VOLUME = "volume"
    SHUFFLE_ON = "shuffle_on"
    SHUFFLE_OFF = "shuffle_off"
    PLAYING = "playing"
    LAST_PLAYED = "last_played"
    PLAYED_BEFORE = "played_before"
    MOVE = "move"
    FOLLOW = "follow"
    UNFOLLOW = "unfollow"


class Pick(StrEnum):
    """What is wanted of the home's AI source: to play what it picks, or only to say it."""

    PLAY = "play"
    SUGGEST = "suggest"


# Short words that mean the music only while there is some ("stop", "next").
BARE = frozenset({Act.RESUME, Act.PAUSE, Act.STOP, Act.NEXT, Act.PREVIOUS})
# What was played, from Home Assistant's history.
PAST = frozenset({Act.LAST_PLAYED, Act.PLAYED_BEFORE})


@dataclass(frozen=True, slots=True)
class MusicAsked:
    """A request about music. ``room`` is the Room named, None when none was.

    ``named``: the music itself was named, so it can't be about anything else. ``whole`` is what
    was to be played before it was taken apart: "Stand By Me" is a title, not a song by "Me".
    """

    act: Act
    what: str = ""
    whole: str = ""
    kind: str | None = None
    artist: str | None = None
    room: str | None = None
    origin: str | None = None
    shuffle: bool = False
    enqueue: str | None = None
    level: int | None = None
    named: bool = False
    # The home's own pick, and what to call whoever it is for: "" without a name (DL-318).
    found_for: str | None = None
    # Exactly this one, as it was suggested (DL-320); then ``what`` is its name.
    uri: str | None = None


_MUSIC = (
    r"(?:the |this |that |my )?(?:music|song|track|album|playlist|radio|audio|podcast|audiobook)"
)
_IT = rf"(?:it|this|that|{_MUSIC})"
_PIECE = r"(?:song|track|music|album|tune)"
_HEARD = r"(?:(?:that )?(?:was |we |i |you )?(?:just )?(?:played|playing|heard|listened to))"
_BEFORE = rf"(?:just |right )?before (?:(?:this|that) one|now|{_IT})"
_KINDS = {
    **dict.fromkeys(("artist", "band", "singer"), ARTIST),
    **dict.fromkeys(("album", "record"), ALBUM),
    **dict.fromkeys(("song", "track"), TRACK),
    "playlist": PLAYLIST,
    **dict.fromkeys(("station", "radio station", "radio"), RADIO),
    "podcast": PODCAST,
    **dict.fromkeys(("audiobook", "audio book", "book"), AUDIOBOOK),
    "genre": GENRE,
}
_KIND = "|".join(sorted(_KINDS, key=len, reverse=True))
_SIMPLE: tuple[tuple[str, Act], ...] = (
    (rf"(?:pause|hold)(?: {_IT})?", Act.PAUSE),
    (rf"(?:stop|end)(?: playing)?(?: {_IT})?|turn off {_MUSIC}|turn {_MUSIC} off", Act.STOP),
    (rf"(?:resume|unpause|continue|keep playing)(?: playing)?(?: {_IT})?", Act.RESUME),
    (rf"(?:play )?(?:the )?next(?: (?:song|track|one))?|skip(?: {_IT})?", Act.NEXT),
    (r"(?:play )?(?:the )?(?:previous|last)(?: (?:song|track|one))?|go back", Act.PREVIOUS),
    (rf"(?:turn )?(?:{_IT} )?(?:up|louder)|turn up {_MUSIC}|volume up", Act.LOUDER),
    (
        rf"(?:turn )?(?:{_IT} )?(?:down|quieter|softer)|turn down {_MUSIC}|volume down",
        Act.QUIETER,
    ),
    (rf"shuffle(?: {_IT})?|turn on shuffle|(?:turn )?shuffle on", Act.SHUFFLE_ON),
    (r"(?:stop|don't) shuffl(?:e|ing)|turn off shuffle|(?:turn )?shuffle off", Act.SHUFFLE_OFF),
    (
        r"what is (?:playing|this|this song|that song)"
        r"|what (?:song|music) is (?:this|that|playing)|what are we listening to"
        rf"|who (?:is singing|sings) (?:this|that)|is {_MUSIC} playing",
        Act.PLAYING,
    ),
    (
        rf"(?:what|which) (?:was|is) (?:the )?(?:last )?(?:{_PIECE}|one|thing)(?: that| which)?"
        rf"(?: {_HEARD}| came| was on)? {_BEFORE}"
        rf"|(?:what|which) (?:{_PIECE} )?(?:played|came|was(?: (?:played|playing|on))?)(?: here)?"
        rf" {_BEFORE}"
        rf"|(?:what|which) (?:{_PIECE} )?did (?:we|i|you) (?:listen to|hear|play) {_BEFORE}"
        rf"|what (?:was|is) (?:the )?previous {_PIECE}(?: {_HEARD})?",
        Act.PLAYED_BEFORE,
    ),
    (
        rf"what (?:was|is) (?:the )?last {_PIECE}(?: {_HEARD})?"
        rf"|what (?:was|is) (?:the )?last thing {_HEARD}"
        rf"|(?:what|which) (?:{_PIECE} )?(?:played|was (?:played|playing))(?: here)?"
        r"(?: last| before| earlier)?"
        rf"|(?:what|which) (?:{_PIECE} )?did (?:we|i|you) (?:last )?(?:listen to|hear|play)"
        r"(?: last| before| earlier)?",
        Act.LAST_PLAYED,
    ),
    (r"play (?:some )?more (?:like|of) (?:this|that)|play something similar", Act.MORE_LIKE_THIS),
    (r"play (?:my|some of my) (?:favou?rites?|favou?rite (?:songs|music|tracks))", Act.FAVORITES),
    (r"play my (?:play ?list|list|music)", Act.MY_PLAYLIST),
    (r"play the (?:house|home|household) playlist", Act.HOUSE_PLAYLIST),
    (
        r"surprise me(?: with (?:some |a )?(?:music|song|genre|something))?"
        r"|play (?:me )?(?:a surprise|something random|(?:a )?random (?:music|genre))",
        Act.SURPRISE,
    ),
    (
        r"play|(?:play|put on)(?: some| the| a little)? music"
        r"|(?:play|put on) (?:something|anything)",
        Act.MUSIC,
    ),
)
_LEVEL = re.compile(
    rf"(?:(?:set|turn|change) )?(?:the )?(?:{_MUSIC} |music )?(?:volume )?(?:of {_MUSIC} )?"
    r"(?:to |at )?(?P<level>\d{1,3})(?: percent)?"
)
_MOVE = re.compile(
    rf"(?:move|transfer|send|take|bring|switch|put) {_IT}(?: from (?P<origin>.+?))?"
    r"(?: back)?(?: (?:to|into|in|over to) (?P<room>.+)|(?: over)? (?P<here>here))"
)
_FOLLOW = re.compile(
    rf"(?:(?:have|make|let) {_IT} (?:follow|come with) me"
    rf"|follow me(?: with {_IT})?|(?:take|bring) {_IT} (?:along )?with me"
    rf"|{_MUSIC} follow me)(?: (?:around|everywhere|from room to room|around the house))?"
    r"(?: (?:to|into) (?P<room>.+))?"
)
_UNFOLLOW = re.compile(
    rf"(?:stop|don't|do not|quit) (?:{_IT} )?(?:from )?follow(?:ing)? me(?: with {_IT})?"
    rf"|(?:leave|keep) {_IT} (?:in )?(?:here|this room)|stay (?:right )?here"
    rf"|(?:have |make |let )?{_IT} (?:should )?stays? (?:right )?here"
)
_WHERE = r"(?:in|on|to|into|at|for)"
_SOME = r"(?:something|some music|music|a song|an album|an artist|some songs)"
_PICKS: tuple[tuple[str, Pick], ...] = (
    (
        rf"(?:pick|choose|find|select) (?:me )?{_SOME}(?: else)?(?: (?:for me|for us))?"
        r"(?: (?:to (?:listen to|play|hear)|(?:that )?(?:i|we)(?: would| will| might| may)? like))?"
        rf"|play (?:me )?{_SOME} (?:else|(?:that |you think )?(?:i|we)"
        r"(?: would| will| might| may)? (?:like|enjoy|love))",
        Pick.PLAY,
    ),
    (
        r"what (?:music )?(?:should|could|can) (?:i|we) (?:listen to|play)"
        rf"|(?:recommend|suggest) (?:me )?{_SOME}(?: else)?(?: for me)?(?: to (?:listen to|play))?",
        Pick.SUGGEST,
    ),
)
_MIXED = re.compile(
    r"(?:\s+(?:shuffled|on shuffle|with shuffle(?: on)?)"
    r"|,?\s+(?:and |then |and then )shuffle(?: (?:it|them))?)$",
    flags=re.I,
)
_MIXABLE = (Act.MY_PLAYLIST, Act.FAVORITES, Act.HOUSE_PLAYLIST, Act.MUSIC)


def _said(text: str) -> str:
    """The sentence without the politeness around it, but with its own punctuation."""
    said = text.replace("\u2019", "'").strip()
    said = re.sub(r"[\s.!?]+$", "", said)
    said = re.sub(
        r"^(?:(?:please|hey|ok|okay|can you|could you|would you)[\s,]+)+", "", said, flags=re.I
    )
    return re.sub(r"(?:[\s,]+(?:please|for me|right now|now))+$", "", said, flags=re.I)


def _room_at_end(said: str, rooms: Mapping[str, str]) -> tuple[str | None, str]:
    """The Room a sentence ends with ("... in the Den"), and the sentence without it."""
    for name in sorted(rooms, key=len, reverse=True):
        found = re.search(
            rf"\s+{_WHERE}\s+(?:the\s+)?{re.escape(name)}(?:\s+speakers?)?$", said, flags=re.I
        )
        if found is not None:
            return rooms[name], said[: found.start()]
    here = re.search(rf"\s+(?:(?:{_WHERE}\s+)?(?:here|this room))$", said, flags=re.I)
    return None, said[: here.start()] if here is not None else said


def _room(name: str, rooms: Mapping[str, str]) -> str | None:
    return rooms.get(plain(name).removeprefix("the "))


def _to_play(said: str) -> MusicAsked | None:
    """ "Play the album Kind of Blue by Miles Davis", without its Room."""
    found = re.match(r"(?:play|put on|listen to|start playing)\s+(.+)", said, flags=re.I)
    if found is None:
        if (shuffled := re.match(r"shuffle\s+(.+)", said, flags=re.I)) is None:
            return None
        what, shuffle = shuffled[1], True
    else:
        what, shuffle = found[1], False
    enqueue = None
    if (later := re.search(r"\s+(next|later|after this)$", what, flags=re.I)) is not None:
        enqueue = "add" if later[1].casefold() == "later" else "next"
        what = what[: later.start()]
    what = re.sub(r"^(?:me\s+)?(?:some|a bit of|a little)\s+", "", what, flags=re.I)
    whole, kind = what.strip(), None
    # "The album Kind of Blue", or "my dinner playlist".
    if (first := re.match(rf"(?:the|my|an?)?\s*({_KIND})\s+(.+)", what, flags=re.I)) is not None:
        kind, what = _KINDS[first[1].casefold()], re.sub(r"^(?:called|named)\s+", "", first[2])
    elif (last := re.match(rf"(?:the|my)?\s*(.+?)\s+({_KIND})$", what, flags=re.I)) is not None:
        kind, what = _KINDS[last[2].casefold()], last[1]
    artist = None
    if (by := re.match(r"(.+)\s+by\s+(.+)$", what, flags=re.I)) is not None and kind != ARTIST:
        what, artist = by[1], by[2]
        # "Something by Adele", "the album by Adele".
        if plain(what) in {"something", "anything", "music", "songs", "a song"}:
            what, artist, kind = artist, None, ARTIST
    if kind is None and (of := re.match(r"(.+?)\s+(?:music|songs)$", what, flags=re.I)):
        what = of[1]
    if not what.strip():
        return None
    return MusicAsked(
        Act.PLAY, what, whole, kind, artist, shuffle=shuffle, enqueue=enqueue, named=bool(kind)
    )


_YES = re.compile(
    r"(?:(?:yes|yeah|yep|yup|sure|ok|okay|please do|go ahead|do it|sounds good)(?: please)?)?"
    r" ?(?:play (?:it|that|that one|this one))?"
)


def accepts(text: str, rooms: Mapping[str, str]) -> tuple[bool, str | None]:
    """Whether a suggestion is accepted ("Yes", "Play it in the den"), and the Room named."""
    room, said = _room_at_end(_said(text), rooms)
    words = plain(said)
    return bool(words) and _YES.fullmatch(words) is not None, room


def asks_another(text: str) -> bool:
    """ "Something else", which means another pick only shortly after one (DL-319)."""
    return (
        re.fullmatch(
            r"(?:no )?(?:play |pick |try |how about )?(?:something else|another(?: one)?)",
            plain(_said(text)),
        )
        is not None
    )


def read_pick(text: str, rooms: Mapping[str, str]) -> Pick | None:
    """Whether the home is to pick the music, which is for its AI source (DL-318)."""
    words = plain(_room_at_end(_said(text), rooms)[1])
    return next((pick for pattern, pick in _PICKS if re.fullmatch(pattern, words)), None)


def read_music(text: str, rooms: Mapping[str, str]) -> MusicAsked | None:
    """What was asked of the music, or None. ``rooms`` gives a Place for each plain name."""
    said = _said(text)
    if (moved := _MOVE.fullmatch(plain(said))) is not None:
        # Without a Room it is the one they are in.
        here = moved["here"] or moved["room"] in {"here", "this room"}
        if (room := None if here else _room(moved["room"], rooms)) is None and not here:
            return None
        origin = None
        if moved["origin"] and (origin := _room(moved["origin"], rooms)) is None:
            return None
        return MusicAsked(Act.MOVE, room=room, origin=origin, named=True)
    if _UNFOLLOW.fullmatch(plain(said)) is not None:
        return MusicAsked(Act.UNFOLLOW, named="follow" in plain(said))
    if (follow := _FOLLOW.fullmatch(plain(said))) is not None:
        if follow["room"] is None:
            return MusicAsked(Act.FOLLOW, named=True)
        # A Room they name is where it goes, once.
        place = _room(follow["room"], rooms)
        return MusicAsked(Act.MOVE, room=place, named=True) if place is not None else None
    # "... in the den and shuffle it", or "... shuffled in the den".
    said, last = _MIXED.subn("", said)
    room, said = _room_at_end(said, rooms)
    said, before = _MIXED.subn("", said)
    shuffle = bool(last or before)
    words = plain(said)
    # "Shuffle my playlist" is their own playlist, shuffled; "shuffle this playlist" isn't.
    own = re.sub(
        r"^shuffle (?=my (?:play ?list|list|favou?rite)|the (?:house|home|household) playlist)",
        "play ",
        words,
    )
    for pattern, act in _SIMPLE:
        if act in _MIXABLE and re.fullmatch(pattern, own) is not None:
            return MusicAsked(act, room=room, shuffle=shuffle or own != words, named=True)
    for pattern, act in _SIMPLE:
        if re.fullmatch(pattern, words) is not None:
            named = act in {*PAST, Act.SURPRISE} or bool(
                re.search(r"music|song|track|album|playlist|radio|podcast|play", words)
            )
            return MusicAsked(act, room=room, named=named)
    level = _LEVEL.fullmatch(words)
    if level is not None and "volume" in words.split() and int(level["level"]) <= 100:
        return MusicAsked(Act.VOLUME, room=room, level=int(level["level"]), named=True)
    asked = _to_play(said) if not (read_pick(text, rooms) or asks_another(text)) else None
    if asked is None:
        return None
    return replace(asked, room=room, shuffle=shuffle or asked.shuffle)


__all__ = [
    "BARE",
    "PAST",
    "SEARCHED",
    "Act",
    "MusicAsked",
    "Pick",
    "accepts",
    "asks_another",
    "read_music",
    "read_pick",
]
