import json
import logging

from app.config import settings
from .redis_client import (
    delete_matching_cache_keys,
    execute_cache_command,
    redis_client,
)


# Create logger to track Redis cache operations and errors
logger = logging.getLogger(__name__)


def get_cached_admin_users(page: int, page_size: int) -> dict | None:
    key = f"users:admin:{page}:{page_size}"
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
        logger.warning("Invalid cached admin user list | key=%s", key)
        return None
    if not isinstance(result, dict):
        logger.warning("Invalid cached admin user list | key=%s", key)
        return None
    logger.info("CACHE HIT | key=%s", key)
    return result


def set_cached_admin_users(page: int, page_size: int, users: dict) -> None:
    key = f"users:admin:{page}:{page_size}"
    try:
        serialized_users = json.dumps(users)
    except TypeError as error:
        logger.warning("Redis cache write failed | key=%s | error=%s", key, error)
        return
    result = execute_cache_command(
        key,
        "write",
        lambda: redis_client.setex(
            key,
            settings.REDIS_TTL,
            serialized_users,
        ),
    )
    if result is not None:
        logger.info("CACHE SET | key=%s", key)


def delete_cached_admin_users() -> None:
    delete_matching_cache_keys("users:admin:*")


# Used to get all users from Redis cache.
# Returns None if cache does not exist or contains invalid data.
def get_cached_users() -> list[dict] | None:
    key = "users:all"

    try:
        cached_data = execute_cache_command(
            key,
            "read",
            lambda: redis_client.get(key),
        )
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        users = json.loads(cached_data)
        if not isinstance(users, list):
            logger.warning("Invalid cached user list | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        return users

    except (ValueError, TypeError) as error:
        logger.warning("Redis cache read failed | key=%s | error=%s", key, error)
        return None


# Used to store all users in Redis cache with an expiration time (TTL).
def set_cached_users(users: list[dict]) -> None:
    key = "users:all"

    try:
        serialized_users = json.dumps(users)
    except TypeError as error:
        logger.warning("Redis cache write failed | key=%s | error=%s", key, error)
        return

    result = execute_cache_command(
        key,
        "write",
        lambda: redis_client.setex(key, settings.REDIS_TTL, serialized_users),
    )
    if result is not None:
        logger.info("CACHE SET | key=%s", key)


# Used to get a specific user from Redis cache using user_id.
# Returns None if the user is not cached or cached data is invalid.
def get_cached_user(user_id: int) -> dict | None:
    key = f"user:{user_id}"

    try:
        cached_data = execute_cache_command(
            key,
            "read",
            lambda: redis_client.get(key),
        )
        if cached_data is None:
            logger.info("CACHE MISS | key=%s", key)
            return None

        user = json.loads(cached_data)
        if not isinstance(user, dict):
            logger.warning("Invalid cached user | key=%s", key)
            return None

        logger.info("CACHE HIT | key=%s", key)
        return user

    except (ValueError, TypeError) as error:
        logger.warning("Redis cache read failed | key=%s | error=%s", key, error)
        return None


# Used to store a specific user's data in Redis cache with an expiration time (TTL).
def set_cached_user(user_id: int, user: dict) -> None:
    key = f"user:{user_id}"

    try:
        serialized_user = json.dumps(user)
    except TypeError as error:
        logger.warning("Redis cache write failed | key=%s | error=%s", key, error)
        return

    result = execute_cache_command(
        key,
        "write",
        lambda: redis_client.setex(key, settings.REDIS_TTL, serialized_user),
    )
    if result is not None:
        logger.info("CACHE SET | key=%s", key)


# Used to delete a specific user's cache and the all-users cache.
# Called when user data is updated or deleted to prevent stale cache data.
def delete_cached_user(user_id: int) -> None:
    user_key = f"user:{user_id}"
    users_key = "users:all"

    result = execute_cache_command(
        f"{user_key},{users_key}",
        "deletion",
        lambda: redis_client.delete(user_key, users_key),
    )
    if result is not None:
        logger.info(
            "CACHE DELETE | keys=%s,%s",
            user_key,
            users_key,
        )
    delete_cached_admin_users()