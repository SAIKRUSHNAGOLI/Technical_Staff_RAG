#!/usr/bin/env python3
"""
PyMuPDF日本語抽出テスト

日本語埋め込みPDFからPyMuPDFでテキストを抽出し、精度を検証します。
"""

import os
import sys
from pathlib import Path

import fitz
import typer
from rich.console import Console

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.decorators.access_control import private

app = typer.Typer(
    help="PyMuPDF日本語抽出テスト",
    add_completion=False,
)


@app.command()
def main(
    pdf_path: str = typer.Argument(
        ...,
        help="テスト対象のPDFファイルパス（日本語埋め込みPDF）",
    ),
) -> None:
    """
    日本語テキスト抽出テストを実行する
    """
    tester = PyMuPdfJapaneseTester(Path(pdf_path))
    exit_code = tester.run()
    raise typer.Exit(code=exit_code)


class PyMuPdfJapaneseTester:
    """
    テストクラス（PyMuPDF日本語抽出）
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
        テストを実行する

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
            # PDFを開いてテキストを抽出
            doc = fitz.open(self.pdf_path)
            total_text = self._extract_text(doc)
            doc.close()
            # 結果を表示
            self._display_results(total_text)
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

        self.console.print("📖 PyMuPDF日本語抽出テスト", style="bold blue")
        self.console.print()
        self.console.print(f"📄 ファイル: {self.pdf_path.name}")
        self.console.print(f"📊 サイズ: {self.pdf_path.stat().st_size:,} bytes")
        self.console.print()

    @private
    def _extract_text(self, doc) -> str:
        """
        PDFからテキストを抽出する

        Args:
            doc: PDFドキュメント

        Returns:
            抽出したテキスト
        """

        total_text = ""
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text()
            if text and text.strip():
                total_text += text
                self.console.print(
                    f"ページ {page_num}: {len(text)} 文字抽出", style="dim"
                )

        return total_text

    @private
    def _display_results(self, total_text: str) -> None:
        """
        抽出結果を表示する

        Args:
            total_text: 抽出したテキスト

        Returns:
            None
        """

        self.console.print()
        self.console.print("✅ テキスト抽出完了", style="bold green")
        self.console.print(f"📊 合計文字数: {len(total_text)}", style="bold")
        self.console.print()

        # サンプル表示（最初の500文字）
        self.console.print("📝 抽出テキスト（先頭500文字）:", style="bold cyan")
        self.console.print("-" * 60)
        self.console.print(total_text[:500])
        self.console.print("-" * 60)

        # 日本語検証
        self._verify_japanese(total_text)

    @private
    def _verify_japanese(self, text: str) -> None:
        """
        日本語文字が含まれているか検証する

        Args:
            text: テキスト

        Returns:
            None
        """

        japanese_chars = sum(
            1 for c in text if "\u3040" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9faf"
        )
        if japanese_chars > 0:
            ratio = japanese_chars / len(text) * 100
            self.console.print(
                f"✅ 日本語文字: {japanese_chars} 文字 ({ratio:.1f}%)",
                style="bold green",
            )
        else:
            self.console.print(
                "⚠️  日本語文字が検出されませんでした", style="bold yellow"
            )


if __name__ == "__main__":
    app()
