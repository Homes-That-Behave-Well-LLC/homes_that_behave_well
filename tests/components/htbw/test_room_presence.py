"""Which Room somebody is probably in, and who it probably was there (WP-23; DL-280).

Verifies BW-REQ-0819 (reliability is the Person's own), BW-REQ-1213 (only an allowed device) and
BW-REQ-2495 (the device's own Room) where they decide what is shown. Synthetic data only.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, MockUser, async_fire_time_changed

from custom_components.htbw.const import MERGED_ID_PREFIX
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.identity_fusion import AssertionState, Reason
from custom_components.htbw.room_presence import (
    DETECTED_NOBODY,
    DETECTED_SOMEONE,
    DETECTED_UNKNOWN,
    REMEMBERED,
    TRAIL_KEPT,
    Reading,
    RoomTrail,
    assess_room,
    place_presence_view,
    room_presence_view,
)
from custom_components.htbw.storage import PlaceRecord
from custom_components.htbw.websocket import COMMAND_PLACE_PRESENCE, COMMAND_ROOM_PRESENCE

from .conftest import merged_place_record
from .test_caretaker_grants import ALEX, CHILD, _assign, _family
from .test_person_setup import SELF, _household
from .test_restore_check import Home, app, home  # noqa: F401
from .test_tracker_evidence import (
    AREA_SENSOR,
    PHONE,
    WATCH,
    _choose,
    _device,
    _on_person,
    _register,
    _tracked,
)

NOW = datetime(2026, 1, 1, 12, tzinfo=UTC)


def _in(
    room: str | None,
    group: str = "watch",
    person: str = "a",
    reliability: str = "high",
    **more: Any,
) -> Reading:
    values = {"since": None, "switching": False, **more}
    return Reading(
        person, f"device_tracker.{group}", room, reliability=reliability, group=group, **values
    )


def _ask(*readings: Reading, detected: str | None = None) -> tuple[AssertionState, str | None]:
    people = frozenset(r.person_id for r in readings)
    answer = assess_room("den", readings, detected, people=people, at=NOW)
    return answer.state, answer.band


KNOWN = AssertionState.KNOWN


# The rules ----------------------------------------------------------------------------------


def test_one_tracker_is_never_strong_proof_and_two_that_agree_are_stronger() -> None:
    """A device is put in the next Room easily, however reliable its Person calls it."""
    assert _ask(_in("den", reliability="very_high")) == (KNOWN, "moderate")
    assert _ask(_in("den"), _in("den", "phone")) == (KNOWN, "high")
    assert _ask(_in("den"), _in("den", "phone"), _in("den", "tag")) == (KNOWN, "high")
    assert _ask(_in("den"), _in("den")) == (KNOWN, "moderate"), "one device counts once"
    assert _ask(_in("den", reliability="low")) == (KNOWN, "low")


def test_what_a_home_does_not_have_counts_for_nothing() -> None:
    """No Room, no sensor and no answer are all neutral."""
    alone = _ask(_in("den"))
    assert _ask(_in("den"), _in(None, "phone")) == alone
    assert _ask(_in("den"), detected=DETECTED_UNKNOWN) == alone
    assert _ask(_in("den"), detected=DETECTED_SOMEONE) == alone, "somebody is never who"
    assert _ask(_in(None)) == (AssertionState.UNKNOWN, None)


def test_a_device_left_behind_or_elsewhere_lowers_the_level() -> None:
    """Nobody detected, a disagreeing device, and one that keeps switching."""
    assert _ask(_in("den", reliability="moderate"), detected=DETECTED_NOBODY) == (KNOWN, "low")
    assert _ask(_in("den"), _in("kitchen", "phone")) == (KNOWN, "low")
    assert _ask(_in("den", reliability="moderate", switching=True)) == (KNOWN, "low")


def test_a_device_that_just_lost_its_room_counts_for_less_then_not_at_all() -> None:
    """Short dropouts change nothing; the memory of a Room fades."""

    def ago(seconds: int) -> tuple[AssertionState, str | None]:
        since = NOW - timedelta(seconds=seconds)
        return _ask(_in("den", reliability="moderate", since=since))

    assert ago(9) == (KNOWN, "moderate")
    assert ago(60) == (KNOWN, "low")
    assert ago(121) == (AssertionState.UNKNOWN, None)


def test_two_people_there_are_never_told_apart() -> None:
    """Being there more certainly is not having done it."""
    readings = [_in("den"), _in("den", "phone"), _in("den", "tag", "b", "low")]
    answer = assess_room("den", readings, None, people=frozenset({"a", "b"}), at=NOW)
    assert (answer.state, answer.candidates) == (AssertionState.AMBIGUOUS, ("a", "b"))
    assert answer.reasons == (Reason.SEPARATION_NOT_MET,)


def test_the_trail_tells_walking_from_switching_and_forgets() -> None:
    """In memory for five minutes, and only while the tracker is allowed."""
    trail = RoomTrail()
    for minute, room in enumerate(("den", "hall", "kitchen", "hall")):
        trail.note("t", room, NOW + timedelta(seconds=10 * minute))
    assert not trail.switching("t", NOW + timedelta(seconds=40)), "there and back once is walking"
    trail.note("t", None, NOW + timedelta(seconds=40))
    trail.note("t", "kitchen", NOW + timedelta(seconds=50))
    assert trail.switching("t", NOW + timedelta(seconds=50))
    late = NOW + TRAIL_KEPT + timedelta(minutes=1)
    assert not trail.switching("t", late)

    trail.note("t", None, late)
    assert trail.last_room("t", late + REMEMBERED) == ("kitchen", late)
    assert trail.last_room("t", late + REMEMBERED + timedelta(seconds=1)) is None
    trail.keep_only([])
    assert not trail.knows("t")
    assert trail.last_room("t", late) is None


# With Home Assistant ------------------------------------------------------------------------


async def _follow(client: Any, person_id: str = SELF) -> dict[str, Any]:
    """Open the page: the command's result, then the first view."""
    await client.send_json_auto_id({"type": COMMAND_ROOM_PRESENCE, "person_id": person_id})
    assert (await client.receive_json())["success"]
    return await _next(client)


