"""Contracts A to D over HTTP (aiohttp). Every route requires the App bearer secret."""

from __future__ import annotations

import asyncio
import base64
import binascii
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from aiohttp import web

from .accuracy import DISTANCES, LENGTHS
from .const import (
    ACCURACY_COMMAND_COUNT,
    ENROLLMENT_MAX_REQUEST_BYTES,
    MAX_LANGUAGE_LENGTH,
    MAX_REQUEST_ID_LENGTH,
)
from .storage import InvalidPersonIdError, validate_person_id

if TYPE_CHECKING:
    from .runtime import EvidenceRuntime

RUNTIME_KEY: web.AppKey[EvidenceRuntime] = web.AppKey("runtime")
_BEARER_PREFIX = "Bearer "
_UNAUTHORIZED_BODY = {"error": "unauthorized"}

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]


def _unauthorized() -> web.Response:
    return web.json_response(_UNAUTHORIZED_BODY, status=401, headers={"WWW-Authenticate": "Bearer"})


@web.middleware
async def auth_middleware(request: web.Request, handler: Handler) -> web.StreamResponse:
    runtime = request.app[RUNTIME_KEY]
    header = request.headers.get("Authorization", "")
    token = header[len(_BEARER_PREFIX) :] if header.startswith(_BEARER_PREFIX) else None
    if not runtime.secrets.verify(token):
        return _unauthorized()
    try:
        return await handler(request)
    except web.HTTPException as exc:
        return web.json_response(
            {"error": "not_found" if exc.status == 404 else "error"}, status=exc.status
        )


async def handle_status(request: web.Request) -> web.Response:
    # Reads Voiceprint metadata from Connected Storage: off the event loop.
    payload = await asyncio.to_thread(request.app[RUNTIME_KEY].status_payload)
    return web.json_response(payload)


async def handle_delete_enrollment(request: web.Request) -> web.Response:
    """Contract D, in one of two exclusive forms (identity-contract.md):

    - Person scope: ``{"person_id"}`` -> ``{"person_id", "outcome", "reason_code"}``;
    - household scope: ``{"scope": "household"}`` -> ``{"scope", "outcome",
      "reason_code"}`` - every App-owned biometric artifact, sent by HTBW only after
      the household confirmed disabling Voice Identity.

    A body mixing both forms, or naming any other scope, is rejected. The person_id
    travels in the body, never in the URL, so it never reaches access logs.
    ``outcome`` is ``deleted`` or ``delete_failed``.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"error": "invalid_request"}, status=400)
    runtime = request.app[RUNTIME_KEY]
    if "scope" in body:
        if body != {"scope": "household"}:
            return web.json_response({"error": "invalid_request"}, status=400)
        return web.json_response(await asyncio.to_thread(runtime.delete_household))
    person_id = body.get("person_id")
    try:
        validate_person_id(person_id)
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    result = await asyncio.to_thread(runtime.delete_enrollment, person_id)
    return web.json_response(result)


def _decode_recordings(value: object) -> list[bytes] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    try:
        return [base64.b64decode(item, validate=True) for item in value]
    except (binascii.Error, ValueError):
        return None


async def handle_enrollment(request: web.Request) -> web.Response:
    """Contract B: ``{"person_id", "recordings"}`` -> ``{"person_id", "outcome", "reason_code"}``.

    ``recordings`` holds the ten recordings as base64 of raw 16 kHz 16-bit mono PCM.
    ``{"person_id", "saved": true}`` uses the ten phrases saved one at a time instead (DL-264).
    Nothing else is accepted: no consent flag, retention choice, name or Room crosses this
    boundary (identity-contract.md, Contract B). ``outcome`` is ``created`` or
    ``enrollment_failed``. The person_id travels in the body, never in the URL.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not isinstance(body, dict) or set(body) not in (
        {"person_id", "recordings"},
        {"person_id", "saved"},
    ):
        return web.json_response({"error": "invalid_request"}, status=400)
    person_id = body["person_id"]
    try:
        validate_person_id(person_id)
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    recordings: list[bytes] | None = None
    if "recordings" in body:
        recordings = await asyncio.to_thread(_decode_recordings, body["recordings"])
    if recordings is None and body.get("saved") is not True:
        return web.json_response({"error": "invalid_request"}, status=400)
    result = await asyncio.to_thread(
        request.app[RUNTIME_KEY].create_enrollment, person_id, recordings
    )
    return web.json_response(result)


