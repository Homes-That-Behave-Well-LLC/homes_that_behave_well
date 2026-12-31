"""How close a voice must be for each Match Level, by language and length (DL-292, OD-16).

Measured on 230 speakers of openly licensed recordings with simulated room sound; no recording
or voice number of theirs is kept. Each row holds the similarity that 5 %, 1 %, 0.3 % and
0.1 % of strangers of the same sex exceeded: the least for Low, Moderate, High and Very High.
They were measured with everyday phrases added to the Voiceprint, which raises every score, so
they are slightly strict for one that has none.

The household's own accuracy test shows how they do at home. Strangers score higher in some
languages than in others, so a language that was not measured gets the strictest of all.
"""

from __future__ import annotations

from typing import Final

import numpy as np

from .match_levels import MatchLevel

# The one encoder these belong to. Another gives other scores and needs its own measurement.
CALIBRATED_COMPATIBILITY_ID: Final = "vecid1-c3d985d9f0956f27963afe6676e05280"

_SECONDS: Final = (1.0, 1.5, 2.0, 3.0)
_LEVELS: Final = (MatchLevel.LOW, MatchLevel.MODERATE, MatchLevel.HIGH, MatchLevel.VERY_HIGH)
# language: one row for each length in _SECONDS, one column for each level in _LEVELS.
_LEAST: Final[dict[str, tuple[tuple[float, float, float, float], ...]]] = {
    "ca": (
        (0.398, 0.489, 0.539, 0.585),
        (0.421, 0.499, 0.545, 0.625),
        (0.463, 0.538, 0.598, 0.700),
        (0.488, 0.558, 0.620, 0.757),
    ),
    "en": (
        (0.302, 0.376, 0.416, 0.447),
        (0.327, 0.405, 0.445, 0.475),
        (0.344, 0.423, 0.467, 0.494),
        (0.362, 0.441, 0.485, 0.526),
    ),
    "es": (
        (0.371, 0.445, 0.480, 0.514),
        (0.408, 0.479, 0.513, 0.535),
        (0.430, 0.496, 0.534, 0.566),
        (0.450, 0.525, 0.569, 0.599),
    ),
    "gu": (
        (0.402, 0.530, 0.609, 0.651),
        (0.440, 0.585, 0.663, 0.707),
        (0.464, 0.640, 0.719, 0.747),
        (0.495, 0.691, 0.773, 0.801),
    ),
    "ta": (
        (0.408, 0.491, 0.549, 0.602),
        (0.445, 0.536, 0.609, 0.653),
        (0.469, 0.560, 0.645, 0.711),
        (0.498, 0.587, 0.689, 0.732),
    ),
}
_STRICTEST: Final = np.max(np.array(list(_LEAST.values())), axis=0)


def least_similarities(language: str | None, seconds: float) -> list[float]:
    """The least similarity for Low, Moderate, High and Very High."""
    base = (language or "").replace("_", "-").split("-")[0].lower()
    rows = np.array(_LEAST[base]) if base in _LEAST else _STRICTEST
    return [float(np.interp(seconds, _SECONDS, rows[:, level])) for level in range(len(_LEVELS))]


class CalibratedMatchLevelMapper:
    """The measured levels for one sample: the household's language and the sample's length."""

    calibrated = True

    def map(self, similarity: float, *, language: str | None, seconds: float) -> MatchLevel:
        reached = MatchLevel.NO_MATCH
        for level, least in zip(_LEVELS, least_similarities(language, seconds), strict=True):
            if similarity >= least:
                reached = level
        return reached
