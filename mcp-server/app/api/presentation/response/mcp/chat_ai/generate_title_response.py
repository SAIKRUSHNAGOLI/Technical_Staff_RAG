"""Chat AI Generate Title Response Schema"""

from pydantic import BaseModel, Field


class GenerateTitleResponse(BaseModel):
    """スレッドタイトル生成レスポンス"""

    title: str = Field(..., description="生成されたタイトル（30文字以内）")
    status: str = Field(default="success", description="処理ステータス")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "バイオマスプラスチックについて",
                "status": "success",
            }
        }
