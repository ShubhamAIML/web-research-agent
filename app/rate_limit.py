import math
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """In-memory per-key sliding-window rate limiter."""

    def __init__(self, max_requests: int = 5, window_seconds: int = 3600):
        self.max_requests = max(1, int(max_requests))
        self.window_seconds = max(1, int(window_seconds))
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check_and_record(self, key: str) -> tuple[bool, int, int]:
        """Return (allowed, remaining, retry_after_seconds)."""
        now = time.monotonic()
        bucket = self._hits[key]
        self._prune(bucket, now)

        if len(bucket) >= self.max_requests:
            retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
            return False, 0, retry_after

        bucket.append(now)
        remaining = max(0, self.max_requests - len(bucket))
        return True, remaining, 0

    def peek_remaining(self, key: str) -> int:
        now = time.monotonic()
        bucket = self._hits.get(key)
        if not bucket:
            return self.max_requests
        self._prune(bucket, now)
        return max(0, self.max_requests - len(bucket))

    def reset(self) -> None:
        self._hits.clear()
