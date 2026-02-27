"""Generate Search Query Response Schema"""

from pydantic import BaseModel, Field


class GenerateSearchQueryResponse(BaseModel):
    """特許検索式生成レスポンス"""

    search_query: str = Field(..., description="生成された検索式")
    search_type: str = Field(..., description="検索タイプ")
    status: str = Field(default="success", description="処理ステータス")

    class Config:
        json_schema_extra = {
            "example": {
                "search_query": "[アミン/TX + amine/TX] * [CO2/TX + 二酸化炭素/TX] * [回収/TX + 捕集/TX] * [B01D53/00/IP]",
                "search_type": "J_PLATPAT",
                "status": "success",
            }
        }
