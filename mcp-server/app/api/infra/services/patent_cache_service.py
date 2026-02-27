import logging

from app.api.infra.adapters import RedisAdapter
from app.decorators.access_control import private

__all__ = [
    "PatentCacheService",
]


class PatentCacheService:
    """
    特許キャッシュサービス

    特許データのキャッシュ管理を担当
    - 特許番号からキャッシュキーを生成
    - RedisAdapterを使用してキャッシュ操作を実行
    """

    def __init__(self, redis_adapter: RedisAdapter | None = None):
        """
        コンストラクタ

        Args:
            redis_adapter: Redisアダプター
        """
        self._redis = redis_adapter
        self._logger = logging.getLogger(self.__class__.__name__)

    async def get_patent(self, patent_number: str) -> dict | None:
        """
        特許データをキャッシュから取得する

        Args:
            patent_number: 特許番号

        Returns:
            特許データ（dict形式）、存在しない場合はNone
        """

        if not self._redis:
            self._logger.debug("キャッシュサーバーが利用できません")
            return None

        key = self._build_key(patent_number)
        return await self._redis.get(key)

    async def set_patent(
        self,
        patent_number: str,
        patent_data: dict,
        ttl: int = 604800,  # 7日間（秒）
    ) -> bool:
        """
        特許データをキャッシュに保存する

        Args:
            patent_number: 特許番号
            patent_data: 特許データ（dict形式）
            ttl: 有効期限（秒）、デフォルト7日間

        Returns:
            True: 保存成功, False: 保存失敗
        """

        if not self._redis:
            self._logger.debug("キャッシュサーバーが利用できません")
            return False

        key = self._build_key(patent_number)
        return await self._redis.set(key, patent_data, ttl)

    async def delete_patent(self, patent_number: str) -> bool:
        """
        特許データをキャッシュから削除する

        Args:
            patent_number: 特許番号

        Returns:
            True: 削除成功, False: 削除失敗
        """

        if not self._redis:
            self._logger.debug("キャッシュサーバーが利用できません")
            return False

        key = self._build_key(patent_number)
        return await self._redis.delete(key)

    async def exists_patent(self, patent_number: str) -> bool:
        """
        特許データがキャッシュに存在するかをチェックする

        Args:
            patent_number: 特許番号

        Returns:
            True: 存在する, False: 存在しない
        """

        if not self._redis:
            return False

        key = self._build_key(patent_number)
        return await self._redis.exists(key)

    @private
    def _build_key(self, patent_number: str) -> str:
        """
        特許データ用のキャッシュキーを生成する

        キー形式: patent:{patent_number}

        Args:
            patent_number: 特許番号

        Returns:
            キャッシュキー（patent:{patent_number}形式）
        """
        return f"patent:{patent_number}"
