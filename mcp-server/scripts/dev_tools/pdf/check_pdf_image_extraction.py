#!/usr/bin/env python3
"""
PDF画像抽出テスト

PDFから埋め込まれた画像を抽出し、詳細情報を表示します。
化学構造式などの画像が正しく抽出できるかを検証します。
"""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import fitz
import typer
from rich.console import Console
from rich.table import Table

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.decorators.access_control import private

app = typer.Typer(
    help="PDF画像抽出テスト",
    add_completion=False,
)


@dataclass
class ImageInfo:
    """
    画像情報
    """

    xref: int
    image_data: bytes
    image_format: str
    width: int
    height: int
    page_number: int
    position_x: float
    position_y: float
    bbox_width: float
    bbox_height: float


@app.command()
def main(
    pdf_path: str = typer.Argument(
        ...,
        help="テスト対象のPDFファイルパス",
    ),
    output_dir: str = typer.Option(
        "/tmp/pdf_images",
        "--output",
        "-o",
        help="抽出した画像の保存先ディレクトリ",
    ),
    save_images: bool = typer.Option(
        True,
        "--save/--no-save",
        help="画像をファイルとして保存するか",
    ),
) -> None:
    """
    PDF画像抽出テストを実行する
    """

    extractor = PdfImageExtractor(
        pdf_path=Path(pdf_path),
        output_dir=Path(output_dir),
        save_images=save_images,
    )
    exit_code = extractor.run()
    raise typer.Exit(code=exit_code)


class PdfImageExtractor:
    """
    PDF画像抽出クラス
    """

    def __init__(
        self,
        pdf_path: Path,
        output_dir: Path,
        save_images: bool,
    ) -> None:
        """
        コンストラクタ

        Args:
            pdf_path: PDFファイルパス
            output_dir: 画像保存先ディレクトリ
            save_images: 画像を保存するか
        """
        self._console = Console()
        self._pdf_path = pdf_path
        self._output_dir = output_dir
        self._save_images = save_images

    def run(self) -> int:
        """
        画像抽出を実行する

        Returns:
            終了コード（0=成功、1=失敗）
        """

        # ファイル存在確認
        if not self._pdf_path.exists():
            self._console.print(
                f"エラー: PDFファイルが見つかりません: {self._pdf_path}",
                style="bold red",
            )
            return os.EX_NOINPUT

        self._display_header()
        try:
            # PDFを開いて画像を抽出
            doc = fitz.open(self._pdf_path)
            images = self._extract_images(doc)
            doc.close()

            # 結果を表示
            self._display_results(images)

            # 画像を保存
            if self._save_images and images:
                self._save_images(images)

            return os.EX_OK
        except Exception as e:
            self._console.print(f"エラー: {e}", style="bold red")
            import traceback

            self._console.print(traceback.format_exc(), style="dim red")
            return os.EX_SOFTWARE

    @private
    def _display_header(self) -> None:
        """
        ヘッダー情報を表示する

        Returns:
            None
        """
        self._console.print("PDF画像抽出テスト", style="bold blue")
        self._console.print()
        self._console.print(f"ファイル: {self._pdf_path.name}")
        self._console.print(f"サイズ: {self._pdf_path.stat().st_size:,} bytes")
        self._console.print()

    @private
    def _extract_images(self, doc: fitz.Document) -> list[ImageInfo]:
        """
        PDFから画像を抽出する

        Args:
            doc: PDFドキュメント

        Returns:
            抽出した画像情報のリスト
        """

        images = []
        for page_num, page in enumerate(doc, start=1):
            self._console.print(f"ページ {page_num} を処理中...", style="dim")
            # ページ内の画像リストを取得
            image_list = page.get_images(full=True)
            for img_index, img_info in enumerate(image_list):
                xref = img_info[0]  # 画像のxref（ID）
                # 画像データを抽出
                try:
                    base_image = doc.extract_image(xref)
                    image_data = base_image["image"]
                    image_format = base_image["ext"]
                    width = base_image["width"]
                    height = base_image["height"]

                    # 画像の位置情報を取得（bbox）
                    # get_image_bbox は画像のxrefから位置を取得
                    bbox = page.get_image_bbox(img_info)
                    position_x = bbox.x0
                    position_y = bbox.y0
                    bbox_width = bbox.width
                    bbox_height = bbox.height

                    images.append(
                        ImageInfo(
                            xref=xref,
                            image_data=image_data,
                            image_format=image_format,
                            width=width,
                            height=height,
                            page_number=page_num,
                            position_x=position_x,
                            position_y=position_y,
                            bbox_width=bbox_width,
                            bbox_height=bbox_height,
                        )
                    )

                    self._console.print(
                        f"  画像 {img_index + 1}: {image_format.upper()} "
                        f"{width}x{height}px @ ({position_x:.1f}, {position_y:.1f})",
                        style="dim green",
                    )
                except Exception as e:
                    self._console.print(
                        f"  画像 {img_index + 1} の抽出に失敗: {e}", style="dim red"
                    )

        return images

    @private
    def _display_results(self, images: list[ImageInfo]) -> None:
        """
        抽出結果を表示する

        Args:
            images: 抽出した画像情報
        """

        self._console.print()
        self._console.print("画像抽出完了", style="bold green")
        self._console.print(f"抽出した画像数: {len(images)}", style="bold")
        self._console.print()
        if not images:
            self._console.print("画像が見つかりませんでした", style="yellow")
            return

        # テーブルで表示
        table = Table(title="抽出した画像一覧")
        table.add_column("No", justify="right", style="cyan")
        table.add_column("ページ", justify="right", style="magenta")
        table.add_column("形式", justify="center", style="green")
        table.add_column("サイズ (px)", justify="right")
        table.add_column("位置 (x, y)", justify="right")
        table.add_column("データサイズ", justify="right")

        for idx, img in enumerate(images, start=1):
            table.add_row(
                str(idx),
                str(img.page_number),
                img.image_format.upper(),
                f"{img.width}x{img.height}",
                f"({img.position_x:.1f}, {img.position_y:.1f})",
                f"{len(img.image_data):,} bytes",
            )

        self._console.print(table)

    @private
    def _save_images(self, images: list[ImageInfo]) -> None:
        """
        抽出した画像をファイルとして保存する

        Args:
            images: 抽出した画像情報のリスト
        """

        # 出力ディレクトリを作成
        self._output_dir.mkdir(parents=True, exist_ok=True)

        self._console.print()
        self._console.print(f"画像を保存中: {self._output_dir}", style="bold cyan")

        for idx, img in enumerate(images, start=1):
            filename = f"page{img.page_number:02d}_img{idx:02d}.{img.image_format}"
            output_path = self._output_dir / filename
            with open(output_path, "wb") as f:
                f.write(img.image_data)

            self._console.print(f"  保存: {filename}", style="dim")

        self._console.print()
        self._console.print(f"画像保存完了: {len(images)}件", style="bold green")
        self._console.print(f"保存先: {self._output_dir.absolute()}", style="dim")


if __name__ == "__main__":
    app()
