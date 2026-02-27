from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchRepositoryProtocol,
)
from app.api.application.usecases.mcp.patent import WhitespaceSearchUsecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_whitespace,
    provide_azure_openai_adapter,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import WhitespaceSearchRepository
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import WhitespaceSearchRequest
from app.api.presentation.response.mcp.patent import WhitespaceSearchResponse

__all__ = [
    "provide_whitespace_search_presenter",
    "provide_whitespace_search_usecase",
]


def provide_whitespace_search_presenter() -> PresenterProtocol[
    WhitespaceSearchRequest,
    WhitespaceSearchResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        WhitespaceSearchRequest,
        WhitespaceSearchResponse,
    ].create_presenter()


def provide_repository(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_whitespace),
) -> WhitespaceSearchRepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        openai_adapter: Azure OpenAIアダプター
        search_adapter: Azure AI Searchアダプター

    Returns:
        リポジトリ
    """
    return WhitespaceSearchRepository(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )


def provide_whitespace_search_usecase(
    repository: WhitespaceSearchRepositoryProtocol = Depends(provide_repository),
) -> WhitespaceSearchUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return WhitespaceSearchUsecase(repository=repository)
