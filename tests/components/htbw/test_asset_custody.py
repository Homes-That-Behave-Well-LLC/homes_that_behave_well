"""Who has an Asset while it is away, and how it came back (DL-49, DL-336; WP-50).

Verifies BW-REQ-2725, BW-REQ-2726, BW-REQ-2727 and BW-REQ-2728. Synthetic data only.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.htbw.asset_custody import (
    Away,
    away,
    checked_in,
    checked_out,
    custody_dropped,
    custody_texts,
    custody_valid,
)
from custom_components.htbw.asset_worth import WorthError
from custom_components.htbw.assets import ERR_DATE_ORDER, ERR_INVALID, assets
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_SAVE,
)

from .test_asset_requests import _asset
from .test_assets import _add, _allow
from .test_assist import House, _permit, ai, house  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

TODAY = date(2027, 1, 15)
BY: dict[str, Any] = {"today": TODAY, "actor": "synthetic", "at": "2027-01-15T12:00:00+00:00"}
HOLDER = "Synthetic Museum"


def _out(**more: Any) -> dict[str, Any]:
    return checked_out({}, {"holder": HOLDER, "begin": "2027-01-02", **more}, **BY)


def test_a_period_starts_and_ends_only_when_somebody_says_so() -> None:
    """A day that passes ends nothing (DL-49)."""
    held = _out(expected="2027-01-10", purpose=" Exhibition ")
    assert custody_valid(held) and custody_valid({})
    assert away(held) == Away(date(2027, 1, 2), date(2027, 1, 10))
    (period_id,) = held
    with pytest.raises(WorthError):
        checked_out(held, {"holder": "Another", "begin": "2027-01-03"}, **BY)
    back = checked_in(held, {"end": "2027-01-12", "condition": "A scratch"}, **BY)
    assert away(back) is None and custody_valid(back)
    assert back[period_id]["holder"] == HOLDER
    with pytest.raises(WorthError):
        checked_in(back, {"end": "2027-01-12"}, **BY)
    lost = checked_in(held, {"end": "2027-01-12", "outcome": "lost"}, **BY)
    assert custody_texts({**back, "b": lost[period_id]}) == {
        f"{HOLDER}|2027-01-02": "returned on 2027-01-12, back by 2027-01-10, Exhibition, "
        "A scratch; lost on 2027-01-12, back by 2027-01-10, Exhibition"
    }
    # What was said can be put right, also once it ended.
    right = {"id": period_id, "holder": "Another", "begin": "2027-01-03"}
    changed = checked_out(back, right, **BY)
    assert changed[period_id]["closed"] == back[period_id]["closed"]
    assert changed[period_id]["opened"] == held[period_id]["opened"]
    with pytest.raises(WorthError) as refused:
        checked_out(back, {**right, "begin": "2027-01-13"}, **BY)
    assert refused.value.reason == "order"
    assert custody_dropped(back, period_id) == {}


def test_what_may_be_kept() -> None:
    (one,) = _out().values()
    closed = {"end": "2027-01-03", "outcome": "kept", "at": "x", "actor": "y"}
    assert custody_valid({"a": one, "b": {**one, "closed": closed}})
    for wrong in (
        "words",
        {"": one},
        {"a": one, "b": one},
        {"a": {**one, "holder": ""}},
        {"a": {**one, "begin": "May"}},
        {"a": {**one, "expected": "May"}},
        {"a": {**one, "notes": 5}},
        {"a": {**one, "extra": "x"}},
        {"a": {**one, "opened": {}}},
        {"a": {**one, "closed": {**closed, "outcome": "late"}}},
        {"a": {**one, "closed": {"end": "2027-01-03"}}},
        {"a": {**one, "closed": {**closed, "notes": 5}}},
    ):
        assert not custody_valid(wrong), wrong


async def _save(client: Any, asset_id: str, **changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    )


def _ago(days: int) -> str:
    return (dt_util.now().date() - timedelta(days=days)).isoformat()


def _states(hass: HomeAssistant) -> tuple[str, str]:
    found = [
        hass.states.get(one)
        for one in ("binary_sensor.piano_checked_out", "sensor.piano_expected_back")
    ]
    assert found[0] and found[1]
    return found[0].state, found[1].state


async def test_out_and_back_again(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin, name="Piano"))["asset_id"]
    await hass.async_block_till_done()
    assert _states(hass) == ("off", "unknown")
    out = {"holder": f" {HOLDER} ", "begin": _ago(9), "expected": _ago(2), "insured_by": "Them"}
    saved = (await _save(home.admin, asset_id, custody=out))["result"]["custody"]
    assert saved["away"] == {"since": _ago(9), "expected": _ago(2), "late": True}
    (period,) = saved["periods"]
    assert (period["holder"], period["insured_by"], period["closed"]) == (HOLDER, "Them", None)
    assert _states(hass) == ("on", _ago(2))
    listed = (await _ok(home.admin, {"type": COMMAND_ASSETS_LIST}))["assets"]
    assert listed[0]["away"] == saved["away"]

    # Others see that it is away, never who has it; and nothing of that is in Home Assistant.
    await _allow(home.admin, ["household"], [])
    seen = await _ok(home.alex, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert seen["custody"] == {"away": saved["away"]}
    assert HOLDER not in str(seen)
    for entity in hass.states.async_all():
        assert HOLDER not in str(entity.as_dict())
    assert not (await _save(home.alex, asset_id, checkin={"end": _ago(1)}))["success"]

    back = (await _save(home.admin, asset_id, checkin={"end": _ago(1)}))["result"]
    assert back["custody"]["away"] is None
    assert back["custody"]["periods"][0]["closed"] == {"end": _ago(1), "outcome": "returned"}
    assert _states(hass) == ("off", "unknown")
    gone = (await _save(home.admin, asset_id, drop_custody=period["id"]))["result"]
    assert gone["custody"] == {"away": None, "periods": []}
    fields = {c["field"] for a in gone["activity"]["items"] for c in a.get("changes", [])}
    assert "asset_custody" in fields


async def test_what_cannot_be_said_is_refused(
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin))["asset_id"]
    good = {"holder": HOLDER, "begin": _ago(5)}
    for changes, code in (
        ({"checkin": {"end": _ago(1)}}, ERR_INVALID),
        ({"custody": "words"}, ERR_INVALID),
        ({"custody": {**good, "holder": " "}}, ERR_INVALID),
        ({"custody": {**good, "color": "red"}}, ERR_INVALID),
        ({"custody": {**good, "id": "gone"}}, ERR_INVALID),
        ({"custody": {"holder": HOLDER}}, "asset_date_invalid"),
        ({"custody": {**good, "begin": "2199-01-01"}}, "asset_date_future"),
        ({"custody": {**good, "expected": _ago(6)}}, ERR_DATE_ORDER),
        ({"drop_custody": "gone"}, ERR_INVALID),
        ({"drop_custody": 5}, ERR_INVALID),
    ):
        assert (await _save(home.admin, asset_id, **changes))["error"]["code"] == code, changes
    await _save(home.admin, asset_id, custody=good)
    for checkin, code in (
        ({"end": _ago(6)}, ERR_DATE_ORDER),
        ({"end": _ago(1), "outcome": "late"}, ERR_INVALID),
        ({"end": _ago(1), "color": "red"}, ERR_INVALID),
    ):
        refused = await _save(home.admin, asset_id, checkin=checkin)
        assert refused["error"]["code"] == code, checkin


async def test_the_home_says_what_is_checked_out(
    hass: HomeAssistant,
    house: House,  # noqa: F811
) -> None:
    await _permit(house.sam, "assets", ["household"], [])
    for question in ("What is checked out?", "Who has the synthetic piano?"):
        assert HOLDER not in (await house.say(question, "alex")).text
    await _asset(house, "Synthetic Piano", area_id=house.den)
    (asset_id,) = assets(household_content(house.entry) or {})
    not_out = "The Synthetic Piano isn't checked out."
    for question, answer in (
        ("Is the synthetic piano checked out?", not_out),
        ("Who has the synthetic piano?", not_out),
        ("When is the synthetic piano coming back?", not_out),
        ("What is checked out?", "None of the home's assets is checked out."),
    ):
        assert (await house.say(question, "alex")).text == answer, question
    out = {"holder": HOLDER, "begin": "2020-03-05", "expected": "2020-04-01"}
    await _save(house.sam, asset_id, custody=out)
    told = (
        "The Synthetic Piano has been checked out since March 5, 2020, "
        "and was due back on April 1, 2020."
    )
    for question in (
        "Is the synthetic piano checked out?",
        "Is the synthetic piano on loan?",
        "When is the synthetic piano coming back?",
        "When will the synthetic piano be back?",
        "What is checked out?",
    ):
        assert (await house.say(question, "alex")).text == told, question
    where = (await house.say("Where is the synthetic piano?", "alex")).text
    assert where.endswith(told)
    # Who has it only for whoever may change Assets.
    asked = "Who has the synthetic piano?"
    assert (await house.say(asked, "alex")).text == f"{told} I can't tell you who has it."
    await _permit(house.sam, "assets", ["household"], ["household"])
    assert (await house.say(asked, "alex")).text == f"{HOLDER} has it. {told}"
    (period_id,) = assets(household_content(house.entry) or {})[asset_id].custody
    await _save(
        house.sam, asset_id, custody={"id": period_id, "holder": HOLDER, "begin": "2020-03-05"}
    )
    said = (await house.say("Is the synthetic piano checked out?", "alex")).text
    assert said.endswith("Nobody has said when it's due back.")
