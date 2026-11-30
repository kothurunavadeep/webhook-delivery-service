import logging
import time

import redis
from fastapi import Depends, HTTPException

from app.api.deps import get_ingest_user
from app.core.config import settings
from app.models import User

log = logging.getLogger(__name__)
_client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1)


def rate_limit(user: User = Depends(get_ingest_user)) -> User:
    """Fixed-window limiter: N requests per minute per user. Fails open if Redis is down."""
    window = int(time.time() // 60)
    key = f"rl:{user.id}:{window}"
    try:
        count = _client.incr(key)
        if count == 1:
            _client.expire(key, 70)
    except redis.RedisError:
        log.warning("rate limiter unavailable, failing open")
        return user
    if count > settings.rate_limit_per_minute:
        retry_after = 60 - int(time.time() % 60)
        raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": str(retry_after)})
    return user
