"""Generate Search Query Request Schema"""

from pydantic import BaseModel, Field


class GenerateSearchQueryRequest(BaseModel):
    """特許検索式生成リクエスト"""

    invention_description: str = Field(
        ..., description="発明内容の説明", min_length=1
    )
    search_type: str = Field(
        ...,
        description="検索タイプ（J_PLATPAT または GOOGLE_PATENTS）",
        pattern="^(J_PLATPAT|GOOGLE_PATENTS|PATENT_SQUARE)$",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "invention_description": "アミンを用いたCO2回収技術",
                "search_type": "J_PLATPAT",
            }
        }
