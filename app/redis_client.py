from redis.asyncio import Redis
from app.config import settings

redis_client = Redis.from_url(settings.redis_url, decode_responses=True)

async def redis_increment(key: str, window_seconds: int = 60) -> int | None:
    try:
        value = await redis_client.incr(key)
        if value == 1:
            await redis_client.expire(key, window_seconds)
        return value
    except Exception:
        return None

async def close_redis() -> None:
    try:
        await redis_client.aclose()
    except Exception:
        pass
