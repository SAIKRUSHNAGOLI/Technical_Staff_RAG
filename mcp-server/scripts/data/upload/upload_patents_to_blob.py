#!/usr/bin/env python3
"""
特許XMLファイルアップロードスクリプト

複数のデータソース（ローカル/S3/GCS/Google Drive）から
J-PlatPat XMLファイルをAzure Blob Storageにアップロードします。

Usage:
    cd mcp-server
    # 環境変数から自動取得
    python scripts/data/upload_patents_to_blob.py --source-type local --source-path ./xml-files --purpose clearance
    python scripts/data/upload_patents_to_blob.py --source-type local --source-path ./xml-files --purpose whitespace

    # 明示的に指定（従来の方法）
    python scripts/data/upload_patents_to_blob.py --source-type local --source-path ./xml-files --container clearance-patents
    python scripts/data/upload_patents_to_blob.py --source-type s3 --source-path s3://bucket/path --container whitespace-patents
"""

import asyncio
import io
import logging
import sys
import time
from enum import Enum
from pathlib import Path
from typing import Optional

import boto3
import typer
from azure.storage.blob import BlobServiceClient
from google.cloud import storage
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from app.core.config import settings
from app.decorators.access_control import private

app = typer.Typer(
    name="upload-patents-to-blob",
    help="特許XMLファイルアップロードスクリプト（複数ソース → Azure Blob Storage）",
)

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


def _resolve_container_name(container: str | None, purpose: str | None) -> str:
    """
    コンテナ名を解決する

    優先順位: --container > --purpose > デフォルト値

    Args:
        container: 明示的に指定されたコンテナ名
        purpose: 用途 (clearance/whitespace)

    Returns:
        解決されたコンテナ名

    Raises:
        ValueError: 無効な purpose が指定された場合
    """
    # 明示的に指定された場合は最優先
    if container:
        return container

    # purpose から環境変数を取得
    if purpose == "clearance":
        return settings.AZURE_STORAGE_CLEARANCE_CONTAINER_NAME
    elif purpose == "whitespace":
        return settings.AZURE_STORAGE_WHITESPACE_CONTAINER_NAME
    elif purpose is not None:
        raise ValueError(
            f"Invalid purpose: {purpose}. Must be 'clearance' or 'whitespace'."
        )

    # デフォルト値（後方互換性のため）
    return settings.AZURE_STORAGE_CONTAINER_NAME


class SourceType(str, Enum):
    """
    データソースタイプ
    """

    LOCAL = "local"
    S3 = "s3"
    GCS = "gcs"
    GOOGLE_DRIVE = "gdrive"


