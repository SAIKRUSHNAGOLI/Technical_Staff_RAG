"""
Patent Search Response Schema
"""

from pydantic import BaseModel


class PatentSearchResponse(BaseModel):
    """特許検索式生成レスポンス"""

    status: str
    message: str
    search_query: str
    search_type: str
    task_id: str
    thread_id: str
