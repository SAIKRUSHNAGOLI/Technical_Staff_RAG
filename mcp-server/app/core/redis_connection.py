import logging

import redis.asyncio as redis
from redis.asyncio import Redis

from app.core.config import settings

__all__ = [
    "RedisConnection",
    "redis_connection",
]


class RedisConnection:
    """
    Redis接続管理クラス

    責務:
    - Redis接続の確立と切断
    - 接続状態の管理
    - FastAPIのlifespanイベントとの統合
    """

    def __init__(self):
        """
        コンストラクタ

        接続は明示的にconnect()を呼び出すまで確立されません。
        """
        self._client: Redis | None = None
        self._logger = logging.getLogger(self.__class__.__name__)

    async def connect(self) -> None:
        """
        Redis接続を確立する

        設定からRedis URLを取得し、接続を確立します。
        接続テスト（ping）も実行します。

        Raises:
            Exception: Redis接続に失敗した場合
        """

        if not settings.REDIS_URL:
            self._logger.info("Redis URL not configured, skipping connection")
            return

        if self._client is not None:
            self._logger.warning("Redis client already connected")
            return

        try:
            self._client = redis.from_url(
                settings.REDIS_URL,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB,
                max_connections=settings.REDIS_MAX_CONNECTIONS,
                decode_responses=True,
            )
            # 接続テスト
            await self._client.ping()
            self._logger.info(f"Redis connected successfully (db={settings.REDIS_DB})")
        except Exception as e:
            self._logger.error(f"Redis connection failed: {e}")
            self._client = None
            raise

    async def disconnect(self) -> None:
        """
        Redis接続を切断する

        接続が確立されている場合のみ切断を実行します。
        """

        if self._client is None:
            self._logger.debug("Redis client not connected, skipping disconnect")
            return

        try:
            await self._client.aclose()
            self._logger.info("Redis connection closed")
        except Exception as e:
            self._logger.error(f"Redis disconnect error: {{ {e} }}")
        finally:
            self._client = None

    @property
    def client(self) -> Redis | None:
        """
        Redis接続を取得する

        Returns:
            接続インスタンス
        """
        return self._client

    @property
    def is_connected(self) -> bool:
        """
        接続状態を確認する

        Returns:
            True: 接続されている, False: 接続されていない
        """
        return self._client is not None


# グローバルインスタンス（アプリケーション全体で1つ）
redis_connection = RedisConnection()
