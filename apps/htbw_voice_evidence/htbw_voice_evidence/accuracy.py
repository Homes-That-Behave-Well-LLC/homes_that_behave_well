"""The household voice accuracy test (#164; DL-268, DL-270).

A Person who has a Voiceprint reads commands BehavesWell Core chose, so who is speaking is known.
Each is scored against every current Voiceprint and only the result is kept, beside that Person's
Voiceprint, so deleting one deletes the other. A result names no one else, the sound is never
stored, and no score leaves the App: callers get counts.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .comparison import similarity

DISTANCES = ("near", "far")
LENGTHS = ("short", "longer")


@dataclass(frozen=True, slots=True)
class Trial:
    """One command that was read: how close it was to the speaker's Voiceprint and to others."""

    command: int
    distance: str
    length: str
    seconds: float
    own: float
    others: tuple[float, ...]

    @property
    def compared(self) -> bool:
        """Whether there was anyone else to be mistaken for."""
        return bool(self.others)

    @property
    def right(self) -> bool:
        return self.compared and self.own > max(self.others)


def score(
    sample: np.ndarray, voiceprints: Mapping[str, np.ndarray], speaker: str
) -> tuple[float, tuple[float, ...]]:
    """Similarity to the speaker's Voiceprint and to each other one, without saying whose."""
    own = similarity(sample, voiceprints[speaker])
    others = [similarity(sample, v) for key, v in voiceprints.items() if key != speaker]
    return own, tuple(sorted(others, reverse=True))


def to_json(compatibility_id: str, trials: Sequence[Trial]) -> dict[str, Any]:
    return {"compatibility_id": compatibility_id, "trials": [asdict(trial) for trial in trials]}


def from_json(data: Any, compatibility_id: str) -> list[Trial]:
    """The saved results; none when they are another encoder's or can't be understood."""
    try:
        if data["compatibility_id"] != compatibility_id:
            return []
        return [
            Trial(
                int(raw["command"]),
                str(raw["distance"]),
                str(raw["length"]),
                float(raw["seconds"]),
                float(raw["own"]),
                tuple(float(value) for value in raw["others"]),
            )
            for raw in data["trials"]
        ]
    except (KeyError, TypeError, ValueError):
        return []


def with_trial(trials: Iterable[Trial], new: Trial) -> list[Trial]:
    """``trials`` with ``new``, in place of the same command read at the same distance before."""
    key = (new.distance, new.command)
    kept = [trial for trial in trials if (trial.distance, trial.command) != key]
    return sorted([*kept, new], key=lambda t: (t.distance, t.command))


def summarize(trials: Sequence[Trial]) -> list[dict[str, Any]]:
    """Counts by distance and length: read, compared with someone else, and right."""
    groups = []
    for distance in DISTANCES:
        for length in LENGTHS:
            found = [t for t in trials if t.distance == distance and t.length == length]
            groups.append(
                {
                    "distance": distance,
                    "length": length,
                    "tested": len(found),
                    "compared": sum(t.compared for t in found),
                    "right": sum(t.right for t in found),
                }
            )
    return groups
