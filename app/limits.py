"""Simple in-memory rate limit for the public demo.

One counter per client IP. The window is one minute.
Set RATE_LIMIT_PER_MIN=0 to turn it off.
"""

import os
import threading
import time

WINDOW_SECONDS = 60
DEFAULT_LIMIT = 15


def _limit() -> int:
    try:
        return max(0, int(os.getenv("RATE_LIMIT_PER_MIN", str(DEFAULT_LIMIT))))
    except ValueError:
        return DEFAULT_LIMIT


class RateLimiter:
    """Fixed-window counter. Small and good enough for one demo box."""

    def __init__(self, window: int = WINDOW_SECONDS) -> None:
        self.window = window
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        limit = _limit()
        if limit <= 0:
            return True
        now = time.time()
        with self._lock:
            hits = [
                stamp
                for stamp in self._hits.get(key, [])
                if now - stamp < self.window
            ]
            if len(hits) >= limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            if len(self._hits) > 2000:
                self._prune(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _prune(self, now: float) -> None:
        stale = [
            key
            for key, hits in self._hits.items()
            if not hits or now - hits[-1] >= self.window
        ]
        for key in stale:
            self._hits.pop(key, None)


limiter = RateLimiter()
