"""Activity & Evidence from Core's own records (DL-278, DL-279; WP-30B).

Verifies BW-REQ-2528 to 2536: what each page's activity holds, what each Save changed,
who may see it, and that what can't be read is said. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.activity import ACTIVITY_LIMIT, _collected, _Event, _event
from custom_components.htbw.consent import (
    ConsentDecision,
    DeletionStatus,
    apply_decision,
    record_deletion_result,
    record_learning,
)
from custom_components.htbw.const import STORE_TRUST
from custom_components.htbw.posture_control import stored_postures
from custom_components.htbw.tracker_records import allow, withdraw
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CARETAKER_REVOKE,
    COMMAND_OVERVIEW_GET,
    COMMAND_PEOPLE_GET,
    COMMAND_PLACE_POSTURE_SET,
    COMMAND_PLACE_POSTURES_SETUP,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_POSTURES_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .test_home_resources import _entity
from .test_overview import _client
from .test_person_connections import (  # noqa: F401
    ALEX,
    SAM,
    Home,
    _group,
    _ok,
    _save,
    home,
)
from .test_security_levels import ALEX_PAGE, _confirm, _put


async def _activity(client: Any, subject: str = ALEX_PAGE) -> dict[str, Any] | None:
    view = await _ok(client, {"type": COMMAND_OVERVIEW_GET, "subject": subject})
    activity: dict[str, Any] | None = view["activity"]
    return activity


def _change(
    field: str, before: Any, after: Any, name: str | None = None, item: str | None = None
) -> dict[str, Any]:
    return {"field": field, "name": name, "item": item, "before": before, "after": after}


async def _found(client: Any, subject: str = ALEX_PAGE) -> list[tuple[str, str | None, str]]:
    """Each item's kind, name and who did it, newest first."""
    activity = await _activity(client, subject)
    assert activity is not None and activity["items"] is not None
    assert all(item["provenance"] == "core_record" for item in activity["items"])
    return [(i["kind"], i["name"], i["actor"]["who"]) for i in activity["items"]]


async def test_a_persons_activity_is_theirs_and_their_caretakers(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2529: an administrator is not told whether there is any."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    await _put(home.alex, ALEX_PAGE, {"calendar|Calendar": {"view": "none"}})
    await _save(home.alex)
    found = await _found(home.alex)
    assert found[0] == ("disconnected", "Calendar", "you")
    assert ("connected", "Calendar", "you") in found
    # Their Role was set by the administrator, who is named.
    assert found[-1] == ("saved", None, "person")
    first = (await _activity(home.alex) or {})["items"][-1]
    assert first["changes"] == [_change("person_role", None, "Household")]
    items = (await _activity(home.alex) or {})["items"]
    assert {i["with"] for i in items} == {"browser"}, "BW-REQ-2539: in both Stores"
    assert await _activity(home.admin) is None

    await _ok(home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True})
    await _ok(
        home.admin,
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ALEX, "caretaker_id": SAM},
    )
    assigned = [i for i in await _found(home.admin) if i[0] == "caretaker_assigned"]
    assert len(assigned) == 1 and assigned[0][2] == "you"
    # Looking after somebody is part of their activity, not of the caretaker's own.
    own = await _found(home.admin, f"person:{SAM}")
    assert "caretaker_assigned" not in {kind for kind, _, _ in own}
    care = (await _ok(home.admin, {"type": COMMAND_PEOPLE_GET, "person_id": ALEX}))["care"]
    key = care["caretakers"][0]["relationship_id"]
    await _ok(
        home.admin,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": ALEX, "relationship_id": key},
    )
    assert await _activity(home.admin) is None, "no longer their caretaker"
    assert (await _found(home.alex))[0][0] == "caretaker_removed"


