"""The last headlines of each news feed (WP-60; DL-291).

Home Assistant's Feedreader shows only the newest entry of a feed, but announces each new one.
BehavesWell listens and keeps the last few of each feed, in memory only: after a restart there is
the newest one, and the rest build up again. Titles and summaries are written by the publisher;
they are information, never instructions.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

EVENT_FEEDREADER = "feedreader"
FEEDREADER = "feedreader"
KEPT = 10
MAX_SUMMARY = 1000
_TAG = re.compile(r"<[^>]*>")


@dataclass(frozen=True, slots=True)
class Headline:
    """One story as its feed describes it. ``at`` is when it was published, if the feed says."""

    title: str
    summary: str = ""
    link: str | None = None
    at: datetime | None = None


# By feed address, newest first. Outlives a reload of BehavesWell, never a restart.
DATA_HEADLINES: HassKey[dict[str, list[Headline]]] = HassKey(f"{DOMAIN}_headlines")


def _text(value: Any) -> str:
    if isinstance(value, list) and value and isinstance(value[0], Mapping):
        value = value[0].get("value")
    if not isinstance(value, str):
        return ""
    return " ".join(html.unescape(_TAG.sub(" ", html.unescape(value))).split())


def _link(value: Any) -> str | None:
    """A web address that can be put in a link as it is."""
    if not isinstance(value, str) or not value.startswith(("https://", "http://")):
        return None
    if re.search(r"[\s<>\"\\]", value):
        return None
    return value.replace("(", "%28").replace(")", "%29")


def headline(raw: Mapping[str, Any]) -> Headline | None:
    """What a feed said about one story; None without a title."""
    if not (title := _text(raw.get("title"))):
        return None
    parts = [_text(raw.get("description") or raw.get("summary"))]
    if (content := _text(raw.get("content"))) and content not in parts[0]:
        # The whole story in some feeds, a photo's caption in others.
        parts = [content] if parts[0] in content else [*parts, content]
    summary = " ".join(p for p in parts if p)
    if len(summary) > MAX_SUMMARY:
        summary = f"{summary[:MAX_SUMMARY].rsplit(' ', 1)[0]}\u2026"
    published = raw.get("updated_parsed") or raw.get("published_parsed")
    try:
        at = datetime(*published[:6]).replace(tzinfo=UTC) if published else None
    except TypeError, ValueError:
        at = None
    return Headline(title, summary, _link(raw.get("link")), at)


def _same(one: Headline, other: Headline) -> bool:
    return one.title == other.title or (one.link is not None and one.link == other.link)


def _with(held: list[Headline], new: Headline) -> list[Headline]:
    kept = [new, *(h for h in held if not _same(h, new))]
    if all(h.at is not None for h in kept):
        kept.sort(key=lambda h: h.at or dt_util.utcnow(), reverse=True)
    return kept[:KEPT]


@callback
def async_listen(hass: HomeAssistant) -> Any:
    """Keep each story a feed announces; returns what stops it."""
    feeds = hass.data.setdefault(DATA_HEADLINES, {})

    @callback
    def _heard(event: Event) -> None:
        feed = event.data.get("feed_url")
        if isinstance(feed, str) and (new := headline(event.data)) is not None:
            feeds[feed] = _with(feeds.get(feed, []), new)

    return hass.bus.async_listen(EVENT_FEEDREADER, _heard)


def headlines(hass: HomeAssistant, state: State) -> list[Headline]:
    """The last stories of a news source, newest first; at least the one it shows now."""
    found = er.async_get(hass).async_get(state.entity_id)
    entry = (
        hass.config_entries.async_get_entry(found.config_entry_id)
        if found is not None and found.config_entry_id
        else None
    )
    feed = entry.data.get("url") if entry is not None and entry.domain == FEEDREADER else None
    held = hass.data.get(DATA_HEADLINES, {}).get(feed, []) if feed else []
    shown = headline(state.attributes)
    if shown is None or any(_same(h, shown) for h in held):
        return list(held)
    return [shown, *held][:KEPT]
