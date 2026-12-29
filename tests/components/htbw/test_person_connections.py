"""A Person's own calendars, lists and mailboxes (WP-25, CAP-022; DL-139, DL-242 to DL-244).

Verifies BW-REQ-1703, 1706, 2342, 2388, 2389, 2392 and 2406 to 2408, named in each test:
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
ALL = {"calendars": {"c1", "c2"}, "lists": {"l1"}, "mailbox": {"m1"}}


# The record (pure) -------------------------------------------------------------------------
def _apply(content: dict[str, Any], person: str = ALEX, **changes: list[str]) -> None:
    apply_connections(
        content, person_id=person, changes=changes, allowed=ALL, actor="synthetic-user", at=AT
    )


def test_a_connection_is_ended_never_erased_and_reconnecting_is_a_new_record() -> None:
    """BW-REQ-1703, BW-REQ-1706: explicit lifecycle; what was in effect before stays readable."""
    content: dict[str, Any] = {}
    _apply(content, calendars=["c1"], lists=["l1"])
    first = next(c for c in connections(content) if c.resource == "c1")
    _apply(content, calendars=[])
    ended = next(c for c in connections(content) if c.key == first.key)
    assert not ended.active and ended.version != first.version
    assert content["connections"][first.key]["ended"] == {
        "at": AT,
        "actor": "synthetic-user",
        "basis": "disconnected",
    }
    assert connected_resources(content) == {"l1"}
    _apply(content, calendars=["c1"])
    assert len([c for c in connections(content) if c.resource == "c1"]) == 2
    end_for_people(content, {ALEX}, actor="home_assistant", at=AT)
    assert connected_resources(content) == frozenset()


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({}, "invalid_connections"),
        ({"weather": ["c2"]}, "invalid_connections"),
        ({"calendars": ["c2", "c2"]}, "invalid_connections"),
        ({"calendars": ["elsewhere"]}, "connection_not_offered"),
        ({"calendars": ["c1"]}, "connection_not_offered"),
    ],
)
def test_a_refused_change_changes_nothing(changes: dict[str, list[str]], code: str) -> None:
    """BW-REQ-2392: another Person's own is refused like anything else that isn't offered."""
    content: dict[str, Any] = {}
    _apply(content, SAM, calendars=["c1"])
    before = copy.deepcopy(content)
    with pytest.raises(ConnectionsError) as err:
        _apply(content, **changes)
    assert err.value.code == code
    assert content == before


def test_malformed_records_are_never_read_in_part() -> None:
    """Fail closed: an unknown field, status or a second active owner is not guessed at."""
    content: dict[str, Any] = {}
    _apply(content, calendars=["c1"])
    ((key, raw),) = content["connections"].items()
    for broken in (
        [],
        {key: {**raw, "status": "paused"}},
        {key: {**raw, "extra": 1}},
        {key: {**raw, "ended": {"at": AT, "actor": "a", "basis": "disconnected"}}},
        {key: raw, "connection~other": {**raw, "person": SAM}},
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


async def _save(client: Any, person_id: str = ALEX, **changes: list[str]) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_CONNECTIONS_SAVE, "person_id": person_id, "changes": changes}
    )


def _kinds(view: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {k["kind"]: k for k in view["kinds"]}


def _ids(kind: dict[str, Any]) -> set[str]:
    return {c["id"] for c in kind["choices"]}


def _content(entry: MockConfigEntry, key: str = STORE_TRUST) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[key].document["content"]
    return content


async def test_a_person_connects_their_own_and_it_is_held_only_in_trust(home: Home) -> None:
    """BW-REQ-2388, BW-REQ-1703: by registry id, in htbw.trust, with who and when."""
    kinds = _kinds(await _get(home.alex))
    assert list(kinds) == ["calendars", "mailbox"], "lists aren't permitted to this role"
    assert _ids(kinds["calendars"]) == {home.ids["alex"], home.ids["sam"]}
    saved = await _save(home.alex, calendars=[home.ids["alex"]], mailbox=[home.ids["mail"]])
    assert _kinds(saved["result"])["calendars"]["chosen"] == [home.ids["alex"]]
    records = connections(_content(home.entry))
    assert {(r.person_id, r.resource) for r in records} == {
        (ALEX, home.ids["alex"]),
        (ALEX, home.ids["mail"]),
    }
    raw = next(iter(_content(home.entry)["connections"].values()))
    assert raw["connected"]["actor"] == home.alex_user.id
    assert home.ids["alex"] not in str(_content(home.entry, STORE_HOUSEHOLD))


async def test_an_administrator_sets_up_another_persons(home: Home) -> None:
    """BW-REQ-2406, DL-244: one list, whoever changed it, and the record says who did."""
    assert (await _get(home.admin))["access"] == "administrator"
    assert (await _save(home.admin, calendars=[home.ids["alex"]]))["success"]
    mine = await _get(home.alex)
    assert mine["access"] == "self"
    assert _kinds(mine)["calendars"]["chosen"] == [home.ids["alex"]]
    (raw,) = _content(home.entry)["connections"].values()
    assert raw["person"] == ALEX and raw["connected"]["actor"] != home.alex_user.id
    # The Person may end what an administrator connected, and the other way round.
    assert (await _save(home.alex, calendars=[], mailbox=[home.ids["mail"]]))["success"]
    assert (await _save(home.admin, mailbox=[]))["success"]
    assert connected_resources(_content(home.entry)) == frozenset()


async def test_nobody_else_sees_or_changes_a_persons(hass: HomeAssistant, home: Home) -> None:
    """BW-REQ-2406: another household member isn't told even that a connection exists."""
    nothing = {"available": True, "access": "none"}
    assert await _get(home.alex, SAM) == nothing
    assert (await _save(home.admin, SAM, calendars=[home.ids["sam"]]))["success"]
    assert await _get(home.alex, SAM) == nothing
    person = await _ok(home.alex, {"type": COMMAND_PEOPLE_GET, "person_id": SAM})
    assert home.ids["sam"] not in str(person) and "connection" not in str(person)
    for changes in ({"calendars": []}, {"calendars": [home.ids["alex"]]}):
        refused = await _save(home.alex, SAM, **changes)
        assert refused["error"]["code"] == "connection_not_authorized"
    assert connected_resources(_content(home.entry)) == {home.ids["sam"]}


