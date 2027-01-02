"""An Asset's care profile: proposed by an AI, decided by a person (DL-332; WP-50).

Verifies BW-REQ-2708 and the care profile's requirements. Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.htbw import asset_records, asset_requests
from custom_components.htbw.asset_limits import PURPOSES
from custom_components.htbw.asset_profile import profile_valid, web_address
from custom_components.htbw.asset_requests import (
    asset_care_text,
    asset_condition,
    asset_facts,
    has_assets,
)
from custom_components.htbw.asset_status import AssetStatus, Reason
from custom_components.htbw.asset_strain import Status
from custom_components.htbw.assets import ERR_INVALID, assets
from custom_components.htbw.assist_requests import Asker
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_PROFILE,
    COMMAND_ASSETS_SAVE,
)

from .test_asset_requests import _asset
from .test_asset_research import _piano, asked  # noqa: F401
from .test_assets import _allow
from .test_assist import House, _permit, _tool, ai, house  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

DRY = "Dry air shrinks the soundboard, which can crack it."
PAGE = "https://synthetic.example/humidity"


def _line(text: str = DRY, source: str | None = None, by: str = "person") -> dict[str, Any]:
    return {"text": text, "source": source, "by": by}


async def _save(client: Any, asset_id: str, **changes: Any) -> Any:
    return await _call(
        client, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    )


def test_what_a_profile_may_hold() -> None:
    """A stored profile that isn't well formed is never used."""
    good = {
        "says": {"well": _line(), "leak": _line(), "humidity": _line(source=PAGE, by="ai")},
        "reviewed": {"at": "2027-01-01T00:00:00+00:00", "actor": "someone"},
        "basis": {"area_id": None, "facts": {"type": "other"}, "placement": {}},
    }
    assert profile_valid(None) and profile_valid(good)
    for wrong in (
        {**good, "more": 1},
        {**good, "says": {"gravity": _line()}},
        {**good, "says": {"well": _line("")}},
        {**good, "says": {"well": _line("x" * 1001)}},
        {**good, "says": {"well": _line(by="someone")}},
        {**good, "says": {"well": _line(source=PAGE)}},
        {**good, "says": {"well": _line(source="javascript:alert(1)", by="ai")}},
        {**good, "reviewed": {"at": "", "actor": "x"}},
        {**good, "basis": {**good["basis"], "facts": {"type": 1}}},
        "words",
    ):
        assert not profile_valid(wrong), wrong
    assert web_address("http://[") is None and web_address(PAGE + "x" * 2000) is None


