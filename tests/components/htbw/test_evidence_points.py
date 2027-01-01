"""The points a voice request's evidence gives (WP-23; DL-296)."""

from __future__ import annotations

from itertools import product

import pytest

from custom_components.htbw.evidence_points import POINTS, points, request_level

ORDER = [None, *POINTS]


@pytest.mark.parametrize(
    ("voice", "here", "elsewhere", "level"),
    [
        ("very_high", "very_high", None, "very_high"),
        ("very_high", "very_high", "high", "very_high"),
        ("very_high", "high", None, "high"),
        ("high", "very_high", None, "high"),
        ("high", "moderate", None, "moderate"),
        ("moderate", "very_high", None, "moderate"),
        ("moderate", "low", None, "moderate"),
        ("low", "very_high", None, "low"),
        ("low", None, None, None),
        ("very_high", None, None, "moderate"),
        ("very_high", None, "high", "low"),
        ("very_high", None, "low", "moderate"),
        (None, "very_high", None, "moderate"),
        (None, "low", None, "low"),
        ("very_high", "very_high", "very_high", "high"),
        (None, None, "very_high", None),
    ],
)
def test_the_owners_examples(
    voice: str | None, here: str | None, elsewhere: str | None, level: str | None
) -> None:
    assert request_level(points(voice), points(here), points(elsewhere)) == level


def test_what_always_holds() -> None:
    """Never surer than the voice, and one kind alone is never more than Moderate."""
    for voice, here, elsewhere in product(ORDER, repeat=3):
        level = request_level(points(voice), points(here), points(elsewhere))
        rank = ORDER.index(level)
        if voice is None or here is None:
            assert rank <= ORDER.index("moderate")
        if voice is not None:
            assert rank <= ORDER.index(voice)
        # A device more in the Room never lowers it, and one elsewhere never raises it.
        if here is not None:
            assert rank >= ORDER.index(request_level(points(voice), 0, points(elsewhere)))
        assert rank <= ORDER.index(request_level(points(voice), points(here)))


def test_an_old_reading_counts_less() -> None:
    assert [points(band, fewer=2) for band in POINTS] == [0, 0, 20, 30]
    assert points("synthetic") == points(None) == 0
