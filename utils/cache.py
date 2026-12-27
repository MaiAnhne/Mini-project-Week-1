import logging
import os
from functools import lru_cache

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

logger = logging.getLogger("auth_api.cache")


@lru_cache
def client():
    url = os.getenv("REDIS_URL")
    if url:
        return redis.from_url(url, decode_responses=True, socket_timeout=1,
                              socket_connect_timeout=1, retry=Retry(NoBackoff(), 0))


def call(method, *args, **kwargs):
    try:
        connection = client()
        if connection is not None:
            return getattr(connection, method)(*args, **kwargs)
    except redis.RedisError:
        logger.warning("Redis %s failed, using SQL", method)
    return None
