"""
Rate limiting (tiêu chí 7).

Yêu cầu:
  • Mỗi API key tối đa RATE_LIMIT_PER_MINUTE request trong 60 giây (sliding window)
  • Vượt giới hạn → HTTP 429, nên kèm header Retry-After
  • State lưu trong Redis để mọi worker / instance dùng chung và vẫn còn sau khi
    restart agent (script chấm sẽ restart agent để kiểm tra)
"""
import hashlib
import time
import uuid

import redis
from fastapi import HTTPException

from .config import settings
from .redis_client import get_redis


_WINDOW_SECONDS = 60
_LIMIT_SCRIPT = """
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now - window)
local count = redis.call('ZCARD', KEYS[1])
if count >= limit then
  local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
  local retry = window
  if oldest[2] then retry = math.max(1, math.ceil(tonumber(oldest[2]) + window - now)) end
  return {0, retry}
end
redis.call('ZADD', KEYS[1], now, member)
redis.call('EXPIRE', KEYS[1], window + 5)
return {1, 0}
"""


def check_rate_limit(key: str) -> None:
    identifier = hashlib.sha256(key.encode("utf-8")).hexdigest()
    redis_key = f"agent:rate:{identifier}"
    now = time.time()
    try:
        allowed, retry_after = get_redis().eval(
            _LIMIT_SCRIPT,
            1,
            redis_key,
            now,
            _WINDOW_SECONDS,
            settings.rate_limit_per_minute,
            f"{now}:{uuid.uuid4().hex}",
        )
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Rate limiter unavailable") from exc
    if int(allowed) != 1:
        retry_after = max(1, int(retry_after))
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )
