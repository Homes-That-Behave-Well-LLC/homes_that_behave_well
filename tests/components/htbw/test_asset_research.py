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

from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_RESEARCH,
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
    ], "what is too long and what wasn't asked for are left out"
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
    done = await _add(home.admin, name="Done", details=full, descriptions={"guest": "x"})
    assert (await _research(home.admin, done["asset_id"]))["result"]["suggestions"] == []
    (task,) = asked.tasks
    assert {str(one) for one in task["structure"].schema} == {
        "value",
        "value_reason",
        "value_source",
        "question_1",
        "question_2",
        "question_3",
    }, "only what it is worth now can still be asked (DL-339)"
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


async def test_it_asks_and_uses_what_it_is_told(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,
) -> None:
    """BW-REQ-2735 and BW-REQ-2736: answers are sent when asked again, and nothing is kept."""
    asset_id = await _piano(home.admin, maker="A Maker")
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    before = await _ok(home.admin, get)
    asked.answer = {
        "question_1": "  Is it an\n original?",
        "question_2": "x" * 301,
        "question_3": "is it an original?",
        "detail_maker_about": "A true sentence. " + "More and more. " * 200,
    }
    answer = (await _research(home.admin, asset_id))["result"]
    assert answer["questions"] == ["Is it an original?"], "each once, and none that is too long"
    (history,) = answer["suggestions"]
    assert len(history["value"]) <= 2000 and history["value"].endswith("more.")
    assert "give their history" in asked.tasks[-1]["instructions"]
    assert "description_owner" not in str(asked.tasks[-1]["structure"].schema)

    asked.answer = {
        "question_1": "Is it an original?",
        "question_2": "Is there a signature?",
        "detail_maker": "A. Maker",
        "description_guest": "A fine piano.",
        "description_owner": "Bought from a neighbor.",
        "worth_from": "A neighbor",
    }
    told = {
        "type": COMMAND_ASSETS_RESEARCH,
        "asset_id": asset_id,
        "said": {"about": "It was a gift", "details": {"year": "1918"}},
        "answers": [
            {"question": "Is it an original?", "answer": " Yes, \n signed "},
            {"question": "Any marks?", "answer": " "},
        ],
    }
    answer = await _ok(home.admin, told)
    sent = asked.tasks[-1]["instructions"]
    assert "Is it an original?" in sent and "Yes, signed" in sent and "Any marks?" not in sent
    assert "It was a gift" in sent and "1918" in sent and "A private story" not in sent
    assert answer["questions"] == ["Is there a signature?"]
    assert [(one["field"], one.get("replaces", False)) for one in answer["suggestions"]] == [
        ("detail:maker", True),
        ("description:guest", False),
        ("description:owner", True),
        ("worth:from", False),
    ]
    assert await _ok(home.admin, get) == before, "nothing is saved"
    for wrong in (
        {"said": {"name": "x"}},
        {"said": {"details": {"expected_life": "x"}}},
        {"said": {"details": "x"}},
        {"answers": ["x"]},
        {"answers": [{"question": "x"}]},
        {"answers": [{"question": "x", "answer": "y" * 501}]},
        {"answers": [{"question": "x", "answer": "y"}] * 13},
    ):
        refused = await _call(home.admin, {**told, "said": {}, "answers": [], **wrong})
        assert refused["error"]["code"] == "invalid_asset", wrong
    plain = await _add_plain(home)
    asked.answer = {}
    answer = await _ok(home.admin, {**told, "asset_id": plain})
    assert answer == {"suggestions": [], "questions": []}, "an answer is enough to go by"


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
