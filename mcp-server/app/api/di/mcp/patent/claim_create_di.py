from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClaimCreateRepositoryProtocol
from app.api.application.usecases.mcp.patent import ClaimCreateUsecase
from app.api.di.infra_di import provide_patent_analysis_service
from app.api.infra.repositories.mcp.patent import ClaimCreateRepository
from app.api.infra.services import PatentAnalysisService
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import ClaimCreateRequest
from app.api.presentation.response.mcp.patent import ClaimCreateResponse

__all__ = [
    "provide_claim_create_presenter",
    "provide_claim_create_usecase",
]


def provide_claim_create_presenter() -> PresenterProtocol[
    ClaimCreateRequest,
    ClaimCreateResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        ClaimCreateRequest,
        ClaimCreateResponse,
    ].create_presenter()


def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
) -> ClaimCreateRepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        analysis_service: 特許分析サービス

    Returns:
        リポジトリ
    """
    return ClaimCreateRepository(
        analysis_service=analysis_service,
    )


def provide_claim_create_usecase(
    repository: ClaimCreateRepositoryProtocol = Depends(provide_repository),
) -> ClaimCreateUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return ClaimCreateUsecase(repository=repository)
