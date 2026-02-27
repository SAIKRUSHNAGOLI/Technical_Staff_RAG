from pydantic import Field

from app.api.domain.entities.patent.common import BasePatentItemEntity

__all__ = [
    "NoveltyItemEntity",
]


class NoveltyItemEntity(BasePatentItemEntity):
    """
    新規性評価項目エンティティ

    新規性評価結果の1行を表します。
    """

    novelty_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="新規性スコア（0-100のパーセント値）",
    )
