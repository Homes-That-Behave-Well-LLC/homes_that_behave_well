"""Gives the home's AI the photos it is being asked about (DL-339; WP-50).

Home Assistant's AI Task reads an attachment through a media source, as it does for a camera. There
is nothing here to browse or play, and no photo can be had before or after the question.
"""

from __future__ import annotations

from typing import override

from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaImage,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .asset_photo import PHOTO_MEDIA, shown_photo
from .const import DOMAIN


async def async_get_media_source(hass: HomeAssistant) -> AssetPhotoSource:
    """Set up the source."""
    return AssetPhotoSource(hass)


class AssetPhotoSource(MediaSource):
    """The photos of the questions that are being asked now."""

    name = "BehavesWell Core"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the source."""
        super().__init__(DOMAIN)
        self.hass = hass

    @override
    async def async_get_media_image(self, item: MediaSourceItem) -> MediaImage | None:
        """One photo, for the AI that is asked about it."""
        photo = shown_photo(self.hass, item.identifier)
        return MediaImage(photo, PHOTO_MEDIA) if photo is not None else None

    @override
    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Nothing has an address that could be opened."""
        raise Unresolvable("There is nothing to play here")

    @override
    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Nothing is listed."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.IMAGE,
            title=self.name,
            can_play=False,
            can_expand=True,
            children=[],
        )
