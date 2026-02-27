"""
テストケース（ClaimItemExtractionService）

構成要件抽出サービスの動作を確認します。
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.prompt_builders.patent import ClaimItemExtractPromptBuilder
from app.api.application.services.patent import ClaimItemExtractionService
from app.api.infra.adapters import AzureOpenAIAdapter


class TestClaimItemExtractionService:
    """
    テストクラス（構成要件抽出サービス）

    テスト内容:
    - 構成要件の正常抽出
    - 空テキストのハンドリング
    - エラーハンドリング
    - PromptBuilderの依存性注入
    """

    @pytest.fixture
    def mock_adapter(self) -> MagicMock:
        return MagicMock(spec=AzureOpenAIAdapter)

    @pytest.fixture
    def mock_prompt_builder(self) -> MagicMock:
        mock = MagicMock(spec=ClaimItemExtractPromptBuilder)
        mock.build_system_prompt.return_value = "Mock system prompt"
        mock.build_user_prompt.return_value = "Mock user prompt"
        return mock

    @pytest.fixture
    def service(
        self,
        mock_adapter: MagicMock,
        mock_prompt_builder: MagicMock,
    ) -> ClaimItemExtractionService:
        """
        構成要件抽出サービスのインスタンスを返す
        """
        return ClaimItemExtractionService(
            openai_adapter=mock_adapter,
            prompt_builder=mock_prompt_builder,
        )

    @pytest.mark.asyncio
    async def test_extract_success(
        self,
        service: ClaimItemExtractionService,
        mock_adapter: MagicMock,
        mock_prompt_builder: MagicMock,
    ) -> None:
        """
        正常系-構成要件抽出成功

        Verifies that:
            - 請求項テキストから構成要件が正しく抽出されること
            - JSON形式で返却されること
        """
        # Arrange
        claim_text = "基材及び前記基材上のコーティングで構成される暗色又は黒色層複合材であって、前記基材は、カーボンブラック又はペリレンブラック顔料を含む、層複合材。"
        mock_response = {
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "基材及び前記基材上のコーティングで構成される暗色又は黒色層複合材",
                    "reference_numbers": [],
                },
                {
                    "item_number": "2",
                    "description": "基材は、カーボンブラック又はペリレンブラック顔料を含む",
                    "reference_numbers": [],
                },
            ]
        }
        mock_adapter.generate_json = AsyncMock(return_value=mock_response)

        # Act
        result = await service.extract(claim_text)

        # Assert
        assert len(result) == 2
        assert result[0]["item_number"] == "1"
        assert "基材及び前記基材上のコーティング" in result[0]["description"]
        assert result[1]["item_number"] == "2"
        assert "カーボンブラック" in result[1]["description"]

        # PromptBuilderが正しく呼ばれたことを確認
        mock_prompt_builder.build_system_prompt.assert_called_once()
        mock_prompt_builder.build_user_prompt.assert_called_once_with(claim_text)

        # APIが正しく呼ばれたことを確認
        mock_adapter.generate_json.assert_called_once()
        call_kwargs = mock_adapter.generate_json.call_args.kwargs
        assert "system_prompt" in call_kwargs
        assert "user_prompt" in call_kwargs
        assert call_kwargs["system_prompt"] == "Mock system prompt"
        assert call_kwargs["user_prompt"] == "Mock user prompt"

    @pytest.mark.asyncio
    async def test_extract_empty_text(
        self,
        service: ClaimItemExtractionService,
        mock_adapter: MagicMock,
    ) -> None:
        """
        異常系-空テキスト

        Verifies that:
            - 空テキストの場合は空リストを返すこと
            - APIを呼び出さないこと
        """
        # Arrange
        claim_text = ""

        # Act
        result = await service.extract(claim_text)

        # Assert
        assert result == []
        mock_adapter.generate_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_extract_no_items(
        self,
        service: ClaimItemExtractionService,
        mock_adapter: MagicMock,
    ) -> None:
        """
        異常系-構成要件が抽出できない

        Verifies that:
            - 構成要件が抽出できない場合は空リストを返すこと
        """
        # Arrange
        claim_text = "テスト請求項"
        mock_response = {"claim_items": []}
        mock_adapter.generate_json = AsyncMock(return_value=mock_response)

        # Act
        result = await service.extract(claim_text)

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_extract_error_handling(
        self,
        service: ClaimItemExtractionService,
        mock_adapter: MagicMock,
    ) -> None:
        """
        異常系-API呼び出しエラー

        Verifies that:
            - APIエラーが発生した場合は空リストを返すこと
            - 例外を上位に伝播させないこと
        """
        # Arrange
        claim_text = "テスト請求項"
        mock_adapter.generate_json = AsyncMock(side_effect=Exception("API Error"))

        # Act
        result = await service.extract(claim_text)

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_extract_batch(
        self,
        service: ClaimItemExtractionService,
        mock_adapter: MagicMock,
    ) -> None:
        """
        正常系-一括抽出

        Verifies that:
            - 複数の請求項から一括で構成要件を抽出できること
        """
        # Arrange
        claim_texts = ["請求項1", "請求項2"]
        mock_response = {
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "構成要件1",
                    "reference_numbers": [],
                }
            ]
        }
        mock_adapter.generate_json = AsyncMock(return_value=mock_response)

        # Act
        results = await service.extract_batch(claim_texts)

        # Assert
        assert len(results) == 2
        assert len(results[0]) == 1
        assert len(results[1]) == 1
        assert mock_adapter.generate_json.call_count == 2

    @pytest.mark.asyncio
    async def test_prompt_builder_injection(
        self,
        mock_adapter: MagicMock,
        mock_prompt_builder: MagicMock,
    ) -> None:
        """
        正常系-PromptBuilder依存性注入

        Verifies that:
            - PromptBuilderが正しく注入され、使用されること
        """
        # Arrange
        service = ClaimItemExtractionService(
            openai_adapter=mock_adapter,
            prompt_builder=mock_prompt_builder,
        )
        claim_text = "テスト請求項"
        mock_response = {
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "構成要件",
                    "reference_numbers": [],
                }
            ]
        }
        mock_adapter.generate_json = AsyncMock(return_value=mock_response)

        # Act
        await service.extract(claim_text)

        # Assert
        mock_prompt_builder.build_system_prompt.assert_called_once()
        mock_prompt_builder.build_user_prompt.assert_called_once_with(claim_text)
