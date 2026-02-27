from pydantic import BaseModel, Field

from app.api.presentation.response.mcp.patent.schema.whitespace_search_v2_schema import (
    PatentComparisonSchema,
    ProvisionalClaimSchema,
)

__all__ = [
    "WhitespaceSearchV2Phase1Response",
]


class WhitespaceSearchV2Phase1Response(BaseModel):
    """
    レスポンスデータ（特許ホワイトスペース探索 Ver.2 - Phase 1）
    """

    provisional_claims: list[ProvisionalClaimSchema] = Field(
        ..., description="仮請求項リスト"
    )
    patents: list[PatentComparisonSchema] = Field(..., description="特許比較リスト")
    total_count: int = Field(..., description="取得した特許の総数")
