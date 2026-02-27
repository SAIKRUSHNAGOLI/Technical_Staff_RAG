from pydantic import BaseModel, Field

from app.api.presentation.response.mcp.patent.schema import SimilarPatentSchema

__all__ = [
    "WhitespaceSearchResponse",
]


class WhitespaceSearchResponse(BaseModel):
    """
    レスポンスデータ（特許ホワイトスペース / 探索ツール）
    """

    patents: list[SimilarPatentSchema] = Field(
        default_factory=list,
        description="類似特許リスト（類似度上位順）",
    )
    total_count: int = Field(
        default=0,
        description="取得した特許の総数",
    )
