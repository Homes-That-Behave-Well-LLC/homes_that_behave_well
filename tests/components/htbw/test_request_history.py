"""Who started, stopped or moved the music (DL-307; WP-30B). Synthetic data only."""

# ruff: noqa: F811

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.htbw import request_history
from custom_components.htbw.assist_requests import Asker, rooms
from custom_components.htbw.const import STORE_TRUTH
from custom_components.htbw.request_history import async_forget_old, requests_made
from custom_components.htbw.room_volumes import truth_section
from custom_components.htbw.websocket import COMMAND_OVERVIEW_GET

from .test_assist import ALEX, SAM, _ok, _permit, house  # noqa: F401
from .test_music import DEN, Music, Talk, _study, music, talk  # noqa: F401
from .test_room_volumes import sound  # noqa: F401
from .test_tracker_evidence import _device

GUEST = "guest"


async def _activity(client: Any, subject: str) -> dict[str, Any] | None:
    view = await _ok(client, {"type": COMMAND_OVERVIEW_GET, "subject": subject})
    found: dict[str, Any] | None = view["activity"]
    return found


async def _asked(client: Any, subject: str) -> list[dict[str, Any]]:
    found = await _activity(client, subject)
    return [i for i in (found or {"items": []})["items"] if "request" in i]


async def _keep(made: Music, records: list[Any]) -> None:
    stores = made.sound.house.entry.runtime_data.stores
    assert stores is not None

    def _apply(content: dict[str, Any]) -> None:
        content["requests"] = {"music": records}

    await stores.async_commit(STORE_TRUTH, _apply)


async def test_only_what_starts_stops_or_moves_music_is_kept(
    hass: HomeAssistant, music: Music
) -> None:
    """BW-REQ-2649: not a question, a volume, the next song, or what couldn't be done."""
    entry, den = music.sound.house.entry, music.sound.house.den
    study = await _study(music)
    music.genres = ["Jazz"]
    await music.den("Play jazz")
    music.queue(DEN)
    for other in ("What is playing?", "Next song", "Set the volume to 30", "Play jazz next"):
        await music.den(other)
    await music.den("Pause the music")
    music.fails.add("media_stop")
    await music.den("Stop the music")
    music.fails.clear()
    await music.den("Move the music to the Study")
    await hass.async_block_till_done()
    made = requests_made(entry)
    assert [r["act"] for r in made] == ["started", "paused", "moved"]
    assert made[0]["what"] == "Jazz" and made[0]["place"] == den
    assert (made[2]["place"], made[2]["to"]) == (den, study)
    assert {(r["person"], r["how"]) for r in made} == {(ALEX, "signed_in")}


async def test_who_asked_is_shown_where_it_may_be(hass: HomeAssistant, talk: Talk) -> None:
    """BW-REQ-2650, BW-REQ-2652: in the Room with the name, on their page, Guest's with why."""
    house, den = talk.music.sound.house, f"place:{talk.music.sound.house.den}"
    await talk.hear("Play jazz")
    talk.band = "low"
    talk.music.queue(DEN)
    await talk.hear("Stop the music")
    await hass.async_block_till_done()

    # Alex's own page has Alex's request, and how they were known.
    (own,) = await _asked(house.alex, f"person:{ALEX}")
    assert (own["kind"], own["name"], own["actor"]["who"]) == ("music_started", "Jazz", "you")
    known = own["request"]["known"]
    assert (known["how"], known["band"], known["match"]) == ("evidence", "high", "high")
    assert await _asked(house.sam, f"person:{SAM}") == []

    # The Room has both, newest first. Another member sees who, not how it was known.
    stopped, started = await _asked(house.sam, den)
    assert stopped["actor"] == {"who": "guest", "name": None}
    assert started["actor"]["who"] == "person" and started["actor"]["name"]
    assert started["request"]["known"] is None and stopped["request"]["known"] is None

    # Guest's page says why, and how many, and never who it might have been.
    guest = await _activity(house.sam, GUEST)
    assert guest is not None and guest["identified"] == {"requests": 2, "unidentified": 1}
    (unknown,) = [i for i in guest["items"] if "request" in i]
    assert unknown["request"]["known"]["why"] == "not_sure"
    assert ALEX not in str(unknown)
    assert await _activity(house.alex, GUEST) is None, "for administrators"


