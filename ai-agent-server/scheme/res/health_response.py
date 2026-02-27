"""
Health Response Schema
"""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """ヘルスチェックレスポンス"""

    status: str
    message: str
    version: str
