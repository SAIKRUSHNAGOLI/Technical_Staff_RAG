from pydantic import BaseModel, Field

from .claim_detail_entity import ClaimDetailEntity

__all__ = [
    "ComparisonTableEntity",
]


class ComparisonTableEntity(BaseModel):
    """
    対比表エンティティ

    1特許分の対比表情報を表します。
    """

    comparison_id: str = Field(..., description="対比表の一意識別子（UUID）")
    patent_number: str = Field(..., description="特許番号")
    patent_title: str = Field(..., description="特許の名称")
    claim_details: list[ClaimDetailEntity] = Field(
        default_factory=list,
        description="請求項詳細のリスト",
    )
    overall_judgment: str = Field(..., description="全体の判定結果")
