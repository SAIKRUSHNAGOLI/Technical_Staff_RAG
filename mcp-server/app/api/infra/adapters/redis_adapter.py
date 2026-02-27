import json
import logging

from redis.asyncio import Redis

__all__ = [
    "RedisAdapter",
]


class RedisAdapter:
    """
    Redisアダプター

    汎用的なキャッシュ管理を担当
    - キー・バリュー形式でのデータキャッシュ
    - TTL（有効期限）の設定が可能
    - JSON形式でのデータ保存

    使用例:
    - await redis.get("patent:JP2021-123456")
    - await redis.set("user:12345", user_data)
    - await redis.delete("config:app_settings")
    """

    def __init__(self, redis_client: Redis | None = None):
        """
        コンストラクタ

        Args:
            redis_client: Redis接続インスタンス
        """
        self._redis = redis_client
        self._logger = logging.getLogger(self.__class__.__name__)

    async def get(self, key: str) -> dict | None:
        """
        キャッシュからデータを取得する

        Args:
            key: キャッシュキー

        Returns:
            データ（dict形式）、存在しない場合はNone
        """

        if not self._redis:
            self._logger.warning("キャッシュサーバーが利用できません")
            return None

        try:
            data = await self._redis.get(key)
            if data:
                self._logger.info(f"キャッシュヒット: {key}")
                return json.loads(data)

            self._logger.debug(f"キャッシュミス: {key}")
            return None
        except Exception as e:
            self._logger.error(f"キャッシュ取得エラー ({key}): {str(e)}")
            return None

    async def set(
        self,
        key: str,
        data: dict,
        ttl: int = 604800,  # 7日間（秒）
    ) -> bool:
        """
        データをキャッシュに保存する

        Args:
            key: キャッシュキー
            data: 保存するデータ（dict形式）
            ttl: 有効期限（秒）、デフォルト7日間

        Returns:
            True: 保存成功, False: 保存失敗
        """

        if not self._redis:
            self._logger.warning("キャッシュサーバーが利用できません")
            return False

        try:
            data_json = json.dumps(data, ensure_ascii=False)
            await self._redis.setex(key, ttl, data_json)
            self._logger.info(f"キャッシュに保存: {key} (TTL: {ttl}秒)")
            return True
        except Exception as e:
            self._logger.error(f"キャッシュ保存エラー ({key}): {str(e)}")
            return False

    async def delete(self, key: str) -> bool:
        """
        キャッシュからデータを削除する

        Args:
            key: キャッシュキー

        Returns:
            True: 削除成功, False: 削除失敗
        """

        if not self._redis:
            self._logger.warning("キャッシュサーバーが利用できません")
            return False

        try:
            result = await self._redis.delete(key)
            if result > 0:
                self._logger.info(f"キャッシュから削除: {key}")
                return True
            else:
                self._logger.debug(f"削除対象が存在しません: {key}")
                return False

        except Exception as e:
            self._logger.error(f"キャッシュ削除エラー ({key}): {str(e)}")
            return False

    async def exists(self, key: str) -> bool:
        """
        キャッシュにデータが存在するかをチェックする

        Args:
            key: キャッシュキー

        Returns:
            True: 存在する, False: 存在しない
        """

        if not self._redis:
            return False

        try:
            result = await self._redis.exists(key)
            return result > 0
        except Exception as e:
            self._logger.error(f"キャッシュ存在チェックエラー ({key}): {str(e)}")
            return False
