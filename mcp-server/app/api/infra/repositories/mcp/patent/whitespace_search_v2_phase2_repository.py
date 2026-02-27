"""
リポジトリ（特許ホワイトスペース探索 Ver.2 - Phase 2）

- Step1の結果を活用して、スコア(%)と根拠を追加
"""

import logging

from app.api.application.prompt_builders.patent import (
    WhitespaceSearchV2Phase2PromptBuilder,
)
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase2RepositoryProtocol,
)
from app.api.domain.entities.patent import (
    DetailedComparisonResultEntity,
    PatentDetailedComparisonEntity,
    ProvisionalClaimEntity,
    ProvisionalClaimItemEntity,
    WhitespaceSearchV2Phase2Entity,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.core.exceptions import ExternalServiceException
from app.decorators.access_control import private

__all__ = [
    "WhitespaceSearchV2Phase2Repository",
]


class WhitespaceSearchV2Phase2Repository(WhitespaceSearchV2Phase2RepositoryProtocol):
    """
    リポジトリ（特許ホワイトスペース探索 Ver.2 - Phase 2）

    - Step1の結果を活用して、スコア(%)と根拠を追加
    """

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        search_adapter: AzureAISearchAdapter,
    ):
        """
        コンストラクタ

        Args:
            openai_adapter: Azure OpenAI アダプター（LLM呼び出し用）
            search_adapter: Azure AI Search アダプター（特許情報取得用）
        """
        self._openai_adapter = openai_adapter
        self._search_adapter = search_adapter
        self._logger = logging.getLogger(self.__class__.__name__)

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
            ExternalServiceException: Azure APIでエラーが発生した場合
        """
        try:
            # 1. 対象特許情報を取得
            self._logger.info(
                f"対象特許情報を取得中... ({len(target_patent_numbers)}件)"
            )
            patents_info = []
            for patent_number in target_patent_numbers:
                patent_data = await self._search_adapter.search_by_patent_number(
                    patent_number
                )
                if patent_data:
                    patents_info.append(
                        {
                            "patent_number": patent_data.get("patent_number", ""),
                            "title": patent_data.get("title", ""),
                            "abstract": patent_data.get("summary", ""),
                            "claims": patent_data.get("claims", ""),
                        }
                    )
                else:
                    self._logger.warning(
                        f"特許番号 {patent_number} のデータが見つかりません"
                    )

            if not patents_info:
                raise ExternalServiceException(
                    message="対象特許のデータが見つかりませんでした",
                    service_name="Azure AI Search",
                )

            # 2. LLMでスコア(%)と根拠を追加（バッチ処理）
            # バッチサイズ: 20件ずつ処理（MCP Serverの制約に対応）
            BATCH_SIZE = 20
            batch_count = (len(patents_info) + BATCH_SIZE - 1) // BATCH_SIZE

            all_provisional_claims = None
            all_patents = []

            prompt_builder = WhitespaceSearchV2Phase2PromptBuilder()

            for batch_index in range(batch_count):
                start_idx = batch_index * BATCH_SIZE
                end_idx = min(start_idx + BATCH_SIZE, len(patents_info))
                batch_patents_info = patents_info[start_idx:end_idx]
                batch_patent_numbers = [
                    p["patent_number"] for p in batch_patents_info
                ]

                # Step1の結果から該当する特許のデータを抽出
                batch_step1_patents = []
                step1_patents = step1_comparison_table.get("patents", [])
                for patent_number in batch_patent_numbers:
                    step1_patent = next(
                        (
                            p
                            for p in step1_patents
                            if p.get("patent_number") == patent_number
                        ),
                        None,
                    )
                    if step1_patent:
                        batch_step1_patents.append(step1_patent)

                # Step1の比較表から該当バッチのデータを抽出
                batch_step1_comparison_table = {
                    "provisional_claims": step1_comparison_table.get(
                        "provisional_claims", []
                    ),
                    "patents": batch_step1_patents,
                    "total_count": len(batch_step1_patents),
                }

                self._logger.info(
                    f"バッチ {batch_index + 1}/{batch_count} を処理中... "
                    f"({len(batch_patents_info)}件)"
                )

                # プロンプト構築
                system_prompt = prompt_builder.build_system_prompt()
                user_prompt = prompt_builder.build_user_prompt(
                    provisional_claims=provisional_claims,
                    patents=batch_patents_info,
                    step1_comparison_table=batch_step1_comparison_table,
                )

                # LLMでスコア(%)と根拠を追加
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
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )

                    # 最初のバッチで構成要件分解結果を保存
                    if all_provisional_claims is None:
                        all_provisional_claims = result.get("provisional_claims", [])

                    # 特許詳細比較結果を追加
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

            # 3. エンティティに変換
            provisional_claim_entities = []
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

            patent_detailed_comparison_entities = []
            match_count = 0
            uncertain_count = 0
            mismatch_count = 0

            for patent_data in all_patents:
                comparison_results = []
                for result in patent_data.get("comparison_results", []):
                    judgment = result.get("judgment", "")
                    if judgment == "○":
                        match_count += 1
                    elif judgment == "△":
                        uncertain_count += 1
                    elif judgment == "×":
                        mismatch_count += 1

                    comparison_results.append(
                        DetailedComparisonResultEntity(
                            claim_number=result["claim_number"],
                            claim_item_number=result["claim_item_number"],
                            judgment=judgment,
                            score=result.get("score", 0),
                            reference_location=result.get("reference_location", ""),
                            rationale=result.get("rationale", ""),
                        )
                    )

                patent_detailed_comparison_entities.append(
                    PatentDetailedComparisonEntity(
                        patent_number=patent_data["patent_number"],
                        patent_title=patent_data.get("patent_title", ""),
                        comparison_results=comparison_results,
                    )
                )

            # 4. 結果エンティティを構築
            return WhitespaceSearchV2Phase2Entity(
                provisional_claims=provisional_claim_entities,
                patents=patent_detailed_comparison_entities,
                total_count=len(patent_detailed_comparison_entities),
                match_count=match_count,
                uncertain_count=uncertain_count,
                mismatch_count=mismatch_count,
            )

        except Exception as e:
            self._logger.error(
                f"ホワイトスペース探索 Ver.2 Phase 2 でエラーが発生しました: {str(e)}"
            )
            raise ExternalServiceException(
                message=f"ホワイトスペース探索 Ver.2 Phase 2 に失敗しました: {str(e)}",
                service_name="Azure AI Search / Azure OpenAI",
            ) from e
