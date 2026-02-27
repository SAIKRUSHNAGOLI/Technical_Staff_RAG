from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.api.infra.adapters import GCSAdapter


class TestGCSAdapter:
    """
    テストクラス（GCSAdapter）

    テスト内容:
    - GCS Blobの取得
    - GCS Blobのリスト取得
    - GCS Blobの存在確認
    - エラーハンドリング
    """

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_init_success(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-初期化成功

        Verifies that:
            - GCSAdapterが正しく初期化されること
            - 認証情報が正しく読み込まれること
            - バケットが正しく設定されること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_bucket = MagicMock()
        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        # Act
        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Assert
        assert adapter._bucket_name == "test-bucket"
        assert adapter._credentials_path == temp_credentials_file
        mock_credentials.assert_called_once()
        mock_storage_client.assert_called_once()
        mock_client_instance.bucket.assert_called_once_with("test-bucket")

    def test_init_missing_bucket_name(self, tmp_path: Path) -> None:
        """
        異常系-バケット名が未指定

        Verifies that:
            - バケット名が未指定の場合にValueErrorが発生すること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        # Act & Assert
        with patch("app.api.infra.adapters.gcs_adapter.settings") as mock_settings:
            mock_settings.GCS_BUCKET_NAME = None
            mock_settings.GCS_CREDENTIALS_PATH = temp_credentials_file

            with pytest.raises(ValueError, match="GCS_BUCKET_NAME is required"):
                GCSAdapter()

    def test_init_missing_credentials_path(self) -> None:
        """
        異常系-認証情報パスが未指定

        Verifies that:
            - 認証情報パスが未指定の場合にValueErrorが発生すること
        """

        # Arrange & Act & Assert
        with patch("app.api.infra.adapters.gcs_adapter.settings") as mock_settings:
            mock_settings.GCS_BUCKET_NAME = "test-bucket"
            mock_settings.GCS_CREDENTIALS_PATH = None

            with pytest.raises(ValueError, match="GCS_CREDENTIALS_PATH is required"):
                GCSAdapter()

    def test_init_credentials_file_not_found(self) -> None:
        """
        異常系-認証情報ファイルが存在しない

        Verifies that:
            - 認証情報ファイルが存在しない場合にFileNotFoundErrorが発生すること
        """

        # Arrange & Act & Assert
        with pytest.raises(FileNotFoundError, match="GCS credentials file not found"):
            GCSAdapter(
                bucket_name="test-bucket",
                credentials_path="/nonexistent/path/credentials.json",
            )

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_get_blob_success(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-Blob取得成功

        Verifies that:
            - 指定されたBlobを正しく取得できること
            - バイナリデータが返されること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.return_value = True
        mock_blob.download_as_bytes.return_value = b"test pdf content"

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act
        result = adapter.get_blob("patents/test.pdf")

        # Assert
        assert result == b"test pdf content"
        mock_bucket.blob.assert_called_once_with("patents/test.pdf")
        mock_blob.exists.assert_called_once()
        mock_blob.download_as_bytes.assert_called_once()
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_get_blob_not_found(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        異常系-Blobが存在しない

        Verifies that:
            - 存在しないBlobを取得しようとした場合にFileNotFoundErrorが発生すること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.return_value = False

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act & Assert
        with pytest.raises(FileNotFoundError, match="Blob not found in GCS"):
            adapter.get_blob("patents/nonexistent.pdf")
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_get_blob_download_error(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        異常系-Blobダウンロードエラー

        Verifies that:
            - ダウンロード中にエラーが発生した場合に例外が発生すること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.return_value = True
        mock_blob.download_as_bytes.side_effect = Exception("Download failed")

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act & Assert
        with pytest.raises(Exception, match="Download failed"):
            adapter.get_blob("patents/test.pdf")
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_list_blobs_success(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-Blobリスト取得成功

        Verifies that:
            - 指定されたプレフィックスでBlobリストを取得できること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob1 = MagicMock()
        mock_blob1.name = "patents/test1.pdf"
        mock_blob2 = MagicMock()
        mock_blob2.name = "patents/test2.pdf"

        mock_bucket = MagicMock()
        mock_bucket.list_blobs.return_value = [mock_blob1, mock_blob2]

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act
        result = adapter.list_blobs("patents/")

        # Assert
        assert result == ["patents/test1.pdf", "patents/test2.pdf"]
        mock_bucket.list_blobs.assert_called_once_with(prefix="patents/")
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_list_blobs_empty(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-Blobリストが空

        Verifies that:
            - 該当するBlobがない場合に空のリストが返されること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_bucket = MagicMock()
        mock_bucket.list_blobs.return_value = []

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act
        result = adapter.list_blobs("nonexistent/")

        # Assert
        assert result == []
        mock_bucket.list_blobs.assert_called_once_with(prefix="nonexistent/")
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_list_blobs_error(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        異常系-Blobリスト取得エラー

        Verifies that:
            - リスト取得中にエラーが発生した場合に例外が発生すること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_bucket = MagicMock()
        mock_bucket.list_blobs.side_effect = Exception("List failed")

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act & Assert
        with pytest.raises(Exception, match="List failed"):
            adapter.list_blobs("patents/")
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_blob_exists_true(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-Blobが存在する

        Verifies that:
            - 存在するBlobの場合にTrueが返されること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.return_value = True

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act
        result = adapter.blob_exists("patents/test.pdf")

        # Assert
        assert result is True
        mock_bucket.blob.assert_called_once_with("patents/test.pdf")
        mock_blob.exists.assert_called_once()
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_blob_exists_false(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        正常系-Blobが存在しない

        Verifies that:
            - 存在しないBlobの場合にFalseが返されること
        """

        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.return_value = False

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act
        result = adapter.blob_exists("patents/nonexistent.pdf")

        # Assert
        assert result is False
        mock_bucket.blob.assert_called_once_with("patents/nonexistent.pdf")
        mock_blob.exists.assert_called_once()
        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認

    @patch(
        "app.api.infra.adapters.gcs_adapter.service_account.Credentials.from_service_account_file"
    )
    @patch("app.api.infra.adapters.gcs_adapter.storage.Client")
    def test_blob_exists_error(
        self,
        mock_storage_client,
        mock_credentials,
        tmp_path: Path,
    ) -> None:
        """
        異常系-Blob存在確認エラー

        Verifies that:
            - 存在確認中にエラーが発生した場合に例外が発生すること
        """
        # Arrange
        creds_file = tmp_path / "test-credentials.json"
        creds_file.write_text('{"type": "service_account", "project_id": "test"}')
        temp_credentials_file = str(creds_file)

        mock_blob = MagicMock()
        mock_blob.exists.side_effect = Exception("Check failed")

        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob

        mock_client_instance = MagicMock()
        mock_client_instance.bucket.return_value = mock_bucket
        mock_storage_client.return_value = mock_client_instance

        adapter = GCSAdapter(
            bucket_name="test-bucket",
            credentials_path=temp_credentials_file,
        )

        # Act & Assert
        with pytest.raises(Exception, match="Check failed"):
            adapter.blob_exists("patents/test.pdf")

        mock_credentials.assert_called_once()  # 認証情報が読み込まれたことを確認
