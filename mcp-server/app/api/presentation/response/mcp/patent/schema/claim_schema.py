from pydantic import BaseModel, Field

from .claim_image_schema import ClaimImageSchema

__all__ = [
    "ClaimSchema",
]


class ClaimSchema(BaseModel):
    """
    請求項スキーマ
    """

    claim_number: str = Field(..., description="請求項番号（例: 1, 2, 3）")
    claim_text: str | None = Field(
        default=None,
        description="請求項の全文テキスト",
    )
    claim_type: str | None = Field(
        default=None,
        description="請求項種別（independent: 独立請求項, dependent: 従属請求項）",
    )
    dependent_claim_numbers: list[str] | None = Field(
        default=None,
        description="従属元請求項番号（従属請求項の場合のみ）",
    )
    images: list[ClaimImageSchema] = Field(
        default_factory=list,
        description="請求項関連画像",
    )
