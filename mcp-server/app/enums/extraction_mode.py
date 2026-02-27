from app.enums.base_enum import BaseEnum

__all__ = [
    "ExtractionMode",
]


class ExtractionMode(BaseEnum):
    """
    PDF抽出モード
    """

    TEXT = "text"  # Tesseract OCR + LLM（高速・低コスト）
    VISION = "vision"  # Vision API（高コスト・レート制限あり）

    @classmethod
    def sa_enum_name(cls) -> str:
        return "extractionmode"
