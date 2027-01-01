"""How sure a voice request is, in the Owner's points (WP-23; DL-296).

Policy version ``speaker-2``. Engineering starting values, not measured in this home (OD-16); a
new version is a new decision.

- Low is 20 points, Moderate 30, High 40 and Very High 50: for how well a voice matched, and for
  how reliable its Person called a device.
- The result is the average of what identifies the Person themself (their voice) and their best
  device in the Room. More devices there never lower it.
- It is never surer than what identifies the Person: devices can be handed over.
- One kind alone is Moderate at most, and a Low voice match alone is nobody.
- A device elsewhere takes one level, and only when it is at least as reliable as the best one in
  the Room. One called Low is often elsewhere and takes nothing.

This averages, which the Identity Fusion Function never does (DL-38); it is for voice requests
only.
"""

from __future__ import annotations

from .security_levels import BAND_HIGH, BAND_LOW, BAND_MODERATE, BAND_VERY_HIGH

POINTS = {BAND_LOW: 20, BAND_MODERATE: 30, BAND_HIGH: 40, BAND_VERY_HIGH: 50}
_LEVEL = 10
_LOW, _ALONE = POINTS[BAND_LOW], POINTS[BAND_MODERATE]


def points(band: str | None, *, fewer: int = 0) -> int:
    """The points of a level, ``fewer`` levels down; 0 when nothing is left that counts."""
    left = POINTS.get(band or "", 0) - fewer * _LEVEL
    return left if left >= _LOW else 0


def request_level(voice: int, here: int, elsewhere: int = 0) -> str | None:
    """How sure it is, from the points of the voice and of the best device here and elsewhere."""
    if voice and here:
        # Never less than the voice alone gives: a device that is there doesn't speak against it.
        reached = max(min(voice, _ALONE), min(voice, (voice + here) // 2))
    elif voice == _LOW:
        return None
    else:
        reached = min(voice or here, _ALONE)
    if elsewhere > _LOW and elsewhere >= here:
        reached -= _LEVEL
    return max(
        (band for band, needed in POINTS.items() if reached >= needed),
        key=POINTS.__getitem__,
        default=None,
    )
