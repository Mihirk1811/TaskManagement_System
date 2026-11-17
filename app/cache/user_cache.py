import json
import logging

from redis.exceptions import RedisError

from app.config import settings
from .redis_client import redis_client


# Create logger to track Redis cache operations and errors
logger = logging.getLogger(__name__)


# Used to get all users from Redis cache.
# Returns None if cache does not exist or contains invalid data.
def get_cached_users() -> list[dict] | None:
    key = "users:all"

    try:
        cached_data = redis_client.get(key)
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        users = json.loads(cached_data)
        if not isinstance(users, list):
            logger.warning("Invalid cached user list | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        return users

    except (RedisError, ValueError, TypeError):
        logger.exception("Redis cache read failed | key=%s", key)
        return None


# Used to store all users in Redis cache with an expiration time (TTL).
def set_cached_users(users: list[dict]) -> None:
    key = "users:all"

    try:
        redis_client.setex(key, settings.REDIS_TTL, json.dumps(users))
        logger.info("CACHE SET | key=%s", key)
    except (RedisError, TypeError):
        logger.exception("Redis cache write failed | key=%s", key)


# Used to get a specific user from Redis cache using user_id.
# Returns None if the user is not cached or cached data is invalid.
def get_cached_user(user_id: int) -> dict | None:
    key = f"user:{user_id}"

    try:
        cached_data = redis_client.get(key)
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        user = json.loads(cached_data)
        if not isinstance(user, dict):
            logger.warning("Invalid cached user | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        return user

    except (RedisError, ValueError, TypeError):
        logger.exception("Redis cache read failed | key=%s", key)
        return None


# Used to store a specific user's data in Redis cache with an expiration time (TTL).
def set_cached_user(user_id: int, user: dict) -> None:
    key = f"user:{user_id}"

    try:
        redis_client.setex(key, settings.REDIS_TTL, json.dumps(user))
        logger.info("CACHE SET | key=%s", key)
    except (RedisError, TypeError):
        logger.exception("Redis cache write failed | key=%s", key)


# Used to delete a specific user's cache and the all-users cache.
# Called when user data is updated or deleted to prevent stale cache data.
def delete_cached_user(user_id: int) -> None:
    user_key = f"user:{user_id}"
    users_key = "users:all"

    try:
        redis_client.delete(user_key, users_key)
        logger.info(
            "CACHE DELETE | keys=%s,%s",
            user_key,
            users_key,
        )
    except RedisError:
        logger.exception(
            "Redis cache deletion failed | keys=%s,%s",
            user_key,
            users_key,
        )