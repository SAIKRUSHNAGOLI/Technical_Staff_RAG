from pydantic import BaseModel, Field

from .claim_schema import ClaimSchema
from .comparison_table_schema import ComparisonTableSchema
from .patent_claim_image_schema import PatentClaimImageSchema

__all__ = [
    "NoveltyItemSchema",
]


class NoveltyItemSchema(BaseModel):
    """
    新規性評価項目スキーマ
    """

    patent_number: str = Field(..., description="特許番号")
    patent_code: str = Field(
        ...,
        description="特許コード（例: JP7748603B2）",
    )
    patent_title: str = Field(..., description="特許の名称")
    novelty_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="新規性スコア（0-100のパーセント値）",
    )
    summary: str = Field(..., description="新規性評価の要約説明")
    google_patents_url: str = Field(
        default="",
        description="Google Patents URL",
    )
    comparison_tables: list[ComparisonTableSchema] = Field(
        default_factory=list,
        description="詳細対比表",
    )
    claims: list[ClaimSchema] = Field(
        default_factory=list,
        description="請求項詳細（構成要素・画像含む）",
    )
    claim_images: list[PatentClaimImageSchema] = Field(
        default_factory=list,
        description="特許請求項画像（Base64エンコード）",
    )
