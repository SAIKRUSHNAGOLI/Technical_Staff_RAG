from unittest.mock import AsyncMock

import pytest

from app.api.infra.services import PatentCacheService


class TestPatentCacheService:
    """
    テストクラス（PatentCacheService）

    テスト内容:
    - 特許データのキャッシュ取得・保存・削除・存在チェック
    - RedisAdapterが利用できない場合の動作
    - 特許データキャッシュキー生成の確認
    """

    @pytest.mark.asyncio
    async def test_get_patent_success(self) -> None:
        """
        正常系-特許データ取得成功

        Verifies that:
            - RedisAdapterを通じて特許データを取得できること
            - 正しいキー（patent:{patent_number}）が使用されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        patent_data = {
            "patent_number": "JP2021-123456",
            "title": "テスト特許",
            "abstract": "テスト要約",
        }
        mock_redis_adapter.get.return_value = patent_data

        service = PatentCacheService(redis_adapter=mock_redis_adapter)

        # Act
        result = await service.get_patent("JP2021-123456")

        # Assert
        assert result is not None
        assert result["patent_number"] == "JP2021-123456"
        mock_redis_adapter.get.assert_called_once_with("patent:JP2021-123456")

    @pytest.mark.asyncio
    async def test_get_patent_not_found(self) -> None:
        """
        正常系-特許データ未存在

        Verifies that:
            - 存在しない特許番号の場合、Noneが返されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.get.return_value = None

        service = PatentCacheService(redis_adapter=mock_redis_adapter)

        # Act
        result = await service.get_patent("JP9999-999999")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_patent_no_redis(self) -> None:
        """
        異常系-RedisAdapter未設定

        Verifies that:
            - RedisAdapterが利用できない場合、Noneが返されること
        """
        # Arrange
        service = PatentCacheService(redis_adapter=None)

        # Act
        result = await service.get_patent("JP2021-123456")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_set_patent_success(self) -> None:
        """
        正常系-特許データ保存成功

        Verifies that:
            - RedisAdapterを通じて特許データを保存できること
            - 正しいキー（patent:{patent_number}）が使用されること
            - TTLが正しく渡されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.set.return_value = True

        service = PatentCacheService(redis_adapter=mock_redis_adapter)
        patent_data = {
            "patent_number": "JP2021-123456",
            "title": "テスト特許",
        }

        # Act
        result = await service.set_patent("JP2021-123456", patent_data, ttl=3600)

        # Assert
        assert result is True
        mock_redis_adapter.set.assert_called_once_with(
            "patent:JP2021-123456",
            patent_data,
            3600,
        )

    @pytest.mark.asyncio
    async def test_set_patent_default_ttl(self) -> None:
        """
        正常系-デフォルトTTLで保存

        Verifies that:
            - TTL未指定時にデフォルト値（7日間）が使用されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.set.return_value = True

        service = PatentCacheService(redis_adapter=mock_redis_adapter)
        patent_data = {"patent_number": "JP2021-123456"}

        # Act
        result = await service.set_patent("JP2021-123456", patent_data)

        # Assert
        assert result is True
        call_args = mock_redis_adapter.set.call_args
        assert call_args[0][2] == 604800  # 7日間（秒）

    @pytest.mark.asyncio
    async def test_set_patent_no_redis(self) -> None:
        """
        異常系-RedisAdapter未設定（保存）

        Verifies that:
            - RedisAdapterが利用できない場合、Falseが返されること
        """
        # Arrange
        service = PatentCacheService(redis_adapter=None)
        patent_data = {"patent_number": "JP2021-123456"}

        # Act
        result = await service.set_patent("JP2021-123456", patent_data)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_patent_success(self) -> None:
        """
        正常系-特許データ削除成功

        Verifies that:
            - RedisAdapterを通じて特許データを削除できること
            - 正しいキー（patent:{patent_number}）が使用されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.delete.return_value = True

        service = PatentCacheService(redis_adapter=mock_redis_adapter)

        # Act
        result = await service.delete_patent("JP2021-123456")

        # Assert
        assert result is True
        mock_redis_adapter.delete.assert_called_once_with("patent:JP2021-123456")

    @pytest.mark.asyncio
    async def test_delete_patent_no_redis(self) -> None:
        """
        異常系-RedisAdapter未設定（削除）

        Verifies that:
            - RedisAdapterが利用できない場合、Falseが返されること
        """
        # Arrange
        service = PatentCacheService(redis_adapter=None)

        # Act
        result = await service.delete_patent("JP2021-123456")

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_exists_patent_true(self) -> None:
        """
        正常系-特許データ存在確認（存在）

        Verifies that:
            - RedisAdapterを通じて存在確認ができること
            - 正しいキー（patent:{patent_number}）が使用されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.exists.return_value = True

        service = PatentCacheService(redis_adapter=mock_redis_adapter)

        # Act
        result = await service.exists_patent("JP2021-123456")

        # Assert
        assert result is True
        mock_redis_adapter.exists.assert_called_once_with("patent:JP2021-123456")

    @pytest.mark.asyncio
    async def test_exists_patent_false(self) -> None:
        """
        正常系-特許データ存在確認（不存在）

        Verifies that:
            - 存在しない特許番号の場合、Falseが返されること
        """
        # Arrange
        mock_redis_adapter = AsyncMock()
        mock_redis_adapter.exists.return_value = False

        service = PatentCacheService(redis_adapter=mock_redis_adapter)

        # Act
        result = await service.exists_patent("JP9999-999999")

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_exists_patent_no_redis(self) -> None:
        """
        異常系-RedisAdapter未設定（存在確認）

        Verifies that:
            - RedisAdapterが利用できない場合、Falseが返されること
        """
        # Arrange
        service = PatentCacheService(redis_adapter=None)

        # Act
        result = await service.exists_patent("JP2021-123456")

        # Assert
        assert result is False

    def test_build_key(self) -> None:
        """
        正常系-キャッシュキー生成

        Verifies that:
            - 正しい形式のキー（patent:{patent_number}）が生成されること
        """
        # Arrange
        service = PatentCacheService(redis_adapter=None)

        # Act
        key = service._build_key("JP2021-123456")

        # Assert
        assert key == "patent:JP2021-123456"
