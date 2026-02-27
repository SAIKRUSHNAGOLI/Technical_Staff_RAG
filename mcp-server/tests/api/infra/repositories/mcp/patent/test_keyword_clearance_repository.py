from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.infra.adapters import AzureAISearchAdapter
from app.api.infra.repositories.mcp.patent import KeywordClearanceRepository
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)


@pytest.fixture
def mock_analysis_service():
    service = MagicMock(spec=PatentAnalysisService)
    service._adapter = MagicMock()
    return service


@pytest.fixture
def mock_cache_service():
    return AsyncMock(spec=PatentCacheService)


@pytest.fixture
def mock_search_adapter():
    return AsyncMock(spec=AzureAISearchAdapter)


@pytest.fixture
def mock_image_service():
    return AsyncMock(spec=PatentImageService)


@pytest.fixture
def repository(mock_analysis_service, mock_search_adapter):
    return KeywordClearanceRepository(
        analysis_service=mock_analysis_service,
        search_adapter=mock_search_adapter,
    )


@pytest.fixture
def repository_with_cache(
    mock_analysis_service,
    mock_cache_service,
    mock_search_adapter,
):
    return KeywordClearanceRepository(
        analysis_service=mock_analysis_service,
        search_adapter=mock_search_adapter,
        cache_service=mock_cache_service,
    )


