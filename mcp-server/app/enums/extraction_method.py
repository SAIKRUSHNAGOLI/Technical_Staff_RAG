from app.enums.base_enum import BaseEnum

__all__ = [
    "ExtractionMethod",
]


class ExtractionMethod(BaseEnum):
    """
    抽出方法

    - PDFから特許データを抽出する際の技術を示す
    - 構造化データ（XML等）の場合は使用しない
    """

    TEXT_EMBEDDED = "text_embedded"  # PDFの埋め込みテキストから直接抽出
    OCR = "ocr"  # OCRで画像から抽出
    VISION_API = "vision_api"  # Vision APIで画像から抽出

    @classmethod
    def sa_enum_name(cls) -> str:
        return "extractionmethod"
