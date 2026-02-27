from typing import Optional

from pydantic import BaseModel, Field

from app.api.presentation.response.mcp.patent.schema import (
    ClearanceItemSchema,
)

__all__ = [
    "ClearanceResponse",
]


class ClearanceResponse(BaseModel):
    """
    レスポンスデータ（特許クリアランス分析ツール）
    """

    items: list[ClearanceItemSchema] = Field(
        default_factory=list,
        description="対比表項目（JSONサマリー）",
    )
    total_patents: int = Field(
        default=0,
        description="分析した特許の総数",
    )
    high_risk_count: int = Field(
        default=0,
        description="高一致性特許の数（スコア70以上）",
    )
    meta: Optional[dict] = Field(
        default=None,
        description="付加情報（tool, generated_at, version などのメタデータ）",
    )
