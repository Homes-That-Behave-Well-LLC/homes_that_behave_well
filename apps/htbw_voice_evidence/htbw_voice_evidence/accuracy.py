"""The household voice accuracy test, and training a Voiceprint with it (#164; DL-270, DL-292).

A Person who has a Voiceprint reads commands BehavesWell Core chose, so who is speaking is known.
Each is scored against every current Voiceprint and only the result is kept, beside that Person's
Voiceprint, so deleting one deletes the other. A result names no one else, the sound is never
stored, and no score leaves the App: callers get counts and Match Levels.

A result also keeps the command's own voice numbers, so it can join the Voiceprint. Each command
is matched twice, before it is added to anything: with the enrollment phrases alone, and with
the commands read before it as well. The same words read at the other distance never count.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .comparison import similarity
from .const import ENROLLMENT_RECORDING_COUNT, VOICEPRINT_MAX_ELEMENTS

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
    vector: tuple[float, ...]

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
                tuple(float(value) for value in raw["vector"]),
            )
            for raw in data["trials"]
        ]
    except (KeyError, TypeError, ValueError):
        return []


def with_trial(trials: Iterable[Trial], new: Trial) -> list[Trial]:
    """``trials`` in the order they were read, without an earlier reading of the same one."""
    key = (new.distance, new.command)
    kept = [trial for trial in trials if (trial.distance, trial.command) != key]
    return [*kept, new]


def enrolled_part(voiceprint: np.ndarray) -> np.ndarray:
    """The enrollment phrases, which always come first and always stay."""
    return voiceprint[:ENROLLMENT_RECORDING_COUNT]


def with_commands(voiceprint: np.ndarray, trials: Sequence[Trial]) -> np.ndarray:
    """The enrollment phrases and the latest commands there is room for."""
    enrolled = enrolled_part(voiceprint)
    room = VOICEPRINT_MAX_ELEMENTS - len(enrolled)
    added = [t.vector for t in trials][-room:]
    if not added:
        return enrolled
    return np.concatenate([enrolled, np.array(added, dtype=enrolled.dtype)])


def with_learned(voiceprint: np.ndarray, vector: np.ndarray) -> np.ndarray:
    """One more phrase after what was added before; the oldest added one makes room (DL-269)."""
    enrolled = enrolled_part(voiceprint)
    room = VOICEPRINT_MAX_ELEMENTS - len(enrolled)
    added = [*voiceprint[len(enrolled) :], vector][-room:]
    return np.concatenate([enrolled, np.array(added, dtype=enrolled.dtype)])


def matches(voiceprint: np.ndarray, trials: Sequence[Trial]) -> list[tuple[float, float]]:
    """For each command: similarity to the enrollment phrases, and with those read before it."""
    found = []
    for at, trial in enumerate(trials):
        sample = np.array(trial.vector)
        before = [t for t in trials[:at] if t.command != trial.command]
        found.append(
            (
                similarity(sample, enrolled_part(voiceprint)),
                similarity(sample, with_commands(voiceprint, before)),
            )
        )
    return found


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