async def handle_save_recording(request: web.Request) -> web.Response:
    """Contract B, one phrase: ``{"person_id", "index", "recording"}`` (DL-264).

    ``index`` is 0 to 9 and phrases are saved in order; sending one again replaces it. Answers
    ``{"person_id", "outcome", "reason_code", "saved_recordings"}``.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not isinstance(body, dict) or set(body) != {"person_id", "index", "recording"}:
        return web.json_response({"error": "invalid_request"}, status=400)
    try:
        validate_person_id(body["person_id"])
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    decoded = await asyncio.to_thread(_decode_recordings, [body["recording"]])
    if type(body["index"]) is not int or decoded is None:
        return web.json_response({"error": "invalid_request"}, status=400)
    result = await asyncio.to_thread(
        request.app[RUNTIME_KEY].save_recording, body["person_id"], body["index"], decoded[0]
    )
    return web.json_response(result)


def _aware_time(value: object) -> bool:
    try:
        return isinstance(value, str) and datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def _language(value: object) -> bool:
    """A language tag, or None when the household's isn't known."""
    return value is None or (isinstance(value, str) and 0 < len(value) <= MAX_LANGUAGE_LENGTH)


async def handle_comparison(request: web.Request) -> web.Response:
    """Contract C: ``{"request_id", "observed_at", "voice_sample"}``, and ``"language"`` if known.

    ``voice_sample`` is base64 of raw 16 kHz 16-bit mono PCM and ``observed_at`` a time with an
    offset. ``language`` is the household's, which sets how close a match must be; without it
    the strictest applies. Nothing else is accepted: no Person, Room, device or conversation
    crosses this boundary (identity-contract.md, Contract C). Answers ``results`` with a Match
    Level for every current Voiceprint, or one technical ``outcome`` with its ``reason_code``.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    fields = {"request_id", "observed_at", "voice_sample"}
    if not isinstance(body, dict) or set(body) - {"language"} != fields:
        return web.json_response({"error": "invalid_request"}, status=400)
    request_id = body["request_id"]
    decoded = await asyncio.to_thread(_decode_recordings, [body["voice_sample"]])
    if (
        not isinstance(request_id, str)
        or not 0 < len(request_id) <= MAX_REQUEST_ID_LENGTH
        or not _aware_time(body["observed_at"])
        or not _language(body.get("language"))
        or decoded is None
    ):
        return web.json_response({"error": "invalid_request"}, status=400)
    result = await asyncio.to_thread(
        request.app[RUNTIME_KEY].compare_voice, request_id, decoded[0], body.get("language")
    )
    return web.json_response(result)


