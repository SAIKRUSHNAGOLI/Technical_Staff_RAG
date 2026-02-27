"""Chat AI Generate Response Schema"""

from pydantic import BaseModel, Field


class GenerateResponse(BaseModel):
    """チャットAI応答生成レスポンス"""

    response: str = Field(..., description="AI応答テキスト")
    status: str = Field(default="success", description="処理ステータス")

    class Config:
        json_schema_extra = {
            "example": {
                "response": "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです...",
                "status": "success",
            }
        }
