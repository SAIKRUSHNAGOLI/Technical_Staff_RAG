from typing import Protocol

from app.api.domain.entities.patent import WhitespaceSearchEntity

__all__ = [
    "WhitespaceSearchRepositoryProtocol",
]


class WhitespaceSearchRepositoryProtocol(Protocol):
    """
    リポジトリプロトコル（ホワイトスペース / 探索ツール）
    """

    async def search_similar_patents(
        self,
        combined_claims: str,
        top: int = 1000,
        enable_reranking: bool = False,
        reranking_count: int = 100,
        reranking_batch_size: int = 20,
    ) -> WhitespaceSearchEntity:
        """
        類似特許を検索する

        - 仮請求項のテキストから類似度の高い特許を検索する
        - Azure OpenAI Embeddingでベクトル化し、Azure AI Searchでベクトル検索を実行

        Args:
            combined_claims: 結合された仮請求項テキスト
            top: 取得件数（1-1000件）
            enable_reranking: LLMによる再ランキングを有効化
            reranking_count: 再ランキング対象件数
            reranking_batch_size: 再ランキングのバッチサイズ

        Returns:
            類似特許検索結果エンティティ

        Raises:
            ValueError: 検索に失敗した場合
            ExternalServiceException: Azure APIでエラーが発生した場合
        """
        ...
