"""Receives a Person's ten enrollment recordings from the panel (WP-22, #163; DL-263).

A Home Assistant HTTP view with Home Assistant's own sign-in, because the recordings are
larger than one websocket message may be. It only decodes them and answers with the Person;
``voice_enrollment.async_enroll`` decides everything. Nothing is written to disk or logged,
and the Person's identifier travels in the body, so it never reaches an access log.
"""

from __future__ import annotations

import base64
import binascii
from http import HTTPStatus
from typing import Any

from aiohttp import web
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView

from .consent import ConsentError
from .people import get_person
from .subjects import household_entry
from .voice_enrollment import ERR_INVALID_RECORDINGS, async_enroll

ENROLLMENT_URL = "/api/htbw/voice_enrollment"


def _decode(value: Any) -> list[bytes] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    try:
        return [base64.b64decode(item, validate=True) for item in value]
    except binascii.Error, ValueError:
        return None


class VoiceEnrollmentView(HomeAssistantView):
    """Create a Person's Voiceprint from the recordings they just made."""

    url = ENROLLMENT_URL
    name = "api:htbw:voice_enrollment"

    async def post(self, request: web.Request) -> web.Response:
        """Answer ``{"person"}``, or ``{"code"}`` saying why nothing was created."""
        hass = request.app[KEY_HASS]
        user = request[KEY_HASS_USER]
        try:
            body = await request.json()
        except ValueError:
            body = None
        person_id = body.get("person_id") if isinstance(body, dict) else None
        recordings = (
            await hass.async_add_executor_job(_decode, body.get("recordings"))
            if isinstance(body, dict)
            else None
        )
        if not isinstance(person_id, str) or recordings is None:
            return self.json({"code": ERR_INVALID_RECORDINGS}, HTTPStatus.BAD_REQUEST)
        if (entry := household_entry(hass)) is None:
            return self.json({"code": "not_loaded"}, HTTPStatus.CONFLICT)
        try:
            await async_enroll(hass, entry, user, person_id, recordings)
        except ConsentError as err:
            return self.json({"code": err.code}, HTTPStatus.CONFLICT)
        return self.json({"person": await get_person(hass, entry, user, person_id)})
