"""Patent Search Dependency Injection"""

from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.prompt_builders.patent_search import PatentSearchPromptBuilder
from app.api.application.services.patent_search import PatentSearchService
from app.api.application.usecases.mcp.patent_search import GenerateSearchQueryUsecase
from app.api.di.infra_di import provide_azure_openai_adapter
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent_search import GenerateSearchQueryRequest
from app.api.presentation.response.mcp.patent_search import GenerateSearchQueryResponse

__all__ = [
    "provide_generate_search_query_presenter",
    "provide_generate_search_query_usecase",
]


def provide_generate_search_query_presenter() -> PresenterProtocol[
    GenerateSearchQueryRequest,
    GenerateSearchQueryResponse,
]:
    """
    プレゼンターを提供する（検索式生成）

    Returns:
        プレゼンター
    """
    return Presenter[
        GenerateSearchQueryRequest,
        GenerateSearchQueryResponse,
    ].create_presenter()


def provide_patent_search_service(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> PatentSearchService:
    """
    特許検索サービスを提供する

    Args:
        openai_adapter: OpenAIアダプター

    Returns:
        特許検索サービス
    """
    prompt_builder = PatentSearchPromptBuilder()

    return PatentSearchService(
        openai_adapter=openai_adapter,
        prompt_builder=prompt_builder,
        temperature=0.0,
        max_tokens=2048,
    )


def provide_generate_search_query_usecase(
    service: PatentSearchService = Depends(provide_patent_search_service),
) -> GenerateSearchQueryUsecase:
    """
    ユースケースを提供する（検索式生成）

    Args:
        service: 特許検索サービス

    Returns:
        ユースケース
    """
    return GenerateSearchQueryUsecase(service=service)
