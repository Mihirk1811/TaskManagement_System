import logging
import threading
import time
from collections.abc import Callable
from typing import TypeVar

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

from app.config import settings


logger = logging.getLogger(__name__)

_redis_failure_lock = threading.Lock()
_redis_unavailable_until = 0.0
_REDIS_FAILURE_COOLDOWN_SECONDS = 5
_Result = TypeVar("_Result")

redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=0.25,
    socket_timeout=0.25,
    retry=Retry(NoBackoff(), retries=0),
)


def redis_cache_available() -> bool:
    with _redis_failure_lock:
        return time.monotonic() >= _redis_unavailable_until


def mark_redis_unavailable() -> None:
    global _redis_unavailable_until

    with _redis_failure_lock:
        _redis_unavailable_until = (
            time.monotonic() + _REDIS_FAILURE_COOLDOWN_SECONDS
        )


def mark_redis_available() -> None:
    global _redis_unavailable_until

    with _redis_failure_lock:
        _redis_unavailable_until = 0.0


def execute_cache_command(
    key: str,
    action: str,
    command: Callable[[], _Result],
) -> _Result | None:
    if not redis_cache_available():
        return None

    try:
        result = command()
    except redis.RedisError as error:
        mark_redis_unavailable()
        logger.warning(
            "Redis cache %s failed | key=%s | error=%s",
            action,
            key,
            error,
        )
        return None

    mark_redis_available()
    return result


def delete_matching_cache_keys(pattern: str) -> int:
    def delete_matches() -> int:
        keys = list(redis_client.scan_iter(match=pattern))
        if not keys:
            return 0
        return redis_client.delete(*keys)

    result = execute_cache_command(
        pattern,
        "deletion",
        delete_matches,
    )
    if result is not None:
        logger.info("CACHE DELETE | pattern=%s | keys=%s", pattern, result)
    return result or 0


def check_redis_connection() -> bool:
    try:
        redis_client.ping()
        mark_redis_available()
        logger.info("Redis connected successfully")
        return True

    except redis.RedisError as error:
        mark_redis_unavailable()
        logger.warning("Redis unavailable: %s", error)
        return False