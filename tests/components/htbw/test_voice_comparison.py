"""WP-91 (#164) and WP-23 (#247): Identity's side of Contract C.

Verifies BW-REQ-0720, BW-REQ-0721, BW-REQ-0722, BW-REQ-0723, BW-REQ-0724, BW-REQ-0728,
BW-REQ-0729, BW-REQ-0730, BW-REQ-0731, BW-REQ-0912, BW-REQ-1753.

The App is synthetic and the
sound is generated, never anyone's voice.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from datetime import UTC, datetime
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
from custom_components.htbw.identity_fusion import Condition
from custom_components.htbw.voice_comparison import VoiceComparison, async_compare_voice

from .test_enrollment import EnrollingApp
from .test_enrollment import voice_app as voice_app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household

URL = "http://local-htbw-voice-evidence:8099/v1/comparisons"
HEARD = datetime(2030, 1, 1, 12, tzinfo=UTC)
SOUND = b"\x01\x00" * 1600


class Comparing:
    """The App's comparison route. ``change`` edits the usual answer or replaces it."""

    def __init__(self, app: EnrollingApp) -> None:
        self.app = app
        self.asked: list[dict[str, Any]] = []
        self.levels = {SELF: "high", OTHER: "low"}
        self.change: Callable[[dict[str, Any]], Any] = lambda usual: usual
        self.compatibility_id: str | None = None

    async def compare(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.asked.append(data)
        matches = [{"person_id": p, "match_level": m} for p, m in self.levels.items()]
        answer = self.change(
            {
                "request_id": data["request_id"],
                "compatibility_id": self.compatibility_id,
                "results": [{"matches": matches}],
            }
        )
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            return AiohttpClientMockResponse(method, url, status=answer, json={})
        return AiohttpClientMockResponse(method, url, json=answer)


@pytest.fixture
def comparing(voice_app: EnrollingApp, aioclient_mock: AiohttpClientMocker) -> Comparing:
    voice_app.capabilities = ["enrollment", "comparison"]
    voice_app.people += [SELF, OTHER]
    fake = Comparing(voice_app)
    aioclient_mock.post(URL, side_effect=fake.compare)
    return fake


@pytest.fixture
async def ws(
    hass: HomeAssistant,
    comparing: Comparing,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> Any:
    """Both are enrolled; only the signed-in Person's consent stands."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    assert (await _consent(client, "grant"))["success"]
    comparing.compatibility_id = _evidence(hass).status.compatibility_id
    return client


def _entry(hass: HomeAssistant) -> Any:
    return next(
        e for e in hass.config_entries.async_entries(DOMAIN) if e.runtime_data.voice_evidence
    )


def _evidence(hass: HomeAssistant) -> Any:
    return _entry(hass).runtime_data.voice_evidence


async def _compare(hass: HomeAssistant) -> VoiceComparison:
    return await async_compare_voice(_entry(hass), SOUND, HEARD)


def _unavailable(found: VoiceComparison) -> bool:
    ((seen,),) = found.speech
    return seen.condition is Condition.UNAVAILABLE and seen.person_id is None


async def test_every_level_is_kept_as_reported(
    hass: HomeAssistant, ws: Any, comparing: Comparing
) -> None:
    found = await _compare(hass)
    assert found.reason is None
    (speech,) = found.speech
    by_person = {seen.person_id: seen for seen in speech}
    assert by_person.keys() == {SELF, OTHER}
    mine = by_person[SELF]
    assert (mine.match, mine.condition, mine.observed_at) == ("high", Condition.OBSERVED, HEARD)
    # Without standing consent nothing about the match is passed on.
    assert by_person[OTHER].condition is Condition.CONSENT_ABSENT
    assert by_person[OTHER].match is None


async def test_the_app_is_told_nothing_but_the_sound_and_when(
    hass: HomeAssistant, ws: Any, comparing: Comparing
) -> None:
    await _compare(hass)
    await _compare(hass)
    first, second = comparing.asked
    assert first.keys() == {"request_id", "observed_at", "language", "voice_sample"}
    assert first["language"] == hass.config.language
    assert base64.b64decode(first["voice_sample"]) == SOUND
    assert first["observed_at"] == HEARD.isoformat()
    assert first["request_id"] != second["request_id"]


async def test_each_stretch_of_speech_stays_separate(
    hass: HomeAssistant, ws: Any, comparing: Comparing
) -> None:
    def two(usual: dict[str, Any]) -> dict[str, Any]:
        return usual | {
            "results": [
                usual["results"][0],
                {**usual["results"][0], "observation_quality": "degraded"},
            ]
        }

    comparing.change = two
    found = await _compare(hass)
    assert [[seen.degraded for seen in s if seen.match] for s in found.speech] == [[False], [True]]
    assert {seen.correlation for s in found.speech for seen in s} == {"voice"}


@pytest.mark.parametrize(
    "change",
    [
        lambda u: u | {"request_id": "another"},
        lambda u: u | {"compatibility_id": "another-encoder"},
        lambda u: u | {"compatibility_id": None},
        lambda u: u | {"outcome": "unavailable"},
        lambda u: {"request_id": u["request_id"], "outcome": "guessed"},
        lambda u: {"request_id": u["request_id"]},
        lambda u: u | {"results": []},
        lambda u: u | {"results": {}},
        lambda u: u | {"results": ["high"]},
        lambda u: u | {"results": [{"matches": u["results"][0]["matches"][:1]}]},
        lambda u: u | {"results": [{"matches": u["results"][0]["matches"] * 2}]},
        lambda u: u | {"results": [{"matches": ["high"]}]},
        lambda u: u | {"results": [{**u["results"][0], "observation_quality": "fine"}]},
        lambda u: u | {"results": [u["results"][0], {"matches": []}]},
        lambda u: u | {"results": [{"matches": [{"person_id": SELF, "match_level": 0.9}]}]},
        lambda u: [u],
    ],
)
async def test_an_incomplete_or_foreign_answer_is_never_used_in_part(
    hass: HomeAssistant, ws: Any, comparing: Comparing, change: Any
) -> None:
    comparing.change = change
    found = await _compare(hass)
    assert _unavailable(found)
    assert found.reason == "malformed_response"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda u: {"request_id": u["request_id"], "outcome": "incompatible"}, "incompatible"),
        (lambda u: 503, "http_503"),
        (lambda u: TimeoutError(), "timeout"),
        (lambda u: ConnectionError(), "connection_failed"),
    ],
)
async def test_an_app_that_cannot_answer_is_unavailable(
    hass: HomeAssistant, ws: Any, comparing: Comparing, change: Any, reason: str
) -> None:
    comparing.change = change
    found = await _compare(hass)
    assert (_unavailable(found), found.reason) == (True, reason)


async def test_sound_without_a_usable_voice_is_not_a_fault(
    hass: HomeAssistant, ws: Any, comparing: Comparing
) -> None:
    comparing.change = lambda u: {
        "request_id": u["request_id"],
        "outcome": "no_usable_observation",
        "reason_code": "unsupported_sample",
    }
    ((seen,),) = (await _compare(hass)).speech
    assert seen.condition is Condition.NOT_OBSERVED


async def test_consent_withdrawn_while_the_app_works_is_respected(
    hass: HomeAssistant, ws: Any, comparing: Comparing, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custom_components.htbw import voice_comparison
    from custom_components.htbw.consent import ConsentState

    def withdraw(usual: dict[str, Any]) -> dict[str, Any]:
        monkeypatch.setattr(
            voice_comparison, "voice_identity_consent", lambda *_: ConsentState.WITHDRAWN
        )
        return usual

    comparing.change = withdraw
    (speech,) = (await _compare(hass)).speech
    assert {seen.condition for seen in speech} == {Condition.CONSENT_ABSENT}
    # And from then on nothing is sent at all.
    assert (await _compare(hass)).reason == "nobody_enrolled"
    assert len(comparing.asked) == 1


async def test_nothing_is_sent_when_nothing_could_come_of_it(
    hass: HomeAssistant, ws: Any, comparing: Comparing
) -> None:
    evidence = _evidence(hass)
    comparing.app.capabilities = ["enrollment"]
    await evidence.async_refresh()
    assert (await _compare(hass)).reason == "comparison_not_supported"
    comparing.app.people.clear()
    await evidence.async_refresh()
    assert (await _compare(hass)).reason == "nobody_enrolled"
    evidence.removal_in_progress = True
    assert (await _compare(hass)).reason == "not_available"
    evidence.removal_in_progress = False
    comparing.app.reachable = False
    await evidence.async_refresh()
    assert (await _compare(hass)).reason == "not_available"
    assert evidence.current_voiceprints() == frozenset()
    assert comparing.asked == []


async def test_without_the_app_connection_or_a_time_zone(
    hass: HomeAssistant, ws: Any, comparing: Comparing, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="time zone"):
        await async_compare_voice(_entry(hass), SOUND, HEARD.replace(tzinfo=None))
    monkeypatch.setattr(
        "custom_components.htbw.voice_evidence.VoiceEvidenceConnection.from_entry", lambda _: None
    )
    assert (await _compare(hass)).reason == "app_not_configured"
    assert comparing.asked == []
