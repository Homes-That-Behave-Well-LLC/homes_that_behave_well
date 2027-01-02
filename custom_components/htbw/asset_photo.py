"""Photos of an Asset, shown to the home's AI while one question is asked (DL-339; WP-50).

Home Assistant's AI Task takes a picture by its media source address, so for as long as the AI
answers, ``media_source.py`` can give these, each under an address nobody can guess. They are held
in memory only and are gone when the answer is there. What is kept of a photo is a document of the
Asset (``asset_documents.py``), from the original and only when somebody saves it.

The page sends a smaller copy without what a camera adds, such as where it was taken. One that
still has that is refused.
"""

from __future__ import annotations

import secrets
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from typing import Any

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .assets import ERR_INVALID, AssetError
from .const import DOMAIN

PHOTOS_MAX = 4
PHOTO_SIZE_MAX = 4 * 1024 * 1024
PHOTO_MEDIA = "image/jpeg"
ERR_PHOTO = "asset_photo"

_JPEG = b"\xff\xd8\xff"
_CAMERA = (b"Exif\x00\x00", b"http://ns.adobe.com/xap/")
_SHOWN: HassKey[dict[str, bytes]] = HassKey(f"{DOMAIN}_asset_photos")


def _read(hass: HomeAssistant, file_id: str) -> bytes | None:
    """One sent photo, deleted from where it waited; None if it can't be shown."""
    try:
        with process_uploaded_file(hass, file_id) as sent:
            if sent.stat().st_size > PHOTO_SIZE_MAX:
                return None
            content = sent.read_bytes()
    except ValueError, OSError:
        return None
    usable = content.startswith(_JPEG) and not any(mark in content for mark in _CAMERA)
    return content if usable else None


async def async_read_photos(hass: HomeAssistant, file_ids: Sequence[str]) -> list[bytes]:
    """The photos that were sent, every one of them or ``AssetError``."""
    if len(file_ids) > PHOTOS_MAX:
        raise AssetError(ERR_INVALID)
    read = await hass.async_add_executor_job(lambda: [_read(hass, one) for one in file_ids])
    photos = [one for one in read if one is not None]
    if len(photos) != len(read):
        raise AssetError(ERR_PHOTO)
    return photos


@contextmanager
def shown(hass: HomeAssistant, photos: Sequence[bytes]) -> Generator[list[dict[str, Any]]]:
    """AI Task's attachments for these photos, for as long as the question takes."""
    held = hass.data.setdefault(_SHOWN, {})
    offered = {secrets.token_hex(16): photo for photo in photos}
    held.update(offered)
    try:
        yield [
            {
                "media_content_id": f"media-source://{DOMAIN}/{token}",
                "media_content_type": PHOTO_MEDIA,
            }
            for token in offered
        ]
    finally:
        for token in offered:
            held.pop(token, None)


@callback
def shown_photo(hass: HomeAssistant, token: str) -> bytes | None:
    """The photo under this address while the AI is asked about it."""
    return hass.data.get(_SHOWN, {}).get(token)
