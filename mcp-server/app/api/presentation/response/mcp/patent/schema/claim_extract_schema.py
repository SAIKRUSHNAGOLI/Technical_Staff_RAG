from pydantic import BaseModel, Field

from .claim_image_schema import ClaimImageSchema
from .claim_item_schema import ClaimItemSchema

__all__ = [
    "ClaimExtractSchema",
]


class ClaimExtractSchema(BaseModel):
    """
    請求項スキーマ（請求項抽出ツール用）

    構成要素（claim_items）を含む完全な請求項情報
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
    claim_items: list[ClaimItemSchema] = Field(
        default_factory=list,
        description="構成要素",
    )
    images: list[ClaimImageSchema] = Field(
        default_factory=list,
        description="請求項関連画像",
    )
    summary: str | None = Field(
        default=None,
        description="請求項の要約",
    )
