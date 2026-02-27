from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClaimExtractRepositoryProtocol
from app.api.application.usecases.mcp.patent import ClaimExtractUsecase
from app.api.di.infra_di import provide_patent_analysis_service
from app.api.infra.repositories.mcp.patent import ClaimExtractRepository
from app.api.infra.services import PatentAnalysisService
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.patent import ClaimExtractRequest
from app.api.presentation.response.mcp.patent import ClaimExtractResponse

__all__ = [
    "provide_claim_extract_presenter",
    "provide_claim_extract_usecase",
]


def provide_claim_extract_presenter() -> PresenterProtocol[
    ClaimExtractRequest,
    ClaimExtractResponse,
]:
    """
    プレゼンターを提供する

    Returns:
        プレゼンター
    """
    return Presenter[
        ClaimExtractRequest,
        ClaimExtractResponse,
    ].create_presenter()


def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
) -> ClaimExtractRepositoryProtocol:
    """
    リポジトリを提供する

    Args:
        analysis_service: 特許分析サービス

    Returns:
        リポジトリ
    """
    return ClaimExtractRepository(analysis_service=analysis_service)


def provide_claim_extract_usecase(
    repository: ClaimExtractRepositoryProtocol = Depends(provide_repository),
) -> ClaimExtractUsecase:
    """
    ユースケースを提供する

    Args:
        repository: リポジトリ

    Returns:
        ユースケース
    """
    return ClaimExtractUsecase(repository=repository)
