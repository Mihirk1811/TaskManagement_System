import json
import logging

from redis.exceptions import RedisError

from app.config import settings
from .redis_client import redis_client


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
        cached_data = redis_client.get(key)
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        task = json.loads(cached_data)
        if not isinstance(task, dict):
            logger.warning("Invalid cached task | key=%s", key)
            return None

        return task

    except (RedisError, ValueError, TypeError):
        logger.exception("Redis cache read failed | key=%s", key)
        return None


# Used to store a specific task in Redis cache with an expiration time (TTL).
def set_cached_task(
    user_id: int,
    task_id: int,
    task_data: dict,
) -> None:
    key = f"task:{user_id}:{task_id}"

    try:
        redis_client.setex(
            key,
            settings.REDIS_TTL,
            json.dumps(task_data),
        )
        logger.info("CACHE SET | key=%s", key)
    except (RedisError, TypeError):
        logger.exception("Redis cache write failed | key=%s", key)


# Used to delete a specific task from Redis cache when the task is updated or deleted.
# Prevents outdated task data from being returned from the cache.
def delete_cached_task(
    user_id: int,
    task_id: int,
) -> None:
    key = f"task:{user_id}:{task_id}"

    try:
        redis_client.delete(key)
        logger.info("CACHE DELETE | key=%s", key)
    except RedisError:
        logger.exception("Redis cache deletion failed | key=%s", key)