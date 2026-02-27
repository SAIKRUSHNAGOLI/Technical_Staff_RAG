from pydantic import BaseModel, Field

__all__ = [
    "FeatureEvaluationEntity",
]


class FeatureEvaluationEntity(BaseModel):
    """
    製品特徴のカテゴリ別評価エンティティ

    請求項レベル・構成要件レベルの両方で使用される共通エンティティです。
    開発製品の特徴をカテゴリ単位で評価します。
    """

    category: str = Field(
        ...,
        description="製品特徴のカテゴリ（例: 分子構造、組成、物性・特性）",
    )
    evaluation_points: list[str] = Field(
        default_factory=list,
        description="当該カテゴリにおける製品の具体的な特徴（箇条書き）",
    )
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="当該カテゴリにおける一致度スコア（0-100）",
    )
    rationale: str = Field(..., description="当該カテゴリの判定根拠")
