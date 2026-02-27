"""
リポジトリプロトコル（特許ホワイトスペース探索 Ver.2）
"""

from typing import Protocol

from app.api.domain.entities.patent import (
    WhitespaceSearchV2Phase1Entity,
    WhitespaceSearchV2Phase2Entity,
)

__all__ = [
    "WhitespaceSearchV2Phase1RepositoryProtocol",
    "WhitespaceSearchV2Phase2RepositoryProtocol",
]


class WhitespaceSearchV2Phase1RepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（ホワイトスペース探索 Ver.2 - Phase 1）

    - 仮請求項を構成要件に分解
    - 各特許に対して構成要件ごとの ○/△/× 判定を実行
    - 記載場所を抽出
    """

    async def search_and_analyze(
        self,
        provisional_claims: list[str],
        top: int = 1000,
    ) -> WhitespaceSearchV2Phase1Entity:
        """
        類似特許を検索し、構成要件ごとの判定を実行する

        Args:
            provisional_claims: 仮請求項リスト
            top: 取得件数（1-1000件）

        Returns:
            ホワイトスペース探索 Ver.2 Phase 1 エンティティ

        Raises:
            ValueError: 検索に失敗した場合
            ExternalServiceException: Azure APIでエラーが発生した場合
        """
        ...


class WhitespaceSearchV2Phase2RepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（ホワイトスペース探索 Ver.2 - Phase 2）

    - Step1の結果を活用して、スコア(%)と根拠を追加
    """

    async def analyze_detailed(
        self,
        provisional_claims: list[str],
        target_patent_numbers: list[str],
        step1_comparison_table: dict,
        temperature: float = 0.1,
    ) -> WhitespaceSearchV2Phase2Entity:
        """
        詳細分析を実行する（Step1の結果を活用）

        Args:
            provisional_claims: 仮請求項リスト
            target_patent_numbers: 対象特許番号リスト（最大20件）
            step1_comparison_table: Step1の比較表結果（構成要件分解・判定・記載場所を含む）
            temperature: 温度パラメータ

        Returns:
            ホワイトスペース探索 Ver.2 Phase 2 エンティティ

        Raises:
            ValueError: 分析に失敗した場合
            ExternalServiceException: Azure APIでエラーが発生した場合
        """
        ...
