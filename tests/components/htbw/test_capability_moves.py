"""Giving a capability to another part of the home while it is set up (DL-276; WP-24, WP-25).

The change names every setup it would leave behind and does nothing until exactly that is
confirmed. Confirmed, those entries and their Confirm who is asking levels are removed, and
nothing joins the new owner by itself. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import capability_moves
from custom_components.htbw.const import RECORD_MERGED, RECORD_PLACE, STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import (
    apply_function_permissions,
    function_permissions,
)
from custom_components.htbw.person_connections import connections, end_for_capabilities
from custom_components.htbw.security_levels import drop_levels, security_levels
from custom_components.htbw.websocket import (
    COMMAND_OPERATIONAL_TRUST_SAVE,
    COMMAND_PLACES_GET,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming
from .test_household_roles import _fail_writes
from .test_merged_places import _configured_merge, _records
from .test_merged_places import home as merged_home  # noqa: F401
from .test_person_connections import (
    ALEX,
    Home,
    _call,
    _content,
    _group,
    _ok,
    _save_groups,
    home,  # noqa: F401
)

AT = "2026-01-01T00:00:00+00:00"


def _choice(**placed: str | None) -> dict[str, Any]:
    return {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": placed}


def _review(response: dict[str, Any]) -> dict[str, Any]:
    assert response["success"], response
    review: dict[str, Any] = response["result"]["access_review"]
    return review


def _stored(home: Home) -> Any:  # noqa: F811
    return copy.deepcopy((_content(home.entry, STORE_HOUSEHOLD), _content(home.entry)))


async def _level(client: Any, subject: str, key: str) -> None:
    await _ok(
        client,
        {
            "type": COMMAND_OPERATIONAL_TRUST_SAVE,
            "subject": subject,
            "changes": {key: {"view": "high"}},
        },
    )


async def _home_vocabulary(client: Any, *groups: dict[str, Any]) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": list(groups)}}
    )


async def test_a_capability_moves_only_once_confirmed_in_every_direction(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-276: Person to Home, Home to Place, Place to Person; each asks, then removes."""
    calendar = home.ids["alex"]
    work = _group("Work", "calendar", calendar)
    assert (await _save_groups(home.alex, [work]))["success"]
    await _level(home.alex, f"person:{ALEX}", "calendar|Work")
    assert calendar in security_levels(_content(home.entry))

    # Asked, naming whose it is; nothing changes until it is confirmed.
    before = _stored(home)
    review = _review(await _call(home.admin, _choice(calendar="home")))
    (move,) = review["moves"]
    assert (move["function"], move["to"]) == ("calendar", "home")
    assert [w["kind"] for w in move["where"]] == ["person"] and move["where"][0]["name"]
    assert _stored(home) == before
    stale = await _call(home.admin, {**_choice(calendar="home"), "confirmed_review": "x"})
    assert _review(stale)["digest"] == review["digest"] and _stored(home) == before

    moved = await confirming(_call, home.admin, _choice(calendar="home"))
    assert moved["success"], moved
    (ended,) = connections(_content(home.entry))
    assert not ended.active
    (raw,) = _content(home.entry)["connections"].values()
    assert raw["ended"]["basis"] == "capability_moved"
    assert calendar not in security_levels(_content(home.entry))
    # Never shared by itself: offered to the Home, and set up only when somebody adds it.
    assert moved["result"]["home"]["vocabulary"] == []
    assert calendar in {o["id"] for o in moved["result"]["home"]["capabilities"]["calendar"]}

    assert (await _home_vocabulary(home.admin, _group("Family", "calendar", calendar)))["success"]
    await _level(home.admin, "home", "calendar|Family")
    (move,) = _review(await _call(home.admin, _choice(calendar="place")))["moves"]
    assert move["where"] == [{"kind": "home", "name": ""}]
    assert (await confirming(_call, home.admin, _choice(calendar="place")))["success"]
    view = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert view["home"]["vocabulary"] == []
    assert calendar not in security_levels(_content(home.entry))

    den = ar.async_get(hass).async_create("Synthetic Den").id
    group = {"name": "Den dates", "capability": "calendar", "entity_ids": ["calendar.alex"]}
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": den, "vocabulary": [group]})
    await _level(home.admin, f"place:{den}", "calendar|Den dates")
    (move,) = _review(await _call(home.admin, _choice(calendar="person")))["moves"]
    assert move["where"] == [{"kind": "place", "name": "Synthetic Den"}]
    assert (await confirming(_call, home.admin, _choice(calendar="person")))["success"]
    place = await _ok(home.admin, {"type": COMMAND_PLACES_GET, "area_id": den})
    assert place["vocabulary"] == []
    assert security_levels(_content(home.entry)) == {}


