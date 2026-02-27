import json
from unittest.mock import AsyncMock

import pytest

from app.api.infra.adapters import RedisAdapter


class TestRedisAdapter:
    """
    テストクラス（RedisAdapter）

    テスト内容:
    - 汎用的なキャッシュの取得・保存・削除・存在チェック
    - Redisが利用できない場合の動作
    - エラーハンドリング
    """

    @pytest.mark.asyncio
    async def test_get_success(self) -> None:
        """
        正常系-データ取得成功

        Verifies that:
            - Redisからデータを正しく取得できること
            - JSON形式でデータが返されること
        """
        # Arrange
        mock_redis = AsyncMock()
        test_data = {
            "id": "test-123",
            "name": "テストデータ",
            "value": 42,
        }
        mock_redis.get.return_value = json.dumps(test_data, ensure_ascii=False)

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.get("test:key:123")

        # Assert
        assert result is not None
        assert result["id"] == "test-123"
        assert result["name"] == "テストデータ"
        assert result["value"] == 42
        mock_redis.get.assert_called_once_with("test:key:123")

    @pytest.mark.asyncio
    async def test_get_not_found(self) -> None:
        """
        正常系-データ未存在

        Verifies that:
            - 存在しないキーの場合、Noneが返されること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.get.return_value = None

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.get("nonexistent:key")

        # Assert
        assert result is None
        mock_redis.get.assert_called_once_with("nonexistent:key")

    @pytest.mark.asyncio
    async def test_get_no_redis(self) -> None:
        """
        異常系-Redis接続なし

        Verifies that:
            - Redisが利用できない場合、Noneが返されること
        """
        # Arrange
        adapter = RedisAdapter(redis_client=None)

        # Act
        result = await adapter.get("test:key")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_error(self) -> None:
        """
        異常系-Redis取得エラー

        Verifies that:
            - Redis取得時のエラーが適切にハンドリングされること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.get.side_effect = Exception("Redis connection error")

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.get("test:key")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_set_success(self) -> None:
        """
        正常系-データ保存成功

        Verifies that:
            - Redisにデータを正しく保存できること
            - TTLが設定されること
        """
        # Arrange
        mock_redis = AsyncMock()
        test_data = {
            "id": "test-123",
            "name": "テストデータ",
        }

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.set("test:key:123", test_data, ttl=3600)

        # Assert
        assert result is True
        mock_redis.setex.assert_called_once()
        call_args = mock_redis.setex.call_args
        assert call_args[0][0] == "test:key:123"
        assert call_args[0][1] == 3600  # TTL
        assert json.loads(call_args[0][2]) == test_data

    @pytest.mark.asyncio
    async def test_set_default_ttl(self) -> None:
        """
        正常系-デフォルトTTLで保存

        Verifies that:
            - TTL未指定時にデフォルト値（7日間）が使用されること
        """
        # Arrange
        mock_redis = AsyncMock()
        test_data = {"id": "test-123"}

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.set("test:key", test_data)

        # Assert
        assert result is True
        call_args = mock_redis.setex.call_args
        assert call_args[0][1] == 604800  # 7日間（秒）

    @pytest.mark.asyncio
    async def test_set_no_redis(self) -> None:
        """
        異常系-Redis接続なし（保存）

        Verifies that:
            - Redisが利用できない場合、Falseが返されること
        """
        # Arrange
        adapter = RedisAdapter(redis_client=None)
        test_data = {"id": "test-123"}

        # Act
        result = await adapter.set("test:key", test_data)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_set_error(self) -> None:
        """
        異常系-Redis保存エラー

        Verifies that:
            - Redis保存時のエラーが適切にハンドリングされること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.setex.side_effect = Exception("Redis write error")

        adapter = RedisAdapter(redis_client=mock_redis)
        test_data = {"id": "test-123"}

        # Act
        result = await adapter.set("test:key", test_data)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_success(self) -> None:
        """
        正常系-データ削除成功

        Verifies that:
            - Redisからデータを正しく削除できること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.delete.return_value = 1  # 削除成功

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.delete("test:key")

        # Assert
        assert result is True
        mock_redis.delete.assert_called_once_with("test:key")

    @pytest.mark.asyncio
    async def test_delete_not_found(self) -> None:
        """
        正常系-削除対象が存在しない

        Verifies that:
            - 存在しないキーの削除時、Falseが返されること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.delete.return_value = 0  # 削除対象なし

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.delete("nonexistent:key")

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_no_redis(self) -> None:
        """
        異常系-Redis接続なし（削除）

        Verifies that:
            - Redisが利用できない場合、Falseが返されること
        """
        # Arrange
        adapter = RedisAdapter(redis_client=None)

        # Act
        result = await adapter.delete("test:key")

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_exists_true(self) -> None:
        """
        正常系-データ存在確認（存在）

        Verifies that:
            - 存在するキーの場合、Trueが返されること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.exists.return_value = 1  # 存在する

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.exists("test:key")

        # Assert
        assert result is True
        mock_redis.exists.assert_called_once_with("test:key")

    @pytest.mark.asyncio
    async def test_exists_false(self) -> None:
        """
        正常系-データ存在確認（不存在）

        Verifies that:
            - 存在しないキーの場合、Falseが返されること
        """
        # Arrange
        mock_redis = AsyncMock()
        mock_redis.exists.return_value = 0  # 存在しない

        adapter = RedisAdapter(redis_client=mock_redis)

        # Act
        result = await adapter.exists("nonexistent:key")

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_exists_no_redis(self) -> None:
        """
        異常系-Redis接続なし（存在確認）

        Verifies that:
            - Redisが利用できない場合、Falseが返されること
        """
        # Arrange
        adapter = RedisAdapter(redis_client=None)

        # Act
        result = await adapter.exists("test:key")

        # Assert
        assert result is False
