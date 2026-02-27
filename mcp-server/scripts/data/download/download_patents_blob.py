#!/usr/bin/env python3
"""
Azure Blob Storage 特許データダウンロードスクリプト

Azure Blob Storage から特許XMLファイルをローカルディレクトリにダウンロードします。

Usage:
    cd mcp-server
    # デフォルト設定でダウンロード
    uv run python scripts/data/download/download_patents_blob.py

    # カスタム設定でダウンロード
    uv run python scripts/data/download/download_patents_blob.py \
        --output-dir /custom/path \
        --prefix v2/xmls/specific-folder \
        --max-concurrent 10

    # 既存ファイルを上書き
    uv run python scripts/data/download/download_patents_blob.py --overwrite
"""

import asyncio
import logging
import os
import sys
import time
from pathlib import Path
from typing import Optional

import typer
from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

# 環境変数から設定を取得
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
AZURE_STORAGE_CONTAINER_NAME = os.getenv("AZURE_STORAGE_CONTAINER_NAME", "dataset")

app = typer.Typer(
    name="download-patents-blob",
    help="Azure Blob Storage 特許データダウンロードスクリプト",
)

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


class PatentBlobDownloader:
    """
    Azure Blob Storage から特許XMLファイルをダウンロードするクラス

    Features:
        - セミパラレルダウンロード（同時実行数制限）
        - 既存ファイルスキップ機能
        - 自動リトライ（指数バックオフ）
        - ディレクトリ構造の保持
        - 詳細なログ出力と統計情報
    """

    def __init__(
        self,
        output_dir: str,
        container_name: str,
        prefix: str = "v2/xmls",
        overwrite: bool = False,
        max_concurrent: int = 5,
        max_files: Optional[int] = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            output_dir: ダウンロード先ディレクトリ
            container_name: Blob Storageコンテナ名
            prefix: ダウンロード対象のBlobプレフィックス
            overwrite: 既存ファイル上書きフラグ（False = スキップ）
            max_concurrent: 最大同時ダウンロード数（セミパラレル）
            max_files: 最大ファイル数（テスト用、Noneの場合は全件）
        """

        # 設定チェック
        if not AZURE_STORAGE_CONNECTION_STRING:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING is not set in .env")

        self._output_dir = Path(output_dir)
        self._container_name = container_name
        self._prefix = prefix.rstrip("/")  # 末尾のスラッシュを削除
        self._overwrite = overwrite
        self._max_concurrent = max_concurrent
        self._max_files = max_files

        # Azure Blob Storageクライアント
        self._blob_service_client = BlobServiceClient.from_connection_string(
            AZURE_STORAGE_CONNECTION_STRING
        )
        self._container_client = self._blob_service_client.get_container_client(
            container_name
        )

        # 統計情報
        self._stats = {
            "total_files": 0,
            "downloaded_files": 0,
            "skipped_files": 0,
            "failed_files": 0,
        }

        # エラーログ
        self._error_log: list[dict[str, str]] = []

        # セミパラレル制御用セマフォ
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def download_all(self) -> None:
        """
        メイン処理: Blob一覧を取得してダウンロードする
        """

        logger.info("=" * 60)
        logger.info("Azure Blob Storage ダウンロード処理を開始します")
        logger.info("=" * 60)
        logger.info(f"コンテナ: {self._container_name}")
        logger.info(f"プレフィックス: {self._prefix}")
        logger.info(f"ダウンロード先: {self._output_dir}")
        logger.info(f"上書き: {self._overwrite}")
        logger.info(f"最大同時ダウンロード数: {self._max_concurrent}")
        if self._max_files:
            logger.info(f"最大ファイル数: {self._max_files} (テストモード)")
        logger.info("=" * 60)

        start_time = time.time()
        try:
            # 出力ディレクトリを作成
            self._output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"出力ディレクトリを作成しました: {self._output_dir}")

            # Blob一覧を取得
            blob_names = await self._list_blobs()
            if not blob_names:
                logger.warning("ダウンロード対象のファイルが見つかりませんでした")
                return

            logger.info(f"ダウンロード対象ファイル数: {len(blob_names)}件")
            logger.info("=" * 60)

            # セミパラレルでダウンロード
            tasks = [
                self._download_blob_with_semaphore(blob_name, idx, len(blob_names))
                for idx, blob_name in enumerate(blob_names, 1)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)

        except Exception as e:
            logger.error(f"ダウンロード処理でエラーが発生しました: {e}")
            raise
        finally:
            # 結果サマリー表示
            elapsed_time = time.time() - start_time
            self._print_summary(elapsed_time)

    async def _list_blobs(self) -> list[str]:
        """
        指定プレフィックス配下の全Blobを取得する

        Returns:
            Blob名のリスト
        """

        logger.info(f"Blob一覧を取得中... (prefix: {self._prefix})")

        def list_blobs_sync():
            blob_names = []
            blob_list = self._container_client.list_blobs(name_starts_with=self._prefix)
            for blob in blob_list:
                # 以下をスキップ:
                # 1. ディレクトリエントリ（名前が/で終わるもの）
                # 2. 空ファイル（サイズが0のもの）
                # 3. .xmlで終わらないファイル（XMLファイル以外）
                if blob.name.endswith("/"):
                    continue
                if blob.size == 0:
                    continue
                if not blob.name.lower().endswith(".xml"):
                    continue

                blob_names.append(blob.name)
                # 最大ファイル数チェック
                if self._max_files and len(blob_names) >= self._max_files:
                    logger.info(f"最大ファイル数({self._max_files})に達しました")
                    break
            return blob_names

        blob_names = await asyncio.to_thread(list_blobs_sync)
        self._stats["total_files"] = len(blob_names)
        return blob_names

    async def _download_blob_with_semaphore(
        self, blob_name: str, idx: int, total: int
    ) -> None:
        """
        セマフォを使用してBlobをダウンロードする（セミパラレル制御）

        Args:
            blob_name: Blob名
            idx: インデックス（進捗表示用）
            total: 総ファイル数（進捗表示用）
        """

        async with self._semaphore:
            await self._download_single_blob(blob_name, idx, total)

    async def _download_single_blob(self, blob_name: str, idx: int, total: int) -> None:
        """
        単一のBlobをダウンロードしてローカルに保存する

        Args:
            blob_name: Blob名
            idx: インデックス（進捗表示用）
            total: 総ファイル数（進捗表示用）
        """

        try:
            # ローカルファイルパスを生成
            local_path = self._output_dir / blob_name

            # 既存ファイルチェック
            if not self._overwrite and local_path.exists():
                logger.info(f"[{idx}/{total}] ⏭️  スキップ（既存）: {blob_name}")
                self._stats["skipped_files"] += 1
                return

            # Blobをダウンロード
            logger.info(f"[{idx}/{total}] ⬇️  ダウンロード中: {blob_name}")
            blob_content = await self._download_blob_safe(blob_name)

            # ローカルファイルに保存
            await self._save_to_file(local_path, blob_content)

            self._stats["downloaded_files"] += 1
            logger.info(f"[{idx}/{total}] ✅ ダウンロード完了: {blob_name}")

        except Exception as e:
            logger.error(f"[{idx}/{total}] ❌ ダウンロード失敗: {blob_name} - {str(e)}")
            self._stats["failed_files"] += 1
            self._error_log.append(
                {
                    "file": blob_name,
                    "error": str(e),
                }
            )

    async def _download_blob_safe(self, blob_name: str, max_retries: int = 3) -> bytes:
        """
        Blobをダウンロードする（リトライ機能付き）

        Args:
            blob_name: Blob名
            max_retries: 最大リトライ回数

        Returns:
            Blobコンテンツ（バイト列）

        Raises:
            Exception: ダウンロードに失敗した場合
        """

        blob_client = self._container_client.get_blob_client(blob_name)

        for attempt in range(1, max_retries + 1):
            try:

                def download():
                    blob_data = blob_client.download_blob()
                    return blob_data.readall()

                return await asyncio.to_thread(download)

            except ResourceNotFoundError:
                raise Exception(f"Blob not found: {blob_name}")
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(
                        f"ダウンロードリトライ {attempt}/{max_retries}: {blob_name} - {str(e)}"
                    )
                    await asyncio.sleep(2 * attempt)  # 指数バックオフ
                else:
                    raise Exception(
                        f"ダウンロードに失敗しました（{max_retries}回リトライ）: {str(e)}"
                    ) from e

    async def _save_to_file(self, local_path: Path, content: bytes) -> None:
        """
        Blobコンテンツをローカルファイルに保存する

        Args:
            local_path: ローカルファイルパス
            content: ファイルコンテンツ
        """

        def save():
            # 親ディレクトリを作成
            local_path.parent.mkdir(parents=True, exist_ok=True)
            # ファイルを保存
            with open(local_path, "wb") as f:
                f.write(content)

        await asyncio.to_thread(save)

    def _print_summary(self, elapsed_time: float) -> None:
        """
        処理結果サマリーを出力する

        Args:
            elapsed_time: 処理時間（秒）
        """

        logger.info("=" * 60)
        logger.info("ダウンロード処理完了")
        logger.info("=" * 60)
        logger.info(f"処理時間: {elapsed_time:.2f}秒")
        logger.info(f"対象ファイル数: {self._stats['total_files']}件")
        logger.info(f"ダウンロード成功: {self._stats['downloaded_files']}件")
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


@app.command(help="Azure Blob Storageから特許XMLファイルをダウンロードする")
def main(
    output_dir: str = typer.Option(
        "/Users/sudamasahiro/Desktop/azure-blob-data/",
        "--output-dir",
        help="ダウンロード先ディレクトリ",
    ),
    container: str = typer.Option(
        AZURE_STORAGE_CONTAINER_NAME,
        "--container",
        help=f"Blob Storageコンテナ名（デフォルト: {AZURE_STORAGE_CONTAINER_NAME}）",
    ),
    prefix: str = typer.Option(
        "v2/xmls",
        "--prefix",
        help="ダウンロード対象のBlobプレフィックス",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存ファイルを上書き（デフォルト: False = スキップ）",
    ),
    max_concurrent: int = typer.Option(
        5,
        "--max-concurrent",
        help="最大同時ダウンロード数（セミパラレル）",
    ),
    max_files: Optional[int] = typer.Option(
        None,
        "--max-files",
        help="処理する最大ファイル数（テスト用、Noneの場合は全件）",
    ),
) -> None:
    """
    Azure Blob Storageから特許XMLファイルをダウンロードする

    Args:
        output_dir: ダウンロード先ディレクトリ
        container: Blob Storageコンテナ名
        prefix: ダウンロード対象のBlobプレフィックス
        overwrite: 既存ファイル上書きフラグ
        max_concurrent: 最大同時ダウンロード数
        max_files: 最大ファイル数（テスト用）
    """

    try:
        downloader = PatentBlobDownloader(
            output_dir=output_dir,
            container_name=container,
            prefix=prefix,
            overwrite=overwrite,
            max_concurrent=max_concurrent,
            max_files=max_files,
        )
        asyncio.run(downloader.download_all())
    except Exception as e:
        logger.error(f"エラーが発生しました: {e}")
        raise typer.Exit(code=1) from e


if __name__ == "__main__":
    app()
