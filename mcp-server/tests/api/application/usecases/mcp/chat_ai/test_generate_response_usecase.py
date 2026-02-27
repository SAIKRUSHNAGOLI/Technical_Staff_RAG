"""Test Generate Response Usecase"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.chat_ai import GenerateResponseUsecase
from app.api.presentation.request.mcp.chat_ai import GenerateRequest


class TestGenerateResponseUsecase:
    """
    テストクラス（チャットAI応答生成）

    テスト内容:
    - Service層に正しいパラメータを渡せているか
    - Service層から返ってきた応答を正しくレスポンスに変換できるか
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - Serviceに正しいパラメータ（ユーザーメッセージ）を渡せていること
            - レスポンスが正しく構築されていること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_response.return_value = (
            "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです。"
        )

        # Usecaseをインスタンス化
        usecase = GenerateResponseUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = GenerateRequest(
            message="バイオマスプラスチックについて教えてください"
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_response.assert_called_once_with(
            user_message="バイオマスプラスチックについて教えてください"
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert (
            response.response
            == "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです。"
        )
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_with_empty_message(self) -> None:
        """
        異常系-空のメッセージ

        Verifies that:
            - 空のメッセージでも処理が完了すること（バリデーションはRequest層で行う）
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_response.return_value = "申し訳ございません。質問を入力してください。"

        # Usecaseをインスタンス化
        usecase = GenerateResponseUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = GenerateRequest(message=" ")

        # 実行
        await usecase.execute(mock_presenter)

        # 検証: Serviceが呼ばれること
        mock_service.generate_response.assert_called_once_with(user_message=" ")

        # レスポンスが構築されること
        response = mock_presenter.response
        assert response.response == "申し訳ございません。質問を入力してください。"
        assert response.status == "success"
