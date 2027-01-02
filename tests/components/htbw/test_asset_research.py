"""What the home's AI suggests about an Asset (DL-324; WP-50).

Verifies BW-REQ-1335 for suggestions: what is sent, who may ask, and that nothing is saved.
Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.components import ai_task
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import asset_records
from custom_components.htbw.asset_limits import PURPOSES
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_RESEARCH,
    COMMAND_ASSETS_SAVE,
    COMMAND_SETTINGS_HOME_SAVE,
)

from .test_assets import _add, _allow, _entry
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401


@pytest.fixture
async def asked(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> SimpleNamespace:
    """An AI source with one entity that answers tasks; what it is asked is kept."""
    provider = MockConfigEntry(
        domain="synthetic_ai", title="Synthetic AI", state=ConfigEntryState.LOADED
    )
    provider.add_to_hass(hass)
    monkeypatch.setattr(
        MockConfigEntry,
        "supported_subentry_types",
        property(lambda self: {"conversation": {}} if self.domain == "synthetic_ai" else {}),
    )
    hass.config.components.add("ai_task")
    made = SimpleNamespace(tasks=[], answer={}, entity="ai_task.synthetic")
    er.async_get(hass).async_get_or_create(
        "ai_task", "synthetic_ai", "task", suggested_object_id="synthetic", config_entry=provider
    )
    feature = int(ai_task.AITaskEntityFeature.GENERATE_DATA)
    hass.states.async_set(made.entity, "unknown", {"supported_features": feature})

    async def _generate(_hass: HomeAssistant, **task: Any) -> Any:
        made.tasks.append(task)
        if isinstance(made.answer, Exception):
            raise made.answer
        return SimpleNamespace(data=made.answer)

    monkeypatch.setattr(ai_task, "async_generate_data", _generate)
    chosen = {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"ai_source": [provider.entry_id]}}
    await _ok(home.admin, chosen)
    return made


async def _piano(client: Any, **details: str) -> str:
    saved = await _add(
        client,
        name="Synthetic Family Piano",
        type="instrument",
        details=details,
        descriptions={"owner": "A private story.", "insurance": "Synthetic cover."},
    )
    asset_id: str = saved["asset_id"]
    return asset_id


async def _research(client: Any, asset_id: str) -> Any:
    return await _call(client, {"type": COMMAND_ASSETS_RESEARCH, "asset_id": asset_id})


async def test_it_suggests_what_is_empty_and_sends_only_what_it_says(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,
) -> None:
    asset_id = await _piano(home.admin, maker="A Maker", serial_number="SYN-12", placement="By it")
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    before = await _ok(home.admin, get)
    assert before["edit"]["can_research"]
    asked.answer = {
        "detail_maker": "Another",
        "detail_year": 1918,
        "detail_year_source": "https://synthetic.example/year",
        "detail_model": "x" * 500,
        "detail_materials": "  Spruce,\n maple ",
        "detail_materials_source": "javascript:alert(1)",
        "detail_expected_life": None,
        "detail_maker_about": "A synthetic company. " * 20,
        "description_guest": "A fine piano.",
        "description_guest_source": "http://[",
        "limit_humidity_low": 40,
        "limit_humidity_high": 55.5,
        "limit_humidity_source": "https://synthetic.example/humidity",
        "limit_temperature_low": 80,
        "limit_temperature_high": 60,
        "limit_ozone_high": "much",
        "limit_noise_high": 50,
        "detail_serial_number": "guessed",
    }
    answer = await _research(home.admin, asset_id)
    assert answer["result"]["suggestions"] == [
        {
            "field": "detail:maker_about",
            "value": ("A synthetic company. " * 20).strip(),
            "source": None,
        },
        {"field": "detail:year", "value": "1918", "source": "https://synthetic.example/year"},
        {"field": "detail:materials", "value": "Spruce, maple", "source": None},
        {"field": "description:guest", "value": "A fine piano.", "source": None},
        {
            "field": "limit:humidity",
            "value": {"low": 40.0, "high": 55.5, "unit": "%"},
            "source": "https://synthetic.example/humidity",
        },
    ], "a range upside down, a word and a reading not asked for are left out"
    (task,) = asked.tasks
    assert task["entity_id"] == asked.entity and task["context"].user_id
    assert "SYN-12" in task["instructions"], "it can tell the year (DL-325)"
    assert "A Maker" in task["instructions"] and "instrument" in task["instructions"]
    sent = task["instructions"] + str(task["structure"].schema)
    for private in ("Family", "By it", "private story", "cover", "detail_maker'"):
        assert private not in sent, private
    assert await _ok(home.admin, get) == before, "nothing is saved"
    asked.answer = {"detail_year": "1918", "description_guest": "A piano, number syn-12."}
    answer = await _research(home.admin, asset_id)
    fields = [s["field"] for s in answer["result"]["suggestions"]]
    assert fields == ["detail:year"], "a guest never hears the serial number"


async def test_when_it_cannot_answer_it_says_so(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,
) -> None:
    async def _code(asset_id: str) -> str:
        code: str = (await _research(home.admin, asset_id))["error"]["code"]
        return code

    assert await _code(await _add_plain(home)) == "research_too_little"
    assert await _code("asset~none") == "no_such_asset"
    full = {k: "x" for k in ("maker", "maker_about", "model", "year", "materials", "expected_life")}
    limits = {purpose: {"applies": False} for purpose in PURPOSES}
    done = await _add(
        home.admin, name="Done", details=full, descriptions={"guest": "x"}, limits=limits
    )
    assert (await _research(home.admin, done["asset_id"]))["result"] == {"suggestions": []}
    assert not asked.tasks
    asset_id = await _piano(home.admin, model="M")
    for answer in (HomeAssistantError("no"), TimeoutError(), "Just words"):
        asked.answer = answer
        assert await _code(asset_id) == "research_failed"
    for state, attributes in (("unavailable", {"supported_features": 1}), ("unknown", {})):
        hass.states.async_set(asked.entity, state, attributes)
        assert await _code(asset_id) == "research_unavailable"
    hass.config.components.remove("ai_task")
    assert await _code(asset_id) == "research_unavailable"


async def _add_plain(home: Home) -> str:  # noqa: F811
    asset_id: str = (await _add(home.admin, name="Plain"))["asset_id"]
    return asset_id


async def test_only_who_may_change_assets_is_offered_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,
) -> None:
    """Seeing an Asset isn't enough, nor is changing one without the right to ask the AI."""
    asset_id = await _piano(home.admin, maker="A Maker")
    await _allow(home.admin, ["household"], [])
    assert (await _research(home.alex, asset_id))["error"]["code"] == "asset_not_allowed"
    await _allow(home.admin, ["household"], ["household"])
    seen = await _ok(home.alex, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    answer = await _research(home.alex, asset_id)
    assert answer["success"] is seen["edit"]["can_research"]
    assert not seen["edit"]["can_research"], "the role may not ask the AI yet"
    assert _entry(hass)


async def test_a_limit_is_suggested_in_the_unit_its_room_reads(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-330: a number is never saved under another unit than it was suggested in."""
    asset_id = await _piano(home.admin, maker="A Maker")
    monkeypatch.setattr(asset_records, "_readings", lambda *_: {"voc": (163.1, "ppb")})
    asked.answer = {"limit_voc_high": 150}
    found = await _research(home.admin, asset_id)
    assert found["result"]["suggestions"] == [
        {
            "field": "limit:voc",
            "value": {"low": None, "high": 150.0, "unit": "ppb"},
            "source": None,
        }
    ]
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    save = {**get, "type": COMMAND_ASSETS_SAVE}

    async def sensor_unit() -> str | None:
        rows = (await _ok(home.admin, get))["edit"]["readings"]
        unit: str | None = next(r["sensor_unit"] for r in rows if r["purpose"] == "voc")
        return unit

    assert await sensor_unit() is None
    other = {"low": None, "high": 150, "unit": "µg/m³"}
    await _ok(home.admin, {**save, "changes": {"limits": {"voc": other}}})
    assert await sensor_unit() == "ppb"
    await _ok(home.admin, {**save, "changes": {"limits": {"voc": {"applies": False}}}})
    assert await sensor_unit() is None