async def test_a_guest_sees_what_happened_without_the_name(
    hass: HomeAssistant, music: Music, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2650: and so does a screen nobody in the household is signed in to."""
    music.genres = ["Jazz"]
    await music.den("Play jazz")
    await hass.async_block_till_done()
    house = music.sound.house
    with monkeypatch.context() as patch:
        patch.setattr("custom_components.htbw.activity.is_administrator", lambda _u: False)
        patch.setattr("custom_components.htbw.activity.linked_person_id", lambda *_: None)
        (seen,) = await _asked(house.sam, f"place:{house.den}")
    assert seen["actor"] == {"who": "someone", "name": None}
    assert seen["request"]["asked_in"] is None
    # Who may not ask what plays there isn't told what was played there either.
    await _permit(house.sam, "music", [], [])
    assert await _asked(house.alex, f"place:{house.den}") == []


async def test_where_it_came_from_is_kept_and_shown(
    hass: HomeAssistant, music: Music, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2659: the voice assistant, or what it was typed in and a shared screen's account."""
    house = music.sound.house
    entry, here = house.entry, {"area_id": house.den}
    (den,) = [r for r in rooms(hass, entry) if r.place_id == house.den]
    alex, tablet = house.users["alex"], house.users["tablet"]
    origin: tuple[str, str] | None = (alex.id, "apple_app")
    monkeypatch.setattr(request_history, "current_origin", lambda _h: origin)
    hass.states.async_set("assist_satellite.plain", "idle", {"friendly_name": "Plain Voice"})
    device = _device(hass, "synthetic_voice", identifiers={("voice", "den")})
    dr.async_get(hass).async_update_device(device, name_by_user="Den Voice")
    made = er.async_get(hass).async_get_or_create(
        "assist_satellite", "synthetic", "named", device_id=device
    )

    async def _note(asker: Asker) -> dict[str, Any]:
        request_history.async_note(hass, entry, asker, "started", den)
        await hass.async_block_till_done()
        last = requests_made(entry)[-1]
        return {f: last[f] for f in ("with", "device", "account") if last[f] is not None}

    assert await _note(Asker(ALEX, alex, **here)) == {"with": "apple_app"}
    # Never another connection's.
    assert await _note(Asker(ALEX, tablet, **here)) == {"account": tablet.name}
    origin = (tablet.id, "browser")
    assert await _note(Asker(None, tablet)) == {"with": "browser", "account": tablet.name}
    origin = None
    assert await _note(Asker(ALEX, alex, **here)) == {}
    heard = Asker(ALEX, voice=True, band="high", satellite_id="assist_satellite.plain", **here)
    assert await _note(heard) == {"device": "Plain Voice"}
    assert await _note(replace(heard, satellite_id=made.entity_id)) == {"device": "Den Voice"}
    assert await _note(replace(heard, satellite_id="assist_satellite.gone")) == {}
    assert await _note(replace(heard, satellite_id=None)) == {}

    own = await _asked(house.alex, f"person:{ALEX}")
    assert {i["request"]["device"] for i in own} == {"Plain Voice", "Den Voice", None}
    assert {i["request"]["with"] for i in own} == {"apple_app", None}
    with monkeypatch.context() as patch:
        patch.setattr("custom_components.htbw.activity.is_administrator", lambda _u: False)
        patch.setattr("custom_components.htbw.activity.linked_person_id", lambda *_: None)
        seen = await _asked(house.sam, f"place:{house.den}")
    assert seen and {i["request"][f] for i in seen for f in ("with", "device", "account")} == {None}
    assert {i["request"]["known"] for i in seen} == {None}, "also where nobody was known"


async def test_ten_days_are_kept(hass: HomeAssistant, music: Music) -> None:
    """BW-REQ-2651: older ones are not shown, and are removed at the next start."""
    entry = music.sound.house.entry
    music.genres = ["Jazz"]
    await music.den("Play jazz")
    await hass.async_block_till_done()
    (made,) = requests_made(entry)
    old = {**made, "at": (dt_util.utcnow() - timedelta(days=10, minutes=1)).isoformat()}
    await _keep(music, [old, made])
    assert requests_made(entry) == [made]
    async_forget_old(hass, entry)
    await hass.async_block_till_done()
    assert (truth_section(entry, "requests") or {})["music"] == [made]
    async_forget_old(hass, entry)


async def test_what_cannot_be_read_is_said_and_left_alone(
    hass: HomeAssistant, music: Music, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The music still plays, and nothing is overwritten."""
    house = music.sound.house
    await _keep(music, [{"at": "yesterday"}])
    with pytest.raises(ValueError, match="malformed"):
        requests_made(house.entry)
    music.genres = ["Jazz"]
    assert (await music.den("Play jazz")).text == "Playing Jazz in the Den."
    async_forget_old(hass, house.entry)
    await hass.async_block_till_done()
    found = await _activity(house.sam, f"place:{house.den}")
    assert found is not None and found["items"] is None
    monkeypatch.setattr(request_history, "truth_section", lambda *_: None)
    with pytest.raises(ValueError, match="cannot be read"):
        requests_made(house.entry)
    monkeypatch.setattr(house.entry.runtime_data, "stores", None)
    await music.den("Play jazz")
    await hass.async_block_till_done()
