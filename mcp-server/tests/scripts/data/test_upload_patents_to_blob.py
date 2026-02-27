import logging
from unittest.mock import AsyncMock, MagicMock

import pytest

from scripts.data.upload.upload_patents_to_blob import PatentBlobUploader, SourceType


class TestPatentBlobUploader:
    @pytest.fixture
    def mock_settings(self, mocker):
        mock = mocker.patch("scripts.data.upload.upload_patents_to_blob.settings")
        mock.AZURE_STORAGE_CONNECTION_STRING = (
            "DefaultEndpointsProtocol=https;AccountName=test;AccountKey=test123=="
        )
        mock.AZURE_STORAGE_CONTAINER_NAME = "patent-xml"
        return mock

    @pytest.fixture
    def mock_blob_service_client(self, mocker):
        mock_class = mocker.patch(
            "scripts.data.upload.upload_patents_to_blob.BlobServiceClient"
        )
        mock_instance = MagicMock()
        mock_class.from_connection_string.return_value = mock_instance
        return mock_instance

    @pytest.fixture
    def uploader(self, mock_settings, mock_blob_service_client):
        assert mock_settings is not None
        assert mock_blob_service_client is not None

        return PatentBlobUploader(
            source_type=SourceType.LOCAL,
            source_path="/tmp/test",
            container_name="patent-xml",
            prefix="",
            overwrite=False,
            max_files=None,
        )

    def test_init_success(self, uploader) -> None:
        """
        正常系: 初期化が正常に完了することを確認

        Args:
            uploader: PatentBlobUploader

        Returns:
            None
        """

        assert uploader._source_type == SourceType.LOCAL
        assert uploader._source_path == "/tmp/test"
        assert uploader._container_name == "patent-xml"
        assert uploader._prefix == ""
        assert uploader._overwrite is False
        assert uploader._max_files is None
        assert uploader._file_extensions == [".xml", ".pdf"]  # デフォルト値
        assert uploader._stats["total_files"] == 0
        assert uploader._stats["uploaded_files"] == 0
        assert uploader._stats["skipped_files"] == 0
        assert uploader._stats["failed_files"] == 0

    def test_init_with_custom_parameters(
        self,
        mock_settings,
        mock_blob_service_client,
    ) -> None:
        """
        正常系: カスタムパラメータでの初期化を確認

        Args:
            mock_settings: Mock
            mock_blob_service_client: Mock

        Returns:
            None
        """

        assert mock_settings is not None
        assert mock_blob_service_client is not None

        uploader = PatentBlobUploader(
            source_type=SourceType.S3,
            source_path="s3://test-bucket/path",
            container_name="custom-container",
            prefix="2024/",
            overwrite=True,
            max_files=100,
            file_extensions=[".xml"],
            aws_access_key="test-key",
            aws_secret_key="test-secret",
        )

        assert uploader._source_type == SourceType.S3
        assert uploader._source_path == "s3://test-bucket/path"
        assert uploader._container_name == "custom-container"
        assert uploader._prefix == "2024/"
        assert uploader._overwrite is True
        assert uploader._max_files == 100
        assert uploader._file_extensions == [".xml"]
        assert uploader._aws_access_key == "test-key"
        assert uploader._aws_secret_key == "test-secret"

    def test_init_missing_storage_connection_string(self, mocker) -> None:
        """
        異常系: AZURE_STORAGE_CONNECTION_STRINGが未設定の場合にエラー

        Args:
            mocker: Mocker

        Returns:
            None
        """

        mock_settings = mocker.patch(
            "scripts.data.upload.upload_patents_to_blob.settings"
        )
        mock_settings.AZURE_STORAGE_CONNECTION_STRING = None

        with pytest.raises(ValueError, match="AZURE_STORAGE_CONNECTION_STRING"):
            PatentBlobUploader(
                source_type=SourceType.LOCAL,
                source_path="/tmp/test",
                container_name="patent-xml",
            )

    def test_init_with_pdf_only(
        self,
        mock_settings,
        mock_blob_service_client,
    ) -> None:
        """
        正常系: PDFファイルのみを対象とする初期化を確認

        Args:
            mock_settings: Mock
            mock_blob_service_client: Mock

        Returns:
            None
        """

        assert mock_settings is not None
        assert mock_blob_service_client is not None

        uploader = PatentBlobUploader(
            source_type=SourceType.LOCAL,
            source_path="/tmp/test",
            container_name="patent-pdfs",
            file_extensions=[".pdf"],
        )

        assert uploader._file_extensions == [".pdf"]

    @pytest.mark.asyncio
    async def test_list_local_files_success(self, uploader, mocker, tmp_path) -> None:
        """
        正常系: ローカルファイル一覧取得が正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker
            tmp_path: Temp Path

        Returns:
            None
        """

        # テスト用ディレクトリ作成
        test_dir = tmp_path / "xml_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")
        (test_dir / "patent2.xml").write_text("<xml>test2</xml>")
        (test_dir / "not_xml.txt").write_text("not xml")

        uploader._source_path = str(test_dir)

        xml_files = await uploader._list_local_files()

        assert len(xml_files) == 2
        assert any("patent1.xml" in f for f in xml_files)
        assert any("patent2.xml" in f for f in xml_files)
        assert uploader._stats["total_files"] == 2

    @pytest.mark.asyncio
    async def test_list_local_files_with_max_files(
        self,
        uploader,
        mocker,
        tmp_path,
    ) -> None:
        """
        正常系: max_files指定時にファイル数が制限されることを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker
            tmp_path: Temp Path

        Returns:
            None
        """

        # テスト用ディレクトリ作成
        test_dir = tmp_path / "xml_files"
        test_dir.mkdir()
        for i in range(5):
            (test_dir / f"patent{i}.xml").write_text(f"<xml>test{i}</xml>")

        uploader._source_path = str(test_dir)
        uploader._max_files = 2

        xml_files = await uploader._list_local_files()

        assert len(xml_files) == 2
        assert uploader._stats["total_files"] == 2

    @pytest.mark.asyncio
    async def test_list_local_files_not_found(self, uploader) -> None:
        """
        異常系: ローカルディレクトリが存在しない場合にエラー

        Args:
            uploader: PatentBlobUploader

        Returns:
            None
        """

        uploader._source_path = "/nonexistent/path"
        with pytest.raises(FileNotFoundError, match="Source directory not found"):
            await uploader._list_local_files()

    @pytest.mark.asyncio
    async def test_list_local_files_with_pdf(self, uploader, mocker, tmp_path) -> None:
        """
        正常系: ローカルディレクトリからXMLとPDFファイルを両方取得することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker
            tmp_path: Temp Path

        Returns:
            None
        """

        # テスト用ディレクトリ作成
        test_dir = tmp_path / "patent_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")
        (test_dir / "patent2.pdf").write_bytes(b"%PDF-1.4 test content")
        (test_dir / "patent3.xml").write_text("<xml>test3</xml>")
        (test_dir / "not_patent.txt").write_text("not patent")

        uploader._source_path = str(test_dir)

        patent_files = await uploader._list_local_files()

        # XMLとPDFの両方が取得されることを確認（デフォルトの file_extensions は [".xml", ".pdf"]）
        assert len(patent_files) == 3
        assert any("patent1.xml" in f for f in patent_files)
        assert any("patent2.pdf" in f for f in patent_files)
        assert any("patent3.xml" in f for f in patent_files)
        assert not any("not_patent.txt" in f for f in patent_files)
        assert uploader._stats["total_files"] == 3

    @pytest.mark.asyncio
    async def test_list_local_files_pdf_only(
        self,
        mock_settings,
        mock_blob_service_client,
        tmp_path,
    ) -> None:
        """
        正常系: ローカルディレクトリからPDFファイルのみを取得することを確認

        Args:
            mock_settings: Mock
            mock_blob_service_client: Mock
            tmp_path: Temp Path

        Returns:
            None
        """

        assert mock_settings is not None
        assert mock_blob_service_client is not None

        # PDFのみを対象とするuploader
        uploader = PatentBlobUploader(
            source_type=SourceType.LOCAL,
            source_path="/tmp/test",
            container_name="patent-pdfs",
            file_extensions=[".pdf"],
        )

        # テスト用ディレクトリ作成
        test_dir = tmp_path / "pdf_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")
        (test_dir / "patent2.pdf").write_bytes(b"%PDF-1.4 test2")
        (test_dir / "patent3.pdf").write_bytes(b"%PDF-1.4 test3")

        uploader._source_path = str(test_dir)

        patent_files = await uploader._list_local_files()

        # PDFのみが取得されることを確認
        assert len(patent_files) == 2
        assert not any("patent1.xml" in f for f in patent_files)
        assert any("patent2.pdf" in f for f in patent_files)
        assert any("patent3.pdf" in f for f in patent_files)
        assert uploader._stats["total_files"] == 2

    @pytest.mark.asyncio
    async def test_list_s3_files_success(self, uploader, mocker) -> None:
        """
        正常系: S3ファイル一覧取得が正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        uploader._source_type = SourceType.S3
        uploader._source_path = "s3://test-bucket/test-prefix"

        # boto3モック
        mock_boto3 = mocker.patch("scripts.data.upload.upload_patents_to_blob.boto3")
        mock_session = MagicMock()
        mock_s3_client = MagicMock()
        mock_paginator = MagicMock()

        mock_boto3.Session.return_value = mock_session
        mock_session.client.return_value = mock_s3_client
        mock_s3_client.get_paginator.return_value = mock_paginator

        # ページネーション結果をモック
        mock_paginator.paginate.return_value = [
            {
                "Contents": [
                    {"Key": "test-prefix/patent1.xml"},
                    {"Key": "test-prefix/patent2.xml"},
                    {"Key": "test-prefix/not_xml.txt"},
                ]
            }
        ]

        xml_files = await uploader._list_s3_files()

        assert len(xml_files) == 2
        assert "s3://test-bucket/test-prefix/patent1.xml" in xml_files
        assert "s3://test-bucket/test-prefix/patent2.xml" in xml_files
        assert uploader._stats["total_files"] == 2

    @pytest.mark.asyncio
    async def test_list_s3_files_with_pdf(self, uploader, mocker) -> None:
        """
        正常系: S3からXMLとPDFファイルを両方取得することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        uploader._source_type = SourceType.S3
        uploader._source_path = "s3://test-bucket/test-prefix"

        # boto3モック
        mock_boto3 = mocker.patch("scripts.data.upload.upload_patents_to_blob.boto3")
        mock_session = MagicMock()
        mock_s3_client = MagicMock()
        mock_paginator = MagicMock()

        mock_boto3.Session.return_value = mock_session
        mock_session.client.return_value = mock_s3_client
        mock_s3_client.get_paginator.return_value = mock_paginator

        # ページネーション結果をモック（XML, PDF, TXTを含む）
        mock_paginator.paginate.return_value = [
            {
                "Contents": [
                    {"Key": "test-prefix/patent1.xml"},
                    {"Key": "test-prefix/patent2.pdf"},
                    {"Key": "test-prefix/patent3.xml"},
                    {"Key": "test-prefix/not_patent.txt"},
                ]
            }
        ]

        patent_files = await uploader._list_s3_files()

        # XMLとPDFの両方が取得されることを確認
        assert len(patent_files) == 3
        assert "s3://test-bucket/test-prefix/patent1.xml" in patent_files
        assert "s3://test-bucket/test-prefix/patent2.pdf" in patent_files
        assert "s3://test-bucket/test-prefix/patent3.xml" in patent_files
        assert not any("not_patent.txt" in f for f in patent_files)
        assert uploader._stats["total_files"] == 3

    @pytest.mark.asyncio
    async def test_list_gcs_files_success(self, uploader, mocker) -> None:
        """
        正常系: GCSファイル一覧取得が正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        uploader._source_type = SourceType.GCS
        uploader._source_path = "gs://test-bucket/test-prefix"

        # GCSモック
        mock_storage = mocker.patch(
            "scripts.data.upload.upload_patents_to_blob.storage"
        )
        mock_client = MagicMock()
        mock_bucket = MagicMock()

        mock_storage.Client.return_value = mock_client
        mock_client.bucket.return_value = mock_bucket

        # Blobリストをモック
        mock_blob1 = MagicMock()
        mock_blob1.name = "test-prefix/patent1.xml"
        mock_blob2 = MagicMock()
        mock_blob2.name = "test-prefix/patent2.xml"
        mock_blob3 = MagicMock()
        mock_blob3.name = "test-prefix/not_xml.txt"

        mock_bucket.list_blobs.return_value = [mock_blob1, mock_blob2, mock_blob3]

        xml_files = await uploader._list_gcs_files()

        assert len(xml_files) == 2
        assert "gs://test-bucket/test-prefix/patent1.xml" in xml_files
        assert "gs://test-bucket/test-prefix/patent2.xml" in xml_files
        assert uploader._stats["total_files"] == 2

    @pytest.mark.asyncio
    async def test_list_gcs_files_with_pdf(self, uploader, mocker) -> None:
        """
        正常系: GCSからXMLとPDFファイルを両方取得することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        uploader._source_type = SourceType.GCS
        uploader._source_path = "gs://test-bucket/test-prefix"

        # GCSモック
        mock_storage = mocker.patch(
            "scripts.data.upload.upload_patents_to_blob.storage"
        )
        mock_client = MagicMock()
        mock_bucket = MagicMock()

        mock_storage.Client.return_value = mock_client
        mock_client.bucket.return_value = mock_bucket

        # Blobリストをモック（XML, PDF, TXTを含む）
        mock_blob1 = MagicMock()
        mock_blob1.name = "test-prefix/patent1.xml"
        mock_blob2 = MagicMock()
        mock_blob2.name = "test-prefix/patent2.pdf"
        mock_blob3 = MagicMock()
        mock_blob3.name = "test-prefix/patent3.xml"
        mock_blob4 = MagicMock()
        mock_blob4.name = "test-prefix/not_patent.txt"

        mock_bucket.list_blobs.return_value = [mock_blob1, mock_blob2, mock_blob3, mock_blob4]

        patent_files = await uploader._list_gcs_files()

        # XMLとPDFの両方が取得されることを確認
        assert len(patent_files) == 3
        assert "gs://test-bucket/test-prefix/patent1.xml" in patent_files
        assert "gs://test-bucket/test-prefix/patent2.pdf" in patent_files
        assert "gs://test-bucket/test-prefix/patent3.xml" in patent_files
        assert not any("not_patent.txt" in f for f in patent_files)
        assert uploader._stats["total_files"] == 3

    def test_get_blob_name_local(self, uploader) -> None:
        """
        正常系: ローカルファイルからBlob名を生成することを確認

        Args:
            uploader: PatentBlobUploader

        Returns:
            None
        """

        blob_name = uploader._get_blob_name("/path/to/patent.xml")
        assert blob_name == "patent.xml"

        uploader._prefix = "2024/"
        blob_name = uploader._get_blob_name("/path/to/patent.xml")
        assert blob_name == "2024/patent.xml"

    def test_get_blob_name_s3(self, uploader) -> None:
        """
        正常系: S3パスからBlob名を生成することを確認

        Args:
            uploader: PatentBlobUploader

        Returns:
            None
        """

        uploader._source_type = SourceType.S3

        blob_name = uploader._get_blob_name("s3://bucket/path/to/patent.xml")
        assert blob_name == "patent.xml"

        uploader._prefix = "2024/"
        blob_name = uploader._get_blob_name("s3://bucket/path/to/patent.xml")
        assert blob_name == "2024/patent.xml"

    def test_get_blob_name_pdf(self, uploader) -> None:
        """
        正常系: PDFファイルパスからBlob名を生成することを確認

        Args:
            uploader: PatentBlobUploader

        Returns:
            None
        """

        # ローカルPDFファイル
        blob_name = uploader._get_blob_name("/path/to/patent.pdf")
        assert blob_name == "patent.pdf"

        uploader._prefix = "v2/pdfs/"
        blob_name = uploader._get_blob_name("/path/to/patent.pdf")
        assert blob_name == "v2/pdfs/patent.pdf"

        # S3 PDFファイル
        uploader._source_type = SourceType.S3
        uploader._prefix = ""
        blob_name = uploader._get_blob_name("s3://bucket/path/to/JP2024123456A.pdf")
        assert blob_name == "JP2024123456A.pdf"

    @pytest.mark.asyncio
    async def test_blob_exists_true(self, uploader, mocker) -> None:
        """
        正常系: Blobが存在する場合にTrueを返すことを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        mock_blob_client = MagicMock()
        mock_blob_client.exists.return_value = True
        uploader._container_client.get_blob_client.return_value = mock_blob_client

        mocker.patch("asyncio.to_thread", return_value=True)

        exists = await uploader._blob_exists("test.xml")

        assert exists is True

    @pytest.mark.asyncio
    async def test_blob_exists_false(self, uploader, mocker) -> None:
        """
        正常系: Blobが存在しない場合にFalseを返すことを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        mock_blob_client = MagicMock()
        mock_blob_client.exists.return_value = False
        uploader._container_client.get_blob_client.return_value = mock_blob_client

        mocker.patch("asyncio.to_thread", return_value=False)

        exists = await uploader._blob_exists("test.xml")

        assert exists is False

    @pytest.mark.asyncio
    async def test_download_local_file_success(
        self, uploader, mocker, tmp_path
    ) -> None:
        """
        正常系: ローカルファイル読み込みが正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker
            tmp_path: Temp Path

        Returns:
            None
        """

        # テストファイル作成
        test_file = tmp_path / "test.xml"
        test_content = b"<xml>test content</xml>"
        test_file.write_bytes(test_content)

        content = await uploader._download_local_file(str(test_file))

        assert content == test_content

    @pytest.mark.asyncio
    async def test_upload_to_blob_success(self, uploader, mocker) -> None:
        """
        正常系: Blobアップロードが正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        mock_blob_client = MagicMock()
        uploader._container_client.get_blob_client.return_value = mock_blob_client

        mock_to_thread = mocker.patch("asyncio.to_thread", return_value=None)

        content = b"<xml>test</xml>"
        await uploader._upload_to_blob("test.xml", content)

        mock_to_thread.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_to_blob_retry_success(self, uploader, mocker) -> None:
        """
        正常系: Blobアップロードがリトライ後に成功することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        mock_blob_client = MagicMock()
        uploader._container_client.get_blob_client.return_value = mock_blob_client

        # 1回目失敗、2回目成功
        mock_to_thread = mocker.patch(
            "asyncio.to_thread", side_effect=[Exception("Upload Error"), None]
        )
        mock_sleep = mocker.patch("asyncio.sleep", return_value=None)

        content = b"<xml>test</xml>"
        await uploader._upload_to_blob("test.xml", content, max_retries=3)

        assert mock_to_thread.call_count == 2
        mock_sleep.assert_called_once_with(2)

    @pytest.mark.asyncio
    async def test_upload_to_blob_retry_failure(self, uploader, mocker) -> None:
        """
        異常系: Blobアップロードが最大リトライ後も失敗することを確認

        Args:
            uploader: PatentBlobUploader
            mocker: Mocker

        Returns:
            None
        """

        mock_blob_client = MagicMock()
        uploader._container_client.get_blob_client.return_value = mock_blob_client

        # 全てのリトライで失敗
        mock_to_thread = mocker.patch(
            "asyncio.to_thread", side_effect=Exception("Upload Error")
        )
        mock_sleep = mocker.patch("asyncio.sleep", return_value=None)

        content = b"<xml>test</xml>"

        with pytest.raises(Exception, match="アップロードに失敗しました"):
            await uploader._upload_to_blob("test.xml", content, max_retries=3)

        assert mock_to_thread.call_count == 3
        assert mock_sleep.call_count == 2
        mock_sleep.assert_any_call(4)

    @pytest.mark.asyncio
    async def test_run_success(self, uploader, tmp_path, mocker) -> None:
        """
        正常系: アップロード処理全体が正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            tmp_path: Temp Path
            mocker: Mocker

        Returns:
            None
        """

        # テストファイル作成
        test_dir = tmp_path / "xml_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")

        uploader._source_path = str(test_dir)

        # モック
        uploader._blob_exists = AsyncMock(return_value=False)
        uploader._upload_to_blob = AsyncMock()

        await uploader.run()

        # 統計情報の確認
        assert uploader._stats["uploaded_files"] == 1
        assert uploader._stats["skipped_files"] == 0
        assert uploader._stats["failed_files"] == 0

    @pytest.mark.asyncio
    async def test_run_with_skip_existing(self, uploader, tmp_path, mocker) -> None:
        """
        正常系: 既存ファイルをスキップすることを確認

        Args:
            uploader: PatentBlobUploader
            tmp_path: Temp Path
            mocker: Mocker

        Returns:
            None
        """

        # テストファイル作成
        test_dir = tmp_path / "xml_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")

        uploader._source_path = str(test_dir)

        # モック（既存ファイルとして扱う）
        uploader._blob_exists = AsyncMock(return_value=True)
        uploader._upload_to_blob = AsyncMock()

        await uploader.run()

        # 統計情報の確認
        assert uploader._stats["uploaded_files"] == 0
        assert uploader._stats["skipped_files"] == 1
        assert uploader._stats["failed_files"] == 0
        uploader._upload_to_blob.assert_not_called()

    @pytest.mark.asyncio
    async def test_run_with_upload_error(self, uploader, tmp_path, mocker) -> None:
        """
        正常系: アップロードエラーが発生した場合の動作を確認

        Args:
            uploader: PatentBlobUploader
            tmp_path: Temp Path
            mocker: Mocker

        Returns:
            None
        """

        # テストファイル作成
        test_dir = tmp_path / "xml_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")

        uploader._source_path = str(test_dir)

        # モック（アップロードエラー）
        uploader._blob_exists = AsyncMock(return_value=False)
        uploader._upload_to_blob = AsyncMock(side_effect=Exception("Upload failed"))

        await uploader.run()

        # エラーでもスキップして処理が継続されることを確認
        assert uploader._stats["uploaded_files"] == 0
        assert uploader._stats["failed_files"] == 1
        assert len(uploader._error_log) == 1

    @pytest.mark.asyncio
    async def test_run_no_files(self, uploader, tmp_path) -> None:
        """
        正常系: XMLファイルが存在しない場合の動作を確認

        Args:
            uploader: PatentBlobUploader
            tmp_path: Temp Path

        Returns:
            None
        """

        # 空ディレクトリ
        test_dir = tmp_path / "empty_dir"
        test_dir.mkdir()

        uploader._source_path = str(test_dir)

        await uploader.run()

        # 処理が実行されないことを確認
        assert uploader._stats["uploaded_files"] == 0
        assert uploader._stats["skipped_files"] == 0
        assert uploader._stats["failed_files"] == 0

    @pytest.mark.asyncio
    async def test_run_with_pdf_files(self, uploader, tmp_path, mocker) -> None:
        """
        正常系: XMLとPDFファイルを両方処理することを確認

        Args:
            uploader: PatentBlobUploader
            tmp_path: Temp Path
            mocker: Mocker

        Returns:
            None
        """

        # テストファイル作成（XML と PDF の両方）
        test_dir = tmp_path / "patent_files"
        test_dir.mkdir()
        (test_dir / "patent1.xml").write_text("<xml>test1</xml>")
        (test_dir / "patent2.pdf").write_bytes(b"%PDF-1.4 test content")

        uploader._source_path = str(test_dir)

        # モック
        uploader._blob_exists = AsyncMock(return_value=False)
        uploader._upload_to_blob = AsyncMock()

        await uploader.run()

        # 統計情報の確認（XMLとPDFの両方がアップロードされる）
        assert uploader._stats["total_files"] == 2
        assert uploader._stats["uploaded_files"] == 2
        assert uploader._stats["skipped_files"] == 0
        assert uploader._stats["failed_files"] == 0
        # アップロードが2回呼ばれることを確認
        assert uploader._upload_to_blob.call_count == 2

    def test_print_summary(self, uploader, caplog) -> None:
        """
        正常系: サマリー表示が正常に動作することを確認

        Args:
            uploader: PatentBlobUploader
            caplog: Caplog

        Returns:
            None
        """

        uploader._stats = {
            "total_files": 10,
            "uploaded_files": 8,
            "skipped_files": 1,
            "failed_files": 1,
        }
        uploader._error_log = [
            {"file": "patent1.xml", "error": "アップロードエラー"},
        ]

        with caplog.at_level(logging.INFO):
            uploader._print_summary(elapsed_time=125.43)

        log_text = caplog.text
        assert "処理時間: 125.43秒" in log_text
        assert "対象ファイル数: 10件" in log_text
        assert "アップロード成功: 8件" in log_text
        assert "スキップ: 1件" in log_text
        assert "失敗: 1件" in log_text
        assert "エラーログ (1件)" in log_text
