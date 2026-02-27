from pydantic import BaseModel, Field

from .feature_evaluation_schema import FeatureEvaluationSchema

__all__ = [
    "ClaimItemDetailSchema",
]


class ClaimItemDetailSchema(BaseModel):
    """
    構成要件詳細スキーマ

    各構成要件の詳細評価情報を表します。
    """

    item_number: str = Field(..., description="構成要素番号（例: 1, 2, 3）")
    item_description: str = Field(..., description="構成要件の説明")
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="一致度スコア（0=✕不一致、1-99=△部分一致、100=○完全一致）",
    )
    matched_features: str = Field(..., description="一致した製品の特徴")
    rationale: str = Field(..., description="判定根拠")
    feature_evaluations: list[FeatureEvaluationSchema] = Field(
        default_factory=list,
        description="構成要件における製品特徴のカテゴリ別評価",
    )
