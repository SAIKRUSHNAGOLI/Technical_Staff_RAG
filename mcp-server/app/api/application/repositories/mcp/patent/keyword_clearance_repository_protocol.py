from typing import Protocol

__all__ = [
    "KeywordClearanceRepositoryProtocol",
]


class KeywordClearanceRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（キーワード特許クリアランス分析ツール）
    """

    async def analyze_keyword_clearance(
        self,
        invention_claims: str,
        keywords: list[dict],
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> dict:
        """
        キーワード特許クリアランス分析を実行する

        - キーワードを軸に発明製品と比較対象特許を比較し、一致可能性を分析する

        Args:
            invention_claims: 発明製品の説明テキスト
            keywords: キーワード情報のリスト
            target_patent_numbers: クリアランス対象特許番号リスト
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            キーワードクリアランス分析結果（辞書形式）

        Raises:
            ValueError: クリアランス分析に失敗した場合
        """
        ...
