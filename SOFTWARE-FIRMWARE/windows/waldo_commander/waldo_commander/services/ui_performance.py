"""Small rate-control helpers for high-frequency UI data sources."""

from __future__ import annotations

import math


SCENE_STATUS_UPDATE_HZ = 25.0
SCENE_RENDER_FPS = 30


class SceneUpdateThrottle:
    """Limit status-driven 3D updates while keeping the newest robot pose.

    The status consumer continues to process every controller packet. Call
    :meth:`should_update` only at the point where the scene would be written;
    skipped ticks are coalesced because the next call reads the newest status.
    """

    def __init__(self, max_hz: float = SCENE_STATUS_UPDATE_HZ) -> None:
        if not math.isfinite(max_hz) or max_hz <= 0.0:
            raise ValueError("max_hz must be a finite positive number")
        self._minimum_interval = 1.0 / max_hz
        self._last_update = float("-inf")

    def should_update(self, now: float) -> bool:
        """Return whether a scene update is due at monotonic time ``now``."""
        if not math.isfinite(now):
            raise ValueError("now must be finite monotonic time")
        # Binary float cadence can represent 20 ms status timestamps a few
        # ulps below an exact 40 ms scene interval (e.g. 0.06 - 0.02).
        if now - self._last_update + 1e-12 < self._minimum_interval:
            return False
        self._last_update = now
        return True

    def reset(self) -> None:
        """Allow the next status sample to update immediately."""
        self._last_update = float("-inf")
