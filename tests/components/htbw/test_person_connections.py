"""A Person's own devices and services (WP-25, CAP-022; DL-139, DL-242 to DL-244, DL-247).

Verifies BW-REQ-1703, 1706, 2342, 2388, 2389, 2392, 2406 to 2408 and 2417, named in each test:
only the Person and an administrator connect or see them, by role, one owner each, kept with
history in ``htbw.trust``. Synthetic data only.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST, StoreCondition
from custom_components.htbw.person_connections import (
    ConnectionsError,
    apply_connections,
    connected_resources,
    connections,
    end_for_people,
)
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CONNECTIONS_GET,
    COMMAND_CONNECTIONS_SAVE,
    COMMAND_PEOPLE_GET,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .access_review import confirming
from .test_home_resources import _call, _entity
from .test_person_setup import _person

AT = "2026-01-01T00:00:00+00:00"
ALEX = "synthetic_alex"
SAM = "synthetic_sam"
ALL = {"calendar": {"c1", "c2"}, "todo": {"l1"}, "mail": {"m1"}}


def _group(name: str, capability: str, *resources: str) -> dict[str, Any]:
    return {"name": name, "capability": capability, "resources": list(resources)}


def _groups(**chosen: list[str]) -> list[dict[str, Any]]:
    """One group for each capability that has something, called by its capability."""
    return [_group(c.title(), c, *ids) for c, ids in chosen.items() if ids]


# The record (pure) -------------------------------------------------------------------------
def _apply(content: dict[str, Any], person: str = ALEX, **chosen: list[str]) -> None:
    _set(content, _groups(**chosen), person)


def _set(content: dict[str, Any], groups: list[dict[str, Any]], person: str = ALEX) -> None:
    apply_connections(
        content, person_id=person, vocabulary=groups, allowed=ALL, actor="synthetic-user", at=AT
    )


def test_a_connection_is_ended_never_erased_and_reconnecting_is_a_new_record() -> None:
    """BW-REQ-1703, BW-REQ-1706: explicit lifecycle; what was in effect before stays readable."""
    content: dict[str, Any] = {}
    _apply(content, calendar=["c1"], todo=["l1"])
    first = next(c for c in connections(content) if c.resource == "c1")
    _apply(content, todo=["l1"])
    ended = next(c for c in connections(content) if c.key == first.key)
    assert not ended.active and ended.version != first.version
    assert content["connections"][first.key]["ended"] == {
        "at": AT,
        "actor": "synthetic-user",
        "basis": "disconnected",
    }
    assert connected_resources(content) == {"l1"}
    _apply(content, calendar=["c1"], todo=["l1"])
    assert len([c for c in connections(content) if c.resource == "c1"]) == 2
    end_for_people(content, {ALEX}, actor="home_assistant", at=AT)
    assert connected_resources(content) == frozenset()


def test_a_name_is_the_persons_to_change_and_starts_or_ends_nothing() -> None:
    """BW-REQ-2417, BW-REQ-1706: renamed in place, and two names may share a resource."""
    content: dict[str, Any] = {}
    _set(content, [_group("Work", "calendar", "c1", "c2")])
    before = {c.resource: c for c in connections(content)}
    _set(content, [_group("Office", "calendar", "c1", "c2")])
    after = {c.resource: c for c in connections(content)}
    assert {r: c.key for r, c in after.items()} == {r: c.key for r, c in before.items()}
    assert {c.name for c in after.values()} == {"Office"} and all(
        c.active and c.version != before[r].version for r, c in after.items()
    )
    _set(content, [_group("Office", "calendar", "c1", "c2"), _group("Trips", "calendar", "c2")])
    assert sorted((c.name, c.resource) for c in connections(content)) == [
        ("Office", "c1"),
        ("Office", "c2"),
        ("Trips", "c2"),
    ]
    # Leaving one name keeps the resource connected under the other.
    _set(content, [_group("Office", "calendar", "c1", "c2")])
    assert connected_resources(content) == {"c1", "c2"}


@pytest.mark.parametrize(
    ("groups", "code"),
    [
        ("everything", "invalid_connections"),
        ([_group("Sky", "weather", "c2")], "connection_not_offered"),
        ([_group("Work", "calendar", "c2", "c2")], "invalid_connections"),
        ([_group("Work", "calendar", "elsewhere")], "connection_not_offered"),
        ([_group("Work", "calendar", "c1")], "connection_not_offered"),
        ([_group(" ", "calendar", "c2")], "vocabulary_name"),
        ([_group("x" * 200, "calendar", "c2")], "name_too_long"),
        ([_group("Work", "calendar")], "vocabulary_empty_group"),
        ([_group("Work", "calendar", "c2"), _group("WORK", "mail", "m1")], "vocabulary_duplicate"),
    ],
)
def test_a_refused_change_changes_nothing(groups: Any, code: str) -> None:
    """BW-REQ-2392: another Person's own is refused like anything else that isn't offered."""
    content: dict[str, Any] = {}
    _apply(content, SAM, calendar=["c1"])
    before = copy.deepcopy(content)
    with pytest.raises(ConnectionsError) as err:
        _set(content, groups)
    assert err.value.code == code
    assert content == before


def test_malformed_records_are_never_read_in_part() -> None:
    """Fail closed: an unknown field, status or a second active owner is not guessed at."""
    content: dict[str, Any] = {}
    _apply(content, calendar=["c1"])
    ((key, raw),) = content["connections"].items()
    for broken in (
        [],
        {key: {**raw, "status": "paused"}},
        {key: {**raw, "extra": 1}},
        {key: {**raw, "ended": {"at": AT, "actor": "a", "basis": "disconnected"}}},
        {key: {**raw, "name": ""}},
        {key: raw, "connection~other": {**raw, "person": SAM}},
        {key: raw, "connection~other": dict(raw)},
        {key: raw, "connection~other": {**raw, "resource": "m1", "capability": "mail"}},
        {key: {**raw, "status": "ended"}},
    ):
        with pytest.raises(ValueError):
            connections({"connections": broken})


# Through the panel ------------------------------------------------------------------------
@dataclass
class Home:
    """An administrator who is Sam, a non-administrator who is Alex, and what is installed."""

    entry: MockConfigEntry
    admin: Any
    alex: Any
    alex_user: MockUser
    ids: dict[str, str]


async def _ok(client: Any, message: dict[str, Any]) -> Any:
    response = await _call(client, message)
    assert response["success"], response
    return response["result"]


async def _permit(client: Any, *roles: str) -> None:
    either = {"view": list(roles), "control": []}
    response = await confirming(
        _call,
        client,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {"calendar": either, "mail": either},
        },
    )
    assert response["success"], response


@pytest.fixture
async def home(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_admin_user: MockUser,
    hass_ws_client: WebSocketGenerator,
) -> Home:
    """Calendar and Mail are permitted to the Household role; To-do lists to nobody."""
    ids = {
        "alex": _entity(hass, "calendar.alex"),
        "sam": _entity(hass, "calendar.sam"),
        "list": _entity(hass, "todo.errands"),
        "mail": _entity(hass, "sensor.inbox_unread", platform="ms365_mail"),
        "weather": _entity(hass, "weather.forecast"),
    }
    _person(hass, SAM, hass_admin_user.id)
    user = MockUser(name="Alex").add_to_hass(hass)
    user.mock_policy({"entities": True})
    _person(hass, ALEX, user.id)
    admin = await hass_ws_client(hass)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    alex = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    for person_id in (ALEX, SAM):
        await _ok(
            admin,
            {
                "type": COMMAND_SETUP_UPDATE,
                "person_id": person_id,
                "household_role": "household",
            },
        )
    await _permit(admin, "household")
    return Home(setup_integration, admin, alex, user, ids)


async def _get(client: Any, person_id: str = ALEX) -> dict[str, Any]:
    result: dict[str, Any] = await _ok(
        client, {"type": COMMAND_CONNECTIONS_GET, "person_id": person_id}
    )
    return result


async def _save(client: Any, person_id: str = ALEX, **chosen: list[str]) -> dict[str, Any]:
    """Save exactly these, one named group for each capability."""
    return await _save_groups(client, _groups(**chosen), person_id)


async def _save_groups(
    client: Any, groups: list[dict[str, Any]], person_id: str = ALEX
) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_CONNECTIONS_SAVE, "person_id": person_id, "vocabulary": groups}
    )


def _offered(view: dict[str, Any]) -> dict[str, set[str]]:
    return {c: {o["id"] for o in options} for c, options in view["capabilities"].items()}


def _held(view: dict[str, Any]) -> dict[str, list[str]]:
    return {g["capability"]: [t["id"] for t in g["targets"]] for g in view["vocabulary"]}


def _content(entry: MockConfigEntry, key: str = STORE_TRUST) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[key].document["content"]
    return content


async def test_a_person_connects_their_own_and_it_is_held_only_in_trust(home: Home) -> None:
    """BW-REQ-2388, BW-REQ-1703: by registry id, in htbw.trust, with who and when."""
    view = await _get(home.alex)
    assert view["capability_ids"] == ["calendar", "mail"], "lists aren't permitted to this role"
    assert _offered(view)["calendar"] == {home.ids["alex"], home.ids["sam"]}
    saved = await _save(home.alex, calendar=[home.ids["alex"]], mail=[home.ids["mail"]])
    assert _held(saved["result"]) == {
        "calendar": [home.ids["alex"]],
        "mail": [home.ids["mail"]],
    }
    records = connections(_content(home.entry))
    assert {(r.person_id, r.resource) for r in records} == {
        (ALEX, home.ids["alex"]),
        (ALEX, home.ids["mail"]),
    }
    raw = next(iter(_content(home.entry)["connections"].values()))
    assert raw["connected"]["actor"] == home.alex_user.id
    assert home.ids["alex"] not in str(_content(home.entry, STORE_HOUSEHOLD))


async def test_a_persons_own_use_the_room_pattern(hass: HomeAssistant, home: Home) -> None:
    """BW-REQ-2417: category, what it is called, then what belongs, with Labels to filter."""
    label = lr.async_get(hass).async_create("Office")
    er.async_get(hass).async_update_entity("calendar.sam", labels={label.label_id})
    both = [home.ids["alex"], home.ids["sam"]]
    saved = await _save_groups(home.alex, [_group("  My   work ", "calendar", *both)])
    view = saved["result"]
    (group,) = view["vocabulary"]
    assert (group["name"], group["capability"]) == ("My work", "calendar")
    assert {(t["label"], t["available"], t["eligible"]) for t in group["targets"]} == {
        ("Alex", True, True),
        ("Sam", True, True),
    }
    assert [item["name"] for item in view["labels"]] == ["Office"]
    tagged = {o["id"]: o["labels"] for o in view["capabilities"]["calendar"]}
    assert tagged == {home.ids["alex"]: [], home.ids["sam"]: [label.label_id]}
    # Renamed in Home Assistant, it is still the same one here.
    er.async_get(hass).async_update_entity("calendar.sam", new_entity_id="calendar.other")
    await hass.async_block_till_done()
    assert _held(await _get(home.alex)) == {"calendar": [t["id"] for t in group["targets"]]}


async def test_belongs_to_decides_what_people_are_offered(home: Home) -> None:
    """BW-REQ-2417, DL-247: any capability given to People; one given elsewhere is kept, unused."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    either = {"view": ["household"], "control": []}
    response = await confirming(
        _call,
        home.admin,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {"calendar": either, "weather": either},
            "placements": {"calendar": "home", "weather": "person"},
        },
    )
    assert response["success"], response
    view = await _get(home.alex)
    assert _offered(view) == {"mail": {home.ids["mail"]}, "weather": {home.ids["weather"]}}
    assert view["capability_ids"] == ["mail", "weather"]
    assert _held(view) == {"calendar": [home.ids["alex"]]}
    refused = await _save(home.alex, calendar=[home.ids["alex"], home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_offered"
    kept = await _save(home.alex, calendar=[home.ids["alex"]], weather=[home.ids["weather"]])
    assert kept["success"]


async def test_an_administrator_sets_up_another_persons(home: Home) -> None:
    """BW-REQ-2406, DL-244: one list, whoever changed it, and the record says who did."""
    assert (await _get(home.admin))["access"] == "administrator"
    assert (await _save(home.admin, calendar=[home.ids["alex"]]))["success"]
    mine = await _get(home.alex)
    assert mine["access"] == "self"
    assert _held(mine)["calendar"] == [home.ids["alex"]]
    (raw,) = _content(home.entry)["connections"].values()
    assert raw["person"] == ALEX and raw["connected"]["actor"] != home.alex_user.id
    # The Person may end what an administrator connected, and the other way round.
    assert (await _save(home.alex, mail=[home.ids["mail"]]))["success"]
    assert (await _save(home.admin))["success"]
    assert connected_resources(_content(home.entry)) == frozenset()


async def test_nobody_else_sees_or_changes_a_persons(hass: HomeAssistant, home: Home) -> None:
    """BW-REQ-2406: another household member isn't told even that a connection exists."""
    nothing = {"available": True, "access": "none"}
    assert await _get(home.alex, SAM) == nothing
    assert (await _save(home.admin, SAM, calendar=[home.ids["sam"]]))["success"]
    assert await _get(home.alex, SAM) == nothing
    person = await _ok(home.alex, {"type": COMMAND_PEOPLE_GET, "person_id": SAM})
    assert home.ids["sam"] not in str(person) and "connection" not in str(person)
    for chosen in ([], [home.ids["alex"]]):
        refused = await _save(home.alex, SAM, calendar=chosen)
        assert refused["error"]["code"] == "connection_not_authorized"
    assert connected_resources(_content(home.entry)) == {home.ids["sam"]}


async def test_an_administrator_connects_for_a_person_without_an_account(
    hass: HomeAssistant, home: Home
) -> None:
    """BW-REQ-2407, DL-244: no login is needed; a Person who doesn't exist is refused."""
    _person(hass, "synthetic_robin", None)
    robin = {"type": COMMAND_SETUP_UPDATE, "person_id": "synthetic_robin"}
    await _ok(home.admin, {**robin, "household_role": "household"})
    saved = await _save(home.admin, "synthetic_robin", calendar=[home.ids["alex"]])
    assert _held(saved["result"])["calendar"] == [home.ids["alex"]]
    assert (await _get(home.admin, "synthetic_nobody"))["access"] == "none"
    refused = await _save(home.admin, "synthetic_nobody", calendar=[home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_authorized"


async def test_one_resource_is_the_homes_or_one_persons(home: Home) -> None:
    """BW-REQ-2392: checked from both sides, and nobody is told whose it is."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    # Another Person isn't offered it, and can't take it.
    assert _offered(await _get(home.admin, SAM))["calendar"] == {home.ids["sam"]}
    refused = await _save(home.admin, SAM, calendar=[home.ids["alex"]])
    assert refused["error"]["code"] == "connection_not_offered"
    # Nor is the Home.
    settings = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert {o["id"] for o in settings["home"]["capabilities"]["calendar"]} == {home.ids["sam"]}

    def _homes(resource: str) -> dict[str, Any]:
        group = {"name": "Family", "capability": "calendar", "resources": [resource]}
        return {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": [group]}}

    taking = _homes(home.ids["alex"])
    refused = await _call(home.admin, taking)
    assert refused["error"]["code"] == "home_resource_not_offered"
    # What is the Home's is not offered to a Person.
    await _ok(home.admin, _homes(home.ids["sam"]))
    assert _offered(await _get(home.alex))["calendar"] == {home.ids["alex"]}
    refused = await _save(home.alex, calendar=[home.ids["alex"], home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_offered"
    # Disconnected, it can be the Home's.
    assert (await _save(home.alex, calendar=[]))["success"]
    assert (await _call(home.admin, taking))["success"]


async def test_the_role_decides_what_is_offered_and_losing_it_keeps_what_is_connected(
    home: Home,
) -> None:
    """BW-REQ-2342: no new connection without the permission; disconnecting always works."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    await _permit(home.admin)
    view = await _get(home.alex)
    assert view["capability_ids"] == [] and view["capabilities"] == {}
    assert _held(view) == {"calendar": [home.ids["alex"]]}
    refused = await _save(home.alex, calendar=[home.ids["alex"]], mail=[home.ids["mail"]])
    assert refused["error"]["code"] == "connection_not_permitted"
    refused = await _save(home.alex, todo=[home.ids["list"]])
    assert refused["error"]["code"] == "connection_not_permitted"
    assert (await _save(home.alex, calendar=[]))["success"]
    assert _held(await _get(home.alex)) == {}


async def test_only_what_the_persons_own_account_may_read_is_offered(home: Home) -> None:
    """BW-REQ-2407: nobody connects what their own account can't read in Home Assistant."""
    home.alex_user.mock_policy({"entities": {"entity_ids": {"calendar.alex": True}}})
    assert _offered(await _get(home.alex)) == {"calendar": {home.ids["alex"]}}
    refused = await _save(home.alex, calendar=[home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_offered"
    # Connected for them by an administrator, it is theirs, and unavailable to their account.
    assert (await _save(home.admin, calendar=[home.ids["sam"]]))["success"]
    (group,) = (await _get(home.alex))["vocabulary"]
    assert [t["available"] for t in group["targets"]] == [False]


async def test_somebody_with_a_caretaker_changes_none_of_it(home: Home) -> None:
    """BW-REQ-2407, DL-264: all of it is their caretaker's or an administrator's to change."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    await _ok(home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True})
    # A Minor nobody looks after does their own.
    assert (await _get(home.alex))["caretaker_managed"] is False
    assert (await _save(home.alex, calendar=[]))["success"]
    await _ok(
        home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": SAM, "household_role": "household"}
    )
    assign = {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ALEX, "caretaker_id": SAM}
    await _ok(home.admin, assign)
    view = await _get(home.alex)
    assert view["caretaker_managed"] is True
    # An administrator sets it up for them (DL-244).
    assert (await _get(home.admin))["caretaker_managed"] is False
    connected = await _save(home.admin, calendar=[home.ids["alex"], home.ids["sam"]])
    assert connected["success"]
    view = await _get(home.alex)
    held = _held(view)
    assert set(held["calendar"]) == {home.ids["alex"], home.ids["sam"]}, "they still see it"
    for change in (
        _save(home.alex, calendar=[]),
        _save(home.alex, calendar=[home.ids["alex"]], mail=[home.ids["mail"]]),
        _save_groups(home.alex, [_group("Mine", "calendar", home.ids["alex"])]),
    ):
        assert (await change)["error"]["code"] == "connection_caretaker_required"
    assert _held(await _get(home.alex)) == held


async def test_a_missing_calendar_stays_connected_and_is_shown_unavailable(
    hass: HomeAssistant, home: Home
) -> None:
    """BW-REQ-2389: kept, never replaced by another."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    er.async_get(hass).async_remove("calendar.alex")
    view = await _get(home.alex)
    (group,) = view["vocabulary"]
    assert group["targets"] == [
        {"id": home.ids["alex"], "label": None, "exists": False, "available": False}
    ]
    assert "calendar" in view["capability_ids"]
    # Saving something else leaves it as it is.
    both = await _save(home.alex, calendar=[home.ids["alex"], home.ids["sam"]])
    assert both["success"]


async def test_a_deleted_persons_connections_end(hass: HomeAssistant, home: Home) -> None:
    """BW-REQ-1706, BW-REQ-2408: the record ends; the calendar itself is untouched."""
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    er.async_get(hass).async_remove(f"person.{ALEX}")
    hass.states.async_remove(f"person.{ALEX}")
    await hass.async_block_till_done()
    (raw,) = _content(home.entry)["connections"].values()
    assert raw["status"] == "ended" and raw["ended"]["basis"] == "person_removed"
    assert er.async_get(hass).async_get("calendar.alex") is not None


async def test_an_unreadable_trust_store_connects_and_shares_nothing(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fail closed (C3): neither a Person nor the Home gains a calendar meanwhile."""
    store = home.entry.runtime_data.stores.stores[STORE_TRUST]
    monkeypatch.setattr(store, "condition", StoreCondition.WRITE_BLOCKED)
    monkeypatch.setattr(type(home.entry.runtime_data.stores), "trust_available", False)
    assert await _get(home.alex) == {"available": False, "access": "self"}
    refused = await _save(home.alex, calendar=[home.ids["alex"]])
    assert refused["error"]["code"] == "connections_unavailable"
    settings = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert settings["home"]["capabilities"] == {}
    group = {"name": "Family", "capability": "calendar", "resources": [home.ids["alex"]]}
    refused = await _call(
        home.admin, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": [group]}}
    )
    assert refused["error"]["code"] == "home_resource_not_offered"
