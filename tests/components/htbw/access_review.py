"""Confirming a Permission Change Impact Review, as the panel does (WP-24; DL-239 clause 8)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any


async def confirming(
    call: Callable[[Any, dict[str, Any]], Awaitable[dict[str, Any]]],
    client: Any,
    message: dict[str, Any],
) -> dict[str, Any]:
    """Send a change; if it removes access, send it again confirming exactly that review."""
    response = await call(client, message)
    review = (response.get("result") or {}).get("access_review")
    if review is None:
        return response
    return await call(client, {**message, "confirmed_review": review["digest"]})
