from dataclasses import dataclass

__all__ = [
    "ExtractedImageEntity",
]


@dataclass
class ExtractedImageEntity:
    """
    抽出された画像データ

    Attributes:
        page_number: ページ番号
        image_binary: 画像データ（バイナリ）
        image_format: 画像形式（png, jpeg等）
        position_x: X座標
        position_y: Y座標
        width: 画像幅（ピクセル）
        height: 画像高さ（ピクセル）
        reference_tag: 参照タグ（[化1]等）
    """

    page_number: int
    image_binary: bytes
    image_format: str
    position_x: float
    position_y: float
    width: float
    height: float
    reference_tag: str | None = None
