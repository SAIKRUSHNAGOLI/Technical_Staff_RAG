"""
リポジトリ（特許ホワイトスペース探索 Ver.2 - Phase 1）

- Azure OpenAI Embeddingで仮請求項をベクトル化
- Azure AI Searchでベクトル検索を実行し、類似特許を取得
- 仮請求項を構成要件に分解
- 各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出
"""

import json
import logging

from app.api.application.prompt_builders.patent import (
    WhitespaceSearchV2Phase1PromptBuilder,
)
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase1RepositoryProtocol,
)
from app.api.domain.entities.patent import (
    ComparisonResultEntity,
    PatentComparisonEntity,
    ProvisionalClaimEntity,
    ProvisionalClaimItemEntity,
    WhitespaceSearchV2Phase1Entity,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.core.exceptions import ExternalServiceException
from app.decorators.access_control import private

__all__ = [
    "WhitespaceSearchV2Phase1Repository",
]


class WhitespaceSearchV2Phase1Repository(WhitespaceSearchV2Phase1RepositoryProtocol):
    """
    リポジトリ（特許ホワイトスペース探索 Ver.2 - Phase 1）

    - Azure OpenAI Embeddingで仮請求項をベクトル化
    - Azure AI Searchでベクトル検索を実行し、類似特許を取得
    - 仮請求項を構成要件に分解
    - 各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出
    """

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        search_adapter: AzureAISearchAdapter,
        analysis_service=None,
    ):
        """
        コンストラクタ

        Args:
            openai_adapter: Azure OpenAI アダプター（Embedding生成・LLM呼び出し用）
            search_adapter: Azure AI Search アダプター（ベクトル検索・特許情報取得用）
            analysis_service: 特許分析サービス（特許情報取得用）
        """
        self._openai_adapter = openai_adapter
        self._search_adapter = search_adapter
        self._analysis_service = analysis_service
        self._logger = logging.getLogger(self.__class__.__name__)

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
            ExternalServiceException: Azure APIでエラーが発生した場合
        """
        try:
            # 1. 仮請求項を結合
            combined_claims = "\n\n".join(provisional_claims)

            # 2. Azure OpenAI Embeddingでテキストをベクトル化
            self._logger.info(
                f"Embedding生成中... (テキスト長: {len(combined_claims)}文字)"
            )
            query_vector = await self._openai_adapter.create_embedding(combined_claims)
            self._logger.info(f"Embedding生成完了 (ベクトル次元: {len(query_vector)})")

            # 3. Azure AI Searchでベクトル検索を実行
            self._logger.info(f"ベクトル検索実行中... (取得件数: {top}件)")
            search_results = await self._search_adapter.vector_search(
                query_vector=query_vector,
                top=top,
                select=[
                    "patent_number",
                    "title",
                    "summary",
                    "claims",
                ],
            )
            self._logger.info(f"検索完了 (取得件数: {len(search_results)}件)")

            # 4. 特許情報を取得
            patents_info = []
            for result in search_results:
                patent_number = result.get("patent_number", "")
                # Azure AI Searchから取得した情報を使用
                patent_info = {
                    "patent_number": patent_number,
                    "title": result.get("title", ""),
                    "abstract": result.get("summary", ""),
                    "claims": result.get("claims", ""),
                }
                patents_info.append(patent_info)

            # 5. LLMで構成要件分解と判定を実行（バッチ処理）
            # バッチサイズ: 20件ずつ処理（MCP Serverの制約に対応）
            BATCH_SIZE = 20
            batch_count = (len(patents_info) + BATCH_SIZE - 1) // BATCH_SIZE

            all_provisional_claims = None
            all_patents = []

            prompt_builder = WhitespaceSearchV2Phase1PromptBuilder()

            for batch_index in range(batch_count):
                start_idx = batch_index * BATCH_SIZE
                end_idx = min(start_idx + BATCH_SIZE, len(patents_info))
                batch_patents_info = patents_info[start_idx:end_idx]

                self._logger.info(
                    f"バッチ {batch_index + 1}/{batch_count} を処理中... "
                    f"({len(batch_patents_info)}件)"
                )

                # プロンプト構築
                system_prompt = prompt_builder.build_system_prompt()
                user_prompt = prompt_builder.build_user_prompt(
                    provisional_claims=provisional_claims,
                    patents=batch_patents_info,
                )

                # LLMで構成要件分解と判定を実行
                try:
                    # バッチサイズに応じてmax_tokensを動的に調整
                    batch_size = len(batch_patents_info)
                    if batch_size <= 5:
                        max_tokens = 50000
                    elif batch_size <= 10:
                        max_tokens = 40000
                    elif batch_size <= 15:
                        max_tokens = 30000
                    else:
                        max_tokens = 25000

                    result = await self._openai_adapter.generate_json(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=0.1,
                        max_tokens=max_tokens,
                    )

                    # 最初のバッチで構成要件分解結果を保存
                    if all_provisional_claims is None:
                        all_provisional_claims = result.get("provisional_claims", [])

                    # 特許比較結果を追加
                    batch_patents = result.get("patents", [])
                    all_patents.extend(batch_patents)

                except Exception as e:
                    self._logger.error(
                        f"バッチ {batch_index + 1} でエラーが発生しました: {str(e)}"
                    )
                    # エラー時は空の結果を追加（処理を継続）
                    for patent_info in batch_patents_info:
                        all_patents.append(
                            {
                                "patent_number": patent_info["patent_number"],
                                "patent_title": patent_info["title"],
                                "comparison_results": [],
                            }
                        )

            # 6. エンティティに変換
            provisional_claim_entities = []
            if all_provisional_claims is None:
                all_provisional_claims = []
            for claim_data in all_provisional_claims:
                claim_items = [
                    ProvisionalClaimItemEntity(
                        item_number=item["item_number"],
                        item_description=item["item_description"],
                    )
                    for item in claim_data.get("claim_items", [])
                ]
                provisional_claim_entities.append(
                    ProvisionalClaimEntity(
                        claim_number=claim_data["claim_number"],
                        claim_content=claim_data["claim_content"],
                        claim_items=claim_items,
                    )
                )

            patent_comparison_entities = []
            for patent_data in all_patents:
                comparison_results = [
                    ComparisonResultEntity(
                        claim_number=result["claim_number"],
                        claim_item_number=result["claim_item_number"],
                        judgment=result["judgment"],
                        reference_location=result["reference_location"],
                    )
                    for result in patent_data.get("comparison_results", [])
                ]
                patent_comparison_entities.append(
                    PatentComparisonEntity(
                        patent_number=patent_data["patent_number"],
                        patent_title=patent_data.get("patent_title", ""),
                        comparison_results=comparison_results,
                    )
                )

            # 7. 結果エンティティを構築
            return WhitespaceSearchV2Phase1Entity(
                provisional_claims=provisional_claim_entities,
                patents=patent_comparison_entities,
                total_count=len(patent_comparison_entities),
            )

        except Exception as e:
            self._logger.error(
                f"ホワイトスペース探索 Ver.2 Phase 1 でエラーが発生しました: {str(e)}"
            )
            raise ExternalServiceException(
                message=f"ホワイトスペース探索 Ver.2 Phase 1 に失敗しました: {str(e)}",
                service_name="Azure AI Search / Azure OpenAI",
            ) from e
