from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    KeywordClearanceRepositoryProtocol,
)
from app.api.application.usecases.mcp.patent import KeywordClearanceUsecase
from app.api.di.infra_di import (
    provide_azure_ai_search_adapter_for_clearance,
    provide_azure_openai_adapter,
    provide_patent_analysis_service,
    provide_patent_cache_service,
    provide_patent_image_service,
)
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.repositories.mcp.patent import KeywordClearanceRepository
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import KeywordClearanceRequest
from app.api.presentation.response.mcp.patent import KeywordClearanceResponse

__all__ = [
    "provide_keyword_clearance_presenter",
    "provide_keyword_clearance_usecase",
]


def provide_keyword_clearance_presenter() -> PresenterProtocol[
    KeywordClearanceRequest,
    KeywordClearanceResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        KeywordClearanceRequest,
        KeywordClearanceResponse,
    ].create_presenter()


def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(
        provide_azure_ai_search_adapter_for_clearance
    ),
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> KeywordClearanceRepositoryProtocol:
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
    return KeywordClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
        openai_adapter=openai_adapter,
    )


def provide_keyword_clearance_usecase(
    repository: KeywordClearanceRepositoryProtocol = Depends(provide_repository),
) -> KeywordClearanceUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return KeywordClearanceUsecase(repository=repository)
