"""Contract C comparison: one voice sample against every current Voiceprint.

The similarity is this provider's own and never leaves the App: callers get one ordinal Match
Level per Voiceprint, always the complete set and never a winner.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from .encoder import EncoderError
from .match_levels import MatchLevel, MatchLevelMapper


def _unit(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if not np.isfinite(norm) or norm == 0.0:
        raise EncoderError("an embedding has no direction")
    return np.asarray(vector / norm)


def similarity(sample: np.ndarray, voiceprint: np.ndarray) -> float:
    """Cosine similarity to the centre of a Voiceprint's embeddings, each weighted equally."""
    if voiceprint.ndim != 2 or voiceprint.shape[1:] != sample.shape:
        raise EncoderError("embedding dimensions differ")
    centre = _unit(np.mean([_unit(row) for row in voiceprint], axis=0))
    return float(np.clip(_unit(sample) @ centre, -1.0, 1.0))


def compare(
    sample: np.ndarray,
    voiceprints: Mapping[str, np.ndarray],
    mapper: MatchLevelMapper,
    *,
    language: str | None,
    seconds: float,
) -> dict[str, MatchLevel]:
    """A Match Level for every Voiceprint, by person_id. Fails whole, never in part."""
    return {
        person_id: mapper.map(similarity(sample, embeddings), language=language, seconds=seconds)
        for person_id, embeddings in voiceprints.items()
    }
