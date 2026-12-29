"""What a restore left inactive, as every permission check asks it (DL-190; WP-24, #251).

Kept apart from ``restore_integrity``, which reads the same records these checks belong to.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

SECTION_INTEGRITY = "integrity"
FUNCTION_RECORD_PREFIX = "function~"

# One authorization, by stable identity: its record, its purpose, and what it rests on.
type AuthorizationKey = tuple[str, str, str]


def integrity(content: Mapping[str, Any] | None) -> dict[str, Any]:
    """A copy of the integrity section; empty before the first change recorded it."""
    raw = (content or {}).get(SECTION_INTEGRITY)
    return copy.deepcopy(raw) if isinstance(raw, dict) else {}


def paused(content: Mapping[str, Any] | None) -> frozenset[AuthorizationKey]:
    """Every authorization paused for review: stored, but not in effect."""
    return frozenset(
        (item["record"], item["purpose"], item["source"])
        for item in integrity(content).get("review", [])
    )


def under_review(content: Mapping[str, Any] | None) -> bool:
    """Whether the household still has a restore to review."""
    section = integrity(content)
    return bool(section.get("notice") or section.get("review"))


def needs_confirmation(content: Mapping[str, Any] | None, record: str) -> bool:
    """Whether a restored consent must be confirmed by its Person before enrollment."""
    section = integrity(content)
    return record in section.get("confirm", []) or any(
        item["record"] == record for item in section.get("review", [])
    )
