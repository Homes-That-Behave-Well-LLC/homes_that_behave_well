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
from .voice_enrollment import (
    ERR_INVALID_RECORDINGS,
    HeldToken,
    Recording,
    async_enroll,
    async_save_phrase,
)

ENROLLMENT_URL = "/api/htbw/voice_enrollment"


def _decode_one(value: Any) -> Recording:
    """A recording, or ``{"captured": token}`` for one a voice assistant made (DL-267)."""
    if isinstance(value, dict) and isinstance(token := value.get("captured"), str):
        return HeldToken(token)
    if not isinstance(value, str):
        raise ValueError("not a recording")
    return base64.b64decode(value, validate=True)


def _decode(value: Any) -> list[Recording] | None:
    if not isinstance(value, list):
        return None
    try:
        return [_decode_one(item) for item in value]
    except binascii.Error, ValueError:
        return None


class VoiceEnrollmentView(HomeAssistantView):
    """Create a Person's Voiceprint, or save one phrase towards it.

    The body names the ``person_id`` and one of: ``recordings``, all ten; ``index`` and
    ``recording``, one phrase to save; ``saved``, to finish with the ten saved (DL-264).
    A phrase a voice assistant recorded is named by its token instead of being sent.
    ``microphones`` or ``microphone`` may name what they were recorded with.
    """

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
        body = body if isinstance(body, dict) else {}
        person_id, index, saved = body.get("person_id"), body.get("index"), body.get("saved")
        one = "recording" in body
        sent = [body["recording"]] if one else body.get("recordings")
        recordings = await hass.async_add_executor_job(_decode, sent)
        if (
            not isinstance(person_id, str)
            or (recordings is None and (one or saved is not True))
            or (one and type(index) is not int)
        ):
            return self.json({"code": ERR_INVALID_RECORDINGS}, HTTPStatus.BAD_REQUEST)
        if (entry := household_entry(hass)) is None:
            return self.json({"code": "not_loaded"}, HTTPStatus.CONFLICT)
        try:
            if one and recordings is not None and isinstance(index, int):
                await async_save_phrase(
                    hass, entry, user, person_id, index, recordings[0], body.get("microphone")
                )
            else:
                await async_enroll(
                    hass, entry, user, person_id, recordings, body.get("microphones")
                )
        except ConsentError as err:
            return self.json({"code": err.code}, HTTPStatus.CONFLICT)
        return self.json({"person": await get_person(hass, entry, user, person_id)})
