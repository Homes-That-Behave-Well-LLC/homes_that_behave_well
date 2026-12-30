"""WP-22 (#163, DL-263): Voice Enrollment, from the first button to the App.

The real panel connection, consent record and Voice Evidence manager are used; the App is
synthetic. The recordings are silence, never anyone's voice.
"""

from __future__ import annotations

import asyncio
import base64
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockUser, async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw import person_lifecycle
from custom_components.htbw.consent import ConsentError, microphone_name
from custom_components.htbw.consent import captured as consent_captured
from custom_components.htbw.const import DOMAIN, VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS
from custom_components.htbw.voice_enrollment import (
    MAX_RECORDING_BYTES,
    MIN_RECORDING_BYTES,
    RECORDING_COUNT,
)
from custom_components.htbw.voice_enrollment_view import ENROLLMENT_URL
from custom_components.htbw.voice_evidence import (
    MalformedStatusError,
    VoiceEvidenceManager,
    parse_status,
)
from custom_components.htbw.websocket import COMMAND_CARETAKER_ASSIGN, COMMAND_CARETAKER_REVOKE

from .test_contract_d import DELETE_URL, FakeApp
from .test_person_care import DAD, _family_household, _member, _setup_update
from .test_person_care import app as app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household, _voice, _ws
from .test_voice_identity import URL, _branch, _entry, _status

ENROLL_URL = "http://local-htbw-voice-evidence:8099/v1/enrollments"
PCM = bytes(MIN_RECORDING_BYTES)
EXPIRES = "2027-01-28T10:00:00+00:00"
TEN = [base64.b64encode(PCM).decode()] * RECORDING_COUNT


