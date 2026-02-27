#!/usr/bin/env python3
"""
GCS特許PDF解析結果をDBに登録するスクリプト

- Google Cloud StorageからPDFをダウンロード
- 特許PDFをMCPツール経由で解析
- 解析結果をデータベースに登録
"""

import asyncio

import typer
from pipelines import GCSPatentImportPipeline
from rich.console import Console

from app.enums import ExtractionMode

app = typer.Typer(help="特許PDF解析結果をDBに登録する（GCS対応版）")
console = Console()


@app.command()
def register_single(
    blob_name: str = typer.Argument(
        ...,
        help="GCS内のPDFファイルパス（例: patents/JP2023123456.pdf）",
    ),
    url: str = typer.Option(
        "http://app:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    bucket_name: str | None = typer.Option(
        None,
        "--bucket-name",
        "-b",
        help="GCSバケット名（未指定時は環境変数から取得）",
    ),
    credentials_path: str | None = typer.Option(
        None,
        "--credentials-path",
        "-c",
        help="GCP認証情報ファイルパス（未指定時はデフォルト）",
    ),
    temperature: float = typer.Option(
        0.0,
        "--temperature",
        "-t",
        help="温度パラメータ (0.0-2.0, 0.0推奨: 決定論的)",
        min=0.0,
        max=2.0,
    ),
    mode: ExtractionMode = typer.Option(
        ExtractionMode.TEXT,
        "--mode",
        "-m",
        help="抽出モード (text=Tesseract OCR+LLM[高速・低コスト], vision=Vision API[画像PDF対応・高コスト])",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存データを上書きする",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="詳細出力モード（MCP通信の詳細を表示）",
    ),
) -> None:
    """
    GCSから単一PDFを解析してデータベースに登録する
    """

    try:
        pipeline = GCSPatentImportPipeline(
            base_url=url,
            bucket_name=bucket_name,
            credentials_path=credentials_path,
            console=console,
            verbose=verbose,
        )
        success = asyncio.run(
            pipeline.process_single_pdf(blob_name, temperature, overwrite, mode)
        )
        if not success:
            raise typer.Exit(1)

    except KeyboardInterrupt:
        console.print("\n👋 処理を中断しました", style="yellow")
        raise typer.Exit(0) from None
    except Exception as e:
        console.print(f"\n❌ 致命的エラー: {e}", style="red")
        raise typer.Exit(1) from None


@app.command()
def register_batch(
    prefix: str = typer.Argument(
        ...,
        help="GCS内のプレフィックス（例: patents/）",
    ),
    url: str = typer.Option(
        "http://app:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    bucket_name: str | None = typer.Option(
        None,
        "--bucket-name",
        "-b",
        help="GCSバケット名（未指定時は環境変数から取得）",
    ),
    credentials_path: str | None = typer.Option(
        None,
        "--credentials-path",
        "-c",
        help="GCP認証情報ファイルパス（未指定時はデフォルト）",
    ),
    temperature: float = typer.Option(
        0.0,
        "--temperature",
        "-t",
        help="温度パラメータ (0.0-2.0, 0.0推奨: 決定論的)",
        min=0.0,
        max=2.0,
    ),
    mode: ExtractionMode = typer.Option(
        ExtractionMode.TEXT,
        "--mode",
        "-m",
        help="抽出モード (text=Tesseract OCR+LLM[高速・低コスト], vision=Vision API[画像PDF対応・高コスト])",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存データを上書きする",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="詳細出力モード（MCP通信の詳細を表示）",
    ),
) -> None:
    """
    GCSから複数PDFを一括処理してデータベースに登録する
    """

    try:
        pipeline = GCSPatentImportPipeline(
            base_url=url,
            bucket_name=bucket_name,
            credentials_path=credentials_path,
            console=console,
            verbose=verbose,
        )
        stats = asyncio.run(
            pipeline.process_batch(prefix, temperature, overwrite, mode)
        )
        # 失敗があった場合は終了コード1を返す
        if stats["failed"] > 0:
            raise typer.Exit(1)

    except KeyboardInterrupt:
        console.print("\n👋 処理を中断しました", style="yellow")
        raise typer.Exit(0) from None
    except Exception as e:
        console.print(f"\n❌ 致命的エラー: {e}", style="red")
        raise typer.Exit(1) from None


if __name__ == "__main__":
    app()
