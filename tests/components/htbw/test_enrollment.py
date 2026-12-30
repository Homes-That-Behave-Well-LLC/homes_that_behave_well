"""WP-22 (#163, DL-263): Voice Enrollment, from the first button to the App.

The real panel connection, consent record and Voice Evidence manager are used; the App is
synthetic. The recordings are silence, never anyone's voice.
"""

from __future__ import annotations

import asyncio
import base64
from http import HTTPStatus
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw.const import DOMAIN
from custom_components.htbw.voice_enrollment import (
    MAX_RECORDING_BYTES,
    MIN_RECORDING_BYTES,
    RECORDING_COUNT,
)
from custom_components.htbw.voice_enrollment_view import ENROLLMENT_URL
from custom_components.htbw.websocket import COMMAND_CARETAKER_ASSIGN

from .test_contract_d import DELETE_URL, FakeApp
from .test_person_care import DAD, _family_household, _member, _setup_update
from .test_person_care import app as app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household, _voice, _ws
from .test_voice_identity import URL, _branch, _status

ENROLL_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments"
PCM = bytes(MIN_RECORDING_BYTES)
TEN = [base64.b64encode(PCM).decode()] * RECORDING_COUNT


class EnrollingApp(FakeApp):
    """The App with Contract B: ``answer`` is what it says; it creates only on "created"."""

    def __init__(self, branch: Path) -> None:
        super().__init__(people=[], branch=branch)
        self.answer: Any = "created"
        self.received: list[dict[str, Any]] = []
        self.capabilities = ["enrollment"]
        self.retain = False
        self.started = asyncio.Event()
        self.release: asyncio.Event | None = None

    async def status(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        if not self.reachable:
            raise ConnectionError("synthetic: App not running")
        payload = _status(
            optional_capabilities=self.capabilities,
            retention={"applied_retain_enrollment_recordings": self.retain},
            voiceprints=[
                {
                    "person_id": pid,
                    "voiceprint_exists": True,
                    "voiceprint_state": "current",
                    "retained_recordings": False,
                }
                for pid in self.people
            ],
        )
        return AiohttpClientMockResponse(method, url, json=payload)

    async def enroll(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.received.append(data)
        self.started.set()
        if self.release is not None:
            await self.release.wait()
        if isinstance(self.answer, Exception):
            raise self.answer
        if isinstance(self.answer, int):
            return AiohttpClientMockResponse(method, url, status=self.answer, json={})
        if isinstance(self.answer, (dict, str)) and self.answer != "created":
            if self.answer == "not json":
                return AiohttpClientMockResponse(method, url, text="<html>")
            return AiohttpClientMockResponse(method, url, json=self.answer)
        self.people.append(data["person_id"])
        return AiohttpClientMockResponse(
            method,
            url,
            json={"person_id": data["person_id"], "outcome": "created", "reason_code": None},
        )


@pytest.fixture
def voice_app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> EnrollingApp:
    fake = EnrollingApp(_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    aioclient_mock.post(ENROLL_URL, side_effect=fake.enroll)
    return fake


async def _post(client: Any, person_id: Any = SELF, recordings: Any = TEN) -> tuple[int, Any]:
    response = await client.post(
        ENROLLMENT_URL, json={"person_id": person_id, "recordings": recordings}
    )
    return response.status, await response.json()


async def test_going_through_enrollment_gives_consent_and_creates_one_voiceprint(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws, http = await hass_ws_client(hass), await hass_client()
    voice = await _voice(ws)
    assert voice["enrollment"] == {"available": True, "allowed": True, "blocker": None}
    assert voice["consent"]["state"] == "not_given"

    # Recordings sent without the consent the first screen records go nowhere.
    assert await _post(http) == (HTTPStatus.CONFLICT, {"code": "consent_not_granted"})
    assert voice_app.received == []

    assert (await _consent(ws, "grant"))["success"]
    status, body = await _post(http)
    assert status == HTTPStatus.OK, body
    # Contract B: the Person and the ten recordings, and nothing else.
    (sent,) = voice_app.received
    assert sent == {"person_id": SELF, "recordings": TEN}
    voice = body["person"]["voice_identity"]
    assert voice["enrollment"]["blocker"] == "voiceprint_exists"
    assert voice["consent"]["state"] == "granted"
    # Never a second Voiceprint (I1).
    assert await _post(http) == (HTTPStatus.CONFLICT, {"code": "voiceprint_exists"})
    assert len(voice_app.received) == 1

    # Delete: the voiceprint is deleted, consent ends, and enrolling can start again.
    deleted = (await _consent(ws, "withdraw"))["result"]["voice_identity"]
    assert voice_app.people == []
    assert deleted["consent"]["state"] == "withdrawn"
    assert deleted["consent"]["deletion"]["status"] == "deleted"
    assert deleted["enrollment"] == {"available": True, "allowed": True, "blocker": None}


async def test_only_the_person_enrolls_an_administrator_is_refused(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-187 clause 3: an administrator is never another Person's proxy."""
    await _household(hass, tmp_path, hass_admin_user)
    assert "enrollment" not in await _voice(await hass_ws_client(hass), OTHER)
    status, body = await _post(await hass_client(), OTHER)
    assert (status, body["code"]) == (HTTPStatus.CONFLICT, "proxy_not_established")
    assert voice_app.received == []


async def test_a_caretaker_enrolls_the_person_who_cannot_enroll_alone(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-245: the caretaker works each step; the minor's own page doesn't start it."""
    fake = EnrollingApp(_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(ENROLL_URL, side_effect=fake.enroll)
    await _family_household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    dad_user, dad = await _member(hass, hass_ws_client, DAD)
    await _setup_update(admin, SELF, minor=True)
    await _setup_update(admin, DAD, household_role="household")
    await _ws(admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": SELF, "caretaker_id": DAD})
    assert (await _voice(admin))["enrollment"] == {
        "available": False,
        "allowed": False,
        "blocker": "caretaker_required",
    }
    assert (await _post(await hass_client()))[1] == {"code": "caretaker_required"}

    assert (await _voice(dad))["enrollment"]["available"] is True
    assert (await _consent(dad, "grant"))["success"]
    token = await hass.auth.async_create_refresh_token(dad_user, "https://synthetic.invalid")
    http = await hass_client(hass.auth.async_create_access_token(token))
    status, body = await _post(http)
    assert status == HTTPStatus.OK, body
    assert fake.people == [SELF]


@pytest.mark.parametrize(
    ("person_id", "recordings", "status"),
    [
        (SELF, TEN[:9], HTTPStatus.CONFLICT),
        (SELF, [*TEN, TEN[0]], HTTPStatus.CONFLICT),
        (SELF, [*TEN[:9], base64.b64encode(PCM[:-2]).decode()], HTTPStatus.CONFLICT),
        (SELF, [*TEN[:9], base64.b64encode(PCM + b"\0").decode()], HTTPStatus.CONFLICT),
        (
            SELF,
            [*TEN[:9], base64.b64encode(bytes(MAX_RECORDING_BYTES + 2)).decode()],
            HTTPStatus.CONFLICT,
        ),
        (SELF, [*TEN[:9], "not base64!"], HTTPStatus.BAD_REQUEST),
        (SELF, [*TEN[:9], 7], HTTPStatus.BAD_REQUEST),
        (SELF, "ten", HTTPStatus.BAD_REQUEST),
        (None, TEN, HTTPStatus.BAD_REQUEST),
    ],
)
async def test_anything_but_ten_usable_recordings_is_refused(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
    person_id: Any,
    recordings: Any,
    status: HTTPStatus,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    await _consent(await hass_ws_client(hass), "grant")
    http = await hass_client()
    assert await _post(http, person_id, recordings) == (status, {"code": "invalid_recordings"})
    assert voice_app.received == []


async def test_a_malformed_request_and_an_unloaded_household_are_refused(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_client: ClientSessionGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _household(hass, tmp_path, hass_admin_user)
    http = await hass_client()
    for data in ("not json", "[]"):
        response = await http.post(ENROLLMENT_URL, data=data)
        assert response.status == HTTPStatus.BAD_REQUEST
    anonymous = await (await hass_client_no_auth()).post(ENROLLMENT_URL, json={})
    assert anonymous.status == HTTPStatus.UNAUTHORIZED
    assert await hass.config_entries.async_remove(entry.entry_id)
    assert hass.config_entries.async_entries(DOMAIN) == []
    assert await _post(http) == (HTTPStatus.CONFLICT, {"code": "not_loaded"})


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (
            {"person_id": SELF, "outcome": "enrollment_failed", "reason_code": "unsupported_audio"},
            "unsupported_audio",
        ),
        ({"person_id": SELF, "outcome": "enrollment_failed", "reason_code": None}, "unknown"),
        ({"person_id": OTHER, "outcome": "created", "reason_code": None}, "malformed_response"),
        ("not json", "malformed_response"),
        (500, "http_500"),
        (TimeoutError(), "timeout"),
        (ConnectionError(), "connection_failed"),
    ],
)
async def test_a_failure_is_named_and_never_shown_as_enrolled(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
    answer: Any,
    reason: str,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws = await hass_ws_client(hass)
    await _consent(ws, "grant")
    voice_app.answer = answer
    http = await hass_client()
    assert await _post(http) == (HTTPStatus.CONFLICT, {"code": f"enrollment_failed_{reason}"})
    assert (await _voice(ws))["enrollment"]["available"] is True
    # Trying again works once the App does.
    voice_app.answer = "created"
    assert (await _post(http))[0] == HTTPStatus.OK


async def test_a_lost_answer_is_settled_by_what_the_app_reports(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    await _consent(await hass_ws_client(hass), "grant")
    http = await hass_client()
    voice_app.release = asyncio.Event()
    voice_app.answer = TimeoutError()
    posting = hass.async_create_task(_post(http))
    await voice_app.started.wait()
    voice_app.people.append(SELF)
    voice_app.release.set()
    status, body = await posting
    assert status == HTTPStatus.OK
    assert body["person"]["voice_identity"]["enrollment"]["blocker"] == "voiceprint_exists"


async def test_withdrawing_while_the_app_is_working_leaves_no_voiceprint(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """The deletion waits for the App to finish creating, then deletes what it created."""
    await _household(hass, tmp_path, hass_admin_user)
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    voice_app.release = asyncio.Event()
    posting = hass.async_create_task(_post(http))
    await voice_app.started.wait()
    withdrawing = hass.async_create_task(_consent(ws, "withdraw"))
    await asyncio.sleep(0.05)
    assert voice_app.deletes == []
    voice_app.release.set()
    await posting
    assert (await withdrawing)["result"]["voice_identity"]["consent"]["state"] == "withdrawn"
    assert voice_app.deletes == [SELF]
    assert voice_app.people == []


@pytest.mark.parametrize(
    ("capabilities", "retain", "blocker"),
    [([], False, "app_update_needed"), (["enrollment"], True, "retention_pending")],
)
async def test_the_app_must_support_enrollment_and_the_recordings_choice(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
    capabilities: list[str],
    retain: bool,
    blocker: str,
) -> None:
    """Consent says what happens to the recordings, so the App must already do that."""
    voice_app.capabilities, voice_app.retain = capabilities, retain
    await _household(hass, tmp_path, hass_admin_user)
    ws = await hass_ws_client(hass)
    assert (await _voice(ws))["enrollment"] == {
        "available": False,
        "allowed": True,
        "blocker": blocker,
    }
    await _consent(ws, "grant")
    assert await _post(await hass_client()) == (HTTPStatus.CONFLICT, {"code": blocker})
    assert voice_app.received == []


async def test_without_an_app_nothing_can_start(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user, provisioned=False)
    ws = await hass_ws_client(hass)
    assert (await _voice(ws))["enrollment"]["blocker"] == "app_not_installed"
    await _consent(ws, "grant")
    assert (await _post(await hass_client()))[1] == {"code": "app_not_installed"}