async def test_an_administrator_connects_for_a_person_without_an_account(
    hass: HomeAssistant, home: Home
) -> None:
    """BW-REQ-2407, DL-244: no login is needed; a Person who doesn't exist is refused."""
    _person(hass, "synthetic_robin", None)
    robin = {"type": COMMAND_SETUP_UPDATE, "person_id": "synthetic_robin"}
    await _ok(home.admin, {**robin, "household_role": "household"})
    saved = await _save(home.admin, "synthetic_robin", calendars=[home.ids["alex"]])
    assert _kinds(saved["result"])["calendars"]["chosen"] == [home.ids["alex"]]
    assert (await _get(home.admin, "synthetic_nobody"))["access"] == "none"
    refused = await _save(home.admin, "synthetic_nobody", calendars=[home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_authorized"


async def test_one_resource_is_the_homes_or_one_persons(home: Home) -> None:
    """BW-REQ-2392: checked from both sides, and nobody is told whose it is."""
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
    # Another Person isn't offered it, and can't take it.
    assert _ids(_kinds(await _get(home.admin, SAM))["calendars"]) == {home.ids["sam"]}
    refused = await _save(home.admin, SAM, calendars=[home.ids["alex"]])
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
    assert _ids(_kinds(await _get(home.alex))["calendars"]) == {home.ids["alex"]}
    refused = await _save(home.alex, calendars=[home.ids["alex"], home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_offered"
    # Disconnected, it can be the Home's.
    assert (await _save(home.alex, calendars=[]))["success"]
    assert (await _call(home.admin, taking))["success"]


async def test_the_role_decides_what_is_offered_and_losing_it_keeps_what_is_connected(
    home: Home,
) -> None:
    """BW-REQ-2342: no new connection without the permission; disconnecting always works."""
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
    await _permit(home.admin)
    kinds = _kinds(await _get(home.alex))
    assert list(kinds) == ["calendars"]
    assert kinds["calendars"]["permitted"] is False
    assert _ids(kinds["calendars"]) == {home.ids["alex"]}
    refused = await _save(home.alex, mailbox=[home.ids["mail"]])
    assert refused["error"]["code"] == "connection_not_permitted"
    refused = await _save(home.alex, lists=[home.ids["list"]])
    assert refused["error"]["code"] == "connection_not_permitted"
    assert (await _save(home.alex, calendars=[]))["success"]
    assert (await _get(home.alex))["kinds"] == []


async def test_only_what_the_persons_own_account_may_read_is_offered(home: Home) -> None:
    """BW-REQ-2407: nobody connects what their own account can't read in Home Assistant."""
    home.alex_user.mock_policy({"entities": {"entity_ids": {"calendar.alex": True}}})
    kinds = _kinds(await _get(home.alex))
    assert _ids(kinds["calendars"]) == {home.ids["alex"]} and _ids(kinds["mailbox"]) == set()
    refused = await _save(home.alex, calendars=[home.ids["sam"]])
    assert refused["error"]["code"] == "connection_not_offered"


async def test_a_minor_connects_nothing_alone_and_may_still_disconnect(home: Home) -> None:
    """BW-REQ-2407: who may not give consent alone (DL-234) may not connect alone."""
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
    await _ok(home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True})
    view = await _get(home.alex)
    assert view["caretaker_managed"] is True
    # An administrator sets it up for them (DL-244).
    assert (await _get(home.admin))["caretaker_managed"] is False
    connected = await _save(home.admin, calendars=[home.ids["alex"], home.ids["sam"]])
    assert connected["success"]
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
    view = await _get(home.alex)
    assert _ids(_kinds(view)["calendars"]) == {home.ids["alex"]}
    refused = await _save(home.alex, mailbox=[home.ids["mail"]])
    assert refused["error"]["code"] == "connection_caretaker_required"
    assert (await _save(home.alex, calendars=[]))["success"]


async def test_a_missing_calendar_stays_connected_and_is_shown_unavailable(
    hass: HomeAssistant, home: Home
) -> None:
    """BW-REQ-2389: kept, never replaced by another."""
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
    er.async_get(hass).async_remove("calendar.alex")
    calendars = _kinds(await _get(home.alex))["calendars"]
    assert calendars["chosen"] == [home.ids["alex"]]
    gone = next(c for c in calendars["choices"] if c["id"] == home.ids["alex"])
    assert gone["available"] is False
    # Saving something else leaves it as it is.
    both = await _save(home.alex, calendars=[home.ids["alex"], home.ids["sam"]])
    assert both["success"]


async def test_a_deleted_persons_connections_end(hass: HomeAssistant, home: Home) -> None:
    """BW-REQ-1706, BW-REQ-2408: the record ends; the calendar itself is untouched."""
    assert (await _save(home.alex, calendars=[home.ids["alex"]]))["success"]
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
    refused = await _save(home.alex, calendars=[home.ids["alex"]])
    assert refused["error"]["code"] == "connections_unavailable"
    settings = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert settings["home"]["capabilities"] == {}
    group = {"name": "Family", "capability": "calendar", "resources": [home.ids["alex"]]}
    refused = await _call(
        home.admin, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": [group]}}
    )
    assert refused["error"]["code"] == "home_resource_not_offered"
