from pydantic import BaseModel, Field

from app.api.domain.entities.patent.common import SimilarPatentEntity

__all__ = [
    "WhitespaceSearchEntity",
]


class WhitespaceSearchEntity(BaseModel):
    """
    ホワイトスペース探索結果エンティティ

    ホワイトスペース探索の全体結果を表します。
    """

    patents: list[SimilarPatentEntity] = Field(
        default_factory=list,
        description="類似特許リスト（類似度上位順）",
    )
    total_count: int = Field(
        default=0,
        ge=0,
        description="取得した特許の総数",
    )