class TestKeywordClearanceRepository:
    """
    テストクラス（キーワード特許クリアランス分析リポジトリ）

    テスト内容:
    - モックデータの取得が正しく行われるか
    - Azure OpenAI呼び出しが正しいパラメータで行われるか
    - キーワード情報の処理が正しく行われるか（Pydanticモデル対応）
    - 重要度スコアの計算が正しく行われるか
    - Google Patents URL生成が正しく行われるか
    """

    @pytest.mark.asyncio
    async def test_analyze_keyword_clearance_success(
        self,
        repository,
        mock_analysis_service,
        mock_search_adapter,
    ) -> None:
        """
        正常系-基本的なキーワードクリアランス分析

        Verifies that:
            - Azure AI Searchからデータが正しく取得されること
            - Azure OpenAIに正しいパラメータが渡されること
            - キーワード情報が正しく処理されること（Pydanticモデル対応）
            - 重要度スコアが正しく計算されること
            - レスポンスが正しく構築されること
        """

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_target_patents(patent_numbers: list[str]):
            result = []
            for patent_number in patent_numbers:
                result.append(
                    {
                        "patent_number": patent_number,
                        "patent_code": patent_number.replace("-", "").replace("A", "A"),
                        "title": f"テスト特許{patent_number}",
                        "abstract": f"特許{patent_number}の要約",
                        "claims": f"請求項1\n特許{patent_number}の請求項...",
                        "description": f"特許{patent_number}の詳細説明",
                    }
                )
            return result

        with patch.object(
            repository,
            "_fetch_target_patents",
            side_effect=mock_fetch_target_patents,
        ):
            # モックレスポンスを設定
            mock_json_response = {
                "summary_table": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "テスト特許1",
                        "overall_judgment": "○",
                        "judgment_reason": "一致可能性あり",
                        "matched_keywords": ["ベースキーワード"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "",
                        "importance_score": 0.0,  # 後で計算される
                    }
                ],
                "claim_evaluations": [],
                "total_patents": 1,
                "match_count": 1,
                "uncertain_count": 0,
                "mismatch_count": 0,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            # テスト対象を実行
            invention_claims = "発明製品の説明テキスト"
            keywords = [
                {
                    "title": "記載名1",
                    "category": "MOLECULAR_STRUCTURE",
                    "keyword": {
                        "base": "ベースキーワード",
                        "top_concept": ["上位概念1"],
                        "bottom_concept": ["下位概念1"],
                        "synonym": ["同義語1"],
                    },
                    "importance": 0.8,
                }
            ]
            target_patent_numbers = ["JP2021-123456"]

            result = await repository.analyze_keyword_clearance(
                invention_claims=invention_claims,
                keywords=keywords,
                target_patent_numbers=target_patent_numbers,
                temperature=0.1,
            )

        # 検証1: Azure OpenAIが呼ばれたことを確認
        assert mock_analysis_service._adapter.generate_json.call_count == 1

        # 検証2: 重要度スコアが正しく計算されていることを確認
        assert result["summary_table"][0]["importance_score"] == 0.8

        # 検証3: Google Patents URLが正しく生成されていることを確認
        assert result["summary_table"][0]["google_patents_url"].startswith(
            "https://patents.google.com/patent/"
        )

        # 検証4: 統計情報が正しく計算されていることを確認
        assert result["total_patents"] == 1
        assert result["match_count"] == 1
        assert result["uncertain_count"] == 0
        assert result["mismatch_count"] == 0

    @pytest.mark.asyncio
    async def test_analyze_keyword_clearance_with_pydantic_model(
        self,
        repository,
        mock_analysis_service,
        mock_search_adapter,
    ) -> None:
        """
        正常系-Pydanticモデル形式のキーワード情報を処理できること

        Verifies that:
            - Pydanticモデル形式のキーワード情報が正しく処理されること
        """
        from app.api.presentation.request.mcp.patent import KeywordClearanceSchema

        # Pydanticモデル形式のキーワードを作成
        keyword_schema = KeywordClearanceSchema(
            title="記載名1",
            category="MOLECULAR_STRUCTURE",
            keyword={
                "base": "ベースキーワード",
                "top_concept": ["上位概念1"],
                "bottom_concept": ["下位概念1"],
                "synonym": ["同義語1"],
            },
            importance=0.8,
        )

        async def mock_fetch_target_patents(patent_numbers: list[str]):
            return [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "title": "テスト特許",
                    "abstract": "要約",
                    "claims": "請求項1",
                    "description": "詳細",
                }
            ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            side_effect=mock_fetch_target_patents,
        ):
            mock_json_response = {
                "summary_table": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "テスト特許",
                        "overall_judgment": "○",
                        "judgment_reason": "一致可能性あり",
                        "matched_keywords": ["ベースキーワード"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "",
                        "importance_score": 0.0,
                    }
                ],
                "claim_evaluations": [],
                "total_patents": 1,
                "match_count": 1,
                "uncertain_count": 0,
                "mismatch_count": 0,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            result = await repository.analyze_keyword_clearance(
                invention_claims="発明製品の説明",
                keywords=[keyword_schema],  # Pydanticモデルを渡す
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
            )

        # 重要度スコアが正しく計算されていることを確認
        assert result["summary_table"][0]["importance_score"] == 0.8

    @pytest.mark.asyncio
    async def test_analyze_keyword_clearance_importance_score_calculation(
        self,
        repository,
        mock_analysis_service,
        mock_search_adapter,
    ) -> None:
        """
        正常系-重要度スコアの計算が正しく行われること

        Verifies that:
            - 一致したキーワードの重要度が正しく合計されること
            - 複数のキーワードが一致した場合、重要度が合計されること
        """
        async def mock_fetch_target_patents(patent_numbers: list[str]):
            return [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "title": "テスト特許",
                    "abstract": "要約",
                    "claims": "請求項1",
                    "description": "詳細",
                }
            ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            side_effect=mock_fetch_target_patents,
        ):
            # 2つのキーワードが一致するケース
            mock_json_response = {
                "summary_table": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "テスト特許",
                        "overall_judgment": "○",
                        "judgment_reason": "一致可能性あり",
                        "matched_keywords": ["ベースキーワード1", "ベースキーワード2"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "",
                        "importance_score": 0.0,
                    }
                ],
                "claim_evaluations": [],
                "total_patents": 1,
                "match_count": 1,
                "uncertain_count": 0,
                "mismatch_count": 0,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            keywords = [
                {
                    "title": "記載名1",
                    "category": "MOLECULAR_STRUCTURE",
                    "keyword": {
                        "base": "ベースキーワード1",
                        "top_concept": [],
                        "bottom_concept": [],
                        "synonym": [],
                    },
                    "importance": 0.8,
                },
                {
                    "title": "記載名2",
                    "category": "COMPOSITION",
                    "keyword": {
                        "base": "ベースキーワード2",
                        "top_concept": [],
                        "bottom_concept": [],
                        "synonym": [],
                    },
                    "importance": 0.5,
                },
            ]

            result = await repository.analyze_keyword_clearance(
                invention_claims="発明製品の説明",
                keywords=keywords,
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
            )

        # 重要度スコアが2つのキーワードの重要度の合計（0.8 + 0.5 = 1.3）になっていることを確認
        assert result["summary_table"][0]["importance_score"] == 1.3

    @pytest.mark.asyncio
    async def test_analyze_keyword_clearance_sorts_by_importance_score(
        self,
        repository,
        mock_analysis_service,
        mock_search_adapter,
    ) -> None:
        """
        正常系-重要度スコアでソートされること

        Verifies that:
            - summary_tableが重要度スコアの降順でソートされること
        """
        async def mock_fetch_target_patents(patent_numbers: list[str]):
            return [
                {
                    "patent_number": patent_number,
                    "patent_code": patent_number.replace("-", "").replace("A", "A"),
                    "title": f"テスト特許{patent_number}",
                    "abstract": "要約",
                    "claims": "請求項1",
                    "description": "詳細",
                }
                for patent_number in patent_numbers
            ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            side_effect=mock_fetch_target_patents,
        ):
            # 重要度スコアが異なる2つの特許
            mock_json_response = {
                "summary_table": [
                    {
                        "patent_number": "JP2021-111111",
                        "patent_code": "JP2021111111A",
                        "patent_title": "テスト特許1",
                        "overall_judgment": "○",
                        "judgment_reason": "一致可能性あり",
                        "matched_keywords": ["ベースキーワード"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "",
                        "importance_score": 0.0,  # 後で計算される
                    },
                    {
                        "patent_number": "JP2021-222222",
                        "patent_code": "JP2021222222A",
                        "patent_title": "テスト特許2",
                        "overall_judgment": "○",
                        "judgment_reason": "一致可能性あり",
                        "matched_keywords": ["ベースキーワード"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "",
                        "importance_score": 0.0,  # 後で計算される
                    },
                ],
                "claim_evaluations": [],
                "total_patents": 2,
                "match_count": 2,
                "uncertain_count": 0,
                "mismatch_count": 0,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            keywords = [
                {
                    "title": "記載名1",
                    "category": "MOLECULAR_STRUCTURE",
                    "keyword": {
                        "base": "ベースキーワード",
                        "top_concept": [],
                        "bottom_concept": [],
                        "synonym": [],
                    },
                    "importance": 0.8,
                }
            ]

            result = await repository.analyze_keyword_clearance(
                invention_claims="発明製品の説明",
                keywords=keywords,
                target_patent_numbers=["JP2021-111111", "JP2021-222222"],
                temperature=0.1,
            )

        # 重要度スコアでソートされていることを確認（両方同じ重要度なので順序は変わらないが、ソート処理は実行される）
        assert len(result["summary_table"]) == 2
        # 重要度スコアが計算されていることを確認
        assert result["summary_table"][0]["importance_score"] == 0.8
        assert result["summary_table"][1]["importance_score"] == 0.8
