import json
import logging
import hashlib

from app.config import settings
from .redis_client import (
    delete_matching_cache_keys,
    execute_cache_command,
    redis_client,
)


# Create logger to track Redis cache operations and errors
logger = logging.getLogger(__name__)


def _task_list_key(
    *,
    user_id: int | None,
    scope: str,
    page: int,
    page_size: int,
    owner_id: int | None = None,
) -> str:
    cache_data = (
        f"{user_id}:{scope}:{owner_id}:{page}:{page_size}"
    )
    cache_hash = hashlib.sha256(cache_data.encode("utf-8")).hexdigest()
    return f"task:list:{cache_hash}"


def get_cached_task_list(
    *,
    user_id: int | None,
    scope: str,
    page: int,
    page_size: int,
    owner_id: int | None = None,
) -> dict | None:
    key = _task_list_key(
        user_id=user_id,
        scope=scope,
        page=page,
        page_size=page_size,
        owner_id=owner_id,
    )
    cached_data = execute_cache_command(
        key,
        "read",
        lambda: redis_client.get(key),
    )
    if cached_data is None:
        logger.info("CACHE MISS | key=%s", key)
        return None
    try:
        result = json.loads(cached_data)
    except (ValueError, TypeError):
        logger.warning("Invalid cached task list | key=%s", key)
        return None
    if not isinstance(result, dict):
        logger.warning("Invalid cached task list | key=%s", key)
        return None
    logger.info("CACHE HIT | key=%s", key)
    return result


def set_cached_task_list(
    *,
    user_id: int | None,
    scope: str,
    page: int,
    page_size: int,
    owner_id: int | None = None,
    task_list_data: dict,
) -> None:
    key = _task_list_key(
        user_id=user_id,
        scope=scope,
        page=page,
        page_size=page_size,
        owner_id=owner_id,
    )
    try:
        serialized_task_list = json.dumps(task_list_data)
    except TypeError as error:
        logger.warning("Redis cache write failed | key=%s | error=%s", key, error)
        return
    result = execute_cache_command(
        key,
        "write",
        lambda: redis_client.setex(
            key,
            settings.REDIS_TTL,
            serialized_task_list,
        ),
    )
    if result is not None:
        logger.info("CACHE SET | key=%s", key)


def delete_cached_task_lists() -> None:
    delete_matching_cache_keys("task:list:*")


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