"""WP-22, WP-91 (#163, #164; DL-269, DL-297): learning from everyday voice requests.

The App is synthetic and the sound is generated, never anyone's voice.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import voice_learning
from custom_components.htbw.consent import find, learning_on, records
from custom_components.htbw.const import DOMAIN, STORE_TRUST
from custom_components.htbw.voice_comparison import VoiceComparison
from custom_components.htbw.voice_learning import learn_from
from custom_components.htbw.websocket import COMMAND_VOICE_LEARNING

from .test_enrollment import EnrollingApp
from .test_enrollment import voice_app as voice_app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household, _voice, _ws

URL = "http://local-htbw-voice-evidence:8099/v1/voiceprints/learn"
HEARD = VoiceComparison((), request_id="synthetic-request")


@pytest.fixture
def learned(voice_app: EnrollingApp, aioclient_mock: AiohttpClientMocker) -> list[Any]:
    """What the App was asked to learn."""
    voice_app.capabilities = ["enrollment", "comparison", "continued_learning"]
    voice_app.people.append(SELF)
    asked: list[Any] = []

    async def _learn(method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        asked.append(data)
        return AiohttpClientMockResponse(method, url, json={"outcome": "learned"})

    aioclient_mock.post(URL, side_effect=_learn)
    return asked


@pytest.fixture
async def ws(
    hass: HomeAssistant,
    learned: list[Any],
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> Any:
    """The signed-in Person, enrolled and with consent standing."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    assert (await _consent(client, "grant"))["success"]
    return client


def _entry(hass: HomeAssistant) -> Any:
    return hass.config_entries.async_entries(DOMAIN)[0]


def _trust(hass: HomeAssistant) -> Any:
    return _entry(hass).runtime_data.stores.stores[STORE_TRUST].document["content"]


async def _choose(ws: Any, on: bool, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_VOICE_LEARNING, "person_id": who, "on": on})


async def _ask(hass: HomeAssistant, voice: VoiceComparison = HEARD) -> None:
    learn_from(hass, _entry(hass), SELF, voice)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_nothing_is_learned_until_the_person_turns_it_on(
    hass: HomeAssistant, ws: Any, learned: list[Any]
) -> None:
    assert (await _voice(ws))["learning"] == {"on": False, "can_change": True}
    await _ask(hass)
    assert learned == []

    answer = await _choose(ws, True)
    assert answer["result"]["voice_identity"]["learning"] == {"on": True, "can_change": True}
    await _ask(hass)
    assert learned == [{"person_id": SELF, "request_id": "synthetic-request"}], "and no sound"
    await _ask(hass, VoiceComparison(()))
    assert len(learned) == 1, "a request the App didn't answer"

    assert (await _choose(ws, False))["success"]
    assert (await _choose(ws, False))["success"]
    await _ask(hass)
    assert len(learned) == 1
    record = find(_trust(hass), SELF)
    assert record is not None
    assert [e["event"] for e in record.learning] == ["learning_on", "learning_off"]


async def test_it_ends_with_the_consent(hass: HomeAssistant, ws: Any, learned: list[Any]) -> None:
    """A new enrollment starts with it off."""
    assert (await _choose(ws, True))["success"]
    assert learning_on(find(_trust(hass), SELF))
    assert (await _consent(ws, "withdraw"))["success"]
    await _ask(hass)
    assert learned == []
    record = find(_trust(hass), SELF)
    assert not learning_on(record)
    assert record is not None
    assert record.learning == ()
    assert (await _choose(ws, True))["error"]["code"] == "learning_unavailable"
    assert not (await _choose(ws, False))["success"], "there is no consent to change"


async def test_only_for_oneself(ws: Any) -> None:
    """An administrator isn't somebody's caretaker."""
    assert not (await _choose(ws, True, OTHER))["success"]
    assert not (await _choose(ws, False, OTHER))["success"]


async def test_who_needs_a_caretaker_can_only_turn_it_off(ws: Any) -> None:
    assert (await _choose(ws, True))["success"]
    with patch("custom_components.htbw.voice_enrollment.self_consent_blocked", return_value=True):
        assert (await _voice(ws))["learning"] == {"on": True, "can_change": True}
        assert (await _choose(ws, False))["success"]
        assert (await _voice(ws))["learning"] == {"on": False, "can_change": False}
        assert (await _choose(ws, True))["error"]["code"] == "caretaker_required"


async def test_not_while_somebody_enrolls_or_a_restore_waits(
    hass: HomeAssistant, ws: Any, learned: list[Any], voice_app: EnrollingApp
) -> None:
    assert (await _choose(ws, True))["success"]
    evidence = _entry(hass).runtime_data.voice_evidence
    async with evidence.enrollment_lock:
        await _ask(hass)
    with patch.object(voice_learning, "confirmation_needed", return_value=True):
        await _ask(hass)
    # Turned off between the request and its turn.
    with patch.object(voice_learning, "_wanted", side_effect=[evidence, evidence, None]):
        await _ask(hass)
    voice_app.capabilities.remove("continued_learning")
    await evidence.async_refresh()
    await _ask(hass)
    assert learned == []
    assert (await _voice(ws))["learning"] is None, "an App that can't isn't offered"


def test_a_malformed_choice_is_refused(hass: HomeAssistant) -> None:
    raw = {
        "person_id": SELF,
        "purpose": "voice_enrollment",
        "state": "granted",
        "version": "a",
        "history": [{}],
        "deletion": None,
    }
    for learning in ("on", [{"event": "synthetic"}], [None]):
        content = {"consent": {"consent~a": {**copy.deepcopy(raw), "learning": learning}}}
        with pytest.raises(ValueError):
            records(content)
