from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchV2Phase2RepositoryProtocol,
)
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import WhitespaceSearchV2Phase2Request
from app.api.presentation.response.mcp.patent import (
    WhitespaceSearchV2Phase2Response,
)
from app.api.presentation.response.mcp.patent.schema.whitespace_search_v2_schema import (
    DetailedComparisonResultSchema,
    PatentDetailedComparisonSchema,
    ProvisionalClaimItemSchema,
    ProvisionalClaimSchema,
)
from app.core.exceptions import BadRequestException

__all__ = [
    "WhitespaceSearchV2Phase2Usecase",
]


class WhitespaceSearchV2Phase2Usecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            WhitespaceSearchV2Phase2Request,
            WhitespaceSearchV2Phase2Response,
        ]
    ]
):
    """
    ユースケース（特許ホワイトスペース探索 Ver.2 - Phase 2）
    """

    def __init__(
        self, repository: WhitespaceSearchV2Phase2RepositoryProtocol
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
            WhitespaceSearchV2Phase2Request,
            WhitespaceSearchV2Phase2Response,
        ],
    ) -> None:
        # リクエストを検証する
        request = presenter.request
        if not request.provisional_claims:
            raise BadRequestException("仮請求項リストが空です")
        if not request.target_patent_numbers:
            raise BadRequestException("対象特許番号リストが空です")
        if not request.step1_comparison_table:
            raise BadRequestException("Step1の比較表が空です")

        # 詳細分析を実行する（Step1の結果を活用）
        result_entity = await self._repository.analyze_detailed(
            provisional_claims=request.provisional_claims,
            target_patent_numbers=request.target_patent_numbers,
            step1_comparison_table=request.step1_comparison_table,
            temperature=request.temperature,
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
                DetailedComparisonResultSchema(
                    claim_number=result.claim_number,
                    claim_item_number=result.claim_item_number,
                    judgment=result.judgment,
                    score=result.score,
                    reference_location=result.reference_location,
                    rationale=result.rationale,
                )
                for result in patent_entity.comparison_results
            ]
            patents.append(
                PatentDetailedComparisonSchema(
                    patent_number=patent_entity.patent_number,
                    patent_title=patent_entity.patent_title,
                    comparison_results=comparison_results,
                )
            )

        # プレゼンターにレスポンスを設定する
        presenter.response = WhitespaceSearchV2Phase2Response(
            provisional_claims=provisional_claims,
            patents=patents,
            total_count=result_entity.total_count,
            match_count=result_entity.match_count,
            uncertain_count=result_entity.uncertain_count,
            mismatch_count=result_entity.mismatch_count,
        )
