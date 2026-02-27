from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.infra.repositories.mcp.patent import WhitespaceSearchRepository
from app.core.exceptions import ExternalServiceException


@pytest.fixture
def mock_openai_adapter():
    adapter = MagicMock()
    adapter.create_embedding = AsyncMock()
    adapter.chat = AsyncMock()
    return adapter


@pytest.fixture
def mock_search_adapter():
    adapter = MagicMock()
    adapter.vector_search = AsyncMock()
    return adapter


@pytest.fixture
def repository(mock_openai_adapter, mock_search_adapter):
    return WhitespaceSearchRepository(
        openai_adapter=mock_openai_adapter,
        search_adapter=mock_search_adapter,
    )


class TestWhitespaceSearchRepository:
    """
    テストクラス（特許ホワイトスペース探索リポジトリ）

    テスト内容:
    - Embedding生成が正しく行われるか
    - ベクトル検索が正しいパラメータで行われるか
    - エンティティへの変換が正しく行われるか
    - 再ランキングが正しく動作するか
    """

    @pytest.mark.asyncio
    async def test_search_similar_patents_success(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-基本的なベクトル検索

        Verifies that:
            - Embedding生成が正しいパラメータで呼ばれること
            - ベクトル検索が正しいパラメータで呼ばれること
            - エンティティが正しく構築されること
        """

        # モックEmbedding
        mock_embedding = [0.1, 0.2, 0.3] * 512  # 1536次元
        mock_openai_adapter.create_embedding.return_value = mock_embedding

        # モック検索結果
        mock_search_results = [
            {
                "patent_number": "JP2024-123456",
                "patent_code": "JP2024123456A",
                "title": "AI搭載の自動運転システム",
                "summary": "人工知能を活用した...",
                "claims": "【請求項1】...",
                "@search.score": 0.89,
            },
            {
                "patent_number": "JP2024-234567",
                "patent_code": "JP2024234567A",
                "title": "深層学習による物体検出",
                "summary": "深層学習を用いた...",
                "claims": "【請求項1】ニューラルネットワーク...",
                "@search.score": 0.75,
            },
        ]
        mock_search_adapter.vector_search.return_value = mock_search_results

        # 実行
        result = await repository.search_similar_patents(
            combined_claims="テスト請求項",
            top=1000,
        )

        # 検証1: Embedding生成が正しく呼ばれているか
        mock_openai_adapter.create_embedding.assert_called_once_with("テスト請求項")

        # 検証2: ベクトル検索が正しく呼ばれているか
        mock_search_adapter.vector_search.assert_called_once_with(
            query_vector=mock_embedding,
            top=1000,
            select=["patent_number", "patent_code", "title", "summary", "claims"],
        )

        # 検証3: エンティティが正しく構築されているか
        assert result.total_count == 2
        assert len(result.patents) == 2
        assert result.patents[0].patent_number == "JP2024-123456"
        assert result.patents[0].title == "AI搭載の自動運転システム"
        assert result.patents[0].similarity_score == 0.89
        assert result.patents[1].patent_number == "JP2024-234567"
        assert result.patents[1].similarity_score == 0.75

        # 検証4: スコア降順にソートされているか
        assert result.patents[0].similarity_score >= result.patents[1].similarity_score

    @pytest.mark.asyncio
    async def test_search_with_reranking(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-再ランキングあり

        Verifies that:
            - LLMでの再ランキングが正しく動作すること
            - スコアが更新されること
        """

        # モックEmbedding
        mock_embedding = [0.1] * 1536
        mock_openai_adapter.create_embedding.return_value = mock_embedding

        # モック検索結果（初期スコア）
        mock_search_results = [
            {
                "patent_number": "JP2024-111111",
                "patent_code": "JP2024111111A",
                "title": "特許A",
                "summary": "要約A",
                "claims": "請求項A",
                "@search.score": 0.70,
            },
            {
                "patent_number": "JP2024-222222",
                "patent_code": "JP2024222222A",
                "title": "特許B",
                "summary": "要約B",
                "claims": "請求項B",
                "@search.score": 0.65,
            },
        ]
        mock_search_adapter.vector_search.return_value = mock_search_results

        # モックLLMレスポンス（再ランキング後のスコア）
        mock_llm_response = {
            "content": '[{"index": 0, "score": 0.95}, {"index": 1, "score": 0.85}]'
        }
        mock_openai_adapter.chat.return_value = mock_llm_response

        # 実行
        result = await repository.search_similar_patents(
            combined_claims="テスト請求項",
            top=1000,
            enable_reranking=True,
            reranking_count=100,
            reranking_batch_size=20,
        )

        # 検証1: LLMが呼ばれているか
        mock_openai_adapter.chat.assert_called_once()

        # 検証2: スコアが更新されているか
        assert result.patents[0].similarity_score == 0.95
        assert result.patents[1].similarity_score == 0.85

        # 検証3: 再ランキング後もソートされているか
        assert result.patents[0].similarity_score >= result.patents[1].similarity_score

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

        result = await repository.search_similar_patents(
            combined_claims="存在しない技術",
            top=1000,
        )

        assert result.total_count == 0
        assert result.patents == []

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

        mock_openai_adapter.create_embedding.side_effect = Exception("OpenAI API Error")

        with pytest.raises(ExternalServiceException) as exc_info:
            await repository.search_similar_patents(
                combined_claims="テスト請求項",
                top=1000,
            )

        assert "類似特許検索に失敗しました" in str(exc_info.value.message)

    @pytest.mark.asyncio
    async def test_search_vector_search_error(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        異常系-ベクトル検索エラー

        Verifies that:
            - ベクトル検索でエラーが発生した場合、ExternalServiceExceptionが発生すること
        """

        mock_embedding = [0.1] * 1536
        mock_openai_adapter.create_embedding.return_value = mock_embedding
        mock_search_adapter.vector_search.side_effect = Exception(
            "Azure AI Search Error"
        )

        with pytest.raises(ExternalServiceException) as exc_info:
            await repository.search_similar_patents(
                combined_claims="テスト請求項",
                top=1000,
            )

        assert "類似特許検索に失敗しました" in str(exc_info.value.message)

    @pytest.mark.asyncio
    async def test_reranking_partial_error(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-再ランキングの部分的なエラー

        Verifies that:
            - 再ランキングでエラーが発生しても、元のスコアで処理を継続すること
        """

        mock_embedding = [0.1] * 1536
        mock_openai_adapter.create_embedding.return_value = mock_embedding

        mock_search_results = [
            {
                "patent_number": "JP2024-111111",
                "patent_code": "JP2024111111A",
                "title": "特許A",
                "summary": "要約A",
                "claims": "請求項A",
                "@search.score": 0.70,
            },
        ]
        mock_search_adapter.vector_search.return_value = mock_search_results

        # LLMでエラー発生
        mock_openai_adapter.chat.side_effect = Exception("LLM Error")

        # 実行（エラーでも処理は継続される）
        result = await repository.search_similar_patents(
            combined_claims="テスト請求項",
            top=1000,
            enable_reranking=True,
        )

        # 検証: 元のスコアが維持されていること
        assert result.total_count == 1
        assert result.patents[0].similarity_score == 0.70

    @pytest.mark.asyncio
    async def test_search_with_missing_score(
        self,
        repository,
        mock_openai_adapter,
        mock_search_adapter,
    ) -> None:
        """
        正常系-スコアが欠損している場合

        Verifies that:
            - スコアが欠損している場合、0.0がデフォルト値として使われること
        """

        mock_embedding = [0.1] * 1536
        mock_openai_adapter.create_embedding.return_value = mock_embedding

        mock_search_results = [
            {
                "patent_number": "JP2024-123456",
                "patent_code": "JP2024123456A",
                "title": "特許",
                "summary": "要約",
                "claims": "請求項",
                # @search.score が欠損
            },
        ]
        mock_search_adapter.vector_search.return_value = mock_search_results

        result = await repository.search_similar_patents(
            combined_claims="テスト請求項",
            top=1000,
        )

        # 検証: デフォルト値0.0が使われていること
        assert result.patents[0].similarity_score == 0.0
