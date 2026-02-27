"""
Patent Clearance Request Schemas
"""

from pydantic import BaseModel, Field


class PatentClearanceRequest(BaseModel):
    """特許クリアランス実行リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    invention_claims: str = Field(..., description="発明製品の説明テキスト")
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
                "task_id": "patent_clearance_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "invention_claims": "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。本組成物は、ポリアミド樹脂（A）100重量部と、強化繊維（B）10～50重量部と、難燃剤（C）5～20重量部とを含む。",
                "target_patent_numbers": [
                    "JP2021-123456",
                    "JP2020-987654",
                    "US2019-234567",
                ],
                "use_target_patents": True,
                "temperature": 0.1,
            }
        }
