from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase2RepositoryProtocol,
)
from app.api.application.usecases.mcp.patent import WhitespaceSearchV2Phase2Usecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_whitespace,
    provide_azure_openai_adapter,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import (
    WhitespaceSearchV2Phase2Repository,
)
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import WhitespaceSearchV2Phase2Request
from app.api.presentation.response.mcp.patent import (
    WhitespaceSearchV2Phase2Response,
)

__all__ = [
    "provide_whitespace_search_v2_phase2_presenter",
    "provide_whitespace_search_v2_phase2_usecase",
]


def provide_whitespace_search_v2_phase2_presenter() -> PresenterProtocol[
    WhitespaceSearchV2Phase2Request,
    WhitespaceSearchV2Phase2Response,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        WhitespaceSearchV2Phase2Request,
        WhitespaceSearchV2Phase2Response,
    ].create_presenter()


def provide_repository(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    search_adapter: AzureAISearchAdapter = Depends(
        provide_azure_ai_search_adapter_for_whitespace
    ),
) -> WhitespaceSearchV2Phase2RepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        openai_adapter: Azure OpenAIアダプター
        search_adapter: Azure AI Searchアダプター

    Returns:
        リポジトリ
    """
    return WhitespaceSearchV2Phase2Repository(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )


def provide_whitespace_search_v2_phase2_usecase(
    repository: WhitespaceSearchV2Phase2RepositoryProtocol = Depends(
        provide_repository
    ),
) -> WhitespaceSearchV2Phase2Usecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return WhitespaceSearchV2Phase2Usecase(repository=repository)
