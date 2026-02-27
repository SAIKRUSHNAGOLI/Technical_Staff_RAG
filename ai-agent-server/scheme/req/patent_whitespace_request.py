"""
Patent Whitespace Request Schemas
"""

from pydantic import BaseModel, Field


class PatentWhitespaceSearchRequest(BaseModel):
    """Phase 1: 類似特許探索リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    top: int = Field(1000, description="取得する類似特許の最大件数")
    enable_reranking: bool = Field(True, description="再ランキング有効化")
    reranking_count: int = Field(100, description="再ランキング件数")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_whitespace_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                    "本組成物は、ポリアミド樹脂（A）100重量部と、強化繊維（B）10～50重量部とを含む。",
                ],
                "top": 1000,
                "enable_reranking": True,
                "reranking_count": 100,
            }
        }


class PatentWhitespaceClearanceRequest(BaseModel):
    """Phase 2: 新規性評価リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    target_patent_numbers: list[str] = Field(..., description="対象特許番号リスト")
    temperature: float = Field(0.1, description="温度パラメータ（0.0-2.0）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_whitespace_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                ],
                "target_patent_numbers": [
                    "JP2021-123456",
                    "JP2020-987654",
                ],
                "temperature": 0.1,
            }
        }
