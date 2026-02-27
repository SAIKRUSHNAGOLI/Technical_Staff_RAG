#!/usr/bin/env python3
"""
CLIスクリプト（特許データバッチ投入）

Usage:
    # 基本的な使い方
    python run_batch_ingest.py --prefix v2/xmls/

    # JSON結果出力（監視用）
    python run_batch_ingest.py --prefix v2/xmls/ --output-json

    # テスト実行
    python run_batch_ingest.py --prefix v2/xmls/ --max-files 10
"""

import asyncio
import json
import logging
import sys

import typer

from app.core.config import settings
from scripts.data.ingestion import BatchIngestJob

app = typer.Typer(
    name="run-batch-ingest",
    help="特許データバッチ投入スクリプト",
)

# ログ設定
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

# Azure SDKのHTTPログレベルを設定（デフォルト: WARNING）
azure_log_level = getattr(logging, settings.AZURE_SDK_LOG_LEVEL, logging.WARNING)
logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(
    azure_log_level
)
logging.getLogger("azure").setLevel(azure_log_level)

# Azure OpenAI (openai/httpx) のHTTPログも抑制
logging.getLogger("httpx").setLevel(azure_log_level)
logging.getLogger("openai").setLevel(azure_log_level)

logger = logging.getLogger(__name__)


@app.command(help="特許データバッチ投入ジョブを実行する")
def main(
    prefix: str = typer.Option(
        ...,
        "--prefix",
        help="処理対象のプレフィックス（例: v2/xmls/）",
    ),
    container: str = typer.Option(
        settings.AZURE_STORAGE_CONTAINER_NAME,
        "--container",
        help="Blob Storageコンテナ名",
    ),
    batch_size: int = typer.Option(
        1000,
        "--batch-size",
        help="Azure AI Searchへの一括登録サイズ",
    ),
    skip_existing: bool = typer.Option(
        True,
        "--skip-existing/--no-skip-existing",
        help="既存データをスキップ",
    ),
    max_files: int | None = typer.Option(
        None,
        "--max-files",
        help="処理する最大ファイル数（テスト用）",
    ),
    force_reimport: bool = typer.Option(
        False,
        "--force-reimport",
        help="強制再インポート",
    ),
    max_concurrent: int = typer.Option(
        5,
        "--max-concurrent",
        help="最大並列処理数（デフォルト: 5）",
    ),
    start_index: int | None = typer.Option(
        None,
        "--start-index",
        help="処理開始ファイル番号（1から開始、例: 1）",
    ),
    end_index: int | None = typer.Option(
        None,
        "--end-index",
        help="処理終了ファイル番号（この番号を含む、例: 100なら1-100を処理）",
    ),
    output_json: bool = typer.Option(
        False,
        "--output-json",
        help="JSON形式で結果を出力",
    ),
) -> None:
    """
    特許データバッチ投入ジョブを実行する

    Args:
        prefix: 処理対象のプレフィックス（例: v2/xmls/）
        container: Blob Storageコンテナ名
        batch_size: Azure AI Searchへの一括登録サイズ
        skip_existing: 既存データをスキップ
        max_files: 処理する最大ファイル数（テスト用）
        force_reimport: 強制再インポート
        max_concurrent: 最大並列処理数
        start_index: 処理開始位置（複数プロセス並列実行時に使用）
        end_index: 処理終了位置（複数プロセス並列実行時に使用）
        output_json: JSON形式で結果を出力
    """

    # プレフィックスの正規化
    if prefix == "/":
        logger.warning("ルート全体が指定されています")
        logger.warning(
            f"   コンテナ '{container}' 内の全フォルダ・全ファイルが対象になります"
        )
        logger.warning("   大量のファイルが処理される可能性があります")
        logger.info("全体を対象として処理を開始します...\n")
        prefix = ""  # Blob Storageでは空文字列がルートを意味する

    # 範囲指定のログ出力
    if start_index is not None or end_index is not None:
        range_info = (
            f"範囲指定: [{start_index or 0} - {end_index or '末尾'}] (末尾は含まない)"
        )
        logger.info(range_info)

    # ジョブを実行する
    job = BatchIngestJob(
        prefix=prefix,
        container=container,
        batch_size=batch_size,
        skip_existing=skip_existing,
        max_files=max_files,
        force_reimport=force_reimport,
        max_concurrent=max_concurrent,
        start_index=start_index,
        end_index=end_index,
    )
    success = asyncio.run(job.run())

    # 結果を出力する
    if output_json:
        summary = job.get_summary()
        print(json.dumps(summary, ensure_ascii=False, indent=2))

    if not success:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
