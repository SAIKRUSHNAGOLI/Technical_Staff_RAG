from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.infra.repositories.mcp.patent import (
    WhitespaceSearchV2Phase1Repository,
)
from app.core.exceptions import ExternalServiceException


@pytest.fixture
def mock_openai_adapter():
    adapter = MagicMock()
    adapter.create_embedding = AsyncMock()
    adapter.generate_json = AsyncMock()
    return adapter


@pytest.fixture
def mock_search_adapter():
    adapter = MagicMock()
    adapter.vector_search = AsyncMock()
    adapter.get_patent_details = AsyncMock()
    return adapter


@pytest.fixture
def repository(mock_openai_adapter, mock_search_adapter):
    return WhitespaceSearchV2Phase1Repository(
        openai_adapter=mock_openai_adapter,
        search_adapter=mock_search_adapter,
    )


class TestWhitespaceSearchV2Phase1Repository:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase1 リポジトリ）

    テスト内容:
    - Embedding生成が正しく行われるか
    - ベクトル検索が正しいパラメータで行われるか
    - LLM呼び出しが正しく行われるか
    - エンティティへの変換が正しく行われるか
    """

    @pytest.mark.asyncio
    async def test_search_whitespace_v2_phase1_success(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-基本的な検索とLLM処理

        Verifies that:
            - Embedding生成が正しいパラメータで呼ばれること
            - ベクトル検索が正しいパラメータで呼ばれること
            - LLMが正しく呼ばれること
            - エンティティが正しく構築されること
        """

        # モックEmbedding
        mock_embedding = [0.1, 0.2, 0.3] * 512  # 1536次元
        mock_openai_adapter.create_embedding.return_value = mock_embedding

        # モック検索結果
        mock_search_results = [
            {
                "patent_number": "JP2024-123456",
                "title": "AI搭載の自動運転システム",
                "summary": "人工知能を活用した...",
                "claims": "【請求項1】...",
                "@search.score": 0.89,
            },
        ]
        mock_search_adapter.vector_search.return_value = mock_search_results

        # モック特許詳細
        mock_patent_details = {
            "patent_number": "JP2024-123456",
            "patent_title": "AI搭載の自動運転システム",
            "patent_summary": "人工知能を活用した高精度な自動運転制御システム",
            "patent_claims": "【請求項1】画像認識モジュールと制御モジュールを備える自動運転システム",
            "patent_description": "本発明は、画像認識技術を用いた自動運転システムに関する。",
        }
        mock_search_adapter.get_patent_details.return_value = mock_patent_details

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
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }
        mock_openai_adapter.generate_json.return_value = mock_llm_response

        # 実行
        result = await repository.search_and_analyze(
            provisional_claims=["テスト請求項1"],
            top=1000,
        )

        # 検証1: Embedding生成が正しく呼ばれているか
        assert mock_openai_adapter.create_embedding.called

        # 検証2: ベクトル検索が正しく呼ばれているか
        mock_search_adapter.vector_search.assert_called_once()
        call_args = mock_search_adapter.vector_search.call_args
        assert call_args[1]["top"] == 1000

        # 検証3: LLMが呼ばれているか
        assert mock_openai_adapter.generate_json.called

        # 検証4: エンティティが正しく構築されているか
        assert result.total_count == 1
        assert len(result.patents) == 1
        assert result.patents[0].patent_number == "JP2024-123456"

    @pytest.mark.asyncio
    async def test_search_empty_result(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-検索結果が空

        Verifies that:
            - 検索結果が空でも正しく処理されること
        """

        mock_embedding = [0.1] * 1536
        mock_openai_adapter.create_embedding.return_value = mock_embedding
        mock_search_adapter.vector_search.return_value = []

        result = await repository.search_and_analyze(
            provisional_claims=["存在しない技術"],
            top=1000,
        )

        assert result.total_count == 0
        assert result.patents == []
        assert result.provisional_claims == []

    @pytest.mark.asyncio
    async def test_search_embedding_error(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        異常系-Embedding生成エラー

        Verifies that:
            - Embedding生成でエラーが発生した場合、ExternalServiceExceptionが発生すること
        """

        mock_openai_adapter.create_embedding.side_effect = Exception(
            "OpenAI API Error"
        )

        with pytest.raises(ExternalServiceException) as exc_info:
            await repository.search_and_analyze(
                provisional_claims=["テスト請求項"],
                top=1000,
            )

        assert "ホワイトスペース探索 Ver.2 Phase 1 に失敗しました" in str(exc_info.value.message)
