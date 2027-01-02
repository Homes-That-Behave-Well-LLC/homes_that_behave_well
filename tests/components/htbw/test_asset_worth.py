"""What was paid for an Asset, what it was worth, and an insurer's list (DL-333; WP-50).

Verifies BW-REQ-2696, BW-REQ-2715, BW-REQ-2716 and BW-REQ-2717. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.htbw.asset_worth import worth_valid
from custom_components.htbw.assets import ERR_INVALID, ERR_TOO_LONG
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_INSURANCE,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_SAVE,
)

from .test_assets import _add, _allow
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

VALUE = {"date": "2026-03-01", "amount": "18000.50", "method": "appraisal", "by": "An Appraiser"}


def test_what_may_be_kept() -> None:
    """A stored record that isn't well formed is never used."""
    good: dict[str, Any] = {
        "about": {"date": "2001-05-06", "price": "900", "currency": "USD"},
        "values": {"a": {**VALUE, "currency": "USD"}},
    }
    assert worth_valid(None) and worth_valid(good)
    for wrong in (
        "words",
        {"about": {}},
        {**good, "about": {"price": "900"}},
        {**good, "about": {"price": "9e3", "currency": "USD"}},
        {**good, "about": {"date": "May 2001"}},
        {**good, "values": {"a": VALUE}},
        {**good, "values": {"a": {**VALUE, "currency": "USD", "method": "guess"}}},
        {**good, "values": {"a": {**VALUE, "currency": "USD", "date": "2026-02-30"}}},
        {**good, "values": {"": {**VALUE, "currency": "USD"}}},
    ):
        assert not worth_valid(wrong), wrong


async def test_purchase_and_values_are_kept_for_those_who_may_change_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin))["asset_id"]

    async def _save(**changes: Any) -> dict[str, Any]:
        return await _call(
            home.admin, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
        )

    hass.config.currency = "USD"
    empty = (await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}))["worth"]
    assert empty == {"about": {}, "values": [], "currency": "USD"}
    bought = {"date": "2001-05-06", "price": " 1200.00 ", "from": "A Dealer", "policy": "SYN-POL"}
    saved = (await _save(worth=bought))["result"]["worth"]
    assert saved["about"] == {**bought, "price": "1200.00", "currency": "USD"}
    await _save(value={**VALUE, "date": "2020-01-01", "amount": "15000"})
    # What was written in another currency keeps it.
    hass.config.currency = "EUR"
    worth = (await _save(value=VALUE))["result"]["worth"]
    assert [(v["date"], v["amount"], v["currency"]) for v in worth["values"]] == [
        ("2026-03-01", "18000.50", "EUR"),
        ("2020-01-01", "15000", "USD"),
    ]
    assert worth["about"]["currency"] == "USD"
    for changes, code in (
        ({"worth": {"price": "-5"}}, "asset_amount_invalid"),
        ({"worth": {"price": "a lot"}}, "asset_amount_invalid"),
        ({"worth": {"date": "2001-13-01"}}, "asset_date_invalid"),
        ({"worth": {"date": "soon"}}, "asset_date_invalid"),
        ({"worth": {"notes": "x" * 501}}, ERR_TOO_LONG),
        ({"worth": {"notes": 5}}, ERR_INVALID),
        ({"worth": {"color": "red"}}, ERR_INVALID),
        ({"worth": "words"}, ERR_INVALID),
        ({"value": {**VALUE, "method": "guess"}}, ERR_INVALID),
        ({"value": {"amount": "5", "method": "own"}}, "asset_date_invalid"),
        ({"value": {**VALUE, "amount": ""}}, "asset_amount_invalid"),
        ({"value": "words"}, ERR_INVALID),
        ({"drop_value": "nothing"}, ERR_INVALID),
    ):
        assert (await _save(**changes))["error"]["code"] == code, changes

    # Nobody else is given any of it, and nothing of it is on a device or an entity.
    await _allow(home.admin, ["household"], [])
    seen = str(await _ok(home.alex, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}))
    seen += str(await _ok(home.alex, {"type": COMMAND_ASSETS_LIST}))
    seen += str(list(dr.async_get(hass).devices)) + str(list(er.async_get(hass).entities.values()))
    seen += str([state.as_dict() for state in hass.states.async_all()])
    for private in ("worth", "18000", "A Dealer", "SYN-POL"):
        assert private not in seen, private

    view = (await _save(drop_value=worth["values"][0]["id"]))["result"]
    assert [v["date"] for v in view["worth"]["values"]] == ["2020-01-01"]
    named = {
        (c["field"], c["item"], c["before"], c["after"])
        for a in view["activity"]["items"]
        for c in a.get("changes", [])
    }
    assert ("asset_worth", "price", None, "1200.00 USD") in named
    assert ("asset_value", "2026-03-01", "18000.50 EUR", None) in named
    cleared = await _save(
        worth={"date": "", "price": None, "from": "", "policy": ""},
        drop_value=view["worth"]["values"][0]["id"],
    )
    assert cleared["result"]["worth"] == {"about": {}, "values": [], "currency": "EUR"}


async def test_an_insurers_list_is_only_for_those_who_may_change_assets(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    hass.config.currency = "USD"
    piano = (await _add(home.admin))["asset_id"]
    other = (await _add(home.admin, name="Furnace"))["asset_id"]
    changes = {
        "worth": {"price": "1200", "date": "2001-05-06"},
        "value": VALUE,
        "details": {"serial_number": "SYN-1"},
        "descriptions": {"insurance": "Synthetic cover."},
    }
    await _ok(home.admin, {"type": COMMAND_ASSETS_SAVE, "asset_id": piano, "changes": changes})
    ask = {"type": COMMAND_ASSETS_INSURANCE, "asset_ids": [other, piano, "asset~gone"]}
    furnace, row = (await _ok(home.admin, ask))["rows"]
    assert furnace["name"] == "Furnace" and furnace["value"] is None and furnace["price"] is None
    assert (row["serial_number"], row["insurance"]) == ("SYN-1", "Synthetic cover.")
    assert (row["price"], row["price_currency"], row["purchased"]) == ("1200", "USD", "2001-05-06")
    assert (row["value"], row["method"], row["by"]) == ("18000.50", "appraisal", "An Appraiser")
    await _allow(home.admin, ["household"], [])
    assert (await _call(home.alex, ask))["error"]["code"] == "asset_not_allowed"
