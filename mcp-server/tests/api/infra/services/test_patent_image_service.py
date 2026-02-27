import base64

import pytest

from app.api.infra.services.patent_image_service import (
    MAX_IMAGE_SIZE_BYTES,
    MAX_TOTAL_SIZE_BYTES,
    PatentImageService,
)


class TestPatentImageService:
    @pytest.fixture
    def mock_blob_adapter(self, mocker):
        return mocker.Mock()

    @pytest.fixture
    def service(self, mock_blob_adapter):
        return PatentImageService(blob_adapter=mock_blob_adapter)

    @pytest.mark.asyncio
    async def test_fetch_image_success(self, service, mock_blob_adapter):
        """
        正常系-画像取得成功

        Verifies that:
            - 画像をBase64形式で取得できる
        """
        # Arrange
        blob_path = "v1/images/test.tif"
        image_data = b"test image data"
        expected_base64 = base64.b64encode(image_data).decode("utf-8")
        mock_blob_adapter.get_blob.return_value = image_data

        # Act
        result = await service.fetch_image(blob_path)

        # Assert
        assert result == expected_base64
        mock_blob_adapter.get_blob.assert_called_once_with(blob_path)

    @pytest.mark.asyncio
    async def test_fetch_image_with_cache(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        正常系-キャッシュヒット

        Verifies that:
            - 2回目はBlob Storageにアクセスせずキャッシュから取得できる
        """
        # Arrange
        blob_path = "v1/images/test.tif"
        image_data = b"test image data"
        expected_base64 = base64.b64encode(image_data).decode("utf-8")
        mock_blob_adapter.get_blob.return_value = image_data

        # Act: 1回目
        result1 = await service.fetch_image(blob_path)
        # Act: 2回目（キャッシュヒット）
        result2 = await service.fetch_image(blob_path)

        # Assert
        assert result1 == expected_base64
        assert result2 == expected_base64
        # Blob Storageへのアクセスは1回だけ
        mock_blob_adapter.get_blob.assert_called_once_with(blob_path)

    @pytest.mark.asyncio
    async def test_fetch_image_size_exceeded(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        異常系-サイズ超過

        Verifies that:
            - 1MBを超える画像はNoneを返す
        """

        # Arrange
        blob_path = "v1/images/large.tif"
        # 1MB + 1バイトの画像データ
        large_image_data = b"x" * (MAX_IMAGE_SIZE_BYTES + 1)
        mock_blob_adapter.get_blob.return_value = large_image_data

        # Act
        result = await service.fetch_image(blob_path)

        # Assert
        assert result is None
        mock_blob_adapter.get_blob.assert_called_once_with(blob_path)

    @pytest.mark.asyncio
    async def test_fetch_image_without_validation(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        正常系-サイズ検証なしの場合は大きな画像もエンコードできる

        Verifies that:
            - サイズ検証なしの場合は大きな画像もエンコードできる
        """

        # Arrange
        blob_path = "v1/images/large.tif"
        large_image_data = b"x" * (MAX_IMAGE_SIZE_BYTES + 1)
        expected_base64 = base64.b64encode(large_image_data).decode("utf-8")
        mock_blob_adapter.get_blob.return_value = large_image_data

        # Act
        result = await service.fetch_image(blob_path, validate_size=False)

        # Assert
        assert result == expected_base64

    @pytest.mark.asyncio
    async def test_fetch_image_file_not_found(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        異常系-ファイルが存在しない

        Verifies that:
            - ファイルが存在しない場合はNoneを返す
        """

        # Arrange
        blob_path = "v1/images/nonexistent.tif"
        mock_blob_adapter.get_blob.side_effect = FileNotFoundError()

        # Act
        result = await service.fetch_image(blob_path)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_fetch_image_error(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        異常系-その他の例外

        Verifies that:
            - その他の例外の場合はNoneを返す
        """

        # Arrange
        blob_path = "v1/images/error.tif"
        mock_blob_adapter.get_blob.side_effect = Exception("Network error")

        # Act
        result = await service.fetch_image(blob_path)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_fetch_images_success(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        正常系-一括ダウンロード成功

        Verifies that:
            - 複数画像を一括でダウンロードできる
        """

        # Arrange
        blob_paths = ["v1/images/img1.tif", "v1/images/img2.tif", "v1/images/img3.tif"]
        image_data = b"test image data"
        expected_base64 = base64.b64encode(image_data).decode("utf-8")
        mock_blob_adapter.get_blob.return_value = image_data

        # Act
        results = await service.fetch_images(blob_paths)

        # Assert
        assert len(results) == 3
        assert all(results[path] == expected_base64 for path in blob_paths)
        assert mock_blob_adapter.get_blob.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_images_total_size_exceeded(
        self,
        service,
        mock_blob_adapter,
        mocker,
    ):
        """
        異常系-合計サイズ超過

        Verifies that:
            - 合計サイズが5MBを超える場合は残りをスキップする
        """

        # Arrange
        blob_paths = [
            "v1/images/img1.tif",
            "v1/images/img2.tif",
            "v1/images/img3.tif",
        ]
        # 各画像が2MB（合計6MB）
        large_image_data = b"x" * (2 * 1024 * 1024)
        mock_blob_adapter.get_blob.return_value = large_image_data

        # fetch_imageをモックして個別サイズ検証をスキップ
        original_fetch_image = service.fetch_image

        async def mock_fetch_image(path, validate_size=True):
            return await original_fetch_image(path, validate_size=False)

        mocker.patch.object(
            service,
            "fetch_image",
            side_effect=mock_fetch_image,
        )

        # Act
        results = await service.fetch_images(
            blob_paths,
            max_total_size=MAX_TOTAL_SIZE_BYTES,
        )

        # Assert
        # 最初の2つは成功、3つ目はサイズ超過でNone
        assert results[blob_paths[0]] is not None
        assert results[blob_paths[1]] is not None
        assert results[blob_paths[2]] is None
        # 全ての画像でfetch_imageが呼ばれる（ただし3つ目は結果がNone）
        assert service.fetch_image.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_images_partial_failure(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        異常系-部分的な失敗

        Verifies that:
            - 一部の画像が失敗しても他の画像は処理される
        """

        # Arrange
        blob_paths = ["v1/images/img1.tif", "v1/images/img2.tif", "v1/images/img3.tif"]
        image_data = b"test image data"
        expected_base64 = base64.b64encode(image_data).decode("utf-8")

        def get_blob_side_effect(path):
            if path == "v1/images/img2.tif":
                raise FileNotFoundError()
            return image_data

        mock_blob_adapter.get_blob.side_effect = get_blob_side_effect

        # Act
        results = await service.fetch_images(blob_paths)

        # Assert
        assert results[blob_paths[0]] == expected_base64
        assert results[blob_paths[1]] is None  # 失敗
        assert results[blob_paths[2]] == expected_base64

    @pytest.mark.asyncio
    async def test_fetch_images_with_cache(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        正常系-キャッシュ利用

        Verifies that:
            - バッチダウンロードでもキャッシュが使用される
        """

        # Arrange
        blob_path = "v1/images/test.tif"
        image_data = b"test image data"
        expected_base64 = base64.b64encode(image_data).decode("utf-8")
        mock_blob_adapter.get_blob.return_value = image_data

        # Act: 最初にキャッシュに保存
        await service.fetch_image(blob_path)
        # Act: バッチ取得でキャッシュを利用
        results = await service.fetch_images([blob_path])

        # Assert
        assert results[blob_path] == expected_base64
        # Blob Storageへのアクセスは1回だけ
        mock_blob_adapter.get_blob.assert_called_once_with(blob_path)

    def test_clear_cache(
        self,
        service,
        mock_blob_adapter,
    ):
        """
        正常系-キャッシュクリア

        Verifies that:
            - キャッシュが正しくクリアされる
        """

        # Arrange
        service._cache = {"path1": "data1", "path2": "data2"}

        # Act
        service.clear_cache()

        # Assert
        assert len(service._cache) == 0

    def test_get_cache_size(self, service):
        """
        正常系-キャッシュサイズ取得

        Verifies that:
            - キャッシュエントリ数を取得できる
        """

        # Arrange
        service._cache = {"path1": "data1", "path2": "data2", "path3": "data3"}

        # Act
        size = service.get_cache_size()

        # Assert
        assert size == 3

    def test_get_cache_size_empty(self, service):
        """
        正常系-キャッシュサイズ取得（空）

        Verifies that:
            - キャッシュが空の場合は0を返す
        """

        # Arrange
        service._cache = {}

        # Act
        size = service.get_cache_size()

        # Assert
        assert size == 0
