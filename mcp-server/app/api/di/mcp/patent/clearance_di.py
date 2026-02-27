from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClearanceRepositoryProtocol
from app.api.application.usecases.mcp.patent import ClearanceUsecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_clearance,
    provide_azure_openai_adapter,
    provide_patent_analysis_service,
    provide_patent_cache_service,
    provide_patent_image_service,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import ClearanceRepository
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import ClearanceRequest
from app.api.presentation.response.mcp.patent import ClearanceResponse

__all__ = [
    "provide_clearance_presenter",
    "provide_clearance_usecase",
]


def provide_clearance_presenter() -> PresenterProtocol[
    ClearanceRequest,
    ClearanceResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        ClearanceRequest,
        ClearanceResponse,
    ].create_presenter()


def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_clearance),
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> ClearanceRepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        analysis_service: 特許分析サービス
        search_adapter: Azure AI Searchアダプター（クリアランス分析用）
        image_service: 特許画像サービス（画像Base64エンコード用）
        cache_service: 特許キャッシュサービス（Redis）
        openai_adapter: Azure OpenAIアダプター（ベクトル検索用embedding生成）

    Returns:
        リポジトリ
    """
    return ClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
        openai_adapter=openai_adapter,
    )


def provide_clearance_usecase(
    repository: ClearanceRepositoryProtocol = Depends(provide_repository),
) -> ClearanceUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return ClearanceUsecase(repository=repository)
