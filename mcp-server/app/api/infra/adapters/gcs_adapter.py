import logging
from pathlib import Path

from google.cloud import storage
from google.oauth2 import service_account

from app.core.config import settings

__all__ = [
    "GCSAdapter",
]

logger = logging.getLogger(__name__)


class GCSAdapter:
    """
    Google Cloud Storage アダプター

    - GCSとの接続を管理
    - ファイルのダウンロード、リスト取得などの基本操作を提供
    - 認証情報はサービスアカウントキーファイルから読み込む
    """

    def __init__(
        self,
        bucket_name: str | None = None,
        credentials_path: str | None = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            bucket_name: GCSバケット名
            credentials_path: GCP認証情報ファイルのパス
        """

        self._bucket_name = bucket_name or settings.GCS_BUCKET_NAME
        self._credentials_path = credentials_path or settings.GCS_CREDENTIALS_PATH
        if not self._bucket_name:
            raise ValueError("GCS_BUCKET_NAME is required")

        if not self._credentials_path:
            raise ValueError("GCS_CREDENTIALS_PATH is required")

        # 認証情報を読み込む
        credentials_file = Path(self._credentials_path)
        if not credentials_file.exists():
            raise FileNotFoundError(
                f"GCS credentials file not found: {self._credentials_path}"
            )

        # サービスアカウント認証を使用してクライアントを作成する
        credentials = service_account.Credentials.from_service_account_file(
            str(credentials_file)
        )
        self._client = storage.Client(credentials=credentials)
        self._bucket = self._client.bucket(self._bucket_name)

        logger.info(f"GCS Adapter initialized with bucket: {self._bucket_name}")

    def get_blob(self, blob_name: str) -> bytes:
        """
        指定されたパスのファイルをバイナリで取得する

        Args:
            blob_name: GCS内のファイルパス（例: "patents/sample.pdf"）

        Returns:
            ファイルのバイナリデータ

        Raises:
            FileNotFoundError: ファイルが存在しない場合
            Exception: その他のGCSエラー
        """

        try:
            blob = self._bucket.blob(blob_name)
            if not blob.exists():
                raise FileNotFoundError(f"Blob not found in GCS: {blob_name}")

            logger.info(f"Downloading blob: {blob_name}")
            data = blob.download_as_bytes()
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
            Exception: GCSエラー
        """

        try:
            logger.info(f"Listing blobs with prefix: {prefix}")
            blobs = self._bucket.list_blobs(prefix=prefix)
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
            blob_name: GCS内のファイルパス

        Returns:
            True: ファイルが存在する, False: ファイルが存在しない

        Raises:
            Exception: GCSエラー
        """

        try:
            blob = self._bucket.blob(blob_name)
            exists = blob.exists()
            logger.debug(f"Blob {blob_name} exists: {exists}")
            return exists
        except Exception as e:
            logger.error(f"Failed to check blob existence {blob_name}: {e}")
            raise
