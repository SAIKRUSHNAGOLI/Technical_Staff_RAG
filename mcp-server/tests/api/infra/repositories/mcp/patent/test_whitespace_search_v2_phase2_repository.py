from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.infra.repositories.mcp.patent import (
    WhitespaceSearchV2Phase2Repository,
)
from app.core.exceptions import ExternalServiceException


@pytest.fixture
def mock_openai_adapter():
    adapter = MagicMock()
    adapter.generate_json = AsyncMock()
    return adapter


@pytest.fixture
def mock_search_adapter():
    adapter = MagicMock()
    adapter.search_by_patent_number = AsyncMock()
    return adapter


@pytest.fixture
def repository(mock_openai_adapter, mock_search_adapter):
    return WhitespaceSearchV2Phase2Repository(
        openai_adapter=mock_openai_adapter,
        search_adapter=mock_search_adapter,
    )


class TestWhitespaceSearchV2Phase2Repository:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase2 リポジトリ）

    テスト内容:
    - 特許詳細取得が正しく行われるか
    - LLM呼び出しが正しく行われるか（Step1比較表を含む）
    - エンティティへの変換が正しく行われるか
    """

    @pytest.mark.asyncio
    async def test_search_whitespace_v2_phase2_success(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-基本的なLLM処理

        Verifies that:
            - 特許詳細取得が正しく呼ばれること
            - LLMが正しく呼ばれること（Step1比較表を含む）
            - エンティティが正しく構築されること
        """

        # モック特許詳細
        mock_patent_details = {
            "patent_number": "JP2024-123456",
            "title": "AI搭載の自動運転システム",
            "summary": "人工知能を活用した高精度な自動運転制御システム",
            "claims": "【請求項1】画像認識モジュールと制御モジュールを備える自動運転システム",
            "description": "本発明は、画像認識技術を用いた自動運転システムに関する。",
        }
        mock_search_adapter.search_by_patent_number.return_value = (
            mock_patent_details
        )

        # モックLLMレスポンス
        mock_llm_response = {
            "provisional_claims": [
                {
                    "claim_number": "1",
                    "claim_content": "テスト請求項1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "構成要件1",
                        }
                    ],
                }
            ],
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "AI搭載の自動運転システム",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "score": 100,
                            "reference_location": "請求項1、段落[0010]",
                            "rationale": "テスト根拠",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }
        mock_openai_adapter.generate_json.return_value = mock_llm_response

        # Step1比較表
        step1_comparison_table = {
            "provisional_claims": [
                {
                    "claim_number": "1",
                    "claim_content": "テスト請求項1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "構成要件1",
                        }
                    ],
                }
            ],
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "AI搭載の自動運転システム",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }

        # 実行
        result = await repository.analyze_detailed(
            provisional_claims=["テスト請求項1"],
            target_patent_numbers=["JP2024-123456"],
            step1_comparison_table=step1_comparison_table,
            temperature=0.1,
        )

        # 検証1: 特許詳細取得が正しく呼ばれているか
        mock_search_adapter.search_by_patent_number.assert_called_once_with(
            "JP2024-123456"
        )

        # 検証2: LLMが呼ばれているか
        assert mock_openai_adapter.generate_json.called

        # 検証3: LLMにStep1比較表が渡されているか
        call_args = mock_openai_adapter.generate_json.call_args
        user_prompt = call_args[1]["user_prompt"]
        assert "JP2024-123456" in user_prompt
        assert "○" in user_prompt

        # 検証4: エンティティが正しく構築されているか
        assert result.total_count == 1
        assert len(result.patents) == 1
        assert result.patents[0].patent_number == "JP2024-123456"
        assert (
            result.patents[0].comparison_results[0].judgment == "○"
        )
        assert result.patents[0].comparison_results[0].score == 100

    @pytest.mark.asyncio
    async def test_search_empty_result(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        異常系-特許番号リストが空

        Verifies that:
            - 特許番号リストが空の場合、ExternalServiceExceptionが発生すること
        """

        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        with pytest.raises(ExternalServiceException) as exc_info:
            await repository.analyze_detailed(
                provisional_claims=["テスト請求項"],
                target_patent_numbers=[],
                step1_comparison_table=step1_comparison_table,
            )

        assert "対象特許のデータが見つかりませんでした" in str(exc_info.value.message)

    @pytest.mark.asyncio
    async def test_search_llm_error(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        異常系-LLMエラー

        Verifies that:
            - LLMでエラーが発生した場合、ExternalServiceExceptionが発生すること
        """

        mock_patent_details = {
            "patent_number": "JP2024-123456",
            "title": "テスト特許",
            "summary": "テスト要約",
            "claims": "テスト請求項",
            "description": "テスト説明",
        }
        mock_search_adapter.search_by_patent_number.return_value = (
            mock_patent_details
        )
        mock_openai_adapter.generate_json.side_effect = Exception(
            "OpenAI API Error"
        )

        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        with pytest.raises(ExternalServiceException) as exc_info:
            await repository.analyze_detailed(
                provisional_claims=["テスト請求項"],
                target_patent_numbers=["JP2024-123456"],
                step1_comparison_table=step1_comparison_table,
            )

        assert "ホワイトスペース探索 Ver.2 Phase 2 に失敗しました" in str(exc_info.value.message)
