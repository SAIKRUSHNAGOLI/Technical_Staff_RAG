from pydantic import BaseModel, Field

__all__ = [
    "SimilarPatentEntity",
]


class SimilarPatentEntity(BaseModel):
    """
    類似特許エンティティ

    Azure AI Searchから取得した個別の類似特許情報を表します。
    """

    patent_number: str = Field(..., description="特許番号")
    patent_code: str | None = Field(
        default=None,
        description="特許コード（JP形式、例: JP2025087810A）",
    )
    title: str = Field(..., description="発明の名称")
    summary: str = Field(..., description="特許の要約")
    claims: str = Field(..., description="請求項")
    similarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="類似度スコア（コサイン類似度: 0.0-1.0、1.0が最も類似）",
    )
