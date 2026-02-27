from pydantic import BaseModel, Field

from .clearance_item_entity import ClearanceItemEntity

__all__ = [
    "ClearanceResultEntity",
]


class ClearanceResultEntity(BaseModel):
    """
    クリアランス分析結果エンティティ

    一致可能性分析の全体結果を表します。
    """

    items: list[ClearanceItemEntity] = Field(
        default_factory=list,
        description="対比表項目のリスト",
    )
    total_patents: int = Field(
        default=0,
        description="分析した特許の総数",
    )
    high_risk_count: int = Field(
        default=0,
        description="高一致性特許の数（スコア70以上）",
    )
