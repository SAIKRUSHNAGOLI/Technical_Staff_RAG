#!/usr/bin/env python3
"""
PDF構造分析

PDFがテキスト埋め込みか画像のみかを判定します。
"""

import os
import sys
from pathlib import Path

import fitz
import typer
from rich.console import Console
from rich.table import Table

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.decorators.access_control import private

app = typer.Typer(
    help="PDF構造分析ツール",
    add_completion=False,
)


@app.command()
def main(
    pdf_path: str = typer.Argument(
        ...,
        help="分析対象のPDFファイルパス",
    ),
) -> None:
    """
    PDF構造を分析する（コマンドのエントリーポイント）
    """
    analyzer = PdfStructureAnalyzer(Path(pdf_path))
    exit_code = analyzer.run()
    raise typer.Exit(code=exit_code)


class PdfStructureAnalyzer:
    """
    テストクラス（PDF構造分析）
    """

    def __init__(self, pdf_path: Path) -> None:
        """
        コンストラクタ

        Args:
            pdf_path: PDFファイルパス
        """
        self.console = Console()
        self.pdf_path = pdf_path

    def run(self) -> int:
        """
        PDF構造分析を実行する

        Returns:
            終了コード（0=成功、1=失敗）
        """

        # ファイル存在確認
        if not self.pdf_path.exists():
            self.console.print(
                f"❌ PDFファイルが見つかりません: {self.pdf_path}", style="bold red"
            )
            return os.EX_NOINPUT

        self._display_header()

        try:
            doc = fitz.open(self.pdf_path)

            # ページごとに分析
            table, total_text_chars, total_images = self._analyze_pages(doc)

            doc.close()

            # 結果を表示
            self._display_results(table, len(doc), total_text_chars, total_images)

            return os.EX_OK

        except Exception as e:
            self.console.print(f"❌ エラー: {e}", style="bold red")
            return os.EX_SOFTWARE

    @private
    def _display_header(self) -> None:
        """
        ヘッダー情報を表示する

        Returns:
            None
        """
        self.console.print("🔍 PDF構造分析", style="bold blue")
        self.console.print()
        self.console.print(f"📄 ファイル: {self.pdf_path.name}")
        self.console.print(f"📊 サイズ: {self.pdf_path.stat().st_size:,} bytes")
        self.console.print()

    @private
    def _analyze_pages(self, doc) -> tuple[Table, int, int]:
        """
        ページごとに分析を実行する

        Args:
            doc: PDFドキュメント

        Returns:
            分析結果テーブル、合計テキスト文字数、合計画像数
        """

        table = Table(title="ページ別分析結果")
        table.add_column("ページ", style="cyan")
        table.add_column("テキスト文字数", style="green")
        table.add_column("画像数", style="magenta")
        table.add_column("判定", style="yellow")

        total_text_chars = 0
        total_images = 0
        for page_num, page in enumerate(doc, start=1):
            # テキスト抽出
            text = page.get_text()
            text_len = len(text.strip())
            total_text_chars += text_len

            # 画像数カウント
            images = page.get_images()
            image_count = len(images)
            total_images += image_count

            # 判定
            page_type = self._determine_page_type(text_len, image_count)

            table.add_row(
                f"{page_num}",
                f"{text_len:,}",
                f"{image_count}",
                page_type,
            )

        return table, total_text_chars, total_images

    @private
    def _determine_page_type(
        self,
        text_len: int,
        image_count: int,
    ) -> str:
        """
        ページタイプを判定する

        Args:
            text_len: テキスト文字数
            image_count: 画像数

        Returns:
            ページタイプ
        """
        if text_len > 100:
            return "テキスト"
        elif image_count > 0:
            return "画像"
        else:
            return "空"

    @private
    def _display_results(
        self,
        table: Table,
        total_pages: int,
        total_text_chars: int,
        total_images: int,
    ) -> None:
        """
        分析結果を表示する

        Args:
            table: ページ別分析結果テーブル
            total_pages: 合計ページ数
            total_text_chars: 合計テキスト文字数
            total_images: 合計画像数

        Returns:
            None
        """

        self.console.print(table)
        self.console.print()

        # 総合判定
        self.console.print("📊 総合判定:", style="bold")
        self.console.print(f"  合計ページ数: {total_pages}")
        self.console.print(f"  合計テキスト: {total_text_chars:,} 文字")
        self.console.print(f"  合計画像数: {total_images}")
        self.console.print()
        if total_text_chars > 100:
            self.console.print(
                "✅ テキスト埋め込みPDF → PyMuPDF推奨", style="bold green"
            )
        else:
            self.console.print("✅ 画像のみPDF → Vision API推奨", style="bold yellow")


if __name__ == "__main__":
    app()
