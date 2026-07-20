"""Simple in-memory rate limiter (sliding window).

For production deployments replace with a Redis-backed implementation.
The limits are driven by env variables per NFR-08.
"""
from collections import defaultdict, deque
from datetime import datetime, timezone
from threading import Lock

from app.config.settings import get_settings
from app.common.errors import RateLimitedError

_settings = get_settings()


class _SlidingWindowLimiter:
    def __init__(self, max_calls: int, window_seconds: int) -> None:
        self._max_calls = max_calls
        self._window = window_seconds
        self._store: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = datetime.now(tz=timezone.utc).timestamp()
        cutoff = now - self._window
        with self._lock:
            dq = self._store[key]
            # Remove expired entries
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self._max_calls:
                raise RateLimitedError()
            dq.append(now)


_login_limiter = _SlidingWindowLimiter(
    max_calls=_settings.login_rate_limit_times,
    window_seconds=_settings.login_rate_limit_seconds,
)

_forgot_limiter = _SlidingWindowLimiter(
    max_calls=_settings.forgot_password_rate_limit_times,
    window_seconds=_settings.forgot_password_rate_limit_seconds,
)


def check_login_rate_limit(key: str) -> None:
    _login_limiter.check(key)


def check_forgot_password_rate_limit(key: str) -> None:
    _forgot_limiter.check(key)
