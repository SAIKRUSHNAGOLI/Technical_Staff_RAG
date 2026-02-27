from unittest.mock import MagicMock, patch

import pytest

from app.api.infra.adapters import AzureAISearchAdapter


class TestAzureAISearchAdapter:
    """
    テストクラス（AzureAISearchAdapter）

    テスト内容:
    - ベクトル検索機能
    - エラーハンドリング
    """

    @pytest.mark.asyncio
    async def test_vector_search_success(self) -> None:
        """
        正常系-ベクトル検索成功

        Verifies that:
            - ベクトル検索が正しく実行されること
            - 検索結果が正しく返されること
        """

        # Arrange
        mock_client = MagicMock()
        mock_search_results = [
            {
                "patent_number": "JP2024-123456",
                "patent_code": "JP2024123456A",
                "title": "AI搭載システム",
                "summary": "人工知能を活用した...",
                "claims": "【請求項1】...",
                "@search.score": 0.89,
            },
            {
                "patent_number": "JP2024-234567",
                "patent_code": "JP2024234567A",
                "title": "深層学習装置",
                "summary": "深層学習を用いた...",
                "claims": "【請求項1】ニューラルネットワーク...",
                "@search.score": 0.75,
            },
        ]
        mock_client.search.return_value = mock_search_results

        with patch(
            "app.api.infra.adapters.azure_ai_search_adapter.SearchClient",
            return_value=mock_client,
        ):
            adapter = AzureAISearchAdapter(
                endpoint="https://test.search.windows.net",
                api_key="test-key",
                index_name="patents-index",
            )

            # Act
            query_vector = [0.1] * 1536
            result = await adapter.vector_search(
                query_vector=query_vector,
                top=1000,
                select=["patent_number", "patent_code", "title", "summary", "claims"],
            )

            # Assert
            assert isinstance(result, list)
            assert len(result) == 2
            assert result[0]["patent_number"] == "JP2024-123456"
            assert result[0]["@search.score"] == 0.89
            assert result[1]["patent_number"] == "JP2024-234567"
            assert result[1]["@search.score"] == 0.75
            mock_client.search.assert_called_once()

    @pytest.mark.asyncio
    async def test_vector_search_empty_result(self) -> None:
        """
        正常系-検索結果が空

        Verifies that:
            - 検索結果が空の場合、空のリストが返されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.search.return_value = []

        with patch(
            "app.api.infra.adapters.azure_ai_search_adapter.SearchClient",
            return_value=mock_client,
        ):
            adapter = AzureAISearchAdapter(
                endpoint="https://test.search.windows.net",
                api_key="test-key",
                index_name="patents-index",
            )

            # Act
            query_vector = [0.1] * 1536
            result = await adapter.vector_search(
                query_vector=query_vector,
                top=1000,
            )

            # Assert
            assert isinstance(result, list)
            assert len(result) == 0

    @pytest.mark.asyncio
    async def test_vector_search_with_filter(self) -> None:
        """
        正常系-フィルタ付きベクトル検索

        Verifies that:
            - フィルタを指定してベクトル検索が実行されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_search_results = [
            {
                "patent_number": "JP2024-111111",
                "patent_code": "JP2024111111A",
                "title": "テスト特許",
                "summary": "テスト要約",
                "claims": "テスト請求項",
                "@search.score": 0.95,
            },
        ]
        mock_client.search.return_value = mock_search_results

        with patch(
            "app.api.infra.adapters.azure_ai_search_adapter.SearchClient",
            return_value=mock_client,
        ):
            adapter = AzureAISearchAdapter(
                endpoint="https://test.search.windows.net",
                api_key="test-key",
                index_name="patents-index",
            )

            # Act
            query_vector = [0.1] * 1536
            result = await adapter.vector_search(
                query_vector=query_vector,
                top=100,
                filter_expression="technology_field eq 'AI'",
            )

            # Assert
            assert len(result) == 1
            mock_client.search.assert_called_once()
            # フィルタが正しく渡されているか確認
            call_kwargs = mock_client.search.call_args[1]
            assert call_kwargs["filter"] == "technology_field eq 'AI'"

    @pytest.mark.asyncio
    async def test_vector_search_custom_vector_field(self) -> None:
        """
        正常系-カスタムベクトルフィールド名

        Verifies that:
            - カスタムベクトルフィールド名が使用されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.search.return_value = []

        with patch(
            "app.api.infra.adapters.azure_ai_search_adapter.SearchClient",
            return_value=mock_client,
        ):
            adapter = AzureAISearchAdapter(
                endpoint="https://test.search.windows.net",
                api_key="test-key",
                index_name="patents-index",
                vector_field_name="custom_vector",
            )

            # Act
            query_vector = [0.1] * 1536
            await adapter.vector_search(
                query_vector=query_vector,
                top=100,
            )

            # Assert
            mock_client.search.assert_called_once()
            # VectorizedQueryのfieldsパラメータを確認
            call_kwargs = mock_client.search.call_args[1]
            vector_queries = call_kwargs["vector_queries"]
            assert len(vector_queries) == 1
            assert vector_queries[0].fields == "custom_vector"

    @pytest.mark.asyncio
    async def test_vector_search_api_error(self) -> None:
        """
        異常系-API呼び出しエラー

        Verifies that:
            - API呼び出しでエラーが発生した場合、例外が発生すること
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.search.side_effect = Exception("Search service unavailable")

        with patch(
            "app.api.infra.adapters.azure_ai_search_adapter.SearchClient",
            return_value=mock_client,
        ):
            adapter = AzureAISearchAdapter(
                endpoint="https://test.search.windows.net",
                api_key="test-key",
                index_name="patents-index",
            )

            # Act & Assert
            query_vector = [0.1] * 1536
            with pytest.raises(Exception) as exc_info:
                await adapter.vector_search(
                    query_vector=query_vector,
                    top=1000,
                )

            assert "unavailable" in str(exc_info.value)
