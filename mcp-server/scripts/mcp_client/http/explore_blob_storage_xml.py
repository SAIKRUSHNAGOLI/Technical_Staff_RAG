#!/usr/bin/env python3
"""
XMLファイル探索スクリプト（from Azure Blob Storage）

- Azure Blob Storage内のXMLファイルをリストアップする
- サンプルファイルをダウンロードして構造を確認する
"""

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from app.api.infra.adapters import AzureBlobStorageAdapter
from app.api.infra.services import AzureBlobStorageService

app = typer.Typer(help="XMLファイル探索スクリプト（from Azure Blob Storage）")
console = Console()


async def explore_xml_files(
    prefix: str = "",
    download_sample: bool = False,
    sample_count: int = 2,
) -> None:
    """
    Azure Blob Storage内のXMLファイルを探索する

    Args:
        prefix: 探索するプレフィックス
        download_sample: サンプルファイルをダウンロードするか
        sample_count: ダウンロードするサンプル数
    """

    console.print("🔍 Azure Blob StorageのXMLファイルを探索中...", style="bold blue")

    try:
        # Azure Blob Storageアダプターとサービスを初期化
        adapter = AzureBlobStorageAdapter()
        service = AzureBlobStorageService(adapter)

        # XMLファイルのリストを取得
        console.print(f"\n📋 プレフィックス '{prefix}' でXMLファイルを検索中...")
        xml_files = await service.list_xml_files(prefix=prefix)

        if not xml_files:
            console.print("❌ XMLファイルが見つかりませんでした", style="red")
            return

        # 結果を表示
        console.print(
            f"\n✅ {len(xml_files)} 件のXMLファイルが見つかりました", style="bold green"
        )

        # テーブル形式で表示
        table = Table(
            title="XMLファイル一覧", show_header=True, header_style="bold cyan"
        )
        table.add_column("No.", justify="right", style="cyan", width=6)
        table.add_column("ファイルパス", overflow="fold")

        for idx, xml_file in enumerate(xml_files[:50], 1):  # 最初の50件のみ表示
            table.add_row(str(idx), xml_file)

        console.print(table)

        if len(xml_files) > 50:
            console.print(
                f"\n⚠️  他に {len(xml_files) - 50} 件のファイルがあります",
                style="yellow",
            )

        # サンプルファイルのダウンロード
        if download_sample and xml_files:
            console.print(
                f"\n📥 サンプルファイルを {sample_count} 件ダウンロード中...",
                style="bold blue",
            )
            samples = xml_files[:sample_count]

            for idx, sample_file in enumerate(samples, 1):
                try:
                    console.print(f"\n[{idx}/{len(samples)}] {sample_file}")
                    xml_data = await service.download_xml(sample_file)

                    # ファイルサイズを表示
                    size_kb = len(xml_data) / 1024
                    console.print(f"  ファイルサイズ: {size_kb:.2f} KB", style="dim")

                    # 最初の500文字を表示
                    xml_str = xml_data.decode("utf-8", errors="ignore")
                    preview = xml_str[:500]
                    console.print(f"  プレビュー:\n{preview}...", style="dim")

                    # サンプルファイルを保存
                    output_dir = Path(__file__).parent / "samples" / "xml"
                    output_dir.mkdir(parents=True, exist_ok=True)
                    output_file = output_dir / f"sample_{idx}.xml"

                    with open(output_file, "wb") as f:
                        f.write(xml_data)

                    console.print(f"  ✅ 保存しました: {output_file}", style="green")

                except Exception as e:
                    console.print(f"  ❌ ダウンロードエラー: {e}", style="red")

    except ValueError as e:
        console.print(f"❌ 設定エラー: {e}", style="red")
        console.print(
            "\n環境変数 AZURE_STORAGE_CONNECTION_STRING と AZURE_STORAGE_CONTAINER_NAME が設定されているか確認してください",
            style="yellow",
        )
    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        import traceback

        console.print(traceback.format_exc(), style="dim red")

    console.print("\n🏁 探索完了", style="bold green")


@app.command()
def explore(
    prefix: str = typer.Option(
        "",
        "--prefix",
        "-p",
        help="探索するプレフィックス（例: 'patents/'）",
    ),
    download_sample: bool = typer.Option(
        False,
        "--download-sample",
        "-d",
        help="サンプルファイルをダウンロードする",
    ),
    sample_count: int = typer.Option(
        2,
        "--sample-count",
        "-n",
        help="ダウンロードするサンプル数",
        min=1,
        max=10,
    ),
) -> None:
    """
    Azure Blob Storage内のXMLファイルを探索する

    Examples:
        # 全てのXMLファイルをリストアップ
        $ python explore_blob_storage_xml.py explore

        # プレフィックスを指定して探索
        $ python explore_blob_storage_xml.py explore --prefix "patents/"

        # サンプルファイルをダウンロード
        $ python explore_blob_storage_xml.py explore --download-sample --sample-count 3
    """
    try:
        asyncio.run(explore_xml_files(prefix, download_sample, sample_count))
    except KeyboardInterrupt:
        console.print("\n👋 探索を中断しました", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