async def test_the_homes_activity_is_for_administrators(
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2528, BW-REQ-2530: what one save changed together is one item."""
    assert await _activity(home.alex, "home") is None
    await _ok(
        home.admin,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {"vocabulary": [_group("Outside", "weather", home.ids["weather"])]},
        },
    )
    assert (await _confirm(home.admin, "mail", view=False))["success"]
    await _put(home.admin, "home", {"weather|Outside": {"view": "low"}})
    await _ok(
        home.admin,
        {"type": COMMAND_SETTINGS_POSTURES_SAVE, "adds": {"new:1": "Quiet"}},
    )
    activity = await _activity(home.admin, "home")
    assert activity is not None
    by_kind = {i["kind"]: i for i in activity["items"]}
    assert activity["items"][0]["changes"] == [_change("posture_name", None, "Quiet", name="Quiet")]
    assert by_kind["confirm"]["capabilities"] == ["mail"]
    assert by_kind["levels"]["name"] == "Outside"
    assert by_kind["levels"]["changes"] == [
        _change("levels_view", None, "low", name="Outside", item="weather")
    ]
    assert not {"home_setup", "posture_created"} & set(by_kind), "the Save says it in full"
    (vocabulary,) = [
        c for i in activity["items"] for c in i["changes"] if c["field"] == "vocabulary"
    ]
    assert vocabulary["name"] == "Outside" and vocabulary["before"] is None
    assert len(vocabulary["after"]) == 1
    together = [i for i in activity["items"] if i["kind"] == "permissions"]
    assert any({"calendar", "mail"} <= set(i["capabilities"]) for i in together)
    await _ok(
        home.admin,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "adds": {"new:1": "Nanny"},
            "permissions": {"mail": {"view": ["household", "new:1"], "control": []}},
        },
    )
    latest = (await _activity(home.admin, "home") or {})["items"][0]
    assert latest["kind"] == "saved", "a role and its permissions, in one Save"
    fields = {c["field"]: (c["before"], c["after"]) for c in latest["changes"]}
    assert fields["role"] == (None, "Nanny")
    assert set(fields["permissions_view"][1]) == {"Household", "Nanny"}
    times = [i["at"] for i in activity["items"]]
    assert times == sorted(times, reverse=True)


async def test_a_places_posture_changes_name_only_the_viewer(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2531: who changed it tells where somebody was, so others see only that it was."""
    den = ar.async_get(hass).async_create("Synthetic Den").id
    _entity(hass, "light.lamp")
    await hass.async_block_till_done()
    lamp = [{"name": "Lamp", "capability": "lighting", "entity_ids": ["light.lamp"]}]
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": den, "vocabulary": lamp})
    page = f"place:{den}"
    (setup,) = (await _activity(home.admin, page) or {})["items"]
    assert setup["actor"]["who"] == "you" and setup["changes"] == [
        _change("place_setup", False, True),
        _change("vocabulary", None, ["Lamp"], name="Lamp", item="lighting"),
    ]
    await _ok(home.admin, {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": den, "enabled": True})
    both = {"view": ["household"], "control": ["household"]}
    await _ok(
        home.admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"room_posture": both}}
    )
    for posture in ("night", "awake"):
        await _ok(
            home.alex,
            {"type": COMMAND_PLACE_POSTURE_SET, "area_id": den, "posture_id": posture},
        )
    assert await _found(home.alex, page) == [
        ("posture", "Awake", "you"),
        ("posture", "Night", "you"),
    ]
    shown = (await _activity(home.alex, page) or {})["items"][0]
    assert shown["changes"] == [_change("posture", "Night", "Awake")]
    # An administrator also sees what was set up.
    assert await _found(home.admin, page) == [
        ("posture", "Awake", "someone"),
        ("posture", "Night", "someone"),
        ("saved", None, "you"),
        ("saved", None, "you"),
    ]
    assert await _activity(await _client(hass, hass_ws_client, None), page) is None


async def test_a_merged_places_activity_is_what_was_done_on_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2531, BW-REQ-2532: what an Area did before the merge stays the Area's own."""
    floor = fr.async_get(hass).async_create("Synthetic Floor").floor_id
    areas = ar.async_get(hass)
    den, study = (areas.async_create(n, floor_id=floor).id for n in ("Den", "Study"))
    _entity(hass, "light.lamp")
    await hass.async_block_till_done()
    lamp = [{"name": "Lamp", "capability": "lighting", "entity_ids": ["light.lamp"]}]
    for area in (den, study):
        await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": area, "vocabulary": lamp})
    use = {"type": COMMAND_PLACE_POSTURES_SETUP, "enabled": True}
    choose = {"type": COMMAND_PLACE_POSTURE_SET}
    await _ok(home.admin, {**use, "area_id": den})
    both = {"view": ["household"], "control": ["household"]}
    await _ok(
        home.admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"room_posture": both}}
    )
    await _ok(home.alex, {**choose, "area_id": den, "posture_id": "night"})
    merged = await _ok(
        home.admin,
        {"type": "htbw/merged_places/create", "area_ids": [den, study], "name": "Great Room"},
    )
    page = f"place:{merged['merged_id']}"
    await _ok(home.admin, {**use, "area_id": merged["merged_id"], "posture_id": "awake"})
    names = [name for _, name, _ in await _found(home.alex, page)]
    assert names and set(names) == {"Awake"}
    # One Save on it is one item, though it changed each Area; the Areas' own stay theirs.
    seen = (await _activity(home.admin, page) or {})["items"]
    saved = [i["changes"] for i in seen if i["kind"] == "saved"]
    assert [[c["field"] for c in changes] for changes in saved] == [
        ["room_postures"],
        ["place_setup", "merged_name", "merged_areas"],
    ]

    unreadable = {"items": None, "more": False}
    with patch("custom_components.htbw.activity.stored_postures", return_value=None):
        assert await _activity(home.alex, page) == unreadable
    # A malformed record isn't among the readable ones: said too, never left out.
    readable = stored_postures(home.entry)
    assert readable is not None and study in readable
    del readable[study]
    with patch("custom_components.htbw.activity.stored_postures", return_value=readable):
        assert await _activity(home.alex, page) == unreadable


