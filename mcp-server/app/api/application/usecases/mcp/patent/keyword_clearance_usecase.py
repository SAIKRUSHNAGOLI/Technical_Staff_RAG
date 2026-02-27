from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    KeywordClearanceRepositoryProtocol,
)
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import KeywordClearanceRequest
from app.api.presentation.response.mcp.patent import KeywordClearanceResponse
from app.core.exceptions import BadRequestException

__all__ = [
    "KeywordClearanceUsecase",
]


class KeywordClearanceUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            KeywordClearanceRequest,
            KeywordClearanceResponse,
        ]
    ]
):
    """
    ユースケース（キーワード特許クリアランス分析ツール）
    """

    def __init__(self, repository: KeywordClearanceRepositoryProtocol) -> None:
        """
        コンストラクタ

        Args:
            repository: リポジトリ
        """
        self._repository = repository

    @override
    async def execute(
        self,
        presenter: PresenterProtocol[
            KeywordClearanceRequest,
            KeywordClearanceResponse,
        ],
    ) -> None:
        # リクエストを検証する
        request = presenter.request
        if not request.invention_claims or not request.invention_claims.strip():
            raise BadRequestException("発明製品の説明が空です")

        # target_patent_numbersが空の場合、Repository層でベクトル検索を実行
        # （バリデーションなし: Noneまたは空リストの場合は自動的にベクトル検索モードになる）

        if not request.keywords or len(request.keywords) == 0:
            raise BadRequestException("キーワード情報が空です")

        # キーワード特許クリアランス分析を実行する
        result = await self._repository.analyze_keyword_clearance(
            invention_claims=request.invention_claims,
            keywords=request.keywords,
            target_patent_numbers=request.target_patent_numbers,
            temperature=request.temperature,
            use_latest_analysis=request.use_latest_analysis,
        )

        # レスポンスデータを構築する
        presenter.response = KeywordClearanceResponse(
            summary_table=result.get("summary_table", []),
            claim_evaluations=result.get("claim_evaluations", []),
            total_patents=result.get("total_patents", 0),
            match_count=result.get("match_count", 0),
            uncertain_count=result.get("uncertain_count", 0),
            mismatch_count=result.get("mismatch_count", 0),
        )
