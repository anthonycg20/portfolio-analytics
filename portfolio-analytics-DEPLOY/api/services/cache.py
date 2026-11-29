"""In-memory TTL cache for serverless functions (lost on cold start)."""

import functools
import time

_CACHE = {}


def cache_clear():
    _CACHE.clear()


def ttl_cache(ttl_seconds: int):
    """Cache results by (function, positional args, keyword args) for ttl_seconds."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if ttl_seconds <= 0:
                return func(*args, **kwargs)
            key = (func, repr(args), repr(sorted(kwargs.items())))
            now = time.monotonic()
            entry = _CACHE.get(key)
            if entry is not None and entry[0] > now:
                return entry[1]
            value = func(*args, **kwargs)
            _CACHE[key] = (now + ttl_seconds, value)
            return value
        return wrapper
    return decorator
