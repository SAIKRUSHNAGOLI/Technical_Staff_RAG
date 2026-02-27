"""Patent Word Search Usecase"""

import logging

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.services.patent_word_search import PatentWordSearchService
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent_word_search import SearchRequest
from app.api.presentation.response.mcp.patent_word_search import SearchResponse

logger = logging.getLogger(__name__)

__all__ = ["SearchUsecase"]


class SearchUsecase(
    AbstractAsyncUsecase[PresenterProtocol[SearchRequest, SearchResponse]]
):
    """特許ワード検索 Usecase"""

    def __init__(self, service: PatentWordSearchService) -> None:
        """
        コンストラクタ

        Args:
            service: 特許ワード検索サービス
        """
        self._service = service

    @override
    async def execute(
        self, presenter: PresenterProtocol[SearchRequest, SearchResponse]
    ) -> None:
        """
        特許ワード検索を実行

        Args:
            presenter: プレゼンター
        """
        logger.info("Starting patent word search usecase")

        request = presenter.request

        # キーワード・カラムマッピングを辞書形式に変換
        keyword_column_mappings = [
            {
                "keyword": mapping.keyword,
                "target_columns": mapping.target_columns,
            }
            for mapping in request.keyword_column_mappings
        ]

        # サービス層を呼び出して検索実行
        results = await self._service.search_keywords(
            keyword_column_mappings=keyword_column_mappings,
            keyword_match_mode=request.keyword_match_mode,
            claim_date_from=request.claim_date_from,
            claim_date_to=request.claim_date_to,
            stage=request.stage,
        )

        # レスポンスを構築
        presenter.response = SearchResponse(
            results=results,
            total_count=len(results),
            status="success",
        )

        logger.info(
            f"Patent word search usecase completed: {len(results)} results found"
        )
