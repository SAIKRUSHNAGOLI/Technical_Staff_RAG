#!/usr/bin/env python3
"""
日本語埋め込みPDF生成

PyMuPDFテスト用の日本語埋め込みPDFを生成します。
"""

import os
import sys
from pathlib import Path

import typer
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from rich.console import Console

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.decorators.access_control import private

app = typer.Typer(
    help="日本語埋め込みPDF生成ツール",
    add_completion=False,
)


@app.command()
def main(
    output_path: str = typer.Option(
        "japanese_embedded_test.pdf",
        "--output",
        "-o",
        help="出力PDFファイルパス",
    ),
) -> None:
    """
    日本語埋め込みPDFを生成する
    """
    generator = JapanesePdfGenerator(Path(output_path))
    exit_code = generator.run()
    raise typer.Exit(code=exit_code)


class JapanesePdfGenerator:
    """
    テストクラス（日本語埋め込みPDF生成）
    """

    # 日本語フォント候補パス
    FONT_PATHS = [
        # Linux (Docker) - IPA Gothic (TTF形式)
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
        "/usr/share/fonts/opentype/ipafont-mincho/ipam.ttf",
        # macOS
        "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ]

    # PDFに書き込むテキスト
    SAMPLE_TEXT = [
        "【特許請求の範囲】",
        "",
        "【請求項1】",
        "半導体基板と、",
        "前記半導体基板上に形成された絶縁膜と、",
        "前記絶縁膜上に形成された配線層と、",
        "を備えることを特徴とする半導体装置。",
        "",
        "【請求項2】",
        "請求項1に記載の半導体装置において、",
        "前記配線層は、銅を主成分とする材料で形成されていることを特徴とする半導体装置。",
    ]

    def __init__(self, output_path: Path) -> None:
        """
        コンストラクタ

        Args:
            output_path: 出力ファイルパス
        """
        self.console = Console()
        self.output_path = output_path

    def run(self) -> int:
        """
        日本語埋め込みPDFを生成する

        Returns:
            終了コード（0=成功、1=失敗）
        """

        self.console.print("📄 日本語埋め込みPDF生成", style="bold blue")
        self.console.print()

        try:
            # 日本語フォントを探す
            font_path = self._find_japanese_font()
            # PDFを作成
            c = canvas.Canvas(str(self.output_path), pagesize=A4)
            # フォントを設定
            self._setup_font(c, font_path)
            # テキストを描画
            self._draw_text(c)
            c.save()

            # 完了メッセージ
            self._display_completion_message()

            return os.EX_OK

        except Exception as e:
            self.console.print(f"❌ エラー: {e}", style="bold red")
            return os.EX_SOFTWARE

    @private
    def _find_japanese_font(self) -> str | None:
        """
        日本語フォントを探す

        Returns:
            フォントパス
        """

        for path in self.FONT_PATHS:
            if Path(path).exists():
                self.console.print(f"✅ フォント発見: {path}", style="green")
                return path

        self.console.print("⚠️  日本語フォントが見つかりません", style="yellow")
        self.console.print(
            "   デフォルトフォントを使用します（文字化けの可能性）", style="dim"
        )
        return None

    @private
    def _setup_font(
        self,
        c: canvas.Canvas,
        font_path: str | None,
    ) -> None:
        """
        フォントを設定する

        Args:
            c: Canvasオブジェクト
            font_path: フォントパス
        """

        if font_path:
            try:
                # TTCファイルの場合はサブフォントを指定
                if font_path.endswith(".ttc"):
                    pdfmetrics.registerFont(
                        TTFont("Japanese", font_path, subfontIndex=0)
                    )
                else:
                    pdfmetrics.registerFont(TTFont("Japanese", font_path))

                c.setFont("Japanese", 12)
                self.console.print("✅ フォント登録成功", style="green")
            except Exception as e:
                self.console.print(f"⚠️  フォント登録失敗: {e}", style="yellow")
                self.console.print("   デフォルトフォント使用", style="dim")
                c.setFont("Helvetica", 12)
        else:
            c.setFont("Helvetica", 12)

    @private
    def _draw_text(self, c: canvas.Canvas) -> None:
        """
        テキストを描画する

        Args:
            c: Canvasオブジェクト
        """

        y = 800
        for line in self.SAMPLE_TEXT:
            c.drawString(50, y, line)
            y -= 20

    @private
    def _display_completion_message(self) -> None:
        """
        完了メッセージを表示する

        Returns:
            None
        """

        self.console.print()
        self.console.print(f"✅ PDF生成完了: {self.output_path}", style="bold green")
        self.console.print(
            f"📊 サイズ: {self.output_path.stat().st_size:,} bytes", style="dim"
        )


if __name__ == "__main__":
    app()
