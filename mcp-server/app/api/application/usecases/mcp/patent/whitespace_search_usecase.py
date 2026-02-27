from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import (
    WhitespaceSearchRepositoryProtocol,
)
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.presentation.request.mcp.patent import WhitespaceSearchRequest
from app.api.presentation.response.mcp.patent import WhitespaceSearchResponse
from app.api.presentation.response.mcp.patent.schema import SimilarPatentSchema
from app.core.exceptions import BadRequestException

__all__ = [
    "WhitespaceSearchUsecase",
]


class WhitespaceSearchUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            WhitespaceSearchRequest,
            WhitespaceSearchResponse,
        ]
    ]
):
    """
    ユースケース（特許ホワイトスペース / 探索ツール）
    """

    def __init__(self, repository: WhitespaceSearchRepositoryProtocol) -> None:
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
            WhitespaceSearchRequest,
            WhitespaceSearchResponse,
        ],
    ) -> None:
        # リクエストを検証する
        request = presenter.request
        if not request.provisional_claims:
            raise BadRequestException("仮請求項リストが空です")

        # 複数の請求項を改行で結合
        combined_claims = "\n\n".join(request.provisional_claims)

        # 類似特許を検索する
        result_entity = await self._repository.search_similar_patents(
            combined_claims=combined_claims,
            top=request.top,
            enable_reranking=request.enable_reranking,
            reranking_count=request.reranking_count,
            reranking_batch_size=request.reranking_batch_size,
        )

        # レスポンスデータを構築する
        patents = []
        for patent_entity in result_entity.patents:
            patent_schema = SimilarPatentSchema(
                patent_number=patent_entity.patent_number,
                patent_code=patent_entity.patent_code,
                title=patent_entity.title,
                summary=patent_entity.summary,
                claims=patent_entity.claims,
                similarity_score=patent_entity.similarity_score,
            )
            patents.append(patent_schema)

        # プレゼンターにレスポンスを設定する
        presenter.response = WhitespaceSearchResponse(
            patents=patents,
            total_count=result_entity.total_count,
        )