async def test_only_a_move_asks_and_ignore_keeps_every_setup(home: Home) -> None:  # noqa: F811
    """DL-247, DL-276: ignored it stays, unused; given back where it is set up, nothing asks."""
    assert (await _save_groups(home.alex, [_group("Work", "calendar", home.ids["alex"])]))[
        "success"
    ]
    assert _review(await _call(home.admin, _choice(calendar="ignore")))["moves"] == []
    assert (await confirming(_call, home.admin, _choice(calendar="ignore")))["success"]
    assert [c.active for c in connections(_content(home.entry))] == [True]
    back = await _call(home.admin, _choice(calendar="person"))
    assert "access_review" not in back["result"]
    assert [c.active for c in connections(_content(home.entry))] == [True]


async def test_a_page_says_what_is_someones_own_and_who_provides_each(
    home: Home,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-276: a capability with nothing left to choose says whose it is, to administrators."""
    weather = home.ids["weather"]
    await _ok(home.admin, _choice(weather="person"))
    permit = {"weather": {"view": ["household"], "control": []}}
    await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": permit})
    assert (await _save_groups(home.alex, [_group("Sky", "weather", weather)]))["success"]
    # Still Alex's own while it belongs to the Home, as anything moved before a move asked is.
    with monkeypatch.context() as patched:
        _fail_writes(home.entry, STORE_TRUST, patched)
        await confirming(_call, home.admin, _choice(weather="home"))
    shown = (await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET}))["home"]
    assert "weather" not in shown["capability_ids"]
    (whose,) = shown["only_elsewhere"]["weather"]
    assert whose
    assert shown["capability_providers"]["calendar"] == ["synthetic"]


async def test_a_merged_place_is_one_place_and_loses_only_what_moved(
    hass: HomeAssistant,
    merged_home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-276: named once, removed from its members and itself; the rest stays as it was."""
    client = await hass_ws_client(hass)
    entry = merged_home["entry"]
    await _configured_merge(hass, merged_home, client)
    choice = _choice(lighting="home", climate="home")
    moves = _review(await _call(client, choice))["moves"]
    assert [(m["function"], m["where"]) for m in moves] == [
        (c, [{"kind": "place", "name": "Great Room"}]) for c in ("climate", "lighting")
    ]
    assert (await confirming(_call, client, choice))["success"]
    await hass.async_block_till_done()
    records = [*_records(entry, RECORD_PLACE).values(), *_records(entry, RECORD_MERGED).values()]
    left = {g["capability"] for r in records for g in r.data.get("vocabulary", [])}
    assert left == {"media"}


async def test_a_place_that_cannot_be_read_is_not_named_or_touched(
    hass: HomeAssistant,
    merged_home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-276: fail closed; the change is saved and the unreadable Place is left as it is."""
    client = await hass_ws_client(hass)
    await _configured_merge(hass, merged_home, client)

    def _malformed(*_: Any) -> Any:
        raise ValueError

    monkeypatch.setattr(capability_moves, "place_holders", _malformed)
    monkeypatch.setattr(capability_moves, "load_holder", _malformed)
    before = {r.key: dict(r.data) for r in merged_home["entry"].runtime_data.records}
    response = await _call(client, _choice(lighting="home"))
    assert response["success"] and "access_review" not in response["result"]
    assert {r.key: dict(r.data) for r in merged_home["entry"].runtime_data.records} == before


async def test_what_could_not_be_removed_is_said_and_is_unused(
    home: Home,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-276: the new place is saved first; what stays behind is reported, never hidden."""
    assert (await _save_groups(home.alex, [_group("Work", "calendar", home.ids["alex"])]))[
        "success"
    ]
    with monkeypatch.context() as patched:
        _fail_writes(home.entry, STORE_TRUST, patched)
        failed = await confirming(_call, home.admin, _choice(calendar="home"))
    assert failed["error"]["code"] == "move_incomplete"
    view = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    calendar = next(f for f in view["functions"] if f["function"] == "calendar")
    assert calendar["place"] == "home"
    assert [w["kind"] for w in calendar["still_set_up_in"]] == ["person"]


def test_removing_nothing_changes_nothing() -> None:
    """The removals are exact: with nothing named, the records are untouched."""
    content: dict[str, Any] = {}
    capability_moves.remove_from_home(content, set(), actor="synthetic-admin", at=AT)
    end_for_capabilities(content, set(), actor="synthetic-admin", at=AT)
    drop_levels(content, {("home", "gone")})
    assert not content.get("connections") and "home_resources" not in content


def test_whoever_may_control_may_view() -> None:
    """DL-276: on every save, and for anything saved before."""

    def _save(trust: dict[str, Any], **lock: list[str]) -> tuple[Any, Any]:
        apply_function_permissions(
            trust,
            changes={"lock": lock},
            roles={"household", "guest"},
            actor="synthetic-admin",
            at=AT,
        )
        held = function_permissions(trust)["lock"]
        return held.view, held.control

    trust: dict[str, Any] = {}
    assert _save(trust, control=["household"]) == (("household",), ("household",))
    assert _save(trust, view=["household", "guest"]) == (("household", "guest"), ("household",))
    assert _save(trust, view=["guest"]) == (("guest",), ()), "without view there is no control"
    trust["function_permissions"]["lock"].update(view=[], control=["guest"])
    held = function_permissions(trust)["lock"]
    assert (held.view, held.control) == (("guest",), ("guest",))
