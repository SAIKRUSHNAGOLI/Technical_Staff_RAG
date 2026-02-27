"""
Patent Search Request Schema
"""

from pydantic import BaseModel


class PatentSearchRequest(BaseModel):
    """特許検索式生成リクエスト"""

    invention_description: str
    search_type: str  # "J_PLATPAT" or "GOOGLE_PATENTS"
    thread_id: str
    task_id: str
