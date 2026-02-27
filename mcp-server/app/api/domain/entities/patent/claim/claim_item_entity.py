from pydantic import BaseModel, Field

__all__ = [
    "ClaimItemEntity",
]


class ClaimItemEntity(BaseModel):
    """
    構成要素エンティティ

    請求項を構成する個々の要素を表します。
    """

    item_number: str = Field(..., description="構成要素番号（例: 1, 1-1, 1-2）")
    description: str = Field(..., description="構成要素の説明")
    reference_numbers: list[str] = Field(
        default_factory=list,
        description="参照符号のリスト（例: ['10', '11', '12']）",
    )
