"""
Keyword Clearance Request Schemas
"""

from pydantic import BaseModel, Field


class KeywordClearanceRequest(BaseModel):
    """キーワード特許クリアランス実行リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    invention_claims: str = Field(..., description="発明製品の説明テキスト")
    keywords: list[dict] = Field(..., description="キーワード情報のリスト")
    target_patent_numbers: list[str] | None = Field(
        default=None,
        description="クリアランス対象特許番号リスト（空の場合はベクトル検索で類似特許を抽出）",
    )
    use_target_patents: bool = Field(
        default=False,
        description="CSVアップロードを使用するかどうか（True: CSV使用、False: ベクトル検索）",
    )
    temperature: float = Field(0.1, description="温度パラメータ（0.0-2.0）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "keyword_clearance_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "keywords": [
                    {
                        "title": "分子構造",
                        "category": "MOLECULAR_STRUCTURE",
                        "keyword": {
                            "base": "ポリアミド",
                            "top_concept": ["ポリマー", "樹脂"],
                            "bottom_concept": ["ナイロン6", "ナイロン66"],
                            "synonym": ["PA", "polyamide"],
                        },
                        "importance": 0.8,
                    }
                ],
                "target_patent_numbers": [
                    "JP2021-123456",
                    "JP2020-987654",
                ],
                "use_target_patents": True,
                "temperature": 0.1,
            }
        }
