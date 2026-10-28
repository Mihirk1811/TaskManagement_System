import logging

import redis

from app.config import settings


logger = logging.getLogger(__name__)

redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


def check_redis_connection() -> bool:
    try:
        redis_client.ping()
        logger.info("Redis connected successfully")
        return True

    except redis.RedisError as error:
        logger.warning("Redis unavailable: %s", error)
        return False