class EnrollingApp(FakeApp):
    """The App with Contract B: ``answer`` is what it says; it creates only on "created"."""

    def __init__(self, branch: Path) -> None:
        super().__init__(people=[], branch=branch)
        self.answer: Any = "created"
        self.received: list[dict[str, Any]] = []
        self.capabilities = ["enrollment"]
        self.retain = False
        self.saved: dict[str, list[str]] = {}
        self.save_answer: Any = None
        self.unfinished: Any = None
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
            unfinished_enrollments=self.unfinished
            if self.unfinished is not None
            else [
                {
                    "person_id": pid,
                    "saved_recordings": len(phrases),
                    "expires_at": EXPIRES,
                }
                for pid, phrases in self.saved.items()
            ],
        )
        return AiohttpClientMockResponse(method, url, json=payload)

    async def save(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.received.append(data)
        if self.save_answer is not None:
            return AiohttpClientMockResponse(method, url, json=self.save_answer)
        phrases = self.saved.setdefault(data["person_id"], [])
        phrases[data["index"] : data["index"] + 1] = [data["recording"]]
        answer = {"person_id": data["person_id"], "outcome": "saved", "reason_code": None}
        return AiohttpClientMockResponse(method, url, json=answer)

    async def delete(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        self.saved.pop(data.get("person_id"), None)
        return await super().delete(method, url, data)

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
        self.saved.pop(data["person_id"], None)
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
    aioclient_mock.post(f"{ENROLL_URL}/recordings", side_effect=fake.save)
    return fake


@pytest.fixture
def keeping(voice_app: EnrollingApp) -> EnrollingApp:
    """An App that saves phrases, for a household that keeps its recordings (DL-264)."""
    voice_app.capabilities = ["enrollment", "enrollment_resume"]
    voice_app.retain = True
    return voice_app


async def _send(client: Any, **body: Any) -> tuple[int, Any]:
    response = await client.post(ENROLLMENT_URL, json={"person_id": SELF, **body})
    return response.status, await response.json()


async def _phrase(client: Any, index: Any, recording: Any = TEN[0]) -> tuple[int, Any]:
    return await _send(client, index=index, recording=recording)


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
    # DL-144, DL-264: who was signed in, even where the browser names no microphone.
    (captured,) = body["person"]["voice_identity"]["captured"]
    assert captured == {
        "channel": "browser",
        "microphone": None,
        "by_caretaker": True,
        "caretaker": "synthetic_dad",
        "phrases": 10,
    }
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    phrases = consent_captured(person_lifecycle.read_consent(entry, SELF)[1])
    assert [p["index"] for p in phrases] == list(range(10))
    assert {(p["actor"], p["acting"], p["caretaker"]) for p in phrases} == {
        (dad_user.id, "caretaker", DAD)
    }
    # A browser can't say which Room it is in: unknown, never guessed.
    assert {(p["device_id"], p["area_id"]) for p in phrases} == {(None, None)}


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


async def test_an_enrollment_is_finished_later(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-264: each phrase is saved with the App, which says how far it got."""
    await _household(hass, tmp_path, hass_admin_user, retain="retain")
    ws, http = await hass_ws_client(hass), await hass_client()
    nothing = {"resumable": True, "saved": 0, "expires_at": None}
    assert (await _voice(ws))["progress"] == nothing
    refused = {"code": "consent_not_granted"}
    assert await _phrase(http, 0) == (HTTPStatus.CONFLICT, refused)
    await _consent(ws, "grant")
    assert keeping.received == []

    for index in range(4):
        status, body = await _phrase(http, index)
        assert status == HTTPStatus.OK, body
    assert keeping.received[0] == {"person_id": SELF, "index": 0, "recording": TEN[0]}
    voice = body["person"]["voice_identity"]
    assert voice["progress"] == {"resumable": True, "saved": 4, "expires_at": EXPIRES}
    assert voice["enrollment"]["available"] and voice["consent"]["state"] == "granted"
    # Four can't be finished, and the App isn't asked to.
    unusable = (HTTPStatus.CONFLICT, {"code": "invalid_recordings"})
    assert await _send(http, saved=True) == unusable
    for index in range(4, 10):
        await _phrase(http, index)
    status, body = await _send(http, saved=True)
    assert status == HTTPStatus.OK, body
    assert keeping.received[-1] == {"person_id": SELF, "saved": True}
    voice = body["person"]["voice_identity"]
    assert voice["progress"] == nothing and voice["enrollment"]["blocker"] == "voiceprint_exists"
    assert (await _phrase(http, 0))[1] == {"code": "voiceprint_exists"}


async def test_canceling_deletes_what_was_saved_and_revokes_the_consent(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user, retain="retain")
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    await _phrase(http, 0)
    voice = (await _consent(ws, "withdraw"))["result"]["voice_identity"]
    assert keeping.deletes == [SELF] and keeping.saved == {}
    assert voice["consent"]["state"] == "withdrawn"
    assert voice["consent"]["deletion"]["status"] == "deleted"
    assert voice["progress"]["saved"] == 0

    # Phrases the App still reports are never shown as deleted.
    await _consent(ws, "grant")
    keeping.unfinished = [{"person_id": SELF, "saved_recordings": 1, "expires_at": EXPIRES}]
    voice = (await _consent(ws, "withdraw"))["result"]["voice_identity"]
    assert voice["consent"]["deletion"]["status"] == "failed"


@pytest.mark.parametrize(
    ("choice", "capabilities"),
    [("delete", ["enrollment", "enrollment_resume"]), ("retain", ["enrollment"])],
)
async def test_one_sitting_unless_recordings_are_kept_and_the_app_can_save(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
    choice: str,
    capabilities: list[str],
) -> None:
    """DL-264: a household that keeps nothing never has a phrase saved."""
    voice_app.capabilities, voice_app.retain = capabilities, choice == "retain"
    await _household(hass, tmp_path, hass_admin_user, retain=choice)
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    assert (await _voice(ws))["progress"]["resumable"] is False
    code = {"code": "enrollment_failed_recordings_not_kept"}
    assert await _phrase(http, 0) == (HTTPStatus.CONFLICT, code)
    assert voice_app.received == []
    assert (await _post(http))[0] == HTTPStatus.OK


async def test_a_phrase_that_is_not_saved_is_named(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user, retain="retain")
    await _consent(await hass_ws_client(hass), "grant")
    http = await hass_client()
    invalid = {"code": "invalid_recordings"}
    for index, recording in ((-1, TEN[0]), (10, TEN[0]), (0, base64.b64encode(b"ab").decode())):
        assert await _phrase(http, index, recording) == (HTTPStatus.CONFLICT, invalid)
    for index, recording in (("0", TEN[0]), (True, TEN[0]), (0, 7), (0, "not base64!")):
        assert await _phrase(http, index, recording) == (HTTPStatus.BAD_REQUEST, invalid)
    assert await _send(http, saved=False) == (HTTPStatus.BAD_REQUEST, invalid)
    assert keeping.received == []
    keeping.save_answer = {
        "person_id": SELF,
        "outcome": "enrollment_failed",
        "reason_code": "storage_error",
    }
    code = {"code": "enrollment_failed_storage_error"}
    assert await _phrase(http, 0) == (HTTPStatus.CONFLICT, code)


async def test_a_minor_stays_enrolled_when_their_caretaker_steps_down(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-264: the caretaker's consent and the Voiceprint stay; enrolling again needs one."""
    await _family_household(hass, tmp_path, hass_admin_user)
    keeping.retain = False
    admin = await hass_ws_client(hass)
    dad_user, dad = await _member(hass, hass_ws_client, DAD)
    await _setup_update(admin, SELF, minor=True)
    await _setup_update(admin, DAD, household_role="household")
    assigned = await _ws(
        admin, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": SELF, "caretaker_id": DAD}
    )
    (caretaker,) = assigned["result"]["care"]["caretakers"]
    await _consent(dad, "grant")
    token = await hass.auth.async_create_refresh_token(dad_user, "https://synthetic.invalid")
    http = await hass_client(hass.auth.async_create_access_token(token))
    assert (await _post(http))[0] == HTTPStatus.OK

    revoked = await _ws(
        dad,
        {
            "type": COMMAND_CARETAKER_REVOKE,
            "person_id": SELF,
            "relationship_id": caretaker["relationship_id"],
        },
    )
    assert revoked["success"], revoked
    assert keeping.people == [SELF] and keeping.deletes == []
    voice = await _voice(admin)
    assert voice["consent"]["state"] == "granted"
    assert voice["consent"]["decided_by"]["caretaker"] == DAD
    assert voice["enrolled"] is True

    # They may still delete it, and then can't enroll alone.
    voice = (await _consent(admin, "withdraw"))["result"]["voice_identity"]
    assert keeping.people == [] and voice["consent"]["state"] == "withdrawn"
    assert (await _consent(admin, "grant"))["error"]["code"] == "caretaker_required"
    assert voice["enrollment"] == {
        "available": False,
        "allowed": False,
        "blocker": "caretaker_required",
    }
    assert voice["enrolled"] is False


@pytest.mark.parametrize(
    "unfinished",
    [
        "none",
        ["none"],
        [{"person_id": "", "saved_recordings": 1, "expires_at": EXPIRES}],
        [{"person_id": "a", "saved_recordings": "1", "expires_at": EXPIRES}],
        [{"person_id": "a", "saved_recordings": 1, "expires_at": "soon"}],
        [{"person_id": "a", "saved_recordings": 1, "expires_at": EXPIRES}] * 2,
    ],
)
def test_a_malformed_unfinished_enrollment_is_rejected(unfinished: Any) -> None:
    with pytest.raises(MalformedStatusError):
        parse_status(_status(unfinished_enrollments=unfinished))


async def test_an_app_never_set_up_saves_nothing(hass: HomeAssistant) -> None:
    manager = VoiceEvidenceManager(hass, _entry(provisioned=False))
    assert await manager.async_save_recording(SELF, 0, PCM) == (
        "enrollment_failed",
        "app_not_configured",
    )
    assert manager.unfinished(SELF) is None and manager.resumable() is False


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


async def _synchronize(hass: HomeAssistant) -> None:
    """The next periodic report from the App."""
    async_fire_time_changed(
        hass,
        dt_util.utcnow() + timedelta(seconds=VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS + 1),
        fire_all=True,
    )
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_consent_ends_when_the_unfinished_enrollment_expires(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-265: nothing is left to consent to, so enrolling starts over, consent included."""
    await _household(hass, tmp_path, hass_admin_user, retain="retain")
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    await _phrase(http, 0)
    with patch.object(person_lifecycle, "CONSENT_WITHOUT_ENROLLMENT", timedelta(0)):
        await _synchronize(hass)
        assert (await _voice(ws))["consent"]["state"] == "granted"  # a phrase is saved

        keeping.saved.clear()  # the App deleted it after its 30 days
        keeping.reachable = False
        await _synchronize(hass)
        keeping.reachable = True
        assert (await _voice(ws))["consent"]["state"] == "granted"  # unknown isn't "nothing"

        await _synchronize(hass)
    voice = await _voice(ws)
    assert voice["consent"]["state"] == "withdrawn"
    assert voice["consent"]["decided_by"]["acting"] == "not_enrolled"
    assert voice["consent"]["deletion"]["status"] == "deleted"
    assert voice["consent"]["actions"] == ["grant"]
    assert voice["enrollment"] == {"available": True, "allowed": True, "blocker": None}
    refused = {"code": "consent_not_granted"}
    assert await _phrase(http, 0) == (HTTPStatus.CONFLICT, refused)
    await _consent(ws, "grant")
    assert (await _phrase(http, 0))[0] == HTTPStatus.OK


async def test_consent_stands_with_a_voiceprint_or_while_recording(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-265: a new consent has a day; one with a voiceprint has no end of its own."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    await _synchronize(hass)
    assert (await _voice(ws))["consent"]["state"] == "granted"
    assert (await _post(http))[0] == HTTPStatus.OK
    with patch.object(person_lifecycle, "CONSENT_WITHOUT_ENROLLMENT", timedelta(0)):
        await _synchronize(hass)
        assert (await _voice(ws))["consent"]["state"] == "granted"

        # Nothing is decided while the App may be on other storage, while Voice Identity is
        # being removed or a restored backup checked, or from records that can't be read.
        voice_app.people.clear()
        evidence = entry.runtime_data.voice_evidence
        await evidence.async_refresh()
        assert person_lifecycle._consent_to_nothing(entry) == [SELF]
        for name in ("storage_selection_pending", "removal_in_progress"):
            with patch.object(evidence, name, True):
                assert person_lifecycle._consent_to_nothing(entry) == []
        with patch.object(person_lifecycle, "restore_pending", return_value=True):
            assert person_lifecycle._consent_to_nothing(entry) == []
        with patch.object(person_lifecycle, "records", side_effect=ValueError):
            assert person_lifecycle._consent_to_nothing(entry) == []

        # A save that fails leaves the consent, to be ended after a later report.
        failed = ConsentError("not_saved")
        with patch.object(person_lifecycle, "async_commit_with_deletion", side_effect=failed):
            await _synchronize(hass)
        assert (await _voice(ws))["consent"]["state"] == "granted"
        await _synchronize(hass)
    assert (await _voice(ws))["consent"]["state"] == "withdrawn"


async def test_what_each_phrase_was_recorded_with_is_kept_with_the_consent(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-144, Pattern 4: provenance stays in Core, and goes when the voice profile does."""
    entry = await _household(hass, tmp_path, hass_admin_user, retain="retain")
    ws, http = await hass_ws_client(hass), await hass_client()
    assert (await _voice(ws))["captured"] == []
    await _consent(ws, "grant")
    await _send(http, index=0, recording=TEN[0], microphone="Desk mic")
    await _send(http, index=1, recording=TEN[0], microphone="Desk mic")
    # Recorded again with another microphone: that phrase's entry is replaced.
    await _send(http, index=1, recording=TEN[0], microphone="Phone mic")
    assert all(set(sent) == {"person_id", "index", "recording"} for sent in keeping.received)
    seen = [(c["microphone"], c["phrases"]) for c in (await _voice(ws))["captured"]]
    assert seen == [("Desk mic", 1), ("Phone mic", 1)]

    # The phrase is with the App: not knowing how it was captured never undoes that.
    with patch.object(
        person_lifecycle, "record_capture", side_effect=ConsentError("not_allowed_when_withdrawn")
    ):
        assert (await _phrase(http, 2))[0] == HTTPStatus.OK
    assert len(keeping.saved[SELF]) == 3
    assert sum(c["phrases"] for c in (await _voice(ws))["captured"]) == 2

    await _consent(ws, "withdraw")
    assert (await _voice(ws))["captured"] == []
    with pytest.raises(ConsentError):
        person_lifecycle.record_capture(
            person_lifecycle.trust_content(entry.runtime_data.stores) or {}, SELF, []
        )


async def test_ten_recordings_in_one_sitting_name_their_microphones(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    status, body = await _send(http, recordings=TEN, microphones=["Desk mic"] * 9)
    assert status == HTTPStatus.OK
    seen = [(c["microphone"], c["phrases"]) for c in body["person"]["voice_identity"]["captured"]]
    assert seen == [("Desk mic", 9), (None, 1)]
    assert set(voice_app.received[0]) == {"person_id", "recordings"}


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        (None, None),
        (7, None),
        ("  ", None),
        (" Desk\n mic\x00", "Desk mic"),
        ("m" * 500, "m" * 120),
    ],
)
def test_a_microphone_name_is_only_ever_a_short_line(given: Any, kept: str | None) -> None:
    assert microphone_name(given) == kept
