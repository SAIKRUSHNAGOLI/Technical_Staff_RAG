from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceClearanceRepositoryProtocol,
)
from app.api.application.usecases.mcp.patent import WhitespaceClearanceUsecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_whitespace,
    provide_azure_openai_adapter,
    provide_patent_analysis_service,
    provide_patent_cache_service,
    provide_patent_image_service,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import WhitespaceClearanceRepository
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import WhitespaceClearanceRequest
from app.api.presentation.response.mcp.patent import WhitespaceClearanceResponse

__all__ = [
    "provide_whitespace_clearance_presenter",
    "provide_whitespace_clearance_usecase",
]


def provide_whitespace_clearance_presenter() -> PresenterProtocol[
    WhitespaceClearanceRequest,
    WhitespaceClearanceResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        WhitespaceClearanceRequest,
        WhitespaceClearanceResponse,
    ].create_presenter()


def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_whitespace),
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> WhitespaceClearanceRepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        analysis_service: 特許分析サービス
        search_adapter: Azure AI Searchアダプター
        image_service: 特許画像サービス
        cache_service: 特許キャッシュサービス（Redis）
        openai_adapter: Azure OpenAIアダプター（ベクトル検索用embedding生成）

    Returns:
        リポジトリ
    """
    return WhitespaceClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
        openai_adapter=openai_adapter,
    )


def provide_whitespace_clearance_usecase(
    repository: WhitespaceClearanceRepositoryProtocol = Depends(provide_repository),
) -> WhitespaceClearanceUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return WhitespaceClearanceUsecase(repository=repository)
