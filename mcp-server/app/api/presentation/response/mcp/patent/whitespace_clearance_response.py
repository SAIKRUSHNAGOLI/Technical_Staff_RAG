from pydantic import BaseModel, Field

from app.api.presentation.response.mcp.patent.schema import (
    NoveltyItemSchema,
)

__all__ = [
    "WhitespaceClearanceResponse",
]


class WhitespaceClearanceResponse(BaseModel):
    """
    レスポンスデータ（ホワイトスペース / クリアランス分析ツール）
    """

    items: list[NoveltyItemSchema] = Field(
        default_factory=list,
        description="新規性評価項目（JSONサマリー）",
    )
    total_patents: int = Field(
        default=0,
        description="分析した特許の総数",
    )
    high_novelty_count: int = Field(
        default=0,
        description="高新規性特許の数（スコア70以上、ホワイトスペース領域）",
    )
    low_novelty_count: int = Field(
        default=0,
        description="低新規性特許の数（スコア30未満、競合リスク高）",
    )
