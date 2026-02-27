"""Patent Word Search Response Schema"""

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class SearchResponse(BaseModel):
    """特許ワード検索レスポンス"""

    results: List[Dict[str, Any]] = Field(
        ...,
        description="検索結果（BigQueryレコードのリスト）",
    )
    total_count: int = Field(
        ...,
        description="検索結果の件数",
        ge=0,
    )
    status: str = Field(
        default="success",
        description="処理ステータス",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "results": [
                    {
                        "material_text": "ポリエステル樹脂",
                        "example_name": "実施例1",
                        "title": "耐熱性樹脂組成物",
                        "claim_text": "アルコール成分を含む請求項",
                        "usage_text": "自動車部品",
                        "claim_date": "2022-03-15",
                        "stage": "有効",
                    }
                ],
                "total_count": 1,
                "status": "success",
            }
        }
