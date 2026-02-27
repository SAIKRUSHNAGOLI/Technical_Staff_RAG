import logging

from app.api.application.prompt_builders.patent import KeywordClearancePromptBuilder
from app.api.application.repositories.mcp.patent import (
    KeywordClearanceRepositoryProtocol,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent.base_clearance_repository import (
    BaseClearanceRepository,
)
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)

__all__ = [
    "KeywordClearanceRepository",
]


class KeywordClearanceRepository(
    BaseClearanceRepository, KeywordClearanceRepositoryProtocol
):
    """
    リポジトリ（キーワード特許クリアランス分析ツール）

    - キーワードを軸に特許クリアランス分析を実行する
    """

    def __init__(
        self,
        analysis_service: PatentAnalysisService,
        search_adapter: AzureAISearchAdapter | None = None,
        image_service: PatentImageService | None = None,
        cache_service: PatentCacheService | None = None,
        openai_adapter: AzureOpenAIAdapter | None = None,
    ):
        """
        コンストラクタ

        Args:
            analysis_service: 特許分析サービス
            search_adapter: Azure AI Searchアダプター（クリアランス分析用）
            image_service: 画像サービス（画像Base64エンコード用）
            cache_service: 特許キャッシュサービス（Redis）
            openai_adapter: Azure OpenAI アダプター（Embedding生成用、ベクトル検索に使用）
        """
        super().__init__(
            analysis_service=analysis_service,
            search_adapter=search_adapter,
            image_service=image_service,
            cache_service=cache_service,
            openai_adapter=openai_adapter,
        )
        self._logger = logging.getLogger(self.__class__.__name__)

    async def analyze_keyword_clearance(
        self,
        invention_claims: str,
        keywords: list,  # KeywordClearanceSchemaのリストまたは辞書のリスト
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> dict:
        """
        キーワード特許クリアランス分析を実行する

        Args:
            invention_claims: 発明製品の説明テキスト
            keywords: キーワード情報のリスト
            target_patent_numbers: クリアランス対象特許番号リスト（空の場合はベクトル検索で類似特許を抽出）
            temperature: 温度パラメータ
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            キーワードクリアランス分析結果（辞書形式）
        """

        # target_patent_numbersが空の場合、ベクトル検索で類似特許を抽出
        if not target_patent_numbers or len(target_patent_numbers) == 0:
            self._logger.info(
                "target_patent_numbersが空です。ベクトル検索で類似特許を抽出します。"
            )
            # 発明説明テキストとキーワード情報から検索クエリテキストを生成
            query_text = self._build_query_text_from_keywords(
                invention_claims=invention_claims,
                keywords=keywords,
            )
            self._logger.info(
                f"検索クエリテキスト生成完了 (テキスト長: {len(query_text)}文字)"
            )

            target_patent_numbers = await self._search_similar_patents_by_text(
                query_text=query_text,
                top=1000,
            )
            self._logger.info(
                f"ベクトル検索で類似特許を抽出しました: {len(target_patent_numbers)}件"
            )

        # 比較対象特許情報を取得する
        target_patents_info = await self._fetch_target_patents(target_patent_numbers)

        # プロンプトを構築する
        prompt_builder = KeywordClearancePromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            keywords=keywords,
            target_patents_info=target_patents_info,
        )

        # JSON形式でキーワードベース一致可能性分析を実行する
        result = await self._service._adapter.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=32000,
        )

        # 結果を検証
        if not result:
            raise ValueError("AI分析から空の結果が返されました")

        # 重要度スコアを計算してソート
        summary_table = result.get("summary_table", [])
        for item in summary_table:
            # 重要度スコアを計算（一致したキーワードの重要度の合計）
            importance_score = 0.0
            matched_keywords = item.get("matched_keywords", [])
            for keyword_info in keywords:
                # Pydanticモデルの場合は辞書に変換
                if hasattr(keyword_info, "model_dump"):
                    kw_dict = keyword_info.model_dump()
                elif hasattr(keyword_info, "dict"):
                    kw_dict = keyword_info.dict()
                elif isinstance(keyword_info, dict):
                    kw_dict = keyword_info
                else:
                    # 属性アクセスで辞書に変換
                    kw_dict = {
                        "keyword": {
                            "base": getattr(getattr(keyword_info, "keyword", None), "base", "") if hasattr(keyword_info, "keyword") else "",
                            "top_concept": getattr(getattr(keyword_info, "keyword", None), "top_concept", []) if hasattr(keyword_info, "keyword") else [],
                            "bottom_concept": getattr(getattr(keyword_info, "keyword", None), "bottom_concept", []) if hasattr(keyword_info, "keyword") else [],
                            "synonym": getattr(getattr(keyword_info, "keyword", None), "synonym", []) if hasattr(keyword_info, "keyword") else [],
                        },
                        "importance": getattr(keyword_info, "importance", 0.0),
                    }

                keyword_data = kw_dict.get("keyword", {})
                all_keywords = [keyword_data.get("base", "")]
                all_keywords.extend(keyword_data.get("top_concept", []))
                all_keywords.extend(keyword_data.get("bottom_concept", []))
                all_keywords.extend(keyword_data.get("synonym", []))

                # 一致したキーワードがある場合、重要度を加算
                if any(kw in matched_keywords for kw in all_keywords if kw):
                    importance_score += kw_dict.get("importance", 0.0)

            item["importance_score"] = importance_score

        # 重要度スコアでソート（降順）
        summary_table.sort(key=lambda x: x.get("importance_score", 0.0), reverse=True)

        # target_patents_infoから特許番号と特許名のマッピングを作成
        # patent_numberとpatent_codeの両方に対応
        patent_info_map = {}
        for patent_info in target_patents_info:
            patent_number = patent_info.get("patent_number", "")
            patent_code = patent_info.get("patent_code", "")
            patent_title = patent_info.get("title", "")

            if patent_number:
                patent_info_map[patent_number] = {
                    "patent_code": patent_code or patent_number,
                    "patent_title": patent_title,
                }
            if patent_code and patent_code != patent_number:
                patent_info_map[patent_code] = {
                    "patent_code": patent_code,
                    "patent_title": patent_title,
                }

        # summary_tableの各アイテムについて、patent_titleとpatent_codeを補完
        for item in summary_table:
            patent_number = item.get("patent_number", "")
            patent_code = item.get("patent_code", "")
            patent_title = item.get("patent_title", "")

            # patent_titleが空または存在しない場合、target_patents_infoから取得
            if not patent_title or patent_title.strip() == "":
                # まずpatent_numberで検索
                if patent_number and patent_number in patent_info_map:
                    item["patent_title"] = patent_info_map[patent_number]["patent_title"]
                    if not patent_code or patent_code.strip() == "":
                        item["patent_code"] = patent_info_map[patent_number]["patent_code"]
                # patent_numberで見つからない場合はpatent_codeで検索
                elif patent_code and patent_code in patent_info_map:
                    item["patent_title"] = patent_info_map[patent_code]["patent_title"]
                    if not patent_code or patent_code.strip() == "":
                        item["patent_code"] = patent_info_map[patent_code]["patent_code"]

            # patent_codeが空または存在しない場合、target_patents_infoから取得
            if not patent_code or patent_code.strip() == "":
                if patent_number and patent_number in patent_info_map:
                    item["patent_code"] = patent_info_map[patent_number]["patent_code"]
                elif patent_number:
                    # patent_numberが見つからない場合は、patent_numberをそのまま使用
                    item["patent_code"] = patent_number

        # Google Patents URLを設定する
        for item in summary_table:
            patent_code = item.get("patent_code", item.get("patent_number", ""))
            if patent_code:
                item["google_patents_url"] = self._generate_google_patents_url(
                    patent_code
                )

        # 統計情報を計算
        match_count = sum(
            1 for item in summary_table if item.get("overall_judgment") == "○"
        )
        uncertain_count = sum(
            1 for item in summary_table if item.get("overall_judgment") == "△"
        )
        mismatch_count = sum(
            1 for item in summary_table if item.get("overall_judgment") == "×"
        )

        result["summary_table"] = summary_table
        result["total_patents"] = len(summary_table)
        result["match_count"] = match_count
        result["uncertain_count"] = uncertain_count
        result["mismatch_count"] = mismatch_count

        return result

    def _build_query_text_from_keywords(
        self,
        invention_claims: str,
        keywords: list,
    ) -> str:
        """
        発明説明テキストとキーワード情報から検索クエリテキストを生成する

        Args:
            invention_claims: 発明製品の説明テキスト
            keywords: キーワード情報のリスト

        Returns:
            検索クエリテキスト
        """
        keyword_texts = []
        for keyword_info in keywords:
            # Pydanticモデルまたは辞書からデータを抽出
            if hasattr(keyword_info, "model_dump"):
                kw_dict = keyword_info.model_dump()
            elif hasattr(keyword_info, "dict"):
                kw_dict = keyword_info.dict()
            elif isinstance(keyword_info, dict):
                kw_dict = keyword_info
            else:
                # 属性アクセスで辞書に変換
                kw_dict = {
                    "keyword": {
                        "base": getattr(getattr(keyword_info, "keyword", None), "base", "") if hasattr(keyword_info, "keyword") else "",
                        "top_concept": getattr(getattr(keyword_info, "keyword", None), "top_concept", []) if hasattr(keyword_info, "keyword") else [],
                        "bottom_concept": getattr(getattr(keyword_info, "keyword", None), "bottom_concept", []) if hasattr(keyword_info, "keyword") else [],
                        "synonym": getattr(getattr(keyword_info, "keyword", None), "synonym", []) if hasattr(keyword_info, "keyword") else [],
                    },
                }

            keyword_data = kw_dict.get("keyword", {})
            # ベース、上位概念、下位概念、同義語を結合
            all_keywords = []
            base = keyword_data.get("base", "")
            if base:
                all_keywords.append(base)
            all_keywords.extend(keyword_data.get("top_concept", []))
            all_keywords.extend(keyword_data.get("bottom_concept", []))
            all_keywords.extend(keyword_data.get("synonym", []))

            # 空文字列を除外して結合
            keyword_text = " ".join([kw for kw in all_keywords if kw])
            if keyword_text:
                keyword_texts.append(keyword_text)

        # 発明説明テキストとキーワードテキストを結合
        combined_text = invention_claims
        if keyword_texts:
            combined_text += "\n\n" + "\n".join(keyword_texts)

        return combined_text
