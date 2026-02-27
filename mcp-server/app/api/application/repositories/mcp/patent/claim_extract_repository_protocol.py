from typing import Protocol

from app.api.domain.entities.patent import ClaimTableEntity
from app.enums import ExtractionMode

__all__ = [
    "ClaimExtractRepositoryProtocol",
]


class ClaimExtractRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（特許請求項抽出ツール）
    """

    async def extract_claims_from_pdf(
        self,
        pdf_binary: bytes,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> ClaimTableEntity:
        """
        PDFから特許クレームを抽出する

        Args:
            pdf_binary: PDFファイルのバイナリデータ
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）
            mode: 抽出モード（TEXT=Tesseract OCR+LLM, VISION=Vision API）

        Returns:
            請求項表エンティティ

        Raises:
            ValueError: PDF解析に失敗した場合
        """
        ...