async def handle_accuracy_sample(request: web.Request) -> web.Response:
    """Accuracy test, one command (DL-270).

    ``{"person_id", "command", "distance", "length", "voice_sample"}``: who is reading, which
    command, ``near`` or ``far``, ``short`` or ``longer``, and base64 PCM as in Contract C.
    ``language`` may be added, as in Contract C. BehavesWell Core sends it only for a Person who
    agreed. Answers ``{"person_id", "outcome", "reason_code"}``, and when it was scored
    ``level_before`` and ``level_now``: its Match Level with the enrollment phrases alone, and
    with the commands read before it too. Never a score. Sending a command again
    replaces its result.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    fields = {"person_id", "command", "distance", "length", "voice_sample"}
    if not isinstance(body, dict) or set(body) - {"language"} != fields:
        return web.json_response({"error": "invalid_request"}, status=400)
    try:
        validate_person_id(body["person_id"])
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    decoded = await asyncio.to_thread(_decode_recordings, [body["voice_sample"]])
    if (
        type(body["command"]) is not int
        or not 0 <= body["command"] < ACCURACY_COMMAND_COUNT
        or body["distance"] not in DISTANCES
        or body["length"] not in LENGTHS
        or not _language(body.get("language"))
        or decoded is None
    ):
        return web.json_response({"error": "invalid_request"}, status=400)
    result = await asyncio.to_thread(
        request.app[RUNTIME_KEY].score_accuracy,
        body["person_id"],
        body["command"],
        body["distance"],
        body["length"],
        decoded[0],
        body.get("language"),
    )
    return web.json_response(result)


async def handle_accuracy_results(request: web.Request) -> web.Response:
    """Results so far for each Person who took part: counts and Match Levels (DL-270, DL-292).

    ``?language=`` is the household's, as in Contract C.
    """
    language = request.query.get("language")
    if not _language(language):
        return web.json_response({"error": "invalid_request"}, status=400)
    return web.json_response(
        await asyncio.to_thread(request.app[RUNTIME_KEY].accuracy_results, language)
    )


async def _for_one_person(
    request: web.Request, change: Callable[[EvidenceRuntime, str], dict[str, Any]]
) -> web.Response:
    """Run ``change`` for the one Person named: ``{"person_id"}``."""
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not isinstance(body, dict) or set(body) != {"person_id"}:
        return web.json_response({"error": "invalid_request"}, status=400)
    try:
        validate_person_id(body["person_id"])
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    result = await asyncio.to_thread(change, request.app[RUNTIME_KEY], body["person_id"])
    return web.json_response(result)


async def handle_accuracy_delete(request: web.Request) -> web.Response:
    """Delete one Person's accuracy test results (DL-270)."""
    return await _for_one_person(request, lambda runtime, person: runtime.delete_accuracy(person))


async def handle_accuracy_keep(request: web.Request) -> web.Response:
    """Add the commands one Person read to their Voiceprint (DL-292)."""
    return await _for_one_person(request, lambda runtime, person: runtime.keep_commands(person))


async def handle_voiceprint_learn(request: web.Request) -> web.Response:
    """Continued learning (DL-269): ``{"person_id", "request_id"}``.

    ``request_id`` names a comparison answered within the last minute. BehavesWell Core sends it
    only for a Person who chose this, when more than the voice shows that they asked. Answers
    ``{"person_id", "outcome", "reason_code", "added"}``; no sound is sent or kept.
    """
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not isinstance(body, dict) or set(body) != {"person_id", "request_id"}:
        return web.json_response({"error": "invalid_request"}, status=400)
    request_id = body["request_id"]
    if not isinstance(request_id, str) or not 0 < len(request_id) <= MAX_REQUEST_ID_LENGTH:
        return web.json_response({"error": "invalid_request"}, status=400)
    try:
        validate_person_id(body["person_id"])
    except InvalidPersonIdError:
        return web.json_response({"error": "invalid_person_id"}, status=400)
    runtime = request.app[RUNTIME_KEY]
    return web.json_response(await asyncio.to_thread(runtime.learn, body["person_id"], request_id))


async def handle_voiceprint_reset(request: web.Request) -> web.Response:
    """Put one Person's Voiceprint back to its enrollment phrases (DL-269)."""
    return await _for_one_person(request, lambda runtime, person: runtime.forget_added(person))


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response(request.app[RUNTIME_KEY].health_payload())


def create_app(runtime: EvidenceRuntime) -> web.Application:
    app = web.Application(
        middlewares=[auth_middleware], client_max_size=ENROLLMENT_MAX_REQUEST_BYTES
    )
    app[RUNTIME_KEY] = runtime
    app.router.add_get("/v1/status", handle_status)
    app.router.add_get("/v1/health", handle_health)
    app.router.add_post("/v1/enrollments", handle_enrollment)
    app.router.add_post("/v1/enrollments/recordings", handle_save_recording)
    app.router.add_post("/v1/enrollments/delete", handle_delete_enrollment)
    app.router.add_post("/v1/comparisons", handle_comparison)
    app.router.add_get("/v1/accuracy", handle_accuracy_results)
    app.router.add_post("/v1/accuracy/samples", handle_accuracy_sample)
    app.router.add_post("/v1/accuracy/delete", handle_accuracy_delete)
    app.router.add_post("/v1/accuracy/keep", handle_accuracy_keep)
    app.router.add_post("/v1/voiceprints/reset", handle_voiceprint_reset)
    app.router.add_post("/v1/voiceprints/learn", handle_voiceprint_learn)
    return app
