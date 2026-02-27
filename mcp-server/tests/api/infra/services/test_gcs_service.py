from unittest.mock import MagicMock

import pytest

from app.api.infra.adapters import GCSAdapter
from app.api.infra.services import GCSService


class TestGCSService:
    """
    テストクラス（GCSService）

    テスト内容:
    - PDFファイルのダウンロード
    - PDFファイルのリスト取得
    - ファイルの存在確認
    """

    @pytest.mark.asyncio
    async def test_download_pdf_success(self) -> None:
        """
        正常系-PDFダウンロード成功

        Verifies that:
            - 正しいPDFファイルをダウンロードできること
            - PDFのマジックナンバーチェックが機能すること
        """
        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/test.pdf"
        pdf_content = b"%PDF-1.4\nSample PDF content"
        mock_adapter.get_blob.return_value = pdf_content

        # Act
        result = await service.download_pdf(blob_name)

        # Assert
        assert result == pdf_content
        mock_adapter.get_blob.assert_called_once_with(blob_name)

    @pytest.mark.asyncio
    async def test_download_pdf_invalid_extension(self) -> None:
        """
        異常系-PDFファイルでない拡張子

        Verifies that:
            - .pdf以外のファイルでValueErrorが発生すること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/test.txt"

        # Act & Assert
        with pytest.raises(ValueError, match="File is not a PDF"):
            await service.download_pdf(blob_name)

        # アダプターが呼ばれていないことを確認
        mock_adapter.get_blob.assert_not_called()

    @pytest.mark.asyncio
    async def test_download_pdf_not_found(self) -> None:
        """
        異常系-PDFファイルが存在しない

        Verifies that:
            - 存在しないファイルでFileNotFoundErrorが発生すること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/nonexistent.pdf"
        mock_adapter.get_blob.side_effect = FileNotFoundError(
            f"Blob not found in GCS: {blob_name}"
        )

        # Act & Assert
        with pytest.raises(FileNotFoundError, match="Blob not found in GCS"):
            await service.download_pdf(blob_name)

        mock_adapter.get_blob.assert_called_once_with(blob_name)

    @pytest.mark.asyncio
    async def test_download_pdf_invalid_magic_number(self) -> None:
        """
        異常系-PDFのマジックナンバーが不正

        Verifies that:
            - マジックナンバーが%PDF-でない場合にValueErrorが発生すること
        """
        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/fake.pdf"
        fake_content = b"Not a real PDF file"
        mock_adapter.get_blob.return_value = fake_content

        # Act & Assert
        with pytest.raises(ValueError, match="Downloaded file is not a valid PDF"):
            await service.download_pdf(blob_name)

        mock_adapter.get_blob.assert_called_once_with(blob_name)

    @pytest.mark.asyncio
    async def test_download_pdf_adapter_error(self) -> None:
        """
        異常系-アダプターでエラー発生

        Verifies that:
            - アダプターでエラーが発生した場合に例外が伝播すること
        """
        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/test.pdf"
        mock_adapter.get_blob.side_effect = Exception("GCS connection error")

        # Act & Assert
        with pytest.raises(Exception, match="GCS connection error"):
            await service.download_pdf(blob_name)

        mock_adapter.get_blob.assert_called_once_with(blob_name)

    @pytest.mark.asyncio
    async def test_list_pdf_files_success(self) -> None:
        """
        正常系-PDFファイルリスト取得成功

        Verifies that:
            - PDFファイルのリストを取得できること
            - PDFファイル以外がフィルタリングされること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        prefix = "patents/"
        all_files = [
            "patents/test1.pdf",
            "patents/test2.PDF",  # 大文字の拡張子
            "patents/document.txt",  # PDFではない
            "patents/readme.md",  # PDFではない
            "patents/test3.pdf",
        ]
        mock_adapter.list_blobs.return_value = all_files

        # Act
        result = await service.list_pdf_files(prefix)

        # Assert
        assert len(result) == 3
        assert "patents/test1.pdf" in result
        assert "patents/test2.PDF" in result
        assert "patents/test3.pdf" in result
        assert "patents/document.txt" not in result
        assert "patents/readme.md" not in result
        mock_adapter.list_blobs.assert_called_once_with(prefix=prefix)

    @pytest.mark.asyncio
    async def test_list_pdf_files_empty(self) -> None:
        """
        正常系-PDFファイルが存在しない

        Verifies that:
            - PDFファイルがない場合に空のリストが返されること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        prefix = "empty/"
        mock_adapter.list_blobs.return_value = []

        # Act
        result = await service.list_pdf_files(prefix)

        # Assert
        assert result == []
        mock_adapter.list_blobs.assert_called_once_with(prefix=prefix)

    @pytest.mark.asyncio
    async def test_list_pdf_files_no_prefix(self) -> None:
        """
        正常系-プレフィックスなしでリスト取得

        Verifies that:
            - プレフィックスなしでもリスト取得できること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        all_files = [
            "test1.pdf",
            "folder/test2.pdf",
        ]
        mock_adapter.list_blobs.return_value = all_files

        # Act
        result = await service.list_pdf_files()

        # Assert
        assert len(result) == 2
        assert "test1.pdf" in result
        assert "folder/test2.pdf" in result
        mock_adapter.list_blobs.assert_called_once_with(prefix="")

    @pytest.mark.asyncio
    async def test_list_pdf_files_adapter_error(self) -> None:
        """
        異常系-アダプターでエラー発生

        Verifies that:
            - アダプターでエラーが発生した場合に例外が伝播すること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        prefix = "patents/"
        mock_adapter.list_blobs.side_effect = Exception("GCS list error")

        # Act & Assert
        with pytest.raises(Exception, match="GCS list error"):
            await service.list_pdf_files(prefix)

        mock_adapter.list_blobs.assert_called_once_with(prefix=prefix)

    def test_check_file_exists_true(self) -> None:
        """
        正常系-ファイルが存在する

        Verifies that:
            - ファイルが存在する場合にTrueが返されること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/test.pdf"
        mock_adapter.blob_exists.return_value = True

        # Act
        result = service.check_file_exists(blob_name)

        # Assert
        assert result is True
        mock_adapter.blob_exists.assert_called_once_with(blob_name)

    def test_check_file_exists_false(self) -> None:
        """
        正常系-ファイルが存在しない

        Verifies that:
            - ファイルが存在しない場合にFalseが返されること
        """

        # Arrange
        mock_adapter = MagicMock(spec=GCSAdapter)
        service = GCSService(gcs_adapter=mock_adapter)

        blob_name = "patents/nonexistent.pdf"
        mock_adapter.blob_exists.return_value = False

        # Act
        result = service.check_file_exists(blob_name)

        # Assert
        assert result is False
        mock_adapter.blob_exists.assert_called_once_with(blob_name)
