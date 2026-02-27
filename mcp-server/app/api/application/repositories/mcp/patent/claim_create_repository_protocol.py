from typing import Protocol

from app.api.domain.entities.patent import ClaimTableEntity

__all__ = [
    "ClaimCreateRepositoryProtocol",
]


class ClaimCreateRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（特許請求項作成ツール）
    """

    async def create_claims_from_patents(
        self,
        patent_numbers: list[str],
        invention_description: str,
        temperature: float = 0.1,
    ) -> ClaimTableEntity:
        """
        特許請求項を作成する

        - 指定された特許番号リストの特許情報を基に新しい特許請求項を作成する

        Args:
            patent_numbers: 参考特許番号のリスト
            invention_description: 新規発明の説明
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）

        Returns:
            請求項表エンティティ

        Raises:
            ValueError: 特許請求項の作成に失敗した場合
        """
        ...
