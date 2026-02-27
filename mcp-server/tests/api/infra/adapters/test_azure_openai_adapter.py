from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.infra.adapters import AzureOpenAIAdapter


class TestAzureOpenAIAdapter:
    """
    テストクラス（AzureOpenAIAdapter）

    テスト内容:
    - Embedding生成機能
    - エラーハンドリング
    """

    @pytest.mark.asyncio
    async def test_create_embedding_single_text(self) -> None:
        """
        正常系-単一テキストのEmbedding生成

        Verifies that:
            - 単一テキストから正しくEmbeddingベクトルが生成されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_embedding_response = MagicMock()
        mock_embedding_response.data = [MagicMock(embedding=[0.1, 0.2, 0.3] * 512)]
        mock_client.embeddings.create = AsyncMock(return_value=mock_embedding_response)

        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI",
            return_value=mock_client,
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="gpt-4o-mini",
                embedding_deployment_name="text-embedding-ada-002",
            )

            # Act
            result = await adapter.create_embedding("テスト文章")

            # Assert
            assert isinstance(result, list)
            assert len(result) == 1536  # 512 * 3
            assert result[0] == 0.1
            mock_client.embeddings.create.assert_called_once_with(
                model="text-embedding-ada-002",
                input=["テスト文章"],
            )

    @pytest.mark.asyncio
    async def test_create_embedding_multiple_texts(self) -> None:
        """
        正常系-複数テキストのEmbedding生成

        Verifies that:
            - 複数テキストから正しくEmbeddingベクトルが生成されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_embedding_response = MagicMock()
        mock_embedding_response.data = [
            MagicMock(embedding=[0.1] * 1536),
            MagicMock(embedding=[0.2] * 1536),
        ]
        mock_client.embeddings.create = AsyncMock(return_value=mock_embedding_response)

        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI",
            return_value=mock_client,
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                embedding_deployment_name="text-embedding-ada-002",
            )

            # Act
            result = await adapter.create_embedding(["テスト1", "テスト2"])

            # Assert
            assert isinstance(result, list)
            assert len(result) == 2
            assert len(result[0]) == 1536
            assert len(result[1]) == 1536
            assert result[0][0] == 0.1
            assert result[1][0] == 0.2
            mock_client.embeddings.create.assert_called_once_with(
                model="text-embedding-ada-002",
                input=["テスト1", "テスト2"],
            )

    @pytest.mark.asyncio
    async def test_create_embedding_empty_text(self) -> None:
        """
        異常系-空文字列のEmbedding生成

        Verifies that:
            - 空文字列でも正しく処理されること
        """
        # Arrange
        mock_client = MagicMock()
        mock_embedding_response = MagicMock()
        mock_embedding_response.data = [MagicMock(embedding=[0.0] * 1536)]
        mock_client.embeddings.create = AsyncMock(return_value=mock_embedding_response)

        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI",
            return_value=mock_client,
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                embedding_deployment_name="text-embedding-ada-002",
            )

            # Act
            result = await adapter.create_embedding("")

            # Assert
            assert isinstance(result, list)
            assert len(result) == 1536
            mock_client.embeddings.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_embedding_api_error(self) -> None:
        """
        異常系-API呼び出しエラー

        Verifies that:
            - API呼び出しでエラーが発生した場合、例外が発生すること
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.embeddings.create = AsyncMock(
            side_effect=Exception("API Error: Rate limit exceeded")
        )

        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI",
            return_value=mock_client,
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                embedding_deployment_name="text-embedding-ada-002",
            )

            # Act & Assert
            with pytest.raises(Exception) as exc_info:
                await adapter.create_embedding("テスト")

            assert "Rate limit exceeded" in str(exc_info.value)

    def test_is_reasoning_model_o1_preview(self) -> None:
        """
        正常系-o1-previewは推論モデルとして判定されること

        Verifies that:
            - o1-previewデプロイメントが推論モデルとして判定されること
        """
        # Arrange
        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI"
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="o1-preview",
            )

            # Act & Assert
            assert adapter._is_reasoning_model() is True

    def test_is_reasoning_model_o1_mini(self) -> None:
        """
        正常系-o1-miniは推論モデルとして判定されること

        Verifies that:
            - o1-miniデプロイメントが推論モデルとして判定されること
        """
        # Arrange
        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI"
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="o1-mini",
            )

            # Act & Assert
            assert adapter._is_reasoning_model() is True

    def test_is_reasoning_model_gpt4o_mini(self) -> None:
        """
        正常系-gpt-4o-miniは通常モデルとして判定されること

        Verifies that:
            - gpt-4o-miniデプロイメントが通常モデル（非推論モデル）として判定されること
        """
        # Arrange
        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI"
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="gpt-4o-mini",
            )

            # Act & Assert
            assert adapter._is_reasoning_model() is False

    def test_is_reasoning_model_gpt5_mini(self) -> None:
        """
        正常系-gpt-5-miniは通常モデルとして判定されること（重要なテストケース）

        Verifies that:
            - gpt-5-miniデプロイメントが通常モデル（非推論モデル）として判定されること
            - 以前のバグ（gpt-5パターンでgpt-5-miniを推論モデルと誤判定）が修正されていること
        """
        # Arrange
        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI"
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="gpt-5-mini",
            )

            # Act & Assert
            assert adapter._is_reasoning_model() is False

    def test_is_reasoning_model_custom_reasoning(self) -> None:
        """
        正常系-reasoning キーワードを含むカスタムデプロイメントは推論モデルとして判定されること

        Verifies that:
            - "reasoning"キーワードを含むデプロイメントが推論モデルとして判定されること
        """
        # Arrange
        with patch(
            "app.api.infra.adapters.azure_openai_adapter.AsyncAzureOpenAI"
        ):
            adapter = AzureOpenAIAdapter(
                api_key="test-key",
                api_version="2024-10-21",
                azure_endpoint="https://test.openai.azure.com",
                deployment_name="custom-reasoning-model",
            )

            # Act & Assert
            assert adapter._is_reasoning_model() is True
