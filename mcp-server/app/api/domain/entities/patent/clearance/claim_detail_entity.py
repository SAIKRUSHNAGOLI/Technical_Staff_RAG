from pydantic import BaseModel, Field

from .claim_item_detail_entity import ClaimItemDetailEntity
from .feature_evaluation_entity import FeatureEvaluationEntity

__all__ = [
    "ClaimDetailEntity",
]


class ClaimDetailEntity(BaseModel):
    """
    請求項詳細エンティティ

    各請求項の詳細情報を表します。
    """

    claim_item: str = Field(..., description="請求項番号（例: 請求項1）")
    claim_number: str = Field(..., description="請求項番号（例: 1）")
    claim_content: str = Field(..., description="請求項の内容")
    product_match: str = Field(..., description="開発製品との対比（○/△/✕）")
    match_score: int = Field(
        default=0,
        ge=0,
        le=100,
        description="請求項全体の一致度スコア（0-100: 100=完全一致、1-99=部分一致、0=不一致）",
    )
    rationale: str = Field(..., description="判定の根拠")
    claim_item_details: list[ClaimItemDetailEntity] = Field(
        default_factory=list,
        description="構成要件ごとの詳細評価",
    )
    feature_evaluations: list[FeatureEvaluationEntity] = Field(
        default_factory=list,
        description="請求項全体における製品特徴のカテゴリ別評価",
    )
