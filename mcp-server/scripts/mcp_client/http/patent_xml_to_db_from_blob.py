#!/usr/bin/env python3
"""
特許XML文書インポートスクリプト（from Azure Blob Storage）

- Azure Blob StorageからXMLをダウンロード
- 特許XMLをパース
- 解析結果をデータベースに登録する
"""

import asyncio

import typer
from pipelines import AzureBlobPatentImportPipeline
from rich.console import Console

app = typer.Typer(help="特許XML文書インポートスクリプト（from Azure Blob Storage）")
console = Console()


@app.command()
def register_single(
    blob_name: str = typer.Argument(
        ...,
        help="Blob Storage内のXMLファイルパス（例: v1/xmls/0007748603.xml）",
    ),
    url: str = typer.Option(
        "http://app:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    container_name: str | None = typer.Option(
        None,
        "--container-name",
        "-c",
        help="Blob Storageコンテナ名",
    ),
    connection_string: str | None = typer.Option(
        None,
        "--connection-string",
        "-s",
        help="Blob Storage接続文字列",
    ),
    temperature: float = typer.Option(
        0.0,
        "--temperature",
        "-t",
        help="温度パラメータ (XMLでは未使用)",
        min=0.0,
        max=2.0,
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
        help="詳細出力モード（通信の詳細を表示）",
    ),
) -> None:
    """
    Azure Blob Storageから単一XML文書をインポートする
    """

    try:
        pipeline = AzureBlobPatentImportPipeline(
            base_url=url,
            container_name=container_name,
            connection_string=connection_string,
            console=console,
            verbose=verbose,
        )
        success = asyncio.run(
            pipeline.process_single_xml(blob_name, temperature, overwrite)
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
        help="Blob Storage内のプレフィックス（例: v1/xmls/）",
    ),
    url: str = typer.Option(
        "http://app:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    container_name: str | None = typer.Option(
        None,
        "--container-name",
        "-c",
        help="Blob Storageコンテナ名",
    ),
    connection_string: str | None = typer.Option(
        None,
        "--connection-string",
        "-s",
        help="Blob Storage接続文字列",
    ),
    temperature: float = typer.Option(
        0.0,
        "--temperature",
        "-t",
        help="温度パラメータ (XMLでは未使用)",
        min=0.0,
        max=2.0,
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存データを上書きする",
    ),
    skip_existing: bool = typer.Option(
        True,
        "--skip-existing/--no-skip-existing",
        help="既に処理済みのファイルをスキップ（デフォルト: True、差分更新向け）",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="詳細出力モード（通信の詳細を表示）",
    ),
) -> None:
    """
    Azure Blob Storageから複数XML文書を一括でインポートする
    """

    try:
        pipeline = AzureBlobPatentImportPipeline(
            base_url=url,
            container_name=container_name,
            connection_string=connection_string,
            console=console,
            verbose=verbose,
        )
        asyncio.run(
            pipeline.process_batch(prefix, temperature, overwrite, skip_existing)
        )
    except KeyboardInterrupt:
        console.print("\n👋 処理を中断しました", style="yellow")
        raise typer.Exit(0) from None
    except Exception as e:
        console.print(f"\n❌ 致命的エラー: {e}", style="red")
        raise typer.Exit(1) from None


if __name__ == "__main__":
    app()
