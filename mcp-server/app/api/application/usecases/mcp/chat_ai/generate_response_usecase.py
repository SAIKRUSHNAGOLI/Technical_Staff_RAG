"""Generate Response Usecase"""

import logging

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.services.chat_ai import ChatAiService
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.chat_ai import GenerateRequest
from app.api.presentation.response.mcp.chat_ai import GenerateResponse

logger = logging.getLogger(__name__)

__all__ = [
    "GenerateResponseUsecase",
]


class GenerateResponseUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            GenerateRequest,
            GenerateResponse,
        ]
    ]
):
    """
    ユースケース（チャットAI応答生成）
    """

    def __init__(self, service: ChatAiService) -> None:
        """
        コンストラクタ

        Args:
            service: チャットAIサービス
        """
        self._service = service

    @override
    async def execute(
        self,
        presenter: PresenterProtocol[
            GenerateRequest,
            GenerateResponse,
        ],
    ) -> None:
        """
        ユースケースを実行します。

        Args:
            presenter: プレゼンター

        Returns:
            None
        """
        request = presenter.request

        # AI応答を生成
        response_text = await self._service.generate_response(
            user_message=request.message
        )

        # レスポンスを設定
        presenter.response = GenerateResponse(
            response=response_text,
            status="success",
        )
