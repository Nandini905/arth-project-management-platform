import json
import logging
from functools import lru_cache

import redis
from fastapi.encoders import jsonable_encoder

from app.core.config import get_settings

logger = logging.getLogger("app.cache")


@lru_cache
def redis_client():
    url = get_settings().redis_url
    if not url:
        return None
    try:
        return redis.Redis.from_url(url, decode_responses=True, socket_timeout=1, socket_connect_timeout=1)
    except (redis.RedisError, ValueError):
        logger.warning("Cache configuration unavailable; using the database")
        return None


def read(key):
    client = redis_client()
    if client:
        try:
            value = client.get(key)
            return json.loads(value) if value else None
        except (redis.RedisError, ValueError):
            logger.warning("Cache read unavailable")
    return None


def write(key, data):
    client = redis_client()
    if client:
        try:
            client.setex(key, 30, json.dumps(jsonable_encoder(data)))
        except (redis.RedisError, ValueError):
            logger.warning("Cache write unavailable")
