from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClaimCreateRepositoryProtocol
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import ClaimCreateRequest
from app.api.presentation.response.mcp.patent import ClaimCreateResponse
from app.api.presentation.response.mcp.patent.schema import ClaimItemSchema, ClaimSchema
from app.core.exceptions import BadRequestException

__all__ = [
    "ClaimCreateUsecase",
]


class ClaimCreateUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            ClaimCreateRequest,
            ClaimCreateResponse,
        ]
    ]
):
    """
    ユースケース（特許請求項作成ツール）
    """

    def __init__(self, repository: ClaimCreateRepositoryProtocol) -> None:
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
            ClaimCreateRequest,
            ClaimCreateResponse,
        ],
    ) -> None:
        # 特許請求項を作成する
        request = presenter.request
        if not request.patent_numbers:
            raise BadRequestException("特許番号リストが空です")

        if not request.invention_description.strip():
            raise BadRequestException("新規発明の説明が空です")

        # 特許番号リストから新しい請求項を作成する
        entity = await self._repository.create_claims_from_patents(
            patent_numbers=request.patent_numbers,
            invention_description=request.invention_description,
            temperature=request.temperature,
        )

        # レスポンスデータを構築する
        claims: list[ClaimSchema] = []
        for claim_entity in entity.claims:
            claim_items = [
                ClaimItemSchema(
                    item_number=item.item_number,
                    description=item.description,
                    reference_numbers=item.reference_numbers,
                )
                for item in claim_entity.claim_items
            ]
            claims.append(
                ClaimSchema(
                    claim_number=claim_entity.claim_number,
                    claim_items=claim_items,
                    summary=claim_entity.summary,
                )
            )

        presenter.response = ClaimCreateResponse(
            patent_number=entity.patent_number,
            title=entity.title,
            claims=claims,
            summary=entity.summary,
        )
