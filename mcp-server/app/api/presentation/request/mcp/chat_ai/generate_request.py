"""Chat AI Generate Request Schema"""

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """チャットAI応答生成リクエスト"""

    message: str = Field(..., description="ユーザーメッセージ", min_length=1)

    class Config:
        json_schema_extra = {
            "example": {"message": "バイオマスプラスチックについて教えてください"}
        }
