import json
import logging

from app.config import settings
from .redis_client import execute_cache_command, redis_client


# Create logger to track Redis cache operations and errors
logger = logging.getLogger(__name__)


# Used to retrieve a specific task from Redis cache using user_id and task_id.
# Returns None if the task is not cached or cached data is invalid.
def get_cached_task(
    user_id: int,
    task_id: int,
) -> dict | None:
    key = f"task:{user_id}:{task_id}"

    try:
        cached_data = execute_cache_command(
            key,
            "read",
            lambda: redis_client.get(key),
        )
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        task = json.loads(cached_data)
        if not isinstance(task, dict):
            logger.warning("Invalid cached task | key=%s", key)
            return None

        return task

    except (ValueError, TypeError) as error:
        logger.warning("Redis cache read failed | key=%s | error=%s", key, error)
        return None


# Used to store a specific task in Redis cache with an expiration time (TTL).
def set_cached_task(
    user_id: int,
    task_id: int,
    task_data: dict,
) -> None:
    key = f"task:{user_id}:{task_id}"

    try:
        serialized_task = json.dumps(task_data)
    except TypeError as error:
        logger.warning("Redis cache write failed | key=%s | error=%s", key, error)
        return

    result = execute_cache_command(
        key,
        "write",
        lambda: redis_client.setex(key, settings.REDIS_TTL, serialized_task),
    )
    if result is not None:
        logger.info("CACHE SET | key=%s", key)


# Used to delete a specific task from Redis cache when the task is updated or deleted.
# Prevents outdated task data from being returned from the cache.
def delete_cached_task(
    user_id: int,
    task_id: int,
) -> None:
    key = f"task:{user_id}:{task_id}"

    result = execute_cache_command(
        key,
        "deletion",
        lambda: redis_client.delete(key),
    )
    if result is not None:
        logger.info("CACHE DELETE | key=%s", key)