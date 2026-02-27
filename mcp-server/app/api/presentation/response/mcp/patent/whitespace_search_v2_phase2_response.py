from pydantic import BaseModel, Field

from app.api.presentation.response.mcp.patent.schema.whitespace_search_v2_schema import (
    PatentDetailedComparisonSchema,
    ProvisionalClaimSchema,
)

__all__ = [
    "WhitespaceSearchV2Phase2Response",
]


class WhitespaceSearchV2Phase2Response(BaseModel):
    """
    レスポンスデータ（特許ホワイトスペース探索 Ver.2 - Phase 2）
    """

    provisional_claims: list[ProvisionalClaimSchema] = Field(
        ..., description="仮請求項リスト"
    )
    patents: list[PatentDetailedComparisonSchema] = Field(
        ..., description="特許詳細比較リスト"
    )
    total_count: int = Field(..., description="分析した特許の総数")
    match_count: int = Field(..., description="一致（○）の数")
    uncertain_count: int = Field(..., description="不確実（△）の数")
    mismatch_count: int = Field(..., description="不一致（×）の数")
