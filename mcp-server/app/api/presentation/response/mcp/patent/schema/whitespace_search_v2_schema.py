"""
特許ホワイトスペース探索 Ver.2 のスキーマ
"""

from pydantic import BaseModel, Field

__all__ = [
    "ProvisionalClaimItemSchema",
    "ProvisionalClaimSchema",
    "ComparisonResultSchema",
    "DetailedComparisonResultSchema",
    "PatentComparisonSchema",
    "PatentDetailedComparisonSchema",
]


class ProvisionalClaimItemSchema(BaseModel):
    """仮請求項の構成要件スキーマ"""

    item_number: str = Field(..., description="構成要件番号（\"1\", \"2\", \"3\"など）")
    item_description: str = Field(..., description="構成要件の説明")


class ProvisionalClaimSchema(BaseModel):
    """仮請求項スキーマ"""

    claim_number: str = Field(..., description="請求項番号")
    claim_content: str = Field(..., description="請求項の内容")
    claim_items: list[ProvisionalClaimItemSchema] = Field(
        ..., description="構成要件リスト"
    )


class ComparisonResultSchema(BaseModel):
    """比較結果スキーマ（Phase 1用）"""

    claim_number: str = Field(..., description="請求項番号")
    claim_item_number: str = Field(..., description="構成要件番号")
    judgment: str = Field(..., description="判定（\"○\" | \"△\" | \"×\"）")
    reference_location: str = Field(..., description="記載場所")


class DetailedComparisonResultSchema(BaseModel):
    """詳細比較結果スキーマ（Phase 2用）"""

    claim_number: str = Field(..., description="請求項番号")
    claim_item_number: str = Field(..., description="構成要件番号")
    judgment: str = Field(..., description="判定（\"○\" | \"△\" | \"×\"）")
    score: int = Field(..., ge=0, le=100, description="スコア（0-100%）")
    reference_location: str = Field(..., description="記載場所")
    rationale: str = Field(..., description="根拠")


class PatentComparisonSchema(BaseModel):
    """特許比較スキーマ（Phase 1用）"""

    patent_number: str = Field(..., description="特許番号")
    patent_title: str = Field(..., description="特許の名称")
    comparison_results: list[ComparisonResultSchema] = Field(
        ..., description="比較結果リスト"
    )


class PatentDetailedComparisonSchema(BaseModel):
    """特許詳細比較スキーマ（Phase 2用）"""

    patent_number: str = Field(..., description="特許番号")
    patent_title: str = Field(..., description="特許の名称")
    comparison_results: list[DetailedComparisonResultSchema] = Field(
        ..., description="詳細比較結果リスト"
    )
