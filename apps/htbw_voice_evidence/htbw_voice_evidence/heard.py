"""The voice numbers of the latest requests, for a minute and in memory only (DL-269).

BehavesWell Core learns who asked only after the voice was compared. Keeping the numbers this long
means that it needn't keep the sound or send it again: it names the request it compared.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from .match_levels import MatchLevel

KEPT_SECONDS = 60.0
KEPT_REQUESTS = 8


@dataclass(frozen=True, slots=True)
class Heard:
    """One compared request: its numbers, and how well it matched each Voiceprint."""

    vector: np.ndarray
    seconds: float
    language: str | None
    compatibility_id: str
    levels: Mapping[str, MatchLevel]

    def clearly(self, person_id: str) -> bool:
        """Whether it matched this Person at High or better, and nobody else as well."""
        own = self.levels.get(person_id)
        return (
            own is not None
            and own >= MatchLevel.HIGH
            and all(level < own for key, level in self.levels.items() if key != person_id)
        )


class HeardRequests:
    """The latest compared requests; each can be taken once. Used from several threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._held: dict[str, tuple[float, Heard]] = {}

    def add(self, request_id: str, heard: Heard) -> None:
        self.forget_old()
        with self._lock:
            self._held.pop(request_id, None)
            self._held[request_id] = (time.monotonic() + KEPT_SECONDS, heard)
            while len(self._held) > KEPT_REQUESTS:
                del self._held[next(iter(self._held))]

    def take(self, request_id: str) -> Heard | None:
        self.forget_old()
        with self._lock:
            found = self._held.pop(request_id, None)
        return found[1] if found is not None else None

    def forget_old(self) -> None:
        now = time.monotonic()
        with self._lock:
            self._held = {key: held for key, held in self._held.items() if held[0] > now}

    def clear(self) -> None:
        with self._lock:
            self._held.clear()
