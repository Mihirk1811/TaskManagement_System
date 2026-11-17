import json
import logging

from redis.exceptions import RedisError

from app.config import settings
from .redis_client import redis_client


logger = logging.getLogger(__name__)


# ==========================================
# GET TASK FROM REDIS
# ==========================================

def get_cached_task(
    user_id: int,
    task_id: int,
):

    key = f"task:{user_id}:{task_id}"

    try:
        cached_data = redis_client.get(key)

        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)

        return json.loads(cached_data)

    except (RedisError, ValueError, TypeError):
        logger.exception(
            "Redis cache read failed | key=%s",
            key
        )
        return None


# ==========================================
# STORE TASK IN REDIS
# ==========================================

def set_cached_task(
    user_id: int,
    task_id: int,
    task_data: dict,
):

    key = f"task:{user_id}:{task_id}"

    try:
        redis_client.setex(
            key,
            settings.REDIS_TTL,
            json.dumps(task_data),
        )

        logger.info("CACHE SET | key=%s", key)

    except RedisError:
        logger.exception(
            "Redis cache write failed | key=%s",
            key
        )


# ==========================================
# DELETE TASK FROM REDIS
# ==========================================

def delete_cached_task(
    user_id: int,
    task_id: int,
):

    key = f"task:{user_id}:{task_id}"

    try:
        redis_client.delete(key)

        logger.info("CACHE DELETE | key=%s", key)

    except RedisError:
        logger.exception(
            "Redis cache deletion failed | key=%s",
            key
        )
