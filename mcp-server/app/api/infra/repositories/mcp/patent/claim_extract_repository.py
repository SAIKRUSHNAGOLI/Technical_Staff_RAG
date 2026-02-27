from app.api.application.repositories.mcp.patent import ClaimExtractRepositoryProtocol
from app.api.domain.entities.patent import ClaimTableEntity
from app.api.infra.services import PatentAnalysisService
from app.enums import ExtractionMode

__all__ = [
    "ClaimExtractRepository",
]


class ClaimExtractRepository(ClaimExtractRepositoryProtocol):
    """
    リポジトリ（特許請求項抽出ツール）
    """

    def __init__(self, analysis_service: PatentAnalysisService):
        """
        コンストラクタ

        Args:
            analysis_service: 特許分析サービス
        """
        self._service = analysis_service

    async def extract_claims_from_pdf(
        self,
        pdf_binary: bytes,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> ClaimTableEntity:
        return await self._service.extract_claim_table_from_pdf(
            pdf_binary=pdf_binary,
            temperature=temperature,
            mode=mode,
        )
