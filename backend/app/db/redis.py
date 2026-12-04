from redis import Redis

from backend.app.core.config import settings

redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

def get_redis_client() -> Redis:
    return redis_client