async def test_a_person_reviews_it_and_is_asked_again_when_something_changes(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    asset_id = await _piano(home.admin, maker="A Maker")
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    assert (await _ok(home.admin, get))["profile"] is None
    says = {"well": _line("It stays in tune."), "humidity": _line(source=PAGE, by="ai")}
    saved = (await _save(home.admin, asset_id, profile=says))["result"]["profile"]
    assert saved["says"] == says and saved["since"] == [] and saved["reviewed"]["at"]
    for bad in ({"gravity": _line()}, {"well": "words"}, "words", {"well": _line(source=PAGE)}):
        assert (await _save(home.admin, asset_id, profile=bad))["error"]["code"] == ERR_INVALID

    await _save(home.admin, asset_id, details={"maker": "Another"}, placement={"light": "direct"})
    assert (await _ok(home.admin, get))["profile"]["since"] == ["moved", "changed"]
    # Somebody who can't change it isn't told who reviewed it, nor to review it.
    await _allow(home.admin, ["household"], [])
    seen = (await _ok(home.alex, get))["profile"]
    assert seen["says"] == says and seen["since"] == [] and seen["reviewed"]["name"] is None
    # Still right: nothing else has to change for that.
    kept = (await _save(home.admin, asset_id, profile={}))["result"]["profile"]
    assert kept["since"] == [] and kept["says"] == says
    gone = await _save(home.admin, asset_id, profile={"well": None, "humidity": None})
    assert gone["result"]["profile"] is None
    named = [c for a in gone["result"]["activity"]["items"] for c in a.get("changes", [])]
    assert any(c["field"] == "asset_why" and DRY in str(c) for c in named)


ANSWER: dict[str, Any] = {
    "well": "  It holds its tune,\n without cracks. ",
    "well_source": PAGE,
    "humidity_matters": True,
    "humidity_why": DRY,
    "humidity_source": PAGE,
    "humidity_low": 42,
    "humidity_high": 55,
    "humidity_danger_low": 50,
    "humidity_danger_high": 70,
    "humidity_hours": 99999,
    "temperature_matters": True,
    "temperature_why": "Upside down.",
    "temperature_low": 80,
    "temperature_high": 60,
    "illuminance_matters": False,
    "illuminance_why": "Its finish is opaque.",
    "voc_matters": True,
    "voc_high": 150,
    "ozone_why": "It doesn't say whether it matters.",
    "pm25_matters": True,
    "pm25_why": "Dust settles in the action.",
    "pm25_high": 12,
    "leak_matters": True,
    "leak_why": "Water ruins the case.",
    "noise_why": "It doesn't say that either.",
}


async def test_the_ai_proposes_and_nothing_is_saved(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asset_id = await _piano(
        home.admin, maker="A Maker", serial_number="SYN-12", placement="Beside the sofa"
    )
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    monkeypatch.setattr(asset_records, "_readings", lambda *_: {"pm25": (3.0, "mg/m³")})
    before = await _ok(home.admin, get)
    asked.answer = ANSWER
    ask = {"type": COMMAND_ASSETS_PROFILE, "asset_id": asset_id}
    found = await _ok(home.admin, ask)
    assert found["unsure"] == ["temperature", "voc", "ozone", "noise"]
    lines = {line["purpose"]: line for line in found["lines"]}
    assert lines == {
        "well": {
            "purpose": "well",
            "why": "It holds its tune, without cracks.",
            "source": PAGE,
        },
        "humidity": {
            "purpose": "humidity",
            "why": DRY,
            "source": PAGE,
            "limit": {
                "low": 42.0,
                "high": 55.0,
                "unit": "%",
                "danger_high": 70.0,
                "hours": 8760.0,
                "weight": "moderate",
            },
        },
        "illuminance": {
            "purpose": "illuminance",
            "why": "Its finish is opaque.",
            "source": None,
            "limit": {"applies": False},
        },
        "pm25": {
            "purpose": "pm25",
            "why": "Dust settles in the action.",
            "source": None,
            "limit": {"low": None, "high": 12.0, "unit": "mg/m³"},
        },
        "leak": {"purpose": "leak", "why": "Water ruins the case.", "source": None, "limit": None},
    }, "a range upside down, a danger inside the range and a line without a reason are left out"
    sent = asked.tasks[0]["instructions"] + str(asked.tasks[0]["structure"].schema)
    for private in ("SYN-12", "Family", "sofa", "private story", "cover"):
        assert private not in sent, private
    assert await _ok(home.admin, get) == before, "nothing is saved"

    # Each line, as it is proposed, can be saved.
    limits = {p: one["limit"] for p, one in lines.items() if one.get("limit")}
    says = {p: _line(one["why"], one["source"], "ai") for p, one in lines.items()}
    assert (await _save(home.admin, asset_id, limits=limits, profile=says))["success"]


async def test_every_measure_is_asked_about_and_silence_is_told(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
) -> None:
    """BW-REQ-2737: nothing is dropped in silence, and a failed answer marks nothing."""
    asset_id = await _piano(home.admin, materials="Spruce")
    ask = {"type": COMMAND_ASSETS_PROFILE, "asset_id": asset_id}
    asked.answer = {
        "noise_matters": True,
        "noise_why": "It rattles.",
        "noise_high": 70,
        "pm1_matters": False,
    }
    found = await _ok(home.admin, ask)
    assert [line["purpose"] for line in found["lines"]] == ["noise"]
    assert found["unsure"] == ["leak"], "nobody said that water can't harm it"
    assert set(found["rest"]) == set(PURPOSES) - {"noise"}
    fields = {str(key) for key in asked.tasks[0]["structure"].schema}
    assert {f"{purpose}_matters" for purpose in PURPOSES} <= fields
    assert "pm10_danger_high" in fields and "noise_danger_high" not in fields
    for nothing in ({}, {"well": "It lasts."}):
        asked.answer = nothing
        found = await _ok(home.admin, ask)
        assert found["rest"] == [] and found["unsure"] == []


async def test_a_line_can_be_challenged(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
) -> None:
    asset_id = await _piano(home.admin, materials="Spruce")
    asked.answer = ANSWER
    doubt = {"purpose": "humidity", "objection": "My tuner says 45 %.", "said": "42 to 55 %"}
    ask = {"type": COMMAND_ASSETS_PROFILE, "asset_id": asset_id, "challenge": doubt}
    assert [line["purpose"] for line in (await _ok(home.admin, ask))["lines"]] == ["humidity"]
    (task,) = asked.tasks
    assert "My tuner says 45 %." in task["instructions"] and "42 to 55 %" in task["instructions"]
    assert all(str(key).startswith("humidity_") for key in task["structure"].schema)
    await _ok(home.admin, {**ask, "challenge": {**doubt, "purpose": "well", "said": ""}})
    for wrong in (
        {},
        {**doubt, "purpose": "gravity"},
        {**doubt, "objection": "  "},
        {**doubt, "objection": "x" * 1001},
        {**doubt, "said": 1},
    ):
        answer = await _call(home.admin, {**ask, "challenge": wrong})
        assert answer["error"]["code"] == ERR_INVALID
    await _allow(home.admin, ["household"], [])
    refused = await _call(home.alex, ask)
    assert refused["error"]["code"] == "asset_not_allowed"


async def test_the_home_can_explain_it(house: House) -> None:  # noqa: F811
    """BW-REQ-2690: what anybody hears, and what only those who look after it hear."""
    await _permit(house.sam, "assets", ["household", "guest"], [])
    limits = {
        "humidity": {"low": 42, "high": 55, "unit": "%"},
        "temperature": {"low": None, "high": 75, "unit": "°F"},
        "voc": {"low": None, "high": 150, "unit": "ppb"},
        "pm25": {"low": 1, "high": None, "unit": "µg/m³"},
        "illuminance": {"applies": False},
    }
    says = {"well": _line("It holds its tune"), "humidity": _line()}
    await _asset(house, limits=limits, profile=says)
    await _asset(house, name="Synthetic Vase")
    (piano, vase) = assets(household_content(house.entry) or {}).values()
    watch = house.entry.runtime_data.asset_watch
    assert watch is not None

    def _now(status: Status, *reasons: tuple[str, str]) -> None:
        watch.found[piano.asset_id] = AssetStatus(
            status, tuple(Reason(purpose, status, why, 20) for purpose, why in reasons)
        )

    _now(Status.YELLOW, ("humidity", "outside"))
    said = f"The Synthetic Grand Piano is yellow. Humidity is outside its limits. {DRY}"
    for words in (
        "How is the synthetic grand piano?",
        "How's the synthetic grand piano doing",
        "Is the synthetic grand piano okay?",
        "Why is the synthetic grand piano yellow?",
    ):
        assert (await house.say(words, "alex")).text == said, words
    _now(Status.RED, ("leak", "water"), ("voc", "worn"), ("pm25", "danger"), ("ozone", "outside"))
    many = asset_condition(house.entry, piano)
    assert "Water was detected in its room. Chemical vapors has been" in many
    assert many.endswith("Its page shows the rest.")
    _now(Status.UNKNOWN, ("voc", "missing"))
    assert asset_condition(house.entry, piano).endswith("There's no reading for chemical vapors.")
    _now(Status.GREEN)
    assert asset_condition(house.entry, piano).endswith("is green. Every reading is good for it.")
    assert "no environment limits are set" in asset_condition(house.entry, vase)

    care = (await house.say("How do I look after the synthetic grand piano?", "alex")).text
    assert care == (
        "It holds its tune. Temperature: up to 75 °F. "
        f"Humidity: 42 to 55 %. {DRY} Chemical vapors: up to 150 ppb. Its page has the rest."
    )
    assert asset_care_text(house.hass, house.entry, Asker(), piano) == "It holds its tune."
    assert "Nothing is written yet" in asset_care_text(house.hass, house.entry, Asker(), vase)
    for other in ("How is the weather on Mars", "How do I take care of a dragon"):
        assert "Synthetic" not in (await house.say(other, "alex")).text


async def test_nothing_is_told_while_the_records_cannot_be_read(
    house: House,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Who may hear what can't be known then, so neither an answer nor a part of one is given."""
    await _permit(house.sam, "assets", ["household", "guest"], [])
    await _asset(house, profile={"well": _line("It holds its tune.")})
    asker, name = Asker("synthetic_alex"), "the synthetic grand piano"
    questions = (
        f"Tell me about {name}",
        f"How do I look after {name}?",
        f"How is {name}?",
        f"Where is {name}?",
    )
    unreadable = "BehavesWell can't read its settings right now."
    assert "It holds its tune." in asset_facts(house.hass, house.entry, asker, name).text
    assert asset_facts(house.hass, house.entry, asker, "a dragon") is asset_requests.UNKNOWN

    def _fails(*_: Any, **__: Any) -> Any:
        raise ValueError("Malformed")

    with monkeypatch.context() as broken:
        broken.setattr(asset_requests, "_owner", _fails)
        for question in questions[:2]:
            answer = await asset_requests.async_asset_by_words(
                house.hass, house.entry, asker, question
            )
            assert answer.text == unreadable, question
        broken.undo()
        broken.setattr(asset_requests, "asset_care_text", _fails)
        assert asset_facts(house.hass, house.entry, asker, name).text == unreadable
    with monkeypatch.context() as broken:
        broken.setattr(asset_requests, "household_content", lambda _: None)
        answer = await asset_requests.async_asset_by_words(
            house.hass, house.entry, asker, questions[2]
        )
        assert answer.text == unreadable
        where = await asset_requests.async_where_asset(house.hass, house.entry, asker, name)
        assert where.text == unreadable
        assert not has_assets(house.entry)
    with monkeypatch.context() as broken:
        broken.setattr(asset_requests, "assets", _fails)
        assert not has_assets(house.entry)
    with monkeypatch.context() as broken:
        broken.setattr(asset_requests, "load_holder", _fails)
        assert asset_facts(house.hass, house.entry, asker, name).text == unreadable
