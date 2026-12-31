"""WP-91 (#164; DL-270, DL-292): training a voiceprint, from the panel to the App.

Verifies BW-REQ-2490 and BW-REQ-2491. The App and the voice assistant are synthetic, and the
sound is generated, never anyone's voice.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import DOMAIN
from custom_components.htbw.websocket import (
    COMMAND_ACCURACY_AGREE,
    COMMAND_ACCURACY_CAPTURE,
    COMMAND_ACCURACY_DELETE,
    COMMAND_ACCURACY_KEEP,
    COMMAND_ACCURACY_RESET,
    COMMAND_ACCURACY_RESULTS,
)

from .test_enrollment import EnrollingApp
from .test_enrollment import voice_app as voice_app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household, _voice, _ws
from .test_voice_assistant_capture import SATELLITE, Assistant, _code, _sound
from .test_voice_assistant_capture import assistant as assistant  # noqa: PLC0414

URL = "http://local-htbw-voice-evidence:8099/v1/accuracy"
RESET_URL = "http://local-htbw-voice-evidence:8099/v1/voiceprints/reset"
LEVELS = {"level_before": "low", "level_now": "moderate"}
GROUP = {"distance": "near", "length": "short", "tested": 1, "compared": 1, "right": 1}


class Scoring:
    """The App's accuracy routes. ``answer`` replaces what one of them says."""

    def __init__(self) -> None:
        self.samples: list[dict[str, Any]] = []
        self.deleted: list[str] = []
        self.added = 0
        self.languages: list[str | None] = []
        self.answer: dict[str, Any] = {}

    def _say(self, name: str, method: str, url: Any, usual: Any) -> AiohttpClientMockResponse:
        found = self.answer.get(name, usual)
        if isinstance(found, Exception):
            raise found
        if isinstance(found, int):
            return AiohttpClientMockResponse(method, url, status=found, json={})
        if isinstance(found, str):
            return AiohttpClientMockResponse(method, url, text=found)
        return AiohttpClientMockResponse(method, url, json=found)

    async def sample(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.samples.append(data)
        usual = {"person_id": data["person_id"], "outcome": "scored", "reason_code": None, **LEVELS}
        return self._say("sample", method, url, usual)

    async def results(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.languages.append(url.query.get("language"))
        read = [
            {"command": s["command"], "distance": s["distance"], **LEVELS, "score": 0.7}
            for s in self.samples
        ]
        people = [
            {"person_id": OTHER, "read": [{"command": 7, "distance": "far"}], "groups": []},
            {
                "person_id": SELF,
                "read": read,
                "groups": [{**GROUP, "score": 0.7}],
                "added": self.added,
            },
        ]
        usual = {"outcome": "reported", "reason_code": None, "people": people}
        return self._say("results", method, url, usual)

    async def delete(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.deleted.append(data["person_id"])
        usual = {"person_id": data["person_id"], "outcome": "deleted", "reason_code": None}
        return self._say("delete", method, url, usual)

    async def keep(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.added = len(self.samples)
        usual = {"person_id": data["person_id"], "outcome": "kept", "reason_code": None}
        return self._say("keep", method, url, usual)

    async def reset(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.added = 0
        usual = {"person_id": data["person_id"], "outcome": "reset", "reason_code": None}
        return self._say("reset", method, url, usual)


@pytest.fixture
def scoring(voice_app: EnrollingApp, aioclient_mock: AiohttpClientMocker) -> Scoring:
    voice_app.capabilities = ["enrollment", "accuracy_test", "voiceprint_training"]
    voice_app.people.append(SELF)
    fake = Scoring()
    aioclient_mock.get(re.compile(rf"^{re.escape(URL)}\?"), side_effect=fake.results)
    aioclient_mock.post(f"{URL}/keep", side_effect=fake.keep)
    aioclient_mock.post(RESET_URL, side_effect=fake.reset)
    aioclient_mock.post(f"{URL}/samples", side_effect=fake.sample)
    aioclient_mock.post(f"{URL}/delete", side_effect=fake.delete)
    return fake


@pytest.fixture
async def ws(
    hass: HomeAssistant,
    scoring: Scoring,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> Any:
    """The signed-in Person, enrolled and with consent standing."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    assert (await _consent(client, "grant"))["success"]
    return client


async def _agree(ws: Any, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_ACCURACY_AGREE, "person_id": who})


async def _read(ws: Any, command: int = 0, who: str = SELF, **changes: Any) -> Any:
    message = {
        "type": COMMAND_ACCURACY_CAPTURE,
        "person_id": who,
        "command": command,
        "distance": "near",
        "assistant": SATELLITE,
        **changes,
    }
    return await _ws(ws, message)


async def _results(ws: Any, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_ACCURACY_RESULTS, "person_id": who})


async def _delete(ws: Any, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_ACCURACY_DELETE, "person_id": who})


async def _keep(ws: Any, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_ACCURACY_KEEP, "person_id": who})


async def _reset(ws: Any, who: str = SELF) -> Any:
    return await _ws(ws, {"type": COMMAND_ACCURACY_RESET, "person_id": who})


async def test_nothing_listens_until_the_person_agrees(
    ws: Any, scoring: Scoring, assistant: Assistant
) -> None:
    assert (await _voice(ws))["accuracy"] == {
        "available": True,
        "blocker": None,
        "assistants": [
            {"entity_id": SATELLITE, "name": "Kitchen assistant", "area": "Synthetic Kitchen"}
        ],
    }
    assert _code(await _read(ws)) == "accuracy_not_agreed"
    assert assistant.calls == []

    assert (await _agree(ws))["success"]
    assistant.heard = [_sound(1), None]
    answer = await _read(ws)
    assert answer["success"], answer
    # The page learns the two levels, and nothing of the sound, the words or the score.
    assert answer["result"] == LEVELS
    (call,) = assistant.calls
    assert call.data["question"] == "Read the command now."
    assert scoring.samples == [
        {
            "person_id": SELF,
            "command": 0,
            "distance": "near",
            "length": "short",
            "language": "en",
            "voice_sample": base64.b64encode(_sound(1)).decode(),
        }
    ]
    assert (await _read(ws, 19, distance="far"))["success"]
    assert (scoring.samples[1]["length"], scoring.samples[1]["distance"]) == ("longer", "far")


async def test_the_results_are_this_persons_counts_and_levels_and_nothing_else(
    ws: Any, scoring: Scoring
) -> None:
    await _agree(ws)
    await _read(ws, 3)
    assert (await _results(ws))["result"] == {
        "read": [{"command": 3, "distance": "near", **LEVELS}],
        "groups": [GROUP],
        "added": 0,
    }
    assert set(scoring.languages) == {"en"}


async def test_nothing_is_added_until_the_person_keeps_it_and_it_can_be_taken_out(
    ws: Any, scoring: Scoring
) -> None:
    await _agree(ws)
    await _read(ws, 3)
    assert (await _results(ws))["result"]["added"] == 0
    assert (await _keep(ws))["result"]["added"] == 1
    assert (await _reset(ws))["result"]["added"] == 0
    scoring.answer["keep"] = {
        "person_id": SELF,
        "outcome": "not_changed",
        "reason_code": "nothing_to_keep",
    }
    assert _code(await _keep(ws)) == "accuracy_failed_nothing_to_keep"
    scoring.answer["reset"] = {"person_id": OTHER, "outcome": "reset"}
    assert _code(await _reset(ws)) == "accuracy_failed_malformed_response"


async def test_deleting_the_results_ends_the_agreement(
    ws: Any, scoring: Scoring, voice_app: EnrollingApp
) -> None:
    await _agree(ws)
    assert (await _delete(ws))["success"]
    assert scoring.deleted == [SELF]
    assert voice_app.people == [SELF], "the voiceprint stays"
    assert _code(await _read(ws)) == "accuracy_not_agreed"


async def test_no_one_else_can_run_it_or_see_it(
    ws: Any, voice_app: EnrollingApp, assistant: Assistant
) -> None:
    """An administrator, but neither this Person nor their caretaker."""
    voice_app.people.append(OTHER)
    for step in (_agree, _results, _delete, _keep, _reset):
        assert (await step(ws, OTHER))["success"] is False
    assert (await _read(ws, who=OTHER))["success"] is False
    assert assistant.calls == []


async def test_only_what_the_test_has_can_be_asked_for(ws: Any, assistant: Assistant) -> None:
    await _agree(ws)
    for changes in ({"command": -1}, {"command": 20}, {"distance": "outside"}):
        assert _code(await _read(ws, **changes)) == "accuracy_invalid_command"
    assert _code(await _read(ws, assistant="light.synthetic")) == "assistant_unavailable"
    assert assistant.calls == []


async def test_why_it_cannot_be_started(
    hass: HomeAssistant, ws: Any, voice_app: EnrollingApp, assistant: Assistant
) -> None:
    evidence = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.voice_evidence
    assistant.state("unavailable")
    offer = (await _voice(ws))["accuracy"]
    assert (offer["available"], offer["blocker"]) == (False, "no_assistant")
    assistant.state()

    # An App that scores commands but can't say how close they came is too old.
    voice_app.capabilities = ["enrollment", "accuracy_test"]
    assert _code(await _agree(ws)) == "app_update_needed"
    assert (await _voice(ws))["accuracy"]["blocker"] == "app_update_needed"

    voice_app.people.clear()
    assert _code(await _agree(ws)) == "accuracy_not_enrolled"
    assert (await _voice(ws))["accuracy"] is None

    voice_app.reachable = False
    assert _code(await _agree(ws)) == "app_unreachable"
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    entry.runtime_data.voice_evidence = None
    assert _code(await _agree(ws)) == "app_not_installed"
    entry.runtime_data.voice_evidence = evidence


async def test_consent_withdrawn_while_it_listens_sends_nothing(
    hass: HomeAssistant,
    ws: Any,
    scoring: Scoring,
    assistant: Assistant,
    hass_ws_client: WebSocketGenerator,
) -> None:
    second = await hass_ws_client(hass)
    await _agree(ws)

    async def _withdraw() -> None:
        assert (await _consent(second, "withdraw"))["success"]

    assistant.during = _withdraw
    assert _code(await _read(ws)) == "consent_not_granted"
    assert scoring.samples == []
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.runtime_data.accuracy_agreed == set()


async def test_results_deleted_while_it_listens_ends_that_command_too(
    hass: HomeAssistant,
    ws: Any,
    scoring: Scoring,
    assistant: Assistant,
    hass_ws_client: WebSocketGenerator,
) -> None:
    second = await hass_ws_client(hass)
    await _agree(ws)

    async def _stop() -> None:
        assert (await _delete(second))["success"]

    assistant.during = _stop
    assert _code(await _read(ws)) == "accuracy_not_agreed"
    assert scoring.samples == []


async def test_a_command_that_was_not_heard_is_not_sent(
    ws: Any, scoring: Scoring, assistant: Assistant
) -> None:
    await _agree(ws)
    assistant.heard = [None]
    assert _code(await _read(ws)) == "assistant_not_heard"
    assistant.heard = [_sound(0.3), None]
    assert _code(await _read(ws)) == "assistant_cut_short"
    assert scoring.samples == []


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (500, "accuracy_failed_http_500"),
        (TimeoutError(), "accuracy_failed_timeout"),
        (ConnectionError(), "accuracy_failed_connection_failed"),
        ("<html>", "accuracy_failed_malformed_response"),
        ([], "accuracy_failed_malformed_response"),
        ({"person_id": OTHER, "outcome": "scored"}, "accuracy_failed_malformed_response"),
        ({"person_id": SELF, "outcome": "scored"}, "accuracy_failed_malformed_response"),
        (
            {"person_id": SELF, "outcome": "scored", **LEVELS, "level_now": 0.7},
            "accuracy_failed_malformed_response",
        ),
        ({"person_id": SELF, "outcome": "unavailable"}, "accuracy_failed_unknown"),
        (
            {"person_id": SELF, "outcome": "x", "reason_code": "unsupported_audio"},
            "accuracy_failed_unsupported_audio",
        ),
    ],
)
async def test_only_an_explicit_answer_counts_as_scored(
    ws: Any, scoring: Scoring, answer: Any, code: str
) -> None:
    await _agree(ws)
    scoring.answer["sample"] = answer
    assert _code(await _read(ws)) == code


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (500, "accuracy_failed_http_500"),
        ({"outcome": "unavailable", "reason_code": "starting"}, "accuracy_failed_starting"),
        ({"outcome": "reported", "people": []}, "accuracy_failed_malformed_response"),
        ({"outcome": "reported"}, "accuracy_failed_malformed_response"),
        (
            {"outcome": "reported", "people": [{"person_id": SELF, "read": [], "groups": [{}]}]},
            "accuracy_failed_malformed_response",
        ),
    ],
)
async def test_results_that_cannot_be_read_are_never_shown_as_none(
    ws: Any, scoring: Scoring, answer: Any, code: str
) -> None:
    scoring.answer["results"] = answer
    assert _code(await _results(ws)) == code
    assert _code(await _agree(ws)) == code
    assert _code(await _read(ws)) == "accuracy_not_agreed"


async def test_without_the_household_or_the_app_connection(
    hass: HomeAssistant, ws: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custom_components.htbw import voice_evidence, websocket

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    with monkeypatch.context() as patched:
        patched.setattr(
            voice_evidence.VoiceEvidenceConnection, "from_entry", classmethod(lambda *_: None)
        )
        manager = entry.runtime_data.voice_evidence
        assert await manager.async_accuracy("accuracy", None) == (None, "app_not_configured")
    monkeypatch.setattr(websocket, "household_entry", lambda _hass: None)
    assert _code(await _agree(ws)) == "not_loaded"
