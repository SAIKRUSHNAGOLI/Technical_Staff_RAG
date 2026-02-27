from typing import Protocol

from app.api.domain.entities.patent import NoveltyResultEntity
from app.api.presentation.response.mcp.patent.schema import ClaimSchema

__all__ = [
    "WhitespaceClearanceRepositoryProtocol",
]


class WhitespaceClearanceRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（ホワイトスペース / クリアランス分析ツール）
    """

    async def analyze_patent_clearance(
        self,
        invention_claims: str,
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> NoveltyResultEntity:
        """
        特許新規性評価を実行する

        - 仮請求項と比較対象特許を比較し、新規性を評価する

        Args:
            invention_claims: 仮請求項
            target_patent_numbers: 比較対象特許番号リスト
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            新規性評価結果エンティティ

        Raises:
            ValueError: 新規性評価に失敗した場合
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
