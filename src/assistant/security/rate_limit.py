"""Fixed-window rate limiters for local (in-memory) and multi-replica (Redis) deployments."""
from __future__ import annotations

import threading
from time import monotonic

from src.assistant.config.settings import LOGIN_LIMIT, LOGIN_WINDOW_SECONDS, redis_url


class MemoryRateLimiter:
    def __init__(self, limit: int = LOGIN_LIMIT, window_seconds: int = LOGIN_WINDOW_SECONDS):
        self.limit = limit
        self.window_seconds = window_seconds
        self._windows: dict[str, tuple[float, int]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = monotonic()
        with self._lock:
            start, count = self._windows.get(key, (0.0, 0))
            if now - start >= self.window_seconds:
                start, count = now, 0
            if count >= self.limit:
                self._windows[key] = (start, count)
                return False
            self._windows[key] = (start, count + 1)
            return True


class RedisRateLimiter:
    """Shared fixed-window rate limiter backed by a redis-py client."""

    def __init__(self, client, limit: int = LOGIN_LIMIT, window_seconds: int = LOGIN_WINDOW_SECONDS):
        self.client = client
        self.limit = limit
        self.window_seconds = window_seconds

    def allow(self, key: str) -> bool:
        redis_key = f"assistant:ratelimit:{key}"
        count = int(self.client.incr(redis_key))
        if count == 1:
            self.client.expire(redis_key, self.window_seconds)
        return count <= self.limit


def create_rate_limiter(
    limit: int = LOGIN_LIMIT,
    window_seconds: int = LOGIN_WINDOW_SECONDS,
) -> MemoryRateLimiter | RedisRateLimiter:
    url = redis_url()
    if url:
        import redis

        return RedisRateLimiter(redis.Redis.from_url(url), limit=limit, window_seconds=window_seconds)
    return MemoryRateLimiter(limit=limit, window_seconds=window_seconds)
