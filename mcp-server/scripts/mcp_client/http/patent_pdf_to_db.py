#!/usr/bin/env python3
"""
特許PDF解析結果をDBに登録するスクリプト

- 特許PDFをMCPツール経由で解析
- 解析結果をデータベースに登録
"""

import asyncio
from pathlib import Path

import typer
from pipelines import LocalPatentImportPipeline
from rich.console import Console

from app.enums import ExtractionMode

app = typer.Typer(help="特許PDF解析結果をDBに登録する")
console = Console()


@app.command()
def register(
    pdf_path: str = typer.Argument(
        ...,
        help="PDFファイルのパス",
    ),
    url: str = typer.Option(
        "http://app:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL",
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
) -> None:
    """
    特許PDFを解析してデータベースに登録する

    Args:
        pdf_path: PDFファイルのパス
        url: MCPサーバーのURL
        temperature: 温度パラメータ (0.0-2.0)
        mode: 抽出モード（ExtractionMode.TEXT または ExtractionMode.VISION）
        overwrite: 既存データを上書きするか
    """

    try:
        pdf_path_obj = Path(pdf_path)
        pipeline = LocalPatentImportPipeline(base_url=url, console=console)
        success = asyncio.run(pipeline.run(pdf_path_obj, temperature, overwrite, mode))
        if not success:
            raise typer.Exit(1)

    except KeyboardInterrupt:
        console.print("\n👋 処理を中断しました", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
