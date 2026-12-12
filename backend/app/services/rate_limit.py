"""Limits login attempts per client and email. Held in memory, so it covers one API process."""

import math
import threading
import time
from collections import deque

MAX_TRACKED = 10_000  # above this, expired entries are swept so random emails cannot fill memory


class RateLimiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._attempts: dict[tuple, deque] = {}
        self._lock = threading.Lock()

    def acquire(self, key: tuple, limit: int, window: int) -> int:
        """Records an attempt. Returns 0 if allowed, else the seconds to wait."""
        with self._lock:  # check and record together, so parallel requests cannot slip past
            now = self._clock()
            if len(self._attempts) > MAX_TRACKED:
                self._attempts = {k: v for k, v in self._attempts.items() if v and v[-1] > now - window}
            attempts = self._attempts.setdefault(key, deque())
            while attempts and attempts[0] <= now - window:
                attempts.popleft()
            if len(attempts) >= limit:
                return math.ceil(attempts[0] + window - now)
            attempts.append(now)
            return 0

    def release(self, key: tuple) -> None:
        """Takes back the latest attempt, so that only failures count."""
        with self._lock:
            if self._attempts.get(key):
                self._attempts[key].pop()

    def reset(self, key: tuple) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()


login_limiter = RateLimiter()
