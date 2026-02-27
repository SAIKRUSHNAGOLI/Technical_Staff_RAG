import json
import logging

from app.api.application.prompt_builders.patent import WhitespaceSearchPromptBuilder
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchRepositoryProtocol,
)
from app.api.domain.entities.patent import (
    SimilarPatentEntity,
    WhitespaceSearchEntity,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.core.exceptions import ExternalServiceException
from app.decorators.access_control import private

__all__ = [
    "WhitespaceSearchRepository",
]


class WhitespaceSearchRepository(WhitespaceSearchRepositoryProtocol):
    """
    リポジトリ（特許類似検索ツール）

    - Azure OpenAI Embeddingで仮請求項をベクトル化
    - Azure AI Searchでベクトル検索を実行し、類似特許を取得
    """

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        search_adapter: AzureAISearchAdapter,
    ):
        """
        コンストラクタ

        Args:
            openai_adapter: Azure OpenAI アダプター（Embedding生成用）
            search_adapter: Azure AI Search アダプター（ベクトル検索用）
        """
        self._openai_adapter = openai_adapter
        self._search_adapter = search_adapter
        self._logger = logging.getLogger(self.__class__.__name__)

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

        Args:
            combined_claims: 結合された仮請求項テキスト
            top: 取得件数（1-1000件）
            enable_reranking: LLMによる再ランキングを有効化
            reranking_count: 再ランキング対象件数
            reranking_batch_size: 再ランキングのバッチサイズ

        Returns:
            類似特許検索結果エンティティ

        Raises:
            ExternalServiceException: Azure APIでエラーが発生した場合
        """

        try:
            # 1. Azure OpenAI Embeddingでテキストをベクトル化
            self._logger.info(
                f"Embedding生成中... (テキスト長: {len(combined_claims)}文字)"
            )
            query_vector = await self._openai_adapter.create_embedding(combined_claims)
            self._logger.info(f"Embedding生成完了 (ベクトル次元: {len(query_vector)})")

            # 2. Azure AI Searchでベクトル検索を実行
            self._logger.info(f"ベクトル検索実行中... (取得件数: {top}件)")
            search_results = await self._search_adapter.vector_search(
                query_vector=query_vector,
                top=top,
                select=[
                    "patent_number",
                    "patent_code",
                    "title",
                    "summary",
                    "claims",
                ],
            )
            self._logger.info(f"検索完了 (取得件数: {len(search_results)}件)")

            # 3. 検索結果をエンティティに変換
            patent_entities = []
            for result in search_results:
                # Azure AI Searchのベクトル検索はコサイン類似度（0-1）を返す
                # 1.0に近いほど類似度が高い
                similarity_score = result.get("@search.score", 0.0)
                patent_entity = SimilarPatentEntity(
                    patent_number=result.get("patent_number", ""),
                    patent_code=result.get("patent_code"),
                    title=result.get("title", ""),
                    summary=result.get("summary", ""),
                    claims=result.get("claims", ""),
                    similarity_score=similarity_score,
                )
                patent_entities.append(patent_entity)

            # 4. スコア順に降順ソート（類似度が高い順）
            # Azure AI Searchは通常スコア順だが、明示的に保証するためソートする
            patent_entities.sort(key=lambda x: x.similarity_score, reverse=True)

            # 5. LLMによる再ランキング（オプション）
            if enable_reranking and len(patent_entities) > 0:
                self._logger.info(
                    f"LLM再ランキング開始 (対象: 上位{min(reranking_count, len(patent_entities))}件)"
                )
                patent_entities = await self._rerank_candidates(
                    combined_claims=combined_claims,
                    candidates=patent_entities[:reranking_count],
                    batch_size=reranking_batch_size,
                )
                self._logger.info("LLM再ランキング完了")

            # 6. 結果エンティティを構築
            return WhitespaceSearchEntity(
                patents=patent_entities,
                total_count=len(patent_entities),
            )
        except Exception as e:
            self._logger.error(f"類似特許検索でエラーが発生しました: {str(e)}")
            raise ExternalServiceException(
                message=f"類似特許検索に失敗しました: {str(e)}",
                service_name="Azure AI Search / Azure OpenAI",
            ) from e

    @private
    async def _rerank_candidates(
        self,
        combined_claims: str,
        candidates: list[SimilarPatentEntity],
        batch_size: int = 20,
    ) -> list[SimilarPatentEntity]:
        """
        LLMを使用して候補特許を再ランキングする

        Args:
            combined_claims: 結合された仮請求項テキスト
            candidates: 再ランキング対象の特許エンティティリスト
            batch_size: バッチサイズ

        Returns:
            再ランキング後の特許エンティティリスト（スコア更新済み、降順ソート済み）
        """

        reranked_entities = []
        prompt_builder = WhitespaceSearchPromptBuilder()
        # バッチごとに処理
        for i in range(0, len(candidates), batch_size):
            batch = candidates[i : i + batch_size]
            batch_end = min(i + batch_size, len(candidates))
            self._logger.info(
                f"候補特許 {i + 1}～{batch_end}件目 / 全{len(candidates)}件 を再評価中..."
            )
            # プロンプト構築
            system_prompt = prompt_builder.build_system_prompt()
            user_prompt = prompt_builder.build_reranking_prompt(
                combined_claims=combined_claims,
                candidates=batch,
            )

            # LLMで再ランキング（現在はAzure OpenAIを使用）
            try:
                response = await self._openai_adapter.chat(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.0,
                    max_tokens=1000,
                )

                # JSON解析
                content = response["content"]
                # ```json ... ``` で囲まれている可能性があるので抽出
                if "```json" in content:
                    import re

                    json_match = re.search(
                        r"```json\s*\n(.*?)\n```", content, re.DOTALL
                    )
                    if json_match:
                        content = json_match.group(1)

                scores = json.loads(content)
                # スコアを更新
                for score_item in scores:
                    idx = score_item["index"]
                    new_score = float(score_item["score"])
                    if 0 <= idx < len(batch):
                        # 新しいエンティティを作成（Pydanticは不変オブジェクト）
                        updated_entity = SimilarPatentEntity(
                            patent_number=batch[idx].patent_number,
                            patent_code=batch[idx].patent_code,
                            title=batch[idx].title,
                            summary=batch[idx].summary,
                            claims=batch[idx].claims,
                            similarity_score=new_score,
                        )
                        reranked_entities.append(updated_entity)

            except Exception as e:
                batch_end = min(i + batch_size, len(candidates))
                self._logger.warning(
                    f"候補特許 {i + 1}～{batch_end}件目の再評価でエラーが発生しました: {str(e)}。これらの候補は元のスコアを使用します。"
                )
                # エラー時は元のエンティティをそのまま使用
                reranked_entities.extend(batch)

        # スコア順に降順ソート
        reranked_entities.sort(key=lambda x: x.similarity_score, reverse=True)
        return reranked_entities
