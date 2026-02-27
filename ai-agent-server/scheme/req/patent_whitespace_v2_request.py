"""
Patent Whitespace V2 Request Schemas
"""

from typing import Any, Dict

from pydantic import BaseModel, Field


class PatentWhitespaceV2Step1Request(BaseModel):
    """Step1: 概要リスト生成リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    top: int = Field(1000, description="取得する類似特許の最大件数")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_whitespace_v2_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                    "本組成物は、ポリアミド樹脂（A）100重量部と、強化繊維（B）10～50重量部とを含む。",
                ],
                "top": 1000,
            }
        }


class PatentWhitespaceV2Step2Request(BaseModel):
    """Step2: 詳細リスト生成リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    target_patent_numbers: list[str] = Field(
        ..., description="対象特許番号リスト（最大1000件）"
    )
    step1_comparison_table: Dict[str, Any] = Field(
        ..., description="Step1の比較表結果（構成要件分解・判定・記載場所を含む）"
    )
    temperature: float = Field(0.1, description="温度パラメータ（0.0-1.0）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_whitespace_v2_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                ],
                "target_patent_numbers": [
                    "JP2021-123456",
                    "JP2020-987654",
                ],
                "step1_comparison_table": {
                    "provisional_claims": [],
                    "patents": [],
                    "total_count": 1000,
                },
                "temperature": 0.1,
            }
        }
