from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase1RepositoryProtocol,
)
from app.api.application.usecases.mcp.patent import WhitespaceSearchV2Phase1Usecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_whitespace,
    provide_azure_openai_adapter,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import (
    WhitespaceSearchV2Phase1Repository,
)
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import WhitespaceSearchV2Phase1Request
from app.api.presentation.response.mcp.patent import (
    WhitespaceSearchV2Phase1Response,
)

__all__ = [
    "provide_whitespace_search_v2_phase1_presenter",
    "provide_whitespace_search_v2_phase1_usecase",
]


def provide_whitespace_search_v2_phase1_presenter() -> PresenterProtocol[
    WhitespaceSearchV2Phase1Request,
    WhitespaceSearchV2Phase1Response,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        WhitespaceSearchV2Phase1Request,
        WhitespaceSearchV2Phase1Response,
    ].create_presenter()


def provide_repository(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    search_adapter: AzureAISearchAdapter = Depends(
        provide_azure_ai_search_adapter_for_whitespace
    ),
) -> WhitespaceSearchV2Phase1RepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        openai_adapter: Azure OpenAIアダプター
        search_adapter: Azure AI Searchアダプター

    Returns:
        リポジトリ
    """
    return WhitespaceSearchV2Phase1Repository(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )


def provide_whitespace_search_v2_phase1_usecase(
    repository: WhitespaceSearchV2Phase1RepositoryProtocol = Depends(
        provide_repository
    ),
) -> WhitespaceSearchV2Phase1Usecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return WhitespaceSearchV2Phase1Usecase(repository=repository)
