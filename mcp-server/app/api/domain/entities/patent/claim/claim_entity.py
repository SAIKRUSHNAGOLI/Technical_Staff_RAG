from pydantic import BaseModel, Field

from .claim_item_entity import ClaimItemEntity

__all__ = [
    "ClaimEntity",
]


class ClaimEntity(BaseModel):
    """
    請求項エンティティ

    特許の独立請求項とその構成要素を表します。
    """

    claim_number: str = Field(..., description="請求項番号（例: 1, 2, 3）")
    claim_text: str | None = Field(
        default=None,
        description="請求項の全文テキスト",
    )
    claim_type: str | None = Field(
        default=None,
        description="請求項の種別（independent: 独立請求項, dependent: 従属請求項）",
    )
    dependent_claim_numbers: list[str] | None = Field(
        default=None,
        description="従属元請求項番号のリスト（従属請求項の場合のみ）",
    )
    claim_items: list[ClaimItemEntity] = Field(
        default_factory=list,
        description="構成要素のリスト",
    )
    summary: str | None = Field(
        default=None,
        description="請求項の概要",
    )
