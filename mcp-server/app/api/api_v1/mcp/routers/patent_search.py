"""
特許検索関連ツール用MCPルーター

- generate-search-query: 特許検索式生成
"""

from fastapi import APIRouter, Depends, status

from app.api.application.presenters import PresenterProtocol
from app.api.application.usecases.mcp.patent_search import GenerateSearchQueryUsecase
from app.api.di.mcp.patent_search import (
    provide_generate_search_query_presenter,
    provide_generate_search_query_usecase,
)
from app.api.presentation.request.mcp.patent_search import GenerateSearchQueryRequest
from app.api.presentation.response.mcp.patent_search import GenerateSearchQueryResponse

router = APIRouter()


@router.post(
    "/generate-search-query",
    operation_id="patent_search_generate_query",
    description="発明内容から特許検索式を生成します。J-PlatPat、Google Patents、PatentSQUAREの検索式に対応しています。",
    summary="特許検索式生成ツール",
    response_model=GenerateSearchQueryResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_search_query(
    request: GenerateSearchQueryRequest,
    presenter: PresenterProtocol[
        GenerateSearchQueryRequest,
        GenerateSearchQueryResponse,
    ] = Depends(provide_generate_search_query_presenter),
    usecase: GenerateSearchQueryUsecase = Depends(provide_generate_search_query_usecase),
) -> GenerateSearchQueryResponse:
    """
    特許検索式生成（MCPツール）

    発明内容から特許検索式を生成します。
    検索タイプに応じて、J-PlatPat、Google Patents、PatentSQUAREの形式で出力します。

    Args:
        request: リクエストデータ（発明内容、検索タイプ）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        生成された検索式

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        検索タイプ:
        - J_PLATPAT: J-PlatPat論理式入力形式
        - GOOGLE_PATENTS: Google Patents検索バー形式
        - PATENT_SQUARE: PatentSQUARE検索形式
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response
