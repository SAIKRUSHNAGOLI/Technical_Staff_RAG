from pydantic import BaseModel, Field

from .novelty_item_entity import NoveltyItemEntity

__all__ = [
    "NoveltyResultEntity",
]


class NoveltyResultEntity(BaseModel):
    """
    新規性評価結果エンティティ

    新規性評価（ホワイトスペース分析）の全体結果を表します。
    """

    items: list[NoveltyItemEntity] = Field(
        default_factory=list,
        description="新規性評価項目のリスト",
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
