"""What each Save was made with: a browser, Home Assistant's app or an access token (DL-279; #234).

A detail of what started a change, kept from the start because it can't be worked out later. Home
Assistant knows which client the sign-in behind the current connection belongs to, and that is all
that is read: no address, no device name and no browser's own description of itself. It explains a
Save and never permits one.

Each governed record keeps its evidence as ``{"at", "actor"}`` in its own format. So that none of
them changes, this is one section beside them, written in the same verified write by
``StoreCoordinator.async_commit`` for exactly the evidence that write added:

.. code-block:: text

    {"saved_with": {"<at>|<account>": "browser" | "apple_app" | "android_app" | "access_token"}}

What isn't known (Repairs, what BehavesWell did itself, an older Save) is not there.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Iterator, Mapping
from typing import Any

from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

SECTION_ORIGINS = "saved_with"
ORIGIN_LIMIT = 500

WITH_BROWSER = "browser"
WITH_APPLE_APP = "apple_app"
WITH_ANDROID_APP = "android_app"
WITH_ACCESS_TOKEN = "access_token"
_KNOWN = frozenset({WITH_BROWSER, WITH_APPLE_APP, WITH_ANDROID_APP, WITH_ACCESS_TOKEN})

# The client each of Home Assistant's own apps signs in as (``auth/indieauth.py``).
_APPS = {
    "https://home-assistant.io/iOS": WITH_APPLE_APP,
    "https://home-assistant.io/android": WITH_ANDROID_APP,
}


def current_origin(hass: HomeAssistant) -> tuple[str, str] | None:
    """The account behind the current connection and what it signed in with, where known."""
    connection = websocket_api.current_connection.get()
    if connection is None or connection.refresh_token_id is None:
        return None
    token = hass.auth.async_get_refresh_token(connection.refresh_token_id)
    if token is None:
        return None
    if token.token_type == TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN:
        return connection.user.id, WITH_ACCESS_TOKEN
    client = token.client_id
    if not client:
        return None
    for app, name in _APPS.items():
        if client == app or client.startswith(f"{app}/"):
            return connection.user.id, name
    return connection.user.id, WITH_BROWSER


def _key(at: str, account: str) -> str:
    return f"{at}|{account}"


def _evidence(node: Any) -> Iterator[str]:
    """Every dated act in the content: a posture's account is ``user``, all others' ``actor``."""
    if isinstance(node, Mapping):
        at, account = node.get("at"), node.get("user") or node.get("actor")
        if isinstance(at, str) and isinstance(account, str):
            yield _key(at, account)
        for value in node.values():
            yield from _evidence(value)
    elif isinstance(node, list):
        for value in node:
            yield from _evidence(value)


def noting_origin(
    hass: HomeAssistant, apply: Callable[[dict[str, Any]], None]
) -> Callable[[dict[str, Any]], None]:
    """``apply``, which also keeps what this account's new evidence was saved with."""
    if (origin := current_origin(hass)) is None:
        return apply
    account, saved_with = origin

    def _apply(content: dict[str, Any]) -> None:
        before = copy.deepcopy(content)
        apply(content)
        added = set(_evidence(content)) - set(_evidence(before))
        if new := {key: saved_with for key in added if key.endswith(f"|{account}")}:
            kept = sorted({**origins(content), **new}.items())[-ORIGIN_LIMIT:]
            content[SECTION_ORIGINS] = dict(kept)

    return _apply


def origins(content: Mapping[str, Any]) -> dict[str, str]:
    """What is kept; anything malformed is only an unknown detail, so it is left out."""
    held = content.get(SECTION_ORIGINS)
    if not isinstance(held, dict):
        return {}
    return {k: v for k, v in held.items() if isinstance(k, str) and v in _KNOWN}


def saved_with(contents: tuple[Mapping[str, Any], ...], at: str, account: str | None) -> str | None:
    """What one Save was made with, from whichever Store kept it; None when not known."""
    if account is None:
        return None
    key = _key(at, account)
    return next((held[key] for content in contents if key in (held := origins(content))), None)
