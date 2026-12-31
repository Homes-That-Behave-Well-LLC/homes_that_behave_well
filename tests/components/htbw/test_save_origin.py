"""What a Save was made with, and shared accounts (DL-279; WP-30B).

Verifies BW-REQ-2538 and 2539: a Person's own sign-in names them and another account doesn't,
and the client is kept beside the evidence, in the same write. Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, TOKEN_TYPE_NORMAL
from homeassistant.core import HomeAssistant

from custom_components.htbw.save_origin import (
    ORIGIN_LIMIT,
    SECTION_ORIGINS,
    current_origin,
    noting_origin,
    origins,
    saved_with,
)

AT = "2026-01-01T00:00:00+00:00"
USER = "synthetic-user"
CURRENT = "custom_components.htbw.save_origin.websocket_api.current_connection"


def _hass(client: str | None, kind: str = TOKEN_TYPE_NORMAL) -> Any:
    token = SimpleNamespace(client_id=client, token_type=kind)
    return SimpleNamespace(auth=SimpleNamespace(async_get_refresh_token=lambda _id: token))


def _connected(token_id: str | None = "t") -> Any:
    connection = SimpleNamespace(user=SimpleNamespace(id=USER), refresh_token_id=token_id)
    return patch(CURRENT, SimpleNamespace(get=lambda: connection))


@pytest.mark.parametrize(
    ("client", "kind", "expected"),
    [
        ("http://synthetic.local:8123/", TOKEN_TYPE_NORMAL, "browser"),
        ("https://home-assistant.io/iOS", TOKEN_TYPE_NORMAL, "apple_app"),
        ("https://home-assistant.io/iOS/beta-auth", TOKEN_TYPE_NORMAL, "apple_app"),
        ("https://home-assistant.io/android", TOKEN_TYPE_NORMAL, "android_app"),
        (None, TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, "access_token"),
        (None, TOKEN_TYPE_NORMAL, None),
    ],
)
def test_the_client_is_read_from_the_sign_in(
    client: str | None, kind: str, expected: str | None
) -> None:
    """BW-REQ-2539: only what Home Assistant knows of the sign-in."""
    with _connected():
        found = current_origin(_hass(client, kind))
    assert found == ((USER, expected) if expected else None)


async def test_without_a_connection_nothing_is_kept(hass: HomeAssistant) -> None:
    """BW-REQ-2539: Repairs and what BehavesWell does itself have none; nor has a gone sign-in."""
    assert current_origin(hass) is None
    with _connected(None):
        assert current_origin(hass) is None
    with _connected("gone"):
        assert current_origin(hass) is None

    def _apply(content: dict[str, Any]) -> None:
        content["x"] = {"at": AT, "actor": USER}

    assert noting_origin(hass, _apply) is _apply


def test_only_this_saves_own_evidence_is_kept_and_only_the_latest() -> None:
    """BW-REQ-2539: nothing for older evidence, another account's, or beyond the limit."""
    old = {f"2025-01-01T00:00:00+00:00|{n:04}": "browser" for n in range(ORIGIN_LIMIT)}
    content: dict[str, Any] = {
        "kept": [{"at": "2025-06-01T00:00:00+00:00", "actor": USER}],
        SECTION_ORIGINS: old,
    }

    def _apply(changing: dict[str, Any]) -> None:
        changing["new"] = {"history": [{"at": AT, "actor": USER}, {"at": AT, "actor": "other"}]}
        changing["posture"] = {"at": "2026-01-02T00:00:00+00:00", "actor": "p", "user": USER}

    with _connected():
        noting_origin(_hass("https://home-assistant.io/android"), _apply)(content)
    held = origins(content)
    assert len(held) == ORIGIN_LIMIT
    assert {k for k, v in held.items() if v == "android_app"} == {
        f"{AT}|{USER}",
        f"2026-01-02T00:00:00+00:00|{USER}",
    }
    assert saved_with(({}, content), AT, USER) == "android_app"
    assert saved_with((content,), AT, "other") is None
    assert saved_with((content,), AT, None) is None


def test_a_malformed_detail_is_only_unknown() -> None:
    """BW-REQ-2539: it never makes the activity unreadable."""
    assert origins({SECTION_ORIGINS: "x"}) == {}
    assert origins({SECTION_ORIGINS: {"a": "browser", "b": "elsewhere"}}) == {"a": "browser"}


def test_a_save_that_changes_no_evidence_keeps_nothing() -> None:
    """BW-REQ-2539."""
    content: dict[str, Any] = {}
    with _connected():
        noting_origin(_hass("http://synthetic.local/"), lambda c: c.update(a=1))(content)
    assert content == {"a": 1}
