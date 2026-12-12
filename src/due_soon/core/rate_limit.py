"""In-memory rate limiting. It covers one app process, which is how DUE-SOON runs."""

import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock


class RateLimiter:
    """Allows at most `limit` attempts per `window_seconds` for each key (for example an IP)."""

    def __init__(
        self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def hit(self, key: str) -> float | None:
        """Count an attempt. Returns None if allowed, otherwise the seconds to wait."""
        now = self._clock()
        with self._lock:
            attempts = self._attempts[key]
            while attempts and attempts[0] <= now - self.window_seconds:
                attempts.popleft()
            if len(attempts) >= self.limit:
                return attempts[0] + self.window_seconds - now
            attempts.append(now)
            return None
