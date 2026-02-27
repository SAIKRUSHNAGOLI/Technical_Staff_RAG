import logging

from azure.storage.blob import BlobServiceClient

from app.core.config import settings

__all__ = [
    "AzureBlobStorageAdapter",
]

logger = logging.getLogger(__name__)


class AzureBlobStorageAdapter:
    """
    Azure Blob Storage アダプター

    - Azure Blob Storageとの接続を管理
    - ファイルのダウンロード、リスト取得などの基本操作を提供
    - 認証情報は接続文字列から読み込む
    """

    def __init__(
        self,
        container_name: str | None = None,
        connection_string: str | None = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            container_name: Azure Blob Storageコンテナ名
            connection_string: Azure Storage接続文字列
        """

        self._container_name = container_name or settings.AZURE_STORAGE_CONTAINER_NAME
        self._connection_string = (
            connection_string or settings.AZURE_STORAGE_CONNECTION_STRING
        )

        if not self._container_name:
            raise ValueError("AZURE_STORAGE_CONTAINER_NAME is required")

        if not self._connection_string:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING is required")

        # サービスクライアントを作成する
        self._blob_service_client = BlobServiceClient.from_connection_string(
            self._connection_string
        )
        self._container_client = self._blob_service_client.get_container_client(
            self._container_name
        )

        logger.info(
            f"Azure Blob Storage Adapter initialized with container: {self._container_name}"
        )

    def get_blob(self, blob_name: str) -> bytes:
        """
        指定されたパスのファイルをバイナリで取得する

        Args:
            blob_name: Blob Storage内のファイルパス（例: "patents/sample.xml"）

        Returns:
            ファイルのバイナリデータ

        Raises:
            FileNotFoundError: ファイルが存在しない場合
            Exception: その他のAzure Storageエラー
        """

        try:
            blob_client = self._container_client.get_blob_client(blob_name)
            if not blob_client.exists():
                raise FileNotFoundError(f"Blob not found in Azure Storage: {blob_name}")

            logger.info(f"Downloading blob: {blob_name}")
            data = blob_client.download_blob().readall()
            logger.info(f"Downloaded {len(data)} bytes from {blob_name}")
            return data
        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to download blob {blob_name}: {e}")
            raise

    def list_blobs(self, prefix: str = "") -> list[str]:
        """
        指定されたプレフィックスでファイルをリストする

        Args:
            prefix: ファイルパスのプレフィックス（例: "patents/"）

        Returns:
            ファイル名のリスト

        Raises:
            Exception: Azure Storageエラー
        """

        try:
            logger.info(f"Listing blobs with prefix: {prefix}")
            blobs = self._container_client.list_blobs(name_starts_with=prefix)
            blob_names = [blob.name for blob in blobs]

            logger.info(f"Found {len(blob_names)} blobs with prefix: {prefix}")
            return blob_names
        except Exception as e:
            logger.error(f"Failed to list blobs with prefix {prefix}: {e}")
            raise

    def blob_exists(self, blob_name: str) -> bool:
        """
        ファイルの存在確認

        Args:
            blob_name: Blob Storage内のファイルパス

        Returns:
            True: ファイルが存在する, False: ファイルが存在しない

        Raises:
            Exception: Azure Storageエラー
        """

        try:
            blob_client = self._container_client.get_blob_client(blob_name)
            exists = blob_client.exists()
            logger.debug(f"Blob {blob_name} exists: {exists}")
            return exists
        except Exception as e:
            logger.error(f"Failed to check blob existence {blob_name}: {e}")
            raise
