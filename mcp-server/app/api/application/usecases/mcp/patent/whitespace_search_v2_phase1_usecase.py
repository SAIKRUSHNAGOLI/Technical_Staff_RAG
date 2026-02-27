from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase1RepositoryProtocol,
)
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import WhitespaceSearchV2Phase1Request
from app.api.presentation.response.mcp.patent import (
    WhitespaceSearchV2Phase1Response,
)
from app.api.presentation.response.mcp.patent.schema.whitespace_search_v2_schema import (
    ComparisonResultSchema,
    PatentComparisonSchema,
    ProvisionalClaimItemSchema,
    ProvisionalClaimSchema,
)
from app.core.exceptions import BadRequestException

__all__ = [
    "WhitespaceSearchV2Phase1Usecase",
]


class WhitespaceSearchV2Phase1Usecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            WhitespaceSearchV2Phase1Request,
            WhitespaceSearchV2Phase1Response,
        ]
    ]
):
    """
    ユースケース（特許ホワイトスペース探索 Ver.2 - Phase 1）
    """

    def __init__(
        self, repository: WhitespaceSearchV2Phase1RepositoryProtocol
    ) -> None:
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
            WhitespaceSearchV2Phase1Request,
            WhitespaceSearchV2Phase1Response,
        ],
    ) -> None:
        # リクエストを検証する
        request = presenter.request
        if not request.provisional_claims:
            raise BadRequestException("仮請求項リストが空です")

        # 類似特許を検索し、構成要件ごとの判定を実行する
        result_entity = await self._repository.search_and_analyze(
            provisional_claims=request.provisional_claims,
            top=request.top,
        )

        # レスポンスデータを構築する
        provisional_claims = []
        for claim_entity in result_entity.provisional_claims:
            claim_items = [
                ProvisionalClaimItemSchema(
                    item_number=item.item_number,
                    item_description=item.item_description,
                )
                for item in claim_entity.claim_items
            ]
            provisional_claims.append(
                ProvisionalClaimSchema(
                    claim_number=claim_entity.claim_number,
                    claim_content=claim_entity.claim_content,
                    claim_items=claim_items,
                )
            )

        patents = []
        for patent_entity in result_entity.patents:
            comparison_results = [
                ComparisonResultSchema(
                    claim_number=result.claim_number,
                    claim_item_number=result.claim_item_number,
                    judgment=result.judgment,
                    reference_location=result.reference_location,
                )
                for result in patent_entity.comparison_results
            ]
            patents.append(
                PatentComparisonSchema(
                    patent_number=patent_entity.patent_number,
                    patent_title=patent_entity.patent_title,
                    comparison_results=comparison_results,
                )
            )

        # プレゼンターにレスポンスを設定する
        presenter.response = WhitespaceSearchV2Phase1Response(
            provisional_claims=provisional_claims,
            patents=patents,
            total_count=result_entity.total_count,
        )
