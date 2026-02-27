"""Test Generate Title Usecase"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.chat_ai import GenerateTitleUsecase
from app.api.presentation.request.mcp.chat_ai import GenerateTitleRequest


class TestGenerateTitleUsecase:
    """
    テストクラス（スレッドタイトル生成）

    テスト内容:
    - Service層に正しいパラメータを渡せているか
    - Service層から返ってきたタイトルを正しくレスポンスに変換できるか
    - 異なるAgent Typeに対して正しく処理されるか
    """

    @pytest.mark.asyncio
    async def test_execute_success_chat_ai(self) -> None:
        """
        正常系-CHAT_AI Agent Type

        Verifies that:
            - Serviceに正しいパラメータ（会話履歴、Agent Type）を渡せていること
            - レスポンスが正しく構築されていること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_title.return_value = "バイオマスプラスチックについて"

        # Usecaseをインスタンス化
        usecase = GenerateTitleUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        messages = [
            {"sender": "user", "content": "バイオマスプラスチックについて教えてください"},
            {
                "sender": "ai",
                "content": "バイオマスプラスチックは、植物由来の原料から作られる...",
            },
            {"sender": "user", "content": "どのような用途がありますか？"},
        ]
        mock_presenter.request = GenerateTitleRequest(
            messages=messages, agent_type="CHAT_AI"
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_title.assert_called_once_with(
            messages=messages, agent_type="CHAT_AI"
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.title == "バイオマスプラスチックについて"
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_success_patent_search(self) -> None:
        """
        正常系-PATENT_SEARCH Agent Type

        Verifies that:
            - PATENT_SEARCH Agent Typeでも正しく処理されること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_title.return_value = "バイオマスプラスチックの特許検索"

        # Usecaseをインスタンス化
        usecase = GenerateTitleUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        messages = [
            {
                "sender": "user",
                "content": "バイオマスプラスチックに関する特許を検索したい",
            },
            {"sender": "ai", "content": "検索式を生成いたします..."},
        ]
        mock_presenter.request = GenerateTitleRequest(
            messages=messages, agent_type="PATENT_SEARCH"
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_title.assert_called_once_with(
            messages=messages, agent_type="PATENT_SEARCH"
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.title == "バイオマスプラスチックの特許検索"
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_with_default_agent_type(self) -> None:
        """
        正常系-デフォルトAgent Type

        Verifies that:
            - Agent Typeが指定されない場合、デフォルト（CHAT_AI）が使われること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_title.return_value = "会話のタイトル"

        # Usecaseをインスタンス化
        usecase = GenerateTitleUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        messages = [
            {"sender": "user", "content": "こんにちは"},
            {"sender": "ai", "content": "こんにちは！"},
        ]
        mock_presenter.request = GenerateTitleRequest(
            messages=messages  # agent_type はデフォルト値
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証: デフォルトAgent Type（CHAT_AI）が使われること
        mock_service.generate_title.assert_called_once_with(
            messages=messages, agent_type="CHAT_AI"
        )

        # レスポンスが構築されること
        response = mock_presenter.response
        assert response.title == "会話のタイトル"
        assert response.status == "success"
