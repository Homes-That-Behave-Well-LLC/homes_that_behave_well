"""The care an Asset needs regularly and each time it was given (DL-334; WP-50, WP-53).

Verifies BW-REQ-2718, BW-REQ-2719 and BW-REQ-2720. Synthetic data only.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pytest
from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.htbw.asset_duty import (
    Condition,
    duties_valid,
    later,
    standing,
    visit_texts,
)
from custom_components.htbw.asset_requests import asset_duties_text
from custom_components.htbw.assets import ERR_INVALID, assets
from custom_components.htbw.capability_catalog import build_live
from custom_components.htbw.const import DOMAIN
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.vocabulary import entity_capable
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_DUTIES,
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_SAVE,
)

from .test_asset_requests import _asset
from .test_asset_research import _piano, asked  # noqa: F401
from .test_assets import _add, _allow
from .test_assist import House, _permit, ai, house  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

TODAY = date(2027, 1, 15)
RECORDED = {"at": "2027-01-01T00:00:00+00:00", "actor": "synthetic"}
LIST = "todo.asset_care"


def _duty(**more: Any) -> dict[str, Any]:
    every = {"count": 1, "unit": "years"}
    return {
        "name": "Tuning",
        "every": every,
        "first": None,
        "who": "",
        "notes": "",
        "done": {},
        **more,
    }


def _visit(day: str, kind: str = "attested", **more: Any) -> dict[str, Any]:
    return {"date": day, "kind": kind, "recorded": RECORDED, **more}


def _stands(**more: Any) -> tuple[Condition, date | None]:
    (one,) = standing({"a": _duty(**more)}, TODAY)
    return one.condition, one.due


def test_when_it_is_due() -> None:
    """From the day it was last done; nothing known is never fine (DL-48, DL-116)."""
    assert _stands() == (Condition.UNKNOWN, None)
    assert _stands(first="2027-06-01") == (Condition.MET, date(2027, 6, 1))
    assert _stands(first="2027-01-20") == (Condition.DUE, date(2027, 1, 20))
    assert _stands(first="2027-01-15")[0] is Condition.DUE
    assert _stands(first="2027-01-14")[0] is Condition.OVERDUE
    # Late care moves the next day; the first date no longer counts.
    done = {"v": _visit("2026-03-01")}
    assert _stands(first="2025-01-01", done=done) == (Condition.MET, date(2027, 3, 1))
    # A skipped time moves on, and was never care that was given.
    skipped = {"v": _visit("2027-01-10", "waived")}
    (one,) = standing({"a": _duty(done=skipped)}, TODAY)
    assert (one.due, one.last, one.condition) == (date(2028, 1, 10), None, Condition.MET)
    assert _stands(every=None, done=done)[0] is Condition.FINISHED
    assert _stands(every=None, first="2027-02-20")[0] is Condition.MET
    # A short time between two isn't "due soon" all of the time.
    weekly = {"count": 1, "unit": "weeks"}
    assert _stands(every=weekly, done={"v": _visit("2027-01-14")})[0] is Condition.MET
    assert _stands(every=weekly, done={"v": _visit("2027-01-09")})[0] is Condition.DUE
    assert later(date(2027, 1, 31), {"count": 1, "unit": "months"}) == date(2027, 2, 28)
    assert later(date(2024, 2, 29), {"count": 1, "unit": "years"}) == date(2025, 2, 28)
    assert later(date(2026, 11, 30), {"count": 3, "unit": "months"}) == date(2027, 2, 28)
    assert later(date(9990, 1, 1), {"count": 99, "unit": "years"}) == date.max


def test_what_may_be_kept() -> None:
    cost = _visit("2026-01-01", cost="150", currency="USD", by="A Tuner")
    assert duties_valid({}) and duties_valid({"a": _duty(done={"v": cost})})
    for wrong in (
        "words",
        {"": _duty()},
        {"a": _duty(name="")},
        {"a": _duty(every={"count": 0, "unit": "years"})},
        {"a": _duty(every={"count": True, "unit": "years"})},
        {"a": _duty(every={"count": 1, "unit": "moons"})},
        {"a": _duty(first="May")},
        {"a": _duty(extra=1)},
        {"a": _duty(done={"v": _visit("May")})},
        {"a": _duty(done={"v": _visit("2026-01-01", "dismissed")})},
        {"a": _duty(done={"v": _visit("2026-01-01", cost="150")})},
        {"a": _duty(done={"v": _visit("2026-01-01", cost="a lot", currency="USD")})},
        {"a": _duty(done={"v": {"date": "2026-01-01"}})},
    ):
        assert not duties_valid(wrong), wrong
    twice = {"v": cost, "w": _visit("2026-01-01", "waived")}
    assert visit_texts({"a": _duty(done=twice)}) == {
        "Tuning|2026-01-01": "Done, A Tuner, 150 USD; Skipped"
    }


async def _save(client: Any, asset_id: str, **changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    )


def _ago(days: int) -> str:
    return (dt_util.now().date() - timedelta(days=days)).isoformat()


def _state(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None, entity_id
    return found.state


async def test_a_duty_from_its_first_day_to_the_next(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    hass.config.currency = "USD"
    asset_id = (await _add(home.admin, name="Piano"))["asset_id"]
    await hass.async_block_till_done()
    due, on = "binary_sensor.piano_care_due", "sensor.piano_next_care_date"
    assert (_state(hass, due), _state(hass, on), _state(hass, LIST)) == ("unknown", "unknown", "0")
    duty = {"name": " Annual  tuning ", "count": "1", "unit": "years", "first": _ago(5)}
    saved = (await _save(home.admin, asset_id, duty={**duty, "who": "A Tuner"}))["result"]
    (held,) = saved["duties"]
    assert (held["name"], held["condition"], held["due"], held["last"]) == (
        "Annual tuning",
        "overdue",
        _ago(5),
        None,
    )
    assert (_state(hass, due), _state(hass, on), _state(hass, LIST)) == ("on", _ago(5), "1")
    listed = (await _ok(home.admin, {"type": COMMAND_ASSETS_LIST}))["assets"]
    assert listed[0]["care"] == {"condition": "overdue", "due": _ago(5)}

    # Who did it and what it cost are only for those who may change it.
    visit = {"duty": held["id"], "date": _ago(1), "by": "A Tuner", "cost": "150.00"}
    (now,) = (await _save(home.admin, asset_id, visit=visit))["result"]["duties"]
    assert now["last"] == _ago(1) and now["condition"] == "met"
    assert (now["done"][0]["cost"], now["done"][0]["currency"]) == ("150.00", "USD")
    assert (_state(hass, due), _state(hass, LIST)) == ("off", "0")
    await _allow(home.admin, ["household"], [])
    seen = await _ok(home.alex, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert seen["duties"] == [
        {k: now[k] for k in ("id", "name", "every", "condition", "due", "last")}
    ]
    for entity in hass.states.async_all():
        assert "150.00" not in str(entity.as_dict()) and "A Tuner" not in str(entity.as_dict())
    assert not (await _save(home.alex, asset_id, visit=visit))["success"]

    # Changing a duty keeps what was done; skipping moves on without a claim that it was.
    change = {"id": held["id"], "name": "Tuning", "count": "6", "unit": "months"}
    (now,) = (await _save(home.admin, asset_id, duty=change))["result"]["duties"]
    assert now["every"] == {"count": 6, "unit": "months"} and now["last"] == _ago(1)
    before = now["due"]
    (now,) = (await _save(home.admin, asset_id, visit={"duty": held["id"], "skip": True}))[
        "result"
    ]["duties"]
    assert now["done"][0] == {"id": now["done"][0]["id"], "date": before, "kind": "waived"}
    assert now["last"] == _ago(1) and now["due"] > before

    drop = {"drop_visit": f"{held['id']}/{now['done'][0]['id']}"}
    view = (await _save(home.admin, asset_id, **drop))["result"]
    assert view["duties"][0]["due"] == before
    gone = (await _save(home.admin, asset_id, drop_duty=held["id"]))["result"]
    assert gone["duties"] == []
    fields = {c["field"] for a in gone["activity"]["items"] for c in a.get("changes", [])}
    assert {"asset_duty", "asset_visit"} <= fields


async def test_a_visit_can_plan_the_care_it_was(
    home: Home,  # noqa: F811
) -> None:
    """Verifies BW-REQ-2729."""
    asset_id = (await _add(home.admin, name="Piano"))["asset_id"]
    visit = {"name": " Annual  tuning ", "count": "1", "unit": "years", "date": _ago(3)}
    (held,) = (await _save(home.admin, asset_id, visit={**visit, "by": "A Tuner"}))["result"][
        "duties"
    ]
    assert (held["name"], held["who"], held["last"]) == ("Annual tuning", "A Tuner", _ago(3))
    assert held["every"] == {"count": 1, "unit": "years"} and held["condition"] == "met"
    assert held["due"] == later(date.fromisoformat(_ago(3)), held["every"]).isoformat()
    # Without how often, it was done once and nothing is planned.
    once = (await _save(home.admin, asset_id, visit={"name": "Moved", "date": _ago(1)}))["result"]
    assert next(d for d in once["duties"] if d["name"] == "Moved")["condition"] == "finished"
    for wrong in (
        {"name": "", "date": _ago(1)},
        {"name": "A", "count": "2", "date": _ago(1)},
        {"name": "A", "date": "2199-01-01"},
        {"name": "A", "skip": True},
        {"duty": held["id"], "name": "Another", "date": _ago(1)},
    ):
        assert not (await _save(home.admin, asset_id, visit=wrong))["success"], wrong
    ask = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    assert len((await _ok(home.admin, ask))["duties"]) == 2, "what is refused plans nothing"


async def test_what_is_not_care_is_refused(
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin))["asset_id"]
    saved = await _save(home.admin, asset_id, duty={"name": "Cleaning"})
    duty_id = saved["result"]["duties"][0]["id"]
    for changes, code in (
        ({"duty": {"name": ""}}, ERR_INVALID),
        ({"duty": {"name": "A", "count": "two", "unit": "years"}}, ERR_INVALID),
        ({"duty": {"name": "A", "count": "2"}}, ERR_INVALID),
        ({"duty": {"name": "A", "color": "red"}}, ERR_INVALID),
        ({"duty": {"id": "gone", "name": "A"}}, ERR_INVALID),
        ({"duty": {"name": "A", "first": "soon"}}, "asset_date_invalid"),
        ({"visit": {"duty": duty_id, "date": "2199-01-01"}}, "asset_date_future"),
        ({"visit": {"duty": duty_id}}, "asset_date_invalid"),
        ({"visit": {"duty": duty_id, "date": _ago(1), "cost": "-1"}}, "asset_amount_invalid"),
        # Nobody said when it is due, so there is no time to skip.
        ({"visit": {"duty": duty_id, "skip": True}}, ERR_INVALID),
        ({"visit": "words"}, ERR_INVALID),
        ({"visit": {"duty": "gone", "date": _ago(1)}}, ERR_INVALID),
        ({"drop_visit": duty_id}, ERR_INVALID),
        ({"drop_visit": 5}, ERR_INVALID),
        ({"drop_duty": "gone"}, ERR_INVALID),
        ({"duties": {}}, ERR_INVALID),
    ):
        assert (await _save(home.admin, asset_id, **changes))["error"]["code"] == code, changes


async def test_home_assistants_list_records_who_said_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_admin_user: Any,
) -> None:
    """Ticking is somebody saying that it was done; nobody else can say it."""
    asset_id = (await _add(home.admin, name="Piano"))["asset_id"]
    await _save(home.admin, asset_id, duty={"name": "Tuning", "first": _ago(3)})
    await hass.async_block_till_done()

    user = await hass.auth.async_create_user("Synthetic", group_ids=[GROUP_ID_USER])

    async def _tick(user_id: str | None, **more: Any) -> None:
        await hass.services.async_call(
            "todo",
            "update_item",
            {"item": "Piano: Tuning", "status": "completed", **more},
            target={"entity_id": LIST},
            blocking=True,
            context=Context(user_id=user_id),
        )

    for user_id, more, key in (
        (None, {}, "care_who"),
        (user.id, {}, "care_not_saved"),
        (hass_admin_user.id, {"status": "needs_action"}, "care_only_done"),
    ):
        with pytest.raises(ServiceValidationError) as refused:
            await _tick(user_id, **more)
        assert refused.value.translation_key == key
        assert _state(hass, LIST) == "1"
    await _tick(hass_admin_user.id)
    assert _state(hass, LIST) == "0"
    view = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert view["duties"][0]["condition"] == "finished"
    assert view["duties"][0]["last"] == dt_util.now().date().isoformat()


async def test_the_ai_suggests_and_nothing_is_saved(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: Any,  # noqa: F811
) -> None:
    asset_id = await _piano(home.admin, maker="A Maker", serial_number="SYN-1")
    good = {"care1_name": "Tuning", "care1_count": 1.0, "care1_unit": "years"}
    asked.answer = {
        **good,
        "care1_who": "A piano tuner",
        "care1_why": "Its strings stretch.",
        "care1_source": "https://synthetic.example/care",
        "care2_name": "Without a time",
        "care3_name": "Half",
        "care3_count": 0.5,
        "care3_unit": "years",
        "care4_name": "Moons",
        "care4_count": 2,
        "care4_unit": "moons",
    }
    found = await _ok(home.admin, {"type": COMMAND_ASSETS_DUTIES, "asset_id": asset_id})
    assert found["lines"] == [
        {
            "name": "Tuning",
            "every": {"count": 1, "unit": "years"},
            "who": "A piano tuner",
            "notes": "Its strings stretch.",
            "source": "https://synthetic.example/care",
        }
    ]
    assert "SYN-1" not in str(asked.tasks)
    view = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert view["duties"] == []
    await _allow(home.admin, ["household"], [])
    refused = await _call(home.alex, {"type": COMMAND_ASSETS_DUTIES, "asset_id": asset_id})
    assert not refused["success"]


async def test_the_home_says_when_it_was_done_and_is_due(house: House) -> None:  # noqa: F811
    await _permit(house.sam, "assets", ["household"], [])
    for question in ("What care is due?", "What needs maintenance?"):
        assert (await house.say(question, "alex")).text == "I can't tell you about that."
    await _asset(house, "Synthetic Piano", area_id=house.den)
    assert (await house.say("What care is due?", "alex")).text == (
        "No care is due for the home's assets."
    )
    (asset_id,) = assets(household_content(house.entry) or {})
    said = (await house.say("When was the synthetic piano last tuned?", "alex")).text
    assert said == "No regular care is set up for the Synthetic Piano."
    duty = {"name": "Annual tuning", "count": "1", "unit": "years", "first": "2020-03-05"}
    await _save(house.sam, asset_id, duty=duty)
    assert (await house.say("What care is due?", "alex")).text == (
        "Annual tuning for the Synthetic Piano: it's been overdue since March 5, 2020."
    )
    late = "Annual tuning: it's been overdue since March 5, 2020, and never recorded as done."
    for question in (
        "When is the synthetic piano due for tuning?",
        "When is the synthetic piano due?",
        "When does the synthetic piano need tuning?",
    ):
        assert (await house.say(question, "alex")).text == late, question
    asset = assets(household_content(house.entry) or {})[asset_id]
    visit = {"duty": next(iter(asset.duties)), "date": _ago(0), "by": "A Tuner", "cost": "99"}
    await _save(house.sam, asset_id, visit=visit)
    for question in (
        "When was the synthetic piano last tuned?",
        "When did we last tune the synthetic piano?",
    ):
        said = (await house.say(question, "alex")).text
        assert said.startswith("Annual tuning: last done on ") and "due on" in said, question
        assert "A Tuner" not in said and "99" not in said
    asset = assets(household_content(house.entry) or {})[asset_id]
    assert asset_duties_text(asset, "waxed", last=True).startswith("I have no record of that")
    refused = (await house.say("When was the synthetic piano last tuned?", "tablet")).text
    assert refused == "I can't tell you about that."


async def test_its_own_list_is_never_the_homes_to_do_list(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Verifies BW-REQ-2720: the home's lists are the ones it made, such as a shopping list."""
    assert hass.states.get(LIST) is not None
    assert not entity_capable(hass, LIST, "todo")
    assert DOMAIN not in build_live(hass)["todo"].sources, "only the home's own lists"
