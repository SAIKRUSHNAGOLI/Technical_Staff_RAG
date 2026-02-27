"""Patent Word Search Dependency Injection"""

from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.services.patent_word_search import PatentWordSearchService
from app.api.application.usecases.mcp.patent_word_search import SearchUsecase
from app.api.di.infra_di import provide_bigquery_adapter
from app.api.infra.adapters import BigQueryAdapter
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent_word_search import SearchRequest
from app.api.presentation.response.mcp.patent_word_search import SearchResponse

__all__ = [
    "provide_search_presenter",
    "provide_search_usecase",
    "provide_patent_word_search_service",
]


def provide_search_presenter() -> PresenterProtocol[
    SearchRequest,
    SearchResponse,
]:
    """
    プレゼンターを提供する（検索）

    Returns:
        プレゼンター
    """
    return Presenter[
        SearchRequest,
        SearchResponse,
    ].create_presenter()


def provide_patent_word_search_service(
    bigquery_adapter: BigQueryAdapter = Depends(provide_bigquery_adapter),
) -> PatentWordSearchService:
    """
    特許ワード検索サービスを提供する

    Args:
        bigquery_adapter: BigQueryアダプター

    Returns:
        特許ワード検索サービス
    """
    return PatentWordSearchService(bigquery_adapter=bigquery_adapter)


def provide_search_usecase(
    service: PatentWordSearchService = Depends(provide_patent_word_search_service),
) -> SearchUsecase:
    """
    ユースケースを提供する（検索）

    Args:
        service: 特許ワード検索サービス

    Returns:
        ユースケース
    """
    return SearchUsecase(service=service)
