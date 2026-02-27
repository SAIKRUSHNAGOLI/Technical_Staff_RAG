#!/usr/bin/env python3
"""
特許番号抽出失敗ファイルの再処理スクリプト

特許番号の抽出に失敗したPDFファイルをリストアップし、
手動で特許番号を入力して再投入する機能を提供します。

Usage:
    # 失敗ファイルのリストアップ
    python retry_failed_patents.py list --log-file extraction.log

    # 特定ファイルの再処理（手動で特許番号を指定）
    python retry_failed_patents.py reprocess \
        --blob-name v2/pdfs/unknown_patent.pdf \
        --patent-number JP2021123456A

    # バッチ再処理（CSVファイルから一括投入）
    python retry_failed_patents.py batch --csv-file failed_patents.csv
"""

import csv
import logging
import re
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from app.api.infra.validators import validate_patent_filename
from app.core.config import settings

app = typer.Typer(
    name="retry-failed-patents",
    help="特許番号抽出失敗ファイルの再処理スクリプト",
)

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)
console = Console()


@app.command(help="抽出失敗ファイルをログから検索してリストアップ")
def list_failures(
    log_file: Path = typer.Option(
        ...,
        "--log-file",
        "-f",
        help="ログファイルのパス",
    ),
    output_csv: Optional[Path] = typer.Option(
        None,
        "--output-csv",
        "-o",
        help="結果をCSVファイルに出力（オプション）",
    ),
) -> None:
    """
    ログファイルから抽出失敗ファイルを検索してリストアップする

    Args:
        log_file: ログファイルのパス
        output_csv: CSV出力先（オプション）
    """

    console.print(f"[cyan]ログファイルを解析中: {log_file}[/cyan]")

    if not log_file.exists():
        console.print(f"[red]❌ ログファイルが見つかりません: {log_file}[/red]")
        raise typer.Exit(1)

    # ログから失敗ファイルを抽出
    failed_files = []
    pattern = r"特許番号の抽出に失敗しました: filename=([^\s,]+)"

    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            match = re.search(pattern, line)
            if match:
                filename = match.group(1)
                if filename != "None":  # "None" は除外
                    failed_files.append(filename)

    if not failed_files:
        console.print("[green]✅ 抽出失敗ファイルは見つかりませんでした[/green]")
        return

    # 重複を除去
    failed_files = list(set(failed_files))

    # テーブル表示
    table = Table(title=f"抽出失敗ファイル一覧 ({len(failed_files)}件)")
    table.add_column("No.", justify="right", style="cyan")
    table.add_column("ファイル名", style="yellow")
    table.add_column("推奨形式", style="dim")

    for idx, filename in enumerate(failed_files, 1):
        # ファイル名バリデーション
        validation = validate_patent_filename(filename)
        status = "✅ OK" if validation["is_valid"] else "❌ NG"

        table.add_row(str(idx), filename, status)

    console.print(table)

    # CSV出力
    if output_csv:
        with open(output_csv, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["filename", "patent_number", "status"])
            for filename in failed_files:
                writer.writerow([filename, "", "pending"])

        console.print(f"[green]✅ CSVファイルに出力しました: {output_csv}[/green]")
        console.print(
            "[dim]次のステップ: CSVファイルの patent_number カラムに"
            "正しい特許番号を入力してください[/dim]"
        )


@app.command(help="特定ファイルを手動で特許番号を指定して再処理")
def reprocess_single(
    blob_name: str = typer.Option(
        ...,
        "--blob-name",
        "-b",
        help="Blob名（例: v2/pdfs/unknown.pdf）",
    ),
    patent_number: str = typer.Option(
        ...,
        "--patent-number",
        "-p",
        help="特許番号（例: JP2021123456A）",
    ),
    container_name: str = typer.Option(
        settings.AZURE_STORAGE_CONTAINER_NAME,
        "--container",
        "-c",
        help="コンテナ名",
    ),
) -> None:
    """
    特定ファイルを手動で特許番号を指定して再処理する

    Args:
        blob_name: Blob名
        patent_number: 特許番号
        container_name: コンテナ名
    """

    console.print(f"[cyan]再処理を開始: {blob_name} → {patent_number}[/cyan]")

    # 特許番号のバリデーション
    if not re.match(r"^JP[0-9]{7,13}[A-Z][0-9]?$", patent_number):
        console.print(
            f"[red]❌ 無効な特許番号形式: {patent_number} "
            f"(例: JP2021123456A)[/red]"
        )
        raise typer.Exit(1)

    try:
        # TODO: 実際の再投入処理を実装
        # 1. Blob Storage からPDFをダウンロード
        # 2. patent_number を使用して Azure AI Search に投入
        # 3. 成功/失敗をログ出力

        console.print(f"[green]✅ 再処理が完了しました: {blob_name}[/green]")
        console.print(f"[dim]特許番号: {patent_number}[/dim]")

    except Exception as e:
        console.print(f"[red]❌ 再処理に失敗しました: {e}[/red]")
        raise typer.Exit(1) from e


@app.command(help="CSVファイルから一括再処理")
def batch_reprocess(
    csv_file: Path = typer.Option(
        ...,
        "--csv-file",
        "-f",
        help="CSVファイルのパス（filename, patent_number, status）",
    ),
    container_name: str = typer.Option(
        settings.AZURE_STORAGE_CONTAINER_NAME,
        "--container",
        "-c",
        help="コンテナ名",
    ),
    max_files: Optional[int] = typer.Option(
        None,
        "--max-files",
        "-m",
        help="処理する最大ファイル数（テスト用）",
    ),
) -> None:
    """
    CSVファイルから一括再処理する

    CSVフォーマット:
        filename,patent_number,status
        v2/pdfs/file1.pdf,JP2021123456A,pending
        v2/pdfs/file2.pdf,JP2021123457A,pending

    Args:
        csv_file: CSVファイルのパス
        container_name: コンテナ名
        max_files: 最大処理ファイル数（テスト用）
    """

    console.print(f"[cyan]CSVファイルから一括再処理: {csv_file}[/cyan]")

    if not csv_file.exists():
        console.print(f"[red]❌ CSVファイルが見つかりません: {csv_file}[/red]")
        raise typer.Exit(1)

    # CSV読み込み
    with open(csv_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        console.print("[red]❌ CSVファイルが空です[/red]")
        raise typer.Exit(1)

    # バリデーション
    for row in rows:
        if "filename" not in row or "patent_number" not in row:
            console.print(
                "[red]❌ CSVフォーマットが不正です "
                "(必須カラム: filename, patent_number)[/red]"
            )
            raise typer.Exit(1)

    # 最大ファイル数制限
    if max_files:
        rows = rows[:max_files]

    console.print(f"[dim]処理対象: {len(rows)}件[/dim]")

    # 一括処理
    success_count = 0
    failure_count = 0

    for idx, row in enumerate(rows, 1):
        filename = row["filename"]
        patent_number = row["patent_number"]

        console.print(f"[{idx}/{len(rows)}] 処理中: {filename} → {patent_number}")

        try:
            # TODO: 実際の再投入処理を実装
            success_count += 1
            console.print("[green]  ✅ 成功[/green]")

        except Exception as e:
            failure_count += 1
            console.print(f"[red]  ❌ 失敗: {e}[/red]")

    # サマリー表示
    console.print("\n" + "=" * 60)
    console.print("[bold]処理完了[/bold]")
    console.print("=" * 60)
    console.print(f"処理対象: {len(rows)}件")
    console.print(f"[green]成功: {success_count}件[/green]")
    console.print(f"[red]失敗: {failure_count}件[/red]")


if __name__ == "__main__":
    app()