class PatentBlobUploader:
    """
    特許ファイルアップロード処理クラス

    複数のデータソース（ローカル/S3/GCS/Google Drive）から
    特許ファイル（XML/PDF）を取得し、Azure Blob Storageにアップロードします。
    """

    def __init__(
        self,
        source_type: SourceType,
        source_path: str,
        container_name: str,
        prefix: str = "",
        overwrite: bool = False,
        max_files: int | None = None,
        file_extensions: list[str] | None = None,
        aws_access_key: str | None = None,
        aws_secret_key: str | None = None,
        gcs_credentials_path: str | None = None,
        gdrive_credentials_path: str | None = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            source_type: データソースタイプ
            source_path: ソースパス
            container_name: Blob Storageコンテナ名
            prefix: アップロード先プレフィックス
            overwrite: 既存ファイル上書きフラグ
            max_files: 最大ファイル数（テスト用）
            file_extensions: 対象ファイル拡張子リスト（デフォルト: [".xml", ".pdf"]）
            aws_access_key: AWS Access Key
            aws_secret_key: AWS Secret Key
            gcs_credentials_path: GCS認証情報パス
            gdrive_credentials_path: Google Drive認証情報パス
        """

        # 設定チェック
        if not settings.AZURE_STORAGE_CONNECTION_STRING:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING is not set")

        self._source_type = source_type
        self._source_path = source_path
        self._container_name = container_name
        self._prefix = prefix
        self._overwrite = overwrite
        self._max_files = max_files
        self._file_extensions = file_extensions or [".xml", ".pdf"]

        # Azure Blob Storageクライアント
        self._blob_service_client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )
        self._container_client = self._blob_service_client.get_container_client(
            container_name
        )

        # データソース固有の設定
        self._aws_access_key = aws_access_key
        self._aws_secret_key = aws_secret_key
        self._gcs_credentials_path = gcs_credentials_path
        self._gdrive_credentials_path = gdrive_credentials_path

        # 統計情報
        self._stats = {
            "total_files": 0,
            "uploaded_files": 0,
            "skipped_files": 0,
            "failed_files": 0,
        }

        # エラーログ
        self._error_log: list[dict[str, str]] = []

    async def run(self) -> None:
        """
        アップロード処理を実行する
        """

        logger.info("=" * 60)
        logger.info("特許XMLファイルアップロード処理を開始します")
        logger.info("=" * 60)
        logger.info(f"ソースタイプ: {self._source_type.value}")
        logger.info(f"ソースパス: {self._source_path}")
        logger.info(f"コンテナ: {self._container_name}")
        logger.info(f"プレフィックス: {self._prefix or '(なし)'}")
        logger.info(f"上書き: {self._overwrite}")
        if self._max_files:
            logger.info(f"最大ファイル数: {self._max_files} (テストモード)")

        logger.info("=" * 60)

        start_time = time.time()
        try:
            # ソースファイル一覧を取得
            xml_files = await self._list_source_files()
            if not xml_files:
                logger.warning("処理対象のXMLファイルが見つかりませんでした")
                return

            logger.info(f"処理対象ファイル数: {len(xml_files)}件")
            # ファイルごとに処理
            for idx, file_path in enumerate(xml_files, 1):
                logger.info(f"[{idx}/{len(xml_files)}] 処理中: {file_path}")
                try:
                    # Blob名を決定
                    blob_name = self._get_blob_name(file_path)
                    # 既存ファイルチェック
                    if not self._overwrite and await self._blob_exists(blob_name):
                        logger.info(f"⏭️  スキップ（既存）: {blob_name}")
                        self._stats["skipped_files"] += 1
                        continue

                    # ファイルダウンロード
                    file_content = await self._download_source_file(file_path)

                    # Blob Storageにアップロード
                    await self._upload_to_blob(blob_name, file_content)

                    self._stats["uploaded_files"] += 1
                    logger.info(f"✅ アップロード完了: {blob_name}")
                except Exception as e:
                    logger.error(f"処理エラー: {file_path} - {str(e)}")
                    self._stats["failed_files"] += 1
                    self._error_log.append(
                        {
                            "file": file_path,
                            "error": str(e),
                        }
                    )

        except Exception as e:
            logger.error(f"アップロード処理でエラーが発生しました: {e}")
            raise
        finally:
            # 結果サマリー表示
            elapsed_time = time.time() - start_time
            self._print_summary(elapsed_time)

    @private
    async def _list_source_files(self) -> list[str]:
        """
        ソースからXMLファイル一覧を取得する

        Returns:
            XMLファイルパスのリスト
        """

        logger.info("XMLファイル一覧を取得中...")

        if self._source_type == SourceType.LOCAL:
            return await self._list_local_files()
        elif self._source_type == SourceType.S3:
            return await self._list_s3_files()
        elif self._source_type == SourceType.GCS:
            return await self._list_gcs_files()
        elif self._source_type == SourceType.GOOGLE_DRIVE:
            return await self._list_gdrive_files()
        else:
            raise ValueError(f"Unsupported source type: {self._source_type}")

    @private
    async def _list_local_files(self) -> list[str]:
        """
        ローカルディレクトリから特許ファイル一覧を取得する

        Returns:
            特許ファイルパスのリスト
        """

        source_dir = Path(self._source_path)
        if not source_dir.exists():
            raise FileNotFoundError(f"Source directory not found: {self._source_path}")

        patent_files = []
        # 各拡張子に対して検索
        for ext in self._file_extensions:
            pattern = f"*{ext}"
            for file_path in source_dir.rglob(pattern):
                if file_path.is_file():
                    patent_files.append(str(file_path))
                    # 最大ファイル数チェック
                    if self._max_files and len(patent_files) >= self._max_files:
                        logger.info(f"最大ファイル数({self._max_files})に達しました")
                        break
            # 最大ファイル数に達したらループ終了
            if self._max_files and len(patent_files) >= self._max_files:
                break

        self._stats["total_files"] = len(patent_files)
        return patent_files

    @private
    async def _list_s3_files(self) -> list[str]:
        """
        S3から特許ファイル一覧を取得する

        Returns:
            S3キーのリスト
        """

        if not self._source_path.startswith("s3://"):
            raise ValueError(f"Invalid S3 path: {self._source_path}")

        path_parts = self._source_path[5:].split("/", 1)
        bucket_name = path_parts[0]
        prefix = path_parts[1] if len(path_parts) > 1 else ""

        # S3クライアント作成
        session = boto3.Session(
            aws_access_key_id=self._aws_access_key,
            aws_secret_access_key=self._aws_secret_key,
        )
        s3_client = session.client("s3")

        patent_files = []
        paginator = s3_client.get_paginator("list_objects_v2")

        def list_objects():
            for page in paginator.paginate(Bucket=bucket_name, Prefix=prefix):
                if "Contents" in page:
                    for obj in page["Contents"]:
                        # 複数の拡張子をチェック
                        if any(obj["Key"].lower().endswith(ext) for ext in self._file_extensions):
                            yield f"s3://{bucket_name}/{obj['Key']}"

        for s3_key in list_objects():
            patent_files.append(s3_key)
            # 最大ファイル数チェック
            if self._max_files and len(patent_files) >= self._max_files:
                logger.info(f"最大ファイル数({self._max_files})に達しました")
                break

        self._stats["total_files"] = len(patent_files)
        return patent_files

    @private
    async def _list_gcs_files(self) -> list[str]:
        """
        GCSから特許ファイル一覧を取得する

        Returns:
            GCS Blob名のリスト
        """

        # GCSパース
        if not self._source_path.startswith("gs://"):
            raise ValueError(f"Invalid GCS path: {self._source_path}")

        path_parts = self._source_path[5:].split("/", 1)
        bucket_name = path_parts[0]
        prefix = path_parts[1] if len(path_parts) > 1 else ""

        # GCSクライアント作成
        if self._gcs_credentials_path:
            storage_client = storage.Client.from_service_account_json(
                self._gcs_credentials_path
            )
        else:
            storage_client = storage.Client()

        bucket = storage_client.bucket(bucket_name)
        blobs = bucket.list_blobs(prefix=prefix)

        patent_files = []
        for blob in blobs:
            # 複数の拡張子をチェック
            if any(blob.name.lower().endswith(ext) for ext in self._file_extensions):
                patent_files.append(f"gs://{bucket_name}/{blob.name}")
                # 最大ファイル数チェック
                if self._max_files and len(patent_files) >= self._max_files:
                    logger.info(f"最大ファイル数({self._max_files})に達しました")
                    break

        self._stats["total_files"] = len(patent_files)
        return patent_files

    @private
    async def _list_gdrive_files(self) -> list[str]:
        """
        Google Driveから特許ファイル一覧を取得する

        Returns:
            Google Drive File IDのリスト
        """

        # Google Drive認証
        if not self._gdrive_credentials_path:
            raise ValueError("Google Drive credentials path is required")

        credentials = service_account.Credentials.from_service_account_file(
            self._gdrive_credentials_path,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )

        service = build("drive", "v3", credentials=credentials)

        # フォルダIDの取得（source_pathがフォルダIDと仮定）
        folder_id = self._source_path

        patent_files = []
        page_token = None

        while True:
            # 拡張子条件を構築（.xml または .pdf）
            ext_conditions = " or ".join([f"name contains '{ext}'" for ext in self._file_extensions])
            query = f"'{folder_id}' in parents and mimeType != 'application/vnd.google-apps.folder' and ({ext_conditions})"
            results = (
                service.files()
                .list(
                    q=query,
                    pageSize=100,
                    fields="nextPageToken, files(id, name)",
                    pageToken=page_token,
                )
                .execute()
            )

            items = results.get("files", [])
            for item in items:
                # 拡張子を再確認（contains は部分一致なので）
                if any(item['name'].lower().endswith(ext) for ext in self._file_extensions):
                    patent_files.append(f"gdrive://{item['id']}/{item['name']}")
                    # 最大ファイル数チェック
                    if self._max_files and len(patent_files) >= self._max_files:
                        logger.info(f"最大ファイル数({self._max_files})に達しました")
                        break

            if self._max_files and len(patent_files) >= self._max_files:
                break

            page_token = results.get("nextPageToken")
            if not page_token:
                break

        self._stats["total_files"] = len(patent_files)
        return patent_files

    @private
    def _get_blob_name(self, file_path: str) -> str:
        """
        ファイルパスからBlob名を生成する

        Args:
            file_path: ファイルパス

        Returns:
            Blob名
        """

        if self._source_type == SourceType.LOCAL:
            # ローカルファイルパスからファイル名を取得
            file_name = Path(file_path).name
        elif self._source_type == SourceType.S3:
            # S3パスからファイル名を取得
            file_name = file_path.split("/")[-1]
        elif self._source_type == SourceType.GCS:
            # GCSパスからファイル名を取得
            file_name = file_path.split("/")[-1]
        elif self._source_type == SourceType.GOOGLE_DRIVE:
            # Google DriveパスからファイルName using: gdrive://{file_id}/{file_name}
            file_name = file_path.split("/")[-1]
        else:
            file_name = Path(file_path).name

        # プレフィックスを追加
        if self._prefix:
            return f"{self._prefix.rstrip('/')}/{file_name}"

        return file_name

    @private
    async def _blob_exists(self, blob_name: str) -> bool:
        """
        Blobが既に存在するかチェックする

        Args:
            blob_name: Blob名

        Returns:
            存在する場合True
        """

        blob_client = self._container_client.get_blob_client(blob_name)

        def check_exists():
            return blob_client.exists()

        return await asyncio.to_thread(check_exists)

    @private
    async def _download_source_file(self, file_path: str) -> bytes:
        """
        ソースファイルをダウンロードする

        Args:
            file_path: ファイルパス

        Returns:
            ファイルコンテンツ
        """

        if self._source_type == SourceType.LOCAL:
            return await self._download_local_file(file_path)
        elif self._source_type == SourceType.S3:
            return await self._download_s3_file(file_path)
        elif self._source_type == SourceType.GCS:
            return await self._download_gcs_file(file_path)
        elif self._source_type == SourceType.GOOGLE_DRIVE:
            return await self._download_gdrive_file(file_path)
        else:
            raise ValueError(f"Unsupported source type: {self._source_type}")

    @private
    async def _download_local_file(self, file_path: str) -> bytes:
        """
        ローカルファイルを読み込む

        Args:
            file_path: ファイルパス

        Returns:
            ファイルコンテンツ
        """

        def read_file():
            with open(file_path, "rb") as f:
                return f.read()

        return await asyncio.to_thread(read_file)

    @private
    async def _download_s3_file(self, s3_path: str) -> bytes:
        """
        S3ファイルをダウンロードする

        Args:
            s3_path: S3パス (s3://bucket/key)

        Returns:
            ファイルコンテンツ
        """

        path_parts = s3_path[5:].split("/", 1)
        bucket_name = path_parts[0]
        key = path_parts[1]
        session = boto3.Session(
            aws_access_key_id=self._aws_access_key,
            aws_secret_access_key=self._aws_secret_key,
        )
        s3_client = session.client("s3")

        def download():
            response = s3_client.get_object(Bucket=bucket_name, Key=key)
            return response["Body"].read()

        return await asyncio.to_thread(download)

    @private
    async def _download_gcs_file(self, gcs_path: str) -> bytes:
        """
        GCSファイルをダウンロードする

        Args:
            gcs_path: GCSパス (gs://bucket/blob)

        Returns:
            ファイルコンテンツ
        """

        path_parts = gcs_path[5:].split("/", 1)
        bucket_name = path_parts[0]
        blob_name = path_parts[1]
        if self._gcs_credentials_path:
            storage_client = storage.Client.from_service_account_json(
                self._gcs_credentials_path
            )
        else:
            storage_client = storage.Client()

        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        def download():
            return blob.download_as_bytes()

        return await asyncio.to_thread(download)

    @private
    async def _download_gdrive_file(self, gdrive_path: str) -> bytes:
        """
        Google Driveファイルをダウンロードする

        Args:
            gdrive_path: Google Driveパス (gdrive://file_id/file_name)

        Returns:
            ファイルコンテンツ
        """

        # パース: gdrive://file_id/file_name
        file_id = gdrive_path.split("/")[2]
        credentials = service_account.Credentials.from_service_account_file(
            self._gdrive_credentials_path,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        service = build("drive", "v3", credentials=credentials)

        def download():
            request = service.files().get_media(fileId=file_id)
            file_buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(file_buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            return file_buffer.getvalue()

        return await asyncio.to_thread(download)

    @private
    async def _upload_to_blob(
        self, blob_name: str, content: bytes, max_retries: int = 3
    ) -> None:
        """
        Azure Blob Storageにアップロードする

        Args:
            blob_name: Blob名
            content: ファイルコンテンツ
            max_retries: 最大リトライ回数

        Raises:
            Exception: アップロードに失敗した場合
        """

        blob_client = self._container_client.get_blob_client(blob_name)
        for attempt in range(1, max_retries + 1):
            try:

                def upload():
                    blob_client.upload_blob(content, overwrite=self._overwrite)

                await asyncio.to_thread(upload)
                return
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(
                        f"アップロードリトライ {attempt}/{max_retries}: {str(e)}"
                    )
                    await asyncio.sleep(2 * attempt)  # 指数バックオフ
                else:
                    raise Exception(
                        f"アップロードに失敗しました（{max_retries}回リトライ）: {str(e)}"
                    ) from e

    @private
    def _print_summary(self, elapsed_time: float) -> None:
        """
        処理結果サマリーを出力する

        Args:
            elapsed_time: 処理時間（秒）
        """

        logger.info("=" * 60)
        logger.info("処理完了")
        logger.info("=" * 60)
        logger.info(f"処理時間: {elapsed_time:.2f}秒")
        logger.info(f"対象ファイル数: {self._stats['total_files']}件")
        logger.info(f"アップロード成功: {self._stats['uploaded_files']}件")
        logger.info(f"スキップ: {self._stats['skipped_files']}件")
        logger.info(f"失敗: {self._stats['failed_files']}件")
        logger.info("=" * 60)
        # エラーログがあれば表示
        if self._error_log:
            logger.error("=" * 60)
            logger.error(f"エラーログ ({len(self._error_log)}件)")
            logger.error("=" * 60)
            for error in self._error_log[:10]:  # 最大10件まで表示
                logger.error(f"ファイル: {error['file']}")
                logger.error(f"エラー: {error['error']}")
                logger.error("-" * 60)


@app.command(help="特許ファイル（XML/PDF）をアップロードする")
def main(
    source_type: SourceType = typer.Option(
        SourceType.LOCAL,
        "--source-type",
        help="データソースタイプ (local/s3/gcs/gdrive)",
    ),
    source_path: str = typer.Option(
        ...,
        "--source-path",
        help="ソースパス（ローカル: /path/to/dir, S3: s3://bucket/path, GCS: gs://bucket/path, GDrive: folder_id）",
    ),
    container: str = typer.Option(
        None,
        "--container",
        help="Blob Storageコンテナ名",
    ),
    purpose: str = typer.Option(
        None,
        "--purpose",
        "-p",
        help="用途 (clearance/whitespace) - 環境変数から自動取得",
    ),
    prefix: str = typer.Option(
        "",
        "--prefix",
        help="アップロード先プレフィックス（フォルダ指定）",
    ),
    file_type: str = typer.Option(
        "both",
        "--file-type",
        help="ファイルタイプ（xml/pdf/both、デフォルト: both）",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存ファイルを上書き（デフォルト: False = スキップ）",
    ),
    max_files: Optional[int] = typer.Option(
        None,
        "--max-files",
        help="処理する最大ファイル数（テスト用）",
    ),
    aws_access_key: Optional[str] = typer.Option(
        None,
        "--aws-access-key",
        envvar="AWS_ACCESS_KEY_ID",
        help="AWS Access Key（S3用）",
    ),
    aws_secret_key: Optional[str] = typer.Option(
        None,
        "--aws-secret-key",
        envvar="AWS_SECRET_ACCESS_KEY",
        help="AWS Secret Key（S3用）",
    ),
    gcs_credentials: Optional[str] = typer.Option(
        None,
        "--gcs-credentials",
        envvar="GOOGLE_APPLICATION_CREDENTIALS",
        help="GCS認証情報JSONファイルパス",
    ),
    gdrive_credentials: Optional[str] = typer.Option(
        None,
        "--gdrive-credentials",
        envvar="GOOGLE_DRIVE_CREDENTIALS",
        help="Google Drive認証情報JSONファイルパス",
    ),
) -> None:
    """
    特許ファイル（XML/PDF）をアップロードする

    Args:
        source_type: データソースタイプ
        source_path: ソースパス
        container: Blob Storageコンテナ名
        purpose: 用途 (clearance/whitespace)
        prefix: アップロード先プレフィックス
        file_type: ファイルタイプ（xml/pdf/both）
        overwrite: 既存ファイル上書きフラグ
        max_files: 最大ファイル数（テスト用）
        aws_access_key: AWS Access Key
        aws_secret_key: AWS Secret Key
        gcs_credentials: GCS認証情報パス
        gdrive_credentials: Google Drive認証情報パス
    """

    # コンテナ名を解決
    resolved_container = _resolve_container_name(container, purpose)

    # ファイル拡張子リストを決定
    if file_type == "xml":
        file_extensions = [".xml"]
    elif file_type == "pdf":
        file_extensions = [".pdf"]
    elif file_type == "both":
        file_extensions = [".xml", ".pdf"]
    else:
        logger.error(f"無効なファイルタイプ: {file_type}（xml/pdf/both のいずれかを指定してください）")
        raise typer.Exit(code=1)

    try:
        uploader = PatentBlobUploader(
            source_type=source_type,
            source_path=source_path,
            container_name=resolved_container,
            prefix=prefix,
            overwrite=overwrite,
            max_files=max_files,
            file_extensions=file_extensions,
            aws_access_key=aws_access_key,
            aws_secret_key=aws_secret_key,
            gcs_credentials_path=gcs_credentials,
            gdrive_credentials_path=gdrive_credentials,
        )
        asyncio.run(uploader.run())
    except Exception as e:
        logger.error(f"エラーが発生しました: {e}")
        raise typer.Exit(code=1) from e


if __name__ == "__main__":
    app()
