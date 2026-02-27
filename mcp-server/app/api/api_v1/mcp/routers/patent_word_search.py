"""Patent Word Search Router"""

import logging

from fastapi import APIRouter, Depends, status

from app.api.application.presenters import PresenterProtocol
from app.api.application.usecases.mcp.patent_word_search import SearchUsecase
from app.api.di.mcp.patent_word_search import (
    provide_search_presenter,
    provide_search_usecase,
)
from app.api.presentation.request.mcp.patent_word_search import SearchRequest
from app.api.presentation.response.mcp.patent_word_search import SearchResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/search",
    operation_id="patent_word_search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="特許ワード検索",
    description="キーワード・カラムマッピングを使用してBigQueryから特許データを検索します",
)
async def search(
    request: SearchRequest,
    presenter: PresenterProtocol[SearchRequest, SearchResponse] = Depends(
        provide_search_presenter
    ),
    usecase: SearchUsecase = Depends(provide_search_usecase),
) -> SearchResponse:
    """
    特許ワード検索を実行

    Args:
        request: 検索リクエスト
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        検索結果
    """
    logger.info("Patent word search endpoint called")

    # プレゼンターにリクエストを設定
    presenter.request = request

    # ユースケース実行
    await usecase.execute(presenter)

    logger.info(
        f"Patent word search completed: {presenter.response.total_count} results"
    )

    return presenter.response
