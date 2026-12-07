"""Contract A HTTP API (aiohttp). Every route requires the App bearer secret."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from aiohttp import web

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


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response(request.app[RUNTIME_KEY].health_payload())


def create_app(runtime: EvidenceRuntime) -> web.Application:
    app = web.Application(middlewares=[auth_middleware], client_max_size=64 * 1024)
    app[RUNTIME_KEY] = runtime
    app.router.add_get("/v1/status", handle_status)
    app.router.add_get("/v1/health", handle_health)
    app.router.add_post("/v1/enrollments/delete", handle_delete_enrollment)
    return app
