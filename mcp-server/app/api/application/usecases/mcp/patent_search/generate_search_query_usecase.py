"""Generate Search Query Usecase"""

import logging

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.services.patent_search import PatentSearchService
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent_search import GenerateSearchQueryRequest
from app.api.presentation.response.mcp.patent_search import GenerateSearchQueryResponse

logger = logging.getLogger(__name__)

__all__ = [
    "GenerateSearchQueryUsecase",
]


class GenerateSearchQueryUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            GenerateSearchQueryRequest,
            GenerateSearchQueryResponse,
        ]
    ]
):
    """
    ユースケース（特許検索式生成）
    """

    def __init__(self, service: PatentSearchService) -> None:
        """
        コンストラクタ

        Args:
            service: 特許検索サービス
        """
        self._service = service

    @override
    async def execute(
        self,
        presenter: PresenterProtocol[
            GenerateSearchQueryRequest,
            GenerateSearchQueryResponse,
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

        # 特許検索式を生成
        search_query = await self._service.generate_search_query(
            invention_description=request.invention_description,
            search_type=request.search_type,
        )

        # レスポンスを設定
        presenter.response = GenerateSearchQueryResponse(
            search_query=search_query,
            search_type=request.search_type,
            status="success",
        )
