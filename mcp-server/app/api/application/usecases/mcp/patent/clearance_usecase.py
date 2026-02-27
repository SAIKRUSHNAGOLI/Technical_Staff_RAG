import re
from datetime import datetime, timezone

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClearanceRepositoryProtocol
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import ClearanceRequest
from app.api.presentation.response.mcp.patent import ClearanceResponse
from app.api.presentation.response.mcp.patent.schema import (
    ClaimDetailSchema,
    ClaimItemDetailSchema,
    ClearanceItemSchema,
    ComparisonTableSchema,
    FeatureEvaluationSchema,
)
from app.core.exceptions import BadRequestException
from app.decorators.access_control import private
from app.utils.patent_utils import generate_uuid

__all__ = [
    "ClearanceUsecase",
]


class ClearanceUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            ClearanceRequest,
            ClearanceResponse,
        ]
    ]
):
    """
    ユースケース（特許クリアランス分析ツール）
    """

    def __init__(self, repository: ClearanceRepositoryProtocol) -> None:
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
            ClearanceRequest,
            ClearanceResponse,
        ],
    ) -> None:
        # リクエストを検証する
        request = presenter.request
        if not request.target_patent_numbers:
            raise BadRequestException("クリアランス対象特許番号リストが空です")

        if not request.invention_claims.strip():
            raise BadRequestException("発明製品の請求項が空です")

        # 特許クリアランス分析を実行する
        result_entity = await self._repository.analyze_patent_clearance(
            invention_claims=request.invention_claims,
            target_patent_numbers=request.target_patent_numbers,
            temperature=request.temperature,
            use_latest_analysis=request.use_latest_analysis,
        )

        # レスポンスデータを構築する
        items = []
        for item in result_entity.items:
            # 対比表を生成する
            item_comparison_tables = [
                ComparisonTableSchema(
                    comparison_id=generate_uuid(),
                    patent_number=table.patent_number,
                    patent_title=table.patent_title,
                    claim_details=[
                        ClaimDetailSchema(
                            claim_item=detail.claim_item,
                            claim_number=self._extract_claim_number(detail.claim_item),
                            claim_content=detail.claim_content,
                            product_match=detail.product_match,
                            match_score=detail.match_score,
                            rationale=detail.rationale,
                            claim_item_details=[
                                ClaimItemDetailSchema(
                                    item_number=item.item_number,
                                    item_description=item.item_description,
                                    match_score=item.match_score,
                                    matched_features=item.matched_features,
                                    rationale=item.rationale,
                                    feature_evaluations=[
                                        FeatureEvaluationSchema(
                                            category=feat.category,
                                            evaluation_points=feat.evaluation_points,
                                            match_score=feat.match_score,
                                            rationale=feat.rationale,
                                        )
                                        for feat in item.feature_evaluations
                                    ],
                                )
                                for item in detail.claim_item_details
                            ],
                            feature_evaluations=[
                                FeatureEvaluationSchema(
                                    category=feat.category,
                                    evaluation_points=feat.evaluation_points,
                                    match_score=feat.match_score,
                                    rationale=feat.rationale,
                                )
                                for feat in detail.feature_evaluations
                            ],
                        )
                        for detail in table.claim_details
                    ],
                    overall_judgment=table.overall_judgment,
                )
                for table in item.comparison_tables
            ]

            # 各特許の請求項詳細を取得する
            patent_claims = await self._repository.fetch_claim_details(
                item.patent_number
            )
            items.append(
                ClearanceItemSchema(
                    patent_number=item.patent_number,
                    patent_code=item.patent_code,
                    patent_title=item.patent_title,
                    infringement_score=item.infringement_score,
                    summary=item.summary,
                    google_patents_url=item.google_patents_url or "",
                    comparison_tables=item_comparison_tables,
                    claims=patent_claims,
                )
            )

        # 一致可能性降順でソート、同じスコアの場合は特許コード昇順
        items.sort(key=lambda x: (-x.infringement_score, x.patent_code))

        # レスポンスデータを構築する
        meta = {
            "tool": "patent_clearance",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "version": "v1",
        }
        presenter.response = ClearanceResponse(
            items=items,
            total_patents=result_entity.total_patents,
            high_risk_count=result_entity.high_risk_count,
            meta=meta,
        )

    @private
    @staticmethod
    def _extract_claim_number(claim_item: str) -> str:
        """
        請求項番号から番号部分を抽出する

        Args:
            claim_item: 請求項番号（例: "請求項1", "1", "Claim 1"）

        Returns:
            番号部分（例: "1"）
        """

        # 数字を抽出する
        match = re.search(r"\d+", claim_item)
        if match:
            return match.group()

        # 数字が見つからない場合は元の文字列を返す
        return claim_item
