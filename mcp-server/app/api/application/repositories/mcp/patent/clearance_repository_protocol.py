from typing import Protocol

from app.api.domain.entities.patent import ClearanceResultEntity
from app.api.presentation.response.mcp.patent.schema import ClaimSchema

__all__ = [
    "ClearanceRepositoryProtocol",
]


class ClearanceRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（特許クリアランス分析ツール）
    """

    async def analyze_patent_clearance(
        self,
        invention_claims: str,
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> ClearanceResultEntity:
        """
        特許クリアランス分析を実行する

        - 発明製品の請求項と比較対象特許を比較し、一致可能性を分析する

        Args:
            invention_claims: 発明製品の請求項（構成表）および要件
            target_patent_numbers: クリアランス対象特許番号リスト
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            クリアランス分析結果エンティティ

        Raises:
            ValueError: クリアランス分析に失敗した場合
        """
        ...

    async def fetch_claim_details(
        self,
        patent_number: str,
    ) -> list[ClaimSchema]:
        """
        特許の全請求項、構成要素、画像を取得する

        Args:
            patent_number: 特許番号

        Returns:
            請求項詳細
        """
        ...