async def _next(client: Any) -> dict[str, Any]:
    view: dict[str, Any] = (await client.receive_json())["event"]
    return view


async def _later(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float) -> None:
    freezer.tick(seconds)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_the_page_follows_the_person_and_a_dropout(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: Any,
    hass_admin_user: MockUser,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Sent when it changes; a lost Room is remembered for a moment, then not known."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    _tracked(hass)
    client = await hass_ws_client(hass)
    assert (await _follow(client))["trackers"] == [], "nothing is used until it is allowed"
    assert (await _choose(client, "moderate"))["success"]
    await _later(hass, freezer, 6)
    view = await _next(client)
    assert (view["rooms"], view["band"], view["detected"]) == (["Office"], "moderate", None)
    assert view["others"] == {"names": [], "unnamed": False}
    assert [(t["room"], t["remembered"]) for t in view["trackers"]] == [("Office", False)]

    hass.states.async_set(AREA_SENSOR, "unknown", {"area_id": None})
    await _later(hass, freezer, 6)
    view = await _next(client)
    assert (view["rooms"], view["band"]) == (["Office"], "moderate")
    assert view["trackers"][0]["remembered"]
    freezer.tick(60)
    assert room_presence_view(hass, entry, hass_admin_user, SELF)["band"] == "low"
    freezer.tick(120)
    view = room_presence_view(hass, entry, hass_admin_user, SELF)
    assert (view["rooms"], view["band"], view["others"]) == ([], None, None)

    # Turned off: it is not used any more, and what was remembered goes at the next change.
    hass.states.async_set(AREA_SENSOR, "Kitchen")
    await hass.async_block_till_done()
    assert room_presence_view(hass, entry, hass_admin_user, SELF)["rooms"] == ["Kitchen"]
    assert (await _choose(await hass_ws_client(hass), None))["success"]
    assert room_presence_view(hass, entry, hass_admin_user, SELF)["trackers"] == []
    hass.states.async_set(AREA_SENSOR, "Office")
    await hass.async_block_till_done()
    tracker = er.async_get(hass).async_get(WATCH)
    assert tracker is not None and not entry.runtime_data.room_trail.knows(tracker.id)


async def test_two_devices_that_disagree_leave_the_room_unclear(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """BW-REQ-2553: no Room is picked between equals; the more reliable device decides."""
    await _household(hass, tmp_path, hass_admin_user)
    _tracked(hass)
    phone = er.async_get(hass).async_get(PHONE)
    assert phone is not None
    _register(hass, "sensor.synthetic_phone_area", phone.device_id)
    hass.states.async_set("sensor.synthetic_phone_area", "Kitchen")
    client = await hass_ws_client(hass)
    for tracker in (WATCH, PHONE):
        assert (await _choose(client, "high", tracker=tracker))["success"]
    view = await _follow(client)
    assert (view["rooms"], view["band"], view["others"]) == (["Kitchen", "Office"], "low", None)
    # The one called more reliable decides, and the level stays lowered.
    assert (await _choose(client, "very_high"))["success"]
    view = await _follow(await hass_ws_client(hass))
    assert (view["rooms"], view["band"]) == (["Office"], "low")
    hass.states.async_set("sensor.synthetic_phone_area", "Office")
    other = await hass_ws_client(hass)
    view = await _follow(other)
    assert (view["rooms"], view["band"]) == (["Office"], "high")


async def test_only_the_person_and_their_caretaker_see_where_they_are(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """An administrator is not told; another Person there is not named to one who may not see."""
    _, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex = members[ALEX][1]
    assert (await _assign(admin, ALEX))["success"]
    _tracked(hass, CHILD)
    tag = _device(hass, "synthetic_tag", identifiers={("synthetic_tag", "alex")})
    _register(hass, "device_tracker.alex_tag", tag)
    _register(hass, "sensor.alex_tag_area", tag)
    hass.states.async_set("sensor.alex_tag_area", "Office")
    _on_person(hass, ALEX, "device_tracker.alex_tag")
    assert (await _choose(alex, "high", CHILD))["success"]
    assert (await _choose(alex, "high", ALEX, "device_tracker.alex_tag"))["success"]

    assert await _follow(admin, CHILD) == {"access": "private"}
    view = await _follow(alex, CHILD)
    assert view["rooms"] == ["Office"]
    assert view["others"]["names"], "the caretaker's own name"
    assert not view["others"]["unnamed"]
    with patch(
        "custom_components.htbw.room_presence.may_see_trackers",
        side_effect=lambda _h, _e, _u, person: person == CHILD,
    ):
        other = await hass_ws_client(hass)
        view = await _follow(other, CHILD)
    assert view["others"] == {"names": [], "unnamed": True}


async def test_what_cannot_be_read_is_said(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """Never shown as nobody anywhere."""
    await _household(hass, tmp_path, hass_admin_user)
    _tracked(hass)
    client = await hass_ws_client(hass)
    with patch("custom_components.htbw.room_presence.tracker_permissions", side_effect=ValueError):
        assert await _follow(client) == {"access": "unavailable"}
        hass.states.async_set(AREA_SENSOR, "Kitchen")
        await hass.async_block_till_done()
    with patch("custom_components.htbw.room_presence.trust_content", return_value=None):
        assert await _follow(await hass_ws_client(hass)) == {"access": "unavailable"}
    with patch("custom_components.htbw.websocket.household_entry", return_value=None):
        assert await _follow(await hass_ws_client(hass)) == {"access": "unavailable"}


@pytest.mark.parametrize(
    ("states", "detected", "band"),
    [
        ({"occupancy": "on"}, DETECTED_SOMEONE, "moderate"),
        ({"occupancy": "off"}, DETECTED_NOBODY, "low"),
        ({"occupancy": "off", "motion": "on"}, DETECTED_SOMEONE, "moderate"),
        ({"motion": "off"}, DETECTED_UNKNOWN, "moderate"),
        ({"occupancy": "unavailable"}, DETECTED_UNKNOWN, "moderate"),
        ({"door": "on"}, None, "moderate"),
    ],
)
async def test_the_rooms_own_sensors(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: Any,
    hass_admin_user: MockUser,
    states: dict[str, str],
    detected: str | None,
    band: str,
) -> None:
    """Only sensors set up for that Place; a quiet motion sensor says nothing."""
    await _household(hass, tmp_path, hass_admin_user)
    _tracked(hass)
    client = await hass_ws_client(hass)
    assert (await _choose(client, "moderate"))["success"]
    ids = []
    for kind, state in states.items():
        ids.append(_register(hass, f"binary_sensor.office_{kind}", None))
        hass.states.async_set(f"binary_sensor.office_{kind}", state, {"device_class": kind})
    group = NamedResources("Presence", "occupancy", tuple(ids))
    with patch(
        "custom_components.htbw.room_presence.subject_vocabulary",
        return_value=("place", [group]),
    ):
        view = await _follow(client)
    assert (view["detected"], view["band"]) == (detected, band)


async def test_pretend_sensors_made_with_home_assistants_own_helpers_work(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """How to try it without hardware: a Template device tracker and sensor on one device."""
    await _household(hass, tmp_path, hass_admin_user)
    hass.config.config_dir = str(tmp_path)  # The helper copies its sample blueprints here.
    den = ar.async_get(hass).async_get_or_create("Den")
    device = _device(hass, "synthetic_service", identifiers={("synthetic_service", "sun")})
    hass.states.async_set("input_select.watch_room", "Den")
    helpers = [
        {
            "template_type": "device_tracker",
            "name": "Pretend watch",
            "in_zones": "{{ ['zone.home'] }}",
            "device_id": device,
        },
        {
            "template_type": "sensor",
            "name": "Pretend watch room",
            "state": "{{ states('input_select.watch_room') }}",
            "device_id": device,
        },
    ]
    for options in helpers:
        config = MockConfigEntry(domain="template", title=options["name"], options=options)
        config.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.mock_title_pretend_watch_room").state == "Den"  # type: ignore[union-attr]
    assert dr.async_get(hass).async_get(device) is not None
    _on_person(hass, SELF, "device_tracker.mock_title_pretend_watch")
    client = await hass_ws_client(hass)
    assert (await _choose(client, "high", tracker="device_tracker.mock_title_pretend_watch"))[
        "success"
    ]
    view = await _follow(client)
    assert (view["rooms"], view["band"]) == ([den.name], "moderate")


# Who is probably in a Place (DL-281) --------------------------------------------------------


async def _follow_place(client: Any, place_id: str) -> dict[str, Any]:
    await client.send_json_auto_id({"type": COMMAND_PLACE_PRESENCE, "area_id": place_id})
    assert (await client.receive_json())["success"]
    return await _next(client)


async def test_a_place_names_only_whoever_this_account_may_see(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """The caretaker sees both; an administrator only that somebody may be there, or nothing."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    alex_user, alex = members[ALEX]
    areas = ar.async_get(hass)
    office, kitchen = (areas.async_get_or_create(n).id for n in ("Office", "Kitchen"))
    assert place_presence_view(hass, entry, alex_user, office) == {"access": "none"}

    assert (await _assign(admin, ALEX))["success"]
    _tracked(hass, CHILD)
    tag = _device(hass, "synthetic_tag", identifiers={("synthetic_tag", "alex")})
    _register(hass, "device_tracker.alex_tag", tag)
    _register(hass, "sensor.alex_tag_area", tag)
    hass.states.async_set("sensor.alex_tag_area", "Office")
    _on_person(hass, ALEX, "device_tracker.alex_tag")
    assert (await _choose(alex, "high", CHILD))["success"]
    assert (await _choose(alex, "high", ALEX, "device_tracker.alex_tag"))["success"]

    view = await _follow_place(alex, office)
    assert view["access"] == "open" and not view["unnamed"]
    assert sorted((p["is_self"], p["band"]) for p in view["people"]) == [
        (False, "moderate"),
        (True, "moderate"),
    ]
    (mine,) = [p["trackers"] for p in view["people"] if p["is_self"]]
    assert mine[0]["room"] == "Office" and mine[0]["here"] and mine[0]["source"] == "synthetic"
    empty = place_presence_view(hass, entry, alex_user, kitchen)
    assert empty == {"access": "open", "people": [], "unnamed": False}

    allowed = "custom_components.htbw.room_presence._may_know_somebody_is_there"
    with patch(allowed, return_value=True):
        told = place_presence_view(hass, entry, hass_admin_user, office)
        assert told == {"access": "open", "people": [], "unnamed": True}
        assert not place_presence_view(hass, entry, hass_admin_user, kitchen)["unnamed"]
    with patch(allowed, return_value=False):
        assert place_presence_view(hass, entry, hass_admin_user, office) == {"access": "none"}


async def test_a_device_elsewhere_is_shown_and_a_merged_place_has_its_areas(
    hass: HomeAssistant, tmp_path: Path, hass_ws_client: Any, hass_admin_user: MockUser
) -> None:
    """Both devices are listed with their Room; what can't be read is said."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    phone = er.async_get(hass).async_get(PHONE)
    assert phone is not None
    _register(hass, "sensor.phone_area", phone.device_id)
    hass.states.async_set("sensor.phone_area", "Kitchen")
    assert (await _choose(client, "high"))["success"]
    assert (await _choose(client, "high", SELF, PHONE))["success"]
    areas = ar.async_get(hass)
    office, kitchen = (areas.async_get_or_create(n).id for n in ("Office", "Kitchen"))
    (person,) = place_presence_view(hass, entry, hass_admin_user, office)["people"]
    assert person["band"] == "low"
    assert sorted((t["room"], t["here"]) for t in person["trackers"]) == [
        ("Kitchen", False),
        ("Office", True),
    ]
    assert person["elsewhere"] == ["Kitchen"], "equals: here or there"

    # The watch is called more reliable: the phone was left in the Kitchen (DL-284).
    assert (await _choose(client, "very_high"))["success"]
    (person,) = place_presence_view(hass, entry, hass_admin_user, office)["people"]
    assert (person["band"], person["elsewhere"]) == ("low", [])
    (person,) = place_presence_view(hass, entry, hass_admin_user, kitchen)["people"]
    assert (person["band"], person["elsewhere"]) == (None, ["Office"])
    module = "custom_components.htbw.room_presence"
    with (
        patch(f"{module}.may_see_trackers", return_value=False),
        patch(f"{module}._may_know_somebody_is_there", return_value=True),
    ):
        assert place_presence_view(hass, entry, hass_admin_user, office)["unnamed"]
        assert not place_presence_view(hass, entry, hass_admin_user, kitchen)["unnamed"]
    merged_id = f"{MERGED_ID_PREFIX}test"
    record = merged_place_record(merged_id, "Both", [office, kitchen])

    def merged_view(data: dict[str, Any]) -> dict[str, Any]:
        stored = PlaceRecord(**{**record, "record_id": "synthetic", "data": data})
        with patch(f"{module}.merged_record", return_value=stored):
            return place_presence_view(hass, entry, hass_admin_user, merged_id)

    (person,) = merged_view(record["data"])["people"]
    assert all(t["here"] for t in person["trackers"])
    assert (person["band"], person["elsewhere"]) == ("low", [])
    assert merged_view({})["people"] == []
    with patch(f"{module}._readings", side_effect=ValueError):
        view = place_presence_view(hass, entry, hass_admin_user, office)
        assert view == {"access": "unavailable"}
    with patch(f"{module}.trust_content", return_value=None):
        view = place_presence_view(hass, entry, hass_admin_user, office)
        assert view == {"access": "unavailable"}
