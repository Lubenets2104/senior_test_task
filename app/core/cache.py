from functools import wraps
from typing import Any, Callable, TypeVar

from cachetools import TTLCache

from app.core.config import settings

F = TypeVar("F", bound=Callable[..., Any])

# In-memory cache with TTL
_cache: TTLCache[str, Any] = TTLCache(maxsize=1000, ttl=settings.cache_ttl_seconds)


def get_cache() -> TTLCache[str, Any]:
    return _cache


def cache_key(*args: Any, **kwargs: Any) -> str:
    """Generate cache key from arguments."""
    key_parts = [str(arg) for arg in args]
    key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
    return ":".join(key_parts)


def cached(prefix: str, ttl: int | None = None) -> Callable[[F], F]:
    """Decorator for caching function results."""

    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            key = f"{prefix}:{cache_key(*args[1:], **kwargs)}"  # Skip 'self' or 'cls'
            if key in _cache:
                return _cache[key]
            result = await func(*args, **kwargs)
            _cache[key] = result
            return result

        return wrapper  # type: ignore

    return decorator


def invalidate_cache(prefix: str) -> None:
    """Invalidate all cache entries with given prefix."""
    keys_to_delete = [k for k in _cache.keys() if k.startswith(prefix)]
    for key in keys_to_delete:
        del _cache[key]
