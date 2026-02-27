from pydantic import BaseModel, Field

from app.enums import ExtractionMode

__all__ = [
    "ClaimExtractRequest",
]


class ClaimExtractRequest(BaseModel):
    """
    リクエストデータ（特許請求項抽出ツール）
    """

    pdf_content: str = Field(
        ...,
        description="特許文書のPDFファイル（Base64エンコード文字列）",
        max_length=10_485_760,  # 10MB制限
    )
    filename: str | None = Field(
        default=None,
        description="PDFファイル名（オプション）",
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="温度パラメータ（0.0-2.0、低いほど決定論的）",
    )
    mode: ExtractionMode = Field(
        default=ExtractionMode.TEXT,
        description=(
            "抽出モード: 'text'=Tesseract OCR+LLM（高速・低コスト）, "
            "'vision'=Vision API使用（画像PDF対応・高コスト）"
        ),
    )
