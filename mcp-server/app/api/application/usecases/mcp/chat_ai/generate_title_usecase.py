"""Generate Title Usecase"""

import logging

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.services.chat_ai import ChatAiService
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.chat_ai import GenerateTitleRequest
from app.api.presentation.response.mcp.chat_ai import GenerateTitleResponse

logger = logging.getLogger(__name__)

__all__ = [
    "GenerateTitleUsecase",
]


class GenerateTitleUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            GenerateTitleRequest,
            GenerateTitleResponse,
        ]
    ]
):
    """
    ユースケース（スレッドタイトル生成）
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
            GenerateTitleRequest,
            GenerateTitleResponse,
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

        # スレッドタイトルを生成
        title = await self._service.generate_title(
            messages=request.messages,
            agent_type=request.agent_type,
        )

        # レスポンスを設定
        presenter.response = GenerateTitleResponse(
            title=title,
            status="success",
        )
