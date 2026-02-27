"""Patent Word Search Request Schema"""

from typing import List, Optional

from pydantic import BaseModel, Field


class KeywordColumnMapping(BaseModel):
    """キーワード・カラムマッピング"""

    keyword: str = Field(..., description="検索キーワード", min_length=1)
    target_columns: Optional[List[str]] = Field(
        default=None,
        description="検索対象カラム（material_text, example_name, title, claim_text, usage_text）",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "keyword": "アルコール",
                "target_columns": ["claim_text"],
            }
        }


class SearchRequest(BaseModel):
    """特許ワード検索リクエスト"""

    keyword_column_mappings: List[KeywordColumnMapping] = Field(
        ...,
        description="キーワード・カラムマッピングリスト",
        min_length=1,
    )
    keyword_match_mode: str = Field(
        default="OR",
        description="キーワードマッチモード（AND または OR）",
        pattern="^(AND|OR)$",
    )
    claim_date_from: Optional[str] = Field(
        default=None,
        description="出願年From（YYYY-MM-DD形式）",
    )
    claim_date_to: Optional[str] = Field(
        default=None,
        description="出願年To（YYYY-MM-DD形式）",
    )
    stage: Optional[str] = Field(
        default=None,
        description="特許ステータス（無効/審査中/審査請求前/有効）",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "keyword_column_mappings": [
                    {"keyword": "アルコール", "target_columns": ["claim_text"]},
                    {"keyword": "樹脂", "target_columns": ["material_text"]},
                ],
                "keyword_match_mode": "OR",
                "claim_date_from": "2020-01-01",
                "claim_date_to": "2023-12-31",
                "stage": "有効",
            }
        }
