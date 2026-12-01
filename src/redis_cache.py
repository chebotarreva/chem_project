import json
import logging

from redis import Redis
from redis.exceptions import RedisError

from src.config import settings

logger = logging.getLogger(__name__)
SEARCH_GENERATION = "cache:search-generation"


class RedisCache:
    def __init__(self):
        self.client = Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1
        )

    def health_check(self) -> bool:
        try:
            return bool(self.client.ping())
        except RedisError:
            return False

    def search_key(self, substructure: str) -> str | None:
        try:
            generation = self.client.get(SEARCH_GENERATION) or b"0"
            return f"search:{generation.decode()}:{substructure}"
        except RedisError:
            return None

    def invalidate_search(self) -> bool:
        try:
            # поиск, начатый до изменения базы, сохранит результат под старым ключом
            self.client.incr(SEARCH_GENERATION)
            return True
        except RedisError:
            logger.debug("не удалось обновить кеш поиска", exc_info=True)
            return False

    def get(self, key: str) -> dict | None:
        try:
            data = self.client.get(key)
            if data is not None:
                result = json.loads(data)
                if isinstance(result, dict):
                    return result
        except (RedisError, ValueError):
            logger.debug("не удалось прочитать кеш для ключа %s", key, exc_info=True)
        return None

    def set(self, key: str, value: dict, ttl: int) -> None:
        try:
            self.client.setex(key, ttl, json.dumps(value))
        except RedisError:
            logger.debug("не удалось сохранить кеш для ключа %s", key, exc_info=True)

    def clear(self, *patterns: str) -> bool:
        try:
            for pattern in patterns:
                keys = list(self.client.scan_iter(match=pattern))
                if keys:
                    self.client.delete(*keys)
            return True
        except RedisError:
            logger.debug("не удалось очистить кеш", exc_info=True)
            return False


cache = RedisCache()
