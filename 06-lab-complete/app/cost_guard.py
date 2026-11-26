"""
Cost guard (tiêu chí 8).

Yêu cầu:
  • Cộng dồn chi phí LLM (tính theo token) vào Redis
  • Tổng chi phí vượt DAILY_BUDGET_USD (hoặc MONTHLY_BUDGET_USD) → HTTP 402
"""

import datetime as dt

import redis
from fastapi import HTTPException

from .config import settings
from .redis_client import get_redis

# Giá USD / 1K tokens (tham khảo gpt-4o-mini)
PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def check_budget() -> None:
    """Gọi TRƯỚC khi gọi LLM. Hết budget → raise HTTPException(status_code=402)."""
    key = _budget_key()
    try:
        value = get_redis().get(key)
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Budget service unavailable") from exc
    if value is not None and int(value) >= _budget_units():
        raise HTTPException(status_code=402, detail="Daily budget exceeded")


def record_cost(input_tokens: int, output_tokens: int) -> float:
    """Gọi SAU khi gọi LLM. Cộng chi phí của request vào tổng, trả về chi phí request."""
    cost = (input_tokens / 1000 * PRICE_INPUT_PER_1K +
            output_tokens / 1000 * PRICE_OUTPUT_PER_1K)
    units = max(1, round(cost * 1_000_000))
    key = _budget_key()
    script = """
    local current = tonumber(redis.call('GET', KEYS[1]) or '0')
    local amount = tonumber(ARGV[1])
    local limit = tonumber(ARGV[2])
    if current + amount > limit then return -1 end
    local total = redis.call('INCRBY', KEYS[1], amount)
    redis.call('EXPIRE', KEYS[1], 172800)
    return total
    """
    try:
        result = get_redis().eval(script, 1, key, units, _budget_units())
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Budget service unavailable") from exc
    if int(result) == -1:
        raise HTTPException(status_code=402, detail="Daily budget exceeded")
    return cost


def _budget_key() -> str:
    return f"agent:budget:{dt.datetime.now(dt.timezone.utc).date().isoformat()}"


def _budget_units() -> int:
    return max(0, round(settings.daily_budget_usd * 1_000_000))