async def test_voice_consent_and_trackers_are_part_of_a_persons_activity(
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2528, BW-REQ-2529: only their own; a deletion is said once it is confirmed."""
    document = home.entry.runtime_data.stores.stores[STORE_TRUST].document
    trust = copy.deepcopy(document["content"])
    actor = home.alex_user.id

    def at(minute: int) -> str:
        return f"2030-01-01T00:{minute:02}:00+00:00"

    for person in (ALEX, SAM):
        apply_decision(
            trust, person_id=person, decision=ConsentDecision.GRANT, actor=actor, at=at(1)
        )
        allow(
            trust,
            person_id=person,
            tracker=f"device_tracker.{person}",
            reliability="high",
            actor=actor,
            at=at(2),
        )
    learning = copy.deepcopy(trust)
    record_learning(learning, ALEX, on=True, at=at(3), actor=actor, basis="self")
    with patch("custom_components.htbw.activity.trust_content", return_value=learning):
        assert (await _found(home.alex))[0] == ("learning_on", None, "you")
    tracker = next(k for k, raw in trust["identity_evidence"].items() if raw["person"] == ALEX)
    withdraw(trust, [tracker], actor="home_assistant", at=at(3), basis="tracker_removed")
    key = apply_decision(
        trust, person_id=ALEX, decision=ConsentDecision.WITHDRAW, actor=actor, at=at(4)
    )
    with patch("custom_components.htbw.activity.trust_content", return_value=trust):
        before = await _found(home.alex)
        record_deletion_result(trust, key=key, status=DeletionStatus.DELETED, at=at(5), reason=None)
        after = await _found(home.alex)
    assert before[:4] == [
        ("consent_withdrawn", None, "you"),
        ("tracker_withdrawn", None, "automatic"),
        ("tracker_allowed", None, "you"),
        ("consent_granted", None, "you"),
    ]
    assert after == [("voice_deleted", None, "automatic"), *before]


async def test_what_cannot_be_read_is_said_and_not_shortened(
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2532: unreadable is not the same as nothing having changed."""
    unreadable = {"items": None, "more": False}
    with patch("custom_components.htbw.activity.connections", side_effect=ValueError):
        assert await _activity(home.alex) == unreadable
    with patch("custom_components.htbw.activity.trust_content", return_value=None):
        assert await _activity(home.admin, "home") == unreadable
        assert await _activity(home.alex, "home") is None


def test_malformed_evidence_is_refused() -> None:
    """BW-REQ-2532."""
    for raw in (None, {}, {"at": 1, "actor": "a"}):
        with pytest.raises(ValueError):
            _event(raw, "connected")
    with pytest.raises(ValueError):
        _collected([_Event("yesterday", "connected", "a")])


async def test_only_the_latest_are_sent_and_an_account_that_is_gone_is_unknown(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2528: ``more`` says there are older ones; automatic changes are said to be."""
    events = [
        _Event(
            f"2026-01-01T{n // 60:02}:{n % 60:02}:00+00:00",
            "person_setup",
            "gone" if n % 2 else "behaveswell",
        )
        for n in range(ACTIVITY_LIMIT + 1)
    ]
    with patch("custom_components.htbw.activity._person", return_value=events):
        activity = await _activity(home.alex)
    assert activity is not None and activity["more"] and len(activity["items"]) == ACTIVITY_LIMIT
    assert {i["actor"]["who"] for i in activity["items"]} == {"automatic", "unknown"}
    # An account that is no Person is named by its account.
    account = MockUser(name="Synthetic Helper").add_to_hass(hass)
    event = _Event("2026-01-01T00:00:00+00:00", "person_setup", account.id)
    with patch("custom_components.htbw.activity._person", return_value=[event]):
        activity = await _activity(home.alex)
    assert activity is not None
    assert activity["items"][0]["actor"] == {"who": "account", "name": "Synthetic Helper"}
